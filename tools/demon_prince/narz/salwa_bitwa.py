"""salwa_bitwa.py MODE SEC - the volleys of the hanging orbs in the shipped fight (run beside faza2.py): waits for 3013 of the Prince, then follows every comet as salwa_tor.py does (MODE = stand | run | roll<KEY><LEAD ms> | mash) and lists the losses of HP for 26 s:
the gust of 3025 before the volleys and the first meteors of 3012 after them, with the clip of the demon and its time, so the gaps between the attacks can be read. Appends to work/salwa/bitwy.json"""
import json, sys, time; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent)); import salwa_tor as S
g = S.g; mode, end = sys.argv[1], time.time() + float(sys.argv[2]); LOG = S.N / "work/salwa/bitwy.json"; blk = None; last = {}
while time.time() < end:
    for think, c in g.demons().items():
        a = g.anim(c); new = a == 3013 and last.get(think) != 3013; last[think] = a
        if not new: continue
        t0 = time.time(); q, w = g.pos(c), g.pos(g.player()); S.p = g.player(); S.say(f"3013 of {think} at {time.strftime('%H:%M:%S')}, demon {[round(x, 1) for x in q[:3]]}, player {[round(x, 1) for x in w[:3]]}"); time.sleep(3.2)
        try: blk = blk or S.pool(live=True)
        except SystemExit as e: S.say(e); continue
        r = S.run(mode, 0, blk, t0, c, 26.0); L = json.loads(LOG.read_text()) if LOG.exists() else []; L.append(r | dict(when=time.strftime("%d.%m %H:%M"))); LOG.write_text(json.dumps(L, default=float), encoding="utf-8")
        A = sorted(v["arrive"] for v in r["volleys"]); H = [h for h in r["hits"]]; S.say("comets arrive from", A[:1], "to", A[-1:], "| losses before", [h for h in H if A and h[0] < A[0] - .15], "| after", [h for h in H if A and h[0] > A[-1] + .3]); last[think] = g.anim(c)
    time.sleep(.01)
