import json
import warnings

import joblib
import numpy as np
import pytest

from qshield.config import MANIFEST, TEXT_TFIDF_LR, TEXT_TFIDF_SVM, URL_CHAR_LR, URL_HC_XGB
from qshield.data.artifacts import read_manifest, record_artifact
from qshield.interfaces import TextScorer, UrlScorer
from qshield.text import load_text_scorer
from qshield.url import load_url_scorer


@pytest.fixture(scope="module")
def models_dir(tmp_path_factory, email_df, host_df):
    from qshield.text.train import train_classical
    from qshield.url.train import train_char_lr

    md = tmp_path_factory.mktemp("models")
    res = train_classical(email_df, c_grid=(1, 10), log=lambda *_: None)
    for name, f in (("tfidf_lr", TEXT_TFIDF_LR), ("tfidf_svm", TEXT_TFIDF_SVM)):
        joblib.dump(res[name]["artifact"], md / f)
        record_artifact(md, f, params=res[name]["params"], test_metrics=res[name]["test"])
    char = train_char_lr(host_df, c_grid=(1, 10), log=lambda *_: None)
    joblib.dump(char["artifact"], md / URL_CHAR_LR)
    record_artifact(md, URL_CHAR_LR, params=char["params"], test_metrics={"A_full_test": char["A_full_test"]})
    return md, res, char


@pytest.fixture(scope="module")
def xgb_dir(models_dir, host_df):
    pytest.importorskip("xgboost")
    from qshield.url.train import train_hc_xgb

    md = models_dir[0]
    xg = train_hc_xgb(host_df, log=lambda *_: None)
    joblib.dump(xg["artifact"], md / URL_HC_XGB)
    record_artifact(md, URL_HC_XGB, params=xg["params"], test_metrics={"A_full_test": xg["A_full_test"]})
    return md


def test_classical_text_models_learn(models_dir):
    _, res, _ = models_dir
    assert res["tfidf_lr"]["params"]["C"] == 30 and res["tfidf_svm"]["params"]["C"] == 10
    assert res["tfidf_lr"]["test"]["f1"] > 0.95
    assert "test_calibrated" in res["tfidf_svm"]


def test_load_text_scorer_real_and_switch(models_dir, monkeypatch):
    md = models_dir[0]
    s = load_text_scorer(md)
    assert isinstance(s, TextScorer) and s.name == "tfidf_lr"
    p = s.predict_proba(["verify your account now urgent", "meeting notes attached for review", ""])
    assert p.shape == (3,) and ((0 <= p) & (p <= 1)).all() and p[0] > 0.5 > p[1]
    assert s.predict_proba([]).shape == (0,)
    monkeypatch.setenv("QSHIELD_TEXT_MODEL", "tfidf_svm")
    assert load_text_scorer(md).name == "tfidf_svm"
    monkeypatch.setenv("QSHIELD_TEXT_MODEL", "distilbert")
    with pytest.warns(RuntimeWarning, match="unavailable"):
        assert load_text_scorer(md).name == "tfidf_lr"


def test_url_char_lr_canonicalises(models_dir):
    md, _, char = models_dir
    assert char["A_full_test"]["f1"] > 0.9
    s = load_url_scorer(md)
    assert isinstance(s, UrlScorer) and s.name == "char_ngram_lr"
    a = s.predict_proba(["https://www.gardenmusic77.com/some/path?x=1", "gardenmusic77.com"])
    assert a[0] == pytest.approx(a[1])                      # scheme, www and path are ignored
    p = s.predict_proba(["http://login-4411.verify9999.xyz/a.php", "https://www.coffeebooks3.com"])
    assert p[0] > 0.5 > p[1]


def test_url_hc_xgb(xgb_dir, monkeypatch):
    monkeypatch.setenv("QSHIELD_URL_MODEL", "hc_xgb")
    x = load_url_scorer(xgb_dir)
    assert x.name == "hc_xgb"
    q = x.predict_proba(["http://login-4411.verify9999.xyz/a.php", "https://www.coffeebooks3.com", "not a url"])
    assert q.shape == (3,) and q[0] > 0.5 > q[1]
    assert x.predict_proba([]).shape == (0,)


def test_stub_fallback_with_warning(tmp_path):
    with pytest.warns(RuntimeWarning, match="stub"):
        assert load_text_scorer(tmp_path).name == "stub_keywords"
    with pytest.warns(RuntimeWarning, match="stub"):
        assert load_url_scorer(tmp_path).name == "stub_heuristic"


def test_manifest_records_hash_and_versions(models_dir):
    md = models_dir[0]
    m = read_manifest(md)
    assert {TEXT_TFIDF_LR, TEXT_TFIDF_SVM, URL_CHAR_LR} <= set(m["artifacts"])
    e = m["artifacts"][TEXT_TFIDF_LR]
    assert len(e["sha256"]) == 64 and e["libraries"]["scikit-learn"]
    assert json.loads((md / MANIFEST).read_text()) == m


def test_version_mismatch_warns(models_dir, tmp_path):
    import shutil

    md = models_dir[0]
    shutil.copy(md / TEXT_TFIDF_LR, tmp_path / TEXT_TFIDF_LR)
    m = read_manifest(md)
    m["artifacts"][TEXT_TFIDF_LR]["libraries"]["scikit-learn"] = "0.1.0"
    (tmp_path / MANIFEST).write_text(json.dumps(m))
    with pytest.warns(RuntimeWarning, match="scikit-learn 0.1.0"):
        load_text_scorer(tmp_path)


def test_pipeline_uses_real_models(models_dir):
    from qshield.contracts import ParsedEmail
    from qshield.pipeline import build_default_pipeline

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pipe = build_default_pipeline(models_dir=str(models_dir[0]))
    res = pipe.analyze_all(ParsedEmail(subject="hi", body_text="verify your account now urgent login"))
    text = next(s for s in res["C1"].segments if s.segment == "text")
    assert text.applicable and text.score > 0.5
    assert np.isfinite(res["C4"].score)
