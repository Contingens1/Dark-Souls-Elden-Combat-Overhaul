"""Idempotent GameParam patch for Devonia (c5800) & Godfrey (c4720) VFX polish (--in / --out).

Combines Stage 2b + Stage 3 cleanly and idempotently (works both on top of gemini/kolce and standalone):
1. Godfrey (c4720) wider & slightly longer stomp spike cone:
   - Opens cone from 48 deg (6 rays) to 70 deg (8 evenly interleaved rays every 10 deg: -35..+35).
   - Adds 6th hop (Bullet 472007 & 472016) + slightly longer hop dist (~5.2 m reach) -> tail_run 472006.
   - Upserts flat ground-hugging tail_run 472006 (r=0.25, v=18, life=0.065 -> 1.17 m, angXZ=0, gOut=0, isPenetrateMap=1).
   - Strictly preserves all gemini/kolce (848da23) jump-dodge vertical invariants (r=0.25, rMax=-1,
     parent angXZ=-4 deg, all hops angXZ=0 deg, parent atk=0, v=32/31, gOut=1250, life=0.12).
   - Leaves Devonia stomp bullets (580000..580025) 100% untouched.
2. Strong (f200000006) & light (f200000008) earth-impact VFX wiring:
   - Updates c4720 Bullet 472020 & 472022 -> sfxId_Bullet = 200000006.
   - Silences legacy collision dust 472024/472025/472026 -> sfxId_Hit = -1.
   - Upserts zero-damage stationary VFX-only bullets: 472027 (strong), 472028 (light),
     580017 (strong), 580018 (light) + BehaviorParam 247200415/416 & 258000340/341.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from porty_common import REPO, load_soulsformats, open_param, read_binder, to_memory  # noqa: E402

SFX_STRONG = 200000006
SFX_LIGHT = 200000008
SFX_GODFREY_STOMP = 200000007

GODFREY_CONE_SPEC = {
    "chain_a": {
        "velocity": 32.0,
        "gravity_out": 1250.0,
        "life": 0.12,
        "parent": {
            "id": 472000,
            "numShoot": 4,
            "shootAngle": -35,
            "shootAngleInterval": 20,  # -35, -15, +5, +25
            "shootAngleXZ": -4,
            "dist": 0.14,
            "atkId_Bullet": 0,
            "HitBulletID": 472001,
        },
        "hops": [
            {"id": 472001, "dist": 0.18, "shootAngle": 4,  "HitBulletID": 472002},
            {"id": 472002, "dist": 0.28, "shootAngle": -5, "HitBulletID": 472003},
            {"id": 472003, "dist": 0.22, "shootAngle": 5,  "HitBulletID": 472004},
            {"id": 472004, "dist": 0.30, "shootAngle": -4, "HitBulletID": 472005},
            {"id": 472005, "dist": 0.24, "shootAngle": 3,  "HitBulletID": 472007},
        ],
        "new_hop6": {
            "id": 472007,
            "name": "c4720_stomp_wave_a_hop6",
            "template_id": 472005,
            "dist": 0.24,
            "shootAngle": -3,
            "HitBulletID": 472006,
        },
    },
    "chain_b": {
        "velocity": 31.0,
        "gravity_out": 1250.0,
        "life": 0.12,
        "parent": {
            "id": 472010,
            "numShoot": 4,
            "shootAngle": -25,
            "shootAngleInterval": 20,  # -25, -5, +15, +35
            "shootAngleXZ": -4,
            "dist": 0.08,
            "atkId_Bullet": 0,
            "HitBulletID": 472011,
        },
        "hops": [
            {"id": 472011, "dist": 0.16, "shootAngle": -4, "HitBulletID": 472012},
            {"id": 472012, "dist": 0.32, "shootAngle": 5,  "HitBulletID": 472013},
            {"id": 472013, "dist": 0.28, "shootAngle": -5, "HitBulletID": 472014},
            {"id": 472014, "dist": 0.36, "shootAngle": 4,  "HitBulletID": 472015},
            {"id": 472015, "dist": 0.30, "shootAngle": -3, "HitBulletID": 472016},
        ],
        "new_hop6": {
            "id": 472016,
            "name": "c4720_stomp_wave_b_hop6",
            "template_id": 472015,
            "dist": 0.28,
            "shootAngle": 3,
            "HitBulletID": 472006,
        },
    },
    "tail_run": {
        "id": 472006,
        "name": "c4720_stomp_wave_tail_run",
        "template_id": 11510,
        "atkId_Bullet": 472033,
        "hitRadius": 0.25,
        "hitRadiusMax": -1.0,
        "velocity": 18.0,
        "life": 0.065,
        "shootAngleXZ": 0,
        "gravityOutRange": 0.0,
        "isPenetrateMap": 1,
    },
}

NEW_IMPACT_BULLETS = [
    (472027, "c4720_impact_vfx_strong", "c4720_", 472020, SFX_STRONG),
    (472028, "c4720_impact_vfx_light",  "c4720_", 472020, SFX_LIGHT),
    (580017, "c5800_impact_vfx_strong", "c5800_", 580003, SFX_STRONG),
    (580018, "c5800_impact_vfx_light",  "c5800_", 580003, SFX_LIGHT),
]

NEW_IMPACT_BEHAVIORS = [
    (247200415, "c4720_impact_vfx_strong", "c4720_", 247200410, 4720, 415, 472027),
    (247200416, "c4720_impact_vfx_light",  "c4720_", 247200410, 4720, 416, 472028),
    (258000340, "c5800_impact_vfx_strong", "c5800_", 258000310, 5800, 340, 580017),
    (258000341, "c5800_impact_vfx_light",  "c5800_", 258000310, 5800, 341, 580018),
]


def _resolve_sf_dir(sf_dir: Path | None) -> str:
    if sf_dir is not None:
        return str(sf_dir)
    for base in (REPO, Path(r"G:\Projekty\workspace\ds1-elden-port")):
        cand = base / "work" / "scratch" / "sf" / "pub"
        if cand.is_dir():
            return str(cand)
    return str(REPO / "work" / "scratch" / "sf" / "pub")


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
    cell.Value = conv[t](value)


def _check_owner(row, expected_prefix: str, table: str) -> None:
    name = str(row.Name or "")
    if name and not name.startswith(expected_prefix):
        raise RuntimeError(f"Foreign {table} ID collision at {int(row.ID)}: {name!r}")


def _upsert_row_clone(sf, param, src_id: int, new_id: int, name: str, owner_prefix: str, table: str, values: dict) -> str:
    src = next((r for r in param.Rows if int(r.ID) == src_id), None)
    if src is None:
        raise RuntimeError(f"{table} template row {src_id} not found")
    action = "inserted"
    for r in [r for r in param.Rows if int(r.ID) == new_id]:
        _check_owner(r, owner_prefix, table)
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


def _norm_cell_val(v):
    if hasattr(v, "Length") and hasattr(v, "__iter__") and not isinstance(v, (str, bytes)):
        return bytes(v)
    return v


def apply_efekty_gameparam(in_path: Path, out_path: Path, sf_dir: Path | None = None) -> dict:
    assert in_path.is_file(), f"Missing input GameParam: {in_path}"
    sf = load_soulsformats(_resolve_sf_dir(sf_dir))
    bnd = read_binder(sf.BND3, str(in_path))
    f_bul, p_bul = open_param(sf, bnd, "Bullet", "BulletParam")
    f_beh, p_beh = open_param(sf, bnd, "BehaviorParam", "BehaviorParam")

    # Snapshot Devonia stomp bullets (580000..580016, 580021..580025) to prove they stay untouched
    devonia_stomp_ids = set(range(580000, 580017)) | set(range(580021, 580026))
    devonia_before = {
        int(r.ID): [(str(c.Def.InternalName), _norm_cell_val(c.Value)) for c in r.Cells]
        for r in p_bul.Rows
        if int(r.ID) in devonia_stomp_ids
    }

    bul_by_id = {int(r.ID): r for r in p_bul.Rows}

    # --- Part A: Godfrey wider & longer 70-deg stomp cone (8 rays x 6 hops -> tail_run 472006) ---
    tr = GODFREY_CONE_SPEC["tail_run"]
    tr_act = _upsert_row_clone(
        sf, p_bul, tr["template_id"], tr["id"], tr["name"], "c4720_", "Bullet",
        {
            "atkId_Bullet": tr["atkId_Bullet"],
            "sfxId_Bullet": -1,
            "sfxId_Hit": -1,
            "sfxId_Flick": -1,
            "life": tr["life"],
            "dist": 0.0,
            "shootInterval": 0.0,
            "gravityInRange": 0.0,
            "gravityOutRange": tr["gravityOutRange"],
            "initVellocity": tr["velocity"],
            "maxVellocity": tr["velocity"],
            "minVellocity": tr["velocity"],
            "hitRadius": tr["hitRadius"],
            "hitRadiusMax": tr["hitRadiusMax"],
            "spreadTime": 0.0,
            "dmgHitRecordLifeTime": 1.0,
            "HitBulletID": -1,
            "numShoot": 1,
            "homingAngle": 0,
            "shootAngle": 0,
            "shootAngleInterval": 0,
            "shootAngleXZ": tr["shootAngleXZ"],
            "lockShootLimitAng": 0,
            "isPenetrate": 1,
            "launchConditionType": 0,
            "EmittePosType": 2,
            "isPenetrateMap": tr["isPenetrateMap"],
            "isUseSharedHitList": 1,
        },
    )
    bul_by_id = {int(r.ID): r for r in p_bul.Rows}

    cone_report = {}
    for cname in ("chain_a", "chain_b"):
        ch = GODFREY_CONE_SPEC[cname]
        v = ch["velocity"]
        g_out = ch["gravity_out"]
        life = ch["life"]

        ps = ch["parent"]
        pr = bul_by_id[ps["id"]]
        _check_owner(pr, "c4720_", "Bullet")
        for k in ("numShoot", "shootAngle", "shootAngleInterval", "shootAngleXZ", "dist", "atkId_Bullet", "HitBulletID"):
            _set_cell(pr, k, ps[k])
        for k in ("initVellocity", "maxVellocity", "minVellocity"):
            _set_cell(pr, k, v)
        _set_cell(pr, "gravityOutRange", g_out)
        _set_cell(pr, "life", life)
        _set_cell(pr, "hitRadius", 0.25)
        _set_cell(pr, "hitRadiusMax", -1.0)

        for hs in ch["hops"]:
            hr = bul_by_id[hs["id"]]
            _check_owner(hr, "c4720_", "Bullet")
            _set_cell(hr, "dist", hs["dist"])
            _set_cell(hr, "shootAngle", hs["shootAngle"])
            _set_cell(hr, "HitBulletID", hs["HitBulletID"])
            _set_cell(hr, "shootAngleXZ", 0)
            for k in ("initVellocity", "maxVellocity", "minVellocity"):
                _set_cell(hr, k, v)
            _set_cell(hr, "gravityOutRange", g_out)
            _set_cell(hr, "life", life)
            _set_cell(hr, "hitRadius", 0.25)
            _set_cell(hr, "hitRadiusMax", -1.0)
            _set_cell(hr, "sfxId_Hit", SFX_GODFREY_STOMP)

        nh = ch["new_hop6"]
        hop6_act = _upsert_row_clone(
            sf, p_bul, nh["template_id"], nh["id"], nh["name"], "c4720_", "Bullet",
            {
                "atkId_Bullet": 472033,
                "sfxId_Hit": SFX_GODFREY_STOMP,
                "dist": nh["dist"],
                "shootAngle": nh["shootAngle"],
                "shootAngleInterval": 0,
                "shootAngleXZ": 0,
                "HitBulletID": nh["HitBulletID"],
                "initVellocity": v,
                "maxVellocity": v,
                "minVellocity": v,
                "gravityOutRange": g_out,
                "life": life,
                "hitRadius": 0.25,
                "hitRadiusMax": -1.0,
                "EmittePosType": 2,
                "isPenetrateMap": 0,
                "isUseSharedHitList": 1,
            },
        )
        bul_by_id = {int(r.ID): r for r in p_bul.Rows}
        cone_report[cname] = {
            "rays_deg": [ps["shootAngle"] + i * ps["shootAngleInterval"] for i in range(ps["numShoot"])],
            "hop6_id": nh["id"],
            "hop6_action": hop6_act,
        }

    # --- Part B: Strong & light earth-impact VFX bullets and BehaviorParam rows ---
    for bid in (472020, 472022):
        assert bid in bul_by_id, f"Missing c4720 Bullet {bid}"
        _check_owner(bul_by_id[bid], "c4720_", "Bullet")
        _set_cell(bul_by_id[bid], "sfxId_Bullet", SFX_STRONG)

    for bid in (472024, 472025, 472026):
        if bid in bul_by_id:
            _check_owner(bul_by_id[bid], "c4720_", "Bullet")
            _set_cell(bul_by_id[bid], "sfxId_Hit", -1)

    impact_bul_actions = {}
    for new_id, name, prefix, tmpl_id, sfx_id in NEW_IMPACT_BULLETS:
        act = _upsert_row_clone(
            sf, p_bul, tmpl_id, new_id, name, prefix, "Bullet",
            {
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
            },
        )
        impact_bul_actions[new_id] = {"name": name, "sfx": sfx_id, "action": act}

    impact_beh_actions = {}
    for row_id, name, prefix, tmpl_id, var_id, judge_id, bul_id in NEW_IMPACT_BEHAVIORS:
        act = _upsert_row_clone(
            sf, p_beh, tmpl_id, row_id, name, prefix, "BehaviorParam",
            {
                "variationId": var_id,
                "behaviorJudgeId": judge_id,
                "refType": 1,
                "refId": bul_id,
            },
        )
        impact_beh_actions[row_id] = {"name": name, "judge": judge_id, "bullet": bul_id, "action": act}

    f_bul.Bytes = to_memory(p_bul.Write())
    f_beh.Bytes = to_memory(p_beh.Write())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(out_path)

    # Readback & invariant checks
    chk = read_binder(sf.BND3, str(out_path))
    _, chk_bul = open_param(sf, chk, "Bullet", "BulletParam")
    _, chk_beh = open_param(sf, chk, "BehaviorParam", "BehaviorParam")
    bids = [int(r.ID) for r in chk_bul.Rows]
    hids = [int(r.ID) for r in chk_beh.Rows]
    assert len(bids) == len(set(bids)), "Duplicate Bullet IDs!"
    assert len(hids) == len(set(hids)), "Duplicate BehaviorParam IDs!"

    devonia_after = {
        int(r.ID): [(str(c.Def.InternalName), _norm_cell_val(c.Value)) for c in r.Cells]
        for r in chk_bul.Rows
        if int(r.ID) in devonia_stomp_ids
    }
    assert devonia_before == devonia_after, "Devonia stomp bullets were unexpectedly modified!"

    bmap = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in chk_bul.Rows}
    hmap = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in chk_beh.Rows}

    for pid in (472000, 472010):
        assert int(bmap[pid]["atkId_Bullet"]) == 0
        assert int(bmap[pid]["numShoot"]) == 4
        assert int(bmap[pid]["shootAngleXZ"]) == -4
        assert abs(float(bmap[pid]["hitRadius"]) - 0.25) < 1e-4
    for hid in (472001, 472002, 472003, 472004, 472005, 472007, 472011, 472012, 472013, 472014, 472015, 472016):
        assert int(bmap[hid]["shootAngleXZ"]) == 0
        assert abs(float(bmap[hid]["hitRadius"]) - 0.25) < 1e-4
        assert int(bmap[hid]["sfxId_Hit"]) == SFX_GODFREY_STOMP
    assert int(bmap[472007]["HitBulletID"]) == 472006
    assert int(bmap[472016]["HitBulletID"]) == 472006
    assert int(bmap[472020]["sfxId_Bullet"]) == SFX_STRONG
    assert int(bmap[472022]["sfxId_Bullet"]) == SFX_STRONG
    for new_id, _, _, _, sfx_id in NEW_IMPACT_BULLETS:
        assert int(bmap[new_id]["atkId_Bullet"]) == 0
        assert int(bmap[new_id]["sfxId_Bullet"]) == sfx_id
    for row_id, _, _, _, _, judge_id, bul_id in NEW_IMPACT_BEHAVIORS:
        assert int(hmap[row_id]["behaviorJudgeId"]) == judge_id
        assert int(hmap[row_id]["refId"]) == bul_id
    chk.Dispose()

    return {
        "in": str(in_path),
        "out": str(out_path),
        "godfrey_cone": cone_report,
        "tail_run_action": tr_act,
        "impact_bullets": impact_bul_actions,
        "impact_behaviors": impact_beh_actions,
        "verified": True,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--sf-dir", type=Path, default=None)
    args = ap.parse_args()
    res = apply_efekty_gameparam(args.in_path, args.out_path, sf_dir=args.sf_dir)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
