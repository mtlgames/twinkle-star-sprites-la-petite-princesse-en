# Compression & Checksum Header

Both the checksum algorithm and the LZSS decompressor are **100% verified** by disassembly of `IRX/FILECTRL.IRX` and `SLPS_255.34`, and by decompressing and checksum-verifying all 5 overlays and all 160+ compressed archives on the disc with zero errors.

## 16-Byte Disc Header (`flags & 0x8`)
When `FileEntry.size_flags & 0x8` is set (true for all compressed files and all `IECS` soundbanks), the file on disc starts with a 16-byte header followed immediately by `FileEntry.disk_size` payload bytes:
```c
struct DiscHeader {
    uint32_t checksum;     // +0x00: sum32 of payload at 16-byte stride
    uint32_t inv_checksum; // +0x04: ~checksum (checksum ^ 0xFFFFFFFF)
    uint32_t comp_param;   // +0x08: matches FileEntry.comp_param (0x0000, 0x040C, 0x040D, 0x050D)
    uint32_t reserved;     // +0x0C: 0x00000000
};
```

### Checksum Algorithm (**verified**: `IRX/FILECTRL.IRX @ 0x0960`, checked at `0x16B4..0x16F8`)
Sums one little-endian `uint32` every 16 bytes across the payload (`disk_size` bytes after the 16-byte header):
```python
def filectrl_checksum(payload: bytes) -> int:
    acc = 0
    for i in range(0, len(payload) & ~15, 16):
        acc = (acc + struct.unpack_from("<I", payload, i)[0]) & 0xFFFFFFFF
    return acc
```
`FILECTRL.IRX` verifies `acc == header.checksum` AND `(~acc & 0xFFFFFFFF) == header.inv_checksum`. Tested against all 5 overlays (`0x1D342D53`, `0x33CC1736`, `0xFC53B38F`, `0x69CB32FF`, `0x9E08D1F8`) — 5/5 exact match.

## Bitwise LZSS Compression (`flags & 0x1`)
**Verified** from `SLPS_255.34 @ 0x00113F80` (synchronous decompressor) and `0x0011AF08` (async thread decompressor; identical bit-stream).

### Parameters (`comp_param`)
- `dist_bits = comp_param & 0xFF`
- `len_bits  = (comp_param >> 8) & 0xFF`
- Values observed on disc:
  - `0x040C` (`dist_bits=12`, window 1..4096; `len_bits=4`, length 2..17) — 2D/UI/text/gallery assets
  - `0x040D` (`dist_bits=13`, window 1..8192; `len_bits=4`, length 2..17) — 3D character/stage packs
  - `0x050D` (`dist_bits=13`, window 1..8192; `len_bits=5`, length 2..33) — code overlays (`ovl_0..4`)

### 64-Bit Qword Bit-Reader (`0x00114070` / `0x0011B020`)
The payload is read as a sequence of **little-endian 64-bit qwords** (`ld $t8, ($a2); a2 += 8`). Compressed `disk_size` is a multiple of 8 bytes. It can end with a single qword after the last complete 16-byte block. FILECTRL skips that final qword in the checksum.

**IMPORTANT straddle quirk (verified from `0x00114094..0x001140BC`):**
- Within a qword (`t9 >= n`), bits are extracted from the **LSB** (`v = t8 & ((1 << n) - 1); t8 >>= n; t9 -= n`).
- When a multi-bit read straddles a 64-bit qword boundary (`t9 < n`, `need = n - t9`), the remaining `t9` bits of the **old** qword become the **HIGH** bits (`v = old_t8 << need`), and the low `need` bits of the **new** qword become the **LOW** bits (`v |= new_t8 & ((1 << need) - 1); t8 = new_t8 >> need; t9 = 64 - need`).
- A recompressor MUST implement the exact inverse of this straddle packing!

### Token Stream
Loop until `uncomp_size` bytes are written:
1. Read `1` bit (`flag`):
   - `flag == 1`: read `8` bits -> emit 1 literal byte.
   - `flag == 0`: read `dist_bits` -> `dist = val + 1`; read `len_bits` -> `length = val + 2`; copy `length` bytes byte-by-byte from `out_pos - dist` (overlapping RLE copies allowed).
2. Decompressor checks `out_pos - dist >= out_start` (error `-1`), no output overrun (error `-2`), and all input qwords consumed (`qi == disk_size // 8`, error `-3` at `0x00114034` / `0x0011AFEC`). Note: `disk_size` must match the exact qword count consumed by the stream!

## Recompression

`tools/lzss.py` uses a binary search tree per leading byte. Insert each position, including those inside matches. Keep the first longest match, replace a fully matching node with the newest occurrence, and use the in-order predecessor to remove a node with two children. A distance equal to the full window is legal.

**Verified** by comparing every rebuilt stream in `python -X utf8 tools/build.py --identity`. With zero lookahead padding alone, 122 of 142 indexed streams matched exactly. The remaining 20 differed only near EOF. The original encoder's lookahead past EOF is unknown. The decoder records candidate distances only where fewer than 17 or 33 bytes remain, depending on the parameter. The compressor computes the match length itself and accepts a recorded distance only if it yields exactly those bytes. No encoded data is copied. New data can be compressed without any hints.
