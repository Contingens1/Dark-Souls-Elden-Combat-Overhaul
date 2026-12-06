"""Gwyn (c5370) transition 3029 (DS3 20005, sword into the ground): the sword turned in the hand as in DS3.

Player test 4 (2026-11-29): at the plunge the sword pointed up. DS3 turns the sword in the hand for this move: the
Soul of Cinder's sword bone R_Weapon001 (child of R_Hand) rotates ~100 deg into a reverse grip at 0.5-1.5 s and back
at 6.0-7.0 s (work/analizy/gwyn_phase2/ds3_weapon_bones.py; constant in every attack clip). tools/nr_boss_port.py maps bones
by name, and the DSR sword bone R_weapon has no namesake in DS3, so it stayed in the rest grip.

Only the turn is carried over, not the absolute grip (DS3's normal grip is 69 deg from its rest pose, DSR's sword
looks right at its rest pose): with H = hand rotation in model space and G = sword rotation in hand space,
  K = H_ds3(t)^-1 * H_dsr(t)          (constant: the port maps the hand with a fixed offset; checked per frame)
  G_dsr(t) = K^-1 * G_ds3(t) * G_ds3(0)^-1 * K * G_dsr(0)
so in model space the DSR sword turns exactly as the DS3 one does relative to its first frame (normal grip).
Idempotent (uses only frame 0 of R_weapon, where the turn is zero). Rerun after every port of 3029
(order: nr_boss_port.py --install --tag _p2, widen_hits.py, gwyn_phase2.py, this script).

Writes the anibnd of files_c5370_p2 in place.

  python tools/gwyn_sword_grip.py [--dry-run]
"""
from __future__ import annotations

import argparse
import gc
import json
import ntpath
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from boss_anim_port import frames_to_arrays, parents_of, ref_arrays, to_model_space  # noqa: E402
from havokbridge import load_havok  # noqa: E402
from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory  # noqa: E402

ANIBND = ROOT / "dist" / "mods" / "bossy_nightreign" / "files_c5370_p2" / "chr" / "c5370.anibnd.dcx"
DSR_SKEL_DIR = ROOT / "work" / "boss_port" / "dsr_c5370" / "anibnd"
DS3_DIR = ROOT / "work" / "boss_port" / "nr_ds3c5280" / "anibnd"
CLIP_DSR, CLIP_DS3 = "a00_3029.hkx", "a000_020005.hkx"
DSR_HAND, DSR_SWORD = "R Hand", "R_weapon"
DS3_HAND, DS3_SWORD = "R_Hand", "R_Weapon001"
TILT_DEG = 40.0                 # tip forward (Blender: 20 too little, 30 partial, 35-40 clears the skirt; player test 7: 35 still looked back)
TILT_MID_S = 1.75               # mid-hold frame that defines the tilt axis
PLUNGE_DEG, PLUNGE_ARC = 24.0, (3.2, 3.73)  # player 2026-12-06: start slightly forward, the tip comes toward him
                                           # during the drive (hands top ~3.2 s) so the plunge (3.73 s) is vertical
                                           # (the untilted blade leans ~23.6 deg back there); vertical afterwards
TILT_IN, TILT_OUT = (0.6, 1.0), (5.4, 6.0)  # ramps (s); kept through the plunge (~3.73 s, player test 7: it looked driven in backward), off before the turn back (6.0-7.0 s)


def smoothstep(a: float, b: float, t):
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def load_clip(cls, path, comp=None):
    a = cls.from_path(path, compendium=comp) if comp is not None else cls.from_path(path)
    c = a.animation_container
    return c, (c.to_interleaved_container() if c.is_spline else c)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--tilt", type=float, default=TILT_DEG, help="hold tilt, tip forward (deg); 0 = turn only")
    args = ap.parse_args(argv)

    load_havok()
    import ds3_havok_fix
    ds3_havok_fix.apply()
    from soulstruct.havok.core import HKX
    from soulstruct.havok.fromsoft import darksouls1r as d, darksouls3 as e
    from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3

    # DS3 source: hand in model space and sword in hand space
    cmap = json.loads((DS3_DIR / "compendium_map.json").read_text(encoding="utf-8"))
    cname = cmap.get(CLIP_DS3) or next(iter(sorted(set(v for v in cmap.values() if v))), "")
    comp = HKX.from_path(DS3_DIR / cname) if cname else None
    try:
        esk = e.SkeletonHKX.from_path(DS3_DIR / "skeleton.hkx", compendium=comp).skeleton
    except Exception:
        esk = e.SkeletonHKX.from_path(DS3_DIR / "skeleton.hkx").skeleton
    en, ep, eref = [b.name for b in esk.bones], parents_of(esk), ref_arrays(esk)
    ec, ei = load_clip(e.AnimationHKX, DS3_DIR / CLIP_DS3, comp)
    eT, eQ = frames_to_arrays(ei.interleaved_data, list(ec.hkx_binding.transformTrackToBoneIndices), len(en), eref)
    _, eRot = to_model_space(ep, eT, eQ)
    eh, es = en.index(DS3_HAND), en.index(DS3_SWORD)
    assert ep[es] == eh, "DS3 sword bone is not a child of the hand"
    Ge = R.from_quat(eQ[:, es])

    # DSR clip from the anibnd
    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(ANIBND))
    entry = next(f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == CLIP_DSR)
    dsk_path = next(p for p in DSR_SKEL_DIR.iterdir() if p.name.lower() == "skeleton.hkx")
    dsk = d.SkeletonHKX.from_path(dsk_path).skeleton
    dn, dp, dref = [b.name for b in dsk.bones], parents_of(dsk), ref_arrays(dsk)
    dh, ds = dn.index(DSR_HAND), dn.index(DSR_SWORD)
    assert dp[ds] == dh, "DSR sword bone is not a child of the hand"
    with tempfile.TemporaryDirectory() as td:
        src = Path(td) / CLIP_DSR
        src.write_bytes(bytes(entry.Bytes.ToArray()))
        dc, di = load_clip(d.AnimationHKX, src)
        tracks = list(dc.hkx_binding.transformTrackToBoneIndices)
        T, Q = frames_to_arrays(di.interleaved_data, tracks, len(dn), dref)
        F = T.shape[0]
        if F != eT.shape[0]:
            raise RuntimeError(f"frame counts differ: DSR {F}, DS3 {eT.shape[0]}")
        _, dRot = to_model_space(dp, T, Q)
        Kt = eRot[eh].inv() * dRot[dh]
        K = Kt[0]
        spread = float(np.degrees((K.inv() * Kt).magnitude()).max())
        Gd0 = R.from_quat(Q[0, ds])
        before = float(np.degrees((Gd0.inv() * R.from_quat(Q[:, ds])).magnitude()).max())
        Gd = K.inv() * Ge * Ge[0].inv() * K * Gd0
        turn = np.degrees((Gd0.inv() * Gd).magnitude())
        # blade direction in model space: the blade dummypolys 11 -> 12 run along -Z in the bind pose (flver)
        _, rRot = to_model_space(dp, dref[0][None], dref[1][None])
        blade_local = rRot[ds][0].inv().apply([0.0, 0.0, -1.0])
        # Hold tilt (player test 5, 2026-12-06): while he holds the reversed sword before the plunge (~0.7-2.8 s)
        # the blade leans ~22 deg back toward his legs and sits in the skirt (Blender check,
        # work/blender/gwyn_3029_skirt/reports/skirt.md). Tip forward by args.tilt deg in model space, about the
        # axis that turns the mid-hold blade toward straight down (Havok model space is Y-up), so 35 deg ends
        # ~13 deg forward of vertical. Weight 0 at the plunge (3.73 s), so the plunge stays as it was.
        kmid = int(round(TILT_MID_S * 30))
        bmid = (dRot[dh][kmid] * Gd[kmid]).apply(blade_local)
        axis = np.cross(bmid, [0.0, -1.0, 0.0])
        axis /= np.linalg.norm(axis)
        tt = np.arange(F) / 30.0
        w = np.minimum(smoothstep(TILT_IN[0], TILT_IN[1], tt), 1.0 - smoothstep(TILT_OUT[0], TILT_OUT[1], tt))
        deg = args.tilt + (PLUNGE_DEG - args.tilt) * smoothstep(PLUNGE_ARC[0], PLUNGE_ARC[1], tt)
        Rt = R.from_rotvec(np.outer(w * np.radians(deg), axis))
        Gd = dRot[dh].inv() * Rt * dRot[dh] * Gd
        hback = np.array([bmid[0], 0.0, bmid[2]])
        hback /= np.linalg.norm(hback)
        print(f"hold tilt {args.tilt:.0f} deg, ramps {TILT_IN} / {TILT_OUT} s; lean = deg from straight down, "
              f"+ back toward the legs, - forward")
        for k in list(range(0, F, 15)):
            if not 0.5 <= k / 30 <= 4.0:
                continue
            for tag, g in (("before", Rt[k].inv() * dRot[dh][k] * Gd[k]), ("now", dRot[dh][k] * Gd[k])):
                b = g.apply(blade_local)
                lean = np.degrees(np.arctan2(float(np.dot(b, hback)), -b[1]))
                print(f"  t={k / 30:4.2f} s w={w[k]:.2f} {tag:6s} lean {lean:+6.1f} deg, up-component {b[1]:+.2f}")
        print(f"{CLIP_DSR}: {F} frames; hand offset DS3->DSR constant within {spread:.2f} deg; "
              f"{DSR_SWORD} turn in the hand before: max {before:.1f} deg, now: max {turn.max():.1f} deg "
              f"(at {np.argmax(turn) / 30:.2f} s)")
        if spread > 3.0:  # a plain port: 0.5 deg; after this script's own spline pass 1.0 deg
            raise RuntimeError("hand offset is not constant - the clip is not a plain port of " + CLIP_DS3)
        for k in list(range(0, F, 30)) + [int(round(3.73 * 30))]:
            old = (dRot[dh][k] * Gd0).apply(blade_local)
            new = (dRot[dh][k] * Gd[k]).apply(blade_local)
            print(f"  t={k / 30:4.2f} s turn {turn[k]:6.1f} deg; blade up-component before {old[1]:+.2f}, now {new[1]:+.2f}")
        if args.dry_run:
            bnd.Dispose()
            return 0
        Q[:, ds] = Gd.as_quat()
        for f in range(1, F):  # sign continuity
            if np.dot(Q[f, ds], Q[f - 1, ds]) < 0:
                Q[f, ds] *= -1.0
        # every bone of the clip as it was (all bones are tracks in a port), only the sword rotation changed
        B = len(dn)
        frames = [[TRSTransform(Vector3(T[f, b]), Quaternion(Q[f, b]), Vector3.one()) for b in range(B)]
                  for f in range(F)]
        rm = dc.get_reference_frame_samples().astype(np.float32) if dc.hkx_animation.extractedMotion else None
        anim = d.AnimationHKX.from_minimal_data_interleaved(
            frames, list(range(B)), root_motion_array=rm,
            original_skeleton_name=dc.hkx_binding.originalSkeletonName, track_names=dn).to_spline_hkx()
        out = Path(td) / ("new_" + CLIP_DSR)
        anim.write(out)
        entry.Bytes = to_memory(net_bytes(out.read_bytes()))
    tmp = ANIBND.with_name(ANIBND.name + ".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    gc.collect()
    tmp.replace(ANIBND)
    print(f"written {ANIBND} ({ANIBND.stat().st_size} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
