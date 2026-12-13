"""Build customized multi-layer Fire Aura VFX ("Pradawny Zar", Variant 1) for Firesage (c3910):
  1) f200000300.ffx (entry 1370) — Body Embers + Dynamic Point Light (tuned clone of Gwyn f0015373)
  2) f200000301.ffx (entry 1371) — Staff Crystal Flame + Heat Shimmer (tuned clone of Quelaag f0015280)
  3) f200000302.ffx (entry 1372) — Smoldering Wing Tips (scaled-down clone of Demon Firesage f0011030)
  4) f200000303.ffx (entry 1373) — Skull/Hood Demonic Smolder + Dark Smoke (scaled-down clone of Centipede f0015204)
  5) f200000304.ffx (entry 1374) — Glowing Capra Skull Eyes (scaled-up & brightened clone of f0012501)

CRITICAL FXR1 RULE:
  Both <filename> AND <RootFXNode><EffectID> MUST be updated to the new FFX ID before WitchyBND
  compilation, otherwise DSR indexes the binary FXR1 under the donor's old ID and never spawns it!
  Packing into FRPG_SfxBnd_CommonEffects.ffxbnd.dcx uses SoulsFormats.BND3 (sfbridge) — identical
  to verified c3160 / c5800 VFX packages.
"""
from __future__ import annotations

import argparse
import json
import ntpath
import shutil
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.dont_write_bytecode = True

REPO = Path(r"G:\Projekty\workspace\ds1-elden-port")
TOOLSY = Path(r"G:\Projekty\workspace\toolsy")
DSR_SFX = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\sfx")
WITCHY_EXE = TOOLSY / "WitchyBND-3.0.1.0-win-x64" / "WitchyBND.exe"
SOULSTRUCT_SRC = TOOLSY / "soulstruct" / "src"

WORK_DIR = REPO / "_strata" / "outputs" / "S13_vfx" / "work"
POC_FILES = REPO / "gemini" / "c3910_port" / "poc_mod" / "files"
OUT_SFXBND = POC_FILES / "sfx" / "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"
ANIBND_PATH = POC_FILES / "chr" / "c3910.anibnd.dcx"

sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(SOULSTRUCT_SRC))

XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
XSD_NS = "http://www.w3.org/2001/XMLSchema"
XSI = f"{{{XSI_NS}}}type"
ET.register_namespace("xsi", XSI_NS)
ET.register_namespace("xsd", XSD_NS)

# Reserved free IDs (verified via tools/porty/scal_wszystko.py check & docs/baza_wiedzy/efekty.md)
FFX_SPECS = [
    {"id": 200000300, "entry_id": 1370, "src_bnd": "FRPG_SfxBnd_m18_00.ffxbnd.dcx", "src_name": "f0015373.ffx", "role": "body_embers_light"},
    {"id": 200000301, "entry_id": 1371, "src_bnd": "FRPG_SfxBnd_m14_00.ffxbnd.dcx", "src_name": "f0015280.ffx", "role": "staff_flame_distortion"},
    {"id": 200000302, "entry_id": 1372, "src_bnd": "FRPG_SfxBnd_m14_01.ffxbnd.dcx", "src_name": "f0011030.ffx", "role": "wing_tips_smolder"},
    {"id": 200000303, "entry_id": 1373, "src_bnd": "FRPG_SfxBnd_m14_01.ffxbnd.dcx", "src_name": "f0015204.ffx", "role": "head_hood_smolder_smoke"},
    {"id": 200000304, "entry_id": 1374, "src_bnd": "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx", "src_name": "f0012501.ffx", "role": "skull_eyes_glow"},
]

# TAE aura layers: (event_type, ffx_id, dummy_id, slot_id)
TAE_AURA_LAYERS = [
    (100, 200000300, 220, 1),  # Body embers + dynamic point light on Spine2 center (DMY_220)
    (100, 200000301,  11, 2),  # Fiery catalyst crystal flame + Distortion43 on DMY_11 (L_Hammer)
    (100, 200000303, 103, 3),  # Skull/hood smoldering flame + dark smoke on DMY_103 (Head)
    (109, 200000302, 100, 4),  # Smoldering wing tips on DMY_100 (x6 on Spine2)
    (109, 200000304, 199, 5),  # Bright scaled ember eyes on DMY_199 (x2 in Capra eye orbits, Head)
]


def _fmt(v: float) -> str:
    return f"{v:.6g}"


def _scale_field(el: ET.Element | None, mult: float) -> bool:
    if el is None:
        return False
    t = el.get(XSI, "")
    if t == "ConstFloat" and "Value" in el.attrib:
        el.attrib["Value"] = _fmt(float(el.attrib["Value"]) * mult)
        return True
    if t == "FieldType25" and "Base" in el.attrib:
        el.attrib["Base"] = _fmt(float(el.attrib["Base"]) * mult)
        return True
    if t == "FloatSequence":
        changed = False
        for tk in el.findall("./Ticks/FloatTick"):
            if "Value" in tk.attrib:
                tk.attrib["Value"] = _fmt(float(tk.attrib["Value"]) * mult)
                changed = True
        return changed
    return False


def _set_const_float(el: ET.Element | None, val: float) -> bool:
    if el is None:
        return False
    el.clear()
    el.attrib[XSI] = "ConstFloat"
    el.attrib["Value"] = _fmt(val)
    return True


def _rescale_duration(app_el: ET.Element, new_dur: float) -> None:
    """Change Duration on a Billboard/MultiTex appearance and proportionally rescale all child
    FloatTick / ColorTick times (Color2*, Scale2*, AnimFrameTimeline) so alpha fades smoothly."""
    dur_el = app_el.find("Duration")
    if dur_el is None or not dur_el.text:
        return
    old_dur = float(dur_el.text)
    if old_dur <= 1e-6:
        return
    ratio = new_dur / old_dur
    dur_el.text = _fmt(new_dur)
    for tag in ("Color2R", "Color2G", "Color2B", "Color2A", "Scale2X", "Scale2Y", "AnimFrameTimeline"):
        sub = app_el.find(tag)
        if sub is None:
            continue
        for tk in sub.findall("./Ticks/FloatTick"):
            if "Time" in tk.attrib:
                tk.attrib["Time"] = _fmt(float(tk.attrib["Time"]) * ratio)


def _tune_body_embers_light(root: ET.Element) -> dict:
    """Tune Gwyn f0015373: shrink 7.5^3 emitter to 2.2x2.4x2.2 around boss, boost ember size 1.6x,
    and tone down the blinding R=8.25 ActionType 24 point light (RGB x0.28, radius 10 -> 6.5)
    into a moody warm firelight."""
    changes = {"box_resized": 0, "embers_scaled": 0, "lights_toned": 0}
    for el in root.iter():
        t = el.get(XSI, "")
        if t == "ClusterEmitterBoxActionData32":
            _set_const_float(el.find("EmitterSizeX"), 2.2)
            _set_const_float(el.find("EmitterSizeY"), 2.4)
            _set_const_float(el.find("EmitterSizeZ"), 2.2)
            changes["box_resized"] += 1
        elif t == "ClusterAppearanceBillboardActionData71":
            if _scale_field(el.find("Scale1X"), 1.60):
                changes["embers_scaled"] += 1
            _scale_field(el.find("Scale1Y"), 1.60)
        elif t == "ActionCallNode" and el.get("ActionType") == "24":
            fxnodes = el.findall("./Container/FXNodes/FXNode")
            if fxnodes and fxnodes[0].get(XSI) == "ColorSequenceNode20":
                for tk in fxnodes[0].findall("./Ticks/ColorTick"):
                    for ch in ("R", "G", "B"):
                        if ch in tk.attrib:
                            tk.attrib[ch] = _fmt(float(tk.attrib[ch]) * 0.28)
            if len(fxnodes) > 2 and fxnodes[2].get(XSI) == "FloatSequenceNode11":
                for tk in fxnodes[2].findall("./Ticks/FloatTick"):
                    tk.attrib["Value"] = "6.5"
            changes["lights_toned"] += 1
    return changes


def _tune_staff_flame_distortion(root: ET.Element) -> dict:
    """Tune Quelaag f0015280 so the flame visibly wraps AROUND the wide fiery catalyst crystal head
    and follows it 1:1 (even vertically):
    - Zero out donor's -1.0m Z offset in ActionType 35 (which pushed fire onto the wooden shaft)
    - Widen Box emitter to 0.72 x 0.36 x 1.65 (was 0 x 0 x 1.45, hidden inside the 1m wide crystal!)
    - Boost core flame Scale1X/Y to 1.05x + AttachedBool=1 so flames wrap outside the crystal & follow 1:1
    - Tone down the 2 local ActionType 24 lights (RGB x0.60, radius 2.5 -> 2.0)."""
    changes = {"at35_zeroed": 0, "boxes_tuned": 0, "flames_attached": 0, "distortions_tuned": 0, "mov_calmed": 0, "lights_toned": 0}
    for el in root.iter():
        t = el.get(XSI, "")
        if t == "ActionCallNode" and el.get("ActionType") == "35":
            for fn in el.iter("FXNode"):
                if fn.get(XSI) == "FloatNode" and fn.attrib.get("Value") not in (None, "0"):
                    fn.attrib["Value"] = "0"
                    changes["at35_zeroed"] += 1
        elif t == "ActionCallNode" and el.get("ActionType") == "24":
            fxnodes = el.findall("./Container/FXNodes/FXNode")
            if fxnodes and fxnodes[0].get(XSI) == "ColorSequenceNode20":
                for tk in fxnodes[0].findall("./Ticks/ColorTick"):
                    for ch in ("R", "G", "B"):
                        if ch in tk.attrib:
                            tk.attrib[ch] = _fmt(float(tk.attrib[ch]) * 0.60)
            if len(fxnodes) > 2 and fxnodes[2].get(XSI) == "FloatSequenceNode11":
                for tk in fxnodes[2].findall("./Ticks/FloatTick"):
                    tk.attrib["Value"] = "2.0"
            changes["lights_toned"] += 1
        elif t == "ClusterEmitterBoxActionData32":
            _set_const_float(el.find("EmitterSizeX"), 0.72)
            _set_const_float(el.find("EmitterSizeY"), 0.36)
            _set_const_float(el.find("EmitterSizeZ"), 1.65)
            _scale_field(el.find("EmitterSpeed"), 0.35)
            changes["boxes_tuned"] += 1
        elif t in ("ClusterAppearanceMultiTexBillboardActionData70", "ClusterAppearanceBillboardActionData71"):
            tex = el.findtext("TextureID") or el.findtext("TextureID1") or ""
            is_spark = (tex == "20016")
            if not is_spark:
                ab = el.find("AttachedBool")
                if ab is not None:
                    ab.text = "1"
                    changes["flames_attached"] += 1
                _rescale_duration(el, 0.45)
                s2y = el.find("Scale2Y")
                if s2y is not None:
                    for tk in s2y.findall("./Ticks/FloatTick"):
                        if float(tk.attrib.get("Time", "0")) > 0.0:
                            tk.attrib["Value"] = "2.2"
                s2x = el.find("Scale2X")
                if s2x is not None:
                    for tk in s2x.findall("./Ticks/FloatTick"):
                        if float(tk.attrib.get("Time", "0")) > 0.0:
                            tk.attrib["Value"] = "2.0"
                _scale_field(el.find("Scale1X"), 1.05)
                _scale_field(el.find("Scale1Y"), 1.05)
            else:
                _scale_field(el.find("Scale1X"), 0.90)
                _scale_field(el.find("Scale1Y"), 0.90)
        elif t == "ClusterMovementPartialFollowActionData105":
            _set_const_float(el.find("Gravity"), -0.30)
            changes["mov_calmed"] += 1
        elif t == "ParticleAppearanceDistortionActionData43":
            _scale_field(el.find("ScaleX"), 0.75)
            _scale_field(el.find("ScaleY"), 0.75)
            changes["distortions_tuned"] += 1
    return changes


def _tune_wing_tips_smolder(root: ET.Element) -> dict:
    """Tune Demon Firesage f0011030: subtle, restrained smoldering wing tips (28% scale,
    DS1R_ColorModMult 0.75 -> 0.42, peak alpha 0.65) so the head stays clearly brighter than the wings."""
    changes = {"flames_scaled": 0, "boxes_tuned": 0, "dimmed": 0}
    for el in root.iter():
        t = el.get(XSI, "")
        if t == "ClusterAppearanceBillboardActionData71":
            if _scale_field(el.find("Scale1X"), 0.28):
                changes["flames_scaled"] += 1
            _scale_field(el.find("Scale1Y"), 0.28)
            c2a = el.find("Color2A")
            if c2a is not None:
                for tk in c2a.findall("./Ticks/FloatTick"):
                    v = float(tk.attrib.get("Value", "0"))
                    if v > 0.0:
                        tk.attrib["Value"] = _fmt(v * 0.65)
            ds1r = el.find("DS1RData")
            if ds1r is not None:
                if _set_const_float(ds1r.find("DS1R_ColorModMult"), 0.42):
                    changes["dimmed"] += 1
        elif t == "ClusterEmitterBoxActionData32":
            _set_const_float(el.find("EmitterSizeX"), 0.10)
            _set_const_float(el.find("EmitterSizeY"), 0.10)
            _set_const_float(el.find("EmitterSizeZ"), 0.10)
            changes["boxes_tuned"] += 1
    return changes


def _tune_head_hood_smolder_smoke(root: ET.Element) -> dict:
    """Tune Centipede f0015204 into a WIDE, LOW smoldering aura inside/around the Capra skull & hood
    (instead of a tall 2m vertical rocket flare):
    - Zero out +0.5m offsets in ActionType 35 so emission originates inside the skull
    - Widen Cone EmitterDegree to 80 deg and slash EmitterSpeed x0.14 (slow curl around horns/hood)
    - Cut upward Gravity from -2.5 -> -0.30 so flames never shoot skyward
    - Shorten Duration (0.75 -> 0.36s on flame, 0.60 -> 0.42s on smoke), attach core flames (AttachedBool=1),
      flatten Scale2Y (3.75 -> 1.30) while keeping Scale2X wider (1.9) for a broad, low demonic glow
    - Zero out duplicate ActionType 24 point light (body f200000300 owns scene lighting)."""
    changes = {"at35_zeroed": 0, "cones_widened": 0, "billboards_tuned": 0, "mov_calmed": 0, "halo_tamed": 0, "lights_zeroed": 0}
    for el in root.iter():
        t = el.get(XSI, "")
        if t == "ActionCallNode" and el.get("ActionType") == "35":
            for fn in el.iter("FXNode"):
                if fn.get(XSI) == "FloatNode" and fn.attrib.get("Value") not in (None, "0"):
                    fn.attrib["Value"] = "0"
                    changes["at35_zeroed"] += 1
        elif t == "ClusterEmitterConeActionData28":
            _set_const_float(el.find("EmitterDegree"), 80.0)
            sp = el.find("EmitterSpeed")
            if sp is not None:
                if sp.get(XSI) == "RangedFloatSequence" or sp.get(XSI) == "FloatSequence":
                    for tk in sp.findall("./Ticks/FloatTick"):
                        if "Value" in tk.attrib:
                            tk.attrib["Value"] = _fmt(float(tk.attrib["Value"]) * 0.14)
                else:
                    _scale_field(sp, 0.14)
            changes["cones_widened"] += 1
        elif t == "ClusterMovementPartialFollowActionData105":
            _set_const_float(el.find("Gravity"), -0.30)
            changes["mov_calmed"] += 1
        elif t == "ClusterAppearanceBillboardActionData71":
            tex = el.findtext("TextureID") or ""
            is_spark = (tex == "20016")
            is_smoke = (tex == "50153")
            if is_spark:
                _scale_field(el.find("Scale1X"), 0.42)
                _scale_field(el.find("Scale1Y"), 0.42)
                _rescale_duration(el, 0.65)
            elif is_smoke:
                _scale_field(el.find("Scale1X"), 0.36)
                _scale_field(el.find("Scale1Y"), 0.24)
                _rescale_duration(el, 0.42)
                s2x = el.find("Scale2X")
                if s2x is not None:
                    for tk in s2x.findall("./Ticks/FloatTick"):
                        if float(tk.attrib.get("Time", "0")) > 0.0:
                            tk.attrib["Value"] = "1.8"
                s2y = el.find("Scale2Y")
                if s2y is not None:
                    for tk in s2y.findall("./Ticks/FloatTick"):
                        if float(tk.attrib.get("Time", "0")) > 0.0:
                            tk.attrib["Value"] = "1.2"
            else:
                # Core flame layer (20030): wide, low, attached to head so it sits IN/ON the skull
                ab = el.find("AttachedBool")
                if ab is not None:
                    ab.text = "1"
                _scale_field(el.find("Scale1X"), 0.44)
                s1y = el.find("Scale1Y")
                if s1y is not None and s1y.get(XSI) != "Empty":
                    _scale_field(s1y, 0.24)
                else:
                    # Copy Scale1X base * 0.55 into Scale1Y so flames are visibly wider than tall
                    s1x = el.find("Scale1X")
                    base_x = float(s1x.attrib.get("Base", s1x.attrib.get("Value", "0.25"))) if s1x is not None else 0.25
                    _set_const_float(s1y, base_x * 0.55)
                _rescale_duration(el, 0.36)
                s2x = el.find("Scale2X")
                if s2x is not None:
                    for tk in s2x.findall("./Ticks/FloatTick"):
                        if float(tk.attrib.get("Time", "0")) > 0.0:
                            tk.attrib["Value"] = "1.9"
                s2y = el.find("Scale2Y")
                if s2y is not None:
                    for tk in s2y.findall("./Ticks/FloatTick"):
                        if float(tk.attrib.get("Time", "0")) > 0.0:
                            tk.attrib["Value"] = "1.25"
            changes["billboards_tuned"] += 1
        elif t == "ParticleAppearanceBillboardActionData59":
            _set_const_float(el.find("ScaleX"), 0.65)
            _set_const_float(el.find("ScaleY"), 0.42)
            changes["halo_tamed"] += 1
        elif t == "ActionCallNode" and el.get("ActionType") == "24":
            for tk in el.iter("ColorTick"):
                tk.attrib["R"] = "0"
                tk.attrib["G"] = "0"
                tk.attrib["B"] = "0"
                tk.attrib["A"] = "0"
            for tk in el.iter("FloatTick"):
                tk.attrib["Value"] = "0"
            changes["lights_zeroed"] += 1
    return changes


def _tune_skull_eyes_glow(root: ET.Element) -> dict:
    """Tune Torch Hollow eyes f0012501 for 3.2m Capra skull: scale 2.8x (~9.5cm ember glow),
    boost alpha & DS1R_ColorModMult=3.5 so demonic fiery eyes shine clearly under the hood."""
    changes = {"scaled": 0, "alpha_boosted": 0, "mult_set": 0}
    for el in root.iter():
        t = el.get(XSI, "")
        if t == "ClusterAppearanceBillboardActionData71":
            if _scale_field(el.find("Scale1X"), 2.8):
                changes["scaled"] += 1
            _scale_field(el.find("Scale1Y"), 2.8)
            c2a = el.find("Color2A")
            if c2a is not None:
                for tk in c2a.findall("./Ticks/FloatTick"):
                    v = float(tk.attrib.get("Value", "0"))
                    if v > 0.0:
                        tk.attrib["Value"] = _fmt(min(1.0, v * 3.0))
                        changes["alpha_boosted"] += 1
            ds1r = el.find("DS1RData")
            if ds1r is not None:
                if _set_const_float(ds1r.find("DS1R_ColorModMult"), 3.5):
                    changes["mult_set"] += 1
    return changes


TUNERS = {
    "body_embers_light": _tune_body_embers_light,
    "staff_flame_distortion": _tune_staff_flame_distortion,
    "wing_tips_smolder": _tune_wing_tips_smolder,
    "head_hood_smolder_smoke": _tune_head_hood_smolder_smoke,
    "skull_eyes_glow": _tune_skull_eyes_glow,
}


def build_common_effects() -> dict:
    from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory

    sf = load_soulsformats()
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    src_binders = {}
    built = {}

    for spec in FFX_SPECS:
        bname = spec["src_bnd"]
        if bname not in src_binders:
            src_binders[bname] = read_binder(sf.BND3, str(DSR_SFX / bname))
        src_entry = next(
            f for f in src_binders[bname].Files
            if ntpath.basename(str(f.Name)).lower() == spec["src_name"].lower()
        )

        ffx_id = int(spec["id"])
        ffx_name = f"f{ffx_id:08d}.ffx"
        src_ffx = WORK_DIR / f"src_{spec['src_name']}"
        src_xml = WORK_DIR / f"src_{spec['src_name']}.xml"
        out_xml = WORK_DIR / f"{ffx_name}.xml"
        out_ffx = WORK_DIR / ffx_name

        for p in (src_ffx, src_xml, out_xml, out_ffx):
            p.unlink(missing_ok=True)

        src_ffx.write_bytes(bytes(src_entry.Bytes.ToArray()))
        subprocess.run([str(WITCHY_EXE), "--passive", str(src_ffx)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert src_xml.is_file(), f"WitchyBND failed to decompile {src_ffx}"

        tree = ET.parse(src_xml)
        root = tree.getroot()

        # CRITICAL: Update BOTH <filename> and <RootFXNode><EffectID> to the new FFX ID!
        fn_el = root.find("filename")
        assert fn_el is not None, f"Missing <filename> in {src_xml}"
        fn_el.text = ffx_name
        eid_el = root.find("./RootFXNode/EffectID")
        assert eid_el is not None, f"Missing <RootFXNode><EffectID> in {src_xml}"
        eid_el.text = str(ffx_id)

        tune_stats = TUNERS[spec["role"]](root)
        tree.write(out_xml, encoding="utf-8", xml_declaration=True)

        subprocess.run([str(WITCHY_EXE), "--passive", str(out_xml)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert out_ffx.is_file() and out_ffx.stat().st_size > 100, f"WitchyBND failed to compile {out_xml}"

        # Hard round-trip verification: decompile compiled binary and assert EffectID == ffx_id!
        rt_ffx = WORK_DIR / f"rt_{ffx_name}"
        rt_xml = WORK_DIR / f"rt_{ffx_name}.xml"
        rt_xml.unlink(missing_ok=True)
        shutil.copy2(out_ffx, rt_ffx)
        subprocess.run([str(WITCHY_EXE), "--passive", str(rt_ffx)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        assert rt_xml.is_file(), f"Round-trip XML missing for {out_ffx}"
        rt_root = ET.parse(rt_xml).getroot()
        got_eid = rt_root.findtext("./RootFXNode/EffectID")
        assert got_eid == str(ffx_id), f"FXR1 EffectID mismatch for {ffx_name}: got {got_eid!r}, expected {ffx_id}"

        built[ffx_name] = {
            "id": ffx_id,
            "verified_internal_effect_id": int(got_eid),
            "entry_id": spec["entry_id"],
            "role": spec["role"],
            "src": spec["src_name"],
            "bytes": out_ffx.stat().st_size,
            "path": str(out_ffx),
            "tune": tune_stats,
        }

    for b in src_binders.values():
        b.Dispose()

    # Pack into vanilla CommonEffects using SoulsFormats.BND3 (exact c3160/c5800 pattern!)
    bnd = read_binder(sf.BND3, str(DSR_SFX / "FRPG_SfxBnd_CommonEffects.ffxbnd.dcx"))
    existing_ids = {int(f.ID) for f in bnd.Files}
    for spec in FFX_SPECS:
        ffx_id = int(spec["id"])
        ffx_name = f"f{ffx_id:08d}.ffx"
        bid = int(spec["entry_id"])
        assert bid not in existing_ids, f"CommonEffects entry_id collision: {bid}"
        raw = (WORK_DIR / ffx_name).read_bytes()
        assert raw[:4] == b"FXR\x00"
        bpath = f"N:\\FRPG\\data\\Sfx\\OutputData\\Main\\Effect_x64\\{ffx_name}"
        nf = sf.BinderFile(sf.Binder.FileFlags.Flag1, bid, bpath, to_memory(net_bytes(raw)))
        bnd.Files.Add(nf)

    sorted_files = sorted(list(bnd.Files), key=lambda f: int(f.ID))
    bnd.Files.Clear()
    for f in sorted_files:
        bnd.Files.Add(f)

    OUT_SFXBND.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = OUT_SFXBND.with_suffix(".dcx.tmp")
    bnd.Write(str(tmp_out))
    bnd.Dispose()
    tmp_out.replace(OUT_SFXBND)

    # Readback verify via SoulsFormats.BND3
    chk = read_binder(sf.BND3, str(OUT_SFXBND))
    chk_ids = [int(f.ID) for f in chk.Files]
    assert chk_ids == sorted(chk_ids), "CommonEffects BND3 entries not sorted by ID!"
    chk_by_id = {int(f.ID): f for f in chk.Files}
    for spec in FFX_SPECS:
        bid = int(spec["entry_id"])
        fn = f"f{int(spec['id']):08d}.ffx"
        assert bid in chk_by_id
        ef = chk_by_id[bid]
        assert ntpath.basename(str(ef.Name)).lower() == fn
        assert bytes(ef.Bytes.ToArray())[:4] == b"FXR\x00"
    total_files = int(chk.Files.Count)
    chk.Dispose()

    return {
        "out_sfxbnd": str(OUT_SFXBND),
        "sfxbnd_bytes": OUT_SFXBND.stat().st_size,
        "total_entries": total_files,
        "added_ffx": built,
    }


def patch_tae_aura() -> dict:
    """Inject TAE Event 100/109 aura spawns into anim 0 (Idle) and Event 101/110 extinguish into
    death anims 2200..2203 + corpse 2250..2253 of poc_mod/files/chr/c3910.anibnd.dcx."""
    from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory

    load_soulsformats()
    from SoulsFormats import BND3, TAE

    assert ANIBND_PATH.is_file(), f"Missing {ANIBND_PATH}"
    bnd = read_binder(BND3, str(ANIBND_PATH))
    tentry = next(f for f in bnd.Files if ntpath.basename(str(f.Name)).lower() == "c3910.tae")
    tae = read_file(TAE, tentry.Bytes)

    def make_ev(start: float, end: float, etype: int, params: bytes):
        return TAE.Event(float(start), float(end), int(etype), 0, net_bytes(params), False)

    by_id = {int(a.ID): a for a in tae.Animations}
    assert 0 in by_id, "Missing anim 0 in c3910.tae"

    # Remove any prior aura events (idempotent)
    for aid in (0, 2200, 2201, 2202, 2203, 2250, 2252, 2253):
        if aid not in by_id:
            continue
        anim = by_id[aid]
        rem = [ev for ev in anim.Events if int(ev.Type) in (100, 101, 109, 110)]
        for ev in rem:
            anim.Events.Remove(ev)

    # Anim 0 (Idle): spawn all 5 persistent aura layers at t=0.0..0.1s
    a0 = by_id[0]
    for etype, ffx_id, dmy_id, slot_id in TAE_AURA_LAYERS:
        a0.Events.Add(make_ev(0.0, 0.1, etype, struct.pack("<iii", ffx_id, dmy_id, slot_id)))

    # Death anims 2200..2203 + corpse safety 2250..2253: cleanly extinguish every slot
    extinguished_anims = []
    for aid in (2200, 2201, 2202, 2203, 2250, 2252, 2253):
        if aid not in by_id:
            continue
        anim = by_id[aid]
        t0, t1 = (0.40, 0.50) if aid < 2250 else (0.0, 0.0333)
        for etype, _, _, slot_id in TAE_AURA_LAYERS:
            stop_type = 101 if etype == 100 else 110
            anim.Events.Add(make_ev(t0, t1, stop_type, struct.pack("<i", slot_id)))
        extinguished_anims.append(aid)

    tae_written = tae.Write()
    tentry.Bytes = to_memory(tae_written)
    files_sorted = sorted(list(bnd.Files), key=lambda f: int(f.ID))
    bnd.Files.Clear()
    for f in files_sorted:
        bnd.Files.Add(f)

    tmp_ani = ANIBND_PATH.with_suffix(".dcx.tmp")
    bnd.Write(str(tmp_ani))
    bnd.Dispose()
    tmp_ani.replace(ANIBND_PATH)

    # Readback verify
    rb = read_binder(BND3, str(ANIBND_PATH))
    rte = next(f for f in rb.Files if ntpath.basename(str(f.Name)).lower() == "c3910.tae")
    rtae = read_file(TAE, rte.Bytes)
    r0 = next(a for a in rtae.Animations if int(a.ID) == 0)
    r0_evs = [
        (int(ev.Type), struct.unpack("<iii", bytes(ev.GetParameterBytes(False))[:12]))
        for ev in r0.Events if int(ev.Type) in (100, 109)
    ]
    rb.Dispose()
    assert len(r0_evs) == len(TAE_AURA_LAYERS), f"Expected {len(TAE_AURA_LAYERS)} aura events in anim 0, got {r0_evs}"
    return {
        "anibnd": str(ANIBND_PATH),
        "anim0_aura_events": r0_evs,
        "death_extinguish_anims": extinguished_anims,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--patch-tae", action="store_true")
    ap.add_argument("--tae-only", action="store_true")
    args = ap.parse_args()

    res = {}
    if not args.tae_only:
        res["common_effects"] = build_common_effects()
    if args.patch_tae or args.tae_only:
        res["tae_aura"] = patch_tae_aura()

    summary_path = WORK_DIR.parent / "aura_vfx_summary.json"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
