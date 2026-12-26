"""trucizna.py PREFIX - lab: the extinguished demon's three toxic attacks (3028 short spit, 3029 floor breath, 4000 line blasts), player 20 m in front, each recorded to obrazy/PREFIX_CLIP"""
import math, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, dsr_drive as d
DX, DZ = 41.7 / 49.1, -26 / 49.1; g = mem.Game(); O = Path(__file__).resolve().parents[1] / "obrazy"
for c, s in ((3028, 7.5), (3029, 8), (4000, 6)):
    g.set_hp(g.player(), g.hp(g.player())[1]); b, p = lab.boss(g), g.player(); y = math.atan2(-DX, -DZ); g.warp(b, 353.0, -304.1, 127.0, y); g.warp(p, 353 + DX * 20, -304.0, 127 + DZ * 20, y + math.pi); time.sleep(1.0); d.main("focus"); g.locked() or d.main("tap Q 80"); time.sleep(.5); r = lab.record(O / f"{sys.argv[1]}_{c}", s, 6); time.sleep(1.0); g.set_flag(11415900 + lab.L.ANIMS.index(c)); r.wait()
