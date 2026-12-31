# Reading the Japanese script

Run `python -X utf8 tools/extract.py --check` from the repo root. It verifies the dump hash, decodes the original DVD with `tools/disc.py`, checks the source fields in `script/*.json` and scans SLPS plus the 167 non-audio entries. No phase 1 scratch files are required. Without `--check` the extractor writes only missing JSON files. It never rewrites a translation. The target column defaults to `en` (see `--lang`).

## What the rows mean

Each row has a stable ID, source text in `jp`, a translation column, a provisional box group, space for a measured limit (`max`), a status and notes. Preserve leading and trailing spaces, including full-width blanks. Use the ID as the key. Several short Japanese fragments recur in different contexts. Skip `status: data` during marking and translation.

| Bank | Rows | To translate | Original location |
|---|---:|---:|---|
| 34 live type_26 packs | 1,125 | 959 | LBA and string number in each ID |
| unused | 8 | 0 | Orphan at LBA 1747957 |
| lobby | 144 | 129 | ovl_2 at LBA 1795273 |
| setup | 278 | 277 | SLPS plus both NTGUI2 copies |
| save_title | 1 | 1 | SLPS file offset 0x149C60 |
| debug | 53 | 0 | SLPS diagnostic pools |
| browser | 580 | 522 | NF/MESSAGE.INI at LBA 118517 |
| utility | 23 | 23 | NF25_CD.ELF at LBA 119617, NF/CONFIG.INI, two ICON.SYS (added in phase 8) |
| **Total** | **2,212** | **1,911** | **114,361 bytes across the primary records** |

Phase 5 identified 15 more data rows. Both 未登録 values are six-byte comparison keys at 0x3F079C, 0x3F08D8 and 0x3F48DC. NetFront message 513 is a URL and messages 3000–3011 are URL keyboard inserts. Preserve these and the 128-byte padded NetFront substitution tokens. See [marker measurements](markers.md).

## type_26

`ptr` and `offset` are byte positions in the decompressed file. The 32-bit value at `ptr` is relative to the start of the text slot. `size` includes the end word. The checker requires each pointer to land exactly after the preceding terminator, starting immediately after the pointer array. Only zero padding shorter than 128 bytes may follow. All 51,480 stream bytes including the unused pack roundtrip through the local `tools/tbl.py`. The four reserved rows per bank, all nine name-entry rows at LBA 1750144 and 21 prologue/credit spacers are data. Preserve the runtime tables and spacers when designing the marker build.

`tools/font.py` maps screen coordinates back to nibbles of the first GIF upload, starting 112 bytes into the font slot. `python -X utf8 tools/extract.py --sheets` uses Pillow to write four numbered glyph keys in `work/`. Each block in `tbl/glyphs.txt` follows one sheet, 25 characters per full row, left to right. The order is live half-width, live full-width, unused half-width, unused full-width. Cells with identical pixels share a transcription. Local code order constrains the merged order and the extractor checks a fingerprint of each sheet. Distinct bitmaps in different packs can denote the same character.

`tbl/controls.tbl` uses file byte order. A space or ideographic space represents its corresponding space word. `{br}` is a line break. The integers in `{colorN}`, `{scaleN}` and `{speedN}` are zero-based indices into the engine arrays. The JSON omits the final `{end}`. Add it exactly once when encoding. The checker rejects unknown byte escapes. Roundtrip proves byte identity. The Unicode transcription is a visual reading cross-checked against local character order and dialogue, so verify ambiguous names against the credits and art during translation.

## Other encodings

- `offset` is relative to the file named in the table above. For C strings, `size` includes any prefix and one terminating NUL. Keep the eight lobby descriptions' three-byte `prefix` (`0b3237`, stored as hex) before the CP932 text. Check the actual pointer order before joining fragments. Several messages run backwards in file order.
- `slots` lists file offsets of pointer words. The lobby has 195 such references in the table region, including five to three empty strings. Add 0x3E1E80 to a lobby offset for the runtime address. Direct uses outside that table need separate handling, including the MMBB error format at 0x2EF98 and the icon title. The 64 kana conversion pairs and three keyboard layouts are data.
- Each Sony setup pool has 332 pointers in the 0x530 bytes preceding it. Add 0xFF000 to a file offset for a runtime address. The verifier matches every label and pointer in all three copies, including 29 references to an empty label. `copies` maps ISO LBA to the corresponding string offset. For pointer locations, shift the SLPS slots by the difference between the pool bases (SLPS 0x180368, LBA 1641 0x347258, LBA 13196 0x3470D8). Preserve literal line breaks within these UTF-8 records.
- Browser offsets and sizes describe the quoted CP932 payload only. Preserve the numeric key, quotes, trailing comments, blank lines and original line endings. These messages belong to the external NetFront utility for the defunct service. Extraction does not establish offline reachability.

## The network browser's own text (bank `utility`)

`NF25_CD.ELF` (LBA 119617, 4,809,136 bytes) writes its error pages, the page that asks for a provider setting and a few download messages itself, outside `NF/MESSAGE.INI`. Phases 1 to 7 missed them because a dump of plain Japanese strings shows only half: **from the marker `:-p &^0#x;` to the end of a string the two halves of every byte are exchanged** (0x5B is stored as 0xB5), and the links `[ネットワークを切断し..]` lie behind it. `extract.nf_swap` turns such a string over; `extract.py` fails if the executable holds a marked string with Japanese that is in no row.

- A row is one piece of text of a page: `string` = file offset of the C string it lies in, `used` = its length, `room` = its slot with the padding zeros. The English of all pieces of a string has to fit in `room` - 1 (`insert.browser_string` checks).
- `utility_config` is a name in `NF/CONFIG.INI` (LBA 118480) that the browser puts into message 5516 for `<NETWORK_CONNECTION_CONFIGURATION>`. The file keeps its size.
- `utility_icon` is the title in `NETICON/ICON.SYS` (LBA 5004) and `CNF/ICON.SYS` (LBA 15581), the icon of the network settings file on a memory card: 68 bytes at +192, halfword at +6 = byte where the second line starts.
- Japanese that stays, because no screen shows it: console logs, the test page `SAMPLE1.HTM`, the input method's dictionary from 0x3F9C00 on and the keyboard's alphabet.

The marker build leaves this bank alone.

## Limits

The independent scan looks for the three observed digit-table signatures at any alignment, known names and varied kana runs. It identifies GS IMAGE payloads using the GIFtag transfer length. It cannot find every code-built label, isolated short string or unknown encoding. Drawn text and movies are separate work in [graphics.md](graphics.md). It does not scan the ISO9660 files (NetFront, NTGUI2). The count excludes the browser executable's internal dictionary and diagnostics, Sony input conversion data, the bonus arcade ROM and drivers. No marker build or in-game fit check is implied by extraction.
