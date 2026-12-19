#!/usr/bin/env python3
"""Measure nominal horizontal advances on original font bytes, not shaped glyph sequences."""
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

def inspect_mono(path):
    def measure(ft,coordinates):
        cm=ft.getBestCmap() or {}
        metrics=ft["hmtx"].metrics
        missing=[chr(c) for c in range(32,127) if c not in cm or cm[c]==".notdef"]
        widths={chr(c):metrics[cm[c]][0] for c in range(32,127) if c in cm and cm[c]!=".notdef"}
        values=sorted(set(widths.values()))
        return {"coordinates":coordinates,"asciiMissing":"".join(missing),"asciiAdvances":values,
                "asciiFixed":not missing and len(values)==1,"sampleAdvances":{c:widths.get(c) for c in " iW0O1l"},
                "digitAdvances":sorted({widths[c] for c in "0123456789" if c in widths})}
    with TTFont(path) as ft:
        default={a.axisTag:a.defaultValue for a in ft["fvar"].axes} if "fvar" in ft else {}
        samples=[measure(ft,default)]
        if "fvar" in ft:
            for a in ft["fvar"].axes:
                for value in (a.minValue,a.maxValue,400 if a.axisTag=="wght" else a.defaultValue):
                    if not a.minValue<=value<=a.maxValue: continue
                    coords={**default,a.axisTag:value}
                    if any(s["coordinates"]==coords for s in samples):continue
                    instance=instantiateVariableFont(ft,coords,inplace=False)
                    samples.append(measure(instance,coords));instance.close()
        return {"unitsPerEm":ft["head"].unitsPerEm,"postIsFixedPitch":bool(ft["post"].isFixedPitch),"samples":samples,
                "allSampledASCII95Fixed":all(x["asciiFixed"] for x in samples),
                "scope":"Nominal hmtx at default and one-axis extrema/400; no continuous-axis, GSUB, GPOS, grapheme or rendering claim."}
