"""Idempotent names step: adds the boss-bar names of the ports to NPC_name_.fmg (FMG ids 18 and its mirror 119) of
`msg\\<LANGUAGE>\\item.msgbnd.dcx` for every language folder of the game (Polish text in POLISH, English elsewhere;
name_text / name_text_pl in porty_m15.py). No mod overrides item.msgbnd today; Mod Engine takes the whole file from the first folder.

  python -B tools\\porty\\apply_portnames.py --out <dir>      # writes <dir>\\msg\\<LANGUAGE>\\item.msgbnd.dcx
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402
from porty_m15 import PORTS  # noqa: E402

GAME_MSG = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED\msg")
NPC_NAME_FMG_IDS = (18, 119)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    out_root = a.out.resolve()
    sf = load_soulsformats()
    report = {}
    for lang in sorted(p.name for p in GAME_MSG.iterdir() if (p / "item.msgbnd.dcx").exists()):
        names = {int(s["name_id"]): s["name_text_pl" if lang == "POLISH" else "name_text"] for s in PORTS.values() if "name_id" in s}
        bnd = read_binder(sf.BND3, str(GAME_MSG / lang / "item.msgbnd.dcx"))
        done = []
        for f in bnd.Files:
            if int(f.ID) not in NPC_NAME_FMG_IDS:
                continue
            fmg = read_file(sf.FMG, f.Bytes)
            have = {int(e.ID): e for e in fmg.Entries}
            for nid, text in names.items():
                if nid in have:
                    have[nid].Text = text
                else:
                    fmg.Entries.Add(sf.FMG.Entry(nid, text))
            f.Bytes = to_memory(fmg.Write())
            done.append(int(f.ID))
        if sorted(done) != sorted(NPC_NAME_FMG_IDS):
            raise RuntimeError(f"{lang}: NPC_name FMG ids {NPC_NAME_FMG_IDS} not both found (got {done})")
        dst = out_root / "msg" / lang / "item.msgbnd.dcx"
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".tmp")
        bnd.Write(str(tmp))
        tmp.replace(dst)
        chk = read_binder(sf.BND3, str(dst))
        for f in chk.Files:
            if int(f.ID) in NPC_NAME_FMG_IDS:
                ids = {int(e.ID): str(e.Text) for e in read_file(sf.FMG, f.Bytes).Entries}
                assert all(ids.get(n) == t for n, t in names.items()), f"{lang} FMG {int(f.ID)} readback"
        report[lang] = names
    print(json.dumps(report, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
