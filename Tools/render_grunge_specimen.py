#!/usr/bin/env python3
"""Compare original grunge faces at identical display/label sizes, no fallback."""
from pathlib import Path
import tempfile,subprocess,json
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
bg="#f8f2e7";fg="#302e2a";muted="#766b5b";line="#d2c4ae"
header=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",32)
label=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",20)
detail=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf",16)
samples=[("PRINT • ARCHIVE 1956",40,"Latn","en"),("Field notes / Archive 1956",24,"Latn","en"),("Aa Bb Ee Ii Ll Oo 0O 1lI 2345",20,"Latn","en"),("PRINT • ARCHIVE 1956",14,"Latn","en"),("A E O 8",96,"Latn","en"),("München – Straße, Maß & Größe 1956!",22,"Latn","de"),("ΑΘΗΝΑ · Καλημέρα κόσμε 1956!",20,"Grek","el")]
lock=json.loads((root/"Catalog/FontVendor-W15-grunge.lock.json").read_text())
items=[(f["family"],x["font"]["style"]+" · "+f["license"],root/lock["root"]/f["id"]/x["filename"]) for f in lock["families"] for x in f["files"] if x["kind"]=="font"]
with tempfile.TemporaryDirectory() as tmp:
 rows=[]
 for i,(name,style,path) in enumerate(items):
  ims=[]
  for j,(sample,size,script,lang) in enumerate(samples):
   p=Path(tmp)/f"{i}-{j}.png"
   subprocess.run(["hb-view","--shapers=ot","--font-funcs=ot","--direction=ltr","--script="+script,"--language="+lang,"--font-size="+str(size),"--margin=10","--background=f8f2e7","--foreground=302e2a","--output-file="+str(p),str(path),sample],check=True)
   ims.append(Image.open(p).convert("RGB"))
  h=max(sum(im.height+3 for im in ims[:4]),sum(im.height+3 for im in ims[4:]),140)+12
  rows.append((name,style,ims,h))
 left=245;right=left+max(im.width for _,_,ims,_ in rows for im in ims[:4])+34;width=max(1350,right+max(im.width for _,_,ims,_ in rows for im in ims[4:])+22)
 img=Image.new("RGB",(width,105+sum(h for _,_,_,h in rows)+10),bg); d=ImageDraw.Draw(img)
 d.text((24,14),"W15 / Grunge — four original native cuts",font=header,fill=fg);d.text((left,70),"40 / 24 / 20 / 14 px · display, case, small label",font=detail,fill=muted)
 d.text((right,70),"96 px texture · German · Greek (no fallback)",font=detail,fill=muted)
 y=105
 for name,style,ims,h in rows:
  d.text((24,y+12),name,font=label,fill=fg);d.text((24,y+41),style,font=detail,fill=muted)
  for col,group in ((left,ims[:4]),(right,ims[4:])):
   top=y
   for im in group:img.paste(im,(col,top));top+=im.height+3
  d.line((24,y+h-4,width-24,y+h-4),fill=line,width=1);y+=h
 img.save(root/"Catalog/Specimens/Q15-grunge.png",optimize=True)
