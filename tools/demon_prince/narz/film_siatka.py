"""film_siatka.py OUT.jpg WIDTH VIEW MS,MS,... NAME ... - contact sheet from the 60 fps films: rows = looks, columns = moments. VIEW:x0,y0,x1,y1 cuts a box."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); from PIL import Image, ImageDraw; import laser_film as F
OUT = Path(sys.argv[1]).resolve(); W, (v, *b), M, N = int(sys.argv[2]), sys.argv[3].split(":"), [int(x) for x in sys.argv[4].split(",")], sys.argv[5:]; box = tuple(int(x) for x in b[0].split(",")) if b else None; w = W // len(M); o = None
for r, n in enumerate(N):
    for c, im in enumerate(F.frames(v, n, M, box)): h = w * im.height // im.width; o = o or Image.new("RGB", (w * len(M), h * len(N))); im = im.resize((w, h), Image.LANCZOS); ImageDraw.Draw(im).text((4, 3), f"{v} {n} {M[c]}", fill="cyan"); o.paste(im, (c * w, r * h))
o.save(OUT, quality=88); print(OUT, o.size)
