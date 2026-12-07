"""Replace only Stray Demon's battle entry in the supplied m18_01 luabnd."""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply_goal_constants import Binder, GuardError  # noqa: E402
from soulstruct.base.ai.lua import COMPILER_x64  # noqa: E402

SOURCE = Path(__file__).with_name("223000_battle.lua")
ENTRY_ID = 1054
ENTRY_NAME = SOURCE.name
VANILLA_AI = "7ff92a6624d3b038cbfc18ea7b6701780d2362025c9bfafb2413b31f7e4332d4"


def entries(binder: Binder) -> list:
    return [(e.entry_id, e.path, e.flags, bytes(e.data)) for e in binder.entries]


def compile_battle(source: str) -> bytes:
    # LuaC 5.0 accepts relative filenames and embeds the source filename in its output.
    # A private directory keeps rebuilds stable and separate from any other Lua compilation.
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        (work / ENTRY_NAME).write_text(source, encoding="ascii")
        result = subprocess.run(
            [COMPILER_x64, "-o", "battle.luac", ENTRY_NAME],
            cwd=work,
            capture_output=True,
            encoding="cp932",
            errors="replace",
        )
        if result.returncode:
            raise GuardError(f"LuaC ({result.returncode}): {result.stderr.strip()}")
        return (work / "battle.luac").read_bytes()


def apply(base: Path, out: Path, attack: int | None = None) -> None:
    binder = Binder.from_path(base)
    matches = [
        e for e in binder.entries
        if e.entry_id == ENTRY_ID or e.name.lower() == ENTRY_NAME
    ]
    if len(matches) != 1 or (matches[0].entry_id, matches[0].name.lower()) != (ENTRY_ID, ENTRY_NAME):
        raise GuardError(f"{base}: expected unique entry {ENTRY_ID} / {ENTRY_NAME}")

    source = SOURCE.read_text(encoding="utf-8")
    normal = compile_battle(source)
    replacement = normal
    if attack is not None:
        marker = "local isolatedAttack = nil"
        if source.count(marker) != 1:
            raise GuardError(f"{SOURCE}: expected a single isolated attack setting")
        replacement = compile_battle(source.replace(marker, f"local isolatedAttack = {attack}"))

    entry = matches[0]
    original = bytes(entry.data)
    if original not in (normal, replacement) and hashlib.sha256(original).hexdigest() != VANILLA_AI:
        raise GuardError(f"{base}: unexpected existing Stray Demon battle AI")
    entry.data = replacement
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as tmp:
        staged = Path(tmp) / out.name
        if original == replacement:
            staged.write_bytes(base.read_bytes())
        else:
            binder.write(staged)
        if entries(Binder.from_path(staged)) != entries(binder):
            raise GuardError("Written luabnd differs from the intended single-entry patch")
        staged.replace(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="base", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--attack", type=int, choices=range(3000, 3008), help="Isolate one attack for a local test")
    args = parser.parse_args()
    try:
        apply(args.base.resolve(), args.out.resolve(), args.attack)
    except (GuardError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Stray Demon AI: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
