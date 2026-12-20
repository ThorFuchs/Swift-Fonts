#!/usr/bin/env python3
"""All source-confirmed desktop cuts, exact hb-view default coordinates, no fallback."""
from pathlib import Path
import tempfile,subprocess,json
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
bg='#fbf8f2';fg='#29323a';muted='#6b625a'
header=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',19)
detail=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',16)
lock=json.loads((root/'Catalog/FontVendor-W11-display.lock.json').read_text())
items=[]
for fam in lock['families']:
 for f in fam['files']:
  if f['kind']=='font':
   ft=f['font']
   items.append((fam['family'],ft['style']+(' · variable' if ft['axes'] else ''),root/lock['root']/fam['id']/f['filename']))
samples=[('The Art of Typography 2026',32,'Latn','en'),('Aa Bb Ee Ii Ll Oo 0O 1lI 2345',24,'Latn','en'),('München – Straße, Maß & Größe!',24,'Latn','de'),('ΑΘΗΝΑ · Καλημέρα κόσμε 2026!',22,'Grek','el')]
with tempfile.TemporaryDirectory() as tmp:
 rows=[]
 for i,(name,style,path) in enumerate(items):
  ims=[]
  for j,(sample,size,script,lang) in enumerate(samples):
   p=Path(tmp)/f'{i}-{j}.png'
   cmd=['hb-view','--shapers=ot','--font-funcs=ot','--direction=ltr','--script='+script,'--language='+lang,'--font-size='+str(size),'--margin=10','--background=fbf8f2','--foreground=29323a','--output-file='+str(p)]
   subprocess.run([*cmd,str(path),sample],check=True)
   ims.append(Image.open(p).convert('RGB'))
  h=max(ims[0].height+ims[1].height+4,ims[2].height+ims[3].height+4,90)+14
  rows.append((name,style,ims,h))
 lw=max(im.width for _,_,ims,_ in rows for im in ims[:2]);rw=max(im.width for _,_,ims,_ in rows for im in ims[2:])
 left=270;right=left+lw+30;width=max(1400,right+rw+25)
 # Eight/ seven actual cuts per sheet, readable at a comfortable zoom.
 for n,subset in enumerate((rows[:8],rows[8:]),1):
  sheet=Image.new('RGB',(width,104+sum(h for _,_,_,h in subset)+10),bg);d=ImageDraw.Draw(sheet)
  d.text((24,14),f'W11 / Display — source-confirmed desktop cuts ({n}/2)',font=header,fill=fg)
  d.text((left,67),'Headline · case and digit differentiation',font=detail,fill=muted)
  d.text((right,67),'German · Greek coverage diagnostic (no fallback)',font=detail,fill=muted)
  y=104
  for name,style,ims,h in subset:
   d.text((24,y+12),name,font=label,fill=fg);d.text((24,y+38),style,font=detail,fill=muted)
   sheet.paste(ims[0],(left,y));sheet.paste(ims[1],(left,y+ims[0].height+4))
   sheet.paste(ims[2],(right,y));sheet.paste(ims[3],(right,y+ims[2].height+4))
   d.line((24,y+h-4,width-24,y+h-4),fill='#ded7cc',width=1)
   y+=h
  sheet.save(root/f'Catalog/Specimens/Q11-display-{n}.png',optimize=True)
