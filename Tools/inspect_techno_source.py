#!/usr/bin/env python3
"""Nominal source and sampled Techno shaping, digit and raster witnesses."""
import json,sys,hashlib
from collections import Counter
from fontTools.ttLib import TTFont
from PIL import ImageFont
from inspect_font_source import inspect
from inspect_script_source import shape,metrics
SAMPLES={
 'display':('SYSTEM ONLINE / 1986','Latn','en'),
 'mixed':('Signal Check / Release 2026','Latn','en'),
 'german':('München – Straße, Maß & Größe 2026!','Latn','de'),
 'greek':('ΑΘΗΝΑ · Καλημέρα κόσμε 2026!','Grek','el'),
 'digits':('0123456789 12:34:56 -08.5 +23°C','Latn','en'),
 'confusion':('Aa Bb Ee Ii Ll Oo 0O 1lI 2345','Latn','en'),
 'combining':('A\u0308 a\u0308 e\u0301 n\u0303 u\u0308','Latn','de'),
}
SIZES=(8,12,16,24,32)
GLYPHS='AEOPXadei0689'
PAIRS=(('0','O'),('1','I'),('1','l'),('2','Z'),('5','S'),('8','B'))
TINY_PRESETS=[{'wght':400,'wdth':100,'ROND':0,'BLED':0,'JITT':0},{'wght':500,'wdth':100,'ROND':70,'BLED':35,'JITT':0},{'wght':400,'wdth':100,'ROND':0,'BLED':45,'JITT':70}]
def run(path):
 data=inspect(path)
 with TTFont(path) as f:
  cmap={c:g for c,g in (f.getBestCmap() or {}).items() if g!='.notdef'};h=f['hhea'];up=data['unitsPerEm'];hhea={'ascent':h.ascent,'descent':h.descent}
  def probe(args,coords=None,features=None):
   s,sc,l=args;return {**metrics(shape(path,s,sc,l,features,coords),hhea,up),'missingNominal':[f'U+{ord(ch):04X}' for ch in dict.fromkeys(s) if ord(ch) not in cmap]}
  probes={k:probe(v) for k,v in SAMPLES.items()}
  digits={c:f['hmtx'][cmap[ord(c)]][0] for c in '0123456789' if ord(c) in cmap};ascii_adv={chr(c):f['hmtx'][cmap[c]][0] for c in range(32,127) if c in cmap}
  confusions=[]
  for a,b in PAIRS:
   m=ord(a) in cmap and ord(b) in cmap;sa=probe((a,'Latn','en'));sb=probe((b,'Latn','en'))
   confusions.append({'pair':a+'/'+b,'bothMapped':m,'sameNominalGlyph':cmap[ord(a)]==cmap[ord(b)] if m else None,'sameShapedRun':sa['glyphRunSHA256']==sb['glyphRunSHA256'] if m and not(sa['gid0Count'] or sb['gid0Count']) else None})
  axes=[]
  for a in data['axes']:
   tag=a['tag']
   for v in sorted({a['minimum'],a['default'],a['maximum']}):
    axes.append({'axis':tag,'coordinate':v,'display':probe(SAMPLES['display'],{tag:v}),'digits':probe(SAMPLES['digits'],{tag:v})})
  presets=[]
  if {a['tag'] for a in data['axes']}=={'wght','wdth','ROND','BLED','JITT'}:
   presets=[{'coordinates':p,'display':probe(SAMPLES['display'],p),'digits':probe(SAMPLES['digits'],p)} for p in TINY_PRESETS]
  raster=[]
  for size in SIZES:
   ft=ImageFont.truetype(str(path),size);details={}
   for c in GLYPHS:
    if ord(c) not in cmap:continue
    mask=ft.getmask(c,mode='L');pixels=bytes(mask);w,h=mask.size
    details[c]={'maskSize':[w,h],'inkPixels':sum(x>=128 for x in pixels),'nonzeroAlphaPixels':sum(x>0 for x in pixels),'partialAlphaPixels':sum(0<x<255 for x in pixels),'maskSHA256':hashlib.sha256(pixels).hexdigest()}
   raster.append({'sizePx':size,'glyphs':details,'totalPartialAlphaPixels':sum(x['partialAlphaPixels'] for x in details.values()),'totalNonzeroAlphaPixels':sum(x['nonzeroAlphaPixels'] for x in details.values()),'zeroThresholdInk':[c for c,x in details.items() if not x['inkPixels']]})
  feature=[]
  for tag in ('tnum','pnum','zero','kern'):
   if tag in data['features']['GPOS']+data['features']['GSUB']:
    a=probe(SAMPLES['digits'],features=tag+'=1');b=probe(SAMPLES['digits'],features=tag+'=0');feature.append({'tag':tag,'on':a,'off':b,'changesRun':a['glyphRunSHA256']!=b['glyphRunSHA256']})
 data['technoWitness']={'probes':probes,'nominalDigitAdvances':digits,'mappedDigitsEqualWidth':len(digits)==10 and len(set(digits.values()))==1,'asciiMapped':len(ascii_adv),'asciiDistinctAdvances':len(set(ascii_adv.values())),'caseDigitPairs':confusions,'axisProbes':axes,'combinedPresets':presets,'featureToggles':feature,'raster':raster,'scope':'Default-coordinate exact-face HarfBuzz LTR and FreeType individual grayscale glyph masks; partial-alpha counts depend on ppem, hinting and glyph extent. No general pixel alignment, semantic equivalence, physical device, native/export or runtime admission claim.'}
 return data
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
