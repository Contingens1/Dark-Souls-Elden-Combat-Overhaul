"""brzeg.py CLIP DIST SEC PREFIX OFFSET... - lab: the player stands DIST m ahead of the demon, OFFSET m to the side of its axis; prints the HP lost and records pictures: is the damage as wide as the picture?"""
import math, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, dsr_drive as d
c, D, sec, pre = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]; g = mem.Game(); O = Path(__file__).resolve().parents[1] / "obrazy"; b, p = lab.boss(g), g.player(); dx, dz = 41.7 / 49.1, -26 / 49.1; y = math.atan2(-dx, -dz); d.main("focus")
for o in map(float, sys.argv[5:]):
    g.set_hp(p, g.hp(p)[1]); g.warp(b, 353.0, -304.1, 127.0, y); g.warp(p, 353 + dx * D - dz * o, -304.0, 127 + dz * D + dx * o, y + math.pi); time.sleep(.7)
    r = lab.record(O / f"{pre}_{o:g}", sec, 8); time.sleep(.6); t = time.time(); g.set_flag(11415900 + lab.L.ANIMS.index(c)); h = g.hp(p)[0]; H = []
    while time.time() - t < sec - .6:
        n = g.hp(p)[0]
        if n < h: H.append((round(time.time() - t, 2), n - h))
        h = n; time.sleep(.01)
    r.wait(); print(f"BRZEG {c} {D:g} m, {o:g} m aside: {H or 'no hit'}", flush=True)
