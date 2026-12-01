import { Fragment } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/client";
import { CONFIGS, type AnalysisResult, type ConfigId, type DecodedQr, type Scan } from "../api/types";
import ImageEvidence from "../components/ImageEvidence";
import { CellScore, ErrorBox, Loading, Meter, SectionHead, Verdict } from "../components/ui";
import { ago, ms, pct, when } from "../lib/format";
import { useAsync } from "../lib/useAsync";

const seg = (r: AnalysisResult | undefined, name: string) => r?.segments?.find((s) => s.segment === name);
type UrlEv = { url: string; score: number };
const urlEvidence = (r?: AnalysisResult): UrlEv[] => ((seg(r, "url")?.evidence as { urls?: UrlEv[] } | undefined)?.urls ?? []);
const isHb = (l: string) => /[█▀▄]/.test(l) && /^[█▀▄ ]+$/.test(l);

function saw(r: AnalysisResult | undefined): string[] {
  if (!r) return [];
  const out: string[] = [];
  const ocrChars = (r.ocr ?? []).reduce((n, o) => n + (o.text?.length ?? 0), 0);
  if (r.config !== "C1") out.push(ocrChars ? `OCR  ${ocrChars} chars` : "OCR  nothing");
  if (r.config === "C3" || r.config === "C4") out.push(`QR   ${r.qr_codes?.length ? `${r.qr_codes.length} decoded` : "none"}`);
  const u = seg(r, "url");
  out.push(`URL  ${u?.applicable ? pct(u.score) : "n/a"}`);
  out.push(`TXT  ${pct(seg(r, "text")?.score)}`);
  return out;
}

function explain(scan: Scan): { flipAt?: ConfigId; node: React.ReactNode } {
  const R = scan.results ?? {};
  const c1 = R.C1, c4 = R.C4;
  if (!c1 || !c4) return { node: null };
  if (c1.verdict === "legitimate" && c4.verdict === "phishing") {
    const flipAt = (["C2", "C3", "C4"] as ConfigId[]).find((c) => R[c]?.verdict === "phishing");
    const how =
      flipAt === "C2" ? "reading the lure hidden inside an image with OCR"
        : flipAt === "C3" ? "decoding the QR code and scoring the URL behind it"
          : (c4.qr_codes ?? []).some((q) => q.source === "text")
            ? "rebuilding a QR code drawn with text characters, which no image decoder can see"
            : "decoding a QR code the standard pyzbar decoder cannot read";
    return {
      flipAt,
      node: <>A text-only filter <span className="mark">would have delivered this email</span> (score {pct(c1.score)}). QShield caught it by {how}.</>,
    };
  }
  if (c4.verdict === "phishing") return { node: <>The lure is in plain text, so every detector, including text-only, flags it.</> };
  return { node: <>No detector found a phishing signal in the text, the images or any QR code.</> };
}

function Ladder({ scan, flipAt }: { scan: Scan; flipAt?: ConfigId }) {
  return (
    <div className="ladder">
      {CONFIGS.map((c) => {
        const r = scan.results?.[c.id];
        return (
          <div key={c.id} className={`rung${flipAt === c.id ? " flip" : ""}`}>
            {flipAt === c.id && <span className="flag">Verdict flips here</span>}
            <div className="cid"><span>{c.id}</span><Verdict verdict={r?.verdict} /></div>
            <div className="cname">{c.name.split("· ")[1]}</div>
            <div className="cdesc">{c.desc}</div>
            <div className={`score v-${r?.verdict}`}>{r ? pct(r.score) : "—"}</div>
            <Meter value={r?.score} threshold={r?.threshold ?? 0.5} />
            <div className="saw">{saw(r).map((l) => <div key={l} style={{ whiteSpace: "pre" }}>{l}</div>)}</div>
          </div>
        );
      })}
    </div>
  );
}

function DecoderMark({ name, ok }: { name: string; ok: boolean }) {
  return <span className={`dec ${ok ? "ok" : "no"}`} title={ok ? "decoded" : "not decoded"}>{ok ? "✓" : "✗"} {name}</span>;
}

function MailView({ scan }: { scan: Scan }) {
  const c3 = scan.results?.C3, c4 = scan.results?.C4;
  const n = scan.email?.imageCount ?? 0;
  const lines = (scan.email?.bodyText ?? "").split("\n");
  const text = lines.filter((l) => !isHb(l)).join("\n").replace(/\n{3,}/g, "\n\n").trim();
  const hb = lines.filter(isHb).join("\n");
  const imgQr = (r: AnalysisResult | undefined, i: number) => (r?.qr_codes ?? []).filter((q) => q.source === "image" && q.image_index === i);
  return (
    <div className="mail">
      <dl className="mail-head">
        <dt>From</dt><dd className="mono" style={{ fontSize: 13 }}>{scan.sender || "unknown"}</dd>
        <dt>Subject</dt><dd style={{ fontWeight: 600 }}>{scan.subject || "(no subject)"}</dd>
        <dt>Parts</dt><dd className="faint">{n} image{n === 1 ? "" : "s"}{hb ? " · 1 text-drawn QR" : ""}</dd>
      </dl>
      <div className="mail-body">
        <pre>{text || <span className="faint">(empty body)</span>}</pre>
        {hb && (
          <div className="attachment">
            <pre className="hb">{hb}</pre>
            <div className="row" style={{ gap: 8 }}>
              <span className="cap">QR CODE MADE OF TEXT CHARACTERS</span>
              <span className="spacer" />
              <DecoderMark name="image decoders" ok={false} />
              <DecoderMark name="half-block · C4" ok={(c4?.qr_codes ?? []).some((q) => q.source === "text")} />
            </div>
          </div>
        )}
        {Array.from({ length: n }, (_, i) => (
          <div className="attachment" key={i}>
            <ImageEvidence src={api.imageUrl(scan.id ?? "", i)} qrs={imgQr(c4, i)} alt={`Email image ${i + 1}`} />
            <div className="row" style={{ gap: 8 }}>
              <span className="cap">IMAGE {i + 1}</span>
              <span className="spacer" />
              {imgQr(c3, i).length + imgQr(c4, i).length === 0 ? <span className="dec none">no QR code found</span> : <>
                <DecoderMark name="pyzbar · C3" ok={imgQr(c3, i).length > 0} />
                <DecoderMark name="zxing-cpp · C4" ok={imgQr(c4, i).length > 0} />
              </>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function Findings({ scan }: { scan: Scan }) {
  const c4 = scan.results?.C4;
  const ocr = (c4?.ocr ?? []).filter((o) => o.text);
  const qrs: (DecodedQr & { cfg: string })[] = [];
  for (const c of ["C3", "C4"] as ConfigId[]) for (const q of scan.results?.[c]?.qr_codes ?? []) qrs.push({ ...q, cfg: c });
  const scores = new Map(urlEvidence(c4).concat(urlEvidence(scan.results?.C3)).map((u) => [u.url, u.score]));
  return (
    <div className="stack">
      <div className="sub-head">What the visual segment recovered</div>
      <div className="finding">
        <div className="k">OCR text</div>
        {ocr.length ? ocr.map((o) => <pre key={o.image_index}>{o.text}</pre>) : <span className="small faint">No text found in any image.</span>}
      </div>
      <div className="finding">
        <div className="k">QR payloads</div>
        {qrs.length === 0 ? <span className="small faint">No QR code decoded by C3 or C4.</span> : qrs.map((q, i) => {
          const s = scores.get(q.payload ?? "");
          return (
            <div key={i} className="stack" style={{ gap: 4 }}>
              <span className="payload">{q.payload}</span>
              <span className="small faint mono" style={{ fontSize: 11.5 }}>
                {q.cfg} · {q.decoder} · {q.source === "text" ? "body text" : `image ${(q.image_index ?? 0) + 1}`}
                {s != null && <> · URL model <span className={s >= 0.5 ? "v-phishing" : "v-legitimate"} style={{ fontWeight: 600 }}>{pct(s)}</span></>}
              </span>
            </div>
          );
        })}
      </div>
      <div className="finding" style={{ borderBottom: 0 }}>
        <div className="k">Body links</div>
        {(scan.email?.links?.length ?? 0) ? scan.email!.links!.map((l) => <span key={l} className="payload">{l}</span>)
          : <span className="small faint">None. The paper's URL model scores only URLs recovered from QR codes.</span>}
      </div>
    </div>
  );
}

function ScoreTable({ scan }: { scan: Scan }) {
  return (
    <div className="table-wrap">
      <table className="bt">
        <caption><b>EQ. 3</b>s = max(p<sub>text</sub>, p<sub>url</sub>) when a URL is decoded, else p<sub>text</sub>; threshold 0.5</caption>
        <thead><tr><th>Config</th><th>p_text</th><th>p_url</th><th>Fused s</th><th className="r">Verdict</th></tr></thead>
        <tbody>
          {CONFIGS.map((c) => {
            const r = scan.results?.[c.id];
            const u = seg(r, "url");
            return (
              <tr key={c.id}>
                <td><span className="mono" style={{ fontWeight: 600 }}>{c.id}</span> <span className="faint small">{c.name.split("· ")[1]}</span></td>
                <td className="n"><CellScore value={seg(r, "text")?.score} /></td>
                <td className="n"><CellScore value={u?.score} applicable={!!u?.applicable} /></td>
                <td className="n" style={{ fontWeight: 600 }}><CellScore value={r?.score} /></td>
                <td className="r"><Verdict verdict={r?.verdict} /></td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function Runtime({ scan }: { scan: Scan }) {
  const c4 = scan.results?.C4;
  const t = c4?.timings_ms ?? {};
  const total = Object.values(t).reduce((a, b) => a + (b ?? 0), 0);
  return (
    <div className="stack" style={{ gap: 20 }}>
      <div>
        <div className="sub-head">C4 timings</div>
        <dl className="kv">
          {Object.entries(t).map(([k, v]) => <Fragment key={k}><dt>{k}</dt><dd>{ms(v)}</dd></Fragment>)}
          <dt>total</dt><dd style={{ fontWeight: 600 }}>{ms(total)}</dd>
        </dl>
      </div>
      <div>
        <div className="sub-head">Models</div>
        <dl className="kv">
          {Object.entries(c4?.model_versions ?? {}).map(([k, v]) => <Fragment key={k}><dt>{k}</dt><dd>{v}</dd></Fragment>)}
        </dl>
      </div>
    </div>
  );
}

export default function Result() {
  const { id = "" } = useParams();
  const { data: scan, error, loading, reload } = useAsync(() => api.scan(id), [id]);

  if (loading) return <div className="stack" style={{ gap: 20 }}><Loading h={60} /><Loading h={140} /><Loading h={220} /></div>;
  if (error || !scan) return <div className="stack" style={{ gap: 16 }}><Link to="/" className="eyebrow">← New scan</Link><ErrorBox error={error ?? "Scan not found"} onRetry={reload} /></div>;

  const c4 = scan.results?.C4;
  const { flipAt, node } = explain(scan);

  return (
    <>
      <div className="row eyebrow" style={{ gap: 10 }}>
        <Link to="/" style={{ textDecoration: "none" }}>← New scan</Link>
        <span>/</span><span title={scan.id}>Scan {scan.id?.slice(0, 8)}</span>
        <span>/</span><span title={scan.createdAt}>{when(scan.createdAt)} · {ago(scan.createdAt)}</span>
        <span>/</span><span>{scan.source}</span>
      </div>
      <h1 style={{ marginTop: 16, overflowWrap: "anywhere" }}>{scan.subject || "(no subject)"}</h1>

      <div className="verdict-hero">
        <div>
          <div className="eyebrow">QShield verdict</div>
          <div className={`verdict-big v-${c4?.verdict}`} style={{ marginTop: 10 }}>{c4?.verdict === "phishing" ? "Phishing" : "Legitimate"}</div>
          <div className="verdict-meta">
            <div><span className="eyebrow">Fused score</span><b>{pct(c4?.score)}</b></div>
            <div><span className="eyebrow">Threshold</span><b>{c4?.threshold ?? 0.5}</b></div>
            <div><span className="eyebrow">Text-only said</span><b><Verdict verdict={scan.results?.C1?.verdict} /></b></div>
          </div>
        </div>
        <p className="explain">{node}</p>
      </div>

      <section className="section">
        <SectionHead idx="01" title="Four detectors, one email" aside="Each adds one capability to the one before" />
        <Ladder scan={scan} flipAt={flipAt} />
      </section>

      <section className="section">
        <SectionHead idx="02" title="The email, as QShield saw it" aside="QR codes outlined in red" />
        <div className="cols cols-main">
          <MailView scan={scan} />
          <Findings scan={scan} />
        </div>
      </section>

      <section className="section">
        <SectionHead idx="03" title="Scores" />
        <div className="cols cols-main">
          <ScoreTable scan={scan} />
          <Runtime scan={scan} />
        </div>
      </section>
    </>
  );
}
