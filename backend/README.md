# Backend (stream S4)

Spring Boot 3.4 / Java 21. Persists scans (PostgreSQL via docker-compose, H2 for
local dev), proxies analysis to the inference sidecar, serves `demo_samples/`.
Contract: `/api/*` paths in `docs/api/openapi.yaml`. Port 8080.

| Path | What |
|------|------|
| `GET /api/health` | `status` UP, or DEGRADED when the sidecar is down, plus the sidecar's `/v1/health` |
| `POST /api/scans` | multipart `eml` or JSON `ComposeRequest`; 201 with the full `Scan` (all four C1..C4 results) |
| `GET /api/scans?page&size&verdict` | history, newest first, summaries only |
| `GET /api/scans/{id}` | full scan |
| `GET /api/scans/{id}/images/{index}` | raw bytes of image `index` (same index as `image_index` in OCR/QR evidence) |
| `GET /api/samples`, `POST /api/samples/{name}/scan` | demo emails listed in `demo_samples/index.json` |
| `GET /api/stats` | totals, `rescuedByVisual` (C1 legitimate but C4 phishing), per-day counts for the last 30 days |

Stored per scan: summary columns (C4 verdict/score, C1 verdict), the email summary
and all four results as JSON text exactly as the sidecar returned them, and the
email's images (fetched from the sidecar's `/v1/extract-images`, so indices match).

## Run

```bash
mvn spring-boot:run                                   # H2 file DB in target/, sidecar at localhost:8001
SPRING_PROFILES_ACTIVE=postgres QSHIELD_DB_URL=jdbc:postgresql://localhost:5432/qshield mvn spring-boot:run
mvn test                                              # H2 + mocked sidecar
```

Settings (env): `QSHIELD_INFERENCE_URL`, `QSHIELD_SAMPLES_DIR` (default `../demo_samples`),
`QSHIELD_CORS_ORIGINS` (default Vite dev server), `QSHIELD_DB_URL/USER/PASSWORD`
(postgres profile), `PORT`. The schema is created by Hibernate (`ddl-auto: update`).
