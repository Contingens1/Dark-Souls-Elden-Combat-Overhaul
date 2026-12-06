"""Quick content check of a chain output dir (default chain_dryrun/files): all three ports present, IDs intact."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import PARAM_TABLES, ensure_soulstruct, load_soulsformats, open_param, read_binder, read_file

out = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parents[1] / "chain_dryrun" / "files").resolve()
sf = load_soulsformats()
b = read_binder(sf.BND3, str(out / "param/GameParam/GameParam.parambnd.dcx"))
want = {"NpcParam": [405000, 580000, 472000], "NpcThinkParam": [405000, 580000, 472000],
        "AtkParam_Npc": [405000, 405014, 580000, 580015, 472000, 472034], "BehaviorParam": [240500100, 240500200, 258000100, 247200100]}
for pn, dn in PARAM_TABLES:
    ids = {int(r.ID) for r in open_param(sf, b, pn, dn)[1].Rows}
    print(("OK  " if all(i in ids for i in want[pn]) else "MISS"), pn, len(ids), want[pn])
ensure_soulstruct()
from soulstruct.containers import Binder
l = Binder.from_path(out / "script/m18_00_00_00.luabnd.dcx")
print("lua", sorted(e.name for e in l.entries if "battle" in e.name and e.name[0] in "458")) 
m = read_file(sf.MSB1, str(out / "map/MapStudio/m18_00_00_00.msb"))
for e in m.Parts.Enemies:
    if str(e.Name).startswith(("c4050", "c5800", "c4720")):
        print("msb", e.Name, int(e.EntityID), round(float(e.Position.X), 1), round(float(e.Position.Z), 1), str(e.CollisionName))
