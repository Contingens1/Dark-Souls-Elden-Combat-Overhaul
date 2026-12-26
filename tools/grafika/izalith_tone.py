"""izalith_tone.py OUT_DIR A|B : softer picture for Demon Ruins and Lost Izalith (map group a14). Writes OUT_DIR/param/DrawParam/a14_DrawParam.parambnd.dcx.

Why here: the colour correction of a14 has the highest contrast of the whole game (rows 6, 7, 8, 12, 15: 1.10-1.36, mean of the three channels; median of all named rows
of a10-a18: 1.17), so dark rock turns black and lit rock into noise.
A  every row above the game's median contrast is brought down to it (1.17), nothing else.             Source: the game's own median.
B  contrast 1.05 (the game's lowest tenth) and colour saturation 0.85 of the original.                GUESS for taste, not measured against anything.
The file as a whole replaces the a14 file of a graphics mod: do not use it together with Visual Overhaul or Shader Overhaul."""
import sys
from pathlib import Path
from soulstruct.darksouls1r.params import DrawParamBND
SRC = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\param\DrawParam\a14_DrawParam.parambnd.dcx")
ROWS, CONTRAST, SAT = (6, 7, 8, 12, 15), {"A": 1.17, "B": 1.05}, {"A": 1.0, "B": 0.85}
out, v = Path(sys.argv[1]) / "param/DrawParam" / SRC.name, sys.argv[2]; b = DrawParamBND.from_path(SRC); n = 0
for bank in (b.ToneCorrection_0, b.ToneCorrection_1):
    for i in ROWS:
        r = bank.rows.get(i) if bank else None
        if r is None: continue
        c = [r.ContrastRed, r.ContrastGreen, r.ContrastBlue]; k = min(1.0, CONTRAST[v] / (sum(c) / 3))
        r.ContrastRed, r.ContrastGreen, r.ContrastBlue = (x * k for x in c); r.SaturationCorrection *= SAT[v]; n += 1
        print(i, r.Name, [round(x, 2) for x in c], "->", [round(x * k, 2) for x in c], "saturation", round(r.SaturationCorrection, 2))
out.parent.mkdir(parents=True, exist_ok=True); b.write(out)
# self-check: only these cells differ from the stock file
q, s = DrawParamBND.from_path(out), DrawParamBND.from_path(SRC); bad = []
for t in ("BakedLight", "Fog", "ToneMapping", "ScatteredLight", "PointLights", "EnvLightTex", "DepthOfField", "Shadows", "LensFlares", "LensFlareSources", "ToneCorrection"):
    for k in "01":
        x, y = getattr(q, f"{t}_{k}"), getattr(s, f"{t}_{k}")
        if not y: continue
        assert list(x.rows) == list(y.rows), t
        bad += [(t, i) for i in y.rows if str(x.rows[i]) != str(y.rows[i]) and not (t == "ToneCorrection" and i in ROWS)]
assert n and not bad, bad[:5]
print("rows changed:", n, "| all other tables equal to the stock file ->", out)
