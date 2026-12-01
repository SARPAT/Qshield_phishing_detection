"""Reference visual components, ported verbatim from the paper's E4 cells.

``experiments/e4_evasion/run.py --reference-visual`` swaps these in for the
``qshield.visual`` factories, so E4 can be reproduced exactly as published
even before (or independently of) stream S2's production implementations:

* OCR: Tesseract, ``--psm 6``, on the image as is (E4 Cell 2c)
* image QR: first result of stock zxing-cpp / pyzbar on grayscale (E4 Cell 2c)
* half-block text QR: ``ascii_to_img`` + zxing-cpp, when > 50 block chars (E4 Cell 2c)
"""
from __future__ import annotations

import numpy as np

from ..contracts import DecodedQr, QrSource
from ..synth.qr_variants import ascii_to_img
from .stock_decoders import d_pyzbar, d_zxing

_BLOCKS = "█▀▄"


class TesseractPsm6:
    def __init__(self, timeout: int = 30):
        self.timeout = timeout

    def image_to_text(self, image_bgr: np.ndarray) -> str:
        import cv2
        import pytesseract

        try:
            rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
            return pytesseract.image_to_string(rgb, config="--psm 6", timeout=self.timeout)
        except Exception:
            return ""


class _StockDecoder:
    def __init__(self, name: str, fn):
        self.name, self._fn = name, fn

    def decode_image(self, image_bgr: np.ndarray, image_index: int) -> list[DecodedQr]:
        import cv2

        s = self._fn(cv2.cvtColor(image_bgr, cv2.COLOR_BGR2GRAY))
        return [DecodedQr(s, QrSource.IMAGE, self.name, image_index)] if s else []


class ReferenceHalfBlockReader:
    def decode_text(self, body: str) -> list[DecodedQr]:
        lines = [ln for ln in body.split("\n") if any(c in _BLOCKS for c in ln)]
        block = "\n".join(lines)
        if sum(c in _BLOCKS for c in block) <= 50:
            return []
        s = d_zxing(ascii_to_img(block))
        return [DecodedQr(s, QrSource.TEXT, "halfblock")] if s else []


def reference_visual():
    """(ocr, image_decoders, halfblock) as in the paper."""
    return (TesseractPsm6(),
            {"zxing-cpp": _StockDecoder("zxing-cpp", d_zxing), "pyzbar": _StockDecoder("pyzbar", d_pyzbar)},
            ReferenceHalfBlockReader())
