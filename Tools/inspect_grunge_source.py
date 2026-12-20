#!/usr/bin/env python3
"""Exact grunge source shaping, nominal advances and sampled raster texture.

Raster component counts are size/hint/threshold dependent. They are not geometric
equivalence or proof of authentic ink, physical stamp, print or optical quality.
"""
import json,sys,statistics
from collections import Counter
import PIL
from PIL import Image,ImageFont
from fontTools.ttLib import TTFont
from inspect_display_source import run as display_run
from inspect_script_source import shape,metrics
from inspect_stencil_source import component_counts
SAMPLES={
 "headline":("PRINT • ARCHIVE 1956","Latn","en"),
 "mixed":("Field notes / Archive 1956","Latn","en"),
 "german":("München – Straße, Maß & Größe 1956!","Latn","de"),
 "greek":("ΑΘΗΝΑ · Καλημέρα κόσμε 1956!","Grek","el"),
 "case_digits":("Aa Bb Ee Ii Ll Oo 0O 1lI 2345","Latn","en"),
 "punctuation":("No. 12 / #45: $80 & 50% — (proof)","Latn","en"),
 "combining":("A\u0308 a\u0308 e\u0301 n\u0303 u\u0308","Latn","de"),
}
GLYPHS="ABEOSaeo0689"
SIZES=(14,24,48,96)
PAIRS=(("O","0"),("I","1"),("l","1"),("I","l"),("B","8"),("S","5"),("Z","2"),("A","a"))
def run(path):
 data=display_run(path)
 with TTFont(path) as f:
  cm={c:g for c,g in (f.getBestCmap() or {}).items() if g!=".notdef"}
  h=f["hhea"];hhea={"ascent":h.ascent,"descent":h.descent};up=data["unitsPerEm"]
  def check(s,script="Latn",lang="en",features=None):
   return {**metrics(shape(path,s,script,lang,features),hhea,up),"missingNominal":[f"U+{ord(c):04X}" for c in dict.fromkeys(s) if ord(c) not in cm]}
  probes={k:check(*args) for k,args in SAMPLES.items()}
  confusions=[]
  for a,b in PAIRS:
   sa,sb=check(a),check(b)
   confusions.append({"pair":a+"/"+b,"bothMapped":ord(a) in cm and ord(b) in cm,"sameNominalGlyph":cm.get(ord(a))==cm.get(ord(b)) if ord(a) in cm and ord(b) in cm else None,"sameShapedRun":sa["glyphRunSHA256"]==sb["glyphRunSHA256"] if not(sa["gid0Count"] or sb["gid0Count"]) else None})
  ascii_adv={chr(c):f["hmtx"][cm[c]][0] for c in range(32,127) if c in cm}
  advances={"mapped":len(ascii_adv),"distinctAdvanceCount":len(set(ascii_adv.values())),"min":min(ascii_adv.values()),"max":max(ascii_adv.values()),"histogram":dict(sorted(Counter(ascii_adv.values()).items())),"examples":{c:ascii_adv.get(c) for c in " iIlWmM0"},"allMappedASCIIUniform":len(set(ascii_adv.values()))==1}
  outlines={}
  if "glyf" in f:
   gtable=f["glyf"]
   for ch in GLYPHS:
    if ord(ch) in cm:
     coords,ends,flags=gtable[cm[ord(ch)]].getCoordinates(gtable)
     outlines[ch]={"flattenedPointCount":len(coords),"flattenedContourCount":len(ends)}
  raster=[]
  for size in SIZES:
   font=ImageFont.truetype(str(path),size);details={}
   for ch in GLYPHS:
    if ord(ch) not in cm:continue
    mask=font.getmask(ch,mode="L");width,height=mask.size
    if not width or not height:
     details[ch]={"maskSize":[width,height],"inkPixels":0,"inkComponents":0,"enclosedBackgroundComponents":0,"enclosedBackgroundPixels":0,"alphaCoverage":0.0};continue
    v=component_counts(mask)
    details[ch]={**v,"maskSize":[width,height],"alphaCoverage":round(sum(bytes(mask))/(255*width*height),5)}
   d=list(details.values())
   raster.append({"sizePx":size,"glyphs":details,"mappedGlyphCount":len(d),"glyphsWithZeroThresholdInk":[c for c,v in details.items() if not v["inkPixels"]],"glyphsWithMultipleInkComponents":[c for c,v in details.items() if v["inkComponents"]>1],"maxInkComponents":max(v["inkComponents"] for v in d),"sumInkComponents":sum(v["inkComponents"] for v in d),"sumEnclosedBackgroundComponents":sum(v["enclosedBackgroundComponents"] for v in d),"medianAlphaCoverage":round(statistics.median(v["alphaCoverage"] for v in d),5)})
  data["grungeWitness"]={"probes":probes,"advanceInEms":{k:round(p["advance"]/up,5) for k,p in probes.items()},"caseAndDigitPairs":confusions,"nominalPrintableASCIIAdvances":advances,"outlineComplexity":outlines,"rasterTopology":raster,"rasterTool":"Pillow "+PIL.__version__+" FreeType exact-face individual glyph masks; 4-connected components, alpha >=128, exterior padded by 2px; mean alpha over nominal glyph mask rectangle, not normalized to x-height","scope":"Exact nominal cmap, default-coordinate HarfBuzz OT, per-glyph flattened TrueType outline point/contour counts and threshold raster diagnostics. No universal legibility, physical stamp/print, semantic map, native/export or final runtime proof."}
 return data
if __name__=="__main__":print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
