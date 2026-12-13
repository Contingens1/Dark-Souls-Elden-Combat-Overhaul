r"""Read back a built package and check every link: clip -> TAE -> judge -> bullet / attack -> dummy / effect.

  python mage_verify.py <files dir>
"""
import ntpath
import struct
import sys
from pathlib import Path

import mage_package as mp
import mage_clips as mc
from sfbridge import load_soulsformats, read_binder, read_file
from soulstruct.containers import TPF, Binder
from soulstruct.flver import FLVER
from soulstruct.havok.fromsoft.darksouls1r import AnimationHKX

D = Path(sys.argv[1])
sf = load_soulsformats()
bad = []


def ok(c, msg):
    if not c:
        bad.append(msg)


ani = Binder.from_path(D / "chr/c3910.anibnd.dcx")
ids = [e.entry_id for e in ani.entries]
ok(ids == sorted(ids) and len(ids) == len(set(ids)), "anibnd order")
hkx = {e.name[4:8]: e for e in ani.entries if e.name.lower().startswith("a00_")}
for s in ("0000", "0200", "2000", "2200", "2250", *map(str, mp.ATTACKS)):
    c = AnimationHKX.from_bytes(hkx[s].data).animation_container
    ok(c.hkx_animation.numberOfTransformTracks == 129, f"{s} tracks")
chrb = Binder.from_path(D / "chr/c3910.chrbnd.dcx")
fl = FLVER.from_bytes(next(e.data for e in chrb.entries if e.name.lower().endswith(".flver")))
# bone bounding boxes: same as in the source model (empty ones make the game cull the whole model = invisible boss)
def bounds(raw):
    nd, nm, nb = struct.unpack_from("<3I", raw, 0x14)
    o = 0x80 + nd * 64 + nm * 32
    return [struct.unpack_from("<3f", raw, o + b * 128 + 0x30) + struct.unpack_from("<3f", raw, o + b * 128 + 0x40) for b in range(nb)]


SRC_CHR = Path(r"G:\Projekty\workspace\ds1-elden-port\work\snapshots\firesage_poc_mod_S15_przed_magiem_2026-12-13\chr\c3910.chrbnd.dcx")
raw_new = next(e.data for e in chrb.entries if e.name.lower().endswith(".flver"))
raw_src = next(e.data for e in Binder.from_path(SRC_CHR).entries if e.name.lower().endswith(".flver"))
bn, bs = bounds(raw_new), bounds(raw_src)
empty = lambda B: sum(x[0] > x[3] for x in B)
ok(len(bn) == len(bs) and empty(bn) <= empty(bs), f"FLVER bone bounds: {empty(bn)} empty (source model {empty(bs)})")
tpf = TPF.from_bytes(next(e.data for e in chrb.entries if e.name.lower().endswith(".tpf")))
ok(all(int(t.format) != 38 for t in tpf.textures), "BC7 texture")
dummies = {int(x.reference_id) for x in fl.dummies}
fx = set()
for f in (D / "sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx", mp.DSR_SFX / "FRPG_SfxBnd_m14_01.ffxbnd.dcx"):
    b = read_binder(sf.BND3, str(f))
    es = [int(e.ID) for e in b.Files]
    ok(es == sorted(es) and len(es) == len(set(es)), f"{f.name} order")
    fx |= {int(ntpath.basename(str(e.Name))[1:-4]) for e in b.Files if str(e.Name).endswith(".ffx")}
gp = {ntpath.basename(str(f.Name)).lower(): f for f in read_binder(sf.BND3, str(D / "param/GameParam/GameParam.parambnd.dcx")).Files}


def param(p, d):
    x = read_file(sf.PARAM, gp[p.lower() + ".param"].Bytes)
    x.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(mp.cfg.DS1_PARAM_DEFS / f"{d}.xml"), False))
    rid = [int(r.ID) for r in x.Rows]
    breaks = [(a, b) for a, b in zip(rid, rid[1:]) if a >= b]
    ok(breaks == ([(54013, 1020)] if p == "Bullet" else []), f"{p} order {breaks[:3]}")  # vanilla keeps 1020, 1021 last
    return {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in x.Rows}


A, B, H = param("AtkParam_Npc", "AtkParam"), param("Bullet", "BulletParam"), param("BehaviorParam", "BehaviorParam")
N, T = param("NpcParam", "NpcParam"), param("NpcThinkParam", "NpcThinkParam")
ok(N[391010]["hp"] == mp.BOSS_HP and N[391010]["spEffectID4"] == 7013 and T[391010]["battleGoalID"] == 391000, "boss rows")


def atk(i, why):
    ok(i in A, f"{why}: AtkParam {i} missing")
    for k in range(4):
        for e in (1, 2):
            p = int(A[i][f"hit{k}_DmyPoly{e}"]) if i in A else -1
            ok(p <= 0 or p in dummies, f"{why}: AtkParam {i} dummy {p} missing")


def bullet(i, why, depth=0):
    ok(i in B, f"{why}: Bullet {i} missing")
    if i not in B or depth > 5:
        return []
    b = B[i]
    for f in ("sfxId_Bullet", "sfxId_Hit", "sfxId_Flick"):
        ok(int(b[f]) <= 0 or int(b[f]) in fx, f"{why}: Bullet {i} effect {b[f]} missing")
    if int(b["atkId_Bullet"]) > 0:
        atk(int(b["atkId_Bullet"]), why)
    n = int(b["HitBulletID"])
    return [i] + (bullet(n, why, depth + 1) if n > 0 else [])


tae = read_file(sf.TAE, next(f for f in read_binder(sf.BND3, str(D / "chr/c3910.anibnd.dcx")).Files if str(f.Name).endswith(".tae")).Bytes)
for a in tae.Animations:
    aid = int(a.ID)
    if aid == 0:
        ok(sum(int(e.Type) in (100, 109) for e in a.Events) == 5, "aura events")
    if aid not in mp.ATTACKS:
        continue
    out = []
    ok(f"{aid:04d}" in hkx, f"{aid} clip missing")
    for e in a.Events:
        p, t = bytes(e.GetParameterBytes(False)), int(e.Type)
        if t in (1, 2):
            dmy, _, j = struct.unpack_from("<iii", p)
            r = H.get(mp.JUDGE0 + j)
            ok(r is not None and int(r["refType"]) == t - 1, f"{aid}: judge {j}")
            if t == 2:
                ok(dmy in dummies, f"{aid}: dummy {dmy}")
                out.append((round(float(e.StartTime), 2), "bullet", dmy, bullet(int(r["refId"]), str(aid))))
            else:
                atk(int(r["refId"]), str(aid))
                out.append((round(float(e.StartTime), 2), "hit", int(r["refId"])))
        elif t == 96:
            f, dmy, _ = struct.unpack_from("<iii", p)
            ok(f in fx and dmy in dummies, f"{aid}: glow {f} on {dmy}")
    print(aid, sorted(out)[:4], "..." if len(out) > 4 else "")
ok(not list(D.rglob("*.bak")), "leftover .bak")
print("FAILED:\n  " + "\n  ".join(bad) if bad else "ALL CHECKS PASSED")
sys.exit(bool(bad))
