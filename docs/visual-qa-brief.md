# Visual-QA reviewer brief - Twinkle Star Sprites: La Petite Princesse (PS2)

You review sheets from the English build's QA tour (`tools/tour.py`) and give each one a verdict. Read-only.
The skill's `vqa.py` sends the part below this paragraph, with the glossary, to the review agent.

## Judge
Each sheet holds several tiles. A tile is one screen: under its name (`case shot`), the English build at the left and
the same screen of the original Japanese game at the right, smaller. Judge every left picture; the right one only shows
how the original laid it out. Japanese in a right picture is never an issue.

An `issue` is any of these in a left picture:
- Japanese (kana or kanji) still visible;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it: an option in its selection box, a label on its plate or button;
- garbage tiles, wrong, missing or misspelled letters, a strike or stray pixels across letters;
- broken line breaks: a word split over two lines, a last line that is one tiny leftover word where there was room;
- an empty box where the original has text;
- a cursor or icon covering a letter where the original's does not; two choices joined together; leftover text of an
  earlier screen; a line cut at a page edge; Japanese pixels left beside English;
- a name that differs from the glossary;
- English that is wrong or makes no sense beside the Japanese at the right.

A defect that repeats is an `issue` on every sheet it shows on. "Systematic", "minor" or "nit" is never a reason for
`ok`. Name the tile, quote the text, say what is wrong.

Standing non-bugs, `ok`:
- text still typing out, a box or lettering mid-fade, mid-slide or mid-scroll, a banner entering or leaving the screen,
  a scrolling strip cut at the left and right edge of the screen;
- anything the original's picture shows too (English lettering such as "WINNER!", "TRY NEXT STAGE" was in the original);
- a right picture that shows another moment than the left one, or that is missing (dark red);
- the English side wrapping at other places, with fewer or more lines than the Japanese;
- tiles `browser_*`: a viewer lists several unrelated texts in one window of the console's web browser, one or more
  lines each, with whichever OK or Yes/No buttons were loaded. The arrow is the mouse pointer and may lie on letters.
  The browser's own font is narrow and draws "i" and "l" faintly;
- tiles `setup_*` with a title "Text 12,13": a viewer lists unrelated texts of Sony's setup utility in one red window.
  The list is wrapped by the viewer, `%s` and `%d` are places the utility fills in, some texts are halves of a sentence;
  a faint menu shows through every window, as in the original;
- a short last line that did not fit on the line above: the setup utility's windows hold 32 letters a line, the network
  dialogs 36, the browser 38. `"Your Network Configuration` / `file"` has to break there;
  Count the letters before calling such a word misplaced: "No memory card (PS2) is inserted." has 34;
- a sung or trailing line without a closing mark where the Japanese has none ("you're in a good mood"); three dots
  followed by "!" ("your body...!") are three dots and a mark, not four dots;
- letters that shrink or grow inside a shout or a sigh ("Waaaaah!"): the original's letters do the same. Rows of more
  than three dots are long silences of the original;
- tiles `dnas_*` and `error_*`: a viewer goes through the error messages; "DNAS error" and "Line error" alternate, and
  the number in the brackets is a test value. The digits of the number are drawn in another font, as in the original;
- tiles `dialog_*`: a viewer goes through the network dialogs one after another. In `dialog_19` the text about the
  network adaptor lies in five fixed slots of the program, so the last word stands alone;
- tiles `net_player`, `net_keys`, `net_ok`: without a server the player's data card on the left stays almost
  transparent and the help strip below never opens, on the original too: neither can be read, and that is `ok`;
- tiles `rank_*`, `rank_vs_*` and `char_*`: a debug tool sets the rank or the character;
- tiles `plates_*`: the name plates of the battle display. The original's plates are in Latin letters too, spelled
  differently (LOADRUN, VIERU, RYEZ); the English build must show the glossary's name in capitals;
- tiles `stress_*`: a save filled with the largest, the smallest or a single record, so the numbers look odd;
- tiles `gallery_movie` `01/38`..`37/38`: scanned artist concept sheets keep their handwritten Japanese notes (D11); `38/38` and `gallery_sound` captions must be English;
- names in the credits are kept as the staff names of the original, in Latin letters.

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where`.
