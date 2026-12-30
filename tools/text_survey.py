"""Independent scan of the original DVD for type_26 and ordinary Japanese."""
from concurrent.futures import ProcessPoolExecutor
import re
from struct import pack
from build import ROM
from disc import Disc, ELF_TABLES, table_entries

# Common to all subsets, including the old test pack. No alignment filter.
DIGITS = re.compile(b"|".join(re.escape(pack("<13H", *range(n, n+10), a, a+1, 0x4000))
                              for n, a in ((5, 3), (6, 3), (6, 4))))
KANA = {
    "cp932": re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]){5,}"),
    "utf8": re.compile(rb"(?:\xe3[\x81-\x83][\x80-\xbf]){4,}"),
}
NAMES = ("ティンクル", "スプライツ", "タイム", "メヴィウス", "ロードラン", "パウンド", "ダーク", "リータム")
# The TRXDIR register followed by an IMAGE GIFtag. NLOOP counts qwords.
IMAGE = re.compile(rb"\x53\0{7}..\0{5}\x08\0{8}", re.S)


def image_ranges(data):
    for tag in IMAGE.finditer(data):
        start = tag.end()
        size = (int.from_bytes(data[start-16:start-14], "little") & 0x7fff) * 16
        if start + size <= len(data):
            yield start, start + size


def scan(data):
    hits = {}
    for enc, regex in KANA.items():
        offsets = set()
        for m in regex.finditer(data):
            # Pixel runs often resemble repeated kana. Check varied runs
            # inside decodable C strings, plus known names even without NULs.
            p = m.start()
            if len(set(m[0])) <= 3:
                continue
            left = data.rfind(b"\0", max(0, p-512), p)
            right = data.find(b"\0", p, p+1024)
            if left < 0 or right < 0:
                continue
            try:
                s = data[left+1:right].decode(enc)
            except UnicodeDecodeError:
                continue
            if all(c.isprintable() or c in "\n\v\r\t　" for c in s):
                offsets.add(p)
        for name in NAMES:
            offsets.update(m.start() for m in re.finditer(re.escape(name.encode(enc)), data))
        if offsets:
            images = list(image_ranges(data))
            hits[enc] = sorted(p for p in offsets if not any(a <= p < b for a, b in images))
    return [m.start() for m in DIGITS.finditer(data)], hits


def survey(entry):
    with ROM.open("rb") as f:
        return entry.lba, scan(entry.unpack(entry.read(f)))


def run(packs, ranges):
    with ROM.open("rb") as f:
        disc = Disc(f)
    audio = {e.lba for _, e in table_entries(disc.elf, ELF_TABLES[1:2])}
    assets = [v for k, v in disc.entries.items() if k not in audio]
    with ProcessPoolExecutor(max_workers=3) as pool:
        results = dict(pool.map(survey, assets))
    results["slps"] = scan(disc.elf)
    found = {k: v for k, (v, _) in results.items() if v}
    if set(found) != set(packs) or any(len(v) != 1 for v in found.values()):
        raise ValueError(f"unexpected type_26 inventory: {found}")
    for k, (_, hits) in results.items():
        for enc, offsets in hits.items():
            covered = ranges.get((k, enc), ())
            missing = [p for p in offsets if not any(a <= p < b for a, b in covered)]
            if missing:
                raise ValueError(f"inspect {k} {enc}: {[hex(p) for p in missing[:10]]}")
    print(f"Scanned SLPS and {len(assets)} assets, found {len(found)} text tables.")


if __name__ == "__main__":
    from extract import check_inventory
    check_inventory()
