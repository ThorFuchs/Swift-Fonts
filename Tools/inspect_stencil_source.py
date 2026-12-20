#!/usr/bin/env python3
"""Stencil source witness: exact-face cmap, OpenType shaping, sampled raster topology.

Raster component counts are a size/threshold-dependent diagnostic rather than
proof of physical stencil cuttability or universal bridge clearance.
"""
import json,sys,itertools
from collections import deque
from PIL import Image,ImageFont
import PIL
from fontTools.ttLib import TTFont
from inspect_font_source import inspect
from inspect_script_source import shape,metrics
SAMPLES={
 'head_caps':('STENCIL / LABEL 2026','Latn','en'),
 'head_mixed':('Stencil / Label 2026','Latn','en'),
 'german':('München – Straße, Maß & Größe 2026!','Latn','de'),
 'case_digits':('Aa Bb Ee Ii Ll Oo 0O 1lI 2345','Latn','en'),
 'counter_diagnostic':('ABDPQRO 0689 abdpqro','Latn','en'),
 'punctuation':('#%&()[]{} / \\ ~ € £ ¥ ẞ Ä Ö Ü','Latn','de'),
 'combining':('A\u0308 a\u0308 e\u0301 n\u0303 u\u0308','Latn','de'),
 'greek':('ΑΘΗΝΑ · Καλημέρα κόσμε 2026!', 'Grek','el'),
}
COUNTERS='ABDO PQR0689abdo pqr'.replace(' ','')
SIZES=(16,32,64)
def component_counts(mask):
 """4-connected ink and background at alpha >=128; padded exterior."""
 w,h=mask.size;e=Image.new('L',(w+4,h+4),0);e.paste(Image.frombytes('L',(w,h),bytes(mask)),(2,2))
 w,h=e.size;buf=[v>=128 for v in e.tobytes()];seen=set()
 def components(is_ink):
  seen=set();sizes=[];enclosed=[]
  for i,v in enumerate(buf):
   if v!=is_ink or i in seen:continue
   todo=[i];seen.add(i);n=0;edge=False
   for j in todo:
    x,y=j%w,j//w;n+=1;edge|=x==0 or x==w-1 or y==0 or y==h-1
    for k in (j-1 if x else -1,j+1 if x<w-1 else -1,j-w if y else -1,j+w if y<h-1 else -1):
     if k>=0 and k not in seen and buf[k]==is_ink:seen.add(k);todo.append(k)
   sizes.append(n)
   if not edge:enclosed.append(n)
  return sizes,enclosed
 ink,_=components(True);_,holes=components(False)
 return {'inkPixels':sum(ink),'inkComponents':len(ink),'enclosedBackgroundComponents':len(holes),'enclosedBackgroundPixels':sum(holes)}
def run(path):
 data=inspect(path)
 with TTFont(path) as f:
  cm=f.getBestCmap(); h=f['hhea']; hhea={'ascent':h.ascent,'descent':h.descent};up=data['unitsPerEm']
  def sample(text,script,lang,features=None,coordinates=None):
   return {**metrics(shape(path,text,script,lang,features,coordinates),hhea,up),
      'nominalMissingScalars':[f'U+{ord(c):04X}' for c in dict.fromkeys(text) if ord(c) not in cm]}
  probes={k:sample(*args) for k,args in SAMPLES.items()}
  # Distinct glyph ids and rendered glyph run digests are not proof of optical distinguishability.
  confusions={}
  for a,b in [('O','0'),('I','1'),('l','1'),('B','8'),('S','5'),('Z','2')]:
   aa=sample(a,'Latn','en');bb=sample(b,'Latn','en')
   confusions[a+'/'+b]={'nominalDistinct':cm.get(ord(a))!=cm.get(ord(b)) if ord(a) in cm and ord(b) in cm else None,'shapedRunDistinct':aa['glyphRunSHA256']!=bb['glyphRunSHA256'],'bothMapped':aa['gid0Count']==bb['gid0Count']==0}
  axes=[];axis_ranges=[(a['tag'],sorted({a['minimum'],a['maximum']})) for a in data['axes']]
  for axis in data['axes']:
   for coord in sorted({axis['minimum'],axis['default'],axis['maximum']}):
    c={axis['tag']:coord};axes.append({'kind':'oneAxis','coordinates':c,'headCaps':sample(*SAMPLES['head_caps'],coordinates=c),'counterDiagnostic':sample(*SAMPLES['counter_diagnostic'],coordinates=c)})
  if len(axis_ranges)>1:
   for values in itertools.product(*(r for _,r in axis_ranges)):
    c=dict(zip((t for t,_ in axis_ranges),values));axes.append({'kind':'corner','coordinates':c,'headCaps':sample(*SAMPLES['head_caps'],coordinates=c),'counterDiagnostic':sample(*SAMPLES['counter_diagnostic'],coordinates=c)})
   c={'wght':400,'opsz':18}
   if set(c)=={a['tag'] for a in data['axes']}:
    axes.append({'kind':'explicitReviewPreset','coordinates':c,'headCaps':sample(*SAMPLES['head_caps'],coordinates=c),'counterDiagnostic':sample(*SAMPLES['counter_diagnostic'],coordinates=c)})
  def raster_witness(coordinates=None):
   raster=[]
   for size in SIZES:
    font=ImageFont.truetype(str(path),size)
    if coordinates:
     font.set_variation_by_axes([coordinates.get(a['tag'],a['default']) for a in data['axes']])
    # Pillow loads exact face at explicit or default variable coordinates; no fallback.
    details={}
    for ch in COUNTERS:
     if ord(ch) in cm:
      mask=font.getmask(ch,mode='L')
      if mask.size[0] and mask.size[1]:details[ch]=component_counts(mask)
    raster.append({'sizePx':size,'glyphs':details,'glyphsWithEnclosedBackground':[ch for ch,v in details.items() if v['enclosedBackgroundComponents']>0],'glyphsWithZeroThresholdInk':[ch for ch,v in details.items() if v['inkPixels']==0]})
   return raster
  raster=raster_witness()
  presets=[]
  if {a['tag'] for a in data['axes']}=={'wght','opsz'}:
   for c in ({'wght':400,'opsz':18},{'wght':900,'opsz':72}):
    presets.append({'coordinates':c,'rasterTopology':raster_witness(c)})
 data['stencilWitness']={'probes':probes,'confusions':confusions,'axisProbes':axes,'rasterTopology':raster,'rasterPresets':presets,'rasterTool':'Pillow '+PIL.__version__+' FreeType individual glyph masks (default or explicitly recorded variation coordinates), 4-connected components, alpha threshold 128, exterior padded by 2px','scope':'Nominal cmap and exact-font sampled shaping/raster topology only. Enclosed background is a diagnostic of sampled raster topology, not proof of physical stencil bridges, design intent, visual legibility, native/export parity, or final admission.'}
 return data
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
