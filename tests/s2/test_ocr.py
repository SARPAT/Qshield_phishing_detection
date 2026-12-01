import numpy as np
import pytest

from qshield.visual import build_ocr
from qshield.visual._stub import NullOcr

from .helpers import pil_to_bgr, render_lure

OCR = build_ocr()
pytestmark = pytest.mark.skipif(isinstance(OCR, NullOcr), reason="tesseract missing")

LURE = ("Your mailbox password expires today. Verify your account immediately "
        "to avoid suspension of email services. IT Helpdesk")


def _words(s):
    return {w.strip(".,").lower() for w in s.split()}


def test_ocr_reads_rendered_lure():
    txt = OCR.image_to_text(pil_to_bgr(render_lure(LURE)))
    expected = _words(LURE)
    assert len(expected & _words(txt)) / len(expected) >= 0.85, txt


def test_ocr_upscales_small_images():
    small = pil_to_bgr(render_lure("Verify your account password now", size=9, width_chars=80))
    assert small.shape[0] < 60
    assert OCR.prepare(small).shape[0] > small.shape[0] * 2
    assert {"verify", "account", "password"} <= _words(OCR.image_to_text(small))


def test_ocr_dark_background_and_empty():
    img = 255 - pil_to_bgr(render_lure("Urgent: confirm your password"))
    assert {"confirm", "password"} <= _words(OCR.image_to_text(img))
    assert OCR.image_to_text(np.full((50, 50, 3), 255, np.uint8)) == ""
    assert OCR.image_to_text(np.zeros((0, 0, 3), np.uint8)) == ""
    assert OCR.name.startswith("tesseract-")
