# Disc Layout, Executables, File System & Free Space

## Prior Work
- **Verified (web search, 2026-12-30):** No complete standalone English translation patch or public unpacker exists for *Twinkle Star Sprites: La Petite Princesse* (PS2, `SLPS-25534`, SNK Playmore, 2005). Only partial fan video translations exist.
- Official / community character romanizations are recorded in `glossary.md` as translation proceeds (per D2: official English names where they exist, else earlier patch, else Hepburn without macrons).

## Media & Disc Header
- **Format:** PS2 DVD-5 (`MODE1/2048`), ISO9660 + UDF 1.02 (**verified** via `rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso`).
- **Size:** `3,698,458,624` bytes = `1,805,888` sectors (`0x0DC720000` bytes).
- **ISO9660 PVD (LBA 16):** `vol_space = 1,805,888` sectors, `vol_id = ""`.
- **UDF 1.02 AVDP:** LBA `256` and trailing AVDP at LBA `1,805,887` (**verified**).
- **`SYSTEM.CNF` (LBA 467, 77 B):**
  ```
  BOOT2 = cdrom0:\SLPS_255.34;1
  VER = 1.03
  VMODE = NTSC
  HDDUNITPOWER = NIC
  ```

## Disc Sector Map (**verified**)
| LBA Range | Size | Contents |
|---|---|---|
| `0` – `466` | 0.91 MB | ISO9660 & UDF 1.02 filesystem descriptors |
| `467` – `121,965` | ~237 MB | ISO9660/UDF visible files (main ELF, IRX drivers, NetFront, NTGUI2, bonus Neo Geo port) |
| `121,966` – `1,499,999` | **2.69 GB** | **All `0x00` padding (1,378,034 empty sectors)** |
| `1,500,000` – `1,696,712` | 384.2 MB | Hidden raw-LBA audio/BGM/voice streams (866 ADPCM entries indexed by `SLPS_255.34` at `0x13ECF0`) |
| `1,696,713` – `1,795,639` | 193.2 MB | Hidden raw-LBA game assets: 166 indexed files + 1 unreferenced file (`LBA 1747957`) — movies, overlays, textures, text/fonts, 3D models, soundbanks |
| `1,795,640` – `1,805,886` | **20.0 MB** | **All `0x00` padding (10,247 empty sectors)** |
| `1,805,887` | 2 KB | Trailing UDF 1.02 AVDP |

> **Critical for Phase 3 (Identity Build) & Patching:** Because `LBA 1,500,000..1,795,639` are NOT listed in ISO9660/UDF and are read directly by hardcoded LBA tables via `IRX/FILECTRL.IRX`, any ISO rebuild MUST preserve both the ISO9660/UDF descriptors AND the raw LBA outer data region (either by in-place sector patching / appending to free space + updating `FileEntry` LBAs, or rebuilding with `mkps2iso` + splicing the outer region).

## Executables on Disc (**verified**)
1. **`SLPS_255.34`** (LBA `468`, `1,839,184` B): Main game EE R5900 ELF (uncompressed, stripped section headers).
   - `e_entry = 0x00100000`, `_gp = 0x002A3D00` (set at `0x0010002C`).
   - `PH[0]`: file `0x001000..0x19D131` -> RAM `0x00100000..0x0029C131` (code `0x00100000..0x0023D2E0`, rodata/data/tables `0x0023D300..0x0029C131`).
   - `.bss` zeroed at startup (`0x00100000..0x00100028`): `0x0029C140..0x003E1E70`.
   - `PH[1]`: file `0x19DE80..0x1C1000` -> RAM `0x003E1E80..0x00405000` (`0x23180` B). Initial boot overlay occupying the shared overlay slot `0x003E1E80` (loads `System2D` at `LBA 1715800` and initializes subsystems).
   - **Heap:** initialized up to `0x01F00000` (32 MB EE RAM).
2. **`IRX/FILECTRL.IRX`** (LBA `4644`, `10,228` B): Custom IOP file-control module (`PS2LIB_Filectrl`) performing raw-LBA DVD reads and 16-byte header checksum verification.
3. **`TWINKLE.ELF`** (LBA `3366`, `2,375,348` B) + **`TWINKLE/*`** (`BIOS.BIN`, `TWINKLE.BIN`, `TWINKLE.NGF`, `TWINKLE.NGT`, `TWINKLE.AFS` 202 MB): Bonus unlockable 1996 Neo Geo *Twinkle Star Sprites* arcade port running in an SNK Neo Geo emulator (`NEOGEO GAME` on title menu). `TWINKLE.ELF` has 0 Shift-JIS strings and 0 TIM2 files (**verified**).
4. **`NTGUI2.ELF`** (LBA `1641`, 3.53 MB) + **`NTCNFBIN/*`**: Sony official PS2 Network Configuration Utility (UTF-8 strings in `SLPS_255.34` `0x180375..0x19D131` belong to the embedded `netcnfif`/network setup library).
5. **`NF25_CD.ELF`** (LBA `119617`, 4.81 MB) + **`NF/*`** (`NF/MESSAGE.INI` 31.6 KB CP932, `NF/*.TM2`): ACCESS NetFront 2.5 web browser for KDDI Multi Matching BB (defunct online service).

## Overlay Architecture (**verified**)
`SLPS_255.34 @ 0x00100598` loads one of 5 compressed overlays from the table at `0x0023D300` (file `0x13E300`) into the shared overlay address **`0x003E1E80`**:

| Index | Table Offset | LBA | Disk Size | Uncompressed Size | Role |
|---:|---|---:|---:|---:|---|
| 0 | `SLPS+0x13E300` | `1795268` | 1,112 B | 1,368 B | Splash/boot logo runner (loads `LBA 1715540`) |
| 1 | `SLPS+0x13E310` | `1795269` | 7,640 B | 18,864 B | Opening movie & title screen (loads `LBA 1715655` + `LBA 1696795` `.PSS`) |
| 2 | `SLPS+0x13E320` | `1795273` | 153,544 B | 208,152 B | Main menus: Mode/Char/Stage Select, Option, Ranking, Gallery, Network/Lobby (20 `FileEntry`s + 121 SJIS strings) |
| 3 | `SLPS+0x13E330` | `1795348` | 583,880 B | 5,159,060 B | Main game engine: Battle, Story Mode ch1–12, How-to-Play, Win Quotes, Prologue (`+0x00000..+0x65000` code/data, `+0x80000..end` zero `.bss`; 123 `FileEntry`s) |
| 4 | `SLPS+0x13E340` | `1795634` | 10,664 B | 18,720 B | Story True Ending, Staff Credits, 15 Character Mode Endings (34 `FileEntry`s) |

## Raw-LBA `FileEntry` Descriptor Format (**verified**)
Verified from `SLPS_255.34 @ 0x001192F8` (master loader) and `0x00119360..0x001193B8`. Every raw-LBA asset is described by a 16-byte struct:
```c
struct FileEntry {
    uint32_t comp_param;   // +0x00: LZSS bit widths: (len_bits << 8) | dist_bits (0x0000 if raw)
    uint32_t size_flags;   // +0x04: bits 4..31 = uncompressed size; bit 3 (0x8) = has 16B checksum hdr; bits 0..1 (0x1) = LZSS compressed
    uint32_t lba;          // +0x08: starting DVD LBA
    uint32_t disk_size;    // +0x0C: payload byte size on disc (EXCLUDING the 16-byte header when bit 3 is set!)
};
```
- **Audio table:** `SLPS_255.34` file `0x13ECF0..0x142310` (`vaddr 0x0023DCF0`), 866 entries (`LBA 1500002..1696694`, ending at `1696713`), `comp_param = 0`, `flags = 0`, `uncomp = disk_size`.
- **Non-audio files:** 166 unique LBAs across `SLPS_255.34` + `ovl_0..4` covering `LBA 1696713..1795640` with only one 13-sector gap (`LBA 1747957..1747969`, an unreferenced compressed `type_26` pack).

### English build (phase 7)

`tools/insert.py` writes script and textures: a changed file stays at its LBA while it fits its sectors, else it moves to the zero tail and every copy of its descriptor follows (no file has needed to). `MESSAGE.INI` (LBA 118517, ISO9660) is rebuilt at its old size: the English payloads are shorter in total, so the file ends in blank lines. `tools/verify_build.py` reads the disc back and fails on a changed sector or byte outside the script slots, descriptors, engine patches and the redrawn or repacked files.

### Identity rebuild (phase 3)

`tools/disc.py` lists the exact table offsets. `Disc(iso)` takes an open binary file, reads the ELF and five overlays, and checks that the indexed assets and orphan cover sectors 1,500,002 through 1,795,639 without overlaps or gaps. To read an asset by LBA, use `entry = disc.entries[lba]` followed by `entry.unpack(entry.read(iso))`. The 1,055 table records reference 1,032 unique LBAs. Rewrite every copy before recompressing the containing overlay.

**Verified** with `python -X utf8 tools/build.py --identity`. The build regenerates all 143 LZSS streams and 162 FILECTRL headers, rewrites the tables, then streams the DVD with those files and the rebuilt ELF at their original LBAs. Headerless streams, ISO9660/UDF metadata, padding (including nonzero sector tails) and the two sectors before the first indexed stream pass through verbatim. The command compares the output file to the original in 4 MiB chunks. It rejects size or content changes. Relocation for future edits remains untested.

**Inferred** for the orphan at LBA 1,747,957, which lacks a loader record. Its header checksum matches a 26,160-byte payload. The final section starts at `0x28280`, and decoding to the aligned end at `0x282C0` (164,544 bytes) gives an exact recompression. Reading all zero padding bits as tokens adds six spurious bytes. The unreferenced pack has no verified runtime length.

## Free Space (**verified**)
- **DVD disc free space (plenty for growing any compressed text/graphics/overlay pack):**
  - `LBA 121,966` – `1,499,999`: **2.69 GB** of zeroed sectors (note: keep `SLPS_255.34` and ISO9660 files untouched unless growing ELF).
  - `LBA 1,795,640` – `1,805,823`: **~20.0 MB** of contiguous zeroed sectors right after `ovl_4` (same outer CAV zone, ideal for relocated/grown assets!).
- **EE ELF / RAM free space (for VWF or debug code hooks):**
  - Inside `SLPS_255.34`: file gap `0x19D131..0x19DE80` (`3,407` bytes between `PH[0]` and `PH[1]`), or `PH[0]` can be extended slightly (updating `.bss` zero-loop start at `0x00100000` if needed), or unused/debug print buffers in `SLPS_255.34` (must be verified with a write watch before reusing).
  - **Candidate (guess):** `0x00100000` startup zeroes `0x0029C140..0x003E1E70`, and `0x003E1E80` holds overlays; adding a small 3rd `PT_LOAD` ELF segment (or appending to unused space below stack at e.g. `0x01FC0000` — verify with PCSX2 memory map before using) gives clean code-hook space without moving any existing `SLPS_255.34` addresses.
