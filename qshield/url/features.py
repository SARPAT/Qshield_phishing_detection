"""Handcrafted lexical host features (port of E2 Cell 3)."""
from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np
import pandas as pd

KEYWORDS = ["login", "signin", "secure", "account", "verify", "update", "bank", "paypal", "microsoft",
            "office", "outlook", "apple", "support", "wallet", "auth", "confirm", "webmail", "billing",
            "service", "recovery"]
LEXICAL = ["host_len", "reg_len", "n_labels", "n_sub_labels", "max_label_len", "n_digits", "digit_ratio",
           "n_hyphens", "entropy", "vowel_ratio", "max_consonant_run", "is_ip", "punycode", "n_keywords"]
MIN_TLD_COUNT = 50          # TLDs seen at least this often in TRAIN get their own one-hot column


def entropy(s: str) -> float:
    c, n = Counter(s), len(s)
    return -sum(v / n * math.log2(v / n) for v in c.values()) if n else 0.0


def lexical(host: str, sub: str, reg: str) -> dict:
    labels = host.split(".")
    letters = sum(ch.isalpha() for ch in host)
    vowels = sum(ch in "aeiou" for ch in host)
    runs = re.findall(r"[bcdfghjklmnpqrstvwxyz]+", host)
    digits = sum(ch.isdigit() for ch in host)
    return {"host_len": len(host), "reg_len": len(reg), "n_labels": len(labels),
            "n_sub_labels": len(sub.split(".")) if sub else 0,
            "max_label_len": max(map(len, labels)), "n_digits": digits,
            "digit_ratio": digits / len(host) if host else 0.0, "n_hyphens": host.count("-"),
            "entropy": entropy(host), "vowel_ratio": vowels / letters if letters else 0.0,
            "max_consonant_run": max(map(len, runs)) if runs else 0,
            "is_ip": int(bool(re.fullmatch(r"[\d.]+", host))) if host else 0,
            "punycode": int("xn--" in host),
            "n_keywords": sum(k in host for k in KEYWORDS)}


def tld_vocab(suffixes_train: pd.Series, min_count: int = MIN_TLD_COUNT) -> list[str]:
    vc = suffixes_train.value_counts()
    return sorted(vc[vc >= min_count].index.tolist())


def feature_names(vocab: list[str]) -> list[str]:
    # pd.get_dummies orders columns alphabetically, "OTHER" sorts among them
    tlds = sorted(list(vocab) + ["OTHER"])
    return LEXICAL + [f"tld_{t}" for t in tlds]


def feature_matrix(hosts, subs, regs, suffixes, vocab: list[str]) -> pd.DataFrame:
    """Lexical features + TLD one-hot (TRAIN vocabulary, rest -> OTHER), float32."""
    F = pd.DataFrame([lexical(a, b, c) for a, b, c in zip(hosts, subs, regs)], columns=LEXICAL)
    names = feature_names(vocab)
    vs = set(vocab)
    tld = [f"tld_{s if s in vs else 'OTHER'}" for s in suffixes]
    T = np.zeros((len(F), len(names) - len(LEXICAL)), dtype=np.float32)
    col = {n: i for i, n in enumerate(names[len(LEXICAL):])}
    for r, t in enumerate(tld):
        T[r, col[t]] = 1.0
    X = pd.concat([F.astype(np.float32), pd.DataFrame(T, columns=names[len(LEXICAL):])], axis=1)
    return X[names]
