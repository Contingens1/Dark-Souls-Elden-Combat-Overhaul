"""kto.py u0,u1,h0,h1,w0,w1 [MIN_AREA] : which map pieces / meshes have triangles whose centre lies in this box (arena axes): area, main facing, box; for finding what builds a wall."""
import sys
import numpy as np
from scena import load, to_local
b = [float(x) for x in sys.argv[1].split(",")]; mn = float(sys.argv[2]) if len(sys.argv) > 2 else .3; S = load(sys.argv[3] if len(sys.argv) > 3 else None, sys.argv[4] if len(sys.argv) > 4 else "scena", kinds=("piece", "col"))
for kind in S:
    for n, L in S[kind].items():
        if n.startswith("h7"): continue
        for k, m in enumerate(L):
            v, i, t = (m[2], m[5], m[4].get("g_Diffuse", "")) if kind == "piece" else (m[1], m[2], f"mat {m[0]}")
            if not len(i): continue
            q = to_local(v)[i]; c = q.mean(1); s = (c[:, 0] > b[0]) & (c[:, 0] < b[1]) & (c[:, 1] > b[2]) & (c[:, 1] < b[3]) & (c[:, 2] > b[4]) & (c[:, 2] < b[5])
            if not s.any(): continue
            q = q[s]; N = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); a = np.linalg.norm(N, axis=1) / 2
            if a.sum() < mn: continue
            D = {}
            for f, x in zip(N, a): j = int(np.argmax(abs(f))); key = ("+" if f[j] > 0 else "-") + "uhw"[j]; D[key] = D.get(key, 0) + x
            lo, hi = q.reshape(-1, 3).min(0), q.reshape(-1, 3).max(0); print(f"{n:9s} {k:2d} {t[:28]:28s} tris {len(q):4d} area {a.sum():6.1f} {({k: round(float(x), 1) for k, x in sorted(D.items(), key=lambda z: -z[1])})}  u {lo[0]:.1f}..{hi[0]:.1f} h {lo[1]:.1f}..{hi[1]:.1f} w {lo[2]:.1f}..{hi[2]:.1f}")
