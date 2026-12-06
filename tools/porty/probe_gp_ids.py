"""Read-only: per-table row-ID diff (no paramdef needed) of port GameParams against the c0000 main-mod GameParam."""
from __future__ import annotations

import ntpath
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO, load_soulsformats, read_binder, read_file  # noqa: E402

BASE = REPO / r"dist\mods\c0000_er_engine\files\param\GameParam\GameParam.parambnd.dcx"
CAND = {
    "c5800_port": REPO / r"gemini\c5800_port\poc_mod\files\param\GameParam\GameParam.parambnd.dcx",
    "c5800_vfx": REPO / r"gemini\c5800_vfx_poc\poc_mod\files\param\GameParam\GameParam.parambnd.dcx",
    "goldfrey": REPO / r"gemini\goldfrey_port\poc_mod\files\param\GameParam\GameParam.parambnd.dcx",
}


def ids(sf, path):
    b = read_binder(sf.BND3, str(path))
    out = {}
    for f in b.Files:
        p = read_file(sf.PARAM, f.Bytes)
        out[ntpath.basename(str(f.Name))] = {int(r.ID) for r in p.Rows}
    return out


def ranges(s):
    s = sorted(s)
    out, i = [], 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and s[j + 1] == s[j] + 1:
            j += 1
        out.append(f"{s[i]}" if i == j else f"{s[i]}..{s[j]}")
        i = j + 1
    return ", ".join(out[:12]) + (" ..." if len(out) > 12 else "")


def main() -> int:
    sf = load_soulsformats()
    try:
        base = ids(sf, BASE)
    except Exception as e:  # noqa: BLE001
        print("base read failed (needs paramdef?)", str(e)[:200])
        return 1
    for k, p in CAND.items():
        print(f"== {k}  {p.stat().st_size} B")
        try:
            c = ids(sf, p)
        except Exception as e:  # noqa: BLE001
            print("   read failed", str(e)[:200])
            continue
        for t in sorted(c):
            add, rem = c[t] - base.get(t, set()), base.get(t, set()) - c[t]
            if add or rem:
                print(f"   {t}: +{len(add)} [{ranges(add)}] -{len(rem)} [{ranges(rem)}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
