"""Step 9: Full offline verification + ragdoll live-pose proof + GPU skinning + Stage 3 VFX/Bullet/Collision/AI assertions + 7-way idempotency gate for Demon Prince (c5020)."""
from __future__ import annotations

import contextlib
import hashlib
import io
import json
import math
import ntpath
import shutil
import struct
import subprocess
import sys
import tomllib
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True

ROOT = Path(r"G:\Projekty\workspace\ds1-elden-port")
TOOLSY = Path(r"G:\Projekty\workspace\toolsy")
PORT_ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = PORT_ROOT / "work"
POC_DIR = PORT_ROOT / "poc_mod"
FILES_DIR = POC_DIR / "files"
DS3_CHR = ROOT / "work" / "ds3" / "chr"
DS1_PARAM_DEFS = TOOLSY / "Smithbox_2_2_6_2026_09_20_b" / "Assets" / "PARAM" / "DS1R" / "Defs"

for p in (
    ROOT / "tools",
    PORT_ROOT / "scripts",
    TOOLSY / "soulstruct" / "src",
    TOOLSY / "soulstruct-havok" / "src",
):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import ds3_havok_fix  # noqa: E402
ds3_havok_fix.apply()


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _q2m(q) -> np.ndarray:
    x, y, z, w = [float(v) for v in q]
    n = math.sqrt(x * x + y * y + z * z + w * w)
    x, y, z, w = x / n, y / n, z / n, w / n
    return np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ], dtype=np.float64)


def _make4(t: np.ndarray, R: np.ndarray) -> np.ndarray:
    M = np.eye(4, dtype=np.float64)
    M[:3, :3] = R
    M[:3, 3] = t
    return M


def _flver_world_mats(fl) -> list[np.ndarray]:
    from soulstruct.utilities.maths import Matrix3

    n = len(fl.bones)
    out: list[np.ndarray | None] = [None] * n

    def get(i: int) -> np.ndarray:
        if out[i] is not None:
            return out[i]
        b = fl.bones[i]
        M = _make4(
            np.array(tuple(b.translate), dtype=np.float64),
            np.array(Matrix3.from_euler_angles_rad(b.rotate, order="xzy").data, dtype=np.float64),
        )
        if b.parent_bone_index >= 0:
            M = get(int(b.parent_bone_index)) @ M
        out[i] = M
        return M

    for i in range(n):
        get(i)
    return out  # type: ignore[return-value]


def verify_ragdoll_live_idle(rag_hkx, dsr_sk, dsr_idle_anim, hit_radius: float) -> dict:
    from boss_anim_port import frames_to_arrays, ref_arrays

    hka = dsr_sk.skeleton.skeleton
    snames = [b.name for b in hka.bones]
    parents = list(hka.parentIndices)
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        ec = dsr_idle_anim.animation_container
        ei = ec.to_interleaved_container() if ec.is_spline else ec
        T, Q = frames_to_arrays(ei.interleaved_data, list(ec.hkx_binding.transformTrackToBoneIndices), len(snames), ref_arrays(dsr_sk.skeleton))

    anim_w: list[np.ndarray | None] = [None] * len(snames)
    def get_aw(i: int) -> np.ndarray:
        if anim_w[i] is None:
            M = _make4(T[0, i], _q2m(Q[0, i]))
            if parents[i] >= 0:
                M = get_aw(parents[i]) @ M
            anim_w[i] = M
        return anim_w[i]
    for i in range(len(snames)):
        get_aw(i)

    rag_inst = next(v.variant for v in rag_hkx.root.namedVariants if v.className == "hkaRagdollInstance")
    m_m2r = next(
        v.variant.mapping for v in rag_hkx.root.namedVariants
        if v.className == "hkaSkeletonMapper" and v.variant.mapping.skeletonA.name == "Master"
    )
    assert len(rag_inst.rigidBodies) == 18
    assert len(m_m2r.simpleMappings) == 18

    max_origin_err = 0.0
    min_radius = 99.0
    outside_hit_radius = 0
    mapped_bones = []
    xs, ys, zs = [], [], []
    for sm in m_m2r.simpleMappings:
        ai, bi = int(sm.boneA), int(sm.boneB)
        aname = snames[ai]
        mapped_bones.append(aname)
        afb = sm.aFromBTransform.to_trs_transform()
        afb_t_norm = math.sqrt(sum(float(afb.translation[k]) ** 2 for k in range(3)))
        assert afb_t_norm < 1e-3, f"Ragdoll {aname}: aFromB.t too large ({afb_t_norm:.4f}m)"

        M_afb = _make4(np.array([float(afb.translation[k]) for k in range(3)]), _q2m(afb.rotation))
        M_rag = anim_w[ai] @ M_afb
        origin_err = float(np.linalg.norm(M_rag[:3, 3] - anim_w[ai][:3, 3]))
        max_origin_err = max(max_origin_err, origin_err)

        rb = rag_inst.rigidBodies[bi]
        sh = rb.collidable.shape
        r = float(sh.radius)
        min_radius = min(min_radius, r)
        assert r >= 0.40, f"Ragdoll {aname}: capsule radius too small ({r:.3f}m)"
        assert float(rb.motion.motionState.objectRadius) >= r, f"Ragdoll {aname}: objectRadius < capsule radius"

        va = np.array([float(sh.vertexA[0]), float(sh.vertexA[1]), float(sh.vertexA[2]), 1.0])
        vb = np.array([float(sh.vertexB[0]), float(sh.vertexB[1]), float(sh.vertexB[2]), 1.0])
        wa = (M_rag @ va)[:3]
        wb = (M_rag @ vb)[:3]
        for pt in (wa, wb):
            xs.append(float(pt[0])); ys.append(float(pt[1])); zs.append(float(pt[2]))
        max_xz = max(math.hypot(float(wa[0]), float(wa[2])) + r, math.hypot(float(wb[0]), float(wb[2])) + r)
        if max_xz > hit_radius + 0.30:
            outside_hit_radius += 1

    assert max_origin_err < 0.01, f"Ragdoll idle origin error too high: {max_origin_err:.4f}m"
    # 14 was set for the old 1.15 m radius. With the DS3 radius limbs, head and tail must still stick out to be hit.
    assert outside_hit_radius >= 10, f"Too few ragdoll capsules protrude outside hitRadius={hit_radius}: {outside_hit_radius}/18"
    for req_bone in ("Pelvis", "Spine", "Spine2", "Head", "L_Thigh", "R_Thigh", "L_Hand", "R_Hand"):
        assert req_bone in mapped_bones, f"Key hittable bone {req_bone} missing from ragdoll mapping!"

    return {
        "bodies": len(rag_inst.rigidBodies),
        "min_capsule_radius_m": round(min_radius, 3),
        "max_idle_origin_err_m": round(max_origin_err, 6),
        "bodies_outside_hit_radius": outside_hit_radius,
        "idle_world_span_x": [round(min(xs), 2), round(max(xs), 2)],
        "idle_world_span_y": [round(min(ys), 2), round(max(ys), 2)],
        "idle_world_span_z": [round(min(zs), 2), round(max(zs), 2)],
    }


def verify_idle_skinning(dsr_fl, dsr_sk, dsr_idle_anim) -> dict:
    from boss_anim_port import frames_to_arrays, ref_arrays
    from soulstruct.containers import Binder
    from soulstruct.flver import FLVER
    from soulstruct.havok.fromsoft.darksouls3 import AnimationHKX as DS3Anim, SkeletonHKX as DS3Skel

    ds3_chr = Binder.from_path(DS3_CHR / "c5020.chrbnd.dcx")
    ds3_fl = FLVER.from_bytes(next(e for e in ds3_chr.entries if e.name.lower().endswith(".flver")).data)
    ds3_ani = Binder.from_path(DS3_CHR / "c5020.anibnd.dcx")
    ds3_sk = DS3Skel.from_bytes(next(e for e in ds3_ani.entries if "skeleton.hkx" in e.name.lower()).data)
    ds3_idle_e = next(e for e in ds3_ani.entries if e.name.lower().endswith("a000_000020.hkx"))
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        ds3_idle = DS3Anim.from_bytes(ds3_idle_e.data)

    def eval_skinned_bbox(fl, sk, anim, mask_prefix: str) -> tuple[np.ndarray, np.ndarray]:
        hka = sk.skeleton.skeleton
        snames = [b.name for b in hka.bones]
        sidx = {n: i for i, n in enumerate(snames)}
        parents = list(hka.parentIndices)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            ec = anim.animation_container
            ei = ec.to_interleaved_container() if ec.is_spline else ec
            T, Q = frames_to_arrays(ei.interleaved_data, list(ec.hkx_binding.transformTrackToBoneIndices), len(snames), ref_arrays(sk.skeleton))
        anim_w: list[np.ndarray | None] = [None] * len(snames)
        def get_aw(i: int) -> np.ndarray:
            if anim_w[i] is not None:
                return anim_w[i]
            M = _make4(T[0, i], _q2m(Q[0, i]))
            if parents[i] >= 0:
                M = get_aw(parents[i]) @ M
            anim_w[i] = M
            return M
        for i in range(len(snames)):
            get_aw(i)
        fl_w = _flver_world_mats(fl)
        inv_fl_w = [np.linalg.inv(M) for M in fl_w]

        pts_all = []
        for m in fl.meshes:
            if not m.material.name.startswith(mask_prefix):
                continue
            arr = m.vertex_arrays[0].array
            pos, bi, bw = arr["position"], arr["bone_indices"], arr["bone_weights"]
            pts = np.zeros_like(pos, dtype=np.float64)
            for k in range(4):
                w = bw[:, k:k + 1]
                for u in np.unique(bi[:, k]):
                    mask = (bi[:, k] == u) & (bw[:, k] > 1e-4)
                    if not np.any(mask):
                        continue
                    fbi = int(m.bone_indices[int(u)]) if (m.bone_indices is not None and len(m.bone_indices)) else int(u)
                    si = sidx[fl.bones[fbi].name]
                    S = anim_w[si] @ inv_fl_w[fbi]
                    v = pos[mask]
                    pts[mask] += w[mask] * (v @ S[:3, :3].T + S[:3, 3])
            pts_all.append(pts)
        cat = np.concatenate(pts_all, axis=0)
        return cat.min(axis=0), cat.max(axis=0)

    report = {}
    for mp in ("#00#", "#02#", "#01#"):
        mn_ds3, mx_ds3 = eval_skinned_bbox(ds3_fl, ds3_sk, ds3_idle, mp)
        mn_dsr, mx_dsr = eval_skinned_bbox(dsr_fl, dsr_sk, dsr_idle_anim, mp)
        err = float(max(np.abs(mn_dsr - mn_ds3).max(), np.abs(mx_dsr - mx_ds3).max()))
        assert err < 0.10, f"Skinned idle bbox mismatch on {mp}: err={err:.4f}m"
        report[mp] = {
            "dsr_min": [round(float(x), 3) for x in mn_dsr],
            "dsr_max": [round(float(x), 3) for x in mx_dsr],
            "max_err_vs_ds3_m": round(err, 5),
        }
    return report


def main() -> int:
    from sfbridge import load_soulsformats, read_binder, read_file
    from soulstruct.base.ai import LuaBND
    import re
    from soulstruct.base.ai.lua_scripts import GoalType
    from soulstruct.containers import Binder, TPF
    from soulstruct.darksouls1r.events import EMEVD as DSREMEVD
    from soulstruct.darksouls1r.maps import MSB
    from soulstruct.dcx import decompress
    from soulstruct.flver import Dummy, FLVER, FLVERBone
    from soulstruct.flver.material import Material
    from soulstruct.havok.core import HKX
    from soulstruct.havok.fromsoft.darksouls1r import (
        AnimationHKX as DSRAnim,
        MapCollisionModel,
        SkeletonHKX as DSRSkel,
    )
    if (WORK_DIR/"phase1_inputs/step4_build_c5020_tae.py").is_file():
        sys.path.insert(0,str(WORK_DIR/"phase1_inputs"))
    from step4_build_c5020_tae import DEATH_ANIMS, KINDLED_AURA_FFX_ID, KINDLED_AURA_SLOT, STAGE2_ATTACK_SPECS
    from step5_apply_c5020_gameparam import (
        BOSS_NAME_ID,
        LAVA_ENEMY_SPEFFECT_ID,
        LAVA_PIERCE_TICK_ID,
        LEGACY_STAGE2_SPEFFECT_ID,
        STAGE2_ATK_SPECS,
        STAGE3_BULLET_ATK_SPECS,
        STAGE3_BULLET_SPECS,
        _beh_id,
        apply_gameparam,
    )
    from step6_apply_c5020_luabnd import apply_luabnd, read_source
    from step7_apply_c5020_msb import (
        ARENA_REGION_EID,
        ARENA_REGION_NAME,
        COOLED_COL_EID,
        COOLED_COL_NAME,
        REMOVED_TAURUS_NAMES,
        WALL_COL_EID,
        WALL_COL_NAME,
        apply_msb,
    )
    from step7b_apply_c5020_collisions import WALL_LINES, WALL_Y_BOTTOM, WALL_Y_TOP, apply_collisions
    from step8_apply_c5020_emevd import (
        ABYSS_WALL_COL,
        COOLED_BASIN_COL,
        ENCOUNTER_EVENT,
        LAVA_DRAINED_FLAG,
        LAVA_IMMUNITY_EVENT,
        TAURUS_ENTITIES,
        VANILLA_BASIN_COL,
        apply_emevd,
    )
    from step8b_apply_c5020_fmg import names, NPC_NAME_FMG_IDS, apply_fmg_single
    from step8c_apply_c5020_vfx import FFX_SPECS, apply_vfx_binder

    sf = load_soulsformats()
    checks: dict = {}

    # 1. Hygiene, ME2 config & debug_launch.py --dry-run
    cfg_path = POC_DIR / "config_c5020_poc.toml"
    cfg = tomllib.loads(cfg_path.read_text(encoding="utf-8"))
    ext_dlls = cfg.get("modengine", {}).get("external_dlls", [])
    assert len(ext_dlls) == 1 and Path(ext_dlls[0]).is_file(), f"Invalid external_dlls: {ext_dlls}"
    for m in cfg["extension"]["mod_loader"]["mods"]:
        mp = Path(m["path"]) if Path(m["path"]).is_absolute() else (POC_DIR / m["path"])
        assert mp.is_dir(), f"Missing mod folder: {mp}"

    stale_chr = [p.name for p in (FILES_DIR / "chr").glob("*") if not p.name.startswith("c5020.")]
    assert not stale_chr, f"Unexpected non-c5020 files in poc_mod/files/chr: {stale_chr}"
    junk = [str(p) for p in FILES_DIR.rglob("*") if p.suffix.lower() in (".bak", ".tmp", ".log")]
    assert not junk, f"Junk files found in poc_mod/files: {junk}"

    dry = subprocess.run(
        [sys.executable, "-B", str(ROOT / "tools" / "debug_launch.py"), str(cfg_path), "--dry-run"],
        capture_output=True, text=True,
    )
    assert dry.returncode == 0, f"debug_launch --dry-run failed:\n{dry.stdout}\n{dry.stderr}"
    checks["hygiene"] = {"status": "PASS", "debug_launch_dry_run": "PASS"}

    # 2. CHRBND (FLVER + TPF + Refitted Ragdoll + 238-bone hkxpwv)
    chr_path = FILES_DIR / "chr" / "c5020.chrbnd.dcx"
    chrbnd = Binder.from_path(chr_path)
    tpf_e = next(e for e in chrbnd.entries if e.name.lower().endswith(".tpf"))
    fl_e = next(e for e in chrbnd.entries if e.name.lower().endswith(".flver"))
    rag_e = next(e for e in chrbnd.entries if e.name.lower().endswith(".hkx"))
    pwv_e = next(e for e in chrbnd.entries if e.name.lower().endswith(".hkxpwv"))

    tpf = TPF.from_bytes(tpf_e.data)
    tpf_stems = {t.stem.lower() for t in tpf.textures}
    fl_bytes = bytes(fl_e.data)
    fl = FLVER.from_bytes(fl_bytes)
    assert int(fl.version) == 131084 and len(fl.bones) == 239 and len(fl.meshes) == 75
    max_pal = max(len(m.bone_indices) for m in fl.meshes if m.bone_indices is not None)
    assert max_pal <= 38

    allowed_masks = {"#00#", "#01#", "#02#", "#03#", "#09#", "#10#", "#11#", "#12#"}
    assert {m.material.name[:4] for m in fl.meshes} == allowed_masks

    missing_tex = [
        (m.material.name, tex.texture_type, Path(tex.path).stem.lower())
        for m in fl.meshes for tex in m.material.textures
        if tex.path and Path(tex.path).stem.lower() not in tpf_stems
    ]
    assert not missing_tex, f"Missing textures in TPF: {missing_tex}"

    dmy_c, mat_c, bone_c = struct.unpack_from("<III", fl_bytes, 20)
    bsz = FLVERBone.STRUCT.get_size()
    bones_off = 128 + dmy_c * Dummy.STRUCT.get_size() + mat_c * Material.STRUCT2.get_size()
    finite_aabbs = sum(
        1 for i in range(bone_c)
        if abs(struct.unpack_from("<3f", fl_bytes, bones_off + i * bsz + 48)[0]) < 1e30
    )
    used_bones = {int(bi) for m in fl.meshes if m.bone_indices is not None for bi in m.bone_indices if int(bi) >= 0}
    assert finite_aabbs >= len(used_bones)

    raw_u1_bones = [
        i for i in range(bone_c)
        if (struct.unpack_from("<I", fl_bytes, bones_off + i * bsz + 0x3C)[0] & 1) != 0
    ]
    assert not raw_u1_bones
    svar1 = bone_c - len(raw_u1_bones)
    assert svar1 == 239

    rag_hkx = HKX.from_bytes(rag_e.data)
    assert any(v.className == "hkaRagdollInstance" for v in rag_hkx.root.namedVariants)
    pwv_ver, _, pwv_rb, pwv_anim, pwv_rag = struct.unpack_from("<IHHHH", pwv_e.data, 0)
    assert pwv_ver == 1 and pwv_rb == 18 and pwv_anim == 238 and pwv_rag == 18
    assert len(pwv_e.data) == 32 + 18 * 4 + 238 * 8 + 18 * 8

    # Collect valid FLVER DummyPoly ref IDs for TAE & AtkParam cross-checking
    dmy_bones: dict[int, set[str]] = {}
    for d in fl.dummies:
        bn = fl.bones[d.attach_bone_index].name if 0 <= d.attach_bone_index < len(fl.bones) else ""
        dmy_bones.setdefault(int(d.reference_id), set()).add(bn)

    # 3. CommonEffects VFX Binder (f200000500..506.ffx)
    sfx_path = FILES_DIR / "sfx" / "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
    assert sfx_path.is_file(), f"Missing {sfx_path}"
    sfx_bnd = read_binder(sf.BND3, str(sfx_path))
    sfx_ids = [int(f.ID) for f in sfx_bnd.Files]
    assert sfx_ids == sorted(sfx_ids), "CommonEffects BND3 not sorted by ID!"
    sfx_by_id = {int(f.ID): f for f in sfx_bnd.Files}
    common_ffx_ids: set[int] = set()
    for f in sfx_bnd.Files:
        bn = ntpath.basename(str(f.Name)).lower()
        if bn.startswith("f") and bn.endswith(".ffx") and bn[1:-4].isdigit():
            common_ffx_ids.add(int(bn[1:-4]))
    for spec in FFX_SPECS:
        bid = int(spec["entry_id"])
        fid = int(spec["id"])
        fn = f"f{fid:08d}.ffx"
        assert bid in sfx_by_id, f"Missing CommonEffects entry {bid} ({fn})"
        assert ntpath.basename(str(sfx_by_id[bid].Name)).lower() == fn
        assert bytes(sfx_by_id[bid].Bytes.ToArray())[:4] == b"FXR\x00"
        assert fid in common_ffx_ids
    sfx_total_entries = int(sfx_bnd.Files.Count)
    sfx_bnd.Dispose()

    # 4. ANIBND (Skeleton + all clips + sorted BND3 + ragdoll + GPU skinning + Stage 3 TAE VFX/Bullets)
    ani_path = FILES_DIR / "chr" / "c5020.anibnd.dcx"
    anibnd = Binder.from_path(ani_path)
    bnd_ids = [int(e.entry_id) for e in anibnd.entries]
    assert bnd_ids == sorted(bnd_ids)
    sk_e = next(e for e in anibnd.entries if "skeleton.hkx" in e.name.lower())
    sk = DSRSkel.from_bytes(sk_e.data)
    assert len(sk.skeleton.bones) == 238

    fl_by_name = {b.name: b for b in fl.bones}
    hka_s = sk.skeleton.skeleton
    for i, sb in enumerate(hka_s.bones):
        assert sb.name in fl_by_name
        fb = fl_by_name[sb.name]
        p_sk = hka_s.bones[hka_s.parentIndices[i]].name if hka_s.parentIndices[i] >= 0 else None
        p_fl = fl.bones[fb.parent_bone_index].name if fb.parent_bone_index >= 0 else None
        assert p_sk == p_fl

    req_clips = (
        "0000", "0200", "0201", "0202", "0203", "0500",
        "0602", "0603", "0604", "0605", "0701", "0702", "0703", "1500", "1510",
        "2000", "2001", "2002", "2020", "2050", "2080", "2200", "2250",
        "2300", "2330", "2360", "2400", "2430",
        *[f"{aid:04d}" for aid in range(3000, 3030)],
        *[f"{aid:04d}" for aid in range(4000, 4009)],
        "4012", "4013", "4014", "4015",
    )
    clip_bytes = {}
    idle_anim = None
    for suf in req_clips:
        ae = next(e for e in anibnd.entries if e.name.lower().endswith(f"a00_{suf}.hkx"))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            an = DSRAnim.from_bytes(ae.data)
        assert int(an.animation_container.hkx_animation.numberOfTransformTracks) == 238
        clip_bytes[suf] = bytes(ae.data)
        if suf == "0000":
            idle_anim = an
    for suf in req_clips:
        if suf != "0000":
            assert clip_bytes[suf] != clip_bytes["0000"]

    ragdoll_live_rep = verify_ragdoll_live_idle(rag_hkx, sk, idle_anim, hit_radius=2.50)
    skinning_rep = verify_idle_skinning(fl, sk, idle_anim)

    checks["chrbnd"] = {
        "status": "PASS",
        "bytes": chr_path.stat().st_size,
        "sha256": sha256_file(chr_path),
        "tpf_textures": len(tpf.textures),
        "flver_bones": len(fl.bones),
        "flver_submeshes": len(fl.meshes),
        "usage_flags_bit0_count": len(raw_u1_bones),
        "dsr_svar1": svar1,
        "max_bone_palette": max_pal,
        "finite_bone_aabbs": finite_aabbs,
        "dummies": len(fl.dummies),
        "hkxpwv_bytes": len(pwv_e.data),
        "hkxpwv_anim_bones": pwv_anim,
        "ragdoll_live_idle": ragdoll_live_rep,
    }

    tae_sf_bnd = read_binder(sf.BND3, str(ani_path))
    te = next(f for f in tae_sf_bnd.Files if ntpath.basename(str(f.Name)).lower() == "c5020.tae")
    tae = read_file(sf.TAE, te.Bytes)
    tae_ids = [int(a.ID) for a in tae.Animations]
    assert tae_ids == sorted(tae_ids)
    tae_by_id = {int(a.ID): a for a in tae.Animations}

    tae_bullet_judges_used: set[int] = set()
    tae_bullet_count = 0
    tae_ffx_burst_count = 0
    for aid, sp in sorted(STAGE2_ATTACK_SPECS.items()):
        assert aid in tae_by_id
        hits = [
            (round(float(e.StartTime), 4), round(float(e.EndTime), 4), struct.unpack_from("<iii", bytes(e.GetParameterBytes(False)), 0)[2])
            for e in tae_by_id[aid].Events if int(e.Type) == 1
        ]
        assert hits == [(round(s, 4), round(e, 4), j) for s, e, j in sp.hits], f"Anim {aid} hit mismatch"

        buls = [e for e in tae_by_id[aid].Events if int(e.Type) == 2]
        import c5020_noc   # clips retimed by step 4d are checked by narz/kontrola.py
        assert aid in c5020_noc.TAE or len(buls) == len(sp.bullets), f"Anim {aid}: expected {len(sp.bullets)} Event 2 bullets, got {len(buls)}"
        for ev in buls:
            dmy_id, _, jid = struct.unpack_from("<iii", bytes(ev.GetParameterBytes(False)), 0)
            assert dmy_id in dmy_bones, f"Anim {aid} Event 2 references missing FLVER DummyPoly {dmy_id}!"
            tae_bullet_judges_used.add(jid)
            tae_bullet_count += 1

        for ev in tae_by_id[aid].Events:
            if int(ev.Type) in (96, 100):
                fid, dmy_id, _ = struct.unpack_from("<3i", bytes(ev.GetParameterBytes(False)), 0)
                assert fid in common_ffx_ids, f"Anim {aid} Type {int(ev.Type)} FFX {fid} missing from CommonEffects!"
                assert dmy_id in dmy_bones, f"Anim {aid} Type {int(ev.Type)} DummyPoly {dmy_id} missing from FLVER!"
                if int(ev.Type) == 96:
                    assert fid not in (200000502, 200000514, 200000519, 200000522, 200000531), f"Anim {aid}: projectile loop FFX {fid} in Event 96 never ends"
                    assert fid != 20207, f"Anim {aid}: opaque Dark Fog 20207"
                    tae_ffx_burst_count += 1

    # No automatic idle ignition. Death and burnout must stop slot 10.
    idle_100 = [struct.unpack_from("<3i", bytes(e.GetParameterBytes(False)), 0) for e in tae_by_id[0].Events if int(e.Type) == 100]
    assert not any(slot == KINDLED_AURA_SLOT for _, _, slot in idle_100)
    for aid in (4002,4005):
        assert any(int(e.Type)==100 and struct.unpack_from("<3i",bytes(e.GetParameterBytes(False))) ==
                   (KINDLED_AURA_FFX_ID,220,KINDLED_AURA_SLOT) for e in tae_by_id[aid].Events)
    for stop_aid in (4001, *DEATH_ANIMS, 2250):
        stops = [struct.unpack_from("<i", bytes(e.GetParameterBytes(False)), 0)[0] for e in tae_by_id[stop_aid].Events if int(e.Type) == 101]
        assert KINDLED_AURA_SLOT in stops, f"Anim {stop_aid} missing Event 101 cutoff for Kindled aura slot {KINDLED_AURA_SLOT}"

    bad_131_or_gt300 = [
        (int(a.ID), int(ev.Type)) for a in tae.Animations for ev in a.Events
        if int(ev.Type) == 131 or int(ev.Type) > 300
    ]
    assert not bad_131_or_gt300, f"Forbidden DS3-131 or >300 TAE events found: {bad_131_or_gt300}"
    d2200_jt12 = [
        float(e.StartTime) for e in tae_by_id[2200].Events
        if int(e.Type) == 0 and struct.unpack_from("<i", bytes(e.GetParameterBytes(False)), 0)[0] == 12
    ]
    assert d2200_jt12 and d2200_jt12[0] >= 7.5
    tae_count = int(tae.Animations.Count)
    tae_sf_bnd.Dispose()

    checks["anibnd"] = {
        "status": "PASS",
        "bytes": ani_path.stat().st_size,
        "sha256": sha256_file(ani_path),
        "bnd3_sorted": True,
        "skeleton_bones": len(sk.skeleton.bones),
        "stage2_clips_verified_count": len(req_clips),
        "tae_anims": tae_count,
        "tae_stage3_specs_verified": len(STAGE2_ATTACK_SPECS),
        "tae_bullet_events": tae_bullet_count,
        "tae_ffx_burst_events": tae_ffx_burst_count,
        "tae_forbidden_131_or_gt300": 0,
        "death_2200_jt12_s": d2200_jt12[0],
        "idle_skinning_vs_ds3": skinning_rep,
    }

    # 5. GameParam (NpcParam, NpcThinkParam boss awareness, vanilla SpEffect 4031, AtkParam, Bullet, BehaviorParam)
    gp_path = FILES_DIR / "param" / "GameParam" / "GameParam.parambnd.dcx"
    lua_path = FILES_DIR / "script" / "m14_01_00_00.luabnd.dcx"
    msb_path = FILES_DIR / "map" / "MapStudio" / "m14_01_00_00.msb"
    emevd_path = FILES_DIR / "event" / "m14_01_00_00.emevd.dcx"
    fmg_en_path = FILES_DIR / "msg" / "ENGLISH" / "item.msgbnd.dcx"
    fmg_pl_path = FILES_DIR / "msg" / "POLISH" / "item.msgbnd.dcx"
    col_dir = FILES_DIR / "map" / "m14_01_00_00"

    gp_bnd = read_binder(sf.BND3, str(gp_path))
    gp_files = {ntpath.basename(str(f.Name)).lower(): f for f in gp_bnd.Files}

    def _open_gp(pname: str, dname: str):
        p = read_file(sf.PARAM, gp_files[f"{pname.lower()}.param"].Bytes)
        p.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(DS1_PARAM_DEFS / f"{dname}.xml"), False))
        return p

    npc_p = _open_gp("NpcParam", "NpcParam")
    for gid in (502001,502002):
        npc_c = {str(c.Def.InternalName): c.Value for c in next(r for r in npc_p.Rows if int(r.ID) == gid).Cells}
        assert int(npc_c["spEffectID0"]) == 5335 and int(npc_c["spEffectID1"]) == 5360 and int(npc_c["spEffectID4"]) == 7013
        assert int(npc_c["spEffectID5"]) == LAVA_ENEMY_SPEFFECT_ID
        assert int(npc_c["nameId"]) == gid - 502000 + 5020 and int(npc_c["lockDist"]) == 10 and int(npc_c["hitStopType"]) == 2
        assert abs(float(npc_c["hitRadius"]) - 2.50) < 1e-3 and abs(float(npc_c["hitHeight"]) - 5.10) < 1e-3
        active_masks = [bit for bit in range(16) if int(npc_c[f"modelDispMask{bit}"]) == 1]
        assert active_masks == {502001: [9, 10], 502002: [0, 1]}[gid]   # DS3 NpcParam 502002 / 502001

    # Verify SpEffect 4031 is cleanly back to vanilla (0, 0) and legacy 502090 removed
    sp_p = _open_gp("SpEffectParam", "SpEffect")
    sp_by_id = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in sp_p.Rows}
    assert int(sp_by_id[LAVA_PIERCE_TICK_ID]["spCategory"]) == 0
    assert int(sp_by_id[LAVA_PIERCE_TICK_ID]["categoryPriority"]) == 0
    assert LEGACY_STAGE2_SPEFFECT_ID not in sp_by_id, "Legacy Stage-2 SpEffect 502090 should be removed!"

    # Verify Both NpcThinkParam anti-freeze boss parameters
    thk_p = _open_gp("NpcThinkParam", "NpcThinkParam")
    for gid in (502001,502002):
        thk_c = {str(c.Def.InternalName): c.Value for c in next(r for r in thk_p.Rows if int(r.ID) == gid).Cells}
        assert int(thk_c["backhomeDist"]) == 9998 and int(thk_c["maxBackhomeDist"]) == 9999
        assert int(thk_c["backhomeBattleDist"]) == 9999 and int(thk_c["BattleStartDist"]) == 40
        assert int(thk_c["eye_dist"]) == 40 and int(thk_c["nose_dist"]) == 15
        assert int(thk_c["disablePathMove"]) == 1 and float(thk_c["BackHomeLife_OnHitEneWal"]) == 0.0

    atk_p = _open_gp("AtkParam_Npc", "AtkParam")
    beh_p = _open_gp("BehaviorParam", "BehaviorParam")
    bul_p = _open_gp("Bullet", "BulletParam")
    atk_by_id = {int(r.ID): r for r in atk_p.Rows}
    beh_by_id = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in beh_p.Rows}
    bul_by_id = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in bul_p.Rows}

    for sp in STAGE2_ATK_SPECS:
        assert sp.atk_id in atk_by_id and _beh_id(sp.judge_id) in beh_by_id
        cells = {str(c.Def.InternalName): c.Value for c in atk_by_id[sp.atk_id].Cells}
        for hi in range(4):
            d1, d2 = int(cells[f"hit{hi}_DmyPoly1"]), int(cells[f"hit{hi}_DmyPoly2"])
            sides = set()
            for d_id in (d1, d2):
                if d_id >= 0:
                    assert d_id in dmy_bones
                    bnames = dmy_bones[d_id]
                    if any(b.startswith("R_") for b in bnames):
                        sides.add("R")
                    if any(b.startswith("L_") for b in bnames):
                        sides.add("L")
            assert len(sides) <= 1

    for sp in STAGE3_BULLET_ATK_SPECS:
        assert sp.atk_id in atk_by_id, f"Missing bullet AtkParam_Npc {sp.atk_id}"

    # Verify every Stage-3 BulletParam row, HitBulletID chain, atkId_Bullet, and CommonEffects FFX existence!
    for bsp in STAGE3_BULLET_SPECS:
        assert 20207 not in (bsp.fields["sfxId_Bullet"], bsp.fields["sfxId_Hit"]), f"Bullet {bsp.bullet_id}: opaque Dark Fog 20207"
        assert bsp.bullet_id in bul_by_id, f"Missing Bullet {bsp.bullet_id}"
        bc = bul_by_id[bsp.bullet_id]
        aid_b = int(bc["atkId_Bullet"])
        if aid_b > 0:
            assert aid_b in atk_by_id, f"Bullet {bsp.bullet_id}: missing atkId_Bullet {aid_b}"
        hbul = int(bc["HitBulletID"])
        if hbul >= 0:
            assert hbul in bul_by_id, f"Bullet {bsp.bullet_id}: missing HitBulletID {hbul}"
        for fkey in ("sfxId_Bullet", "sfxId_Hit"):
            sid = int(bc[fkey])
            if sid >= 0:
                assert sid in common_ffx_ids, f"Bullet {bsp.bullet_id}: {fkey}={sid} missing from CommonEffects!"
        if bsp.judge_id is not None:
            bh_id = _beh_id(bsp.judge_id)
            assert bh_id in beh_by_id
            assert int(beh_by_id[bh_id]["refType"]) == 1 and int(beh_by_id[bh_id]["refId"]) == bsp.bullet_id

    for jid in tae_bullet_judges_used:
        bh_id = _beh_id(jid)
        assert bh_id in beh_by_id and int(beh_by_id[bh_id]["refType"]) == 1, f"TAE Event 2 judge {jid} has no bullet BehaviorParam!"
    gp_bnd.Dispose()

    # 6. Custom Arena Collisions (h14_01_00_00 & l14_01_00_00: h1088B1 cooled basin + h1089B1 abyss cliff wall)
    col_summary = {}
    for prefix in ("h", "l"):
        bhd_p = col_dir / f"{prefix}14_01_00_00.hkxbhd"
        assert bhd_p.is_file(), f"Missing {bhd_p}"
        cb = Binder.from_path(bhd_p)
        paths = [str(e.path) for e in cb.entries]
        assert paths == sorted(paths), f"{bhd_p.name} entries are not sorted alphabetically!"
        assert [int(e.entry_id) for e in cb.entries] == list(range(len(cb.entries))), f"{bhd_p.name} entry IDs not 0..N-1!"
        assert all(p.startswith("m14_01_00_00\\") for p in paths), f"{bhd_p.name} has entry without m14_01_00_00\\ prefix!"
        by_path = {str(e.path): e for e in cb.entries}
        c_path = f"m14_01_00_00\\{prefix}1088B1A14.hkx.dcx"
        w_path = f"m14_01_00_00\\{prefix}1089B1A14.hkx.dcx"
        assert c_path in by_path and w_path in by_path, f"Missing exact map-prefixed collision entry in {bhd_p.name}"
        raw_c = decompress(by_path[c_path].data)[0]
        raw_w = decompress(by_path[w_path].data)[0]
        mc = MapCollisionModel.from_bytes(raw_c)
        mw = MapCollisionModel.from_bytes(raw_w)
        assert mc.name == f"{prefix}1088B1", f"Cooled RB name mismatch: {mc.name!r}"
        assert mw.name == f"{prefix}1089B1", f"Wall RB name mismatch: {mw.name!r}"
        c_mats = [int(sm.material_index) for sm in mc.meshes]
        assert 27 not in c_mats and all(m == 3 for m in c_mats), f"{c_path} still has lava HitMtrl 27: {c_mats}"
        assert len(mw.meshes) == 1 and int(mw.meshes[0].material_index) == 3
        assert mw.meshes[0].faces.dtype == np.uint16, f"Wall {w_path} must use uint16 indices, got {mw.meshes[0].faces.dtype}"
        assert len(mw.meshes[0].faces) == 4 * sum(len(line) - 1 for line in WALL_LINES)
        wv = mw.meshes[0].vertices3D
        assert abs(float(wv[:, 1].min()) - WALL_Y_BOTTOM) < 0.1 and abs(float(wv[:, 1].max()) - WALL_Y_TOP) < 0.1
        col_summary[prefix] = {
            "entries": len(cb.entries),
            "cooled_entry_id": int(by_path[c_path].entry_id),
            "wall_entry_id": int(by_path[w_path].entry_id),
            "cooled_mats": c_mats,
            "wall_tris": int(len(mw.meshes[0].faces)),
            "bhd_sha256": sha256_file(bhd_p),
            "bdt_sha256": sha256_file(bhd_p.with_suffix(".hkxbdt")),
        }

    # 7. LuaBND
    rt_lua = LuaBND.from_path(lua_path)
    lb = Binder.from_path(lua_path)
    for gid in (502001,502002):
        g = rt_lua.get_goal(gid, GoalType.Battle)
        assert g.goal_name == f"DemonPrince{gid}Battle"
        name = f"{gid}_battle.lua"
        assert next(e for e in lb.entries if e.name==name).data.startswith(b"\x1bLua")
        source = read_source(gid)
        assert f"GOAL_DemonPrince{gid}_Battle = {gid}" in source
        assert "Common_Battle_Activate" not in source and "GOAL_COMMON_NonspinningAttack" not in source
        moves = set(map(int,re.findall(r"\b[34]\d{3}\b",re.sub(r"--.*","",source))))
        assert moves == {*range(3000,3021),3022,3023,3024,3025,3026,3028,3029,4000,4001,4002,4005,4006,4007,4008,4012}
        assert moves.issubset(STAGE2_ATTACK_SPECS)

    # 8. MSB
    msb = MSB.from_path(msb_path)
    for idx in range(2):
        e5020 = msb.characters[f"c5020_{idx:04d}"]
        assert e5020.model.name == "c5020" and int(e5020.entity_id) == 1410880+idx
        assert int(e5020.character_id) == int(e5020.ai_id) == 502001+idx
        assert e5020.draw_parent.name == "h1008B1"
    msb_char_names = {c.name for c in msb.characters}
    for tname in REMOVED_TAURUS_NAMES:
        assert tname not in msb_char_names
    for keep_t in ("c2250_0000", "c2250_0001", "c2250_0002"):
        assert keep_t in msb_char_names
    ss_regs = {r.name: r for r in msb.regions}
    assert ARENA_REGION_NAME in ss_regs and int(ss_regs[ARENA_REGION_NAME].entity_id) == ARENA_REGION_EID
    ss_cols = {c.name: c for c in msb.collisions}
    assert COOLED_COL_NAME in ss_cols and int(ss_cols[COOLED_COL_NAME].entity_id) == COOLED_COL_EID
    assert WALL_COL_NAME in ss_cols and int(ss_cols[WALL_COL_NAME].entity_id) == WALL_COL_EID
    assert ss_cols[COOLED_COL_NAME].model.sib_path.endswith(f"\\{COOLED_COL_NAME}.hkxwin")
    assert ss_cols[WALL_COL_NAME].model.sib_path.endswith(f"\\{WALL_COL_NAME}.hkxwin")

    # 9. EMEVD
    em_evs = DSREMEVD.from_path(emevd_path).to_evs()
    assert f"def Event_{ENCOUNTER_EVENT}():" in em_evs
    assert f"def Event_{LAVA_IMMUNITY_EVENT}():" in em_evs
    assert f"FlagEnabled({LAVA_DRAINED_FLAG})" in em_evs
    assert "EnableBossHealthBar(1410881, name=5022)" in em_evs
    assert "EnableBossHealthBar(1410880, name=5021, bar_slot=1)" in em_evs
    assert f"EnableMapCollision(collision={COOLED_BASIN_COL})" in em_evs
    assert f"DisableMapCollision(collision={COOLED_BASIN_COL})" in em_evs
    assert f"EnableMapCollision(collision={ABYSS_WALL_COL})" in em_evs
    assert f"DisableMapCollision(collision={ABYSS_WALL_COL})" in em_evs
    assert f"DisableMapCollision(collision={VANILLA_BASIN_COL})" in em_evs
    assert f"EnableMapCollision(collision={VANILLA_BASIN_COL})" in em_evs
    assert "502090" not in em_evs, "Legacy Stage-2 SpEffect 502090 still referenced in EMEVD!"
    for tid in TAURUS_ENTITIES:
        assert str(tid) not in em_evs

    # 10. FMG
    msg_langs = sorted(p.name for p in (FILES_DIR / "msg").iterdir() if (p / "item.msgbnd.dcx").exists())
    assert len(msg_langs) >= 13
    for lang in msg_langs:
        fbnd = read_binder(sf.BND3, str(FILES_DIR / "msg" / lang / "item.msgbnd.dcx"))
        found_fmg = 0
        for f in fbnd.Files:
            if int(f.ID) in NPC_NAME_FMG_IDS:
                entries = {int(e.ID): str(e.Text) for e in read_file(sf.FMG, f.Bytes).Entries}
                assert all(entries.get(i)==label for i,label in names(lang).items())
                found_fmg += 1
        fbnd.Dispose()
        assert found_fmg == 2

    # 11. 7-way SHA-256 byte-idempotency test
    idem_dir = WORK_DIR / "idempotency_test"
    if idem_dir.exists():
        shutil.rmtree(idem_dir)
    idem_dir.mkdir(parents=True)

    gp2 = idem_dir / "GameParam.parambnd.dcx"
    lua2 = idem_dir / "m14_01_00_00.luabnd.dcx"
    msb2 = idem_dir / "m14_01_00_00.msb"
    em2 = idem_dir / "m14_01_00_00.emevd.dcx"
    fmg_en2 = idem_dir / "item_en.msgbnd.dcx"
    fmg_pl2 = idem_dir / "item_pl.msgbnd.dcx"
    sfx2 = idem_dir / "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
    col2_dir = idem_dir / "m14_01_00_00"

    apply_gameparam(gp_path, gp2)
    apply_luabnd(lua_path, lua2)
    apply_msb(msb_path, msb2)
    apply_emevd(emevd_path, em2)
    apply_fmg_single(fmg_en_path, fmg_en2)
    apply_fmg_single(fmg_pl_path, fmg_pl2)
    apply_vfx_binder(sfx_path, sfx2, rebuild_ffx=False)
    apply_collisions(col_dir, col2_dir)

    gp_idem = sha256_file(gp_path) == sha256_file(gp2)
    lua_idem = sha256_file(lua_path) == sha256_file(lua2)
    msb_idem = sha256_file(msb_path) == sha256_file(msb2)
    em_idem = sha256_file(emevd_path) == sha256_file(em2)
    fmg_idem = (sha256_file(fmg_en_path) == sha256_file(fmg_en2)) and (sha256_file(fmg_pl_path) == sha256_file(fmg_pl2))
    # step8c no longer owns these effects: narz/efekty.py writes them (SWAP) and 200000507 comes from the v7 set (codex/demon-prince-vfx/v7/dim).
    # So a run of step8c may put its old versions back there, but must not touch any other entry of the binder.
    NEWER = {200000504, 200000505, 200000506, 200000507, 200000508, 200000509, 200000510, 200000511, 200000516, 200000517, 200000519}
    def sfx_entries(path):
        b = read_binder(sf.BND3, str(path))
        found = {int(f.ID): (ntpath.basename(str(f.Name)).lower(), bytes(f.Bytes.ToArray())) for f in b.Files}
        b.Dispose()
        return found
    sfx_now, sfx_again = sfx_entries(sfx_path), sfx_entries(sfx2)
    sfx_idem = sfx_now.keys() == sfx_again.keys() and all(sfx_again[i] == e or e[0] in {f"f{n:08d}.ffx" for n in NEWER} for i, e in sfx_now.items())
    col_idem = all(
        sha256_file(col_dir / f"{p}14_01_00_00.{ext}") == sha256_file(col2_dir / f"{p}14_01_00_00.{ext}")
        for p in ("h", "l") for ext in ("hkxbhd", "hkxbdt")
    )
    assert gp_idem, "GameParam apply script is not byte-idempotent!"
    assert lua_idem, "LuaBND apply script is not byte-idempotent!"
    assert msb_idem, "MSB apply script is not byte-idempotent!"
    assert em_idem, "EMEVD apply script is not byte-idempotent!"
    assert fmg_idem, "FMG apply script is not byte-idempotent!"
    assert sfx_idem, "CommonEffects VFX apply script is not byte-idempotent!"
    assert col_idem, "Collision HKX BXF3 apply script is not byte-idempotent!"
    shutil.rmtree(idem_dir)

    checks["shared_files"] = {
        "GameParam": {
            "bytes": gp_path.stat().st_size,
            "sha256": sha256_file(gp_path),
            "idempotent": gp_idem,
            "active_masks": active_masks,
            "atk_rows": len(STAGE2_ATK_SPECS) + len(STAGE3_BULLET_ATK_SPECS),
            "bullet_rows": len(STAGE3_BULLET_SPECS),
            "think_pair": {
                "backhomeDist": int(thk_c["backhomeDist"]),
                "maxBackhomeDist": int(thk_c["maxBackhomeDist"]),
                "backhomeBattleDist": int(thk_c["backhomeBattleDist"]),
                "BattleStartDist": int(thk_c["BattleStartDist"]),
                "eye_dist": int(thk_c["eye_dist"]),
                "nose_dist": int(thk_c["nose_dist"]),
                "disablePathMove": int(thk_c["disablePathMove"]),
            },
            "spEffect4031_vanilla": True,
        },
        "CommonEffects": {
            "bytes": sfx_path.stat().st_size,
            "sha256": sha256_file(sfx_path),
            "idempotent": sfx_idem,
            "total_entries": sfx_total_entries,
            "custom_ffx_ids": [int(s["id"]) for s in FFX_SPECS],
        },
        "Collisions": {
            "idempotent": col_idem,
            "archives": col_summary,
        },
        "LuaBND": {"bytes": lua_path.stat().st_size, "sha256": sha256_file(lua_path), "idempotent": lua_idem, "goals": [502001,502002], "moves_per_goal": len(moves)},
        "MSB": {"bytes": msb_path.stat().st_size, "sha256": sha256_file(msb_path), "idempotent": msb_idem, "positions": [[round(float(x), 2) for x in msb.characters[f"c5020_{idx:04d}"].translate] for idx in range(2)], "removed_taurus_count": 7, "arena_region_eid": ARENA_REGION_EID, "custom_collisions": [COOLED_COL_EID, WALL_COL_EID]},
        "EMEVD": {"bytes": emevd_path.stat().st_size, "sha256": sha256_file(emevd_path), "idempotent": em_idem, "encounter_event": ENCOUNTER_EVENT, "lava_immunity_event": LAVA_IMMUNITY_EVENT, "boss_name_ids": [5022,5021]},
        "FMG": {"languages_count": len(msg_langs), "name_ids": list(names("ENGLISH")), "idempotent": fmg_idem},
    }

    checks["result"] = "ALL_CHECKS_PASSED"
    out_json = WORK_DIR / "step9_verify_package.json"
    out_json.write_text(json.dumps(checks, indent=2), encoding="utf-8")
    print(json.dumps(checks, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
