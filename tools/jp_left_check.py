"""Leftover-Japanese gate over every program file, config, icon, and decompressed text pack on the built disc.

    python -X utf8 tools/jp_left_check.py

Runs the skill's jp_left.py (--sjis --orig) on SLPS_255.34, all 5 decompressed overlays, NF/MESSAGE.INI, and both
ICON.SYS files (against per-run known entries in docs/jp_kept.txt), plus UTF-8 checks on SLPS_255.34 and both
NTGUI2.ELF setup pools, CP932 checks on NF/CONFIG.INI non-comment lines and NF25_CD.ELF's nibble-swapped pages, and
glyph-code checks on every non-data string in all 34 live type_26 packs."""
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from struct import unpack_from

import skill
from build import BUILD, ROM, ROOT
from disc import Disc, ELF_LBA, ELF_SIZE, ORPHAN
from extract import (CONFIG_LBA, CONFIG_SIZE, ICON_LBAS, ICON_SIZE, NF_LBA, NF_MARK, NF_SIZE, PACKS, nf_swap)
from font import ASCII_BASE
from insert import INI_LBA, INI_SIZE, scripts
from verify_build import descriptor, read

KNOWN_FILE = ROOT / "docs/jp_kept.txt"
UTF8_JP = re.compile(rb"(?:\xe3[\x81-\x83][\x80-\xbf]|[\xe4-\xe9][\x80-\xbf]{2}){2,}")
KANA_KANJI = re.compile(r"[ぁ-ヿ一-鿿]")
NTGUI_RANGES = (
    (1641, ((0x347258, 0x347258 + 0x6FD0), (0x35DC80 - 24, 0x35DC80 + 64))),
    (13196, ((0x3470D8, 0x3470D8 + 0x6FD0), (0x35DB08 - 24, 0x35DB08 + 64))),
)


def load_known():
    by_file = {}
    for line in KNOWN_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, rest = line.partition(" ")
        name, _, off = key.partition(":")
        by_file.setdefault(name, []).append(f"{off} {rest}")
    return by_file


def check():
    known = load_known()
    errors = []
    banks = {name: (rows, texts) for name, rows, texts in scripts()}
    with ROM.open("rb") as a, BUILD.open("rb") as b, tempfile.TemporaryDirectory() as td:
        td = Path(td)
        disc = Disc(a)
        elf_new = read(b, ELF_LBA, ELF_SIZE)

        # 1. jp_left.py (--sjis --orig) on ELF, all 5 decompressed overlays, MESSAGE.INI, and both ICON.SYS
        targets = [("slps", elf_new, disc.elf)]
        overlays_new = {}
        for lba, old_ovl in sorted(disc.overlays.items()):
            entry, = {descriptor(elf_new, off) for c, off in disc.references[lba] if c is disc.elf}
            raw_new = entry.unpack(read(b, entry.lba, entry.stored_size))
            overlays_new[lba] = raw_new
            # ovl_3 is 5.1 MB mostly zero .bss; scan code/data (+0..+0x80000) so spaced-record scanning also runs
            if lba == 1795348:
                targets.append((f"ovl_{lba}", raw_new[:0x80000], old_ovl[:0x80000]))
            else:
                targets.append((f"ovl_{lba}", raw_new, old_ovl))
        targets.append(("message_ini", read(b, INI_LBA, INI_SIZE), read(a, INI_LBA, INI_SIZE)))
        for lba in ICON_LBAS:
            targets.append((f"icon_{lba}", read(b, lba, ICON_SIZE), read(a, lba, ICON_SIZE)))

        for name, new_b, orig_b in targets:
            p, o = td / f"{name}.bin", td / f"{name}.orig"
            p.write_bytes(new_b)
            o.write_bytes(orig_b)
            cmd = [sys.executable, "-X", "utf8", f"{skill.SCRIPTS}/jp_left.py", str(p),
                   "--orig", str(o), "--sjis", "--limit", "20"]
            if name in known:
                kf = td / f"{name}.known"
                kf.write_text("\n".join(known[name]) + "\n", encoding="utf-8")
                cmd += ["--known", str(kf)]
            r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode:
                errors.append(f"{name}:\n{(r.stdout + r.stderr).strip()}")

        # 2. UTF-8 Japanese check on SLPS_255.34 and both NTGUI2.ELF setup pools
        for m in UTF8_JP.finditer(elf_new):
            errors.append(f"slps UTF-8 JP at {m.start():#x}: {m[0].decode('utf-8', 'replace')!r}")
        for lba, spans in NTGUI_RANGES:
            raw = read(b, lba, max(hi for _, hi in spans))
            for lo, hi in spans:
                for m in UTF8_JP.finditer(raw[lo:hi]):
                    errors.append(f"NTGUI2 {lba} UTF-8 JP at {lo + m.start():#x}: {m[0].decode('utf-8', 'replace')!r}")

        # 3. NF/CONFIG.INI non-comment lines and NF25_CD.ELF nibble-swapped strings
        cfg = read(b, CONFIG_LBA, CONFIG_SIZE).decode("cp932", "replace")
        for ln in cfg.splitlines():
            if not ln.lstrip().startswith("#") and KANA_KANJI.search(ln):
                errors.append(f"CONFIG.INI JP: {ln!r}")
        nf = read(b, NF_LBA, NF_SIZE)
        for m in re.finditer(re.escape(NF_MARK) + rb"[^\0]*", nf):
            start = nf.rindex(b"\0", 0, m.start()) + 1
            s = nf_swap(nf[start:m.end()]).decode("cp932", "replace")
            if KANA_KANJI.search(s):
                errors.append(f"NF25_CD.ELF marked JP at {start:#x}: {s[:80]!r}")

        # 4. All 34 live type_26 packs: every non-data string uses only ASCII + control codes
        containers = {id(disc.elf): elf_new, **{id(disc.overlays[k]): v for k, v in overlays_new.items()}}
        packs_checked = 0
        for lba, (name, slot) in sorted(PACKS.items()):
            if lba == ORPHAN.lba or name not in banks:
                continue
            entry, = {descriptor(containers[id(c)], off) for c, off in disc.references[lba] if id(c) in containers}
            raw = entry.unpack(read(b, entry.lba, entry.stored_size))
            start, = unpack_from("<I", raw, slot * 4)
            rows, texts = banks[name]
            ptrs = unpack_from(f"<{len(rows)}I", raw, start + 4)
            for row, text, ptr in zip(rows, texts, ptrs, strict=True):
                if text is None:
                    continue
                at = start + ptr
                while (w := unpack_from("<H", raw, at)[0]) != 0x4000:
                    if not (0x4000 <= w <= 0x402C or ASCII_BASE <= w < ASCII_BASE + 94):
                        errors.append(f"{row['id']}: non-ASCII glyph code {w:#06x}")
                        break
                    at += 2
            packs_checked += 1

    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"jp_left OK: {len(targets)} SJIS files, SLPS+NTGUI2 UTF-8, CONFIG+NF25_CD, {packs_checked} type_26 packs")
    return 0


if __name__ == "__main__":
    sys.exit(check())
