"""Idempotent bridge cutscene integration step (--msb-in/--msb-out, --emevd-in/--emevd-out) for c3160 on m10_01_00_00.

Coordinates the Hellkite Drake / Dragonslayer Armour REMO cutscene (scn100198, flag 11010896) with the c3160
bridge encounter (event 11010880, entity 1010880) using pure SoulsFormats (no Blender/soulstruct dependency):

- MSB (m10_01_00_00.msb):
  - Verifies c3160_0000 (EntityID 1010880) on h1113B1 at (20.15, 9.36, -29.60).
  - Assigns EntityIDs 1010882..1010886 to the five upper-deck hollows c2550_0011..c2550_0015.
- EMEVD (m10_01_00_00.emevd.dcx):
  - Event 0 (Constructor): if flag 11010896 ON -> enable 11010900 (suppress vanilla Hellkite on reload); RunEvent(11010880).
  - Event 11010791: singleplayer plays REMO 100198 (multiplayer keeps 7005 + 395 frames), then enables 11010900 and 11010896
    (removes vanilla warp to 1012310).
  - Event 11010780: object o1290 accepts either TAE 1000 or flag 11010896.
  - Event 11010880 (RestartOnRest): hides c3160 + disables AI until 11010896, disables Hellkite (1010300..1010302) and
    five bridge hollows (1010882..1010886), respects defeat flag 11010880, otherwise enables c3160 + AI and awaits death.
    Reward: the vanilla Hellkite tail lot (Drake Sword), once, since the cutscene removes the drake and its tail.

Aborts (rc 2) on any EntityID / instruction collision; byte-idempotent on re-run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True

PORTY_DIR = Path(__file__).resolve().parents[1]
if str(PORTY_DIR) not in sys.path:
    sys.path.insert(0, str(PORTY_DIR))

from porty_common import load_soulsformats, read_file  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

PLAYER = 10000
SCENE_ID = 100198
FLIGHT_EVENT = 11010791
AFTERMATH_EVENT = 11010780
ENCOUNTER_EVENT = 11010880
FLAG_FINISHED = 11010896
FLAG_SUPPRESSED = 11010900
BOSS_ENTITY = 1010880
BOSS_NAME_ID = 3160
REWARD_LOT = 34310000   # vanilla Hellkite tail lot: Drake Sword
REWARD_FLAG = 51010980  # that lot's own getItemFlagId, so a sword already cut off the tail is not given twice
BRIDGE_REGION = 1012305
DRAKE_ENTITIES = (1010300, 1010301, 1010302)
HOLLOW_ENTITIES = {f"c2550_{i:04d}": 1010882 + idx for idx, i in enumerate(range(11, 16))}
EXPECTED_BOSS_POS = (20.15, 9.36, -29.60)
EXPECTED_BOSS_COLLISION = "h1113B1"


class CollisionError(RuntimeError):
    pass


def _ins(sf, bank: int, iid: int, data: bytes):
    return sf.EMEVD.Instruction(bank, iid, net_bytes(data))


def _ikey(ins) -> tuple[int, int, bytes]:
    return (int(ins.Bank), int(ins.ID), bytes(ins.ArgData))


def _ctor_prefix() -> list[tuple[int, int, bytes]]:
    return [
        (1003, 1, struct.pack("<BBBxi", 1, 0, 0, FLAG_FINISHED)),       # SkipIfFlagDisabled(1, 11010896)
        (2003, 2, struct.pack("<iBxxx", FLAG_SUPPRESSED, 1)),            # EnableFlag(11010900)
        (2000, 0, struct.pack("<iIi", 0, ENCOUNTER_EVENT, 0)),           # RunEvent(11010880, slot=0)
    ]


def _flight_vanilla_tail() -> list[tuple[int, int, bytes]]:
    return [
        (2003, 18, struct.pack("<iibxxx", DRAKE_ENTITIES[0], 7005, 0)),  # ForceAnimation(1010300, 7005)
        (1001, 1, struct.pack("<i", 395)),                               # WaitFrames(395)
        (2004, 41, struct.pack("<iBxxxii", DRAKE_ENTITIES[0], 1, 1012310, -1)),  # Warp to 1012310
        (2003, 2, struct.pack("<iBxxx", 11015310, 0)),                   # DisableFlag(11015310)
    ]


def _flight_patched_tail() -> list[tuple[int, int, bytes]]:
    return [
        (1003, 5, struct.pack("<BBxx", 3, 3)),                           # SkipLinesIfSingleplayer(3)
        (2003, 18, struct.pack("<iibxxx", DRAKE_ENTITIES[0], 7005, 0)),  # ForceAnimation(1010300, 7005)
        (1001, 1, struct.pack("<i", 395)),                               # WaitFrames(395)
        (1000, 3, struct.pack("<Bxxx", 1)),                              # SkipLines(1)
        (2002, 3, struct.pack("<iii", SCENE_ID, 0, PLAYER)),             # PlayCutscene(100198, 0, 10000)
        (2003, 2, struct.pack("<iBxxx", FLAG_SUPPRESSED, 1)),            # EnableFlag(11010900)
        (2003, 2, struct.pack("<iBxxx", FLAG_FINISHED, 1)),              # EnableFlag(11010896)
    ]


def _aftermath_vanilla_wait() -> tuple[int, int, bytes]:
    return (4, 8, struct.pack("<bxxxiiBxxx", 0, DRAKE_ENTITIES[0], 1000, 1))


def _aftermath_patched_wait() -> list[tuple[int, int, bytes]]:
    return [
        (4, 8, struct.pack("<bxxxiiBxxx", -1, DRAKE_ENTITIES[0], 1000, 1)),
        (3, 0, struct.pack("<bBBxi", -1, 1, 0, FLAG_FINISHED)),
        (0, 0, struct.pack("<bBbx", 0, 1, -1)),
    ]


def _reward_ops() -> list[tuple[int, int, bytes]]:
    return [                                                              # same as apply_portevent.reward_once
        (1003, 1, struct.pack("<BBBxi", 3, 1, 0, REWARD_FLAG)),          # SkipLinesIfFlagEnabled(3, received)
        (1001, 0, struct.pack("<f", 3.0)),                              # Wait: death animation / map load
        (2003, 4, struct.pack("<i", REWARD_LOT)),                       # AwardItemLot
        (2003, 2, struct.pack("<iBxxx", REWARD_FLAG, 1)),               # EnableFlag(received)
    ]


def _encounter_specs() -> list[tuple[int, int, bytes]]:
    ops: list[tuple[int, int, bytes]] = [
        (1003, 1, struct.pack("<BBBxi", 3, 1, 0, FLAG_FINISHED)),        # SkipLinesIfFlagEnabled(3, 11010896)
        (2004, 1, struct.pack("<iBxxx", BOSS_ENTITY, 0)),                # DisableAI(1010880)
        (2004, 5, struct.pack("<iBxxx", BOSS_ENTITY, 0)),                # DisableCharacter(1010880)
        (3, 0, struct.pack("<bBBxi", 0, 1, 0, FLAG_FINISHED)),           # Await FlagEnabled(11010896)
    ]
    for ent in (*DRAKE_ENTITIES, *HOLLOW_ENTITIES.values()):
        ops.append((2004, 1, struct.pack("<iBxxx", ent, 0)))             # DisableAI
        ops.append((2004, 5, struct.pack("<iBxxx", ent, 0)))             # DisableCharacter
    ops.extend([
        (1003, 1, struct.pack("<BBBxi", 7, 0, 0, ENCOUNTER_EVENT)),      # SkipLinesIfFlagDisabled(7, 11010880)
        (2004, 5, struct.pack("<iBxxx", BOSS_ENTITY, 0)),                # DisableCharacter(1010880)
        (2004, 4, struct.pack("<iBxxx", BOSS_ENTITY, 0)),                # Kill(1010880, award_souls=False)
        *_reward_ops(),                                                  # quit during the wait / killed before the reward existed
        (1000, 4, struct.pack("<Bxxx", 0)),                              # End()
        (2004, 5, struct.pack("<iBxxx", BOSS_ENTITY, 1)),                # EnableCharacter(1010880)
        (2004, 1, struct.pack("<iBxxx", BOSS_ENTITY, 1)),                # EnableAI(1010880)
        # Show boss bar when player is on the bridge (1012305) or within 35 m (Sunlight Altar side),
        # so it appears right after the cutscene but stays hidden when respawning at Undead Burg bonfire.
        (3, 2, struct.pack("<bBxxii", -1, 1, PLAYER, BRIDGE_REGION)),    # IF In Area (-1): player in 1012305
        (3, 3, struct.pack("<bBxxiif", -1, 1, PLAYER, BOSS_ENTITY, 35.0)),  # IF Within Distance (-1): <= 35 m
        (0, 0, struct.pack("<bBbx", 0, 1, -1)),                          # IF Condition Group: main <- OR -1
        (2003, 11, struct.pack("<bxxxihh", 1, BOSS_ENTITY, 0, BOSS_NAME_ID)),  # DisplayBossHealthBar(slot 0, 3160)
        (4, 0, struct.pack("<bxxxiBxxx", 0, BOSS_ENTITY, 1)),            # Await CharacterDead(1010880)
        (2003, 2, struct.pack("<iBxxx", ENCOUNTER_EVENT, 1)),            # EnableFlag(11010880)
        (2003, 12, struct.pack("<i", BOSS_ENTITY)),                      # HandleBossDefeat (VICTORY ACHIEVED banner)
        *_reward_ops(),
    ])
    return ops


def patch_msb(sf, in_path: Path, out_path: Path) -> dict:
    msb = read_file(sf.MSB1, str(in_path))
    boss = next((e for e in msb.Parts.Enemies if int(e.EntityID) == BOSS_ENTITY), None)
    if boss is None:
        raise CollisionError(f"c3160 entity {BOSS_ENTITY} not found in {in_path}")
    bpos = (round(float(boss.Position.X), 2), round(float(boss.Position.Y), 2), round(float(boss.Position.Z), 2))
    if str(boss.Name) != "c3160_0000" or str(boss.CollisionName) != EXPECTED_BOSS_COLLISION or bpos != EXPECTED_BOSS_POS:
        raise CollisionError(
            f"Unexpected c3160 spawn: name={boss.Name!r} col={boss.CollisionName!r} pos={bpos} "
            f"(expected 'c3160_0000', {EXPECTED_BOSS_COLLISION!r}, {EXPECTED_BOSS_POS})"
        )

    # Check EntityID collisions across all parts, regions, and events
    all_entries = (
        list(msb.Parts.GetEntries())
        + list(msb.Regions.GetEntries())
        + list(msb.Events.GetEntries())
    )
    owners: dict[int, list[str]] = {}
    for entry in all_entries:
        eid = int(entry.EntityID)
        if eid > 0:
            owners.setdefault(eid, []).append(str(entry.Name))

    enemies_by_name = {str(e.Name): e for e in msb.Parts.Enemies}
    for name, target_eid in HOLLOW_ENTITIES.items():
        part = enemies_by_name.get(name)
        if part is None:
            raise CollisionError(f"Bridge hollow {name!r} missing from {in_path}")
        if str(part.ModelName) != "c2550" or str(part.CollisionName) != EXPECTED_BOSS_COLLISION:
            raise CollisionError(f"Unexpected bridge hollow {name!r}: model={part.ModelName!r}, col={part.CollisionName!r}")
        if not (9.0 <= float(part.Position.Y) < 10.0):
            raise CollisionError(f"Unexpected bridge hollow {name!r} Y={float(part.Position.Y):.2f}")
        cur_eid = int(part.EntityID)
        if cur_eid not in (-1, target_eid):
            raise CollisionError(f"Hollow {name!r} already has unexpected EntityID {cur_eid} (expected -1 or {target_eid})")
        foreign = [n for n in owners.get(target_eid, []) if n != name]
        if foreign:
            raise CollisionError(f"EntityID {target_eid} collision with {foreign}")
        part.EntityID = target_eid

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    msb.Write(str(tmp))
    tmp.replace(out_path)

    chk = read_file(sf.MSB1, str(out_path))
    chk_by_eid = {int(e.EntityID): str(e.Name) for e in chk.Parts.Enemies if int(e.EntityID) > 0}
    assert chk_by_eid.get(BOSS_ENTITY) == "c3160_0000"
    for name, target_eid in HOLLOW_ENTITIES.items():
        assert chk_by_eid.get(target_eid) == name, f"MSB readback mismatch for {target_eid}: {chk_by_eid.get(target_eid)!r}"
    return {
        "in": str(in_path),
        "out": str(out_path),
        "sha256_12": hashlib.sha256(out_path.read_bytes()).hexdigest()[:12],
        "hollows": HOLLOW_ENTITIES,
    }


def patch_emevd(sf, in_path: Path, out_path: Path) -> dict:
    em = read_file(sf.EMEVD, str(in_path))
    events_by_id = {int(e.ID): e for e in em.Events}
    for req in (0, FLIGHT_EVENT, AFTERMATH_EVENT):
        if req not in events_by_id:
            raise CollisionError(f"Required vanilla event {req} missing from {in_path}")

    # 1. Event 11010791 (Hellkite flyover -> REMO 100198 in singleplayer)
    flight = events_by_id[FLIGHT_EVENT]
    fkeys = [_ikey(i) for i in flight.Instructions]
    van_tail = _flight_vanilla_tail()
    pat_tail = _flight_patched_tail()
    if len(fkeys) >= len(pat_tail) and fkeys[-len(pat_tail):] == pat_tail:
        pass  # already patched (idempotent)
    elif len(fkeys) >= len(van_tail) and fkeys[-len(van_tail):] == van_tail:
        keep = len(fkeys) - len(van_tail)
        while flight.Instructions.Count > keep:
            flight.Instructions.RemoveAt(keep)
        for bank, iid, data in pat_tail:
            flight.Instructions.Add(_ins(sf, bank, iid, data))
    else:
        raise CollisionError(f"Event {FLIGHT_EVENT} tail matches neither vanilla nor patched cutscene state")

    # 2. Event 11010780 (o1290 bridge aftermath accepts TAE 1000 OR flag 11010896)
    after = events_by_id[AFTERMATH_EVENT]
    akeys = [_ikey(i) for i in after.Instructions]
    van_wait = _aftermath_vanilla_wait()
    pat_wait = _aftermath_patched_wait()
    already_after = any(akeys[i:i + len(pat_wait)] == pat_wait for i in range(len(akeys) - len(pat_wait) + 1))
    if not already_after:
        if van_wait not in akeys:
            raise CollisionError(f"Event {AFTERMATH_EVENT} missing expected vanilla TAE wait instruction")
        idx = akeys.index(van_wait)
        after.Instructions.RemoveAt(idx)
        for off, (bank, iid, data) in enumerate(pat_wait):
            after.Instructions.Insert(idx + off, _ins(sf, bank, iid, data))

    # 3. Event 11010880 (RestartOnRest: hide until 11010896, disable drake + hollows, manage c3160 lifecycle)
    for e in list(em.Events):
        if int(e.ID) == ENCOUNTER_EVENT:
            em.Events.Remove(e)
    ev = sf.EMEVD.Event(ENCOUNTER_EVENT, sf.EMEVD.Event.RestBehaviorType.Restart)
    for bank, iid, data in _encounter_specs():
        ev.Instructions.Add(_ins(sf, bank, iid, data))
    em.Events.Add(ev)

    # 4. Event 0 (Constructor): prepend [SkipIfFlagDisabled(1, 11010896), EnableFlag(11010900), RunEvent(11010880)]
    ctor = events_by_id[0]
    prefix = _ctor_prefix()
    # Remove any prior RunEvent(11010880) anywhere in Constructor
    for ins in list(ctor.Instructions):
        if int(ins.Bank) == 2000 and int(ins.ID) == 0 and len(bytes(ins.ArgData)) >= 8:
            if struct.unpack_from("<iI", bytes(ins.ArgData))[1] == ENCOUNTER_EVENT:
                ctor.Instructions.Remove(ins)
    # Remove prior 2-instruction reload suppression prefix if already at top
    if ctor.Instructions.Count >= 2 and [_ikey(ctor.Instructions[0]), _ikey(ctor.Instructions[1])] == prefix[:2]:
        ctor.Instructions.RemoveAt(0)
        ctor.Instructions.RemoveAt(0)
    for off, (bank, iid, data) in enumerate(prefix):
        ctor.Instructions.Insert(off, _ins(sf, bank, iid, data))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    em.Write(str(tmp))
    tmp.replace(out_path)

    # Readback verification
    chk = read_file(sf.EMEVD, str(out_path))
    chk_by_id = {int(e.ID): e for e in chk.Events}
    assert [_ikey(chk_by_id[0].Instructions[i]) for i in range(3)] == prefix
    assert [_ikey(i) for i in chk_by_id[FLIGHT_EVENT].Instructions][-len(pat_tail):] == pat_tail
    chk_akeys = [_ikey(i) for i in chk_by_id[AFTERMATH_EVENT].Instructions]
    assert any(chk_akeys[i:i + len(pat_wait)] == pat_wait for i in range(len(chk_akeys) - len(pat_wait) + 1))
    chk_enc = chk_by_id[ENCOUNTER_EVENT]
    assert chk_enc.RestBehavior == sf.EMEVD.Event.RestBehaviorType.Restart
    assert [_ikey(i) for i in chk_enc.Instructions] == _encounter_specs()
    return {
        "in": str(in_path),
        "out": str(out_path),
        "sha256_12": hashlib.sha256(out_path.read_bytes()).hexdigest()[:12],
        "encounter_instructions": int(chk_enc.Instructions.Count),
        "events_total": int(chk.Events.Count),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--msb-in", type=Path, default=None)
    ap.add_argument("--msb-out", type=Path, default=None)
    ap.add_argument("--emevd-in", type=Path, default=None)
    ap.add_argument("--emevd-out", type=Path, default=None)
    ap.add_argument("--sf-dir", type=Path, default=None)
    a = ap.parse_args()
    if not (a.msb_in or a.emevd_in):
        ap.error("Provide --msb-in/--msb-out and/or --emevd-in/--emevd-out")
    sf = load_soulsformats(str(a.sf_dir.resolve()) if a.sf_dir else None)
    rep: dict = {}
    try:
        if a.msb_in:
            if not a.msb_out:
                ap.error("--msb-out is required with --msb-in")
            rep["msb"] = patch_msb(sf, a.msb_in.resolve(), a.msb_out.resolve())
        if a.emevd_in:
            if not a.emevd_out:
                ap.error("--emevd-out is required with --emevd-in")
            rep["emevd"] = patch_emevd(sf, a.emevd_in.resolve(), a.emevd_out.resolve())
    except CollisionError as exc:
        print(f"ERROR (collision): {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
