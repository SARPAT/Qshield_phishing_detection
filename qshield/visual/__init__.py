"""Visual segment: OCR + QR decoding + half-block text QR. OWNED BY STREAM S2.

Contracts:
  build_ocr() -> OcrEngine
  build_image_decoders() -> dict[str, QrDecoder]   keys: "zxing-cpp", "pyzbar", "opencv"
  build_halfblock_reader() -> HalfBlockQrReader
Each must degrade to a stub (with a warning) if its native dependency is missing.
"""
from __future__ import annotations

from ..interfaces import HalfBlockQrReader, OcrEngine, QrDecoder
from ._stub import NullHalfBlockReader, NullOcr


def build_ocr() -> OcrEngine:
    return NullOcr()


def build_image_decoders() -> dict[str, QrDecoder]:
    return {}


def build_halfblock_reader() -> HalfBlockQrReader:
    return NullHalfBlockReader()
