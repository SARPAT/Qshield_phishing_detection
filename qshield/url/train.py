"""URL model training (port of E2 Cells 3 / 3-resume and E4 Cell 1).

Input is the host table from ``qshield.data.build_hosts`` (columns host, reg_domain,
subdomain, label, apex, split). Every model is evaluated on (A) the full test split
and (B) its apex-only subset, as in Table II.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from ..data.metrics import binary_metrics
from .features import feature_matrix, feature_names, tld_vocab

CHAR_C_GRID = (0.1, 1, 10)
PAPER_CHAR_C = 10


def _evaluate(h: pd.DataFrame, score_te: np.ndarray) -> dict:
    te = h[h.split == "test"]
    y = te.label.to_numpy()
    pred = (score_te >= 0.5).astype(int)
    apex = te.apex.to_numpy() == 1
    return {"A_full_test": binary_metrics(y, pred, score_te),
            "B_apex_only_test": binary_metrics(y[apex], pred[apex], score_te[apex])}


def train_char_lr(h: pd.DataFrame, *, c_grid=CHAR_C_GRID, use_paper_c: bool = True, log=print) -> dict:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score

    t0 = time.time()
    cv = TfidfVectorizer(analyzer="char", ngram_range=(2, 5), min_df=3, max_features=100_000, sublinear_tf=True)
    H = {"train": cv.fit_transform(h.host[h.split == "train"])}
    H["val"], H["test"] = cv.transform(h.host[h.split == "val"]), cv.transform(h.host[h.split == "test"])
    y = {s: h.label[h.split == s].to_numpy() for s in ("train", "val", "test")}

    def make(C):
        return LogisticRegression(C=C, solver="liblinear", class_weight="balanced")

    grid = {}
    for C in c_grid:
        grid[C] = float(f1_score(y["val"], make(C).fit(H["train"], y["train"]).predict(H["val"]), zero_division=0))
        log(f"  char-LR C={C}: val F1 {grid[C]:.4f}")
    best_C = max(grid, key=grid.get)
    C = PAPER_CHAR_C if use_paper_c else best_C
    m = make(C).fit(H["train"], y["train"])
    res = {"artifact": (cv, m),
           "params": {"C": C, "best_val_C": best_C, "c_grid_val_f1": {str(k): v for k, v in grid.items()},
                      "analyzer": "char", "ngram_range": [2, 5], "min_df": 3, "max_features": 100_000,
                      "solver": "liblinear"},
           "val_f1": grid.get(C), "fit_seconds": round(time.time() - t0, 1),
           **_evaluate(h, m.predict_proba(H["test"])[:, 1])}
    log(f"char-LR: test F1 (A) {res['A_full_test']['f1']:.4f}  (B) {res['B_apex_only_test']['f1']:.4f}")
    return res


def host_features(h: pd.DataFrame, vocab: list[str] | None = None):
    """Feature matrix for a host table; the TLD vocabulary comes from TRAIN rows."""
    from ..data.urls import _extractor

    ext = _extractor()
    suffix = pd.Series([ext(x).suffix for x in h.host], index=h.index)
    if vocab is None:
        vocab = tld_vocab(suffix[h.split == "train"])
    X = feature_matrix(h.host, h.subdomain, h.reg_domain, suffix, vocab)
    return X, vocab


def train_hc_xgb(h: pd.DataFrame, *, X=None, vocab=None, log=print) -> dict:
    import xgboost as xgb
    from sklearn.metrics import f1_score

    t0 = time.time()
    if X is None:
        X, vocab = host_features(h)
    idx = {s: (h.split == s).to_numpy() for s in ("train", "val", "test")}
    y = h.label.to_numpy()
    pos, neg = y[idx["train"]].sum(), (1 - y[idx["train"]]).sum()
    device = "cpu"
    try:
        import torch

        device = "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        pass
    xg = xgb.XGBClassifier(n_estimators=3000, learning_rate=0.05, max_depth=8, subsample=0.9,
                           colsample_bytree=0.9, scale_pos_weight=neg / max(pos, 1), eval_metric="logloss",
                           early_stopping_rounds=100, tree_method="hist", device=device, random_state=42)
    xg.fit(X[idx["train"]], y[idx["train"]], eval_set=[(X[idx["val"]], y[idx["val"]])], verbose=False)
    xg.set_params(device="cpu")     # serve on CPU
    imp = pd.Series(xg.get_booster().get_score(importance_type="gain")).sort_values(ascending=False)
    res = {"artifact": {"model": xg, "tld_vocab": list(vocab), "feature_names": feature_names(vocab)},
           "params": {"n_estimators": 3000, "learning_rate": 0.05, "max_depth": 8, "subsample": 0.9,
                      "colsample_bytree": 0.9, "early_stopping_rounds": 100, "trained_on": device,
                      "n_features": X.shape[1]},
           "best_iteration": int(xg.best_iteration),
           "val_f1": float(f1_score(y[idx["val"]], xg.predict(X[idx["val"]]), zero_division=0)),
           "fit_seconds": round(time.time() - t0, 1),
           "feature_importance_gain_top20": imp.head(20).round(4).to_dict(),
           **_evaluate(h, xg.predict_proba(X[idx["test"]])[:, 1])}
    log(f"HC+XGB: best_iter {res['best_iteration']}  test F1 (A) {res['A_full_test']['f1']:.4f}"
        f"  (B) {res['B_apex_only_test']['f1']:.4f}")
    return res


def train_hc_baselines(h: pd.DataFrame, X, log=print) -> dict:
    """The two Table II rows that are not shipped: HC + LogReg, HC + RandomForest (capped)."""
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import f1_score
    from sklearn.preprocessing import StandardScaler

    idx = {s: (h.split == s).to_numpy() for s in ("train", "val", "test")}
    y = h.label.to_numpy()
    out = {}
    t0 = time.time()
    sc = StandardScaler().fit(X[idx["train"]])
    Xs = {s: sc.transform(X[idx[s]]) for s in idx}
    best = None
    for C in (0.01, 0.1, 1, 10):
        m = LogisticRegression(C=C, max_iter=5000, class_weight="balanced").fit(Xs["train"], y[idx["train"]])
        f = f1_score(y[idx["val"]], m.predict(Xs["val"]))
        if best is None or f > best[0]:
            best = (f, C, m)
    f, C, m = best
    out["Handcrafted + LogReg"] = {"best_C": C, "val_f1": float(f), "fit_seconds": round(time.time() - t0, 1),
                                   **_evaluate(h, m.predict_proba(Xs["test"])[:, 1])}
    log(f"HC+LR: test F1 (A) {out['Handcrafted + LogReg']['A_full_test']['f1']:.4f}")
    t0 = time.time()
    rf = RandomForestClassifier(n_estimators=100, max_depth=20, min_samples_leaf=5,
                                class_weight="balanced_subsample", n_jobs=-1, random_state=42)
    rf.fit(X[idx["train"]], y[idx["train"]])
    out["Handcrafted + RandomForest"] = {
        "n_estimators": 100, "max_depth": 20,
        "val_f1": float(f1_score(y[idx["val"]], rf.predict(X[idx["val"]]))), "fit_seconds": round(time.time() - t0, 1),
        **_evaluate(h, rf.predict_proba(X[idx["test"]])[:, 1])}
    log(f"HC+RF: test F1 (A) {out['Handcrafted + RandomForest']['A_full_test']['f1']:.4f}")
    return out
