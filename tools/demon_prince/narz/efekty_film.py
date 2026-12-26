"""efekty_film.py THEME[:VERSION,VERSION] ... - lab: 60 fps films of the other effects of the Demon Prince, every version of an effect from the same place and the same moment: obrazy/film/<theme>_<version>.mkv (+ .txt = start of the clip in the film).
Versions: teraz (the pack), przed (the v7 effects from before the night of 12-24, only where the same effect existed), 1 / 2 (richer, efekty_warstwy.py). Switched in the memory of the running game: Bullet rows and TAE cues."""
import struct, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
import laser_plansza as P, laser_film as F, efekty_warstwy as E, podmien, dsr_drive as d
g, p = P.g, P.p; X = lambda i, v: E.BEFORE[i] if v == "przed" else E.LAB_ID.get((i, int(v)), i) if v.isdigit() else i
CUE = {200000516: (1, 2), 200000511: (10,), 200000505: (1, 2), 200000506: (230,)}   # effect -> dummies of its TAE cues
BUL = {200000522: ((502017, 4),), 200000523: ((502014, 4),), 200000514: tuple((i, 4) for i in (502012, 502013, 502015, 502066)), 200000508: ((502022, 4),), 200000509: ((502050, 4),), 200000519: tuple((i, 4) for i in (502021, 502051, 502052, 502053, 502054, 502056)), 200000510: tuple((i, 8) for i in (502051, 502052, 502053, 502054, 502056))}   # effect -> (bullet row, offset of the effect field)
Q = (413.6, -303.3, 89.4); DARK, LIT = 11415997, 11415998; TOX = (200000508, 200000509, 200000510, 200000511, 200000519)      # Q: two meteors of 3012 always land there (7.8 s and 9.3 s) when the demon has no target (meteor_punkt.py)
at = P.at; off = lambda q, a, s: (q[0] + P.U[0] * a + P.V[0] * s, -303.6, q[2] + P.U[1] * a + P.V[1] * s)
THEMES = dict(   # clip, seconds, player's place, what he looks at, skin, effects that change, versions
    meteor=(3012, 11.5, off(Q, -9, 5), off(Q, 1.7, 3.06), LIT, (200000522, 200000523, 200000514), ("teraz", "1", "2")), pazury=(3000, 2.6, at(9, 7), at(3, 0), LIT, (200000516,), ("przed", "teraz", "1")), salwa=(3013, 9.0, at(17, 6), at(0, 0), LIT, (200000514,), ("teraz", "1")),
    odskok=(3025, 5.0, at(16, 5), at(0, 0), LIT, (), ("teraz",)), przemiana=(4012, 22.5, at(16, 4), at(0, 0), DARK, (), ("teraz",)),
    trucizna=(3028, 5.5, at(16, 6), at(5, 0), DARK, TOX, ("przed", "teraz", "1")), trucizna_linia=(4000, 5.0, at(16, 6), at(7, 0), DARK, TOX, ("przed", "teraz", "1")), trucizna_oddech=(3029, 7.0, at(16, 6), at(5, 0), DARK, TOX, ("przed", "teraz", "1")))
def find(ids):
    cues = {i: [a for m in CUE.get(i, ()) for a in podmien.rows(g, struct.pack("<2i", i, m)) if a % 4 == 0] for i in ids}; rows = {i: [(a, o) for r, o in BUL.get(i, ()) for a in podmien.find(g, r)] for i in ids}; print("   places", {i: (len(cues[i]), len(rows[i])) for i in ids}, flush=True)
    assert all(cues[i] for i in ids if i in CUE) and all(rows[i] for i in ids if i in BUL); return cues, rows
def use(place, v):
    for i in place[0]: [g.wr(a, struct.pack("<i", X(i, v))) for a in place[0][i]]; [g.wr(a + o, struct.pack("<i", X(i, v))) for a, o in place[1][i]]
if __name__ == "__main__":
    d.main("focus"); r = d.rect(d.window()); r = (r[0], r[1], min(r[2], 1920), min(r[3], 1080)); place = {}; F.O.mkdir(parents=True, exist_ok=True)
    A = [(x.split(":")[0], x.split(":")[1].split(",") if ":" in x else None) for x in sys.argv[1:]]
    for i in {i for t, _ in A for i in THEMES[t][5]}: c, w = find((i,)); place[i] = (c, w)
    for t, only in A:
        clip, sec, q, look, skin, ids, vs = THEMES[t]; vs = only or vs; P.camera(q, look); flag = P.clip(clip)
        for v in vs:
            [use(place[i], v) for i in ids]; g.set_flag(skin); g.set_hp(p, g.hp(p)[1])
            if t == "salwa": g.set_flag(11415995); time.sleep(1.6); g.warp(p, *q, P.face(q, look))   # the orbs shoot only at a target: AI on during the clip (frozen AI froze the shots too)
            g.warp(P.b, *P.B, P.YB); time.sleep(.4); f = F.Film(r, F.O / f"{t}_{v}.mkv"); time.sleep(.8); g.set_flag(flag); z = time.time()
            while g.flag(flag)[flag] and time.time() - z < 3: time.sleep(.002)
            t0 = time.time()
            while time.time() - t0 < sec: g.set_hp(p, g.hp(p)[1]); time.sleep(.05)
            if t == "salwa": g.set_flag(11415994); time.sleep(3)
            print(f"   {t}_{v}: clip starts {f.stop(t0):.2f} s into the film", flush=True); time.sleep(1.5 if sec < 9 else 3)
        [use(place[i], "teraz") for i in ids]
