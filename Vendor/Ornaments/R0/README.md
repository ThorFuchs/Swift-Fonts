# Swift Ornament Fonts — R0 vendor candidate

**Status:** R0 is implemented; Linux binary/shape/vector/unhinted raster qualification PASS. Apple platforms, document export, and actual Swift integration remain acceptance gates. No repository was modified.

## Runtime inventory

| Family ID | Display name / PostScript name | Unicode policy | Count |
|---|---|---|---:|
| ornaments.classic | Ornaments Classic / OrnamentsClassic-Regular | Entire U+1F650–U+1F67F plus 15 selected standard symbols | 63 |
| ornaments.historical | Ornaments Historical / OrnamentsHistorical-Regular | PUA only, original source positions | 29 |
| ornaments.flourish | Ornaments Flourish / OrnamentsFlourish-Regular | PUA only, original source positions U+E0F5–U+E0FF | 11 |

All 103 glyphs have one manifest entry and one exact outline SVG. The 3 OpenType files are two TrueType-flavor fonts (.ttf) and one CFF-flavor font (.otf). They total 90,248 bytes (88.13 KiB). All cmap subtables carry only approved ornament codepoints. No ASCII, including spaces, is mapped; normal text and whitespace belong to normal text runs. No GSUB/GPOS/GDEF is shipped. No user-facing Dingbat category is introduced.

Decision: the classic font deliberately retains all 48 codepoints for completeness, including rockets, ornamental punctuation, ampersands and checkerboard patterns (20 entries not exposed in the default ornament picker). It also includes U+2619, U+2766–U+2767, and U+273B–U+2746. The default picker contains 83 entries across the three families. This is coverage of these defined symbols, **not** a claim of full Unicode 17 text coverage.

## Layout

- `fonts/`: runtime subset files. These are the only font binaries to ship in products.
- `ornaments.json`: v1 catalog, font identities, stable IDs, scalar, source and vector digests, categories, display labels, exact bounds/advance/LSB in font units.
- `vectors/`: one tightly bounded SVG per ornament, y-down coordinates, monochrome currentColor. Do not equate SVG tight bounds with font advance or baseline.
- `sources/`: exact upstream inputs, provided for offline reproducibility; **not runtime bundle inputs**.
- `licenses/`: original SIL OFL 1.1 notices, unmodified. Keep these with the corresponding font distributions. Source metadata and release URLs are in the manifest.
- `build.py`, `verify.py`, `freetype_unhinted.py`, `specimen.py`: reproducible offline generation and QA.
- `qa/qualification.json`: machine-readable test report.
- `Ornament-Specimens.png`: rendered using the actual generated font binaries; no font fallback for the specimens.

## Semantic integration contract (proposal, not implemented in the Swift engine)

1. Persist `ornamentID` (e.g. `ornament.historical.ef90`) for a private ornament/decoration. Resolve it in the versioned registry, then explicitly select its font and scalar. Never persist an isolated PUA scalar as globally semantic text, never substitute a normal letter, never use a global PUA fallback. IDs are stable and must not be reassigned to different shapes. Preserve source/registry versions in reproducible exports.
2. A standard Unicode ornament can also be represented as its actual Unicode scalar in ordinary text. A style-specific ornament reference may be used for an explicitly selected decoration. Choose the ornament run explicitly (including U+2744, which may otherwise be rendered in an emoji style).
3. Store structural meaning of dividers/section breaks independently of ornament styling. Decorative inline elements should not contribute meaningless extracted text; render them with appropriate PDF artifact or HTML accessibility semantics. Text copy/export must not leak opaque PUA without its owning font and metadata.
4. For text rendering, use original font metrics and baseline; for composition, use SVG and explicit layout. Preserve aspect ratio. Tile composition/edge compatibility needs separate visual qualification; catalog categories are descriptive, not a proof of seamless tiling.
5. For EPUB, embed the selected subset and OFL notice; scope its CSS family to ornament spans, not body fallback. For PDF, verify actual embedding and ToUnicode/structure behavior on the intended engine. No export acceptance is claimed here.

Illustrative RawDoc data (not a confirmed schema):

```json
{"type":"ornament","ornamentID":"ornament.historical.ef90","role":"decorative"}
```

## Source provenance and licensing

The build verifies exact SHA-256 values for the three source binaries, which were retrieved from the following release/distribution locations:
- Noto Sans Symbols 2 v2.008: https://github.com/notofonts/symbols/releases/tag/NotoSansSymbols2-v2.008 (full TrueType file from release archive).
- Junicode v2.226: https://github.com/psb1558/Junicode-font/releases/tag/v2.226 (static Regular TTF).
- Foglihten No07 0.871: https://www.dafont.com/foglihtenno07.font (author-published Regular OTF).

All three upstream font binaries declare OFL and fsType=0. Derived family, full and PostScript names are different from upstream; CFF internal naming is also changed. Original copyright and license metadata remain embedded. Some bundled notices use older copyright years than in-font metadata; both are deliberately preserved. The SVG outline collection retains corresponding upstream font provenance and OFL notices as a conservative distribution policy, rather than asserting an alternative license. The R0 implementation scripts are provided as project work product; no new software license is selected on the user's behalf.

## Reproduce

Python 3.12, pinned FontTools and Pillow per requirements.txt; system HarfBuzz and FreeType shared libraries are required for verification. The supplied Linux witness uses HarfBuzz 10.2.0 and FreeType 2.14.3 (Pillow); the native system FreeType used by the unhinted check is queried separately in the machine-readable report. The PNG specimen also requires installed DejaVu Sans fonts as label fonts.

```sh
python -m pip install -r requirements.txt
python build.py
python verify.py
python specimen.py
```

Expected: 103 exact outline/metric matches, 103 single-glyph HarfBuzz matches, 206 exact unhinted raster matches at 32 and 96 pixels, zero ASCII mappings. Because Junicode's auto-hinter operates against the full face, ordinary hinted rendering differs at the sampled sizes after the removal of its alphabet. All 58 Junicode unhinted raster comparisons match exactly, as do the source and generated outline and design metrics. Default raster parity is 148/206 overall, all subsets render nonempty. This is a known difference, not a hidden failure.

## Release gates still open

- CoreText/SwiftUI font registration and explicit runs for all supplementary-plane Classic characters and all PUA glyphs (macOS and iOS/iPadOS); assert no unintended fallback.
- Swift Font Engine registry and RawDoc ID resolver, normal text/ornament segregation, copy/accessibility behavior and baselines.
- Actual PDF and EPUB exports, font embedding and text extraction, plus rendering comparisons at small point sizes; accept/adjust historical auto-hinting only after visual review.
- OTS sanitizer or equivalent additional platform-specific parser acceptance.
- Product-level legal/attribution review and owner approval of R0 metadata, naming and categories. No upstream repository or consumer repo is altered.
