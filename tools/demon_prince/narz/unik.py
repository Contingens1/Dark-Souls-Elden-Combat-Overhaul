"""unik.py CLIP DIR SEC ROLL_AT [KEY] [DIST] - lab: the Prince plays CLIP, the player rolls once at ROLL_AT (recording time, clip time + ~1.0 s) in direction KEY (W A S D, default A); prints the hits.
ROLL_AT 0 = no roll (reference run). Shows whether one roll avoids the attack."""
import subprocess, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, lab_build as L, dsr_drive as d
c, out, sec, at = int(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); key = sys.argv[5] if len(sys.argv) > 5 else "A"; dist = float(sys.argv[6]) if len(sys.argv) > 6 else 14.0
g = mem.Game(); lab.setup(g, dist); d.main("focus"); g.locked() or d.main("tap Q 80"); time.sleep(.6); r = lab.record(out, sec, 8); t0 = time.time(); time.sleep(1.0); g.set_flag(11415900 + L.ANIMS.index(c))
if at:
    time.sleep(max(0, at - (time.time() - t0) - .05)); print("roll pressed at", round(time.time() - t0, 2)); d.main(f"down {key};sleep 40;tap SPACE 50;sleep 250;up {key}")
r.wait(); print("clip", c, "roll", at, key, "hits:", [x.split(" | ")[0] for x in (out / "trafienia.txt").read_text(encoding="utf-8").splitlines()])
