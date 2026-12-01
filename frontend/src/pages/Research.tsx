import { useState } from "react";
import { figures, tableI, tableII, tableIII, tableIV } from "../research/data";
import { num, pval } from "../lib/format";

function Fig({ src, caption }: { src: string; caption: string }) {
  return (
    <figure className="fig">
      <a href={src} target="_blank" rel="noreferrer"><img src={src} alt={caption} loading="lazy" /></a>
      <figcaption>{caption}</figcaption>
    </figure>
  );
}

function Section({ id, title, takeaway, children }: { id: string; title: string; takeaway: string; children: React.ReactNode }) {
  return (
    <section className="card" id={id}>
      <h2 style={{ marginBottom: 10 }}>{title}</h2>
      <p className="takeaway">{takeaway}</p>
      <div className="stack">{children}</div>
    </section>
  );
}

const best = (vals: number[], lowerBetter = false) => (lowerBetter ? Math.min(...vals) : Math.max(...vals));

function TableI() {
  const lower = new Set(["FPR", "FP", "FN"]);
  return (
    <div className="table-wrap">
      <table className="t">
        <caption className="small muted" style={{ captionSide: "top", textAlign: "left", paddingBottom: 6 }}>TABLE I · Text classifiers on the email test set (n = 2,627)</caption>
        <thead><tr><th>Metric</th>{tableI.models.map((m) => <th key={m} className="num">{m}</th>)}</tr></thead>
        <tbody>
          {tableI.rows.map((r) => {
            const b = best(r.values, lower.has(r.metric));
            return (
              <tr key={r.metric}>
                <td>{r.metric}</td>
                {r.values.map((v, i) => <td key={i} className={`num ${v === b ? "best" : ""}`}>{r.integer ? v : num(v, 4)}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function TableII() {
  return (
    <div className="table-wrap">
      <table className="t">
        <caption className="small muted" style={{ captionSide: "top", textAlign: "left", paddingBottom: 6 }}>
          TABLE II · Hostname-only URL classifiers on unseen registered domains. (A) full test set, {tableII.nFull.toLocaleString()} hosts; (B) apex-only subset, {tableII.nApex.toLocaleString()} hosts.
        </caption>
        <thead><tr><th>Metric</th>{tableII.models.map((m) => <th key={m} className="num">{m}</th>)}</tr></thead>
        <tbody>
          {tableII.rows.map((r) => {
            const b = best(r.values, r.metric.includes("FPR"));
            return (
              <tr key={r.metric}>
                <td>{r.metric}</td>
                {r.values.map((v, i) => <td key={i} className={`num ${v === b ? "best" : ""}`}>{num(v, 4)}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function heat(v: number) {
  // 0 -> red, 100 -> green, mixed into the surface colour so text stays readable in both themes
  const hue = Math.round((v / 100) * 140);
  return { background: `hsl(${hue} 70% 50% / 0.22)` };
}

function TableIII() {
  return (
    <div className="table-wrap">
      <table className="t heat">
        <caption className="small muted" style={{ captionSide: "top", textAlign: "left", paddingBottom: 6 }}>
          TABLE III · Decode success (%) on 1,000 codes per variant · pyzbar {tableIII.versions.pyzbar}, OpenCV {tableIII.versions.opencv}, zxing-cpp {tableIII.versions["zxing-cpp"]}
        </caption>
        <thead><tr><th>Variant</th>{tableIII.decoderLabels.map((d) => <th key={d} className="num" style={{ textAlign: "center" }}>{d}</th>)}</tr></thead>
        <tbody>
          {tableIII.rows.map((r) => (
            <tr key={r.variant} className={r.total ? "total" : ""}>
              <td>{r.variant}</td>
              {r.values.map((v, i) => <td key={i} className="cell" style={heat(v)}>{v.toFixed(1)}</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

type M = "recall" | "fpr" | "f1" | "auc";
const METRICS: { id: M; label: string; good: "high" | "low" }[] = [
  { id: "recall", label: "Recall", good: "high" },
  { id: "fpr", label: "FPR", good: "low" },
  { id: "f1", label: "F1", good: "high" },
  { id: "auc", label: "ROC-AUC", good: "high" },
];

function TableIV() {
  const [m, setM] = useState<M>("recall");
  const meta = METRICS.find((x) => x.id === m)!;
  const color = (v: number) => {
    const g = meta.good === "high" ? v : 1 - Math.min(1, v * 3);
    return { background: `hsl(${Math.round(g * 140)} 70% 50% / 0.24)` };
  };
  return (
    <div className="stack" style={{ gap: 10 }}>
      <div className="row">
        <span className="small muted">TABLE IV · Controlled evasion benchmark, 1,000 emails per variant (500 phishing / 500 legitimate)</span>
        <span className="spacer" />
        <div className="tabs">{METRICS.map((x) => <button key={x.id} className={m === x.id ? "on" : ""} onClick={() => setM(x.id)}>{x.label}</button>)}</div>
      </div>
      <div className="table-wrap">
        <table className="t heat">
          <thead><tr><th>Variant</th>{tableIV.configLabels.map((c) => <th key={c} style={{ textAlign: "center" }}>{c}</th>)}</tr></thead>
          <tbody>
            {tableIV.variants.map((v) => (
              <tr key={v}>
                <td>{v}</td>
                {tableIV.configs.map((c) => {
                  const r = tableIV.get(v, c);
                  return <td key={c} className="cell" style={r ? color(r[m]) : undefined}>{r ? num(r[m], 3) : "—"}</td>;
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function McNemarE4() {
  const rows = tableIV.mcnemar.filter((r) => !r.variant.startsWith("V0"));
  return (
    <div className="table-wrap">
      <table className="t">
        <caption className="small muted" style={{ captionSide: "top", textAlign: "left", paddingBottom: 6 }}>Exact McNemar test (Eq. 6), QShield C4 against each baseline</caption>
        <thead><tr><th>Variant</th><th>Baseline</th><th className="num">C4 right, baseline wrong</th><th className="num">C4 wrong, baseline right</th><th className="num">p</th></tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              <td>{r.variant}</td><td>{r.B}</td>
              <td className="num">{r.A_right_B_wrong}</td><td className="num">{r.A_wrong_B_right}</td>
              <td className={`num ${r.p_value_exact < 0.05 ? "best" : ""}`}>{r.A_right_B_wrong + r.A_wrong_B_right === 0 ? "identical" : pval(r.p_value_exact)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function Research() {
  const c1v1 = tableIV.get("V1 lure-as-image", "C1 text");
  const c1v0 = tableIV.get("V0 original", "C1 text");
  const inv = tableIII.rows.find((r) => r.variant.startsWith("Inverted"));
  const apexF1 = tableII.rows.find((r) => r.metric === "(B) F1")!.values;
  const acc = tableI.rows.find((r) => r.metric === "Accuracy")!.values;
  const qsRecalls = tableIV.variants.filter((v) => !v.startsWith("V0")).map((v) => tableIV.get(v, "C4 QShield")?.recall ?? 0);

  return (
    <div className="stack">
      <div className="page-head">
        <div>
          <h1>Research results</h1>
          <p>
            The four experiments from <i>QShield: AI-Powered Multi-Modal Phishing Detection with OCR and QR-Code Analysis</i>.
            Every number below is loaded from the committed experiment outputs, not typed in.
          </p>
        </div>
        <nav className="tabs">{["e1", "e2", "e3", "e4"].map((e) => <a key={e} href={`#${e}`} style={{ padding: "6px 12px" }}>{e.toUpperCase()}</a>)}</nav>
      </div>

      <div className="grid grid-4">
        <div className="card kpi"><div className="label">Clean-text accuracy (E1)</div><div className="hero-num">{(Math.min(...acc) * 100).toFixed(1)}–{(Math.max(...acc) * 100).toFixed(1)}%</div><div className="sub">Saturated: models are statistically tied</div></div>
        <div className="card kpi"><div className="label">URL F1, apex-only (E2)</div><div className="hero-num">{Math.max(...apexF1).toFixed(2)}</div><div className="sub">after removing a {(tableII.shortcutAccuracy * 100).toFixed(2)}% formatting shortcut</div></div>
        <div className="card kpi"><div className="label">pyzbar on inverted QR (E3)</div><div className="hero-num" style={{ color: "var(--phish)" }}>{inv?.values[0].toFixed(0)}%</div><div className="sub">zxing-cpp: {inv?.values[2].toFixed(0)}%</div></div>
        <div className="card kpi"><div className="label">Text-only recall under evasion (E4)</div><div className="hero-num"><span className="faint" style={{ fontSize: 26 }}>{c1v0?.recall.toFixed(2)} →</span> <span style={{ color: "var(--phish)" }}>{c1v1?.recall.toFixed(2)}</span></div><div className="sub">QShield restores {Math.min(...qsRecalls).toFixed(2)}–{Math.max(...qsRecalls).toFixed(2)}</div></div>
      </div>

      <Section id="e1" title="E1 · Text classification on clean email" takeaway="On clean text, TF-IDF + Logistic Regression is as good as DistilBERT (McNemar p > 0.05): text-only detection is saturated, so the open problem is elsewhere.">
        <TableI />
        <div className="table-wrap">
          <table className="t">
            <thead><tr><th>McNemar</th><th>vs</th><th className="num">p</th></tr></thead>
            <tbody>{tableI.mcnemar.map((r) => <tr key={r.A + r.B}><td>{r.A}</td><td>{r.B}</td><td className="num">{num(r.p_value_exact, 3)}</td></tr>)}</tbody>
          </table>
        </div>
        <div className="grid grid-2">{figures.e1.map((f) => <Fig key={f.caption} {...f} />)}</div>
      </Section>

      <Section id="e2" title="E2 · URL classification without the formatting shortcut" takeaway={`PhiUSIIL can be "solved" at ${(tableII.shortcutAccuracy * 100).toFixed(2)}% by a formatting rule. On canonical hostnames split by registered domain, the best F1 is ${Math.max(...tableII.rows[0].values).toFixed(2)}, and ${Math.max(...apexF1).toFixed(2)} on apex-only hosts.`}>
        <TableII />
        <div className="grid grid-2">{figures.e2.map((f) => <Fig key={f.caption} {...f} />)}</div>
      </Section>

      <Section id="e3" title="E3 · QR decoder robustness" takeaway="Decoder choice alone moves recovery between 0% and 100%. The common Python decoder (pyzbar) is blind to inverted-colour codes; zxing-cpp reads every variant.">
        <TableIII />
        <div className="grid grid-2">{figures.e3.map((f) => <Fig key={f.caption} {...f} />)}</div>
      </Section>

      <Section id="e4" title="E4 · Controlled evasion benchmark (main result)" takeaway={`Move the lure out of the text layer and a text-only detector drops to chance (recall ${c1v1?.recall.toFixed(3)}, ROC-AUC ${c1v1?.auc.toFixed(3)}). QShield recovers every variant, at the cost of a higher FPR under max-fusion.`}>
        <TableIV />
        <McNemarE4 />
        <div className="grid grid-2">{figures.e4.map((f) => <Fig key={f.caption} {...f} />)}</div>
      </Section>
    </div>
  );
}
