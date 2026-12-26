"""komplet.py PREFIX CLIP:DIST:SEC ... - lab, Prince skin: records each clip once at the given distance (free view line of zasieg.py), HP refilled; pictures for the comparison with DS3"""
import math, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, dsr_drive as d
g = mem.Game(); O = Path(__file__).resolve().parents[1] / "obrazy"; b, p = lab.boss(g), g.player(); dx, dz = 41.7 / 49.1, -26 / 49.1; y = math.atan2(-dx, -dz); d.main("focus")
for a in sys.argv[2:]:
    c, dist, sec = a.split(":"); D = float(dist); g.set_hp(p, g.hp(p)[1]); g.warp(b, 353.0, -304.1, 127.0, y); g.warp(p, 353 + dx * D, -304.0, 127 + dz * D, y + math.pi); time.sleep(1.0)
    if not g.locked(): d.main("tap Q 80"); time.sleep(.5)
    r = lab.record(O / f"{sys.argv[1]}_{c}", float(sec), 8); time.sleep(1.0); g.set_flag(11415900 + lab.L.ANIMS.index(int(c))); r.wait(); time.sleep(.5); print(c, flush=True)
