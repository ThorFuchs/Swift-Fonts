#!/usr/bin/env python3
"""Exact-source W21 reference specimens; Pango mixed paragraph layout, no fallback."""
import argparse,hashlib,html,json,os,subprocess,tempfile
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
from inspect_language_source import RTL,CJK,HAN_PROBE,cjk
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--root',type=Path,default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--label-font',required=True)
    args=parser.parse_args();root=args.root.resolve()
    vendor=root/'Vendor/Fonts/language'
    sections=[]; mixed_evidence=[]
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        for kind in ('arabic','hebrew'):
            family='IBM Plex Sans '+kind.title()
            directory=vendor/('ibm-plex-sans-'+kind)
            path=next(directory.glob('*-Regular.otf'))
            conf=tmp/(kind+'.conf');conf.write_text(f'<fontconfig><dir>{html.escape(str(directory))}</dir><cachedir>{html.escape(str(tmp/kind))}</cachedir></fontconfig>')
            env={**os.environ,'FONTCONFIG_FILE':str(conf),'PANGOCAIRO_BACKEND':'fc'}
            resolved=subprocess.check_output(['fc-match','-f','%{file}',family+':style=Regular'],env=env,text=True)
            assert Path(resolved).resolve()==path.resolve(),resolved
            sections.append(('section',family,None))
            for key,txt in RTL[kind]['samples']:
                if key not in ('airport','marked'):continue
                target=tmp/(kind+'-'+key+'.png')
                subprocess.run(['hb-view','--font-size=54','--margin=10','--background=ffffff','--foreground=202d37','--direction=rtl','--script='+RTL[kind]['script'],'--language='+RTL[kind]['lang'],'--output-file='+str(target),str(path),txt],check=True)
                sections.append(('sample',key,Image.open(target).convert('RGB')))
            for i,(direction,txt) in enumerate(RTL[kind]['mixed']):
                target=tmp/(kind+'-mixed-'+str(i)+'.png'); serialized=target.with_suffix('.json')
                subprocess.run(['pango-view','--no-display','--font='+family+' 32','--margin=8','--language='+RTL[kind]['lang'],'--markup','--text=<span fallback="false">'+html.escape(txt)+'</span>','--output='+str(target),'--serialize-to='+str(serialized),*(['--rtl','--no-auto-dir'] if direction=='rtl' else ['--no-auto-dir'])],check=True,env=env)
                result=json.loads(serialized.read_text()); output=result['output']; assert output['unknown-glyphs']==0
                runs=[r for l in output['lines'] for r in l['runs']]; sha=hashlib.sha256(path.read_bytes()).hexdigest()
                assert all(r['font']['checksum']==sha for r in runs),(kind,i,runs)
                mixed_evidence.append({'family':family,'logicalText':txt,'direction':direction,'unknownGlyphs':output['unknown-glyphs'],'sourceSha256':sha,'runs':[{'text':r['text'],'bidiLevel':r['bidi-level'],'font':r['font'],'glyphs':r['glyphs']} for r in runs]})
                sections.append(('sample','mixed '+direction+(' / isolate' if i==2 else ''),Image.open(target).convert('RGB')))
        cjkdir=vendor/'adobe-source-han-sans'
        if (cjkdir/'SourceHanSans-Regular.ttc').exists():
            for weight in ('Regular','Bold'):
                cjkpath=cjkdir/('SourceHanSans-'+weight+'.ttc')
                sections.append(('section','Adobe Source Han Sans — '+weight+' / locale selection',None))
                evidence=cjk(cjkpath)
                for loc,spec in CJK.items():
                    face=next(f for f in evidence['faces'] if f['targetLocale']==loc)
                    # Label and Han comparison use separate explicitly itemized
                    # script runs: especially Hangul vs Han for ko.
                    images=[]
                    for key,txt,script in [('label',spec['label'],spec['script']),('han',HAN_PROBE,'hani')]:
                        target=tmp/(weight+'-'+loc+'-'+key+'.png')
                        subprocess.run(['hb-view','--font-size=40','--margin=8','--background=ffffff','--foreground=202d37','--direction=ltr','--script='+script,'--language='+loc,'--face-index='+str(face['faceIndex']),'--output-file='+str(target),str(cjkpath),txt],check=True)
                        images.append(Image.open(target).convert('RGB'))
                    im=Image.new('RGB',(sum(i.width for i in images)+28,max(i.height for i in images)),'white')
                    im.paste(images[0],(0,(im.height-images[0].height)//2));im.paste(images[1],(images[0].width+28,(im.height-images[1].height)//2))
                    sections.append(('sample',loc+' / face '+str(face['faceIndex']),im))
            sections.append(('section','Halfwidth faces 5–9 per collection retained as source, not selected',None))
        else:sections.append(('section','Adobe Source Han Sans — source acquisition HOLD',None))
        width=1360; labelwidth=225; font=ImageFont.truetype(args.label_font,22); title=ImageFont.truetype(args.label_font,35); small=ImageFont.truetype(args.label_font,19); sectionfont=ImageFont.truetype(args.label_font,27)
        blocks=[]
        for kind,label,im in sections:
            if im is not None:
                if im.width>width-labelwidth-80:im=im.resize((width-labelwidth-80,round(im.height*(width-labelwidth-80)/im.width)))
                h=max(78,im.height+18)
            else:h=68
            blocks.append((kind,label,im,h))
        height=142+sum(b[3] for b in blocks)+55
        sheet=Image.new('RGB',(width,height),'#f4f3ef');d=ImageDraw.Draw(sheet)
        d.text((40,28),'W21  /  LANGUAGE EXTENSIONS',font=title,fill='#20323b')
        d.text((42,78),'Exact source faces · HarfBuzz script runs · Pango bidi reference · no native/export certification',font=small,fill='#495c66')
        y=125
        for kind,label,im,h in blocks:
            if kind=='section':d.line((40,y+5,width-40,y+5),fill='#bcc5c4',width=2);d.text((42,y+20),label,font=sectionfont,fill='#20323b')
            else:
                d.text((42,y+20),label,font=font,fill='#4e656a')
                d.rectangle((labelwidth+24,y+4,width-40,y+h-5),fill='white')
                sheet.paste(im,(labelwidth+32,y+(h-im.height)//2))
            y+=h
        d.text((42,y+18),'Source-only qualification. No synthesized glyphs, manual bidi reversal or system fallback.',font=small,fill='#495c66')
        args.output.parent.mkdir(exist_ok=True,parents=True);sheet.save(args.output); (args.output.parent.parent/'FontQA-Q21-pango-reference.json').write_text(json.dumps({'pangoVersion':subprocess.check_output(['pango-view','--version'],text=True).strip(),'backend':'Fontconfig / FreeType / Cairo','references':mixed_evidence},ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
