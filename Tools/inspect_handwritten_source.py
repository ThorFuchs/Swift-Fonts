#!/usr/bin/env python3
"""Read byte-bound handwriting evidence; no font mutation or implicit fallback.

Uses inspect_font_source.py and the HarfBuzz CLI, records actual tool versions.
Default-coordinate OpenType shaping, not engine/platform/export qualification.
Glyph runs are represented by SHA-256 of canonical compact sorted-key JSON;
rerun shape() for the complete actual glyph sequence.
"""
import hashlib
import json
import subprocess
import sys
import unicodedata
from fontTools.ttLib import TTFont
from inspect_font_source import inspect

SAMPLES = {
    "notes_de": ("Morgen um 9:30 Uhr – Grüße aus München.", "Latn", "de"),
    "calendar_en": ("Monday 21 December 2026: family & friends!", "Latn", "en"),
    "case_digits": ("Aa Bb Cc Ii Ll Oo 0O 1lI 23456789", "Latn", "en"),
    "contextual": ("minimum hello letter little handwritten coffee", "Latn", "en"),
    "combining": ("A\u0308 a\u0308 e\u0301 n\u0303 u\u0308", "Latn", "de"),
    "greek": ("Καλημέρα κόσμε, Αθήνα 2026!", "Grek", "el"),
}

def shape(path, text, script, lang, features=None):
    cmd = ["hb-shape", "--shapers=ot", "--font-funcs=ot", "--no-glyph-names",
           "--output-format=json", "--direction=ltr", "--script="+script,
           "--language="+lang, "--verify"]
    if features:
        cmd.append("--features="+features)
    return json.loads(subprocess.check_output([*cmd, str(path), text], text=True))

def digest(run):
    return hashlib.sha256(json.dumps(run, sort_keys=True, separators=(",",":")).encode()).hexdigest()

def run(path):
    data = inspect(path)
    with TTFont(path) as ft:
        cm = ft.getBestCmap() or {}
        case_pairs = [(a,a.lower()) for a in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                      if ord(a) in cm and ord(a.lower()) in cm]
        data["handwritingWitness"] = {
            "letterCasePairsSharingGlyph": [a+b for a,b in case_pairs if cm[ord(a)]==cm[ord(b)]],
            "letterCasePairsMapped": len(case_pairs),
            "unitsPerEm": ft["head"].unitsPerEm,
            "hhea": {k:getattr(ft["hhea"],k) for k in ("ascent","descent","lineGap")},
            "os2": {k:getattr(ft["OS/2"],k,None) for k in ("sTypoAscender","sTypoDescender","sTypoLineGap","usWinAscent","usWinDescent","sxHeight","sCapHeight")},
            "embeddingFsType": ft["OS/2"].fsType,
            "probes": {},
        }
    witness=data["handwritingWitness"]
    for key,(sample,script,lang) in SAMPLES.items():
        result=shape(path,sample,script,lang)
        probe={"text":sample,"script":script,"language":lang,
               "nominalMissingScalars":[f"U+{ord(c):04X}" for c in sample if ord(c) not in cm or cm[ord(c)]==".notdef"],
               "gid0Count":sum(r["g"]==0 for r in result),
               "glyphCount":len(result),"advance":sum(r["ax"] for r in result),
               "glyphRunSHA256":digest(result)}
        if key=="contextual":
            disabled=shape(path,sample,script,lang,"calt=0,liga=0,clig=0")
            probe["disabledOptionalContextualRunSHA256"]=digest(disabled)
            probe["disabledOptionalContextualGlyphCount"]=len(disabled)
            probe["contextualFeatureDifference"]=result!=disabled
        witness["probes"][key]=probe
    witness["scope"]="Exact face, default axes, HarfBuzz OT, LTR, no fallback, sampled input only. Coverage and glyph runs do not establish legibility, joins, semantic mapping, variable extrema, clipping or Apple/export parity."
    return data

if __name__=="__main__":
    print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
