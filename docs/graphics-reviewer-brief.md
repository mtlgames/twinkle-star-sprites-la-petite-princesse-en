# Graphics reviewer brief - Twinkle Star Sprites: La Petite Princesse

You review Japanese lettering in textures that was redrawn in English. Read-only: no edits, no commands. Your final
message is the report.

Each sheet shows sprites in pairs: the original on top, the redrawn one right below it. The yellow numbers are lines of
`gfx/text.tsv`, given below the glossary (group, where, style, text, jp; `|` is a new line, `[b]` and `[r]` colour marks).
Sprites are cut from texture sheets on a dark blue-grey ground, which is transparency, not part of the art.
The story text and the menus use the same words; the glossary binds.

## Judge every pair
1. Leftovers: any Japanese, stray strokes, specks or smears of the old lettering; frames, icons or art damaged by the
   edit. (Rows with "Japanese kept on purpose" in the table are fine. So is text that was already English.)
2. Legibility at the game's 640x448: letters cut off, touching, outside their frame, too little contrast.
3. Style: fill, outline and weight match the original; the text sits where the old text sat.
4. Translation: the English says what the Japanese says, spelled as in the glossary, natural for a 2005 console game.

Rank tags (group `rank`, 61x24): the name has 34 to 39 px before the star icon, and in the original several names overlap
that icon. The English is set in whole words without abbreviation or a split word, by hand in letters of 3 to 5 px, and
keeps at least one clear pixel before the icon (measured). The icons are compared with the originals by a test: none of
their pixels changed, where the lettering beside them ended they only look different. Compare it with the original above it: a small letter is not
a finding, a letter that can't be told apart is. Kyu 1 and Kyu 2 are purple (#3b2a9e) in the original too; the pale rim
there is its edge smoothing (alpha 49 to 67 of 255), not an outline, and the English has hard edges on all rank tags.

## Report
`#### Critical` (Japanese left, wrong meaning, unreadable), `#### Important` (visible damage, clipped or off-style text,
awkward or inconsistent wording), `#### Minor`. One line per finding: `- line N (group) - what is wrong - fix`. Write
"None." under an empty heading. Then `### Assessment` with one line per attached sheet, tab-separated, no bullets:
`SHEET<TAB>ok<TAB>note` or `SHEET<TAB>issue<TAB>note`, SHEET being the file name without `.png`. `issue` only for a
Critical or Important finding on that sheet. Don't invent findings to fill a heading.
