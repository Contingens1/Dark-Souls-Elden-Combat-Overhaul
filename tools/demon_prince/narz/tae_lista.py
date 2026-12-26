"""tae_lista.py [ANIM ...] : attacks (1), bullets (2), effects (96 one-shot, 100/101 slot on/off, 66 speffect) of the packed c5020 TAE on a time line."""
import sys, struct, ntpath; from pathlib import Path
R = Path(__file__).resolve().parents[4]; F = R / "work/demon_prince/noc_2026-12-24/poc_mod/files/chr/c5020.anibnd.dcx"; want = {int(a) for a in sys.argv[1:]}
sys.path.insert(0, str(R / "tools")); from sfbridge import load_soulsformats, read_binder, read_file
sf = load_soulsformats(); b = read_binder(sf.BND3, str(F)); t = read_file(sf.TAE, next(e for e in b.Files if str(e.Name).lower().endswith("c5020.tae")).Bytes)
for a in t.Animations:
    if want and int(a.ID) not in want: continue
    out = []
    for e in a.Events:
        k = int(e.Type); d = bytes(e.GetParameterBytes(False)); s, z = round(float(e.StartTime), 2), round(float(e.EndTime), 2)
        if k == 1: out.append(f"{s}-{z} ATK {struct.unpack_from('<3i', d)[2]}")
        elif k == 2: x = struct.unpack_from("<iiiBBh", d); out.append(f"{s}-{z} BUL j{x[2]} dmy{x[0]} t{x[1]} {x[3:]}")
        elif k == 96: out.append(f"{s} FX {'%d dmy%d %d' % struct.unpack_from('<3i', d)}")
        elif k == 100: out.append(f"{s}-{z} SLOT {'%d dmy%d s%d' % struct.unpack_from('<3i', d)}")
        elif k == 101: out.append(f"{s} OFF s{struct.unpack_from('<i', d)[0]}")
        elif k == 66: out.append(f"{s} SPE {struct.unpack_from('<i', d)[0]}")
        elif k in (99, 104, 108, 109, 110, 114, 115, 116, 118, 120, 121): out.append(f"{s}-{z} T{k} {struct.unpack_from('<%di' % (len(d) // 4), d)}")
    if out: print(int(a.ID), "|", " ; ".join(out))
