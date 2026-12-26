"""build_model.py --out DIR [--scale 1.0] [--shift 0.0] [--blade whole|broken] : Elden Ring's Axe of Godfrey (wp_a_0755) as a player weapon of Dark Souls Remastered.

Writes DIR/parts/wp_a_0755.partsbnd.dcx (model id 755 is free in DSR). The container, material flags, bone names and vertex layout come from
the Black Knight Greataxe (WP_A_0507), whose size is almost the same (2.17 m against 2.25 m). Source: tools/er_extract.py
/parts/wp_a_0755.partsbnd.dcx (game data, local only). Both games point the head of an axe to -Y with the hand at the origin.

--scale is uniform (the shape stays the original one), --shift moves the axe along its shaft in metres after scaling (+ = towards the pommel).
--blade broken = Elden Ring's player weapon (the back blade is broken off), whole (default) = both blades, as the boss c4720 carries it: his "#00#Axe" and
"#02#Unbroken blade" meshes (nuxe\\chr\\c4720.chrbnd.dcx) moved onto the weapon model (same axe, 2.3186 times bigger; median distance of the fit 0.2 mm).
Materials: P_Metal[DSB]_Edge (alpha test for the fur strips). Gloss map as in tools/grafika/port_gloss_maps.py: R roughness = 255 - blue of
the ER normal map, G metal = the ER metal map, B reflectance of non-metals = 10 (median of the stock maps), A 255 = no glow."""
import argparse, struct, sys
from copy import deepcopy
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "tools" / "grafika"), str(R / "tools")]
from PIL import Image
from dsr_textures import arr, head, write_dds
from soulstruct.containers import Binder, TPF
from soulstruct.flver import FLVER
from soulstruct.utilities.maths import Vector3

GAME = next(p for p in map(Path, (r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED", r"C:\Program Files (x86)\Steam\steamapps\common\DARK SOULS REMASTERED")) if (p / "parts").exists())
SRC = R / "work/er_pliki/parts/wp_a_0755.partsbnd.dcx"
DONOR = GAME / "parts/WP_A_0507.partsbnd.dcx"
MODEL, NAME = 755, "WP_A_0755"
B_STOCK = 10
# Hit points of the DSR axes: 100 / 130 = head capsule (radius 0.4-0.5 in AtkParam), 130 / 120 = shaft, 110 = middle of the shaft.
# Positions on the unscaled ER model (x: the blade is on -x). 100 is the middle of the blade, as on the DSR axes.
HIT = {100: (-.263, -1.101, 0.), 130: (0., -.795, 0.), 110: (0., -.30, 0.), 120: (0., .047, -.006)}
HIT_WHOLE = {**HIT, 100: (0., -1.13, 0.), 130: (0., -.74, 0.)}
BOSS = R.parent / "nuxe/chr/c4720.chrbnd.dcx"
BOSS_K, BOSS_Q, BOSS_T = .4312894703671214, np.array([[-.99999, -.00319, 0.], [0., -.00008, 1.], [-.00319, .99999, .00008]]), np.array([.54587, .29614, -.88501])
FWD, UP = (0., -.18, 0.), (0., 0., -.08)


def flver_of(b):
    e = next(x for x in b.entries if x.name.lower().endswith(".flver")); return e, FLVER.from_bytes(e.data)


def sfx_points(P, faces, n=16):
    """n points spread over the head (enchantment effects use every dummy with id 206): farthest-point sampling on the head's vertices."""
    H = P[P[:, 1] < -.62]; pick = [H[np.argmin(H[:, 0])]]
    while len(pick) < n: pick.append(H[np.argmax(np.min([np.linalg.norm(H - q, axis=1) for q in pick], axis=0))])
    out = np.array(pick); out[:, :2] = out[:, :2] * .9 + H.mean(0)[:2] * .1; out[:, 2] = .003; return out


def source(blade: str):
    """(vertex fields, [(face set flags, vertex indices)]) of the unscaled axe."""
    if blade == "broken":
        _, S = flver_of(Binder.from_path(SRC)); m = S.meshes[0]; a = m.vertex_arrays[0].array
        return {k: np.array(a[k]) for k in ("position", "normal", "tangent_0", "uv_0")}, [(s.flags, np.array(s.vertex_indices)) for s in m.face_sets]
    _, S = flver_of(Binder.from_path(BOSS)); part = [next(m for m in S.meshes if m.material.name == n) for n in ("#00#Axe", "#02#Unbroken blade")]; A = [m.vertex_arrays[0].array for m in part]; n0 = len(A[0])
    a = {k: np.concatenate([x[k] for x in A]).astype(float) for k in ("position", "normal", "tangent_0", "uv_0")}
    a["position"] = BOSS_K * a["position"] @ BOSS_Q.T + BOSS_T; a["normal"] = a["normal"] @ BOSS_Q.T; a["tangent_0"][:, :3] = a["tangent_0"][:, :3] @ BOSS_Q.T
    return a, [(s.flags, np.concatenate([np.array(s.vertex_indices), np.array(q.vertex_indices) + n0])) for s, q in zip(*(m.face_sets for m in part))]


def build(out: Path, scale: float, shift: float, blade: str = "whole"):
    a, faces = source(blade); HP = HIT if blade == "broken" else HIT_WHOLE; b = Binder.from_path(DONOR); fe, F = flver_of(b); te = next(x for x in b.entries if x.name.lower().endswith(".tpf"))
    mesh = F.meshes[0]; F.meshes[:] = [mesh]
    # vertices in the donor's layout
    va = mesh.vertex_arrays[0]; v = np.zeros(len(a["position"]), va.array.dtype); P = a["position"] * scale; P[:, 1] += shift
    v["position"] = P; v["normal"] = a["normal"]; v["normal_w"] = 127; v["tangent_0"] = a["tangent_0"]; v["color_0"] = 1.; v["uv_0"] = a["uv_0"]; va.array = v
    t = deepcopy(mesh.face_sets); mesh.face_sets[:] = []
    for (flags, idx), d in zip(faces, t):
        assert flags == d.flags; d.is_triangle_strip = False; d.use_backface_culling = False; d.vertex_indices = idx.astype(d.vertex_indices.dtype); mesh.face_sets.append(d)
    m = mesh.material; m.name = NAME; assert m.mat_def_path.endswith("P_Metal[DSB].mtd"); m.mat_def_path = m.mat_def_path.replace("P_Metal[DSB].mtd", "P_Metal[DSB]_Edge.mtd")
    for x in m.textures:
        if x.path: x.path = x.path.replace("WP_A_0507", NAME)
    F.bones[0].name = NAME
    # dummies: hit points and effect points
    old = {d.reference_id: d for d in F.dummies}; F.dummies[:] = []
    def dummy(ref, pos, up=UP, fwd=FWD):
        d = deepcopy(old[ref]); d.translate = Vector3((float(pos[0]) * scale, float(pos[1]) * scale + shift, float(pos[2]) * scale)); d.forward, d.upward = Vector3(fwd), Vector3(up); F.dummies.append(d)
    for p in sfx_points(a["position"], None): dummy(206, p)
    for ref in (130, 100, 110): dummy(ref, HP[ref])
    dummy(120, HP[120], (0., 0., -.04), (0., -.07, 0.))
    F.refresh_bounding_boxes(); F.refresh_bone_bounding_boxes()
    # textures: names of the donor's three maps, contents of ER's
    er = {x.stem.lower(): x.data for x in TPF.from_bytes(next(x for x in Binder.from_path(SRC).entries if x.name.lower().endswith(".tpf")).data).textures}
    alb, nrm, met = (bytes(er[f"wp_a_0755_{k}"]) for k in "anm")
    n = arr(nrm); size = (512, 512); small = lambda c: np.asarray(Image.fromarray(c).resize(size, Image.BOX))
    gloss = np.dstack([255 - small(n[..., 2]), arr(met, size)[..., 0], np.full(size, B_STOCK, np.uint8), np.full(size, 255, np.uint8)])
    assert head(alb)[0] in ("BC1", "BC1s")
    new = {"": alb[:84] + b"DXT1" + alb[88:108] + alb[108:128] + alb[148:], "_s": write_dds(gloss, "BC1_UNORM"), "_n": write_dds(np.dstack([n[..., 0], n[..., 1], n[..., 2] * 0, n[..., 3] * 0 + 255]), "BC5_UNORM", "-dx10")}
    T = TPF.from_bytes(te.data)
    for x in T.textures:
        k = x.stem[len(NAME):]; x.stem = NAME + k; x.data = new[k]; print("  texture", x.stem, head(x.data), "mips", struct.unpack_from("<I", x.data, 28)[0], "format", x.format, arr(x.data).reshape(-1, 4).mean(0).astype(int))
    fe.data = bytes(F); te.data = bytes(T)
    for e in b.entries: e.path = e.path.replace("WP_A_0507", NAME)
    o = out / "parts" / "wp_a_0755.partsbnd.dcx"; o.parent.mkdir(parents=True, exist_ok=True); b.write(o)
    _, C = flver_of(Binder.from_path(o)); q = C.meshes[0].vertex_arrays[0].array["position"]
    assert len(q) == len(P) and np.allclose(q, P, atol=1e-4)
    print(f"{o}: {blade}, scale {scale}, shift {shift}: length {q[:, 1].max() - q[:, 1].min():.3f} m, head end {q[:, 1].min():.3f}, pommel {q[:, 1].max():.3f}, width {q[:, 0].max() - q[:, 0].min():.3f}, {len(q)} vertices, {o.stat().st_size / 1e6:.2f} MB")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True); ap.add_argument("--scale", type=float, default=1.); ap.add_argument("--shift", type=float, default=0.); ap.add_argument("--blade", choices=("whole", "broken"), default="whole"); o = ap.parse_args(); build(o.out, o.scale, o.shift, o.blade)
