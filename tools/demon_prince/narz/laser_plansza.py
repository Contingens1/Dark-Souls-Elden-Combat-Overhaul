"""laser_plansza.py VIEWS NAME ... - lab: records the laser of each look (now, A, B, C, D) from fixed places. VIEWS = letters of
  s  side: the last shot 3015 seen from the side, mouth on one end, floor on the other (charge, flash, beam, impact in one run)
  i  impact: the same shot, close to the place where it meets the floor
  f  fight: the sweep 3014 seen by a player who stands 27 m in front, camera locked
  t  trail tests 200000536-539 as the beam of the last shot (NAME is ignored)
  r  the fast end of the sweep with 20 / 30 / 60 shots per second (Bullet shootInterval, only in the memory of the running game), last NAME
  h  hits taken by a standing player during the whole sweep, same three rates, look "now"
The looks are switched in the running game: Bullet rows (sfxId_Bullet) and the effect cues in the loaded TAE (effect ID followed by dummy 10). Frames obrazy/lw/<view>_<name>/<ms after the clip start>.jpg"""
import math, struct, sys, threading, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import mem, lab, podmien, laser_warianty as W, dsr_drive as d; from PIL import ImageGrab
O = Path(__file__).resolve().parents[1] / "obrazy/lw"; g = mem.Game(); b, p = lab.boss(g), g.player(); FX = lab.L.FX; say = lambda *a: print(*a, flush=True)
B, U, V = (353.0, -304.1, 127.0), (.8493, -.5295), (.5295, .8493)          # the demon, the way he looks, his side
at = lambda ahead, side: (B[0] + U[0] * ahead + V[0] * side, -304.0, B[2] + U[1] * ahead + V[1] * side); YB = math.atan2(-U[0], -U[1])
face = lambda q, t: math.atan2(q[0] - t[0], q[2] - t[2])                    # a character with yaw a looks along (-sin a, -cos a)
CUES = ("charge", "mouth", "charge_short", "mouth_short"); BUL = dict(beam=(502000,), lance=(502003,), ground=(502001,), blast=(502004,)); now = {**W.SLOTS, "lance": W.SLOTS["beam"]}
def find():
    global tae, bul
    pats = {s: struct.pack("<2i", now[s], 10) for s in CUES}; rows = {s: podmien.packed(ids[0]) for s, ids in BUL.items()}; hit = podmien.rows_many(g, {**pats, **{"b_" + s: t for s, (h, t) in rows.items()}}); tae = {s: [a for a in hit[s] if a % 4 == 0] for s in pats}
    bul = {s: [a - 16 for a in hit["b_" + s] if (q := g.rd(a - 16, 16)) and q[:4] == h[:4] and q[8:] == h[8:]] for s, (h, t) in rows.items()}; say("cues", {s: len(v) for s, v in tae.items()}, "bullet rows", {s: len(v) for s, v in bul.items()})
    assert all(tae.values()) and all(bul.values())
def use(name):
    ids = now if name == "now" else W.lab_ids(name)
    for s in CUES: [g.wr(a, struct.pack("<i", ids[s])) for a in tae[s]]
    for s in BUL: [g.wr(a + 4, struct.pack("<i", ids[s])) for a in bul[s]]
def camera(q, target):
    """the player at q, the camera straight behind him looking at the target: the demon is sent away first, so that Q resets the camera instead of locking on"""
    g.warp(b, *at(-40, 0), YB); y = face(q, target); g.warp(p, *q, y); time.sleep(.9)
    if g.locked(): d.main("tap Q 60;sleep 300")
    d.main("tap Q 60;sleep 900"); g.locked() and say("   still locked!"); g.warp(b, *B, YB); g.warp(p, *q, y); time.sleep(.7)
def shot(h, path):                          # the client area without the black edge at the right and the bottom
    im = ImageGrab.grab(d.rect(h), all_screens=True); im = im.crop((0, 0, int(im.width * .944), int(im.height * .892))); im.resize((1280, im.height * 1280 // im.width)).convert("RGB").save(path, quality=88)
def rate(s): [g.wr(a + 24, struct.pack("<f", s)) for a in bul["beam"]]
def shoot(flag, out, sec, fps=12):
    out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob("*.jpg")]; h = d.window(); g.set_hp(p, g.hp(p)[1]); g.set_flag(flag); t = time.time()
    while g.flag(flag)[flag] and time.time() - t < 3: time.sleep(.002)
    t0 = time.time(); n = 0; hp = g.hp(p)[0]; hits = []
    while (t := time.time() - t0) < sec:
        shot(h, out / f"{int(t * 1000):05d}.jpg"); n += 1; c = g.hp(p)[0]
        if c < hp: hits.append((round(t, 2), c - hp)); g.set_hp(p, g.hp(p)[1]); c = g.hp(p)[0]
        hp = c; time.sleep(max(0, n / fps - (time.time() - t0)))
    say(f"   {out.name}: {n} frames" + (f", player hit {hits}" if hits else ""))
clip = lambda c: 11415900 + lab.L.ANIMS.index(c)
if __name__ == "__main__":
    views, names = sys.argv[1], sys.argv[2:]; d.main("focus")
    find()
    if "s" in views:
        camera(at(10.5, 13), at(10.5, 0))
        for n in names: use(n); shoot(clip(3015), O / f"s_{n}", 5.4); time.sleep(1.2)
    if "i" in views:
        camera(at(17.0, 7.5), at(17.0, 0))
        for n in names: use(n); shoot(clip(3015), O / f"i_{n}", 5.4); time.sleep(1.2)
    if "t" in views:
        camera(at(17.0, 7.5), at(17.0, 0))
        for i in range(536, 540): use("now"); [g.wr(a + 4, struct.pack("<i", 200000000 + i)) for a in bul["lance"]]; shoot(clip(3015), O / f"t_{i}", 3.6, 14); time.sleep(2)
    if "f" in views:
        camera(at(26, 5), at(0, 5))
        for n in names: use(n); shoot(clip(3014), O / f"f_{n}", 11.5, 8); time.sleep(1.0)
    if "r" in views:
        camera(at(26, 5), at(0, 5)); use(names[-1])
        for k, s in ((20, .05), (30, .0333), (60, .0166)): rate(s); shoot(clip(3014), O / f"r_{k}", 11.5, 12); time.sleep(1.0)
        rate(.05)
    if "h" in views:
        use("now"); g.warp(b, *B, YB)
        for k, s in ((20, .05), (60, .0166), (20, .05), (60, .0166)): rate(s); g.warp(p, *at(17, 0), YB + math.pi); time.sleep(.8); say(k, "shots per second, player 17 m ahead"); shoot(clip(3014), O / f"h_{k}", 11.5, 3); time.sleep(1.5)
        rate(.05)
    use("now")
