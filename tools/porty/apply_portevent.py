"""Idempotent EMEVD step: field-boss script for a port (c4720 / c5800) in the script of ITS map (m15_01 / m15_00).

One event `event_base`, started from event 0 (2000[0], like tools/gwyn_event.py), modelled on the game's own Gwyn events
11805392 (boss bar) and 11800001 (death) in m18_00_00_00 (decoded with soulstruct's ds1-common.emedf):

   (Godfrey: wall object + light SFX off first; hidden until: bonfire lit AND the player in the trigger region)
   skip 3 lines if the "defeated" flag is OFF
   [flag ON]  disable the boss, force its death without souls, end        -> no respawn after the kill, no corpse on reload
   AI of the boss off                                                      -> it idles until the player comes near
   wait until the player is inside the start region (sphere in the MSB)
   AI on, boss health bar (slot 0, NPC_name FMG id `name_id`)
   wait until the boss is dead
   set the "defeated" flag, Handle Boss Defeat                             -> the game's own victory banner

No fog gate, no music change (field boss, version 1). Aborts if the event id is already in the script.
A port with `field_enemy` (Ordovis) gets only the "stays dead" part: skip if not defeated / disable + death / end,
then wait until dead and set the flag (no trigger, AI untouched, no bar, no Handle Boss Defeat).
With `reward_lot` / `reward_flag` the item lot is awarded once after the kill (also on a later load if the enemy is
already dead and the reward was never received).

RestBehavior = Restart, like every vanilla boss event (11505392 / 11515392 / 11205392 / 11805392) and the unique
enemy defeat events (11200800 / 11200801): resting at a bonfire respawns the map's characters, so the event has to
run again to disable a boss that is already defeated. With Default the event stays ended and the boss comes back.

  python -B tools\\porty\\apply_portevent.py --port c4720 --in <vanilla m15_01 emevd> --out <emevd>
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_file  # noqa: E402
from porty_m15 import PORTS  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

PLAYER = 10000


def ins(sf, bank: int, iid: int, data: bytes):
    return sf.EMEVD.Instruction(bank, iid, net_bytes(data))


def reward_once(sf, add, lot: int, got: int):
    """4 instructions. Skipped once the "received" flag is on; the flag is also set here so a reload cannot repeat it."""
    add(ins(sf, 1003, 1, struct.pack("<BBBxi", 3, 1, 0, got)))                    # SKIP IF reward flag ON
    add(ins(sf, 1001, 0, struct.pack("<f", 3.0)))                                 # Wait: death animation / map load
    add(ins(sf, 2003, 4, struct.pack("<i", lot)))                                 # Award Item Lot (straight to the inventory)
    add(ins(sf, 2003, 2, struct.pack("<iBxxx", got, 1)))                          # Set Event Flag: reward received


def build_field_enemy_event(sf, s: dict):
    """Plain field enemy (Ordovis): no trigger, no boss bar, no victory banner; it only stays dead after the kill."""
    ent, flag = s["entity"], s["flag_defeated"]
    lot, got = s.get("reward_lot"), s.get("reward_flag")
    ev = sf.EMEVD.Event(int(s["event_base"]), sf.EMEVD.Event.RestBehaviorType.Restart)
    add = ev.Instructions.Add

    add(ins(sf, 1003, 1, struct.pack("<BBBxi", 7 if lot else 3, 0, 0, flag)))    # SKIP IF defeated flag OFF: the lines below
    add(ins(sf, 2004, 5, struct.pack("<iBxxx", ent, 0)))                          # Change Character Enable State: disabled
    add(ins(sf, 2004, 4, struct.pack("<iBxxx", ent, 0)))                          # Force Character Death, no souls
    if lot:
        reward_once(sf, add, lot, got)                                            # killed before the reward existed / quit during the wait
    add(ins(sf, 1000, 4, struct.pack("<Bxxx", 0)))                                # END Unconditionally
    add(ins(sf, 4, 0, struct.pack("<bxxxiBxxx", 0, ent, 1)))                      # IF Character Dead (main group)
    add(ins(sf, 2003, 2, struct.pack("<iBxxx", flag, 1)))                         # Set Event Flag: defeated ON
    if lot:
        reward_once(sf, add, lot, got)
    return ev


def build_event(sf, s: dict):
    if s.get("field_enemy"):
        return build_field_enemy_event(sf, s)
    ent, flag, region = s["entity"], s["flag_defeated"], s["region"]
    walls = s.get("walls", [])
    hidden = bool(s.get("hidden_until_trigger"))
    bonfire = s.get("bonfire_flag")
    ev = sf.EMEVD.Event(int(s["event_base"]), sf.EMEVD.Event.RestBehaviorType.Restart)
    add = ev.Instructions.Add

    def walls_off(root_only: int = 1):
        for w in walls:
            add(ins(sf, 2005, 3, struct.pack("<iBxxx", w["obj_entity"], 0)))      # (De)activate Object: off
            add(ins(sf, 2006, 1, struct.pack("<iBxxx", w["sfx_entity"], root_only)))  # Delete Map SFX; 1 = fade out (end of fight), 0 = at once (map start)

    def walls_on():
        for w in walls:
            add(ins(sf, 2005, 3, struct.pack("<iBxxx", w["obj_entity"], 1)))
            add(ins(sf, 2006, 2, struct.pack("<i", w["sfx_entity"])))             # Spawn Map SFX

    sup = list(s.get("suppress_entities", []))
    lot, got = s.get("reward_lot"), s.get("reward_flag")
    walls_off(0)                                                                  # the light wall exists only during the fight; gone at once on load
    add(ins(sf, 1003, 1, struct.pack("<BBBxi", 3 + len(sup) + (4 if lot else 0), 0, 0, flag)))  # SKIP IF defeated flag OFF: the lines below
    add(ins(sf, 2004, 5, struct.pack("<iBxxx", ent, 0)))                          # Change Character Enable State: disabled
    add(ins(sf, 2004, 4, struct.pack("<iBxxx", ent, 0)))                          # Force Character Death, no souls
    for e2 in sup:
        add(ins(sf, 2004, 5, struct.pack("<iBxxx", e2, 1)))                       # defeated already: the suppressed enemies are back
    if lot:
        reward_once(sf, add, lot, got)                                            # killed before the reward existed / quit during the wait
    add(ins(sf, 1000, 4, struct.pack("<Bxxx", 0)))                                # END Unconditionally
    for e2 in sup:
        add(ins(sf, 2004, 5, struct.pack("<iBxxx", e2, 0)))                       # suppressed (the pot thrower) until the boss is dead
    if hidden:
        add(ins(sf, 2004, 5, struct.pack("<iBxxx", ent, 0)))                      # not there until the trigger
    add(ins(sf, 2004, 1, struct.pack("<iBxxx", ent, 0)))                          # Set Character AI State: disabled
    if bonfire:
        add(ins(sf, 3, 0, struct.pack("<bBBxi", 1, 1, 0, int(bonfire))))          # IF Event Flag (group 1): bonfire lit
    add(ins(sf, 3, 2, struct.pack("<bBxxii", 1, 1, PLAYER, region)))              # IF In/Outside Area (group 1): player inside
    add(ins(sf, 0, 0, struct.pack("<bBbx", 0, 1, 1)))                             # IF Condition Group: main <- group 1
    walls_on()
    appear_delay = float(s.get("appear_delay", 0.0))
    if appear_delay > 0:
        add(ins(sf, 1001, 0, struct.pack("<f", appear_delay)))                    # Wait Fixed Time: wall up, boss not spawned yet
    if s.get("spawn_region"):
        add(ins(sf, 2004, 40, struct.pack("<iBxxxiii", ent, 1, int(s["spawn_region"]), -1, PLAYER)))  # Warp + copy floor (collision) from the player
    if hidden:
        add(ins(sf, 2004, 5, struct.pack("<iBxxx", ent, 1)))                      # enabled
    ai_delay = float(s.get("ai_delay", s.get("spawn_delay", 0.0)))
    if ai_delay > 0:
        add(ins(sf, 1001, 0, struct.pack("<f", ai_delay)))                        # Wait Fixed Time: the boss stands there, AI still off
    add(ins(sf, 2004, 1, struct.pack("<iBxxx", ent, 1)))                          # AI enabled
    add(ins(sf, 2003, 11, struct.pack("<bxxxihh", 1, ent, 0, int(s["name_id"])))) # Display Boss Health Bar, slot 0
    add(ins(sf, 4, 0, struct.pack("<bxxxiBxxx", 0, ent, 1)))                      # IF Character Dead (main group)
    add(ins(sf, 2003, 2, struct.pack("<iBxxx", flag, 1)))                         # Set Event Flag: defeated ON
    add(ins(sf, 2003, 12, struct.pack("<i", ent)))                                # Handle Boss Defeat
    walls_off()
    for e2 in sup:
        add(ins(sf, 2004, 5, struct.pack("<iBxxx", e2, 1)))                       # back after the victory
    if lot:
        reward_once(sf, add, lot, got)
    return ev


def apply_event(port: str, in_path: Path, out_path: Path, sf_dir: Path | None = None) -> dict:
    s = PORTS[port]
    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    em = read_file(sf.EMEVD, str(in_path))
    eid = int(s["event_base"])
    for e in list(em.Events):  # rebuild: the result does not depend on a previous run
        if int(e.ID) == eid:
            em.Events.Remove(e)
    ctor = next(e for e in em.Events if int(e.ID) == 0)
    for x in list(ctor.Instructions):
        if int(x.Bank) == 2000 and int(x.ID) == 0 and len(bytes(x.ArgData)) >= 8 and struct.unpack_from("<iI", bytes(x.ArgData))[1] == eid:
            ctor.Instructions.Remove(x)
    em.Events.Add(build_event(sf, s))
    first_init = next(i for i, x in enumerate(ctor.Instructions) if int(x.Bank) == 2000 and int(x.ID) == 0)
    ctor.Instructions.Insert(first_init, ins(sf, 2000, 0, struct.pack("<iIi", 0, eid, 0)))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    em.Write(str(tmp))
    tmp.replace(out_path)
    chk = read_file(sf.EMEVD, str(out_path))
    mine = [e for e in chk.Events if int(e.ID) == eid]
    inits = [x for x in next(e for e in chk.Events if int(e.ID) == 0).Instructions
             if int(x.Bank) == 2000 and int(x.ID) == 0 and struct.unpack_from("<iI", bytes(x.ArgData))[1] == eid]
    assert len(mine) == 1 and mine[0].Instructions.Count == build_event(sf, s).Instructions.Count and len(inits) == 1
    return {"port": port, "event": eid, "instructions": int(mine[0].Instructions.Count), "flag_defeated": s["flag_defeated"], "entity": s["entity"],
            "region": s.get("region"), "name_id": s.get("name_id"), "field_enemy": bool(s.get("field_enemy")),
            "events_total": chk.Events.Count}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", required=True, choices=sorted(PORTS))
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--sf-dir", type=Path, default=None)
    a = ap.parse_args()
    print(json.dumps(apply_event(a.port, a.in_path.resolve(), a.out_path.resolve(), a.sf_dir.resolve() if a.sf_dir else None), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
