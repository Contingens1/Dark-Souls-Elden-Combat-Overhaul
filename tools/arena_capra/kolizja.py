"""kolizja.py - the collision of the arena (h1122B1 / l1122B1): the stock triangles inside the courtyard go, one flat floor and plain walls along the visible fronts come (uklad.WALLS); stairs and landing stay. All other entries of the
archives stay byte for byte; both archives of the base are read, so a base folder with foreign entries keeps them."""
from __future__ import annotations
import ntpath, sys
from pathlib import Path
import numpy as np
from scena import GAME, MAP, find, to_local, to_world
import uklad as U
MODEL = "1122B1"; KEEP_S = .02   # stock triangles whose centre lies south of this depth stay (fog door, passage)


def strips():
    """Walls, stone floor and grass floor of the arena: [(vertices, faces)] in arena axes. The floor is one plane; its cells differ only in the material (sound and dust of the steps)."""
    from uroda import cover
    V, F = [], []
    for line, top in U.WALLS:
        for a, b in zip(line, line[1:]): n = len(V); V += [(a[0], -.6, a[1]), (b[0], -.6, b[1]), (b[0], top, b[1]), (a[0], top, a[1])]; F += [(n, n + 1, n + 2), (n, n + 2, n + 3), (n, n + 2, n + 1), (n, n + 3, n + 2)]   # both sides
    for top, line in U.LIDS: n = len(V); V += [(a, top, b) for a, b in line]; F += [(n, n + 1, n + 2), (n, n + 2, n + 3), (n, n + 2, n + 1), (n, n + 3, n + 2)]
    u = np.linspace(-3.6, 12.4, 17); w = np.linspace(-.5, 21.6, 23); G = np.array([(a, U.FLOOR + .005, b) for b in w for a in u]); f = [[], []]
    for j in range(len(w) - 1):
        for i in range(len(u) - 1): n = j * len(u) + i; c = np.array([[(u[i] + u[i + 1]) / 2, (w[j] + w[j + 1]) / 2]]); f[int(cover(c)[0] > .5)] += [(n, n + len(u), n + 1), (n + 1, n + len(u), n + len(u) + 1)]
    return (np.array(V, float), np.array(F)), (G, np.array(f[0])), (G, np.array(f[1]))


def model(raw, name, report):
    from soulstruct.havok.fromsoft.darksouls1r import MapCollisionModel
    from soulstruct.havok.fromsoft.shared.map_collision import MapCollisionModelMesh
    m = MapCollisionModel.from_bytes(raw); assert m.name.lower() == name.lower(), m.name; (wv, wf), (sv, sf), (gv, gf) = strips(); out = []; done = [0, 0]
    s5 = next(s for s in m.meshes if int(s.material_index) == 5); q5 = to_local(np.asarray(s5.vertices, float)[:, :3])[np.asarray(s5.faces, int)[:, :3]]; UP = np.sign(np.cross(q5[:, 1] - q5[:, 0], q5[:, 2] - q5[:, 0])[:, 1].sum())
    for s in m.meshes:
        v, f, mat = np.asarray(s.vertices, float)[:, :3], np.asarray(s.faces, int)[:, :3], int(s.material_index); q = to_local(v); c = q[f].mean(1); lo, hi = q[f].min(1), q[f].max(1)
        floor = mat == 5; stairs = (hi[:, 0] < U.STAIRS[0]) & (hi[:, 2] > U.STAIRS[1]) & (mat != 4) | (lo[:, 2] > 20.4) & (hi[:, 0] < 3.2) & (hi[:, 1] > 5) | (lo[:, 2] > 19.6) & (lo[:, 0] > -.95) & (hi[:, 0] < 3.0) & (hi[:, 2] < 28.5) | (mat == 4) & (lo[:, 0] > -1.3) & (hi[:, 0] < .15) & (lo[:, 2] > 17.2) & (hi[:, 2] < 19.3); k = ~((c[:, 2] > KEEP_S) & (hi[:, 2] > .3) & (c[:, 0] > -3.7) & (c[:, 0] < 16) & (c[:, 2] < 21.7)) | stairs if not floor else (lo[:, 2] > 20.9)
        n = np.cross(q[f][:, 1] - q[f][:, 0], q[f][:, 2] - q[f][:, 0])
        if floor and not done[0]:   # winding of the stock floor
            up = np.sign(n[:, 1].sum()); flip = np.sign(np.cross(gv[gf[0][1]] - gv[gf[0][0]], gv[gf[0][2]] - gv[gf[0][0]])[1]) != up; g = gf[:, ::-1] if flip else gf; v, f, k = np.r_[v, to_world(gv)], np.r_[f, g + len(v)], np.r_[k, np.ones(len(g), bool)]; done[0] = 1
        elif mat == 1 and not done[1]:
            t = sf if np.sign(np.cross(sv[sf[0][1]] - sv[sf[0][0]], sv[sf[0][2]] - sv[sf[0][0]])[1]) == UP else sf[:, ::-1]; v, f, k = np.r_[v, to_world(wv), to_world(sv)], np.r_[f, wf + len(v), t + len(v) + len(wv)], np.r_[k, np.ones(len(wf) + len(t), bool)]; done[1] = 1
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
