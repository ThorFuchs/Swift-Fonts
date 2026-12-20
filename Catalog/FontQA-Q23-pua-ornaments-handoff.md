# Q23 — PUA Ornaments: consumer integration

The two preexisting R0 ornament assets are requalified in place. Historical
uses 29 explicit Junicode ornament target glyphs; Flourish uses 11 explicit
Foglihten ornament target glyphs. Both original fonts and derived subsets,
OFL notices, 40 canonical SVGs, registry identities and picker flags remain
byte-identical. Both subsets contain **only** their own disjoint BMP private
use scalars, without ASCII, public Unicode or GSUB/GPOS substitution features.

## Resolver boundary

- Persist the stable explicit ornament ID (e.g. `ornament.historical.ef90`
  or `ornament.flourish.e0f7`), registry/source version, and owning family
  as required for reproducible renderings. Resolve to the exact font file,
  scalar, metrics and SVG. Reject unknown or mismatched identifiers; a
  bare private-use scalar is **not** a standard semantic character.
- Never route normal text, punctuation, ASCII letters or another font's PUA
  values through these families. The original source fonts' `ornm` feature
  deliberately substitutes ASCII glyphs when enabled; the subset removes
  all such substitution tables. Do not copy this behavior into consumers.
- Use explicit owner-only ornament runs, checking actual shaped font and
  glyph identity. Do not globally register a fallback for PUA, and do not
  fall back to another ornament or system text font on failure.
- Keep structural dividers, decoration and logical text distinct. Decorative
  objects should not inject uninterpretable PUA into copy, search, screen
  readers or PDF extraction. Supply a meaningful accessibility label only
  if the decoration has meaningful document content.
- Font mode uses original advance, bearing, baseline and glyph bounds.
  SVG mode uses exact tight y-down SVG paths with their separate viewBox;
  preserve aspect ratio and use explicit sizing/position and coloring.
  "Tile" category is descriptive; seamless tiling/edge fit remains a separate
  composition/optical test.
- Classic Q22 is distinct: genuine standard Unicode scalars can retain their
  literal Unicode semantics; Historical and Flourish cannot. The complete
  103-ID registry shares consistent identity rules without combining their
  Unicode policies.

## Verification and release gates

The W23 integrity verifier locks 47 existing assets and checks the exact
disjoint codepoint sets, stable IDs, SHA-256, byte count and Git blob,
OFL notice and SVG structure/geometry (eight-decimal viewBox rounding).
The optional inspector uses FontTools/HarfBuzz/Pillow and the unchanged
original R0 FreeType ABI witness. On macOS pass an explicit Homebrew
FreeType dylib via the inspector's --freetype-library argument; no change
to the original R0 tool. In native reference tests, CGFont opens the
exact bundled TTF/OTF, CTFont is built from it without global registration
and every explicit run matches the owning PostScript face, nonzero glyph,
UTF-16 range and advance. Direct nominal lookups reject foreign ornaments;
that is not a guarantee of how arbitrary CTLine fallback will behave.

Both R0 Linux hinted-raster difference and Q23 local exact-default-raster
witness are retained. The source/subset contour and metric match and all
unhinted reference comparisons are exact. No universal hinting guarantee.

Still required: downstream Swift Typography/RawDoc explicit ID resolver and
actual editor/viewer, iOS/iPadOS/visionOS runtime, PDF artifact/embedding/
extraction and EPUB scoped resources, accessibility, OTS parser and final
distribution/licensing review. No runtime manifest, alias or font byte changes.
