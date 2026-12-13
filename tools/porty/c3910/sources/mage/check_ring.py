r"""Can the nova ring be rolled? Medium roll (a00_710, its real root motion and JT8 window) against the damage ring.

  python check_ring.py        prints, for each start distance and roll direction, the share of roll timings that avoid the hit
"""
import ntpath
import sys
from pathlib import Path

import numpy as np

REPO = Path(r"G:\Projekty\workspace\ds1-elden-port")
sys.path[:0] = [str(Path(__file__).resolve().parent), str(REPO / "tools")]
import mage_package as mp  # noqa: E402
from make_jump_variants import find_reference_frame  # noqa: E402
from sfbridge import load_soulsformats, read_binder  # noqa: E402

IFRAMES, BODY = 0.433, 0.4
sf = load_soulsformats()
rm = None
for p in sorted((REPO / "dist/mods/c0000_er_engine/files/chr").glob("c0000*.anibnd.dcx")):
    for f in read_binder(sf.BND3, str(p)).Files:
        if ntpath.basename(str(f.Name)).lower() == "a00_0710.hkx" and rm is None:
            raw = bytes(f.Bytes.ToArray())
            o, n = find_reference_frame(raw)
            dur = np.frombuffer(raw, "<f4", 1, o - 16)[0]
            z = -np.frombuffer(raw, "<f4", n * 4, o).reshape(-1, 4)[:, 2]
            rm = (np.arange(n) / 30.0, z - z[0])      # n samples at 30 fps
            print(f"roll: {p.name}, clip {dur:.2f} s, {n} samples, moves", [f"{t}s {np.interp(t, *rm):.2f}m" for t in (0.2, 0.433, 0.6, 0.8)])

for aid, life in ((3002, mp.BULLETS[24][1]["life"]), (3009, mp.BULLETS[25][1]["life"])):
    print(f"{aid}: ring {mp.NOVA_V} m/s, +-{mp.NOVA_R} m, stops at {mp.NOVA_V * life:.1f} m; roll started 0.40 s before .. 0.25 s after the blast")
    for d0 in (1.0, 2.0, 3.0, 4.0, 5.0):
        row = []
        for name, a in (("toward", 180), ("sideways", 90), ("away", 0)):
            good, n = 0, 0
            for t0 in np.arange(-0.40, 0.251, 0.01):   # roll start relative to the blast
                t = np.arange(0, life, 0.005)
                m = np.interp(np.maximum(t - t0, 0), *rm)
                x, y = d0 + m * np.cos(np.radians(a)), m * np.sin(np.radians(a))
                touch = np.abs(np.hypot(x, y) - mp.NOVA_V * t) < mp.NOVA_R + BODY
                safe = (t - t0 >= 0) & (t - t0 < IFRAMES)
                good += not (touch & ~safe).any()
                n += 1
            row.append(f"{name} {100 * good / n:3.0f}% ({0.01 * good:.2f} s)")
        print(f"   {d0:.0f} m: " + ", ".join(row))
