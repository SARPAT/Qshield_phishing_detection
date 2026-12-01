import type { AnalysisResult, ConfigId, DecodedQr, EmailSummary, OcrResult, Results, SegmentResult } from "../api/types";
import { findHalfBlockBlocks } from "../lib/halfblock";
import { loadImageData } from "./images";
import { decodeHalfBlockText, decodeImageData } from "./qr";
import { looksLikeUrl, textScore, urlScore } from "./scorers";

export interface MockImage {
  filename: string;
  contentType: string;
  dataUrl: string;
  /** Mock OCR: synthetic images carry the text they were rendered from. */
  ocrText?: string;
}
export interface MockEmail {
  subject: string;
  sender: string;
  bodyText: string;
  images: MockImage[];
}

const THRESHOLD = 0.5;
const now = () => performance.now();

/** Mirrors qshield/pipeline.py: C1..C4 routing and Eq. 3 max fusion. */
export async function analyzeAll(email: MockEmail): Promise<{ email: EmailSummary; results: Results }> {
  const pixels = await Promise.all(email.images.map((im) => loadImageData(im.dataUrl)));
  const results: Partial<Record<ConfigId, AnalysisResult>> = {};
  for (const cfg of ["C1", "C2", "C3", "C4"] as ConfigId[]) {
    const timings: Record<string, number> = {};
    const ocr: OcrResult[] = [];
    if (cfg !== "C1") {
      const t0 = now();
      email.images.forEach((im, i) => {
        const s = now();
        ocr.push({ image_index: i, text: im.ocrText ?? "", ms: now() - s });
      });
      timings.ocr = now() - t0;
    }
    const qrs: DecodedQr[] = [];
    const tq = now();
    if (cfg === "C3" || cfg === "C4") {
      const decoder = cfg === "C3" ? "pyzbar" : "zxing-cpp";
      pixels.forEach((px, i) => {
        if (!px) return;
        for (const hit of decodeImageData(px.data, decoder))
          qrs.push({ payload: hit.payload, source: "image", decoder, image_index: i, bbox: hit.bbox });
      });
    }
    if (cfg === "C4") {
      for (const block of findHalfBlockBlocks(email.bodyText)) {
        const p = decodeHalfBlockText(block);
        if (p) qrs.push({ payload: p, source: "text", decoder: "halfblock", image_index: null, bbox: null });
      }
    }
    timings.qr = now() - tq;

    let textIn = email.bodyText;
    if (ocr.some((o) => o.text)) textIn += "\n" + ocr.map((o) => o.text).filter(Boolean).join("\n");
    const tt = now();
    const pText = textScore(textIn);
    timings.text = now() - tt;
    const textSeg: SegmentResult = {
      segment: "text", applicable: true, score: pText,
      evidence: { model: "mock-keyword-lr", chars: textIn.length, ocr_appended: ocr.length > 0 },
    };

    const urls = [...new Set(qrs.map((q) => q.payload ?? "").filter(looksLikeUrl))];
    let urlSeg: SegmentResult;
    if (urls.length) {
      const tu = now();
      const scored = urls.map((u) => ({ url: u, score: urlScore(u) }));
      timings.url = now() - tu;
      urlSeg = { segment: "url", applicable: true, score: Math.max(...scored.map((s) => s.score)), evidence: { model: "mock-url-lexical", urls: scored } };
    } else {
      urlSeg = { segment: "url", applicable: false, score: null, evidence: { model: "mock-url-lexical" } };
    }

    const s = urlSeg.applicable && urlSeg.score != null ? Math.max(pText, urlSeg.score) : pText;
    results[cfg] = {
      config: cfg,
      verdict: s >= THRESHOLD ? "phishing" : "legitimate",
      score: s,
      threshold: THRESHOLD,
      segments: [textSeg, urlSeg],
      ocr,
      qr_codes: qrs,
      timings_ms: timings,
      model_versions: { text: "mock-keyword-lr", url: "mock-url-lexical", fusion: "max" },
    };
  }
  const links = [...new Set(email.bodyText.match(/https?:\/\/[^\s"'<>)]+/g) ?? [])];
  return {
    email: { subject: email.subject, sender: email.sender, bodyText: email.bodyText, imageCount: email.images.length, links },
    results: results as Results,
  };
}
