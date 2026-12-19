#!/usr/bin/env python3
"""Reassemble R0 from the canonical resource directory and offline vendor inputs.
Rebuild in temporary custody and compare the shipped outputs byte for byte.
"""
import pathlib, shutil, tempfile, subprocess, sys
HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parents[2]
ASSETS=REPO/"Sources/Fonts/Resources/Fonts/Ornaments"
with tempfile.TemporaryDirectory() as work:
    w=pathlib.Path(work)
    for name in ("sources","qa"):
        shutil.copytree(HERE/name,w/name)
    for name in ("build.py","verify.py","freetype_unhinted.py","specimen.py","requirements.txt"):
        shutil.copy2(HERE/name,w/name)
    shutil.copytree(ASSETS/"licenses",w/"licenses")
    subprocess.run([sys.executable,str(w/"build.py")],check=True)
    subprocess.run([sys.executable,str(w/"verify.py")],check=True)
    for name in ("fonts","vectors","ornaments.json"):
        a=ASSETS/name;b=w/name
        if a.is_dir():
            paths={x.relative_to(a) for x in a.rglob("*") if x.is_file()}
            assert paths=={x.relative_to(b) for x in b.rglob("*") if x.is_file()},name
            for x in paths:assert (a/x).read_bytes()==(b/x).read_bytes(),x
        else: assert a.read_bytes()==b.read_bytes(),name
print("PASS: deployed runtime assets are byte-identical to reconstructed R0")
