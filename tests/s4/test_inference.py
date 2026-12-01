"""Sidecar /v1 contract tests (stubs + a fake QR decoder)."""
import base64

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from qshield_inference.app import create_app

from qshield.contracts import DecodedQr, QrSource
from qshield.pipeline import build_default_pipeline

EML = b"""From: it-support@example.com
To: user@example.com
Subject: Account verification required
Content-Type: text/plain; charset=utf-8

Your account has been suspended. Click here to verify your password urgently.
"""
CONFIGS = {"C1", "C2", "C3", "C4"}


class FakeZxing:
    name = "zxing-cpp"

    def decode_image(self, img, idx):
        return [DecodedQr("https://login-verify.example/acc", QrSource.IMAGE, "zxing-cpp", idx)]


def _png_b64() -> str:
    ok, buf = cv2.imencode(".png", np.full((32, 32, 3), 255, np.uint8))
    assert ok
    return base64.b64encode(buf.tobytes()).decode()


@pytest.fixture
def client():
    with TestClient(create_app()) as c:
        yield c


def _check_response(body):
    assert set(body) == {"email", "results"}
    assert set(body["results"]) == CONFIGS
    for cfg, r in body["results"].items():
        assert r["config"] == cfg
        assert r["verdict"] in {"phishing", "legitimate"}
        assert 0 <= r["score"] <= 1
        assert {s["segment"] for s in r["segments"]} == {"text", "url"}
        for key in ("threshold", "ocr", "qr_codes", "timings_ms", "model_versions"):
            assert key in r


def test_health(client):
    r = client.get("/v1/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    for k in ("text", "url", "ocr", "zxing-cpp", "pyzbar", "halfblock"):
        assert k in body["components"]


def test_analyze_eml(client):
    r = client.post("/v1/analyze", files={"eml": ("a.eml", EML, "message/rfc822")})
    assert r.status_code == 200, r.text
    body = r.json()
    _check_response(body)
    assert body["email"]["subject"] == "Account verification required"
    assert body["email"]["imageCount"] == 0


def test_analyze_compose_with_image(client):
    req = {"subject": "Hi", "sender": "a@b.example", "bodyText": "see https://x.example/y now",
           "images": [{"filename": "q.png", "contentType": "image/png", "dataBase64": _png_b64()}]}
    r = client.post("/v1/analyze", json=req)
    assert r.status_code == 200, r.text
    body = r.json()
    _check_response(body)
    assert body["email"]["imageCount"] == 1
    assert body["email"]["links"] == ["https://x.example/y"]


def test_url_segment_only_in_c4_with_qr():
    pipe = build_default_pipeline()
    pipe.c.image_decoders["zxing-cpp"] = FakeZxing()
    with TestClient(create_app(pipe)) as c:
        r = c.post("/v1/analyze", json={"bodyText": "Please see attached.",
                                         "images": [{"dataBase64": _png_b64()}]})
    res = r.json()["results"]
    url = {cfg: next(s for s in res[cfg]["segments"] if s["segment"] == "url") for cfg in CONFIGS}
    assert url["C1"]["applicable"] is False and url["C1"]["score"] is None
    assert url["C4"]["applicable"] is True
    assert res["C4"]["qr_codes"][0]["source"] == "image"
    assert res["C4"]["score"] >= res["C1"]["score"]


def test_compose_accepts_nulls(client):
    r = client.post("/v1/analyze", json={"subject": None, "sender": None, "bodyText": "hi", "images": None})
    assert r.status_code == 200, r.text
    assert r.json()["email"]["subject"] == ""


@pytest.mark.parametrize("kwargs,status", [
    ({"json": {"subject": "no body"}}, 400),
    ({"json": {"bodyText": "x", "images": [{"dataBase64": "!!!notbase64"}]}}, 400),
    ({"content": b"hello", "headers": {"content-type": "text/plain"}}, 415),
    ({"files": {"other": ("a.eml", EML)}}, 400),
])
def test_bad_requests(client, kwargs, status):
    assert client.post("/v1/analyze", **kwargs).status_code == status


def test_extract_images_matches_parser_order(client):
    png = base64.b64decode(_png_b64())
    b64 = base64.encodebytes(png).decode()
    eml = ("From: a@b.example\r\nSubject: x\r\nMIME-Version: 1.0\r\n"
           'Content-Type: multipart/mixed; boundary="B"\r\n\r\n'
           "--B\r\nContent-Type: text/plain\r\n\r\nhello\r\n"
           f'--B\r\nContent-Type: image/png\r\nContent-Disposition: attachment; filename="q.png"\r\n'
           f"Content-Transfer-Encoding: base64\r\n\r\n{b64}\r\n--B--\r\n").encode()
    r = client.post("/v1/extract-images", files={"eml": ("a.eml", eml)})
    assert r.status_code == 200, r.text
    imgs = r.json()["images"]
    assert len(imgs) == 1 and imgs[0]["contentType"] == "image/png"
    assert base64.b64decode(imgs[0]["dataBase64"]) == png
    an = client.post("/v1/analyze", files={"eml": ("a.eml", eml)}).json()
    assert an["email"]["imageCount"] == 1
