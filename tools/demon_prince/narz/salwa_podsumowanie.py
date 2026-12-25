"""salwa_podsumowanie.py [FROM "dd.mm HH:MM"] - sums up work/salwa/tor.json (lab) and bitwy.json (fights): volleys that hit a standing player, and for players who rolled the result by how long before the arrival of the comets the roll began."""
import json, sys; from collections import defaultdict; from pathlib import Path
D = Path(__file__).resolve().parents[1] / "work/salwa"; since = sys.argv[1] if len(sys.argv) > 1 else "25.12 21:50"; B = defaultdict(lambda: [0, 0]); M = defaultdict(lambda: [0, 0])
for f, where in (("tor.json", "lab"), ("bitwy.json", "fight")):
    for r in json.loads((D / f).read_text()) if (D / f).exists() else []:
        if r["when"] < since: continue
        V = [v for v in r["volleys"] if v["start"][0] < 1e9 and v["near"] and v["near"][0] < 9]; m = r["mode"].rstrip("0123456789"); k = (where, m if not m.startswith("roll") else "roll", r["dist"]); used = set()
        for v in V:
            hit = [h for h in v["hit"] if (h[0] + v["arrive"]) not in used]; [used.add(h[0] + v["arrive"]) for h in hit]; M[k][0] += 1; M[k][1] += bool(hit)
            if v["roll"] is not None and 0 <= v["roll"] < 1.0: b = min(int(v["roll"] / .1), 9); B[b][0] += 1; B[b][1] += bool(hit)
print("mode: volleys, hit"); [print("  ", k, v) for k, v in sorted(M.items(), key=str)]
print("roll began before the arrival: volleys, hit"); [print(f"   {b / 10:.1f}-{b / 10 + .1:.1f} s", v) for b, v in sorted(B.items())]
