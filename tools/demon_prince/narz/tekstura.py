"""tekstura.py ID ... - size of a CommonEffects texture and its mean brightness along both axes (which way a band runs)."""
import io, ntpath, sys; from pathlib import Path; from PIL import Image; sys.path.insert(0, str(Path(__file__).parent)); import pakuj; sys.path.insert(0, str(pakuj.R / "tools")); from sfbridge import load_soulsformats, read_binder, read_file
src = str(pakuj.SHIP.resolve()); sf = load_soulsformats(); b = read_binder(sf.BND3, src); names = {ntpath.basename(str(f.Name)).lower(): f for f in b.Files}
for i in sys.argv[1:]:
    t = read_file(sf.TPF, names[f"s{int(i):05d}.tpf"].Bytes); im = Image.open(io.BytesIO(bytes(t.Textures[0].Bytes.ToArray()))).convert("RGBA"); r = im.convert("RGB").convert("L"); a = im.getchannel("A")
    print(i, im.size, "along X", [round(v) for v in list(r.resize((9, 1), Image.BOX).getdata())], "along Y", [round(v) for v in list(r.resize((1, 9), Image.BOX).getdata())], "alpha X", list(a.resize((9, 1), Image.BOX).getdata()), "alpha Y", list(a.resize((1, 9), Image.BOX).getdata()))
