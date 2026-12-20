#!/usr/bin/env python3
"""W24 QA for exact, explicitly selected specialty source faces (not runtime registration)."""
import argparse
import json
from pathlib import Path
import string
import itertools
import subprocess
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen
from PIL import Image, ImageDraw, ImageFont
from verify_specialist_catalog import LOCK, digests

def dump(p,obj): p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n")
ROOT=Path(__file__).resolve().parents[1]
LATIN=string.ascii_uppercase+string.ascii_lowercase
GREEK="ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩαβγδεζηθικλμνξοπρστυφχψωάέήίόύώϊϋς"
WEST="ÄÖÜäöüßẞÀéèêëîïôöùûüÿæœÆŒñçåøÅØŠŽŁł€£¥"
SAMPLES={"latin-caps":string.ascii_uppercase,"latin-lower":string.ascii_lowercase,"western":WEST,"greek":GREEK,"digits":string.digits,"punctuation":string.punctuation,"historical-latin":"Anno 1488 · Schrift und Buch · ÄÖÜ ß ſ","historical-greek":"ΒΥΖΑΝΤΙΟΝ · ΕΛΛΑΣ"}
def inspect(path):
    f=TTFont(path,checkChecksums=2); cmap=f.getBestCmap();glyphs=f.getGlyphSet()
    # Read each mapped glyph outline and metrics; no font mutation.
    for cp,g in cmap.items():
        assert g in glyphs and g!=".notdef",(path,cp,g)
        pen=BoundsPen(glyphs);glyphs[g].draw(pen)
    metadata={str(i):f["name"].getDebugName(i) for i in (0,1,2,4,5,6,8,9,10,11,13,14,16,17)}
    shaping={}
    for key,sample in SAMPLES.items():
        result=json.loads(subprocess.check_output(["hb-shape","--output-format=json","--no-glyph-names",str(path),sample],text=True))
        shaping[key]={"text":sample,"mapped":sum(ord(x) in cmap for x in sample),"length":len(sample),"missing":[f"U+{ord(x):04X}" for x in sample if ord(x) not in cmap],"gid0":sum(x["g"]==0 for x in result),"glyphCount":len(result)}
    # Exact per-glyph visual probes for all mapped Latin letters and all mapped Greek capitals.
    probes={}
    for ch in LATIN+GREEK[:24]+string.digits:
        if ord(ch) not in cmap:continue
        sizes={}
        for size in (24,48,96):
            font=ImageFont.truetype(str(path),size)
            mask=font.getmask(ch,mode="L")
            sizes[str(size)]={"bbox":mask.getbbox(),"maskSize":mask.size,"nonzero":bool(mask.getbbox()),"advance":font.getlength(ch)}
        probes[ch]=sizes
    return {"path":path.relative_to(ROOT).as_posix(),**digests(path.read_bytes()),"names":metadata,"fsType":f["OS/2"].fsType if "OS/2" in f else None,
            "tables":list(f.keys()),"glyphCount":len(f.getGlyphOrder()),"cmapCount":len(cmap),"puaCount":sum(0xe000<=cp<=0xf8ff or 0xf0000<=cp<=0x10ffff for cp in cmap),"nominalMap":{f"U+{cp:04X}":g for cp,g in sorted(cmap.items())},
            "ascii95Count":sum(cp in cmap for cp in range(32,127)),"uppercaseCount":sum(ord(ch) in cmap for ch in string.ascii_uppercase),
            "lowercaseCount":sum(ord(ch) in cmap for ch in string.ascii_lowercase),"greekCapitalsCount":sum(ord(ch) in cmap for ch in GREEK[:24]),"coverageAndShaping":shaping,"raster":{"samples":len(probes),"sizes":[24,48,96],"nonemptyBySize":{str(size):sum(x[str(size)]["nonzero"] for x in probes.values()) for size in (24,48,96)},"emptyBySize":{str(size):[ch for ch,x in probes.items() if not x[str(size)]["nonzero"]] for size in (24,48,96)}}}

def render(families):
    ui="/System/Library/Fonts/Supplemental/Arial.ttf"
    title=ImageFont.truetype(ui,36); label=ImageFont.truetype(ui,23); small=ImageFont.truetype(ui,17)
    rows=[(family,face) for family in families for face in family["faces"]]
    im=Image.new("RGB",(1500,100+len(rows)*234+45),"#f9f4e7");d=ImageDraw.Draw(im)
    d.text((44,26),"W24 · Historical typography and initials",font=title,fill="#28443a")
    d.text((46,70),"Exact source faces · mapped glyphs only · not a body-text or export qualification",font=small,fill="#5e6256")
    for idx,(family,face) in enumerate(rows):
        y=105+idx*234;d.rounded_rectangle((36,y,1464,y+222),radius=12,fill="#fffdf7",outline="#d5c9ad")
        d.text((57,y+14),family["family"]+"  ·  "+face["names"]["6"]+"  ·  "+Path(face["path"]).suffix[1:].upper(),font=label,fill="#28443a")
        d.text((57,y+47),f'{face["cmapCount"]} mappings · {face["uppercaseCount"]}/26 Latin caps · {face["lowercaseCount"]}/26 Latin lower · {face["greekCapitalsCount"]}/24 Greek caps',font=small,fill="#6b6e61")
        p=ROOT/face["path"]; cmap=face["nominalMap"]
        candidates=GREEK[:24] if family["selector"] in ("display.byzantine","ornamental.byzantine") else string.ascii_uppercase
        chars=[c for c in candidates if f"U+{ord(c):04X}" in cmap]
        if len(chars)<6:chars=[chr(int(k[2:],16)) for k in cmap if 65<=int(k[2:],16)<=90 or 0x391<=int(k[2:],16)<=0x3a9]
        chars=chars[:14]
        for j,c in enumerate(chars):
            x=58+j*98;fnt=ImageFont.truetype(str(p),84);bb=fnt.getbbox(c)
            if bb[2]-bb[0]>82 or bb[3]-bb[1]>104:
                ratio=min(82/max(bb[2]-bb[0],1),104/max(bb[3]-bb[1],1));fnt=ImageFont.truetype(str(p),max(10,int(84*ratio)));bb=fnt.getbbox(c)
            d.text((x+(90-(bb[2]-bb[0]))/2-bb[0],y+83-bb[1]),c,font=fnt,fill="#273e33")
            d.text((x+15,y+194),f"U+{ord(c):04X}",font=small,fill="#716f63")
    path=ROOT/"Catalog/Specimens/Q24-specialists.png";path.parent.mkdir(parents=True,exist_ok=True);im.quantize(colors=64,method=Image.Quantize.MEDIANCUT).save(path,optimize=True)
def layers(families):
    family=next(f for f in families if f["selector"]=="ornamental.renaissance")
    report={}
    for ext in ("otf","ttf"):
        fonts=[TTFont(ROOT/f["path"]) for f in family["faces"] if f["path"].endswith("."+ext)]
        maps=[x.getBestCmap() for x in fonts]
        sets=[set(x) for x in maps]; shared=set.intersection(*sets)
        advances={f"U+{cp:04X}":[font["hmtx"][cmap[cp]][0] for font,cmap in zip(fonts,maps)] for cp in sorted(shared)}
        mismatches={cp:a for cp,a in advances.items() if len(set(a))!=1}
        report[ext]={"sameCmapScalars":all(s==sets[0] for s in sets),"commonScalars":len(shared),"sameUnitsPerEm":len({f["head"].unitsPerEm for f in fonts})==1,"sameAdvanceAllScalars":not mismatches,"advanceMismatches":mismatches,"sameAdvanceLatinCaps":all(len(set(advances[f"U+{cp:04X}"]))==1 for cp in range(65,91))}
        assert report[ext]["sameCmapScalars"] and report[ext]["sameUnitsPerEm"]
        assert mismatches=={"U+0047":[980,980,1000],"U+0054":[1000,1000,1006]} # exact original layer advance exceptions; explicit composite advance required
    return report

def render_layers(families):
    fam=next(f for f in families if f["selector"]=="ornamental.renaissance")
    paths={Path(f["path"]).stem:ROOT/f["path"] for f in fam["faces"] if f["path"].endswith(".otf")}
    ui="/System/Library/Fonts/Supplemental/Arial.ttf"
    title=ImageFont.truetype(ui,36); label=ImageFont.truetype(ui,22);small=ImageFont.truetype(ui,18)
    im=Image.new("RGB",(1370,620),"#f9f4e7");d=ImageDraw.Draw(im);d.text((36,22),"EB Garamond Initials · layered OTF specimen",font=title,fill="#28443a")
    d.text((38,72),"Identical size, baseline and origin. Overlay F1 and F2 explicitly; use the composite advance.",font=small,fill="#60665a")
    for j,ch in enumerate("ABGT"):
        col=36+j*332
        for row,lab in enumerate(("Composite","F1 · ornament","F2 · letter","F1 + F2")):
            x=col+(row%2)*160;y=116+(row//2)*236
            d.rounded_rectangle((x,y,x+151,y+219),radius=8,outline="#d5c9ad",fill="#fffdf7")
            d.text((x+7,y+6),lab,font=small,fill="#34453d")
            for key,ink in ([("EBGaramond-Initials","#28443a")] if row==0 else [("EBGaramond-InitialsF1","#b58640")] if row==1 else [("EBGaramond-InitialsF2","#28443a")] if row==2 else [("EBGaramond-InitialsF1","#b58640"),("EBGaramond-InitialsF2","#28443a")]):
                d.text((x+18,y+165),ch,font=ImageFont.truetype(str(paths[key]),116),fill=ink,anchor="ls")
    im.quantize(colors=64,method=Image.Quantize.MEDIANCUT).save(ROOT/"Catalog/Specimens/Q24-eb-garamond-layers.png",optimize=True)

def main():
    lock=json.loads((ROOT/LOCK).read_text());families=[]
    for f in lock["families"]:
        families.append({"selector":f["selector"],"family":f["family"],"faces":[inspect(ROOT/r["path"]) for r in f["files"] if r["kind"]=="font"]})
    render(families)
    layer_report=layers(families)
    render_layers(families)
    dump(ROOT/"Catalog/FontQA-Q24-specialists-intake.json",{"scope":"Explicit native-independent fontTools, HarfBuzz and Pillow/FreeType source probes; cmap and nonzero shaping are structural, not semantic equivalence, language, native app or export approval.","harfbuzz":subprocess.check_output(["hb-shape","--version"],text=True).splitlines()[0],"families":families,"ebLayerMetrics":layer_report,"holds":lock["holds"]})
    print("Q24 inspected",sum(len(f["faces"]) for f in families),"faces")
if __name__=="__main__":main()
