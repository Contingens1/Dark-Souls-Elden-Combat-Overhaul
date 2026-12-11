"""Idempotent luabnd step: compiles a ported boss Lua 5.0 battle script directly from a .lua source file
and inserts/updates it in the map's luabnd (m15_01 / m15_00).

Guarantees the `GOAL_<Name>_Battle = <goal_id>` constant is defined at the top of the compiled source
(DZIENNIK W-67/W-68), updates LuaInfo and LuaGNL symbols derived from the source, and leaves every other
entry in the luabnd byte-identical. Re-running on its own output produces the exact same bytes.

  python -B tools\\porty\\apply_portai.py --port c4720 --lua <path\\472000_battle.lua> --in <vanilla m15_01 luabnd> --out <luabnd>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import ensure_soulstruct  # noqa: E402
from porty_m15 import PORTS  # noqa: E402

ensure_soulstruct()
from soulstruct.base.ai.lua import compile_lua  # noqa: E402
from soulstruct.base.ai.lua_scripts import GoalType, LuaGoalScript  # noqa: E402
from soulstruct.base.ai.luagnl import LuaGNL  # noqa: E402
from soulstruct.base.ai.luainfo import LuaInfo  # noqa: E402
from soulstruct.containers import Binder, BinderEntry  # noqa: E402

REG_GOAL = re.compile(r"^\s*REGISTER_GOAL\(\s*(GOAL_[A-Za-z0-9_]+)\s*,", re.M)
GLOBAL_FN = re.compile(r"^\s*function\s+([A-Za-z0-9_]+)\s*\(", re.M)


class CollisionError(RuntimeError):
    pass


def ensure_goal_constant(lua_name: str, src: str, goal_id: int) -> tuple[str, str]:
    m = REG_GOAL.search(src)
    if not m:
        raise RuntimeError(f"{lua_name}: no REGISTER_GOAL(GOAL_...) found in source")
    const = m.group(1)
    if re.search(rf"^\s*{re.escape(const)}\s*=\s*{goal_id}\b", src, re.M):
        return const, src
    return const, f"{const} = {goal_id}\n" + src


def extract_gnl_symbols(src: str, goal_const: str, goal_id: int) -> list[str]:
    syms = [goal_const]
    gid_str = str(goal_id)
    for fn in GLOBAL_FN.findall(src):
        if gid_str in fn and fn not in syms:
            syms.append(fn)
    return sorted(syms)


def apply_port_ai(port: str, lua_path: Path, in_path: Path, out_path: Path) -> dict:
    s = PORTS[port]
    lua_name = s["lua"]
    goal_id = int(s["goal_id"])
    goal_name = s["goal_name"]

    raw_src = lua_path.read_text(encoding="utf-8")
    goal_const, fixed_src = ensure_goal_constant(lua_name, raw_src, goal_id)
    bytecode = compile_lua(fixed_src, lua_name, x64=True)
    syms = extract_gnl_symbols(fixed_src, goal_const, goal_id)

    bnd = Binder.from_path(in_path)
    existing = next((e for e in bnd.entries if e.name.lower() == lua_name), None)
    if existing is not None:
        entry_id = int(existing.entry_id)
        entry_updated = bytes(existing.data) != bytecode
        existing.data = bytecode
        entry_added = False
    else:
        used = {int(e.entry_id) for e in bnd.entries}
        entry_id = max(i for i in used if i < 1000000) + 1
        # Standard DS1R luabnd path convention (matching vanilla entries in the same binder)
        sample_path = next((e.path for e in bnd.entries if e.name.lower().endswith("_battle.lua")), "")
        if "\\" in sample_path:
            entry_path = sample_path.rsplit("\\", 1)[0] + "\\" + lua_name
        else:
            entry_path = rf"N:\FRPG\data\INTERROOT_x64\script\ai\out\bin\{lua_name}"
        sample_flags = next((e.flags for e in bnd.entries if e.name.lower().endswith("_battle.lua")), 0x40)
        bnd.add_entry(BinderEntry(data=bytecode, entry_id=entry_id, path=entry_path, flags=sample_flags))
        entry_added = True
        entry_updated = True

    gnl_entry = bnd.find_entry_by_id(1000000)
    gnl = gnl_entry.to_binary_file(LuaGNL)
    have = set(gnl.names)
    new_syms = [n for n in syms if n not in have]
    if new_syms:
        gnl.names.extend(new_syms)
        gnl_entry.set_from_binary_file(gnl)

    info_entry = bnd.find_entry_by_id(1000001)
    info = info_entry.to_binary_file(LuaInfo)
    same = [g for g in info.goals if int(g.goal_id) == goal_id and g.goal_type == GoalType.Battle]
    goal_added = False
    if same:
        if same[0].goal_name != goal_name:
            raise CollisionError(f"LuaInfo goal {goal_id} exists as {same[0].goal_name!r}")
    else:
        info.goals.append(LuaGoalScript(goal_id=goal_id, goal_name=goal_name, goal_type=GoalType.Battle))
        info_entry.set_from_binary_file(info)
        goal_added = True

    bnd.entries = sorted(bnd.entries, key=lambda e: e.entry_id)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bnd.write(out_path)
    out_path.with_name(out_path.name + ".bak").unlink(missing_ok=True)
    return {
        "port": port,
        "lua": lua_name,
        "goal_const": goal_const,
        "bytecode_bytes": len(bytecode),
        "entry_id": entry_id,
        "entry_added": entry_added,
        "entry_updated": entry_updated,
        "gnl_symbols_total": len(syms),
        "gnl_added": len(new_syms),
        "goal_added": goal_added,
        "entries_total": len(bnd.entries),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", required=True, choices=sorted(PORTS))
    ap.add_argument("--lua", type=Path, required=True, help="Path to the Lua 5.0 battle script source")
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    a = ap.parse_args()
    try:
        print(json.dumps(apply_port_ai(a.port, a.lua.resolve(), a.in_path.resolve(), a.out_path.resolve()), indent=2))
    except CollisionError as e:
        print(f"ERROR (collision): {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
