"""swoboda.py - how much room the arena gives, from the collision alone: floor one can reach without leaving through the fog, and the room behind the player for the lock-on camera.

python tools/arena_capra/swoboda.py NAME [--base DIR] : prints area, widths and the camera numbers, writes work/analizy/arena_capra/cache/wolne_NAME.npz (free cells in arena axes, clearance to the nearest wall) for gra_test.py
--walka CSV [CSV ...]  only: room behind the boss (away from the player) in recorded fights of gra_test.py: his back step is 3.6 m, he needs 4 m for it; and his attacks by number of starts
Camera: 4000 pairs player - boss on the floor, 2-9 m apart; ray from the head of the player away from the boss, rising 15 degrees (measured in the game: 13-20), 3.8 m long (the stock camera in the open)."""
import argparse, sys
import numpy as np
import plan
from scena import OUT, load, to_local
C = plan.C; BX = (-6.0, 14.0, -1.0, 26.0)


def tris(S):
    T = np.concatenate([t for _, _, t in plan.triangles(S)]); T = to_local(T.reshape(-1, 3)).reshape(-1, 3, 3); lo, hi = T.min(1), T.max(1)
    return T[(hi[:, 0] > BX[0] - 5) & (lo[:, 0] < BX[1] + 5) & (hi[:, 2] > BX[2] - 5) & (lo[:, 2] < BX[3] + 5) & (hi[:, 1] > -2) & (lo[:, 1] < 9)]


def ray(T, P, D, far):
    """Distance along unit rays P + t D to the nearest triangle, at most far."""
    a, e, f = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; out = np.full(len(P), far)
    for i, (p, d) in enumerate(zip(P, D)):
        h = np.cross(d, f); k = (e * h).sum(1); ok = np.abs(k) > 1e-9; k = np.where(ok, k, 1); s = p - a; u = (s * h).sum(1) / k; q = np.cross(s, e); v = (q @ d) / k; t = (f * q).sum(1) / k
        z = t[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > .02)]
        if len(z): out[i] = min(far, z.min())
    return out


def behind_boss(T, path):
    import csv
    from collections import Counter
    r = list(csv.reader(open(path)))[1:]; p, b = (np.array([[float(x[i]), float(x[i + 2])] for x in r]) for i in (1, 10)); an = [x[14] for x in r]; d = b - p; L = np.linalg.norm(d, axis=1); k = np.nonzero(L > .3)[0][::10]; d = d[k] / L[k][:, None]
    q = ray(T, np.c_[b[k][:, 0], np.full(len(k), 1.0), b[k][:, 1]], np.c_[d[:, 0], np.zeros(len(k)), d[:, 1]], 12.0); st = Counter(y for x, y in zip([None] + an, an) if y != x and y != "-1"); near = L[k] < 4
    print(f"{path}: behind the boss median {np.median(q):.1f} m, 4 m or more {100 * (q >= 4).mean():.0f} % of the time (player within 4 m: {100 * (q[near] >= 4).mean():.0f} %); attacks {dict(st.most_common())}")


def main():
    a = argparse.ArgumentParser(); a.add_argument("name"); a.add_argument("--base"); a.add_argument("--walka", nargs="+"); a = a.parse_args(); S = load(a.base, a.name); T = tris(S); np.random.seed(1)
    if a.walka: [behind_boss(T, f) for f in a.walka]; return
    plan.triangles = lambda *_, **__: [("all", 0, T)]   # the same grid code, fed with arena axes instead of world axes
    G = plan.grids(S, BX, -1.5, 9); nx, nz = G[0], G[1]
    j0 = int((.3 - BX[2]) / C); [G[3][i * nz + j0].append(1.0) for i in range(int((-1.6 - BX[0]) / C), int((1.6 - BX[0]) / C))]   # the fog wall, closed during the fight
    r = plan.walk(G, (.1, 0, 1.5), BX); seen = r if isinstance(r, dict) else r[0]; F = np.zeros((nx, nz), bool); H = np.zeros((nx, nz))
    for (i, j), y in seen.items(): F[i, j] = True; H[i, j] = y
    A = F & (np.abs(H) < .6); print(f"{a.name}: reachable inside the fog {F.sum() * C * C:.0f} m2, of it on the floor of the arena {A.sum() * C * C:.0f} m2")
    w = [(round(BX[2] + (j + .5) * C, 1), round(float(max((len(s) for s in "".join("x" if q else " " for q in A[:, j]).split()), default=0) * C), 1)) for j in range(int((2 - BX[2]) / C), nz, 30) if A[:, j].any()]; print("  widest free run across, by depth:", w)
    n = np.argwhere(A); c = np.zeros((nx, nz)); from scipy.ndimage import distance_transform_edt; c = distance_transform_edt(A) * C
    print(f"  farthest from any obstacle {c.max():.1f} m; floor with 2 m clear all around {(c >= 2).sum() * C * C:.0f} m2"); np.savez_compressed(OUT / "cache" / f"wolne_{a.name}.npz", free=A, clear=c, box=BX, cell=C)
    xy = lambda k: np.c_[BX[0] + (k[:, 0] + .5) * C, BX[2] + (k[:, 1] + .5) * C]; p, b = (xy(n[np.random.randint(len(n), size=30000)]) for _ in "ab"); d = p - b; L = np.linalg.norm(d, axis=1); k = np.nonzero((L > 2) & (L < 9))[0][:4000]; d = d[k] / L[k][:, None]; t = np.radians(15)
    q = ray(T, np.c_[p[k][:, 0], np.full(len(k), 1.5), p[k][:, 1]], np.c_[d[:, 0] * np.cos(t), np.full(len(k), np.sin(t)), d[:, 1] * np.cos(t)], 3.8)
    print(f"  camera room behind the player ({len(k)} pairs): median {np.median(q):.2f} m, under 1.5 m {100 * (q < 1.5).mean():.0f} %, under 2.5 m {100 * (q < 2.5).mean():.0f} %, full 3.8 m {100 * (q > 3.79).mean():.0f} %")


if __name__ == "__main__": main()
