"""efekty_warstwy.py [lab] - richer pictures for the effects of the Demon Prince that still are one smooth streak: claw trail (516), meteor (522), meteor impact (523), thrown glob (531). Only pictures; bullets and damage stay.
Lab IDs 200000670-679 (LAB_ID), standalone files work/efekty_warstwy/f<pack ID>_<1|2>.ffx. Layers after DS3 are marked [DS3 f650xxx], the rest is our addition; amounts and brightness by eye (GUESS)."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from efekty import *
import pakuj, laser_warstwy as L
BLACK = (.07, .05, .05); LONG = dict(flying=True); OPEN = [(0, 1), (1, 1)]
def fire(e, life, w, sec, rgb, gain, tex=30068, alpha=1, **k): e.trail(life, tex, w / 2, sec, rgb, alpha, gain=gain, blend=L.SOLID, amod=L.AM, sort=L.SORT, fade=(90, 10), **k)      # w = metres seen; mode 7 covers and keeps the colour (lab 12-25)
def hot(e, life, w, sec, rgb, gain, **k): e.trail(life, 50034, w / 2, sec, rgb, 1, gain=gain, sort=L.SORT - 3, fade=(90, 10), **k)
def soot(e, life, w, sec, **k): [e.trail(life, 50034, w / 2, sec, BLACK, 1, blend=2, amod=8, sort=L.SORT + 1, fade=(90, 10), **k) for _ in range(2)]
def tail(e, life, w, sec):
    """a torn, burning tail instead of a smooth one: [DS3 f650207] the tail of the meteor is a bundle of flame streaks with dark gaps"""
    soot(e, life, w * 1.3, sec * 1.2); fire(e, life, w * 1.4, sec, (1, .30, .04), 1.5); fire(e, life, w * .9, sec * .8, (1, .55, .12), 1.7, 30069); hot(e, life, w * .5, sec * .45, (1, .92, .62), 2.4)
def meteor1(i):                               # rock with a dark crust in a torn tail, black smoke, falling embers
    e = Effect(i, None, flying=True); e.light(None, 9, tuple(5 * c for c in LIT), [(0, .8), (1, .8)]); tail(e, None, 2.4, .60)
    e.card(None, 51005, 1.7, (1, .55, .2), OPEN, gain=1.5); e.card(None, 20029, 3.8, C0, OPEN, gain=.7)
    flames(e, (None, 2, .033), .6, [(0, 1.2), (.3, 1.9), (1, .7)], .4, emitter=sphere(.4, ("r", .4, 2), 90), gain=2.2, tall=1.2); smoke(e, (None, 1, .033), 1.6, [(0, .9), (1, 3.4)], .3, rgb=BLACK, alpha=[(0, 0), (.25, .7), (1, 0)], amod=2)
    embers(e, (None, 3, .033), 1.1, .12, ("r", .5, 3), emitter=sphere(.5, ("r", .5, 3), 90), move=accel(5)); return e
def meteor2(i):                               # a bundle of three thin burning streaks around a white-hot head, less smoke
    e = Effect(i, None, flying=True); e.light(None, 9, tuple(5 * c for c in LIT), [(0, .8), (1, .8)])
    for p, w, s in (((0, 0, 0), .9, .7), ((.55, .3, 0), .55, .5), ((-.5, .35, 0), .55, .45), ((.1, -.6, 0), .5, .55)): fire(e, None, w * 1.7, s, (1, .36, .06), 1.7, 30069, pos=p); hot(e, None, w * .6, s * .7, HOT, 2.4, pos=p)
    e.card(None, 20029, 1.5, (1, .9, .6), OPEN, gain=2.2); e.card(None, 20012, 5, HOT, OPEN, gain=1.8); e.card(None, 20029, 4.2, C0, OPEN, gain=.7); embers(e, (None, 4, .033), 1.0, .13, ("r", .5, 4), emitter=sphere(.6, ("r", .5, 4), 90), move=accel(4)); return e
def meteor3(i):                               # the player's "something in between": a readable stone (dark crust, glowing cracks) in the torn fire of 1, with two of the thin streaks of 2 and lighter smoke
    e = Effect(i, None, flying=True); e.light(None, 9, tuple(4 * c for c in LIT), [(0, .8), (1, .8)]); e.trail(None, 50034, 1.1, .5, BLACK, 1, blend=2, amod=4, sort=L.SORT + 1, fade=(90, 10)); fire(e, None, 2.7, .55, (1, .28, .04), 1.35)
    for p, w, s in (((.62, .38, 0), .40, .62), ((-.55, -.42, 0), .34, .50)): fire(e, None, w * 1.7, s, (1, .42, .08), 1.7, 30069, pos=p); hot(e, None, w * .55, s * .7, HOT, 2.2, pos=p)
    e.card(None, 20029, 3.6, C0, OPEN, gain=.8, depth=L.SORT - 3)
    for tex, size, blend, am, dp in ((20029, 1.9, 2, 6, -5), (30064, 1.7, L.SOLID, 3, -7)): e.part(tex, (None, 1, .1), .117, size, (.03, .012, .01) if blend == 2 else (1, 1, 1), OPEN, gain=1 if blend == 2 else 1.5, blend=blend, scale=1, spin=None, rate=None, attached=True, amod=am, depth=L.SORT + dp)   # a new picture of the stone every 0.1 s: one long-lived particle stayed on the ground for seconds after the blast
    flames(e, (None, 1, .033), .5, [(0, 1.0), (.3, 1.6), (1, .6)], .4, emitter=sphere(.5, ("r", .4, 2), 90), gain=2.0, tall=1.2); smoke(e, (None, 1, .05), 1.2, [(0, .7), (1, 2.6)], .3, rgb=(.14, .10, .09), alpha=[(0, 0), (.25, .5), (1, 0)], amod=1.6); embers(e, (None, 3, .033), 1.0, .12, ("r", .5, 3), emitter=sphere(.5, ("r", .5, 3), 90), move=accel(5)); return e
def meteor_hit3(i):                           # the crater and the ring of fire of 1, half of its smoke
    e = meteor_hit(i); e.life = 2.8; L.seam(e, 2.6, 4.0, 1.8); flames(e, (.067, 4, .033), .55, [(0, 1.0), (.4, 2.4), (1, 1.7)], 0, emitter=circle(1.9, ("r", 1, 2.4), 12, rim=1), move=accel(3), gain=2.3, tall=1.8); smoke(e, (.133, 1, .033), 2.2, [(0, 1.4), (1, 5)], ("r", 3, 6), rgb=(.30, .22, .18), alpha=[(0, 0), (.12, .45), (1, 0)], amod=1.4, emitter=cone(("r", 3, 6), 22), move=accel(1, -.5)); return e
def claws1(i, life=.75):                      # three separate cuts of fire (one per claw), dark smoke behind them, drops of fire falling
    e = Effect(i, life + 1.1); on = [(0, 0), (.12, 1), (.7, 1), (1, 0)]; e.light(life, 9, tuple(4 * c for c in LIT), on)
    for p, w in (((0, 0, 0), 1.0), ((.55, .25, .2), .75), ((-.55, -.2, -.2), .75)): soot(e, life, w * 1.2, .40, pos=p); fire(e, life, w * 1.3, .32, (1, .36, .06), 1.8, 30069, pos=p); hot(e, life, w * .34, .22, (1, .9, .6), 2.8, pos=p)
    flames(e, (life, 2, .033), .5, [(0, .8), (.4, 1.5), (1, .9)], .4, emitter=sphere(.7, ("r", .2, 1.2), 60), gain=2.2, tall=1.3); embers(e, (life, 4, .033), 1.0, .11, 0, emitter=sphere(.7, ("r", .6, 4), 60), move=accel(9)); return e
def meteor_hit1(i):                           # [DS3 f650209] flash, splash, stones as before; new: a ring of fire tongues, a molten crater, a black mushroom of smoke
    e = meteor_hit(i); e.life = 2.8; L.seam(e, 2.6, 4.2, 2.0); flames(e, (.067, 5, .033), .6, [(0, 1.0), (.4, 2.6), (1, 1.8)], 0, emitter=circle(2.6, ("r", 3, 6), 12, rim=1), move=accel(3), gain=2.4, tall=1.9); smoke(e, (.133, 3, .033), 2.4, [(0, 1.6), (1, 6)], ("r", 3, 7), rgb=BLACK, alpha=[(0, 0), (.12, .8), (1, 0)], amod=2, emitter=cone(("r", 3, 7), 22), move=accel(1, -.5)); return e
def glob1(i):
    e = glob(i); tail(e, None, 1.7, .55); return e
def orb_shot1(i): e = Effect(i, None, flying=True); e.light(None, 5, tuple(4 * c for c in LIT), [(0, .6), (1, .6)]); tail(e, None, 1.3, .40); e.card(None, 20029, 1.1, (1, .85, .5), OPEN, gain=2, depth=L.SORT - 3); e.card(None, 20029, 2.4, C0, OPEN, gain=.6); embers(e, (None, 2, .033), .7, .09, ("r", .5, 2.5), move=accel(4)); return e
class Tox(L.Fx):                              # poison with saturated smoke: same layers, the smoke cards in the covering mode
    def part(self, tex, *a, **k):
        if tex == 61630: k.update(blend=L.SOLID, amod=1.4); k["rgb" if "rgb" in k else "gain"] = k.get("rgb", 1.0)
        super().part(tex, *a, **k)
class Pale(Tox):                              # the same smoke plus one or two pale grey cards from the same emitter: a dull one that covers the red cave (pale smoke added to red would be pink), a light one on top of it
    a, n = .35, 1
    def part(self, tex, *q, **k):
        super().part(tex, *q, **k)
        if tex != 61630: return
        emit, life, size, _, alpha = q; s = [(t, v * .85) for t, v in size]; e2 = (emit[0], self.n, emit[2]); m = {x: k[x] for x in ("emitter", "move", "rot", "pos", "play", "rate", "delay") if x in k}; al = lambda f: [(t, v / .6 * f) for t, v in alpha]
        L.Fx.part(self, tex, e2, life, s, (.30, .32, .35), al(self.a * .8), blend=2, amod=2.2, depth=L.SORT - 1, **m); L.Fx.part(self, 20031, e2, life, s, (.60, .72, .76), al(self.a), gain=.9, blend=L.SOLID, amod=1.3, depth=L.SORT - 2, **m)
class Pale2(Pale): a, n = .62, 2
class PaleMid(Pale): a, n = .52, 1
def tox(f, cls=Tox, **col):
    """col: colours of the v8 poison replaced while it is built (TOX smoke young / TOX2 old, TG specks, MIST glow, HEART middle)"""
    def g(i):
        import efekty as E
        new = dict(Effect=cls, TOX=(.66, .20, .72), TOX2=(.26, .06, .34), **{}) | col; old = {k: getattr(E, k) for k in new}; [setattr(E, k, v) for k, v in new.items()]
        try: return f(i)
        finally: [setattr(E, k, v) for k, v in old.items()]
    return g
SOFTER = dict(TOX=(.60, .26, .68), TOX2=(.25, .10, .33), TG=(.93, .78, 1), MIST=(.80, .62, .86), HEART=(.95, .92, 1)); PALER = dict(TOX=(.54, .30, .62), TOX2=(.24, .13, .30), TG=(.88, .82, 1), MIST=(.74, .68, .84), HEART=(.92, .96, 1))     # GUESS by eye: the violet broken with something whiter, not pink
MIDDLE = dict(TOX=(.55, .29, .64), TOX2=(.24, .12, .31), TG=(.90, .80, 1), MIST=(.77, .65, .85), HEART=(.93, .94, 1))     # line and breath of version 2: over the red haze the softer violet still turned pink
TOXIC = ((200000508, tox_cloud), (200000509, tox_stream), (200000510, tox_burst), (200000511, tox_mouth), (200000519, tox_glob))
SET = {(200000522, 1): meteor1, (200000522, 2): meteor2, (200000516, 1): claws1, (200000523, 1): meteor_hit1, (200000531, 1): glob1, (200000514, 1): orb_shot1, **{(i, 1): tox(f) for i, f in ((200000508, tox_cloud), (200000509, tox_stream), (200000510, tox_burst), (200000511, tox_mouth), (200000519, tox_glob))}}
LAB_ID = {k: 200000680 + n for n, k in enumerate(SET)}
NEW = {(200000522, 3): meteor3, (200000523, 3): meteor_hit3, **{(i, 2): tox(f, *((Pale,) if i in (200000508, 200000519) else (PaleMid,)), **(SOFTER if i in (200000508, 200000519) else MIDDLE)) for i, f in TOXIC}, **{(i, 3): tox(f, Pale2, **PALER) for i, f in TOXIC}}; LAB_ID |= {k: 200000710 + n for n, k in enumerate(NEW)}; SET |= NEW   # second round, 12-25 afternoon: 1 and 2 are kept as they are
BEFORE = {i: 200000700 + n for n, i in enumerate((200000508, 200000509, 200000510, 200000511, 200000519, 200000505, 200000506, 200000516))}   # the effects these IDs had before the night of 12-24 (v7 set of Codex), for the comparison
def before(out):
    """the old effects under their own lab IDs: extracted from the v7 pack, ID changed in the XML"""
    import ntpath, subprocess, fxr, re; sys.path.insert(0, str(pakuj.R / "tools")); from sfbridge import load_soulsformats, read_binder; sf = load_soulsformats(); b = read_binder(sf.BND3, str(pakuj.BASE / "sfx" / pakuj.NAME)); F = {ntpath.basename(str(f.Name)).lower(): bytes(f.Bytes.ToArray()) for f in b.Files}; b.Dispose(); out.mkdir(parents=True, exist_ok=True); L2 = []
    for i, n in BEFORE.items():
        src = out / f"f{i:08d}.ffx"; src.write_bytes(F[src.name]); x = Path(str(src) + ".xml"); x.unlink(missing_ok=True); subprocess.run([fxr.WITCHY, "--passive", str(src)], capture_output=True); s = x.read_text(encoding="utf-8-sig"); k = s.count(str(i)); y = out / f"f{n:08d}.ffx.xml"; y.write_text(s.replace(str(i), str(n)), encoding="utf-8"); z = out / f"f{n:08d}.ffx"; z.unlink(missing_ok=True); subprocess.run([fxr.WITCHY, "--passive", str(y)], capture_output=True); assert z.is_file() and k >= 1, (i, k); L2.append((n, z))
    return L2
if __name__ == "__main__":
    import fxr; H = Path(__file__).resolve().parents[1]; O = H / "work/efekty_warstwy"; pakuj.pack([f(LAB_ID[k]) for k, f in SET.items()], pakuj.LAB, pakuj.LAB, O / "lab"); pakuj.pack_files(before(O / "przed"), pakuj.LAB)
    for (i, v), f in SET.items(): y = fxr.build_all([f(i)], O)[0]; y.replace(O / f"f{i}_{v}.ffx")
    print("kept", sorted(p.name for p in O.glob("*.ffx")))
