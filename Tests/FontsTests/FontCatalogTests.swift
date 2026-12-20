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
    let faces = catalog.runtimeFamilies.flatMap(\.faces)
    #expect(faces.count == 13)
    for face in faces {
        let data = try catalog.verify(face)
        #expect(try catalog.url(of: face).path.hasPrefix(FontLibrary.directory.path))
        #expect(!data.isEmpty)
    }
}

@Test func runtimeProjectionMatchesTheManifestExactly() throws {
    let manifest = try FontLibrary.families()
    let runtime = try catalog().runtimeFamilies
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
    guard case .sourceOnly(let entry, .canonicalSelector) = try catalog().lookup(.selector("sans.geometric")) else {
        Issue.record("sans.geometric must be source-only")
        return
    }
    #expect(entry.familyID == "montserrat" && entry.resourceKind == .text)
}

/// Candidate route (b): IBM Plex Sans ships its custodied variable cut unchanged, one
/// descriptor per file; named instances are the engine's concern, not extra faces.
@Test func plexIsRuntimePresentAsTwoVariableFaces() throws {
    let (plex, match) = try runtime(.selector("sans.plex"))
    #expect(match == .canonicalSelector && plex.entry.familyID == "ibm-plex-sans" && plex.version == "3.201")
    #expect(plex.faces.map(\.faceID.rawValue) == ["ibm-plex-sans/regular", "ibm-plex-sans/italic"])
    for face in plex.faces {
        let axes = face.variationAxes.map { "\($0.tag) \($0.minimum) \($0.default) \($0.maximum)" }
        #expect(face.isVariable && axes == ["wght 100.0 400.0 700.0", "wdth 75.0 100.0 100.0"])
        #expect(face.weight == 400 && face.unitsPerEm == 1000)
    }
    #expect(plex.faces[0].sha256 == "3b031aa4216174205bd8471f88a49b91f093169e9e87bd5262242bc5967fe2e3")
    #expect(plex.faces[1].sha256 == "0b94c5e981993764db32bf9c610ecc60cbd34ad77ec2f10ba03c64ab75124d8e")
    #expect(plex.faces[1].style == .italic && plex.faces[1].postScriptName == "IBMPlexSans-Italic")
}

@Test func knownW08AndW09SourcesHaveNoRuntimeFaces() throws {
    let c = try catalog()
    for (id, selector): (FontFamilyID, FontSelector) in [
        ("comic-neue", "comic.default"), ("sedgwick-ave", "graffiti.default"),
        ("bubblez-graffiti", "graffiti.bubble"), ("graffiti-treat", "graffiti.angular"),
        ("rubik-spray-paint", "graffiti.spray")
    ] {
        guard case .sourceOnly(let entry, .familyID) = c.lookup(.familyID(id)) else {
            Issue.record("expected source-only for \(id)")
            continue
        }
        #expect(entry.selector == selector)
        #expect(c.lookup(.selector(selector)) == .sourceOnly(entry, match: .canonicalSelector))
    }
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
