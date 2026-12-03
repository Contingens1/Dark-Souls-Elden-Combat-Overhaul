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


def load_clip(cls, path, comp=None):
    a = cls.from_path(path, compendium=comp) if comp is not None else cls.from_path(path)
    c = a.animation_container
    return c, (c.to_interleaved_container() if c.is_spline else c)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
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
        print(f"{CLIP_DSR}: {F} frames; hand offset DS3->DSR constant within {spread:.2f} deg; "
              f"{DSR_SWORD} turn in the hand before: max {before:.1f} deg, now: max {turn.max():.1f} deg "
              f"(at {np.argmax(turn) / 30:.2f} s)")
        if spread > 3.0:  # a plain port: 0.5 deg; after this script's own spline pass 1.0 deg
            raise RuntimeError("hand offset is not constant - the clip is not a plain port of " + CLIP_DS3)
        # blade direction in model space: the blade dummypolys 11 -> 12 run along -Z in the bind pose (flver)
        _, rRot = to_model_space(dp, dref[0][None], dref[1][None])
        blade_local = rRot[ds][0].inv().apply([0.0, 0.0, -1.0])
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
