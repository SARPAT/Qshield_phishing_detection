"""Concrete text scorers (Section III-C)."""
from __future__ import annotations

from pathlib import Path

import numpy as np


class SklearnTextScorer:
    """TF-IDF + linear classifier, loaded from a ``(vectorizer, classifier)`` joblib tuple."""

    def __init__(self, vectorizer, classifier, name: str):
        self.vectorizer, self.classifier, self.name = vectorizer, classifier, name

    @classmethod
    def load(cls, path: Path, name: str) -> SklearnTextScorer:
        import joblib

        vec, clf = joblib.load(path)
        return cls(vec, clf, name)

    def predict_proba(self, texts: list[str]) -> np.ndarray:
        if not len(texts):
            return np.zeros(0, dtype=float)
        X = self.vectorizer.transform([t or "" for t in texts])
        if hasattr(self.classifier, "predict_proba"):
            return self.classifier.predict_proba(X)[:, 1].astype(float)
        return 1.0 / (1.0 + np.exp(-self.classifier.decision_function(X)))   # uncalibrated fallback


class DistilBertTextScorer:
    """Fine-tuned DistilBERT (E1 Cell 4b-v2), from a ``save_pretrained`` directory.

    Needs the ``bert`` extra (torch, transformers). Truncates at 512 tokens like E1.
    """

    name = "distilbert"

    def __init__(self, model_dir: Path, max_len: int = 512, batch_size: int = 16, device: str | None = None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.tok = AutoTokenizer.from_pretrained(model_dir)
        self.model = AutoModelForSequenceClassification.from_pretrained(model_dir).to(self.device).eval()
        self.max_len, self.batch_size = max_len, batch_size

    def predict_proba(self, texts: list[str]) -> np.ndarray:
        torch = self._torch
        out = []
        with torch.no_grad():
            for i in range(0, len(texts), self.batch_size):
                enc = self.tok([t or "" for t in texts[i:i + self.batch_size]], truncation=True,
                               max_length=self.max_len, padding=True, return_tensors="pt").to(self.device)
                logits = self.model(**enc).logits
                out.append(torch.softmax(logits.float(), -1)[:, 1].cpu().numpy())
        return np.concatenate(out).astype(float) if out else np.zeros(0, dtype=float)
