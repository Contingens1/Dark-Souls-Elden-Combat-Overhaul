"""siatka2.py OUT.jpg WIDTH PREFIX MS,MS,... NAME ... - rows = recordings obrazy/lw/<PREFIX>_<NAME>, columns = moments (nearest frame), whole frames, small label"""
import sys; from pathlib import Path; from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; W, pre, M, N = int(sys.argv[2]), sys.argv[3], [int(x) for x in sys.argv[4].split(",")], sys.argv[5:]; w = W // len(M); o = None
for r, n in enumerate(N):
    F = {int(f.stem): f for f in (H / "obrazy/lw" / f"{pre}_{n}").glob("*.jpg")}
    for c, m in enumerate(M):
        k = min(F, key=lambda t: abs(t - m)); im = Image.open(F[k]); h = w * im.height // im.width; o = o or Image.new("RGB", (w * len(M), h * len(N))); im = im.resize((w, h), Image.LANCZOS); ImageDraw.Draw(im).text((4, 3), f"{pre} {n} {k}", fill="cyan"); o.paste(im, (c * w, r * h))
o.save(sys.argv[1], quality=88); print(sys.argv[1], o.size)
