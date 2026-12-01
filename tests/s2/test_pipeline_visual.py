"""C1..C4 routing with the real S2 components (text/URL scorers may be stubs)."""
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pytest

from qshield.ingest import parse_eml
from qshield.pipeline import build_default_pipeline
from qshield.visual import build_image_decoders

from .helpers import URL, ascii_text, png_bytes, render_lure, v_inverted, v_plain

pytestmark = pytest.mark.skipif(len(build_image_decoders()) < 3, reason="native QR libs missing")


def _eml(body, *images):
    m = MIMEMultipart("mixed")
    m["Subject"] = "Notice"
    m.attach(MIMEText(body, "plain", "utf-8"))
    for im in images:
        m.attach(MIMEImage(png_bytes(im), "png"))
    return parse_eml(m.as_bytes())


def _urls(r):
    return [q["payload"] for q in r["qr_codes"]]


def test_inverted_qr_seen_by_c4_not_c3():
    res = {k: v.to_dict() for k, v in build_default_pipeline().analyze_all(
        _eml("Please see the attached document.", v_inverted())).items()}
    assert _urls(res["C1"]) == [] and _urls(res["C2"]) == [] and _urls(res["C3"]) == []
    assert _urls(res["C4"]) == [URL] and res["C4"]["qr_codes"][0]["bbox"]
    seg = {s["segment"]: s for s in res["C4"]["segments"]}
    assert seg["url"]["applicable"] is True


def test_plain_qr_seen_by_c3_and_c4():
    res = build_default_pipeline().analyze_all(_eml("Scan the code below.", v_plain()))
    assert [q.payload for q in res["C3"].qr_codes] == [URL] and res["C3"].qr_codes[0].decoder == "pyzbar"
    assert [q.payload for q in res["C4"].qr_codes] == [URL] and res["C4"].qr_codes[0].decoder == "zxing-cpp"


def test_halfblock_body_only_c4():
    res = build_default_pipeline().analyze_all(_eml("Scan to verify:\n" + ascii_text()))
    assert res["C3"].qr_codes == []
    assert [(q.payload, q.source.value) for q in res["C4"].qr_codes] == [(URL, "text")]


def test_ocr_text_appended_from_c2():
    res = build_default_pipeline().analyze_all(_eml("See attached.", render_lure("Verify your password today")))
    assert res["C1"].ocr == []
    assert "password" in res["C2"].ocr[0].text.lower()
    assert res["C2"].segments[0].evidence["ocr_appended"] is True
