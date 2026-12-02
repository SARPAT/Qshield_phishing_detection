import { useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api/client";
import type { ComposeRequest, Sample } from "../api/types";
import { ErrorBox, Loading } from "../components/ui";
import { encodeHalfBlock } from "../lib/halfblock";
import { useAsync } from "../lib/useAsync";

const NAME: Record<string, string> = {
  V0: "Plain text",
  V1: "Text in image",
  V2: "QR code",
  V3: "Inverted QR",
  V4: "QR made of text",
  V5: "Image + inverted QR",
};

const SAFE_NAME: Record<string, string> = { V0: "Normal email", V2: "Harmless QR code" };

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
  if (error) return <ErrorBox error={error} onRetry={reload} />;
  if (loading) return <Loading h={96} />;
  if (!items.length) return <p className="small faint">No samples bundled.</p>;
  return (
    <div className="samples">
      {items.map((s) => (
        <button key={s.name} className="sample" disabled={!!busy} onClick={() => onRun(s)} title={s.description}>
          <span className="v">{s.variant}</span>
          <span className="n">{(s.label === "legitimate" ? SAFE_NAME[s.variant ?? ""] : undefined) ?? NAME[s.variant ?? ""] ?? s.name}</span>
          {busy === s.name ? <span className="spin" /> : <span className="dot" style={{ background: s.label === "phishing" ? "var(--red)" : "var(--green)" }} title={s.label} />}
        </button>
      ))}
    </div>
  );
}

function Compose({ onSubmit, busy }: { onSubmit: (r: ComposeRequest) => void; busy: boolean }) {
  const [subject, setSubject] = useState("Document for your review");
  const [sender, setSender] = useState("admin@office-docs.example");
  const [body, setBody] = useState("Please see the attached document.");
  const [images, setImages] = useState<{ file: File; url: string }[]>([]);
  const [qrUrl, setQrUrl] = useState("");
  const [showQr, setShowQr] = useState(false);
  const fileIn = useRef<HTMLInputElement>(null);

  const insertQr = () => {
    if (!qrUrl.trim()) return;
    setBody((b) => `${b.trimEnd()}\n\n${encodeHalfBlock(qrUrl.trim())}\n`);
    setShowQr(false);
    setQrUrl("");
  };
  const submit = async () => {
    const imgs = await Promise.all(images.map(async ({ file }) => ({ filename: file.name, contentType: file.type || "image/png", dataBase64: await readAsBase64(file) })));
    onSubmit({ subject, sender, bodyText: body, images: imgs });
  };

  return (
    <div className="compose">
      <div className="two">
        <label><span className="label">From</span><input className="input" value={sender} onChange={(e) => setSender(e.target.value)} /></label>
        <label><span className="label">Subject</span><input className="input" value={subject} onChange={(e) => setSubject(e.target.value)} /></label>
      </div>
      <label><span className="label">Body</span><textarea className="textarea" value={body} onChange={(e) => setBody(e.target.value)} spellCheck={false} /></label>
      {showQr && (
        <div className="row">
          <input className="input" style={{ flex: 1, minWidth: 220 }} value={qrUrl} onChange={(e) => setQrUrl(e.target.value)} placeholder="https://…" onKeyDown={(e) => e.key === "Enter" && insertQr()} autoFocus />
          <button className="btn sm" onClick={insertQr}>Insert</button>
        </div>
      )}
      {images.length > 0 && (
        <div className="thumbs">
          {images.map((im, i) => (
            <div className="thumb" key={im.url}>
              <img src={im.url} alt={im.file.name} />
              <button aria-label="Remove" onClick={() => setImages((xs) => xs.filter((_, j) => j !== i))}>×</button>
            </div>
          ))}
        </div>
      )}
      <div className="row">
        <button className="btn sm" onClick={() => fileIn.current?.click()}>Add image</button>
        <button className="btn sm" onClick={() => setShowQr((v) => !v)} title="Draw a QR code with text characters">Add text QR</button>
        <input ref={fileIn} type="file" accept="image/*" multiple hidden onChange={(e) => {
          const fs = [...(e.target.files ?? [])];
          setImages((xs) => [...xs, ...fs.map((file) => ({ file, url: URL.createObjectURL(file) }))]);
          e.target.value = "";
        }} />
        <span className="spacer" />
        <button className="btn primary" disabled={busy || !body.trim()} onClick={submit}>{busy ? <span className="spin" /> : null} Scan</button>
      </div>
    </div>
  );
}

export default function ScanPage() {
  const nav = useNavigate();
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [over, setOver] = useState(false);
  const [composing, setComposing] = useState(false);
  const input = useRef<HTMLInputElement>(null);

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
  const onFile = (f: File) => go("__upload", () => api.scanEml(f));

  return (
    <>
      <div className="page-title"><h1>Scan an email</h1></div>
      {error && <ErrorBox error={error} />}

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
        {busy === "__upload" ? <span className="spin" /> : <strong>Drop an .eml file</strong>}
        <span className="small">or click to browse</span>
        <input ref={input} type="file" accept=".eml,message/rfc822" hidden onChange={(e) => { const f = e.target.files?.[0]; if (f) onFile(f); e.target.value = ""; }} />
      </div>
      <div style={{ marginTop: 12 }}>
        <button className="text-btn small" onClick={() => setComposing((v) => !v)}>{composing ? "Close editor" : "Or write one"}</button>
      </div>
      {composing && <Compose busy={busy === "__compose"} onSubmit={(r) => go("__compose", () => api.scanCompose(r))} />}

      <h2 style={{ margin: "48px 0 14px" }}>Samples</h2>
      <Samples busy={busy} onRun={(s) => go(s.name ?? "", () => api.scanSample(s.name ?? ""))} />
    </>
  );
}
