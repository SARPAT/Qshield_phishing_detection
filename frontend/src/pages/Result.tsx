import { ArrowLeft, Check, Clock, Cpu, FileText, Image as ImageIcon, Link2, Lightbulb, QrCode, ShieldAlert, ShieldCheck, X } from "lucide-react";
import { Fragment } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { CONFIGS, type AnalysisResult, type ConfigId, type DecodedQr, type Scan } from "../api/types";
import ImageEvidence from "../components/ImageEvidence";
import { ErrorBox, Loading, RescuedPill, ScoreBar, SegRow, VerdictPill } from "../components/ui";
import { ago, ms, pct, when } from "../lib/format";
import { useAsync } from "../lib/useAsync";

const seg = (r: AnalysisResult | undefined, name: string) => r?.segments?.find((s) => s.segment === name);
type UrlEv = { url: string; score: number };
const urlEvidence = (r?: AnalysisResult): UrlEv[] => ((seg(r, "url")?.evidence as { urls?: UrlEv[] } | undefined)?.urls ?? []);

function why(r: AnalysisResult | undefined): string {
  if (!r) return "";
  const t = seg(r, "text"), u = seg(r, "url");
  const ocrChars = (r.ocr ?? []).reduce((n, o) => n + (o.text?.length ?? 0), 0);
  const parts: string[] = [];
  if (ocrChars) parts.push(`OCR read ${ocrChars} chars`);
  const q = r.qr_codes?.length ?? 0;
  if (r.config === "C3" || r.config === "C4") parts.push(q ? `${q} QR decoded` : "no QR decoded");
  if (u?.applicable) parts.push(`URL ${pct(u.score)}`);
  parts.push(`text ${pct(t?.score)}`);
  return parts.join(" · ");
}

function explain(scan: Scan): { flipAt?: ConfigId; message: string } {
  const R = scan.results ?? {};
  const c1 = R.C1, c4 = R.C4;
  if (!c1 || !c4) return { message: "" };
  if (c1.verdict === "legitimate" && c4.verdict === "phishing") {
    const flipAt = (["C2", "C3", "C4"] as ConfigId[]).find((c) => R[c]?.verdict === "phishing");
    const how =
      flipAt === "C2" ? "reading the text hidden inside an image (OCR)"
        : flipAt === "C3" ? "decoding the QR code and scoring the URL it hides"
          : (c4.qr_codes ?? []).some((q) => q.source === "text")
            ? "reconstructing a QR code drawn with text characters, which no image decoder can see"
            : "decoding a QR code that the common pyzbar decoder cannot read (e.g. inverted colours)";
    return { flipAt, message: `A text-only filter would have delivered this email (C1 score ${pct(c1.score)}). QShield caught it by ${how}.` };
  }
  if (c4.verdict === "phishing") return { message: "The lure is visible in the text layer, so every configuration flags it." };
  return { message: "No configuration found a phishing signal in the text, images, or QR codes." };
}

function Strip({ scan, flipAt }: { scan: Scan; flipAt?: ConfigId }) {
  return (
    <div className="strip">
      {CONFIGS.map((c) => {
        const r = scan.results?.[c.id];
        return (
          <div key={c.id} className={`cfg ${r?.verdict ?? ""} ${c.id === "C4" ? "is-c4" : ""}`}>
            {flipAt === c.id && <span className="pill rescue flip">flips here</span>}
            <div className="cfg-name">{c.name}</div>
            <div className="cfg-desc">{c.desc}</div>
            <div className="row" style={{ justifyContent: "space-between" }}>
              <span className="cfg-score">{r ? pct(r.score) : "—"}</span>
              <VerdictPill verdict={r?.verdict} />
            </div>
            <ScoreBar value={r?.score} threshold={r?.threshold ?? 0.5} />
            <div className="small muted">{why(r)}</div>
          </div>
        );
      })}
    </div>
  );
}

function Segments({ scan }: { scan: Scan }) {
  return (
    <section className="card">
      <div className="card-head">
        <div>
          <h2>Per-segment scores</h2>
          <p>Fused score s = max(p<sub>text</sub>, p<sub>url</sub>) when a URL is decoded, else p<sub>text</sub> (Eq. 3). Line marks the 0.5 threshold.</p>
        </div>
      </div>
      <div className="stack" style={{ gap: 16 }}>
        {CONFIGS.map((c) => {
          const r = scan.results?.[c.id];
          const u = seg(r, "url");
          return (
            <div key={c.id} className="stack" style={{ gap: 6 }}>
              <div className="row small" style={{ fontWeight: 650 }}>{c.name} <span className="spacer" /> <VerdictPill verdict={r?.verdict} /></div>
              <SegRow label="Text" value={seg(r, "text")?.score} threshold={r?.threshold} />
              <SegRow label="URL" value={u?.score} applicable={!!u?.applicable} threshold={r?.threshold} />
              <SegRow label={<b>Fused</b>} value={r?.score} threshold={r?.threshold} />
            </div>
          );
        })}
      </div>
    </section>
  );
}

function Evidence({ scan }: { scan: Scan }) {
  const c3 = scan.results?.C3, c4 = scan.results?.C4;
  const n = scan.email?.imageCount ?? 0;
  const imgQr = (r: AnalysisResult | undefined, i: number) => (r?.qr_codes ?? []).filter((q) => q.source === "image" && q.image_index === i);
  const textQr = (c4?.qr_codes ?? []).filter((q) => q.source === "text");
  if (!n && !textQr.length) {
    return (
      <section className="card">
        <h2 className="row"><ImageIcon size={18} color="var(--brand)" /> Visual evidence</h2>
        <p className="muted small" style={{ marginBottom: 0 }}>This email has no images and no text-drawn QR codes, so the visual segment had nothing to inspect.</p>
      </section>
    );
  }
  return (
    <section className="card">
      <div className="card-head">
        <div>
          <h2 className="row"><ImageIcon size={18} color="var(--brand)" /> Visual evidence</h2>
          <p>Images from the email with decoded QR codes outlined. pyzbar is the decoder used by C3; zxing-cpp is QShield's.</p>
        </div>
      </div>
      <div className="grid grid-2">
        {Array.from({ length: n }, (_, i) => {
          const q3 = imgQr(c3, i), q4 = imgQr(c4, i);
          const ocr = c4?.ocr?.find((o) => o.image_index === i);
          return (
            <div key={i} className="stack" style={{ gap: 10 }}>
              <ImageEvidence src={api.imageUrl(scan.id ?? "", i)} qrs={q4} alt={`Email image ${i + 1}`} />
              <div className="row small">
                <b>Image {i + 1}</b>
                <span className="spacer" />
                <DecoderChip name="pyzbar (C3)" ok={q3.length > 0} />
                <DecoderChip name="zxing-cpp (C4)" ok={q4.length > 0} />
              </div>
              {ocr && ocr.text ? <pre className="box small">{ocr.text}</pre> : <span className="small faint">OCR found no text in this image.</span>}
            </div>
          );
        })}
        {textQr.length > 0 && (
          <div className="stack" style={{ gap: 10 }}>
            <pre className="box" style={{ fontSize: 7, lineHeight: 1, letterSpacing: 0, width: "fit-content", maxWidth: "100%" }}>{halfBlockFrom(scan.email?.bodyText ?? "")}</pre>
            <div className="row small">
              <b>QR drawn in text</b>
              <span className="spacer" />
              <DecoderChip name="image decoders" ok={false} />
              <DecoderChip name="half-block (C4)" ok />
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function halfBlockFrom(body: string) {
  return body.split("\n").filter((l) => /[█▀▄]/.test(l)).join("\n");
}

function DecoderChip({ name, ok }: { name: string; ok: boolean }) {
  return (
    <span className={`pill ${ok ? "legitimate" : "phishing"}`} style={{ fontWeight: 550 }}>
      {ok ? <Check size={12} /> : <X size={12} />} {name}
    </span>
  );
}

function Payloads({ scan }: { scan: Scan }) {
  const all: (DecodedQr & { cfg: string })[] = [];
  for (const c of ["C3", "C4"] as ConfigId[]) for (const q of scan.results?.[c]?.qr_codes ?? []) all.push({ ...q, cfg: c });
  const scores = new Map(urlEvidence(scan.results?.C4).concat(urlEvidence(scan.results?.C3)).map((u) => [u.url, u.score]));
  return (
    <section className="card">
      <h2 className="row" style={{ marginBottom: 12 }}><QrCode size={18} color="var(--brand)" /> Decoded QR payloads &amp; URL scores</h2>
      {all.length === 0 ? (
        <p className="muted small" style={{ margin: 0 }}>No QR code was decoded under C3 or C4.</p>
      ) : (
        <div className="table-wrap">
          <table className="t">
            <thead><tr><th>Config</th><th>Decoder</th><th>Source</th><th>Payload</th><th className="num">URL score</th></tr></thead>
            <tbody>
              {all.map((q, i) => {
                const s = scores.get(q.payload ?? "");
                return (
                  <tr key={i}>
                    <td>{q.cfg}</td>
                    <td><code>{q.decoder}</code></td>
                    <td>{q.source === "text" ? "body text" : `image ${(q.image_index ?? 0) + 1}`}</td>
                    <td style={{ whiteSpace: "normal", wordBreak: "break-all" }}><Link2 size={12} /> <code>{q.payload}</code></td>
                    <td className="num">{s != null ? <span style={{ color: s >= 0.5 ? "var(--phish)" : "var(--legit)", fontWeight: 650 }}>{pct(s)}</span> : "—"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

function Timings({ scan }: { scan: Scan }) {
  const c4 = scan.results?.C4;
  const t = c4?.timings_ms ?? {};
  const total = Object.values(t).reduce((a, b) => a + (b ?? 0), 0);
  return (
    <section className="card">
      <h2 className="row" style={{ marginBottom: 12 }}><Clock size={18} color="var(--brand)" /> Timings (C4) &amp; models</h2>
      <dl className="kv">
        {Object.entries(t).map(([k, v]) => (<Fragment key={k}><dt>{k.toUpperCase()}</dt><dd>{ms(v)}</dd></Fragment>))}
        <dt><b>Total</b></dt><dd><b>{ms(total)}</b></dd>
      </dl>
      <hr style={{ border: 0, borderTop: "1px solid var(--border)", margin: "14px 0" }} />
      <dl className="kv">
        {Object.entries(c4?.model_versions ?? {}).map(([k, v]) => (<Fragment key={k}><dt><Cpu size={12} /> {k}</dt><dd><code>{v}</code></dd></Fragment>))}
      </dl>
    </section>
  );
}

export default function Result() {
  const { id = "" } = useParams();
  const { data: scan, error, loading, reload } = useAsync(() => api.scan(id), [id]);

  if (loading) return <div className="stack"><Loading h={40} /><Loading h={110} /><Loading h={200} /></div>;
  if (error || !scan) return <div className="stack"><Link to="/"><ArrowLeft size={14} /> Back to scan</Link><ErrorBox error={error ?? "Scan not found"} onRetry={reload} /></div>;

  const c4 = scan.results?.C4;
  const phish = c4?.verdict === "phishing";
  const rescued = scan.results?.C1?.verdict === "legitimate" && phish;
  const { flipAt, message } = explain(scan);

  return (
    <div className="stack">
      <div className="row small muted">
        <Link to="/" className="row" style={{ gap: 4 }}><ArrowLeft size={14} /> New scan</Link>
        <span>·</span><Link to="/history">History</Link>
      </div>
      <div className="page-head" style={{ marginBottom: 0 }}>
        <div style={{ minWidth: 0 }}>
          <h1 style={{ wordBreak: "break-word" }}>{scan.subject || "(no subject)"}</h1>
          <p className="row" style={{ gap: 8 }}>
            <span>From <code>{scan.sender || "unknown"}</code></span>
            <span>·</span><span title={scan.createdAt}>{when(scan.createdAt)} ({ago(scan.createdAt)})</span>
            <span className="pill">{scan.source}</span>
            {rescued && <RescuedPill />}
          </p>
        </div>
      </div>

      <div className={`verdict ${c4?.verdict ?? "legitimate"}`}>
        <div className="verdict-icon">{phish ? <ShieldAlert size={30} /> : <ShieldCheck size={30} />}</div>
        <div>
          <div style={{ opacity: 0.85, fontSize: 13, fontWeight: 600, letterSpacing: ".06em", textTransform: "uppercase" }}>QShield verdict (C4)</div>
          <div className="big">{phish ? "Phishing" : "Legitimate"}</div>
        </div>
        <div className="score">
          <div style={{ opacity: 0.85, fontSize: 13 }}>fused score</div>
          <b>{pct(c4?.score)}</b>
        </div>
      </div>

      {message && (
        <div className="callout" style={rescued ? undefined : { background: "var(--surface-2)" }}>
          <Lightbulb size={18} style={rescued ? undefined : { color: "var(--brand)" }} />
          <span>{message}</span>
        </div>
      )}

      <section>
        <h2 style={{ marginBottom: 10 }}>Detector comparison</h2>
        <Strip scan={scan} flipAt={flipAt} />
      </section>

      <Evidence scan={scan} />
      <Payloads scan={scan} />
      <div className="grid grid-2" style={{ alignItems: "start" }}>
        <Segments scan={scan} />
        <Timings scan={scan} />
      </div>
      <section className="card">
        <h2 className="row" style={{ marginBottom: 12 }}><FileText size={18} color="var(--brand)" /> Email body</h2>
        <pre className="box" style={{ lineHeight: /[█▀▄]/.test(scan.email?.bodyText ?? "") ? 1 : 1.5 }}>{scan.email?.bodyText || "(empty)"}</pre>
        {(scan.email?.links?.length ?? 0) > 0 && (
          <p className="small muted" style={{ marginBottom: 0 }}>Links in the body: {scan.email!.links!.map((l) => <code key={l} style={{ marginRight: 8 }}>{l}</code>)}</p>
        )}
      </section>
    </div>
  );
}
