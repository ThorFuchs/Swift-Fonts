// SPDX-License-Identifier: Apache-2.0
import Foundation
import Testing
@testable import Fonts

@Test func manifestDecodesAndFilesExist() throws {
    let families = try FontLibrary.families()
    #expect(Set(families.map(\.id)).count == families.count, "family ids must be unique")
    for family in families {
        for file in family.files {
            #expect(FileManager.default.fileExists(atPath: FontLibrary.url(of: file).path), "\(family.id): \(file)")
        }
    }
}

@Test func ornamentAssetsArePresentAndSeparateFromSourceInputs() throws {
    let ids = ["ornaments.classic", "ornaments.historical", "ornaments.flourish"]
    for id in ids {
        let candidate = try FontLibrary.family(id: id)
        let family = try #require(candidate)
        #expect(family.license == "OFL-1.1")
        #expect(family.files.count == 1)
        #expect(family.files.allSatisfy { $0.hasPrefix("Ornaments/fonts/") })
    }
    let root = FontLibrary.directory.appendingPathComponent("Ornaments")
    let fm = FileManager.default
    #expect(fm.fileExists(atPath: root.appendingPathComponent("ornaments.json").path))
    #expect(!fm.fileExists(atPath: root.appendingPathComponent("sources").path))
    let vectorFiles = try fm.contentsOfDirectory(atPath: root.appendingPathComponent("vectors").path)
    #expect(vectorFiles.filter { $0.hasSuffix(".svg") }.count == 103)
    for license in ["Noto-OFL.txt", "Junicode-OFL.txt", "Foglihten-OFL.txt"] {
        #expect(fm.fileExists(atPath: root.appendingPathComponent("licenses/\(license)").path))
    }
}

@Test func uiFamiliesArePresentWithLicences() throws {
    let sans = try #require(try FontLibrary.family(id: "source-sans-3"))
    #expect(sans.license == "OFL-1.1")
    #expect(sans.files.count == 7)
    let mono = try #require(try FontLibrary.family(id: "cascadia-mono"))
    #expect(mono.license == "OFL-1.1")
    #expect(mono.files == ["CascadiaMono/CascadiaMono-Regular.otf"])
    let fm = FileManager.default
    #expect(fm.fileExists(atPath: FontLibrary.url(of: "SourceSans3/LICENSE.md").path))
    #expect(fm.fileExists(atPath: FontLibrary.url(of: "CascadiaMono/LICENSE").path))
}
