"""Read-only: DS1 ladders — which models exist, how tall they are, and what a map registers.

A ladder in DS1R is a plain MSB Object part; the model decides (ObjectParam row id == model number has
isLadder = 1, and obj\\o####.objbnd.dcx carries an HKX next to the FLVER). The map's event 0 must call
RegisterLadder (2009[0]) with two event flags and the part's EntityID.

  python -B tools\\porty\\probe_drabina.py --heights          # all ladder models, sorted by height
  python -B tools\\porty\\probe_drabina.py --map m15_00_00_00 # parts, models, RegisterLadder, free ids/flags
"""
from __future__ import annotations

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_binder, read_file  # noqa: E402

GAME = Path(r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED")
SF_DIR = r"G:\Projekty\workspace\ds1-elden-port\work\scratch\sf\pub"


def ladder_rows(sf):
    bnd = read_binder(sf.BND3, str(GAME / r"param\GameParam\GameParam.parambnd.dcx"))
    entry = next(f for f in bnd.Files if "OBJECTPARAM" in str(f.Name).upper())
    defs = read_binder(sf.BND3, str(GAME / r"paramdef\paramdef.paramdefbnd.dcx"))
    pdef = read_file(sf.PARAMDEF, next(f for f in defs.Files if "OBJECTPARAM" in str(f.Name).upper()).Bytes)
    param = read_file(sf.PARAM, entry.Bytes)
    param.ApplyParamdefCarefully(pdef)
    key = next(str(c.Def.InternalName) for c in param.Rows[0].Cells if "adder" in str(c.Def.InternalName).lower())
    return [int(r.ID) for r in param.Rows if r[key].Value], key


def model_height(sf, num: int):
    p = GAME / "obj" / f"o{num}.objbnd.dcx"
    if not p.exists():
        return None, "no objbnd"
    bnd = read_binder(sf.BND3, str(p))
    fl = [f for f in bnd.Files if str(f.Name).lower().endswith(".flver")]
    hkx = [f for f in bnd.Files if str(f.Name).lower().endswith(".hkx")]
    if not fl:
        return None, "no flver"
    f = read_file(sf.FLVER2, fl[0].Bytes)
    try:
        lo, hi = f.Header.BoundingBoxMin, f.Header.BoundingBoxMax
        h = float(hi.Y) - float(lo.Y)
        if h > 0.01:
            return h, f"bbox, hkx={len(hkx)}"
    except Exception:  # noqa: BLE001
        pass
    ys = [float(v.Position.Y) for m in f.Meshes for vb in m.VertexBuffers for v in vb.Vertices]
    return (max(ys) - min(ys) if ys else 0.0), f"vertices, hkx={len(hkx)}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--heights", action="store_true")
    ap.add_argument("--map", default=None)
    ap.add_argument("--range", type=float, nargs=2, default=[0.0, 99.0])
    ap.add_argument("--models", nargs="*", type=int, default=[], help="bbox details for these model numbers")
    a = ap.parse_args()
    sf = load_soulsformats(SF_DIR)
    rows, key = ladder_rows(sf)
    print(f"ObjectParam.{key}: {len(rows)} ladder rows")

    if a.heights:
        out = []
        for n in sorted(rows):
            h, how = model_height(sf, n)
            if h is not None and a.range[0] <= h <= a.range[1]:
                out.append((h, n, how))
        out.sort()
        for h, n, how in out:
            print(f"   o{n:<5} {h:6.2f} m  ({how})")
        print(f"   ({len(out)} models in range {a.range})")

    if a.models:
        print("\n== model bounding boxes (origin = part Position)")
        for n in a.models:
            p = GAME / "obj" / f"o{n}.objbnd.dcx"
            bnd = read_binder(sf.BND3, str(p))
            names = [str(f.Name).replace("\\", "/").split("/")[-1] for f in bnd.Files]
            fl = next(f for f in bnd.Files if str(f.Name).lower().endswith(".flver"))
            f = read_file(sf.FLVER2, fl.Bytes)
            lo, hi = f.Header.BoundingBoxMin, f.Header.BoundingBoxMax
            print(f"   o{n}: Y {float(lo.Y):.2f}..{float(hi.Y):.2f} (h {float(hi.Y) - float(lo.Y):.2f}), "
                  f"X {float(lo.X):.2f}..{float(hi.X):.2f}, Z {float(lo.Z):.2f}..{float(hi.Z):.2f}")
            print(f"      files: {names}, dummies {f.Dummies.Count}, bones {f.Bones.Count}")
            for d in f.Dummies:
                print(f"      dummy at {float(d.Position.X):+.2f} {float(d.Position.Y):+.2f} {float(d.Position.Z):+.2f}")

    if a.map:
        msb = read_file(sf.MSB1, str(GAME / "map" / "MapStudio" / f"{a.map}.msb"))
        lad = {f"o{n}" for n in rows}
        print(f"\n== {a.map}: ladder parts")
        for p in msb.Parts.Objects:
            if str(p.ModelName) in lad:
                print(f"   {str(p.Name):16} model {str(p.ModelName):7} eid {int(p.EntityID):8} "
                      f"pos {float(p.Position.X):.2f} {float(p.Position.Y):.2f} {float(p.Position.Z):.2f} "
                      f"rotY {float(p.Rotation.Y):.1f} coll {str(p.CollisionName)}")
        have = {str(m.Name) for m in msb.Models.Objects}
        print(f"   ladder models present in Models.Objects: {sorted(have & lad)}")
        em = read_file(sf.EMEVD, str(GAME / "event" / f"{a.map}.emevd.dcx"))
        print("   RegisterLadder (2009[0]):")
        used_flags, used_eids = set(), set()
        for e in em.Events:
            for x in e.Instructions:
                d = bytes(x.ArgData)
                if int(x.Bank) == 2009 and int(x.ID) == 0 and len(d) >= 12:
                    f1, f2, ent = struct.unpack_from("<iii", d)
                    print(f"      event {int(e.ID)}: start {f1} stop {f2} entity {ent}")
                    used_flags.update((f1, f2))
                    used_eids.add(ent)
        all_flags = set()
        for e in em.Events:
            for x in e.Instructions:
                d = bytes(x.ArgData)
                for off in range(0, len(d) - 3, 4):
                    v = struct.unpack_from("<i", d, off)[0]
                    if 11500000 <= v <= 11500099:
                        all_flags.add(v)
        free = [v for v in range(11500010, 11500060) if v not in all_flags]
        print(f"   flags 115000xx seen anywhere in the script: {sorted(all_flags)}")
        print(f"   first free flag pairs: {free[:8]}")
        eids = {int(p.EntityID) for p in msb.Parts.Objects} | {int(p.EntityID) for p in msb.Parts.Enemies}
        print(f"   free entity ids near the ladder pool: "
              f"{[v for v in range(1501144, 1501160) if v not in eids][:8]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())