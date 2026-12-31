"""Textures of the 2D containers (docs/re/graphics.md): decode a slot to indices and palettes, write edits back.

    python -X utf8 tools/gstex.py sheets LBA.. [--out work/gfx/sheets]   every slot as PNG, one per palette layout
    python -X utf8 tools/gstex.py sprites LBA                            sprite records with the slots they fit

A texture slot is a run of GS memory pages, uploaded as 32-bit pixels. The game then reads the same pages as 8 or 4-bit
textures, whose palettes lie in unused blocks of those pages. So a slot is decoded by filling a model of GS memory,
and an edit is written by changing texels there and reading the 32-bit pixels back: only the bytes of changed texels move."""
import argparse
import struct
import sys
from functools import cache, lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT / "work/extract/files"
T8, T4 = 0x13, 0x14
# Sprites first..last use slots, where Slot.is_palette alone doesn't tell: the tutorial's slots 1-6 (all 77 sprites seen
# one by one) and the battle sheet's line-error window (its slots share one palette area).
RUNS = {1729679: [(204, 206, (19,))],
        1730641: [(0, 13, (5,)), (14, 20, (3,)), (21, 27, (2,)), (28, 28, (3,)), (29, 46, (1,)), (47, 47, (2,)),
                  (48, 48, (3,)), (49, 66, (4,)), (67, 67, (1,)), (68, 76, (6,))]}
BLOCK32 = np.array([[0, 1, 4, 5, 16, 17, 20, 21], [2, 3, 6, 7, 18, 19, 22, 23],
                    [8, 9, 12, 13, 24, 25, 28, 29], [10, 11, 14, 15, 26, 27, 30, 31]])
BLOCK4 = np.array([[0, 2, 8, 10], [1, 3, 9, 11], [4, 6, 12, 14], [5, 7, 13, 15],
                   [16, 18, 24, 26], [17, 19, 25, 27], [20, 22, 28, 30], [21, 23, 29, 31]])
COLUMN32 = np.array([[0, 1, 4, 5, 8, 9, 12, 13], [2, 3, 6, 7, 10, 11, 14, 15]])


def _column(first, step, swap):
    """One 4-line column of a block: `first` is the position of the first texels of a line, `step` the texel's size in
    units of a byte (8-bit) or nibble (4-bit) lane, `swap` the lanes that lines 2 and 3 exchange."""
    lines = []
    for y in range(4):
        base = (y & 1) * 2 * step
        half = [base + v for v in first]
        if y >= 2:
            half = [v + 1 + (swap if i % 8 < 4 else -swap) for i, v in enumerate(half)]
        lines.append(half)
    return np.array(lines)


@cache
def tables():
    """(byte offset in a page of each 32-bit pixel, of each 8-bit texel, nibble offset of each 4-bit texel)."""
    y, x = np.mgrid[0:32, 0:64]
    at32 = BLOCK32[y // 8, x // 8] * 256 + (y % 8 // 2) * 64 + COLUMN32[y % 2, x % 8] * 4
    first8 = [0, 4, 16, 20, 32, 36, 48, 52, 2, 6, 18, 22, 34, 38, 50, 54]
    first4 = [v * 2 + lane for lane in (0, 2, 4, 6) for v in (0, 4, 16, 20, 32, 36, 48, 52)]
    col8, col4 = _column(first8, 4, 32), _column(first4, 8, 64)
    y, x = np.mgrid[0:64, 0:128]
    cy, odd = y % 16, (y % 16 // 4) & 1
    at8 = BLOCK32[y // 16, x // 16] * 256 + cy // 4 * 64 + col8[cy % 4, (x % 16) ^ 0]
    at8 = np.where(odd == 1, BLOCK32[y // 16, x // 16] * 256 + cy // 4 * 64 + col8[cy % 4, (x % 16) ^ 4], at8)
    y, x = np.mgrid[0:128, 0:128]
    cy, odd = y % 16, (y % 16 // 4) & 1
    at4 = BLOCK4[y // 16, x // 32] * 512 + cy // 4 * 128 + np.where(odd == 1, col4[cy % 4, (x % 32) ^ 4],
                                                                   col4[cy % 4, x % 32])
    return at32, at8, at4


@lru_cache(64)
def _places(width, height, buffer_width, psm):
    """Offset of every texel of a texture from its base: bytes, or nibbles for 4-bit."""
    at32, at8, at4 = tables()
    y, x = np.mgrid[0:height, 0:width]
    if psm == 0:
        return (y // 32 * buffer_width + x // 64) * 8192 + at32[y % 32, x % 64]
    if psm == T8:
        return (y // 64 * (buffer_width // 2) + x // 128) * 8192 + at8[y % 64, x % 128]
    return (y // 128 * (buffer_width // 2) + x // 128) * 16384 + at4[y % 128, x % 128]


class Sprite:
    """A 16-byte texture record of a layout slot."""

    def __init__(self, data, at):
        tex0, u, v, self.w, self.h = struct.unpack_from("<QHHHH", data, at)
        self.tbp, self.tbw, self.psm = tex0 & 0x3fff, tex0 >> 14 & 63, tex0 >> 20 & 63
        self.cbp = tex0 >> 37 & 0x3fff
        self.x, self.y = u >> 4, v >> 4
        self.key = self.tbp, self.tbw, self.psm, self.cbp
        self.record = "%08x%08x%08x%08x" % struct.unpack_from("<4I", data, at)

    def __repr__(self):
        return f"tbp {self.tbp} tbw {self.tbw} psm {self.psm:#x} cbp {self.cbp} at {self.x},{self.y} {self.w}x{self.h}"


class Slot:
    """The GS memory a texture slot fills. `ups`: (file offset, byte count, base block, buffer width, width, height)."""

    def __init__(self, data, ups):
        self.ups = ups
        self.base = ups[0][2] if len({u[2] >= 8960 for u in ups}) == 1 else 0
        self.end = max(bp + size // 256 for _, size, bp, _, _, _ in ups)
        self.mem = np.zeros(self.end * 256 + 16 * 8192, np.uint8)  # room for a last row of pages that is cut short
        for at, size, bp, bw, w, h in ups:
            place = _places(w, h, bw, 0)[..., None] + np.arange(4) + bp * 256
            self.mem[place] = np.frombuffer(data, np.uint8, size, at).reshape(h, w, 4)

    def covers(self, block):
        return any(bp <= block < bp + size // 256 for _, size, bp, _, _, _ in self.ups)

    def height(self, tbp, tbw, psm):
        """Lines of a texture that starts at tbp, down to the end of the upload that holds it."""
        pages = max((bp + size // 256 - tbp for _, size, bp, _, _, _ in self.ups), default=0) // 32
        return -(-pages // max(tbw // 2, 1)) * (64 if psm == T8 else 128)

    def indices(self, tbp, tbw, psm, width=None, height=None):
        place = _places(width or tbw * 64, height or self.height(tbp, tbw, psm), tbw, psm)
        if psm == T8:
            return self.mem[tbp * 256 + place]
        return self.mem[tbp * 256 + place // 2] >> (place % 2 * 4) & 15

    def put(self, tbp, tbw, psm, x, y, new):
        """Write a rectangle of indices at x,y."""
        h, w = new.shape
        place = _places(x + w, y + h, tbw, psm)[y:, x:]
        if psm == T8:
            self.mem[tbp * 256 + place] = new
            return
        at, high = tbp * 256 + place // 2, place % 2 == 1
        for part, shift, keep in ((~high, 0, 0xf0), (high, 4, 0x0f)):
            self.mem[at[part]] = self.mem[at[part]] & keep | new[part].astype(np.uint8) << shift

    def palette(self, cbp, psm):
        """RGBA, alpha scaled from the GS's 0..128."""
        n = 256 if psm == T8 else 16
        i = np.arange(n)
        if n == 256:
            i = i & ~0x18 | (i & 8) << 1 | (i & 16) >> 1
            x, y = i % 16, i // 16
        else:
            x, y = i % 8, i // 8
        place = _places(16, 16, 1, 0)[y, x][:, None] + np.arange(4) + cbp * 256
        colours = self.mem[place].astype(int)
        colours[:, 3] = np.minimum(colours[:, 3] * 255 // 128, 255)
        return colours.astype(np.uint8)

    def is_palette(self, cbp, psm):
        """Slots of several sizes load to one address, and a sprite record doesn't name its slot: in a wrong slot the
        palette's block holds texels. The GS's alpha ends at 128 and every palette has opaque colours, so the highest
        alpha of a real one is 128. (Exception: 4 dot patterns in 1744029 and 1793442, translucent throughout.)"""
        colours = self.mem[cbp * 256:cbp * 256 + (1024 if psm == T8 else 64)].reshape(-1, 4)
        return colours[:, 3].max() == 128 and (colours != colours[0]).any()

    def patch(self, data):
        """Write this memory back into the container's bytes."""
        for at, size, bp, bw, w, h in self.ups:
            place = _places(w, h, bw, 0)[..., None] + np.arange(4) + bp * 256
            data[at:at + size] = self.mem[place].tobytes()


def tail_table(data):
    """Where the offset table starts in a file that keeps it at the end (its first word points there), else 0."""
    at = struct.unpack_from("<I", data)[0]
    if at < 0x10 or at % 4 or not 4 <= len(data) - at <= 0x1000 or (len(data) - at) % 4:
        return 0
    table = struct.unpack_from(f"<{(len(data) - at) // 4}I", data, at)
    return at if table[0] == 0x10 and all(o < at for o in table) else 0


class Container:
    def __init__(self, lba=None, data=None):
        self.lba = int(lba or 0)
        self.data = bytearray(data if data is not None else (FILES / f"lba_{lba}.bin").read_bytes())
        first, end = struct.unpack_from("<I", self.data)[0], len(self.data)
        at = tail_table(self.data)
        if at:  # the offset table ends the file
            self.offsets, end = struct.unpack_from(f"<{(end - at) // 4}I", self.data, at), at
        else:
            self.offsets = struct.unpack_from(f"<{first // 4}I", self.data)
        live = sorted({o for o in self.offsets if o}) + [end]
        self.spans = {i: (o, live[live.index(o) + 1]) for i, o in enumerate(self.offsets) if o}

    def layout(self, i):
        at, _ = self.spans[i]
        return struct.unpack_from("<HH", self.data, at) == (640, 448)

    def sprites(self, i):
        at, _ = self.spans[i]
        table = at + struct.unpack_from("<I", self.data, at + 12)[0]
        count = struct.unpack_from("<I", self.data, table)[0]
        return [Sprite(self.data, table + 8 + 16 * k) for k in range(count)]

    def slot(self, i):
        """The Slot, or None when it holds no texture."""
        at, end = self.spans[i]
        ups, regs = [], {}
        while at + 32 <= end:
            low, high = struct.unpack_from("<QQ", self.data, at)
            if 0x50 <= high <= 0x53:
                regs[high] = low
                tag = struct.unpack_from("<Q", self.data, at + 16)[0]
                if high == 0x53 and tag >> 58 & 3 == 2:
                    size = (tag & 0x7fff) * 16
                    to, area = regs[0x50], regs[0x52]
                    assert to >> 56 & 63 == 0 and regs[0x51] == 0, "only whole 32-bit uploads are known"
                    ups.append((at + 32, size, to >> 32 & 0x3fff, to >> 48 & 63, area & 0xfff, area >> 32 & 0xfff))
                    at += 32 + size
                    continue
            at += 16
        return Slot(self.data, ups) if ups else None

    def fitting(self, i, slot=None):
        """Texture settings of the container's sprites whose texels and palette lie in slot i: {key: [sprites]}."""
        slot = slot or self.slot(i)
        keys = {}
        runs = RUNS.get(self.lba, ())
        if any(i in slots for _, _, slots in runs):
            table = next(self.sprites(k) for k in self.spans if self.layout(k))
            for first, last, slots in runs:
                for s in table[first:last + 1] if i in slots else ():
                    keys.setdefault(s.key, []).append(s)
            return keys
        for k in self.spans:
            if self.layout(k):
                for s in self.sprites(k):
                    keys.setdefault(s.key, []).append(s)
        out = {}
        for (tbp, tbw, psm, cbp), sprites in keys.items():
            if not (slot.covers(tbp) and slot.covers(cbp) and slot.is_palette(cbp, psm)):
                continue
            # The last row of pages may be cut short, so only its start must be inside the slot.
            rows = -(-max(s.y + s.h for s in sprites) // (64 if psm == T8 else 128))
            if slot.covers(tbp + (rows - 1) * max(tbw // 2, 1) * 32):
                out[tbp, tbw, psm, cbp] = sprites
        return out


def picture(slot, key, sprites=None):
    """RGBA image of a texture; with sprites, only their rectangles."""
    tbp, tbw, psm, cbp = key
    pixels = slot.palette(cbp, psm)[slot.indices(tbp, tbw, psm)]
    if sprites:
        keep = np.zeros(pixels.shape[:2], bool)
        for s in sprites:
            keep[s.y:s.y + s.h, s.x:s.x + s.w] = True
        pixels[~keep] = 0
    return Image.fromarray(pixels, "RGBA")


def sheet(slot, fits):
    """Every sprite in its own palette, on one picture of the most used buffer width."""
    by_width = {}
    for key, sprites in fits.items():
        by_width.setdefault(key[:3], []).append((key, sprites))
    for shape, group in by_width.items():
        whole = Image.new("RGBA", (shape[1] * 64, slot.height(*shape)), (0, 0, 0, 0))
        for key, sprites in group:
            whole.paste(picture(slot, key, sprites), (0, 0), Image.fromarray(np.uint8(255 * _mask(whole, sprites))))
        yield shape, whole


def _mask(image, sprites):
    mask = np.zeros((image.height, image.width), bool)
    for s in sprites:
        mask[s.y:s.y + s.h, s.x:s.x + s.w] = True
    return mask


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("sheets", "sprites"))
    ap.add_argument("lba", nargs="+")
    ap.add_argument("--out", type=Path, default=ROOT / "work/gfx/sheets")
    args = ap.parse_args()
    for lba in args.lba:
        box = Container(lba)
        for i in box.spans:
            if args.what == "sprites" and box.layout(i):
                for k, s in enumerate(box.sprites(i)):
                    print(lba, f"slot {i} sprite {k}: {s}")
            if box.layout(i):
                continue
            slot = box.slot(i)
            if not slot:
                continue
            fits = box.fitting(i, slot)
            if args.what == "sprites":
                print(lba, f"slot {i}: {len(fits)} palettes, {sum(map(len, fits.values()))} sprites fit")
                continue
            args.out.mkdir(parents=True, exist_ok=True)
            for (tbp, tbw, psm), image in sheet(slot, fits):
                back = Image.new("RGBA", image.size, (90, 90, 120, 255))
                back.alpha_composite(image)
                back.convert("RGB").save(args.out / f"{lba}_s{i:02}_{tbp}_{tbw}_{psm:x}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
