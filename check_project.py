# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Self-check of the lesson 10 project. It reads files and changes nothing.  Run:  uv run check_project.py"""
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS: list[bool] = []


def report(ok: bool, text: str) -> None:
    RESULTS.append(bool(ok))
    print(("OK    " if ok else "FIX   ") + text)


def load(name: str):
    try:
        return json.loads((ROOT / name).read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        report(False, f"{name} does not exist yet")
    except json.JSONDecodeError as err:
        report(False, f"{name} is not valid JSON (line {err.lineno})")
    return None


def check_sync() -> None:
    beats, line = load("beats.json"), load("timeline.json")
    if not beats or not line:
        return
    grid, slots, fps = beats["beats"], line["slots"], line.get("fps", 30)
    report(60 <= beats["bpm"] <= 200, f"BPM is {beats['bpm']}")
    cuts = [s["start"] for s in slots[1:]]
    late = [c for c in cuts if min(abs(c - b) for b in grid) > 1.5 / fps]
    report(not late, f"{len(cuts) - len(late)} of {len(cuts)} cuts sit on a beat" + (f"; off beat at {late[:4]} s" if late else ""))
    gaps = [b["id"] for a, b in zip(slots, slots[1:]) if abs(a["end"] - b["start"]) > 0.5 / fps]
    report(not gaps, "every slot starts where the previous one ends" + (f"; gap before {gaps[:4]}" if gaps else ""))
    report(len({round(s["end"] - s["start"], 1) for s in slots}) > 1, "the cutting pace changes during the film")
    report(any(s.get("transition", "cut") != "cut" for s in slots), "at least one slot uses a transition that is not a cut")


def probe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration",
                          "-of", "json", str(path)], capture_output=True, text=True).stdout
    return {s["codec_type"]: s for s in json.loads(out or "{}").get("streams", [])}


def check_film() -> float:
    film = ROOT / "final.mp4"
    if not film.exists():
        report(False, "final.mp4 does not exist yet")
        return 0.0
    tracks = probe(film)
    report("video" in tracks and "audio" in tracks, f"final.mp4 holds: {', '.join(tracks) or 'nothing readable'}")
    if not {"video", "audio"} <= set(tracks):
        return 0.0
    v, a = (float(tracks[k].get("duration", 0)) for k in ("video", "audio"))
    report(30 <= v <= 60, f"length is {v:.1f} s (30-60 needed)")
    report(abs(v - a) < 0.15, f"picture and sound end together (difference {abs(v - a) * 1000:.0f} ms)")
    report(film.stat().st_size < 95e6, f"size is {film.stat().st_size / 1e6:.0f} MB (GitHub limit is 100)")
    return v


def check_subtitles(length: float) -> None:
    path = ROOT / "lyrics.srt"
    if not path.exists():
        report(False, "lyrics.srt does not exist yet")
        return
    stamps = re.findall(r"(\d+):(\d+):(\d+),(\d+) --> (\d+):(\d+):(\d+),(\d+)", path.read_text(encoding="utf-8-sig"))
    spans = [(int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000, int(h2) * 3600 + int(m2) * 60 + int(s2) + int(ms2) / 1000)
             for h, m, s, ms, h2, m2, s2, ms2 in stamps]
    report(len(spans) >= 4, f"lyrics.srt has {len(spans)} subtitles (4 or more needed)")
    report(all(a < b for a, b in spans) and all(x[1] <= y[0] + 0.01 for x, y in zip(spans, spans[1:])),
           "subtitles are in order and do not overlap")
    if length and spans:
        report(spans[-1][1] <= length + 0.1, "the last subtitle ends before the film does")


def check_papers() -> None:
    path = ROOT / "sources.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig"))) if path.exists() else []
    full = [r for r in rows if all((r.get(k) or "").strip() for k in ("clip", "url", "creator", "license", "approved_by"))]
    report(bool(rows) and len(full) == len(rows), f"sources.csv: {len(full)} of {len(rows)} rows are complete")
    readme = (ROOT / "README.md").read_text(encoding="utf-8-sig")
    report("TODO" not in readme, f"README.md has {readme.count('TODO')} TODO marks left")
    pictures = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", readme)
    missing = [p for p in pictures if not p.startswith("http") and not (ROOT / p).exists()]
    report(len(pictures) >= 3 and not missing, f"README.md shows {len(pictures)} pictures (3 needed), {len(missing)} missing")


def main() -> int:
    check_sync()
    check_subtitles(check_film())
    check_papers()
    print(f"\n{sum(RESULTS)} of {len(RESULTS)} checks passed.", "Now watch it with your own eyes." if all(RESULTS) else "Fix the FIX lines.")
    return 0 if all(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
