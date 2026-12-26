"""przewrot.py CLIP DIST SEC [KEYS] [LEAD] - lab, AI off: does one roll avoid the clip? First a reference run (player stands), then one roll per key (default A D S), pressed LEAD s (default .12) before the first hit of the reference.
Prints every loss of HP (time from the start of the clip). No pictures; same places as zasieg.py."""
import math, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, dsr_drive as d
c, dist, sec = int(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); keys = sys.argv[4] if len(sys.argv) > 4 else "ADS"; lead = float(sys.argv[5]) if len(sys.argv) > 5 else .12
g = mem.Game(); b, p = lab.boss(g), g.player(); bx, bz, dx, dz = 353.0, 127.0, 41.7 / 49.1, -26 / 49.1; y = math.atan2(-dx, -dz); d.main("focus")
def run(key=None, at=0):
    g.set_hp(p, g.hp(p)[1]); g.warp(b, bx, -304.1, bz, y); g.warp(p, bx + dx * dist, -304.0, bz + dz * dist, y + math.pi); time.sleep(1.0)
    if not g.locked(): d.main("tap Q 80"); time.sleep(.5)
    t0 = time.time(); g.set_flag(11415900 + lab.L.ANIMS.index(c)); last = g.hp(p)[0]; hits = []; done = key is None; tr = 0
    import threading
    def roll(): time.sleep(max(0, at - .05 - (time.time() - t0))); d.main(f"down {key};sleep 40;tap SPACE 50;sleep 250;up {key}")
    if key: th = threading.Thread(target=roll); th.start()
    while time.time() - t0 < sec:
        h = g.hp(p)[0]
        if h < last: hits.append((round(time.time() - t0, 2), h - last))
        if h < 700: g.set_hp(p, g.hp(p)[1]); h = g.hp(p)[0]
        last = h; time.sleep(.005)
    if key: th.join()
    time.sleep(1.2); return hits
r = run(); print(f"{c} at {dist:.0f} m, standing: {r}", flush=True)
if r:
    for k in keys: print(f"   roll {k} at {r[0][0] - lead:.2f}: {run(k, r[0][0] - lead) or 'clean'}", flush=True)
