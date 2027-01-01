# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D8 come from the owner's standing answers for unattended runs, given with the first dispatch.

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-30 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-30 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-30 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-30 | Abbreviations | engine work first (default), abbreviate | Default: engine work first. Not in the owner's answers; the skill's default applies. |
| D5 | 2026-12-30 | Graphics text left in Japanese | none (default), list | None: translate titles, menus, banners and cards. The original Japanese logo stays only if it has no official English version. |
| D6 | 2026-12-30 | Specs and plans | need approval, pre-approved | Pre-approved: keep going through every checkpoint. |
| D7 | 2026-12-30 | Existing saves or savestates | - | None provided; build the debug tool as usual. |
| D8 | 2026-12-30 | Review agent for independent reviews | agent[:model[:effort]] | codex, through the skill's `review_agent.py`. |
| D10 | 2026-12-31 | Spelling of names (agent's default under D2 and D6) | - | No English release or patch of this sequel was found. Names from the 1996 game keep the spellings its English material uses: Load Ran, Rabicat, Really Till, Kesubei, Macky, Pentell, Mevious, Memory. The new cast is romanised to the word the name plays on where there is one: Freesia, Pound Dog, Ciel, Anfermi (infirmiere), Plumage, Foret, Le Monde des Reves. The rest is plain: Sowan, Maru, Ritam, Merry, Buber, Liz, Viel. "Do Edge" keeps Do Kesubei's "Do". Credits names have no furigana: readings are the common ones, unconfirmed except the known voice actors. |
| D11 | 2026-12-31 | Gallery sketches (agent's default under D6, open to the owner) | redraw, keep | Kept: scanned artist sheets with handwritten notes are artwork, not interface. Listed under "Waiting on the user" in `docs/status.md`. |
| D12 | 2026-12-31 | Opening movie captions (agent's default under D6, open to the owner) | re-encode, draw over the video at run time, keep | Not re-encoded: the video would put over 30 MB of new data in the patch. Phase 7 may try captions drawn by the game; without them the Japanese name captions stay. Listed under "Waiting on the user". |
| D13 | 2026-12-31 | Title logo and lettering in textures (agent's default under D5) | copy the 1996 English logo, letter it anew | Lettered anew on the original plate in its colours ("Twinkle Star SPRITES", the heart of the N now dots the i): the ribbon, star and small green title stay. All other texture text is drawn by `tools/gfx.py` from `gfx/text.tsv` with OFL fonts. |
| D14 | 2026-12-31 | Save title in the PS2 browser (agent's default under D4 and D6) | "Twinkle Star Sprites Game Data", a cut word, "Twinkle Star Sprites Data" | "Twinkle Star Sprites Data", an exception to the full-terms rule for this one string. The console's own browser draws two lines of at most 16 characters whatever the break offset says; split between words the long title needs 17 or 20. Tried on five edited cards: `docs/re/markers.md`, "Save title in the BIOS browser". The dialogs in the game say "Game Data". |
| D15 | 2026-12-31 | Name captions of the opening movie, after D12 (agent's default under D6, open to the owner) | hook the movie player to draw captions, keep | Kept in Japanese: the player draws decoded video only, so captions need new drawing code and their own glyphs inside it, and a re-encode stays ruled out (D12). Every name shown there is English on the character-select plates. |
| D16 | 2026-12-31 | Review agent, replaces D8 (the harness's setting in the dispatch) | codex, antigravity:gemini-4-neon-high | antigravity:gemini-4-neon-high, the default of `tools/review_run.py`. D8 is replaced by D16. |
| D17 | 2026-12-31 | Name plates of the battle display (agent's default under D6 and D10) | keep the original's Latin spellings, match the glossary | Match the glossary: LOAD RAN, YANYAN, GAOGAO, VIEL, DO EDGE, RITAM, DARK RAN, MARU, LIZ, CIEL, built from the plates' own letters. One character must not have two names in one game (Viel in the dialogue, VIERU over the life bar). |
| D18 | 2026-12-31 | Title of the network settings file in the PS2 browser (agent's default under D14) | "Your Network Configuration file" cut short, "Your Network Configuration" | "Your Network" / "Configuration", in full-width letters as D14: the console draws two lines of 16 at most. |
| D19 | 2026-12-31 | Initials of the default ranking (agent's default under D6) | keep RYZ and SIE, match the names | LIZ and CIE: RYZ and SIE are the Japanese spellings of Liz and Ciel, whose faces stand beside them. The other five fit the names already. |
| D9 | 2026-12-30 | Publishing | - | Commits are pushed to `main`. No agent creates a GitHub release or changes the repo's visibility; the run ends at a built and verified release zip. |
| D20 | 2027-01-01 | Publishing v1.0 | - | The owner asked for it: repo made public, GitHub release v1.0 created, disk cleaned. D9 still holds for later versions until the owner asks. |
