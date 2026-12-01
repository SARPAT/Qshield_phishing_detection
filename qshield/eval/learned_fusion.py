"""Learned fusion: the paper's "future work" (Section VI), as a measured extra.

A logistic regression on ``[p_text, p_url, url_applicable]`` replaces the
max-fusion OR-rule (Eq. 3). Max fusion stacks the URL model's false positives
on top of the text model's (E4: FPR 0.164 -> 0.250 on V2-V4); a learned layer
can weigh the URL score down where it is less reliable.

It satisfies ``qshield.fusion.Fusion``, so it plugs straight into
``QShieldPipeline(components, fusion=LearnedFusion.load(path))``.

Training data must be disjoint from the E4 test sample: ``experiments/e4_evasion/
run.py --fusion-train`` builds an E4-style sample from the E1/E2 *validation*
splits, scores it under C4, and fits this model on the segment scores.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..contracts import SegmentResult

ARTIFACT = "fusion_learned_lr.joblib"


def features(p_text, p_url, url_applicable) -> np.ndarray:
    """Feature matrix; a missing URL score is encoded as 0 with applicable=0."""
    pt = np.asarray(p_text, dtype=float)
    app = np.asarray(url_applicable, dtype=bool)
    pu = np.where(app, np.nan_to_num(np.asarray(p_url, dtype=float), nan=0.0), 0.0)
    return np.column_stack([pt, pu, app.astype(float)])


class LearnedFusion:
    name = "learned_lr"

    def __init__(self, C: float = 1.0):
        from sklearn.linear_model import LogisticRegression

        self.model = LogisticRegression(C=C, class_weight="balanced", max_iter=1000)
        self.fitted = False

    # ---- training ---------------------------------------------------------
    def fit(self, p_text, p_url, url_applicable, y) -> LearnedFusion:
        X = features(p_text, p_url, url_applicable)
        self.model.fit(X, np.asarray(y).astype(int))
        self.fitted = True
        return self

    def predict_proba(self, p_text, p_url, url_applicable) -> np.ndarray:
        assert self.fitted, "LearnedFusion is not trained"
        return self.model.predict_proba(features(p_text, p_url, url_applicable))[:, 1]

    def coefficients(self) -> dict[str, float]:
        w = self.model.coef_[0]
        return {"p_text": float(w[0]), "p_url": float(w[1]), "url_applicable": float(w[2]),
                "intercept": float(self.model.intercept_[0])}

    # ---- Fusion protocol --------------------------------------------------
    def fuse(self, text: SegmentResult, url: SegmentResult) -> float:
        assert text.applicable and text.score is not None, "text segment always applies"
        app = bool(url.applicable and url.score is not None)
        return float(self.predict_proba([text.score], [url.score if app else 0.0], [app])[0])

    # ---- persistence ------------------------------------------------------
    def save(self, path: str | Path) -> None:
        import joblib

        joblib.dump({"model": self.model, "features": ["p_text", "p_url", "url_applicable"]}, path)

    @classmethod
    def load(cls, path: str | Path) -> LearnedFusion:
        import joblib

        obj = cls.__new__(cls)
        obj.model = joblib.load(path)["model"]
        obj.fitted = True
        return obj


def max_fusion_scores(p_text, p_url, url_applicable) -> np.ndarray:
    """Vectorised Eq. 3, for comparing against learned fusion offline."""
    pt = np.asarray(p_text, dtype=float)
    app = np.asarray(url_applicable, dtype=bool)
    pu = np.nan_to_num(np.asarray(p_url, dtype=float), nan=0.0)
    return np.where(app, np.maximum(pt, pu), pt)
