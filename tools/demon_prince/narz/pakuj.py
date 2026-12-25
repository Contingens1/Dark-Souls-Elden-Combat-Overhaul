"""pakuj.py - puts built .ffx files into the CommonEffects binder: pack(effects, src, dst). Entry ID = 1450 + (FFX ID - 200000500). Checks that every texture an effect uses is in the binder."""
import sys, ntpath; from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; NAME = "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
SHIP = H / "poc_mod/files/sfx" / NAME; LAB = H / "lab/files/sfx" / NAME; BASE = R / "codex/demon-prince-vfx/v7/dim"
def pack(effects, src, dst, out=None):
    """effects: fxr.Effect objects (built into OUT first) or (id, Path) pairs"""
    import fxr
    out = Path(out or H / "work/ffx_noc"); src, dst = Path(src).resolve(), Path(dst).resolve()
    built = [(e.id, y, e.tex) for e, y in zip(effects, fxr.build_all(effects, out))]
    sys.path.insert(0, str(R / "tools")); from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory
    sf = load_soulsformats(); b = read_binder(sf.BND3, str(src)); names = {ntpath.basename(str(f.Name)).lower(): f for f in b.Files}; ids = {int(f.ID): f for f in b.Files}
    for eid, path, tex in built:
        gone = [t for t in tex if f"s{t:05d}.tpf" not in names]; assert not gone, f"{eid}: textures not in CommonEffects {gone}"
        n, i = f"f{eid:08d}.ffx", 1450 + eid - 200000500; raw = to_memory(net_bytes(path.read_bytes())); old = ids.get(i)
        assert old is None or ntpath.basename(str(old.Name)).lower() == n, (i, old and str(old.Name))
        if old is not None: old.Bytes = raw
        else: b.Files.Add(sf.BinderFile(sf.Binder.FileFlags.Flag1, i, f"N:\\FRPG\\data\\Sfx\\OutputData\\Main\\Effect_x64\\{n}", raw))
    L = sorted(list(b.Files), key=lambda f: int(f.ID)); b.Files.Clear(); [b.Files.Add(f) for f in L]
    dst.parent.mkdir(parents=True, exist_ok=True); tmp = dst.with_suffix(".tmp"); b.Write(str(tmp)); b.Dispose(); tmp.replace(dst); print("packed", [e[0] for e in built], "->", dst)
def pack_files(pairs, dst):
    """ready .ffx files as (effect ID, path); textures are not checked"""
    sys.path.insert(0, str(R / "tools")); from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory
    dst = Path(dst).resolve(); sf = load_soulsformats(); b = read_binder(sf.BND3, str(dst)); ids = {int(f.ID): f for f in b.Files}
    for eid, path in pairs:
        n, i = f"f{eid:08d}.ffx", 1450 + eid - 200000500; raw = to_memory(net_bytes(Path(path).read_bytes())); old = ids.get(i); assert old is None or ntpath.basename(str(old.Name)).lower() == n, (i, str(old.Name))
        if old is not None: old.Bytes = raw
        else: b.Files.Add(sf.BinderFile(sf.Binder.FileFlags.Flag1, i, f"N:\\FRPG\\data\\Sfx\\OutputData\\Main\\Effect_x64\\{n}", raw))
    L = sorted(list(b.Files), key=lambda f: int(f.ID)); b.Files.Clear(); [b.Files.Add(f) for f in L]; tmp = dst.with_suffix(".tmp"); b.Write(str(tmp)); b.Dispose(); tmp.replace(dst); print("packed files", [e for e, _ in pairs])
