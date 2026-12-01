#!/usr/bin/env python
"""Train the URL models (Table II): char n-gram LR (paper default) and HC + XGBoost.

Port of E2 Cell 3 / 3-resume and E4 Cell 1. Needs data/hosts_clean.parquet from
prepare_data.py. Writes models/url_char_lr.joblib, models/url_hc_xgb.joblib and
their manifest entries. ``--all`` also refits the HC + LogReg and HC + RandomForest
rows of Table II (reported, not shipped).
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

from qshield.config import DATA_DIR, URL_CHAR_LR, URL_HC_XGB, resolve_models_dir
from qshield.data.artifacts import record_artifact
from qshield.url.train import host_features, train_char_lr, train_hc_baselines, train_hc_xgb

PAPER = ROOT / "experiments/e2_url/outputs/metrics_url.json"
PAPER_KEYS = {"char_ngram_lr": "Char n-gram TF-IDF + LogReg", "hc_xgb": "Handcrafted + XGBoost"}
FILES = {"char_ngram_lr": URL_CHAR_LR, "hc_xgb": URL_HC_XGB}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data", default=str(DATA_DIR / "hosts_clean.parquet"))
    ap.add_argument("--models-dir", default=None)
    ap.add_argument("--only", choices=list(FILES), help="train just one model")
    ap.add_argument("--all", action="store_true", help="also report HC+LogReg and HC+RandomForest")
    ap.add_argument("--tune", action="store_true", help="char-LR: best-on-validation C instead of C=10")
    ap.add_argument("--tolerance", type=float, default=0.01, help="allowed |test F1 - paper F1| (A and B)")
    ap.add_argument("--metrics-out")
    args = ap.parse_args(argv)

    h = pd.read_parquet(args.data)
    md = resolve_models_dir(args.models_dir)
    md.mkdir(parents=True, exist_ok=True)
    res = {}
    if args.only in (None, "char_ngram_lr"):
        res["char_ngram_lr"] = train_char_lr(h, use_paper_c=not args.tune)
    X = vocab = None
    if args.only in (None, "hc_xgb") or args.all:
        X, vocab = host_features(h)
    if args.only in (None, "hc_xgb"):
        res["hc_xgb"] = train_hc_xgb(h, X=X, vocab=vocab)

    paper = json.loads(PAPER.read_text()) if PAPER.exists() else {}
    ok, report = True, {}
    for name, r in res.items():
        joblib.dump(r["artifact"], md / FILES[name], compress=3)
        metrics = {k: v for k, v in r.items() if k not in ("artifact", "params")}
        record_artifact(md, FILES[name], params=r["params"],
                        test_metrics={"A_full_test": r["A_full_test"], "B_apex_only_test": r["B_apex_only_test"]},
                        extra={k: v for k, v in metrics.items() if k not in ("A_full_test", "B_apex_only_test")})
        report[name] = metrics
        ref = paper.get(PAPER_KEYS[name])
        if ref:
            for sub in ("A_full_test", "B_apex_only_test"):
                d = r[sub]["f1"] - ref[sub]["f1"]
                good = abs(d) <= args.tolerance
                ok &= good
                print(f"{'✓' if good else '✗'} {name} {sub}: F1 {r[sub]['f1']:.4f} vs paper {ref[sub]['f1']:.4f} ({d:+.4f})")
    if args.all:
        report.update(train_hc_baselines(h, X))
    if args.metrics_out:
        Path(args.metrics_out).write_text(json.dumps(report, indent=2, default=float))
    print(f"artifacts in {md}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
