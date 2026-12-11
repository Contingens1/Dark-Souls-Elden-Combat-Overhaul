"""Share the latest approved Devonia (c5800) stomp and ground-impact VFX/bullets with Ordovis (c5810).

Sources (read-only):
- Stomp & impact FFX/TPF/FLVER: gemini/efekty/poc_mod/files_3/sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx
  (Devonia Stage 2a v2 spikes f200000001 + Stage 3 impacts f200000006 strong / f200000008 light).
- Stomp Bullet chains & tail_run: gemini/kolce/poc_mod/files/param/GameParam/GameParam.parambnd.dcx
  (approved gemini/kolce @ 848da23 jump-dodgeable ground-hugging chains A/B + tail_run 580016).
"""
from __future__ import annotations

import hashlib
import ntpath
import struct
from pathlib import Path

from ordovis_spec import GOAL_ID, GP_PATH, TARGET_CHR

SFX_PATH = Path("sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx")
VFX_SOURCE_PACK = Path("gemini/efekty/poc_mod/files_3")
STOMP_GP_SOURCE_PACK = Path("gemini/kolce/poc_mod/files")
STOMP_ANIM_SOURCE_PACK = Path("gemini/kolce/poc_mod/files")
SOURCE_ANIM = Path("chr/c5800.anibnd.dcx")

# Stomp (f200000001) + Stage 3 ground impacts (f200000006 strong, f200000008 light) + required TPF/FLVER
STOMP_AND_IMPACT_FFX = {
    1331: "f200000001.ffx",
    1336: "f200000006.ffx",
    1338: "f200000008.ffx",
    100297: "s30001.tpf",
    100298: "s30001_s.tpf",
    100299: "s30001_n.tpf",
    100300: "s30004.tpf",
    100301: "s30005.tpf",
    100302: "s30006.tpf",
    100306: "s30010.tpf",
    200084: "s30001.flver",
    200085: "s30002.flver",
    200086: "s30003.flver",
}

# Ordovis stomp animations -> (foot_contact_s, foot_dummy_id)
# Measured from c5810 HKX FK: L_FootTwist (dmy 4) hits the floor at 0.867 s (Y=+0.035 m)
# in 3008 and 1.067 s (Y=+0.003 m) in 3025 (at the ER Event 2 times 0.800/1.000 s it is +0.95 m up).
STOMP_ATTACKS: dict[int, tuple[float, int]] = {
    3008: (0.867, 4),
    3025: (1.067, 4),
}

# Shared foot-melee + spike damage AtkParam_Npc / BehaviorJudgeID
STOMP_ATK_JUDGE = 180
STOMP_ATK_ROW = GOAL_ID + STOMP_ATK_JUDGE  # 581180
STOMP_FOOT_RADIUS = 0.50  # matches approved Devonia c5800 (gemini/kolce @ 848da23)

ROOT_JUDGES = (300, 310)
IMPACT_STRONG_JUDGE = 330
IMPACT_LIGHT_JUDGE = 331
IMPACT_STRONG_ROW = GOAL_ID + IMPACT_STRONG_JUDGE  # 581330
IMPACT_LIGHT_ROW = GOAL_ID + IMPACT_LIGHT_JUDGE    # 581331

# Devonia c5800 stomp bullets (gemini/kolce @ 848da23) -> Ordovis c5810 bullet rows
SOURCE_BULLETS: dict[int, int] = {
    # Chain A: silent parent + 5 hops
    580000: GOAL_ID + 300,
    580001: GOAL_ID + 301,
    580011: GOAL_ID + 302,
    580012: GOAL_ID + 303,
    580013: GOAL_ID + 304,
    580014: GOAL_ID + 305,
    # Chain B: silent parent + 5 hops
    580002: GOAL_ID + 310,
    580021: GOAL_ID + 311,
    580022: GOAL_ID + 312,
    580023: GOAL_ID + 313,
    580024: GOAL_ID + 314,
    580025: GOAL_ID + 315,
    # Flat low ground-hugging tail_run closing the tip of hop5 while keeping jump-dodge clearance
    580016: GOAL_ID + 316,
}

# Stationary zero-damage ground-impact VFX bullets (same pattern as Devonia 580017 / 580018)
IMPACT_BULLETS = (
    (IMPACT_STRONG_JUDGE, IMPACT_STRONG_ROW, f"{TARGET_CHR}_impact_vfx_strong", 580003, 200000006),
    (IMPACT_LIGHT_JUDGE, IMPACT_LIGHT_ROW, f"{TARGET_CHR}_impact_vfx_light", 580003, 200000008),
)

# HKX-verified sword-to-floor contact timestamps for Ordovis ground impacts:
# anim_id -> list of (time_s, dmy_id, judge_id, add_rumble_103)
GROUND_IMPACTS: dict[int, list[tuple[float, int, int, bool]]] = {
    3025: [(2.267, 10, IMPACT_STRONG_JUDGE, True)],   # heavy overhead slam after stomp (ER Rumble 103 + 250006500, dmy10 Y=+0.078m)
    3000: [(0.867, 11, IMPACT_LIGHT_JUDGE, False)],   # downward chop (ER 250006500, dmy10 Y=-0.32m, dmy11 Y=+0.22m)
    3004: [(1.833, 10, IMPACT_LIGHT_JUDGE, False)],   # heavy diagonal downward slam (ER 250006503/99906500, dmy10 Y=-0.13m)
    3007: [(1.033, 10, IMPACT_LIGHT_JUDGE, False)],   # quick downward chop (ER 250006500, dmy10 Y=-0.22m)
}


def read_stomp(common, spec, stomp_gp_source: Path, stomp_anim_source: Path):
    """Read approved Devonia stomp chains + tail_run + impact VFX bullet templates & TAE timings."""
    from sfbridge import load_soulsformats, read_binder, read_file
    from porty_common import open_param

    sf = load_soulsformats()
    src_params = read_binder(sf.BND3, str(stomp_gp_source / GP_PATH))
    try:
        _, table = open_param(sf, src_params, "Bullet", "BulletParam")
        needed = set(SOURCE_BULLETS) | {580003}
        rows = {int(r.ID): sf.PARAM.Row(r) for r in table.Rows if int(r.ID) in needed}
    finally:
        src_params.Dispose()

    missing = needed - rows.keys()
    if missing:
        raise ValueError(f"Devonia stomp GameParam is missing Bullet rows: {sorted(missing)}")

    templates = {}
    for orig, target in SOURCE_BULLETS.items():
        row = rows[orig]
        fields = {str(c.Def.InternalName): c for c in row.Cells}
        previous_hit = int(fields["HitBulletID"].Value)
        if previous_hit != -1 and previous_hit not in SOURCE_BULLETS:
            raise ValueError(f"Devonia stomp Bullet {orig} chains to unexpected Bullet {previous_hit}")
        is_parent = orig in (580000, 580002)
        if not is_parent and orig != 580016:
            if int(fields["sfxId_Hit"].Value) != 200000001:
                raise ValueError(f"Devonia stomp hop {orig} does not use f200000001")
        common._edit_param_row(row, {
            # Silent parents deal 0 damage ahead of first spikes; hops & tail_run deal Ordovis stomp damage
            "atkId_Bullet": 0 if is_parent else STOMP_ATK_ROW,
            "HitBulletID": SOURCE_BULLETS.get(previous_hit, -1),
        })
        label = f"{TARGET_CHR}_stomp_tail_run" if orig == 580016 else f"{TARGET_CHR}_stomp_{target - GOAL_ID}"
        templates[target] = row
        spec.bullet_specs.append(common.BulletSpec(target, orig, label))

    for judge in ROOT_JUDGES:
        spec.bullet_behaviors.append((judge, GOAL_ID + judge, f"{TARGET_CHR}_stomp_wave_{judge}"))

    # Ground-impact stationary zero-damage VFX bullets (matching Devonia Stage 3 580017/580018)
    for judge, row_id, label, tmpl_id, sfx_id in IMPACT_BULLETS:
        row = sf.PARAM.Row(rows[tmpl_id])
        common._edit_param_row(row, {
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
        templates[row_id] = row
        spec.bullet_specs.append(common.BulletSpec(row_id, tmpl_id, label))
        spec.bullet_behaviors.append((judge, row_id, label))

    # Extract Devonia's exact stomp TAE cadence (Event 2 judges 301/302 + Event 144 rumble 103) from c5800.tae 3003
    src_ani = read_binder(sf.BND3, str(stomp_anim_source / SOURCE_ANIM))
    try:
        tae_entry = next(f for f in src_ani.Files if ntpath.basename(str(f.Name)).lower() == "c5800.tae")
        tae = read_file(sf.TAE, tae_entry.Bytes)
        stomp = next(a for a in tae.Animations if int(a.ID) == 3003)
        waves = [
            ev for ev in stomp.Events
            if int(ev.Type) == 2 and struct.unpack_from("<i", bytes(ev.GetParameterBytes(False)), 8)[0] in (301, 302)
        ]
        if len(waves) != 2:
            raise ValueError(f"Devonia 3003 expected 2 stomp wave events (301/302), found {len(waves)}")
        waves.sort(key=lambda e: float(e.StartTime))
        first = float(waves[0].StartTime)
        rumble = [
            ev for ev in stomp.Events
            if int(ev.Type) == 144 and struct.unpack_from("<h", bytes(ev.GetParameterBytes(False)))[0] == 103
        ]
        if len(rumble) != 1:
            raise ValueError(f"Devonia 3003 expected 1 rumble 103 event, found {len(rumble)}")
        events = [
            (int(ev.Type), round(float(ev.StartTime) - first, 4), round(float(ev.EndTime) - first, 4), bytes(ev.GetParameterBytes(False)))
            for ev in waves + rumble
        ]
        rumble_packet = bytes(rumble[0].GetParameterBytes(False))
    finally:
        src_ani.Dispose()
    return templates, (events, rumble_packet)


def add_stomp_events(sf, tae, reference):
    """Attach Devonia-standard stomp foot melee, spike chains, rumble, and ground-impact VFX to Ordovis TAE."""
    from sfbridge import net_bytes

    stomp_ref_events, rumble_packet = reference
    for anim in tae.Animations:
        aid = int(anim.ID)
        changed = False

        if aid in STOMP_ATTACKS:
            impact_t, foot_dmy = STOMP_ATTACKS[aid]
            # Devonia spike wave Event 2 (chains A & B) + Event 144 rumble 103
            # (Foot-stomp melee Event 1 is registered directly in ordovis_combat.py AttackSpec.hits)
            for etype, delay, end, packet in stomp_ref_events:
                if etype == 2:
                    buf = bytearray(packet)
                    old_judge = struct.unpack_from("<i", buf, 8)[0]
                    struct.pack_into("<i", buf, 0, foot_dmy)
                    struct.pack_into("<i", buf, 8, ROOT_JUDGES[0 if old_judge == 301 else 1])
                    packet = bytes(buf)
                elif etype == 144:
                    buf = bytearray(packet)
                    struct.pack_into("<H", buf, 2, foot_dmy)
                    packet = bytes(buf)
                anim.Events.Add(sf.TAE.Event(
                    round(impact_t + delay, 4),
                    round(impact_t + end, 4),
                    etype, 0, net_bytes(packet), False,
                ))
            changed = True

        if aid in GROUND_IMPACTS:
            for t_s, dmy_id, jid, add_rumble in GROUND_IMPACTS[aid]:
                payload = struct.pack("<iiiBBh", int(dmy_id), 0, int(jid), 0, 0, 0)
                anim.Events.Add(sf.TAE.Event(float(t_s), round(float(t_s) + 0.033, 3), 2, 0, net_bytes(payload), False))
                if add_rumble:
                    rbuf = bytearray(rumble_packet)
                    struct.pack_into("<H", rbuf, 2, int(dmy_id))
                    anim.Events.Add(sf.TAE.Event(float(t_s), round(float(t_s) + 0.167, 3), 144, 0, net_bytes(bytes(rbuf)), False))
            changed = True

        if changed:
            ordered = sorted(anim.Events, key=lambda e: (float(e.StartTime), int(e.Type)))
            anim.Events.Clear()
            for event in ordered:
                anim.Events.Add(event)


def apply_effect_archive(base: Path, source: Path, out: Path, expected_assets: dict[int, str]):
    """Idempotently copy required custom FFX/TPF/FLVER entries from source CommonEffects into base."""
    from sfbridge import load_soulsformats, read_binder

    sf = load_soulsformats()
    before = read_binder(sf.BND3, str(base))
    master = read_binder(sf.BND3, str(source))
    try:
        claims = {int(f.ID): f for f in master.Files if int(f.ID) in expected_assets}
        if claims.keys() != expected_assets.keys():
            missing = {k: expected_assets[k] for k in expected_assets.keys() - claims.keys()}
            raise ValueError(f"Shared FFX references missing from source CommonEffects: {missing}")
        by_id = {int(f.ID): f for f in before.Files}
        by_name = {ntpath.basename(str(f.Name)).lower(): f for f in before.Files}
        for entry_id, expected in sorted(expected_assets.items()):
            entry = claims[entry_id]
            if ntpath.basename(str(entry.Name)).lower() != expected:
                raise ValueError(f"Shared source FFX {entry_id} must be {expected}, got {entry.Name}")
            found_id = by_id.get(entry_id)
            found_name = by_name.get(expected)
            if found_id is not None or found_name is not None:
                if (
                    found_id is None or found_name is None or int(found_name.ID) != entry_id
                    or found_id.Flags != entry.Flags
                    or bytes(found_id.Bytes.ToArray()) != bytes(entry.Bytes.ToArray())
                ):
                    raise ValueError(f"Conflicting CommonEffects entry {entry_id} / {expected}")
            else:
                clone = sf.BinderFile(entry.Flags, entry_id, str(entry.Name), entry.Bytes)
                clone.CompressionType = entry.CompressionType
                position = next((i for i, f in enumerate(before.Files) if int(f.ID) > entry_id), before.Files.Count)
                before.Files.Insert(position, clone)
                by_id[entry_id] = clone
                by_name[expected] = clone
        out.parent.mkdir(parents=True, exist_ok=True)
        before.Write(str(out))
        hashes = {str(i): hashlib.sha256(bytes(f.Bytes.ToArray())).hexdigest() for i, f in claims.items()}
    finally:
        before.Dispose()
        master.Dispose()
    rebuilt = read_binder(sf.BND3, str(out))
    try:
        actual = {
            str(f.ID): hashlib.sha256(bytes(f.Bytes.ToArray())).hexdigest()
            for f in rebuilt.Files if int(f.ID) in expected_assets
        }
        if actual != hashes:
            raise ValueError("Copied CommonEffects entries differ from source originals")
    finally:
        rebuilt.Dispose()
    return hashes
