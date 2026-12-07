"""Read-only: which map collision lies under a point (vertical ray against the game's collision meshes).

Uses the game's h<map>.hkxbhd/.hkxbdt (SoulsFormats BXF3) and soulstruct-havok MapCollisionModel (a library, no own HKX parser).
Prints, per point: collision models that have a face under (x, z) within --window metres of y, sorted by height difference.
The MSB collision part name is <model>_0000 for the usual case (e.g. h0003B1 -> h0003B1_0000, check against the MSB).

  python -B tools\\porty\\probe_kolizja_pod.py --map m15_01_00_00 --pos 215.60 179.00 255.16
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import SOULSTRUCT_SRC, WS, load_soulsformats  # noqa: E402

for p in (SOULSTRUCT_SRC, WS / "toolsy" / "soulstruct-havok" / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")


def ray_hits(mesh, x: float, z: float):
    """Heights (y) at which a vertical line through (x, z) crosses faces of the mesh (XZ plane projection)."""
    v = mesh.vertices3D.astype(np.float64)
    f = mesh.face_vertex_indices.astype(np.int64)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    # barycentric in XZ
    d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2])
    ok = np.abs(d) > 1e-9
    d = np.where(ok, d, 1.0)
    l1 = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d
    l2 = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d
    l3 = 1.0 - l1 - l2
    inside = ok & (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6)
    return (l1 * a[:, 1] + l2 * b[:, 1] + l3 * c[:, 1])[inside]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--map", required=True)
    ap.add_argument("--pos", type=float, nargs=3, required=True, metavar=("X", "Y", "Z"))
    ap.add_argument("--window", type=float, default=6.0)
    a = ap.parse_args()

    sf = load_soulsformats()
    from soulstruct.havok.fromsoft.shared.map_collision import MapCollisionModel  # type: ignore
    import SoulsFormats  # type: ignore

    num = a.map[1:6]  # m15_01 -> 15_01
    hid = "h" + a.map[1:]
    bhd, bdt = GAME / "map" / a.map / f"{hid}.hkxbhd", GAME / "map" / a.map / f"{hid}.hkxbdt"
    from soulstruct.containers import Binder  # type: ignore
    from soulstruct.dcx import decompress  # type: ignore

    binder = Binder.from_path(bhd)
    x, y, z = a.pos
    results = []
    n_ok = n_fail = 0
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
            n_ok += 1
        except Exception as e:  # noqa: BLE001
            n_fail += 1
            if n_fail <= 3:
                print("read failed:", name, type(e).__name__, str(e)[:160])
            continue
        for mesh in model.meshes:
            for h in ray_hits(mesh, x, z):
                if abs(h - y) <= a.window:
                    results.append((abs(h - y), float(h), m.group(1), name))
    print(f"models read {n_ok}, failed {n_fail}")
    results.sort()
    seen = set()
    for dy, h, mdl, name in results:
        key = (mdl, round(h, 1))
        if key in seen:
            continue
        seen.add(key)
        print(f"  face at y={h:8.2f} (dy {h - y:+6.2f}) model {mdl}  file {name}")
        if len(seen) >= 12:
            break
    if not results:
        print("  no collision face within the window under this point")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
