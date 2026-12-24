"""lab.py - one move or effect at a time in the lab build (demon_prince_noc_lab.bat, see lab_build.py).
  lab.py setup [DIST]            player and Prince face each other in the arena, DIST metres apart (default 14), then lock on
  lab.py anim ID DIR SEC [FPS]   play the clip on the Prince and record DIR
  lab.py cel [SEC]              AI on for SEC s so that he targets the player, then the panel freezes all AI (key 5)
  lab.py fx ID DIR SEC [FPS]     spawn effect ID (200000500..519) on him and record"""
import math, subprocess, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab_build as L, dsr_drive as d
H = Path(__file__).resolve().parents[1]; C = (392.0, -304.1, 118.0)   # open floor between the two starting places
def boss(g): return g.demons()[mem.BELOW]
def setup(g, dist=14.0, yaw=0.0):          # a character with yaw a looks along (-sin a, -cos a)
    b, p = boss(g), g.player(); x, y, z = C; g.warp(b, x, y, z, yaw); g.warp(p, x - math.sin(yaw) * dist, y + .1, z - math.cos(yaw) * dist, yaw + math.pi); time.sleep(1.2); print("boss", g.pos(b), "player", g.pos(p))
def record(out, sec, fps): return subprocess.Popen([sys.executable, str(Path(__file__).parent / "nagraj.py"), str(out), str(sec), str(fps), "800"])
if __name__ == "__main__":
    g = mem.Game(); a = sys.argv[1:]
    if a[0] == "setup": setup(g, float(a[1]) if len(a) > 1 else 14.0, float(a[2]) if len(a) > 2 else 0.0); d.main("focus;tap Q 80")
    elif a[0] == "cel": g.set_flag(11415995); time.sleep(float(a[1]) if len(a) > 1 else 2.0); d.main("focus;tap 5 80"); time.sleep(.5); print("AI on, then frozen (panel key 5)")
    else:
        i = int(a[1]); fl = 11415900 + L.ANIMS.index(i) if a[0] == "anim" else 11415950 + L.FX.index(i); r = record(a[2], float(a[3]), a[4] if len(a) > 4 else 8); time.sleep(1.0); g.set_flag(fl); r.wait()
