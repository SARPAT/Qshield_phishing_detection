// Types generated from docs/api/openapi.yaml (`npm run gen:api`). Do not hand-edit schema.d.ts.
import type { components } from "./schema";

type S = components["schemas"];
export type ComposeRequest = S["ComposeRequest"];
export type Health = S["Health"];
export type SegmentResult = S["SegmentResult"];
export type OcrResult = S["OcrResult"];
export type DecodedQr = S["DecodedQr"];
export type AnalysisResult = S["AnalysisResult"];
export type EmailSummary = S["EmailSummary"];
export type AnalyzeResponse = S["AnalyzeResponse"];
export type ScanSummary = S["ScanSummary"];
export type Scan = S["Scan"];
export type Sample = S["Sample"];
export type Results = NonNullable<AnalyzeResponse["results"]>;
export type ConfigId = "C1" | "C2" | "C3" | "C4";
export type Verdict = "phishing" | "legitimate";

export interface BackendHealth {
  status?: string;
  inference?: Health;
}
export interface ScanPage {
  items?: ScanSummary[];
  total?: number;
  page?: number;
  size?: number;
}
export interface Stats {
  totalScans?: number;
  phishing?: number;
  legitimate?: number;
  rescuedByVisual?: number;
  byDay?: { day?: string; phishing?: number; legitimate?: number }[];
}

export const CONFIGS: { id: ConfigId; name: string; short: string; desc: string }[] = [
  { id: "C1", name: "C1 · Text only", short: "Text", desc: "TF-IDF + LR on the email body" },
  { id: "C2", name: "C2 · + OCR", short: "+OCR", desc: "Text plus OCR of embedded images" },
  { id: "C3", name: "C3 · + OCR + QR (pyzbar)", short: "+QR pyzbar", desc: "Adds QR decoding with the common Python decoder" },
  { id: "C4", name: "C4 · QShield", short: "QShield", desc: "zxing-cpp + text-QR reconstruction + URL model" },
];
