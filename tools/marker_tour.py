"""Cold-boot probes for the width gate. Uses the QA fork and a private card."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from build import BUILD, ROOT
from skill import SCRIPTS

OUT = ROOT / "work/qa/markers"
SETUP = "560:down 670:circle"
CASES = {
    "epilogue": ("true_ending", 21750, dict(FAST_END=1, REVEAL=1)),
    "saved": ("mc_dialog", 2200, dict(INPUTS="340:circle 470:left 540:circle 840:circle "
                                        "1060:circle 1330:circle 1600:circle 1960:circle")),
    "credits": ("credits", 6550, dict(shots="800,6250")),
    "card": ("mc_dialog", 420, dict(VIEW_STR=38)),
    "tall": ("mc_dialog", 420, dict(VIEW_STR=39, CARD_TALL=1)),
    "ascii": ("mc_dialog", 420, dict(VIEW_STR=4)),
    "speech": ("story_ch01", 700, dict(REVEAL=1, VIEW_STR=5)),
    "true": ("true_ending", 650, dict(REVEAL=1)),
    "ending": ("char_end_01", 650, dict(REVEAL=1)),
    "prologue": ("story_prologue", 750, {}),
    "win": ("win_quote", 1050, dict(REVEAL=1, VIEW_STR=4)),
    "lobby": ("network", 1200, dict(INPUTS="670:circle", shots="560")),
    "setup": ("network", 2050, dict(INPUTS=SETUP+" 1500:circle", shots="1450")),
    "dialog": ("network", 2250, dict(INPUTS=SETUP+" 1480:cross")),
    "browser": ("network", 1450, dict(INPUTS="560:down 610:down 670:circle")),
    **{name: ("network", 620, dict(STATUS_VIEW=i)) for i, name in
       enumerate(("status", "error", "cancelled", "offline"), 1)},
    "icon": ("network", 2800, dict(CARD_BROWSER=1, INPUTS=SETUP+" 1690:circle 2350:triangle",
                                   shots="2290")),
}


def run(name, retry=True):
    out = OUT / name
    # emu.py reuses a previous slot in the same directory, even with no --sav.
    (out / "memcard1.ps2").unlink(missing_ok=True)
    cmd = [sys.executable, "-X", "utf8", Path(SCRIPTS)/"emu.py", BUILD, "--out", out,
           "--smoke", "--timeout", "900"]
    if name == "smoke":
        cmd.extend(["--route", "tools/routes/boot.txt"])
    else:
        scene, frames, args = CASES[name]
        cmd.extend(["--script", "tools/debug/warp.lua", "--script", "tools/debug/measure.lua",
                    "--frames", str(frames), "--var", f"SCENE='{scene}'", "--var", "TEXTCOV=1"])
        for key, val in args.items():
            cmd.extend(["--shots", val] if key == "shots" else ["--var", f"{key}={val!r}"])
        if name == "icon":
            cmd.extend(["--sav", OUT/"saved/memcard1.ps2"])
    result = subprocess.run(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        if result.returncode == 1 and retry:
            print(f"Retrying failed emulator process: {name}", flush=True)
            return run(name, retry=False)
        sys.stdout.buffer.write(result.stdout)
        raise RuntimeError(f"marker scene failed: {name}")
    print(f"boot OK: {name}", flush=True)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def evidence():
    files = [BUILD, *sorted((ROOT/"script").glob("*.json")),
             *(ROOT/"tools"/p for p in ("markers.py", "insert.py", "font.py", "build.py", "marker_tour.py",
                                        "debug/warp.lua", "debug/measure.lua", "routes/boot.txt")),
             ROOT/"fonts/IBMPlexMono-SemiBold.ttf"]
    for name in ["smoke", *CASES]:
        files.extend([OUT/name/"final.png", OUT/name/"log.txt"])
        if name in CASES:
            for frame in CASES[name][2].get("shots", "").split(","):
                if frame:
                    files.append(OUT/name/f"f{int(frame):06}.png")
    return {p.relative_to(ROOT).as_posix(): digest(p) for p in files}


def tour():
    # Do not lose a successful long ending run to a later emulator crash.
    # Only reuse a scene with the same disc, route code and proof files.
    inputs = [BUILD, Path(__file__), ROOT/"tools/debug/warp.lua",
              ROOT/"tools/debug/measure.lua", ROOT/"tools/routes/boot.txt"]
    key = [digest(p) for p in inputs]
    for name in ["smoke", *CASES]:
        out = OUT/name
        stamp = out/"verified.json"
        def proof():
            paths = [out/"log.txt", *sorted(out.glob("*.png"))]
            if name == "saved":
                paths.append(out/"memcard1.ps2")
            return key + [digest(p) for p in paths]
        if stamp.exists() and (out/"final.png").exists() and json.loads(stamp.read_text()) == proof():
            continue
        stamp.unlink(missing_ok=True)
        run(name)
        stamp.write_text(json.dumps(proof()), encoding="utf8")
    (OUT/"evidence.json").write_text(json.dumps(evidence(), indent=2), encoding="utf8")


if __name__ == "__main__":
    tour()
