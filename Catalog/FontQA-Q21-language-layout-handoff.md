# Q21 — Language Extensions: source-to-engine handoff

The catalog selections remain conditionally accepted per B07. The language
extensions are opt-in supplementary assets, not a replacement for the Western
Latin + Greek core and not globally installed fallback fonts.

## Source custody and reference results

IBM Plex Sans Arabic and Hebrew: all eight original publisher OTF weights in
each package, immutable author Git commit, exact original notices, all 16
faces pass the sampled isolated HarfBuzz OpenType runs without gid0. Arabic
joining comparison produces three distinct contextual glyph IDs where
disabling joining features produces identical isolated glyph IDs; lam-alef
ligature and marked runs are recorded. Hebrew final letters, niqqud and
mixed punctuation probes are recorded. Independent FriBidi logical/visual
inverse maps preserve Latin tokens. Pango Fontconfig/FreeType/Cairo mixed
paragraphs use fallback=false, no unknown glyphs, and check every serialized
run's font checksum equals the exact Regular OTF SHA-256. The specimen was
visually reviewed after discovering that the default macOS Pango Cairo
backend was not using the selected files; forcing the Fontconfig backend and
verifying each run resolved that issue. This establishes sampled reference
behavior, not native Swift correctness.

Adobe Source Han Sans: author 2.005R pinned exact Regular/Bold OTC files,
one optional family with explicit ja, ko, zh-Hans, zh-Hant-TW and zh-Hant-HK
selection. Original license/README identified; binary acquisition HOLD
until both collections match pinned size and upstream Git blob. No substitute,
unverified TTC or partial face registration. Count physical container files
and catalog identities separately from actual indexed faces.

## Required native / export fixtures (all HOLD)

- Preserve logical Unicode text; use bidi paragraph base direction, run
  itemization, embedding levels and isolates. Do not reverse source strings.
- Arabic: contextual joining and lam-alef, combining diacritics (including
  stacked marks), Arabic-Indic digits and Latin numbers, punctuation, ZWJ/ZWNJ
  fixtures, shaping across cluster and style boundaries. Persian label is
  just a probe, not full Persian/Urdu admission.
- Hebrew: final letters, niqqud and marks, Hebrew maqaf, mixed numbers and
  English tokens in both paragraph directions; selection/caret/hit testing
  follows logical ranges and shaped cluster boundaries.
- CJK: persist explicit BCP 47 locale, exact container identity, face index
  and PostScript name. Enumerate actual OTC faces and compare common Han
  scalars with region-specific forms and locl. Inspect kana and Hangul labels,
  punctuation, mixed Western text, line breaking and small label size.
  Do not default an unspecified Han locale or select five unrelated families.
- Reconcile CoreText/Apple and HarfBuzz/Linux output by shaping/layout
  invariants, not assuming glyph IDs from distinct containers are comparable.
  Confirm PDF text extraction and embedding, HTML/EPUB language and bidi
  markup, SVG accessible semantics or explicit outline mode. Verify clipping,
  visual order, grapheme-aware caret mapping and roundtrip source text.
- Package only opt-in assets; initially assess Regular/Bold, no implicit
  weight synthesis, measure CJK payload and cache/registration footprint.
  Retain all licensed original source cuts in Swift Fonts. Final license and
  embedding review remains independent of fsType=0.

No change to the authoritative runtime projection, public aliases or default
roles; B07 conditional decisions and prior specialist holds unchanged.
