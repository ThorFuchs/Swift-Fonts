#!/usr/bin/env python3
"""Dependency-free W23 custody and private-use identity gate over R0 assets."""
import json, math, xml.etree.ElementTree as ET
from pathlib import Path
from verify_unicode_ornaments import ASSETS, EXPECTED as CLASSIC, digests
LOCK="Catalog/OrnamentQA-Q23-pua.lock.json"
CONFIG={
 "ornaments.historical":{
  "slug":"historical","source":"Junicode-Regular.ttf","font":"OrnamentsHistorical-Regular.ttf","ps":"OrnamentsHistorical-Regular",
  "notice":"Junicode-OFL.txt","release":"v2.226","sourceSHA256":"1cf12039709603afe6aa2ae9d0910c11ed9b2b1bd975b38f04290a42d1821552",
  "fontSHA256":"706df427227ec54766b0f854994a69649b3d5207d81e3b8daa8fe51faca031a5",
  "scalars":{0xe270,0xe27d,0xe670,0xe67d,0xe68a,0xe736,0xe8b0,0xe8b1,*range(0xef90,0xef9d),0xef9f,0xf011,0xf014,0xf018,0xf019,0xf01b,0xf01d,0xf01e}
 },
 "ornaments.flourish":{
  "slug":"flourish","source":"FoglihtenNo07.otf","font":"OrnamentsFlourish-Regular.otf","ps":"OrnamentsFlourish-Regular",
  "notice":"Foglihten-OFL.txt","release":"0.871","sourceSHA256":"51a7ae0119fc874e425df341f5535ab2a81576176041780a9792e9e28f400302",
  "fontSHA256":"078aa04ef97b301c09edd5ebc4f115587c872b0305133544af0fcbe8f9e81029",
  "scalars":set(range(0xe0f5,0xe100))
 }
}
def need(ok,msg):
    if not ok:raise ValueError("Q23: "+msg)
def read(root,path):return json.loads((root/path).read_text(encoding="utf-8"))
def source_path(c):return "Vendor/Ornaments/R0/sources/"+c["source"]
def verify_pua(root):
    root=root.resolve();lock=read(root,LOCK);reg=read(root,ASSETS+"/ornaments.json")
    need(lock["version"]==1 and lock["families"]==list(CONFIG),"unexpected lock identity")
    need(reg["schemaVersion"]==1 and reg["catalogVersion"]=="0.1.0","registry version changed")
    need(len(reg["ornaments"])==103 and len({r["id"] for r in reg["ornaments"]})==103,"registry count/ID collision")
    need(len({r["codepoint"] for r in reg["ornaments"]})==103,"cross-family scalar collision")
    need({f["id"] for f in reg["families"]}=={"ornaments.classic",*CONFIG} and len(reg["families"])==3,"unexpected family identities")
    need({r["codepoint"] for r in reg["ornaments"] if r["familyID"]=="ornaments.classic"}==CLASSIC,"Classic inventory changed")
    expected={ASSETS+"/ornaments.json"};pua=set()
    for fid,c in CONFIG.items():
        f=next(f for f in reg["families"] if f["id"]==fid);rows=[r for r in reg["ornaments"] if r["familyID"]==fid]
        cps=c["scalars"]
        need(f["encoding"]=="privateUse" and f["count"]==len(cps) and f["sourceRelease"]==c["release"] and f["sourceFont"]=="sources/"+c["source"] and f["license"]=="OFL-1.1","family source policy changed "+fid)
        need(f["font"]=="fonts/"+c["font"] and f["postScriptName"]==c["ps"] and f["licenseFile"]=="licenses/"+c["notice"],"font identity changed "+fid)
        need(f["sourceSHA256"]==c["sourceSHA256"] and f["fontSHA256"]==c["fontSHA256"],"R0 digest changed "+fid)
        need(len(rows)==len(cps) and {r["codepoint"] for r in rows}==cps,"unexpected PUA inventory "+fid)
        need(not pua&cps and not CLASSIC&cps and all(0xe000<=cp<=0xf8ff for cp in cps),"PUA scope violation")
        pua|=cps
        for r in rows:
            cp=r["codepoint"];id="ornament."+c["slug"]+"."+format(cp,"x")
            need(r["id"]==id and r["scalar"]=="U+"+format(cp,"04X") and r["standardUnicode"] is False and r["defaultPicker"] is True,"non-private or non-stable row "+id)
            v="vectors/"+id+".svg";need(r["vector"]==v,"unexpected vector path")
            path=root/ASSETS/v;expected.add(ASSETS+"/"+v)
            need(digests(path)["sha256"]==r["vectorSHA256"],"vector digest mismatch "+id)
            el=ET.parse(path).getroot();need(el.tag=="{http://www.w3.org/2000/svg}svg" and list(el.attrib)==["viewBox"] and len(el)==1,"unsafe SVG structure")
            q=el[0];need(q.tag=="{http://www.w3.org/2000/svg}path" and set(q.attrib)=={"fill","fill-rule","d"} and q.attrib["fill"]=="currentColor" and q.attrib["fill-rule"]=="nonzero" and bool(q.attrib["d"]),"unsafe SVG path")
            x0,y0,x1,y1=r["metrics"]["boundsYUp"];vb=list(map(float,el.attrib["viewBox"].split()))
            # R0 emits the viewBox rounded to eight decimal places. Preserve
            # that exact byte representation and compare geometric bounds
            # within the quantization error, not machine float equality.
            target=[x0,-y1,x1-x0,y1-y0]
            need(len(vb)==4 and all(math.isfinite(a) and abs(a-b)<=5.1e-9 for a,b in zip(vb,target)) and vb[2]>0 and vb[3]>0,"vector bounds mismatch")
        src=source_path(c);dst=ASSETS+"/fonts/"+c["font"];notice=ASSETS+"/licenses/"+c["notice"]
        expected.update((src,dst,notice))
        need(digests(root/src)["sha256"]==c["sourceSHA256"] and digests(root/dst)["sha256"]==c["fontSHA256"],"source/derived SHA mismatch")
        license_text=(root/notice).read_text(encoding="utf-8-sig").upper()
        need("SIL OPEN FONT LICENSE" in license_text and "1.1" in license_text,"missing original OFL notice")
        actual={p.relative_to(root).as_posix() for p in (root/ASSETS/"vectors").glob("ornament."+c["slug"]+".*.svg")}
        need(actual=={p for p in expected if p.endswith(".svg") and "/ornament."+c["slug"]+"." in p},"missing or unregistered PUA SVG")
    need(len(pua)==40,"PUA total mismatch")
    files=lock["files"];need(len(files)==47 and {x["path"] for x in files}==expected,"lock membership mismatch")
    for e in files:
        p=(root/e["path"]).resolve();need(p.is_relative_to(root) and p.is_file(),"missing/unsafe file")
        need(digests(p)=={k:e[k] for k in ("bytes","sha256","gitBlobSha")},"byte identity mismatch "+e["path"])
    print("Q23_PUA_PASS: 29 Historical + 11 Flourish, 40 disjoint BMP PUA scalars, 47 exact existing assets, zero public Unicode mappings")
if __name__=="__main__":verify_pua(Path(__file__).resolve().parents[1])
