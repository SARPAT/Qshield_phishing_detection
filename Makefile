# QShield developer commands. `make help` lists them.
SHELL := /bin/bash
PY ?= python3
SIDECAR_PORT ?= 8001
BACKEND_PORT ?= 8080

.PHONY: help install test test-python test-backend sidecar backend frontend demo up down logs clean

help:  ## list targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk -F':.*?## ' '{printf "  %-14s %s\n", $$1, $$2}'

install:  ## pip install the qshield package with serving + test extras
	$(PY) -m pip install -e ".[visual,serve,dev]" -r requirements/s4-serve.txt

test: test-python test-backend  ## run all Python and backend tests

test-python:  ## pytest (skeleton + streams)
	$(PY) -m pytest -q

test-backend:  ## Spring Boot tests (H2, mocked sidecar)
	cd backend && mvn -q -B test

sidecar:  ## run the FastAPI inference sidecar on :8001 (reload on change)
	cd services/inference && $(PY) -m uvicorn qshield_inference.app:app --port $(SIDECAR_PORT) --reload --reload-dir ../../qshield --reload-dir .

backend:  ## run the Spring Boot backend on :8080 with the H2 profile
	cd backend && QSHIELD_INFERENCE_URL=http://localhost:$(SIDECAR_PORT) mvn -q spring-boot:run

frontend:  ## run the Vite dev server on :5173 (proxies /api to :8080)
	cd frontend && npm install && npm run dev

demo:  ## no-Docker demo: sidecar + backend + dashboard in one terminal (Ctrl-C stops all)
	@echo "Starting sidecar :$(SIDECAR_PORT), backend :$(BACKEND_PORT), dashboard :5173 ..."
	@trap 'kill 0' INT TERM EXIT; \
	  (cd services/inference && $(PY) -m uvicorn qshield_inference.app:app --port $(SIDECAR_PORT)) & \
	  (cd backend && QSHIELD_INFERENCE_URL=http://localhost:$(SIDECAR_PORT) mvn -q spring-boot:run) & \
	  (cd frontend && npm install --silent && npm run dev) & \
	  wait

up:  ## docker compose: build and start postgres, sidecar, backend, dashboard
	docker compose up --build -d
	@echo "Dashboard: http://localhost:5173   API: http://localhost:$(BACKEND_PORT)/api/health"

down:  ## docker compose: stop (keeps the database volume)
	docker compose down

logs:  ## docker compose: follow logs
	docker compose logs -f --tail=100

clean:  ## remove build outputs
	rm -rf backend/target .pytest_cache
