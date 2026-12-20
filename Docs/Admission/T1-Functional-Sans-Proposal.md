# Runtime admission proposal T1: functional text sans

**Status: PROPOSAL ONLY.** This document does not admit any family or face, and it
does not change the runtime bundle, `manifest.json`, `catalog-projection.json`,
`Catalog/FontCatalog-R1.json`, `Vendor/` or any `Package.swift`. No default selection
changes. No state change in the catalogue follows from merging this document. Admission
requires an explicit owner decision and the engine-side gates below.

Related: provider qualification #8, control tower #7, engine integration
ThorFuchs/Swift-Typography#22 (section C, items 5–7).

## 0. Evidence base (exact revisions)

| Item | Revision / digest |
| --- | --- |
| Swift-Fonts `main` | `524e89dc14990dab36fdbbdd21be5c760cb1e19c` (5 runtime / 137 sourceOnly / 7 catalogOnly) |
| W24 candidate (draft #26, stacked on #25) | `eeec3d3bfc1b04a1316119268e320b91f231d8f6` (5 / 144 / 0) |
| Catalogue revision | `R1-VENDOR-R0`, custody commit `3576d12a36bf21f71c040cc76f0ff9fbe98ce2c5` |
| Projection SHA-256, `main` | `5b64fd5465b85d47c2046b713bfdb7d806b23342e62c68816ddedc657178526f` |
| Projection SHA-256, W24 | `dd2c919ab9b6967bb665dd0359599683c3c61eabae7122a10c3fec8efac105ea` |
| Custody lock | `Catalog/FontVendor-W01-sans.lock.json` (google/fonts `9710da1eacb3be272583c3224dcb70f9da6eadbb`) |
| Tags | `0.2.0` = `d7ea8b1…`; contains no IBM Plex file. Nothing in this tranche is released. |

The IBM Plex Sans custody blobs are identical on `main` and on W24 (git blobs
`30f837e8…` and `35722e5e…`), and its catalogue entry is byte-identical in both. The
tranche therefore does not depend on the merge order of #25/#26.

All identity values below were recomputed from the custodied bytes
(`git show eeec3d3:<path>`) with `sha256sum`, fontTools 4.69.1 and the projection
tool's own `describe_face` (`Tools/project_runtime_catalog.py` at `eeec3d3`). The
shaping smoke in §2.4 used uharfbuzz 0.57.0. Both are font-level evidence only, not an
engine, CI or target qualification.

### Status vocabulary (kept distinct)

| Term | Meaning here | IBM Plex Sans today |
| --- | --- | --- |
| proposed | named in this document as a tranche candidate | yes |
| accepted (design) | `designStatus` in the R1 catalogue | `ACCEPTED_DESIGN`; Q01 recommendation `KEEP`/`broad-probe` is still `RECOMMENDATIONS_PENDING_USER_CONFIRMATION` |
| source-custodied | exact bytes in `Vendor/`, lock-verified | yes (`W01_SOURCE_VERIFIED`) |
| runtime-present | files in `Sources/Fonts/Resources/Fonts`, projection `state: runtime` | **no** (`sourceOnly`, `HOLD_NOT_ADMITTED`) |
| target-qualified | engine + native/Linux + export targets evidenced | **no** |
| released | contained in a tagged Swift-Fonts version | **no** |

## 1. Scope

**Tranche 1 (T1) = functional text sans, `resourceKind: text`, from already
`ACCEPTED_DESIGN` candidates.** IBM Plex Sans (`ibm-plex-sans`, `sans.plex`) is the
preferred superfamily for T1. This proposal does not pre-empt a selection decision:
the catalogue default candidate for `sans` stays Source Sans 3 (`sans.source`,
Q01 `proposedDefault`), and no token role is remapped.

### Alternatives within the sans category (status, not ranking)

| Family | Selector | Design | Q01 rec. / scope | Custodied cut | Note for a T1 decision |
| --- | --- | --- | --- | --- | --- |
| Source Sans 3 | `sans.source` | ACCEPTED_DESIGN | KEEP / broad-probe | variable TTF `[wght]` 3.052 (default wght **200**, PS `SourceSans3-Roman`) | already runtime-present as **static OTF 3.052R** (7 faces). The runtime cut is not the custodied W01 cut; issue #8 requires confirming it, not inferring it. Not part of T1. |
| IBM Plex Sans | `sans.plex` | ACCEPTED_DESIGN | KEEP / broad-probe | variable TTF `[wdth,wght]` 3.201 | **preferred T1 candidate** (§2) |
| Fira Sans | `sans.humanist` | ACCEPTED_DESIGN | KEEP / broad-probe | 18 **static** TTF 4.203 | the only broad-probe alternative whose custodied cut contains real static Regular/Italic/SemiBold/SemiBoldItalic/Bold/BoldItalic faces (Appendix A) |
| Inter | `sans.interface` | ACCEPTED_DESIGN | KEEP / broad-probe | variable TTF `[opsz,wght]` 4.001, UPM 2048 | variable only; `opsz` axis needs a size policy |
| Roboto | `sans.roboto` | ACCEPTED_DESIGN | KEEP / broad-probe | variable TTF `[wdth,wght]` 3.015, UPM 2048 | Roboto Flex comparator stays excluded |
| Libertinus Sans | `sans.libertinus` | ACCEPTED_DESIGN | KEEP / broad-probe | static TTF 7.051 Regular/Italic/Bold | no SemiBold; the custodied cut has **no GSUB** table (no `liga`/`locl`) |
| Montserrat, Space Grotesk, Encode Sans Expanded, Atkinson Hyperlegible Next | `sans.geometric`, `.grotesque`, `.expanded`, `.accessible` | ACCEPTED_DESIGN | KEEP_RESTRICTED / western-latin-specialist | W01 | restricted specialists; Q01 user decision open; not T1 |
| Quicksand | `sans.rounded` | ACCEPTED_DESIGN | REPLACE_PROPOSED → Comfortaa | W01 | excluded from T1; see §4 |

### Later tranches and separate profiles (not designed here)

- **Serif and Mono (T2, T3).** Same text profile and the same gate table, run per
  category after T1 mechanics are proven: Serif from the Q02 accepted set (for example
  Source Serif 4, EB Garamond), Mono from Q04 (Cascadia Mono is already runtime-present
  and stays untouched; JetBrains Mono, Iosevka Fixed and others are sourceOnly). Mono
  adds a fixed-advance gate; neither tranche is selected by this document.
- **MATH.** IBM Plex Math, STIX Two Math, Libertinus Math and the proposal Lete Sans
  Math belong to the Math track with its own `resourceKind: math`. Admission there
  requires `MATH` table constants, variants and assembly evidence (Q19 handoff) and is
  not a text-sans gate.
- **RTL (Arabic, Hebrew).** IBM Plex Sans Arabic and IBM Plex Sans Hebrew are
  `language` entries with their own profile: Bidi, mark positioning, cluster integrity,
  joining forms and per-language `locl`. They are not admitted with IBM Plex Sans even
  though they share the superfamily.
- **CJK.** Opt-in only, by locale, with explicit TTC face index and an explicit package
  and distribution size decision (Source Han Sans). Never a text fallback.
- **Colour emoji.** Format (COLR/CBDT/SVG), sequences, VS15/VS16, ZWJ and the five-style
  selection from #8 are an emoji profile with its own gates; no text face renders emoji.
- **Unicode ornaments.** `ornaments.classic` (standard Unicode code points) keeps its
  existing runtime row and Q22 gates; it is not a text face.
- **Family-scoped PUA.** `ornaments.historical`/`ornaments.flourish`: stable ornament ID
  plus owning face only, never bare PUA code points as semantic characters, no global
  PUA fallback (Q23). The same rule applies to the two PUA code points found in IBM Plex
  Sans (§2.3).

## 2. T1 candidate faces: IBM Plex Sans

Custody: `Vendor/Fonts/sans/ibmplexsans/` (5 files). Origin: google/fonts
`ofl/ibmplexsans` at `9710da1eacb3be272583c3224dcb70f9da6eadbb`; upstream
`googlefonts/plex` at `3e312890b3b9e47378b30dedfe4196a42151243c`
("Discard static Sans entirely, pretend Var Sans is the only Sans moving forward"),
files from `Google-Fonts-Fixes/fonts/IBM-Plex-Sans/fonts/complete/ttf/`. The
custodied cut is the Google Fonts **variable** release 3.201; no static IBM Plex Sans
cut is custodied (see §3, gate G5).

### 2.1 Identity

| Field | `IBMPlexSans[wdth,wght].ttf` | `IBMPlexSans-Italic[wdth,wght].ttf` |
| --- | --- | --- |
| Vendor path | `Vendor/Fonts/sans/ibmplexsans/IBMPlexSans[wdth,wght].ttf` | `Vendor/Fonts/sans/ibmplexsans/IBMPlexSans-Italic[wdth,wght].ttf` |
| Git blob | `30f837e8b02e8ecddce6cbebc425b1f422392515` | `35722e5e79e3616407f479ece5c60c39c1efd68f` |
| SHA-256 (recomputed = lock) | `3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3` | `0b94c5e981993764db32bf9c610ecc60cbd34ad77ec2f10ba03c64ab75124d8e` |
| Bytes | 537,244 | 599,624 |
| sfnt | TrueType `00010000`, single face, `faceIndex` 0 | TrueType `00010000`, single face, `faceIndex` 0 |
| PostScript name (ID 6) | `IBMPlexSans-Regular` | `IBMPlexSans-Italic` |
| Family / subfamily | IBM Plex Sans / Regular | IBM Plex Sans / Italic |
| Version (ID 5) / `head.fontRevision` | Version 3.201 / 3.201 | Version 3.201 / 3.201 |
| `OS/2.usWeightClass` | 400 | 400 |
| `fsSelection` | `0xC0` (REGULAR, USE_TYPO_METRICS) → upright | `0x81` (ITALIC, USE_TYPO_METRICS) → italic |
| `unitsPerEm` | 1000 | 1000 |
| Glyph count (`maxp`) | 1025 | 1017 |
| Mapped code points (cmap) | 891 | 891 |
| Metrics | typo 1025/−275/0, hhea 1025/−275/0, win 1120/275, xHeight 516, capHeight 698 | same |
| Derived `faceID` (projection tool) | `ibm-plex-sans/regular` | `ibm-plex-sans/italic` |

### 2.2 Static vs variable, axes and real style variants

Both files are variable fonts; there are no static files in custody.

| Axis | min | default | max | Note |
| --- | --- | --- | --- | --- |
| `wght` | 100 | 400 | 700 | named instances 100–700 |
| `wdth` | 75 | 100 | 100 | **no named instance below 100**; proposed scope pins `wdth = 100` |

STAT axes: `wght`, `wdth`, `ital`. Tables include `fvar`, `gvar`, `avar`, `HVAR`,
`MVAR`, `cvar`, `STAT`, `GDEF`, `GSUB`, `GPOS`, `gasp`; no `MATH`, no colour tables.

Real style variants are the two files (upright, italic: a designed italic, not an
oblique). Weights are `fvar` named instances, each with its own PostScript name:

| Instance (wght, wdth=100) | Upright PS name | Italic PS name |
| --- | --- | --- |
| 100 Thin | `IBMPlexSans-Thin` | `IBMPlexSans-ThinItalic` |
| 200 ExtraLight | `IBMPlexSans-ExtraLight` | `IBMPlexSans-ExtraLightItalic` |
| 300 Light | `IBMPlexSans-Light` | `IBMPlexSans-LightItalic` |
| 400 Regular | `IBMPlexSans-Regular` | `IBMPlexSans-Italic` |
| 500 Medium | `IBMPlexSans-Medium` | `IBMPlexSans-MediumItalic` |
| 600 SemiBold | `IBMPlexSans-SemiBold` | `IBMPlexSans-SemiBoldItalic` |
| 700 Bold | `IBMPlexSans-Bold` | `IBMPlexSans-BoldItalic` |

T1 roles need regular, italic, semibold and bold (upright and italic). In the custodied
cut, semibold/bold exist **only** as `wght` instances of the two variable files.

### 2.3 Unicode and language scope (from cmap, both files identical)

| Block | Mapped / assigned |
| --- | --- |
| Basic Latin (U+0020–007E) | 95/95 |
| Latin-1 Supplement (U+00A0–00FF) | 96/96 (incl. NBSP, soft hyphen) |
| Latin Extended-A | 128/128 |
| Latin Extended-B | 33/208 (incl. Romanian ș ț) |
| Latin Extended Additional | 97/256 (Vietnamese U+1EA0–1EF9: 90/90; ẞ U+1E9E) |
| Combining Diacritical Marks | 19/112 |
| Greek and Coptic | 73/135 (modern monotonic Greek; W01 Greek probe: no missing glyph) |
| Cyrillic / Cyrillic Supplement | 192/256 / 2/48 |
| General Punctuation, Currency (€ £ ¥), Super/Subscripts, Number Forms, Arrows, Math Operators (incl. U+2212) | partial (39/111, 19/33, 17/42, 14/60, 22/112, 15/256) |
| Thai | U+0E3F (Baht sign) only: **not** Thai script support |
| Private Use Area | **U+ECE0, U+EFCC** (glyphs `uniECE0`, `uniEFCC`): excluded from scope |
| Hebrew, Arabic, Devanagari, CJK, supplementary planes | none |

Proposed T1 scope: the catalogue's existing `broad-probe` scope string (no new value),
defined concretely as Western/Central European Latin + Vietnamese + modern Greek, with
Cyrillic present but not a core gate (catalogue policy). The two PUA code points and
U+0E3F do not make the face a PUA or Thai resource. Everything else is outside scope
and must fail as a missing glyph, never fall back or be substituted with ASCII.

### 2.4 OpenType features, scripts, languages, direction

- GSUB: `aalt ccmp dnom frac liga lnum locl numr onum ordn rvrn salt sinf ss01 ss02
  ss03 ss04 ss05 ss06 subs sups zero`
- GPOS: `kern mark`
- Scripts (GSUB and GPOS): `DFLT cyrl grek latn`; language systems `ROM`, `MOL`
  (Romanian/Moldavian `locl`) and `BGR` (Bulgarian `locl`). Direction: LTR only.

Font-level HarfBuzz smoke (uharfbuzz 0.57.0, both files, not an engine result):

| Input | Result |
| --- | --- |
| `office`, default features | `o f fi c e`; `fi` ligature merges clusters 2–3 |
| `office`, `liga=0` | `o f f i c e`, one glyph per cluster |
| `Hamburgefonstiv` at wght 400/600/700 (wdth 100) | same glyph IDs; advance 7698 / 7988 / 8109 units (italic 7549 / 7776 / 7873) |
| `Ελληνικά` | nominal Greek glyphs incl. `alphatonos` |
| `GROẞE` | `uni1E9E` |
| `e` + U+0301 | `ccmp` composes to `eacute` in one cluster |
| `ş` with script `Latn`, language `ro` | `locl` → `scommaaccent` |
| `0` with `zero` | `zero.alt02` |
| U+0627 U+0644 (Arabic), U+6F22 (CJK) | `.notdef` (glyph 0), no substitution |

## 3. Per-face gate table

Both faces currently receive the same verdict on every gate; a single row per gate
applies to `ibm-plex-sans/regular` **and** `ibm-plex-sans/italic` unless noted.

| # | Gate | Regular | Italic | Reason / evidence | What closes a HOLD or FAIL |
| --- | --- | --- | --- | --- | --- |
| G1 | Design acceptance and Q01 decision | HOLD | HOLD | `ACCEPTED_DESIGN`; Q01 `KEEP`/`broad-probe` is a recommendation pending user confirmation (`FontQA-Q01-decisions.json`) | explicit owner confirmation of Q01 for `sans.plex` and of T1 membership |
| G2 | Source custody verified | PASS | PASS | SHA-256 and git blob recomputed from custodied bytes equal `FontVendor-W01-sans.lock.json`; upstream google/fonts `9710da1…`, googlefonts/plex `3e31289…`; identical on `main` and W24 | – |
| G3 | License / RFN / embedding | PASS | PASS | OFL-1.1, `OFL.txt` SHA-256 `7e6b2818…07da`, copyright "© 2017 IBM Corp. with Reserved Font Name \"Plex\""; name ID 0 "Copyright 2019 IBM Corp."; `fsType` 0 (installable). Ship unmodified bytes plus `OFL.txt`. RFN: any instancing, subsetting-for-package or rebuild is a Modified Version that may not carry "Plex"; so no self-generated static instances | document-export subsetting disposition is part of G12/G13 |
| G4 | Exact identity recorded | PASS | PASS | §2.1: path, SHA-256, `faceIndex` 0, PS name, weight, style, UPM, glyph count, axes; tool-derived descriptors in §5.2 | – |
| G5 | Static cut vs variable decision | HOLD | HOLD | **Owner decision 2026-12-20: route (b)**, qualify the custodied variable cut through its `fvar` named instances; no static cut is custodied. Swift-Typography's `StaticFaceSelector` still matches only faces with empty `variationAxes`, so the files cannot resolve yet. | Swift-Typography variable-instance support: named-instance selection by `wght` (100–700), `wdth` pinned at 100, any other axis or value a typed failure, resolved identity and cache key carry the effective axis values; then G6, G10, G11 |
| G6 | Style/weight coverage for T1 roles (regular, italic, semibold, bold) | HOLD | HOLD | Upright + true italic present; 600/700 exist only as named instances (§2.2); reachable only after G5 | G5 resolved; then per-role exact-face tests (§5.3) |
| G7 | Unicode/language scope defined, no ASCII substitution | PASS | PASS | Scope `broad-probe` defined from cmap (§2.3); PUA U+ECE0/U+EFCC and U+0E3F explicitly out of scope; no remapping | – (engine enforcement is G9) |
| G8 | Features, direction, language explicit | PASS | PASS | Feature, script and language-system lists recorded (§2.4); LTR only; `liga` default changes clusters and must be explicit in requests that disable it | – (engine-side feature check already validates requested tags against the face's GSUB/GPOS lists) |
| G9 | Missing glyph = typed failure, no fallback | HOLD | HOLD | Font level: `.notdef` for Arabic/CJK in HarfBuzz smoke | Swift-Typography `staticShaperRejectsMissingCoverage…` and `exactIdentityFailuresAreTypedAndNeverSubstitute` with a Plex face: U+0627, U+6F22, U+ECE0 → typed failure, no other face |
| G10 | Native CoreText parity | HOLD | HOLD | no evidence yet | macOS/iOS run of `StaticCoreTextShaper` and `GreekLocalizationParityTests` on the admitted cut: glyph IDs, advances, clusters for the §2.4 cases; for route (b) also CTFont variation attributes `wght` 600/700 at `wdth` 100 |
| G11 | Linux HarfBuzz/FreeType parity | HOLD | HOLD | only the non-qualifying uharfbuzz smoke above; no Swift toolchain run | Linux `StaticHarfBuzzShaper`/`StaticFreeTypeOutlines` run plus `galleryGeometryDump` → `Tools/compare_fonttools_geometry.py` against the admitted files (exact glyph IDs, advances, outlines, ink bounds); route (b) also FreeType design coordinates per instance |
| G12 | Metric / SVG / PDF / EPUB target evidence | HOLD | HOLD | none | per-target face-identity and metric evidence in the later engine/export tasks: line metrics from `USE_TYPO_METRICS` typo values, embedded font identity in PDF/EPUB, outline SVG equality |
| G13 | Accessibility / export semantics | HOLD | HOLD | none | export task evidence: text extractable/searchable, ToUnicode correct for `fi` ligature and composed `eacute`, language tagging; strict export stops on missing glyph before writing |
| G14 | Package size | PASS | PASS | +537,244 / +599,624 bytes; with `OFL.txt` +1,141,324 bytes total, i.e. +45 % on the current 2,511,244 bytes of runtime font files (11 files) | route (a) size must be re-measured on the custodied static files |

Gate counts per face: **PASS 6 (G2, G3, G4, G7, G8, G14) · HOLD 8 (G1, G5, G6, G9–G13) ·
FAIL 0**. Across both faces: PASS 12, HOLD 16, FAIL 0 (G5 moved from FAIL to HOLD by the route (b) decision).

T1 is therefore **not admissible today**. G5 is decided (route (b)); what remains is
engine work and evidence, not a rights or custody problem.

## 4. Open items carried from the handoff

- **Quicksand → Comfortaa** stays `REPLACE_PROPOSED`. It is not a silent replacement:
  `sans.rounded` keeps resolving to Quicksand's identity (sourceOnly) until the owner
  decides. Neither family is in T1.
- **Lete Sans Math, Monofett, Zilla Slab Highlight** stay `PROPOSED_REVIEW_REQUIRED`.
  Source custody is not design acceptance and not admission.
- **GFS Nicefore**: external OFL-1.1 text is final, an older embedded 1.1-review1 text
  is preserved; reconcile at the distribution gate. **Offenbacher Schwabacher CAT**:
  embedded author grant (OFL version unspecified, plus GPL+font-exception wording);
  final version/disposition review HOLD. Both are outside T1.
- **No rights hold is overridden by a green render probe.** Native reference glyph runs
  (Q22–Q24) are rendering evidence, not licence or admission evidence.
- **Source Sans 3 runtime cut**: the runtime static OTF 3.052R and the custodied W01
  variable TTF are different cuts (§1). Its confirmation stays an item of #8 and is not
  changed by T1.
- **Four restricted Western-Latin specialists** keep their Q01 user decision open.
- Status terms remain separate: proposed ≠ accepted ≠ source-custodied ≠
  runtime-present ≠ target-qualified ≠ released (§0).

## 5. Proposed admission mechanics

### 5.1 How a tranche would enter the projection

Only after G1 and G5 are decided, in a separate PR owned by the catalogue session:

1. Copy the custodied font files **byte-identically and without renaming** from
   `Vendor/Fonts/sans/ibmplexsans/` (or from the new static custody, route (a)) to
   `Sources/Fonts/Resources/Fonts/IBMPlexSans/`, together with `OFL.txt`. Never copy the
   whole vendor directory, `METADATA.pb` or `upstream_info.md` into the runtime bundle.
   Bracket and comma characters in the variable file names must pass the provider path
   check and SwiftPM resource bundling on Apple and Linux; this is a test item, not a
   reason to rename.
2. Add one `manifest.json` family (`id: ibm-plex-sans`, `displayName: IBM Plex Sans`,
   `version: 3.201` for the custodied cut, `license: OFL-1.1`, `files`) and set the
   catalogue entry's `runtime` to `REGISTERED_ASSET` with the same file list. The
   catalogue `qualification` block is unchanged except for its next gate.
3. Rebuild and verify:
   `python3 Tools/project_runtime_catalog.py build --catalog Catalog/FontCatalog-R1.json --catalog-commit <sha>`
   then `verify --catalog …`. The row becomes `state: runtime` with
   `admission: candidate` and `scope: broad-probe`; every other row stays byte-identical.
4. Digest check: each copied file's SHA-256 must equal the custody lock value; the
   Swift tests repeat `FontCatalog.verify` on Apple and Linux. The new projection digest
   and counts (from W24: runtime 6 / sourceOnly 143 / catalogOnly 0) are recorded in the
   PR.

`admission: candidate` means runtime-present only, never target-qualified or released.

### 5.2 Expected runtime descriptors (route (b), custodied variable cut)

Computed with the projection tool's `describe_face` on the custodied bytes:

```json
[
  {"faceID": "ibm-plex-sans/regular", "path": "IBMPlexSans/IBMPlexSans[wdth,wght].ttf",
   "sha256": "3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3", "faceIndex": 0,
   "postScriptName": "IBMPlexSans-Regular", "weight": 400, "style": "upright", "unitsPerEm": 1000,
   "glyphCount": 1025,
   "variationAxes": [{"tag": "wght", "minimum": 100.0, "default": 400.0, "maximum": 700.0},
                     {"tag": "wdth", "minimum": 75.0, "default": 100.0, "maximum": 100.0}]},
  {"faceID": "ibm-plex-sans/italic", "path": "IBMPlexSans/IBMPlexSans-Italic[wdth,wght].ttf",
   "sha256": "0b94c5e981993764db32bf9c610ecc60cbd34ad77ec2f10ba03c64ab75124d8e", "faceIndex": 0,
   "postScriptName": "IBMPlexSans-Italic", "weight": 400, "style": "italic", "unitsPerEm": 1000,
   "glyphCount": 1017,
   "variationAxes": [{"tag": "wght", "minimum": 100.0, "default": 400.0, "maximum": 700.0},
                     {"tag": "wdth", "minimum": 75.0, "default": 100.0, "maximum": 100.0}]}
]
```

Schema 1 has one descriptor per file, so named instances are not separate faces. For
route (b) the proposal keeps schema 1 unchanged: the engine derives each instance from
the face's own `fvar` (coordinates and instance PostScript name) and reports the
effective axis values with the resolved face, so `faceID` + coordinates is the instance
identity and the cache key.

### 5.3 What Swift-Typography must test before the state flips

1. **`CatalogAvailabilityTests`**: add the new projection digest to
   `QualifiedProjection.known` with its Fonts commit, catalogue commit and counts; an
   unlisted digest keeps failing, so the pin move is deliberate.
2. **Exact face**: `sans.plex` and `familyID("ibm-plex-sans")` resolve to the expected
   `faceID`, SHA-256, `faceIndex` 0 and PS name for regular/italic and for the T1 roles
   600/700 (upright and italic); any other weight, `oblique`, `wdth ≠ 100` or an
   unrequested axis is a typed failure. `PublicFaceResolutionTests`,
   `StaticFaceSelectionTests` and `PublicGlyphGeometryTests.exactIdentity…` gain Plex
   cases.
3. **Shaping parity cases** (HarfBuzz on Linux, CoreText on Apple): the §2.4 table
   (`fi` with and without `liga`, Greek with tonos, ẞ, `e`+U+0301, Romanian `locl`,
   `zero`), weight instances for route (b), and clusters in UTF-8 offsets.
4. **Missing glyph**: Arabic, CJK and the two PUA code points produce a typed failure;
   no second face is consulted.
5. **No default change**: `sans.source` remains the sans default; DesignTokens role
   mappings and existing runtime rows (`source-sans-3`, `cascadia-mono`, ornaments) are
   unchanged and still pass their current digest tests.

No global installation, no system-font fallback, no blanket pin update; consumers verify
the actually loaded face identity in their own later tasks.

## Appendix A: identity of the static alternative cut (Fira Sans, T1 roles only)

Recorded so that a selection decision can be made on evidence; not a recommendation.
Custody `Vendor/Fonts/sans/firasans/`, OFL-1.1 (© 2012-2015 Mozilla Foundation and
Telefonica S.A., no RFN line in `OFL.txt`), Version 4.203, UPM 1000, `fsType` 0,
TrueType, `faceIndex` 0, scripts `DFLT cyrl grek latn`.

| File | Bytes | SHA-256 | PS name | Weight | Style | Glyphs |
| --- | --- | --- | --- | --- | --- | --- |
| FiraSans-Regular.ttf | 456,996 | `c29556a2719bf613ef3d5e070e40d903a8965d9c081beca1375dc1e6e0f93c23` | FiraSans-Regular | 400 | upright | 2708 |
| FiraSans-Italic.ttf | 472,396 | `a4204f9a8029c1c55daa5385ac95936f74abea3e232770f1fb2862a19d1dfa13` | FiraSans-Italic | 400 | italic | 2707 |
| FiraSans-SemiBold.ttf | 489,028 | `db0321f83eb3e9f527b8af384a1b3fefdc1039cf2b06fd39b3f61492bda9561c` | FiraSans-SemiBold | 600 | upright | 2708 |
| FiraSans-SemiBoldItalic.ttf | 506,544 | `97dc5696fe0aabcabf7e041527e0ca39215661cb8174cd1a92c01d9fe224c73d` | FiraSans-SemiBoldItalic | 600 | italic | 2707 |
| FiraSans-Bold.ttf | 489,720 | `a4d8e149ecdd4874a0726eb0af894488b3b31c423d6b0017c8f415ed1b795b45` | FiraSans-Bold | 700 | upright | 2708 |
| FiraSans-BoldItalic.ttf | 506,864 | `1b96c16db9819bcaa9d588068bb397bb6e977c4874965d3d50d789a1943757eb` | FiraSans-BoldItalic | 700 | italic | 2707 |

Six faces = 2,921,548 bytes. Other variable alternatives, for reference:
Inter `29160a80…9031` / `acd98e64…6ce6` (876,576 / 906,596 bytes, `opsz` 14–32,
`wght` 100–900, UPM 2048); Roboto `d7598e12…a134` / `9725a847…7182` (488,584 /
530,944 bytes, `wght` 100–900, `wdth` 75–100, UPM 2048).
