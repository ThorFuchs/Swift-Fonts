#!/usr/bin/env python3
"""Read nominal source metadata and cmap (not rendering or semantic qualification).

Requires fonttools==4.61.1. No font transformation. Input is a TTF/OTF file.
The output is deterministic for the pinned fontTools version.
"""
import json
import sys
import unicodedata
from collections import Counter
import fontTools
from fontTools.ttLib import TTFont
from fontTools.unicodedata import block

PROBES = {
    "latin_basic": "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",
    "latin_western": "ÄÖÜäöüßẞÀéèêëîïôöùûüÿæœÆŒñçåøÅØŠŽŁł€£¥",
    "greek": "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρστυφχψωάέήίόύώϊϋς",
    "punctuation": "–—‘’“”…•−×÷≤≥",
    "ascii_printable": "".join(map(chr, range(0x20,0x7f))),
    "latin1_letters": "".join(chr(c) for c in range(0xc0,0x100) if c not in (0xd7,0xf7)),
    "greek_modern_extended": "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρστυφχψωάέήίόύώϊϋςΆΈΉΊΌΎΏΪΫΐΰ·;",
    "combining_common": "\u0300\u0301\u0302\u0303\u0304\u0306\u0307\u0308\u030a\u030b\u030c\u0323\u0327\u0328",
}
RANGES = {
    "basic_latin_printable": (0x20,0x7e),
    "latin_1_supplement": (0x80,0xff),
    "latin_extended_a": (0x100,0x17f),
    "latin_extended_b": (0x180,0x24f),
    "combining_diacritical_marks": (0x300,0x36f),
    "greek_and_coptic": (0x370,0x3ff),
    "greek_extended": (0x1f00,0x1fff),
    "general_punctuation": (0x2000,0x206f),
    "currency_symbols": (0x20a0,0x20cf),
    "mathematical_operators": (0x2200,0x22ff),
}
def inspect(path):
    with TTFont(path,lazy=False) as ft:
        name=ft["name"]
        best=ft.getBestCmap() or {}
        cm={c:g for c,g in best.items() if g!=".notdef"}
        by_block=Counter(block(c) for c in cm)
        os2=ft["OS/2"]; head=ft["head"]
        axes=[{"tag":a.axisTag,"minimum":a.minValue,"default":a.defaultValue,"maximum":a.maxValue} for a in ft["fvar"].axes] if "fvar" in ft else []
        def feature_tags(table):
            if table not in ft or not ft[table].table.FeatureList:return []
            return sorted({x.FeatureTag for x in ft[table].table.FeatureList.FeatureRecord})
        def pua(c):
            return 0xe000 <= c <= 0xf8ff or 0xf0000 <= c <= 0xffffd or 0x100000 <= c <= 0x10fffd
        return {
            "family":name.getBestFamilyName(),"style":name.getBestSubFamilyName(),
            "postScriptName":name.getDebugName(6),"versionName":name.getDebugName(5),
            "fontRevision":head.fontRevision,"fsType":os2.fsType,"weightClass":os2.usWeightClass,
            "italic":bool(os2.fsSelection&1 or head.macStyle&2),
            "unitsPerEm":head.unitsPerEm,"glyphCount":ft["maxp"].numGlyphs,"cmapMappedScalars":len(cm),
            "axes":axes,"missingProbeGlyphs":{k:"".join(c for c in probe if ord(c) not in cm) for k,probe in PROBES.items()},
            "unicodeBlockMappedScalars":dict(sorted(by_block.items())),
            "coreRangeCoverage":{k:{"mapped":sum(a<=c<=b for c in cm),"rangeSlots":b-a+1} for k,(a,b) in RANGES.items()},
            "puaMappedScalars":sum(pua(c) for c in cm),
            "features":{"GSUB":feature_tags("GSUB"),"GPOS":feature_tags("GPOS")},
            "tables":sorted(str(k) for k in ft.keys() if k!="GlyphOrder")
        }
if __name__=="__main__":
    print(json.dumps({"fontToolsVersion":fontTools.__version__,"pythonUnicodeVersion":unicodedata.unidata_version,"probes":PROBES,"ranges":RANGES,"font":inspect(sys.argv[1])},ensure_ascii=False,indent=2))
