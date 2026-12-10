"""Idempotent TAE timing patch for foot-stomp melee windows (--in / --out).

Shifts only the foot-stomp Event 1 (AttackBehavior) window closer to ground contact so the
melee hitbox does not float in mid-air before the foot hits the floor. Leaves all Event 128
(audio), Event 2 (bullets), Event 144 (rumble), and other attacks byte-untouched.

Usage:
  python -B tools\\porty\\apply_stomp_tae.py --boss c4720 --in <c4720.anibnd.dcx> --out <c4720.anibnd.dcx>
  python -B tools\\porty\\apply_stomp_tae.py --boss c5800 --in <c5800.anibnd.dcx> --out <c5800.anibnd.dcx>
"""
from __future__ import annotations

import argparse
import json
import ntpath
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, WS, load_soulsformats, read_binder, read_file, to_memory  # noqa: E402


def _resolve_sf_dir(sf_dir: Path | None) -> str | None:
    if sf_dir is not None:
        return str(sf_dir)
    local = REPO / "work" / "scratch" / "sf" / "pub"
    if local.is_dir():
        return str(local)
    fallback = WS / "ds1-elden-port" / "work" / "scratch" / "sf" / "pub"
    return str(fallback) if fallback.is_dir() else None

# boss -> (tae_filename, {(anim_id, judge_id): (new_start_s, new_end_s)})
# All windows keep 100 ms duration and start ~17 ms before bullet/impact contact
# (down from 67 ms early on c4720 and 33 ms early / 133 ms long on c5800).
STOMP_TAE_SPECS: dict[str, tuple[str, dict[tuple[int, int], tuple[float, float]]]] = {
    "c4720": (
        "c4720.tae",
        {
            (3001, 111): (2.283, 2.383),  # bullet impact @ 2.300 s (was 2.233..2.333)
            (3009, 170): (1.283, 1.383),  # bullet impact @ 1.300 s (was 1.233..1.333)
            (3013, 350): (1.017, 1.117),  # bullet impact @ 1.033 s (was 0.967..1.067)
        },
    ),
    "c5800": (
        "c5800.tae",
        {
            (3003, 300): (0.917, 1.017),  # bullet impact @ 0.933 s (was 0.900..1.033)
        },
    ),
}


def _count_events(tae) -> dict[int, int]:
    counts: dict[int, int] = {}
    for a in tae.Animations:
        for e in a.Events:
            et = int(e.Type)
            counts[et] = counts.get(et, 0) + 1
    return counts


def apply_stomp_tae(boss: str, in_path: Path, out_path: Path, sf_dir: Path | None = None) -> dict:
    assert in_path.is_file(), f"Missing input anibnd: {in_path}"
    tae_name, targets = STOMP_TAE_SPECS[boss]
    sf = load_soulsformats(_resolve_sf_dir(sf_dir))
    bnd = read_binder(sf.BND3, str(in_path))
    te = next((f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == tae_name.lower()), None)
    if te is None:
        bnd.Dispose()
        raise RuntimeError(f"{tae_name} not found inside {in_path}")

    tae = read_file(sf.TAE, te.Bytes)
    counts_before = _count_events(tae)
    updated: list[dict] = []
    found_keys: set[tuple[int, int]] = set()

    for a in tae.Animations:
        aid = int(a.ID)
        for e in a.Events:
            if int(e.Type) != 1:
                continue
            raw = bytes(e.GetParameterBytes(False))
            if len(raw) < 12:
                continue
            _, _, judge = struct.unpack_from("<iii", raw, 0)
            key = (aid, judge)
            if key not in targets:
                continue
            new_s, new_e = targets[key]
            old_s, old_e = round(float(e.StartTime), 4), round(float(e.EndTime), 4)
            e.StartTime = float(new_s)
            e.EndTime = float(new_e)
            found_keys.add(key)
            updated.append({"anim": aid, "judge": judge, "old": [old_s, old_e], "new": [new_s, new_e]})

    missing = set(targets.keys()) - found_keys
    if missing:
        bnd.Dispose()
        raise RuntimeError(f"{boss}: missing expected TAE Event 1 targets: {sorted(missing)}")

    te.Bytes = to_memory(tae.Write())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(out_path)

    # Readback verification
    chk = read_binder(sf.BND3, str(out_path))
    chk_te = next(f for f in chk.Files if ntpath.basename(str(f.Name)).lower() == tae_name.lower())
    chk_tae = read_file(sf.TAE, chk_te.Bytes)
    counts_after = _count_events(chk_tae)
    assert counts_after == counts_before, f"TAE event counts changed: {counts_before} vs {counts_after}"
    for a in chk_tae.Animations:
        aid = int(a.ID)
        for e in a.Events:
            if int(e.Type) != 1:
                continue
            raw = bytes(e.GetParameterBytes(False))
            if len(raw) < 12:
                continue
            _, _, judge = struct.unpack_from("<iii", raw, 0)
            if (aid, judge) in targets:
                exp_s, exp_e = targets[(aid, judge)]
                assert abs(float(e.StartTime) - exp_s) < 1e-4 and abs(float(e.EndTime) - exp_e) < 1e-4
    chk.Dispose()

    return {
        "boss": boss,
        "in": str(in_path),
        "out": str(out_path),
        "updated": updated,
        "tae_128_preserved": counts_after.get(128, 0),
        "verified": True,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boss", required=True, choices=sorted(STOMP_TAE_SPECS.keys()))
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--sf-dir", type=Path, default=None)
    args = ap.parse_args()
    res = apply_stomp_tae(args.boss, args.in_path, args.out_path, sf_dir=args.sf_dir)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
