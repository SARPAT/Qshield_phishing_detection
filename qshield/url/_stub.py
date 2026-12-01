"""Placeholder URL scorer so the pipeline runs before real models exist."""
from urllib.parse import urlparse

import numpy as np


class HeuristicUrlScorer:
    name = "stub_heuristic"

    def predict_proba(self, urls):
        out = []
        for u in urls:
            host = (urlparse(u if "://" in u else "http://" + u).hostname or "").lower()
            s = 0.2 + 0.15 * max(0, host.count(".") - 1) + 0.1 * host.count("-") + 0.1 * any(c.isdigit() for c in host)
            out.append(min(0.95, s))
        return np.asarray(out, dtype=float)
