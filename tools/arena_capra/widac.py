"""widac.py NAME [--base DIR] - from which floors around the arena can the changed houses be seen? One standing point per m2 of collision floor within 45 m (reachable or not: roofs count too), eye 1.6 m, rays to points on
the changed walls and roofs, blocked by the collision only (it is lower than the visible walls, so this list is rather too long than too short). Prints clusters of 4 m."""
import argparse, sys
import numpy as np
import plan
from scena import load, to_local
from swoboda import ray
AIM = [(u, h, w) for u in (6.5, 11.0, 14.0) for w in (3, 10, 17) for h in (6, 11)] + [(7, 5.3, -.3)]


def main():
    a = argparse.ArgumentParser(); a.add_argument("name"); a.add_argument("--base"); a = a.parse_args(); T = np.concatenate([t for _, _, t in plan.triangles(load(a.base, a.name))]); T = to_local(T.reshape(-1, 3)).reshape(-1, 3, 3)
    lo, hi = T.min(1), T.max(1); T = T[(hi[:, 0] > -45) & (lo[:, 0] < 55) & (hi[:, 2] > -45) & (lo[:, 2] < 60) & (lo[:, 1] < 45) & (hi[:, 1] > -3)]; N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(N, axis=1) / 2; F = T[(np.abs(N[:, 1]) / np.maximum(2 * A, 1e-9) > .75)]; A = np.linalg.norm(np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]), axis=1) / 2
    rng = np.random.default_rng(1); P = []
    for t, s in zip(F, A): n = int(s) + (rng.random() < s % 1); r = np.sort(rng.random((n, 2)), axis=1); P.append(r[:, :1] * t[0] + (r[:, 1:] - r[:, :1]) * t[1] + (1 - r[:, 1:]) * t[2])
    P = np.concatenate(P); P = P[(np.abs(P[:, 0] - 5) < 45) & (np.abs(P[:, 2] - 8) < 45) & ~((P[:, 0] > -3.3) & (P[:, 0] < 15) & (P[:, 2] > 0) & (P[:, 2] < 21))]; _, k = np.unique(np.round(P / [2, 2, 2]), axis=0, return_index=True); P = P[k]; seen = {}
    for q in AIM:
        d = np.array(q) - (P + [0, 1.6, 0]); L = np.linalg.norm(d, axis=1); r = ray(T, P + [0, 1.6, 0], d / L[:, None], 100.0)
        for i in np.nonzero(r > L - 1.2)[0]: seen.setdefault(i, []).append(q)
    print(len(P), "standing points,", len(seen), "with a view"); C = {}
    for i, q in seen.items(): C.setdefault(tuple(np.round(P[i] / 5) * 5), []).append((i, q))
    for c, l in sorted(C.items(), key=lambda x: -len(x[1]))[:25]: p = P[l[0][0]].round(1); print("  about", p, "points", len(l), "sees", max((q for _, q in l), key=len)[:4])


if __name__ == "__main__": main()
