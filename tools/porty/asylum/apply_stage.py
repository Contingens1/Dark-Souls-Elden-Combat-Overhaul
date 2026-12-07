"""Stage Asylum's existing animation mod and rebase its battle AI onto the selected DSR files."""

from __future__ import annotations

import argparse
import hashlib
import ntpath
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from apply_goal_constants import GuardError, fixed_source  # noqa: E402
from porty_common import load_soulsformats, read_binder, read_file  # noqa: E402
from soulstruct.base.ai.lua import LuaError, compile_lua, decompile_lua  # noqa: E402
from soulstruct.containers import Binder  # noqa: E402

LUA = Path("script/m18_01_00_00.luabnd.dcx")
ANIM = Path("chr/c2232.anibnd.dcx")
LUA_NAME = "223200_battle.lua"
LUA_ID = 1064
VANILLA_AI = "2f08e48ef9a0d1bc1737d25dde45ba742b80f778dc0553a8b4aa790203c761c7"
ATTACKS = (3008, 3010, 3011, 3012)
TAE_ENTRY = (3000000, "c2232.tae")
ARCHIVED_TAE = "b311240b6a7423b5038512b7a1b47a3f8197310d14e40e7b48ace65c89de9c50"
VANILLA_ANIM = {
    (3008, "a00_3008.hkx"): "72ad99c3abaeca099129feff99ffd719208dd6edaf8ce152dcf897ceb1209f1c",
    (3010, "a00_3010.hkx"): "c377039e7eba1f8332b1298a6e2b0217b3dbcd6031f824c9b5a6451742fb0fd6",
    (3011, "a00_3011.hkx"): "e68d30a4534f6a846b8bfc49d0155c3248943b17f89c93943ecb4753c69d0034",
    (3012, "a00_3012.hkx"): "50b752aa824358178790e66db79965cdb07ae0045dacdc6bb898d83a00d349e3",
    TAE_ENTRY: "a9fd697897390c6b3fe34cff0e9f883ca7a20b8edb7dfc4f4f708b83ce0a986e",
}


def battle_entry(binder: Binder):
    matches = [
        e for e in binder.entries
        if e.entry_id == LUA_ID or e.name.lower() == LUA_NAME
    ]
    if len(matches) != 1 or (matches[0].entry_id, matches[0].name.lower()) != (LUA_ID, LUA_NAME):
        raise GuardError(f"Expected unique entry {LUA_ID} / {LUA_NAME}")
    return matches[0]


def build_ai(base: Path, archive: Path, source: Path):
    lua = source.read_text(encoding="utf-8")
    const, with_goal = fixed_source(LUA_NAME, lua)
    if const != "GOAL_MiniGreaterDemon223200_Battle":
        raise GuardError(f"Unexpected goal constant: {const}")
    old_mod = bytes(battle_entry(Binder.from_path(archive)).data)
    plain = compile_lua(lua, LUA_NAME, x64=True)
    if old_mod != plain and decompile_lua(old_mod, LUA_NAME) != decompile_lua(plain, LUA_NAME):
        raise GuardError(f"{source.name} does not match the archived battle AI")
    fixed = compile_lua(with_goal, LUA_NAME, x64=True)
    binder = Binder.from_path(base)
    entry = battle_entry(binder)
    raw = bytes(entry.data)
    if raw != fixed and hashlib.sha256(raw).hexdigest() != VANILLA_AI:
        raise GuardError(f"{base}: unexpected existing battle AI")
    entry.data = fixed
    return binder


def lua_entries(binder: Binder) -> list:
    return [(e.entry_id, e.path, e.flags, bytes(e.data)) for e in binder.entries]


def anim_entries(sf, file: Path) -> dict:
    entries = {}
    ids = set()
    for entry in read_binder(sf.BND3, str(file)).Files:
        key = (int(entry.ID), ntpath.basename(str(entry.Name)).lower())
        if key[0] in ids:
            raise GuardError(f"{file}: duplicate animation entry ID {key[0]}")
        ids.add(key[0])
        entries[key] = entry
    return entries


def verify_anibnd(sf, base: Path, archive: Path) -> None:
    base_entries = anim_entries(sf, base)
    archive_entries = anim_entries(sf, archive)
    if base_entries.keys() != archive_entries.keys():
        raise GuardError("The c2232 animation archives contain different entries")
    for key, entry in base_entries.items():
        candidate = archive_entries[key]
        if (str(entry.Name), entry.Flags) != (str(candidate.Name), candidate.Flags):
            raise GuardError(f"Different animation binder metadata for {key}")
        raw = bytes(entry.Bytes.ToArray())
        if raw == bytes(candidate.Bytes.ToArray()):
            continue
        if hashlib.sha256(raw).hexdigest() != VANILLA_ANIM.get(key):
            raise GuardError(f"Unexpected existing animation entry: {key}")
    archived_tae = archive_entries[TAE_ENTRY].Bytes
    if hashlib.sha256(bytes(archived_tae.ToArray())).hexdigest() != ARCHIVED_TAE:
        raise GuardError(f"{archive}: unexpected archived c2232.tae")
    tae = read_file(sf.TAE, archived_tae)
    for attack in ATTACKS:
        matches = [a for a in tae.Animations if int(a.ID) == attack]
        if len(matches) != 1 or not any(int(e.Type) == 1 for e in matches[0].Events):
            raise GuardError(f"TAE {attack} lacks a unique animation with an attack behavior event")


def stage(base: Path, out: Path, archive: Path, source: Path, sf_dir: Path | None, verify: bool) -> None:
    lua_archive = archive / "files_c2232_er_ai" / LUA
    anim_archive = archive / "files_c2232_er" / ANIM
    inputs = {(base / LUA).resolve(), (base / ANIM).resolve(), lua_archive.resolve(), anim_archive.resolve()}
    outputs = {(out / LUA).resolve(), (out / ANIM).resolve()}
    if not verify and inputs & outputs:
        raise GuardError("The output must be separate from the base and archive")
    sf = load_soulsformats(str(sf_dir) if sf_dir else None)
    verify_anibnd(sf, base / ANIM, anim_archive)
    binder = build_ai(base / LUA, lua_archive, source)
    if verify:
        if lua_entries(Binder.from_path(out / LUA)) != lua_entries(binder):
            raise GuardError("Staged map binder differs from the expected battle AI patch")
        if (out / ANIM).read_bytes() != anim_archive.read_bytes():
            raise GuardError("Staged animation binder differs from the archived mod")
        return

    (out / LUA.parent).mkdir(parents=True, exist_ok=True)
    (out / ANIM.parent).mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out) as tmp:
        tmp = Path(tmp)
        lua_out = tmp / LUA.name
        anim_out = tmp / ANIM.name
        binder.write(lua_out)
        shutil.copyfile(anim_archive, anim_out)
        lua_out.replace(out / LUA)
        anim_out.replace(out / ANIM)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--in", dest="base", type=Path, required=True, help="DSR file root containing chr and script")
    parser.add_argument("--out", type=Path, required=True, help="Staged file root")
    parser.add_argument("--archive", type=Path, required=True, help="Archived boss_asylum_test directory")
    parser.add_argument("--lua-source", type=Path, required=True, help="Local 223200_battle.er_combos.lua")
    parser.add_argument("--sf-dir", type=Path, help="Existing SoulsFormats directory, for isolated checkouts")
    parser.add_argument("--verify", action="store_true", help="Read-only verification of --out against the inputs")
    args = parser.parse_args()
    base, out, archive, source = (p.resolve() for p in (args.base, args.out, args.archive, args.lua_source))
    sf_dir = args.sf_dir.resolve() if args.sf_dir else None
    try:
        stage(base, out, archive, source, sf_dir, args.verify)
    except (GuardError, LuaError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"Asylum stage {'verified' if args.verify else 'built'}: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
