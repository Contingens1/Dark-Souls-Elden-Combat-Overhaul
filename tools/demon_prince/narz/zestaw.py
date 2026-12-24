"""zestaw.py OUT.jpg WIDTH NAME=REF:COLS:i,i,i|DIR:ms,ms,ms ... - one row per effect: three DS3 tiles (cut from the contact sheets in ref/) and three frames of ours"""
import sys; from pathlib import Path; from PIL import Image, ImageDraw
H = Path(__file__).resolve().parents[1]; w = int(sys.argv[2]) // 6; h = w * 9 // 16; A = sys.argv[3:]; o = Image.new("RGB", (w * 6, h * len(A)))
for r, a in enumerate(A):
    name, x = a.split("="); ref, ours = x.split("|"); P = []
    if ref:
        f, c, idx = ref.split(":"); im = Image.open(H / "ref" / (f + ".jpg")); c = int(c); tw = 448 if f.startswith("ds") else {3: 402, 4: 302}[c]; th = tw * 9 // 16
        for i in map(int, idx.split(",")): P.append((im.crop((i % c * tw, i // c * th, (i % c + 1) * tw - 2, (i // c + 1) * th - 2)), "DS3"))
    else: P += [(Image.new("RGB", (16, 9)), "no DS3 frame")] * 3
    d, ms = ours.split(":"); F = {int(f.stem): f for f in (H / "obrazy" / d).glob("*.jpg") if f.stem.isdigit()}
    for m in map(int, ms.split(",")): k = min(F, key=lambda t: abs(t - m)); im = Image.open(F[k]); P.append((im.crop((0, 0, int(im.width * .95), int(im.height * .95))), f"{name} {k}"))
    for i, (im, t) in enumerate(P): im = im.resize((w, h)); ImageDraw.Draw(im).text((4, 3), t, fill="yellow"); o.paste(im, (i * w, r * h))
o.save(sys.argv[1], quality=88); print(sys.argv[1], o.size)
