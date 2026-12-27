"""Centipede Demon: the straight-up jump (a00_3009) stays under the ceiling and in the picture.

In the game's own clip his hips rise to 26.4 m (2.8 m when he stands), above the arena's ceiling (about 19-23 m), in the Nightreign clip too.
Only the height of the flight changes: the distance between his lowest bone and the ground is multiplied by one number, so that the hips peak at
--peak metres. Times, poses, the landing hit (4.50 s) and the way he stands before and after stay the same. The peak is picked by us, not a source value.

  python tools/centipede_jump.py --in c5200.anibnd.dcx --out c5200.anibnd.dcx [--peak 12]
Run on the original height only: a clip already lower than the peak stays as it is."""
import argparse, logging, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
CLIP, BONES_FROM = "a00_3009.hkx", "c5200"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="src", type=Path, required=True); ap.add_argument("--out", dest="dst", type=Path, required=True); ap.add_argument("--peak", type=float, default=12.0)
    a = ap.parse_args(); src, dst = a.src.resolve(), a.dst.resolve()
    from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory
    from boss_anim_port import frames_to_arrays, parents_of, ref_arrays, to_model_space
    from havokbridge import load_havok
    sf = load_soulsformats(); load_havok(); logging.disable(logging.INFO)
    from soulstruct.havok.fromsoft import darksouls1r as d
    from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3
    b = read_binder(sf.BND3, str(src)); by = {str(f.Name).replace("\\", "/").rsplit("/", 1)[-1].lower(): f for f in b.Files}
    sk = d.SkeletonHKX.from_bytes(bytes(by["skeleton.hkx"].Bytes.ToArray())).skeleton; names = [x.name for x in sk.bones]; par = parents_of(sk); ref = ref_arrays(sk)
    old = d.AnimationHKX.from_bytes(bytes(by[CLIP].Bytes.ToArray())); c = old.animation_container; tr = list(c.hkx_binding.transformTrackToBoneIndices)
    ci = c.to_interleaved_container() if c.is_spline else c; T, Q = frames_to_arrays(ci.interleaved_data, tr, len(names), ref); P, _ = to_model_space(par, T, Q); hip = next(i for i, n in enumerate(names) if "pelvis" in n.lower())
    if P[:, hip, 1].max() <= a.peak + .01:
        print(f"{CLIP}: hips peak at {P[:, hip, 1].max():.2f} m already, unchanged"); dst.parent.mkdir(parents=True, exist_ok=True); dst.write_bytes(src.read_bytes()); return
    low = P[:, :, 1].min(1); ground = float(np.median(low[:30])); air = np.maximum(0, low - ground - .3)   # 0 while something still touches the ground
    air[:int(1.5 * 30)] = 0; air[int(4.7 * 30):] = 0; w = np.array([1, 2, 3, 2, 1]) / 9; air = np.minimum(air, np.convolve(np.pad(air, 2, "edge"), w, "valid"))
    top = int(P[:, hip, 1].argmax()); cut = (P[top, hip, 1] - a.peak) / air[top]; assert 0 < cut < 1; down = air * cut
    roots = [i for i, p in enumerate(par) if p < 0]; high = [i for i in roots if P[top, i, 1] > 5]; assert high and all(np.abs(T[:, i, 1] - P[:, i, 1]).max() < 1e-4 for i in high)
    still = [names[i] for i in range(len(names)) if P[top, i, 1] < 5]; print("root bones moved:", [names[i] for i in high], "| bones that stay on the ground:", still)
    for i in high:
        T[:, i, 1] -= down
    fr = [[TRSTransform(Vector3(T[f, i]), Quaternion(Q[f, i]), Vector3(tuple(ci.interleaved_data[f][k].scale))) for k, i in enumerate(tr)] for f in range(len(T))]
    try:
        rm = c.get_reference_frame_samples()
    except ValueError:
        rm = None
    new = d.AnimationHKX.from_minimal_data_interleaved(fr, tr, root_motion_array=None if rm is None else rm.astype(np.float32), original_skeleton_name=c.hkx_binding.originalSkeletonName, track_names=[names[i] for i in tr])
    raw = bytes(new.to_spline_hkx()); q = d.AnimationHKX.from_bytes(raw).animation_container; qi = q.to_interleaved_container(); T2, Q2 = frames_to_arrays(qi.interleaved_data, list(q.hkx_binding.transformTrackToBoneIndices), len(names), ref); P2, _ = to_model_space(par, T2, Q2)
    want = P - down[:, None, None] * np.array([0, 1, 0]) * np.isin(np.arange(len(names)), [i for i in range(len(names)) if names[i] not in still])[None, :, None]
    err = np.linalg.norm(P2 - want, axis=2).max(); assert len(P2) == len(P) and abs(float(q.hkx_animation.duration) - float(c.hkx_animation.duration)) < .01 and err < .12, f"readback {err:.3f} m"
    f = by[CLIP]; f.Bytes = to_memory(net_bytes(raw))
    dst.parent.mkdir(parents=True, exist_ok=True); b.Write(str(dst)); r = {str(x.Name): bytes(x.Bytes.ToArray()) for x in read_binder(sf.BND3, str(dst)).Files}; o = {str(x.Name): bytes(x.Bytes.ToArray()) for x in read_binder(sf.BND3, str(src)).Files}
    assert list(r) == list(o) and [k for k in r if r[k] != o[k]] == [str(f.Name)], "another file changed"
    print(f"{CLIP}: hips {P[:, hip, 1].max():.1f} -> {P2[:, hip, 1].max():.1f} m, highest bone {P[:, :, 1].max():.1f} -> {P2[:, :, 1].max():.1f} m, lowest {P2[:, :, 1].min():.2f} (was {P[:, :, 1].min():.2f}), largest readback error {err * 1000:.1f} mm")


if __name__ == "__main__":
    main()
