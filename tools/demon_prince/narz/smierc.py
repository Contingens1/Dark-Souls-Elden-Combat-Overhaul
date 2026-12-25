"""smierc.py DIR [SECONDS] - the player dies by a demon's own attack (his HP is held at 1 until a hit lands), then the state after the respawn is followed: both demons back, full bars, flags cleared."""
import subprocess, sys, time; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); from mem import *; import dsr_drive as d
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); sec = float(sys.argv[2]) if len(sys.argv) > 2 else 90; g = Game(); t0 = time.time(); log = lambda *a: print(f"{time.time() - t0:6.1f}", *a, flush=True)
FL = (11410801, *range(11410889, 11410897)); flags = lambda: [i for i, v in g.flag(*FL).items() if v]; st = lambda: {NAMES[t]: (g.hp(c), [round(v) for v in g.pos(c)[:3]]) for t, c in g.demons().items()}
log("before", flags(), st()); dead = False; n = 0; old = None; h = d.window()
while time.time() - t0 < sec:
    p = g.player(); hp = g.hp(p) if p else (None, None)
    if not dead:
        if hp[0] is not None and hp[0] > 1: g.set_hp(p, 1)
        if hp[0] == 0: dead = True; log("player dead", flags(), st()); d.shot(h, out / "smierc.jpg", 900)
    else:
        s = (hp, flags(), {k: v[0] for k, v in st().items()} if p else None)
        if str(s) != old: old = str(s); log(*s)
        if hp[0] and hp[0] > 1 and p and len(g.demons()) == 2 and (n := n + 1) > 20: log("respawned", g.pos(p)[:3], flags(), st()); d.shot(h, out / "powrot.jpg", 900); break
    time.sleep(.1 if not dead else .4)
