# Swift-Fonts

The vendored font files of the Swift diagram family, in pinned versions and
with their licences. This package holds assets and verifies byte-derived face identity metadata.
Face selection, shaping, measuring and rendering live in
[Swift-Typography](https://github.com/ThorFuchs/Swift-Typography), and the
semantic font roles (`font.body`, `font.heading`, …) live in
[Swift-DesignTokens](https://github.com/ThorFuchs/Swift-DesignTokens), which
refer to the families here by id.

It is a separate repository because SwiftPM always clones a whole repository:
keeping the font files here keeps the logic packages small.

## Place in the dependency graph

```
Swift-Fonts ─→ Swift-Typography ─┐
               Swift-Color ──────┴→ Swift-DesignTokens → Swift-DiagramKit → engines → Swift-Diagrams
```

Swift-Fonts depends on nothing.

## Layout

- `Sources/Fonts/Resources/Fonts/manifest.json` lists every family: `id`,
  `displayName`, the upstream `version`, the SPDX `license` and its `files`.
- The font files and each family's licence text sit next to it.
- `FontLibrary` reads the manifest and returns file URLs.
- `FontCatalog` is the provider API: tagged selector/family-ID lookup with
  typed outcomes and exact, byte-verified face descriptors, read from
  `catalog-projection.json`. See [Docs/Provider-API.md](Docs/Provider-API.md).

A test checks that every file the manifest names exists.

Packed families can also be fetched one at a time instead of linked; see
[Docs/Delivery.md](Docs/Delivery.md).

## Status

Ornament vendor candidate (R0), plus the two UI families that the widget engine in
Swift-Composition-Graphics draws with. Other families remain to be admitted. The [R1 working registry and source custody](Catalog/README.md) records the 149-family target and separates source-candidate files from the existing runtime manifest.

## UI families

| id | Family | Upstream | Files | Licence |
| --- | --- | --- | --- | --- |
| `source-sans-3` | Source Sans 3 | Adobe, release `3.052R` (npm `source-sans@3.52.0`, sha256 `49cf78dd…fdfa88`) | `SourceSans3/`: Regular, It, Medium, Semibold, SemiboldIt, Bold, BoldIt (OTF, unmodified) | OFL-1.1, `SourceSans3/LICENSE.md` |
| `cascadia-mono` | Cascadia Mono | Microsoft, release `v2407.24` (`CascadiaCode-2407.24.zip`, sha256 `e67a68ee…c8474`) | `CascadiaMono/CascadiaMono-Regular.otf` (from `otf/static/`, unmodified) | OFL-1.1, `CascadiaMono/LICENSE` |

The ids match the font candidates in Swift-Graphics-Design's `fonts.json` (`sans`, `mono.cascadia`).

## Ornament assets (R0 candidate)

The vendoring boundary is strict: no alphabet or digit may be reinterpreted as
a decorative glyph. The resource manifest now lists three derived OpenType
families, Classic (63 Unicode ornaments), Historical (29 PUA glyphs) and
Flourish (11 PUA glyphs). Their 103 SVG equivalents and full semantic catalog
live at `Sources/Fonts/Resources/Fonts/Ornaments/`. The upstream release,
font hashes, source coordinates, PUA scope, categories and vector hashes are
in `Ornaments/ornaments.json`. Its source paths are relative to the original
R0 build layout; actual source binaries reside in `Vendor/Ornaments/R0/sources/`.
These are not included in the SwiftPM resource bundle.

The repository's Apache-2.0 code license does not override the font and
outline assets' OFL-1.1 terms. Keep the corresponding upstream notices in
`Ornaments/licenses/`. The preexisting manifest `version` identifies the
upstream release (the derived font binaries have their own version 1.000).

See [R0 provenance and limitations](Vendor/Ornaments/R0/README.md) and
[actual glyph specimen](Vendor/Ornaments/R0/Ornament-Specimens.png).
The original build and offline qualification are replayable:
`python Vendor/Ornaments/R0/qualify.py` (see pinned requirements and system
HarfBuzz / FreeType dependencies in the R0 README). The R0 SHA256SUMS
describes the original reassembled layout, not the new repository layout.

Native registration, shaping and rendering are owned by Swift-Typography.
Graphics engines may resolve the same stable ornament IDs to the canonical
SVG resources here rather than fork the catalog. No product typography
or general font fallback logic belongs in Swift-Fonts.

### Future font admission

This is the asset authority for text, math, symbol and emoji fonts, with
pinned upstream releases, redistribution notices, exact digests and QA.
The agreed emoji slots are `emoji.classic` (Twemoji default),
`emoji.3d` (Noto 3D), `emoji.flat` (Fluent Flat), `emoji.editorial`
(OpenMoji Color) and `emoji.playful` (Blobmoji 2). These are a selection
plan, not vendored/qualified font files in this change. Each must still pass
provenance, license, format, Unicode 17 sequence coverage and platform QA;
do not infer the font binary's license from the artwork license. No generic
ASCII-remapped dingbat or monochrome emoji collection is planned.
