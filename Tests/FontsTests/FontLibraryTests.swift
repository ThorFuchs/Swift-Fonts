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
