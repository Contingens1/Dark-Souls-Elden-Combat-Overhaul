"""Glowing claw grooves of the chest emblem (player's idea, 2026-12-13).

The grooves used to be painted on the breastplate, so they bent with it. Now:
  firesage_seal_plate  a copy of the plate inside the ring, a few mm above it, with real slits in the shape of the grooves
  firesage_ember       an ember layer under the slits, unlit material of the stock game
  firesage_chest       the plate below them is pressed in, so that it cannot push through when the body leans
Both new parts take the weights rule of the ring (stiffen_seal), so ring, slits and glow move as one piece.
Everything works on the FLVER arrays, no Blender. All sizes in metres; offsets and brightness are guesses to be judged in the game.
"""
import ast
import copy
import struct
import subprocess
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
S15 = HERE.parent / "firesage_s15_seal.py"
CHEST, PLATE, EMBER = "firesage_chest", "firesage_seal_plate", "firesage_ember"
TEX = "firesage_ember_a"
# Manus' eyes (c4500): stock character material, diffuse gain 4.5 before the 2.2 power, so far brighter than the steel around it.
# It is still lit (by the arena and the seal light). Really unlit materials (S[D]_Add_test, A03_Sky, A18_WhitePassage_Alp, A10_Sky: g_LightingType 0)
# stayed black on the boss in two tests; no stock character uses one.
EMBER_MTD = r"N:\FRPG\data\Model\mtd\chr\C_4500_Eyes1[DSB].mtd"
HEAT = 0.50           # guess
R_PLATE, R_SLIT = 0.1395, 0.128                    # ring spans 0.124-0.155
R_DISH, DISH = (0.146, 0.122), 0.045                # the breastplate under it is pressed in: where it starts, full depth, how deep
LEVEL = 0.80          # slit edge inside the painted groove (1 = its border), the burnt lip stays on the metal
TOP, DEEP, SKIRT = 0.005, 0.011, 0.028             # plate above the breastplate, ember below the plate, rim depth
EMBER_M = 0.12        # one texture tile; 0.1 tiles/s = 1.2 cm/s
EDGE = 0.0095


def fields():
    """The S15 functions that define the groove shape (that file imports bpy, so only they are taken from it)."""
    src = S15.read_text(encoding="utf-8")
    want = {"_value_noise_2d", "_fbm", "_smoothstep", "_polyline_sdf_and_width", "_eval_seal_fields"}
    keep = [n for n in ast.parse(src).body if (isinstance(n, ast.FunctionDef) and n.name in want)
            or (isinstance(n, ast.Assign) and n.targets[0].id in ("SEAL_CX", "SEAL_CZ", "RING_R_IN", "RING_R_OUT", "RING_SEGMENTS_DEG"))]
    ns = {"np": np, "Any": object}
    exec(compile(ast.Module(keep, []), str(S15), "exec"), ns)
    return ns


def groove(ns, p):
    """Normalised distance to the nearest groove axis: < 1 inside. Recovered from flame_inside = 1 - smoothstep(0.68, 1.08)."""
    f = ns["_eval_seal_fields"](p[:, 0].astype(np.float32) - ns["SEAL_CX"], p[:, 1].astype(np.float32) - ns["SEAL_CZ"])
    y = 1 - np.clip(f["flame_inside"], 0, 1).astype(float)          # y = t^2 (3 - 2t)
    t = 0.5 - np.sin(np.arcsin(np.clip(1 - 2 * y, -1, 1)) / 3)
    return 0.68 + 0.40 * t, f["flame_core"].astype(float)


def subdivide(V, F, limit):
    while True:
        e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
        u, inv = np.unique(e, axis=0, return_inverse=True)
        if np.linalg.norm(V[u[:, 0], :3] - V[u[:, 1], :3], axis=1).max() <= limit:
            return V, F
        m = inv.reshape(3, -1) + len(V)
        V = np.concatenate([V, (V[u[:, 0]] + V[u[:, 1]]) / 2])
        F = np.concatenate([np.stack(x, 1) for x in ((F[:, 0], m[0], m[2]), (m[0], F[:, 1], m[1]), (m[2], m[1], F[:, 2]), (m[0], m[1], m[2]))])


def clip(V, F, s):
    """Keep the part of the mesh where s > 0; new vertices on the zero line are shared."""
    s = np.where(np.abs(s) < 1e-7, 1e-7, s)
    new, add, out = {}, [], []

    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in new:
            t = s[a] / (s[a] - s[b])
            new[k] = len(V) + len(add)
            add.append(V[a] * (1 - t) + V[b] * t)
        return new[k]
    for t in F.tolist():
        pos = [i for i in t if s[i] > 0]
        if len(pos) == 3:
            out.append(t)
        elif len(pos) == 1:
            a, b, c = (t[(t.index(pos[0]) + k) % 3] for k in range(3))
            out.append([a, cut(a, b), cut(a, c)])
        elif len(pos) == 2:
            neg = next(i for i in t if s[i] <= 0)
            a, b, c = (t[(t.index(neg) + k) % 3] for k in range(3))
            ab, ca = cut(a, b), cut(a, c)
            out += [[ab, b, c], [ab, c, ca]]
    V = np.concatenate([V, np.array(add)]) if add else V
    F = np.array(out, dtype=np.int64)
    u, inv = np.unique(F, return_inverse=True)
    return V[u], inv.reshape(-1, 3)


def border(F):
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    k = {tuple(x) for x in e.tolist()}
    return np.array([x for x in e.tolist() if (x[1], x[0]) not in k], dtype=np.int64)


def unit(x):
    return x / np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-9)


class Sheet:
    """Front of the breastplate as one welded sheet. Columns: position 0-2, normal 3-5, tangent 6-8, uv 9-10, weights 11-."""
    N, T, UV, W = slice(3, 6), slice(6, 9), slice(9, 11), slice(11, None)

    def __init__(self, chest):
        a = chest.vertex_arrays[0].array
        nb = len(chest.bone_indices)
        w = np.zeros((len(a), nb))
        for k in range(4):
            np.add.at(w, (np.arange(len(a)), a["bone_indices"][:, k]), a["bone_weights"][:, k])
        w /= w.sum(1, keepdims=True)
        raw = np.concatenate([a["position"], a["normal"], a["tangent_0"][:, :3], a["uv_0"], w], 1).astype(float)
        F = np.asarray(chest.face_sets[0].vertex_indices).reshape(-1, 3).astype(np.int64)
        r = np.hypot(raw[:, 0], raw[:, 1] - 2.135)
        fn = np.cross(raw[F[:, 1], :3] - raw[F[:, 0], :3], raw[F[:, 2], :3] - raw[F[:, 0], :3])
        front = (raw[F, 2].mean(1) < -0.04) & (raw[F, 5].mean(1) < -0.15) & (r[F].min(1) < 0.23) & (np.linalg.norm(fn, axis=1) > 1e-9)
        self.front, self.F_all, self.raw, self.nb = front, F, raw, nb
        f = F[front]
        key = np.round(np.c_[raw[:, :3] * 2e4, raw[:, 9:11] * 4096]).astype(np.int64)
        _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
        inv = inv.reshape(-1)
        V = raw[first].copy()
        for s in (self.N, self.T):                                  # one smooth normal for the split copies
            acc = np.zeros((len(first), 3))
            np.add.at(acc, inv[np.unique(f)], raw[np.unique(f)][:, s])
            V[:, s] = unit(acc)
        self.V, self.F = V, inv[f]
        n = np.cross(V[self.F[:, 1], :3] - V[self.F[:, 0], :3], V[self.F[:, 2], :3] - V[self.F[:, 0], :3])
        self.flip = float(np.sign((n * V[self.F, 3:6].mean(1)).sum(1)).mean())


def radius(V):
    return np.hypot(V[:, 0], V[:, 1] - 2.135)


def mesh_from(chest, V, F, color, name, weights, textures, mtd=None):
    m = copy.deepcopy(chest)
    old = chest.vertex_arrays[0].array
    a = np.zeros(len(V), dtype=old.dtype)
    a["position"], a["normal"], a["normal_w"] = V[:, :3], unit(V[:, Sheet.N]), 127
    t = V[:, Sheet.T] - a["normal"] * (V[:, Sheet.T] * a["normal"]).sum(1, keepdims=True)
    a["tangent_0"] = np.c_[unit(t), -np.ones(len(V))]
    a["color_0"], a["uv_0"] = color, V[:, Sheet.UV]
    order = np.argsort(-weights, 1)[:, :4]
    w = np.take_along_axis(weights, order, 1)
    a["bone_weights"], a["bone_indices"] = w / w.sum(1, keepdims=True), np.where(w > 0, order, order[:, :1])
    m.vertex_arrays[0].array = a
    m.face_sets = m.face_sets[:1]
    m.face_sets[0].vertex_indices = F.astype(np.uint32)
    m.material.name = name
    if mtd:
        m.material.mat_def_path = mtd
    for tx in m.material.textures:
        if tx.texture_type in textures:
            tx.path = textures[tx.texture_type]
    return m


def build(fl, rigid, share):
    """Adds the two parts to the model (before the ring, which must stay the last mesh: the cutscene scripts check it)."""
    ns = fields()
    i = next(k for k, m in enumerate(fl.meshes) if m.material.name == CHEST)
    chest = fl.meshes[i]
    sh = Sheet(chest)
    names = [fl.bones[b].name for b in chest.bone_indices]
    common = np.array([share.get(n, 0.0) for n in names])
    assert abs(common.sum() - 1) < 1e-6, names
    stiff = lambda V: rigid * common + (1 - rigid) * V[:, Sheet.W]

    V, F = subdivide(sh.V, sh.F, EDGE)
    disc, df = clip(V, F, R_PLATE - radius(V))
    nd, core = groove(ns, disc)
    # slit where the groove is deep and not too close to the rim
    s = np.maximum(nd - LEVEL, (radius(disc) - R_SLIT) / 0.02)
    top, tf = clip(disc, df, s)
    top[:, Sheet.N] = unit(top[:, Sheet.N])
    top[:, :3] += top[:, Sheet.N] * TOP
    e = border(tf)
    rim = radius(top)[e].min(1) > R_PLATE - 0.0035               # top was lifted along its normal, hence the margin
    # walls: duplicate the border, push it down along the plate normal, normals to the free side
    def wall(edges, depth, col_top, col_bot, src):
        a, b = src[edges[:, 0]], src[edges[:, 1]]
        out = unit(np.cross(a[:, Sheet.N] + b[:, Sheet.N], b[:, :3] - a[:, :3])) * -sh.flip
        q = []
        for x, d in ((a, 0), (b, 0), (a, depth), (b, depth)):
            y = x.copy()
            y[:, :3] -= unit(x[:, Sheet.N]) * d
            y[:, Sheet.N] = out
            q.append(y)
        n = len(edges)
        W = np.concatenate(q)
        k = np.arange(n)
        f = np.concatenate([np.stack([k + n, k, k + 2 * n], 1), np.stack([k + n, k + 2 * n, k + 3 * n], 1)])
        c = np.concatenate([np.repeat(col_top, 2 * n), np.repeat(col_bot, 2 * n)])
        return W, f, c
    W1, f1, _ = wall(e[rim], SKIRT, 1, 1, top)
    W2, f2, _ = wall(e[~rim], DEEP + 0.002, 1, 1, top)
    parts = [(top, tf), (W1, f1), (W2, f2)]
    PV = np.concatenate([p for p, _ in parts])
    PF = np.concatenate([f + o for (_, f), o in zip(parts, np.cumsum([0] + [len(p) for p, _ in parts]))])
    plate = mesh_from(chest, PV, PF, np.ones((len(PV), 4)), PLATE, stiff(PV), {})

    emb, ef = clip(disc, df, 1.079 - np.maximum(nd, 0.68 + 0.4 * (radius(disc) - R_SLIT - 0.003) / 0.004))
    nd2, core2 = groove(ns, emb)
    emb[:, :3] += unit(emb[:, Sheet.N]) * (TOP - DEEP)
    heat = HEAT * (0.10 + 0.75 * core2 ** 1.5) * np.clip((0.134 - radius(emb)) / 0.04, 0.2, 1)
    emb[:, Sheet.UV] = np.c_[emb[:, 0], 2.135 - emb[:, 1]] / EMBER_M + 0.5
    color = np.c_[np.repeat(heat[:, None], 3, 1), np.ones(len(emb))]
    ember = mesh_from(chest, emb, ef, color, EMBER, stiff(emb),
                      {"g_Diffuse": f"{TEX}.tga", "g_Specular": f"{TEX[:-1]}s.tga", "g_Bumpmap": f"{TEX[:-1]}n.tga"}, EMBER_MTD)

    # breastplate: press in what lies under the new plate (a closed dish, no hole to look through when the plate stands off);
    # every other vertex and triangle stays as it was
    a = chest.vertex_arrays[0].array
    raw = sh.raw
    hit = sh.front & (radius(raw)[sh.F_all].min(1) < 0.2)
    u, inv = np.unique(sh.F_all[hit], return_inverse=True)
    CV, CF = subdivide(raw[u], inv.reshape(-1, 3), 0.020)
    x = np.clip((R_DISH[0] - radius(CV)) / (R_DISH[0] - R_DISH[1]), 0, 1)
    CV[:, 2] += DISH * x * x * (3 - 2 * x)
    cut_a = mesh_from(chest, CV, CF, np.ones((len(CV), 4)), CHEST, CV[:, Sheet.W], {}).vertex_arrays[0].array
    chest.vertex_arrays[0].array = np.concatenate([a, cut_a])
    chest.face_sets[0].vertex_indices = np.concatenate([sh.F_all[~hit], CF + len(a)]).astype(np.uint32)
    ring = len(fl.meshes) - 1
    fl.meshes[ring:ring] = [plate, ember]
    return dict(plate=[len(PV), len(PF)], ember=[len(emb), len(ef)], chest_triangles=[len(sh.F_all), int((~hit).sum() + len(CF))],
                slit_area_cm2=round(1e4 * area(emb, ef), 1))


def area(V, F):
    return float(np.linalg.norm(np.cross(V[F[:, 1], :3] - V[F[:, 0], :3], V[F[:, 2], :3] - V[F[:, 0], :3]), axis=1).sum() / 2)


def ember_texture(folder, n=256):
    """Tileable charcoal crust with glowing veins, plus black specular and flat normal map."""
    rng = np.random.default_rng(3910)
    g = np.stack(np.meshgrid(np.arange(n), np.arange(n)), 2) / n
    def cells(k, seed):
        r = np.random.default_rng(seed)
        p = (np.stack(np.meshgrid(np.arange(k), np.arange(k)), 2).reshape(-1, 2) + r.uniform(0.1, 0.9, (k * k, 2))) / k
        d = np.abs(g[:, :, None] - p[None, None])
        d = np.sort(np.linalg.norm(np.minimum(d, 1 - d), axis=3), 2)
        return (d[:, :, 1] - d[:, :, 0]) * k
    def noise(k):
        out = np.zeros((n, n))
        for o in range(3):
            m = k * 2 ** o
            c = rng.random((m, m))
            x, y = g[:, :, 0] * m, g[:, :, 1] * m
            i, j = x.astype(int), y.astype(int)
            u, v = (t * t * (3 - 2 * t) for t in (x - i, y - j))
            q = lambda a, b: c[(j + b) % m, (i + a) % m]
            out += ((q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v) / 2 ** o
        return out / 1.75
    cloud, fine = noise(3), noise(9)
    big, small = cells(4, 1) + 0.5 * (fine - 0.5), cells(9, 2) + 0.5 * (cloud - 0.5)
    veins = np.clip(0.55 * np.exp(-(big / 0.22) ** 2) + 0.25 * np.exp(-(small / 0.18) ** 2), 0, 1) * np.clip(1.6 * cloud - 0.2, 0.2, 1)
    h = np.clip(0.36 + 0.45 * veins + 0.75 * (cloud - 0.5) + 0.35 * (fine - 0.5), 0, 1)[:, :, None]
    # black-red crust -> deep orange -> yellow only in the hottest veins
    stops = np.array([[0.05, 0.010, 0.004], [0.42, 0.070, 0.012], [0.92, 0.270, 0.040], [1.0, 0.62, 0.20]])
    x = h[:, :, 0] * 3
    k = np.minimum(x.astype(int), 2)
    rgb = stops[k] * (1 - (x - k))[:, :, None] + stops[k + 1] * (x - k)[:, :, None]
    black = np.zeros((32, 32, 3))                             # no specular: this material multiplies it by 10
    flat = np.full((32, 32, 3), (0.5, 0.5, 1.0))
    return {TEX: dds(folder, TEX, rgb, "BC1_UNORM"), TEX[:-1] + "s": dds(folder, TEX[:-1] + "s", black, "BC1_UNORM"),
            TEX[:-1] + "n": dds(folder, TEX[:-1] + "n", flat, "BC5_UNORM")}


def dds(folder, stem, rgb, fmt):
    n = len(rgb)
    folder.mkdir(parents=True, exist_ok=True)
    tga = folder / f"{stem}.tga"
    px = (np.clip(np.dstack([rgb, np.ones((n, n))]), 0, 1) * 255).round().astype(np.uint8)[::-1, :, [2, 1, 0, 3]]
    tga.write_bytes(struct.pack("<BBBHHBHHHHBB", 0, 0, 2, 0, 0, 0, 0, 0, n, n, 32, 8) + px.tobytes())
    ns = {"Path": Path}
    node = next(x for x in ast.parse(S15.read_text(encoding="utf-8")).body if isinstance(x, ast.FunctionDef) and x.name == "_find_texconv")
    exec(compile(ast.Module([node], []), str(S15), "exec"), ns)
    subprocess.run([str(ns["_find_texconv"]()), "-y", "-f", fmt, "-m", "0", "-o", str(folder), str(tga)], check=True, capture_output=True)
    data = next(p for p in folder.iterdir() if p.stem == stem and p.suffix.lower() == ".dds").read_bytes()
    assert data[84:88] == (b"DXT1" if fmt == "BC1_UNORM" else b"BC5U"), data[84:88]
    return data
