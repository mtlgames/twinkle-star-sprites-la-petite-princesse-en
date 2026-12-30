"""Generate fixed-cell width probes and insert them in the original DVD."""
from dataclasses import replace
import json
import re
from struct import pack, pack_into, unpack_from

from build import ROOT
from disc import ELF_LBA, SECTOR
from extract import PACKS
from font import ASCII_BASE, english, glyph, put_glyph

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


def encode(text):
    words = []
    for token in re.findall(r"{(?:br|scale\d+|color\d+)}|.", text):
        if token == "{br}":
            words.append(0x4001)
        elif token == " ":
            words.append(0x4002)
        elif token.startswith("{scale"):
            words.append(0x400f + int(token[6:-1]))
        elif token.startswith("{color"):
            words.append(0x4005 + int(token[6:-1]))
        elif 33 <= ord(token) <= 126:
            words.append(ASCII_BASE + ord(token) - 33)
        else:
            raise ValueError(token)
    return pack(f"<{len(words)+1}H", *words, 0x4000)


def patch_pack(raw, rows, texts):
    slot = rows[0]["slot"]
    start, font = unpack_from("<II", raw, slot*4)
    table = bytearray(raw[start:rows[0]["offset"]])
    keep = set()
    for row, text in zip(rows, texts, strict=True):
        pack_into("<I", table, row["ptr"]-start, len(table))
        if text is None:
            pos = row["offset"]
            data = raw[pos:pos+row["size"]]
            keep.update(c for c in unpack_from(f"<{len(data)//2}H", data)
                        if c < 0x4000 or c >= 0x8000)
        else:
            data = encode(text)
        table.extend(data)
    table.extend(bytes(-(start+len(table)) % 128))
    pack_into("<H", table, 2, len(keep)+len(english()))
    delta = len(table) - (font-start)
    out = bytearray(raw[:start] + table + raw[font:])
    for off in range(0, unpack_from("<I", raw)[0], 4):
        addr, = unpack_from("<I", raw, off)
        if addr >= font:
            pack_into("<I", out, off, addr+delta)
    old = raw[font+112:font+112+576*64*4]
    image = bytearray(len(old))
    # Only pages 0..14 contain font cells. The remaining three pages
    # include the palette, interleaved in the lower 32 rows of the GIF.
    for y in range(32, 64):
        lo = (y*576+384)*4
        image[lo:lo+768] = old[lo:lo+768]
    for code in keep:
        put_glyph(image, code, glyph(old, code))
    for code, pixels in english().items():
        put_glyph(image, code, pixels)
    if any(glyph(image, c) != glyph(old, c) for c in keep):
        raise ValueError("English overlaps a reserved cell")
    pos = font + delta + 112
    out[pos:pos+len(old)] = image
    return out


def changed(entry, data):
    result, stored = entry.pack(data)
    if result.unpack(stored) != data:
        raise ValueError(f"recompression failed at {entry.lba}")
    return result, stored


def asset(entry, stored, rows, texts):
    return changed(entry, patch_pack(entry.unpack(stored), rows, texts))


def scripts():
    for file in sorted((ROOT / "script").glob("*.json")):
        rows = json.loads(file.read_text(encoding="utf8"))
        texts = [None if r["status"] == "data" else probe(file.stem, i, r)
                 for i, r in enumerate(rows)]
        if any(texts):
            yield file.stem, rows, texts


def engine(disc):
    # The scaled renderer adds the Japanese letter spacing again after
    # every half-cell (including spaces). Keep its native scaled advance.
    # Double-buffered GS packets at boot need room for eight lines of
    # 55 sprites. Increase both allocation and initialization to 48 KiB.
    for buf, off, expected, word in (
        (disc.elf, 0x7764, 0x00441021, 0),
        (disc.overlays[1795268], 0x32c, 0x24054000, 0x3405c000),
        (disc.overlays[1795268], 0x338, 0x24054000, 0x3405c000),
    ):
        if unpack_from("<I", buf, off)[0] != expected:
            raise ValueError(f"unexpected instruction at {off:#x}")
        pack_into("<I", buf, off, word)


def marker_patches(iso, disc, pool):
    engine(disc)
    patches = {ELF_LBA: disc.elf}
    jobs = []
    by_name = {name: lba for lba, (name, _) in PACKS.items()}
    for name, rows, texts in scripts():
        if name in by_name:
            e = disc.entries[by_name[name]]
            jobs.append(pool.submit(asset, e, e.read(iso), rows, texts))
            continue
        if name == "browser":
            iso.seek(118517*SECTOR)
            ini = bytearray(iso.read(31646))
        if name == "setup":
            for lba in (1641, 13196):
                iso.seek(lba*SECTOR)
                patches[lba] = bytearray(iso.read(rows[-1]["copies"][str(lba)]+1))
        for r, text in zip(rows, texts, strict=True):
            if text is None:
                continue
            pos = r["offset"]
            if name == "save_title":
                # icon.sys stores 68 bytes including the terminator, with a
                # line break after 26 bytes. The BIOS expects two-byte SJIS.
                value = "".join(chr(ord(c)+0xfee0) for c in text).encode("cp932")
                if len(value) != 52 or any(disc.elf[pos+41:pos+68]):
                    raise ValueError("unexpected icon.sys title")
                disc.elf[pos:pos+68] = value.ljust(68, b"\0")
                continue
            if name == "browser":
                # Pad outside the quotes. NetFront counts spaces in labels.
                pad = r["size"] - len(text)
                ini[pos:pos+r["size"]+1] = text.encode("ascii") + b'"' + b" "*pad
                continue
            value = bytes.fromhex(r["prefix"]) + text.encode("ascii") + b"\0"
            if len(value) > (r["size"]+7)//8*8:
                raise ValueError(r["id"])
            target = disc.overlays[1795273] if name == "lobby" else disc.elf
            target[pos:pos+len(value)] = value
            for key, addr in r.get("copies", {}).items():
                patches[int(key)][addr:addr+len(value)] = value
        if name == "browser":
            patches[118517] = ini

    # FILECTRL reads absolute LBAs. Allocate only expanded files in the
    # verified zero tail, updating all copies of each descriptor.
    next_free = 1795640

    def place(job):
        nonlocal next_free
        entry, payload = job.result()
        original = disc.entries[entry.lba]
        if len(payload) > (original.stored_size+SECTOR-1)//SECTOR*SECTOR:
            entry = replace(entry, lba=next_free)
            next_free += (len(payload)+SECTOR-1)//SECTOR
            if next_free > 1805887:
                raise ValueError("DVD tail full")
        for buf, off in disc.references[original.lba]:
            entry.write(buf, off)
        patches[entry.lba] = payload

    for job in jobs:
        place(job)
    for job in [pool.submit(changed, disc.entries[lba], buf)
                for lba, buf in disc.overlays.items() if lba != 1795269]:
        place(job)
    print(f"{len(jobs)} marked packs, {next_free-1795640} extra sectors", flush=True)
    return patches
