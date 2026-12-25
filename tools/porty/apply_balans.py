"""Idempotent balance step for ported field bosses (run it LAST in the GameParam chain, after the apply_*gameparam steps).

Why: ports carry spEffectID4 = 7015 (late-game area scaling: HP x2.7, damage x2.5, defence x3.0). In Sen's Fortress and
Anor Londo the vanilla enemies use 7009 (HP x2.0, dmg x1.9, def x2.33) and 7010 (x2.1, x2.0, x2.46), so re-pointing the
scaling effect is the game's own way to make the boss fit the region without touching the ported attack rows.
Accepted balance values (BALANCE) and optional extra trims --hp-factor-<port>, --atk-factor-<port> are absolute against --src (the
ports' rows before this step), so re-running gives the same bytes.

Only the NpcParam row of each port (spEffectID4, hp, defences, getSoul) and its AtkParam_Npc rows (atkPhys/atkMag/atkFire/atkThun)
are written. Every other row stays byte-identical.

  python -B tools\\porty\\apply_balans.py --in <GameParam> --out <GameParam> [--src <finished GameParam of the ports>]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, load_soulsformats, open_param, read_binder, to_memory  # noqa: E402

DEFAULT_SRC = REPO / r"gemini\goldfrey_port\poc_mod\files\param\GameParam\GameParam.parambnd.dcx"  # has c4720 and c5800

# port: (NpcParam id, AtkParam_Npc id range, area scaling SpEffect)
PORTS = {
    "c4050": (405000, (405000, 405014), 7004),  # Kaiden, Undead Burg since 0.6 (move_kaiden.py): scaling of the Burg Black Knight; strength see BALANCE
    "c4720": (472000, (472000, 472034), 7010),  # Godfrey, Anor Londo: vanilla enemies there use 7010
    "c5800": (580000, (580000, 580015), 7009),  # Devonia, Sen's Fortress: vanilla enemies there use 7009
    # Ordovis, Darkroot Garden: every vanilla enemy within 23-34 m of his spot (c2330 233001) and the whole area group up to
    # Sif (38 enemies, work/analizy/ordovis_scalenie/scaling_groups.py) uses 7011 (HP x2.2, dmg x2.1, def x2.6)
    "c5810": (581000, (581100, 581331), 7011),
    # Dragonslayer Armour, Undead Parish Hellkite bridge (m10_01_00_00): bridge hollows / Gargoyles use 7003 (x1.2),
    # Burg Black Knight uses 7004 (x1.4), Parish tower Black Knight (279001) uses 7005 (HP x1.5, dmg x1.5, def x1.8).
    # 7005 puts c3160 slightly above area scale as a demanding main-path miniboss/boss (~900 HP with 95% greatshield).
    "c3160": (316000, (316000, 316011), 7005),
}
# Kaiden is an elite, the counterpart of a Black Knight in lighter armour (player, 2026-12-23): he may hit hard but takes a lot of
# damage. NpcParam fields and the attack factor against --src. His rows came with the Black Knight's defences (128 / 85 / 95 / 106);
# these are the hollow soldier's (NpcParam 254000). In the Kiln he had hp 650 and x1.5 (accepted 2026-12-24). In Undead Burg
# (player, 2026-12-25: "nie pasuje do Kiln") x1.2 gives the blows of the Burg Black Knight: 27 / 38 % of the health at SL 25, and
# hp 550 (a guess) 7 Claymore +5 hits against his 6 (work/analizy/balans/kaiden_burg2.py). No respawn and no drop of his own, like
# the Black Knights: the reward comes from the map event (move_kaiden.py).
BALANCE = {
    "c4050": ({"hp": 550, "def_phys": 85, "def_mag": 64, "def_fire": 60, "def_thunder": 64, "itemLotId_1": -1, "disableRespawn": 1}, 1.2),
}
# P-11 poise overrides (player decision 2026-12-10): boss-grade poise durability, recovery correction, and SA damage-anim effects.
# Devonia previously had knight effects (spEffectID0=0, spEffectID1=5364) which allowed flinch on heavy hits even with poise > 0.
POISE_DEFAULTS = {
    "c4720": {"superArmorDurability": 300, "superArmorRecoverCorrection": -0.5},
    # Devonia: 280 poise (player decision 2026-12-11) + moderate turnVellocity boost (130 -> 160 deg/s)
    # so she tracks circling players smoothly without looking unnaturally fast.
    "c5800": {"superArmorDurability": 280, "superArmorRecoverCorrection": -0.5, "spEffectID0": 5333, "spEffectID1": 5360,
              "turnVellocity": 160.0},
    "c3160": {"superArmorDurability": 300, "superArmorRecoverCorrection": -0.5, "spEffectID0": 5335, "spEffectID1": 5360,
              "turnVellocity": 140.0},
}
# P-2 NpcThinkParam overrides: boss-grade awareness (nose_dist=100, BattleStartDist=40, immediate Find/Caution)
# so Devonia reacts smoothly when the player climbs the roof stairs instead of idling then snapping into an attack,
# while keeping finite backhomeDist for field bosses.
THINK_DEFAULTS = {
    "c4720": {"nose_dist": 100, "BattleStartDist": 40, "goalAction_ToCaution": 2, "goalAction_ToFind": 2, "farDist": 18.0, "outDist": 30.0},
    # Devonia: tight backhomeDist (11 m from roof spawn) keeps her from chasing onto the stairs past the player's roof line (78.33, 67.00, 291.66).
    "c5800": {"nose_dist": 100, "BattleStartDist": 40, "goalAction_ToCaution": 2, "goalAction_ToFind": 2,
              "outDist": 28.0, "backhomeDist": 11, "maxBackhomeDist": 16},
    # Dragonslayer Armour (m10_01 bridge): keep moderate LOS/battle range (40/35 m) so c3160 engages cleanly
    # around the bridge midpoint without pathfinding into the side walls across the 70+ m span.
    "c3160": {"eye_dist": 40, "nose_dist": 35, "BattleStartDist": 35, "goalAction_ToCaution": 2, "goalAction_ToFind": 2,
              "outDist": 32.0},
}
ATK_FIELDS = ("atkPhys", "atkMag", "atkFire", "atkThun")
# Godfrey c4720 axe hitbox fix: all 29 axe AtkParam_Npc rows (identified by hit0=(300,301) on L_Axe)
# originally bridged hit2 (dmy 14 L_Axe -> dmy 2 L_Hand) and hit3 (dmy 1 R_Hand -> dmy 2 L_Hand).
# Whenever Godfrey releases the axe with his left hand (e.g. 3007 drag-slam, 3016 axe throw), that
# stretched a live 1 m hitbox across his empty left hand. Keep the shaft capsule strictly on L_Axe
# (dmy 300 -> dmy 15, shaft bottom) and clear hit3 completely.
C4720_AXE_SHAFT_FIX = {
    "hit2_DmyPoly1": 300,
    "hit2_DmyPoly2": 15,
    "hit2_Radius": 0.32,
    "hit3_DmyPoly1": -1,
    "hit3_DmyPoly2": -1,
    "hit3_Radius": 0.0,
}


def _set(sf, row, field: str, value) -> None:
    import System  # type: ignore
    cell = next(c for c in row.Cells if str(c.Def.InternalName) == field)
    conv = {"s8": System.SByte, "u8": System.Byte, "s16": System.Int16, "u16": System.UInt16,
            "s32": System.Int32, "u32": System.UInt32, "f32": System.Single}
    t = str(cell.Def.DisplayType).lower()
    if t not in conv:
        raise TypeError(f"{field}: unsupported type {t}")
    cell.Value = conv[t](value)


def _get(row, field: str):
    return next(c for c in row.Cells if str(c.Def.InternalName) == field).Value


def apply_balans(in_path: Path, out_path: Path, src_path: Path, hp_factor: dict, atk_factor: dict, souls: dict,
                 poise: dict | None = None, sf_dir: Path | None = None, only: list | None = None) -> dict:
    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    src = read_binder(sf.BND3, str(src_path))
    base = read_binder(sf.BND3, str(in_path))
    report: dict = {"in": str(in_path), "out": str(out_path), "ports": {}}

    sf_npc, sp_npc = open_param(sf, src, "NpcParam", "NpcParam")
    src_npc = {int(r.ID): r for r in sp_npc.Rows}
    bf_npc, bp_npc = open_param(sf, base, "NpcParam", "NpcParam")
    base_npc = {int(r.ID): r for r in bp_npc.Rows}
    _, sp_atk = open_param(sf, src, "AtkParam_Npc", "AtkParam")
    src_atk = {int(r.ID): r for r in sp_atk.Rows}
    bf_atk, bp_atk = open_param(sf, base, "AtkParam_Npc", "AtkParam")
    base_atk = {int(r.ID): r for r in bp_atk.Rows}
    bf_thk, bp_thk = open_param(sf, base, "NpcThinkParam", "NpcThinkParam")
    base_thk = {int(r.ID): r for r in bp_thk.Rows}

    for port, (npc_id, (lo, hi), area_sp) in PORTS.items():
        if only and port not in only:
            continue
        if npc_id not in base_npc:
            report["ports"][port] = "NpcParam row missing in --in: skipped"
            continue
        s, b = src_npc[npc_id], base_npc[npc_id]
        fixed, atk_base = BALANCE.get(port, ({}, 1.0))
        hp = int(round(int(fixed.get("hp", _get(s, "hp"))) * hp_factor.get(port, 1.0)))
        atk_k = atk_base * atk_factor.get(port, 1.0)
        _set(sf, b, "spEffectID4", area_sp)
        for f, v in {**fixed, "hp": hp}.items():
            _set(sf, b, f, v)
        if port in souls:
            _set(sf, b, "getSoul", souls[port])
        p_cfg = dict(POISE_DEFAULTS.get(port, {}))
        if poise and port in poise:
            p_cfg["superArmorDurability"] = int(poise[port])
        for pf, pv in p_cfg.items():
            _set(sf, b, pf, pv)
        n = 0
        axe_fixed = 0
        for rid in range(lo, hi + 1):
            if rid in base_atk and rid in src_atk:
                for f in ATK_FIELDS:
                    _set(sf, base_atk[rid], f, int(round(int(_get(src_atk[rid], f)) * atk_k)))
                if (port == "c4720"
                        and int(_get(base_atk[rid], "hit0_DmyPoly1")) == 300
                        and int(_get(base_atk[rid], "hit0_DmyPoly2")) == 301):
                    for hf, hv in C4720_AXE_SHAFT_FIX.items():
                        _set(sf, base_atk[rid], hf, hv)
                    axe_fixed += 1
                n += 1
        thk_applied = {}
        if npc_id in base_thk and port in THINK_DEFAULTS:
            tb = base_thk[npc_id]
            for tf, tv in THINK_DEFAULTS[port].items():
                _set(sf, tb, tf, tv)
                thk_applied[tf] = tv
        report["ports"][port] = {"sp4": area_sp, "hp": hp, "getSoul": int(_get(b, "getSoul")),
                                 "poise": int(_get(b, "superArmorDurability")),
                                 "sa_rec": round(float(_get(b, "superArmorRecoverCorrection")), 2),
                                 "sp0": int(_get(b, "spEffectID0")), "sp1": int(_get(b, "spEffectID1")),
                                 "think": thk_applied,
                                 "atk_rows": n, "axe_hitbox_fixed": axe_fixed, "atk_factor": atk_k}

    bf_npc.Bytes = to_memory(bp_npc.Write())
    bf_atk.Bytes = to_memory(bp_atk.Write())
    bf_thk.Bytes = to_memory(bp_thk.Write())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    base.Write(str(tmp))
    base.Dispose()
    src.Dispose()
    tmp.replace(out_path)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC)
    ap.add_argument("--sf-dir", type=Path, default=None)
    ap.add_argument("--only", action="append", choices=list(PORTS), help="change only this port (e.g. on an already built GameParam)")
    for p in PORTS:
        ap.add_argument(f"--hp-factor-{p}", type=float, default=1.0)
        ap.add_argument(f"--atk-factor-{p}", type=float, default=1.0)
        ap.add_argument(f"--souls-{p}", type=int, default=None)
        ap.add_argument(f"--poise-{p}", type=int, default=None)
    a = ap.parse_args()
    hpf = {p: getattr(a, f"hp_factor_{p}") for p in PORTS}
    atkf = {p: getattr(a, f"atk_factor_{p}") for p in PORTS}
    souls = {p: getattr(a, f"souls_{p}") for p in PORTS if getattr(a, f"souls_{p}") is not None}
    poise = {p: getattr(a, f"poise_{p}") for p in PORTS if getattr(a, f"poise_{p}") is not None}
    print(json.dumps(apply_balans(a.in_path, a.out_path, a.src, hpf, atkf, souls, poise=poise,
                                  sf_dir=a.sf_dir.resolve() if a.sf_dir else None, only=a.only), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
