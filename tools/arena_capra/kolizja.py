"""kolizja.py - the collision of the arena (h1122B1 / l1122B1): the stock triangles inside the courtyard go, one flat floor and plain walls along the visible fronts come (uklad.WALL). All other entries of the
archives stay byte for byte; both archives of the base are read, so a base folder with foreign entries keeps them."""
from __future__ import annotations
import ntpath, sys
from pathlib import Path
import numpy as np
from scena import GAME, MAP, find, to_local, to_world
import uklad as U
MODEL = "1122B1"; KEEP_S = .02   # stock triangles whose centre lies south of this depth stay (fog door, passage)


def strips():
    """Walls and floor of the arena: [(material, vertices, faces)] in arena axes."""
    V, F = [], []; L = U.WALL[::-1]   # closed on the south side by the two pieces beside the fog door
    runs = [(U.WALL[0], (U.GATE[0], .05)), ((U.GATE[1], .05), U.WALL[-1])] + list(zip(U.WALL, U.WALL[1:]))
    for a, b in runs:
        n = len(V); V += [(a[0], -.6, a[1]), (b[0], -.6, b[1]), (b[0], U.WALL_TOP, b[1]), (a[0], U.WALL_TOP, a[1])]; F += [(n, n + 1, n + 2), (n, n + 2, n + 3), (n, n + 2, n + 1), (n, n + 3, n + 2)]   # both sides
    u = [-3.6, -1.7, 1.9, 5.2, 8.6, 12.4]; w = [-.5, 4, 8, 12, 16, 21.6]; G = [(a, U.FLOOR + .005, b) for b in w for a in u]; f = []
    for j in range(len(w) - 1):
        for i in range(len(u) - 1): n = j * len(u) + i; f += [(n, n + len(u), n + 1), (n + 1, n + len(u), n + len(u) + 1)]
    return (np.array(V, float), np.array(F)), (np.array(G, float), np.array(f))


def model(raw, name, report):
    from soulstruct.havok.fromsoft.darksouls1r import MapCollisionModel
    from soulstruct.havok.fromsoft.shared.map_collision import MapCollisionModelMesh
    m = MapCollisionModel.from_bytes(raw); assert m.name.lower() == name.lower(), m.name; (wv, wf), (gv, gf) = strips(); out = []; done = [0, 0]
    for s in m.meshes:
        v, f, mat = np.asarray(s.vertices, float)[:, :3], np.asarray(s.faces, int)[:, :3], int(s.material_index); q = to_local(v); c = q[f].mean(1); lo, hi = q[f].min(1), q[f].max(1)
        floor = mat == 5; k = ~((c[:, 2] > KEEP_S) & (hi[:, 2] > .3) & (c[:, 0] > -3.7) & (c[:, 0] < 16) & (c[:, 2] < 21.7)) if not floor else (lo[:, 2] > 20.9)
        n = np.cross(q[f][:, 1] - q[f][:, 0], q[f][:, 2] - q[f][:, 0])
        if floor and not done[0]:   # winding of the stock floor
            up = np.sign(n[:, 1].sum()); g = gf if np.sign(np.cross(gv[gf[0][1]] - gv[gf[0][0]], gv[gf[0][2]] - gv[gf[0][0]])[1]) == up else gf[:, ::-1]; v, f, k = np.r_[v, to_world(gv)], np.r_[f, g + len(v)], np.r_[k, np.ones(len(g), bool)]; done[0] = 1
        elif mat == 1 and not done[1]: v, f, k = np.r_[v, to_world(wv)], np.r_[f, wf + len(v)], np.r_[k, np.ones(len(wf), bool)]; done[1] = 1
        used, j = np.unique(f[k], return_inverse=True); report.append(f"{name} mat {mat}: {len(s.faces)} -> {int(k.sum())} triangles")
        if len(used): out.append(MapCollisionModelMesh(vertices=np.c_[v[used], np.zeros(len(used))].astype(np.float32), faces=j.reshape(-1, 3).astype(np.uint16), material_index=mat))
    assert done == [1, 1], done; raw2 = MapCollisionModel(name=m.name, meshes=out).to_hkx(mopp_builder="mopper").to_bytes(); r = MapCollisionModel.from_bytes(raw2); assert sum(len(x.faces) for x in r.meshes) == sum(len(x.faces) for x in out) and r.name == m.name; return raw2


def build(out, base=None):
    from soulstruct.containers import Binder
    from soulstruct.dcx import compress, decompress
    rep = []
    for p in "hl":
        src = find(f"map/{MAP}/{p}10_01_00_00.hkxbhd", base); b = Binder.from_path(src); e = next(e for e in b.entries if ntpath.basename(str(e.path)).lower().startswith(f"{p}{MODEL}".lower())); raw, typ = decompress(e.data)
        e.data = compress(model(bytes(raw), f"{p}{MODEL}", rep), typ); d = Path(out) / f"map/{MAP}/{p}10_01_00_00.hkxbhd"; d.parent.mkdir(parents=True, exist_ok=True); d.unlink(missing_ok=True); d.with_suffix(".hkxbdt").unlink(missing_ok=True); b.write(d)
    print("\n".join("  " + r for r in rep))


if __name__ == "__main__": build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
