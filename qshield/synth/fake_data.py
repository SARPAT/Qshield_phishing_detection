"""Fully synthetic stand-ins for the E1 emails and E2 URLs.

Used only for smoke runs where the real datasets are not reachable (this
cloud environment cannot download from Hugging Face or UCI). Every hostname
ends in ``.example`` (RFC 2606), so nothing here points at live infrastructure.
Numbers produced on this data are NOT paper results.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

_PHISH_OPEN = ["Your account has been suspended", "Unusual sign-in activity was detected on your account",
               "Your mailbox storage is full", "We could not process your last payment",
               "Your password expires today", "A refund of $284.10 is waiting for you",
               "Final notice: your invoice is overdue", "Congratulations, you have been selected"]
_PHISH_ACT = ["verify your identity", "confirm your login details", "update your billing information",
              "re-activate your account", "claim your reward", "review the security alert"]
_PHISH_CLOSE = ["within 24 hours or access will be permanently disabled.",
                "immediately to avoid service interruption.", "before the end of the day.",
                "or your account will be closed."]
_LEGIT = ["Hi team, the minutes from Tuesday's meeting are attached. Please add comments before Friday.",
          "Reminder: the library will close early on Saturday for maintenance work.",
          "Thanks for your help with the lab report, I have merged your section into the draft.",
          "The seminar on distributed systems has moved to room 204, same time.",
          "Please find the revised project timeline below. Milestone 2 is now due on the 14th.",
          "Lunch is on me tomorrow if anyone wants to join, meet at the cafeteria at 1.",
          "Your order has shipped and should arrive within three business days.",
          "The quarterly newsletter is out: new courses, sports results and club news."]
_PHISH_HOST = ["secure-login", "account-verify", "billing-update", "signin-alert", "reward-claim",
               "support-desk", "wallet-check", "mail-quota"]
_LEGIT_HOST = ["library", "intranet", "events", "news", "shop", "docs", "careers", "portal"]


def synthetic_emails(n_per_class: int = 500, seed: int = 11) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n_per_class):
        txt = (f"{rng.choice(_PHISH_OPEN)}. Click the link to {rng.choice(_PHISH_ACT)} "
               f"{rng.choice(_PHISH_CLOSE)} Reference #{rng.integers(10000, 99999)}.")
        rows.append({"text": txt, "label": 1})
    for _ in range(n_per_class):
        rows.append({"text": f"{rng.choice(_LEGIT)} {rng.choice(_LEGIT)}", "label": 0})
    df = pd.DataFrame(rows)
    df["split"] = "test"
    return df


def synthetic_urls(n_per_class: int = 500, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(n_per_class):
        sub = rng.choice(_PHISH_HOST)
        host = f"{sub}-{rng.integers(100, 9999)}.{rng.choice(['cdn', 'app', 'web'])}{i % 50}.example"
        path = rng.choice(["/login.php", "/verify/index.html", "/secure/update?id=" + str(rng.integers(1e5, 1e6)), ""])
        rows.append({"url": f"http://{host}{path}", "label": 1})
    for i in range(n_per_class):
        rows.append({"url": f"https://{rng.choice(_LEGIT_HOST)}.org{i}.example/", "label": 0})
    df = pd.DataFrame(rows)
    df["split"] = "test"
    return df
