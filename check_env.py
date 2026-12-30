# /// script
# requires-python = ">=3.10"
# dependencies = []
# ///
"""Check that this computer is ready for lesson 10.  Run:  uv run check_env.py"""
import shutil
import subprocess
import sys

NEEDED = {
    "xfade": "transitions between clips",
    "overlay": "putting a picture on top of the film",
    "drawtext": "animated text",
    "subtitles": "burning subtitles into the picture",
}


def output(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def main() -> int:
    ok = True
    for tool in ("ffmpeg", "ffprobe", "git"):
        found = shutil.which(tool)
        ok &= bool(found)
        print(f"{'OK     ' if found else 'MISSING'} {tool}")
    if shutil.which("ffmpeg"):
        names = {line.split()[1] for line in output("ffmpeg", "-hide_banner", "-filters").splitlines()
                 if len(line.split()) > 2}
        for name, why in NEEDED.items():
            ok &= name in names
            print(f"{'OK     ' if name in names else 'MISSING'} ffmpeg can do: {why} ({name})")
    agents = [a for a in ("agy", "claude", "codex", "gemini") if shutil.which(a)]
    ok &= bool(agents)
    print(f"{'OK     ' if agents else 'MISSING'} an agent in the terminal: {', '.join(agents) or 'none found'}")
    print("\nREADY - go to step 2." if ok else "\nNOT READY - fix the MISSING lines, open a NEW terminal, run again.")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
