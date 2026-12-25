"""salwa_tor.py MODE[:DIST[:TURN]] ... - lab: every comet of the hanging orbs (3013, bullet 502066) read from the memory of the running game: where it starts, how far from the player it passes, and every loss of HP beside it.
MODE: stand | run (sprint sideways all the time) | roll<KEY><LEAD ms> (one roll per volley 1, 3, 5: rollD150 = to the right, roll begins 150 ms before the comets arrive) | mash (after every hit the player rolls as soon as he can) | raw (stand, prints the path of every comet) | film (stand, filmed to obrazy/film/salwa_tor.mkv)
DIST = metres from the demon (default 14). TURN = homingAngle of the aimer 502067 from now on, only in memory. Needs demon_prince_noc_lab_walka.bat (see target()). Log: work/salwa/tor.json"""
import json, math, struct, sys, threading, time; from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, podmien, dsr_drive as d
N = Path(__file__).resolve().parents[1]; LOG = N / "work/salwa/tor.json"; COMET, AIMER, ORB, FUSES = 502066, 502067, 502010, range(502060, 502066); OFF = 0x68; LAT = .11; BOX = ((290, 470), (-330, -250), (30, 210))
g = mem.Game(); b, p = lab.boss(g), g.player(); B = (353.0, -304.1, 127.0); U = (41.7 / 49.1, -26 / 49.1); Y = math.atan2(-U[0], -U[1]); FLAG = 11415900 + lab.L.ANIMS.index(3013); say = lambda *a: print(*a, flush=True); LAST = 0.0
def place(D): return (B[0] + U[0] * D, -304.0, B[2] + U[1] * D)
def start(D):
    """everybody in his place, clip 3013; returns the moment it started (the event clears the flag in the frame in which it forces the clip)"""
    global LAST
    time.sleep(max(0, LAST + 16.5 - time.time())); g.set_hp(p, g.hp(p)[1]); g.warp(b, *B, Y); g.warp(p, *place(D), Y + math.pi); time.sleep(1.0)
    if not g.locked(): d.main("tap Q 80"); time.sleep(.5)
    g.warp(b, *B, Y); g.warp(p, *place(D), Y + math.pi); time.sleep(.5); g.set_flag(FLAG); t = time.time()
    while g.flag(FLAG)[FLAG]:
        if time.time() - t > 3: raise SystemExit("clip 3013 did not start")
        time.sleep(.002)
    LAST = time.time(); return LAST
def target():
    """a real target: the pair fight of the shipped script starts (lab_build.py walka), both demons attack, then all AI is frozen (panel key 5) and the other demon is sent to the far side.
    In the plain lab the demon never takes a target: every aimed bullet then flies straight ahead of him (12-25, three sessions lost to it)."""
    mark = N / "work/salwa/zamrozone.txt"
    if mark.exists() and mark.read_text() == str(g.pid): say("already frozen in this run of the game"); return   # the panel key is a switch
    g.warp(p, 396.0, -304.0, 104.0, 0.0); t = time.time(); seen = set()
    while time.time() - t < 60:
        g.set_hp(p, g.hp(p)[1]); a = g.anim(b)
        if a and 3000 <= a < 4000: seen.add(a)
        if len(seen) >= 2: break
        time.sleep(.05)
    d.main("focus;tap 5 80"); time.sleep(1.0); q = g.pos(b); time.sleep(1.5); o = g.demons().get(mem.PAIN); o and g.warp(o, 330.0, -304.1, 150.0, 0.0); time.sleep(1.0)
    say("clips before the freeze", seen, "| moved after it", round(math.dist(q[:3], g.pos(b)[:3]), 2), "m | player", g.hp(p)); assert seen, "he did not attack: no target"; mark.write_text(str(g.pid))
def ok(q): return all(BOX[i][0] < q[i] < BOX[i][1] for i in range(3))
def pool(live=False):
    """the block of memory with the live bullets: search for the orbs and fuses (they hang for 4-7 s) while they live, first region with two or more real positions wins"""
    t0 = time.time() - 3.2 if live else start(14); live or time.sleep(3.2); a, m = 0x10000, podmien.MBI(); k = mem.k; ids = np.array([ORB, *FUSES], "<i4"); import ctypes
    k.VirtualQueryEx.argtypes = [mem.W.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
    while a < 0x7FFFFFFF0000 and k.VirtualQueryEx(g.h, a, ctypes.byref(m), ctypes.sizeof(m)):
        if m.state == 0x1000 and m.prot in (4, 0x40) and m.size < 0x40000000:
            for o in range(0, m.size, 0x2000000):
                raw = g.rd(m.base + o, min(0x2000000, m.size - o))
                if not raw: continue
                q = np.frombuffer(raw[:len(raw) // 4 * 4], "<i4"); hit = [int(j) * 4 for j in np.nonzero((q >= 502010) & (q <= 502065))[0] if q[j] in ids]
                good = [h for h in hit if h + OFF + 12 <= len(raw) and ok(struct.unpack_from("<3f", raw, h + OFF))]
                if len(good) >= 2: lo = max(m.base, m.base + o + good[0] - 0xC0000); hi = min(m.base + m.size, m.base + o + good[-1] + 0xC0000); say(f"bullets at {hex(m.base + o + good[0])}, {len(good)} seen, block {(hi - lo) // 1024} KB, {time.time() - t0 - 3.2:.1f} s"); return lo, hi
        a = m.base + m.size
    raise SystemExit("bullets not found")
def bullets(lo, hi):
    raw = g.rd(lo, hi - lo); out = []
    if raw:
        q = np.frombuffer(raw, "<i4")
        for v in (COMET, AIMER):
            for j in np.nonzero(q == v)[0] * 4:
                if j + OFF + 12 <= len(raw) and ok(r := struct.unpack_from("<3f", raw, j + OFF)): out.append((int(j), v, r))
    return out
def body(c, q):   # distance from a comet to the player's upright axis (feet + 0.3 .. 1.5 m)
    y = min(max(c[1], q[1] + .3), q[1] + 1.5); return math.dist(c, (q[0], y, q[2]))
def roll(key): d.main(f"down {key};sleep 40;tap SPACE 50;sleep 200;up {key}")
def run(mode, D, blk, t0=None, who=None, sec=16.4):
    """t0 + who = the shipped fight: the Prince (character who) started 3013 by himself at t0"""
    lead = int(mode[5:]) / 1000 if mode.startswith("roll") else None; key = mode[4] if lead is not None else None; film = None
    if mode == "film": import laser_film as F; d.main("focus"); r = d.rect(d.window()); film = F.Film((r[0], r[1], min(r[2], 1920), min(r[3], 1080)), F.O / "salwa_tor.mkv"); time.sleep(.6)
    fight = t0 is not None; t0 = t0 or start(D); C, V, H, P, R = {}, [], [], [], []; h = g.hp(p)[0]; th = []; stop = threading.Event(); aims = {}
    if mode == "run":
        def sprint():
            time.sleep(max(0, t0 + 6.0 - time.time()))
            d.main("down D;sleep 60;down SPACE;sleep 9400;up SPACE;up D")   # one way all the time: a circle around the locked demon
        th.append(threading.Thread(target=sprint)); th[0].start()
    while (t := time.time() - t0) < sec:
        L = bullets(*blk); q = g.pos(p); a = g.anim(p); c = g.hp(p)[0]; P.append((round(t, 3), a, [round(v, 2) for v in q[:3]]))
        for j, v, r in L:
            if v == AIMER: aims.setdefault((j, round(t)), (round(t, 2), r)); continue
            x = C.get(j)
            if x and (math.dist(x["q"], r) > 4 or t - x["t"] > .3): V.append(C.pop(j)); x = None
            if not x: C[j] = x = dict(t0=t, s=r, q=r, t=t, near=99.0, tn=t, me=q[:3], path=[])
            if math.dist(x["q"], r) > .01:
                if "mv" not in x: x.update(mv=1, t0=t, s=r, near=99.0, me=q[:3], path=[])   # dead bullets stay in memory at their last place: a comet begins when it moves
                x["t"] = t
            x["q"] = r; n = body(r, q); x["path"].append((round(t, 3), [round(z, 1) for z in r]))
            if n < x["near"]: x["near"], x["tn"] = n, t
        if c < h:
            H.append((round(t, 3), h - c, a, *((g.anim(who),) if fight else ())))
            if mode == "mash": th.append(k := threading.Thread(target=lambda: d.main("down D;sleep 30;" + "tap SPACE 40;sleep 60;" * 11 + "up D"))); k.start()
        if c < 900: g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
        h = c
        F = [x for x in C.values() if "mv" in x]
        if key and F:   # the newest volley: when will it be here (only comets that move: dead ones stay in memory and spoiled the timing at 25 m)
            new = max(x["t0"] for x in F); W = [x for x in F if new - x["t0"] < .1]; eta = min(x["t0"] + max(0, body(x["s"], q) - .7) / 22 for x in W)
            if (not R or new - R[-1][1] > 1.0) and t > eta - lead - LAT: R.append((round(t, 3), new, round(eta, 3))); k = threading.Thread(target=roll, args=(key,)); k.start(); th.append(k)
        time.sleep(.001)
    stop.set(); [k.join() for k in th]; film and film.stop(t0); V += C.values(); V = [v for v in V if "mv" in v and v["path"] and math.dist(v["s"], v["q"]) > 1]; G = []
    for v in sorted(V, key=lambda v: v["t0"]):
        if G and v["t0"] - G[-1][0]["t0"] < .15: G[-1].append(v)
        else: G.append([v])
    out = dict(mode=mode, dist=D, aimers=sorted(x[0] for x in aims.values()), volleys=[], hits=H, rolls=[r[0] for r in R], anims=[x for i, x in enumerate(P) if not i or x[1] != P[i - 1][1]])
    say(f"== {mode} at {D:g} m | volleys {len(G)}, comets {len(V)}, aimers {len(aims)}")
    for v in G:
        near = sorted(v, key=lambda x: x["near"]); arr = near[0]["tn"]; hit = [x for x in H if -.12 < x[0] - arr < .25]; st = [r for r in out["anims"] if r[1] is not None and 690 <= r[1] < 730 and -1 < r[0] - arr < .3]
        e = dict(t0=round(v[0]["t0"], 2), start=[round(z, 1) for z in v[0]["s"]], up=round(v[0]["s"][1] - v[0]["me"][1], 1), arrive=round(arr, 2), spread=round(max(x["tn"] for x in v) - min(x["tn"] for x in v), 2), near=[round(x["near"], 2) for x in near], hit=[(round(x[0] - arr, 2), *x[1:]) for x in hit], roll=round(arr - st[-1][0], 2) if st else None)
        e["paths"] = [x["path"][::4] + x["path"][-1:] for x in v]; out["volleys"].append(e); say(f"   +{e['t0']:.2f} from {e['up']} m up, arrives +{e['arrive']:.2f}, passes at {e['near']} m | {'HIT ' + str(e['hit']) if hit else 'clean'}" + (f" | roll began {e['roll']:+.2f} s before" if st else ""))
        if mode == "raw": [say("        ", len(x["path"]), "reads", x["path"][0], x["path"][len(x["path"]) // 2], x["path"][-1]) for x in v]
    A = out["anims"]; say("   all HP losses:", H, "| flinches", [(x[1], round(y[0] - x[0], 2)) for x, y in zip(A, A[1:]) if x[1] and 2000 <= x[1] < 2100], "| rolls began", [x[0] for x in A if x[1] and 690 <= x[1] < 730]); return out
if __name__ == "__main__":
    target(); blk = pool(); L = json.loads(LOG.read_text()) if LOG.exists() else []
    AIM = podmien.find(g, AIMER)
    for m in sys.argv[1:]:
        if m.startswith("dmg"):   # dmg1 = damage level 1 (length of the flinch) of the comet from now on, only in memory
            import wiersz; A, old = wiersz.find(g, "AtkParam_Npc", 502056, "dmgLevel"); [g.wr(a, bytes([int(m[3:])])) for a in A]; say("damage level", old, "->", m[3:], "rows", len(A)); continue
        m, _, D = m.partition(":"); D, _, turn = D.partition(":"); turn and [g.wr(a + 0x82, struct.pack("<h", int(turn))) for a in AIM]; turn and say("homingAngle of the aimer", turn)
        L.append(run(m, float(D or 14), blk) | dict(when=time.strftime("%d.%m %H:%M"))); LOG.write_text(json.dumps(L, default=float), encoding="utf-8")
