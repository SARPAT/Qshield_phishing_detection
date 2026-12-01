import pytest

import qshield.visual as V
from qshield.visual import qr
from qshield.visual._stub import NullHalfBlockReader, NullOcr


def _boom(*a, **k):
    raise ImportError("native lib missing")


def test_everything_degrades_to_stubs_with_warnings(monkeypatch):
    monkeypatch.setattr(qr, "DECODER_CLASSES", {"zxing-cpp": _boom, "pyzbar": _boom, "opencv": _boom})
    import qshield.visual.ocr as ocr_mod

    monkeypatch.setattr(ocr_mod, "TesseractOcr", _boom)
    with pytest.warns(RuntimeWarning):
        assert V.build_image_decoders() == {}
    with pytest.warns(RuntimeWarning):
        assert isinstance(V.build_ocr(), NullOcr)
    with pytest.warns(RuntimeWarning):
        r = V.build_halfblock_reader()
    assert isinstance(r, NullHalfBlockReader) and r.decode_text("█" * 100) == []
