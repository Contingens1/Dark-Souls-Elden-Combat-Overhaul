"""salwa_test.py ANGLE ... - lab: where do the comets of the hanging orbs (3013, bullet 502066) go? AI on so that the demon has a target, homingAngle changed only in the memory of the running game; the player stands 17 m away.
Prints the hits and films obrazy/film/salwa_h<ANGLE>.mkv"""
import struct, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import laser_plansza as P, laser_film as F, podmien, dsr_drive as d
g, p = P.g, P.p; R = {i: podmien.find(g, i) for i in (502012, 502017, 502066)}; raw = {i: g.rd(a[0], 0xD0) for i, a in R.items()}; print("rows", {i: len(a) for i, a in R.items()})
off = [o for o in range(0, 0xCE, 2) if [struct.unpack_from("<h", raw[i], o)[0] for i in (502012, 502017, 502066)] == [0, 50, 6]]; print("homingAngle at", [hex(o) for o in off]); assert len(off) == 1; o = off[0]; a = R[502066][0] + o
d.main("focus"); r = d.rect(d.window()); r = (r[0], r[1], min(r[2], 1920), min(r[3], 1080)); q, look = P.at(17, 6), P.at(0, 0); P.camera(q, look); flag = P.clip(3013)
for v in map(int, sys.argv[1:]):
    g.wr(a, struct.pack("<h", v)); g.set_flag(11415995); time.sleep(1.6); g.warp(p, *q, P.face(q, look)); g.warp(P.b, *P.B, P.YB); time.sleep(.4); f = F.Film(r, F.O / f"salwa_h{v}.mkv"); time.sleep(.6); g.set_flag(flag); z = time.time(); hits = []; h = g.hp(p)[0]
    while g.flag(flag)[flag] and time.time() - z < 3: time.sleep(.002)
    t0 = time.time()
    while time.time() - t0 < 11:
        c = g.hp(p)[0]
        if c < h: hits.append((round(time.time() - t0, 2), c - h, g.anim(P.b))); g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
        h = c; time.sleep(.01)
    f.stop(t0); g.set_flag(11415994); time.sleep(2.5); print(f"homingAngle {v}: hits (time, HP, clip of the demon) {hits}", flush=True)
g.wr(a, struct.pack("<h", 6))
