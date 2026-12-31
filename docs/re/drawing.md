# What is on screen: hooks for coverage and viewers

All **verified** by the tour (`tools/tour.py`): each hook's output was compared with the picture of the same frame.
`tools/debug/tour.lua` and `tools/debug/warp.lua` hold the hooks; nothing here goes on the disc.

## Text

| Address | What |
|---|---|
| `0x001054D0` | `get_string(id, slot)`; font contexts at `0x002EC150 + slot * 0x24` |
| `0x00106390` | draws one type_26 string; the typewriter adds a letter every 6 frames |
| `0x003F6630` (`ovl_2`) | draws one line of a network dialog, see [markers.md](markers.md), "Lobby dialogs" |
| `0x003F8C70` (`ovl_2`) | DNAS error screen: a0 = label row 10 or 11, a1 = number, a2 = message row |

Victory quotes: eight for each character, rows 4+8c to 11+8c of the pack, c = the character byte (game + 0x8C for player 1,
+ 0x8D for player 2). Order of the characters, 0 to 14: Load Ran, Till, Time, Yanyan, Gaogao, Viel, Do Edge, Ritam,
Mikoto, Dark Ran, Maru, Memory, Freesia, Liz, Ciel.

## Sprites

- `0x0011D430(a0 = time, a1 = layout, a2 = animation, a3 = matrix, ..)` plays an animation of a layout. **a2 is an animation number, not a sprite number**: a coverage log taken there names the wrong sprites.
- `0x0011E738` runs once for each part of it: a1 = the part (byte 4 type, half 6 number; type 3 = another animation, 4 to 7 = a sprite), t1 = the layout, t2 = its sprite list + 8. This is the place to log what was drawn.
- The game often copies a sprite's 16-byte **record** (four words: address and buffer, size, position, palette) over a placeholder before it draws. So the record names the picture, not the sprite's number; `tour.lua` logs records. A sheet can also hold one picture twice, or show it through several sprites with other palettes: `gfx.Sheet.twins` redraws all of them and `tour.copies()` counts any of them as shown.
- `0x001155A0(a0)` uploads a texture slot. Several slots share one GS address, so the last upload tells which picture a sprite shows.
- Layout: +8 animation table (relative), +12 sprite list. Offsets in the animation table count from the table, a track's from its animation.

## Containers with the offset table at the end

Most 2D files start with their offset table. In seven files the first word points to a table at the end of the file
(`gstex.tail_table`): 1726657, 1726964, 1727363, 1727655, 1728093, 1728368 (no sprites) and 1729510, the whole battle
display (262 sprites, one 8-bit texture). The phase-1 survey skipped them all. A sweep of every file shows no other
layout that is in neither `gfx/text.tsv` nor `gfx/kept.tsv`.

## Battle display (1729510)

- Name plates: 16 records of 94x13, x = 1, y = 16 k. Only sprite 1 is drawn (animation 22). `ovl_3` 0x003EFD00 to 0x003EFDA4 copies the record of the player's character over it: record numbers are halfwords at `0x00440AC8` + 2 (character + 1).
- For player 2 the plate moves right by the byte at `0x00440AE8` + character, so every name ends at the same place. A name of another width needs another byte: `gfx.hud_shifts` computes them, `ENGINE` in `tools/insert.py` writes them.
- The plates were in Latin letters already, but spelled ten names differently from the glossary (LOADRUN, YAN-YAN, GAO-GAO, VIERU, DO-EDDI, RYETAM, DARKRUN, MARUU, RYEZ, SIERU). `gfx.hud_names` builds the glossary's names from the plates' own letters (D17).
- Signs (READY, WINNER!, ..): table at `0x00440DD0`, 12 bytes each (layout, texture slot, animation), shown by `0x003F5868(a0 = side, 2 for both, a1 = sign, a2 = 0)`. 138 is READY; 196 is the lost-connection sign, called from 0x003E4DE8.

## Menus and the network, offline

- `ovl_2` menus (`MENU=n`): 3 mode, 4 character, 5 versus character, 6 continue, 7 option, 8 ranking, 9 challenger, 10 to 12 network, 14 lobby, 15 error dialog, 16 gallery, 17 network ranking, 18 Sony settings. The number is the byte `0x0029CD99`; poking it while GAME is chosen on the title opens that menu with the loaded save.
- Network task states (`NETSTATE`): 7 file select, 8 player data, 9 room list, 10 lobby, 11 rank assessment. The byte `0x0029F0C1` is the room (0 to 4, NEOGEO LAND 1 to 5) that the lobby writes in its title.
- Lines that the code centres by hand (`addiu a2, zero, x` before the call of `0x00106390`): the "DNAS" status screen in `ovl_2` at 0x003F90C8, 0x003F90F4 and 0x003F9124, the lost line at 0x003F8F38, and "PRESENTED BY SNK PLAYMORE" in `ovl_4` at 0x003E4F04. `ENGINE` in `tools/insert.py` holds the x for the English widths; change it when the text changes.
- Initials of the default ranking: `SLPS` file offset 0x17E15C and on, 12 bytes a row, one byte a letter (A = 1).
- Sony's setup utility: `0x0012BA88` opens its dialog; string index = (pointer slot - 0x17FE38) / 4 + 2.
- Continue screen: records of 16 bytes at 0x003FEEF0 (`ovl_2`): layout (set at run time), texture slot, animation, slot. The five tips are those from 0x003FEF10 on; `tools/debug/tip.lua` (`TIP=0..4`) shows any of them. The strip repeats a tip every 266 px, the first one every 410 px.
- The SHOCK! stickers (animation 42 of 1730928, 37 and 38 of 1731596, 49 and 50 of 1733731, 44 of 1738640) are never played by their chapters.
