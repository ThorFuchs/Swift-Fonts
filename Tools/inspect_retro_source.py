#!/usr/bin/env python3
"""Retro-face evidence: exact native source, no fallback, no synthetic tracking/style."""
import json,sys
from fontTools.ttLib import TTFont
from inspect_display_source import run as display_run
from inspect_script_source import shape,metrics
SAMPLES={
 "googie":("GALAXY DINER • OPEN 24/7","Latn","en"),
 "mixed":("Motor Service — Coffee & Cream","Latn","en"),
 "german":("München – Straße, Maß & Größe 1956!","Latn","de"),
 "greek":("ΑΘΗΝΑ · Καλημέρα κόσμε 1956!","Grek","el"),
 "case_digits":("Aa Bb Ee Ii Ll Oo 0O 1lI 2345","Latn","en"),
 "kerning":("AVATAR WA To Te Ty Yo VA","Latn","en"),
 "joins":("motor roller service coffee minimum","Latn","en"),
 "combining":("A\u0308 a\u0308 e\u0301 n\u0303 u\u0308","Latn","de"),
}
PAIRS=[("O","0"),("I","1"),("l","1"),("B","8"),("S","5"),("Z","2"),("a","A"),("e","E")]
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
  toggles=[]
  tags=set(data["features"]["GSUB"]+data["features"]["GPOS"])
  # Legacy kern table can also be affected by kern toggle.
  if "kern" in f:tags.add("kern")
  for tag in sorted(tags&{"kern","liga","clig","calt","dlig","swsh","cswh","salt","ss01","ss02","mark","mkmk"}):
   key="kerning" if tag=="kern" else "combining" if tag in {"mark","mkmk"} else "joins"
   on=check(*SAMPLES[key],features=tag+"=1");off=check(*SAMPLES[key],features=tag+"=0")
   toggles.append({"tag":tag,"sample":key,"changedRun":on["glyphRunSHA256"]!=off["glyphRunSHA256"],"on":on,"off":off})
  glyphs=f.getGlyphSet()
  from fontTools.pens.boundsPen import BoundsPen
  from fontTools.pens.recordingPen import DecomposingRecordingPen
  import hashlib
  groups={}
  for c,g in cm.items():
   if not 0x21<=c<=0x7e:continue
   pen=DecomposingRecordingPen(glyphs);glyphs[g].draw(pen)
   digest=hashlib.sha256(repr(pen.value).encode()).hexdigest()
   groups.setdefault(digest,[]).append(chr(c))
  data["retroWitness"]={"probes":probes,"advanceInEms":{k:round(p["advance"]/up,5) for k,p in probes.items()},"caseAndDigitPairs":confusions,"sameOutlineASCII":[v for v in groups.values() if len(v)>1],"featureToggles":toggles,"scope":"Default-coordinate exact-face HarfBuzz OT. Distinct nominal/run glyphs do not prove optical distinction. Outline-command aliases not proof of geometric equivalence. Numeric ink bounds/kerning not physical signage, continuous script joins, native layout or export qualification."}
 return data
if __name__=="__main__":print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
