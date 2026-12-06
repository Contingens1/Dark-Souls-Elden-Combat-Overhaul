"""
jump_jt51_end.py - set the end of the JT51 window (Disable Fall Motion) in the ER jump animations 900 / 901 / 902.

Test 1t (2026-12-06): a foot pops at a fixed moment near the jump's apex, also in the standing jump; the ER clips are
smooth there (Blender, blender_skok.md). In the mod's TAE JT51 ends at 0.567 s in all three jumps, where JT66 (Special
Transition) starts: candidate = the game's fall motion switching on at the end of JT51. Experiment: move the end.

Usage: python tools/jump_jt51_end.py --end 0.700 [--anims 900 901 902] [--anibnd PATH] [--dry-run]
       python tools/jump_jt51_end.py --table
"""
from __future__ import annotations

import argparse
import ntpath
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MOD_ANI = ROOT / "dist" / "mods" / "c0000_er_engine" / "files" / "chr" / "c0000.anibnd.dcx"
JT = 51


def jt_of(ev):
    p = bytes(ev.GetParameterBytes(False))
    return struct.unpack_from("<i", p)[0] if int(ev.Type) == 0 and len(p) >= 4 else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="End of JT51 in the jump animations.")
    ap.add_argument("--end", type=float)
    ap.add_argument("--anims", type=int, nargs="+", default=[900, 901, 902])
    ap.add_argument("--anibnd", type=Path, default=MOD_ANI)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--table", action="store_true")
    args = ap.parse_args(argv)
    if args.end is None and not args.table:
        ap.error("--end or --table")
    anibnd = args.anibnd.resolve()
    load_soulsformats()
    from SoulsFormats import BND3, TAE

    bnd = read_binder(BND3, str(anibnd))
    f = next(x for x in bnd.Files if ntpath.basename(x.Name).lower() == "a00.tae")
    tae = read_file(TAE, f.Bytes)
    changed = 0
    for a in tae.Animations:
        if int(a.ID) not in args.anims:
            continue
        events = list(a.Events)
        idx = [i for i, e in enumerate(events) if jt_of(e) == JT]
        if not idx:
            print(f"  {a.ID}: no JT{JT}")
            continue
        for i in idx:
            e = events[i]
            old = float(e.EndTime)
            if args.table or abs(old - args.end) < 0.001:
                print(f"  {a.ID}: JT{JT} {float(e.StartTime):.3f}-{old:.3f}")
                continue
            events[i] = TAE.Event(float(e.StartTime), args.end, e.Type, e.Unk04, e.GetParameterBytes(False), False)
            print(f"  {a.ID}: JT{JT} {float(e.StartTime):.3f}-{old:.3f} -> end {args.end:.3f}")
            changed += 1
        if changed:
            a.Events.Clear()
            for e in events:
                a.Events.Add(e)
    if args.table or args.dry_run or not changed:
        print(f"{'table' if args.table else 'dry run' if args.dry_run else 'nothing to change'}: {changed} events")
        bnd.Dispose()
        return 0
    f.Bytes = to_memory(tae.Write())
    tmp = anibnd.with_suffix(".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(anibnd)
    print(f"OK: {changed} events changed in {anibnd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
