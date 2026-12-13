"""Build the isolated overlay from a mage files directory. Run with python -B."""
import argparse
import logging
from pathlib import Path
import sys
import json
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch
from settings import (ROOT, HERE, WORK, ENGINE, GAME, MAP, OUTPUTS, MSB, EVENT, CHR, ANI, COMMON, REMO,
                      active, digest, require, PACK, VARIANTS)

def write_config(base,out):
    # Dragging a TOML from a different folder must never switch the REMO version.
    name="firesage_v5_"+out.parent.name
    target=out.parent.parent/(name+".toml")
    dll=(ENGINE/"bin/er_engine.dll").resolve().as_posix()
    text=f'''[modengine]
debug = false
external_dlls = ["{dll}"]

[extension.mod_loader]
enabled = true
loose_params = false
mods = [
    {{ enabled = true, name = "{name}", path = "{out.as_posix()}" }},
    {{ enabled = true, name = "firesage_mage", path = "{base.as_posix()}" }},
    {{ enabled = true, name = "c0000_er_engine", path = "{(ENGINE/'files').resolve().as_posix()}" }},
]

[extension.scylla_hide]
enabled = false
'''
    if target.exists():
        require(target.read_text(encoding="utf-8")==text,f"Config collision: {target}")
    else:
        target.write_text(text,encoding="utf-8")
    print("Config",target)

def build(base, out, only, config_only=False):
    require(not out.is_relative_to(base) and not base.is_relative_to(out),"Separate --in and --out are required.")
    variant=out.parent.name
    require(variant in VARIANTS and out==PACK.resolve()/variant/"files","Use poc_mod_v5/<variant>/files")
    require((base/ANI).is_file() and (base/MSB).is_file(),"Not a mage base")
    require(active(base,REMO) is None,"REMO name collision in active mod chain")
    inputs={k:active(base,k) for k in (*OUTPUTS[:-1],Path(f"script/{MAP}.luabnd.dcx"),
                                     Path("param/GameParam/GameParam.parambnd.dcx"))}
    hashes={str(k):digest(p) for k,p in inputs.items()}
    if config_only:
        manifest=json.loads((out.parent/"manifest.json").read_text())
        require(manifest["inputs"]==hashes and manifest["outputs"]=={str(k):digest(out/k) for k in OUTPUTS},
                "Package does not match the recorded inputs and outputs")
        require({p.relative_to(out) for p in out.rglob("*") if p.is_file()}==set(OUTPUTS),"Extra files")
        write_config(base,out)
        return
    WORK.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=WORK) as tmp:
        stage=Path(tmp)/"files"
        for k in OUTPUTS:(stage/k).parent.mkdir(parents=True,exist_ok=True)
        expand=Path.expanduser
        with patch.object(Path,"expanduser",lambda p:WORK/"logs" if p==Path("~/AppData/Roaming/soulstruct") else expand(p)):
            import patches as p
        logging.getLogger("soulstruct").setLevel(logging.ERROR)
        for k,fn in [(MSB,p.map_patch),(EVENT,p.event_patch),(CHR,p.actor_patch),(ANI,p.anim_patch),(COMMON,p.common_patch)]:
            if only and k not in only:continue
            print("Building",k,flush=True)
            if k==COMMON:fn(inputs[k],stage/k,variant)
            else:fn(inputs[k],stage/k)
        if not only:
            bl=Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
            subprocess.run([str(bl),"--background","--factory-startup","--python-exit-code","1","--python",
                            str(ROOT/"codex/firesage-cutscene-poc/bootstrap.py"),"--",str(HERE/"scene.py"),
                            "--in",str(stage),"--out",str(stage/REMO)],check=True)
        require(hashes=={str(k):digest(p) for k,p in inputs.items()},"Input files changed during build")
        if only:
            return
        built={str(k):digest(stage/k) for k in OUTPUTS}
        manifest=out.parent/"manifest.json"
        if out.exists():
            require(manifest.is_file(),"Refusing to overwrite an unowned output")
            prior=json.loads(manifest.read_text())
            require({p.relative_to(out) for p in out.rglob("*") if p.is_file()}==set(OUTPUTS) and
                    all(digest(out/k)==prior["outputs"][str(k)] for k in OUTPUTS),"Output modified outside builder")
        out.mkdir(parents=True,exist_ok=True)
        for k in OUTPUTS:
            (out/k).parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(stage/k,out/k)
        manifest.write_text(json.dumps(dict(inputs=hashes,outputs=built),indent=2))
        write_config(base,out)
        print(json.dumps(built,indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in",dest="base",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True)
    mode=ap.add_mutually_exclusive_group()
    mode.add_argument("--check-patches",action="store_true",help="Validate patches in a temporary directory only")
    mode.add_argument("--config-only",action="store_true",help="Verify existing hashes and write only the versioned TOML")
    args=ap.parse_args()
    build(args.base.resolve(),args.out.resolve(),OUTPUTS[:-1] if args.check_patches else (),args.config_only)

