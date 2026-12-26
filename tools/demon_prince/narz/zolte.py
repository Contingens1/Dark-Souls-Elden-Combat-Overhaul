"""zolte.py DIR... - share of saturated yellow pixels (R,G > 225, B < 110) per frame, listed with the running clip of the living demon: which attack paints the screen yellow?"""
import sys; from pathlib import Path; from PIL import Image; import numpy as np, re
for d in map(Path, sys.argv[1:]):
    L = [(int(m[1]), m[2]) for x in d.with_suffix(".log").read_text(encoding="utf-8", errors="replace").splitlines() if (m := re.match(r"\s*(\d+) Demon in Pain\s+anim (-?\d+)", x))] or [(0, "?")]
    L2 = [(int(m[1]), m[2]) for x in d.with_suffix(".log").read_text(encoding="utf-8", errors="replace").splitlines() if (m := re.match(r"\s*(\d+) Demon from Below\s+anim (-?\d+)", x))] or [(0, "?")]
    out = []
    for f in sorted(d.glob("*.jpg"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0)):
        t = int(re.sub(r"\D", "", f.stem) or 0); a = np.asarray(Image.open(f).convert("RGB").resize((160, 90)))
        s = ((a[..., 0] > 225) & (a[..., 1] > 200) & (a[..., 2] < 120)).mean() * 100
        if s > 6:
            g = lambda K: next(((c, t - b) for b, c in reversed(K) if b <= t), ("?", 0)); out.append((t, round(s), g(L), g(L2)))
    print(d.name, len(out), "yellow frames"); last = -9999
    for t, s, a, b in out:
        if t - last > 400: print(f"  {t:6d} ms {s:3d}% | Pain {a[0]} +{a[1]} | Below {b[0]} +{b[1]}")
        last = t
