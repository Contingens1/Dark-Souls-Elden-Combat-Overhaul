"""Shared configuration and machine paths for c3910 (Fire Prelate) ER -> DSR Stage 1 port."""
from __future__ import annotations

from pathlib import Path

# Machine paths (ZERO C:\Users\nemos\workspace\... hardcodes!)
REPO_ROOT = Path(r"G:\Projekty\workspace\ds1-elden-port")
NUXE_ROOT = Path(r"G:\Projekty\workspace\nuxe")
NUXE_CHR = NUXE_ROOT / "chr"
TOOLSY_ROOT = Path(r"G:\Projekty\workspace\toolsy")
DSR_ROOT = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
DSR_CHR = DSR_ROOT / "chr"
DSR_SCRIPT = DSR_ROOT / "script"
DSR_MSB = DSR_ROOT / "map" / "MapStudio"
BLENDER_EXE = Path(r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe")

TOOLS_DIR = REPO_ROOT / "tools"
SOULSTRUCT_SRC = TOOLSY_ROOT / "soulstruct" / "src"
SOULSTRUCT_HAVOK_SRC = TOOLSY_ROOT / "soulstruct-havok" / "src"
TEXCONV = SOULSTRUCT_SRC / "soulstruct" / "base" / "textures" / "texconv.exe"
OODLE_DIR = str(SOULSTRUCT_SRC / "soulstruct")
ER_TAE_TPL = TOOLSY_ROOT / "WitchyBND-3.0.1.0-win-x64" / "Assets" / "Templates" / "TAE.Template.ER.xml"
DS1_TAE_TPL = TOOLSY_ROOT / "DSAS_4.9.9_HOTFIX_b" / "Res" / "TAE.Template.DS1.xml"
DS1_PARAM_DEFS = TOOLSY_ROOT / "Smithbox_2_2_6_2026_09_20_b" / "Assets" / "PARAM" / "DS1R" / "Defs"
SRC_GAMEPARAM = REPO_ROOT / "dist" / "mods" / "c0000_er_engine" / "files" / "param" / "GameParam" / "GameParam.parambnd.dcx"
ER_ENGINE_DLL = REPO_ROOT / "dist" / "mods" / "c0000_er_engine" / "bin" / "er_engine.dll"
ER_ENGINE_FILES = REPO_ROOT / "dist" / "mods" / "c0000_er_engine" / "files"

# Port workspace layout (under REPO_ROOT\gemini\c3910_port\)
PORT_ROOT = REPO_ROOT / "gemini" / "c3910_port"
SCRIPTS_DIR = PORT_ROOT / "scripts"
WORK_DIR = PORT_ROOT / "work"
BLENDER_DIR = PORT_ROOT / "blender"
POC_DIR = PORT_ROOT / "poc_mod"
FILES_DIR = POC_DIR / "files"
DDS_ER_DIR = WORK_DIR / "dds_er"
DDS_DSR_DIR = WORK_DIR / "dds_dsr"
DDS_DONORS_DIR = WORK_DIR / "dds_donors"

# Character & Stage 1 IDs (verified free via scal_wszystko.py check)
CHR_ID = "c3910"
DISPLAY_NAME = "FirePrelate"
TEMPLATE_CHR = "c2790"
EXPECTED_SKEL_BONES = 129

NPC_PARAM_ID = 391000
THINK_PARAM_ID = 391000
BEHAVIOR_VAR_ID = 39100
GOAL_ID = 391000
GOAL_NAME = "FirePrelate391000Battle"
ENTITY_ID = 1800290
MSB_NAME = "m18_00_00_00"
CLONE_MSB_ENEMY = "c2790_0004"
SPAWN_COLLISION = "h0005B0"
SPAWN_POS = (425.0, -116.6, 165.0)
SPAWN_ROT = (0.0, -70.0, 0.0)
SHIFT_ENEMY_NAME = "c2790_0005"
SHIFT_ENEMY_POS = (414.0, -113.4, 144.0)

# Ragdoll bone alias mapping (DSR c2790 -> ER c3910)
DSR_TO_ER_RAG_BONE = {
    "Master": "Pelvis",
    "LCalfTwist": "L_CalfTwist",
    "RCalfTwist": "R_CalfTwist",
    "LUpArmTwist": "L_UpArmTwist",
    "RUpArmTwist": "R_UpArmTwist",
    "L_ForeTwist": "L_ForeArmTwist",
    "R_ForeTwist": "R_ForeArmTwist",
}

# Explicit material mapping for the 15 material slots imported by io_soulstruct from c3910.chrbnd.dcx
# (all 16 FLVER submeshes preserved; submeshes 9 & 10 share C[c3910]_cloak_cloth.mtd).
# Verified against io_soulstruct's bundled Elden Ring MATBINBND:
# - Only c3910_cloak_a has tpf_fmt == 1 (1-bit punch-through alpha) in ER texbnd -> BC3 + _Edge.mtd.
# - Armor/weapon _a textures have tpf_fmt == 0 (opaque BC1) -> BC1 + opaque MTD (no holes in armor).
# - Shared ER aat100_chain_single_01 (slots 8, 10) and aat500_hair_01 (slot 6) fall back to opaque
#   c3910_bd / c3910_hd textures so chains and beard are never alpha-clipped.
SUBMESH_MATERIAL_MAP = [
    # (clean_name, mtd_name, is_edge, a_stem, m_stem, n_stem)
    ("c3910_hd",           "P_Metal[DSB].mtd",                     False, "c3910_hd_a",     "c3910_hd_m",         "c3910_hd_n"),
    ("c3910_bd",           "P_Metal[DSB].mtd",                     False, "c3910_bd_a",     "c3910_bd_m",         "c3910_bd_n"),
    ("c3910_am",           "P_Metal[DSB].mtd",                     False, "c3910_am_a",     "c3910_am_m",         "c3910_am_n"),
    ("c3910_lg",           "P_Metal[DSB].mtd",                     False, "c3910_lg_a",     "c3910_lg_m",         "c3910_lg_n"),
    ("m10_surcoat",        "C_DullLeatherUnShine[DSB]_Edge.mtd",   True,  "c3910_cloak_a",  "c3910_cloak_m",      "c3910_cloak_n"),
    ("m11_armor",          "P_Metal[DSB].mtd",                     False, "c3910_bd_a",     "c3910_bd_m",         "c3910_bd_n"),
    ("m04_beard",          "C_DullLeatherUnShine[DSB].mtd",        False, "c3910_hd_a",     "c3910_spec_default", "c3910_hd_n"),
    ("m10_chain_emissive", "C_DullLeatherUnShine[DSB]_Edge.mtd",   True,  "c3910_cloak_a",  "c3910_cloak_m",      "c3910_cloak_n"),
    ("m10_chain",          "P_Metal[DSB].mtd",                     False, "c3910_bd_a",     "c3910_bd_m",         "c3910_bd_n"),
    ("m10_cloak_cloth",    "C_DullLeatherUnShine[DSB]_Edge.mtd",   True,  "c3910_cloak_a",  "c3910_cloak_m",      "c3910_cloak_n"),
    ("m10_chain_cloth",    "C_DullLeatherUnShine[DSB].mtd",        False, "c3910_bd_a",     "c3910_bd_m",         "c3910_bd_n"),
    ("m00_hammer",         "P_Metal[DSB].mtd",                     False, "c3910_hammer_a", "c3910_hammer_m",     "c3910_hammer_n"),
    ("m01_whip",           "C_DullLeatherUnShine[DSB].mtd",        False, "c3910_whip_a",   "c3910_whip_m",       "c3910_whip_n"),
    ("m01_whip_cloth",     "C_DullLeatherUnShine[DSB].mtd",        False, "c3910_whip_a",   "c3910_whip_m",       "c3910_whip_n"),
    ("m01_whip_cloth_1",   "C_DullLeatherUnShine[DSB].mtd",        False, "c3910_whip_a",   "c3910_whip_m",       "c3910_whip_n"),
]

# DS1 texture grading profile (applied in step1 unless --raw-textures is passed).
# Normal maps (_n) are NEVER touched here — texconv BC5_UNORM decodes ER BC7_UNORM cleanly.
# Formula for _a: rgb_out = clip(pow(rgb, gamma) * rgb_scale, 0, 1)  (alpha channel preserved 1:1)
# Formula for _m: rgb_out = clip(rgb * spec_scale, 0, 1)
DS1_TEXTURE_GRADING = {
    "armor_metal": {
        "tokens": ("_hd_", "_bd_", "_am_", "_lg_"),
        "albedo_gamma": 1.25,
        "albedo_rgb_scale": (0.76, 0.72, 0.68),  # dark soot-iron/bronze (~45-70/255)
        "spec_scale": 0.45,                       # kills chalky Phong blowout under Kiln sky
        "target_albedo_range_255": (40.0, 75.0),
    },
    "fabric_cloak": {
        "tokens": ("_cloak_",),
        "albedo_gamma": 1.15,
        "albedo_rgb_scale": (0.88, 0.80, 0.78),  # deep DS1 crimson
        "spec_scale": 0.20,                       # matte cloth (fixes grey-purple specular wash)
        "target_albedo_range_255": (5.0, 115.0),
    },
    "weapon_hammer": {
        "tokens": ("_hammer_",),
        "albedo_gamma": 1.35,
        "albedo_rgb_scale": (0.65, 0.68, 0.68),  # tones down neon red 161/53/52 -> gritty crimson/iron
        "spec_scale": 0.45,
        "target_albedo_range_255": (15.0, 105.0),
    },
    "weapon_whip": {
        "tokens": ("_whip_",),
        "albedo_gamma": 1.25,
        "albedo_rgb_scale": (0.72, 0.68, 0.66),  # darker gritty crimson/iron
        "spec_scale": 0.20,
        "target_albedo_range_255": (20.0, 80.0),
    },
}

# Required dummies verified after FLVER patch
REQUIRED_DUMMIES = {
    220: "Spine2",
    1: "R_Hand",
    2: "L_Hand",
    10: "L_Hammer",
    11: "L_Hammer",
    12: "L_Hammer",
    13: "L_Hammer",
    300: "L_Hammer",
    301: "L_Hammer",
}

# Stage 1 animation mapping: DSR a00_<suf> -> ER clip stem (or __LAST_FRAME__:<stem>)
# Idle uses a000_000020 (combat idle: 0.48-0.51 deg f0 diff vs 3012/3013 vs 6.07 deg for 000000).
# Turn signs verified 1:1 against c2790 (0602=-90, 0603=+90, 0604=-180, 0605=+180).
STAGE1_SUFFIX_TO_ER = {
    # Idle
    "0000": "a000_000020",
    # Walk 4-dir
    "0200": "a000_002000",
    "0201": "a000_002001",
    "0202": "a000_002002",
    "0203": "a000_002003",
    # Run (NEVER stub to idle!)
    "0500": "a000_002100",
    # Turns (verified sign match vs c2790)
    "0602": "a000_005000",
    "0603": "a000_005001",
    "0604": "a000_005002",
    "0605": "a000_005003",
    # Hit reactions & directional stagger blend slots (no 8030..8057 in c3910 -> map 7400/7401/7410/7420/8700)
    "2000": "a000_007400",
    "2001": "a000_007400",
    "2002": "a000_007400",
    "2003": "a000_007400",
    "2010": "a000_007401",
    "2011": "a000_007401",
    "2012": "a000_007401",
    "2013": "a000_007401",
    "2020": "a000_007410",
    "2030": "a000_007420",
    "2040": "a000_008700",
    "2300": "a000_007400",
    "2301": "a000_007400",
    "2302": "a000_007400",
    "2330": "a000_007401",
    "2331": "a000_007401",
    "2332": "a000_007401",
    "2333": "a000_007401",
    "2360": "a000_007410",
    "2361": "a000_007410",
    "2362": "a000_007410",
    "2363": "a000_007410",
    "2400": "a000_007420",
    "2430": "a000_008700",
    "2431": "a000_008700",
    "2432": "a000_008700",
    "2433": "a000_008700",
    # Death + synthesized 2-frame corpse pose from last frame of 007600 (after Master.y -> Root.y)
    "2200": "a000_007600",
    "2201": "a000_007600",
    "2202": "a000_007600",
    "2203": "a000_007600",
    "2250": "__LAST_FRAME__:a000_007600",
    "2252": "__LAST_FRAME__:a000_007600",
    "2253": "__LAST_FRAME__:a000_007600",
    # Stage 1 test hammer attacks:
    # 3000 = a000_003012 (single hammer strike, 3.667s, hit 0.800->0.967)
    # 3001 = a000_003013 (double hammer strike, 5.100s, hits 1.367->1.500 & 2.433->2.600)
    "3000": "a000_003012",
    "3001": "a000_003013",
}

# Stage 1 TAE attack definitions: anim_id -> dict
STAGE1_ATTACK_SPECS = {
    3000: {
        "dur": 3.667,
        "hits": [(0.800, 0.967, 100)],
        "jt23": 3.200,
        "cancel": 3.500,
        "blend_end": 0.233,
        "hyper_armor": True,
    },
    3001: {
        "dur": 5.100,
        "hits": [(1.367, 1.500, 101), (2.433, 2.600, 102)],
        "jt23": 4.600,
        "cancel": 4.950,
        "blend_end": 0.233,
        "hyper_armor": True,
    },
}

# Hit reaction TAE timings: anim_id -> (cancel_start, clip_dur)
STAGE1_HIT_REACTIONS = {
    2000: (0.500, 1.000),
    2001: (0.500, 1.000),
    2002: (0.500, 1.000),
    2003: (0.500, 1.000),
    2010: (1.167, 1.967),
    2011: (1.167, 1.967),
    2012: (1.167, 1.967),
    2013: (1.167, 1.967),
    2020: (3.333, 3.633),
    2030: (2.667, 2.833),
    2040: (3.167, 3.500),
}
