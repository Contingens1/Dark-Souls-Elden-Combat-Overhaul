"""One stomp = one hit, for the stomps with earth spikes of Gwynfrey (c4720), Devonia (c5800) and Ordovis (c5810).

Cause of the triple damage (measured 2026-12-27: 184 + 184 + 184 within 0.1 s): one stomp is three attacks with full damage each, the foot and
two emitters of spikes. The bullets of one emitter share a hit list (isUseSharedHitList), the two emitters and the foot do not, and close to the
foot all three reach the player. The spikes, their paths, their speed and the moment for a roll are not touched here: the first of these hits puts
a short effect on the player (no physical damage for DURATION), so the other parts of the same stomp hurt no more. Every other attack is unchanged.

  python tools/porty/stomp_once.py --in GameParam.parambnd.dcx --out GameParam.parambnd.dcx       (may run again on its own output)"""
import argparse, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, open_param, read_binder, row_cells, to_memory  # noqa: E402

EFFECT, TEMPLATE, DURATION = 472990, 5274, .3   # template: an on-hit effect of the game (its target settings); the next blow of any combo comes at least 0.9 s after the stomp
HITS = {472003: "foot", 472009: "foot", 472032: "foot", 472033: "spikes", 580012: "foot and spikes", 581180: "foot and spikes"}
CUT, LEFT = ("neutralDamageCutRate", "slashDamageCutRate", "blowDamageCutRate", "thrustDamageCutRate"), 0.0   # 0 = no damage, as in the game's own rows 5034 / 5150
NEUTRAL = {"changeHpRate": 0.0, "changeMpRate": 0.0, "changeStaminaRate": 0.0,   # the template is a poison: 42 % of the health at once (630 of 1500, measured in the lab 2026-12-27)
           "iconId": -1, "conditionHp": -1.0, "motionInterval": 0.0, "stateInfo": 0, "spCategory": 0, "categoryPriority": 0, "replaceSpEffectId": -1, "cycleOccurrenceSpEffectId": -1, "atkOccurrenceSpEffectId": -1,
           "behaviorId": -1, "effectTargetFriend": 0, "effectTargetWhiteGhost": 1, "effectTargetBlackGhost": 1}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--in", dest="src", type=Path, required=True); ap.add_argument("--out", dest="dst", type=Path, required=True)
    a = ap.parse_args(); src, dst = a.src.resolve(), a.dst.resolve(); sf = load_soulsformats(); bnd = read_binder(sf.BND3, str(src))
    fb, pb = open_param(sf, bnd, "Bullet", "BulletParam"); fs, ps = open_param(sf, bnd, "SpEffectParam", "SpEffect"); fa, pa = open_param(sf, bnd, "AtkParam_Npc", "AtkParam"); sp = {int(r.ID): r for r in ps.Rows}; atk = {int(r.ID): r for r in pa.Rows}
    assert set(HITS) <= set(atk), "the ports' attack rows are missing"
    t = row_cells(sp[TEMPLATE]); rates = {k: 1.0 for k, v in t.items() if k.endswith(("Rate", "Correct")) and k not in ("vitalSpotChangeRate", "normalSpotChangeRate", "changeHpRate", "changeMpRate", "changeStaminaRate", "bloodDamageRate", "maxHpChangeRate")}
    plain = {k: 0 for k, v in t.items() if k.startswith(("change", "regist", "poizon", "illness", "blood", "curse")) and "Rate" not in k}
    if EFFECT not in sp:
        n = sf.PARAM.Row(EFFECT, "one stomp = one hit", ps.AppliedParamdef); src_cells = {str(c.Def.InternalName): c.Value for c in sp[TEMPLATE].Cells}
        for c in n.Cells:
            c.Value = src_cells[str(c.Def.InternalName)]
        i = next((k for k, r in enumerate(ps.Rows) if int(r.ID) > EFFECT), len(ps.Rows)); ps.Rows.Insert(i, n); sp[EFFECT] = n
    cells = {str(c.Def.InternalName): c for c in sp[EFFECT].Cells}
    for k, v in {**rates, **plain, **{x: y for x, y in NEUTRAL.items() if x in cells}, "effectEndurance": DURATION, **{k: LEFT for k in CUT}}.items():
        old = cells[k].Value; cells[k].Value = type(old)(v) if not hasattr(old, "GetTypeCode") else v
    for i in HITS:
        c = {str(x.Def.InternalName): x for x in atk[i].Cells}; assert int(c["spEffectId0"].Value) in (0, -1, EFFECT), f"{i} has an effect already"; c["spEffectId0"].Value = EFFECT
    n = 0   # the spikes are bullets, and a bullet puts the effect of its OWN row on the target, not the one of its attack row (Devonia, hit by spikes only: no effect until this was set)
    for r in pb.Rows:
        c = {str(x.Def.InternalName): x for x in r.Cells}
        if int(c["atkId_Bullet"].Value) in HITS: assert int(c["spEffectId0"].Value) in (0, -1, EFFECT), f"bullet {int(r.ID)} has an effect already"; c["spEffectId0"].Value = EFFECT; n += 1
    assert n >= 30, n
    fs.Bytes, fa.Bytes, fb.Bytes = to_memory(ps.Write()), to_memory(pa.Write()), to_memory(pb.Write()); dst.parent.mkdir(parents=True, exist_ok=True); bnd.Write(str(dst))
    r = read_binder(sf.BND3, str(dst)); _, q = open_param(sf, r, "SpEffectParam", "SpEffect"); _, w = open_param(sf, r, "AtkParam_Npc", "AtkParam"); e = row_cells(next(x for x in q.Rows if int(x.ID) == EFFECT))
    assert all(float(e[k]) == LEFT for k in CUT) and all(float(e[k]) == 0 for k in ("changeHpRate", "changeMpRate", "changeStaminaRate")) and abs(float(e["effectEndurance"]) - DURATION) < 1e-4   # (the game itself keeps a few rows out of order)
    assert {int(x.ID) for x in w.Rows if int(row_cells(x)["spEffectId0"]) == EFFECT} == set(HITS); print(f"effect {EFFECT} ({DURATION} s) on {len(HITS)} hits and {n} bullets:", {k: v for k, v in e.items() if v not in ("0", "1", "-1") and not k.startswith("pad")})


if __name__ == "__main__":
    main()
