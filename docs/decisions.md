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
| D9 | 2026-12-30 | Publishing | - | Commits are pushed to `main`. No agent creates a GitHub release or changes the repo's visibility; the run ends at a built and verified release zip. |
