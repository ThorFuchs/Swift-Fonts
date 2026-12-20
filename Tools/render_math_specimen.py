#!/usr/bin/env python3
"""Independent LuaTeX/unicode-math visual witness from the four exact Regular OTFs.

No Swift runtime admission. The supplemental Lete Bold face is not a full math
font and is intentionally excluded from whole-formula composition.
"""
from pathlib import Path
import tempfile,subprocess,json,os,re,shutil,hashlib
from PIL import Image,ImageDraw,ImageFont,ImageChops
from fontTools.ttLib import TTFont
root=Path(__file__).resolve().parents[1]
FONTS=[
 ('STIX Two Math','stixtwomath/STIXTwoMath-Regular.otf'),
 ('IBM Plex Math','ibmplexmath/IBMPlexMath-Regular.otf'),
 ('Libertinus Math','libertinusmath/LibertinusMath-Regular.otf'),
 ('Lete Sans Math','letesansmath/LeteSansMath.otf')]
FORMULAE=[
 r'\left(\frac{1+\sqrt[3]{x^2+1}}{1-\frac{y}{z}}\right)^2\qquad\sum_{n=1}^{\infty}\frac{1}{n^2}=\frac{\pi^2}{6}',
 r'\int_{0}^{1}\frac{\symup{d}x}{1+x^2}=\frac{\pi}{4}\qquad\symbb{R}\supset\symbb{Q}\supset\symbb{Z}',
 r'\left\langle\begin{matrix} a & b\\ c & d\\ e & f\end{matrix}\right\rangle\qquad\widehat{ABCDEF}\quad\overbrace{a+b+c+d}^{n}',
 r'f_{i_j}^{\,2}+\symcal{L}(\alpha,\beta)\quad\xrightarrow[n\to\infty]{f\circ g}\quad\nabla\cdot\symbf{v}=0',
]
TEMPLATE=r'''\documentclass[14pt]{extarticle}
\usepackage[paperwidth=6.6in,paperheight=3.5in,margin=0.12in]{geometry}
\usepackage{amsmath}
\usepackage{unicode-math}
\setmathfont[Path=./]{candidate.otf}
\tracinglostchars=3
\pagestyle{empty}
\begin{document}
\begin{gather*}
FORMULA_ROWS
\end{gather*}
\end{document}
'''
def execute():
 background='#ffffff';ink='#26364a';muted='#566c80';accent='#365e83';rule='#d4dde5'
 head=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',30)
 label=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',22)
 body=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',15)
 rows=[];evidence=[]
 with tempfile.TemporaryDirectory(prefix='q19-math-') as tmp:
  tmp=Path(tmp);cache=tmp/'cache';cache.mkdir(); env={**os.environ,'TEXMFCACHE':str(cache),'TEXMFVAR':str(cache)}
  for i,(name,rel) in enumerate(FONTS):
   path=root/'Vendor/Fonts/math'/rel;ps=TTFont(path)['name'].getDebugName(6);folder=tmp/str(i);folder.mkdir();shutil.copyfile(path,folder/'candidate.otf')
   separator=' '+chr(92)*2+'[8pt]'+chr(10)
   (folder/'sample.tex').write_text(TEMPLATE.replace('FORMULA_ROWS',separator.join(FORMULAE)))
   r=subprocess.run(['lualatex','-no-shell-escape','-halt-on-error','-interaction=nonstopmode','sample.tex'],cwd=folder,env=env,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
   log=(folder/'sample.log').read_text(errors='replace') if (folder/'sample.log').exists() else r.stdout
   if r.returncode or 'Missing character:' in log:raise RuntimeError(name+'\n'+r.stdout[-3500:])
   info=subprocess.check_output(['pdffonts',str(folder/'sample.pdf')],text=True)
   names=[l.split()[0].split('+')[-1] for l in info.splitlines()[2:] if l.strip()]
   if not names or any(n!=ps for n in names):raise RuntimeError(f'{name}: unexpected PDF font(s) {names}, expected {ps}')
   if 'Overfull \\hbox' in log or 'Overfull \\vbox' in log:raise RuntimeError(name+' overfull box')
   pageinfo=subprocess.check_output(['pdfinfo',str(folder/'sample.pdf')],text=True);assert re.search(r'^Pages:\s+1$',pageinfo,re.M)
   subprocess.run(['pdftoppm','-r','150','-png','-singlefile',str(folder/'sample.pdf'),str(folder/'sample')],check=True)
   im=Image.open(folder/'sample.png').convert('RGB');bbox=ImageChops.difference(im,Image.new('RGB',im.size,'white')).getbbox();assert bbox
   # Only crop blank paper. Keep identical physical type size across all faces.
   im=im.crop((0,max(0,bbox[1]-5),im.width,min(im.height,bbox[3]+5)))
   rows.append((name,im))
   evidence.append({'family':name,'filename':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'expectedPostScriptName':ps,'pdfFonts':sorted(set(names)),'missingCharacterMessages':0,'overfullBoxes':0,'pages':1,'scope':'Independent LuaLaTeX/unicode-math sample; no alternate font observed in PDF; not Swift layout, exhaustive glyph or export proof.'})
  pad=28;w=max(im.width for _,im in rows)+pad*2;h=102+sum(im.height+59 for _,im in rows)+33
  img=Image.new('RGB',(w,h),background);d=ImageDraw.Draw(img);d.text((pad,17),'Q19 / Mathematical typesetting',font=head,fill=ink)
  d.text((pad,58),'Identical formulas · exact original Regular OTFs · independent LuaTeX witness',font=body,fill=muted)
  y=102
  for name,im in rows:
   d.text((pad,y),name,font=label,fill=accent);y+=32;img.paste(im,(pad,y));y+=im.height+12
   d.line((pad,y,w-pad,y),fill=rule,width=1);y+=15
  d.text((pad,y+3),'Lete Bold is a limited companion and is not included in full-formula composition.',font=body,fill=muted)
  img.save(root/'Catalog/Specimens/Q19-math-formulae.png',optimize=True)
 output={'schemaVersion':1,'tool':subprocess.check_output(['lualatex','--version'],text=True).splitlines()[0],'formulae':FORMULAE,'faces':evidence,'status':'FOUR_REGULAR_FORMULA_WITNESSES_PASS','qualification':'HOLD_SWIFT_NATIVE_AND_EXPORT'}
 (root/'Catalog/FontQA-Q19-luatex-reference.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(output,ensure_ascii=False))
if __name__=='__main__':execute()
