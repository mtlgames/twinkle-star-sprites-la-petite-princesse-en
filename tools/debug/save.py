"""Save editor for Twinkle Star Sprites: La Petite Princesse (PS2, SLPS-25534).

Edits the game's save file (`BISLPS-25534TwSt`) inside a PS2 8 MB Memory Card image (`.ps2`),
updating both the game's IEEE CRC-32 header and the Sony PS2 Memory Card Hamming ECC spare bytes.

Usage:
    python -X utf8 tools/debug/save.py info work/saves/base.ps2
    python -X utf8 tools/debug/save.py edit work/saves/base.ps2 work/saves/unlocked.ps2 --unlock-all
    python -X utf8 tools/debug/save.py edit work/saves/base.ps2 work/saves/stress_max.ps2 --unlock-all --stress-ranks --difficulty 4 --rounds 3
"""
from __future__ import annotations

import argparse
import struct
import sys
import zlib
from pathlib import Path

SAVE_DIR_NAME = "BISLPS-25534TwSt"
SAVE_FILE_NAME = "BISLPS-25534TwSt"
PAYLOAD_SIZE = 0x600
FILE_SIZE = 8 + PAYLOAD_SIZE  # 8-byte header (crc32 + valid_flag) + 1536-byte payload

PAGE_DATA = 512
PAGE_SPARE = 16
PAGE_RAW = PAGE_DATA + PAGE_SPARE  # 528 bytes

# --- PS2 Memory Card Hamming ECC (128-byte chunks, 4 chunks per 512-byte page) ---
_PARITY = [bin(i).count("1") & 1 for i in range(256)]
_CP = []
for _i in range(256):
    _c = 0
    if _PARITY[_i & 0x55]: _c |= 0x01
    if _PARITY[_i & 0x33]: _c |= 0x02
    if _PARITY[_i & 0x0F]: _c |= 0x04
    if _PARITY[_i & 0xAA]: _c |= 0x10
    if _PARITY[_i & 0xCC]: _c |= 0x20
    if _PARITY[_i & 0xF0]: _c |= 0x40
    _CP.append(_c)


def ps2_ecc_128(chunk: bytes | bytearray) -> bytes:
    """Compute 3-byte Sony PS2 Memory Card ECC for a 128-byte chunk."""
    cp = 0x77
    lp0 = 0x7F
    lp1 = 0x7F
    for idx, b in enumerate(chunk):
        cp ^= _CP[b]
        if _PARITY[b]:
            lp0 ^= (~idx) & 0x7F
            lp1 ^= idx
    return bytes((cp, lp0, lp1))


def ps2_page_ecc(page512: bytes | bytearray) -> bytes:
    """Compute 16-byte spare area (4x 3-byte ECC + 4 zero bytes) for a 512-byte page."""
    return b"".join(ps2_ecc_128(page512[i * 128 : (i + 1) * 128]) for i in range(4)) + b"\x00\x00\x00\x00"


class Ps2MemCard:
    """Minimal reader/in-place file updater for standard 8 MB Sony PS2 `.ps2` memory cards."""

    def __init__(self, data: bytearray):
        if len(data) < PAGE_RAW or len(data) % PAGE_RAW != 0:
            raise ValueError(f"unexpected PS2 memory card size: {len(data)}")
        self.buf = data
        sb = self.read_page(0)
        if not sb.startswith(b"Sony PS2 Memory Card Format "):
            raise ValueError("not a formatted PS2 memory card image")
        (
            self.page_len,
            self.pages_per_cluster,
            self.pages_per_block,
            _,
            self.clusters_per_card,
            self.alloc_offset,
            self.alloc_end,
            self.rootdir_cluster,
        ) = struct.unpack_from("<HHHHIIII", sb, 0x28)
        if self.page_len != PAGE_DATA or self.pages_per_cluster != 2:
            raise ValueError(f"unsupported MC geometry: page_len={self.page_len}, ppc={self.pages_per_cluster}")

        ifc_list = struct.unpack_from("<32I", sb, 0x50)
        fat_clusters = []
        for ifc in ifc_list:
            if ifc in (0, 0xFFFFFFFF) or ifc >= self.clusters_per_card:
                continue
            d = self.read_cluster(ifc)
            for j in range(256):
                fc = struct.unpack_from("<I", d, j * 4)[0]
                if fc not in (0, 0xFFFFFFFF) and fc < self.clusters_per_card:
                    fat_clusters.append(fc)
        self.fat: list[int] = []
        for fc in fat_clusters:
            self.fat.extend(struct.unpack_from("<256I", self.read_cluster(fc), 0))

    @classmethod
    def load(cls, path: Path) -> "Ps2MemCard":
        return cls(bytearray(path.read_bytes()))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(self.buf)

    def read_page(self, page: int) -> bytes:
        off = page * PAGE_RAW
        return bytes(self.buf[off : off + PAGE_DATA])

    def write_page(self, page: int, data512: bytes | bytearray) -> None:
        if len(data512) != PAGE_DATA:
            raise ValueError(f"page must be {PAGE_DATA} bytes, got {len(data512)}")
        off = page * PAGE_RAW
        self.buf[off : off + PAGE_DATA] = data512
        self.buf[off + PAGE_DATA : off + PAGE_RAW] = ps2_page_ecc(data512)

    def read_cluster(self, abs_cluster: int) -> bytes:
        p = abs_cluster * self.pages_per_cluster
        return self.read_page(p) + self.read_page(p + 1)

    def write_cluster(self, abs_cluster: int, data1024: bytes | bytearray) -> None:
        if len(data1024) != PAGE_DATA * 2:
            raise ValueError(f"cluster must be {PAGE_DATA * 2} bytes")
        p = abs_cluster * self.pages_per_cluster
        self.write_page(p, data1024[:PAGE_DATA])
        self.write_page(p + 1, data1024[PAGE_DATA:])

    def cluster_chain(self, start_rel_cluster: int) -> list[int]:
        chain = []
        c = start_rel_cluster
        seen = set()
        while c < 0x7FFFFFFF and c not in seen:
            seen.add(c)
            chain.append(self.alloc_offset + c)
            nxt = self.fat[c]
            if nxt == 0xFFFFFFFF or (nxt & 0x80000000) == 0:
                break
            c = nxt & 0x7FFFFFFF
        return chain

    def read_chain(self, start_rel_cluster: int) -> bytes:
        return b"".join(self.read_cluster(ac) for ac in self.cluster_chain(start_rel_cluster))

    def list_dir(self, start_rel_cluster: int, limit: int | None = None) -> list[dict]:
        data = self.read_chain(start_rel_cluster)
        n = len(data) // 512
        if limit is not None:
            n = min(n, limit)
        out = []
        for i in range(n):
            e = data[i * 512 : (i + 1) * 512]
            mode, _, length = struct.unpack_from("<HHI", e, 0)
            cluster = struct.unpack_from("<I", e, 0x10)[0]
            name = e[0x40:0x60].split(b"\x00")[0].decode("ascii", "replace")
            if mode & 0x8000:
                out.append({"name": name, "mode": mode, "length": length, "cluster": cluster})
        return out

    def find_save_entry(self) -> dict:
        for d in self.list_dir(self.rootdir_cluster):
            if d["name"] == SAVE_DIR_NAME:
                for f in self.list_dir(d["cluster"], d["length"]):
                    if f["name"] == SAVE_FILE_NAME:
                        return f
        raise FileNotFoundError(f"/{SAVE_DIR_NAME}/{SAVE_FILE_NAME} not found on memory card")

    def read_save_payload(self) -> tuple[int, int, bytearray]:
        ent = self.find_save_entry()
        if ent["length"] != FILE_SIZE:
            raise ValueError(f"unexpected save length {ent['length']} (expected {FILE_SIZE})")
        raw = self.read_chain(ent["cluster"])[:FILE_SIZE]
        crc, valid = struct.unpack_from("<II", raw, 0)
        return crc, valid, bytearray(raw[8:])

    def write_save_payload(self, payload: bytes | bytearray, valid: int = 1) -> int:
        if len(payload) != PAYLOAD_SIZE:
            raise ValueError(f"payload must be {PAYLOAD_SIZE} bytes, got {len(payload)}")
        ent = self.find_save_entry()
        chain = self.cluster_chain(ent["cluster"])
        if len(chain) * 1024 < FILE_SIZE:
            raise ValueError("save cluster chain too short")
        crc = zlib.crc32(payload) & 0xFFFFFFFF
        raw = struct.pack("<II", crc, valid) + bytes(payload)
        padded = raw + b"\x00" * (len(chain) * 1024 - len(raw))
        for idx, ac in enumerate(chain):
            self.write_cluster(ac, padded[idx * 1024 : (idx + 1) * 1024])
        return crc


def decode_rank_name(b3: bytes) -> str:
    return "".join(chr(ord("A") + b - 1) if 1 <= b <= 26 else (" " if b == 0 else "?") for b in b3)


def encode_rank_name(s: str) -> bytes:
    s = s.upper().ljust(3)[:3]
    out = []
    for ch in s:
        if "A" <= ch <= "Z":
            out.append(ord(ch) - ord("A") + 1)
        else:
            out.append(0)
    return bytes(out)


def print_info(path: Path) -> None:
    mc = Ps2MemCard.load(path)
    crc, valid, payload = mc.read_save_payload()
    calc = zlib.crc32(payload) & 0xFFFFFFFF
    print(f"File: {path}")
    print(f"Header CRC=0x{crc:08X} (calc=0x{calc:08X}, {'OK' if crc == calc else 'MISMATCH'}), valid={valid}")
    f0, f1 = payload[0x54], payload[0x55]
    print(f"Unlocks: byte0=0x{f0:02X} (story={f0&1}, b4={(f0>>1)&1}, b5={(f0>>2)&1}, b6={(f0>>3)&1}, b7={(f0>>4)&1}, b8={(f0>>5)&1}, key_ok={(f0>>7)&1}), byte1=0x{f1:02X} (b9={f1&1}, bb={(f1>>1)&1}, ba={(f1>>2)&1})")
    print(f"Options (+0x400..+0x407): {list(payload[0x400:0x408])}")
    print("Rankings:")
    for i in range(7):
        off = i * 12
        score = struct.unpack_from("<I", payload, off)[0]
        name = decode_rank_name(payload[off + 4 : off + 7])
        stage, unk, ch = payload[off + 8], payload[off + 9], payload[off + 10]
        print(f"  #{i+1}: score={score:7d}  name={name!r}  stage={stage}  unk={unk}  char={ch}")


def edit_save(args: argparse.Namespace) -> None:
    mc = Ps2MemCard.load(Path(args.src))
    _, _, payload = mc.read_save_payload()

    if args.unlock_all:
        payload[0x54] = 0xBF  # bits 0..5 (all unlocks) + bit 7 (key-assign valid)
        payload[0x55] = 0x07  # bits 0..2 (char clear unlocks)
    if args.flags0 is not None:
        payload[0x54] = int(args.flags0, 0) & 0xFF
    if args.flags1 is not None:
        payload[0x55] = int(args.flags1, 0) & 0xFF
    if args.difficulty is not None:
        payload[0x400] = args.difficulty & 0xFF
    if args.rounds is not None:
        payload[0x402] = args.rounds & 0xFF
    if args.autosave is not None:
        payload[0x407] = args.autosave & 0xFF
    if args.stress_ranks:
        # Fill all 7 ranking slots with max scores and widest ASCII names ("WWW")
        for i in range(7):
            off = i * 12
            score = 9999999 - i * 111111
            struct.pack_into("<I", payload, off, score)
            payload[off + 4 : off + 7] = encode_rank_name("WWW")
            payload[off + 7] = 0
            payload[off + 8] = 7 - i
            payload[off + 9] = 5
            payload[off + 10] = i

    if args.rank_all:
        # The same score, name, stage and character in every slot: "0,,1,14"
        score, name, stage, char = args.rank_all.split(",")
        for i in range(7):
            struct.pack_into("<I3s4B", payload, i * 12, int(score), encode_rank_name(name), 0, int(stage), 0,
                             max(0, int(char) - i))

    crc = mc.write_save_payload(payload, valid=1)
    mc.save(Path(args.dst))
    print(f"Wrote {args.dst} (CRC=0x{crc:08X})")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_info = sub.add_parser("info", help="inspect a .ps2 memory card save")
    p_info.add_argument("card")

    p_edit = sub.add_parser("edit", help="edit a .ps2 memory card save and recompute CRC32 + MC ECC")
    p_edit.add_argument("src", help="game-written base .ps2 memory card")
    p_edit.add_argument("dst", help="output .ps2 memory card")
    p_edit.add_argument("--unlock-all", action="store_true", help="set all story/character/gallery/NEOGEO unlock bits")
    p_edit.add_argument("--flags0", help="override payload+0x54 unlock byte 0 (hex or dec)")
    p_edit.add_argument("--flags1", help="override payload+0x55 unlock byte 1 (hex or dec)")
    p_edit.add_argument("--difficulty", type=int, help="set option difficulty byte (+0x400)")
    p_edit.add_argument("--rounds", type=int, help="set option round-count byte (+0x402)")
    p_edit.add_argument("--autosave", type=int, help="set option autosave byte (+0x407: 0/1)")
    p_edit.add_argument("--stress-ranks", action="store_true", help="fill all 7 ranking slots with max scores and 'WWW'")

    p_edit.add_argument("--rank-all", metavar="SCORE,NAME,STAGE,CHAR",
                        help="fill all 7 ranking slots; the character counts down from CHAR")

    a = ap.parse_args(argv)
    if a.cmd == "info":
        print_info(Path(a.card))
    else:
        edit_save(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
