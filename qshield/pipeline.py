"""QShield pipeline (Fig. 1). Owned by the skeleton.

Routes an email through the text, visual and URL segments under one of the
four detector configurations C1..C4 and fuses the scores (Eq. 3).

Components are obtained from the per-segment factory functions, so each
workstream swaps its stub for a real implementation inside its own package
without touching this file.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np

from .contracts import (AnalysisResult, DecodedQr, DetectorConfig, OcrResult,
                        ParsedEmail, SegmentResult)
from .fusion import THRESHOLD, Fusion, MaxFusion
from .interfaces import (HalfBlockQrReader, OcrEngine, QrDecoder, TextScorer,
                         UrlScorer)


def looks_like_url(payload: str) -> bool:
    p = payload.strip().lower()
    return p.startswith(("http://", "https://", "www.")) or ("." in p and " " not in p and len(p) < 2048)


def decode_image_bytes(data: bytes) -> np.ndarray | None:
    import cv2  # local import keeps `import qshield` light

    arr = np.frombuffer(data, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img


@dataclass
class Components:
    text: TextScorer
    url: UrlScorer
    ocr: OcrEngine
    image_decoders: dict[str, QrDecoder]     # keyed by decoder name: "zxing-cpp", "pyzbar", ...
    halfblock: HalfBlockQrReader


class QShieldPipeline:
    def __init__(self, components: Components, fusion: Fusion | None = None,
                 threshold: float = THRESHOLD, score_body_links: bool = False):
        self.c = components
        self.fusion = fusion or MaxFusion()
        self.threshold = threshold
        # Paper-faithful default: the URL segment scores only URLs recovered from QR codes.
        self.score_body_links = score_body_links

    # ---- public API -------------------------------------------------------
    def analyze_all(self, email: ParsedEmail) -> dict[str, AnalysisResult]:
        """Run C1..C4 on one email (OCR is computed once and reused)."""
        real_ocr, memo = self.c.ocr, {}

        class _Memo:
            def image_to_text(_, img):  # noqa: N805
                key = img.tobytes().__hash__()
                if key not in memo:
                    memo[key] = real_ocr.image_to_text(img)
                return memo[key]

        self.c.ocr = _Memo()
        try:
            return {cfg.value: self.analyze(email, cfg) for cfg in DetectorConfig}
        finally:
            self.c.ocr = real_ocr

    def analyze(self, email: ParsedEmail, config: DetectorConfig = DetectorConfig.C4_QSHIELD) -> AnalysisResult:
        timings: dict[str, float] = {}
        images = [decode_image_bytes(im.data) for im in email.images]

        # Visual segment: OCR (C2+)
        ocr: list[OcrResult] = []
        if config != DetectorConfig.C1_TEXT:
            for i, img in enumerate(images):
                if img is None:
                    continue
                t0 = time.perf_counter()
                txt = self.c.ocr.image_to_text(img)
                ocr.append(OcrResult(image_index=i, text=txt, ms=(time.perf_counter() - t0) * 1000))
            timings["ocr"] = sum(o.ms for o in ocr)

        # Visual segment: QR (C3 = pyzbar on images; C4 = zxing-cpp on images + half-block text path)
        qrs: list[DecodedQr] = []
        t0 = time.perf_counter()
        if config == DetectorConfig.C3_PYZBAR:
            qrs += self._decode_images(images, "pyzbar")
        elif config == DetectorConfig.C4_QSHIELD:
            qrs += self._decode_images(images, "zxing-cpp")
            qrs += self.c.halfblock.decode_text(email.body_text)
        timings["qr"] = (time.perf_counter() - t0) * 1000

        # Text segment
        text_in = email.body_text
        if ocr:
            text_in = text_in + "\n" + "\n".join(o.text for o in ocr if o.text)
        t0 = time.perf_counter()
        p_text = float(self.c.text.predict_proba([text_in])[0])
        timings["text"] = (time.perf_counter() - t0) * 1000
        text_seg = SegmentResult("text", True, p_text,
                                 {"model": self.c.text.name, "chars": len(text_in), "ocr_appended": bool(ocr)})

        # URL segment
        urls = [q.payload for q in qrs if looks_like_url(q.payload)]
        if self.score_body_links and config != DetectorConfig.C1_TEXT:
            urls += email.links
        urls = list(dict.fromkeys(urls))
        if urls:
            t0 = time.perf_counter()
            scores = self.c.url.predict_proba(urls)
            timings["url"] = (time.perf_counter() - t0) * 1000
            url_seg = SegmentResult("url", True, float(np.max(scores)),
                                    {"model": self.c.url.name,
                                     "urls": [{"url": u, "score": float(s)} for u, s in zip(urls, scores)]})
        else:
            url_seg = SegmentResult("url", False, None, {"model": self.c.url.name})

        s = self.fusion.fuse(text_seg, url_seg)
        return AnalysisResult(
            config=config,
            verdict="phishing" if s >= self.threshold else "legitimate",
            score=s,
            threshold=self.threshold,
            segments=[text_seg, url_seg],
            ocr=ocr,
            qr_codes=qrs,
            timings_ms=timings,
            model_versions={"text": self.c.text.name, "url": self.c.url.name, "fusion": self.fusion.name},
        )

    # ---- helpers ----------------------------------------------------------
    def _decode_images(self, images: list[np.ndarray | None], decoder: str) -> list[DecodedQr]:
        dec = self.c.image_decoders.get(decoder)
        if dec is None:
            return []
        out: list[DecodedQr] = []
        for i, img in enumerate(images):
            if img is not None:
                out += dec.decode_image(img, i)
        return out


def build_default_pipeline(models_dir: str | None = None, **kw) -> QShieldPipeline:
    """Assemble the pipeline from each segment package's factory function."""
    from . import ingest as _ingest  # noqa: F401  (parser is used by callers, not the pipeline)
    from .config import resolve_models_dir
    from .text import load_text_scorer
    from .url import load_url_scorer
    from .visual import build_halfblock_reader, build_image_decoders, build_ocr

    md = resolve_models_dir(models_dir)
    comps = Components(
        text=load_text_scorer(md),
        url=load_url_scorer(md),
        ocr=build_ocr(),
        image_decoders=build_image_decoders(),
        halfblock=build_halfblock_reader(),
    )
    return QShieldPipeline(comps, **kw)
