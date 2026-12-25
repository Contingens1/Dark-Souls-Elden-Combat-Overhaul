"""gra_test.py - tests of the Capra Demon arena in the running game (hold the game lock first: work/log_tools/gra.py). Positions are arena axes (scena.to_local): u across, h up, w depth behind the fog.

  foto PREFIX            the same six pictures every time (AI frozen, no death), for before / after
  mgla N OUT.csv [S]     N times: stand in front of the fog, walk through, stand still for S seconds (default 12): when does the first hit land and who lands it (needs a fresh fight each time: warps to the bonfire between)
  kamera OUT.csv NAME    boss and dogs (AI frozen) put in the middle, locked on, once around along the walls: distance camera - player
  podloga OUT.csv NAME   (AI frozen) walk the whole floor in lanes of 1.5 m: where the player gets stuck or leaves the floor
  walka OUT.csv S NAME   a real fight, the player kept alive: keeps 4.5 m from the boss, goes where there is room, rolls every 2.5 s; camera distance, hits, paths of boss and dogs
  rogi "u,w;.." [u,w]    how fast boss and dogs reach the player in each corner
  widok PREFIX           pictures of the arena from around it and of the fog from the street
  (NAME: floor grid from swoboda.py, przed = stock arena, po = arena_proba)
  stan                   player, boss, dogs: position in arena axes, HP, animation
The game is read (and the player moved) through tools/demon_prince/narz/mem.py; keys through work/log_tools/dsr_drive.py. Stops when the game loses the foreground."""
import csv, math, struct, subprocess, sys, time
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "work/log_tools"), str(R / "tools/demon_prince/narz")]
import dsr_drive as d, mem
import numpy as np
AX = math.radians(32.0); FOG = np.array([-72.75, -43.57, -16.50]); RA = np.array([[math.cos(AX), 0, math.sin(AX)], [0, 1, 0], [-math.sin(AX), 0, math.cos(AX)]])   # as in scena.py (not imported: needs .NET)
loc = lambda p: (np.array(p[:3], float) - FOG) @ RA.T
wor = lambda p: np.array(p[:3], float) @ RA + FOG


class T(mem.Game):
    def __init__(self):
        super().__init__(); self.cam = lambda: self.q(self.q(self.base + 0x1C6E188) + 0x10)
    def camera(self):
        """(position, forward) of the camera, world."""
        r = self.f(self.cam() + 0x10, 16); return np.array(r[12:15]), np.array(r[8:11])
    def cast(self):
        """boss and the dogs inside the arena box: [(name, address)]."""
        out = []
        for c in self.enemies():
            p, h = self.pos(c), self.hp(c)
            if not p or not h[1] or not h[0]: continue   # the second pair of dogs is always killed by the map script
            q = loc(p)
            if -14 < q[0] < 24 and (-.5 < q[2] < 44 or h[1] in (1176, 100) and q[2] > -9) and -3 < q[1] < 9: out.append(("boss" if h[1] > 500 else f"dog{sum(n[:3] == 'dog' for n, _ in out) + 1}", c))   # NpcThink is not set before they wake: told apart by the HP
        return out
    def go(self, u, w, du=0, dw=1, h=.15):
        """Put the player at (u, w) looking along (du, dw)."""
        x, y, z = wor((u, h, w)); f = np.array([du, 0, dw]) @ RA; self.warp(self.player(), x, y, z, math.atan2(f[0], f[2]) + math.pi); time.sleep(.5)
    def aim(self, du, dw, pitch=8):
        """Turn the camera with the mouse until it looks along (du, dw), pitch degrees down."""
        f = np.array([du, 0, dw]) @ RA; want = math.degrees(math.atan2(f[0], f[2])); k = [6.0, 6.0]; last = None
        for n in range(40):
            v = self.camera()[1]; yaw = math.degrees(math.atan2(v[0], v[2])); p = -math.degrees(math.asin(max(-1, min(1, v[1]))))
            e = [(want - yaw + 180) % 360 - 180, pitch - p]
            if abs(e[0]) < 2 and abs(e[1]) < 3: break
            if last:   # learn mouse counts per degree (sign included)
                for i, m in ((0, (yaw - last[0] + 180) % 360 - 180), (1, p - last[1])):
                    if abs(m) > .3 and last[2 + i]: k[i] = max(-60, min(60, last[2 + i] / m))
            mv = [int(max(-400, min(400, e[i] * k[i] * .8))) for i in (0, 1)]; mv = [m or (1 if e[i] > 0 else -1) for i, m in enumerate(mv)]
            d.main(f"mouse {mv[0]} {mv[1]};sleep 120"); last = (yaw, p, *mv)
        return e


def sample(g, C, t0):
    p = g.player(); q = g.pos(p); c, f = g.camera(); L = loc(q); row = [round(time.time() - t0, 3), *L.round(2), g.hp(p)[0], g.anim(p), *loc(c).round(2), round(float(np.linalg.norm(c - np.array(q[:3]) - [0, 1.3, 0])), 2)]
    for n, a in C: r = g.pos(a); row += [*(loc(r).round(2) if r else (0, 0, 0)), g.hp(a)[0], g.anim(a)]
    return row


HEAD = ["t", "u", "h", "w", "hp", "anim", "cam_u", "cam_h", "cam_w", "cam_dist"]
SPOTS = [("a_wejscie", 0, 1.2, 0, 1, 4), ("b_od_bossa", .8, 18.5, 0, -1, 4), ("c_srodek_prawo", .5, 9, 1, .15, 4), ("d_srodek_lewo", 1.5, 10, -1, .1, 4), ("e_polnoc", 1, 12, 0, 1, 4), ("f_srodek_ukos", 0, 5, .5, .8, 14),
         ("g_schody", 3.2, 9.6, -1, .75, 2), ("h_podest", -1.9, 20.1, .75, -1, 24, 5.6), ("i_poludnie", 5.2, 9.0, .1, -1, 4), ("j_arkada", 5.0, 13.0, .15, 1, 2)]   # stairs from below, view from the landing, south and north wall


def in_view(top):
    """The game window with its picture at the corner of the screen and (top) above the task bar, so that a screenshot shows all of it; top=False gives the task bar back."""
    h = d.window(); x, y = d.rect(h)[:2]; r = d.W.RECT(); d.u.GetWindowRect(h, d.ctypes.byref(r)); d.u.SetWindowPos(h, d.ctypes.c_void_p(-1 if top else -2), r.left - x, r.top - y, 0, 0, 1)


def foto(g, pre):
    in_view(True)

    for n, u, w, du, dw, pi, *h in SPOTS: g.go(u, w, du, dw, *(h or [.15])); d.main("sleep 700"); e = g.aim(du, dw, pi); time.sleep(.4); d.shot(d.window(), f"{pre}_{n}.jpg", 1280); print(n, "aim error", [round(x) for x in e], "cam dist", sample(g, [], 0)[9], flush=True)
    in_view(False)


def mgla(g, n, out, secs):
    rows = []
    for k in range(n):
        g.go(.1, -.95); d.main("focus;sleep 900"); C = g.cast(); print(k, "cast", [(m, *loc(g.pos(a)).round(1), g.hp(a)[0], g.anim(a)) for m, a in C], flush=True)
        t0 = time.time(); d.main("tap E 80"); hit = None; h0 = g.hp(g.player())[0]; inside = None
        while time.time() - t0 < secs:
            r = sample(g, C, t0); rows.append([k, *r]); time.sleep(.012)
            if inside is None and r[3] > .6: inside = r[0]
            if hit is None and r[4] < h0: hit = r[0]; near = sorted((round(math.hypot(r[10 + 5 * i] - r[1], r[12 + 5 * i] - r[3]), 1), m, r[14 + 5 * i]) for i, (m, _) in enumerate(C))[:3]; print(f"  first hit {hit:.2f} s after the key, {hit - (inside or 0):.2f} s after stepping in; nearest {near}, HP {h0} -> {r[4]}", flush=True)
        print("  inside after", inside, "hit", hit, "HP", g.hp(g.player()), flush=True)
        if k + 1 < n: subprocess.run([sys.executable, str(R / "work/log_tools/warp.py"), "Undead Burg"], capture_output=True); time.sleep(1)
    with open(out, "w", newline="") as f: w = csv.writer(f); w.writerow(["try", *HEAD]); w.writerows(rows)


class Floor:
    def __init__(self, name):
        z = np.load(R / f"work/analizy/arena_capra/cache/wolne_{name}.npz"); self.free, self.clear, self.b, self.c = z["free"], z["clear"], z["box"], float(z["cell"])
    def at(self, u, w):
        i, j = int((u - self.b[0]) / self.c), int((w - self.b[2]) / self.c); return self.clear[i, j] if 0 <= i < self.free.shape[0] and 0 <= j < self.free.shape[1] else 0.0
    def rows(self, w):
        """Free range across at depth w (the longest run)."""
        k = np.nonzero(self.free[:, int((w - self.b[2]) / self.c)])[0]; r = max(np.split(k, np.nonzero(np.diff(k) > 1)[0] + 1), key=len); return self.b[0] + r[0] * self.c, self.b[0] + r[-1] * self.c
    def lane(self, u):
        k = np.nonzero(self.free[int((u - self.b[0]) / self.c)])[0]; return [(self.b[2] + r[0] * self.c, self.b[2] + r[-1] * self.c) for r in np.split(k, np.nonzero(np.diff(k) > 1)[0] + 1) if len(r) > 10] if len(k) else []


class Walk:
    """Held keys towards a point, 8 directions relative to the camera."""
    def __init__(self, g): self.g, self.keys = g, set()
    def to(self, u, w):
        p = loc(self.g.pos(self.g.player())); fl = self.g.camera()[1] @ RA.T; a = math.atan2(u - p[0], w - p[2]) - math.atan2(fl[0], fl[2]); x, y = math.sin(a), math.cos(a)
        self.hold(({"D"} if x > .38 else {"A"} if x < -.38 else set()) | ({"W"} if y > .38 else {"S"} if y < -.38 else set()))
    def hold(self, want=frozenset()):
        for k in self.keys - want: d.key(k, True)
        for k in want - self.keys: d.key(k, False)
        self.keys = set(want)


def front():
    if d.exe_of(d.u.GetForegroundWindow()) != d.GAME: raise SystemExit("game not in front, stopped")


def follow(g, path, C, t0, rows, near=.45):
    """Walk through the points; returns the places where the player stopped before the point."""
    K = Walk(g); bad = []
    try:
        for u, w in path:
            t1 = time.time(); last = (t1, loc(g.pos(g.player())))
            while time.time() - t1 < 9:
                front(); p = loc(g.pos(g.player()))
                if math.hypot(u - p[0], w - p[2]) < near: break
                if time.time() - last[0] > .6:
                    if np.linalg.norm(p - last[1]) < .15: bad.append((round(u, 1), round(w, 1), "stopped at", *(round(float(x), 1) for x in p))); break
                    last = (time.time(), p)
                K.to(u, w); rows.append(sample(g, C, t0)); time.sleep(.03)
    finally: K.hold()
    return bad


def put(g, C, u, w):
    """Boss and dogs (AI frozen) to the middle, close together."""
    for i, (n, c) in enumerate(C): x, y, z = wor((u + (0, .9, -.9)[i % 3], .1, w)); g.warp(c, x, y, z, 0)
    time.sleep(.6)


def write(out, rows, C, head=()):
    with open(out, "w", newline="") as f: w = csv.writer(f); w.writerow([*head, *HEAD, *(f"{n}_{x}" for n, _ in C for x in ("u", "h", "w", "hp", "anim"))]); w.writerows(rows)


def cam_line(rows): D = np.array([r[9] for r in rows]); return f"camera - player: median {np.median(D):.2f} m, 10 % {np.percentile(D, 10):.2f}, min {D.min():.2f}; closer than 1.5 m {100 * (D < 1.5).mean():.0f} %, closer than 2.5 m {100 * (D < 2.5).mean():.0f} % of the time"


def kamera(g, out, name):
    F = Floor(name); C = g.cast(); m = np.argwhere(F.clear == F.clear.max())[0]; mu, mw = F.b[0] + m[0] * F.c, F.b[2] + m[1] * F.c; put(g, C, mu, mw); W = np.arange(1.5, 20.1, 2.3); L = [F.rows(w) for w in W]; path = [(a + .35, w) for (a, _), w in zip(L, W)] + [(b - .35, w) for (_, b), w in list(zip(L, W))[::-1]]
    g.go(.2, 1.3); d.main("focus;sleep 300"); g.aim(mu - .2, mw - 1.3)
    for _ in range(4):
        if g.locked(): break
        d.main("tap Q 60;sleep 500")
    assert g.locked(), "no lock-on"
    print("boss in the middle", round(mu, 1), round(mw, 1), "locked", g.locked()); rows = []; bad = follow(g, path, C, time.time(), rows); print("stopped:", bad); print(cam_line(rows)); write(out, rows, C)


def podloga(g, out, name):
    F = Floor(name); C = g.cast(); put(g, C, 0.4, -4.5); rows = []; path = []; n = 0
    for u in np.arange(F.b[0], F.b[1], 1.5) + .4:
        for a, b in F.lane(u): r = [(u, a + .3), (u, b - .3)]; path += r if n % 2 == 0 else r[::-1]; n += 1
    g.go(*path[0]); d.main("focus;sleep 300"); t0 = time.time(); bad = follow(g, path, C, t0, rows, .5); h = np.array([r[2] for r in rows]); print(f"{n} lanes, {time.time() - t0:.0f} s, height {h.min():.2f}..{h.max():.2f}, stopped: {bad}"); q = np.array([[r[1], r[3]] for r in rows]); print("  walked", round(float(np.linalg.norm(np.diff(q, axis=0), axis=1).sum())), "m, range u", q[:, 0].min(), q[:, 0].max(), "w", q[:, 1].min(), q[:, 1].max()); write(out, rows, C)


def walka(g, out, secs, name):
    F = Floor(name); C = g.cast(); p = g.player(); rows = []; hits = 0; full = g.hp(p)[1]; g.set_hp(p, full); d.main("focus;sleep 200"); K = Walk(g); t0 = time.time(); nk = nl = 0; nr = 2; T_ = None
    try:
        while (t := time.time() - t0) < secs:
            front(); P = loc(g.pos(p)); E = [loc(g.pos(c)) for _, c in C]; b = E[0]
            if t > nk:   # best of 16 directions: room around, 4.5 m from the boss, not next to a dog
                best = -1e9
                for i in range(16):
                    e = np.array([math.sin(i * math.pi / 8), 0, math.cos(i * math.pi / 8)]); r = 0
                    while r < 3 and F.at(*(P + (r + .4) * e)[[0, 2]]) > .1: r += .4
                    q = P + r * e; s = min(F.at(q[0], q[2]), 2.5) - .7 * abs(math.hypot(q[0] - b[0], q[2] - b[2]) - 4.5) - sum(max(0, 2.2 - math.hypot(q[0] - x[0], q[2] - x[2])) for x in E[1:]) + .3 * r
                    if s > best: best, T_ = s, q
                nk = t + .4
            K.to(T_[0], T_[2])
            if t > nl and not g.locked(): d.key("Q", False); time.sleep(.06); d.key("Q", True); nl = t + 1
            if t > nr: d.key("SPACE", False); time.sleep(.05); d.key("SPACE", True); nr = t + 2.5
            r = sample(g, C, t0); rows.append(r); h = g.hp(p)[0]
            if len(rows) > 1 and h < rows[-2][4]: hits += 1
            if h < full * .6: g.set_hp(p, full)
            time.sleep(.02)
    finally: K.hold()
    print(f"{rows[-1][0]:.0f} s, {len(rows)} samples, hits {hits}, player alive {g.hp(p)[0] > 0}, height {min(r[2] for r in rows)}..{max(r[2] for r in rows)}, locked at the end {g.locked()}"); print(" ", cam_line(rows)); q = np.array([[r[1], r[3]] for r in rows]); print(f"  player u {q[:, 0].min():.1f}..{q[:, 0].max():.1f}, w {q[:, 1].min():.1f}..{q[:, 1].max():.1f}")
    for i, (n, _) in enumerate(C):
        q = np.array([r[10 + 5 * i:13 + 5 * i] for r in rows], float); m = np.array([r[1:4] for r in rows], float); v = np.linalg.norm(q - m, axis=1); far = v > 5; mv = np.linalg.norm(np.diff(q, axis=0), axis=1); t = np.array([r[0] for r in rows]); run = 0; stuck = 0
        for k in range(1, len(t)): run = run + t[k] - t[k - 1] if far[k] and mv[k - 1] < .01 else 0; stuck = max(stuck, run)
        print(f"  {n}: u {q[:, 0].min():.1f}..{q[:, 0].max():.1f}, w {q[:, 2].min():.1f}..{q[:, 2].max():.1f}, h {q[:, 1].min():.1f}..{q[:, 1].max():.1f}; {np.median(v):.1f} m from the player (median), moved {mv.sum():.0f} m, longest stand still while over 5 m away {stuck:.1f} s, HP {rows[-1][13 + 5 * i]}")
    write(out, rows, C)


def rogi(g, spots, start=None):
    """The player stands in each corner in turn (kept alive): how fast do the boss and the dogs get to within reach (3.5 m), how long does the boss stand still on the way? start = the boss is put there each time."""
    C = g.cast(); p = g.player(); full = g.hp(p)[1]
    for u, w in spots:
        g.go(u, w)
        if start: x, y, z = wor((start[0], .05, start[1])); g.warp(C[0][1], x, y, z, 0); time.sleep(.2)
        t0 = time.time(); got = {}; still = longest = 0; last = (t0, loc(g.pos(C[0][1])))
        while time.time() - t0 < 9 and "boss" not in got or time.time() - t0 < 4:
            front(); g.set_hp(p, full); P = loc(g.pos(p)); b = loc(g.pos(C[0][1])); t = time.time(); [got.setdefault(n, round(t - t0, 1)) for n, c in C if np.linalg.norm(loc(g.pos(c)) - P) < 3.5]
            if "boss" not in got: still = still + t - last[0] if np.linalg.norm(b - last[1]) < .01 else 0; longest = max(longest, still)
            last = (t, b); time.sleep(.05)
        print((u, w), "reached after s:", got, f"boss stood still {longest:.1f} s, not in 9 s:", [n for n, _ in C if n not in got][:4])


VIEWS = [("dach", 9.4, 16.0, -9.0, -.15, 1, 45), ("mur", -2.0, 11.5, -10.5, .2, 1, 35), ("ulica", .1, .2, -5.5, 0, 1, 4), ("ulica_prawo", .1, .2, -5.5, .8, .6, -8)]


def widok(g, pre):
    for n, u, h, w, du, dw, pi in VIEWS: g.go(u, w, du, dw, h); d.main("sleep 700"); e = g.aim(du, dw, pi); time.sleep(.4); print(n, "stands at", loc(g.pos(g.player())).round(1), "aim error", [round(x) for x in e]); d.shot(d.window(), f"{pre}_{n}.jpg", 1280)


if __name__ == "__main__":
    who = subprocess.run([sys.executable, str(R / "work/log_tools/gra.py"), "who"], capture_output=True, text=True).stdout
    if "held by arena" not in who: raise SystemExit("not our game (" + who.strip() + "): these tests write HP and positions, take the lock first")
    a = sys.argv[1:] or ["stan"]; g = T(); a[0] == "stan" or g.set_hp(g.player(), g.hp(g.player())[1])
    if a[0] == "stan":
        p = g.player(); c, f = g.camera(); print("player", loc(g.pos(p)).round(2), "hp", g.hp(p), "anim", g.anim(p), "camera", loc(c).round(2), "looks", (f @ RA.T).round(2)); [print(n, loc(g.pos(c)).round(2), "hp", g.hp(c), "anim", g.anim(c)) for n, c in g.cast()]; print("flags", g.flag(11010902, 11015373, 11010597))
    if a[0] == "foto": foto(g, a[1])
    if a[0] == "mgla": mgla(g, int(a[1]), a[2], float(a[3]) if len(a) > 3 else 12)
    if a[0] == "walka": walka(g, a[1], float(a[2]), a[3])
    if a[0] == "kamera": kamera(g, a[1], a[2])
    if a[0] == "podloga": podloga(g, a[1], a[2])
    if a[0] == "rogi": rogi(g, [tuple(float(x) for x in q.split(",")) for q in a[1].split(";")], tuple(float(x) for x in a[2].split(",")) if len(a) > 2 else None)
    if a[0] == "widok": widok(g, a[1])
