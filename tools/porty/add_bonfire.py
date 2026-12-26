"""Adds one new bonfire to a map (MSB + EMEVD), as a copy of a bonfire the map already has.

  python tools/porty/add_bonfire.py --spot izalith --msb IN.msb --emevd IN.emevd.dcx --out FILES_DIR

A DS1 bonfire is four entries: object o0200 (entity E), character c1000 (E - 1000, carries the menu through its TalkID), spawn point event +
region (E + 1000) and the map script's RegisterBonfire 2009[3](flag, E, distance, angle, kindle level). The talk files of all bonfires are
identical; the copy uses a spare talk id of the map, or a new file added to the map's talk binder when there is none (izalith)."""
import argparse, ntpath, struct, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
from porty_common import load_soulsformats  # noqa: E402
from sfbridge import net_bytes, read_binder, read_file  # noqa: E402

GAME = Path(r"F:/SteamLibrary/steamapps/common/DARK SOULS REMASTERED")

SPOTS = {
    # Lost Izalith, inside the small tower on the way to Bed of Chaos, 45 m before the fog (floor: probe_teren.py). The platform in front of
    # the bridge itself does not work: the Daughter of Chaos stands there and burns everything around her.
    "izalith": dict(map="m14_01_00_00", src=1411960, new=1411965, flag=11410952, talk=141005, pos=(421.4, -359.1, 359.6), spawn=(421.4, -359.1, 358.1),
                    yaw=180.0, collision="h1036B1"),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--spot", required=True, choices=SPOTS)
    for n in ("msb", "emevd", "out"):
        ap.add_argument(f"--{n}", type=Path, required=True)
    a = ap.parse_args(); a.msb, a.emevd, a.out = a.msb.resolve(), a.emevd.resolve(), a.out.resolve(); s = SPOTS[a.spot]
    sf = load_soulsformats(); from System.Numerics import Vector3
    M, E = read_file(sf.MSB1, str(a.msb)), read_file(sf.EMEVD, str(a.emevd)); new, src = s["new"], s["src"]
    ids = [int(x.EntityID) for g in ("Objects", "Enemies") for x in getattr(M.Parts, g)] + [int(x.EntityID) for x in M.Events.SpawnPoints]
    assert not {new, new - 1000, new + 1000} & set(ids), "entity taken"
    assert struct.pack("<i", s["flag"]) not in b"".join(bytes(i.ArgData) for e in E.Events for i in e.Instructions), "flag used by the script"
    names = {str(p.Name) for p in M.Parts.GetEntries()}; assert s["collision"] in {str(c.Name) for c in M.Parts.Collisions}, "collision"
    y0 = float(next(x for x in M.Parts.Objects if int(x.EntityID) == src).Position.Y)
    for grp, off, model in (("Objects", 0, "o0200"), ("Enemies", -1000, "c1000")):
        L = getattr(M.Parts, grp); o = next(x for x in L if int(x.EntityID) == src + off); n = o.DeepCopy(); n.EntityID = new + off
        k = next(k for k in range(9000) if f"{model}_{k:04d}" not in names and not any(f"{model}_{j:04d}" in names for j in range(k, k + 50))); n.Name = f"{model}_{k:04d}"
        n.Position = Vector3(s["pos"][0], s["pos"][1] + float(o.Position.Y) - y0, s["pos"][2]); n.CollisionName = s["collision"]
        if grp == "Enemies":
            n.TalkID = s["talk"]
        L.Add(n); print("part", n.Name, n.EntityID, n.Position, "collision", n.CollisionName)
    p = next(x for x in M.Events.SpawnPoints if int(x.EntityID) == src + 1000); r = next(q for q in M.Regions.Regions if str(q.Name) == str(p.SpawnPointName)).DeepCopy()
    r.Name = f"bonfire spawn {new}"; r.Position = Vector3(*s["spawn"]); r.Rotation = Vector3(0.0, s["yaw"], 0.0); M.Regions.Regions.Add(r)
    n = p.DeepCopy(); n.Name = f"bonfire {new}"; n.EntityID = new + 1000; n.SpawnPointName = r.Name; n.EventID = max(int(x.EventID) for x in M.Events.GetEntries()) + 1; M.Events.SpawnPoints.Add(n)
    # talk file: every bonfire needs its own (two sharing one TalkID: the second gets no prompt, tested 2026-12-25)
    rel = f"script/talk/{s['map']}.talkesdbnd.dcx"; B = read_binder(sf.BND3, str(GAME / rel)); name = lambda f: ntpath.basename(str(f.Name)).lower(); L = list(B.Files)
    if f"t{s['talk']}.esd" not in [name(f) for f in L]:
        own = next(int(x.TalkID) for x in M.Parts.Enemies if int(x.EntityID) == src - 1000); f0 = next(f for f in L if name(f) == f"t{own}.esd")
        n = type(f0)(f0.Flags, max(int(f.ID) for f in L) + 1, str(f0.Name).replace(str(own), str(s["talk"])), f0.Bytes); B.Files.Add(n); o = a.out / rel; o.parent.mkdir(parents=True, exist_ok=True); B.Write(str(o)); print("talk", n.Name, n.ID)
    done = 0
    for e in E.Events:
        for k, i in enumerate(list(e.Instructions)):
            d = bytes(i.ArgData)
            if (int(i.Bank), int(i.ID)) == (2009, 3) and struct.unpack_from("<i", d, 4)[0] == src:
                e.Instructions.Insert(k + 1, sf.EMEVD.Instruction(2009, 3, net_bytes(struct.pack("<ii", s["flag"], new) + d[8:]))); done += 1
                for q in e.Parameters:
                    if int(q.InstructionIndex) > k:
                        q.InstructionIndex = int(q.InstructionIndex) + 1
    assert done == 1, f"{done} RegisterBonfire lines of {src}"
    for obj, rel in ((M, f"map/MapStudio/{s['map']}.msb"), (E, f"event/{s['map']}.emevd.dcx")):
        o = a.out / rel; o.parent.mkdir(parents=True, exist_ok=True); obj.Write(str(o))
    c = read_file(sf.MSB1, str(a.out / f"map/MapStudio/{s['map']}.msb")); assert new in [int(x.EntityID) for x in c.Parts.Objects]; print("OK", a.out)


if __name__ == "__main__":
    main()
