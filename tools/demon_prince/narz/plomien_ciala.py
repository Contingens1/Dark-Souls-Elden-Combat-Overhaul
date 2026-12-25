"""plomien_ciala.py NAME - lab, AI off: the Prince goes through the transformation 12 m from the player (body fire on), is recorded there, then 49 m away. Same camera every time: locked on him, before he is moved off.
Isolating test for the body fire (effect 200000504)."""
import math, subprocess, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, dsr_drive as d
g = mem.Game(); b, p = lab.boss(g), g.player(); px, pz, bx, bz = 394.7, 101.0, 353.0, 127.0; y = math.atan2(-(px - bx), -(pz - bz)); O = str(Path(__file__).resolve().parents[1] / "obrazy") + "/"; n = sys.argv[1]
lk = lambda: g.rd(p + 0x1A0, 1)[0]; near = (px + (bx - px) / 49 * 12, pz + (bz - pz) / 49 * 12)
def lock():
    for _ in range(3):
        if lk(): return True
        d.main("focus;tap Q 80"); time.sleep(.7)
    return bool(lk())
g.warp(p, px, -304.0, pz, y + math.pi); g.warp(b, near[0], -304.1, near[1], y); time.sleep(1.2); lock()
g.set_flag(11415900 + lab.L.ANIMS.index(4012)); time.sleep(22.5); g.warp(b, near[0], -304.1, near[1], y); time.sleep(.5); print("lock before the near recording", lock())
lab.record(O + n + "_12", 4, 4).wait(); g.warp(b, bx, -304.1, bz, y); time.sleep(.5); lab.record(O + n + "_49", 12, 4).wait()
subprocess.run([sys.executable, str(Path(__file__).parent / "zolte2.py"), O + n + "_12", O + n + "_49"])
