# Skill gotchas

One line each: the reference file it belongs in, then the fact.

- `platform-ps2.md` — The GS CLUT can occupy part of the same GIF transfer as the glyphs. Clearing all of transfer 0 made every letter invisible on SLPS-25534.
- `platform-ps2.md` — Test many visible glyphs together. SLPS-25534's 16 KiB double-buffered boot draw list overflowed on the fourth full English row, even though each row fit.
- `emulator-qa.md` — On PCSX2 qa-2 a second run in the same output directory reused the formatted card. Use an isolated fresh card to test icon.sys changes, then pass that card to the BIOS browser.

- `pipeline.md` §Extract: a printable-only scan skipped eight SLPS-25534 lobby descriptions beginning with 0B 32 37. Check nonprinting prefixes and pointer targets, including references to empty strings inside apparent padding.
- `platform-ps2.md`: in PSMT4 texture uploads, palette patterns can decode as printable CP932 kana runs. Check hits against the GS IMAGE tag's NLOOP qword count before treating them as script.

- `pipeline.md` §Identity: a greedy longest match can still have different distances near EOF. For SLPS-25534, retain the original tie choices only within the final incomplete lookahead, checking each against the new match bytes and length.

- `emulator-qa.md`: PCSX2 QA fork qa-2 exited 1 once with an empty `log.txt`, after frame 2244 (opening movie) of a run that had formatted the card and created a save; two 3,700-frame runs through the same movie without a save were clean. Not reproduced; repeat a failed run once before looking for a game bug.
- `platform-ps2.md`: `emu.py`'s fresh memory card is unformatted for this game: creating save data asks to format first, with the cursor on No (Left, then Circle).
- `setup.md`: `doctor.py`'s `rom_sha1` reads the whole dump with `read_bytes()`, so a 3.7 GB DVD image fails with `MemoryError` when RAM is short. Skill not changed; `tools/doctor_check.py` swaps in the streaming hash of `tools/check_rom.py`. Fix there: `hashlib.file_digest`.
- `setup.md`: emulator slots are shared by every project on the machine (`waiting for a free emulator slot`), so a run's wall time says little about the game.
- `emulator-qa.md`: `scene_states.py regen --jobs 4` on `pcsx2-headless` qa-2 hit 2/53 intermittent exit-1 runs (no `final.png`, `log.txt` stopped mid-run); retrying with `--jobs 2 --resume` passed 55/55 cleanly. Prefer `--jobs 2` for PS2 parallel batches.
- `graphics.md` §Survey: a survey by OCR and screenshots missed about a third of the texture text on this PS2 disc (network menus, shot cards, tips, a name plate on a screen marked "English only"). Decode every container with the exact codec and look at every sheet before calling a file clean.
- `platform-ps2.md`: 2D slots of several sizes share one GS address, so a sprite record fits more than one slot. Neither the slot's size nor its range decides: the right slot is the one whose palette block really is a palette (highest alpha exactly 128, more than one colour). Where two slots still pass, list the pairs by hand after looking. Check after an edit that no palette block changed.
- `graphics.md` §Survey: a table of redrawn sprites says nothing about the sprites it leaves out. Keep a second list of every undrawn sprite, looked at one by one, and let a check fail when a sprite is in neither (`gfx.py coverage`, `gfx/kept.tsv`): it turned up a SHOCK! sticker, a speech and "The End" after two passes by eye.
- `translation.md` §Review: a review gate that asks for a report file only passes on nine reports ending "Needs fixes". Stamp each report with the hash of the text it read, and keep a ruling with a hash of the English for each Critical and Important finding (`tools/reviews.py`).
- `platform-ps2.md`: the BIOS browser draws a save title (`icon.sys`) as at most 16 characters a line, two lines, whatever the break offset says; a longer line is cut or runs on into the next one.
- `translation.md` §Review: `review_agent.py --image` with before/after sheets and the text table worked as an art review (17 calls, 1 minute at 6 jobs). Ask for `id<TAB>ok|issue<TAB>note` lines, then `qa_gate.py verdict` and `check` gate them like QA sheets.
- `translation.md` §Review: `review_agent.py` starts the reviewer below normal priority. With other projects keeping the CPU at 100% on Windows, codex got 0 s of CPU in six minutes and its report stayed empty; set to normal priority, it finished in under 25 s. When a review takes over ten minutes, look at the CPU time of its process before anything else.
- `graphics.md` §Edit and re-import: outlined letters of about 11 px: threshold the letter, leave the outline soft. With both hard, the counters of "g" and "a" close up and the outline looks ragged beside the original.
- `pipeline.md` §Width gate: a box measured with the original's line count says nothing about its height. A joke went through ten drafts at 2 x 32 letters before a shot showed an empty third row. Measure rows by drawing one more than the Japanese has.
- `qa_gate.py`: run `init` on redrawn sheets before the review, not after: a report older than the manifest's "changed" time doesn't count, even for the same pixels.
- `pipeline.md` §Insert: NetFront's `MESSAGE.INI` escapes a quote inside a message as `\"`; reject only bare quotes. The marker build's short probes never exercised that, nor payloads longer than the Japanese (181 rows).
- `translation.md` §Review: run `batches.py chapters` and `qa_gate.py init` before the story review; a report written before `init` re-hashed the chapter doesn't count.
- `translation.md` §Review: an edit tool can strip a trailing space from the replacement text (`"set to "` became `"set to"` before a quote); lint doesn't see it, so read the changed line back before reviewing.
- `batches.py`: glossary rows are enforced on every string that contains the JP cell. Short generic words (接続機器, 残機, 星界) flag correct lines: put them in another row's notes.
