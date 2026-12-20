#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build or verify the runtime catalog projection (CT-F01 provider API, schema 1).

The projection is the only catalog data the `Fonts` Swift target reads. It holds
one compact identity row per catalog entry and, for runtime-present families
only, byte-derived face descriptors. Source-only and catalogue-only rows carry
no paths. Standard library only, so it runs anywhere CI runs.

    python3 Tools/project_runtime_catalog.py build  --catalog R1.json --catalog-commit SHA
    python3 Tools/project_runtime_catalog.py verify [--catalog R1.json]
"""
import argparse
import hashlib
import json
import pathlib
import re
import struct
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "Sources/Fonts/Resources/Fonts"
MANIFEST = FONTS / "manifest.json"
PROJECTION = FONTS / "catalog-projection.json"
SCHEMA_VERSION = 1
KINDS = {"math": "math", "emoji": "emoji", "unicode-ornaments": "unicodeOrnament", "pua-ornaments": "puaOrnament"}
WEIGHT_NAMES = {100: "thin", 200: "extralight", 300: "light", 400: "regular", 500: "medium",
                600: "semibold", 700: "bold", 800: "extrabold", 900: "black"}
ID_RE = re.compile(r"^[a-z0-9]+(?:[.-][a-z0-9]+)*$")


class ProjectionError(Exception):
    pass


def sfnt_tables(data, face_index=0):
    tag = data[:4]
    if tag == b"ttcf":
        count = struct.unpack(">I", data[8:12])[0]
        if face_index >= count:
            raise ProjectionError("face index out of range")
        offset = struct.unpack(">I", data[12 + 4 * face_index:16 + 4 * face_index])[0]
    elif face_index == 0 and tag in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        offset = 0
    else:
        raise ProjectionError("not an OpenType font")
    num = struct.unpack(">H", data[offset + 4:offset + 6])[0]
    tables = {}
    for i in range(num):
        rec = offset + 12 + 16 * i
        t, _, off, length = struct.unpack(">4sIII", data[rec:rec + 16])
        if off + length > len(data):
            raise ProjectionError(f"table {t!r} out of bounds")
        tables[t.decode("latin-1")] = data[off:off + length]
    return tables


def postscript_name(name):
    """Name ID 6, preferring the Windows English record (same rule as OpenTypeProbe.swift)."""
    fmt, count, string_offset = struct.unpack(">HHH", name[:6])
    mac = None
    for i in range(count):
        pid, eid, lid, nid, length, off = struct.unpack(">6H", name[6 + 12 * i:18 + 12 * i])
        if nid != 6:
            continue
        raw = name[string_offset + off:string_offset + off + length]
        if pid == 3 and eid in (0, 1, 10) and lid == 0x409:
            return raw.decode("utf-16-be")
        if pid == 1 and eid == 0 and mac is None:
            mac = raw.decode("utf-8", errors="replace")
    if mac is None:
        raise ProjectionError("no PostScript name (name ID 6)")
    return mac


def pack_fonts(pack):
    """The `Fonts` folder of an opt-in runtime pack (see Tools/build_runtime_packs.py)."""
    return ROOT / "Sources/FontPacks" / "".join(p.capitalize() for p in pack.split("-")) / "Fonts"


def pack_manifests():
    """Families of every pack manifest present, keyed by family id: (pack, family)."""
    out = {}
    for manifest in sorted((ROOT / "Sources/FontPacks").glob("*/Fonts/manifest.json")):
        m = json.loads(manifest.read_text())
        for fam in m["families"]:
            if fam["id"] in out:
                raise ProjectionError(f"{fam['id']}: family in two packs")
            out[fam["id"]] = (m["pack"], fam)
    return out


def describe_face(family_id, path, face_index=0, pack=None):
    root = pack_fonts(pack) if pack else FONTS
    return describe_face_bytes(family_id, (root / path).read_bytes(), path, face_index)


def describe_face_bytes(family_id, data, path, face_index=0):
    t = sfnt_tables(data, face_index)
    for required in ("head", "maxp", "name", "OS/2"):
        if required not in t:
            raise ProjectionError(f"{path}: missing {required}")
    upem = struct.unpack(">H", t["head"][18:20])[0]
    glyphs = struct.unpack(">H", t["maxp"][4:6])[0]
    weight = struct.unpack(">H", t["OS/2"][4:6])[0]
    fs_selection = struct.unpack(">H", t["OS/2"][62:64])[0]
    style = "oblique" if fs_selection & 0x200 else ("italic" if fs_selection & 0x1 else "upright")
    axes = []
    if "fvar" in t:
        fvar = t["fvar"]
        axes_off, _, axis_count, axis_size = struct.unpack(">HHHH", fvar[4:12])
        for i in range(axis_count):
            rec = fvar[axes_off + i * axis_size:axes_off + i * axis_size + 20]
            tag, mn, df, mx = struct.unpack(">4siii", rec[:16])
            axes.append({"tag": tag.decode("latin-1"), "minimum": mn / 65536,
                         "default": df / 65536, "maximum": mx / 65536})
    slug = WEIGHT_NAMES.get(weight, f"w{weight}")
    if style != "upright":
        slug = style if slug == "regular" else f"{slug}-{style}"
    return {
        "faceID": f"{family_id}/{slug}",
        "path": path,
        "sha256": hashlib.sha256(data).hexdigest(),
        "faceIndex": face_index,
        "postScriptName": postscript_name(t["name"]),
        "weight": weight,
        "style": style,
        "unitsPerEm": upem,
        "glyphCount": glyphs,
        "variationAxes": axes,
    }


def ps_slug(name):
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")


def describe_faces(family_id, files, pack=None):
    """Every face of a family's files (each face of a collection), in file order.

    Face ids are `<family>/<weight>[-<style>]`. When two faces of one family would share
    that id (layer fonts, optical or regional cuts with equal weight and style), every
    face of the family is named by its PostScript name instead, so selection is by name.
    """
    root = pack_fonts(pack) if pack else FONTS
    faces = [describe_face(family_id, f, i, pack) for f in files for i in range(face_count(root, f))]
    if len({x["faceID"] for x in faces}) != len(faces):
        for x in faces:
            x["faceID"] = f"{family_id}/{ps_slug(x['postScriptName'])}"
    return faces


def face_count(root, path):
    head = (root / path).read_bytes()[:12]
    return struct.unpack(">I", head[8:12])[0] if head[:4] == b"ttcf" else 1


def source_state(entry):
    status = entry["sourceCustody"]["status"]
    return "catalogOnly" if status == "NOT_VENDORED" else "sourceOnly"


def build(catalog_path, catalog_commit):
    catalog = json.loads(pathlib.Path(catalog_path).read_text())
    manifest = {f["id"]: f for f in json.loads(MANIFEST.read_text())["families"]}
    packs = pack_manifests()
    families = []
    for e in catalog["entries"]:
        row = {
            "familyID": e["id"],
            "selector": e["selector"],
            "displayName": e["family"],
            "category": e["category"],
            "resourceKind": KINDS.get(e["category"], "text"),
            "designStatus": e["designStatus"],
        }
        runtime = e.get("runtime") or {}
        if runtime.get("status") == "REGISTERED_ASSET":
            m = manifest.get(e["id"])
            if m is None or runtime.get("familyId") != e["id"] or sorted(runtime["files"]) != sorted(m["files"]):
                raise ProjectionError(f"{e['id']}: catalog runtime row disagrees with manifest")
            recommendation = (e.get("qualification") or {}).get("recommendation") or {}
            row["state"] = "runtime"
            row["runtime"] = {
                "admission": "candidate",
                "version": m["version"],
                "license": m["license"],
                "scope": recommendation.get("scope"),
                "faces": describe_faces(e["id"], m["files"]),
            }
        elif runtime.get("status") == "PACK_PRESENT":
            pack, m = packs.get(e["id"], (None, None))
            if m is None or pack != runtime.get("pack") or runtime.get("files") != m["files"]:
                raise ProjectionError(f"{e['id']}: catalog pack row disagrees with the pack manifest")
            recommendation = (e.get("qualification") or {}).get("recommendation") or {}
            row["state"] = "runtime"
            row["runtime"] = {
                "admission": "candidate",
                "pack": pack,
                "version": m["version"],
                "license": m["license"],
                "scope": recommendation.get("scope"),
                "faces": describe_faces(e["id"], m["files"], pack),
            }
        else:
            row["state"] = source_state(e)
        families.append(row)
    projection = {
        "schemaVersion": SCHEMA_VERSION,
        "catalogRevision": catalog["revision"],
        "catalogSource": {"path": "Catalog/FontCatalog-R1.json", "commit": catalog_commit},
        "aliases": {},
        "families": families,
    }
    verify(projection)
    return projection


def verify(p, catalog_path=None):
    if p.get("schemaVersion") != SCHEMA_VERSION:
        raise ProjectionError("unsupported schemaVersion")
    manifest = {f["id"]: f for f in json.loads(MANIFEST.read_text())["families"]}
    packs = pack_manifests()
    ids, selectors = set(), set()
    for f in p["families"]:
        fid, sel = f["familyID"], f["selector"]
        if not ID_RE.match(fid) or not ID_RE.match(sel):
            raise ProjectionError(f"invalid id or selector {fid!r} / {sel!r}")
        if fid in ids or sel in selectors:
            raise ProjectionError(f"duplicate family id or selector: {fid} / {sel}")
        ids.add(fid)
        selectors.add(sel)
        if f["state"] == "runtime":
            pack = f["runtime"].get("pack")
            if pack is None and fid not in manifest:
                raise ProjectionError(f"{fid}: runtime family missing from manifest")
            if pack is not None and (fid not in packs or packs[fid][0] != pack):
                raise ProjectionError(f"{fid}: runtime family missing from pack {pack}")
            files = manifest[fid]["files"] if pack is None else packs[fid][1]["files"]
            faces = f["runtime"]["faces"]
            if sorted(set(x["path"] for x in faces)) != sorted(files):
                raise ProjectionError(f"{fid}: faces disagree with manifest files")
            if faces != describe_faces(fid, files, pack):
                raise ProjectionError(f"{fid}: descriptors do not match bytes")
            if len({x["faceID"] for x in faces}) != len(faces):
                raise ProjectionError(f"{fid}: duplicate faceID")
        elif f["state"] in ("sourceOnly", "catalogOnly"):
            if "runtime" in f:
                raise ProjectionError(f"{fid}: non-runtime row carries runtime data")
        else:
            raise ProjectionError(f"{fid}: unknown state {f['state']!r}")
    for alias, target in p["aliases"].items():
        if alias in selectors or target not in selectors or not ID_RE.match(alias):
            raise ProjectionError(f"invalid alias {alias} -> {target}")
    runtime_ids = {f["familyID"] for f in p["families"] if f["state"] == "runtime"}
    if runtime_ids != set(manifest) | set(packs):
        raise ProjectionError("runtime families differ from manifest")
    if catalog_path:
        rebuilt = build(catalog_path, p["catalogSource"]["commit"])
        if rebuilt != p:
            raise ProjectionError("projection is stale against the given catalog")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["build", "verify"])
    ap.add_argument("--catalog")
    ap.add_argument("--catalog-commit")
    a = ap.parse_args()
    try:
        if a.command == "build":
            if not (a.catalog and a.catalog_commit):
                ap.error("build needs --catalog and --catalog-commit")
            p = build(a.catalog, a.catalog_commit)
            PROJECTION.write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n")
            print(f"wrote {PROJECTION.relative_to(ROOT)}: {len(p['families'])} families")
        else:
            verify(json.loads(PROJECTION.read_text()), a.catalog)
            print("projection PASS")
    except ProjectionError as error:
        print(f"projection FAIL: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
