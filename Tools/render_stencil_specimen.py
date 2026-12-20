#!/usr/bin/env python3
"""Compare all six original desktop files and two explicit variable review presets."""
from pathlib import Path
import tempfile,subprocess,json
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
bg='#fbf8f2';fg='#29323a';muted='#6b625a'
header=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',19)
detail=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',16)
lock=json.loads((root/'Catalog/FontVendor-W12-stencil.lock.json').read_text())
items=[]
for fam in lock['families']:
 for f in fam['files']:
  if f['kind']=='font':
   ft=f['font']
   path=root/lock['root']/fam['id']/f['filename']
   items.append((fam['family'],ft['style']+(' · wght 100 / opsz 72' if ft['axes'] else ''),path,None))
   if ft['axes']:
    items.append((fam['family'],'Review · wght 400 / opsz 18',path,'wght=400,opsz=18'))
    items.append((fam['family'],'Review · wght 900 / opsz 72',path,'wght=900,opsz=72'))
samples=[('ABDO PQR 0689 / STENCIL',38,'Latn','en'),('Aa Bb Ee Ii Ll Oo 0O 1lI 2345',22,'Latn','en'),('ABDO PQR 0689 / Stencil',16,'Latn','en'),('München – Straße, Maß & Größe!',22,'Latn','de'),('ΑΘΗΝΑ · Καλημέρα κόσμε 2026!',20,'Grek','el')]
with tempfile.TemporaryDirectory() as tmp:
 rows=[]
 for i,(name,style,path,coords) in enumerate(items):
  ims=[]
  for j,(sample,size,script,lang) in enumerate(samples):
   p=Path(tmp)/f'{i}-{j}.png'
   cmd=['hb-view','--shapers=ot','--font-funcs=ot','--direction=ltr','--script='+script,'--language='+lang,'--font-size='+str(size),'--margin=10','--background=fbf8f2','--foreground=29323a','--output-file='+str(p)]
   if coords:cmd.append('--variations='+coords)
   subprocess.run([*cmd,str(path),sample],check=True)
   ims.append(Image.open(p).convert('RGB'))
  h=max(sum(im.height+3 for im in ims[:3]),sum(im.height+3 for im in ims[3:]),110)+14
  rows.append((name,style,ims,h))
 lw=max(im.width for _,_,ims,_ in rows for im in ims[:3]);rw=max(im.width for _,_,ims,_ in rows for im in ims[3:])
 left=270;right=left+lw+30;width=max(1400,right+rw+25)
 sheet=Image.new('RGB',(width,104+sum(h for _,_,_,h in rows)+10),bg);d=ImageDraw.Draw(sheet)
 d.text((24,14),'W12 / Stencil — six original cuts, two explicit variable presets',font=header,fill=fg)
 d.text((left,67),'Counter/bridge · case/digit · 16 px diagnostic',font=detail,fill=muted)
 d.text((right,67),'German · Greek coverage diagnostic (no fallback)',font=detail,fill=muted)
 y=104
 for name,style,ims,h in rows:
  d.text((24,y+12),name,font=label,fill=fg);d.text((24,y+38),style,font=detail,fill=muted)
  for col, group in [(left,ims[:3]),(right,ims[3:])]:
   top=y
   for im in group:sheet.paste(im,(col,top));top+=im.height+3
  d.line((24,y+h-4,width-24,y+h-4),fill='#ded7cc',width=1)
  y+=h
 sheet.save(root/'Catalog/Specimens/Q12-stencil.png',optimize=True)
