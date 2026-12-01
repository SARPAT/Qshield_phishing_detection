"""E4 scoring helpers: per-row segment scores -> Table IV, McNemar, heatmap,
paper comparison, and learned-fusion evaluation. Pure pandas/numpy so it can be
re-run offline on a saved ``e4_scores.csv`` without OCR or models."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import paper_values as PV
from .learned_fusion import LearnedFusion, max_fusion_scores
from .metrics import binary_metrics, mcnemar

V, C = PV.VARIANTS, PV.CONFIGS


def results_table(scores: pd.DataFrame, score_col: str = "score") -> pd.DataFrame:
    rows = []
    for (v, c), g in scores.groupby(["variant", "config"]):
        m = binary_metrics(g.label.values, g[score_col].values)
        rows.append({"variant": PV.VARIANT_NAMES[v], "config": PV.CONFIG_NAMES[c], **m,
                     "url_decoded_rate": float(g.url_applicable.mean())})
    order = {PV.VARIANT_NAMES[v]: i for i, v in enumerate(V)}
    corder = {PV.CONFIG_NAMES[c]: i for i, c in enumerate(C)}
    r = pd.DataFrame(rows)
    return r.sort_values(by=["variant", "config"], key=lambda s: s.map({**order, **corder})).reset_index(drop=True)


def mcnemar_table(scores: pd.DataFrame, pairs=(("C4", "C1"), ("C4", "C3")), score_col: str = "score") -> pd.DataFrame:
    out = []
    for a, b in pairs:
        for v in V:
            ga = scores[(scores.variant == v) & (scores.config == a)].sort_values("id")
            gb = scores[(scores.variant == v) & (scores.config == b)].sort_values("id")
            if ga.empty or gb.empty:
                continue
            res = mcnemar(ga.label.values, ga[score_col].values >= .5, gb[score_col].values >= .5)
            out.append({"variant": PV.VARIANT_NAMES[v], "A": PV.CONFIG_NAMES[a], "B": PV.CONFIG_NAMES[b], **res})
    return pd.DataFrame(out)


def paper_comparison(r: pd.DataFrame) -> pd.DataFrame:
    inv_v = {n: k for k, n in PV.VARIANT_NAMES.items()}
    inv_c = {n: k for k, n in PV.CONFIG_NAMES.items()}
    rows = []
    for x in r.itertuples():
        pr, pf, p1 = PV.TABLE_IV[inv_v[x.variant]][inv_c[x.config]]
        rows.append({"variant": x.variant, "config": x.config,
                     "recall": round(x.recall, 3), "recall_paper": pr,
                     "fpr": round(x.fpr, 3), "fpr_paper": pf,
                     "f1": round(x.f1, 3), "f1_paper": p1,
                     "max_abs_delta": round(max(abs(x.recall - pr), abs(x.fpr - pf), abs(x.f1 - p1)), 3)})
    return pd.DataFrame(rows)


def pivot(r: pd.DataFrame, metric: str) -> pd.DataFrame:
    return r.pivot(index="variant", columns="config", values=metric).reindex(
        [PV.VARIANT_NAMES[v] for v in V])[[PV.CONFIG_NAMES[c] for c in C]]


def heatmap(r: pd.DataFrame, path, n: int) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    vn = [PV.VARIANT_NAMES[v] for v in V]
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.2), sharey=True, gridspec_kw={"wspace": 0.08})
    for k, (a, (m, cmap, lab)) in enumerate(zip(ax, [("recall", "Greens", "(a) Recall"),
                                                     ("fpr", "Reds", "(b) False positive rate"),
                                                     ("f1", "Blues", "(c) F1-score")])):
        P = pivot(r, m)
        a.imshow(P.values, cmap=cmap, vmin=0, vmax=1, aspect="auto")
        for i in range(P.shape[0]):
            for j in range(P.shape[1]):
                a.text(j, i, f"{P.values[i, j]:.2f}", ha="center", va="center", fontsize=9,
                       color="white" if P.values[i, j] > .6 else "black")
        a.set_title(lab)
        a.set_xticks(range(len(C)))
        a.set_xticklabels(["C1 Text", "C2 +OCR", "C3 +OCR+QR\n(pyzbar)", "C4 QShield"], fontsize=8)
        a.set_yticks(range(len(vn)))
        if k == 0:
            a.set_yticklabels(vn, fontsize=9)
    fig.suptitle(f"E4: detection under visual evasion (n = {n:,} emails)", y=1.02)
    fig.savefig(path, dpi=300, bbox_inches="tight")
    plt.close(fig)


def learned_fusion_report(test_scores: pd.DataFrame, fusion: LearnedFusion,
                          configs=("C3", "C4")) -> pd.DataFrame:
    """Recall/FPR/F1 of max fusion vs learned fusion on the E4 test rows."""
    rows = []
    for c in configs:
        for v in V:
            g = test_scores[(test_scores.variant == v) & (test_scores.config == c)]
            if g.empty:
                continue
            s_max = max_fusion_scores(g.p_text, g.p_url, g.url_applicable)
            s_lrn = fusion.predict_proba(g.p_text, g.p_url, g.url_applicable)
            for name, s in [("max", s_max), ("learned", s_lrn)]:
                m = binary_metrics(g.label.values, s)
                rows.append({"variant": PV.VARIANT_NAMES[v], "config": PV.CONFIG_NAMES[c], "fusion": name,
                             "recall": m["recall"], "fpr": m["fpr"], "f1": m["f1"], "roc_auc": m["roc_auc"]})
            mc = mcnemar(g.label.values, s_lrn >= .5, s_max >= .5)
            rows[-1].update({"mcnemar_vs_max_p": mc["p_value_exact"]})
    return pd.DataFrame(rows)


def check_max_fusion_consistency(scores: pd.DataFrame) -> float:
    """Max |score - Eq.3(p_text, p_url)|; 0 when the run used max fusion."""
    s = max_fusion_scores(scores.p_text, scores.p_url, scores.url_applicable)
    return float(np.max(np.abs(s - scores.score.values))) if len(scores) else 0.0
