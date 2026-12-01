"""Robust .eml (RFC 5322 / MIME) parser for QShield.

Handles:
* nested multipart/mixed, /alternative, /related, attached message/rfc822;
* base64, quoted-printable, 7/8-bit; RFC 2047 encoded headers;
* declared, missing and bogus charsets (falls back to utf-8 / cp1252 with replacement);
* HTML-only mail (converted to text), plain-text placeholders next to rich HTML;
* images as attachments, inline ``cid:`` parts, octet-stream with an image name
  or image magic bytes, and ``data:image/...;base64`` URIs inside the HTML;
* size caps on the raw message, body text, number and size of images.

The parser never raises on malformed content; it raises ``EmailTooLarge`` only when the
raw message exceeds ``max_bytes`` (callers map it to HTTP 413).
"""
from __future__ import annotations

import base64
import binascii
import logging
import re
from dataclasses import dataclass
from email import policy
from email.message import Message
from email.parser import BytesParser
from urllib.parse import unquote

from ..contracts import EmailImage, ParsedEmail
from .html_text import html_to_text

log = logging.getLogger(__name__)

_URL = re.compile(r"""\bhttps?://[^\s<>"'\])]+""", re.IGNORECASE)
_DATA_URI = re.compile(r"^data:(image/[\w.+-]+)(;[^,]*)?,(.*)$", re.IGNORECASE | re.DOTALL)
_IMG_EXT = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif",
            ".bmp": "image/bmp", ".webp": "image/webp", ".tif": "image/tiff", ".tiff": "image/tiff"}
_MAGIC = [(b"\x89PNG\r\n\x1a\n", "image/png"), (b"\xff\xd8\xff", "image/jpeg"), (b"GIF8", "image/gif"),
          (b"BM", "image/bmp"), (b"II*\x00", "image/tiff"), (b"MM\x00*", "image/tiff")]
# text/plain alternatives shorter than this are treated as "view this in HTML" placeholders
_PLACEHOLDER_CHARS = 40


def _trim(text: str) -> str:
    """Drop blank lines at both ends but keep the first line's indentation
    (a half-block QR at the top of a body starts with quiet-zone spaces)."""
    return re.sub(r"\A(?:[ \t]*\n)+", "", text).rstrip()


class EmailTooLarge(ValueError):
    pass


@dataclass
class Limits:
    max_bytes: int = 25 * 1024 * 1024        # raw .eml
    max_body_chars: int = 200_000            # body_text after HTML conversion
    max_images: int = 20
    max_image_bytes: int = 10 * 1024 * 1024  # per image
    max_links: int = 500


def sniff_image(data: bytes) -> str | None:
    for magic, ctype in _MAGIC:
        if data.startswith(magic):
            return ctype
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def _decode_text(part: Message) -> str:
    raw = part.get_payload(decode=True)
    if raw is None:
        p = part.get_payload()
        return p if isinstance(p, str) else ""
    cs = (part.get_content_charset() or "").strip().strip('"').lower() or "utf-8"
    for enc in (cs, "utf-8"):
        try:
            return raw.decode(enc)
        except (LookupError, UnicodeDecodeError):
            continue
    return raw.decode("cp1252", errors="replace")


def _header(msg: Message, name: str) -> str:
    try:
        v = msg.get(name)
        return "" if v is None else re.sub(r"\s+", " ", str(v)).strip()
    except Exception:  # noqa: BLE001  malformed encoded-word etc.
        raw = msg.get_all(name, failobj=[""])[0] if hasattr(msg, "get_all") else ""
        return str(raw)


def _ext(name: str) -> str:
    m = re.search(r"\.[A-Za-z0-9]{2,5}$", name or "")
    return m.group(0).lower() if m else ""


class RobustEmlParser:
    def __init__(self, limits: Limits | None = None):
        self.limits = limits or Limits()

    # ---------------------------------------------------------------------------
    def parse_eml(self, raw: bytes | str) -> ParsedEmail:
        if isinstance(raw, str):
            raw = raw.encode("utf-8", errors="replace")
        if len(raw) > self.limits.max_bytes:
            raise EmailTooLarge(f"email is {len(raw)} bytes; limit is {self.limits.max_bytes}")
        msg = BytesParser(policy=policy.default).parsebytes(raw)

        plains: list[str] = []
        htmls: list[str] = []
        images: list[EmailImage] = []
        links: list[str] = []
        self._walk(msg, plains, htmls, images, top=True)

        html_texts = []
        for h in htmls:
            text, hrefs, srcs = html_to_text(h)
            html_texts.append(text)
            links += hrefs
            for src in srcs:
                self._add_data_uri(src, images)

        plain = "\n\n".join(_trim(t) for t in plains if t.strip())
        html = "\n\n".join(t for t in html_texts if t.strip())
        if plain and (not html or len(plain.strip()) >= _PLACEHOLDER_CHARS):
            body = plain
        else:
            body = html or plain
        body = body.replace("\r\n", "\n").replace("\r", "\n")
        if len(body) > self.limits.max_body_chars:
            body = body[: self.limits.max_body_chars]

        links += _URL.findall(plain)
        links = [u for u in dict.fromkeys(l.strip() for l in links)
                 if u and not u.lower().startswith(("cid:", "mailto:", "#", "javascript:", "data:"))]

        return ParsedEmail(subject=_header(msg, "subject"), sender=_header(msg, "from"),
                           body_text=_trim(body), images=images, links=links[: self.limits.max_links])

    # ---------------------------------------------------------------------------
    def _walk(self, part: Message, plains, htmls, images, top=False):
        ctype = part.get_content_type()
        if part.is_multipart():
            payload = part.get_payload()
            for sub in payload if isinstance(payload, list) else []:
                self._walk(sub, plains, htmls, images)
            return
        if ctype == "message/rfc822":   # some parsers leave it unexpanded
            inner = part.get_payload()
            for sub in inner if isinstance(inner, list) else []:
                self._walk(sub, plains, htmls, images)
            return

        disp = (part.get_content_disposition() or "").lower()
        filename = self._filename(part)
        if ctype in ("text/plain", "text/html") and (disp != "attachment" or top):
            try:
                txt = _decode_text(part)
            except Exception as e:  # noqa: BLE001
                log.debug("text part undecodable: %s", e)
                return
            (htmls if ctype == "text/html" else plains).append(txt)
            return

        is_image = ctype.startswith("image/") or _ext(filename) in _IMG_EXT
        if not is_image and ctype not in ("application/octet-stream", "application/x-octet-stream"):
            return
        try:
            data = part.get_payload(decode=True) or b""
        except Exception:  # noqa: BLE001
            return
        sniffed = sniff_image(data)
        if not is_image and not sniffed:
            return
        real = sniffed or (ctype if ctype.startswith("image/") else _IMG_EXT.get(_ext(filename), ctype))
        if real == "image/svg+xml":     # vector images are not rasterised (cannot be OCR'd / decoded)
            return
        self._add_image(images, filename, real, data)

    def _filename(self, part: Message) -> str:
        try:
            fn = part.get_filename()
        except Exception:  # noqa: BLE001
            fn = None
        if fn:
            return str(fn)
        cid = (part.get("content-id") or "").strip().strip("<>")
        return f"cid-{cid}" if cid else ""

    def _add_image(self, images, filename, ctype, data):
        if not data or len(images) >= self.limits.max_images:
            return
        if len(data) > self.limits.max_image_bytes:
            log.info("skipping image %s: %d bytes > limit", filename, len(data))
            return
        name = filename or f"image{len(images)}{next((k for k, v in _IMG_EXT.items() if v == ctype), '')}"
        images.append(EmailImage(filename=name, content_type=ctype, data=data))

    def _add_data_uri(self, src: str, images):
        m = _DATA_URI.match(src)
        if not m:
            return
        ctype, params, payload = m.group(1).lower(), (m.group(2) or "").lower(), m.group(3)
        try:
            if "base64" in params:
                data = base64.b64decode(re.sub(r"\s+", "", payload), validate=False)
            else:
                data = unquote(payload).encode("latin-1", errors="replace")
        except (binascii.Error, ValueError):
            return
        if ctype == "image/svg+xml":
            return
        self._add_image(images, f"inline-data{len(images)}", sniff_image(data) or ctype, data)
