// SPDX-License-Identifier: Apache-2.0
import Foundation
import Testing
@testable import Fonts

private struct ClassicOrnamentRegistry: Decodable {
    struct Row: Decodable {
        struct Metrics: Decodable {
            let unitsPerEm: Int
            let advanceWidth: Int
        }
        let id: String
        let familyID: String
        let codepoint: UInt32
        let scalar: String
        let standardUnicode: Bool
        let defaultPicker: Bool
        let vector: String
        let metrics: Metrics
    }
    let ornaments: [Row]
}
private func classicRows() throws -> [ClassicOrnamentRegistry.Row] {
    let url = FontLibrary.url(of: "Ornaments/ornaments.json")
    return try JSONDecoder().decode(ClassicOrnamentRegistry.self, from: Data(contentsOf: url))
        .ornaments.filter { $0.familyID == "ornaments.classic" }
}

@Test func classicOrnamentsUseOnlyApprovedSemanticUnicodeScalars() throws {
    let rows = try classicRows()
    let approved = Set<UInt32>([0x2619, 0x2766, 0x2767])
        .union(0x273b...0x2746).union(0x1f650...0x1f67f)
    #expect(rows.count == 63)
    #expect(Set(rows.map(\.codepoint)) == approved)
    #expect(Set(rows.map(\.id)).count == rows.count)
    #expect(rows.filter(\.defaultPicker).count == 43)
    #expect(rows.filter { $0.codepoint > 0xffff }.count == 48)
    for row in rows {
        let scalar = try #require(Unicode.Scalar(row.codepoint))
        #expect(row.standardUnicode)
        #expect(scalar.properties.generalCategory != .privateUse)
        #expect(scalar.value > 0x7f)
        #expect(row.defaultPicker == (scalar.value < 0x1f66c))
        #expect(row.id == "ornament.classic." + String(scalar.value, radix: 16))
        #expect(row.vector == "vectors/\(row.id).svg")
        #expect(FileManager.default.fileExists(atPath: FontLibrary.url(of: "Ornaments/\(row.vector)").path))
    }
}

#if canImport(CoreText) && canImport(CoreGraphics)
import CoreText
import CoreGraphics

@Test func classicOrnamentsShapeInExplicitCoreTextRunsWithoutFallback() throws {
    let rows = try classicRows()
    let url = FontLibrary.url(of: "Ornaments/fonts/OrnamentsClassic-Regular.ttf")
    let provider = try #require(CGDataProvider(url: url as CFURL))
    let graphicsFont = try #require(CGFont(provider))
    // Use this exact file's CGFont; do not globally register a fallback.
    let pointSize: CGFloat = 40
    let font = CTFontCreateWithGraphicsFont(graphicsFont, pointSize, nil, nil)
    #expect(CTFontCopyPostScriptName(font) as String == "OrnamentsClassic-Regular")
    for row in rows {
        let scalar = try #require(Unicode.Scalar(row.codepoint))
        let string = String(scalar)
        let units = Array(string.utf16)
        var nominal = Array(repeating: CGGlyph(0), count: units.count)
        _ = CTFontGetGlyphsForCharacters(font, units, &nominal, units.count)
        #expect(nominal.first != 0, "\(row.scalar)")
        let text = NSAttributedString(string: string, attributes: [
            NSAttributedString.Key(kCTFontAttributeName as String): font
        ])
        let line = CTLineCreateWithAttributedString(text)
        let runs = CTLineGetGlyphRuns(line) as NSArray
        try #require(runs.count == 1, "\(row.scalar)")
        let run = runs[0] as! CTRun
        let attrs = CTRunGetAttributes(run) as NSDictionary
        let actual = try #require(attrs[kCTFontAttributeName])
        try #require(CFGetTypeID(actual as CFTypeRef) == CTFontGetTypeID())
        let actualFont = actual as! CTFont
        #expect(CTFontCopyPostScriptName(actualFont) as String == "OrnamentsClassic-Regular", "\(row.scalar) fallback")
        try #require(CTRunGetGlyphCount(run) == 1, "\(row.scalar)")
        let range = CTRunGetStringRange(run)
        #expect(range.location == 0 && range.length == units.count, "\(row.scalar) UTF-16 range")
        var glyph = CGGlyph(0)
        CTRunGetGlyphs(run, CFRange(location: 0, length: 1), &glyph)
        #expect(glyph != 0 && glyph == nominal.first, "\(row.scalar) glyph identity")
        let width = CTLineGetTypographicBounds(line, nil, nil, nil)
        let expected = Double(row.metrics.advanceWidth) * Double(pointSize) / Double(row.metrics.unitsPerEm)
        #expect(abs(width - expected) < 0.05, "\(row.scalar) advance")
    }
    // Exact ornament face has no direct mapping for any ASCII scalar.
    let ascii = (0...127).map(UInt16.init)
    var absent = Array(repeating: CGGlyph(0), count: ascii.count)
    _ = CTFontGetGlyphsForCharacters(font, ascii, &absent, ascii.count)
    #expect(absent.allSatisfy { $0 == 0 })
}
#endif
