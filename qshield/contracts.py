"""Shared data contracts for QShield.

FROZEN INTERFACE. Every workstream depends on these types. Change them only
through a PR that touches nothing else and is agreed by all stream owners.

JSON shapes produced by ``to_dict()`` are mirrored 1:1 in docs/api/openapi.yaml.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class DetectorConfig(str, Enum):
    """The four detector configurations of the paper (Section III-F)."""

    C1_TEXT = "C1"          # text only
    C2_TEXT_OCR = "C2"      # text + OCR text appended
    C3_PYZBAR = "C3"        # C2 + URL segment on QR codes decoded by pyzbar (images only)
    C4_QSHIELD = "C4"       # C2 + URL segment on QR codes decoded by zxing-cpp + half-block text path


class QrSource(str, Enum):
    IMAGE = "image"          # decoded from an image attachment / inline image
    TEXT = "text"            # reconstructed from Unicode half-block characters in the body


@dataclass
class EmailImage:
    """One image found in an email (attachment or inline)."""

    filename: str
    content_type: str
    data: bytes = field(repr=False)


@dataclass
class ParsedEmail:
    """Output of the .eml parser (qshield.email). Input to the pipeline."""

    subject: str = ""
    sender: str = ""
    body_text: str = ""                       # plain text; HTML is converted to text
    images: list[EmailImage] = field(default_factory=list)
    links: list[str] = field(default_factory=list)   # hrefs in the body (not scored by default, see paper)


@dataclass
class OcrResult:
    image_index: int
    text: str
    ms: float = 0.0


@dataclass
class DecodedQr:
    payload: str
    source: QrSource
    decoder: str                              # "zxing-cpp" | "pyzbar" | "opencv" | "halfblock"
    image_index: int | None = None            # None for the text path
    bbox: list[list[int]] | None = None       # 4 corner points in image pixels, if known


@dataclass
class SegmentResult:
    """Every segment returns this shape.

    ``applicable=False`` means the segment had no input (e.g. no QR code found).
    It must NOT be read as score 0.0.
    """

    segment: str                              # "text" | "url" | "ocr" | "qr"
    applicable: bool
    score: float | None = None                # phishing probability in [0, 1]
    evidence: dict[str, Any] = field(default_factory=dict)


@dataclass
class AnalysisResult:
    """Final verdict for one email under one detector configuration."""

    config: DetectorConfig
    verdict: str                              # "phishing" | "legitimate"
    score: float                              # fused score s (Eq. 3)
    threshold: float
    segments: list[SegmentResult]
    ocr: list[OcrResult]
    qr_codes: list[DecodedQr]
    timings_ms: dict[str, float] = field(default_factory=dict)
    model_versions: dict[str, str] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["config"] = self.config.value
        for q in d["qr_codes"]:
            q["source"] = q["source"].value if isinstance(q["source"], Enum) else q["source"]
        return d
