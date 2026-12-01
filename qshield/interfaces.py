"""Segment interfaces. FROZEN, like contracts.py.

Each workstream provides a concrete class satisfying one of these Protocols.
The pipeline (qshield/pipeline.py) only talks to these Protocols, so stubs and
real implementations are interchangeable.
"""
from __future__ import annotations

from typing import Protocol, runtime_checkable

import numpy as np

from .contracts import DecodedQr, ParsedEmail


@runtime_checkable
class TextScorer(Protocol):
    """Text segment (Section III-C). Returns P(phishing) for each text."""

    name: str        # e.g. "tfidf_lr", "tfidf_svm", "distilbert"

    def predict_proba(self, texts: list[str]) -> np.ndarray: ...


@runtime_checkable
class UrlScorer(Protocol):
    """URL segment (Section III-D). Scores hostnames/URLs; must canonicalise
    internally exactly as in E2 (strip scheme, www., path)."""

    name: str        # e.g. "char_ngram_lr", "hc_xgb"

    def predict_proba(self, urls: list[str]) -> np.ndarray: ...


@runtime_checkable
class OcrEngine(Protocol):
    """Visual segment, OCR part (Tesseract, PSM 6)."""

    def image_to_text(self, image_bgr: np.ndarray) -> str: ...


@runtime_checkable
class QrDecoder(Protocol):
    """Visual segment, QR part. ``name`` is the decoder id used in DecodedQr."""

    name: str        # "zxing-cpp" | "pyzbar" | "opencv"

    def decode_image(self, image_bgr: np.ndarray, image_index: int) -> list[DecodedQr]: ...


@runtime_checkable
class HalfBlockQrReader(Protocol):
    """Detects QR codes written as Unicode half-block text (█ ▀ ▄) in a body,
    reconstructs the module matrix and decodes it."""

    def decode_text(self, body: str) -> list[DecodedQr]: ...


@runtime_checkable
class EmailParser(Protocol):
    def parse_eml(self, raw: bytes) -> ParsedEmail: ...
