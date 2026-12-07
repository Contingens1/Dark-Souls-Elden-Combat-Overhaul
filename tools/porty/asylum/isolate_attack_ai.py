"""Replace the Asylum battle AI with one repeatable attack for local tests."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from apply_stage import LUA_NAME, battle_entry, compile_lua, fixed_source, lua_entries
from soulstruct.containers import Binder

APPROACH = {3002: 6.6, 3003: 6.4, 3008: 0}
ACTIVATE = "MiniGreaterDemon223200Battle_Activate"
INTERRUPT = "MiniGreaterDemon223200Battle_Interupt"


def isolated_source(source: str, attack: int) -> str:
    attack_goal = (
        f"GOAL_COMMON_AttackTunableSpin, 10, {attack}, TARGET_ENE_0, DIST_Middle, 0, -1"
        if attack == 3008 else f"GOAL_COMMON_Attack, 10, {attack}, TARGET_ENE_0, DIST_Middle, 0"
    )
    distance = APPROACH[attack]
    registration = source.splitlines()[:2]
    if not registration[1].startswith("REGISTER_GOAL("):
        raise ValueError("Unexpected battle goal registration")
    return "\n".join(registration) + f"""
REGISTER_GOAL_NO_UPDATE(GOAL_MiniGreaterDemon223200_Battle, 1)
function {ACTIVATE}(ai, goal)
    Approach_Act(ai, goal, {distance}, {distance + 6}, 0)
    goal:AddSubGoal({attack_goal})
end

function MiniGreaterDemon223200Battle_Update(ai, goal)
    return GOAL_RESULT_Continue
end

function MiniGreaterDemon223200Battle_Terminate(ai, goal)
end

function {INTERRUPT}(ai, goal)
    return false
end

return
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lua-source", type=Path, required=True)
    parser.add_argument("--attack", type=int, choices=sorted(APPROACH), required=True)
    args = parser.parse_args()
    base, out = args.base.resolve(), args.out.resolve()
    if base == out:
        parser.error("--out must be separate from --in")
    binder = Binder.from_path(base)
    entry = battle_entry(binder)
    _, fixed = fixed_source(LUA_NAME, args.lua_source.read_text(encoding="utf-8"))
    try:
        isolated = isolated_source(fixed, args.attack)
    except ValueError as exc:
        parser.error(str(exc))
    expected = compile_lua(isolated, LUA_NAME, x64=True)
    original = base.read_bytes()
    if bytes(entry.data) == expected:
        data = original
    else:
        if bytes(entry.data) != compile_lua(fixed, LUA_NAME, x64=True):
            parser.error("Expected the stage-one AI or its output for the selected attack")
        entry.data = expected
        data = None
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / out.name
        if data is None:
            binder.write(staged)
        else:
            staged.write_bytes(data)
        if lua_entries(Binder.from_path(staged)) != lua_entries(binder):
            raise RuntimeError("Written map binder differs from the intended AI patch")
        staged.replace(out)
    print(f"Asylum test attack {args.attack}: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
