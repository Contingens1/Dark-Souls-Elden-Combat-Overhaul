"""Idempotent luabnd step: adds the compiled boss goal of a port (c4720 / c5800) to the luabnd of ITS map (m15_01 / m15_00).

Takes the lua entry, the LuaInfo goal and the LuaGNL symbols that contain the goal id from the finished luabnd of the
port (m18 poc, `luabnd_src` in porty_m15.py) and adds them to any base luabnd (--in). Re-running on its own output
changes nothing. A different bytecode or goal already in the base aborts (rc 2). Prints the LuaGNL symbols the port's
script set has that the base lacks and that are not any goal's (shared-library names: must stay empty or the
script may call something the target map does not define).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, ensure_soulstruct  # noqa: E402
from porty_m15 import PORTS  # noqa: E402

ensure_soulstruct()
from soulstruct.base.ai.lua_scripts import GoalType, LuaGoalScript  # noqa: E402
from soulstruct.base.ai.luagnl import LuaGNL  # noqa: E402
from soulstruct.base.ai.luainfo import LuaInfo  # noqa: E402
from soulstruct.containers import Binder, BinderEntry  # noqa: E402


class CollisionError(RuntimeError):
    pass


def apply_luabnd(port: str, in_path: Path, out_path: Path) -> dict:
    s = PORTS[port]
    src = Binder.from_path(REPO / s["luabnd_src"])
    src_entry = next(e for e in src.entries if e.name.lower() == s["lua"])
    src_gnl = src.find_entry_by_id(1000000).to_binary_file(LuaGNL).names
    syms = [n for n in src_gnl if str(s["goal_id"]) in n]
    if not syms:
        raise RuntimeError("no LuaGNL symbols with the goal id in the source luabnd")

    bnd = Binder.from_path(in_path)
    existing = next((e for e in bnd.entries if e.name.lower() == s["lua"]), None)
    if existing is not None:
        if bytes(existing.data) != bytes(src_entry.data):
            raise CollisionError(f"{s['lua']} already in base with different bytecode")
        entry_id, entry_added = int(existing.entry_id), False
    else:
        used = {int(e.entry_id) for e in bnd.entries}
        entry_id = max(i for i in used if i < 1000000) + 1
        bnd.add_entry(BinderEntry(data=bytes(src_entry.data), entry_id=entry_id, path=src_entry.path, flags=src_entry.flags))
        entry_added = True

    gnl_entry = bnd.find_entry_by_id(1000000)
    gnl = gnl_entry.to_binary_file(LuaGNL)
    have = set(gnl.names)
    new_syms = [n for n in syms if n not in have]
    gnl.names.extend(new_syms)
    gnl_entry.set_from_binary_file(gnl)
    foreign = [n for n in src_gnl if n not in have and n not in syms and not re.search(r"\d{4}", n)]  # other ports' goals carry their numeric id

    info_entry = bnd.find_entry_by_id(1000001)
    info = info_entry.to_binary_file(LuaInfo)
    same = [g for g in info.goals if int(g.goal_id) == s["goal_id"] and g.goal_type == GoalType.Battle]
    goal_added = False
    if same:
        if same[0].goal_name != s["goal_name"]:
            raise CollisionError(f"LuaInfo goal {s['goal_id']} exists as {same[0].goal_name!r}")
    else:
        info.goals.append(LuaGoalScript(goal_id=s["goal_id"], goal_name=s["goal_name"], goal_type=GoalType.Battle))
        goal_added = True
    info_entry.set_from_binary_file(info)

    bnd.entries = sorted(bnd.entries, key=lambda e: e.entry_id)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bnd.write(out_path)
    out_path.with_name(out_path.name + ".bak").unlink(missing_ok=True)
    return {"port": port, "entry_id": entry_id, "entry_added": entry_added, "gnl_added": len(new_syms),
            "goal_added": goal_added, "entries_total": len(bnd.entries),
            "gnl_symbols_of_source_missing_in_base_and_not_the_goal": len(foreign), "examples": foreign[:6]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--port", required=True, choices=sorted(PORTS))
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    a = ap.parse_args()
    try:
        print(json.dumps(apply_luabnd(a.port, a.in_path.resolve(), a.out_path.resolve()), indent=2))
    except CollisionError as e:
        print(f"ERROR (collision): {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
