import Testing
@testable import Fonts

@Test func w24SpecialistsAreSourceOnlyNotRuntimeFonts() throws {
    let c = try FontCatalog.bundled()
    for (id, selector): (FontFamilyID, FontSelector) in [
        ("offenbacher-schwabacher-cat", "blackletter.schwabacher"),
        ("missaali", "blackletter.manuscript"),
        ("gfs-nicefore", "display.byzantine"),
        ("libertinus-serif-initials", "ornamental.libertinus"),
        ("eb-garamond-initials", "ornamental.renaissance"),
        ("gfs-eustace", "ornamental.byzantine"),
        ("morris-jenson-initialen", "ornamental.floral")
    ] {
        guard case .sourceOnly(let entry, .familyID) = c.lookup(.familyID(id)) else {
            Issue.record("Expected source-only: \(id)")
            continue
        }
        #expect(entry.selector == selector)
        #expect(c.lookup(.selector(selector)) == .sourceOnly(entry, match: .canonicalSelector))
    }
    #expect(c.entries.count == 149)
    #expect(c.runtimeFamilies.count == 5)
    #expect(c.runtimeFamilies.flatMap(\.faces).count == 11)
}
