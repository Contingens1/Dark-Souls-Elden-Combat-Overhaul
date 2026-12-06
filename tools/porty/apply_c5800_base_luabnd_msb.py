"""Idempotent c5800 (Devonia) base for m18_00_00_00: lua entry + goal + LuaGNL symbols (luabnd) or enemy (msb).

c5800 has no apply script for these (c5800_vfx_poc\\scripts\\apply_luabnd_ai.py only copies the file), so the chain
copies them from the finished gemini\\c5800_port poc. Collisions (same ID/name, different content) exit with 2.

  luabnd:  --kind luabnd --in X --out Y --src <c5800_port luabnd> --vanilla <vanilla luabnd>
  msb:     --kind msb    --in X --out Y --src <c5800_port msb> [--pos X Y Z]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import ensure_soulstruct, load_soulsformats, read_file  # noqa: E402

LUA_NAME, GOAL_ID = "580000_battle.lua", 580000
ENEMY, ENTITY_ID = "c5800_0000", 1800260


def fail(msg: str) -> None:
    print(f"ERROR (collision): {msg}", file=sys.stderr)
    raise SystemExit(2)


def do_luabnd(a) -> dict:
    ensure_soulstruct()
    from soulstruct.base.ai.lua_scripts import GoalType
    from soulstruct.base.ai.luagnl import LuaGNL
    from soulstruct.base.ai.luainfo import LuaInfo
    from soulstruct.containers import Binder, BinderEntry

    src, van, bnd = (Binder.from_path(p) for p in (a.src, a.vanilla, a.in_path))
    se = next(e for e in src.entries if e.name.lower() == LUA_NAME)
    names = lambda b: b.find_entry_by_id(1000000).to_binary_file(LuaGNL).names  # noqa: E731
    syms = [n for n in names(src) if n not in set(names(van))]
    sg = [g for g in src.find_entry_by_id(1000001).to_binary_file(LuaInfo).goals if int(g.goal_id) == GOAL_ID][0]
    ex = next((e for e in bnd.entries if e.name.lower() == LUA_NAME), None)
    if ex is not None:
        if bytes(ex.data) != bytes(se.data):
            fail(f"{LUA_NAME} already present with different bytecode (c5800 vfx test AI?)")
    else:
        used = {int(e.entry_id) for e in bnd.entries}
        eid = int(se.entry_id) if int(se.entry_id) not in used else max(i for i in used if i < 1000000) + 1
        bnd.add_entry(BinderEntry(data=bytes(se.data), entry_id=eid, path=se.path, flags=se.flags))
    ge = bnd.find_entry_by_id(1000000)
    gnl = ge.to_binary_file(LuaGNL)
    new = [s for s in syms if s not in set(gnl.names)]
    gnl.names.extend(new)
    ge.set_from_binary_file(gnl)
    ie = bnd.find_entry_by_id(1000001)
    info = ie.to_binary_file(LuaInfo)
    have = [g for g in info.goals if int(g.goal_id) == GOAL_ID and g.goal_type == GoalType.Battle]
    if have and have[0].goal_name != sg.goal_name:
        fail(f"LuaInfo goal {GOAL_ID} exists as {have[0].goal_name!r}")
    if not have:
        info.goals.append(type(sg)(goal_id=GOAL_ID, goal_name=sg.goal_name, goal_type=GoalType.Battle))
    ie.set_from_binary_file(info)
    bnd.entries = sorted(bnd.entries, key=lambda e: e.entry_id)
    a.out_path.parent.mkdir(parents=True, exist_ok=True)
    bnd.write(a.out_path)
    a.out_path.with_name(a.out_path.name + ".bak").unlink(missing_ok=True)
    return {"gnl_added": len(new), "goal_present": True, "entries_total": len(bnd.entries)}


def do_msb(a) -> dict:
    sf = load_soulsformats()
    from System.Numerics import Vector3  # type: ignore
    src, msb = read_file(sf.MSB1, str(a.src)), read_file(sf.MSB1, str(a.in_path))
    se = next(e for e in src.Parts.Enemies if str(e.Name) == ENEMY)
    if not any(str(m.Name) == "c5800" for m in msb.Models.Enemies):
        m = sf.MSB1.Model.Enemy()
        m.Name = "c5800"
        m.SibPath = r"N:\FRPG\data\Model\chr\c5800\sib\c5800.sib"
        msb.Models.Enemies.Add(m)
    clash = [str(e.Name) for p in (msb.Parts.GetEntries(), msb.Regions.GetEntries(), msb.Events.GetEntries())
             for e in p if int(e.EntityID) == ENTITY_ID and str(e.Name) != ENEMY]
    if clash:
        fail(f"EntityID {ENTITY_ID} used by {clash}")
    cur = next((e for e in msb.Parts.Enemies if str(e.Name) == ENEMY), None)
    if cur is None:
        cur = se.DeepCopy()
        msb.Parts.Enemies.Add(cur)
    if a.pos:
        cur.Position = Vector3(*[float(x) for x in a.pos])
    a.out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out_path.with_name(a.out_path.name + ".tmp")
    tmp.write_bytes(bytes(msb.Write()))
    tmp.replace(a.out_path)
    chk = read_file(sf.MSB1, str(a.out_path))
    k = next(e for e in chk.Parts.Enemies if str(e.Name) == ENEMY)
    return {"enemy": ENEMY, "entity_id": int(k.EntityID), "pos": [round(float(k.Position.X), 3), round(float(k.Position.Y), 3), round(float(k.Position.Z), 3)]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kind", choices=("luabnd", "msb"), required=True)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--vanilla", type=Path)
    ap.add_argument("--pos", type=float, nargs=3)
    a = ap.parse_args()
    print(json.dumps(do_luabnd(a) if a.kind == "luabnd" else do_msb(a), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
