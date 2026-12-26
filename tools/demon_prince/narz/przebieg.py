"""przebieg.py NAME PRINCE - from obrazy/NAME/stan.csv: the attacks of the second phase in order (start ms, distance at the start) and, for every hit, what the player was doing (animation and how long it had run)."""
import csv, sys; from pathlib import Path
O = Path(__file__).resolve().parents[1] / "obrazy" / sys.argv[1]; who = sys.argv[2]; A = []; P = []; last = {}
for r in csv.DictReader(open(O / "stan.csv", encoding="utf-8")):
    w = r["who"]; a = r["anim"]; ms = int(r["ms"])
    if w not in ("player", who) or last.get(w) == a: continue
    last[w] = a; (P if w == "player" else A).append((ms, a, r["dist"]))
i = max((k for k, x in enumerate(A) if x[1] == "4012"), default=0)
print(sys.argv[1], " ".join(f"{a}@{ms / 1000:.1f}({float(d):.0f}m)" for ms, a, d in A[i:] if a != "-1" and d))
for l in open(O / "trafienia.txt", encoding="utf-8"):
    t = int(l.split(" ms")[0]); q = [x for x in P if x[0] <= t][-3:]; b = [x for x in A if x[0] <= t][-1:]
    print(f"  hit {t} {l.split('|')[0].split(':')[1].strip()} boss {b[0][1]}+{t - b[0][0]}" if b else f"  hit {t}", "player", " ".join(f"{a}+{t - ms}" for ms, a, _ in q))
