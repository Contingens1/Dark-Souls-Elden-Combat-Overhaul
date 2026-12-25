"""laser_warstwy.py [lab] - round 2 of the Demon Prince laser: eight looks E-L that differ in how they are BUILT (layers, silhouette, colour, rhythm), not in brightness. Only pictures: bullets, damage and timing stay.
The player on round 1: "to nie chodzi o samo wzmacnianie efektu, tylko o więcej warstw". There every look was the same white tube (smooth additive trails); here the shape sits in our own textures (tekstury_wlasne.py)
and every coloured sheath is alpha-blended first: added on top of the orange cave, violet, blue or red only turn white.
Rule: the solid body is 1.5 m wide = the damage; what sticks out is thin, torn or see-through. Fire on the ground is gone with the damage (0.25 s, fading by 0.46 s); embers, smoke and cooling rock may stay.
[DS3] = taken from f650201-204, everything else [OWN]; all brightness, amounts and colours by eye (GUESS). IDs 200000580 + 10 * n + slot; standalone files work/laser/<letter>/f<pack ID>.ffx"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from laser_warianty import *
import laser_warianty as W1, tekstury_wlasne as T
LET = "EFGHIJKL"; FLY = 4.7   # metres the 280 m/s bullet flies in one frame: what it drops is spread over that box, or it would sit in clumps
ON = [(0, 1), (.9, 1), (1, 0)]; QUICK = [(0, 1), (.4, .9), (1, 0)]
row = lambda r, sp=0, ang=20: box(r, r, FLY, sp, ang)
SORT = -10; AM = 3.0; SOLID = 7    # measured in the lab 12-25 (tests 660-674): blend mode 2 on a trail or a flat glow stays see-through whatever the alpha; mode 7 (vanilla: the flame sheet 20030) really covers and keeps the colour. Sorted nearer (-10), or the red ground haze of the arena is drawn over it
class Fx(Effect):                   # draw order inside a look: covering layers first (SORT), glowing ones on top of them (SORT - 3)
    def card(self, *a, **k): k.setdefault("depth", SORT - 3); super().card(*a, **k)
    def part(self, *a, **k): k.setdefault("depth", SORT if k.get("blend") else SORT - 3); super().part(*a, **k)
def dark(rgb): c = rgb if isinstance(rgb, tuple) else rgb[0][1]; return max(c) < .2      # mode 7 adds more than it covers, so black vanishes in it: black and near-black layers use mode 2 with a high alpha multiplier
def how(rgb, a7=1.4, a2=2.5): return dict(blend=2, amod=a2) if dark(rgb) else dict(blend=SOLID, amod=a7)
def cover(e, life, size, rgb, alpha, gain=1.0, tex=20029, **k):
    for _ in range(2 if dark(rgb) else 1): e.part(tex, (.033, 1, .033), life, size, rgb, alpha, gain=gain, scale=1, spin=None, rate=None, attached=True, **how(rgb, 2.5, 6), **k)   # one covering disc that stays with the mouth or the bullet
FULL = lambda tex: 30050 <= tex < 30070   # the game takes the trail width as HALF of what is seen. w here = metres seen for our own textures; the soft vanilla bands keep the raw number (their visible core is about 0.9 of it)
def band(e, tex, w, sec, rgb, gain=1, alpha=1, blend=0, soft=None, amod=1.0, sort=None, **k): e.trail(.75, tex, w / 2 if FULL(tex) else w * .6, sec, rgb, alpha, gain=gain, blend=blend, fade=soft or ends(sec), amod=amod, sort=(SORT - 3 if blend == 0 else SORT) if sort is None else sort, **k)
def solid(e, tex, w, sec, rgb, alpha=.95, gain=1, **k): [band(e, tex, w, sec, rgb, gain, alpha, 2 if dark(rgb) else SOLID, amod=max(k.get("amod", AM), 8 if dark(rgb) else 0), sort=SORT + 1 if dark(rgb) else None) for _ in range(2 if dark(rgb) else 1)]       # alpha-blended: keeps its own colour in front of the lava
def head(e, sec, rgb, size=1.7, g=1.6, blend=0, tex=20029): cover(e, .10 + 1.8 * sec, size, rgb, [(0, 1), (.8, .9), (1, 0)], g) if blend else e.card(.10 + 1.8 * sec, tex, size, rgb, [(0, 1), (.8, .9), (1, 0)], gain=g * (.7 if sec > .12 else 1), blend=blend)   # hides the straight end of a short trail
def along(e, tex, n, life, size, rgb, alpha, sec=.10, r=.7, sp=0, ang=20, **k): e.part(tex, (max(.1, sec), n, .017), life, size, rgb, alpha, emitter=row(r, sp, ang), rot=(0, 0, 0), **k)     # a layer dropped along the whole beam
def drift(e, n, life, size, rgb, a, sec=.10, r=.5, up=-1.5, tex=61630, **k): along(e, tex, n, life, size, rgb, [(0, 0), (.25, a), (1, 0)], sec, r, ("r", .3, 1.5), 90, play=(0, 50), move=accel(up), rate=("r", -.4, .4), depth=SORT + 1, **how(rgb), **k)
def ring(e, life, a, b, rgb, g=2, y=.1, tex=20004, alpha=QUICK, blend=0): e.part(tex, (.033, 1, .033), life, [(0, a), (1, b)], rgb, alpha, gain=g, orient=2, rot=FLAT, pos=(0, y, 0), scale=1, blend=blend)
def spin_card(e, life, tex, size, rgb, alpha, turns, g=1, blend=0): e.part(tex, (.033, 1, .033), life, size, rgb, alpha, gain=g, blend=blend, scale=1, rate=6.283 * turns, attached=True)   # not a card with a turning curve: that one grew over the whole screen (vanilla never has a curve there)
def suck(e, life, rgb, r=4.5, n=4, tex=20016, size=.17, tall=3.6, g=5): e.part(tex, (life - .4, n, .033), .55, size, rgb, [(0, 0), (.3, 1), (1, 1)], gain=g, tall=tall, orient=4, spin=None, rate=None, emitter=sphere(r, -r * 1.8, 0), attached=True)   # [DS3] f650201 #05: sparks drawn into the mouth
def puffs(e, life, n, size, rgb, a, sp=1.5, t=1.1, tex=61630, g=1): e.part(tex, (max(.1, life - .6), n, .067), t, size, rgb, [(0, 0), (.25, a), (1, 0)], play=(0, 50), emitter=sphere(.6, ("r", sp * .4, sp), 90), move=accel(-1.2), depth=SORT + 1, gain=g, **how(rgb))
DROP = 20029   # white spark for the tinted looks: the spark of the game (20016) is orange itself
def fall(e, sec, n, size, rgb, g=5, life=.8, grav=14, tall=2.2, tex=20016): along(e, tex, n, life, size, rgb, [(0, 1), (.8, 1), (1, 0)], sec, .6, ("r", .2, 1.2), 90, gain=g, tall=tall, orient=4, spin=None, rate=None, move=accel(grav))   # drops that fall off the beam

# E - DRAGON FIRE: thin white core, torn tongues of flame along the whole beam that peel off upwards, black smoke above. [DS3] colours, flash and flare; the flames on the beam are [OWN]
def look_e():
    def charge(i, L): e = Fx(i, L); lamp(e, L, 14, 3, SWELL); suck(e, L, HOT); flames(e, (L - .5, 3, .05), .5, [(0, 2.0), (1, .3)], -6, emitter=sphere(3.0, -6, 0), move=accel(0), gain=2.4, attached=True); e.card(L, 20029, pulse(1.0, 1.4, L), HOT, SWELL, gain=2.2); puffs(e, L, 1, [(0, .8), (1, 3)], SMOKE2, .7); return e
    def mouth(i, L): e = Fx(i, L); lamp(e, L, 24, 2.8); flash(e, 9, 1.5); flames(e, (L - .4, 4, .033), .42, [(0, .9), (.6, 2.6), (1, 2.0)], ("r", 3, 9), emitter=sphere(.5, ("r", 3, 9), 90), gain=1.6, tall=1.6); e.card(L, 20029, pulse(1.8, 2.3, L), HOT, FADE, gain=2.2); puffs(e, L, 2, [(0, 1), (1, 4)], (.10, .08, .08), .8, 3); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); solid(e, 30060, 4.6, sec, (.05, .03, .03), .6, amod=1.4); solid(e, 30051, 4.0, sec, (1, .30, .04), .8, 1.5); solid(e, 30052, 3.0, sec, (1, .52, .10), 1, 1.8); band(e, 50034, .85, sec, (1, .93, .66), 2.6); head(e, sec, C0, 2.4); along(e, 20030, 2, .42, [(0, .9), (.4, 1.9), (1, 1.2)], grad(), FAST, sec, .7, ("r", 1, 5), 40, gain=1.3, tall=1.5, play=(0, 34), move=accel(-14)); drift(e, 1, .9, [(0, 1.0), (1, 3.2)], (.07, .05, .05), .75, sec, .4, -5); return e
    def ground(i, big=False):
        e = Fx(i, 2.2); k = 1.25 if big else 1; lamp(e, .35, 14, 1.3, QUICK, pos=(0, 1.5, 0)); flames(e, (.067, 4, .033), .46, [(0, 1.2 * k), (.4, 3.2 * k), (1, 2.6 * k)], 0, emitter=cone(("r", 5, 12), 48), move=accel(2), gain=1.6, tall=1.7); spark_rain(e, 4); hit(e, .7, .4)
        smoke(e, (.1, 1, .033), 2.0, [(0, 1.2), (1, 5)], ("r", 2, 4), rgb=(.08, .06, .06), alpha=[(0, 0), (.15, .7), (1, 0)], amod=2.5, depth=-5, blend=2); return e
    return charge, mouth, beam, ground
# F - ECLIPSE: a black tube with a blood-red rim and one white-hot thread in it; black smoke, black disc in the mouth. [OWN]
def look_f():
    BLK, RED = (.012, 0, .01), (1, .05, .03)
    def charge(i, L): e = Fx(i, L); cover(e, L, [(0, .5), (.9, 5.2), (1, 4)], BLK, [(0, 0), (.2, 1), (1, 1)]); e.card(L, 20004, [(0, 9), (.9, 2.6), (1, 2.2)], RED, SWELL, gain=1.6); suck(e, L, RED, 5.5, 5, DROP, .15, g=6); puffs(e, L, 2, [(0, 2.4), (1, .5)], BLK, .9, 1); e.card(L, 20029, [(0, .1), (1, .6)], (1, .9, .85), SWELL, gain=3); return e
    def mouth(i, L): e = Fx(i, L); cover(e, L, pulse(5.0, 5.8, L, .3), BLK, FADE); e.card(L, 20004, pulse(3.4, 3.9, L, .2), RED, FADE, gain=3); e.card(L, 20029, pulse(.7, 1.0, L), (1, .92, .88), FADE, gain=3.2); puffs(e, L, 3, [(0, 1.4), (1, 4.2)], BLK, .9, 5); e.part(20004, (max(.1, L - .5), 1, .4), .45, [(0, 2.5), (1, 9)], RED, QUICK, gain=1.6, scale=1); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); solid(e, 30060, 3.4, sec, BLK, .8, amod=1.4); solid(e, 30062, 1.85, sec, BLK, 1); band(e, 30059, 1.9, sec, (1, 1, 1), 2.2); band(e, 50034, .34, sec, (1, .93, .9), 4); head(e, sec, BLK, 2.6, 1, 2); head(e, sec, (1, .9, .85), .7, 3); drift(e, 1, .8, [(0, 1.3), (1, 2.8)], BLK, .75, sec, .5, -1); return e
    def ground(i, big=False):
        e = Fx(i, 2.2); k = 1.3 if big else 1; e.part(30065, (.033, 1, .033), .9, [(0, 2.4 * k), (.2, 4.6 * k), (1, 5 * k)], RED, [(0, 1), (.4, .8), (1, 0)], gain=3, orient=2, rot=FLAT, pos=(0, .1, 0)); ring(e, .35, 1, 5.5 * k, RED, 2.4)
        smoke(e, (.067, 3, .033), 1.5, [(0, 1.0), (1, 3.6 * k)], ("r", 3, 7), rgb=BLK, alpha=[(0, 0), (.1, .95), (1, 0)], amod=2.5, depth=-5, blend=2); e.part(DROP, (.067, 5, .033), .8, 0.093, RED, ON, gain=6, tall=3, orient=4, spin=None, rate=None, emitter=cone(("r", 6, 14), 55), move=accel(10), rot=UP); return e
    return charge, mouth, beam, ground
# G - TWO SPIRALS: a thin thread with a gold and a crimson strand twisted around it, dark gaps between them; everything turns. [OWN]
def look_g():
    GOLD, CRIM, DK = (1, .80, .30), (1, .16, .03), (.05, .01, .01)
    def charge(i, L): e = Fx(i, L); lamp(e, L, 14, 3, SWELL); spin_card(e, L, 30064, [(0, 8), (.95, 2.4), (1, 2)], GOLD, SWELL, 1.6, 2.6); spin_card(e, L, 30064, [(0, 5), (.95, 1.6), (1, 1)], CRIM, SWELL, 2.4, 3); e.card(L, 20029, pulse(.6, .9, L), HOT, SWELL, gain=1.6); return e
    def mouth(i, L): e = Fx(i, L); lamp(e, L, 22, 2.6); cover(e, L, 4.2, DK, FADE); spin_card(e, L, 30064, pulse(5.6, 6.2, L, .3), GOLD, FADE, 2.2, 2.6); spin_card(e, L, 30064, pulse(3.4, 3.9, L, .2), CRIM, FADE, 3.1, 3.4); e.card(L, 20029, pulse(1.0, 1.3, L), HOT, FADE, gain=2.8); flash(e, 7, 1.2); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); solid(e, 30062, 2.0, sec, DK, .72); band(e, 30054, 2.1, sec, CRIM, 3.2); band(e, 30053, 2.1, sec, GOLD, 2.6); band(e, 50034, .30, sec, (1, .95, .8), 3.4); head(e, sec, GOLD, 1.3, 1.8); along(e, 20016, 2, .45, .10, GOLD, ON, sec, .9, ("r", .5, 3), 90, gain=5, tall=1.6, orient=4, spin=None, rate=None); return e
    def ground(i, big=False):
        e = Fx(i, 1.6); k = 1.3 if big else 1; lamp(e, .3, 13, 1.1, QUICK, pos=(0, 1.5, 0))
        for rgb, s, r in ((GOLD, 5.4, 9), (CRIM, 3.8, 14)): e.part(30064, (.033, 1, .033), .55, [(0, s * .4 * k), (1, s * k)], rgb, QUICK, gain=3, orient=2, rot=FLAT, pos=(0, .1, 0), scale=1, rate=r)
        hit(e, .55, .4); e.part(20016, (.067, 6, .033), .8, .13, GOLD, ON, gain=5, tall=3, orient=4, spin=None, rate=None, emitter=circle(1.2, ("r", 6, 11), 25), move=accel(9), rot=UP); return e
    return charge, mouth, beam, ground
# H - BLOOD LIGHTNING: a dark crimson beam with white-pink arcs jumping over it, cracks of lightning at the mouth and on the ground; it flickers. [OWN]
def look_h():
    DK, RED, PK = (.30, 0, .015), (1, .10, .10), (1, .62, .62)
    FL = lambda L: [(k / 24, (1, .25, .8, .1, .9, .4)[k % 6]) for k in range(24)] + [(1, 0)]
    def bolts(e, L, n, size, g=4): e.part(30065, (L, n, .05), .09, size, PK, [(0, 1), (.5, .8), (1, 0)], gain=g, attached=True, emitter=sphere(.5, 0, 0))
    def charge(i, L): e = Fx(i, L); lamp(e, L, 14, 2.4, SWELL); cover(e, L, [(0, .5), (1, 3.4)], DK, [(0, 0), (.2, .9), (1, .9)]); bolts(e, L - .1, 1, [(0, 3.4), (1, 2.2)]); suck(e, L, RED, 5, 3, DROP, .15, g=6); e.card(L, 20029, pulse(.5, 1.1, L, .1), PK, SWELL, gain=1.6); return e
    def mouth(i, L): e = Fx(i, L); lamp(e, L, 22, 2.4); cover(e, L, 4.4, DK, FADE); bolts(e, L - .1, 2, [(0, 4.0), (1, 5.4)], 4.5); e.card(L, 20012, pulse(6, 9, L, .1), PK, FL(L), gain=2.4); e.card(L, 20029, pulse(1.1, 1.6, L, .1), (1, .85, .85), FADE, gain=2.8); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); solid(e, 30062, 2.0, sec, (.04, 0, 0), .8); solid(e, 30062, 1.9, sec, DK, .88, 1.2); band(e, 20007, 3.2, sec, RED, .5); band(e, 30056, 2.0, sec, RED, 3.4); band(e, 30055, 3.6, sec, PK, 3.6); band(e, 50034, .32, sec, (1, .9, .9), 3.6); head(e, sec, RED, 2, 1.4); along(e, 30066, 1, .08, [(0, 1.6), (1, 2.6)], PK, [(0, 1), (1, 0)], sec, .5, gain=4); return e
    def ground(i, big=False):
        e = Fx(i, 1.4); k = 1.3 if big else 1; lamp(e, .3, 13, 1.0, QUICK, pos=(0, 1.5, 0)); e.part(30065, (.1, 1, .033), .22, [(0, 3 * k), (1, 6 * k)], PK, [(0, 1), (.5, .7), (1, 0)], gain=4, orient=2, rot=FLAT, pos=(0, .1, 0)); e.part(30065, (.1, 2, .033), .12, [(0, 2.4 * k), (1, 3.6 * k)], RED, [(0, 1), (1, 0)], gain=4, pos=(0, .8, 0)); hit(e, .5, .4)
        disc(e, 1.2, [(0, 3 * k), (1, 3.4 * k)], [(0, (1, .2, .15)), (1, (.4, .01, .02))], [(0, 1), (.4, .6), (1, 0)], 1.6, tex=20043); e.part(DROP, (.067, 5, .033), .7, 0.078, PK, ON, gain=6, tall=4, orient=4, spin=None, rate=None, emitter=cone(("r", 8, 17), 60), move=accel(10), rot=UP); return e
    return charge, mouth, beam, ground
# I - PULSES: no even tube, but a thin line with separate fire drops racing along it and rings bursting off; the mouth beats in the same rhythm. [DS3] colours; the rest [OWN]
def look_i():
    def beat(L, a, b): n = max(2, int(L / .2)); return [(k / (2 * n), b if k % 2 else a) for k in range(2 * n)] + [(1, a)]
    def charge(i, L): e = Fx(i, L); lamp(e, L, 14, 3, SWELL); e.card(L, 20029, beat(L, .5, 2.4), C0, SWELL, gain=2); e.card(L, 20029, beat(L, .3, 1.0), HOT, SWELL, gain=2.8); e.part(20004, (L - .4, 1, .2), .4, [(0, 6), (1, .4)], C0, [(0, 0), (.5, 1), (1, 1)], gain=2.2, scale=1, attached=True); return e
    def mouth(i, L): e = Fx(i, L); lamp(e, L, 22, 2.6); flash(e, 8, 1.4); e.card(L, 20029, beat(L, 1.4, 4.4), C0, FADE, gain=1.6); e.card(L, 20029, beat(L, .8, 1.8), HOT, FADE, gain=2.8); e.part(20004, (max(.1, L - .4), 1, .2), .38, [(0, 1.2), (1, 7.5)], C0, QUICK, gain=2.4, scale=1); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); solid(e, 30062, 2.0, sec, (.16, .03, .01), .55); solid(e, 30057, 2.7, sec, (1, .36, .06), 1, 1.8); band(e, 30057, 1.3, sec, (1, .8, .4), 1.6); band(e, 50034, .30, sec, (1, .9, .6), 3); head(e, sec, C0, 1.7); e.part(20004, (max(.1, sec), 1, .017), .30, [(0, 1.4), (1, 4.2)], (1, .55, .2), [(0, 1), (1, 0)], gain=2, orient=2, scale=1, rate=None, spin=None); return e
    def ground(i, big=False):
        e = Fx(i, 1.3); k = 1.3 if big else 1; lamp(e, .3, 13, 1.1, QUICK, pos=(0, 1.5, 0)); hit(e, .8, .5); ring(e, .45, 1.2, 7.5 * k, C0, 3); ring(e, .30, .6, 4.0 * k, HOT, 3); spark_rain(e, 4, (7, 15)); rocks(e, 2, .3, (6, 11)); return e
    return charge, mouth, beam, ground
# J - LIQUID LAVA: a heavy stream of cracked dark crust and yellow melt, no white; drops fall off it, it leaves a molten groove, a wall of fire and stones. [DS3] wall of fire behind the beam; the stream is [OWN]
def look_j():
    MELT = [(0, (1, .62, .15)), (.5, (1, .32, .04)), (1, (.6, .08, .01))]
    def charge(i, L): e = Fx(i, L); lamp(e, L, 13, 2.6, SWELL); cover(e, L, [(0, .4), (1, 2.6)], (1, .30, .04), [(0, 0), (.2, 1), (1, 1)], 1.2); e.card(L, 20029, [(0, .1), (1, 1.1)], (1, .66, .18), SWELL, gain=1.8); suck(e, L, (1, .45, .08), 3.6, 4, size=.3, tall=1.4, g=3.4); e.part(20009, (L - .4, 1, .1), .8, [(0, 1.2), (1, 2.6)], (1, .55, .2), HUMP, gain=.9, attached=True, play=(0, 9)); e.part(20016, (L - .5, 2, .05), .8, .24, MELT, ON, gain=3, tall=1.8, orient=4, spin=None, rate=None, emitter=sphere(.5, ("r", .3, 1.5), 90), move=accel(13)); return e
    def mouth(i, L): e = Fx(i, L); lamp(e, L, 20, 2.2); cover(e, L, pulse(3.0, 3.7, L, .2), (1, .30, .04), FADE, 1.2); e.card(L, 20029, pulse(1.3, 1.7, L), (1, .66, .18), FADE, gain=1.8); e.part(20009, (max(.1, L - .4), 2, .067), .5, [(0, 1.6), (1, 3.4)], (1, .5, .16), OUT, gain=1.1, attached=True, play=(0, 13)); e.part(20016, (max(.1, L - .5), 6, .05), .9, .30, MELT, ON, gain=3.4, tall=1.8, orient=4, spin=None, rate=None, emitter=sphere(.6, ("r", 2, 7), 90), move=accel(13)); puffs(e, L, 1, [(0, 1), (1, 3.4)], (.09, .06, .05), .7, 2); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); band(e, 20007, 3.4, sec, (1, .22, .03), .45); solid(e, 30062, 1.9, sec, (.04, .01, .01), .95); solid(e, 30058, 1.8, sec, (1, 1, 1), 1, 1.35); head(e, sec, (1, .35, .06), 1.9, 1.1); fall(e, sec, 3, .22, MELT, 3.6); return e
    def ground(i, big=False):
        e = Fx(i, 2.8); k = 1.3 if big else 1; lamp(e, .35, 13, 1.1, QUICK, pos=(0, 1.2, 0)); seam(e, 2.7, 3.4 * k, 2.4); burst(e, 3.0 * k, 1.0, 1, .46); flames(e, (.067, 2, .033), .46, [(0, 1.3), (.4, 3.0 * k), (1, 2.6 * k)], 0, emitter=cone(("r", 6, 11), 14), move=accel(3), gain=2.4, tall=2.0); rocks(e, 5, .5, (6, 12))
        e.part(20016, (.067, 7, .033), 1.0, .30, MELT, ON, gain=3.6, tall=1.6, orient=4, spin=None, rate=None, emitter=cone(("r", 5, 11), 55), move=accel(13), rot=UP); smoke(e, (.067, 1, .033), 2.4, [(0, 1.0), (1, 4)], ("r", 1.5, 3), rgb=(.09, .06, .05), alpha=[(0, 0), (.15, .6), (1, 0)], amod=2.5, depth=-5, blend=2); return e
    return charge, mouth, beam, ground
# K - PLAGUE: a violet stream wrapped in rolling smoke, after the poison of the first phase; a pale thin core, drops, a violet pool that steams. [OWN]
def look_k():
    VI, DV, PA = (.55, .10, .80), (.20, .03, .30), (1, .82, 1)
    def charge(i, L): e = Fx(i, L); lamp(e, L, 13, 2, SWELL); puffs(e, L, 3, [(0, 2.6), (1, .6)], VI, .85, 1, .8, g=1.6); cover(e, L, [(0, .5), (1, 3.2)], VI, [(0, 0), (.3, .9), (1, 1)], 1.4); suck(e, L, (.95, .35, 1), 4.5, 4, DROP, .15, g=5); e.card(L, 20029, pulse(.6, 1.0, L), PA, SWELL, gain=2.2); return e
    def mouth(i, L): e = Fx(i, L); cover(e, L, pulse(4.6, 5.2, L, .3), VI, FADE, 1.3); puffs(e, L, 4, [(0, 1.4), (1, 4.2)], [(0, VI), (1, DV)], .9, 4, g=1.6); e.card(L, 20012, pulse(3, 4, L, .2), PA, FADE, gain=2.4); e.card(L, 20029, pulse(1.0, 1.3, L), PA, FADE, gain=2.4); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); solid(e, 30060, 3.8, sec, DV, .8, 1.3, amod=1.4); solid(e, 30062, 2.1, sec, (.03, 0, .05), .7); solid(e, 30062, 2.0, sec, VI, .92, .85); band(e, 30060, 1.7, sec, (.75, .30, .85), .7); band(e, 33, 1.4, sec, (.9, .35, 1), 1.2); band(e, 50034, .40, sec, PA, 3); head(e, sec, VI, 2.6, 1.4, 2); drift(e, 2, 1.0, [(0, 1.2), (1, 3.4)], [(0, VI), (1, DV)], .75, sec, .6, -1.2, gain=1.6); fall(e, sec, 2, .12, (.9, .35, 1), 3.0, tex=DROP); return e
    def ground(i, big=False):
        e = Fx(i, 2.4); k = 1.3 if big else 1; e.part(20029, (.033, 1, .033), 2.0, [(0, 2.6 * k), (.1, 4.4 * k), (1, 4.8 * k)], [(0, VI), (1, DV)], [(0, .95), (.3, .7), (1, 0)], gain=1.2, orient=2, rot=FLAT, pos=(0, .08, 0), blend=SOLID, amod=2.5); smoke(e, (.067, 3, .033), 1.7, [(0, 1.2), (1, 4.4 * k)], ("r", 2, 5), rgb=[(0, VI), (1, DV)], gain=1.6, alpha=[(0, 0), (.12, .85), (1, 0)], amod=1.4, depth=-5, blend=SOLID)
        ring(e, .4, 1, 5 * k, (.9, .35, 1), 1.8); e.part(DROP, (.067, 6, .033), .8, 0.11, (.95, .4, 1), ON, gain=4, tall=2, orient=4, spin=None, rate=None, emitter=cone(("r", 5, 11), 55), move=accel(12), rot=UP); return e
    return charge, mouth, beam, ground
# L - BLUE TORCH: a clear blue jet like a cutting torch, a row of white shock diamonds in it; it goes dark before the shot and breaks into glowing splinters that sink to the ground. [OWN]
def look_l():
    BL, DB, WH = (.12, .42, 1), (.01, .03, .16), (.86, .95, 1)
    def charge(i, L): e = Fx(i, L); dip = [(0, 0), (.3, .6), (.84, 1), (.88, 0), (1, 0)]; lamp(e, L, 14, 2.6, dip); cover(e, L, [(0, 1), (.84, 4.4), (1, 4.4)], DB, [(0, 0), (.3, .9), (1, 1)]); suck(e, L * .9, (.4, .75, 1), 5, 5, DROP, .15, g=5); e.card(L, 20029, [(0, .3), (.84, 1.8), (.9, .2), (1, .2)], BL, dip, gain=1.6); e.card(L, 20029, [(0, .1), (.84, .9), (.9, .1), (1, .1)], WH, dip, gain=2.8); return e
    def mouth(i, L): e = Fx(i, L); cover(e, L, 4.8, DB, FADE); flames(e, (max(.1, L - .4), 4, .033), .36, [(0, .9), (.6, 2.4), (1, 1.6)], ("r", 3, 8), emitter=sphere(.5, ("r", 3, 8), 90), rgb=BL, gain=3.4, tall=1.5); e.card(L, 20012, pulse(4.4, 6, L, .2), WH, FADE, gain=1.6); e.card(L, 20029, pulse(1.4, 1.8, L), WH, FADE, gain=1.6); e.card(.35, 20028, [(0, 60), (.3, 90), (1, 30)], BL, QUICK, gain=1.6, tall=.05); return e
    def beam(i, sec): e = Fx(i, .8, flying=True); solid(e, 30062, 2.0, sec, DB, .72); solid(e, 30061, 1.95, sec, (.30, .66, 1), 1, 2.0); band(e, 30061, 1.9, sec, BL, .8); band(e, 50034, .22, sec, WH, 2.2); head(e, sec, BL, 2.2, 1.8); along(e, 30067, 1, .9, [(0, .34), (1, .10)], [(0, WH), (.3, (.45, .78, 1)), (1, BL)], [(0, 1), (.7, .9), (1, 0)], sec, .6, ("r", .3, 1.6), 90, gain=3, move=accel(3.5)); return e
    def ground(i, big=False):
        e = Fx(i, 1.6); k = 1.3 if big else 1; e.part(20029, (.033, 1, .033), .8, 4.4 * k, DB, [(0, .9), (.4, .7), (1, 0)], orient=2, rot=FLAT, pos=(0, .07, 0), blend=SOLID, amod=2.5); flames(e, (.067, 4, .033), .46, [(0, 1.0), (.4, 2.6 * k), (1, 2.0 * k)], 0, emitter=cone(("r", 5, 11), 40), move=accel(2), rgb=BL, gain=3.4, tall=1.7)
        ring(e, .4, 1, 5.5 * k, (.4, .75, 1), 2.4); e.part(30067, (.067, 6, .033), 1.0, [(0, .34), (1, .1)], (.5, .8, 1), ON, gain=3, emitter=cone(("r", 5, 12), 55), move=accel(12), rot=UP); hit(e, .1, .1); return e
    return charge, mouth, beam, ground
LOOKS = dict(E=look_e, F=look_f, G=look_g, H=look_h, I=look_i, J=look_j, K=look_k, L=look_l)
def effects(letter, ids):
    c, m, b, g = LOOKS[letter](); return [c(ids["charge"], 2.1), m(ids["mouth"], 6.5), b(ids["beam"], .10), g(ids["ground"]), c(ids["charge_short"], 1.65), m(ids["mouth_short"], 1.3), g(ids["blast"], True), b(ids["lance"], .17)]
def lab_ids(letter): return W1.lab_ids(letter) if letter in W1.SETS else {s: 200000580 + 10 * LET.index(letter) + n for n, s in enumerate(SLOTS)}
def tests():
    """660-675: length of the picture on a trail, alpha and draw order. Used as the beam of the last shot"""
    L = []; t = lambda: (L.append(Effect(200000660 + len(L), .8, flying=True)), L[-1])[1]; WH1 = (1, 1, 1); VI = (.55, .10, .80); s = .17
    e = t(); band(e, 30050, 3, s, WH1, segs=18); e = t(); band(e, 30050, 3, s, WH1, segs=10); e = t(); band(e, 30050, 1.5, s, WH1); e = t(); band(e, 30050, 3, s, WH1, Unk10=1); e = t(); band(e, 30050, 3, s, WH1, Unk12=-2, Unk13=-2)
    for am, so in ((3, 0), (3, -10), (3, -30), (1, -10)): e = t(); solid(e, 30062, 2, s, VI, 1, amod=am, sort=so)
    e = t(); band(e, 30062, 2, s, VI, 1, 1, 6, amod=3); e = t(); band(e, 30062, 2, s, VI, 1, 1, 7, amod=3)
    e = t(); solid(e, 30059, 1.9, s, WH1, 1, 1.6, sort=-10); band(e, 50034, .34, s, (1, .93, .9), 4, sort=-12); e = t(); solid(e, 30059, 1.9, s, WH1, 1, 1.6, sort=-12); band(e, 50034, .34, s, (1, .93, .9), 4, sort=-10)
    e = t(); solid(e, 30051, 4, s, (1, .30, .04), .8, 1.5); e = t(); solid(e, 30058, 1.8, s, WH1, 1, 1.7); return L
if __name__ == "__main__":
    import fxr; H = Path(__file__).resolve().parents[1]; D = {k: f() for k, f in T.TEX.items()}; T.T.mkdir(parents=True, exist_ok=True); T.sheet(D); T.pack(D, pakuj.LAB)
    want = [a for a in sys.argv[1:] if a in LOOKS] or list(LOOKS); pakuj.pack([e for v in want for e in effects(v, lab_ids(v))] + tests(), pakuj.LAB, pakuj.LAB, H / "work/laser/lab2")
    for v in want: fxr.build_all(effects(v, SLOTS), H / "work/laser" / v)
    print("kept:", {v: len(list((H / "work/laser" / v).glob("*.ffx"))) for v in want})
