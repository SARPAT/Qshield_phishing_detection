import numpy as np
import pandas as pd
import pytest

from qshield.contracts import SegmentResult
from qshield.eval import e4
from qshield.eval.learned_fusion import LearnedFusion, max_fusion_scores


def _toy(n=400, seed=0):
    rng = np.random.default_rng(seed)
    y = rng.integers(0, 2, n)
    app = rng.random(n) < .6
    pt = np.clip(0.5 + 0.3 * (y - .5) + rng.normal(0, .2, n), 0, 1)
    pu = np.where(app, np.clip(0.5 + 0.2 * (y - .5) + rng.normal(0, .25, n), 0, 1), np.nan)
    return pt, pu, app, y


def test_learned_fusion_fit_save_load(tmp_path):
    pt, pu, app, y = _toy()
    f = LearnedFusion().fit(pt, pu, app, y)
    assert set(f.coefficients()) == {"p_text", "p_url", "url_applicable", "intercept"}
    f.save(tmp_path / "f.joblib")
    g = LearnedFusion.load(tmp_path / "f.joblib")
    assert np.allclose(f.predict_proba(pt, pu, app), g.predict_proba(pt, pu, app))
    s = g.fuse(SegmentResult("text", True, 0.9), SegmentResult("url", False))
    assert 0 <= s <= 1


def test_learned_fusion_plugs_into_pipeline():
    from qshield.ingest import parse_eml
    from qshield.pipeline import build_default_pipeline

    pt, pu, app, y = _toy()
    pipe = build_default_pipeline(fusion=LearnedFusion().fit(pt, pu, app, y))
    r = pipe.analyze(parse_eml(b"Subject: hi\n\nverify your password now"))
    assert r.model_versions["fusion"] == "learned_lr" and 0 <= r.score <= 1


def test_max_fusion_vectorised():
    s = max_fusion_scores([0.2, 0.2, 0.7], [np.nan, 0.9, 0.1], [False, True, True])
    assert list(s) == [0.2, 0.9, 0.7]


def test_e4_tables_on_fake_scores():
    rows = []
    rng = np.random.default_rng(1)
    for i in range(40):
        y = i % 2
        for v in e4.V:
            for c in e4.C:
                pt = rng.random()
                rows.append({"id": i, "label": y, "variant": v, "config": c, "score": pt,
                             "p_text": pt, "p_url": np.nan, "url_applicable": False})
    S = pd.DataFrame(rows)
    R = e4.results_table(S)
    assert len(R) == 24 and list(e4.pivot(R, "recall").shape) == [6, 4]
    assert len(e4.mcnemar_table(S)) == 12
    assert len(e4.paper_comparison(R)) == 24
    assert e4.check_max_fusion_consistency(S) == pytest.approx(0)
