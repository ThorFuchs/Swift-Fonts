// SPDX-License-Identifier: Apache-2.0
// CT-F01 provider API, schema 1: deterministic lookup over the runtime catalog
// projection (`Fonts/catalog-projection.json`). Swift-Fonts owns selectors,
// aliases, family IDs, admission state and face descriptors. It does not pick a
// face for a request, shape text or import Swift-Typography.
import Foundation

/// Stable family asset ID, for example `source-sans-3` or `ornaments.classic`.
public struct FontFamilyID: RawRepresentable, Hashable, Comparable, Codable, Sendable,
    ExpressibleByStringLiteral, CustomStringConvertible {
    public let rawValue: String
    public init(rawValue: String) { self.rawValue = rawValue }
    public init(_ rawValue: String) { self.rawValue = rawValue }
    public init(stringLiteral value: String) { rawValue = value }
    public init(from decoder: any Decoder) throws { rawValue = try decoder.singleValueContainer().decode(String.self) }
    public func encode(to encoder: any Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue)
    }
    public var description: String { rawValue }
    public static func < (a: Self, b: Self) -> Bool { a.rawValue < b.rawValue }
}

/// Semantic catalog selector, for example `sans.source` or `mono.default`.
public struct FontSelector: RawRepresentable, Hashable, Comparable, Codable, Sendable,
    ExpressibleByStringLiteral, CustomStringConvertible {
    public let rawValue: String
    public init(rawValue: String) { self.rawValue = rawValue }
    public init(_ rawValue: String) { self.rawValue = rawValue }
    public init(stringLiteral value: String) { rawValue = value }
    public init(from decoder: any Decoder) throws { rawValue = try decoder.singleValueContainer().decode(String.self) }
    public func encode(to encoder: any Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue)
    }
    public var description: String { rawValue }
    public static func < (a: Self, b: Self) -> Bool { a.rawValue < b.rawValue }
}

/// Stable face ID scoped to its family, for example `source-sans-3/semibold-italic`.
public struct FontFaceID: RawRepresentable, Hashable, Comparable, Codable, Sendable,
    ExpressibleByStringLiteral, CustomStringConvertible {
    public let rawValue: String
    public init(rawValue: String) { self.rawValue = rawValue }
    public init(_ rawValue: String) { self.rawValue = rawValue }
    public init(stringLiteral value: String) { rawValue = value }
    public init(from decoder: any Decoder) throws { rawValue = try decoder.singleValueContainer().decode(String.self) }
    public func encode(to encoder: any Encoder) throws {
        var container = encoder.singleValueContainer()
        try container.encode(rawValue)
    }
    public var description: String { rawValue }
    public static func < (a: Self, b: Self) -> Bool { a.rawValue < b.rawValue }
}

/// An explicitly tagged lookup key. Strings are never classified by punctuation,
/// display name or file name: `.familyID("ornaments.classic")` stays a family ID.
public enum FontCatalogQuery: Hashable, Sendable {
    case selector(FontSelector)
    case familyID(FontFamilyID)
}

/// What a family is for. A text request must never resolve to another kind.
public enum FontResourceKind: String, Hashable, Codable, Sendable, CaseIterable {
    case text, math, emoji, unicodeOrnament, puaOrnament
}

public enum FontFaceStyle: String, Hashable, Codable, Sendable, CaseIterable {
    case upright, italic, oblique
}

/// One registered variation axis of a variable face (four-byte OpenType tag).
public struct FontVariationAxis: Hashable, Codable, Sendable {
    public let tag: String
    public let minimum: Double
    public let `default`: Double
    public let maximum: Double
}

/// One immutable, byte-derived face of a runtime family. The path/SHA-256/face
/// index tuple is the identity within a provider revision; the PostScript name
/// alone is not.
public struct FontFaceDescriptor: Hashable, Codable, Sendable {
    public let faceID: FontFaceID
    /// Relative to `FontLibrary.directory`. Never absolute, never `..`.
    public let path: String
    /// Lowercase hex SHA-256 of the whole file.
    public let sha256: String
    /// Zero-based; 0 for a single-face OTF/TTF.
    public let faceIndex: UInt32
    public let postScriptName: String
    /// `OS/2.usWeightClass`.
    public let weight: Int
    public let style: FontFaceStyle
    public let unitsPerEm: Int
    public let glyphCount: Int
    /// Empty for a static face.
    public let variationAxes: [FontVariationAxis]

    public var isVariable: Bool { !variationAxes.isEmpty }
}

/// Runtime presence is not release qualification.
public enum FontRuntimeAdmission: String, Hashable, Codable, Sendable {
    /// Files ship in this package and may be used to qualify; no release claim.
    case candidate
    /// Qualified for release. No family holds this state yet.
    case qualified
}

/// The compact identity every catalog row has, admitted or not. Holds no paths.
public struct FontCatalogEntry: Hashable, Sendable {
    public let familyID: FontFamilyID
    public let selector: FontSelector
    public let displayName: String
    public let category: String
    public let resourceKind: FontResourceKind
    /// Design review status from the source catalog, verbatim.
    public let designStatus: String
}

/// A runtime-present family with its exact face descriptors.
public struct FontRuntimeFamily: Hashable, Sendable {
    public let entry: FontCatalogEntry
    public let admission: FontRuntimeAdmission
    /// Upstream cut, for example `3.052R`.
    public let version: String
    /// SPDX identifier.
    public let license: String
    /// Supported scope from the catalog qualification, when stated.
    public let scope: String?
    /// The opt-in runtime pack that ships the files (its catalogue category, for
    /// example `serif`), or `nil` when the files are in the core `Fonts` bundle.
    public let pack: String?
    public let faces: [FontFaceDescriptor]

    public func face(_ id: FontFaceID) -> FontFaceDescriptor? { faces.first { $0.faceID == id } }
}

/// How a query matched.
public enum FontCatalogMatch: Hashable, Sendable {
    case familyID
    case canonicalSelector
    /// Through an explicitly published alias; `alias` is what was asked for.
    case alias(FontSelector)
}

/// The deterministic answer to one query. Only `.runtime` carries paths.
public enum FontCatalogLookup: Hashable, Sendable {
    /// Neither a family ID nor a selector (or alias) of this catalog.
    case unknown(FontCatalogQuery)
    /// Known catalog identity with no verified source.
    case catalogOnly(FontCatalogEntry, match: FontCatalogMatch)
    /// Source custodied in this repository but not in the runtime projection.
    case sourceOnly(FontCatalogEntry, match: FontCatalogMatch)
    /// Files ship in this package and are linked into this process.
    case runtime(FontRuntimeFamily, match: FontCatalogMatch)
    /// Files ship in the opt-in pack `family.pack`, and this process has none for this family.
    /// Link the `FontPack…` product of that category, or install the family and add it with
    /// `adding(families:)`; nothing is substituted.
    case packNotLinked(FontRuntimeFamily, match: FontCatalogMatch)

    public var entry: FontCatalogEntry? {
        switch self {
        case .unknown: nil
        case .catalogOnly(let e, _), .sourceOnly(let e, _): e
        case .runtime(let f, _), .packNotLinked(let f, _): f.entry
        }
    }
}

public enum FontCatalogError: Error, Hashable, Sendable {
    case unsupportedSchema(Int)
    /// The projection violates the contract; the message names the row.
    case invalidProjection(String)
    case faceNotInCatalog(FontFaceID)
    case unreadableFace(FontFaceID)
    case hashMismatch(FontFaceID)
    case descriptorMismatch(FontFaceID, field: String)
    /// The face's opt-in pack is not linked into this process.
    case packNotLinked(FontFaceID, pack: String)
}

/// The validated runtime catalog projection.
public struct FontCatalog: Sendable {
    public static let schemaVersion = 1

    /// Source catalog revision the projection was built from, for example `R1-VENDOR-R0`.
    public let catalogRevision: String
    /// Commit of the source catalog the projection was built from.
    public let catalogCommit: String
    /// Every catalog identity, in catalog order.
    public let entries: [FontCatalogEntry]
    /// Explicit alias → canonical selector. No chains.
    public let aliases: [FontSelector: FontSelector]
    private let rows: [FontFamilyID: Row]
    private let bySelector: [FontSelector: FontFamilyID]
    private let root: URL
    /// `Fonts` folders of the opt-in packs linked into this process, by pack name.
    private let packRoots: [String: URL]
    /// The folder a packed family's face paths are relative to, for every packed family this
    /// process has files for: from a linked pack, or added by the host.
    private var familyRoots: [FontFamilyID: URL]

    enum Row: Hashable, Sendable {
        case catalogOnly(FontCatalogEntry), sourceOnly(FontCatalogEntry), runtime(FontRuntimeFamily)
    }

    /// The projection bundled with this package, decoded and validated once.
    public static func bundled() throws -> FontCatalog { try bundledResult.get() }
    private static let bundledResult: Result<FontCatalog, any Error> = Result {
        try FontCatalog(projection: Data(contentsOf: FontLibrary.directory.appendingPathComponent("catalog-projection.json")),
                        root: FontLibrary.directory, packRoots: FontPackDiscovery.linkedPacks())
    }

    /// The opt-in packs this catalogue can resolve, sorted.
    public var linkedPacks: [String] { packRoots.keys.sorted() }

    /// Decode and validate a projection whose core face paths are relative to `root` and
    /// whose pack face paths are relative to `packRoots[pack]`. A runtime family answers
    /// `.packNotLinked` when its pack is missing from `packRoots` or the pack folder there does
    /// not hold the family. Structural checks only; byte checks are `verify(_:)`.
    public init(projection data: Data, root: URL, packRoots: [String: URL] = [:]) throws {
        struct Version: Decodable { var schemaVersion: Int }
        guard let version = try? JSONDecoder().decode(Version.self, from: data) else {
            throw FontCatalogError.invalidProjection("no schemaVersion")
        }
        guard version.schemaVersion == Self.schemaVersion else { throw FontCatalogError.unsupportedSchema(version.schemaVersion) }
        let file: ProjectionFile
        do { file = try JSONDecoder().decode(ProjectionFile.self, from: data) } catch {
            throw FontCatalogError.invalidProjection("undecodable: \(error)")
        }
        var rows: [FontFamilyID: Row] = [:], bySelector: [FontSelector: FontFamilyID] = [:], entries: [FontCatalogEntry] = []
        for family in file.families {
            let entry = FontCatalogEntry(familyID: family.familyID, selector: family.selector, displayName: family.displayName,
                                         category: family.category, resourceKind: family.resourceKind,
                                         designStatus: family.designStatus)
            guard Self.isIdentifier(entry.familyID.rawValue), Self.isIdentifier(entry.selector.rawValue) else {
                throw FontCatalogError.invalidProjection("invalid id or selector: \(entry.familyID) / \(entry.selector)")
            }
            guard rows[entry.familyID] == nil else { throw FontCatalogError.invalidProjection("duplicate family ID \(entry.familyID)") }
            guard bySelector[entry.selector] == nil else { throw FontCatalogError.invalidProjection("duplicate selector \(entry.selector)") }
            let row: Row
            switch (family.state, family.runtime) {
            case (.catalogOnly, nil): row = .catalogOnly(entry)
            case (.sourceOnly, nil): row = .sourceOnly(entry)
            case (.runtime, let runtime?):
                try Self.validate(runtime.faces, of: entry.familyID)
                if let pack = runtime.pack, pack != entry.category {
                    throw FontCatalogError.invalidProjection("\(entry.familyID): pack \(pack) is not its category")
                }
                row = .runtime(FontRuntimeFamily(entry: entry, admission: runtime.admission, version: runtime.version,
                                                 license: runtime.license, scope: runtime.scope, pack: runtime.pack,
                                                 faces: runtime.faces))
            default:
                throw FontCatalogError.invalidProjection("\(entry.familyID): state \(family.state) does not match runtime data")
            }
            rows[entry.familyID] = row
            bySelector[entry.selector] = entry.familyID
            entries.append(entry)
        }
        var aliases: [FontSelector: FontSelector] = [:]
        for (alias, target) in file.aliases {
            let alias = FontSelector(alias)
            guard Self.isIdentifier(alias.rawValue), bySelector[alias] == nil, bySelector[target] != nil else {
                throw FontCatalogError.invalidProjection("invalid alias \(alias) -> \(target)")
            }
            aliases[alias] = target
        }
        self.catalogRevision = file.catalogRevision
        self.catalogCommit = file.catalogSource.commit
        self.entries = entries
        self.aliases = aliases
        self.rows = rows
        self.bySelector = bySelector
        self.root = root
        self.packRoots = packRoots
        self.familyRoots = [:]
        for case .runtime(let family) in rows.values {
            if let pack = family.pack, let packRoot = packRoots[pack], Self.holds(family, in: packRoot) {
                familyRoots[family.entry.familyID] = packRoot
            }
        }
    }

    /// This catalogue plus single packed families the host installed itself, for example after a
    /// download. Each URL is the folder the family's face paths are relative to, so it holds a
    /// folder named after the family.
    ///
    /// A family from a linked pack keeps its linked files. An ID that is not a packed family of
    /// this projection, or whose folder is absent, is left out: an installation may come from
    /// another catalogue version. Nothing is trusted by location; `verify(_:)` checks the bytes.
    public func adding(families: [FontFamilyID: URL]) -> FontCatalog {
        var copy = self
        for (id, folder) in families where copy.familyRoots[id] == nil {
            guard case .runtime(let family)? = rows[id], family.pack != nil, Self.holds(family, in: folder) else { continue }
            copy.familyRoots[id] = folder
        }
        return copy
    }

    /// Whether `folder` has a folder for the family. A file missing inside it is a damaged
    /// installation and is reported by `verify(_:)`, not as an absent family.
    private static func holds(_ family: FontRuntimeFamily, in folder: URL) -> Bool {
        guard let first = family.faces.first?.path.split(separator: "/").first else { return false }
        var isDirectory: ObjCBool = false
        return FileManager.default.fileExists(atPath: folder.appendingPathComponent(String(first)).path,
                                              isDirectory: &isDirectory) && isDirectory.boolValue
    }

    /// Resolve a query. Pure and deterministic: no file access, no fallback.
    public func lookup(_ query: FontCatalogQuery) -> FontCatalogLookup {
        let id: FontFamilyID, match: FontCatalogMatch
        switch query {
        case .familyID(let familyID):
            id = familyID
            match = .familyID
        case .selector(let selector):
            if let direct = bySelector[selector] {
                id = direct
                match = .canonicalSelector
            } else if let canonical = aliases[selector], let target = bySelector[canonical] {
                id = target
                match = .alias(selector)
            } else {
                return .unknown(query)
            }
        }
        switch rows[id] {
        case nil: return .unknown(query)
        case .catalogOnly(let entry): return .catalogOnly(entry, match: match)
        case .sourceOnly(let entry): return .sourceOnly(entry, match: match)
        case .runtime(let family):
            if family.pack != nil, familyRoots[id] == nil { return .packNotLinked(family, match: match) }
            return .runtime(family, match: match)
        }
    }

    /// Every runtime-present family whose files this process can read, in catalog order.
    public var runtimeFamilies: [FontRuntimeFamily] {
        allRuntimeFamilies.filter { $0.pack == nil || familyRoots[$0.entry.familyID] != nil }
    }

    /// Every runtime-present family, linked or not, in catalog order.
    public var allRuntimeFamilies: [FontRuntimeFamily] {
        entries.compactMap { if case .runtime(let f)? = rows[$0.familyID] { f } else { nil } }
    }

    /// The file URL of a runtime face, derived from the validated relative path.
    public func url(of face: FontFaceDescriptor) throws -> URL {
        guard let family = runtimeFamily(of: face) else { throw FontCatalogError.faceNotInCatalog(face.faceID) }
        guard let pack = family.pack else { return root.appendingPathComponent(face.path) }
        guard let folder = familyRoots[family.entry.familyID] else {
            throw FontCatalogError.packNotLinked(face.faceID, pack: pack)
        }
        return folder.appendingPathComponent(face.path)
    }

    /// Read the face's bytes and check SHA-256, unitsPerEm, glyph count, weight,
    /// style and PostScript name against the descriptor. Returns the verified bytes.
    @discardableResult
    public func verify(_ face: FontFaceDescriptor) throws -> Data {
        let url = try url(of: face)
        guard let data = try? Data(contentsOf: url) else { throw FontCatalogError.unreadableFace(face.faceID) }
        guard SHA256Digest.hex(of: data) == face.sha256 else { throw FontCatalogError.hashMismatch(face.faceID) }
        guard let probe = OpenTypeProbe(data: data, faceIndex: face.faceIndex) else {
            throw FontCatalogError.descriptorMismatch(face.faceID, field: "sfnt")
        }
        let checks: [(String, Bool)] = [
            ("unitsPerEm", probe.unitsPerEm == face.unitsPerEm), ("glyphCount", probe.glyphCount == face.glyphCount),
            ("weight", probe.weight == face.weight), ("style", probe.style == face.style),
            ("postScriptName", probe.postScriptName == face.postScriptName),
            ("variationAxes", probe.axisTags == face.variationAxes.map(\.tag)),
        ]
        if let failed = checks.first(where: { !$0.1 }) { throw FontCatalogError.descriptorMismatch(face.faceID, field: failed.0) }
        return data
    }

    private func runtimeFamily(of face: FontFaceDescriptor) -> FontRuntimeFamily? {
        let familyID = FontFamilyID(String(face.faceID.rawValue.prefix { $0 != "/" }))
        guard case .runtime(let family)? = rows[familyID], family.faces.contains(face) else { return nil }
        return family
    }

    private static func validate(_ faces: [FontFaceDescriptor], of familyID: FontFamilyID) throws {
        guard !faces.isEmpty else { throw FontCatalogError.invalidProjection("\(familyID): runtime family without faces") }
        var ids = Set<FontFaceID>(), tuples = Set<String>()
        for face in faces {
            let name = face.faceID.rawValue
            let components = face.path.split(separator: "/", omittingEmptySubsequences: false)
            let valid = name.hasPrefix("\(familyID.rawValue)/") && isIdentifier(String(name.dropFirst(familyID.rawValue.count + 1)))
                && !face.path.isEmpty && !face.path.hasPrefix("/") && !face.path.contains("\\")
                && components.allSatisfy { !$0.isEmpty && $0 != "." && $0 != ".." }
                && face.sha256.utf8.count == 64 && face.sha256.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
                && !face.postScriptName.isEmpty && (16...16384).contains(face.unitsPerEm)
                && (1...65535).contains(face.glyphCount) && (1...1000).contains(face.weight)
                && face.variationAxes.allSatisfy { $0.tag.utf8.count == 4 && $0.minimum.isFinite && $0.maximum.isFinite
                    && $0.minimum <= $0.default && $0.default <= $0.maximum }
            guard valid else { throw FontCatalogError.invalidProjection("invalid face descriptor \(name)") }
            guard ids.insert(face.faceID).inserted, tuples.insert("\(face.path)#\(face.faceIndex)").inserted else {
                throw FontCatalogError.invalidProjection("duplicate face \(name)")
            }
        }
    }

    static func isIdentifier(_ s: String) -> Bool {
        let parts = s.split(separator: ".", omittingEmptySubsequences: false)
            .flatMap { $0.split(separator: "-", omittingEmptySubsequences: false) }
        return !s.isEmpty && parts.allSatisfy { !$0.isEmpty && $0.utf8.allSatisfy { (48...57).contains($0) || (97...122).contains($0) } }
    }
}

// MARK: - Projection file (schema 1)

struct ProjectionFile: Decodable {
    struct Source: Decodable { var path: String; var commit: String }
    enum State: String, Decodable { case catalogOnly, sourceOnly, runtime }
    struct Runtime: Decodable {
        var admission: FontRuntimeAdmission
        var version: String
        var license: String
        var scope: String?
        var pack: String?
        var faces: [FontFaceDescriptor]
    }
    struct Family: Decodable {
        var familyID: FontFamilyID
        var selector: FontSelector
        var displayName: String
        var category: String
        var resourceKind: FontResourceKind
        var designStatus: String
        var state: State
        var runtime: Runtime?
    }
    var schemaVersion: Int
    var catalogRevision: String
    var catalogSource: Source
    var aliases: [String: FontSelector]
    var families: [Family]
}
