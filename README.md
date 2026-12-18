# Swift-Fonts

The vendored font files of the Swift diagram family, in pinned versions and
with their licences. This package holds assets only: reading OpenType tables,
shaping, measuring and rendering live in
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

A test checks that every file the manifest names exists.

## Status

Scaffold. No fonts are vendored yet.
