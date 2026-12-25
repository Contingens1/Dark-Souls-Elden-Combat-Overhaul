"""mgla_czytaj.py FILE.csv [STEP] : short table of a gra_test.py mgla recording: distance of boss and dogs to the player, HP, animations."""
import csv, math, sys
R = list(csv.reader(open(sys.argv[1])))[1:]; st = float(sys.argv[2]) if len(sys.argv) > 2 else .5; last = -9; hp = None
for r in R:
    r = [float(x) for x in r]; t = r[1]; new = hp is not None and r[5] < hp; hp = r[5]
    if t < last: last = -9
    if t - last < st and not new: continue
    last = t; p = r[2:5]; e = r[11:]; print(f"{'HIT' if new else '   '} t {t:5.2f} at {p[0]:5.1f} {p[2]:5.1f} hp {hp:5.0f} a {r[6]:5.0f} cam {r[10]:.1f} |", " | ".join(f"{e[5 * i]:5.1f} {e[5 * i + 1]:4.1f} {e[5 * i + 2]:5.1f} d {math.dist(p, e[5 * i:5 * i + 3]):4.1f} a {e[5 * i + 4]:5.0f}" for i in range(len(e) // 5)))
