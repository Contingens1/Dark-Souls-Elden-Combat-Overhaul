"""obok.py OUT.jpg REF.jpg:TILE_W:TILE_H:INDEX[,INDEX] DIR:MS[,MS...] ... - DS3 reference tiles (cut from a contact sheet) in the first row, our frames below, same width."""
import sys; from pathlib import Path; from PIL import Image, ImageDraw
W = 620; rows = []
for a in sys.argv[2:]:
    p, rest = a.split(".jpg:") if ".jpg:" in a else (None, None); pics = []
    if p:
        im = Image.open(p + ".jpg"); c, r, idx = rest.split(":"); w, h = int(c), int(r); c = im.width // w
        for i in map(int, idx.split(",")): pics.append((im.crop((i % c * w, i // c * h, (i % c + 1) * w, (i // c + 1) * h)), "DS3"))
    else:
        d, ms = a.rsplit(":", 1); F = {int(f.stem): f for f in Path(d).glob("*.jpg") if f.stem.isdigit()}
        for m in map(int, ms.split(",")): k = min(F, key=lambda t: abs(t - m)); im = Image.open(F[k]); pics.append((im.crop((0, 0, int(im.width * .945), int(im.height * .89))), f"ours {k / 1000:.2f}"))
    rows.append([(x.resize((W, x.height * W // x.width)), t) for x, t in pics])
H = [max(x.height for x, _ in r) for r in rows]; o = Image.new("RGB", (W * max(map(len, rows)), sum(H))); y = 0
for r, h in zip(rows, H):
    for i, (x, t) in enumerate(r): o.paste(x, (i * W, y)); ImageDraw.Draw(o).text((i * W + 5, y + 3), t, fill="yellow")
    y += h
o.save(sys.argv[1], quality=88); print(sys.argv[1], o.size)
