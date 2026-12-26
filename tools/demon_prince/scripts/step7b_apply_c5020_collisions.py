"""Step 7b: Idempotent collision archive builder (--in-dir / --out-dir) for Demon Prince (c5020) on m14_01_00_00.

Builds two clean, native DSR map collisions inside both high-res (h14_01_00_00.hkxbhd/.hkxbdt)
and low-res (l14_01_00_00.hkxbhd/.hkxbdt) archives:
1. h1088B1 / l1088B1 (EntityID 1413188):
   - Exact clone of vanilla h1008B1A14 / l1008B1A14 (100% identical geometry & MOPP BV-tree)
     with ONLY submesh[1] HitMtrl changed from 27 (Lava) -> 3 (Stone).
   - Swapped ON in place of h1008B1 (1413101) ONLY during active Demon Prince fight via EMEVD 11410881:
     gives 0 HP damage, 0 stagger, 0 sizzle audio/VFX across the ENTIRE drained basin (X=252..499, Z=24..207),
     while keeping vanilla Demon Ruins & Lost Izalith lava 100% untouched outside the fight / after boss death.
2. h1089B1 / l1089B1 (EntityID 1413189):
   - Invisible 41m-tall double-sided cliff barrier wall (Y in [-306.0..-265.0], HitMtrl=3, HitFilter=8 Normal)
     hugging ONLY the open eastern/southeastern/southern abyss rim of h1008B1 (leaves the western/NW
     stairs & walkway entrances 100% open).
   - Prevents c5020 (and player) from leaping or flying off the cliff into the Y=-383 abyss during aerial
     dives (3019..3027). Enabled ONLY while Demon Prince is alive via EMEVD 11410881.

Byte-idempotent on re-run (fixed BXF3 entry IDs & deterministic DCX compression).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import ntpath
import sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True

ROOT = Path(r"G:\Projekty\workspace\ds1-elden-port")
TOOLSY = Path(r"G:\Projekty\workspace\toolsy")
PORT_ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = PORT_ROOT / "work"
FILES_DIR = PORT_ROOT / "poc_mod" / "files"
DSR_M14 = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\map\m14_01_00_00")
DEFAULT_IN_DIR = DSR_M14
DEFAULT_OUT_DIR = FILES_DIR / "map" / "m14_01_00_00"

for p in (ROOT / "tools", TOOLSY / "soulstruct" / "src", TOOLSY / "soulstruct-havok" / "src"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

MAP_DIR_NAME = "m14_01_00_00"
COOLED_MODEL = "h1088B1"
WALL_MODEL = "h1089B1"
WALL_Y_BOTTOM = -306.0
WALL_Y_TOP = -265.0

# Precision polyline tracing ONLY the open abyss cliff drop-off along the E / SE / S rim of h1008B1
# (verified against h1008B1A14.hkx.dcx + surrounding m14_01 collisions; inset ~1.5m from the cliff lip).
# Starts inside the eastern rock (503, 55) and ends at the outer end of the fog gate (283, 209).
# Every point sits on the rim crest, with no hole in the floor within 4 m on the arena side.
ABYSS_RIM_POLYLINE_XZ: tuple[tuple[float, float], ...] = (
    (503.0,  55.0),
    (498.0,  61.0),
    (484.0,  64.5),
    (470.0,  66.5),
    (462.0,  71.5),
    (456.5,  78.5),
    (450.5,  85.5),
    (447.0,  92.0),
    (446.6, 103.5),
    (444.5, 108.0),
    (438.0, 114.0),
    (433.6, 118.6),
    (429.2, 123.4),   # the old line ran 3.5 m outside the rim here: player and demon fell in between (test 17)
    (427.9, 128.5),
    (426.4, 134.4),
    (419.0, 145.0),
    (405.0, 153.0),
    (388.0, 160.0),
    (372.0, 167.0),
    (358.5, 175.0),
    (355.6, 180.5),
    (352.6, 186.0),
    (348.6, 189.6),
    (342.4, 197.0),
    (337.0, 200.2),
    (334.0, 203.6),
    (330.0, 207.0),
    (312.0, 208.0),
    (294.0, 206.0),
    (290.0, 205.4),
    (284.0, 205.7),
    (283.2, 208.8),   # meets the fog gate; the old end at (282, 198) stood across the causeway
)

# West side, between the narrow fog gate and the rock under the entrance path. Both demons and the player fell here in
# test 18. The line follows the player's five markers, on the arena side of every gap in the ridge.
WEST_RIM_POLYLINE_XZ: tuple[tuple[float, float], ...] = (
    (283.8, 86.2),
    (288, 88.2),
    (292.2, 90.2),
    (293.6, 94),
    (293.6, 99),
    (295.6, 104),
    (298.2, 109),
    (298.2, 113.5),
    (296.2, 120),
    (294.2, 125.2),
    (290.6, 127.2),
    (283.5, 129.6),
    (277, 131.6),
    (272.4, 134.2),
    (269.5, 135.6),
    (262, 135.8),
    (256, 134.9),
    (250.5, 132.4),
    (247.5, 131),
)
WALL_LINES = (ABYSS_RIM_POLYLINE_XZ, WEST_RIM_POLYLINE_XZ)


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _build_cooled_h1008_bytes(src_raw_hkx: bytes, prefix: str) -> bytes:
    """Clone vanilla h1008B1/l1008B1 raw Havok 2015 TAG0 bytes with surgical 2-location patch:
    1) materialNameData 27 (Lava) -> 3 (Stone), located via CollisionHKX parse diff
    2) rigidBody name '{prefix}1008B1' -> '{prefix}1088B1' (same 7-byte ASCII length).
    Preserves 100% of vanilla Havok TAG0 layout, THSH, ITEM, and MOPP BV-tree untouched."""
    from soulstruct.havok.fromsoft.darksouls1r import CollisionHKX, MapCollisionModel

    chkx = CollisionHKX.from_bytes(src_raw_hkx)
    changed = 0
    for sys_obj in chkx.physics_data.physics_data.systems:
        for rb in sys_obj.rigidBodies:
            sh = rb.collidable.shape
            ext = getattr(getattr(sh, "child", None), "childShape", None)
            if ext is not None and hasattr(ext, "materialArray"):
                for mp in ext.materialArray:
                    if int(mp.materialNameData) == 27:
                        mp.materialNameData = 3
                        changed += 1
    assert changed == 1, f"Expected exactly 1 HitMtrl 27 submesh in {prefix}1008B1, got {changed}"

    ref_raw = chkx.to_bytes()
    data_end = src_raw_hkx.find(b"TYPE")
    assert data_end > 0, "Missing TYPE section in vanilla TAG0 HKX"
    data_diffs = [i for i in range(data_end) if src_raw_hkx[i] != ref_raw[i]]
    assert len(data_diffs) == 1 and src_raw_hkx[data_diffs[0]] == 27, f"Unexpected DATA diff offsets: {data_diffs}"

    old_nm = f"{prefix}1008B1".encode("ascii")
    new_nm = f"{prefix}1088B1".encode("ascii")
    assert src_raw_hkx.count(old_nm) == 1, f"Expected unique {old_nm!r} inside vanilla HKX"
    name_off = src_raw_hkx.find(old_nm)

    buf = bytearray(src_raw_hkx)
    buf[data_diffs[0]] = 3
    buf[name_off : name_off + len(old_nm)] = new_nm
    out_raw = bytes(buf)

    # Readback verify via MapCollisionModel
    rt = MapCollisionModel.from_bytes(out_raw)
    assert rt.name == f"{prefix}1088B1", f"Unexpected cooled RB name: {rt.name!r}"
    mats = [int(sm.material_index) for sm in rt.meshes]
    assert 27 not in mats and all(m == 3 for m in mats), f"Unexpected materials after cooling: {mats}"
    return out_raw


def _build_abyss_wall_bytes(prefix: str) -> bytes:
    """Build a smooth double-sided 41m-tall vertical barrier ribbon along WALL_LINES
    using uint16 indices (matching stridingType=2 / indexStriding=8) and official Havok mopper.exe."""
    from soulstruct.havok.fromsoft.darksouls1r import MapCollisionModel
    from soulstruct.havok.fromsoft.shared.map_collision import MapCollisionModelMesh

    verts = []
    faces = []
    for (x0, z0), (x1, z1) in (seg for line in WALL_LINES for seg in zip(line, line[1:])):
        base = len(verts)
        verts.extend([
            [x0, WALL_Y_BOTTOM, z0, 0.0],
            [x1, WALL_Y_BOTTOM, z1, 0.0],
            [x1, WALL_Y_TOP,    z1, 0.0],
            [x0, WALL_Y_TOP,    z0, 0.0],
        ])
        # Double-sided quads so collision blocks from both sides regardless of ray/capsule normal
        faces.extend([
            [base + 0, base + 1, base + 2],
            [base + 0, base + 2, base + 3],
            [base + 0, base + 2, base + 1],
            [base + 0, base + 3, base + 2],
        ])

    wall_rb_name = f"{prefix}1089B1"
    mesh = MapCollisionModelMesh(
        vertices=np.array(verts, dtype=np.float32),
        faces=np.array(faces, dtype=np.uint16),
        material_index=3,
    )
    model = MapCollisionModel(name=wall_rb_name, meshes=[mesh])
    hkx = model.to_hkx(mopp_builder="mopper")
    raw = hkx.to_bytes()

    rt = MapCollisionModel.from_bytes(raw)
    assert rt.name == wall_rb_name, f"Unexpected wall RB name: {rt.name!r}"
    assert len(rt.meshes) == 1
    assert len(rt.meshes[0].faces) == len(faces)
    assert rt.meshes[0].faces.dtype == np.uint16, f"Expected uint16 wall indices, got {rt.meshes[0].faces.dtype}"
    assert int(rt.meshes[0].material_index) == 3
    return raw


def _geometry(data: bytes) -> list:
    """Name, then vertices, faces and hit material of every mesh, exact; the derived MOPP tree is left out."""
    from soulstruct.dcx import decompress
    from soulstruct.havok.fromsoft.darksouls1r import MapCollisionModel

    raw = decompress(data)[0] if bytes(data[:3]) == b"DCX" else data
    model = MapCollisionModel.from_bytes(bytes(raw))
    return [model.name, *((np.asarray(m.vertices, np.float32).tobytes(), np.asarray(m.faces, np.int64).tobytes(), int(m.material_index)) for m in model.meshes)]


def _patch_bxf_pair(in_bhd: Path, out_bhd: Path, prefix: str, cooled_raw: bytes, wall_raw: bytes) -> dict:
    from soulstruct.containers import Binder, BinderEntry
    from soulstruct.dcx import DCXType, compress, decompress

    bnd = Binder.from_path(in_bhd)
    src_name = f"{prefix}1008b1a14.hkx.dcx"
    src_e = next(e for e in bnd.entries if ntpath.basename(str(e.name)).lower() == src_name)
    # Match exact DCX type of vanilla entry
    _, dcx_type = decompress(src_e.data)
    if dcx_type is None or dcx_type == DCXType.Null:
        dcx_type = DCXType.DCX_DFLT_10000_24_9

    # DSR requires the exact map-prefixed path 'm14_01_00_00\{prefix}XXXXB1A14.hkx.dcx'
    # and alphabetically sorted, sequentially enumerated entry IDs (matching HKXBHD.entry_autogen).
    cooled_path = f"{MAP_DIR_NAME}\\{prefix}1088B1A14.hkx.dcx"
    wall_path = f"{MAP_DIR_NAME}\\{prefix}1089B1A14.hkx.dcx"
    cooled_dcx = compress(cooled_raw, dcx_type)
    wall_dcx = compress(wall_raw, dcx_type)

    target_bases = {
        ntpath.basename(cooled_path).lower(): (cooled_path, cooled_dcx),
        ntpath.basename(wall_path).lower(): (wall_path, wall_dcx),
    }

    # Accept only our own geometry on re-apply. Compared as meshes, not as bytes: mopper.exe rounds the last digit of the
    # MOPP box differently on another computer (13 of 21468 bytes, PC build of 12-14 against the laptop, 2026-12-24).
    for entry in bnd.entries:
        key = ntpath.basename(str(entry.path)).lower()
        if key in target_bases:
            path, packed = target_bases[key]
            if str(entry.path) != path or _geometry(entry.data) != _geometry(packed):
                raise RuntimeError(f"Collision archive entry already owned: {entry.path}")
            target_bases[key] = (path, entry.data)   # already ours: kept as it is, so a second run changes nothing on any computer
    bnd.entries = [e for e in bnd.entries if ntpath.basename(str(e.path)).lower() not in target_bases]
    first_free = max(e.entry_id for e in bnd.entries) + 1
    for idx, (fpath, payload) in enumerate(target_bases.values(), first_free):
        bnd.add_entry(BinderEntry(data=payload, entry_id=idx, path=fpath, flags=src_e.flags))

    # Sort all entries alphabetically by full path and re-enumerate 0..N-1 (identical to vanilla & HKXBHD)
    bnd.entries = sorted(bnd.entries, key=lambda e: str(e.path))
    for idx, e in enumerate(bnd.entries):
        e.entry_id = idx

    out_bhd.parent.mkdir(parents=True, exist_ok=True)
    bnd.write(out_bhd)
    for bak in (out_bhd.with_name(out_bhd.name + ".bak"), out_bhd.with_suffix(".hkxbdt.bak")):
        bak.unlink(missing_ok=True)

    # Readback verify exact paths, ordering, and sequential IDs
    rt = Binder.from_path(out_bhd)
    rt_paths = [str(e.path) for e in rt.entries]
    assert rt_paths == sorted(rt_paths), f"BXF3 entries not sorted alphabetically in {out_bhd}"
    assert [int(e.entry_id) for e in rt.entries] == list(range(len(rt.entries))), "Non-sequential BXF3 entry IDs"
    assert all(p.startswith(f"{MAP_DIR_NAME}\\") for p in rt_paths), "BXF3 entry missing m14_01_00_00\\ prefix!"
    rt_by_path = {str(e.path): e for e in rt.entries}
    assert cooled_path in rt_by_path and wall_path in rt_by_path
    out_bdt = out_bhd.with_suffix(".hkxbdt")
    return {
        "bhd": str(out_bhd),
        "bdt": str(out_bdt),
        "entries": len(rt.entries),
        "cooled_entry_id": int(rt_by_path[cooled_path].entry_id),
        "wall_entry_id": int(rt_by_path[wall_path].entry_id),
        "bhd_sha256": _sha256(out_bhd),
        "bdt_sha256": _sha256(out_bdt),
        "cooled_bytes": len(rt_by_path[cooled_path].data),
        "wall_bytes": len(rt_by_path[wall_path].data),
    }


def apply_collisions(in_dir: Path, out_dir: Path) -> dict:
    from soulstruct.containers import Binder
    from soulstruct.dcx import decompress

    rep = {"in_dir": str(in_dir), "out_dir": str(out_dir), "archives": {}}
    for prefix in ("h", "l"):
        in_bhd = in_dir / f"{prefix}14_01_00_00.hkxbhd"
        out_bhd = out_dir / f"{prefix}14_01_00_00.hkxbhd"
        bnd = Binder.from_path(in_bhd)
        src_e = next(e for e in bnd.entries if ntpath.basename(str(e.name)).lower() == f"{prefix}1008b1a14.hkx.dcx")
        src_raw = decompress(src_e.data)[0] if src_e.data[:3] == b"DCX" else src_e.data
        cooled_raw = _build_cooled_h1008_bytes(src_raw, prefix)
        wall_raw = _build_abyss_wall_bytes(prefix)
        rep["archives"][prefix] = _patch_bxf_pair(in_bhd, out_bhd, prefix, cooled_raw, wall_raw)

    rep["wall_segments"] = sum(len(line) - 1 for line in WALL_LINES)
    rep["wall_y_range"] = [WALL_Y_BOTTOM, WALL_Y_TOP]
    return rep


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in-dir", dest="in_dir", type=Path, default=DEFAULT_IN_DIR)
    ap.add_argument("--out-dir", dest="out_dir", type=Path, default=DEFAULT_OUT_DIR)
    args = ap.parse_args()
    rep = apply_collisions(args.in_dir.resolve(), args.out_dir.resolve())
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    (WORK_DIR / "step7b_collisions.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
