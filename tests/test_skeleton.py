"""Smoke test: the skeleton pipeline runs end to end on stubs.

Every stream must keep this passing (it exercises the frozen contracts)."""
import json

from qshield.contracts import DetectorConfig
from qshield.ingest import parse_eml
from qshield.pipeline import build_default_pipeline

EML = b"""From: it-support@example.com
To: user@example.com
Subject: Account verification required
Content-Type: text/plain; charset=utf-8

Your account has been suspended. Click here to verify your password urgently.
"""


def test_pipeline_runs_all_configs():
    pipe = build_default_pipeline()
    email = parse_eml(EML)
    assert email.subject == "Account verification required"
    res = pipe.analyze_all(email)
    assert set(res) == {c.value for c in DetectorConfig}
    for r in res.values():
        d = r.to_dict()
        json.dumps(d)  # must be JSON-serialisable
        assert d["verdict"] in {"phishing", "legitimate"}
        assert 0.0 <= d["score"] <= 1.0
        seg = {s["segment"]: s for s in d["segments"]}
        assert seg["text"]["applicable"] is True
        if not d["qr_codes"]:
            assert seg["url"]["applicable"] is False and seg["url"]["score"] is None


def test_max_fusion():
    from qshield.contracts import SegmentResult
    from qshield.fusion import MaxFusion

    f = MaxFusion()
    assert f.fuse(SegmentResult("text", True, 0.2), SegmentResult("url", False)) == 0.2
    assert f.fuse(SegmentResult("text", True, 0.2), SegmentResult("url", True, 0.9)) == 0.9
