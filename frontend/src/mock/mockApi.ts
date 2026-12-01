import PostalMime from "postal-mime";
import type { Api } from "../api/client";
import { ApiError } from "../api/errors";
import type { ComposeRequest, Scan, ScanSummary } from "../api/types";
import { fileToDataUrl } from "./images";
import { analyzeAll, type MockEmail, type MockImage } from "./pipeline";
import { SAMPLE_DEFS, SAMPLES } from "./samples";

/**
 * In-browser stand-in for the Spring Boot `/api/*` backend (npm run dev:mock).
 * Scans persist in localStorage when available; images are kept as data URLs.
 */
interface Stored {
  scan: Scan;
  images: string[];
}

const KEY = "qshield.mock.scans.v1";
const MAX = 80;
let store: Stored[] = load();
let seeding: Promise<void> | null = null;

function load(): Stored[] {
  try {
    return JSON.parse(localStorage.getItem(KEY) ?? "[]") as Stored[];
  } catch {
    return [];
  }
}
function save() {
  try {
    localStorage.setItem(KEY, JSON.stringify(store.slice(0, MAX)));
  } catch { /* quota or private mode: keep in memory */ }
}

const uuid = () =>
  typeof crypto !== "undefined" && "randomUUID" in crypto
    ? crypto.randomUUID()
    : "xxxxxxxx-xxxx-4xxx-8xxx-xxxxxxxxxxxx".replace(/x/g, () => ((Math.random() * 16) | 0).toString(16));

async function run(email: MockEmail, source: ScanSummary["source"], createdAt = new Date()): Promise<Scan> {
  const { email: summary, results } = await analyzeAll(email);
  const scan: Scan = {
    id: uuid(),
    createdAt: createdAt.toISOString(),
    source,
    subject: email.subject,
    sender: email.sender,
    verdict: results.C4?.verdict,
    score: results.C4?.score,
    textOnlyVerdict: results.C1?.verdict,
    email: summary,
    results,
  };
  store.unshift({ scan, images: email.images.map((i) => i.dataUrl) });
  store = store.slice(0, MAX);
  save();
  return scan;
}

/** First visit: scan each sample once, spread over the past week, so History and Stats are not empty. */
function seed(): Promise<void> {
  if (store.length || seeding) return seeding ?? Promise.resolve();
  seeding = (async () => {
    const plan = [6, 6, 5, 5, 4, 3, 3, 2, 2, 1, 1, 0];
    for (let i = 0; i < plan.length; i++) {
      const def = SAMPLE_DEFS[i % SAMPLE_DEFS.length];
      const d = new Date();
      d.setDate(d.getDate() - plan[i]);
      d.setHours(9 + ((i * 3) % 8), (i * 17) % 60);
      await run(await def.build(), "sample", d);
    }
    store.sort((a, b) => (b.scan.createdAt ?? "").localeCompare(a.scan.createdAt ?? ""));
    save();
  })();
  return seeding;
}

const summary = ({ email: _e, results: _r, ...s }: Scan): ScanSummary => s;
const delay = (ms = 250) => new Promise((r) => setTimeout(r, ms));

export const mockApi: Api = {
  async health() {
    return {
      status: "UP (mock)",
      inference: { status: "mock", components: { text: "stub-mock-keyword-lr", url: "stub-mock-url-lexical", ocr: "stub-mock-ocr", "zxing-cpp": "stub-jsqr-both", pyzbar: "stub-jsqr-noinvert", halfblock: "halfblock-js" } },
    };
  },
  async samples() {
    void seed();
    return SAMPLES;
  },
  async scanSample(name) {
    const def = SAMPLE_DEFS.find((d) => d.name === name);
    if (!def) throw new ApiError(404, `unknown sample ${name}`);
    await delay();
    return run(await def.build(), "sample");
  },
  async scanEml(file) {
    let parsed;
    try {
      parsed = await PostalMime.parse(await file.arrayBuffer());
    } catch {
      throw new ApiError(400, "Could not parse this .eml file");
    }
    const images: MockImage[] = [];
    for (const a of parsed.attachments ?? []) {
      if (!a.mimeType?.startsWith("image/")) continue;
      const blob = new Blob([a.content as ArrayBuffer], { type: a.mimeType });
      images.push({ filename: a.filename ?? "image", contentType: a.mimeType, dataUrl: await fileToDataUrl(blob) });
    }
    const body = parsed.text ?? (parsed.html ?? "").replace(/<[^>]+>/g, " ");
    const sender = parsed.from ? (parsed.from.address ?? parsed.from.name ?? "") : "";
    await delay();
    return run({ subject: parsed.subject ?? "(no subject)", sender, bodyText: body, images }, "upload");
  },
  async scanCompose(req: ComposeRequest) {
    const images: MockImage[] = (req.images ?? []).map((i) => ({
      filename: i.filename ?? "image",
      contentType: i.contentType ?? "image/png",
      dataUrl: `data:${i.contentType ?? "image/png"};base64,${i.dataBase64 ?? ""}`,
    }));
    await delay();
    return run({ subject: req.subject || "(no subject)", sender: req.sender || "you@compose.example", bodyText: req.bodyText, images }, "compose");
  },
  async scans({ page = 0, size = 20, verdict }) {
    await seed();
    const all = store.map((s) => s.scan).filter((s) => !verdict || s.verdict === verdict);
    return { items: all.slice(page * size, page * size + size).map(summary), total: all.length, page, size };
  },
  async scan(id) {
    await seed();
    const s = store.find((x) => x.scan.id === id);
    if (!s) throw new ApiError(404, "Scan not found");
    return s.scan;
  },
  imageUrl(id, index) {
    return store.find((x) => x.scan.id === id)?.images[index] ?? "";
  },
  async stats() {
    await seed();
    const scans = store.map((s) => s.scan);
    const byDay = new Map<string, { phishing: number; legitimate: number }>();
    for (let i = 13; i >= 0; i--) {
      const d = new Date();
      d.setDate(d.getDate() - i);
      byDay.set(d.toISOString().slice(0, 10), { phishing: 0, legitimate: 0 });
    }
    for (const s of scans) {
      const k = (s.createdAt ?? "").slice(0, 10);
      const b = byDay.get(k);
      if (b && s.verdict) b[s.verdict]++;
    }
    return {
      totalScans: scans.length,
      phishing: scans.filter((s) => s.verdict === "phishing").length,
      legitimate: scans.filter((s) => s.verdict === "legitimate").length,
      rescuedByVisual: scans.filter((s) => s.textOnlyVerdict === "legitimate" && s.verdict === "phishing").length,
      byDay: [...byDay].map(([day, v]) => ({ day, ...v })),
    };
  },
};
