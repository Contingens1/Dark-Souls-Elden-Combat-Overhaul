"""Translate measured Ordovis attack windows into the DSR test parameters."""
from __future__ import annotations

import json
import struct
from pathlib import Path

from ordovis_spec import ATTACK_CLIPS, GOAL_ID, TARGET_CHR
from ordovis_stomp import STOMP_ATK_JUDGE, STOMP_ATK_ROW, STOMP_ATTACKS, STOMP_FOOT_RADIUS, add_stomp_events
from ordovis_gold import add_gold_events

# Source HKX durations; the DSR clips are resampled to 30 fps.
DURATION = {
    3000: 2.5667, 3001: 3.1667, 3002: 2.9333, 3003: 2.8333,
    3004: 3.8333, 3005: 2.9667, 3006: 3.0333, 3007: 1.6667,
    3008: 2.3333, 3025: 4.7333, 3026: 4.8333, 3028: 4.8667,
}

# Original sword dummies run from the tip (10) through the middle (11)
# to the hilt (12). The close range sphere ends at the hilt.
SWORD = (10, 11, 0.30, 11, 12, 0.28, 12, -1, 0.28)
THRUST = (10, 11, 0.25, 11, 12, 0.24, 12, -1, 0.25)
SHIELD = (20, -1, 0.70)

# BehaviorJudgeID -> damage, stamina damage, poise damage, DSR damage level, hitbox.
MELEE = {
    100: (205, 55, 38, 3, SWORD),
    110: (215, 58, 40, 3, SWORD),
    120: (235, 70, 50, 5, SWORD),
    130: (220, 80, 52, 5, SHIELD),
    140: (250, 80, 55, 5, SWORD),
    150: (215, 60, 42, 3, SWORD),
    160: (235, 70, 50, 5, THRUST),
    170: (175, 50, 35, 2, SWORD),
    254: (270, 85, 60, 5, SWORD),
    260: (175, 50, 35, 2, SWORD),
    261: (255, 75, 55, 5, SWORD),
    270: (265, 85, 60, 5, SWORD),
}

# Physical ER bullet kept for 3028 charged wave damage (visuals handled by Devonia v5 wave 581320).
# Stomps 3008 (180) and 3025 (250) now use Devonia's full spike chains + low foot melee (STOMP_ATK_ROW).
BULLETS = {
    271: (1090, -1, 11, 2.0, 165),
}
STOMP_REPLACED_JUDGES = {180, 250}

EXCLUDED = {3011, 3012, 3021, 3022}


def combat_spec(common, spec):
    common.dump_er_tae_and_templates(spec)
    dump = json.loads((spec.work_dir / f"er_{TARGET_CHR}_tae_dump.json").read_text(encoding="utf-8"))
    by_id = {int(anim["id"]): anim["events"] for anim in dump["animations"]}

    # Shared low foot-stomp melee + spike-chain AtkParam_Npc (581180) & BehaviorParam (258100180, judge 180)
    # Foot sphere r=0.50 m on L_FootTwist (dmy 4, Y=+0.035..0.003 m at impact) matches Devonia gemini/kolce @ 848da23.
    spec.atk_param_specs.append(common.AtkParamSpec(
        STOMP_ATK_JUDGE, STOMP_ATK_ROW, f"{TARGET_CHR}_stomp_foot_and_spikes",
        145, 55, 40, 3, 1.15, 4, -1, STOMP_FOOT_RADIUS,
        add_behavior=True,
    ))

    for aid in sorted(ATTACK_CLIPS):
        if aid in EXCLUDED:
            raise ValueError(f"Unverified transformation clip in stage 1: {aid}")
        events = by_id[aid]
        hits = [(ev["start"], ev["end"], ev["params"]["BehaviorJudgeID"]) for ev in events if ev["type"] == 1]
        raw_bullets = [
            (ev["start"], ev["end"], ev["params"]["DummyPolyID"], ev["params"]["BehaviorJudgeID"])
            for ev in events if ev["type"] == 2
        ]
        # Stomp 3008/3025 old static spheres are replaced by Devonia's low foot melee + spike chains
        bullets = [b for b in raw_bullets if b[3] not in STOMP_REPLACED_JUDGES]

        for _, _, judge in hits:
            damage, stamina, poise, level, hitbox = MELEE[judge]
            name = f"{TARGET_CHR}_a{aid}_{judge}"
            spec.atk_param_specs.append(common.AtkParamSpec(
                judge, GOAL_ID + judge, name, damage, stamina, poise, level, 1.2, *hitbox,
            ))
        if aid in STOMP_ATTACKS:
            impact_t, _ = STOMP_ATTACKS[aid]
            hits.append((round(impact_t - 0.017, 3), round(impact_t + 0.083, 3), STOMP_ATK_JUDGE))
            hits.sort(key=lambda h: h[0])
        for _, _, source_dummy, judge in bullets:
            template, sfx, dummy, radius, damage = BULLETS[judge]
            if source_dummy != dummy:
                raise ValueError(f"Unexpected bullet dummy for {aid}: {source_dummy} != {dummy}")
            row = GOAL_ID + judge
            name = f"{TARGET_CHR}_a{aid}_wave"
            spec.atk_param_specs.append(common.AtkParamSpec(
                judge, row, name, damage, 55, 40, 3, 1.15, dummy, -1, radius,
                add_behavior=False,
            ))
            spec.bullet_specs.append(common.BulletSpec(row, template, name, {
                "atkId_Bullet": row,
                "sfxId_Bullet": sfx,
                "sfxId_Hit": -1,
                "hitRadius": radius,
                "initVellocity": 0.0,
                "numShoot": 1,
                "life": 0.45,
            }))
            spec.bullet_behaviors.append((judge, row, name))
        flags = {ev["params"]["FlagType"]: ev["start"] for ev in events if ev["type"] == 0}
        blend_end = next((ev["end"] for ev in events if ev["type"] == 16), 0.15)
        spec.attack_specs[aid] = common.AttackSpec(
            aid, DURATION[aid], hits, jt23=flags[23], cancel=flags[86], blend_end=blend_end,
            bullets=bullets, hyper_armor=False,
        )

    for target, source in spec.suffix_to_er.items():
        aid = int(target)
        if not 2000 <= aid <= 2089:
            continue
        events = by_id.get(int(source[-6:]), ())
        flags = [ev for ev in events if ev["type"] == 0 and ev["params"]["FlagType"] in (23, 78, 79, 86)]
        if flags:
            spec.hit_reaction_timings[aid] = (
                max(ev["start"] for ev in flags), max(ev["end"] for ev in flags),
            )
    return spec


def finish_tae(path: Path, spec, stomp_events, gold_events):
    from sfbridge import load_soulsformats, read_binder, read_file, to_memory, net_bytes

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(path))
    try:
        entry = next(f for f in bnd.Files if str(f.Name).endswith(f"{TARGET_CHR}.tae"))
        tae = read_file(sf.TAE, entry.Bytes)
        for anim in tae.Animations:
            if 3000 <= int(anim.ID) < 4000 and int(anim.ID) not in ATTACK_CLIPS:
                anim.Events.Clear()
        align_motion_events(sf, tae, spec, net_bytes)
        add_stomp_events(sf, tae, stomp_events)
        add_gold_events(sf, tae, gold_events)
        entry.Bytes = to_memory(tae.Write())
        staged = path.with_suffix(".tmp")
        bnd.Write(str(staged))
    finally:
        bnd.Dispose()
    staged.replace(path)


def align_motion_events(sf, tae, spec, net_bytes):
    """Retain DSR event arguments while matching transitions to the converted clips."""
    audit = spec.work_dir / f"er_{TARGET_CHR}_tae_dump.json"
    by_id = {a["id"]: a["events"] for a in json.loads(audit.read_text(encoding="utf-8"))["animations"]}
    real_slots = {
        701, 702, 703, 9100, 9101, 9102, 9103, 9200, 9600, 9601, 9900, 9910, 9920, 9930,
    }
    durations = {9100: 1.867, 9101: 1.867, 9102: 1.867, 9103: 1.867, 9200: 1.0, 9600: 0.667, 9601: 0.667, 9900: 4.0}
    for anim in tae.Animations:
        aid = int(anim.ID)
        if aid not in real_slots:
            continue
        source_key = spec.suffix_to_er[f"{aid:04d}"]
        er_events = by_id[int(source_key[-6:])]
        end = durations[aid] + 0.10 if aid in durations else max(e["end"] for e in er_events)
        timing = {e["params"]["FlagType"]: e for e in er_events if e["type"] == 0}
        kept = []
        repaired = set()
        for event in anim.Events:
            if int(event.Type) == 0:
                flag = struct.unpack_from("<i", bytes(event.GetParameterBytes(False)))[0]
                matching = timing.get(flag)
                if flag in (23, 78, 79, 86) and matching:
                    event.StartTime = matching["start"]
                    event.EndTime = matching["end"]
                    repaired.add(flag)
                elif flag == 3 and matching:
                    event.StartTime = matching["start"]
                    event.EndTime = matching["end"]
            if float(event.StartTime) < end:
                event.EndTime = min(float(event.EndTime), end)
                kept.append(event)
        for flag in (23, 78, 79, 86):
            if flag in timing and flag not in repaired:
                record = timing[flag]
                data = net_bytes(struct.pack("<ifi", flag, 0.0, -1))
                kept.append(sf.TAE.Event(record["start"], record["end"], 0, 0, data, False))
        anim.Events.Clear()
        for e in sorted(kept, key=lambda event: float(event.StartTime)):
            anim.Events.Add(e)
