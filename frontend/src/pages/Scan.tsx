import { FileUp, ImagePlus, Mail, PenLine, QrCode, Send, Sparkles, X } from "lucide-react";
import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, MOCK } from "../api/client";
import type { ComposeRequest, Sample } from "../api/types";
import { ErrorBox, Loading, VerdictPill } from "../components/ui";
import { encodeHalfBlock } from "../lib/halfblock";
import { useAsync } from "../lib/useAsync";

const VARIANT_HINT: Record<string, string> = {
  V0: "Original",
  V1: "Lure as image",
  V2: "Plain QR",
  V3: "Inverted QR",
  V4: "ASCII QR",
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
    <section className="card">
      <div className="card-head">
        <div>
          <h2 className="row"><Sparkles size={18} color="var(--brand)" /> One-click demo samples</h2>
          <p>The evasion variants from the paper's E4 benchmark. Each scan runs all four detector configurations side by side.</p>
        </div>
      </div>
      {error && <ErrorBox error={error} onRetry={reload} />}
      {loading && <div className="grid grid-4">{[0, 1, 2, 3].map((i) => <Loading key={i} h={130} />)}</div>}
      {!loading && !error && items.length === 0 && (
        <div className="empty small">No demo samples yet. They appear once <code>demo_samples/index.json</code> is filled (stream S3).</div>
      )}
      <div className="grid grid-4">
        {items.map((s) => (
          <button key={s.name} className="sample" disabled={!!busy} onClick={() => onRun(s)}>
            <div className="row">
              <span className="variant-tag">{s.variant}</span>
              <span className="small" style={{ fontWeight: 600 }}>{VARIANT_HINT[s.variant ?? ""] ?? ""}</span>
              <span className="spacer" />
              {busy === s.name ? <span className="spinner" style={{ color: "var(--brand)" }} /> : <VerdictPill verdict={s.label} />}
            </div>
            <div className="desc">{s.description}</div>
            <div className="name">{s.name}</div>
          </button>
        ))}
      </div>
    </section>
  );
}

function Upload({ onFile, busy }: { onFile: (f: File) => void; busy: boolean }) {
  const [over, setOver] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  return (
    <section className="card">
      <div className="card-head">
        <div>
          <h2 className="row"><FileUp size={18} color="var(--brand)" /> Upload an email</h2>
          <p>Drop a raw <code>.eml</code> file exported from any mail client.</p>
        </div>
      </div>
      <div
        className={`dropzone${over ? " over" : ""}`}
        onClick={() => input.current?.click()}
        onDragOver={(e) => { e.preventDefault(); setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => {
          e.preventDefault();
          setOver(false);
          const f = e.dataTransfer.files?.[0];
          if (f) onFile(f);
        }}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current?.click()}
      >
        {busy ? <span className="spinner" /> : <Mail size={34} strokeWidth={1.5} />}
        <strong style={{ color: "var(--text)" }}>{busy ? "Analysing…" : "Drag & drop an .eml here"}</strong>
        <span className="small">or click to choose a file</span>
        <input ref={input} type="file" accept=".eml,message/rfc822" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
      </div>
      <p className="small muted" style={{ marginBottom: 0 }}>
        Text, inline images and attachments are analysed. Images go through OCR and QR decoding; the body is also searched for QR codes drawn in text characters.
      </p>
    </section>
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
    <section className="card">
      <div className="card-head">
        <div>
          <h2 className="row"><PenLine size={18} color="var(--brand)" /> Compose a test email</h2>
          <p>Build your own evasion: hide the lure in an image, attach a QR code, or draw one in text.</p>
        </div>
      </div>
      <div className="stack" style={{ gap: 12 }}>
        <div className="grid grid-2" style={{ gap: 12 }}>
          <label className="field">Subject<input className="input" value={subject} onChange={(e) => setSubject(e.target.value)} /></label>
          <label className="field">Sender<input className="input" value={sender} onChange={(e) => setSender(e.target.value)} /></label>
        </div>
        <label className="field">
          Body
          <textarea className="textarea" value={body} onChange={(e) => setBody(e.target.value)} spellCheck={false} />
        </label>
        {showQr && (
          <div className="row" style={{ background: "var(--surface-2)", padding: 10, borderRadius: 12 }}>
            <input className="input" style={{ flex: 1, minWidth: 200 }} value={qrUrl} onChange={(e) => setQrUrl(e.target.value)} placeholder="URL to encode" onKeyDown={(e) => e.key === "Enter" && insertQr()} />
            <button className="btn btn-sm btn-primary" onClick={insertQr}>Insert</button>
            <button className="btn btn-sm" onClick={() => setShowQr(false)}>Cancel</button>
          </div>
        )}
        {images.length > 0 && (
          <div className="thumbs">
            {images.map((im, i) => (
              <div className="thumb" key={im.url}>
                <img src={im.url} alt={im.file.name} />
                <button className="btn btn-sm icon-btn" aria-label="Remove image" onClick={() => setImages((xs) => xs.filter((_, j) => j !== i))}><X size={12} /></button>
              </div>
            ))}
          </div>
        )}
        <div className="row">
          <button className="btn btn-sm" onClick={() => fileIn.current?.click()}><ImagePlus size={15} /> Add image</button>
          <button className="btn btn-sm" onClick={() => setShowQr((v) => !v)} title="Append a QR code drawn with Unicode half-block characters (variant V4)"><QrCode size={15} /> Insert text QR</button>
          <input ref={fileIn} type="file" accept="image/*" multiple hidden onChange={(e) => {
            const fs = [...(e.target.files ?? [])];
            setImages((xs) => [...xs, ...fs.map((file) => ({ file, url: URL.createObjectURL(file) }))]);
            e.target.value = "";
          }} />
          <span className="spacer" />
          <button className="btn btn-primary" disabled={busy || !body.trim()} onClick={submit}>
            {busy ? <span className="spinner" /> : <Send size={15} />} Scan email
          </button>
        </div>
        {MOCK && images.length > 0 && (
          <p className="small faint" style={{ margin: 0 }}>Mock mode decodes QR codes in your images in the browser; OCR of uploaded images needs the real backend.</p>
        )}
      </div>
    </section>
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
    <div className="stack">
      <div className="page-head">
        <div>
          <h1>Scan an email</h1>
          <p>
            QShield reads what a text filter cannot: text inside images (OCR), QR codes in images and in plain text,
            and the URLs they hide. Every scan is compared against a text-only detector.
          </p>
        </div>
      </div>
      {error && <ErrorBox error={error} />}
      <Samples busy={busy} onRun={(s) => go(s.name ?? "", () => api.scanSample(s.name ?? ""))} />
      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <Upload busy={busy === "__upload"} onFile={(f) => go("__upload", () => api.scanEml(f))} />
        <Compose busy={busy === "__compose"} onSubmit={(r) => go("__compose", () => api.scanCompose(r))} />
      </div>
    </div>
  );
}
