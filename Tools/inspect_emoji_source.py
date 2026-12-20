#!/usr/bin/env python3
"""Read-only color-font structure and direct HarfBuzz sequence witness (no system fallback).

Requires fonttools and hb-shape. Sample results describe exact binaries and
the local shaper only, not Unicode-wide coverage or native/export qualification.
"""
import json
import subprocess
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from inspect_font_source import inspect

# Deliberately separate text and emoji presentation requests.
SAMPLES = [
    ("grinning", "😀", "single"), ("joy", "😂", "single"),
    ("fox", "🦊", "single"), ("apple", "🍎", "single"),
    ("monarch", "🦋", "single"), ("party", "🎉", "single"),
    ("heart-emoji", "❤️", "vs16"), ("heart-text", "❤︎", "vs15"),
    ("sun-emoji", "☀️", "vs16"), ("sun-text", "☀︎", "vs15"),
    ("thumb-medium", "👍🏽", "modifier"), ("wave-dark", "👋🏿", "modifier"),
    ("woman-technologist", "👩‍💻", "zwj"),
    ("woman-technologist-medium", "👩🏽‍💻", "zwj-modifier"),
    ("man-health-worker", "👨‍⚕️", "zwj"),
    ("family", "👨‍👩‍👧‍👦", "zwj"),
    ("rainbow-flag", "🏳️‍🌈", "zwj"), ("transgender-flag", "🏳️‍⚧️", "zwj"),
    ("black-cat", "🐈‍⬛", "zwj"), ("polar-bear", "🐻‍❄️", "zwj"),
    ("shaking-head-horizontal", "🙂‍↔️", "zwj"),
    ("handshake-mixed", "🫱🏻‍🫲🏿", "zwj-modifier"),
    ("germany", "🇩🇪", "regional-flag"), ("japan", "🇯🇵", "regional-flag"),
    ("england", "🏴\U000e0067\U000e0062\U000e0065\U000e006e\U000e0067\U000e007f", "tag-flag"),
    ("keycap-one", "1️⃣", "keycap"), ("keycap-hash", "#️⃣", "keycap"),
    ("face-with-bags-under-eyes", "🫩", "recent"),
    ("distorted-face", "🫪", "recent"), ("cracked-face", "🫫", "recent"),
]

def run(path):
    path = Path(path)
    meta = inspect(path)
    with TTFont(path, lazy=False) as ft:
        order = ft.getGlyphOrder()
        by_name = {g:i for i,g in enumerate(order)}
        color = {}
        formats = {}
        if "COLR" in ft:
            col = ft["COLR"]
            v = col.version
            names = set()
            if v == 0:
                layers = col.ColorLayers
                names.update(layers)
                assert all(x.name in by_name for rows in layers.values() for x in rows)
            else:
                table = col.table
                if table.BaseGlyphRecordArray:
                    names.update(r.BaseGlyph for r in table.BaseGlyphRecordArray.BaseGlyphRecord)
                if table.BaseGlyphList:
                    names.update(r.BaseGlyph for r in table.BaseGlyphList.BaseGlyphPaintRecord)
            assert "CPAL" in ft
            formats["COLR"] = {"version": v, "baseGlyphs": len(names), "palettes": len(ft["CPAL"].palettes)}
            color["COLR"] = {by_name[n] for n in names}
        if "CBDT" in ft:
            assert "CBLC" in ft
            names = {n for s in ft["CBDT"].strikeData for n in s}
            formats["CBDT"] = {"baseGlyphs": len(names), "ppem": [s.bitmapSizeTable.ppemX for s in ft["CBLC"].strikes]}
            color["CBDT"] = {by_name[n] for n in names}
        if "sbix" in ft:
            strikes = ft["sbix"].strikes
            names = {n for s in strikes.values() for n,g in s.glyphs.items() if g.graphicType is not None}
            formats["sbix"] = {"baseGlyphs": len(names), "ppem": sorted(strikes)}
            color["sbix"] = {by_name[n] for n in names}
        if "SVG " in ft:
            gids = {i for d in ft["SVG "].docList for i in range(d.startGlyphID,d.endGlyphID+1)}
            assert all(i<len(order) for i in gids)
            formats["SVG"] = {"baseGlyphs": len(gids), "documents": len(ft["SVG "].docList)}
            color["SVG"] = gids
        assert color, f"No color table: {path}"
        union = set().union(*color.values())
        cmap = ft.getBestCmap()
        vs = {str(hex(v)): len(entries) for t in ft["cmap"].tables if t.format==14 for v,entries in t.uvsDict.items()}
        results = []
        for key, s, kind in SAMPLES:
            raw = subprocess.check_output(["hb-shape","--output-format=json","--no-glyph-names",str(path),s],text=True)
            shapes = json.loads(raw)
            for x in shapes: assert 0<=x["g"]<len(order)
            advancing = [x for x in shapes if x["ax"] or x["ay"]]
            colored = [x for x in shapes if x["g"] in union]
            one = len(advancing)==1 and len(colored)==1 and advancing[0]["g"]==colored[0]["g"] and not any(x["g"]==0 for x in shapes)
            result = "SINGLE_COLOR_GLYPH" if one else "MISSING_GLYPH" if any(x["g"]==0 for x in shapes) else "OTHER_GLYPH_RUN"
            if kind=="vs15": result = "TEXT_PRESENTATION_PROBE_ONLY"
            results.append({"id":key,"sequence":s,"codepoints":[f"U+{ord(c):04X}" for c in s],"kind":kind,
                            "result":result,"run":shapes,"colorGlyphs": [x["g"] for x in colored]})
        meta["colorWitness"] = {"formats":formats, "distinctColorGlyphs":len(union),
            "singleScalarColorCmapEntries":sum(by_name[g] in union for g in cmap.values()),
            "variationSelectorMappings":vs, "samples":results,
            "singleColorSampleCount":sum(r["result"]=="SINGLE_COLOR_GLYPH" for r in results),
            "nonTextSampleCount":sum(r["kind"]!="vs15" for r in results)}
    return meta

if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
