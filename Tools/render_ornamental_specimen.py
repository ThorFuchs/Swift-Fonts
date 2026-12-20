#!/usr/bin/env python3
"""Render every input face without fallback. Missing cells intentionally empty, marked with dash."""
import json,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from fontTools.ttLib import TTFont
from inspect_ornamental_source import GROUPS
root=Path(__file__).resolve().parents[1]
bg="#f8f3e8"; fg="#302a25"; muted="#807369"; grid="#e2d9c8"
label=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf",13)
title=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",32)
header=ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf",19)
groups=["latinUpper","latinLower","westernInitials","greekUpper","digits","punctuation"]
cell=59;left=212;width=left+26*cell+24;h=91
def sheet(faces,output,heading):
 rows=len(faces)*len(groups)
 im=Image.new("RGB",(width,90+rows*h+len(faces)*34),bg); d=ImageDraw.Draw(im)
 d.text((24,16),heading,font=title,fill=fg);d.text((24,58),"Exact glyphs · no fallback · dash = unmapped · fixed 38 px reference",font=header,fill=muted)
 y=90
 for name,p in faces:
  with TTFont(p) as ft: cm=ft.getBestCmap()
  f=ImageFont.truetype(str(p),38)
  d.text((24,y+4),name,font=header,fill=fg);y+=34
  for k in groups:
   d.text((24,y+27),k,font=label,fill=muted)
   for i,c in enumerate(GROUPS[k]):
    x=left+i*cell
    d.rectangle((x,y,x+cell-1,y+h-5),outline=grid)
    d.text((x+cell//2,y+7),("1E9E" if c=="ẞ" else c),font=label,fill=muted,anchor="mt")
    if ord(c) not in cm or cm[ord(c)]==".notdef":
     d.text((x+cell//2,y+53),"—",font=label,fill=muted,anchor="mm")
    else:
     # Ink centered in each cell to compare visible form, not baseline placement.
     l,t,r,b=f.getbbox(c)
     d.text((x+(cell-r+l)/2-l,y+53-(b-t)/2-t),c,font=f,fill=fg)
   y+=h
 im.save(output,optimize=True)
if __name__=="__main__":
 if len(sys.argv)>1:
  pairs=[(Path(x).stem,Path(x)) for x in sys.argv[2:]]
  sheet(pairs,sys.argv[1],"W13 / reference only — SOURCE HOLD")
 else:
  base=root/"Vendor/Fonts/ornamental/cinzeldecorative"
  sheet([(p.stem,p) for p in sorted(base.glob("*.ttf"))],root/"Catalog/Specimens/Q13-ornamental.png","W13 / Cinzel Decorative — original native cuts")
