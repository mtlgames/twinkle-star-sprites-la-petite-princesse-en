"""phase8_check.py: was the English build seen and judged in the emulator? Exit 0 only when every part below passed.

    python -X utf8 tools/phase8_check.py

It reads the results of the last tour and review, then boots the disc; it runs no new tour (tools/tour.py) and no review.

- verify_build.py: the disc in build/ holds today's script and textures;
- tour.py --check: every case ran on this disc, and every row of gfx/text.tsv was drawn on screen or is waived with a reason;
- textcover.py: every string was drawn, or is waived with a reason in docs/text_unshown.tsv;
- qa_gate.py check: every sheet of the tour has a current ok or fixed from the visual review, docs/polish.md is ticked;
- reviews.py check: the wording changed since phase 6 was reviewed too;
- centred.py: choice boxes and centred dialogs are centred;
- gfx.py check and coverage: no sprite with lettering was overlooked;
- check.py: tests, script lint and box gate;
- the disc boots cold to the title menu."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import skill

ROOT, SCRIPTS = Path(__file__).resolve().parents[1], Path(skill.SCRIPTS)
ISO = "build/twinkle_star_sprites_en.iso"
PARTS = {
    "disc": ["tools/verify_build.py"],
    "tour": ["tools/tour.py", "--check"],
    "text coverage": [SCRIPTS / "textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"],
    "visual review": [SCRIPTS / "qa_gate.py", "check", "work/qa/manifest.tsv", "work/qa/verdicts",
                      "--polish", "docs/polish.md"],
    "text review": ["tools/reviews.py", "check"],
    "centred boxes": ["tools/centred.py"],
    "textures": ["tools/gfx.py", "check"],
    "sprites": ["tools/gfx.py", "coverage"],
    "tests": ["tools/check.py"],
    "smoke": [SCRIPTS / "emu.py", ISO, "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"],
}


def run(part):
    name, args = part
    done = subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding="utf-8", errors="replace")
    out = (done.stdout + done.stderr).strip()
    ok = done.returncode == 0
    print(f"ok   {name}: {out.splitlines()[-1] if out else ''}" if ok else f"FAIL {name}\n{out[-2000:]}", flush=True)
    return ok


def main():
    with ThreadPoolExecutor(4) as pool:
        passed = list(pool.map(run, PARTS.items()))
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
