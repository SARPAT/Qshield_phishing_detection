"""Model artifact bookkeeping: sha256, library versions and ``models/manifest.json``.

Manifest shape (one entry per artifact file or directory named in qshield/config.py)::

    {"release": "models-v1",
     "libraries": {"python": ..., "scikit-learn": ..., ...},
     "artifacts": {"text_tfidf_lr.joblib": {"sha256", "bytes", "trained_at", "params",
                                             "test_metrics", "libraries"}, ...}}
"""
from __future__ import annotations

import hashlib
import json
import platform
import tarfile
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

from ..config import MANIFEST

RELEASE_TAG = "models-v1"
_LIBS = ("scikit-learn", "numpy", "scipy", "joblib", "xgboost", "pandas", "tldextract",
         "torch", "transformers")


def library_versions() -> dict[str, str]:
    out = {"python": platform.python_version()}
    for lib in _LIBS:
        try:
            out[lib] = metadata.version(lib)
        except metadata.PackageNotFoundError:
            pass
    return out


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(chunk):
            h.update(block)
    return h.hexdigest()


def read_manifest(models_dir: Path) -> dict:
    p = Path(models_dir) / MANIFEST
    if p.exists():
        return json.loads(p.read_text())
    return {"release": RELEASE_TAG, "libraries": {}, "artifacts": {}}


def record_artifact(models_dir: Path, name: str, *, params: dict, test_metrics: dict,
                    extra: dict | None = None) -> dict:
    """Hash ``models_dir/name`` (a file, or a directory hashed via a deterministic tar)
    and merge its entry into the manifest. Returns the entry."""
    models_dir = Path(models_dir)
    path = models_dir / name
    if path.is_dir():
        tar = pack_dir(path)
        digest, size, packed = sha256_file(tar), tar.stat().st_size, tar.name
    else:
        digest, size, packed = sha256_file(path), path.stat().st_size, None
    entry = {"sha256": digest, "bytes": size,
             "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
             "params": params, "test_metrics": test_metrics, "libraries": library_versions()}
    if packed:
        entry["packed_as"] = packed
    if extra:
        entry.update(extra)
    m = read_manifest(models_dir)
    m["artifacts"][name] = entry
    m["libraries"] = library_versions()
    (models_dir / MANIFEST).write_text(json.dumps(m, indent=2, sort_keys=True))
    return entry


def pack_dir(path: Path) -> Path:
    """Deterministic .tar.gz of a model directory (sorted names, zeroed mtimes/owners)."""
    path = Path(path)
    out = path.with_name(path.name + ".tar.gz")

    def _norm(ti: tarfile.TarInfo) -> tarfile.TarInfo:
        ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = 0, 0, 0, "", ""
        return ti

    import gzip
    with open(out, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as gz, \
            tarfile.open(fileobj=gz, mode="w") as tf:
        for f in sorted(p for p in path.rglob("*") if p.is_file()):
            tf.add(f, arcname=str(f.relative_to(path.parent)), filter=_norm)
    return out


def check_versions(models_dir: Path, name: str) -> list[str]:
    """Mismatches between the libraries an artifact was trained with and this runtime."""
    entry = read_manifest(models_dir).get("artifacts", {}).get(name)
    if not entry:
        return []
    now = library_versions()
    issues = []
    for lib in ("scikit-learn", "xgboost", "transformers"):
        want, have = entry.get("libraries", {}).get(lib), now.get(lib)
        if want and have and want.split(".")[:2] != have.split(".")[:2]:
            issues.append(f"{name} was trained with {lib} {want}, runtime has {have}")
    return issues
