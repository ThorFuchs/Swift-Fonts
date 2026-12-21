#!/usr/bin/env python3
"""W24 supplementary source custody, without altering the previously frozen wave locks."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import zipfile

LOCK = "Catalog/FontSpecialists-W24.lock.json"
TARGETS = {
    "blackletter.schwabacher": ("blackletter", "offenbacher-schwabacher-cat"),
    "blackletter.manuscript": ("blackletter", "missaali"),
    "display.byzantine": ("display", "gfs-nicefore"),
    "ornamental.libertinus": ("ornamental", "libertinus-serif-initials"),
    "ornamental.renaissance": ("ornamental", "eb-garamond-initials"),
    "ornamental.byzantine": ("ornamental", "gfs-eustace"),
    "ornamental.floral": ("ornamental", "morris-jenson-initialen"),
}

def require(ok, message):
    if not ok:
        raise ValueError(message)

def digests(data):
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
            "gitBlobSha": hashlib.sha1(f"blob {len(data)}\0".encode()+data).hexdigest()}

def posix_cksum(data):
    table=[]
    for i in range(256):
        c=i<<24
        for _ in range(8):
            c=((c<<1)^0x04C11DB7 if c&0x80000000 else c<<1)&0xffffffff
        table.append(c)
    c=0
    for b in data:
        c=((c<<8)&0xffffffff)^table[(c>>24)^b]
    n=len(data)
    while n:
        c=((c<<8)&0xffffffff)^table[(c>>24)^(n&255)]
        n>>=8
    return c^0xffffffff

def safe_name(name):
    return isinstance(name,str) and name not in ("",".","..") and "/" not in name and "\\" not in name

def read_locked(root, f):
    p=root/f["path"]
    require(p.resolve().is_relative_to(root.resolve()) and not p.is_symlink() and p.is_file(), f"Unsafe/missing W24 file: {p}")
    b=p.read_bytes()
    require(all(f[k]==v for k,v in digests(b).items()),f"W24 file digest mismatch: {p}")
    return b

def verify_specialists(root, rows, custody):
    path=root/LOCK
    if not path.exists():
        require(not custody,"Missing W24 lock")
        return set(), (0,0,0,0,0)
    lock=json.loads(path.read_text())
    require(lock["schemaVersion"]==1 and lock["wave"]=="W24","Unknown specialist lock")
    indexed={r["selector"]:r for r in rows}
    require(set(lock["targets"])==set(TARGETS),"W24 target set changed")
    qualified={f["selector"]:f for f in lock["families"]}
    require(len(qualified)==len(lock["families"]) and set(qualified)==set(custody),"W24 custody mismatch")
    holds=lock["holds"]
    require(set(holds)==set(TARGETS)-set(qualified),"W24 acquisition gaps mismatch")
    for selector,reason in holds.items():
        row=indexed[selector]
        require(row["sourceCustody"]["status"]=="NOT_VENDORED" and row["runtime"]["status"]=="HOLD_NOT_ADMITTED" and row["qualification"]["nextGate"]==reason,
                f"W24 hold mismatch {selector}")
    paths=set(); provenance=set(); fonts=total=fontbytes=0
    for selector,family in qualified.items():
        cat,fid=TARGETS[selector]
        row=custody[selector]; source=row["sourceCustody"]
        expected=f"Vendor/Fonts/{cat}/{fid}"
        require(row["id"]==fid and row["category"]==cat and family["id"]==fid and family["category"]==cat and family["family"]==row["family"],f"W24 identity mismatch {selector}")
        require(source=={"status":"W24_SOURCE_VERIFIED","directory":expected,"lock":LOCK,"files":sum(f["kind"]=="font" for f in family["files"]),"license":family["license"],"originType":family["origin"]["type"]},f"W24 source reference mismatch {selector}")
        require(row["runtime"]["status"] in ("HOLD_NOT_ADMITTED","PACK_PRESENT"),"Specialist runtime admission is out of scope")
        require(row["qualification"]["status"]=="Q24_SPECIALIST_SOURCE_VERIFIED_NATIVE_EXPORT_HOLD" and row["qualification"]["qcEvidence"]=="Catalog/FontQA-Q24-specialists-intake.json","W24 qualification mismatch")
        origin=family["origin"]
        require(origin["type"] in ("texLiveInstalledReceipt","authorArchive","authorExpandedDownload"),f"Unexpected W24 origin {selector}")
        data={}; files=family["files"]
        require(any(f["kind"]=="license" for f in files) and any(f["kind"]=="font" for f in files),f"Missing W24 font or license {selector}")
        for f in files:
            require(safe_name(f["filename"]) and f["path"]==f"{expected}/{f['filename']}" and f["path"] not in paths,f"Invalid/duplicate W24 member {selector}")
            paths.add(f["path"]); b=read_locked(root,f);data[f["filename"]]=b
            total+=len(b)
            if f["kind"]=="font":
                require(b[:4] in (b"\x00\x01\x00\x00",b"OTTO",b"true"),f"Invalid SFNT {f['path']}")
                fonts+=1;fontbytes+=len(b)
        actual={p.relative_to(root).as_posix() for p in (root/expected).rglob("*") if p.is_file()}
        require(actual=={f["path"] for f in files},f"W24 unexpected family content {selector}")
        for p in origin["evidence"]:
            require(p["path"].startswith(f"Catalog/Provenance/W24/{fid}/") and p["path"] not in provenance,f"Duplicate/outside W24 evidence {p['path']}")
            provenance.add(p["path"]); read_locked(root,p)
        if origin["type"]=="texLiveInstalledReceipt":
            require(selector in ("blackletter.manuscript","ornamental.libertinus"),"Unapproved installed-package source")
            require(origin["packageID"]=="org.tug.mactex.texlive2025" and origin["archiveVerification"]=="NOT_RETRIEVED_NOT_CLAIMED","Receipt misrepresented as archive")
            pinned={"blackletter.manuscript":("missaali","61719","2.0"),"ornamental.libertinus":("libertinus-fonts","72484","7.051")}[selector]
            require((origin["package"],str(origin["revision"]),origin["catalogueVersion"])==pinned,"Unexpected installed package identity")
            evid={Path(p["path"]).name:p for p in origin["evidence"]}
            require(set(evid)=={"package.tlpobj","receipt.json"},"Incomplete installer evidence")
            record=read_locked(root,evid["package.tlpobj"]).decode().splitlines();receipt=json.loads(read_locked(root,evid["receipt.json"]))
            require(all(x in record for x in ("name "+pinned[0],"revision "+pinned[1],"catalogue-version "+pinned[2])),"TeX Live package record mismatch")
            require(receipt["packageID"]==origin["packageID"] and receipt["package"]==pinned[0] and receipt["revision"]==origin["revision"],"Installer receipt identity mismatch")
            mem={m["filename"]:m for m in receipt["members"]}
            require(set(mem)==set(data),"Receipt exact member set mismatch")
            for f in files:
                m=mem[f["filename"]];b=data[f["filename"]]
                require(all(m[k]==f[k] for k in ("bytes","sha256","gitBlobSha")) and posix_cksum(b)==m["posixCksum"],f"BOM checksum mismatch {selector}/{f['filename']}")
                require(m["sourcePath"]=="texmf-dist/"+m["sourcePath"].split("texmf-dist/",1)[1] and any(l.split(" ",2)[1:2]==[m["sourcePath"]] for l in record if l.startswith(" ")),f"Package member mismatch {selector}/{f['filename']}")
                require(m["bomLine"].split("\t")==["./usr/local/texlive/2025/"+m["sourcePath"],"100644","0/0",str(len(b)),str(m["posixCksum"])],f"Installer BOM evidence mismatch {selector}")
        elif origin["type"]=="authorArchive":
            require(origin["archive"]["path"].startswith(f"Vendor/SpecialistArchives/W24/{fid}/"),"Invalid W24 archive path")
            a=origin["archive"];require(a["path"] not in provenance,"Duplicate W24 archive")
            provenance.add(a["path"]);read_locked(root,a)
            with zipfile.ZipFile(root/a["path"]) as z:
                infos=z.infolist();names=[i.filename for i in infos]
                require(len(set(names))==len(names),"Duplicate archive members")
                for i in infos:
                    p=PurePosixPath(i.filename)
                    require(not p.is_absolute() and ".." not in p.parts and "\\" not in i.filename and (i.external_attr>>16)&0o170000 not in (0o120000,0o020000,0o060000),f"Unsafe W24 archive member {i.filename}")
                for f in files:
                    if f.get("archiveMember"):
                        require(f["archiveMember"] in names and z.read(f["archiveMember"])==data[f["filename"]],f"Archive member differs {selector}/{f['filename']}")
                    else:
                        require(f["kind"]=="license" and f.get("noticeMode") in ("embeddedGrantPlusCanonicalOFL","authorPublicDomainDeclaration"),f"Unpinned archive member {selector}/{f['filename']}")
                require(all(f.get("archiveMember") for f in files if f["kind"]=="font"),"All W24 font binaries must be original archive members")
        else:
            require(selector in ("display.byzantine","ornamental.byzantine","ornamental.renaissance","ornamental.floral"),"Unexpected expanded publisher acquisition")
            require(origin["archiveVerification"]=="EXPANDED_USER_DOWNLOAD_ARCHIVE_NOT_RETAINED" and "archive" not in origin,"Expanded member intake falsely claims archive verification")
            names={"display.byzantine":{"GFSNicefore.otf","OFL.txt","OFL-FAQ.txt"},
                   "ornamental.byzantine":{"GFSEustace.otf","OFL.txt","OFL-FAQ.txt"},
                   "ornamental.floral":{"Morris Jenson Initialen.ttf","LICENSE-AUTHOR-DECLARATION.txt"}}.get(selector)
            if selector=="ornamental.renaissance":
                names={f"EBGaramond-Initials{layer}.{ext}" for layer in ("","F1","F2") for ext in ("otf","ttf")}|{"COPYING"}
                require(origin["publisherCommit"]=="a11b10a68bc3b55ad16e95af346453702df22b33" and origin["releaseID"]==98802402 and origin["assetID"]==103629918,"EB Initials publisher receipt mismatch")
                require(digests(data["COPYING"])["gitBlobSha"]=="6049b0c16ca45f6068c8f9ce52ededd44f5fd33e","EB author OFL file differs")
            require(set(data)==names,f"Expanded publisher member set mismatch {selector}")
            if selector=="ornamental.byzantine":
                require(digests(data["GFSEustace.otf"])["gitBlobSha"]=="5a4808d3b37157d0bc13bc7682baaa3ca973ad47","Eustace independent reference differs")
        print(f"W24_SPECIALIST_PASS {selector}: {source['files']} original desktop font(s), {len(files)} members")
    actual_evidence={p.relative_to(root).as_posix() for prefix in ("Catalog/Provenance/W24","Vendor/SpecialistArchives/W24") for p in (root/prefix).rglob("*") if p.is_file()}
    require(provenance==actual_evidence,"Untracked W24 provenance/archive file")
    counts=(len(qualified),len(paths),fonts,total,fontbytes)
    require(list(counts)==[lock["counts"][k] for k in ("families","files","fontFiles","bytes","fontBytes")],"W24 counts stale")
    return paths,counts

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    rows=json.loads((root/"Catalog/FontCatalog-R1.json").read_text())["entries"]
    custody={r["selector"]:r for r in rows if r["sourceCustody"]["status"]=="W24_SOURCE_VERIFIED"}
    _,counts=verify_specialists(root,rows,custody)
    print("W24_CUSTODY_PASS",counts)
