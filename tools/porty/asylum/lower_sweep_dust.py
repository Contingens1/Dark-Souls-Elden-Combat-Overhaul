"""Build the right sweep height trial from its unmodified animation and map SFX."""
import argparse
import math
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from sfbridge import load_soulsformats, read_binder, read_file, net_bytes, to_memory

ap = argparse.ArgumentParser(description=__doc__)
for arg in ("in", "out", "sfx", "sf-dir", "witchy"):
    ap.add_argument("--" + arg, type=lambda s: Path(s).resolve(), required=True)
ap.add_argument("--extreme", action="store_true", help="Suppress particle travel and shrink particles for visual diagnosis")
ap.add_argument("--particle-scale", type=float, help="Base particle size multiplier in extreme mode (default 0.10)")
ap.add_argument("--normal-combat", action="store_true", help="Tune all hammer dust and the seated landing")
args = vars(ap.parse_args())
if args["particle_scale"] is not None and (args["normal_combat"] or not args["extreme"] or not 0 < args["particle_scale"] <= 1):
    ap.error("--particle-scale requires --extreme and a value in (0, 1]")
particle_scale = args["particle_scale"] or 0.10
sf = load_soulsformats(str(args["sf_dir"]))
sfx = read_binder(sf.BND3, str(args["sfx"]))
anim = read_binder(sf.BND3, str(args["in"]))
def compile_effect(tmp, source_id, clone, scale, flatten, child_remap=None):
    stem = f"f{source_id:07d}"
    source = next(f for f in sfx.Files if str(f.Name).endswith(stem + ".ffx"))
    name = str(source.Name).replace(stem, f"f{clone}")
    if any(str(f.Name).lower() == name.lower() for f in sfx.Files):
        raise ValueError(f"Clone ID {clone} already used")
    original = tmp / f"{stem}.ffx"
    original.write_bytes(bytes(source.Bytes.ToArray()))

    def convert(path):
        subprocess.run([str(args["witchy"]), "-p", str(path)], check=True)

    convert(original)
    tree = ET.parse(str(original) + ".xml")
    ET.register_namespace("xsi", "http://www.w3.org/2001/XMLSchema-instance")
    root = tree.getroot()
    root.find("filename").text = f"f{clone}.ffx"
    root_node = root.find("RootFXNode")
    root_node.find("EffectID").text = str(clone)
    if child_remap:
        old, new = child_remap
        children = [node for node in root.findall(".//EffectID") if node.text == str(old)]
        assert len(children) == 1
        children[0].text = str(new)
    elif flatten:
        field_type = "{http://www.w3.org/2001/XMLSchema-instance}type"
        emitter_count = {12232: 5, 12237: 4}[source_id]
        zero_fields = ("EmitterSizeY", "EmitterSpeed", "Gravity")
        for field in zero_fields:
            nodes = root.findall(f".//{field}")
            assert len(nodes) == emitter_count
            for node in nodes:
                node.clear()
                node.set(field_type, "ConstFloat")
                node.set("Value", "0")
        for field in ("Scale1X", "Scale1Y", "Scale1Z"):
            for node in root.findall(f".//{field}"):
                if "Base" in node.attrib:
                    node.set("Base", str(float(node.get("Base")) * scale))
    else:
        heights = root.findall(".//EmitterSizeY")
        assert len(heights) == 4
        for height in heights:
            for tick in [height, *height.findall("./Ticks/FloatTick")]:
                if "Value" in tick.attrib:
                    tick.set("Value", str(float(tick.get("Value")) * 0.25))

    effect = tmp / f"f{clone}.ffx"
    xml = Path(str(effect) + ".xml")
    tree.write(xml, encoding="utf-8", xml_declaration=True)
    convert(xml)
    payload = effect.read_bytes()
    assert payload.startswith(b"FXR")
    convert(effect)
    decoded = ET.parse(xml)
    assert decoded.findtext("RootFXNode/EffectID") == str(clone)
    if flatten and not child_remap:
        for field in zero_fields:
            assert [float(n.get("Value")) for n in decoded.findall(f".//{field}")] == [0] * emitter_count
        for field in ("Scale1X", "Scale1Y", "Scale1Z"):
            expected = [float(n.get("Base")) for n in root.findall(f".//{field}") if n.get("Base") is not None]
            actual = [float(n.get("Base")) for n in decoded.findall(f".//{field}") if n.get("Base") is not None]
            assert all(math.isclose(a, b, rel_tol=1e-6) for a, b in zip(actual, expected, strict=True))
    if child_remap:
        assert sum(n.text == str(new) for n in decoded.findall(".//EffectID")) == 1
    used = {int(f.ID) for f in sfx.Files}
    entry_id = next(i for i in range(100000) if i not in used)
    sfx.Files.Add(sf.BinderFile(source.Flags, entry_id, name, to_memory(net_bytes(payload))))
    print(f"Compiled effect {source_id} -> {clone} (binder ID {entry_id})")


hammer_light = 200009237
hammer_heavy = 200009238
landing = 200009239
jump_hammer_wrapper = 200009240
args["out"].mkdir(parents=True, exist_ok=True)
with TemporaryDirectory(dir=args["out"]) as tmp:
    tmp = Path(tmp)
    if args["normal_combat"]:
        compile_effect(tmp, 12237, hammer_light, 0.25, True)
        compile_effect(tmp, 12237, hammer_heavy, 0.40, True)
        compile_effect(tmp, 12232, landing, 0.40, True)
        compile_effect(tmp, 12238, jump_hammer_wrapper, 0.25, False, (12237, hammer_light))
    else:
        compile_effect(tmp, 12237, hammer_light, particle_scale, args["extreme"])

entry = next(f for f in anim.Files if int(f.ID) == 3000000)
tae = read_file(sf.TAE, entry.Bytes)
expected = (
    {3000: 2, 3001: 2, 3002: 7, 3003: 6, 3004: 7, 3005: 7, 3006: 2,
     3007: 3, 3008: 1, 3010: 2, 3011: 6, 3012: 2, 3013: 2, 3014: 3}
    if args["normal_combat"] else {3002: 7}
)
counts = {}
for attack in tae.Animations:
    attack_id = int(attack.ID)
    if attack_id not in expected:
        continue
    replacements = {12237: hammer_heavy if attack_id == 3006 else hammer_light}
    if attack_id == 3007:
        replacements[12238] = jump_hammer_wrapper
    if attack_id == 3008:
        replacements[12232] = landing
    for event in attack.Events:
        if int(event.Type) != 96:
            continue
        raw = bytes(event.GetParameterBytes(False))
        effect_id = struct.unpack_from("<i", raw)[0]
        if effect_id not in replacements:
            continue
        event.SetParameterBytes(False, net_bytes(struct.pack("<i", replacements[effect_id]) + raw[4:]))
        counts[attack_id] = counts.get(attack_id, 0) + 1
assert counts == expected, counts
entry.Bytes = to_memory(tae.Write())
for folder, filename, binder in (("chr",args["in"].name,anim),("sfx",args["sfx"].name,sfx)):
    dst = args["out"] / folder / filename
    dst.parent.mkdir(exist_ok=True, parents=True)
    binder.Write(str(dst))
    assert read_binder(sf.BND3, str(dst)).Files.Count == binder.Files.Count
print(f"Retargeted dust events by animation: {counts}")
