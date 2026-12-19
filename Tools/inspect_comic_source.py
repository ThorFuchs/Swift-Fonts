#!/usr/bin/env python3
"""Exact Comic desktop source evidence: cmap, LTR runs and case-form witnesses.

Uses the existing nominal metadata/positioned-extent inspectors; no font mutation,
fallback, inferred semantic equivalence, or native/export qualification.
"""
import json
import statistics
import sys
from fontTools.ttLib import TTFont
from inspect_font_source import inspect
from inspect_script_source import shape, metrics

SAMPLES = {
    "dialogue_de": ("Warte! Wie spät ist es? – 9:30 Uhr.", "Latn", "de"),
    "dialogue_en": ('Wait! "Really?" ... Yes! 123', "Latn", "en"),
    "comic_emphasis": ("Wait! WAIT! Wow! WOW!", "Latn", "en"),
    "case_digits": ("Aa Bb Cc Ee Ii Ll Oo 0O 1lI 23456789", "Latn", "en"),
    "combining": ("A\u0308 a\u0308 e\u0301 n\u0303 u\u0308", "Latn", "de"),
    "capital_sharp_s": ("Grüße – STRAẞE", "Latn", "de"),
    "greek": ("Καλημέρα κόσμε, Αθήνα 2026!", "Grek", "el"),
}

def run(path):
    data=inspect(path)
    with TTFont(path) as ft:
        cm=ft.getBestCmap() or {}
        hhea={k:getattr(ft["hhea"],k) for k in ("ascent","descent","lineGap")}
        upem=ft["head"].unitsPerEm
    witness={"probes":{},"casePairs":[],"featureComparisons":{}}
    for key,(sample,script,lang) in SAMPLES.items():
        out=shape(path,sample,script,lang)
        witness["probes"][key]={"text":sample,"script":script,"language":lang,
            "nominalMissingScalars":[f"U+{ord(c):04X}" for c in sample if ord(c) not in cm or cm[ord(c)]==".notdef"],
            **metrics(out,hhea,upem)}
    for cap in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        low=cap.lower()
        a=shape(path,cap,"Latn","en")
        b=shape(path,low,"Latn","en")
        ca=metrics(a,hhea,upem); cb=metrics(b,hhea,upem)
        ha=ca["inkBoundsFontUnits"]; hb=cb["inkBoundsFontUnits"]
        ratio=round((hb[3]-hb[1])/(ha[3]-ha[1]),4) if ha and hb and ha[3]>ha[1] else None
        witness["casePairs"].append({"upper":cap,"lower":low,"nominalUpperGlyph":cm.get(ord(cap)),
              "nominalLowerGlyph":cm.get(ord(low)),"sameNominalGlyph":ord(cap) in cm and ord(low) in cm and cm[ord(cap)]==cm[ord(low)],
              "upperGids":[g["g"] for g in a],"lowerGids":[g["g"] for g in b],
              "upperAdvance":ca["advance"],"lowerAdvance":cb["advance"],"lowerToUpperInkHeightRatio":ratio})
    ratios=[p["lowerToUpperInkHeightRatio"] for p in witness["casePairs"] if p["lowerToUpperInkHeightRatio"] is not None]
    witness["caseSummary"]={"mappedPairs":sum(p["nominalUpperGlyph"] is not None and p["nominalLowerGlyph"] is not None for p in witness["casePairs"]),
          "sharedNominalGlyphPairs":[p["upper"]+p["lower"] for p in witness["casePairs"] if p["sameNominalGlyph"]],
          "medianLowerToUpperInkHeightRatio":statistics.median(ratios) if ratios else None}
    tags=set(data["features"]["GSUB"])|set(data["features"]["GPOS"])
    for tag in ("calt","liga","clig","kern","mark","mkmk","smcp","c2sc"):
        if tag not in tags: continue
        key="combining" if tag in ("mark","mkmk") else "comic_emphasis"
        t,script,lang=SAMPLES[key]
        off=shape(path,t,script,lang,features=tag+"=0")
        on=shape(path,t,script,lang,features=tag+"=1")
        witness["featureComparisons"][tag]={"sample":key,"changed":off!=on,
             "off":metrics(off,hhea,upem),"on":metrics(on,hhea,upem)}
    witness["scope"]="Exact face, default axes, sampled HarfBuzz LTR OT; case ratios/gids do not prove semantic mapping or visual legibility. Capitals/small-cap styling must not rewrite Unicode text. No fallback, native parity or final clipping/export qualification."
    data["comicWitness"]=witness
    return data

if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
