"""Build a test of the current pair combo with the second strike's travel halved."""

from __future__ import annotations

import argparse
import json
import ntpath
import sys
import tomllib
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import havokbridge
from sfbridge import load_soulsformats, net_bytes, read_binder, to_memory

ANIM = Path("chr/c2230.anibnd.dcx")
SLOT = 3010
SCALE = 0.5


def snapshot(binder):
    return [(int(f.ID), str(f.Name), f.Flags, bytes(f.Bytes.ToArray())) for f in binder.Files]


def shorten(sf, base, out, scratch):
    havokbridge.load_havok()
    from soulstruct.havok.fromsoft import darksouls1r as dsr

    binder = read_binder(sf.BND3, str(base))
    original = snapshot(binder)
    if [row[0] for row in original] != sorted({row[0] for row in original}):
        raise ValueError(f"{base}: expected ordered, unique animation IDs")
    (entry,) = [f for f in binder.Files if int(f.ID) == SLOT or
                ntpath.basename(str(f.Name)).lower() == f"a00_{SLOT}.hkx"]
    if int(entry.ID) != SLOT or ntpath.basename(str(entry.Name)).lower() != f"a00_{SLOT}.hkx":
        raise ValueError("Unexpected second strike animation entry")
    hkx = dsr.AnimationHKX.from_bytes(bytes(entry.Bytes.ToArray()))
    container = hkx.animation_container
    animation = container.hkx_animation
    original_samples = container.get_reference_frame_samples().copy()
    samples = original_samples.copy()
    if samples.shape[1] != 4 or np.linalg.norm(samples[-1, [0, 2]] - samples[0, [0, 2]]) < 7:
        raise ValueError("Expected the original long lunge")
    for axis in (0, 2):
        samples[:, axis] = samples[0, axis] + SCALE * (samples[:, axis] - samples[0, axis])
    animation.extractedMotion.referenceFrameSamples = samples

    output_clip = scratch / f"a00_{SLOT}.hkx"
    hkx.write(output_clip)
    payload = output_clip.read_bytes()
    verified = dsr.AnimationHKX.from_bytes(payload).animation_container
    result = verified.hkx_animation
    if (result.data != animation.data or result.duration != animation.duration
            or result.extractedMotion.duration != animation.extractedMotion.duration
            or not np.array_equal(verified.get_reference_frame_samples(), samples)):
        raise ValueError("Animation duration, poses or horizontal travel changed unexpectedly")
    entry.Bytes = to_memory(net_bytes(payload))
    out.parent.mkdir(parents=True, exist_ok=True)
    binder.Write(str(out))
    written = snapshot(read_binder(sf.BND3, str(out)))
    if len(written) != len(original) or [a[0] for a, b in zip(original, written) if a != b] != [SLOT]:
        raise ValueError("Expected only the second strike's HKX to change")
    if any(a[:3] != b[:3] for a, b in zip(original, written)):
        raise ValueError("An animation binder header changed")
    hit = round(1.60 / result.duration * (len(samples) - 1))
    print(f"3010 forward travel at 1.60 s: {abs(original_samples[hit, 2]):.2f} -> {abs(samples[hit, 2]):.2f} m")
    print(f"3010 forward travel at end: {abs(original_samples[-1, 2]):.2f} -> {abs(samples[-1, 2]):.2f} m")


def build(poc, out, launcher, sf_dir):
    if out == poc or poc in out.parents:
        raise ValueError("Write the comparison to a separate directory beside the original preset")
    if not havokbridge.HAVOK_SRC.is_dir():
        havokbridge.HAVOK_SRC = launcher.parents[1] / "soulstruct-havok/src"
    baseline = poc / "action7.toml"
    config = baseline.read_text(encoding="utf-8")
    parsed = tomllib.loads(config)
    base_mods = parsed["extension"]["mod_loader"]["mods"]
    base = next(Path(mod["path"]) / ANIM for mod in base_mods if (Path(mod["path"]) / ANIM).is_file())
    anchor = "mods = [\n"
    if config.count(anchor) != 1:
        raise ValueError(f"{baseline}: unexpected Mod Engine config")
    short_entry = f'    {{ enabled = true, name = "short_combo_lunge", path = {json.dumps((out / "short").as_posix())} }},\n'
    short_config = config.replace(anchor, anchor + short_entry, 1)
    modified = tomllib.loads(short_config)
    modified["extension"]["mod_loader"]["mods"].pop(0)
    if modified != parsed:
        raise ValueError("Comparison must load the same AI and params for both settings")

    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as folder:
        scratch = Path(folder)
        package = scratch / "short" / ANIM
        shorten(load_soulsformats(str(sf_dir)), base, package, scratch)
        target = out / "short" / ANIM
        target.parent.mkdir(parents=True, exist_ok=True)
        package.replace(target)
    (out / "long.toml").write_text(config, encoding="utf-8")
    (out / "short.toml").write_text(short_config, encoding="utf-8")
    bat = [
        "@echo off", "setlocal", 'cd /d "%~dp0"',
        "echo 1. Kombinacja dwoch ciosow bez skrocenia",
        "echo 2. Ta sama kombinacja, drugi doskok krotszy o polowe",
        'choice /c 12 /n /m "Wybierz probe: "',
        "if errorlevel 255 exit /b 2", "if not errorlevel 1 exit /b 2",
        'set "mode=long"', 'if errorlevel 2 set "mode=short"',
        f'"{launcher}" -t dsr -c "%~dp0%mode%.toml"', "exit /b %errorlevel%", "",
    ]
    (out / "launch_combo_range.bat").write_text("\n".join(bat), encoding="utf-8", newline="\r\n")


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
