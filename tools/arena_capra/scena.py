"""scena.py - loads the geometry of m10_01_00_00 around the Capra Demon arena: map pieces (FLVER), collisions (HKX), navmeshes (NVM) and MSB parts.

Everything comes back in world space. `python tools/arena_capra/scena.py` builds the cache (work/analizy/arena_capra/cache/scena.pkl) and lists what lies near the arena.
Read-only for the game; --base DIR reads MSB / map files from a pack first (same layout as the game folder)."""
from __future__ import annotations
import math, ntpath, os, pickle, sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "tools" / "porty"), str(REPO / "work" / "analizy" / "balans")]
from porty_common import SOULSTRUCT_SRC, WS, load_soulsformats, read_file  # noqa: E402
for p in (SOULSTRUCT_SRC, WS / "toolsy" / "soulstruct-havok" / "src"):
    if str(p) not in sys.path: sys.path.insert(0, str(p))
GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
MAP = "m10_01_00_00"; OUT = REPO / "work" / "analizy" / "arena_capra"; CACHE = OUT / "cache"
BOSS = (-81.4, -43.6, -1.5)
_cwd = os.getcwd(); sf = load_soulsformats(); os.chdir(_cwd)   # the loader moves the working folder


def find(rel, base=None):
    """A file of the pack if it has one, else the game's."""
    return next(p for p in ([Path(base) / rel] if base else []) + [GAME / rel] if p.exists())


def rot(r):
    """FromSoftware part rotation (degrees, X then Z then Y) as a 3x3 matrix for column vectors."""
    x, y, z = (math.radians(float(v)) for v in (r.X, r.Y, r.Z))
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]); ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return ry @ rz @ rx


def world(v, part):
    s, t = part.Scale, part.Position
    return (np.asarray(v, float) * [s.X, s.Y, s.Z]) @ rot(part.Rotation).T + [t.X, t.Y, t.Z]


AX = math.radians(32.0); FOG = np.array([-72.75, -43.57, -16.50])   # the walls of the arena run at 32 / 122 deg (measured, length-weighted); origin = the fog door
RA = np.array([[math.cos(AX), 0, math.sin(AX)], [0, 1, 0], [-math.sin(AX), 0, math.cos(AX)]])


def to_local(v):
    """World -> arena axes: u = across (to the right for someone who walks in), h = height above the floor, w = depth behind the fog door."""
    return (np.asarray(v, float) - FOG) @ RA.T


def to_world(v): return np.asarray(v, float) @ RA + FOG


def msb(base=None):
    from SoulsFormats import MSB1
    return read_file(MSB1, str(find(f"map/MapStudio/{MAP}.msb", base)))


def bones(f):
    """World matrices (3x3, translation) of the FLVER bones; map pieces keep the vertices of each mesh in the space of its bones ."""
    out = []
    for b in f.Bones:
        class D: X, Y, Z = (math.degrees(v) for v in (b.Rotation.X, b.Rotation.Y, b.Rotation.Z))
        A = rot(D) * [b.Scale.X, b.Scale.Y, b.Scale.Z]; t = np.array([b.Position.X, b.Position.Y, b.Position.Z])
        if b.ParentIndex >= 0: P, q = out[b.ParentIndex]; A, t = P @ A, P @ t + q
        out.append((A, t))
    return out


def vertex_bones(m):
    """Bone of every vertex of a static mesh: first BoneIndices entry, an index into the mesh's own bone list."""
    use = list(m.BoneIndices); return np.array([use[a.BoneIndices[0]] if a.UsesBoneIndices else m.DefaultBoneIndex for a in m.Vertices]) if use else np.full(len(m.Vertices), m.DefaultBoneIndex)


def flver_meshes(path):
    """[(material name, mtd, vertices n x 3, normals, uv, faces m x 3)] of the first level of detail."""
    from SoulsFormats import FLVER2
    f = read_file(FLVER2, str(path)); out = []; B = bones(f)
    for m in f.Meshes:
        v = np.array([(a.Position.X, a.Position.Y, a.Position.Z) for a in m.Vertices], float)
        n = np.array([(a.Normal.X, a.Normal.Y, a.Normal.Z) for a in m.Vertices], float) if len(v) else np.zeros((0, 3))
        if not m.Dynamic and len(v):   # static mesh: the bone of each vertex moves it into the space of the piece
            k = vertex_bones(m)
            for i in np.unique(k): A, t = B[i]; v[k == i] = v[k == i] @ A.T + t; n[k == i] = n[k == i] @ A.T
        fs = next((s for s in m.FaceSets if int(s.Flags) == 0), m.FaceSets[0]); idx = np.array(list(fs.Triangulate(bool(len(v) < 65535), False)), int).reshape(-1, 3)
        mat = f.Materials[m.MaterialIndex]; tex = {str(t.Type): ntpath.basename(str(t.Path)) for t in mat.Textures}
        out.append((str(mat.Name), ntpath.basename(str(mat.MTD)), v, n, tex, idx))
    return out


def collisions(prefix="h", base=None):
    """{model name (h1122B1): [(hit material, vertices, faces), ...]}, local space."""
    from soulstruct.containers import Binder
    from soulstruct.dcx import decompress
    from soulstruct.havok.fromsoft.darksouls1r import MapCollisionModel
    b = Binder.from_path(find(f"map/{MAP}/{prefix}10_01_00_00.hkxbhd", base)); out = {}
    for e in b.entries:
        n = ntpath.basename(str(e.path)).split(".")[0]
        raw = bytes(decompress(e.data)[0])
        try: m = MapCollisionModel.from_bytes(raw)
        except IndexError: print("no mesh in", n, len(raw)); continue
        out[n[:7]] = [(int(s.material_index), np.asarray(s.vertices, float)[:, :3], np.asarray(s.faces, int)[:, :3]) for s in m.meshes]
    return out


def navmeshes(base=None):
    """{model name (n1122B1): (vertices, triangles, flags)}, local space."""
    from soulstruct.base.maps.navmesh.nvm import NVM
    from soulstruct.containers import Binder
    out = {}
    for e in Binder.from_path(find(f"map/{MAP}/{MAP}.nvmbnd.dcx", base)).entries:
        if not str(e.path).lower().endswith(".nvm"): continue
        m = NVM.from_bytes(bytes(e.data))
        out[ntpath.basename(str(e.path)).split(".")[0][:7]] = (np.asarray(m.vertices, float), np.array([t.vertex_indices for t in m.triangles], int), [int(t.flags) for t in m.triangles])
    return out


def build(kind, base=None):
    M = msb(base)
    if kind == "piece":
        return {str(p.Name): [(a, b, world(v, p), n @ rot(p.Rotation).T, t, i) for a, b, v, n, t, i in flver_meshes(find(f"map/{MAP}/{p.ModelName}A10.flver.dcx", base))] for p in M.Parts.MapPieces}
    if kind == "col":
        C = collisions(base=base); return {str(p.Name): [(m, world(v, p), i) for m, v, i in C.get(str(p.ModelName), [])] for p in M.Parts.Collisions}
    N = navmeshes(base); return {str(p.Name): (world(N[str(p.ModelName)][0], p), *N[str(p.ModelName)][1:]) for p in M.Parts.Navmeshes if str(p.ModelName) in N}


def load(base=None, name="scena", kinds=("piece", "col", "nav")):
    """{kind: {part name: meshes}}, from the cache (delete cache/NAME_*.pkl after changing the pack)."""
    s = {}; CACHE.mkdir(parents=True, exist_ok=True)
    for k in kinds:
        f = CACHE / f"{name}_{k}.pkl"
        if not f.exists(): f.write_bytes(pickle.dumps(build(k, base)))
        s[k] = pickle.loads(f.read_bytes())
    return s


def box(vs):
    v = np.concatenate(vs) if len(vs) else np.zeros((1, 3)); return v.min(0), v.max(0)


if __name__ == "__main__":
    S = load(); R = 28
    f = lambda lo, hi: " ".join(f"{a:7.1f}..{b:<7.1f}" for a, b in zip(lo, hi))
    for k in ("piece", "col", "nav"):
        print("##", k, len(S[k]))
        for n, L in sorted(S[k].items()):
            vs = [L[0]] if k == "nav" else [m[2 if k == "piece" else 1] for m in L]
            if not vs or not sum(map(len, vs)): continue
            v = np.concatenate(vs); near = (np.abs(v[:, 0] - BOSS[0]) < R) & (np.abs(v[:, 2] - BOSS[2]) < R) & (np.abs(v[:, 1] - BOSS[1]) < 30)
            if near.any(): print(f"{n:16s}", f(*box(vs)), "verts", len(v), "near", int(near.sum()), "mats", sorted({m[0] for m in L}) if k == "col" else "")
