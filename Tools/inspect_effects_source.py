#!/usr/bin/env python3
"""Exact-face effects intake: role-specific text, small-size topology, and explicit Prism coordinates."""
import json,sys
from fontTools.ttLib import TTFont
from inspect_grunge_source import run as texture_run
from inspect_script_source import shape,metrics
SAMPLES={
 'caps':('TYPE 2026','Latn','en'),
 'lowercase':('Type and design','Latn','en'),
 'german':('München – Straße & Größe','Latn','de'),
 'greek':('Καλημέρα κόσμε 2026!','Grek','el'),
 'enclosure':('ABC 123 • A B C','Latn','en'),
 'punctuation':('No. 12 / #45: $80 & 50%','Latn','en'),
 'combining':('A\u0308 a\u0308 e\u0301','Latn','de'),
}
PRISM_COORDS=[{'XROT':x,'YROT':y} for x,y in [(0,0),(-45,-45),(-45,45),(45,-45),(45,45),(-30,20),(30,-20)]]
def run(path):
 data=texture_run(path)
 with TTFont(path) as f:
  cm={c:g for c,g in (f.getBestCmap() or {}).items() if g!='.notdef'}
  h=f['hhea'];hhea={'ascent':h.ascent,'descent':h.descent};up=data['unitsPerEm']
  def check(s,script='Latn',lang='en',coordinates=None):
   return {**metrics(shape(path,s,script,lang,coordinates=coordinates),hhea,up),
    'missingNominal':[f'U+{ord(c):04X}' for c in dict.fromkeys(s) if ord(c) not in cm]}
  probes={k:check(*args) for k,args in SAMPLES.items()}
  axes={a['tag']:a for a in data['axes']}
  prism=[]
  if axes:
   assert set(axes)=={'XROT','YROT'},axes
   assert all((a['minimum'],a['default'],a['maximum'])==(-45,0,45) for a in axes.values())
   for coords in PRISM_COORDS:
    prism.append({'coordinates':coords,'caps':check(*SAMPLES['caps'],coordinates=coords),'lowercase':check(*SAMPLES['lowercase'],coordinates=coords)})
   assert len({x['caps']['glyphRunSHA256'] for x in prism})>1
  data['effectsWitness']={'probes':probes,'uppercaseMapped':sum(ord(c) in cm for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'),'lowercaseMapped':sum(ord(c) in cm for c in 'abcdefghijklmnopqrstuvwxyz'),'prismCombinedCoordinates':prism,'scope':'Intrinsic letter effects only. Exact OT shaping, no fallback, sampled declared Prism axes and combined points, not mesh generation, continuous-axis or native/export proof.'}
 return data
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
