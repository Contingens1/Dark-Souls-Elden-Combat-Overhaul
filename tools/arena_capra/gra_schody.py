"""gra_schody.py - the stairs in the running game (lock "arena" held, a pack with the arena loaded, AI on). Arena axes as in gra_test.py.

  za_graczem OUT.csv [HOLD_S]   the player stands on the landing, half way up and on the floor in turn (kept alive): path, clip and turning of boss and dogs, where they stand still
  z_dolu OUT.csv "u,h,w;..." HOLD_S [bez_psow | psy_na_schodach]   the player stays on the landing, the boss starts from the given places: time to the player and where he stops
  bron [ID]    weapon in the right hand of the test character, ID = change it (201000 Longsword): the whip of the test save has no plunging attack
  plunge PREFIX [PLACE:MOVE:MS ...]                 the player falls from the landing onto the frozen boss with an attack: damage and picture"""
import csv, math, struct, sys, time
import numpy as np
from gra_test import T, loc, wor, d, front
SPOTS = [("podest", -2.25, 5.6, 20.2), ("polowa", -2.3, 3.0, 15.2), ("dol", 4.0, .1, 8.0), ("podest2", -.9, 5.6, 20.2), ("dol2", 6.0, .1, 14.0)]


def z_dolu(g, out, starts, hold=9.0, dogs=True, top=(-2.25, 5.6, 20.2), block=False):
    """The player stays on the landing; the boss is put to each start in turn: where does he stand still before he is up, and where is the nearest dog then? dogs=False: the dogs are killed first (HP 0). block=True: the two dogs of the fight are put on the upper steps, between him and the player, at every start."""
    C = dict(g.cast()); D = [c for n, c in C.items() if n != "boss"]; b, p = C["boss"], g.player(); full = g.hp(p)[1]; rows = []; d.main("focus;sleep 200"); near = lambda L: min(((round(float(np.linalg.norm(q - L)), 1), *map(float, q.round(1))) for q in (loc(g.pos(c)) for c in D if g.hp(c)[0] > 0)), default=None)
    if not dogs: [g.set_hp(c, 0) for c in D]; time.sleep(4)
    for k, (u, h, w) in enumerate(starts):
        x, y, z = wor(top); g.warp(p, x, y, z, 0); [g.warp(C[n], *wor((-2.35, 4.4 + .75 * i, 17.6 + 1.1 * i)), 0) for i, n in enumerate(("dog1", "dog2")) if block]; time.sleep(.3); x, y, z = wor((u, h, w)); g.warp(b, x, y, z, 0); time.sleep(.25); t1 = time.time(); s = [t1, loc(g.pos(b)), None]; stood = []; up = None
        while time.time() - t1 < hold and (up is None or time.time() - t1 < up + .5):
            front(); g.set_hp(p, full); P = loc(g.pos(p)); q = g.pos(b); L = loc(q); t = time.time(); rows.append([k, round(t - t1, 3), *P.round(2), *L.round(2), round(math.degrees(q[3]) % 360), g.anim(b), *(v for c in D for v in (*loc(g.pos(c)).round(2), g.hp(c)[0], g.anim(c)))])
            if np.linalg.norm(L - s[1]) > .12: stood += [(round(s[0] - t1, 1), round(t - s[0], 1), *map(float, s[1].round(1)), "dog", s[2])] if t - s[0] > .8 else []; s = [t, L, None]
            elif t - s[0] > .6 and s[2] is None: s[2] = near(L)
            if up is None and np.linalg.norm(L - P) < 3.2: up = t - t1
            time.sleep(.03)
        if time.time() - s[0] > .8: stood.append((round(s[0] - t1, 1), round(time.time() - s[0], 1), *map(float, s[1].round(1)), "dog", s[2]))
        print(f"start {(u, h, w)}: at the player after {up and round(up, 1)} s, stood {stood}, ends {loc(g.pos(b)).round(1)}", flush=True)
    with open(out, "w", newline="") as f: W = csv.writer(f); W.writerow(["place", "t", "u", "h", "w", *(f"boss_{k}" for k in ("u", "h", "w", "yaw", "anim")), *(f"{n}_{k}" for n in C if n != "boss" for k in ("u", "h", "w", "hp", "anim"))]); W.writerows(rows)


def za_graczem(g, out, hold=14.0, spots=SPOTS):
    C = g.cast(); p = g.player(); full = g.hp(p)[1]; rows = []; t0 = time.time(); d.main("focus;sleep 200"); print("cast", [(n, loc(g.pos(c)).round(1), g.hp(c)[0]) for n, c in C])
    for name, u, h, w in spots:
        x, y, z = wor((u, h, w)); g.warp(p, x, y, z, 0); time.sleep(.5); t1 = time.time(); got = {}; S = {n: [t1, loc(g.pos(c)), []] for n, c in C}
        while time.time() - t1 < hold:
            front(); g.set_hp(p, full); P = loc(g.pos(p)); t = time.time(); r = [name, round(t - t0, 3), *P.round(2)]
            for n, c in C:
                q = g.pos(c); L = loc(q); r += [*L.round(2), round(math.degrees(q[3]) % 360), g.anim(c)]; s = S[n]
                if np.linalg.norm(L - P) < 3.2: got.setdefault(n, round(t - t1, 1))
                if np.linalg.norm(L - s[1]) > .12:
                    if t - s[0] > 1.0 and n not in got: s[2].append((round(s[0] - t1, 1), round(t - s[0], 1), *s[1].round(1)))
                    s[0], s[1] = t, L
            rows.append(r); time.sleep(.03)
        print(f"{name}: player {loc(g.pos(p)).round(1)}, within 3.2 m after s {got}"); [print(f"   {n} stood (from s, for s, u h w): {[tuple(map(float, x)) for x in S[n][2]]}, at the end {loc(g.pos(c)).round(1)}") for n, c in C]
    with open(out, "w", newline="") as f: W = csv.writer(f); W.writerow(["place", "t", "u", "h", "w", *(f"{n}_{k}" for n, _ in C for k in ("u", "h", "w", "yaw", "anim"))]); W.writerows(rows)


DROPS = {"podest": ((.12, 5.6, 20.1), (.7, 17.0)), "nad_brama": ((1.2, 5.2, 20.2), (1.2, 17.4))}   # start, and the place where a player who runs off the edge comes down: the boss stands there
MOVES = {"R1": ("LMB",), "R2": ("SHIFT", "LMB"), "skok": ("LMB",), "ziemia": ("LMB",)}   # skok = a jump over the edge first, ziemia = the same attack on the ground, for comparison


def bron(g, new=None):
    """Weapon ID in the right-hand slot in use (slot 2 on the test save), new = the ID to put there. Test saves only; put the old one back afterwards."""
    a = g.q(g.player() + 0x578); v = [g.i(a + 0x40 + 8 * k) for k in range(7)]; assert all(x and 1 <= x <= 99 for x in v), v; old = g.i(a + 0x330); print("vit att end str dex int fai", v, "right hand", g.i(a + 0x328), old, end=" ")
    if new: g.wr(a + 0x330, struct.pack("<i", new))
    print("->", g.i(a + 0x330), flush=True); return old


def press(keys):
    for k in keys: d.key(k, False); time.sleep(.02)
    time.sleep(.05); [d.key(k, True) for k in reversed(keys)]


def plunge(g, pre, cases=("podest:R1:200", "podest:R1:450", "podest:R2:250", "podest:skok:350", "nad_brama:R1:200", "nad_brama:R2:250", "podest:ziemia:0")):
    """Case PLACE:MOVE:MS. From the landing or the ledge above the gate over the edge onto the boss (AI frozen first with zamroz_ai.py), the attack is pressed MS after leaving the ground: his HP before and after, the clips, a picture of the hit."""
    from gra_test import in_view
    C = dict(g.cast()); b, p = C["boss"], g.player(); [g.set_hp(C[n], 0) for n in C if n != "boss"]; in_view(True)
    for case in cases:
        name, move, ms = case.split(":"); (u, h, w), (bu, bw) = DROPS[name]; jump = move == "skok"; bw -= 1.6 * jump; x, y, z = wor((bu, .05, bw)); g.warp(b, x, y, z, 0); g.set_hp(p, g.hp(p)[1]); g.set_hp(b, g.hp(b)[1])
        if move == "ziemia": u, h, w = bu, .15, bw + 1.9
        g.go(u, w, bu - u, bw - w, h); g.aim(bu - u, bw - w, 30); time.sleep(.6); h0 = g.hp(b)[0]; top = loc(g.pos(p))[1]; fall = att = shot = None; clips = []; t0 = time.time()
        if move == "ziemia": press(MOVES[move]); fall = att = t0
        else: d.key("W", False)
        try:
            while time.time() - t0 < 4.5:
                front(); q = loc(g.pos(p)); t = time.time(); a = g.anim(p)
                if a not in clips: clips.append(a)
                if jump and fall is None and t - t0 > .12: d.main("tap J 60"); fall = time.time()
                if fall is None and q[1] < top - .12: fall = t
                if fall and att is None and t - fall > int(ms) / 1000: press(MOVES[move]); att = t
                if att and move != "ziemia": d.key("W", True)
                if g.hp(b)[0] < h0 - 5 and shot is None: d.shot(d.window(), f"{pre}_{name}_{move}_{ms}.jpg", 1280); shot = t
                time.sleep(.008)
        finally: d.key("W", True)
        print(f"{case}: boss HP {h0} -> {g.hp(b)[0]}, hit {shot and round(shot - att, 2)} s after the key, player from {top:.1f} m to {loc(g.pos(p)).round(1)}, HP {g.hp(p)[0]}, clips {clips}", flush=True)
    in_view(False)


if __name__ == "__main__":
    import subprocess; from gra_test import R
    assert "held by arena" in subprocess.run([sys.executable, str(R / "work/log_tools/gra.py"), "who"], capture_output=True, text=True).stdout, "not our game"
    a = sys.argv[1:]; g = T()
    if a[0] == "za_graczem": za_graczem(g, a[1], float(a[2]) if len(a) > 2 else 14.0)
    if a[0] == "z_dolu": z_dolu(g, a[1], [tuple(float(x) for x in q.split(",")) for q in a[2].split(";")], float(a[3]) if len(a) > 3 else 9.0, "bez_psow" not in a, block="psy_na_schodach" in a)
    if a[0] == "bron": bron(g, int(a[1]) if len(a) > 1 else None)
    if a[0] == "plunge": plunge(g, a[1], *([a[2:]] if a[2:] else []))
