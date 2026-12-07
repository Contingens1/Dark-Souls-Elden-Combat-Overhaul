"""Build a local Avatar-only Stray Demon test using the released Asylum port as a donor."""

from __future__ import annotations

import argparse
import hashlib
import json
import ntpath
import struct
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from apply_battle import Binder, ENTRY_ID, ENTRY_NAME, SOURCE, VANILLA_AI, compile_battle, entries

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from porty_common import load_soulsformats, open_param, read_binder, read_file, row_cells
from sfbridge import net_bytes, to_memory
from gwyn_phase2 import edit_row

ANIM = Path("chr/c2230.anibnd.dcx")
GAMEPARAM = Path("param/GameParam/GameParam.parambnd.dcx")
BATTLE = Path("script/m18_01_00_00.luabnd.dcx")
SFX = Path("sfx/FRPG_SfxBnd_m18_01.ffxbnd.dcx")
DONOR = {3000: 3000, 3001: 3001, 3002: 3002, 3004: 3007, 3005: 3008, 3010: 3010, 3011: 3011, 3012: 3012}
RETARGETED = {3000, 3001, 3004}
AS_IS = {3002, 3003, 3006, 3007}
SOURCE_BEHAVIOR_BASE = 222320000
TARGET_BEHAVIOR_BASE = 222300000
JUDGE_OFFSET = 500
FIRST_ATTACK_ROW = 223050
MODES = ("mixed", *(f"action{i}" for i in range(1, 9)))


def memory(data: bytes):
    return to_memory(net_bytes(data))


def filenames(binder):
    return {ntpath.basename(str(file.Name)).lower(): file for file in binder.Files}


def clip_name(slot):
    return f"a00_{slot:04}.hkx"


def attack_events(anim):
    for event in anim.Events:
        if int(event.Type) == 1:
            data = bytes(event.GetParameterBytes(False))
            yield event, data, struct.unpack_from("<i", data, 8)[0]


def has_effect(event, effect):
    return int(event.Type) == 96 and struct.unpack_from("<i", bytes(event.GetParameterBytes(False)))[0] == effect


def signature(anim):
    return (
        str(anim.AnimFileName), anim.AnimFileReference, int(anim.Unknown1), int(anim.Unknown2),
        [(int(e.Type), int(e.Unk04), float(e.StartTime), float(e.EndTime), bytes(e.GetParameterBytes(False)))
         for e in anim.Events],
        [(int(g.EventType), list(g.Indices)) for g in anim.EventGroups],
    )


def clone_event(sf, event):
    return sf.TAE.Event(float(event.StartTime), float(event.EndTime), int(event.Type), int(event.Unk04),
                        event.GetParameterBytes(False), False)


def clone_tae(sf, source, slot):
    anim = sf.TAE.Animation(slot, False, int(source.Unknown1), int(source.Unknown2), f"a00_{slot:04}.HKXwin")
    for event in source.Events:
        anim.Events.Add(clone_event(sf, event))
    for group in source.EventGroups:
        added = sf.TAE.EventGroup(group.EventType)
        for index in group.Indices:
            added.Indices.Add(index)
        anim.EventGroups.Add(added)
    if any(int(event.Type) in (2, 5) for event in anim.Events):
        raise ValueError(f"{slot}: donor contains unhandled bullet or common attack behavior")
    return anim


def apply_anim(sf, base, donor, clips, sfx, out):
    src_files = filenames(read_binder(sf.BND3, str(donor)))
    binder = read_binder(sf.BND3, str(base))
    original = filenames(binder)
    tae_entry = original["c2230.tae"]
    tae = read_file(sf.TAE, tae_entry.Bytes)
    receiver = {int(anim.ID): anim for anim in tae.Animations}
    donor_tae = read_file(sf.TAE, src_files["c2232.tae"].Bytes)
    donors = {int(anim.ID): anim for anim in donor_tae.Animations}
    target_ids = {int(entry.ID) for entry in binder.Files}

    dust = filenames(read_binder(sf.BND3, str(sfx)))
    if any(f"f{effect}.ffx" not in dust for effect in (200009237, 200009239, 200009240)):
        raise ValueError(f"{sfx}: missing accepted Asylum dust")

    old_anim = {slot: signature(anim) for slot, anim in receiver.items() if slot not in DONOR}
    old_hkx = {clip_name(slot): bytes(original[clip_name(slot)].Bytes.ToArray()) for slot in AS_IS}
    behavior_judges = set()
    for slot, source in DONOR.items():
        name = clip_name(slot)
        if slot >= 3010 and (slot in receiver or slot in target_ids or name in original):
            raise ValueError(f"{base}: animation ID or name already used ({slot}, {name})")
        anim = clone_tae(sf, donors[source], slot)
        if slot == 3002:
            # Keep Stray's impact pulse while de-cluttering the accompanying weapon dust.
            impact = [e for e in receiver[slot].Events if has_effect(e, 12235)]
            for event in impact:
                anim.Events.Add(clone_event(sf, event))
        for event, raw, judge in attack_events(anim):
            behavior_judges.add(judge)
            event.SetParameterBytes(False, net_bytes(raw[:8] + struct.pack("<i", judge + JUDGE_OFFSET) + raw[12:]))
        receiver[slot] = anim

        if slot in RETARGETED:
            original[name].Bytes = memory((clips / name).read_bytes())
        elif slot == 3005:
            original[name].Bytes = src_files[clip_name(source)].Bytes
        elif slot >= 3010:
            template = original[clip_name(3000)]
            path = ntpath.join(ntpath.dirname(str(template.Name)), name)
            entry = sf.BinderFile(template.Flags, slot, path, src_files[clip_name(source)].Bytes)
            index = next((i for i, current in enumerate(binder.Files) if int(current.ID) > slot), binder.Files.Count)
            binder.Files.Insert(index, entry)

    tae.Animations.Clear()
    for slot in sorted(receiver):
        tae.Animations.Add(receiver[slot])
    tae_entry.Bytes = to_memory(tae.Write())
    out.parent.mkdir(parents=True, exist_ok=True)
    binder.Write(str(out))

    roundtrip = read_binder(sf.BND3, str(out))
    ids = [int(file.ID) for file in roundtrip.Files]
    if ids != sorted(set(ids)):
        raise ValueError(f"{out}: expected unique animation binder entries in ID order")
    written = filenames(roundtrip)
    final = read_file(sf.TAE, written["c2230.tae"].Bytes)
    parsed = {int(anim.ID): anim for anim in final.Animations}
    if set(parsed) != set(receiver) or any(signature(parsed[slot]) != value for slot, value in old_anim.items()):
        raise ValueError("An animation outside the port changed on round-trip")
    if any(bytes(written[name].Bytes.ToArray()) != data for name, data in old_hkx.items()):
        raise ValueError("A preserved HKX changed on round-trip")
    for slot in DONOR:
        current = parsed[slot]
        if signature(current) != signature(receiver[slot]):
            raise ValueError(f"{slot}: TAE round-trip mismatch")
        print(f"TAE {slot}: hit judges {[judge for _, _, judge in attack_events(current)]}")
    return sorted(behavior_judges)


def clone_row(sf, source, new_id):
    row = sf.PARAM.Row(source)
    row.ID = new_id
    row.Name = f"Stray Avatar POC ({int(source.ID)})"
    return row


def insert_row(table, existing, row):
    new_id = int(row.ID)
    if new_id in existing:
        current = existing[new_id]
        if str(current.Name) != str(row.Name) or row_cells(current) != row_cells(row):
            raise ValueError(f"Param row {new_id} already exists with different data")
        return
    index = next((i for i, current in enumerate(table.Rows) if int(current.ID) > new_id), table.Rows.Count)
    table.Rows.Insert(index, row)


def apply_params(sf, base, judges, out):
    binder = read_binder(sf.BND3, str(base))
    atk_file, attack = open_param(sf, binder, "AtkParam_Npc", "AtkParam")
    beh_file, behavior = open_param(sf, binder, "BehaviorParam", "BehaviorParam")
    behavior_rows = {int(row.ID): row for row in behavior.Rows}
    attack_rows = {int(row.ID): row for row in attack.Rows}
    original_behavior = {id: row_cells(row) for id, row in behavior_rows.items()}
    original_attack = {id: row_cells(row) for id, row in attack_rows.items()}
    output_rows = {}
    for index, judge in enumerate(judges):
        source_id = SOURCE_BEHAVIOR_BASE + judge
        behavior_src = behavior_rows[source_id]
        source = original_behavior[source_id]
        if source["refType"] != "0":
            raise ValueError(f"Behavior {source_id} is not a melee attack")
        attack_id = FIRST_ATTACK_ROW + index
        attack_src = attack_rows[int(source["refId"])]
        attack_row = clone_row(sf, attack_src, attack_id)
        attack_values = original_attack[int(attack_src.ID)]
        for hit in range(4):
            part1, part2 = f"hit{hit}_DmyPoly1", f"hit{hit}_DmyPoly2"
            if (attack_values[part1], attack_values[part2]) == ("11", "12"):
                edit_row(attack_row, {part1: 10, part2: 11})
            elif "12" in (attack_values[part1], attack_values[part2]):
                raise ValueError(f"{attack_src.ID}: unsupported use of Asylum's weapon dummy 12")
        new_judge = JUDGE_OFFSET + judge
        behavior_id = TARGET_BEHAVIOR_BASE + new_judge
        row = clone_row(sf, behavior_src, behavior_id)
        edit_row(row, {"refId": attack_id, "variationId": 22300, "behaviorJudgeId": new_judge})
        insert_row(attack, attack_rows, attack_row)
        insert_row(behavior, behavior_rows, row)
        output_rows[behavior_id] = attack_id
    atk_file.Bytes = to_memory(attack.Write())
    beh_file.Bytes = to_memory(behavior.Write())
    out.parent.mkdir(parents=True, exist_ok=True)
    binder.Write(str(out))

    written = read_binder(sf.BND3, str(out))
    _, atk = open_param(sf, written, "AtkParam_Npc", "AtkParam")
    _, beh = open_param(sf, written, "BehaviorParam", "BehaviorParam")
    actual_attack = {int(row.ID): row_cells(row) for row in atk.Rows}
    actual_behavior = {int(row.ID): row_cells(row) for row in beh.Rows}
    for actual, original, added in ((actual_attack, original_attack, set(output_rows.values())),
                                    (actual_behavior, original_behavior, set(output_rows))):
        if set(actual) != set(original) | added or any(actual[id] != value for id, value in original.items()):
            raise ValueError("An existing param row changed")
    for id, attack_id in output_rows.items():
        if int(actual_behavior[id]["refId"]) != attack_id:
            raise ValueError(f"Behavior {id} points to the wrong attack")
    print(f"Added behavior and attack pairs: {output_rows}")


def apply_ai(base, out, mode):
    binder = Binder.from_path(base)
    matches = [e for e in binder.entries if e.entry_id == ENTRY_ID or e.name.lower() == ENTRY_NAME]
    if len(matches) != 1 or (matches[0].entry_id, matches[0].name.lower()) != (ENTRY_ID, ENTRY_NAME):
        raise ValueError(f"{base}: ambiguous Stray AI")
    entry = matches[0]
    original = bytes(entry.data)
    phase1 = compile_battle(SOURCE.read_text(encoding="ascii"))
    source = Path(__file__).with_name("avatar_battle.lua").read_text(encoding="ascii")
    if mode.startswith("action"):
        source = source.replace("local isolatedAction = nil", f"local isolatedAction = {mode[6:]}", 1)
    elif mode == "production":
        source = source.replace("local includeOriginal = false", "local includeOriginal = true", 1)
    replacement = compile_battle(source)
    if original not in (phase1, replacement) and hashlib.sha256(original).hexdigest() != VANILLA_AI:
        raise ValueError(f"{base}: unexpected existing Stray battle AI")
    entry.data = replacement
    out.parent.mkdir(parents=True, exist_ok=True)
    binder.write(out)
    if entries(Binder.from_path(out)) != entries(binder):
        raise ValueError(f"{mode}: LUA round-trip mismatch")


def prepare(root, clips, out, sf_dir):
    preset_dir = root / "dist/mods/bossy_nightreign"
    with (preset_dir / "config_test_all.toml").open("rb") as file:
        preset = tomllib.load(file)
    paths = preset["extension"]["mod_loader"]["mods"]
    active = {mod["name"]: (preset_dir / mod["path"]).resolve() for mod in paths if mod["enabled"]}
    params = active.pop("bosses_param")
    ports = active["porty_er"]
    dll = (preset_dir / preset["modengine"]["external_dlls"][0]).resolve(strict=True)
    launcher = (root.parent / "toolsy/ModEngine2/modengine2_launcher.exe").resolve(strict=True)
    sf = load_soulsformats(str(sf_dir))
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as folder:
        stage = Path(folder)
        judges = apply_anim(sf, active["stray_c2230"] / ANIM, ports / "chr/c2232.anibnd.dcx", clips, ports / SFX,
                            stage / "shared" / ANIM)
        apply_params(sf, params / GAMEPARAM, judges, stage / "shared" / GAMEPARAM)
        for mode in MODES:
            apply_ai(ports / BATTLE, stage / mode / BATTLE, mode)
            mods = [("bosses_param", out / "shared"), ("avatar_ai", out / mode), *active.items()]
            config = [
                "[modengine]", "debug = false", f"external_dlls = [{json.dumps(dll.as_posix())}]", "",
                "[extension.mod_loader]", "enabled = true", "loose_params = false", "mods = [",
            ]
            for name, path in mods:
                config.append(f"    {{ enabled = true, name = {json.dumps(name)}, path = {json.dumps(path.as_posix())} }},")
            config.extend(("]", "", "[extension.scylla_hide]", "enabled = false", ""))
            (stage / f"{mode}.toml").write_text("\n".join(config), encoding="utf-8")
        bat = Path(__file__).with_name("launch_avatar_test.bat").read_text(encoding="ascii")
        (stage / "launch_avatar_test.bat").write_text(bat.replace("@MODENGINE@", str(launcher)), encoding="ascii",
                                                      newline="\r\n")
        for built in sorted(stage.rglob("*")):
            if built.is_file():
                target = out / built.relative_to(stage)
                target.parent.mkdir(parents=True, exist_ok=True)
                built.replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="root", type=Path, required=True, help="Checkout holding dist and local assets")
    parser.add_argument("--clips", type=Path, required=True, help="Directory holding the retargeted clips")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    prepare(root, args.clips.resolve(), args.out.resolve(), root / "work/scratch/sf/pub")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
