"""pocisk.py ID... - aiming, range and life fields of Bullet rows in the pack's GameParam (and the DS3 rows of the laser when present)"""
import json, ntpath, sys; from pathlib import Path
H = Path(__file__).resolve().parents[1]; R = H.parents[2]; sys.path[:0] = [str(H / "scripts"), str(R / "tools")]; import step5_apply_c5020_gameparam as gp; from sfbridge import *
sf = load_soulsformats(); b = read_binder(sf.BND3, str(gp.DEFAULT_OUT)); p = read_file(sf.PARAM, next(f for f in b.Files if ntpath.basename(str(f.Name)).lower() == "bullet.param").Bytes); p.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(gp.DS1_PARAM_DEFS / "BulletParam.xml"), False))
K = "life dist shootInterval initVellocity gravityInRange gravityOutRange hormingStopRange homingBeginDist homingAngle shootAngle shootAngleXZ lockShootLimitAng hormingOffsetRange hitRadius hitRadiusMax isPenetrate isPenetrateMap EmittePosType launchConditionType followType".split()
for r in p.Rows:
    if str(int(r.ID)) in sys.argv[1:]: c = {str(x.Def.InternalName): x.Value for x in r.Cells}; print(int(r.ID), r.Name, {k: (round(float(str(c[k])), 3) if str(c[k]).replace(".", "").replace("-", "").isdigit() else str(c[k])) for k in K if k in c})
J = json.loads((R / "gemini/demon_prince_efekty/work/ds3_c5020_bullets.json").read_text(encoding="utf-8")); D = J if isinstance(J, dict) else {str(x.get("ID", x.get("id"))): x for x in J}
for i in ("5020140", "5020141", "5020142"): v = D.get(i) or {}; v = v.get("fields", v) if isinstance(v, dict) else v; print("DS3", i, {k: x for k, x in v.items() if any(t in k.lower() for t in ("lock", "horm", "homing", "angle", "angl", "dist", "life", "vell", "veloc"))} if isinstance(v, dict) else str(v)[:300])
