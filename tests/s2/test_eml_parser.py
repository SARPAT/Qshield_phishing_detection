import base64
from email.message import EmailMessage
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pytest

from qshield.ingest import EmailTooLarge, Limits, build_parser, html_to_text, parse_eml

from .helpers import URL, ascii_text, png_bytes, v_plain

PNG = png_bytes(v_plain())


def test_multipart_alternative_related_with_cid_and_attachment():
    root = MIMEMultipart("mixed")
    root["Subject"] = "=?utf-8?q?Action_required=3A_r=C3=A9activez_votre_compte?="
    root["From"] = '"IT Desk" <it@desk.example>'
    rel = MIMEMultipart("related")
    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText("Your account will be closed. Scan the code in this message to keep access.", "plain"))
    alt.attach(MIMEText('<p>Your account will be closed.</p><img src="cid:qr1"><a href="https://x.example/l">here</a>',
                        "html"))
    rel.attach(alt)
    img = MIMEImage(PNG, "png")
    img.add_header("Content-ID", "<qr1>")
    img.add_header("Content-Disposition", "inline")
    rel.attach(img)
    root.attach(rel)
    att = MIMEApplication(PNG, "octet-stream")
    att.add_header("Content-Disposition", "attachment", filename="invoice.png")
    root.attach(att)
    root.attach(MIMEApplication(b"%PDF-1.4 not an image", "pdf"))

    e = parse_eml(root.as_bytes())
    assert e.subject == "Action required: réactivez votre compte"
    assert e.sender == '"IT Desk" <it@desk.example>' or "it@desk.example" in e.sender
    assert e.body_text.startswith("Your account will be closed. Scan")      # plain alternative preferred
    assert [i.filename for i in e.images] == ["cid-qr1", "invoice.png"]
    assert all(i.data == PNG and i.content_type == "image/png" for i in e.images)
    assert e.links == ["https://x.example/l"]


def test_html_only_mail_is_converted_and_scripts_dropped():
    m = EmailMessage()
    m["Subject"] = "Invoice"
    m.set_content("<html><head><style>p{color:red}</style><title>t</title></head><body>"
                  "<script>alert(1)</script><h1>Invoice&nbsp;#42</h1><p>Pay&amp;nbsp;now at"
                  " <a href='https://pay.example/i?a=1&amp;b=2'>this link</a></p><br>Thanks</body></html>",
                  subtype="html")
    e = parse_eml(m.as_bytes())
    assert "alert" not in e.body_text and "color" not in e.body_text
    assert e.body_text.split("\n")[0] == "Invoice #42"
    assert "Pay&nbsp;now at this link" in e.body_text and e.body_text.endswith("Thanks")
    assert e.links == ["https://pay.example/i?a=1&b=2"]


def test_placeholder_plain_part_falls_back_to_html():
    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText("View in HTML.", "plain"))
    alt.attach(MIMEText("<p>Your parcel is held. Confirm delivery fee today.</p>", "html"))
    assert parse_eml(alt.as_bytes()).body_text == "Your parcel is held. Confirm delivery fee today."


def test_quoted_printable_latin1_and_bogus_charset():
    raw = (b"Subject: Test\nMIME-Version: 1.0\nContent-Type: text/plain; charset=iso-8859-1\n"
           b"Content-Transfer-Encoding: quoted-printable\n\nCaf=E9 d=E9j=E0 vu, cliquez=\n ici\n")
    assert parse_eml(raw).body_text == "Café déjà vu, cliquez ici"
    raw2 = (b"Subject: x\nContent-Type: text/plain; charset=x-made-up\nContent-Transfer-Encoding: base64\n\n"
            + base64.b64encode("naïve résumé".encode()) + b"\n")
    assert parse_eml(raw2).body_text == "naïve résumé"
    raw3 = b"Subject: x\nContent-Type: text/plain; charset=utf-8\n\nbad \xe9 byte\n"
    assert parse_eml(raw3).body_text.startswith("bad ")


def test_octet_stream_sniffed_and_data_uri_images():
    root = MIMEMultipart("mixed")
    b64 = base64.b64encode(PNG).decode()
    root.attach(MIMEText(f'<p>Scan:</p><img src="data:image/png;base64,{b64}"><img src="https://t.example/p.gif">',
                         "html"))
    att = MIMEApplication(PNG, "octet-stream")          # no filename, image only by magic bytes
    root.attach(att)
    e = parse_eml(root.as_bytes())
    assert len(e.images) == 2 and all(i.data == PNG for i in e.images)
    assert {i.content_type for i in e.images} == {"image/png"}


def test_halfblock_qr_survives_html_pre_and_nbsp_br():
    qr = ascii_text()
    pre = f"<p>Scan below</p><pre style='line-height:1'>{qr}</pre><p>IT</p>"
    nb = "<div>" + "<br>".join(ln.replace(" ", "&nbsp;") for ln in qr.split("\n")) + "</div>"
    for html in (pre, nb):
        text, _, _ = html_to_text(html)
        assert qr.split("\n")[1].rstrip() in text
        from qshield.visual import build_halfblock_reader

        got = build_halfblock_reader().decode_text(parse_eml(MIMEText(html, "html", "utf-8").as_bytes()).body_text)
        assert [q.payload for q in got] == [URL]


def test_plain_text_urls_are_links_and_attached_rfc822_is_walked():
    inner = MIMEText("Forwarded: reset at https://reset.example/now", "plain")
    inner["Subject"] = "inner"
    outer = MIMEMultipart("mixed")
    outer["Subject"] = "Fwd: inner"
    outer.attach(MIMEText("see below https://a.example/x.", "plain"))
    from email.mime.message import MIMEMessage

    outer.attach(MIMEMessage(inner))
    e = parse_eml(outer.as_bytes())
    assert e.subject == "Fwd: inner"
    assert "reset.example" in e.body_text
    assert e.links == ["https://a.example/x.", "https://reset.example/now"] or "https://reset.example/now" in e.links


def test_limits():
    p = build_parser(Limits(max_bytes=1000, max_body_chars=50, max_images=1, max_image_bytes=len(PNG)))
    with pytest.raises(EmailTooLarge):
        p.parse_eml(b"Subject: big\n\n" + b"a" * 2000)
    root = MIMEMultipart("mixed")
    root.attach(MIMEText("x" * 100, "plain"))
    for _ in range(3):
        root.attach(MIMEImage(PNG, "png"))
    p2 = build_parser(Limits(max_body_chars=50, max_images=2))
    e = p2.parse_eml(root.as_bytes())
    assert len(e.body_text) == 50 and len(e.images) == 2
    p3 = build_parser(Limits(max_image_bytes=10))
    assert p3.parse_eml(root.as_bytes()).images == []


@pytest.mark.parametrize("raw", [b"", b"\x00\xff garbage", b"Subject: =?bogus?x?abc?=\n\nhi",
                                 b"Content-Type: multipart/mixed; boundary=zzz\n\n--zzz\nno end",
                                 "unicode str input with ünïcode".encode()])
def test_malformed_input_never_raises(raw):
    e = parse_eml(raw)
    assert isinstance(e.body_text, str)


def test_accepts_str_and_crlf():
    e = build_parser().parse_eml("Subject: hi\r\nFrom: a@b.example\r\n\r\nline1\r\nline2\r\n")
    assert e.subject == "hi" and e.body_text == "line1\nline2"
