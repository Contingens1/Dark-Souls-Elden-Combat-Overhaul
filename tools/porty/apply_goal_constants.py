"""Idempotent luabnd step: defines the GOAL_* constant of each ported boss script (fix 2026-12-07, DZIENNIK W-67/W-68).

The game defines every GOAL_* constant only in aiCommon.luabnd (goal_list.lua). The ported battle scripts start with
REGISTER_GOAL(GOAL_<Name>_Battle, ...) but their constant exists nowhere, so the call got nil at every map load, which
put the AI of the whole map into battle with far-away targets (giants and the mimic in Anor Londo, Sen's Fortress, Kiln).
This step recompiles the boss entry from its source with `GOAL_<Name>_Battle = <goal id>` as the first line.

Guard: the entry in --in must be the source compiled as is (same bytes, or the same decompiled code with other debug
info) or the fixed compile (already done);
anything else aborts with rc 2, so a changed source or a different bytecode is never replaced silently.

  python -B tools\\porty\\apply_goal_constants.py --in <luabnd> --out <luabnd> [--port c4720|c5800|c4050 ...]
Without --port every port whose script is in the luabnd is fixed.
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
from soulstruct.base.ai.lua import compile_lua, decompile_lua  # noqa: E402
from soulstruct.containers import Binder  # noqa: E402

# port -> boss battle script (entry name in the map luabnd) and its source
SCRIPTS = {
    "c3910": ("391000_battle.lua", REPO / r"tools\porty\c3910\391000_battle.lua"),
    "c3160": ("316000_battle.lua", REPO / PORTS["c3160"]["lua_src"]),
    "c5810": ("581000_battle.lua", REPO / PORTS["c5810"]["lua_src"]),
    "c4720": ("472000_battle.lua", REPO / PORTS["c4720"]["lua_src"]),
    "c5800": ("580000_battle.lua", REPO / PORTS["c5800"]["lua_src"]),
    "c4050": ("405000_battle.lua", REPO / r"gemini\c4050_port\scripts\405000_battle.lua"),
}
REG = re.compile(r"^\s*REGISTER_GOAL\(\s*(GOAL_[A-Za-z0-9_]+)\s*,", re.M)


class GuardError(RuntimeError):
    pass


def fixed_source(lua_name: str, src: str) -> tuple[str, str]:
    m = REG.search(src)
    if not m:
        raise GuardError(f"{lua_name}: no REGISTER_GOAL(GOAL_...) in the source")
    const, goal_id = m.group(1), int(lua_name.split("_")[0])
    if re.search(rf"^{re.escape(const)}\s*=\s*{goal_id}\b", src, re.M):
        return const, src  # the source defines it itself (porty-ai scripts)
    return const, f"{const} = {goal_id}\n" + src


def apply(in_path: Path, out_path: Path, ports: list[str], *, compiler=None) -> dict:
    compile_script = compiler or compile_lua
    bnd = Binder.from_path(in_path)
    by_name = {e.name.lower(): e for e in bnd.entries}
    report = {}
    for port in ports:
        lua_name, src_path = SCRIPTS[port]
        entry = by_name.get(lua_name)
        if entry is None:
            continue
        src = src_path.read_text(encoding="utf-8")
        const, fsrc = fixed_source(lua_name, src)
        plain, fixed = compile_script(src, lua_name, x64=True), compile_script(fsrc, lua_name, x64=True)
        cur = bytes(entry.data)
        if cur == fixed:
            report[port] = f"{const}: already defined"
        elif cur == plain or decompile_lua(cur, lua_name) == decompile_lua(plain, lua_name):
            # equal code with other debug info (e.g. compiled from the repo's earlier location) counts as the source
            how = "same bytes" if cur == plain else "same code, other debug info"
            entry.data = fixed
            report[port] = f"{const}: defined ({how}; {len(cur)} -> {len(fixed)} B)"
        else:
            raise GuardError(f"{lua_name} in {in_path.name} is neither {src_path.name} compiled nor its fixed compile")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    bnd.write(out_path)
    out_path.with_name(out_path.name + ".bak").unlink(missing_ok=True)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--port", action="append", choices=sorted(SCRIPTS))
    a = ap.parse_args()
    try:
        rep = apply(a.in_path.resolve(), a.out_path.resolve(), a.port or sorted(SCRIPTS))
    except GuardError as e:
        print(f"ERROR (guard): {e}", file=sys.stderr)
        return 2
    print(json.dumps({"luabnd": a.out_path.name, "fixed": rep}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
