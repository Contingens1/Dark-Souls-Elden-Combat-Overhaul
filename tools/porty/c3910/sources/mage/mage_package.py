r"""Firesage mage moveset, step 2: put the clips, TAE, bullets, effects and AI into the m14_01 test package.

  python mage_package.py [--base <files dir>] [--out <files dir>] [--steps chr,ani,gp,sfx,lua]

Always rebuilt from --base (the snapshot taken before this moveset), so it can be run again and again. After the legs
thread changes the skeleton: run mage_clips.py --skeleton <new anibnd> and this script with --base <its files dir>.
"""
import argparse
import json
import logging
import ntpath
import re
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = Path(r"G:\Projekty\workspace\ds1-elden-port")
G = REPO.parent
sys.path[:0] = [str(HERE), str(REPO / "_strata/scripts"), str(REPO / "gemini/c3910_port/scripts"), str(REPO / "tools"),
                str(G / "toolsy/soulstruct/src"), str(G / "toolsy/soulstruct-havok/src")]
import c3910_config as cfg  # noqa: E402
import mage_clips as mc  # noqa: E402
import seal_core  # noqa: E402

logging.getLogger("soulstruct").setLevel(logging.ERROR)
BASE = REPO / "_strata/outputs/mage/base_S15_nogi"     # S15 + skeleton and legs of the legs thread
OUTF = REPO / "gemini/c3910_port/poc_mod/files"
MAP = "m14_01_00_00"
WORK = mc.OUT / "package"
DSR_SFX = cfg.DSR_ROOT / "sfx"

# ---- aimed dummies on the staff: the stock ones look along the shaft (up), so bullets would leave upwards.
# id -> (slot, cast times): forward is set so that at that moment it points to the front (-Z) of the boss
CRYSTAL_X = 3.25
AIM = {14: ("3000", [0.83]), 15: ("3004", [1.40]), 16: ("3003", [2.4, 3.2, 4.0])}

# ---- attacks. Cast / hit moments: ER TAE, corrected to the moment the staff really lands (probe_dmy.py).
# bullets: (start, dummy, judge); glow: (start, end, ffx, dummy); hits: (start, end, judge); cancel = AI may act again
GLOW = 200000309      # fire on the staff and the hand while casting (20087 without its big soft orange ball)
# Nova: the staff lands at 1.27 s. The blast came at 1.97 s and looked unrelated to the blow (player, 2026-12-13); 0.18 s is a guess.
BLAST = 1.45
ATTACKS = {
    3000: dict(bullets=[(0.83, 14, 110)], glow=[(0.10, 0.83, GLOW, 14)], lock=0.70, cancel=2.00, snd=[(0.25, 5, 21200), (0.80, 5, 21199)]),
    3001: dict(bullets=[(1.40, 179, 111)], glow=[(0.35, 1.40, GLOW, 14)], lock=1.20, cancel=2.60, snd=[(0.35, 5, 21200), (1.37, 5, 21202)]),
    3002: dict(bullets=[(1.27, 211, 112), (BLAST, 211, 123), (BLAST, 211, 125)], glow=[(0.35, BLAST, GLOW, 14)], lock=0.90, cancel=3.10, snd=[(0.40, 5, 21200), (1.25, 8, 6100), (1.30, 5, 21202)]),
    3009: dict(bullets=[(1.27, 211, 112), (BLAST, 211, 124), (BLAST, 211, 126)], glow=[(0.35, BLAST, GLOW, 14)], lock=0.90, cancel=3.10, snd=[(0.40, 5, 21200), (1.25, 8, 6100), (1.30, 5, 21202)]),
    3003: dict(bullets=[(round(1.70 + 0.30 * i, 2), 211, 114) for i in range(10)] + [(2.40, 16, 110), (3.20, 16, 110), (4.00, 16, 110)],
               glow=[(0.80, 4.60, GLOW, 14), (1.35, 1.60, 200000308, 16)], lock=4.30, cancel=5.30,   # 308: fire bursts from the raised crystal, the sign of the rain
               snd=[(0.80, 5, 21200), (1.30, 5, 21202)]),
    3004: dict(bullets=[(1.40, 15, 115)], glow=[(0.45, 1.40, GLOW, 14)], lock=1.25, cancel=2.60, snd=[(0.40, 8, 6100), (1.37, 5, 21199)]),
    3005: dict(bullets=[(1.20, 205, 116)], glow=[(0.15, 1.22, GLOW, 81)], lock=0.95, cancel=2.40, snd=[(0.20, 5, 21200), (1.16, 5, 21202)]),
    3006: dict(hits=[(0.75, 0.98, 120)], lock=0.65, cancel=2.20, snd=[(0.72, 9, 156), (0.90, 8, 6100)]),
    3007: dict(hits=[(1.25, 1.43, 122)], bullets=[(1.40, 12, 117)], glow=[(0.50, 1.40, GLOW, 14)], lock=1.15, cancel=3.20,
               snd=[(1.22, 9, 156), (1.40, 8, 6100)]),
    3008: dict(hits=[(0.90, 1.18, 121)], lock=0.80, cancel=2.80, snd=[(0.87, 9, 156), (1.05, 8, 6100)]),
}
SAME_CLIP = {3009: 3002}
# hit reactions: new clip lengths; cancel where Jori has settled (ER super-armour / turn-lock ends, rounded)
REACT = {**{i: (0.67, "2000") for i in (2000, 2001, 2002, 2003)}, **{i: (1.20, "2010") for i in (2010, 2011, 2012, 2013)},
         2020: (4.00, "2020"), 2030: (2.90, "2030"), 2040: (2.55, "2040")}
STEP_ANIMS = {200: 6100, 201: 6100, 202: 6100, 203: 6100, 500: 6100, 602: 6100, 603: 6100, 604: 6100, 605: 6100}

# ---- effects: clones of Quelaag's fire nova (f0015285; its textures are all in CommonEffects), scaled to our radius
# 307: the Firestorm pillar burns for 0.5-0.75 s only, our wave flies (and hurts) for WAVE_LIFE: the fire has to last as long
# 308: Great Combustion (bullet radius 0.8 for the player) made 3x bigger, bullet 391051 is 3x bigger as well
# k: sizes; ks: curves (growing billboards, emitter speeds), which k alone does not touch; kt: time (0.3 = 3.3x faster)
# 305/306: the nova at 1.7x / 1.4x speed; its front moves at a CONSTANT speed (lin) = NOVA_V, the speed of the damage ring.
#          burn: the group holding the dome lasted 0.5 s of its 1 s growth; it must not cut the straight-line growth.
#          The original curve pops to full size in the first third, so nothing is seen spreading.
# 311: the fire carried by every bullet of the ring: short particles (pt), so it is a moving front, not a burning disc
# 309: 20087 is a 1.25 m soft orange ball around a 0.25 m flame; here the ball is small and the flame is the big part
# 310: low flames at the feet, the warning before the nova (it was a fireball, i.e. the same orange ball)
WAVE_LIFE = 0.9
WAVE_HIT = 0.75       # the dying flames at the end of the wave do not hurt
# Nova damage = a ring of bullets flying out of him, like the wave: it hurts only where the front is.
# A medium roll is invulnerable for 0.433 s (TAE a00_710 JT8). Ring thickness 2 * NOVA_R + the player (about 0.8 m) = 2.2 m:
# through the ring it passes in 0.14 s, sideways in 0.22 s; rolling away (check_ring.py) it stays on the player too long.
NOVA_V, NOVA_R = 10.0, 0.7
EMBER_LIFE = 0.70
NOVA_SRC = ("FRPG_SfxBnd_m14_00.ffxbnd.dcx", "f0015285.ffx")
COMMON = "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
FFX = [dict(id=200000305, entry=1375, k=0.60, ks=12.0 / 18.75, kt=0.60, lin=1, burn={0.5: 1.0}, src=NOVA_SRC),
       dict(id=200000306, entry=1376, k=0.80, ks=14.0 / 18.75, kt=0.70, lin=1, burn={0.5: 1.0}, src=NOVA_SRC),
       dict(id=200000307, entry=1377, k=1.0, src=(COMMON, "f0020188.ffx"), burn={0.5: WAVE_LIFE, 0.75: WAVE_LIFE}),
       dict(id=200000308, entry=1378, k=3.0, kr=2.0, src=(COMMON, "f0020281.ffx")),
       dict(id=200000309, entry=1379, k=2.4, tex={"1036": 0.35}, src=(COMMON, "f0020087.ffx")),
       dict(id=200000310, entry=1380, k=0.6, src=(COMMON, "f0020188.ffx"), burn={0.5: EMBER_LIFE, 0.75: EMBER_LIFE}),
       dict(id=200000311, entry=1381, k=0.6, pt=0.45, src=(COMMON, "f0020188.ffx"), burn={0.5: 0.65, 0.75: 0.65})]

ATK0, BUL0, JUDGE0 = 391000, 391000, 239100000
STILL = dict(dist=0, gravityInRange=0, gravityOutRange=0, initVellocity=0, maxVellocity=0, minVellocity=0, homingAngle=0, lockShootLimitAng=0)


def fly(v, **k):
    return dict(initVellocity=v, maxVellocity=v, minVellocity=v, **k)


# AtkParam_Npc id offset -> template, fields. Damage is multiplied by the boss scaling 7013.
ATKS = {
    10: (52800, dict(atkFire=170, atkStam=60, dmgLevel=3)),            # fireball
    11: (52800, dict(atkFire=150, atkStam=60, dmgLevel=3)),            # wave
    12: (52800, dict(atkFire=195, atkStam=120, dmgLevel=7)),           # eruption
    13: (52800, dict(atkFire=130, atkStam=50, dmgLevel=3)),            # rain
    14: (52800, dict(atkFire=100, atkStam=40, dmgLevel=2)),            # back-hop orbs
    15: (52800, dict(atkFire=140, atkStam=90, dmgLevel=7)),            # combustion
    16: (52800, dict(atkFire=80, atkStam=40, dmgLevel=3)),             # slam burst
    17: ("melee", dict(atkPhys=160, atkFire=60, atkStam=70, dmgLevel=3)),   # swing
    18: ("melee", dict(atkPhys=160, atkFire=60, atkStam=70, dmgLevel=3)),   # follow-up
    19: ("melee", dict(atkPhys=200, atkFire=80, atkStam=120, dmgLevel=7)),  # heavy slam
}
# Bullet id offset -> vanilla template, fields
BULLETS = {
    0: (6200, dict(sfxId_Bullet=20187, HitBulletID=391001, atkId_Bullet=0, life=2.5, dist=25, gravityInRange=0, gravityOutRange=9.8,
                   homingAngle=12, lockShootLimitAng=45, hitRadius=0.35, **fly(17))),
    1: (6210, dict(sfxId_Bullet=20287, atkId_Bullet=391010)),
    10: (8010, dict(sfxId_Bullet=200000307, atkId_Bullet=391011, numShoot=5, shootAngle=-32, shootAngleInterval=16, life=WAVE_HIT, dist=12,
                    hitRadius=0.55, hitRadiusMax=0.55, dmgHitRecordLifeTime=1.5, isUseSharedHitList=1, **fly(9))),
    # nova: 20 warning flames; 21 / 23 the picture (no damage) and 24 / 25 the damage ring start together from the TAE
    20: (52805, dict(sfxId_Bullet=200000310, HitBulletID=-1, life=EMBER_LIFE)),
    21: (52806, dict(sfxId_Bullet=200000305, atkId_Bullet=0, hitRadius=0.1, hitRadiusMax=-1, spreadTime=0, **STILL)),
    23: (52806, dict(sfxId_Bullet=200000306, atkId_Bullet=0, hitRadius=0.1, hitRadiusMax=-1, spreadTime=0, **STILL)),
    24: (8010, dict(sfxId_Bullet=200000311, atkId_Bullet=391012, numShoot=20, shootAngle=0, shootAngleInterval=18, life=0.55, dist=12,
                    hitRadius=NOVA_R, hitRadiusMax=NOVA_R, dmgHitRecordLifeTime=1.5, isUseSharedHitList=1, **fly(NOVA_V))),
    25: (8010, dict(sfxId_Bullet=200000311, atkId_Bullet=391012, numShoot=24, shootAngle=0, shootAngleInterval=15, life=0.65, dist=12,
                    hitRadius=NOVA_R, hitRadiusMax=NOVA_R, dmgHitRecordLifeTime=1.5, isUseSharedHitList=1, **fly(NOVA_V))),
    30: (8000, dict(HitBulletID=391031, numShoot=2)),
    31: (8010, dict(sfxId_Bullet=20188, atkId_Bullet=391013)),
    40: (6000, dict(sfxId_Bullet=20185, HitBulletID=391041, atkId_Bullet=0, life=1.6, dist=12, gravityInRange=0, gravityOutRange=9.8,
                    numShoot=3, shootAngle=-18, shootAngleInterval=18, homingAngle=0, lockShootLimitAng=45, **fly(15))),
    41: (6010, dict(sfxId_Bullet=20285, atkId_Bullet=391014)),
    50: (7100, dict(HitBulletID=391051, atkId_Bullet=0, lockShootLimitAng=30, life=0.05, **fly(30))),
    51: (7110, dict(sfxId_Bullet=200000308, atkId_Bullet=391015, hitRadius=1.0, hitRadiusMax=2.0, spreadTime=0.15)),
    60: (6210, dict(sfxId_Bullet=20287, atkId_Bullet=391016, hitRadius=0.5, hitRadiusMax=2.2, spreadTime=0.3)),
}
# judge -> (refType, refId); 0 = attack, 1 = bullet
# Boss HP before the area scaling 7013 (x2.4): 1750 -> 4200, as Ceaseless Discharge in the same area. It was 2270 -> 5448 like the
# Demon Firesage he replaces, but this one keeps his distance and gives fewer openings (player, 2026-12-13).
BOSS_NPC, BOSS_HP = 391010, 1750
JUDGES = {110: (1, 0), 111: (1, 10), 112: (1, 20), 114: (1, 30), 115: (1, 40), 116: (1, 50), 117: (1, 60), 123: (1, 21), 124: (1, 23), 125: (1, 24), 126: (1, 25),
          120: (0, 17), 121: (0, 18), 122: (0, 19)}


def copy_dcx(bnd, path):
    tmp = path.with_suffix(".dcx.tmp")
    path.parent.mkdir(parents=True, exist_ok=True)
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(path)


def bone_table(raw):
    """(offset of the bone table, bone count) of a DSR FLVER."""
    nd, nm, nb = struct.unpack_from("<3I", raw, 0x14)
    return 0x80 + nd * 64 + nm * 32, nb


def keep_bone_bounds(src, dst):
    """soulstruct writes every bone bounding box as empty (+FLT_MAX / -FLT_MAX). The game then culls the whole model:
    it moves and attacks but is invisible (test 1fs, 2026-12-13). Put the source model's boxes back."""
    (a, n), (b, m) = bone_table(src), bone_table(dst)
    assert n == m
    dst = bytearray(dst)
    for i in range(n):
        for o in (0x30, 0x40):  # min, max (Vector3 each)
            dst[b + i * 128 + o:b + i * 128 + o + 12] = src[a + i * 128 + o:a + i * 128 + o + 12]
    return bytes(dst)


# Emblem on the breastplate: its vertices followed three spine bones in different shares, so the ring bent by up to 10 cm. Every
# vertex now takes 80% of one common share; the 20% left of its own keeps it on the (unchanged, still bending) plate. Chosen from 16
# variants in all clips (seal_skin.py + seal_bvh.py): bend median 3.3 -> 0.7 cm, max 9.8 -> 2.7 cm, without sinking into the plate.
SEAL_MESH, SEAL_RIGID, SEAL_SHARE = "firesage_seal_bronze", 0.8, {"Spine": 0.15, "Spine1": 0.75, "Spine2": 0.10}


def stiffen_seal(fl):
    m = next(x for x in fl.meshes if x.material.name == SEAL_MESH)
    a, names = m.vertex_arrays[0].array, [b.name for b in fl.bones]
    w, bi = a["bone_weights"].astype(float), a["bone_indices"]
    gl = np.asarray(m.bone_indices)[bi] if len(m.bone_indices) else bi
    bones = [names.index(n) for n in SEAL_SHARE]
    assert set(np.unique(gl[w > 0])) == set(bones), "emblem bones changed"
    local = [list(m.bone_indices).index(b) for b in bones] if len(m.bone_indices) else bones
    own = np.stack([(w * (gl == b)).sum(1) for b in bones], 1)
    own /= own.sum(1, keepdims=True)
    new = np.zeros_like(a["bone_weights"])
    new[:, :3] = SEAL_RIGID * np.array(list(SEAL_SHARE.values())) + (1 - SEAL_RIGID) * own
    idx = np.zeros_like(bi)
    idx[:, :] = local[0]
    idx[:, :3] = local
    a["bone_weights"], a["bone_indices"] = new, idx


def add_texture(bnd, stem, dds):
    from soulstruct.containers.tpf import TPF, TPFTexture
    ent = next(e for e in bnd.entries if e.name.lower().endswith(".tpf"))
    tpf = TPF.from_bytes(ent.data)
    ref = next(t for t in tpf.textures if t.stem == ("firesage_bronze_n" if dds[84:88] == b"BC5U" else "firesage_bronze_a"))
    assert stem not in {t.stem for t in tpf.textures}
    tpf.textures.append(TPFTexture(stem=stem, format=ref.format, texture_type=ref.texture_type, mipmap_count=ref.mipmap_count,
                                   texture_flags=ref.texture_flags, data=dds))
    ent.data = bytes(tpf)
    back = {t.stem: t.data for t in TPF.from_bytes(ent.data).textures}
    assert back[stem] == dds and len(back) == len(tpf.textures)


def build_chr(base, out):
    from soulstruct.containers import Binder
    from soulstruct.flver import Dummy, FLVER
    import soulstruct.flver.dummy as dm
    Vector3 = dm.Vector3
    from soulstruct.havok.fromsoft.darksouls1r import SkeletonHKX as DSkel
    sk = DSkel.from_binder_entry(next(e for e in Binder.from_path(base / "chr/c3910.anibnd.dcx").entries if e.name.lower() == "skeleton.hkx"))
    d = mc.setup(sk.skeleton)
    h = d["ix"]["L_Hammer"]
    rest, rest_p = d["R"][h][0], d["P"][h]
    bnd = Binder.from_path(base / "chr/c3910.chrbnd.dcx")
    ent = next(e for e in bnd.entries if e.name.lower().endswith(".flver"))
    fl = FLVER.from_bytes(ent.data)
    ref = next(x for x in fl.dummies if int(x.reference_id) == 10)
    fl.dummies = [x for x in fl.dummies if int(x.reference_id) not in AIM]
    n0 = len(fl.dummies)
    rep = {}
    for rid, (slot, times) in AIM.items():
        z = np.load(mc.OUT / f"clips/{slot}.npz")
        _, R = mc.to_model_space(d["par"], z["T"], z["Q"])
        fwd = np.mean([R[h][int(round(t * 30))].inv().apply([0, 0, -1.0]) for t in times], axis=0)
        up = np.mean([R[h][int(round(t * 30))].inv().apply([0, 1.0, 0]) for t in times], axis=0)
        fwd /= np.linalg.norm(fwd)
        up -= fwd * (up @ fwd)
        up /= np.linalg.norm(up)
        worst = max(float(np.degrees(np.arccos(np.clip(-R[h][int(round(t * 30))].apply(fwd)[2], -1, 1)))) for t in times)
        fl.dummies.append(Dummy(
            translate=Vector3(tuple(rest_p + rest.apply([CRYSTAL_X, 0.0, 0.0]))), color=ref.color,
            forward=Vector3(tuple(rest.apply(fwd) * 0.05)), reference_id=rid, parent_bone_index=ref.parent_bone_index,
            upward=Vector3(tuple(rest.apply(up) * 0.02)), attach_bone_index=ref.attach_bone_index, follows_attach_bone=True,
            use_upward_vector=True, unk_x30=0, unk_x34=0))
        rep[rid] = dict(slot=slot, worst_aim_error_deg=round(worst, 1))
    stiffen_seal(fl)
    rep["emblem"] = seal_core.build(fl, SEAL_RIGID, SEAL_SHARE)
    for stem, dds in seal_core.ember_texture(WORK / "ember").items():
        add_texture(bnd, stem, dds)
    before = ent.data
    ent.data = keep_bone_bounds(before, fl.to_bytes() if hasattr(fl, "to_bytes") else bytes(fl))
    rt, old = FLVER.from_bytes(ent.data), FLVER.from_bytes(before)
    assert len(rt.dummies) == n0 + len(AIM) and len(rt.bones) == len(old.bones) and len(rt.meshes) == len(old.meshes) + 2
    made = {seal_core.PLATE, seal_core.EMBER}
    assert rt.meshes[-1].material.name == SEAL_MESH and {m.material.name for m in rt.meshes[-3:-1]} == made
    for a, b in zip([m for m in rt.meshes if m.material.name not in made], old.meshes):
        x, y = a.vertex_arrays[0].array, b.vertex_arrays[0].array
        assert a.material.name == b.material.name and (len(x) == len(y) or a.material.name == seal_core.CHEST)
        x = x[:len(y)]                          # the breastplate only gets new vertices at the end (edge of the cut-out)
        skip = {"bone_weights", "bone_indices"} if a.material.name == SEAL_MESH else set()
        assert all((x[k] == y[k]).all() for k in x.dtype.names if k not in skip), a.material.name
        assert np.allclose(x["bone_weights"].astype(float).sum(1), 1, atol=2e-3) or not skip
    assert not any(int(getattr(b, "usage_flags", 0)) & 1 for b in rt.bones)
    (out / "chr").mkdir(parents=True, exist_ok=True)
    bnd.write(out / "chr/c3910.chrbnd.dcx")
    (out / "chr/c3910.chrbnd.dcx.bak").unlink(missing_ok=True)
    return rep


def contacts(slot):
    """Moments a foot lands: its sole comes down to the floor after having been lifted."""
    z = np.load(mc.OUT / f"clips/{slot}.npz")
    d = build_ani.skel
    P, R = mc.to_model_space(d["par"], z["T"], z["Q"])
    out = []
    for s in "LR":
        y = np.minimum(mc.Retarget.sole(d, P, R, s, 0.08), mc.Retarget.sole(d, P, R, s, -0.24))
        lo, rng = y.min(), y.max() - y.min()
        if rng < 0.03:
            continue
        down = y < lo + 0.25 * rng
        out += [i / 30 for i in range(1, len(y)) if down[i] and not down[i - 1]]
    steps = []
    for t in sorted(out):
        if not steps or t - steps[-1] > 0.25:
            steps.append(t)
    return steps


def build_ani(base, out):
    from soulstruct.containers import Binder, BinderEntry
    from soulstruct.havok.fromsoft.darksouls1r import SkeletonHKX as DSkel
    from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory
    src = Binder.from_path(base / "chr/c3910.anibnd.dcx")
    build_ani.skel = mc.setup(DSkel.from_binder_entry(next(e for e in src.entries if e.name.lower() == "skeleton.hkx")).skeleton)
    clip = {p.stem: p.read_bytes() for p in (mc.OUT / "clips").glob("*.hkx")}
    for s, o in mc.ALIAS.items():
        clip[s] = clip[o]
    for s, o in SAME_CLIP.items():
        clip[str(s)] = clip[str(o)]
    for s, o in mc.LAST_FRAME.items():
        z = np.load(mc.OUT / f"clips/{o}.npz")
        two = dict(T=np.repeat(z["T"][-1:], 2, 0), Q=np.repeat(z["Q"][-1:], 2, 0), rm=np.zeros((2, 4)), dur=1 / 30)
        clip[s] = mc.to_hkx(build_ani.skel["n"], two)[0]
    seen, idle = set(), 0
    for e in src.entries:
        m = re.fullmatch(r"a00_(\d{4})\.hkx", e.name, re.I)
        if m:
            seen.add(m[1])
            e.data = clip.get(m[1], clip["0000"])
            idle += m[1] not in clip
    for s in sorted(set(clip) - seen):
        src.entries.append(BinderEntry(data=clip[s], entry_id=int(s), path=f"N:\\FRPG\\data\\Model\\chr\\c3910\\hkxx64\\a00_{s}.hkx", flags=2))
    src.entries.sort(key=lambda e: e.entry_id)
    ids = [e.entry_id for e in src.entries]
    assert len(ids) == len(set(ids)), "duplicate animation entry id"
    dst = out / "chr/c3910.anibnd.dcx"
    dst.parent.mkdir(parents=True, exist_ok=True)
    src.write(dst)
    Path(str(dst) + ".bak").unlink(missing_ok=True)

    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(dst))
    ent = next(f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == "c3910.tae")
    tae = read_file(sf.TAE, ent.Bytes)
    ev = lambda s, e, t, p: sf.TAE.Event(float(s), float(e), int(t), 0, net_bytes(p), False)
    jt = lambda s, e, n: ev(s, e, 0, struct.pack("<ifi", n, 0.0, -1))
    by = {int(a.ID): a for a in tae.Animations}
    blend = bytes(next(e for e in by[3000].Events if int(e.Type) == 16).GetParameterBytes(False))
    rep = {}
    for aid, a in sorted(ATTACKS.items()):
        if aid not in by:
            by[aid] = sf.TAE.Animation(aid, False, 0, -1, f"a00_{aid:04d}.hkxwin")
            tae.Animations.Add(by[aid])
        x = by[aid].Events
        x.Clear()
        dur = float(np.load(mc.OUT / f"clips/{SAME_CLIP.get(aid, aid)}.npz")["dur"])
        hits, bul = a.get("hits", []), a.get("bullets", [])
        first = min([h[0] for h in hits] + [b[0] for b in bul])
        last = max([h[1] for h in hits] + [b[0] + 0.1 for b in bul])
        assert last < a["cancel"] < dur, (aid, last, a["cancel"], dur)
        x.Add(ev(0, 0.25, 16, blend))
        x.Add(ev(max(0.1, first - 0.35), last + 0.2, 66, struct.pack("<i", 31)))       # super armour around the release
        x.Add(jt(a["lock"], a["cancel"] - 0.1, 7))                                      # stop tracking just before it
        for s, e, j in hits:
            x.Add(ev(s, e, 1, struct.pack("<iii", 0, 0, j)))
        for s, dmy, j in bul:
            x.Add(ev(s, s + 0.1, 2, struct.pack("<iiiBBh", dmy, 0, j, 0, 0, 0)))
        for s, e, fx, dmy in a.get("glow", []):
            x.Add(ev(s, e, 96, struct.pack("<iii", fx, dmy, 1)))
        for s, t, i in a["snd"]:
            x.Add(ev(s, s + 0.1, 128, struct.pack("<ii", t, i)))
        end = dur + 0.5
        x.Add(jt(a["cancel"] - 0.2, end, 23))
        x.Add(jt(a["cancel"] - 0.1, end, 79))
        x.Add(jt(a["cancel"], end, 78))
        x.Add(jt(a["cancel"], end, 86))
        rep[aid] = dict(dur=round(dur, 2), first=first, cancel=a["cancel"], events=int(x.Count))
    for aid, (cancel, slot) in REACT.items():
        if aid not in by:  # the template TAE has no 2003
            continue
        x, dur = by[aid].Events, float(np.load(mc.OUT / f"clips/{slot}.npz")["dur"])
        for e in list(x):
            p = bytes(e.GetParameterBytes(False))
            n = struct.unpack_from("<i", p)[0] if len(p) >= 4 else None
            if int(e.Type) == 0 and n in (23, 78, 79, 86):
                x.Remove(e)
            elif (int(e.Type) == 0 and n in (24, 41)) or (int(e.Type) in (66, 67) and n == 35):
                e.EndTime = float(cancel)
        for n in (23, 79, 78, 86):
            x.Add(jt(cancel, dur + 0.5, n))
    for aid, snd in STEP_ANIMS.items():
        x, t = by[aid].Events, contacts(f"{aid:04d}")
        for e in list(x):
            if int(e.Type) == 128:
                x.Remove(e)
        for s in t:
            x.Add(ev(s, s + 0.03, 128, struct.pack("<ii", 8, snd)))
        rep[f"steps_{aid}"] = [round(s, 2) for s in t]
    order = sorted(tae.Animations, key=lambda a: int(a.ID))
    tae.Animations.Clear()
    for a in order:
        tae.Animations.Add(a)
    ent.Bytes = to_memory(tae.Write())
    copy_dcx(bnd, dst)
    return dict(clips_replaced=len(clip), idle_filled=idle, tae=rep)


def build_gp(base, out):
    import step4_build_c3910_game_data as s4
    from sfbridge import load_soulsformats, read_binder, read_file, to_memory
    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(base / "param/GameParam/GameParam.parambnd.dcx"))
    files = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}
    T = {}
    for p, dn in (("AtkParam_Npc", "AtkParam"), ("Bullet", "BulletParam"), ("BehaviorParam", "BehaviorParam"), ("NpcParam", "NpcParam")):
        f = files[p.lower() + ".param"]
        x = read_file(sf.PARAM, f.Bytes)
        x.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(cfg.DS1_PARAM_DEFS / f"{dn}.xml"), False))
        T[p] = (f, x, {int(r.ID) for r in x.Rows})
    _, atk, atk_ids = T["AtkParam_Npc"]
    assert not {BUL0 + b for b in BULLETS} & T["Bullet"][2], "Bullet id collision"
    assert not {ATK0 + a for a in ATKS} & atk_ids, "AtkParam id collision"
    for o, (tpl, f) in ATKS.items():
        melee = tpl == "melee"
        r = s4._clone_param_row(sf, atk, 391000 if melee else tpl, ATK0 + o, f"c3910_mage_{o}")
        f = dict(f, guardAtkRate=f["atkStam"], atkSuperArmor=f["atkStam"])
        if melee:  # crystal, its full width, the shaft; the old hand spheres gave invisible hits
            f |= dict(hit0_DmyPoly1=10, hit0_DmyPoly2=11, hit0_Radius=0.55, hit1_DmyPoly1=12, hit1_DmyPoly2=13, hit1_Radius=0.40,
                      hit2_DmyPoly1=11, hit2_DmyPoly2=21, hit2_Radius=0.20, hit3_DmyPoly1=-1, hit3_DmyPoly2=-1)
        s4._edit_param_row(r, f)
    for o, (tpl, f) in BULLETS.items():
        s4._edit_param_row(s4._clone_param_row(sf, T["Bullet"][1], tpl, BUL0 + o, f"c3910_mage_{o}"), f)
    s4._edit_param_row(next(r for r in T["NpcParam"][1].Rows if int(r.ID) == BOSS_NPC), dict(hp=BOSS_HP))
    beh = T["BehaviorParam"][1]
    for j, (rt, ref) in JUDGES.items():
        assert JUDGE0 + j not in T["BehaviorParam"][2]
        s4._edit_param_row(s4._clone_param_row(sf, beh, 227900100, JUDGE0 + j, f"c3910_mage_{j}"), dict(
            variationId=cfg.BEHAVIOR_VAR_ID, behaviorJudgeId=j, refType=rt, refId=(BUL0 if rt else ATK0) + ref, category=6))
    for f, x, _ in T.values():
        f.Bytes = to_memory(x.Write())
    copy_dcx(bnd, out / "param/GameParam/GameParam.parambnd.dcx")
    return dict(atk=len(ATKS), bullets=len(BULLETS), judges=len(JUDGES))


def build_sfx(base, out):
    import build_firesage_aura_vfx as aura
    from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory
    sf = load_soulsformats()
    WORK.mkdir(parents=True, exist_ok=True)

    def witchy(p, want):
        want.unlink(missing_ok=True)
        subprocess.run([str(aura.WITCHY_EXE), "--passive", str(p)], check=True, capture_output=True)
        assert want.is_file(), want

    for bn, fn in {s["src"] for s in FFX}:
        b = read_binder(sf.BND3, str(DSR_SFX / bn))
        (WORK / fn).write_bytes(bytes(next(f for f in b.Files if ntpath.basename(str(f.Name)).lower() == fn).Bytes.ToArray()))
        b.Dispose()
        witchy(WORK / fn, WORK / f"{fn}.xml")
    bnd = read_binder(sf.BND3, str(base / "sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"))
    ids = {int(f.ID) for f in bnd.Files}
    rep = {}
    for s in FFX:
        assert s["entry"] not in ids
        name = f"f{s['id']}.ffx"
        tree = ET.parse(str(WORK / s["src"][1]) + ".xml")
        root = tree.getroot()
        root.find("filename").text = name
        root.find("./RootFXNode/EffectID").text = str(s["id"])
        n = m = 0
        for el in root.iter():
            t = el.get(aura.XSI, "")
            for old, new in s.get("burn", {}).items():
                if t == "TickNode" and abs(float(el.get("Tick")) - old) < 1e-4:
                    el.set("Tick", str(new))
                    m += 1
                elif el.tag == "Lifetime" and abs(float(el.text) - old) < 1e-4:
                    el.text = str(new)
                    m += 1
            if "ActionData" in t and "DS1R" not in t:
                for c in el:
                    if c.tag in ("Scale1X", "Scale1Y", "Scale1Z", "ScaleX", "ScaleY", "EmitterRadius", "EmitterSpeed",
                                 "EmitterSizeX", "EmitterSizeY", "EmitterSizeZ", "Gravity") and "RadialBlur" not in t:
                        ct, tex = c.get(aura.XSI, ""), s.get("tex", {}).get(el.findtext("TextureID"))
                        if ct == "Float3Sequence" and "ks" in s:
                            for tk in c.iter("Float3Tick"):
                                tk.set("X", aura._fmt(float(tk.get("X")) * s["ks"]))
                                if "lin" in s:        # Y / Z: normalised tangents as angles, 45 deg = straight line
                                    tk.set("Y", "0.785398")
                                    tk.set("Z", "0.785398")
                            fade = el.find("ColorA/Ticks")
                            if "lin" in s and fade is not None and not fade.get("held"):   # visible until the front stops
                                last = fade[-1]
                                hold = ET.Element("FloatTick", Time=aura._fmt(float(last.get("Time")) * 0.75), Value="0.8")
                                fade.insert(len(fade) - 1, hold)
                                fade.set("held", "1")
                            n += 1
                        elif ct == "RangedFloatSequence" and ("ks" in s or "kr" in s):
                            for tk in c.iter("FloatTick"):
                                tk.set("Value", aura._fmt(float(tk.get("Value")) * s.get("kr", s.get("ks"))))
                            n += 1
                        else:
                            n += bool(aura._scale_field(c, tex or s["k"]))
        if "kt" in s:                      # play the whole effect faster; ticks of one frame and negative (= off) ticks stay
            kt = s["kt"]
            for el in root.iter():
                t = el.get(aura.XSI, "")
                if t == "TickNode" and float(el.get("Tick")) > 0.02:
                    el.set("Tick", aura._fmt(float(el.get("Tick")) * kt))
                elif el.tag in ("Duration", "Lifetime") and el.text and float(el.text) > 0:
                    el.text = aura._fmt(float(el.text) * kt)
                elif el.tag == "EmitterSpeed":
                    aura._scale_field(el, 1 / kt)
                if "Time" in el.attrib:
                    el.set("Time", aura._fmt(float(el.get("Time")) * kt))
        for el in root.iter():
            el.attrib.pop("held", None)
            if "pt" in s:                  # shorter-lived particles, the emitter keeps its own time
                if el.tag == "Duration" and el.text:
                    el.text = aura._fmt(float(el.text) * s["pt"])
                if "Time" in el.attrib:
                    el.set("Time", aura._fmt(float(el.get("Time")) * s["pt"]))
        xml, ffx = WORK / f"{name}.xml", WORK / name
        tree.write(xml, encoding="utf-8", xml_declaration=True)
        witchy(xml, ffx)
        chk = WORK / f"rt_{name}"
        shutil.copy2(ffx, chk)
        witchy(chk, Path(str(chk) + ".xml"))
        assert ET.parse(str(chk) + ".xml").getroot().findtext("./RootFXNode/EffectID") == str(s["id"])
        bnd.Files.Add(sf.BinderFile(sf.Binder.FileFlags.Flag1, s["entry"], f"N:\\FRPG\\data\\Sfx\\OutputData\\Main\\Effect_x64\\{name}",
                                    to_memory(net_bytes(ffx.read_bytes()))))
        assert m or "burn" not in s
        rep[name] = dict(scaled_fields=n, longer=m, bytes=ffx.stat().st_size)
    order = sorted(bnd.Files, key=lambda f: int(f.ID))
    bnd.Files.Clear()
    for f in order:
        bnd.Files.Add(f)
    copy_dcx(bnd, out / "sfx/FRPG_SfxBnd_CommonEffects.ffxbnd.dcx")
    return rep


def build_lua(base, out):
    from soulstruct.base.ai import LuaBND
    from soulstruct.base.ai.lua import compile_lua
    from soulstruct.base.ai.lua_scripts import GoalType, LuaGoalScript
    from soulstruct.base.ai.luagnl import LuaGNL
    from soulstruct.base.ai.luainfo import LuaInfo
    from soulstruct.containers import Binder, BinderEntry
    name = f"{cfg.GOAL_ID}_battle.lua"
    text = (HERE / name).read_text(encoding="ascii")
    assert f"GOAL_FirePrelate{cfg.GOAL_ID}_Battle = {cfg.GOAL_ID}" in text
    code = compile_lua(text, name, x64=True)
    bnd = Binder.from_path(cfg.DSR_SCRIPT / f"{MAP}.luabnd.dcx")
    assert name not in {e.name.lower() for e in bnd.entries}
    bnd.add_entry(BinderEntry(data=code, entry_id=max(e.entry_id for e in bnd.entries if e.entry_id < 1000000) + 1,
                              path=f"N:\\FRPG\\data\\INTERROOT_x64\\script\\ai\\out\\bin\\{name}", flags=2))
    ge, ie = bnd.find_entry_by_id(1000000), bnd.find_entry_by_id(1000001)
    gnl, info = ge.to_binary_file(LuaGNL), ie.to_binary_file(LuaInfo)
    syms = [f"GOAL_FirePrelate{cfg.GOAL_ID}_Battle"] + re.findall(r"^function (\w+)", text, re.M)
    gnl.names += [s for s in syms if s not in gnl.names]
    ge.set_from_binary_file(gnl)
    info.goals.append(LuaGoalScript(goal_id=cfg.GOAL_ID, goal_name=cfg.GOAL_NAME, goal_type=GoalType.Battle))
    ie.set_from_binary_file(info)
    bnd.entries = sorted(bnd.entries, key=lambda e: e.entry_id)
    dst = out / f"script/{MAP}.luabnd.dcx"
    bnd.write(dst)
    Path(str(dst) + ".bak").unlink(missing_ok=True)
    rt = LuaBND.from_path(dst)
    assert rt.get_goal(cfg.GOAL_ID, GoalType.Battle).script_name == name and all(s in rt.get_gnl_names() for s in syms)
    return dict(symbols=len(syms), compiled=len(code))


STEPS = dict(chr=build_chr, ani=build_ani, gp=build_gp, sfx=build_sfx, lua=build_lua)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", type=Path, default=BASE)
    ap.add_argument("--out", type=Path, default=OUTF)
    ap.add_argument("--steps", default=",".join(STEPS))
    a = ap.parse_args()
    assert a.base.resolve() != a.out.resolve(), "--base and --out must differ"
    rep = {}
    for s in a.steps.split(","):
        rep[s] = STEPS[s](a.base, a.out)
        print(s, json.dumps(rep[s]), flush=True)
    WORK.mkdir(parents=True, exist_ok=True)
    (WORK / "package.json").write_text(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
