#!/usr/bin/env python3
"""Exact-face DSEG7 numeric semantics and archive format comparison witnesses."""
import sys,json,hashlib
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.boundsPen import BoundsPen
from inspect_font_source import inspect
from inspect_script_source import shape,metrics
SAMPLES={'clock':'12:34:56','temperature':'23° -08.5','digits':'0123456789','decimal':'1.2','without_decimal':'12','empty_cell':'!','blank':' ','all_segments':'8','underscore':'_','degree':'°','case':'Aa Bb Cc','unsupported':'+ ẞ Ω ~'}
def signature(f):
 cm={c:g for c,g in (f.getBestCmap() or {}).items() if g!='.notdef'};glyphs=f.getGlyphSet();outlines={};bounds={}
 for c,g in cm.items():
  pen=DecomposingRecordingPen(glyphs);glyphs[g].draw(pen);outlines[c]=hashlib.sha256(repr(pen.value).encode()).hexdigest()
  box=BoundsPen(glyphs);glyphs[g].draw(box);bounds[c]=box.bounds
 return cm,{c:f['hmtx'][g] for c,g in cm.items()},outlines,bounds

def run(path):
 data=inspect(path)
 with TTFont(path) as f:
  cm,hm,ol,bounds=signature(f);h=f['hhea'];up=data['unitsPerEm'];hhea={'ascent':h.ascent,'descent':h.descent}
  p={k:{**metrics(shape(path,s,'Latn','en'),hhea,up),'missingNominal':[f'U+{ord(c):04X}' for c in dict.fromkeys(s) if ord(c) not in cm]} for k,s in SAMPLES.items()}
  key={c:{'glyph':cm.get(ord(c)),'advance':hm[ord(c)][0] if ord(c) in hm else None,'leftSideBearing':hm[ord(c)][1] if ord(c) in hm else None,'bounds':bounds.get(ord(c))} for c in '0123456789 !-.:_°~+'}
  cases=[a+'/'+a.lower() for a in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ' if ord(a) in ol and ord(a.lower()) in ol and ol[ord(a)]==ol[ord(a.lower())]]
  digits=[ol[ord(c)] for c in '0123456789' if ord(c) in ol]
  data['segmentWitness']={'probes':p,'specialGlyphs':key,'digitDistinctOutlineCount':len(set(digits)),'casePairsSameDrawing':cases,'periodZeroAdvance':key['.']['advance']==0,'decimalAdvanceMatchesPlain':p['decimal']['advance']==p['without_decimal']['advance'] and p['decimal']['gid0Count']==p['without_decimal']['gid0Count']==0,'blankColonAdvanceEqual':key[' ']['advance']==key[':']['advance'],'emptyCellNoInk':key['!']['bounds'] is None,'emptyCellMatchesDigitAdvance':key['!']['advance']==key['0']['advance'],'allSegmentsEight':key['8']['bounds'] is not None,'scope':'Sampled font-coordinate cmap/advance/glyph bounds and exact LTR OT shaping, no general device/grid/layout/export or text role qualification.'}
 return data

def compare_formats(ttf,other):
 with TTFont(ttf) as a,TTFont(other) as b:
  aa=signature(a);bb=signature(b)
  return {'desktop':Path(ttf).name,'webfont':Path(other).name,'desktopOutlineBackend':'glyf' if 'glyf' in a else 'CFF','webfontOutlineBackend':'glyf' if 'glyf' in b else 'CFF','samePostScriptName':a['name'].getDebugName(6)==b['name'].getDebugName(6),'sameCmap':aa[0]==bb[0],'sameMetrics':aa[1]==bb[1],'sameOutlineCommands':aa[2]==bb[2],'sameBounds':aa[3]==bb[3],'sameUpem':a['head'].unitsPerEm==b['head'].unitsPerEm}
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
