"""Generic idempotent GameParam row copy: rows of --src in the given ID ranges are added to --in (collision = error).

Used for c5800 (Devonia) base rows, which have no apply script of their own (they exist only in
gemini\\c5800_port\\poc_mod). Example:
  --table NpcParam=NpcParam:580000-580000 --table AtkParam_Npc=AtkParam:580000-580015
A table is `<param file name>=<paramdef name>:<lo>-<hi>`; several ranges per table: repeat --table.
Same semantic as apply_kaiden_gameparam.py: missing -> added, identical -> kept, different -> exit 2.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, open_param, read_binder, row_cells, to_memory  # noqa: E402


def parse_table(s: str):
    name, rest = s.split("=", 1)
    dname, rng = rest.split(":", 1)
    lo, hi = rng.split("-", 1)
    return name, dname, int(lo), int(hi)


def apply_rows(in_path: Path, out_path: Path, src_path: Path, tables) -> dict:
    sf = load_soulsformats()
    src, base = read_binder(sf.BND3, str(src_path)), read_binder(sf.BND3, str(in_path))
    rep: dict = {}
    for pname, dname, lo, hi in tables:
        _, sp = open_param(sf, src, pname, dname)
        rows = [r for r in sp.Rows if lo <= int(r.ID) <= hi]
        if not rows:
            raise RuntimeError(f"{pname}: no rows in {lo}..{hi} in source")
        bf, bp = open_param(sf, base, pname, dname)
        by_id = {int(r.ID): r for r in bp.Rows}
        added = same = 0
        for r in rows:
            rid = int(r.ID)
            if rid in by_id:
                if row_cells(by_id[rid]) != row_cells(r):
                    print(f"ERROR (collision): {pname} ID {rid} exists with different content", file=sys.stderr)
                    raise SystemExit(2)
                same += 1
                continue
            pos = next((i for i, x in enumerate(bp.Rows) if int(x.ID) > rid), bp.Rows.Count)
            bp.Rows.Insert(pos, sf.PARAM.Row(r))
            added += 1
        bf.Bytes = to_memory(bp.Write())
        rep[f"{pname}:{lo}-{hi}"] = {"added": added, "already_present": same, "rows_total": bp.Rows.Count}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_path.with_name(out_path.name + ".tmp")
    base.Write(str(tmp))
    tmp.replace(out_path)
    return rep


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--in", dest="in_path", type=Path, required=True)
    ap.add_argument("--out", dest="out_path", type=Path, required=True)
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--table", action="append", required=True, type=parse_table)
    a = ap.parse_args()
    print(json.dumps(apply_rows(a.in_path, a.out_path, a.src, a.table), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
