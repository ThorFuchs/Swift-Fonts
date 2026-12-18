// swift-tools-version: 6.0
// SPDX-License-Identifier: Apache-2.0
import PackageDescription

// Swift-Fonts is the bottom of the Swift diagram family's dependency graph.
// It vendors font files in pinned versions, with their licences, and nothing
// else: no typography logic (Swift-Typography) and no tokens
// (Swift-DesignTokens). It has no dependencies.
//
//   Swift-Fonts → Swift-Typography → Swift-DesignTokens → Swift-DiagramKit → engines → Swift-Diagrams
let package = Package(
    name: "Swift-Fonts",
    platforms: [.macOS(.v15), .iOS(.v18), .visionOS(.v2)],
    products: [
        .library(name: "Fonts", targets: ["Fonts"]),
    ],
    targets: [
        .target(name: "Fonts", resources: [.copy("Resources/Fonts")]),
        .testTarget(name: "FontsTests", dependencies: ["Fonts"]),
    ],
    swiftLanguageModes: [.v6]
)
