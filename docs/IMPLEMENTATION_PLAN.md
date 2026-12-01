# QShield end-to-end implementation plan

**Goal:** turn the accepted QShield paper (v7) into a working, demo-ready system for
the internal college presentation: a user uploads or composes an email, and the
dashboard shows text-only detection (C1) next to full QShield (C4), with the OCR
text, decoded QR codes and per-segment scores that explain the verdict. The paper's
four experiments (Tables I to IV) are reproducible from scripts in this repo.

## Where we start

* The repo holds only experiment **outputs** (`experiments/e*/outputs`). The code
  lives as Colab cells in the project context file
  (`/mnt/project-files/AI phishing detection final year project-2026-12-01.md`),
  under headings like `# E2 · Cell 2 — ...`. Those cells are the reference
  implementation; each stream ports its cells into modules and scripts.
* Trained models sit in the team's Google Drive (`qshield_models/`), not in git.
  They are retrained from scripts (TF-IDF models take minutes on a CPU).
* Committed split indices (`experiments/e1_text/outputs/split_indices.json`) pin
  the E1 split; the E2 split is deterministic (`GroupShuffleSplit`, seed 42).

## Architecture (as locked in the synopsis)

```
React dashboard (S5)  ──/api──▶  Spring Boot backend (S4)  ──/v1──▶  FastAPI inference sidecar (S4)
      :5173                        :8080, PostgreSQL/H2                 :8001, wraps qshield.pipeline
                                                                                │
                      qshield (Python package, skeleton in this PR)  ◀──────────┘
                        ├─ ingest/   .eml parsing                       (S2)
                        ├─ visual/   Tesseract OCR, zxing-cpp/pyzbar/OpenCV, half-block text QR   (S2)
                        ├─ text/     TF-IDF+LR (default), SVM, DistilBERT  (S1)
                        ├─ url/      char n-gram LR (default), HC+XGB      (S1)
                        ├─ data/     dataset loading, cleaning, splits     (S1)
                        ├─ pipeline.py + fusion.py  C1..C4 routing, max fusion Eq. 3  (skeleton)
                        ├─ eval/     metrics, McNemar, tables, learned fusion  (S3)
                        └─ synth/    E3 QR variants, E4 email variants, demo .eml samples  (S3)
```

Paper-faithful defaults: text model `tfidf_lr`, URL model `char_ngram_lr`, URL
segment scores only URLs recovered from QR codes, max fusion, threshold 0.5. Every
scan runs all four configurations so the UI can show the evasion gap live.

## Frozen shared interfaces (this PR)

| File | What it fixes |
|------|---------------|
| `qshield/contracts.py` | `ParsedEmail`, `SegmentResult` (with `applicable`), `DecodedQr`, `OcrResult`, `AnalysisResult`, `DetectorConfig` C1..C4 |
| `qshield/interfaces.py` | Protocols: `TextScorer`, `UrlScorer`, `OcrEngine`, `QrDecoder`, `HalfBlockQrReader`, `EmailParser` |
| `qshield/pipeline.py`, `qshield/fusion.py` | Routing per configuration, Eq. 3 max fusion, `analyze_all()` |
| `qshield/config.py`, `models/README.md` | Model artifact file names (producer S1, consumers all) |
| Factory functions in each segment package | `load_text_scorer`, `load_url_scorer`, `build_ocr`, `build_image_decoders`, `build_halfblock_reader`, `build_parser`/`parse_eml`. Stubs today; each stream replaces the body inside its own package. |
| `docs/api/openapi.yaml` | Sidecar `/v1/*` and backend `/api/*` REST contract |
| `demo_samples/README.md` | `index.json` format for demo emails |
| `tests/test_skeleton.py` | End-to-end smoke test on stubs; must stay green in every stream |

**Rules.** A stream edits only the paths it owns. Changing a frozen file needs its
own small PR that all streams agree on. New Python dependencies go into
`requirements/<stream>.txt`, not `pyproject.toml`. New CI goes into a new workflow
file, not `ci-python.yml`. Branch per stream off `main` after this PR merges.

## Workstreams

### S1: Data and text/URL models
* **Goal:** reproducible data prep and training for the text and URL segments, real
  scorers behind the factory functions, published model artifacts.
* **Owns:** `qshield/data/`, `qshield/text/`, `qshield/url/`, `scripts/prepare_data.py`,
  `scripts/train_text.py`, `scripts/train_url.py`, `scripts/train_distilbert.py`,
  `scripts/fetch_models.py`, `experiments/e1_text/` and `experiments/e2_url/` (scripts
  only; keep existing outputs), `tests/s1/`, `requirements/s1-models.txt`.
* **Port from context file:** E1 Cells 2, 3, 3b, 4a, 4b-v2, 5-v2; E2 Cells 1, 2, 3,
  3-resume; E4 Cell 1 (canonicalisation + model reload).
* **Depends on:** `TextScorer`, `UrlScorer`, artifact names in `qshield/config.py`.
* **Done when:**
  1. `prepare_data.py` rebuilds exactly 17,513 emails (12,259/2,627/2,627 using the
     committed split indices) and 219,036 hosts (155,670/29,660/33,706); asserts fail
     otherwise.
  2. `train_text.py` gives TF-IDF+LR test F1 ≈ 0.980 and SVM ≈ 0.979;
     `train_url.py` gives char n-gram LR F1 ≈ 0.82 (A) / ≈ 0.58 (B) and HC+XGB ≈ 0.815.
     Metrics written to `models/manifest.json` with sha256 and library versions.
  3. Artifacts uploaded as GitHub Release `models-v1`; `fetch_models.py` downloads
     and verifies them.
  4. `load_text_scorer`/`load_url_scorer` load real models, fall back to stubs with a
     warning; `QSHIELD_TEXT_MODEL=distilbert` switches text model if present.
  5. `train_distilbert.py` exists and works on a GPU (running it is optional for the demo).
* **Needs the person's machine:** yes. This cloud environment cannot reach
  huggingface.co or archive.ics.uci.edu, so data download and training run through
  Remote Control on the person's computer (or after those hosts are allowed in the
  environment's network settings). DistilBERT needs a GPU or Colab.

### S2: Visual segment and email ingestion
* **Goal:** the parts of QShield that read what text classifiers cannot see.
* **Owns:** `qshield/visual/`, `qshield/ingest/`, `tests/s2/`, `requirements/s2-visual.txt`.
* **Port from context file:** E3 Cell 2 (decoders, `ascii_to_img` half-block path,
  optional normalisation cascade), E4 Cells 2/2c (Tesseract PSM 6 OCR usage).
* **Depends on:** `OcrEngine`, `QrDecoder`, `HalfBlockQrReader`, `EmailParser`,
  `ParsedEmail`, `DecodedQr` (with `bbox` for the UI overlay).
* **Done when:**
  1. `build_image_decoders()` returns `zxing-cpp`, `pyzbar`, `opencv` decoders that
     return payload + bbox; unit tests generate plain, inverted, logo, styled QR codes
     and reproduce the E3 pattern (zxing reads all; pyzbar reads no inverted code).
  2. Half-block reader finds one or more `█▀▄` blocks in a body, rebuilds the module
     matrix and decodes it; round-trip test with `qrcode`'s ASCII output.
  3. Tesseract OCR (PSM 6) with sensible upscaling for small images; test on a
     rendered lure image.
  4. `.eml` parser handles multipart/alternative + related, inline `cid:` images,
     attachments, base64/quoted-printable, charsets, HTML-only mail (HTML to text),
     and caps sizes. Tests with fixture .eml files.
  5. Everything degrades to a stub with a warning when a native library is missing.
* **Needs the person's machine:** no (tesseract and libzbar install with apt here).

### S3: Experiments, synthetic data, evaluation, demo samples
* **Goal:** reproduce Tables I to IV from scripts, generate the demo emails, and add
  the paper's "future work" learned fusion as a measured extra.
* **Owns:** `qshield/eval/`, `qshield/synth/`, `experiments/e3_qr/` and
  `experiments/e4_evasion/` (scripts; keep existing outputs), `experiments/README.md`,
  `demo_samples/` contents, `docs/RESULTS.md`, `tests/s3/`, `requirements/s3-experiments.txt`.
* **Port from context file:** E1 Cell 5-v2 (metrics, McNemar), E3 Cells 1 (v2), 2,
  2-fix; E4 Cells 2c and 3.
* **Depends on:** `QShieldPipeline.analyze()` with `DetectorConfig` (E4 uses the
  pipeline, so it automatically uses S1/S2 implementations once merged), S1's
  `prepare_data.py` outputs for E4 sampling, model artifacts from `models-v1`.
* **Done when:**
  1. `qshield.eval.metrics` (precision/recall/F1/FPR/ROC-AUC, exact McNemar Eq. 6) with tests.
  2. `experiments/e3_qr/run.py` regenerates Table III (5,000 codes) and its figure;
     `experiments/e4_evasion/run.py` regenerates Table IV and the heatmap through the
     pipeline; `docs/RESULTS.md` compares each number with the paper.
  3. `python -m qshield.synth.demo_samples` writes ~12 `.eml` files (V0 to V5, phishing
     and legitimate) plus `index.json`, using test-split or `*.example` hosts only.
  4. Stretch: learned fusion (logistic regression on `[p_text, p_url, url_applicable]`)
     as a `Fusion` implementation, trained on a disjoint E4-style sample, with recall/FPR
     against max fusion reported in `docs/RESULTS.md`.
* **Needs the person's machine:** partly. Metrics, generators and demo samples (with
  `*.example` hosts) run here; full E3/E4 reruns need the datasets (same network block
  as S1). Run those on the person's machine or after S1 publishes data access.

### S4: Serving: inference sidecar, Spring Boot backend, deployment
* **Goal:** the running application behind the dashboard.
* **Owns:** `services/inference/`, `backend/`, `docker-compose.yml`, `deploy/`,
  `.github/workflows/ci-backend.yml`, `Makefile`, `tests/s4/`, `requirements/s4-serve.txt`.
* **Depends on:** `build_default_pipeline()`, `analyze_all()`, `parse_eml()`,
  `AnalysisResult.to_dict()`, `docs/api/openapi.yaml`, `demo_samples/index.json`.
* **Done when:**
  1. FastAPI sidecar implements `/v1/health` and `/v1/analyze` (multipart .eml and JSON
     compose) exactly per the OpenAPI file; loads the pipeline once at startup; tests
     with `httpx` against stubs.
  2. Spring Boot 3 (Java 21) implements every `/api/*` path: stores scans (email
     summary, raw images, all four results as JSON) in PostgreSQL (H2 profile for local
     dev), lists/filters history, stats incl. `rescuedByVisual`, serves demo samples,
     CORS for the dev server. Integration tests with a mocked sidecar.
  3. `docker compose up` starts postgres, sidecar, backend and the frontend image
     (built from S5's `frontend/Dockerfile`); `make demo` documents a no-Docker path
     (uvicorn + `mvn spring-boot:run` + `npm run dev`).
* **Needs the person's machine:** no for building and tests. Docker on the person's
  laptop is the likely demo host.

### S5: React dashboard
* **Goal:** a clean demo UI that makes the paper's result visible in 30 seconds.
* **Owns:** `frontend/` (including `frontend/Dockerfile`), `.github/workflows/ci-frontend.yml`.
* **Depends on:** `/api/*` in `docs/api/openapi.yaml` only (generate TS types from it).
  Paper figures/tables are read from `experiments/*/outputs` at build time.
* **Done when:**
  1. **Scan** page: drag-and-drop `.eml`, a compose form (body, image upload, "insert
     text QR" helper), and one-click demo sample buttons from `/api/samples`.
  2. **Result** page: verdict banner (C4), a C1 to C4 comparison strip showing where
     text-only fails, per-segment score bars, OCR text, decoded QR payloads with a bbox
     overlay on the image, URL scores, timings.
  3. **History** and **Stats** pages (counts, phishing by day, "rescued by visual").
  4. **Research** page: Tables I to IV and the paper figures, with one-line takeaways.
  5. Mock mode (`npm run dev:mock`) with fixtures, so it works with no backend;
     builds with `npm run build`; responsive; light and dark.
* **Needs the person's machine:** no.

## Order and integration

All five streams start right after this PR merges; stubs mean nobody waits.
S1 artifacts (`models-v1`) and S2 decoders are the two things the others pick up
when they land, with no code change on their side. When all streams merge, this
thread runs the integration pass: `docker compose up`, scan every demo sample,
check C1 vs C4 on V1 to V5, fold `requirements/*.txt` into `pyproject.toml`, and
write `docs/DEMO.md` (a five-minute demo script for the presentation).

## Risks

* **Data access from the cloud is blocked** (Hugging Face, UCI). Mitigation: S1 and
  the E3/E4 reruns use the person's machine; everything else runs on stubs or
  synthetic `*.example` data.
* **Pickle compatibility:** scikit-learn pickles break across minor versions. S1 pins
  the exact versions in `models/manifest.json`; the sidecar image pins the same.
* **E2/E4 numbers may differ in the third decimal** (liblinear randomness; E4 Cell 1
  saw 0.8201 vs 0.8212). `docs/RESULTS.md` reports both and explains.
* **Demo-day fragility:** keep `demo_samples/` and models baked into the Docker images
  so the demo runs offline.
