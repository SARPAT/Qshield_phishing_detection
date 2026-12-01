"""Stock QR decoders exactly as E3 benchmarks them: standard library usage on a
plain grayscale image, first result only, no preprocessing.

This is a benchmark of the libraries, deliberately independent of the
production decoders in ``qshield.visual`` (stream S2).
"""
from __future__ import annotations

import numpy as np


def d_pyzbar(gray: np.ndarray) -> str:
    try:
        from pyzbar.pyzbar import decode

        r = decode(gray)
        return r[0].data.decode("utf-8", "ignore") if r else ""
    except Exception:
        return ""


_CV = None


def d_opencv(gray: np.ndarray) -> str:
    global _CV
    try:
        import cv2

        if _CV is None:
            _CV = cv2.QRCodeDetector()
        s, _, _ = _CV.detectAndDecode(gray)
        return s or ""
    except Exception:
        return ""


def d_zxing(gray: np.ndarray) -> str:
    try:
        import zxingcpp

        r = zxingcpp.read_barcodes(gray)
        return r[0].text if r else ""
    except Exception:
        return ""


STOCK = {"pyzbar": d_pyzbar, "opencv": d_opencv, "zxing-cpp": d_zxing}


def versions() -> dict[str, str]:
    import importlib.metadata as md

    out = {}
    for name, dist in [("opencv", "opencv-python-headless"), ("zxing-cpp", "zxing-cpp"), ("pyzbar", "pyzbar")]:
        try:
            out[name] = md.version(dist)
        except md.PackageNotFoundError:
            out[name] = "missing"
    if out.get("opencv") == "missing":
        try:
            import cv2

            out["opencv"] = cv2.__version__
        except ImportError:
            pass
    return out
