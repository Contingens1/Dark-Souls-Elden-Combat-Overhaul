"""whip_jump_clips.py [--out DIR] [--no-landing MODEL,...] : the whips' own clips for the ported Elden Ring jump attacks.

Whip models carry animations of their own, named by the player's attack id. The ported jump attacks have ids of their own (433700 ...), so the whip stayed coiled
through the whole attack (DZIENNIK W-130). This converts ER's whip clips (wp_a_1200, group 43) to the ten-bone whip of DSR and adds them to the four whip models.
Source clips: tools/er_extract.py /parts/wp_a_1200.partsbnd.dcx (game data, local only). Output: parts/wp_a_*.partsbnd.dcx under DIR.

Size: the whole ER curve times SCALE = reach of the standing light attack in DSR / in ER (1.92 m / 3.31 m, clips a43_3000 and a043_030000), so the jump attack
reaches further than the standing one by the same factor as in ER. ER stretches the whip by moving the bones apart, and so does this."""
import sys; from pathlib import Path
import numpy as np; from scipy.spatial.transform import Rotation as Ro, Slerp
sys.path.insert(0, str(Path(__file__).resolve().parent))
from boss_anim_port import frames_to_arrays, parents_of, ref_arrays, to_model_space
from havokbridge import load_havok
from sfbridge import load_soulsformats, read_binder, to_memory

ROOT = Path(__file__).resolve().parents[1]
SCALE = 1.92 / 3.31
MODELS = ("1200", "1201", "1210", "2021")  # Whip, Notched Whip, Guardian Tail, the DLC whip
# new DSR clip <- ER clip (the same pairs as in add_jump_attacks.py: swing, landing after a hit, landing without one)
CLIPS = {3700: 31030, 3701: 31070, 3702: 31070, 3710: 31230, 3711: 31270, 3712: 31270, 4700: 33030, 4701: 33070, 4702: 33070, 4710: 33230, 4711: 33270, 4712: 33270}
HIDDEN = .12  # m of drawn-out whip: below that ER shows only the coil
GAME = next((p for p in map(Path, (r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED", r"C:\Program Files (x86)\Steam\steamapps\common\DARK SOULS REMASTERED")) if (p / "parts").exists()), None)


def anibnd(sf, cls, path):
    outer = read_binder(cls, str(path)); f = next(x for x in outer.Files if str(x.Name).lower().endswith(".anibnd"))
    tmp = ROOT / "work/scratch/whip"; tmp.mkdir(parents=True, exist_ok=True); t = tmp / f"{Path(path).name}.{cls.__name__}.anibnd"; t.write_bytes(bytes(f.Bytes.ToArray()))
    return outer, f, read_binder(cls, str(t))


def er_curves():
    """{ER clip: (points F x 25 x 3 from the start of the chain, rotations [25] of F, coil scale F, drawn-out length F)}"""
    from soulstruct.havok.core import HKX; from soulstruct.havok.fromsoft import eldenring as e
    sf = load_soulsformats(); _, _, b = anibnd(sf, sf.BND4, ROOT / "work/er_pliki/parts/wp_a_1200.partsbnd.dcx")
    raw = {str(x.Name).split("\\")[-1].lower(): bytes(x.Bytes.ToArray()) for x in b.Files}; comp = lambda: HKX.from_bytes(raw["wp_a_1200.compendium"])
    sk = e.SkeletonHKX.from_bytes(raw["skeleton.hkx"], compendium=comp()).skeleton; N = [x.name for x in sk.bones]; chain = [N.index(f"Born{k:02d}") for k in range(25)]; out = {}
    for c in sorted(set(CLIPS.values())):
        a = e.AnimationHKX.from_bytes(raw[f"a043_{c:06d}.hkx"], compendium=comp()).animation_container; i = a.to_interleaved_container() if a.is_spline else a; tr = list(a.hkx_binding.transformTrackToBoneIndices); fr = i.interleaved_data
        P, rot = to_model_space(parents_of(sk), *frames_to_arrays(fr, tr, len(N), ref_arrays(sk))); Q = P[:, chain] - P[:, chain[:1]]; mk = tr.index(N.index("bone_makituki"))
        out[c] = (Q * SCALE, [rot[k] for k in chain], np.array([fr[f][mk].scale[0] for f in range(len(fr))]), np.linalg.norm(np.diff(Q, axis=1), axis=2).sum(1))
    return out


def convert(sk, curve):
    """tracks of the DSR whip: T, Q (local), S (uniform scale), F x 12"""
    P, rot, coil, length = curve; names = [b.name for b in sk.bones]; par = parents_of(sk); F = len(P); B = len(names); bones = [names.index(f"bone{k:02d}") for k in range(1, 11)]
    u = np.linspace(0, 24, 10); lo = np.minimum(u.astype(int), 23); w = u - lo; pts = P[:, lo] * (1 - w)[None, :, None] + P[:, lo + 1] * w[None, :, None]
    M = Ro.from_matrix(np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float))  # DSR draws a segment along -Y, ER along +X
    Rm = []
    for j in range(10):
        r = Ro.from_quat(np.array([Slerp([0, 1], Ro.concatenate([rot[lo[j]][f], rot[lo[j] + 1][f]]))(w[j]).as_quat() for f in range(F)])) * M
        if j < 9:  # aim exactly at the next bone, smallest turn
            d = pts[:, j + 1] - pts[:, j]; n = np.linalg.norm(d, axis=1, keepdims=True); d = np.where(n > 1e-4, d / np.maximum(n, 1e-9), r.apply([0, -1, 0])); y = r.apply([0, -1, 0]); ax = np.cross(y, d); s = np.linalg.norm(ax, axis=1); c = (y * d).sum(1)
            ang = np.arctan2(s, c); ok = s > 1e-6; r = Ro.from_rotvec(np.where(ok[:, None], ax / np.maximum(s, 1e-9)[:, None] * ang[:, None], 0)) * r
        Rm.append(r)
    ref = ref_arrays(sk); T = np.repeat(ref[0][None], F, 0).copy(); Q = np.repeat(ref[1][None], F, 0).copy(); S = np.ones((F, B)); shown = length > HIDDEN
    for j, b in enumerate(bones):
        assert names[par[b]] == ("master" if j == 0 else f"bone{j:02d}"); T[:, b] = pts[:, 0] if j == 0 else Rm[j - 1].inv().apply(pts[:, j] - pts[:, j - 1]); Q[:, b] = (Rm[j] if j == 0 else Rm[j - 1].inv() * Rm[j]).as_quat()
        T[~shown, b] = 0
        for f in range(1, F): Q[f, b] *= -1 if np.dot(Q[f, b], Q[f - 1, b]) < 0 else 1
    S[:, bones[0]] = shown; S[:, names.index("bone_makituki")] = np.where(coil < .02, 0, coil); return T, Q, S


def build(out: Path, no_landing=()):
    load_havok(); from soulstruct.havok.fromsoft import darksouls1r as d; from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3
    sf = load_soulsformats(); curves = er_curves(); made = {}
    for m in MODELS:
        outer, inner, b = anibnd(sf, sf.BND3, GAME / f"parts/wp_a_{m}.partsbnd.dcx"); files = {int(x.ID): x for x in b.Files}; sk = d.SkeletonHKX.from_bytes(bytes(files[1000000].Bytes.ToArray())).skeleton
        tpl = d.AnimationHKX.from_bytes(bytes(files[433000].Bytes.ToArray())).animation_container; names = [x.name for x in sk.bones]; assert len(names) == 12 and 433700 not in files, (m, names)
        for c, src in CLIPS.items():
            if m in no_landing and c % 10: continue  # 3701 / 3702 ...: the swing clip has the same clock and ends coiled, so it can simply run on
            key = (c, tuple(names)); T, Q, S = convert(sk, curves[src]); F = len(T)
            if (src, tuple(names)) not in made:
                fr = [[TRSTransform(Vector3(T[f, k]), Quaternion(Q[f, k]), Vector3((S[f, k],) * 3)) for k in range(12)] for f in range(F)]
                h = d.AnimationHKX.from_minimal_data_interleaved(fr, list(range(12)), root_motion_array=None, original_skeleton_name=tpl.hkx_binding.originalSkeletonName, track_names=names).to_spline_hkx(); o = ROOT / f"work/scratch/whip/{m}_{src}.hkx"; h.write(o); made[(src, tuple(names))] = o.read_bytes()
                chk = d.AnimationHKX.from_bytes(bytes(made[(src, tuple(names))])).animation_container; ci = chk.to_interleaved_container(); cs = np.array([[t.scale[0] for t in q] for q in ci.interleaved_data]); ct = np.array([[list(t.translation) for t in q] for q in ci.interleaved_data])
                print(f"{m} {src}: {F} frames, {float(chk.hkx_animation.duration):.2f} s, reach {np.linalg.norm(curves[src][0][:, -1], axis=1).max():.2f} m; after compression: translation off by max {np.abs(ct - T).max() * 1000:.1f} mm, scale by {np.abs(cs - S).max():.3f}")
            n = sf.BinderFile(files[433000].Flags, 430000 + c, str(files[433000].Name).replace("a43_3000", f"a43_{c}"), to_memory(__import__("System").Array[__import__("System").Byte](bytes(made[(src, tuple(names))])))); b.Files.Add(n)
        L = sorted(b.Files, key=lambda x: int(x.ID)); b.Files.Clear(); [b.Files.Add(x) for x in L]; inner.Bytes = to_memory(b.Write()); o = out / f"parts/wp_a_{m}.partsbnd.dcx"; o.parent.mkdir(parents=True, exist_ok=True); outer.Write(str(o)); print(o.name, len(L), "clips", o.stat().st_size, "B")


if __name__ == "__main__":
    a = sys.argv[1:]; build((Path(a[a.index("--out") + 1]) if "--out" in a else ROOT / "work/whip_jump").resolve(), a[a.index("--no-landing") + 1].split(",") if "--no-landing" in a else ())
