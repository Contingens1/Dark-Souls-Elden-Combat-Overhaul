"""Compare the existing weapon-shaft capsules against a 0.4 m radius in both Stray combos."""

from __future__ import annotations

import argparse
import json
import math
import ntpath
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from prepare_avatar_poc import (
    ANIM, BATTLE, GAMEPARAM, TARGET_BEHAVIOR_BASE, attack_events, edit_row, filenames,
    load_soulsformats, open_param, read_binder, read_file, row_cells, to_memory,
)

COMBO_SLOTS = (3000, 3010, 3002, 3011, 3012)
BASE_PARAMS = "bosses_param"
RADIUS = 0.4


def loaded(mods, relative):
    return next(Path(mod["path"]) / relative for mod in mods
                if mod["enabled"] and (Path(mod["path"]) / relative).is_file())


def params_by_id(param):
    return {int(row.ID): row for row in param.Rows}


def widen_shafts(sf, base, anim_path, out):
    binder = read_binder(sf.BND3, str(base))
    atk_file, attack = open_param(sf, binder, "AtkParam_Npc", "AtkParam")
    _, behavior = open_param(sf, binder, "BehaviorParam", "BehaviorParam")
    behaviors = params_by_id(behavior)
    attacks = params_by_id(attack)
    original_rows = {row_id: row_cells(row) for row_id, row in attacks.items()}
    effects = filenames(read_binder(sf.BND3, str(anim_path)))
    tae = read_file(sf.TAE, effects["c2230.tae"].Bytes)
    anims = {int(anim.ID): anim for anim in tae.Animations}
    expected = {}
    for slot in COMBO_SLOTS:
        shaft_hits = []
        for _, _, judge in attack_events(anims[slot]):
            behavior_row = row_cells(behaviors[TARGET_BEHAVIOR_BASE + judge])
            if behavior_row["refType"] != "0":
                raise ValueError(f"{slot}: expected a melee behavior")
            hit_id = int(behavior_row["refId"])
            values = original_rows[hit_id]
            for hit in range(4):
                points = (values[f"hit{hit}_DmyPoly1"], values[f"hit{hit}_DmyPoly2"])
                if points != ("20", "21"):
                    continue
                field = f"hit{hit}_Radius"
                if not any(math.isclose(float(values[field]), value, abs_tol=1e-6) for value in (0.2, 0.3)):
                    raise ValueError(f"{slot}: expected the original shaft radius")
                shaft_hits.append((hit_id, field))
        if len(shaft_hits) != 1:
            raise ValueError(f"{slot}: expected one shaft capsule, got {shaft_hits}")
        hit_id, field = shaft_hits[0]
        if hit_id in expected:
            raise ValueError(f"{slot}: shared attack row {hit_id}")
        edit_row(attacks[hit_id], {field: RADIUS})
        expected[hit_id] = field
        print(f"{slot}: AtkParam_Npc {hit_id} / {field}: {float(original_rows[hit_id][field]):.2f} -> {RADIUS:.2f} m")

    atk_file.Bytes = to_memory(attack.Write())
    out.parent.mkdir(parents=True, exist_ok=True)
    binder.Write(str(out))
    original = read_binder(sf.BND3, str(base))
    rebuilt = read_binder(sf.BND3, str(out))
    old_entries = [(int(f.ID), str(f.Name), f.Flags, bytes(f.Bytes.ToArray())) for f in original.Files]
    new_entries = [(int(f.ID), str(f.Name), f.Flags, bytes(f.Bytes.ToArray())) for f in rebuilt.Files]
    changed = [ntpath.basename(a[1]).lower() for a, b in zip(old_entries, new_entries) if a != b]
    if (len(old_entries) != len(new_entries) or any(a[:3] != b[:3] for a, b in zip(old_entries, new_entries))
            or changed != ["atkparam_npc.param"]):
        raise ValueError(f"Expected only AtkParam_Npc data to change, got {changed}")
    _, parsed = open_param(sf, rebuilt, "AtkParam_Npc", "AtkParam")
    actual_rows = {row_id: row_cells(row) for row_id, row in params_by_id(parsed).items()}
    if actual_rows.keys() != original_rows.keys():
        raise ValueError("Attack row IDs changed")
    for row_id, old in original_rows.items():
        current = actual_rows[row_id]
        diff = [field for field in old if old[field] != current[field]]
        if diff != ([expected[row_id]] if row_id in expected else []):
            raise ValueError(f"Unexpected changes in attack row {row_id}: {diff}")
        if diff and not math.isclose(float(current[diff[0]]), RADIUS, abs_tol=1e-6):
            raise ValueError(f"Unexpected radius in attack row {row_id}")


def read_config(path):
    source = path.read_text(encoding="utf-8")
    config = tomllib.loads(source)
    return source, config["extension"]["mod_loader"]["mods"]


def build(phase, out, launcher, sf_dir):
    shortened = phase / "combo_range/short"
    anim = (shortened / ANIM).resolve(strict=True)
    modes = [(name, *read_config(phase / "poc_mod" / f"{action}.toml"))
             for name, action in (("pair", "action7"), ("triple", "action8"))]
    common_param = loaded(modes[0][2], GAMEPARAM)
    if any(loaded(mods, GAMEPARAM) != common_param for _, _, mods in modes):
        raise ValueError("Expected both combos to start from the same GameParam")

    out.mkdir(parents=True, exist_ok=True)
    wider = out / "wide"
    with TemporaryDirectory(dir=out) as folder:
        staged = Path(folder) / GAMEPARAM
        widen_shafts(load_soulsformats(str(sf_dir)), common_param, anim, staged)
        destination = wider / GAMEPARAM
        destination.parent.mkdir(parents=True, exist_ok=True)
        staged.replace(destination)

    anchor = "mods = [\n"
    for name, source, original in modes:
        if source.count(anchor) != 1:
            raise ValueError(f"{name}: unexpected test config")
        for flag, params in (("a", common_param), ("b", wider / GAMEPARAM)):
            overlays = [("shaft_trial_params", wider)] if flag == "b" else []
            overlays.append(("short_combo_lunge", shortened))
            lines = "".join(f'    {{ enabled = true, name = "{key}", path = {json.dumps(path.as_posix())} }},\n'
                            for key, path in overlays)
            content = source.replace(anchor, anchor + lines, 1)
            mods = tomllib.loads(content)["extension"]["mod_loader"]["mods"]
            if (loaded(mods, ANIM) != anim or loaded(mods, BATTLE) != loaded(original, BATTLE)
                    or loaded(mods, GAMEPARAM) != params):
                raise ValueError(f"{name}/{flag}: test inputs do not match")
            (out / f"{name}_{flag}.toml").write_text(content, encoding="utf-8")
    bat = [
        "@echo off", "setlocal", 'cd /d "%~dp0"',
        "echo 1. Dwa ciosy - dotychczasowe drzewce", "echo 2. Dwa ciosy - drzewce 0,4 m",
        "echo 3. Trzy ciosy - dotychczasowe drzewce", "echo 4. Trzy ciosy - drzewce 0,4 m",
        'choice /c 1234 /n /m "Wybierz probe: "',
        "if errorlevel 255 exit /b 2", "if not errorlevel 1 exit /b 2",
        'if errorlevel 4 (set "mode=triple_b" & goto run)',
        'if errorlevel 3 (set "mode=triple_a" & goto run)',
        'if errorlevel 2 (set "mode=pair_b" & goto run)',
        'set "mode=pair_a"', ":run", f'"{launcher}" -t dsr -c "%~dp0%mode%.toml"', "exit /b %errorlevel%", "",
    ]
    (out / "launch_shaft_test.bat").write_text("\n".join(bat), encoding="utf-8", newline="\r\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="phase", type=Path, required=True, help="Local Stray phase2 artifacts")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--launcher", type=Path, required=True)
    parser.add_argument("--sf-dir", type=Path, required=True)
    args = parser.parse_args()
    build(args.phase.resolve(), args.out.resolve(), args.launcher.resolve(strict=True), args.sf_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
