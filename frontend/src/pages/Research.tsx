import { useState } from "react";
import { num, pval } from "../lib/format";
import { figures, tableI, tableII, tableIII, tableIV } from "../research/data";

function Figs({ items }: { items: { src: string; caption: string }[] }) {
  return (
    <div className="figs">
      {items.map((f) => (
        <figure key={f.src}>
          <a href={f.src} target="_blank" rel="noreferrer"><img src={f.src} alt={f.caption} loading="lazy" /></a>
          <figcaption>{f.caption.split(" · ").pop()}</figcaption>
        </figure>
      ))}
    </div>
  );
}

const best = (vals: number[], lower = false) => (lower ? Math.min(...vals) : Math.max(...vals));

function MetricTable({ models, rows, lower }: { models: string[]; rows: { metric: string; values: number[]; integer?: boolean }[]; lower: (m: string) => boolean }) {
  return (
    <div className="table-wrap">
      <table className="t">
        <thead><tr><th></th>{models.map((m) => <th key={m} className="r">{m}</th>)}</tr></thead>
        <tbody>
          {rows.map((r) => {
            const b = best(r.values, lower(r.metric));
            return (
              <tr key={r.metric}>
                <td className="muted">{r.metric}</td>
                {r.values.map((v, i) => <td key={i} className={`n r ${v === b ? "best" : ""}`}>{r.integer ? v : num(v, 4)}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function TableIII() {
  return (
    <div className="table-wrap">
      <table className="t">
        <thead><tr><th>QR variant</th>{tableIII.decoderLabels.map((d) => <th key={d} className="r">{d}</th>)}</tr></thead>
        <tbody>
          {tableIII.rows.map((r) => (
            <tr key={r.variant} className={r.total ? "total" : ""}>
              <td>{r.variant}</td>
              {r.values.map((v, i) => <td key={i} className={`n r ${v < 50 ? "red" : ""}`}>{v.toFixed(1)}%</td>)}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const VNAME: Record<string, string> = { V0: "Original", V1: "Text in image", V2: "QR code", V3: "Inverted QR", V4: "QR made of text", V5: "Image + inverted QR" };

type M = "recall" | "fpr" | "f1" | "auc";
const METRICS: { id: M; label: string }[] = [
  { id: "recall", label: "Recall" },
  { id: "fpr", label: "FPR" },
  { id: "f1", label: "F1" },
  { id: "auc", label: "ROC-AUC" },
];

function TableIV() {
  const [m, setM] = useState<M>("recall");
  const bad = (v: number) => (m === "fpr" ? v > 0.15 : v < 0.5);
  const p = new Map(tableIV.mcnemar.filter((r) => r.B.startsWith("C1")).map((r) => [r.variant, r.p_value_exact]));
  return (
    <>
      <div className="row" style={{ marginBottom: 12 }}>
        <div className="seg">{METRICS.map((x) => <button key={x.id} className={m === x.id ? "on" : ""} onClick={() => setM(x.id)}>{x.label}</button>)}</div>
      </div>
      <div className="table-wrap">
        <table className="t">
          <thead><tr><th>Email variant</th>{["Text only", "+ OCR", "+ QR (pyzbar)", "QShield"].map((c) => <th key={c} className="r">{c}</th>)}<th className="r" title="McNemar, QShield vs text only">p</th></tr></thead>
          <tbody>
            {tableIV.variants.map((v) => (
              <tr key={v}>
                <td>{VNAME[v.split(" ")[0]] ?? v} <span className="faint small">{v.split(" ")[0]}</span></td>
                {tableIV.configs.map((c) => {
                  const r = tableIV.get(v, c);
                  return <td key={c} className={`n r ${r && bad(r[m]) ? "red" : ""}`}>{r ? num(r[m], 3) : "—"}</td>;
                })}
                <td className="n r faint">{p.has(v) && p.get(v)! < 1 ? pval(p.get(v)!) : "–"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

export default function Research() {
  const c1v0 = tableIV.get("V0 original", "C1 text");
  const c1v1 = tableIV.get("V1 lure-as-image", "C1 text");
  const inv = tableIII.rows.find((r) => r.variant.startsWith("Inverted"));
  const apexF1 = tableII.rows.find((r) => r.metric === "(B) F1")!.values;
  const acc = tableI.rows.find((r) => r.metric === "Accuracy")!.values;
  const qs = tableIV.variants.filter((v) => !v.startsWith("V0")).map((v) => tableIV.get(v, "C4 QShield")?.recall ?? 0);
  const pBert = tableI.mcnemar.find((r) => r.B === "TF-IDF + LogReg")?.p_value_exact;

  return (
    <>
      <div className="page-title"><h1>Research</h1></div>

      <div className="numbers">
        <div className="number"><div className="k">Text accuracy, clean email</div><div className="val">{(Math.max(...acc) * 100).toFixed(1)}%</div></div>
        <div className="number"><div className="k">URL F1, unseen domains</div><div className="val">{Math.max(...apexF1).toFixed(2)}</div></div>
        <div className="number"><div className="k">pyzbar on inverted QR</div><div className="val red">{inv?.values[0].toFixed(0)}%</div></div>
        <div className="number"><div className="k">Text-only recall under evasion</div><div className="val"><span className="faint">{c1v0?.recall.toFixed(2)}→</span><span className="red">{c1v1?.recall.toFixed(2)}</span></div><div className="s">QShield {Math.min(...qs).toFixed(2)}–{Math.max(...qs).toFixed(2)}</div></div>
      </div>

      <section className="exp" id="e1">
        <h2>E1 · Text classification</h2>
        <p className="sub">2,627 test emails. DistilBERT vs TF-IDF + LR: McNemar p = {pBert?.toFixed(3)}, not significant.</p>
        <MetricTable models={tableI.models} rows={tableI.rows} lower={(m) => ["FPR", "FP", "FN"].includes(m)} />
        <Figs items={[figures.e1[0], figures.e1[2]]} />
      </section>

      <section className="exp" id="e2">
        <h2>E2 · URL classification</h2>
        <p className="sub">A formatting rule alone scores {(tableII.shortcutAccuracy * 100).toFixed(2)}%. Hostnames only, split by domain. (A) all {tableII.nFull.toLocaleString()}, (B) apex-only {tableII.nApex.toLocaleString()}.</p>
        <MetricTable models={tableII.models} rows={tableII.rows} lower={(m) => m.includes("FPR")} />
        <Figs items={figures.e2} />
      </section>

      <section className="exp" id="e3">
        <h2>E3 · QR decoders</h2>
        <p className="sub">Decode success on 1,000 codes per variant.</p>
        <TableIII />
        <Figs items={figures.e3} />
      </section>

      <section className="exp" id="e4">
        <h2>E4 · Evasion benchmark</h2>
        <p className="sub">1,000 emails per variant. Lure moved from text into images and QR codes.</p>
        <TableIV />
        <Figs items={figures.e4} />
      </section>
    </>
  );
}
