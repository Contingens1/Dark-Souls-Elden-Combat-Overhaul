"""sfx_mapy.py X Z R [MSB] - effects placed in the map (MSB SFX events) whose region lies within R metres of the point; stock m14_01 by default, or the pack's."""
import sys; from pathlib import Path
R = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(R / "tools")); from sfbridge import load_soulsformats, read_file
x, z, r = map(float, sys.argv[1:4]); sf = load_soulsformats(); F = Path(sys.argv[4]) if len(sys.argv) > 4 else Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\map\MapStudio\m14_01_00_00.msb")
m = read_file(sf.MSB1, str(F.resolve())); reg = {str(q.Name): q for q in m.Regions.Regions}; n = 0
for e in m.Events.SFX:
    q = reg.get(str(e.RegionName)); p = q and q.Position
    if p and ((float(p.X) - x) ** 2 + (float(p.Z) - z) ** 2) ** .5 < r: n += 1; print(int(e.EffectID) if hasattr(e, "EffectID") else e.FFXID, str(e.Name).encode("ascii", "replace").decode()[:40], [round(float(v), 1) for v in (p.X, p.Y, p.Z)], "entity", int(e.EntityID), "start disabled" if getattr(e, "StartDisabled", False) else "")
print(n, "effects of", len(list(m.Events.SFX)))
