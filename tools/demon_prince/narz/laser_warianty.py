"""laser_warianty.py [lab] - four stronger looks of the Demon Prince laser, for the player to choose from. Only pictures: bullets, damage and timing stay.
A set = the eight laser effects of the pack (SLOTS); variant V has the IDs 200000540 + 10 * V + slot, so all of them fit into one lab pack and laser_plansza.py switches them in the running game.
"lab" packs everything into the lab overlay; each variant is also kept as its own files: work/laser/<letter>/f<pack ID>.ffx (ready to be built in under the shipped IDs).
Rule: the solid core is 1.5 m wide = the damage; around it only soft glow, thin sparks. Flames on the ground are gone when the damage is (0.25-0.30 s, fading out by 0.5 s); what stays longer is a dark red
cooling spot, embers and smoke. [DS3] = layer taken from f650201-204 with its sizes and times, [OWN] = our addition, amounts by eye (GUESS)."""
import shutil, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from efekty import *
import pakuj
SLOTS = dict(charge=200000500, mouth=200000501, beam=200000502, ground=200000503, charge_short=200000527, mouth_short=200000528, blast=200000530, lance=200000535)   # lance = NEW: the last shot gets its own beam (bullet 502003 has used the one of the sweep)
COOL = [(0, (1, .85, .55)), (.15, (1, .55, .20)), (.45, (1, .30, .08)), (1, (.55, .08, .02))]   # white-hot rock cooling down
FADE = [(0, 1), (.93, 1), (1, 0)]; SWELL = [(0, 0), (.25, .5), (.96, 1), (1, 0)]
def disc(e, life, size, rgb, alpha, gain, tex=20029, y=.07, scale=1): e.part(tex, (.033, 1, .033), life, size, rgb, alpha, gain=gain, orient=2, rot=FLAT, pos=(0, y, 0), scale=scale)

# ---------- pieces ----------
ends = lambda sec: (10, 10) if sec > .12 else (95, 85)   # TrailFadeIn / Out, tested in the lab. 10 / 10 = soft end at full brightness, but a short shot (the sweep close to the demon, 5-8 m) is then NOT DRAWN AT ALL
#                                            while it hurts: only for the long last shot. 95 / 85 = always drawn, with a straight end: the ball on the head covers it
def lamp(e, life, radius, power, alpha=None, pos=(0, 0, 0)): e.light(life, radius, tuple(power * c for c in LIT), alpha or FADE, pos=pos)   # DS3 colour; measured in the lab: power 1 (DS3, every vanilla light) cannot be seen in this red cave, 8 lights the floor and the demon like DS3
def core(e, sec=.10, hot=1.0):             # the solid part: 1.5 m, saturated to its edge (the shipped one fades out at about 1 m); a soft ball rides on the head and rests at the hit, so that the beam has no square end
    for w, rgb, g in ((1.7, C0, 1.5), (1.15, (1, .66, .24), 2.2), (.65, (1, .92, .62), 3.4 * hot)): e.trail(.75, 50034, w, sec, rgb, 1, gain=g, fade=ends(sec))
    t = .10 + 1.8 * sec; on = [(0, 1), (.85, .9), (1, 0)]; q = .7 if sec > .12 else 1.0; e.card(t, 20029, [(0, 2.6), (1, 3.4)], C0, on, gain=1.3 * q); e.card(t, 20029, [(0, 1.8), (1, 1.9)], (1, .9, .6), on, gain=2.4 * q)   # it must outlive the trail (0.05 s of flight + sec); q: several of them lie on each other at the hit
def halo(e, sec, *L):
    for w, g in L: e.trail(.75, 20007, w, sec, C1, 1, gain=1.4 * g, fade=ends(sec))   # a soft disc: the glow has no straight end
def fibres(e, sec=.10, w=3.0, g=1.1): e.trail(.75, 33, w, sec, HOT, 1, gain=g, fade=ends(sec))              # [DS3] f650202 #08: glowing streaks along the beam (texture 33: a band of wisps)
def hit(e, k=1.0, q=1.0): e.card(.3, 20029, [(0, 4.2 * k), (1, 5.5 * k)], C0, [(0, 1), (1, 0)], gain=1.1 * q, pos=(0, .3, 0)); e.card(.2, 20029, [(0, 2.4 * k), (1, 2.0 * k)], (1, .9, .6), [(0, 1), (.5, .9), (1, 0)], gain=2.2 * q, pos=(0, .3, 0))   # at full strength in its first frame
def flash(e, size=10, g=1.8):                                                                              # [DS3] f650202 #09-#10: 0.3 s, ball 10 m, flare 75-100 m
    e.card(.35, 51005, [(0, size * .15), (.3, size), (1, size * .2)], C0, [(0, 1), (.5, .9), (1, 0)], gain=g); e.card(.35, 20029, [(0, 1), (.3, size * .55), (1, 1)], HOT, [(0, 1), (1, 0)], gain=2.4)
    e.card(.4, 20028, [(0, 75), (.3, 100), (1, 38)], C0, [(0, 1), (.4, 1), (1, 0)], gain=2.6, tall=.05)
def source(e, life, k=1.0, g=1.0):                                                                         # [DS3] f650202 #11-#12: the burning point and its long flare
    e.card(life, 20028, [(t, 44 * v) for t, v in pulse(.8, 1, life, .2)], C0, FADE, gain=1.8 * g, tall=.03); e.card(life, 20012, [(t, k * v) for t, v in pulse(4.4, 5.6, life, .2)], HOT, FADE, gain=3.2 * g)
    e.card(life, 20029, [(t, k * v) for t, v in pulse(2.4, 3.0, life, .134)], HOT, FADE, gain=2.4 * g)
def spit(e, life):                                                                                         # [DS3] f650202 #13-#14: fire and smoke around the mouth
    flames(e, (life - .4, 2, .05), .4, [(0, .8), (1, 2.4)], ("r", 4, 9), emitter=cone(("r", 4, 9), 40), rot=(0, 0, 0), gain=2.2); smoke(e, (life - .5, 1, .1), 1.1, [(0, .6), (1, 3)], 1.3, alpha=[(0, 0), (.2, .4), (1, 0)])
def inhale(e, life, r=4.0, n=4):                                                                           # [DS3] f650201 #05-#06: sparks drawn into the mouth (gain 18.8 there)
    e.part(20016, (life - .4, n, .033), .55, .17, HOT, [(0, 0), (.3, 1), (1, 1)], gain=5, tall=3.6, orient=4, spin=None, rate=None, emitter=sphere(r, -r * 1.8, 0), attached=True)
    e.part(20033, (life - .5, 1, .1), .9, [(0, 1), (1, .05)], (1, .55, .24), [(0, 0), (.4, 1), (1, 1)], gain=9, attached=True, scale=("r", 4, 6.5))
def spark_rain(e, n, v=(6, 13), size=.13, g=9): embers(e, (.067, n, .033), 1.1, size, ("r", *v), emitter=cone(("r", *v), 55), move=accel(g), gain=5.5)
def rocks(e, n, size=.28, v=(5, 10)): stones(e, (.067, n, .033), 1.3, size, ("r", *v))
def burst(e, h=2.6, g=1.1, n=1, life=.45):                                                                 # [DS3] f650204 #07-#08: the row of fire balls behind the beam; DS3 1.5 s (it hurts that long there), here 0.45 s
    e.part(20021, (.033, n, .033), life, [(0, h * .45), (.35, h * .95), (1, h)], (1, .86, .66), [(0, 1), (.35, .9), (1, 0)], gain=g, tall=1.15, emitter=cone(("r", 1, 2.5), 25), move=accel(0), rot=UP, pos=(0, h * .35, 0), play=(4, 40), scale=("r", .8, 1.2), spin=("r", -.4, .4))
def seam(e, life=2.2, w=2.4, g=1.6):                                                                       # [OWN] molten spot that cools: white, orange, dark red
    disc(e, life, [(0, w * .8), (.1, w), (1, w * .9)], COOL, [(0, 1), (.4, .7), (1, 0)], g); disc(e, life, [(0, w * .9), (1, w * 1.15)], COOL, [(0, 1), (.5, .8), (1, 0)], g * 1.3, tex=20043, y=.09, scale=("r", .8, 1.2))

# ---------- the four looks ----------
def set_a():                               # A: DS3 as it is: light on everything, flash and long flare, streaks, a row of fire balls in the wake
    def charge(i, L): e = Effect(i, L); lamp(e, L, 14, 3, SWELL); e.card(L, 20029, pulse(3.4, 4.4, L), C0, SWELL, gain=1.1); e.card(L, 20029, pulse(1.1, 1.5, L), HOT, SWELL, gain=2.4); e.card(L, 20028, [(t, s * 25) for t, s in pulse(.75, 1, L)], C0, SWELL, gain=1.8, tall=.05); inhale(e, L); return e
    def mouth(i, L): e = Effect(i, L); lamp(e, L, 26, 2.8); flash(e); source(e, L); e.card(L, 20007, pulse(6.5, 7.5, L, .3), C1, FADE, gain=.42); spit(e, L); return e
    def beam(i, sec): e = Effect(i, .8, flying=True); core(e, sec); halo(e, sec, (3.8, .5)); fibres(e, sec); return e
    def ground(i, big=False):
        e = Effect(i, 1.6); lamp(e, .3, 13, 1.8 if big else 1.0, [(0, 1), (.4, .9), (1, 0)], pos=(0, 1.5, 0)); hit(e, 1, .55 if big else .4); burst(e, 2.4 if big else 2.1); spark_rain(e, 3); rocks(e, 1)
        smoke(e, (.067, 1, .033), 1.5, [(0, .9), (1, 3)], ("r", 1, 2.5), alpha=[(0, 0), (.15, .4), (1, 0)]); return e
    return charge, mouth, beam, ground
def set_b():                               # B: a small sun: wide soft glow around the beam and the mouth, blinding white; hardly any fire
    def charge(i, L): e = Effect(i, L); lamp(e, L, 22, 4.5, [(0, 0), (.3, .2), (.96, 1), (1, 0)]); e.card(L, 20007, [(0, 1), (1, 10)], C1, SWELL, gain=.6); e.card(L, 20029, [(0, .4), (.5, 2.2), (.96, 5), (1, 1)], C0, SWELL, gain=1.8); e.card(L, 20029, [(0, .2), (.5, 1), (.96, 2.4), (1, .4)], (1, .92, .7), SWELL, gain=3); e.card(L, 20012, [(0, 1), (1, 9)], HOT, [(0, 0), (.3, .35), (1, 1)], gain=3); return e
    def mouth(i, L): e = Effect(i, L); lamp(e, L, 34, 3.8); flash(e, 14, 1.6); source(e, L, 1.6); e.card(L, 20007, pulse(17, 19, L, .3), C1, FADE, gain=.42); e.card(L, 20007, pulse(9, 10, L, .2), C0, FADE, gain=.6); return e
    def beam(i, sec): e = Effect(i, .8, flying=True); core(e, sec, 1.5); halo(e, sec, (3.2, .8), (6.0, .45), (11.0, .24)); return e
    def ground(i, big=False):
        e = Effect(i, 1.4); q = .5 if big else .32; lamp(e, .3, 18, 2.4 if big else 1.3, [(0, 1), (.4, .9), (1, 0)], pos=(0, 2, 0)); hit(e, 1.25, q); e.card(.4, 20007, [(0, 8), (1, 11)], C1, [(0, 1), (1, 0)], gain=.5 * q, pos=(0, 1, 0)); e.card(.3, 20012, [(0, 9), (1, 5)], HOT, [(0, 1), (1, 0)], gain=2 * q, pos=(0, .5, 0)); spark_rain(e, 2); return e
    return charge, mouth, beam, ground
def set_c():                               # C: the ground breaks: fire shoots up, stones and sparks fly, glowing rock and dark smoke stay
    def charge(i, L): e = Effect(i, L); lamp(e, L, 14, 3, SWELL); e.card(L, 20029, pulse(2.6, 3.4, L), C0, SWELL, gain=1.2); e.card(L, 20029, pulse(1.0, 1.4, L), HOT, SWELL, gain=2.4); flames(e, (L - .5, 2, .05), .5, [(0, 1.8), (1, .4)], -5, emitter=sphere(2.6, -5, 0), move=accel(0), gain=2, attached=True); inhale(e, L, 5, 5); smoke(e, (L - .5, 1, .1), 1.0, [(0, .8), (1, 2.6)], 1.2, alpha=[(0, 0), (.3, .4), (1, 0)]); return e
    def mouth(i, L): e = Effect(i, L); lamp(e, L, 20, 3); flash(e, 8, 1.6); source(e, L); spit(e, L); embers(e, (L - .4, 3, .05), .8, .12, ("r", 5, 12), emitter=cone(("r", 5, 12), 35), rot=(0, 0, 0), move=accel(5), gain=5.5); return e
    def beam(i, sec): e = Effect(i, .8, flying=True); core(e, sec); halo(e, sec, (3.2, .5)); e.part(20016, (None, 2, .017), .5, .13, HOT, [(0, 1), (.6, 1), (1, 0)], gain=5, tall=2.4, orient=4, spin=None, rate=None, emitter=sphere(.6, ("r", 1, 4), 60), move=accel(6)); return e
    def ground(i, big=False):
        e = Effect(i, 2.6); lamp(e, .35, 15, 2.2 if big else 1.2, [(0, 1), (.4, .9), (1, 0)], pos=(0, 1.5, 0)); hit(e, .9, .5 if big else .35); flames(e, (.067, 2, .033), .46, [(0, 1.3), (.4, 2.8), (1, 2.4)], 0, emitter=cone(("r", 7, 12), 16), move=accel(4), gain=2.8, tall=1.8); burst(e, 3.2 if big else 2.8, 1.1)
        seam(e, 2.6, 3.2 if big else 2.6, 1.8 if big else 2.4); spark_rain(e, 6, (8, 17), .15); rocks(e, 4, .5, (7, 13)); smoke(e, (.067, 1, .033), 2.4, [(0, 1.0), (1, 4.2)], ("r", 1.5, 3.5), alpha=[(0, 0), (.15, .6), (1, 0)]); return e
    return charge, mouth, beam, ground
def set_d():                               # D: everything: the sun of B, the ground of C, plus rings drawn into the mouth and running off the beam
    b, c = set_b(), set_c()
    def charge(i, L):
        e = b[0](i, L); inhale(e, L, 5.5, 5); e.card(L, 20028, [(t, s * 30) for t, s in pulse(.75, 1, L)], C0, SWELL, gain=1.8, tall=.045); e.part(20004, (L - .4, 1, .28), .4, [(0, 7), (1, .4)], C0, [(0, 0), (.5, 1), (1, 1)], gain=1.6, scale=1, attached=True); return e
    def mouth(i, L): e = b[1](i, L); spit(e, L); return e
    def beam(i, sec): e = Effect(i, .8, flying=True); core(e, sec, 1.5); halo(e, sec, (3.4, .75), (7.0, .35)); fibres(e, sec, 3.4, 1.2); e.part(20004, (None, 1, .033), .28, [(0, 1.6), (1, 4.4)], C0, [(0, .8), (1, 0)], gain=1.3, orient=2, scale=1); return e
    def ground(i, big=False): e = c[3](i, big); q = .5 if big else .3; e.card(.4, 20007, [(0, 7), (1, 10)], C1, [(0, 1), (1, 0)], gain=.45 * q, pos=(0, 1, 0)); e.card(.3, 20012, [(0, 8), (1, 4)], HOT, [(0, 1), (1, 0)], gain=1.6 * q, pos=(0, .5, 0)); return e
    return charge, mouth, beam, ground
SETS = dict(A=set_a, B=set_b, C=set_c, D=set_d)
def effects(letter, ids):
    """the eight effects of one variant under the given IDs (dict slot -> ID)"""
    charge, mouth, beam, ground = SETS[letter]()
    return [charge(ids["charge"], 2.1), mouth(ids["mouth"], 6.5), beam(ids["beam"], .10), ground(ids["ground"]), charge(ids["charge_short"], 1.65), mouth(ids["mouth_short"], 1.3), ground(ids["blast"], True), beam(ids["lance"], .17)]   # the last shot fires every 0.10 s only: with 0.10 s the trail had holes
def lab_ids(letter): v = "ABCD".index(letter); return {s: 200000540 + 10 * v + n for n, s in enumerate(SLOTS)}
def fade_tests():                          # what do TrailFadeIn / TrailFadeOut do? One plain band each, used as the last shot
    T = []
    for n, fade in enumerate(((10, 90), (50, 50), (10, 10), (90, 90))): e = Effect(200000536 + n, .8, flying=True); e.trail(.75, 50034, 1.7, .17, C0, 1, gain=2, fade=fade); T.append(e)
    return T
if __name__ == "__main__":
    H = Path(__file__).resolve().parents[1]; L = [e for v in SETS for e in effects(v, lab_ids(v))] + fade_tests(); pakuj.pack(L, pakuj.LAB, pakuj.LAB, H / "work/laser/lab")
    import fxr
    for v in SETS: fxr.build_all(effects(v, SLOTS), H / "work/laser" / v)
    print("kept:", {v: len(list((H / "work/laser" / v).glob("*.ffx"))) for v in SETS})
