#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Build or verify the delivery index, and lay out the files it names for a file server.

The index (`resource-index/1`) lists every packed family as one unit a host can fetch on its
own: the family's font files, licence and notices with path, size and SHA-256. It names no
server; a file's address is `<base>/files/<sha256>/<file name>`, which never changes meaning.

    python3 Tools/build_delivery_index.py build
    python3 Tools/build_delivery_index.py verify
    python3 Tools/build_delivery_index.py export <directory> [--license <id> ...] [--family <id> ...]

Run `build` after Tools/build_runtime_packs.py. `export` copies unchanged files; by default only
families whose recorded licence is exactly one of HOSTED_LICENSES. Other licences must be named,
after their terms have been checked for hosting. It uploads nothing.
"""
import argparse
import hashlib
import json
import pathlib
import shutil
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PACKS = ROOT / "Sources/FontPacks"
FONTS = ROOT / "Sources/Fonts/Resources/Fonts"
INDEX = FONTS / "delivery-index.json"
FORMAT = "resource-index/1"
# Checked for hosting: each allows redistribution of unchanged files together with their notices,
# which the index lists for every family. See Catalog/FontQA-Q25-licence-decisions.json.
HOSTED_LICENSES = ("OFL-1.1", "Apache-2.0", "CC0-1.0", "MIT", "LPPL-1.3c")


def manifests():
    for path in sorted(PACKS.glob("*/Fonts/manifest.json")):
        yield path.parent, json.loads(path.read_text(encoding="utf-8"))


def entry(folder, rel, role):
    data = (folder / rel).read_bytes()
    return {"path": rel, "sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data), "role": role}


def index():
    revision = json.loads((FONTS / "catalog-projection.json").read_text(encoding="utf-8"))["catalogRevision"]
    packs = []
    for folder, manifest in manifests():
        for family in manifest["families"]:
            if not family["notices"]:
                raise SystemExit(f"delivery index FAIL: {family['id']} has no licence or notice file")
            packs.append({
                "id": family["id"], "title": family["displayName"], "group": manifest["pack"],
                "version": family["version"], "license": family["license"],
                "files": [entry(folder, f, "font") for f in family["files"]]
                + [entry(folder, f, "notice") for f in family["notices"]],
            })
    packs.sort(key=lambda p: p["id"])
    return {"format": FORMAT, "provider": "swift-fonts", "catalogRevision": revision, "packs": packs}


def text(value):
    return json.dumps(value, indent=1, ensure_ascii=False) + "\n"


def summary(value):
    files = [f for p in value["packs"] for f in p["files"]]
    return f"{len(value['packs'])} families, {len(files)} files, {sum(f['bytes'] for f in files)} bytes"


def export(target, licenses, families):
    value = json.loads(INDEX.read_text(encoding="utf-8"))
    if text(index()) != text(value):
        raise SystemExit("delivery index FAIL: stale, run build")
    known = {p["id"] for p in value["packs"]}
    if unknown := set(families) - known:
        raise SystemExit(f"delivery index FAIL: unknown families {sorted(unknown)}")
    folders = {f["id"]: folder for folder, m in manifests() for f in m["families"]}
    chosen = [p for p in value["packs"] if p["license"] in licenses and (not families or p["id"] in families)]
    if refused := set(families) - {p["id"] for p in chosen}:
        raise SystemExit(f"delivery index FAIL: licence not selected for {sorted(refused)}")
    for pack in chosen:
        for file in pack["files"]:
            out = target / "files" / file["sha256"] / file["path"].rsplit("/", 1)[-1]
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(folders[pack["id"]] / file["path"], out)
    print(f"exported {summary({'packs': chosen})}; {len(known) - len(chosen)} families not selected")


def main():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("build")
    commands.add_parser("verify")
    out = commands.add_parser("export")
    out.add_argument("directory", type=pathlib.Path)
    out.add_argument("--license", action="append")
    out.add_argument("--family", action="append", default=[])
    args = parser.parse_args()
    if args.command == "export":
        export(args.directory, set(args.license or HOSTED_LICENSES), args.family)
        return
    value = index()
    if args.command == "build":
        INDEX.write_text(text(value), encoding="utf-8")
    elif not INDEX.is_file() or INDEX.read_text(encoding="utf-8") != text(value):
        sys.exit("delivery index FAIL: stale against the packs, run build")
    print(f"delivery index {'built' if args.command == 'build' else 'PASS'}: {summary(value)}")


if __name__ == "__main__":
    main()
