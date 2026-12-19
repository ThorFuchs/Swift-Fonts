from pathlib import Path
import subprocess,tempfile
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parents[1]
items=[('Sedgwick Ave · TTF','sedgwickave/SedgwickAve-Regular.ttf'),('Bubblez · Regular TTF','bubblezgraffiti/BubblezGraffiti-Regular.ttf'),('Bubblez · Regular OTF','bubblezgraffiti/BubblezGraffiti-Regular.otf'),('Bubblez · Italic TTF','bubblezgraffiti/BubblezGraffiti-Italic.ttf'),('Bubblez · Italic OTF','bubblezgraffiti/BubblezGraffiti-Italic.otf'),('Graffiti Treat · main','graffititreat/Graffiti Treat.otf'),('Graffiti Treat · Front','graffititreat/Graffiti Treat Front.otf'),('Graffiti Treat · Back','graffititreat/Graffiti Treat Back.otf'),('Rubik Spray Paint','rubikspraypaint/RubikSprayPaint-Regular.ttf')]
samples=[('CITY WALLS / Street Art 24!',33,'Latn','en'),('Straßenkunst – München 2026!',25,'Latn','de'),('Aa Bb Ee Ii Ll Oo 0O 1lI 2345',25,'Latn','en'),('#%& [ ] { } \\ ~ ẞ Ä Ö Ü',22,'Latn','de')]
bg='#fbf8f2';fg='#29323a'
header=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',19)
detail=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',18)
with tempfile.TemporaryDirectory() as tmp:
 rows=[]
 for i,(name,path) in enumerate(items):
  ims=[]
  for j,(sample,size,script,lang) in enumerate(samples):
   p=Path(tmp)/f'{i}-{j}.png'
   cmd=['hb-view','--shapers=ot','--font-funcs=ot','--direction=ltr','--script='+script,'--language='+lang,'--font-size='+str(size),'--margin=10','--background=fbf8f2','--foreground=29323a','--output-file='+str(p)]
   subprocess.run([*cmd,str(root/'Vendor/Fonts/graffiti'/path),sample],check=True)
   ims.append(Image.open(p).convert('RGB'))
  h=max(ims[0].height+ims[1].height+4,ims[2].height+ims[3].height+4,90)+16
  rows.append((name,ims,h))
 lw=max(i.width for _,ims,_ in rows for i in ims[:2]);rw=max(i.width for _,ims,_ in rows for i in ims[2:])
 left=270;right=left+lw+20;width=max(1400,right+rw+25);height=104+sum(h for _,_,h in rows)+10
 sheet=Image.new('RGB',(width,height),bg);d=ImageDraw.Draw(sheet)
 d.text((24,14),'W09 / Graffiti — all original desktop font files',font=header,fill=fg)
 d.text((left,66),'Headline · smaller German specimen',font=detail,fill='#6b625a')
 d.text((right,66),'Case/digit contrast · punctuation missing-glyph diagnostic',font=detail,fill='#6b625a')
 y=104
 for name,ims,h in rows:
  d.text((24,y+12),name,font=label,fill=fg)
  sheet.paste(ims[0],(left,y));sheet.paste(ims[1],(left,y+ims[0].height+4))
  sheet.paste(ims[2],(right,y));sheet.paste(ims[3],(right,y+ims[2].height+4))
  d.line((24,y+h-4,width-24,y+h-4),fill='#ded7cc',width=1)
  y+=h
 sheet.save(root/'Catalog/Specimens/Q09-graffiti.png')
# Explicit local FreeType/Pillow layer overlay proof with shared baseline and origin.
fonts={k:ImageFont.truetype(str(root/'Vendor/Fonts/graffiti/graffititreat'/name),90) for k,name in [('main','Graffiti Treat.otf'),('back','Graffiti Treat Back.otf'),('front','Graffiti Treat Front.otf')]}
msg='Street Art 24!'
im=Image.new('RGB',(1480,325),bg);d=ImageDraw.Draw(im)
d.text((24,18),'Graffiti Treat — experimental two-color layer overlay',font=header,fill=fg)
d.text((24,62),'Same baseline, same origin, Back then Front; exact original files (Pillow/FreeType).',font=detail,fill=fg)
d.text((24,100),'Original main face',font=detail,fill=fg)
d.text((760,100),'Layer witness: back (indigo), front (coral)',font=detail,fill=fg)
d.text((24,265),msg,font=fonts['main'],anchor='ls',fill=fg)
d.text((760,265),msg,font=fonts['back'],anchor='ls',fill='#20375a')
d.text((760,265),msg,font=fonts['front'],anchor='ls',fill='#db6e45')
for k,f in fonts.items():print(k,d.textbbox((0,0),msg,font=f,anchor='ls'),f.getlength(msg))
im.save(root/'Catalog/Specimens/Q09-graffiti-layer-witness.png')
