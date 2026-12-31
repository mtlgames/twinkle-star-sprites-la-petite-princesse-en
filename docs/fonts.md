# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| [IBMPlexMono-SemiBold.ttf](../fonts/IBMPlexMono-SemiBold.ttf) | [IBM Plex Mono SemiBold, Google Fonts](https://github.com/google/fonts/tree/main/ofl/ibmplexmono), pinned binary in git | [SIL OFL 1.1](../fonts/OFL.txt) | yes | type_26 Latin text | Original TTF. Rasterized at 16 px into 10×18 cells using the game's eight alpha levels. |
| [TitanOne-Regular.ttf](../fonts/TitanOne-Regular.ttf) | [Titan One, Google Fonts](https://github.com/google/fonts/tree/main/ofl/titanone), pinned binary in git | [SIL OFL 1.1](../fonts/OFL-TitanOne.txt) | yes | texture lettering: logo, badges, character names, Yes/No (`tools/gfx.py`) | Original TTF. Drawn at 4x with outlines, condensed or widened per line, mapped to the texture's palette. |
| [MPLUSRounded1c-ExtraBold.ttf](../fonts/MPLUSRounded1c-ExtraBold.ttf), [MPLUSRounded1c-Medium.ttf](../fonts/MPLUSRounded1c-Medium.ttf) | [M PLUS Rounded 1c, Google Fonts](https://github.com/google/fonts/tree/main/ofl/mplusrounded1c), pinned binaries in git | [SIL OFL 1.1](../fonts/OFL-MPLUSRounded1c.txt) (upstream has no licence file: the text of the OFL with the copyright line of the font) | yes | all other texture lettering; Medium for the ACCESS notice | As above. |
| [CrimsonText-SemiBold.ttf](../fonts/CrimsonText-SemiBold.ttf) | [Crimson Text, Google Fonts](https://github.com/google/fonts/tree/main/ofl/crimsontext), pinned binary in git | [SIL OFL 1.1](../fonts/OFL-CrimsonText.txt) | yes | the voice at the holy land (style `oracle`) | As above. |
