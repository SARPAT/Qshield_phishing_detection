"""Score fusion. Owned by the skeleton; learned fusion is added by stream S3
in qshield/eval/learned_fusion.py and plugged in via the ``Fusion`` protocol."""
from __future__ import annotations

from typing import Protocol

from .contracts import SegmentResult

THRESHOLD = 0.5


class Fusion(Protocol):
    name: str

    def fuse(self, text: SegmentResult, url: SegmentResult) -> float: ...


class MaxFusion:
    """Eq. (3): s = max(p_text, p_url) if a URL is decoded, else p_text."""

    name = "max"

    def fuse(self, text: SegmentResult, url: SegmentResult) -> float:
        assert text.applicable and text.score is not None, "text segment always applies"
        if url.applicable and url.score is not None:
            return max(text.score, url.score)
        return text.score
