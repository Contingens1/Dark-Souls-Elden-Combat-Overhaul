"""polysk.py - materials of the packed c5020 and the mean of every channel of their g_Specular map (meaning of the channels: DZIENNIK W-147)."""
import io, sys; from pathlib import Path; import numpy as np; from PIL import Image
sys.path.insert(0, r"C:/DSMod/workspace/toolsy/soulstruct/src"); from soulstruct.containers import Binder, TPF; from soulstruct.flver import FLVER
b = Binder.from_path(Path(__file__).resolve().parents[1] / "poc_mod/files/chr/c5020.chrbnd.dcx"); f = FLVER.from_bytes(next(e for e in b.entries if e.name.endswith(".flver")).data); T = {}
for e in b.entries:
    if e.name.endswith(".tpf"):
        for t in TPF.from_bytes(e.data).textures: T[t.stem.lower()] = t.data
seen = set()
for m in f.get_all_materials() if hasattr(f, "get_all_materials") else {id(x.material): x.material for x in f.meshes}.values():
    s = next((Path(x.path.replace("\\", "/")).stem.lower() for x in m.textures if x.texture_type == "g_Specular"), None); k = (m.mat_def_path if hasattr(m, "mat_def_path") else m.mtd_path, s)
    if k in seen: continue
    seen.add(k); im = np.asarray(Image.open(io.BytesIO(T[s])).convert("RGBA"), float) if s in T else None
    print(m.name, "|", str(k[0]).split("\\")[-1], "|", s, im.shape[:2] if im is not None else "-", [round(v) for v in im.reshape(-1, 4).mean(0)] if im is not None else "not in the pack")
