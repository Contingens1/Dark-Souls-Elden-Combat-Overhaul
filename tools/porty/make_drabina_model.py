"""Trim a Sen's Fortress ladder model to the height the Devonia shortcut needs (m15_00).

Vanilla o5402 is a Sen's wooden ladder (5.076 m, wood m15_obj_wood, no HKX — same as the Depths ladders
o3040-o3048, which work without one). No map places a part for it, so overriding obj\\o5402.objbnd.dcx
changes nothing elsewhere.

A DS1 ladder's climb ends are its FLVER dummies, not its mesh: ref 191 = bottom entry (z -0.522),
ref 192 = top exit (z +0.473). Verified against all four vanilla m15_00 ladders (work/probe_lad_floors.py):
191 and 192 land on the actual collision floors within 4 cm.

So the cut is chosen from the floors, not from the old model's length:
  part Y 56.568 -> dummy 191 at 56.600 (landing floor h0018B0),
  dummy 192 must sit at 60.020 (upper floor h0170B0 at that XZ) -> local 3.452,
  so remove DELTA = 4.540 - 3.452 = 1.088 m from the middle of the rails.

The band is cut with real triangle clipping (Sutherland-Hodgman against both planes, all vertex
attributes interpolated), the top half is moved down by DELTA, and the face sets are re-emitted as
triangle strips with degenerate bridges — DSR vanilla uses strips only, never triangle lists.

  python -B tools\\porty\\make_drabina_model.py --out <folder>            # writes obj/o5402.objbnd.dcx
  python -B tools\\porty\\make_drabina_model.py --roundtrip               # writer fidelity check only
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, r"G:\Projekty\workspace\toolsy\soulstruct\src")
from soulstruct.containers import Binder  # noqa: E402
from soulstruct.flver import FLVER  # noqa: E402
from soulstruct.flver.face_set import FaceSet  # noqa: E402
from soulstruct.utilities.maths import Vector3  # noqa: E402

GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")

MODEL = 5402
CUT_A = 0.70          # in the plain-rail gap between rung 1 (ends 0.551) and rung 2 (starts 0.961)
DELTA = 1.088         # top dummy 192: 4.540 -> 3.452; part Y 56.568 puts it at 60.020
TOP_DUMMY_REFS = (192, 194)


def load_src() -> tuple[Binder, FLVER]:
    b = Binder.from_path(GAME / "obj" / f"o{MODEL}.objbnd.dcx")
    ent = next(e for e in b.entries if e.name.lower().endswith(".flver"))
    return b, FLVER.from_binder_entry(ent)


def stripify(tris: list[tuple[int, int, int]]) -> np.ndarray:
    """Triangle list -> one triangle strip, joined with degenerate bridges (no 0xFFFF separators).

    Window i is (v[i], v[i+1], v[i+2]), reversed when i is odd (soulstruct FaceSet.triangulate).
    """
    strip: list[int] = []
    for a, b, c in tris:
        n = len(strip)
        if n >= 2:
            s = n - 2                      # start index of the window a single append would create
            if s % 2 == 0:
                if strip[-2] == a and strip[-1] == b:
                    strip.append(c)
                    continue
            elif strip[-2] == c and strip[-1] == b:
                strip.append(a)
                continue
        if not strip:
            strip.extend((a, b, c))
            continue
        bridge = 2 if (n + 2) % 2 == 0 else 3
        strip.extend([strip[-1]] * (bridge - 1))
        strip.append(a)
        strip.extend((a, b, c))
    return np.array(strip, dtype=np.uint32)


def cut_mesh(mesh, y_a: float, y_b: float) -> dict:
    """Remove the band [y_a, y_b] from a mesh, moving everything above y_b down by (y_b - y_a)."""
    delta = y_b - y_a
    v = mesh.vertices.copy()
    pos = v["position"].astype(np.float64)
    dtype = v.dtype
    new_rows: list[np.void] = []
    cache: dict = {}

    def mat_orig(idx: int, hi: bool) -> int:
        key = ("o", idx, hi)
        if key not in cache:
            row = v[idx].copy()
            if hi:
                row["position"][1] -= delta
            cache[key] = len(new_rows)
            new_rows.append(row)
        return cache[key]

    def mat_lerp(i: int, j: int, t: float, hi: bool) -> int:
        key = ("e", min(i, j), max(i, j), round(t, 9), hi)
        if key not in cache:
            row = v[i].copy()
            for name in dtype.names:
                a, b = v[i][name], v[j][name]
                if name in ("bone_indices", "normal_w"):
                    row[name] = (a if t <= 0.5 else b)
                elif np.issubdtype(np.asarray(a).dtype, np.floating):
                    row[name] = (np.asarray(a, dtype=np.float64) * (1 - t)
                                 + np.asarray(b, dtype=np.float64) * t)
            # both cut planes meet at y_a after the shift; snap to kill float drift at the seam
            row["position"][1] = y_a
            cache[key] = len(new_rows)
            new_rows.append(row)
        return cache[key]

    def clip(tri: tuple[int, int, int], plane: float, below: bool) -> list[tuple]:
        """Sutherland-Hodgman of one triangle against y<=plane (below) or y>=plane."""
        out: list[tuple] = []
        refs = [("o", i) for i in tri]
        for k in range(3):
            A, B = refs[k], refs[(k + 1) % 3]
            ya, yb = pos[A[1]][1], pos[B[1]][1]
            da = (plane - ya) if below else (ya - plane)
            db = (plane - yb) if below else (yb - plane)
            if da >= 0:
                out.append(A)
            if (da > 0 > db) or (da < 0 < db):
                t = da / (da - db)
                out.append(("e", A[1], B[1], t))
        return out

    def emit(poly: list[tuple], hi: bool, tris: list[tuple[int, int, int]]):
        ids = [mat_orig(r[1], hi) if r[0] == "o" else mat_lerp(r[1], r[2], r[3], hi) for r in poly]
        ids = [x for k, x in enumerate(ids) if k == 0 or x != ids[k - 1]]
        if len(ids) >= 3 and ids[0] == ids[-1]:
            ids = ids[:-1]
        for k in range(1, len(ids) - 1):
            t = (ids[0], ids[k], ids[k + 1])
            if len(set(t)) == 3:
                tris.append(t)

    stats = []
    for fs in mesh.face_sets:
        src = fs.triangulate(mesh.can_use_0xffff_separators)
        tris: list[tuple[int, int, int]] = []
        for tri in src:
            tri = tuple(int(x) for x in tri)
            emit(clip(tri, y_a, True), False, tris)
            emit(clip(tri, y_b, False), True, tris)
        strip = stripify(tris)
        back = FaceSet(flags=fs.flags, unk_x06=fs.unk_x06, is_triangle_strip=True,
                       use_backface_culling=fs.use_backface_culling, vertex_indices=strip)
        got = back.triangulate(True)
        assert len(got) == len(tris), f"strip round-trip lost triangles: {len(got)} != {len(tris)}"
        assert [tuple(int(x) for x in t) for t in got] == tris, "strip round-trip changed winding/order"
        fs.vertex_indices = strip
        fs.is_triangle_strip = True
        stats.append({"src_tris": int(len(src)), "out_tris": len(tris), "strip_indices": int(strip.size)})

    mesh.vertex_arrays[0].array = np.array(new_rows, dtype=dtype)
    mesh.refresh_bounding_boxes()
    return {"verts_in": int(len(v)), "verts_out": len(new_rows), "face_sets": stats}


def seam_check(f: FLVER, y: float, eps: float = 0.002) -> dict:
    """The two cut faces must have the same rail cross-section, or the glue leaves a step."""
    def section(c):
        pts = set()
        for m in f.meshes:
            pos = m.vertices["position"].astype(np.float64)
            tris = np.vstack([fs.triangulate(m.can_use_0xffff_separators) for fs in m.face_sets])
            t = pos[tris]
            yy = t[:, :, 1]
            for k in range(3):
                a, b = k, (k + 1) % 3
                ya, yb = yy[:, a], yy[:, b]
                cross = ((ya < c) & (yb > c)) | ((ya > c) & (yb < c))
                for i in np.nonzero(cross)[0]:
                    fr = (c - ya[i]) / (yb[i] - ya[i])
                    p = t[i, a] + fr * (t[i, b] - t[i, a])
                    pts.add((round(float(p[0]), 3), round(float(p[2]), 3)))
        return pts

    lo, hi = section(y - eps), section(y + eps)
    # The vanilla rails are hand-made, so the two cross-sections are near-identical, not identical.
    def worst(a, b):
        if not a or not b:
            return 9.99
        pa, pb = np.array(sorted(a)), np.array(sorted(b))
        d = np.sqrt(((pa[:, None, :] - pb[None, :, :]) ** 2).sum(axis=2))
        return float(d.min(axis=1).max())

    gap = max(worst(lo, hi), worst(hi, lo))
    # Per-rail extent is the meaningful measure: the profiles are hand-made, so individual crossing
    # points sit at different places along the same slanted edge and inflate the point-to-point metric.
    def rails(pts):
        p = np.array(sorted(pts))
        return [p[p[:, 0] < 0], p[p[:, 0] > 0]]

    steps = []
    for a, b in zip(rails(lo), rails(hi)):
        steps.append(float(np.abs(np.array([a.min(axis=0), a.max(axis=0)])
                                - np.array([b.min(axis=0), b.max(axis=0)])).max()))
    step = max(steps)
    return {"matches": step < 0.02, "rail_step_m": round(step, 4), "point_metric_m": round(gap, 4),
            "points_below": len(lo), "points_above": len(hi)}


def build(out_dir: Path) -> dict:
    binder, f = load_src()
    y_b = CUT_A + DELTA
    before = {int(d.reference_id): tuple(float(x) for x in d.translate) for d in f.dummies}
    stats = [cut_mesh(m, CUT_A, y_b) for m in f.meshes]
    moved = []
    for d in f.dummies:
        if int(d.reference_id) in TOP_DUMMY_REFS:
            assert float(d.translate[1]) > y_b, "top dummy is not above the cut band"
            d.translate = Vector3((float(d.translate[0]), float(d.translate[1]) - DELTA,
                                   float(d.translate[2])))
            moved.append(int(d.reference_id))
    f.refresh_bounding_boxes()
    f.refresh_bone_bounding_boxes()

    ent = next(e for e in binder.entries if e.name.lower().endswith(".flver"))
    ent.set_uncompressed_data(bytes(f))
    out = out_dir / "obj" / f"o{MODEL}.objbnd.dcx"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(bytes(binder))

    b2 = Binder.from_path(out)
    chk = FLVER.from_binder_entry(next(e for e in b2.entries if e.name.lower().endswith(".flver")))
    after = {int(d.reference_id): tuple(float(x) for x in d.translate) for d in chk.dummies}
    assert abs(after[192][1] - (before[192][1] - DELTA)) < 1e-4
    assert abs(after[191][1] - before[191][1]) < 1e-6
    for m in chk.meshes:
        p = m.vertices["position"]
        assert np.isfinite(p).all(), "non-finite vertex position"
        assert abs(float(p[:, 1].max()) - (5.076346 - DELTA)) < 1e-3, "top of the model did not move down by DELTA"
        assert (np.abs(p[:, 1] - CUT_A) < 1e-5).sum() >= 8, "no seam vertices at the cut height"
    seam = seam_check(chk, CUT_A)
    assert seam["matches"], f"seam cross-sections differ: {seam}"
    return {"model": f"o{MODEL}", "cut_a": CUT_A, "cut_b": round(y_b, 6), "delta": DELTA,
            "dummies_before": {k: [round(x, 4) for x in v] for k, v in before.items()},
            "dummies_after": {k: [round(x, 4) for x in v] for k, v in after.items()},
            "dummies_moved": moved, "meshes": stats, "seam": seam,
            "bbox_after": [round(float(x), 4) for x in chk.bounding_box.max],
            "out": str(out), "bytes": out.stat().st_size}


def roundtrip() -> dict:
    """Read -> write with no edits: does soulstruct reproduce the vanilla DSR FLVER byte for byte?"""
    binder, f = load_src()
    ent = next(e for e in binder.entries if e.name.lower().endswith(".flver"))
    raw = ent.get_uncompressed_data()
    again = bytes(f)
    b2 = Binder.from_path(GAME / "obj" / f"o{MODEL}.objbnd.dcx")
    e2 = next(e for e in b2.entries if e.name.lower().endswith(".flver"))
    e2.set_uncompressed_data(again)
    return {"flver_bytes_in": len(raw), "flver_bytes_out": len(again), "flver_identical": raw == again,
            "bnd_identical": bytes(b2) == (GAME / "obj" / f"o{MODEL}.objbnd.dcx").read_bytes()}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--roundtrip", action="store_true")
    a = ap.parse_args()
    if a.roundtrip:
        print(json.dumps(roundtrip(), indent=2))
        return 0
    if not a.out:
        ap.error("--out required (or --roundtrip)")
    print(json.dumps(build(a.out.resolve()), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())