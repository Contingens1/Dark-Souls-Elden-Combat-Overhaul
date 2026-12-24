"""laser_wysokosc.py NAME... - recorded fights: at every laser clip (3014, 3015) the height of the demon and of the player, their distance and the hits; why the lance reaches farther than on the flat lab floor."""
import csv, sys; from pathlib import Path
O = Path(__file__).resolve().parents[1] / "obrazy"
for n in sys.argv[1:]:
    if not (O / n / "stan.csv").exists(): continue
    P = {}; S = {}
    for r in csv.DictReader(open(O / n / "stan.csv", encoding="utf-8")):
        if r["who"] == "player": P = r; continue
        if r["anim"] in ("3014", "3015") and P: S.setdefault((r["who"], r["anim"]), []).append((int(r["ms"]), float(r["y"]), float(P["y"]), float(r["dist"]), float(r["x"]), float(r["z"]), float(P["x"]), float(P["z"]), int(r["t_anim"])))
    H = [int(l.split(" ")[0]) for l in open(O / n / "trafienia.txt", encoding="utf-8")]
    for (w, a), L in S.items():
        m = [q for q in L if q[8] >= 2000][:1] or L[-1:]; q = m[0]; print(f"{n} {a}: demon at ({q[4]:.0f}, {q[1]:.1f}, {q[5]:.0f}), player ({q[6]:.0f}, {q[2]:.1f}, {q[7]:.0f}), {q[1] - q[2]:+.1f} m higher, distance {q[3]:.0f} m, hits {[h for h in H if L[0][0] <= h <= L[-1][0] + 300] or 'none'}")
