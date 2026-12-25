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
    # 2. stairs, landing, the pier under it, planks
    st = P.find((-3.4, -.3, -.8, 8.2, 10.4, 22.0), keep=lambda k, lo, hi, t: "ivy" in t and hi[0] < -2.7 or lo[2] > 20.3 or "side_01" in t and hi[0] < -2.9); P.delete(st); print("  removed around the stairs:", len(st))
    # 3. rubble and the plank door from the niche of the old right-hand house, loose stones in the middle
    r = P.find((2.0, 7.3, -1, 2.8, 13.9, 16.5)) + P.find((-2.3, 3.5, -.2, .6, 7, 17), keep=lambda k, lo, hi, t: t != "m10_section_01"); P.delete(r); print("  rubble and stones:", len(r))
    air = lambda k, lo, hi, t: "ivy" not in t or hi[1] > 9; r = P.find((-1.0, 9.3, -.5, 5, .7, 5.2), inside=False, keep=air) + P.find((-2.5, 9.3, -.5, 5, 5.2, 20.1), inside=False, keep=air); P.delete(r); print("  ivy left hanging in the air:", len(r))
    # 4. the open archway of the house (4 m deep, 2 m wide: a trap for the camera and the dogs) is boarded up
    k = mesh_of(P, "m10_wood_passage"); d = texture_scale(P, k, 1); print("  planks uv per metre", d.round(3)); m = max(d); P.quad(k, (11.42, -.1, 13.95), (0, 0, 1), (0, 1, 0), 2.6, 2.75, (0, 0), (.45, .45), LM, (-1, 0, 0))


def dressing(P):
    # 5. the corner behind the old stairs had no wall below 5.5 m (nobody could see it): the stone of the wall next to it goes on
    k = mesh_of(P, "m10_wall_building_01"); su, sh = max(texture_scale(P, k, 0)), max(texture_scale(P, k, 1)); c = P.t[k][np.abs(P.p[k][P.t[k]].mean(1) - [-1.1, 2.5, 20.5]).max(1) < 3.2]; lm = np.median(P.v[k]["uv_1"][np.unique(c)], 0) if len(c) else LM
    P.quad(k, (-3.3, -.1, 20.52), (1, 0, 0), (0, 1, 0), 2.0, 5.75, (0, 0), (su, -sh), lm, (0, 0, -1)); print("  corner wall: uv per metre", round(su, 3), round(sh, 3), "light", np.round(lm, 3), "from", len(c), "triangles")
    # 6. the big bare plaster wall in the north gets ivy: sheets of the left house wall, turned by 90 degrees (their front looks along -w)
    q = P.find((-3.75, -2.85, .9, 14, 7.0, 15.2), keep=lambda k, lo, hi, t: "ivy" not in t); P.copy(q, lambda p: np.c_[p[:, 2] - 4.6, p[:, 1], 20.93 - (p[:, 0] + 3.25)], [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]); print("  ivy sheets on the north wall:", len(q))
    # 7. window frame of the house by the fog: it stands out of the wall the camera slides along, so it filled a third of the picture right at the entrance (the wall behind it is whole)
    q = P.find((-2.05, -1.65, .7, 2.6, 2.0, 3.5), keep=lambda k, lo, hi, t: t not in ("m10_window_set", "m10_section_01")); P.delete(q); print("  window by the fog removed:", len(q))


def plants(P, name):
    """Trees and tall plants leave the floor: low tufts stay (and are spread over the new half), broad leaves and ferns go to the walls, one tree stays, in the north-west corner."""
    inside = (-3.3, 5.3, -1, 9, .3, 20.6); T = lambda *t: (lambda k, lo, hi, x: x not in t); W = lambda u: -3.05 + (u + 3.3) * .25 if u < 1.2 else 10.0 + (u - 1.2) * .3
    if name == "m2345B1": P.move(P.find((-3.4, 3.0, -.3, 9, 15.5, 20.7), keep=lambda k, lo, hi, t: t.startswith("m10_01_grass")), U.shift(*U.TREE)); return
    if name in ("m2338B1", "m2343B1", "m2344B1"):
        dead = P.find((.6, 8, -.5, 9, .1, 20) if name == "m2338B1" else inside if name == "m2343B1" else (4, 8, -.5, 3, 13, 17), inside=False, keep=T("m10_tree_01", "m10_01_reaf_01")); P.delete(dead); print("  trees removed:", len(dead))
    if name == "m2338B1": P.move(P.find((4.5, 5.5, 0, 2, 1, 3), keep=T("m10_grass_05")), U.shift_e1)
    if name == "m2343B1": P.move(P.find((2, 4, .4, 1.4, 11, 13.5), keep=T("m10_ivy_05")), U.shift(U.SHIFT))
    tall = P.find((-2.6, 5, -.5, 1.4, .3, 20.4), inside=False, keep=T("m10_01_grass_10")); n = 0
    for x in tall:
        k, g = x; q = P.p[k][P.t[k][P.c[k] == g]].reshape(-1, 3); c = (q.min(0) + q.max(0)) / 2; P.move([x], U.shift(W(c[0]) - c[0])); n += 1
    if name in ("m2343B1", "m2344B1"):
        low = P.find((-3, 5, -.3, .4, 1, 20), keep=T("m10_01_grass_20", "m10_01_grass_01")); low = low[::2]; P.copy(low, lambda p: U.shift(6.3, -5.5 if name == "m2343B1" else 1.5)(p)); print("  tufts copied:", len(low))
    print("  plants moved to the walls:", n)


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
    """South wall between the fog door and the first house (seen from both sides), and the ground under the new house front."""
    k = mesh_of(P, "m10_wall_building_09"); su, sh = texture_scale(P, k, 0), texture_scale(P, k, 1); print("  wall uv per metre", su.round(3), sh.round(3)); su, sh = max(su), max(sh); c = P.t[k][np.abs(P.p[k][P.t[k]].mean(1) - [2.5, 2.7, -.25]).max(1) < 2]; lm = np.median(P.v[k]["uv_1"][np.unique(c)], 0) if len(c) else (.5, .5); L = U.SHIFT + E_END - 3.9
    P.quad(k, (3.9, -.05, 0.0), (1, 0, 0), (0, 1, 0), L, TOP + .05, (0, 0), (su, -sh), lm, (0, 0, 1)); P.quad(k, (3.9, -.05, -.5), (1, 0, 0), (0, 1, 0), L, TOP + .05, (0, 0), (su, -sh), lm, (0, 0, -1)); P.quad(k, (3.9, TOP, -.5), (1, 0, 0), (0, 0, 1), L, .5, (0, 0), (su, sh), lm, (0, 1, 0))
    g = mesh_of(P, "m10_01_grass_ground_02"); p, uv, T = P.p[g][:, [0, 2]], P.v[g]["uv_0"].astype(float), P.t[g]; e, f = p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]; area = np.abs(e[:, 0] * f[:, 1] - e[:, 1] * f[:, 0]); c = p[T].mean(1)
    i = T[np.argmax(area * ((c[:, 0] > 3) & (c[:, 0] < 10) & (c[:, 1] < 9)))]; A = np.linalg.solve(np.c_[p[i], np.ones(3)], uv[i])   # uv of the ground under the house as a linear function of (u, w)
    a, su, sw = np.array([10.0, -.7]), 4.5, 9.6; P.quad(g, (a[0], U.FLOOR - .012, a[1]), (1, 0, 0), (0, 0, 1), su, sw, (0, 0), (1, 1), LM, (0, 1, 0)); n = len(P.v[g]); q = P.p[g][n - 4:][:, [0, 2]]; P.v[g]["uv_0"][n - 4:] = np.c_[q, np.ones(4)] @ A


E_END = 3.3
TOP = 6.25   # the stock panel next to it ends at 5.4; from the far end one would see the sky through the arch of the city wall behind it


def build(out, base=None):
    M = msb(base); part = {str(p.Name): p for p in M.Parts.MapPieces}; path = lambda n: find(f"map/{MAP}/{n}A10.flver.dcx", base); dst = lambda n: Path(out) / f"map/{MAP}/{n}A10.flver.dcx"
    print("m2330B1"); P = Piece(path("m2330B1"), part["m2330B1"]); houses(P); filler(P); dressing(P); P.save(dst("m2330B1"))
    print("m2350B1"); P = Piece(path("m2350B1"), part["m2350B1"]); b = P.find((9.3, 15.3, -1.6, 14, -1.7, 5.8)); P.delete(b); print("  backdrop house removed:", len(b)); P.save(dst("m2350B1"))
    for n in ("m2338B1", "m2343B1", "m2344B1", "m2345B1"): print(n); P = Piece(path(n), part[n]); plants(P, n); P.save(dst(n))


if __name__ == "__main__": build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
