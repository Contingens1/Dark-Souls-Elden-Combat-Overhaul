"""Verify the deployed overlay against its active mage base and test reapplication."""
import argparse
import json
from pathlib import Path
import sys
import tomllib
from tempfile import TemporaryDirectory
from unittest.mock import patch

from settings import (MSB, EVENT, CHR, ANI, COMMON, REMO, WORK, ENGINE, OUTPUTS, active,
                      digest, require, OBJECTS, SEAL, GROUND, FILL, EXTRA, PACK, VARIANTS)

def main(config):
    config=config.resolve()
    data=tomllib.loads(config.read_text(encoding="utf-8"))
    folders=[(config.parent/m["path"]).resolve() for m in data["extension"]["mod_loader"]["mods"] if m["enabled"]]
    overlay,base,engine=folders
    require(engine==(ENGINE/"files").resolve() and overlay.is_relative_to(WORK.resolve()),"Mod order")
    variant=overlay.parent.name
    require(variant in VARIANTS and overlay==PACK.resolve()/variant/"files" and
            config==PACK.resolve()/f"firesage_v5_{variant}.toml","Wrong variant")
    manifest=json.loads((overlay.parent/"manifest.json").read_text())
    for name,value in manifest["inputs"].items():
        path=active(base,Path(name))
        require(path is not None and digest(path)==value,f"Stale mage dependency: {name}")
    require({p.relative_to(overlay) for p in overlay.rglob("*") if p.is_file()}==set(OUTPUTS),"Extra files")
    for k in OUTPUTS:require(digest(overlay/k)==manifest["outputs"][str(k)],f"Unexpected content {k}")
    expand=Path.expanduser
    with patch.object(Path,"expanduser",lambda p:WORK/"verify_logs" if p==Path("~/AppData/Roaming/soulstruct") else expand(p)):
        import patches as p
        import numpy as np
    # Compare immutable binder entries, including the actual attack and idle HKX.
    def binder(path):
        b=p.Binder.from_path(path)
        keys=[(e.entry_id,e.path) for e in b.entries]
        require(len(keys)==len(set(keys)),f"Duplicate binder entry: {path}")
        return {key:e.data for key,e in zip(keys,b.entries,strict=True)}
    for k,suffix in ((ANI,".tae"),(CHR,".flver"),(COMMON,None)):
        original=binder(base/k)
        new=binder(overlay/k)
        extras=new.keys()-original.keys()
        changed=[key for key,raw in original.items() if new[key]!=raw]
        if suffix:
            require(not extras and len(changed)==1 and changed[0][1].lower().endswith(suffix),f"Changed {k}")
        else:
            require(not changed and {key[0]:Path(key[1]).name for key in extras}==EXTRA and len(extras)==len(EXTRA),"FFX collateral")
        if k==CHR:
            a,b=(p.FLVER.from_bytes(entries[changed[0]]) for entries in (original,new))
            require(len(a.meshes)==len(b.meshes) and len(a.bones)==len(b.bones)
                    and len(a.dummies)+2+len(GROUND)==len(b.dummies)
                    and {d.reference_id for d in b.dummies[len(a.dummies):]}=={SEAL,FILL,*GROUND},
                    "Unexpected mesh, bone or dummy count")
            for m1,m2 in zip(a.meshes,b.meshes,strict=True):
                x,y=m1.vertex_arrays[0].array,m2.vertex_arrays[0].array
                require(np.array_equal(x["position"],y["position"]) and
                        np.array_equal(m1.triangulate_flver2(),m2.triangulate_flver2()),"Geometry changed")
            print("FLVER geometry and topology preserved:",len(a.meshes),"meshes")
        print(k, "unchanged entries",len(original)-len(changed))
    events=[p.poc.event_keys(p.EMEVD.from_path(k)) for k in (active(base,EVENT),overlay/EVENT)]
    require(events[0].keys()==events[1].keys() and [key for key in events[0] if events[0][key]!=events[1][key]]==[11415342],
            "Unexpected EMEVD changes")
    msb=p.read_file(p.sf.MSB1,str(overlay/MSB))
    for obj in msb.Parts.Objects:
        if str(obj.Name) in OBJECTS:
            require(obj.EntityID==OBJECTS[str(obj.Name)],"Incorrect entity ID")
            obj.EntityID=-1
    require(bytes(msb.Write())==(base/MSB).read_bytes(),"Other MSB data changed")
    print("Map and event delta confirmed. Reapplying patches...")
    with TemporaryDirectory(dir=WORK) as tmp:
        for k,fn in [(MSB,p.map_patch),(EVENT,p.event_patch),(CHR,p.actor_patch),(ANI,p.anim_patch),(COMMON,p.common_patch)]:
            dst=Path(tmp)/k
            dst.parent.mkdir(parents=True,exist_ok=True)
            if k==COMMON:fn(overlay/k,dst,variant)
            else:fn(overlay/k,dst)
            require(digest(dst)==digest(overlay/k),f"Reapply changed {k}")
    print("Verified 6 hashes, input chain, 5 idempotent patches and unchanged mage content.")

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("config",type=Path)
    main(ap.parse_args().config)

