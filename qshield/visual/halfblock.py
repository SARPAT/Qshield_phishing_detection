"""Half-block text QR reader (Section III-E, "text path").

Attackers can draw a QR code with Unicode block characters (``█ ▀ ▄`` and spaces)
directly in the email body, so there is no image for an image-only scanner to
look at. Each character encodes two vertically stacked modules:

    "█" = dark/dark   "▀" = dark/light   "▄" = light/dark   " " = light/light

This reader finds every such block in a body, rebuilds the module matrix,
renders a clean bitmap (``ascii_to_img`` from E3/E4) and decodes it with
zxing-cpp (pyzbar as a fallback). It also accepts the common "full block only"
style where each line is one module row and dark modules are "█" or "██".
"""
from __future__ import annotations

import logging
import re

import numpy as np

from ..contracts import DecodedQr, QrSource
from ._img import pad

log = logging.getLogger(__name__)

DARK_TOP = set("█▀")
DARK_BOTTOM = set("█▄")
BLOCK_CHARS = set("█▀▄")
# Light characters that renderers commonly substitute for a plain space.
LIGHT_CHARS = set("               　")
MIN_BLOCK_CHARS = 50          # same guard as E3/E4 (sum(c in "█▀▄") > 50)
MIN_LINES = 5                 # a version-1 QR is 21 modules = 11 half-block lines
_QUOTE = re.compile(r"^(?:\s*>)+ ?")   # "> " reply quoting


def _qr_line(line: str) -> str | None:
    """Return the line normalised (quote prefix removed, light chars -> ' ') if it can be a QR row."""
    s = _QUOTE.sub("", line.rstrip("\r"))
    if not any(c in BLOCK_CHARS for c in s):
        return None
    s = "".join(" " if c in LIGHT_CHARS or c == "\t" else c for c in s)
    if any(c not in BLOCK_CHARS and c != " " for c in s):
        return None
    return s


def find_blocks(body: str) -> list[list[str]]:
    """Group consecutive QR-looking lines. Blank lines inside a code are rows of
    light modules only in theory (never inside a real QR), so they split blocks."""
    blocks, cur = [], []
    for line in (body or "").replace("\r\n", "\n").split("\n"):
        q = _qr_line(line)
        if q is not None:
            cur.append(q)
        else:
            if cur:
                blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    return [b for b in blocks if len(b) >= MIN_LINES and sum(c in BLOCK_CHARS for ln in b for c in ln) > MIN_BLOCK_CHARS]


def _dedent(lines: list[str]) -> list[str]:
    ind = min((len(ln) - len(ln.lstrip(" ")) for ln in lines if ln.strip()), default=0)
    lines = [ln[ind:].rstrip(" ") for ln in lines]
    w = max(map(len, lines))
    return [ln.ljust(w) for ln in lines]


def lines_to_matrix(lines: list[str]) -> np.ndarray:
    """Half-block lines -> boolean module matrix (True = dark), 2 rows per line."""
    rows = []
    for ln in _dedent(lines):
        rows.append([c in DARK_TOP for c in ln])
        rows.append([c in DARK_BOTTOM for c in ln])
    return np.array(rows, dtype=bool)


def full_block_matrix(lines: list[str]) -> np.ndarray | None:
    """Lines that use only "█" and spaces: one module row per line. Dark modules are
    often drawn two characters wide ("██") to look square; detect and undo that."""
    lines = _dedent(lines)
    if any(c in "▀▄" for ln in lines for c in ln):
        return None
    m = np.array([[c == "█" for c in ln] for ln in lines], dtype=bool)
    if m.shape[1] % 2 == 0 and np.array_equal(m[:, 0::2], m[:, 1::2]):
        m = m[:, 0::2]
    return m


def matrix_to_img(m: np.ndarray, box: int = 8, border: int = 40) -> np.ndarray:
    img = np.where(m, 0, 255).astype(np.uint8)
    return pad(np.kron(img, np.ones((box, box), np.uint8)), border)


def ascii_to_img(txt: str, box: int = 8) -> np.ndarray:
    """E3/E4 reference: parse half-block text into a clean, padded bitmap."""
    return matrix_to_img(lines_to_matrix(txt.split("\n")), box)


class HalfBlockReader:
    name = "halfblock"

    def __init__(self, decoders: list | None = None):
        if decoders is None:
            from .qr import DECODER_CLASSES

            decoders = []
            for key in ("zxing-cpp", "pyzbar"):
                try:
                    decoders.append(DECODER_CLASSES[key]())
                except Exception as e:  # noqa: BLE001
                    log.debug("halfblock: %s unavailable (%s)", key, e)
        self.decoders = decoders

    def _decode_matrix(self, m: np.ndarray) -> list[str]:
        if m.size == 0:
            return []
        img = matrix_to_img(m)
        for dec in self.decoders:
            texts = [t for t, _ in dec.read(img) if t]
            if not texts:   # dark-mode rendering: light-on-dark characters
                texts = [t for t, _ in dec.read(255 - img) if t]
            if texts:
                return list(dict.fromkeys(texts))
        return []

    def decode_text(self, body: str) -> list[DecodedQr]:
        out: list[DecodedQr] = []
        for block in find_blocks(body):
            texts = self._decode_matrix(lines_to_matrix(block))
            if not texts:
                fb = full_block_matrix(block)
                if fb is not None:
                    texts = self._decode_matrix(fb)
            for t in texts:
                out.append(DecodedQr(payload=t, source=QrSource.TEXT, decoder=self.name, image_index=None, bbox=None))
        return out
