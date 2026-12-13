"""Idempotent: a short ladder from the Sen's Fortress stair landing up to the bonfire-level corridor (m15_00).

Measured 2026-12-13 (tools/porty/probe_obejscie.py, probe_drabina.py, work/probe_lad_floors.py;
docs in _strata\\PLAN_OBEJSCIE_DEVONIA.md):
  - landing floor h0018B0 @56.600, x 76-80 / z 288-290.4; the wall is 0.4 m north of the player's marker
    (77.96, 56.66, 290.05) and runs the full height;
  - the upper floor h0170B0 starts at z >= 290.5 and is @60.025 right at the ladder's top exit XZ.

A DS1R ladder is a plain MSB Object part; its ObjectParam row has isLadder=1 and event 0 must call
RegisterLadder (2009[0]). The climb ends are the model's FLVER dummies, NOT its mesh: ref 191 = bottom
entry, ref 192 = top exit. Checked against all four vanilla m15_00 ladders: 191 and 192 sit on the real
collision floors within 4 cm. The first test used Blighttown's o4122, whose top dummy is only 3.05 m up,
so the climb ended 0.35 m below the upper floor (the player clipped into it) and the rust texture did not
belong in Sen's.

Now: vanilla Sen's ladder **o5402** (wood m15_obj_wood, 5.076 m), trimmed by 1.088 m in the middle by
tools/porty/make_drabina_model.py, which also moves dummies 192/194 down. No map places an o5402 part,
so overriding obj\\o5402.objbnd.dcx affects nothing else. Part Y 56.568 puts dummy 191 on 56.600 and
dummy 192 on 60.020.

  python -B tools\\porty\\apply_drabina.py --kind msb   --in <m15_00 msb>   --out <msb>
  python -B tools\\porty\\apply_drabina.py --kind event --in <m15_00 emevd> --out <emevd> [--noresp]
"""
from __future__ import annotations

import argparse
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_file  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

LADDER = {
    "map": "m15_00_00_00",
    "model": "o5402",                 # Sen's wood ladder, trimmed to 3.988 m by make_drabina_model.py
    "part": "o5402_0000",
    "template": "o5401_0000",         # a ladder of this map: same lod / shadow settings
    "pos": (77.96, 56.568, 290.06),   # dummy 191 -> 56.600 (landing), dummy 192 -> 60.020 (upper floor)
    "rot_y": 0.0,                     # climb face towards +/-z, like vanilla o5401_0000
    "entity": 1501144,                # free: vanilla uses 1501140-43
    "flag_start": 11500018,           # free: vanilla uses 11500010-17
    "flag_stop": 11500019,
    "collision": None,                # null is fine for ladders (vanilla m14_00 o4122_0000, m15_01 o5410_0000)
    "sib": r"N:\FRPG\data\Model\obj\o5402\sib\o5402.sib",
    "port_event": 11500880,           # Devonia; --noresp also applies the bonfire-rest fix here
    "objbnd": "obj/o5402.objbnd.dcx",  # the trimmed model, shipped in the same mod folder
}


def apply_msb(sf, in_path: Path, out_path: Path) -> dict:
    from System.Numerics import Vector3  # type: ignore  # pythonnet must be loaded first

    msb = read_file(sf.MSB1, str(in_path))
    s = LADDER
    for m in [x for x in list(msb.Models.Objects) if str(x.Name) == s["model"]]:
        msb.Models.Objects.Remove(m)
    mdl = sf.MSB1.Model.Object()
    mdl.Name = s["model"]
    mdl.SibPath = s["sib"]
    msb.Models.Objects.Add(mdl)

    for p in [x for x in list(msb.Parts.Objects) if str(x.Name) == s["part"]]:
        msb.Parts.Objects.Remove(p)
    tmpl = next(o for o in msb.Parts.Objects if str(o.Name) == s["template"])
    o = tmpl.DeepCopy()
    o.Name = s["part"]
    o.ModelName = s["model"]
    o.EntityID = int(s["entity"])
    o.CollisionName = s["collision"]
    o.Position = Vector3(*[float(v) for v in s["pos"]])
    o.Rotation = Vector3(0.0, float(s["rot_y"]), 0.0)
    o.Scale = Vector3(1.0, 1.0, 1.0)
    o.InitAnimID = -1
    msb.Parts.Objects.Add(o)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    msb.Write(str(out_path))

    chk = read_file(sf.MSB1, str(out_path))
    mine = [p for p in chk.Parts.Objects if str(p.Name) == s["part"]]
    assert len(mine) == 1, "ladder part not written exactly once"
    p = mine[0]
    assert str(p.ModelName) == s["model"] and int(p.EntityID) == s["entity"]
    assert abs(float(p.Position.X) - s["pos"][0]) < 0.01 and abs(float(p.Position.Y) - s["pos"][1]) < 0.01
    assert any(str(m.Name) == s["model"] for m in chk.Models.Objects), "model entry missing"
    assert chk.Parts.Objects.Count == msb.Parts.Objects.Count
    return {"kind": "msb", "part": s["part"], "model": s["model"], "entity": s["entity"],
            "pos": list(s["pos"]), "rot_y": s["rot_y"], "collision": s["collision"],
            "objects_total": int(chk.Parts.Objects.Count), "object_models": int(chk.Models.Objects.Count),
            "out": str(out_path)}


def apply_event(sf, in_path: Path, out_path: Path, noresp: bool = False) -> dict:
    s = LADDER
    em = read_file(sf.EMEVD, str(in_path))
    ctor = next(e for e in em.Events if int(e.ID) == 0)
    for x in [q for q in list(ctor.Instructions)
              if int(q.Bank) == 2009 and int(q.ID) == 0 and len(bytes(q.ArgData)) >= 12
              and struct.unpack_from("<i", bytes(q.ArgData), 8)[0] == s["entity"]]:
        ctor.Instructions.Remove(x)
    idx = max((i for i, q in enumerate(ctor.Instructions) if int(q.Bank) == 2009 and int(q.ID) == 0), default=-1)
    data = struct.pack("<iii", int(s["flag_start"]), int(s["flag_stop"]), int(s["entity"]))
    ctor.Instructions.Insert(idx + 1, sf.EMEVD.Instruction(2009, 0, net_bytes(data)))

    rest = None
    if noresp:
        ev = next(e for e in em.Events if int(e.ID) == int(s["port_event"]))
        ev.RestBehavior = sf.EMEVD.Event.RestBehaviorType.Restart
        rest = int(ev.RestBehavior)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    em.Write(str(out_path))

    chk = read_file(sf.EMEVD, str(out_path))
    c0 = next(e for e in chk.Events if int(e.ID) == 0)
    regs = [struct.unpack("<iii", bytes(q.ArgData)) for q in c0.Instructions
            if int(q.Bank) == 2009 and int(q.ID) == 0]
    assert regs.count((s["flag_start"], s["flag_stop"], s["entity"])) == 1, "RegisterLadder not written once"
    assert c0.Instructions.Count == ctor.Instructions.Count
    if noresp:
        assert int(next(e for e in chk.Events if int(e.ID) == int(s["port_event"])).RestBehavior) == 1
    return {"kind": "event", "register_ladder": [s["flag_start"], s["flag_stop"], s["entity"]],
            "ladders_registered": len(regs), "event0_instructions": int(c0.Instructions.Count),
            "port_event_rest": rest, "out": str(out_path)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--kind", required=True, choices=("msb", "event"))
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--noresp", action="store_true", help="event only: also set the port event RestBehavior=Restart")
    ap.add_argument("--sf-dir", type=Path, default=None)
    a = ap.parse_args()
    sf = load_soulsformats(str(a.sf_dir) if a.sf_dir else None)
    fn = apply_msb if a.kind == "msb" else lambda *x: apply_event(*x, a.noresp)
    print(json.dumps(fn(sf, a.in_path.resolve(), a.out_path.resolve()), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())