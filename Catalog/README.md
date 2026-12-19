# Font catalog R1 / vendor custody

This is the working family registry for the Docs App Family / Swift Graphics typography program, reconciled against the immutable B01–B07 records in Swift-Graphics-Design (`15d27ccc569bb18cfa3be6450ecacc14c1fdacab`) and the current Swift-Fonts runtime manifest.

- **149 target identities**, not 149 individual binary files: 132 B01–B06 design identities + 4 math (Lete Sans Math proposal) + 5 latest user-selected emoji styles + 3 supplementary language identities + 2 Effects proposals + 3 separate ornament resource families.
- 146 design-accepted, conditional or existing asset-candidate identities; 3 explicit review-required proposals (Lete Sans Math, Monofett, Zilla Slab Highlight). No promotion solely to meet the count.
- 21 frozen semantic primary categories, plus two separate non-text ornament groups. Canonical selectors and family IDs are separate; runtime bindings are not altered.
- **5 existing registered runtime asset families / 11 files**; Source Sans 3 static and Cascadia Mono existing cuts are left unchanged. This branch does not admit new runtime assets.
- **11 W01 source-vendored families / 44 font binaries / 78 files**, 18,725,120 font bytes (18,840,971 total bytes). The exact W01 source bytes are copied from the original Graphics-Design pinned source custody into Swift-Fonts `Vendor/Fonts/sans/` (not SwiftPM resources). Each copied file's size, SHA-256 and Git blob were checked against the original lock, and the target Git blob identity matched.
- All W01 source licenses and metadata preserved. Source Sans 3 variable TTFs are source candidates, not replacements for the already shipped static OTFs.
- W01 Q01 recommendations retained. Quicksand → Comfortaa still a proposed replacement; no silent swap. Native and export acceptance remains HOLD. Specialized Western-Latin scopes are distinguished from core Western Latin + modern Greek.
- Existing runtime or source custody is not the same as user design selection, native registration, product release approval, or measured shaping.

Files:

- [FontCatalog-R1.json](FontCatalog-R1.json): machine-readable target registry, per-family evidence, candidate/conditional status, source custody, runtime and next qualification gate.
- [FontVendor-W01-sans.lock.json](FontVendor-W01-sans.lock.json): original lock content, reconstructed as JSON, provenance in R1 registry.
- [FontQA-Q01-decisions.json](FontQA-Q01-decisions.json): prior proposed visual decisions, not newly executed here.
- [FontVendor-W01-transfer.json](FontVendor-W01-transfer.json): independently rehashed transfer evidence for every copied file.

## Qualification sequence

1. Source custody (immutable release/commit, notices, file identity, cmap/axes/metadata, no misleading license certification).
2. Category review and explicit KEEP / REPLACE / HOLD, with visual comparison and scope.
3. Native Apple and portable shaping/render/export QA, documented fallbacks, rights review.
4. Only then change the existing `Sources/Fonts/Resources/Fonts/manifest.json`, respecting its stable family IDs. No implicit selector/default migration.

Continue with serif and slab next; mono, condensed, and successive categories follow. CJK/color emoji have separate size, color-format, license and sequence-coverage gates. Deco Stamp stays excluded; no ASCII-remapped decorative font or global PUA fallback.

Run `python3 Tools/verify_font_catalog.py` from the repository root. This is custody / registry verification, not a visual or platform certification.
