"""przekroj.py - horizontal cuts through the visible map pieces and the collision: which walls stand where, and what lies behind them.
python tools/arena_capra/przekroj.py Y[,Y...] [--box x0,x1,z0,z1] [--name scena] [--out PREFIX] [--scale px/m] : one picture per height (pieces in colour, collision dotted white)."""
import argparse
import numpy as np
from PIL import Image, ImageDraw
from scena import OUT, load, to_local
COL = {"m2320B1": (255, 120, 60), "m2340B1": (90, 200, 90), "m2341B1": (60, 160, 160), "m2345B1": (255, 220, 60), "m2344B1": (200, 170, 40), "m2348B1": (255, 0, 255), "m2350B1": (120, 160, 255), "m2280B1": (170, 100, 60), "m2270B1": (150, 60, 60),
       "m2310B1": (200, 100, 200), "m2420B1": (120, 120, 120), "m2321B1": (100, 220, 220), "m2322B1": (60, 120, 160), "m2040B1": (160, 160, 90), "m2070B1": (110, 80, 140), "m2430B1": (90, 90, 130)}


def cut(T, y):
    """Segments (k x 2 x 2, xz) where the triangles T (n x 3 x 3) cross the plane at height y."""
    d = T[:, :, 1] - y; k = (d.min(1) < 0) & (d.max(1) >= 0); T, d = T[k], d[k]; out = []
    for t, q in zip(T, d):
        p = [t[a] + (t[b] - t[a]) * q[a] / (q[a] - q[b]) for a, b in ((0, 1), (1, 2), (2, 0)) if (q[a] < 0) != (q[b] < 0)]
        if len(p) == 2: out.append((p[0][[0, 2]], p[1][[0, 2]]))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("y"); ap.add_argument("--box", default="-105,-50,-35,25"); ap.add_argument("--name", default="scena"); ap.add_argument("--base"); ap.add_argument("--out", default=str(OUT / "obrazy" / "przekroj")); ap.add_argument("--local", action="store_true", help="arena axes (scena.to_local)"); ap.add_argument("--grid", type=int, default=5); ap.add_argument("--only", default=""); ap.add_argument("--scale", type=float, default=18)
    a = ap.parse_args(); S = load(a.base, a.name); x0, x1, z0, z1 = (float(v) for v in a.box.split(",")); s = a.scale; P = lambda p: ((p[0] - x0) * s, (z1 - p[1]) * s)
    for y in (float(v) for v in a.y.split(",")):
        im = Image.new("RGB", (int((x1 - x0) * s), int((z1 - z0) * s)), (20, 20, 20)); D = ImageDraw.Draw(im); used = {}
        for v in range(int(np.ceil(x0 / a.grid) * a.grid), int(x1) + 1, a.grid): D.line([P((v, z0)), P((v, z1))], fill=(60, 60, 60)); D.text(P((v, z1)), str(v), fill=(180, 180, 180))
        for v in range(int(np.ceil(z0 / a.grid) * a.grid), int(z1) + 1, a.grid): D.line([P((x0, v)), P((x1, v))], fill=(60, 60, 60)); D.text(P((x0, v)), str(v), fill=(180, 180, 180))
        for kind in ("piece", "col"):
            for n, L in S[kind].items():
                if n.startswith("h7") or not L or a.only and not any(n.startswith(o) for o in a.only.split(",")): continue
                for m in L:
                    vs, i = (m[2], m[5]) if kind == "piece" else (m[1], m[2])
                    if not len(i): continue
                    if a.local: vs = to_local(vs)
                    T = vs[i]; k = (T[:, :, 0].max(1) > x0) & (T[:, :, 0].min(1) < x1) & (T[:, :, 2].max(1) > z0) & (T[:, :, 2].min(1) < z1); g = cut(T[k], y)
                    if not g: continue
                    c = COL.get(n, (255, 80, 80) if n == "m2330B1" else (0, 220, 120)) if kind == "piece" else (255, 255, 255); used[n] = used.get(n, 0) + len(g)
                    for p, q in g:
                        if kind == "piece": D.line([P(p), P(q)], fill=c, width=3)
                        else: D.line([P(p), P(q)], fill=c, width=1)
        for k, n in enumerate(sorted(used)): D.text((6, 20 + 12 * k), f"{n} {used[n]}", fill=COL.get(n, (255, 255, 255)))
        im.save(f"{a.out}_{abs(y):.0f}.png"); print(y, used)
