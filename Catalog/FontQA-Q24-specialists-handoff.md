# Q24 — specialist source completion; consumer gates

Seven historical acquisition holds are resolved at the **source custody** level. The same 149 catalog family identities and semantic selectors remain; no new family IDs, visual aliases, text fallback, runtime files, or global font registration.

## Exact provenance and constraints

| Source | Provenance | Explicit scope / remaining gate |
|---|---|---|
| Offenbacher Schwabacher CAT 001.001 | Original author-distributed DaFont ZIP, retained in `Vendor/SpecialistArchives/W24`; exact one TTF. | 95 printable ASCII mappings; 22 BMP PUA slots excluded from semantic selection. Embedded Peter Wiegel OFL/GPL+font-exception grant, OFL version unspecified. Original ZIP has no standalone license; exact embedded declaration and labeled canonical OFL-1.1 reference retained. Final version/disposition review HOLD. |
| Missaali 2.0 | MacTeX/TeX Live 2025 package revision 61719: font, upstream OFL and README matched exact installer BOM sizes/checksums. | Historic manuscript/display only; 93/95 ASCII, 432 PUA slots, fsType=8. No blanket modern coverage or fallback. Publisher ZIP not claimed. |
| GFS Nicefore 1.0 | User downloaded official Greek Font Society package; Safari expanded it. Original OTF, OFL and FAQ retained. | 24/24 Greek capitals; caps-style specialist, not modern Greek default. External OFL-1.1 text is final; older embedded 1.1-review1 text preserved; reconcile at distribution gate. |
| Libertinus Serif Initials 7.051 | MacTeX/TeX Live 2025 package rev 72484, exact installer BOM records, original OFL plus author/contributor/log/README. | 26 Latin capitals, zero lowercase; select explicit mapped initials only. Not a body face. Publisher ZIP not claimed. |
| EB Garamond Initials | Author's dedicated repository nightly asset 103629918, tag commit `a11b10a68bc3b55ad16e95af346453702df22b33`, embedded version matches short commit in all six downloaded files. Exact author COPYING at tag Git blob `6049b0c16ca45f6068c8f9ce52ededd44f5fd33e`. | One family; composite, F1 ornament, F2 letter, each exact OTF and TTF. 52 shared cmap scalars and UPM 1000 per format. Composite/F1/F2 advance differs for G (980/980/1000) and T (1000/1000/1006) in both formats. Use same-origin explicit layers with composite advance, never independent text layout. No original ZIP retained, asset digest absent upstream. |
| GFS Eustace 1.0 | Official user-downloaded expanded OTF/OFL/FAQ; exact font Git blob independently agrees with pinned reference `5a4808d3b37157d0bc13bc7682baaa3ca973ad47`. | 24/24 Greek capitals; decorated initials, not body fallback. |
| Morris Jenson Initialen 1.00 | User downloaded author's DaFont distribution; embedded public-domain declaration and author page preserved. | Upper and lower ASCII keys are decorative capital variants, other keys include ornaments. Never substitute ASCII punctuation or lowercase in semantic text. Use stable explicit letter/variant IDs; print-scan provenance and exact variant mapping final review. |

Full author archive hashes are recorded only for the retained Schwabacher ZIP. Expanded GFS, EB Initials and Morris downloads have exact member bytes, local and author/repository evidence, **not** a reconstructed publisher ZIP hash. No unrelated EB Garamond text faces or .DS_Store files were admitted.

## QA

- Twelve SFNTs parsed with checksum verification; full nominal cmap inventory and mapped outlines inspected. Exact-font HarfBuzz and Pillow/FreeType probes at 24/48/96 px; distinguish mapped slots from linguistic meaning.
- All twelve faces: 26/26 nominal Latin capitals and no gid0 for the uppercase probe. Both GFS fonts also map all 24 Greek capitals.
- Local macOS 27.3 CoreText: 360/360 exact isolated letter runs (312 Latin capitals and 48 Greek), matching requested PostScript identity, nominal glyph and string range with no fallback or process-global registration.
- 19 one-byte mutations rejected (seven original desktop files, seven notice files, four receipt/record files, one retained archive). Separate W24 verifier extends exact category-path coverage without changing prior W10/W11/W13 locks.
- All 12 face specimen rows and the explicit EB layer sample rendered from the actual source fonts. The overlay specimen draws F1 and F2 at identical origin, size and baseline; it is not a claim that all renderers are identical or separate colored layer shaping is safe.
- Runtime admission, native downstream engine integration, semantically correct document serialization, PDF/EPUB export/accessibility and final licensing/embedding dispositions still HOLD. No core language or runtime text-font expansion.

## Result

W01–W24: 146 ordinary source families, 364 desktop binaries, 977 exact member files, 257,637,247 bytes; plus the three existing separately qualified R0 ornament families. **149/149 distinct catalog identities have source/asset custody**; 3 design proposals remain proposals and only 5 runtime families/11 runtime descriptors are present. The seven former catalog-only rows become source-only. The closing acquisition ledger is not a production release.
