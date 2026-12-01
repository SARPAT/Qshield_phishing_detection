import type { BackendHealth, ComposeRequest, Sample, Scan, ScanPage, Stats, Verdict } from "./types";
import { mockApi } from "../mock/mockApi";
import { ApiError } from "./errors";

export const MOCK: boolean = __MOCK__;

export interface Api {
  health(): Promise<BackendHealth>;
  samples(): Promise<Sample[]>;
  scanSample(name: string): Promise<Scan>;
  scanEml(file: File): Promise<Scan>;
  scanCompose(req: ComposeRequest): Promise<Scan>;
  scans(params: { page?: number; size?: number; verdict?: Verdict }): Promise<ScanPage>;
  scan(id: string): Promise<Scan>;
  imageUrl(id: string, index: number): string;
  stats(): Promise<Stats>;
}

export { ApiError };

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, init);
  } catch {
    throw new ApiError(0, "Cannot reach the QShield backend. Is it running on :8080? (Or start the UI with npm run dev:mock.)");
  }
  if (!res.ok) {
    let msg = `${res.status} ${res.statusText}`;
    try {
      const body = await res.text();
      if (body) msg += `: ${body.slice(0, 300)}`;
    } catch { /* ignore */ }
    throw new ApiError(res.status, msg);
  }
  return res.json() as Promise<T>;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

const httpApi: Api = {
  health: () => req("/api/health"),
  samples: () => req("/api/samples"),
  scanSample: (name) => req(`/api/samples/${encodeURIComponent(name)}/scan`, { method: "POST" }),
  scanEml: (file) => {
    const fd = new FormData();
    fd.append("eml", file, file.name);
    return req("/api/scans", { method: "POST", body: fd });
  },
  scanCompose: (body) => req("/api/scans", json(body)),
  scans: ({ page = 0, size = 20, verdict }) => {
    const q = new URLSearchParams({ page: String(page), size: String(size) });
    if (verdict) q.set("verdict", verdict);
    return req(`/api/scans?${q}`);
  },
  scan: (id) => req(`/api/scans/${id}`),
  imageUrl: (id, index) => `/api/scans/${id}/images/${index}`,
  stats: () => req("/api/stats"),
};

export const api: Api = MOCK ? mockApi : httpApi;
