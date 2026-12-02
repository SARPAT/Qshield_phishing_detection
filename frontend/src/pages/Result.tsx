import { Fragment } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { CONFIGS, type AnalysisResult, type ConfigId, type DecodedQr, type Scan } from "../api/types";
import ImageEvidence from "../components/ImageEvidence";
import { ErrorBox, Loading, Verdict } from "../components/ui";
import { ms, pct, when } from "../lib/format";
import { useAsync } from "../lib/useAsync";

const SHORT: Record<ConfigId, string> = { C1: "Text only", C2: "+ OCR", C3: "+ QR (pyzbar)", C4: "QShield" };
const seg = (r: AnalysisResult | undefined, name: string) => r?.segments?.find((s) => s.segment === name);
type UrlEv = { url: string; score: number };
const urlScores = (r?: AnalysisResult): UrlEv[] => ((seg(r, "url")?.evidence as { urls?: UrlEv[] } | undefined)?.urls ?? []);
const isHb = (l: string) => /[█▀▄]/.test(l) && /^[█▀▄ ]+$/.test(l);

function Decoders({ c3, c4 }: { c3: boolean; c4: boolean }) {
  const m = (ok: boolean) => <span className={ok ? "green" : "red"}>{ok ? "✓" : "✗"}</span>;
  return <div className="decs"><span>pyzbar {m(c3)}</span><span>zxing-cpp {m(c4)}</span></div>;
}

function Evidence({ scan }: { scan: Scan }) {
  const c3 = scan.results?.C3, c4 = scan.results?.C4;
  const n = scan.email?.imageCount ?? 0;
  const hb = (scan.email?.bodyText ?? "").split("\n").filter(isHb).join("\n");
  const onImg = (r: AnalysisResult | undefined, i: number) => (r?.qr_codes ?? []).filter((q) => q.source === "image" && q.image_index === i);
  const ocr = (c4?.ocr ?? []).filter((o) => o.text?.trim());
  const qrs: DecodedQr[] = c4?.qr_codes ?? [];
  const scores = new Map(urlScores(c4).map((u) => [u.url, u.score]));
  if (!n && !hb) return null;

  return (
    <div className="evidence">
      <div className="media">
        {Array.from({ length: n }, (_, i) => {
          const a = onImg(c3, i).length > 0, b = onImg(c4, i).length > 0;
          return (
            <div key={i}>
              <ImageEvidence src={api.imageUrl(scan.id ?? "", i)} qrs={onImg(c4, i)} alt={`Image ${i + 1}`} />
              {(a || b) && <Decoders c3={a} c4={b} />}
            </div>
          );
        })}
        {hb && (
          <div style={{ maxWidth: "100%" }}>
            <pre className="hb">{hb}</pre>
            <div className="decs"><span>Image decoders <span className="red">✗</span></span><span>Text QR reader <span className={qrs.some((q) => q.source === "text") ? "green" : "red"}>{qrs.some((q) => q.source === "text") ? "✓" : "✗"}</span></span></div>
          </div>
        )}
      </div>
      <div className="facts">
        {ocr.length > 0 && (
          <div className="fact">
            <h3>Text found in image</h3>
            {ocr.map((o) => <pre key={o.image_index}>{o.text?.trim()}</pre>)}
          </div>
        )}
        {qrs.map((q, i) => {
          const s = scores.get(q.payload ?? "");
          return (
            <div className="fact" key={i}>
              <h3>QR code link</h3>
              <div className="url">{q.payload}</div>
              {s != null && <div className="small" style={{ marginTop: 6 }}>URL model: <span className={s >= 0.5 ? "red" : "green"}>{pct(s)}</span></div>}
            </div>
          );
        })}
        {!ocr.length && !qrs.length && <p className="small faint">Nothing readable in the images.</p>}
      </div>
    </div>
  );
}

function Details({ scan }: { scan: Scan }) {
  const c4 = scan.results?.C4;
  const t = c4?.timings_ms ?? {};
  const total = Object.values(t).reduce((a, b) => a + (b ?? 0), 0);
  const text = (scan.email?.bodyText ?? "").split("\n").filter((l) => !isHb(l)).join("\n").trim();
  return (
    <details className="more">
      <summary>Details</summary>
      <div className="evidence" style={{ marginTop: 0 }}>
        <div className="table-wrap">
          <table className="t">
            <thead><tr><th>Detector</th><th className="r">Text</th><th className="r">URL</th><th className="r">Fused</th></tr></thead>
            <tbody>
              {CONFIGS.map((c) => {
                const r = scan.results?.[c.id];
                const u = seg(r, "url");
                return (
                  <tr key={c.id}>
                    <td>{SHORT[c.id]}</td>
                    <td className="n r">{pct(seg(r, "text")?.score)}</td>
                    <td className="n r">{u?.applicable ? pct(u.score) : <span className="faint">–</span>}</td>
                    <td className={`n r ${r?.verdict === "phishing" ? "red" : "green"}`}>{pct(r?.score)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <p className="small faint" style={{ marginTop: 8 }}>Fused = max(text, URL), threshold 0.5.</p>
        </div>
        <dl className="kv">
          <dt>From</dt><dd>{scan.sender}</dd>
          <dt>Received</dt><dd>{when(scan.createdAt)}</dd>
          {Object.entries(t).map(([k, v]) => <Fragment key={k}><dt>{k.toUpperCase()} time</dt><dd>{ms(v)}</dd></Fragment>)}
          <dt>Total</dt><dd>{ms(total)}</dd>
          {Object.entries(c4?.model_versions ?? {}).map(([k, v]) => <Fragment key={k}><dt>{k[0].toUpperCase() + k.slice(1)} model</dt><dd>{v}</dd></Fragment>)}
        </dl>
      </div>
      {text && <><h3 className="small muted" style={{ fontWeight: 500, margin: "28px 0 6px" }}>Body</h3><pre className="body">{text}</pre></>}
    </details>
  );
}

export default function Result() {
  const { id = "" } = useParams();
  const { data: scan, error, loading, reload } = useAsync(() => api.scan(id), [id]);

  if (loading) return <><Loading h={40} /><div style={{ height: 16 }} /><Loading h={180} /></>;
  if (error || !scan) return <><Link to="/" className="small muted">← Back</Link><div style={{ height: 16 }} /><ErrorBox error={error ?? "Scan not found"} onRetry={reload} /></>;

  const c1 = scan.results?.C1, c4 = scan.results?.C4;
  const missed = c1?.verdict === "legitimate" && c4?.verdict === "phishing";

  return (
    <>
      <Link to="/" className="small muted">← Back</Link>
      <h1 style={{ marginTop: 14, overflowWrap: "anywhere" }}>{scan.subject || "(no subject)"}</h1>
      <p className="small muted" style={{ marginTop: 4 }}>{scan.sender}</p>

      <div className="verdict">
        <span className={`word ${c4?.verdict === "phishing" ? "red" : "green"}`}>{c4?.verdict === "phishing" ? "Phishing" : "Legitimate"}</span>
        <span className="score num">{pct(c4?.score)}</span>
      </div>
      {missed && <p className="muted">A text-only filter would have let this through.</p>}

      <div className="configs">
        {CONFIGS.map((c) => {
          const r = scan.results?.[c.id];
          return (
            <div key={c.id} className={`config ${r?.verdict ?? ""}`}>
              <div className="name">{SHORT[c.id]}</div>
              <div className="val num">{pct(r?.score)}</div>
              <div className="v"><Verdict verdict={r?.verdict} /></div>
            </div>
          );
        })}
      </div>

      <Evidence scan={scan} />
      <Details scan={scan} />
    </>
  );
}
