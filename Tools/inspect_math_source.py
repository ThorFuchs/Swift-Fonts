#!/usr/bin/env python3
"""Read exact OpenType-MATH structure and inspect all referenced glyph/assembly records.

Nominal mappings, count/shape checks and a variant-selection witness are not a
full assembly solver, math-kern evaluator, or Swift/native layout admission.
"""
import json,sys
from fontTools.ttLib import TTFont
from inspect_font_source import inspect
from inspect_script_source import shape,metrics
BLOCKS={'mathematical_operators':(0x2200,0x22ff),'supplemental_operators':(0x2a00,0x2aff),'math_alphanumeric_symbols':(0x1d400,0x1d7ff),'misc_math_a':(0x27c0,0x27ef),'misc_math_b':(0x2980,0x29ff),'arrows':(0x2190,0x21ff),'supplemental_arrows_a':(0x27f0,0x27ff),'supplemental_arrows_b':(0x2900,0x297f)}
SAMPLES={'operators':'∑∫∬∭∮∯∰∏∐√∛∜∂∇∞∠∥⊕⊗⟨⟩⟦⟧⋈⋯⇌⟶⟹','relations':'=≠≤≥≈≡∈∉⊂⊆⊃⊇∪∩∀∃¬⇒⇔','styled':'𝑥𝑦𝛼𝛽𝒙𝒚𝓐𝕒ℝℤℕ𝔤𝖺𝘢𝙰𝟘𝟙','greek':'αβγδεθλμπσφωΓΔΘΛΠΣΦΩ','accent':'x̂ ỹ Ā','arrows':'←→↔⇐⇒⇔⟵⟶⟷⟹','delimiters':'()[]{}|‖⌈⌉⌊⌋⟨⟩⟦⟧','invisible':'\u2061\u2062\u2063\u2064'}
STRETCH={'vertical':'([{‖|⌈⌊⟨⟦√∑∏∫∬∭∮','horizontal':'←→↔⇐⇒⇔⟵⟶⟷⟹¯̂̃̅⏞⏟'}
CORNERS=('TopRightMathKern','TopLeftMathKern','BottomRightMathKern','BottomLeftMathKern')
def val(x):return x.Value if hasattr(x,'Value') else x
def cov(x,n):return getattr(x,n).glyphs if x and getattr(x,n,None) else []
def run(path):
 data=inspect(path)
 with TTFont(path) as f:
  assert 'MATH' in f and 'CFF ' in f and 'GSUB' in f, path
  t=f['MATH'].table;m=t.MathVariants;g=t.MathGlyphInfo;cm={c:z for c,z in (f.getBestCmap() or {}).items() if z!='.notdef'}
  order=set(f.getGlyphOrder());up=data['unitsPerEm'];h=f['hhea'];hhea={'ascent':h.ascent,'descent':h.descent}
  constants={k:val(v) for k,v in vars(t.MathConstants).items()};assert len(constants)==56 and all(isinstance(v,int) for v in constants.values())
  assert t.Version==0x10000 and m.MinConnectorOverlap>=0
  stats={};witness={};issues=[]
  for key,pre in [('vertical','Vert'),('horizontal','Horiz')]:
   coverage=cov(m,pre+'GlyphCoverage');construct=getattr(m,pre+'GlyphConstruction') or []
   assert len(coverage)==len(construct)==getattr(m,pre+'GlyphCount') and set(coverage)<=order and len(set(coverage))==len(coverage)
   asm_count=extenders=variant_count=0;selected={};rows={}
   for base,c in zip(coverage,construct):
    vs=c.MathGlyphVariantRecord or [];assert len(vs)==c.VariantCount
    var=[{'glyph':v.VariantGlyph,'advance':v.AdvanceMeasurement} for v in vs];assert all(x['glyph'] in order and x['advance']>=0 for x in var)
    if any(a['advance']>b['advance'] for a,b in zip(var,var[1:])):issues.append({'orientation':key,'base':base,'finding':'VARIANT_ADVANCE_NONMONOTONIC'})
    variant_count+=len(var)
    asm=c.GlyphAssembly;parts=[]
    if asm:
     asm_count+=1;assert len(asm.PartRecords)==asm.PartCount and asm.PartCount>0
     for r in asm.PartRecords:
      assert r.glyph in order and r.FullAdvance>=0 and r.StartConnectorLength>=0 and r.EndConnectorLength>=0 and r.PartFlags in (0,1)
      if max(r.StartConnectorLength,r.EndConnectorLength)>r.FullAdvance:issues.append({'orientation':key,'base':base,'part':r.glyph,'finding':'CONNECTOR_EXCEEDS_FULL_ADVANCE','fullAdvance':r.FullAdvance,'startConnector':r.StartConnectorLength,'endConnector':r.EndConnectorLength})
      parts.append({'glyph':r.glyph,'fullAdvance':r.FullAdvance,'startConnector':r.StartConnectorLength,'endConnector':r.EndConnectorLength,'extender':bool(r.PartFlags&1)})
     if any(p['extender'] for p in parts):extenders+=1
     if any(min(a['endConnector'],b['startConnector'])<m.MinConnectorOverlap for a,b in zip(parts,parts[1:])):issues.append({'orientation':key,'base':base,'finding':'ADJACENT_CONNECTOR_BELOW_MIN_OVERLAP'})
    rows[base]={'variantRecords':var,'assembly':{'italicCorrection':val(asm.ItalicsCorrection),'parts':parts} if asm else None}
   for ch in STRETCH[key]:
    base=cm.get(ord(ch));r=rows.get(base)
    if not r:selected[ch]={'baseGlyph':base,'hasConstruction':False};continue
    targets=[]
    for em in (1.5,2.5,4):
     target=round(up*em);v=next((x for x in r['variantRecords'] if x['advance']>=target),None)
     targets.append({'targetFontUnits':target,'firstAdequateVariant':v,'assemblyAvailableIfNoVariant':bool(not v and r['assembly'])})
    selected[ch]={'baseGlyph':base,'hasConstruction':True,**r,'sampledVariantSelections':targets}
   stats[key]={'bases':len(coverage),'variantRecords':variant_count,'assemblies':asm_count,'assembliesWithExtender':extenders}
   witness[key]=selected
  for x,cn,count,array in [(g.MathItalicsCorrectionInfo,'Coverage','ItalicsCorrectionCount','ItalicsCorrection'),(g.MathTopAccentAttachment,'TopAccentCoverage','TopAccentAttachmentCount','TopAccentAttachment')]:
   if x:assert len(cov(x,cn))==getattr(x,count)==len(getattr(x,array)) and set(cov(x,cn))<=order
  ext=cov(g,'ExtendedShapeCoverage');assert set(ext)<=order
  ki=g.MathKernInfo;kc=cov(ki,'MathKernCoverage');kerncorner={k:0 for k in CORNERS};kernrows=0
  if ki:
   assert len(kc)==ki.MathKernCount==len(ki.MathKernInfoRecords) and set(kc)<=order
   for base,record in zip(kc,ki.MathKernInfoRecords):
    for k in CORNERS:
     r=getattr(record,k,None)
     if not r:continue
     kerncorner[k]+=1;heights=[val(i) for i in r.CorrectionHeight];values=[val(i) for i in r.KernValue];assert len(heights)==r.HeightCount and len(values)==r.HeightCount+1
     if any(a>=b for a,b in zip(heights,heights[1:])):issues.append({'base':base,'corner':k,'finding':'KERN_HEIGHT_NOT_STRICTLY_INCREASING'})
     kernrows+=len(values)
  probes={}
  for k,s in SAMPLES.items():
   r=shape(path,s,'Latn','en');probes[k]={**metrics(r,hhea,up),'missingNominal':[f'U+{ord(ch):04X}' for ch in dict.fromkeys(s) if ord(ch) not in cm]}
  data['mathWitness']={'mathVersion':hex(t.Version),'constants':constants,'minConnectorOverlap':m.MinConnectorOverlap,'blockCoverage':{n:{'mapped':sum(a<=c<=b for c in cm),'rangeSlots':b-a+1} for n,(a,b) in BLOCKS.items()},'faceRole':'LIMITED_BOLD_COMPANION' if path.name=='LeteSansMath-Bold.otf' else 'FULL_MATH_REGULAR_CANDIDATE','variantCounts':stats,'glyphInfo':{'italicCorrections':len(cov(g.MathItalicsCorrectionInfo,'Coverage')),'topAccents':len(cov(g.MathTopAccentAttachment,'TopAccentCoverage')),'extendedShapes':len(ext),'mathKernCoverage':len(kc),'mathKernCorners':kerncorner,'mathKernValues':kernrows},'stretchWitness':witness,'shapingProbes':probes,'structuralDiagnostics':issues,'scope':'Every construction glyph and assembly part reference checked; math-kern cardinality, constants and coverage verified; diagnostic variant order, connector joins and height order. First adequate discrete variant selection or assembly availability only, not assembled layout or complete math-kern implementation. Raw Unicode block slots include unassigned positions; no fallback or PUA semantic admission.'}
 return data
if __name__=='__main__':
 from pathlib import Path
 print(json.dumps(run(Path(sys.argv[1])),ensure_ascii=False,indent=2))
