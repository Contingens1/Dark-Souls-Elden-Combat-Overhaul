"""czesci.py PIECE [--box u0,u1,w0,w1] [--min AREA] : connected parts (vertices welded at 1 cm, per mesh) of a map piece near the arena, in arena axes; for deciding what can be moved as a whole."""
import argparse
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scena import load, to_local


def parts(v, idx, tol=.01):
    """Component number of every triangle."""
    _, k = np.unique(np.round(v / tol).astype(np.int64), axis=0, return_inverse=True); k = k.reshape(-1); t = k[idx]; n = k.max() + 1
    g = coo_matrix((np.ones(len(t) * 2), (np.r_[t[:, 0], t[:, 1]], np.r_[t[:, 1], t[:, 2]])), shape=(n, n)); _, c = connected_components(g, directed=False); return c[t[:, 0]]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("piece"); ap.add_argument("--box", default="-12,24,-3,36"); ap.add_argument("--min", type=float, default=1.0); ap.add_argument("--mesh", type=int, default=-1); a = ap.parse_args()
    u0, u1, w0, w1 = (float(x) for x in a.box.split(","))
    for k, (n, mtd, v, nn, tex, i) in enumerate(load(kinds=("piece",))["piece"][a.piece]):
        if not len(i) or a.mesh >= 0 and k != a.mesh: continue
        q = to_local(v); c = parts(q, i); print(f"## {k} {n[:20]} {tex.get('g_Diffuse')} {mtd}")
        rows = []
        for g in np.unique(c):
            t = q[i[c == g]]; lo, hi = t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0); ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1).sum() / 2
            if hi[0] > u0 and lo[0] < u1 and hi[2] > w0 and lo[2] < w1 and ar >= a.min: rows.append((ar, len(t), lo, hi))
        for ar, m, lo, hi in sorted(rows, key=lambda r: -r[0])[:30]: print(f"   area {ar:6.1f} tris {m:5d}  u {lo[0]:6.1f}..{hi[0]:<6.1f} h {lo[1]:6.1f}..{hi[1]:<6.1f} w {lo[2]:6.1f}..{hi[2]:<6.1f}")
