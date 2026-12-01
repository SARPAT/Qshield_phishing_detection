"""E3: QR decoder robustness under visual evasion (paper Table III, Fig. 6).

Ported from E3 Cells 1 (v2), 2 and 2-fix. For 500 phishing + 500 legitimate
URLs (seed 7) it renders five variants (plain, inverted colour, logo, styled,
ASCII half-block screenshot), runs the three stock decoders on each image and
the QShield half-block text path on the ASCII text, and reports exact-match
decode success.

Real rerun (needs S1's data/urls_clean.parquet, built by scripts/prepare_data.py):
    python experiments/e3_qr/run.py
Smoke run on synthetic *.example URLs (no dataset needed; NOT paper numbers):
    python experiments/e3_qr/run.py --synthetic --out experiments/e3_qr/outputs/synthetic
Results go to outputs/rerun/ by default; the paper run in outputs/ is never overwritten.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from qshield.eval import paper_values as PV
from qshield.eval.stock_decoders import STOCK, d_zxing, versions
from qshield.synth import qr_variants as qv

ORDER = qv.E3_VARIANTS


def load_sample(args) -> pd.DataFrame:
    if args.synthetic:
        from qshield.synth.fake_data import synthetic_urls

        urls = synthetic_urls(args.n_per_class)
    else:
        p = Path(args.urls)
        if not p.exists():
            sys.exit(f"{p} not found. Run S1's scripts/prepare_data.py first, or pass --synthetic.")
        urls = pd.read_parquet(p)
    s = pd.concat([urls[urls.label == 1].sample(args.n_per_class, random_state=7),
                   urls[urls.label == 0].sample(args.n_per_class, random_state=7)]).reset_index(drop=True)
    s["id"] = range(len(s))
    return s[["id", "url", "label"]]


def _one(job: tuple[int, str, int, str | None]) -> list[dict]:
    import cv2

    i, url, label, img_dir = job
    rows = []
    for variant in ORDER:
        pil = qv.e3_variant_image(url, variant)
        if img_dir:
            pil.save(f"{img_dir}/{i}_{variant}.png")
        gray = cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2GRAY)
        row = {"id": i, "label": label, "variant": variant}
        t0 = time.perf_counter()
        for name, fn in STOCK.items():
            row[name] = fn(gray) == url
        row["stock_ms"] = (time.perf_counter() - t0) * 1000
        row["any_stock"] = any(row[n] for n in STOCK)
        # QShield: zxing-cpp on images; for ASCII, the text path reads the characters themselves
        row["qshield"] = row["zxing-cpp"]
        if variant == "ascii":
            row["qshield_text_path"] = d_zxing(qv.ascii_to_img(qv.qr_ascii(url))) == url
            row["qshield"] = row["qshield_text_path"]
        rows.append(row)
    return rows


def summarise(r: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    cols = ["pyzbar", "opencv", "zxing-cpp", "any_stock", "qshield"]
    tab = (r.groupby("variant")[cols].mean() * 100).reindex(ORDER).round(1)
    tab.loc["ALL"] = (r[cols].mean() * 100).round(1)
    comp = []
    for v, row in tab.iterrows():
        for d in ["pyzbar", "opencv", "zxing-cpp"]:
            paper = PV.TABLE_III[v][d]
            comp.append({"variant": v, "decoder": d, "rerun": row[d], "paper": paper,
                         "delta": round(row[d] - paper, 1)})
    return tab, pd.DataFrame(comp)


def figure(tab: pd.DataFrame, out: Path, title_n: int) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, a = plt.subplots(figsize=(8, 3.6))
    x = np.arange(len(ORDER))
    w = .27
    for k, n in enumerate(["pyzbar", "opencv", "zxing-cpp"]):
        b = a.bar(x + (k - 1) * w, tab.loc[ORDER, n], w, label=n)
        a.bar_label(b, fmt="%.0f", fontsize=7)
    a.set(xticks=x, xticklabels=ORDER, ylim=(0, 108), ylabel="Decode success (%)",
          title=f"E3: stock QR decoder robustness under visual evasion (n = {title_n:,} per variant)")
    a.legend(fontsize=8, loc="lower left")
    a.grid(axis="y", alpha=.3)
    (out / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(out / "figures" / "e3_decode_success.png", dpi=300, bbox_inches="tight")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="E3 decoder robustness")
    ap.add_argument("--urls", default=str(ROOT / "data" / "urls_clean.parquet"))
    ap.add_argument("--synthetic", action="store_true", help="use fake *.example URLs (smoke run)")
    ap.add_argument("--n-per-class", type=int, default=500)
    ap.add_argument("--out", default=str(ROOT / "experiments" / "e3_qr" / "outputs" / "rerun"),
                    help="default keeps the paper outputs in outputs/ untouched")
    ap.add_argument("--save-images", default=None, help="directory to keep the rendered PNGs")
    ap.add_argument("--workers", type=int, default=os.cpu_count() or 1)
    a = ap.parse_args(argv)

    t = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    s = load_sample(a)
    if a.save_images:
        Path(a.save_images).mkdir(parents=True, exist_ok=True)
    jobs = [(int(r.id), r.url, int(r.label), a.save_images) for r in s.itertuples()]
    rows: list[dict] = []
    with ProcessPoolExecutor(a.workers) as ex:
        for k, res in enumerate(ex.map(_one, jobs, chunksize=16)):
            rows += res
            if (k + 1) % 100 == 0:
                print(f"  {k + 1}/{len(jobs)} URLs ({time.time() - t:.0f}s)", flush=True)
    r = pd.DataFrame(rows)
    r.to_csv(out / "e3_per_image.csv", index=False)
    tab, comp = summarise(r)
    lat = r.groupby("variant")[["stock_ms"]].median().reindex(ORDER).round(1)

    json.dump({"decode_success_pct": tab.to_dict(orient="index"),
               "median_stock_latency_ms_all_three": lat.to_dict(orient="index"),
               "paper_comparison": comp.to_dict(orient="records"),
               "versions": versions(), "n_urls": len(s), "synthetic": bool(a.synthetic),
               "note_ascii": "stock columns for ascii are measured on a rendered screenshot (generous to the "
                             "baseline); in a real email the code is text, which only the QShield text path reads"},
              open(out / "e3_results.json", "w"), indent=2)
    json.dump({"n_urls": len(s), "variants": ORDER, "seed": 7,
               "ecc": {"plain": "M", "inverted_color": "M", "logo": "H", "styled": "H", "ascii": "M"},
               "styled": "circle modules, solid colour (30,80,190) on white",
               "inverted_color": "light (235,225,140) modules on dark (25,35,85)",
               "logo_width_ratio": qv.LOGO_RATIO, "ascii_render": "DejaVu Sans Mono 14px, line-height 1.2",
               "synthetic": bool(a.synthetic)}, open(out / "generation_config.json", "w"), indent=2)
    figure(tab, out, len(s))
    print("\n=== decode success % (exact URL match) ===\n", tab.to_string())
    print("\n=== rerun vs paper Table III (largest gaps) ===\n",
          comp.reindex(comp.delta.abs().sort_values(ascending=False).index).head(6).to_string(index=False))
    print(f"\nwrote {out}  ({time.time() - t:.0f}s)")


if __name__ == "__main__":
    main()
