"""Show any English text in one of the game's own type_26 boxes (viewtext.lua): one cold boot and one shot per text.

    python -X utf8 tools/debug/viewtext.py win "{scale12}First row{br}second row{br}third row" ["other text" ..]

The first argument is a scene of tools/marker_tour.py CASES that shows a pack string (win, ending, speech, card ..). Needs the
half-width font: build/twinkle_star_sprites_en.iso from build.py --marker or later. Shots: work/qa/viewtext/N/final.png."""
import re
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import marker_tour
import markers


def words(text):
    """Hex words of a text; markers.encode() knows every code but the typewriter speeds (4023 + N)."""
    out = []
    for part in re.split(r"(\{speed\d+\})", text):
        if part.startswith("{speed"):
            out.append(0x4023 + int(part[6:-1]))
        else:
            raw = markers.encode(part)
            out += struct.unpack(f"<{len(raw) // 2}H", raw)[:-1]  # without its end code
    return ",".join(f"{w:04x}" for w in [*out, 0x4000])


def show(n, scene, text):
    name, frames, args = marker_tour.CASES[scene]
    out = ROOT / f"work/qa/viewtext/{n}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "memcard1.ps2").unlink(missing_ok=True)  # emu.py would use it again
    cmd = [sys.executable, "-X", "utf8", f"{marker_tour.SCRIPTS}/emu.py", marker_tour.BUILD, "--out", out, "--smoke",
           "--frames", str(frames), "--timeout", "900", "--var", f"SCENE='{name}'", "--var", f"VIEW_WORDS='{words(text)}'"]
    for lua in ("warp", "measure", "viewtext"):
        cmd += ["--script", f"tools/debug/{lua}.lua"]
    for key, value in ({"VIEW_STR": 4} | args).items():
        cmd += ["--shots", value] if key == "shots" else ["--var", f"{key}={value!r}"]
    done = subprocess.run(cmd, cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    log = out / "log.txt"
    ok = done.returncode == 0 and log.exists() and "VIEW_WORDS written" in log.read_text(encoding="utf-8")
    print(f"{'ok  ' if ok else 'FAIL'} {out / 'final.png'}" + ("" if ok else f"\n{(done.stdout + done.stderr)[-1500:]}"), flush=True)
    return ok


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in marker_tour.CASES:
        sys.exit(__doc__)
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(show, n, sys.argv[1], text) for n, text in enumerate(sys.argv[2:])]
    sys.exit(0 if all(j.result() for j in jobs) else 1)
