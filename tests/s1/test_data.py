import pandas as pd
import pytest

from qshield.data.emails import apply_email_split, clean_emails, make_email_split
from qshield.data.urls import build_hosts, canonical_host, canonicalize, clean_urls, template_shortcut


def test_clean_emails_matches_e1_rules():
    raw = pd.DataFrame({
        "Email Text": ["Hello  World", "hello world", "  ", "empty", None, "Win a PRIZE", "win a prize",
                       "conflict text", "Conflict   TEXT", "normal mail"],
        "Email Type": ["Safe Email", "Safe Email", "Safe Email", "Safe Email", "Safe Email", "Phishing Email",
                       "Phishing Email", "Safe Email", "Phishing Email", "Safe Email"],
    })
    df, st = clean_emails(raw)
    assert st["raw_rows"] == 10
    assert st["after_removing_empty"] == 7          # None, blank and "empty" removed
    assert st["label_conflict_texts_removed"] == 1
    assert st["duplicates_removed"] == 2
    assert st["final_rows"] == 3
    assert list(df.columns) == ["text", "label"]
    assert df.label.tolist() == [0, 1, 0]
    assert df.text.iloc[0] == "Hello  World"        # first occurrence kept, original text


def test_apply_split_requires_exact_cover():
    df = pd.DataFrame({"text": list("abcd"), "label": [0, 1, 0, 1]})
    out = apply_email_split(df, {"train": [0, 1], "val": [2], "test": [3]})
    assert out.split.tolist() == ["train", "train", "val", "test"]
    with pytest.raises(ValueError):
        apply_email_split(df, {"train": [0, 1], "val": [2], "test": [2]})


def test_make_email_split_is_stratified():
    df = pd.DataFrame({"text": [str(i) for i in range(200)], "label": [i % 2 for i in range(200)]})
    sp = make_email_split(df)
    assert (len(sp["train"]), len(sp["val"]), len(sp["test"])) == (140, 30, 30)


@pytest.mark.parametrize("url,host", [
    ("https://www.Example.com/path?q=1", "example.com"),
    ("http://user:pw@login.bank.example.co.uk:8080/x", "login.bank.example.co.uk"),
    ("paypal-secure.xyz", "paypal-secure.xyz"),
    ("HTTPS://WWW.levelup.com.", "levelup.com"),
    ("http://[::1", ""),                             # malformed: no crash
    ("", ""),
])
def test_canonical_host(url, host):
    assert canonical_host(url) == host


def test_canonicalize_registered_domain():
    host, reg, sub = canonicalize("https://a.b.example.co.uk/x")
    assert (host, reg, sub) == ("a.b.example.co.uk", "example.co.uk", "a.b")


def test_clean_urls_flips_labels_and_drops_conflicts():
    raw = pd.DataFrame({"URL": ["https://www.a.com", "http://evil.xyz", "http://evil.xyz", "http://both.com",
                                "http://both.com"], "label": [1, 0, 0, 1, 0]})
    u, st = clean_urls(raw)
    assert st["label_conflicts_removed"] == 1
    assert dict(zip(u.url, u.label)) == {"https://www.a.com": 0, "http://evil.xyz": 1}
    assert template_shortcut(u)["template_rule_accuracy"] == 1.0


def test_build_hosts_groups_registered_domains(host_df):
    h = host_df
    assert {"host", "reg_domain", "subdomain", "label", "apex", "split"} <= set(h.columns)
    groups = h.groupby("reg_domain").split.nunique()
    assert (groups == 1).all()
    assert h.host.is_unique
    assert set(h.split) == {"train", "val", "test"}


def test_build_hosts_drops_host_conflicts_after_canonicalisation():
    rows = [("https://www.x.com", 0), ("http://x.com/login", 1)] + [(f"https://s{i}.org", i % 2) for i in range(40)]
    h, urls, st = build_hosts(pd.DataFrame(rows, columns=["url", "label"]))
    assert "x.com" not in set(h.host)
    assert st["host_label_conflicts_dropped"] == 1
    assert len(urls) == 40 and "split" in urls
