#!/usr/bin/env python3
"""Fail-closed cmap, original outline, SVG, HarfBuzz and FreeType checks."""
from pathlib import Path
import ctypes as C, ctypes.util, json, hashlib, platform, xml.etree.ElementTree as ET
import fontTools
from fontTools.ttLib import TTFont
from PIL import Image,ImageFont,ImageDraw,features
import PIL
from build import ROOT, SPECS, pua, path_and_metrics, sha
from freetype_unhinted import Raster, library_version
LIB=ctypes.util.find_library("harfbuzz")
if not LIB: raise SystemExit("HarfBuzz system library is required for verification")
hb=C.CDLL(LIB)
P=C.c_void_p
U=C.c_uint32
I=C.c_int
def api(n,rest,*args):
    f=getattr(hb,n);f.restype=rest;f.argtypes=list(args);return f
blob_create=api("hb_blob_create_from_file",P,C.c_char_p)
blob_length=api("hb_blob_get_length",C.c_uint,P)
blob_destroy=api("hb_blob_destroy",None,P)
face_create=api("hb_face_create",P,P,C.c_uint)
face_destroy=api("hb_face_destroy",None,P)
font_create=api("hb_font_create",P,P)
font_destroy=api("hb_font_destroy",None,P)
ot_set=api("hb_ot_font_set_funcs",None,P)
buffer_create=api("hb_buffer_create",P)
buffer_destroy=api("hb_buffer_destroy",None,P)
buffer_add=api("hb_buffer_add_codepoints",None,P,C.POINTER(U),I,C.c_uint,I)
buffer_guess=api("hb_buffer_guess_segment_properties",None,P)
shape=api("hb_shape",None,P,P,P,C.c_uint)
nominal=api("hb_font_get_nominal_glyph",I,P,U,C.POINTER(U))
class GlyphInfo(C.Structure):
    _fields_=[("codepoint",U),("mask",U),("cluster",U),("var1",U),("var2",U)]
infos=api("hb_buffer_get_glyph_infos",C.POINTER(GlyphInfo),P,C.POINTER(C.c_uint))
version=api("hb_version_string",C.c_char_p)
class HB:
    def __init__(self,path):
        self.blob=blob_create(str(path).encode());assert self.blob and blob_length(self.blob)
        self.face=face_create(self.blob,0);self.font=font_create(self.face);ot_set(self.font)
    def lookup(self,cp):
        g=U();ok=nominal(self.font,cp,C.byref(g));return g.value if ok else 0
    def shape(self,cp):
        buf=buffer_create()
        try:
            a=(U*1)(cp);buffer_add(buf,a,1,0,1);buffer_guess(buf);shape(self.font,buf,None,0)
            n=C.c_uint(0);inf=infos(buf,C.byref(n));return [inf[i].codepoint for i in range(n.value)]
        finally: buffer_destroy(buf)
    def close(self):
        font_destroy(self.font);face_destroy(self.face);blob_destroy(self.blob)

def mask_snapshot(font,cp):
    char=chr(cp); m=font.getmask(char,mode="L")
    return (m.size,bytes(m),font.getbbox(char),font.getlength(char))

def main():
    d=json.loads((ROOT/"ornaments.json").read_text())
    ids=set(); private=set(); results=[]
    for fam,s in zip(d["families"],SPECS,strict=True):
        assert fam["id"]=="ornaments."+s["key"]
        rows=[r for r in d["ornaments"] if r["familyID"]==fam["id"]]
        expected={cp for cp,_,_ in s["rows"]}
        assert {r["codepoint"] for r in rows}==expected and fam["count"]==len(rows)==len(expected)
        srcpath=ROOT/fam["sourceFont"]; outpath=ROOT/fam["font"]
        assert sha(srcpath)==s["digest"]==fam["sourceSHA256"]
        assert sha(outpath)==fam["fontSHA256"]
        src=TTFont(srcpath);f=TTFont(outpath,checkChecksums=2)
        assert f["name"].getDebugName(1)==s["family"]
        assert f["name"].getDebugName(6)==s["ps"]
        assert f["name"].getDebugName(0)==src["name"].getDebugName(0)
        assert f["OS/2"].fsType==0
        assert f["head"].unitsPerEm==src["head"].unitsPerEm
        assert all(getattr(f["hhea"],a)==getattr(src["hhea"],a) for a in ("ascent","descent","lineGap"))
        assert set(f.getBestCmap())==expected
        assert not any(t in f for t in ("GSUB","GPOS","GDEF"))
        for t in f["cmap"].tables:
            assert t.isUnicode() and hasattr(t,"cmap"),("unexpected cmap",fam["id"],t.platformID,t.platEncID)
            assert set(t.cmap)<=expected,("unexpected codepoint",fam["id"],t.cmap.keys()-expected)
            assert all(g!=".notdef" for g in t.cmap.values())
        if "CFF " in f: assert f["CFF "].cff.fontNames==[s["ps"]]
        hbfont=HB(outpath)
        sizes=[32,96]
        rasters=(Raster(srcpath),Raster(outpath))
        defaultMatches=0
        pfonts=[(ImageFont.truetype(str(srcpath),z,layout_engine=ImageFont.Layout.BASIC),ImageFont.truetype(str(outpath),z,layout_engine=ImageFont.Layout.BASIC)) for z in sizes]
        try:
            for cp in range(128):
                assert cp not in f.getBestCmap() and hbfont.lookup(cp)==0
                # Controls may shape invisibly; test printed ASCII for missing glyph.
                if 33<=cp<127: assert hbfont.shape(cp)==[0],("ASCII shape",cp,hbfont.shape(cp))
            for r in rows:
                cp=r["codepoint"]; assert r["id"] not in ids; ids.add(r["id"])
                assert r["standardUnicode"]== (not pua(cp))
                if pua(cp): assert cp not in private;private.add(cp)
                path,bounds,m=path_and_metrics(src,cp)
                assert path_and_metrics(f,cp)==(path,bounds,m)
                assert r["metrics"]["boundsYUp"]==list(bounds)
                assert r["metrics"]["advanceWidth"]==m[0] and r["metrics"]["leftSideBearing"]==m[1]
                vec=ROOT/r["vector"]; assert sha(vec)==r["vectorSHA256"]
                el=ET.parse(vec).getroot()
                assert el.tag=="{http://www.w3.org/2000/svg}svg"
                assert len(el)==1 and el[0].attrib["d"]==path
                assert len(path)>0
                gid=f.getGlyphID(f.getBestCmap()[cp])
                assert gid>0 and hbfont.lookup(cp)==gid and hbfont.shape(cp)==[gid]
                for a,b in pfonts:
                    before,after=mask_snapshot(a,cp),mask_snapshot(b,cp)
                    defaultMatches += int(before==after)
                    assert rasters[0].image(cp,a.size)==rasters[1].image(cp,a.size),("unhinted pixel mismatch",fam["id"],hex(cp),a.size)
                    assert any(after[1]),("empty raster",fam["id"],hex(cp))
        finally:
            hbfont.close()
            for raster in rasters: raster.close()
        results.append(dict(family=fam["id"],codepoints=len(rows),asciiMappings=0,unicodeCmapSubtables=len(f["cmap"].tables),
          privateUse=sum(pua(c) for c in expected),bytes=outpath.stat().st_size,exactOutlineMatches=len(rows),
          harfbuzzMatches=len(rows),exactUnhintedRasterComparisons=len(rows)*len(sizes),exactDefaultRasterComparisons=defaultMatches,defaultRasterComparisons=len(rows)*len(sizes),sha256=sha(outpath)))
    assert len(ids)==len(d["ornaments"])==103
    assert len(private)==40
    report={"status":"PASS","scope":"Linux offline font binary, HarfBuzz nominal and shape, FreeType unhinted raster parity and default raster comparison, SVG outline and manifest verification",
            "versions":{"python":platform.python_version(),"fontTools":fontTools.__version__,"harfBuzz":version().decode(),
                        "Pillow":PIL.__version__,"freeTypePillow":features.version_module("freetype2"),"freeTypeSystem":library_version()},
            "families":results,"totalOrnaments":len(ids),"totalPrivateUse":len(private),"defaultPicker":sum(r["defaultPicker"] for r in d["ornaments"]),
            "notRun":["CoreText / Apple platform integration","Swift engine integration","EPUB and PDF embedding in actual consumer","OTS sanitizer"]}
    (ROOT/"qa"/"qualification.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
