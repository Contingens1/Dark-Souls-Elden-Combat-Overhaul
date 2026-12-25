"""podglad_dane.py [--base DIR] [--name NAME] [--r METRES] : writes the visible map pieces around the arena (positions, uv, colour texture) for podglad.py (Blender) to cache/NAME_podglad.npz and the
textures as DDS to cache/tex. Game data stays in work/ (git-ignored)."""
import argparse, json, ntpath
import numpy as np
from scena import BOSS, CACHE, GAME, MAP, OUT, bones, find, msb, read_file, rot, sf, vertex_bones, world


def pieces(base, r):
    from SoulsFormats import FLVER2
    for p in msb(base).Parts.MapPieces:
        f = read_file(FLVER2, str(find(f"map/{MAP}/{p.ModelName}A10.flver.dcx", base))); B = bones(f)
        for k, m in enumerate(f.Meshes):
            if not len(m.Vertices): continue
            v = np.array([(a.Position.X, a.Position.Y, a.Position.Z) for a in m.Vertices], float)
            if not m.Dynamic:
                b = vertex_bones(m)
                for i in np.unique(b): A, t = B[i]; v[b == i] = v[b == i] @ A.T + t
            v = world(v, p)
            fs = next((s for s in m.FaceSets if int(s.Flags) == 0), m.FaceSets[0]); idx = np.array(list(fs.Triangulate(bool(len(v) < 65535), False)), int).reshape(-1, 3)
            c = v[idx]; near = (np.abs(c[:, :, 0] - BOSS[0]).min(1) < r) & (np.abs(c[:, :, 2] - BOSS[2]).min(1) < r)
            if not near.any(): continue
            uv = np.array([(a.GetUV(0).X, a.GetUV(0).Y) if a.UVCount else (0, 0) for a in m.Vertices], float); mat = f.Materials[m.MaterialIndex]; tex = {str(t.Type): ntpath.basename(str(t.Path)).split(".")[0] for t in mat.Textures}
            yield f"{p.Name}|{k}", v, uv, idx[near], tex.get("g_Diffuse", ""), ntpath.basename(str(mat.MTD))


def textures(names):
    from soulstruct.containers import Binder
    from soulstruct.containers.tpf import TPF
    d = CACHE / "tex"; d.mkdir(parents=True, exist_ok=True); miss = {n.lower() for n in names if n and not (d / f"{n.lower()}.dds").exists()}
    for bhd in sorted((GAME / "map" / MAP[:3]).glob("m10_*.tpfbhd")):
        if not miss: return
        for e in Binder.from_path(bhd).entries:
            n = ntpath.basename(str(e.path)).split(".")[0].lower()
            if n in miss: (d / f"{n}.dds").write_bytes(bytes(TPF.from_bytes(bytes(e.data)).textures[0].data)); miss.discard(n)
    if miss: print("no texture:", sorted(miss))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--base"); ap.add_argument("--name", default="scena"); ap.add_argument("--r", type=float, default=45); a = ap.parse_args()
    out, info = {}, []
    for n, v, uv, i, t, mtd in pieces(a.base, a.r): k = len(info); out[f"v{k}"], out[f"u{k}"], out[f"i{k}"] = v.astype("f4"), uv.astype("f4"), i.astype("i4"); info.append((n, t, mtd))
    np.savez(CACHE / f"{a.name}_podglad.npz", info=json.dumps(info), **out); print(len(info), "meshes", flush=True); textures({t for _, t, _ in info})
