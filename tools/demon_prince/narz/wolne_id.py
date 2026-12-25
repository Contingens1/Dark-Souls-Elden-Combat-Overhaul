"""wolne_id.py FIRST COUNT - is this block of entity IDs free in the packed m14_01 MSB and absent from every int of its EMEVD and of the stock one?"""
import struct, sys; from pathlib import Path; H = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(H.parents[2] / "tools")); from sfbridge import load_soulsformats, read_file
sys.path.insert(0, r"C:/DSMod/workspace/toolsy/soulstruct/src"); from soulstruct.dcx import decompress
a, n = int(sys.argv[1]), int(sys.argv[2]); sf = load_soulsformats(); m = read_file(sf.MSB1, str(H / "poc_mod/files/map/MapStudio/m14_01_00_00.msb")); I = {int(p.EntityID): str(p.Name) for g in (m.Parts, m.Regions, m.Events) for p in g.GetEntries()}
print("MSB:", {i: I[i].encode("ascii", "replace") for i in range(a, a + n) if i in I}); E = [H / "poc_mod/files/event/m14_01_00_00.emevd.dcx", Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\event\m14_01_00_00.emevd.dcx"), Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\event\common.emevd.dcx")]
for p in E:
    d = decompress(p.read_bytes())[0]; print(p.parent.parent.name, p.name, [i for i in range(a, a + n) if struct.pack("<i", i) in d])
