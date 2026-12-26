"""icon.py --model wp_a_0755.partsbnd.dcx --work DIR : inventory icon of the axe (160 x 180, transparent) -> DIR/icon.png.
The head of the built DSR model rendered in Blender (icon_blender.py), scaled down, sharpened, with the soft ground shadow of the stock icons."""
import argparse, subprocess, sys
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(R / "tools" / "grafika"), str(R / "tools"), str(Path(__file__).resolve().parent)]
from PIL import Image, ImageFilter
from dsr_textures import arr
from soulstruct.containers import Binder, TPF
from soulstruct.flver import FLVER
BLENDER = next((p for p in Path(r"C:\Program Files\Blender Foundation").glob("Blender */blender.exe")), None)
def prepare(model: Path, W: Path):
    W.mkdir(parents=True, exist_ok=True); b = Binder.from_path(model); f = FLVER.from_bytes(next(e for e in b.entries if e.name.lower().endswith(".flver")).data); m = f.meshes[0]; a = m.vertex_arrays[0].array
    np.savez(W / "mesh.npz", P=a["position"], N=a["normal"], UV=a["uv_0"], F=np.array(m.face_sets[0].vertex_indices).reshape(-1, 3))
    for x in TPF.from_bytes(next(e for e in b.entries if e.name.lower().endswith(".tpf")).data).textures:
        q = arr(x.data).astype(float).copy(); k = "s" if x.stem.endswith("_s") else "n" if x.stem.endswith("_n") else "a"
        if k == "n":   # DirectX normal map -> OpenGL with a rebuilt Z for Blender
            n = q[..., :2] / 127.5 - 1; q[..., 2] = (np.sqrt(np.clip(1 - (n ** 2).sum(2), 0, 1)) + 1) * 127.5; q[..., 1] = 255 - q[..., 1]
        Image.fromarray(q.astype(np.uint8)).save(W / f"{k}.png")
def finish(W: Path):
    im = Image.open(W / "render.png").convert("RGBA"); small = im.resize((160, 180), Image.LANCZOS); q = np.asarray(small.convert("RGB")).astype(float) / 255; q = np.clip(q ** 2.1 * 1.4, 0, 1) * (1.05, 1., .9)  # the stock icons are dark with bright edges
    rgb = Image.fromarray((q.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.1, 170, 2)); al = np.asarray(small.getchannel("A")).astype(float) / 255
    # shadow: the silhouette squashed onto the ground to the lower right, dark and blurred (stock icons have one)
    big = im.getchannel("A").resize((160, 180)); sh = Image.new("L", (160, 180)); sh.paste(big.transform((160, 180), Image.AFFINE, (1, -1.5, 190, 0, 4.2, -560), Image.BILINEAR)); sh = np.asarray(sh.filter(ImageFilter.GaussianBlur(1.6))).astype(float) / 255 * .72
    y = np.arange(180)[:, None]; fade = np.clip((178 - y) / 10, 0, 1); al = al * np.clip((179.5 - y) / 3, 0, 1); a = al + sh * fade * (1 - al); c = np.asarray(rgb).astype(float) * al[..., None] / np.maximum(a, 1e-4)[..., None]
    Image.fromarray(np.dstack([c.clip(0, 255), a * 255]).astype(np.uint8)).save(W / "icon.png")
if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--model", type=Path, required=True); ap.add_argument("--work", type=Path, required=True); ap.add_argument("--no-render", action="store_true"); o = ap.parse_args(); W = o.work.resolve()
    if not o.no_render:
        prepare(o.model, W); q = subprocess.run([str(BLENDER), "--background", "--factory-startup", "--python", str(Path(__file__).with_name("icon_blender.py")), "--", str(W)], capture_output=True, text=True, errors="replace"); print("\n".join(l for l in (q.stdout + q.stderr).splitlines() if "head" in l or "Error" in l or "error" in l)[:1500])
    finish(W); print(W / "icon.png")
