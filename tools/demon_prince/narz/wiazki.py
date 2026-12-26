"""wiazki.py - lab only: two candidates of the laser beam under the ids 200000507 / 508 (swap them in with podmien.py 502000 ID and 502003 ID)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import efekty as E, pakuj
Y, W1 = (1, .72, .30), (1, .92, .62); T = {200000507: (((1.5, E.C0, 1.1, 1), (.85, Y, 1.7, 1), (.45, W1, 2.4, 1)), (100, 40)),
     200000508: (((1.5, E.C0, .9, 1), (.75, Y, 1.3, 1), (.36, W1, 2.2, 1)), (100, 40))}
def beam(i):
    e = E.Effect(i, .8, flying=True)
    for w, rgb, g, al in T[i][0]: e.trail(.75, 50034, w, .16, rgb, al, gain=g, fade=T[i][1])
    return e
if __name__ == "__main__": pakuj.pack([beam(i) for i in T], pakuj.LAB, pakuj.LAB, out=Path(__file__).resolve().parents[1] / "work/ffx_wiazki")
