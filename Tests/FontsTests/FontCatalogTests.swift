// SPDX-License-Identifier: Apache-2.0
import Foundation
import Testing
@testable import Fonts

private func catalog() throws -> FontCatalog { try FontCatalog.bundled() }

private func runtime(_ query: FontCatalogQuery) throws -> (FontRuntimeFamily, FontCatalogMatch) {
    guard case .runtime(let family, let match) = try catalog().lookup(query) else {
        Issue.record("expected runtime for \(query)")
        throw CancellationError()
    }
    return (family, match)
}

// MARK: Positive: the two existing text families

@Test func sourceSansSelectorAndFamilyIDResolveToTheSameStaticCut() throws {
    let (bySelector, m1) = try runtime(.selector("sans.source"))
    let (byID, m2) = try runtime(.familyID("source-sans-3"))
    #expect(bySelector == byID)
    #expect(m1 == .canonicalSelector && m2 == .familyID)
    #expect(byID.version == "3.052R" && byID.admission == .candidate && byID.entry.resourceKind == .text)
    #expect(byID.faces.map(\.faceID.rawValue).sorted() == [
        "source-sans-3/bold", "source-sans-3/bold-italic", "source-sans-3/italic", "source-sans-3/medium",
        "source-sans-3/regular", "source-sans-3/semibold", "source-sans-3/semibold-italic",
    ])
    #expect(byID.faces.allSatisfy { !$0.isVariable && $0.faceIndex == 0 && $0.unitsPerEm == 1000 })
    // No 500 italic exists; the provider does not invent one.
    #expect(!byID.faces.contains { $0.weight == 500 && $0.style == .italic })
}

@Test func exactDescriptorsMatchTheIndependentFixture() throws {
    let (sans, _) = try runtime(.familyID("source-sans-3"))
    let regular = try #require(sans.face("source-sans-3/regular"))
    #expect(regular.path == "SourceSans3/SourceSans3-Regular.otf")
    #expect(regular.sha256 == "08df266400933d3178d081a45f94a08814c3e55b4b7dd2e0ff69cb1329f13ab6")
    #expect(regular.postScriptName == "SourceSans3-Regular" && regular.glyphCount == 2478 && regular.weight == 400)
    let italic = try #require(sans.face("source-sans-3/italic"))
    #expect(italic.sha256 == "430b9f0eb1170be0981706d14b6cf87122efba9d86c373bbdf69daf276421462")
    #expect(italic.postScriptName == "SourceSans3-It" && italic.glyphCount == 1998 && italic.style == .italic)

    let (mono, match) = try runtime(.selector("mono.default"))
    #expect(match == .canonicalSelector && mono.entry.familyID == "cascadia-mono" && mono.version == "2407.24")
    let only = try #require(mono.faces.first)
    #expect(mono.faces.count == 1 && only.faceID == "cascadia-mono/regular")
    #expect(only.sha256 == "7498d9174e5d41203ed3025415ee5a19069f4bb87b06828596991e4c8ced67d1")
    #expect(only.postScriptName == "CascadiaMono-Regular" && only.unitsPerEm == 2048 && only.glyphCount == 4319)
}

@Test func everyRuntimeFaceVerifiesAgainstItsBytes() throws {
    let catalog = try catalog()
    let families = catalog.runtimeFamilies
    // 11 core faces plus every face of the 141 packed families; the tests link all packs.
    #expect(families.count == 146 && families.flatMap(\.faces).count == 378)
    for family in families {
        for face in family.faces {
            let data = try catalog.verify(face)
            let url = try catalog.url(of: face)
            if family.pack == nil { #expect(url.path.hasPrefix(FontLibrary.directory.path)) }
            else { #expect(url.path.contains("FontPack") && url.deletingLastPathComponent().lastPathComponent != "Fonts") }
            #expect(!data.isEmpty)
        }
    }
}

@Test func runtimeProjectionMatchesTheManifestExactly() throws {
    let manifest = try FontLibrary.families()
    let runtime = try catalog().runtimeFamilies.filter { $0.pack == nil }
    #expect(Set(runtime.map(\.entry.familyID.rawValue)) == Set(manifest.map(\.id)))
    for family in manifest {
        let projected = try #require(runtime.first { $0.entry.familyID.rawValue == family.id })
        #expect(projected.version == family.version && projected.license == family.license)
        #expect(Set(projected.faces.map(\.path)) == Set(family.files))
    }
}

@Test func dottedLegacyFamilyIDStaysAFamilyIDAndKeepsItsKind() throws {
    let catalog = try catalog()
    let (classic, match) = try runtime(.familyID("ornaments.classic"))
    #expect(match == .familyID && classic.entry.resourceKind == .unicodeOrnament)
    #expect(try runtime(.familyID("ornaments.historical")).0.entry.resourceKind == .puaOrnament)
    // The same string as a selector is the ornament's canonical selector, not a guess.
    #expect(catalog.lookup(.selector("ornaments.classic")).entry?.familyID == "ornaments.classic")
}

// MARK: Negative: distinct outcomes, no paths

@Test func knownSourceOnlyFamilyHasNoFaces() throws {
    // A pending design proposal is never packed, so it stays source-only.
    guard case .sourceOnly(let entry, .canonicalSelector) = try catalog().lookup(.selector("effects.highlight")) else {
        Issue.record("effects.highlight must be source-only")
        return
    }
    #expect(entry.familyID == "zilla-slab-highlight" && entry.resourceKind == .text)
}

@Test func w08AndW09SourcesArePackedExceptTheFaceCollision() throws {
    let c = try catalog()
    for (id, pack): (FontFamilyID, String) in [
        ("comic-neue", "comic"), ("sedgwick-ave", "graffiti"), ("bubblez-graffiti", "graffiti"),
        ("rubik-spray-paint", "graffiti")
    ] {
        guard case .runtime(let family, .familyID) = c.lookup(.familyID(id)) else {
            Issue.record("expected packed runtime for \(id)")
            continue
        }
        #expect(family.pack == pack && family.admission == .candidate)
        // A WOFF/WOFF2 duplicate of an sfnt stem is never shipped.
        #expect(family.faces.allSatisfy { !$0.path.hasSuffix(".woff") && !$0.path.hasSuffix(".woff2") })
    }
    // Front/Back layers share weight and style, so every face is named by its PostScript name.
    guard case .runtime(let treat, .familyID) = c.lookup(.familyID("graffiti-treat")) else {
        Issue.record("graffiti-treat must be packed with named faces")
        return
    }
    #expect(treat.faces.map(\.faceID.rawValue) ==
            ["graffiti-treat/graffititreat-regular", "graffiti-treat/graffititreatback-regular",
             "graffiti-treat/graffititreatfront-regular"])
    #expect(Set(treat.faces.map(\.weight)) == [400] && Set(treat.faces.map(\.style)) == [.upright])
    // A collection contributes every face; the regional cuts are named.
    guard case .runtime(let han, _) = c.lookup(.familyID("adobe-source-han-sans")) else {
        Issue.record("Source Han Sans must be packed"); return
    }
    #expect(han.faces.count == 20 && Set(han.faces.map(\.faceIndex)) == Set(0...9))
    #expect(han.face("adobe-source-han-sans/sourcehansanssc-bold")?.faceIndex == 2)
}

@Test func anUnlinkedPackAnswersPackNotLinkedAndNeverAURL() throws {
    let data = try Data(contentsOf: FontLibrary.directory.appendingPathComponent("catalog-projection.json"))
    let coreOnly = try FontCatalog(projection: data, root: FontLibrary.directory)
    #expect(coreOnly.linkedPacks.isEmpty && coreOnly.runtimeFamilies.count == 5 && coreOnly.allRuntimeFamilies.count == 146)
    guard case .packNotLinked(let plex, .canonicalSelector) = coreOnly.lookup(.selector("sans.plex")) else {
        Issue.record("sans.plex must report its unlinked pack")
        return
    }
    #expect(plex.pack == "sans" && plex.faces.count == 2)
    #expect(throws: FontCatalogError.packNotLinked(plex.faces[0].faceID, pack: "sans")) { try coreOnly.url(of: plex.faces[0]) }
    // Core families are unaffected.
    guard case .runtime(let source, _) = coreOnly.lookup(.selector("sans.source")) else {
        Issue.record("core family must stay runtime")
        return
    }
    #expect(source.pack == nil)
}

@Test func everyPackIsDiscoveredAndMatchesItsCategory() throws {
    let c = try catalog()
    #expect(c.linkedPacks.count == 21)
    for family in c.allRuntimeFamilies { #expect(family.pack == nil || family.pack == family.entry.category) }
    #expect(Set(c.allRuntimeFamilies.compactMap(\.pack)) == Set(c.linkedPacks))
}

@Test func knownCatalogOnlyFamilyIsDistinctFromSourceOnly() throws {
    // Use a controlled fixture rather than permanently labeling an unvendored
    // real family catalogOnly; future source waves legitimately change its state.
    let c = try FontCatalog(projection: projection(
        families: row("pending", "sans.pending", state: "catalogOnly") + "," +
                  row("custodied", "sans.custodied")), root: root)
    #expect(c.lookup(.familyID("pending")) == .catalogOnly(c.entries[0], match: .familyID))
    #expect(c.lookup(.familyID("custodied")) == .sourceOnly(c.entries[1], match: .familyID))
}

@Test func unknownAndWrongNamespaceQueriesAreUnknown() throws {
    let catalog = try catalog()
    for query: FontCatalogQuery in [
        .selector("sans.nonexistent"), .familyID("nonexistent"),
        .selector("Source Sans 3"), .familyID("Source Sans 3"),   // display name
        .selector("source-sans-3"), .familyID("sans.source"),     // wrong tag
        .familyID("SourceSans3-Regular"),                         // PostScript name
    ] {
        #expect(catalog.lookup(query) == .unknown(query), "\(query)")
    }
}

@Test func selectorsAndIDsAreUniqueAndKindsAreTyped() throws {
    let entries = try catalog().entries
    #expect(entries.count == 149)
    #expect(Set(entries.map(\.familyID)).count == entries.count)
    #expect(Set(entries.map(\.selector)).count == entries.count)
    #expect(entries.filter { $0.resourceKind == .math }.count == 4)
    #expect(entries.filter { $0.resourceKind == .emoji }.count == 5)
}

// MARK: Projection validation

private let root = FontLibrary.directory

private func projection(families: String, aliases: String = "{}", schema: Int = 1) -> Data {
    Data("""
    {"schemaVersion": \(schema), "catalogRevision": "T", "catalogSource": {"path": "x", "commit": "0"},
     "aliases": \(aliases), "families": [\(families)]}
    """.utf8)
}

private func row(_ id: String, _ selector: String, state: String = "sourceOnly", runtime: String? = nil) -> String {
    """
    {"familyID": "\(id)", "selector": "\(selector)", "displayName": "X", "category": "sans",
     "resourceKind": "text", "designStatus": "ACCEPTED_DESIGN", "state": "\(state)"\(runtime.map { ", \"runtime\": \($0)" } ?? "")}
    """
}

private func runtimeJSON(path: String = "SourceSans3/SourceSans3-Regular.otf", faceID: String = "a/regular",
                         sha: String = "08df266400933d3178d081a45f94a08814c3e55b4b7dd2e0ff69cb1329f13ab6",
                         glyphs: Int = 2478) -> String {
    """
    {"admission": "candidate", "version": "1", "license": "OFL-1.1", "faces": [
      {"faceID": "\(faceID)", "path": "\(path)", "sha256": "\(sha)", "faceIndex": 0,
       "postScriptName": "SourceSans3-Regular", "weight": 400, "style": "upright", "unitsPerEm": 1000,
       "glyphCount": \(glyphs), "variationAxes": []}]}
    """
}

@Test func explicitAliasResolvesToCanonicalAndChainsAreRejected() throws {
    let c = try FontCatalog(projection: projection(families: row("a", "sans.a"), aliases: #"{"sans.legacy": "sans.a"}"#), root: root)
    #expect(c.lookup(.selector("sans.legacy")) == .sourceOnly(c.entries[0], match: .alias("sans.legacy")))
    #expect(throws: FontCatalogError.self) {
        try FontCatalog(projection: projection(families: row("a", "sans.a"),
                                               aliases: #"{"sans.x": "sans.legacy", "sans.legacy": "sans.a"}"#), root: root)
    }
    #expect(throws: FontCatalogError.self) {   // alias shadowing a canonical selector
        try FontCatalog(projection: projection(families: row("a", "sans.a"), aliases: #"{"sans.a": "sans.a"}"#), root: root)
    }
}

@Test func invalidProjectionsAreRejected() throws {
    let cases: [(String, Data)] = [
        ("duplicate id", projection(families: row("a", "sans.a") + "," + row("a", "sans.b"))),
        ("duplicate selector", projection(families: row("a", "sans.a") + "," + row("b", "sans.a"))),
        ("runtime without faces data", projection(families: row("a", "sans.a", state: "runtime"))),
        ("source-only with runtime data", projection(families: row("a", "sans.a", runtime: runtimeJSON()))),
        ("escaping path", projection(families: row("a", "sans.a", state: "runtime", runtime: runtimeJSON(path: "../x.otf")))),
        ("absolute path", projection(families: row("a", "sans.a", state: "runtime", runtime: runtimeJSON(path: "/etc/x.otf")))),
        ("foreign face ID", projection(families: row("a", "sans.a", state: "runtime", runtime: runtimeJSON(faceID: "b/regular")))),
        ("bad hash", projection(families: row("a", "sans.a", state: "runtime", runtime: runtimeJSON(sha: "XYZ")))),
        ("display-name id", projection(families: row("Source Sans", "sans.a"))),
    ]
    for (name, data) in cases {
        #expect(throws: FontCatalogError.self, "\(name)") { try FontCatalog(projection: data, root: root) }
    }
    #expect(throws: FontCatalogError.unsupportedSchema(2)) {
        try FontCatalog(projection: projection(families: row("a", "sans.a"), schema: 2), root: root)
    }
}

@Test func byteVerificationRejectsHashAndDescriptorMismatch() throws {
    let wrongHash = String(repeating: "0", count: 64)
    let c1 = try FontCatalog(projection: projection(families: row("a", "sans.a", state: "runtime",
        runtime: runtimeJSON(sha: wrongHash))), root: root)
    let f1 = try #require(c1.runtimeFamilies.first?.faces.first)
    #expect(throws: FontCatalogError.hashMismatch("a/regular")) { try c1.verify(f1) }

    let c2 = try FontCatalog(projection: projection(families: row("a", "sans.a", state: "runtime",
        runtime: runtimeJSON(glyphs: 2477))), root: root)
    let f2 = try #require(c2.runtimeFamilies.first?.faces.first)
    #expect(throws: FontCatalogError.descriptorMismatch("a/regular", field: "glyphCount")) { try c2.verify(f2) }

    let c3 = try FontCatalog(projection: projection(families: row("a", "sans.a", state: "runtime",
        runtime: runtimeJSON(path: "SourceSans3/Missing.otf"))), root: root)
    let f3 = try #require(c3.runtimeFamilies.first?.faces.first)
    #expect(throws: FontCatalogError.unreadableFace("a/regular")) { try c3.verify(f3) }

    // A descriptor from another catalog is not a face of this one.
    #expect(throws: FontCatalogError.faceNotInCatalog("a/regular")) { try catalog().url(of: f1) }
}

@Test func sha256MatchesKnownVectors() {
    #expect(SHA256Digest.hex(of: Data()) == "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")
    #expect(SHA256Digest.hex(of: Data("abc".utf8)) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
    #expect(SHA256Digest.hex(of: Data(repeating: 0x61, count: 1_000)) == "41edece42d63e8d9bf515a9ba6932e1c20cbc9f5a5d134645adb5db1b9737ea3")
}

/// A folder with exactly one packed family, as a host has it after installing that family.
private func installation(of id: String, pack: FontCatalog) throws -> URL {
    guard case .runtime(let family, _) = pack.lookup(.familyID(FontFamilyID(id))) else { throw CocoaError(.fileNoSuchFile) }
    let source = try pack.url(of: family.faces[0]).deletingLastPathComponent()
    let folder = FileManager.default.temporaryDirectory.appendingPathComponent("fonts-\(UUID().uuidString)")
    try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
    try FileManager.default.copyItem(at: source, to: folder.appendingPathComponent(id))
    return folder
}

private func coreOnlyCatalog(packRoots: [String: URL] = [:]) throws -> FontCatalog {
    try FontCatalog(projection: Data(contentsOf: FontLibrary.directory.appendingPathComponent("catalog-projection.json")),
                    root: FontLibrary.directory, packRoots: packRoots)
}

@Test func anInstalledFamilyResolvesWithoutTheRestOfItsPack() throws {
    let linked = try catalog()
    let folder = try installation(of: "arvo", pack: linked)
    defer { try? FileManager.default.removeItem(at: folder) }
    let core = try coreOnlyCatalog()
    // The same folder, handed over as a single family or as an incomplete pack.
    for c in [core.adding(families: ["arvo": folder]), try coreOnlyCatalog(packRoots: ["slab": folder])] {
        guard case .runtime(let family, _) = c.lookup(.familyID("arvo")) else { Issue.record("arvo must resolve"); return }
        for face in family.faces { #expect(try c.verify(face) == linked.verify(face)) }
        #expect(c.runtimeFamilies.count == 6)
        for other in c.allRuntimeFamilies where other.pack == "slab" && other.entry.familyID != "arvo" {
            #expect(c.lookup(.familyID(other.entry.familyID)) == .packNotLinked(other, match: .familyID))
            #expect(throws: FontCatalogError.packNotLinked(other.faces[0].faceID, pack: "slab")) { try c.url(of: other.faces[0]) }
        }
    }
    // The original value is unchanged.
    #expect(core.runtimeFamilies.count == 5)
}

@Test func addedFamiliesNeverReplaceLinkedOnesAndUnknownOnesAreLeftOut() throws {
    let linked = try catalog()
    let folder = try installation(of: "arvo", pack: linked)
    defer { try? FileManager.default.removeItem(at: folder) }
    let same = linked.adding(families: ["arvo": folder])
    let face = try #require(linked.allRuntimeFamilies.first { $0.entry.familyID == "arvo" }?.faces.first)
    #expect(try same.url(of: face) == linked.url(of: face))
    let core = try coreOnlyCatalog()
    let odd = core.adding(families: ["not-a-family": folder, "source-sans-3": folder, "inter": folder])
    #expect(odd.runtimeFamilies.map(\.entry.familyID) == core.runtimeFamilies.map(\.entry.familyID))
    // Damage inside an installed family is an error about that file, not an absent family.
    let added = core.adding(families: ["arvo": folder])
    try Data("other".utf8).write(to: added.url(of: face))
    #expect(throws: FontCatalogError.hashMismatch(face.faceID)) { try added.verify(face) }
    try FileManager.default.removeItem(at: added.url(of: face))
    #expect(throws: FontCatalogError.unreadableFace(face.faceID)) { try added.verify(face) }
}

@Test func theDeliveryIndexCoversEveryPackedFace() throws {
    struct Index: Decodable {
        struct File: Decodable { var path: String; var sha256: String; var bytes: Int; var role: String }
        struct Pack: Decodable { var id: String; var group: String; var license: String; var files: [File] }
        var format: String; var provider: String; var catalogRevision: String; var packs: [Pack]
    }
    let c = try catalog()
    let index = try JSONDecoder().decode(Index.self, from: Data(contentsOf: FontLibrary.deliveryIndex))
    #expect(index.format == "resource-index/1" && index.provider == "swift-fonts" && index.catalogRevision == c.catalogRevision)
    let packed = c.allRuntimeFamilies.filter { $0.pack != nil }
    #expect(index.packs.map(\.id) == packed.map(\.entry.familyID.rawValue).sorted())
    let byID = Dictionary(uniqueKeysWithValues: index.packs.map { ($0.id, $0) })
    for family in packed {
        let pack = try #require(byID[family.entry.familyID.rawValue])
        let fonts = Dictionary(uniqueKeysWithValues: pack.files.filter { $0.role == "font" }.map { ($0.path, $0.sha256) })
        #expect(pack.group == family.pack && pack.license == family.license)
        #expect(fonts == Dictionary(family.faces.map { ($0.path, $0.sha256) }) { a, _ in a })
        #expect(pack.files.contains { $0.role == "notice" }, "\(pack.id) must travel with its licence")
    }
}
