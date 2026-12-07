"""Build separate tests for Stray's body capsule and the two damage events of its landing."""

from __future__ import annotations

import argparse
import json
import math
import ntpath
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

from prepare_avatar_poc import (
    ANIM, BATTLE, GAMEPARAM, attack_events, edit_row, filenames, load_soulsformats, open_param,
    read_binder, read_file, row_cells, signature, to_memory,
)
from prepare_combo_range_test import snapshot
from prepare_shaft_test import loaded, params_by_id, read_config

STRAY_NPC = 223000
SIT_ANIM = 3005
CONTACT = 680
WAVE = 681
TEST_RADIUS = 3.75
WAVE_DELAY = 0.10


def verify_binder(sf, before, out, file_name):
    rebuilt = read_binder(sf.BND3, str(out))
    after = snapshot(rebuilt)
    if len(before) != len(after) or any(a[:3] != b[:3] for a, b in zip(before, after)):
        raise ValueError(f"{out}: binder entries or their metadata changed")
    changed = [ntpath.basename(a[1]).lower() for a, b in zip(before, after) if a != b]
    if changed != [file_name]:
        raise ValueError(f"{out}: expected only {file_name} to change, got {changed}")
    return rebuilt


def expand_capsule(sf, base, out):
    binder = read_binder(sf.BND3, str(base))
    original = snapshot(binder)
    entry, npc = open_param(sf, binder, "NpcParam", "NpcParam")
    rows = params_by_id(npc)
    before = {row_id: row_cells(row) for row_id, row in rows.items()}
    if not math.isclose(float(before[STRAY_NPC]["hitRadius"]), 2.5):
        raise ValueError("Unexpected baseline capsule radius")
    edit_row(rows[STRAY_NPC], {"hitRadius": TEST_RADIUS})
    expected = row_cells(rows[STRAY_NPC])
    entry.Bytes = to_memory(npc.Write())
    out.parent.mkdir(parents=True, exist_ok=True)
    binder.Write(str(out))
    rebuilt = verify_binder(sf, original, out, "npcparam.param")
    _, check = open_param(sf, rebuilt, "NpcParam", "NpcParam")
    actual = {row_id: row_cells(row) for row_id, row in params_by_id(check).items()}
    if ([key for key, value in before[STRAY_NPC].items() if expected[key] != value] != ["hitRadius"]
            or actual != (before | {STRAY_NPC: expected})):
        raise ValueError("Expected only Stray's body capsule radius to change")
    print(f"Stray NpcParam {STRAY_NPC}: hitRadius 2.5 -> {TEST_RADIUS} m")


def edit_landing(sf, base, out, *, keep=None):
    binder = read_binder(sf.BND3, str(base))
    original = snapshot(binder)
    entry = filenames(binder)["c2230.tae"]
    tae = read_file(sf.TAE, entry.Bytes)
    before = {int(anim.ID): signature(anim) for anim in tae.Animations}
    sit = next(anim for anim in tae.Animations if int(anim.ID) == SIT_ANIM)
    attacks = list(attack_events(sit))
    if sorted(judge for _, _, judge in attacks) != [CONTACT, WAVE] or sit.EventGroups.Count:
        raise ValueError("Unexpected landing-hit layout")
    events = {judge: event for event, _, judge in attacks}
    if keep is None:
        contact, wave = events[CONTACT], events[WAVE]
        if not math.isclose(float(contact.StartTime), float(wave.StartTime), abs_tol=1e-6):
            raise ValueError("Expected the contact and wave to start together")
        wave.StartTime = float(wave.StartTime) + WAVE_DELAY
        wave.EndTime = float(wave.EndTime) + WAVE_DELAY
        if not math.isclose(float(wave.StartTime - contact.StartTime), WAVE_DELAY, abs_tol=1e-6):
            raise ValueError("Unexpected difference between contact and wave")
        message = f"contact at {contact.StartTime:.2f} s, wave at {wave.StartTime:.2f}–{wave.EndTime:.2f} s"
    else:
        removed = events[WAVE if keep == CONTACT else CONTACT]
        if not sit.Events.Remove(removed):
            raise ValueError("Could not remove the other landing hit")
        message = f"isolated behavior judge {keep}"
    expected = signature(sit)
    entry.Bytes = to_memory(tae.Write())
    out.parent.mkdir(parents=True, exist_ok=True)
    binder.Write(str(out))
    rebuilt = verify_binder(sf, original, out, "c2230.tae")
    check = read_file(sf.TAE, filenames(rebuilt)["c2230.tae"].Bytes)
    actual = {int(anim.ID): signature(anim) for anim in check.Animations}
    if actual != (before | {SIT_ANIM: expected}):
        raise ValueError("Unexpected event changes after re-reading the animation")
    print(f"Stray TAE {SIT_ANIM}: {message}")


def build(poc, out, launcher, sf_dir):
    if out == poc or poc in out.parents:
        raise ValueError("Write test outputs in a separate directory")
    source, original = read_config(poc / "action6.toml")
    base_params, base_anim = loaded(original, GAMEPARAM), loaded(original, ANIM)
    anchor = "mods = [\n"
    if source.count(anchor) != 1:
        raise ValueError("Unexpected Mod Engine config")
    sf = load_soulsformats(str(sf_dir))
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as folder:
        staged = Path(folder)
        expand_capsule(sf, base_params, staged / "wide_body" / GAMEPARAM)
        edit_landing(sf, base_anim, staged / "contact" / ANIM, keep=CONTACT)
        edit_landing(sf, base_anim, staged / "wave" / ANIM, keep=WAVE)
        edit_landing(sf, base_anim, staged / "contact_first" / ANIM)
        overlays = {"wide_body": GAMEPARAM, "contact": ANIM, "wave": ANIM, "contact_first": ANIM}
        for mode, relative in overlays.items():
            path = out / mode / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            (staged / mode / relative).replace(path)

    for mode in ("baseline", *overlays):
        config = source
        if mode != "baseline":
            overlay = f'    {{ enabled = true, name = "sit_test", path = {json.dumps((out / mode).as_posix())} }},\n'
            config = source.replace(anchor, anchor + overlay, 1)
        mods = tomllib.loads(config)["extension"]["mod_loader"]["mods"]
        expected_params = out / mode / GAMEPARAM if overlays.get(mode) == GAMEPARAM else base_params
        expected_anim = out / mode / ANIM if overlays.get(mode) == ANIM else base_anim
        if (loaded(mods, GAMEPARAM) != expected_params or loaded(mods, ANIM) != expected_anim
                or loaded(mods, BATTLE) != loaded(original, BATTLE)):
            raise ValueError(f"{mode}: unexpectedly changed test inputs")
        (out / f"{mode}.toml").write_text(config, encoding="utf-8")
    bat = [
        "@echo off", "setlocal", 'cd /d "%~dp0"',
        "echo 1. Siad - punkt odniesienia", "echo 2. Siad - wieksza kapsula ciala",
        "echo 3. Siad - tylko bezposredni kontakt", "echo 4. Siad - tylko fala",
        "echo 5. Siad - kontakt, po 0,10 s fala",
        'choice /c 12345 /n /m "Wybierz probe: "',
        "if errorlevel 255 exit /b 2", "if not errorlevel 1 exit /b 2",
        'if errorlevel 5 (set "mode=contact_first" & goto run)',
        'if errorlevel 4 (set "mode=wave" & goto run)',
        'if errorlevel 3 (set "mode=contact" & goto run)',
        'if errorlevel 2 (set "mode=wide_body" & goto run)',
        'set "mode=baseline"', ":run", f'"{launcher}" -t dsr -c "%~dp0%mode%.toml"', "exit /b %errorlevel%", "",
    ]
    (out / "launch_sit_diagnostics.bat").write_text("\n".join(bat), encoding="utf-8", newline="\r\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="poc", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--launcher", type=Path, required=True)
    parser.add_argument("--sf-dir", type=Path, required=True)
    args = parser.parse_args()
    build(args.poc.resolve(), args.out.resolve(), args.launcher.resolve(strict=True), args.sf_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
