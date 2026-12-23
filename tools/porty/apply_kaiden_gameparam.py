"""Idempotent GameParam apply script for c4050 (Kaiden Sellsword).

Copies the Kaiden rows from the finished gemini poc GameParam (--src) into ANY base GameParam (--in):
  NpcParam 405000, NpcThinkParam 405000, AtkParam_Npc 405000..405014, BehaviorParam 240500100..240500200,
and adds the riposte / backstab rows of kaiden\\kaiden_parry.py (ThrowParam 14050, 24050, 114050, 124050).
Rules: a row ID missing in the base is added; an identical row is left alone (idempotent); an ID that exists with
different content aborts with an error (collision). Nothing else in the base is touched.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent / "kaiden"))
from kaiden_parry import THROW_CHR, THROW_COPIES, apply_throw_rows  # noqa: E402
from porty_common import REPO, load_soulsformats, open_param, read_binder, row_cells, to_memory  # noqa: E402

DEFAULT_SRC = REPO / r"gemini\c4050_port\poc_mod\files\param\GameParam\GameParam.parambnd.dcx"

# (param file, paramdef, inclusive ID range)
KAIDEN_RANGES = (
    ("NpcParam", "NpcParam", 405000, 405000),
    ("NpcThinkParam", "NpcThinkParam", 405000, 405000),
    ("AtkParam_Npc", "AtkParam", 405000, 405014),
    ("BehaviorParam", "BehaviorParam", 240500100, 240500200),
)
EXPECTED_ROWS = {"NpcParam": 1, "NpcThinkParam": 1, "AtkParam_Npc": 15, "BehaviorParam": 15}


class CollisionError(RuntimeError):
    pass


def apply_gameparam(in_path: Path, out_path: Path, src_path: Path = DEFAULT_SRC) -> dict:
    sf = load_soulsformats()
    src = read_binder(sf.BND3, str(src_path))
    base = read_binder(sf.BND3, str(in_path))
    report: dict = {"in": str(in_path), "out": str(out_path), "src": str(src_path), "tables": {}}

    for pname, dname, lo, hi in KAIDEN_RANGES:
        _, sp = open_param(sf, src, pname, dname)
        src_rows = [r for r in sp.Rows if lo <= int(r.ID) <= hi]
        if len(src_rows) != EXPECTED_ROWS[pname]:
            raise RuntimeError(f"{pname}: source has {len(src_rows)} rows in {lo}..{hi}, expected {EXPECTED_ROWS[pname]}")
        bf, bp = open_param(sf, base, pname, dname)
        base_by_id = {int(r.ID): r for r in bp.Rows}
        added, same = [], []
        for r in src_rows:
            rid = int(r.ID)
            if rid in base_by_id:
                if row_cells(base_by_id[rid]) != row_cells(r) or str(base_by_id[rid].Name) != str(r.Name):
                    raise CollisionError(f"{pname} ID {rid} exists in base with different content")
                same.append(rid)
                continue
            new = sf.PARAM.Row(r)
            pos = next((i for i, x in enumerate(bp.Rows) if int(x.ID) > rid), bp.Rows.Count)
            bp.Rows.Insert(pos, new)
            added.append(rid)
        bf.Bytes = to_memory(bp.Write())
        report["tables"][pname] = {"rows_total": bp.Rows.Count, "added": len(added), "already_present": len(same)}

    _, tp = open_param(sf, base, "ThrowParam", "ThrowParam")
    throw = {int(r.ID): str(r["DefChrId"].Value) for r in tp.Rows if int(r.ID) in THROW_COPIES.values()}
    if throw and throw != {rid: str(THROW_CHR) for rid in THROW_COPIES.values()}:
        raise CollisionError(f"ThrowParam rows exist in base with different content: {throw}")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    base.Write(str(tmp))
    base.Dispose()
    src.Dispose()
    tmp.replace(out_path)
    report["tables"]["ThrowParam"] = "already present" if throw else apply_throw_rows(out_path)
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--src", type=Path, default=DEFAULT_SRC, help="finished GameParam with the Kaiden rows")
    a = ap.parse_args()
    try:
        print(json.dumps(apply_gameparam(a.in_path, a.out_path, a.src), indent=2))
    except CollisionError as e:
        print(f"ERROR (collision): {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
