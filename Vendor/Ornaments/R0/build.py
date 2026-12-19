#!/usr/bin/env python3
"""Offline deterministic OpenType subset and ornament SVG/registry builder."""
from pathlib import Path
import hashlib, json, unicodedata
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

ROOT = Path(__file__).resolve().parent
REV = "1.000"
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write_json(p, d): p.write_text(json.dumps(d, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
def scalar(cp): return f"U+{cp:04X}"
def nfmt(x): return f"{x:.8f}".rstrip("0").rstrip(".") if isinstance(x,float) else str(x)
def classic_kind(cp):
    if 0x1F650<=cp<=0x1F667 or cp in (0x2619,0x2766,0x2767): return "fleuron"
    if 0x1F668<=cp<=0x1F66B: return "quilt"
    if 0x1F66C<=cp<=0x1F66F: return "rocket"
    if 0x1F670<=cp<=0x1F675: return "ampersand"
    if 0x1F676<=cp<=0x1F67D: return "punctuation"
    if 0x1F67E<=cp<=0x1F67F: return "checker"
    if 0x2744<=cp<=0x2746: return "snowflake"
    if 0x273E<=cp<=0x2741: return "floral"
    return "star"

HIST = [
(0xE270,"floral","Palmette-like floral ornament"),
(0xE27D,"flourish","Small spiral flourish"),
(0xE670,"floral","Symmetrical printer's ornament"),
(0xE67D,"fleuron","Upright leafy sprig"),
(0xE68A,"fleuron","Small upright floral sprig"),
(0xE736,"floral","Four-way floral cross"),
(0xE8B0,"flourish","Curved leaf flourish 1"),
(0xE8B1,"flourish","Curved leaf flourish 2"),
(0xEF90,"floral","Four-petal ornament 1"),
(0xEF91,"floral","Four-petal ornament 2"),
(0xEF92,"floral","Four-petal ornament 3"),
(0xEF93,"floral","Four-petal ornament 4"),
(0xEF94,"tile","Scrollwork tile 1"),
(0xEF95,"tile","Scrollwork tile 2"),
(0xEF96,"tile","Scrollwork tile 3"),
(0xEF97,"tile","Scrollwork tile 4"),
(0xEF98,"tile","Repeating floral tile 1"),
(0xEF99,"tile","Repeating floral tile 2"),
(0xEF9A,"tile","Dense floral tile"),
(0xEF9B,"tile","Foliate ornament 1"),
(0xEF9C,"tile","Foliate ornament 2"),
(0xEF9F,"divider","Oval ornament"),
(0xF011,"floral","Symmetrical vase-like ornament"),
(0xF014,"tile","Dense ornamental panel"),
(0xF018,"tile","Large scrollwork ornament 1"),
(0xF019,"tile","Large scrollwork ornament 2"),
(0xF01B,"divider","Horizontal symmetrical scrollwork"),
(0xF01D,"flourish","Large scroll flourish 1"),
(0xF01E,"flourish","Large scroll flourish 2"),
]
FLOURISH = [
(0xE0F5,"flourish","Fine curling stroke 1"),
(0xE0F6,"flourish","Fine sweeping stroke 2"),
(0xE0F7,"divider","Intersecting symmetrical flourish"),
(0xE0F8,"flourish","Paired horizontal flourish"),
(0xE0F9,"divider","Dotted horizontal flourish"),
(0xE0FA,"flourish","Curling stroke 2"),
(0xE0FB,"flourish","Curling stroke 3"),
(0xE0FC,"flourish","Curling stroke 4"),
(0xE0FD,"flourish","Curling stroke 5"),
(0xE0FE,"flourish","Curling stroke 6"),
(0xE0FF,"flourish","Curling stroke 7"),
]
CLASSIC = [(cp, classic_kind(cp), unicodedata.name(chr(cp)).capitalize())
           for cp in sorted(set(range(0x1F650,0x1F680)) | {0x2619,0x2766,0x2767} | set(range(0x273B,0x2747)))]
SPECS = [
 dict(key="classic",family="Ornaments Classic",ps="OrnamentsClassic-Regular",source="NotoSansSymbols2-Regular.ttf",file="OrnamentsClassic-Regular.ttf",license="Noto-OFL.txt",tag="NotoSansSymbols2-v2.008",url="https://github.com/notofonts/symbols/releases/tag/NotoSansSymbols2-v2.008",digest="3ce38effdb615dd929c8b0f52768dfa2cd21f206e3824bc7df61e4074b41ae52",rows=CLASSIC),
 dict(key="historical",family="Ornaments Historical",ps="OrnamentsHistorical-Regular",source="Junicode-Regular.ttf",file="OrnamentsHistorical-Regular.ttf",license="Junicode-OFL.txt",tag="v2.226",url="https://github.com/psb1558/Junicode-font/releases/tag/v2.226",digest="1cf12039709603afe6aa2ae9d0910c11ed9b2b1bd975b38f04290a42d1821552",rows=HIST),
 dict(key="flourish",family="Ornaments Flourish",ps="OrnamentsFlourish-Regular",source="FoglihtenNo07.otf",file="OrnamentsFlourish-Regular.otf",license="Foglihten-OFL.txt",tag="0.871",url="https://www.dafont.com/foglihtenno07.font",digest="51a7ae0119fc874e425df341f5535ab2a81576176041780a9792e9e28f400302",rows=FLOURISH),
]
def pua(cp): return 0xE000<=cp<=0xF8FF or 0xF0000<=cp<=0xFFFFD or 0x100000<=cp<=0x10FFFD

def rename(f,s):
    nt=f["name"]
    # Preserve source copyright, designer, vendor and license metadata; replace every
    # family/style/identifier name and any old feature/UI names.
    ids={1:s["family"],2:"Regular",3:f"{s['ps']};{REV}",4:s["family"]+" Regular",5:"Version "+REV,6:s["ps"],16:s["family"],17:"Regular"}
    nt.names=[n for n in nt.names if n.nameID in (0,8,9,11,12,13,14)]
    for id,val in ids.items():
        nt.setName(val,id,3,1,0x409)
        nt.setName(val,id,1,0,0)
    nt.setName("Curated ornament-only subset. Original outlines retained; see bundled upstream copyright and SIL OFL 1.1.",10,3,1,0x409)
    if "CFF " in f:
        c=f["CFF "].cff
        c.fontNames=[s["ps"]]
        td=c.topDictIndex[0]
        td.FullName=s["family"]+" Regular"
        td.FamilyName=s["family"]
        td.version=REV
        td.Weight="Regular"
    f["head"].fontRevision=float(REV)
    f.recalcTimestamp=False

def path_and_metrics(f, cp):
    glyph=f.getBestCmap()[cp]
    gs=f.getGlyphSet()
    pen=SVGPathPen(gs)
    gs[glyph].draw(TransformPen(pen,(1,0,0,-1,0,0)))
    b=BoundsPen(gs)
    gs[glyph].draw(b)
    if b.bounds is None: raise ValueError(f"Empty glyph: {scalar(cp)}")
    x0,y0,x1,y1=b.bounds
    path=pen.getCommands()
    return path, tuple(b.bounds), f["hmtx"][glyph]

def ornament_targets(f):
    """Expand ordinary or extension GSUB single/alternate substitutions in ornm."""
    g=f["GSUB"].table; targets=set()
    for rec in g.FeatureList.FeatureRecord:
        if rec.FeatureTag!="ornm":continue
        for i in rec.Feature.LookupListIndex:
            l=g.LookupList.Lookup[i]
            for st in l.SubTable:
                if l.LookupType==7: st=st.ExtSubTable
                for attr in ("alternates","mapping"):
                    for v in getattr(st,attr,{}).values():
                        targets.update([v] if isinstance(v,str) else v)
    return targets

def main():
    (ROOT/"fonts").mkdir(exist_ok=True)
    (ROOT/"vectors").mkdir(exist_ok=True)
    data={"schemaVersion":1,"catalogVersion":"0.1.0","unicodeTarget":"17.0","families":[],"ornaments":[]}
    for s in SPECS:
        src=ROOT/"sources"/s["source"]
        assert sha(src)==s["digest"], f"source digest mismatch: {src}"
        f=TTFont(src,recalcTimestamp=False)
        source_cmap=f.getBestCmap()
        original_version=f["name"].getDebugName(5)
        original_copyright=f["name"].getDebugName(0)
        cps={cp for cp,_,_ in s["rows"]}
        assert cps<=set(source_cmap)
        if s["key"]!="classic":
            assert {source_cmap[cp] for cp in cps}==ornament_targets(f)
            assert all(pua(cp) for cp in cps)
        original={cp:path_and_metrics(f,cp) for cp in cps}
        opts=subset.Options()
        opts.layout_features=[]
        opts.drop_tables=list(set(opts.drop_tables+["GSUB","GPOS","GDEF","DSIG","FFTM"]))
        opts.glyph_names=True
        opts.name_IDs=[0,1,2,3,4,5,6,8,9,11,12,13,14]
        opts.name_languages=["*"]
        opts.name_legacy=True
        opts.recalc_timestamp=False
        sub=subset.Subsetter(options=opts);sub.populate(unicodes=cps);sub.subset(f)
        rename(f,s)
        out=ROOT/"fonts"/s["file"]; f.save(out)
        new=TTFont(out)
        assert set(new.getBestCmap())==cps
        for cp in cps: assert path_and_metrics(new,cp)==original[cp],(s["key"],scalar(cp),"outline or metrics changed")
        family={"id":"ornaments."+s["key"],"displayName":s["family"],"postScriptName":s["ps"],
          "font":"fonts/"+s["file"],"fontSHA256":sha(out),"sourceFont":"sources/"+s["source"],"sourceSHA256":s["digest"],
          "sourceRelease":s["tag"],"sourceVersion":original_version,"sourceURL":s["url"],"sourceCopyright":original_copyright,
          "license":"OFL-1.1","licenseFile":"licenses/"+s["license"],"encoding":"unicode" if s["key"]=="classic" else "privateUse",
          "unitsPerEm":new["head"].unitsPerEm,"count":len(cps)}
        data["families"].append(family)
        for cp,category,label in s["rows"]:
            path,bounds,metrics=original[cp]; x0,y0,x1,y1=bounds; w=x1-x0; h=y1-y0
            identifier=f"ornament.{s['key']}.{cp:04x}"
            # Preserve the source Unicode coordinates / PUA coordinates and exact normalized outline.
            # SVG bounds are tight; inline advance and baseline are independently recorded.
            svg=ROOT/"vectors"/(identifier+".svg")
            viewbox=" ".join(nfmt(x) for x in (x0,-y1,w,h))
            svg.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}"><path fill="currentColor" fill-rule="nonzero" d="{path}"/></svg>\n',encoding="utf-8")
            data["ornaments"].append({"id":identifier,"familyID":family["id"],"scalar":scalar(cp),"codepoint":cp,
              "category":category,"label":label,"standardUnicode":not pua(cp),"defaultPicker":category not in ("rocket","ampersand","punctuation","checker"),
              "sourceGlyph":source_cmap[cp],"vector":"vectors/"+svg.name,"vectorSHA256":sha(svg),
              "metrics":{"unitsPerEm":new["head"].unitsPerEm,"advanceWidth":metrics[0],"leftSideBearing":metrics[1],"boundsYUp":list(bounds)}})
    write_json(ROOT/"ornaments.json",data)
    print("Built",len(data["families"]),"families with",len(data["ornaments"]),"ornaments")
if __name__=="__main__":main()
