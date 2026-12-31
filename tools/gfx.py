"""English versions of the text drawn in textures: gfx/text.tsv -> patched 2D containers (tools/gstex.py).

    python -X utf8 tools/gfx.py draw [GROUP ..] [--out work/gfx/out]   patch the containers and draw before/after sheets
    python -X utf8 tools/gfx.py check                                  every row draws, fits and changes only its sprite
    python -X utf8 tools/gfx.py coverage                               every sprite is drawn by a row or in gfx/kept.tsv

Columns of gfx/text.tsv: group, where, style, text, jp.
where   LBA:SLOT[,SLOT|SLOT-SLOT]:SPRITE[@x,y,w,h]   a record of the container's sprite table, with the slots that hold
        its texels, and optionally only a part of it (relative to the sprite)
style   a name in STYLES, optionally with its colours (fill, then outlines): tag:#ffd297,#b54b46
text    | new line; [b]..[/] and [r]..[/] the blue and red of the tutorial
Every sprite of the table that shows the same picture gets the same text. The build calls patched(lba)."""
import argparse
import re
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import gstex

ROOT = Path(__file__).resolve().parents[1]
TABLE = ROOT / "gfx/text.tsv"
KEPT = ROOT / "gfx/kept.tsv"  # lba, slots, sprites that no row draws, and what they show: each seen by eye
WHOLE = set()  # no container kept wholesale; gallery sketches (1750563 slots 1-37, D11) are listed per slot in gfx/kept.tsv
ZOOM = 4
HARD = 11  # letters up to this size (px) are drawn without soft edges (an outline keeps its own)
TITAN, ROUND, THIN = "TitanOne-Regular.ttf", "MPLUSRounded1c-ExtraBold.ttf", "MPLUSRounded1c-Medium.ttf"
SERIF = "CrimsonText-SemiBold.ttf"
WHITE = (255, 255, 255)
MARKS = {"b": (160, 160, 255), "r": (255, 112, 112)}

# size: font size in px. rings: outline widths from the letter outwards. colours: fill, then one per ring ("-": a gap);
# "auto" takes them from the original text. paper: how the old text goes: "clear" (transparent), "rows" (each line filled from the
# paper left and right of the text), "flat" (filled with the most common colour), "near" (pixels in one of the text's
# colours filled from the art around them), "blue" (blue pixels made transparent: rank names beside their icon), or the
# paper's colour. framed: what touches the edge of the area is a frame and stays. frame: a sprite with the same frame,
# for a text that touches its own: the emptied frame of that sprite is the paper. squeeze: narrowest letters allowed. wide: letters stretched to this.
# wings: width of the ornaments at both ends, which move to the ends of the new text. head: the first line is drawn in
# this other style, on so many lines of pixels.
DEFAULT = dict(font=ROUND, size=16, rings=(), colours="auto", paper="clear", squeeze=0.72, wide=1.0, slant=0.0,
               pitch=1.15, align="c", wings=0, head=None, framed=False, frame=None, spaces=1, snap=False)
STYLES = {
    "badge": dict(font=TITAN, size=25, rings=(2.5,), paper="near", colours=("#fff9bd", "#35a59f")),
    "stage": dict(size=17, rings=(2,), slant=0.18, squeeze=0.66, wings=25),
    "banner": dict(size=26, rings=(2.6,), slant=0.18, squeeze=0.68, wings=50),
    "yesno": dict(font=TITAN, size=16, rings=(2.4,), wide=1.2),
    "slot": dict(font=TITAN, size=16, rings=(2.4,), wide=1.15),
    "join": dict(size=15, rings=(2,), pitch=1.15),
    "tiny": dict(font=THIN, size=11, pitch=0.98, squeeze=0.6),
    "ranktag": dict(font=THIN, size=11, pitch=0.98, squeeze=0.6, paper="blue", snap=True),
    "ranksmall": dict(font=None, face="DOTS", pitch=8, paper="blue"),
    "rankslim": dict(font=None, face="SLIM", pitch=8, paper="blue"),
    "tinypaper": dict(font=THIN, size=11, pitch=0.98, paper="rows"),
    "type": dict(size=12, paper="rows", align="l", squeeze=0.6),
    "epithet": dict(size=13, rings=(1.4, 1), squeeze=0.6),
    "plate": dict(font=TITAN, size=17, rings=(1.6, 1), squeeze=0.6, pitch=0.95, head=("epithet", 16),
                  colours=("#ffffff", "#eb63ac", "#ffffff")),
    # an epithet too long for the plate: thinner outlines and wider spaces keep its words apart
    "longepithet": dict(size=13, rings=(1.1, 0.8), squeeze=0.55, spaces=2),
    "longplate": dict(font=TITAN, size=17, rings=(1.6, 1), squeeze=0.6, pitch=0.95, head=("longepithet", 16),
                      colours=("#ffffff", "#eb63ac", "#ffffff")),
    "tip":dict(size=13, align="l"),
    "option": dict(size=18, rings=(2.2,)),
    "key": dict(size=15, rings=(2,), squeeze=0.62, align="l"),
    "pause": dict(font=ROUND, size=24, rings=(3,), squeeze=0.7),
    "pausebig": dict(font=ROUND, size=32, rings=(3,), squeeze=0.7),
    "pausetiny": dict(size=12, rings=(1.6,)),
    "error": dict(size=16, rings=(2.6,), align="l", pitch=1.6),
    "lesson": dict(size=19, colours=("#ffffff",), align="l", pitch=1.4, squeeze=0.66),
    "tag": dict(size=17, rings=(1.6,), paper="flat", squeeze=0.6),
    "chu": dict(size=14, rings=(1.6,), squeeze=0.7),
    "card": dict(size=20),
    "button": dict(size=18, rings=(2,), paper="#fffde3", squeeze=0.62, framed=True),
    "room button": dict(size=18, rings=(2,), paper="#fffde3", squeeze=0.62, colours=("#ffd5e7", "#b7553e")),
    "land button": dict(size=18, rings=(2,), paper="#fffde3", squeeze=0.62, colours=("#c7eef6", "#845898"), frame=130),
    "buttonnote": dict(size=14, rings=(1.5,), paper="#fffde3", squeeze=0.62, colours=("#a6fee0", "#3c5a9a")),
    "small": dict(size=15, rings=(1.8,), paper="flat", squeeze=0.62),
    "room": dict(size=26, rings=(3.4, 1.8, 1.6), colours=("#ebffff", "#357ba7", "-", "#357ba7")),
    "keycap": dict(size=11, rings=(1.4,), paper="flat", squeeze=0.7),
    "rank": dict(size=19, rings=(2.2,), squeeze=0.78),
    "verdict": dict(size=27, rings=(2.6,), squeeze=0.7),
    "verdictline": dict(size=17, rings=(2.2,), squeeze=0.62),
    "shock": dict(font=TITAN, size=30, rings=(4,), wide=1.25, colours=("#ffff00", "#4bbeff")),
    "oracle": dict(size=27, font=SERIF, squeeze=0.7, colours=("#ffffff",)),
    "theend": dict(size=36, colours=("#ffffff",)),
    "modetext": dict(size=17, font=THIN, align="l", pitch=1.1, colours=("#2a2c2d",)),
    "modenote": dict(size=15, font=THIN, align="l", pitch=1.2, squeeze=0.66, colours=("#2a2c2d",)),
    "netfile": dict(size=17, rings=(2,), paper="near", align="l", colours=("#ffffff", "#9b1f24")),
    "legal": dict(font=THIN, size=16, colours=("#000000",), paper="rows", align="l", pitch=1.15, squeeze=0.8),
    "gallery": dict(font=THIN, size=16, colours=("#ffffff",), slant=0.18, squeeze=0.7),
}


@cache
def font(name, size):
    return ImageFont.truetype(ROOT / "fonts" / name, size)


def rows(groups=()):
    out = []
    for n, line in enumerate(TABLE.read_text(encoding="utf-8").splitlines()[1:], 2):
        if not line.strip():
            continue
        cells = line.split("\t")
        assert len(cells) == 5, f"text.tsv:{n}: {len(cells)} columns, not 5"
        group, where, style, text, jp = cells
        m = re.fullmatch(r"(\d+):([\d,-]+):(\d+)(?:@(\d+),(\d+),(\d+),(\d+))?", where)
        assert m, f"text.tsv:{n}: {where!r}"
        slots = []
        for part in m[2].split(","):
            ends = [int(v) for v in part.split("-")]
            slots += range(ends[0], ends[-1] + 1)
        assert style.partition(":")[0] in STYLES, f"text.tsv:{n}: no style {style}"
        if not groups or group in groups:
            out.append(dict(line=n, group=group, lba=int(m[1]), slots=slots, sprite=int(m[3]),
                            part=tuple(map(int, m.groups()[3:])) if m[4] else None, style=style, text=text, jp=jp))
    return out


def depth(mask):
    """Distance of each set pixel from the edge, in steps."""
    out, cur = np.zeros(mask.shape, int), mask.copy()
    while cur.any():
        out += cur
        p = np.pad(cur, 1)
        cur = cur & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]
    return out


def heal(pixels, hole):
    """The picture with the hole filled inwards from its edge."""
    out, known = pixels.astype(float), ~hole
    while not known.all():
        total, count = np.zeros_like(out), np.zeros(known.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            k = np.pad(known, 1)[1 + dy:, 1 + dx:][:known.shape[0], :known.shape[1]]
            p = np.pad(out, ((1, 1), (1, 1), (0, 0)))[1 + dy:, 1 + dx:][:known.shape[0], :known.shape[1]]
            total += p * k[..., None]
            count += k
        new = ~known & (count > 0)
        if not new.any():
            break
        out[new] = total[new] / count[new][:, None]
        known |= new
    return out.round().astype(np.uint8)


def ink(pixels, paper, colours, framed=False):
    """(mask of the old text, the paper behind it)."""
    if paper == "clear":
        return pixels[..., 3] > 100, np.zeros_like(pixels)
    if paper == "blue":
        mask = (pixels[..., 3] > 0) & (pixels[..., 2] > pixels[..., 0].astype(int) + 5)
        icon = (pixels[..., 3] > 0) & (pixels[..., 0] > pixels[..., 2].astype(int) + 30)
        mask |= (pixels[..., 3] > 0) & (pixels[..., 3] < 100) & grow(mask, 1.5) & ~grow(icon, 1.5)  # faint grey edges
        return mask, np.where(mask[..., None], 0, pixels).astype(np.uint8)
    if paper == "flat" or paper.startswith("#"):
        back = (*bytes.fromhex(paper[1:]), 255) if paper != "flat" else Counter(
            map(tuple, pixels.reshape(-1, 4).tolist())).most_common(1)[0][0]
        mask = np.abs(pixels.astype(int) - back).max(2) > 40
        frame = np.zeros_like(mask)
        if framed:  # what touches the edge of the area is the button's frame, not text
            frame[[0, -1]] = frame[:, [0, -1]] = True
        frame &= mask
        while True:
            p = np.pad(frame, 1)
            more = mask & (frame | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:])
            if (more == frame).all():
                break
            frame = more
        own = np.full_like(pixels, back)
        own[frame] = pixels[frame]
        return mask & ~frame, own
    if paper == "near":
        near = [np.abs(pixels[..., :3].astype(int) - c).max(2) < 42 for c in colours]
        edge = grow(near[1], 2)
        mask = edge | near[0] & grow(near[1], 7)
        hole = grow(mask, 1.5)
        main = Counter(map(tuple, pixels[~hole].tolist())).most_common(1)[0][0]
        odd = np.abs(pixels.astype(int) - main).max(2) > 70  # lines and rings don't spread into the hole
        return mask, np.where(hole[..., None], heal(pixels, hole | odd), pixels)
    left, right = pixels[:, :2].mean(1), pixels[:, -2:].mean(1)
    t = np.linspace(0, 1, pixels.shape[1])[None, :, None]
    back = (left[:, None] * (1 - t) + right[:, None] * t).round().astype(np.uint8)
    return np.abs(pixels.astype(int) - back).max(2) > 40, back


def tones(pixels, mask, rings):
    """Colours of the old text: the letter's, then the outline's (its one outline stands for every ring)."""
    d = depth(mask)
    colour = lambda where: Counter(map(tuple, pixels[where][:, :3].tolist())).most_common(1)[0][0]
    if not rings:
        return [colour(d >= max(1, d.max() - 1) if d.max() < 3 else d >= 2)]
    edge = colour((d == 1) | (d == 2)) if len(rings) == 1 else colour(d == 1)
    inside = d >= 3
    far = inside & (np.abs(pixels[..., :3].astype(int) - edge).max(2) > 50)
    fill = colour(far if far.any() else inside if inside.any() else d >= 1)
    if len(rings) == 1:
        return [fill, edge]
    middle = (d >= 3) & (d <= 5) & (np.abs(pixels[..., :3].astype(int) - fill).max(2) > 50)
    return [fill, colour(middle) if middle.any() else edge, edge]


def grow(mask, radius):
    """The mask widened by a round brush."""
    out = mask.copy()
    pad = int(np.ceil(radius))
    big = np.pad(mask, pad)
    for part in (1.0, 0.55):
        for a in np.linspace(0, 2 * np.pi, 40, endpoint=False):
            dx, dy = round(np.cos(a) * radius * part), round(np.sin(a) * radius * part)
            out |= big[pad + dy:pad + dy + mask.shape[0], pad + dx:pad + dx + mask.shape[1]]
    return out


def letters(line, style, size, stretch):
    """(mask, colour index per column block) of one line at ZOOM: [(mask, mark)], all of one shape."""
    f = font(style["font"], round(size * ZOOM))
    parts, mark = [], ""
    for bit in re.split(r"(\[/?[br]?\])", line):
        if re.fullmatch(r"\[/?[br]?\]", bit):
            mark = bit.strip("[]/")
        elif bit:
            parts.append((bit, mark))
    top, bottom = round(size * ZOOM * 1.1), round(size * ZOOM * 0.45)
    total = sum(f.getlength(t) for t, _ in parts)
    width = max(1, round(total)) + 8
    out, x = [], 4
    for text, mark in parts:
        im = Image.new("L", (width, top + bottom))
        ImageDraw.Draw(im).text((x, top), text, font=f, fill=255, anchor="ls")
        x += f.getlength(text)
        lean = round(style["slant"] * (top + bottom))
        if lean:
            im = im.transform((width + lean, im.height), Image.Transform.AFFINE,
                              (1, style["slant"], -style["slant"] * top, 0, 1, 0), Image.Resampling.BICUBIC)
        im = im.resize((max(1, round(im.width * stretch)), im.height), Image.Resampling.LANCZOS)
        out.append((np.array(im) > 127, mark))
    return out, top


def cap(style, size):
    """Height of a capital in px."""
    box = font(style["font"], round(size * ZOOM)).getbbox("H", anchor="ls")
    return -box[1] / ZOOM


# Letters of the styles "ranksmall" and "rankslim", set by hand: no outline font stays clear where a word of seven has
# 33 pixels and two lines have 17 rows. Rows from the top of a capital down, the seventh stands on the baseline.
DOTS = {
    "E": "### #.. #.. ##. #.. #.. ###",
    "G": ".### #... #... #.## #..# #..# .###",
    "K": "#..# #..# #.#. ##.. #.#. #..# #..#",
    "M": "#...# ##.## #.#.# #.#.# #...# #...# #...#",
    "R": "###. #..# #..# ###. #.#. #..# #..#",
    "S": ".### #... #... .##. ...# ...# ###.",
    "a": ".... .... .##. ...# .### #..# .###",
    "d": "...# ...# .### #..# #..# #..# .###",
    "e": ".... .... .##. #..# #### #... .###",
    "g": ".... .... .### #..# #..# #..# .### ...# .##.",
    "i": "# . # # # # #",
    "l": "# # # # # # #",
    "m": "..... ..... ####. #.#.# #.#.# #.#.# #.#.#",
    "n": ".... .... ###. #..# #..# #..# #..#",
    "o": ".... .... .##. #..# #..# #..# .##.",
    "p": ".... .... ###. #..# #..# #..# ###. #... #...",
    "r": "... ... #.# ##. #.. #.. #..",
    "s": "... ... .## #.. .#. ..# ##.",
    "t": ".#. .#. ### .#. .#. .#. .##",
}
SLIM = DOTS | {
    "S": ".## #.. #.. .#. ..# ..# ##.",
    "a": "... ... ##. ..# .## #.# .##",
    "e": "... ... .#. #.# ### #.. .##",
    "n": "... ... ##. #.# #.# #.# #.#",
    "p": "... ... ##. #.# #.# #.# ##. #.. #..",
    "u": "... ... #.# #.# #.# #.# .##",
    "v": "... ... #.# #.# #.# #.# .#.",
}


def dots(text, style, area, box, colour):
    """draw() for hand-set letters: no scaling, a column between letters."""
    w, h = area
    out = np.zeros((h, w, 4))
    lines = text.split("|")
    block = 7 + style["pitch"] * (len(lines) - 1)
    y = round((box[1] + box[3] - block) / 2) + (len(lines) > 1)  # two lines: a row clear of the "0%" above
    for n, line in enumerate(lines):
        glyphs = [(SLIM if style["face"] == "SLIM" else DOTS)[c].split() for c in line]
        wide = sum(len(g[0]) + 1 for g in glyphs) - 1
        if wide > w or y + block > h:
            raise ValueError(f"needs {wide} px, room {w}x{h}")
        x = max(min(round((box[0] + box[2] - wide) / 2), w - wide - 2), 0)  # the icon starts where the area ends
        for g in glyphs:
            for dy, bits in enumerate(g):
                for dx, bit in enumerate(bits):
                    if bit == "#":
                        out[y + n * style["pitch"] + dy, x + dx] = (*colour, 255)
            x += len(g[0]) + 1
    return out


def draw(text, style, area, box, colours):
    """RGBA of the text alone. box: middle or left edge of the old text, (x0, y0, x1, y1). Raises ValueError if the
    text can't fit."""
    if style["font"] is None:
        return dots(text, style, area, box, colours[0])
    w, h = area
    rim = sum(style["rings"])
    lines = text.split("|")
    if style["font"] == TITAN:  # its space is very narrow
        lines = [t.replace(" ", "  ") for t in lines]
    lines = [t.replace(" ", " " * style["spaces"]) for t in lines]
    for size in (style["size"] * k for k in (1, 0.94, 0.88, 0.82)):
        f = font(style["font"], round(size * ZOOM))
        longest = max(f.getlength(re.sub(r"\[/?[br]?\]", "", t)) for t in lines) / ZOOM + style["slant"] * size
        room = w - 2 * rim - 1 - (box[0] if style["align"] == "l" else 0)
        stretch = min(style["wide"], room / longest)
        high, pitch = cap(style, size), style["pitch"] * size
        block = high + pitch * (len(lines) - 1)
        if stretch >= style["squeeze"] - 1e-6 and block + 2 * rim <= h + 1:
            break
    else:
        raise ValueError(f"needs {longest * style['squeeze']:.0f}x{block + 2 * rim:.0f} px at the smallest, "
                         f"room {room:.0f}x{h}")
    y = (box[1] + box[3]) / 2 - block / 2
    drop = 0.2 * size if set("gjpqy") & set(lines[-1]) else 0
    y = min(max(y, rim), max(rim, h - rim - block - drop))
    if style["align"] == "l" and len(lines) > 1:  # paragraphs start where the old one did
        y = min(max(box[1] + rim, rim), max(rim, h - rim - block))
    layers = [np.zeros((h * ZOOM, w * ZOOM), bool) for _ in range(len(style["rings"]) + 1)]
    marks = {m: layers[0].copy() for m in MARKS}
    for n, line in enumerate(lines):
        parts, top = letters(line, style, size, stretch)
        if not parts:
            continue
        shape = np.any([p for p, _ in parts], 0)
        cols = np.flatnonzero(shape.any(0))
        if style["align"] == "l":
            x = round((box[0] + rim) * ZOOM) - cols[0]
        else:
            middle = (box[0] + box[2]) / 2 * ZOOM
            half = (cols[-1] - cols[0]) / 2
            middle = min(max(middle, half + (rim + 0.5) * ZOOM), w * ZOOM - half - (rim + 0.5) * ZOOM)
            x = round(middle - (cols[0] + cols[-1]) / 2)
            if style["snap"]:  # the first stem starts on a pixel, so equal letters get equal weight on every tag
                x = round((x + cols[0]) / ZOOM) * ZOOM - cols[0]
        base = round((y + high + pitch * n) * ZOOM)
        for part, mark in parts:
            for target in (layers[0], *([marks[mark]] if mark else [])):
                _stamp(target, part, x, base - top)
    reach = 0
    for k, ring in enumerate(style["rings"], 1):
        reach += ring
        layers[k] = grow(layers[0], reach * ZOOM)
    out = np.zeros((h, w, 4))
    for mask, colour in [*zip(layers[::-1], colours[::-1]), *((marks[m], c) for m, c in MARKS.items())]:
        a = mask.reshape(h, ZOOM, w, ZOOM).mean((1, 3))[..., None]
        if size <= HARD and not style["rings"]:  # soft edges would leave no solid pixel in strokes this thin
            a = (a >= 0.4).astype(float)
        elif style["size"] <= HARD and mask is layers[0]:  # an outlined letter: solid strokes, its outline stays soft
            a = (a >= 0.5).astype(float)
        out[..., :3] = np.array(colour or (0, 0, 0)) * a + out[..., :3] * (1 - a)
        out[..., 3:] = (255 * a if colour else 0) + out[..., 3:] * (1 - a)
    return out  # colour premultiplied by alpha


def _stamp(target, part, x, y):
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + part.shape[1], target.shape[1]), min(y + part.shape[0], target.shape[0])
    if x1 > x0 and y1 > y0:
        target[y0:y1, x0:x1] |= part[y0 - y:y1 - y, x0 - x:x1 - x]


def nearest(image, palette):
    """Palette index of each pixel; image is premultiplied RGBA floats."""
    own = palette.astype(float)
    own[:, :3] *= own[:, 3:] / 255
    flat, back = np.unique(image.reshape(-1, 4).round().astype(int), axis=0, return_inverse=True)
    best = np.concatenate([np.argmin(((flat[i:i + 512, None] - own[None]) ** 2 * [1, 1, 1, 1.5]).sum(2), 1)
                           for i in range(0, len(flat), 512)])
    return best[back.ravel()].reshape(image.shape[:2])


class Sheet:
    """One container being patched."""

    def __init__(self, lba, data=None):
        self.box = gstex.Container(lba, data)
        self.table = next(self.box.sprites(i) for i in self.box.spans if self.box.layout(i))
        self.slots, self.first, self.edits = {}, {}, {}

    def slot(self, i):
        if i not in self.slots:
            self.slots[i], self.first[i] = self.box.slot(i), self.box.slot(i)
        return self.slots[i]

    def twins(self, i, sprite):
        """Sprites of the table that show the same original picture from slot i, this one first."""
        slot, first = self.slot(i), self.first[i]
        want = view(first, sprite, sprite)
        out, seen = [sprite], {(sprite.x, sprite.y)}
        for s in self.table:
            if ((s.tbp, s.tbw, s.psm, s.w, s.h) == (sprite.tbp, sprite.tbw, sprite.psm, sprite.w, sprite.h)
                    and (s.x, s.y) not in seen and slot.covers(s.cbp) and s.cbp == sprite.cbp
                    and np.array_equal(view(first, s, s), want)):
                out.append(s)
                seen.add((s.x, s.y))
        return out

    def redraw(self, row):
        """Draw one row; returns [(before, after)] pictures of the sprite, one per slot."""
        name, _, own = row["style"].partition(":")
        style = DEFAULT | STYLES[name] | ({"colours": own.split(",")} if own else {})
        sprite, shots = self.table[row["sprite"]], []
        px, py, w, h = row["part"] or (0, 0, sprite.w, sprite.h)
        assert px + w <= sprite.w and py + h <= sprite.h, "part outside the sprite"
        for i in row["slots"]:
            slot = self.slot(i)
            before = view(self.first[i], sprite, sprite)[:sprite.h, :sprite.w]
            old = before[py:py + h, px:px + w]
            given = [tuple(bytes.fromhex(c[1:])) or None for c in style["colours"]] if style["colours"] != "auto" else None
            if style["frame"] is None:
                mask, paper = ink(old, style["paper"], given, style["framed"])
            else:
                other = self.table[style["frame"]]
                same = view(self.first[i], other, other)[py:py + h, px:px + w]
                paper = ink(same, style["paper"], given, True)[1]
                mask = np.abs(old.astype(int) - paper).max(2) > 40
            if not mask.any():
                raise ValueError(f"no old text found in slot {i}")
            image = self.letters(row["text"], style, old, mask, given)
            back = paper.astype(float)
            back[..., :3] *= back[..., 3:] / 255
            final = image + back * (1 - image[..., 3:] / 255)
            for s in self.twins(i, sprite):
                new = nearest(final, slot.palette(s.cbp, s.psm))
                if style["paper"] != "clear":  # keep the paper's own texels where nothing is drawn or erased
                    now = slot.indices(s.tbp, s.tbw, s.psm, s.x + s.w, s.y + s.h)[s.y + py:, s.x + px:][:h, :w]
                    same = (final.round() == old).all(2) & ~(image[..., 3] > 0)
                    new = np.where((grow(mask, 2) | (image[..., 3] > 0)) & ~same, new, now)
                slot.put(s.tbp, s.tbw, s.psm, s.x + px, s.y + py, new)
                self.edits.setdefault(i, []).append((s.key[:3], s.x + px, s.y + py, w, h))
            shots.append((before, view(slot, sprite, sprite)[:sprite.h, :sprite.w]))
        return shots

    @staticmethod
    def letters(text, style, old, mask, colours):
        """The new text on the area of the old one, premultiplied RGBA."""
        h, w = mask.shape
        if not text:
            return np.zeros((h, w, 4))
        ys, xs = np.flatnonzero(mask.any(1)), np.flatnonzero(mask.any(0))
        box = xs[0], ys[0], xs[-1] + 1, ys[-1] + 1
        if style["head"]:
            name, high = style["head"]
            top = min(ys[0], h - high - 34)
            head = DEFAULT | STYLES[name]
            first, rest = text.split("|", 1)
            out = np.zeros((h, w, 4))
            lower = draw(rest, style, (w, h - top - high), (0, 0, w, h - top - high if "|" in rest else 18), colours)
            out[top + high:] = lower
            upper = draw(first, head, (w, high), (0, 0, w, high), colours)
            out[top:top + high] = upper + out[top:top + high] * (1 - upper[..., 3:] / 255)
            return out
        wings = style["wings"]
        if not wings:
            return draw(text, style, (w, h), box, colours or tones(old, mask, style["rings"]))
        inner = mask.copy()
        inner[:, :box[0] + wings + 1] = inner[:, box[2] - wings - 1:] = False
        room = w - 2 * wings - 8
        words = draw(text, style, (room, h), (0, box[1], room, box[3]), tones(old, inner, style["rings"]))
        cols = np.flatnonzero(words[..., 3].any(0))
        words = words[:, cols[0]:cols[-1] + 1]
        parts = [old[:, box[0]:box[0] + wings], words, old[:, box[2] - wings:box[2]]]
        gap = min(5, (w - 2 * wings - words.shape[1]) // 2)
        out = np.zeros((h, w, 4))
        x = (w - 2 * wings - 2 * gap - words.shape[1]) // 2
        for part in parts:
            part = part.astype(float)
            if part is not words and part.shape[1] == wings:
                part[..., :3] *= part[..., 3:] / 255
            out[:, x:x + part.shape[1]] = part
            x += part.shape[1] + gap
        return out

    def strays(self):
        """Damage outside the edited areas: a palette that changed, or a sprite that changed without being edited."""
        out = []
        for i, edits in self.edits.items():
            old, new = self.first[i], self.slots[i]
            for key, sprites in self.box.fitting(i, old).items():
                if not np.array_equal(old.palette(key[3], key[2]), new.palette(key[3], key[2])):
                    out.append(f"slot {i}: palette {key[3]} changed")
                for s in sprites:
                    size = s.tbp, s.tbw, s.psm, s.x + s.w, s.y + s.h
                    changed = (old.indices(*size) != new.indices(*size))[s.y:, s.x:]
                    for k, x, y, w, h in edits:
                        if k == key[:3]:
                            changed[max(y - s.y, 0):max(y + h - s.y, 0), max(x - s.x, 0):max(x + w - s.x, 0)] = False
                    if changed.any():
                        out.append(f"slot {i}: {int(changed.sum())} texels changed outside the edits in {s}")
        return out

    def data(self):
        for slot in self.slots.values():
            slot.patch(self.box.data)
        return bytes(self.box.data)


def view(slot, sprite, area):
    pixels = slot.palette(sprite.cbp, sprite.psm)[
        slot.indices(sprite.tbp, sprite.tbw, sprite.psm, area.x + area.w, area.y + area.h)]
    return pixels[area.y:, area.x:]


def lbas():
    return sorted({r["lba"] for r in rows()} | set(ART))


def left(lba):
    """What no row draws: {slot: sprites} with their pictures in that slot, and {None: sprites} that no slot fits."""
    sheet = edited(lba)[0] if lba in lbas() else Sheet(lba)
    index = {}
    for k, s in enumerate(sheet.table):
        index.setdefault((s.key, s.x, s.y, s.w, s.h), []).append(k)
    out, seen = {}, set()
    for i in sheet.box.spans:
        if sheet.box.layout(i) or not sheet.box.slot(i):
            continue
        for key, sprites in sheet.box.fitting(i).items():
            for s in sprites:
                same = index.get((key, s.x, s.y, s.w, s.h), [])
                seen.update(same)
                drawn = any(k == key[:3] and x < s.x + s.w and s.x < x + w and y < s.y + s.h and s.y < y + h
                            for k, x, y, w, h in sheet.edits.get(i, ()))
                if not drawn:
                    out.setdefault(i, set()).update(same)
    out[None] = set(range(len(sheet.table))) - seen
    return {i: v for i, v in out.items() if v}


def spans(numbers):
    """1,2,3,7 -> "1-3,7"."""
    out = []
    for n in sorted(numbers):
        if out and out[-1][1] == n - 1:
            out[-1][1] = n
        else:
            out.append([n, n])
    return ",".join(str(a) if a == b else f"{a}-{b}" for a, b in out)


def ledger(lba):
    """The lines of gfx/kept.tsv for a container: slots that leave the same sprites undrawn share one."""
    if lba in WHOLE:
        return [f"{lba}\tall\tall"]
    same = {}
    for i, sprites in left(lba).items():
        same.setdefault(spans(sprites), []).append(i)
    return [f"{lba}\t{'-' if slots == [None] else spans(slots)}\t{sprites}"
            for sprites, slots in sorted(same.items(), key=lambda kv: (kv[1][0] is None, kv[1][0] or 0))]


def containers():
    """LBAs of every extracted file that is a 2D container with a sprite table."""
    out = []
    for path in sorted(gstex.FILES.glob("lba_*.bin")):
        head = path.read_bytes()
        first = int.from_bytes(head[:4], "little")
        tail = gstex.tail_table(head)
        if not tail and (first % 4 or not 4 <= first <= 1024 or first > len(head)):
            continue
        offsets = [0] if tail else [int.from_bytes(head[k:k + 4], "little") for k in range(0, first, 4)]
        if max(offsets) < len(head):
            box = gstex.Container(int(path.stem[4:]))
            if any(box.layout(i) for i in box.spans):
                out.append(box.lba)
    return out


def coverage():
    """Differences between gfx/kept.tsv and the sprites no row draws: each must be drawn or have been looked at."""
    lines = KEPT.read_text(encoding="utf-8").splitlines()[1:]
    kept = {line.rsplit("\t", 1)[0] for line in lines}
    with ProcessPoolExecutor(6) as pool:
        now = {line for lines in pool.map(ledger, containers()) for line in lines}
    return [f"not drawn and not in gfx/kept.tsv: {line}" for line in sorted(now - kept)] + \
           [f"in gfx/kept.tsv, but drawn or gone: {line}" for line in sorted(kept - now)]


def edited(lba, groups=(), data=None):
    """(the Sheet with its rows drawn, [(row, shots)], errors) of one container."""
    sheet, shots, errors = Sheet(lba, data), [], []
    for row in rows(groups):
        if row["lba"] != lba:
            continue
        try:
            shots.append((row, sheet.redraw(row)))
        except (ValueError, AssertionError) as e:
            errors.append(f"text.tsv:{row['line']}: {row['text']!r}: {e}")
    if lba in ART and (not groups or "logo" in groups):
        shots.append((dict(group="logo", line=0, text="logo"), ART[lba](sheet)))
    return sheet, shots, errors


def work(lba, groups=(), data=None):
    """(patched bytes, [(row, shots)], errors) of one container."""
    sheet, shots, errors = edited(lba, groups, data)
    return sheet.data(), shots, errors + [f"{lba} {s}" for s in sheet.strays()]


def title_logo(sheet):
    """The katakana title on its plate becomes "Twinkle Star / SPRITES", the heart of the N the dot of the i."""
    yellow, magenta, pink = (255, 226, 1), (222, 18, 114), (247, 185, 214)
    white, teal, blue, pale = (255, 255, 255), (54, 161, 192), (106, 206, 247), (209, 237, 247)
    sprite, slot = sheet.table[15], sheet.slot(1)
    before = view(sheet.first[1], sprite, sprite)[:sprite.h, :sprite.w]
    h, w = before.shape[:2]
    ys, xs = np.mgrid[0:h, 0:w]
    like = lambda c, t: (np.abs(before[..., :3].astype(int) - c).max(2) < t) & (before[..., 3] > 100)

    ribbon = grow(like((244, 154, 193), 12) & (ys > 112) & (xs > 235), 5) & (ys > 118 + (450 - xs) * 0.09)
    old = (like(yellow, 40) | like(magenta, 40)) & (ys < 142) & ~ribbon
    old |= grow(old, 6) & like(pink, 40) & (ys < 50)
    old = grow(old, 6) & ~ribbon
    edge = np.interp(xs, (44, 436), (24, 31))  # top edge of the plate, hidden behind the letters
    middle = (xs > 44) & (xs < 440)
    plate = before.astype(float)
    plate[old] = heal(before, old | ~(like(blue, 30) | like(pale, 30)))[old]
    near_blue = np.abs(plate[..., :3] - blue).sum(2) < np.abs(plate[..., :3] - pale).sum(2)
    for _ in range(12):  # smooth outlines for the stripes that continue under the old letters
        p = np.pad(near_blue, 4, mode="edge").astype(float)
        votes = sum(p[4 + dy:4 + dy + h, 4 + dx:4 + dx + w] for dy in range(-4, 5) for dx in range(-4, 5))
        near_blue = np.where(old, votes > 40, near_blue)
    plate[old & near_blue] = (*blue, 255)
    plate[old & ~near_blue] = (*pale, 255)
    for top, colour in ((8, white), (4, teal)):
        plate[middle & old & (ys < edge + top)] = (*colour, 255)
    plate[middle & (ys < edge)] = 0

    big = {name: np.zeros((h * ZOOM, w * ZOOM), bool) for name in ("letter", "heart")}

    def write(text, size, x, base, width, bounce):
        f = font(TITAN, round(size * ZOOM))
        gap = 5.5 * ZOOM
        stretch = (width * ZOOM - gap * (len(text) - 1)) / sum(f.getlength(c) for c in text)
        x *= ZOOM
        for n, c in enumerate(text):
            im = Image.new("L", (round(f.getlength(c)) + 40, round(size * ZOOM * 1.5)))
            ImageDraw.Draw(im).text((20, size * ZOOM * 1.1), "ı" if c == "i" else c, font=f, fill=255, anchor="ls")
            im = im.resize((round(im.width * stretch), im.height), Image.Resampling.LANCZOS)
            top = round((base + bounce[n % len(bounce)]) * ZOOM - size * ZOOM * 1.1)
            _stamp(big["letter"], np.array(im) > 127, round(x - 20 * stretch), top)
            if c == "i":
                r = size * 0.15 * ZOOM
                cx, cy = x + f.getlength(c) * stretch / 2, (base + bounce[n % len(bounce)] - size * 0.6) * ZOOM
                gy, gx = np.mgrid[0:h * ZOOM, 0:w * ZOOM]
                u, v = (gx - cx) / r, (cy - gy) / r
                big["heart"] |= (u * u + v * v - 1) ** 3 - u * u * v ** 3 < 0
            x += f.getlength(c) * stretch + gap
    write("Twinkle", 60, 62, 58, 217, (0, 1, 0, 0, 0, 1, 0))
    write("Star", 60, 298, 58, 132, (0, 1, 0, 1))
    write("SPRITES", 89, 42, 129, 398, (0, 1, 0, -1, 0, 0, 0))
    solid = big["letter"] | big["heart"]
    rings = {r: grow(solid, r * ZOOM) for r in (5, 9, 12.5)}
    out = plate.copy()
    out[..., :3] *= out[..., 3:] / 255
    for mask, colour in ((rings[12.5], teal), (rings[9], white), (rings[5], magenta), (big["letter"], yellow),
                         (big["heart"], pink)):
        a = mask.reshape(h, ZOOM, w, ZOOM).mean((1, 3))[..., None]
        if colour == teal:
            a = a * (ys < edge + 2)[..., None]  # on the plate the letters have no outer line
        out[..., :3] = np.array(colour) * a + out[..., :3] * (1 - a)
        out[..., 3:] = 255 * a + out[..., 3:] * (1 - a)
    kept = before.astype(float)
    kept[..., :3] *= kept[..., 3:] / 255
    out[ribbon] = kept[ribbon]
    out[ribbon & (ys < 141) & (xs < 400) & grow(like(magenta, 60), 1)] = (*white, 255)  # tips of the old letters
    now = slot.indices(sprite.tbp, sprite.tbw, sprite.psm, sprite.x + w, sprite.y + h)[sprite.y:, sprite.x:]
    new = np.where((np.abs(out - kept) < 1).all(2), now, nearest(out, slot.palette(sprite.cbp, sprite.psm)))
    slot.put(sprite.tbp, sprite.tbw, sprite.psm, sprite.x, sprite.y, new)
    sheet.edits[1] = [(sprite.key[:3], sprite.x, sprite.y, w, h)]
    return [(before, view(slot, sprite, sprite)[:h, :w])]


# Name plates of the battle display whose lettering ("VIERU", "RYEZ") disagrees with the glossary. Each is put together
# from columns of the original plates: (plate, first column, end). "C" is a G without its bar, " " a gap between words.
HUD = 1729510
HUD_PLATES = {"LOADRUN": 162, "TILL": 166, "TIME": 167, "YAN-YAN": 169, "GAO-GAO": 158, "VIERU": 168, "DO-EDDI": 156,
              "RYETAM": 163, "MIKOTO": 161, "DARKRUN": 155, "MARUU": 159, "MEMORY": 160, "FREESIA": 157, "RYEZ": 164,
              "SIERU": 165}  # sprite numbers in the order of the characters
_I, _GAP, _END_L, _END_AN = ("VIERU", 13, 18), ("LOADRUN", 12, 13), ("TILL", 26, 38), ("YAN-YAN", 47, 70)
HUD_NAMES = {
    "LOADRUN": ("LOAD RAN", [("LOADRUN", 0, 43), " ", ("LOADRUN", 42, 52), ("YAN-YAN", 46, 70)]),
    "YAN-YAN": ("YANYAN", [("YAN-YAN", 0, 33), ("YAN-YAN", 36, 70)]),
    "GAO-GAO": ("GAOGAO", [("GAO-GAO", 0, 33), ("GAO-GAO", 37, 71)]),
    "VIERU": ("VIEL", [("VIERU", 0, 27), _END_L]),
    "DO-EDDI": ("DO EDGE", [("DO-EDDI", 0, 24), " ", ("DO-EDDI", 27, 47), ("GAO-GAO", 3, 13), ("TIME", 29, 41)]),
    "RYETAM": ("RITAM", [("RYETAM", 0, 13), _I, _GAP, ("RYETAM", 32, 67)]),
    "DARKRUN": ("DARK RAN", [("DARKRUN", 0, 42), " ", ("DARKRUN", 41, 52), _END_AN]),
    "MARUU": ("MARU", [("MARUU", 0, 33), ("VIERU", 36, 51)]),
    "RYEZ": ("LIZ", [("LOADRUN", 0, 13), _I, _GAP, ("RYEZ", 32, 44)]),
    "SIERU": ("CIEL", ["C", ("VIERU", 13, 27), _END_L]),
}


def hud_names(sheet):
    slot, first, shots = sheet.slot(2), sheet.first[2], []
    old = {}
    for name, number in HUD_PLATES.items():
        s = sheet.table[number]
        old[name] = view(first, s, s)[:s.h, :s.w]
    letter_c = old["GAO-GAO"][:, :13].copy()
    letter_c[[6, 7, 8, 9]] = letter_c[[5, 5, 4, 3]]
    space = old["DO-EDDI"][:, 24:27].copy()
    space[5:10], space[10] = space[4], space[2]
    for name, (_, parts) in HUD_NAMES.items():
        s = sheet.table[HUD_PLATES[name]]
        new = np.concatenate([space if p == " " else letter_c if p == "C" else old[p[0]][:, p[1]:p[2]] for p in parts], 1)
        plate = np.zeros((s.h, s.w, 4))
        plate[:, :new.shape[1]] = new
        plate[..., :3] *= plate[..., 3:] / 255
        slot.put(s.tbp, s.tbw, s.psm, s.x, s.y, nearest(plate, slot.palette(s.cbp, s.psm)))
        sheet.edits.setdefault(2, []).append((s.key[:3], s.x, s.y, s.w, s.h))
        shots.append((old[name], view(slot, s, s)[:s.h, :s.w]))
    return shots


def hud_shifts(old):
    """The pixels each character's plate moves right on player 2's side (a byte each at 0x00440AE8, ovl_3), so that all
    end at one place: the original bytes, plus what each name lost in width."""
    sheet = edited(HUD)[0]

    def end(slot, s):
        return int(np.flatnonzero((view(slot, s, s)[:s.h, :s.w, 3] > 0).any(0))[-1])
    return bytes(shift + end(sheet.first[2], s) - end(sheet.slots[2], s)
                 for shift, s in zip(old, (sheet.table[n] for n in HUD_PLATES.values()), strict=True))


ART = {1715655: title_logo, HUD: hud_names}  # containers with hand-made pictures: {lba: function(sheet) -> shots}


def patched(lba, data=None):
    """The container's English bytes, for the build; `data`: its original bytes (default: the extracted file)."""
    data, _, errors = work(lba, data=data)
    if errors:
        raise ValueError("\n".join(errors))
    return data


def sheets(lba, groups, out):
    """Before/after pictures of every edited sprite, labelled with its table lines, in pages: GROUP_LBA_N.png."""
    _, shots, errors = work(lba, groups)
    sprites = {}  # an area at a time was drawn: keep the first picture before and the last after
    for row, pairs in shots:
        for n, (before, after) in enumerate(pairs):
            key = row["group"], (row.get("slots") or range(1, len(pairs) + 1))[n], row.get("sprite")
            lines, first, _ = sprites.get(key, ([], before, None))
            sprites[key] = [*lines, str(row["line"])], first, after
    by_group, seen = {}, set()
    for (group, _, _), (lines, a, b) in sprites.items():
        mark = a.tobytes(), b.tobytes()
        if mark not in seen:
            seen.add(mark)
            by_group.setdefault(group, []).append((",".join(lines), a, b))
    out.mkdir(parents=True, exist_ok=True)
    names, wide, high = [], 1300, 1000
    for group, items in by_group.items():
        pages, x, y, shelf = [[]], 0, 0, 0
        for label, a, b in items:
            zoom = 3 if a.shape[0] < 27 and a.shape[1] < 120 else 2 if a.shape[1] <= 300 and a.shape[0] < 110 else 1
            w, h = max(a.shape[1] * zoom, 6 * len(label)) + 8, 2 * a.shape[0] * zoom + 16
            if x and x + w > wide:
                x, y, shelf = 0, y + shelf + 6, 0
            if y and y + h > high:
                pages.append([])
                x = y = shelf = 0
            pages[-1].append((x, y, zoom, label, a, b))
            x += w
            shelf = max(shelf, h)
        for n, page in enumerate(pages, 1):
            size = max(p[0] + p[4].shape[1] * p[2] for p in page), max(p[1] + 2 * p[4].shape[0] * p[2] + 16 for p in page)
            whole = Image.new("RGBA", size, (70, 70, 95, 255))
            d = ImageDraw.Draw(whole)
            for x, y, zoom, label, a, b in page:
                d.text((x, y), label, fill=(255, 255, 0))
                for pixels, top in ((a, y + 11), (b, y + 14 + a.shape[0] * zoom)):
                    im = Image.fromarray(np.ascontiguousarray(pixels), "RGBA")
                    whole.alpha_composite(im.resize((im.width * zoom, im.height * zoom), Image.Resampling.NEAREST), (x, top))
            names.append(f"{group}_{lba}_{n}.png")
            whole.convert("RGB").save(out / names[-1])
    return names, errors


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("draw", "check", "coverage"))
    ap.add_argument("groups", nargs="*")
    ap.add_argument("--out", type=Path, default=ROOT / "work/gfx/out")
    args = ap.parse_args()
    if args.what == "coverage":
        bad = coverage()
        print("\n".join([*bad, f"{len(bad)} sets of sprites to look at"]))
        return 1 if bad else 0
    todo = {(r["lba"], r["group"]) for r in rows(args.groups)}
    if not args.groups or "logo" in args.groups:
        todo |= {(lba, "logo") for lba in ART}
    bad = 0
    with ProcessPoolExecutor(6) as pool:
        jobs = [pool.submit(sheets, lba, [group], args.out) for lba, group in sorted(todo)]
        for job in jobs:
            names, errors = job.result()
            bad += len(errors)
            print("\n".join([*(names if args.what == "draw" else ()), *errors]), end="\n" if names or errors else "")
    print(f"{len(rows(args.groups))} rows, {bad} errors")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
