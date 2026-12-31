"""Is the text of choice boxes, buttons and centred dialogs in the middle of its box? Measured on the tour's shots.

    python -X utf8 tools/centred.py [--print]     exit 1 if a box of docs/centred.tsv is off by more than its tolerance

docs/centred.tsv: CASE, SHOT (a picture in work/qa/runs/en/CASE), RECT x,y,w,h inside the border of the box, TOL (px the left
and the right margin may differ), INK (r,g,b of the letters, or empty: anything unlike the most common colour), DIFF, WHAT.
A tolerance above 2 needs its reason in WHAT. The measuring is the skill's inkbox.py."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import skill

ROOT, SCRIPTS = Path(__file__).resolve().parents[1], Path(skill.SCRIPTS)
TABLE = ROOT / "docs/centred.tsv"
RUNS = ROOT / "work/qa/runs/en"


def rows():
    out = []
    for n, line in enumerate(TABLE.read_text(encoding="utf-8").splitlines()[1:], 2):
        cells = line.split("\t")
        assert len(cells) == 7, f"centred.tsv:{n}: {len(cells)} columns, not 7"
        assert int(cells[3]) <= 2 or ":" in cells[6], f"centred.tsv:{n}: tolerance {cells[3]} without a reason"
        out.append(cells)
    return out


def measure(row):
    case, shot, rect, tol, ink, diff, what = row
    args = [sys.executable, "-X", "utf8", str(SCRIPTS / "inkbox.py"), str(RUNS / case / shot), rect, "--tol", tol]
    args += ["--diff", diff or "40"] + (["--ink", ink] if ink else [])
    done = subprocess.run(args, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode, f"{case} {shot} {what}: {(done.stdout + done.stderr).strip()}"


def main():
    with ThreadPoolExecutor(6) as pool:
        done = list(pool.map(measure, rows()))
    bad = [text for code, text in done if code]
    print(*([t for _, t in done] if "--print" in sys.argv else bad), sep="\n")
    print(f"{len(done)} boxes, {len(bad)} off centre or empty")
    return 1 if bad or not done else 0


if __name__ == "__main__":
    sys.exit(main())
