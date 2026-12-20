// swift-tools-version: 6.0
// SPDX-License-Identifier: Apache-2.0
import PackageDescription

// Swift-Fonts is the bottom of the Swift diagram family's dependency graph.
// It vendors font files in pinned versions, with their licences, and nothing
// else: no typography logic (Swift-Typography) and no tokens
// (Swift-DesignTokens). It has no dependencies.
//
//   Swift-Fonts → Swift-Typography → Swift-DesignTokens → Swift-DiagramKit → engines → Swift-Diagrams
let allFontPacks = ["FontPackSans", "FontPackSerif", "FontPackSlab", "FontPackMono", "FontPackCondensed", "FontPackHandwritten", "FontPackScript", "FontPackComic", "FontPackGraffiti", "FontPackBlackletter", "FontPackDisplay", "FontPackStencil", "FontPackOrnamental", "FontPackRetro", "FontPackGrunge", "FontPackTechno", "FontPackEffects", "FontPackTuscan", "FontPackMath", "FontPackEmoji", "FontPackLanguage"]

let package = Package(
    name: "Swift-Fonts",
    platforms: [.macOS(.v15), .iOS(.v18), .visionOS(.v2)],
    products: [
        .library(name: "Fonts", targets: ["Fonts"]),
        // Opt-in runtime packs, one per catalogue category (Tools/build_runtime_packs.py).
        // Each is byte-identical to its custodied sources in Vendor/Fonts/<category>.
        .library(name: "FontPackSans", targets: ["FontPackSans"]),
        .library(name: "FontPackSerif", targets: ["FontPackSerif"]),
        .library(name: "FontPackSlab", targets: ["FontPackSlab"]),
        .library(name: "FontPackMono", targets: ["FontPackMono"]),
        .library(name: "FontPackCondensed", targets: ["FontPackCondensed"]),
        .library(name: "FontPackHandwritten", targets: ["FontPackHandwritten"]),
        .library(name: "FontPackScript", targets: ["FontPackScript"]),
        .library(name: "FontPackComic", targets: ["FontPackComic"]),
        .library(name: "FontPackGraffiti", targets: ["FontPackGraffiti"]),
        .library(name: "FontPackBlackletter", targets: ["FontPackBlackletter"]),
        .library(name: "FontPackDisplay", targets: ["FontPackDisplay"]),
        .library(name: "FontPackStencil", targets: ["FontPackStencil"]),
        .library(name: "FontPackOrnamental", targets: ["FontPackOrnamental"]),
        .library(name: "FontPackRetro", targets: ["FontPackRetro"]),
        .library(name: "FontPackGrunge", targets: ["FontPackGrunge"]),
        .library(name: "FontPackTechno", targets: ["FontPackTechno"]),
        .library(name: "FontPackEffects", targets: ["FontPackEffects"]),
        .library(name: "FontPackTuscan", targets: ["FontPackTuscan"]),
        .library(name: "FontPackMath", targets: ["FontPackMath"]),
        .library(name: "FontPackEmoji", targets: ["FontPackEmoji"]),
        .library(name: "FontPackLanguage", targets: ["FontPackLanguage"]),
        .library(name: "AllFontPacks", targets: allFontPacks),
    ],
    targets: [
        .target(name: "Fonts", resources: [.copy("Resources/Fonts")]),
        .target(name: "FontPackSans", path: "Sources/FontPacks/Sans", resources: [.copy("Fonts")]),
        .target(name: "FontPackSerif", path: "Sources/FontPacks/Serif", resources: [.copy("Fonts")]),
        .target(name: "FontPackSlab", path: "Sources/FontPacks/Slab", resources: [.copy("Fonts")]),
        .target(name: "FontPackMono", path: "Sources/FontPacks/Mono", resources: [.copy("Fonts")]),
        .target(name: "FontPackCondensed", path: "Sources/FontPacks/Condensed", resources: [.copy("Fonts")]),
        .target(name: "FontPackHandwritten", path: "Sources/FontPacks/Handwritten", resources: [.copy("Fonts")]),
        .target(name: "FontPackScript", path: "Sources/FontPacks/Script", resources: [.copy("Fonts")]),
        .target(name: "FontPackComic", path: "Sources/FontPacks/Comic", resources: [.copy("Fonts")]),
        .target(name: "FontPackGraffiti", path: "Sources/FontPacks/Graffiti", resources: [.copy("Fonts")]),
        .target(name: "FontPackBlackletter", path: "Sources/FontPacks/Blackletter", resources: [.copy("Fonts")]),
        .target(name: "FontPackDisplay", path: "Sources/FontPacks/Display", resources: [.copy("Fonts")]),
        .target(name: "FontPackStencil", path: "Sources/FontPacks/Stencil", resources: [.copy("Fonts")]),
        .target(name: "FontPackOrnamental", path: "Sources/FontPacks/Ornamental", resources: [.copy("Fonts")]),
        .target(name: "FontPackRetro", path: "Sources/FontPacks/Retro", resources: [.copy("Fonts")]),
        .target(name: "FontPackGrunge", path: "Sources/FontPacks/Grunge", resources: [.copy("Fonts")]),
        .target(name: "FontPackTechno", path: "Sources/FontPacks/Techno", resources: [.copy("Fonts")]),
        .target(name: "FontPackEffects", path: "Sources/FontPacks/Effects", resources: [.copy("Fonts")]),
        .target(name: "FontPackTuscan", path: "Sources/FontPacks/Tuscan", resources: [.copy("Fonts")]),
        .target(name: "FontPackMath", path: "Sources/FontPacks/Math", resources: [.copy("Fonts")]),
        .target(name: "FontPackEmoji", path: "Sources/FontPacks/Emoji", resources: [.copy("Fonts")]),
        .target(name: "FontPackLanguage", path: "Sources/FontPacks/Language", resources: [.copy("Fonts")]),
        .testTarget(name: "FontsTests", dependencies: ["Fonts"] + allFontPacks.map { .target(name: $0) }),
    ],
    swiftLanguageModes: [.v6]
)
