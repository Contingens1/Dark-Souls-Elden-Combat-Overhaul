"""efekty_warstwy.py [lab] - richer pictures for the effects of the Demon Prince that still are one smooth streak: claw trail (516), meteor (522), meteor impact (523), thrown glob (531). Only pictures; bullets and damage stay.
Lab IDs 200000670-679 (LAB_ID), standalone files work/efekty_warstwy/f<pack ID>_<1|2>.ffx. Layers after DS3 are marked [DS3 f650xxx], the rest is our addition; amounts and brightness by eye (GUESS)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from efekty import *
import pakuj, laser_warstwy as L
BLACK = (.07, .05, .05); LONG = dict(flying=True); OPEN = [(0, 1), (1, 1)]
def tail(e, life, w, sec, flying=True):
    """a torn, burning tail instead of a smooth one: [DS3 f650207] the tail of the meteor is a bundle of flame streaks with dark gaps"""
    e.trail(life, 30060, w * 1.5, sec * 1.25, BLACK, .75, blend=2, fade=(80, 10)); e.trail(life, 30051, w * 1.25, sec, (1, .28, .05), 1, gain=1.5, fade=(90, 10)); e.trail(life, 30052, w * .8, sec * .8, (1, .52, .14), 1, gain=1.6, fade=(90, 10)); e.trail(life, 50034, w * .22, sec * .45, (1, .92, .62), 1, gain=2.6, fade=(90, 10))
def meteor1(i):                               # rock with a dark crust in a torn tail, black smoke, falling embers
    e = Effect(i, None, flying=True); e.light(None, 9, tuple(5 * c for c in LIT), [(0, .8), (1, .8)]); tail(e, None, 2.4, .60)
    e.card(None, 51005, 1.7, (1, .55, .2), OPEN, gain=1.5); e.card(None, 20029, 3.8, C0, OPEN, gain=.7)
    flames(e, (None, 2, .033), .6, [(0, 1.2), (.3, 1.9), (1, .7)], .4, emitter=sphere(.4, ("r", .4, 2), 90), gain=2.2, tall=1.2); smoke(e, (None, 1, .033), 1.6, [(0, .9), (1, 3.4)], .3, rgb=BLACK, alpha=[(0, 0), (.25, .7), (1, 0)])
    embers(e, (None, 3, .033), 1.1, .12, ("r", .5, 3), emitter=sphere(.5, ("r", .5, 3), 90), move=accel(5)); return e
def meteor2(i):                               # a bundle of three thin burning streaks around a white-hot head, less smoke
    e = Effect(i, None, flying=True); e.light(None, 9, tuple(5 * c for c in LIT), [(0, .8), (1, .8)])
    for p, w, s in (((0, 0, 0), .9, .7), ((.55, .3, 0), .55, .5), ((-.5, .35, 0), .55, .45), ((.1, -.6, 0), .5, .55)): e.trail(None, 30052, w * 1.6, s, (1, .34, .07), 1, gain=1.6, pos=p, fade=(90, 10)); e.trail(None, 50034, w * .3, s * .7, HOT, 1, gain=2.4, pos=p, fade=(90, 10))
    e.card(None, 20029, 1.5, (1, .9, .6), OPEN, gain=2.2); e.card(None, 20012, 5, HOT, OPEN, gain=1.8); e.card(None, 20029, 4.2, C0, OPEN, gain=.7); embers(e, (None, 4, .033), 1.0, .13, ("r", .5, 4), emitter=sphere(.6, ("r", .5, 4), 90), move=accel(4)); return e
def claws1(i, life=.75):                      # three separate cuts of fire (one per claw), dark smoke behind them, drops of fire falling
    e = Effect(i, life + 1.1); on = [(0, 0), (.12, 1), (.7, 1), (1, 0)]; e.light(life, 9, tuple(4 * c for c in LIT), on)
    for p, w in (((0, 0, 0), 1.0), ((.55, .25, .2), .75), ((-.55, -.2, -.2), .75)): e.trail(life, 30060, w * 1.7, .42, BLACK, .7, blend=2, pos=p); e.trail(life, 30052, w * 1.3, .34, (1, .32, .06), 1, gain=1.8, pos=p); e.trail(life, 50034, w * .16, .24, (1, .9, .6), 1, gain=3, pos=p)
    flames(e, (life, 2, .033), .5, [(0, .8), (.4, 1.5), (1, .9)], .4, emitter=sphere(.7, ("r", .2, 1.2), 60), gain=2.2, tall=1.3); embers(e, (life, 4, .033), 1.0, .11, 0, emitter=sphere(.7, ("r", .6, 4), 60), move=accel(9)); return e
def meteor_hit1(i):                           # [DS3 f650209] flash, splash, stones as before; new: a ring of fire tongues, a molten crater, a black mushroom of smoke
    e = meteor_hit(i); e.life = 2.8; L.seam(e, 2.6, 4.2, 2.0); flames(e, (.067, 5, .033), .6, [(0, 1.0), (.4, 2.6), (1, 1.8)], 0, emitter=circle(2.6, ("r", 3, 6), 12, rim=1), move=accel(3), gain=2.4, tall=1.9); smoke(e, (.133, 3, .033), 2.4, [(0, 1.6), (1, 6)], ("r", 3, 7), rgb=BLACK, alpha=[(0, 0), (.12, .8), (1, 0)], emitter=cone(("r", 3, 7), 22), move=accel(1, -.5)); return e
def glob1(i):
    e = glob(i); tail(e, None, 1.7, .55); return e
SET = {(200000522, 1): meteor1, (200000522, 2): meteor2, (200000516, 1): claws1, (200000523, 1): meteor_hit1, (200000531, 1): glob1}; LAB_ID = {k: 200000670 + n for n, k in enumerate(SET)}
if __name__ == "__main__":
    import fxr; H = Path(__file__).resolve().parents[1]; O = H / "work/efekty_warstwy"; pakuj.pack([f(LAB_ID[k]) for k, f in SET.items()], pakuj.LAB, pakuj.LAB, O / "lab")
    for (i, v), f in SET.items(): y = fxr.build_all([f(i)], O)[0]; y.replace(O / f"f{i}_{v}.ffx")
    print("kept", sorted(p.name for p in O.glob("*.ffx")))
