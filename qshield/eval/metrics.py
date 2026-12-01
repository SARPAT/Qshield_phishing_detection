"""Classification metrics and the exact McNemar test (paper Eq. 6).

Ported from E1 Cell 5-v2 and E4 Cell 3. Only numpy and scikit-learn are
needed; the exact McNemar p-value is computed with ``math.comb`` so scipy is
optional (it gives the same value as ``scipy.stats.binomtest(..., 0.5)``).
"""
from __future__ import annotations

import math
from typing import Any

import numpy as np

THRESHOLD = 0.5


def binary_metrics(y_true, scores, threshold: float = THRESHOLD) -> dict[str, Any]:
    """Precision, recall, F1, FPR, accuracy, ROC-AUC and confusion counts.

    ``scores`` are phishing probabilities; label 1 = phishing.
    ROC-AUC is ``None`` when only one class is present.
    """
    from sklearn.metrics import roc_auc_score

    y = np.asarray(y_true).astype(int)
    s = np.asarray(scores, dtype=float)
    pred = (s >= threshold).astype(int)
    tp = int(((pred == 1) & (y == 1)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    fpr = fp / (fp + tn) if fp + tn else 0.0
    auc = float(roc_auc_score(y, s)) if len(np.unique(y)) == 2 else None
    return {"precision": precision, "recall": recall, "f1": f1, "fpr": fpr,
            "accuracy": (tp + tn) / len(y) if len(y) else 0.0, "roc_auc": auc,
            "tp": tp, "tn": tn, "fp": fp, "fn": fn, "n": len(y)}


def mcnemar_exact_p(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from the discordant counts (Eq. 6).

    p = min(1, 2 * sum_{k=0}^{min(b,c)} C(b+c, k) 0.5^(b+c)).
    """
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    # exact integer arithmetic, then one division: stable for n in the thousands
    tail = sum(math.comb(n, i) for i in range(k + 1))
    return min(1.0, 2 * tail / 2 ** n)


def mcnemar(y_true, pred_a, pred_b) -> dict[str, Any]:
    """Compare two classifiers' predictions on the same items."""
    y = np.asarray(y_true).astype(int)
    ca = np.asarray(pred_a).astype(int) == y
    cb = np.asarray(pred_b).astype(int) == y
    b = int((ca & ~cb).sum())
    c = int((~ca & cb).sum())
    return {"A_right_B_wrong": b, "A_wrong_B_right": c, "p_value_exact": mcnemar_exact_p(b, c)}
