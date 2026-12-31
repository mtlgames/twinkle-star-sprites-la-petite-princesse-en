# Playtester brief - Twinkle Star Sprites: La Petite Princesse (PS2)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- ROM (build under test: `build/twinkle_star_sprites_en.iso`), a session dir (or dirs) of your own under `work/playtest/`,
  and a goal. Optional: `--sav` (a memory card, e.g. `work/saves/edit_unlocked.ps2`) or `--state` (from `work/states_en/`).
  A savestate from an older build can show stale or garbled text: when the first screens of a `--state` start look wrong,
  say so instead of filing them.
- Turn budget (default 80 calls). Stop at the goal or the budget, whichever comes first.
- Genre notes from this file's last section, and `glossary.md` for names.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

## The loop
```
python -X utf8 tools/skill.py play.py SESSION --rom build/twinkle_star_sprites_en.iso --wait 600
python -X utf8 tools/skill.py play.py SESSION --rom build/twinkle_star_sprites_en.iso --state work/states_en/story_ch01.p2s --wait 60
python -X utf8 tools/skill.py play.py SESSION circle                                # press circle, wait 60 frames
python -X utf8 tools/skill.py play.py SESSION circle circle circle --gap 150 --every 50   # cutscene: several pages, sheets
python -X utf8 tools/skill.py play.py SESSION --back 2                              # undo 2 steps (wrong choice, stuck)
```
Each call prints one PNG path (or contact sheets first when using `--every`, then the step's PNG last). Read those PNGs
before deciding the next press. Never read a PNG in the same batch of tool calls as the command that makes it.
- On Windows PowerShell 5.1, use `python -X utf8 tools/skill.py play.py ...` (do not use `$SKILL` or `&&`).
- One to four presses per call. Batch presses only on a screen you understand (dialogue cutscenes or a known menu); on a
  new screen, press once and look.
- Typed text: if a box is still filling, call again with `--wait 60` or press `circle` to complete it. A press while text
  types completes the page instead of advancing; check the next shot before pressing again.
- Long dialogue and cutscenes: batch `circle` presses with `--gap 150` to `200` (long enough for a page to type out), plus
  `--every 50` or `60` so no page goes unread (sheets of 12 frames each; read all of them). Every page must be read in
  some shot; when one fell between shots, `--back 1` and replay with a smaller `--every`.
- `--back` then a replay reuses the step numbers and overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): try `cross`, `start`, then `--back` and take another path.
  Note it in the report if a real player would get stuck too.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from `glossary.md`, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question.
- Freezes, black screens, a cursor that doesn't move, input that does nothing.

## Standing non-bugs (do not file as issues)
- Opening movie Japanese name captions (baked into MPEG-2 video; D12/D15).
- Gallery concept art sketches keeping handwritten Japanese notes (artist sheets; D11).
- Network mode failing to connect (the KDDI Multi Matching BB server is defunct).
- Original English HUD/banner words such as "WINNER!", "TRY NEXT STAGE", "READY", "GO!", "SCORE".
- Text still mid-typing, mid-fade, or mid-scroll in intermediate `--every` frames, as long as the full line displays cleanly.
- Playful speech quirks from `glossary.md` (Edge's lisp "sh", Yan's "I am!", Merry's "yessiree", Time's stretched syllables,
  Liz's slips, Maru's timid/demon contrast, shrinking/growing shout text).

## Game-specific controls and structure
- **Confirm:** `circle` (Japanese PS2 standard).
- **Cancel / Back:** `cross`.
- **Pause / Skip opening:** `start`.
- **Menus:** `up`, `down`, `left`, `right` + `circle` to confirm, `cross` to back out.
- **Battle:** `square` or `circle` to shoot, `triangle` or `cross` for bomb, `start` to pause (Resume / Return to Character
  Select / Return to Title).
- **Boot sequence:** Memory Card prompt (press `circle` to proceed without saving or create save data) -> logos -> opening
  movie (`start` skips) -> Title Screen (`start` or `circle`) -> Title Menu (GAME / NETWORK / OPTION / RANKING / GALLERY /
  NEOGEO GAME when unlocked).
- **Story Mode:** Prologue -> Chapters 1 to 12 (each chapter has a stage banner/intro dialogue cutscene followed by a
  competitive shmup battle) -> True Ending -> Staff Credits.
- **Character Mode:** Character Select -> battles with Win Quotes -> Continue screen on loss -> Character Ending (15 chars).

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.p2s`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). If no issues were found, write `None.` under Issues.
### Notes
Controls and screens learned, for the next playtester.
