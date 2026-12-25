"""zasieg.py CLIP SEC DIST... - lab, AI off: which distances does a clip reach? The Prince stands at (353, 127) facing the player, who stands still DIST m away on the line to (394.7, 101) (free view of 49 m); prints every loss of HP with its time."""
import math, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab
c, sec, D = int(sys.argv[1]), float(sys.argv[2]), [float(x) for x in sys.argv[3:]]; g = mem.Game(); b, p = lab.boss(g), g.player(); bx, bz, dx, dz = 353.0, 127.0, 41.7 / 49.1, -26 / 49.1; y = math.atan2(-dx, -dz)
for d in D:
    g.set_hp(p, g.hp(p)[1]); g.warp(b, bx, -304.1, bz, y); g.warp(p, bx + dx * d, -304.0, bz + dz * d, y + math.pi); time.sleep(1.0); t0 = time.time(); g.set_flag(11415900 + lab.L.ANIMS.index(c)); last = g.hp(p)[0]; hits = []
    while time.time() - t0 < sec:
        h = g.hp(p)[0]
        if h < last: hits.append((round(time.time() - t0, 2), h - last))
        if h < 700: g.set_hp(p, g.hp(p)[1]); h = g.hp(p)[0]
        last = h; time.sleep(.01)
    print(f"{c} at {d:4.0f} m: {hits}", flush=True)
