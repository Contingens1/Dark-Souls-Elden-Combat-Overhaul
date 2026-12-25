"""kolory.py - diagnostic build: paints groups of effects in false colours, so that a frame of the real fight names the effect that fills it.
Packs into the shipped folder; put the real ones back with "efekty.py ship" (and a restore of 505 / 506 from the copy this script leaves in work/)."""
import shutil, sys; from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent)); import efekty as E, pakuj, fxr
G = {"green: globs of 3026": ((0, 1, 0), (531, 532, 534)), "blue: gust 3025": ((0, 0, 1), (529,)), "cyan: orb volleys": ((0, 1, 1), (514, 515)),
     "magenta: landings, dives": ((1, 0, 1), (505, 506, 533)), "white: meteors": ((1, 1, 1), (522, 523))}
T = E.ALL | E.SWAP; TINT = None
def wrap(name, at):
    old = getattr(fxr.Effect, name)
    def new(self, *a, **k):
        a = list(a)
        if TINT and len(a) > at: a[at] = TINT
        return old(self, *a, **k)
    setattr(fxr.Effect, name, new)
for n, at in (("light", 2), ("card", 3), ("part", 4), ("trail", 4)): wrap(n, at)
if __name__ == "__main__":
    keep = pakuj.SHIP.parents[3] / "work/sfx_przed_kolorami.dcx"; keep.exists() or shutil.copy2(pakuj.SHIP, keep); out = []
    for label, (rgb, ids) in G.items():
        TINT = rgb; out += [T[200000000 + i](200000000 + i) for i in ids]; print(label, ids)
    pakuj.pack(out, pakuj.SHIP, pakuj.SHIP)
