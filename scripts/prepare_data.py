#!/usr/bin/env python
"""Rebuild the cleaned email and host datasets with the paper's exact splits.

Port of E1 Cell 2, E2 Cells 1-2 and E4 Cell 1. Writes into data/ (gitignored):

  emails_clean.parquet     text, label, split          17,513 rows (12,259 / 2,627 / 2,627)
  urls_clean.parquet       url, label                  235,370 rows
  hosts_clean.parquet      host, reg_domain, subdomain, label, apex, split
                                                       219,036 rows (155,670 / 29,660 / 33,706)
  urls_with_split.parquet  every URL with its host's split (E4 samples from it)
  prepare_stats.json       all counts, compared with the committed experiment outputs

Every count is asserted against the paper; the test host set is also compared with
the committed experiments/e2_url/outputs/url_test_scores.parquet.

Sources: by default Hugging Face (zefang-liu/phishing-email-dataset) and UCI (id 967).
Offline: --emails path/to/export.csv|parquet, --urls PhiUSIIL_Phishing_URL_Dataset.csv
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pandas as pd

from qshield.config import DATA_DIR
from qshield.data import emails as E
from qshield.data import urls as U

E1_OUT = ROOT / "experiments/e1_text/outputs"
E2_OUT = ROOT / "experiments/e2_url/outputs"


class Mismatch(AssertionError):
    pass


def check(cond: bool, msg: str, strict: bool, problems: list):
    if not cond:
        problems.append(msg)
        print(f"  ✗ {msg}", flush=True)
        if strict:
            raise Mismatch(msg)
    else:
        print(f"  ✓ {msg}", flush=True)


def prepare_emails(args, out: Path, problems: list) -> dict:
    t = time.time()
    print(f"[emails] loading {args.emails or E.EMAIL_HF_DATASET} ...", flush=True)
    df, stats = E.clean_emails(E.load_raw_emails(args.emails))
    ref = json.loads((E1_OUT / "dataset_stats.json").read_text())
    for k in ("raw_rows", "after_removing_empty", "duplicates_removed", "final_rows", "phishing", "legitimate"):
        check(stats[k] == ref[k], f"emails {k} = {stats[k]:,} (paper {ref[k]:,})", args.strict, problems)
    df = E.apply_email_split(df, E1_OUT / "split_indices.json")
    counts = df.split.value_counts().to_dict()
    for s, n in E.EXPECTED_EMAIL_SPLITS.items():
        check(counts.get(s) == n, f"emails {s} = {counts.get(s, 0):,} (paper {n:,})", args.strict, problems)
    share = df.groupby("split").label.mean().round(3).to_dict()
    check(all(v == 0.373 for v in share.values()), f"emails phishing share by split {share} (paper 0.373)",
          args.strict, problems)
    df.to_parquet(out / "emails_clean.parquet")
    stats.update({"split_counts": counts, "phishing_share_by_split": share, "seconds": round(time.time() - t, 1)})
    return stats


def prepare_urls(args, out: Path, problems: list) -> dict:
    t = time.time()
    print(f"[urls] loading {args.urls or 'UCI id 967'} ...", flush=True)
    u, stats = U.clean_urls(U.load_raw_urls(args.urls))
    ref = json.loads((E2_OUT / "dataset_stats.json").read_text())
    for k in ("raw_rows", "label_conflicts_removed", "final_rows", "phishing", "legitimate"):
        check(stats[k] == ref[k], f"urls {k} = {stats[k]:,} (paper {ref[k]:,})", args.strict, problems)
    stats["template_shortcut"] = U.template_shortcut(u)
    print(f"  template rule accuracy {stats['template_shortcut']['template_rule_accuracy']:.4f} "
          f"(paper {ref['template_shortcut']['template_rule_accuracy']:.4f})", flush=True)
    u.to_parquet(out / "urls_clean.parquet")

    print("[urls] canonicalising to hosts + group split ...", flush=True)
    h, urls_split, hstats = U.build_hosts(u)
    stats.update(hstats)
    check(len(h) == U.EXPECTED_HOSTS, f"hosts = {len(h):,} (paper {U.EXPECTED_HOSTS:,})", args.strict, problems)
    check(hstats["host_label_conflicts_dropped"] == ref["host_label_conflicts_dropped"],
          f"host label conflicts = {hstats['host_label_conflicts_dropped']} (paper {ref['host_label_conflicts_dropped']})",
          args.strict, problems)
    counts = U.split_counts(h)
    for s, n in U.EXPECTED_HOST_SPLITS.items():
        check(counts[s] == n, f"hosts {s} = {counts[s]:,} (paper {n:,})", args.strict, problems)
    check(hstats["test_apex_only"] == ref["test_apex_only"],
          f"test apex-only {hstats['test_apex_only']} (paper {ref['test_apex_only']})", args.strict, problems)
    ref_scores = E2_OUT / "url_test_scores.parquet"
    if ref_scores.exists():
        ref_test = set(pd.read_parquet(ref_scores, columns=["host"]).host)
        ours = set(h.host[h.split == "test"])
        check(ours == ref_test, f"test host set identical to E2 ({len(ours ^ ref_test)} differ)",
              args.strict, problems)
    h.to_parquet(out / "hosts_clean.parquet")
    urls_split.to_parquet(out / "urls_with_split.parquet")
    stats["seconds"] = round(time.time() - t, 1)
    return stats


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--emails", help="local CSV/parquet export of the HF email dataset (default: download)")
    ap.add_argument("--urls", help="local PhiUSIIL CSV (default: download via ucimlrepo)")
    ap.add_argument("--data-dir", default=str(DATA_DIR))
    ap.add_argument("--skip-emails", action="store_true")
    ap.add_argument("--skip-urls", action="store_true")
    ap.add_argument("--no-strict", dest="strict", action="store_false",
                    help="report mismatches instead of stopping at the first one")
    args = ap.parse_args(argv)

    out = Path(args.data_dir)
    out.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []
    stats = {}
    try:
        if not args.skip_emails:
            stats["emails"] = prepare_emails(args, out, problems)
        if not args.skip_urls:
            stats["urls"] = prepare_urls(args, out, problems)
    except Mismatch as e:
        print(f"\nSTOPPED: {e}\nThe rebuilt data does not match the paper. Re-run with --no-strict to see "
              "every difference.", file=sys.stderr)
        return 1
    stats["mismatches"] = problems
    (out / "prepare_stats.json").write_text(json.dumps(stats, indent=2, default=str))
    print(f"\nwrote {out}/ ({'all checks passed' if not problems else f'{len(problems)} mismatches'})")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
