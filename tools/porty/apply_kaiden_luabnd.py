"""Idempotent m18_00_00_00.luabnd apply script for c4050 (Kaiden Sellsword).

Takes the compiled 405000_battle.lua entry, the LuaInfo goal (405000 / Kaiden405000Battle, battle) and the 14 LuaGNL
symbols from the finished gemini poc luabnd (--src) and adds them to ANY base luabnd (--in).
Re-running on its own output changes nothing. A different 405000_battle.lua already in the base, or a different
goal 405000 in LuaInfo, aborts with an error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, ensure_soulstruct  # noqa: E402

ensure_soulstruct()
from soulstruct.base.ai.lua_scripts import GoalType, LuaGoalScript  # noqa: E402
from soulstruct.base.ai.luagnl import LuaGNL  # noqa: E402
from soulstruct.base.ai.luainfo import LuaInfo  # noqa: E402
from soulstruct.containers import Binder, BinderEntry  # noqa: E402

DEFAULT_SRC = REPO / r"gemini\c4050_port\poc_mod\files\script\m18_00_00_00.luabnd.dcx"
LUA_NAME = "405000_battle.lua"
GOAL_ID = 405000
GOAL_NAME = "Kaiden405000Battle"
PREFERRED_ENTRY_ID = 1083
GNL_SYMBOLS = (
    "GOAL_Kaiden405000_Battle", "Kaiden405000Battle_Activate", "Kaiden405000Battle_Update",
    "Kaiden405000Battle_Terminate", "Kaiden405000Battle_Interupt",
    *(f"Kaiden405000_Act0{i}" for i in range(1, 9)), "Kaiden405000_ActAfter_AdjustSpace",
)


class CollisionError(RuntimeError):
    pass


def apply_luabnd(in_path: Path, out_path: Path, src_path: Path = DEFAULT_SRC) -> dict:
    src = Binder.from_path(src_path)
    src_entry = next(e for e in src.entries if e.name.lower() == LUA_NAME)
    src_gnl = src.find_entry_by_id(1000000).to_binary_file(LuaGNL).names
    missing = [s for s in GNL_SYMBOLS if s not in src_gnl]
    if missing:
        raise RuntimeError(f"source luabnd lacks LuaGNL symbols {missing}")

    bnd = Binder.from_path(in_path)
    existing = next((e for e in bnd.entries if e.name.lower() == LUA_NAME), None)
    if existing is not None:
        if bytes(existing.data) != bytes(src_entry.data):
            raise CollisionError(f"{LUA_NAME} already in base with different bytecode")
        entry_id, entry_added = int(existing.entry_id), False
    else:
        used = {int(e.entry_id) for e in bnd.entries}
        entry_id = PREFERRED_ENTRY_ID if PREFERRED_ENTRY_ID not in used else max(i for i in used if i < 1000000) + 1
        bnd.add_entry(BinderEntry(data=bytes(src_entry.data), entry_id=entry_id, path=src_entry.path, flags=src_entry.flags))
        entry_added = True

    gnl_entry = bnd.find_entry_by_id(1000000)
    gnl = gnl_entry.to_binary_file(LuaGNL)
    have = set(gnl.names)
    new_syms = [s for s in GNL_SYMBOLS if s not in have]
    gnl.names.extend(new_syms)
    gnl_entry.set_from_binary_file(gnl)

    info_entry = bnd.find_entry_by_id(1000001)
    info = info_entry.to_binary_file(LuaInfo)
    same_id = [g for g in info.goals if int(g.goal_id) == GOAL_ID and g.goal_type == GoalType.Battle]
    goal_added = False
    if same_id:
        if same_id[0].goal_name != GOAL_NAME:
            raise CollisionError(f"LuaInfo goal {GOAL_ID} exists as {same_id[0].goal_name!r}")
    else:
        info.goals.append(LuaGoalScript(goal_id=GOAL_ID, goal_name=GOAL_NAME, goal_type=GoalType.Battle))
        goal_added = True
    info_entry.set_from_binary_file(info)

    bnd.entries = sorted(bnd.entries, key=lambda e: e.entry_id)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bnd.write(out_path)
    out_path.with_name(out_path.name + ".bak").unlink(missing_ok=True)
    return {"in": str(in_path), "out": str(out_path), "src": str(src_path), "entry_id": entry_id,
            "entry_added": entry_added, "gnl_added": len(new_syms), "goal_added": goal_added,
            "entries_total": len(bnd.entries)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC, help="finished luabnd with 405000_battle.lua")
    a = ap.parse_args()
    try:
        print(json.dumps(apply_luabnd(a.in_path, a.out_path, a.src), indent=2))
    except CollisionError as e:
        print(f"ERROR (collision): {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
