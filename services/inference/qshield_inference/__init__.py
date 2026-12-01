"""QShield inference sidecar (stream S4): FastAPI app exposing /v1 per docs/api/openapi.yaml."""
from .app import create_app

__all__ = ["create_app"]
