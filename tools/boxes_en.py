"""The skill's box gate (boxes.py) over the real English script against docs/boxes.tsv.

    python -X utf8 tools/boxes_en.py

Writes work/qa/boxes_en.tsv with each row in the box textfit.box_of gives it, dialogs split into their fields and
variables at their widest. boxes.py counts letters for the `stored` and `none` groups and wants a measured shot for
every group; the pixel widths of the `px` groups are batches.py lint's job (tools/textfit.py). Skips, like the ROM
tests, when the phase-5 shots (work/qa/markers/, not in git) are absent."""
import json
import re
import subprocess
import sys
from pathlib import Path

import textfit
from markers import expand
from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
BOXES = ROOT / "docs/boxes.tsv"
OUT = ROOT / "work/qa/boxes_en.tsv"
CONTROL = re.compile(r"{(?:color|scale|speed)\d+}")


def lines(text):
    return [line.rstrip() for line in textfit.BREAK.split(expand(CONTROL.sub("", text)))]


def export(target):
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8", newline="\n") as out:
        out.write("id\tgroup\tjp\ten\n")
        for file in sorted((ROOT / "script").glob("*.json")):
            for i, row in enumerate(json.loads(file.read_text(encoding="utf-8"))):
                if row["status"] == "data" or not row.get("en"):
                    continue
                box = textfit.box_of(file.stem, i, row)
                parts = textfit.split(file.stem, i, lines(row["jp"]), lines(row["en"]), box)
                for j, (group, jp, en) in enumerate(parts):
                    key = row["id"] + (f"#{j+1}" if j else "")
                    out.write("\t".join((key, group, r"\n".join(jp), r"\n".join(en))) + "\n")


def main():
    shots = [line.split("\t")[3] for line in BOXES.read_text(encoding="utf-8").splitlines()[1:]]
    if not all((ROOT / shot).is_file() for shot in shots):
        print("boxes: skipped, no phase-5 shots (python -X utf8 tools/marker_check.py)")
        return 0
    export(OUT)
    return subprocess.run([sys.executable, "-X", "utf8", Path(SCRIPTS) / "boxes.py", OUT, BOXES], cwd=ROOT,
                          stdin=subprocess.DEVNULL).returncode


if __name__ == "__main__":
    sys.exit(main())
