#!/usr/bin/env python
"""Fine-tune DistilBERT on the E1 split (Table I, DistilBERT row). Needs a GPU.

Port of E1 Cells 4a and 4b-v2: distilbert-base-uncased, max 512 tokens, dynamic
padding, class-weighted cross-entropy, 3 epochs, batch 16, lr 2e-5, warmup 6%,
evaluation every half epoch on validation (and a 2,000-email train probe), best
checkpoint by validation F1, test touched once.

Writes models/text_distilbert/ (save_pretrained) and its manifest entry. Use it in
the pipeline with QSHIELD_TEXT_MODEL=distilbert. Install: pip install -e ".[bert,train]".

Smoke test on CPU: --max-steps 4 --limit 64
"""
from __future__ import annotations

import argparse
import inspect
import json
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from qshield.config import DATA_DIR, TEXT_DISTILBERT_DIR, resolve_models_dir
from qshield.data.artifacts import record_artifact
from qshield.data.metrics import binary_metrics

PAPER = ROOT / "experiments/e1_text/outputs/metrics_distilbert.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", default=str(DATA_DIR / "emails_clean.parquet"))
    ap.add_argument("--models-dir", default=None)
    ap.add_argument("--base-model", default="distilbert-base-uncased", help="HF id or local directory")
    ap.add_argument("--max-len", type=int, default=512)
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--lr", type=float, default=2e-5)
    ap.add_argument("--max-steps", type=int, default=-1, help="cap training steps (smoke tests)")
    ap.add_argument("--limit", type=int, default=0, help="use only N rows per split (smoke tests)")
    ap.add_argument("--allow-cpu", action="store_true", help="do not stop when no GPU is found")
    args = ap.parse_args(argv)

    import torch
    from datasets import Dataset
    from transformers import (
        AutoModelForSequenceClassification,
        AutoTokenizer,
        DataCollatorWithPadding,
        Trainer,
        TrainingArguments,
        set_seed,
    )

    gpu = torch.cuda.is_available()
    if not gpu and not args.allow_cpu:
        print("No CUDA GPU found. DistilBERT takes ~14 min on a T4 and many hours on a CPU.\n"
              "Run on a GPU machine/Colab, or pass --allow-cpu (with --max-steps for a smoke test).",
              file=sys.stderr)
        return 2
    set_seed(42)
    t_all = time.time()
    md = resolve_models_dir(args.models_dir)
    md.mkdir(parents=True, exist_ok=True)
    work = md / "_distilbert_ckpt"
    shutil.rmtree(work, ignore_errors=True)

    df = pd.read_parquet(args.data)
    tok = AutoTokenizer.from_pretrained(args.base_model)

    # ---- Cell 4a: truncation statistics ----
    full_len = np.array([len(x) for x in tok(df.text.tolist(), truncation=False)["input_ids"]])
    trunc = {"max_len": args.max_len, "truncated_share_all": float((full_len > args.max_len).mean()),
             "tokens_median": int(np.median(full_len)), "tokens_p95": int(np.percentile(full_len, 95))}
    print(json.dumps(trunc), flush=True)

    def to_ds(split):
        part = df[df.split == split][["text", "label"]].reset_index(drop=True)
        if args.limit:
            part = part.groupby("label", group_keys=False).apply(
                lambda g: g.sample(min(len(g), args.limit // 2), random_state=42)).reset_index(drop=True)
        return Dataset.from_pandas(part).map(lambda b: tok(b["text"], truncation=True, max_length=args.max_len),
                                             batched=True, remove_columns=["text"])

    dsets = {s: to_ds(s) for s in ("train", "val", "test")}

    # ---- Cell 4b-v2: weighted loss, half-epoch evaluation, best on validation F1 ----
    steps_per_epoch = int(np.ceil(len(dsets["train"]) / args.batch_size))
    eval_steps = max(1, steps_per_epoch // 2)
    total_steps = args.max_steps if args.max_steps > 0 else int(steps_per_epoch * args.epochs)
    if args.max_steps > 0:
        eval_steps = max(1, min(eval_steps, args.max_steps // 2 or 1))
    y_train = np.array(dsets["train"]["label"])
    w = torch.tensor(len(y_train) / (2 * np.bincount(y_train, minlength=2).clip(min=1)), dtype=torch.float)

    def compute_metrics(p):
        logits, y = p
        prob = torch.softmax(torch.tensor(logits), -1)[:, 1].numpy()
        m = binary_metrics(y, logits.argmax(-1), prob)
        return {k: v for k, v in m.items() if isinstance(v, float)}

    class WeightedTrainer(Trainer):
        def compute_loss(self, model, inputs, return_outputs=False, **kwargs):
            labels = inputs.pop("labels")
            out = model(**inputs)
            loss = torch.nn.functional.cross_entropy(out.logits, labels, weight=w.to(out.logits.device))
            return (loss, out) if return_outputs else loss

    probe = dsets["train"].shuffle(seed=42).select(range(min(2000, len(dsets["train"]))))
    cand = dict(output_dir=str(work), learning_rate=args.lr, per_device_train_batch_size=args.batch_size,
                per_device_eval_batch_size=64, num_train_epochs=args.epochs, max_steps=args.max_steps,
                weight_decay=0.01, warmup_steps=int(0.06 * total_steps), fp16=gpu, logging_steps=50,
                eval_strategy="steps", evaluation_strategy="steps", eval_steps=eval_steps,
                save_strategy="steps", save_steps=eval_steps, save_total_limit=1,
                load_best_model_at_end=True, metric_for_best_model="val_f1", greater_is_better=True,
                group_by_length=True, report_to="none", seed=42, use_cpu=not gpu, no_cuda=not gpu)
    valid = inspect.signature(TrainingArguments.__init__).parameters
    targs = TrainingArguments(**{k: v for k, v in cand.items() if k in valid})

    model = AutoModelForSequenceClassification.from_pretrained(args.base_model, num_labels=2)
    trainer = WeightedTrainer(model=model, args=targs, train_dataset=dsets["train"],
                              eval_dataset={"val": dsets["val"], "trainprobe": probe},
                              data_collator=DataCollatorWithPadding(tok), compute_metrics=compute_metrics)
    t0 = time.time()
    trainer.train()
    train_s = time.time() - t0

    t0 = time.time()
    out = trainer.predict(dsets["test"])
    infer_s = time.time() - t0
    logits, y = out.predictions, out.label_ids
    prob = torch.softmax(torch.tensor(logits), -1)[:, 1].numpy()
    test = binary_metrics(y, logits.argmax(-1), prob)

    dest = md / TEXT_DISTILBERT_DIR
    shutil.rmtree(dest, ignore_errors=True)
    trainer.save_model(str(dest))
    tok.save_pretrained(str(dest))
    shutil.rmtree(work, ignore_errors=True)

    params = {"base_model": args.base_model, "max_len": args.max_len, "epochs": args.epochs,
              "batch_size": args.batch_size, "lr": args.lr, "max_steps": args.max_steps, "limit": args.limit,
              "selection": "best validation F1 across half-epoch checkpoints"}
    record_artifact(md, TEXT_DISTILBERT_DIR, params=params, test_metrics=test,
                    extra={"best_val_f1": trainer.state.best_metric, "train_minutes": round(train_s / 60, 2),
                           "test_infer_ms_per_email": round(1000 * infer_s / max(1, len(y)), 3),
                           "truncation": trunc,
                           "peak_gpu_mem_gb": round(torch.cuda.max_memory_allocated() / 1e9, 2) if gpu else None})
    print(json.dumps(test, indent=2))
    if PAPER.exists() and not args.limit and args.max_steps < 0:
        ref = json.loads(PAPER.read_text())["test"]["f1"]
        print(f"test F1 {test['f1']:.4f} vs paper {ref:.4f} ({test['f1'] - ref:+.4f}); "
              "GPU non-determinism moves this by about ±0.001 (paper F14)")
    print(f"saved {dest}  ({(time.time() - t_all) / 60:.1f} min)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
