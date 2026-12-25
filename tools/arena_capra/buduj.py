"""buduj.py - builds the wider Capra Demon arena (m10_01_00_00) on top of a base folder.

  python tools/arena_capra/buduj.py [--base DIR] [--out DIR] [--only bryly,kolizja,nawigacja,msb]   default: the normal pack (files_porty over the game) -> dist/mods/arena_proba/files
  python tools/arena_capra/buduj.py sprawdz [--base DIR] [--out DIR]                                proves that every foreign entry is the same as in the base

--base: a pack folder (map/..., event/...); files it lacks come from the game. Only the entries of the arena change, so packs of other threads can be the base. In the event script one event changes (zdarzenia.py). Numbers: uklad.py."""
import argparse, math, ntpath, sys
from pathlib import Path
import numpy as np
from scena import GAME, MAP, REPO, find, msb, read_file, to_world
import uklad as U
PIECES = ("m2330B1", "m2338B1", "m2343B1", "m2344B1", "m2345B1", "m2350B1"); MODEL = "1122B1"


def do_msb(out, base=None):
    from System.Numerics import Vector3
    M = msb(base); n = 0
    for p in M.Parts.Enemies:
        if int(p.EntityID) in U.PLACES:
            u, w = U.PLACES[int(p.EntityID)]; x, y, z = to_world((u, 0.0, w)); dx, _, dz = to_world((0, 0, 0)) - to_world((u, 0, w)); p.Position = Vector3(x, y, z); r = math.degrees(math.atan2(dx, dz)) + 180; p.Rotation = Vector3(0, (r + 180) % 360 - 180, 0); n += 1; print(f"  {p.Name} {int(p.EntityID)} -> {x:.2f} {y:.2f} {z:.2f}, turned {(r + 180) % 360 - 180:.0f}")
    for r in M.Regions.GetEntries():
        if int(r.EntityID) == U.MUSIC[0]: q = r.Position; from_ = (q.X, q.Y, q.Z); x, _, z = to_world((U.MUSIC[1], 0, 9.11)); r.Position = Vector3(x, q.Y, z); r.Shape.Depth = U.MUSIC[2]; n += 1; print("  region", U.MUSIC[0], from_, "->", (round(float(x), 2), round(float(z), 2)))
        if int(r.EntityID) == U.START[0]: x, _, z = to_world((U.START[1], 0, U.START[3] + U.START[4] / 2)); r.Position = Vector3(x, r.Position.Y, z); r.Shape.Width, r.Shape.Depth = U.START[2], U.START[4]; n += 1; print("  region", U.START[0], "starts at w", U.START[3])
    assert n == len(U.PLACES) + 2, n
    # wall torches: copies of a stock torch (point, flame effect, point light), new entries at the end of their lists
    sfx = next(e for e in M.Events.SFX if int(e.EffectID) == U.TORCH_SFX); lamp = next(e for e in M.Events.Lights if int(e.PointLightID) == U.TORCH_LIGHT); spot = next(r for r in M.Regions.GetEntries() if str(r.Name) == str(sfx.RegionName)); num = max(int(e.EventID) for e in M.Events.GetEntries())
    for i, (u, h, w, side) in enumerate(U.TORCHES):
        x, y, z = to_world(U.flame((u, h, w), side)); r = spot.DeepCopy(); r.Name = f"{U.OWN} {i + 1:02d}"; r.Position = Vector3(float(x), float(y), float(z)); M.Regions.Regions.Add(r)
        for src, lst, tag in ((sfx, M.Events.SFX, "SFX"), (lamp, M.Events.Lights, "PL")): e = src.DeepCopy(); num += 1; e.Name, e.EventID, e.PartName, e.RegionName = f"{tag} {U.OWN} {i + 1:02d}", num, "m2330B1", str(r.Name); lst.Add(e)
    print("  torches:", len(U.TORCHES)); d = Path(out) / f"map/MapStudio/{MAP}.msb"; d.parent.mkdir(parents=True, exist_ok=True); M.Write(str(d))


def fields(o):
    out = {}
    for a in dir(o):
        if a[0].isupper() and not callable(v := getattr(o, a)):
            if hasattr(v, "Width") or hasattr(v, "Radius") or "Shape" in str(type(v)): v = [type(v).__name__] + [getattr(v, k, None) for k in ("Width", "Depth", "Height", "Radius")]
            elif "Vector" not in type(v).__name__ and not isinstance(v, str) and hasattr(v, "__iter__"): v = [str(x) for x in v]
            out[a] = str(v)
    return out


def check(out, base=None, event_base=None):
    from soulstruct.base.maps.navmesh.mcp import MCP
    from soulstruct.containers import Binder
    A, B = msb(base), msb(out); bad = 0
    for kind in ("Parts", "Regions", "Events", "Models"):
        a, b = list(getattr(A, kind).GetEntries()), list(getattr(B, kind).GetEntries()); ch = []; new = [str(x.Name) for x in b if U.OWN in str(x.Name)]; b = [x for x in b if U.OWN not in str(x.Name)]; assert [str(x.Name) for x in a] == [str(x.Name) for x in b], kind
        for x, y in zip(a, b):
            f, g = fields(x), fields(y); D = [k for k in f if f[k] != g.get(k)]
            if D: ch.append((int(getattr(x, "EntityID", -1)), D))
        own = {*U.PLACES, U.MUSIC[0], U.START[0]}; extra = [c for c in ch if c[0] not in own or set(c[1]) - {"Position", "Rotation", "Shape"}]; bad += len(extra); print(f"  msb {kind}: {len(a)} entries, new {len(new)}, changed {ch}", "FOREIGN CHANGED" if extra else "")
    for rel in (f"h{MAP[1:]}.hkxbhd", f"l{MAP[1:]}.hkxbhd", f"{MAP}.nvmbnd.dcx"):
        a, b = (Binder.from_path(p) for p in (find(f"map/{MAP}/{rel}", base), find(f"map/{MAP}/{rel}", out))); assert [(str(x.path), x.entry_id, x.flags) for x in a.entries] == [(str(x.path), x.entry_id, x.flags) for x in b.entries], rel
        ch = [ntpath.basename(str(x.path)) for x, y in zip(a.entries, b.entries) if bytes(x.data) != bytes(y.data)]; bad += len([c for c in ch if MODEL not in c]); print(f"  {rel}: {len(a.entries)} entries, changed {ch}")
    a, b = (MCP.from_path(find(f"map/{MAP}/{MAP}.mcp", r)) for r in (base, out)); ch = [i for i, (x, y) in enumerate(zip(a.aabbs, b.aabbs)) if repr(x) != repr(y)]; assert len(a.aabbs) == len(b.aabbs); bad += len(ch) != 1; print("  mcp boxes changed:", ch, "of", len(a.aabbs))
    F = sorted(str(p.relative_to(out)).replace("\\", "/") for p in Path(out).rglob("*") if p.is_file()); own = {f"event/{MAP}.emevd.dcx"} | {f"map/{MAP}/{n}A10.flver.dcx" for n in PIECES} | {f"map/{MAP}/{x}" for x in (f"h{MAP[1:]}.hkxbhd", f"h{MAP[1:]}.hkxbdt", f"l{MAP[1:]}.hkxbhd", f"l{MAP[1:]}.hkxbdt", f"{MAP}.nvmbnd.dcx", f"{MAP}.mcp")} | {f"map/MapStudio/{MAP}.msb"}
    print("  files in the pack beyond the arena:", [f for f in F if f not in own]); print("  missing:", sorted(own - set(F))); bad += len(own - set(F))
    if base: over = [n for n in PIECES if (Path(base) / f"map/{MAP}/{n}A10.flver.dcx").exists()]; print("  pieces the base had changed already (built on top of them):", over)
    import zdarzenia; bad += zdarzenia.check(out, event_base or base)
    print("OK, every foreign entry is unchanged" if not bad else f"PROBLEMS: {bad}"); return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("what", nargs="?", default="buduj"); ap.add_argument("--base", default=str(REPO / "dist/mods/bossy_nightreign/files_porty")); ap.add_argument("--out", default=str(REPO / "dist/mods/arena_proba/files")); ap.add_argument("--only", default="bryly,kolizja,nawigacja,msb,zdarzenia"); ap.add_argument("--event-base", help="folder with the event script to build on, when it is not --base (a pack below this one that adds events)"); a = ap.parse_args(); eb = a.event_base or a.base
    if a.what == "sprawdz": sys.exit(1 if check(a.out, a.base, eb) else 0)
    assert not a.base or Path(a.base).resolve() != Path(a.out).resolve(), "base and out must differ: the edits are not repeatable on their own result"
    for s in a.only.split(","):
        print(s, flush=True)
        if s == "msb": do_msb(a.out, a.base)
        elif s == "zdarzenia": import zdarzenia; zdarzenia.build(a.out, eb)
        else: import importlib; importlib.import_module({"bryly": "bryly_areny"}.get(s, s)).build(a.out, a.base)
