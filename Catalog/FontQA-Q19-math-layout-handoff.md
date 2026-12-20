# Q19 — Swift Math Engine / Swift Typography handoff

The four Regular exact CFF OTFs and limited Lete Bold companion are source-custody candidates, not a new runtime or default selection. Inspect the [Q19 structural evidence](FontQA-Q19-math-intake.json), [source lock](FontVendor-W19-math.lock.json), [independent LuaTeX witness](FontQA-Q19-luatex-reference.json), and [visual specimen](Specimens/Q19-math-formulae.png).

## Exact identity and roles

- STIX Two Math 2.13 b171: existing engine resource Git blob `29aa3b941578bd5afe71682724370e62f5879e55` matches pinned author OTF; design default unchanged.
- IBM Plex Math 1.000: existing engine resource Git blob `2eb97841ce355f924d03f313b096dd577d1c63ee` matches author OTF; coherent Plex typography.
- Libertinus Math 7.051 RELEASE: exact MacTeX 2025 / TeX Live package revision 72484, verified MacTeX installer BOM size + POSIX cksum and measured SHA-256; original five documentation/notice files also match the author tag Git IDs. OTF contains both MATH and GSUB; no TTF/WOFF2 qualification or publisher archive equivalence claimed.
- Lete Sans Math 0.63: Regular is the proposed sans math candidate, user design decision still pending; Bold is an original limited companion with no vertical variant constructions, not a complete full-formula face. No implicit substitution for missing slots.

## Structural witnesses (source, not layout correctness)

| Regular exact OTF | Math Operators | Supplemental Operators | Math alphanumeric slots | Variant bases V/H | Assembly-bearing V/H | MathKern glyphs |
|---|---:|---:|---:|---:|---:|---:|
| STIX | 256 | 256 | 996 | 118/47 | 32/37 | 233 |
| IBM Plex | 256 | 256 | 996 | 125/51 | 49/43 | 392 |
| Libertinus 7.051 | 220 | 23 | 984 | 59/27 | 15/22 | 0 |
| Lete Regular | 256 | 245 | 953 | 89/44 | 32/38 | 859 |
| Lete Bold (limited companion) | 94 | 7 | 855 | 0/25 | 0/18 | 517 |

Counts are raw mapped slots, not assigned-symbol completeness or a quality ranking. All five have 56 MATH constants and valid enumerated glyph references. No automatic fallback across styles.

## Targeted layout verification backlog

1. **Connector/advance robustness:** STIX U+0305 horizontal assembly includes two `overlinecomb.s1` parts where Start/EndConnectorLength=1000 and FullAdvance=451; one extender, one non-extender. Three STIX horizontal arrow base constructions (U+2192/U+2194/U+21A6) have adjacent records whose available connector length is below MinConnectorOverlap. Libertinus has five analogous sampled structural diagnostics: radical and U+21A9/U+21AA/U+23DC/U+23DD. These are as-authored table values, not automatically a font defect or proof of rendering failure. Test requested 1.5/2.5/4 em and longer assemblies, bounded/nonnegative progress, correct connector geometry and clear diagnostics if a join cannot satisfy constraints. Test that there is no non-progress loop or unbounded extender growth; do not silently rewrite font bytes.
2. **Discrete variants and actual assembly:** compare selected base, target, variant/part IDs, placements, actual advance, actual size/overlap and baseline. Exercise nested delimiters, radicals with degree, tall sums/integrals, long accents, over/under brace and arrows. Keep independent reference as a useful witness rather than pixel equality rule.
3. **Math glyph info:** exercise top-accent attachment, script shifts and italic correction, four corner kern tables and height boundary selection. Libertinus has no MathKernInfo; verify the specified absence path, not synthetic kern data or font fallback. Lete Bold has 0 vertical / 25 horizontal construction bases and missing common operator/delimiter glyphs; explicit style applicability and unsupported-coverage diagnostics.
4. **Coverage and semantic mapping:** full scalar/UVS check where supported, real mathematical alphabet Unicode, Greek, operator sequences, script styles, logical text/copy/export. Libertinus lacks nominal U+2061–2064; invisible operators must preserve semantic input without rendering arbitrary visible replacements. PUA mapped counts are evidence only, not public semantic admission.
5. **Runtime/native/export parity:** rerun same four formula rows using Swift's exact font bytes, then CoreText/FreeType and our SVG/PDF/MathML targets. Compare structural invariants, bounds, baseline, rule thickness, script positions, glyph selection and diagnostic outcomes rather than assuming byte-identical raster output across engines. Reference PDF lists only each selected Regular PostScript name, no missing-character messages or overfull boxes; it is an independent LuaTeX render, not our native engine. Fine seams in wide accents/overbrace are targeted rendering checks. No change to existing registered runtime resources or default roles.
