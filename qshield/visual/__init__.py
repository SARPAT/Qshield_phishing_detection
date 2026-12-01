"""Visual segment: OCR + QR decoding + half-block text QR. OWNED BY STREAM S2.

Contracts:
  build_ocr() -> OcrEngine
  build_image_decoders() -> dict[str, QrDecoder]   keys: "zxing-cpp", "pyzbar", "opencv"
  build_halfblock_reader() -> HalfBlockQrReader
Each degrades to a stub (with a warning) if its native dependency is missing.
"""
from __future__ import annotations

import logging
import warnings

from ..interfaces import HalfBlockQrReader, OcrEngine, QrDecoder
from ._stub import NullHalfBlockReader, NullOcr

log = logging.getLogger(__name__)

__all__ = ["build_halfblock_reader", "build_image_decoders", "build_ocr", "component_versions"]


def build_ocr(**kw) -> OcrEngine:
    try:
        from .ocr import TesseractOcr

        return TesseractOcr(**kw)
    except Exception as e:  # noqa: BLE001  ImportError or TesseractNotFoundError
        warnings.warn(f"Tesseract OCR unavailable ({e}); OCR returns empty text. "
                      "Install: apt install tesseract-ocr && pip install pytesseract", RuntimeWarning, stacklevel=2)
        return NullOcr()


def build_image_decoders() -> dict[str, QrDecoder]:
    from .qr import DECODER_CLASSES

    out: dict[str, QrDecoder] = {}
    for key, cls in DECODER_CLASSES.items():
        try:
            out[key] = cls()
        except Exception as e:  # noqa: BLE001
            warnings.warn(f"QR decoder {key} unavailable ({e}); configurations using it see no QR codes.",
                          RuntimeWarning, stacklevel=2)
    return out


def build_halfblock_reader() -> HalfBlockQrReader:
    try:
        from .halfblock import HalfBlockReader

        r = HalfBlockReader()
        if r.decoders:
            return r
        reason = "no QR decoder installed"
    except Exception as e:  # noqa: BLE001
        reason = str(e)
    warnings.warn(f"Half-block QR reader unavailable ({reason}).", RuntimeWarning, stacklevel=2)
    return NullHalfBlockReader()


def component_versions() -> dict[str, str]:
    """Versions for AnalysisResult.model_versions / the /v1/health endpoint."""
    v: dict[str, str] = {}
    ocr = build_ocr()
    v["ocr"] = getattr(ocr, "name", "none")
    for k, d in build_image_decoders().items():
        v[k] = getattr(d, "version", "unknown")
    v["halfblock"] = "halfblock" if not isinstance(build_halfblock_reader(), NullHalfBlockReader) else "none"
    return v
