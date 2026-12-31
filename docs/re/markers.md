# Phase 5 marker disc

Run `python -X utf8 tools/marker_check.py` from the root. This builds with `tools/build.py --marker`, cold-boots PCSX2, measures the test strings against [boxes.tsv](../boxes.tsv) and runs the skill's boxes.py. It caches the disc and screen evidence locally in `work/qa/markers` and reuses matching runs. Use `--refresh` to rebuild and take every shot again. It replaces the single build ISO. For zero edits continue to use `--identity`. The marker disc is a diagnostic build. Do not distribute it.

## Reading the probes

`work/qa/markers/text.tsv` contains the drawn strings for the gate. Rows ending in #2, #3 etc. belong to the same source record. A three-digit decimal marker identifies the zero-based row in the active pack, including the four reserved entries. The number is local so it fits even next to an error code. The C strings and NetFront messages use a two-digit base-36 row number, e.g. [3Q] in setup is row 134. Tiny labels omit brackets. The W at the end checks the edge of the line. The save title is one string split at byte 26.

1,888 candidate records, 301 data records. Data stays in the original encoding. Leave the first four type_26 rows, spacers, the orphan pack, and the entire name-entry alphabet alone. The URL inserts and handle sentinels are listed in [extraction.md](extraction.md). The graphics survey is a separate inventory. Artwork still in Japanese here is phase 6 work.

## Engine

- Use the existing half-width renderer. No VWF or abbreviation needed for this spike. Index 256 starts the printable non-space ASCII range. Space uses 4002 and a break uses 4001. The font build preserves the reserved cells and pages 15–17 of the first GIF upload, including the CLUT. It resizes the text slot to a 128-byte boundary, rewrites the offsets of following slots, recompresses and verifies each changed file, and updates every referencing descriptor. The original LBA allocation suffices for this build.
- The renderer at 00106390 applies the byte at gp-7B78 after glyphs and spaces. At 00106764 we omit that addition. Before the patch a 49-letter story line advanced by 13 pixels per letter, past the right edge of the 640-pixel screen. It now advances by 10. Use 8 at scale12 and 6 at scale15. For future translation lint, use the integer part of 20 times the scale, halved with integer division, for each Latin character. Scale persists through line breaks. Color and speed are zero width. Keep the original line count or fewer and pre-wrap at words. The probes normalize effects to the layout's test scale. Preserve the actual inline controls during translation.
- At boot ovl_0 allocates a 16 KiB double buffer for the GS. The first memory-card dialog stopped inside the draw routine after 200 characters. At ovl_0+32C and +338 the allocation and initialization now both request 48 KiB. Card 039 uses the y150 variant, with seven full visible lines and a trailing break. Ordinary cards start at y180 and have six rows before the buttons. The test uses the native tall flag to preview the long dialog.
- Sony setup pools and their two external copies use their existing eight-byte aligned slots. The lobby keeps its three-byte formatting prefixes. NetFront preserves the padded variable keys and pads short records outside the quotes. The two-byte full-width form of the Latin alphabet is required for the PS2 browser. A single-byte title produced an empty field. The gate formats a fresh card, writes the save in-game, and reboots with that card to check both browser views.

## What the gate covers

The measured rows are conservative working limits for each layout, not byte capacities for the translations. The gate checks the fixed English test patterns including the separate DNAS number, setup heading and choices. For rows marked px, the project checks the test alphabet's length against the measured sample because the Japanese source has different metrics or different storage (including scrolling fields). For the system font, the sample is a stress probe, not a general proportional font engine. Check rendered ink for actual translations. Formatter samples use 16 letters for %s, 11 characters for a signed integer and 24 letters for padded NetFront substitutions. Actual service-supplied values are unknown. The original end-of-line padding in some character endings is invisible and excluded from the drawn export.

The scenes prove layouts, not every branch of every message. The offline status viewer loads the network pack and calls the game's draw routines with a sample error number without connecting to a server. Setup and the browser are reached from the Network menu. The firmware viewer substitutes the system browser for the external setup launch in emulator RAM only. No viewer or warp goes on disc. Long test lines reveal immediately for selected shots. The epilogue route advances the typewriter counter to reach the final text cards. The tests do not cover a working MMBB service, real hardware, graphics redraws, translation quality or final English line wrapping.

## Setup row roles

`NTGUI2.ELF` (LBA 1641, load address = file offset + 0xFF000) reads its strings with `get_string(index)` at 0x132DD8, where index = pointer slot + 2. The scrolling line is drawn by 0x124A88; its call sites, and the buffers they read, give the rows in `textfit.SETUP_TICKER` (plus rows 124-130). Static body lines go to 0x1262A8. Japanese length and line breaks don't tell them apart: row 39 (0x10A) is 25 characters and static, row 36 (0x110) is formatted with `snprintf` into the ticker's buffer and keeps its two line breaks.

## Save title in the BIOS browser

The title of the save (`icon.sys`, 68 bytes, line break offset at +6) was tried on edited cards in the Japanese BIOS, shots in `work/qa/icon_title/`. The browser draws two lines and at most 16 characters on each, wherever the break offset points: offset 24 gives "Twinkle Star" and "Sprites Game Dat", offset 40 "Twinkle Star Spr" and "ites Game Data". Half-width spaces count the same. Split between words, "Twinkle Star Sprites Game Data" needs 12+17 or 20+9 characters, so it can't be shown whole. The title stays "Twinkle Star Sprites Data" (12+12; D14).

## Rows in the victory bubble

The bubble of the victory quotes draws three rows of 32 letters at scale12, 29 px apart, all inside its outline; the Japanese never uses the third. Seen with `python -X utf8 tools/debug/viewtext.py win "TEXT"`, which puts any text into a type_26 box on the marker disc (emulator memory only, shot in `work/qa/viewtext/`). The typewriter was switched off for the shot.

## NetFront dialogs and labels

`tools/debug/nfdialog.lua` puts any title and text into the browser utility's own dialog (001374B0: title, text, buttons), offline and in emulator memory only. The window takes the width of its widest line and centres the title above the text, in red. "SSL Certificate", "Connection Error", "Internal Error" and "Outside line access number" all show whole, shots in `work/qa/nf_labels/`.

- Titles go to this function (792 and 800 error windows, 508) or to its sibling 001390F8 (542 certificate, 500 login), which is given a width of 494 or 560 px. They are browser_1913, 1ab5, 0581, 0167 and 01f3.
- The names in the settings lists (browser_3e43, browser_7a19) are cells of an HTML table that 0012E820 writes as `<tr><td>name</td><td>value</td></tr>`, and the neighbours in the same lists are as long ("Access phone number 1", "Server IP address").
- Buttons are different: two of 120 px side by side, so 12 letters stays the limit for the other rows of 12 bytes and less. `NETFRONT_LABELS` in `tools/textfit.py` names the rows that are no buttons.

The settings lists and the certificate window need a server or a logged-in account and were not seen on screen.

## Lobby dialogs

The network dialogs of `ovl_2` (LBA 1795273, loaded at 0x003E1E80) hold one C string a line and draw it with `0x003F6630(color, text)`; a row of `script/lobby.json` is the pointer minus 0x003E1E80. The game centres a line by its byte count: x = middle - 0.17 * K * length, with K loaded as an immediate (0x1A or 0x19) in front of three call sites. That fits a Japanese byte, 8.5 pixels wide. An English letter takes 9.9 on average, so English lines started too far right. `ENGINE` in `tools/insert.py` sets K to 0x1D at +13E88, +13F58 and +14070 (**verified** on every dialog, tour cases `dialog_*`). Centring is therefore right on average only: a line of narrow letters sits a few pixels off. The leading half-width space of `lobby_02f2b8` indented one line of a left-aligned block; the English drops it (`textfit.STRAY_PADS`).
