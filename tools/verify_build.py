"""Read the built English disc back and compare it with the original and the script.

    python -X utf8 tools/verify_build.py

- no sector outside the files the build may change differs from the original (the romdiff of this disc);
- inside the executable, the overlays and the NTGUI2 copies only string slots of the script, file descriptors and the
  engine patches differ;
- every pack string read back from the disc is the script's English, control codes included; every C string and
  MESSAGE.INI payload too, and MESSAGE.INI is unchanged between its quotes;
- every texture container is what gfx.py draws; a pack differs from that in its text, font and slot offsets only."""
from concurrent.futures import ProcessPoolExecutor
import sys
from struct import unpack_from

import gfx
from build import BUILD, CHUNK, ROM
from disc import (Disc, ELF_LBA, ELF_SIZE, ELF_TABLES, ORPHAN, OVERLAY_TABLES, SECTOR, WORDS, Entry)
from extract import CONFIG_LBA, CONFIG_SIZE, ICON_LBAS, ICON_SIZE, ICON_TITLE, NF_LBA, NF_SIZE, PACKS, nf_swap
from font import ASCII_BASE
from insert import (CODES, COPY_LBAS, END, ENGINE, INI_LBA, INI_SIZE, OVL_LOBBY, TAIL, patch_pack, save_title,
                    scripts, slot_size)

FONT = 112, 576*64*4  # the first transfer of a font slot: offset and length


def fail(message):
    raise ValueError(message)


def need(condition, message):
    if not condition:
        fail(message)


def sectors(lba, size):
    return range(lba, lba + (size + SECTOR - 1)//SECTOR)


def read(iso, lba, size):
    iso.seek(lba*SECTOR)
    return iso.read(size)


def descriptor(container, offset):
    param, packed, lba, disk = WORDS.unpack_from(container, offset)
    return Entry(param, packed >> 4, packed & 15, lba, disk)


def only(old, new, allowed, what):
    """Every differing byte of two equal-length buffers lies in one of the (start, length) spans."""
    need(len(old) == len(new), f"{what}: size changed")
    a, b = bytearray(old), bytearray(new)
    for start, length in allowed:
        a[start:start+length] = b[start:start+length] = bytes(length)
    if a != b:
        at = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
        fail(f"{what}: unexpected change at {at:#x}")


def decode(words):
    """A pack string's words back in the script's notation."""
    names = sorted(CODES.items(), key=lambda p: -p[1])
    out = []
    for word in words:
        if word == 0x4001:
            out.append("{br}")
        elif word == 0x4002:
            out.append(" ")
        elif ASCII_BASE <= word < ASCII_BASE + 94:
            out.append(chr(word - ASCII_BASE + 33))
        else:
            name, base = next(((n, b) for n, b in names if word >= b), (None, 0))
            need(name, f"unknown word {word:#06x}")
            out.append(f"{{{name}{word - base}}}")
    return "".join(out)


def check_pack(raw, want, rows, texts):
    """`raw` from the disc against `want`, the original container with its textures redrawn."""
    slot = rows[0]["slot"]
    start, font = unpack_from("<II", raw, slot*4)
    was_font, = unpack_from("<I", want, slot*4+4)
    ptrs = unpack_from(f"<{len(rows)}I", raw, start+4)
    for row, text, ptr in zip(rows, texts, ptrs, strict=True):
        at = start + ptr
        words = []
        while (word := unpack_from("<H", raw, at)[0]) != 0x4000:
            words.append(word)
            at += 2
        if text is None:
            need(raw[start+ptr:at+2] == want[row["offset"]:row["offset"]+row["size"]], f"{row['id']}: data changed")
        else:
            need(decode(words) == text, f"{row['id']}: disc says {decode(words)!r}, script {text!r}")
    # Outside the pointer table, text and font transfer the container is the same; later slots only moved.
    delta = font - was_font
    table = unpack_from("<I", want)[0]
    for off in range(0, table, 4):
        old, = unpack_from("<I", want, off)
        new, = unpack_from("<I", raw, off)
        need(new == old + (delta if old >= was_font else 0), "slot offset table")
    need(raw[table:start] == want[table:start], "slots before the text changed")
    pos = FONT[0]
    only(want[was_font:], raw[font:], [(pos, FONT[1])], "slots after the text")
    need(raw == patch_pack(want, rows, texts), "pack differs from its rebuild")  # covers the font cells


def check_asset(lba, entry, stored, original, rows, texts, draw):
    want = gfx.patched(lba, original) if draw else original
    raw = entry.unpack(stored)
    if rows:
        check_pack(bytes(raw), bytes(want), rows, texts)
    else:
        need(raw == want, f"LBA {lba}: not what was drawn")
    return lba


def check_utility(a, b, rows, texts):
    """The network browser's executable, CONFIG.INI and icons. Returns the sectors they may change."""
    english = dict(zip((r["id"] for r in rows), zip(rows, texts, strict=True)))
    row, name = english.pop("utility_config")
    old, new = (read(f, CONFIG_LBA, CONFIG_SIZE) for f in (a, b))
    at, end = row["offset"], row["offset"] + row["size"]
    need(new == (old[:at] + name.encode("ascii") + old[end:]).ljust(CONFIG_SIZE, b"\n"), "CONFIG.INI")
    _, title = english.pop("utility_icon")
    for lba in ICON_LBAS:
        old, new = (read(f, lba, ICON_SIZE) for f in (a, b))
        only(old, new, [(6, 2), (ICON_TITLE, 68)], f"icon at {lba}")
        need(new[6] == 26 and new[ICON_TITLE:ICON_TITLE+68] == save_title(title), f"icon at {lba}: title")
    old, new = (read(f, NF_LBA, NF_SIZE) for f in (a, b))
    only(old, new, [(row["string"], row["room"]) for row, _ in english.values()], "NF25_CD.ELF")
    for start in {row["string"] for row, _ in english.values()}:
        was, now = (nf_swap(buf[start:buf.index(b"\0", start)]) for buf in (old, new))
        for row, text in english.values():  # rows are in the order of the file, so the same words come in turn
            if row["string"] == start:
                want = text.encode("ascii")
                need(want in now, f"{row['id']}: not on disc")
                was, now = was.replace(row["jp"].encode("cp932"), b"#", 1), now.replace(want, b"#", 1)
        need(was == now, f"NF25_CD.ELF: page at {start:#x} changed outside its text")
    return {s for lba, size in ((CONFIG_LBA, CONFIG_SIZE), (NF_LBA, NF_SIZE), *((k, ICON_SIZE) for k in ICON_LBAS))
            for s in sectors(lba, size)}


def verify():
    banks = {name: (rows, texts) for name, rows, texts in scripts()}
    by_lba = {lba: banks[name] for lba, (name, _) in PACKS.items() if name in banks}
    drawn = set(gfx.lbas())
    with ROM.open("rb") as a, BUILD.open("rb") as b, ProcessPoolExecutor(8) as pool:
        disc = Disc(a)
        need(BUILD.stat().st_size == ROM.stat().st_size, "image size changed")
        elf = read(b, ELF_LBA, ELF_SIZE)
        allowed = {*sectors(ELF_LBA, ELF_SIZE), *sectors(INI_LBA, INI_SIZE)}

        def slots(bank, key):
            rows, texts = banks[bank]
            return [(key(r), slot_size(r)) for r, t in zip(rows, texts) if t is not None]

        # Descriptors: the same places in the new containers. ELF first, then each overlay through it.
        containers = {id(disc.elf): elf}
        new = {}

        def follow(lba):
            found = {descriptor(containers[id(c)], off) for c, off in disc.references[lba] if id(c) in containers}
            need(len(found) == 1, f"LBA {lba}: descriptors disagree")
            new[lba], = found
            return new[lba]

        moved_end = TAIL
        overlays = {}
        for lba, old in disc.overlays.items():
            entry = follow(lba)
            raw = entry.unpack(read(b, entry.lba, entry.stored_size))
            containers[id(old)] = overlays[lba] = raw
        for lba, was in disc.entries.items():
            if lba == ORPHAN.lba:
                new[lba] = was
                continue
            entry = follow(lba)
            if entry.lba != lba:
                need(TAIL <= entry.lba and entry.lba*SECTOR + entry.stored_size <= END*SECTOR, f"LBA {lba} moved badly")
                moved_end = max(moved_end, sectors(entry.lba, entry.stored_size).stop)
        need(len({new[lba].lba for lba in new}) == len(new), "two files at one LBA")

        # The executable and the overlays: strings, descriptors, engine.
        def refs(container):
            return [(off, WORDS.size) for pairs in disc.references.values() for c, off in pairs if c is container]

        engine = {name: [] for name, *_ in ENGINE}
        for name, off, _, word in ENGINE:
            engine[name].append((off, 4))
            buf = elf if name == "elf" else overlays[name]
            need(unpack_from("<I", buf, off)[0] == word, f"engine patch missing at {off:#x}")
        only(disc.elf, elf, engine["elf"] + refs(disc.elf) + slots("setup", lambda r: r["offset"])
             + [(r["offset"], 68) for r in banks["save_title"][0]], "executable")
        for lba, old in disc.overlays.items():
            spans = engine.get(lba, []) + refs(old)
            if lba == OVL_LOBBY:
                spans += slots("lobby", lambda r: r["offset"])
            only(old, overlays[lba], spans, f"overlay {lba}")

        # C strings and MESSAGE.INI
        copies = {lba: read(b, lba, max(r["copies"][str(lba)] + slot_size(r) for r in banks["setup"][0]))
                  for lba in COPY_LBAS}
        for lba, data in copies.items():
            allowed.update(sectors(lba, len(data)))
            only(read(a, lba, len(data)), data, slots("setup", lambda r: r["copies"][str(lba)]), f"NTGUI2 at {lba}")
        for name, target in (("setup", elf), ("lobby", overlays[OVL_LOBBY])):
            for row, text in zip(*banks[name]):
                if text is None:
                    continue
                value = bytes.fromhex(row["prefix"]) + text.encode("ascii") + b"\0"
                places = [(target, row["offset"])] + [(copies[int(k)], v) for k, v in row.get("copies", {}).items()]
                for buf, at in places:
                    need(buf[at:at+len(value)] == value, f"{row['id']}: not on disc")
        for row, text in zip(*banks["save_title"]):
            if text is not None:
                need(elf[row["offset"]:row["offset"]+68] == save_title(text), "save title")
        ini, old_ini = read(b, INI_LBA, INI_SIZE), read(a, INI_LBA, INI_SIZE)
        rows, texts = banks["browser"]
        shift = 0
        last = 0
        for row, text in sorted(zip(rows, texts), key=lambda p: p[0]["offset"]):
            if text is None:
                continue
            at = row["offset"] + shift
            need(ini[last+shift:at] == old_ini[last:row["offset"]], f"{row['id']}: INI changed before it")
            need(ini[at:at+len(text)+1] == text.encode("ascii") + b'"', f"{row['id']}: not on disc")
            shift += len(text) - row["size"]
            last = row["offset"] + row["size"]
        tail = old_ini[last:]
        need(ini[last+shift:] == tail + b"\n"*-shift, "end of MESSAGE.INI")

        allowed.update(check_utility(a, b, *banks["utility"]))

        # Assets: unchanged ones byte for byte (by the sector comparison below), changed ones decoded.
        jobs = []
        for lba in sorted(drawn | by_lba.keys()):
            was, now = disc.entries[lba], new[lba]
            rows, texts = by_lba.get(lba, (None, None))
            jobs.append(pool.submit(check_asset, lba, now, read(b, now.lba, now.stored_size),
                                    bytes(was.unpack(was.read(a))), rows, texts, lba in drawn))
        for job in jobs:
            job.result()
        for lba in drawn | by_lba.keys() | disc.overlays.keys():
            allowed.update(sectors(lba, disc.entries[lba].stored_size))
        allowed.update(range(TAIL, moved_end))

        a.seek(0)
        b.seek(0)
        at = 0
        while block := a.read(CHUNK):
            other = b.read(CHUNK)
            if block != other:
                for i in range(0, len(block), SECTOR):
                    if block[i:i+SECTOR] != other[i:i+SECTOR] and at + i//SECTOR not in allowed:
                        fail(f"sector {at + i//SECTOR} changed outside the allowed files")
            at += CHUNK//SECTOR

    strings = sum(t is not None for _, texts in banks.values() for t in texts)
    print(f"disc OK: {strings} strings read back, {len(jobs)} packs and texture files, "
          f"{moved_end - TAIL} moved sectors, nothing else changed")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    verify()
