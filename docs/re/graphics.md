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

### In-Scope Japanese Texture Elements (must be redrawn in English in Phase 6 & re-imported in Phase 7)

| ID | Screen / Scene | Disc File (LBA) | Slot(s) | Format | Japanese Text Observed | Notes |
|---|---|---|---|---|---|---|
| `G01` | Boot Logos (ACCESS NetFront) | `lba_1715540.bin` (`ovl_0`) | slot 1 | `PSMT8` 640×448 | `本製品のネットワーク機能は株式会社 ACCESS の NetFront® を搭載しています。NetFront® は、株式会社 ACCESS の日本国における登録商標です。` | Legal notice below NetFront logo (slots 2–5 ADX/GameSyncSDK/KDDI/SNK are already English) |
| `G02` | Title Screen Logo | `lba_1715655.bin` (`ovl_1`) | slot 1 | `PSMT8` | `ティンクルスター スプライツ` (title logo) | Menu items (`GAME`, `OPTION`, `NETWORK`, `GALLERY`, `NEOGEO GAME`, `PRESS START BUTTON`) are already English |
| `G03` | Memory Card Dialog UI | `lba_1744029.bin` (`SLPS`) | slot 3 | `PSMT4` 384×256 | `MEMORY CARD 差込口1`, `はい`, `いいえ` (selected & unselected) | `OK` / `CANCEL` already English; change `差込口1` -> `SLOT 1`, `はい`/`いいえ` -> `YES`/`NO` |
| `G04` | Mode Select Badges | `lba_1747970.bin` (`ovl_2`) | slot 1 | `PSMT8` | `ストーリーモード`, `キャラクターモード`, `VSモード` | Circular badges (already have small English `STORY MODE`, `CHARACTER MODE`, `VERSUS MODE` above the Japanese) |
| `G05` | Stage Names Sheet | `lba_1748091.bin` (`ovl_2`) | slot 1 | `PSMT8` | `天使の国 プルマージュ`, `星界の国 ル・モーンド・デレーヴ`, `水界の国 アクエリス`, `雲界の国 クラウディア`, `森の国 フォーレット`, `悪魔の国 ディアブール` | Stage title plates used on select/transition screens |
| `G06` | Stage Select Cards (×6) | `lba_1748091.bin` (`ovl_2`) | slots 20–25 | `PSMT8` | Same 6 stage names baked onto bottom banner of each stage preview card | 6 cards (`森の国 フォーレット`, `悪魔の国 ディアブール`, `雲界の国 クラウディア`, `水界の国 アクエリス`, `天使の国 プルマージュ`, `星界の国 ル・モーンド・デレーヴ`) |
| `G07` | Char/Stage Select & Rank UI | `lba_1748091.bin` (`ovl_2`) | slot 28 | `PSMT8` | `1Pスタートボタンを押すと1P乱入開始!!`, `2Pスタートボタンを押すと2P乱入開始!!`, rank names (`初級星`, `1級星`–`9級星`, `初段星`–`9段星`, `名人星`, `達人星`, `星帝`, `星神`, `星界王`, `超新星`) | Difficulty labels & `Stage Select`/`Random` already English |
| `G08` | Character Select Name Plates (×31) | `lba_1748091.bin` (`ovl_2`) | slots 29–59 | `PSMT8` | Japanese character titles & names below portraits (e.g. `プリンセスナイト ロードラン`, `モンスターハンター ヴィル・ア・ルゥ`, `恋の天使 マルー&ソラン`, `ドラゴンジャンパー ヤン・ヤンユン`, etc.) | 31 portrait slots (all playable characters + variants); also check slots 2–17 (`PSMT8` 6-page slots) in Phase 6 |
| `G09` | Continue & Gameplay Tip Banners | `lba_1749984.bin` (`ovl_2`) | slots 4, 6 (check all 9) | `PSMT8` | Japanese line under `PUSH O BUTTON to CONTINUE GAME`; gameplay tip `あいての攻撃ザコを連爆で返そう！` (and check slots 1–9 for additional tip banners) | Countdown numbers 0–20 already English |
| `G10` | Option & Key Assign UI | `lba_1750390.bin` (`ovl_2`) | slot 2 | `PSMT8` 640×384 | `ランキングデータを消去しますか？` (×2), `初期設定にもどしますか？`, `ボム`, `ショット`, `ショット連射`, `表示物切替`, `はい`, `いいえ` | Option menu main labels (`OPTION MODE`, `KEY ASSIGN`, `SOUND`, etc. in slot 1) are already English |
| `G11` | Battle Pause Menu | `lba_1729637.bin` (`ovl_3`) | slot 1 | `PSMT8` 640×448 | `プレイを再開する`, `キャラクターセレクトに戻る`, `モードセレクトに戻る`, `タイトルに戻る`, `プレイを中断してよろしいですか？`, `はい`, `いいえ` (both large and small text sets) | `PAUSE` header is already English |
| `G12` | Battle HUD Network/Abort Prompt | `lba_1729679.bin` (`ovl_3`) | slot 19 | `PSMT8` 256×576 | `中断し…`, `よろしいですか？`, `メインセレクトに戻ります。しばらくお待ちください。`, `はい`, `いいえ` | All other battle banners (`BOSS ATTACK`, `DOUBLE KO`, `FEVER!`, `NORMAL ATTACK`, `READY`, `ROUND`, `WON`, `LOST`) are already English |
| `G13` | How-to-Play Tutorial (`HOWTO2D`) | `lba_1730641.bin` (`ovl_3`) | slots 1, 5, 6 (check all 6) | `PSMT8` | All tutorial speech bubbles (e.g. `ピンチの時は「ボム」を使って緊急回避できるのです`, `オーブが現れたらチャンスですわ！…`, `これを「フィーバー」と言うのですな`, `さすがフリージア様です！ガカー！`, etc.) + control tags (`ボム長`, `早口`, etc.) | Entire tutorial dialogue is texture-drawn, not `type_26` |
| `G14` | Story Chapter Stage Banners (×11) + Time Card (Ch 6) | `lba_1730928.bin` – `lba_1738640.bin` (`ovl_3`) | slot 4 (each) | `PSMT8` | Stage title banners on Ch 1–5, 7–12 (`悪魔の国 ディアブール`, `水界の国 アクエリス`, `森の国 フォーレット`, `天使の国 プルマージュ`, `星界の国 ル・モーンド・デレーヴ`, `雲界の国 クラウディア`); Ch 6 (`lba_1734548.bin`) has **`～１時間後～`** time card | Check remaining slots of all 12 story packs + `lba_1740726.bin` (True Ending) during Phase 6 to ensure no extra intertitle cards are missed |
| `G15` | Network File Select & Rank Titles | `lba_1793442.bin` (`ovl_2`) | slots 3, 4 | `PSMT8` | `接続プロバイダー設定を選択してください`, `接続機器設定`; `ランク認定`, `ランクが下がりました`, `ランクが上がりました`, `初級星`, `1級星`–`9級星`, `初段星`–`9段星`, `名人星`, `達人星`, `星帝`, `星神`, `星界王`, `超新星` | `Network File Select` header & button legend already English |

### Checked & Confirmed English / No Japanese Text
- `lba_1715800.bin` (`System2D`): `NOW LOADING` and star transitions — English/art only.
- `lba_1749852.bin` (`ovl_2`): `CHALLENGER` banner — English only.
- `lba_1750167.bin` (`ovl_2`): `Ranking` header, alphanumeric bitmap font, character icons — English only.
- `lba_1723863..1726486` (`ovl_3`, 15 files): In-battle character 2D effects & face cut-ins — art only (verified on char 0 `lba_1723863.bin`).
- `lba_1739256.bin` (`ovl_3`, Win Quotes): `WINNER!`, `TRY NEXT STAGE...`, `CHALLENGER`, English stylized A–Z alphabet — English only (quotes themselves are `type_26` text).
- `lba_1739371..1740578` (`ovl_3`, 36 `GS_TEX_ONLY` files): 6 win-screen backgrounds (`WINNER` ticker) + 30 character win portraits — art/English only.
- `lba_1740614.bin` (`ovl_3`, Prologue): Background art only (narration is `type_26` text).
- `lba_1742835.bin` (`ovl_4`, Credits): `THE END` + `☆TWINKLESTAR SRITES☆ ~La Petite Princesse~` + dancing character sprites — English (credits list is `type_26` text).
- `lba_1742949..1743961` (`ovl_4`, 15 Character Endings): Ending art & mini-icons only (text is `type_26`).

### Special Cases (Documented for Phase 6 / Decisions)
1. **Gallery Concept Art (`lba_1750563.bin`, `ovl_2`, 66 slots):** Unlockable production character design sheets and enemy concept sketches with handwritten Japanese artist annotations (e.g. `攻撃時`, `このワッカは回っています`, `発光点滅している`). Treat as scanned production artwork or decide whether to translate clean typed labels (`攻撃時`) vs leave handwritten designer notes intact (note in `docs/decisions.md` before Phase 6 if any stay Japanese).
2. **MPEG-2 `.PSS` Movies (`LBA 1696795` Opening 36.6 MB; `LBA 1752977` Gallery 1997 Anime Movie 79.0 MB):**
   - `LBA 1696795` (Opening): Motion-graphics intro with music and baked-in Japanese character names/titles (`天界ツインズ マルー＆ソラン`, `ドラゴン・トラッパー リアリー・リーズ`, etc.).
   - `LBA 1752977` (Gallery Bonus): Original 1997 *Twinkle Star Sprites* Saturn/DC anime opening movie.
   - **Patch-size note (`patchaudit.py`):** Re-encoding 37 MB + 79 MB MPEG-2 streams would carry >100 MB of re-encoded video in the xdelta patch (failing `patchaudit.py`'s 16 MB limit). If English subtitles/captions are added to the movies, prefer a **runtime EE overlay** on top of the MPEG player (0 MB video bloat) rather than re-encoding the `.PSS` files!
3. **External NetFront Browser Textures (`NF/*.TM2`):** Part of the defunct KDDI Multi Matching BB browser (`NF25_CD.ELF`), unreachable offline.
