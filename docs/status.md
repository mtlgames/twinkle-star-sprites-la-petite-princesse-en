# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next. No build yet.
- **Done:** phase 0 (2026-12-30): repo wired, guard blocks the canary, PCSX2 QA fork qa-2 boots the original dump, takes input and runs Lua (`emu.py --selfcheck`), `tools/routes/boot.txt` reaches the title menu from a cold boot. `tools/doctor_check.py` is the phase's check.
- **Next:** phase 1. First facts seen on the disc and in the boot runs:
  - PS2 DVD, `SYSTEM.CNF` boots `SLPS_255.34` (1.8 MB). Also on the disc: `TWINKLE.ELF` (2.4 MB) with `TWINKLE/TWINKLE.AFS` (202 MB) and `BIOS.BIN`, `TWINKLE.BIN`, `TWINKLE.NGF`, `TWINKLE.NGT` (names suggest the original arcade game in an emulator: a guess); the NetFront browser (`NF25_CD.ELF`, `NF/`, with text in `NF/MESSAGE.INI`); the network setup tool (`NTGUI2.ELF`, `NTCNFBIN/`, `FONTS/`).
  - The dump is 3.7 GB, but `iso9660.py list` shows about 250 MB of files, ending near LBA 122,000: find where the rest lives (raw LBA reads, a second volume, UDF only, or padding).
  - First text on screen is the memory card dialogue (small fixed-width font, red and pink graphic captions such as はい/いいえ). The opening movie shows Japanese character names over the art; the title logo is Japanese.
- **Open bugs:** none.
- **Waiting on the user:** nothing blocking. Not checked: keyboard input in the windowed emulator (`tools/pcsx2/`), because no window was opened during the unattended run; headless input works.
