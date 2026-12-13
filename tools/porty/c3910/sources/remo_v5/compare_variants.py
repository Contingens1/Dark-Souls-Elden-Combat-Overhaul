"""Audit the A/B pair against the S27 trial baseline and both port merge rehearsals."""
import sys
import json
import struct
from pathlib import Path
from settings import (ROOT, WORK, PACK, VARIANTS, EXTRA, OUTPUTS, MSB, EVENT, ANI, CHR, REMO, COMMON,
                      require, digest, GAME)
sys.path.insert(0,str(ROOT/'codex/firesage-remo-diag'))
from probe import mod,Binder,RemoBND
from collections import Counter

def contents(folder):
    return {(e.entry_id,e.name.lower()):e.data for e in Binder.from_path(folder/COMMON).entries}

def cues(folder):
    b=RemoBND.from_path(folder/REMO)
    all_events=[]
    effects=[]
    for a in b.get_tae().animations:
        for g in a.event_groups:
            for i in g.event_indices:
                e=a.events[i]
                row=(a.animation_id,g.data,e.event_type,e.data,e.start_time,e.end_time)
                if e.event_type==96:
                    fx,point,slot,_=struct.unpack('<4i',e.data)
                    effects.append((fx,point,slot,round(e.start_time*30),round(e.end_time*30)))
                    if fx in (200000313,200000314,200000316,200000317,200000318):continue
                all_events.append(row)
    return [bytes(c.sibcam) for c in b.cuts],sorted(all_events),effects

baseline=WORK/'poc_mod_v3_s20/files'
snap=ROOT/'work/snapshots/firesage_poc_mod_S27_2026-12-13'
for f in snap.rglob('*'):
    if f.is_file():require(digest(f)==digest(mod/f.relative_to(snap)),str(f))
print('S27 snapshot matches active mage base')
left,right=[PACK/name/'files' for name in VARIANTS]
for d in (left,right):
    require(json.loads((baseline.parent/'manifest.json').read_text())['inputs']==
            json.loads((d.parent/'manifest.json').read_text())['inputs'],'Different S27 inputs')
    for f in (MSB,EVENT,ANI):require(digest(baseline/f)==digest(d/f),str(f))
for f in OUTPUTS:require((digest(left/f)==digest(right/f))==(f!=COMMON),str(f))
a0,e0,f0=cues(baseline)
a1,e1,f1=cues(left)
require(a0[:2]==a1[:2] and a0[2]!=a1[2] and e0==e1,'Camera, sound, visibility or staff/shaft cue regression')
require(Counter(e[2] for e in e1)[128]==10 and Counter(e[2] for e in e1)[160]==156,'S27 timing')
print('Only final camera changed, all 10 sounds, 156 visibility events and preexisting aura cues identical')
fxcount=Counter(k for k,*_ in f1)
require([fxcount[200000000+i] for i in (313,314,316,317,318)]==[1,10,9,5,10],'FX count')
print('FX events',fxcount)
base=contents(mod)
ref=contents(baseline)
ports=contents(ROOT/'dist/mods/bossy_nightreign/files_porty')
sets=[]
for variant in VARIANTS:
    new=contents(PACK/variant/'files')
    require(new.keys()-base.keys()==set(EXTRA.items()) and all(new[k]==v for k,v in base.items()),'Base changed')
    for k in (312,315):
        key=(1070+k,f'f200000{k}.ffx')
        require(new[key]==ref[key],'Lighting regression')
    union=contents(WORK/'integration/v5'/variant)
    require(union==ports|new and all(union[k]==v for k,v in ports.items()),'Port assets lost')
    print(variant,'verified union',len(ports),'to',len(union),'including',len(ports.keys()-new.keys()),'entries absent from S27')
    sets.append(new)
diff={k for k in sets[0] if sets[0][k]!=sets[1][k]}
require(diff=={(1070+k,f'f200000{k}.ffx') for k in (313,314,316,317,318)},'Variant mismatch')
print('Only A/B differences',sorted(diff))
