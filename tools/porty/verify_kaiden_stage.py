"""Verify work/porty/stage/kaiden/files: round trip, only Kaiden's IDs changed vs the bases, idempotence, hygiene."""
from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from porty_common import PARAM_TABLES, REPO, ensure_soulstruct, load_soulsformats, open_param, read_binder, read_file, row_cells  # noqa: E402

STAGE = REPO / "work" / "porty" / "stage" / "kaiden" / "files"
POC = REPO / "gemini" / "c4050_port" / "poc_mod" / "files"
BOSS = REPO / "dist" / "mods" / "bossy_nightreign"
BASE_GP = BOSS / r"files_bosses_param\param\GameParam\GameParam.parambnd.dcx"
BASE_LUA = BOSS / r"files_c5370_p2\script\m18_00_00_00.luabnd.dcx"
BASE_MSB = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\map\MapStudio\m18_00_00_00.msb")
RANGES = {"NpcParam": (405000, 405000), "NpcThinkParam": (405000, 405000),
          "AtkParam_Npc": (405000, 405014), "BehaviorParam": (240500100, 240500200)}
EXPECT_ADDED = {"NpcParam": 1, "NpcThinkParam": 1, "AtkParam_Npc": 15, "BehaviorParam": 15}
fails: list[str] = []


def check(cond: bool, msg: str) -> None:
    print(("PASS " if cond else "FAIL ") + msg)
    if not cond:
        fails.append(msg)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def table_rows(sf, bnd, pname, dname):
    _, p = open_param(sf, bnd, pname, dname)
    return {int(r.ID): (str(r.Name), row_cells(r)) for r in p.Rows}


def check_gameparam(sf, stage_gp: Path) -> None:
    out, base, poc = (read_binder(sf.BND3, str(x)) for x in (stage_gp, BASE_GP, POC / r"param\GameParam\GameParam.parambnd.dcx"))
    names_out = sorted(str(f.Name) for f in out.Files)
    check(names_out == sorted(str(f.Name) for f in base.Files), "GameParam: same file list as base")
    for pname, dname in PARAM_TABLES:
        o, b, c = (table_rows(sf, x, pname, dname) for x in (out, base, poc))
        lo, hi = RANGES[pname]
        added = sorted(set(o) - set(b))
        check(not (set(b) - set(o)), f"{pname}: no rows removed")
        check(added == sorted(i for i in c if lo <= i <= hi), f"{pname}: added IDs == Kaiden IDs ({len(added)})")
        check(len(added) == EXPECT_ADDED[pname] and all(lo <= i <= hi for i in added), f"{pname}: {len(added)} added, all in {lo}..{hi}")
        check(all(o[i] == b[i] for i in b), f"{pname}: all {len(b)} base rows identical")
        check(all(o[i] == c[i] for i in added), f"{pname}: added rows identical to poc rows")
        print(f"   {pname}: base {len(b)} -> out {len(o)}")
    # all other tables byte-identical
    bmap = {str(f.Name): bytes(f.Bytes.ToArray()) for f in base.Files}
    changed = [str(f.Name) for f in out.Files if bytes(f.Bytes.ToArray()) != bmap[str(f.Name)]]
    print("   binder files with changed bytes:", [c.split("\\")[-1] for c in changed])
    check(sorted(c.split("\\")[-1].lower() for c in changed) == sorted(f"{p.lower()}.param" for p, _ in PARAM_TABLES),
          "GameParam: only the 4 Kaiden tables changed byte-wise")


def check_luabnd(stage_lua: Path) -> None:
    ensure_soulstruct()
    from soulstruct.base.ai import LuaBND
    from soulstruct.base.ai.luagnl import LuaGNL
    from soulstruct.base.ai.luainfo import LuaInfo
    from soulstruct.containers import Binder
    out, base, poc = (Binder.from_path(x) for x in (stage_lua, BASE_LUA, POC / r"script\m18_00_00_00.luabnd.dcx"))
    be = {int(e.entry_id): bytes(e.data) for e in base.entries}
    oe = {int(e.entry_id): bytes(e.data) for e in out.entries}
    new_ids = sorted(set(oe) - set(be))
    check(new_ids == [1083], f"luabnd: only new entry id {new_ids}")
    check(all(oe[i] == be[i] for i in be if i not in (1000000, 1000001)), "luabnd: all other base entries byte-identical")
    pe = next(e for e in poc.entries if e.name.lower() == "405000_battle.lua")
    check(oe[1083] == bytes(pe.data), "luabnd: 405000_battle.lua == poc bytecode")
    g_out = out.find_entry_by_id(1000000).to_binary_file(LuaGNL).names
    g_base = base.find_entry_by_id(1000000).to_binary_file(LuaGNL).names
    check(g_out[:len(g_base)] == g_base and len(g_out) - len(g_base) == 14, f"luabnd: LuaGNL base {len(g_base)} + 14")
    i_out = out.find_entry_by_id(1000001).to_binary_file(LuaInfo).goals
    i_base = base.find_entry_by_id(1000001).to_binary_file(LuaInfo).goals
    check(len(i_out) == len(i_base) + 1, f"luabnd: LuaInfo goals {len(i_base)} -> {len(i_out)}")
    rt = LuaBND.from_path(stage_lua)
    from soulstruct.base.ai.lua_scripts import GoalType
    g = rt.get_goal(405000, GoalType.Battle)
    check(g.goal_name == "Kaiden405000Battle" and g.script_name == "405000_battle.lua", "luabnd: LuaBND reads goal 405000")


def sig(e) -> tuple:
    f = lambda v: (round(float(v.X), 3), round(float(v.Y), 3), round(float(v.Z), 3))  # noqa: E731
    return (str(e.ModelName), f(e.Position), f(e.Rotation), int(e.EntityID), int(e.NPCParamID), int(e.ThinkParamID),
            str(e.CollisionName), int(e.PlatoonID), int(e.LightID))


def check_msb(sf, stage_msb: Path) -> None:
    out, base, poc = (read_file(sf.MSB1, str(x)) for x in (stage_msb, BASE_MSB, POC / r"map\MapStudio\m18_00_00_00.msb"))
    check(sorted(str(m.Name) for m in out.Models.Enemies) == sorted([str(m.Name) for m in base.Models.Enemies] + ["c4050"]), "msb: models == base + c4050")
    check(len(out.Parts.Collisions) == len(base.Parts.Collisions) and len(out.Regions.GetEntries()) == len(base.Regions.GetEntries())
          and len(out.Events.GetEntries()) == len(base.Events.GetEntries()), "msb: collisions/regions/events counts unchanged")
    be = {str(e.Name): sig(e) for e in base.Parts.Enemies}
    oe = {str(e.Name): sig(e) for e in out.Parts.Enemies}
    diff = sorted(n for n in oe if n not in be or oe[n] != be[n])
    check(diff == ["c2790_0005", "c4050_0000"], f"msb: enemies changed vs vanilla: {diff}")
    check(not (set(be) - set(oe)), "msb: no enemy removed")
    pe = {str(e.Name): sig(e) for e in poc.Parts.Enemies}
    check(oe["c4050_0000"] == pe["c4050_0000"] and oe["c2790_0005"] == pe["c2790_0005"], "msb: Kaiden + c2790_0005 identical to poc")
    k = next(e for e in out.Parts.Enemies if str(e.Name) == "c4050_0000")
    check(sig(k)[1] == (425.0, -116.6, 165.0) and sig(k)[3] == 1800250, "msb: c4050_0000 pos [425.0,-116.6,165.0], EntityID 1800250")
    ensure_soulstruct()
    from soulstruct.darksouls1r.maps import MSB
    ss = MSB.from_path(stage_msb)
    check(ss.characters["c4050_0000"].model.name == "c4050", "msb: soulstruct read-only readback ok")


def idempotence(stage: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for script, rel in (("apply_kaiden_gameparam.py", r"param\GameParam\GameParam.parambnd.dcx"),
                            ("apply_kaiden_luabnd.py", r"script\m18_00_00_00.luabnd.dcx"),
                            ("apply_kaiden_msb.py", r"map\MapStudio\m18_00_00_00.msb")):
            out2 = td / Path(rel).name
            r = subprocess.run([sys.executable, "-B", str(HERE / script), "--in", str(stage / rel), "--out", str(out2)],
                               capture_output=True, text=True)
            check(r.returncode == 0, f"idempotence: {script} on its own output rc={r.returncode}")
            check(out2.exists() and sha(out2) == sha(stage / rel), f"idempotence: {Path(rel).name} bytes pass1 == pass2 ({sha(stage / rel)})")
        # collision test: same GameParam with a changed Kaiden row must abort
        r = subprocess.run([sys.executable, "-B", str(HERE / "apply_kaiden_msb.py"), "--in", str(stage / r"map\MapStudio\m18_00_00_00.msb"),
                            "--out", str(td / "x.msb"), "--pos", "1", "2", "3"], capture_output=True, text=True)
        check(r.returncode == 0, "msb: --pos on existing Kaiden just moves him (no error)")


def hygiene(stage: Path) -> None:
    junk = [p for p in stage.parent.rglob("*") if p.is_file() and p.suffix.lower() in (".bak", ".log", ".tmp", ".pyc")]
    check(not junk, f"hygiene: no .bak/.log/.tmp/.pyc under stage ({len(junk)})")
    check(not list((HERE).rglob("__pycache__")), "hygiene: no __pycache__ in tools/porty")


def main() -> int:
    sf = load_soulsformats()
    for f in ("param/GameParam/GameParam.parambnd.dcx", "script/m18_00_00_00.luabnd.dcx", "map/MapStudio/m18_00_00_00.msb",
              "chr/c4050.chrbnd.dcx", "chr/c4050.anibnd.dcx"):
        check((STAGE / f).is_file(), f"stage has {f} ({(STAGE / f).stat().st_size} B)")
    for n in ("c4050.chrbnd.dcx", "c4050.anibnd.dcx"):
        check(sha(STAGE / "chr" / n) == sha(POC / "chr" / n), f"{n} identical to poc")
    check_gameparam(sf, STAGE / r"param\GameParam\GameParam.parambnd.dcx")
    check_luabnd(STAGE / r"script\m18_00_00_00.luabnd.dcx")
    check_msb(sf, STAGE / r"map\MapStudio\m18_00_00_00.msb")
    idempotence(STAGE)
    hygiene(STAGE)
    print("\nALL_CHECKS_PASSED" if not fails else f"\nFAILED: {len(fails)}")
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
