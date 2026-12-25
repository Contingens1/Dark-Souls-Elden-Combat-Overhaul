"""meteor_tor.py PLACE[:FIELD=VALUE,...] ... - lab: every meteor of 3012 (carriers 502012 / 013 / 015, first leg of the fall 502017 / 019 / 018 which passes through rock, second leg 502069) read from the memory of the running game: height of the birth of the rock, its highest point, where it ends and how far from the player.
PLACE = south (408.7 / 73.6, player 30 m in front: the places of the fight wybMw) | mid (353 / 127, the usual lab place) | X/Z/DIST. FIELD=VALUE changes the carriers only in memory (vel, life = factor, grav; rock: turn = homingAngle), e.g. south:vel=20,life=.8
Floor Y -304. The game's map collision has a rock ceiling 26 m above the floor for Z < 100 (narz/strop.py). Log: work/salwa/meteory.json"""
import json, math, struct, sys, time; from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import salwa_tor as S, podmien, lab, dsr_drive as d
g, b, p = S.g, S.b, S.p; CAR, LEG1, ROCK, BLAST = (502012, 502013, 502015), (502017, 502018, 502019), 502069, 502014; FLAG = 11415900 + lab.L.ANIMS.index(3012); F = -304.0; LOG = S.N / "work/salwa/meteory.json"; S.BOX = ((290, 470), (-330, -230), (30, 210)); say = S.say
PL = dict(south=(408.7, 73.6, 30.3, math.atan2(10.6, -28.4)), mid=(353.0, 127.0, 34.0, S.Y))
def poll(blk):
    raw = g.rd(blk[0], blk[1] - blk[0]); out = []; q = np.frombuffer(raw, "<i4")
    for v in (*CAR, *LEG1, ROCK, BLAST):
        for j in np.nonzero(q == v)[0] * 4:
            if j + S.OFF + 12 <= len(raw) and S.ok(r := struct.unpack_from("<3f", raw, j + S.OFF)): out.append((int(j), v, r))
    return out
def run(place, ch, blk):
    x, z, D, yaw = PL[place] if place in PL else (*map(float, place.split("/")), S.Y); u = (-math.sin(yaw), -math.cos(yaw)); q0 = (x + u[0] * D, -304.0, z + u[1] * D); saved = []
    for k, v in ch.items():
        for i in ((*LEG1, ROCK) if k == "turn" else CAR):
            for a in ROWS[i]:
                off, f = dict(vel=(VEL, "f"), life=(0x10, "f"), grav=(GRAV, "f"), turn=(0x82, "h"))[k]; n = 4 if f == "f" else 2; old = g.rd(a + off, n); saved.append((a + off, old))
                if k == "vel": [saved.append((a + o, g.rd(a + o, 4))) or g.wr(a + o, struct.pack("<f", v)) for o in (VEL, VMAX)]
                elif k == "grav": [saved.append((a + o, g.rd(a + o, 4))) or g.wr(a + o, struct.pack("<f", v)) for o in (GRAV, GRAV + 4)]
                elif k == "life": g.wr(a + off, struct.pack("<f", struct.unpack("<f", old)[0] * v))
                else: g.wr(a + off, struct.pack("<h", int(v)))
    time.sleep(max(0, S.LAST + 13 - time.time())); g.set_hp(p, g.hp(p)[1]); g.warp(b, x, -304.1, z, yaw); g.warp(p, *q0, yaw + math.pi); time.sleep(1.2); g.warp(b, x, -304.1, z, yaw); time.sleep(.4); g.set_flag(FLAG); t = time.time()
    while g.flag(FLAG)[FLAG] and time.time() - t < 3: time.sleep(.002)
    S.LAST = t0 = time.time(); C, V, H, BL = {}, [], [], []; h = g.hp(p)[0]; old = {}
    while (t := time.time() - t0) < 14.5:
        c = g.hp(p)[0]
        if c < h: H.append((round(t, 2), h - c)); g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
        h = c
        for j, v, r in poll(blk):
            if v == BLAST:
                if j not in old or math.dist(old[j], r) > .5: BL.append((round(t, 2), r))
                old[j] = r; continue
            k = (j, v); y = C.get(k)
            if y and (math.dist(y["q"], r) > 4 or t - y["t"] > .3): V.append(C.pop(k)); y = None
            if not y: C[k] = y = dict(v=v, t0=t, s=r, q=r, t=t, top=r[1])
            if math.dist(y["q"], r) > .01: y["t"] = t
            y["q"] = r; y["top"] = max(y["top"], r[1])
        time.sleep(.001)
    V += C.values(); V = sorted((v for v in V if math.dist(v["s"], v["q"]) > 1), key=lambda v: v["t0"]); me = g.pos(p); [g.wr(a, o) for a, o in reversed(saved)]
    car = [v for v in V if v["v"] in CAR]; rock = [v for v in V if v["v"] == ROCK]; near = lambda q: math.dist((q[0], q[2]), (me[0], me[2]))
    say(f"== {place} {ch} | demon {[round(v, 1) for v in g.pos(b)[:3]]} player {[round(v, 1) for v in me[:3]]} | carriers {len(car)}, start {sorted({round(v['s'][1] - F, 1) for v in car})[:4]} m up, top {[round(v['top'] - F, 1) for v in car]}")
    leg = [v for v in V if v["v"] in LEG1]; say("   first legs: (bullet, highest, height at the end)", [(v["v"] % 100, round(v["top"] - F, 1), round(v["q"][1] - F, 1)) for v in leg])
    say("   rocks: born at", [round(v["s"][1] - F, 1) for v in rock], "highest", [round(v["top"] - F, 1) for v in rock]); say("   end height over the floor", [round(v["q"][1] - F, 1) for v in rock]); say("   end from the player (m, flat)", [round(near(v["q"]), 1) for v in rock], "time in the air", [round(v["t"] - v["t0"], 1) for v in rock], "end at", [round(v["t"], 1) for v in rock])
    say("   blasts: height, distance", [(t, round(r[1] - F, 1), round(near(r), 1)) for t, r in BL]); say("   hits", H)
    return dict(place=place, ch=ch, me=me[:3], rocks=[dict(t0=v["t0"], t=v["t"], s=v["s"], q=v["q"], top=v["top"]) for v in rock], cars=[dict(v=v["v"], t0=v["t0"], t=v["t"], s=v["s"], q=v["q"], top=v["top"]) for v in car], blasts=BL, hits=H, when=time.strftime("%d.%m %H:%M"))
if __name__ == "__main__":
    S.target()
    ROWS = {i: podmien.find(g, i) for i in (*CAR, *LEG1, ROCK)}; raw = g.rd(ROWS[502012][0], 0xD0); fl = lambda v, a=0x1C: next(o for o in range(a, 0x80, 4) if abs(struct.unpack_from("<f", raw, o)[0] - v) < 1e-4)
    VEL = fl(26.0); VMAX = fl(26.0, VEL + 4); GRAV = fl(14.0); say("offsets", hex(VEL), hex(VMAX), hex(GRAV)); blk = S.pool(); L = json.loads(LOG.read_text()) if LOG.exists() else []
    for a in sys.argv[1:]: a, _, c = a.partition(":"); L.append(run(a, {k: float(v) for k, v in (x.split("=") for x in c.split(",") if x)}, blk)); LOG.write_text(json.dumps(L, default=float), encoding="utf-8")
