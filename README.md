# Twinkle Star Sprites: La Petite Princesse English translation

Unofficial English fan translation of **Twinkle Star Sprites: La Petite Princesse** (PlayStation 2, SNK Playmore,
2005): the source text and tools that build the patch.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
helps most.

## Translation status

In progress: nothing is playable yet. `docs/status.md` has the current phase.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `glossary.md` | Binding names, terms and style rules. |
| `tools/` | Python build chain: extract, insert, lint, release. |
| `tests/` | pytest suite (ROM-dependent tests skip when the ROM is absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Rebuild the disc

Needs Python 3.12+ and your own dump of the Japanese game (SLPS-25534). The current build reproduces the Japanese disc. English insertion is still pending.

```sh
git clone https://github.com/mtlgames/twinkle-star-sprites-la-petite-princesse-en
cd twinkle-star-sprites-la-petite-princesse-en
# copy your dump to: rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso
#   (3,698,458,624 bytes, SHA-1 cc888fa4f70e5ddd3125443cd703759a48e460ea, MD5 ae9ec06c51bc7e423ff5d3ebbbff45bd;
#    the build refuses any other dump, see rom.sha1)
python -X utf8 tools/build.py --identity               # rebuild and compare build/twinkle_star_sprites_en.iso
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is SNK Playmore's and is included only so
the translation can be checked against it. Twinkle Star Sprites is (c) SNK Playmore; this project is not affiliated
with them. Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
