"""
jump_crouch_master.py - the ER jump clips' take-off crouch in the pose instead of only in the root motion.

The ER clips a00_0900 / 0901 / 0902 drop the root motion ~0.3 m in the take-off crouch (root below the ground).
DSR keeps the character on the ground ([Jump] TakeoffDip in the DLL), so the crouch pose hangs with the feet up to
0.37 m above the ground (Blender check 2026-12-06, work/analizy/wybicie_stopy/reports/blender_skok.md). Moving the drop
min(root_y, 0) onto the Master bone (root of the skeleton: Lower_Root / Upper_Root hang under it) puts the feet back
on the ground. The root motion itself stays unchanged (the DLL table kJumpClipY and TakeoffDip use it).

Reads the clips from c0000_a00_lo.anibnd.dcx, writes them back as Havok 2015 spline clips (soulstruct-havok, as
boss_anim_port.py), re-reads every written clip and checks the Master offset, the other tracks and the root motion.
Refuses to run twice (a clip whose Master already dips by the root's drop).

Usage: python tools/jump_crouch_master.py [--dry-run] [--anibnd PATH] [--out-dir DIR]
  --out-dir  also keep the written clips there (for Blender / comparison)
"""
from __future__ import annotations

import argparse
import importlib
import ntpath
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from havokbridge import HAVOK_SRC, load_havok  # noqa: E402
from sfbridge import load_soulsformats, read_binder, to_memory  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
LO = ROOT / "dist" / "mods" / "c0000_er_engine" / "files" / "chr" / "c0000_a00_lo.anibnd.dcx"
CLIPS = ("a00_0900.hkx", "a00_0901.hkx", "a00_0902.hkx")


def fix_hk2016_hkx() -> None:
    """soulstruct-havok's types/hk2016/_hkx has no __init__.py, so reading the ported (Havok 2016) clips fails.
    Bind the classes here instead of editing the third-party clone (same as work/analizy/wybicie_stopy/stopy.py)."""
    hk2016 = importlib.import_module("soulstruct.havok.types.hk2016")
    for path in sorted((HAVOK_SRC / "soulstruct" / "havok" / "types" / "hk2016" / "_hkx").glob("*.py")):
        mod = importlib.import_module(f"{hk2016.__name__}._hkx.{path.stem}")
        if hasattr(mod, path.stem):
            setattr(hk2016, path.stem, getattr(mod, path.stem))


def track_names(c) -> list[str]:
    tracks = getattr(c.hkx_animation, "annotationTracks", None) or []
    return [str(t.trackName) for t in tracks]


def frames_of(c):
    ci = c.to_interleaved_container() if c.is_spline else c
    return ci.interleaved_data


def crouch_to_master(d, data: bytes, name: str, work: Path, dry_run: bool = False) -> bytes | None:
    """One clip (HKX bytes) with the root's drop below 0 moved onto the Master bone; None on a dry run. `d` =
    soulstruct.havok.fromsoft.darksouls1r. Also used by tools/add_jump_dirs.py."""
    from soulstruct.havok.utilities.maths import TRSTransform, Vector3
    src = work / name
    src.write_bytes(data)
    anim = d.AnimationHKX.from_path(src)
    c = anim.animation_container
    frames = frames_of(c)
    tb = [int(i) for i in c.hkx_binding.transformTrackToBoneIndices]
    names = track_names(c)
    rm = np.array(c.get_reference_frame_samples(), dtype=np.float64)
    if 0 not in tb:
        raise SystemExit(f"{name}: no track for bone 0 (Master); tracks {tb[:8]}...")
    mi = tb.index(0)
    mname = names[mi] if mi < len(names) else "?"
    if mname.lower() not in ("master", "?"):
        raise SystemExit(f"{name}: bone 0 track is named {mname!r}, expected Master")
    F = len(frames)
    dip = np.array([min(float(rm[i, 1]), 0.0) if i < len(rm) else 0.0 for i in range(F)])
    m_y = np.array([float(fr[mi].translation[1]) for fr in frames])
    # already applied: the Master's change in y follows the root's drop
    if dip.min() < -0.05 and np.abs((m_y - m_y[0]) - dip).max() < 0.02:
        raise SystemExit(f"{name}: Master already carries the crouch drop; nothing done")
    new_frames = []
    for i, fr in enumerate(frames):
        row = list(fr)
        t = row[mi]
        tr = t.translation
        row[mi] = TRSTransform(Vector3((float(tr[0]), float(tr[1]) + dip[i], float(tr[2]))), t.rotation, t.scale)
        new_frames.append(row)
    print(f"  {name}: {F} frames, root samples {len(rm)}, Master track {mi} ({mname}); "
          f"crouch drop {dip.min():.3f} m (frames {int(np.argmax(dip < -0.005))}-{int(F - 1 - np.argmax(dip[::-1] < -0.005))})")
    if dry_run:
        return None
    new = d.AnimationHKX.from_minimal_data_interleaved(
        new_frames, tb, root_motion_array=rm.astype(np.float32),
        original_skeleton_name=c.hkx_binding.originalSkeletonName, track_names=names)
    new = new.to_spline_hkx()
    out = work / ("new_" + name)
    new.write(out)

    # read back: Master = old + drop, the other tracks and the root motion as before
    chk = d.AnimationHKX.from_path(out).animation_container
    cf = frames_of(chk)
    crm = np.array(chk.get_reference_frame_samples(), dtype=np.float64)
    if len(cf) != F:
        raise SystemExit(f"{name}: written clip has {len(cf)} frames, expected {F}")
    cm_y = np.array([float(fr[mi].translation[1]) for fr in cf])
    err_m = np.abs(cm_y - (m_y + dip)).max()
    err_t = max(np.linalg.norm(np.array(tuple(cf[i][k].translation)) - np.array(tuple(frames[i][k].translation)))
                for i in range(F) for k in range(len(tb)) if k != mi)
    err_rm = np.abs(crm[:len(rm)] - rm).max() if len(crm) >= len(rm) else float("inf")
    print(f"     written {out.stat().st_size} B (was {src.stat().st_size} B); Master y error {err_m * 1000:.1f} mm, "
          f"other tracks max {err_t * 1000:.1f} mm, root motion max {err_rm * 1000:.2f} mm, samples {len(crm)}")
    if err_m > 0.01 or err_t > 0.01 or err_rm > 0.001:
        raise SystemExit(f"{name}: read-back check failed; nothing written")
    return out.read_bytes()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Move the ER jump crouch from the root motion onto the Master bone.")
    ap.add_argument("--anibnd", type=Path, default=LO)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out-dir", type=Path)
    args = ap.parse_args(argv)
    anibnd = args.anibnd.resolve()
    out_dir = args.out_dir.resolve() if args.out_dir else None

    load_havok()
    fix_hk2016_hkx()
    from soulstruct.havok.fromsoft import darksouls1r as d
    load_soulsformats()  # changes the working directory: every path here is absolute
    from SoulsFormats import BND3
    from System import Array, Byte

    work = Path(tempfile.mkdtemp(prefix="jump_master_"))
    bnd = read_binder(BND3, str(anibnd))
    done = 0
    for f in bnd.Files:
        name = ntpath.basename(str(f.Name)).lower()
        if name not in CLIPS:
            continue
        new_data = crouch_to_master(d, bytes(f.Bytes.ToArray()), name, work, args.dry_run)
        if new_data is None:
            continue
        if out_dir:
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / name).write_bytes(new_data)
        f.Bytes = to_memory(Array[Byte](list(new_data)))
        done += 1
    if args.dry_run:
        print("dry run: nothing written")
        bnd.Dispose()
        return 0
    if done != len(CLIPS):
        bnd.Dispose()
        raise SystemExit(f"only {done} of {len(CLIPS)} clips found; nothing written")
    tmp = anibnd.with_suffix(".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(anibnd)
    print(f"OK: {done} clips -> {anibnd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
