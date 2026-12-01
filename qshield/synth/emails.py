"""E4 evasive email variants V0..V5 (paper Section III-G, E4 Cell 2c/3).

V0 original text                V1 lure as image (stub body + rendered text)
V2 stub + plain QR image         V3 stub + inverted-colour QR image
V4 stub + half-block ASCII QR    V5 stub + lure image + inverted QR image

The stub comes from one neutral pool shared by both classes, so the stub
carries no label signal. The QR always encodes the email's paired URL.
"""
from __future__ import annotations

from email.message import EmailMessage

from ..contracts import EmailImage, ParsedEmail
from . import qr_variants as qv

VARIANTS = ["V0", "V1", "V2", "V3", "V4", "V5"]
STUBS = ["Please see the attached document.", "Details are in the attached image.",
         "Please review the attachment at your earliest convenience.",
         "Scan the code below for more information.", "Kindly find the information attached.",
         "Refer to the attached notice."]
E4_QR_BOX = 6


def _png(name: str, img) -> EmailImage:
    return EmailImage(filename=name, content_type="image/png", data=qv.png_bytes(img))


def build_variant(variant: str, text: str, url: str, stub: str, subject: str = "",
                  sender: str = "") -> ParsedEmail:
    """Build the E4 email for one variant directly as a ParsedEmail."""
    if variant == "V0":
        return ParsedEmail(subject=subject, sender=sender, body_text=text)
    body, images = stub, []
    if variant in ("V1", "V5"):
        images.append(_png("notice.png", qv.render_lure(text)))
    if variant == "V2":
        images.append(_png("qr.png", qv.qr_plain(url, E4_QR_BOX)))
    if variant in ("V3", "V5"):
        images.append(_png("qr.png", qv.qr_inverted(url, E4_QR_BOX)))
    if variant == "V4":
        body = stub + "\n" + qv.qr_ascii(url)
    return ParsedEmail(subject=subject, sender=sender, body_text=body, images=images)


def to_eml(email: ParsedEmail, to: str = "student@college.example", html_inline: bool = False) -> bytes:
    """Serialise a ParsedEmail to RFC 5322 bytes.

    Images become attachments; with ``html_inline=True`` they are referenced
    from an HTML alternative via ``cid:`` (multipart/related), which is how
    real quishing mail usually embeds the code.
    """
    msg = EmailMessage()
    msg["From"] = email.sender or "notifications@sender.example"
    msg["To"] = to
    msg["Subject"] = email.subject
    msg.set_content(email.body_text)
    if html_inline and email.images:
        import html

        cids = [f"img{i}@qshield.example" for i in range(len(email.images))]
        body_html = "<br>".join(html.escape(ln) for ln in email.body_text.split("\n"))
        imgs = "".join(f'<p><img src="cid:{c}" alt=""></p>' for c in cids)
        msg.add_alternative(f'<html><body style="font-family:monospace"><p>{body_html}</p>{imgs}</body></html>',
                            subtype="html")
        html_part = msg.get_payload()[1]
        for im, cid in zip(email.images, cids):
            maintype, subtype = im.content_type.split("/", 1)
            html_part.add_related(im.data, maintype=maintype, subtype=subtype, cid=f"<{cid}>",
                                  filename=im.filename)
    else:
        for im in email.images:
            maintype, subtype = im.content_type.split("/", 1)
            msg.add_attachment(im.data, maintype=maintype, subtype=subtype, filename=im.filename)
    # fixed MIME boundaries so regenerated files are byte-identical
    for i, part in enumerate(p for p in msg.walk() if p.is_multipart()):
        part.set_boundary(f"==qshield-boundary-{i}==")
    return msg.as_bytes()
