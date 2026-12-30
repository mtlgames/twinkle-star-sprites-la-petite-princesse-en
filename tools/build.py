"""Build the English DVD from the pinned dump. --identity rebuilds it unchanged and compares every byte."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import os
from pathlib import Path

import check_rom
from disc import Disc, ELF_LBA, SECTOR

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso"
BUILD = ROOT / "build/twinkle_star_sprites_en.iso"
CHUNK = 4 * 1024 * 1024


def repack(entry, stored, raw=None, hints=None):
    if raw is None:
        hints = {}
        raw = entry.unpack(stored, tail_distances=hints)
    rebuilt, data = entry.pack(raw, tail_distances=hints)
    if entry != rebuilt or data != stored:
        raise ValueError(f"repack differs at LBA {entry.lba} ({len(stored)} -> {len(data)} bytes)")
    return rebuilt, data


def rebuild_files(iso, disc, pool):
    """Rebuild assets first, then overlays, then the main executable."""
    patches = {}
    jobs = []
    for lba, entry in disc.entries.items():
        if lba in disc.overlays:
            continue
        if entry.flags & 1:
            jobs.append(pool.submit(repack, entry, entry.read(iso)))
        else:
            # Uncompressed files need no worker. Headerless streams are
            # copied verbatim in sector order after rebuilding their tables.
            if entry.flags & 8:
                entry, patches[lba] = repack(entry, entry.read(iso))
            disc.update(entry)
    for job in jobs:
        entry, data = job.result()
        disc.update(entry)
        patches[entry.lba] = data

    jobs = [pool.submit(repack, disc.entries[lba], disc.entries[lba].read(iso),
                        overlay, disc.tails[lba]) for lba, overlay in disc.overlays.items()]
    for job in jobs:
        entry, data = job.result()
        disc.update(entry)
        patches[entry.lba] = data
    patches[ELF_LBA] = disc.elf
    return patches


def write_image(source, target, patches):
    """Splice by LBA, preserving every gap, sector tail, ISO9660 and UDF record."""
    source.seek(0)
    for lba, data in sorted(patches.items()):
        offset = lba * SECTOR
        if offset < source.tell():
            raise ValueError(f"overlap at LBA {lba}")
        while source.tell() < offset:
            block = source.read(min(CHUNK, offset - source.tell()))
            if not block:
                raise ValueError(f"missing sector {lba}")
            target.write(block)
        target.write(data)
        source.seek(len(data), os.SEEK_CUR)
    while block := source.read(CHUNK):
        target.write(block)


def compare(original, rebuilt):
    digest = hashlib.sha1()
    with original.open("rb") as a, rebuilt.open("rb") as b:
        while True:
            block = b.read(CHUNK)
            if block != a.read(CHUNK):
                raise ValueError(f"image differs in chunk at offset {b.tell() - len(block):#x}")
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def build(identity=False, marker=False):
    check_rom.check()
    if BUILD.is_symlink() or (BUILD.exists() and BUILD.samefile(ROM)):
        raise ValueError("unsafe output path")
    BUILD.parent.mkdir(exist_ok=True)
    with ROM.open("rb") as iso:
        disc = Disc(iso)
        with ProcessPoolExecutor(max_workers=min(10, os.cpu_count() or 1)) as pool:
            if identity:
                patches = rebuild_files(iso, disc, pool)
            elif marker:
                from markers import marker_patches
                patches = marker_patches(iso, disc, pool)
            else:
                from insert import scripts, text_patches
                patches = text_patches(iso, disc, pool, scripts(), draw=True)
        with BUILD.open("wb") as target:
            write_image(iso, target, patches)
    print(f"Built {BUILD.relative_to(ROOT)} ({BUILD.stat().st_size:,} bytes)", flush=True)
    if identity:
        digest = compare(ROM, BUILD)
        print(f"Byte-identical to the original, SHA-1 {digest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--identity", action="store_true", help="zero edits and full disc comparison")
    mode.add_argument("--marker", action="store_true", help="phase 5 half-width marker disc")
    build(**vars(parser.parse_args()))
