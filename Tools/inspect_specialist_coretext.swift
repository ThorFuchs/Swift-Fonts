import Foundation
import CoreGraphics
import CoreText

// Source reference witness only. No font registration or fallback installation.
let root = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
let reportURL = root.appending(path: "Catalog/FontQA-Q24-specialists-intake.json")
let document = try JSONSerialization.jsonObject(with: Data(contentsOf: reportURL)) as! [String: Any]
let families = document["families"] as! [[String: Any]]
var faces: [[String: Any]] = []
var glyphCount = 0
for family in families {
    for face in family["faces"] as! [[String: Any]] {
        let path = face["path"] as! String
        let names = face["names"] as! [String: Any]
        let expected = names["6"] as! String
        let data = try Data(contentsOf: root.appending(path: path))
        guard let provider = CGDataProvider(data: data as CFData), let graphics = CGFont(provider) else {
            fatalError("CGFont cannot open \(path)")
        }
        let font = CTFontCreateWithGraphicsFont(graphics, 32, nil, nil)
        precondition(CTFontCopyPostScriptName(font) as String == expected, "Exact face identity mismatch")
        let letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ" + ((family["selector"] as! String).hasPrefix("display.byzantine") || (family["selector"] as! String) == "ornamental.byzantine" ? "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ" : "")
        var local = 0
        for scalar in letters.unicodeScalars {
            var c = UniChar(scalar.value)
            var glyph: CGGlyph = 0
            precondition(CTFontGetGlyphsForCharacters(font, &c, &glyph, 1) && glyph != 0, "Mapped source character not found")
            let attr = NSAttributedString(string: String(scalar), attributes: [NSAttributedString.Key(kCTFontAttributeName as String): font])
            let line = CTLineCreateWithAttributedString(attr)
            let runs = CTLineGetGlyphRuns(line) as! [CTRun]
            precondition(runs.count == 1 && CTRunGetGlyphCount(runs[0]) == 1)
            let run = runs[0]
            let rf = (CTRunGetAttributes(run) as NSDictionary)[kCTFontAttributeName] as! CTFont
            precondition(CTFontCopyPostScriptName(rf) as String == expected, "Unexpected font fallback")
            var rendered: CGGlyph = 0
            CTRunGetGlyphs(run, CFRange(location: 0, length: 1), &rendered)
            precondition(rendered == glyph && CTRunGetStringRange(run).length == 1, "Nominal glyph mismatch")
            local += 1
        }
        faces.append(["path":path,"postScriptName":expected,"explicitGlyphRuns":local,"noFallback":true])
        glyphCount += local
    }
}
let result: [String:Any] = ["scope":"Local macOS CoreText exact CGFont/CTFont source-reference isolated uppercase characters; no global registration; not downstream engine/export.", "os":ProcessInfo.processInfo.operatingSystemVersionString, "faces":faces,"totalExplicitGlyphRuns":glyphCount,"passed":true]
let encoded = try JSONSerialization.data(withJSONObject: result, options: [.prettyPrinted,.sortedKeys])
try encoded.write(to: root.appending(path:"Catalog/FontQA-Q24-coretext-reference.json"))
print("Q24 CoreText PASS: \(faces.count) faces; \(glyphCount) exact isolated glyph runs")
