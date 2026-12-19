#!/usr/bin/env python3
"""Exact graffiti cuts, sampled shaping and outline complexity; no fallback or modification."""
import json, statistics, sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from inspect_font_source import inspect
from inspect_script_source import shape, metrics

SAMPLES={
    "urban_de": ("Straßenkunst – München 2026!", "Latn","de"),
    "urban_en": ("CITY WALLS / Street Art 24!", "Latn","en"),
    "case_digits": ("Aa Bb Cc Ee Ii Ll Oo 0O 1lI 2345", "Latn","en"),
    "combining": ("A\u0308 a\u0308 e\u0301 n\u0303 u\u0308", "Latn","de"),
    "capital_sharp_s": ("Grüße – STRAẞE", "Latn","de"),
    "greek": ("Καλημέρα κόσμε, Αθήνα 2026!", "Grek","el"),
}
def run(path):
    data=inspect(path)
    with TTFont(path) as ft:
        cm=ft.getBestCmap() or {}
        hhea={k:getattr(ft["hhea"],k) for k in ("ascent","descent","lineGap")}
        upem=ft["head"].unitsPerEm
        gs=ft.getGlyphSet()
        # Decomposed outline command count (not a rendered cost or tessellation benchmark).
        counts={}
        for g in set(cm.values())-{".notdef"}:
            pen=DecomposingRecordingPen(gs);gs[g].draw(pen)
            counts[g]=len(pen.value)
        outline={"mappedUniqueGlyphs":len(counts),"totalDecomposedCommands":sum(counts.values()),"maxCommands":max(counts.values()),"medianCommands":statistics.median(counts.values()),"maxGlyph":max(sorted(counts),key=counts.get),"scope":"Drawing-pen command count (decomposed components), not runtime tessellation or render timing."}
        fmt={"sfntVersion":repr(ft.sfntVersion),"outlineFormat":"glyf" if "glyf" in ft else "CFF" if "CFF " in ft else "other","declaredFlavor":ft.flavor}
    witness={"probes":{},"casePairs":[],"featureComparisons":{},"outlineComplexity":outline,"actualContainer":fmt}
    for key,(sample,script,lang) in SAMPLES.items():
        out=shape(path,sample,script,lang)
        witness["probes"][key]={"text":sample,"script":script,"language":lang,"nominalMissingScalars":[f"U+{ord(c):04X}" for c in sample if ord(c) not in cm or cm[ord(c)]==".notdef"],**metrics(out,hhea,upem)}
    for cap in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        low=cap.lower(); a=shape(path,cap,"Latn","en"); b=shape(path,low,"Latn","en")
        ca=metrics(a,hhea,upem); cb=metrics(b,hhea,upem)
        ha=ca["inkBoundsFontUnits"]; hb=cb["inkBoundsFontUnits"]
        ratio=round((hb[3]-hb[1])/(ha[3]-ha[1]),4) if ha and hb and ha[3]>ha[1] else None
        witness["casePairs"].append({"upper":cap,"lower":low,"nominalUpperGlyph":cm.get(ord(cap)),"nominalLowerGlyph":cm.get(ord(low)),"sameNominalGlyph":ord(cap) in cm and ord(low) in cm and cm[ord(cap)]==cm[ord(low)],"upperGids":[g["g"] for g in a],"lowerGids":[g["g"] for g in b],"upperAdvance":ca["advance"],"lowerAdvance":cb["advance"],"lowerToUpperInkHeightRatio":ratio})
    ratios=[p["lowerToUpperInkHeightRatio"] for p in witness["casePairs"] if p["lowerToUpperInkHeightRatio"] is not None]
    witness["caseSummary"]={"mappedPairs":sum(p["nominalUpperGlyph"] is not None and p["nominalLowerGlyph"] is not None for p in witness["casePairs"]),"sharedNominalGlyphPairs":[p["upper"]+p["lower"] for p in witness["casePairs"] if p["sameNominalGlyph"]],"medianLowerToUpperInkHeightRatio":statistics.median(ratios) if ratios else None}
    tags=set(data["features"]["GSUB"])|set(data["features"]["GPOS"])
    for tag in ("calt","liga","clig","kern","mark","mkmk","smcp","c2sc"):
        if tag not in tags:continue
        key="combining" if tag in ("mark","mkmk") else "urban_en";t,script,lang=SAMPLES[key]
        off=shape(path,t,script,lang,features=tag+"=0");on=shape(path,t,script,lang,features=tag+"=1")
        witness["featureComparisons"][tag]={"sample":key,"changed":off!=on,"off":metrics(off,hhea,upem),"on":metrics(on,hhea,upem)}
    witness["scope"]="Exact desktop file, sampled LTR HarfBuzz OT. Nominal cmap/outline metrics are not visual certainty, render-time proof, native/export qualification or admission."
    data["graffitiWitness"]=witness
    return data

if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
