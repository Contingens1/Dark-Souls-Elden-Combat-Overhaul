r"""Render a boss animation as a stick-figure contact sheet (PNG, no matplotlib/PIL) + text summary.

  python tools\anim_sheet.py c2232 a00_3008.hkx out.png [panels]     (DSR boss, files in work\boss_port\dsr_<chr>\anibnd)
  python tools\anim_sheet.py c2232 path\to\any.hkx out.png [panels]  (e.g. a ported clip; same skeleton as the boss)

Generalised copy of work\analizy\boss_views\render_anim.py (which is hard-wired to Artorias c4100 and R_weapon):
works for bosses without a weapon bone or standard humanoid bone names.

Each panel = one moment, orthographic view from the character's front-right, 45 deg, slightly from above.
The panel is centred on the pelvis/body root; the 1 m ground grid stays fixed in the world, so root motion shows as
the grid sliding. Grey ring = start position. Colours: red = right arm + sword, blue = left arm,
green = legs, white = spine/head. Sword = R Hand -> R_weapon extended to 1.4 m.
"""
from __future__ import annotations

import json
import struct
import sys
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from boss_anim_port import BP, frames_to_arrays, parents_of, ref_arrays, to_model_space  # noqa: E402
from havokbridge import load_havok  # noqa: E402

MAIN = ["Pelvis", "Spine", "Spine1", "Neck", "Head", "L Clavicle", "L UpperArm", "L Forearm", "L Hand",
        "R Clavicle", "R UpperArm", "R Forearm", "R Hand", "R_weapon", "L Thigh", "L Calf", "L Foot", "L Toe0",
        "R Thigh", "R Calf", "R Foot", "R Toe0"]


def find_bone(names: list[str], exact: tuple[str, ...], substr: tuple[str, ...] = ()) -> int | None:
    low = [n.lower() for n in names]
    norm = [n.lower().replace("_", " ").replace("-", " ").strip() for n in names]
    for cand in exact:
        c = cand.lower()
        if c in low:
            return low.index(c)
        cn = c.replace("_", " ").replace("-", " ").strip()
        if cn in norm:
            return norm.index(cn)
    for sub in substr:
        s = sub.lower()
        for i, n in enumerate(low):
            if s in n:
                return i
    return None


BONES = {}  # filled by load(): animated rotations and the bind pose, for points given by the model's dummies


def load(chr_id: str, fname: str):
    load_havok()
    from soulstruct.havok.fromsoft import darksouls1r as d
    dd = BP / f"dsr_{chr_id}" / "anibnd"
    sk = d.SkeletonHKX.from_path(next(p for p in dd.iterdir() if p.name.lower() == "skeleton.hkx")).skeleton
    src = Path(fname) if ("/" in fname or "\\" in fname) else next(p for p in dd.iterdir() if p.name.lower() == fname.lower())
    an = d.AnimationHKX.from_path(src)
    c = an.animation_container
    ci = c.to_interleaved_container() if c.is_spline else c
    names = [b.name for b in sk.bones]
    T, Q = frames_to_arrays(ci.interleaved_data, list(c.hkx_binding.transformTrackToBoneIndices), len(names),
                            ref_arrays(sk))
    P, rots = to_model_space(parents_of(sk), T, Q)
    bt, bq = ref_arrays(sk)[:2]
    bind_p, bind_r = to_model_space(parents_of(sk), np.asarray(bt)[None], np.asarray(bq)[None])
    BONES.update(rots=rots, bind_p=bind_p[0], bind_r=bind_r)
    wpn_idx = find_bone(names, ("R_weapon", "R weapon", "Weapon_R", "Weapon"), ("r_weapon", "r weapon"))
    if wpn_idx is not None:
        blade = rots[wpn_idx].apply(np.array([0.0, 0.0, -1.0]))  # -Z = blade (calibrated)
    else:
        blade = None
    F = P.shape[0]
    try:
        rm = c.get_reference_frame_samples().astype(np.float64)
    except ValueError:
        rm = np.zeros((F, 4))
    dur = float(c.hkx_animation.duration)
    return names, parents_of(sk), P, rm, dur, blade


def world(P, rm, i, n_rm):
    j = min(int(round(i * (n_rm - 1) / max(P.shape[0] - 1, 1))), n_rm - 1)
    x, y, z, yaw = rm[j]
    cs, sn = np.cos(yaw), np.sin(yaw)
    p = P[i]
    w = np.stack([cs * p[:, 0] + sn * p[:, 2], p[:, 1], -sn * p[:, 0] + cs * p[:, 2]], axis=1)
    return w + np.array([x, y, z]), np.array([x, y, z]), yaw


def dummy_track(names, P, bone, point):
    """Per-frame model-space positions of a point given in bind-pose model space that follows `bone`."""
    b = names.index(bone)
    local = BONES["bind_r"][b][0].inv().apply(np.asarray(point) - BONES["bind_p"][b])
    return P[:, b] + BONES["rots"][b].apply(local)


def to_world(p, root, yaw):
    cs, sn = np.cos(yaw), np.sin(yaw)
    return np.array([cs * p[0] + sn * p[2], p[1], -sn * p[0] + cs * p[2]]) + root


def hit_tracks(names, P, clip):
    """(weapon lines, hit marks) from <hits.json>: the weapon is every hit segment on a weapon bone in any clip of the
    character; the marks are the segments of this clip's hits with their start time."""
    hits = json.loads(Path(sys.argv[sys.argv.index("--hits") + 1]).read_text(encoding="utf-8"))
    weapon, marks, seen = [], [], set()
    for cid, events in hits.items():
        for e in events:
            for b1, p1, b2, p2 in (s[:4] for s in e["segs"]):
                key = (b1, tuple(p1), b2, tuple(p2))
                pair = (dummy_track(names, P, b1, p1), dummy_track(names, P, b2, p2))
                if cid == clip:
                    marks.append((e["t"], pair))
                if key not in seen and any(w in b1.lower() for w in ("hammer", "axe", "weapon", "sword")):
                    seen.add(key)
                    weapon.append(pair)
    return weapon, marks


def project(pts, az=np.radians(70), el=np.radians(12)):
    # camera in front-right of the character (forward = -Z)
    x, y, z = pts[..., 0], pts[..., 1], pts[..., 2]
    xr = x * np.cos(az) + z * np.sin(az)
    zr = -x * np.sin(az) + z * np.cos(az)
    u = xr
    v = y * np.cos(el) - zr * np.sin(el)
    return np.stack([u, v], axis=-1)


class Canvas:
    def __init__(s, w, h):
        s.w, s.h = w, h
        s.a = np.zeros((h, w, 3), np.uint8)
        s.a[:] = (24, 24, 28)

    def dot(s, x, y, col, r):
        xi, yi = int(round(x)), int(round(y))
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx * dx + dy * dy <= r * r and 0 <= xi + dx < s.w and 0 <= yi + dy < s.h:
                    s.a[yi + dy, xi + dx] = col

    def line(s, p0, p1, col, r=1):
        n = int(max(abs(p1[0] - p0[0]), abs(p1[1] - p0[1])) * 2) + 1
        for t in np.linspace(0, 1, n):
            s.dot(p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t, col, r)

    def png(s, path):
        raw = b"".join(b"\x00" + s.a[y].tobytes() for y in range(s.h))
        def chunk(t, d):
            return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
        Path(path).write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", s.w, s.h, 8, 2, 0, 0, 0))
                               + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def colour(name: str):
    n = name.lower()
    if any(k in n for k in ("thigh", "calf", "foot", "toe", "leg", "shin", "ankle")):
        return (110, 210, 110)
    if n.startswith(("r ", "r_", "bip01 r ")) or n.endswith(("_r", " r")) or "weapon" in n:
        return (235, 80, 70)
    if n.startswith(("l ", "l_", "bip01 l ")) or n.endswith(("_l", " l")):
        return (90, 150, 255)
    return (230, 230, 230)


def main():
    kind, fname, out = sys.argv[1], sys.argv[2], sys.argv[3]
    label = Path(fname).name
    panels = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != "--hits" else 16
    names, par, P, rm, dur, blade = load(kind, fname)
    F = P.shape[0]
    safe_dur = dur if dur > 0 else 1.0
    idx = {n: i for i, n in enumerate(names)}
    er_names = "L_UpperArm" in idx  # some DSR and all ER skeletons: same bone names with "_" instead of " "
    if er_names:
        idx = {n.replace("_", " "): i for i, n in enumerate(names)}
    ids = [idx[n] for n in MAIN if n in idx]
    if er_names:  # bones that sit between the MAIN ones in an ER chain, so the figure stays connected
        ids += [idx[n] for n in ("Spine2", "L Shoulder", "R Shoulder", "L Elbow", "R Elbow") if n in idx]
    if len(ids) < 6:
        skip = ("finger", "thumb", "index", "middle", "ring", "pinky", "dummy", "sfx", "cloth", "skirt", "hair", "cape", "mantle")
        ids = [i for i, n in enumerate(names) if n.lower() != "master" and not any(k in n.lower() for k in skip)]
        if len(ids) < 4:
            ids = list(range(len(names)))
    id_set = set(ids)

    pelvis = find_bone(
        names,
        ("Pelvis", "Hips", "Hip", "Waist", "Spine", "Spine0", "Body", "Root", "Master"),
        ("pelvis", "hip", "waist", "spine", "body", "root"),
    )
    if pelvis is None:
        pelvis = next((i for i, p in enumerate(par) if p == 0), 0)
    hand_idx = find_bone(
        names,
        ("R Hand", "R_Hand", "RHand", "Hand_R", "R Wrist", "R_Wrist", "R Forearm", "R_Forearm"),
        ("r hand", "r_hand", "rhand", "hand_r", "r_claw", "r claw", "r_paw", "r paw"),
    )
    head_idx = find_bone(
        names,
        ("Head", "Head0", "Head1", "Neck1", "Neck", "Jaw"),
        ("head", "skull", "jaw", "neck"),
    )
    wpn_idx = find_bone(names, ("R_weapon", "R weapon", "Weapon_R", "Weapon"), ("r_weapon", "r weapon"))
    if "L_Elbow" in names:  # ER skeleton: blade axis is calibrated on DSR only, draw no weapon rather than a wrong one
        wpn_idx = None

    weapon, marks = [], []
    if "--hits" in sys.argv:
        weapon, marks = hit_tracks(names, P, Path(fname).stem.split("_")[-1])
        wpn_idx = None  # the weapon comes from the hit dummies instead of the calibrated blade axis

    cols = 4
    rows = (panels + cols - 1) // cols
    pw, ph, scale = 300, 330, 42.0  # px per metre (tall bosses: pelvis 2.5 m, hands up to 6 m)
    cv = Canvas(cols * pw, rows * ph)
    start_w, _, _ = world(P, rm, 0, rm.shape[0])
    lines = [f"{label}: {dur:.2f} s, {F} frames ({(F - 1) / safe_dur:.0f} fps)"]
    # same convention as tools\dsr_anim_map.py: forward = -Z of the last reference-frame sample (negative = backwards)
    lines.append(f"root motion over the whole clip: {-float(rm[-1][2]):+.1f} m forward, {float(rm[-1][0]):+.1f} m sideways, "
                 f"{float(rm[-1][1]):+.1f} m up, final turn {np.degrees(float(rm[-1][3])):+.0f} deg")
    for k in range(panels):
        t = dur * k / max(panels - 1, 1)
        i = min(int(round(t / safe_dur * (F - 1))), F - 1)
        w, root, yaw = world(P, rm, i, rm.shape[0])
        hand_h = w[hand_idx, 1] if hand_idx is not None else None
        if blade is not None and wpn_idx is not None:
            wpn = w[wpn_idx]
            b = blade[i]
            cs, sn = np.cos(yaw), np.sin(yaw)
            ax = np.array([cs * b[0] + sn * b[2], b[1], -sn * b[0] + cs * b[2]])
            tip = wpn + ax * 1.4
            tip_h = tip[1]
        else:
            wpn = None
            tip = None
            tip_h = hand_h
        head_h = w[head_idx, 1] if head_idx is not None else None
        centre = np.array([w[pelvis, 0], 0.0, w[pelvis, 2]])
        ox, oy = (k % cols) * pw + pw / 2, (k // cols) * ph + ph * 0.78
        def scr(p):
            uv = project(p - centre)
            return ox + uv[..., 0] * scale, oy - uv[..., 1] * scale
        # panel border
        x0, y0 = (k % cols) * pw, (k // cols) * ph
        cv.line((x0, y0), (x0 + pw - 1, y0), (60, 60, 70)); cv.line((x0, y0), (x0, y0 + ph - 1), (60, 60, 70))
        # ground grid (world-fixed, 1 m)
        gx0, gz0 = np.floor(centre[0]) - 3, np.floor(centre[2]) - 3
        for g in range(7):
            a = scr(np.array([gx0 + g, 0, gz0])); b = scr(np.array([gx0 + g, 0, gz0 + 6]))
            cv.line(a, b, (50, 55, 60))
            a = scr(np.array([gx0, 0, gz0 + g])); b = scr(np.array([gx0 + 6, 0, gz0 + g]))
            cv.line(a, b, (50, 55, 60))
        # start position ring
        for ang in np.linspace(0, 2 * np.pi, 40):
            cv.dot(*scr(np.array([start_w[pelvis, 0] + 0.4 * np.cos(ang), 0, start_w[pelvis, 2] + 0.4 * np.sin(ang)])),
                   (120, 120, 120), 1)
        # facing arrow on the ground (forward = -Z rotated by yaw)
        fwd = np.array([-np.sin(yaw), 0, -np.cos(yaw)])
        cv.line(scr(root * np.array([1, 0, 1])), scr(root * np.array([1, 0, 1]) + fwd * 1.0), (230, 200, 60), 1)
        for b in ids:
            p = par[b]
            while er_names and p >= 0 and p not in id_set:  # skip twist / helper bones in the chain
                p = par[p]
            if p in id_set:
                cv.line(scr(w[p]), scr(w[b]), colour(names[b]), 2)
        if wpn is not None and tip is not None:
            cv.line(scr(wpn), scr(tip), (255, 160, 40), 3)
        if head_idx is not None:
            cv.dot(*scr(w[head_idx]), (230, 230, 230), 5)
        for a, b in weapon:
            cv.line(scr(to_world(a[i], root, yaw)), scr(to_world(b[i], root, yaw)), (255, 160, 40), 3)
        for hit_t, (a, b) in marks:  # the hitting spot, in the panel closest to the moment of the hit
            if hit_t <= dur and int(round(hit_t / safe_dur * (panels - 1))) == k:
                for pt in (a[i], b[i]):  # on the limb as drawn in this panel
                    cv.dot(*scr(to_world(pt, root, yaw)), (235, 60, 220), 7)
        # time bar at the top of the panel
        cv.line((x0 + 8, y0 + 8), (x0 + 8 + (pw - 16) * t / safe_dur, y0 + 8), (230, 200, 60), 2)
        moved = np.linalg.norm((w[pelvis] - start_w[pelvis])[[0, 2]])
        hand_s = f"{hand_h:4.2f}" if hand_h is not None else " n/a"
        tip_s = f"{tip_h:4.2f}" if tip_h is not None else " n/a"
        head_s = f"{head_h:4.2f}" if head_h is not None else " n/a"
        lines.append(f"panel {k + 1:2d} t {t:5.2f} s | pelvis h {w[pelvis, 1]:4.2f} m | moved {moved:5.2f} m | "
                     f"yaw {np.degrees(yaw):+6.0f} | hand h {hand_s} | sword tip h {tip_s} | "
                     f"head h {head_s}")
    cv.png(out)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
