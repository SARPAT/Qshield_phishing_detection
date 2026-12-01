# Inference sidecar. Build from the repo root:  docker build -f services/inference/Dockerfile .
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    QSHIELD_MODELS_DIR=/srv/models
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr libzbar0 libglib2.0-0 \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /srv
COPY pyproject.toml README.md ./
COPY qshield ./qshield
COPY requirements ./requirements
RUN pip install ".[visual,serve]" -r requirements/s4-serve.txt
# Trained artifacts (models/*.joblib from stream S1) are baked in so the demo runs offline.
# With an empty models/ the pipeline falls back to stub scorers and /v1/health says so.
COPY models ./models
COPY services/inference/qshield_inference ./qshield_inference

EXPOSE 8001
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/v1/health', timeout=4)"
CMD ["uvicorn", "qshield_inference.app:app", "--host", "0.0.0.0", "--port", "8001"]
