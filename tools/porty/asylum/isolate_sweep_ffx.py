"""Isolate the suspected sweep dust by removing only its one-shot TAE events."""

from __future__ import annotations

import argparse
import ntpath
from pathlib import Path
import struct
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from porty_common import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402

SWEEPS = {3002: 7, 3003: 6}
SPAWN_ONE_SHOT_FFX = 96
HAMMER_FFX = (12237, 11, -1)


def is_hammer_ffx(event) -> bool:
    return int(event.Type) == SPAWN_ONE_SHOT_FFX and struct.unpack_from(
        "<iii", bytes(event.GetParameterBytes(False))
    ) == HAMMER_FFX


def remove_sweep_ffx(tae, reduce_right=False) -> dict[int, int]:
    counts = {}
    for attack, expected_count in ({3002: 7} if reduce_right else SWEEPS).items():
        matches = [a for a in tae.Animations if int(a.ID) == attack]
        if len(matches) != 1 or matches[0].EventGroups.Count:
            raise ValueError(f"Unexpected animation layout: {attack}")
        events = matches[0].Events
        dust = [e for e in events if is_hammer_ffx(e)]
        if reduce_right and len(dust) == 2:
            counts[attack] = 0
            continue
        if len(dust) not in ((expected_count,) if reduce_right else (0, expected_count)):
            raise ValueError(f"Unexpected number of hammer FFX events in {attack}: {len(dust)}")
        if reduce_right:
            dust = [event for index, event in enumerate(dust) if index not in (1, 5)]
        for event in dust:
            events.Remove(event)
        counts[attack] = len(dust)
    if not reduce_right and sum(counts.values()) not in (0, sum(SWEEPS.values())):
        raise ValueError("The sweeps must be both original or both isolated")
    return counts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sf-dir", type=Path)
    parser.add_argument("--reduce-right", action="store_true", help="Keep two of seven spawns on the right sweep only")
    args = parser.parse_args()
    base, out = args.base.resolve(), args.out.resolve()
    sf_dir = args.sf_dir.resolve() if args.sf_dir else None
    if base == out:
        parser.error("--out must be separate from --in")
    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    binder = read_binder(sf.BND3, str(base))
    matches = [
        f for f in binder.Files if int(f.ID) == 3000000 or ntpath.basename(str(f.Name)).lower() == "c2232.tae"
    ]
    if len(matches) != 1 or int(matches[0].ID) != 3000000 or ntpath.basename(str(matches[0].Name)).lower() != "c2232.tae":
        parser.error("Expected one entry 3000000 / c2232.tae")
    entry = matches[0]
    tae = read_file(sf.TAE, entry.Bytes)
    try:
        counts = remove_sweep_ffx(tae, args.reduce_right)
    except ValueError as exc:
        parser.error(str(exc))
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / out.name
        if any(counts.values()):
            entry.Bytes = to_memory(tae.Write())
            binder.Write(str(staged))
        else:
            staged.write_bytes(base.read_bytes())
        staged.replace(out)
    print(f"Removed one-shot hammer FFX events: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
