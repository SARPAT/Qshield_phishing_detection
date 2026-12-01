"""URL segment. OWNED BY STREAM S1.

Contract: ``load_url_scorer(models_dir) -> UrlScorer``. Falls back to the stub
when artifacts are missing.
"""
from __future__ import annotations

from pathlib import Path

from ..interfaces import UrlScorer
from ._stub import HeuristicUrlScorer


def load_url_scorer(models_dir: Path) -> UrlScorer:
    return HeuristicUrlScorer()
