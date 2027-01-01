# Twinkle Star Sprites: La Petite Princesse — English Translation (v{VERSION})

Unofficial English fan translation patch for **Twinkle Star Sprites: La Petite Princesse** (PlayStation 2, SNK Playmore, 2005, `SLPS-25534`).

This archive contains the `xdelta3` patch and this README only — **no game data or pre-patched ISO is included**. You must supply your own clean dump of the Japanese DVD.

## Translation status

| Area | Status | Notes |
|---|---|---|
| Story Mode (Prologue, Chapters 1–12, True Ending) | Translated | All dialogue, stage banners, chapter cards, and the Holy Land oracle |
| Character Mode (15 endings, win quotes, continue tips) | Translated | All 15 character endings, victory quotes, and scrolling tips |
| Menus, Options, Key Assign, Ranking, Gallery UI | Translated | Mode Select, Character/Stage Select, HUD name plates, pause/abort menus |
| Tutorial (How to Play) | Translated | All speech bubbles and lesson headers |
| Staff Credits | Translated | English staff roles and romanized names (see Known Issues) |
| Memory Card & Network Setup / NetFront UI | Translated | Save dialogs, Sony setup utility, NetFront messages/pages, BIOS save titles |
| Title Logo & Texture Graphics | Translated | Redrawn English logo and all interface lettering (`gfx/text.tsv`) |
| Opening Movie (`OP.PSS`) | Left in Japanese | Character name captions are baked into the MPEG-2 video (all names appear in English in Character Select) |
| Gallery Concept Art Sketches | Left in Japanese | Handwritten artist notes on scanned concept sheets are kept as original artwork |
| Unlockable 1996 Neo Geo Arcade Port (`NEOGEO GAME`) | Unchanged | Left as shipped on the disc (already uses English HUD/menus) |

## Base image & checksums

Apply the patch to a clean Redump-verified Japanese DVD image (`Twinkle Star Sprites - La Petite Princesse (Japan).iso`, `SLPS-25534`):

- **Original ISO:** {BASE} (MD5 `ae9ec06c51bc7e423ff5d3ebbbff45bd`)
- **Patched ISO:** {PATCHED}

## How to apply the patch

Use **xdelta3** (3.1.0 or later) or **Delta Patcher** (`xdelta3` GUI):

```sh
xdelta3 -d -s "Twinkle Star Sprites - La Petite Princesse (Japan).iso" TwinkleStarSprites_LaPetitePrincesse_EN_v{VERSION}.xdelta twinkle_star_sprites_en.iso
```

Verify that the resulting `twinkle_star_sprites_en.iso` matches the patched size, CRC32, and SHA-1 above.

## Playing notes

- **Cold boot required:** Always boot the patched ISO from a cold start. Do not load savestates created on the Japanese disc or on an earlier version of this patch (savestates hold old VRAM and text pointers). Normal PS2 memory card saves work across builds.
- **Controls:** Menu confirmation uses **Circle** and cancel/back uses **Cross**, matching the original Japanese PS2 release.
- **Tested emulator:** Verified on **PCSX2** (headless QA fork `qa-2`, Software GS renderer, Japanese PS2 BIOS `ps2-0230j-20080220.bin`). Not tested on a real PlayStation 2.

## Known issues & intentional choices

- **Opening movie captions:** The Japanese character name captions in the opening FMV are encoded directly into the MPEG-2 video stream and are left as-is to avoid bloating the patch with re-encoded video.
- **Gallery artist sketches:** Handwritten Japanese notes on the scanned concept art sheets in Gallery mode are kept intact as artwork.
- **Online Network mode:** The official KDDI Multi Matching BB / DNAS servers are permanently closed, so online matchmaking and network ranking cannot connect. Offline setup menus, error dialogs, and browser prompts are translated.
- **PS2 BIOS save titles:** The PS2 system browser enforces a 16-character-per-line display limit, so the memory card save title is shown as `Twinkle Star Sprites Data` (and `Your Network / Configuration` for network settings). In-game dialogs use the full wording.
- **Staff credit romanizations:** Staff names without a published official English spelling use standard Japanese readings.

## Credits & licence

- **Original game:** *Twinkle Star Sprites: La Petite Princesse* (c) SNK Playmore (2005). This is an unofficial fan translation and is not affiliated with SNK Playmore.
- **Source & tools:** English translation and build tools are released under the MIT licence. See the repository for full reverse-engineering notes, script files, and build instructions.
- **Fonts (SIL Open Font License 1.1):** IBM Plex Mono SemiBold, Titan One, M PLUS Rounded 1c (ExtraBold & Medium), and Crimson Text SemiBold.
- **AI assistance disclosure:** This translation and its build/QA tooling were produced with extensive AI assistance. Bug reports and wording corrections are welcome on the project's GitHub Issues page.

Do not distribute pre-patched ISOs or copyrighted game files.
