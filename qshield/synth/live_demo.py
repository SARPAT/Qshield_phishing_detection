"""Three standalone emails for a live upload demo: ``python -m qshield.synth.live_demo``.

Writes ``demo_samples/live/*.eml``. Unlike the 12 bundled samples, these are not
listed in index.json, so they do not appear as one-click buttons: drop them on
the Scan page to show an unseen email being analysed end to end.

1. legitimate  - guest-lecture notice with a plain QR to a real, benign page
2. phishing    - payroll lure rendered as an image + inverted-colour QR (V5 style)
3. phishing    - parcel notice with a QR drawn in Unicode half blocks, as text (V4 style)

Senders and phishing hosts are fictional, on the reserved ``.example`` TLD.
"""
from __future__ import annotations

from email import message_from_bytes, policy
from pathlib import Path

from ..contracts import ParsedEmail
from . import qr_variants as qv
from .emails import E4_QR_BOX, _png, to_eml

OUT_DIR = Path(__file__).resolve().parents[2] / "demo_samples" / "live"
TO = "saransh.student@contoso-college.example"
STUB = "Please see the attached notice."  # neutral body, text score ~0.01

PAYROLL_LURE = (
    "Contoso College Payroll Office. Your revised salary statement for December is ready. "
    "Due to a change in our payroll system, all staff must re-confirm their bank details and sign in "
    "with their college password before 5 PM today. Statements that are not confirmed will be put on "
    "hold and the December salary will not be paid. Scan the QR code with your phone to sign in "
    "and confirm your details. Payroll Office, Finance Department"
)


def _emails() -> list[tuple[str, ParsedEmail, bool, str]]:
    legit_url = "https://arxiv.org/abs/2402.13871"
    payroll_url = "http://contoso-payroll.staff-verify-login.example/sign-in?ref=dec-salary"
    parcel_url = "http://parcel-redelivery-fee.example/track?id=CX48213"
    return [
        ("1_legit_guest_lecture.eml", ParsedEmail(
            subject="Guest lecture on Friday: AI for email security",
            sender="Dr. A. Rao, Contoso College CSE <a.rao@contoso-college.example>",
            body_text=(
                "Hello everyone,\n\n"
                "This Friday at 11 AM in Seminar Hall 2 we have a guest lecture on AI for email security. "
                "Please read the survey paper before the talk; the QR code below links to it on arXiv. "
                "Attendance will be taken at the door.\n\n"
                "Regards,\nDr. A. Rao\nDepartment of Computer Science"),
            images=[_png("lecture-reading-qr.png", qv.qr_plain(legit_url, E4_QR_BOX))],
        ), True, "Tue, 01 Dec 2026 10:02:00 +0530"),
        ("2_phish_payroll_image_qr.eml", ParsedEmail(
            subject="December salary statement",
            sender="Payroll Office <payroll@contoso-college-hr.example>",
            body_text=STUB,
            images=[_png("salary-notice.png", qv.render_lure(PAYROLL_LURE)),
                    _png("sign-in-qr.png", qv.qr_inverted(payroll_url, E4_QR_BOX))],
        ), True, "Wed, 02 Dec 2026 08:47:00 +0530"),
        ("3_phish_parcel_text_qr.eml", ParsedEmail(
            subject="Parcel CX48213",
            sender="Delivery Notifications <no-reply@parcel-dispatch.example>",
            body_text=STUB + "\n" + qv.qr_ascii(parcel_url),
        ), False, "Wed, 02 Dec 2026 09:15:00 +0530"),
    ]


def build(out_dir: Path = OUT_DIR) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (name, em, html_inline, date) in enumerate(_emails(), 1):
        msg = message_from_bytes(to_eml(em, to=TO, html_inline=html_inline), policy=policy.default)
        msg["Date"] = date
        msg["Message-ID"] = f"<live-demo-{i}@contoso-college.example>"
        p = out_dir / name
        p.write_bytes(msg.as_bytes())
        paths.append(p)
    return paths


if __name__ == "__main__":
    for p in build():
        print("wrote", p)
