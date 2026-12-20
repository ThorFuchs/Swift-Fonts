#!/usr/bin/env python3
"""W22 exact source, cmap, outline, shaping and visible Classic specimen.
Requires fontTools, Pillow and HarfBuzz CLI; never installs or edits a font.
"""
import argparse, hashlib, json, subprocess, unicodedata, xml.etree.ElementTree as ET
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
import fontTools
from PIL import Image, ImageDraw, ImageFont, features
import PIL
from verify_unicode_ornaments import ASSETS, SOURCE, EXPECTED, verify_classic

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def outline(font,cp):
    g=font.getBestCmap()[cp];gs=font.getGlyphSet()
    pen=SVGPathPen(gs);gs[g].draw(TransformPen(pen,(1,0,0,-1,0,0)))
    bounds=BoundsPen(gs);gs[g].draw(bounds)
    return pen.getCommands(),list(bounds.bounds),font["hmtx"][g]
def shape(path,txt):
    return json.loads(subprocess.check_output(["hb-shape","--shapers=ot","--verify","--output-format=json","--no-glyph-names","--direction=ltr","--script=Zyyy","--language=und",str(path),txt],text=True))
def mask(f,cp):
    c=chr(cp);m=f.getmask(c,mode="L")
    return (m.size,bytes(m),f.getbbox(c),f.getlength(c))
def inspect(root):
    verify_classic(root)
    asset=root/ASSETS; source=root/SOURCE; derived=asset/"fonts/OrnamentsClassic-Regular.ttf"
    reg=json.loads((asset/"ornaments.json").read_text())
    fam=next(f for f in reg["families"] if f["id"]=="ornaments.classic")
    rows=[r for r in reg["ornaments"] if r["familyID"]==fam["id"]]
    result=[]
    sizes=(16,32,96)
    pfonts=[(ImageFont.truetype(str(source),s,layout_engine=ImageFont.Layout.BASIC),ImageFont.truetype(str(derived),s,layout_engine=ImageFont.Layout.BASIC)) for s in sizes]
    with TTFont(source,checkChecksums=2) as src, TTFont(derived,checkChecksums=2) as dst:
        assert set(dst.getBestCmap())==EXPECTED
        assert src["head"].unitsPerEm==dst["head"].unitsPerEm==1000
        assert src["OS/2"].fsType==dst["OS/2"].fsType==0
        assert src["name"].getDebugName(0)==dst["name"].getDebugName(0) and dst["name"].getDebugName(6)==fam["postScriptName"]
        assert not any(t in dst for t in ("GSUB","GPOS","GDEF"))
        for t in dst["cmap"].tables:
            assert t.isUnicode() and set(t.cmap)<=EXPECTED and all(g!=".notdef" for g in t.cmap.values())
        ascii_run=shape(derived,''.join(chr(c) for c in range(33,127)))
        assert len(ascii_run)==94 and all(g["g"]==0 for g in ascii_run)
        pua_run=shape(derived,"\uE0F5\uEF90\U000F0000\U00100000")
        assert len(pua_run)==4 and all(g["g"]==0 for g in pua_run)
        for row in rows:
            cp=row["codepoint"];a=outline(src,cp);b=outline(dst,cp)
            assert a==b,(row["id"],a,b)
            path,bounds,m=a
            assert row["sourceGlyph"]==src.getBestCmap()[cp]
            assert bounds==row["metrics"]["boundsYUp"] and list(m)==[row["metrics"]["advanceWidth"],row["metrics"]["leftSideBearing"]]
            svg=ET.parse(asset/row["vector"]).getroot()
            assert svg[0].attrib["d"]==path and path
            assert row["label"].casefold()==unicodedata.name(chr(cp)).casefold(),row
            gs=shape(source,chr(cp));gd=shape(derived,chr(cp))
            assert len(gs)==len(gd)==1 and gs[0]["g"]==src.getGlyphID(src.getBestCmap()[cp]) and gd[0]["g"]==dst.getGlyphID(dst.getBestCmap()[cp])
            assert gs[0]["g"]>0 and gd[0]["g"]>0
            assert all(gs[0][k]==gd[0][k] for k in ("ax","ay","dx","dy"))
            raster=[]
            for size,(fs,fd) in zip(sizes,pfonts):
                ms,md=mask(fs,cp),mask(fd,cp);assert any(md[1]),(row["id"],size)
                raster.append({"px":size,"nonempty":True,"exactDefaultRaster":ms==md})
            result.append({"id":row["id"],"scalar":row["scalar"],"unicodeName":unicodedata.name(chr(cp)),
              "sourceGlyphID":gs[0]["g"],"derivedGlyphID":gd[0]["g"],"advance":gd[0]["ax"],"bounds":bounds,
              "outlineMetricsSVGExact":True,"singleGlyphNoFallback":True,"raster":raster})
        cmap=[{"platform":t.platformID,"encoding":t.platEncID,"format":t.format,"mappedScalars":len(t.cmap)} for t in dst["cmap"].tables]
    return {"schemaVersion":1,"wave":"Q22","status":"PASS_SOURCE_SHAPING_VECTOR_REFERENCE","family":"ornaments.classic",
       "sourceSHA256":sha(source),"derivedSHA256":sha(derived),"unicodeDataVersion":unicodedata.unidata_version,
       "fontTools":fontTools.__version__,"pillow":PIL.__version__,"freeType":features.version_module("freetype2"),
       "harfBuzz":subprocess.check_output(["hb-shape","--version"],text=True).splitlines()[0],
       "counts":{"unicodeScalars":len(rows),"bmp":sum(r["codepoint"]<=0xffff for r in rows),"supplementary":sum(r["codepoint"]>0xffff for r in rows),"ascii":0,"pua":0,"defaultPicker":sum(r["defaultPicker"] for r in rows),"advancedOnly":sum(not r["defaultPicker"] for r in rows),"outlineMetricsSVGExact":len(result),"singleGlyphNoFallback":len(result),"nonemptyRaster":len(result)*len(sizes),"exactDefaultRaster":sum(q["exactDefaultRaster"] for r in result for q in r["raster"]),"asciiMissingGlyphs":len(ascii_run),"puaProbeMissingGlyphs":len(pua_run)},
       "cmapSubtables":cmap,"rasterSizesPx":list(sizes),"ornaments":result,
       "limitations":"Sampled exact source and derived asset reference; no general symbol or text fallback. No product embedding/accessibility/export qualification."}

def specimen(root,out,label):
    p=root/ASSETS;reg=json.loads((p/"ornaments.json").read_text())
    rows=[r for r in reg["ornaments"] if r["familyID"]=="ornaments.classic"]
    regular=[r for r in rows if r["defaultPicker"]];advanced=[r for r in rows if not r["defaultPicker"]]
    glyph=ImageFont.truetype(str(p/"fonts/OrnamentsClassic-Regular.ttf"),73,layout_engine=ImageFont.Layout.BASIC)
    smaller=ImageFont.truetype(str(p/"fonts/OrnamentsClassic-Regular.ttf"),46,layout_engine=ImageFont.Layout.BASIC)
    title=ImageFont.truetype(label,46);sub=ImageFont.truetype(label,23);section=ImageFont.truetype(label,27);small=ImageFont.truetype(label,18)
    width=1440; margin=40;cols=9;cell=(width-2*margin)//cols;ch=124
    height=174+65+((len(regular)+cols-1)//cols)*ch+65+((len(advanced)+cols-1)//cols)*ch+65
    sheet=Image.new("RGB",(width,height),"#f6f2e9");d=ImageDraw.Draw(sheet)
    ink="#253e39";accent="#796b48"
    d.text((margin,25),"Ornaments Classic",font=title,fill=ink)
    d.text((margin,88),"63 semantic Unicode glyphs  ·  Noto Sans Symbols 2 v2.008  ·  exact R0 derived font",font=sub,fill=accent)
    # A quiet ornament line constructed from the existing mapped glyphs.
    for i,cp in enumerate([0x1f65a,0x2767,0x2766,0x2767,0x1f658]):
        x=width//2+(i-2)*56;c=chr(cp);b=smaller.getbbox(c)
        d.text((x-(b[2]+b[0])/2,135-(b[3]+b[1])/2),c,font=smaller,fill=ink)
    y=174
    for heading,items in [("Default ornament picker — 43",regular),("Extended Unicode inventory — 20",advanced)]:
        d.line((margin,y,width-margin,y),fill="#cabfa9",width=2)
        d.text((margin,y+18),heading,font=section,fill=ink);y+=65
        for i,r in enumerate(items):
            x=margin+(i%cols)*cell;yy=y+(i//cols)*ch
            d.rounded_rectangle((x+3,yy+3,x+cell-3,yy+ch-3),radius=8,fill="#fffdf8",outline="#ded7c9",width=1)
            c=chr(r["codepoint"]);g=glyph;b=g.getbbox(c)
            ratio=min(1,(cell-24)/max(1,b[2]-b[0]),72/max(1,b[3]-b[1]))
            if ratio<1:
                g=ImageFont.truetype(str(p/"fonts/OrnamentsClassic-Regular.ttf"),max(1,int(73*ratio)),layout_engine=ImageFont.Layout.BASIC)
                b=g.getbbox(c)
            d.text((x+cell/2-(b[2]+b[0])/2,yy+43-(b[3]+b[1])/2),c,font=g,fill=ink)
            d.text((x+cell/2,yy+93),r["scalar"],font=small,fill=accent,anchor="mm")
        y+=((len(items)+cols-1)//cols)*ch
    d.text((margin,y+22),"No ASCII or PUA mappings  ·  no fallback  ·  oversized glyphs fitted to cells",font=small,fill=accent)
    out.parent.mkdir(parents=True,exist_ok=True);sheet.save(out)

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]);a.add_argument("--output",type=Path,required=True);a.add_argument("--specimen",type=Path);a.add_argument("--label-font");o=a.parse_args()
    report=inspect(o.root.resolve());o.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    if o.specimen:specimen(o.root.resolve(),o.specimen,o.label_font)
    print("Q22",report["counts"])
