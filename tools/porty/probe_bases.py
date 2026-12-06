"""Read-only: compare candidate base files (GameParam row sets, m18 luabnd entries, msb parts)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import PARAM_TABLES, REPO, ensure_soulstruct, load_soulsformats, open_param, read_binder  # noqa: E402

GP = {
    "c0000": REPO / r"dist\mods\c0000_er_engine\files\param\GameParam\GameParam.parambnd.dcx",
    "bosses_param": REPO / r"dist\mods\bossy_nightreign\files_bosses_param\param\GameParam\GameParam.parambnd.dcx",
    "c4100_v2": REPO / r"dist\mods\bossy_nightreign\files_c4100_v2\param\GameParam\GameParam.parambnd.dcx",
    "c4050_poc": REPO / r"gemini\c4050_port\poc_mod\files\param\GameParam\GameParam.parambnd.dcx",
}
LUA = {
    "c5370_p2": REPO / r"dist\mods\bossy_nightreign\files_c5370_p2\script\m18_00_00_00.luabnd.dcx",
    "c5370_soc": REPO / r"dist\mods\bossy_nightreign\files_c5370_soc\script\m18_00_00_00.luabnd.dcx",
    "c4050_poc": REPO / r"gemini\c4050_port\poc_mod\files\script\m18_00_00_00.luabnd.dcx",
}


def gp_rows(sf, path):
    bnd = read_binder(sf.BND3, str(path))
    out = {}
    for pname, dname in PARAM_TABLES:
        try:
            _, p = open_param(sf, bnd, pname, dname)
        except Exception as e:  # noqa: BLE001
            out[pname] = f"ERR {e}"
            continue
        out[pname] = {int(r.ID): "|".join(str(c.Value) for c in r.Cells) for r in p.Rows}
    return out


def main() -> int:
    sf = load_soulsformats()
    data = {k: gp_rows(sf, v) for k, v in GP.items()}
    base = data["c0000"]
    for k, d in data.items():
        print(f"== GameParam {k}  size={GP[k].stat().st_size}")
        for t, rows in d.items():
            if isinstance(rows, str):
                print("  ", t, rows)
                continue
            if k == "c0000":
                print(f"   {t}: {len(rows)} rows")
                continue
            b = base[t]
            added = sorted(set(rows) - set(b))
            removed = sorted(set(b) - set(rows))
            changed = sorted(i for i in set(rows) & set(b) if rows[i] != b[i])
            print(f"   {t}: {len(rows)} rows | +{len(added)} -{len(removed)} ~{len(changed)} vs c0000"
                  f" | +{added[:6]}{'...' if len(added) > 6 else ''} ~{changed[:6]}")
    ensure_soulstruct()
    from soulstruct.containers import Binder
    for k, v in LUA.items():
        b = Binder.from_path(v)
        ents = [(int(e.entry_id), e.name) for e in b.entries]
        print(f"== luabnd {k} size={v.stat().st_size} entries={len(ents)} max_id<1e6="
              f"{max(i for i, _ in ents if i < 1000000)}")
        print("   ", [n for i, n in ents if i < 1000000][-8:])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
