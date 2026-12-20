#!/usr/bin/env python3
"""Exact-file, default-coordinate and selected one-axis display typography witnesses."""
import json,sys,statistics
from fontTools.ttLib import TTFont
from inspect_font_source import inspect
from inspect_script_source import shape,metrics
SAMPLES={
 'head_caps':('THE ART OF TYPOGRAPHY 2026','Latn','en'),
 'head_mixed':('The Art of Typography 2026','Latn','en'),
 'german':('München – Straße, Maß & Größe 2026!','Latn','de'),
 'case_digits':('Aa Bb Ee Ii Ll Oo 0O 1lI 2345','Latn','en'),
 'punctuation':('#%&()[]{} / \\ ~ € £ ¥ ẞ Ä Ö Ü','Latn','de'),
 'combining':('A\u0308 a\u0308 e\u0301 n\u0303 u\u0308','Latn','de'),
 'greek':('ΑΘΗΝΑ · Καλημέρα κόσμε 2026!', 'Grek','el'),
}
def run(path):
 data=inspect(path)
 with TTFont(path) as f:
  cm=f.getBestCmap(); h=f['hhea']; hhea={'ascent':h.ascent,'descent':h.descent}; up=data['unitsPerEm']
  def sample(text,script,lang,features=None,coordinates=None):
   return {**metrics(shape(path,text,script,lang,features,coordinates),hhea,up),
      'nominalMissingScalars':[f'U+{ord(c):04X}' for c in dict.fromkeys(text) if ord(c) not in cm]}
  probes={k:sample(*args) for k,args in SAMPLES.items()}
  upp=[];low=[];pairs=[]
  for a in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
   b=a.lower();u=sample(a,'Latn','en');l=sample(b,'Latn','en');ub=u['inkBoundsFontUnits'];lb=l['inkBoundsFontUnits']
   if ub and lb and u['gid0Count']==l['gid0Count']==0:
    uh=ub[3]-ub[1];lh=lb[3]-lb[1]
    if uh>0:upp.append(uh);low.append(lh);pairs.append({'upper':a,'lower':b,'nominalGlyphEqual':cm.get(ord(a))==cm.get(ord(b)),'inkHeightRatio':round(lh/uh,5),'runEqual':u['glyphRunSHA256']==l['glyphRunSHA256']})
  axes=[]
  for axis in data['axes']:
   tag=axis['tag']
   for val in sorted({axis['minimum'],axis['default'],axis['maximum']}):
    axes.append({'axis':tag,'coordinate':val,'headCaps':sample(*SAMPLES['head_caps'],coordinates={tag:val}),'headMixed':sample(*SAMPLES['head_mixed'],coordinates={tag:val})})
  feature=[]
  for tag in sorted(set(data['features']['GSUB']+data['features']['GPOS'])&{'kern','liga','dlig','smcp','c2sc','case','lnum','onum','tnum','pnum'}):
   key='head_mixed' if tag in {'kern','liga','dlig','smcp','c2sc','case'} else 'case_digits'
   on=sample(*SAMPLES[key],features=tag+'=1');off=sample(*SAMPLES[key],features=tag+'=0')
   feature.append({'tag':tag,'sample':key,'on':on,'off':off,'changesRun':on['glyphRunSHA256']!=off['glyphRunSHA256']})
  widths={k:round(p['advance']/up,5) for k,p in probes.items()}
 data['displayWitness']={'probes':probes,'advanceInEms':widths,'case':{'mappedPairs':len(pairs),'identicalNominalPairs':sum(p['nominalGlyphEqual'] for p in pairs),'identicalShapedPairs':sum(p['runEqual'] for p in pairs),'medianLowerUpperInkHeightRatio':round(statistics.median(p['inkHeightRatio'] for p in pairs),5) if pairs else None,'pairs':pairs},'axisProbes':axes,'featureToggles':feature,'scope':'Sampled nominal cmap, exact-font LTR OpenType default/one-axis extrema. Ink-height ratios indicate case style, not semantic proof. Advances not fixed-width or kerning guarantees. No native/export or final typography admission.'}
 return data
if __name__=='__main__':print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
