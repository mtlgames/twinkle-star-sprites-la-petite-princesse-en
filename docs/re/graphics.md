# 2D Graphics Format & Graphics-Text Survey

## 1. 2D Asset Container & GS Texture Format (**verified**)
All 2D menus, HUDs, portraits, banners, logos, how-to-play screens, and fonts share one container format:
1. **Top-level offset table:** `uint32_t offs[N]` where `N = offs[0] // 4`. Zero entries are empty slots.
2. **2D Layout Slot (`80 02 C0 01 ...` = `640×448`):**
   - `+0x00`: `uint16_t screen_w (640), screen_h (448)`
   - `+0x0C`: `uint32_t off_tex` -> points to `uint32_t tex_count, pad`, followed by `tex_count` 16-byte sprite texture records:
     ```c
     struct SpriteTex {
         uint64_t tex0;        // GS TEX0 register (TBP0, TBW, PSM, TW, TH, CBP, CPSM, CSM, CSA)
         uint16_t u0_12_4;     // U pixel coord << 4
         uint16_t v0_12_4;     // V pixel coord << 4
         uint16_t width;       // sprite width in px
         uint16_t height;      // sprite height in px
     };
     ```
3. **GS Texture Slots (VIF `DIRECT` / GIF `IMAGE` packets):**
   - Start with 16-byte DMA+VIF tag: `dma_qwc (u16), 0, dma_id (0x10/0x60), ..., vif_cmd (0x50 = DIRECT)`.
   - Contain standard GS `BITBLTBUF` (`0x50`), `TRXPOS` (`0x51`), `TRXREG` (`0x52`), `TRXDIR` (`0x53`), followed by GIF `IMAGE` tag (`FLG=2`) and raw `PSMCT32`-swizzled GS VRAM data (`DPSM=0`).
   - All indexed textures (`PSM=0x13` `PSMT8` and `PSM=0x14` `PSMT4`) are pre-swizzled into `PSMCT32` pages on disc for fast GS DMA upload, with `CSM1` RGBA32 CLUTs embedded in the same VRAM upload.
   - **Verified exact unswizzle formulas** (tested to 0-pixel error on `lba_1744029.bin`, `lba_1715800.bin`, `lba_1747970.bin`, `lba_1750390.bin`, `lba_1729637.bin`, `lba_1730641.bin`, `lba_1748091.bin`):
     - `PSMCT32` upload: standard GS 64×32 page (`BLOCK32`, `COL32`).
     - `PSMT8` readback: 128×64 page (`BLOCK32`), 16×4 columns with `swap = 4` when `((y + 2) >> 2) & 1 == 1` (i.e. `(col & 1) ^ (sy >> 1)`).
     - `PSMT4` readback: 128×128 page (`BLOCK4`), 32×4 columns with `swap = 4` when `(col & 1) ^ (sy >> 1) == 1`, `nib = (sy >> 1) + 2 * (ex >> 3)`.
     - `CSM1` CLUT: `blk = ((i>>4)&1) | (((i>>7)&1)<<1)`, `col = (i>>5)&3`, `rc = (i>>3)&1`, `cx = i&7`.

## 2. Graphics-Text Survey (**verified** via static sweep of all 166 non-audio files + `ocr_jp.py` + emulator tour)

Per D5, all Japanese titles, menus, banners, buttons, and cards are **in scope** (original Japanese title logo stays only if no official English version exists — note that the original *Twinkle Star Sprites* has an official English logo, and this PS2 title logo already includes English `TWINKLESTAR SPRITES` / `La Petite Princesse` subtext; we will redraw the katakana `ティンクルスター スプライツ` in Phase 6).

### In-Scope Japanese Texture Elements (redrawn in phase 6, re-imported in phase 7)

`gfx/text.tsv` holds the exact place, the Japanese and the English of every row; `tools/gfx.py` draws it into the
container (`gfx.patched(lba)` gives the build the new bytes). `gfx:GROUP` names the group that redraws a row
(`logo` is drawn by code). Rows were found or corrected in phase 6 with the exact decoder `tools/gstex.py`; the phase-1
survey had missed G16 to G20, G22 to G25 and parts of G07, G09, G12, G13 and G15, and misread several texts.

| ID | Screen / Scene | Disc File (LBA) | Slot(s) | Japanese text | Status |
|---|---|---|---|---|---|
| `G01` | Boot notice (ACCESS NetFront) | 1715540 (`ovl_0`) | 1 | 本製品のネットワーク機能は株式会社ACCESSの…登録商標です。 (3 lines) | `gfx:legal` |
| `G02` | Title logo | 1715655 (`ovl_1`) | 1 | ティンクルスター スプライツ | `gfx:logo` |
| `G03` | Memory card dialog | 1744029 (`SLPS`) | 3 | 差込口1, はい, いいえ (lit and dim) | `gfx:card` |
| `G04` | Mode select badges | 1747970 (`ovl_2`) | 1 | VSモード, キャラクターモード, ストーリーモード | `gfx:mode` |
| `G05` | Stage name plates | 1748091 (`ovl_2`) | 1 | the 6 realm names | `gfx:stage` |
| `G06` | Stage select cards | 1748091 | 21-26 | the same names below each picture (slot 20 is the English "CharacterSelect") | `gfx:stage` |
| `G07` | Character/stage select | 1748091 | 28 | 1P/2P join prompts, 勝率, ランク, 25 rank names beside their icons | `gfx:select` `gfx:rank` |
| `G08` | Character name plates | 1748091 | 29-58 | epithet and name, 15 characters x 2 colour sets (slot 59 has none) | `gfx:plate` |
| `G09` | Continue screen tips | 1749984 (`ovl_2`) | 4, 6-9 | 5 tips. Slot 8 is shown from x=72, which hides Ｂボタンの | `gfx:continue` |
| `G10` | Option, key assign | 1750390 (`ovl_2`) | 2 | 2 questions (one twice), はい, いいえ, 4 button names in 17 cells | `gfx:option` |
| `G11` | Pause menu | 1729637 (`ovl_3`) | 1 | 4 items, the quit question, はい, いいえ, each large and small | `gfx:pause` |
| `G12` | Line error in battle | 1729679 (`ovl_3`) | 19 | 通信エラーです。対戦を中断し、ネオジオランドに戻ります。しばらくお待ちください。 | `gfx:network` |
| `G13` | How-to-play tutorial | 1730641 (`ovl_3`) | 1-6 | all 38 lines of Freesia and Buber (slots 1-5: 13, 2, 3, 12, 8), the tag -講義CHU!- (5 copies), 9 bubble labels: 52 of the 77 sprites, the rest is art | `gfx:lesson` |
| `G14` | Story stage banners, time card | 1730928-1738640 (`ovl_3`) | 4 (chapter 6: 5 and 4) | realm name of each chapter; ～１時間後～ in chapter 6 (1734548). The true ending has no banner (its last card is G24) | `gfx:story` |
| `G15` | Network file select, rank result | 1793442 (`ovl_2`) | 3, 4 | 2 captions; ランク認定, ランクが上がりました/下がりました, 25 large rank names | `gfx:network` `gfx:rank` |
| `G16` | Network menu and lobby | 1793442 | 1 | 12 buttons, 5 room titles, はい, いいえ, 対戦拒否, ランク, 勝率, 26 rank names beside their icons | `gfx:network` `gfx:rank` |
| `G17` | Handle entry keys | 1793442 | 2 | ひらがな, カタカナ, 英数, クリア, キャンセル, 決定, 3 states each | `gfx:network` |
| `G18` | Speed/Shot cards | 1748091 | 2-17 | shot type line, 1P and 2P card of 16 characters | `gfx:select` |
| `G19` | Challenger screen | 1749852 (`ovl_2`) | 2, 3 | name plate of Freesia, the character the file is delivered with | `gfx:plate` |
| `G20` | Gallery sketches | 1750563 (`ovl_2`) | 1-37 | handwritten notes on the artists' sheets | kept (D11) |
| `G21` | Opening movie | 1696795 (`.PSS`) | video | name captions of the cast | kept (D12) |
| `G22` | SHOCK! sticker in story scenes | 1730928, 1731596, 1733731, 1738640 (`ovl_3`) | 11, 13, 6, 7 | ガーン！ | `gfx:scene` |
| `G23` | Voice at the holy land, chapter 5 | 1733731 | 32, 20 | この先は、聖なる地「プルマージュ」・・ and 4 more lines; slot 20 holds the same lines once more | `gfx:scene` |
| `G24` | Last card of the true ending | 1740726 (`ovl_3`) | 32 | おしまい (sprite 12) | `gfx:scene` |
| `G25` | Mode descriptions | 1747970 (`ovl_2`) | 2 | 3 descriptions, the two-controller note | `gfx:modetext` |
| `G26` | Name plates of the battle display | 1729510 (`ovl_3`) | 2 | Latin already; ten names spelled differently from the glossary ([drawing.md](drawing.md)) | `gfx:hud_names` (D17) |
| `G27` | Gallery sound credits & Saturn opening movie caption | 1750563 (`ovl_2`) | 40-66 | セガサターン版オリジナルオープニングアニメ, アレンジ / 作曲 credits | `gfx:gallery` |

### Checked & Confirmed English / No Japanese Text
- `lba_1715800.bin` (`System2D`): `NOW LOADING` and star transitions — English/art only.
- `lba_1750167.bin` (`ovl_2`): `Ranking` header, alphanumeric bitmap font, character icons — English only.
- `lba_1723863..1726486` (`ovl_3`, 15 files): in-battle character effects and face cut-ins, art only (all decoded with `gstex.py`).
- `lba_1739256.bin` (`ovl_3`, Win Quotes): `WINNER!`, `TRY NEXT STAGE...`, `CHALLENGER`, English stylized A–Z alphabet — English only (quotes themselves are `type_26` text).
- `lba_1739371..1740578` (`ovl_3`, 36 `GS_TEX_ONLY` files): 6 win-screen backgrounds (`WINNER` ticker) + 30 character win portraits — art/English only.
- `lba_1740614.bin` (`ovl_3`, Prologue): Background art only (narration is `type_26` text).
- `lba_1742835.bin` (`ovl_4`, Credits): `THE END` + `☆TWINKLESTAR SRITES☆ ~La Petite Princesse~` + dancing character sprites — English (credits list is `type_26` text).
- `lba_1742949..1743961` (`ovl_4`, 15 Character Endings): Ending art & mini-icons only (text is `type_26`).

- Files without a sprite table (3D models, stage and win pictures, 1715825..1723379, 1728859..1729452, 1730446, 1730533, 1739371..1740614): seen as grey index images, art only; 1795263 is the DNAS logo.

### Slots, sprites and palettes (**verified** by eye on every edited sheet, and by the tests in `tests/test_gfx.py`)
Several slots load to the same GS address (block 8960), so a sprite record alone doesn't say which slot holds its
picture. `gstex.Container.fitting` gives a sprite to the slots that hold its texels and whose block at the palette's
address is a palette (`Slot.is_palette`: highest alpha exactly 128); the tutorial and the battle sheet needed an
explicit list (`RUNS`). `gfx/kept.tsv` lists, by container and slot, every sprite that no row of `gfx/text.tsv` draws,
each seen by eye; `python -X utf8 tools/gfx.py coverage` fails when a sprite is in neither table. Palettes lie in the unused blocks at the end of a slot, so
`gfx.py` checks after each redraw that no palette and no sprite outside the edited areas changed. Some pictures exist
twice in one sheet (`1750390`, `1793442`): `Sheet.twins` edits all copies.

### Special Cases (Documented for Phase 6 / Decisions)
1. **Gallery Concept Art (`lba_1750563.bin`, `ovl_2`, 66 slots):** Unlockable production character design sheets and enemy concept sketches with handwritten Japanese artist annotations (e.g. `攻撃時`, `このワッカは回っています`, `発光点滅している`). Kept as artwork (D11).
2. **MPEG-2 `.PSS` Movies (`LBA 1696795` Opening 36.6 MB; `LBA 1752977` Gallery 1997 Anime Movie 79.0 MB):**
   - `LBA 1696795` (Opening): Motion-graphics intro with music and baked-in Japanese character names/titles (`天界ツインズ マルー＆ソラン`, `ドラゴン・トラッパー リアリー・リーズ`, etc.).
   - `LBA 1752977` (Gallery Bonus): Original 1997 *Twinkle Star Sprites* Saturn/DC anime opening movie.
   - **Patch-size note (`patchaudit.py`):** Re-encoding 37 MB + 79 MB MPEG-2 streams would carry >100 MB of re-encoded video in the xdelta patch (failing `patchaudit.py`'s 16 MB limit). If English subtitles/captions are added to the movies, prefer a **runtime EE overlay** on top of the MPEG player (0 MB video bloat) rather than re-encoding the `.PSS` files!
3. **External NetFront Browser Textures (`NF/*.TM2`):** Part of the defunct KDDI Multi Matching BB browser (`NF25_CD.ELF`), unreachable offline.
