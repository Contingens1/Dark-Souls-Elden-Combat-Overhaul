"""Read-only: the walkable collision of a map as numbers and pictures (for placing bonfires, walls, enemies).

  python tools/porty/probe_teren.py heights m14_01_00_00 X0 X1 Z0 Z1 STEP YMIN YMAX      floor height per cell (highest face within YMIN..YMAX)
  python tools/porty/probe_teren.py picture m15_00_00_00 X0 X1 Z0 Z1 YMIN YMAX OUT.png    top view: floor coloured by height, walls (steep faces) black
Triangles are cached in work/scratch/teren_<map>.npz. Collision model of a point: probe_kolizja_pod.py."""
import re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, load_soulsformats  # noqa: E402
from probe_kolizja_pod import GAME  # noqa: E402


def triangles(m: str):
    c = REPO / f"work/scratch/teren_{m}.npz"
    if not c.exists():
        load_soulsformats()
        from soulstruct.havok.fromsoft.shared.map_collision import MapCollisionModel  # type: ignore
        from soulstruct.containers import Binder  # type: ignore
        from soulstruct.dcx import decompress  # type: ignore
        T, N = [], []
        for e in Binder.from_path(GAME / "map" / m / f"h{m[1:]}.hkxbhd").entries:
            n = re.match(r"(h\d{4}B\d)", str(e.name).replace("\\", "/").split("/")[-1])
            if not n:
                continue
            try:
                d = e.get_uncompressed_data() if hasattr(e, "get_uncompressed_data") else e.data
                d = decompress(d)[0] if d[:3] == b"DCX" else d
                for g in MapCollisionModel.from_bytes(d).meshes:
                    t = g.vertices3D.astype(np.float32)[g.face_vertex_indices.astype(np.int64)[:, :3]]
                    T.append(t); N += [n[1]] * len(t)
            except Exception as x:  # noqa: BLE001
                print("read failed:", e.name, type(x).__name__)
        np.savez_compressed(c, t=np.concatenate(T), n=np.array(N))
    q = np.load(c)
    return q["t"], q["n"]


def heights(T, x, z, lo, hi):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]
    d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2]); ok = np.abs(d) > 1e-6; d = np.where(ok, d, 1)
    l1 = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d; l2 = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d
    k = ok & (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1); y = (l1 * a[:, 1] + l2 * b[:, 1] + (1 - l1 - l2) * c[:, 1])[k]
    return y[(y >= lo) & (y <= hi)]


if __name__ == "__main__":
    kind, m = sys.argv[1:3]; T, N = triangles(m)
    x0, x1, z0, z1 = map(float, sys.argv[3:7]); w = (T[:, :, 0].max(1) > x0) & (T[:, :, 0].min(1) < x1) & (T[:, :, 2].max(1) > z0) & (T[:, :, 2].min(1) < z1); T, N = T[w].astype(np.float64), N[w]
    if kind == "heights":
        s, lo, hi = map(float, sys.argv[7:10]); X = np.arange(x0, x1 + s / 2, s); print("z\\x   " + " ".join(f"{x:7.1f}" for x in X))
        for z in np.arange(z1, z0 - s / 2, -s):
            print(f"{z:6.1f}" + " ".join(f"{h.max():7.2f}" if len(h) else "      ." for h in (heights(T, x, z, lo, hi) for x in X)))
    else:
        import colorsys; from PIL import Image, ImageDraw, ImageFont
        lo, hi = map(float, sys.argv[7:9]); S = 1200 / (x1 - x0); H = int((z1 - z0) * S); im = Image.new("RGB", (1200, H), "white"); d = ImageDraw.Draw(im); P = lambda v: ((v[0] - x0) * S, H - (v[2] - z0) * S)
        n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); up = np.abs(n[:, 1]) / np.maximum(np.linalg.norm(n, axis=1), 1e-9); y = T[:, :, 1].mean(1); F = (up > .5) & (y > lo) & (y < hi)
        for i in np.argsort(y):
            if F[i]: d.polygon([P(v) for v in T[i]], fill=tuple(int(255 * v) for v in colorsys.hsv_to_rgb(.7 * (1 - (y[i] - lo) / (hi - lo)), .5, .95)))
        for i in np.where((up <= .5) & (T[:, :, 1].max(1) > lo + .6) & (T[:, :, 1].min(1) < hi))[0]: d.line([P(T[i][0]), P(T[i][1]), P(T[i][2]), P(T[i][0])], fill=(0, 0, 0) if T[i][:, 1].max() > (lo + hi) / 2 else (150, 60, 60), width=2)
        f = ImageFont.truetype("arial.ttf", 13)
        for g in range(int(np.ceil(x0)), int(x1) + 1, 5): d.line([P((g, 0, z0)), P((g, 0, z1))], fill=(200, 200, 200)); d.text((P((g, 0, z0))[0], H - 15), str(g), fill="black", font=f)
        for g in range(int(np.ceil(z0)), int(z1) + 1, 5): d.line([P((x0, 0, g)), P((x1, 0, g))], fill=(200, 200, 200)); d.text((2, P((x0, 0, g))[1] - 14), str(g), fill="black", font=f)
        im.save(REPO / sys.argv[9])
