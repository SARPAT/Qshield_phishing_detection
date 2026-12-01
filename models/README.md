# models/

Trained artifacts live here but are **not committed** (see `.gitignore`).
Get them with `python scripts/fetch_models.py` (downloads the `models-v1` GitHub
Release asset) or produce them with stream S1's training scripts.

File names are a contract, defined in `qshield/config.py`:

| File | Content | Paper |
|------|---------|-------|
| `text_tfidf_lr.joblib` | `(TfidfVectorizer, LogisticRegression C=30)` | E1, used in E4 |
| `text_tfidf_svm.joblib` | `(TfidfVectorizer, calibrated LinearSVC C=10)` | E1 |
| `text_distilbert/` | HF `save_pretrained` dir | E1 (optional, GPU) |
| `url_char_lr.joblib` | `(TfidfVectorizer char 2-5, LogisticRegression C=10)` | E2, used in E4 |
| `url_hc_xgb.joblib` | `{"model", "tld_vocab", "feature_names"}` | E2 |
| `manifest.json` | sha256, library versions, test metrics per artifact | |

Without artifacts the app still runs on stub scorers (`/v1/health` shows `stub_*`).
