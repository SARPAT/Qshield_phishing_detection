"""Fallbacks used when a native dependency (tesseract, zbar, zxing-cpp) is missing."""
from __future__ import annotations


class NullOcr:
    name = "none"

    def image_to_text(self, image_bgr):
        return ""


class NullHalfBlockReader:
    name = "none"

    def decode_text(self, body):
        return []
