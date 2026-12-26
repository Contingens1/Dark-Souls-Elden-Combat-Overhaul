"""efekty.py [lab|ship] [ID ...] - the fire of the Demon Prince, written layer by layer after the original DS3 effects.
Each function names its DS3 source (f650xxx). Sizes, speeds, lives, emission rates and colours come from the decoded DS3 layers
(gemini/demon_prince_efekty/work/ds3_fxr3_detailed.txt); a value of ours is marked GUESS. Textures: the same pictures in DSR (podobne.md):
DS3 1000/1001/1002/1005 -> 20000/20029/20028/51005, 11627 -> 20030, 11630 -> 61630, 11633/10019 -> 20031, 11434 -> 20004, 3000 -> 20016, 3002 -> 81441, 11657 -> 20033."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from fxr import *
import pakuj
UP, FLAT = (-90, 0, 0), (90, 0, 0)          # cone along +Y; card on the ground (checked with kalibracja.py)
C0, C1, HOT = (1, .40, .17), (1, .32, .11), (1, .64, .30)   # (1,.63,.37)*(2.2,1.4,1) and (1,.5,.25)*(2.2,1.4,1), normalised; HOT = the white-yellow core
LIT = (1, .47, .25)                          # DS3 point lights (1,.47,.37); less blue, DSR rock is greyer (GUESS)
SMOKE, SMOKE2 = (.50, .37, .28), (.20, .17, .16)
IN = [(0, 0), (.15, 1), (.6, .8), (1, 0)]; OUT = [(0, 1), (.4, .8), (1, 0)]; HUMP = [(0, 0), (.4, 1), (1, 0)]; FAST = [(0, .5), (.1, 1), (.5, .8), (1, 0)]
grad = lambda a=HOT, b=C0, c=C1: [(0, a), (.45, b), (1, c)]
def pulse(lo, hi, life, period=.134): n = max(2, int(life / period * 2)); return [(i / n, hi if i % 2 else lo) for i in range(n + 1)]


def flames(e, emit, life, size, speed, **k):
    """DS3 MultiTexBillboard flame (11627 x noise): the 20030 sheet, additive"""
    a = dict(gain=2.4, tall=1.3, play=(0, 34), rate=("r", -.8, .8)); a.update(k); al = a.pop("alpha", FAST); col = a.pop("rgb", grad()); m = a["gain"]
    # DS3 tonemaps bright fire back to orange, DSR clips each channel: gain 2.4 made yellow, stacked cards white. Half of it keeps the hue.
    a["gain"] = [(t, v * .5) for t, v in m] if isinstance(m, list) else m * .5
    e.part(20030, emit, life, size, col, al, emitter=a.pop("emitter", cone(speed, 35)), move=a.pop("move", accel(-1.2)), rot=a.pop("rot", UP), **a)
def embers(e, emit, life, size, speed, **k):
    """DS3 3000: single glowing sparks stretched along their way"""
    a = dict(gain=4, tall=2.6, spin=None, rate=None, orient=4, scale=("r", .4, 1.4)); a.update(k)
    e.part(20016, emit, life, size, (1, .62, .30), a.pop("alpha", [(0, 1), (.6, 1), (1, 0)]), emitter=a.pop("emitter", cone(speed, 40)), move=a.pop("move", wobble(-.4, 25, 6)), rot=a.pop("rot", UP), **a)
def specks(e, emit, life, size, speed, **k):
    """DS3 11657: a cloud of fine embers on one card"""
    a = dict(gain=5, rate=("r", -.4, .4)); a.update(k)
    e.part(20033, emit, life, size, a.pop("rgb", (1, .55, .24)), a.pop("alpha", FAST), emitter=a.pop("emitter", cone(speed, 60)), move=a.pop("move", accel(0)), rot=a.pop("rot", UP), **a)
def smoke(e, emit, life, size, speed, **k):
    a = dict(gain=1, blend=2, play=(0, 50), rate=("r", -.3, .3)); a.update(k); t = a.pop("tex", 61630); col = a.pop("rgb", [(0, SMOKE), (1, SMOKE2)])
    e.part(t, emit, life, size, col, a.pop("alpha", [(0, 0), (.2, .55), (1, 0)]), emitter=a.pop("emitter", cone(speed, 60)), move=a.pop("move", accel(-.6)), rot=a.pop("rot", UP), **a)
def stones(e, emit, life, size, speed, **k):
    e.mesh(801, emit, life, [(0, size), (.75, size), (1, size * .1)], (.34, .27, .23), [(0, 1), (1, 1)], emitter=cone(speed, k.pop("angle", 45)), move=accel(k.pop("gravity", 12)), rot=UP, **k)


# ---------- laser ----------
def laser_charge(i, life):                    # f650201: sparks drawn into the mouth, a pulsing point and a long horizontal flare
    e = Effect(i, life); r = [(0, 0), (.25, 1), (.96, 1), (1, 0)]
    e.light(life, 4, LIT, [(0, 0), (.4, .7), (1, 1)])
    e.card(life, 20029, pulse(2.2, 3, life), C0, r, gain=.75); e.card(life, 20029, pulse(.75, 1, life), HOT, r, gain=1.6)
    e.card(life, 20028, [(t, s * 18.8) for t, s in pulse(.75, 1, life)], C0, [(0, 0), (.5, .5), (1, 1)], gain=1.0, tall=.045)
    e.part(20033, (life - .5, 1, .1), .9, [(0, 1), (1, .05)], (1, .55, .24), [(0, 0), (.4, 1), (1, 1)], gain=7, attached=True, scale=("r", 2.5, 4.2))
    e.part(20016, (life - .4, 2, .033), .5, .10, HOT, [(0, 0), (.3, 1), (1, 1)], gain=5, tall=3, orient=4, spin=None, rate=None, emitter=sphere(2.4, -4.5, 0), attached=True)
    return e
def laser_mouth(i, life, k=1.0):                     # f650202 #09-#14: the flash of the first 0.3 s, then the source of the beam
    e = Effect(i, life); s = [(0, 1), (.93, 1), (1, 0)]
    e.light(life, 15, LIT, s); e.card(.3, 51005, [(0, 1), (.33, 8), (1, 1)], C0, [(0, 1), (1, 0)], gain=1.6)
    e.card(.3, 20028, [(0, 40), (.33, 60), (1, 25)], C0, [(0, 1), (.33, 1), (1, 0)], gain=2.2, tall=.05)
    e.card(life, 20028, [(t, 22 * v) for t, v in pulse(.75, 1, life, .2)], C0, s, gain=1.2, tall=.035)
    e.card(life, 20012, pulse(2.6, 3.4, life, .2), HOT, s, gain=2.6); e.card(life, 20029, pulse(1.5, 2.1, life, .134), HOT, s, gain=2)
    flames(e, (life - .4, 1, .05), .35, [(0, .8), (1, 1.9)], ("r", 3, 7), emitter=cone(("r", 3, 7), 25), rot=(0, 0, 0), gain=2)
    smoke(e, (life - .5, 1, .12), 1.0, [(0, .5), (1, 2.5)], 1.1, alpha=[(0, 0), (.2, .35), (1, 0)])
    return e
def laser_beam(i, k=1.0):                     # f650202 #05-#08: a thin straight beam, white core in a yellow-orange sheath. Three trails drawn by the bullet that hurts (140 m/s, one every 0.05 s).
    # Finite life: the trail outlives its bullet, so the pieces overlap from the mouth to the floor (an endless one was cut off when the bullet died). Tried and dropped:
    # cards hung on the mouth (they follow its place, not its turn), a second bullet event for the picture (the game stays silent while a continuous one runs).
    e = Effect(i, .8, flying=True)
    W = ((1.5 * k, C0, 1.1, 1), (.85 * k, (1, .72, .30), 1.7, 1), (.45 * k, (1, .92, .62), 2.4, 1))   # as wide as the damage (radius 0.75 m); brightness by eye against obrazy/laser_grubosc.jpg (GUESS), a third of it was a pale see-through streak
    for w, rgb, g, al in W: e.trail(.75, 50034, w, .10, rgb, al, gain=g)
    return e
def laser_ground(i, k=1.0, q=1.0):                   # f650204: flash, thrown embers and sparks, a short tongue of fire, dust. Damage window of the same bullet: see c5020_bullets
    e = Effect(i, 1.5)
    e.light(.6, 8 * k, LIT, [(0, 1), (.6, .8), (1, 0)]); e.card(.45, 20029, [(0, 1.5 * k), (1, 5 * k)], C0, [(0, .9), (1, 0)], gain=.8 * q, pos=(0, .3, 0))
    e.part(20029, (.033, 1, .033), .9, [(0, 2 * k), (.3, 3.4 * k), (1, 3.0 * k)], C1, [(0, .8), (1, 0)], gain=.8 * q, orient=2, rot=FLAT, pos=(0, .07, 0), scale=1)
    flames(e, (.1 if q == 1 else .033, 1, .033), .5, [(0, .7 * k), (.4, 1.5 * k), (1, 1.1 * k)], ("r", 2, 5), tall=1.5, pos=(0, .2, 0), gain=2.6)
    q < 1 or specks(e, (.067, 1, .033), .9, [(0, 1.2 * k), (1, 3 * k)], ("r", 2, 5), gain=6); embers(e, (.067, 2, .033), 1.0, .09, ("r", 4, 9), move=accel(6), gain=5)
    smoke(e, (.067, 1, .033), 1.4, [(0, .7 * k), (1, 2.6 * k)], ("r", .8, 2), alpha=[(0, 0), (.15, .35), (1, 0)]); return e


# ---------- orbs from the hands ----------
def hand_fire(i, life=1.2):                   # f650215: fire swelling in the open hand
    e = Effect(i, life); e.light(life, 5, LIT, [(0, 0), (.5, 1), (1, 1)])
    embers(e, (life - .15, 2, .033), .7, .085, ("r", 2, 5), emitter=sphere(.4, ("r", 2, 4.5), 60), gain=4)
    specks(e, (life - .2, 1, .12), .8, [(0, .4), (1, 2.2)], 1.6, gain=5)
    flames(e, (life - .1, 2, .033), .6, [(0, .35), (.5, 1.2), (1, 1.7)], ("r", .5, 2), emitter=sphere(.35, ("r", .4, 1.6), 60), attached=True, gain=2.2)
    e.card(life, 20029, [(0, .5), (1, 2.4)], C0, [(0, 0), (.4, .8), (1, 1)], gain=.6); return e
ORB_LIFE = 11.75                              # as long as bullet 502010: the last volley leaves the orbs 11.25 s after they appear; it was 7.0 until 12-25
def orb(i, life):                             # f650214 + f650216: a mottled ball of fire 1.5-2 m that hangs in the air
    e = Effect(i, life, flying=True); a = [(0, 0), (.1, 1), (.93, 1), (1, 0)]
    e.light(life, 5, LIT, a); e.card(life, 51005, [(0, .8), (.1, 1.5), (1, 1.6)], C0, a, gain=.30); e.card(life, 20029, [(0, 2), (.1, 3.8), (1, 4.2)], C0, a, gain=.40)
    flames(e, (life - .3, 2, .033), .7, [(0, .7), (1, 1.35)], .25, emitter=sphere(.75, ("r", .1, .5), 90), tall=1.0, alpha=[(0, 0), (.2, 1), (1, 0)], attached=True, gain=2.2)
    e.part(20009, (life - .3, 1, .12), .8, [(0, 1.3), (1, 2.2)], (1, .8, .6), [(0, 0), (.25, .9), (1, 0)], gain=0.39, attached=True, play=(0, 9))
    embers(e, (life - .3, 1, .05), .6, .10, ("r", .3, 1.4), emitter=sphere(.8, ("r", .3, 1.4), 90)); specks(e, (life - .4, 1, .3), 1.2, [(0, 1.5), (1, 3)], .5, attached=True)
    return e
def orb_shot(i):                              # f650217: a small comet, core 0.5-0.7 m, orange tail
    e = Effect(i, None, flying=True); on = [(0, 1), (1, 1)]
    e.light(None, 3.6, LIT, [(0, .5), (1, .5)]); e.card(None, 20029, 1.0, HOT, on, gain=1.3); e.card(None, 20029, 2.0, C0, on, gain=.5)
    e.trail(None, 50034, .6, .45, C0, .9, gain=1.0); e.trail(None, 50034, .22, .35, HOT, 1, gain=1.5)
    flames(e, (None, 1, .033), .5, [(0, .7), (.3, .9), (1, .3)], .5, emitter=cone(.8, 60), gain=2.4, tall=1.0); embers(e, (None, 1, .05), .6, .07, .8, move=accel(1.5)); return e
def orb_hit(i):                               # f650218: only three light layers, 0.4-0.7 s, no smoke
    e = Effect(i, 1.2); e.light(.5, 5, LIT, OUT); e.card(.3, 20029, [(0, 1.0), (1, 2.4)], C0, [(0, 1), (1, 0)], gain=1.0)
    specks(e, (.1, 1, .033), .45, [(0, .5), (1, 1.8)], 0, gain=6); flames(e, (.1, 1, .033), .55, [(0, .5), (1, 1.4)], ("r", .5, 2), gain=2.2, alpha=OUT)
    embers(e, (.1, 5, .033), .9, .08, ("r", 1.5, 5), move=accel(4)); return e


# ---------- meteors ----------
def meteor_mouth(i, life):                    # f650210: the column of fire from the raised mouth
    e = Effect(i, life); e.light(life, 9, LIT, [(0, 0), (.08, 1), (.95, 1), (1, 0)]); em = life - .9
    embers(e, (em, 3, .033), 1.3, .12, ("r", 5, 9), emitter=cone(("r", 5, 9), 14), rot=(0, 0, 0), gain=5)
    specks(e, (em, 1, .1), 1.3, [(0, .5), (1, 4)], ("r", 4, 6.5), emitter=cone(("r", 4, 6.5), 8), rot=(0, 0, 0), gain=6)
    for n, dt, s, g in ((2, .033, 1.0, 1.5), (1, .067, 1.25, 1.3), (1, .1, .8, 1.7)):
        flames(e, (em, n, dt), 1.1, [(0, .6 * s), (.5, 2.4 * s), (1, 3.6 * s)], 0, emitter=cone(("r", 4.5 * s, 7 * s), 9), rot=(0, 0, 0), gain=g, tall=1.2)
    e.card(em, 20029, pulse(1.6, 2.4, em, .16), C0, [(0, 0), (.1, 1), (1, .8)], gain=1.6); smoke(e, (em, 1, .15), 1.8, [(0, 1.2), (1, 4.5)], 0, emitter=cone(("r", 5, 7), 12), rot=(0, 0, 0), alpha=[(0, 0), (.4, .4), (1, 0)]); return e
def meteor(i):                                # f650208 + f650207: glowing rock 1.5 m, halo, flames and sparks left behind
    e = Effect(i, None, flying=True); on = [(0, 1), (1, 1)]
    e.light(None, 6, LIT, [(0, .75), (1, .75)]); e.card(None, 51005, .9, (1, .75, .45), on, gain=.9); e.card(None, 20029, 3.4, C0, on, gain=.8)
    e.trail(None, 50034, 1.3, .55, C0, .8, gain=.9); e.trail(None, 50034, .5, .4, HOT, 1, gain=1.4)
    flames(e, (None, 1, .04), .6, [(0, 1.2), (.3, 1.6), (1, .6)], .4, emitter=sphere(.3, ("r", .2, .9), 90), gain=2.0, tall=1.0)
    smoke(e, (None, 1, .05), 1.2, [(0, .7), (1, 2.2)], .3, alpha=[(0, 0), (.3, .4), (1, 0)]); embers(e, (None, 2, .033), .9, .10, ("r", .5, 2), emitter=sphere(.4, ("r", .5, 2), 90), move=accel(1)); return e
def meteor_hit(i):                            # f650209: flash 10-20 m, fire splash thrown at 11 m/s, sparks, stones, dust; the ring is the edge of the damage
    e = Effect(i, 2.6); e.light(.7, 11, LIT, [(0, 1), (.6, .9), (1, 0)]); e.card(.4, 20029, [(0, 2), (1, 7)], C0, [(0, 1), (1, 0)], gain=.9, pos=(0, .8, 0))
    e.part(20004, (.033, 1, .033), .5, [(0, 3), (.45, 7.6), (1, 8.6)], C0, [(0, 1), (.45, .8), (1, 0)], gain=2.2, orient=2, rot=FLAT, pos=(0, .12, 0), scale=1)
    flames(e, (.1, 3, .033), .65, [(0, 1.0), (.5, 2.6), (1, 2.2)], 0, emitter=cone(("r", 4, 9), 50), move=accel(3, -.6), gain=2.2, tall=1.35)
    e.part(20009, (.067, 2, .033), .75, [(0, 1.6), (1, 4.4)], (1, .8, .6), OUT, gain=1.10, emitter=cone(("r", 1, 3), 40), rot=UP, play=(0, 13), pos=(0, .6, 0))
    specks(e, (.1, 2, .033), 1.2, [(0, 1.5), (1, 4.5)], ("r", 3, 7), gain=6); embers(e, (.1, 10, .033), 1.3, .12, ("r", 5, 12), emitter=cone(("r", 5, 12), 60), move=accel(9), gain=5.5)
    stones(e, (.067, 4, .033), 1.3, .30, ("r", 5, 9)); smoke(e, (.1, 2, .033), 2.2, [(0, 1.3), (1, 5)], ("r", 1.5, 3.5), alpha=[(0, 0), (.12, .55), (1, 0)]); return e


# ---------- waves, leaps, landings ----------
def wave(i, life, k=1.0):                     # f650221 / f650262: warm dust and light fire driven forward
    e = Effect(i, life + 1.0, flying=True); on = [(0, .6), (.1, 1), (.85, 1), (1, 0)]
    e.light(life, 5, LIT, on); e.card(life, 20029, [(0, 1.6 * k), (.3, 3.2 * k), (1, 3.4 * k)], C0, on, gain=.6)
    flames(e, (life, 2, .033), .6, [(0, .8 * k), (.5, 1.9 * k), (1, 1.4 * k)], ("r", .6, 2.2), gain=2.6, tall=1.25); e.part(20009, (life, 1, .067), .5, [(0, 1.2 * k), (1, 2.6 * k)], (1, .8, .6), OUT, gain=0.94, emitter=cone(1, 50), rot=UP, play=(0, 12))
    embers(e, (life, 2, .033), .9, .10, ("r", 1, 4), move=accel(3)); specks(e, (life, 1, .1), .9, [(0, 1.2), (1, 3)], 1.2); smoke(e, (life, 1, .05), 1.0, [(0, 1 * k), (1, 3 * k)], ("r", .5, 1.5), alpha=[(0, 0), (.25, .4), (1, 0)]); return e


# ---------- transformation, burning body ----------
def smoulder(i, life):                        # f650240: 9.7 s of faint red embers over the fallen body, growing
    e = Effect(i, life); g = [(0, 0), (.6, .35), (1, 1)]
    e.light(life, [(0, 6), (1, 10)], (1, .36, .16), [(0, 0), (.3, .12), (1, .8)]); em = life - .8
    flames(e, (em, [(0, 0), (em * .45, 0), (em * .5, 1), (em * .85, 2)], .067), 1.0, [(0, .9), (.5, 1.9), (1, 1.5)], 0, emitter=box(5, 1, 4, ("r", .4, 1.4), 15), gain=[(0, .8), (1, 1.8)], tall=1.5, alpha=HUMP)
    e.part(20031, (em, 1, .167), 1.5, [(0, 1.6), (1, 3.8)], (1, .42, .18), [(0, 0), (.3, .5), (1, 0)], gain=1.0, emitter=box(5, 1, 4, ("r", 1, 3), 20), rot=UP, play=(0, 50))
    embers(e, (em, [(0, 1), (em * .5, 2), (em * .9, 5)], .1), 2.0, .10, 0, emitter=box(6, 1, 5, ("r", 1, 3), 25), gain=5)
    e.card(life, 20029, [(0, 4), (1, 9)], C1, [(0, 0), (.5, .12), (1, .55)], gain=1.0); return e
def rise_blast(i):                            # f650242: the ball of fire in which the Prince stands up
    e = Effect(i, 3.2); e.light(2.0, 16, LIT, [(0, 0), (.05, 1), (.4, 1), (1, 0)]); e.card(1.6, 20029, [(0, 10), (.2, 26), (1, 30)], C0, [(0, 0), (.08, 1), (1, 0)], gain=1.1)
    for s, n, dt in ((1.0, 3, .033), (.75, 2, .067)):
        flames(e, (.8, n, dt), 1.0, [(0, 1.6 * s), (.6, 5.5 * s), (1, 6.5 * s)], 0, emitter=sphere(1.2, ("r", 5, 12), 90), move=accel(-2, -.7), gain=2.8, tall=1.2)
    e.part(20009, (.5, 2, .033), .9, [(0, 2.5), (1, 8)], (1, .8, .6), OUT, gain=1.21, emitter=sphere(1.5, ("r", 2, 6), 90), play=(0, 13))
    specks(e, (.8, 1, .033), 1.5, [(0, 2), (1, 8)], ("r", 6, 11), emitter=sphere(1, ("r", 6, 11), 90), gain=7); embers(e, (.8, 7, .033), 1.7, .16, 0, emitter=sphere(1.5, ("r", 7, 17), 90), move=accel(3, -.5), gain=6)
    smoke(e, (1.0, 1, .05), 2.0, [(0, 2.5), (1, 8)], 0, emitter=sphere(1.5, ("r", 3, 7), 90), alpha=[(0, 0), (.25, .4), (1, 0)]); return e


def glob(i):                                  # f650262: thrown from the hand, a heavy ball of fire with long tendrils
    e = Effect(i, None, flying=True); on = [(0, 1), (1, 1)]
    e.light(None, 6, LIT, [(0, .8), (1, .8)]); e.card(None, 20029, 2.6, C0, on, gain=.8); e.card(None, 51005, .7, HOT, on, gain=.7)
    e.trail(None, 50034, .9, .7, C0, .8, gain=.9); e.trail(None, 50034, .32, .5, HOT, 1, gain=1.4)
    flames(e, (None, 2, .033), .6, [(0, 1.0), (.3, 1.5), (1, .6)], .5, emitter=sphere(.3, ("r", .3, 1.6), 90), gain=2.6, tall=1.0)
    embers(e, (None, 3, .033), 1.0, .11, 0, emitter=sphere(.4, ("r", 1, 5), 90), move=accel(5)); return e
def glob_wait(i, life):                       # f650264: it lies on the floor and glows brighter: the warning before the burst
    e = Effect(i, life + .3); g = [(0, .4), (.8, 1), (1, 1)]
    e.light(life, [(0, 3), (1, 7)], LIT, g); e.card(life, 20029, [(0, 1.2), (1, 2.6)], C0, g, gain=1.6, pos=(0, .4, 0))
    e.part(20004, (.033, 1, .033), life, [(0, 2.0), (1, 6.5)], C0, [(0, .3), (.8, 1), (1, .9)], gain=1.5, orient=2, rot=FLAT, pos=(0, .1, 0), scale=1)
    flames(e, (life - .1, 1, .067), .5, [(0, .5), (.4, 1.1), (1, .8)], ("r", .5, 1.5), emitter=circle(.5, ("r", .4, 1.4), 40), pos=(0, .1, 0)); embers(e, (life - .1, 2, .067), .8, .09, ("r", 1, 4)); return e
def ground_fire(i):                           # f650281: tongues of fire on the floor under a dive
    e = Effect(i, 1.7); e.light(.8, 7, LIT, [(0, 1), (.6, .8), (1, 0)]); e.card(.7, 20029, [(0, 2), (1, 4)], C0, OUT, gain=.9, pos=(0, .4, 0))
    flames(e, (.35, 2, .033), .65, [(0, .8), (.5, 2.1), (1, 1.6)], 0, emitter=circle(1.0, ("r", 1, 3), 15), gain=2.4, tall=1.6, pos=(0, .1, 0)); embers(e, (.3, 3, .033), 1.1, .10, 0, emitter=circle(1.2, ("r", 2, 5), 30), move=accel(2))
    smoke(e, (.3, 1, .067), 1.3, [(0, 1), (1, 3)], ("r", 1, 2), alpha=[(0, 0), (.2, .35), (1, 0)]); return e


# ---------- both phases: claws, slams, kindling (candidates; the shipped v7 set stays until the pictures decide) ----------
DUST, DUST2 = (.62, .50, .42), (.30, .25, .23)   # DS3 (.75,.64,.56) x .625, a little darker on DSR rock (GUESS)
def ring(e, life, a, b, alpha=1.0, gain=2.0, rgb=C0):
    e.part(20004, (.033, 1, .033), life, [(0, a), (1, b)], rgb, [(0, 0), (.1, alpha), (.4, alpha * .8), (1, 0)], gain=gain, orient=2, rot=FLAT, pos=(0, .1, 0), scale=1)
def claw_hit(i):                              # f650245: warm dust, grit and a low ring; no fireball, a hint of embers from the burning hand
    e = Effect(i, 2.8); e.light(.35, 6, LIT, [(0, .8), (1, 0)]); e.card(.25, 20029, [(0, 1), (1, 3.6)], C0, [(0, .8), (1, 0)], gain=1.1, pos=(0, .3, 0))
    smoke(e, (.2, 1, .067), 1.5, [(0, 1.4), (1, 4.0)], ("r", 2.0, 4.2), rgb=[(0, DUST), (1, DUST2)], alpha=[(0, 0), (.13, .6), (1, 0)], emitter=cone(("r", 2, 4.2), 75))
    smoke(e, (.2, 1, .033), 2.0, [(0, .9), (1, 3.4)], ("r", .6, 1.4), rgb=[(0, DUST), (1, DUST2)], alpha=[(0, 0), (.1, .5), (.5, .4), (1, 0)], emitter=circle(1.0, ("r", .5, 1.6), 20))
    stones(e, (.1, 4, .033), 1.5, .20, ("r", 4, 6.6)); embers(e, (.1, 5, .033), 1.0, .085, ("r", 3, 8), emitter=cone(("r", 3, 8), 65), move=accel(8)); specks(e, (.067, 1, .033), .7, [(0, .8), (1, 2.6)], ("r", 1, 3), gain=4)
    ring(e, .9, 1.6, 6.5, .45, 1.3); return e
def slam(i):                                  # f650271: flash, flames up and out, embers, stones; the ring runs with the damage of bullet 502025 (2 -> 4.5 m in 0.15 s, then gone)
    e = Effect(i, 3.0); e.light(1.0, 10, LIT, [(0, 0), (.1, 1), (.4, 1), (1, 0)]); e.card(.9, 20000, 13, (1, .45, .22), [(0, .8), (.3, .6), (1, 0)], gain=.5, pos=(0, 1, 0)); e.card(.4, 20029, [(0, 3), (1, 9)], C0, [(0, 1), (1, 0)], gain=1.5, pos=(0, .8, 0))
    e.part(20004, (.033, 1, .033), .34, [(0, 4), (.45, 9), (1, 9.6)], C0, [(0, 1), (.8, .8), (1, 0)], gain=2.4, orient=2, rot=FLAT, pos=(0, .12, 0), scale=1)
    flames(e, (.1, 5, .033), .9, [(0, 1.1), (.5, 3.1), (1, 2.8)], 0, emitter=circle(1.6, ("r", 2.5, 5.5), 50), move=accel(1, -.6), gain=2.8, tall=1.4, pos=(0, .2, 0))
    flames(e, (.1, 3, .033), 1.0, [(0, 1.0), (.5, 3.0), (1, 2.6)], ("r", 3, 6.5), gain=2.6, tall=1.5); specks(e, (.1, 2, .033), 1.4, [(0, 1.4), (1, 6)], ("r", 2, 5), gain=6)
    embers(e, (.2, 7, .033), 1.5, .12, 0, emitter=cone(("r", 4, 11), 65), move=accel(6), gain=5.5); stones(e, (.067, 5, .033), 1.6, .30, ("r", 5, 10))
    smoke(e, (.1, 3, .033), 1.8, [(0, 1.4), (1, 5)], ("r", 1, 3), rgb=[(0, DUST), (1, DUST2)], alpha=[(0, 0), (.15, .5), (1, 0)], emitter=circle(1.8, ("r", 1, 3), 25)); return e
def claw_trail(i, life=.75):                  # f650260: narrow ribbons and sparks shed along the way of the hand
    e = Effect(i, life + .9); on = [(0, 0), (.12, 1), (.7, 1), (1, 0)]
    e.trail(life, 50034, .75, .28, C0, .8, gain=1.6); e.trail(life, 50034, .22, .36, HOT, 1, gain=2.6); e.light(life, 4.5, LIT, on)
    flames(e, (life, 2, .033), .5, [(0, .9), (1, 1.9)], .4, emitter=sphere(.5, ("r", .2, 1.2), 60), gain=2.2, tall=1.0, alpha=OUT); embers(e, (life, 2, .033), 1.0, .085, 0, emitter=sphere(.6, ("r", .6, 3), 60), move=accel(3)); return e
def ignite(i):                                # f650224: the body catches fire: a swelling glow, fire thrown outwards, long sparks
    e = Effect(i, 3.2); e.light(2.0, 10, LIT, [(0, 0), (.1, .7), (.25, .7), (1, 0)]); e.card(1.6, 20029, [(0, 4), (.19, 9), (1, 9)], C0, [(0, 0), (.19, .7), (1, 0)], gain=1.0)
    flames(e, (.7, 3, .033), .8, [(0, .9), (.5, 2.8), (1, 3.2)], 0, emitter=sphere(1.4, ("r", 1.6, 4.2), 80), gain=2.6, tall=1.3); specks(e, (.6, 1, .067), 1.2, [(0, 1), (1, 4.5)], 0, emitter=sphere(1.2, ("r", 2, 5), 80), gain=5)
    embers(e, (1.0, 4, .033), 1.8, .10, 0, emitter=sphere(1.4, ("r", 2, 5), 80), move=wobble(-.6, 25, 6)); smoke(e, (.6, 1, .067), 1.2, [(0, 1.6), (1, 4.2)], ("r", 2, 3.7), alpha=[(0, 0), (.2, .35), (1, 0)]); return e
def aura(i, life=None, k=1.0):                # f650250: four sparing layers, the body has to stay sharp. DS3: the glow is in the skin, around the wings only embers and haze; amounts are a GUESS by eye
    # The v7 effect it replaces drew its particles around the camera once the demon was 30 m away or more (narz/plomien_ciala.py: yellow in 16 of 48 frames, here 0).
    e = Effect(i, life); em = None if life is None else life - 1.6; on = [(0, 1), (1, 1)]
    flames(e, (em, 2, .067), 1.0, [(0, .8), (1, 1.25)], .12, emitter=box(4.0 * k, .8, 2.6 * k, ("r", .1, .8), 15), gain=2.0, tall=1.25, alpha=HUMP, attached=True)
    e.part(20031, (em, 1, .1), 1.5, [(0, 1.2), (1, 3.0)], (1, .45, .2), [(0, 0), (.13, .36), (1, 0)], gain=.9, emitter=box(5 * k, 1.2, 3 * k, 1.1, 25), rot=UP, play=(0, 50))
    embers(e, (em, 3, .1), 2.0, .10, 0, emitter=box(6.5 * k, 2, 4 * k, ("r", .8, 2.4), 30), gain=5); e.light(life, 8, LIT, [(0, .08), (1, .08)]); return e



# ---------- toxic (phase one, the extinguished demon) ----------
# DS3 f650290 / 291 / 293 / 296 / 298 / 299 (narz/ds3_lista.py): dull mauve smoke (.50,.35,.50), alpha blended at brightness 0.5, under a cloud of additive specks and dots of the same hue at 2.5-3 and more.
# Sizes, lives and rates follow DS3; TOX / TG brightness on DSR is a GUESS by eye. The v7 set was nearly white: many additive smoke layers stacked.
TOX, TOX2, TG, MIST, HEART = (.80, .58, .78), (.50, .36, .50), (1, .74, .98), (.88, .58, .88), (1, .84, .98)
def tox_smoke(e, emit, life, size, speed, a=.5, **k):
    """one card of dull smoke and one of thin glowing mist per tick: alpha-blended smoke alone takes the red of Demon Ruins and turns dark, additive cards alone (v7) burn out to white"""
    emit = (emit[0], 1, emit[2]) if isinstance(emit[1], (int, float)) and emit[1] <= 2 else emit; m = dict(k); m.setdefault("emitter", cone(speed, 60)); m.setdefault("move", accel(-.6))
    smoke(e, emit, life, size, speed, rgb=[(0, TOX), (1, TOX2)], alpha=[(0, 0), (.2, a), (.6, a * .8), (1, 0)], **k)
    e.part(20031, emit, life, size, MIST, [(0, 0), (.2, a), (.6, a * .7), (1, 0)], gain=.95, rot=UP, rate=("r", -.3, .3), play=(0, 50), **m)
def tox_specks(e, emit, life, size, speed, gain=4.0, **k): specks(e, emit, life, size, speed, rgb=TG, gain=gain, alpha=[(0, 0), (.2, 1), (.6, .8), (1, 0)], **k)
def tox_dots(e, emit, life, speed, size=.075, gain=2.6, **k): e.part(20016, emit, life, size, TG, [(0, 1), (.7, 1), (1, 0)], gain=gain, tall=1.3, orient=4, spin=None, rate=None, scale=("r", .4, 1.5), emitter=k.pop("emitter", cone(speed, 60)), move=k.pop("move", wobble(-.3, 25, 6)), rot=UP, **k)
def tox_cloud(i, life=3.5):                   # f650293: the cloud left by the short spit; seen exactly as long as bullet 502022 hurts (3.5 s, 1.8 m)
    e = Effect(i, life + .4); on = [(0, 0), (.1, 1), (.85, 1), (1, 0)]; em = life - 1.1; ball = sphere(1.0, ("r", .2, .7), 90)
    e.light(life, 5, TG, [(0, 0), (.1, .35), (.8, .3), (1, 0)]); e.card(life, 20029, [(0, 1.5), (.2, 3.4), (1, 4.0)], TG, on, gain=.32, pos=(0, .5, 0))
    e.card(life, 20029, [(0, .8), (.2, 1.8), (1, 2.1)], HEART, on, gain=.55, pos=(0, .5, 0)); tox_smoke(e, (em, 2, .10), 1.4, [(0, 1.3), (1, 3.6)], 0, .60, emitter=ball, pos=(0, .5, 0)); tox_specks(e, (em, 1, .167), 1.4, [(0, 1.0), (1, 3.2)], 0, 4.5, emitter=ball, pos=(0, .5, 0))
    tox_dots(e, (em + .2, 3, .067), 1.3, 0, emitter=sphere(1.5, ("r", .2, .9), 90), pos=(0, .6, 0)); return e
def tox_stream(i, life=1.2):                  # f650296: the breath that sweeps along the floor
    e = Effect(i, life + .9, flying=True); on = [(0, .3), (.15, 1), (.85, 1), (1, 0)]
    e.card(life, 20029, [(0, 1.0), (1, 2.8)], HEART, on, gain=.50); tox_smoke(e, (life, 2, .067), .7, [(0, 1.1), (1, 3.1)], ("r", .3, 1.4), .85); tox_specks(e, (life, 1, .067), .8, [(0, 1.0), (1, 2.8)], ("r", .3, 1.2), 5.0)
    tox_dots(e, (life, 2, .05), .9, ("r", .4, 2.2)); return e
def tox_burst(i):                             # f650299: the eruption of the line blasts
    e = Effect(i, 2.6); e.light(.5, 9, TG, [(0, 1), (.3, .9), (1, 0)]); e.card(.4, 20029, [(0, 1.0), (1, 7)], TG, [(0, 1), (.25, 1), (1, 0)], gain=.60, pos=(0, .6, 0)); e.card(.45, 20029, [(0, .8), (1, 3.2)], HEART, [(0, 1), (.3, 1), (1, 0)], gain=1.1, pos=(0, .6, 0))
    tox_smoke(e, (.1, 4, .033), 1.1, [(0, 1.2), (1, 3.75)], 0, .6, emitter=cone(("r", 2, 7), 55), move=accel(1, -.7)); tox_specks(e, (.1, 2, .033), 1.0, [(0, 1.2), (1, 3.75)], 0, 5.5, emitter=cone(("r", 2, 6), 50), move=accel(1, -.7))
    tox_dots(e, (.1, 14, .033), 1.7, 0, .09, 3.2, emitter=cone(("r", 3, 10), 60), move=accel(2.5, -.4)); stones(e, (.067, 3, .033), 1.2, .16, ("r", 3, 6.5)); return e
def tox_mouth(i, life=1.0):                   # f650290: fumes at the mouth before the breath
    e = Effect(i, life + .8); tox_smoke(e, (life, 2, .10), .8, [(0, .6), (1, 2.1)], ("r", .4, 1.4), .55); tox_specks(e, (life, 1, .15), .7, [(0, .4), (1, 1.6)], ("r", .3, 1.0), 3.5)
    tox_dots(e, (life, 2, .067), .8, ("r", .5, 2)); e.card(life, 20029, [(0, .4), (1, 1.6)], TG, [(0, 0), (.6, 1), (1, 0)], gain=.35); return e
def tox_glob(i):                              # f650291 / f650298: the lobbed glob and the streak along the floor
    e = Effect(i, None, flying=True); on = [(0, 1), (1, 1)]; e.light(None, 4, TG, [(0, .35), (1, .35)]); e.card(None, 20029, 1.5, TG, on, gain=.45); e.card(None, 20029, .75, HEART, on, gain=.6)
    tox_smoke(e, (None, 2, .067), .8, [(0, .8), (1, 2.2)], ("r", .2, .9), .55); tox_specks(e, (None, 1, .10), .8, [(0, .7), (1, 2.0)], ("r", .2, .8), 4.0); tox_dots(e, (None, 2, .05), .9, ("r", .3, 1.8), move=accel(-.3)); return e   # no wobble here: vanilla has no endless flying cluster with action 84


ALL = {200000500: lambda i: laser_charge(i, 2.1), 200000501: lambda i: laser_mouth(i, 6.5), 200000502: laser_beam, 200000503: laser_ground, 200000512: hand_fire, 200000513: lambda i: orb(i, ORB_LIFE), 200000514: orb_shot,
       200000515: orb_hit, 200000521: lambda i: meteor_mouth(i, 7.6), 200000522: meteor, 200000523: meteor_hit, 200000525: lambda i: smoulder(i, 9.7), 200000526: rise_blast,
       200000527: lambda i: laser_charge(i, 1.65), 200000528: lambda i: laser_mouth(i, 1.3, 1.35), 200000529: lambda i: wave(i, .8),
       200000530: lambda i: laser_ground(i, 1.4, .5), 200000531: glob, 200000532: lambda i: glob_wait(i, 1.1), 200000533: ground_fire, 200000534: meteor_hit}
CAND = {200000535: claw_hit, 200000536: slam, 200000537: claw_trail, 200000538: ignite, 200000539: lambda i: aura(i, 8.0)}   # lab only, to compare with 505 / 506 / 516 / 517 / 504
SWAP = {200000508: tox_cloud, 200000509: tox_stream, 200000510: tox_burst, 200000511: tox_mouth, 200000519: tox_glob, 200000505: claw_hit, 200000506: slam, 200000516: claw_trail, 200000517: ignite, 200000504: aura}   # these in place of the v7 set: "efekty.py kand" = lab overlay, "efekty.py swap [ID ...]" = the pack
if __name__ == "__main__" and sys.argv[1:2] in (["kand"], ["swap"]):
    want = [int(x) for x in sys.argv[2:]] or list(SWAP); dst = pakuj.LAB if sys.argv[1] == "kand" else pakuj.SHIP; pakuj.pack([SWAP[i](i) for i in want], dst if dst.exists() else pakuj.SHIP, dst)
elif __name__ == "__main__":
    a = sys.argv[1:]; want = [int(x) for x in a[1:]] or list(ALL) + ([] if a[:1] == ["ship"] else list(CAND)); dst = pakuj.LAB if a[:1] != ["ship"] else pakuj.SHIP
    T = ALL | CAND; pakuj.pack([T[i](i) for i in want], dst if dst.exists() else pakuj.SHIP, dst)
