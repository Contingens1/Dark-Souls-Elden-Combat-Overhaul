"""plan.py - floor plan of the arena from the collision meshes: where a character can stand, how high, how much of it is connected with a start point.

python tools/arena_capra/plan.py [--base DIR] [--out FILE.png] [--start X,Y,Z] [--box x0,x1,z0,z1] : prints the areas, draws the plan (colour = height, black = wall within 0.4-1.8 m above
the floor, white grid every 5 m, north = +Z up). Numbers come from the high-detail collision (h*), the one characters walk on."""
from __future__ import annotations
import argparse, sys
from collections import deque
import numpy as np
from PIL import Image, ImageDraw
from scena import BOSS, OUT, load, msb
C = 0.1   # cell, metres


def tri_cells(t, x0, z0, nx, nz):
    """Cells whose centre lies in the xz projection of triangle t and the height there."""
    a, b, c = t; lo = np.floor((t[:, [0, 2]].min(0) - [x0, z0]) / C).astype(int).clip(0); hi = np.ceil((t[:, [0, 2]].max(0) - [x0, z0]) / C).astype(int) + 1
    hi = np.minimum(hi, [nx, nz])
    if (hi <= lo).any(): return None
    X, Z = np.meshgrid(x0 + (np.arange(lo[0], hi[0]) + .5) * C, z0 + (np.arange(lo[1], hi[1]) + .5) * C, indexing="ij")
    d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
    if abs(d) < 1e-9: return None
    u = ((b[2] - c[2]) * (X - c[0]) + (c[0] - b[0]) * (Z - c[2])) / d; v = ((c[2] - a[2]) * (X - c[0]) + (a[0] - c[0]) * (Z - c[2])) / d; w = 1 - u - v
    k = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6); i, j = np.nonzero(k)
    return i + lo[0], j + lo[1], (u * a[1] + v * b[1] + w * c[1])[k]


def triangles(S, kind="col", skip=("h7",)):
    for n, L in S[kind].items():
        if n.startswith(skip): continue
        for m in L:
            v, i = (m[1], m[2]) if kind == "col" else (m[2], m[5])
            if len(i): yield n, m[0], v[i]


def grids(S, bx, y0, y1):
    """floors: list of (i, j, y) arrays; walls: the same for steep faces, sampled along the face."""
    x0, x1, z0, z1 = bx; nx, nz = int((x1 - x0) / C), int((z1 - z0) / C); F = [[] for _ in range(nx * nz)]; W = [[] for _ in range(nx * nz)]
    for n, m, T in triangles(S):
        lo, hi = T.min(1), T.max(1); k = (hi[:, 0] > x0) & (lo[:, 0] < x1) & (hi[:, 2] > z0) & (lo[:, 2] < z1) & (hi[:, 1] > y0) & (lo[:, 1] < y1); T = T[k]
        if not len(T): continue
        N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(N, axis=1); ny = np.abs(N[:, 1]) / np.maximum(L, 1e-9)
        for t, q in zip(T, ny):
            if q > .5:
                r = tri_cells(t, x0, z0, nx, nz)
                if r:
                    for i, j, y in zip(*r): F[i * nz + j].append(y)
            else:   # steep: sample the face densely, remember the height span per cell
                e = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])); s = int(min(e / (C * .7), 260)) + 2
                u, v = np.meshgrid(np.linspace(0, 1, s), np.linspace(0, 1, s)); k = u + v <= 1 + 1e-9; p = t[0] + u[k][:, None] * (t[1] - t[0]) + v[k][:, None] * (t[2] - t[0])
                i = ((p[:, 0] - x0) / C).astype(int); j = ((p[:, 2] - z0) / C).astype(int); k = (i >= 0) & (i < nx) & (j >= 0) & (j < nz)
                for g in {}.fromkeys(zip(i[k].tolist(), j[k].tolist(), np.round(p[k][:, 1], 1).tolist())): W[g[0] * nz + g[1]].append(g[2])
    return nx, nz, F, W


def walk(G, start, bx, radius=.35, step=.35, head=1.8):
    """Flood fill of standing places from `start`: every step to a neighbour cell changes the height by at most `step`; cells with a wall 0.4-1.8 m above the floor within `radius` are closed."""
    nx, nz, F, W = G; x0, z0 = bx[0], bx[2]; r = int(radius / C); ring = [(a, b) for a in range(-r, r + 1) for b in range(-r, r + 1) if a * a + b * b <= (radius / C) ** 2]
    def free(i, j, y):
        for a, b in ring:
            p, q = i + a, j + b
            if 0 <= p < nx and 0 <= q < nz and any(y + .45 < h < y + head for h in W[p * nz + q]): return False
        return not any(y + .6 < h < y + head for h in F[i * nz + j])
    i, j = int((start[0] - x0) / C), int((start[2] - z0) / C); y = min(F[i * nz + j], key=lambda h: abs(h - start[1])); seen = {(i, j): y}; Q = deque([(i, j, y)])
    while Q:
        i, j, y = Q.popleft()
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            p, q = i + a, j + b
            if not (0 <= p < nx and 0 <= q < nz) or (p, q) in seen: continue
            h = [h for h in F[p * nz + q] if abs(h - y) <= step]
            if h:
                h = max(h)
                if free(p, q, h): seen[p, q] = h; Q.append((p, q, h))
    return seen


def draw(G, bx, seen, y_ref, out, marks=(), s=1):
    nx, nz, F, W = G; im = np.full((nz, nx, 3), 40, np.uint8)
    for i in range(nx):
        for j in range(nz):
            h = [h for h in F[i * nz + j] if h < y_ref + 8]
            if h: v = int(np.clip(90 + (max(h) - y_ref) * 14, 45, 230)); im[j, i] = (v, v, v)
            if (i, j) in seen: d = float(np.clip((seen[i, j] - y_ref) / 6, -1, 1)); im[j, i] = (int(90 + 140 * max(d, 0)), int(190 - 90 * abs(d)), int(90 + 140 * max(-d, 0)))
            if any(y_ref + .4 < h < y_ref + 1.8 for h in W[i * nz + j]): im[j, i] = (0, 0, 0)
    P = Image.fromarray(im[::-1]).resize((nx * s, nz * s), Image.NEAREST); D = ImageDraw.Draw(P); x0, z0 = bx[0], bx[2]; X = lambda x: (x - x0) / C * s; Z = lambda z: (nz - (z - z0) / C) * s
    for x in range(int(np.ceil(x0 / 5) * 5), int(bx[1]) + 1, 5): D.line([X(x), 0, X(x), nz * s], fill=(255, 255, 255) if x % 10 == 0 else (150, 150, 150)); D.text((X(x) + 2, 1), str(x), fill=(255, 255, 0))
    for z in range(int(np.ceil(z0 / 5) * 5), int(bx[3]) + 1, 5): D.line([0, Z(z), nx * s, Z(z)], fill=(255, 255, 255) if z % 10 == 0 else (150, 150, 150)); D.text((1, Z(z) + 1), str(z), fill=(255, 255, 0))
    for x, z, t in marks: D.ellipse([X(x) - 4, Z(z) - 4, X(x) + 4, Z(z) + 4], fill=(255, 0, 0)); D.text((X(x) + 6, Z(z) - 6), t, fill=(255, 60, 60))
    P.save(out); print("saved", out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base"); ap.add_argument("--name", default="scena"); ap.add_argument("--out", default=str(OUT / "obrazy" / "plan_przed.png")); ap.add_argument("--start", default="-81.4,-43.5,-1.5"); ap.add_argument("--box", default="-112,-40,-48,24"); ap.add_argument("--y", default="-58,-20")
    a = ap.parse_args(); f = lambda s: [float(v) for v in s.split(",")]; S = load(a.base, a.name); bx = f(a.box); y0, y1 = f(a.y); st = f(a.start)
    G = grids(S, bx, y0, y1); seen = walk(G, st, bx); h = np.array(list(seen.values())); A = C * C
    print(f"reachable from the start: {len(seen) * A:.1f} m2;", "by height:", {f"{b:.0f}..{b + 1:.0f}": round(float(((h >= b) & (h < b + 1)).sum() * A), 1) for b in np.arange(np.floor(h.min()), h.max() + 1)})
    lvl = {k for k, y in seen.items() if abs(y - st[1]) < .6}; Ps = np.array(sorted(lvl)) * C + [bx[0], bx[2]]; print(f"on the level of the start (+-0.6 m): {len(lvl) * A:.1f} m2, x {Ps[:, 0].min():.1f}..{Ps[:, 0].max():.1f}, z {Ps[:, 1].min():.1f}..{Ps[:, 1].max():.1f}")
    M = msb(a.base); marks = [(p.Position.X, p.Position.Z, str(p.Name)) for p in list(M.Parts.Enemies) + list(M.Parts.Objects) if bx[0] < p.Position.X < bx[1] and bx[2] < p.Position.Z < bx[3] and y0 < p.Position.Y < y1]
    draw(G, bx, seen, st[1], a.out, marks, 2)
    return 0


if __name__ == "__main__": sys.exit(main())
