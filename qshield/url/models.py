"""Concrete URL scorers (Section III-D). Both canonicalise exactly as in E2:
scheme, ``www.``, port and path are removed and only the hostname is scored."""
from __future__ import annotations

from pathlib import Path

import numpy as np

from ..data.urls import canonical_host, canonicalize


class CharNgramUrlScorer:
    """Char 2-5-gram TF-IDF + LogisticRegression on the hostname (paper default)."""

    name = "char_ngram_lr"

    def __init__(self, vectorizer, classifier):
        self.vectorizer, self.classifier = vectorizer, classifier

    @classmethod
    def load(cls, path: Path) -> CharNgramUrlScorer:
        import joblib

        vec, clf = joblib.load(path)
        return cls(vec, clf)

    def hosts(self, urls: list[str]) -> list[str]:
        return [canonical_host(u) for u in urls]

    def predict_proba(self, urls: list[str]) -> np.ndarray:
        if not len(urls):
            return np.zeros(0, dtype=float)
        return self.classifier.predict_proba(self.vectorizer.transform(self.hosts(urls)))[:, 1].astype(float)


class HcXgbUrlScorer:
    """Handcrafted lexical features + TLD one-hot + XGBoost."""

    name = "hc_xgb"

    def __init__(self, bundle: dict):
        self.model = bundle["model"]
        self.tld_vocab = list(bundle["tld_vocab"])
        self.feature_names = list(bundle["feature_names"])

    @classmethod
    def load(cls, path: Path) -> HcXgbUrlScorer:
        import joblib

        return cls(joblib.load(path))

    def features(self, urls: list[str]):
        from .features import feature_matrix

        parts = [canonicalize(u) for u in urls]
        hosts = [p[0] for p in parts]
        suffix = [_suffix(p[0]) for p in parts]
        X = feature_matrix(hosts, [p[2] for p in parts], [p[1] for p in parts], suffix, self.tld_vocab)
        return X[self.feature_names]

    def predict_proba(self, urls: list[str]) -> np.ndarray:
        if not len(urls):
            return np.zeros(0, dtype=float)
        return self.model.predict_proba(self.features(urls))[:, 1].astype(float)


def _suffix(host: str) -> str:
    from ..data.urls import _extractor

    return _extractor()(host).suffix
