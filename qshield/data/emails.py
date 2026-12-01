"""Email corpus: zefang-liu/phishing-email-dataset (Hugging Face).

Port of E1 Cell 2 (cleaning) and E4 Cell 1 (rebuild from committed split indices).
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

EMAIL_HF_DATASET = "zefang-liu/phishing-email-dataset"
TEXT_COL, LABEL_COL = "Email Text", "Email Type"
PHISHING_LABEL = "Phishing Email"

EXPECTED_EMAILS = 17_513
EXPECTED_EMAIL_SPLITS = {"train": 12_259, "val": 2_627, "test": 2_627}


def load_raw_emails(source: str | Path | None = None) -> pd.DataFrame:
    """Raw rows in the dataset's original order.

    ``source`` is a local CSV/parquet export of the HF dataset (same columns, same row
    order), or None to download from Hugging Face with ``datasets``.
    """
    if source:
        p = Path(source)
        df = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)
    else:
        from datasets import load_dataset  # optional dependency (train extra)

        df = load_dataset(EMAIL_HF_DATASET)["train"].to_pandas()
    missing = {TEXT_COL, LABEL_COL} - set(df.columns)
    if missing:
        raise ValueError(f"email source lacks columns {sorted(missing)}; got {list(df.columns)}")
    return df


def clean_emails(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """E1 Cell 2: drop empty text, drop label-conflict texts, dedupe on a
    case/whitespace-normalised key. Returns (df[text,label], stats)."""
    df = raw.dropna(subset=[TEXT_COL, LABEL_COL]).copy()
    raw_n = len(raw)
    df[TEXT_COL] = df[TEXT_COL].astype(str).str.strip()
    df = df[(df[TEXT_COL] != "") & (df[TEXT_COL].str.lower() != "empty")]
    after_empty = len(df)

    df["_key"] = df[TEXT_COL].str.lower().str.replace(r"\s+", " ", regex=True)
    nuniq = df.groupby("_key")[LABEL_COL].nunique()
    conflict_keys = set(nuniq[nuniq > 1].index)
    df = df[~df["_key"].isin(conflict_keys)]
    before_dedupe = len(df)
    df = df.drop_duplicates("_key")

    df["label"] = (df[LABEL_COL] == PHISHING_LABEL).astype(int)
    df = df[[TEXT_COL, "label"]].rename(columns={TEXT_COL: "text"}).reset_index(drop=True)

    lens = df["text"].str.split().str.len()
    stats = {
        "source": f"{EMAIL_HF_DATASET} (Hugging Face)",
        "raw_rows": raw_n,
        "after_removing_empty": after_empty,
        "label_conflict_texts_removed": len(conflict_keys),
        "duplicates_removed": before_dedupe - len(df),
        "final_rows": len(df),
        "phishing": int(df["label"].sum()),
        "legitimate": int((df["label"] == 0).sum()),
        "words_median": int(lens.median()) if len(df) else 0,
        "words_p95": int(lens.quantile(0.95)) if len(df) else 0,
    }
    return df, stats


def apply_email_split(df: pd.DataFrame, split_indices: dict | str | Path) -> pd.DataFrame:
    """Add a ``split`` column from the committed E1 split indices (E4 Cell 1)."""
    if not isinstance(split_indices, dict):
        split_indices = json.loads(Path(split_indices).read_text())
    n = len(df)
    every = sorted(split_indices["train"] + split_indices["val"] + split_indices["test"])
    if every != list(range(n)):
        raise ValueError(f"split indices do not cover 0..{n - 1} exactly once "
                         f"({len(every)} indices for {n} rows); the cleaned corpus differs from E1")
    df = df.copy()
    df["split"] = "train"
    df.loc[split_indices["val"], "split"] = "val"
    df.loc[split_indices["test"], "split"] = "test"
    return df


def make_email_split(df: pd.DataFrame, seed: int = 42) -> dict:
    """E1 Cell 3: stratified 70/15/15. Only for new corpora; E1 uses committed indices."""
    import numpy as np
    from sklearn.model_selection import train_test_split

    idx = np.arange(len(df))
    tr, tmp = train_test_split(idx, test_size=0.30, stratify=df.label, random_state=seed)
    va, te = train_test_split(tmp, test_size=0.50, stratify=df.label.iloc[tmp], random_state=seed)
    return {"seed": seed, "train": tr.tolist(), "val": va.tolist(), "test": te.tolist()}
