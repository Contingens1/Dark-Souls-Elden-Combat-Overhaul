"""meteor_punkt.py [TRIES] - lab: does one roll avoid a meteor of 3012 that falls exactly on the player?
A demon without a target throws the meteors at fixed places. The flying bullets are read from the game's memory (found by their Bullet row ID),
two runs give the landing points and times, then the player is put on such a point: standing (must be hit) and rolling LEAD s before the impact.
Everything reported is read back: the impact (the blast 502014 appears), the start of the roll animation, the HP. Full log: work/meteor_punkt.json"""
import ctypes, json, math, struct, sys, threading, time; from collections import Counter; from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, podmien, dsr_drive as d
N = Path(__file__).resolve().parents[1]; O = N / "obrazy"; FALL, BLAST = 502017, 502014; TRIES = int(sys.argv[1]) if len(sys.argv) > 1 else 3
LEADS = (.05, .15, .25, .35); BOX = ((290, 470), (-330, -200), (30, 210)); FLOOR = -304.1
g = mem.Game(); b, p = lab.boss(g), g.player(); dx, dz = 41.7 / 49.1, -26 / 49.1; Y = math.atan2(-dx, -dz); PARK = (353 - dx * 14, -304.0, 127 - dz * 14)
FLAG = 11415900 + lab.L.ANIMS.index(3012); LOG = dict(maps=[], tries=[]); say = lambda *a: print(*a, flush=True)
def save(): (N / "work/meteor_punkt.json").write_text(json.dumps(LOG, indent=0, default=float), encoding="utf-8")
LAST = 0.0
def start():
    """demon back in his place, clip 3012; returns the moment it started (a forced clip runs in another layer, anim() stays -1; the event clears its flag in the frame in which it forces the clip)"""
    global LAST
    time.sleep(max(.7, LAST + 12.2 - time.time())) if g.warp(b, 353.0, -304.1, 127.0, Y) else None; g.warp(b, 353.0, -304.1, 127.0, Y); time.sleep(.5); g.set_flag(FLAG); t = time.time()
    while g.flag(FLAG)[FLAG]:
        if time.time() - t > 3: raise SystemExit("clip 3012 did not start")
        time.sleep(.002)
    LAST = time.time(); return LAST

# ---------- where the bullets are ----------
def regions():
    a, m, out = 0x10000, podmien.MBI(), []; k = mem.k; k.VirtualQueryEx.argtypes = [mem.W.HANDLE, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_size_t]
    while a < 0x7FFFFFFF0000 and k.VirtualQueryEx(g.h, a, ctypes.byref(m), ctypes.sizeof(m)):
        if m.state == 0x1000 and m.prot in (4, 0x40) and m.size < 0x40000000: out.append((m.base, m.size))
        a = m.base + m.size
    return out
def scan(pats):
    out = []; tot = 0
    for base, size in regions():
        for o in range(0, size, 0x4000000):
            raw = g.rd(base + o, min(0x4000000, size - o)); tot += len(raw or b"")
            for kind, pat in pats if raw else ():
                i = raw.find(pat)
                while i >= 0:
                    if (base + o + i) % 4 == 0: out.append((kind, base + o + i, base, size))
                    i = raw.find(pat, i + 1)
    return out, tot
inbox = lambda v: np.all([(v[:, i] > BOX[i][0]) & (v[:, i] < BOX[i][1]) for i in range(3)], axis=0)
def layout(hits, W=0x1000):
    """offset ID -> position: a float triple inside the arena that moves like a falling meteor while the ID stays"""
    C = Counter(); good = {}; t0 = start()
    while time.time() - t0 < 4.4: time.sleep(.01)
    while time.time() - t0 < 11.2:
        A = [g.rd(a - W, 2 * W) for _, a, _, _ in hits]; ta = time.time(); time.sleep(.05); B = [g.rd(a - W, 2 * W) for _, a, _, _ in hits]; dt = time.time() - ta
        for (kind, a, base, size), x, y in zip(hits, A, B):
            if not x or not y or x[W:W + 4] != y[W:W + 4] or x[W:W + 4] != dict(PATS)[kind][:4]: continue
            u, v = (np.lib.stride_tricks.sliding_window_view(np.nan_to_num(np.frombuffer(q, "<f4"), nan=0, posinf=0, neginf=0), 3) for q in (x, y)); s = np.abs(v - u).max(1) / dt
            for j in np.nonzero(inbox(u) & inbox(v) & (s > 2) & (s < 45))[0]: C[kind, int(j) * 4 - W] += 1; good.setdefault((kind, int(j) * 4 - W), {})[a] = (base, size)
    return C, good

rowp = podmien.find(g, FALL); PATS = [("id", struct.pack("<i", FALL))] + [(f"row{i}", struct.pack("<Q", a)) for i, a in enumerate(rowp[:2])]; say("parameter rows of 502017 in memory:", [hex(a) for a in rowp])
d.main("focus"); g.warp(p, *PARK, 0.0); t0 = start()
while time.time() - t0 < 4.6: time.sleep(.01)
HITS, tot = scan(PATS); say(f"scan {time.time() - t0 - 4.6:.1f} s, {tot / 2**30:.1f} GB, hits {Counter(h[0] for h in HITS)}")
if not HITS or len(HITS) > 3000: raise SystemExit("no usable trace of the bullets")
C, good = layout(HITS); say("offsets:", C.most_common(8))
if not C: LOG["hits"] = [(h[0], hex(h[1])) for h in HITS]; save(); raise SystemExit("no moving position near the IDs")
KIND, OFF = min((k for k, n in C.items() if n >= C.most_common(1)[0][1] * .8), key=lambda k: abs(k[1])); S = sorted(good[KIND, OFF]); say("chosen", KIND, hex(OFF), "slots", [hex(a) for a in S], "distances", sorted({y - x for x, y in zip(S, S[1:])})[:8])
base, size = good[KIND, OFF][S[0]]; LO = max(base, S[0] - 0x80000) if OFF >= 0 else max(base - OFF, S[0] - 0x80000); LO -= (LO - S[0]) % 4; HI = min(base + size, S[-1] + 0x80000); one = HI - LO < 0x1000000
LOG.update(kind=KIND, off=OFF, slots=S); say("polled block" if one else "slots polled one by one", hex(LO), (HI - LO) // 1024, "KB")
VAL = {int.from_bytes(dict(PATS)[KIND][:4], "little"): FALL}
if KIND == "id": VAL[BLAST] = BLAST
def bullets():
    raw = g.rd(LO + min(0, OFF), HI - LO) if one else None; out = []
    if raw:
        q = np.frombuffer(raw, "<i4"); sh = -min(0, OFF)
        for v, name in VAL.items():
            for j in np.nonzero(q == v)[0] * 4:
                if (j - sh - (S[0] - LO)) % 16 or not 0 <= j + OFF <= len(raw) - 12: continue
                pos = struct.unpack_from("<3f", raw, j + OFF)
                if all(BOX[i][0] < pos[i] < BOX[i][1] for i in range(3)): out.append((int(j), name, pos))
    else:
        for a in S:
            if (n := VAL.get(g.i(a) & 0xFFFFFFFF)) and (pos := g.f(a + OFF, 3)): out.append((a, n, pos))
    return out
class Track:
    """a meteor = one slot that keeps moving; the impact = its last movement"""
    def __init__(self): self.cur = {}; self.land = []; self.blast = []; self.old = {}
    def feed(self, t, L):
        seen = set()
        for a, n, q in L:
            if n == BLAST:
                if a not in self.old or math.dist(self.old[a], q) > .5: self.blast.append((round(t, 3), [round(v, 2) for v in q]))
                self.old[a] = q; continue
            seen.add(a); c = self.cur.get(a)
            if c and math.dist(c["q"], q) > 3: self.end(a); c = None
            if not c: self.cur[a] = dict(t0=t, q=q, t=t, way=0.0)
            elif (s := math.dist(c["q"], q)) > .02: c.update(q=q, t=t, way=c["way"] + s)
        for a in [a for a, c in self.cur.items() if a not in seen or t - c["t"] > .1]: self.end(a)
    def end(self, a):
        c = self.cur.pop(a)
        if c["way"] > 2: self.land.append(dict(t=round(c["t"], 3), q=[round(v, 2) for v in c["q"]], t0=round(c["t0"], 2), way=round(c["way"], 1)))

# ---------- one run of the clip ----------
def roll(key): d.main(f"down {key};sleep 40;tap SPACE 50;sleep 200;up {key}")
def run(plan=(), rec=None, sec=12.4):
    """plan: dicts(q=point, t=impact time, key=None|D|S, lead)"""
    plan = [dict(x) for x in plan]; plan and g.warp(p, *plan[0]["q"], Y + math.pi)
    g.set_hp(p, g.hp(p)[1]); r = lab.record(O / rec, sec + 1, 8) if rec else None; T = Track(); t0 = start(); H = []; P = []; h = g.hp(p)[0]; put = -1; th = []
    while (t := time.time() - t0) < sec:
        T.feed(t, bullets()); a, c, q = g.anim(p), g.hp(p)[0], g.pos(p); P.append((round(t, 3), a, [round(v, 2) for v in q[:3]]))
        if c < h: H.append((round(t, 3), h - c)); g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
        h = c
        for i, x in enumerate(plan):
            if i > put and t > x["t"] - 1.5: put = i; g.warp(p, *x["q"], Y + math.pi)
            if x.get("key") and not x.get("done") and t > x["t"] - x["lead"] - LAT: x["done"] = True; x["free"] = a; k = threading.Thread(target=roll, args=(x["key"],)); k.start(); th.append(k)
        time.sleep(.001)
    for a in list(T.cur): T.end(a)
    [k.join() for k in th]; r and r.wait(); out = []
    for x in plan:
        near = sorted(T.land, key=lambda l: abs(l["t"] - x["t"]) + math.dist(l["q"][::2], x["q"][::2]))[:1]; L = near[0] if near else None; B = min((e[0] for e in T.blast if abs(e[0] - x["t"]) < .5 and math.dist(e[1][::2], x["q"][::2]) < 3), default=None)
        imp = B if B else (L["t"] if L else None); at = lambda s: min(P, key=lambda e: abs(e[0] - s))[2]
        o = dict(lead=x.get("lead"), key=x.get("key"), point=x["q"], plan=x["t"], impact=imp, land=L, free=x.get("free"), hits=[e for e in H if imp and imp - .3 < e[0] < imp + .9], start=next((e[0] for e in P if e[1] is not None and 690 <= e[1] < 730 and x["t"] - 1 < e[0] < x["t"] + .8), None))
        if imp:
            o["dist"] = [round(math.dist(at(imp + s)[::2], (L or dict(q=x["q"]))["q"][::2]), 2) for s in (0, .25)]
            o["others"] = [(l["t"] - imp, round(math.dist(l["q"][::2], at(l["t"])[::2]), 1)) for l in T.land if l is not L and -.3 < l["t"] - imp < .9 and math.dist(l["q"][::2], at(l["t"])[::2]) < 5]
        out.append(o)
    return T, out, H, P

LAT = .0; lat = []; g.warp(p, *PARK, 0.0); time.sleep(1)
for i in range(3):
    t = time.time(); k = threading.Thread(target=roll, args=("DA"[i % 2],)); k.start()
    while time.time() - t < 1 and not 690 <= (g.anim(p) or 0) < 730: time.sleep(.002)
    lat.append(time.time() - t); k.join(); time.sleep(1.4)
LAT = sorted(lat)[1]; say("key press -> roll animation", [round(v, 3) for v in lat])
for i in range(2):
    g.warp(p, *PARK, 0.0); T, *_ = run(); LOG["maps"].append(dict(land=T.land, blast=T.blast)); save(); say(f"map {i}: {len(T.land)} landings, {len(T.blast)} blasts")
    for l in T.land: say("   ", l["t"], l["q"], "seen from", l["t0"], "way", l["way"])
A, B = (m["land"] for m in LOG["maps"]); E = []
for l in A:
    m = min(B, key=lambda m: abs(m["t"] - l["t"]) * 4 + math.dist(m["q"], l["q"]), default=None)
    if m: E.append(dict(t=(l["t"] + m["t"]) / 2, q=[(x + y) / 2 for x, y in zip(l["q"], m["q"])], dt=abs(l["t"] - m["t"]), dq=math.dist(l["q"], m["q"])))
say("run to run:", [(round(e["dt"], 3), round(e["dq"], 2)) for e in E]); LOG["pairs"] = E; save()
F = [e for e in E if e["dt"] < .12 and e["dq"] < .8 and abs(e["q"][1] - FLOOR) < 2.5 and not any(o is not e and abs(o["t"] - e["t"]) < 1.2 and math.dist(o["q"][::2], e["q"][::2]) < 6 for o in E)]
say("usable on the floor:", [(round(e["t"], 2), [round(v, 1) for v in e["q"]]) for e in F]); PL = []
for e in F:
    if e["t"] > 3 and (not PL or e["t"] - PL[-1]["t"] > 2.6): PL.append(dict(t=e["t"], q=[e["q"][0], e["q"][1] + .15, e["q"][2]]))
if not PL: raise SystemExit("no landing point fit for the test")
def show(o): say(f"  {'stands' if not o['key'] else 'roll ' + o['key'] + ' lead ' + format(o['lead'], '.2f')} | impact {o['impact']} | roll began {'-' if not o['start'] or not o['impact'] else format(o['impact'] - o['start'], '+.3f') + ' s before'} | hits {[(round(t - o['impact'], 2), v) for t, v in o['hits']] if o['impact'] else o['hits']} | from the centre {o.get('dist')} | others {o.get('others')} | free {o['free']}")
for i in range(2):
    _, R, *_ = run(PL, "mp_stoi" if not i else None); LOG["tries"] += R; save(); [show(o) for o in R]
    for x, o in zip(PL, R): x["ok"] = x.get("ok", 0) + bool(o["hits"]); x["t"] = o["impact"] or x["t"]
PL = [x for x in PL if x["ok"] == 2]; say("points where the standing player is always hit:", len(PL))
if not PL: raise SystemExit("the standing player is not hit reliably")
J = [(l, k) for _ in range(TRIES) for l in LEADS for k in "DS"]; n = 0
while J and n < 30:
    X = [dict(x, lead=l, key=k) for x, (l, k) in zip(PL, J)]; _, R, *_ = run(X, "mp_unik" if not n else None); n += 1; J = J[len(X):] + [(o["lead"], o["key"]) for o in R if (not o["impact"] or not o["start"]) and n < 20]; LOG["tries"] += R; save(); [show(o) for o in R]
say("lead key  tries hits")
for l in LEADS:
    for k in "DS": Q = [o for o in LOG["tries"] if o["lead"] == l and o["key"] == k and o["impact"] and o["start"]]; say(f"{l:.2f} {k} {len(Q)} {sum(bool(o['hits']) for o in Q)} real leads {[round(o['impact'] - o['start'], 2) for o in Q]}")
