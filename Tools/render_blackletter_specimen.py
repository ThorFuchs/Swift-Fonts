#!/usr/bin/env python3
"""Compare exact W10 desktop files; sample default axis, no font fallback."""
from pathlib import Path
import subprocess,tempfile
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
bg='#fbf8f2';fg='#29323a'
header=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',20)
detail=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',17)
items=[('UnifrakturMaguntia','unifrakturmaguntia/UnifrakturMaguntia-Book.ttf'),('Pirata One','pirataone/PirataOne-Regular.ttf'),('UnifrakturCook','unifrakturcook/UnifrakturCook-Bold.ttf'),('Germania One','germaniaone/GermaniaOne-Regular.ttf'),('Grenze Gotisch','grenzegotisch/GrenzeGotisch[wght].ttf'),('Mala Tempora Currunt','malatemporacurrunt/MalaTemporaCurrunt.ttf')]
samples=[('Fraktur – Schrift & Geschichte',37,'de',None),('Straße Maß Wasser Schloss ſ s ß ẞ',26,'de',None),('Auflage Schiffahrt Kaufmann',26,'de','liga=0,hlig=0,dlig=0'),('Auflage Schiffahrt Kaufmann',26,'de','liga=1,hlig=1,dlig=1')]
with tempfile.TemporaryDirectory() as tmp:
 rows=[]
 for i,(name,path) in enumerate(items):
  ims=[]
  for j,(sample,size,lang,features) in enumerate(samples):
   p=Path(tmp)/f'{i}-{j}.png'
   cmd=['hb-view','--shapers=ot','--font-funcs=ot','--direction=ltr','--script=Latn','--language='+lang,'--font-size='+str(size),'--margin=10','--background=fbf8f2','--foreground=29323a','--output-file='+str(p)]
   if features:cmd.append('--features='+features)
   subprocess.run([*cmd,str(root/'Vendor/Fonts/blackletter'/path),sample],check=True)
   ims.append(Image.open(p).convert('RGB'))
  h=max(ims[0].height+ims[1].height+3,ims[2].height+ims[3].height+3,104)+14
  rows.append((name,ims,h))
 lw=max(i.width for _,ims,_ in rows for i in ims[:2]);rw=max(i.width for _,ims,_ in rows for i in ims[2:])
 left=270;right=left+lw+30;width=max(1250,right+rw+25);height=104+sum(h for _,_,h in rows)+10
 sheet=Image.new('RGB',(width,height),bg);d=ImageDraw.Draw(sheet)
 d.text((24,14),'W10 / Blackletter — six source-confirmed candidates',font=header,fill=fg)
 d.text((left,67),'Default · explicit long s and sharp s diagnostic',font=detail,fill='#6b625a')
 d.text((right,67),'Ligatures off (top) / on (bottom)',font=detail,fill='#6b625a')
 y=104
 for name,ims,h in rows:
  d.text((24,y+12),name,font=label,fill=fg)
  sheet.paste(ims[0],(left,y));sheet.paste(ims[1],(left,y+ims[0].height+3))
  sheet.paste(ims[2],(right,y));sheet.paste(ims[3],(right,y+ims[2].height+3))
  d.line((24,y+h-4,width-24,y+h-4),fill='#ded7cc',width=1)
  y+=h
 sheet.save(root/'Catalog/Specimens/Q10-blackletter-r1.png',optimize=True)
