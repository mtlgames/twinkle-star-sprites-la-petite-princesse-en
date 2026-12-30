"""Verify the marker disc, cold boot proofs, printable glyphs and box widths."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

from PIL import Image

from build import ROOT, build
from markers import LIMITS, FORMAT, expand, groups, scripts
from marker_tour import OUT, evidence, tour
from skill import SCRIPTS

BOXES = ROOT/"docs/boxes.tsv"
EXPORT = OUT/"text.tsv"
CONTROL = re.compile(r"{(?:color|scale|speed)\d+}")
# IBM Plex Mono rendered by the QA fork, two rows from the boot dialog.
ASCII_INK = "d4ca5410d9d38471e1009997f8b368afebe12240fb599da3025a6764d48c2c84"


def lines(t):
    visible = CONTROL.sub("", t).replace("{br}", "\n").replace("<BR>", "\n")
    return [line.rstrip() for line in expand(visible).split("\n")]


def fields(name, i, row, text):
    """Split composite dialogs so choice labels get their own budget."""
    jp, en = lines(row["jp"]), lines(text)
    if name == "setup" and (i == 0 or 136 <= i <= 262):
        yield "caption", jp[:1], en[:1]
        choices = 0
        if jp[1] in ("OK", "中断"):
            choices = 1
        elif jp[0] in ("確認", "エラー"):
            choices = 2
        for j in range(1, choices+1):
            yield "answer", jp[j:j+1], en[j:j+1]
        yield "prompt", jp[1+choices:], en[1+choices:]
    elif name == "save_title":
        yield "icon", [jp[0][:13], jp[0][13:]], [text[:13], text[13:]]
    elif name == "mc_dialog" and i == 39:
        yield "tall", jp, en
    else:
        yield groups(name, i, row), jp, en


def export(target):
    budgets = {}
    for line in BOXES.read_text(encoding="utf8").splitlines()[1:]:
        key, wrap, limit, shot, note = line.split("\t")
        if key in budgets or not note or not shot:
            raise ValueError(line)
        budgets[key] = int(limit)
    if any(budgets.get(k) != n for k, n in LIMITS.items()):
        raise ValueError("marker and documented budgets disagree")
    used, count = set(), 0
    with target.open("w", encoding="utf8", newline="\n") as out:
        out.write("id\tgroup\tjp\ten\n")
        for name, rows, texts in scripts():
            for i, (row, text) in enumerate(zip(rows, texts, strict=True)):
                if text is None:
                    continue
                count += 1
                if FORMAT.findall(row["jp"]) != FORMAT.findall(text):
                    raise ValueError(f"substitution changed: {row['id']}")
                for j, (group, jp, en) in enumerate(fields(name, i, row, text)):
                    used.add(group)
                    key = row["id"] + (f"#{j+1}" if j else "")
                    limit = 13 if group == "icon" else budgets[group]
                    if not en or any(len(line) > limit for line in en):
                        raise ValueError(f"{key} exceeds {group} ({limit}): {en}")
                    out.write("\t".join((key, group, r"\n".join(jp), r"\n".join(en))) + "\n")
    if count != 1888 or used != budgets.keys():
        raise ValueError(f"{count} candidates, group mismatch: {used ^ budgets.keys()}")
    print(f"Exported {count} marker records across {len(used)} groups", flush=True)


def current():
    try:
        saved = json.loads((OUT/"evidence.json").read_text(encoding="utf8"))
        return evidence() == saved
    except (FileNotFoundError, json.JSONDecodeError):
        return False


def check():
    with Image.open(OUT/"ascii/final.png") as image:
        pixels = image.convert("RGB").crop((94, 179, 545, 223)).tobytes()
        if hashlib.sha256(pixels).hexdigest() != ASCII_INK:
            raise ValueError("inspect the two printable ASCII rows in the boot dialog")
    for name, token in (("speech", "32_158:5"), ("epilogue", "87_158:86"),
                        ("credits", "88_158:87"), ("win", "124_158:4"),
                        ("tall", "43_158:39"), ("status", "46_158:6"),
                        ("error", "46_158:12"), ("icon", "LoadExecPS2 browser")):
        if token not in (OUT/name/"log.txt").read_text(encoding="utf8"):
            raise ValueError(f"{name}: expected {token}")
    # The yellow title is drawn by the PS2 browser, not by the game.
    for shot, rect in (("f002290", (400, 59, 630, 118)), ("final", (260, 100, 540, 180))):
        with Image.open(OUT/f"icon/{shot}.png") as im:
            area = im.convert("RGB").crop(rect)
            colors = area.getcolors(area.width * area.height)
            if sum(n for n, (r, g, b) in colors if r > 160 and g > 150 and b < 90) < 500:
                raise ValueError("missing BIOS save title")
    subprocess.run([sys.executable, "-X", "utf8", Path(SCRIPTS)/"boxes.py", EXPORT, BOXES],
                   cwd=ROOT, check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh", action="store_true", help="rebuild and retake all shots")
    args = ap.parse_args()
    OUT.mkdir(exist_ok=True, parents=True)
    export(EXPORT)
    if args.refresh:
        for stamp in OUT.glob("*/verified.json"):
            stamp.unlink()
    if args.refresh or not current():
        build(marker=True)
        tour()
    check()
