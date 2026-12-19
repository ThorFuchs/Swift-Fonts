// SPDX-License-Identifier: Apache-2.0
// Minimal, dependency-free readers used to verify face descriptors against bytes.
// Not a font parser for engines: Swift-Typography owns OpenType interpretation.
import Foundation

/// The few byte-derived fields a face descriptor pins.
struct OpenTypeProbe: Equatable {
    var unitsPerEm: Int
    var glyphCount: Int
    var weight: Int
    var style: FontFaceStyle
    var postScriptName: String
    var axisTags: [String]

    init?(data: Data, faceIndex: UInt32) {
        let bytes = [UInt8](data)
        func u16(_ o: Int) -> Int? { o >= 0 && o + 2 <= bytes.count ? Int(bytes[o]) << 8 | Int(bytes[o + 1]) : nil }
        func u32(_ o: Int) -> Int? {
            guard let hi = u16(o), let lo = u16(o + 2) else { return nil }
            return hi << 16 | lo
        }
        func tag(_ o: Int) -> String? {
            o >= 0 && o + 4 <= bytes.count ? String(decoding: bytes[o..<o + 4], as: UTF8.self) : nil
        }
        guard let magic = tag(0) else { return nil }
        let offset: Int
        if magic == "ttcf" {
            guard let count = u32(8), Int(faceIndex) < count, let o = u32(12 + 4 * Int(faceIndex)) else { return nil }
            offset = o
        } else if faceIndex == 0, magic == "OTTO" || magic == "true" || u32(0) == 0x0001_0000 {
            offset = 0
        } else {
            return nil
        }
        guard let numTables = u16(offset + 4) else { return nil }
        var tables: [String: (offset: Int, length: Int)] = [:]
        for i in 0..<numTables {
            let record = offset + 12 + 16 * i
            guard let t = tag(record), let o = u32(record + 8), let l = u32(record + 12), o + l <= bytes.count else { return nil }
            tables[t] = (o, l)
        }
        guard let head = tables["head"], let maxp = tables["maxp"], let os2 = tables["OS/2"], let name = tables["name"],
              let upem = u16(head.offset + 18), let glyphs = u16(maxp.offset + 4),
              let weight = u16(os2.offset + 4), let fsSelection = u16(os2.offset + 62) else { return nil }
        unitsPerEm = upem
        glyphCount = glyphs
        self.weight = weight
        style = fsSelection & 0x200 != 0 ? .oblique : (fsSelection & 0x1 != 0 ? .italic : .upright)

        var psName: String?
        if let count = u16(name.offset + 2), let stringOffset = u16(name.offset + 4) {
            for i in 0..<count {
                let r = name.offset + 6 + 12 * i
                guard let pid = u16(r), let eid = u16(r + 2), let lid = u16(r + 4), let nid = u16(r + 6),
                      let length = u16(r + 8), let o = u16(r + 10), nid == 6 else { continue }
                let start = name.offset + stringOffset + o
                guard start + length <= bytes.count else { return nil }
                let raw = Array(bytes[start..<start + length])
                if pid == 3, [0, 1, 10].contains(eid), lid == 0x409 {
                    let units = stride(from: 0, to: raw.count - 1, by: 2).map { UInt16(raw[$0]) << 8 | UInt16(raw[$0 + 1]) }
                    psName = String(decoding: units, as: UTF16.self)
                    break
                }
                if pid == 1, eid == 0, psName == nil { psName = String(decoding: raw, as: UTF8.self) }
            }
        }
        guard let psName else { return nil }
        postScriptName = psName

        var axes: [String] = []
        if let fvar = tables["fvar"], let axesOffset = u16(fvar.offset + 4), let axisCount = u16(fvar.offset + 8),
           let axisSize = u16(fvar.offset + 10) {
            for i in 0..<axisCount {
                guard let t = tag(fvar.offset + axesOffset + i * axisSize) else { return nil }
                axes.append(t)
            }
        }
        axisTags = axes
    }
}

/// SHA-256 (FIPS 180-4), so verification works on Linux without CryptoKit or a dependency.
enum SHA256Digest {
    private static let k: [UInt32] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
        0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
        0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
        0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
        0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
        0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
        0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
    ]

    static func hex(of data: Data) -> String {
        var h: [UInt32] = [0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19]
        var message = [UInt8](data)
        let bitLength = UInt64(message.count) * 8
        message.append(0x80)
        while message.count % 64 != 56 { message.append(0) }
        for shift in stride(from: 56, through: 0, by: -8) { message.append(UInt8(truncatingIfNeeded: bitLength >> UInt64(shift))) }
        var w = [UInt32](repeating: 0, count: 64)
        for chunk in stride(from: 0, to: message.count, by: 64) {
            for i in 0..<16 {
                let j = chunk + 4 * i
                w[i] = UInt32(message[j]) << 24 | UInt32(message[j + 1]) << 16 | UInt32(message[j + 2]) << 8 | UInt32(message[j + 3])
            }
            for i in 16..<64 {
                let s0 = rotr(w[i - 15], 7) ^ rotr(w[i - 15], 18) ^ (w[i - 15] >> 3)
                let s1 = rotr(w[i - 2], 17) ^ rotr(w[i - 2], 19) ^ (w[i - 2] >> 10)
                w[i] = w[i - 16] &+ s0 &+ w[i - 7] &+ s1
            }
            var (a, b, c, d, e, f, g, hh) = (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7])
            for i in 0..<64 {
                let s1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25)
                let t1 = hh &+ s1 &+ ((e & f) ^ (~e & g)) &+ k[i] &+ w[i]
                let s0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22)
                let t2 = s0 &+ ((a & b) ^ (a & c) ^ (b & c))
                (hh, g, f, e, d, c, b, a) = (g, f, e, d &+ t1, c, b, a, t1 &+ t2)
            }
            h[0] &+= a; h[1] &+= b; h[2] &+= c; h[3] &+= d; h[4] &+= e; h[5] &+= f; h[6] &+= g; h[7] &+= hh
        }
        return h.map { word in
            let s = String(word, radix: 16)
            return String(repeating: "0", count: 8 - s.count) + s
        }.joined()
    }

    private static func rotr(_ x: UInt32, _ n: UInt32) -> UInt32 { x >> n | x << (32 - n) }
}
