# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| [disc.md](disc.md) | Disc layout, ISO9660+UDF, raw-LBA outer filesystem (`1500000..1795640`), ELFs, 5 overlays, `FileEntry` format, free space | verified |
| [compression.md](compression.md) | `FILECTRL.IRX` 16-byte checksum header + `SLPS_255.34` 64-bit bitwise LZSS (`0x040C`/`0x040D`/`0x050D`) | verified |
| [text.md](text.md) | `type_26` text engine (`0x001054D0..0x00106880`), control codes (`0x4000..0x402C`), all 34 live text packs (1,125 strings) + ELF/overlay plaintext strings | verified |
| [extraction.md](extraction.md) | Script format, glyph transcription, pointer coverage, executable copies and extraction limits | roundtrip verified |
| [markers.md](markers.md) | English half-width disc, measured groups, offline network and BIOS viewers, gate limits | PCSX2 probes |
| [font.md](font.md) | Per-pack `PSMT4` `640×384` font atlas (`20×18` / `10×18` cells), `CSM1` CLUT, native half-width & VWF hook sites, `JAPANESE.PF` | verified |
| [drawing.md](drawing.md) | Draw routines to hook for text and sprite coverage, containers with their table at the end, battle display and signs, menu and network state numbers | verified |
| [graphics.md](graphics.md) | 2D layout (`8002c001`) + VIF/GIF GS texture format, exact `PSMT8`/`PSMT4` swizzle, graphics-text survey (`G01`-`G21`) with what redraws each row & `.PSS` movies | verified |
