"""Point the previous Ordovis launch links at the verified current playtest."""
from __future__ import annotations

import argparse
import json
import re
import tomllib
from pathlib import Path

from ordovis_spec import BOSS_FILES, DEFAULT_ROOT, GP_PATH, LUA_PATH, MAP_PATH
from ordovis_stomp import SFX_PATH

PLAYTESTS = {
    "normal": "launch_ordovis.bat",
    "sword": "launch_sword.bat",
    "shield": "launch_shield.bat",
    "stomp": "launch_stomp.bat",
    "charged": "launch_charged.bat",
}


def alias(path: Path, launch: Path):
    path.write_text(f'@echo off\ncall "{launch}" %*\nexit /b %errorlevel%\n', encoding="ascii")


def checked_config(config: Path, current: Path, kind: str) -> str:
    text = config.read_text(encoding="utf-8-sig")
    mods = tomllib.loads(text)["extension"]["mod_loader"]["mods"]
    expected = current / "files"
    possible = [config.parent / mod["path"] for mod in mods if mod["enabled"]]
    for rel in (*BOSS_FILES, GP_PATH, MAP_PATH, SFX_PATH, LUA_PATH):
        actual = next((p for p in possible if (p / rel).is_file()), None)
        target = current / f"test_{kind}" if kind != "normal" and rel == LUA_PATH else expected
        if actual is None or actual.resolve() != target.resolve():
            raise ValueError(f"{config}: invalid provider for {rel}: {actual}, expected {target}")

    def absolute_path(match):
        directory = config.parent / match[1]
        return "path = " + json.dumps(directory.resolve().as_posix(), ensure_ascii=False)

    return re.sub(r'\bpath = "((?:test_[a-z]+)|files)"', absolute_path, text)


def archive_if_needed(old: Path, backup: Path, text: str):
    if old.is_file() and not backup.exists():
        backup.write_text(text, encoding="utf-8")


def activate(job: Path, current: Path):
    if not (current / "verification.json").is_file():
        raise FileNotFoundError(f"Run and verify the build before routing launchers: {current}")
    configs = {kind: checked_config(current / f"config_ordovis_v4_{kind}.toml", current, kind) for kind in PLAYTESTS}
    for older in (job / "poc_mod", job / "v2" / "poc_mod"):
        if not older.is_dir() or older.samefile(current):
            continue
        for kind, filename in PLAYTESTS.items():
            previous = older / f"config_{kind}.toml"
            archived = older / f"config_archived_{kind}.toml"
            if previous.is_file():
                archive_if_needed(previous, archived, previous.read_text(encoding="utf-8-sig"))
            launch = older / filename
            if launch.is_file() and archived.is_file():
                archived_launch = older / f"launch_archived_{kind}.bat"
                archive_if_needed(launch, archived_launch, launch.read_text().replace(previous.name, archived.name))
            previous.write_text(configs[kind], encoding="utf-8")
            debug = older / f"_debug_{previous.name}"
            if debug.is_file():
                archive_if_needed(debug, older / f"_debug_{archived.name}", debug.read_text(encoding="utf-8-sig"))
                debug.write_text(configs[kind], encoding="utf-8")
            alias(launch, current / filename)

    alias(job / "URUCHOM_ORDOVIS.bat", current / PLAYTESTS["normal"])
    print(f"Active launchers -> {current}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--job", type=Path, default=DEFAULT_ROOT / "codex/ordovis")
    parser.add_argument("--current", type=Path, required=True)
    args = parser.parse_args()
    activate(args.job.resolve(), args.current.resolve())


if __name__ == "__main__":
    main()
