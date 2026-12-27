#!/usr/bin/env python3
"""Dependency-free R1 multi-wave source custody and registry verification."""
import hashlib
import io
import zipfile
from urllib.parse import urlparse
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

def verify_publisher_archive(origin, source, sources, category, fid, family, selector):
    """Pinned HTTPS publisher release without a fictitious Git commit."""
    keys=("type","repository","release","archiveURL","archiveSha256","archiveBytes","archivePath","archiveFilename","archiveGitBlobSha")
    if "archiveAcquisition" in origin:
        keys+=("archiveAcquisition",)
        require(origin["archiveAcquisition"] in ("authorHostedDownloadPage","authorUploadDirectLink"),f"Unknown publisher acquisition {selector}")
    if "memberScope" in origin:
        keys+=("memberScope",)
    require({k:origin[k] for k in keys} in sources,f"Unlisted publisher origin {selector}")
    require("commit" not in origin and "upstreamCommit" not in source,f"Publisher release must not claim Git commit {selector}")
    require(source["upstreamRepository"]==origin["repository"] and source["upstreamRelease"]==origin["release"] and source["archiveSha256"]==origin["archiveSha256"] and source["upstreamArchiveURL"]==origin["archiveURL"], f"Publisher origin mismatch {selector}")
    publisher=urlparse(origin["repository"]); archive=urlparse(origin["archiveURL"])
    # Author-controlled distributor pages may use a separate first-party download host;
    # explicitly allow the observed DaFont page/download pair, never arbitrary mirrors.
    distributor_pair=(origin.get("archiveAcquisition")=="authorUploadDirectLink" and
                      publisher.hostname=="www.dafont.com" and archive.hostname=="dl.dafont.com" and
                      publisher.path.endswith(".font") and archive.path=="/dl/")
    require(publisher.scheme==archive.scheme=="https" and (publisher.hostname==archive.hostname or distributor_pair) and publisher.hostname and not publisher.username and not archive.username,f"Unverified publisher URL {selector}")
    if origin.get("archiveAcquisition")=="authorHostedDownloadPage":
        require(publisher.hostname==archive.hostname and archive.path==publisher.path.rstrip("/")+"/purchase",f"Unverified author-controlled download page {selector}")
    path=f"Vendor/Archives/{category}/{fid}/{part(origin['archiveFilename'])}"
    require(origin["archivePath"]==path and contained(path).is_relative_to(ROOT/"Vendor/Archives"),f"Unsafe publisher archive path {selector}")
    data=contained(path).read_bytes()
    require(len(data)==origin["archiveBytes"] and hashformat(origin["archiveSha256"],64) and hashlib.sha256(data).hexdigest()==origin["archiveSha256"],f"Publisher archive digest mismatch {selector}")
    require(hashformat(origin["archiveGitBlobSha"],40) and hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()==origin["archiveGitBlobSha"],f"Publisher archive blob mismatch {selector}")
    entries={f["archiveMember"]:f for f in family["files"]}
    require(len(entries)==len(family["files"]),f"Duplicate publisher archive member {selector}")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        infos=z.infolist()
        names=[i.filename for i in infos]
        require(len(names)==len(set(names)),f"Duplicate publisher archive path {selector}")
        if "memberScope" in origin:
            # Preserve a full publisher archive, but admit only one explicit direct
            # family directory and exact co-located notices. Other families in the
            # archive remain outside Vendor/Fonts and catalog source counts.
            scope=origin["memberScope"]
            require(set(scope)=={"directDirectory","coLocatedMembers"},f"Invalid publisher archive scope {selector}")
            directory=scope["directDirectory"]
            require(isinstance(directory,str) and all(part(c) for c in directory.split("/")),f"Unsafe selected publisher directory {selector}")
            parent=directory.rpartition("/")[0]
            notices=scope["coLocatedMembers"]
            require(isinstance(notices,list) and len(notices)==len(set(notices)) and notices,f"Invalid publisher notice selection {selector}")
            for member in notices:
                require(isinstance(member,str) and all(part(c) for c in member.split("/")) and member.rpartition("/")[0]==parent,f"Notice must be co-located with selected family {member}")
            regular=set()
            normalized=set()
            for i in infos:
                member=i.filename.rstrip("/") if i.is_dir() else i.filename
                require(all(part(c) for c in member.split("/")),f"Unsafe archive member {i.filename}")
                require(member not in normalized,f"Conflicting archive path {member}")
                normalized.add(member)
                kind=(i.external_attr>>16)&0o170000
                require(kind in ((0,0o040000) if i.is_dir() else (0,0o100000)),f"Non-regular archive member {i.filename}")
                if not i.is_dir():regular.add(member)
            require(set(notices)<=regular,f"Missing scoped publisher notice {selector}")
            direct={n for n in regular if n.rpartition("/")[0]==directory}
            require(direct and set(entries)==direct|set(notices),f"Scoped publisher archive member set mismatch {selector}")
            require(all(entries[n]["kind"] in ("license","metadata","notice") for n in notices),f"Publisher notice scope includes font {selector}")
            selected=[i for i in infos if i.filename in entries]
        else:
            # All-member archive behavior is intentionally unchanged.
            require(set(names)==set(entries),f"Publisher archive member set mismatch {selector}")
            selected=infos
        for i in selected:
            member=i.filename
            require(not i.is_dir() and not member.startswith("/") and all(part(c) for c in member.split("/")),f"Unsafe archive member {member}")
            require((i.external_attr >> 16)&0o170000 != 0o120000,f"Publisher archive symlink {member}")
            f=entries[member]
            require(member==f["sourcePath"] and member.split("/")[-1]==f["filename"] and f["url"]==origin["archiveURL"],f"Publisher archive member identity mismatch {member}")
            require(i.file_size==f["bytes"],f"Publisher archive member size mismatch {member}")
            suffix=Path(f["filename"]).suffix.lower()
            require((suffix in (".ttf",".otf"))==(f["kind"]=="font") and (suffix in (".woff",".woff2"))==(f["kind"]=="webfont"),f"Publisher font kind mismatch {member}")
            if f["kind"]=="webfont":
                require("font" in f,f"Publisher webfont metadata missing {member}")
            b=z.read(i)
            require(hashlib.sha256(b).hexdigest()==f["sha256"] and hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==f["gitBlobSha"],f"Publisher archive member digest mismatch {member}")

def posix_cksum(data):
    """POSIX cksum (MacTeX BOM checksum), not the ZIP/zlib CRC-32."""
    table=[]
    for i in range(256):
        c=i<<24
        for _ in range(8):
            c=((c<<1)^0x04C11DB7 if c&0x80000000 else c<<1)&0xffffffff
        table.append(c)
    c=0
    for byte in data:
        c=((c<<8)&0xffffffff)^table[(c>>24)^byte]
    n=len(data)
    while n:
        c=((c<<8)&0xffffffff)^table[(c>>24)^(n&255)]
        n>>=8
    return c^0xffffffff

def verify_texlive_installed_package(origin, source, sources, family, selector):
    """Narrow receipt-based distro intake, without inventing publisher archive identity."""
    require(selector=="math.libertinus" and origin["repository"]=="https://ctan.org/pkg/libertinus-fonts",f"Unexpected receipt scope {selector}")
    require(origin in sources and "commit" not in origin and "archiveSha256" not in origin and "upstreamCommit" not in source,f"Receipt origin claims Git/archive equivalence {selector}")
    keys=("repository","distribution","package","catalogueVersion","revision","receiptPath","receiptSha256","packageRecord","packageRecordSha256","publisherRepository","publisherTag","publisherCommit")
    require(source["upstreamRepository"]==origin["repository"] and all(source[k]==origin[k] for k in keys[1:]),f"Receipt source reference mismatch {selector}")
    require(origin["distribution"]=="MacTeX 2025 / TeX Live 2025" and origin["package"]=="libertinus-fonts" and origin["catalogueVersion"]=="7.051" and origin["revision"]==72484,f"Unrecognized installed distribution {selector}")
    require(origin["receiptPath"]=="Catalog/Provenance/W19-libertinus-mactex-receipt.json" and origin["packageRecord"]=="Catalog/Provenance/W19-libertinus-fonts.tlpobj",f"Unexpected receipt location {selector}")
    receipt_bytes=contained(origin["receiptPath"]).read_bytes()
    require(hashlib.sha256(receipt_bytes).hexdigest()==origin["receiptSha256"],f"Receipt digest mismatch {selector}")
    receipt=json.loads(receipt_bytes)
    require(receipt["schemaVersion"]==1 and receipt["packageID"]=="org.tug.mactex.texlive2025" and receipt["archiveVerification"]=="NOT_RETRIEVED_NOT_CLAIMED",f"Receipt scope mismatch {selector}")
    require(receipt["catalogueURL"]==origin["repository"] and all(receipt[k]==origin[k] for k in keys[1:] if k not in ("receiptPath","receiptSha256")),f"Receipt metadata mismatch {selector}")
    record=contained(origin["packageRecord"]).read_bytes()
    require(hashlib.sha256(record).hexdigest()==origin["packageRecordSha256"],f"Package record digest mismatch {selector}")
    lines=record.decode("utf-8").splitlines()
    require("name libertinus-fonts" in lines and "revision 72484" in lines and "catalogue-version 7.051" in lines,f"Package record identity mismatch {selector}")
    members={m["sourcePath"]:m for m in receipt["members"]}
    require(len(members)==len(receipt["members"])==6 and set(members)=={f["sourcePath"] for f in family["files"]},f"Receipt member scope mismatch {selector}")
    require(origin["publisherRepository"]=="https://github.com/alerque/libertinus" and origin["publisherTag"]=="v7.051" and hashformat(origin["publisherCommit"],40),f"Publisher notice origin mismatch {selector}")
    for f in family["files"]:
        m=members[f["sourcePath"]]
        require(any(l.split(" ",2)[1:2]==[f["sourcePath"]] for l in lines if l.startswith(" ")),f"Package record member mismatch {f['sourcePath']}")
        require(m["filename"]==f["filename"] and all(m[k]==f[k] for k in ("bytes","sha256","gitBlobSha","posixCksum")),f"Receipt member evidence mismatch {f['filename']}")
        if f["kind"]=="font":
            require(f["filename"]=="LibertinusMath-Regular.otf" and f["sourcePath"]=="texmf-dist/fonts/opentype/public/libertinus-fonts/LibertinusMath-Regular.otf" and "authorGitBlobSha" not in f and "upstreamGitBlobSha" not in f,f"Receipt desktop identity mismatch {selector}")
        else:
            require(f["sourcePath"]=="texmf-dist/doc/fonts/libertinus-fonts/"+f["filename"] and f["authorSourcePath"]==m["authorSourcePath"]==f["filename"] and f["gitBlobSha"]==f["authorGitBlobSha"]==m["authorGitBlobSha"],f"Author notice mismatch {f['filename']}")

def verify_emoji_pinned_origin(origin, source, sources, family, selector):
    """W20: one original font (Git blob, GitHub release or LFS object),
    plus exact notices from explicitly pinned Git trees. Never treat a
    release asset digest as a publisher Git blob or an LFS pointer as a font."""
    art=origin["artifact"]
    require(art in sources and all(n in sources for n in origin["notices"]),f"Undeclared emoji source {selector}")
    require(source["upstreamRepository"]==art["repository"] and source["upstreamCommit"]==art["commit"],f"Emoji origin mismatch {selector}")
    require(hashformat(art["commit"],40) and hashformat(art["sha256"],64) and hashformat(art["gitBlobSha"],40),f"Invalid emoji artifact pin {selector}")
    require(art["repository"].startswith("https://github.com/") and art["bytes"]>0 and art["filename"].endswith(".ttf"),f"Invalid emoji artifact scope {selector}")
    witnesses=[art]+origin["notices"]
    by_name={w["filename"]:w for w in witnesses}
    require(len(by_name)==len(witnesses)==len(family["files"]),f"Duplicate or missing emoji witness {selector}")
    require(set(by_name)=={f["filename"] for f in family["files"]},f"Emoji exact member set mismatch {selector}")
    for f in family["files"]:
        w=by_name[f["filename"]]
        require(f["sourceWitness"]==w and f["originType"]==w["type"] and f["url"]==w["url"] and all(f[k]==w[k] for k in ("kind","filename","sourcePath","bytes","sha256","gitBlobSha")),f"Emoji file witness mismatch {selector}/{f['filename']}")
        require(hashformat(w["commit"],40) and hashformat(w["gitBlobSha"],40) and hashformat(w["sha256"],64),f"Emoji pin invalid {f['filename']}")
        if w["type"]=="gitTree":
            require(w["upstreamGitBlobSha"]==w["gitBlobSha"] and w["url"]=="https://raw.githubusercontent.com/"+w["repository"].removeprefix("https://github.com/")+"/"+w["commit"]+"/"+w["sourcePath"],f"Emoji tree origin mismatch {f['filename']}")
        else:
            require(w==art and f["kind"]=="font",f"Non-Git emoji notice {f['filename']}")
    require(art["kind"]=="font" and sum(f["kind"]=="font" for f in family["files"])==1 and all(n["type"]=="gitTree" and n["kind"] in ("license","metadata","notice") for n in origin["notices"]),f"Emoji notice scope mismatch {selector}")
    if art["type"]=="gitTree":
        require(art["upstreamGitBlobSha"]==art["gitBlobSha"],f"Emoji original blob mismatch {selector}")
    elif art["type"]=="githubReleaseAsset":
        require(selector=="emoji.classic" and art["repository"]=="https://github.com/poppingmoon/twemoji-colr",f"Unexpected emoji release origin {selector}")
        receipt=contained(art["receiptPath"]).read_bytes()
        require(hashlib.sha256(receipt).hexdigest()==art["receiptSha256"],f"Emoji release receipt mismatch {selector}")
        r=json.loads(receipt);a=r["asset"]
        require(r["repository"]==art["repository"] and r["commit"]==art["commit"] and r["tag"]==art["releaseTag"] and r["releaseID"]==art["releaseID"] and a["id"]==art["assetID"] and a["name"]==art["filename"] and a["size"]==art["bytes"] and a["digest"]=="sha256:"+art["sha256"] and a["browser_download_url"]==art["url"],f"Emoji release asset identity mismatch {selector}")
        require("upstreamGitBlobSha" not in art,f"Release asset must not claim Git-tree identity {selector}")
    elif art["type"]=="gitLFS":
        require(selector=="emoji.3d" and art["repository"]=="https://github.com/googlefonts/noto-emoji" and art["sourcePath"]=="3D/fonts/Noto-3D-watch.ttf",f"Unexpected emoji LFS origin {selector}")
        pointer=contained(art["pointerPath"]).read_bytes()
        require(hashlib.sha1(f"blob {len(pointer)}\0".encode()+pointer).hexdigest()==art["pointerGitBlobSha"],f"Emoji LFS pointer Git identity mismatch {selector}")
        expected=f"version https://git-lfs.github.com/spec/v1\noid sha256:{art['sha256']}\nsize {art['bytes']}\n".encode()
        require(pointer==expected and "upstreamGitBlobSha" not in art and art["pointerGitBlobSha"]!=art["gitBlobSha"],f"Emoji LFS object identity mismatch {selector}")
    else:require(False,f"Unknown emoji source type {selector}")

def verify_converted_package(origin, source, sources, family, selector):
    """W27: one font converted from a member of a pinned package. The unmodified member, the
    package notice, the licence text and a change log stay beside the converted font."""
    require(selector=="ornamental.floral" and origin in sources,f"Unexpected converted origin {selector}")
    require(set(origin)=={"type","repository","archiveURL","archiveSha256","archiveBytes","converter","convertedFrom"},f"Converted origin fields mismatch {selector}")
    require(hashformat(origin["archiveSha256"],64) and origin["archiveBytes"]>0 and origin["archiveURL"].startswith("https://") and contained(origin["converter"]).is_file(),f"Invalid converted origin {selector}")
    require(source["upstreamRepository"]==origin["repository"] and source["archiveSha256"]==origin["archiveSha256"],f"Converted origin mismatch {selector}")
    kinds={f["filename"]:(f["kind"],f["originType"]) for f in family["files"]}
    require(kinds.get(origin["convertedFrom"])==("source","packageMember"),f"Original of the converted font missing {selector}")
    require([k for k in kinds.values() if k[0]=="font"]==[("font","converted")],f"Converted font mismatch {selector}")
    require(kinds.get("CHANGES.txt")==("notice","maintainerNotice") and ("license","licenseText") in kinds.values(),f"Change log or licence text missing {selector}")
    require(all(("archiveMember" in f)==(f["originType"]=="packageMember") for f in family["files"]),f"Package member reference mismatch {selector}")

def verify_wave(lock_path, custody, supplemental_paths=frozenset()):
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
    origins={}
    selectors=set()
    font_count=total_bytes=font_bytes=0
    for family in lock["families"]:
        selector=family["selector"]
        # A selector can carry one active family plus the families it replaced.
        key=(selector,family["family"])
        require(key not in selectors,f"Duplicate family in wave {wave}: {key}")
        selectors.add(key)
        require(key in custody,f"Missing source custody row: {key}")
        row=custody[key]
        source=row["sourceCustody"]
        fid=part(family["id"])
        require(row["category"]==category and row["family"]==family["family"],f"Source family mismatch {selector}")
        require(source["status"]==wave[3:]+"_SOURCE_VERIFIED" and source["lock"]==lock_path and source["directory"]==f"{lock['root']}/{fid}",f"Source reference mismatch {selector}")
        require(source["license"]==family["license"],f"License mismatch {selector}")
        require(any(f["kind"]=="license" for f in family["files"]), f"No original license: {fid}")
        if lock["version"]==2:
            origin=family["origin"]
            if origin["type"]=="emojiPinned":
                require(wave=="FV-W20" and category=="emoji",f"Emoji source outside W20 {selector}")
                verify_emoji_pinned_origin(origin,source,lock["sources"],family,selector)
            elif origin["type"]=="publisherArchive":
                verify_publisher_archive(origin,source,lock["sources"],category,fid,family,selector)
            elif origin["type"]=="convertedPackage":
                verify_converted_package(origin,source,lock["sources"],family,selector)
            elif origin["type"]=="texLiveInstalledPackage":
                verify_texlive_installed_package(origin,source,lock["sources"],family,selector)
            else:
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
            origins[relative]=family.get("origin",{}).get("type")
            data=contained(relative).read_bytes()
            git_header=f"blob {len(data)}\0".encode()
            require(len(data)==f["bytes"],f"Size mismatch {relative}")
            require(hashlib.sha256(data).hexdigest()==f["sha256"],f"SHA256 mismatch {relative}")
            require(hashlib.sha1(git_header+data).hexdigest()==f["gitBlobSha"],f"Git blob mismatch {relative}")
            if lock["version"]==2 and origin["type"] not in ("emojiPinned","convertedPackage"):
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
                elif f["originType"]=="texLiveInstalledPackage":
                    require(posix_cksum(data)==f["posixCksum"],f"Installer receipt checksum mismatch {relative}")
                else:
                    require(f["archiveSha256"]==origin["archiveSha256"] and f["archiveMember"]==f["sourcePath"],f"Archive member mismatch {relative}")
            total_bytes+=len(data)
            if f["kind"]=="font":
                require("font" in f,f"Font metadata missing {relative}")
                family_fonts+=1
                font_count+=1
                font_bytes+=len(data)
        require(family_fonts>0 and source["files"]==family_fonts,f"Source file count mismatch {selector}")
    require(not set(expected)&supplemental_paths,f"Duplicate supplemental source {wave}")
    evidence={e["path"]:e for e in transfer["files"]}
    require(len(evidence)==len(transfer["files"]) and set(evidence)==set(expected),f"Transfer evidence incomplete {wave}")
    for path,f in expected.items():
        el=evidence[path]
        require(el["sha256"]==f["sha256"] and el["sha"]==f["gitBlobSha"] and el["bytes"]==f["bytes"] and el["ok"],f"Transfer evidence mismatch {path}")
        if lock["version"]==2:
            require(el["originType"]==f["originType"],f"Transfer origin mismatch {path}")
            if "sourceWitness" in f:
                require(wave=="FV-W20" and el["sourceWitness"]==f["sourceWitness"],f"Emoji transfer source witness mismatch {path}")
            elif f["originType"] in ("releaseArchive","gitArchive","publisherArchive"):
                require(el["archiveSha256"]==f["archiveSha256"],f"Transfer archive mismatch {path}")
                if f["originType"]=="publisherArchive":
                    require(el["archiveMember"]==f["archiveMember"],f"Transfer publisher member mismatch {path}")
            elif origins[path]=="convertedPackage":
                pass # digests and originType are compared above; the member is pinned by the archive digest
            elif f["originType"]=="texLiveInstalledPackage":
                require(el["posixCksum"]==f["posixCksum"] and el["sourcePath"]==f["sourcePath"],f"Transfer receipt mismatch {path}")
            else:require(el["upstreamGitBlobSha"]==f["upstreamGitBlobSha"],f"Transfer upstream blob mismatch {path}")
    publisher_archives={f["origin"]["archivePath"] for f in lock["families"] if f.get("origin",{}).get("type")=="publisherArchive"}
    actual_archives={p.relative_to(ROOT).as_posix() for p in contained(f"Vendor/Archives/{category}").rglob("*") if p.is_file()}
    require(publisher_archives==actual_archives,f"Untracked publisher archive {wave}")
    counts=(len(lock["families"]),len(expected),font_count,total_bytes,font_bytes)
    require(counts==tuple(lock["counts"][k] for k in ("families","files","fontFiles","bytes","fontBytes")),f"Counts mismatch {wave}")
    return selectors,counts,set(expected)

def verify_replaced(cat,rows):
    """Rows superseded by an owner decision leave the runtime. They keep their custody, except
    where the rights are unclear: then the files are gone and only the record stays."""
    replaced=cat.get("replaced",[])
    active={x["id"]:x for x in rows}
    require(len({x["id"] for x in replaced})==len(replaced) and not {x["id"] for x in replaced}&set(active),"Replaced family duplicates an active family")
    for x in replaced:
        r=x["replacement"]; successor=active.get(r["replacedBy"])
        require(successor is not None and successor["category"]==x["category"],f"Replacement target mismatch {x['id']}")
        require(x["runtime"]=={"status":"REPLACED_NOT_PACKED"},f"Replaced family still has a runtime role {x['id']}")
        if r.get("retiredSelector",False):
            require(x["selector"] not in {row["selector"] for row in rows},f"Retired selector is still active {x['id']}")
        else:
            require(successor["selector"]==x["selector"],f"Replacement selector mismatch {x['id']}")
        require(contained(r["decision"]).is_file(),f"Replacement evidence missing {x['id']}")
        source=x["sourceCustody"]
        if source["status"]=="REMOVED_RIGHTS_UNCLEAR":
            require("directory" not in source and "lock" not in source and not [p for top in ("Vendor","Sources") for p in (ROOT/top).rglob(x["id"])],f"Removed family still has files {x['id']}")
        else:
            require(re.fullmatch(r"W\d\d_SOURCE_VERIFIED",source["status"]),f"Replacement evidence missing {x['id']}")
    require(cat["counts"].get("replacedSourceFamilies",0)==len(replaced),"Replaced count mismatch")
    return {(x["selector"],x["family"]):x for x in replaced if x["sourceCustody"]["status"]!="REMOVED_RIGHTS_UNCLEAR"}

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
    replaced=verify_replaced(cat,rows)
    custody={x["selector"]:x for x in rows if re.fullmatch(r"W\d\d_SOURCE_VERIFIED",x["sourceCustody"]["status"])}
    from verify_specialist_catalog import verify_specialists
    supplemental={k:v for k,v in custody.items() if v["sourceCustody"]["status"]=="W24_SOURCE_VERIFIED"}
    supplemental_paths,supplemental_counts=verify_specialists(ROOT, rows, supplemental)
    custody={(k,v["family"]):v for k,v in custody.items() if k not in supplemental}
    custody.update(replaced)
    seen=set()
    totals=list(supplemental_counts)
    root_files={}
    declared_locks={x["sourceCustody"]["lock"] for x in custody.values()}
    observed_locks={p.relative_to(ROOT).as_posix() for p in (ROOT/"Catalog").glob("FontVendor-W*-*.lock.json")}
    require(declared_locks==observed_locks,"Declared/observed wave lock mismatch")
    publisher_archives=set()
    for lock_path in sorted(declared_locks):
        wave_archives={f["origin"]["archivePath"] for f in read(lock_path)["families"] if f.get("origin",{}).get("type")=="publisherArchive"}
        require(not publisher_archives&wave_archives,"Duplicate publisher archive across wave locks")
        publisher_archives|=wave_archives
        selected,counts,paths=verify_wave(lock_path,custody,supplemental_paths)
        require(not seen&selected,f"Family appears in multiple source waves: {seen&selected}")
        seen|=selected
        root=read(lock_path)["root"]
        require(not root_files.get(root,set())&paths,f"File claimed by two wave locks under {root}")
        root_files[root]=root_files.get(root,set())|paths
        totals=[a+b for a,b in zip(totals,counts)]
        print(f"WAVE_PASS {lock_path}: {counts[0]} families, {counts[2]} fonts, {counts[1]} exact files")
    require(seen==set(custody),"Source family mismatch")
    for root,paths in root_files.items():
        actual={p.relative_to(ROOT).as_posix() for p in contained(root).rglob("*") if p.is_file()}
        require(paths==actual-set(supplemental_paths),f"Unlisted/missing source file under {root}")
    stored_archives={p.relative_to(ROOT).as_posix() for p in (ROOT/"Vendor/Archives").rglob("*") if p.is_file()}
    require(stored_archives==publisher_archives,"Untracked publisher archive")
    require(cat["counts"]["registeredRuntime"]==len(registered) and cat["counts"]["vendoredSourceFamilies"]+len(replaced)==len(custody)+len(supplemental)==totals[0],"Registry count mismatch")
    require(cat["counts"]["proposals"]==len(proposals) and cat["counts"]["acceptedDesignOrAsset"]==len(rows)-len(proposals),"Design counts mismatch")
    verify_alternatives(rows)
    classic=next((x for x in rows if x["selector"]=="ornaments.classic"),None)
    q22_lock="Catalog/OrnamentQA-Q22-classic.lock.json"
    if (ROOT/q22_lock).is_file() or (classic and (classic["qualification"]["status"].startswith("Q22_") or classic["qualification"].get("assetLock")==q22_lock)):
        require(classic and classic["qualification"].get("assetLock")==q22_lock,"Q22 asset lock reference mismatch")
        require(classic["sourceCustody"]["status"]=="RUNTIME_FILES_PRESENT" and classic["runtime"]["status"]=="REGISTERED_ASSET","Unexpected W22 runtime/source role")
        from verify_unicode_ornaments import verify_classic
        verify_classic(ROOT)
    pua=[x for x in rows if x["selector"] in ("ornaments.historical","ornaments.flourish")]
    q23_lock="Catalog/OrnamentQA-Q23-pua.lock.json"
    if (ROOT/q23_lock).is_file() or any(x["qualification"]["status"].startswith("Q23_") or x["qualification"].get("assetLock")==q23_lock for x in pua):
        require(len(pua)==2 and all(x["qualification"].get("assetLock")==q23_lock for x in pua),"Q23 asset lock reference mismatch")
        require(all(x["sourceCustody"]["status"]=="RUNTIME_FILES_PRESENT" and x["runtime"]["status"]=="REGISTERED_ASSET" for x in pua),"Unexpected W23 runtime/source role")
        from verify_pua_ornaments import verify_pua
        verify_pua(ROOT)
    print(f"FONT_CATALOG_PASS: {len(rows)} identities; {len(registered)} registered runtime; {len(custody)+len(supplemental)} source families ({len(replaced)} replaced); {totals[2]} font binaries; {totals[1]} exact files; {totals[3]} bytes")

if __name__=="__main__":
    try: main()
    except (ValueError,KeyError,OSError,zipfile.BadZipFile) as exc:
        print(f"FONT_CATALOG_FAIL: {exc}",file=sys.stderr)
        sys.exit(1)
