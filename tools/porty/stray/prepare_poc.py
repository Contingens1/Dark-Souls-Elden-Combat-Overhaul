"""Build the Stray Demon test variants beside a local Mod Engine 2 launcher."""

from __future__ import annotations

import argparse
import json
import tomllib
from pathlib import Path

from apply_battle import apply

BUNDLE = Path("script/m18_01_00_00.luabnd.dcx")


def build(root: Path, out: Path) -> None:
    preset_dir = root / "dist/mods/bossy_nightreign"
    with (preset_dir / "config_test_all.toml").open("rb") as file:
        preset = tomllib.load(file)
    paths = preset["extension"]["mod_loader"]["mods"]
    active = {mod["name"]: (preset_dir / mod["path"]).resolve() for mod in paths if mod["enabled"]}
    params = active.pop("bosses_param")
    base = active["porty_er"] / BUNDLE
    dll = (preset_dir / preset["modengine"]["external_dlls"][0]).resolve(strict=True)
    launcher = (root.parent / "toolsy/ModEngine2/modengine2_launcher.exe").resolve(strict=True)
    out.mkdir(parents=True, exist_ok=True)

    normal = out / "mixed" / BUNDLE
    apply(base, normal)
    for mode in ("baseline", "mixed", *(str(i) for i in range(3000, 3008))):
        overlay = []
        if mode != "baseline":
            overlay.append(("stray_ai", out / mode))
        if mode.isdecimal():
            apply(normal, out / mode / BUNDLE, int(mode))
        mods = [("bosses_param", params), *overlay, *active.items()]
        config = [
            "[modengine]",
            "debug = false",
            f"external_dlls = [{json.dumps(dll.as_posix())}]",
            "",
            "[extension.mod_loader]",
            "enabled = true",
            "loose_params = false",
            "mods = [",
        ]
        for name, path in mods:
            config.append(f"    {{ enabled = true, name = {json.dumps(name)}, path = {json.dumps(path.as_posix())} }},")
        config.extend(("]", "", "[extension.scylla_hide]", "enabled = false", ""))
        (out / f"{mode}.toml").write_text("\n".join(config), encoding="utf-8")
    command = (Path(__file__).with_name("launch_test.bat")).read_text(encoding="ascii")
    (out / "launch_test.bat").write_text(command.replace("@MODENGINE@", str(launcher)), encoding="ascii", newline="\r\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, required=True, help="Checkout holding dist and the game assets")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    build(args.project_root.resolve(), args.out.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
