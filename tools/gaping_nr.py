"""gaping_nr.py - Gaping Dragon (DSR c5260) with Nightreign's clips (c7700), second version.

Why (DZIENNIK, "Gaping Dragon", 2026-12-25). The first package took only the attacks 3000-3010:
  - NR folds the rear arms and the wings differently (up to 2.4 m at the wing root). Idle, walk and turns stayed DSR's, so
    at the start and at the end of every attack the wings jumped there and back. Now idle, walk and turns are NR's too, and
    the clips NR does not have (45 deg turns, stagger, roar) are bent onto the new pose;
  - the events of every attack were warped between hit windows, although nine of the eleven clips have exactly the timing of
    the original (measured by aligning the poses). The landing of the jumps 3007 / 3009 is at 3.95 s in both games; dust,
    shake and the shock wave had been moved to 4.17 s. Now they keep the original times;
  - 3003 and 3004 are the same movements with a piece of lying cut out: their events after the cut are shifted by it.
    Before, one foot hurt while it stood still and two hands while they were 5-6 m up in the air.
Turn windows (TAE 224, JumpTable 7) and the AI stay as in version 1 (tools/make_gaping_ai.py).

  python tools/gaping_nr.py        # -> dist/mods/gaping_proba/files/chr/c5260.anibnd.dcx
Needs the ported clips: nr_ported/c5260_ai (attacks) and nr_ported/c5260_v2 (idle, walk, turns; see PORT).
"""
from __future__ import annotations

import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import numpy as np  # noqa: E402
from scipy.spatial.transform import Rotation as R  # noqa: E402

BP = ROOT / "work" / "boss_port"
GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
OLD = ROOT / "dist/mods/bossy_nightreign/files_c5260_ai/chr/c5260.anibnd.dcx"
OUT = ROOT / "dist/mods/gaping_proba/files/chr/c5260.anibnd.dcx"
PORT = ("python tools/nr_boss_port.py --nr c7700 --dsr c5260 --tag _v2 --pair 3000:3000 --pair 20:0 --pair 0:0:1 --pair 2000:200 "
        "--pair 2001:201 --pair 5000:602 --pair 5001:603 --pair 5002:604 --pair 5003:605")
ATTACKS = range(3000, 3011)
NR_MOVES = (0, 200, 201, 602, 603, 604, 605)
WHOLE = (600, 601, 8000)                       # DSR clips that start and end in the idle pose: moved onto the new one throughout
FADE = (1750, 3300, 3301, 3302, 3310, 3311, 3312, 3320, 3321, 3322)  # end in the idle pose: moved during the last 0.6 s
# seconds of the original at which the NR clip leaves out a piece, and how much (alignment of the poses, 2026-12-25)
CUT = {3003: (3.9, 2.0), 3004: (8.6, 4.13)}
WAVE_S = 0.25  # the shock wave of a landing: shorter than the 0.40 s of a roll (player's rule: one roll is enough)
FX_LAND, WIND_LEGS, BODY, WIND = 15263, 171, 172, 173


def bend_clips(tmp: Path, only) -> dict[int, Path]:
    from boss_anim_port import frames_to_arrays, parents_of, ref_arrays
    from havokbridge import load_havok
    load_havok()
    from soulstruct.havok.fromsoft import darksouls1r as d
    from soulstruct.havok.utilities.maths import Quaternion, TRSTransform, Vector3
    DD, V2 = BP / "dsr_c5260" / "anibnd", BP / "nr_ported" / "c5260_v2"
    find = lambda n: next(p for p in DD.iterdir() if p.name.lower() == n)  # noqa: E731
    sk = d.SkeletonHKX.from_path(find("skeleton.hkx")).skeleton
    names, ref = [b.name for b in sk.bones], ref_arrays(sk)
    parents_of(sk)

    def load(p):
        c = d.AnimationHKX.from_path(p).animation_container
        ci = c.to_interleaved_container() if c.is_spline else c
        T, Q = frames_to_arrays(ci.interleaved_data, list(c.hkx_binding.transformTrackToBoneIndices), len(names), ref)
        try:
            rm = c.get_reference_frame_samples().astype(np.float32)
        except ValueError:
            rm = None
        return c, np.array(T), np.array(Q), rm

    _, T0, Q0, _ = load(find("a00_0000.hkx"))
    _, T1, Q1, _ = load(V2 / "a00_0000.hkx")
    dT = T1[0] - T0[0]
    dR = [R.from_quat(Q0[0, b]).inv() * R.from_quat(Q1[0, b]) for b in range(len(names))]
    vec = np.stack([r.as_rotvec() for r in dR])
    root = [i for i, n in enumerate(names) if n in ("Master", "Pelvis", "Root")]
    vec[root], dT[root] = 0.0, 0.0
    out = {}
    for i in only:
        c, T, Q, rm = load(find(f"a00_{i:04d}.hkx"))
        F = len(T)
        dur = float(c.hkx_animation.duration)
        t = np.linspace(0.0, dur, F)
        w = np.ones(F) if i in WHOLE else np.clip((t - (dur - 0.6)) / 0.6, 0.0, 1.0)
        w = w * w * (3 - 2 * w)
        for b in range(len(names)):
            if np.linalg.norm(vec[b]) < 1e-4 and np.linalg.norm(dT[b]) < 1e-5:
                continue
            Q[:, b] = (R.from_quat(Q[:, b]) * R.from_rotvec(w[:, None] * vec[b])).as_quat()
            T[:, b] += w[:, None] * dT[b]
            flip = np.cumsum(np.einsum("ij,ij->i", Q[1:, b], Q[:-1, b]) < 0) % 2 == 1  # signs stay continuous
            Q[1:, b][flip] *= -1.0
        fr = [[TRSTransform(Vector3(T[f, b]), Quaternion(Q[f, b]), Vector3.one()) for b in range(len(names))] for f in range(F)]
        out[i] = tmp / f"a00_{i:04d}.hkx"
        d.AnimationHKX.from_minimal_data_interleaved(
            fr, list(range(len(names))), root_motion_array=rm, original_skeleton_name=c.hkx_binding.originalSkeletonName,
            track_names=names).to_spline_hkx().write(out[i])
    return out


def main() -> int:
    from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory
    sf = load_soulsformats()
    tmp = BP / "nr_ported" / "c5260_v2_bent"
    tmp.mkdir(parents=True, exist_ok=True)
    if sys.argv[1:2] == ["bend"]:
        bend_clips(tmp, [int(sys.argv[2])])
        return 0
    clips = {i: BP / "nr_ported/c5260_ai" / f"a00_{i:04d}.hkx" for i in ATTACKS}
    clips |= {i: BP / "nr_ported/c5260_v2" / f"a00_{i:04d}.hkx" for i in NR_MOVES}
    bent = {i: tmp / f"a00_{i:04d}.hkx" for i in (*WHOLE, *FADE)}
    todo = [i for i, p in bent.items() if not p.exists()]  # delete the folder to bend again
    run = [subprocess.Popen([sys.executable, __file__, "bend", str(i)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
           for i in todo]
    if any(r.wait() for r in run):
        raise SystemExit("bending a clip failed")
    clips |= bent
    bnd = read_binder(sf.BND3, str(GAME / "chr" / "c5260.anibnd.dcx"))
    base = lambda f: str(f.Name).replace("\\", "/").split("/")[-1].lower()  # noqa: E731
    files = {base(f): f for f in bnd.Files}
    for i, p in clips.items():
        files[f"a00_{i:04d}.hkx"].Bytes = to_memory(net_bytes(p.read_bytes()))
    tae = read_file(sf.TAE, files["c5260.tae"].Bytes)
    old = read_file(sf.TAE, next(f for f in read_binder(sf.BND3, str(OLD)).Files if base(f) == "c5260.tae").Bytes)
    old = {int(a.ID): a for a in old.Animations}

    def ints(e):
        b = bytes(e.GetParameterBytes(False))
        return struct.unpack(f"<{len(b) // 4}i", b[:len(b) // 4 * 4])

    turn = lambda e: int(e.Type) == 224 or (int(e.Type) == 0 and ints(e)[0] == 7)  # noqa: E731
    clone = lambda e, s, t: sf.TAE.Event(float(s), float(t), e.Type, e.Unk04, e.GetParameterBytes(False), False)  # noqa: E731
    for a in tae.Animations:
        i = int(a.ID)
        if i not in ATTACKS:
            continue
        ev = [e for e in a.Events if not turn(e)]
        if i in CUT:
            t0, cut = CUT[i]
            w = lambda t: t if t <= t0 else max(t0, t - cut) if t < 1000 else t  # noqa: E731
            # what happened only during the piece that is left out is left out as well
            ev = [clone(e, w(float(e.StartTime)), w(float(e.EndTime))) for e in ev if w(float(e.EndTime)) - w(float(e.StartTime)) > 0.02]
        ev += [clone(e, float(e.StartTime), float(e.EndTime)) for e in old[i].Events if turn(e)]
        if i in (3007, 3009):
            land = min(float(e.StartTime) for e in ev if int(e.Type) == 96 and ints(e)[0] == FX_LAND)
            for e in ev:
                j = ints(e)[2] if int(e.Type) == 1 else None
                if j == BODY:
                    e.StartTime, e.EndTime = land - 0.04, land + 0.06
                elif j in (WIND_LEGS, WIND):
                    e.StartTime, e.EndTime = land, land + WAVE_S
            print(f"{i}: landing {land:.2f} s, wave {land:.2f}-{land + WAVE_S:.2f} s")
        if i == 3004:  # every part of the body hits once per charge (player test 2026-11-14)
            by = {}
            for e in [e for e in ev if int(e.Type) == 1]:
                by.setdefault(ints(e)[2], []).append(e)
            for es in by.values():
                first = min(es, key=lambda e: float(e.StartTime))
                first.EndTime = max(float(e.EndTime) for e in es)
                ev = [e for e in ev if e is first or not any(e is x for x in es)]
        a.Events.Clear()
        for e in sorted(ev, key=lambda e: float(e.StartTime)):
            a.Events.Add(e)
    files["c5260.tae"].Bytes = to_memory(tae.Write())
    OUT.parent.mkdir(parents=True, exist_ok=True)
    bnd.Write(str(OUT))
    print(f"{OUT}: {OUT.stat().st_size} B")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
