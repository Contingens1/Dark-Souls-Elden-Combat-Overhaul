"""test7b.py - the repaired ownership check of step7b: accepts the pack built on the PC, refuses a moved vertex, another material and a foreign mesh under our name."""
import sys, tempfile, ntpath; from pathlib import Path
H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H / "scripts")); import step7b_apply_c5020_collisions as S
from soulstruct.containers import Binder; from soulstruct.dcx import decompress, compress; from soulstruct.havok.fromsoft.darksouls1r import MapCollisionModel
with tempfile.TemporaryDirectory(dir=H / "work") as t:
    t = Path(t); S.apply_collisions(S.DEFAULT_OUT_DIR, t / "a"); S.apply_collisions(t / "a", t / "b")
    print("PC pack accepted, unchanged:", all((S.DEFAULT_OUT_DIR / f.name).read_bytes() == f.read_bytes() for f in (t / "a").iterdir()), "| second run byte-identical:", all((t / "a" / f).read_bytes() == (t / "b" / f).read_bytes() for f in [p.name for p in (t / "a").iterdir()]))
    def bad(tag, change):
        b = Binder.from_path(t / "a/h14_01_00_00.hkxbhd"); e = next(e for e in b.entries if ntpath.basename(str(e.path)) == "h1089B1A14.hkx.dcx"); raw, typ = decompress(e.data)
        e.data = compress(change(b, bytes(raw)), typ); (t / tag).mkdir(); b.write(t / tag / "h14_01_00_00.hkxbhd")
        for f in ("l14_01_00_00.hkxbhd", "l14_01_00_00.hkxbdt"): (t / tag / f).write_bytes((t / "a" / f).read_bytes())
        try: S.apply_collisions(t / tag, t / (tag + "_out")); print(tag, "ACCEPTED (bad)")
        except RuntimeError as x: print(tag, "refused:", x)
    def moved(b, raw): m = MapCollisionModel.from_bytes(raw); v = m.meshes[0].vertices.copy(); v[0][0] += .25; m.meshes[0].vertices = v; return m.to_hkx(mopp_builder="mopper").to_bytes()
    def material(b, raw): m = MapCollisionModel.from_bytes(raw); m.meshes[0].material_index = 27; return m.to_hkx(mopp_builder="mopper").to_bytes()
    def foreign(b, raw): return bytes(decompress(next(e for e in b.entries if ntpath.basename(str(e.path)).lower() == "h1008b1a14.hkx.dcx").data)[0])
    bad("moved_vertex", moved); bad("lava_material", material); bad("foreign_mesh", foreign)
