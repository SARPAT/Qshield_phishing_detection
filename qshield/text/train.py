"""Training for the classical text models (port of E1 Cells 3 and 3b).

TF-IDF (1-2 grams, min_df 2, 100k features, sublinear tf) is fit on TRAIN only and
shared by both classifiers. C is chosen on VALIDATION over the extended grid of
Cell 3b; the test split is touched once.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

C_GRID = (0.1, 1, 10, 30, 100, 300)
PAPER_C = {"tfidf_lr": 30, "tfidf_svm": 10}


def make_vectorizer():
    from sklearn.feature_extraction.text import TfidfVectorizer

    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_features=100_000,
                           sublinear_tf=True, strip_accents="unicode")


def make_classifier(name: str, C: float):
    from sklearn.linear_model import LogisticRegression
    from sklearn.svm import LinearSVC

    if name == "tfidf_lr":
        return LogisticRegression(C=C, max_iter=3000, class_weight="balanced")
    if name == "tfidf_svm":
        return LinearSVC(C=C, class_weight="balanced")
    raise ValueError(name)


def train_classical(df: pd.DataFrame, *, c_grid=C_GRID, use_paper_c: bool = True, log=print) -> dict:
    """Fit TF-IDF + {LR, SVM}. Returns {name: {"artifact": (vec, clf), "params", "test", ...}}.

    ``df`` needs ``text``, ``label`` and ``split`` columns. With ``use_paper_c`` the final
    model uses the paper's C (LR 30, SVM 10) and the grid is only recorded; otherwise the
    best-on-validation C is used.
    """
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.metrics import f1_score
    from sklearn.svm import LinearSVC

    from ..data.metrics import binary_metrics

    parts = {s: df[df.split == s] for s in ("train", "val", "test")}
    vec = make_vectorizer()
    t0 = time.time()
    Xtr = vec.fit_transform(parts["train"].text)
    Xva, Xte = vec.transform(parts["val"].text), vec.transform(parts["test"].text)
    ytr, yva, yte = (parts[s].label.to_numpy() for s in ("train", "val", "test"))
    log(f"tfidf: {Xtr.shape[1]:,} features ({time.time() - t0:.1f}s)")

    out = {}
    for name in ("tfidf_lr", "tfidf_svm"):
        grid = {}
        for C in c_grid:
            grid[C] = float(f1_score(yva, make_classifier(name, C).fit(Xtr, ytr).predict(Xva), zero_division=0))
        best_C = max(grid, key=grid.get)
        C = PAPER_C[name] if use_paper_c else best_C
        log(f"{name}: val F1 by C {{{', '.join(f'{c}: {f:.4f}' for c, f in grid.items())}}} "
            f"-> best {best_C}, using {C}")
        t0 = time.time()
        clf = make_classifier(name, C).fit(Xtr, ytr)
        fit_s = time.time() - t0
        if name == "tfidf_lr":
            score = clf.predict_proba(Xte)[:, 1]
            t1 = time.time(); pred = clf.predict(Xte); infer_s = time.time() - t1
            test = binary_metrics(yte, pred, score)
            artifact_clf, extra = clf, {}
        else:
            # Paper metrics use the raw LinearSVC (decision >= 0). The shipped artifact is
            # calibrated (sigmoid, 5-fold on train) so the pipeline gets probabilities.
            score = clf.decision_function(Xte)
            t1 = time.time(); pred = clf.predict(Xte); infer_s = time.time() - t1
            test = binary_metrics(yte, pred, score)
            cal = CalibratedClassifierCV(LinearSVC(C=C, class_weight="balanced"), method="sigmoid", cv=5)
            cal.fit(Xtr, ytr)
            p = cal.predict_proba(Xte)[:, 1]
            artifact_clf = cal
            extra = {"test_calibrated": binary_metrics(yte, (p >= 0.5).astype(int), p)}
        out[name] = {"artifact": (vec, artifact_clf),
                     "params": {"C": C, "best_val_C": best_C, "c_grid_val_f1": {str(k): v for k, v in grid.items()},
                                "tfidf": {"ngram_range": [1, 2], "min_df": 2, "max_features": 100_000,
                                          "sublinear_tf": True, "strip_accents": "unicode"}},
                     "val_f1": grid.get(C), "fit_seconds": round(fit_s, 2),
                     "test_infer_ms_per_email": round(1000 * infer_s / max(1, len(yte)), 4),
                     "test": test, **extra}
        log(f"{name}: test F1 {test['f1']:.4f}  FPR {test['fpr']:.4f}  AUC {test['roc_auc']:.4f}")
    return out


def test_probabilities(scorer, df: pd.DataFrame) -> np.ndarray:
    te = df[df.split == "test"]
    return scorer.predict_proba(te.text.tolist())
