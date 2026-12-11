"""Idempotent stomp & earth-spike hitbox patch for ported ER bosses (--in / --out).

Fixes P-10 for Godfrey (c4720) and Devonia (c5800), structured as a reusable spec table so
future ports using the same stomp + spike pattern (e.g. Crucible Knight Ordovis) only need
one entry in STOMP_SPECS.

What this touches (and ONLY this):
- AtkParam_Npc: foot-stomp melee rows only (hit0/hit1 geometry; leaves damage/poise/stamina intact).
- Bullet: stomp earth-spike chains only (velocity, gravityOutRange, life, silent-parent atk=0,
  chain-B final hop alignment, and one stationary tail-burst bullet per boss on hop5.HitBulletID).

Explicitly untouched:
- NpcParam, NpcThinkParam, SpEffectParam, BehaviorParam, AI/Lua, and Devonia's golden hammer
  shockwaves (Bullet 580003 / 580004).

Usage:
  python -B tools\\porty\\apply_stomp_gameparam.py --in <GameParam.parambnd.dcx> --out <GameParam.parambnd.dcx>
  python -B tools\\porty\\apply_stomp_gameparam.py --in <gp> --out <gp> --boss c4720 c5800
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, WS, load_soulsformats, open_param, read_binder, to_memory  # noqa: E402


def _resolve_sf_dir(sf_dir: Path | None) -> str | None:
    if sf_dir is not None:
        return str(sf_dir)
    local = REPO / "work" / "scratch" / "sf" / "pub"
    if local.is_dir():
        return str(local)
    fallback = WS / "ds1-elden-port" / "work" / "scratch" / "sf" / "pub"
    return str(fallback) if fallback.is_dir() else None


@dataclass(frozen=True)
class FootMeleeFix:
    atk_id: int
    dmy1: int
    dmy2: int
    radius: float


@dataclass(frozen=True)
class SpikeChainFix:
    parent_id: int
    hop_ids: tuple[int, ...]
    velocity: float
    gravity_out: float
    life: float
    parent_angle_xz: int
    hop_angle_xz: int
    # Optional per-hop overrides (e.g. align chain B hop4/hop5 with chain A)
    hop_overrides: dict[int, dict[str, float | int]]


@dataclass(frozen=True)
class TailRunSpec:
    bullet_id: int
    name: str
    template_id: int
    atk_id: int
    hit_radius: float
    velocity: float
    life: float
    angle_xz: int
    gravity_out: float


@dataclass(frozen=True)
class StompBossSpec:
    chr_id: str
    name_prefix: str
    foot_melee: tuple[FootMeleeFix, ...]
    chains: tuple[SpikeChainFix, ...]
    tail_run: TailRunSpec


# Reusable boss table (add Ordovis here once ported).
# Design basis (documented in gemini\kolce\HANDOFF.md):
# - ER Godfrey melee stomp (Atk 4720111/170/350) uses a single capsule r=0.50 m (shin-to-foot).
#   We anchor low along the sole (dmy 40->400 / 50->420) with r=0.65 m so the hitbox stays near
#   the floor instead of reaching hip/chest height like the old 1.85 m + 1.15 m spheres.
# - Devonia scaled consistently from Godfrey: low sole capsule dmy 31->420 with r=0.50 m (in ER
#   c5800 3003 had no melee stomp, only bullet wave, but player requested consistent scaled stomp).
# - ER spike wave speed is 40 m/s (0.25 s total for Godfrey, 0.22 s for Devonia). Old DSR chains ran
#   at 25/24 & 23/22 m/s (~0.33-0.40 s in-game). Bumping to 32/31 & 30/29 m/s with gOut=1250 keeps
#   the same ~3.6-4.1 m cone reach while accelerating the wave ~25% closer to ER cadence.
# - Jump-dodge clearance (verified in player test 2026-12-10): expanding spheres (hitRadiusMax=0.80-0.90 m)
#   and positive launch pitch (shootAngleXZ=+1..+2 deg) raised bullet capsules too high for jump-dodging.
#   We therefore force flat ground-hugging pitch (parent shootAngleXZ=-4, hops shootAngleXZ=0) and replace
#   the spherical tail burst with a low flat tail-run bullet (r=0.25 / 0.20 m, shootAngleXZ=-4, isPenetrateMap=1,
#   v=16 / 14 m/s, life=0.06 s -> ~0.84-0.96 m along the floor) so top of hitbox stays <= ~0.30 m.
# - life=0.12 s (down from 0.35 s) prevents stray carriers from flying >4 m past spikes on slopes/edges.
# - Silent parents (sfxId_Hit=-1) get atkId_Bullet=0 (matching ER 4720112/205800300) so no invisible hit
#   triggers ahead of the first spike cluster.
STOMP_SPECS: dict[str, StompBossSpec] = {
    "c4720": StompBossSpec(
        chr_id="c4720",
        name_prefix="c4720_",
        foot_melee=(
            FootMeleeFix(472003, 40, 400, 0.65),  # 3001 right-foot stomp
            FootMeleeFix(472009, 50, 420, 0.65),  # 3009 left-foot stomp
            FootMeleeFix(472032, 40, 400, 0.65),  # 3013 signature right-foot stomp
        ),
        chains=(
            SpikeChainFix(
                parent_id=472000,
                hop_ids=(472001, 472002, 472003, 472004, 472005),
                velocity=32.0,
                gravity_out=1250.0,
                life=0.12,
                parent_angle_xz=-4,
                hop_angle_xz=0,
                hop_overrides={},
            ),
            SpikeChainFix(
                parent_id=472010,
                hop_ids=(472011, 472012, 472013, 472014, 472015),
                velocity=31.0,
                gravity_out=1250.0,
                life=0.12,
                parent_angle_xz=-4,
                hop_angle_xz=0,
                hop_overrides={
                    472014: {"dist": 0.34},
                    472015: {"dist": 0.26},
                },
            ),
        ),
        tail_run=TailRunSpec(
            bullet_id=472006,
            name="c4720_stomp_wave_tail_run",
            template_id=11510,
            atk_id=472033,
            hit_radius=0.25,
            velocity=16.0,
            life=0.06,
            angle_xz=0,
            gravity_out=0.0,
        ),
    ),
    "c5800": StompBossSpec(
        chr_id="c5800",
        name_prefix="c5800_",
        foot_melee=(
            FootMeleeFix(580012, 31, 420, 0.50),  # 3003 left-foot stomp (bullet damage unchanged)
        ),
        chains=(
            SpikeChainFix(
                parent_id=580000,
                hop_ids=(580001, 580011, 580012, 580013, 580014),
                velocity=30.0,
                gravity_out=1250.0,
                life=0.12,
                parent_angle_xz=-4,
                hop_angle_xz=0,
                hop_overrides={},
            ),
            SpikeChainFix(
                parent_id=580002,
                hop_ids=(580021, 580022, 580023, 580024, 580025),
                velocity=29.0,
                gravity_out=1250.0,
                life=0.12,
                parent_angle_xz=-4,
                hop_angle_xz=0,
                hop_overrides={
                    580024: {"dist": 0.34},
                    580025: {"dist": 0.26},
                },
            ),
        ),
        tail_run=TailRunSpec(
            bullet_id=580016,
            name="c5800_stomp_wave_tail_run",
            template_id=11510,
            atk_id=580012,
            hit_radius=0.20,
            velocity=14.0,
            life=0.06,
            angle_xz=0,
            gravity_out=0.0,
        ),
    ),
}


def _set_cell(row, field: str, value) -> None:
    import System  # type: ignore

    cell = next((c for c in row.Cells if str(c.Def.InternalName) == field), None)
    if cell is None:
        raise KeyError(f"Row {int(row.ID)}: missing field {field}")
    t = str(cell.Def.DisplayType).lower()
    conv = {
        "s8": System.SByte,
        "u8": System.Byte,
        "s16": System.Int16,
        "u16": System.UInt16,
        "s32": System.Int32,
        "u32": System.UInt32,
        "f32": System.Single,
        "b32": System.Int32,
    }
    if t not in conv:
        raise TypeError(f"Row {int(row.ID)} field {field}: unsupported DisplayType {t}")
    cell.Value = conv[t](value)


def _check_owner(row, expected_prefix: str, table: str) -> None:
    name = str(row.Name or "")
    if name and not name.startswith(expected_prefix):
        raise RuntimeError(f"Foreign {table} ID collision at {int(row.ID)}: owned by {name!r}, expected {expected_prefix!r}")


def _upsert_bullet_clone(sf, param, src_id: int, new_id: int, name: str, owner_prefix: str, values: dict) -> str:
    src = next((r for r in param.Rows if int(r.ID) == src_id), None)
    if src is None:
        raise RuntimeError(f"Bullet template row {src_id} not found")
    action = "inserted"
    for r in [r for r in param.Rows if int(r.ID) == new_id]:
        _check_owner(r, owner_prefix, "Bullet")
        param.Rows.Remove(r)
        action = "updated"
    row = sf.PARAM.Row(src)
    row.ID = new_id
    row.Name = name
    for k, v in values.items():
        _set_cell(row, k, v)
    pos = next((i for i, r in enumerate(param.Rows) if int(r.ID) > new_id), param.Rows.Count)
    param.Rows.Insert(pos, row)
    return action


def apply_stomp_gameparam(in_path: Path, out_path: Path, bosses: list[str], sf_dir: Path | None = None) -> dict:
    assert in_path.is_file(), f"Missing input GameParam: {in_path}"
    sf = load_soulsformats(_resolve_sf_dir(sf_dir))
    bnd = read_binder(sf.BND3, str(in_path))
    f_atk, p_atk = open_param(sf, bnd, "AtkParam_Npc", "AtkParam")
    f_bul, p_bul = open_param(sf, bnd, "Bullet", "BulletParam")

    atk_by_id = {int(r.ID): r for r in p_atk.Rows}
    bul_by_id = {int(r.ID): r for r in p_bul.Rows}

    report: dict = {"in": str(in_path), "out": str(out_path), "bosses": {}}

    for boss_key in bosses:
        spec = STOMP_SPECS[boss_key]
        b_rep: dict = {"foot_melee": [], "chains": [], "tail_run": {}}

        # 1. Foot-stomp melee hitboxes (only hit0/hit1 geometry; damage/poise untouched)
        for fm in spec.foot_melee:
            if fm.atk_id not in atk_by_id:
                raise RuntimeError(f"{boss_key}: missing AtkParam_Npc row {fm.atk_id}")
            r = atk_by_id[fm.atk_id]
            _check_owner(r, spec.name_prefix, "AtkParam_Npc")
            _set_cell(r, "hit0_DmyPoly1", fm.dmy1)
            _set_cell(r, "hit0_DmyPoly2", fm.dmy2)
            _set_cell(r, "hit0_Radius", fm.radius)
            _set_cell(r, "hit0_hitType", 0)
            _set_cell(r, "hit1_DmyPoly1", -1)
            _set_cell(r, "hit1_DmyPoly2", -1)
            _set_cell(r, "hit1_Radius", 0.0)
            _set_cell(r, "hit1_hitType", 0)
            b_rep["foot_melee"].append({"atk_id": fm.atk_id, "dmy1": fm.dmy1, "dmy2": fm.dmy2, "r": fm.radius})

        # 2. Low flat tail-run bullet (closes dead tip of final spike cluster while keeping jump-dodge clearance)
        tr = spec.tail_run
        tr_action = _upsert_bullet_clone(
            sf,
            p_bul,
            tr.template_id,
            tr.bullet_id,
            tr.name,
            spec.name_prefix,
            {
                "atkId_Bullet": tr.atk_id,
                "sfxId_Bullet": -1,
                "sfxId_Hit": -1,
                "sfxId_Flick": -1,
                "life": tr.life,
                "dist": 0.0,
                "shootInterval": 0.0,
                "gravityInRange": 0.0,
                "gravityOutRange": tr.gravity_out,
                "initVellocity": tr.velocity,
                "maxVellocity": tr.velocity,
                "minVellocity": tr.velocity,
                "hitRadius": tr.hit_radius,
                "hitRadiusMax": -1.0,
                "spreadTime": 0.0,
                "dmgHitRecordLifeTime": 1.0,
                "HitBulletID": -1,
                "numShoot": 1,
                "homingAngle": 0,
                "shootAngle": 0,
                "shootAngleInterval": 0,
                "shootAngleXZ": tr.angle_xz,
                "lockShootLimitAng": 0,
                "isPenetrate": 1,
                "launchConditionType": 0,
                "EmittePosType": 2,
                "isPenetrateMap": 1,
                "isUseSharedHitList": 1,
            },
        )
        b_rep["tail_run"] = {"id": tr.bullet_id, "action": tr_action, "r": tr.hit_radius, "v": tr.velocity, "life": tr.life}

        # 3. Spike carrier chains (silent parent atk=0, accelerated v & gOut, flat pitch, short life, hop5 -> tail_run)
        bul_by_id = {int(r.ID): r for r in p_bul.Rows}
        for ch in spec.chains:
            for idx, bid in enumerate((ch.parent_id,) + ch.hop_ids):
                if bid not in bul_by_id:
                    raise RuntimeError(f"{boss_key}: missing Bullet row {bid}")
                r = bul_by_id[bid]
                _check_owner(r, spec.name_prefix, "Bullet")
                _set_cell(r, "initVellocity", ch.velocity)
                _set_cell(r, "maxVellocity", ch.velocity)
                _set_cell(r, "minVellocity", ch.velocity)
                _set_cell(r, "gravityOutRange", ch.gravity_out)
                _set_cell(r, "life", ch.life)
                _set_cell(r, "shootAngleXZ", ch.parent_angle_xz if idx == 0 else ch.hop_angle_xz)
                if idx == 0:
                    # Silent parent carrier (sfxId_Hit=-1): zero damage ahead of first spikes
                    _set_cell(r, "atkId_Bullet", 0)
                if bid in ch.hop_overrides:
                    for fk, fv in ch.hop_overrides[bid].items():
                        _set_cell(r, fk, fv)
                if bid == ch.hop_ids[-1]:
                    _set_cell(r, "HitBulletID", tr.bullet_id)
            b_rep["chains"].append({
                "parent": ch.parent_id,
                "hops": list(ch.hop_ids),
                "tail_run": tr.bullet_id,
                "v": ch.velocity,
                "gOut": ch.gravity_out,
                "life": ch.life,
                "pitch": f"parent={ch.parent_angle_xz}, hops={ch.hop_angle_xz}",
            })

        report["bosses"][boss_key] = b_rep

    f_atk.Bytes = to_memory(p_atk.Write())
    f_bul.Bytes = to_memory(p_bul.Write())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(out_path)

    # Readback verification
    chk = read_binder(sf.BND3, str(out_path))
    _, chk_atk = open_param(sf, chk, "AtkParam_Npc", "AtkParam")
    _, chk_bul = open_param(sf, chk, "Bullet", "BulletParam")
    atk_ids = [int(r.ID) for r in chk_atk.Rows]
    bul_ids = [int(r.ID) for r in chk_bul.Rows]
    assert len(atk_ids) == len(set(atk_ids)), "Duplicate AtkParam_Npc IDs!"
    assert len(bul_ids) == len(set(bul_ids)), "Duplicate Bullet IDs!"
    bul_map = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in chk_bul.Rows}
    atk_map = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in chk_atk.Rows}

    for boss_key in bosses:
        spec = STOMP_SPECS[boss_key]
        for fm in spec.foot_melee:
            a = atk_map[fm.atk_id]
            assert int(a["hit0_DmyPoly1"]) == fm.dmy1 and int(a["hit0_DmyPoly2"]) == fm.dmy2
            assert abs(float(a["hit0_Radius"]) - fm.radius) < 1e-4
            assert int(a["hit1_DmyPoly1"]) == -1 and abs(float(a["hit1_Radius"])) < 1e-4
        tr = spec.tail_run
        assert tr.bullet_id in bul_map
        assert abs(float(bul_map[tr.bullet_id]["hitRadius"]) - tr.hit_radius) < 1e-4
        assert float(bul_map[tr.bullet_id]["hitRadiusMax"]) < 0
        assert int(bul_map[tr.bullet_id]["EmittePosType"]) == 2
        for ch in spec.chains:
            assert int(bul_map[ch.parent_id]["atkId_Bullet"]) == 0
            assert int(bul_map[ch.parent_id]["shootAngleXZ"]) == ch.parent_angle_xz
            assert int(bul_map[ch.hop_ids[-1]]["HitBulletID"]) == tr.bullet_id
            for bid in ch.hop_ids:
                assert int(bul_map[bid]["shootAngleXZ"]) == ch.hop_angle_xz
            for bid in (ch.parent_id,) + ch.hop_ids:
                assert abs(float(bul_map[bid]["initVellocity"]) - ch.velocity) < 1e-3
                assert abs(float(bul_map[bid]["life"]) - ch.life) < 1e-4
    chk.Dispose()
    report["verified"] = True
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--boss", nargs="+", choices=sorted(STOMP_SPECS.keys()), default=sorted(STOMP_SPECS.keys()))
    ap.add_argument("--sf-dir", type=Path, default=None)
    args = ap.parse_args()
    res = apply_stomp_gameparam(args.in_path, args.out_path, args.boss, sf_dir=args.sf_dir)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
