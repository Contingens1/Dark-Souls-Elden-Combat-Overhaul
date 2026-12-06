"""Gwyn (c5370) phase transition started by the map script, as in DS3 (docs/PLAN_PROJEKTU.md §6c).

Player test 3 (2026-11-16, noted 2026-11-29): the kneel 3028 looks like a hit reaction, so it must cut whatever Gwyn
is doing the moment phase 1 ends. An AI request cannot cut an animation (it waits for the running one, often a
whole combo or a step back first). DS3 drives the same transition from its map script (m41_00_00_00.emevd, event
14105811: HP <= 5 % -> forced 20010 then 20005), and DSR map scripts force animations with the same instruction
2003[18] (the Kiln one on the player in event 11805390). So one new event in the Kiln script m18_00_00_00.
m18_01 is the Undead Asylum: the first build (2026-11-29) went there by mistake, so test 4 saw no forced kneel
(the AI fallback started it after 4.5 s); the check on GWYN below guards against that.

  end if Gwyn is already defeated (flag 15)          1003[2]
  wait until HP ratio of Gwyn (1800800) <= 1 %      4[2]   (the AI's and the DLL's end of phase 1)
  clear SpEffect 53700 of Gwyn                      2004[21]
  force 3028 (kneel), no wait                       2003[18] loop 0, wait 0, blend
  wait 0.15 s                                        1001[0]
  restart the event if Gwyn has no 53700            4[5] group 1 + 1000[2] restart if group 1 FAIL
  wait for the rest of 3028                         1001[0]
  force 3029 (sword into the ground)                2003[18] loop 0, wait 0, blend

Tests 6 and 7 (2026-12-06): while Gwyn plays a hit reaction (2012, layers 11/26) the game drops a forced animation in
its first frame (log: 3028 on layers 25/10, then -1 in the same frame), and "wait for its end" took that as the
end, so 3029 was forced and dropped too, and the AI fallback came seconds later. 3028 now gives 53700 at
KNEEL_MARK_S = 0.1 s (tools/gwyn_phase2.py), so "has 53700 at 0.15 s" = the kneel really plays; if not, the event
starts again (the HP condition still holds) and forces the kneel again, every ~0.15 s until the reaction is over.
Once 3028 plays its JT24 super armor holds; 3029 follows after the clip length (KNEEL_LEN), not on "its end".

started from event 0 (2000[0]). Rest behaviour "Default": once per map load (a reload after the player's death
starts it again with the boss at full HP). The AI (tools/make_gwyn_ai.py --p2) stays idle meanwhile and asks for
the transition itself only if the event has not started it in FALLBACK_S s.

Reads the game's script (never writes the game folder), writes the phase-2 test package:
  dist/mods/bossy_nightreign/files_c5370_p2/event/m18_00_00_00.emevd.dcx

  python tools/gwyn_event.py [--dry-run] [--out PATH]
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from sfbridge import load_soulsformats, net_bytes, read_file  # noqa: E402

GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
SRC = GAME / "event" / "m18_00_00_00.emevd.dcx"
OUT = ROOT / "dist" / "mods" / "bossy_nightreign" / "files_c5370_p2" / "event" / "m18_00_00_00.emevd.dcx"

GWYN = 1800800                  # entity of Gwyn in m18_00 (boss bar 11805392, death 11800001)
FLAG_GWYN_DEFEATED = 15         # the Kiln script skips the boss setup when it is on (event 0, 11805392)
EVENT_ID = 11805800             # free in m18_00 (Gwyn's own events are 11805xxx)
HP_RATIO = 0.01                 # make_gwyn_ai.py TransitionDue, er_engine.cpp BossPhaseTick: hp * 100 <= max
ANIM_KNEEL, ANIM_PLUNGE = 3028, 3029
# Test 6 (2026-12-06, log): the hit that took Gwyn to 1 % also started a hit reaction (2012, layers 11/26) in the
# same frame as the forced 3028 (layers 25/10); the reaction came later in the frame and cut 3028 after 15 ms, the
# script took that as its end and forced 3029, cut too. Waiting a few frames lets the reaction start first, and the
# forced kneel then cuts it (once 3028 plays, its JT24 super armor holds against further hits).
SP_KNEEL = 53700               # tools/gwyn_phase2.py SP_TRANSITION, given by 3028 at KNEEL_MARK_S = 0.1 s
CHECK_S = 0.15                 # 1001[0] WaitFixedTimeSeconds(float), as the game's [0x40400000] = 3.0 s
KNEEL_LEN = 3.933              # 3028 clip length (gwyn_phase2.py end of 3028)
CHECK_GROUP = 1                # AND condition group 1
RESTART, FAIL = 1, 0           # Event End Type 1 = Restart; Condition State 0 = FAIL (ds1-common.emedf)
LESS_OR_EQUAL = 5               # comparison type of 4[2] (the death event uses 5 with ratio 0)
MAIN = 0                        # condition group MAIN


def ins(sf, bank: int, iid: int, data: bytes):
    return sf.EMEVD.Instruction(bank, iid, net_bytes(data))


def force_anim(sf, anim: int, wait: bool):
    # entity, animation, then bytes loop / wait for completion / skip transition (the game: 256 = wait only)
    return ins(sf, 2003, 18, struct.pack("<iiBBBx", GWYN, anim, 0, 1 if wait else 0, 0))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out", type=Path, help="write here instead of the package")
    args = ap.parse_args(argv)
    out = (args.out or OUT).resolve()

    sf = load_soulsformats()
    em = read_file(sf.EMEVD, str(SRC))
    if any(int(e.ID) == EVENT_ID for e in em.Events):
        raise RuntimeError(f"event {EVENT_ID} already in the game's script")

    # the map must be Gwyn's: his boss bar (2003[11] state, entity, slot, name) names GWYN
    bars = [struct.unpack_from("<ii", bytes(x.ArgData), 4)[0] for e in em.Events for x in e.Instructions
            if int(x.Bank) == 2003 and int(x.ID) == 11 and len(bytes(x.ArgData)) >= 8]
    if GWYN not in bars:
        raise RuntimeError(f"{SRC.name}: no boss bar for {GWYN} (bars: {bars}) - wrong map?")

    ev = sf.EMEVD.Event(EVENT_ID, sf.EMEVD.Event.RestBehaviorType.Default)
    # EndIfEventFlag(end, ON, event flag, 15): as the game's 1003[2] [256, flag]
    ev.Instructions.Add(ins(sf, 1003, 2, struct.pack("<BBBxi", 0, 1, 0, FLAG_GWYN_DEFEATED)))
    ev.Instructions.Add(ins(sf, 4, 2, struct.pack("<bxxxiBxxxf", MAIN, GWYN, LESS_OR_EQUAL, HP_RATIO)))
    ev.Instructions.Add(ins(sf, 2004, 21, struct.pack("<ii", GWYN, SP_KNEEL)))
    ev.Instructions.Add(force_anim(sf, ANIM_KNEEL, False))
    ev.Instructions.Add(ins(sf, 1001, 0, struct.pack("<f", CHECK_S)))
    ev.Instructions.Add(ins(sf, 4, 5, struct.pack("<bxxxiiBxxx", CHECK_GROUP, GWYN, SP_KNEEL, 1)))
    ev.Instructions.Add(ins(sf, 1000, 2, struct.pack("<BBbx", RESTART, FAIL, CHECK_GROUP)))
    ev.Instructions.Add(ins(sf, 1001, 0, struct.pack("<f", KNEEL_LEN - CHECK_S)))
    ev.Instructions.Add(force_anim(sf, ANIM_PLUNGE, False))
    em.Events.Add(ev)

    ctor = next(e for e in em.Events if int(e.ID) == 0)
    first_init = next(i for i, x in enumerate(ctor.Instructions) if int(x.Bank) == 2000 and int(x.ID) == 0)
    ctor.Instructions.Insert(first_init, ins(sf, 2000, 0, struct.pack("<iIi", 0, EVENT_ID, 0)))
    print(f"event {EVENT_ID}: HP ratio of {GWYN} <= {HP_RATIO} -> clear {SP_KNEEL}, force {ANIM_KNEEL}, after {CHECK_S} s restart unless {SP_KNEEL}, after {KNEEL_LEN} s -> force {ANIM_PLUNGE}; "
          f"started from event 0 at instruction {first_init}")

    if args.dry_run:
        return 0
    out.parent.mkdir(parents=True, exist_ok=True)
    em.Write(str(out))
    print(f"written {out} ({out.stat().st_size} B)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
