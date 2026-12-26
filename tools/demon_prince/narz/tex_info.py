"""tex_info.py ID ... - how the game stores its effect textures: format, size, mips, range of the colour and alpha channels (is the shape in RGB or in A?)"""
import sys, io, ntpath; from pathlib import Path; R = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(R / "tools")); H = Path(__file__).resolve().parents[1]
import numpy as np; from PIL import Image; from sfbridge import load_soulsformats, read_binder, read_file
sf = load_soulsformats(); b = read_binder(sf.BND3, str(H / "lab/files/sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx")); want = {f"s{int(a):05d}.tpf": a for a in sys.argv[1:]}
for f in b.Files:
    n = ntpath.basename(str(f.Name)).lower()
    if n in want:
        x = read_file(sf.TPF, f.Bytes).Textures[0]; raw = bytes(x.Bytes.ToArray()); im = Image.open(io.BytesIO(raw)); a = np.asarray(im.convert("RGBA")).astype(int); hdr = raw[84:88], int.from_bytes(raw[128:132], "little") if raw[84:88] == b"DX10" else 0
        print(n, im.size, im.mode, hdr, "mips", int.from_bytes(raw[28:32], "little"), "RGB", a[..., :3].min(), a[..., :3].max(), round(a[..., :3].mean(), 1), "A", a[..., 3].min(), a[..., 3].max(), round(a[..., 3].mean(), 1), "corr", round(float(np.corrcoef(a[..., 0].ravel(), a[..., 3].ravel())[0, 1]), 2) if a[..., 3].std() and a[..., 0].std() else "-")
