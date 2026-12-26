"""verify_pack.py [--files DIR] [--base DIR] [--release] [--icon PNG] : checks the axe's files against the files they were built from: only the expected rows / texts / sprite / event were
added, nothing else changed; a second run of every step changes nothing. --release (tools/porty/merge_release.py): no row of the quick test pack may be there."""
import argparse, struct, subprocess, sys, tempfile
from pathlib import Path
R = Path(__file__).resolve().parents[2]; H = Path(__file__).resolve().parent; sys.path[:0] = [str(H), str(R / "tools/porty"), str(R / "tools")]
from porty_common import load_soulsformats, open_param, read_binder, read_file, row_cells
import axe_spec as X
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--files", type=Path, default=R / "dist/mods/topor_proba/files"); ap.add_argument("--base", type=Path, default=R / "dist/mods/bossy_nightreign/files_porty")
ap.add_argument("--release", action="store_true"); ap.add_argument("--icon", type=Path, default=R / "work/topor_godfreya/icon/icon.png"); o = ap.parse_args(); sf = load_soulsformats(); bad = []
def ok(c, t): print("OK  " if c else "FAIL", t); c or bad.append(t)
gp = "param/GameParam/GameParam.parambnd.dcx"; A, B = (read_binder(sf.BND3, str(d / gp)) for d in (o.base, o.files)); diff = {}
raw = lambda b: {str(f.Name).split("\\")[-1]: bytes(f.Bytes.ToArray()) for f in b.Files}
ra, rb = raw(A), raw(B); changed = sorted(k for k in ra if ra[k] != rb[k]); ok(changed == ["AtkParam_Pc.param", "BehaviorParam_PC.param", "EquipParamWeapon.param", "ItemLotParam.param"], f"tables changed: {changed}")
for n, d in (("EquipParamWeapon", "EquipParamWeapon"), ("BehaviorParam_PC", "BehaviorParam"), ("AtkParam_Pc", "AtkParam"), ("ItemLotParam", "ItemLotParam")):
    a, b = ({int(r.ID): r for r in open_param(sf, x, n, d)[1].Rows} for x in (A, B)); new = sorted(set(b) - set(a)); old = [i for i in a if i not in b or row_cells(a[i]) != row_cells(b[i])]; ok(not old, f"{n}: {len(new)} new rows {new[:1]}..{new[-1:]}, no old row touched"); diff[n] = b
lots = {X.LOT, X.LOT + 1, *X.LAB_LOTS} & set(diff["ItemLotParam"]); ok(lots == ({X.LOT} if o.release else {X.LOT, *X.LAB_LOTS}), f"item lots {sorted(lots)}; {X.LOT + 1} stays empty")
L = diff["ItemLotParam"][X.LOT]; ok((int(L["lotItemId01"].Value), int(L["lotItemNum01"].Value), int(L["getItemFlagId"].Value)) == (X.WEAPON, 1, X.FLAG), "the reward lot holds one axe")
blows = [r for r in diff["BehaviorParam_PC"].values() if int(r["variationId"].Value) == X.VARIATION]; ok(len(blows) == 42 and all(int(r["refId"].Value) in diff["AtkParam_Pc"] for r in blows) and all(100000000 + X.VARIATION * 1000 + j in diff["BehaviorParam_PC"] for j in (340, 341, 342)), f"{len(blows)} blows, each with a damage row, jump attacks 340-342 among them")
w = row_cells(diff["EquipParamWeapon"][X.WEAPON]); ok(all(float(w[k]) == float(v) for k, v in X.FIELDS.items()), "weapon row holds the values of axe_spec.py")
langs = sorted(d.name for d in (o.files / "msg").iterdir()); ok(len(langs) == 13, f"{len(langs)} languages")
for l in langs:
    T = {int(f.ID): {int(e.ID): str(e.Text) for e in read_file(sf.FMG, f.Bytes).Entries} for f in read_binder(sf.BND3, str(o.files / f"msg/{l}/item.msgbnd.dcx")).Files}; S = {int(f.ID): {int(e.ID): str(e.Text) for e in read_file(sf.FMG, f.Bytes).Entries} for f in read_binder(sf.BND3, str(o.base / f"msg/{l}/item.msgbnd.dcx")).Files}
    ok(all(all(T[i].get(k) == v for k, v in S[i].items()) for i in S), f"{l}: every old text unchanged")
    k = 1 if l == "POLISH" else 0; ok(all(T[i][X.WEAPON + n] == X.NAME[k] + (f"+{n}" if n else "") for i in X.NAME_FMGS for n in range(6)) and all(T[i][X.WEAPON].endswith(X.LORE[k]) for i in X.DESC_FMGS) and all(T[i][X.WEAPON] for i in X.SUMMARY_FMGS), f"{l}: {T[11][X.WEAPON + 5]} | {T[21][X.WEAPON]}")
EV = [{int(e.ID): [(int(i.Bank), int(i.ID), bytes(i.ArgData)) for i in e.Instructions] for e in read_file(sf.EMEVD, str(d / "event/m15_01_00_00.emevd.dcx")).Events} for d in (o.base, o.files)]; ok([k for k in EV[0] | EV[1] if EV[0].get(k) != EV[1].get(k)] == [11510880], "m15_01: only Godfrey's event changed")
model = o.files / f"parts/wp_a_{X.MODEL:04d}.partsbnd.dcx"; ok(model.is_file() and any(str(f.Name).lower().endswith(f"wp_a_{X.MODEL:04d}.flver") for f in read_binder(sf.BND3, str(model)).Files), "the model file is there")
ev = next(e for e in read_file(sf.EMEVD, str(o.files / "event/m15_01_00_00.emevd.dcx")).Events if int(e.ID) == 11510880); aw = [struct.unpack("<i", bytes(i.ArgData))[0] for i in ev.Instructions if (int(i.Bank), int(i.ID)) == (2003, 4)]; ok(aw == [X.LOT, X.LOT], f"Godfrey's event awards lot {aw} (already dead / after the kill)")
def again(s, rel, *x):
    with tempfile.TemporaryDirectory() as t:
        q = subprocess.run([sys.executable, "-B", str(H / "apply_axe.py"), s, "--in", str(o.files / rel), "--out", str(Path(t) / "x.dcx"), *map(str, x)], capture_output=True, text=True); return s, q.returncode, (q.stderr or "")[-300:]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(5) as ex:
    for s, rc, e in ex.map(lambda j: again(*j), [("gameparam", gp, *([] if o.release else ["--lab"])), ("msg", "msg/POLISH/item.msgbnd.dcx", "--lang", "POLISH"), ("atlas", "menu/menu_0.tpf.dcx", "--icon", o.icon), ("menu", "menu/menu.drb.dcx"), ("event", "event/m15_01_00_00.emevd.dcx")]): ok(rc == 0, f"second run of {s} accepted {e}")
sys.exit(f"{len(bad)} FAILED" if bad else print("all checks passed"))
