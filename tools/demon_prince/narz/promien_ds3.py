"""promien_ds3.py - reads the ORIGINAL DS3 files of c5020: root motion of the back leap 3025 and the laser clips 3014 / 3015, their bullet events (TAE type 2), and where the ray of the mouth dummy meets the floor.
Distances in metres in front of the demon's position at the start of the clip (forward = the direction it faces)."""
import contextlib, io, struct, sys; from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path.insert(0, str(R / "work/demon_prince/scripts"))
import step3_build_c5020_binders as s3; from sfbridge import read_file
def rot(q): return s3._quat_to_rotmat(s3.Quaternion(np.asarray(q, float)))
sf = s3.load_soulsformats(); b = s3.read_binder(sf.BND4, str(R / "work/ds3/chr/c5020.anibnd.dcx")); F = {str(f.Name).replace("\\", "/").split("/")[-1].lower(): bytes(f.Bytes.ToArray()) for f in b.Files}
skel = s3.DS3Skel.from_bytes(next(v for k, v in F.items() if "skeleton" in k)).skeleton; names = [x.name for x in skel.bones]; par = [int(x.parent_index) for x in skel.bones] if hasattr(skel.bones[0], "parent_index") else [names.index(x.parent.name) if x.parent is not None else -1 for x in skel.bones]; ref = s3.ref_arrays(skel)
c = s3.read_binder(sf.BND4, str(R / "work/ds3/chr/c5020.chrbnd.dcx")); fl = read_file(sf.FLVER2, next(f for f in c.Files if str(f.Name).lower().endswith(".flver")).Bytes)
bones = list(getattr(fl, "Nodes", None) or fl.Bones); D = [d for d in fl.Dummies if int(d.ReferenceID) == 10]
for d in D: print("dummy 10: attach", str(bones[int(d.AttachBoneIndex)].Name), "parent", str(bones[int(d.ParentBoneIndex)].Name) if int(d.ParentBoneIndex) >= 0 else None, "pos", [round(float(v), 3) for v in (d.Position.X, d.Position.Y, d.Position.Z)], "fwd", [round(float(v), 3) for v in (d.Forward.X, d.Forward.Y, d.Forward.Z)])
def clip(n):
    a = s3.DS3Anim.from_bytes(F[f"a000_{n:06d}.hkx"]); ec = a.animation_container
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): e = ec.to_interleaved_container() if ec.is_spline else ec
    T, Q = s3.frames_to_arrays(e.interleaved_data, list(ec.hkx_binding.transformTrackToBoneIndices), len(names), ref); erm = ec.get_reference_frame_samples() if ec.hkx_animation.extractedMotion is not None else None
    return T, Q, float(ec.hkx_animation.duration), erm
def world(T, Q, f, bone):
    m, p = np.eye(3), np.zeros(3); chain = []
    while bone >= 0: chain.append(bone); bone = par[bone]
    for i in reversed(chain): p = p + m @ T[f, i]; m = m @ rot(Q[f, i])
    return m, p
if __name__ == "__main__":
    for n in (3025, 3014, 3015):
        T, Q, dur, erm = clip(n); print(f"--- {n}: {dur:.2f} s, root motion at the end", None if erm is None else [round(float(v), 2) for v in erm[-1]])
        if n == 3025: continue
        d = D[0]; ab = names.index(str(bones[int(d.AttachBoneIndex)].Name)); out = []
        # the dummy is stored in the space of its parent node (a root node, printed below); bring it into the space of the Head bone with the bind pose
        m0, p0 = world(ref[0][None], ref[1][None], 0, ab); q = np.array([d.Position.X, d.Position.Y, d.Position.Z], float); g = np.array([d.Forward.X, d.Forward.Y, d.Forward.Z], float); pos, fwd = m0.T @ (q - p0), m0.T @ (g / np.linalg.norm(g))
        pn = bones[int(d.ParentBoneIndex)]; n == 3014 and print("parent node: translation", [round(float(v), 3) for v in (pn.Position.X, pn.Position.Y, pn.Position.Z)], "rotation", [round(float(v), 3) for v in (pn.Rotation.X, pn.Rotation.Y, pn.Rotation.Z)], "| Head in the bind pose at", p0.round(2), "| dummy in head space", pos.round(2), fwd.round(2))
        for t in np.arange(0, dur, .25):
            f = min(T.shape[0] - 1, int(t / dur * (T.shape[0] - 1))); m, p = world(T, Q, f, ab); w, v = p + m @ pos, m @ fwd; e = np.zeros(4) if erm is None else erm[min(len(erm) - 1, int(t / dur * (len(erm) - 1)))]
            k = -w[1] / v[1] if v[1] < -1e-3 else None; hit = None if k is None else w + k * v
            out.append(f"{t:.2f}s h{w[1]:.1f} " + ("up" if k is None else f"floor at {np.hypot(hit[0], hit[2]):.0f} m (x{hit[0]:.0f} z{hit[2]:.0f})"))
        print(" | ".join(out))
