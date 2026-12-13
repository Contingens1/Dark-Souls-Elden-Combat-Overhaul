r"""Firesage mage moveset, step 1: Jori / Inquisitor (ER c5310) clips -> c3910 Firesage skeleton (DSR spline HKX).

  python mage_clips.py [--skeleton <anibnd.dcx>] [--only 3002,0000] [--no-hkx]

Reads the target skeleton from the test package, so it can be re-run after a skeleton change (legs thread).
Writes _strata\outputs\mage\clips\<slot>.npz (+ .hkx) and clips.json. Never touches the game or the test package.

Method: world rotations are copied bone by bone (both rigs share the same bone axes). The staff has ONE constant
transform in the left hand for every clip. Jori holds the cane high; the Firesage staff forks there, so the left hand
(and the right one when it holds the staff) is moved DOWN the shaft by arm IK while the staff keeps its path in space.
"""
import argparse
import json
import logging
import re
import sys
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as Ro

sys.dont_write_bytecode = True
REPO = Path(r"G:\Projekty\workspace\ds1-elden-port")
G = REPO.parent
sys.path[:0] = [str(REPO / "tools"), str(G / "toolsy/soulstruct/src"), str(G / "toolsy/soulstruct-havok/src")]
from boss_anim_port import frames_to_arrays, parents_of, ref_arrays, to_model_space  # noqa: E402
from soulstruct.containers import Binder  # noqa: E402
from soulstruct.havok import HKX  # noqa: E402
from soulstruct.havok.fromsoft.darksouls1r import AnimationHKX as DAnim, SkeletonHKX as DSkel  # noqa: E402
from soulstruct.havok.fromsoft.eldenring import AnimationHKX, SkeletonHKX  # noqa: E402
from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3  # noqa: E402

logging.getLogger("soulstruct").setLevel(logging.ERROR)
CHR = G / "nuxe/chr"
OUT = REPO / "_strata/outputs/mage"
# S15 with the skeleton and leg clips of the legs thread (firesage_legs.py, worktree firesage-leg-movement-a7acc2)
DEF_ANIBND = REPO / "_strata/outputs/mage/base_S15_nogi/chr/c3910.anibnd.dcx"
FPS = 30.0

# Staff geometry in the L_Hammer frame (+X = crystal end), measured on the S15 mesh (staff_sections.py).
BUTT_X = -0.39
GRIP_X = 1.35                          # thin, straight part of the shaft (radius ~0.042 m)
SHAFT_X = [-0.39, -0.25, 0.05, 0.35, 0.50, 0.65, 0.95, 1.25, 1.40]   # centre line of the crooked shaft
SHAFT_Z = [-0.051, -0.033, -0.015, -0.018, -0.041, -0.029, 0.121, 0.127, 0.133]
BOOT_TIP = 0.17                        # boot sole in front of the toe joint (measured on the leg mesh)
GRIP_CENTRE = np.array([GRIP_X, 0.005, 0.130])

# Jori stands with a deep hunch that is also in his bind pose. These bones move relative to the bind pose instead, so
# the Firesage keeps his own upright back and looks ahead.
TORSO = {"Spine", "Spine1", "Spine2", "Neck", "Head", "Collar", "Jaw", "SpineArmor1", "SpineArmor2", "L_Clavicle", "R_Clavicle"}
# Root and Master have other bone axes on the two rigs (up to 120 deg apart), so they can only be copied relative to the bind
# pose. Copied as they are (S16, S17) they put the base of the spine 0.23 m in FRONT of the pelvis instead of above it.
REL = TORSO | {"Master", "Root"}

# DSR slot -> list of (ER clip, start, end) pieces; None = clip end. Pieces are cross-faded over XFADE seconds.
XFADE = 0.2
LOCO = {"0000": 1000020, "0200": 1002000, "0201": 1002001, "0202": 1002002, "0203": 1002003, "0500": 1002000,
        "0602": 1005000, "0603": 1005001, "0604": 1005002, "0605": 1005003}
HIT = {1007400: ("2000", "2001", "2002", "2003", "2300", "2301", "2302"),
       1007401: ("2010", "2011", "2012", "2013", "2330", "2331", "2332", "2333"),
       1007410: ("2020", "2360", "2361", "2362", "2363"),
       1007420: ("2030", "2400"),
       1008700: ("2040", "2430", "2431", "2432", "2433"),
       1007600: ("2200", "2201", "2202", "2203")}
# 0500 (run) is the walk too: the player wants a stately boss that never runs (2026-12-13).
# Locomotion with the legs, pelvis, step timing and root motion of the base package; only the upper body is Jori's.
BASE_LEGS = {1002000: "0200", 1002001: "0201", 1002002: "0202", 1002003: "0203"}
# Lying on the ground: feet follow the body, no foot lock.
NO_LOCK = {1007410, 1007420, 1008700, 1007600}
SLOTS = {k: [(v, 0.0, None)] for k, v in LOCO.items()}
SLOTS |= {s: [(c, 0.0, None)] for c, ss in HIT.items() for s in ss[:1]}
ALIAS = {s: ss[0] for ss in HIT.values() for s in ss[1:]}
LAST_FRAME = {"2250": "2200", "2252": "2200", "2253": "2200"}
SLOTS |= {
    "3000": [(1003011, 0.0, None)],                            # quick thrust: fireball
    "3001": [(1003010, 0.0, None)],                            # staff sweep: ground fire wave
    "3002": [(1003006, 0.0, 2.6), (1003007, 0.0, None)],       # raise and plant: eruption
    "3003": [(1003003, 0.0, 4.6), (1003003, 9.0, None)],       # staff overhead: rain of fire
    "3004": [(1003012, 0.0, None)],                            # back-hop with three fireballs
    "3005": [(1003020, 0.0, None)],                            # free-hand combustion
    "3006": [(1003000, 0.0, None)],                            # staff swing
    "3007": [(1003008, 0.0, None)],                            # heavy staff slam
    "3008": [(1003001, 0.0, None)],                            # follow-up swing after 3006
}


# Longer wind-up: (source time, new time) knots, smooth in between; after the last knot the clip only shifts.
# 3005 released its blast after 0.70 s, half of what the other spells take (1.27-1.40 s): the raise is slower and the arms
# then stay up for 0.36 s while the fire gathers.
WARP = {"3005": [(0.0, 0.0), (0.33, 0.50), (0.55, 0.84), (0.70, 1.20), (1.00, 1.50)]}


# Staff path of its own: the Firesage's skirt is far wider than Jori's robe, so the copied plant (3002) put the shaft through it.
# Knots (time, butt x, butt z, lean): lean = degrees the butt points ahead of the hands; the height stays Jori's. The staff is
# raised at an angle and straightens while it comes down, vertical at the contact (1.27 s). All values are fitted to this mesh
# (staff_clear_bvh.py), they are not from Elden Ring. torso = (time, bend forward, turn, minus = right shoulder forward) in degrees.
STAFF = {"3002": dict(
    path=[(0.00, None, None, None), (0.17, 0.62, -0.50, 5), (0.40, 0.18, -0.86, 11), (0.70, -0.14, -0.92, 14), (1.05, -0.20, -0.90, 14),
          (1.27, -0.20, -0.66, 0), (2.62, -0.20, -0.66, 0), (2.80, -0.06, -0.80, 2), (3.00, 0.36, -0.72, 3), (3.20, 0.64, -0.46, 3), (3.45, 0.64, -0.27, 0),
          (None, None, None, None)],
    torso=[(0.0, 0, 0), (0.45, 3, -12), (0.70, 2, -22), (1.02, 3, -22), (1.22, 12, -19), (2.62, 12, -19), (3.15, 0, 0)], floor=-0.03),
    # rain of fire: must not look like the eruption (player, 2026-12-13). The staff never touches the floor and never leans back:
    # it goes up at once (lift = extra height) and points forward over the player (negative lean).
    "3003": dict(
    path=[(0.00, None, None, None), (0.20, 0.70, -0.62, 0), (0.42, 0.46, -1.00, 0), (0.62, 0.00, -0.98, -2), (0.85, -0.24, -0.84, -2),
          (1.28, -0.28, -0.80, -3), (1.60, -0.20, -0.76, -9), (1.90, -0.15, -0.65, -14), (4.50, -0.15, -0.65, -14), (4.72, -0.02, -0.94, -4), (4.88, 0.20, -1.02, -2),
          (5.07, 0.48, -0.90, 0), (5.30, 0.70, -0.58, 2), (5.72, 0.67, -0.30, 0), (None, None, None, None)],
    lift=[(0.0, 0.0), (0.25, 0.05), (0.70, 0.55), (1.40, 0.60), (1.85, 0.38), (4.50, 0.38), (5.20, 0.10), (5.50, 0.0)],
    torso=[(0.0, 0, 0), (0.45, 3, -6), (0.80, 4, -15), (1.28, 0, -15), (1.80, 10, 0), (4.55, 10, 0), (5.20, 0, 0)], floor=-0.03)}


def warp(r, knots):
    from scipy.interpolate import PchipInterpolator
    a, b = np.array(knots).T
    dur = r["dur"] + b[-1] - a[-1]
    n = int(round(dur * FPS)) + 1
    t = np.arange(n) / FPS
    x = np.clip(np.where(t < b[-1], PchipInterpolator(b, a)(np.minimum(t, b[-1])), t - b[-1] + a[-1]) * FPS, 0, len(r["T"]) - 1)
    i = np.minimum(x.astype(int), len(r["T"]) - 2)
    w = x - i
    A, B = r["Q"][i], r["Q"][i + 1].copy()
    B[(A * B).sum(-1) < 0] *= -1
    q = A * (1 - w)[:, None, None] + B * w[:, None, None]
    return dict(r, T=r["T"][i] * (1 - w)[:, None, None] + r["T"][i + 1] * w[:, None, None],
                Q=q / np.linalg.norm(q, axis=2, keepdims=True), rm=r["rm"][i] * (1 - w)[:, None] + r["rm"][i + 1] * w[:, None],
                dur=(n - 1) / FPS)


def setup(sk):
    names = [b.name for b in sk.bones]
    par, ref = parents_of(sk), ref_arrays(sk)
    p, q = to_model_space(par, ref[0][None], ref[1][None])
    return dict(n=names, par=par, t=ref[0], q=ref[1], P=p[0], R=q, ix={n: i for i, n in enumerate(names)})


def arc(a, b):
    """Shortest rotation taking vectors a to b, row by row."""
    a, b = np.atleast_2d(a), np.atleast_2d(b)
    a = a / np.linalg.norm(a, axis=1, keepdims=True)
    b = b / np.linalg.norm(b, axis=1, keepdims=True)
    c = np.cross(a, b)
    s = np.linalg.norm(c, axis=1)
    ang = np.arctan2(s, (a * b).sum(1))
    return Ro.from_rotvec(c / np.maximum(s, 1e-9)[:, None] * ang[:, None])


class Retarget:
    def __init__(self, anibnd):
        sb = Binder.from_path(CHR / "c5310.anibnd.dcx")
        mc = next((e for e in sb.entries if e.name.endswith(".compendium")), None)
        se = next(e for e in sb.entries if e.name.lower() == "skeleton.hkx")
        self.s = setup(SkeletonHKX.from_bytes(se.data, compendium=HKX.from_bytes(mc.data) if mc else None).skeleton)
        de = next(e for e in Binder.from_path(anibnd).entries if e.name.lower() == "skeleton.hkx")
        self.d = setup(DSkel.from_binder_entry(de).skeleton)
        self.base = {e.name.lower(): e for e in Binder.from_path(anibnd).entries}
        d, low = self.d, {self.d["ix"]["Pelvis"]}
        for k, par in enumerate(d["par"]):
            if par in low and d["n"][k] != "Spine":
                low.add(k)
        self.lower = sorted(low | {d["ix"]["Master"], d["ix"]["Root"]})
        self.clips = {}
        for p in sorted(CHR.glob("c5310_div*.anibnd.dcx")):
            b = Binder.from_path(p)
            comp = HKX.from_bytes(next(e.data for e in b.entries if e.name.endswith(".compendium")))
            for e in b.entries:
                m = re.fullmatch(r"a(\d+)_(\d+)\.hkx", e.name)
                if m:
                    self.clips[int(m[1]) * 1000000 + int(m[2])] = (e, comp)
        s, d = self.s, self.d
        # Both rigs use the same bone axes (check_frames.py: 0 deg), so world rotations are copied as they are. Only the
        # legs get a local correction: the boots hang straight down in the bind pose while the bones splay outwards.
        self.corr = {}
        for side in "LR":
            for a, b in (("Thigh", "Calf"), ("Calf", "Foot")):
                u, v = f"{side}_{a}", f"{side}_{b}"
                k = d["ix"][u]
                bone = d["P"][d["ix"][v]] - d["P"][k]
                inv = d["R"][k][0].inv()
                self.corr[u] = arc(inv.apply(bone * (0, 1, 1)), inv.apply(bone))[0]
        self.ry = d["t"][d["ix"]["Root"]][1] / s["t"][s["ix"]["Root"]][1]
        self._grip()

    def _grip(self):
        """Constant staff transform in the left hand, from Jori's idle (cane axis and distance to the palm)."""
        s, d = self.s, self.d
        T, Q, _, _ = self.decode(1000020)
        P, R = to_model_space(s["par"], T, Q)
        c, h = s["ix"]["Cane"], s["ix"]["L_Hand"]
        # the Cane dummies (5310 FLVER) lie on local X at y -0.07, z +0.05; +X or -X is up, decided in idle
        a = R[c].apply([1.0, 0, 0])
        self.csign = 1.0 if a[0, 1] > 0 else -1.0
        a = a * self.csign
        pt = P[:, c] + R[c].apply([0.0, -0.07, 0.05])
        near = pt + a * ((P[:, h] - pt) * a).sum(1, keepdims=True)
        inv = R[h].inv()
        axis_h = inv.apply(a).mean(0)
        axis_h /= np.linalg.norm(axis_h)
        # both hand frames share the convention (rest axis differs by 3 deg); fingers are larger on the target
        lf = lambda k: np.linalg.norm(k["t"][k["ix"]["L_Finger1"]])
        axis_d = axis_h
        q0 = Ro.from_quat(d["q"][d["ix"]["L_Hammer"]])
        self.hq = arc(q0.apply([1.0, 0, 0]), axis_d)[0] * q0
        # Where the shaft goes: Jori's cane sits ~7 cm outside his finger arc, so the offset is not taken from him. Fit a
        # circle through the target's own curled finger joints, in the plane across the staff.
        hand = {h_d: Ro.identity() for h_d in [d["ix"]["L_Hand"]]}
        pos = {d["ix"]["L_Hand"]: np.zeros(3)}
        rot0 = R[h].inv()
        pts = []
        for k, name in enumerate(d["n"]):
            if not re.match(r"L_Finger\d", name):
                continue
            par = d["par"][k]
            pos[k] = pos[par] + hand[par].apply(d["t"][k])
            hand[k] = (rot0 * R[s["ix"][name]])[0]
            if not name.startswith("L_Finger4"):
                pts.append(self.hq.inv().apply(pos[k]))
        yz = np.array(pts)[:, 1:]
        sol = np.linalg.lstsq(np.c_[2 * yz, np.ones(len(yz))], (yz ** 2).sum(1), rcond=None)[0]
        rad = float(np.sqrt(sol[2] + sol[0] ** 2 + sol[1] ** 2))
        centre = np.array([np.mean([p[0] for p in pts]), sol[0], sol[1]])
        off_d = self.hq.apply(centre)
        self.ht = off_d - self.hq.apply(GRIP_CENTRE)
        self.hand = lf(d) / lf(s)
        self.fist_x = float(GRIP_X - centre[0])                  # left wrist projected on the shaft
        print(f"grip: rest axis {q0.apply([1, 0, 0]).round(2)} -> {axis_d.round(2)}, fist centre {centre.round(3)}, joint circle radius {rad:.3f} m")

    def decode(self, clip):
        e, comp = self.clips[clip]
        c = AnimationHKX.from_bytes(e.data, compendium=comp).animation_container
        ci = c.to_interleaved_container() if c.is_spline else c
        s = self.s
        T, Q = frames_to_arrays(ci.interleaved_data, list(c.hkx_binding.transformTrackToBoneIndices), len(s["n"]),
                                (s["t"], s["q"]))
        dur = float(c.hkx_animation.duration)
        rm = np.asarray(c.get_reference_frame_samples(), float) if c.hkx_animation.extractedMotion else np.zeros((len(T), 4))
        n = max(2, int(round(dur * FPS)) + 1)
        if len(T) != n:  # 60 fps clips: take the nearest source frame
            k = np.linspace(0, len(T) - 1, n).round().astype(int)
            T, Q = T[k], Q[k]
        rm = np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rm)), rm[:, i]) for i in range(4)], 1)
        return T, Q, rm, dur

    def fist(self, W, f, axis):
        """Centre of the right fist in the R_Hand frame: circle through the curled finger joints across the shaft."""
        d = self.d
        rh = d["ix"]["R_Hand"]
        inv = W[rh][f].inv()
        pos, pts = {rh: np.zeros(3)}, []
        for k, name in enumerate(d["n"]):
            if re.match(r"R_Finger\d", name):
                par = d["par"][k]
                pos[k] = pos[par] + (inv * W[par][f]).apply(d["t"][k])
                if not name.startswith("R_Finger4"):
                    pts.append(pos[k])
        pts, ax = np.array(pts), inv.apply(axis)
        e1 = np.cross(ax, [0.3, 0.5, 0.8])
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(ax, e1)
        uv = np.c_[pts @ e1, pts @ e2]
        sol = np.linalg.lstsq(np.c_[2 * uv, np.ones(len(uv))], (uv ** 2).sum(1), rcond=None)[0]
        return e1 * sol[0] + e2 * sol[1] + ax * (pts @ ax).mean() * 0

    @staticmethod
    def sole(k, P, R, side, z):
        """World height of a point of the sole: on the floor under the foot bone (+z heel, -z toe) in the bind pose."""
        i = k["ix"][f"{side}_Foot"]
        loc = k["R"][i][0].inv().apply(np.array([0.0, -k["P"][i][1], z]))
        return (P[:, i] + R[i].apply(loc))[:, 1]

    def arm_ik(self, side, W, P, t, target, chain=("UpperArm", "Forearm", "Hand"), carry=False):
        """Move one hand (or foot) to `target` (world, per frame): rotate the two bones above, keep its own world rotation."""
        d = self.d
        u, f, h = (d["ix"][f"{side}_{b}"] for b in chain)
        S, E, H = P[:, u], P[:, f], P[:, h]
        l1, l2 = np.linalg.norm(E - S, axis=1), np.linalg.norm(H - E, axis=1)
        v = target - S
        dist = np.linalg.norm(v, axis=1)
        dc = np.clip(dist, np.abs(l1 - l2) + 0.05, (l1 + l2) * 0.985)
        dirv = v / dist[:, None]
        H2 = S + dirv * dc[:, None]
        pole = E - S
        if carry:                                                # elbow side turns with the arm: no flip on large moves
            old = (H - S) / np.linalg.norm(H - S, axis=1, keepdims=True)
            pole = arc(old, dirv).apply(pole - old * (pole * old).sum(1, keepdims=True))
        pole = pole - dirv * (pole * dirv).sum(1, keepdims=True)
        pole /= np.maximum(np.linalg.norm(pole, axis=1, keepdims=True), 1e-6)
        x = (l1 ** 2 - l2 ** 2 + dc ** 2) / (2 * dc)
        E2 = S + dirv * x[:, None] + pole * np.sqrt(np.maximum(l1 ** 2 - x ** 2, 0))[:, None]
        return {u: arc(E - S, E2 - S) * W[u], f: arc(H - E, H2 - E2) * W[f], h: W[h]}, np.abs(dist - dc)

    def base_clip(self, slot):
        d = self.d
        c = DAnim.from_bytes(self.base[f"a00_{slot}.hkx"].data).animation_container
        T, Q = frames_to_arrays(c.to_interleaved_container().interleaved_data, list(c.hkx_binding.transformTrackToBoneIndices),
                                len(d["n"]), (d["t"], d["q"]))
        dur, n = float(c.hkx_animation.duration), len(T)
        rm = np.asarray(c.get_reference_frame_samples(), float) if c.hkx_animation.extractedMotion else np.zeros((n, 4))
        return T, Q, np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rm)), rm[:, i]) for i in range(4)], 1), dur

    def match(self, clip, T, Q, base):
        """Resample Jori's clip to the base clip's length; walk cycles are also shifted to the same step phase."""
        s, d = self.s, self.d
        n, m = len(base[0]), len(T)
        t = np.linspace(0, 1, n)
        ax = 0 if BASE_LEGS[clip] in ("0202", "0203") else 2
        sep = lambda k, t_, q_: (lambda P: P[:, k["ix"]["L_Foot"], ax] - P[:, k["ix"]["R_Foot"], ax])(to_model_space(k["par"], t_, q_)[0])
        a, b = sep(d, base[0], base[1]), sep(s, T, Q)
        c, ph = max((float(np.corrcoef(a, np.interp((t + p) % 1.0, np.linspace(0, 1, m), b))[0, 1]), p) for p in np.linspace(0, 1, 181)[:-1])
        t = (t + ph) % 1.0
        t[-1] = t[0]
        print(f"  {clip}: legs from base {BASE_LEGS[clip]}, step phase {ph:.2f} (correlation {c:.2f})")
        x = t * (m - 1)
        i = np.minimum(x.astype(int), m - 2)
        w = (x - i)[:, None, None]
        A, B = Q[i], Q[i + 1].copy()
        B[(A * B).sum(-1) < 0] *= -1
        q = A * (1 - w) + B * w
        return T[i] * (1 - w) + T[i + 1] * w, q / np.linalg.norm(q, axis=2, keepdims=True)

    def foot_lock(self, clip, Ps, rm, dur, W, P, t):
        """A planted foot stays where it is in the world and never sinks below the floor. Contacts come from Jori's own toe
        (low and slow); between contacts the correction changes smoothly while the foot is in the air."""
        s, d = self.s, self.d
        F, fixed, rep = len(P), {}, []
        yaw = Ro.from_rotvec(np.outer(rm[:, 3], [0, 1, 0]))
        for side in "LR":
            ks, kd = s["ix"][f"{side}_Toe0"], d["ix"][f"{side}_Toe0"]
            ws, wd = yaw.apply(Ps[:, ks]) + rm[:, :3], yaw.apply(P[:, kd]) + rm[:, :3]
            v = np.linalg.norm(np.gradient(ws[:, [0, 2]], axis=0), axis=1) * FPS
            c = (Ps[:, ks, 1] < np.percentile(Ps[:, ks, 1], 10) + 0.03) & (v < 0.35)
            c[0] = c[-1] = True
            seg, i = [], 0
            while i < F:
                if c[i]:
                    j = i
                    while j + 1 < F and c[j + 1]:
                        j += 1
                    if j - i >= 2 or i == 0 or j == F - 1:
                        seg.append((i, j, wd[0] if i == 0 else wd[-1] if j == F - 1 else wd[i:j + 1].mean(0)))
                    i = j + 1
                else:
                    i += 1
            dl = np.zeros((F, 3))
            for q, (i, j, at) in enumerate(seg):
                dl[i:j + 1] = at - wd[i:j + 1]
                if i == 0 and j == F - 1:                         # never lifted: end where the next clip expects the foot
                    dl *= 1 - np.linspace(0, 1, F)[:, None] ** 4
                if q + 1 < len(seg):
                    i2 = seg[q + 1][0]
                    d2 = seg[q + 1][2] - wd[i2]
                    k = np.arange(1, i2 - j) / (i2 - j)
                    k = (k * k * (3 - 2 * k))[:, None]
                    dl[j + 1:i2] = dl[j] * (1 - k) + d2 * k
            dl[:, 1] = 0
            dl = yaw.inv().apply(dl)
            fo = d["ix"][f"{side}_Foot"]
            low = np.min([self.sole(d, P, W, side, 0.14)] + [self.ball(P, W, side)] + [self.tip(P, W, side)], axis=0)
            lift = np.maximum(0, -0.004 - low)
            if lift.max() > 0:
                lift = np.maximum(lift, np.convolve(np.pad(lift, 2, mode="edge"), np.ones(5) / 5, mode="valid"))
            dl[:, 1] = lift
            fx, miss = self.arm_ik(side, W, P, t, P[:, fo] + dl, ("Thigh", "Calf", "Foot"))
            fixed |= fx
            rep.append(f"{side} contacts {len(seg)} moved {np.abs(dl[:, [0, 2]]).max():.2f} lift {lift.max():.2f} miss {miss.max():.2f}")
        print(f"  {clip}: foot lock " + "; ".join(rep))
        return fixed

    def ball(self, P, W, side):
        """Height of the sole under the toe joint, carried by the foot bone."""
        d = self.d
        k, j = d["ix"][f"{side}_Foot"], d["ix"][f"{side}_Toe0"]
        loc = d["R"][k][0].inv().apply(d["P"][j] * (1, 0, 1) - d["P"][k])
        return (P[:, k] + W[k].apply(loc))[:, 1]

    def tip(self, P, W, side):
        """Height of the tip of the boot, carried by the toe bone."""
        d = self.d
        j = d["ix"][f"{side}_Toe0"]
        loc = d["R"][j][0].inv().apply(np.array([0.0, -d["P"][j][1], -BOOT_TIP]))
        return (P[:, j] + W[j].apply(loc))[:, 1]

    def piece(self, clip):
        s, d = self.s, self.d
        T, Q, rm, dur = self.decode(clip)
        base = self.base_clip(BASE_LEGS[clip]) if clip in BASE_LEGS else None
        if base:
            T, Q = self.match(clip, T, Q, base)
            rm, dur = base[2], base[3]
        F = len(T)
        Ps, Rs = to_model_space(s["par"], T, Q)
        t = np.broadcast_to(d["t"], (F, len(d["n"]), 3)).copy()
        a, m, b = s["ix"]["Root"], s["ix"]["Master"], d["ix"]["Root"]
        t[:, b] += (T[:, a] - s["t"][a] + T[:, m] - s["t"][m]) * self.ry
        hm, lh, rh = d["ix"]["L_Hammer"], d["ix"]["L_Hand"], d["ix"]["R_Hand"]
        t[:, hm] = self.ht
        legs = {}
        if base:
            t[:, self.lower] = base[0][:, self.lower]
            _, Rb = to_model_space(d["par"], base[0], base[1])
            legs = {k: Rb[k] for k in self.lower}

        def solve(fixed):
            fixed = legs | fixed
            W = []
            for k, name in enumerate(d["n"]):
                p = W[d["par"][k]] if d["par"][k] >= 0 else Ro.identity()
                if k in fixed:
                    w = fixed[k]
                elif name == "L_Hammer":
                    w = p * self.hq
                elif name in REL:
                    i = s["ix"][name]
                    w = Rs[i] * s["R"][i].inv() * d["R"][k]
                elif name in s["ix"]:
                    w = Rs[s["ix"][name]] * self.corr.get(name, Ro.identity())
                else:
                    w = p * Ro.from_quat(d["q"][k])
                W.append(w)
            P = np.zeros((F, len(W), 3))
            for k in range(len(W)):
                p = d["par"][k]
                P[:, k] = t[:, k] if p < 0 else P[:, p] + W[p].apply(t[:, k])
            return W, P

        W, P = solve({})
        # Ground the soles: lowest of heel / toe points must be as high as Jori's (scaled), per frame, lightly smoothed.
        low_s = np.min([self.sole(s, Ps, Rs, side, z) for side in "LR" for z in (0.06, -0.17)], axis=0) * self.ry
        low_d = np.min([self.sole(d, P, W, side, z) for side in "LR" for z in (0.08, -0.24)], axis=0)
        fix = low_s - low_d
        if F > 8:
            fix = np.convolve(np.pad(fix, 2, mode="edge"), np.ones(5) / 5, mode="valid")
        if not base:
            t[:, b, 1] += fix
        W, P = solve({})
        if not base and clip not in NO_LOCK:
            legs = self.foot_lock(clip, Ps, rm, dur, W, P, t)
            W, P = solve({})
        ax = W[hm].apply([1.0, 0, 0])
        grip = P[:, hm] + W[hm].apply(GRIP_CENTRE)          # where the shaft meets the palm now
        # wanted: butt on the floor exactly when Jori's cane tip is; the cane tip height in Jori's scale
        c = s["ix"]["Cane"]
        cax = Rs[c].apply([self.csign, 0, 0])
        if not hasattr(self, "tip_len"):                     # idle first: cane length below the palm
            lh_s = Ps[:, s["ix"]["L_Hand"]]
            self.tip_len = float((lh_s[:, 1] / cax[:, 1]).mean())
            self.drop = float((grip[:, 1] / ax[:, 1]).mean()) - (GRIP_X - BUTT_X)
            print(f"hand moves {self.drop:.2f} m down the staff")
        dl = -ax * self.drop
        if base:                                                # this pelvis rides higher than Jori's: let the butt touch the ground
            butt = (P[:, hm] + W[hm].apply([BUTT_X, 0.0, -0.051]) + dl)[:, 1]
            dl = dl - np.array([0, 1.0, 0]) * butt.min()
        # right hand: while Jori's right hand is on the cane, put ours on the shaft at the same place and distance
        pt = Ps[:, c] + Rs[c].apply([0.0, -0.07, 0.05])
        sl, sr = Ps[:, s["ix"]["L_Hand"]], Ps[:, s["ix"]["R_Hand"]]
        along = ((sr - sl) * cax).sum(1, keepdims=True)
        perp = (sr - pt) - cax * ((sr - pt) * cax).sum(1, keepdims=True)
        w = np.clip((0.45 - np.linalg.norm(perp, axis=1)) / 0.23, 0, 1)
        w = np.convolve(np.pad(w * w * (3 - 2 * w), 2, mode="edge"), np.ones(5) / 5, mode="valid")
        fixed = {}
        if w.max() > 0.01:
            at = np.minimum(along * self.hand, -0.24)                # below the left fist, never through it
            x = self.fist_x + at[:, 0]                               # staff-local position of the right fist
            bend = np.c_[np.zeros(F), np.zeros(F), np.interp(x, SHAFT_X, SHAFT_Z) - GRIP_CENTRE[2]]
            hold = np.flatnonzero(w > 0.95)
            f0 = int(hold[len(hold) // 2]) if len(hold) else int(np.argmax(w))
            rel = ax * at + W[hm].apply(bend) - W[rh].apply(self.fist(W, f0, ax[f0]))
            sh, reach = P[:, d["ix"]["R_UpperArm"]], 0.975 * sum(
                np.linalg.norm(d["t"][d["ix"][n]]) for n in ("R_Forearm", "R_Hand"))
            for it in range(6):
                # the Firesage's shoulders are twice as wide as Jori's: bring the staff towards the chest until the right hand
                # reaches it; horizontal only, so the butt stays on the floor
                lw = P[:, lh] + dl
                foot = grip + dl + ax * ((lw - grip - dl) * ax).sum(1, keepdims=True)
                want = foot + rel
                v = want - sh
                dist = np.linalg.norm(v, axis=1, keepdims=True)
                short = v * np.maximum(1 - reach / dist, 0) * w[:, None] * (1.3, 0, 1.3)
                if it == 5 or np.abs(short).max() < 0.005:
                    break
                k = np.hanning(13) / np.hanning(13).sum()
                short = np.stack([np.convolve(np.pad(short[:, i], 6, mode="edge"), k, mode="valid") for i in range(3)], 1)
                dl = dl - short
            fr, rmiss = self.arm_ik("R", W, P, t, P[:, rh] * (1 - w[:, None]) + want * w[:, None])
            fixed |= fr
            if len(hold):
                print(f"  {clip}: right fist at staff x {x[hold].min():.2f}..{x[hold].max():.2f}, misses by {rmiss[hold].max():.2f} m, "
                      f"staff moved {np.linalg.norm(dl + ax * self.drop, axis=1).max():.2f} m")
        fl, miss = self.arm_ik("L", W, P, t, P[:, lh] + dl)
        fixed |= fl
        W, P = solve(fixed)
        q = np.stack([((W[p].inv() if p >= 0 else Ro.identity()) * W[k]).as_quat() for k, p in enumerate(d["par"])], 1)
        return dict(T=t, Q=q, rm=rm, dur=dur, ik_miss=float(miss.max()), rhold=float(w.max()))

    def staff_path(self, r, cfg):
        """Move the staff along its own path (see STAFF); hands keep their grip, arms follow by IK, the torso may bend a little."""
        from scipy.interpolate import PchipInterpolator
        d = self.d
        ix, F = d["ix"], len(r["T"])
        time = np.arange(F) / FPS
        hm, lh, rh = ix["L_Hammer"], ix["L_Hand"], ix["R_Hand"]
        P, R = to_model_space(d["par"], r["T"], r["Q"])
        hold = lambda P_, R_: (P_[:, hm] + R_[hm].apply([BUTT_X, 0.0, -0.051]), R_[hm].apply([1.0, 0, 0]))
        butt, ax = hold(P, R)
        RL, RH = R[hm], R[rh]
        v = P[:, rh] - butt
        off = np.linalg.norm(v - ax * (v * ax).sum(1, keepdims=True), axis=1)
        w = np.clip((0.55 - off) / 0.28, 0, 1)
        w = np.convolve(np.pad(w * w * (3 - 2 * w), 2, mode="edge"), np.ones(5) / 5, mode="valid")[:, None]
        # new butt position and shaft direction
        lean0 = np.degrees(np.arctan2(ax[:, 2], ax[:, 1]))
        kn = [((0.0 if i == 0 else time[-1]), butt[-(i > 0), 0], butt[-(i > 0), 2], lean0[-(i > 0)]) if k[1] is None else k
              for i, k in enumerate(cfg["path"])]
        kt, kx, kz, kl = np.array(kn, float).T
        kx, kz, kl = (PchipInterpolator(kt, c)(time) for c in (kx, kz, kl))
        side = np.interp(time, [0, 0.3, time[-1] - 0.3, time[-1]], [1, 0, 0, 1]) * ax[:, 0]
        ax2 = np.c_[side, np.cos(np.radians(kl)), np.sin(np.radians(kl))]
        ax2 /= np.linalg.norm(ax2, axis=1, keepdims=True)
        y = butt[:, 1]
        e = cfg["floor"]                                         # the butt sinks into the floor no deeper than this (smooth limit)
        y = np.where(y < 0, e * (1 - np.exp(np.minimum(y, 0) / -e)), y)
        if "lift" in cfg:
            lt, lv = np.array(cfg["lift"], float).T
            y = y + PchipInterpolator(lt, lv)(np.minimum(time, lt[-1]))
        butt2 = np.c_[kx, y, kz]
        turn = arc(ax, ax2)
        move = lambda p: butt2 + turn.apply(p - butt)            # rigid motion of the staff with both hands
        want_l, want_r = move(P[:, lh]), P[:, rh] * (1 - w) + move(P[:, rh]) * w
        want_r = want_r + ax2 * cfg.get("grip", 0.0) * w
        rot_l = turn * R[lh]
        rot_r = Ro.from_rotvec(turn.as_rotvec() * w) * RH
        # torso
        W = [R[k] for k in range(len(d["n"]))]
        bt, bend, yaw = np.array(cfg["torso"], float).T
        bend, yaw = (np.radians(PchipInterpolator(bt, c)(np.minimum(time, bt[-1]))) for c in (bend, yaw))
        share = {"Spine": 1 / 3, "Spine1": 2 / 3}
        fw = {}
        for k, name in enumerate(d["n"]):
            p = d["par"][k]
            f = share.get(name, 0.4 if name in ("Neck", "Head") else 1.0 if name == "Spine2" else fw.get(p, 0.0) if p >= 0 else 0.0)
            fw[k] = f
            if f:
                W[k] = Ro.from_rotvec(np.c_[0 * yaw, yaw * f, 0 * yaw]) * Ro.from_rotvec(np.c_[-bend * f, 0 * bend, 0 * bend]) * R[k]

        def place():
            X = np.zeros_like(P)
            for k in range(len(W)):
                p = d["par"][k]
                X[:, k] = r["T"][:, k] if p < 0 else X[:, p] + W[p].apply(r["T"][:, k])
            return X

        kids = {lh: rot_l * R[lh].inv(), rh: rot_r * R[rh].inv()}
        for k in range(len(W)):
            a = k
            while a >= 0 and a not in kids:
                a = d["par"][a]
            if a >= 0:
                W[k] = kids[a] * R[k]
        miss = []
        for s, want in (("L", want_l), ("R", want_r)):
            X = place()
            old = {ix[f"{s}_{b}"]: W[ix[f"{s}_{b}"]] for b in ("UpperArm", "Forearm")}
            fx, m = self.arm_ik(s, W, X, None, want, carry=True)
            miss.append(m)
            for k, q in fx.items():
                W[k] = q
            for k in range(len(W)):                               # twist / armour bones hanging on the two arm bones
                a = d["par"][k]
                while a >= 0 and a not in old and a not in kids:
                    a = d["par"][a]
                if a in old and k not in old and k not in kids:
                    W[k] = W[a] * old[a].inv() * W[k]
        X = place()
        q = np.stack([((W[p].inv() if p >= 0 else Ro.identity()) * W[k]).as_quat() for k, p in enumerate(d["par"])], 1)
        for f in range(1, F):
            q[f, (q[f - 1] * q[f]).sum(-1) < 0] *= -1
        b3, _ = hold(X, W)
        print(f"  staff path: reach missed by L {miss[0].max():.3f} (f{miss[0].argmax()}) R {(miss[1] * w[:, 0]).max():.3f} "
              f"(f{(miss[1] * w[:, 0]).argmax()}) m, butt off its path {np.linalg.norm(b3 - butt2, axis=1).max():.3f} m")
        return dict(r, Q=q, ik_miss=float(max(miss[0].max(), (miss[1] * w[:, 0]).max())))

    def build(self, parts):
        out = None
        for clip, a, b in parts:
            r = self.piece(clip)
            i0, i1 = int(round(a * FPS)), int(round((r["dur"] if b is None else b) * FPS)) + 1
            T, Q, rm = r["T"][i0:i1], r["Q"][i0:i1], r["rm"][i0:i1]
            if out is None:
                out = dict(T=T, Q=Q, rm=rm, ik_miss=r["ik_miss"], rhold=r["rhold"])
                continue
            n = int(round(XFADE * FPS))
            w = np.linspace(0, 1, n + 2)[1:-1]
            A, B = out["Q"][-n:], Q[:n].copy()
            B[(A * B).sum(-1) < 0] *= -1
            mixq = A * (1 - w)[:, None, None] + B * w[:, None, None]
            mixt = out["T"][-n:] * (1 - w)[:, None, None] + T[:n] * w[:, None, None]
            base = out["rm"][-n:]
            rm = rm - rm[0] + base[0]
            out = dict(T=np.concatenate([out["T"][:-n], mixt, T[n:]]), Q=np.concatenate([out["Q"][:-n], mixq, Q[n:]]),
                       rm=np.concatenate([out["rm"][:-n], rm]), ik_miss=max(out["ik_miss"], r["ik_miss"]),
                       rhold=max(out["rhold"], r["rhold"]))
        q = out["Q"] / np.linalg.norm(out["Q"], axis=2, keepdims=True)
        for f in range(1, len(q)):
            q[f, (q[f - 1] * q[f]).sum(-1) < 0] *= -1
        out["Q"], out["dur"] = q, (len(q) - 1) / FPS
        return out


def to_hkx(names, r):
    fr = [[TRSTransform(Vector3(t), Quaternion(q), Vector3.one()) for t, q in zip(a, b)] for a, b in zip(r["T"], r["Q"])]
    rm = r["rm"] - r["rm"][0]
    rm = None if np.abs(rm).max() < 1e-4 else rm.astype(np.float32)
    data = bytes(DAnim.from_minimal_data_interleaved(
        fr, list(range(len(names))), root_motion_array=rm, original_skeleton_name="Master", frame_rate=FPS,
        track_names=names).to_spline_hkx().to_bytes())
    c = DAnim.from_bytes(data).animation_container
    T, Q = frames_to_arrays(c.to_interleaved_container().interleaved_data, list(c.hkx_binding.transformTrackToBoneIndices),
                            len(names), (r["T"][0], r["Q"][0]))
    Q /= np.linalg.norm(Q, axis=2, keepdims=True)
    pe = float(np.linalg.norm(T - r["T"], axis=2).max())
    re_ = float(np.degrees(2 * np.arccos(np.clip(np.abs((Q * r["Q"]).sum(-1)), 0, 1))).max())
    assert len(T) == len(r["T"]) and abs(float(c.hkx_animation.duration) - r["dur"]) < 1e-3
    assert pe < 0.005 and re_ < 0.6, (pe, re_)
    return data, pe, re_


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skeleton", type=Path, default=DEF_ANIBND)
    ap.add_argument("--only")
    ap.add_argument("--no-hkx", action="store_true")
    ap.add_argument("--clips", type=Path, default=OUT / "clips", help="output folder")
    a = ap.parse_args()
    a.clips.mkdir(parents=True, exist_ok=True)
    rt = Retarget(a.skeleton)
    d = rt.d
    rt.piece(1000020)  # fixes the hand drop from the idle pose
    rep = {}
    for slot, parts in sorted(SLOTS.items()):
        if a.only and slot not in a.only.split(","):
            continue
        r = rt.build(parts)
        if slot in WARP:
            r = warp(r, WARP[slot])
        if slot in STAFF:
            r = rt.staff_path(r, STAFF[slot])
        P, R = to_model_space(d["par"], r["T"], r["Q"])
        h = d["ix"]["L_Hammer"]
        butt = P[:, h] + R[h].apply([BUTT_X, 0.0, -0.051])
        feet = np.minimum(P[:, d["ix"]["L_Foot"], 1], P[:, d["ix"]["R_Foot"], 1])
        rm = r["rm"] - r["rm"][0]
        rep[slot] = dict(src=parts, dur=round(r["dur"], 3), move=rm[-1, :3].round(2).tolist(), yaw=round(float(np.degrees(rm[-1, 3]))),
                         butt_y=[round(float(butt[:, 1].min()), 2), round(float(butt[:, 1].max()), 2)],
                         butt_floor_t=round(float(np.argmax(butt[:, 1] < 0.08) / FPS), 2) if slot == "3002" else None,
                         low_foot_y=[round(float(feet.min()), 2), round(float(feet.max()), 2)],
                         ik_miss=round(r["ik_miss"], 3), right_on_staff=round(r["rhold"], 2))
        if not a.no_hkx:
            data, pe, re_ = to_hkx(d["n"], r)
            (a.clips / f"{slot}.hkx").write_bytes(data)
            rep[slot] |= dict(pos_err=round(pe, 5), rot_err=round(re_, 3))
        np.savez_compressed(a.clips / f"{slot}.npz", T=r["T"], Q=r["Q"], rm=rm, dur=r["dur"])
        print(slot, json.dumps({k: v for k, v in rep[slot].items() if k != "src" and v is not None}), flush=True)
    if not a.only and a.clips == OUT / "clips":
        (OUT / "clips.json").write_text(json.dumps(dict(skeleton=str(a.skeleton), drop=rt.drop, clips=rep), indent=1))


if __name__ == "__main__":
    main()
