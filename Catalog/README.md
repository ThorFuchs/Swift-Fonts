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

## FV-W02 — Serif (source custody, 19 Dec 2026)

- **10 Serif source families / 44 desktop font binaries / 90 exact files**, 29,890,728 font bytes (30,115,658 total). Together W01+W02: 21 source families, 88 font binaries, 168 exact files. Runtime manifest remains unchanged, 5 registered families/11 files.
- Nine families are the exact flat source-directory files of Google Fonts commit `9710da1eacb3be272583c3224dcb70f9da6eadbb`; nested article assets are outside font-source custody.
- Gentium is the exact **SIL Gentium v7.000** release (commit `75fb5e07fcc24e51dc82799d739655ec2de67c54`, official ZIP SHA-256 `313e64963ba27851356060a725d36ce01680e5c5c63f46e4b40f15741c043e21`, verified before extraction). Ten desktop TTF faces and five root notice/metadata files copied intact. No old Gentium Plus, Gentium Book or web-font copies. Archive member paths and digest are locked; extracted byte identities verified in Git.
- [W02 lock](FontVendor-W02-serif.lock.json), [transfer evidence](FontVendor-W02-transfer.json), [Q02 intake and decision gates](FontQA-Q02-serif-intake.json). Coverage is measured from best cmap with .notdef excluded; raw range-slot and block mapping counts plus finite extended core probes. It is not complete language/shaping/semantic coverage. Reproduce nominal inspection using `python3 Tools/inspect_font_source.py <font>` with fontTools 4.61.1.
- Source Serif 4, EB Garamond, Alegreya and Gentium pass the extended core cmap probe in every face. Libertinus Serif lacks only the expanded Greek probe's U+037E (canonical decomposition U+003B); explicit normalization/shaping test remains open. IBM Plex Serif has no modern Greek probe characters. Default, restricted-scope, PUA and visual category decisions are HOLD, not automatic replacements.
- The verifier automatically discovers declared W01/W02 (and future version-compatible) wave locks, independently checks exact byte/transfer evidence, registry counts, provenance and the registered runtime manifest. No fixed 149 build requirement after an explicitly recorded design change.

## FV-W03 — Slab Serif (source custody, 19 Dec 2026)

- **6 source families / 16 Original TTFs / 42 exact files**, 1,861,944 font bytes (1,940,928 total bytes). Five OFL-1.1 families and Roboto Slab Apache-2.0 with original LICENSE.txt and COPYRIGHT.txt retained. No change to existing registered runtime families or semantic selectors.
- Every direct family file is from Google Fonts commit `9710da1eacb3be272583c3224dcb70f9da6eadbb`; Roboto Slab is in `apache/robotoslab`. [W03 lock](FontVendor-W03-slab.lock.json), [transfer evidence](FontVendor-W03-transfer.json), [Q03 decision gates and alternate probes](FontQA-Q03-slab-intake.json).
- Across W01–W03: 27 source families, 104 font binaries, 210 exact files. **149 target identities / 5 registered runtime families** unchanged.
- None of the six passes every expanded core cmap probe. Bitter has complete Western-Latin/ASCII/punctuation/combining probes, but extensive Greek gaps. Roboto Slab only misses U+037E (canonical decomposition U+003B); explicit normalization/shaping, true italic availability and Apache notice review remain open. No default change. Arvo, Besley, Josefin Slab and BioRhyme Expanded require restricted-role review. BioRhyme Expanded lacks ASCII grave accent and division sign; compare the exact variable-width BioRhyme cut rather than silently substitute it.
- Four additional upright-file cmap probes (Zilla Slab, Crete Round, Rokkitt, modern BioRhyme) are pinned comparison evidence only: none resolves the modern Greek gaps, no extra catalog identity or binary admitted. Full visual, semantic mapping, PUA, native/portable shaping and export qualification remain HOLD.
- W03 inspection adds measured unitsPerEm for each face alongside glyphCount, PostScript name and exact byte digests. Source data is not a qualified runtime descriptor.

## FV-W04 — Monospace & Typewriter (partial source custody, 19 Dec 2026)

- **10 of 11 target source families / 35 original binaries / 74 exact files**, 5,496,471 bytes. Across W01–W04: **37 source families / 139 font binaries / 284 exact files / 56,394,028 bytes**. Registry remains 149 targets, 5 registered runtime families/11 files unchanged. Iosevka Fixed normal width remains HOLD pending acquisition/checksum validation of the pinned official release archive.
- Nine families from pinned Google Fonts commit; Compagnon from the official Velvetyne GitLab snapshot `4f2344df5adb6eaf9ffd9215c5406c0729fb7aa1`, ZIP SHA-256 `abe51f3310726bc1b2a3e92a28633263bfe58d053117a1d77c3d762297b3207d` measured locally, five distributed OTF cuts plus original LICENSE and README. This is a commit snapshot digest, not a publisher-signed release checksum.
- All 35 files checked for nominal printable ASCII advances at default and sampled one-axis extrema and weight 400. 33 pass; Compagnon LightItalic and Medium have differing widths. Compagnon Roman-first review; preserve other cuts for comparison only. Roboto Mono has constant nominal widths despite post.isFixedPitch=0, but upright and italic have different cell widths. GSUB/GPOS, shaped cells, ligation, scalar semantics, visual and native/export checks remain HOLD. No synthetic italic or implicit fallback.
- [W04 lock](FontVendor-W04-mono.lock.json), [transfer evidence](FontVendor-W04-transfer.json), [Q04 intake](FontQA-Q04-mono-intake.json). Reproducible nominal witness in `Tools/inspect_mono_source.py` (fontTools 4.61.1). Cascadia runtime static remains unchanged; source variable files are not replacements.
- User prefers modern **BioRhyme Variable** for existing `slab.expanded` design slot. [Separate candidate custody](FontAlternative-Q03-biorhyme.lock.json): one original variable TTF + four original associated files, original OFL, width 100–125, weight 200–800; experimental width 125 / weight 400 preset. Retain BioRhyme Expanded unchanged pending side-by-side visual/role/semantic and native checks. Do not count as a 150th target, or automatically promote it. Greek and combining gaps remain.

## FV-W04 completion — Iosevka Fixed (19 Dec 2026)

- Official release v34.9.2, commit `81f991a8e4bae8c973f070dc3c4e593df0b195ea`, original hinted TTF ZIP 149,514,164 bytes, SHA-256 `f49675c7309b3abf235f906698eadba20aac2e3250e9fb3bbeb6ade8683fba02` matches published release asset digest. Selected exactly four normal-width original cuts (Regular, Bold, Italic, BoldItalic), excluding 50 other ZIP members (extended, oblique and additional weights). License.md and README.md copied from the exact release commit, not claimed as ZIP members.
- All four complete all eight nominal core cmap probes, fixed ASCII95 advances 500/1000 UPM in each cut; real native italic cuts. Source scope closure only: **11/11 source families / 39 binaries / 80 exact files** for W04. 37/39 files pass fixed ASCII95 nominal probes; Compagnon Medium/LightItalic remain nonfixed. Package-size and runtime admission still HOLD (four Iosevka TTFs alone ~40 MB). Do not automatically ship these binaries, invent transformed files, or change the configured default.
- W04 lock/transfer/Q04 intake extended in place; original 10 families/74 source files unchanged. Mixed-origin release package notices supported by the verifier only when pinned to the same repo and commit with exact upstream Git blob hash.

## FV-W05 — Condensed (source custody, 19 Dec 2026)

- **7/7 source candidates / 57 original desktop font binaries / 87 exact files / 13,743,688 bytes**. Six complete direct flat family directories at Google Fonts commit `9710da1eacb3be272583c3224dcb70f9da6eadbb` (nested article assets excluded). D-DIN Condensed: two exact distributed OTF cuts (regular/bold) + five source notice/metadata files from `amcchord/datto-d-din` commit `e199c8441e758d6e492cd01ef52c3c67ba4bae26`; original OFL font notice and distinct CC-BY-SA-4.0 metadata license included. Fedora 43's official package listing corroborates source attribution, filenames and license split; no independent byte identity to Fedora or corporate-site archive verified. D-DIN final provenance, licensing and visual/native qualification remains HOLD.
- [W05 lock](FontVendor-W05-condensed.lock.json), [transfer evidence](FontVendor-W05-transfer.json), [Q05 intake](FontQA-Q05-condensed-intake.json). Reproducible nominal width witness in `Tools/inspect_condensed_source.py` (fontTools 4.61.1). Fira Sans Condensed alone completes all eight core cmap probes in every face (18 original static cuts incl. 9 native italics). Roboto Condensed Greek probe misses U+037E, Western-Latin probe lacks uppercase sharp S; Plex, Oswald, Barlow, D-DIN and Libre Caslon Condensed have extensive Greek gaps. No automatic Greek admission.
- Nominal upright sample at 400, measured on exact locked W01 normal and W05 condensed source files (wdth 100 for normal variable siblings): Roboto 11.88% narrower, IBM Plex 9.83%, Fira 9.43%. OS/2 width-class 5 in Roboto Condensed, Oswald and Libre Caslon Condensed does not by itself prove a face is not designed condensed. Compare actual shape, case distinction, line fit, x-height, rendering and shaping at intended size. No synthetic horizontal scaling, synthetic italic, implicit fallback, or runtime/default change.
- W01–W05: **45 of 149 target source families / 200 original font binaries / 377 exact files / 110,353,819 bytes**, apart from separate preferred BioRhyme Variable alternative (1 font, 5 files). 5 registered runtime families / 11 files unchanged. Design, semantic mapping, platform, native/export and final distribution remain HOLD.
