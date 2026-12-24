"""zolte2.py DIR... - yellow share per recording without a log: peak, first and last frame, for single-attack lab recordings"""
import re, sys; from pathlib import Path; from PIL import Image; import numpy as np
for d in map(Path, sys.argv[1:]):
    r = []
    for f in sorted(d.glob("*.jpg")):
        a = np.asarray(Image.open(f).convert("RGB").resize((160, 90))); r.append((int(re.sub(r"\D", "", f.stem) or 0), round(float(((a[..., 0] > 225) & (a[..., 1] > 200) & (a[..., 2] < 120)).mean() * 100))))
    y = [x for x in r if x[1] > 4]; print(f"{d.name:14s} {len(r):3d} frames, yellow {len(y):3d}, peak {max(r, key=lambda x: x[1]) if r else ''}", y[:14])
