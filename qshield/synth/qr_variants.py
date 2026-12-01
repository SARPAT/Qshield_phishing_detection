"""QR evasion variants (E3 Cell 1 v2, E4 Cell 2/2c), as reusable functions.

Image variants return PIL RGB images; the ASCII variant returns the Unicode
half-block text that goes into an email body. Parameters match the paper:
plain/inverted/ASCII use ECC M, logo/styled use ECC H, box 10 for E3 images,
box 6 for E4 email QR images.
"""
from __future__ import annotations

import textwrap
from functools import cache

import numpy as np

INV_FG = (235, 225, 140)        # light modules ...
INV_BG = (25, 35, 85)           # ... on a dark background (the variant pyzbar cannot read)
STYLED_FG = (30, 80, 190)
LOGO_RATIO = 0.25
HALF_BLOCKS = {(1, 1): "█", (1, 0): "▀", (0, 1): "▄", (0, 0): " "}
E3_VARIANTS = ["plain", "inverted_color", "logo", "styled", "ascii"]


@cache
def _font(kind: str, size: int):
    """DejaVu fonts as in the paper (via matplotlib's bundled copies, else the system's)."""
    from PIL import ImageFont

    try:
        from matplotlib import font_manager as fm

        props = {"mono": fm.FontProperties(family="DejaVu Sans Mono"),
                 "sans": fm.FontProperties(family="DejaVu Sans"),
                 "bold": fm.FontProperties(family="DejaVu Sans", weight="bold")}[kind]
        return ImageFont.truetype(fm.findfont(props), size)
    except ImportError:
        name = {"mono": "DejaVuSansMono.ttf", "sans": "DejaVuSans.ttf", "bold": "DejaVuSans-Bold.ttf"}[kind]
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            return ImageFont.load_default(size)


def make_qr(data: str, ecc: str = "M", box_size: int = 10, border: int = 4):
    import qrcode
    from qrcode.constants import ERROR_CORRECT_H, ERROR_CORRECT_M

    q = qrcode.QRCode(error_correction={"M": ERROR_CORRECT_M, "H": ERROR_CORRECT_H}[ecc],
                      box_size=box_size, border=border)
    q.add_data(data)
    q.make(fit=True)
    return q


def synthetic_logo(px: int):
    """Generic red disc with an 'S'; deliberately not any real brand."""
    from PIL import Image, ImageDraw

    lg = Image.new("RGB", (px, px), "white")
    d = ImageDraw.Draw(lg)
    d.ellipse([2, 2, px - 3, px - 3], fill=(200, 40, 40))
    d.text((px / 2, px / 2), "S", fill="white", font=_font("bold", max(8, int(px * .55))), anchor="mm")
    return lg


def qr_plain(url: str, box_size: int = 10):
    return make_qr(url, "M", box_size).make_image(fill_color="black", back_color="white").convert("RGB")


def qr_inverted(url: str, box_size: int = 10):
    return make_qr(url, "M", box_size).make_image(fill_color=INV_FG, back_color=INV_BG).convert("RGB")


def qr_logo(url: str, box_size: int = 10):
    img = make_qr(url, "H", box_size).make_image(fill_color="black", back_color="white").convert("RGB")
    w = img.size[0]
    px = int(w * LOGO_RATIO)
    img.paste(synthetic_logo(px), ((w - px) // 2, (w - px) // 2))
    return img


def qr_styled(url: str, box_size: int = 10):
    """Circle modules in a solid blue colour."""
    from qrcode.image.styledpil import StyledPilImage
    from qrcode.image.styles.colormasks import SolidFillColorMask
    try:
        from qrcode.image.styles.moduledrawers.pil import CircleModuleDrawer
    except ImportError:  # older qrcode
        from qrcode.image.styles.moduledrawers import CircleModuleDrawer

    return make_qr(url, "H", box_size).make_image(
        image_factory=StyledPilImage, module_drawer=CircleModuleDrawer(),
        color_mask=SolidFillColorMask(back_color=(255, 255, 255), front_color=STYLED_FG)).convert("RGB")


def qr_ascii(url: str) -> str:
    """QR code as Unicode half-block text: each character holds two module rows."""
    m = make_qr(url, "M").get_matrix()
    if len(m) % 2:
        m = m + [[False] * len(m[0])]
    return "\n".join("".join(HALF_BLOCKS[(int(a), int(b))] for a, b in zip(m[r], m[r + 1]))
                     for r in range(0, len(m), 2))


def ascii_to_img(txt: str, box: int = 8) -> np.ndarray:
    """Reference reconstruction of a half-block QR into a clean grayscale bitmap
    (E3 Cell 2). S2 owns the production reader; this is used by E3 and tests."""
    import cv2

    lines = [ln for ln in txt.split("\n")]
    w = max(map(len, lines))
    rows = []
    for ln in lines:
        ln = ln.ljust(w)
        rows += [[c in "█▀" for c in ln], [c in "█▄" for c in ln]]
    m = np.where(np.array(rows), 0, 255).astype(np.uint8)
    return cv2.copyMakeBorder(np.kron(m, np.ones((box, box), np.uint8)), 40, 40, 40, 40,
                              cv2.BORDER_CONSTANT, value=255)


def render_text(txt: str, size: int = 14):
    """Screenshot of monospace text at 1.2 line height (how E3 renders the ASCII code)."""
    from PIL import Image, ImageDraw

    f = _font("mono", size)
    lines = txt.split("\n")
    lh = int(size * 1.2)
    img = Image.new("RGB", (int(max(f.getlength(ln) for ln in lines)) + 20, lh * len(lines) + 20), "white")
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        d.text((10, 10 + i * lh), ln, fill="black", font=f)
    return img


def render_lure(txt: str, max_chars: int = 600, max_lines: int = 10, width: int = 90, size: int = 18):
    """Email text rendered to an image (E4 Cell 2c: DejaVu Sans 18 px, first 600 chars, 10 lines)."""
    from PIL import Image, ImageDraw

    lines = textwrap.wrap(" ".join(txt[:max_chars].split()), width)[:max_lines] or [" "]
    f = _font("sans", size)
    lh = int(size * 1.4)
    img = Image.new("RGB", (int(max(f.getlength(ln) for ln in lines)) + 40, lh * len(lines) + 40), "white")
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        d.text((20, 20 + i * lh), ln, fill="black", font=f)
    return img


IMAGE_VARIANTS = {"plain": qr_plain, "inverted_color": qr_inverted, "logo": qr_logo, "styled": qr_styled}


def e3_variant_image(url: str, variant: str):
    """The image E3 feeds to the decoders; for ``ascii`` it is a rendered screenshot."""
    if variant == "ascii":
        return render_text(qr_ascii(url))
    return IMAGE_VARIANTS[variant](url)


def png_bytes(img) -> bytes:
    import io

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
