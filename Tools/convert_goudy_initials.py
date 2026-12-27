#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Convert the CTAN Type 1 font GoudyIn.pfb to the OpenType font this package ships.

Requires fonttools==4.69.1. The output is deterministic for the pinned version.
CoreText and FreeType hosts expect an sfnt, and no publisher offers one under stated terms.
The outlines and advances are carried over unchanged; CHANGES.txt beside the font lists what differs.

    python3 Tools/convert_goudy_initials.py build
    python3 Tools/convert_goudy_initials.py verify
"""
import io
import pathlib
import sys

from fontTools.fontBuilder import FontBuilder
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.t1Lib import T1Font

FOLDER = pathlib.Path(__file__).resolve().parents[1] / "Vendor/Fonts/ornamental/goudy-initialen"
SOURCE = FOLDER / "GoudyIn.pfb"
OUTPUT = FOLDER / "GoudyInitialenOT-Regular.otf"
FAMILY = "Goudy Initialen OT"
POSTSCRIPT = "GoudyInitialenOT-Regular"
COPYRIGHT = ("Copyright (c) Typographer Mediengestaltung, 2000. All rights reserved. "
             "Modified 2026: converted to OpenType and renamed, see CHANGES.txt.")
LICENSE = ("This work may be distributed and/or modified under the conditions of the LaTeX Project "
           "Public License, version 1.3c. This is a modified version of GoudyIn.pfb from the CTAN "
           "package initials. The original author does not support it.")
CREATED = 3849984000  # 2026-01-01T00:00:00Z in seconds since 1904, fixed for reproducible bytes


def convert():
    source = T1Font(str(SOURCE))
    source.parse()
    glyphs = source.getGlyphSet()
    order = [".notdef", "space"] + [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    if set(order) != set(source["CharStrings"].keys()):
        raise SystemExit("goudy FAIL: unexpected glyph set")
    strings, metrics = {}, {}
    for name in order:
        glyphs[name].draw(RecordingPen())  # a Type 1 advance is known only after drawing
        advance = glyphs[name].width
        pen, bounds = T2CharStringPen(advance, glyphs), BoundsPen(glyphs)
        glyphs[name].draw(pen)
        glyphs[name].draw(bounds)
        strings[name] = pen.getCharString()
        metrics[name] = (advance, int(bounds.bounds[0]) if bounds.bounds else 0)

    font = FontBuilder(1000, isTTF=False)
    font.setupGlyphOrder(order)
    font.setupCharacterMap({32: "space"} | {ord(n): n for n in order[2:]})
    font.setupCFF(POSTSCRIPT, {"FullName": FAMILY, "FamilyName": FAMILY, "Weight": "Regular",
                               "version": "1.101", "Notice": COPYRIGHT}, strings, {})
    font.setupHorizontalMetrics(metrics)
    font.setupHorizontalHeader(ascent=800, descent=-200)
    font.setupNameTable({
        "copyright": COPYRIGHT, "familyName": FAMILY, "styleName": "Regular",
        "uniqueFontIdentifier": f"1.101;{POSTSCRIPT}", "fullName": FAMILY,
        "version": "Version 1.101; converted from GoudyInitialen 1.1", "psName": POSTSCRIPT,
        "manufacturer": "Typographer Mediengestaltung", "designer": "Dieter Steffmann, after Frederic W. Goudy",
        "vendorURL": "https://ctan.org/pkg/initials", "licenseDescription": LICENSE,
        "licenseInfoURL": "https://www.latex-project.org/lppl/lppl-1-3c.txt",
    }, mac=False)
    font.setupOS2(version=4, usWeightClass=400, usWidthClass=5, fsType=0, fsSelection=0x40 | 0x80,
                  sTypoAscender=800, sTypoDescender=-200, sTypoLineGap=0, usWinAscent=800, usWinDescent=200,
                  sCapHeight=800, sxHeight=0, achVendID="NONE")
    font.setupPost(underlinePosition=-133, underlineThickness=20)
    font.updateHead(fontRevision=1.101, created=CREATED, modified=CREATED)
    font.font.recalcTimestamp = False
    out = io.BytesIO()
    font.save(out)
    return out.getvalue()


def main():
    if sys.argv[1:] not in (["build"], ["verify"]):
        raise SystemExit(__doc__)
    data = convert()
    if sys.argv[1] == "build":
        OUTPUT.write_bytes(data)
    elif OUTPUT.read_bytes() != data:
        raise SystemExit("goudy FAIL: the stored font differs from the conversion")
    print(f"goudy {'built' if sys.argv[1] == 'build' else 'PASS'}: {len(data)} bytes")


if __name__ == "__main__":
    main()
