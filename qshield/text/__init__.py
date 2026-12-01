"""Text segment. OWNED BY STREAM S1.

Contract: ``load_text_scorer(models_dir) -> TextScorer``. Falls back to the stub
(with a warning) when artifacts are missing, so the app always starts.

``QSHIELD_TEXT_MODEL`` picks the model: ``tfidf_lr`` (default, paper E4),
``tfidf_svm`` or ``distilbert``. A missing choice falls back to ``tfidf_lr``, then
to the keyword stub.
"""
from __future__ import annotations

import logging
import warnings
from pathlib import Path

from ..config import TEXT_DISTILBERT_DIR, TEXT_TFIDF_LR, TEXT_TFIDF_SVM, resolve_models_dir, text_model_name
from ..interfaces import TextScorer
from ._stub import KeywordTextScorer

log = logging.getLogger(__name__)

_FILES = {"tfidf_lr": TEXT_TFIDF_LR, "tfidf_svm": TEXT_TFIDF_SVM, "distilbert": TEXT_DISTILBERT_DIR}


def _load(name: str, models_dir: Path) -> TextScorer:
    path = models_dir / _FILES[name]
    if not path.exists():
        raise FileNotFoundError(path)
    from ..data.artifacts import check_versions

    for issue in check_versions(models_dir, _FILES[name]):
        warnings.warn(issue, RuntimeWarning, stacklevel=3)
    if name == "distilbert":
        from .models import DistilBertTextScorer

        return DistilBertTextScorer(path)
    from .models import SklearnTextScorer

    return SklearnTextScorer.load(path, name)


def load_text_scorer(models_dir: Path | None = None, name: str | None = None) -> TextScorer:
    models_dir = resolve_models_dir(models_dir)
    wanted = name or text_model_name()
    if wanted not in _FILES:
        warnings.warn(f"unknown QSHIELD_TEXT_MODEL={wanted!r}; using tfidf_lr", RuntimeWarning, stacklevel=2)
        wanted = "tfidf_lr"
    for candidate in dict.fromkeys([wanted, "tfidf_lr"]):
        try:
            scorer = _load(candidate, models_dir)
            if candidate != wanted:
                warnings.warn(f"text model {wanted!r} unavailable; using {candidate!r}", RuntimeWarning,
                              stacklevel=2)
            log.info("text scorer: %s from %s", candidate, models_dir)
            return scorer
        except FileNotFoundError:
            continue
        except ImportError as e:      # e.g. distilbert without torch/transformers
            warnings.warn(f"text model {candidate!r} needs extra packages ({e})", RuntimeWarning, stacklevel=2)
    warnings.warn(f"no text model in {models_dir}; using keyword stub (run scripts/fetch_models.py)",
                  RuntimeWarning, stacklevel=2)
    return KeywordTextScorer()
