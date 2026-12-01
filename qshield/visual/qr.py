"""Image QR decoders (Section III-E, E3).

Three interchangeable decoders that satisfy ``qshield.interfaces.QrDecoder``:

* ``ZxingDecoder``  (zxing-cpp)  QShield's decoder, reads inverted/coloured codes.
* ``PyzbarDecoder`` (ZBar)       the common Python baseline used by C3. Blind to
                                 light-on-dark codes, which is the E3 finding.
* ``OpenCvDecoder`` (cv2.QRCodeDetector) second baseline.

Each one is used the "stock" way, exactly as in E3 Cell 2: grayscale input,
no pre-processing. That keeps the C3 vs C4 comparison faithful to the paper.
``normalization_cascade`` ports the optional E3 normalisation cascade for
callers who want maximum recall on degraded images (not used by C1..C4).

All decoders return every QR code in the image with its 4 corner points
(clockwise from top-left, image pixels) for the dashboard overlay.
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Iterator

import numpy as np

from ..contracts import DecodedQr, QrSource
from ._img import bbox_int, otsu, to_gray

log = logging.getLogger(__name__)


def _dedupe(found: list[DecodedQr]) -> list[DecodedQr]:
    seen, out = set(), []
    for q in found:
        key = (q.payload, tuple(map(tuple, q.bbox)) if q.bbox else None)
        if q.payload and key not in seen:
            seen.add(key)
            out.append(q)
    return out


class ZxingDecoder:
    name = "zxing-cpp"

    def __init__(self, qr_only: bool = True):
        import zxingcpp

        self._z = zxingcpp
        self._formats = None
        if qr_only:
            fmts = [getattr(zxingcpp.BarcodeFormat, n) for n in ("QRCode", "MicroQRCode", "RMQRCode")
                    if hasattr(zxingcpp.BarcodeFormat, n)]
            if fmts:
                self._formats = self._combine(fmts)

    def _combine(self, fmts):
        import warnings

        try:   # zxing-cpp >= 3 takes a list; 2.x needs the bitwise-or of BarcodeFormat flags
            self._z.read_barcodes(np.full((8, 8), 255, np.uint8), formats=list(fmts))
            return list(fmts)
        except TypeError:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", DeprecationWarning)
                f = fmts[0]
                for x in fmts[1:]:
                    f = f | x
                return f

    @property
    def version(self) -> str:
        try:
            from importlib.metadata import version

            return version("zxing-cpp")
        except Exception:  # noqa: BLE001  # pragma: no cover
            return "unknown"

    def read(self, gray: np.ndarray) -> list[tuple[str, list[list[int]]]]:
        kw = {"formats": self._formats} if self._formats is not None else {}
        try:
            res = self._z.read_barcodes(gray, **kw)
        except Exception as e:  # noqa: BLE001  never let one bad image break a scan
            log.debug("zxing-cpp failed: %s", e)
            return []
        out = []
        for r in res:
            p = r.position
            pts = [(p.top_left.x, p.top_left.y), (p.top_right.x, p.top_right.y),
                   (p.bottom_right.x, p.bottom_right.y), (p.bottom_left.x, p.bottom_left.y)]
            out.append((r.text, bbox_int(pts)))
        return out

    def decode_image(self, image_bgr: np.ndarray, image_index: int) -> list[DecodedQr]:
        g = to_gray(image_bgr)
        return _dedupe([DecodedQr(t, QrSource.IMAGE, self.name, image_index, bb) for t, bb in self.read(g)])


class PyzbarDecoder:
    name = "pyzbar"

    def __init__(self):
        from pyzbar import pyzbar  # raises ImportError if libzbar0 is missing

        self._p = pyzbar
        self._symbols = [pyzbar.ZBarSymbol.QRCODE]

    @property
    def version(self) -> str:
        try:
            from importlib.metadata import version

            return version("pyzbar")
        except Exception:  # noqa: BLE001  # pragma: no cover
            return "unknown"

    def read(self, gray: np.ndarray) -> list[tuple[str, list[list[int]]]]:
        try:
            res = self._p.decode(gray, symbols=self._symbols)
        except Exception as e:  # noqa: BLE001
            log.debug("pyzbar failed: %s", e)
            return []
        out = []
        for r in res:
            poly = [(pt.x, pt.y) for pt in r.polygon]
            if len(poly) != 4:
                x, y, w, h = r.rect
                poly = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
            out.append((r.data.decode("utf-8", "replace"), bbox_int(_order_corners(poly))))
        return out

    def decode_image(self, image_bgr: np.ndarray, image_index: int) -> list[DecodedQr]:
        g = to_gray(image_bgr)
        return _dedupe([DecodedQr(t, QrSource.IMAGE, self.name, image_index, bb) for t, bb in self.read(g)])


class OpenCvDecoder:
    name = "opencv"

    def __init__(self):
        import cv2

        self._cv2 = cv2
        self._det = cv2.QRCodeDetector()

    @property
    def version(self) -> str:
        return self._cv2.__version__

    def read(self, gray: np.ndarray) -> list[tuple[str, list[list[int]]]]:
        out = []
        try:
            ok, texts, points, _ = self._det.detectAndDecodeMulti(gray)
            if ok and points is not None:
                out = [(t, bbox_int(p)) for t, p in zip(texts, points) if t]
        except Exception as e:  # noqa: BLE001
            log.debug("opencv multi failed: %s", e)
        if not out:
            try:
                t, points, _ = self._det.detectAndDecode(gray)
                if t:
                    out = [(t, bbox_int(points.reshape(-1, 2)) if points is not None else None)]
            except Exception as e:  # noqa: BLE001
                log.debug("opencv failed: %s", e)
        return out

    def decode_image(self, image_bgr: np.ndarray, image_index: int) -> list[DecodedQr]:
        g = to_gray(image_bgr)
        return _dedupe([DecodedQr(t, QrSource.IMAGE, self.name, image_index, bb) for t, bb in self.read(g)])


def _order_corners(pts) -> list[tuple[float, float]]:
    """Order 4 points clockwise starting top-left (pyzbar returns them in scan order)."""
    a = np.asarray(pts, dtype=float)
    s, d = a.sum(1), np.diff(a, axis=1).ravel()
    return [tuple(a[np.argmin(s)]), tuple(a[np.argmin(d)]), tuple(a[np.argmax(s)]), tuple(a[np.argmax(d)])]


# ---- optional normalisation cascade (E3 Cell 2) --------------------------------------
def _transforms(img: np.ndarray) -> Iterator[tuple[str, np.ndarray, float]]:
    """(name, image, scale) where scale maps transformed coords back to the input."""
    import cv2

    g = to_gray(img)
    yield "raw_gray", g, 1.0
    yield "gray_otsu", otsu(g), 1.0
    yield "invert_otsu", 255 - otsu(g), 1.0
    if img.ndim == 3 and img.shape[2] >= 3:
        b = otsu(np.ascontiguousarray(img[..., :3].min(axis=2)))
        yield "chan_min_otsu", b, 1.0
        yield "chan_max_invert", 255 - otsu(np.ascontiguousarray(img[..., :3].max(axis=2))), 1.0
    else:
        b = otsu(g)
    for k in (3, 5, 7):
        yield f"close{k}", 255 - cv2.morphologyEx(255 - b, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)), 1.0
    yield "median5_otsu", otsu(cv2.medianBlur(g, 5)), 1.0


def normalization_cascade(img: np.ndarray, decoders: list, image_index: int = 0) -> tuple[list[DecodedQr], str]:
    """Try each transform with each decoder until something decodes.

    Returns (codes, step_name). Ported from E3 Cell 2; E3 found zxing-cpp alone
    already reads 100% of the clean variants, so this is a robustness option,
    not part of the paper's C4.
    """
    for step, x, _ in _transforms(img):
        for dec in decoders:
            got = [DecodedQr(t, QrSource.IMAGE, dec.name, image_index, bb) for t, bb in dec.read(x)]
            got = _dedupe(got)
            if got:
                return got, step
    return [], "none"


class CascadeDecoder:
    """QrDecoder wrapper that runs ``normalization_cascade`` over several decoders."""

    name = "cascade"

    def __init__(self, decoders: list):
        self.decoders = decoders

    def decode_image(self, image_bgr: np.ndarray, image_index: int) -> list[DecodedQr]:
        return normalization_cascade(image_bgr, self.decoders, image_index)[0]


DECODER_CLASSES: dict[str, Callable[[], object]] = {
    "zxing-cpp": ZxingDecoder,
    "pyzbar": PyzbarDecoder,
    "opencv": OpenCvDecoder,
}
