#!/usr/bin/env python3
"""Measure nominal horizontal metrics of original designed-condensed cuts; not a visual/shaping claim."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
TEXT="Hamburgefontsiv 0123456789"
def inspect_width(path):
    def measure(f,coords):
        cmap=f.getBestCmap() or {}
        metrics=f["hmtx"].metrics; upm=f["head"].unitsPerEm
        missing="".join(dict.fromkeys(c for c in TEXT if ord(c) not in cmap or cmap[ord(c)]==".notdef"))
        return {"coordinates":coords,"text":TEXT,"missing":missing,
                "nominalAdvanceEm":None if missing else round(sum(metrics[cmap[ord(c)]][0] for c in TEXT)/upm,5),
                "sampleAdvanceEm":{c:round(metrics[cmap[ord(c)]][0]/upm,5) for c in " iWM0" if ord(c) in cmap and cmap[ord(c)]!=".notdef"}}
    with TTFont(path) as f:
        os=f["OS/2"];default={a.axisTag:a.defaultValue for a in f["fvar"].axes} if "fvar" in f else {}
        out={"usWidthClass":os.usWidthClass,"unitsPerEm":f["head"].unitsPerEm,"xHeight":getattr(os,"sxHeight",None),"capHeight":getattr(os,"sCapHeight",None),"samples":[measure(f,default)],"scope":"Nominal hmtx at default and wght=400 when applicable, no GSUB/GPOS or scaling; width class is metadata, not visual proof."}
        if "wght" in default and default["wght"]!=400:
            axis=next(a for a in f["fvar"].axes if a.axisTag=="wght")
            if axis.minValue<=400<=axis.maxValue:
                coords={**default,"wght":400}; inst=instantiateVariableFont(f,coords,inplace=False);out["samples"].append(measure(inst,coords));inst.close()
        return out
