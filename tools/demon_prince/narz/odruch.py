"""odruch.py THINK SEC [METEOR] - METEOR = seconds after the start of 3012 for ONE roll before the first impact (standing players were hit at 6.68 and 6.77) instead of the sprint. runs next to faza2.py in the shipped fight: once demon THINK (502001 / 502002) is the Prince, the player answers every attack with ONE roll to the side just before its first hit
(times measured with przewrot.py and in the fights), and sprints sideways under the meteors. Shows whether the second phase can be survived without being hit."""
import sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, dsr_drive as d
HIT = {3000: .94, 3001: .945, 3004: 2.71, 3005: 1.38, 3006: 1.40, 3008: .65, 3010: 1.35, 3016: .95, 3017: 1.42, 3018: 1.05, 3019: 3.45, 3020: 3.30, 3022: 2.36, 3025: 1.78, 3026: 5.25, 3007: 1.05, 3024: 1.0, 3002: 1.0}
g = mem.Game(); b = g.demons()[int(sys.argv[1])]; end = time.time() + float(sys.argv[2]); prince = False; last = None; t0 = 0; done = True; side = "D"; MET = float(sys.argv[3]) if len(sys.argv) > 3 else None
while time.time() < end:
    a = g.anim(b); now = time.time()
    if a == 4012: prince = True
    if a != last: last, t0, done = a, now, a not in HIT and a != 3012
    if prince and not done:
        if a == 3012:
            if MET:
                if now - t0 > MET - .06: done = True; d.main(f"down {side};sleep 40;tap SPACE 50;sleep 200;up {side}"); print("roll 3012", side, f"pressed {MET:.2f} s after the start", flush=True)
            elif now - t0 > 3.6: done = True; print("sprint", flush=True); [d.main(f"down {k};sleep 60;down SPACE;sleep 2300;up SPACE;up {k}") for k in ("D", "A", "D", "A")]
        elif now - t0 > HIT[a] - .17: done = True; d.main(f"down {side};sleep 40;tap SPACE 50;sleep 200;up {side}"); print("roll", a, side, flush=True); side = "A" if side == "D" else "D"
    time.sleep(.004)
