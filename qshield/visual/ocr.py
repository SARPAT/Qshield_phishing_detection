"""Tesseract OCR for the visual segment (Section III-E, E4 Cell 2c).

Uses page segmentation mode 6 ("assume a single uniform block of text"), as in
the paper. Small images are upscaled (Tesseract wants roughly 20-30 px tall
glyphs); huge images are downscaled to bound latency.
"""
from __future__ import annotations

import logging
import os

import numpy as np

from ._img import to_gray

log = logging.getLogger(__name__)


class TesseractOcr:
    def __init__(self, psm: int = 6, lang: str = "eng", timeout: float = 30.0,
                 min_side: int = 600, max_side: int = 4000, max_upscale: float = 4.0):
        import pytesseract

        self._t = pytesseract
        self.version = str(pytesseract.get_tesseract_version())   # raises if the binary is missing
        self.name = f"tesseract-{self.version.split()[0]}"
        self.psm, self.lang, self.timeout = psm, lang, timeout
        self.min_side, self.max_side, self.max_upscale = min_side, max_side, max_upscale
        # Tesseract's OpenMP threads fight each other under concurrent requests (seen in E4 Cell 2).
        os.environ.setdefault("OMP_THREAD_LIMIT", "1")

    def prepare(self, image_bgr: np.ndarray) -> np.ndarray:
        import cv2

        g = to_gray(image_bgr)
        h, w = g.shape[:2]
        if min(h, w) == 0:
            return g
        scale = 1.0
        if max(h, w) > self.max_side:
            scale = self.max_side / max(h, w)
        elif min(h, w) < self.min_side:
            scale = min(self.max_upscale, self.min_side / min(h, w))
            scale = min(scale, self.max_side / max(h, w))
        if abs(scale - 1.0) > 0.05:
            interp = cv2.INTER_CUBIC if scale > 1 else cv2.INTER_AREA
            g = cv2.resize(g, None, fx=scale, fy=scale, interpolation=interp)
        # light text on a dark background reads far better inverted
        if float(g.mean()) < 110:
            g = 255 - g
        return g

    def image_to_text(self, image_bgr: np.ndarray) -> str:
        if image_bgr is None or getattr(image_bgr, "size", 0) == 0:
            return ""
        try:
            g = self.prepare(image_bgr)
            txt = self._t.image_to_string(g, lang=self.lang, config=f"--psm {self.psm}", timeout=self.timeout)
        except Exception as e:  # noqa: BLE001  (timeouts, corrupt images)
            log.warning("OCR failed: %s", e)
            return ""
        return "\n".join(ln.rstrip() for ln in txt.strip().splitlines() if ln.strip())
