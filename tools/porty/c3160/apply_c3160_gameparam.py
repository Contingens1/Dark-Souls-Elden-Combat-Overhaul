"""Idempotent GameParam step (--in / --out) for Dragonslayer Armour (c3160, DS3 -> DSR).

Adds:
- NpcParam 316000 (boss poise spEffectID0=5335, spEffectID1=5360, superArmorDurability=300, weight=500, greatshield guard)
- NpcThinkParam 316000
- 12 AtkParam_Npc rows (316000..316011) matching all 12 v1 attacks
- 12 melee BehaviorParam rows (variationId=31600, behaviorJudgeId=10..200)
- 4 zero-damage stationary VFX-only Bullets (316001..316004) + BehaviorParam (judge 415..418):
    - 316001 / judge 415 -> f200000006 (reusable strong earth dust + 3D/2D rock debris)
    - 316002 / judge 416 -> f200000008 (reusable light earth dust + 3D/2D rock debris)
    - 316003 / judge 417 -> f200000141 (Falling Bolt vertical 3D lightning slam)
    - 316004 / judge 418 -> f200000142 (Electric burst + 3D arcs)

Aborts on ID collision with any non-c3160 row; byte-idempotent on re-run.
Area scaling (spEffectID4), souls, and turn tuning are finalized downstream by tools/porty/apply_balans.py.

  python -B tools\\porty\\c3160\\apply_c3160_gameparam.py --in <GameParam> --out <GameParam>
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

PORTY_DIR = Path(__file__).resolve().parents[1]
if str(PORTY_DIR) not in sys.path:
    sys.path.insert(0, str(PORTY_DIR))

from porty_common import load_soulsformats, open_param, read_binder, to_memory  # noqa: E402

NPC_ID = 316000
THINK_ID = 316000
BEHAVIOR_VAR_ID = 31600

# Zero-damage stationary VFX-only bullets (same ground-impact pattern as apply_efekty_gameparam.py)
VFX_BULLET_SPECS: tuple[tuple[int, int, str, int], ...] = (
    (316001, 415, "c3160_vfx_earth_strong",    200000006),
    (316002, 416, "c3160_vfx_earth_light",     200000008),
    (316003, 417, "c3160_vfx_lightning_slam",  200000141),
    (316004, 418, "c3160_vfx_lightning_burst", 200000142),
)

# Hitboxes strictly on R_Weapon001 (greataxe) or L_Weapon001 (greatshield) — never spanning to opposite hand
AXE_HITBOXES = (
    (15, 14, 0.42),
    (10, 12, 0.40),
    (11, 1, 0.30),
    (-1, -1, 0.0),
)
SHIELD_HITBOXES = (
    (801, 805, 0.70),
    (803, 807, 0.60),
    (20, 800, 0.60),
    (-1, -1, 0.0),
)
SHIELD_SLAM_HITBOXES = (
    (800, -1, 1.50),
    (801, 805, 0.75),
    (803, 807, 0.65),
    (-1, -1, 0.0),
)
SHIELD_WIDE_HITBOXES = (
    (801, 805, 0.85),
    (803, 807, 0.70),
    (20, 800, 0.70),
    (-1, -1, 0.0),
)


@dataclass(frozen=True)
class AtkRowSpec:
    atk_id: int
    judge_id: int
    name: str
    atk_phys: int
    atk_thun: int
    atk_stam: int
    atk_sa: int
    dmg_level: int
    knockback: float
    hitboxes: tuple[tuple[int, int, float], ...]


V1_ATK_SPECS: tuple[AtkRowSpec, ...] = (
    AtkRowSpec(316000, 10,  "c3160_a3000_axe_lunge",      192, 192, 120, 65, 5, 1.8, AXE_HITBOXES),
    AtkRowSpec(316001, 20,  "c3160_a3001_axe_slash",      179, 148, 85,  45, 3, 0.7, AXE_HITBOXES),
    AtkRowSpec(316002, 30,  "c3160_a3002_axe_combo",      148, 148, 85,  45, 3, 0.7, AXE_HITBOXES),
    AtkRowSpec(316003, 40,  "c3160_a3003_axe_sweep",      179, 148, 85,  45, 3, 0.7, AXE_HITBOXES),
    AtkRowSpec(316004, 50,  "c3160_a3004_shield_bash",    216, 0,   172, 80, 5, 2.0, SHIELD_HITBOXES),
    AtkRowSpec(316005, 60,  "c3160_a3005_turn_axe",       154, 154, 85,  45, 3, 0.7, AXE_HITBOXES),
    AtkRowSpec(316006, 70,  "c3160_a3006_turn_shield",    208, 0,   140, 65, 3, 1.0, SHIELD_HITBOXES),
    AtkRowSpec(316007, 120, "c3160_a3015_shield_charge",  345, 0,   172, 95, 5, 2.5, SHIELD_HITBOXES),
    AtkRowSpec(316008, 140, "c3160_a3017_shield_slam",    251, 0,   172, 85, 5, 1.5, SHIELD_SLAM_HITBOXES),
    AtkRowSpec(316009, 170, "c3160_a3020_shield_sweep",   166, 0,   120, 65, 3, 1.8, SHIELD_HITBOXES),
    AtkRowSpec(316010, 190, "c3160_a3022_guard_counter",  192, 0,   150, 75, 5, 2.5, SHIELD_WIDE_HITBOXES),
    AtkRowSpec(316011, 200, "c3160_a3023_heavy_axe",      251, 192, 160, 90, 5, 2.8, AXE_HITBOXES),
)


class CollisionError(RuntimeError):
    pass


def _beh_id(judge_id: int) -> int:
    return 200000000 + BEHAVIOR_VAR_ID * 1000 + judge_id


def _set_param_value(cell, value: Any) -> None:
    import System  # type: ignore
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
            raise KeyError(f"Row {int(row.ID)}: missing field {k!r}")
        _set_param_value(cells[k], v)


def _clone_or_replace_own_row(sf, param, pname: str, src_id: int, new_id: int, name: str):
    existing = next((r for r in param.Rows if int(r.ID) == new_id), None)
    if existing is not None:
        ename = str(existing.Name or "")
        if not ename.startswith("c3160_"):
            raise CollisionError(f"ID collision in {pname}: row {new_id} already owned by {ename!r}")
        param.Rows.Remove(existing)

    src = next(r for r in param.Rows if int(r.ID) == src_id)
    row = sf.PARAM.Row(src)
    row.ID = new_id
    row.Name = name
    pos = next((i for i, r in enumerate(param.Rows) if int(r.ID) > new_id), param.Rows.Count)
    param.Rows.Insert(pos, row)
    return row


def apply_gameparam(in_path: Path, out_path: Path, sf_dir: Path | None = None) -> dict:
    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    bnd = read_binder(sf.BND3, str(in_path))

    # 1. NpcParam 316000 (cloned from Kiln Black Knight 279050, upgraded to Boss Poise)
    f_npc, npc = open_param(sf, bnd, "NpcParam", "NpcParam")
    r_npc = _clone_or_replace_own_row(sf, npc, "NpcParam", 279050, NPC_ID, "c3160_Dragonslayer_Armour")
    _edit_param_row(r_npc, {
        "behaviorVariationId": BEHAVIOR_VAR_ID,
        "normalChangeTexChrId": -1,
        "itemLotId_1": -1,
        "hp": 600,
        "getSoul": 8000,
        "superArmorDurability": 300,
        "superArmorRecoverCorrection": -0.5,
        "weight": 500,
        "hitHeight": 3.00,
        "hitRadius": 0.85,
        "turnVellocity": 140.0,
        "animIdOffset": 0,
        "modelDispMask0": 1,
        "modelDispMask1": 0,
        "physGuardCutRate": 95.0,
        "thunGuardCutRate": 95.0,
        "guardLevel": 3,
        "spEffectID0": 5335,
        "spEffectID1": 5360,
        "spEffectID2": -1,
        "spEffectID4": 7015,  # overwritten by apply_balans.py to target region (7005 in Undead Parish)
        "spEffectID7": 71110,
    })
    f_npc.Bytes = to_memory(npc.Write())

    # 2. NpcThinkParam 316000 (cloned from 279000)
    f_thk, thk = open_param(sf, bnd, "NpcThinkParam", "NpcThinkParam")
    r_thk = _clone_or_replace_own_row(sf, thk, "NpcThinkParam", 279000, THINK_ID, "c3160_Dragonslayer_Armour")
    _edit_param_row(r_thk, {
        "logicId": 10000,
        "battleGoalID": 316000,
        "nearDist": 3.5,
        "midDist": 6.5,
        "farDist": 12.0,
        "outDist": 24.0,
        "eye_dist": 28,
        "ear_dist": 14,
    })
    f_thk.Bytes = to_memory(thk.Write())

    # 3. 12 AtkParam_Npc rows (316000..316011) + 12 melee BehaviorParam rows
    f_atk, atk = open_param(sf, bnd, "AtkParam_Npc", "AtkParam")
    f_beh, beh = open_param(sf, bnd, "BehaviorParam", "BehaviorParam")

    added_atk_ids = []
    added_beh_ids = []
    for sp in V1_ATK_SPECS:
        r_atk = _clone_or_replace_own_row(sf, atk, "AtkParam_Npc", 279000, sp.atk_id, sp.name)
        vals: dict[str, Any] = {
            "atkPhys": sp.atk_phys,
            "atkMag": 0,
            "atkFire": 0,
            "atkThun": sp.atk_thun,
            "atkStam": sp.atk_stam,
            "guardAtkRate": sp.atk_stam,
            "atkSuperArmor": sp.atk_sa,
            "dmgLevel": sp.dmg_level,
            "knockbackDist": sp.knockback,
        }
        for i, (d1, d2, rad) in enumerate(sp.hitboxes):
            vals[f"hit{i}_DmyPoly1"] = d1
            vals[f"hit{i}_DmyPoly2"] = d2
            vals[f"hit{i}_Radius"] = rad
            vals[f"hit{i}_hitType"] = 0
        _edit_param_row(r_atk, vals)
        added_atk_ids.append(sp.atk_id)

        bid = _beh_id(sp.judge_id)
        r_beh = _clone_or_replace_own_row(sf, beh, "BehaviorParam", 227900100, bid, sp.name)
        _edit_param_row(r_beh, {
            "variationId": BEHAVIOR_VAR_ID,
            "behaviorJudgeId": sp.judge_id,
            "refType": 0,
            "refId": sp.atk_id,
            "category": 6,
        })
        added_beh_ids.append(bid)

    f_atk.Bytes = to_memory(atk.Write())

    # 4. 4 zero-damage stationary VFX-only Bullets (316001..316004) + BehaviorParam (judge 415..418)
    f_bul, bul = open_param(sf, bnd, "Bullet", "BulletParam")
    added_bul_ids = []
    for bul_id, judge_id, bname, sfx_id in VFX_BULLET_SPECS:
        r_bul = _clone_or_replace_own_row(sf, bul, "Bullet", 11510, bul_id, bname)
        _edit_param_row(r_bul, {
            "atkId_Bullet": 0,
            "sfxId_Bullet": sfx_id,
            "sfxId_Hit": -1,
            "sfxId_Flick": -1,
            "HitBulletID": -1,
            "life": 0.12,
            "dist": 0.0,
            "shootInterval": 0.0,
            "gravityInRange": 0.0,
            "gravityOutRange": 0.0,
            "initVellocity": 0.0,
            "maxVellocity": 0.0,
            "minVellocity": 0.0,
            "hitRadius": 0.01,
            "hitRadiusMax": -1.0,
            "spreadTime": 0.0,
            "numShoot": 1,
            "homingAngle": 0,
            "shootAngle": 0,
            "shootAngleInterval": 0,
            "shootAngleXZ": 0,
            "lockShootLimitAng": 0,
            "EmittePosType": 0,
            "isPenetrate": 1,
            "isPenetrateMap": 1,
            "isUseSharedHitList": 1,
        })
        added_bul_ids.append(bul_id)

        bid = _beh_id(judge_id)
        r_beh = _clone_or_replace_own_row(sf, beh, "BehaviorParam", 227900100, bid, bname)
        _edit_param_row(r_beh, {
            "variationId": BEHAVIOR_VAR_ID,
            "behaviorJudgeId": judge_id,
            "refType": 1,
            "refId": bul_id,
            "category": 6,
        })
        added_beh_ids.append(bid)

    f_bul.Bytes = to_memory(bul.Write())
    f_beh.Bytes = to_memory(beh.Write())

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp_out))
    bnd.Dispose()
    tmp_out.replace(out_path)

    # Readback verification
    chk_bnd = read_binder(sf.BND3, str(out_path))
    counts = {}
    for pname, dname, expected_ids in (
        ("NpcParam", "NpcParam", [NPC_ID]),
        ("NpcThinkParam", "NpcThinkParam", [THINK_ID]),
        ("AtkParam_Npc", "AtkParam", added_atk_ids),
        ("Bullet", "BulletParam", added_bul_ids),
        ("BehaviorParam", "BehaviorParam", added_beh_ids),
    ):
        _, p = open_param(sf, chk_bnd, pname, dname)
        ids = {int(r.ID) for r in p.Rows}
        for eid in expected_ids:
            assert eid in ids, f"Readback missing {pname} ID {eid}"
        counts[pname] = len(ids)
    chk_bnd.Dispose()

    return {
        "in": str(in_path),
        "out": str(out_path),
        "bytes": out_path.stat().st_size,
        "added_ids": {
            "NpcParam": NPC_ID,
            "NpcThinkParam": THINK_ID,
            "AtkParam_Npc": added_atk_ids,
            "Bullet": added_bul_ids,
            "BehaviorParam": added_beh_ids,
        },
        "row_counts": counts,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--sf-dir", type=Path, default=None)
    args = ap.parse_args()
    try:
        rep = apply_gameparam(
            args.in_path.resolve(),
            args.out_path.resolve(),
            args.sf_dir.resolve() if args.sf_dir else None,
        )
    except CollisionError as exc:
        print(f"ERROR (collision): {exc}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
