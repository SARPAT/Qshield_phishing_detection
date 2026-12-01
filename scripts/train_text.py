#!/usr/bin/env python
"""Train the classical text models (Table I rows TF-IDF+LR and TF-IDF+SVM).

Port of E1 Cells 3 and 3b. Needs data/emails_clean.parquet from prepare_data.py.
Writes models/text_tfidf_lr.joblib, models/text_tfidf_svm.joblib and their
entries in models/manifest.json, then compares test metrics with the paper.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import joblib
import pandas as pd

from qshield.config import DATA_DIR, TEXT_TFIDF_LR, TEXT_TFIDF_SVM, resolve_models_dir
from qshield.data.artifacts import record_artifact
from qshield.text.train import train_classical

PAPER = ROOT / "experiments/e1_text/outputs/metrics_classical.json"
FILES = {"tfidf_lr": TEXT_TFIDF_LR, "tfidf_svm": TEXT_TFIDF_SVM}
PAPER_KEYS = {"tfidf_lr": "tfidf_logreg", "tfidf_svm": "tfidf_linearsvm"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default=str(DATA_DIR / "emails_clean.parquet"))
    ap.add_argument("--models-dir", default=None)
    ap.add_argument("--tune", action="store_true", help="use the best-on-validation C instead of the paper's")
    ap.add_argument("--tolerance", type=float, default=0.005, help="allowed |test F1 - paper F1|")
    ap.add_argument("--metrics-out", help="also write the metrics JSON here")
    args = ap.parse_args(argv)

    df = pd.read_parquet(args.data)
    md = resolve_models_dir(args.models_dir)
    md.mkdir(parents=True, exist_ok=True)
    res = train_classical(df, use_paper_c=not args.tune)

    paper = json.loads(PAPER.read_text()) if PAPER.exists() else {}
    ok, report = True, {}
    for name, r in res.items():
        joblib.dump(r["artifact"], md / FILES[name], compress=3)
        metrics = {k: v for k, v in r.items() if k not in ("artifact", "params")}
        record_artifact(md, FILES[name], params=r["params"], test_metrics=r["test"],
                        extra={k: v for k, v in metrics.items() if k != "test"})
        report[name] = metrics
        ref = paper.get(PAPER_KEYS[name], {}).get("test", {}).get("f1")
        if ref is not None:
            d = r["test"]["f1"] - ref
            good = abs(d) <= args.tolerance
            ok &= good
            print(f"{'✓' if good else '✗'} {name}: test F1 {r['test']['f1']:.4f} vs paper {ref:.4f} ({d:+.4f})")
    if args.metrics_out:
        Path(args.metrics_out).write_text(json.dumps(report, indent=2))
    print(f"artifacts in {md}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
