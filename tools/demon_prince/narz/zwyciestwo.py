"""zwyciestwo.py THINK DIR [SECONDS] - ends the second phase the normal way: the last demon (NpcThink THINK) is left with 5 HP and the player hits him with the weapon until he dies, then the flags are followed.
Prints when the HP reaches 0 and when the victory flag 11410889 comes."""
import math, subprocess, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from mem import *; import dsr_drive as d
th, out, sec = int(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 40
g = Game(); t0 = time.time(); log = lambda *a: print(f"{time.time() - t0:6.1f}", *a, flush=True); FL = (11410801, *range(11410889, 11410897)); flags = lambda: [i for i, v in g.flag(*FL).items() if v]
r = subprocess.Popen([sys.executable, str(Path(__file__).parent / "nagraj.py"), str(out), str(sec), "4", "800"], stdout=open(str(out) + ".log", "w")); log("flags", flags(), g.hp(g.demons()[th])); dead = False
while time.time() - t0 < sec - 2:
    c = g.demons().get(th); f = flags()
    if c is None or (g.hp(c)[0] or 0) <= 0:
        if not dead: dead = True; log("HP 0", f)
        if 11410889 in f: log("VICTORY flag", f); break
        time.sleep(.3); continue
    if g.hp(c)[0] > 5: g.set_hp(c, 5)
    x, y, z, yaw = g.pos(c); px, pz = x - math.sin(yaw) * 3.2, z - math.cos(yaw) * 3.2; g.warp(g.player(), px, y + .1, pz, yaw + math.pi); time.sleep(.15)
    d.main("focus;tap LMB 60;sleep 550;tap LMB 60;sleep 450")
time.sleep(4); log("end flags", flags(), "demons", {NAMES[t]: g.hp(c) for t, c in g.demons().items()}, "player", g.hp(g.player())); r.wait()
