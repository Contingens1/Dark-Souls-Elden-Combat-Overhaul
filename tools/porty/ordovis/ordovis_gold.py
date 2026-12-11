"""Transfer the latest approved Devonia warm amber-gold weapon charge (f200000002)
and unified v5 heavy shockwave (f200000004, Bullet 580004 timing & geometry) to Ordovis (3028)."""
from __future__ import annotations

import json
import ntpath
import struct
from pathlib import Path

from ordovis_spec import GOAL_ID, GP_PATH, TARGET_CHR

GOLD_ATTACK = 3028
MELEE_JUDGE = 270
WAVE_ATK_ROW = GOAL_ID + 271  # 581271 (damage row)
WAVE_JUDGE = 320
WAVE_ROW = GOAL_ID + WAVE_JUDGE  # 581320 (single unified physical+visual wave cloned from Devonia 580004)
WAVE_DUMMY = 11
CHARGE_DUMMY = 11
# Match Devonia 3026 exact +0.066 s melee->wave offset (2.567 + 0.066 = 2.633 s, matching ER RumbleCam 103)
WAVE_RELEASE_OFFSET = 0.066
SOURCE_WAVE_ROW = 580004
SOURCE_CHARGE_FFX = 200000002
SOURCE_WAVE_FFX = 200000004
SOURCE_ANIM = Path("chr/c5800.anibnd.dcx")

# Latest Devonia warm amber-gold charge (f200000002) + v5 heavy shockwave (f200000004) assets
GOLD_FFX = {
    1332: "f200000002.ffx",
    1334: "f200000004.ffx",
    100303: "s30007.tpf",
    100304: "s30008.tpf",
    100305: "s30009.tpf",
    100306: "s30010.tpf",
    100307: "s30011.tpf",
    100308: "s30012.tpf",
    100340: "s30040.tpf",
    100341: "s30041.tpf",
    200087: "s30004.flver",
    200088: "s30005.flver",
}


def read_gold(common, spec, source: Path):
    from sfbridge import load_soulsformats, read_binder, read_file
    from porty_common import open_param

    sf = load_soulsformats()
    params = read_binder(sf.BND3, str(source / GP_PATH))
    try:
        _, table = open_param(sf, params, "Bullet", "BulletParam")
        row = sf.PARAM.Row(next(r for r in table.Rows if int(r.ID) == SOURCE_WAVE_ROW))
        cells = {str(c.Def.InternalName): c for c in row.Cells}
        if int(cells["sfxId_Bullet"].Value) != SOURCE_WAVE_FFX or int(cells["HitBulletID"].Value) != -1:
            raise ValueError("The Devonia wave no longer matches its expected source")
        # Single unified physical+visual wave matching Devonia 580004 (life=0.30, r=1.6->4.0, spread=0.28)
        common._edit_param_row(row, {"atkId_Bullet": WAVE_ATK_ROW})
    finally:
        params.Dispose()
    label = f"{TARGET_CHR}_gold_wave"
    spec.bullet_specs.append(common.BulletSpec(WAVE_ROW, SOURCE_WAVE_ROW, label))
    spec.bullet_behaviors.append((WAVE_JUDGE, WAVE_ROW, label))

    source_anibnd = read_binder(sf.BND3, str(source / SOURCE_ANIM))
    try:
        entry = next(f for f in source_anibnd.Files if ntpath.basename(str(f.Name)).lower() == "c5800.tae")
        tae = read_file(sf.TAE, entry.Bytes)
        strike = next(a for a in tae.Animations if int(a.ID) == 3026)
        charge = next(
            e for e in strike.Events if int(e.Type) == 96
            and struct.unpack_from("<i", bytes(e.GetParameterBytes(False)), 0)[0] == SOURCE_CHARGE_FFX
        )
        wave = next(
            e for e in strike.Events if int(e.Type) == 2
            and struct.unpack_from("<i", bytes(e.GetParameterBytes(False)), 8)[0] == 335
        )
        rumble = next(
            e for e in strike.Events if int(e.Type) == 144
            and struct.unpack_from("<h", bytes(e.GetParameterBytes(False)))[0] == 103
        )
        charge_packet = bytes(charge.GetParameterBytes(False))
        wave_packet = bytes(wave.GetParameterBytes(False))
        rumble_packet = bytes(rumble.GetParameterBytes(False))
        wave_duration = round(float(wave.EndTime) - float(wave.StartTime), 4)
        rumble_duration = round(float(rumble.EndTime) - float(rumble.StartTime), 4)
    finally:
        source_anibnd.Dispose()

    dump = spec.work_dir / f"er_{TARGET_CHR}_tae_dump.json"
    animations = json.loads(dump.read_text(encoding="utf-8"))["animations"]
    attack = next(a for a in animations if a["id"] == GOLD_ATTACK)
    charge_start = next(
        event["start"] for event in attack["events"]
        if event["type"] == 96 and event["params"].get("FFXID") == 625090
    )
    return {WAVE_ROW: row}, (charge_start, charge_packet, wave_duration, wave_packet, rumble_duration, rumble_packet)


def add_gold_events(sf, tae, setup):
    from sfbridge import net_bytes

    charge_start, charge_packet, wave_duration, wave_packet, rumble_duration, rumble_packet = setup
    attack = next(a for a in tae.Animations if int(a.ID) == GOLD_ATTACK)
    melee = next(
        event for event in attack.Events if int(event.Type) == 1
        and struct.unpack_from("<i", bytes(event.GetParameterBytes(False)), 8)[0] == MELEE_JUDGE
    )
    release = round(float(melee.StartTime) + WAVE_RELEASE_OFFSET, 3)
    if charge_start >= release:
        raise ValueError("The sword charge must start ahead of the wave event")

    charge_packet = bytearray(charge_packet)
    struct.pack_into("<i", charge_packet, 4, CHARGE_DUMMY)
    wave_packet = bytearray(wave_packet)
    struct.pack_into("<i", wave_packet, 0, WAVE_DUMMY)
    struct.pack_into("<i", wave_packet, 8, WAVE_JUDGE)
    rumble_packet = bytearray(rumble_packet)
    struct.pack_into("<H", rumble_packet, 2, WAVE_DUMMY)

    attack.Events.Add(sf.TAE.Event(charge_start, release, 96, 0, net_bytes(bytes(charge_packet)), False))
    attack.Events.Add(sf.TAE.Event(release, round(release + wave_duration, 4), 2, 0, net_bytes(bytes(wave_packet)), False))
    attack.Events.Add(sf.TAE.Event(release, round(release + rumble_duration, 4), 144, 0, net_bytes(bytes(rumble_packet)), False))

    ordered = sorted(attack.Events, key=lambda event: (float(event.StartTime), int(event.Type)))
    attack.Events.Clear()
    for event in ordered:
        attack.Events.Add(event)
