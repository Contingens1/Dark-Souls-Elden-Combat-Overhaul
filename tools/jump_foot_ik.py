"""
jump_foot_ik.py - the foot IK windows of the ER jump clips as in Elden Ring (W-118, 2026-12-20).

Why: the jump TAEs are copies of DSR's jump 900 (2.67 s long) on ER clips of 0.73-0.83 s, and the ER flight loop 1551
has the TAE of DSR's fall 1550. DSR turns foot IK on only from the idle animations (JT 43 on layer 8) and off with JT 28
(Disable Foot IK); when no animation on layer 7 carries JT 28, the idle's JT 43 switches IK on at once, and the feet jump
to the IK pose in one frame. The live pose probe (native/er_engine/pose_probe.h, work/log_tools/pose_pops.py) showed it in
every run jump: 72 / 53 deg at +420 ms in the air and 51-57 deg at the end of clip 902 just before the touchdown (IK back
on while 1551, without JT 28, plays). ER's own TAEs (c0000, work/insepulti/out/c0000_tae.json):
  202000 (901) / 202030 (900): JT 28 from 0.23 s;  202020 (902) / 202021-202023 (906-908): from 0.17 s;  all to the end;
  202040 Jump_Loop (1551): JT 28 over the whole clip;  landings 202100 / 202115 / 202125: no JT 28 (IK on from the touchdown).
With these windows the in-air spike drops to ~38 deg at +580 ms and the touchdown one to 37-40 deg (6 run jumps each);
the rest was the game's IK solver writing the ankle unweighted (fixed in the DLL, native/er_engine/foot_ik.h, W-122).

Blend (TAE type 16) of the jump starts, also from ER (W-122): the copied DSR TAE blends into the jump in 0.067 s, so the
run pose snapped into the take-off crouch (thigh / calf ~20 deg and pelvis 6 + 10 cm in two frames at +47 / +63 ms of
every run jump). ER: 202000 / 202010 / 202020-202023 blend 0.2 s, 202030 0.167 s.

Jump attacks (W-123): the swings <gg>3700 / 3710 / 4700 / 4710 of every weapon group get JT 28 over the whole clip and
the Blend of the ER swing they were made from (ER: JT 28 0-end on 031030 / 031230 / 033030 / 033230, none on the
landings; Blend 0.1-0.233 s). The cloned DSR attack events had no JT 28 (IK ramped in ~60 ms before the touchdown)
and DSR Blends down to 0.033 s (two-handed R2: the calf turned 32 deg in each of the first two swing frames).

Jump attack landings (W-125, 2026-12-22): <gg>3701 / 3702 (and 3711.., 4701.., 4711..) get the Blend of the ER landing
031070 / 031270 / 033070 / 033270 (0.067-0.2 s). The DLL used to blend every weapon in 0.30 s ([Jump] LandBlend, picked
by eye in November): the root stood on the ground at once while the feet, 0.33-0.38 m up in the swing pose, sank for
~260 ms (player: "glued", "settles like into honey").

Run after add_jump_anims.py, add_jump_dirs.py, split_fall_loop.py and add_jump_attacks.py (it only edits JT 28 and
Blend events; re-running is safe).
Usage: python tools\\jump_foot_ik.py [--chr <dir>] [--check]
"""
from __future__ import annotations

import argparse
import ntpath
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402
from add_land_anims import MAIN_CHR, write_binder  # noqa: E402

JT_FOOT_IK_OFF = 28
END = 10.0  # ER uses FLT_MAX ("to the end"); the game ends the window with the clip anyway
ER_START = {900: 0.23, 901: 0.23, 902: 0.17, 906: 0.17, 907: 0.17, 908: 0.17, 1551: 0.0}
TAE_BLEND = 16
ER_BLEND = {900: 0.167, 901: 0.2, 902: 0.2, 906: 0.2, 907: 0.2, 908: 0.2}  # end of the Blend window (starts at 0)
JATK_SWINGS = {3700, 3710, 4700, 4710}  # jump attack swings in every weapon group's a<gg>.tae (local IDs)
JATK_LANDS = {s + k: s for s in JATK_SWINGS for k in (1, 2)}  # landing with / without the hit -> its swing
JATK_GROUPS = ["20", "23", "25", "26", "27", "28", "29", "30", "32", "33", "35", "36", "38", "42", "43"]


def jt(e):
    p = bytes(e.GetParameterBytes(False))
    return struct.unpack_from("<i", p)[0] if int(e.Type) == 0 and len(p) >= 4 else None


def er_swing_blends():
    """{(gg, local swing or landing id): ER Blend end} from the ER group add_jump_attacks.py took each swing from (same pick:
    own group first, then FALLBACK; a group with a usable landing wins)."""
    import add_jump_attacks as aja
    from SoulsFormats import BND4, TAE
    ae = aja.type_id(aja.template(aja.DSAS / "TAE.Template.ER.xml"), "InvokeAttackBehavior")
    er_taes = {ntpath.basename(f.Name).lower(): f for f in read_binder(BND4, str(aja.ER_ANI)).Files}
    cache, out = {}, {}

    def anim(eg, aid):
        if eg not in cache:
            cache[eg] = read_file(TAE, er_taes[f"a{eg}.tae"].Bytes) if f"a{eg}.tae" in er_taes else None
        return next((a for a in cache[eg].Animations if int(a.ID) == aid), None) if cache[eg] else None

    def usable(eg, aid):
        a = anim(eg, aid)
        return a is not None and aja.er_hkx(eg, aid) is not None and aja.first_hit(list(a.Events), ae) is not None

    for gg in JATK_GROUPS:
        for _src, new_id, er_id in aja.PAIRS:
            pick = None
            for need_land in (True, False):
                pick = next((eg for eg in [gg] + aja.FALLBACK.get(gg, []) if usable(eg, er_id)
                             and (not need_land or usable(eg, er_id + aja.LAND_OFFSET))), None)
                if pick:
                    break
            if pick:
                bl = [float(e.EndTime) for e in anim(pick, er_id).Events if int(e.Type) == TAE_BLEND]
                if len(bl) == 1:
                    out[(gg, new_id)] = round(bl[0], 4)
                land = anim(pick, er_id + aja.LAND_OFFSET)
                bl = [float(e.EndTime) for e in land.Events if int(e.Type) == TAE_BLEND] if land else []
                if bl:  # ER a25 033270 has two (0.2 / 0.133); the shorter one equals its one-handed twin 031270
                    out[(gg, new_id + 1)] = out[(gg, new_id + 2)] = round(min(bl), 4)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chr", type=Path, default=MAIN_CHR)
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    load_soulsformats()
    from SoulsFormats import BND3, TAE
    from System import Array, Byte
    path = args.chr / "c0000.anibnd.dcx"
    ani = read_binder(BND3, str(path))

    def set_ik(an, start):  # one JT 28 event from start to the end of the clip
        ik = [e for e in an.Events if jt(e) == JT_FOOT_IK_OFF]
        for e in ik[1:]:
            an.Events.Remove(e)
        if ik:
            ik[0].StartTime, ik[0].EndTime = start, END
            return
        src = next(e for e in an.Events if jt(e) is not None)  # same JT event layout as the anim's other flags
        p = bytearray(bytes(src.GetParameterBytes(False)))
        struct.pack_into("<i", p, 0, JT_FOOT_IK_OFF)
        an.Events.Add(TAE.Event(start, END, src.Type, src.Unk04, Array[Byte](list(p)), False))

    tf = next(f for f in ani.Files if ntpath.basename(f.Name).lower() == "a00.tae")
    tae = read_file(TAE, tf.Bytes)
    done = {}
    for an in tae.Animations:
        aid = int(an.ID)
        if aid not in ER_START:
            continue
        ik = [e for e in an.Events if jt(e) == JT_FOOT_IK_OFF]
        bl = [e for e in an.Events if int(e.Type) == TAE_BLEND]
        if args.check:
            done[aid] = [f"{e.StartTime:.2f}-{e.EndTime:.2f}" for e in ik] + [f"blend {e.EndTime:.3f}" for e in bl]
            continue
        if aid in ER_BLEND:
            if len(bl) != 1:
                print(f"{aid}: expected one Blend event, found {len(bl)} - left as is")
            else:
                bl[0].StartTime, bl[0].EndTime = 0.0, ER_BLEND[aid]
        set_ik(an, ER_START[aid])
        done[aid] = f"{ER_START[aid]:.2f}-{END:.0f}" + (f" blend {ER_BLEND[aid]:.3f}" if aid in ER_BLEND else "")
    missing = sorted(set(ER_START) - set(done))
    if not args.check:
        tf.Bytes = to_memory(tae.Write())

    # Jump attack swings (add_jump_attacks.py: <gg>3700 / 3710 / 4700 / 4710): every ER swing a<gg>_031030 / 031230 /
    # 033030 / 033230 has JT 28 over the whole clip, the landings (+40) have none (work/analizy/poza_kosci/
    # jatk_ik_scan.py). Without it the game ramps the IK in the air ~60 ms before the touchdown (calf 13 deg in one frame,
    # Zweihander, pose probe 2026-12-20); with it the IK comes back with the landing clip, as in ER.
    # Their Blend is the cloned DSR attack's (e.g. 0.033 s on the two-handed R2 4710: the calf turned 32 deg in each of
    # the first two frames of the swing, Zweihander, pose probe 2026-12-20); ER blends its swings in 0.1-0.233 s.
    er_bl = {} if args.check else er_swing_blends()
    swings, blends, odd = {}, {}, []
    for f in ani.Files:
        name = ntpath.basename(f.Name).lower()
        if not (name.startswith("a") and name.endswith(".tae")) or name == "a00.tae":
            continue
        t = read_file(TAE, f.Bytes)
        hit = [an for an in t.Animations if int(an.ID) in JATK_SWINGS]
        lands = [an for an in t.Animations if int(an.ID) in JATK_LANDS]
        if not hit:
            continue
        gg = name[1:-4]
        if args.check:
            swings[name[:-4]] = sum(1 for an in hit if any(jt(e) == JT_FOOT_IK_OFF for e in an.Events))
            for an in hit + lands:
                blends[f"{gg}{int(an.ID)}"] = [round(float(e.EndTime), 3) for e in an.Events if int(e.Type) == TAE_BLEND]
            continue
        for an in hit + lands:
            if an in hit:
                set_ik(an, 0.0)
            bl = [e for e in an.Events if int(e.Type) == TAE_BLEND]
            end = er_bl.get((gg, int(an.ID)))
            if end is not None and not bl:  # a landing cloned without a Blend event
                src = next(e for x in t.Animations for e in x.Events if int(e.Type) == TAE_BLEND)
                an.Events.Add(TAE.Event(0.0, end, src.Type, src.Unk04, src.GetParameterBytes(False), False))
                blends[f"{gg}{int(an.ID)}"] = end
                continue
            if end is None or len(bl) != 1:
                odd.append(f"{gg}{int(an.ID)} (ER {end}, Blend events {len(bl)})")
                continue
            bl[0].StartTime, bl[0].EndTime = 0.0, end
            blends[f"{gg}{int(an.ID)}"] = end
        swings[name[:-4]] = len(hit)
        f.Bytes = to_memory(t.Write())
    if args.check:
        print("JT 28 / Blend now:", done, "missing anims:", missing)
        print("jump attack swings with JT 28:", swings)
        print("jump attack swing Blend ends:", blends)
        return 0
    write_binder(ani, path)
    print("JT 28 / Blend set:", done, "missing anims:", missing)
    print("jump attack swings, JT 28 0-end:", swings, "total", sum(swings.values()))
    print("jump attack swing / landing Blend (ER):", blends)
    if odd:
        print("Blend left as is:", odd)
    return 1 if missing or odd else 0


if __name__ == "__main__":
    sys.exit(main())
