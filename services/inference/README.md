# Inference sidecar (stream S4)

FastAPI app wrapping `qshield.pipeline.build_default_pipeline()`. The pipeline is
built once at startup; every request runs all four configurations C1..C4.
Contract: `/v1/*` paths in `docs/api/openapi.yaml`. Port 8001.

| Path | What |
|------|------|
| `GET /v1/health` | `{"status":"ok","components":{...}}`. A component named `stub_*` means the real one is not loaded (no model artifact, no Tesseract, ...). |
| `POST /v1/analyze` | multipart `eml` file, or JSON `ComposeRequest`. Returns `AnalyzeResponse`. 400 bad input, 413 too large, 415 wrong content type. |
| `POST /v1/extract-images` | S4-internal helper, not in the frozen contract: multipart `eml` in, `{"images":[{filename, contentType, dataBase64}]}` out, in `image_index` order. The backend stores these for the evidence view so it never re-implements the parser. |

## Run

```bash
pip install -e ".[visual,serve,dev]"          # from the repo root
sudo apt install tesseract-ocr libzbar0       # real OCR + pyzbar (else stubs)
cd services/inference && uvicorn qshield_inference.app:app --port 8001
curl localhost:8001/v1/health
curl -F eml=@some.eml localhost:8001/v1/analyze
```

Environment: `QSHIELD_MODELS_DIR` (default `models/`), `QSHIELD_TEXT_MODEL`
(`tfidf_lr`), `QSHIELD_MAX_EML_BYTES` (25 MB), `QSHIELD_CORS_ORIGINS` (off; the
browser talks to the backend, not to the sidecar).

Tests: `pytest tests/s4`.
