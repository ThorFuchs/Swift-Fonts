#!/usr/bin/env python3
"""Examine exact original font files; nominal glyph/outline aliases are not semantic proof."""
import hashlib,json,sys,unicodedata
from collections import defaultdict
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from inspect_font_source import inspect
from inspect_script_source import shape,metrics
GROUPS={
 "latinUpper":"ABCDEFGHIJKLMNOPQRSTUVWXYZ",
 "latinLower":"abcdefghijklmnopqrstuvwxyz",
 "digits":"0123456789",
 "greekUpper":"ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ",
 "greekLower":"αβγδεζηθικλμνξοπρστυφχψω",
 "westernInitials":"ÄÖÜÀÉÈÊËÎÏÔÙÛÇÑÅÆŒẞ",
 "punctuation":"!?\"'&()[]{}.,:;#@%+-=*/",
}
SAMPLES={
 "latinInitials":(GROUPS["latinUpper"],"Latn","en"),
 "lowercase":(GROUPS["latinLower"],"Latn","en"),
 "westernInitials":(GROUPS["westernInitials"],"Latn","de"),
 "greekInitials":(GROUPS["greekUpper"],"Grek","el"),
 "title":("The Art of Typography","Latn","en"),
 "german":("München – Straße, Maß & Größe!","Latn","de"),
 "combining":("A\u0308 E\u0301","Latn","de"),
}
def scalar(c):return f"U+{c:04X}"
def is_pua(c):return 0xe000<=c<=0xf8ff or 0xf0000<=c<=0xffffd or 0x100000<=c<=0x10fffd
def run(path):
 data=inspect(path)
 with TTFont(path) as f:
  cm={c:g for c,g in (f.getBestCmap() or {}).items() if g!=".notdef"}
  gs=f.getGlyphSet(); up=data["unitsPerEm"]; h=f["hhea"]; hhea={"ascent":h.ascent,"descent":h.descent}
  shapes={}; slots={}
  for c,g in cm.items():
   if g not in shapes:
    pen=BoundsPen(gs);gs[g].draw(pen)
    rec=DecomposingRecordingPen(gs);gs[g].draw(rec)
    shapes[g]={"glyph":g,"advance":f["hmtx"][g][0],"bounds":pen.bounds,"outlineSHA256":hashlib.sha256(repr(rec.value).encode()).hexdigest()}
   slots[c]=shapes[g]
  byoutline=defaultdict(list)
  for c,v in slots.items():byoutline[v["outlineSHA256"]].append(c)
  aliases=[{"scalars":[scalar(c) for c in cs],"chars":"".join(chr(c) for c in cs)} for cs in byoutline.values() if len(cs)>1 and any(0x21<=c<=0x7e for c in cs)]
  cross=[a for a in aliases if any("LATIN" in unicodedata.name(c,"") for c in a["chars"]) and any("GREEK" in unicodedata.name(c,"") for c in a["chars"])]
  pairs=[{"upper":a,"lower":a.lower(),"sameGlyph":slots[ord(a)]["glyph"]==slots[ord(a.lower())]["glyph"],"sameOutline":slots[ord(a)]["outlineSHA256"]==slots[ord(a.lower())]["outlineSHA256"]} for a in GROUPS["latinUpper"] if ord(a) in slots and ord(a.lower()) in slots]
  data["ornamentalWitness"]={
    "groups":{k:{"mapped":"".join(c for c in s if ord(c) in cm),"missing":"".join(c for c in s if ord(c) not in cm),"mappedCount":sum(ord(c) in cm for c in s)} for k,s in GROUPS.items()},
    "individualSlots":{scalar(c):dict(character=chr(c),**slots[c]) for c in sorted(cm) if 0x20<=c<=0x7e or c in map(ord,GROUPS["greekUpper"]+GROUPS["greekLower"]+GROUPS["westernInitials"])},
    "sameOutlineASCIIGroups":aliases,"sameOutlineLatinGreekGroups":cross,"casePairs":pairs,
    "puaScalars":[scalar(c) for c in sorted(cm) if is_pua(c)],
    "ornamentBlockScalars":[scalar(c) for c in sorted(cm) if 0x2700<=c<=0x27bf or 0x1f650<=c<=0x1f67f],
    "probes":{k:{**metrics(shape(path,*args),hhea,up),"nominalMissingScalars":[scalar(ord(c)) for c in dict.fromkeys(args[0]) if ord(c) not in cm]} for k,args in SAMPLES.items()},
    "scope":"Exact-face nominal cmap and decomposed drawing-command hashes (not full geometric equivalence); default LTR OpenType shaping, no fallback. Same outline can be valid cross-script or case styling; visual review of each character required. No layer/native/export qualification."
  }
 return data
if __name__=="__main__":print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
