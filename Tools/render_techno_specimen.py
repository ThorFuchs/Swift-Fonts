#!/usr/bin/env python3
"""Render exact-source Techno specimens without implicit font fallback."""
from pathlib import Path
import tempfile,subprocess,json
from PIL import Image,ImageDraw,ImageFont
from inspect_techno_source import TINY_PRESETS
root=Path(__file__).resolve().parents[1]
lock=json.loads((root/'Catalog/FontVendor-W16-techno.lock.json').read_text())
background='#111c29'; ink='#e1f4ec'; muted='#9fb7c3'; ruler='#365669'; accent='#79e0b3'
head=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',18)
body=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
items=[(fam['family'],x['font']['style'],root/lock['root']/fam['id']/x['filename'],fam['id']) for fam in lock['families'] if fam['id'] != 'dseg7classic' for x in fam['files'] if x['kind']=='font']
with tempfile.TemporaryDirectory() as tmp:
 seq=0
 def render(path,s,size,script='Latn',lang='en',coords=None,zoom=1):
  global seq
  seq+=1;p=Path(tmp)/f'{seq}.png'
  cmd=['hb-view','--shapers=ot','--font-funcs=ot','--direction=ltr','--script='+script,'--language='+lang,'--font-size='+str(size),'--margin=5','--background=111c29','--foreground=e1f4ec','--output-file='+str(p)]
  if coords:cmd.append('--variations='+','.join(f'{k}={v}' for k,v in coords.items()))
  subprocess.run([*cmd,str(path),s],check=True);im=Image.open(p).convert('RGB')
  return im.resize((im.width*zoom,im.height*zoom),Image.Resampling.NEAREST) if zoom!=1 else im
 rows=[]
 for name,style,p,fid in items:
  left=[render(p,'SYSTEM ONLINE / 1986',34),render(p,'Signal check · 12:34:56',20)]
  right=[render(p,'0O 1lI 2345 -08.5 +23°C',20),render(p,'München – Straße & Größe',17,'Latn','de'),render(p,'Καλημέρα κόσμε 2026!',17,'Grek','el')]
  h=max(sum(x.height for x in left),sum(x.height for x in right),88)+20;rows.append((name,style,left,right,h))
 x1=225;x2=x1+max(im.width for _,_,l,_,_ in rows for im in l)+25;width=max(1400,x2+max(im.width for _,_,_,r,_ in rows for im in r)+22)
 img=Image.new('RGB',(width,100+sum(x[-1] for x in rows)+62),background);d=ImageDraw.Draw(img)
 d.text((25,16),'W16 / Techno — exact source faces',font=head,fill=ink);d.text((x1,63),'34 / 20 px · display and label',font=body,fill=muted);d.text((x2,63),'20 / 17 px · digits, German, Greek (no fallback)',font=body,fill=muted)
 y=100
 for name,style,l,r,h in rows:
  d.text((25,y+9),name,font=label,fill=accent);d.text((25,y+35),style,font=body,fill=muted)
  for x,col in ((x1,l),(x2,r)):
   top=y
   for im in col:img.paste(im,(x,top));top+=im.height
  y+=h;d.line((25,y-3,width-25,y-3),fill=ruler,width=1)
 d.text((25,y+10),('DSEG7 Classic — see Q16-dseg7-classic.png' if any(f['id']=='dseg7classic' for f in lock['families']) else 'DSEG7 Classic — source acquisition HOLD; no binary represented'),font=label,fill=muted)
 img.save(root/'Catalog/Specimens/Q16-techno.png',optimize=True)
 # Pixel raster comparison and exact variable variations. Zoom pixels by 3x, no interpolation.
 pixel=[(name,style,p) for name,style,p,fid in items if fid in ('pressstart2p','tiny5','vt323')]
 sizes=(8,12,16,24); blocks=[(name,style,[render(p,'Aa 1238',size,zoom=3) for size in sizes]) for name,style,p in pixel]
 cols=[max(im.width for _,_,ims in blocks for im in [ims[i]])+20 for i in range(len(sizes))];w=max(1180,245+sum(cols)+25)
 tiny=next(p for _,style,p,fid in items if fid=='tiny5' and 'Italic' not in p.name)
 presets=[('Crisp/default',TINY_PRESETS[0]),('Rounded + bleed',TINY_PRESETS[1]),('Bleed + jitter',TINY_PRESETS[2])]
 pr=[(n,c,render(tiny,'SIGNAL 12:34',48,coords=c)) for n,c in presets]
 # Include variable extrema on both angular families.
 angular=[]
 for name,_,p,fid in items:
  if fid in ('oxanium','orbitron'):
   mins,maxs=(200,800) if fid=='oxanium' else (400,900)
   angular.append((name,mins,maxs,render(p,'SYSTEM 1986',31,coords={'wght':mins}),render(p,'SYSTEM 1986',31,coords={'wght':maxs})))
 bh=[max(im.height for im in b[2])+15 for b in blocks]
 h=105+sum(bh)+72+sum(max(72,x[2].height+12) for x in pr)+68+sum(max(a[3].height,a[4].height)+15 for a in angular)+25
 img=Image.new('RGB',(w,h),background);d=ImageDraw.Draw(img);d.text((25,16),'Q16 / Pixel grid and variable controls',font=head,fill=ink);d.text((25,58),'Exact glyphs · sampled pixel sizes at 3× nearest-neighbor enlargement',font=body,fill=muted)
 x=245
 for size,c in zip(sizes,cols):d.text((x,82),f'{size} px',font=label,fill=accent);x+=c
 y=105
 for (name,style,ims),height in zip(blocks,bh):
  d.text((25,y+8),name+' · '+style,font=label,fill=ink);x=245
  for im,c in zip(ims,cols):img.paste(im,(x,y));x+=c
  y+=height;d.line((25,y-2,w-25,y-2),fill=ruler,width=1)
 d.text((25,y+13),'Tiny5 2.007 · explicit variable presets (48 px)',font=label,fill=accent);y+=50
 for name,coords,im in pr:
  d.text((25,y+5),name,font=label,fill=ink);d.text((25,y+29),' '.join(f'{k}={v}' for k,v in coords.items()),font=body,fill=muted);img.paste(im,(500,y));y+=max(72,im.height+12)
 d.line((25,y,w-25,y),fill=ruler,width=1);d.text((25,y+12),'Angular display weights · declared extrema (31 px)',font=label,fill=accent);y+=43
 for name,a,b,ma,mb in angular:
  d.text((25,y+8),name,font=label,fill=ink);d.text((25,y+31),f'wght {a} / {b}',font=body,fill=muted);img.paste(ma,(245,y));img.paste(mb,(max(245+ma.width+20,730),y));y+=max(ma.height,mb.height)+15
 img.save(root/'Catalog/Specimens/Q16-techno-controls.png',optimize=True)
