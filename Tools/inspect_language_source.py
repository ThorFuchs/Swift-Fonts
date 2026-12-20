#!/usr/bin/env python3
"""Read-only W21 script and regional shaping witnesses; no installed fallback.

Exact HarfBuzz OpenType shaping, isolated script runs, and independent
FriBidi embedding-level/position maps. Not native Swift layout certification.
"""
import json,sys,subprocess,unicodedata
from pathlib import Path
from fontTools.ttLib import TTFont,TTCollection
from fontTools.unicodedata import block
from collections import Counter

RTL={
 "arabic":{"script":"arab","lang":"ar","ranges":{"Arabic":[0x600,0x6ff],"Arabic Supplement":[0x750,0x77f],"Arabic Extended-A":[0x8a0,0x8ff],"Arabic Extended-B":[0x870,0x89f]},
 "samples":[("airport","مطار مسقط الدولي"),("city","الرياض"),("marked","السَّلَامُ عَلَيْكُمْ"),("joining","ببب"),("lam-alef","لا"),("marks","مُحَمَّد"),("arabic-indic-digits","١٢٣٤٥٦٧٨٩٠"),("persian-label","تهران"),("latin-digits","A12 2026")],
 "mixed":[("ltr","Terminal 2 (مطار مسقط الدولي) A12"),("rtl","مطار مسقط الدولي (Gate A12) 2026"),("ltr","Gate A12 \u2067مطار مسقط الدولي\u2069 (2026)")]},
 "hebrew":{"script":"hebr","lang":"he","ranges":{"Hebrew":[0x590,0x5ff],"Alphabetic Presentation Forms":[0xfb1d,0xfb4f]},
 "samples":[("airport","נמל התעופה בן־גוריון"),("city","ירושלים"),("marked","שָׁלוֹם"),("marks","בְּרֵאשִׁית"),("final-letters","ךםןףץ"),("tel-aviv","תל אביב–יפו"),("punctuation","תל־אביב (12)"),("latin-digits","A12 2026")],
 "mixed":[("ltr","Terminal 2 (נמל התעופה בן־גוריון) A12"),("rtl","נמל התעופה בן־גוריון (Gate A12) 2026"),("ltr","Gate A12 \u2067נמל התעופה בן־גוריון\u2069 (2026)")]}
}
CJK={
 "ja":{"label":"東京国際空港","kana":"とうきょう  カタカナ","script":"hani"},
 "ko":{"label":"인천국제공항","kana":"서울  한글","script":"hang"},
 "zh-Hans":{"label":"北京首都国际机场","kana":"汉字简体","script":"hani"},
 "zh-Hant-TW":{"label":"臺灣桃園國際機場","kana":"繁體中文","script":"hani"},
 "zh-Hant-HK":{"label":"香港國際機場","kana":"繁體中文","script":"hani"}
}
# Same logical Han string compared across language-qualified region faces;
# this is an identity witness, not a normative glyph-design grading oracle.
HAN_PROBE="骨直令辺返海門曜"

def shape(path,text,direction,script,lang,index=0,features=None):
    cmd=["hb-shape","--shapers=ot","--verify","--output-format=json","--no-glyph-names",f"--face-index={index}",f"--direction={direction}",f"--script={script}",f"--language={lang}"]
    if features:cmd += [f"--features={features}"]
    raw=subprocess.check_output(cmd+[str(path),text],text=True)
    out=json.loads(raw)
    return {"text":text,"glyphRun":out,"missingGlyphs":sum(r["g"]==0 for r in out),
            "zeroAdvanceMarksWithOffsets":sum(r["ax"]==0 and r["ay"]==0 and (r["dx"]!=0 or r["dy"]!=0) for r in out),
            "totalAdvance":sum(r["ax"] for r in out),"clusters":[r["cl"] for r in out]}

def meta(ft):
    cm={c:g for c,g in ft.getBestCmap().items() if g!=".notdef"}
    def features(t):
        return sorted({x.FeatureTag for x in ft[t].table.FeatureList.FeatureRecord}) if t in ft and ft[t].table.FeatureList else []
    return {"family":ft["name"].getBestFamilyName(),"style":ft["name"].getBestSubFamilyName(),
            "postScriptName":ft["name"].getDebugName(6),"versionName":ft["name"].getDebugName(5),
            "fsType":ft["OS/2"].fsType,"weightClass":ft["OS/2"].usWeightClass,
            "unitsPerEm":ft["head"].unitsPerEm,"glyphCount":ft["maxp"].numGlyphs,
            "cmapMappedScalars":len(cm),"unicodeBlockMappedScalars":dict(sorted(Counter(block(c) for c in cm).items())),
            "features":{"GSUB":features("GSUB"),"GPOS":features("GPOS")},
            "tables":sorted(k for k in ft.keys() if k!="GlyphOrder")}
def bidi(text,direction):
    lines=subprocess.check_output(["fribidi","--"+direction,"--novisual","--basedir","--ltov","--vtol","--levels","--nopad","--nobreak"],input=text+"\n",text=True).splitlines()
    assert len(lines)==4,lines
    ltv,vtl,levels=([int(i) for i in line.split()] for line in lines[1:])
    n=len(text)
    assert len(ltv)==len(vtl)==len(levels)==n and sorted(ltv)==sorted(vtl)==list(range(n))
    assert all(vtl[ltv[i]]==i for i in range(n)) and any(x%2 for x in levels) and any(x%2==0 for x in levels)
    # Each ASCII token is ordered internally LTR, even inside RTL paragraph.
    tokens={}
    for token in ("A12","2026","Terminal","Gate"):
        if token in text:
            i=text.index(token); positions=ltv[i:i+len(token)]
            tokens[token]=positions
            assert positions==list(range(positions[0],positions[0]+len(token))), (text,token,positions)
    return {"logicalText":text,"baseDirection":lines[0].split(": ")[-1],"logicalToVisual":ltv,"visualToLogical":vtl,"embeddingLevels":levels,"latinTokenVisualPositions":tokens}
def rtl(path,kind):
    spec=RTL[kind]; result={}
    with TTFont(path,lazy=False) as ft:
        result=meta(ft); cm=ft.getBestCmap()
        result["scriptRangeSlots"]={k:{"mapped":sum(a<=c<=b for c in cm),"rangeSlots":b-a+1} for k,(a,b) in spec["ranges"].items()}
        samples=[]
        for key,text in spec["samples"]:
            direction="ltr" if key=="latin-digits" else "rtl"
            script="latn" if key=="latin-digits" else spec["script"]
            s=shape(path,text,direction,script,spec["lang"]);s["id"]=key
            s["missingNominalCmapScalars"]=[f"U+{ord(c):04X}" for c in dict.fromkeys(text) if ord(c) not in cm];samples.append(s)
        result["scriptWitness"]={"language":spec["lang"],"direction":"rtl","samples":samples,
             "passedNoNotdefSamples":sum(s["missingGlyphs"]==0 for s in samples),"sampleCount":len(samples),
             "bidi":[bidi(t,d) for d,t in spec["mixed"]]}
        if kind=="arabic":
            enabled=next(s for s in samples if s["id"]=="joining")
            disabled=shape(path,"ببب","rtl","arab","ar",features="-init,-medi,-fina,-rlig,-liga,-calt")
            eg=[g["g"] for g in enabled["glyphRun"]]; dg=[g["g"] for g in disabled["glyphRun"]]
            assert len(set(eg))==3 and len(set(dg))==1 and eg!=dg,(eg,dg)
            result["scriptWitness"]["joiningControl"]={"enabled":eg,"disabled":dg,
                "lamAlefGlyphCount":len(next(s for s in samples if s["id"]=="lam-alef")["glyphRun"])}
        assert next(s for s in samples if s["id"]=="marked")["zeroAdvanceMarksWithOffsets"]>0
    return result

def region(ps):
    stem=ps.rsplit("-",1)[0]
    standard={"SourceHanSans":"ja","SourceHanSansK":"ko","SourceHanSansSC":"zh-Hans","SourceHanSansTC":"zh-Hant-TW","SourceHanSansHC":"zh-Hant-HK"}
    halfwidth={"SourceHanSansHW":"ja","SourceHanSansHWK":"ko","SourceHanSansHWSC":"zh-Hans","SourceHanSansHWTC":"zh-Hant-TW","SourceHanSansHWHC":"zh-Hant-HK"}
    if stem in standard:return standard[stem],"standard"
    if stem in halfwidth:return halfwidth[stem],"halfwidth"
    raise AssertionError("Unexpected Source Han Sans face: "+ps)

def cjk(path):
    faces=[]
    with TTCollection(path,lazy=True) as coll:
        # Regional glyph IDs are comparable only within this collection's
        # shared CFF table and identical glyph order, never across weights.
        cff_offsets=[ft.reader.tables["CFF "].offset for ft in coll.fonts]
        assert len(set(cff_offsets))==1
        glyph_order=coll.fonts[0].getGlyphOrder()
        assert all(ft.getGlyphOrder()==glyph_order for ft in coll.fonts)
        for i,ft in enumerate(coll.fonts):
            d=meta(ft); lang,role=region(d["postScriptName"])
            assert d["fsType"]==0 and d["unitsPerEm"]==1000
            spec=CJK[lang];samples=[]
            for key,txt,script in [("airport",spec["label"],spec["script"]),("script-label",spec["kana"],"kana" if lang=="ja" else spec["script"]),("same-han-default",HAN_PROBE,"hani"),("ascii-digits","A12 2026","latn")]:
                q=shape(path,txt,"ltr",script,lang,index=i); q["id"]=key;samples.append(q)
            assert all(q["missingGlyphs"]==0 for q in samples),(i,lang,role)
            localizations={l:shape(path,HAN_PROBE,"ltr","hani",l,index=i) for l in CJK}
            assert all(q["missingGlyphs"]==0 for q in localizations.values())
            assert len({tuple(g["g"] for g in q["glyphRun"]) for q in localizations.values()})==5
            widths={c:ft["hmtx"][ft.getBestCmap()[ord(c)]][0] for c in "A1骨"}
            if role=="halfwidth":assert widths=={"A":500,"1":500,"骨":1000},widths
            else:assert widths["A"]!=500 and widths["1"]!=500 and widths["骨"]==1000
            faces.append({"faceIndex":i,"metadata":d,"targetLocale":lang if role=="standard" else None,"regionalLocale":lang,"role":role,
                          "nominalAdvanceUnits":widths,"samples":samples,"loclProbe":localizations})
        assert len(faces)==10 and len({f["metadata"]["postScriptName"] for f in faces})==10
        found={f["targetLocale"] for f in faces if f["targetLocale"]}
        assert found==set(CJK) and {f["regionalLocale"] for f in faces if f["role"]=="halfwidth"}==set(CJK)
        regional_witness={f["targetLocale"]:[g["g"] for g in next(s for s in f["samples"] if s["id"]=="same-han-default")["glyphRun"]] for f in faces if f["targetLocale"]}
        assert len({tuple(v) for v in regional_witness.values()})==5
        differing_positions=[{"scalar":"U+%04X"%ord(c),"character":c,"localeGlyphIDs":{l:v[i] for l,v in regional_witness.items()}} for i,c in enumerate(HAN_PROBE) if len({v[i] for v in regional_witness.values()})>1]
    return {"container":"TTC/OTC","faceCount":len(faces),"faces":faces,
            "targetLocales":sorted(found),"halfwidthFacesRetainedOnly":5,"logicalProbe":HAN_PROBE,
            "sharedCffOffset":cff_offsets[0],"identicalGlyphOrderWithinCollection":True,
            "regionalDefaultGlyphIDs":regional_witness,"differingHanPositions":differing_positions,
            "passedNoNotdefSamples":sum(q["missingGlyphs"]==0 for f in faces for q in f["samples"]),
            "passedNoNotdefLoclProbes":sum(q["missingGlyphs"]==0 for f in faces for q in f["loclProbe"].values())}
if __name__=="__main__":
    path=Path(sys.argv[1]);kind=sys.argv[2];print(json.dumps(cjk(path) if kind=="cjk" else rtl(path,kind),ensure_ascii=False,indent=2))
