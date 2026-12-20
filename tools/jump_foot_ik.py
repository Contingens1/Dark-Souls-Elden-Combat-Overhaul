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

Run after add_jump_anims.py, add_jump_dirs.py and split_fall_loop.py (it only edits JT 28 and Blend events; re-running is safe).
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


def jt(e):
    p = bytes(e.GetParameterBytes(False))
    return struct.unpack_from("<i", p)[0] if int(e.Type) == 0 and len(p) >= 4 else None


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
        for e in ik[1:]:
            an.Events.Remove(e)
        if ik:
            ik[0].StartTime, ik[0].EndTime = ER_START[aid], END
        else:
            src = next(e for e in an.Events if jt(e) is not None)  # same JT event layout as the anim's other flags
            p = bytearray(bytes(src.GetParameterBytes(False)))
            struct.pack_into("<i", p, 0, JT_FOOT_IK_OFF)
            an.Events.Add(TAE.Event(ER_START[aid], END, src.Type, src.Unk04, Array[Byte](list(p)), False))
        done[aid] = f"{ER_START[aid]:.2f}-{END:.0f}" + (f" blend {ER_BLEND[aid]:.3f}" if aid in ER_BLEND else "")
    missing = sorted(set(ER_START) - set(done))
    if args.check:
        print("JT 28 / Blend now:", done, "missing anims:", missing)
        return 0
    tf.Bytes = to_memory(tae.Write())
    write_binder(ani, path)
    print("JT 28 / Blend set:", done, "missing anims:", missing)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
