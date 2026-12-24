"""arkusz.py DIR OUT.jpg T0_MS STEP_MS COUNT [COLS] [WIDTH] [X0,Y0,X1,Y1 as fractions] : contact sheet from a recording of nagraj.py (nearest frame for each time)."""
import sys; from pathlib import Path; from PIL import Image, ImageDraw
D = Path(sys.argv[1]); t0, st, n = (int(x) for x in sys.argv[3:6]); cols = int(sys.argv[6]) if len(sys.argv) > 6 else 4; W = int(sys.argv[7]) if len(sys.argv) > 7 else 400; C = [float(x) for x in sys.argv[8].split(",")] if len(sys.argv) > 8 else (0, 0, 1, 1)
F = {int(f.stem): f for f in D.glob("*.jpg") if f.stem.isdigit()}; pic = []
for i in range(n):
    k = min(F, key=lambda t: abs(t - (t0 + i * st))); im = Image.open(F[k]); w, h = im.size; im = im.crop((int(C[0] * w), int(C[1] * h), int(C[2] * w), int(C[3] * h))); im = im.resize((W, im.height * W // im.width)); ImageDraw.Draw(im).text((4, 2), f"{k / 1000:.2f}", fill="yellow"); pic.append(im)
H = pic[0].height; o = Image.new("RGB", (cols * W, -(-n // cols) * H)); [o.paste(p, (i % cols * W, i // cols * H)) for i, p in enumerate(pic)]; o.save(sys.argv[2], quality=88); print(sys.argv[2], o.size)
