"""dsr_textures.py - shared helpers of the graphics tools: textures of DSR / ER / DS3 characters as numpy arrays (Pillow decodes BC1-BC7),
DDS written through texconv (from soulstruct). Containers through soulstruct (pure Python; SoulsFormats' memory-mapped binders crashed here)."""
import io, struct, subprocess, sys, tempfile; from pathlib import Path
import numpy as np
from PIL import Image
from soulstruct.containers import Binder, TPF
R = Path(__file__).resolve().parents[2]
GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED"); PORT = R / "dist/mods/bossy_nightreign/files_porty/chr"
ER = Path(r"C:\DSMod\workspace\nuxe\chr"); DS3 = R / "work/ds3/chr"
TEXCONV = r"C:\Users\nemos\workspace\toolsy\soulstruct\src\soulstruct\base\textures\texconv.exe"
FMT = {71: "BC1", 72: "BC1s", 74: "BC2", 77: "BC3", 78: "BC3s", 80: "BC4", 83: "BC5", 84: "BC5S", 95: "BC6H", 98: "BC7", 99: "BC7s", 28: "RGBA8", 87: "BGRA8"}
def head(b):
    h, w = struct.unpack_from("<II", b, 12); m = struct.unpack_from("<I", b, 28)[0]; f = b[84:88].decode("latin1").strip("\0")
    return (FMT.get(struct.unpack_from("<I", b, 128)[0], "?") if f == "DX10" else f), w, h, m
def arr(b, size=None):
    if b[84:88] == b"DX10" and b[128] in (72, 75, 78): b = b[:128] + bytes([b[128] - 1]) + b[129:]  # Pillow lacks the sRGB BC1-BC3 ids; same data
    im = Image.open(io.BytesIO(b)).convert("RGBA")
    return np.dstack([np.asarray(q.resize(size, Image.BOX)) for q in im.split()]) if size else np.asarray(im)  # per channel: Pillow premultiplies RGBA by alpha
def chr_path(c, src="auto"):
    if src == "er": return ER / f"{c}_h.texbnd.dcx"
    if src == "ds3": return DS3 / f"{c}.texbnd.dcx"
    p = PORT / f"{c}.chrbnd.dcx"
    return GAME / f"chr/{c}.chrbnd.dcx" if src == "game" or (src == "auto" and not p.exists()) else p
def chr_textures(c, src="auto"):
    """name.lower() -> (name, dds bytes). src: auto (our port if there is one) / game / er / ds3."""
    out = {}
    def tpf(d):
        for q in TPF.from_bytes(d).textures: out[q.stem.lower()] = (q.stem, bytes(q.data))
    for e in Binder.from_path(chr_path(c, src)).entries:
        n = e.name.lower()
        if n.endswith((".tpf", ".tpf.dcx")): tpf(e.data)
        bdt = GAME / f"chr/{c}.chrtpfbdt"
        if n.endswith(".chrtpfbhd") and bdt.exists():
            for g in Binder.from_bytes(e.data, bdt_data=bdt.read_bytes()).entries: tpf(g.data)
    return out
def write_dds(rgba, fmt, *extra):
    """numpy RGBA uint8 -> DDS bytes with a full mip chain; fmt = texconv name (BC1_UNORM, BC3_UNORM, BC5_UNORM, BC7_UNORM ...)."""
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "t.png"; Image.fromarray(rgba, "RGBA").save(p)
        q = subprocess.run([TEXCONV, "-nologo", "-y", "-ft", "dds", "-f", fmt, "-m", "0", "-if", "BOX", *extra, "-o", d, str(p)], capture_output=True, text=True, errors="replace")
        o = next((x for x in Path(d).iterdir() if x.suffix.lower() == ".dds"), None)
        if not o: raise RuntimeError((q.stdout + q.stderr)[:400])
        return o.read_bytes()
