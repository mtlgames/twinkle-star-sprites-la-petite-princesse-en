# Text Engine, Encoding, Control Codes & Text Ranges

All text-engine details below are **verified** from `SLPS_255.34` disassembly (`0x001054D0..0x00106888`), font atlas decoding, and emulator runs (`work/qa/recon_story/`).

## 1. Main Game Text Format (`type_26` Packs)
Dialogue, story narration, victory quotes, character endings, staff credits, memory card prompts and some network dialogs use one binary text format embedded inside compressed asset containers.

### Container Layout
Each container starts with a 4-byte-aligned offset table (`offs[0] // 4` slots). A text pack has two adjacent slots:
- `slot[T]`: **Text table** (`type_26`):
  ```c
  struct TextTable {
      uint16_t num_strings;         // +0x00 (n1)
      uint16_t num_glyphs;          // +0x02 (n2, both widths in the companion font atlas)
      uint32_t offsets[num_strings];// +0x04 (byte offsets from start of TextTable; offsets[0] == 4 + n1*4)
      // Followed by uint16_t code streams, each terminated by 0x4000
  };
  ```
- `slot[T+1]`: **Companion subsetted 4bpp font atlas** (`PSMT4`, `640×384`, see `docs/re/font.md`).

### Reserved Strings `0..3` (**verified**: `0x00106150..0x00106198`)
Every `TextTable` reserves its first 4 strings for runtime tables (loaded into the `0x24`-byte font context at `0x002EC150`):
- `str[0]` (`+0x10`): Half-width number table (`0123456789-.`, used by number formatter `0x00105A00..0x00105C1C`).
- `str[1]` (`+0x14`): Full-width number table (`０１２３４５６７８９－．`).
- `str[2]` (`+0x18`): Line-end kinsoku table (checked by `0x00105508` during auto-wrap `0x001055A8`).
- `str[3]` (`+0x1C`): Line-start kinsoku table (checked by `0x00105558`).
- Content starts at index **`4`**. This includes layout spacers and the name-entry alphabet.

### 16-Bit Character & Control Code Encoding (**verified**: `0x001055A8..0x00106858`)
Every element in a string is a single little-endian `uint16_t`. **No control code takes extra arguments.**

| Code Range | Meaning | Width (in half-cells) | Verified At |
|---|---|---:|---|
| `0x0000`–`0x3FFF` | **Half-width glyph index** into companion font atlas (`10×18` px cell, 64 cols/row) | `1` (`10` px) | `0x00105F90`, `0x001065EC` |
| `0x8000`–`0xBFFF` | **Full-width glyph index** (`code & 0x3FFF`, `20×18` px cell, 32 cols/row) | `2` (`20` px) | `0x00106020`, `0x001066A8` |
| `0x4000` | End of string (`<end>`) | `0` | `0x001055F8`, `0x0010678C` |
| `0x4001` | Newline (`\n`) | reset X | `0x00105EF0`, `0x001064B8` |
| `0x4002` | Half-width space (` `) | `1` | `0x00105F1C`, `0x00106504` |
| `0x4003` | Full-width space (`　`) | `2` | `0x00105F30`, `0x00106538` |
| `0x4005`–`0x400E` | Set RGBA text color (10 entries at `0x002413D0`) | `0` | `0x00105F44`, `0x0010656C` |
| `0x400F`–`0x4022` | Set float text scale (20 entries at `0x002413F8`: `1.0`..`2.0`, `0.9`..`0.5`) | `0` | `0x001065A8..0x001065D0` |
| `0x4023`–`0x402C` | Set typewriter speed (10 entries at `0x00241448`: `6, 128, 64, 32, 16, 8, 6, 4, 2, 1`) | `0` | `0x001067D8..0x00106858` |

#### Color Table (`0x002413D0`, file `0x1423D0`)
`0x4005`: `(0,0,0,128)` black; `0x4006`: `(128,128,128,128)` white/neutral; `0x4007`: `(65,22,0,128)` brown; `0x4008`: `(0,51,102,128)` blue; `0x4009`: `(0,0,80,128)` dark blue; `0x400A`: `(205,73,117,128)` pink; `0x400B`: `(43,0,43,128)` purple; `0x400C`: `(124,0,0,128)` red; `0x400D`: `(20,61,24,128)` green; `0x400E`: `(47,47,47,128)` gray.

#### Per-Pack Glyph Encoding Strategy
Each pack has its own local glyph table. The header's second count includes both widths. The initial survey counted 980 distinct 20×18 cells, some holding pairs of narrow glyphs. Extracting by actual code width gives **919 full-width and 64 half-width bitmaps** across the 34 live packs. The orphan uses a different font with 49 full-width and 27 half-width bitmaps. See [extraction.md](extraction.md) for the transcription and coverage tests.

For English insertion (Phase 5+), every pack's font atlas can hold a single uniform English half-width (or VWF) ASCII font in indices `0x0000..0x005F` (only 96 glyphs, ~1.5 rows of the `64×24` half-width grid!).

### Complete Inventory of All 34 Live (+ 1 Unreferenced) `type_26` Text Packs (**verified**)
Total: **34 live packs, 1,125 strings**. Beyond the first four entries per pack there are 989 rows, including 9 alphabet rows and 21 spacers. This leaves 959 rows for translation.

| LBA | Owner Ref | Text Slot | Font Slot | `n1` (Strings) | `n2` (Glyphs) | Content |
|---:|---|---:|---:|---:|---:|---|
| `1730928` | `ovl_3+0x619B0` | 1 | 2 | 32 | 208 | Story Mode Chapter 1 |
| `1731596` | `ovl_3+0x619C0` | 1 | 2 | 29 | 171 | Story Mode Chapter 2 |
| `1732222` | `ovl_3+0x619D0` | 1 | 2 | 34 | 217 | Story Mode Chapter 3 |
| `1732944` | `ovl_3+0x619E0` | 1 | 2 | 43 | 217 | Story Mode Chapter 4 |
| `1733731` | `ovl_3+0x619F0` | 1 | 2 | 39 | 209 | Story Mode Chapter 5 |
| `1734548` | `ovl_3+0x61A00` | 1 | 2 | 30 | 178 | Story Mode Chapter 6 |
| `1735143` | `ovl_3+0x61A10` | 1 | 2 | 42 | 239 | Story Mode Chapter 7 |
| `1735914` | `ovl_3+0x61A20` | 1 | 2 | 33 | 174 | Story Mode Chapter 8 |
| `1736602` | `ovl_3+0x61A30` | 1 | 2 | 36 | 179 | Story Mode Chapter 9 |
| `1737383` | `ovl_3+0x61A40` | 1 | 2 | 23 | 158 | Story Mode Chapter 10 |
| `1737936` | `ovl_3+0x61A50` | 1 | 2 | 38 | 210 | Story Mode Chapter 11 |
| `1738640` | `ovl_3+0x61A60` | 1 | 2 | 27 | 173 | Story Mode Chapter 12 |
| `1739256` | `ovl_3+0x62440` | 1 | 2 | 124 | 399 | Character Victory Quotes (all characters) |
| `1740614` | `ovl_3+0x628C0` | 0 | 1 | 31 | 187 | Story Mode Prologue / Opening Narration |
| `1740726` | `ovl_4+0x3C80` | 1 | 2 | 87 | 302 | Story Mode True Ending Cutscene |
| `1742835` | `ovl_4+0x3CD0` | 0 | 1 | 88 | 308 | Staff Credits (D3: translate to English) |
| `1742949` | `ovl_4+0x3B50` | 1 | 2 | 21 | 157 | Character Mode Ending 01 (Load Ran) |
| `1743042` | `ovl_4+0x3B60` | 1 | 2 | 15 | 146 | Character Mode Ending 02 |
| `1743115` | `ovl_4+0x3B70` | 1 | 2 | 18 | 137 | Character Mode Ending 03 |
| `1743174` | `ovl_4+0x3B80` | 1 | 2 | 20 | 170 | Character Mode Ending 04 |
| `1743242` | `ovl_4+0x3B90` | 1 | 2 | 21 | 159 | Character Mode Ending 05 |
| `1743313` | `ovl_4+0x3BA0` | 1 | 2 | 17 | 156 | Character Mode Ending 06 |
| `1743384` | `ovl_4+0x3BB0` | 1 | 2 | 21 | 176 | Character Mode Ending 07 |
| `1743456` | `ovl_4+0x3BC0` | 1 | 2 | 21 | 164 | Character Mode Ending 08 |
| `1743527` | `ovl_4+0x3BD0` | 1 | 2 | 18 | 156 | Character Mode Ending 09 |
| `1743603` | `ovl_4+0x3BE0` | 1 | 2 | 26 | 171 | Character Mode Ending 10 |
| `1743677` | `ovl_4+0x3BF0` | 1 | 2 | 15 | 147 | Character Mode Ending 11 |
| `1743749` | `ovl_4+0x3C00` | 1 | 2 | 18 | 146 | Character Mode Ending 12 |
| `1743815` | `ovl_4+0x3C10` | 1 | 2 | 16 | 142 | Character Mode Ending 13 |
| `1743881` | `ovl_4+0x3C20` | 1 | 2 | 22 | 162 | Character Mode Ending 14 |
| `1743961` | `ovl_4+0x3C30` | 1 | 2 | 18 | 159 | Character Mode Ending 15 |
| `1744029` | `SLPS+0x19CFB0` | 0 | 1 | 43 | 231 | Memory Card System Dialogs |
| `1750144` | `ovl_2+0x1C9E0` | 0 | 1 | 13 | 312 | Name entry character tables only |
| `1795244` | `ovl_2+0x1E110` | 0 | 1 | 46 | 184 | Network / Lobby System Dialogs |
| `1747957` | *(unreferenced)* | 0 | 1 | 8 | 76 | Unused/orphaned pack in 13-sector gap `1747957..1747969` |

## 2. Plaintext Strings in Executables & Overlays (**verified**)
1. **`SLPS_255.34`:**
   - `0x149C60` (CP932 Shift-JIS): `'ティンクルスタースプライツ　ゲームデータ'` — PS2 Memory Card save icon title (`icon.sys`).
   - Three CP932 diagnostic pools starting at `0x17E598`, `0x17F710`, `0x17FCC0`. 53 entries including ASCII, all data.
   - `0x180368..0x187337` and `0x19D0D8..0x19D130` (UTF-8). 277 Sony setup labels and messages plus the shared empty string. The initial survey started inside the first message.
2. **`ovl_2.bin` (`LBA 1795273`):**
   - The pools from `+0x2E9E0` through `+0x30397` hold 143 CP932 strings, including 131 prompts, labels and fragments. The gaps contain binary structures. Use the exact ranges in `tools/extract.py`.
   - `+0x300F0`, `+0x301D0`, `+0x302B0` are the keyboard layouts. The kana conversion table at `+0x1D6E0` holds 64 byte-swapped CP932 pairs.
3. **External Utility Executables (out of main game loop, defunct online):**
   - `NF/MESSAGE.INI` (`31,646` B, CP932) + `NF25_CD.ELF`: ACCESS NetFront 2.5 browser.
   - `NTGUI2.ELF` + `NTCNFBIN/*`: Sony Network Configuration Utility.
   - `TWINKLE.ELF`: 0 Shift-JIS strings (**verified**); runs the Neo Geo original arcade ROM.
