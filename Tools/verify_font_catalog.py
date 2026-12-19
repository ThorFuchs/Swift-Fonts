#!/usr/bin/env python3
"""Dependency-free R1 multi-wave source custody and registry verification."""
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))
def require(ok, message):
    if not ok:
        raise ValueError(message)
def contained(path):
    p = (ROOT / path).resolve()
    require(p.is_relative_to(ROOT), f"Path escapes repository: {path}")
    return p
def part(s):
    require(isinstance(s,str) and s not in ("",".","..") and "/" not in s and "\\" not in s, f"Unsafe path component {s}")
    return s
def hashformat(value,n):
    return isinstance(value,str) and re.fullmatch(r"[a-f0-9]{"+str(n)+r"}",value) is not None

def verify_wave(lock_path, custody):
    lock = read(lock_path)
    wave = lock["wave"]
    require(re.fullmatch(r"FV-W\d\d",wave),f"Invalid wave {wave}")
    category=part(lock["category"])
    require(lock_path==f"Catalog/FontVendor-{wave[3:]}-{category}.lock.json","Wave lock name mismatch")
    require(lock["root"]==f"Vendor/Fonts/{category}",f"Unexpected custody root {lock['root']}")
    transfer = read(f"Catalog/FontVendor-{wave[3:]}-transfer.json")
    require(lock["version"] in (1,2),f"Unknown lock version {wave}")
    if lock["version"]==2:
        require(lock["sources"]==transfer["sources"],f"Source list mismatch {wave}")
    else:
        require(lock["sourceCommit"]==transfer["sourceCommit"],f"Source commit mismatch {wave}")
    expected={}
    selectors=set()
    font_count=total_bytes=font_bytes=0
    for family in lock["families"]:
        selector=family["selector"]
        require(selector not in selectors,f"Duplicate selector in wave {wave}: {selector}")
        selectors.add(selector)
        require(selector in custody,f"Missing source custody row: {selector}")
        row=custody[selector]
        source=row["sourceCustody"]
        fid=part(family["id"])
        require(row["category"]==category and row["family"]==family["family"],f"Source family mismatch {selector}")
        require(source["status"]==wave[3:]+"_SOURCE_VERIFIED" and source["lock"]==lock_path and source["directory"]==f"{lock['root']}/{fid}",f"Source reference mismatch {selector}")
        require(source["license"]==family["license"],f"License mismatch {selector}")
        require(any(f["kind"]=="license" for f in family["files"]), f"No original license: {fid}")
        if lock["version"]==2:
            origin=family["origin"]
            require(hashformat(origin["commit"],40) and source["upstreamCommit"]==origin["commit"] and source["upstreamRepository"]==origin["repository"], f"Origin mismatch {selector}")
            require(any(s["type"]==origin["type"] and s["repository"]==origin["repository"] and s["commit"]==origin["commit"] for s in lock["sources"]),f"Unlisted origin {selector}")
            if origin["type"]=="releaseArchive":
                require(hashformat(origin["archiveSha256"],64) and source["archiveSha256"]==origin["archiveSha256"] and source["upstreamRelease"]==origin["release"], f"Release archive mismatch {selector}")
            elif origin["type"]=="gitArchive":
                require(hashformat(origin["archiveSha256"],64) and source["archiveSha256"]==origin["archiveSha256"] and origin.get("archiveURL"),f"Git snapshot archive mismatch {selector}")
            else:require(origin["type"]=="gitTree",f"Unknown source type {selector}")
        family_fonts=0
        for f in family["files"]:
            relative=f"{lock['root']}/{fid}/{part(f['filename'])}"
            require(relative not in expected,f"Duplicate file {relative}")
            expected[relative]=f
            data=contained(relative).read_bytes()
            git_header=f"blob {len(data)}\0".encode()
            require(len(data)==f["bytes"],f"Size mismatch {relative}")
            require(hashlib.sha256(data).hexdigest()==f["sha256"],f"SHA256 mismatch {relative}")
            require(hashlib.sha1(git_header+data).hexdigest()==f["gitBlobSha"],f"Git blob mismatch {relative}")
            if lock["version"]==2:
                notice_origin=origin.get("noticeSource")
                if f["originType"]=="gitTree" and origin["type"]=="releaseArchive":
                    require(f["kind"] in ("license","metadata","notice") and notice_origin is not None, f"Unexpected tree-origin file in archive {relative}")
                    require(notice_origin=={"type":"gitTree","repository":origin["repository"],"commit":origin["commit"]}, f"Notice source differs from release tag {relative}")
                    require(notice_origin in lock["sources"], f"Undeclared notice source {relative}")
                    require(f["url"].endswith("/"+origin["commit"]+"/"+f["sourcePath"]),f"Unpinned notice URL {relative}")
                else:
                    require(f["originType"]==origin["type"],f"File origin mismatch {relative}")
                if f["originType"]=="gitTree":
                    require(f["gitBlobSha"]==f["upstreamGitBlobSha"],f"Upstream blob mismatch {relative}")
                else:
                    require(f["archiveSha256"]==origin["archiveSha256"] and f["archiveMember"]==f["sourcePath"],f"Archive member mismatch {relative}")
            total_bytes+=len(data)
            if f["kind"]=="font":
                require("font" in f,f"Font metadata missing {relative}")
                family_fonts+=1
                font_count+=1
                font_bytes+=len(data)
        require(family_fonts>0 and source["files"]==family_fonts,f"Source file count mismatch {selector}")
    actual={p.relative_to(ROOT).as_posix() for p in contained(lock["root"]).rglob("*") if p.is_file()}
    require(set(expected)==actual,f"Unlisted/missing {wave} source file")
    evidence={e["path"]:e for e in transfer["files"]}
    require(len(evidence)==len(transfer["files"]) and set(evidence)==set(expected),f"Transfer evidence incomplete {wave}")
    for path,f in expected.items():
        el=evidence[path]
        require(el["sha256"]==f["sha256"] and el["sha"]==f["gitBlobSha"] and el["bytes"]==f["bytes"] and el["ok"],f"Transfer evidence mismatch {path}")
        if lock["version"]==2:
            require(el["originType"]==f["originType"],f"Transfer origin mismatch {path}")
            if f["originType"] in ("releaseArchive","gitArchive"):
                require(el["archiveSha256"]==f["archiveSha256"],f"Transfer archive mismatch {path}")
            else:require(el["upstreamGitBlobSha"]==f["upstreamGitBlobSha"],f"Transfer upstream blob mismatch {path}")
    counts=(len(lock["families"]),len(expected),font_count,total_bytes,font_bytes)
    require(counts==tuple(lock["counts"][k] for k in ("families","files","fontFiles","bytes","fontBytes")),f"Counts mismatch {wave}")
    return selectors,counts

def verify_alternatives(rows):
    references={r["qualification"]["preferredAlternative"]["lock"]:r for r in rows if "preferredAlternative" in r["qualification"]}
    locks={p.relative_to(ROOT).as_posix() for p in (ROOT/"Catalog").glob("FontAlternative-*.lock.json")}
    require(locks==set(references),"Alternative reference mismatch")
    used=set()
    for path in sorted(locks):
        lock=read(path); row=references[path]; origin=lock["origin"]
        require(lock["version"]==1 and lock["selector"]==row["selector"],"Alternative selector mismatch")
        require(lock["status"]==row["qualification"]["preferredAlternative"]["status"]=="USER_PREFERRED_COMPARISON_CANDIDATE_RUNTIME_HOLD","Alternative status mismatch")
        require(lock["name"]==row["qualification"]["preferredAlternative"]["name"],"Alternative name mismatch")
        root=lock["root"]
        require(root.startswith("Vendor/Alternatives/") and contained(root).is_relative_to(ROOT/"Vendor/Alternatives"),"Unsafe alternative root")
        require(origin["type"]=="gitTree" and hashformat(origin["commit"],40),"Alternative origin mismatch")
        require(any(f["kind"]=="license" for f in lock["files"]),"Alternative original license missing")
        files=set(); fonts=total=0
        for f in lock["files"]:
            rel=root+"/"+part(f["filename"]); require(rel not in used,"Alternative duplicate")
            used.add(rel);files.add(rel)
            data=contained(rel).read_bytes()
            require(f["sourcePath"]==origin["sourceDirectory"]+"/"+f["filename"] and f["originType"]=="gitTree","Alternative source path mismatch")
            require(len(data)==f["bytes"] and hashlib.sha256(data).hexdigest()==f["sha256"],"Alternative file digest mismatch")
            require(hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==f["gitBlobSha"]==f["upstreamGitBlobSha"],"Alternative upstream blob mismatch")
            fonts+=f["kind"]=="font"; total+=len(data)
        require(files=={p.relative_to(ROOT).as_posix() for p in contained(root).rglob("*") if p.is_file()},"Alternative file set mismatch")
        require((len(files),fonts,total)==tuple(lock["counts"][k] for k in ("files","fontFiles","bytes")),"Alternative counts mismatch")
        print(f"ALTERNATIVE_PASS {lock['name']}: {fonts} font(s), {len(files)} exact files; target count unchanged")
    require(used=={p.relative_to(ROOT).as_posix() for p in (ROOT/"Vendor/Alternatives").rglob("*") if p.is_file()},"Untracked alternative bytes")

def main():
    cat=read("Catalog/FontCatalog-R1.json")
    manifest=read("Sources/Fonts/Resources/Fonts/manifest.json")
    rows=cat["entries"]
    ids={x["id"] for x in rows}
    selectors={x["selector"] for x in rows}
    require(len(rows)==len(ids)==len(selectors)==cat["counts"]["targetFamilies"],"Family or selector duplicate / incorrect count")
    categories={x["id"] for x in cat["categories"]}
    require(len(categories)==len(cat["categories"]) and {x["category"] for x in rows}==categories,"Category mismatch")
    require({c:sum(x["category"]==c for x in rows) for c in categories}==cat["counts"]["categoryCounts"],"Category counts stale")
    proposals=[x for x in rows if x["designStatus"]=="PROPOSED_REVIEW_REQUIRED"]
    require(all(r["runtime"]["status"]=="HOLD_NOT_ADMITTED" for r in proposals),"Proposal falsely admitted")
    actual_runtime={x["id"]:x for x in manifest["families"]}
    registered={x["runtime"]["familyId"]:x["runtime"] for x in rows if x["runtime"]["status"]=="REGISTERED_ASSET"}
    require(len(registered)==sum(x["runtime"]["status"]=="REGISTERED_ASSET" for x in rows),"Duplicate runtime family ID")
    require(set(actual_runtime)==set(registered),"Runtime manifest/registry mismatch")
    for key,entry in registered.items():
        ref=actual_runtime[key]
        require(all(entry[k]==ref[k] for k in ("files","version","license")),f"Runtime identity mismatch {key}")
        for path in entry["files"]:
            require(contained("Sources/Fonts/Resources/Fonts/"+path).is_file(),f"Runtime file missing {path}")
    custody={x["selector"]:x for x in rows if re.fullmatch(r"W\d\d_SOURCE_VERIFIED",x["sourceCustody"]["status"])}
    seen=set()
    totals=[0]*5
    declared_locks={x["sourceCustody"]["lock"] for x in custody.values()}
    observed_locks={p.relative_to(ROOT).as_posix() for p in (ROOT/"Catalog").glob("FontVendor-W*-*.lock.json")}
    require(declared_locks==observed_locks,"Declared/observed wave lock mismatch")
    for lock_path in sorted(declared_locks):
        selected,counts=verify_wave(lock_path,custody)
        require(not seen&selected,f"Selector appears in multiple source waves: {seen&selected}")
        seen|=selected
        totals=[a+b for a,b in zip(totals,counts)]
        print(f"WAVE_PASS {lock_path}: {counts[0]} families, {counts[2]} fonts, {counts[1]} exact files")
    require(seen==set(custody),"Source selector mismatch")
    require(cat["counts"]["registeredRuntime"]==len(registered) and cat["counts"]["vendoredSourceFamilies"]==len(custody)==totals[0],"Registry count mismatch")
    require(cat["counts"]["proposals"]==len(proposals) and cat["counts"]["acceptedDesignOrAsset"]==len(rows)-len(proposals),"Design counts mismatch")
    verify_alternatives(rows)
    print(f"FONT_CATALOG_PASS: {len(rows)} identities; {len(registered)} registered runtime; {len(custody)} source families; {totals[2]} font binaries; {totals[1]} exact files; {totals[3]} bytes")

if __name__=="__main__":
    try: main()
    except (ValueError,KeyError,OSError) as exc:
        print(f"FONT_CATALOG_FAIL: {exc}",file=sys.stderr)
        sys.exit(1)
