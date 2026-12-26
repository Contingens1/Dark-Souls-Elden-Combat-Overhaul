"""kontrola.py - dry check of the shipped pack: every bullet chain ends, every referenced bullet, attack row, judge and effect exists. Prints only problems and a summary."""
import ntpath, re, struct, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import step5_apply_c5020_gameparam as g; from step4b_c5020_state_tae import FILE
from sfbridge import load_soulsformats, read_binder, read_file
H = Path(__file__).resolve().parents[1]; sf = load_soulsformats(); P = H / "poc_mod/files/param/GameParam/GameParam.parambnd.dcx"; b = read_binder(sf.BND3, str(P)); F = {ntpath.basename(str(f.Name)).lower(): f for f in b.Files}
def tab(n, d):
    p = read_file(sf.PARAM, F[n.lower() + ".param"].Bytes); p.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(g.DS1_PARAM_DEFS / f"{d}.xml"), False)); return {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in p.Rows}
bul, atk, beh = tab("Bullet", "BulletParam"), tab("AtkParam_Npc", "AtkParam"), tab("BehaviorParam", "BehaviorParam")
sfx = read_binder(sf.BND3, str(H / "poc_mod/files/sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx")); fx = {int(m.group(1)) for f in sfx.Files for m in [re.search(r"f0*(\d+)\.ffx$", str(f.Name))] if m}
bad = []; used = set(); judge = {int(str(v["behaviorJudgeId"])): (int(str(v["refType"])), int(str(v["refId"]))) for v in beh.values() if int(str(v["variationId"])) == g.BEHAVIOR_VAR_ID}
for i, r in sorted(bul.items()):
    if not 502000 <= i < 502100: continue
    a, c = int(str(r["atkId_Bullet"])), int(str(r["HitBulletID"]))
    if a > 0 and a not in atk: bad.append(f"bullet {i}: attack row {a} missing")
    if c > 0 and c not in bul: bad.append(f"bullet {i}: child {c} missing")
    for k in ("sfxId_Bullet", "sfxId_Hit", "sfxId_Flick"):
        v = int(str(r[k]))
        if v >= 200000500 and v < 200000600: used.add(v); v in fx or bad.append(f"bullet {i}: {k} {v} not in the binder")
    seen, n = [], i
    while n in bul and n > 0 and n not in seen: seen.append(n); n = int(str(bul[n]["HitBulletID"]))
    if n in seen: bad.append(f"bullet {i}: endless chain {seen}")
    print(i, "atk", a, "fx", r["sfxId_Bullet"], r["sfxId_Hit"], "->", c, "life", r["life"], "r", r["hitRadius"], r["hitRadiusMax"], "n", r["numShoot"])
tb = read_binder(sf.BND3, str(FILE)); t = read_file(sf.TAE, next(f for f in tb.Files if ntpath.basename(str(f.Name)).lower() == "c5020.tae").Bytes)
for a in t.Animations:
    for ev in a.Events:
        k, raw = int(ev.Type), bytes(ev.GetParameterBytes(False))
        if k == 2 and struct.unpack_from("<iii", raw)[2] not in judge: bad.append(f"clip {int(a.ID)}: bullet judge {struct.unpack_from('<iii', raw)[2]} has no behaviour row")
        if k in (96, 100):
            v = struct.unpack_from("<i", raw)[0]
            if 200000500 <= v < 200000600: used.add(v); v in fx or bad.append(f"clip {int(a.ID)}: effect {v} not in the binder")
print("effects in the binder but unused:", sorted(v for v in fx if 200000500 <= v < 200000600 and v not in used)); print("PROBLEMS:", bad or "none")
