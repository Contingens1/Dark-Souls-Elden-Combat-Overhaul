"""Read-only: geometry around the player's markers in Sen's Fortress (m15_00) — bonfire, floors, walls.

Answers, for the "walk past Devonia to the bonfire" problem:
  - where the map's bonfires are (object o0200) and how far from the boss / the markers,
  - which collision model is under each marker (vertical ray, soulstruct-havok),
  - what a straight horizontal segment between two markers hits (Moller-Trumbore over every collision mesh),
  - what is above a point (vertical ray, all heights).

  python -B tools\\porty\\probe_obejscie.py [--map m15_00_00_00] [--segment X Y Z X Y Z]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import SOULSTRUCT_SRC, WS, load_soulsformats, read_file  # noqa: E402
from probe_kolizja_pod import GAME, ray_hits  # noqa: E402

for p in (SOULSTRUCT_SRC, WS / "toolsy" / "soulstruct-havok" / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

MARKERS = [(79.25, 60.00, 292.33), (91.51, 60.71, 292.22), (77.96, 56.66, 290.05)]
BOSS = (71.26, 67.00, 294.10)


def load_meshes(map_id: str):
    from soulstruct.containers import Binder  # type: ignore
    from soulstruct.dcx import decompress  # type: ignore
    from soulstruct.havok.fromsoft.shared.map_collision import MapCollisionModel  # type: ignore

    hid = "h" + map_id[1:]
    binder = Binder.from_path(GAME / "map" / map_id / f"{hid}.hkxbhd")
    meshes = {}
    for entry in binder.entries:
        name = str(entry.name).replace("\\", "/").split("/")[-1]
        m = re.match(r"(h\d{4}B\d)", name)
        if not m:
            continue
        try:
            data = entry.get_uncompressed_data() if hasattr(entry, "get_uncompressed_data") else entry.data
            if data[:3] == b"DCX":
                data = decompress(data)[0]
            model = MapCollisionModel.from_bytes(data)
            meshes[m.group(1)] = model.meshes
        except Exception:  # noqa: BLE001
            continue
    return meshes


def segment_hits(mesh, a, b):
    """Moller-Trumbore: t in [0,1] along a->b for every triangle the segment crosses."""
    v = mesh.vertices3D.astype(np.float64)
    f = mesh.face_vertex_indices.astype(np.int64)
    p0, p1, p2 = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    d = np.asarray(b, dtype=np.float64) - np.asarray(a, dtype=np.float64)
    e1, e2 = p1 - p0, p2 - p0
    h = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(det) > 1e-9
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = np.asarray(a, dtype=np.float64) - p0
    u = inv * np.einsum("ij,ij->i", s, h)
    q = np.cross(s, e1)
    w = inv * np.einsum("j,ij->i", d, q)
    t = inv * np.einsum("ij,ij->i", e2, q)
    hit = ok & (u >= -1e-6) & (u <= 1 + 1e-6) & (w >= -1e-6) & (u + w <= 1 + 1e-6) & (t >= 1e-4) & (t <= 1 - 1e-4)
    return t[hit]


def dist(a, b):
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", default="m15_00_00_00")
    ap.add_argument("--points", type=float, nargs="*", default=None, help="flat x y z ... (default: the three markers)")
    ap.add_argument("--segment", type=float, nargs=6, default=None)
    ap.add_argument("--segments", type=float, nargs="*", default=None, help="flat x y z x y z per segment")
    ap.add_argument("--fan", type=float, nargs=5, default=None, metavar=("X", "Y", "Z", "LEN", "N"),
                    help="N horizontal rays from the point, first wall hit per direction")
    ap.add_argument("--fan-h", type=float, default=1.0, help="height above the fan point")
    ap.add_argument("--grid", type=float, nargs=6, default=None, metavar=("X0", "X1", "Z0", "Z1", "STEP", "Y"),
                    help="ASCII map: is there a floor within 1.5 m of Y at each grid point")
    ap.add_argument("--profile", type=float, nargs=7, default=None, metavar=("X", "Y", "Z", "X", "Y", "Z", "N"),
                    help="vertical floor/ceiling probe at N points along the line")
    ap.add_argument("--sf-dir", default=r"G:\Projekty\workspace\ds1-elden-port\work\scratch\sf\pub")
    a = ap.parse_args()
    pts = [tuple(a.points[i:i + 3]) for i in range(0, len(a.points), 3)] if a.points else MARKERS

    sf = load_soulsformats(a.sf_dir)
    msb = read_file(sf.MSB1, str(GAME / "map" / "MapStudio" / f"{a.map}.msb"))
    print(f"== {a.map}: bonfires and objects near the markers")
    for o in msb.Parts.Objects:
        mn = str(getattr(o, "ModelName", ""))
        pos = (float(o.Position.X), float(o.Position.Y), float(o.Position.Z))
        near = min(dist(pos, p) for p in pts + [BOSS])
        if "o0200" in mn or near < 12.0:
            print(f"   obj {str(o.Name):22} model {mn:12} entity {int(o.EntityID):8} at "
                  f"{pos[0]:.2f} {pos[1]:.2f} {pos[2]:.2f}  (nearest marker/boss {near:.1f} m)")
    for e in msb.Parts.Enemies:
        pos = (float(e.Position.X), float(e.Position.Y), float(e.Position.Z))
        if min(dist(pos, p) for p in pts + [BOSS]) < 14.0:
            print(f"   enemy {str(e.Name):20} model {str(e.ModelName):12} entity {int(e.EntityID):8} at "
                  f"{pos[0]:.2f} {pos[1]:.2f} {pos[2]:.2f} collision {str(getattr(e, 'CollisionName', ''))}")

    meshes = load_meshes(a.map)
    em = read_file(sf.EMEVD, str(GAME / "event" / f"{a.map}.emevd.dcx"))
    import struct
    print("\n== RegisterBonfire (2009[3]) in the map script")
    for e in em.Events:
        for x in e.Instructions:
            if int(x.Bank) == 2009 and int(x.ID) == 3:
                d = bytes(x.ArgData)
                print(f"   event {int(e.ID)}: args {struct.unpack(f'<{len(d) // 4}i', d[:len(d) // 4 * 4])} raw={d.hex()}")
    print(f"\n== collision meshes: {len(meshes)}")
    for p in pts + [BOSS]:
        hits = []
        for name, subs in meshes.items():
            for mesh in subs:
                for y in ray_hits(mesh, p[0], p[2]):
                    hits.append((float(y), name))
        hits.sort()
        near = [f"{n}@{y:.2f}" for y, n in hits if abs(y - p[1]) < 8.0]
        print(f"   under/over ({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f}): {' '.join(near) if near else 'NONE within 8 m'}")

    segs = []
    if a.segment:
        segs.append((a.segment[:3], a.segment[3:]))
    if a.segments:
        segs += [(a.segments[i:i + 3], a.segments[i + 3:i + 6]) for i in range(0, len(a.segments), 6)]
    if not segs:
        segs.append((MARKERS[0], MARKERS[1]))          # the "corridor through the wall" idea
        segs.append((MARKERS[2], MARKERS[0]))          # stairs -> the first marker
    for s0, s1 in segs:
        length = dist(s0, s1)
        print(f"\n== segment {tuple(round(v, 2) for v in s0)} -> {tuple(round(v, 2) for v in s1)} ({length:.2f} m)")
        for lift in (0.0, 1.0, 1.7):
            A = (s0[0], s0[1] + lift, s0[2])
            B = (s1[0], s1[1] + lift, s1[2])
            found = []
            for name, subs in meshes.items():
                for mesh in subs:
                    for t in segment_hits(mesh, A, B):
                        found.append((float(t) * length, name))
            found.sort()
            txt = " ".join(f"{n}@{d:.2f}m" for d, n in found[:8])
            print(f"   at +{lift:.1f} m: {txt if txt else 'CLEAR (no collision face crossed)'}")

    if a.fan:
        import math
        cx, cy, cz, ln, n = a.fan
        print(f"\n== fan from ({cx:.2f}, {cy:.2f}, {cz:.2f}), {ln:.1f} m, {int(n)} directions, at +1.0 m")
        for i in range(int(n)):
            ang = 2 * math.pi * i / int(n)
            A = (cx, cy + a.fan_h, cz)
            B = (cx + ln * math.cos(ang), cy + a.fan_h, cz + ln * math.sin(ang))
            found = sorted((float(t) * ln, nm) for nm, subs in meshes.items() for mesh in subs
                           for t in segment_hits(mesh, A, B))
            deg = math.degrees(ang)
            txt = " ".join(f"{nm}@{d:.1f}" for d, nm in found[:3])
            print(f"   {deg:5.0f} deg (dx {math.cos(ang):+.2f}, dz {math.sin(ang):+.2f}): {txt if txt else 'OPEN'}")

    if a.grid:
        x0, x1, z0, z1, step, yref = a.grid
        print(f"\n== floor map at y={yref:.2f} (+/-1.5 m); '#' = floor, '.' = none; x {x0}..{x1}, z {z0}..{z1}, step {step}")
        xs = [x0 + i * step for i in range(int((x1 - x0) / step) + 1)]
        zs = [z0 + i * step for i in range(int((z1 - z0) / step) + 1)]
        print("      " + "".join(f"{int(x) % 100:3d}" for x in xs))
        for z in zs:
            row = ""
            for x in xs:
                hit = any(abs(float(h) - yref) <= 1.5 for subs in meshes.values() for mesh in subs
                          for h in ray_hits(mesh, x, z))
                row += "  #" if hit else "  ."
            print(f"z{z:6.1f}{row}")

    if a.profile:
        s0, s1, n = a.profile[:3], a.profile[3:6], int(a.profile[6])
        print(f"\n== floor/ceiling profile {tuple(round(v, 2) for v in s0)} -> {tuple(round(v, 2) for v in s1)}, {n} samples")
        for i in range(n + 1):
            t = i / n
            x = s0[0] + (s1[0] - s0[0]) * t
            y = s0[1] + (s1[1] - s0[1]) * t
            z = s0[2] + (s1[2] - s0[2]) * t
            hits = sorted({(round(float(h), 2), nm) for nm, subs in meshes.items() for mesh in subs
                           for h in ray_hits(mesh, x, z)})
            near = [f"{nm}@{h:.2f}" for h, nm in hits if abs(h - y) < 9.0]
            print(f"   t={t:.2f} ({x:.2f}, {y:.2f}, {z:.2f}): {' '.join(near) if near else 'NONE within 9 m'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())