"""Builds the Hindi-narrated QShield demo video.

    python scripts/demo_video/make_video.py                 # dashboard at http://localhost:5173
    python scripts/demo_video/make_video.py --fake-tts      # silent dry run, no TTS needed

Needs: edge-tts (pip), ffmpeg, node with `playwright` resolvable from this folder
(npm i --prefix scripts/demo_video playwright && npx --prefix scripts/demo_video playwright install chromium).
Output in build/demo_video/: qshield_demo_hi.mp4, .srt, script_hi.md.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def duration(p: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                         capture_output=True, text=True, check=True).stdout
    return float(out.strip())


async def tts(text: str, out: Path, voice: str, rate: str) -> None:
    import edge_tts
    await edge_tts.Communicate(text, voice, rate=rate).save(str(out))


def ts(s: float) -> str:
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://localhost:5173")
    ap.add_argument("--voice", default="hi-IN-SwaraNeural")
    ap.add_argument("--rate", default="+0%")
    ap.add_argument("--out", default=str(ROOT / "build" / "demo_video"))
    ap.add_argument("--fake-tts", action="store_true")
    a = ap.parse_args()

    out = Path(a.out)
    (out / "audio").mkdir(parents=True, exist_ok=True)
    segs = json.loads((HERE / "narration.hi.json").read_text(encoding="utf-8"))

    for s in segs:
        mp3 = out / "audio" / f"{s['id']}.mp3"
        if a.fake_tts:
            secs = max(2.0, len(s["say"]) / 13)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
                            "-t", f"{secs:.2f}", str(mp3)], check=True)
        else:
            asyncio.run(tts(s["say"], mp3, a.voice, a.rate))
        s["dur"] = duration(mp3)
        print(f"{s['id']}: {s['dur']:.1f}s")

    plan = out / "plan.json"
    plan.write_text(json.dumps(segs, ensure_ascii=False, indent=1), encoding="utf-8")
    subprocess.run(["node", str(HERE / "record.mjs"), str(plan), str(out), a.url, str(ROOT / "demo_samples" / "live")],
                   check=True, cwd=HERE)
    tl = {t["id"]: t for t in json.loads((out / "timeline.json").read_text())}

    # Mix: each narration clip delayed to the moment its segment's screen is ready.
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(out / "screen.webm")]
    filters, labels = [], []
    for i, s in enumerate(segs, 1):
        cmd += ["-i", str(out / "audio" / f"{s['id']}.mp3")]
        d = int(tl[s["id"]]["start"] * 1000)
        filters.append(f"[{i}:a]aresample=48000,adelay={d}|{d}[a{i}]")
        labels.append(f"[a{i}]")
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:normalize=0[aout]")
    mp4 = out / "qshield_demo_hi.mp4"
    cmd += ["-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-pix_fmt", "yuv420p", "-r", "25",
            "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(mp4)]
    subprocess.run(cmd, check=True)

    srt, md = [], ["# QShield demo video: Hindi narration", "", "| Time | Screen | Narration |", "|---|---|---|"]
    for n, s in enumerate(segs, 1):
        st = tl[s["id"]]["start"]
        srt += [str(n), f"{ts(st)} --> {ts(st + s['dur'])}", s["say"], ""]
        md.append(f"| {int(st // 60)}:{int(st % 60):02} | `{s['action']}` | {s['say']} |")
    (out / "qshield_demo_hi.srt").write_text("\n".join(srt), encoding="utf-8")
    (out / "script_hi.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"done: {mp4} ({duration(mp4):.0f}s)")


if __name__ == "__main__":
    main()
