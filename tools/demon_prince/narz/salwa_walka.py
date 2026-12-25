"""salwa_walka.py ANGLE SEC - the volley of the hanging orbs in the shipped fight (run beside faza2.py): sets homingAngle of bullet 502066 in the memory of the running game (0x82, 6 in the pack), waits until the Prince starts 3013,
puts the player 14 m away with the camera on the orbs, and prints every loss of HP from then on with the time after the start of the clip. Volleys leave the orbs 6.4-9.6 s after it."""
import math, struct, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import mem, podmien, dsr_drive as d
g = mem.Game(); v, end = int(sys.argv[1]), time.time() + float(sys.argv[2]); a = podmien.find(g, 502066); assert a and struct.unpack("<h", g.rd(a[0] + 0x82, 2))[0] in (6, v), "row not found"; [g.wr(x + 0x82, struct.pack("<h", v)) for x in a]; print("homingAngle", v, "rows", len(a), flush=True); seen = 0
while time.time() < end:
    for t, c in g.demons().items():
        if g.anim(c) != 3013 or time.time() - seen < 14: continue
        seen = t0 = time.time(); p = g.player(); b = g.pos(c); time.sleep(3.1); best = max(((b[0] + 14 * math.sin(k / 8 * 6.283), b[2] + 14 * math.cos(k / 8 * 6.283)) for k in range(8)), key=lambda q: -math.dist(q, (385, 112))); y = math.atan2(best[0] - b[0], best[1] - b[2]); g.warp(p, best[0], b[1] + .1, best[1], y); time.sleep(.3)
        try: d.main("focus;tap Q 60")
        except SystemExit as e: print(e)
        h = g.hp(p)[0]; H = []; print(f"3013 at {time.strftime('%H:%M:%S')}, demon {[round(x) for x in b[:3]]}, player now at {[round(x) for x in best]}", flush=True)
        while time.time() - t0 < 13:
            n = g.hp(p)[0]
            if n < h: H.append((round(time.time() - t0, 2), n - h, g.anim(c)))
            h = n; time.sleep(.008)
        print("hits (s after the start, HP, clip of the demon)", H, flush=True)
    time.sleep(.05)
