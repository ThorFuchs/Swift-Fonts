#!/usr/bin/env python3
"""Compare original faces at identical display/label sizes, no fallback."""
from pathlib import Path
import tempfile,subprocess,json,sys
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
bg="#fff5df";fg="#302c31";muted="#756659";line="#d0bb9d"
header=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",32)
label=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",20)
detail=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf",16)
samples=[("GALAXY DINER • OPEN 24/7",40,"Latn","en"),("Motor Service — Coffee & Cream",25,"Latn","en"),("Aa Bb Ee Ii Ll Oo 0O 1lI 2345",20,"Latn","en"),("GALAXY DINER • OPEN 24/7",14,"Latn","en"),("München – Straße, Maß & Größe 1956!",22,"Latn","de"),("AVATAR WA To Te Ty Yo VA",20,"Latn","en"),("ΑΘΗΝΑ · Καλημέρα κόσμε 1956!",20,"Grek","el")]
def sheet(items,out,title):
 with tempfile.TemporaryDirectory() as tmp:
  rows=[]
  for i,(name,style,path) in enumerate(items):
   ims=[]
   for j,(sample,size,script,lang) in enumerate(samples):
    p=Path(tmp)/f"{i}-{j}.png"
    subprocess.run(["hb-view","--shapers=ot","--font-funcs=ot","--direction=ltr","--script="+script,"--language="+lang,"--font-size="+str(size),"--margin=10","--background=fff5df","--foreground=302c31","--output-file="+str(p),str(path),sample],check=True)
    ims.append(Image.open(p).convert("RGB"))
   h=max(sum(im.height+3 for im in ims[:4]),sum(im.height+3 for im in ims[4:]),140)+12
   rows.append((name,style,ims,h))
  left=250;right=left+max(im.width for _,_,ims,_ in rows for im in ims[:4])+30;width=max(1500,right+max(im.width for _,_,ims,_ in rows for im in ims[4:])+22)
  img=Image.new("RGB",(width,105+sum(h for _,_,_,h in rows)+10),bg); d=ImageDraw.Draw(img)
  d.text((24,14),title,font=header,fill=fg);d.text((left,70),"40 / 25 / 20 / 14 px · display, case, small label",font=detail,fill=muted)
  d.text((right,70),"German · kerning · Greek (no fallback)",font=detail,fill=muted)
  y=105
  for name,style,ims,h in rows:
   d.text((24,y+12),name,font=label,fill=fg);d.text((24,y+41),style,font=detail,fill=muted)
   for col,group in ((left,ims[:4]),(right,ims[4:])):
    top=y
    for im in group:img.paste(im,(col,top));top+=im.height+3
   d.line((24,y+h-4,width-24,y+h-4),fill=line,width=1);y+=h
  img.save(out,optimize=True)
if __name__=="__main__":
 if len(sys.argv)>1:sheet([("Deftone Stylus","Reference only / CC0",Path(sys.argv[2]))],Path(sys.argv[1]),"W14 / Deftone Stylus — source acquisition HOLD")
 else:
  lock=json.loads((root/"Catalog/FontVendor-W14-retro.lock.json").read_text())
  items=[(f["family"],x["font"]["style"]+" · "+f["license"],root/lock["root"]/f["id"]/x["filename"]) for f in lock["families"] for x in f["files"] if x["kind"]=="font"]
  sheet(items,root/"Catalog/Specimens/Q14-retro.png",f"W14 / Retro — {len(items)} original native cuts")
