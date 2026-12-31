# Twinkle Star Sprites: La Petite Princesse (PS2) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: read the SKILL.md in the folder that `python tools/skill.py` prints). Read it before ROM, text or QA work.

## Commands (run from repo root, in a POSIX shell)
Commands marked (planned) name the file a later phase creates.
- Build:    `python -X utf8 tools/build.py`        -> build/twinkle_star_sprites_en.iso (checks `rom.sha1` first; `tools/insert.py` writes script and textures). Add `--identity` for the zero-edit rebuild and byte comparison.
- Phase 8:  `python -X utf8 tools/phase8_check.py` (tour, coverage, visual verdicts, centring, disc, smoke; runs no tour itself).
- Tour:     `python -X utf8 tools/tour.py [CASE ..] [--disc en] [--workers 6]` boots both discs into every screen, sheets EN beside JP in `work/qa/tour/`, `--check` lists what was never drawn. After a build: tour, `qa_gate.py init` and `todo`, `vqa.py`, `qa_gate.py check` (exact calls: `docs/status.md`). Brief: `docs/visual-qa-brief.md`. Hooks: `tools/debug/tour.lua`, `docs/re/drawing.md`. Each emulator takes 450 MB.
- Phase 7:  `python -X utf8 tools/phase7_check.py` (phase 6 check, tests, `docs/polish.md`, build, `tools/verify_build.py` reads the disc back, smoke boot).
- Markers:  `python -X utf8 tools/marker_check.py` (builds with `--marker`, cold boots and checks widths, `--refresh` retakes all shots). See `docs/re/markers.md` and `docs/boxes.tsv`.
- Check:    `python -X utf8 tools/check.py`  (tests + lint + `tools/boxes_en.py`; the pre-commit hook runs this; `--slow` adds ISO rebuilds and emulator runs)
- Script:   `python -X utf8 tools/batches.py lint` (all of script/*.json); review fixes go in with `batches.py fix FILE.tsv`. Independent reviews (agent: D16): `python -X utf8 tools/review_run.py pairs|story|gfx FILES`.
- Graphics: `python -X utf8 tools/gfx.py draw [GROUP ..]` draws `gfx/text.tsv` into the textures, before/after sheets in `work/gfx/out/`; `gfx.patched(lba)` gives the build the bytes. Codec: `tools/gstex.py`.
- Phase 6: `python -X utf8 tools/phase6_check.py` (script, reviews, story pass, redrawn textures). Its parts: `tools/reviews.py check` (rulings: `docs/reviews.tsv`), `tools/gfx.py coverage` (undrawn sprites: `gfx/kept.tsv`).
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/twinkle_star_sprites_en.iso --out work/qa/smoke --route tools/routes/boot.txt --smoke`
- States:   `python -X utf8 tools/skill.py scene_states.py regen tools/debug/scenes.tsv --rom "rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso" --warp tools/debug/warp.lua --out work/states --jobs 2 --resume --sav-cases "work/saves/edit_*.ps2" --sav-route "300 -;6 circle;120 -;6 circle;120 -;6 circle;60 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;50 -;6 start;90 -;6 start;60 -" --sav-flag 0029F097=01` (swap `--rom` to `build/twinkle_star_sprites_en.iso` once built; `warp.lua` also accepts `VIEW_STR=N` / `VIEW_START..VIEW_END` / `TEXTCOV=1` / `GOD=1` / `FAST=1`; save editor: `tools/debug/save.py`)
- Setup:    `python -X utf8 tools/doctor_check.py` (repo wiring, guard, and a smoke boot of the original dump)
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` (full gate, `tools/jp_left_check.py`, xdelta3 patch + re-apply + `patchaudit.py` + zip; never publish without the user)
- Clean:    `python -X utf8 "$(python tools/skill.py)/scripts/clean.py"` (published projects: lists rebuildable/downloadable files; `--yes` deletes)
- Hooks:    `git config core.hooksPath tools/hooks` (once per clone)

## Paths
- Original ISO: `rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso` (PS2 DVD, SLPS-25534; gitignored; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulator: PCSX2 QA fork `qa-2` in `tools/pcsx2-headless/` (`fetch_emu.py pcsx2-headless`), windowed PCSX2 v2.8.2 for people in `tools/pcsx2/` (`fetch_emu.py pcsx2`), Japanese BIOS in `tools/bios/` (`fetch_emu.py ps2-bios`); also armips, xdelta3, mkps2iso by the same script. All gitignored; each has its URL in `SOURCE.txt`. `fetch_emu.py` is in the skill's `scripts/`.
- Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/`; text in textures: `gfx/text.tsv`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`. Skill quirks: `docs/skill-gotchas.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Circle confirms. An image is 3.7 GB and the disk is nearly full: keep one build at a time and delete scratch copies.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
