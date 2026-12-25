"""capra_omen.py - Capra Demon (DSR c2240) with the complete Elden Ring Omenkiller (c3070) move set, second version.

Why a second version (DZIENNIK, "Capra Demon", 2026-12-25). The first package replaced six attack clips only:
  - stance: idle, walk, run, turns and steps stayed Capra's, so every attack began and ended 16 cm (mean joint distance)
    away from the idle pose. ER's battle idle 000020 is the exact first / last pose of the Omenkiller's attacks (0 cm);
  - combos: Capra's AI chained 3000 -> ER 3007 and ER 3006 -> ER 3004. ER chains 3000 -> 3001 (12 cm apart) and
    3006 -> 3007 (0 cm); the wrong pairs jumped by about 40 cm;
  - lunges: ER scales the root motion of a lunge to the target at run time (TAE 760, down to x0.5). DSR cannot, so the
    boss flew past a close player and ended up with the back to him;
  - feet: 10-14 cm under the ground (foot bones of other proportions).
This script ports idle, locomotion, turns, steps and the seven attacks, scales the lunges, lifts the feet with a two-bone
IK, builds the TAE events from ER's own windows and writes an AI modelled on ER 307000.

  python tools/capra_omen.py port      # clips -> work/boss_port/nr_ported/c2240_omen2 (about 10 s)
  python tools/capra_omen.py build     # IK + TAE + AI -> dist/mods/capra_proba/files
Never writes to the game folder.
"""
from __future__ import annotations

import json
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import numpy as np  # noqa: E402
from scipy.spatial.transform import Rotation as R  # noqa: E402

BP = ROOT / "work" / "boss_port"
GP = "param/GameParam/GameParam.parambnd.dcx"
SRC, OUT = BP / "nr_ported" / "c2240_omen2", BP / "nr_ported" / "c2240_omen2_ik"
PACK = ROOT / "dist" / "mods" / "capra_proba" / "files"
# the ports already changed this script file (Dragonslayer Armour), so theirs is the base
BASE_AI = ROOT / "dist/mods/bossy_nightreign/files_porty/script/m10_01_00_00.luabnd.dcx"
GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")

# DSR id: ER clip, DSR template (sounds, effects), behaviour judge of each ER hit window. Judges of the original boss:
# 100 right cleaver 220, 120 both 320 (heavy), 130 left 202, 140 both 324 (leap), 150 right 210, 151 left 215. The blade
# is the one whose tip travels further during the ER hit window (work/analizy/capra/geom.py).
ATTACKS = {
    3000: (3000, 3000, [100]),            # right cut, runs on into 3001
    3001: (3001, 3000, [100]),            # right back cut, second half of 3000
    3002: (3002, 3004, [140]),            # leap from a distance
    3003: (3003, 3002, [120]),            # both cleavers overhead
    3004: (3004, 3005, [150, 150, 151]),  # three cuts moving forward
    3006: (3006, 3003, [130]),            # left cut, runs on into 3007
    3007: (3007, 3000, [100]),            # second half of 3006
}
MOVES = {0: (20, 0), 200: (2000, 200), 201: (2001, 201), 202: (2002, 202), 203: (2003, 203), 500: (2100, 500),
         602: (5000, 602), 603: (5001, 603), 604: (5002, 604), 605: (5003, 605),
         701: (6001, 701), 702: (6002, 702), 703: (6003, 703)}
# Lunge windows (ER TAE 760, seconds) and the factor used here. ER's own lower limit is 0.5; the far attacks 3002 / 3003
# keep more because the AI starts them only from a distance. The factors above 0.5 are chosen from the reach measured by
# geom.py, not taken from ER.
LUNGE = {3000: [(0.53, 0.77, 0.5)], 3001: [(0.40, 0.80, 0.5)], 3002: [(0.70, 1.03, 0.9)], 3003: [(0.93, 1.20, 0.75)],
         3004: [(0.83, 1.37, 0.5), (1.60, 2.07, 0.5)], 3006: [(0.83, 1.03, 0.5)], 3007: [(0.47, 0.77, 0.5)]}
COMBO_AT = {3000: 1.20, 3006: 1.43}  # ER: SpEffect 5025 / 5026 opens the follow-up
LEGS = [("L Thigh", "L Calf", "L Foot", "L Toe0"), ("R Thigh", "R Calf", "R Foot", "R Toe0")]


def port() -> int:
    pairs = [f"{e}:{t}:{n}" if n != t else f"{e}:{t}" for n, (e, t, _) in ATTACKS.items()]
    pairs += [f"{e}:{t}" for n, (e, t) in MOVES.items()]
    cmd = [sys.executable, str(ROOT / "tools/nr_boss_port.py"), "--nr", "c3070", "--dsr", "c2240", "--tag", "_omen2",
           "--align-rest", "15", "--keep-dsr-bones", "^Tail", "--bone-alias", "L ForeTwist=L_ForeArmTwist",
           "--bone-alias", "R ForeTwist=R_ForeArmTwist"]
    for p in pairs:
        cmd += ["--pair", p]
    for a, ws in LUNGE.items():
        for t0, t1, k in ws:
            cmd += ["--rm-scale-window", f"{ATTACKS[a][0]}:{t0}:{t1}:{k}"]
    return subprocess.call(cmd)


def two_bone(hip, knee, ankle, target):
    """Rotations (world) of thigh and calf that bring the ankle to `target`; the knee keeps its bending plane."""
    a, b = np.linalg.norm(knee - hip), np.linalg.norm(ankle - knee)
    v = target - hip
    c = np.clip(np.linalg.norm(v), abs(a - b) + 1e-4, a + b - 1e-4)
    v = v / np.linalg.norm(v)
    pole = (knee - hip) - v * np.dot(knee - hip, v)
    if np.linalg.norm(pole) < 1e-5:
        pole = np.array([0.0, 0.0, -1.0]) - v * -v[2]
    pole /= np.linalg.norm(pole)
    cos = np.clip((a * a + c * c - b * b) / (2 * a * c), -1.0, 1.0)
    nk = hip + v * a * cos + pole * a * np.sqrt(1 - cos * cos)
    na = hip + v * c

    def turn(u, w):
        u, w = u / np.linalg.norm(u), w / np.linalg.norm(w)
        ax, s = np.cross(u, w), np.dot(u, w)
        n = np.linalg.norm(ax)
        return R.identity() if n < 1e-9 else R.from_rotvec(ax / n * np.arctan2(n, s))
    return turn(knee - hip, nk - hip), turn(ankle - knee, na - nk), na


def lift_feet() -> dict:
    """Feet never under the ground: SRC -> OUT. Returns the deepest foot point before / after per clip (m)."""
    from boss_anim_port import frames_to_arrays, parents_of, ref_arrays, to_model_space
    from havokbridge import load_havok
    load_havok()
    from soulstruct.havok.fromsoft import darksouls1r as d
    from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3
    DD = BP / "dsr_c2240" / "anibnd"
    sk = d.SkeletonHKX.from_path(next(p for p in DD.iterdir() if p.name.lower() == "skeleton.hkx")).skeleton
    names, par, ref = [b.name for b in sk.bones], parents_of(sk), ref_arrays(sk)
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    for new in [*ATTACKS, *MOVES]:
        src = SRC / f"a00_{new:04d}.hkx"
        c = d.AnimationHKX.from_path(src).animation_container
        ci = c.to_interleaved_container() if c.is_spline else c
        T, Q = frames_to_arrays(ci.interleaved_data, list(c.hkx_binding.transformTrackToBoneIndices), len(names), ref)
        T, Q = np.array(T), np.array(Q)
        P, W = to_model_space(par, T, Q)
        ids = [names.index(n) for leg in LEGS for n in leg[2:]]
        before = float(P[:, ids, 1].min())
        for leg in LEGS:
            h, k, a, toe = (names.index(n) for n in leg)
            low = np.minimum(P[:, a, 1], P[:, toe, 1])
            up = np.maximum(0.0, -low)
            if up.max() <= 1e-3:
                continue
            for f in np.nonzero(up > 1e-4)[0]:
                rt, rc, na = two_bone(P[f, h], P[f, k], P[f, a], P[f, a] + [0.0, up[f], 0.0])
                wt, wc, wa = rt * W[h][int(f)], rc * W[k][int(f)], W[a][int(f)]
                Q[f, h] = (W[par[h]][int(f)].inv() * wt).as_quat()
                Q[f, k] = (wt.inv() * wc).as_quat()
                Q[f, a] = (wc.inv() * wa).as_quat()  # the foot keeps its direction
            for b in (h, k, a):  # quaternion signs stay continuous
                for f in range(1, len(Q)):
                    if np.dot(Q[f, b], Q[f - 1, b]) < 0:
                        Q[f, b] = -Q[f, b]
        P2, _ = to_model_space(par, T, Q)
        report[new] = (before, float(P2[:, ids, 1].min()))
        try:
            rm = c.get_reference_frame_samples().astype(np.float32)
        except ValueError:
            rm = None
        fr = [[TRSTransform(Vector3(T[f, b]), Quaternion(Q[f, b]), Vector3.one()) for b in range(len(names))]
              for f in range(len(T))]
        d.AnimationHKX.from_minimal_data_interleaved(
            fr, list(range(len(names))), root_motion_array=rm,
            original_skeleton_name=c.hkx_binding.originalSkeletonName, track_names=names).to_spline_hkx().write(
                OUT / src.name)
    (OUT / "feet.json").write_text(json.dumps(report), encoding="utf-8")
    return report


def build_anibnd() -> Path:
    from boss_anim_install import warp
    from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory
    from havokbridge import load_havok
    sf = load_soulsformats()
    load_havok()
    from soulstruct.havok.fromsoft import darksouls1r as d
    bnd = read_binder(sf.BND3, str(GAME / "chr" / "c2240.anibnd.dcx"))
    files = {str(f.Name).replace("\\", "/").split("/")[-1].lower(): f for f in bnd.Files}
    tentry = files["c2240.tae"]
    tae, pristine = read_file(sf.TAE, tentry.Bytes), read_file(sf.TAE, tentry.Bytes)
    etae = read_file(sf.TAE, str(BP / "nr_c3070" / "anibnd" / "c3070.tae"))
    anims = {int(a.ID): a for a in pristine.Animations}
    eanims = {int(a.ID): a for a in etae.Animations}

    def raw(ev):
        return bytes(ev.GetParameterBytes(False))

    def ints(ev):
        b = raw(ev)
        return struct.unpack(f"<{len(b) // 4}i", b[:len(b) // 4 * 4])

    def jt(ev):
        return ints(ev)[0] if int(ev.Type) == 0 and len(raw(ev)) >= 4 else None

    def length(p):
        return float(d.AnimationHKX.from_path(p).animation_container.hkx_animation.duration)

    def new_event(start, end, tpl, data=None, typ=None):
        return sf.TAE.Event(float(start), float(end), int(typ if typ is not None else tpl.Type), tpl.Unk04,
                            net_bytes(data if data is not None else raw(tpl)), False)

    any_ev = {}
    for a in pristine.Animations:
        for ev in a.Events:
            any_ev.setdefault((int(ev.Type), jt(ev)), ev)
    t224 = next(ev for (t, _), ev in any_ev.items() if t == 224)
    t66 = next(ev for (t, _), ev in any_ev.items() if t == 66)

    def put(new, tpl, events):
        hk = f"a00_{new:04d}.hkx"
        data = to_memory(net_bytes((OUT / hk).read_bytes()))
        if hk in files:
            files[hk].Bytes = data
        else:
            te = files[f"a00_{tpl:04d}.hkx"]
            entry = sf.BinderFile(te.Flags, new, str(te.Name).replace(f"a00_{tpl:04d}", f"a00_{new:04d}"), data)
            bnd.Files.Insert(next((i for i, f in enumerate(bnd.Files) if int(f.ID) > new), bnd.Files.Count), entry)
            files[hk] = entry
        a = next((x for x in tae.Animations if int(x.ID) == new), None)
        if a is None:
            a = sf.TAE.Animation(new, False, 0, -1, f"a00_{new:04d}.hkxwin")
            tae.Animations.Insert(next((i for i, x in enumerate(tae.Animations) if int(x.ID) > new), tae.Animations.Count), a)
        a.Events.Clear()
        for ev in sorted(events, key=lambda e: float(e.StartTime)):
            a.Events.Add(ev)

    q30 = lambda t: round(t * 30) / 30.0  # noqa: E731
    for new, (er, tpl, judges) in ATTACKS.items():
        dur, old = length(OUT / f"a00_{new:04d}.hkx"), length(BP / "dsr_c2240" / "anibnd" / f"a00_{tpl:04d}.hkx")
        ea = eanims[er]
        hits = sorted((float(e.StartTime), float(e.EndTime)) for e in ea.Events if int(e.Type) == 1)
        dh = sorted((float(e.StartTime), float(e.EndTime)) for e in anims[tpl].Events if int(e.Type) == 1)
        assert len(hits) == len(judges), (new, hits)
        n = min(len(hits), len(dh))
        anc = sorted({(0.0, 0.0), *[p for a, b in zip(dh[:n], hits[:n]) for p in zip(a, b)], (old, dur)})
        ev = []
        for e in anims[tpl].Events:
            t, j = int(e.Type), jt(e)
            if t in (1, 224, 66) or j in (7, 23, 78, 79, 86):
                continue
            s = q30(warp(float(e.StartTime), anc))
            ev.append(new_event(s, max(q30(warp(float(e.EndTime), anc)), s + 1 / 30), e))
        for x in range(len(dh), len(hits)):  # a third cut: the sounds of the last template cut again
            back = hits[len(dh) - 1][0]
            for e in [e for e in ev if int(e.Type) in (112, 144, 96, 128, 129) and back - 0.25 <= float(e.StartTime) <= back + 0.2]:
                ev.append(new_event(float(e.StartTime) + hits[x][0] - back, float(e.EndTime) + hits[x][0] - back, e))
        h1 = next(e for e in anims[tpl].Events if int(e.Type) == 1)
        for (s, e), judge in zip(hits, judges):  # ER's window is 0.10 s for a wider blade capsule; as version 1
            ev.append(new_event(q30(s - 0.05), q30(e + 0.10), h1, struct.pack("<3i", ints(h1)[0], ints(h1)[1], judge)))
        for e in ea.Events:
            s, t = float(e.StartTime), min(float(e.EndTime), dur)
            if int(e.Type) == 224 and t > s:
                ev.append(new_event(s, t, t224, raw(e)[:4]))
            if int(e.Type) in (66, 67) and ints(e)[0] == 31:
                ev.append(new_event(s, t, t66))
        ejt = {j: min(float(e.StartTime) for e in ea.Events if jt(e) == j) for j in (78, 79, 86)}
        ejt[86] = COMBO_AT.get(new, ejt[86])
        for j, s in ejt.items():
            ev.append(new_event(s, dur + 0.1, any_ev[(0, j)]))
        put(new, tpl, ev)
    for new, (er, tpl) in MOVES.items():
        k = length(OUT / f"a00_{new:04d}.hkx") / length(BP / "dsr_c2240" / "anibnd" / f"a00_{tpl:04d}.hkx")
        put(new, tpl, [new_event(float(e.StartTime) * k, float(e.EndTime) * k if float(e.EndTime) < 1000 else float(e.EndTime), e)
                       for e in anims[tpl].Events])
    drop = {3005}  # never chosen by the new AI; the original clip stays for any other caller
    print("untouched original attacks:", sorted(drop))
    tentry.Bytes = to_memory(tae.Write())
    dst = PACK / "chr" / "c2240.anibnd.dcx"
    dst.parent.mkdir(parents=True, exist_ok=True)
    bnd.Write(str(dst))
    chk = read_binder(sf.BND3, str(dst))
    print(f"{dst}: {dst.stat().st_size} B, {chk.Files.Count} entries")
    return dst


def build_ai() -> int:
    lua = ROOT / "tools" / "capra_omen_battle.lua"
    dst = PACK / "script" / "m10_01_00_00.luabnd.dcx"
    dst.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.call([sys.executable, str(ROOT / "tools" / "ai_lua.py"), "build", str(BASE_AI), "224000_battle.lua",
                            str(lua), str(dst)])


def build_param(base: Path | None = None, out: Path | None = None) -> None:
    """Both cleavers hurt in every attack, as in ER (AtkParam_Npc 30701xx: hit0 = one blade, hit1 = the other, radius 0.3);
    the original single-blade rows let the second blade pass through the player. Damage values are not touched."""
    sys.path.insert(0, str(ROOT / "tools" / "porty"))
    from apply_balans import _get, _set
    from porty_common import load_soulsformats, open_param, read_binder, to_memory
    sf = load_soulsformats()
    base = base or ROOT / "dist/mods/bossy_nightreign/files_porty" / GP
    out = out or PACK / GP
    b = read_binder(sf.BND3, str(base))
    f, p = open_param(sf, b, "AtkParam_Npc", "AtkParam")
    rows = {int(r.ID): r for r in p.Rows}
    both = rows[224002]
    for i in (224000, 224001, 224003, 224005, 224006):
        r = rows[i]
        assert _get(r, "hit1_Radius") == 0 or _get(r, "hit1_DmyPoly1") in (1, 2), i
        right = int(_get(r, "hit0_DmyPoly1")) == 1
        _set(sf, r, "hit1_Radius", _get(both, "hit1_Radius"))
        _set(sf, r, "hit1_hitType", _get(both, "hit1_hitType"))
        _set(sf, r, "hit1_DmyPoly1", 2 if right else 1)
        _set(sf, r, "hit1_DmyPoly2", 21 if right else 11)
    f.Bytes = to_memory(p.Write())
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp")  # base and out may be the same, still mapped file
    b.Write(str(tmp))
    b.Dispose()
    tmp.replace(out)
    print(f"{out}: {out.stat().st_size} B")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "build"
    if what == "port":
        raise SystemExit(port())
    rep = lift_feet()
    print("deepest foot point before -> after (cm):", {k: f"{100 * a:.0f}->{100 * b:.0f}" for k, (a, b) in rep.items()})
    build_anibnd()
    build_param()
    raise SystemExit(build_ai())
