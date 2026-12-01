import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

from qshield.config import MANIFEST, TEXT_DISTILBERT_DIR
from qshield.data.artifacts import pack_dir, record_artifact, sha256_file

ROOT = Path(__file__).resolve().parents[2]


def _load_script():
    spec = importlib.util.spec_from_file_location("fetch_models", ROOT / "scripts/fetch_models.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["fetch_models"] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def release(tmp_path):
    rel = tmp_path / "release"
    rel.mkdir()
    (rel / "a.joblib").write_bytes(b"model-a")
    d = rel / TEXT_DISTILBERT_DIR
    d.mkdir()
    (d / "config.json").write_text("{}")
    record_artifact(rel, "a.joblib", params={}, test_metrics={"f1": 0.9, "fpr": 0.1})
    record_artifact(rel, TEXT_DISTILBERT_DIR, params={}, test_metrics={"f1": 0.98, "fpr": 0.01})
    shutil.rmtree(d)                 # a release holds only the packed tar
    return rel


def test_pack_dir_is_deterministic(tmp_path):
    d = tmp_path / "m"
    d.mkdir()
    (d / "x.txt").write_text("x")
    a = sha256_file(pack_dir(d))
    (d / "x.txt").touch()
    assert sha256_file(pack_dir(d)) == a


def test_fetch_downloads_verifies_and_unpacks(release, tmp_path, monkeypatch):
    fm = _load_script()
    monkeypatch.setattr(fm, "_token", lambda: None)
    monkeypatch.setattr(fm, "_download", lambda url, dest, token=None: shutil.copy(release / url.rsplit("/", 1)[1], dest))
    dest = tmp_path / "models"
    assert fm.main(["--models-dir", str(dest)]) == 0
    assert (dest / "a.joblib").read_bytes() == b"model-a"
    assert not (dest / TEXT_DISTILBERT_DIR).exists()
    assert fm.main(["--models-dir", str(dest), "--with-distilbert"]) == 0
    assert (dest / TEXT_DISTILBERT_DIR / "config.json").exists()
    assert fm.main(["--models-dir", str(dest), "--verify"]) == 0


def test_fetch_rejects_tampered_file(release, tmp_path, monkeypatch):
    fm = _load_script()
    monkeypatch.setattr(fm, "_token", lambda: None)
    (release / "a.joblib").write_bytes(b"evil")
    monkeypatch.setattr(fm, "_download", lambda url, dest, token=None: shutil.copy(release / url.rsplit("/", 1)[1], dest))
    assert fm.main(["--models-dir", str(tmp_path / "m")]) == 1


def test_release_body_lists_metrics(release):
    fm = _load_script()
    body = fm._release_body(json.loads((release / MANIFEST).read_text()))
    assert "a.joblib" in body and "F1 0.9000" in body
