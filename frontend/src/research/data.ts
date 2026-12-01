/**
 * Paper results, read at build time from the committed experiment outputs
 * (the outputs folder of each experiment). Nothing here is typed in by hand.
 */
import e1Csv from "@experiments/e1_text/outputs/e1_results_table.csv?raw";
import e1McNemar from "@experiments/e1_text/outputs/mcnemar_tests.json";
import e2Metrics from "@experiments/e2_url/outputs/metrics_url.json";
import e2Stats from "@experiments/e2_url/outputs/dataset_stats.json";
import e3 from "@experiments/e3_qr/outputs/e3_results.json";
import e4Csv from "@experiments/e4_evasion/outputs/e4_results.csv?raw";
import e4McNemar from "@experiments/e4_evasion/outputs/e4_mcnemar.json";

import figE1Confusion from "@experiments/e1_text/outputs/figures/e1_confusion_matrices.png";
import figE1Curves from "@experiments/e1_text/outputs/figures/e1_distilbert_curves.png";
import figE1Metrics from "@experiments/e1_text/outputs/figures/e1_metric_comparison.png";
import figE1Roc from "@experiments/e1_text/outputs/figures/e1_roc_curves.png";
import figE2 from "@experiments/e2_url/outputs/figures/e2_full_vs_apex.png";
import figE3Decode from "@experiments/e3_qr/outputs/figures/e3_decode_success.png";
import figE3Variants from "@experiments/e3_qr/outputs/figures/e3_variants.png";
import figE4 from "@experiments/e4_evasion/outputs/figures/e4_heatmaps.png";

export function parseCsv(text: string): Record<string, string>[] {
  const lines = text.trim().split(/\r?\n/);
  const head = lines[0].split(",");
  return lines.slice(1).map((l) => Object.fromEntries(l.split(",").map((v, i) => [head[i] || "name", v])));
}

// ---- Table I -------------------------------------------------------------
export const tableI = {
  models: parseCsv(e1Csv).map((r) => r.name),
  rows: ["Accuracy", "Precision", "Recall", "F1", "FPR", "ROC-AUC", "FP", "FN"].map((m) => ({
    metric: m,
    values: parseCsv(e1Csv).map((r) => Number(r[m])),
    integer: m === "FP" || m === "FN",
  })),
  mcnemar: e1McNemar as { A: string; B: string; p_value_exact: number }[],
};

// ---- Table II ------------------------------------------------------------
type UrlSplit = { f1: number; recall: number; roc_auc: number; fpr: number; n: number };
const e2 = e2Metrics as unknown as Record<string, { A_full_test: UrlSplit; B_apex_only_test: UrlSplit }>;
const e2Short: Record<string, string> = {
  "Handcrafted + LogReg": "HC + LR",
  "Handcrafted + RandomForest": "HC + RF",
  "Handcrafted + XGBoost": "HC + XGB",
  "Char n-gram TF-IDF + LogReg": "Char n-gram + LR",
};
const e2Models = Object.keys(e2);
export const tableII = {
  models: e2Models.map((m) => e2Short[m] ?? m),
  rows: [
    ["(A) F1", "A_full_test", "f1"],
    ["(A) ROC-AUC", "A_full_test", "roc_auc"],
    ["(A) FPR", "A_full_test", "fpr"],
    ["(B) F1", "B_apex_only_test", "f1"],
    ["(B) Recall", "B_apex_only_test", "recall"],
    ["(B) ROC-AUC", "B_apex_only_test", "roc_auc"],
    ["(B) FPR", "B_apex_only_test", "fpr"],
  ].map(([label, split, key]) => ({
    metric: label,
    values: e2Models.map((m) => (e2[m] as unknown as Record<string, Record<string, number>>)[split][key]),
  })),
  nFull: e2[e2Models[0]].A_full_test.n,
  nApex: e2[e2Models[0]].B_apex_only_test.n,
  shortcutAccuracy: (e2Stats as { template_shortcut: { template_rule_accuracy: number } }).template_shortcut.template_rule_accuracy,
  hosts: (e2Stats as { canonical_hosts: number }).canonical_hosts,
};

// ---- Table III -----------------------------------------------------------
const e3Pct = (e3 as { decode_success_pct: Record<string, Record<string, number>> }).decode_success_pct;
const e3Names: Record<string, string> = {
  plain: "Plain", inverted_color: "Inverted colour", logo: "Logo-embedded", styled: "Styled",
  ascii: "ASCII (rendered screenshot)", ALL: "All",
};
export const tableIII = {
  decoders: ["pyzbar", "opencv", "zxing-cpp"],
  decoderLabels: ["pyzbar", "OpenCV", "zxing-cpp"],
  rows: Object.keys(e3Names).filter((k) => e3Pct[k]).map((k) => ({
    variant: e3Names[k],
    values: ["pyzbar", "opencv", "zxing-cpp"].map((d) => e3Pct[k][d]),
    total: k === "ALL",
  })),
  versions: (e3 as { versions: Record<string, string> }).versions,
};

// ---- Table IV ------------------------------------------------------------
const e4 = parseCsv(e4Csv);
export const tableIV = {
  configs: ["C1 text", "C2 +OCR", "C3 +OCR+QR (pyzbar)", "C4 QShield"],
  configLabels: ["C1 Text", "C2 +OCR", "C3 +QR (pyzbar)", "C4 QShield"],
  variants: [...new Set(e4.map((r) => r.variant))],
  get(variant: string, config: string) {
    const r = e4.find((x) => x.variant === variant && x.config === config);
    return r ? { recall: +r.recall, fpr: +r.fpr, f1: +r.f1, auc: +r.roc_auc } : null;
  },
  mcnemar: e4McNemar as { variant: string; A: string; B: string; A_right_B_wrong: number; A_wrong_B_right: number; p_value_exact: number }[],
};

export const figures = {
  e1: [
    { src: figE1Metrics, caption: "E1 metric comparison: all three text models sit above 98% accuracy." },
    { src: figE1Roc, caption: "E1 ROC curves on the 2,627-email test set." },
    { src: figE1Confusion, caption: "Fig. 3 · Confusion matrices of the three text classifiers on the held-out test set." },
    { src: figE1Curves, caption: "Fig. 4 · DistilBERT accuracy and loss (2,000-email training subset vs validation)." },
  ],
  e2: [{ src: figE2, caption: "Fig. 5 · F1 and ROC-AUC of the four URL classifiers, full test set (A) vs apex-only subset (B)." }],
  e3: [
    { src: figE3Variants, caption: "Fig. 2 · The five QR variants used in the decoder benchmark." },
    { src: figE3Decode, caption: "Fig. 6 · Decode success per decoder and variant." },
  ],
  e4: [{ src: figE4, caption: "Fig. 7 · Recall, FPR and F1 for six email variants (rows) and four detector configurations." }],
};
