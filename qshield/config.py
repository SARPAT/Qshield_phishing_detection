"""Paths and model artifact names. Owned by the skeleton.

Model artifacts are NOT committed (see .gitignore). Stream S1 produces them and
publishes them as a GitHub Release asset; ``scripts/fetch_models.py`` downloads
them into ``models/``. File names below are the contract between S1 (producer)
and everyone else (consumers).
"""
from __future__ import annotations

import os
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MODELS_DIR = REPO_ROOT / "models"
DATA_DIR = REPO_ROOT / "data"

# --- artifact contract (S1 writes, others read) ---
TEXT_TFIDF_LR = "text_tfidf_lr.joblib"          # tuple(TfidfVectorizer, LogisticRegression)  C=30
TEXT_TFIDF_SVM = "text_tfidf_svm.joblib"        # tuple(TfidfVectorizer, CalibratedClassifierCV(LinearSVC)) C=10
TEXT_DISTILBERT_DIR = "text_distilbert"         # HF save_pretrained() dir (optional, GPU-trained)
URL_CHAR_LR = "url_char_lr.joblib"              # tuple(TfidfVectorizer(char 2-5), LogisticRegression) C=10
URL_HC_XGB = "url_hc_xgb.joblib"                # dict(features=..., tld_vocab=..., model=XGBClassifier)
MANIFEST = "manifest.json"                      # {artifact: {sha256, trained_at, test_metrics}}


def resolve_models_dir(models_dir: str | os.PathLike | None = None) -> Path:
    return Path(models_dir or os.environ.get("QSHIELD_MODELS_DIR") or DEFAULT_MODELS_DIR)


def text_model_name() -> str:
    """Which text model the pipeline uses. Paper E4 uses tfidf_lr."""
    return os.environ.get("QSHIELD_TEXT_MODEL", "tfidf_lr")
