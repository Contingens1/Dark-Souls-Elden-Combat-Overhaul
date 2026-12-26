"""swiatlo.py - light of the rebuilt courtyard. The stock pieces are lit by a small light map (one texture per piece) times the colour of the vertices; new and moved geometry has no place of its own in that texture. So every
triangle of the courtyard looks up one white texel of the map and carries its light in the vertices: the stock light it had, never darker than the open sky lets it be (rays), plus the warm pool of each torch (with
shadows). Meshes are cut finer first (near the torches finest). Nothing outside the box changes."""
from __future__ import annotations
import os
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scena import CACHE, RA
import uklad as U
WHITE = (16.5 / 256, 37.5 / 256)             # white texel of m10_lit_B1m2330 (9 x 9 texels around it are 255)
BOX = np.array([[-3.75, -.7, -.62], [12.7, 9.0, 21.3]])
# What the game shows on a map piece (measured 2026-12-25 with swiatlo_wzor.py: panels of known cells that face five ways):  colour ** 2.2 * (MOON(direction) + LET(direction) * texel ** 2.2)
# MOON = sky, always there; LET = the light the texel lets through (warm from the south, weak and blue on walls that face north, almost nothing on walls that face east). Unit: a white cell facing south, per channel.
GAMMA = 2.2
MOON = {"S": (.109, .163, .194), "N": (.153, .233, .358), "E": (.141, .215, .314), "W": (.123, .187, .251), "up": (.139, .218, .283)}
LET = {"S": (.891, .837, .806), "N": (.254, .312, .558), "E": (.086, .106, .148), "W": (.225, .233, .193), "up": (.421, .427, .452)}
DIM, OPEN, GLOW = .62, .15, 1.3              # the yard gets 62 % of the sky light so that the torches stand out; new parts get 15 % of LET; what the stock texels let through is kept and raised. By eye from pictures in the game
FIRE = np.array([255, 178, 84]) / 255.0      # glow of a torch in the stock map: 155, 117, 37 in its middle, i.e. this hue
LEAVES = ("ivy", "grass", "reaf", "weed", "flower", "side_0", "rubble", "ground", "tree")
MAPS = {}


def side(n, C):
    """Table C (MOON or LET) for the normals n (arena axes: u east, h up, w north), blended by the squares of their components; surfaces that look down count as east."""
    q = n ** 2 / np.maximum((n ** 2).sum(1, keepdims=True), 1e-9); C = {k: np.array(v) for k, v in C.items()}; pick = lambda c, a, b: np.where(n[:, [c]] > 0, C[a], C[b]); return q[:, [0]] * pick(0, "E", "W") + q[:, [1]] * pick(1, "up", "E") + q[:, [2]] * pick(2, "N", "S")


def ambient(n, texel=0):
    """Light the game puts on normals n through this texel (0 = black, an array = the colours of the texels)."""
    return side(n, MOON) + side(n, LET) * np.asarray(texel) ** GAMMA


def light_map(path):
    from PIL import Image
    from podglad_dane import textures
    n = path.rsplit("\\", 1)[-1].lower()
    if n not in MAPS: n0 = n.split(".")[0]; textures({n0}); MAPS[n] = np.asarray(Image.open(CACHE / "tex" / f"{n0}.dds").convert("RGB")).astype(float) / 255
    return MAPS[n]


def sample(img, uv):
    """Bilinear, as the game reads it."""
    h, w = img.shape[:2]; x = (uv[:, 0] % 1) * w - .5; y = (uv[:, 1] % 1) * h - .5; i, j = np.floor(x).astype(int), np.floor(y).astype(int); a, b = (x - i)[:, None], (y - j)[:, None]; q = lambda c, d: img[d % h, c % w]
    return (q(i, j) * (1 - a) + q(i + 1, j) * a) * (1 - b) + (q(i, j + 1) * (1 - a) + q(i + 1, j + 1) * a) * b


def blocked(a):
    """(triangles, points, directions, lengths) -> True where something stands in the way."""
    T, P, D, L = a; A, e, f = (x.astype("f4") for x in (T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); out = np.zeros(len(P), bool)
    for s in range(0, len(P), 256):
        p, d, l = (x[s:s + 256].astype("f4") for x in (P, D, L)); h = np.cross(d[:, None], f[None]); k = np.einsum("tj,rtj->rt", e, h); ok = np.abs(k) > 1e-7; k = np.where(ok, k, 1); v = p[:, None] - A[None]; x = np.einsum("rtj,rtj->rt", v, h) / k; q = np.cross(v, e[None]); y = np.einsum("rj,rtj->rt", d, q) / k; t = np.einsum("tj,rtj->rt", f, q) / k
        out[s:s + 256] = (ok & (x >= 0) & (y >= 0) & (x + y <= 1) & (t > .01) & (t < l[:, None])).any(1)
    return out


def rays(T, P, D, L, pool):
    n = max(1, len(P) // 4000 + 1); I = np.array_split(np.arange(len(P)), n); return np.concatenate(list(pool.map(blocked, [(T, P[i], D[i], L[i]) for i in I]))) if len(P) else np.zeros(0, bool)


def shine(P, N, T, pool, base):
    """Light of points P with normals N (arena axes); base = the stock light there, 0 for new parts. All as colour ** GAMMA under a white texel."""
    key = np.round(np.c_[P / .12, N / .34]).astype(int); _, one, back = np.unique(key, axis=0, return_index=True, return_inverse=True); p, n = P[one], N[one] / np.maximum(np.linalg.norm(N[one], axis=1, keepdims=True), 1e-6); o = p + n * .06; back = back.reshape(-1)
    k = 20; i = np.arange(k) + .5; r, a = np.sqrt(i / k), i * 2.399963; loc = np.c_[r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / k)]   # cosine-weighted directions (golden angle)
    t = np.where(np.abs(n[:, [0]]) < .8, [[1., 0, 0]], [[0, 0, 1.]]); b = np.cross(n, t); b /= np.linalg.norm(b, axis=1, keepdims=True); t = np.cross(b, n); D = loc[None, :, :1] * t[:, None] + loc[None, :, 1:2] * b[:, None] + loc[None, :, 2:] * n[:, None]; up = D[..., 1] > -.05
    R = np.zeros((len(p), k), bool); m = up; I, J = np.nonzero(m); R[I, J] = ~rays(T, o[I], D[I, J], np.full(len(I), 7.0), pool); w = np.clip(D[..., 1] * .7 + .5, 0, 1); a, b = side(n, MOON)[:, 1], side(n, LET)[:, 1]; sky = np.clip((R * w).sum(1) / np.maximum((up * w).sum(1), 1), 0, 1)[:, None] * (DIM * (a + OPEN * b) / (a + b))[:, None]   # seven metres: the walls of the yard shade their foot, not the middle
    fire = np.zeros((len(p), 3))
    for u, h, w_, d in U.TORCHES:
        f = U.flame((u, h, w_), d); v = f - o; l = np.linalg.norm(v, axis=1); c = np.clip((v * n).sum(1) / np.maximum(l, 1e-6) * .85 + .15, 0, 1); I = np.nonzero((l < U.TORCH_R) & (c > .02))[0]
        if not len(I): continue
        free = ~rays(T, o[I], (v[I] / l[I][:, None]), l[I] - .22, pool); x = l[I] / U.TORCH_R; fire[I] += (U.TORCH_POWER * c[I] * free * (1 - x ** 2) ** 2 / (1 + (l[I] / .9) ** 2))[:, None] * FIRE
    return np.clip(np.maximum(base, sky[back]) + fire[back], 0, 1)


def relight(piece, stock=()):
    """stock = indices of meshes that keep their light outside the box; all others are new parts without a light of their own."""
    P = piece; inside = lambda c: ((c > BOX[0]) & (c < BOX[1])).all(1)
    path = next(x.path for x in P.f.meshes[0].material.textures if "ightmap" in str(x.texture_type)); keeps = set(stock)
    for k in sorted(stock):   # stock meshes on another light map: the parts of the yard move into a mesh of their own
        if any("ightmap" in str(x.texture_type) and x.path not in ("", path) for x in P.f.meshes[k].material.textures): q = P.find([v for ab in zip(BOX[0], BOX[1]) for v in ab], inside=False); q = [x for x in q if x[0] == k]; q and (keeps.update(P.take(P, q, lambda p: p, group="light").values()), P.delete(q)); keeps.discard(k)
    fine = lambda c: np.where(np.min([np.linalg.norm(c - U.flame(x[:3], x[3]), axis=1) for x in U.TORCHES], 0) < 2.6, .38, 1.0) + np.clip(c[:, 1] - 4.5, 0, 4) * .4 + np.where(inside(c), 0, 99)
    leaf = [any(x in P.tex(k) for x in LEAVES) for k in range(len(P.v))]; lit = [k for k in range(len(P.v)) if len(P.t[k]) and "uv_1" in P.v[k].dtype.names and "[L]" in P.f.meshes[k].material.mat_def_path and "M_7Metal" not in P.f.meshes[k].material.mat_def_path]
    T = np.concatenate([P.p[k][P.t[k]] for k in range(len(P.v)) if len(P.t[k]) and not leaf[k]]); A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; T = T[(A > .12) & (T.max(1) > BOX[0] - 5).all(1) & (T.min(1) < BOX[1] + 5).all(1)]; print("  light: shadow triangles", len(T)); jobs = []
    for k in lit:
        if not leaf[k] or P.tex(k).startswith("m10_01_grass_ground"): P.split(k, fine)
        s = inside(P.p[k][P.t[k]].mean(1)) if k in stock else np.ones(len(P.t[k]), bool)
        if k in stock and k not in keeps: continue
        if not s.any(): continue
        used = np.unique(P.t[k][s]); shared = np.intersect1d(used, np.unique(P.t[k][~s])); new = {int(a): len(P.v[k]) + i for i, a in enumerate(shared)}   # triangles outside the box keep their own copy of the border vertices
        if len(shared): P.v[k], P.p[k] = np.concatenate([P.v[k], P.v[k][shared]]), np.concatenate([P.p[k], P.p[k][shared]]); m = np.arange(len(P.v[k])); m[shared] = [new[int(a)] for a in shared]; P.t[k][s] = m[P.t[k][s]]; used = np.unique(P.t[k][s])
        M = P.f.meshes[k]; x = next(x for x in M.material.textures if "ightmap" in str(x.texture_type)); v = P.v[k]; N = P._w(v, M, v["normal"][:, :3], False)[used] @ RA.T; a, b = side(N, MOON), side(N, LET); base = v["color_0"][used, :3] ** GAMMA * (DIM * a + GLOW * b * sample(light_map(x.path), v["uv_1"][used].astype(float)) ** GAMMA) / (a + b) if k in keeps else np.zeros((len(used), 3))
        jobs.append((k, used, P.p[k][used], N, base, leaf[k])); old = x.path; x.path = path
        assert k not in stock or s.all() or old == path, f"mesh {k} hangs over the box and has another light map"
    with ProcessPoolExecutor(min(12, os.cpu_count() or 4)) as pool:
        for k, used, p, n, base, l in jobs:
            if l and "ground" not in P.tex(k): n = np.where(np.abs(n[:, [1]]) > .8, n, n * [1, .3, 1]) + [0, .45, 0]   # leaves are lit from both sides: their normals count half
            c = shine(p, n, T, pool, base); P.v[k]["color_0"][used, :3] = c ** (1 / GAMMA); P.v[k]["uv_1"][used] = WHITE
    print("  light:", sum(len(j[1]) for j in jobs), "vertices in", len(jobs), "meshes")
