#!/usr/bin/env python3
"""W23 source/derived PUA provenance, GSUB, exact outline, shaping and raster witnesses."""
import argparse,ctypes.util,importlib.util,json,subprocess,xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import patch
from fontTools.ttLib import TTFont
from PIL import Image,ImageDraw,ImageFont,features
import fontTools,PIL
from verify_pua_ornaments import ASSETS,CONFIG,CLASSIC,source_path,verify_pua
from inspect_unicode_ornaments import outline,sha,mask

def shape(path,txt,feature=None,script="Zyyy"):
    cmd=["hb-shape","--shapers=ot","--verify","--output-format=json","--no-glyph-names","--direction=ltr","--script="+script,"--language=und"]
    if feature:cmd.append("--features="+feature)
    return json.loads(subprocess.check_output([*cmd,str(path),txt],text=True))

def raster_module(root,library):
    # Reuse the unchanged original R0 unhinted FreeType ABI witness. The
    # optional override is scoped to import for Homebrew's dylib discovery;
    # neither installed fonts nor the R0 source code are changed.
    path=root/"Vendor/Ornaments/R0/freetype_unhinted.py"
    spec=importlib.util.spec_from_file_location("r0_freetype_unhinted",path);m=importlib.util.module_from_spec(spec)
    if library:
        assert Path(library).is_file()
        original=ctypes.util.find_library
        with patch("ctypes.util.find_library",side_effect=lambda n:str(library) if n=="freetype" else original(n)):spec.loader.exec_module(m)
    else:spec.loader.exec_module(m)
    return m

def ornament_targets(font):
    g=font["GSUB"].table;targets=set();mappings=[]
    for rec in g.FeatureList.FeatureRecord:
        if rec.FeatureTag!="ornm":continue
        for i in rec.Feature.LookupListIndex:
            lookup=g.LookupList.Lookup[i]
            for st in lookup.SubTable:
                if lookup.LookupType==7:st=st.ExtSubTable
                for attr in ("alternates","mapping"):
                    for base,values in getattr(st,attr,{}).items():
                        vals=values if isinstance(values,list) else [values];targets.update(vals)
                        mappings.append({"lookup":i,"baseGlyph":base,"ornamentGlyphs":vals})
    return targets,mappings

def inspect(root,library):
    verify_pua(root);ft=raster_module(root,library);asset=root/ASSETS
    reg=json.loads((asset/"ornaments.json").read_text());sizes=(16,32,96);all_results=[]
    for fid,c in CONFIG.items():
        srcpath=root/source_path(c);dstpath=asset/"fonts"/c["font"]
        rows=[r for r in reg["ornaments"] if r["familyID"]==fid];cps=c["scalars"]
        other=set.union(*(v["scalars"] for k,v in CONFIG.items() if k!=fid))
        result=[]
        pfonts=[(ImageFont.truetype(str(srcpath),s,layout_engine=ImageFont.Layout.BASIC),ImageFont.truetype(str(dstpath),s,layout_engine=ImageFont.Layout.BASIC)) for s in sizes]
        rs,rd=ft.Raster(srcpath),ft.Raster(dstpath)
        try:
            with TTFont(srcpath,checkChecksums=2) as src, TTFont(dstpath,checkChecksums=2) as dst:
                targets,source_mappings=ornament_targets(src)
                assert targets=={src.getBestCmap()[cp] for cp in cps},fid
                assert len(targets)==len(rows)
                assert set(dst.getBestCmap())==cps and all(0xe000<=cp<=0xf8ff for cp in dst.getBestCmap())
                assert src["head"].unitsPerEm==dst["head"].unitsPerEm==1000
                assert src["OS/2"].fsType==dst["OS/2"].fsType==0
                assert src["name"].getDebugName(0)==dst["name"].getDebugName(0) and dst["name"].getDebugName(6)==c["ps"]
                assert all(getattr(src["hhea"],k)==getattr(dst["hhea"],k) for k in ("ascent","descent","lineGap"))
                assert not any(t in dst for t in ("GSUB","GPOS","GDEF"))
                if "CFF " in dst:assert dst["CFF "].cff.fontNames==[c["ps"]]
                for t in dst["cmap"].tables:
                    assert t.isUnicode() and set(t.cmap)<=cps and all(g!=".notdef" for g in t.cmap.values())
                # No normal text replacements even on explicit ornm opt-in.
                ascii_run=shape(dstpath,''.join(chr(cp) for cp in range(33,127)),feature="ornm=1",script="latn")
                assert len(ascii_run)==94 and all(g["g"]==0 for g in ascii_run)
                absent=sorted(other|CLASSIC)
                wrong_run=shape(dstpath,''.join(chr(cp) for cp in absent))
                assert len(wrong_run)==len(absent) and all(g["g"]==0 for g in wrong_run)
                for row in rows:
                    cp=row["codepoint"];a=outline(src,cp);b=outline(dst,cp)
                    assert a==b,(row["id"],a,b)
                    path,bounds,m=a
                    assert row["sourceGlyph"]==src.getBestCmap()[cp] and row["sourceGlyph"] in targets
                    assert bounds==row["metrics"]["boundsYUp"] and list(m)==[row["metrics"]["advanceWidth"],row["metrics"]["leftSideBearing"]]
                    svg=ET.parse(asset/row["vector"]).getroot()
                    assert svg[0].attrib["d"]==path and path
                    gs=shape(srcpath,chr(cp));gd=shape(dstpath,chr(cp));enabled=shape(dstpath,chr(cp),"ornm=1")
                    assert len(gs)==len(gd)==1 and gs[0]["g"]==src.getGlyphID(src.getBestCmap()[cp]) and gd[0]["g"]==dst.getGlyphID(dst.getBestCmap()[cp])
                    assert gs[0]["g"]>0 and gd[0]["g"]>0 and gd==enabled
                    assert all(gs[0][k]==gd[0][k] for k in ("ax","ay","dx","dy"))
                    raster=[]
                    for size,(fs,fd) in zip(sizes,pfonts):
                        ms,md=mask(fs,cp),mask(fd,cp);assert any(md[1]),(row["id"],size)
                        unhinted=rs.image(cp,size)==rd.image(cp,size)
                        assert unhinted,(row["id"],size)
                        raster.append({"px":size,"nonempty":True,"exactDefaultRaster":ms==md,"exactUnhintedRaster":unhinted})
                    result.append({"id":row["id"],"scalar":row["scalar"],"sourceGlyph":row["sourceGlyph"],"sourceOrnmTarget":True,
                      "sourceGlyphID":gs[0]["g"],"derivedGlyphID":gd[0]["g"],"advance":gd[0]["ax"],"bounds":bounds,
                      "outlineMetricsSVGExact":True,"singleGlyphNoFallback":True,"ornmNoEffectOnDerived":True,"raster":raster})
                cmap=[{"platform":t.platformID,"encoding":t.platEncID,"format":t.format,"mappedScalars":len(t.cmap)} for t in dst["cmap"].tables]
                all_results.append({"family":fid,"sourceSHA256":sha(srcpath),"derivedSHA256":sha(dstpath),"sourceOrnmTargets":len(targets),"sourceOrnmMappings":source_mappings,
                    "counts":{"puaScalars":len(rows),"asciiMappings":0,"publicUnicodeMappings":0,"outlineMetricsSVGExact":len(result),"singleGlyphNoFallback":len(result),"nonemptyRaster":len(result)*len(sizes),"exactDefaultRaster":sum(q["exactDefaultRaster"] for r in result for q in r["raster"]),"exactUnhintedRaster":sum(q["exactUnhintedRaster"] for r in result for q in r["raster"]),"asciiMissingGlyphsWithOrnm":len(ascii_run),"otherFamilyAndClassicMissingGlyphs":len(wrong_run)},
                    "cmapSubtables":cmap,"ornaments":result})
        finally:rs.close();rd.close()
    return {"schemaVersion":1,"wave":"Q23","status":"PASS_SOURCE_PUA_SHAPING_VECTOR_UNHINTED_REFERENCE","fontTools":fontTools.__version__,"pillow":PIL.__version__,"freeTypePillow":features.version_module("freetype2"),"freeTypeSystem":ft.library_version(),
       "harfBuzz":subprocess.check_output(["hb-shape","--version"],text=True).splitlines()[0],"rasterSizesPx":list(sizes),"families":all_results,
       "limitations":"PUA scalars are font-local, never Unicode text semantics. Historical default hinted rasters can differ from full Junicode after removal of ordinary alphabet; retain measured witness, no change to originals. No product embedding/accessibility/export qualification."}

def specimen(root,out,label):
    p=root/ASSETS;reg=json.loads((p/"ornaments.json").read_text())
    width=1440;margin=40;cols=6;cell=(width-2*margin)//cols;ch=146
    title=ImageFont.truetype(label,46);sub=ImageFont.truetype(label,23);section=ImageFont.truetype(label,27);small=ImageFont.truetype(label,18)
    expected_rows=[(fid,[r for r in reg["ornaments"] if r["familyID"]==fid]) for fid in CONFIG]
    height=154+sum(72+((len(rows)+cols-1)//cols)*ch for _,rows in expected_rows)+62
    sheet=Image.new("RGB",(width,height),"#f6f1e7");d=ImageDraw.Draw(sheet);ink="#253c3c";accent="#806845"
    d.text((margin,25),"Ornaments Historical & Flourish",font=title,fill=ink)
    d.text((margin,88),"40 original private-use glyphs · exact R0 source-derived fonts · explicitly named ornament families",font=sub,fill=accent)
    y=154
    for fid,rows in expected_rows:
        c=CONFIG[fid];path=p/"fonts"/c["font"]
        d.line((margin,y,width-margin,y),fill="#c9bba3",width=2)
        d.text((margin,y+18),("Historical — 29 · Junicode v2.226" if fid.endswith("historical") else "Flourish — 11 · Foglihten No07 0.871"),font=section,fill=ink);y+=72
        for i,r in enumerate(rows):
            x=margin+(i%cols)*cell;yy=y+(i//cols)*ch
            d.rounded_rectangle((x+3,yy+3,x+cell-3,yy+ch-3),radius=8,fill="#fffdf8",outline="#ded7c9",width=1)
            cp=chr(r["codepoint"]);size=85;g=ImageFont.truetype(str(path),size,layout_engine=ImageFont.Layout.BASIC);b=g.getbbox(cp)
            ratio=min(1,(cell-24)/max(1,b[2]-b[0]),80/max(1,b[3]-b[1]))
            if ratio<1:
                g=ImageFont.truetype(str(path),max(1,int(size*ratio)),layout_engine=ImageFont.Layout.BASIC);b=g.getbbox(cp)
            d.text((x+cell/2-(b[2]+b[0])/2,yy+49-(b[3]+b[1])/2),cp,font=g,fill=ink)
            d.text((x+cell/2,yy+108),r["scalar"],font=small,fill=accent,anchor="mm")
            d.text((x+cell/2,yy+128),r["category"],font=small,fill=ink,anchor="mm")
        y+=((len(rows)+cols-1)//cols)*ch
    d.text((margin,y+23),"Family-local PUA references · no ASCII replacements or fallback · oversized glyphs fitted to cells",font=small,fill=accent)
    out.parent.mkdir(parents=True,exist_ok=True);sheet.save(out)

if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[1]);a.add_argument("--output",type=Path,required=True);a.add_argument("--specimen",type=Path);a.add_argument("--label-font");a.add_argument("--freetype-library",type=Path);o=a.parse_args()
    report=inspect(o.root.resolve(),o.freetype_library);o.output.write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    if o.specimen:specimen(o.root.resolve(),o.specimen,o.label_font)
    for f in report["families"]:print(f["family"],f["counts"])
