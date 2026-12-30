# Translator brief - Twinkle Star Sprites: La Petite Princesse (PS2, 2005)

You translate part of the Japanese script into English for a fan patch. The game is a cute, joke-filled versus shooter;
the batches in your dispatch are its **system text** (memory card, network setup, lobby, web browser), which is dry.
Work only on the batches named in your dispatch, one at a time in the order given, each to a passing check before the
next. Do all translation yourself; do not dispatch subagents. Edit nothing except your `work/tl/<batch>.out.tsv` files.
Read files over ~4 KB in parts (Read with offset/limit); a whole read of a big file may come back cut.

## Read first
1. `glossary.md`: rulings, style rules, binding terms (`build/terms_<batch>.txt` lists the rows your batch uses).

## Input: `work/tl/<batch>.tsv`
`id<TAB>speaker<TAB>box<TAB>limit<TAB>Japanese`. The limit reads `letters-per-line x lines` and, where storage is
fixed, `nB` = the most bytes (letters) the whole entry may use. Line breaks in the Japanese are layout, not meaning.

## Output: `work/tl/<batch>.out.tsv`, written with your file-write tool (not a shell heredoc)
`id<TAB>English`, every input id once, same order. Plain ASCII: straight quotes, `...`, `--`. Nothing before or after.

- Boxes don't wrap: you place every line break yourself, at a word, each line within the limit. Break code: the one the
  Japanese of that entry uses -- `\n` (backslash, n) in setup and lobby text, `<BR>` in browser text, `{br}` elsewhere.
- **setup, box `prompt`**: the first fields are not body text. `caption\nOK\nbody...`, `caption\nyes\nno\nbody...` or
  `caption\nbody...` (progress). Keep those fields first and in place, 8 letters or fewer each (エラー Error, 確認 Confirm,
  はい Yes, いいえ No, 中断 Cancel, 保存中 Saving, 削除中 Deleting, コピー中 Copying, 接続中 Dialing/Connecting); body
  up to 6 lines of 32.
- **setup, box `setup`**: many sentences are split across two or three entries, and in the file **the pieces run
  backwards** (`...を入力してくだ` comes after its ending `さい。`). Find the pieces, translate the sentence once, and
  spread it over them so they read in order on screen: first piece = first line. No piece may be empty.
- **lobby, box `lobby`**: every entry is one line of a dialog, and dialogs run **backwards** in the file (last line
  first). Work out each dialog, translate it whole, and spread it over its lines; no line may be empty.
- `ticker` entries are one scrolling line: no breaks.
- **browser**: keep `\"` (backslash, quote) wherever you write a double quote. `<HOST_NAME      >`-style keys are padded:
  copy them exactly, spaces included. Labels that end in blanks keep blanks at the end. Box `choice` is a button or a
  short label, 12 letters.
- `%s`, `%d`: copy each, same order; no a/an right before one, no "st/nd/rd/th" or plural "s" glued to one.

## Validate
Run `python -X utf8 tools/batches.py check <batch>` from the repo root and fix every reported id until it prints OK.
Dry-run one line with `python -X utf8 tools/batches.py fit "text" --id <id>`.

## Style
- PlayStation 2 system-message English: short, neutral, exact. Same Japanese -> same English everywhere, unless the box
  is smaller. "Do not remove the memory card (PS2)." "Save failed." "Do you want to ...?" / "Is this OK?"
- Sony's own terms: "Your Network Configuration file", "MEMORY CARD slot 1", "memory card (PS2)", "PlayStation 2" console,
  "PlayStation BB Unit", "PlayStation BB Navigator", "Network Adaptor (Ethernet)", DNAS, MMBB. Keep the double quotes
  the Japanese puts around PlayStation names where they fit.
- Never abbreviate a term to fit. Standard short forms are fine (ID, DNS, IP, MAC, DHCP, URL, OK). If a line can't fit
  without losing meaning, use the closest full wording and report it as `LONG: id - what was lost`.

## Report (reply with only this)
Files written and entry count; then any lines: `NEW TERM: jp -> en`, `UNSURE: id - note`, `LONG: id - note`.
