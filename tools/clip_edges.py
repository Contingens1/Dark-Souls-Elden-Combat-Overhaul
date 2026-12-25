"""clip_edges.py - bends the first and / or last part of chosen clips of a DSR character into its own idle pose.

For attack clips taken from another game whose stance differs from the DSR character's (measure with
work/log_tools/ciaglosc.py: start / end distance from the idle; the original game has 0-1 cm). Without this the character
jumps between the poses at the beginning and at the end of such an attack. Hit windows and root motion are not touched, so
SECONDS must end before the first hit window opens and start after the last one closes.

  python tools/clip_edges.py c2230 IN.anibnd.dcx OUT.anibnd.dcx 3002:se 3003:se [--seconds 0.4]      (s = start, e = end)
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import numpy as np  # noqa: E402
from scipy.spatial.transform import Rotation as R  # noqa: E402


def slerp(q0, q1, w):
    """Per-frame rotation from q0 (one) to q1 (many) by w (0 = q0, 1 = q1)."""
    a = R.from_quat(np.repeat(q0[None], len(q1), axis=0))
    return (a * R.from_rotvec(w[:, None] * (a.inv() * R.from_quat(q1)).as_rotvec())).as_quat()


def main() -> int:
    a = sys.argv[1:]
    sec = float(a[a.index("--seconds") + 1]) if "--seconds" in a else 0.4
    if "--seconds" in a:
        del a[a.index("--seconds"):a.index("--seconds") + 2]
    chr_id, src, dst, want = a[0], Path(a[1]).resolve(), Path(a[2]).resolve(), dict(x.split(":") for x in a[3:])
    if "steamapps" in str(dst).lower():
        raise SystemExit("never into the game folder")
    from boss_anim_port import BP, frames_to_arrays, parents_of, ref_arrays
    from havokbridge import load_havok
    from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory
    load_havok()
    from soulstruct.havok.fromsoft import darksouls1r as d
    from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3
    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(src))
    files = {str(f.Name).replace("\\", "/").split("/")[-1].lower(): f for f in bnd.Files}
    DD = BP / f"dsr_{chr_id}" / "anibnd"
    sk = d.SkeletonHKX.from_path(next(p for p in DD.iterdir() if p.name.lower() == "skeleton.hkx")).skeleton
    names, ref = [b.name for b in sk.bones], ref_arrays(sk)
    parents_of(sk)
    tmp = Path(tempfile.mkdtemp())

    def load(i):
        n = f"a00_{int(i):04d}.hkx"
        (tmp / n).write_bytes(bytes(files[n].Bytes.ToArray()))
        c = d.AnimationHKX.from_path(tmp / n).animation_container
        ci = c.to_interleaved_container() if c.is_spline else c
        T, Q = frames_to_arrays(ci.interleaved_data, list(c.hkx_binding.transformTrackToBoneIndices), len(names), ref)
        return n, c, np.array(T), np.array(Q)

    _, _, T0, Q0 = load(0)
    for i, sides in want.items():
        n, c, T, Q = load(i)
        F, dur = len(T), float(c.hkx_animation.duration)
        t = np.linspace(0.0, dur, F)
        w = np.ones(F)
        if "s" in sides:
            w = np.minimum(w, np.clip(t / sec, 0.0, 1.0))
        if "e" in sides:
            w = np.minimum(w, np.clip((dur - t) / sec, 0.0, 1.0))
        w = w * w * (3 - 2 * w)
        for b in range(len(names)):
            Q[:, b] = slerp(Q0[0, b], Q[:, b], w)
            T[:, b] = T0[0, b] + w[:, None] * (T[:, b] - T0[0, b])
            flip = np.cumsum(np.einsum("ij,ij->i", Q[1:, b], Q[:-1, b]) < 0) % 2 == 1
            Q[1:, b][flip] *= -1.0
        try:
            rm = c.get_reference_frame_samples().astype(np.float32)
        except ValueError:
            rm = None
        fr = [[TRSTransform(Vector3(T[f, b]), Quaternion(Q[f, b]), Vector3.one()) for b in range(len(names))] for f in range(F)]
        out = tmp / ("out_" + n)
        d.AnimationHKX.from_minimal_data_interleaved(
            fr, list(range(len(names))), root_motion_array=rm, original_skeleton_name=c.hkx_binding.originalSkeletonName,
            track_names=names).to_spline_hkx().write(out)
        files[n].Bytes = to_memory(net_bytes(out.read_bytes()))
        print(f"{i}: {sides}, {F} frames, {dur:.2f} s")
    dst.parent.mkdir(parents=True, exist_ok=True)
    bnd.Write(str(dst))
    print(f"{dst}: {dst.stat().st_size} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
