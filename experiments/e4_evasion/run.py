"""E4: evasion blind spot and multi-modal recovery (paper Table IV, Fig. 7).

Ported from E4 Cells 2c and 3, but every email now goes through the real
``QShieldPipeline.analyze_all()`` (C1..C4), so the run exercises the same code
the demo uses. Sample: 500 phishing + 500 legitimate emails from the E1 test
split, each paired with a same-label URL from the E2 test split (seed 11).

Real rerun (needs S1's data/emails_clean.parquet + data/urls_with_split.parquet
and the models-v1 artifacts in models/):
    python experiments/e4_evasion/run.py --reference-visual
        --reference-visual uses the paper's exact OCR/decoder calls; omit it to use
        stream S2's production qshield.visual components instead.
Learned fusion (paper future work), trained on a disjoint sample from the
E1/E2 *validation* splits, then evaluated on the test scores:
    python experiments/e4_evasion/run.py --reference-visual --fusion-train
Smoke run, no datasets (NOT paper numbers):
    python experiments/e4_evasion/run.py --synthetic --n-per-class 20 --out experiments/e4_evasion/outputs/synthetic

Outputs go to outputs/rerun/ by default; the paper run in outputs/ is never overwritten.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from qshield.eval import e4
from qshield.eval.learned_fusion import ARTIFACT, LearnedFusion
from qshield.synth.emails import STUBS, VARIANTS, build_variant

_PIPE = None


def _init_worker(models_dir: str | None, reference_visual: bool) -> None:
    os.environ.setdefault("OMP_THREAD_LIMIT", "1")       # one Tesseract thread per worker
    global _PIPE
    from qshield.pipeline import build_default_pipeline

    _PIPE = build_default_pipeline(models_dir)
    if reference_visual:
        from qshield.eval.reference_components import reference_visual as rv

        _PIPE.c.ocr, _PIPE.c.image_decoders, _PIPE.c.halfblock = rv()


def _score_email(job: dict) -> list[dict]:
    rows = []
    for v in job["variants"]:
        em = build_variant(v, job["text"], job["url"], job["stub"])
        res = _PIPE.analyze_all(em)
        for cfg, r in res.items():
            if cfg not in job["configs"]:
                continue
            seg = {s.segment: s for s in r.segments}
            rows.append({"id": job["id"], "label": job["label"], "variant": v, "config": cfg,
                         "score": r.score, "p_text": seg["text"].score,
                         "p_url": seg["url"].score if seg["url"].applicable else np.nan,
                         "url_applicable": bool(seg["url"].applicable),
                         "qr_payload_ok": any(q.payload == job["url"] for q in r.qr_codes),
                         "ocr_chars": sum(len(o.text) for o in r.ocr)})
    return rows


def load_sample(args, split: str, seed: int) -> pd.DataFrame:
    n = args.n_per_class
    if args.synthetic:
        from qshield.synth.fake_data import synthetic_emails, synthetic_urls

        em, ur = synthetic_emails(max(n, 50), seed=seed), synthetic_urls(max(n, 50), seed=seed)
    else:
        pe, pu = Path(args.emails), Path(args.urls)
        for p in (pe, pu):
            if not p.exists():
                sys.exit(f"{p} not found. Run S1's scripts/prepare_data.py first, or pass --synthetic.")
        em, ur = pd.read_parquet(pe), pd.read_parquet(pu)
        em, ur = em[em.split == split], ur[ur.split == split]
    E = pd.concat([em[em.label == 1].sample(n, random_state=seed),
                   em[em.label == 0].sample(n, random_state=seed)]).reset_index(drop=True)
    E["url"] = np.concatenate([ur[ur.label == 1].url.sample(n, random_state=seed).values,
                               ur[ur.label == 0].url.sample(n, random_state=seed).values])
    E["stub"] = np.random.default_rng(seed).choice(STUBS, len(E))
    E["id"] = range(len(E))
    return E[["id", "text", "label", "url", "stub"]]


def score(E: pd.DataFrame, args, configs: list[str], tag: str) -> pd.DataFrame:
    jobs = [{"id": int(r.id), "text": r.text, "label": int(r.label), "url": r.url, "stub": r.stub,
             "variants": VARIANTS, "configs": configs} for r in E.itertuples()]
    rows, t = [], time.time()
    with ProcessPoolExecutor(args.workers, initializer=_init_worker,
                             initargs=(args.models_dir, args.reference_visual)) as ex:
        for k, res in enumerate(ex.map(_score_email, jobs, chunksize=4)):
            rows += res
            if (k + 1) % 50 == 0 or k + 1 == len(jobs):
                print(f"  [{tag}] {k + 1}/{len(jobs)} emails ({time.time() - t:.0f}s)", flush=True)
    return pd.DataFrame(rows)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="E4 evasion experiment through the QShield pipeline")
    ap.add_argument("--emails", default=str(ROOT / "data" / "emails_clean.parquet"))
    ap.add_argument("--urls", default=str(ROOT / "data" / "urls_with_split.parquet"))
    ap.add_argument("--models-dir", default=None)
    ap.add_argument("--synthetic", action="store_true")
    ap.add_argument("--reference-visual", action="store_true", help="paper's exact OCR/decoder calls")
    ap.add_argument("--n-per-class", type=int, default=500)
    ap.add_argument("--out", default=str(ROOT / "experiments" / "e4_evasion" / "outputs" / "rerun"))
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    ap.add_argument("--fusion-train", action="store_true",
                    help="also train learned fusion on a disjoint validation-split sample and evaluate it")
    ap.add_argument("--scores", default=None, help="reuse a saved e4_scores.csv instead of re-scoring")
    a = ap.parse_args(argv)

    t0 = time.time()
    out = Path(a.out)
    (out / "figures").mkdir(parents=True, exist_ok=True)

    if a.scores:
        S = pd.read_csv(a.scores)
    else:
        E = load_sample(a, "test", 11)
        S = score(E, a, ["C1", "C2", "C3", "C4"], "test")
        S.to_csv(out / "e4_scores.csv", index=False)
    S["url_applicable"] = S.url_applicable.astype(bool)

    R = e4.results_table(S)
    R.to_csv(out / "e4_results.csv", index=False)
    M = e4.mcnemar_table(S)
    M.to_json(out / "e4_mcnemar.json", orient="records", indent=2)
    P = e4.paper_comparison(R)
    P.to_csv(out / "e4_paper_comparison.csv", index=False)
    e4.heatmap(R, out / "figures" / "e4_heatmaps.png", S.id.nunique())
    json.dump({"n": int(S.id.nunique()), "synthetic": bool(a.synthetic),
               "reference_visual": bool(a.reference_visual),
               "qr_payload_ok_rate": S[S.config == "C4"].groupby("variant").qr_payload_ok.mean().round(3).to_dict(),
               "max_fusion_consistency_max_abs_err": e4.check_max_fusion_consistency(S),
               "stubs": STUBS, "seed": 11},
              open(out / "e4_build_stats.json", "w"), indent=2)

    for m in ["recall", "fpr", "f1", "roc_auc"]:
        print(f"\n=== {m.upper()} ===\n", e4.pivot(R, m).round(3).to_string())
    print("\n=== McNemar ===\n", M.round(4).to_string(index=False))
    print(f"\nlargest gap to paper Table IV: {P.max_abs_delta.max():.3f}")

    if a.fusion_train:
        Ev = load_sample(a, "val", 23)
        Sv = score(Ev, a, ["C4"], "fusion-train")
        Sv.to_csv(out / "fusion_train_scores.csv", index=False)
        f = LearnedFusion().fit(Sv.p_text, Sv.p_url, Sv.url_applicable.astype(bool), Sv.label)
        models_dir = Path(a.models_dir or ROOT / "models")
        models_dir.mkdir(exist_ok=True)
        f.save(models_dir / ARTIFACT)
        L = e4.learned_fusion_report(S, f)
        L.to_csv(out / "e4_learned_fusion.csv", index=False)
        json.dump({"coefficients": f.coefficients(), "train_n_emails": int(Sv.id.nunique()),
                   "train_rows": len(Sv), "train_split": "E1 val emails + E2 val URLs, seed 23",
                   "artifact": str(models_dir / ARTIFACT)},
                  open(out / "e4_learned_fusion.json", "w"), indent=2)
        print("\n=== learned vs max fusion (C4) ===\n",
              L[L.config == "C4 QShield"].round(3).to_string(index=False))
        print("coefficients:", f.coefficients())

    print(f"\nwrote {out}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
