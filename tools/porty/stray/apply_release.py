"""Build the mixed Stray Demon battle over the shared Asylum/ports stage."""

from __future__ import annotations

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from prepare_avatar_poc import ANIM, BATTLE, GAMEPARAM, SFX, apply_ai, apply_anim, apply_params, load_soulsformats
from prepare_combo_range_test import shorten
from prepare_sit_diagnostics import edit_landing


def apply(base, out, stray_anim, clips, sf_dir):
    if stray_anim == out / ANIM:
        raise ValueError("Supply the original Stray port animation binder separately from --out")
    sf = load_soulsformats(str(sf_dir))
    out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as folder:
        stage = Path(folder)
        imported = stage / "imported.anibnd.dcx"
        shortened = stage / "shortened.anibnd.dcx"
        judges = apply_anim(sf, stray_anim, base / "chr/c2232.anibnd.dcx", clips, base / SFX, imported)
        shorten(sf, imported, shortened, stage)
        edit_landing(sf, shortened, stage / ANIM)
        apply_params(sf, base / GAMEPARAM, judges, stage / GAMEPARAM)
        apply_ai(base / BATTLE, stage / BATTLE, "production")
        existing_anim = out / ANIM
        if existing_anim.exists() and existing_anim.read_bytes() != (stage / ANIM).read_bytes():
            raise ValueError(f"{existing_anim}: Stray animation already provided with different data")
        for relative in (ANIM, GAMEPARAM, BATTLE):
            target = out / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            (stage / relative).replace(target)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("in", "out", "stray-anim", "clips", "sf-dir"):
        parser.add_argument(f"--{arg}", type=Path, required=True)
    args = vars(parser.parse_args())
    apply(*(args[key].resolve() for key in ("in", "out", "stray_anim", "clips", "sf_dir")))


if __name__ == "__main__":
    main()
