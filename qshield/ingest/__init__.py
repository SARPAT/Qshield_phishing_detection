"""Email ingestion: .eml (MIME) parsing. OWNED BY STREAM S2.

Contract: ``build_parser() -> EmailParser`` and ``parse_eml(raw: bytes) -> ParsedEmail``.
``parse_eml`` raises ``EmailTooLarge`` (a ValueError) only when the raw message exceeds the size cap.
"""
from __future__ import annotations

from ..contracts import ParsedEmail
from ..interfaces import EmailParser
from .html_text import html_to_text
from .parser import EmailTooLarge, Limits, RobustEmlParser

__all__ = ["EmailTooLarge", "Limits", "RobustEmlParser", "build_parser", "html_to_text", "parse_eml"]

_DEFAULT: RobustEmlParser | None = None


def build_parser(limits: Limits | None = None) -> EmailParser:
    return RobustEmlParser(limits)


def parse_eml(raw: bytes) -> ParsedEmail:
    global _DEFAULT
    if _DEFAULT is None:
        _DEFAULT = RobustEmlParser()
    return _DEFAULT.parse_eml(raw)
