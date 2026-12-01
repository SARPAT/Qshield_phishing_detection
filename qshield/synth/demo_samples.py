"""Generate the bundled demo emails: ``python -m qshield.synth.demo_samples``.

Writes one phishing and one legitimate .eml for each E4 variant V0..V5
(12 files) plus ``index.json`` in the ``Sample`` schema of docs/api/openapi.yaml.

Senders and brands are fictional ("Northwind Bank", "Contoso College") on the
reserved ``.example`` TLD (RFC 2606). The phishing URL is a fictional
``.example`` host; the legitimate URL is a real, benign arXiv page (the survey
the paper cites), because the URL model scores unseen ``.example`` hosts as
suspicious.
Output is deterministic, so regenerating does not churn git.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from .emails import build_variant, to_eml

OUT_DIR = Path(__file__).resolve().parents[2] / "demo_samples"

PHISH = {
    "subject": "Action required: your Northwind Bank account is on hold",
    "sender": "Northwind Bank Security <security@northwind-bank-alerts.example>",
    "text": ("Dear customer, we detected an unusual sign-in attempt on your Northwind Bank account and have "
             "temporarily suspended online access. To restore access you must verify your identity and confirm "
             "your password within 24 hours. If you do not verify your account it will be permanently closed "
             "and any pending payments will be cancelled. Scan the code or visit the secure verification page "
             "to continue. Thank you for banking with us. Northwind Bank Security Team"),
    "url": "http://northwind-bank.secure-login-verify.example/account/verify?session=8812",
}
LEGIT = {
    "subject": "Reading for Thursday's seminar",
    "sender": "Dr. A. Rao, Contoso College CSE <a.rao@contoso-college.example>",
    "text": ("Hello everyone, for Thursday's seminar on multimodal phishing detection please read the survey "
             "paper on arXiv before class. Sections 2 and 4 are the most relevant for your mini projects, and we "
             "will discuss the evaluation methods in the second half. Bring one question each. The slides from "
             "last week are on the course page. See you on Thursday, Dr. Rao"),
    # a real, benign host: an .example host is unseen by the URL model and scores ~0.8
    "url": "https://arxiv.org/abs/2402.13871",
}
# Neutral stub shared by every evasive variant; the paper's "Scan the code below..." stub scores
# 0.79 on tfidf_lr, which would let text-only detection catch the QR variants and hide the gap.
STUB_TEXT = "Please see the attached notice."
STUB = {v: STUB_TEXT for v in ["V1", "V2", "V3", "V4", "V5"]}

DESC = {
    "V0": "Original email: the lure is plain text, every configuration sees it",
    "V1": "Neutral stub body; the lure text is rendered into an attached image (needs OCR)",
    "V2": "Neutral stub body + plain black-on-white QR code pointing to {host}",
    "V3": "Neutral stub body + inverted-colour QR code to {host} (pyzbar cannot read it)",
    "V4": "Neutral stub body + QR code drawn with Unicode half-block characters, as text, to {host}",
    "V5": "Lure rendered as an image + inverted-colour QR code to {host} (realistic quishing)",
}
SLUG = {"V0": "original", "V1": "lure_image", "V2": "plain_qr", "V3": "inverted_qr",
        "V4": "ascii_qr", "V5": "image_inverted_qr"}


def _host(url: str) -> str:
    from urllib.parse import urlparse

    return urlparse(url).hostname or url


def build(out_dir: Path = OUT_DIR) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    index = []
    for variant in ["V0", "V1", "V2", "V3", "V4", "V5"]:
        for label, src, tag in [("phishing", PHISH, "phish"), ("legitimate", LEGIT, "legit")]:
            subject = src["subject"] if variant in ("V0",) else (
                "Important notice" if label == "phishing" else "Seminar notice")
            em = build_variant(variant, src["text"], src["url"], STUB.get(variant, ""),
                               subject=subject, sender=src["sender"])
            name = f"{variant.lower()}_{SLUG[variant]}_{tag}_01.eml"
            raw = to_eml(em, html_inline=variant == "V5")
            (out_dir / name).write_bytes(raw)
            index.append({"name": name, "variant": variant, "label": label,
                          "description": DESC[variant].format(host=_host(src["url"]))})
    (out_dir / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    return index


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=OUT_DIR)
    a = ap.parse_args(argv)
    idx = build(a.out)
    print(f"wrote {len(idx)} samples + index.json to {a.out}")


if __name__ == "__main__":
    main()
