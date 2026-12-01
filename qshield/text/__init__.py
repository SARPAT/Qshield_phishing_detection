"""Text segment. OWNED BY STREAM S1.

Contract: ``load_text_scorer(models_dir) -> TextScorer``. Must fall back to the
stub (with a warning) when artifacts are missing, so the app always starts.
"""
from __future__ import annotations

from pathlib import Path

from ..interfaces import TextScorer
from ._stub import KeywordTextScorer


def load_text_scorer(models_dir: Path) -> TextScorer:
    return KeywordTextScorer()
