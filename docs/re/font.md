# Fonts & Rendering Pipeline

The phase 5 [marker build](markers.md) uses native half-width cells, starting at index 256, and removes extra tracking in the scaled renderer. See [font provenance](../fonts.md) and [box measurements](../boxes.tsv). The original hook survey below describes the unmodified game.

All addresses and layout constants below are **verified** from `SLPS_255.34` disassembly (`0x00105CA0..0x00106880`) and pixel-exact decoding of `lba_1744029.bin` (`work/extract/preview/mc_1744029_perfect.png`).

## 1. Per-Pack Subsetted Bitmap Font (`type_26` Text Engine)
Every `type_26` text pack ships a companion GS texture slot (`slot[T+1]`) containing two GIF transfers:
- Transfer 0: `dbp = 0x2300`, `dbw = 9`, `576×64` `PSMCT32` (`147,456` B = 18 GS pages).
- Transfer 1: `dbp = 0x2540`, `dbw = 2`, `128×32` `PSMCT32` (`16,384` B = 2 GS pages).

### GS Texture Format (`TEX0` at `SLPS_255.34 @ 0x00241470`, file `0x142470`)
- `TEX0 = 0x20049E066942A300` (**verified**):
  - `TBP0 = 0x2300`
  - `TBW  = 10` (`640` px = 5 `PSMT4` pages wide)
  - `PSM  = 0x14` (`PSMT4`, 4bpp indexed)
  - `TW = 10` (`1024`), `TH = 9` (`512`) -> active canvas `640×384` (pages `0..14`)
  - `CBP = 0x24F0` (inside page 15), `CPSM = 0` (`PSMCT32`), `CSM = 0` (`CSM1`), `CSA = 0`

### 16-Color CLUT (`CBP = 0x24F0`, **verified**)
- Indices `0..7`: White `(255, 255, 255)` with 8-level anti-aliased GS alpha (`0, 20, 36, 64, 83, 96, 108, 127` in GS 0..128 scale -> `0, 40, 72, 128, 166, 192, 216, 254` in 0..255).
- Indices `8..15`: Solid black `(0, 0, 0, 128)` (unused in glyph bitmaps except occasional `0xF` markers).
- Text colors (`0x4005..0x400E`) are applied via GS vertex RGBA modulation (`0x00105F58..0x00105F78`, `0x00106580..0x001065A4`).

### Cell Grid & Font Slots (`_gp - 0x7ee0` = `0x0029BE20`, file `0x19CE20`, **verified**)
The engine supports 2 font slots initialized at `0x001060F0`:
- **Slot 0 (`0x002EC150`, primary font used by all 34 packs):**
  - Full-width cell (`0x8000 | idx`): **`20×18` px**, `cols = 32` (`32 × 20 = 640` px), `rows = 24` (`24 × 18 = 432` px; max 768 glyphs).
  - Half-width cell (`0x0000 | idx`): **`10×18` px**, `cols = 64` (`64 × 10 = 640` px), `rows = 24`.
- **Slot 1 (`0x002EC174`, larger font slot):**
  - Full-width cell: **`28×26` px**, `cols = 22`, `rows = 17`.
  - Half-width cell: **`14×26` px**, `cols = 44`, `rows = 17`.

### English Font & VWF Plan (for Phase 5 Engine Spike)
- **Native half-width support:** The renderer ALREADY draws `0x0000..0x3FFF` as `10×18` px half-width glyphs with half-width advance (`$s1 = cell_w / 2 + tracking`, `0x00105EC4`, `0x00106008`), AND the auto-wrapper (`0x001055A8`) and width measurer (`0x00105CA0`) already count half-width glyphs as width `1` vs full-width `2`!
- **Optional VWF hook:** If proportional widths are desired (or needed for tight boxes), the advance sites are cleanly isolated in `SLPS_255.34`:
  - `0x00106008` (unscaled draw, `addu $v0, $v0, $s1`)
  - `0x00106680..0x00106764` (scaled draw)
  - `0x00105CF4` (width measurer)
  - `0x001055A8` (word/line wrapper — currently wraps per character using kinsoku; English will pre-wrap cleanly in the build tool and/or disable mid-word auto-wrap).
- Because each pack has its own `640×384` `PSMT4` font atlas, we can generate a clean, anti-aliased 8-level alpha English font (using an OFL font committed under `fonts/` per `graphics.md`) into row 0–1 of every pack's font atlas (only 96 ASCII glyphs = `1.5` rows of the 64-col half-width grid!).

## 2. Sony System Font (`JAPANESE.PF`)
Used only for Network/Lobby Shift-JIS messages (`ovl_2.bin`) and `netcnfif` UTF-8 setup messages (`SLPS_255.34`):
- `LBA 1793842` (`2,607,936` B, `ovl_2+0x1E070`): `OSD font ver0.1` (`JAPANESE.PF`, differs by 300 bytes from ISO9660 `/FONTS/JAPANESE.PF`).
- `LBA 1795116` (`131,072` B, `SLPS+0x19CE30`): Exact copy of `/FONTS/UCS2JIS.BIN`.
- `LBA 1795180` (`131,072` B, `ovl_2+0x1E080`): Exact copy of `/FONTS/JIS2UCS.BIN`.
- Already supports ASCII natively!
