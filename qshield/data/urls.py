"""URL corpus: PhiUSIIL Phishing URL Dataset (UCI id 967).

Port of E2 Cell 1 (label flip, dedupe), E2 Cell 2 (template-shortcut measurement,
hostname canonicalisation, group split by registered domain) and E4 Cell 1.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd

UCI_ID = 967
SOURCE = "PhiUSIIL Phishing URL Dataset (UCI id 967), Prasad & Chandra 2024"

EXPECTED_URLS = 235_370
EXPECTED_HOSTS = 219_036
EXPECTED_HOST_SPLITS = {"train": 155_670, "val": 29_660, "test": 33_706}
SEED = 42


def load_raw_urls(source: str | Path | None = None) -> pd.DataFrame:
    """Return the raw table with at least ``URL`` and ``label`` (1 = LEGITIMATE, as in UCI).

    ``source`` is the UCI CSV (``PhiUSIIL_Phishing_URL_Dataset.csv``) or None to fetch
    with ``ucimlrepo``.
    """
    if source:
        p = Path(source)
        raw = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p, low_memory=False)
    else:
        from ucimlrepo import fetch_ucirepo  # optional dependency (train extra)

        d = fetch_ucirepo(id=UCI_ID)
        raw = pd.concat([d.data.features, d.data.targets], axis=1)
        tcol = d.data.targets.columns[0]
        if tcol != "label":
            raw = raw.rename(columns={tcol: "label"})
    if not {"URL", "label"} <= set(raw.columns):
        raise ValueError(f"URL source needs columns URL and label; got {list(raw.columns)[:10]}...")
    return raw


def clean_urls(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """E2 Cell 1: flip to 1 = phishing, drop URLs labelled both ways, dedupe."""
    u = raw[["URL", "label"]].rename(columns={"URL": "url", "label": "legit"}).dropna()
    u["label"] = (u["legit"] == 0).astype(int)
    u = u.drop(columns="legit")
    u["url"] = u["url"].astype(str).str.strip()
    n_raw = len(u)
    nuniq = u.groupby("url")["label"].nunique()
    conflict = set(nuniq[nuniq > 1].index)
    u = u[~u.url.isin(conflict)].drop_duplicates("url").reset_index(drop=True)
    stats = {"source": SOURCE, "raw_rows": n_raw, "label_conflicts_removed": len(conflict),
             "final_rows": len(u), "phishing": int(u.label.sum()), "legitimate": int((u.label == 0).sum())}
    return u[["url", "label"]], stats


def template_shortcut(u: pd.DataFrame) -> dict:
    """E2 Cell 2 (1): accuracy of the rule "not exactly https://www.<domain> -> phishing"."""
    p = u.url.map(_safe_urlparse)
    bare = p.map(lambda x: x is not None and len(x.path.strip("/")) == 0 and not x.query and not x.fragment)
    is_template = u.url.str.lower().str.startswith("https://www.") & bare
    rule_pred = (~is_template).astype(int)
    return {"template_rule_accuracy": float((rule_pred == u.label).mean()),
            "legit_matching_template": float(is_template[u.label == 0].mean()),
            "phishing_matching_template": float(is_template[u.label == 1].mean())}


def _safe_urlparse(url: str):
    try:
        return urlparse(url)
    except ValueError:
        return None


@lru_cache(maxsize=1)
def _extractor():
    import tldextract

    return tldextract.TLDExtract()


def canonical_host(url: str) -> str:
    """Hostname only: scheme, credentials, port, path, query and a leading ``www.`` removed,
    lower-cased, trailing dot stripped. Exactly the E2 canonicalisation."""
    url = (url or "").strip()
    try:
        host = urlparse(url if "://" in url else "http://" + url).hostname or ""
    except ValueError:
        host = ""
    host = host.lower().rstrip(".")
    host = host.removeprefix("www.")
    return host


def canonicalize(url: str) -> tuple[str, str, str]:
    """Return (host, registered_domain, subdomain) as in E2 Cell 2."""
    host = canonical_host(url)
    e = _extractor()(host)
    reg = f"{e.domain}.{e.suffix}" if e.suffix else e.domain
    return host, reg, e.subdomain


def build_hosts(u: pd.DataFrame, seed: int = SEED) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """E2 Cell 2 (2-4): canonicalise to hosts, drop host label conflicts, dedupe,
    group-split 70/15/15 by registered domain.

    Returns (hosts, urls_with_split, stats); ``urls_with_split`` keeps every full URL
    with its host's split (E4 samples full URLs from the test split)."""
    from sklearn.model_selection import GroupShuffleSplit

    u = u.copy()
    u["host"], u["reg_domain"], u["subdomain"] = zip(*[canonicalize(x) for x in u.url]) if len(u) else ([], [], [])
    u = u[u.host != ""]
    nuniq = u.groupby("host").label.nunique()
    conf = set(nuniq[nuniq > 1].index)
    h = (u[~u.host.isin(conf)].drop_duplicates("host")
         [["host", "reg_domain", "subdomain", "label"]].reset_index(drop=True))
    h["apex"] = (h.subdomain == "").astype(int)

    _tr, tmp = next(GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=seed)
                   .split(h, h.label, groups=h.reg_domain))
    va_i, te_i = next(GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=seed)
                      .split(h.iloc[tmp], h.label.iloc[tmp], groups=h.reg_domain.iloc[tmp]))
    h["split"] = "train"
    h.loc[tmp[va_i], "split"] = "val"
    h.loc[tmp[te_i], "split"] = "test"

    s = {k: set(h.loc[h.split == k, "reg_domain"]) for k in ("train", "val", "test")}
    assert not (s["train"] & s["test"]) and not (s["train"] & s["val"]) and not (s["val"] & s["test"]), \
        "registered domain crosses splits"

    te_h = h[h.split == "test"]
    stats = {"canonical_hosts": len(h), "host_label_conflicts_dropped": len(conf),
             "split_counts": {k: int(v) for k, v in h.split.value_counts().items()},
             "phishing_share_by_split": h.groupby("split").label.mean().round(4).to_dict(),
             "test_apex_only": {"legit": int(((te_h.apex == 1) & (te_h.label == 0)).sum()),
                                "phishing": int(((te_h.apex == 1) & (te_h.label == 1)).sum())}}
    urls_with_split = u[~u.host.isin(conf)].merge(h[["host", "split"]], on="host")
    return h, urls_with_split, stats


def split_counts(h: pd.DataFrame) -> dict[str, int]:
    return {k: int(np.sum(h.split == k)) for k in ("train", "val", "test")}
