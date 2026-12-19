#!/usr/bin/env python3
"""Actual font binary specimen. Labels use an installed UI font, glyphs use subsets."""
from pathlib import Path
import json, math
from PIL import Image,ImageFont,ImageDraw
from build import ROOT
D=json.loads((ROOT/"ornaments.json").read_text())
UI="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def ui(size,b=False):return ImageFont.truetype(BOLD if b else UI,size)
W=1500; M=54; COLUMNS=7; G=12; CW=(W-2*M-(COLUMNS-1)*G)//COLUMNS; RH=138
sections=[]
for fam in D["families"]:
    glyphs=[r for r in D["ornaments"] if r["familyID"]==fam["id"]]
    sections.append((fam,glyphs))
H=164+sum(91+math.ceil(len(rows)/COLUMNS)*(RH+G)+42 for _,rows in sections)+86
im=Image.new("RGB",(W,H),"#f6f3eb"); d=ImageDraw.Draw(im)
d.text((M,38),"Ornaments",font=ui(62,True),fill="#28241f")
d.text((M,116),"103 source-faithful glyphs  /  three OpenType families  /  R0",font=ui(24),fill="#62594e")
Y=180
for fam,rows in sections:
    d.line((M,Y-14,W-M,Y-14),fill="#c9c0af",width=2)
    d.text((M,Y+2),fam["displayName"],font=ui(34,True),fill="#27221d")
    d.text((W-M,Y+10),str(len(rows))+" glyphs",font=ui(22),fill="#62594e",anchor="ra")
    d.text((M,Y+50),fam["sourceRelease"]+"  •  "+("Unicode" if fam["encoding"]=="unicode" else "Private Use Area"),font=ui(19),fill="#62594e")
    Y+=91
    for i,r in enumerate(rows):
        x=M+(i%COLUMNS)*(CW+G);y=Y+(i//COLUMNS)*(RH+G)
        d.rounded_rectangle((x,y,x+CW,y+RH),radius=8,fill="#fffdf8",outline="#e3ddd1",width=1)
        char=chr(r["codepoint"]);z=76
        while True:
            gf=ImageFont.truetype(str(ROOT/fam["font"]),z,layout_engine=ImageFont.Layout.BASIC)
            b=d.textbbox((0,0),char,font=gf)
            if (b[2]-b[0]<=CW-28 and b[3]-b[1]<=86) or z<=12:break
            z-=1
        d.text((x+(CW-b[2]+b[0])/2-b[0],y+53-(b[3]+b[1])/2),char,font=gf,fill="#25211d")
        d.text((x+CW/2,y+109),r["scalar"],font=ui(20),fill="#4b453c",anchor="mt")
    Y+=math.ceil(len(rows)/COLUMNS)*(RH+G)+42
d.line((M,Y,W-M,Y),fill="#c9c0af",width=2)
d.text((M,Y+27),"Derived from Noto Sans Symbols 2, Junicode and Foglihten No07 · SIL OFL 1.1",font=ui(18),fill="#62594e")
im.save(ROOT/"Ornament-Specimens.png",optimize=True)
print(im.size)
