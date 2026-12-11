"""Idempotent MSB1 step: puts a ported boss (c4720 / c5800) on its m15 map as a NEW enemy part plus a start region.

Cloned from a plain enemy of the same map (zero draw/disp groups, as every vanilla enemy there), EntityID / NPC / Think /
collision / position from tools/porty/porty_m15.py. Adds the chr model to Models.Enemies and one sphere region
(EntityID `region`) used by the boss event. Aborts (rc 2) if an EntityID is already owned by something else.

  python -B tools\\porty\\apply_portmsb.py --port c4720 --in <vanilla m15_01 msb> --out <msb>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_file  # noqa: E402
from porty_m15 import PORTS  # noqa: E402


class CollisionError(RuntimeError):
    pass


def apply_msb(port: str, in_path: Path, out_path: Path, sf_dir: Path | None = None) -> dict:
    s = PORTS[port]
    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    from System.Numerics import Vector3  # type: ignore

    msb = read_file(sf.MSB1, str(in_path))
    part_name = f"{port}_0000"
    region_name = f"{port}_start"

    owners: dict = {}
    for grp in (msb.Parts.GetEntries(), msb.Regions.GetEntries(), msb.Events.GetEntries()):
        for e in grp:
            if int(e.EntityID) > 0:
                owners.setdefault(int(e.EntityID), []).append(str(e.Name))
    has_region = "region" in s  # field enemies (Ordovis) have no fight trigger region
    claims = [(s["entity"], part_name)] + ([(s["region"], region_name)] if has_region else [])
    if s.get("spawn_region"):
        claims.append((s["spawn_region"], f"{port}_spawn"))
    for i, w in enumerate(s.get("walls", [])):
        claims += [(w["obj_entity"], f"{port}_wall{i}"), (w["sfx_entity"], f"{port}_wallsfx{i}")]
    for ent, own in claims:
        bad = [o for o in owners.get(ent, []) if o != own]
        if bad:
            raise CollisionError(f"EntityID {ent} already used by {bad}")

    if not any(str(m.Name) == s["chr_sib"] for m in msb.Models.Enemies):
        m = sf.MSB1.Model.Enemy()
        m.Name = s["chr_sib"]
        m.SibPath = rf"N:\FRPG\data\Model\chr\{s['chr_sib']}\sib\{s['chr_sib']}.sib"
        msb.Models.Enemies.Add(m)

    col = next((c for c in msb.Parts.Collisions if str(c.Name) == s["collision"]), None)
    if col is None:
        raise RuntimeError(f"collision {s['collision']} not in {in_path.name}")

    for e in [x for x in list(msb.Parts.Enemies) if str(x.Name) == part_name]:
        msb.Parts.Enemies.Remove(e)  # rebuilt below: the result does not depend on a previous run
    tmpl = next(e for e in msb.Parts.Enemies if str(e.ModelName) == s["template_chr"])
    e = tmpl.DeepCopy()
    e.Name = part_name
    e.ModelName = port
    e.EntityID = int(s["entity"])
    e.NPCParamID = int(s["npc"])
    e.ThinkParamID = int(s["npc"])
    e.TalkID = 0
    e.PlatoonID = 0
    e.CharaInitID = 0
    e.CollisionName = s.get("msb_park_collision", s["collision"])
    msb_pos = s.get("msb_park_pos", s["pos"])
    e.Position = Vector3(*[float(v) for v in msb_pos])
    e.Rotation = Vector3(0.0, float(s["rot_y"]), 0.0)
    e.Scale = Vector3(1.0, 1.0, 1.0)
    for i in range(len(e.DrawGroups)):
        e.DrawGroups[i] = 0
    for i in range(len(e.DispGroups)):
        e.DispGroups[i] = 0
    msb.Parts.Enemies.Add(e)

    for r in [x for x in list(msb.Regions.GetEntries()) if str(x.Name) == region_name]:
        msb.Regions.Regions.Remove(r)
    if has_region:
        reg = sf.MSB1.Region()
        reg.Name = region_name
        reg.EntityID = int(s["region"])
        reg.Position = Vector3(*[float(v) for v in s["trigger_pos"]])
        reg.Rotation = Vector3(0.0, 0.0, 0.0)
        sph = sf.MSB.Shape.Sphere()
        sph.Radius = float(s["region_radius"])
        reg.Shape = sph
        msb.Regions.Regions.Add(reg)

    if s.get("spawn_region"):
        spawn_name = f"{port}_spawn"
        for r in [x for x in list(msb.Regions.GetEntries()) if str(x.Name) == spawn_name]:
            msb.Regions.Regions.Remove(r)
        sreg = sf.MSB1.Region()
        sreg.Name = spawn_name
        sreg.EntityID = int(s["spawn_region"])
        sreg.Position = Vector3(*[float(v) for v in s["pos"]])
        sreg.Rotation = Vector3(0.0, float(s["rot_y"]), 0.0)
        sreg.Shape = sf.MSB.Shape.Point()
        msb.Regions.Regions.Add(sreg)

    # light walls (invisible thin collision object + the game's own boss-fog SFX), cloned from the map itself
    for i, w in enumerate(s.get("walls", [])):
        oname, sname = f"{port}_wall{i}", f"{port}_wallsfx{i}"
        for x in [q for q in list(msb.Parts.Objects) if str(q.Name) == oname]:
            msb.Parts.Objects.Remove(x)
        for x in [q for q in list(msb.Events.SFX) if str(q.Name) == sname]:
            msb.Events.SFX.Remove(x)
        for x in [q for q in list(msb.Regions.GetEntries()) if str(q.Name) == sname]:
            msb.Regions.Regions.Remove(x)
        tobj = next(o for o in msb.Parts.Objects if str(o.Name) == s["wall_template_obj"])
        tsfx = next(e for e in msb.Events.SFX if int(e.EntityID) == s["wall_template_sfx"])
        treg = next(r for r in msb.Regions.GetEntries() if str(r.Name) == str(tsfx.RegionName))
        o = tobj.DeepCopy()
        o.Name = oname
        o.EntityID = int(w["obj_entity"])
        o.CollisionName = s["collision"]
        o.Position = Vector3(*[float(v) for v in w["pos"]])
        o.Rotation = Vector3(0.0, float(w["rot_y"]), 0.0)
        msb.Parts.Objects.Add(o)
        r = treg.DeepCopy()
        r.Name = sname
        r.EntityID = -1
        r.Position = Vector3(*[float(v) for v in w["pos"]])
        r.Rotation = Vector3(0.0, float(w["rot_y"]), 0.0)
        msb.Regions.Regions.Add(r)
        ev = tsfx.DeepCopy()
        ev.Name = sname
        ev.EntityID = int(w["sfx_entity"])
        ev.RegionName = sname
        ev.PartName = s["collision"]
        msb.Events.SFX.Add(ev)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    tmp.write_bytes(bytes(msb.Write()))
    tmp.replace(out_path)

    chk = read_file(sf.MSB1, str(out_path))
    ks = [x for x in chk.Parts.Enemies if str(x.Name) == part_name]
    rs = [x for x in chk.Regions.GetEntries() if str(x.Name) == region_name]
    assert len(ks) == 1 and int(ks[0].EntityID) == s["entity"] and str(ks[0].CollisionName) == s.get("msb_park_collision", s["collision"])
    if has_region:
        assert len(rs) == 1 and int(rs[0].EntityID) == s["region"] and float(rs[0].Shape.Radius) == float(s["region_radius"])
    else:
        assert not rs
    if s.get("spawn_region"):
        srs = [x for x in chk.Regions.GetEntries() if str(x.Name) == f"{port}_spawn"]
        assert len(srs) == 1 and int(srs[0].EntityID) == int(s["spawn_region"])
    names = [str(p.Name) for p in chk.Parts.GetEntries()]
    assert len(names) == len(set(names)), "duplicate part names"
    for i, w in enumerate(s.get("walls", [])):
        wo = [x for x in chk.Parts.Objects if str(x.Name) == f"{port}_wall{i}"]
        we = [x for x in chk.Events.SFX if str(x.Name) == f"{port}_wallsfx{i}"]
        assert len(wo) == 1 and int(wo[0].EntityID) == w["obj_entity"] and str(wo[0].ModelName) == str(tobj.ModelName)
        assert len(we) == 1 and int(we[0].EntityID) == w["sfx_entity"] and int(we[0].EffectID) == int(tsfx.EffectID)
    return {"port": port, "map": s["map"], "walls": len(s.get("walls", [])), "enemies_total": len(chk.Parts.Enemies),
            "pos": [round(float(v), 2) for v in (ks[0].Position.X, ks[0].Position.Y, ks[0].Position.Z)],
            "rot_y": round(float(ks[0].Rotation.Y), 2), "collision": str(ks[0].CollisionName),
            "region_radius": float(rs[0].Shape.Radius) if has_region else None, "template": str(tmpl.Name),
            "move_points": [str(n) for n in ks[0].MovePointNames if str(n or "")]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", required=True, choices=sorted(PORTS))
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--sf-dir", type=Path, default=None)
    a = ap.parse_args()
    try:
        print(json.dumps(apply_msb(a.port, a.in_path.resolve(), a.out_path.resolve(),
                                   a.sf_dir.resolve() if a.sf_dir else None), indent=2))
    except CollisionError as e:
        print(f"ERROR (collision): {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
