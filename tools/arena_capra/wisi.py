"""wisi.py NAME DIR : what the player can see inside the free space of the arena (over floor he can stand on, 0.35-7 m up): left-over walls, hanging leaves.
Needs the free floor of swoboda.py (cache/wolne_NAME.npz). Prints the connected parts that reach at least 0.35 m into that space, biggest first."""
import sys
from pathlib import Path
import numpy as np
from bryly import Piece
from scena import find, msb, to_local
from swoboda import OUT
MAP = "m10_01_00_00"


def main(name, base):
    z = np.load(OUT / "cache" / f"wolne_{name}.npz"); clear, b, c = z["clear"], z["box"], float(z["cell"]); found = []
    for p in msb(base).Parts.MapPieces:
        n = str(p.Name)
        if n[:2] != "m2": continue
        try: P = Piece(find(f"map/{MAP}/{n}A10.flver.dcx", base), p)
        except (FileNotFoundError, StopIteration, TypeError, AssertionError): continue   # pieces with several levels of detail are none of the arena
        for k in range(len(P.t)):
            if not len(P.t[k]): continue
            q = P.p[k][P.t[k]]; s = np.concatenate([q, q.mean(1, keepdims=True), (q + np.roll(q, 1, 1)) / 2], 1); i, j = ((s[..., 0] - b[0]) / c).astype(int), ((s[..., 2] - b[2]) / c).astype(int)
            ok = (i >= 0) & (j >= 0) & (i < clear.shape[0]) & (j < clear.shape[1]) & (s[..., 1] > .35) & (s[..., 1] < 7); far = np.where(ok, clear[i.clip(0, clear.shape[0] - 1), j.clip(0, clear.shape[1] - 1)], 0)
            hit = far.max(1) > .35
            for g in np.unique(P.c[k][hit]) if hit.any() else []:
                m = (P.c[k] == g) & hit; e = q[m]; a = np.linalg.norm(np.cross(e[:, 1] - e[:, 0], e[:, 2] - e[:, 0]), axis=1).sum() / 2; lo, hi = e.reshape(-1, 3).min(0), e.reshape(-1, 3).max(0); found.append((a, n, k, int(g), P.tex(k), far[m].max(), lo.round(1), hi.round(1)))
    for a, n, k, g, t, f, lo, hi in sorted(found, key=lambda x: -x[0]): print(f"{a:6.1f} m2 {n} mesh {k} part {g} {t} reaches {f:.1f} m in, u {lo[0]}..{hi[0]} h {lo[1]}..{hi[1]} w {lo[2]}..{hi[2]}")


if __name__ == "__main__": main(sys.argv[1], Path(sys.argv[2]))
