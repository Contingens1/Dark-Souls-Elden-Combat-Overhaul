"""
upper_root_upright.py - the ER run and sprint clips with DSR's convention for the Upper_Root bone.

In every DSR clip Upper_Root (parent of the spine, sibling of Lower_Root) stays upright and the trunk's lean is in Spine.
The ER clips carry the lean in Upper_Root (run ~20 deg, sprint ~45 deg). Alone they look the same, but DSR lays its upper
body clips (guard 0108 / 0519 / 0524, item, weapon change) over them from Spine up and keeps the Upper_Root of the run:
the lean was counted twice, so with the shield up the trunk leaned 72 deg instead of 36 in the sprint, 31 instead of 14
in the run (measured 2026-12-23, work/analizy/blok_sprint/mix.py).

Upper_Root gets the model-space rotation of the game's own clip (constant) and Spine gets the difference in
rotation and translation, so the clip's own pose does not change. The walk clips (0200-0313) are left as they are.
Reads the containers of the main mod, writes them back as Havok 2015 spline clips, re-reads every clip and compares the
model-space pose of all bones and the root motion. A clip that is already upright is skipped, so it can be run again.

Usage: python tools/upper_root_upright.py [--dry-run] [--chr DIR]
"""
from __future__ import annotations

import argparse
import re
import sys
import tempfile
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boss_anim_port import frames_to_arrays, parents_of, ref_arrays, to_model_space  # noqa: E402
from havokbridge import load_havok  # noqa: E402
from jump_crouch_master import fix_hk2016_hkx, frames_of, track_names  # noqa: E402
from sfbridge import load_soulsformats, read_binder, to_memory  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CHR = ROOT / "dist" / "mods" / "c0000_er_engine" / "files" / "chr"
GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\chr")  # read only
CLIPS = re.compile(r"a\d\d_(05[056][0-3]|0510|0760|0770)\.hkx")  # run (4 directions, 3 sets), sprint; not 0515-0536 (guard)
UPRIGHT_DEG = 0.5          # below this the clip counts as done
MAX_POS_M, MAX_ROT_DEG = 0.008, 0.8  # writing a clip back unchanged already gives 4.1 mm (toes) and 0.55 deg (fingers)


def hemisphere(q: np.ndarray) -> np.ndarray:
    """Quaternions without sign flips between frames, or the spline runs the long way round."""
    for i in range(1, len(q)):
        if np.dot(q[i - 1], q[i]) < 0:
            q[i] = -q[i]
    return q


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Move the trunk lean of the ER run / sprint clips from Upper_Root to Spine.")
    ap.add_argument("--chr", type=Path, default=CHR)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    chr_dir = args.chr.resolve()

    load_havok()
    fix_hk2016_hkx()
    from scipy.spatial.transform import Rotation as R
    from soulstruct.havok.fromsoft import darksouls1r as d
    from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3
    load_soulsformats()  # changes the working directory: every path here is absolute
    from SoulsFormats import BND3

    work = Path(tempfile.mkdtemp(prefix="upper_root_"))

    def clips_of(bnd):
        return {Path(str(f.Name)).name.lower(): f for f in bnd.Files}

    def container(data: bytes):
        p = work / "clip.hkx"
        p.write_bytes(data)
        return d.AnimationHKX.from_path(p).animation_container

    skel_file = clips_of(read_binder(BND3, str(chr_dir / "c0000.anibnd.dcx")))["skeleton.hkx"]
    (work / "skeleton.hkx").write_bytes(bytes(skel_file.Bytes.ToArray()))
    skel = d.SkeletonHKX.from_path(work / "skeleton.hkx").skeleton
    names, par, ref = [str(b.name) for b in skel.bones], parents_of(skel), ref_arrays(skel)
    ur, sp = names.index("Upper_Root"), names.index("Spine")
    if par[par[ur]] >= 0 or par[sp] != ur or [i for i in range(len(names)) if par[i] == ur] != [sp]:
        raise SystemExit("skeleton: expected Master > Upper_Root > Spine and nothing else under Upper_Root")

    def pose(c):
        tb = [int(i) for i in c.hkx_binding.transformTrackToBoneIndices]
        fr = frames_of(c)
        return tb, fr, *frames_to_arrays(fr, tb, len(names), ref)

    total = skipped = 0
    for path in sorted(chr_dir.glob("c0000_a*.anibnd.dcx")):
        bnd = read_binder(BND3, str(path))
        todo = {n: f for n, f in clips_of(bnd).items() if CLIPS.fullmatch(n)}
        if not todo:
            continue
        game = clips_of(read_binder(BND3, str(GAME / path.name)))
        changed, worst = 0, [0.0, 0.0, 0.0]
        for n, f in sorted(todo.items()):
            data = bytes(f.Bytes.ToArray())
            c = container(data)
            tb, frames, T, Q = pose(c)
            _, _, gT, gQ = pose(container(bytes(game[n].Bytes.ToArray())))
            gur = to_model_space(par, gT, gQ)[1][ur]  # model space: Master turns in the clips, Upper_Root takes it back
            if np.degrees((gur * gur[0].inv()).magnitude()).max() > UPRIGHT_DEG:
                raise SystemExit(f"{n}: Upper_Root is not steady in the game's own clip")
            old_ur = R.from_quat(Q[:, ur])
            new_ur = R.from_quat(Q[:, par[ur]]).inv() * gur[0]  # its parent is Master, the root
            if np.degrees((new_ur.inv() * old_ur).magnitude()).max() < UPRIGHT_DEG:
                skipped += 1
                continue
            fix = new_ur.inv() * old_ur
            spQ, spT = hemisphere((fix * R.from_quat(Q[:, sp])).as_quat()), fix.apply(T[:, sp])
            iu, isp = tb.index(ur), tb.index(sp)
            urQ = hemisphere(new_ur.as_quat())
            out = []
            for i, fr in enumerate(frames):
                row = list(fr)
                row[iu] = TRSTransform(fr[iu].translation, Quaternion(urQ[i]), fr[iu].scale)
                row[isp] = TRSTransform(Vector3(spT[i]), Quaternion(spQ[i]), fr[isp].scale)
                out.append(row)
            rm = np.array(c.get_reference_frame_samples(), dtype=np.float64)
            p = work / ("new_" + n)
            d.AnimationHKX.from_minimal_data_interleaved(
                out, tb, root_motion_array=rm.astype(np.float32), original_skeleton_name=c.hkx_binding.originalSkeletonName,
                track_names=track_names(c)).to_spline_hkx().write(p)
            new = p.read_bytes()

            cc = container(new)  # read back: same pose of every bone but Upper_Root, same length and root motion
            _, _, nT, nQ = pose(cc)
            crm = np.array(cc.get_reference_frame_samples(), dtype=np.float64)
            P0, R0 = to_model_space(par, T, Q)
            P1, R1 = to_model_space(par, nT, nQ)
            e = [float(np.linalg.norm(P1 - P0, axis=2).max()),
                 max(float(np.degrees((R0[b].inv() * R1[b]).magnitude()).max()) for b in range(len(names)) if b != ur),
                 float(np.abs(crm - rm).max()) if crm.shape == rm.shape else 9.0]
            dur = abs(float(cc.hkx_animation.duration) - float(c.hkx_animation.duration))
            if len(nQ) != len(Q) or e[0] > MAX_POS_M or e[1] > MAX_ROT_DEG or e[2] > 0.001 or dur > 1e-3:
                raise SystemExit(f"{n}: read-back check failed ({e[0] * 1000:.1f} mm, {e[1]:.2f} deg, root {e[2] * 1000:.2f} mm, "
                                 f"length {dur:.4f} s, frames {len(nQ)}/{len(Q)}); {path.name} not written")
            worst = [max(a, b) for a, b in zip(worst, e)]
            f.Bytes = to_memory(new)
            changed += 1
        print(f"{path.name}: {changed} of {len(todo)} clips changed; pose error max {worst[0] * 1000:.2f} mm, "
              f"{worst[1]:.3f} deg, root motion {worst[2] * 1000:.3f} mm", flush=True)
        total += changed
        if changed and not args.dry_run:
            tmp = path.with_name(path.name + ".tmp")
            bnd.Write(str(tmp))
            tmp.replace(path)
    print(f"{'would change' if args.dry_run else 'changed'} {total}, already upright {skipped}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
