"""podglad_dane.py [--base DIR] [--name NAME] [--r METRES] : writes the visible map pieces around the arena (positions, uv, colour texture) for podglad.py (Blender) to cache/NAME_podglad.npz and the
textures as DDS to cache/tex. Game data stays in work/ (git-ignored)."""
import argparse, json, ntpath
import numpy as np
from PIL import Image
from swiatlo import GAMMA, ambient
from scena import BOSS, CACHE, GAME, MAP, OUT, bones, find, msb, read_file, rot, sf, to_local, vertex_bones, world


LIT, COL = {}, []   # light maps by name; colour x light of every vertex, in the order of the meshes


def pieces(base, r):
    from SoulsFormats import FLVER2
    for p in msb(base).Parts.MapPieces:
        f = read_file(FLVER2, str(find(f"map/{MAP}/{p.ModelName}A10.flver.dcx", base))); B = bones(f)
        for k, m in enumerate(f.Meshes):
            if not len(m.Vertices): continue
            v = np.array([(a.Position.X, a.Position.Y, a.Position.Z) for a in m.Vertices], float); tip = v + np.array([(a.Normal.X, a.Normal.Y, a.Normal.Z) for a in m.Vertices], float)
            if not m.Dynamic:
                b = vertex_bones(m)
                for i in np.unique(b): A, t = B[i]; v[b == i] = v[b == i] @ A.T + t; tip[b == i] = tip[b == i] @ A.T + t
            v = world(v, p); up = to_local(world(tip, p)) - to_local(v)
            fs = next((s for s in m.FaceSets if int(s.Flags) == 0), m.FaceSets[0]); idx = np.array(list(fs.Triangulate(bool(len(v) < 65535), False)), int).reshape(-1, 3)
            c = v[idx]; near = (np.abs(c[:, :, 0] - BOSS[0]).min(1) < r) & (np.abs(c[:, :, 2] - BOSS[2]).min(1) < r)
            if not near.any(): continue
            uv = np.array([(a.GetUV(0).X, a.GetUV(0).Y) if a.UVCount else (0, 0) for a in m.Vertices], float); mat = f.Materials[m.MaterialIndex]; tex = {str(t.Type): ntpath.basename(str(t.Path)).split(".")[0] for t in mat.Textures}
            lit = tex.get("g_Lightmap", "").lower(); col = np.array([(a.Colors[0].R, a.Colors[0].G, a.Colors[0].B, a.Colors[0].A) if a.Colors.Count else (1, 1, 1, 1) for a in m.Vertices], float)
            col[:, :3] **= GAMMA   # as the game does
            if lit and lit not in LIT: textures({lit}); f_ = CACHE / "tex" / f"{lit}.dds"; LIT[lit] = np.asarray(Image.open(f_).convert("RGB")) / 255.0 if f_.exists() else None
            if LIT.get(lit) is not None: q = LIT[lit]; h, w = q.shape[:2]; u1 = np.array([(a.GetUV(1).X, a.GetUV(1).Y) if a.UVCount > 1 else (0, 0) for a in m.Vertices], float) % 1; col[:, :3] *= ambient(up, q[(u1[:, 1] * h).astype(int).clip(0, h - 1), (u1[:, 0] * w).astype(int).clip(0, w - 1)])
            COL.append(col); yield f"{p.Name}|{k}", v, uv, idx[near], tex.get("g_Diffuse", ""), ntpath.basename(str(mat.MTD))


def textures(names):
    from soulstruct.containers import Binder
    from soulstruct.containers.tpf import TPF
    d = CACHE / "tex"; d.mkdir(parents=True, exist_ok=True); miss = {n.lower() for n in names if n and not (d / f"{n.lower()}.dds").exists()}
    for bhd in sorted((GAME / "map" / MAP[:3]).glob("m10_*.tpfbhd")):
        if not miss: return
        for e in Binder.from_path(bhd).entries:
            n = ntpath.basename(str(e.path)).split(".")[0].lower()
            if n in miss: (d / f"{n}.dds").write_bytes(bytes(TPF.from_bytes(bytes(e.data)).textures[0].data)); miss.discard(n)
    if miss:   # a few common textures lie in one plain archive
        for t in TPF.from_path(GAME / "map" / MAP[:3] / f"{MAP[:3]}_9999.tpf.dcx").textures:
            if t.stem.lower() in miss: (d / f"{t.stem.lower()}.dds").write_bytes(bytes(t.data)); miss.discard(t.stem.lower())
    if miss: print("no texture:", sorted(miss))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--base"); ap.add_argument("--name", default="scena"); ap.add_argument("--r", type=float, default=45); a = ap.parse_args()
    out, info = {}, []
    for n, v, uv, i, t, mtd in pieces(a.base, a.r): k = len(info); out[f"v{k}"], out[f"u{k}"], out[f"i{k}"] = v.astype("f4"), uv.astype("f4"), i.astype("i4"); out[f"c{k}"] = COL[k].astype("f4"); info.append((n, t, mtd))
    np.savez(CACHE / f"{a.name}_podglad.npz", info=json.dumps(info), **out); print(len(info), "meshes", flush=True); textures({t for _, t, _ in info})
