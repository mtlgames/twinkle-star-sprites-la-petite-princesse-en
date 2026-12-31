"""Generate fixed-cell width probes for the marker disc; insert.py writes them into the DVD."""
import json
import re

from build import ROOT
from insert import encode, text_patches

# Width in native half-width steps, including font scaling where applicable.
LIMITS = {"speech": 49, "epilogue": 46, "ending": 36, "win": 32,
          "prologue": 60, "credit": 29, "job": 36, "thanks": 45, "publisher": 46,
          "card": 55, "dnas": 54, "legal": 66, "lobby": 36, "help": 44,
          "status": 24, "cancel": 34, "cancelled": 30, "offline": 40, "number": 12,
          "setup": 32, "menu": 27, "button": 7, "ticker": 68,
          "browser": 38, "choice": 12, "icon": 26}
SAMPLE = " The quick brown fox jumps over the lazy dog.  1234567890"
TORTURE = "".join(map(chr, range(32, 127))) + "  A"
FORMAT = re.compile(r"%[ds]|<[A-Z_]+ +>")
DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def groups(name, i, row):
    if name.startswith("story_"):
        return "speech"
    if name.startswith("ending_"):
        return "ending"
    if name == "true_ending":
        return "epilogue" if i >= 85 else "speech"
    if name == "credits":
        if i == 87:
            return "publisher"
        if i == 86:
            return "thanks"
        return "job" if "{scale12}" in row["jp"] else "credit"
    if name == "network":
        return {4: "status", 5: "legal", 6: "cancel", 7: "cancelled", 8: "offline",
                10: "number", 11: "number"}.get(i, "dnas")
    if name == "lobby":
        if row["prefix"]:
            return "help"
        return "lobby"
    if name == "setup":
        if 131 <= i <= 135:
            return "menu"
        if 124 <= i <= 130:
            return "ticker"
        return "button" if i >= 267 else "setup"
    if name == "browser":
        return "choice" if row["size"] <= 12 and "%" not in row["jp"] else "browser"
    if name == "utility":  # pages of the network browser, in its dialog's font
        return "icon" if row["id"] == "utility_icon" else "browser"
    return {"save_title": "icon", "mc_dialog": "card", "prologue": "prologue",
            "win_quote": "win"}[name]


def fill(tag, length):
    return (tag + SAMPLE * 3)[:length-1] + "W"


def expand(text):
    """Stress values in half-cells for the marker export."""
    def value(match):
        token = match[0]
        if token == "%d":
            return "-2147483648"
        if token == "%s":
            return "M"*16
        return "M"*24
    return FORMAT.sub(value, text)


def probe(name, i, row):
    group = groups(name, i, row)
    limit = LIMITS[group]
    tag = f"[{i:03}]"
    if "ptr" in row:
        lines = row["jp"].split("{br}")
        out = []
        for j, line in enumerate(lines):
            if not line.strip():
                out.append("")
                continue
            text = fill(tag, limit)
            if name == "mc_dialog" and i == 4 and j < 2:
                text = tag + TORTURE[j*50:(j+1)*50]
            out.append(text)
        scale = {"card": 12, "job": 12, "win": 12, "prologue": 12, "legal": 15}.get(group)
        if group == "thanks" and i == 86:
            scale = 12
        color = re.search(r"{color\d+}", row["jp"])
        prefix = (color[0] if color else "") + (f"{{scale{scale}}}" if scale else "")
        return prefix + "{br}".join(out)
    if name == "save_title":
        return "[00]ABCDEFGHW[00]abcdefghW"
    # Stable two-character local ID even for tiny button and INI fields.
    short = DIGITS[i//36] + DIGITS[i%36]
    available = row["size"] if name == "browser" else (
        (row["size"]+7)//8*8 - 1 - len(bytes.fromhex(row["prefix"])))
    sep = "<BR>" if name == "browser" else "\n"
    old = row["jp"].split(sep)
    parts = [short + "".join(FORMAT.findall(line)) if line else "" for line in old]
    spare = available - len(sep.join(parts))
    if spare < 0:
        raise ValueError(row["id"])
    for j, part in enumerate(parts):
        if not part:
            continue
        extra = len(expand(part)) - len(part)
        width = min(limit-extra, len(part) + spare//(len(parts)-j))
        if name == "setup" and len(old) > 1 and j < 3 and len(old[j]) <= 8:
            width = min(width, 8-extra)
        width = max(width, len(part))
        spare -= width - len(part)
        if width >= len(part) + 3:
            parts[j] = fill(f"[{part}]", width)
        elif width > len(part):
            parts[j] = part.ljust(width, "W")
    return sep.join(parts)


def scripts():
    for file in sorted((ROOT / "script").glob("*.json")):
        if file.stem == "utility":  # found in phase 8; no scene of the marker disc shows it
            continue
        rows = json.loads(file.read_text(encoding="utf8"))
        texts = [None if r["status"] == "data" else probe(file.stem, i, r)
                 for i, r in enumerate(rows)]
        if any(texts):
            yield file.stem, rows, texts


def marker_patches(iso, disc, pool):
    return text_patches(iso, disc, pool, scripts(), draw=False)
