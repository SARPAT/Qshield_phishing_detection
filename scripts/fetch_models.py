#!/usr/bin/env python
"""Download (or publish) the trained models as GitHub Release ``models-v1``.

  python scripts/fetch_models.py                     # download + verify into models/
  python scripts/fetch_models.py --with-distilbert   # also the ~250 MB DistilBERT dir
  python scripts/fetch_models.py --verify            # only check files already in models/
  python scripts/fetch_models.py publish             # upload models/ to the release (needs a token)

Every file is checked against the sha256 in the release's manifest.json. Publishing
needs GITHUB_TOKEN / GH_TOKEN (or a logged-in ``gh``) with write access to the repo.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from qshield.config import MANIFEST, TEXT_DISTILBERT_DIR, resolve_models_dir
from qshield.data.artifacts import RELEASE_TAG, sha256_file

DEFAULT_REPO = "SARPAT/Qshield_phishing_detection"
API = "https://api.github.com"


def _token() -> str | None:
    tok = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if tok:
        return tok
    try:
        return subprocess.run(["gh", "auth", "token"], capture_output=True, text=True, check=True).stdout.strip() or None
    except (OSError, subprocess.CalledProcessError):
        return None


def _request(url: str, *, method="GET", data: bytes | None = None, headers=None, token=None):
    h = {"Accept": "application/vnd.github+json", "User-Agent": "qshield-fetch-models"}
    if token:
        h["Authorization"] = f"Bearer {token}"
    h.update(headers or {})
    return urllib.request.urlopen(urllib.request.Request(url, data=data, method=method, headers=h), timeout=120)


def _download(url: str, dest: Path, token=None):
    with _request(url, headers={"Accept": "application/octet-stream"}, token=token) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)


def _asset_name(name: str, entry: dict) -> str:
    return entry.get("packed_as", name)


def _safe_extract(tar_path: Path, into: Path):
    with tarfile.open(tar_path) as tf:
        root = into.resolve()
        for m in tf.getmembers():
            target = (into / m.name).resolve()
            if not str(target).startswith(str(root) + os.sep) or not (m.isfile() or m.isdir()):
                raise RuntimeError(f"refusing to extract {m.name!r}")
        if hasattr(tarfile, "data_filter"):
            tf.extractall(into, filter="data")
        else:
            tf.extractall(into)


def verify(md: Path, manifest: dict, names) -> list[str]:
    bad = []
    for name in names:
        entry = manifest["artifacts"][name]
        p = md / _asset_name(name, entry)
        if not p.exists():
            bad.append(f"{p.name}: missing")
        elif sha256_file(p) != entry["sha256"]:
            bad.append(f"{p.name}: sha256 mismatch")
    return bad


def fetch(args) -> int:
    md = resolve_models_dir(args.models_dir)
    md.mkdir(parents=True, exist_ok=True)
    token = _token()
    base = f"https://github.com/{args.repo}/releases/download/{args.tag}"
    if args.verify:
        manifest = json.loads((md / MANIFEST).read_text())
    else:
        try:
            _download(f"{base}/{MANIFEST}", md / MANIFEST, token)
        except urllib.error.HTTPError as e:
            print(f"cannot download {base}/{MANIFEST}: HTTP {e.code}. Has release {args.tag} been published?",
                  file=sys.stderr)
            return 1
        manifest = json.loads((md / MANIFEST).read_text())
    names = [n for n in manifest["artifacts"] if args.with_distilbert or n != TEXT_DISTILBERT_DIR]
    if not args.verify:
        for name in names:
            entry = manifest["artifacts"][name]
            asset = _asset_name(name, entry)
            dest = md / asset
            if dest.exists() and sha256_file(dest) == entry["sha256"]:
                print(f"  = {asset} (already present)")
                continue
            print(f"  ↓ {asset} ({entry.get('bytes', 0) / 1e6:.1f} MB)", flush=True)
            with tempfile.NamedTemporaryFile(dir=md, delete=False) as tmp:
                tmp_path = Path(tmp.name)
            try:
                _download(f"{base}/{asset}", tmp_path, token)
                tmp_path.replace(dest)
            finally:
                tmp_path.unlink(missing_ok=True)
    bad = verify(md, manifest, names)
    if bad:
        print("verification FAILED:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    for name in names:
        entry = manifest["artifacts"][name]
        if "packed_as" in entry:
            shutil.rmtree(md / name, ignore_errors=True)
            _safe_extract(md / entry["packed_as"], md)
    print(f"✓ {len(names)} artifacts verified in {md}")
    from importlib.metadata import PackageNotFoundError, version

    for lib in ("scikit-learn", "xgboost"):
        want = manifest.get("libraries", {}).get(lib)
        try:
            have = version(lib)
        except PackageNotFoundError:
            have = None
        if want and have and have.split(".")[:2] != want.split(".")[:2]:
            print(f"⚠ models were built with {lib} {want}; you have {have}. "
                  f"Install {lib}=={want} to avoid unpickling problems.")
    return 0


def _release_body(manifest: dict) -> str:
    rows = ["| Artifact | Test metrics | sha256 |", "|---|---|---|"]
    for name, e in sorted(manifest["artifacts"].items()):
        tm = e.get("test_metrics", {})
        if "A_full_test" in tm:
            s = f"F1 (A) {tm['A_full_test']['f1']:.4f}, (B) {tm['B_apex_only_test']['f1']:.4f}"
        else:
            s = f"F1 {tm.get('f1', float('nan')):.4f}, FPR {tm.get('fpr', float('nan')):.4f}"
        rows.append(f"| `{name}` | {s} | `{e['sha256'][:12]}…` |")
    libs = ", ".join(f"{k} {v}" for k, v in sorted(manifest.get("libraries", {}).items()))
    return ("Trained QShield text and URL models (stream S1). Download with "
            "`python scripts/fetch_models.py`.\n\n" + "\n".join(rows) + f"\n\nBuilt with: {libs}\n")


def publish(args) -> int:
    md = resolve_models_dir(args.models_dir)
    manifest = json.loads((md / MANIFEST).read_text())
    token = _token()
    if not token:
        print("publishing needs GITHUB_TOKEN/GH_TOKEN or `gh auth login`", file=sys.stderr)
        return 1
    names = list(manifest["artifacts"])
    bad = verify(md, manifest, names)
    if bad:
        print("local artifacts do not match manifest:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    repo = args.repo
    try:
        rel = json.load(_request(f"{API}/repos/{repo}/releases/tags/{args.tag}", token=token))
        body = json.dumps({"body": _release_body(manifest)}).encode()
        rel = json.load(_request(f"{API}/repos/{repo}/releases/{rel['id']}", method="PATCH", data=body, token=token))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            raise
        body = json.dumps({"tag_name": args.tag, "target_commitish": args.target, "name": f"QShield models ({args.tag})",
                           "body": _release_body(manifest), "draft": False, "prerelease": False}).encode()
        rel = json.load(_request(f"{API}/repos/{repo}/releases", method="POST", data=body, token=token))
    existing = {a["name"]: a["id"] for a in rel.get("assets", [])}
    files = [MANIFEST] + [_asset_name(n, manifest["artifacts"][n]) for n in names]
    for fname in files:
        if fname in existing:
            _request(f"{API}/repos/{repo}/releases/assets/{existing[fname]}", method="DELETE", token=token).read()
        data = (md / fname).read_bytes()
        url = rel["upload_url"].split("{")[0] + f"?name={fname}"
        _request(url, method="POST", data=data, token=token,
                 headers={"Content-Type": "application/octet-stream"}).read()
        print(f"  ↑ {fname} ({len(data) / 1e6:.1f} MB)", flush=True)
    print(f"✓ published {rel['html_url']}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="fetch", choices=["fetch", "publish"])
    ap.add_argument("--repo", default=os.environ.get("QSHIELD_MODELS_REPO", DEFAULT_REPO))
    ap.add_argument("--tag", default=RELEASE_TAG)
    ap.add_argument("--models-dir", default=None)
    ap.add_argument("--with-distilbert", action="store_true")
    ap.add_argument("--verify", action="store_true", help="only verify files already in models/")
    ap.add_argument("--target", default="main", help="publish: commit/branch the tag points at")
    args = ap.parse_args(argv)
    return publish(args) if args.command == "publish" else fetch(args)


if __name__ == "__main__":
    sys.exit(main())
