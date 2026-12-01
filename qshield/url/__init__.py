"""URL segment. OWNED BY STREAM S1.

Contract: ``load_url_scorer(models_dir) -> UrlScorer``. Falls back to the stub
(with a warning) when artifacts are missing.

``QSHIELD_URL_MODEL`` picks ``char_ngram_lr`` (default, paper E4) or ``hc_xgb``.
"""
from __future__ import annotations

import logging
import os
import warnings
from pathlib import Path

from ..config import URL_CHAR_LR, URL_HC_XGB, resolve_models_dir
from ..interfaces import UrlScorer
from ._stub import HeuristicUrlScorer

log = logging.getLogger(__name__)

_FILES = {"char_ngram_lr": URL_CHAR_LR, "hc_xgb": URL_HC_XGB}


def url_model_name() -> str:
    return os.environ.get("QSHIELD_URL_MODEL", "char_ngram_lr")


def _load(name: str, models_dir: Path) -> UrlScorer:
    path = models_dir / _FILES[name]
    if not path.exists():
        raise FileNotFoundError(path)
    from ..data.artifacts import check_versions

    for issue in check_versions(models_dir, _FILES[name]):
        warnings.warn(issue, RuntimeWarning, stacklevel=3)
    from .models import CharNgramUrlScorer, HcXgbUrlScorer

    return CharNgramUrlScorer.load(path) if name == "char_ngram_lr" else HcXgbUrlScorer.load(path)


def load_url_scorer(models_dir: Path | None = None, name: str | None = None) -> UrlScorer:
    models_dir = resolve_models_dir(models_dir)
    wanted = name or url_model_name()
    if wanted not in _FILES:
        warnings.warn(f"unknown QSHIELD_URL_MODEL={wanted!r}; using char_ngram_lr", RuntimeWarning, stacklevel=2)
        wanted = "char_ngram_lr"
    for candidate in dict.fromkeys([wanted, "char_ngram_lr"]):
        try:
            scorer = _load(candidate, models_dir)
            if candidate != wanted:
                warnings.warn(f"URL model {wanted!r} unavailable; using {candidate!r}", RuntimeWarning, stacklevel=2)
            log.info("url scorer: %s from %s", candidate, models_dir)
            return scorer
        except FileNotFoundError:
            continue
        except ImportError as e:      # hc_xgb without xgboost
            warnings.warn(f"URL model {candidate!r} needs extra packages ({e})", RuntimeWarning, stacklevel=2)
    warnings.warn(f"no URL model in {models_dir}; using heuristic stub (run scripts/fetch_models.py)",
                  RuntimeWarning, stacklevel=2)
    return HeuristicUrlScorer()
