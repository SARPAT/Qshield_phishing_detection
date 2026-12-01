"""Synthetic fixtures for stream S1 (the real datasets are not available in CI)."""
import random

import numpy as np
import pandas as pd
import pytest

PHISH = ["verify your account now", "your password expires today", "urgent: confirm billing details",
         "you won a prize claim it", "suspended mailbox login to restore", "update your bank information"]
LEGIT = ["meeting notes attached for review", "lunch on friday with the team", "quarterly report draft",
         "please review the pull request", "the seminar moved to room 204", "minutes from the board call"]


@pytest.fixture(scope="session")
def email_df():
    rng = random.Random(0)
    rows = []
    for i in range(240):
        lab = i % 2
        base = rng.choice(PHISH if lab else LEGIT)
        filler = " ".join(rng.choice(["regards", "thanks", "today", "info", "team", "note"]) for _ in range(6))
        rows.append({"text": f"{base} {filler} ref{i}", "label": lab})
    df = pd.DataFrame(rows)
    df["split"] = np.where(np.arange(len(df)) % 5 == 0, "test", np.where(np.arange(len(df)) % 5 == 1, "val", "train"))
    return df


@pytest.fixture(scope="session")
def host_df():
    from qshield.data.urls import build_hosts

    rng = random.Random(1)
    words = ["shop", "news", "travel", "garden", "music", "cloud", "photo", "books", "coffee", "school"]
    bad = ["login", "verify", "secure", "account", "update", "wallet", "auth", "billing"]
    urls = []
    for i in range(500):
        w = rng.choice(words) + rng.choice(words)
        urls.append((f"https://www.{w}{i}.com", 0))
        sub = rng.choice(bad) + "-" + str(rng.randint(10, 9999))
        tld = rng.choice(["xyz", "top", "ga", "ru"])
        urls.append((f"http://{sub}.{rng.choice(bad)}{i}.{tld}/x.php", 1))
    u = pd.DataFrame(urls, columns=["url", "label"])
    h, _, _ = build_hosts(u)
    return h
