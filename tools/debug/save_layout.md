# Save File Layout (`BISLPS-25534TwSt`)

All offsets and checksum logic below are **verified** from `SLPS_255.34` (`0x0010F048` pack, `0x0010F16C` unpack, `0x001157E0` CRC-32, `0x00117BA8` load check, `0x00248FA0` descriptor) and a game-written PS2 Memory Card (`work/saves/base.ps2`).

## PS2 Memory Card Container
- Standard 8 MB Sony PS2 Memory Card image (`8,650,752` bytes = `16,384` raw pages × `528` bytes = `512` B data + `16` B ECC).
- Directory: `/BISLPS-25534TwSt/`
  - `BISLPS-25534TwSt`: `1,544` bytes (`8`-byte header + `0x600`-byte payload)
  - `icon.sys`: `964` bytes
  - `twinkle.ico`: `30,076` bytes
- Every modified 512-byte page MUST have its 16-byte spare area updated with Sony PS2 Hamming ECC (`4 × 3` bytes for each 128-byte chunk + 4 zero bytes; implemented in `tools/debug/save.py`).

## Save File Header (`0x000..0x007`, 8 bytes)
| Offset | Size | Field | Notes |
|---:|---:|---|---|
| `+0x000` | 4 | `crc32` | Standard IEEE CRC-32 (`zlib.crc32(payload) & 0xFFFFFFFF`), verified by `0x001157E0` |
| `+0x004` | 1 | `valid` | Must be non-zero (`0x01`), checked at `0x00117C00` |
| `+0x005` | 3 | `pad` | `00 00 00` |

## Payload (`0x000..0x5FF`, `1,536` bytes -> EE RAM `0x0032A860`)
| Offset | Size | EE RAM Target | Field |
|---:|---:|---|---|
| `+0x000` | `0x54` (84 B) | `0x0029EFA0` | **7 Ranking Entries** (12 bytes each): `u32 score`, `u8 name[3]` (`1='A'..26='Z'`), `u8 pad`, `u8 stage`, `u8 unk`, `u8 char_id`, `u8 pad` |
| `+0x054` | 1 | `0x0029F000` | **Unlock Flags Byte 0**: bit 0=`+0x97` (Story clear), bit 1=`+0xB4`, bit 2=`+0xB5` (Story opponent 1), bit 3=`+0xB6` (Story opponent 8), bit 4=`+0xB7` (`0x97 & 0xB9`), bit 5=`+0xB8` (`0x97 & 0xB9 & 0xBB & 0xBA` full unlock / NEOGEO / Gallery), bit 7=`0x80` (key-assign valid flag; must stay set) |
| `+0x055` | 1 | `0x0029F000` | **Unlock Flags Byte 1**: bit 0=`+0xB9` (Char 0 clear), bit 1=`+0xBB` (Char 8 clear), bit 2=`+0xBA` (Char 1 clear) |
| `+0x056` | `0x0A` (10 B) | `0x0023DCB8` | P1 Key Assign (loaded only if `+0x054 & 0x80`) |
| `+0x060` | `0x0A` (10 B) | `0x0023DCC2` | P2 Key Assign (loaded only if `+0x054 & 0x80`) |
| `+0x400` | `0x08` (8 B) | `0x0029C148` (`_gp - 0x7BB8`) | **Option Settings** (defaults: `02 02 02 01 01 01 01 01`: difficulty, CPU level/speed, rounds, sound/BGM/SE, vibration, autosave) |
