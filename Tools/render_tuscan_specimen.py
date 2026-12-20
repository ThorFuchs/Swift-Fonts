#!/usr/bin/env python3
"""Render exact Tuscan candidate faces at multiple sizes, with a large anatomy witness."""
from pathlib import Path
import tempfile,subprocess,json
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
lock=json.loads((root/'Catalog/FontVendor-W18-tuscan.lock.json').read_text())
background='#f6eee1';ink='#3a261c';muted='#78624e';ruler='#cdbda8';accent='#944e30'
head=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',19)
body=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
roles={'rye':'Inline + spurs','sancreek':'Split / scalloped','ewert':'Ornamental foot / shade','arbutus':'Faceted / spiked'}
items=[(fam['family'],root/lock['root']/fam['id']/x['filename'],fam['id']) for fam in lock['families'] for x in fam['files'] if x['kind']=='font']
with tempfile.TemporaryDirectory() as tmp:
 seq=0
 def render(path,s,size,zoom=1,lang='en',script='Latn'):
  global seq
  seq+=1;p=Path(tmp)/f'{seq}.png'
  cmd=['hb-view','--shapers=ot','--font-funcs=ot','--direction=ltr','--script='+script,'--language='+lang,'--font-size='+str(size),'--margin=5','--background=f6eee1','--foreground=3a261c','--output-file='+str(p)]
  subprocess.run([*cmd,str(path),s],check=True)
  im=Image.open(p).convert('RGB')
  return im.resize((im.width*zoom,im.height*zoom),Image.Resampling.NEAREST) if zoom!=1 else im
 rows=[]
 for name,p,fid in items:
  left=[render(p,'WOOD TYPE 1876',54),render(p,'Wood Type & Letterpress',28)]
  right=[render(p,'WOOD TYPE 1876',24),render(p,'WOOD TYPE 1876',14,zoom=2),render(p,'München · Straße & Größe',19,lang='de')]
  h=max(sum(im.height for im in left),sum(im.height for im in right),120)+18
  rows.append((name,fid,left,right,h))
 x1=250;x2=x1+max(im.width for _,_,l,_,_ in rows for im in l)+25
 width=max(1400,x2+max(im.width for _,_,_,r,_ in rows for im in r)+26)
 img=Image.new('RGB',(width,105+sum(x[-1] for x in rows)+50),background);d=ImageDraw.Draw(img)
 d.text((25,16),'W18 / Tuscan lettering',font=head,fill=ink)
 d.text((x1,66),'54 px / 28 px • capitals and mixed case',font=body,fill=muted)
 d.text((x2,66),'24 px / 14 px (2× zoom) / 19 px German',font=body,fill=muted);y=105
 for name,fid,l,r,h in rows:
  d.text((25,y+9),name,font=label,fill=accent);d.text((25,y+37),roles[fid],font=body,fill=muted)
  for x,col in ((x1,l),(x2,r)):
   top=y
   for im in col:img.paste(im,(x,top));top+=im.height
  y+=h;d.line((25,y-3,width-25,y-3),fill=ruler,width=1)
 d.text((25,y+9),'Exact original Regular faces; no fallback or manufactured effect. Sample sizes are diagnostic, not final minima.',font=body,fill=muted)
 img.save(root/'Catalog/Specimens/Q18-tuscan.png',optimize=True)
 # Common large separated glyphs make the actual source geometry directly comparable.
 glyphs='AHRS2'
 details=[(name,fid,[render(p,c,114) for c in glyphs],render(p,'Aa 0O 1I €90',30)) for name,p,fid in items]
 cellwidths=[max(row[2][i].width for row in details)+20 for i in range(len(glyphs))]
 x=230;width=max(1100,x+sum(cellwidths)+28)
 rowheights=[max(170,max(im.height for im in r[2])+r[3].height+22) for r in details]
 img=Image.new('RGB',(width,110+sum(rowheights)+48),background);d=ImageDraw.Draw(img)
 d.text((25,16),'Q18 / Terminal, spur and counter anatomy',font=head,fill=ink);d.text((25,60),'Common original glyphs at 114 px; lower line at 30 px shows case, digits and currency coverage.',font=body,fill=muted)
 for c,w in zip(glyphs,cellwidths):
  d.text((x,88),c,font=body,fill=muted);x+=w
 y=110
 for (name,fid,ims,line),h in zip(details,rowheights):
  d.text((25,y+12),name,font=label,fill=accent);d.text((25,y+40),roles[fid],font=body,fill=muted)
  if fid=='ewert':d.text((25,y+65),'Euro not mapped',font=body,fill=muted)
  x=230;gh=max(im.height for im in ims)
  for im,w in zip(ims,cellwidths):
   img.paste(im,(x,y));x+=w
  img.paste(line,(230,y+gh+5));y+=h;d.line((25,y-3,width-25,y-3),fill=ruler,width=1)
 d.text((25,y+9),'Ewert lacks U+20AC: the euro position is blank in this exact-source render; no fallback.',font=body,fill=muted)
 img.save(root/'Catalog/Specimens/Q18-tuscan-anatomy.png',optimize=True)
