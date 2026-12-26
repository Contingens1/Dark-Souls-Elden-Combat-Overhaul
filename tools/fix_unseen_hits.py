"""fix_unseen_hits.py [--out DIR] : Asylum Demon, Gaping Dragon and the big Ornstein hurt only with what the player sees (TAE only).

Same complaint as with the Taurus Demon (tools/fix_taurus_hits.py, accepted by the player on 2026-12-26).  Candidates came from work/analizy/aoe/ciosy_uczciwe.py (hit points that still hurt while
they stand, in a blow longer than the 0.433 s protection of one roll) and were checked in the game with lab_ciosy.py (health lost on the standing point, pictures of the same moment).
  Asylum Demon (c2232)   3014, 3023: the 2 m blast around both feet opened 0.07-0.14 s after the landing and stayed 0.2 s.  Now at the landing and for 0.1 s; 3023 had no dust at all, it gets the
                         foot dust of 3014, so the blast can be seen.
  Gaping Dragon (c5260)  3000 and 3010: the feet that stand (below 5 m/s) no longer hurt, the real step does.  Turns (600-605) keep all their foot hits: the feet move there (7-20 m/s), and
                         the player wants a quick turn to hurt (2026-12-26: a standing foot must not, a sudden turn may).
  Ornstein (c5271)       3014, the landing with the spear: the spear in the ground hurt for 0.4 s after it had stopped, now it ends with the spear.
Checked and left alone, because the hit is visible or covered by one roll: Quelaag 3002 / 3007-3009 (fire), Stray Demon 3005, Smough 3008 / 3009, Iron Golem 3004 / 3007 (dust and camera shake).
Input = the layers of merge_release.py that hold these files, never the merged result."""
import argparse, ntpath, struct, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402
M = R / "dist/mods"; SRC = {"c2232": M / "bossy_nightreign/files_porty", "c5260": M / "gaping_proba/files", "c5271": M / "bossy_proba/files"}
arg = lambda e: bytes(e.GetParameterBytes(False)).ljust(12, b"\0"); judge = lambda e: struct.unpack_from("<i", arg(e), 8)[0] if int(e.Type) == 1 else None
LAND = {3014: 1.90, 3023: 3.03}; BLAST = {252: 3, 253: 4}; FOOT_DUST = 12239                # Asylum Demon: moment of the landing (foot dust / landing sound), blast -> foot
FEET = range(300, 306)                                                                       # Gaping Dragon: judge ids of the feet
STANDING = {3000: (1.73, 1.83, 1.93, 2.80, 3.47, 4.00, 4.17), 3010: (3.67,)}                 # start of the windows in which the foot stands (3.70 of 3000 is a real step)
SPEAR = (3014, 240, .30)                                                                     # Ornstein: clip, judge, first frame at which the spear stands


def asylum(T, new):
    n = 0; dust = None
    for a in T.Animations:
        if int(a.ID) == 3014: dust = {struct.unpack_from("<i", arg(e), 4)[0]: e for e in a.Events if int(e.Type) == 96 and struct.unpack_from("<i", arg(e))[0] == FOOT_DUST}
    for a in T.Animations:
        i = int(a.ID)
        if i not in LAND: continue
        for e in list(a.Events):
            if judge(e) in BLAST:
                e.StartTime, e.EndTime = LAND[i], LAND[i] + .1; n += 1
                if i == 3023: a.Events.Add(new(dust[BLAST[judge(e)]], LAND[i], LAND[i] + .1))
    return n, 4


def gaping(T, new):
    n = 0
    for a in T.Animations:
        i = int(a.ID)
        for e in list(a.Events):
            if judge(e) in FEET and any(abs(float(e.StartTime) - s) < .02 for s in STANDING.get(i, ())): a.Events.Remove(e); n += 1
    return n, 8


def ornstein(T, new):
    n = 0
    for a in T.Animations:
        for e in a.Events:
            if int(a.ID) == SPEAR[0] and judge(e) == SPEAR[1]: e.EndTime = SPEAR[2]; n += 1
    return n, 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--out", type=Path, default=M / "ciosy_proba/files"); out = ap.parse_args().out.resolve()
    if "steamapps" in str(out).lower(): sys.exit("ERROR: never into the game's folder")
    load_soulsformats(); from SoulsFormats import BND3, TAE
    new = lambda e, s, t: TAE.Event(float(s), float(t), e.Type, e.Unk04, e.GetParameterBytes(False), False)
    for c, fix in (("c2232", asylum), ("c5260", gaping), ("c5271", ornstein)):
        src = SRC[c] / f"chr/{c}.anibnd.dcx"; b = read_binder(BND3, str(src)); f = next(x for x in b.Files if ntpath.basename(str(x.Name)).lower() == f"{c}.tae"); T = read_file(TAE, f.Bytes); n, want = fix(T, new)
        assert n == want, f"{c}: {n} events changed, expected {want}"
        o = out / f"chr/{c}.anibnd.dcx"; f.Bytes = to_memory(T.Write()); o.parent.mkdir(parents=True, exist_ok=True); b.Write(str(o)); b.Dispose(); print(f"{c}: {n} events ->", o)


if __name__ == "__main__": main()
