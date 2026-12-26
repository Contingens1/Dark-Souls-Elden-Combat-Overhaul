"""nawigacja.py - the navmesh of the arena (n1122B1) and its box in the .mcp. The stock mesh also covers the passage and the stairs outside the fog; those triangles keep their numbers, because the .mcg names the
triangles of the map's gates by number (checked here). Only the floor of the courtyard is replaced (at least as many new triangles as old ones, so no number is left empty), by one regular sheet that meets the stock triangles of the stairs and of the drop from the ledge above the gate."""
from __future__ import annotations
import ntpath, sys
from pathlib import Path
import numpy as np
from scena import GAME, MAP, find, msb, to_local, to_world
import uklad as U
MODEL = "1122B1"
# rows of the sheet from the fog door to the gate: depth w, then u; about 0.5 m away from the walls as in the stock mesh. Two points of the first row meet the stock passage, the first two of row 6 the foot of the stock stairs
ROWS = [([.55, .6, .5, 1.15, 1.15, 1.15], [-1.45, -.6, .8, 3.4, 6.1, 8.4]), (4.4, [-1.45, -.6, .8, 3.9, 7.4, 10.7]), (5.6, [-2.65, -1.0, .8, 3.9, 7.4, 10.7]), (7.5, [-2.7, -1.4, .6, 3.9, 7.4, 10.5]), (9.1, [-2.75, -1.75, -.5, 3.9, 7.4, 10.5]), (10.52, [-2.75, -1.79, -.72, 3.9, 7.4, 9.75]),
        (12.3, [-.72, 3.9, 7.4, 9.75]), (14.2, [-.72, 3.9, 7.4, 10.4]), (16.0, [-.70, 3.9, 7.2, 10.2]), (17.4, [.15, 3.3, 6.6, 9.35]), (18.45, [.3, 2.15, 5.0, 8.3]), ([19.36, 19.36], [.14, 2.28])]
LINKS = {1: "passage", 2: "passage", 30: "stairs", 31: "stairs", -2: "drop", -1: "drop"}   # drop: the stock way down from the landing over the ledge above the gate (flag 8)


def sheet():
    V, T, first = [], [], []
    for w, us in ROWS: first.append(len(V)); V += [(u, U.FLOOR, (w[i] if isinstance(w, list) else w)) for i, u in enumerate(us)]
    for j in range(len(ROWS) - 1):
        K, L = len(ROWS[j][1]), len(ROWS[j + 1][1]); o = 2 if (K, L) == (6, 4) else 0   # behind the foot of the stairs the sheet goes on without its first two columns
        for i in range(min(K - o, L) - 1): a, b = first[j] + o + i, first[j + 1] + i; T += [(a, b, a + 1), (a + 1, b, b + 1)]
    return np.array(V, float), T


def connect(tris):
    """Neighbour across each edge (v0-v1, v1-v2, v2-v0), -1 = border."""
    E = {}
    for i, t in enumerate(tris):
        for a, b in ((0, 1), (1, 2), (2, 0)): E.setdefault(frozenset((t[a], t[b])), []).append(i)
    assert max(map(len, E.values())) <= 2; f = lambda i, a, b: next((x for x in E[frozenset((a, b))] if x != i), -1); return [(f(i, t[0], t[1]), f(i, t[1], t[2]), f(i, t[2], t[0])) for i, t in enumerate(tris)]


def build(out, base=None):
    from soulstruct.base.maps.navmesh.mcg import MCG
    from soulstruct.base.maps.navmesh.mcp import MCP
    from soulstruct.base.maps.navmesh.nvm import NVM, NVMTriangle
    from soulstruct.containers import Binder
    from soulstruct.utilities.maths import Vector3
    M = msb(base); idx = [str(p.Name) for p in M.Parts.Navmeshes].index("n1122B1"); src = find(f"map/{MAP}/{MAP}.nvmbnd.dcx", base); b = Binder.from_path(src); e = next(e for e in b.entries if MODEL in str(e.path)); n = NVM.from_bytes(bytes(e.data))
    q = to_local(n.vertices); old = [tuple(int(x) for x in t.vertex_indices) for t in n.triangles]; c = np.array([q[list(t)].mean(0) for t in old]); stairs = [i for i in range(len(old)) if c[i, 2] > U.STAIRS[1] and ((q[list(old[i])][:, 1] > .5).any() and q[list(old[i])][:, 0].max() < U.STAIRS[0] or (q[list(old[i])][:, 1] > 4).any() and q[list(old[i])][:, 0].max() < 2.4)]; inside = [i for i in range(len(old)) if c[i, 2] > .55 and abs(c[i, 1]) < 9 and c[i, 1] > -.6 and i not in stairs]; assert len(stairs) == 26, stairs
    g = MCG.from_path(find(f"map/{MAP}/{MAP}.mcg", base)); named = {t for x in g.edges if x.navmesh_index == idx for t in (*x.node_a_triangles, *x.node_b_triangles)}; assert named and not named & set(inside), "a gate of the map lies inside the arena"
    V, T = sheet(); print("  sheet", len(T), "stock triangles replaced", len(inside)); assert len(T) >= len(inside), (len(T), len(inside)); s = lambda t, p: np.sign(np.cross(p[t[1]] - p[t[0]], p[t[2]] - p[t[0]])[1]); up = s(old[7], q)
    # the two vertices of the stock passage are shared, so both sheets touch along one edge
    link = {}; keep = [i for i in range(len(old)) if i not in set(inside)]; used = {v for i in keep for v in old[i]}
    for k in sorted(x % len(V) for x in LINKS): j = min(used, key=lambda v: np.linalg.norm(q[v] - V[k])); assert np.linalg.norm(q[j] - V[k]) < .15, (V[k], q[j]); link[k] = j
    n0 = len(q); num = [link.get(k, n0 + k) for k in range(len(V))]; new = [tuple(num[x] for x in (t if s(t, V) == up else t[::-1])) for t in T]; tri = list(old); slots = inside + list(range(len(old), len(old) + len(new) - len(inside))); tri += [None] * (len(new) - len(inside))
    for i, t in zip(slots, new): tri[i] = t
    allv = np.r_[np.asarray(n.vertices, float), to_world(V)].astype(np.float32); con = connect(tri); flags = [int(n.triangles[i].flags) if i < len(old) and i not in set(inside) else 0 for i in range(len(tri))]
    for i in keep: assert con[i] == tuple(n.triangles[i].connected_indices) or c[i, 2] > -2.1 or -1 in con[i], (i, con[i], n.triangles[i].connected_indices)
    proto = n.triangles[0]; out_n = NVM(big_endian=False, vertices=allv, triangles=[NVMTriangle(t, connected_indices=k, obstacle_count=0, flags=type(proto.flags)(f)) for t, k, f in zip(tri, con, flags)], event_entities=n.event_entities); e.data = out_n.to_bytes()
    seen, st = {slots[0]}, [slots[0]]
    while st:
        for x in con[st.pop()]:
            if x >= 0 and x not in seen: seen.add(x); st.append(x)
    assert set(slots) <= seen and 7 in seen and set(range(10, 16)) <= seen, ("the arena is cut off from the passage or the stairs", set(stairs) - seen)
    d = Path(out) / f"map/{MAP}/{MAP}.nvmbnd.dcx"; d.parent.mkdir(parents=True, exist_ok=True); d.unlink(missing_ok=True); b.write(d)
    m = MCP.from_path(find(f"map/{MAP}/{MAP}.mcp", base)); a = m.aabbs[idx]; W = to_world(V); lo, hi = W.min(0) - [.5, 1.5, .5], W.max(0) + [.5, 1.5, .5]; print("  mcp box", a.aabb_start, a.aabb_end, "links", a.connected_navmesh_part_indices)
    a.aabb_start = Vector3(np.minimum(lo, list(a.aabb_start)).tolist()); a.aabb_end = Vector3(np.maximum(hi, list(a.aabb_end)).tolist()); d = Path(out) / f"map/{MAP}/{MAP}.mcp"; d.unlink(missing_ok=True); m.write(d); print("     ->", a.aabb_start, a.aabb_end)
    print(f"  navmesh: {len(old)} -> {len(tri)} triangles, {len(inside)} stock ones replaced, gates {sorted(named)}")


if __name__ == "__main__": build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
