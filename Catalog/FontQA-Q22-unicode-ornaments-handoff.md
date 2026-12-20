# Q22 — Unicode Ornaments: consumer integration

The preexisting R0 Classic resource is now locked and requalified, not
regenerated. The source and derived binaries, 63 SVGs, original OFL and
registry are byte-identical to the W21 repository tree. 43 picker entries
remain exposed by default; 20 extended glyphs are opt-in. The requested
Unicode scope is exact, not general dingbat or symbol coverage.

## Resolver boundary
- Standard Unicode ornaments may occur in ordinary text as their actual
  scalar. If a particular design glyph is required, resolve only the explicit
  Classic asset, including U+2744 where system emoji routing could intervene.
- Decorative objects should use stable `ornament.classic.<hex>` IDs and
  preserve their canonical Unicode scalar. No implicit character replacement,
  global system fallback, private-use identity, ASCII punctuation rewriting
  or normal-text font selection. Historical/Flourish PUA families are W23,
  not included here.
- Divider semantics, decorative role and visual ornament styling are distinct.
  Copy/extract actual semantic characters if intended; decorative layout
  artifacts should not inject ornamental garbage into logical document text.
- Font mode uses original glyph advance, bearing and baseline. SVG mode
  uses the exact y-down tight viewBox; preserve aspect ratio and distinguish
  bounds from text advance. Tile/edge composition is not certified by category.

## Verification and release gates
The local Classic CTFont test opens the exact bundled file with CGFont, checks
63 single-glyph runs and PostScript identity, measures advances and verifies
UTF-16 ranges including 48 supplementary scalars. No global registration
or font synthesis; the native reference passes. Python's standard-library
catalog verifier checks all 67 existing file identities and scalar policy.
The optional fontTools/HarfBuzz/Pillow inspector compares source outlines,
metadata, actual glyphs and SVG paths and emits the contact sheet.

Still required: integration into Swift Typography explicit font resolution
and actual consumer editor/viewer, iOS/iPadOS/visionOS runtime, semantic
Unicode extraction and PDF embedding/artifact tagging, EPUB scoped CSS and
OFL notices, accessibility, OTS parser and final distribution review. No
runtime manifest, aliases, default-role promotion or font bytes changed.
