"""Read-only probe for placing a ported boss on a new map (m15_00 / m15_01 ...).

For each --map/--pos pair prints, into one text file (never into the game folder):
  - enemies within --radius metres (name, model, EntityID, collision, distance),
  - the collision of the nearest enemy (candidate for CollisionName of the new part),
  - EntityIDs of the map (min/max, count) and a few free ones near the map's own range,
  - events/regions with EntityID within the radius,
  - EMEVD: ids of the events in the map script (to pick free ones) and Event IDs that look like boss events.
Plus ItemLotParam: are rows 472000 / 580000 / 405000 free in the base GameParam.

  python -B tools\\porty\\probe_miejsce.py --out work\\analizy\\rozstawienie_bossow\\probe.txt
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import DS1_PARAM_DEFS, REPO, load_soulsformats, open_param, read_binder, read_file  # noqa: E402

GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
BASE_PARAM = REPO / "dist" / "mods" / "bossy_nightreign" / "files_bosses_param" / "param" / "GameParam" / "GameParam.parambnd.dcx"
SPOTS = {
    "m15_01_00_00": ("Godfrey, Anor Londo?", (215.60, 179.00, 255.16)),
    "m15_00_00_00": ("Devonia, Sen roof?", (71.26, 67.00, 294.10)),
}


def dist(v, p):
    return math.sqrt((float(v.X) - p[0]) ** 2 + (float(v.Y) - p[1]) ** 2 + (float(v.Z) - p[2]) ** 2)


def probe_map(sf, out, mapname, label, pos, radius):
    out.append(f"\n=== {mapname}  {label}  pos={pos}")
    msb_path = GAME / "map" / "MapStudio" / f"{mapname}.msb"
    if not msb_path.exists():
        out.append(f"MSB missing: {msb_path}")
        return
    msb = read_file(sf.MSB1, str(msb_path))
    enemies = sorted(((dist(e.Position, pos), e) for e in msb.Parts.Enemies), key=lambda t: t[0])
    out.append(f"enemies total {len(enemies)}; nearest 12:")
    for d, e in enemies[:12]:
        out.append(f"  {d:7.1f} m  {e.Name:14s} {e.ModelName:7s} ent={int(e.EntityID):9d} col={e.CollisionName} npc={int(e.NPCParamID)}")
    out.append(f"within {radius} m: {sum(1 for d, _ in enemies if d <= radius)} enemies")
    if enemies:
        out.append(f"CollisionName candidate (nearest enemy): {enemies[0][1].CollisionName}")
    ents = sorted({int(x.EntityID) for grp in (msb.Parts.GetEntries(), msb.Regions.GetEntries(), msb.Events.GetEntries())
                   for x in grp if int(x.EntityID) > 0})
    out.append(f"EntityIDs: {len(ents)} used, min {ents[0] if ents else '-'}, max {ents[-1] if ents else '-'}")
    base = (ents[0] // 1000) * 1000 if ents else 0
    out.append(f"EntityID block base (pattern {base}+): free in 250..299 of it: "
               f"{[base + i for i in range(250, 300) if (base + i) not in set(ents)][:6]}")
    out.append("regions/events near the point:")
    n = 0
    for x in list(msb.Regions.GetEntries()):
        try:
            d = dist(x.Position, pos)
        except Exception:
            continue
        if d <= radius and n < 15:
            out.append(f"  region {d:6.1f} m {x.Name} ent={int(x.EntityID)}")
            n += 1
    ev_path = GAME / "event" / f"{mapname}.emevd.dcx"
    if ev_path.exists():
        em = read_file(sf.EMEVD, str(ev_path))
        ids = sorted(int(ev.ID) for ev in em.Events)
        out.append(f"EMEVD events: {len(ids)}; id range {ids[0]}..{ids[-1]}; ids: {ids[:60]}{' ...' if len(ids) > 60 else ''}")
    else:
        out.append(f"EMEVD missing: {ev_path}")
    lua = GAME / "script" / f"{mapname}.luabnd.dcx"
    out.append(f"luabnd present: {lua.exists()}")


def probe_lots(sf, out):
    out.append("\n=== ItemLotParam in base GameParam")
    try:
        bnd = read_binder(sf.BND3, str(BASE_PARAM))
        f, p = open_param(sf, bnd, "ItemLotParam", "ItemLotParam")
        have = {int(r.ID) for r in p.Rows}
        for rid in (405000, 472000, 580000):
            out.append(f"  row {rid}: {'USED' if rid in have else 'free'}")
        out.append(f"  rows total {len(have)}, max id {max(have)}")
    except Exception as e:  # noqa: BLE001
        out.append(f"  ItemLotParam probe failed: {type(e).__name__}: {e}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--radius", type=float, default=25.0)
    a = ap.parse_args()
    sf = load_soulsformats()
    out: list = []
    for m, (label, pos) in SPOTS.items():
        probe_map(sf, out, m, label, pos, a.radius)
    probe_lots(sf, out)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {a.out} ({len(out)} lines)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
