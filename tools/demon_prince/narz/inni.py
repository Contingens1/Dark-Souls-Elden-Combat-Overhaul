"""inni.py firesage|kaiden OUT [SEC] - the other ported enemies in the combined pack: does he stand there, wake up and fight?
firesage: clears "Firesage dead" (11410410), reloads at a Demon Ruins bonfire, puts the player into the region behind his fog gate (1412416), which starts the fight as in the game; 11410099 on = no cutscene. Both flags go back afterwards.
kaiden: warps to Firelink Altar and walks the player up to him. Then SEC seconds: his clips, the player's losses of HP (healed at once), pictures 2 per second."""
import math, subprocess, sys, threading, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, dsr_drive as d
who, O = sys.argv[1], Path(sys.argv[2]).resolve(); S = float(sys.argv[3]) if len(sys.argv) > 3 else 25; TH = {"firesage": 391010, "kaiden": 405000}[who]; L = Path(__file__).resolve().parents[4] / "work/log_tools"
O.mkdir(parents=True, exist_ok=True); g = mem.Game(); t0 = time.time(); log = lambda *a: print(f"{time.time() - t0:5.1f}", *a, flush=True); find = lambda: next((c for c in g.enemies() if g.think(c) == TH), None)
def warp(*a): subprocess.run([sys.executable, *a], timeout=60, stdout=subprocess.DEVNULL)
if who == "firesage":
    old = g.flag(11410410, 11410099); log("flags before", old); g.set_flag(11410410, False); g.set_flag(11410099); warp(str(L / "warp.py"), "Demon Ruins: Bonfire", "2"); b = find(); assert b, "Firesage is not on the map"
    log("Firesage", g.hp(b), [round(v, 1) for v in g.pos(b)]); g.warp(g.player(), 148.1, -341.0, 95.5, 0.0)
else:
    warp(str(L / "firelink_altar.py")); b = None; time.sleep(3)
    v = [float(x) for x in (L.parent / "analizy/schody_sprint/er_panel_pos.kaiden.txt").read_text().split()[:4]]; g.warp(g.player(), *v[:3], v[3] if len(v) > 3 else 0.0)   # he stands 400 m from the bonfire and loads only when the player is near
    for _ in range(50):   # the map may still be loading when the warp script ends
        b = find()
        if b and g.hp(b)[0]: break
        time.sleep(.5)
    d.shot(d.window(), O / "mapa.jpg", 800); log("enemies", sorted({g.think(c) for c in g.enemies()} - {None})[:40]); assert b, "Kaiden is not on the map"; q = g.pos(b); log("Kaiden", g.hp(b), [round(v, 1) for v in q]); a = q[3]; g.warp(g.player(), q[0] - 9 * math.sin(a), q[1] + .3, q[2] - 9 * math.cos(a), a + math.pi)
d.main("focus"); h = d.window(); end = time.time() + S
def shots():
    while time.time() < end: d.shot(h, O / f"{int((time.time() - t0) * 1000):06d}.jpg", 800); time.sleep(.5)
threading.Thread(target=shots, daemon=True).start(); last = None; hp = g.hp(g.player())[0]; A = []; n = 0; start = g.pos(b); far = 0
while time.time() < end:
    p = g.player(); a = g.anim(b); c = g.hp(p)[0]; far = max(far, math.dist(start[:3], g.pos(b)[:3]))
    if a != last: last = a; A.append(a)
    if c is not None and c < hp: n += 1; log(f"HIT -{hp - c} clip {a} dist {math.dist(g.pos(b)[:3], g.pos(p)[:3]):.1f}"); g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
    hp = c; time.sleep(.02)
log(f"{who}: clips {A} | hits {n} | moved up to {far:.1f} m | hp {g.hp(b)} | player {g.hp(g.player())}")
if who == "firesage": [g.set_flag(i, bool(v)) for i, v in old.items()]; log("flags put back", g.flag(11410410, 11410099))
