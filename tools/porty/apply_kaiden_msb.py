"""Idempotent m18_00_00_00.msb apply script for c4050 (Kaiden Sellsword). SoulsFormats.MSB1 only (soulstruct
MSB.write breaks the Regions section).

Adds model c4050 and enemy c4050_0000 (EntityID 1800250, NPC/Think 405000, collision h0005B0), cloned from
c2790_0004, and moves c2790_0005 to the stairs as in the c4050 HANDOFF. Position/rotation of Kaiden can be
changed with --pos/--rot (default: Kiln spot in front of the Gwyn fog). Collisions abort with an error:
EntityID 1800250 used by another part/region/event, or a c4050_0000 with different parameters.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_file  # noqa: E402

ENTITY_ID = 1800250
NPC_ID = 405000
POS = (425.0, -116.6, 165.0)
ROT = (0.0, -70.0, 0.0)
BK5_SHIFT_POS = (414.0, -113.4, 144.0)
COLLISION = "h0005B0"


class CollisionError(RuntimeError):
    pass


def _vec(v) -> tuple:
    return (round(float(v.X), 3), round(float(v.Y), 3), round(float(v.Z), 3))


def _entity_owners(msb) -> dict:
    owners: dict = {}
    for grp in (msb.Parts.GetEntries(), msb.Regions.GetEntries(), msb.Events.GetEntries()):
        for e in grp:
            if int(e.EntityID) > 0:
                owners.setdefault(int(e.EntityID), []).append(str(e.Name))
    return owners


def apply_msb(in_path: Path, out_path: Path, pos=POS, rot=ROT) -> dict:
    sf = load_soulsformats()
    from System.Numerics import Vector3  # type: ignore

    msb = read_file(sf.MSB1, str(in_path))

    if not any(str(m.Name) == "c4050" for m in msb.Models.Enemies):
        m = sf.MSB1.Model.Enemy()
        m.Name = "c4050"
        m.SibPath = r"N:\FRPG\data\Model\chr\c4050\sib\c4050.sib"
        msb.Models.Enemies.Add(m)

    owners = _entity_owners(msb).get(ENTITY_ID, [])
    existing = next((e for e in msb.Parts.Enemies if str(e.Name) == "c4050_0000"), None)
    if [o for o in owners if o != "c4050_0000"]:
        raise CollisionError(f"EntityID {ENTITY_ID} already used by {owners}")
    if existing is not None:
        if (str(existing.ModelName), int(existing.NPCParamID), int(existing.ThinkParamID), int(existing.EntityID)) != ("c4050", NPC_ID, NPC_ID, ENTITY_ID):
            raise CollisionError("c4050_0000 exists with different parameters")
        kaiden_added = False
    else:
        bk4 = next(e for e in msb.Parts.Enemies if str(e.Name) == "c2790_0004")
        k = bk4.DeepCopy()
        k.Name = "c4050_0000"
        k.ModelName = "c4050"
        k.NPCParamID = NPC_ID
        k.ThinkParamID = NPC_ID
        k.EntityID = ENTITY_ID
        k.PlatoonID = 0
        k.CollisionName = COLLISION
        msb.Parts.Enemies.Add(k)
        existing, kaiden_added = k, True
    existing.Position = Vector3(*[float(x) for x in pos])
    existing.Rotation = Vector3(*[float(x) for x in rot])

    bk4 = next(e for e in msb.Parts.Enemies if str(e.Name) == "c2790_0004")
    bk5 = next(e for e in msb.Parts.Enemies if str(e.Name) == "c2790_0005")
    bk5.Position = Vector3(*BK5_SHIFT_POS)
    bk5.CollisionName = COLLISION
    bk5.LightID = bk4.LightID

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    tmp.write_bytes(bytes(msb.Write()))
    tmp.replace(out_path)

    chk = read_file(sf.MSB1, str(out_path))
    ks = [e for e in chk.Parts.Enemies if str(e.Name) == "c4050_0000"]
    assert len(ks) == 1 and int(ks[0].EntityID) == ENTITY_ID
    names = [str(p.Name) for p in chk.Parts.GetEntries()]
    assert len(names) == len(set(names)), "duplicate part names"
    return {"in": str(in_path), "out": str(out_path), "kaiden_added": kaiden_added,
            "kaiden_pos": _vec(ks[0].Position), "kaiden_rot": _vec(ks[0].Rotation),
            "enemies_total": len(chk.Parts.Enemies), "parts_total": len(names)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--pos", type=float, nargs=3, default=POS, metavar=("X", "Y", "Z"))
    ap.add_argument("--rot", type=float, nargs=3, default=ROT, metavar=("X", "Y", "Z"))
    a = ap.parse_args()
    try:
        print(json.dumps(apply_msb(a.in_path, a.out_path, a.pos, a.rot), indent=2))
    except CollisionError as e:
        print(f"ERROR (collision): {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
