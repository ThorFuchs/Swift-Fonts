// SPDX-License-Identifier: Apache-2.0
import Foundation

/// One vendored font family: its files, pinned upstream version and licence.
public struct FontFamilyAsset: Hashable, Sendable, Codable, Identifiable {
    /// Stable id that design tokens refer to, for example `inter` or `source-serif-4`.
    public var id: String
    public var displayName: String
    /// The upstream release the files were taken from.
    public var version: String
    /// SPDX licence identifier, for example `OFL-1.1`.
    public var license: String
    /// File names relative to the `Fonts` resource folder.
    public var files: [String]

    public init(id: String, displayName: String, version: String, license: String, files: [String]) {
        self.id = id
        self.displayName = displayName
        self.version = version
        self.license = license
        self.files = files
    }
}

/// The vendored fonts, read from `Fonts/manifest.json` in this package's bundle.
public enum FontLibrary {
    struct Manifest: Codable {
        var schemaVersion: Int
        var families: [FontFamilyAsset]
    }

    /// The folder that holds the font files and `manifest.json`.
    public static var directory: URL {
        Bundle.module.resourceURL!.appendingPathComponent("Fonts", isDirectory: true)
    }

    /// The index of the packed families a host can fetch one at a time: each family's files with
    /// path, size and SHA-256 (format `resource-index/1`). It names no server.
    /// See `Docs/Delivery.md`.
    public static var deliveryIndex: URL { directory.appendingPathComponent("delivery-index.json") }

    /// Every vendored family, in manifest order.
    public static func families() throws -> [FontFamilyAsset] {
        let data = try Data(contentsOf: directory.appendingPathComponent("manifest.json"))
        return try JSONDecoder().decode(Manifest.self, from: data).families
    }

    /// The family with this id, or `nil`.
    public static func family(id: String) throws -> FontFamilyAsset? {
        try families().first { $0.id == id }
    }

    /// The URL of one file of a family.
    public static func url(of file: String) -> URL {
        directory.appendingPathComponent(file)
    }
}
