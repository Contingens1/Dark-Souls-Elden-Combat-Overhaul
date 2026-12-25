"""podglad_wiazek.py OUT.jpg NAME ... - rough offline picture of the beams (trails only, no particles) over a frame of the arena: same layers, colours and blending as in the effect. For sorting out looks that resemble each other before the game is started."""
import io, sys, ntpath; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H.parents[2] / "tools"))
import numpy as np; from PIL import Image, ImageDraw; import fxr, laser_warstwy as L, laser_warianty as W1, tekstury_wlasne as T
OUT = Path(sys.argv[1]).resolve(); REC = []; _t = fxr.Effect.trail
def spy(self, life, tex, width, seconds, rgb, alpha, gain=1, blend=0, **k): REC.append((tex, width, rgb, alpha, gain, blend)); return _t(self, life, tex, width, seconds, rgb, alpha, gain=gain, blend=blend, **k)
fxr.Effect.trail = spy; own = {}; PX, WI, HE, LEN = 100, 1280, 460, 28.0
def tex(i):
    if i in own: return own[i]
    if i in T.TEX: a = T.TEX[i]() / 255.
    else:
        from sfbridge import load_soulsformats, read_binder, read_file; import pakuj; sf = load_soulsformats(); b = read_binder(sf.BND3, str(pakuj.LAB)); f = next(f for f in b.Files if ntpath.basename(str(f.Name)).lower() == f"s{i:05d}.tpf"); a = np.asarray(Image.open(io.BytesIO(bytes(read_file(sf.TPF, f.Bytes).Textures[0].Bytes.ToArray()))).convert("RGBA")) / 255.
    own[i] = a; return a
def draw(name, bg):
    REC.clear(); (L.LOOKS.get(name) or W1.SETS[name])()[2](200000502, .17); im = bg.copy(); im = im ** 2.2 if False else im
    for t, w, rgb, al, g, bl in REC:
        a = tex(t); h = int(w * PX * 2); x0 = int(a.shape[1] * 4 / LEN); x1 = int(a.shape[1] * (4 + WI / PX) / LEN); s = np.asarray(Image.fromarray((a[:, x0:max(x1, x0 + 1)] * 255).astype("uint8"), "RGBA").resize((WI, h), Image.BILINEAR)) / 255.; y = HE // 2 - h // 2; top = max(0, -y); s = s[top:top + HE]; y = max(y, 0); c = s[..., :3] * np.array(rgb) * g; k = s[..., 3:] * al; R = im[y:y + s.shape[0]]; im[y:y + s.shape[0]] = np.clip(R * (1 - k) + c * k if bl == 2 else R + c * k, 0, 1)
    return im
if __name__ == "__main__":
    f = Image.open(H / "obrazy/lw/s_now/01500.jpg").crop((0, 250, 560, 451)).resize((WI, HE), Image.LANCZOS); bg = np.asarray(f) / 255.; N = sys.argv[2:]; o = Image.new("RGB", (WI, HE // 2 * len(N)))
    for i, n in enumerate(N): im = Image.fromarray((draw(n, bg) * 255).astype("uint8")); ImageDraw.Draw(im).text((6, HE // 4 + 6), n, fill="cyan"); o.paste(im.crop((0, HE // 4, WI, HE // 4 + HE // 2)), (0, i * HE // 2))
    o.save(OUT, quality=90); print(sys.argv[1], o.size)
