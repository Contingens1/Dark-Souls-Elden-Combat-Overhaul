"""unik_meteor.py PAIRS [DIST] [LEAD] - lab: does one roll avoid the first meteor of 3012? Meteors fall with a random offset, so standing and rolling runs alternate;
the roll is pressed LEAD s before the mean impact time of the standing runs so far. Before it the demon needs a target: lab.py setup 12, lab.py cel 4 (a frozen demon without one throws the meteors nowhere). The rolling runs are recorded (obrazy/um_N) to show that a meteor did land on the player."""
import math, sys, threading, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, dsr_drive as d
n = int(sys.argv[1]); D = float(sys.argv[2]) if len(sys.argv) > 2 else 34.0; lead = float(sys.argv[3]) if len(sys.argv) > 3 else .17; SEC = 7.6; O = Path(__file__).resolve().parents[1] / "obrazy"
g = mem.Game(); b, p = lab.boss(g), g.player(); dx, dz = 41.7 / 49.1, -26 / 49.1; y = math.atan2(-dx, -dz); d.main("focus"); T = []
def run(key=None, at=0, rec=None):
    g.set_hp(p, g.hp(p)[1]); g.warp(b, 353.0, -304.1, 127.0, y); g.warp(p, 353 + dx * D, -304.0, 127 + dz * D, y + math.pi); time.sleep(.8)
    r = lab.record(O / rec, SEC + .6, 8) if rec else None; time.sleep(.6 if rec else 0); t0 = time.time(); g.set_flag(11415900 + lab.L.ANIMS.index(3012)); h = g.hp(p)[0]; H = []; seen = []
    def roll(): time.sleep(max(0, at - .05 - (time.time() - t0))); d.main(f"down {key};sleep 40;tap SPACE 50;sleep 250;up {key}")
    if key: th = threading.Thread(target=roll); th.start()
    while time.time() - t0 < SEC:
        c = g.hp(p)[0]; a = g.anim(p)
        if c < h: H.append((round(time.time() - t0, 2), c - h)); g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
        if key and (not seen or seen[-1][1] != a): seen.append((round(time.time() - t0, 2), a))
        h = c; time.sleep(.005)
    if key: th.join()
    if r: r.wait()
    return H, [s for s in seen if s[0] > at - .3]
for i in range(n):
    H, _ = run(rec=f"um_s{i}" if i == 0 else None); print(f"standing {i}: {H or 'no hit'}", flush=True); T += [H[0][0]] if H else []
    if not T and i: print("no meteor reached the standing player twice: the demon has no target, stopping"); break
    if not T: continue
    at = sum(T) / len(T) - lead; k = "AD"[i % 2]; H, A = run(k, at, f"um_{i}"); print(f"   roll {k} at {at:.2f}: {H or 'clean'} | player anims {A}", flush=True)
