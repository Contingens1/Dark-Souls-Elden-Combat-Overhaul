"""Build the standalone Ordovis (c5810) Kiln test mod from local inputs."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tomllib
from tempfile import TemporaryDirectory
from pathlib import Path

sys.dont_write_bytecode = True

from ordovis_audio import SOUND_FILES, apply_audio_tae, build_sound_bank
from ordovis_combat import EXCLUDED, combat_spec, finish_tae
from ordovis_gold import GOLD_ATTACK, GOLD_FFX, read_gold
from ordovis_parry import apply_parry_clips, apply_parry_gameparam, apply_parry_tae, parry_clip_dir
from ordovis_stomp import (
    GROUND_IMPACTS, SFX_PATH, STOMP_AND_IMPACT_FFX, STOMP_ANIM_SOURCE_PACK,
    STOMP_ATTACKS, STOMP_GP_SOURCE_PACK, VFX_SOURCE_PACK,
    apply_effect_archive, read_stomp,
)
from ordovis_spec import (
    ATTACK_CLIPS, BATTLE_LUA, BOSS_FILES, DEFAULT_DSR, DEFAULT_ROOT, ENTITY_ID, GOAL_ID,
    GP_PATH, HERE, LUA_PATH, MAP_PATH, PORT_TOOLS, TARGET_CHR, load_framework,
    make_spec, stage_source,
)

PLAYTEST = "ordovis_v4"
DEFAULT_BLENDER = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")
ISOLATED = {
    "sword": ("Zamach mieczem (lekki impakt)", 3000, 2.4),
    "shield": ("Uderzenie tarcza", 3003, 1.7),
    "stomp": ("Tupniecie z kolcami (Devonia)", 3008, 2.2),
    "stomp_slam": ("Tupniecie + ciezkie dobicie", 3025, 2.4),
    "charged": ("Ladowane uderzenie mieczem (fala v5)", 3028, 2.2),
}


def resolved(args):
    for name in ("root", "dsr", "base", "out", "work", "blender", "reuse_character"):
        path = getattr(args, name)
        if path is not None:
            setattr(args, name, path.resolve())
    args.er = (args.er or args.root.parent / "nuxe").resolve()
    args.work = args.work or args.root / "codex/ordovis"
    return args


def run_blender(args, scratch: Path, step: str):
    log = args.work / "work" / f"blender_{step}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cmd = [
        str(args.blender), "--background", "--python-exit-code", "1",
        "--python", str(HERE / "blender_ordovis.py"), "--",
        "--root", str(args.root), "--dsr", str(args.dsr), "--er", str(args.er),
        "--stage", str(scratch), "--step", step,
    ]
    with log.open("wb") as stream:
        result = subprocess.run(cmd, stdout=stream, stderr=subprocess.STDOUT, env=env)
    if result.returncode:
        raise RuntimeError(f"Blender {step} failed ({result.returncode}): {log}")


def copy(src: Path, dest: Path):
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, dest)


def file_digest(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def row_signature(row):
    return str(row.Name), {str(cell.Def.InternalName): str(cell.Value) for cell in row.Cells}


def apply_gameparam(common, spec, base: Path, effect_templates):
    from sfbridge import load_soulsformats, read_binder
    from porty_common import open_param

    native_clone = common._clone_param_row
    prior_rows = []

    def guarded_clone(sf, param, src_id, row_id, name):
        matches = [row for row in param.Rows if int(row.ID) == row_id or str(row.Name) == name]
        if len(matches) > 1 or any(int(r.ID) != row_id or str(r.Name) != name for r in matches):
            raise ValueError(f"GameParam conflicting row ID/name {row_id} / {name}")
        previous = row_signature(matches[0]) if matches else None
        if row_id in effect_templates and int(effect_templates[row_id].ID) == src_id:
            for existing in matches:
                param.Rows.Remove(existing)
            new = sf.PARAM.Row(effect_templates[row_id])
            new.ID = row_id
            new.Name = name
            position = next((i for i, row in enumerate(param.Rows) if int(row.ID) > row_id), param.Rows.Count)
            param.Rows.Insert(position, new)
        else:
            new = native_clone(sf, param, src_id, row_id, name)
        if previous is not None:
            prior_rows.append((row_id, previous, new))
        return new

    common.SRC_GAMEPARAM = base
    common._clone_param_row = guarded_clone
    try:
        report = common.build_gameparam(spec)
        for row_id, previous, new in prior_rows:
            if row_signature(new) != previous:
                raise ValueError(f"GameParam row {row_id} has different content")
    finally:
        common._clone_param_row = native_clone

    sf = load_soulsformats()
    before = read_binder(sf.BND3, str(base))
    after = read_binder(sf.BND3, str(spec.files_dir / GP_PATH))
    try:
        before_by_id = {int(f.ID): (str(f.Name), bytes(f.Bytes.ToArray())) for f in before.Files}
        after_by_id = {int(f.ID): (str(f.Name), bytes(f.Bytes.ToArray())) for f in after.Files}
        if before_by_id.keys() != after_by_id.keys():
            raise ValueError("Unexpected GameParam binder entries")
        tables = {
            "NpcParam": "NpcParam", "NpcThinkParam": "NpcThinkParam",
            "AtkParam_Npc": "AtkParam", "BehaviorParam": "BehaviorParam", "Bullet": "BulletParam",
        }
        touched = {f"{name}.param".lower() for name in tables}
        for entry_id, (name, data) in before_by_id.items():
            filename = name.replace("\\", "/").rsplit("/", 1)[-1].lower()
            if filename not in touched and after_by_id[entry_id] != (name, data):
                raise ValueError(f"Unrelated GameParam binder entry changed: {name}")
        for name, definition in tables.items():
            _, old_param = open_param(sf, before, name, definition)
            _, new_param = open_param(sf, after, name, definition)
            new_rows = {int(row.ID): row for row in new_param.Rows}
            for row in old_param.Rows:
                if row_signature(row) != row_signature(new_rows[int(row.ID)]):
                    raise ValueError(f"{name}: existing row {row.ID} changed")
    finally:
        before.Dispose()
        after.Dispose()
    return report


def local_compiler(work: Path):
    from soulstruct.base.ai.lua import COMPILER_x64

    def compile_script(source: str, script_name: str, *, x64: bool):
        if not x64:
            raise ValueError(f"{script_name} requires Lua 5.0 x64")
        with TemporaryDirectory(prefix="lua-", dir=work) as temporary:
            scratch = Path(temporary)
            (scratch / "temp").write_text(source, encoding="shift_jis_2004")
            result = subprocess.run(
                [COMPILER_x64, "-o", "temp.lua", "temp"],
                cwd=scratch, capture_output=True, text=True, timeout=30,
            )
            if result.returncode:
                raise ValueError(f"{script_name}: {result.stderr.strip()}")
            return (scratch / "temp.lua").read_bytes()

    return compile_script


def lua_payload(entry):
    return entry.entry_id, entry.path, entry.flags, bytes(entry.data)


def stage_lua(spec, base: Path):
    from apply_goal_constants import apply, fixed_source
    from soulstruct.base.ai import LuaBND
    from soulstruct.base.ai.lua_scripts import GoalType
    from soulstruct.base.ai.luainfo import LuaInfo
    from soulstruct.base.ai.luagnl import LuaGNL
    from soulstruct.base.ai.lua_scripts import LuaGoalScript
    from soulstruct.containers import Binder, BinderEntry

    compile_lua = local_compiler(spec.work_dir)
    lua_name = BATTLE_LUA.name
    _, source = fixed_source(lua_name, BATTLE_LUA.read_text(encoding="utf-8"))
    fixed = compile_lua(source, lua_name, x64=True)
    old = Binder.from_path(base)
    target = [e for e in old.entries if e.name.lower() == lua_name]
    before_lua = LuaBND.from_path(base)
    goals = [g for g in old.find_entry_by_id(1000001).to_binary_file(LuaInfo).goals if g.goal_id == GOAL_ID or g.goal_name == spec.goal_name]
    out = spec.files_dir / LUA_PATH
    if target or goals:
        if len(target) != 1 or bytes(target[0].data) != fixed or len(goals) != 1:
            raise ValueError(f"Conflicting Kiln battle goal/script: {GOAL_ID}")
        copy(base, out)
    else:
        plain = compile_lua(BATTLE_LUA.read_text(encoding="utf-8"), lua_name, x64=True)
        if not plain.startswith(b"\x1bLua"):
            raise ValueError(f"{lua_name} did not compile as Lua bytecode")
        entry_id = max(e.entry_id for e in old.entries if e.entry_id < 1000000) + 1
        new_path = rf"N:\FRPG\data\INTERROOT_x64\script\ai\out\bin\{lua_name}"
        staged = Binder.from_path(base)
        staged.add_entry(BinderEntry(data=plain, entry_id=entry_id, path=new_path, flags=2))
        info_entry = staged.find_entry_by_id(1000001)
        info = info_entry.to_binary_file(LuaInfo)
        info.goals.append(LuaGoalScript(goal_id=GOAL_ID, goal_name=spec.goal_name, goal_type=GoalType.Battle))
        info_entry.set_from_binary_file(info)
        gnl_entry = staged.find_entry_by_id(1000000)
        gnl = gnl_entry.to_binary_file(LuaGNL)
        gnl.names.extend(name for name in spec.lua_globals if name not in gnl.names)
        gnl_entry.set_from_binary_file(gnl)
        staged.entries.sort(key=lambda e: e.entry_id)
        out.parent.mkdir(parents=True, exist_ok=True)
        staged.write(out)
        result = apply(out, out, [TARGET_CHR], compiler=compile_lua)
        if TARGET_CHR not in result:
            raise ValueError("The goal constant step did not find the Ordovis script")

    new = Binder.from_path(out)
    new_script = next(e for e in new.entries if e.name.lower() == lua_name)
    if bytes(new_script.data) != fixed:
        raise ValueError("Ordovis bytecode has no verified goal-constant declaration")
    ignore = {1000000, 1000001, new_script.entry_id}
    if [lua_payload(e) for e in old.entries if e.entry_id not in ignore] != [
        lua_payload(e) for e in new.entries if e.entry_id not in ignore
    ]:
        raise ValueError("Unrelated Kiln Lua entries changed")
    after = LuaBND.from_path(out)
    goal = after.get_goal(GOAL_ID, GoalType.Battle)
    if goal.goal_name != spec.goal_name or goal.script_name != lua_name:
        raise ValueError("Kiln LuaInfo is missing the Ordovis registration")
    expected = set(before_lua.get_gnl_names()) | set(spec.lua_globals)
    if set(after.get_gnl_names()) != expected:
        raise ValueError("Kiln LuaGNL symbols differ from expected")
    return {"entry_id": new_script.entry_id, "goal": GOAL_ID, "size": len(new_script.data)}


def stage_map(common, spec, base: Path):
    from sfbridge import load_soulsformats, read_file

    sf = load_soulsformats()
    msb = read_file(sf.MSB1, str(base))
    part_name = f"{TARGET_CHR}_0000"
    models = [m for m in msb.Models.GetEntries() if str(m.Name) == TARGET_CHR]
    parts = [p for p in msb.Parts.GetEntries() if str(p.Name) == part_name or int(p.EntityID) == ENTITY_ID]
    used_by_event = any(int(p.EntityID) == ENTITY_ID for p in (*msb.Regions.GetEntries(), *msb.Events.GetEntries()))
    if used_by_event:
        raise ValueError(f"Kiln entity ID {ENTITY_ID} is used by a region or event")
    if parts or models:
        if len(parts) != 1 or len(models) != 1:
            raise ValueError(f"Conflicting Kiln model / entity: {TARGET_CHR} / {ENTITY_ID}")
        part = parts[0]
        expected = (part_name, TARGET_CHR, GOAL_ID, GOAL_ID, ENTITY_ID, spec.spawn_collision, 0)
        actual = (
            str(part.Name), str(part.ModelName), int(part.NPCParamID), int(part.ThinkParamID),
            int(part.EntityID), str(part.CollisionName), int(part.PlatoonID),
        )
        coords = (part.Position.X, part.Position.Y, part.Position.Z, part.Rotation.X, part.Rotation.Y, part.Rotation.Z)
        if actual != expected or any(abs(a - b) > 1e-4 for a, b in zip(coords, (*spec.spawn_pos, *spec.spawn_rot))):
            raise ValueError(f"Conflicting Kiln spawn: {actual} / {coords}")
        copy(base, spec.files_dir / MAP_PATH)
    else:
        if not any(str(c.Name) == spec.spawn_collision for c in msb.Parts.Collisions):
            raise ValueError(f"Unknown Kiln collision {spec.spawn_collision}")
        common.DSR_MSB = base.parent
        common.build_msb(spec)
    return {"part": part_name, "entity_id": ENTITY_ID, "xyz": spec.spawn_pos, "rotation": spec.spawn_rot}


def isolated_lua(source: str, animation: int, reach: float):
    registration = source.splitlines()[:2]
    return "\n".join(registration) + f"""

function Crucible581000Battle_Activate(ai, goal)
    Approach_Act(ai, goal, {reach}, {reach + 2.5}, 0)
    goal:AddSubGoal(GOAL_COMMON_AttackTunableSpin, 10, {animation}, TARGET_ENE_0, DIST_Middle, -1, 25)
end

function Crucible581000Battle_Update(ai, goal)
    return GOAL_RESULT_Continue
end

function Crucible581000Battle_Terminate(ai, goal)
end

function Crucible581000Battle_Interupt(ai, goal)
    return false
end
"""


def write_presets(args, spec):
    from apply_goal_constants import fixed_source
    from soulstruct.containers import Binder

    compile_lua = local_compiler(spec.work_dir)
    out = args.out
    dll = args.root / "dist/mods/c0000_er_engine/bin/er_engine.dll"
    player = args.root / "dist/mods/c0000_er_engine/files"
    me2 = args.root.parent / "toolsy/ModEngine2/modengine2_launcher.exe"
    if not dll.is_file() or not me2.is_file():
        raise FileNotFoundError(f"Missing ME2 or er_engine.dll: {me2}; {dll}")

    for key in ("normal", *ISOLATED):
        mod = ""
        if key != "normal":
            label, aid, reach = ISOLATED[key]
            if aid not in ATTACK_CLIPS:
                raise ValueError(f"Test attack {aid} is not in this stage")
            bnd = Binder.from_path(spec.files_dir / LUA_PATH)
            entry = next(e for e in bnd.entries if e.name.lower() == BATTLE_LUA.name)
            _, source = fixed_source(BATTLE_LUA.name, isolated_lua(BATTLE_LUA.read_text(), aid, reach))
            entry.data = compile_lua(source, BATTLE_LUA.name, x64=True)
            test_file = out / f"test_{key}" / LUA_PATH
            test_file.parent.mkdir(parents=True, exist_ok=True)
            bnd.write(test_file)
            test_file.with_name(test_file.name + ".bak").unlink(missing_ok=True)
            mod = f'    {{ enabled = true, name = "test_{key}", path = "test_{key}" }},\n'
        cfg = out / f"config_{PLAYTEST}_{key}.toml"
        cfg.write_text(f"""[modengine]
debug = false
external_dlls = [{json.dumps(dll.as_posix())}]

[extension.mod_loader]
enabled = true
loose_params = false
mods = [
{mod}    {{ enabled = true, name = "{PLAYTEST}_c5810", path = "files" }},
    {{ enabled = true, name = "er_engine", path = {json.dumps(player.as_posix())} }},
]

[extension.scylla_hide]
enabled = false
""", encoding="utf-8")
        paths = [out / m["path"] for m in tomllib.loads(cfg.read_text())["extension"]["mod_loader"]["mods"]]
        for rel in (GP_PATH, MAP_PATH, LUA_PATH, SFX_PATH, *BOSS_FILES, *SOUND_FILES):
            first = next((path for path in paths if (path / rel).is_file()), None)
            expected = out / f"test_{key}" if key != "normal" and rel == LUA_PATH else out / "files"
            if first != expected:
                raise ValueError(f"{cfg.name}: {rel} resolved to {first}, expected {expected}")
        batch = "launch_ordovis.bat" if key == "normal" else f"launch_{key}.bat"
        label = "Ordovis - zwykla walka" if key == "normal" else ISOLATED[key][0]
        (out / batch).write_text(rf"""@echo off
cd /d "%~dp0"
title Ordovis v4 - {label}
echo [Ordovis v4] {label}
echo Config: %~dp0{cfg.name}
if not exist "%~dp0{cfg.name}" goto missing
if not exist "%~dp0files\chr\c5810.anibnd.dcx" goto missing
if not exist "%~dp0files\sfx\FRPG_SfxBnd_CommonEffects.ffxbnd.dcx" goto missing
if not exist "%~dp0files\sound\frpg_c5810.fsb" goto missing
if /I "%~1"=="--check" exit /b 0
"{me2}" -t dsr -c "%~dp0{cfg.name}"
if errorlevel 1 pause
exit /b %errorlevel%

:missing
echo [Ordovis v4] Brakuje plikow paczki. Zobacz ..\HANDOFF.md.
pause
exit /b 2
""", encoding="ascii")


def verify_character(spec):
    from sfbridge import load_soulsformats, read_binder, read_file
    from soulstruct.containers import Binder, TPF
    from soulstruct.flver import FLVER

    model = Binder.from_path(spec.files_dir / BOSS_FILES[0])
    flver = FLVER.from_bytes(next(e.data for e in model.entries if e.name.lower().endswith(".flver")))
    tpf = TPF.from_bytes(next(e.data for e in model.entries if e.name.lower().endswith(".tpf")))
    textures = {t.stem.lower() for t in tpf.textures}
    used = {Path(t.path).stem.lower() for mesh in flver.meshes for t in mesh.material.textures if t.path}
    if not {"c2500_wp_a_0613_a", "c2500_wp_a_2013_a", "c2500_hd_n_a"} <= used or used - textures:
        raise ValueError(f"Unresolved material textures: {used - textures}")
    if len(flver.bones) != spec.expected_skel_bones + 1 or any("#" in m.material.name for m in flver.meshes):
        raise ValueError("Unexpected FLVER skeleton or remaining material masks")

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(spec.files_dir / BOSS_FILES[1]))
    try:
        names = {str(f.Name).replace("\\", "/").rsplit("/", 1)[-1].lower() for f in bnd.Files}
        required = {f"a00_{aid}.hkx" for aid in ATTACK_CLIPS}
        if required - names or any(f"a00_{aid}.hkx" in names for aid in EXCLUDED):
            raise ValueError(f"Unexpected animation binder repertoire: {required - names}")
        tae = read_file(sf.TAE, next(f.Bytes for f in bnd.Files if str(f.Name).endswith(f"{TARGET_CHR}.tae")))
        for anim in tae.Animations:
            aid = int(anim.ID)
            if 3000 <= aid < 4000:
                actual = [ev for ev in anim.Events if int(ev.Type) in (1, 2)]
                attack = spec.attack_specs.get(aid)
                expected = len(attack.hits) + len(attack.bullets) if attack else 0
                if aid in STOMP_ATTACKS:
                    expected += 2  # 2 Devonia spike wave Event 2 (foot-melee Event 1 is in attack.hits)
                if aid == GOLD_ATTACK:
                    expected += 1  # Devonia v5 visual shockwave Event 2
                expected += len(GROUND_IMPACTS.get(aid, ()))
                if len(actual) != expected:
                    raise ValueError(f"Unexpected hit/bullet events in animation {aid}: {len(actual)} != {expected}")
                if aid == GOLD_ATTACK:
                    charges = [ev for ev in anim.Events if int(ev.Type) == 96]
                    if len(charges) != 1:
                        raise ValueError(f"Expected 1 weapon charge Event 96 in {aid}, got {len(charges)}")
    finally:
        bnd.Dispose()
    return {"bones": len(flver.bones), "meshes": len(flver.meshes), "attacks": sorted(ATTACK_CLIPS)}


def repair_guard_hit_clips(anibnd_path: Path):
    """Replace collapsed additive ER a00_9600/9601 clips with full-body guard-brace a00_9910.hkx.

    When reusing v2/v3 character binders, a00_9600.hkx and a00_9601.hkx were converted from
    ER additive overlay tracks (a000_009000 / a000_009080), collapsing every bone to Y=-0.09 m
    under the floor whenever Ordovis blocks a player attack with his shield.
    """
    from sfbridge import load_soulsformats, read_binder, to_memory

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(anibnd_path))
    try:
        by_name = {str(f.Name).replace("\\", "/").rsplit("/", 1)[-1].lower(): f for f in bnd.Files}
        donor = by_name.get("a00_9910.hkx")
        if donor is None:
            raise ValueError("Missing full-body guard-brace clip a00_9910.hkx")
        donor_bytes = bytes(donor.Bytes.ToArray())
        changed = False
        for target_name in ("a00_9600.hkx", "a00_9601.hkx"):
            entry = by_name.get(target_name)
            if entry is None:
                raise ValueError(f"Missing guard-hit clip {target_name}")
            if bytes(entry.Bytes.ToArray()) != donor_bytes:
                entry.Bytes = to_memory(donor_bytes)
                changed = True
        if changed:
            staged = anibnd_path.with_suffix(".tmp")
            bnd.Write(str(staged))
    finally:
        bnd.Dispose()
    if changed:
        staged.replace(anibnd_path)


def build(args):
    sys.path.insert(0, str(PORT_TOOLS))
    common, ref = load_framework(args.root, args.dsr, args.er)
    from sfbridge import load_soulsformats

    load_soulsformats(str(args.root / "work/scratch/sf/pub"))
    scratch = args.work / "staging"
    spec = make_spec(ref, scratch, args)
    gp = args.base / GP_PATH
    if not gp.is_file():
        raise FileNotFoundError(gp)
    bases = {rel: (args.base / rel if (args.base / rel).is_file() else args.dsr / rel) for rel in (LUA_PATH, MAP_PATH)}
    if args.reuse_character:
        for rel in BOSS_FILES:
            copy(args.reuse_character / rel, spec.files_dir / rel)
        repair_guard_hit_clips(spec.files_dir / BOSS_FILES[1])
    else:
        run_blender(args, scratch, "model")
        run_blender(args, scratch, "binders")

    common.NUXE_CHR = stage_source(args.er, spec.work_dir)
    combat_spec(common, spec)
    stomp_gp_source = args.root / STOMP_GP_SOURCE_PACK
    stomp_anim_source = args.root / STOMP_ANIM_SOURCE_PACK
    vfx_source = args.root / VFX_SOURCE_PACK
    stomp_templates, stomp_events = read_stomp(common, spec, stomp_gp_source, stomp_anim_source)
    gold_templates, gold_events = read_gold(common, spec, stomp_gp_source)
    common.build_tae(spec)
    finish_tae(spec.files_dir / BOSS_FILES[1], spec, stomp_events, gold_events)
    audio_bank_report = build_sound_bank(args.root, args.er, args.work / "snd", spec.files_dir / "sound")
    audio_tae_report = apply_audio_tae(spec.files_dir / BOSS_FILES[1], spec)
    # Parry and riposte as in ER (ordovis_parry.py): ER reaction clips in 2100/2510/2511, then JT5 windows in the attacks.
    parry_clips = parry_clip_dir(args.blender, args.root, args.er / "chr", spec.files_dir / BOSS_FILES[0],
                                 spec.files_dir / BOSS_FILES[1], args.work / "work")
    parry_report = {
        "clips": apply_parry_clips(spec.files_dir / BOSS_FILES[1], parry_clips),
        "windows": apply_parry_tae(spec.files_dir / BOSS_FILES[1]),
    }
    base_sfx = args.base / SFX_PATH
    if not base_sfx.is_file():
        base_sfx = args.dsr / SFX_PATH
    if not base_sfx.is_file():
        base_sfx = args.root / "gemini/pi/tmp_dsr" / SFX_PATH.name
    sfx_hashes = apply_effect_archive(
        base_sfx, vfx_source / SFX_PATH, spec.files_dir / SFX_PATH,
        STOMP_AND_IMPACT_FFX | GOLD_FFX,
    )
    for rel in (*BOSS_FILES, *SOUND_FILES):
        previous = args.base / rel
        if previous.is_file() and file_digest(previous) != file_digest(spec.files_dir / rel):
            raise ValueError(f"Conflicting Ordovis character/sound asset: {previous}")
    report = {
        "character": verify_character(spec),
        "gameparam": apply_gameparam(common, spec, gp, stomp_templates | gold_templates),
        "parry_gameparam": apply_parry_gameparam(spec.files_dir / GP_PATH),
        "parry": parry_report,
        "shared_sfx": sfx_hashes,
        "audio_bank": audio_bank_report,
        "audio_tae": audio_tae_report,
        "luabnd": stage_lua(spec, bases[LUA_PATH]),
        "map": stage_map(common, spec, bases[MAP_PATH]),
    }
    all_outputs = (*BOSS_FILES, *SOUND_FILES, GP_PATH, LUA_PATH, MAP_PATH, SFX_PATH)
    for rel in all_outputs:
        copy(spec.files_dir / rel, args.out / "files" / rel)
    write_presets(args, spec)
    if args.render:
        run_blender(args, scratch, "render")
        for png in spec.blender_dir.glob(f"{TARGET_CHR}_*.png"):
            copy(png, args.work / "blender" / png.name)
        for blend in spec.blender_dir.glob(f"{TARGET_CHR}_*.blend"):
            copy(blend, args.work / "blender" / blend.name)
    report["inputs"] = {
        "gameparam": str(gp),
        str(SFX_PATH): str(base_sfx),
        "vfx_source": str(vfx_source),
        "stomp_gp_source": str(stomp_gp_source),
        **{str(k): str(v) for k, v in bases.items()},
    }
    report["sha256"] = {str(rel): file_digest(args.out / "files" / rel) for rel in all_outputs}
    (args.out / "verification.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("ALL_CHECKS_PASSED")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="base", type=Path, required=True, help="DSR overlay containing the effective GameParam")
    parser.add_argument("--out", type=Path, required=True, help="Mod Engine 2 test mod directory")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--work", type=Path)
    parser.add_argument("--dsr", type=Path, default=DEFAULT_DSR)
    parser.add_argument("--er", type=Path)
    parser.add_argument("--blender", type=Path, default=DEFAULT_BLENDER)
    parser.add_argument("--reuse-character", type=Path, help="Reuse local chr binders from this Mod Engine files directory")
    parser.add_argument("--render", action="store_true")
    parser.add_argument("--pos", nargs=3, type=float, metavar=("X", "Y", "Z"))
    parser.add_argument("--yaw", type=float)
    parser.add_argument("--collision")
    build(resolved(parser.parse_args()))


if __name__ == "__main__":
    main()
