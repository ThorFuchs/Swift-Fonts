# Provider API (CT-F01, schema 1)

Swift-Fonts answers one question for Swift-Typography and Swift-DesignTokens:
*what is this selector or family ID, and if its files ship here, which exact
faces are they?* It does not choose a face for a request, shape text or fall
back to another family. That stays in Swift-Typography.

## Swift surface

```swift
let catalog = try FontCatalog.bundled()

switch catalog.lookup(.selector("sans.source")) {      // or .familyID("source-sans-3")
case .runtime(let family, let match):                   // files ship in this package
    let face = family.face("source-sans-3/semibold-italic")!
    let url = try catalog.url(of: face)                 // derived from the validated relative path
    let bytes = try catalog.verify(face)                // SHA-256 + head/maxp/OS/2/name/fvar checks
case .sourceOnly(let entry, _):                         // source custodied, not admitted: no paths
case .catalogOnly(let entry, _):                        // catalog identity, no verified source: no paths
case .unknown(let query):                               // not a family ID, selector or alias
}
```

| Type | Meaning |
| --- | --- |
| `FontCatalogQuery` | `.selector(FontSelector)` or `.familyID(FontFamilyID)`. Always tagged; strings are never classified by punctuation, display name or file name. A legacy `FontReference.family` is a `.familyID`, dotted ornament IDs included. |
| `FontCatalogLookup` | `.unknown`, `.catalogOnly`, `.sourceOnly`, `.runtime`. Only `.runtime` carries faces and paths. |
| `FontCatalogMatch` | `.familyID`, `.canonicalSelector` or `.alias(asked)`. Aliases are explicit, point at a canonical selector, never chain and never shadow a selector. The R1 projection publishes none yet. |
| `FontRuntimeFamily` | Entry, `admission` (`.candidate` today; runtime presence is not release qualification), upstream `version`, SPDX `license`, optional `scope`, `faces`. |
| `FontFaceDescriptor` | `faceID` (`<familyID>/<weight name>[-italic\|-oblique]`), `path` relative to `FontLibrary.directory`, `sha256`, `faceIndex`, `postScriptName`, `weight` (`OS/2.usWeightClass`), `style` (upright/italic/oblique from `fsSelection`), `unitsPerEm`, `glyphCount`, `variationAxes` (empty = static). The path/hash/index tuple is the identity. |
| `FontResourceKind` | `text`, `math`, `emoji`, `unicodeOrnament`, `puaOrnament`, from the catalog category. |
| `FontCatalogError` | `unsupportedSchema`, `invalidProjection`, `faceNotInCatalog`, `unreadableFace`, `hashMismatch`, `descriptorMismatch(field:)`. |

`FontLibrary` and `manifest.json` are unchanged and remain valid.

## Projection file

`Sources/Fonts/Resources/Fonts/catalog-projection.json` is the only catalog
data the Swift target reads: one compact row per catalog identity, plus
byte-derived face descriptors for runtime families. It does not copy the
working catalog or any source binary into the package.

`Tools/project_runtime_catalog.py` (standard library only) builds it from the
R1 catalog and the runtime files, and verifies it:

```sh
python3 Tools/project_runtime_catalog.py build --catalog Catalog/FontCatalog-R1.json --catalog-commit <sha>
python3 Tools/project_runtime_catalog.py verify [--catalog Catalog/FontCatalog-R1.json]
```

`verify` re-reads every runtime file, checks the descriptors, ID/selector
uniqueness, alias rules and that runtime families equal `manifest.json`.
With `--catalog` it also fails when the projection is stale against that
catalog. The Swift tests repeat the byte checks on Apple and Linux.

The integrated W09 projection was built from `Catalog/FontCatalog-R1.json` at
`1596d6f5b09612328fab4e9645de18bae17cd426` (revision `R1-VENDOR-R0`):
149 identities, 5 runtime families with 11 faces, 67 source-only,
77 catalog-only. Nine W08/W09 identities transition from catalog-only to
source-only; every runtime row is byte-identical to the W07 projection.
Regenerate it whenever the catalog changes a selector, state or runtime row.
CI verifies the projection against the actual working catalog and runtime bytes.
This is a provider candidate on main, not a semver release or final face-ID freeze.
