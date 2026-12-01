"""Placeholder text scorer so the pipeline runs before real models exist."""
import numpy as np

_CUES = ("verify", "password", "account", "suspended", "urgent", "click", "login",
         "bank", "confirm", "invoice", "prize", "winner", "update your")


class KeywordTextScorer:
    name = "stub_keywords"

    def predict_proba(self, texts):
        out = []
        for t in texts:
            t = t.lower()
            hits = sum(c in t for c in _CUES)
            out.append(min(0.95, 0.1 + 0.15 * hits))
        return np.asarray(out, dtype=float)
