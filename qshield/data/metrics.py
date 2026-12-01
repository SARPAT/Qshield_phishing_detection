"""Binary-classification metrics in the exact shape the E1/E2 outputs use."""
from __future__ import annotations

import numpy as np


def binary_metrics(y, pred, score) -> dict:
    """accuracy/precision/recall/F1/FPR/ROC-AUC plus confusion counts (E1 Cell 3, E2 Cell 3)."""
    from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score

    y, pred, score = np.asarray(y), np.asarray(pred), np.asarray(score)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    auc = float(roc_auc_score(y, score)) if len(np.unique(y)) == 2 else float("nan")
    return {"accuracy": float(accuracy_score(y, pred)),
            "precision": float(precision_score(y, pred, zero_division=0)),
            "recall": float(recall_score(y, pred, zero_division=0)),
            "f1": float(f1_score(y, pred, zero_division=0)),
            "fpr": float(fp / (fp + tn)) if (fp + tn) else 0.0,
            "roc_auc": auc,
            "confusion_tn_fp_fn_tp": [int(tn), int(fp), int(fn), int(tp)],
            "n": len(y)}
