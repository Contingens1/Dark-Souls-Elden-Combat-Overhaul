"""
split_fall_loop.py - the fall loop after a jump gets its own animation ID; the game's fall pose goes back to 1550.

W-111 (2026-12-19, work/analizy/przeskok_nog/reports/przyczyna_1zh.md): one clip under a00_1550 cannot serve both
paths. The ER flight loop (a000_202040, put into a00_1550 by add_land_anims.py --fall-loop since 15.11) matches the end
of the ER jump clips (4-6 cm) but not DSR's landings after a ledge drop (42-57 cm: the foot pop); DSR's own 1550 matches
those landings (17-28 cm, as in the game) but not the end of the ER jump clips (35-38 cm). So:
  a00_1550.hkx  <- the game's own clip (c0000_a00_lo.anibnd.dcx of the game folder, read only)
  a00_1551.hkx  <- a000_202040 Jump_Loop (Player Animations Repository), new entry
  a00.tae 1551  <- clone of the TAE entry of 1550 (same events, own clip name)
er_engine.dll plays 1551 instead of 1550 on layers 8 / 24 while its own jump is in the air ([Jump] FallAfterJump).

Works on the mod's files (default dist/mods/c0000_er_engine/files/chr); re-running gives the same result.
Usage: python tools\\split_fall_loop.py [--chr <dir>] [--vanilla-chr <game chr>] [--check]
"""
from __future__ import annotations

import argparse
import ntpath
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, net_bytes, read_binder, read_file, to_memory  # noqa: E402
from add_land_anims import MAIN_CHR, REPO, write_binder  # noqa: E402

VANILLA_CHR = Path("F:/SteamLibrary/steamapps/common/DARK SOULS REMASTERED/chr")
FALL, NEW_ID, ER_LOOP = 1550, 1551, "a000_202040.hkx"


def by_name(bnd):
    return {ntpath.basename(str(f.Name)).lower(): f for f in bnd.Files}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chr", type=Path, default=MAIN_CHR)
    ap.add_argument("--vanilla-chr", type=Path, default=VANILLA_CHR)
    ap.add_argument("--check", action="store_true", help="only print what is in the files now")
    args = ap.parse_args(argv)
    load_soulsformats()
    from SoulsFormats import BND3, TAE, BinderFile
    from System import Array, Byte

    van = by_name(read_binder(BND3, str(args.vanilla_chr / "c0000_a00_lo.anibnd.dcx")))
    van_fall = bytes(van["a00_1550.hkx"].Bytes.ToArray())
    er_loop = (REPO / ER_LOOP).read_bytes()

    lo_path = args.chr / "c0000_a00_lo.anibnd.dcx"
    lo = read_binder(BND3, str(lo_path))
    files = by_name(lo)
    cur = bytes(files["a00_1550.hkx"].Bytes.ToArray())
    new = files.get(f"a00_{NEW_ID}.hkx")
    print(f"  now: a00_1550 = {'game' if cur == van_fall else 'ER loop' if cur == er_loop else 'other'} ({len(cur)} B), "
          f"a00_{NEW_ID} = {'missing' if new is None else ('ER loop' if bytes(new.Bytes.ToArray()) == er_loop else 'other')}")

    ani_path = args.chr / "c0000.anibnd.dcx"
    ani = read_binder(BND3, str(ani_path))
    tf = next(f for f in ani.Files if ntpath.basename(f.Name).lower() == "a00.tae")
    tae = read_file(TAE, tf.Bytes)
    src = next(a for a in tae.Animations if int(a.ID) == FALL)
    print(f"  TAE 1550: ref={src.AnimFileReference} u1={src.Unknown1} u2={src.Unknown2} name={src.AnimFileName} "
          f"events={src.Events.Count}")
    if args.check:
        return 0

    # HKX
    files["a00_1550.hkx"].Bytes = to_memory(Array[Byte](list(van_fall)))
    ref = files["a00_1550.hkx"]
    id_base = int(ref.ID) - FALL
    if new is not None:
        lo.Files.Remove(new)
    name = ntpath.join(ntpath.dirname(ref.Name), f"a00_{NEW_ID}.hkx")
    lo.Files.Add(BinderFile(ref.Flags, id_base + NEW_ID, name, to_memory(Array[Byte](list(er_loop)))))
    ordered = sorted(list(lo.Files), key=lambda f: int(f.ID))
    lo.Files.Clear()
    for f in ordered:
        lo.Files.Add(f)
    write_binder(lo, lo_path)

    # TAE
    for a in [a for a in tae.Animations if int(a.ID) == NEW_ID]:
        tae.Animations.Remove(a)
    clone = TAE.Animation(NEW_ID, src.AnimFileReference, src.Unknown1, src.Unknown2, f"a00_{NEW_ID:04d}.HKXwin")
    for e in src.Events:
        clone.Events.Add(TAE.Event(e.StartTime, e.EndTime, e.Type, e.Unk04, e.GetParameterBytes(False), False))
    tae.Animations.Add(clone)
    anims = sorted(list(tae.Animations), key=lambda a: a.ID)
    tae.Animations.Clear()
    for a in anims:
        tae.Animations.Add(a)
    tf.Bytes = to_memory(tae.Write())
    write_binder(ani, ani_path)

    # read back
    lo2 = by_name(read_binder(BND3, str(lo_path)))
    ok1 = bytes(lo2["a00_1550.hkx"].Bytes.ToArray()) == van_fall
    ok2 = bytes(lo2[f"a00_{NEW_ID}.hkx"].Bytes.ToArray()) == er_loop
    ani2 = read_binder(BND3, str(ani_path))
    tae2 = read_file(TAE, next(f for f in ani2.Files if ntpath.basename(f.Name).lower() == "a00.tae").Bytes)
    ok3 = any(int(a.ID) == NEW_ID for a in tae2.Animations)
    print(f"  a00_1550 = game: {ok1}, a00_{NEW_ID} = ER loop: {ok2}, TAE {NEW_ID}: {ok3}")
    return 0 if ok1 and ok2 and ok3 else 1


if __name__ == "__main__":
    sys.exit(main())
