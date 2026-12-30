"""phase7_check.py: is the English in the disc and ready for QA? Exit 0 only when every part below passed.

    python -X utf8 tools/phase7_check.py

- phase6_check.py: script lint with control codes, reviews, story pass and redrawn textures of today's text;
- check.py: the tests;
- docs/polish.md: no open item;
- build.py, then verify_build.py: the disc holds the script and the textures, and nothing else changed;
- the built disc boots cold to the title menu."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]


def run(name, *args):
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding="utf-8", errors="replace")
    out = (done.stdout + done.stderr).strip()
    ok = done.returncode == 0
    print(f"ok   {name}: {out.splitlines()[-1] if out else ''}" if ok else f"FAIL {name}\n{out[-2000:]}", flush=True)
    return ok


def polish():
    text = (ROOT / "docs/polish.md").read_text(encoding="utf-8")
    left = [line for line in text.splitlines() if line.startswith("- [ ]")]
    print(f"ok   polish: {text.count('- [x]')} items ticked" if not left else f"FAIL polish\n" + "\n".join(left), flush=True)
    return not left


def main():
    passed = [run("phase 6", "tools/phase6_check.py"), run("tests", "tools/check.py"), polish()]
    built = run("build", "tools/build.py")
    passed.append(built)
    if built:
        passed.append(run("disc", "tools/verify_build.py"))
        passed.append(run("smoke", f"{SCRIPTS}/emu.py", "build/twinkle_star_sprites_en.iso", "--out", "work/qa/smoke",
                          "--route", "tools/routes/boot.txt", "--smoke"))
    return 0 if all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
