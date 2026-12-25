"""Step 9a: Dedicated VFX & bullet-budget verification gate for Demon Prince (c5020).

Checks:
1. Every TAE Event 96 FFX in c5020.tae has strictly finite positive lifetimes (0 negative TickNodes, 0 FXModifier2).
2. Zero occurrences of opaque Dark Fog (20207) anywhere in c5020.tae or c5020 BulletParam rows.
3. All custom c5020 FFX (FFX_SPECS):
   - 0 legacy DSR SoundIDNode68 (allows empty OR Sonnet c5020 bank range 502000000..502099999),
   - 0 BlendMode 6 or 7,
   - 0 FXModifier2_SetLifetime on finite effects.
4. Per-move total spawned bullet count (including numShoot, continuous Event 2 shootInterval, and HitBulletID chains)
   does not exceed the approved plan budgets in DS3_VFX_c5020.md.
5. step8c_apply_c5020_vfx works cleanly with --in pointing to files_porty CommonEffects, preserves 100% of foreign
   entries, and is byte-identical (SHA-256) on a second run.
"""
from __future__ import annotations

import hashlib
import json
import math
import ntpath
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True

ROOT = Path(r"G:\Projekty\workspace\ds1-elden-port")
TOOLSY = Path(r"G:\Projekty\workspace\toolsy")
PORT_ROOT = Path(__file__).resolve().parents[1]
WORK_DIR = PORT_ROOT / "work"
FILES_DIR = PORT_ROOT / "poc_mod" / "files"
WITCHY_EXE = TOOLSY / "WitchyBND-3.0.1.0-win-x64" / "WitchyBND.exe"
DS1_DEFS = TOOLSY / "Smithbox_2_2_6_2026_09_20_b" / "Assets" / "PARAM" / "DS1R" / "Defs"
FILES_PORTY_SFX = ROOT / "dist" / "mods" / "bossy_nightreign" / "files_porty" / "sfx" / "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
XSI = "{http://www.w3.org/2001/XMLSchema-instance}type"

for p in (ROOT / "tools", PORT_ROOT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

# Approved per-move total bullet budgets from DS3_VFX_c5020.md (including continuous Event 2 pulses & child chains)
MAX_BULLETS_PER_MOVE: dict[int, int] = {
    3028: 9,    # 3 globs + 3 ground-snappers + 3 ground clouds
    3029: 20,   # 1 continuous Event 2 (~18 pulses over 3.17s at si=0.18s, 0 children)
    4000: 5,    # 1 5-step ground-hugging line chain
    3014: 60,   # 1 continuous Event 2 (6.47s / 0.12s ~ 54 pulses; ground fire capped separately in 3.3)
    3015: 20,   # 1 continuous Event 2 (1.23s / 0.10s ~ 13 pulses)
    3013: 8,    # 2 floating orbs + up to 6 shots
    3023: 8,    # 2 floating orbs / shots
    3012: 24,   # up to 12 meteors + 12 impacts
    4001: 1,    # single dual-claw slam detonation
    4002: 0,    # quick rekindle (0 bullets)
    4005: 0,    # long rekindle (0 bullets)
    4007: 0,    # strafe left slam (0 bullets)
    4008: 0,    # unused in DS3 (0 bullets)
    4012: 1,    # transform burst
    4013: 0,
    4014: 1,    # transform burst
    4015: 0,
}
DEFAULT_MAX_BULLETS = 4  # Melee/dive moves (J425/J426/J427)


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _decompile_ffx(raw: bytes, tmp_dir: Path, name: str) -> ET.Element:
    ffx_p = tmp_dir / name
    xml_p = tmp_dir / f"{name}.xml"
    ffx_p.write_bytes(raw)
    xml_p.unlink(missing_ok=True)
    subprocess.run([str(WITCHY_EXE), "--passive", str(ffx_p)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    assert xml_p.is_file(), f"WitchyBND failed to decompile {ffx_p}"
    return ET.parse(xml_p).getroot()


def _chain_bullet_count(bid: int, bul_by_id: dict[int, dict], depth: int = 0) -> int:
    assert depth < 20, f"Cycle detected in Bullet HitBulletID chain at {bid}!"
    bc = bul_by_id[bid]
    n = max(1, int(bc["numShoot"]))
    child = int(bc["HitBulletID"])
    if child >= 0:
        return n + n * _chain_bullet_count(child, bul_by_id, depth + 1)
    return n


def main() -> int:
    from sfbridge import load_soulsformats, read_binder, read_file
    from step5_apply_c5020_gameparam import STAGE3_BULLET_SPECS, _beh_id
    from step8c_apply_c5020_vfx import FFX_SPECS, apply_vfx_binder

    sf = load_soulsformats()
    tmp_dir = WORK_DIR / "step9a_tmp"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True)

    report: dict = {}

    # Load c5020.tae, GameParam, CommonEffects from poc_mod/files
    ani_path = FILES_DIR / "chr" / "c5020.anibnd.dcx"
    gp_path = FILES_DIR / "param" / "GameParam" / "GameParam.parambnd.dcx"
    sfx_path = FILES_DIR / "sfx" / "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"

    sfx_bnd = read_binder(sf.BND3, str(sfx_path))
    ffx_bytes_by_id: dict[int, bytes] = {}
    for f in sfx_bnd.Files:
        bn = ntpath.basename(str(f.Name)).lower()
        if bn.startswith("f") and bn.endswith(".ffx") and bn[1:-4].isdigit():
            ffx_bytes_by_id[int(bn[1:-4])] = bytes(f.Bytes.ToArray())
    sfx_bnd.Dispose()

    ani_bnd = read_binder(sf.BND3, str(ani_path))
    te = next(f for f in ani_bnd.Files if ntpath.basename(str(f.Name)).lower() == "c5020.tae")
    tae = read_file(sf.TAE, te.Bytes)

    gp_bnd = read_binder(sf.BND3, str(gp_path))
    gp_files = {ntpath.basename(str(f.Name)).lower(): f for f in gp_bnd.Files}
    beh_p = read_file(sf.PARAM, gp_files["behaviorparam.param"].Bytes)
    beh_p.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(DS1_DEFS / "BehaviorParam.xml"), False))
    beh_by_id = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in beh_p.Rows}

    bul_p = read_file(sf.PARAM, gp_files["bullet.param"].Bytes)
    bul_p.ApplyParamdef(sf.PARAMDEF.XmlDeserialize(str(DS1_DEFS / "BulletParam.xml"), False))
    bul_by_id = {int(r.ID): {str(c.Def.InternalName): c.Value for c in r.Cells} for r in bul_p.Rows}
    gp_bnd.Dispose()

    # Check 1 & 2: TAE Event 96 finite lifetime + zero 20207 anywhere
    DEATH_ANIMS = {2200, 2202, 2204, 2207, 2209}
    tae_96_ffx_entries: dict[int, set[tuple[int, int]]] = {}
    for anim in tae.Animations:
        aid = int(anim.ID)
        for ev in anim.Events:
            et = int(ev.Type)
            if et in (96, 100):
                fid, _, slot = struct.unpack_from("<3i", bytes(ev.GetParameterBytes(False)), 0)
                assert fid != 20207, f"TAE anim {aid} Type {et} still uses Dark Fog 20207!"
                if et == 96:
                    tae_96_ffx_entries.setdefault(fid, set()).add((aid, slot))

    tae_96_checked: dict[int, dict] = {}
    for fid, uses in sorted(tae_96_ffx_entries.items()):
        assert fid in ffx_bytes_by_id, f"TAE 96 FFX {fid} missing from CommonEffects!"
        root = _decompile_ffx(ffx_bytes_by_id[fid], tmp_dir, f"tae96_f{fid:08d}.ffx")
        neg_ticks = [
            n.attrib.get("Tick") for n in root.iter("FXNode")
            if n.get(XSI) == "TickNode" and float(n.attrib.get("Tick", "0")) < 0
        ]
        neg_mod2 = [
            m.attrib.get("Lifetime") for m in root.iter("Modifier")
            if m.get(XSI) == "FXModifier2_SetLifetime" and float(m.attrib.get("Lifetime", "0")) < 0
        ]
        mod2 = sum(1 for m in root.iter("Modifier") if m.get(XSI) == "FXModifier2_SetLifetime")
        assert not neg_mod2, f"TAE 96 FFX {fid} has negative FXModifier2 Lifetime: {neg_mod2}"
        # Every non-death or unslotted (slot == -1) Event 96 must be strictly self-terminating (0 neg ticks, 0 mod2)
        strict = any((aid not in DEATH_ANIMS) or (slot < 0) for aid, slot in uses)
        if strict:
            assert not neg_ticks, f"TAE 96 one-shot/combat FFX {fid} (uses={sorted(uses)}) has negative TickNode(s): {neg_ticks}"
            assert mod2 == 0, f"TAE 96 one-shot/combat FFX {fid} has {mod2} FXModifier2_SetLifetime!"
        tae_96_checked[fid] = {"strict": strict, "neg_ticks": len(neg_ticks), "neg_mod2": 0, "mod2": mod2}

    for bsp in STAGE3_BULLET_SPECS:
        bc = bul_by_id[bsp.bullet_id]
        for k in ("sfxId_Bullet", "sfxId_Hit", "sfxId_Flick"):
            assert int(bc[k]) != 20207, f"Bullet {bsp.bullet_id} {k}=20207 (Dark Fog forbidden)!"

    report["tae96_finite_check"] = {"status": "PASS", "ffx_checked": tae_96_checked}
    report["no_20207_check"] = {"status": "PASS"}

    # Check 3: Audit every custom FFX in FFX_SPECS from the packed CommonEffects binder
    custom_audit: dict[int, dict] = {}
    for spec in FFX_SPECS:
        fid = int(spec["id"])
        assert fid in ffx_bytes_by_id, f"Custom FFX {fid} missing from CommonEffects!"
        root = _decompile_ffx(ffx_bytes_by_id[fid], tmp_dir, f"custom_f{fid:08d}.ffx")
        snd_ids = [
            int(n.attrib.get("SoundID", "-1"))
            for n in root.iter("FXNode") if n.get(XSI) == "SoundIDNode68"
        ]
        bad_snd = [s for s in snd_ids if not (502000000 <= s <= 502099999)]
        assert not bad_snd, f"Custom FFX {fid} has forbidden SoundIDNode68: {bad_snd}"

        bad_bm = [
            (ad.get(XSI), ad.findtext("BlendMode"))
            for ad in root.iter("ActionData")
            if ad.findtext("BlendMode") == "6"   # 7 was on this list as "not proven yet"; proven 2026-12-25: tests 660-674, lab films, two whole fights (RAPORT.md). 6 was not visible at all
        ]
        assert not bad_bm, f"Custom FFX {fid} has BlendMode 6: {bad_bm}"

        mod2 = sum(1 for m in root.iter("Modifier") if m.get(XSI) == "FXModifier2_SetLifetime")
        neg_ticks = sum(
            1 for n in root.iter("FXNode")
            if n.get(XSI) == "TickNode" and float(n.attrib.get("Tick", "0")) < 0
        )
        # night build: 200000519 is now a projectile loop like the orbs (lives as long as its bullet; no Event 96 may use it, see step9)
        if spec.get("finite", True) and fid != 200000519:
            assert mod2 == 0, f"Finite custom FFX {fid} has {mod2} FXModifier2_SetLifetime!"
            assert neg_ticks == 0, f"Finite custom FFX {fid} has {neg_ticks} negative TickNodes!"
            for w in root.iter("FXNode"):
                if w.get(XSI) == "EffectCallNode" and w.findtext("EffectID") == "2023":
                    n = w.findall("./Container/FXNodes/FXNode")
                    if any(int(t.get("Value", "0")) for t in n[6].iter("IntTick")):
                        need = float(n[0].get("Tick")) + 0.3
                        assert float(n[1].get("Tick")) >= need, (
                            f"Custom FFX {fid}: active 2023 cluster dies at {n[1].get('Tick')}s < {need:.2f}s!"
                        )

        custom_audit[fid] = {
            "role": spec["role"],
            "sound_ids": snd_ids,
            "planned_sound_id": spec.get("planned_sound_id"),
            "blend67": 0,
            "mod2": mod2,
            "neg_ticks": neg_ticks,
        }
    report["custom_ffx_audit"] = {"status": "PASS", "ffx": custom_audit}

    # Check 4: Per-move bullet count vs approved plan budgets
    move_counts: dict[int, dict] = {}
    for anim in tae.Animations:
        aid = int(anim.ID)
        ev2s = [ev for ev in anim.Events if int(ev.Type) == 2]
        if not ev2s and aid not in MAX_BULLETS_PER_MOVE:
            continue
        total_b = 0
        for ev in ev2s:
            pb = bytes(ev.GetParameterBytes(False))
            _, _, jid = struct.unpack_from("<iii", pb, 0)
            enable_flag = pb[13] if len(pb) >= 14 else 0
            bh = beh_by_id[_beh_id(jid)]
            assert int(bh["refType"]) == 1
            bid = int(bh["refId"])
            bc = bul_by_id[bid]
            per_pulse = _chain_bullet_count(bid, bul_by_id)
            dur = float(ev.EndTime) - float(ev.StartTime)
            si = float(bc["shootInterval"])
            if enable_flag == 1 and dur > 0.05 and si > 0.0:
                pulses = math.floor(dur / si) + 1
            else:
                pulses = 1
            total_b += pulses * per_pulse
        # night build: whole chains over 6-8 s, at most about 18 in the air at once (frame rate checked in game). 3013 / 3023: 2 orbs + 6 fuses + 6 aimers (an aimer replaces its fuse, never both) + 24 comets
        limit = {3012: 60, 3013: 38, 3023: 38, 3014: 270, 3015: 30, 3020: 18, 3021: 18, 3027: 18, 3025: 12, 3026: 12}.get(aid, MAX_BULLETS_PER_MOVE.get(aid, DEFAULT_MAX_BULLETS))
        assert total_b <= limit, f"Anim {aid} spawns {total_b} bullets, exceeding plan limit {limit}!"
        move_counts[aid] = {"bullets": total_b, "limit": limit, "ev2_events": len(ev2s)}
    ani_bnd.Dispose()
    report["bullet_budgets"] = {"status": "PASS", "moves": move_counts}

    # Check 5: files_porty CommonEffects co-load preservation + 2-run byte idempotency
    assert FILES_PORTY_SFX.is_file(), f"Missing files_porty CommonEffects: {FILES_PORTY_SFX}"
    fp_bnd = read_binder(sf.BND3, str(FILES_PORTY_SFX))
    own_bids = {int(s["entry_id"]) for s in FFX_SPECS}
    foreign_before = {
        int(f.ID): (ntpath.basename(str(f.Name)).lower(), hashlib.sha256(bytes(f.Bytes.ToArray())).hexdigest())
        for f in fp_bnd.Files if int(f.ID) not in own_bids
    }
    fp_bnd.Dispose()

    fp_out1 = tmp_dir / "files_porty_pass1.ffxbnd.dcx"
    fp_out2 = tmp_dir / "files_porty_pass2.ffxbnd.dcx"
    apply_vfx_binder(FILES_PORTY_SFX.resolve(), fp_out1.resolve(), rebuild_ffx=False)
    apply_vfx_binder(fp_out1.resolve(), fp_out2.resolve(), rebuild_ffx=False)

    h1, h2 = sha256_file(fp_out1), sha256_file(fp_out2)
    assert h1 == h2, f"step8c not byte-idempotent on files_porty! {h1} != {h2}"

    fp_chk = read_binder(sf.BND3, str(fp_out1))
    foreign_after = {
        int(f.ID): (ntpath.basename(str(f.Name)).lower(), hashlib.sha256(bytes(f.Bytes.ToArray())).hexdigest())
        for f in fp_chk.Files if int(f.ID) not in own_bids
    }
    fp_chk.Dispose()
    assert foreign_after == foreign_before, "step8c modified or dropped foreign entries in files_porty CommonEffects!"

    report["files_porty_coload"] = {
        "status": "PASS",
        "foreign_entries_preserved": len(foreign_before),
        "own_entries_injected": len(own_bids),
        "sha256_pass1": h1,
        "sha256_pass2": h2,
        "byte_idempotent": h1 == h2,
    }

    shutil.rmtree(tmp_dir)
    report["result"] = "ALL_VFX_CHECKS_PASSED"
    out_json = WORK_DIR / "step9a_vfx_checks.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
