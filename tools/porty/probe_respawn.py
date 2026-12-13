"""Read-only probe: why does a ported enemy come back after resting at a bonfire?

Checks two vanilla mechanisms:
  1. EMEVD event RestBehavior (0 Default = no effect on rest, 1 Restart, 2 End) of the game's own
     "stays dead after the kill" events (2004[5] disable + 2004[4] force death),
  2. NpcParam.disableRespawn of the ported rows vs vanilla bosses / unique enemies.

  python -B tools\\porty\\probe_respawn.py [--param <GameParam.parambnd.dcx>]
"""
from __future__ import annotations

import argparse
import struct
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, open_param, read_binder, read_file  # noqa: E402

VAN = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
MAPS = ("m15_00_00_00", "m15_01_00_00", "m12_00_00_00", "m18_00_00_00")
PORT_NPCS = (580000, 472000, 581000, 405000)


def char_ops(ev):
    """(bank, id, entity) of character instructions 2004[1/4/5] and flag writes 2003[2]."""
    out = []
    for x in ev.Instructions:
        b, i, d = int(x.Bank), int(x.ID), bytes(x.ArgData)
        if b == 2004 and i in (1, 4, 5, 40) and len(d) >= 4:
            out.append((b, i, struct.unpack_from("<i", d)[0]))
        elif b == 2003 and i == 2 and len(d) >= 4:
            out.append((b, i, struct.unpack_from("<i", d)[0]))
    return out


def probe_map(sf, map_id: str, names: dict):
    p = VAN / "event" / f"{map_id}.emevd.dcx"
    em = read_file(sf.EMEVD, str(p))
    hist = Counter(int(e.RestBehavior) for e in em.Events)
    print(f"\n== {map_id}: {em.Events.Count} events, RestBehavior histogram {dict(hist)}")
    hits = []
    for e in em.Events:
        ops = char_ops(e)
        if any(b == 2004 and i in (4, 5) for b, i, _ in ops):
            hits.append((int(e.ID), int(e.RestBehavior), ops))
    print(f"   events touching character enable/death: {len(hits)}; "
          f"rest histogram {dict(Counter(r for _, r, _ in hits))}")
    for eid, rest, ops in hits[:14]:
        nm = names.get(eid, "")
        print(f"   {eid} rest={rest} {nm[:44]!r} ops={ops[:8]}")
    for eid in (11805392, 11800001, 11500880, 11510880, 11200880):
        for e in em.Events:
            if int(e.ID) == eid:
                print(f"   LOOKUP {eid} rest={int(e.RestBehavior)} instr={e.Instructions.Count} ops={char_ops(e)[:10]}")


def probe_param(sf, path: Path):
    bnd = read_binder(sf.BND3, str(path))
    _, np = open_param(sf, bnd, "NpcParam", "NpcParam")
    print(f"\n== NpcParam {path}: {np.Rows.Count} rows")
    on = []
    for r in np.Rows:
        c = {str(x.Def.InternalName): x.Value for x in r.Cells}
        rid = int(r.ID)
        dr = int(c.get("disableRespawn", 0))
        if dr:
            on.append(rid)
        if rid in PORT_NPCS or rid in (269000, 287000, 233000, 241000, 223200, 286000,
                                       271100, 527000, 236000, 537000):
            print(f"   row {rid}: disableRespawn={dr}")
    print(f"   vanilla+ports rows with disableRespawn=1: {len(on)}; sample {sorted(on)[:25]}")


def emedf_names(sf):
    """(bank, id) -> instruction name from soulstruct's ds1-common.emedf.json (DS1R uses the PTDE table)."""
    import json
    p = (Path(r"C:\Users\nemos\workspace\toolsy\soulstruct\src\soulstruct\darksouls1ptde\events\emevd")
         / "ds1-common.emedf.json")
    d = json.loads(p.read_text(encoding="utf-8"))
    out = {}
    for cls in d["main_classes"] + d["extra_classes"]:
        for i in cls["instrs"]:
            out[(int(cls["index"]), int(i["index"]))] = str(i["name"])
    return out


def dump_events(sf, map_id: str, ids: list[int], names: dict, inames: dict | None = None):
    em = read_file(sf.EMEVD, str(VAN / "event" / f"{map_id}.emevd.dcx"))
    for e in em.Events:
        if int(e.ID) not in ids:
            continue
        print(f"\n-- {map_id} event {int(e.ID)} rest={int(e.RestBehavior)} {names.get(int(e.ID), '')!r}")
        for k, x in enumerate(e.Instructions):
            d = bytes(x.ArgData)
            ints = struct.unpack(f"<{len(d) // 4}i", d[: len(d) // 4 * 4]) if len(d) >= 4 else ()
            nm = (inames or {}).get((int(x.Bank), int(x.ID)), "")
            print(f"   {k:2} {int(x.Bank)}[{int(x.ID)}] {nm} {ints}")


def probe_msb(sf, map_id: str, entities: list[int]):
    msb = read_file(sf.MSB1, str(VAN / "map" / "MapStudio" / f"{map_id}.msb"))
    for p in msb.Parts.Enemies:
        if int(p.EntityID) in entities:
            print(f"   MSB {map_id} entity {int(p.EntityID)} {p.Name}: NPCParamID={int(p.NPCParamID)} "
                  f"CharaInitID={int(p.CharaInitID)}")


def probe_built(sf, root: Path, inames: dict):
    """Our own port events in the built package (dist), to see what actually ships."""
    from porty_m15 import PORTS
    for port, s in PORTS.items():
        m = s["map"]
        p = root / "event" / f"{m}.emevd.dcx"
        if not p.exists():
            print(f"\n(brak {p})")
            continue
        em = read_file(sf.EMEVD, str(p))
        for e in em.Events:
            if int(e.ID) != int(s["event_base"]):
                continue
            print(f"\n-- BUILT {port} {m} event {int(e.ID)} rest={int(e.RestBehavior)}")
            for k, x in enumerate(e.Instructions):
                d = bytes(x.ArgData)
                ints = struct.unpack(f"<{len(d) // 4}i", d[: len(d) // 4 * 4]) if len(d) >= 4 else ()
                nm = inames.get((int(x.Bank), int(x.ID)), "")
                print(f"   {k:2} {int(x.Bank)}[{int(x.ID)}] {nm} {ints}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--param", type=Path,
                    default=Path(r"G:\Projekty\workspace\ds1-elden-port\dist\mods\bossy_nightreign\files_porty\param\GameParam\GameParam.parambnd.dcx"))
    ap.add_argument("--maps", nargs="*", default=list(MAPS))
    ap.add_argument("--sf-dir", type=Path, default=Path(r"G:\Projekty\workspace\ds1-elden-port\work\scratch\sf\pub"))
    ap.add_argument("--dump", nargs="*", default=[], help="map:eventid, e.g. m12_00_00_00:11200800")
    ap.add_argument("--msb", nargs="*", default=[], help="map:entityid, e.g. m12_00_00_00:1200200")
    ap.add_argument("--built", type=Path, default=None, help="files_porty dir of the built package")
    a = ap.parse_args()
    sf = load_soulsformats(str(a.sf_dir))
    inames = emedf_names(sf) if (a.dump or a.built) else {}
    if a.built:
        probe_built(sf, a.built, inames)
    for spec in a.dump:
        m, eid = spec.split(":")
        lp = VAN / "event" / f"{m}.emeld.dcx"
        nm = {}
        if lp.exists():
            nm = {int(e.ID): str(e.Name or "") for e in read_file(sf.EMELD, str(lp)).Events}
        dump_events(sf, m, [int(eid)], nm, inames)
    for spec in a.msb:
        m, ent = spec.split(":")
        probe_msb(sf, m, [int(ent)])
    if a.dump or a.msb:
        return 0
    for m in a.maps:
        names = {}
        lp = VAN / "event" / f"{m}.emeld.dcx"
        if lp.exists():
            try:
                lm = read_file(sf.EMELD, str(lp))
                names = {int(e.ID): str(e.Name or "") for e in lm.Events}
            except Exception as ex:  # names are a nicety only
                print(f"   (emeld unreadable: {ex})")
        probe_map(sf, m, names)
    if a.param.exists():
        probe_param(sf, a.param)
    else:
        print(f"\n(brak paramu: {a.param})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())