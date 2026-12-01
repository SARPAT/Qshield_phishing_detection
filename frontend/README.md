# QShield dashboard (stream S5)

React 18 + Vite + TypeScript. Talks only to the backend `/api/*` contract in
[`docs/api/openapi.yaml`](../docs/api/openapi.yaml); TS types are generated from it
(`npm run gen:api` → `src/api/schema.d.ts`, checked in CI).

| Page | What it shows |
|------|---------------|
| **Scan** (`/`) | One-click demo samples (`/api/samples`), drag-and-drop `.eml`, compose form with image upload and an **Insert text QR** helper (Unicode half-block QR, variant V4) |
| **Result** (`/scans/:id`) | C4 verdict banner, C1 → C4 comparison strip with the config where the verdict flips, plain-language explanation, images with QR bounding boxes and pyzbar vs zxing-cpp chips, OCR text, decoded payloads with URL scores, per-segment bars (Eq. 3), timings, model versions |
| **History** (`/history`) | Paged scan list, verdict filter, “rescued by visual” badge |
| **Stats** (`/stats`) | Totals, phishing/legitimate by day, rescued-by-visual count |
| **Research** (`/research`) | Tables I–IV, McNemar tests and the paper figures with one-line takeaways, read at build time from `experiments/*/outputs` |

## Run

```bash
cd frontend
npm ci
npm run dev:mock     # no backend needed: in-browser mock API on :5173
npm run dev          # real backend: proxies /api to http://localhost:8080 (override with VITE_BACKEND)
npm test             # vitest
npm run build        # type-check + production build to dist/
```

### Mock mode

`npm run dev:mock` (or `npm run build:mock`) swaps the HTTP client for an
in-browser implementation of `/api/*` (`src/mock/`). It renders the V0–V5 demo
emails on a canvas and runs them through a TypeScript mirror of
`qshield/pipeline.py`: C1–C4 routing, max fusion, real QR decoding with jsQR
(“pyzbar” mode does not try inverted images, “zxing-cpp” mode does), and real
half-block text-QR reconstruction. The text and URL scorers are transparent
keyword/lexical heuristics (`src/mock/scorers.ts`), **not** the trained models,
and OCR only knows the text of the synthetic images. The sidebar shows a
“Mock mode” badge. History persists in `localStorage`; first visit seeds a week
of sample scans so Stats is not empty.

## Docker

Build from the **repo root** (the Research page needs `experiments/`):

```bash
docker build -f frontend/Dockerfile -t qshield-frontend .
docker run -p 5173:80 -e BACKEND_URL=http://host.docker.internal:8080 qshield-frontend
# fully offline demo, no backend:
docker build -f frontend/Dockerfile --build-arg VITE_MOCK=true -t qshield-frontend:mock .
```

nginx serves the SPA and proxies `/api/` to `$BACKEND_URL` (default
`http://backend:8080`, the compose service name). For `docker-compose.yml` (S4):

```yaml
frontend:
  build: { context: ., dockerfile: frontend/Dockerfile }
  ports: ["5173:80"]
  environment: { BACKEND_URL: "http://backend:8080" }
  depends_on: [backend]
```
