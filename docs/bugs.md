# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state.

## 2026-12-31 playtest - twinkle_star_sprites_en.iso sha1 547e6dd0e29e
Evidence: `work/playtest/pt_cold_menus-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in b8461ce45c59: redrew all 26 Sound Gallery composer/arranger credits and the Sega Saturn Opening Anime caption in `1750563` slots 40–66 via `gfx/text.tsv` G27, reviewed by `claude:claude-sonnet-5-6`, verified in-game in `gallery_sound` and `gallery_movie` tour cases) step 0035-0036 - text - Gallery (Sound) - Untranslated Japanese composer/arranger credits shown beneath sampled sound gallery tracks (01/26 through 05/26) - "アレンジ : 大島 高雄 plugin kzo" / "作曲 : Wavelink Zeal"

## 2026-12-31 playtest - twinkle_star_sprites_en.iso sha1 547e6dd0e29e
Evidence: `work/playtest/pt_ch05-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (waived: intentional per Japanese original and phase 7 ruling in `docs/polish.md` — Time asks `お漬物？` before Sowan names her `シャキっと` crisp pose in the original too) step 0003-0004 - wording - Chapter 5 cutscene (Plumage oracle) - Time reacts to the oracle by dressing as a giant pickle and asking "Crisp? Like pickles?", but none of the preceding five oracle lines use the word "crisp" or set up any pickle pun, leaving the gag disconnected from the oracle speech - "Beyond here lies the holy land of \"Plumage\"..." / "Without reverent hearts..." / "you shall be purified in an instant..." / "Begone at once." / "You dullards... You fools...!" -> "Crisp? Like pickles?"
- [x] (fixed in b8461ce45c59: changed `1733731_026` to `{color2}And don't go{scale3} CACKLING{scale0} about it, either!!`, matching `ゲラッと笑う` without contradicting `Hya ha!`, reviewed and verified in `story_ch05_speech_04.png`) step 0007-0008 - wording - Chapter 5 cutscene (Sowan & Maru intro) - Pound Dog laughs "Hya ha!", but Sowan immediately yells "And don't go GYAHAHA about it, either!!", mismatching Pound Dog's laugh - "Hya ha!" -> "And don't go GYAHAHA about it, either!!"
- [x] (waived: intentional per `docs/visual-qa-brief.md` — `1733731_032` matches the Japanese original's four-dot silence `・・・・`) step 0009 - wording - Chapter 5 cutscene (Sowan & Maru intro) - Four dots instead of a three-dot ellipsis at the start of Sowan's line - "....Oh, shut uuuup!!"

## 2026-12-31 playtest - twinkle_star_sprites_en.iso sha1 547e6dd0e29e
Evidence: `work/playtest/pt_ch11-bugs/NNNN.png|.sheetK.png|.<state>`, presses in `log.tsv`.

- [x] (fixed in b8461ce45c59: changed `1737936_027` to `{color4}So, yeah! Long story short...{br}a spell went wrong, and we sprouted{br}these ears and tails!`, reviewed and verified in `story_ch11_speech_04.png`) step 0005 - wording - Chapter 11 cutscene (Ciel explaining the curse) - Pronoun/demonstrative mismatch: Ciel says "he sprouted these ears and this tail" even though Ciel himself has the same wolf ears and tail, previously complained about "this monster stink", and goes feral alongside Viel moments later ("we sprouted these ears and this tail" or "he sprouted those ears and that tail" would read consistently) - "So, yeah! Long story short... / a spell went wrong, and he sprouted / these ears and this t" (captured mid-typing at f000840 on 0005.sheet2.png)
