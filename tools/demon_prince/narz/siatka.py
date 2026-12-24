"""siatka.py OUT.jpg COLUMNS DIR:MS,MS,... ... - chosen frames of several recordings on one sheet, HUD cropped"""
import sys; from pathlib import Path; from PIL import Image, ImageDraw
out, n = sys.argv[1], int(sys.argv[2]); P = []
for a in sys.argv[3:]:
    d, ms = a.rsplit(":", 1); F = {int(f.stem): f for f in Path(d).glob("*.jpg") if f.stem.isdigit()}
    for m in map(int, ms.split(",")): k = min(F, key=lambda t: abs(t - m)); im = Image.open(F[k]); W, H = im.size; P.append((im.crop((int(W * .08), int(H * .08), int(W * .92), int(H * .92))), f"{Path(d).name} {k}"))
w = 1860 // n; h = int(w * P[0][0].height / P[0][0].width); o = Image.new("RGB", (w * n, h * -(-len(P) // n)))
for i, (im, t) in enumerate(P): im = im.resize((w, h)); ImageDraw.Draw(im).text((4, 3), t, fill="yellow"); o.paste(im, (i % n * w, i // n * h))
o.save(out, quality=87); print(out, o.size)
