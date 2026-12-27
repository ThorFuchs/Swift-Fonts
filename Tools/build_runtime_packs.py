#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build or verify the opt-in runtime font packs (one SwiftPM target per category).

A pack holds byte-identical copies of custodied font files from `Vendor/Fonts`, plus
the family's licence and notice files, under `Sources/FontPacks/<Pack>/Fonts/<family-id>/`.
Git stores identical blobs once, so a pack adds no download size, only checkout size.
Nothing is instanced, subset, converted or renamed here. One custodied font is itself a
documented conversion (`goudy-initialen`, see Tools/convert_goudy_initials.py).

A family enters a pack only when every rule below holds; otherwise the pack manifest
records a typed hold and the family stays `sourceOnly`:

  * the catalogue entry is not a pending design proposal (`PROPOSED_*`);
  * it is not already in the core `Fonts` bundle;
  * per file stem, one sfnt is chosen (`.ttf`, then `.otf`, then `.ttc`); WOFF/WOFF2
    copies of an sfnt stem are web duplicates and are not shipped. A stem that exists
    only as WOFF/WOFF2 is a hold (`webFontOnly`): a decoded copy would be a new binary;
  * every chosen face yields a unique face id: `weight` + `style`, or, when two faces
    of the family share those, the PostScript name of every face (selection by name).
    A family whose PostScript names also collide is a hold (`faceIdentityCollision`).

    python3 Tools/build_runtime_packs.py build
    python3 Tools/build_runtime_packs.py verify

`build` rewrites the pack folders, the pack manifests and the catalogue runtime rows of
packed families (`runtime.status = PACK_PRESENT`). Run the projection build afterwards.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import struct
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import project_runtime_catalog as projection  # noqa: E402

ROOT = projection.ROOT
CATALOG = ROOT / "Catalog/FontCatalog-R1.json"
PACKS_ROOT = ROOT / "Sources/FontPacks"
CORE_MANIFEST = projection.MANIFEST
PACK_SCHEMA = 1
# Categories that get a pack. The two ornament resource groups are core runtime.
PACK_CATEGORIES = [
    "sans", "serif", "slab", "mono", "condensed", "handwritten", "script", "comic",
    "graffiti", "blackletter", "display", "stencil", "ornamental", "retro", "grunge",
    "techno", "effects", "tuscan", "math", "emoji", "language",
]
SFNT_PREFERENCE = [".ttf", ".otf", ".ttc"]
WEB = {".woff", ".woff2"}
# The Type 1 original of a converted font. Its CHANGES.txt says where to obtain it.
TYPE1 = {".pfb", ".afm"}
# Upstream packaging metadata that is neither a font, a licence nor a notice.
NOT_SHIPPED = {"METADATA.pb", "config.yaml", "upstream_info.md", "package.json", "fontmanifest.json"}


class PackError(Exception):
    pass


def pack_name(category):
    return "".join(part.capitalize() for part in category.split("-"))


def target_name(category):
    return f"FontPack{pack_name(category)}"


def shipped_notice(path):
    name = path.name
    if name in NOT_SHIPPED or name.startswith("DESCRIPTION.") or name.endswith((".URL", ".metainfo.xml")):
        return False
    return path.suffix.lower() not in set(SFNT_PREFERENCE) | WEB | TYPE1


def choose_fonts(files):
    """One sfnt per stem. Returns (chosen paths, web-only stems)."""
    stems = {}
    for f in files:
        ext = f.suffix.lower()
        if ext in SFNT_PREFERENCE or ext in WEB:
            stems.setdefault(f.with_suffix("").name, {})[ext] = f
    chosen, web_only = [], []
    for stem in sorted(stems):
        by_ext = stems[stem]
        sfnt = next((by_ext[e] for e in SFNT_PREFERENCE if e in by_ext), None)
        if sfnt is None:
            web_only.append(stem)
        else:
            chosen.append(sfnt)
    return chosen, web_only


def face_count(data):
    if data[:4] == b"ttcf":
        return struct.unpack(">I", data[8:12])[0]
    return 1


def font_revision(data):
    tables = projection.sfnt_tables(data, 0)
    return struct.unpack(">i", tables["head"][4:8])[0] / 65536


def plan(catalog):
    core = {f["id"] for f in json.loads(CORE_MANIFEST.read_text())["families"]}
    packs = {c: {"families": [], "holds": []} for c in PACK_CATEGORIES}
    for e in catalog["entries"]:
        cat = e["category"]
        if cat not in packs or e["id"] in core:
            continue
        hold = packs[cat]["holds"]
        if e["designStatus"].startswith("PROPOSED"):
            hold.append({"id": e["id"], "reason": "designProposal"})
            continue
        directory = e["sourceCustody"].get("directory")
        if not directory or not (ROOT / directory).is_dir():
            hold.append({"id": e["id"], "reason": "notCustodied"})
            continue
        source = ROOT / directory
        files = sorted(p for p in source.rglob("*") if p.is_file())
        fonts, web_only = choose_fonts(files)
        if web_only:
            hold.append({"id": e["id"], "reason": "webFontOnly", "detail": web_only})
            continue
        if not fonts:
            hold.append({"id": e["id"], "reason": "noFontFile"})
            continue
        faces = []
        for f in fonts:
            data = f.read_bytes()
            for index in range(face_count(data)):
                faces.append(projection.describe_face_bytes(e["id"], data, f.relative_to(source).as_posix(), index))
        names = [projection.ps_slug(x["postScriptName"]) for x in faces]
        if len({x["faceID"] for x in faces}) != len(faces) and len(set(names)) != len(names):
            hold.append({"id": e["id"], "reason": "faceIdentityCollision", "detail": sorted(names)})
            continue
        notices = [p for p in files if shipped_notice(p)]
        packs[cat]["families"].append({
            "id": e["id"],
            "displayName": e["family"],
            "version": f"{font_revision(fonts[0].read_bytes()):.3f}",
            "license": e["sourceCustody"].get("license") or e["runtime"].get("license") or "see notices",
            "source": directory,
            "files": [f"{e['id']}/{p.relative_to(source).as_posix()}" for p in fonts],
            "notices": [f"{e['id']}/{p.relative_to(source).as_posix()}" for p in notices],
        })
    return packs


def pack_dir(category):
    return PACKS_ROOT / pack_name(category)


def swift_stub(category):
    name = target_name(category)
    return f"""// SPDX-License-Identifier: Apache-2.0
// Generated by Tools/build_runtime_packs.py. Do not edit.
import Foundation

/// Opt-in runtime pack for the `{category}` catalogue category. Linking this product
/// makes its families resolvable through `FontCatalog.bundled()`; the files are
/// byte-identical copies of the custodied sources in `Vendor/Fonts/{category}`.
public enum {name} {{
    /// The pack's resource bundle.
    public static var bundle: Bundle {{ .module }}
}}
"""


def build():
    catalog = json.loads(CATALOG.read_text())
    packs = plan(catalog)
    if PACKS_ROOT.exists():
        shutil.rmtree(PACKS_ROOT)
    packed = {}
    for cat, content in packs.items():
        base = pack_dir(cat)
        fonts_dir = base / "Fonts"
        fonts_dir.mkdir(parents=True)
        for fam in content["families"]:
            for rel in fam["files"] + fam["notices"]:
                src = ROOT / fam["source"] / rel.split("/", 1)[1]
                dst = fonts_dir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            packed[fam["id"]] = (cat, fam)
        manifest = {"schemaVersion": PACK_SCHEMA, "pack": cat, "families": content["families"],
                    "holds": content["holds"]}
        (fonts_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
        (base / f"{target_name(cat)}.swift").write_text(swift_stub(cat))
    for e in catalog["entries"]:
        if e["id"] in packed:
            cat, fam = packed[e["id"]]
            e["runtime"] = {"status": "PACK_PRESENT", "familyId": e["id"], "pack": cat,
                            "version": fam["version"], "license": fam["license"], "files": fam["files"]}
        elif e["runtime"].get("status") == "PACK_PRESENT":
            e["runtime"] = {"status": "HOLD_NOT_ADMITTED"}
    CATALOG.write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")
    families = sum(len(c["families"]) for c in packs.values())
    holds = sum(len(c["holds"]) for c in packs.values())
    print(f"built {len(packs)} packs: {families} families packed, {holds} held")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    catalog = json.loads(CATALOG.read_text())
    expected = plan(catalog)
    present = sorted(p.name for p in PACKS_ROOT.iterdir() if p.is_dir())
    if present != sorted(pack_name(c) for c in PACK_CATEGORIES):
        raise PackError(f"pack folders differ: {present}")
    rows = {e["id"]: e for e in catalog["entries"]}
    for cat in PACK_CATEGORIES:
        base = pack_dir(cat)
        manifest = json.loads((base / "Fonts/manifest.json").read_text())
        want = {"schemaVersion": PACK_SCHEMA, "pack": cat, "families": expected[cat]["families"],
                "holds": expected[cat]["holds"]}
        if manifest != want:
            raise PackError(f"{cat}: manifest is stale against the catalogue and custody")
        if (base / f"{target_name(cat)}.swift").read_text() != swift_stub(cat):
            raise PackError(f"{cat}: Swift stub is stale")
        listed = {"Fonts/manifest.json", f"{target_name(cat)}.swift"}
        for fam in manifest["families"]:
            runtime = rows[fam["id"]]["runtime"]
            if runtime != {"status": "PACK_PRESENT", "familyId": fam["id"], "pack": cat,
                           "version": fam["version"], "license": fam["license"], "files": fam["files"]}:
                raise PackError(f"{fam['id']}: catalogue runtime row disagrees with the pack")
            for rel in fam["files"] + fam["notices"]:
                packed = base / "Fonts" / rel
                custody = ROOT / fam["source"] / rel.split("/", 1)[1]
                if not packed.is_file() or sha(packed) != sha(custody):
                    raise PackError(f"{rel}: pack bytes differ from custody")
                listed.add(f"Fonts/{rel}")
        actual = {p.relative_to(base).as_posix() for p in base.rglob("*") if p.is_file()}
        if actual != listed:
            raise PackError(f"{cat}: untracked pack files {sorted(actual - listed)[:5]}")
    for e in catalog["entries"]:
        if e["runtime"].get("status") == "PACK_PRESENT" and e["runtime"]["pack"] not in PACK_CATEGORIES:
            raise PackError(f"{e['id']}: unknown pack")
    package = (ROOT / "Package.swift").read_text()
    for cat in PACK_CATEGORIES:
        if f'"{target_name(cat)}"' not in package:
            raise PackError(f"Package.swift does not declare {target_name(cat)}")
    print(f"packs PASS: {len(PACK_CATEGORIES)} packs, "
          f"{sum(len(expected[c]['families']) for c in PACK_CATEGORIES)} families, "
          f"{sum(len(expected[c]['holds']) for c in PACK_CATEGORIES)} holds")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["build", "verify"])
    a = ap.parse_args()
    try:
        build() if a.command == "build" else verify()
    except (PackError, projection.ProjectionError) as error:
        print(f"packs FAIL: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
