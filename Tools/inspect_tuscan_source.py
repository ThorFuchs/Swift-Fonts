#!/usr/bin/env python3
"""Exact-face Tuscan display anatomy, spacing, shaping, and scale diagnostics.

Bounds, spacing, and raster measurements are evidence, not an automated style
taxonomy or contour-intersection, native layout, or legibility proof.
"""
import json,sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from inspect_grunge_source import run as texture_run
from inspect_script_source import shape,metrics
SAMPLES={
 'caps':('WOOD TYPE 1876','Latn','en'),
 'mixed':('Wood Type and Letterpress','Latn','en'),
 'german':('München – Straße, Maß & Größe 1876!','Latn','de'),
 'greek':('ΑΘΗΝΑ · Καλημέρα κόσμε 1876!','Grek','el'),
 'case_digits':('Aa Bb Ee Ii Ll Oo 0O 1lI 2345','Latn','en'),
 'currency':('No. 12 / #45: $80 €90 £70 ¥50','Latn','en'),
 'combining':('A\u0308 a\u0308 e\u0301 n\u0303 u\u0308','Latn','de'),
}
ANATOMY='AHMRSahmrs02689'
PAIRS=('AV','VA','HA','TT','WA','ST','OO','RA','Ta','To')
def bounds_gap(run):
 if len(run)!=2 or any(g['g']==0 or not g.get('w') or not g.get('h') for g in run):return None
 a,b=run
 right=max(a['dx']+a['xb'],a['dx']+a['xb']+a['w'])
 left=min(a['ax']+b['dx']+b['xb'],a['ax']+b['dx']+b['xb']+b['w'])
 return left-right
def run(path):
 data=texture_run(path)
 with TTFont(path) as f:
  cm={c:g for c,g in (f.getBestCmap() or {}).items() if g!='.notdef'}
  h=f['hhea'];hhea={'ascent':h.ascent,'descent':h.descent};up=data['unitsPerEm'];gs=f.getGlyphSet()
  def check(s,script='Latn',lang='en',features=None):
   return {**metrics(shape(path,s,script,lang,features),hhea,up),
    'missingNominal':[f'U+{ord(c):04X}' for c in dict.fromkeys(s) if ord(c) not in cm]}
  probes={k:check(*args) for k,args in SAMPLES.items()}
  anatomy={}
  for c in ANATOMY:
   if ord(c) not in cm:continue
   name=cm[ord(c)];pen=BoundsPen(gs);gs[name].draw(pen)
   contours=None
   if 'glyf' in f:
    coords,ends,flags=f['glyf'][name].getCoordinates(f['glyf'])
    contours=len(ends)
   anatomy[c]={'glyph':name,'advance':f['hmtx'][name][0],'inkBounds':list(pen.bounds) if pen.bounds else None,'flattenedContourCount':contours}
  pair_rows=[]
  for t in PAIRS:
   a=shape(path,t,'Latn','en','kern=1');b=shape(path,t,'Latn','en','kern=0')
   ma=metrics(a,hhea,up);mb=metrics(b,hhea,up)
   pair_rows.append({'pair':t,'kernOnAdvance':ma['advance'],'kernOffAdvance':mb['advance'],'advanceDelta':ma['advance']-mb['advance'],'kernOnHorizontalInkBoxGap':bounds_gap(a),'kernOffHorizontalInkBoxGap':bounds_gap(b),'gid0Count':max(ma['gid0Count'],mb['gid0Count'])})
  data['tuscanWitness']={'probes':probes,'uppercaseMapped':sum(ord(c) in cm for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'lowercaseMapped':sum(ord(c) in cm for c in 'abcdefghijklmnopqrstuvwxyz'),'anatomyByGlyph':anatomy,'pairSpacing':pair_rows,'scope':'Default exact-source LTR OT; contours and bounds for sampled capitals/lowercase/numerals; kern toggles and signed horizontal ink-box gap, not actual ink intersection. Visual morphology is a specialist design comparison, not an automated taxonomy or reconstruction of historical printing.'}
 return data
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
