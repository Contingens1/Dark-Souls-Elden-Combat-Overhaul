"""Kaiden (c4050) as an elite of Undead Burg / Undead Parish (m10_01) instead of the Kiln (player, 2026-12-25).

  python move_kaiden.py msb       --in m10_01.msb       --out ...  [--spot burg|parish]   model + enemy c4050_0000
  python move_kaiden.py event     --in m10_01.emevd.dcx --out ...   no respawn and a one-time reward, the way the game treats the
                                                                    Black Knights of this map (common event 11010860, free slot 7)
  python move_kaiden.py script    --in m10_01.luabnd.dcx --out ...  his battle script (then run apply_goal_constants.py --port c4050)
  python move_kaiden.py gameparam --in GameParam --out ...          reward lot; his strength is in apply_balans.py
Every step is idempotent, works on any base and stops on an ID that holds something else. The Kiln map stays as in the base game.
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, load_soulsformats, open_param, read_binder, read_file, to_memory  # noqa: E402

NPC_ID = 405000
ENTITY_ID = 1010450
PART, MODEL, TEMPLATE = "c4050_0000", "c4050", "c2792_0000"   # template: the Black Knight of Undead Burg
# spot: position, yaw (0 looks along -Z), collision the floor belongs to, area scaling = that of the nearest Black Knight
SPOTS = {
    "burg": {"pos": (-34.0, -33.3, -65.5), "yaw": -55.0, "collision": "h1084B1", "scaling": 7004},
    "parish": {"pos": (10.8, 26.6, 60.0), "yaw": 0.0, "collision": "h1012B1", "scaling": 7005},
}
DEFAULT_SPOT = "burg"
EVENT_ID, SLOT = 11010860, 7                                  # slots 0-6 are taken by the game; the slot sets flag 11010867
LOT, LOT_TEMPLATE, WEAPON = 405000, 27900000, 451000           # Murakumo, a curved greatsword like his own (choice: a proposal)


class CollisionError(RuntimeError):
    pass


def msb(sf, src: Path, dst: Path, spot: str) -> dict:
    from System.Numerics import Vector3  # type: ignore
    s, m = SPOTS[spot], read_file(sf.MSB1, str(src))
    if not any(str(x.Name) == MODEL for x in m.Models.Enemies):
        x = sf.MSB1.Model.Enemy()
        x.Name, x.SibPath = MODEL, rf"N:\FRPG\data\Model\chr\{MODEL}\sib\{MODEL}.sib"
        m.Models.Enemies.Add(x)
    used = [str(e.Name) for g in (m.Parts.GetEntries(), m.Regions.GetEntries(), m.Events.GetEntries()) for e in g if int(e.EntityID) == ENTITY_ID]
    if [u for u in used if u != PART]:
        raise CollisionError(f"EntityID {ENTITY_ID} is used by {used}")
    if not any(str(c.Name) == s["collision"] for c in m.Parts.Collisions):
        raise CollisionError(f"no collision {s['collision']} in this map")
    k = next((e for e in m.Parts.Enemies if str(e.Name) == PART), None)
    if k is None:
        k = next(e for e in m.Parts.Enemies if str(e.Name) == TEMPLATE).DeepCopy()
        k.Name, k.ModelName, k.NPCParamID, k.ThinkParamID, k.EntityID, k.PlatoonID = PART, MODEL, NPC_ID, NPC_ID, ENTITY_ID, 0
        m.Parts.Enemies.Add(k)
    elif int(k.NPCParamID) != NPC_ID or int(k.EntityID) != ENTITY_ID:
        raise CollisionError(f"{PART} exists with other values")
    k.Position, k.Rotation, k.CollisionName = Vector3(*map(float, s["pos"])), Vector3(0.0, float(s["yaw"]), 0.0), s["collision"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    data = bytes(m.Write())
    dst.write_bytes(data)
    return {"spot": spot, "enemies": len(m.Parts.Enemies)}


def event(sf, src: Path, dst: Path) -> dict:
    e = read_file(sf.EMEVD, str(src))
    main = next(x for x in e.Events if int(x.ID) == 0)
    want = struct.pack("<5i", SLOT, EVENT_ID, ENTITY_ID, 1, LOT)
    state, last = "added", -1
    for i, ins in enumerate(main.Instructions):
        d = bytes(ins.ArgData)
        if int(ins.Bank) == 2000 and int(ins.ID) == 0 and len(d) >= 8 and struct.unpack_from("<i", d, 4)[0] == EVENT_ID:
            last = i
            if struct.unpack_from("<i", d, 0)[0] == SLOT:
                if d != want:
                    raise CollisionError(f"slot {SLOT} of event {EVENT_ID} is taken")
                state = "already there"
    if last < 0:
        raise CollisionError(f"event {EVENT_ID} is not started in this map")
    if state == "added":
        new = main.Instructions[last].DeepCopy() if hasattr(main.Instructions[last], "DeepCopy") else sf.EMEVD.Instruction(2000, 0, want)
        new.ArgData = want
        main.Instructions.Insert(last + 1, new)
        # event parameters address instructions by index: event 0 has none in this map, so nothing has to be moved
        if len(main.Parameters):
            raise CollisionError("event 0 has parameters")
    dst.parent.mkdir(parents=True, exist_ok=True)
    e.Write(str(dst.with_name(dst.name + ".tmp")))
    dst.with_name(dst.name + ".tmp").replace(dst)
    return {"slot": SLOT, "state": state}


def gameparam(sf, src: Path, dst: Path) -> dict:
    from apply_balans import _get, _set  # noqa: PLC0415
    b = read_binder(sf.BND3, str(src))
    f, p = open_param(sf, b, "ItemLotParam", "ItemLotParam")
    rows = {int(r.ID): r for r in p.Rows}
    want = {"lotItemId01": WEAPON, "lotItemCategory01": 0, "lotItemBasePoint01": 100, "lotItemNum01": 1, "enableLuck01": 0,
            **{f"lotItem{k}{i:02}": 0 for k in ("Id", "BasePoint", "Num") for i in range(2, 9)}, "getItemFlagId": -1}
    if LOT in rows:
        bad = {k: str(_get(rows[LOT], k)) for k, v in want.items() if int(_get(rows[LOT], k)) != v}
        if bad:
            raise CollisionError(f"ItemLotParam {LOT} exists with other values: {bad}")
        state = "already there"
    else:
        r = sf.PARAM.Row(rows[LOT_TEMPLATE])
        r.ID, r.Name = LOT, "Kaiden (m10_01)"
        for k, v in want.items():
            _set(sf, r, k, v)
        p.Rows.Insert(next((i for i, x in enumerate(p.Rows) if int(x.ID) > LOT), len(p.Rows)), r)
        state = "added"
    f.Bytes = to_memory(p.Write())
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(dst.name + ".tmp")
    b.Write(str(tmp))
    b.Dispose()
    tmp.replace(dst)
    return {"lot": LOT, "state": state}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("part", choices=("msb", "event", "script", "gameparam"))
    ap.add_argument("--in", dest="src", type=Path, required=True)
    ap.add_argument("--out", dest="dst", type=Path, required=True)
    ap.add_argument("--spot", choices=sorted(SPOTS), default=DEFAULT_SPOT)
    a = ap.parse_args()
    a.src, a.dst = a.src.resolve(), a.dst.resolve()
    try:
        if a.part == "script":
            import apply_kaiden_luabnd as lua  # noqa: PLC0415
            sys.argv = ["apply_kaiden_luabnd.py", "--in", str(a.src), "--out", str(a.dst)]
            return lua.main()
        sf = load_soulsformats()
        rep = msb(sf, a.src, a.dst, a.spot) if a.part == "msb" else event(sf, a.src, a.dst) if a.part == "event" else gameparam(sf, a.src, a.dst)
    except CollisionError as e:
        print(f"ERROR (collision): {e}", file=sys.stderr)
        return 2
    print(json.dumps({"part": a.part, "out": str(a.dst), **rep}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
