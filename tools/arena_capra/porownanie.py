"""porownanie.py OUT.jpg COLUMNS "title|title|..." "row label;pic;pic;..." ... : labelled comparison sheet (pictures at their own proportions, one row per argument; - = empty)."""
import sys
from PIL import Image, ImageDraw, ImageFont
W = 760; out, n, titles = sys.argv[1], int(sys.argv[2]), sys.argv[3].split("|"); font = ImageFont.truetype("arial.ttf", 24); rows = []
for a in sys.argv[4:]:
    label, *pics = a.split(";"); ims = [None if p == "-" else Image.open(p).convert("RGB") for p in pics]; H = max(i.height * W // i.width for i in ims if i); r = Image.new("RGB", (n * W + (n - 1) * 8, H + 34), (24, 24, 24)); ImageDraw.Draw(r).text((8, 3), label, (235, 225, 200), font)
    for k, i in enumerate(ims): i and r.paste(i.resize((W, i.height * W // i.width)), (k * (W + 8), 34))
    rows.append(r)
S = Image.new("RGB", (rows[0].width, 40 + sum(r.height for r in rows)), (24, 24, 24)); d = ImageDraw.Draw(S); y = 40
for k, t in enumerate(titles): d.text((k * (W + 8) + 8, 6), t, (255, 210, 120), font)
for r in rows: S.paste(r, (0, y)); y += r.height
S.save(out, quality=86); print(out, S.size)
