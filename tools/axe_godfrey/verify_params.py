"""verify_params.py GAMEPARAM... : the axe stays in the save, so every GameParam variant of a release needs the same rows of it (bosses on or off, either camera).
Stops if a variant lacks a row, holds the lots of the quick test pack or differs from the first file."""
import sys
from pathlib import Path
R = Path(__file__).resolve().parents[2]; sys.path[:0] = [str(Path(__file__).resolve().parent), str(R / "tools/porty"), str(R / "tools")]
from porty_common import load_soulsformats, open_param, read_binder, row_cells
import axe_spec as X


def rows(sf, path):
    b = read_binder(sf.BND3, str(Path(path).resolve())); T = {n: {int(r.ID): row_cells(r) for r in open_param(sf, b, n, d)[1].Rows} for n, d in (("EquipParamWeapon", "EquipParamWeapon"), ("BehaviorParam_PC", "BehaviorParam"), ("AtkParam_Pc", "AtkParam"), ("ItemLotParam", "ItemLotParam"))}
    lo = 100000000 + X.VARIATION * 1000; src = 100000000 + X.VARIATION_TEMPLATE * 1000; has = lambda n, a, b: {i: v for i, v in T[n].items() if a <= i <= b}
    out = {"weapon": has("EquipParamWeapon", X.WEAPON, X.WEAPON), "blows": has("BehaviorParam_PC", lo, lo + 999), "damage": has("AtkParam_Pc", X.VARIATION * 1000, X.VARIATION * 1000 + 999), "reward": has("ItemLotParam", X.LOT, X.LOT + 1)}
    bad = [k for k, v in out.items() if not v]
    if len(out["blows"]) != len(has("BehaviorParam_PC", src, src + 999)): bad.append("blows of the template missing")
    if any(float(out["weapon"].get(X.WEAPON, {}).get(k, "nan")) != float(v) for k, v in X.FIELDS.items()): bad.append("weapon values")
    if any(i in T["ItemLotParam"] for i in (X.LOT + 1, *X.LAB_LOTS)): bad.append("extra item lots")
    if bad: raise SystemExit(f"{path}: axe rows wrong: {bad}")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2: raise SystemExit(__doc__)
    sf = load_soulsformats(); first = None
    for p in sys.argv[1:]:
        r = rows(sf, p); first = first or r
        if r != first: raise SystemExit(f"{p}: axe rows differ from {sys.argv[1]}: {[k for k in r if r[k] != first[k]]}")
        print("OK", p, {k: len(v) for k, v in r.items()})
