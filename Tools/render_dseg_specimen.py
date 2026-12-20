#!/usr/bin/env python3
"""Six original DSEG7 Classic native desktop cuts; no fallback or fake segments."""
from pathlib import Path
import tempfile,subprocess
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
# Optional directory argument supports reference-only review before source admission.
import sys
folder=Path(sys.argv[1]) if len(sys.argv)>1 else root/'Vendor/Fonts/techno/dseg7classic'
ref=len(sys.argv)>1
bg='#111c29';ink='#c1f9a7'; muted='#9fb7c3'; ruler='#365669'; labelColor='#79e0b3'
head=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',18)
body=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
styles=('Light','Regular','Bold','LightItalic','Italic','BoldItalic')
with tempfile.TemporaryDirectory() as t:
 def render(p,s,px,n):
  out=Path(t)/f'{n}.png'
  subprocess.run(['hb-view','--font-funcs=ot','--shapers=ot','--direction=ltr','--script=Latn','--language=en','--font-size='+str(px),'--margin=10','--background=111c29','--foreground=c1f9a7','--output-file='+str(out),'--',str(p),s],check=True)
  return Image.open(out).convert('RGB')
 rows=[]
 for i,style in enumerate(styles):
  p=folder/f'DSEG7Classic-{style}.ttf'
  items=[render(p,s,px,f'{i}-{j}') for j,(s,px) in enumerate([('12:34:56',48),('23° -08.5',36),('0123456789',27),('1.2 12 8!8 _',27)])]
  rows.append((style,items,max(items[0].height+items[1].height,items[2].height+items[3].height,100)+18))
 x1=235;x2=x1+max(im.width for _,it,_ in rows for im in it[:2])+45;w=max(1150,x2+max(im.width for _,it,_ in rows for im in it[2:])+25)
 h=110+sum(t[2] for t in rows)+62;img=Image.new('RGB',(w,h),bg);d=ImageDraw.Draw(img)
 d.text((25,16),'Q16 / DSEG7 Classic v0.46' + (' — reference only' if ref else ''),font=head,fill=ink)
 d.text((25,60),'Six native source cuts · clock, instrument and temperature readouts',font=body,fill=muted)
 d.text((x1,84),'48 / 36 px · clock / temperature',font=body,fill=muted);d.text((x2,84),'27 px · 0–9 / zero-width decimal / empty cell',font=body,fill=muted)
 y=110
 for style,ims,height in rows:
  d.text((25,y+14),style,font=label,fill=labelColor)
  for x,col in ((x1,ims[:2]),(x2,ims[2:])):
   top=y
   for im in col:img.paste(im,(x,top));top+=im.height
  y+=height;d.line((25,y-3,w-25,y-3),fill=ruler)
 d.text((25,y+10),'The period occupies zero advance; the exclamation mark represents an empty digit-width cell. No synthetic italic or fallback.',font=body,fill=muted)
 dest=root/'reference/Q16-dseg7-reference.png' if ref else root/'Catalog/Specimens/Q16-dseg7-classic.png';img.save(dest,optimize=True)
