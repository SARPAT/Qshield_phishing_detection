"""Email ingestion: .eml (MIME) parsing. OWNED BY STREAM S2.

Contract: ``build_parser() -> EmailParser`` and ``parse_eml(raw: bytes) -> ParsedEmail``.
The skeleton ships a minimal stdlib parser; S2 hardens it (HTML to text,
inline cid images, nested multiparts, charset handling, size limits).
"""
from __future__ import annotations

from ..contracts import ParsedEmail
from ..interfaces import EmailParser
from ._minimal import MinimalEmlParser


def build_parser() -> EmailParser:
    return MinimalEmlParser()


def parse_eml(raw: bytes) -> ParsedEmail:
    return build_parser().parse_eml(raw)
