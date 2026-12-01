import json

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
pytest.importorskip("qrcode")
pytest.importorskip("zxingcpp")

from qshield.eval.stock_decoders import d_pyzbar, d_zxing
from qshield.synth import qr_variants as qv
from qshield.synth.emails import VARIANTS, build_variant, to_eml

URL = "http://login-verify.bank-alerts.example/session?id=42"


def gray(pil):
    return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2GRAY)


@pytest.mark.parametrize("variant", ["plain", "inverted_color", "logo", "styled"])
def test_zxing_reads_every_image_variant(variant):
    assert d_zxing(gray(qv.e3_variant_image(URL, variant))) == URL


def test_pyzbar_blind_to_inverted():
    pytest.importorskip("pyzbar.pyzbar")
    assert d_pyzbar(gray(qv.qr_plain(URL))) == URL
    assert d_pyzbar(gray(qv.qr_inverted(URL))) == ""


def test_halfblock_round_trip():
    txt = qv.qr_ascii(URL)
    assert set(txt) <= {"█", "▀", "▄", " ", "\n"}
    assert d_zxing(qv.ascii_to_img(txt)) == URL


def test_reference_halfblock_reader_in_email_body():
    from qshield.eval.reference_components import ReferenceHalfBlockReader

    body = "Scan the code below for more information.\n" + qv.qr_ascii(URL)
    out = ReferenceHalfBlockReader().decode_text(body)
    assert [q.payload for q in out] == [URL]
    assert ReferenceHalfBlockReader().decode_text("no code here") == []


def test_variants_parse_back():
    from qshield.ingest import parse_eml

    n_images = {"V0": 0, "V1": 1, "V2": 1, "V3": 1, "V4": 0, "V5": 2}
    for v in VARIANTS:
        em = build_variant(v, "Your account is suspended, verify now.", URL, "See attached.", subject="s")
        assert len(em.images) == n_images[v]
        back = parse_eml(to_eml(em, html_inline=v == "V5"))
        assert len(back.images) == n_images[v]
        if v == "V4":
            assert "█" in back.body_text or "▀" in back.body_text


def test_demo_samples(tmp_path):
    from qshield.ingest import parse_eml
    from qshield.synth.demo_samples import build

    idx = build(tmp_path)
    assert len(idx) == 12
    assert {s["variant"] for s in idx} == set(VARIANTS)
    assert json.loads((tmp_path / "index.json").read_text()) == idx
    for s in idx:
        em = parse_eml((tmp_path / s["name"]).read_bytes())
        assert em.body_text
        for im in em.images:
            g = cv2.imdecode(np.frombuffer(im.data, np.uint8), 0)
            p = d_zxing(g)
            host = p.split("/")[2] if p else ""
            assert p == "" or host.endswith(".example") or (s["label"] == "legitimate" and host == "arxiv.org")


def test_committed_demo_index_matches_generator(tmp_path):
    from pathlib import Path

    from qshield.synth.demo_samples import OUT_DIR, build

    committed = json.loads((Path(OUT_DIR) / "index.json").read_text())
    assert committed == build(tmp_path)
