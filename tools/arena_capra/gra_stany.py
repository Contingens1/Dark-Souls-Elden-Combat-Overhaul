"""gra_stany.py - what happens around the fight (game running, lock held): `smierc` = the player dies in the arena, comes back and walks through the fog again; `boss` = the boss dies: flag, souls, fog, way out on foot."""
import sys, time
import numpy as np
from gra_test import T, loc, d, sample


def wait(f, s, step=.2):
    t = time.time()
    while time.time() - t < s:
        try:
            if f(): return round(time.time() - t, 1)
        except Exception: pass
        time.sleep(step)


def through(g, w0, dw, stop, secs=8):
    """Press forward along w; returns where the player ends up (walks, no warp)."""
    g.go(.1, w0, 0, dw); g.aim(0, dw, 8); d.key("W", False); t = time.time()
    while time.time() - t < secs and (loc(g.pos(g.player()))[2] - stop) * dw < 0: time.sleep(.05)
    d.key("W", True); return loc(g.pos(g.player())).round(2)


def smierc(g):
    p = g.player(); print("in the arena", loc(g.pos(p)).round(1), "fight flag", g.flag(11015373)); g.set_hp(p, 1); print("dead after", wait(lambda: g.hp(g.player())[0] <= 0, 25)); time.sleep(3)
    print("back after", wait(lambda: g.hp(g.player())[0] > 0 and g.pos(g.player()), 40)); time.sleep(4); print("player", loc(g.pos(g.player())).round(1), "flags", g.flag(11010902, 11015373))


def boss(g):
    C = dict(g.cast()); print("cast", {n: (loc(g.pos(c)).round(1), g.hp(c)) for n, c in C.items()}); print("fog before, walking out:", through(g, 2, -1, -2.5, 4)); g.go(5, 8); g.set_hp(C["boss"], 1); g.set_hp(g.player(), g.hp(g.player())[1])
    p = g.player(); t = time.time()
    while time.time() - t < 30 and not g.flag(11010902)[11010902]: g.set_hp(p, g.hp(p)[1]); g.set_hp(C["boss"], 0); time.sleep(.2)   # HP 0 written by hand; the script must see a dead boss
    print("boss HP", g.hp(C["boss"]), "flag 11010902 after", round(time.time() - t, 1), g.flag(11010902)); time.sleep(8); print("cast now", [(n, g.hp(c)) for n, c in g.cast()]); d.shot(d.window(), "work/analizy/arena_capra/obrazy/po_boss_martwy.jpg", 1280); print("walking out:", through(g, 2, -1, -4, 5)); print("walking in:", through(g, -4, 1, 3, 5))


if __name__ == "__main__": globals()[sys.argv[1]](T())
