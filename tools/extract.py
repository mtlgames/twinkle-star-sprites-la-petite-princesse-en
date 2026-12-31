"""Dump and verify text from the original PS2 DVD."""
import argparse
from graphlib import TopologicalSorter
import hashlib
import json
import re
from struct import unpack_from

from build import ROM, ROOT
import check_rom
from disc import Disc, ORPHAN
from font import glyph
from tbl import Table

STORY = (1730928, 1731596, 1732222, 1732944, 1733731, 1734548,
         1735143, 1735914, 1736602, 1737383, 1737936, 1738640)
ENDINGS = (1742949, 1743042, 1743115, 1743174, 1743242, 1743313, 1743384, 1743456,
           1743527, 1743603, 1743677, 1743749, 1743815, 1743881, 1743961)
PACKS = {
    **{lba: (f"story_ch{i:02}", 1) for i, lba in enumerate(STORY, 1)},
    1739256: ("win_quote", 1),
    1740614: ("prologue", 0),
    1740726: ("true_ending", 1),
    1742835: ("credits", 0),
    **{lba: (f"ending_{i:02}", 1) for i, lba in enumerate(ENDINGS, 1)},
    1744029: ("mc_dialog", 0),
    1750144: ("mode_select", 0),
    1795244: ("network", 0),
    ORPHAN.lba: ("unused", 0),
}


def read_pack(raw, slot):
    start, font = unpack_from("<II", raw, 4 * slot)
    n, count = unpack_from("<HH", raw, start)
    ptrs = unpack_from(f"<{n}I", raw, start + 4)
    body = raw[start:font]
    codes = set(unpack_from(f"<{(len(body) - ptrs[0]) // 2}H", body, ptrs[0]))
    pixels = raw[font + 112:font + 112 + 576 * 64 * 4]
    cells = {c: glyph(pixels, c) for c in sorted(codes) if c < 0x4000 or c >= 0x8000}
    return start, body, ptrs, cells


def read_all(disc, iso):
    packs = {}
    for lba, (_, slot) in PACKS.items():
        entry = disc.entries[lba]
        packs[lba] = read_pack(entry.unpack(entry.read(iso)), slot)
    return packs


def alphabets(packs):
    """Merge adjacent glyphs' sort constraints in disc order for transcription."""
    for unused in (False, True):
        for half in (True, False):
            graph = TopologicalSorter()
            for lba, (_, _, _, cells) in packs.items():
                if (lba == ORPHAN.lba) != unused:
                    continue
                prev = []
                for code, bitmap in cells.items():
                    if (code < 0x4000) == half:
                        graph.add(bitmap, *prev)
                        prev = [bitmap]
            yield list(graph.static_order())


def sheets(packs):
    from PIL import Image, ImageDraw
    for n, group in enumerate(alphabets(packs)):
        sheet = Image.new("L", (50 + 25 * 26, 23 * ((len(group) + 24) // 25)))
        draw = ImageDraw.Draw(sheet)
        for i, bitmap in enumerate(group):
            x, y = i % 25 * 26 + 50, i // 25 * 23
            if i % 25 == 0:
                draw.text((3, y + 2), str(i), fill=255)
            if i % 10 < 5:
                draw.rectangle((x, y, x+25, y+21), fill=35)
            pixels = bytes((p & 7) * 36 for p in bitmap)
            sheet.paste(Image.frombytes("L", (len(pixels)//18, 18), pixels), (x+2, y+2))
        sheet.resize((sheet.width*2, sheet.height*2), Image.Resampling.NEAREST).save(
            ROOT / f"work/alphabet{n}.png")


# Freeze the order of the hand transcriptions, even for equally sorted cells.
FINGERPRINTS = ("93c504eb53c45b0a", "6b50c804434385f1", "ab564c6cc40b7f19", "bd0efe03ddc1f854")
TABLES = ROOT / "tbl"
RESERVED = ("Half-width number formatting", "Full-width number formatting",
            "Kinsoku line end", "Kinsoku line start")


def transcribe(packs):
    groups = (TABLES / "glyphs.txt").read_text(encoding="utf8").strip().split("\n\n")
    mapping = {}
    for group, digest, text in zip(alphabets(packs), FINGERPRINTS, groups, strict=True):
        if hashlib.sha256(b"".join(group)).hexdigest()[:16] != digest:
            raise ValueError("glyph sheet order changed, check --sheets before transcribing")
        mapping.update(zip(group, text.replace("\n", ""), strict=True))
    return mapping


def codec(cells, mapping):
    controls = (TABLES / "controls.tbl").read_text(encoding="utf8").splitlines()
    return Table(controls + [f"{c.to_bytes(2, 'little').hex()}={mapping[b]}" for c, b in cells.items()])


def streams(body, ptrs, table):
    """Check pointers, terminators, every word and all alignment padding."""
    pos = 4 + len(ptrs) * 4
    for i, offset in enumerate(ptrs):
        if pos != offset:
            raise ValueError(f"pointer {i}: expected {pos:#x}, got {offset:#x}")
        text, size = table.decode(body, pos)
        if not text.endswith("{end}") or re.search(r"\[[0-9A-F]{2}\]", text):
            raise ValueError(f"unmapped code at {pos:#x}: {text}")
        if size % 2 or table.encode(text) != body[pos:pos+size]:
            raise ValueError(f"roundtrip failed at {pos:#x}")
        yield text[:-5], size
        pos += size
    if len(body) - pos >= 128 or any(body[pos:]):
        raise ValueError(f"unexplained gap at {pos:#x}")


def record(key, jp, box, note="", *, data=False, **meta):
    return dict(id=key, **meta, jp=jp, max=None, box=box,
                status="data" if data else "todo", notes=note)


def pack_rows(lba, pack, mapping):
    start, body, ptrs, cells = pack
    name, slot = PACKS[lba]
    if unpack_from("<H", body, 2)[0] != len(cells):
        raise ValueError(f"{lba}: glyph count mismatch")
    table = codec(cells, mapping)
    for i, (jp, size) in enumerate(streams(body, ptrs, table)):
        note = ""
        if i < 4:
            note = RESERVED[i]
        elif lba == ORPHAN.lba:
            note = "Unreferenced test pack"
        elif lba == 1750144:
            note = "Name entry character table"
        elif not jp.replace("{br}", "").strip():
            note = "Layout spacer"
        yield record(f"{lba}_{i:03d}", jp, name, note, data=bool(note), slot=slot,
                     ptr=start+4+i*4, offset=start+ptrs[i], size=size)


# Half-open ranges in decompressed files. Exclude intervening jump tables.
LOBBY = (
    (0x2E9E0, 0x2EF50), (0x2EF98, 0x2EFD8), (0x2EFE0, 0x2F140),
    (0x2F160, 0x2F6D0), (0x2F720, 0x2F9C8), (0x2FA10, 0x2FCB8),
    (0x2FD30, 0x2FE18),
    (0x2FE50, 0x2FF10), (0x2FF48, 0x2FFD0), (0x2FFF0, 0x30060),
    (0x300F0, 0x30398),
)
DEBUG = ((0x17E598, 0x17ECB8), (0x17F710, 0x17F788), (0x17FCC0, 0x17FCE8))
NET = ((0x180368, 0x187338), (0x19D0D8, 0x19D130))
LAYOUTS = {0x300F0, 0x301D0, 0x302B0}
CONSTANTS = {0x2EFB8, 0x2EFC8, 0x2FAF8}


def decode_field(raw, encoding):
    text = raw.decode(encoding)
    if text.encode(encoding) != raw:
        raise ValueError(f"ambiguous {encoding} field: {text!r}")
    return text


def cstrings(raw, ranges, encoding):
    for start, stop in ranges:
        pos = start
        while pos < stop:
            end = raw.index(b"\0", pos, stop)
            jp = decode_field(raw[pos:end], encoding)
            if any(not c.isprintable() and c not in "\t\r\n　" for c in jp.removeprefix("\v27")):
                raise ValueError(f"bad string at {pos:#x}: {jp!r}")
            following = (end + 8) & ~7
            if following > stop or any(raw[end:following]):
                raise ValueError(f"invalid alignment padding at {end:#x}")
            yield pos, jp, end - pos + 1
            pos = following


def plain_rows(raw, ranges, box, encoding="cp932"):
    for pos, jp, size in cstrings(raw, ranges, encoding):
        note = ""
        if box == "debug":
            note = "Diagnostic log"
        elif pos in LAYOUTS:
            note = "Network handle keyboard"
        elif pos in CONSTANTS:
            note = "Network identifier"
        elif box == "lobby" and pos in (0x2faf0, 0x30390):
            note = "Six-byte unregistered handle comparison"
        elif not jp.strip():
            note = "Layout spacer"
        prefix = b"\x0b27" if jp.startswith("\v27") else b""
        yield record(f"{box}_{pos:06x}", jp[len(prefix):], box, note, data=bool(note),
                     offset=pos, size=size, encoding=encoding, prefix=prefix.hex())


def setup_pointers(raw, rows, base):
    """The same 332-entry address array precedes each Sony message pool."""
    targets = {row["offset"]: row for row in rows}
    for ptr in range(base - 0x530, base, 4):
        offset = unpack_from("<I", raw, ptr)[0] - 0xFF000
        if offset not in targets:
            raise ValueError(f"unknown setup pointer {ptr:#x} -> {offset:#x}")
        targets[offset].setdefault("slots", []).append(ptr)
    if any("slots" not in r for r in rows):
        raise ValueError("unreferenced setup string")


def setup_rows(iso, elf):
    rows = list(plain_rows(elf, NET, "setup", "utf8"))
    blank = NET[1][1]
    rows.append(record(f"setup_{blank:06x}", "", "setup", "Empty label", data=True,
                       offset=blank, size=1, encoding="utf8", prefix=""))
    if elf[blank]:
        raise ValueError("expected empty setup label")
    setup_pointers(elf, rows, NET[0][0])
    for lba, base, buttons in [(1641, 0x347258, 0x35DC80), (13196, 0x3470D8, 0x35DB08)]:
        iso.seek(lba * 2048)
        raw = iso.read(buttons + 65)
        ranges = [(base, base+0x6FD0), (buttons-24, buttons+64)]
        copies = list(plain_rows(raw, ranges, "setup", "utf8"))
        if raw[buttons+64]:
            raise ValueError("expected empty NTGUI2 label")
        copies.append(dict(jp="", offset=buttons+64))
        setup_pointers(raw, copies, base)
        for row, copy in zip(rows, copies, strict=True):
            if (copy["jp"] != row["jp"] or
                    copy["slots"] != [p - NET[0][0] + base for p in row["slots"]]):
                raise ValueError(f"NTGUI2 differs at {copy['offset']:#x}")
            row.setdefault("copies", {})[str(lba)] = copy["offset"]
    return rows


def browser_rows(iso):
    iso.seek(118517 * 2048)
    raw = iso.read(31646)
    pos = 0
    for line in raw.splitlines(keepends=True):
        if not line.startswith(b"#") and line.strip():
            match = re.fullmatch(rb'(\d+),"(.*)"(?: #.*)?\r?\n', line)
            if not match:
                raise ValueError(f"unexpected MESSAGE.INI line at {pos:#x}")
            key = match[1].decode("ascii")
            jp = decode_field(match[2], "cp932")
            url_data = int(key) == 513 or 3000 <= int(key) <= 3011
            yield record(f"browser_{pos:04x}", jp, "browser", f"NetFront message {key}",
                         data=url_data or not jp.strip(), offset=pos+match.start(2),
                         size=len(match[2]), encoding="cp932")
        pos += len(line)
    if pos != 31646:
        raise ValueError("incomplete MESSAGE.INI")


# NF25_CD.ELF, the network browser, builds its error and provider pages itself. From NF_MARK to the end of a string the
# two halves of every byte are exchanged. Its other Japanese is not shown: console logs, the test page, the input
# method's dictionary and the keyboard's alphabet.
NF_LBA, NF_SIZE = 119617, 4809136
NF_MARK = b":-p &^0#x;"
NF_SWAP = bytes(b >> 4 | (b & 15) << 4 for b in range(256))
NF_STRINGS = (0x21F868, 0x21F8F8, 0x3EAED8, 0x3EB018, 0x3EB0A0, 0x3EB218, 0x3EB598, 0x3EBF30, 0x3EC288, 0x3ED608,
              0x3EF928, 0x3EF950, 0x3EF970, 0x3EF998, 0x3F62C0, 0x3F62D0, 0x3F62F8)
KANA = "[ぁ-ヿ一-鿿]"
NF_FIELD = re.compile(rf'(?<=>)[^<>]*{KANA}[^<>]*(?=<)|(?<=")[^"<>]*{KANA}[^"<>]*(?=")|\A[^<>]*{KANA}[^<>]*\Z')
CONFIG_LBA, CONFIG_SIZE = 118480, 3199  # NF/CONFIG.INI: a name that MESSAGE.INI's message 5516 puts in
ICON_LBAS = (5004, 15581)  # NETICON/ICON.SYS and CNF/ICON.SYS: title of the network settings on the memory card
ICON_SIZE, ICON_TITLE = 964, 192


def nf_swap(raw):
    """A string of NF25_CD.ELF with its hidden part readable, or back again."""
    head, mark, rest = raw.partition(NF_MARK)
    return head + mark + rest.translate(NF_SWAP)


def utility_rows(iso):
    iso.seek(NF_LBA * 2048)
    raw = iso.read(NF_SIZE)
    for m in re.finditer(re.escape(NF_MARK) + rb"[^\0]*", raw):
        start = raw.rindex(b"\0", 0, m.start()) + 1
        if re.search(KANA, nf_swap(m[0]).decode("cp932", "replace")) and start not in NF_STRINGS:
            raise ValueError(f"NF25_CD.ELF: Japanese at {start:#x} is in no row")
    for start in NF_STRINGS:
        end = raw.index(b"\0", start)
        room = (end - start + 8) // 8 * 8
        if raw[start-1] or any(raw[end:start+room]):
            raise ValueError(f"NF25_CD.ELF: no string slot at {start:#x}")
        text = decode_field(nf_swap(raw[start:end]), "cp932")
        for m in NF_FIELD.finditer(text):
            pos = start + len(text[:m.start()].encode("cp932"))
            yield record(f"utility_{pos:06x}", m[0], "utility", "Network browser page", lba=NF_LBA, offset=pos,
                         size=len(m[0].encode("cp932")), string=start, used=end-start, room=room, encoding="cp932")
    iso.seek(CONFIG_LBA * 2048)
    raw = iso.read(CONFIG_SIZE)
    m = re.search(rb'\nnetwork_connection_configuration="([^"]*)"', raw)
    yield record("utility_config", decode_field(m[1], "cp932"), "utility", "Name put into NetFront message 5516",
                 lba=CONFIG_LBA, offset=m.start(1), size=len(m[1]), encoding="cp932")
    titles = set()
    for lba in ICON_LBAS:
        iso.seek(lba * 2048)
        raw = iso.read(ICON_SIZE)
        titles.add((raw[:4], raw[6:8], raw[ICON_TITLE:ICON_TITLE+68].rstrip(b"\0")))
    (magic, _, title), = titles
    if magic != b"PS2D":
        raise ValueError("not an icon.sys")
    yield record("utility_icon", decode_field(title, "cp932").rstrip("\u3000"), "utility",
                 "Memory card title of the network settings file, two lines", lba=ICON_LBAS[0], offset=ICON_TITLE,
                 size=68, encoding="cp932")


def extract(iso, show=False):
    disc = Disc(iso)
    packs = read_all(disc, iso)
    if show:
        (ROOT / "work").mkdir(exist_ok=True)
        sheets(packs)
    mapping = transcribe(packs)
    banks = {PACKS[k][0]: list(pack_rows(k, pack, mapping)) for k, pack in packs.items()}
    overlay = disc.overlays[1795273]
    banks["lobby"] = list(plain_rows(overlay, LOBBY, "lobby"))
    targets = {row["offset"]: row for row in banks["lobby"]}
    for ptr in range(0x1D1CC, 0x1D884, 4):
        target = unpack_from("<I", overlay, ptr)[0] - 0x3E1E80
        if LOBBY[0][0] <= target < LOBBY[-1][1]:
            targets[target].setdefault("slots", []).append(ptr)
    if sum(len(row.get("slots", [])) for row in targets.values()) != 195:
        raise ValueError("incomplete lobby pointer coverage")
    # Half-width kana conversion table stored as little-endian CP932 words.
    kana = overlay[0x1D6E0:0x1D760]
    pairs = b"".join(kana[i:i+2][::-1] for i in range(0, 128, 2))
    banks["lobby"].append(record("lobby_01d6e0", decode_field(pairs, "cp932"),
                                 "lobby", "Kana conversion", data=True,
                                 offset=0x1D6E0, size=128, encoding="cp932-swapped"))
    banks["save_title"] = list(plain_rows(disc.elf, [(0x149C60, 0x149C90)], "save_title"))
    banks["debug"] = list(plain_rows(disc.elf, DEBUG, "debug"))
    banks["setup"] = setup_rows(iso, disc.elf)
    banks["browser"] = list(browser_rows(iso))
    banks["utility"] = list(utility_rows(iso))
    if sum(len(banks[name]) for name, _ in PACKS.values()) != 1133:
        raise ValueError("wrong type_26 string count")
    for name, n in dict(lobby=144, save_title=1, debug=53, setup=278, browser=580, utility=23).items():
        if len(banks[name]) != n:
            raise ValueError(f"{name}: expected {n} rows, got {len(banks[name])}")
    return banks


def scripts(banks, directory, lang, check):
    """Regenerate only missing files. Verify immutable fields even after translation."""
    if not check:
        directory.mkdir(parents=True, exist_ok=True)
    for name, rows in banks.items():
        path = directory / f"{name}.json"
        if not check and not path.exists():
            with path.open("x", encoding="utf8", newline="\n") as file:
                json.dump([dict(row, **{lang: ""}) for row in rows], file, ensure_ascii=False, indent=1)
                file.write("\n")
        saved = json.loads(path.read_text(encoding="utf8"))
        if len(rows) != len(saved):
            raise ValueError(f"{path}: expected {len(rows)} records")
        for row, actual in zip(rows, saved):
            for key, val in row.items():
                if key in {"max", "box", "notes"} or (key == "status" and val != "data"):
                    continue
                if actual.get(key) != val:
                    raise ValueError(f"{path}: {row['id']} changed {key}")
            if not isinstance(actual.get(lang), str):
                raise ValueError(f"{path}: {row['id']} missing {lang}")


def check_inventory():
    import text_survey
    text_survey.run(PACKS, {("slps", "cp932"): (*DEBUG, (0x149C60, 0x149C90)),
                            ("slps", "utf8"): NET,
                            (1795273, "cp932"): (*LOBBY, (0x1D6E0, 0x1D760))})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the checked-in script without writing")
    parser.add_argument("--sheets", action="store_true", help="render transcription keys in work/ (Pillow)")
    parser.add_argument("--lang", default="en", help="translation column (default en)")
    args = parser.parse_args()
    if not re.fullmatch("[a-z]{2,3}", args.lang) or args.lang in ("jp", "id", "max", "ptr", "box"):
        parser.error("expected a target language code")
    check_rom.check()
    with ROM.open("rb") as iso:
        banks = extract(iso, args.sheets)
    scripts(banks, ROOT / "script", args.lang, args.check)
    if args.check:
        check_inventory()
    rows = [row for bank in banks.values() for row in bank]
    print(f"{len(banks)} banks, {len(rows)} rows ({sum(r['status']=='data' for r in rows)} data), "
          f"{sum(r['size'] for r in rows):,} source bytes. Roundtrip and coverage OK.")


if __name__ == "__main__":
    main()
