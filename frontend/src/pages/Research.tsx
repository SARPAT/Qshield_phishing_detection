import { useState } from "react";
import { SectionHead } from "../components/ui";
import { num, pval } from "../lib/format";
import { figures, tableI, tableII, tableIII, tableIV } from "../research/data";

function Plates({ items }: { items: { src: string; caption: string }[] }) {
  return (
    <div className="plates">
      {items.map((f) => {
        const [fig, ...rest] = f.caption.split(" · ");
        return (
          <figure className="plate" key={f.caption}>
            <a href={f.src} target="_blank" rel="noreferrer"><img src={f.src} alt={f.caption} loading="lazy" /></a>
            <figcaption>{rest.length ? <><b>{fig}.</b> {rest.join(" · ")}</> : f.caption}</figcaption>
          </figure>
        );
      })}
    </div>
  );
}

const best = (vals: number[], lowerBetter = false) => (lowerBetter ? Math.min(...vals) : Math.max(...vals));

function TableI() {
  const lower = new Set(["FPR", "FP", "FN"]);
  return (
    <div className="table-wrap">
      <table className="bt">
        <caption><b>TABLE I</b>Text classifiers on the email test set (n = 2,627). Best value underlined.</caption>
        <thead><tr><th>Metric</th>{tableI.models.map((m) => <th key={m} className="r">{m}</th>)}</tr></thead>
        <tbody>
          {tableI.rows.map((r) => {
            const b = best(r.values, lower.has(r.metric));
            return (
              <tr key={r.metric}>
                <td>{r.metric}</td>
                {r.values.map((v, i) => <td key={i} className={`n r ${v === b ? "best" : ""}`}>{r.integer ? v : num(v, 4)}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

function McNemarE1() {
  return (
    <div className="table-wrap">
      <table className="bt">
        <caption><b>McNEMAR</b>Exact test between text models. p &gt; 0.05: no significant difference.</caption>
        <thead><tr><th>Model A</th><th>Model B</th><th className="r">p</th></tr></thead>
        <tbody>{tableI.mcnemar.map((r) => <tr key={r.A + r.B}><td>{r.A}</td><td>{r.B}</td><td className="n r">{num(r.p_value_exact, 3)}</td></tr>)}</tbody>
      </table>
    </div>
  );
}

function TableII() {
  return (
    <div className="table-wrap">
      <table className="bt">
        <caption><b>TABLE II</b>Hostname-only URL classifiers on unseen registered domains. (A) full test set, {tableII.nFull.toLocaleString()} hosts; (B) apex-only subset, {tableII.nApex.toLocaleString()} hosts.</caption>
        <thead><tr><th>Metric</th>{tableII.models.map((m) => <th key={m} className="r">{m}</th>)}</tr></thead>
        <tbody>
          {tableII.rows.map((r) => {
            const b = best(r.values, r.metric.includes("FPR"));
            return (
              <tr key={r.metric}>
                <td>{r.metric}</td>
                {r.values.map((v, i) => <td key={i} className={`n r ${v === b ? "best" : ""}`}>{num(v, 4)}</td>)}
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

/** Ink-density shading: darker = higher. Works in both themes because it mixes the ink colour. */
const shade = (t: number) => ({ background: `color-mix(in srgb, var(--ink) ${Math.round(t * 16)}%, transparent)` });

function TableIII() {
  return (
    <div className="table-wrap">
      <table className="bt heat">
        <caption><b>TABLE III</b>Decode success (%) on 1,000 codes per variant · pyzbar {tableIII.versions.pyzbar}, OpenCV {tableIII.versions.opencv}, zxing-cpp {tableIII.versions["zxing-cpp"]}</caption>
        <thead><tr><th>Variant</th>{tableIII.decoderLabels.map((d) => <th key={d} className="r">{d}</th>)}</tr></thead>
        <tbody>
          {tableIII.rows.map((r) => (
            <tr key={r.variant} className={r.total ? "total" : ""}>
              <td style={{ fontFamily: "var(--sans)" }}>{r.variant}</td>
              {r.values.map((v, i) => (
                <td key={i} className="n r" style={{ ...shade(v / 100), color: v < 50 ? "var(--red)" : undefined, fontWeight: v < 50 ? 600 : undefined }}>{v.toFixed(1)}</td>
              ))}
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
  const bad = (v: number) => (meta.good === "high" ? v < 0.5 : v > 0.15);
  return (
    <div className="stack" style={{ gap: 14 }}>
      <div className="row">
        <span className="small muted"><b className="mono" style={{ fontSize: 11.5, letterSpacing: ".1em", marginRight: 8 }}>TABLE IV</b>Controlled evasion benchmark, 1,000 emails per variant.</span>
        <span className="spacer" />
        <div className="seg">{METRICS.map((x) => <button key={x.id} className={m === x.id ? "on" : ""} onClick={() => setM(x.id)}>{x.label}</button>)}</div>
      </div>
      <div className="table-wrap">
        <table className="bt heat">
          <thead><tr><th>Variant</th>{tableIV.configLabels.map((c) => <th key={c} className="r">{c}</th>)}</tr></thead>
          <tbody>
            {tableIV.variants.map((v) => (
              <tr key={v}>
                <td style={{ fontFamily: "var(--sans)" }}><span className="mono" style={{ fontWeight: 600, marginRight: 8 }}>{v.split(" ")[0]}</span>{v.split(" ").slice(1).join(" ")}</td>
                {tableIV.configs.map((c) => {
                  const r = tableIV.get(v, c);
                  if (!r) return <td key={c} className="n r">—</td>;
                  const val = r[m];
                  return <td key={c} className="n r" style={{ ...shade(meta.good === "high" ? val : 1 - Math.min(1, val * 4)), color: bad(val) ? "var(--red)" : undefined, fontWeight: bad(val) ? 600 : undefined }}>{num(val, 3)}</td>;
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
      <table className="bt">
        <caption><b>McNEMAR</b>Exact test (Eq. 6), QShield C4 against each baseline.</caption>
        <thead><tr><th>Variant</th><th>Baseline</th><th className="r">C4 right, base wrong</th><th className="r">C4 wrong, base right</th><th className="r">p</th></tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              <td>{r.variant}</td><td className="faint">{r.B}</td>
              <td className="n r">{r.A_right_B_wrong}</td><td className="n r">{r.A_wrong_B_right}</td>
              <td className={`n r ${r.p_value_exact < 0.05 ? "best" : "faint"}`}>{r.A_right_B_wrong + r.A_wrong_B_right === 0 ? "identical" : pval(r.p_value_exact)}</td>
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
    <>
      <div className="stack" style={{ gap: 16, marginBottom: 36 }}>
        <span className="eyebrow">Paper · four experiments</span>
        <h1 style={{ maxWidth: 900 }}>Clean-text detection is solved. <span className="v-phishing">Visual evasion is not.</span></h1>
        <p className="lede">
          Results from <i>QShield: AI-Powered Multi-Modal Phishing Detection with OCR and QR-Code Analysis</i>. Every number
          on this page is read from the committed experiment outputs at build time.
        </p>
        <nav className="toc">{["E1 Text", "E2 URL", "E3 QR decoders", "E4 Evasion"].map((e) => <a key={e} href={`#${e.split(" ")[0].toLowerCase()}`}>{e} ↓</a>)}</nav>
      </div>

      <div className="figures">
        <div className="figure"><span className="eyebrow">E1 · clean text</span><span className="big">{(Math.max(...acc) * 100).toFixed(1)}%</span><span className="what">best accuracy; all three models within {((Math.max(...acc) - Math.min(...acc)) * 100).toFixed(1)} points</span></div>
        <div className="figure"><span className="eyebrow">E2 · URL, apex-only</span><span className="big">{Math.max(...apexF1).toFixed(2)}</span><span className="what">F1 once the {(tableII.shortcutAccuracy * 100).toFixed(2)}% formatting shortcut is removed</span></div>
        <div className="figure"><span className="eyebrow">E3 · inverted QR</span><span className="big v-phishing">{inv?.values[0].toFixed(0)}%</span><span className="what">decoded by pyzbar; zxing-cpp decodes {inv?.values[2].toFixed(0)}%</span></div>
        <div className="figure"><span className="eyebrow">E4 · text-only recall</span><span className="big"><span className="faint">{c1v0?.recall.toFixed(2)}→</span><span className="v-phishing">{c1v1?.recall.toFixed(2)}</span></span><span className="what">under evasion; QShield restores {Math.min(...qsRecalls).toFixed(2)}–{Math.max(...qsRecalls).toFixed(2)}</span></div>
      </div>

      <section className="section">
        <SectionHead id="e1" idx="E1" title="Text classification on clean email" aside="17,513 deduplicated emails" />
        <p className="takeaway">TF-IDF with Logistic Regression is statistically indistinguishable from fine-tuned DistilBERT. On clean text there is little headroom left, so the open problem is elsewhere.</p>
        <div className="cols cols-main"><TableI /><McNemarE1 /></div>
        <Plates items={figures.e1} />
      </section>

      <section className="section">
        <SectionHead id="e2" idx="E2" title="URL classification without the shortcut" aside={`${tableII.hosts.toLocaleString()} canonical hosts`} />
        <p className="takeaway">PhiUSIIL can be “solved” at {(tableII.shortcutAccuracy * 100).toFixed(2)}% by a formatting rule alone. On canonical hostnames split by registered domain the best F1 is {Math.max(...tableII.rows[0].values).toFixed(2)}, falling to {Math.max(...apexF1).toFixed(2)} on apex-only hosts.</p>
        <TableII />
        <Plates items={figures.e2} />
      </section>

      <section className="section">
        <SectionHead id="e3" idx="E3" title="QR decoder robustness" aside="5,000 synthetic codes" />
        <p className="takeaway">Decoder choice alone moves recovery between 0% and 100%. The common Python decoder is blind to inverted-colour codes; zxing-cpp reads every variant.</p>
        <TableIII />
        <Plates items={figures.e3} />
      </section>

      <section className="section">
        <SectionHead id="e4" idx="E4" title="Controlled evasion benchmark" aside="main result" />
        <p className="takeaway">Move the lure out of the text layer and a text-only detector falls to chance (recall {c1v1?.recall.toFixed(3)}, ROC-AUC {c1v1?.auc.toFixed(3)}). QShield recovers every variant, at the cost of a higher false-positive rate under max-fusion.</p>
        <TableIV />
        <div style={{ marginTop: 32 }}><McNemarE4 /></div>
        <Plates items={figures.e4} />
      </section>
    </>
  );
}
