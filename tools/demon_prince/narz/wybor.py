"""wybor.py [laser=E|D|H|I|J|0] [meteor=0|1|2|3] [pazury=0|1] [trucizna=0|1|2|3] [do=ship|FILE] - puts the chosen version of an effect under the IDs of the pack; the way back to every earlier version.
0 = as it was before the player's choice of 2026-12-25. Without arguments it prints what the pack has now. do = CommonEffects file to change (default: the Demon Prince pack; any binder will do, e.g. the one of the combined pack).
Only pictures: 20 effects and the textures they use, no parameters, no animation. (The last laser shot has its own beam 200000535 since 12-25: Bullet row 502003.)
  laser     E dragon fire (chosen)   D white tube with a glow (his second choice)   H blood lightning   I pulses   J liquid lava
  meteor    3 stone in torn fire with two streaks (chosen: "something in between")   1 stone and black smoke   2 bundle of streaks ("keep it")
  pazury    1 three cuts (chosen)    trucizna  1 stronger violet ("keep it")   2 violet broken a little   3 broken more, more smoke"""
import json, sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
H = Path(__file__).resolve().parents[1]; STATE = H / "work/wybor.json"; CHOICE = dict(laser="E", meteor="3", pazury="1", trucizna="2")
def build(what, v):
    import efekty as E, laser_warianty as W1, laser_warstwy as LW, efekty_warstwy as EW
    if what == "laser": return LW.effects(v, W1.SLOTS) if v in LW.LOOKS else W1.effects("D", W1.SLOTS) if v == "D" else [E.ALL[i](i) for i in (200000500, 200000501, 200000502, 200000503, 200000527, 200000528, 200000530)] + [E.laser_beam(200000535)]
    ids = dict(meteor=(200000522, 200000523), pazury=(200000516,), trucizna=(200000508, 200000509, 200000510, 200000511, 200000519))[what]; return [EW.SET.get((i, int(v)), (E.ALL | E.SWAP)[i])(i) for i in ids]
def put(choice, dst):
    import pakuj, tekstury_wlasne as T
    L = [e for w, v in choice.items() for e in build(w, v)]; tex = sorted({t for e in L for t in e.tex if t in T.TEX}); T.pack({t: T.TEX[t]() for t in tex}, dst) if tex else None; pakuj.pack(L, dst, dst, H / "work/wybor_ffx"); print("own textures", tex)
if __name__ == "__main__":
    a = dict(x.split("=", 1) for x in sys.argv[1:]); dst = a.pop("do", "ship"); now = json.loads(STATE.read_text()) if STATE.exists() else dict.fromkeys(CHOICE, "0"); assert set(a) <= set(CHOICE), a
    if not a: print(now); sys.exit()
    import pakuj; put(a, pakuj.SHIP if dst == "ship" else Path(dst).resolve())
    if dst == "ship": STATE.write_text(json.dumps(now | a)); print("pack:", now | a)
