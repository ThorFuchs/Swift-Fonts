#!/usr/bin/env python3
"""Exact-file nominal cmap and sampled LTR historic OpenType witness; no fallback."""
import json,sys
from fontTools.ttLib import TTFont
from inspect_font_source import inspect
from inspect_script_source import shape,metrics
SAMPLES={
    'german': ('Franz jagt im komplett verwahrlosten Taxi quer durch Bayern.', 'Latn','de'),
    'long_s': ('Straße Maß Wasser Schloss Fraktur ſ s ß ẞ', 'Latn','de'),
    'ligatures': ('Auflage Schiffahrt Kaufmann Auf\u200clage', 'Latn','de'),
    'case_digits': ('Aa Bb Cc Ii Ll Oo 0O 1lI 23456789', 'Latn','de'),
    'combining': ('A\u0308 a\u0308 e\u0301 n\u0303 u\u0308', 'Latn','de'),
    'greek': ('Καλημέρα κόσμε, Αθήνα 2026!', 'Grek','el'),
}
def run(path):
    report=inspect(path)
    with TTFont(path) as f:
        cm=f.getBestCmap(); h=f['hhea']; hhea={'ascent':h.ascent,'descent':h.descent}
        special={f'U+{ord(c):04X}':cm.get(ord(c)) for c in 'ſsßẞℌ𝔄𝔞'}
        # The same immutable input is passed to the default and toggled runs.
        def sample(t,script,lang,features=None,coordinates=None):
            return {**metrics(shape(path,t,script,lang,features,coordinates),hhea,report['unitsPerEm']),
                    'nominalMissingScalars':[f'U+{ord(c):04X}' for c in dict.fromkeys(t) if ord(c) not in cm]}
        default={k:sample(*args) for k,args in SAMPLES.items()}
        variants=[]
        tags=set(report['features']['GSUB'])
        for tag in sorted(tags & {'hlig','liga','dlig','hist','locl','calt','ss01','ss02','ss03','ss04'}):
            for key in ('long_s','ligatures'):
                on=sample(*SAMPLES[key],features=tag+'=1');off=sample(*SAMPLES[key],features=tag+'=0')
                variants.append({'sample':key,'tag':tag,'on':on,'off':off,'changesRun':on['glyphRunSHA256']!=off['glyphRunSHA256']})
        axes=[]
        for axis in report['axes']:
            tag=axis['tag']
            for coordinate in sorted({axis['minimum'],axis['default'],axis['maximum']}):
                axes.append({'axis':tag,'coordinate':coordinate,'german':sample(*SAMPLES['german'],coordinates={tag:coordinate})})
    report['blackletterWitness']={'probes':default,'historicScalarMapping':special,'featureToggles':variants,'axisProbes':axes,
        'scope':'Nominal cmap and exact-font OT shaping; does not prove historical correctness, semantics, native/export parity or absence of clipped ink.'}
    return report
if __name__=='__main__': print(json.dumps(run(sys.argv[1]),ensure_ascii=False,indent=2))
