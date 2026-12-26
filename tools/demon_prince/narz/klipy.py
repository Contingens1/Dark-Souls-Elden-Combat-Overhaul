"""klipy.py DIR [WHO] - the clips of one demon in a fight recording (stan.csv of nagraj.py): start in ms of the recording, clip, longest time, distance at the start"""
import csv, sys; from pathlib import Path
who = sys.argv[2] if len(sys.argv) > 2 else "502001"; last = None; out = []
for r in csv.DictReader(open(Path(sys.argv[1]) / "stan.csv", encoding="utf-8")):
    if r["who"] != who or r["anim"] in ("", "-1"): continue
    t = int(r["t_anim"] or 0)
    if r["anim"] != last or t < T - 200: out.append([int(r["ms"]) - t, r["anim"], t, r["dist"]]); last = r["anim"]
    T = t; out[-1][2] = t
print(" | ".join(f"{a} {b} ({c} ms, {d} m)" for a, b, c, d in out if c > 300))
