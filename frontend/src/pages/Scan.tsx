import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, MOCK } from "../api/client";
import type { ComposeRequest, Sample } from "../api/types";
import { CONFIGS } from "../api/types";
import { ErrorBox, Loading, SectionHead, Verdict } from "../components/ui";
import { encodeHalfBlock } from "../lib/halfblock";
import { useAsync } from "../lib/useAsync";

const VARIANT: Record<string, string> = {
  V0: "Original",
  V1: "Lure as image",
  V2: "Plain QR code",
  V3: "Inverted QR code",
  V4: "QR drawn in text",
  V5: "Image + inverted QR",
};

function readAsBase64(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",")[1] ?? "");
    r.onerror = () => reject(r.error);
    r.readAsDataURL(file);
  });
}

function Samples({ onRun, busy }: { onRun: (s: Sample) => void; busy: string | null }) {
  const { data, error, loading, reload } = useAsync(() => api.samples(), []);
  const order = (s: Sample) => `${s.variant}${s.label === "legitimate" ? "1" : "0"}${s.name}`;
  const items = [...(data ?? [])].sort((a, b) => order(a).localeCompare(order(b)));
  return (
    <section className="section">
      <SectionHead idx="01" title="Run a benchmark email" aside="Variants from the paper's evasion benchmark (E4)" />
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && <Loading h={300} />}
      {!loading && !error && items.length === 0 && (
        <p className="empty">No demo samples are bundled yet (<code>demo_samples/index.json</code> is empty).</p>
      )}
      {items.length > 0 && (
        <div className="variants">
          {items.map((s) => (
            <button key={s.name} className="variant" disabled={!!busy} onClick={() => onRun(s)}>
              <span className="code">{s.variant}</span>
              <span className="stack" style={{ gap: 2, minWidth: 0 }}>
                <span className="title">{VARIANT[s.variant ?? ""] ?? s.variant}</span>
                <span className="file">{s.name}</span>
              </span>
              <span className="desc">{s.description}</span>
              <span className="truth stack" style={{ gap: 2 }}>
                <span className="eyebrow" style={{ fontSize: 10 }}>Ground truth</span>
                <Verdict verdict={s.label} />
              </span>
              <span className="go">{busy === s.name ? <><span className="spin" /> Scanning</> : <>Scan →</>}</span>
            </button>
          ))}
        </div>
      )}
    </section>
  );
}

function Upload({ onFile, busy }: { onFile: (f: File) => void; busy: boolean }) {
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  return (
    <div className="stack" style={{ gap: 14 }}>
      <div className="sub-head">A · Upload a raw email</div>
      <div
        className={`drop${over ? " over" : ""}`}
        onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files?.[0]; if (f) onFile(f); }}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current?.click()}
      >
        <span className="eyebrow">{busy ? "Analysing" : ".eml · message/rfc822"}</span>
        <span className="big">{busy ? <span className="spin" /> : "Drop an .eml file here"}</span>
        <span className="small faint">or click to browse</span>
        <input ref={input} type="file" accept=".eml,message/rfc822" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
      </div>
      <p className="small muted">
        Export any message from Gmail or Outlook (“Download message” / “Save as”). The body goes to the text
        model; each image is OCR’d and searched for QR codes; the body is also searched for QR codes drawn in characters.
      </p>
    </div>
  );
}

function Compose({ onSubmit, busy }: { onSubmit: (r: ComposeRequest) => void; busy: boolean }) {
  const [subject, setSubject] = useState("Document for your review");
  const [sender, setSender] = useState("admin@office-docs.example");
  const [body, setBody] = useState("Please see the attached document.");
  const [images, setImages] = useState<{ file: File; url: string }[]>([]);
  const [qrUrl, setQrUrl] = useState("https://account-verify-secure-login.example/confirm");
  const [showQr, setShowQr] = useState(false);
  const fileIn = useRef<HTMLInputElement>(null);

  const insertQr = () => {
    if (!qrUrl.trim()) return;
    setBody((b) => `${b.trimEnd()}\n\n${encodeHalfBlock(qrUrl.trim())}\n`);
    setShowQr(false);
  };
  const submit = async () => {
    const imgs = await Promise.all(images.map(async ({ file }) => ({ filename: file.name, contentType: file.type || "image/png", dataBase64: await readAsBase64(file) })));
    onSubmit({ subject, sender, bodyText: body, images: imgs });
  };

  return (
    <div className="stack" style={{ gap: 14 }}>
      <div className="sub-head">B · Build your own evasion</div>
      <div className="cols cols-2" style={{ gap: 12 }}>
        <label className="field"><span>Subject</span><input className="input" value={subject} onChange={(e) => setSubject(e.target.value)} /></label>
        <label className="field"><span>From</span><input className="input" value={sender} onChange={(e) => setSender(e.target.value)} /></label>
      </div>
      <label className="field"><span>Body</span><textarea className="textarea" value={body} onChange={(e) => setBody(e.target.value)} spellCheck={false} /></label>
      {showQr && (
        <div className="inline-panel">
          <input className="input" style={{ flex: 1, minWidth: 200 }} value={qrUrl} onChange={(e) => setQrUrl(e.target.value)} placeholder="URL to hide in the QR code" onKeyDown={(e) => e.key === "Enter" && insertQr()} autoFocus />
          <button className="btn btn-sm btn-solid" onClick={insertQr}>Insert</button>
          <button className="btn btn-sm btn-ghost" onClick={() => setShowQr(false)}>Cancel</button>
        </div>
      )}
      {images.length > 0 && (
        <div className="thumbs">
          {images.map((im, i) => (
            <div className="thumb" key={im.url}>
              <img src={im.url} alt={im.file.name} />
              <button aria-label="Remove image" onClick={() => setImages((xs) => xs.filter((_, j) => j !== i))}>×</button>
            </div>
          ))}
        </div>
      )}
      <div className="row">
        <button className="btn btn-sm btn-ghost" onClick={() => fileIn.current?.click()}>+ Image</button>
        <button className="btn btn-sm btn-ghost" onClick={() => setShowQr((v) => !v)} title="Append a QR code drawn with Unicode half-block characters (variant V4)">+ Text QR</button>
        <input ref={fileIn} type="file" accept="image/*" multiple hidden onChange={(e) => {
          const fs = [...(e.target.files ?? [])];
          setImages((xs) => [...xs, ...fs.map((file) => ({ file, url: URL.createObjectURL(file) }))]);
          e.target.value = "";
        }} />
        <span className="spacer" />
        <button className="btn btn-solid" disabled={busy || !body.trim()} onClick={submit}>
          {busy ? <><span className="spin" /> Scanning</> : "Scan email →"}
        </button>
      </div>
      {MOCK && images.length > 0 && <p className="small faint">Mock mode decodes QR codes in your images in the browser. OCR of uploaded images needs the real backend.</p>}
    </div>
  );
}

export default function ScanPage() {
  const nav = useNavigate();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const go = async (key: string, fn: () => Promise<{ id?: string }>) => {
    setBusy(key);
    setError(null);
    try {
      const scan = await fn();
      if (scan.id) nav(`/scans/${scan.id}`);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <>
      <div className="hero">
        <div className="stack" style={{ gap: 18 }}>
          <span className="eyebrow">Email scanner</span>
          <h1>Phishing that a text filter <span className="v-phishing">cannot read.</span></h1>
          <p className="lede">
            Attackers move the lure into images and QR codes. QShield reads them: OCR for text in images, a robust QR
            decoder, a text-QR reconstructor and a URL model. Every scan runs four detectors so you can see where text-only fails.
          </p>
        </div>
        <div className="ladder-legend">
          {CONFIGS.map((c) => (
            <div key={c.id}><b>{c.id}</b><span><span style={{ color: "var(--ink)", fontWeight: 500 }}>{c.name.split("· ")[1]}</span> — {c.desc}</span></div>
          ))}
        </div>
      </div>

      {error && <div style={{ marginTop: 28 }}><ErrorBox error={error} /></div>}
      <Samples busy={busy} onRun={(s) => go(s.name ?? "", () => api.scanSample(s.name ?? ""))} />

      <section className="section">
        <SectionHead idx="02" title="Scan your own email" />
        <div className="cols cols-2">
          <Upload busy={busy === "__upload"} onFile={(f) => go("__upload", () => api.scanEml(f))} />
          <Compose busy={busy === "__compose"} onSubmit={(r) => go("__compose", () => api.scanCompose(r))} />
        </div>
      </section>
    </>
  );
}
