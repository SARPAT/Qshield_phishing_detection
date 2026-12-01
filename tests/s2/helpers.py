"""Synthetic fixtures for S2 tests (all hosts are *.example)."""
from __future__ import annotations

import io

import cv2
import numpy as np
import qrcode
from PIL import Image, ImageDraw, ImageFont
from qrcode.constants import ERROR_CORRECT_H, ERROR_CORRECT_M

URL = "https://secure-login.account-verify.example/session?id=8841"


def _qr(u, ecc=ERROR_CORRECT_M, box=10, border=4):
    q = qrcode.QRCode(error_correction=ecc, box_size=box, border=border)
    q.add_data(u)
    q.make(fit=True)
    return q


def pil_to_bgr(img: Image.Image) -> np.ndarray:
    return cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2BGR)


def png_bytes(img: Image.Image) -> bytes:
    b = io.BytesIO()
    img.save(b, format="PNG")
    return b.getvalue()


# --- the four E3 image variants (E3 Cell 1 v2) ---
def v_plain(u=URL):
    return _qr(u).make_image(fill_color="black", back_color="white").convert("RGB")


def v_inverted(u=URL):
    return _qr(u).make_image(fill_color=(235, 225, 140), back_color=(25, 35, 85)).convert("RGB")


def v_logo(u=URL):
    img = _qr(u, ERROR_CORRECT_H).make_image(fill_color="black", back_color="white").convert("RGB")
    w = img.size[0]
    px = int(w * 0.25)
    lg = Image.new("RGB", (px, px), "white")
    ImageDraw.Draw(lg).ellipse([2, 2, px - 3, px - 3], fill=(200, 40, 40))
    img.paste(lg, ((w - px) // 2, (w - px) // 2))
    return img


def v_styled(u=URL):
    from qrcode.image.styledpil import StyledPilImage
    from qrcode.image.styles.colormasks import SolidFillColorMask
    try:
        from qrcode.image.styles.moduledrawers.pil import CircleModuleDrawer
    except ImportError:  # older qrcode
        from qrcode.image.styles.moduledrawers import CircleModuleDrawer
    return _qr(u, ERROR_CORRECT_H).make_image(
        image_factory=StyledPilImage, module_drawer=CircleModuleDrawer(),
        color_mask=SolidFillColorMask(back_color=(255, 255, 255), front_color=(30, 80, 190))).convert("RGB")


VARIANTS = {"plain": v_plain, "inverted_color": v_inverted, "logo": v_logo, "styled": v_styled}


def ascii_text(u=URL, border=4):
    """E3/E4 reference generator for half-block QR text."""
    m = _qr(u, border=border).get_matrix()
    if len(m) % 2:
        m = m + [[False] * len(m[0])]
    ch = {(1, 1): "█", (1, 0): "▀", (0, 1): "▄", (0, 0): " "}
    return "\n".join("".join(ch[(int(a), int(b))] for a, b in zip(m[r], m[r + 1])) for r in range(0, len(m), 2))


def full_block_text(u=URL, width=2):
    m = _qr(u, border=2).get_matrix()
    return "\n".join("".join(("█" if c else " ") * width for c in row) for row in m)


def _font(size):
    for path in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)   # Pillow >= 10.1 ships a scalable default font


def render_lure(text: str, size=18, width_chars=60) -> Image.Image:
    import textwrap

    font = _font(size)
    lines = textwrap.wrap(text, width_chars)
    lh = int(size * 1.4)
    img = Image.new("RGB", (int(max(font.getlength(ln) for ln in lines)) + 40, lh * len(lines) + 40), "white")
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        d.text((20, 20 + i * lh), ln, fill="black", font=font)
    return img
