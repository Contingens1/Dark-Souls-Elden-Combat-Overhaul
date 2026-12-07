"""Puts the verified `porty_all` stage into dist\\mods\\bossy_nightreign\\files_porty (the folder `porty_er` already points at).

Dry run by default: prints which files would be added / replaced / removed. With --apply it first snapshots the current
files_porty to work\\snapshots\\PRZED_PORTY_M15_<stamp>\\files_porty, then makes files_porty equal to the stage and verifies
SHA-256 of every file. config_test_all.toml is NOT touched (its first `mods` entry `porty_er` -> files_porty stays).
Rollback: delete files_porty and copy the snapshot folder back under that name.

  python -B tools\\porty\\deploy_porty_all.py            # dry run
  python -B tools\\porty\\deploy_porty_all.py --apply
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import REPO  # noqa: E402

DST = REPO / r"dist\mods\bossy_nightreign\files_porty"
STAGE = REPO / r"work\porty\stage\porty_all\files"


def h(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if not (STAGE / r"param\GameParam\GameParam.parambnd.dcx").exists():
        print("stage missing: run build_porty_all.py and verify_porty_all.py first")
        return 2
    src = {p.relative_to(STAGE): p for p in STAGE.rglob("*") if p.is_file()}
    cur = {p.relative_to(DST): p for p in DST.rglob("*") if p.is_file()} if DST.exists() else {}
    add = sorted(k for k in src if k not in cur)
    rep = sorted(k for k in src if k in cur and h(src[k]) != h(cur[k]))
    rem = sorted(k for k in cur if k not in src)
    same = len(src) - len(add) - len(rep)
    print(f"stage {len(src)} files; add {len(add)}, replace {len(rep)}, unchanged {same}, remove {len(rem)}")
    for tag, lst in (("ADD", add), ("REPLACE", rep), ("REMOVE", rem)):
        for k in lst[:40]:
            print(f"  {tag} {k}")
    if not a.apply:
        print("dry run: nothing changed (use --apply)")
        return 0
    snap = REPO / "work" / "snapshots" / f"PRZED_PORTY_M15_{datetime.now():%Y-%m-%d_%H%M%S}" / "files_porty"
    snap.parent.mkdir(parents=True)
    if DST.exists():
        shutil.copytree(DST, snap)
        shutil.rmtree(DST)
    shutil.copytree(STAGE, DST)
    bad = [k for k in src if h(src[k]) != h(DST / k)]
    extra = [p for p in DST.rglob("*") if p.is_file() and p.relative_to(DST) not in src]
    print(f"snapshot: {snap}\ncopied {len(src)} files; sha mismatches {len(bad)}; extra files {len(extra)}")
    return 1 if bad or extra else 0


if __name__ == "__main__":
    raise SystemExit(main())
