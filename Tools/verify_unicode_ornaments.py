#!/usr/bin/env python3
"""Dependency-free W22 integrity/semantic gate over existing R0 asset paths."""
import hashlib,json,xml.etree.ElementTree as ET
from pathlib import Path
ASSETS="Sources/Fonts/Resources/Fonts/Ornaments"
SOURCE="Vendor/Ornaments/R0/sources/NotoSansSymbols2-Regular.ttf"
LOCK="Catalog/OrnamentQA-Q22-classic.lock.json"
SOURCE_SHA="3ce38effdb615dd929c8b0f52768dfa2cd21f206e3824bc7df61e4074b41ae52"
FONT_SHA="fc11655cb19404b7cdbf8aa02742d3f031604ebc50ccd6a158842efac83f986d"
EXPECTED={0x2619,0x2766,0x2767,*range(0x273b,0x2747),*range(0x1f650,0x1f680)}
DEFAULT={c for c in EXPECTED if c<0x1f66c}
def need(ok,msg):
    if not ok:raise ValueError("Q22: "+msg)
def read(root,path):return json.loads((root/path).read_text(encoding="utf-8"))
def digests(path):
    b=path.read_bytes()
    return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"gitBlobSha":hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()}
def verify_classic(root):
    root=root.resolve();lock=read(root,LOCK);reg=read(root,ASSETS+"/ornaments.json")
    need(lock["version"]==1 and lock["family"]=="ornaments.classic","wrong lock")
    need(reg["schemaVersion"]==1 and reg["catalogVersion"]=="0.1.0","registry version changed")
    rows=[r for r in reg["ornaments"] if r["familyID"]=="ornaments.classic"]
    fams=[f for f in reg["families"] if f["id"]=="ornaments.classic"]
    need(len(fams)==1,"classic family missing/duplicate");f=fams[0]
    need(f["encoding"]=="unicode" and f["count"]==63 and f["sourceRelease"]=="NotoSansSymbols2-v2.008" and f["sourceFont"]=="sources/NotoSansSymbols2-Regular.ttf" and f["license"]=="OFL-1.1","family source policy changed")
    need(f["font"]=="fonts/OrnamentsClassic-Regular.ttf" and f["postScriptName"]=="OrnamentsClassic-Regular" and f["licenseFile"]=="licenses/Noto-OFL.txt","font identity changed")
    need(f["fontSHA256"]==FONT_SHA and f["sourceSHA256"]==SOURCE_SHA,"R0 pinned digest changed")
    need(len(rows)==63 and {r["codepoint"] for r in rows}==EXPECTED,"not exact 63-scalar inventory")
    need({r["codepoint"] for r in rows if r["defaultPicker"]}==DEFAULT,"default picker changed")
    need(len({r["id"] for r in reg["ornaments"]})==len(reg["ornaments"]),"duplicated ID")
    need(not EXPECTED&{r["codepoint"] for r in reg["ornaments"] if r["familyID"]!="ornaments.classic"},"cross-family scalar collision")
    expected={SOURCE,ASSETS+"/ornaments.json",ASSETS+"/"+f["font"],ASSETS+"/"+f["licenseFile"]}
    for r in rows:
        cp=r["codepoint"];id="ornament.classic."+format(cp,"x")
        need(r["id"]==id and r["scalar"]=="U+"+format(cp,"04X") and r["standardUnicode"] is True,"nonsemantic row")
        v="vectors/"+id+".svg";need(r["vector"]==v,"unexpected vector path")
        path=root/ASSETS/v;expected.add(ASSETS+"/"+v)
        need(digests(path)["sha256"]==r["vectorSHA256"],"vector digest mismatch "+id)
        el=ET.parse(path).getroot();need(el.tag=="{http://www.w3.org/2000/svg}svg" and list(el.attrib)==["viewBox"] and len(el)==1,"unsafe SVG structure")
        q=el[0];need(q.tag=="{http://www.w3.org/2000/svg}path" and set(q.attrib)=={"fill","fill-rule","d"} and q.attrib["fill"]=="currentColor" and q.attrib["fill-rule"]=="nonzero" and bool(q.attrib["d"]),"unsafe SVG path")
        x0,y0,x1,y1=r["metrics"]["boundsYUp"];vb=list(map(float,el.attrib["viewBox"].split()))
        need(vb==[x0,-y1,x1-x0,y1-y0] and vb[2]>0 and vb[3]>0,"vector bounds mismatch")
    actual={p.relative_to(root).as_posix() for p in (root/ASSETS/"vectors").glob("ornament.classic.*.svg")}
    need(actual=={p for p in expected if p.endswith(".svg")},"missing or unregistered classic SVG")
    files=lock["files"];need(len(files)==67 and {x["path"] for x in files}==expected,"lock membership mismatch")
    for e in files:
        p=(root/e["path"]).resolve();need(p.is_relative_to(root) and p.is_file(),"missing/unsafe file")
        need(digests(p)=={k:e[k] for k in ("bytes","sha256","gitBlobSha")},"byte identity mismatch "+e["path"])
    need(digests(root/SOURCE)["sha256"]==SOURCE_SHA and digests(root/ASSETS/f["font"])["sha256"]==FONT_SHA,"source/derived SHA mismatch")
    notice=(root/ASSETS/f["licenseFile"]).read_text(encoding="utf-8-sig").upper();need("SIL OPEN FONT LICENSE" in notice and "1.1" in notice,"missing original OFL notice")
    print("Q22_CLASSIC_PASS: 63 scalars, 43 default / 20 extended, 67 exact existing assets, zero ASCII/PUA")
if __name__=="__main__":verify_classic(Path(__file__).resolve().parents[1])
