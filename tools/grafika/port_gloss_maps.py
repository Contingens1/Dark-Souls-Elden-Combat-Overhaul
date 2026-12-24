"""port_gloss_maps.py [cNNNN ...] [--out DIR] : rebuilds the gloss maps of our ported characters for DSR's own shader.

DSR's character shader (FRPG_Phn_*Spc*, disassembled 2026-12-24) reads the texture in g_Specular as separate channels:
  materials with g_MaterialWorkflow 0 (P_Metal[DSB] ...):  R roughness, G metal, B reflectance of non-metals (F0 = 0.2 * B), A 255 = no glow
  materials with g_MaterialWorkflow 1 (..._Spec.mtd):      RGB reflectance colour, A roughness
The ports had the grey ER metal map (or the DS3 reflectance map) in that slot, so "metal" also meant "fully rough", everything else
roughness 0 with no reflection, and the gloss of the source game (blue channel of its normal map) was lost in the BC5 conversion.
Here every material gets a map built from the source textures: roughness = 255 - gloss, metal = the ER metal map of the same texture set.
Reads our current chrbnd (tools/porty output) and the ER / DS3 texbnd; writes only to --out (default dist/mods/grafika_proba/files/chr)."""
from __future__ import annotations
import argparse, re
from pathlib import Path
import numpy as np
from PIL import Image
from soulstruct.containers import Binder, TPF
from soulstruct.flver import FLVER
from dsr_textures import R, chr_path, chr_textures, arr, write_dds
B_MAX = 41  # non-metals of the 422 stock maps: 90th percentile of B; DS3 reflectance above it turned the red plume and the black skirt grey (seen in the game 2026-12-24)
B_STOCK = 10   # median B of the non-metal pixels in the 422 stock _s maps (percentiles 10/25/50/75/90 = 3/8/10/22/41)
R_FUR = 220    # stock fur: c5280_fur_s 223, c5370_mantle_s 219
R_METAL = 136  # median R of the metal pixels in the stock maps, for sets without a source gloss map
# character -> (source game, source model, rules). A rule: regex on "material name | diffuse stem", then what to override:
#   rough / metal = a constant instead of the source map, mtd = another material definition, ds3 = "spec" (metal) or "cloth"
CHARS = {
    "c4050": ("er", "c4050", []),
    "c4720": ("er", "c4720", [(r"_Fur\b|_FurAM|fur_cloth", dict(rough=R_FUR, metal=0)), (r"Hair|FaceFur", dict(metal=0)),
                              (r"WP_A_0755", dict(mtd=("C_DullLeatherUnShine[DSB]_Edge", "P_Metal[DSB]_Edge")))]),
    "c5800": ("er", "c5800", [(r"chain_a$", dict(rough=R_METAL, metal=255))]),
    "c5810": ("er", "c2500", [(r"chain_a$", dict(rough=R_METAL, metal=255))]),
    "c3160": ("ds3", "c3160", [(r"_Cloth\b", dict(ds3="cloth")), (r"c3160_(HD|BD|AM|LG|WP2)_a$", dict(ds3="spec", mtd=("P_Metal[DSB]", "P_Metal[DSB]_Spec"))),
                               (r"c3160_WP_a$", dict(ds3="spec", mtd=("C_DullLeatherUnShine[DSB]_Edge", "P_Metal[DSB]_Edge_Spec"))),
                               (r".", dict(ds3="cloth"))]),
}
stem = lambda p: p.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
def plane(img, size):
    return np.asarray(img if img.size == size else img.resize(size, Image.LANCZOS if img.size[0] < size[0] else Image.BOX))
def ch(T, name, i):
    return Image.fromarray(arr(T[name.lower()][1])[..., i]) if name.lower() in T else None
def gloss_map(S, rule, dif, nrm):
    """-> (RGBA array, texture kind, note)"""
    n = ch(S, nrm, 2); fam = [dif[:-2] + "_m", nrm[:-2] + "_m"]; m = next((x for x in fam if x.lower() in S), None); note = []
    if n is None: n = ch(S, dif[:-2] + "_n", 2); note.append("gloss of the diffuse set")
    size = n.size if n and "rough" not in rule else ((S.get(m.lower()) and Image.fromarray(arr(S[m.lower()][1])[..., 0]).size) if m and "metal" not in rule else (16, 16))
    full = lambda v: np.full(size[::-1], v, np.uint8)
    rough = full(rule["rough"]) if "rough" in rule else 255 - plane(n, size)
    if rule.get("ds3"):
        r = S.get((dif[:-2] + "_r").lower()); rgb = np.dstack([plane(Image.fromarray(arr(r[1])[..., i]), size) for i in range(3)])
        if rule["ds3"] == "spec": return np.dstack([rgb, rough]), "spec", "reflectance _r + roughness in alpha"
        lin = (rgb.astype(float).mean(2) / 255) ** 2.2 / 0.2 * 255
        return np.dstack([rough, full(0), np.clip(lin, 0, B_MAX).astype(np.uint8), full(255)]), "metal", f"cloth, B from _r, at most {B_MAX}"
    metal = full(rule["metal"]) if "metal" in rule else (plane(ch(S, m, 0), size) if m else full(0))
    refl = full(B_STOCK); r = S.get((dif[:-2] + "_r").lower())
    if r: refl = np.clip((plane(Image.fromarray(arr(r[1])[..., :3].mean(2).astype(np.uint8)), size) / 255) ** 2.2 / 0.2 * 255, 0, 255).astype(np.uint8); note.append("B from _r")
    note.append(f"metal {'const ' + str(rule['metal']) if 'metal' in rule else m or '0 (no map)'}")
    return np.dstack([rough, metal, refl, full(255)]), "metal", ", ".join(note)
def build(c, out):
    src, model, rules = CHARS[c]; b = Binder.from_path(chr_path(c)); S = chr_textures(model, src)
    fe = next(e for e in b.entries if e.name.lower().endswith(".flver")); te = next(e for e in b.entries if e.name.lower().endswith(".tpf"))
    raw = bytes(fe.data); F = FLVER.from_bytes(raw); T = TPF.from_bytes(te.data); plain = bytes(F); keep = [i for i in range(0x80, 0x80 + 64 * len(F.dummies) + 32 * len({id(m.material) for m in F.meshes}) + 128 * len(F.bones)) if raw[i] != plain[i]]
    made = {}; old = set(); tmpl = next(t for t in T.textures if t.format == 0)
    for mesh in F.meshes:
        mat = mesh.material; t = {x.texture_type: x for x in mat.textures}; dif, nrm = stem(t["g_Diffuse"].path), stem(t["g_Bumpmap"].path); key = f"{mat.name} | {dif}"
        rule = {}
        for rx, r in rules:
            if re.search(rx, key, re.I): rule = r; break
        a, kind, note = gloss_map(S, rule, dif, nrm); k = (a.shape, a.tobytes())
        if k not in made:
            name = f"{c}_g{len(made):02d}_s"; fmt, code = (("BC1_UNORM", 0) if kind == "metal" else ("BC3_UNORM", 5)); x = type(tmpl)(stem=name, format=code, texture_type=tmpl.texture_type, mipmap_count=0, texture_flags=tmpl.texture_flags, data=write_dds(a, fmt, "-bcuniform", "-sepalpha"), platform=tmpl.platform)
            T.textures.append(x); made[k] = name; q = arr(x.data).reshape(-1, 4).mean(0).astype(int); print(f"  {name} {a.shape[1]}x{a.shape[0]} {kind:5} mean {a.reshape(-1, 4).mean(0).astype(int)} encoded {q}")
        old.add(stem(t["g_Specular"].path)); t["g_Specular"].path = made[k] + ".tga"
        if "mtd" in rule:
            assert mat.mat_def_path.endswith(rule["mtd"][0] + ".mtd"), (key, mat.mat_def_path); mat.mat_def_path = mat.mat_def_path[:-len(rule["mtd"][0] + ".mtd")] + rule["mtd"][1] + ".mtd"
        print(f"    {key[:70]:70} {stem(mat.mat_def_path):30} <- {made[k]} ({note})")
    used = {stem(x.path).lower() for m in F.meshes for x in m.material.textures}; T.textures = [x for x in T.textures if x.stem.lower() in used or x.stem not in old]
    new = bytearray(bytes(F)); assert len(new) >= len(plain) - 4096
    for i in keep: new[i] = raw[i]          # soulstruct resets the bone bounding boxes: put the original bytes back
    chk = FLVER.from_bytes(bytes(new)); assert [len(m.vertices) for m in chk.meshes] == [len(m.vertices) for m in F.meshes]
    have = {x.stem.lower() for x in T.textures}; miss = {stem(x.path) for m in chk.meshes for x in m.material.textures if x.path and stem(x.path).lower() not in have}; assert not miss, miss
    fe.data = bytes(new); te.data = bytes(T); out.mkdir(parents=True, exist_ok=True); p = out / f"{c}.chrbnd.dcx"; b.write(p); print(f"{c}: {len(made)} maps, {p.stat().st_size / 1e6:.1f} MB (was {chr_path(c).stat().st_size / 1e6:.1f}), {len(keep)} bone-box bytes kept")
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("chars", nargs="*"); ap.add_argument("--out", default=str(R / "dist/mods/grafika_proba/files/chr")); o = ap.parse_args()
    for c in o.chars or CHARS: print("##", c); build(c, Path(o.out))
