"""Inputs and DSR slot for the first Ordovis playtest."""
from __future__ import annotations

import shutil
import sys
from dataclasses import replace
from pathlib import Path

HERE = Path(__file__).resolve().parent
PORT_TOOLS = HERE.parent
DEFAULT_ROOT = Path(r"G:\Projekty\workspace\ds1-elden-port")
DEFAULT_DSR = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
SOURCE_CHR = "c2500"
TARGET_CHR = "c5810"
GOAL_ID = 581000
BEHAVIOR_VARIATION = 58100
ENTITY_ID = 1800261
KILN = "m18_00_00_00"
BATTLE_LUA = HERE / f"{GOAL_ID}_battle.lua"
MAP_PATH = Path("map/MapStudio") / f"{KILN}.msb"
LUA_PATH = Path("script") / f"{KILN}.luabnd.dcx"
GP_PATH = Path("param/GameParam/GameParam.parambnd.dcx")
BOSS_FILES = (
    Path(f"chr/{TARGET_CHR}.chrbnd.dcx"),
    Path(f"chr/{TARGET_CHR}.anibnd.dcx"),
)
REQUIRED_DUMMIES = {
    1: "R_Hand",
    4: "L_FootTwist",
    10: "R_Sword",
    11: "R_Sword",
    12: "R_Sword",
    20: "L_Shield",
    103: "R_Clavicle",
    203: None,
    220: "Spine2",
}
STAGED_INPUTS = (
    ("{chr}.chrbnd.dcx", True),
    ("{chr}_h.texbnd.dcx", True),
    ("{chr}.anibnd.dcx", True),
    ("{chr}_div00.anibnd.dcx", False),
    ("{chr}_div01.anibnd.dcx", False),
    ("{chr}_div02.anibnd.dcx", False),
)
ATTACK_CLIPS = {
    3000: "a000_003000",
    3001: "a000_003001",
    3002: "a000_003002",
    3003: "a000_003003",
    3004: "a000_003004",
    3005: "a000_003005",
    3006: "a000_003006",
    3007: "a000_003007",
    3008: "a000_003008",
    3028: "a000_003028",
    3025: "a000_003025",
    3026: "a000_003026",
}
SPAWN = (425.0, -116.6, 165.0)
ROTATION = (0.0, 27.0, 0.0)
COLLISION = "h0005B0"


def load_framework(root: Path, dsr: Path, er: Path):
    scripts = root / "gemini/c5800_port/scripts"
    if not (scripts / "crucible_common.py").is_file():
        raise FileNotFoundError(f"Devonia's reference pipeline is required: {scripts}")
    toolsy = root.parent / "toolsy"
    sys.path[:0] = [str(root / "tools"), str(scripts)]
    for lib in ("soulstruct", "soulstruct-havok"):
        path = str(toolsy / lib / "src")
        if path not in sys.path:
            sys.path.append(path)
    import crucible_common as common
    from c5800_config import C5800_SPEC

    common.NUXE_ROOT = er
    common.DSR_ROOT = dsr
    common.DSR_CHR = dsr / "chr"
    common.DSR_MSB = dsr / MAP_PATH.parent
    common.DSR_SCRIPT = dsr / LUA_PATH.parent
    return common, C5800_SPEC


def stage_source(er: Path, work: Path) -> Path:
    """Give the upstream single-slot pipeline private input aliases and the original division files."""
    chr_dir = work / "source" / "chr"
    chr_dir.mkdir(parents=True, exist_ok=True)
    for pattern, alias in STAGED_INPUTS:
        src = er / "chr" / pattern.format(chr=SOURCE_CHR)
        dest = chr_dir / pattern.format(chr=TARGET_CHR if alias else SOURCE_CHR)
        shutil.copyfile(src, dest)
    return chr_dir


def make_spec(ref, stage: Path, options=None):
    locomotion = {k: v for k, v in ref.suffix_to_er.items() if not k.startswith(("30", "35"))}
    locomotion.update({
        "0200": "a000_002030",
        "0201": "a000_002031",
        "0202": "a000_002032",
        "0203": "a000_002033",
        "0701": "a000_006001",
        "0702": "a000_006002",
        "0703": "a000_006003",
        "9100": "a000_002030",
        "9101": "a000_002031",
        "9102": "a000_002032",
        "9103": "a000_002033",
        "9200": "a000_002130",
        # ER a000_009000 / a000_009080 are additive guard-hit overlays (all bones near Y=-0.09 m -> model sinks under floor!).
        # Use full-body guard-brace a000_001100 (RootY=+1.41 m, HeadY=+2.25 m) for 9600/9601 guard-hit reactions instead.
        "9600": "a000_001100",
        "9601": "a000_001100",
        "9900": "a000_000030",
        "9910": "a000_001100",
        "9920": "a000_001101",
        "9930": "a000_008410",
    })
    repertoire = {str(aid): clip for aid, clip in ATTACK_CLIPS.items()}
    cfg = replace(
        ref,
        chr_id=TARGET_CHR,
        root_dir=stage,
        display_name="Crucible_Knight_Ordovis",
        npc_param_id=GOAL_ID,
        think_param_id=GOAL_ID,
        behavior_var_id=BEHAVIOR_VARIATION,
        goal_id=GOAL_ID,
        goal_name="Crucible581000Battle",
        entity_id=ENTITY_ID,
        er_div_files=tuple(p.format(chr=SOURCE_CHR) for p, alias in STAGED_INPUTS if not alias),
        expected_skel_bones=188,
        drop_material_substrings=(
            "#02#", "#10#", "#11#", "#12#", "#13#", "#14#", "#21#",
            "bd_n_2_cloth", "bd_n_3_cloth", "bd_n_cloakfur_cloth",
        ),
        skip_texture_substrings=(
            "arm_claw", "_bd_h_", "fade_pattern", "_feather", "_hd_h_", "pounch",
            "shoulder_horn", "_tale",
        ),
        cloth_skirt_bone_prefixes=tuple(p.replace("c5800", SOURCE_CHR) for p in ref.cloth_skirt_bone_prefixes),
        cloth_cloak_bone_prefixes=tuple(p.replace("c5800", SOURCE_CHR) for p in ref.cloth_cloak_bone_prefixes),
        force_alpha_stems={"c2500_bd_n_a"},
        material_texture_fallbacks=[
            (token, a.replace("c5800", SOURCE_CHR), m.replace("c5800", SOURCE_CHR), n.replace("c5800", SOURCE_CHR))
            for token, a, m, n in ref.material_texture_fallbacks
        ],
        material_texture_overrides=[("chain", "c5810_chain_a", "c5810_chain_m", "c5810_chain_n")],
        default_albedo_stem="c2500_bd_nh_a",
        required_dummies={k: v for k, v in REQUIRED_DUMMIES.items() if v},
        drop_dummy_refs={30, 31, 32, 33, 34, 35, *range(40, 48), 60, 61, 62, 70, 71, 72, 100, 104, 300, 301},
        suffix_to_er=locomotion | repertoire,
        new_anibnd_suffixes=tuple(repertoire),
        attack_specs={},
        hit_reaction_timings={},
        atk_param_specs=[],
        bullet_specs=[],
        bullet_behaviors=[],
        npc_overrides=dict(
            ref.npc_overrides, behaviorVariationId=BEHAVIOR_VARIATION,
            hp=520, hitHeight=2.3, hitRadius=0.56,
            # 1:1 Devonia (c5800) poise & turn velocity from gemini/porty-ai @ 81ef952:
            # boss-grade poise (280, -0.5 recover, spEffect 5333/5360) + smooth 160 deg/s turning.
            superArmorDurability=280, superArmorRecoverCorrection=-0.5,
            spEffectID0=5333, spEffectID1=5360, turnVellocity=160.0,
            # Heavy plate armor in frpg_main.fev (matches Ornstein/Artorias/Iron Golem):
            # fixes missing z0000...089 player-hit impact sound from fdlc_c4500 donor.
            material=56, materialSfx=56, material_Weak=56, materialSfx_Weak=56,
        ),
        think_overrides=dict(ref.think_overrides, battleGoalID=GOAL_ID, eye_dist=18, ear_dist=8),
        spawn_pos=tuple(options.pos) if options and options.pos else SPAWN,
        spawn_rot=(0.0, options.yaw, 0.0) if options and options.yaw is not None else ROTATION,
        spawn_collision=options.collision if options and options.collision else COLLISION,
        shift_enemy_name=None,
        shift_enemy_pos=None,
        lua_globals=[
            "GOAL_Crucible581000_Battle",
            "Crucible581000Battle_Activate",
            "Crucible581000Battle_Update",
            "Crucible581000Battle_Terminate",
            "Crucible581000Battle_Interupt",
        ],
    )
    return cfg
