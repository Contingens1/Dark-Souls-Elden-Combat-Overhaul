"""faza2.py FIRST DIR SECONDS [X Y Z] : drives the pair fight into the second phase and records it. FIRST = 502001 (Demon in Pain falls first -> laser) or 502002 (-> meteors).
Moves the player into the arena, waits until both bars are up, drops FIRST to 1 HP (the shipped events do the rest), 4 s later the other one, then only watches (nagraj.py). Prints flags and HP on a time line."""
import subprocess, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from mem import *
first, out, sec = int(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]); xyz = [float(v) for v in sys.argv[4:7]] or [396.0, -304.0, 104.0]; other = PAIN + BELOW - first
g = Game(); FL = (11410801, 11410889, 11410890, 11410891, 11410892, 11410893, 11410894, 11410895, 11410896); t0 = time.time(); log = lambda *a: print(f"{time.time() - t0:6.1f}", *a, flush=True)
def flags(): return [i for i, v in g.flag(*FL).items() if v]
log("flags", flags(), "demons", {NAMES[t]: (g.hp(c), [round(v) for v in g.pos(c)[:3]]) for t, c in g.demons().items()}, "player", g.hp(g.player()), g.pos(g.player()))
if 11410801 not in flags(): log("lava not drained: setting 11410801, needs a reload"); g.set_flag(11410801); sys.exit(2)
g.warp(g.player(), *xyz, 0.0); r = subprocess.Popen([sys.executable, str(Path(__file__).parent / "nagraj.py"), str(out), str(sec), "4", "800"], stdout=open(str(out) + ".log", "w"))
end = time.time() + 25
while time.time() < end and 11410890 not in flags(): time.sleep(.2)
log("fight flags", flags()); time.sleep(3); g.set_hp(g.demons()[first], 1); log(NAMES[first], "-> 1 HP"); time.sleep(4); log("flags", flags()); g.set_hp(g.demons()[other], 1); log(NAMES[other], "-> 1 HP"); old = None
import math, dsr_drive as dd
def look(c):   # camera on the boss: turn the player to him, Q = camera behind the player, Q = lock on
    p = g.player(); a, b = g.pos(p), g.pos(c); g.warp(p, *a[:3], math.atan2(a[0] - b[0], a[2] - b[2])); time.sleep(.15); dd.main("focus;tap Q 60;sleep 350"); g.locked() or dd.main("tap Q 60;sleep 250")
nxt = time.time() + 2
while r.poll() is None:
    d = g.demons();
    if time.time() > nxt and other in d:
        nxt = time.time() + 1.2
        try: g.locked() or look(d[other])
        except (SystemExit, TypeError) as x: log("look", x)
    s = (tuple(flags()), other in d and g.hp(d[other])[1], first in d and g.hp(d[first])[0])
    if s != old: old = s; log("flags", s[0], NAMES[other], other in d and g.hp(d[other]), "|", NAMES[first], first in d and g.hp(d[first]))
    time.sleep(.25)
