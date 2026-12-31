"""Measured box limits per script row, shared by tools/batches.py (lint) and the build.

`box_of(name, i, row)` names the box, `BOXES` its limits. type_26 widths are pixels: the renderer advances
int(20 * scale) // 2 per half-width letter, and a scale code stays in force across line breaks
(docs/re/markers.md). System-font boxes count characters. Byte limits come from the row's own storage."""
import re

from markers import groups

# Engine scale table at SLPS 0x2413F8, indexed by {scaleN}.
SCALES = (1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 2.0, .9, .85, .8, .75, .7, .65, .6, .55, .5)
# int() on the engine's 32-bit floats, not on Python's doubles: read off the table, see tests/test_textfit.py.
ADVANCE = (10, 11, 12, 12, 13, 15, 16, 17, 17, 18, 20, 8, 8, 8, 7, 6, 6, 6, 5, 5)

# box: (line limit, rows). Pixels for type_26 boxes, characters for the rest (docs/boxes.tsv).
PIXELS = {"speech": (490, 3), "epilogue": (460, 6), "ending": (360, 4), "win": (256, 3), "prologue": (480, 1),
          "credit": (290, 1), "job": (288, 1), "thanks": (360, 8), "publisher": (460, 1), "card": (440, 6),
          "tall": (440, 7), "status": (240, 1), "legal": (396, 1), "cancel": (340, 1), "cancelled": (300, 1),
          "offline": (400, 2), "number": (120, 1), "dnas": (540, 2)}
CHARS = {"lobby": (36, 1), "help": (44, 3), "setup": (32, 1), "menu": (27, 1), "button": (7, 1), "ticker": (400, 1),
         "prompt": (32, 6), "browser": (38, 9), "choice": (12, 1), "icon": (13, 2)}
# Short NetFront rows that are no button: titles of windows (0167, 01f3, 0581, 1913, 1ab5), a status line (105f) and
# names in the settings table (3e43, 7a19). They share the window measured for "browser", which widens with its text
# (docs/re/markers.md); 12 letters is the room of two buttons side by side.
NETFRONT_LABELS = {f"browser_{k}" for k in ("0167", "01f3", "0581", "1913", "1ab5", "105f", "3e43", "7a19")}
# Roles of the setup utility's rows (zero-based), from the NTGUI2.ELF code that draws them; the string table there is
# read with get_string(index) at 0x132DD8, where index = pointer slot + 2. SETUP_PROMPTS are the modal dialogs.
# SETUP_TICKER is every row that reaches the scrolling line (draw call 0x124A88), either directly or through the
# buffers it reads; 124-130 get there through markers.groups(). Every other row is a static line of its box.
SETUP_PROMPTS = frozenset({0, *range(136, 263)})
SETUP_TICKER = frozenset({1, 4, 5, 6, 36, 37, 38, 41, 57, 58, 64, 71, 72, 88, 89, 90, 96, 97, 102, 109, 110, 111})
# Rows whose leading blank in the Japanese is a slip, not a layout: it would indent one line of a left-aligned block.
STRAY_PADS = frozenset({"lobby_02f2b8"})
BREAK = re.compile(r"\{br\}|<BR>|\n")
KEY = re.compile(r"<[A-Z_]+ +>")
CODE = re.compile(r"\{([a-z]+)(\d*)\}")


def box_of(name, i, row):
    box = groups(name, i, row)
    if box == "card" and len(BREAK.split(row["jp"].rstrip("{br}"))) > 6:
        return "tall"
    if row["id"] in NETFRONT_LABELS:
        return "browser"
    if name == "setup":
        if i in SETUP_PROMPTS:
            return "prompt"
        if i in SETUP_TICKER:
            return "ticker"
    return box


def split(name, i, jp, en, box):
    """(box, JP lines, English lines) for each part of a row: captions and answers have a budget of their own."""
    if name == "setup" and i in SETUP_PROMPTS:
        head = fields("\n".join(jp))
        yield "caption", jp[:1], en[:1]
        for j in range(1, head):
            yield "answer", jp[j:j+1], en[j:j+1]
        yield "prompt", jp[head:], en[head:]
    elif box == "icon":
        yield "icon", [jp[0][:13], jp[0][13:]], [en[0][:13], en[0][13:]]
    else:
        yield box, jp, en


def fields(jp):
    """Lines of a setup prompt that are not body text: caption, then its one or two answers."""
    parts = jp.split("\n")
    if len(parts[0]) > 8:  # a running text around a drawn value
        return 0
    if parts[1] in ("OK", "中断"):
        return 2
    return 3 if parts[0] == "確認" or parts[1] == "はい" else 1


def line_widths(text, box):
    """Drawn width of each line."""
    if box == "icon":  # icon.sys breaks the title after 13 letters, wherever that falls
        return [len(text[:13]) if text[12:13] in ("", " ") else 99, len(text[13:])]
    if box in CHARS:  # NetFront pads its substitution keys to 128 bytes; the drawn names are 24 letters at most
        return [len(line) for line in BREAK.split(KEY.sub("M" * 24, text))]
    if box == "number":  # the engine draws the code itself at x175, over the blanks in the brackets
        text = text.split("(")[0] + "("
    out, step = [0], 10
    pos = 0
    while pos < len(text):
        m = CODE.match(text, pos)
        if not m:
            out[-1] += step
            pos += 1
            continue
        if m[1] == "br":
            out.append(0)
        elif m[1] == "scale":
            step = ADVANCE[int(m[2])]
        pos = m.end()
    return out


def capacity(name, row):
    """Bytes the row's storage takes, or None where the build repacks (type_26 packs, MESSAGE.INI)."""
    if "ptr" in row or name in ("browser", "save_title") or row["id"] in ("utility_config", "utility_icon"):
        return None
    if name == "utility":  # part of a page: insert.py also adds up the parts
        return row["size"] + row["room"] - 1 - row["used"]
    return (row["size"] + 7) // 8 * 8 - 1 - len(bytes.fromhex(row["prefix"]))


def problems(name, box, row, text):
    limit, rows = (PIXELS.get(box) or CHARS[box])
    unit = "px" if box in PIXELS else "characters"
    widths = line_widths(text, box)
    if box == "ticker":  # one scrolling line; a break the Japanese already has stays
        rows = len(BREAK.split(row["jp"]))
    out = []
    if box == "prompt":
        head = fields(row["jp"])
        lines = text.split("\n")
        if len(lines) <= head:
            return [f"needs {head} heading/answer lines, then the message"]
        if over := [line for line in lines[:head] if len(line) > 8]:
            out.append(f"heading/answers over 8 characters: {over}")
        widths, rows = widths[head:], rows
    if max(widths) > limit:
        out.append(f"line of {max(widths)} {unit}, over the {limit} limit")
    while len(widths) > 1 and not widths[-1]:  # a trailing break draws nothing
        widths.pop()
    if len(widths) > rows:
        out.append(f"{len(widths)} lines, box holds {rows}")
    room = capacity(name, row)
    if room and len(text) > room:
        out.append(f"{len(text)} bytes, slot holds {room}")
    return out
