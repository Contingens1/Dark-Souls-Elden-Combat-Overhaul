"""Idempotent TAE patch for Devonia (c5800) & Godfrey (c4720) ground-impact VFX + selective audio cleanup.

Combines Stage 3 + Stage 3b cleanly and idempotently (pass1 == pass2):
1. Ground-impact VFX Event 2 triggers (zero-damage stationary bullets from apply_efekty_gameparam.py):
   - c4720: judge 415 (strong f200000006) on 3015; judge 416 (light f200000008) on 17 ground attacks;
     fixes 3016 judge 410 dmy 300 -> 14 (floor contact).
   - c5800: judge 340 (strong f200000006) on 3013; judge 341 (light f200000008) on 8 ground attacks
     (3025 close-range mid-air thrust intentionally excluded).
2. Selective Event 128 audio cleanup:
   - Strips vanilla DS1 (c2790 / frpg_main) leftovers in c4720 (3500, 701-703) and c5800 (3007, 3021, 701-703),
     replacing them with boss bank sounds.
   - Removes duplicate pre-landing 472004004 trigger at t=1.30s in c4720 3016 (keeps takeoff whoosh at 0.57s).
   - Explicitly leaves all Event 1 (melee), Event 144 (RumbleCam), Event 96 (charges), and all stomp audio
     (c5800 3003, c4720 3001/3009/3013) 100% untouched.
"""
from __future__ import annotations

import argparse
import json
import ntpath
import os
import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
if str(HERE.parent) not in sys.path:
    sys.path.insert(0, str(HERE.parent))

from porty_common import REPO, load_soulsformats, read_binder, read_file, to_memory  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

TAE_SOUND = 128

BOSS_SPECS = {
    "c4720": {
        "tae_name": "c4720.tae",
        "prefix": "4720",
        "owned_judges": {415, 416},
        "dmy_fixes": {(3016, 410): 14},
        "clean_vanilla_anims": {3500, 701, 702, 703},
        "stomp_anims": {3001, 3009, 3013},
        "impacts": {
            3015: [(1.367, 14, 415)],
            3000: [(1.167, 14, 416), (2.167, 14, 416)],
            3001: [(1.333, 14, 416)],
            3002: [(0.933, 14, 416)],
            3003: [(1.500, 14, 416)],
            3004: [(1.167, 14, 416)],
            3005: [(0.933, 14, 416)],
            3006: [(0.900, 14, 416)],
            3007: [(1.667, 14, 416)],
            3009: [(2.867, 14, 416)],
            3010: [(1.033, 14, 416), (2.067, 14, 416)],
            3012: [(0.867, 14, 416)],
            3017: [(0.800, 14, 416)],
            3018: [(0.933, 14, 416)],
            3020: [(1.533, 14, 416)],
            3021: [(1.033, 14, 416)],
        },
    },
    "c5800": {
        "tae_name": "c5800.tae",
        "prefix": "5800",
        "owned_judges": {340, 341},
        "dmy_fixes": {},
        "clean_vanilla_anims": {3007, 3021, 701, 702, 703},
        "stomp_anims": {3003},
        "impacts": {
            3013: [(2.967, 10, 340)],
            3000: [(1.133, 10, 341)],
            3001: [(0.900, 10, 341)],
            3006: [(1.367, 10, 341)],
            3007: [(1.100, 10, 341)],
            3008: [(1.267, 10, 341)],
            3009: [(0.833, 10, 341), (1.933, 10, 341)],
            3014: [(1.900, 10, 341)],
        },
    },
}


def _resolve_sf_dir(sf_dir: Path | None) -> str:
    if sf_dir is not None:
        return str(sf_dir)
    for base in (REPO, Path(r"G:\Projekty\workspace\ds1-elden-port")):
        cand = base / "work" / "scratch" / "sf" / "pub"
        if cand.is_dir():
            return str(cand)
    return str(REPO / "work" / "scratch" / "sf" / "pub")


def _snapshot(tae, stomp_anims: set[int]) -> tuple[dict[int, int], dict[int, list]]:
    counts: dict[int, int] = {}
    stomps: dict[int, list] = {a: [] for a in stomp_anims}
    for anim in tae.Animations:
        aid = int(anim.ID)
        for ev in anim.Events:
            et = int(ev.Type)
            counts[et] = counts.get(et, 0) + 1
            if et == TAE_SOUND and aid in stomps:
                p = bytes(ev.GetParameterBytes(False))
                if len(p) >= 8:
                    st, si = struct.unpack_from("<ii", p)
                    stomps[aid].append((round(float(ev.StartTime), 4), round(float(ev.EndTime), 4), st, si))
    return counts, stomps


def apply_efekty_tae(boss: str, in_path: Path, out_path: Path, sf_dir: Path | None = None) -> dict:
    assert boss in BOSS_SPECS, f"Unsupported boss: {boss}"
    assert in_path.is_file(), f"Missing input anibnd: {in_path}"
    spec = BOSS_SPECS[boss]

    sf = load_soulsformats(_resolve_sf_dir(sf_dir))
    bnd = read_binder(sf.BND3, str(in_path))
    te = next((f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == spec["tae_name"].lower()), None)
    assert te is not None, f"{spec['tae_name']} not found in {in_path}"

    tae = read_file(sf.TAE, te.Bytes)
    counts_before, stomps_before = _snapshot(tae, spec["stomp_anims"])
    by_id = {int(a.ID): a for a in tae.Animations}

    owned = spec["owned_judges"]
    dmy_fixes = spec["dmy_fixes"]
    impacts = spec["impacts"]
    prefix = spec["prefix"]
    clean_anims = spec["clean_vanilla_anims"]

    removed_prev_vfx = 0
    added_vfx = 0
    fixed_dmys = []
    removed_audio = 0
    added_audio = 0
    audio_anims_touched = []

    # 1. Selective Event 128 audio cleanup FIRST (so Event 2 insertions always land in identical order -> pass1 == pass2)
    for anim in tae.Animations:
        aid = int(anim.ID)

        # Godfrey 3016 (long leap): strip duplicate pre-landing 472004004 at t=1.30s
        if boss == "c4720" and aid == 3016:
            dup_rem = []
            for ev in anim.Events:
                if int(ev.Type) != TAE_SOUND:
                    continue
                p = bytes(ev.GetParameterBytes(False))
                if len(p) >= 8:
                    st, si = struct.unpack_from("<ii", p)
                    if st == 1 and si == 472004004 and 1.20 <= float(ev.StartTime) <= 1.40:
                        dup_rem.append(ev)
            if dup_rem:
                audio_anims_touched.append(aid)
                for ev in dup_rem:
                    anim.Events.Remove(ev)
                    removed_audio += 1

        # Vanilla DS1 remnants (never touching stomp animations!)
        if aid in clean_anims:
            to_rem = []
            to_add: list[tuple[float, float, int, int]] = []
            for ev in anim.Events:
                if int(ev.Type) != TAE_SOUND:
                    continue
                p = bytes(ev.GetParameterBytes(False))
                if len(p) < 8:
                    continue
                st, si = struct.unpack_from("<ii", p)
                if st in (1, 5) and str(si).startswith(prefix):
                    continue
                to_rem.append(ev)
                st_t, en_t = float(ev.StartTime), float(ev.EndTime)
                if boss == "c4720":
                    if st == 8:
                        to_add.append((st_t, en_t, 1, 472005001))
                elif boss == "c5800":
                    if st == 8 and aid in (701, 702, 703, 3007):
                        to_add.append((st_t, en_t, 1, 580005001))
                    elif aid == 3007 and st == 1 and si == 4600:
                        to_add.append((st_t, en_t, 1, 580005002))
                        to_add.append((st_t + 0.067, en_t + 0.067, 1, 580004002))
                    elif aid == 3021 and st == 9:
                        to_add.append((st_t, en_t, 1, 580002001))

            if to_rem or to_add:
                audio_anims_touched.append(aid)
                for ev in to_rem:
                    anim.Events.Remove(ev)
                    removed_audio += 1
                existing = set()
                for ev in anim.Events:
                    if int(ev.Type) == TAE_SOUND:
                        p = bytes(ev.GetParameterBytes(False))
                        if len(p) >= 8:
                            st, si = struct.unpack_from("<ii", p)
                            existing.add((round(float(ev.StartTime), 3), st, si))
                for st_t, en_t, st, si in to_add:
                    key = (round(st_t, 3), st, si)
                    if key not in existing:
                        payload = struct.pack("<ii", st, si)
                        ev = sf.TAE.Event(
                            float(st_t),
                            max(float(en_t), float(st_t) + 0.067),
                            TAE_SOUND,
                            0,
                            net_bytes(payload),
                            False,
                        )
                        anim.Events.Add(ev)
                        existing.add(key)
                        added_audio += 1

    # 2. Ground-impact Event 2 cleanup + dmy fixes
    for a in tae.Animations:
        aid = int(a.ID)
        to_remove = []
        for ev in a.Events:
            if int(ev.Type) != 2:
                continue
            raw = bytes(ev.GetParameterBytes(False))
            if len(raw) >= 12:
                dmy, unk, jid = struct.unpack_from("<iii", raw, 0)
                if jid in owned:
                    to_remove.append(ev)
                elif (aid, jid) in dmy_fixes:
                    new_dmy = dmy_fixes[(aid, jid)]
                    if dmy != new_dmy:
                        new_raw = struct.pack("<iii", new_dmy, unk, jid) + raw[12:]
                        ev.SetParameterBytes(False, net_bytes(new_raw))
                        fixed_dmys.append({"anim": aid, "judge": jid, "old_dmy": dmy, "new_dmy": new_dmy})
        for ev in to_remove:
            a.Events.Remove(ev)
            removed_prev_vfx += 1

    # 3. Insert deterministic VFX-only Event 2 entries
    for aid, ev_list in sorted(impacts.items()):
        assert aid in by_id, f"{boss}: missing animation {aid}"
        anim = by_id[aid]
        for t_s, dmy_id, jid in ev_list:
            payload = struct.pack("<iiiBBh", int(dmy_id), 0, int(jid), 0, 0, 0)
            anim.Events.Add(sf.TAE.Event(float(t_s), float(round(t_s + 0.033, 3)), 2, 0, net_bytes(payload), False))
            added_vfx += 1

    te.Bytes = to_memory(tae.Write())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    os.replace(tmp, out_path)

    # Readback & safety assertions
    chk = read_binder(sf.BND3, str(out_path))
    chk_te = next(f for f in chk.Files if ntpath.basename(str(f.Name)).lower() == spec["tae_name"].lower())
    chk_tae = read_file(sf.TAE, chk_te.Bytes)
    counts_after, stomps_after = _snapshot(chk_tae, spec["stomp_anims"])
    for pt in (1, 96, 144):
        assert counts_after.get(pt, 0) == counts_before.get(pt, 0), (
            f"{boss}: Event {pt} count changed! {counts_before.get(pt)} -> {counts_after.get(pt)}"
        )
    assert stomps_after == stomps_before, f"{boss}: Stomp Event 128 unexpectedly modified!"
    assert counts_after.get(2, 0) == counts_before.get(2, 0) - removed_prev_vfx + added_vfx
    chk.Dispose()

    return {
        "boss": boss,
        "in": str(in_path),
        "out": str(out_path),
        "vfx_removed_prev": removed_prev_vfx,
        "vfx_added": added_vfx,
        "fixed_dmys": fixed_dmys,
        "audio_removed": removed_audio,
        "audio_added": added_audio,
        "audio_anims_touched": sorted(set(audio_anims_touched)),
        "ev1_preserved": counts_after.get(1, 0),
        "ev2_after": counts_after.get(2, 0),
        "ev128_after": counts_after.get(128, 0),
        "ev144_preserved": counts_after.get(144, 0),
        "stomp_ev128_unchanged": True,
        "verified": True,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boss", choices=sorted(BOSS_SPECS.keys()), required=True)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--sf-dir", type=Path, default=None)
    args = ap.parse_args()
    res = apply_efekty_tae(args.boss, args.in_path, args.out_path, sf_dir=args.sf_dir)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
