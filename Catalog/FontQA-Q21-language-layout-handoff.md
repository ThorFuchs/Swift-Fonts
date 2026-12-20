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

Adobe Source Han Sans: exact author 2.005R Regular/Bold OTC files and
root LICENSE/README now source-verified against upstream Git blob identity
and SHA-256. Two collections, 39,581,960 font bytes, 20 actual indexed CFF
faces. Each weight has standard indices 0–4 for ja, ko, zh-Hans, zh-Hant-TW,
zh-Hant-HK, with exact corresponding PostScript names from source; 5–9 are
halfwidth companions (same regional ordering), preserved but not selected
for runtime candidates. All 20 faces have 44,853 nominal cmap scalars and
fsType=0. Sampled exact-face HarfBuzz: 80/80 script probes and 100/100
locale-sensitive Han probes without gid0. All 20 faces give five distinct
locl runs over the same eight-character Han sequence, with seven positions
differing between regional standard defaults per weight. Glyph ID comparisons
are within each shared CFF table with identical glyph order only. Halfwidth
A/1 advances are 500 units (1000 em units), sampled Han is 1000; standard
Latin advances differ by weight. Verified both weights visually without
fallback. [Regional evidence](FontQA-Q21-cjk-regional-reference.json)
includes physical container, index, PS name, locale, metrics and glyph runs.
No runtime registration yet; no arbitrary default Han variant, substitute
or edited/subset original. Compact opt-in distribution remains a size gate.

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
  and PostScript name. Use the source-verified OTC face map and reference Han
  glyph runs to test region-specific forms and locl natively. Inspect kana and Hangul labels,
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
