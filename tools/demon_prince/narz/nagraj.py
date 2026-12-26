"""nagraj.py DIR SECONDS [FPS] [WIDTH] : records the running fight. Frames DIR/<ms>.jpg and DIR/stan.csv (one row per ~20 ms: player and demons: HP, position, yaw, animation).
Every loss of the player's HP goes to DIR/trafienia.txt with the demon's animation, the time in it and the distance; the player is healed at once, so each hit is seen separately.
A file DIR/STOP ends the recording. Reads the game's memory, sends no keys."""
import csv, math, sys, threading, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from mem import *; import dsr_drive as d
O = Path(sys.argv[1]); S = float(sys.argv[2]); FPS = float(sys.argv[3]) if len(sys.argv) > 3 else 8; WID = int(sys.argv[4]) if len(sys.argv) > 4 else 640
O.mkdir(parents=True, exist_ok=True); (O / "STOP").unlink(missing_ok=True); g = Game(); T0 = time.time(); (O / "t0.txt").write_text(f"{T0:.3f}"); end = T0 + S; ms = lambda: int((time.time() - T0) * 1000)
def frames():
    h = d.window(); t = time.perf_counter()
    while time.time() < end and not (O / "STOP").exists():
        try: d.shot(h, O / f"{ms():07d}.jpg", WID)
        except OSError: pass
        t += 1 / FPS; time.sleep(max(0, t - time.perf_counter())) if t > time.perf_counter() else None
threading.Thread(target=frames, daemon=True).start()
f = open(O / "stan.csv", "w", newline=""); w = csv.writer(f); w.writerow("ms who hp maxhp x y z yaw anim t_anim dist".split()); hits = open(O / "trafienia.txt", "w", encoding="utf-8")
last = None; an = {}; dem = {}; tick = 0
while time.time() < end and not (O / "STOP").exists():
    if tick % 50 == 0: dem = g.demons()
    tick += 1; t = ms(); p = g.player(); hp = g.hp(p); pp = g.pos(p)
    if not pp or not hp[0]:
        time.sleep(.05); last = None; continue
    w.writerow([t, "player", *hp, *(round(v, 3) for v in pp), g.anim(p) if hasattr(g, "anim") else "", "", ""]); info = []
    for th, c in dem.items():
        q = g.pos(c); h = g.hp(c)
        if not q or h[1] is None: continue
        a = g.anim(c); dist = math.dist(q[:3:2], pp[:3:2])
        if an.get(th, (None,))[0] != a: an[th] = (a, t); print(f"{t:7d} {NAMES[th]:17} anim {a} dist {dist:.1f} hp {h[0]}/{h[1]}", flush=True)
        w.writerow([t, th, *h, *(round(v, 3) for v in q), a, t - an[th][1], round(dist, 2)]); info.append(f"{NAMES[th]} anim {a} +{t - an[th][1]} ms dist {dist:.1f}")
    if last is not None and hp[0] < last: hits.write(f"{t} ms: -{last - hp[0]} HP | {' | '.join(info)} | player anim {g.anim(p)}\n"); hits.flush(); print(f"{t:7d} HIT -{last - hp[0]} | {' | '.join(info)}", flush=True); g.set_hp(p, hp[1]); hp = (hp[1], hp[1])
    last = hp[0]; time.sleep(.018)
f.close(); print("done", ms(), "ms")
