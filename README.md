# QShield: Multi-Modal Phishing Detection

QShield detects phishing emails whose lure is hidden from text classifiers: in
images (read with OCR) or in QR codes (decoded with zxing-cpp, including
inverted-colour codes and codes written as Unicode half-block text), with the
decoded URL scored by a hostname model and fused with the text score.

Research paper: *QShield: AI-Powered Multi-Modal Phishing Detection with OCR and
QR-Code Analysis* (accepted). The four experiments' outputs are in `experiments/`.

| Exp | Description | Status |
|-----|-------------|--------|
| E1 | Text classifiers: TF-IDF+LR, Linear SVM, DistilBERT | done (outputs) |
| E2 | URL classifiers on hostname features, shortcut removed | done (outputs) |
| E3 | QR decoder robustness under visual evasion | done (outputs) |
| E4 | Evasion blind spot and multi-modal recovery | done (outputs) |

The end-to-end application (React dashboard, Spring Boot backend, FastAPI
inference sidecar) is being built; see [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).

## Quick start (Python package)

```bash
pip install -e ".[visual,serve,dev]"
pytest -q
```
