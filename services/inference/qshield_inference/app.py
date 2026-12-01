"""FastAPI inference sidecar.

Wraps ``qshield.pipeline.build_default_pipeline()``. The pipeline is built once at
startup and shared by all requests. ``QShieldPipeline.analyze_all`` temporarily swaps
its OCR engine for a memoising wrapper, so calls are serialised with a lock.

Run:  uvicorn qshield_inference.app:app --port 8001   (from services/inference)
"""
from __future__ import annotations

import base64
import binascii
import logging
import os
import re
import threading
import time
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from qshield.contracts import EmailImage, ParsedEmail
from qshield.ingest import EmailTooLarge, parse_eml
from qshield.pipeline import QShieldPipeline, build_default_pipeline

log = logging.getLogger("qshield.inference")

MAX_BYTES = int(os.environ.get("QSHIELD_MAX_EML_BYTES", str(25 * 1024 * 1024)))
_URL_RE = re.compile(r"https?://[^\s<>\"')\]]+", re.IGNORECASE)


# ---------------------------------------------------------------- request models
class ComposeImage(BaseModel):
    filename: str | None = None
    contentType: str | None = None
    dataBase64: str


class ComposeRequest(BaseModel):
    """Optional fields may be omitted or null (Java clients send null)."""

    subject: str | None = None
    sender: str | None = None
    bodyText: str
    images: list[ComposeImage] | None = None


# ---------------------------------------------------------------- helpers
def compose_to_email(req: ComposeRequest) -> ParsedEmail:
    images = []
    for i, im in enumerate(req.images or []):
        data = im.dataBase64
        if data.startswith("data:") and "," in data:      # tolerate data: URLs from the browser
            data = data.split(",", 1)[1]
        try:
            raw = base64.b64decode(data, validate=False)
        except (binascii.Error, ValueError) as e:
            raise HTTPException(400, f"images[{i}].dataBase64 is not valid base64") from e
        images.append(EmailImage(im.filename or f"image{i}", im.contentType or "image/png", raw))
    links = list(dict.fromkeys(_URL_RE.findall(req.bodyText)))
    return ParsedEmail(subject=req.subject or "", sender=req.sender or "", body_text=req.bodyText, images=images, links=links)


def email_summary(email: ParsedEmail) -> dict[str, Any]:
    return {
        "subject": email.subject,
        "sender": email.sender,
        "bodyText": email.body_text,
        "imageCount": len(email.images),
        "links": list(email.links),
    }


def _impl_name(obj: Any, *attrs: str) -> str:
    cls = type(obj).__name__
    if cls.lower().startswith(("null", "stub")):
        return f"stub_{cls}"
    for a in attrs:
        v = getattr(obj, a, None)
        if v:
            return str(v)
    return cls


def component_report(pipe: QShieldPipeline) -> dict[str, str]:
    """component -> implementation; names starting with 'stub' mean the real one is not loaded."""
    c = pipe.c
    out = {"text": _impl_name(c.text, "name"), "url": _impl_name(c.url, "name"), "ocr": _impl_name(c.ocr, "name")}
    for key in ("zxing-cpp", "pyzbar", "opencv"):
        dec = c.image_decoders.get(key)
        out[key] = _impl_name(dec, "version", "name") if dec is not None else "stub_missing"
    out["halfblock"] = _impl_name(c.halfblock, "name")
    out["fusion"] = getattr(pipe.fusion, "name", type(pipe.fusion).__name__)
    return out


# ---------------------------------------------------------------- app factory
def create_app(pipeline: QShieldPipeline | None = None) -> FastAPI:
    state: dict[str, Any] = {"pipe": pipeline, "lock": threading.Lock()}

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        if state["pipe"] is None:
            t0 = time.perf_counter()
            state["pipe"] = build_default_pipeline()
            log.info("pipeline loaded in %.0f ms: %s", (time.perf_counter() - t0) * 1000,
                     component_report(state["pipe"]))
        yield

    app = FastAPI(title="QShield inference sidecar", version="0.1.0", lifespan=lifespan)
    origins = [o for o in os.environ.get("QSHIELD_CORS_ORIGINS", "").split(",") if o]
    if origins:
        app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

    def pipe() -> QShieldPipeline:
        if state["pipe"] is None:                      # e.g. TestClient used without lifespan
            state["pipe"] = build_default_pipeline()
        return state["pipe"]

    def run(email: ParsedEmail) -> dict[str, Any]:
        with state["lock"]:
            results = pipe().analyze_all(email)
        return {"email": email_summary(email), "results": {k: v.to_dict() for k, v in results.items()}}

    @app.get("/v1/health")
    def health() -> dict[str, Any]:
        return {"status": "ok", "components": component_report(pipe())}

    async def email_from_upload(request: Request) -> ParsedEmail:
        form = await request.form()
        upload = form.get("eml")
        if upload is None or isinstance(upload, str):
            raise HTTPException(400, "multipart field 'eml' (file) is required")
        raw = await upload.read()
        if not raw:
            raise HTTPException(400, "empty .eml")
        if len(raw) > MAX_BYTES:
            raise HTTPException(413, f".eml larger than {MAX_BYTES} bytes")
        try:
            return parse_eml(raw)
        except EmailTooLarge as e:
            raise HTTPException(413, str(e)) from e
        except Exception as e:
            raise HTTPException(400, f"could not parse .eml: {e}") from e

    @app.post("/v1/extract-images")
    async def extract_images(request: Request) -> dict[str, Any]:
        """S4-internal helper (not in the frozen contract): the images the parser found, in
        ``image_index`` order, so the backend can store them for the evidence view."""
        if not request.headers.get("content-type", "").lower().startswith("multipart/form-data"):
            raise HTTPException(415, "send multipart/form-data with 'eml'")
        email = await email_from_upload(request)
        return {"images": [{"filename": im.filename, "contentType": im.content_type,
                            "dataBase64": base64.b64encode(im.data).decode()} for im in email.images]}

    @app.post("/v1/analyze")
    async def analyze(request: Request) -> JSONResponse:
        ctype = request.headers.get("content-type", "").lower()
        if ctype.startswith("multipart/form-data"):
            email = await email_from_upload(request)
        elif ctype.startswith("application/json"):
            try:
                req = ComposeRequest.model_validate(await request.json())
            except Exception as e:
                raise HTTPException(400, f"invalid compose request: {e}") from e
            email = compose_to_email(req)
        else:
            raise HTTPException(415, "send multipart/form-data with 'eml' or application/json ComposeRequest")
        return JSONResponse(await run_in_threadpool(run, email))

    return app


app = create_app()
