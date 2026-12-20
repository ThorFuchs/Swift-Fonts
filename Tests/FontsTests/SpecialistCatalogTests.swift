import Testing
@testable import Fonts

@Test func w24SpecialistsArePackedCandidatesNotAdmitted() throws {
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
        guard case .runtime(let family, .familyID) = c.lookup(.familyID(id)) else {
            Issue.record("Expected packed runtime: \(id)")
            continue
        }
        #expect(family.entry.selector == selector && family.admission == .candidate)
        #expect(family.pack == family.entry.category)
    }
    // The Initials layers share weight and style: named faces, one sfnt per layer.
    guard case .runtime(let initials, _) = c.lookup(.familyID("eb-garamond-initials")) else {
        Issue.record("eb-garamond-initials must be packed"); return
    }
    #expect(initials.faces.map(\.faceID.rawValue) == ["eb-garamond-initials/ebgaramondinitials",
            "eb-garamond-initials/ebgaramondinitialsf1", "eb-garamond-initials/ebgaramondinitialsf2"])
    #expect(c.entries.count == 149)
    #expect(c.allRuntimeFamilies.count == 146 && c.allRuntimeFamilies.filter { $0.pack == nil }.count == 5)
    #expect(c.allRuntimeFamilies.filter { $0.pack == nil }.flatMap(\.faces).count == 11)
}
