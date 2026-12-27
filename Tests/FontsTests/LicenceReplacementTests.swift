// SPDX-License-Identifier: Apache-2.0
import Foundation
import Testing
@testable import Fonts

/// The three families replaced for licence reasons on 2026-12-27 (FontQA-Q25-licence-decisions.json).
@Test func replacedFamiliesAreGoneAndTheirSuccessorsArePacked() throws {
    let c = try FontCatalog.bundled()
    for id: FontFamilyID in ["morris-jenson-initialen", "twemoji", "openmoji-color"] {
        #expect(c.lookup(.familyID(id)) == .unknown(.familyID(id)))
    }
    #expect(c.lookup(.selector("emoji.editorial")) == .unknown(.selector("emoji.editorial")))

    guard case .runtime(let emoji, _) = c.lookup(.selector("emoji.classic")),
          case .runtime(let initials, _) = c.lookup(.selector("ornamental.floral")) else {
        Issue.record("Both successors must be packed"); return
    }
    #expect(emoji.entry.familyID == "noto-color-emoji" && emoji.license == "OFL-1.1")
    #expect(emoji.faces.map(\.postScriptName) == ["NotoColorEmoji"])
    #expect(initials.entry.familyID == "goudy-initialen" && initials.license == "LPPL-1.3c")
    let face = try #require(initials.faces.first)
    #expect(face.postScriptName == "GoudyInitialenOT-Regular" && face.glyphCount == 28 && face.unitsPerEm == 1000)
    // The LPPL asks a modified version to travel with its change log and licence.
    let folder = try c.url(of: face).deletingLastPathComponent()
    for notice in ["CHANGES.txt", "LPPL-1.3c.txt", "README"] {
        #expect(FileManager.default.fileExists(atPath: folder.appendingPathComponent(notice).path), "\(notice)")
    }
}

#if canImport(CoreText) && canImport(CoreGraphics)
import CoreGraphics
import CoreText

/// Draws `text` with the exact file and returns the painted pixels and how many of them are coloured.
private func paintedPixels(_ selector: FontSelector, _ text: String) throws -> (painted: Int, coloured: Int) {
    let c = try FontCatalog.bundled()
    guard case .runtime(let family, _) = c.lookup(.selector(selector)) else {
        throw CocoaError(.fileNoSuchFile)
    }
    let provider = try #require(CGDataProvider(data: c.verify(family.faces[0]) as CFData))
    let font = CTFontCreateWithGraphicsFont(try #require(CGFont(provider)), 96, nil, nil)
    var characters = Array(text.utf16), glyphs = [CGGlyph](repeating: 0, count: characters.count)
    #expect(CTFontGetGlyphsForCharacters(font, &characters, &glyphs, characters.count))
    let side = 160
    let context = try #require(CGContext(data: nil, width: side, height: side, bitsPerComponent: 8, bytesPerRow: side * 4,
                                         space: CGColorSpaceCreateDeviceRGB(),
                                         bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue))
    CTFontDrawGlyphs(font, [glyphs[0]], [CGPoint(x: 20, y: 40)], 1, context)
    let bytes = try #require(context.data).assumingMemoryBound(to: UInt8.self)
    var painted = 0, coloured = 0
    for pixel in 0..<(side * side) {
        let r = Int(bytes[4 * pixel]), g = Int(bytes[4 * pixel + 1]), b = Int(bytes[4 * pixel + 2])
        if bytes[4 * pixel + 3] > 0 { painted += 1 }
        if max(r, g, b) - min(r, g, b) > 40 { coloured += 1 }
    }
    return (painted, coloured)
}

@Test func coreTextDrawsTheSuccessors() throws {
    let emoji = try paintedPixels("emoji.classic", "\u{1F600}")
    #expect(emoji.coloured > 1000, "Noto Color Emoji must draw in colour: \(emoji)")
    let initial = try paintedPixels("ornamental.floral", "A")
    #expect(initial.painted > 2000 && initial.coloured == 0, "\(initial)")
}
#endif
