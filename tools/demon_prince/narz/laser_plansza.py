"""laser_plansza.py VIEWS NAME ... - lab: records the laser of each look (now, A, B, C, D) from fixed places. VIEWS = letters of
  s  side: the last shot 3015 seen from the side, mouth on one end, floor on the other (charge, flash, beam, impact in one run)
  i  impact: the same shot, close to the place where it meets the floor
  f  fight: the sweep 3014 seen by a player who stands 27 m in front, camera locked
  l  light tests 200000535-539 (NAME is ignored)
The looks are switched in the running game: Bullet rows (sfxId_Bullet) and the effect cues in the loaded TAE (effect ID followed by dummy 10). Frames obrazy/lw/<view>_<name>/<ms after the clip start>.jpg"""
import math, struct, sys, threading, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, podmien, laser_warianty as W, dsr_drive as d
O = Path(__file__).resolve().parents[1] / "obrazy/lw"; g = mem.Game(); b, p = lab.boss(g), g.player(); FX = lab.L.FX; say = lambda *a: print(*a, flush=True)
B, U, V = (353.0, -304.1, 127.0), (.8493, -.5295), (.5295, .8493)          # the demon, the way he looks, his side
at = lambda ahead, side: (B[0] + U[0] * ahead + V[0] * side, -304.0, B[2] + U[1] * ahead + V[1] * side); YB = math.atan2(-U[0], -U[1])
face = lambda q, t: math.atan2(q[0] - t[0], q[2] - t[2])                    # a character with yaw a looks along (-sin a, -cos a)
CUES = ("charge", "mouth", "charge_short", "mouth_short"); BUL = dict(beam=(502000, 502003), ground=(502001,), blast=(502004,)); now = dict(W.SLOTS)
def find():
    global tae, bul
    pats = {s: struct.pack("<2i", now[s], 10) for s in CUES}; tae = {s: [a for a in podmien.rows(g, v) if a % 4 == 0] for s, v in pats.items()}; bul = {s: [a for i in ids for a in podmien.find(g, i)] for s, ids in BUL.items()}; say("cues", {s: len(v) for s, v in tae.items()}, "bullet rows", {s: len(v) for s, v in bul.items()})
    assert all(tae.values()) and all(bul.values())
def use(name):
    ids = W.SLOTS if name == "now" else W.lab_ids(name)
    for s in CUES: [g.wr(a, struct.pack("<i", ids[s])) for a in tae[s]]
    for s in BUL: [g.wr(a + 4, struct.pack("<i", ids[s])) for a in bul[s]]
def camera(q, target):
    """the player at q, the camera straight behind him looking at the target: the demon is sent away first, so that Q resets the camera instead of locking on"""
    g.warp(b, *at(-40, 0), YB); y = face(q, target); g.warp(p, *q, y); time.sleep(.9)
    if g.locked(): d.main("tap Q 60;sleep 300")
    d.main("tap Q 60;sleep 900"); g.locked() and say("   still locked!"); g.warp(b, *B, YB); g.warp(p, *q, y); time.sleep(.7)
def shoot(flag, out, sec, fps=12):
    out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob("*.jpg")]; h = d.window(); g.set_hp(p, g.hp(p)[1]); g.set_flag(flag); t = time.time()
    while g.flag(flag)[flag] and time.time() - t < 3: time.sleep(.002)
    t0 = time.time(); n = 0; hp = g.hp(p)[0]; hits = []
    while (t := time.time() - t0) < sec:
        d.shot(h, out / f"{int(t * 1000):05d}.jpg", 1280); n += 1; c = g.hp(p)[0]
        if c < hp: hits.append((round(t, 2), c - hp)); g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
        hp = c; time.sleep(max(0, n / fps - (time.time() - t0)))
    say(f"   {out.name}: {n} frames" + (f", player hit {hits}" if hits else ""))
clip = lambda c: 11415900 + lab.L.ANIMS.index(c)
if __name__ == "__main__":
    views, names = sys.argv[1], sys.argv[2:]; d.main("focus")
    if "l" in views:
        camera(at(9, 15), at(3, 0))
        for i in range(535, 540): shoot(11415950 + FX.index(200000000 + i), O / f"l_{i}", 1.6, 4); time.sleep(2)
    if set(views) & set("sif"): find()
    if "s" in views:
        camera(at(7.5, 14), at(7.5, 0))
        for n in names: use(n); shoot(clip(3015), O / f"s_{n}", 5.4); time.sleep(1.2)
    if "i" in views:
        camera(at(15.5, 9), at(13.0, 0))
        for n in names: use(n); shoot(clip(3015), O / f"i_{n}", 5.4); time.sleep(1.2)
    if "f" in views:
        g.warp(b, *B, YB); g.warp(p, *at(27, 0), YB + math.pi); time.sleep(.8); g.locked() or d.main("tap Q 80;sleep 500"); say("locked", g.locked())
        for n in names: use(n); g.warp(p, *at(27, 0), YB + math.pi); time.sleep(.5); shoot(clip(3014), O / f"f_{n}", 11.5, 8); time.sleep(1.0)
    if set(views) & set("sif"): use("now")
