"""swiatlo_wzor.py - how the game mixes the light map and the vertex colour of a map piece. A panel of equal cells stands in the arena: columns = vertex colour, rows = light map texel (white, 64, black).
  panel SRC_FILES DST_FILES     puts the panel into a copy of the pack (for a separate test start)
  panels SRC_FILES DST_FILES    five small panels, one for each direction
  czytaj PICTURE 8_NUMBERS      reads the cells from a screenshot and fits the rule"""
import sys
from pathlib import Path
import numpy as np
from bryly import Piece
from scena import msb
import swiatlo as S
REL = "map/m10_01_00_00/m2330B1A10.flver.dcx"
COL = (1, .9, .75, .6, .5, .4, .3, .2, .1); TEX = ((16.5, 37.5), (47.5, 251.5), (0.5, 35.5)); W0, H0, U0 = 13.0, 2.0, -.5


def panel(src, dst):
    part = next(p for p in msb().Parts.MapPieces if str(p.Name) == "m2330B1"); P = Piece(Path(src) / REL, part); k0 = next(k for k in range(len(P.v)) if P.tex(k) == "m10_wall_building_04" and "uv_1" in P.v[k].dtype.names and len(P.t[k]))
    light = next(x.path for x in P.f.meshes[0].material.textures if "ightmap" in str(x.texture_type)); k = P.new_mesh(P.f.meshes[k0], light)
    for j, (x, y) in enumerate(TEX):
        for i, c in enumerate(COL): u, h = U0 + i, H0 + j; P.add(k, [(u, h, W0), (u + 1, h, W0), (u + 1, h + 1, W0), (u, h + 1, W0)], (0, 0, -1), (1, 0, 0), [(0, 0), (.4, 0), (.4, -.4), (0, -.4)], [(0, 1, 2), (0, 2, 3)], [(c, c, c)] * 4, [(x / 256, y / 256)] * 4)
    P.save(Path(dst) / REL); print("panel in mesh", k)


CELLS = [(c, t) for t in (0, 2) for c in (1, .75, .5, .3)]   # colour, texel (index of TEX): lower row white, upper row black
FACING = {"S": ((2, 1.6, 13), (1, 0, 0), (0, 1, 0), (0, 0, -1)), "N": ((2, 1.6, 4), (1, 0, 0), (0, 1, 0), (0, 0, 1)), "E": ((-.5, 1.6, 6), (0, 0, 1), (0, 1, 0), (1, 0, 0)), "W": ((8.5, 1.6, 6), (0, 0, 1), (0, 1, 0), (-1, 0, 0)), "up": ((2, .3, 7.5), (1, 0, 0), (0, 0, 1), (0, 1, 0))}   # corner, along the columns, along the rows, normal (arena axes)


def panels(src, dst):
    """The same cells on five panels that face in five directions: how strong is the light without a texel (sky, moon) there?"""
    part = next(p for p in msb().Parts.MapPieces if str(p.Name) == "m2330B1"); P = Piece(Path(src) / REL, part); k0 = next(k for k in range(len(P.v)) if P.tex(k) == "m10_wall_building_04" and "uv_1" in P.v[k].dtype.names and len(P.t[k]))
    k = P.new_mesh(P.f.meshes[k0], next(x.path for x in P.f.meshes[0].material.textures if "ightmap" in str(x.texture_type)))
    for o, e, f, n in FACING.values():
        o, e, f = (np.array(x, float) for x in (o, e, f))
        for i, (c, t) in enumerate(CELLS): q = o + e * (i % 4) + f * (i // 4); x, y = TEX[t]; P.add(k, [q, q + e, q + e + f, q + f], n, e, [(0, 0), (.4, 0), (.4, -.4), (0, -.4)], [(0, 1, 2), (0, 2, 3)], [(c, c, c)] * 4, [(x / 256, y / 256)] * 4)
    P.save(Path(dst) / REL)


def czytaj(pic, *corners):
    """corners = pixels of the panel in the picture: lower left, lower right, upper right, upper left (x y each). Mean linear light of every cell, then the best  light = fog + k * colour ** g * (a + texel)  over all cells the player does not hide."""
    from PIL import Image
    a = (np.asarray(Image.open(pic).convert("RGB")).astype(float) / 255) ** 2.2; Q = np.array(list(map(float, corners))).reshape(4, 2); nr, nc = len(TEX), len(COL); I = np.full((nr, nc, 3), np.nan)
    at = lambda x, y: (Q[0] * (1 - x) + Q[1] * x) * (1 - y) + (Q[3] * (1 - x) + Q[2] * x) * y; g_ = np.linspace(.15, .85, 40)
    for j in range(nr):
        for i in range(nc):
            if j == 0 and i in (3, 4, 5): continue   # behind the player's head
            q = np.array([at((i + x) / nc, (j + y) / nr) for x in g_ for y in g_]).astype(int); I[j, i] = a[q[:, 1], q[:, 0]].mean(0)
    L = S.sample(S.light_map("m10_lit_b1m2330.tif"), np.array([[x / 256, y / 256] for x, y in TEX])); print("texels", L.round(3).tolist())
    for j in range(nr): print("texel %.2f, green x1000 by colour" % L[j, 1], dict(zip(COL, (I[j, :, 1] * 1000).round(1).tolist())))
    for ch, n in enumerate("RGB"):
        y = I[:, :, ch].ravel(); ok = ~np.isnan(y); y = y[ok]; w = 1 / (y + .002); best = None
        for g in np.arange(.8, 3.01, .05):
            for t in (1.0, 1.5, 2.2):
                for k in np.r_[np.arange(0, .3, .005), np.arange(.3, 3, .1)]:
                    m = np.array([[c ** g * (k + L[j, ch] ** t) for c in COL] for j in range(nr)]).ravel()[ok]; M = np.c_[np.ones(m.size), m]; q, *_ = np.linalg.lstsq(M * w[:, None], y * w, rcond=None); e = np.abs((M @ q - y) * w).mean()
                    if best is None or e < best[0]: best = (e, g, t, k, *q)
        print(n, "mean error %.1f %%, power of the colour %.2f, power of the texel %.1f, ambient a %.3f, fog %.5f, k %.4f" % (100 * best[0], *best[1:]))


if __name__ == "__main__":
    if sys.argv[1] == "panel": panel(sys.argv[2], sys.argv[3])
    if sys.argv[1] == "panels": panels(sys.argv[2], sys.argv[3])
    if sys.argv[1] == "czytaj": czytaj(*sys.argv[2:])
