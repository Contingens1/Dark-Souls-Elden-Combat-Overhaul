r"""
extend_jump_swing.py - the air swing of a jump attack holds its pose until the ground (W-127, 2026-12-23).

Great axes (a32): the ER swing clips a032_031030 / 031230 / 033030 / 033230 are 0.600 s long, every other weapon group's
are 1.0 s or longer. In Elden Ring the swing is followed by its own falling clip (HKS JumpAttack_Start_Falling, clip
number + 30) until the landing. DSR has no such state: at the end of the HKX the game ends the attack (-1 on layers
7 / 23), so an R1 pressed early in a run jump (0.66 s in the air) ended 0.29 m above the ground, the fall pose came up
for 3 frames and the ER landing clip never started (work/log_tools/jatk_end.py; 6 of 6 jumps).

Here the falling clip is appended to the swing, so the pose holds like in ER. The DLL still ends the attack at
swingEndMs of jump_attack_table.h. Clips already longer than --below are left alone, so re-running is safe.

Usage: python tools\extend_jump_swing.py [--groups a32] [--chr DIR] [--below 0.9] [--check]
Run after add_jump_attacks.py (it writes the ER clips anew); TAE is not touched.
"""
from __future__ import annotations

import argparse
import ntpath
import sys
import tempfile
import types
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory  # noqa: E402
from havokbridge import load_havok  # noqa: E402
from add_land_anims import MAIN_CHR, REPO, write_binder  # noqa: E402

PAIRS = {3700: 31030, 3710: 31230, 4700: 33030, 4710: 33230}  # as add_jump_attacks.PAIRS
FALLING = 30  # ER: swing 31030 -> falling 31060
FALL_BLEND = 0.1667  # s, ER TAE Blend of a032 31060 / 31260 / 33060 / 33260; ER's jump attacks blend on a smooth curve


def havok():
    load_havok()
    import logging
    logging.disable(logging.CRITICAL)
    import soulstruct.havok.types.hk2016 as h16
    for nm in dir(h16):  # hkxMesh* listed as submodules instead of classes, see add_land_anims.trim_hkx
        v = getattr(h16, nm)
        if nm.startswith("hk") and isinstance(v, types.ModuleType) and hasattr(v, nm):
            setattr(h16, nm, getattr(v, nm))
    from soulstruct.havok.fromsoft import darksouls1r
    return darksouls1r


def quat_angle(a, b) -> float:
    import numpy as np
    qa, qb = (np.array([float(q.x), float(q.y), float(q.z), float(q.w)]) for q in (a, b))
    c = abs(float(qa @ qb)) / float(np.linalg.norm(qa) * np.linalg.norm(qb))
    return float(np.degrees(2.0 * np.arccos(min(1.0, c))))


def append_clip(d, swing_path: Path, fall_path: Path, dst: Path) -> str:
    import numpy as np
    s, f = (d.AnimationHKX.from_path(p).animation_container for p in (swing_path, fall_path))
    sc, fc = (c.to_interleaved_container() if c.is_spline else c for c in (s, f))
    sf, ff = list(sc.interleaved_data), list(fc.interleaved_data)
    dt = float(s.hkx_animation.duration) / (len(sf) - 1)
    dt2 = float(f.hkx_animation.duration) / (len(ff) - 1)
    tracks = list(s.hkx_binding.transformTrackToBoneIndices)
    if abs(dt - dt2) > 1e-4 or tracks != list(f.hkx_binding.transformTrackToBoneIndices):
        raise SystemExit(f"{fall_path.name}: frame rate or bone tracks differ from the swing")
    seam = max(quat_angle(a.rotation, b.rotation) for a, b in zip(sf[-1], ff[0]))
    has = [bool(c.hkx_animation.extractedMotion) for c in (s, f)]  # the falling clips carry none (the pose only holds)
    rs, rf = (np.array(c.get_reference_frame_samples(), dtype=np.float64) if h else np.zeros((len(fr), 4))
              for c, h, fr in ((s, has[0], sf), (f, has[1], ff)))
    if len(rs) != len(sf) or len(rf) != len(ff):
        raise SystemExit(f"{fall_path.name}: root motion samples do not match the frames")
    # DSR plays it as one clip, so ER's blend from the swing's last pose into the falling clip is baked in
    steps = round(FALL_BLEND / dt)
    fall = []
    for i, frame in enumerate(ff[1:], start=1):
        w = min(1.0, i / steps)
        w = w * w * (3.0 - 2.0 * w)
        fall.append(frame if w >= 1.0 else [type(a).lerp(a, b, w) for a, b in zip(sf[-1], frame)])
    step = max(quat_angle(a.rotation, b.rotation) for x, y in zip([sf[-1]] + fall[:steps], fall[:steps + 1]) for a, b in zip(x, y))
    rm = np.vstack([rs, rs[-1] + (rf[1:] - rf[0])])  # the first falling frame stands for the swing's last one
    names = [str(t.trackName) for t in s.hkx_animation.annotationTracks] if s.hkx_animation.annotationTracks else []
    out = d.AnimationHKX.from_minimal_data_interleaved(
        sf + fall, tracks, root_motion_array=rm.astype(np.float32) if any(has) else None,
        original_skeleton_name=str(s.hkx_binding.originalSkeletonName), frame_rate=1.0 / dt,
        track_names=names if len(names) == len(tracks) else ())
    (out.to_spline_hkx() if s.is_spline else out).write(dst)
    back = d.AnimationHKX.from_path(dst).animation_container
    bi = (back.to_interleaved_container() if back.is_spline else back).interleaved_data
    err = max(quat_angle(a.rotation, b.rotation) for x, y in zip(sf + fall, bi) for a, b in zip(x, y))
    return (f"{(len(sf) - 1) * dt:.3f} + {(len(ff) - 1) * dt:.3f} = {float(back.hkx_animation.duration):.3f} s, seam {seam:.1f} deg blended over {steps} frames (max {step:.1f} deg per frame), "
            f"re-encoding error max {err:.2f} deg, root motion swing {np.abs(rs[-1] - rs[0]).max():.3f}, "
            f"added {np.abs(rf[-1] - rf[0]).max():.3f}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--groups", nargs="+", default=["a32"])
    ap.add_argument("--chr", type=Path, default=MAIN_CHR)
    ap.add_argument("--below", type=float, default=0.9, help="extend only swings shorter than this (s)")
    ap.add_argument("--check", action="store_true", help="report only, write nothing")
    args = ap.parse_args(argv)
    sf = load_soulsformats()
    d = havok()
    tmp = Path(tempfile.mkdtemp(prefix="jump_swing_"))
    for g in args.groups:
        gg = int(g[1:])
        path = args.chr / f"c0000_a{gg // 10}x.anibnd.dcx"
        bnd = read_binder(sf.BND3, str(path))
        files = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}
        changed = 0
        for new_id, er_id in PAIRS.items():
            f = files.get(f"{g}_{new_id}.hkx")
            if f is None:
                print(f"{g}_{new_id}: not in {path.name}")
                continue
            swing = tmp / f"{g}_{new_id}.hkx"
            swing.write_bytes(bytes(f.Bytes.ToArray()))
            dur = float(d.AnimationHKX.from_path(swing).animation_container.hkx_animation.duration)
            if dur >= args.below:
                print(f"{g}_{new_id}: {dur:.3f} s, left alone")
                continue
            name = f"a{gg:03d}_{er_id + FALLING:06d}.hkx"
            src = next(REPO.parent.rglob(name), None)  # REPO = the DSR conversion, folder a000
            if src is None:
                raise SystemExit(f"{name} not found in {REPO.parent}")
            dst = tmp / f"{g}_{new_id}_long.hkx"
            print(f"{g}_{new_id} + {name}: {append_clip(d, swing, src, dst)}", flush=True)
            f.Bytes = to_memory(net_bytes(dst.read_bytes()))
            changed += 1
        if changed and not args.check:
            write_binder(bnd, path)
            print(f"written: {path} ({changed} clips)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
