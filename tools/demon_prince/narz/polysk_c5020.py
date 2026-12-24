"""polysk_c5020.py [install] - gloss maps of the Demon Prince for DSR's shader, made with tools/grafika/port_gloss_maps.py (that file is only imported). Writes work/polysk/c5020.chrbnd.dcx; install = copy it into the pack.
Source is always the untouched model work/c5020_przed_polyskiem.chrbnd.dcx (saved on the first run). The *_black / *_lit textures of the port share the gloss, normal and reflectance maps of their base set."""
import re, shutil, sys; from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path[:0] = [str(R / "tools/grafika"), str(R / "tools")]
import port_gloss_maps as P
PACK = H / "poc_mod/files/chr/c5020.chrbnd.dcx"; SRC = H / "work/c5020_przed_polyskiem.chrbnd.dcx"; OUT = H / "work/polysk"
if not SRC.exists(): shutil.copy2(PACK, SRC)
P.chr_path = lambda c, src="auto": SRC
def textures(c, src="auto", _f=P.chr_textures):
    S = _f(c, src); base = {k: v for k, v in S.items()}
    for k, v in base.items():
        m = re.fullmatch(r"(c5020_(?:uv0\d|damage))_([rnm])", k)
        if m:
            for mid in ("_black", "_lit", "_black_lit"): S.setdefault(f"{m[1]}{mid}_{m[2]}", v)
    return S
P.chr_textures = textures; P.CHARS = {"c5020": ("ds3", "c5020", [(r".", dict(ds3="cloth"))])}
P.build("c5020", OUT)
if "install" in sys.argv: shutil.copy2(OUT / "c5020.chrbnd.dcx", PACK); print("installed")
