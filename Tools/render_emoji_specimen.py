#!/usr/bin/env python3
"""Comparative exact-font color specimen via hb-view. No system emoji fallback."""
import argparse
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw, ImageFont
from inspect_emoji_source import SAMPLES, run

PROBES = ["grinning","joy","fox","apple","woman-technologist-medium","rainbow-flag","germany","handshake-mixed","party","keycap-one"]
LABELS = ["Grin","Joy","Fox","Apple","ZWJ + tone","Rainbow flag","Germany","Mixed tones","Party","Keycap"]
def render(paths,out):
    labels={i:s for i,s,k in SAMPLES}
    w=1480; cw=128; left=170; rowh=142; top=113
    sheet=Image.new("RGB",(w,top+rowh*len(paths)+48),"#faf9f7")
    d=ImageDraw.Draw(sheet)
    title=ImageFont.load_default(size=30); small=ImageFont.load_default(size=16); namefont=ImageFont.load_default(size=20)
    d.text((24,23),"SWIFT FONTS  /  Q20 Emoji specimens",font=title,fill="#20252c")
    d.text((26,67),"Exact upstream binaries · HarfBuzz/Cairo reference · no system emoji fallback",font=small,fill="#53616d")
    for j,key in enumerate(PROBES):
        d.text((left+j*cw+cw/2,104),LABELS[j],font=small,fill="#50545b",anchor="ms")
    with TemporaryDirectory() as tmp:
        for i,(name,path) in enumerate(paths):
            samples={s["id"]:s for s in run(path)["colorWitness"]["samples"]}
            y=top+i*rowh
            d.rounded_rectangle((14,y,w-14,y+rowh-8),radius=10,fill="#ffffff",outline="#d9dde1")
            d.text((25,y+rowh/2-4),name,font=namefont,fill="#20252c",anchor="lm")
            for j,key in enumerate(PROBES):
                result=samples[key]["result"]
                if result=="MISSING_GLYPH":
                    d.text((left+j*cw+cw/2,y+(rowh-8)/2),"Missing",font=small,fill="#9b413a",anchor="mm")
                    continue
                p=Path(tmp)/"cell.png"
                subprocess.run(["hb-view","--font-size=70","--margin=5","--background=ffffff",f"--output-file={p}",str(path),labels[key]],check=True)
                im=Image.open(p).convert("RGB")
                # Crop only white margins and preserve the rendered pixel colors.
                from PIL import ImageChops
                bounds=ImageChops.difference(im,Image.new("RGB",im.size,"white")).getbbox()
                if not bounds: raise ValueError(f"Blank render for {name} {key}")
                im=im.crop(bounds)
                im.thumbnail((cw-20,92),Image.Resampling.LANCZOS)
                sheet.paste(im,(left+j*cw+(cw-im.width)//2,y+(rowh-8-im.height)//2))
                if result!="SINGLE_COLOR_GLYPH":
                    d.text((left+j*cw+cw/2,y+rowh-14),"Split run",font=small,fill="#9b413a",anchor="ms")
    d.text((26,top+rowh*len(paths)+18),"Reference only: Swift native display, VS15 policy, embedding and export remain separate gates.",font=small,fill="#53616d")
    sheet.save(out)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",required=True);p.add_argument("--font",nargs=2,action="append",required=True);a=p.parse_args()
    render(a.font,a.out)
