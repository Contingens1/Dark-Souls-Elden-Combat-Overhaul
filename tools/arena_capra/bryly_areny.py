"""bryly_areny.py - the visible part: edits the map pieces m2330B1 (houses, ground), m2350B1 (backdrop house) and the plants m2338B1, m2343B1-m2346B1."""
import sys
from pathlib import Path
import numpy as np
from bryly import Piece
from scena import GAME, MAP, find, msb
import uklad as U


LM = (.7617, .684)   # an evenly lit spot of the light map (grey 48, like the whole courtyard)


def houses(P):
    # 1. the right-hand houses with everything on them; parts of the north wall (they start behind w 19.6) stay
    e1 = P.find((2.05, 10.7, -.35, 25, -.95, 8.45), keep=lambda k, lo, hi, t: "grass_ground" in t or hi[2] < -.45 and lo[1] < -.2)
    rest = [x for x in P.find((1.9, 10.7, -.35, 25, 7.0, 22.2), keep=lambda k, lo, hi, t: lo[2] > 19.6 or "grass_ground" in t) if x not in set(e1)]
    red = P.find((11.2, 16.9, -1.5, 13, 4.2, 11.3)); P.move(e1, U.shift_e1); P.move(rest, U.shift(U.SHIFT)); P.move(red, U.shift(2.6)); print("  moved: e1", len(e1), "e2 e3", len(rest), "backdrop", len(red))
    # 3. rubble and the plank door from the niche of the old right-hand house, its broken leaf on the ground, loose stones in the middle
    r = P.find((2.0, 7.3, -1, 2.8, 13.9, 16.5)) + P.find((10.0, 12.8, -.2, .3, 14.4, 16.5), keep=lambda k, lo, hi, t: t != "m10_door_01") + P.find((-2.3, 3.5, -.2, .6, 7, 17), keep=lambda k, lo, hi, t: t != "m10_section_01"); P.delete(r); print("  rubble and stones:", len(r))
    air = lambda k, lo, hi, t: "ivy" not in t or hi[1] > 9; r = P.find((-1.0, 9.3, -.5, 5, .7, 5.2), inside=False, keep=air) + P.find((-2.5, 9.3, -.5, 5, 5.2, 10.4), inside=False, keep=air) + P.find((-.95, 9.3, -.5, 5, 10.4, 20.1), inside=False, keep=air); P.delete(r); print("  ivy left hanging in the air:", len(r))
    # 4. the open archway of the house (4 m deep, 2 m wide: a trap for the camera and the dogs) is boarded up
    k = mesh_of(P, "m10_wood_passage"); d = texture_scale(P, k, 1); print("  planks uv per metre", d.round(3)); m = max(d); P.quad(k, (11.42, -.1, 13.95), (0, 0, 1), (0, 1, 0), 2.6, 2.75, (0, 0), (.45, .45), LM, (-1, 0, 0))


def dressing(P):
    # 5. the big plaster wall in the north gets ivy above the arcade: sheets of the left house wall, turned by 90 degrees (their front looks along -w)
    q = P.find((-3.75, -2.85, 5.4, 14, 6.0, 15.2), keep=lambda k, lo, hi, t: "ivy" not in t); P.take(P, q, lambda p: np.c_[p[:, 2] - 4.6, p[:, 1] + 1.5, 20.93 - (p[:, 0] + 3.25)], [[0, 0, 1], [0, 1, 0], [-1, 0, 0]], group="north ivy"); print("  ivy sheets on the north wall:", len(q))
    q = P.find((5.6, 5.9, -1.3, 12.0, 18.0, 21.7), keep=lambda k, lo, hi, t: t != "m10_wall_building_04"); assert len(q) == 1, q; P.delete(q)   # inner wall of the old right-hand house, seen from the east only
    # 6. window frame of the house by the fog: it stands out of the wall the camera slides along, so it filled a third of the picture right at the entrance (the wall behind it is whole)
    q = P.find((-2.05, -1.65, .7, 2.6, 2.0, 3.5), keep=lambda k, lo, hi, t: t not in ("m10_window_set", "m10_section_01")); P.delete(q); print("  window by the fog removed:", len(q))
    # 7. ivy that hangs away from the left wall and the corner by the fog, below the height of the camera: seen from behind it was a band of dark leaves in the air
    q = P.find((-2.0, -.95, .1, 3.9, -.1, 5.3), inside=False, keep=lambda k, lo, hi, t: "ivy" not in t or hi[0] < -1.5 and lo[2] > .3 or hi[2] < .3) + P.find((-2.75, -1.5, .1, 3.4, 2.9, 5.0), inside=False, keep=lambda k, lo, hi, t: "ivy" not in t); P.delete(q); print("  ivy by the fog removed:", len(q))


def plants(P, name):
    """Trees and tall plants leave the floor: ferns and broad leaves go to the walls, low tufts stay where grass lies; one tree in the south-east corner, one in the north-east."""
    T = lambda *t: (lambda k, lo, hi, x: x not in t); C = lambda x: (lambda q: ((q.min(0) + q.max(0)) / 2, q.min(0), q.max(0)))(P.p[x[0]][P.t[x[0]][P.c[x[0]] == x[1]]].reshape(-1, 3)); dead, far = [], [0, -60, 0]
    if name == "m2345B1":   # the tall tree stays in the corner between the stairs and the landing (its trunk closes that corner: without it the boss cut it and fell down) and a copy goes to the south-east corner
        old = [x for x in P.find((-3.4, 1.45, -.3, 9, 15.5, 20.7), keep=T("m10_tree_01", "m10_01_reaf_01", "m10_01_grass_10")) if "grass" in P.tex(x[0]) and C(x)[2][0] < .9 or "grass" not in P.tex(x[0]) and C(x)[2][1] > 2.5]; P.take(P, old, lambda p: p, group="old place"); print("  tall tree stays by the stairs:", len(old), "parts"); own = set(P.taken.values()) if hasattr(P, "taken") else set()
        P.move(P.find((-3.4, 3.0, -.3, 9, 15.5, 20.7), keep=lambda k, lo, hi, t: k in own), U.shift(*U.TREE_SE)); q = [x for x in P.find((5, 14, -1, 3.1, -2, 6), keep=T("m10_01_reaf_01")) if C(x)[2][1] < 3.4]; P.delete(q); print("  tall tree, copy in the south-east corner, low branches cut:", len(q)); return
    if name == "m2343B1": q = P.find((-.6, 3.8, -.5, 6, 6.8, 11), inside=False, keep=T("m10_tree_01", "m10_01_reaf_01")); P.move(q, U.shift(*U.TREE_NE)); print("  tree to the north-east corner:", len(q)); P.move(P.find((2, 4, .4, 1.4, 11, 13.5), keep=T("m10_ivy_05")), U.shift(U.SHIFT))
    if name == "m2338B1": dead += P.find((.6, 8, -.5, 9, .1, 20), inside=False, keep=T("m10_tree_01", "m10_01_reaf_01")); P.move(P.find((4.5, 5.5, 0, 2, 1, 3), keep=T("m10_grass_05")), U.shift_e1)
    if name == "m2344B1": dead += P.find((4, 8, -.5, 3, 13, 17), inside=False, keep=T("m10_tree_01", "m10_01_reaf_01"))
    n = cut = 0
    for x in P.find((-2.7, 5.4, -.5, 1.5, .3, 20.4), inside=False, keep=T("m10_01_grass_10", "m10_ivy_05")):
        c, lo, hi = C(x); u, w = c[0], c[2]
        if u < 1.2: v = -2.95 + (u + 3.3) * .15 if w < 9.6 else -.95 + (u + 3.3) * .07; P.move([x], U.shift(v - u)); n += 1
        elif w > 12: P.move([x], U.shift(4.4 + (u - 1.2) * 1.4 - u, 18.75 - (w - 12) * .06 - w)); n += 1
        else: P.move([x], U.shift(10.55 + (u - 1.2) * .1 - u)); n += 1
    from uroda import cover
    for x in P.find((-3, 5.4, -.3, .6, .3, 20.4), inside=False, keep=T("m10_01_grass_20", "m10_01_grass_01")):
        c, lo, hi = C(x)
        if cover(np.array([[c[0], c[2]]]))[0] < .55: dead.append(x); cut += 1
    low = [x for x in P.find((-3, 5.4, -.3, .5, .3, 20.4), inside=False, keep=T("m10_01_grass_20", "m10_01_grass_01", "m10_01_grass_10", "m10_ivy_05")) if x not in set(dead)][:: 2]
    if low: q = [y for y in low if cover(np.array([[C(y)[0][0] + 6.6, C(y)[0][2]]]))[0] > .6 and C(y)[0][0] + 6.6 < 10.6]; P.copy(q, U.shift(6.6)); print("  tufts copied to the new half:", len(q))
    P.delete(dead); print("  moved to the walls:", n, "cut on the cobbles:", cut, "removed:", len(dead))


def texture_scale(P, k, axis):
    """uv per metre along an arena axis, from the largest triangles of mesh k (median of |d uv / d axis|)."""
    p, v, t = P.p[k], P.v[k]["uv_0"].astype(float), P.t[k]; out = []
    for a, b, c in t:
        M = np.array([p[b] - p[a], p[c] - p[a]]); D = np.array([v[b] - v[a], v[c] - v[a]])
        if np.linalg.norm(np.cross(*M)) < 1: continue
        G = np.linalg.pinv(M) @ D; out.append(np.abs(G[axis]))
    return np.median(out, 0) if out else np.array([.2, .2])


def mesh_of(P, tex, last=False): k = [k for k in range(len(P.f.meshes)) if P.tex(k) == tex]; return k[-1 if last else 0]


def filler(P):
    """The ground under the new house front (the stock quad ends there)."""
    g = mesh_of(P, "m10_01_grass_ground_02"); p, uv, T = P.p[g][:, [0, 2]], P.v[g]["uv_0"].astype(float), P.t[g]; e, f = p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]; area = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]); c = p[T].mean(1)
    i = T[np.argmax(area * ((c[:, 0] > 3) & (c[:, 0] < 10) & (c[:, 1] < 9)))]; A = np.linalg.solve(np.c_[p[i], np.ones(3)], uv[i])   # uv of the ground under the house as a linear function of (u, w)
    a, su, sw = np.array([10.0, -.7]), 4.5, 9.6; P.quad(g, (a[0], U.FLOOR - .012, a[1]), (1, 0, 0), (0, 0, 1), su, sw, (0, 0), (1, 1), LM, (0, 1, 0)); n = len(P.v[g]); q = P.p[g][n - 4:][:, [0, 2]]; P.v[g]["uv_0"][n - 4:] = np.c_[q, np.ones(4)] @ A


def build(out, base=None):
    import swiatlo, uroda
    M = msb(base); part = {str(p.Name): p for p in M.Parts.MapPieces}; path = lambda n: find(f"map/{MAP}/{n}A10.flver.dcx", base); dst = lambda n: Path(out) / f"map/{MAP}/{n}A10.flver.dcx"; get = lambda n: Piece(path(n), part[n])
    print("m2330B1"); P, S = get("m2330B1"), get("m2330B1"); light = next(x.path for x in P.f.meshes[0].material.textures if "ightmap" in str(x.texture_type)); stock = set(range(len(P.v)))
    houses(P); filler(P); dressing(P); Q = get("m2300B1"); uroda.arcade(P, Q, light); uroda.south(P, S, light); uroda.torches(P, get("m2350B1")); uroda.rubble(P, Q, light); uroda.ground(P, light); swiatlo.relight(P, {k for k in range(len(P.v)) if k in stock}); P.save(dst("m2330B1"))
    print("m2350B1"); P = get("m2350B1"); b = P.find((9.3, 15.3, -1.6, 14, -1.7, 5.8)); P.delete(b); print("  backdrop house removed:", len(b)); P.save(dst("m2350B1"))
    for n in ("m2338B1", "m2343B1", "m2344B1", "m2345B1"): print(n); P = get(n); plants(P, n); P.save(dst(n))


if __name__ == "__main__": build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
