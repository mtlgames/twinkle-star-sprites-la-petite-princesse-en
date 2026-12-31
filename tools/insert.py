"""Write text and textures back into the DVD: the English build (build.py) and the marker disc (markers.py).

Text banks are script/*.json; `texts` gives each row's string, None for a data row. Packs are rebuilt around the new
strings and the Latin font, C strings go into their eight-byte slots, MESSAGE.INI is rebuilt at its old size, and
gfx.py's redrawn textures go in with their container. A file that outgrows its sectors moves to the zero tail."""
from dataclasses import replace
import json
import re
from struct import pack, pack_into, unpack_from

import gfx
from disc import ELF_LBA, SECTOR
from extract import (CONFIG_LBA, CONFIG_SIZE, ICON_LBAS, ICON_SIZE, ICON_TITLE, NF_LBA, NF_SIZE, PACKS, nf_swap)
from font import ASCII_BASE, english, glyph, put_glyph

from check_rom import ROOT

INI_LBA, INI_SIZE = 118517, 31646  # NF/MESSAGE.INI
COPY_LBAS = (1641, 13196)  # the two NTGUI2.ELF copies of the setup pool
TAIL, END = 1795640, 1805887  # zero sectors after the last indexed file
OVL_0, OVL_LOBBY, OVL_BATTLE, OVL_CREDITS = 1795268, 1795273, 1795348, 1795634
# (container, offset, original word, new word). The scaled renderer adds the Japanese letter spacing again after
# every half-cell (including spaces): keep its native scaled advance. The double-buffered GS packets at boot need
# room for eight lines of 55 sprites: allocate and clear 48 KiB.
ENGINE = (("elf", 0x7764, 0x00441021, 0),
          (OVL_0, 0x32c, 0x24054000, 0x3405c000),
          (OVL_0, 0x338, 0x24054000, 0x3405c000),
          # Lobby dialogs centre their text by its byte count, 0.17 of these words a letter from the middle: an English
          # letter is 9.9 pixels wide on average, a Japanese byte 8.5 (docs/re/markers.md, "Lobby dialogs").
          (OVL_LOBBY, 0x13e88, 0x2403001a, 0x2403001d),
          (OVL_LOBBY, 0x13f58, 0x24030019, 0x2403001d),
          (OVL_LOBBY, 0x14070, 0x24030019, 0x2403001d),
          # Left ends of lines that were centred by hand for the Japanese: the three of the "DNAS" status screen, its
          # "line was disconnected" message, and "PRESENTED BY SNK PLAYMORE" after the credits.
          (OVL_LOBBY, 0x17248, 0x240600f0, 0x240600c9),
          (OVL_LOBBY, 0x17274, 0x24060080, 0x24060095),
          (OVL_LOBBY, 0x172a4, 0x24060096, 0x240600a0),
          (OVL_LOBBY, 0x170b8, 0x24060078, 0x24060096),
          (OVL_CREDITS, 0x3084, 0x24030050, 0x240300c3),
          # Initials of the default ranking, one byte a letter (A = 1): RYZ is Liz, SIE is Ciel (D19).
          ("elf", 0x17e18c, 0x001a1912, 0x001a090c),
          ("elf", 0x17e198, 0x00050913, 0x00050903),
          # How far each name plate of the battle display moves right for player 2, 15 bytes: gfx.hud_shifts().
          (OVL_BATTLE, 0x5ec68, 0x19363714, 0x1c36370f),
          (OVL_BATTLE, 0x5ec6c, 0x1d1e2d17, 0x2a1a361b),
          (OVL_BATTLE, 0x5ec70, 0x1b271420, 0x1b301020),
          (OVL_BATTLE, 0x5ec74, 0x002d311a, 0x00363e1a))
# The control words of tbl/controls.tbl that take a number: {colorN} = 0x4005 + N and so on.
CODES = {"color": 0x4005, "scale": 0x400f, "speed": 0x4023}
TOKEN = re.compile(r"{br}|{(color|scale|speed)(\d+)}|.", re.S)
BARE_QUOTE = re.compile(rb'(?<!\\)"')  # MESSAGE.INI writes a quote inside a message as \"


def encode(text):
    words = []
    for match in TOKEN.finditer(text):
        token = match[0]
        if token == "{br}":
            words.append(0x4001)
        elif match[1]:
            words.append(CODES[match[1]] + int(match[2]))
        elif token == " ":
            words.append(0x4002)
        elif 33 <= ord(token) <= 126:
            words.append(ASCII_BASE + ord(token) - 33)
        else:
            raise ValueError(f"cannot encode {token!r} in {text!r}")
    return pack(f"<{len(words)+1}H", *words, 0x4000)


def patch_pack(raw, rows, texts):
    """The pack with its strings replaced, and the Latin letters in the font cells no data row uses."""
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


def changed(entry, data, align=None):
    result, stored = entry.pack(data, align=align)
    if result.unpack(stored) != data:
        raise ValueError(f"recompression failed at {entry.lba}")
    return result, stored


def asset(entry, stored, rows, texts, draw):
    """One file of the raw area: redrawn textures first (they keep every offset), then the text."""
    orig = entry.unpack(stored)
    raw = orig
    if draw:
        raw = gfx.patched(entry.lba, raw)
    if rows:
        raw = patch_pack(raw, rows, texts)
    return changed(entry, raw, align=(orig, stored))


def load(name):
    return json.loads((ROOT / f"script/{name}.json").read_text(encoding="utf8"))


def scripts():
    """(bank, rows, English or None) for every bank with text."""
    for file in sorted((ROOT / "script").glob("*.json")):
        rows = load(file.stem)
        texts = [None if r["status"] == "data" else r["en"] for r in rows]
        if "" in texts:
            raise ValueError(f"{file.stem}: untranslated row {rows[texts.index('')]['id']}")
        if any(texts):
            yield file.stem, rows, texts


def slot_size(row):
    """Bytes of a C string's eight-byte aligned slot, terminator included."""
    return (row["size"]+7)//8*8


def save_title(text):
    """icon.sys keeps 68 bytes of two-byte SJIS; the PS2 browser shows nothing for one-byte letters."""
    wide = "".join("\u3000" if c == " " else chr(ord(c)+0xfee0) for c in text).encode("cp932")
    if len(wide) > 66:
        raise ValueError(f"save title too long: {text!r}")
    return wide.ljust(68, b"\0")


def message_ini(ini, rows, texts):
    """MESSAGE.INI with the new payloads between its quotes, at its old size: the spare room ends in blank lines."""
    out = bytearray(ini)
    for row, text in sorted(zip(rows, texts, strict=True), key=lambda p: -p[0]["offset"]):
        if text is None:
            continue
        value = text.encode("ascii")
        if BARE_QUOTE.search(value):
            raise ValueError(f"{row['id']}: a quote ends the message")
        out[row["offset"]:row["offset"]+row["size"]] = value
    spare = len(ini) - len(out)
    if spare < 0:
        raise ValueError(f"MESSAGE.INI is {-spare} bytes too long")
    return bytes(out) + b"\n"*spare


def browser_string(raw, rows, texts):
    """One string slot of NF25_CD.ELF with the rows that lie in it replaced; the pages are copied up to the NUL."""
    out = nf_swap(raw.rstrip(b"\0"))
    for row, text in sorted(zip(rows, texts, strict=True), key=lambda p: -p[0]["offset"]):
        at = row["offset"] - row["string"]
        out = out[:at] + text.encode("ascii") + out[at+row["size"]:]
    if len(out) >= len(raw):
        raise ValueError(f"{rows[0]['id']}: {len(out)} bytes with its page, slot holds {len(raw)-1}")
    return nf_swap(out).ljust(len(raw), b"\0")


def icon_sys(raw, text):
    """icon.sys with a new title. The halfword at 6 is the byte where its second line starts: after 13 letters."""
    out = bytearray(raw)
    pack_into("<H", out, 6, 2*13)
    out[ICON_TITLE:ICON_TITLE+68] = save_title(text)
    return bytes(out)


def utility_files(iso, rows, texts):
    """{LBA: bytes} of the network browser's own text: its executable, CONFIG.INI and two memory card icons."""
    def read(lba, size):
        iso.seek(lba*SECTOR)
        return iso.read(size)

    english = {r["id"]: (r, t) for r, t in zip(rows, texts, strict=True)}
    row, text = english.pop("utility_config")
    out = {CONFIG_LBA: message_ini(read(CONFIG_LBA, CONFIG_SIZE), [row], [text])}
    _, text = english.pop("utility_icon")
    out.update({lba: icon_sys(read(lba, ICON_SIZE), text) for lba in ICON_LBAS})
    pages = {}
    for row, text in english.values():
        pages.setdefault((row["string"], row["room"]), []).append((row, text))
    elf = bytearray(read(NF_LBA, NF_SIZE))
    for (start, room), pairs in pages.items():
        elf[start:start+room] = browser_string(bytes(elf[start:start+room]), *zip(*pairs))
    out[NF_LBA] = elf
    return out


def text_patches(iso, disc, pool, banks, draw):
    """{LBA: bytes} of every changed file. `draw`: put gfx.py's textures in too."""
    original = {lba: bytes(data) for lba, data in disc.overlays.items()}
    for name, off, expected, word in ENGINE:
        buf = disc.elf if name == "elf" else disc.overlays[name]
        if unpack_from("<I", buf, off)[0] != expected:
            raise ValueError(f"unexpected instruction at {off:#x}")
        pack_into("<I", buf, off, word)

    patches = {ELF_LBA: disc.elf}
    by_name = {name: lba for lba, (name, _) in PACKS.items()}
    packs = {}
    for name, rows, texts in banks:
        if name in by_name:
            packs[by_name[name]] = rows, texts
            continue
        if name == "browser":
            iso.seek(INI_LBA*SECTOR)
            patches[INI_LBA] = message_ini(iso.read(INI_SIZE), rows, texts)
            continue
        if name == "utility":
            patches.update(utility_files(iso, rows, texts))
            continue
        if name == "setup":
            for lba in COPY_LBAS:
                iso.seek(lba*SECTOR)
                patches[lba] = bytearray(iso.read(max(r["copies"][str(lba)] + slot_size(r) for r in rows)))
        for r, text in zip(rows, texts, strict=True):
            if text is None:
                continue
            pos = r["offset"]
            if name == "save_title":
                if any(disc.elf[pos+52:pos+68]):
                    raise ValueError("unexpected icon.sys title")
                disc.elf[pos:pos+68] = save_title(text)
                continue
            value = bytes.fromhex(r["prefix"]) + text.encode("ascii") + b"\0"
            if len(value) > slot_size(r):
                raise ValueError(f"{r['id']}: {len(value)} bytes, slot holds {slot_size(r)}")
            value = value.ljust(slot_size(r), b"\0")
            target = disc.overlays[OVL_LOBBY] if name == "lobby" else disc.elf
            target[pos:pos+len(value)] = value
            for key, addr in r.get("copies", {}).items():
                patches[int(key)][addr:addr+len(value)] = value

    drawn = set(gfx.lbas()) if draw else set()
    jobs = []
    for lba in sorted(drawn | packs.keys()):
        entry = disc.entries[lba]
        rows, texts = packs.get(lba, (None, None))
        jobs.append(pool.submit(asset, entry, entry.read(iso), rows, texts, lba in drawn))

    # FILECTRL reads absolute LBAs. Move only files that outgrow their sectors into the
    # verified zero tail, updating all copies of each descriptor.
    next_free = TAIL

    def place(job):
        nonlocal next_free
        entry, payload = job.result()
        was = disc.entries[entry.lba]
        if len(payload) > (was.stored_size+SECTOR-1)//SECTOR*SECTOR:
            entry = replace(entry, lba=next_free)
            next_free += (len(payload)+SECTOR-1)//SECTOR
            if next_free > END:
                raise ValueError("DVD tail full")
        for buf, off in disc.references[was.lba]:
            entry.write(buf, off)
        patches[entry.lba] = payload

    for job in jobs:
        place(job)
    # Overlays last: their tables now hold the new descriptors.
    for job in [pool.submit(changed, disc.entries[lba], buf, (original[lba], disc.entries[lba].read(iso)))
                for lba, buf in disc.overlays.items() if bytes(buf) != original[lba]]:
        place(job)
    print(f"{len(jobs)} packs and texture files, {next_free-TAIL} moved sectors", flush=True)
    return patches
