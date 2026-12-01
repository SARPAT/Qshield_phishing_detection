"""Dependency-free HTML -> text for email bodies.

Keeps what a reader would see: block elements become line breaks, script/style/head
are dropped, entities are decoded. Whitespace inside <pre> (and in any run that
contains half-block characters) is preserved so text-drawn QR codes survive.
"""
from __future__ import annotations

import re
from html.parser import HTMLParser

_BLOCK = {"p", "div", "br", "tr", "li", "ul", "ol", "table", "h1", "h2", "h3", "h4", "h5", "h6",
          "blockquote", "pre", "section", "article", "header", "footer", "hr", "center", "td", "th", "dd", "dt"}
_SKIP = {"script", "style", "head", "title", "noscript", "template", "svg", "xml"}
_HALF = set("█▀▄")
_WS = re.compile(r"[ \t\r\n\f\v]+")


class _Extractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.links: list[str] = []
        self.img_srcs: list[str] = []
        self._skip = 0
        self._pre = 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in _SKIP:
            self._skip += 1
        if tag == "pre":
            self._pre += 1
        if tag in _BLOCK:
            self.out.append("\n")
        if tag == "a" and a.get("href"):
            self.links.append(a["href"].strip())
        if tag in ("img", "image") and a.get("src"):
            self.img_srcs.append(a["src"].strip())
        style = (a.get("style") or "").replace(" ", "").lower()
        if "white-space:pre" in style:
            self._pre += 1
            self._styled_pre = getattr(self, "_styled_pre", []) + [tag]

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in _SKIP:
            self._skip -= 1

    def handle_endtag(self, tag):
        if tag in _SKIP and self._skip:
            self._skip -= 1
        if tag == "pre" and self._pre:
            self._pre -= 1
        sp = getattr(self, "_styled_pre", [])
        if sp and sp[-1] == tag:
            sp.pop()
            self._pre = max(0, self._pre - 1)
        if tag in _BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if self._skip:
            return
        if self._pre or any(c in _HALF for c in data):
            self.out.append(data.replace(" ", " "))
        else:
            self.out.append(_WS.sub(" ", data).replace(" ", " "))


def html_to_text(html: str) -> tuple[str, list[str], list[str]]:
    """Return (text, hrefs, img_srcs)."""
    p = _Extractor()
    try:
        p.feed(html)
        p.close()
    except Exception:  # noqa: BLE001  malformed markup: fall back to tag stripping
        return re.sub(r"<[^>]+>", " ", html), re.findall(r'href=["\']([^"\']+)', html, re.IGNORECASE), []
    text = "".join(p.out)
    lines = [ln.rstrip() if any(c in _HALF for c in ln) else ln.strip() for ln in text.split("\n")]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip("\n")
    return text, p.links, p.img_srcs
