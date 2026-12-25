"""faza1.py DIR SEC - the shipped pair fight as it is: the player walks in, stands in the arena with his HP refilled, camera locked, both demons fight; records DIR (pictures of the first phase in the real fight)."""
import sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, dsr_drive as d
g = mem.Game(); out, sec = sys.argv[1], float(sys.argv[2]); p = g.player(); mx = g.hp(p)[1]; g.warp(p, 396.0, -304.0, 104.0, 2.77); time.sleep(1.0); d.main("focus"); r = lab.record(out, sec, 8); t0 = time.time(); q = 0
while r.poll() is None:
    p = g.player(); h = g.hp(p)[0]
    if h < mx * .7: g.set_hp(p, mx)
    if time.time() - q > 1.5 and not g.locked(): q = time.time(); d.main("tap Q 80")
    time.sleep(.01)
print("done", round(time.time() - t0, 1), (Path(out) / "trafienia.txt").read_text(encoding="utf-8").count("\n"), "hits")
