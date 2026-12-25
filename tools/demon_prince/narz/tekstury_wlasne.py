"""tekstury_wlasne.py [lab] - our own drawn textures for the layered lasers (numpy noise only, nothing taken from a game): white picture + shape in the alpha channel, like the game's own effect textures; DXT5 with mips.
U = along the beam, V = across it; every band is periodic in U. A beam drawn as one smooth trail always ends up as a white tube, so the shape of each look is in its texture.
IDs s30050-s30069, binder entries 100350-100369. "lab" packs them into the lab CommonEffects. Preview: work/laser/tex/sheet.jpg"""
import io, struct, sys; from pathlib import Path; import numpy as np; from PIL import Image, ImageDraw, ImageFont
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; T = H / "work/laser/tex"; W, V = 2048, 256
u, v = np.meshgrid(np.arange(W) / W, (np.arange(V) + .5) / V * 2 - 1); av = abs(v)      # u 0..1 along, v -1..1 across
def noise(seed, fx, fy, w=W, h=V, octaves=4):
    """periodic noise 0..1: filtered white noise; fx, fy = blobs along / across"""
    g = np.random.default_rng(seed); o = np.zeros((h, w))
    for k in range(octaves):
        s = np.fft.fft2(g.standard_normal((h, w))); kx, ky = np.fft.fftfreq(w) * w, (np.fft.fftfreq(h) * h)[:, None]; q = np.fft.ifft2(s * np.exp(-((kx / (fx * 2 ** k)) ** 2 + (ky / (fy * 2 ** k)) ** 2))).real; o += q / q.std() * .55 ** k
    o = (o - o.mean()) / o.std(); return np.clip(.5 + o / 4.4, 0, 1)
def line(seed, f, w=W, octaves=5, rough=.6):
    """periodic 1D noise -1..1"""
    g = np.random.default_rng(seed); o = np.zeros(w); x = np.arange(w) / w * 2 * np.pi
    for k in range(octaves):
        for m in range(3): o += rough ** k * np.sin(x * round(f * 2 ** k * (1 + .37 * m)) + g.uniform(0, 6.283)) * g.uniform(.5, 1)
    return o / abs(o).max()
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
roll = lambda a, px: np.take_along_axis(a, (np.arange(W)[None] + np.round(px).astype(int)) % W, 1)     # shift every pixel along U
edge = smooth(1, .9, av)                                                                    # nothing may touch the border of the band
def strand(c, width, soft=2.2): return np.exp(-(abs(v - c) / width) ** soft)
def ruler():
    im = Image.new("L", (W, V), 40); d = ImageDraw.Draw(im); F = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", 150)
    for i in range(8): d.rectangle((i * 256, 0, i * 256 + 12, V), fill=255); d.text((i * 256 + 80, 40), str(i), font=F, fill=255)
    d.rectangle((0, 0, W, 8), fill=255); return np.asarray(im) / 255
def flames(seed):
    """torn tongues of fire leaning back along the beam; dense in the middle, holes towards the edge"""
    n = roll(noise(seed, 9, 2.2), av * 260); m = roll(noise(seed + 1, 26, 5), av * 420); reach = .16 + .84 * (.6 * n + .4 * m) ** 1.9 * 2.3
    body = smooth(0, .10, reach - av); holes = smooth(.40, .56, .45 * n + .55 * m + .34 * (1 - av)); s = body * holes * edge
    heat = np.clip(1.25 * (reach - av) / reach, 0, 1) * (.55 + .6 * m) * (1 - .35 * av); return rgba(s, np.repeat(np.clip(.16 + heat, 0, 1)[..., None], 3, 2))      # hot root, dark tips: the tint of the layer makes yellow -> red or white -> blue
def helix(phase, turns=5):
    """one strand of a rope: a sine with the back half thinner and darker, so that two of them (phase 0 and 1/2) twist around each other"""
    a = 2 * np.pi * (u * turns + phase); c, z = .74 * np.sin(a), np.cos(a); return strand(c, .13 + .07 * z, 3) * (.62 + .38 * z) * edge * (.72 + .5 * noise(int(phase * 10) + 40, 60, 6))
def arcs(seed, n=3, reach=.9, step=(34, 70), branches=7):
    """lightning: zigzag lines that jump away from the middle and come back, with side branches; a hard white line and a faint glow"""
    g = np.random.default_rng(seed); S = Image.new("L", (W * 3, V * 2), 0); d = ImageDraw.Draw(S); Y = lambda y: (y + 1) * V
    def split(P, k=3):   # every piece broken again and again, so that no line is straight
        for _ in range(k): P = [q for (a, b), (c, e) in zip(P, P[1:]) for q in ((a, b), ((a + c) / 2 + g.normal(0, .07) * (c - a), float(np.clip((b + e) / 2 + g.normal(0, .0011) * (c - a), -.93, .93))))] + [P[-1]]
        return P
    for i in range(n):
        x, y, P = 0, 0., [(0, 0.)]; big = reach * (1 if i else .45)
        while x < W - 90: x += int(g.integers(*step)); y = float(np.clip(y * .72 + g.normal(0, .36) * big, -big, big)); P.append((x, y))
        P.append((W, 0.)); J, P = P, split(P); w = 6 if i == 0 else 5
        for k in range(3): d.line([(px + k * W, Y(py)) for px, py in P], fill=255 if i < 2 else 200, width=w, joint="curve")
        for j in g.integers(1, len(J) - 1, branches):
            x, y = J[j]; s = 1 if y > 0 else -1; Q = [(x, y)]
            for _ in range(int(g.integers(2, 5))): x += int(g.integers(18, 48)); y = float(np.clip(y + s * g.uniform(.03, .22), -.9, .9)); Q.append((x, y))
            Q = split(Q, 2)
            for k in range(3): d.line([(px + k * W, Y(py)) for px, py in Q], fill=170, width=3)
    from PIL import ImageFilter
    L = [np.asarray(q.crop((W, 0, 2 * W, 2 * V)).resize((W, V), Image.LANCZOS)) / 255. for q in (S, S.filter(ImageFilter.GaussianBlur(14)))]; return np.clip(L[0] + 1.1 * L[1], 0, 1) * edge
def pulses(n=8):
    """drops of fire: round hot head, torn tail"""
    p = (u * n) % 1; m = roll(noise(71, 40, 6), av * 200); h = np.where(p < .8, (p / .8) ** 1.25, np.sqrt(np.clip(1 - ((p - .8) / .2) ** 2, 0, 1))) * (.70 + .5 * (m - .5)); s = smooth(0, .10, h - av) * smooth(.30, .52, m + .55 * p + .2 * (1 - av)) * edge
    return rgba(s, np.repeat(np.clip(.12 + 1.25 * p * np.clip(1.5 * (h - av) / np.maximum(h, .05), 0, 1), 0, 1)[..., None], 3, 2))
def cracks(seed=5):
    """lava: two pictures in one, cracks bright (1) between dark plates (0)"""
    g = np.random.default_rng(seed); P = np.stack([g.uniform(0, 8, 90), g.uniform(-1.1, 1.1, 90)], 1); X, Y = u * 8 + .12 * (noise(7, 40, 8) - .5), v + .25 * (noise(8, 40, 8) - .5); d = np.sort(np.stack([np.hypot((X - a + 4) % 8 - 4, (Y - b)) for a, b in P]), 0)[:2]; return np.exp(-((d[1] - d[0]) / .075) ** 1.4)
def ragged(seed, lo=.80, amp=.10, f=24): r = lo + amp * line(seed, f)[None] * np.where(v < 0, 1, -1) + .5 * amp * (noise(seed, 60, 6) - .5); return smooth(0, .05, r - av)
def smoke(seed): n = roll(noise(seed, 7, 1.6, octaves=5), av * 160); return smooth(.30, .75, n * 1.25 * (1.08 - av ** 1.6)) * edge
def rgba(shape, rgb=None): a = np.clip(shape, 0, 1); c = np.ones((*a.shape, 3)) if rgb is None else np.clip(rgb, 0, 1); return (np.dstack([c, a]) * 255 + .5).astype("uint8")
def lava(): c = cracks()[..., None]; heat = (1 - av ** 2)[..., None] * .35; return rgba(ragged(3, .86, .08), (1 - c) * (np.array([.20, .045, .02]) + heat * np.array([.9, .22, .03])) + c * np.array([1, .72, .22]))
def eclipse(): r = ragged(11, .80, .10, 30); rim = smooth(.18, .0, abs(r * .5 - .25)) ; k = np.exp(-((av - .74) / .07) ** 2)[..., None]; return rgba(r, np.array([.012, .0, .008]) + k * np.array([.95, .05, .03]))
def diamonds(n=9):
    """jet of a cutting torch: a soft clear tube with a row of bright shock diamonds, each one a little torn"""
    m = noise(81, 30, 5); z = abs(((u * n) % 1) * 2 - 1); lobe = smooth(0, .42, .74 * z ** .8 - av + .16 * (m - .5)) ; tube = smooth(.86, .52, av + .10 * (m - .5)); s = np.clip(.50 * tube + .75 * lobe * (.4 + .6 * z), 0, 1) * edge
    return rgba(s, np.repeat(np.clip(.22 + .30 * tube * m + 1.0 * lobe * z, 0, 1)[..., None], 3, 2))
Q = 512; qx, qy = np.meshgrid((np.arange(Q) + .5) / Q * 2 - 1, (np.arange(Q) + .5) / Q * 2 - 1); qr, qa = np.hypot(qx, qy), np.arctan2(qy, qx)
def swirl(arms=3): s = .5 + .5 * np.cos(arms * qa - 7.5 * qr ** .7 * 2.2); n = noise(51, 8, 8, Q, Q); return smooth(.55, .95, s * (.75 + .5 * n)) * smooth(.98, .60, qr) * smooth(.04, .22, qr)
def crackle(seed=61, n=9):
    """lightning bursting from one point"""
    from PIL import ImageFilter; g = np.random.default_rng(seed); S = Image.new("L", (Q * 2, Q * 2), 0); d = ImageDraw.Draw(S); c = Q
    def run(x, y, a, L, w):
        while L > 0 and w >= 2:
            s = g.uniform(18, 46); a += g.normal(0, .34); x2, y2 = x + s * np.cos(a), y + s * np.sin(a); d.line([(x, y), (x2, y2)], fill=255, width=int(w)); x, y, L, w = x2, y2, L - s, w * .95
            if g.random() < .28: run(x, y, a + g.choice((-1, 1)) * g.uniform(.5, 1.1), L * .55, w * .65)
    for i in range(n): run(c, c, 6.283 * i / n + g.uniform(-.25, .25), g.uniform(.95, 1.5) * Q, 12)
    L = [np.asarray(q.resize((Q, Q), Image.LANCZOS)) / 255. for q in (S, S.filter(ImageFilter.GaussianBlur(16)))]; return np.clip(L[0] + 1.2 * L[1], 0, 1) * smooth(1, .8, qr)
def splinter(): return smooth(1, .75, abs(qx) * 2.4 + abs(qy + .25 * qx) * 1.05)
TEX = {30050: lambda: rgba(ruler()), 30051: lambda: flames(1), 30052: lambda: flames(4), 30053: lambda: rgba(helix(0)), 30054: lambda: rgba(helix(.5)), 30055: lambda: rgba(arcs(2)), 30056: lambda: rgba(arcs(3, 4, 1, (26, 60), 9)), 30057: pulses,
       30058: lava, 30059: eclipse, 30060: lambda: rgba(smoke(9)), 30061: diamonds, 30062: lambda: rgba(ragged(31, .76, .16, 11)), 30063: lambda: rgba(arcs(6, 2, .5)), 30064: lambda: rgba(swirl()), 30065: lambda: rgba(crackle()), 30066: lambda: rgba(crackle(62, 7)), 30067: lambda: rgba(splinter()), 30068: lambda: flames(1), 30069: lambda: flames(4)}   # 30068-69: the flames once, not four times, for slow bullets (the picture lies on 0.4 s of flight, whatever the speed)
ONCE = (30050, 30068, 30069)
def lay(a): return a if a.shape[1] != W else np.tile(np.asarray(Image.fromarray(a, "RGBA").resize((W // 2, V), Image.LANCZOS)), (1, 4, 1))   # 4096 x 256
def dds(a):
    """RGBA array -> DXT5 DDS with all mips (Pillow writes one level at a time)"""
    im = Image.fromarray(a, "RGBA"); w, h = im.size; body, n, head = b"", 0, None
    while True:
        s = io.BytesIO(); im.resize((max(w, 1), max(h, 1)), Image.LANCZOS if n else Image.NEAREST).resize((max(w, 4), max(h, 4))).save(s, "DDS", pixel_format="DXT5"); r = s.getvalue(); head = head or r[:128]; body += r[128:]; n += 1
        if w <= 4 and h <= 4: break
        w, h = max(w // 2, 4 if w >= 4 else 1), max(h // 2, 4 if h >= 4 else 1)
        if n > 9: break
    b = bytearray(head); struct.pack_into("<I", b, 8, struct.unpack_from("<I", b, 8)[0] | 0x20000); struct.pack_into("<I", b, 28, n); struct.pack_into("<I", b, 108, 0x401008); return bytes(b) + body
def sheet(D):
    o = Image.new("RGB", (1500, 150 * len(D)), (120, 50, 20)); d = ImageDraw.Draw(o)
    for i, (k, a) in enumerate(D.items()): im = Image.fromarray(a, "RGBA").resize((1440 if a.shape[1] == W else 140, 140)); o.paste(im, (56, 150 * i + 4), im); d.text((2, 150 * i + 60), str(k), fill="yellow")
    o.save(T / "sheet.jpg", quality=88)
def pack(D, path):
    sys.path.insert(0, str(R / "tools")); import ntpath; from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory
    path = Path(path).resolve(); sf = load_soulsformats(); b = read_binder(sf.BND3, str(path)); F = {ntpath.basename(str(f.Name)).lower(): f for f in b.Files}; ids = {int(f.ID): f for f in b.Files}; donor = F["s20029.tpf"]; folder = str(donor.Name).rsplit("\\", 1)[0]
    for k, a in D.items():
        t = read_file(sf.TPF, donor.Bytes); x = t.Textures[0]; x.Name = f"s{k:05d}"; x.Format = 5; x.Bytes = to_memory(net_bytes(dds(a if k in ONCE else lay(a)))); raw = to_memory(t.Write()); n, i = f"s{k:05d}.tpf", 100350 + k - 30050; old = ids.get(i); assert old is None or ntpath.basename(str(old.Name)).lower() == n, (i, old and str(old.Name))
        if old is not None: old.Bytes = raw
        else: assert n not in F, n; b.Files.Add(sf.BinderFile(donor.Flags, i, f"{folder}\\{n}", raw))
    L = sorted(list(b.Files), key=lambda f: int(f.ID)); b.Files.Clear(); [b.Files.Add(f) for f in L]; tmp = path.with_suffix(".tmp"); b.Write(str(tmp)); b.Dispose(); tmp.replace(path); print("textures", list(D), "->", path)
if __name__ == "__main__":
    D = {k: f() for k, f in TEX.items()}; T.mkdir(parents=True, exist_ok=True); [(T / f"s{k:05d}.dds").write_bytes(dds(a if k in ONCE else lay(a))) for k, a in D.items()]; sheet(D); print(T / "sheet.jpg")
    if "lab" in sys.argv[1:]: import pakuj; pack(D, pakuj.LAB)
