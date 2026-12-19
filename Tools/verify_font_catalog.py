#!/usr/bin/env python3
"""Verify the R1 source registry and W01 byte custody without dependencies."""
import hashlib
import json
from pathlib import Path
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

def main():
    cat = read("Catalog/FontCatalog-R1.json")
    lock = read("Catalog/FontVendor-W01-sans.lock.json")
    transfer = read("Catalog/FontVendor-W01-transfer.json")
    manifest = read("Sources/Fonts/Resources/Fonts/manifest.json")
    rows = cat["entries"]
    ids = {x["id"] for x in rows}
    selectors = {x["selector"] for x in rows}
    require(len(rows) == len(ids) == len(selectors) == cat["counts"]["targetFamilies"] == 149, "Family or selector duplicate / incorrect count")
    categories = {x["id"] for x in cat["categories"]}
    require(len(categories) == 23 and {x["category"] for x in rows} == categories, "Category mismatch")
    require({c:sum(x["category"] == c for x in rows) for c in categories} == cat["counts"]["categoryCounts"], "Category counts stale")
    proposals = [x for x in rows if x["designStatus"] == "PROPOSED_REVIEW_REQUIRED"]
    require({r["family"] for r in proposals} == {"Lete Sans Math", "Monofett", "Zilla Slab Highlight"}, "Review gate changed")
    require(all(r["runtime"]["status"] == "HOLD_NOT_ADMITTED" for r in proposals), "Proposal falsely admitted")
    actual_runtime = {x["id"]:x for x in manifest["families"]}
    registered = {x["runtime"]["familyId"]:x["runtime"] for x in rows if x["runtime"]["status"] == "REGISTERED_ASSET"}
    require(set(actual_runtime) == set(registered), "Runtime manifest/registry mismatch")
    for key, entry in registered.items():
        ref = actual_runtime[key]
        require(all(entry[k] == ref[k] for k in ("files", "version", "license")), f"Runtime identity mismatch {key}")
        for path in entry["files"]:
            require(contained("Sources/Fonts/Resources/Fonts/" + path).is_file(), f"Runtime file missing {path}")
    custody = {x["selector"]:x for x in rows if x["sourceCustody"]["status"] == "W01_SOURCE_VERIFIED"}
    require(set(custody) == {f["selector"] for f in lock["families"]}, "Source selector mismatch")
    expected = {}
    font_count = total_bytes = font_bytes = 0
    for family in lock["families"]:
        require(any(f["kind"] == "license" for f in family["files"]), f"No original license: {family['id']}")
        for f in family["files"]:
            relative = f"{lock['root']}/{family['id']}/{f['filename']}"
            require(relative not in expected, f"Duplicate file {relative}")
            expected[relative] = f
            data = contained(relative).read_bytes()
            git_header = f"blob {len(data)}\0".encode()
            require(len(data) == f["bytes"], f"Size mismatch {relative}")
            require(hashlib.sha256(data).hexdigest() == f["sha256"], f"SHA256 mismatch {relative}")
            require(hashlib.sha1(git_header + data).hexdigest() == f["gitBlobSha"], f"Git blob mismatch {relative}")
            total_bytes += len(data)
            if f["kind"] == "font":
                font_count += 1
                font_bytes += len(data)
        require(custody[family["selector"]]["sourceCustody"]["files"] == sum(f["kind"] == "font" for f in family["files"]), "Source file count mismatch")
    root = contained(lock["root"])
    actual = {p.relative_to(ROOT).as_posix() for p in root.rglob("*") if p.is_file()}
    require(set(expected) == actual, "Unlisted/missing W01 source file")
    evidence = {x["path"]:x for x in transfer["files"]}
    require(set(evidence) == set(expected), "Transfer evidence incomplete")
    for path, f in expected.items():
        el = evidence[path]
        require(el["sha256"] == f["sha256"] and el["sha"] == f["gitBlobSha"] and el["bytes"] == f["bytes"] and el["ok"], f"Transfer evidence mismatch: {path}")
    require((len(lock["families"]),len(expected),font_count,total_bytes,font_bytes) == tuple(lock["counts"][k] for k in ("families","files","fontFiles","bytes","fontBytes")), "W01 counts mismatch")
    require(cat["counts"]["registeredRuntime"] == len(registered) and cat["counts"]["vendoredSourceFamilies"] == len(custody), "Registry count mismatch")
    require(cat["counts"]["proposals"] == len(proposals) and cat["counts"]["acceptedDesignOrAsset"] == len(rows)-len(proposals), "Design counts mismatch")
    print(f"FONT_CATALOG_PASS: {len(rows)} identities; {len(registered)} registered runtime; {len(custody)} source families; {font_count} font binaries; {len(expected)} exact files; {total_bytes} bytes")
if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError) as exc:
        print(f"FONT_CATALOG_FAIL: {exc}", file=sys.stderr)
        sys.exit(1)
