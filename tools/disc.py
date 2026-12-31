"""Raw-LBA file tables and FILECTRL framing for the pinned Japanese DVD."""
from dataclasses import dataclass, replace
from struct import Struct

import lzss

SECTOR = 2048
ELF_LBA = 468
ELF_SIZE = 1_839_184
WORDS = Struct("<4I")
STRIDE = Struct("<I12x")

# (file offset, number of consecutive FileEntry records). The ELF's first
# five records point to the overlays, which themselves contain file tables.
ELF_TABLES = ((0x13E300, 5), (0x13ECF0, 866), (0x19CDB0, 1), (0x19CE30, 1),
              (0x19CFB0, 1), (0x1BCC40, 1))
OVERLAY_TABLES = (
    ((0x450, 1),),
    ((0x2450, 1), (0x2540, 1)),
    ((0x1C5D0, 1), (0x1C9A0, 5), (0x1D020, 5), (0x1D110, 1), (0x1D900, 1),
     (0x1E070, 3), (0x1E110, 2), (0x2E150, 2)),
    ((0x5B2D0, 12), (0x5E830, 30), (0x5EA40, 1), (0x5EDC0, 7), (0x5EF30, 1),
     (0x5F9A0, 1), (0x616D0, 17), (0x619B0, 12), (0x61AD0, 2), (0x61CD0, 1),
     (0x62440, 37), (0x628C0, 1), (0x62950, 1)),
    ((0x3990, 17), (0x3B50, 15), (0x3C80, 1), (0x3CD0, 1)),
)


def header(payload, param):
    """FILECTRL sums the first word of each complete 16-byte block."""
    blocks = memoryview(payload)[:len(payload) & ~15]
    checksum = sum(word for word, in STRIDE.iter_unpack(blocks)) & 0xFFFFFFFF
    return WORDS.pack(checksum, checksum ^ 0xFFFFFFFF, param, 0)


@dataclass(frozen=True)
class Entry:
    param: int
    size: int
    flags: int
    lba: int
    disk_size: int

    @property
    def stored_size(self):
        return self.disk_size + (16 if self.flags & 8 else 0)

    def write(self, container, offset):
        WORDS.pack_into(container, offset, self.param, (self.size << 4) | self.flags,
                        self.lba, self.disk_size)

    def read(self, iso):
        iso.seek(self.lba * SECTOR)
        data = iso.read(self.stored_size)
        if len(data) != self.stored_size:
            raise ValueError(f"short read at LBA {self.lba}")
        return data

    def unpack(self, data, *, tail_distances=None):
        if len(data) != self.stored_size:
            raise ValueError(f"wrong stored size at LBA {self.lba}")
        if self.flags & 8:
            payload = data[16:]
            if header(payload, self.param) != data[:16]:
                raise ValueError(f"bad FILECTRL header at LBA {self.lba}")
        else:
            payload = data
        if self.flags & 1:
            return lzss.decompress(payload, self.param, self.size, tail_distances=tail_distances)
        return payload

    def pack(self, raw, *, tail_distances=None, align=None):
        if self.flags & 1:
            if align is not None:
                orig_raw, orig_stored = align
                orig_payload = orig_stored[16:] if (self.flags & 8) else orig_stored
                payload = lzss.compress_aligned(raw, self.param, orig_raw, orig_payload)
            else:
                payload = lzss.compress(raw, self.param, tail_distances=tail_distances)
        else:
            payload = bytes(raw)
        entry = replace(self, size=len(raw), disk_size=len(payload))
        prefix = header(payload, self.param) if self.flags & 8 else b""
        return entry, prefix + payload


# No pointer on disc. The checksum fixes the stored length to within one
# qword. The aligned decoded end is 0x40 bytes past the last section offset.
ORPHAN = Entry(0x040C, 164544, 9, 1747957, 26160)


def table_entries(container, tables):
    for base, count in tables:
        for offset in range(base, base + count * WORDS.size, WORDS.size):
            param, packed, lba, disk = WORDS.unpack_from(container, offset)
            size, flags = packed >> 4, packed & 15
            if not (1_500_002 <= lba < 1_795_640 and size and disk and
                    ((param in lzss.PARAMS and flags == 9 and disk % 8 == 0) or
                     (param == 0 and flags in (0, 8) and size == disk))):
                raise ValueError(f"invalid FileEntry at {offset:#x}, LBA {lba}")
            yield offset, Entry(param, size, flags, lba, disk)


class Disc:
    """Read the ELF and overlays into memory, leaving assets on demand."""

    def __init__(self, iso):
        iso.seek(ELF_LBA * SECTOR)
        self.elf = bytearray(iso.read(ELF_SIZE))
        self.entries = {ORPHAN.lba: ORPHAN}
        self.references = {}
        self.overlays = {}
        self.tails = {}
        self._index(self.elf, ELF_TABLES)
        main = table_entries(self.elf, ELF_TABLES)
        for tables in OVERLAY_TABLES:
            _, entry = next(main)
            hints = self.tails[entry.lba] = {}
            raw = entry.unpack(entry.read(iso), tail_distances=hints)
            overlay = self.overlays[entry.lba] = bytearray(raw)
            self._index(overlay, tables)
        self._check_layout()

    def _index(self, container, tables):
        for offset, entry in table_entries(container, tables):
            if self.entries.setdefault(entry.lba, entry) != entry:
                raise ValueError(f"conflicting references to LBA {entry.lba}")
            self.references.setdefault(entry.lba, []).append((container, offset))

    def _check_layout(self):
        next_lba = 1_500_002
        for lba, entry in sorted(self.entries.items()):
            if lba != next_lba:
                raise ValueError(f"expected LBA {next_lba}, got {lba}")
            next_lba += (entry.stored_size + SECTOR - 1) // SECTOR
        if next_lba != 1_795_640 or len(self.references) != 1032:
            raise ValueError("incomplete outer filesystem")

    def update(self, entry):
        """Rewrite every copy of a descriptor before repacking its container."""
        for container, offset in self.references.get(entry.lba, ()):
            entry.write(container, offset)
