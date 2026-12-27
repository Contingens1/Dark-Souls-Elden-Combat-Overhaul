"""Centipede Demon: the lava of his arena does not burn while the fight lasts (m14_01).

The game applies the lava damage by the material of the floor triangle (HitMtrlParam row 27: SpEffect 4030 / 4031, an attack
every 0.2 s). The arena floor h0062B1 holds its lava as one mesh of material 327 (= 27 with the +300 of this room). Same way
as the Demon Prince's basin (h1008B1 -> h1088B1): a byte copy of the floor whose lava mesh is stone (303), switched on in
place of the game's floor when the fight starts. The lava on the way to Lost Izalith (h0064B1 ...) is another floor and stays.

  python tools/centipede_lava.py collision --in DIR --out DIR     DIR with h14_01_00_00.hkxbhd/.hkxbdt and l14_...
  python tools/centipede_lava.py msb       --in FILE --out FILE   adds the part h1062B1, gives h0062B1 an entity ID
  python tools/centipede_lava.py event     --in FILE --out FILE   adds the event that switches the floors
Every step may run again on its own output (nothing changes then)."""
import argparse, ntpath, struct, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "porty")); sys.path.insert(0, str(Path(__file__).resolve().parent))
from porty_common import load_soulsformats, read_file  # noqa: E402

MAP, FLOOR, COOL = "m14_01_00_00", "0062B1", "1062B1"
FLOOR_ID, COOL_ID, EVENT = 1413062, 1413162, 11415346
STARTED, DEAD = 11415383, 11410901   # the game's own: "went through the fog", "Centipede Demon defeated"
LAVA, STONE = 327, 303


def cool_copy(raw: bytes, prefix: str) -> bytes:
    """The floor's file with one changed number (material of the lava mesh) and its new name; all the rest is the game's."""
    import probe_kolizja_pod  # noqa: F401  (puts soulstruct-havok on the path)
    from soulstruct.havok.fromsoft.darksouls1r import CollisionHKX, MapCollisionModel
    h = CollisionHKX.from_bytes(raw); n = 0
    for s in h.physics_data.physics_data.systems:
        for rb in s.rigidBodies:
            ext = getattr(getattr(rb.collidable.shape, "child", None), "childShape", None)
            for m in getattr(ext, "materialArray", None) or []:
                if int(m.materialNameData) == LAVA:
                    m.materialNameData = STONE; n += 1
    assert n == 1, f"{prefix}{FLOOR}: {n} lava meshes"
    ref, end = h.to_bytes(), raw.find(b"TYPE"); d = [i for i in range(end) if raw[i] != ref[i]]
    assert len(d) == 1 and raw[d[0]:d[0] + 2] == struct.pack("<H", LAVA), f"unexpected difference: {d[:5]}"
    a, b = f"{prefix}{FLOOR}".encode(), f"{prefix}{COOL}".encode(); assert raw.count(a) == 1
    out = bytearray(raw); out[d[0]:d[0] + 2] = struct.pack("<H", STONE); i = raw.find(a); out[i:i + len(a)] = b
    was, now = MapCollisionModel.from_bytes(raw), MapCollisionModel.from_bytes(bytes(out))
    assert now.name == b.decode() and [int(m.material_index) for m in now.meshes] == [STONE if int(m.material_index) == LAVA else int(m.material_index) for m in was.meshes]
    assert all((p.vertices == q.vertices).all() and (p.faces == q.faces).all() for p, q in zip(was.meshes, now.meshes))
    return bytes(out)


def collision(src: Path, dst: Path):
    from soulstruct.containers import Binder, BinderEntry
    from soulstruct.dcx import compress, decompress
    for p in "hl":
        b = Binder.from_path(src / f"{p}14_01_00_00.hkxbhd"); by = {ntpath.basename(str(e.path)).lower(): e for e in b.entries}
        e = by[f"{p}{FLOOR}a14.hkx.dcx".lower()]; raw, kind = decompress(e.data); path = f"{MAP}\\{p}{COOL}A14.hkx.dcx"; new = cool_copy(raw, p)
        old = by.get(ntpath.basename(path).lower())
        if old is not None:
            assert decompress(old.data)[0] == new, f"{path} is already used by something else"
        else:
            b.add_entry(BinderEntry(data=compress(new, kind), entry_id=max(x.entry_id for x in b.entries) + 1, path=path, flags=e.flags))
        b.entries = sorted(b.entries, key=lambda x: str(x.path))   # the game wants them by name, numbered from 0
        for i, x in enumerate(b.entries):
            x.entry_id = i
        dst.mkdir(parents=True, exist_ok=True); o = dst / f"{p}14_01_00_00.hkxbhd"; b.write(o)
        for k in (o.with_name(o.name + ".bak"), o.with_suffix(".hkxbdt.bak")):
            k.unlink(missing_ok=True)
        r = {str(x.path): x for x in Binder.from_path(o).entries}
        assert decompress(r[path].data)[0] == new and list(r) == sorted(r) and all(r[str(x.path)].data == x.data for x in b.entries)
        print(f"{o.name}: {len(r)} floors, {path} added" if old is None else f"{o.name}: already there")


def msb(src: Path, dst: Path):
    sf = load_soulsformats(); m = read_file(sf.MSB1, str(src)); parts = {str(c.Name): c for c in m.Parts.Collisions}
    used = {int(x.EntityID) for x in m.Parts.GetEntries()} | {int(x.EntityID) for x in m.Regions.GetEntries()}; f = parts[f"h{FLOOR}"]
    if f"h{COOL}" not in parts:
        assert int(f.EntityID) == -1 and not used & {FLOOR_ID, COOL_ID}, "entity ID already used"
        f.EntityID = FLOOR_ID; c = f.DeepCopy(); c.Name = c.ModelName = f"h{COOL}"; c.EntityID = COOL_ID; m.Parts.Collisions.Add(c)
        k = sf.MSB1.Model.Collision(); k.Name = f"h{COOL}"; k.SibPath = f"N:\\FRPG\\data\\Model\\map\\{MAP}\\hkxwin\\h{COOL}.hkxwin"; m.Models.Collisions.Add(k)
    dst.parent.mkdir(parents=True, exist_ok=True); m.Write(str(dst)); r = {str(c.Name): int(c.EntityID) for c in read_file(sf.MSB1, str(dst)).Parts.Collisions}
    assert (r[f"h{FLOOR}"], r[f"h{COOL}"]) == (FLOOR_ID, COOL_ID); print(f"{dst.name}: h{COOL} = {COOL_ID}")


def event(src: Path, dst: Path):
    from sfbridge import net_bytes
    sf = load_soulsformats(); e = read_file(sf.EMEVD, str(src)); I = lambda b, k, d: sf.EMEVD.Instruction(b, k, net_bytes(d)); old = {int(x.ID) for x in e.Events}
    assert {STARTED, DEAD, 0} <= old
    if EVENT not in old:
        floor = lambda i, on: I(2011, 1, struct.pack("<iB3x", i, on)); v = sf.EMEVD.Event(EVENT); v.RestBehavior = sf.EMEVD.Event.RestBehaviorType.Restart
        for i in (floor(FLOOR_ID, 1), floor(COOL_ID, 0),                   # after a load or a rest: the game's own floor
                  I(1003, 2, struct.pack("<BBBxi", 0, 1, 0, DEAD)),        # defeated earlier: end, the lava burns as in the game
                  I(3, 0, struct.pack("<bBBxi", 0, 1, 0, STARTED)),        # wait for the fight
                  floor(COOL_ID, 1), floor(FLOOR_ID, 0)):                  # stays after the victory until the next load, so nobody burns while picking up the reward
            v.Instructions.Add(i)
        e.Events.Add(v); next(x for x in e.Events if int(x.ID) == 0).Instructions.Add(I(2000, 0, struct.pack("<iIi", 0, EVENT, 0)))
    dst.parent.mkdir(parents=True, exist_ok=True); e.Write(str(dst)); r = read_file(sf.EMEVD, str(dst)); assert sum(int(x.ID) == EVENT for x in r.Events) == 1; print(f"{dst.name}: event {EVENT}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("what", choices=("collision", "msb", "event"))
    ap.add_argument("--in", dest="src", type=Path, required=True); ap.add_argument("--out", dest="dst", type=Path, required=True); a = ap.parse_args()
    src, dst = a.src.resolve(), a.dst.resolve(); load_soulsformats(); globals()[a.what](src, dst)   # loading changes the working folder
