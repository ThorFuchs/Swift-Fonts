# Category confirmation Q02–Q23 (proposal)

**Status: RECOMMENDATIONS PENDING OWNER CONFIRMATION.** Same shape as Q01 (`Catalog/FontQA-Q01-decisions.json`, confirmed 2026-12-20). Confirming this proposal closes gate G1 per family. It does not admit, release or change a default by itself.

Machine-readable: `Catalog/FontQA-Q02-Q23-decisions.json`. Scope measured from the cmap intersection of every shipped face (Swift-Fonts runtime packs, projection 181423c7): broad-probe = Basic Latin + Latin-1 letters + core Latin Extended-A + modern Greek; european-latin = without Greek; western-latin = Latin-1 letters without the Extended-A probe; basic-latin = A-Z, a-z, 0-9 only; restricted-caps = uppercase only. Math, emoji, language and ornament families keep their own profiles.

Policy for every category: no silent fallback, no synthesized italic or bold, and the engine enforces the stated scope (a scalar outside it is a typed failure).

| Wave | Category | Families | KEEP (broad) | KEEP restricted | Held | Proposed default |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Q02 | serif | 10 | 5 | 5 | – | IBM Plex Serif |
| Q03 | slab | 6 | 1 | 5 | – | Bitter |
| Q04 | mono | 11 | 5 | 5 | Compagnon (face collision) | Cascadia Mono |
| Q05 | condensed | 7 | 2 | 5 | – | Roboto Condensed |
| Q06 | handwritten | 9 | 1 | 8 | – | Caveat |
| Q07 | script | 6 | 0 | 6 | – | Great Vibes |
| Q08 | comic | 5 | 0 | 5 | – | Comic Neue (proposed) |
| Q09 | graffiti | 4 | 0 | 3 | Graffiti Treat (face collision) | – |
| Q10 | blackletter | 8 | 0 | 8 | – | UnifrakturMaguntia |
| Q11 | display | 13 | 1 | 12 | – | Archivo Black |
| Q12 | stencil | 5 | 0 | 5 | – | Black Ops One |
| Q13 | ornamental | 5 | 0 | 4 | EB Garamond Initials (face collision) | Libertinus Serif Initials |
| Q14 | retro | 7 | 0 | 7 | – | Fontdiner Swanky |
| Q15 | grunge | 4 | 0 | 4 | – | Rubik Distressed |
| Q16 | techno | 8 | 2 | 6 | – | Oxanium |
| Q17 | effects | 11 | 0 | 9 | Monofett (proposal), Zilla Slab Highlight (proposal) | Monoton |
| Q18 | tuscan | 4 | 0 | 4 | – | Rye |
| Q19 | math | 4 | 0 | 3 | Lete Sans Math (proposal) | STIX Two Math |
| Q20 | emoji | 5 | 0 | 5 | – | Twemoji |
| Q21 | language | 3 | 0 | 2 | Adobe Source Han Sans (face collision) | – |
| Q22 | unicode-ornaments | 1 | 0 | 1 | – | – |
| Q23 | pua-ornaments | 2 | 0 | 2 | – | – |

## Scope per family

| Selector | Family | Recommendation | Scope |
| --- | --- | --- | --- |
| `serif.plex` | IBM Plex Serif | KEEP_RESTRICTED | european-latin |
| `serif.source` | Source Serif 4 | KEEP | broad-probe |
| `serif.libertinus` | Libertinus Serif | KEEP | broad-probe |
| `serif.roboto` | Roboto Serif | KEEP_RESTRICTED | european-latin |
| `serif.classical` | EB Garamond | KEEP | broad-probe |
| `serif.english-oldstyle` | Libre Caslon Text | KEEP_RESTRICTED | european-latin |
| `serif.transitional` | Libre Baskerville | KEEP_RESTRICTED | european-latin |
| `serif.didone` | Bodoni Moda | KEEP_RESTRICTED | european-latin |
| `serif.literary` | Alegreya | KEEP | broad-probe |
| `serif.humanist` | Gentium | KEEP | broad-probe |
| `slab.default` | Bitter | KEEP_RESTRICTED | european-latin |
| `slab.roboto` | Roboto Slab | KEEP | broad-probe |
| `slab.geometric` | Arvo | KEEP_RESTRICTED | western-latin |
| `slab.classical` | Besley | KEEP_RESTRICTED | european-latin |
| `slab.elegant` | Josefin Slab | KEEP_RESTRICTED | western-latin |
| `slab.expanded` | BioRhyme Expanded | KEEP_RESTRICTED | european-latin |
| `mono.default` | Cascadia Mono | KEEP | broad-probe |
| `mono.plex` | IBM Plex Mono | KEEP_RESTRICTED | european-latin |
| `mono.source` | Source Code Pro | KEEP_RESTRICTED | european-latin |
| `mono.libertinus` | Libertinus Mono | KEEP_RESTRICTED | european-latin |
| `mono.roboto` | Roboto Mono | KEEP | broad-probe |
| `mono.programming` | JetBrains Mono | KEEP | broad-probe |
| `mono.operators` | Fira Code | KEEP | broad-probe |
| `mono.compact` | Iosevka Fixed (normal width) | KEEP | broad-probe |
| `mono.accessible` | Atkinson Hyperlegible Mono | KEEP_RESTRICTED | european-latin |
| `mono.typewriter` | Courier Prime | KEEP_RESTRICTED | european-latin |
| `mono.literary` | Compagnon | HOLD | faceIdentityCollision |
| `condensed.roboto` | Roboto Condensed | KEEP | broad-probe |
| `condensed.plex` | IBM Plex Sans Condensed | KEEP_RESTRICTED | european-latin |
| `condensed.humanist` | Fira Sans Condensed | KEEP | broad-probe |
| `condensed.editorial` | Oswald | KEEP_RESTRICTED | european-latin |
| `condensed.signage` | Barlow Condensed | KEEP_RESTRICTED | european-latin |
| `condensed.industrial` | D-DIN Condensed | KEEP_RESTRICTED | western-latin |
| `condensed.serif` | Libre Caslon Condensed | KEEP_RESTRICTED | european-latin |
| `handwritten.default` | Caveat | KEEP_RESTRICTED | european-latin |
| `handwritten.sketch` | Architects Daughter | KEEP_RESTRICTED | european-latin |
| `handwritten.playful` | Mali | KEEP_RESTRICTED | european-latin |
| `handwritten.connected` | Pecita | KEEP | broad-probe |
| `handwritten.tall-caps` | Amatic SC | KEEP_RESTRICTED | european-latin |
| `handwritten.pen` | Kalam | KEEP_RESTRICTED | european-latin |
| `handwritten.marker` | Shantell Sans | KEEP_RESTRICTED | european-latin |
| `handwritten.school-grundschrift` | Playwrite DE Grund | KEEP_RESTRICTED | european-latin |
| `handwritten.uncial` | Uncial Antiqua | KEEP_RESTRICTED | european-latin |
| `script.calligraphic` | Great Vibes | KEEP_RESTRICTED | european-latin |
| `script.spencerian` | Ballet | KEEP_RESTRICTED | european-latin |
| `script.brush` | Pacifico | KEEP_RESTRICTED | european-latin |
| `script.monoline` | Sacramento | KEEP_RESTRICTED | european-latin |
| `script.chancery` | Tangerine | KEEP_RESTRICTED | western-latin |
| `script.signature` | Mrs Saint Delafield | KEEP_RESTRICTED | western-latin |
| `comic.default` | Comic Neue | KEEP_RESTRICTED | western-latin |
| `comic.dialogue` | Delius | KEEP_RESTRICTED | western-latin |
| `comic.classic` | Balloon Talk | KEEP_RESTRICTED | european-latin |
| `comic.action` | Bangers | KEEP_RESTRICTED | european-latin |
| `comic.cartoon` | Bubblegum Sans | KEEP_RESTRICTED | western-latin |
| `graffiti.default` | Sedgwick Ave | KEEP_RESTRICTED | european-latin |
| `graffiti.bubble` | Bubblez Graffiti | KEEP_RESTRICTED | basic-latin |
| `graffiti.angular` | Graffiti Treat | HOLD | faceIdentityCollision |
| `graffiti.spray` | Rubik Spray Paint | KEEP_RESTRICTED | european-latin |
| `blackletter.fraktur` | UnifrakturMaguntia | KEEP_RESTRICTED | western-latin |
| `blackletter.textura` | Pirata One | KEEP_RESTRICTED | european-latin |
| `blackletter.schwabacher` | Offenbacher Schwabacher CAT | KEEP_RESTRICTED | western-latin |
| `blackletter.rotunda` | Mala Tempora Currunt | KEEP_RESTRICTED | basic-latin |
| `blackletter.heavy` | UnifrakturCook | KEEP_RESTRICTED | western-latin |
| `blackletter.geometric` | Germania One | KEEP_RESTRICTED | western-latin |
| `blackletter.hybrid` | Grenze Gotisch | KEEP_RESTRICTED | european-latin |
| `blackletter.manuscript` | Missaali | KEEP_RESTRICTED | basic-latin |
| `display.black` | Archivo Black | KEEP_RESTRICTED | european-latin |
| `display.condensed-black` | Anton | KEEP_RESTRICTED | european-latin |
| `display.tall-caps` | Bebas Neue | KEEP_RESTRICTED | european-latin |
| `display.block` | Bungee | KEEP_RESTRICTED | european-latin |
| `display.slab-vintage` | Ultra | KEEP_RESTRICTED | european-latin |
| `display.slab-black` | Alfa Slab One | KEEP_RESTRICTED | european-latin |
| `display.wide-caps` | Syncopate | KEEP_RESTRICTED | european-latin |
| `display.editorial` | Playfair Display | KEEP_RESTRICTED | european-latin |
| `display.inscriptional` | Cinzel | KEEP_RESTRICTED | european-latin |
| `display.libertinus` | Libertinus Serif Display | KEEP | broad-probe |
| `display.fine` | Instrument Serif | KEEP_RESTRICTED | european-latin |
| `display.fatface` | Abril Fatface | KEEP_RESTRICTED | european-latin |
| `display.byzantine` | GFS Nicefore | KEEP_RESTRICTED | basic-latin |
| `stencil.military` | Black Ops One | KEEP_RESTRICTED | european-latin |
| `stencil.signage` | Allerta Stencil | KEEP_RESTRICTED | basic-latin |
| `stencil.industrial` | Saira Stencil One | KEEP_RESTRICTED | european-latin |
| `stencil.serif` | Stardos Stencil | KEEP_RESTRICTED | western-latin |
| `stencil.condensed` | Big Shoulders Stencil | KEEP_RESTRICTED | european-latin |
| `ornamental.libertinus` | Libertinus Serif Initials | KEEP_RESTRICTED | restricted-caps |
| `ornamental.renaissance` | EB Garamond Initials | HOLD | faceIdentityCollision |
| `ornamental.byzantine` | GFS Eustace | KEEP_RESTRICTED | restricted-caps |
| `ornamental.inscriptional` | Cinzel Decorative | KEEP_RESTRICTED | european-latin |
| `ornamental.floral` | Morris Jenson Initialen | KEEP_RESTRICTED | basic-latin |
| `retro.googie` | Fontdiner Swanky | KEEP_RESTRICTED | western-latin |
| `retro.atomic` | Atomic Age | KEEP_RESTRICTED | european-latin |
| `retro.diner` | Cherry Cream Soda | KEEP_RESTRICTED | western-latin |
| `retro.signage` | Ranchers | KEEP_RESTRICTED | european-latin |
| `retro.pulp` | Carter One | KEEP_RESTRICTED | western-latin |
| `retro.space-age` | Michroma | KEEP_RESTRICTED | european-latin |
| `retro.automotive` | Deftone Stylus | KEEP_RESTRICTED | european-latin |
| `grunge.distressed` | Rubik Distressed | KEEP_RESTRICTED | european-latin |
| `grunge.typewriter` | Special Elite | KEEP_RESTRICTED | european-latin |
| `grunge.stamp` | Frijole | KEEP_RESTRICTED | western-latin |
| `grunge.dry-brush` | Road Rage | KEEP_RESTRICTED | european-latin |
| `techno.futuristic` | Oxanium | KEEP_RESTRICTED | european-latin |
| `techno.sci-fi` | Orbitron | KEEP_RESTRICTED | basic-latin |
| `techno.tubular` | Audiowide | KEEP_RESTRICTED | european-latin |
| `techno.pixel` | Press Start 2P | KEEP | broad-probe |
| `techno.micro-pixel` | Tiny5 | KEEP | broad-probe |
| `techno.terminal` | VT323 | KEEP_RESTRICTED | european-latin |
| `techno.digital` | DSEG7 Classic | KEEP_RESTRICTED | basic-latin |
| `techno.glitch` | Rubik Glitch | KEEP_RESTRICTED | european-latin |
| `effects.multiline` | Monoton | KEEP_RESTRICTED | european-latin |
| `effects.inline` | Alumni Sans Inline One | KEEP_RESTRICTED | european-latin |
| `effects.outline` | Londrina Outline | KEEP_RESTRICTED | western-latin |
| `effects.extruded` | Rampart One | KEEP_RESTRICTED | western-latin |
| `effects.wireframe` | Tilt Prism | KEEP_RESTRICTED | european-latin |
| `effects.dotted` | Codystar | KEEP_RESTRICTED | western-latin |
| `effects.stitched` | Hovden Stitch | KEEP_RESTRICTED | restricted-caps |
| `effects.motion` | Faster One | KEEP_RESTRICTED | european-latin |
| `effects.sketch` | Fredericka the Great | KEEP_RESTRICTED | western-latin |
| `tuscan.inline` | Rye | KEEP_RESTRICTED | western-latin |
| `tuscan.split` | Sancreek | KEEP_RESTRICTED | european-latin |
| `tuscan.shaded` | Ewert | KEEP_RESTRICTED | western-latin |
| `tuscan.spiked` | Arbutus | KEEP_RESTRICTED | european-latin |
| `math.default` | STIX Two Math | KEEP_RESTRICTED | math-profile |
| `math.plex` | IBM Plex Math | KEEP_RESTRICTED | math-profile |
| `math.libertinus` | Libertinus Math | KEEP_RESTRICTED | math-profile |
| `math.sans` | Lete Sans Math | DESIGN_DECISION_REQUIRED | designProposal |
| `effects.enclosed` | Monofett | DESIGN_DECISION_REQUIRED | designProposal |
| `effects.highlight` | Zilla Slab Highlight | DESIGN_DECISION_REQUIRED | designProposal |
| `emoji.classic` | Twemoji | KEEP_RESTRICTED | emoji-profile |
| `emoji.3d` | Noto 3D Emoji | KEEP_RESTRICTED | emoji-profile |
| `emoji.flat` | Fluent Flat | KEEP_RESTRICTED | emoji-profile |
| `emoji.editorial` | OpenMoji Color | KEEP_RESTRICTED | emoji-profile |
| `emoji.playful` | Blobmoji 2 | KEEP_RESTRICTED | emoji-profile |
| `language.arabic` | IBM Plex Sans Arabic | KEEP_RESTRICTED | language-profile |
| `language.hebrew` | IBM Plex Sans Hebrew | KEEP_RESTRICTED | language-profile |
| `language.cjk` | Adobe Source Han Sans | HOLD | faceIdentityCollision |
| `ornaments.classic` | Ornaments Classic | KEEP_RESTRICTED | ornament-resource |
| `ornaments.historical` | Ornaments Historical | KEEP_RESTRICTED | ornament-resource |
| `ornaments.flourish` | Ornaments Flourish | KEEP_RESTRICTED | ornament-resource |

## Decisions requested

1. Confirm KEEP / KEEP_RESTRICTED with the measured scope for every family above.
2. Confirm the proposed default per category (from the catalogue `defaultCandidate`); graffiti, language and the ornament groups have none.
3. Decide the three design proposals (Monofett, Zilla Slab Highlight, Lete Sans Math): accept, or keep out of the runtime.
4. The four face-collision families stay held until the engine selects named faces; no decision needed now.
