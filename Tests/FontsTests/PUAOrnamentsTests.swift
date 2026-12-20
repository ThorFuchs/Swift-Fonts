// SPDX-License-Identifier: Apache-2.0
import Foundation
import Testing
@testable import Fonts

private struct PUAOrnamentRegistry: Decodable {
    struct Row: Decodable {
        struct Metrics: Decodable {
            let unitsPerEm: Int
            let advanceWidth: Int
        }
        let id: String
        let familyID: String
        let codepoint: UInt32
        let scalar: String
        let sourceGlyph: String
        let standardUnicode: Bool
        let defaultPicker: Bool
        let vector: String
        let metrics: Metrics
    }
    let ornaments: [Row]
}
private func ornamentRows() throws -> [PUAOrnamentRegistry.Row] {
    try JSONDecoder().decode(PUAOrnamentRegistry.self, from: Data(contentsOf: FontLibrary.url(of: "Ornaments/ornaments.json"))).ornaments
}
private let historicalScalars = Set<UInt32>([
    0xe270, 0xe27d, 0xe670, 0xe67d, 0xe68a, 0xe736, 0xe8b0, 0xe8b1,
    0xef9f, 0xf011, 0xf014, 0xf018, 0xf019, 0xf01b, 0xf01d, 0xf01e
]).union(0xef90...0xef9c)
private let flourishScalars = Set<UInt32>(0xe0f5...0xe0ff)

@Test func puaOrnamentsUseOnlyApprovedFamilyLocalPrivateIDs() throws {
    let rows = try ornamentRows()
    #expect(rows.count == 103)
    #expect(Set(rows.map(\.id)).count == 103)
    #expect(Set(rows.map(\.codepoint)).count == 103)
    #expect(historicalScalars.count == 29 && flourishScalars.count == 11)
    #expect(historicalScalars.isDisjoint(with: flourishScalars))
    let families = [("ornaments.historical", "historical", historicalScalars),
                    ("ornaments.flourish", "flourish", flourishScalars)]
    for (family, slug, expected) in families {
        let own = rows.filter { $0.familyID == family }
        #expect(own.count == expected.count)
        #expect(Set(own.map(\.codepoint)) == expected)
        for row in own {
            let cp = try #require(Unicode.Scalar(row.codepoint))
            #expect(cp.properties.generalCategory == .privateUse)
            #expect(!row.standardUnicode && row.defaultPicker)
            #expect(row.id == "ornament." + slug + "." + String(cp.value, radix: 16))
            #expect(row.scalar == "U+" + String(cp.value, radix: 16, uppercase: true))
            #expect(!row.sourceGlyph.isEmpty)
            #expect(row.vector == "vectors/\(row.id).svg")
            #expect(FileManager.default.fileExists(atPath: FontLibrary.url(of: "Ornaments/\(row.vector)").path))
        }
    }
}

#if canImport(CoreText) && canImport(CoreGraphics)
import CoreText
import CoreGraphics

@Test func puaOrnamentsShapeInOwningExactCoreTextFaceWithoutFallback() throws {
    let rows = try ornamentRows()
    let inputs = [
        ("ornaments.historical", "OrnamentsHistorical-Regular.ttf", "OrnamentsHistorical-Regular", historicalScalars),
        ("ornaments.flourish", "OrnamentsFlourish-Regular.otf", "OrnamentsFlourish-Regular", flourishScalars)
    ]
    for (family, file, ps, ownScalars) in inputs {
        let url = FontLibrary.url(of: "Ornaments/fonts/" + file)
        let provider = try #require(CGDataProvider(url: url as CFURL))
        let graphicsFont = try #require(CGFont(provider))
        let pointSize: CGFloat = 40
        // Explicit exact file; never global PUA fallback registration.
        let font = CTFontCreateWithGraphicsFont(graphicsFont, pointSize, nil, nil)
        #expect(CTFontCopyPostScriptName(font) as String == ps)
        let own = rows.filter { $0.familyID == family }
        #expect(own.count == ownScalars.count)
        for row in own {
            let scalar = try #require(Unicode.Scalar(row.codepoint))
            let string = String(scalar)
            let units = Array(string.utf16)
            var nominal = Array(repeating: CGGlyph(0), count: units.count)
            _ = CTFontGetGlyphsForCharacters(font, units, &nominal, units.count)
            #expect(nominal.first != 0, "\(row.id)")
            let text = NSAttributedString(string: string, attributes: [
                NSAttributedString.Key(kCTFontAttributeName as String): font
            ])
            let line = CTLineCreateWithAttributedString(text)
            let runs = CTLineGetGlyphRuns(line) as NSArray
            try #require(runs.count == 1, "\(row.id)")
            let run = runs[0] as! CTRun
            let attrs = CTRunGetAttributes(run) as NSDictionary
            let actual = try #require(attrs[kCTFontAttributeName])
            try #require(CFGetTypeID(actual as CFTypeRef) == CTFontGetTypeID())
            let actualFont = actual as! CTFont
            #expect(CTFontCopyPostScriptName(actualFont) as String == ps, "\(row.id) fallback")
            try #require(CTRunGetGlyphCount(run) == 1, "\(row.id)")
            let range = CTRunGetStringRange(run)
            #expect(range.location == 0 && range.length == units.count, "\(row.id) UTF-16 range")
            var glyph = CGGlyph(0)
            CTRunGetGlyphs(run, CFRange(location: 0, length: 1), &glyph)
            #expect(glyph != 0 && glyph == nominal.first, "\(row.id) glyph identity")
            let width = CTLineGetTypographicBounds(line, nil, nil, nil)
            let expected = Double(row.metrics.advanceWidth) * Double(pointSize) / Double(row.metrics.unitsPerEm)
            #expect(abs(width - expected) < 0.05, "\(row.id) advance")
        }
        // Direct nominal lookup only. Do not rely on CTLine for rejected
        // inputs because text engines can otherwise choose system fallback.
        let ascii = (0...127).map(UInt16.init)
        var absent = Array(repeating: CGGlyph(0), count: ascii.count)
        _ = CTFontGetGlyphsForCharacters(font, ascii, &absent, ascii.count)
        #expect(absent.allSatisfy { $0 == 0 })
        for row in rows where row.familyID != family {
            let scalar = try #require(Unicode.Scalar(row.codepoint))
            let units = Array(String(scalar).utf16)
            var glyphs = Array(repeating: CGGlyph(0), count: units.count)
            _ = CTFontGetGlyphsForCharacters(font, units, &glyphs, units.count)
            #expect(glyphs.allSatisfy { $0 == 0 }, "\(family) incorrectly maps \(row.id)")
        }
    }
}
#endif
