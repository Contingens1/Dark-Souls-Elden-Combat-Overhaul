"""uroda.py - the look of the rebuilt courtyard, from parts the map already has: cobbles under broken grass, the arcade of the street outside (m2300B1) in front of the bare north wall, a second (closed) gate, piers and
battlements on the south wall, trees in the corners, wall torches with flame and light. Numbers in arena axes (u across, h up, w depth). Everything stands behind the walls of the collision (uklad.WALL)."""
from __future__ import annotations
import numpy as np
from bryly import Piece
from scena import MAP, find
import uklad as U
ID = lambda p: p
N2, S2 = U.turned("-w"), U.turned("+w")   # turns for parts that look to -u in the original


def moved(R, at, to):
    """Rotation R about the vertical, `at` lands on `to`."""
    at, to = np.array(at, float), np.array(to, float); return lambda p: (p - at) @ np.asarray(R).T + to


def noise(p, size, seed):
    """Smooth noise -1..1 over (u, w)."""
    g = np.random.default_rng(seed).uniform(-1, 1, (64, 64)); q = np.asarray(p) / size + 20; i = np.floor(q).astype(int); f = q - i; f = f * f * (3 - 2 * f); a = lambda x, y: g[(i[:, 0] + x) % 64, (i[:, 1] + y) % 64]
    return (a(0, 0) * (1 - f[:, 0]) + a(1, 0) * f[:, 0]) * (1 - f[:, 1]) + (a(0, 1) * (1 - f[:, 0]) + a(1, 1) * f[:, 0]) * f[:, 1]


def way(p, line):
    """Distance of points (u, w) to a broken line."""
    d = np.full(len(p), 1e9)
    for a, b in zip(line, line[1:]): a, b = np.array(a, float), np.array(b, float); t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1); d = np.minimum(d, np.linalg.norm(p - a - t[:, None] * (b - a), axis=1))
    return d


def cover(p):
    """How much grass lies on the cobbles (0..1): bare on the way from the fog to the gate, on the yard in the middle and to the doors, thick at the walls."""
    d = np.minimum.reduce([way(p, U.WAY) - 1.55, (np.hypot((p[:, 0] - U.YARD[0]) / U.YARD[2], (p[:, 1] - U.YARD[1]) / U.YARD[3]) - 1) * min(U.YARD[2:])] + [way(p, l) - .75 for l in U.SPURS])
    x = np.clip((d + .75 * noise(p, 1.7, 3) + .45 * noise(p, .6, 5) + .7) / 1.5, 0, 1); a = x * x * (3 - 2 * x); tuft = np.clip((noise(p, 1.1, 8) - .38) / .3, 0, 1) * .75; return np.clip(np.maximum(a, tuft), 0, 1)


def mesh_like(P, tex, mtd=None): return next(k for k in range(len(P.v)) if P.tex(k) == tex and (mtd is None or P.f.meshes[k].material.mat_def_path.endswith(mtd)))


def grid(us, ws, h):
    U_, W_ = np.meshgrid(us, ws, indexing="ij"); p = np.c_[U_.ravel(), np.full(U_.size, h), W_.ravel()]; n = len(ws); t = [(i * n + j, i * n + j + 1, (i + 1) * n + j) for i in range(len(us) - 1) for j in range(n - 1)]; t += [((i + 1) * n + j, i * n + j + 1, (i + 1) * n + j + 1) for i in range(len(us) - 1) for j in range(n - 1)]; return p, np.array(t)


def ground(P, light):
    us, ws = np.arange(-3.4, 12.21, .4), np.r_[np.arange(-.5, 21.0, .4)]
    k = P.new_mesh(P.f.meshes[mesh_like(P, "m10_floor_cobble")], light); p, t = grid(us, ws, U.FLOOR + .010); a = np.radians(24); s = .30; P.add(k, p, (0, 1, 0), (np.cos(a), 0, np.sin(a)), np.c_[p[:, 0] * np.cos(a) + p[:, 2] * np.sin(a), -p[:, 0] * np.sin(a) + p[:, 2] * np.cos(a)] * s, t)
    g = P.new_mesh(P.f.meshes[mesh_like(P, "m10_01_grass_ground_02", "_Alp.mtd")], light); us, ws = np.arange(-3.4, 12.21, .3), np.arange(-.5, 21.0, .3); p, t = grid(us, ws, U.FLOOR + .020); q = p[:, [0, 2]]; c = cover(q); c = np.where((q[:, 1] < .15), 1, c); P.add(g, p, (0, 1, 0), (1, 0, 0), q * .356, t, np.c_[np.ones((len(q), 3)), c]); print(f"  ground: {100 * (c < .5).mean():.0f} % cobbles"); return [k, g]


def arcade(P, Q, light):
    """The house front of the street outside with its arcade, 8 m wide, turned by 90 degrees to stand before the north wall."""
    x = Q.find((-4.3, -1.3, -.7, 10.6, -18.1, -8.7), keep=lambda k, lo, hi, t: "grass" in t or t in ("m10_01_grass_03", "m10_roof_01")); f = lambda p: np.c_[p[:, 2] + U.ARCADE[0], p[:, 1], U.ARCADE[1] - p[:, 0]]; turn = [[0, 0, 1], [0, 1, 0], [-1, 0, 0]]
    for k, n in P.take(Q, x, f, turn, None, "arcade").items():
        if "barrel" in P.tex(n): P.v[n]["color_0"][:, :3] = .3   # the broken barrels have no light map and would shine in the shade of the arcade
    print("  arcade:", len(x), "parts")


def south(P, S, light):
    """S = the untouched piece. The wall with the fog door goes on to the east: the same stretch again (its arch becomes a closed gate), 1.3 m higher, with the battlements on top; piers left and right of the gate."""
    d = U.STRETCH; k7 = S.find((-2.3, 4.05, -.1, 5.1, -.5, .1), keep=lambda k, lo, hi, t: t != "m10_wall_building_09"); top = S.find((-2.3, 4.05, 4.9, 5.5, -.5, .1), keep=lambda k, lo, hi, t: t not in ("m10_wall_building_09", "m10_wall_building_06") or lo[1] < 4.9); k7 = [x for x in k7 if x not in top]; arch = S.find((-1.3, 1.4, -.1, 3.9, -.6, .15), keep=lambda k, lo, hi, t: t != "m10_wall_stone"); up = U.TOP - 4.97
    P.take(S, k7 + arch, lambda p: p + [d, 0, 0], light=light, group="south"); P.take(S, top, lambda p: p + [d, up, 0], light=light, group="south"); print("  south wall:", len(k7), "wall", len(arch), "arch", len(top), "battlement parts")
    k = P.new_mesh(S.f.meshes[mesh_like(S, "m10_wall_building_09")], light); su = .19
    def wall(u0, u1, h0, h1, w, n): P.add(k, [(u0, h0, w), (u1, h0, w), (u1, h1, w), (u0, h1, w)], (0, 0, n), (1, 0, 0), [(u0 * su, -h0 * su), (u1 * su, -h0 * su), (u1 * su, -h1 * su), (u0 * su, -h1 * su)], [(0, 1, 2), (0, 2, 3)])
    e = d + 3.95; [wall(3.95, e, 4.96, U.TOP, w, n) or wall(e, 14.4, -.06, U.TOP, w, n) for w, n in ((.03, 1), (-.45, -1))]; P.add(k, [(e, U.TOP, -.45), (14.4, U.TOP, -.45), (14.4, U.TOP, .03), (e, U.TOP, .03)], (0, 1, 0), (1, 0, 0), [(0, 0), (.9, 0), (.9, .1), (0, .1)], [(0, 1, 2), (0, 2, 3)])
    g = P.new_mesh(S.f.meshes[mesh_like(S, "m10_door_01")], light); G = d + .06
    for w, n in ((-.22, 1), (-.26, -1)):
        for a, b, x, y in ((G - 1.15, G, 0, 1), (G, G + 1.15, 1, 0)): P.add(g, [(a, -.05, w), (b, -.05, w), (b, 3.75, w), (a, 3.75, w)], (0, 0, n), (1, 0, 0), [(x, 1), (y, 1), (y, 0), (x, 0)], [(0, 1, 2), (0, 2, 3)])
    pier = S.find((2.95, 4.7, -.2, 4.05, 7.1, 8.5), keep=lambda k, lo, hi, t: t not in ("m10_wall_building_02", "m10_wall_building_03")); cap = P.new_mesh(S.f.meshes[mesh_like(S, "m10_section_01")], light)
    for u in U.PIERS: P.take(S, pier, moved(S2, (3.22, 0, 7.83), (u, 0, .52)), S2, light, "south"); P.add(cap, [(u - .6, 3.96, -.95), (u + .6, 3.96, -.95), (u + .6, 3.96, .66), (u - .6, 3.96, .66)], (0, 1, 0), (1, 0, 0), [(0, 0), (.5, 0), (.5, .6), (0, .6)], [(0, 1, 2), (0, 2, 3)])
    side = S.find((.5, 3.6, -.1, .6, -.9, .4), keep=lambda k, lo, hi, t: t != "m10_01_side_01"); [P.take(S, side, lambda p, x=x: p + [x, 0, 0], light=light, group="south") for x in (3.3, d + .1, 9.0)]
    ivy = S.find((-3.75, -2.85, .3, 6.2, 5.2, 10.3), keep=lambda k, lo, hi, t: t != "m10_ivy_01"); turn = S2 @ S2 @ S2 @ S2 if False else np.array([[0, 0, -1.], [0, 1, 0], [1, 0, 0]])   # +u -> +w
    n = 0
    for at, lift, flt in U.IVY_S: q = [x for i, x in enumerate(ivy) if i % 2 == flt]; P.take(S, q, lambda p, at=at, lift=lift: np.c_[at - p[:, 2], p[:, 1] + lift, p[:, 0] + 3.27], turn, light, "south"); n += len(q)
    print("  south ivy:", n, "sheets; piers", len(pier))


def torches(P, B):
    """Bracket of the stock torch by the passage (m2350B1); flame and light come with the MSB (buduj.do_msb)."""
    x = B.find((10.1, 10.52, -1.75, -1.1, -2.9, -2.3), keep=lambda k, lo, hi, t: "torch" not in t); assert len(x) >= 5, len(x)
    for u, h, w, d in U.TORCHES: P.take(B, x, moved(U.turned(d), (10.49, -1.62, -2.57), (u, h, w)), U.turned(d), None, "torch")
    print("  torches:", len(U.TORCHES), "of", len(x), "parts")


def rubble(P, Q, light):
    """Loose stones as flat decals along the walls."""
    x = Q.find((-60, 60, -40, 40, -120, 120), keep=lambda k, lo, hi, t: t != "m10_decal_floor_rubble" or hi[1] - lo[1] > .05); assert x, "no rubble in the source piece"
    size = [(k, g, *(lambda q: (q.min(0), q.max(0)))(Q.p[k][Q.t[k][Q.c[k] == g]].reshape(-1, 3))) for k, g in x]; size.sort(key=lambda s: -((s[3] - s[2])[0] * (s[3] - s[2])[2])); n = 0
    for i, (u, w) in enumerate(U.RUBBLE): k, g, lo, hi = size[i % min(len(size), 4)]; c = (lo + hi) / 2; a = i * 1.3; R = np.array([[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]); P.take(Q, [(k, g)], moved(R, c, (u, U.FLOOR + .03 + .002 * i, w)), R, light, "rubble"); n += 1
    print("  rubble decals:", n, "of", len(size), "patterns")
