"""
roll_queue_fix.py - let a second roll pressed during the first one fire at the end of the first one.

Finding (2026-12-05, test 1h): with the mod's animation files a second roll pressed before the end of the first
one never chains (0 of 22); it starts only after the character stops. Vanilla chains 11 of 11.

TAE of roll 710 (a00.tae):
  vanilla: windows JT26 (next dodge) and JT11 (movement) both open at 1.100, every ActivateJumpTableEarly at 1.000.
  mod:     JT26 0.700, JT11 0.733; early JT26 at 0.700 (roll_cancel_er.py --dodge-lead 0), early JT11 at 0.633.
So in the mod the movement cancel becomes active 0.067 s before the next-dodge cancel. With the stick held the
movement cancel ends the roll first; the queued roll request then only fires from idle.

Fix: no ActivateJumpTableEarly event for JT11 (movement) may start before the next-dodge one (JT26) of the same
animation; it is moved to the start of the early JT26 event (or of the JT26 window when there is no early event).
Windows themselves stay. Idempotent.

Usage: python tools/roll_queue_fix.py [--anims 700 ... 723] [--anibnd PATH] [--dry-run]
       python tools/roll_queue_fix.py --table [--anibnd PATH]     (print windows only)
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
ROLLS = [700 + 10 * w + d for w in range(3) for d in range(4)]
DODGE, MOVE = 26, 11


def jt_window(ev):
    p = bytes(ev.GetParameterBytes(False))
    return struct.unpack_from("<i", p)[0] if int(ev.Type) == 0 and len(p) >= 4 else None


def jt_early(ev, early_type):
    p = bytes(ev.GetParameterBytes(False))
    return struct.unpack_from("<h", p)[0] if int(ev.Type) == early_type and len(p) >= 2 else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Movement cancel never before the next-dodge cancel in rolls.")
    ap.add_argument("--anims", type=int, nargs="+", default=ROLLS)
    ap.add_argument("--anibnd", type=Path, default=MOD_ANI)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--table", action="store_true")
    args = ap.parse_args(argv)

    from tae_compare import DSAS, template
    early_type = next(i for i, (name, _) in template(DSAS / "TAE.Template.DS1.xml").items()
                      if name == "ActivateJumpTableEarly")
    load_soulsformats()
    from SoulsFormats import BND3, TAE

    bnd = read_binder(BND3, str(args.anibnd.resolve()))
    f = next(x for x in bnd.Files if ntpath.basename(x.Name).lower() == "a00.tae")
    tae = read_file(TAE, f.Bytes)
    total = 0
    for a in tae.Animations:
        if int(a.ID) not in args.anims:
            continue
        events = list(a.Events)
        win = {j: min(float(e.StartTime) for e in events if jt_window(e) == j)
               for j in (DODGE, MOVE) if any(jt_window(e) == j for e in events)}
        early = {}
        for e in events:
            j = jt_early(e, early_type)
            if j in (DODGE, MOVE):
                early[j] = min(early.get(j, 1e9), float(e.StartTime))
        line = (f"  {a.ID}: window JT26 {win.get(DODGE, -1):.3f} JT11 {win.get(MOVE, -1):.3f}; "
                f"early JT26 {early.get(DODGE, -1):.3f} JT11 {early.get(MOVE, -1):.3f}")
        if args.table or DODGE not in win:
            print(line)
            continue
        floor = round(early.get(DODGE, win[DODGE]), 3)
        changed = 0
        for i, e in enumerate(events):
            if jt_early(e, early_type) == MOVE and float(e.StartTime) < floor - 0.001:
                events[i] = TAE.Event(floor, max(float(e.EndTime), floor + 0.033), e.Type, e.Unk04,
                                      e.GetParameterBytes(False), False)
                changed += 1
        if changed:
            a.Events.Clear()
            for e in events:
                a.Events.Add(e)
        total += changed
        print(line + (f" -> early JT11 {floor:.3f}" if changed else " (ok)"))
    if args.table or args.dry_run:
        print(f"{'table' if args.table else 'dry run'}: {total} events would change")
        bnd.Dispose()
        return 0
    f.Bytes = to_memory(tae.Write())
    tmp = args.anibnd.resolve().with_suffix(".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(args.anibnd.resolve())
    print(f"OK: {total} events changed in {args.anibnd}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
