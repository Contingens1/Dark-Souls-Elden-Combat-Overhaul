"""bryly.py - edits of a map piece (FLVER) in arena axes, through the soulstruct library: move / delete connected parts, add wall and ground quads with the textures and light map of an existing mesh."""
from __future__ import annotations
import math
import numpy as np
from czesci import parts
from scena import FOG, RA, rot, to_local, to_world


def bone_boxes(f):
    """The game culls the meshes of a map piece by the boxes of its bones: the range of the vertices each bone carries, in the space of the bone (checked against the stock pieces: all equal). The soulstruct reader leaves
    these boxes empty and writes them back empty, and then most of the piece is never drawn (2026-12-25)."""
    from soulstruct.utilities.maths import Vector3
    lo = np.full((len(f.bones), 3), np.inf); hi = -lo
    for m in f.meshes:
        v = m.vertices; use = [int(b) for b in m.bone_indices]; k = np.array(use)[v["bone_indices"][:, 0]] if use else np.full(len(v), m.default_bone_index)
        for b in np.unique(k): q = v["position"][k == b]; lo[b] = np.minimum(lo[b], q.min(0)); hi[b] = np.maximum(hi[b], q.max(0))
    for b, x, y in zip(f.bones, lo, hi):
        if x[0] < np.inf: b.bounding_box.min, b.bounding_box.max = Vector3(x.tolist()), Vector3(y.tolist())


class Piece:
    def __init__(self, path, part):
        from soulstruct.flver import FLVER
        self.src = path; self.f = FLVER.from_path(path); self.part = part; self.R = rot(part.Rotation); s = part.Scale; assert (s.X, s.Y, s.Z) == (1, 1, 1); self.T = np.array([part.Position.X, part.Position.Y, part.Position.Z], float)
        self.B = []
        for b in self.f.bones:   # map pieces: flat list of bones, parents first
            class D: X, Y, Z = (math.degrees(v) for v in (b.rotate.x, b.rotate.y, b.rotate.z))
            A = rot(D) * [b.scale.x, b.scale.y, b.scale.z]; t = np.array([b.translate.x, b.translate.y, b.translate.z], float); q = b.parent_bone_index
            if q >= 0: P, u = self.B[q]; A, t = P @ A, P @ t + u
            self.B.append((A, t))
        self.v, self.p, self.t, self.c = [], [], [], []
        for m in self.f.meshes:
            v = m.vertices.copy(); self.v.append(v); self.t.append(np.asarray(m.face_sets[0].triangulate(len(v) < 65535), int).reshape(-1, 3)); self.p.append(to_local(self._w(v, m, v["position"], True)))
            assert len(m.face_sets) == 1
        self._parts()

    def _bone(self, v, m): use = [int(b) for b in m.bone_indices]; return np.array(use)[v["bone_indices"][:, 0]] if use else np.full(len(v), m.default_bone_index)

    def _w(self, v, m, x, point):
        """Bone space -> world for points or directions."""
        x = np.asarray(x, float).copy()
        if not m.is_dynamic:
            k = self._bone(v, m)
            for i in np.unique(k): A, t = self.B[i]; x[k == i] = x[k == i] @ A.T + (t if point else 0)
        return x @ self.R.T + (self.T if point else 0)

    def _l(self, v, m, x, point):
        """World -> bone space."""
        x = (np.asarray(x, float) - (self.T if point else 0)) @ self.R
        if not m.is_dynamic:
            k = self._bone(v, m)
            for i in np.unique(k): A, t = self.B[i]; x[k == i] = (x[k == i] - (t if point else 0)) @ np.linalg.inv(A).T
        return x

    def _parts(self): self.c = [parts(p, t) if len(t) else np.zeros(0, int) for p, t in zip(self.p, self.t)]

    def tex(self, k):
        t = self.f.meshes[k].material.textures; return next((x.path for x in t if "iffuse" in str(x.texture_type)), "").rsplit("\\", 1)[-1].split(".")[0].lower()

    def find(self, box, inside=True, keep=lambda k, lo, hi, tex: False):
        """[(mesh, part number)] of the connected parts whose box lies inside `box` (u0, u1, h0, h1, w0, w1) - or only their centre, with inside=False."""
        a, b = np.array(box[0::2]), np.array(box[1::2]); out = []
        for k, (p, t, c) in enumerate(zip(self.p, self.t, self.c)):
            for g in np.unique(c):
                x = p[t[c == g]].reshape(-1, 3); lo, hi = x.min(0), x.max(0); ok = ((lo >= a) & (hi <= b)).all() if inside else (((lo + hi) / 2 >= a) & ((lo + hi) / 2 <= b)).all()
                if ok and not keep(k, lo, hi, self.tex(k)): out.append((k, int(g)))
        return out

    def move(self, sel, f):
        """f(points n x 3) -> new points, arena axes."""
        for k, g in sel: i = np.unique(self.t[k][self.c[k] == g]); self.p[k][i] = f(self.p[k][i])

    def delete(self, sel):
        for k in {k for k, _ in sel}: g = [b for a, b in sel if a == k]; s = ~np.isin(self.c[k], g); self.t[k] = self.t[k][s]; self.c[k] = self.c[k][s]

    def copy(self, sel, f, turn=None):
        """f moves the points of the copy; turn = 3 x 3 rotation (arena axes) for its normals and tangents when f turns it."""
        for k, g in sel:
            old = len(self.v[k])
            t = self.t[k][self.c[k] == g]; i, j = np.unique(t, return_inverse=True); n = len(self.v[k]); self.v[k] = np.concatenate([self.v[k], self.v[k][i]]); self.p[k] = np.concatenate([self.p[k], f(self.p[k][i])])
            self.t[k] = np.concatenate([self.t[k], n + j.reshape(-1, 3)]); self.c[k] = np.concatenate([self.c[k], np.full(len(t), self.c[k].max(initial=0) + 1)])
            if turn is not None:
                v = self.v[k][old:]; m = self.f.meshes[k]
                for n_ in ("normal", "tangent_0"):
                    if n_ in v.dtype.names: v[n_][:, :3] = self._l(v, m, self._w(v, m, v[n_][:, :3], False) @ RA.T @ np.asarray(turn, float).T @ RA, False)

    def quad(self, k, a, eu, ev, su, sv, uv0, scale, uv1, normal):
        """Rectangle a + s * eu + r * ev (s 0..su, r 0..sv metres, unit vectors in arena axes) in mesh k: uv_0 = uv0 + (s, r) * scale, light map fixed at uv1, seen from the side `normal` points to."""
        a, eu, ev, normal = (np.asarray(x, float) for x in (a, eu, ev, normal)); n = len(self.v[k]); S = [(0, 0), (su, 0), (su, sv), (0, sv)]; v = np.repeat(self.v[k][:1], 4).copy(); p = np.array([a + s * eu + r * ev for s, r in S])
        for i, (s, r) in enumerate(S): v["uv_0"][i] = [uv0[0] + s * scale[0], uv0[1] + r * scale[1]]
        if "uv_1" in v.dtype.names: v["uv_1"] = uv1
        v["color_0"] = [1, 1, 1, self.v[k]["color_0"][0][3]]; m = self.f.meshes[k]; v["normal"] = self._l(v, m, np.repeat([normal @ RA], 4, 0), False); v["tangent_0"][:, :3] = self._l(v, m, np.repeat([eu * np.sign(scale[0]) @ RA], 4, 0), False); v["tangent_0"][:, 3] = self.v[k]["tangent_0"][0][3]
        t = [[0, 1, 2], [0, 2, 3]]; fl = np.cross(p[1] - p[0], p[2] - p[0]) @ normal   # front faces have cross . normal < 0 (the stock ground, seen from above, shows as -h in kto.py)
        if fl > 0: t = [[0, 2, 1], [0, 3, 2]]
        self.v[k] = np.concatenate([self.v[k], v]); self.p[k] = np.concatenate([self.p[k], p]); self.t[k] = np.concatenate([self.t[k], n + np.array(t)]); self.c[k] = np.concatenate([self.c[k], np.full(2, self.c[k].max(initial=0) + 1)])

    def new_mesh(self, src, light=None):
        """A copy of an existing mesh (of this or another piece) without triangles at the end of this piece; light = path of the light map it should use from now on. Its vertices hang on one bone of this piece."""
        import copy
        m = copy.deepcopy(src); b = int(self.f.meshes[0].default_bone_index); m.default_bone_index = b
        if len(m.bone_indices): m.bone_indices = np.array([b], dtype=np.asarray(m.bone_indices).dtype)
        m.is_dynamic = False
        for x in m.material.textures:
            if light and "ightmap" in str(x.texture_type): x.path = light
        v = src.vertices[:1].copy(); v["bone_indices"] = 0; self.f.meshes.append(m); self.v.append(v[:0]); self.proto = getattr(self, "proto", {}); self.proto[len(self.v) - 1] = v; self.p.append(np.zeros((0, 3))); self.t.append(np.zeros((0, 3), int)); self.c.append(np.zeros(0, int)); return len(self.v) - 1

    def take(self, Q, sel, f, turn=np.eye(3), light=None, group="", mirror=False):
        """Copies connected parts of another piece Q (or of this one) into meshes of their own: f moves the points (arena axes), turn = the same rotation for directions. One new mesh per source mesh, `light` and `group`.
        Returns {source mesh: new mesh}."""
        self.taken = getattr(self, "taken", {}); out = {}; turn = np.asarray(turn, float)
        for k in sorted({k for k, _ in sel}):
            key = (Q.src, k, light, group)
            if key not in self.taken: self.taken[key] = self.new_mesh(Q.f.meshes[k], light)
            n = out[k] = self.taken[key]; m, mq = self.f.meshes[n], Q.f.meshes[k]; t = Q.t[k][np.isin(Q.c[k], [g for a, g in sel if a == k])]; i, j = np.unique(t, return_inverse=True); v = Q.v[k][i].copy(); src = Q.v[k][i]; v["bone_indices"] = 0; o = len(self.v[n])
            for d in ("normal", "tangent_0"):
                if d in v.dtype.names: v[d][:, :3] = self._l(v, m, Q._w(src, mq, src[d][:, :3], False) @ RA.T @ turn.T @ RA, False)
            t = j.reshape(-1, 3); self.v[n] = np.concatenate([self.v[n], v]); self.p[n] = np.concatenate([self.p[n], f(Q.p[k][i].copy())]); self.t[n] = np.concatenate([self.t[n], o + (t[:, ::-1] if mirror else t)]); _, g = np.unique(Q.c[k][np.isin(Q.c[k], [g for a, g in sel if a == k])], return_inverse=True); self.c[n] = np.concatenate([self.c[n], g + self.c[n].max(initial=-1) + 1])
        return out

    def add(self, k, p, normal, eu, uv0, t, color=None, uv1=None):
        """New triangles t over points p (arena axes) in mesh k: normals and the direction eu of growing u (both arena axes, one or one per point), uv, colour; turned so that they are seen from the side of the normal."""
        p = np.asarray(p, float); n = len(p); proto = self.proto[k] if k in getattr(self, "proto", {}) else self.v[k][:1]; v = np.repeat(proto, n).copy(); m = self.f.meshes[k]; N = np.broadcast_to(np.asarray(normal, float), (n, 3)); E = np.broadcast_to(np.asarray(eu, float), (n, 3)); t = np.asarray(t, int).copy()
        v["uv_0"] = uv0; v["color_0"][:, :3] = 1
        if uv1 is not None: v["uv_1"] = uv1
        if color is not None: c = np.asarray(color, float); v["color_0"][:, :c.shape[1]] = c
        v["normal"][:, :3] = self._l(v, m, N @ RA, False); v["tangent_0"][:, :3] = self._l(v, m, E @ RA, False); w = (np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]) * N[t[:, 0]]).sum(1) > 0; t[w] = t[w][:, ::-1]
        o = len(self.v[k]); self.v[k] = np.concatenate([self.v[k], v]); self.p[k] = np.concatenate([self.p[k], p]); self.t[k] = np.concatenate([self.t[k], t + o]); self.c[k] = np.concatenate([self.c[k], np.full(len(t), self.c[k].max(initial=-1) + 1)])

    def split(self, k, longest, which=None):
        """Cuts the triangles of mesh k until no edge is longer than longest(midpoints n x 3) -> metres (array): vertex colours need vertices. The rule looks at the edge alone, so neighbours stay joined. which = mask."""
        while True:
            t = self.t[k]; on = np.ones(len(t), bool) if which is None else which; e = [(0, 1), (1, 2), (2, 0)]; p = self.p[k]; M = np.zeros((len(t), 3), bool)
            for a, (i, j) in enumerate(e): A, B = p[t[:, i]], p[t[:, j]]; M[:, a] = on & (np.linalg.norm(A - B, axis=1) > longest((A + B) / 2) + 1e-6)
            if not M.any(): return
            E = np.sort(np.concatenate([t[M[:, a]][:, list(e[a])] for a in range(3)]), axis=1); U = np.unique(E, axis=0); o = len(p); mid = {tuple(x): o + i for i, x in enumerate(U.tolist())}; a, b = self.v[k][U[:, 0]], self.v[k][U[:, 1]]; v = a.copy()
            for n in v.dtype.names:
                if v[n].dtype.kind == "f": v[n] = (a[n] + b[n]) / 2
            for n in ("normal", "tangent_0"): v[n][:, :3] /= np.maximum(np.linalg.norm(v[n][:, :3], axis=1, keepdims=True), 1e-6)
            self.v[k] = np.concatenate([self.v[k], v]); self.p[k] = np.concatenate([p, (p[U[:, 0]] + p[U[:, 1]]) / 2]); T, C, O = [t[~M.any(1)]], [self.c[k][~M.any(1)]], [on[~M.any(1)]]; new = []; nc = []
            for r in np.nonzero(M.any(1))[0]:
                q = t[r].tolist(); m = [mid[tuple(sorted((q[i], q[j])))] if M[r, a] else None for a, (i, j) in enumerate(e)]; c = sum(x is not None for x in m)
                if c == 3: z = [(q[0], m[0], m[2]), (m[0], q[1], m[1]), (m[2], m[1], q[2]), (m[0], m[1], m[2])]
                elif c == 1: s = next(i for i in range(3) if m[i] is not None); A, B, D = q[s], q[(s + 1) % 3], q[(s + 2) % 3]; z = [(A, m[s], D), (m[s], B, D)]
                else: s = next(i for i in range(3) if m[i] is None); A, B, D = q[s], q[(s + 1) % 3], q[(s + 2) % 3]; x, y = m[(s + 1) % 3], m[(s + 2) % 3]; z = [(D, y, x), (A, B, x), (A, x, y)]
                new += z; nc += [self.c[k][r]] * len(z)
            self.t[k] = np.concatenate([T[0], np.array(new)]); self.c[k] = np.concatenate([C[0], np.array(nc)]); which = None if which is None else np.concatenate([O[0], np.ones(len(new), bool)])

    def drop_out(self, k, keep):
        """Keeps the triangles of mesh k whose centre fulfils keep(centres)."""
        s = keep(self.p[k][self.t[k]].mean(1)); self.t[k], self.c[k] = self.t[k][s], self.c[k][s]

    def save(self, path):
        from soulstruct.flver.face_set import FaceSet
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        for k, m in enumerate(self.f.meshes):
            used, j = np.unique(self.t[k], return_inverse=True)
            if not len(used): used, j = np.arange(3), np.zeros((0, 3), int)   # an emptied mesh keeps one degenerate triangle: the game never sees a mesh without faces
            t = j.reshape(-1, 3) if len(j) else np.zeros((1, 3), int); v = self.v[k][used].copy(); W = to_world(self.p[k][used]); v["position"] = self._l(v, m, W, True).astype("f4"); fs = m.face_sets[0]
            assert len(v) < 65535; m.vertex_arrays[0].array = v; fs.is_triangle_strip = False; fs.vertex_indices = t.astype(np.asarray(fs.vertex_indices).dtype)
            q = (W - self.T) @ self.R; lo, hi = np.minimum(lo, q.min(0)), np.maximum(hi, q.max(0))
        self.box = (lo, hi); b = self.f.bounding_box; from soulstruct.utilities.maths import Vector3
        print("  header box", b, "->", lo.round(2), hi.round(2)); b.min = Vector3(np.minimum(lo, list(b.min)).tolist()); b.max = Vector3(np.maximum(hi, list(b.max)).tolist())
        path.parent.mkdir(parents=True, exist_ok=True); path.unlink(missing_ok=True); bone_boxes(self.f); self.f.write(path)   # unlink: the library would leave a .bak
