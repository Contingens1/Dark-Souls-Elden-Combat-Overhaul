"""fix_taurus_hits.py [--out DIR] [--params IN OUT] : Taurus Demon (c2250) hurts only with what the player sees (base = the game's own file, read only).
--params: writes GameParam OUT = IN with the smaller shock wave of the axe (AtkParam_Npc, hit0_Radius).

Player, 2026-12-26: "he has hitboxes at the feet when he turns, and his blows have delayed, prolonged capsules that are not visible".
Measured with work/analizy/aoe/okna_ruch.py (speed of the hit points in the clip against every hit window of the base game):
  1. Every step carries a 0.7 m sphere on the foot (120 damage), also the four turns on the spot (602-605: 90 and 180 degrees) and the side
     steps with which he circles after the player (202, 203). Those are removed; walking and running at the player (200, 201, 500) keep theirs.
  2. Every axe blow opens a second, invisible hit AFTER the axe has stopped (tip speed 100 m/s -> 1-2 m/s): a sphere of 2 m around the
     axe for 0.2 s, 120 damage, 0.2-0.4 s after the dust of the impact. 0.7.1 had removed it; since then it is the short shock wave of the
     impact: at the moment of the dust, for 0.1 s, within the window of the blow itself, so one roll covers both. Player, 2026-12-26 (evening):
     a big enemy may have a wave that is barely seen if it is very short; the less there is to see, the smaller the radius.
  3. The window of the blow itself outlasted the axe by up to 0.17 s in some blows: it now ends when the tip is slower than 3 m/s.
  4. The leap (3008, 3013) keeps its 2 m landing blast at the feet, but at the moment of the dust and for 0.1 s instead of 0.2 s.
The Taurus Demons of the Demon Ruins use the same file."""
import argparse, ntpath, struct, sys
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(Path(__file__).resolve().parent))
from sfbridge import load_soulsformats, read_binder, read_file, to_memory  # noqa: E402
GAME = next(p for p in map(Path, (r"F:\SteamLibrary\steamapps\common\DARK SOULS REMASTERED", r"C:\Program Files (x86)\Steam\steamapps\common\DARK SOULS REMASTERED")) if (p / "chr").exists())
FEET, TURNS = {400, 410}, (202, 203, 602, 603, 604, 605)
AFTER = {101, 111, 121, 131, 141, 151, 161, 183}        # judge ids of the sphere after an axe blow
LANDING, LEAPS, DUST, BLAST = {171, 172}, (3008, 3013), 12250, .1
WAVE_R = 1.5; WAVE_ROWS = (225001, 225003, 225005, 225009, 225013, 225015, 225017, 225026)   # 2.0 m in the game; 1.5 = a guess, a little more than the axe itself (1.2 m)
REST = {3000: 1.667, 3001: 2.833, 3005: 1.7, 3006: 1.7, 4001: 2.833, 4005: 1.7, 4101: 2.933, 4104: 1.933, 4106: 1.7}   # s, first frame below 3 m/s (30 fps)
arg = lambda e: bytes(e.GetParameterBytes(False)).ljust(12, b"\0"); judge = lambda e: struct.unpack_from("<i", arg(e), 8)[0] if int(e.Type) == 1 else None



def impact(ev, kind):   # moments of the dust (96), or of the camera shake (144) in the two clips that have no dust before the wave
    return [float(d.StartTime) for d in ev if int(d.Type) == kind and (kind == 144 or struct.unpack_from("<i", arg(d))[0] == DUST)]


def params(src, dst):
    if "steamapps" in str(dst).lower(): sys.exit("ERROR: never into the game's folder")
    sys.path.insert(0, str(R / "tools/porty")); from porty_common import open_param
    sf = load_soulsformats(); P = read_binder(sf.BND3, str(src)); f, p = open_param(sf, P, "AtkParam_Npc", "AtkParam"); n = 0
    for r in p.Rows:
        if int(r.ID) in WAVE_ROWS: c = r["hit0_Radius"]; assert abs(float(c.Value) - 2) < 1e-4 or abs(float(c.Value) - WAVE_R) < 1e-4, (r.ID, c.Value); c.Value = type(c.Value)(WAVE_R); n += 1
    assert n == len(WAVE_ROWS), n
    f.Bytes = to_memory(p.Write()); dst.parent.mkdir(parents=True, exist_ok=True); P.Write(str(dst)); P.Dispose(); print(n, "rows, radius", WAVE_R, "->", dst)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("--out", type=Path, default=R / "dist/mods/ciosy_proba/files"); ap.add_argument("--params", nargs=2, type=Path); a = ap.parse_args(); out = a.out.resolve() / "chr/c2250.anibnd.dcx"
    if a.params: return params(*(p.resolve() for p in a.params))
    if "steamapps" in str(out).lower(): sys.exit("ERROR: never into the game's folder")
    load_soulsformats(); from SoulsFormats import BND3, TAE
    b = read_binder(BND3, str(GAME / "chr/c2250.anibnd.dcx")); f = next(x for x in b.Files if ntpath.basename(str(x.Name)).lower() == "c2250.tae"); T = read_file(TAE, f.Bytes); n = {"feet": 0, "after": 0, "trim": 0, "leap": 0}; wave = []
    for a in T.Animations:
        i = int(a.ID); ev = list(a.Events)
        for e in ev:
            j = judge(e)
            if j is None: continue
            if i in TURNS and j in FEET: a.Events.Remove(e); n["feet"] += 1
            elif j in AFTER:
                t = max(m for m in impact(ev, 96) or impact(ev, 144) if m <= float(e.StartTime) + .01); e.StartTime, e.EndTime = t, t + BLAST; n["after"] += 1; wave.append(f"{i}: {t:.2f}")
            elif i in REST and j not in LANDING and float(e.StartTime) < REST[i] < float(e.EndTime): e.EndTime = REST[i]; n["trim"] += 1
            elif i in LEAPS and j in LANDING:
                t = max(float(d.StartTime) for d in ev if int(d.Type) == 96 and struct.unpack_from("<i", arg(d))[0] == DUST and float(d.StartTime) <= float(e.StartTime) + .01)
                print(f"  leap {i}: blast {j} {float(e.StartTime):.2f}-{float(e.EndTime):.2f} -> {t:.2f}-{t + BLAST:.2f}"); e.StartTime, e.EndTime = t, t + BLAST; n["leap"] += 1
    assert n["feet"] == 14 and n["trim"] == len(REST) and n["leap"] == 4 and n["after"] >= 20, n
    f.Bytes = to_memory(T.Write()); out.parent.mkdir(parents=True, exist_ok=True); b.Write(str(out)); b.Dispose(); print("waves at", ", ".join(wave)); print(n, "->", out)


if __name__ == "__main__": main()
