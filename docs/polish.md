# Polish

Minor findings of the reviews. Phase 7 applies or rejects each one and ticks it.

- [x] (applied) 1731596_006 - Edge politely asks whether they know about the Twinkle Star - The appended "pleash?" feels forced, especially immediately before "Pleashed to meet you!" - `{color9}Ish it true...{br}you two know about the Twinkle Star?`
- [x] (applied) 1732222_032 - Time mishears "flower" as "nose" and remarks on its height - The flower/flour adaptation works, but "flying so low" gives Pound Dog's self-rising flour punchline a slightly indirect setup. Suggested EN: `FLOUR fairies?{br}...Shouldn't you rise a little higher?`
- [x] (applied, keeping the timid "I-I'm no..." of the original) 1733731_035 - Maru starts with his timid first-person pronoun, then switches to his demonic persona mid-sentence - "I... No... Nobody..." conveys the transformation, but the contrast between his two voices could be sharper - `{color4}{scale13}P-please...{scale0} {color6}No... Don't you DARE{br}{scale3}call me a DEMON!`
- [x] (applied) 1735143_020 - The star has become like stone - "Or something" slightly undercuts the shock of seeing the star petrified. Suggested EN: `{color3}It's gone hard as stone...`
- [x] (applied) 1735143_041 - Mikoto commands them to accept divine punishment - "Receive the punishment of heaven" sounds stiff even for Mikoto and weakens the climactic battle challenge. Suggested EN: `{color6}{scale3}Now!{br}Face heaven's judgment!!`
- [x] (applied) 1736602_012 - Liz catches herself using a rough term for her sister and switches to a respectful one - The English finishes "bag" and runs straight into "dear big sister," making the self-correction less clear than the preceding "brat" gag - Suggested EN: `{color2}And that selfish old ba{scale13}... er...{scale0}{br}my dear big sister! Forget them!`
- [x] (applied) 1737936_022 - Viel dismisses the question as a waste of time - The formal, complete sentences sound slightly too stately for Viel, particularly before Ciel calls him a man of few words. - `{color7}Long story...{br}No time to waste telling it!`
- [x] (applied) 1740726_026 - Memory gently corrects Time about Sprites - The opening of Memory's long explanation loses a little of her motherly warmth. - `{color2}No, dear...{br}That was not "Sprites"...`
- [x] (reworded in the phase 6 re-review: "was not stirring up people's desires") 1740726_043 - The star does not create people's desires - "Giving birth to people's desires" sounds overly literal at a pivotal moment of realization. - `{color2}The Twinkle Star was never{br}"giving rise to people's desires"...`
- [x] (applied) 1743174_016 - Yan commands her evolved pig to fly - Splitting the command into two exclamations weakens the flying/groundhog punchline and departs from the glossary's established wording - `{color1}I'm hopping right on, I am!{br}Fly, groundhog!`
- [x] (applied, one word shorter to fit the box) 1743749_017 - Memory affectionately resigns herself to chasing Ran again - "Simply hopeless" sounds slightly sharper than her fond, amused exasperation warrants, especially after their reconciliation - `{color1}Oh, what am I to do with that girl...{br}Off after her again... Heehee.`
- [x] (applied; "Sounds like a big spender!" from the second review) 1743961_016 - Macky explains that wild men are likely to spend freely and treat her - "Guys like that'll treat ya" is awkward to parse just as the money joke lands. Keep the excellent "wild" callback - `{color1}Read it in a magazine! A guy like{br}that would pick up the tab, right?{br}Bet he's wild with his cash!`

Labels held short by their box in phase 6, and lines the translators were unsure of. Look at each on screen:

- [x] Save title "Twinkle Star Sprites Data": tested in the BIOS browser, 16 letters a line at most (D14)
- [x] NetFront labels held to 12 letters: browser_0581, 1913, 1ab5, 105f, 3e43, 7a19, 0167, 01f3 (full wording back, the windows widen: docs/re/markers.md)
- [x] (shown by nfdialog on the English disc, all whole) The five long NetFront titles, once in the built disc: tools/debug/nfdialog.lua shows them from the original's memory only
- [x] (not reachable offline: the settings lists need an account; the cell is as long as its neighbours "Access phone number 1" and left as is) browser_3e43, browser_7a19 "Outside line access number": HTML table cells, so the title probe says nothing about them; look at the table on screen
- [x] (seen on the victory screen with the typewriter running: the third row draws) 1739256_114 (Liz's victory quote): the third row with the typewriter running, in a real fight's victory screen
- [x] (the entry screen needs a server; the sheet at actual size is legible in all three states) Keyboard labels of the network menu (gfx/text.tsv lines 253-270): all three states legible at 640x448
- [x] (the reachable setup and DNAS screens are whole; the others are inside their measured boxes) Setup captions held by width: "Format", "Line error (", "Authenticating "DNAS"..."
- [x] (two of its three lines took "here.", "Press %s to start the test" did not: now "now.") setup_180df8: the shared ending "here." reads right after every line that uses it
- [x] (screen not reachable without settings; both words are inside the 7-letter button box) setup_19d0e0, setup_19d0e8: "Cross" and "Circle" beside the button pictures
- [x] (3c75 is centred in its dialog; "O" is a lone symbol label and stays) browser_5526 "O", browser_3c75: centring
- [x] (match: "Create/Edit Network Settings" on both, seen in the network menu) lobby_02f378, lobby_02f508: the menu names match the buttons in gfx/text.tsv ("Create/Edit Network Settings")
- [x] (tips scroll as a repeating ticker; the text starts at x=72, where the game starts. The tip is picked at random and only another tip came up in game) Continue screen, tip 5: the game shows it from x=72 on; "Make good use of your bombs!" starts there
- [x] (seen in Stage Select: centred in the header as in Japanese) Stage name plates: the wings now stand closer or wider than in Japanese; check that the game centres the whole sprite
- [x] (ranks need a network account; the sheet at actual size is legible) Rank names beside their icons (10 px letters): legible at 640x448
- [x] (left as is: D15) Opening movie: Japanese name captions are part of the video (D12). Try an overlay drawn by the game, else leave
- [x] line 170 (card) - "SLOT 1" differs from the glossary's "slot 1" capitalization - use "slot 1" for consistency. (rejected: a label by itself on a button, not running text)
- [x] line 203 (lesson) - "escape the danger" sounds slightly stiff - use "In a pinch, use a|[b]\"bomb\"[/] to get|out of trouble." (applied)
- [x] line 206 (lesson) - "it is your chance!" is less idiomatic than the usual encouragement - use "now is your [r]chance[/]!" (rejected: "that is your [r]chance[/]!" is kept, it reads better after "When an orb appears,")
- [x] (rejected: 4 px of the rim under the first letter, not visible at 640x448) line 28 (mode) - A short horizontal patch interrupts the pale blue inner rim above the C in Character Mode - Restore the curved rim around the lettering.
- [x] (applied: style longplate, wider spaces) line 51 (plate) - "Demon World Detective" has very tight word spacing - widen the gaps slightly for readability.
- [x] (applied: style longplate, wider spaces) line 53 (plate) - "Black Hermit Cat Trainee" is noticeably condensed - increase word spacing slightly so the four words remain distinct.
- [x] (applied: "-Lesson Time!-") line 210 (lesson) - "Lesson CHU!" loses the Japanese pun on 中 (in progress) and may confuse English players - consider "-Lesson Time!-" for lines 210-214.

From the phase 6 re-review:

- [x] (applied: "If I'm bad, she really scolds me...") 1742949_008 - Ran recalls how her mother scolds her in earnest - "When I'm bad, she gets truly mad" has a nursery-rhyme cadence; a line holds 36 letters - "When I do something wrong,{br}she really tells me off..." needs a fifth line, so find a shorter one.
- [x] (applied) 1743603_017 - Dark Ran asks to be called by name alone - "without the Dark" preempts Mevious working it out in 1743603_018 - "Could you call me by my name...{br}just my name?"
- [x] (applied, "I'm sorry, too..." from the second review) 1742949_013 - Memory's apology is slightly stiff - "It's all right, dear...{br}I'm sorry I couldn't tell you{br}the truth, too..."
- [x] (applied) 1743174_016 - Yan's drawn-out ending - "I'm hopping right on, I aaam!"
- [x] (applied: "Check your sign-up in MMBB browser.") lobby_02ea38 - "Check sign-up status in MMBB browser" has no articles; 36 letters at most - "Check status in the MMBB browser."
- [x] (rejected: the slot holds 23 bytes and the setup tool is a different program from NetFront) setup_181678 "Outside Line Number" (23 bytes) beside browser_3e43 and browser_7a19 "Outside line access number"
- [x] (applied) line 205 (lesson) - "Break the bubble" beside "the bubble pops" on line 200 - "Pop the bubble first, and all will be perfect!"
- [x] (applied) 1740726_026 - Memory corrects Time - `{color2}No, dear...{br}That was not "Sprites"...` (also in the list above)
- [x] (applied) 1740726_027 - Memory's storytelling voice - `{color2}We fairies are all descended from her...{br}Altea-sama.`
- [x] (applied) 1740726_045 - Mikoto's archaic diction fades - `{color6}...If that is so,{br}what have I done to you all{br}in my folly...`
- [x] (applied) 1740726_064 - Time's promise in the sales patter - `{scale3}Darkness, destruction, disorder...{br}I'll fix it all, free of charge!!`
- [x] (applied) 1740726_080 - "Honestly" is Till's word, not Pound Dog's - `{color3}Aw, geez, Time, you're hopeless!{br}You went and used up all your magic...`
- [x] (applied: "The glimmering Twinkle Star...") 1740726_086 - the closing narration repeats the star's sparkle - "The glimmer of the Twinkle Star..."
- [x] (applied) 1743313_012 - Viel's outburst - "I used to be human, woof!"
- [x] (applied) 1743456_011 - Merry's tic is missing - `Y-Yessiree? What is it, Ritam?`
- [x] (applied) 1743677_013 - callback to 1743677_009 - `KABOOOM!{br}So you became a "fine grown-up{br}demon" after all... So cool...`

Phase 7's re-review of the changed chapters and lines:

- [x] (applied) 1731596_019, 1735143_035, 1736602_019, 1740726_025 - four story-pass notes on lisp, tone and a stammer
- [x] (rejected: the joke reads as it is; the Japanese asks the same way) 1733731_011, 1733731_013 - "Crisp?" before Sowan names her pose
- [x] (rejected: the stretched cry matches the Japanese, and Pound Dog echoes it) 1735143_026 - "riiiight" may sound whiny
- [x] (rejected: the sentence follows the Japanese clauses and reads clearly) 1735143_034 - "Sate them ... or stem"
- [x] (rejected: taste) 1736602_022 - the stretched "love life"
- [x] (rejected: the trailing small text already shows the swallowed word) 1736602_012 - where the small text starts
- [x] (rejected: Buber's fixed formula "By my predictions" repeats across the game) 1740726_016
- [x] (rejected: taste; the shout and the stammer both read) 1740726_017, 1740726_023
- [x] (rejected: "That's my mother" carries the weight of the line that follows) 1742949_008, 1742949_009
- [x] (rejected: his dry tone is kept by the line before) 1743115_007 - "A complete and utter waste"
- [x] (rejected: "big spender" says what the Japanese says) 1743961_016 - repeat "wild"
- [x] (rejected: "Check your sign-up status in the MMBB browser" needs 46 letters, the box holds 36) lobby_02ea38

Phase 8 (wording changed while the screens were looked at; story chapters 4, 14 and 15 read again):

- [x] (applied) 1743603_017 - "first name" is wrong for "Ran" of "Dark Ran", "my name" loses the setup of 1743603_018 - `Could you call me by just...{br}just my given name?`
- [x] (applied) 1743242_017 - Time's remark had become an invitation - `Oh, Gaogao's here-ere-ere~{br}About to take a bath-ath?`
- [x] (applied) 1743115_014 - the player has dreamed the "dream", nobody saw it - `But the "dream" you just dreamed`
- [x] (applied) 1743115_012 - answers "It's all white..." - "it's still white."
- [x] (applied) 1742949_016 - "Ran" twice in one line where the Japanese has none - `As long as I have Mama,{br}I don't need aaanything else!`
- [x] (applied) 1743456_011 - Merry's tic ends her sentences; a later review wanted it first again, settled here - `Wh-What is it, Ritam, yessiree?`
- [x] (applied) 1732944_016 - no "Like," at the start - `Feels like there's not one thing{br}right in there~`
- [x] (applied) 1740726_070 - "still" beside "From now on" - `...From now on, too...{br}I can call you Mama, right?`
- [x] (rejected: taste, the line reads well in its place) 1732944_015, 1732944_021, 1732944_032, 1740726_027, 1740726_074, 1743042_012, 1743115_007, 1743749_013, 1743961_010
- [x] (rejected: she says "Ran" while she jokes and "I" from the moment she is serious, as in the Japanese) 1742949_006, 1742949_007
- [x] (rejected: "shameful" fits his grand farewell; the echo stays in the scene) 1743242_012
- [x] (applied) gfx/text.tsv lines 165, 166 - Yes and No of the large pause set were small - style `pausebig`
- [x] (applied) gfx/text.tsv line 295 - two phrases of the oracle's sheet were one - two rows now
- [x] (rejected: at 24 px and less a heavier stroke closes the letters; both read in the game) "Rank" and "Rate" of the network plates, the outline under "p" in "Rapid Fire" and "Switch Display"
- [x] (applied) the oracle's lettering was a small sans serif beside the original's Mincho - Crimson Text SemiBold, 27 px
- [x] (rejected: the original's outline touches the same edges) SHOCK!, "Return to Character Select" of the large pause set
- [x] (applied) gfx/text.tsv lines 143, 147 - two tips of the continue screen were wider than the pitch of the ticker and ran into their copies - "Send Attack Foes back with chains!", "Pop Bubble Foes, then chain them!"
- [x] (applied) rank tags of two lines touched the "0%" above them - the five longest names are set by hand (`DOTS` and `SLIM` in tools/gfx.py), two rows clear below the "0%"
- [x] (applied) browser_*, setup_*: "Access Phone Number N" and "Kuten" with capitals everywhere, as in the glossary
- [x] (applied) 1732944_033, browser_5211 - a last word alone although the line had room
- [x] (rejected: five fixed slots of the program, the last one holds the last word) lobby_02f860 "type)."
- [x] (rejected: the original's lettering is as thin or slanted, but letters of 13 px lose their shape) slant of the tips
- [x] (applied) "Emperor" was a blur in 34 pixels - letters set by hand (`DOTS` in tools/gfx.py)
- [x] (applied) "Supernova" is one word on one line; (applied) uneven weight of Dan 6, Dan 8, Master - tags start on whole pixels; (rejected: purple with soft edges in the original too) halo of Kyu 1 and 2
- [x] (rejected: taste) browser_04de, browser_0530; 1732944_030 to _032 opening quotes, 1732944_042 "gonna"
