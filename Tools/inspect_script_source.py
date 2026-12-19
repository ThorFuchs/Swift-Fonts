#!/usr/bin/env python3
"""Read byte-bound calligraphy evidence with available fontTools and HarfBuzz.

No transformations, fallback or runtime admission. Compare sampled default OpenType
runs, individually toggled contextual/decorative features, declared axis extrema,
and nominal positioned outline extents. A run digest is SHA-256 of compact JSON
with sorted keys. No assertion of visual join correctness or layout/export parity.
"""
import json
import subprocess
import sys
import hashlib
from fontTools.ttLib import TTFont
from inspect_font_source import inspect

SAMPLES = {
    "invitation_de": ("Herzliche Einladung – für Anna & Felix", "Latn", "de"),
    "celebration_en": ("Wonderful celebrations, coffee & friends!", "Latn", "en"),
    "contextual": ("minimum hello letter little handwritten coffee", "Latn", "en"),
    "swash": ("Beautiful Welcome – Anna, Felix & Zoe", "Latn", "en"),
    "case_digits": ("Aa Bb Cc Ii Ll Oo 0O 1lI 23456789", "Latn", "en"),
    "combining": ("A\u0308 a\u0308 e\u0301 n\u0303 u\u0308", "Latn", "de"),
    "greek": ("Καλημέρα κόσμε, Αθήνα 2026!", "Grek", "el"),
}

def digest(run):
    return hashlib.sha256(json.dumps(run, sort_keys=True, separators=(",",":")).encode()).hexdigest()

def shape(path, text, script, lang, features=None, coordinates=None):
    cmd = ["hb-shape","--shapers=ot","--font-funcs=ot","--no-glyph-names",
           "--output-format=json","--direction=ltr","--script="+script,
           "--language="+lang,"--show-extents","--verify"]
    if features:
        cmd.append("--features="+features)
    if coordinates:
        cmd.append("--variations="+",".join(f"{tag}={value}" for tag,value in coordinates.items()))
    return json.loads(subprocess.check_output([*cmd,str(path),text],text=True))

def metrics(run, hhea, upem):
    penx=peny=0
    bounds=[]
    for g in run:
        if all(k in g for k in ("xb","yb","w","h")) and g["w"] and g["h"]:
            x=penx+g["dx"]+g["xb"]; y=peny+g["dy"]+g["yb"]
            bounds.append((min(x,x+g["w"]),min(y,y+g["h"]),max(x,x+g["w"]),max(y,y+g["h"])))
        penx+=g["ax"];peny+=g["ay"]
    bbox=[min(b[0] for b in bounds),min(b[1] for b in bounds),max(b[2] for b in bounds),max(b[3] for b in bounds)] if bounds else None
    return {"gid0Count":sum(g["g"]==0 for g in run),"glyphCount":len(run),
            "advance":penx,"glyphRunSHA256":digest(run),
            "inkBoundsFontUnits":bbox,"inkGlyphCount":len(bounds),
            "leftOverhang":max(0,-bbox[0]) if bbox else None,
            "rightOverhang":max(0,bbox[2]-penx) if bbox else None,
            "aboveHheaAscent":max(0,bbox[3]-hhea["ascent"]) if bbox else None,
            "belowHheaDescent":max(0,hhea["descent"]-bbox[1]) if bbox else None,
            "unitsPerEm":upem,
            "scope":"Nominal HB OT positioned glyph extents compared to hhea, not app clipping or allocated line-box proof."}

def run(path):
    data=inspect(path)
    with TTFont(path) as ft:
        cm=ft.getBestCmap() or {}
        hhea={k:getattr(ft["hhea"],k) for k in ("ascent","descent","lineGap")}
        os2={k:getattr(ft["OS/2"],k,None) for k in ("sTypoAscender","sTypoDescender","sTypoLineGap","usWinAscent","usWinDescent","sxHeight","sCapHeight")}
        upem=ft["head"].unitsPerEm
    witness={"hhea":hhea,"os2":os2,"probes":{},"featureComparisons":{},"axisProbes":[]}
    for key,(sample,script,lang) in SAMPLES.items():
        result=shape(path,sample,script,lang)
        witness["probes"][key]={"text":sample,"script":script,"language":lang,
             "nominalMissingScalars":[f"U+{ord(c):04X}" for c in sample if ord(c) not in cm or cm[ord(c)]==".notdef"],
             **metrics(result,hhea,upem)}
    tags=set(data["features"]["GSUB"])|set(data["features"]["GPOS"])
    for tag in ("calt","liga","clig","kern","mark","mkmk","swsh","cswh","salt","ss01","ss02","ss03","ss04","dlig"):
        if tag not in tags: continue
        key="combining" if tag in ("mark","mkmk") else "contextual" if tag in ("calt","liga","clig","kern") else "swash"
        sample,script,lang=SAMPLES[key]
        off=shape(path,sample,script,lang,features=tag+"=0")
        on=shape(path,sample,script,lang,features=tag+"=1")
        witness["featureComparisons"][tag]={"sample":key,"off":metrics(off,hhea,upem),
             "on":metrics(on,hhea,upem),"changed":off!=on,
             "scope":"Individual on/off test for a sampled string; not a recommendation to disable or enable this feature globally."}
    for axis in data["axes"]:
        tag=axis["tag"]; sample,script,lang=SAMPLES["swash"]
        for coord in sorted({axis["minimum"],axis["default"],axis["maximum"]}):
            pos={tag:coord}
            out=shape(path,sample,script,lang,coordinates=pos)
            witness["axisProbes"].append({"coordinates":pos,"sample":"swash",**metrics(out,hhea,upem)})
    witness["scope"]="Exact face, LTR HarfBuzz OT, no fallback, sampled language/feature/one-axis positions only. No native engine parity, required connection semantics, continuous-axis or final clipping/export qualification."
    data["scriptWitness"]=witness
    return data

if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
