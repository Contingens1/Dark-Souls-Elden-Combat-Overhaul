r"""
extend_land_anims.py - the landings into a run go on for as long as they are on screen (W-143, 2026-12-24).

904 / 916 / 917 / 918 (ER 202115-202118, start trimmed by add_land_anims.py / add_jump_dirs.py) are 0.667 s long. The DLL
hands over to the game's run after 0.45 s ([Jump] LandRunHold) and the game blends its clip in over 0.33 s (run 500) or
0.50 s (sprint 770), so the landing clip ended in the middle of the blend. An ended clip gives no root motion: the speed
fell from 4.5 to 2.4 m/s for ~0.15 s after every run landing (work/log_tools/chan_curve.py on the player's log of 12-23).
905 (sprint) is 1.0 s and has no such dip.

In Elden Ring the landing is followed by the run loop, so that loop is appended here: from the frame whose pose is the
closest to the landing's last frame, crossfaded over the landing's last BLEND_S with both clips moving. Clips already
longer than --below are left alone, so re-running is safe.

Usage: python tools\extend_land_anims.py [--chr DIR] [--to 1.0] [--below 0.9] [--check]
Run after add_land_anims.py and add_jump_dirs.py (they write the clips anew); TAE is not touched.
"""
from __future__ import annotations

import argparse
import ntpath
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory  # noqa: E402
from add_land_anims import MAIN_CHR, REPO, write_binder  # noqa: E402
from extend_jump_swing import havok, quat_angle  # noqa: E402

LOOPS = {904: "a000_020100.hkx", 916: "a000_020101.hkx", 917: "a000_020102.hkx", 918: "a000_020103.hkx"}  # ER run F / B / L / R
BLEND_S = 0.1667  # s, ER TAE Blend of 202115 is 0.133 and of 202125 0.167


def extend(d, land: Path, loop: Path, dst: Path, to_s: float) -> str:
    import numpy as np
    a, b = (d.AnimationHKX.from_path(p).animation_container for p in (land, loop))
    ac, bc = (c.to_interleaved_container() if c.is_spline else c for c in (a, b))
    fa, fb = list(ac.interleaved_data), list(bc.interleaved_data)
    dt = float(a.hkx_animation.duration) / (len(fa) - 1)
    dt2 = float(b.hkx_animation.duration) / (len(fb) - 1)
    ta, tb = (list(c.hkx_binding.transformTrackToBoneIndices) for c in (a, b))
    if abs(dt - dt2) > 1e-4 or ta != tb:
        raise SystemExit(f"{loop.name}: frame rate or bone tracks differ from the landing")
    ra, rb = (np.array(c.get_reference_frame_samples(), dtype=np.float64) for c in (a, b))
    if len(ra) != len(fa) or len(rb) != len(fb):
        raise SystemExit(f"{loop.name}: root motion samples do not match the frames")
    va, vb = np.diff(ra, axis=0), np.diff(rb, axis=0)  # step of the root motion between two frames
    k = round(BLEND_S / dt)
    # The loop's last frame is its first one, and the step to it is a partial one (root motion 1.2 m/s next to 4.1): the
    # loop is 21.3 frames long, not 22. Played frame by frame it would stand still for a moment at its seam.
    m = len(fb) - 2
    part = float(np.linalg.norm(vb[-1, :3]) / np.mean([np.linalg.norm(vb[-2, :3]), np.linalg.norm(vb[0, :3])]))
    n = m + part

    def pose(x):
        x %= n
        j = min(int(x), m)
        u = (x - j) if j < m else (x - m) / part
        return [type(p).lerp(p, q, u) for p, q in zip(fb[j], fb[j + 1])]

    # phase: the loop frame that fits the landing over the whole crossfade, not only at its end
    starts = np.arange(0.0, n, 0.25)
    cost = [sum(quat_angle(p.rotation, q.rotation) for i in range(k + 1) for p, q in zip(fa[-1 - i], pose(s - i))) for s in starts]
    s = float(starts[int(np.argmin(cost))])
    last = len(fa) - 1
    total = round(to_s / dt)
    frames, steps = [], []
    for i in range(total + 1):
        w = min(1.0, max(0.0, (i - (last - k)) / k))
        w = w * w * (3.0 - 2.0 * w)
        q = pose(s + i - last)
        frames.append(fa[i] if w <= 0.0 else q if w >= 1.0 else [type(x).lerp(x, y, w) for x, y in zip(fa[i], q)])
        if i:
            v = vb[min(int((s + i - 1 - last) % n), m - 1)]
            steps.append(v if w >= 1.0 else (1.0 - w) * va[i - 1] + w * v)
    rm = np.vstack([ra[0], ra[0] + np.cumsum(np.array(steps), axis=0)])
    jump = [max(quat_angle(x.rotation, y.rotation) for x, y in zip(p, q)) for p, q in zip(frames, frames[1:])]
    names = [str(t.trackName) for t in a.hkx_animation.annotationTracks] if a.hkx_animation.annotationTracks else []
    out = d.AnimationHKX.from_minimal_data_interleaved(
        frames, ta, root_motion_array=rm.astype(np.float32), original_skeleton_name=str(a.hkx_binding.originalSkeletonName),
        frame_rate=1.0 / dt, track_names=names if len(names) == len(ta) else ())
    (out.to_spline_hkx() if a.is_spline else out).write(dst)
    back = d.AnimationHKX.from_path(dst).animation_container
    bi = (back.to_interleaved_container() if back.is_spline else back).interleaved_data
    err = max(quat_angle(x.rotation, y.rotation) for p, q in zip(frames, bi) for x, y in zip(p, q))
    sp = np.linalg.norm(np.diff(np.array(back.get_reference_frame_samples())[:, :3], axis=0), axis=1) / dt
    mean = min(cost) / ((k + 1) * len(ta))
    return (f"{last * dt:.3f} -> {float(back.hkx_animation.duration):.3f} s from loop frame {s:.2f} of {n:.2f}; pose difference mean {mean:.1f} deg "
            f"(worst phase {max(cost) / ((k + 1) * len(ta)):.1f}); largest bone step per frame: landing {max(jump[:last - k]):.1f}, "
            f"crossfade {max(jump[last - k:last]):.1f}, loop {max(jump[last:]):.1f} deg; re-encoding {err:.2f} deg; "
            f"speed m/s {' '.join(f'{x:.1f}' for x in sp)}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chr", type=Path, default=MAIN_CHR)
    ap.add_argument("--to", type=float, default=1.0, help="length of the landing (s): hand-over 0.45 + the longest blend 0.50, as 905")
    ap.add_argument("--below", type=float, default=0.9, help="extend only clips shorter than this (s)")
    ap.add_argument("--check", action="store_true", help="report only, write nothing")
    args = ap.parse_args(argv)
    sf = load_soulsformats()
    d = havok()
    tmp = Path(tempfile.mkdtemp(prefix="land_long_"))
    path = args.chr.resolve() / "c0000_a00_lo.anibnd.dcx"
    bnd = read_binder(sf.BND3, str(path))
    files = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}
    changed = 0
    for new_id, name in LOOPS.items():
        f = files.get(f"a00_{new_id:04d}.hkx")
        if f is None:
            raise SystemExit(f"a00_{new_id:04d}.hkx is not in {path.name}")
        src, dst = tmp / f"{new_id}.hkx", tmp / f"{new_id}_long.hkx"
        src.write_bytes(bytes(f.Bytes.ToArray()))
        dur = float(d.AnimationHKX.from_path(src).animation_container.hkx_animation.duration)
        if dur >= args.below:
            print(f"{new_id}: {dur:.3f} s, left alone")
            continue
        print(f"{new_id} + {name}: {extend(d, src, REPO / name, dst, args.to)}", flush=True)
        f.Bytes = to_memory(net_bytes(dst.read_bytes()))
        changed += 1
    if changed and not args.check:
        write_binder(bnd, path)
        print(f"written: {path} ({changed} clips)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
