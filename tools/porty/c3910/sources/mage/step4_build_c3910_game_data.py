"""Step 4 (System Python): Build Stage 1 game data for c3910 (Fire Prelate):
- poc_mod/files/param/GameParam/GameParam.parambnd.dcx (SoulsFormats.PARAM)
  * NpcParam 391000 (normalChangeTexChrId=-1, itemLotId_1=-1, turnVellocity=90)
  * NpcThinkParam 391000 (battleGoalID=391000)
  * AtkParam_Npc 391000..391002 (hammer hitboxes on L_Hammer dummies 12-13, 10-11, hands 1-2)
  * BehaviorParam 239100100..239100102
- poc_mod/files/script/m18_00_00_00.luabnd.dcx (Lua 5.0 x64 via soulstruct, preserving all existing map scripts)
- poc_mod/files/map/MapStudio/m18_00_00_00.msb (EXCLUSIVELY via SoulsFormats.MSB1 — NEVER soulstruct.MSB.write()!)
- poc_mod/config_c3910.toml (Mod Engine 2 test config)
"""
from __future__ import annotations

import json
import math
import ntpath
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

SCRIPTS_DIR = Path(__file__).resolve().parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import c3910_config as cfg  # noqa: E402

for p in (str(cfg.TOOLS_DIR), str(cfg.SOULSTRUCT_SRC)):
    if p not in sys.path:
        sys.path.insert(0, p)


def _set_param_value(cell, value) -> None:
    import System
    t = str(cell.Def.DisplayType).lower()
    conv = {
        "s8": System.SByte, "u8": System.Byte,
        "s16": System.Int16, "u16": System.UInt16,
        "s32": System.Int32, "u32": System.UInt32,
        "f32": System.Single, "b32": System.Int32,
    }
    cell.Value = conv[t](value)


def _edit_param_row(row, values: dict[str, Any]) -> None:
    cells = {str(c.Def.InternalName): c for c in row.Cells}
    for k, v in values.items():
        if k not in cells:
            raise KeyError(f"row {int(row.ID)}: missing field {k}")
        _set_param_value(cells[k], v)


def _clone_param_row(sf, param, src_id: int, new_id: int, name: str):
    src = next(r for r in param.Rows if int(r.ID) == src_id)
    for r in list(param.Rows):
        if int(r.ID) == new_id:
            param.Rows.Remove(r)
    row = sf.PARAM.Row(src)
    row.ID = new_id
    row.Name = name
    pos = next((i for i, r in enumerate(param.Rows) if int(r.ID) > new_id), param.Rows.Count)
    param.Rows.Insert(pos, row)
    return row


def build_gameparam() -> dict:
    from sfbridge import load_soulsformats, read_binder, read_file, to_memory

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(cfg.SRC_GAMEPARAM))
    files = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}

    def open_param(pname: str, dname: str):
        f = files[f"{pname.lower()}.param"]
        p = read_file(sf.PARAM, f.Bytes)
        p.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(cfg.DS1_PARAM_DEFS / f"{dname}.xml"), False))
        return f, p

    # 1. NpcParam 391000
    f_npc, npc = open_param("NpcParam", "NpcParam")
    r_npc = _clone_param_row(sf, npc, 279050, cfg.NPC_PARAM_ID, f"{cfg.CHR_ID}_{cfg.DISPLAY_NAME}")
    _edit_param_row(r_npc, {
        "behaviorVariationId": cfg.BEHAVIOR_VAR_ID,
        "normalChangeTexChrId": -1,
        "itemLotId_1": -1,
        "turnVellocity": 90,
        "hp": 900,
        "superArmorDurability": 120,
        "hitHeight": 2.9,
        "hitRadius": 0.9,
        "weight": 200,
        "getSoul": 5000,
    })
    f_npc.Bytes = to_memory(npc.Write())

    # 2. NpcThinkParam 391000
    f_thk, thk = open_param("NpcThinkParam", "NpcThinkParam")
    r_thk = _clone_param_row(sf, thk, 279000, cfg.THINK_PARAM_ID, f"{cfg.CHR_ID}_{cfg.DISPLAY_NAME}")
    _edit_param_row(r_thk, {
        "logicId": 10000,
        "battleGoalID": cfg.GOAL_ID,
        "nearDist": 3.5,
        "midDist": 7.0,
        "farDist": 14.0,
        "outDist": 25.0,
        "eye_dist": 25,
        "ear_dist": 18,
    })
    f_thk.Bytes = to_memory(thk.Write())

    # 3. AtkParam_Npc + BehaviorParam (hammer hitboxes on L_Hammer dummies 12-13 head, 10-11 shaft, 1-2 hands)
    f_atk, atk = open_param("AtkParam_Npc", "AtkParam")
    f_beh, beh = open_param("BehaviorParam", "BehaviorParam")
    beh_base = 200000000 + cfg.BEHAVIOR_VAR_ID * 1000

    atk_specs = [
        # (judge, atk_id, name, phys, stam, sa, dmg_lvl, kb)
        (100, 391000, "c3910_3000_HammerSingle", 180, 55, 70, 3, 0.8),
        (101, 391001, "c3910_3001_HammerDouble1", 150, 45, 60, 2, 0.6),
        (102, 391002, "c3910_3001_HammerDouble2", 210, 65, 80, 3, 1.0),
    ]
    for judge, atk_id, name, phys, stam, sa, dmg_lvl, kb in atk_specs:
        r_atk = _clone_param_row(sf, atk, 279000, atk_id, name)
        _edit_param_row(r_atk, {
            "hit0_DmyPoly1": 12, "hit0_DmyPoly2": 13, "hit0_Radius": 0.55, "hit0_hitType": 0,
            "hit1_DmyPoly1": 10, "hit1_DmyPoly2": 11, "hit1_Radius": 0.35, "hit1_hitType": 0,
            "hit2_DmyPoly1": 1,  "hit2_DmyPoly2": 2,  "hit2_Radius": 0.28, "hit2_hitType": 0,
            "hit3_DmyPoly1": -1, "hit3_DmyPoly2": -1, "hit3_Radius": 0.0,  "hit3_hitType": 0,
            "atkPhys": phys,
            "atkStam": stam,
            "guardAtkRate": stam,
            "atkSuperArmor": sa,
            "dmgLevel": dmg_lvl,
            "knockbackDist": kb,
        })
        beh_id = beh_base + judge
        r_beh = _clone_param_row(sf, beh, 227900100, beh_id, name)
        _edit_param_row(r_beh, {
            "variationId": cfg.BEHAVIOR_VAR_ID,
            "behaviorJudgeId": judge,
            "refType": 0,
            "refId": atk_id,
            "category": 6,
        })

    f_atk.Bytes = to_memory(atk.Write())
    f_beh.Bytes = to_memory(beh.Write())

    out_gp = cfg.FILES_DIR / "param" / "GameParam" / "GameParam.parambnd.dcx"
    out_gp.parent.mkdir(parents=True, exist_ok=True)
    tmp_gp = out_gp.with_suffix(".dcx.tmp")
    bnd.Write(str(tmp_gp))
    bnd.Dispose()
    tmp_gp.replace(out_gp)

    return {
        "out_gp": str(out_gp),
        "bytes": out_gp.stat().st_size,
        "npc_id": cfg.NPC_PARAM_ID,
        "think_id": cfg.THINK_PARAM_ID,
        "atk_ids": [x[1] for x in atk_specs],
        "beh_ids": [beh_base + x[0] for x in atk_specs],
    }


def build_luabnd() -> dict:
    from soulstruct.base.ai import LuaBND
    from soulstruct.base.ai.lua import compile_lua, decompile_lua
    from soulstruct.base.ai.lua_scripts import GoalType, LuaGoalScript
    from soulstruct.base.ai.luagnl import LuaGNL
    from soulstruct.base.ai.luainfo import LuaInfo
    from soulstruct.containers import Binder, BinderEntry

    lua_name = f"{cfg.GOAL_ID}_battle.lua"
    lua_src = cfg.SCRIPTS_DIR / lua_name
    src_text = lua_src.read_text(encoding="ascii")
    compiled = compile_lua(src_text, lua_name, x64=True)
    assert compiled.startswith(b"\x1bLua"), "Compiled Lua must be x64 Lua 5.0 bytecode!"

    src_luabnd = cfg.DSR_SCRIPT / f"{cfg.MSB_NAME}.luabnd.dcx"
    bnd = Binder.from_path(src_luabnd)
    assert lua_name.lower() not in {e.name.lower() for e in bnd.entries}, f"Collision: {lua_name} already in luabnd!"

    used_ids = {e.entry_id for e in bnd.entries if e.entry_id < 1000000}
    new_entry_id = max(used_ids) + 1
    bnd.add_entry(BinderEntry(
        data=compiled,
        entry_id=new_entry_id,
        path=f"N:\\FRPG\\data\\INTERROOT_x64\\script\\ai\\out\\bin\\{lua_name}",
        flags=2,
    ))

    lua_globals = [
        f"GOAL_FirePrelate{cfg.GOAL_ID}_Battle",
        f"{cfg.GOAL_NAME}_Activate",
        f"{cfg.GOAL_NAME}_Update",
        f"{cfg.GOAL_NAME}_Terminate",
        f"{cfg.GOAL_NAME}_Interupt",
        f"FirePrelate{cfg.GOAL_ID}_Act01",
        f"FirePrelate{cfg.GOAL_ID}_Act02",
        f"FirePrelate{cfg.GOAL_ID}_Act03",
        f"FirePrelate{cfg.GOAL_ID}_Act04",
        f"FirePrelate{cfg.GOAL_ID}_ActAfter_AdjustSpace",
    ]

    gnl_entry = bnd.find_entry_by_id(1000000)
    gnl = gnl_entry.to_binary_file(LuaGNL)
    for sym in lua_globals:
        if sym not in gnl.names:
            gnl.names.append(sym)
    gnl_entry.set_from_binary_file(gnl)

    info_entry = bnd.find_entry_by_id(1000001)
    luainfo = info_entry.to_binary_file(LuaInfo)
    assert not any(g.goal_id == cfg.GOAL_ID for g in luainfo.goals), f"Collision: goal_id {cfg.GOAL_ID} already exists!"
    luainfo.goals.append(LuaGoalScript(
        goal_id=cfg.GOAL_ID,
        goal_name=cfg.GOAL_NAME,
        goal_type=GoalType.Battle,
    ))
    info_entry.set_from_binary_file(luainfo)

    bnd.entries = sorted(bnd.entries, key=lambda e: e.entry_id)
    out_luabnd = cfg.FILES_DIR / "script" / f"{cfg.MSB_NAME}.luabnd.dcx"
    out_luabnd.parent.mkdir(parents=True, exist_ok=True)
    bnd.write(out_luabnd)
    out_luabnd.with_name(out_luabnd.name + ".bak").unlink(missing_ok=True)

    # Readback check
    rt_luabnd = LuaBND.from_path(out_luabnd)
    g = rt_luabnd.get_goal(cfg.GOAL_ID, GoalType.Battle)
    assert g.goal_name == cfg.GOAL_NAME and g.script_name == lua_name
    rt_bnd = Binder.from_path(out_luabnd)
    rt_entry = next(e for e in rt_bnd.entries if e.name.lower() == lua_name.lower())
    decomp = decompile_lua(rt_entry.data, lua_name)
    assert f"{cfg.GOAL_NAME}_Activate" in decomp

    return {
        "out_luabnd": str(out_luabnd),
        "bytes": out_luabnd.stat().st_size,
        "entry_id": new_entry_id,
        "compiled_bytes": len(compiled),
    }


def build_msb() -> dict:
    """EXCLUSIVELY via SoulsFormats.MSB1 — NEVER soulstruct.MSB.write()!"""
    from sfbridge import load_soulsformats, read_file
    from soulstruct.darksouls1r.maps import MSB

    sf = load_soulsformats()
    from System.Numerics import Vector3

    src_msb = cfg.DSR_MSB / f"{cfg.MSB_NAME}.msb"
    msb = read_file(sf.MSB1, str(src_msb))

    used_eids = set()
    for grp in (msb.Parts.GetEntries(), msb.Regions.GetEntries(), msb.Events.GetEntries()):
        for entry in grp:
            if int(entry.EntityID) > 0:
                used_eids.add(int(entry.EntityID))
    assert cfg.ENTITY_ID not in used_eids, f"EntityID {cfg.ENTITY_ID} already in use!"

    if not any(str(m.Name) == cfg.CHR_ID for m in msb.Models.Enemies):
        m = sf.MSB1.Model.Enemy()
        m.Name = cfg.CHR_ID
        m.SibPath = f"N:\\FRPG\\data\\Model\\chr\\{cfg.CHR_ID}\\sib\\{cfg.CHR_ID}.sib"
        msb.Models.Enemies.Add(m)

    tmpl_enemy = next(e for e in msb.Parts.Enemies if str(e.Name) == cfg.CLONE_MSB_ENEMY)
    new_enemy = tmpl_enemy.DeepCopy()
    part_name = f"{cfg.CHR_ID}_0000"
    new_enemy.Name = part_name
    new_enemy.ModelName = cfg.CHR_ID
    new_enemy.NPCParamID = cfg.NPC_PARAM_ID
    new_enemy.ThinkParamID = cfg.THINK_PARAM_ID
    new_enemy.EntityID = cfg.ENTITY_ID
    new_enemy.PlatoonID = 0
    new_enemy.CollisionName = cfg.SPAWN_COLLISION
    new_enemy.Position = Vector3(*cfg.SPAWN_POS)
    new_enemy.Rotation = Vector3(*cfg.SPAWN_ROT)
    msb.Parts.Enemies.Add(new_enemy)

    if cfg.SHIFT_ENEMY_NAME and cfg.SHIFT_ENEMY_POS:
        sh = next(e for e in msb.Parts.Enemies if str(e.Name) == cfg.SHIFT_ENEMY_NAME)
        sh.Position = Vector3(*cfg.SHIFT_ENEMY_POS)
        sh.CollisionName = cfg.SPAWN_COLLISION
        sh.LightID = tmpl_enemy.LightID

    out_msb = cfg.FILES_DIR / "map" / "MapStudio" / f"{cfg.MSB_NAME}.msb"
    out_msb.parent.mkdir(parents=True, exist_ok=True)
    out_msb.write_bytes(bytes(msb.Write()))

    # Double round-trip verification (SoulsFormats.MSB1 + read-only Soulstruct MSB)
    rt_sf = read_file(sf.MSB1, str(out_msb))
    assert cfg.CHR_ID in [str(m.Name) for m in rt_sf.Models.Enemies]
    rt_e = next(e for e in rt_sf.Parts.Enemies if str(e.Name) == part_name)
    assert str(rt_e.ModelName) == cfg.CHR_ID and int(rt_e.EntityID) == cfg.ENTITY_ID

    rt_ss = MSB.from_path(out_msb)
    ss_e = rt_ss.characters[part_name]
    assert ss_e.model.name == cfg.CHR_ID and int(ss_e.character_id) == cfg.NPC_PARAM_ID
    dist_shifted = round(math.dist(tuple(ss_e.translate), tuple(rt_ss.characters[cfg.SHIFT_ENEMY_NAME].translate)), 2)

    return {
        "out_msb": str(out_msb),
        "bytes": out_msb.stat().st_size,
        "part_name": part_name,
        "entity_id": cfg.ENTITY_ID,
        "pos": list(cfg.SPAWN_POS),
        "collision": cfg.SPAWN_COLLISION,
        "dist_to_shifted": dist_shifted,
    }


def write_modengine_config() -> Path:
    cfg.POC_DIR.mkdir(parents=True, exist_ok=True)
    toml_path = cfg.POC_DIR / f"config_{cfg.CHR_ID}.toml"
    er_dll = str(cfg.ER_ENGINE_DLL).replace("\\", "/")
    er_files = str(cfg.ER_ENGINE_FILES).replace("\\", "/")
    content = (
        f"# Isolated Mod Engine 2 Stage 1 test config for Fire Prelate ({cfg.CHR_ID}) in Kiln ({cfg.MSB_NAME}).\n"
        f"# Drag this file onto GRACZ\\uruchom\\debug.bat to launch with hitboxes + dev debug panel (er_engine.dll).\n"
        f"[modengine]\n"
        f"debug = false\n"
        f"external_dlls = [\"{er_dll}\"]\n"
        f"\n"
        f"[extension.mod_loader]\n"
        f"enabled = true\n"
        f"loose_params = false\n"
        f"mods = [\n"
        f"    {{ enabled = true, name = \"{cfg.CHR_ID}_stage1_poc\", path = \"files\" }},\n"
        f"    {{ enabled = true, name = \"c0000_er_engine\", path = \"{er_files}\" }},\n"
        f"]\n"
        f"\n"
        f"[extension.scylla_hide]\n"
        f"enabled = false\n"
    )
    toml_path.write_text(content, encoding="utf-8")
    return toml_path


def main() -> int:
    gp = build_gameparam()
    lua = build_luabnd()
    msb = build_msb()
    toml_path = write_modengine_config()
    summary = {
        "status": "OK",
        "gameparam": gp,
        "luabnd": lua,
        "msb": msb,
        "config_toml": str(toml_path),
    }
    (cfg.WORK_DIR / "step4_game_data_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
