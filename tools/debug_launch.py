"""Run any Mod Engine 2 test config with the debug tools: the debug panel (current dev er_engine.dll) and the
hitbox drawing (game copy with the DSR debug menu mod, Nexus 266). The Steam install is not touched.

  python -B tools\\debug_launch.py [config.toml] [--dry-run]

Without a config: the normal test set (dist\\mods\\bossy_nightreign\\config_test_all.toml). A copy of the config named
_debug_<name>.toml is written next to the original (relative paths keep working); only its external_dlls differ:
the dev DLL is added if the config loads none, and replaces an er_engine*.dll that is older than it. A newer DLL
(a build under test) is kept as it is. A replaced DLL also means the main er_engine.ini and log are used.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEV_DLL = ROOT / "dist" / "mods" / "c0000_er_engine" / "bin" / "er_engine.dll"
DEFAULT_CONFIG = ROOT / "dist" / "mods" / "bossy_nightreign" / "config_test_all.toml"
LAUNCHER = ROOT.parent / "toolsy" / "ModEngine2" / "modengine2_launcher.exe"
LAB = Path(r"F:\DSR_hitbox_lab")  # game copy + dinput8.dll / game.properties of the mod


def array_span(text: str, key: str) -> tuple[int, int]:
    """Start and end of the [...] after `key =`, ignoring brackets inside strings and comments."""
    start = text.index("[", text.index("=", text.index(key)))
    depth, i, quote = 0, start, ""
    while i < len(text):
        c = text[i]
        if quote:
            if c == "\\" and quote == '"':
                i += 1
            elif c == quote:
                quote = ""
        elif c in "\"'":
            quote = c
        elif c == "#":
            i = text.find("\n", i)
            if i < 0:
                break
        elif c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
            if not depth:
                return start, i + 1
        i += 1
    raise SystemExit("external_dlls: no closing bracket")


def with_debug_dll(config: Path) -> tuple[str, list[str]]:
    text = config.read_text(encoding="utf-8-sig")
    dlls = tomllib.loads(text).get("modengine", {}).get("external_dlls", [])
    out, notes, have = [], [], False
    for entry in dlls:
        path = Path(entry) if Path(entry).is_absolute() else config.parent / entry
        if path.name.lower().startswith("er_engine"):
            have = True
            if path.resolve() == DEV_DLL.resolve():
                out.append(entry)
            elif path.is_file() and path.stat().st_mtime > DEV_DLL.stat().st_mtime:
                out.append(entry)
                notes.append(f"kept the config's own newer DLL: {path} (panel only if it was built with it)")
            else:
                out.append(DEV_DLL.as_posix())
                notes.append(f"older DLL replaced by the current dev DLL (and its ini): {entry}")
        else:
            out.append(entry)
    if not have:
        out.append(DEV_DLL.as_posix())
        notes.append("the config loads no er_engine.dll: dev DLL added (movement changes come with it)")
    array = "[" + ", ".join("'%s'" % d for d in out) + "]"
    if "external_dlls" in text:
        a, b = array_span(text, "external_dlls")
        text = text[:a] + array + text[b:]
    else:
        text = text.replace("[modengine]", "[modengine]\nexternal_dlls = " + array, 1)
    assert tomllib.loads(text)["modengine"]["external_dlls"] == out
    return text, notes


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("config", nargs="?", type=Path, default=DEFAULT_CONFIG)
    ap.add_argument("--dry-run", action="store_true", help="show what would be launched, write and start nothing")
    a = ap.parse_args()
    config = a.config.resolve()
    # for DSR the launcher takes the folder TWO levels above -p and adds DarkSoulsRemastered.exe
    anchor = LAB / "mtd" / "Mtd.mtdbnd.dcx"
    for need in (config, DEV_DLL, LAUNCHER, anchor, LAB / "dinput8.dll"):
        if not need.is_file():
            print("missing:", need, file=sys.stderr)
            return 1
    if config.name.startswith("_debug_"):
        config = config.with_name(config.name[len("_debug_"):])
    text, notes = with_debug_dll(config)
    target = config.with_name("_debug_" + config.name)
    cmd = [str(LAUNCHER), "-t", "dsr", "-p", str(anchor), "-c", str(target)]
    for n in notes:
        print("note:", n)
    print("config:", target)
    if a.dry_run:
        print("external_dlls:", tomllib.loads(text)["modengine"]["external_dlls"])
        print("command:", subprocess.list2cmdline(cmd))
        return 0
    target.write_text(text, encoding="utf-8")
    return subprocess.run(cmd, cwd=config.parent).returncode


if __name__ == "__main__":
    raise SystemExit(main())
