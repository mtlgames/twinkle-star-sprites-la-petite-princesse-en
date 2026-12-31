# Twinkle Star Sprites: La Petite Princesse English translation

Unofficial English fan translation of **Twinkle Star Sprites: La Petite Princesse** (PlayStation 2, SNK Playmore,
2005, `SLPS-25534`): the source text, redrawn graphics, and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

Complete (v1.0 release candidate). Tested in **PCSX2** (headless QA fork `qa-2` with Japanese BIOS, Software GS renderer).

| Area | Status | Notes |
|---|---|---|
| Story Mode (Prologue, Chapters 1–12, True Ending) | Translated | All dialogue, stage banners, chapter cards, and Holy Land oracle |
| Character Mode (15 endings, win quotes, continue tips) | Translated | All 15 character endings, victory quotes, and scrolling tips |
| Menus, Options, Key Assign, Ranking, Gallery UI | Translated | Mode Select, Character/Stage Select, HUD name plates, pause/abort menus |
| Tutorial (How to Play) | Translated | All speech bubbles and lesson headers |
| Staff Credits | Translated | English roles and romanized staff names (standard readings where unconfirmed) |
| Memory Card, Network Setup & NetFront UI | Translated | Save dialogs, Sony NTGUI2 setup utility, NetFront messages/pages, BIOS save titles |
| Title Logo & Texture Graphics | Translated | Redrawn English title logo and all interface texture rows (`gfx/text.tsv`), including Gallery Sound credits and Saturn opening movie caption |
| Opening Movie (`OP.PSS`) | Left in Japanese | Name captions are baked into the MPEG-2 video (D12/D15) |
| Gallery Concept Art Sketches | Left in Japanese | Handwritten Japanese artist notes on scanned art sheets kept as artwork (D11) |
| Unlockable 1996 Neo Geo Arcade Port (`NEOGEO GAME`) | Unchanged | Left as shipped on the disc |

## Base image

Requires your own clean Redump dump of the Japanese PlayStation 2 DVD (`SLPS-25534`):

- **File:** `rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso`
- **Size:** `3,698,458,624` bytes (`1,805,888` sectors)
- **CRC32:** `19DED5B8`
- **MD5:** `ae9ec06c51bc7e423ff5d3ebbbff45bd`
- **SHA-1:** `cc888fa4f70e5ddd3125443cd703759a48e460ea` (pinned in `rom.sha1`; the build refuses any other dump)

## Playing notes & known issues

- **Cold boot required:** Always boot the patched ISO from a cold start rather than loading savestates from the Japanese disc or an earlier patch version. Normal PS2 memory card saves carry over cleanly.
- **Controls:** Menu confirmation is **Circle** and cancel/back is **Cross**, matching the Japanese release.
- **Online mode:** The official KDDI Multi Matching BB / DNAS servers are closed; offline menus, setup screens, and error messages are translated.
- **PS2 BIOS save titles:** Limited by the PS2 browser to 16 characters per line, so the memory card title reads `Twinkle Star Sprites Data` (D14) and network settings read `Your Network / Configuration` (D18).
- **Opening movie & gallery art:** Name captions in `OP.PSS` and handwritten notes on scanned Gallery sketches remain in Japanese (D11, D12, D15).

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `gfx/` | Texture lettering definitions (`gfx/text.tsv`) and kept-sprite list (`gfx/kept.tsv`). |
| `fonts/` | Redistributable SIL OFL 1.1 fonts used for dialogue and redrawn graphics (`docs/fonts.md`). |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, graphics redraw, lint, QA tour, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Rebuild the disc

Needs Python 3.12+, Pillow, and your own dump of the Japanese game (`SLPS-25534`).

```sh
git clone https://github.com/mtlgames/twinkle-star-sprites-la-petite-princesse-en
cd twinkle-star-sprites-la-petite-princesse-en
# copy your dump to: rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso
python -X utf8 tools/build.py                          # build build/twinkle_star_sprites_en.iso
python -X utf8 tools/build.py --identity               # zero-edit identity rebuild and byte comparison
python -X utf8 tools/check.py                          # tests + text lint + box width gate
python -X utf8 tools/release.py --version 1.0          # full release gate, xdelta3 patch, and zip
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Credits & Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SNK Playmore's and is included only so
the translation can be checked against it. Fonts are under the SIL Open Font License 1.1 (IBM Plex Mono, Titan One,
M PLUS Rounded 1c, Crimson Text; see `docs/fonts.md`). *Twinkle Star Sprites: La Petite Princesse* is (c) SNK Playmore;
this project is unofficial and not affiliated with them. Do not share pre-patched ROMs or ISOs.

The translation was made with extensive AI assistance (Claude by Anthropic, OpenAI Codex, and Google Gemini). Corrections are very welcome.
