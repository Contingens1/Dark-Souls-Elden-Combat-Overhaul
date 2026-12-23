"""
add_jump_dirs.py - Elden Ring run jumps back / left / right (lock-on) and their landings into a run as new DSR animations.

Elden Ring picks the run jump by the stick's direction while locked on (c0000.hks ExecJump: JumpDirection 0 front,
1 back, 2 left, 3 right) and the character keeps facing the target. The mod had only the front clip (902), so a locked-on
jump always went toward the target. er_engine.dll ([Jump] LockOnDirections) plays, numbered by ER's JumpDirection:

  906 / 907 / 908 <- a000_202021 / 202022 / 202023  Jump_D_Direction_Back / Left / Right
  916 / 917 / 918 <- a000_202116 / 202117 / 202118  Jump_Land_To_Run_Back / Left / Right

The jumps get the TAE events of 902 and the take-off crouch on the Master bone (tools/jump_crouch_master.py), the
landings the TAE events of 904 and the same start trim (tools/add_land_anims.py), so run both tools before this one.
The clips have the same length (0.800 / 1.033 s) and speed as the front ones; the height differs by up to 2 cm (own table in
jump_clip_table.h). ER's turn lock of these clips (JT7, 0.17 s to the end) is done by the DLL, which holds the facing.

Works on the mod's files only; re-running replaces the entries it added. Then: python tools/gen_jump_clip_table.py

Usage (CMD, from ds1-elden-port): python tools\\add_jump_dirs.py [--chr <dir>]
"""
from __future__ import annotations

import argparse
import ntpath
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from add_land_anims import LAND_TRIM_S, MAIN_CHR, REPO, set_land_steps, trim_hkx, write_binder  # noqa: E402
from havokbridge import load_havok  # noqa: E402
from jump_crouch_master import crouch_to_master, fix_hk2016_hkx  # noqa: E402
from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402

JUMPS = {906: "a000_202021.hkx", 907: "a000_202022.hkx", 908: "a000_202023.hkx"}
LANDS = {916: "a000_202116.hkx", 917: "a000_202117.hkx", 918: "a000_202118.hkx"}
TAE_FROM = {**{i: 902 for i in JUMPS}, **{i: 904 for i in LANDS}}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chr", type=Path, default=MAIN_CHR, help="target chr folder (mod files)")
    chr_dir = ap.parse_args(argv).chr.resolve()

    load_havok()
    fix_hk2016_hkx()
    from soulstruct.havok.fromsoft import darksouls1r as d
    work = Path(tempfile.mkdtemp(prefix="jump_dirs_"))
    data = {i: crouch_to_master(d, (REPO / n).read_bytes(), f"a00_{i:04d}.hkx", work) for i, n in JUMPS.items()}
    for i, n in LANDS.items():
        data[i], cut = trim_hkx((REPO / n).read_bytes(), LAND_TRIM_S)
        print(f"  {i} <- {n}, cut at {cut:.3f} s")

    load_soulsformats()  # changes the working directory: every path here is absolute
    from SoulsFormats import BND3, TAE, BinderFile
    from System import Array, Byte

    ani = read_binder(BND3, str(chr_dir / "c0000.anibnd.dcx"))
    tf = next(f for f in ani.Files if ntpath.basename(str(f.Name)).lower() == "a00.tae")
    tae = read_file(TAE, tf.Bytes)
    by_id = {int(a.ID): a for a in tae.Animations}
    for i, src_id in TAE_FROM.items():
        if i in by_id:
            tae.Animations.Remove(by_id[i])
        src = by_id[src_id]
        clone = TAE.Animation(i, src.AnimFileReference, src.Unknown1, src.Unknown2, f"a00_{i:04d}.HKXwin")
        for e in src.Events:
            clone.Events.Add(TAE.Event(e.StartTime, e.EndTime, e.Type, e.Unk04, e.GetParameterBytes(False), False))
        if i in LANDS:
            set_land_steps(clone, by_id, TAE)
        tae.Animations.Add(clone)
    anims = sorted(list(tae.Animations), key=lambda a: a.ID)
    tae.Animations.Clear()
    for a in anims:
        tae.Animations.Add(a)
    tf.Bytes = to_memory(tae.Write())
    write_binder(ani, chr_dir / "c0000.anibnd.dcx")

    lo = read_binder(BND3, str(chr_dir / "c0000_a00_lo.anibnd.dcx"))
    ref = next(f for f in lo.Files if ntpath.basename(str(f.Name)).lower() == "a00_0902.hkx")
    id_base = int(ref.ID) - 902  # entry ID = animation ID (otherwise T-pose)
    folder, flags = ntpath.dirname(str(ref.Name)), ref.Flags
    for f in [f for f in lo.Files if int(f.ID) - id_base in TAE_FROM]:
        lo.Files.Remove(f)
    for i, b in data.items():
        lo.Files.Add(BinderFile(flags, id_base + i, ntpath.join(folder, f"a00_{i:04d}.hkx"), to_memory(Array[Byte](list(b)))))
    files = sorted(list(lo.Files), key=lambda f: int(f.ID))
    lo.Files.Clear()
    for f in files:
        lo.Files.Add(f)
    write_binder(lo, chr_dir / "c0000_a00_lo.anibnd.dcx")

    chk = read_file(TAE, next(f for f in read_binder(BND3, str(chr_dir / "c0000.anibnd.dcx")).Files
                              if ntpath.basename(str(f.Name)).lower() == "a00.tae").Bytes)
    counts = {int(a.ID): a.Events.Count for a in chk.Animations if int(a.ID) in (*TAE_FROM, 902, 904)}
    names = {int(f.ID) - id_base for f in read_binder(BND3, str(chr_dir / "c0000_a00_lo.anibnd.dcx")).Files}
    if any(counts.get(i) != counts[s] for i, s in TAE_FROM.items() if i in JUMPS) or not set(TAE_FROM) <= names:
        raise SystemExit(f"read-back check failed: events {counts}, clips present {sorted(set(TAE_FROM) & names)}")
    print(f"OK: {sorted(TAE_FROM)} -> {chr_dir} (events {counts})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
