# Backend (stream S4)

Spring Boot 3 / Java 21. Persists scans (PostgreSQL via docker-compose, H2 for
local dev), proxies analysis to the inference sidecar, serves `demo_samples/`.
Contract: `/api/*` paths in `docs/api/openapi.yaml`. Port 8080.
