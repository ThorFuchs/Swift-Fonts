// SPDX-License-Identifier: Apache-2.0
import Foundation

/// Finds the opt-in runtime packs (`FontPack…` products) linked into this process.
///
/// SwiftPM and Xcode place every linked target's resource bundle next to the others
/// (`.build/<config>/`, or the app's resource folder). A pack bundle is recognised by
/// its `Fonts/manifest.json`, which names the pack; the bundle's file name is not
/// interpreted. A pack that is not linked has no bundle, so its families answer
/// `.packNotLinked` instead of being substituted.
enum FontPackDiscovery {
    struct PackManifest: Decodable {
        var schemaVersion: Int
        var pack: String
    }

    static func linkedPacks() -> [String: URL] {
        var roots: [URL] = [Bundle.module.bundleURL.deletingLastPathComponent()]
        if let main = Bundle.main.resourceURL { roots.append(main) }
        roots.append(Bundle.main.bundleURL)
        var found: [String: URL] = [:]
        let files = FileManager.default
        for root in Set(roots.map(\.standardizedFileURL)) {
            guard let children = try? files.contentsOfDirectory(at: root, includingPropertiesForKeys: nil) else { continue }
            for child in children where child.pathExtension == "bundle" || child.pathExtension == "resources" {
                let base = Bundle(url: child)?.resourceURL ?? child
                for candidate in [base, child] {
                    let fonts = candidate.appendingPathComponent("Fonts", isDirectory: true)
                    guard let data = try? Data(contentsOf: fonts.appendingPathComponent("manifest.json")),
                          let manifest = try? JSONDecoder().decode(PackManifest.self, from: data),
                          manifest.schemaVersion == 1, found[manifest.pack] == nil else { continue }
                    found[manifest.pack] = fonts
                    break
                }
            }
        }
        return found
    }
}
