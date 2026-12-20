#!/usr/bin/env python3
"""Exact-candidate visual comparison at two headline sizes and compact label sizes, no fallback."""
from pathlib import Path
import tempfile,subprocess,json
from PIL import Image,ImageDraw,ImageFont
from inspect_effects_source import PRISM_COORDS
root=Path(__file__).resolve().parents[1]
lock=json.loads((root/'Catalog/FontVendor-W17-effects.lock.json').read_text())
background='#f6f2e9'; ink='#202a36'; muted='#556477'; ruler='#c3c4bf'; accent='#245f81'
head=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',18)
body=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
items=[(fam['family'],x['font']['style'],root/lock['root']/fam['id']/x['filename'],fam['id']) for fam in lock['families'] for x in fam['files'] if x['kind']=='font']
with tempfile.TemporaryDirectory() as tmp:
 seq=0
 def render(path,s,size,coords=None,zoom=1):
  global seq
  seq+=1;p=Path(tmp)/f'{seq}.png'
  cmd=['hb-view','--shapers=ot','--font-funcs=ot','--direction=ltr','--script=Latn','--language=en','--font-size='+str(size),'--margin=5','--background=f6f2e9','--foreground=202a36','--output-file='+str(p)]
  if coords:cmd.append('--variations='+','.join(f'{k}={v}' for k,v in coords.items()))
  subprocess.run([*cmd,str(path),s],check=True)
  im=Image.open(p).convert('RGB')
  return im.resize((im.width*zoom,im.height*zoom),Image.Resampling.NEAREST) if zoom!=1 else im
 for page,grp in enumerate((items[:6],items[6:]),1):
  rows=[]
  for name,style,p,fid in grp:
   left=[render(p,'TYPE 2026',54),render(p,'Type and design',28)]
   right=[render(p,'TYPE 2026',24),render(p,'TYPE 2026',14,zoom=2),render(p,'München / Größe',20)]
   height=max(sum(im.height for im in left),sum(im.height for im in right),120)+20
   rows.append((name,style,fid,left,right,height))
  x1=270;x2=x1+max(im.width for _,_,_,l,_,_ in rows for im in l)+25
  width=max(1250,x2+max(im.width for _,_,_,_,r,_ in rows for im in r)+26)
  img=Image.new('RGB',(width,105+sum(x[-1] for x in rows)+42),background);d=ImageDraw.Draw(img)
  d.text((25,16),f'W17 / Intrinsic type effects',font=head,fill=ink)
  d.text((x1,66),'54 px / 28 px • headline and mixed case',font=body,fill=muted)
  d.text((x2,66),'24 px / 14 px (2× zoom) / 20 px German',font=body,fill=muted)
  y=105
  for name,style,fid,l,r,h in rows:
   d.text((25,y+9),name,font=label,fill=accent);d.text((25,y+37),style,font=body,fill=muted)
   if fid=='hovdenstitch':d.text((25,y+62),'Caps only; gaps shown',font=body,fill=muted)
   if fid in ('monofett','zillaslabhighlight'):d.text((25,y+62),'Proposal • source only',font=body,fill=muted)
   for x,col in ((x1,l),(x2,r)):
    top=y
    for im in col:img.paste(im,(x,top));top+=im.height
   y+=h;d.line((25,y-3,width-25,y-3),fill=ruler,width=1)
  d.text((25,y+9),'Missing glyphs remain visible. Exact source faces only; no fallback or manufactured effects.',font=body,fill=muted)
  img.save(root/f'Catalog/Specimens/Q17-effects-{page}.png',optimize=True)
 prism=next(p for _,_,p,fid in items if fid=='tiltprism')
 examples=[(coords,render(prism,'TYPE 2026',66,coords=coords)) for coords in PRISM_COORDS]
 width=max(1100,255+max(im.width for _,im in examples)+30);height=90+sum(max(90,im.height+10) for _,im in examples)+30
 img=Image.new('RGB',(width,height),background);d=ImageDraw.Draw(img);d.text((25,16),'Q17 / Tilt Prism — explicit axis coordinates',font=head,fill=ink);d.text((25,55),'XROT and YROT each −45 to +45 degrees; source glyph variations, not 3D meshes.',font=body,fill=muted);y=90
 for coords,im in examples:
  d.text((25,y+14),'  '.join(f'{k}={v}°' for k,v in coords.items()),font=label,fill=accent);img.paste(im,(255,y));y+=max(90,im.height+10);d.line((25,y-2,width-25,y-2),fill=ruler,width=1)
 img.save(root/'Catalog/Specimens/Q17-tilt-prism.png',optimize=True)
