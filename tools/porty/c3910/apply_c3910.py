"""Firesage (c3910, Elden Ring fire prelate as a staff mage) in place of the Demon Firesage, with its intro cutscene scn140199.

  python -B tools\\porty\\c3910\\apply_c3910.py gameparam --in <GameParam> --out <GameParam>
  python -B tools\\porty\\c3910\\apply_c3910.py balance   --in <GameParam> --out <GameParam>
  python -B tools\\porty\\c3910\\apply_c3910.py sfx       --in <CommonEffects> --out <CommonEffects>
  python -B tools\\porty\\c3910\\apply_c3910.py files     --out <files dir>

Inputs (git-ignored, both read only):
  PACK  gemini\\firesage-remo-v5\\Firesage_S27_REMO_v5.zip   the cutscene export; variant `bogaty` is the player's choice
  BASE  gemini\\c3910_port\\poc_mod\\files                   the boss package S27 the export was built on (GameParam rows, map AI)
Every input is checked first: the zip against its manifest.json, the BASE files against the hashes the export recorded.
A changed BASE therefore stops the build; rebuild and export the cutscene then (sources\\, see README.md).

gameparam / sfx only add (an existing row / entry with other content = error) and are idempotent. The rows carry their final
HP, souls and poise, so this step runs after apply_balans.py. `balance` (after gameparam) sets the accepted attack values,
absolute against the package rows, so it can be repeated. `files` copies the five whole files nobody else provides.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import ntpath
import sys
import zipfile
from pathlib import Path

sys.dont_write_bytecode = True
PORTY_DIR = Path(__file__).resolve().parents[1]
if str(PORTY_DIR) not in sys.path:
    sys.path.insert(0, str(PORTY_DIR))

from apply_balans import ATK_FIELDS, _get as get_cell, _set as set_cell  # noqa: E402
from apply_rows_gameparam import apply_rows  # noqa: E402
from porty_common import REPO, load_soulsformats, open_param, read_binder, to_memory  # noqa: E402
from sfbridge import net_bytes  # noqa: E402

EXPORT = REPO / r"gemini\firesage-remo-v5"
PACK = EXPORT / "Firesage_S27_REMO_v5.zip"
BASE = REPO / r"gemini\c3910_port\poc_mod\files"
VARIANT = "bogaty"
GAMEPARAM = r"param\GameParam\GameParam.parambnd.dcx"
LUABND = r"script\m14_01_00_00.luabnd.dcx"
SCENE_FILES = ("chr/c3910.chrbnd.dcx", "chr/c3910.anibnd.dcx", "remo/scn140199.remobnd.dcx",
               "map/MapStudio/m14_01_00_00.msb", "event/m14_01_00_00.emevd.dcx")
TABLES = (("NpcParam", "NpcParam", 391000, 391010), ("NpcThinkParam", "NpcThinkParam", 391000, 391010),
          ("AtkParam_Npc", "AtkParam", 391000, 391019), ("BehaviorParam", "BehaviorParam", 239100100, 239100126),
          ("Bullet", "BulletParam", 391000, 391060))
SFX_COUNT = 20


class GuardError(RuntimeError):
    pass


def require(ok: bool, detail: str) -> None:
    if not ok:
        raise GuardError(detail)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def manifest() -> dict:
    m = json.loads((EXPORT / "manifest.json").read_text(encoding="utf-8"))
    require(m["selected_variant"] == VARIANT, f"the export selects {m['selected_variant']!r}, expected {VARIANT!r}")
    require(sha(PACK.read_bytes()) == m["sha256"], f"{PACK.name} differs from its manifest")
    return m


def member(z: zipfile.ZipFile, m: dict, name: str) -> bytes:
    data = z.read(name)
    require(sha(data) == m["files"][name]["sha256"], f"{name} in the zip differs from the manifest")
    return data


def base_file(rel: str) -> Path:
    """A file of the boss package, only if it is the one the cutscene was built on."""
    m = manifest()
    with zipfile.ZipFile(PACK) as z:
        inputs = json.loads(member(z, m, f"evidence/{VARIANT}/manifest.json"))["inputs"]
    p = BASE / rel
    require(sha(p.read_bytes()) == inputs[rel], f"{p} changed since the cutscene export; rebuild the export first")
    return p


def sfx_entries() -> list[tuple[int, str, int, bytes]]:
    m = manifest()
    with zipfile.ZipFile(PACK) as z:
        out = [(v["binder_id"], v["internal_path"], v["flags"], member(z, m, k))
               for k, v in m["files"].items() if k.startswith(tuple(m["merge_paths"]))]
    require(len(out) == SFX_COUNT, f"{len(out)} effect entries in the export, expected {SFX_COUNT}")
    return sorted(out)


def apply_sfx(in_path: Path, out_path: Path) -> dict:
    sf = load_soulsformats()
    bnd = read_binder(sf.BND3, str(in_path))
    by_id = {int(f.ID): f for f in bnd.Files}
    by_name = {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}
    added = same = 0
    for eid, name, flags, data in sfx_entries():
        base = ntpath.basename(name).lower()
        if eid in by_id or base in by_name:
            f = by_id.get(eid)
            require(f is not None and by_name.get(base) is not None and int(by_name[base].ID) == eid
                    and bytes(f.Bytes.ToArray()) == data, f"collision in CommonEffects: {eid} / {base}")
            same += 1
            continue
        bnd.Files.Add(sf.BinderFile(sf.Binder.FileFlags(flags), eid, name, to_memory(net_bytes(data))))
        added += 1
    ordered = sorted(bnd.Files, key=lambda f: int(f.ID))
    bnd.Files.Clear()
    for f in ordered:
        bnd.Files.Add(f)
    tmp = out_path.with_name(out_path.name + ".tmp")
    bnd.Write(str(tmp))
    bnd.Dispose()
    tmp.replace(out_path)
    return {"added": added, "already_present": same, "total": len(ordered)}


# Accepted by the player 2026-12-24 (try-out pack balans_proba). Only blows that land once per cast (measured 2026-12-23, casts 3000,
# 3002, 3006): projectile, fire waves, close blast, three staff swings. Rain, fan, triple shot and the second hit of 3007 stay.
# The factor is not measured in any game: an ordinary blow takes about 22 % HP instead of 14, the original Demon Firesage 32 %.
ATTACK_FACTOR = {rid: 1.3 for rid in (391010, 391012, 391015, 391017, 391018, 391019)}


def balanced(rid: int, field: str, value: int) -> int:
    return int(round(value * ATTACK_FACTOR[rid])) if rid in ATTACK_FACTOR and field in ATK_FIELDS else value


def apply_balance(in_path: Path, out_path: Path) -> dict:
    sf = load_soulsformats()
    base, src = read_binder(sf.BND3, str(in_path)), read_binder(sf.BND3, str(base_file(GAMEPARAM)))
    f, p = open_param(sf, base, "AtkParam_Npc", "AtkParam")
    rows = {int(r.ID): r for r in p.Rows}
    raw = {int(r.ID): r for r in open_param(sf, src, "AtkParam_Npc", "AtkParam")[1].Rows}
    rep: dict = {"out": str(out_path), "rows": {}}
    for rid in ATTACK_FACTOR:
        require(rid in rows, f"AtkParam_Npc {rid} missing: run the gameparam step first")
        for name in ATK_FIELDS:
            set_cell(sf, rows[rid], name, balanced(rid, name, int(get_cell(raw[rid], name))))
        rep["rows"][rid] = [int(get_cell(rows[rid], name)) for name in ATK_FIELDS]
    f.Bytes = to_memory(p.Write())
    tmp = out_path.with_name(out_path.name + ".tmp")
    base.Write(str(tmp))
    base.Dispose()
    src.Dispose()
    tmp.replace(out_path)
    return rep


def copy_files(out: Path) -> dict:
    m = manifest()
    with zipfile.ZipFile(PACK) as z:
        todo = {rel: member(z, m, "scene/" + rel) for rel in SCENE_FILES}
    todo[LUABND.replace("\\", "/")] = base_file(LUABND).read_bytes()
    for rel in todo:
        require(not (out / rel).exists(), f"{rel} already provided by another port")
    for rel, data in todo.items():
        (out / rel).parent.mkdir(parents=True, exist_ok=True)
        (out / rel).write_bytes(data)
    return {"copied": sorted(todo)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("gameparam", "balance", "sfx", "files"))
    ap.add_argument("--in", dest="in_path", type=Path)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    a = ap.parse_args()
    try:
        if a.step == "files":
            rep = copy_files(a.out_path.resolve())
        else:
            require(a.in_path is not None, "--in is required")
            src, dst = a.in_path.resolve(), a.out_path.resolve()
            rep = (apply_sfx(src, dst) if a.step == "sfx" else apply_balance(src, dst) if a.step == "balance"
                   else apply_rows(src, dst, base_file(GAMEPARAM), TABLES))
    except GuardError as e:
        print(f"ERROR (guard): {e}", file=sys.stderr)
        return 2
    print(json.dumps(rep, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
