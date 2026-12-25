"""strop.py [h|l] - what is above the arena floor: for a grid of points in the arena the height of the first collision surface over the floor (m), from the game's own map collision."""
import sys; from pathlib import Path; import numpy as np
T = Path(r"C:/DSMod/workspace/toolsy"); sys.path[:0] = [str(T / "soulstruct/src"), str(T / "soulstruct-havok/src")]
from soulstruct.containers import Binder; from soulstruct.dcx import decompress; from soulstruct.havok.fromsoft.darksouls1r import MapCollisionModel
p = sys.argv[1] if len(sys.argv) > 1 else "h"; B = Binder.from_path(Path(__file__).resolve().parents[1] / f"poc_mod/files/map/m14_01_00_00/{p}14_01_00_00.hkxbhd"); T3 = []; names = []; bad = 0
for e in B.entries:
    raw = decompress(e.data)[0] if e.data[:3] == b"DCX" else e.data
    try: m = MapCollisionModel.from_bytes(raw)
    except Exception as x: bad += 1; print("skip", e.name, repr(x)[:80]); continue
    for q in m.meshes:
        v = np.asarray(q.vertices, float)[:, :3]; f = np.asarray(q.faces)[:, :3].astype(int)
        if len(f): t = v[f]; T3.append(t); names += [e.name] * len(t)
t = np.concatenate(T3); names = np.array(names); lo, hi = t.min(1), t.max(1); print("triangles", len(t), "skipped", bad, "bounds", t.reshape(-1, 3).min(0).round(), t.reshape(-1, 3).max(0).round())
def column(x, z):
    k = np.where((lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 2] <= z) & (hi[:, 2] >= z))[0]; a, b, c = t[k, 0], t[k, 1], t[k, 2]
    d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2]); ok = abs(d) > 1e-9; k, a, b, c, d = k[ok], a[ok], b[ok], c[ok], d[ok]
    u = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d; w = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d; s = (u >= 0) & (w >= 0) & (u + w <= 1)
    y = u * a[:, 1] + w * b[:, 1] + (1 - u - w) * c[:, 1]; return sorted(zip(y[s].round(1), names[k[s]]))
print("height of the first surface above the floor (Y -304), columns X, rows Z; '-' = nothing"); X = range(260, 500, 20); print("      " + "".join(f"{x:6d}" for x in X))
for z in range(30, 210, 15): print(f"{z:5d} " + "".join(f"{(lambda c: f'{c[0][0] + 304:.0f}' if c else '-')([c for c in column(x + .01, z + .01) if c[0] > -300]):>6}" for x in X))
print("column at the lab centre (392,118):", column(392.01, 118.01))
