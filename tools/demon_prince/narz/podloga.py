"""podloga.py - floor height map of the Demon Prince arena (first surface below Y -295) from the game's own map collision, and single points given as X,Z arguments."""
import io, sys, contextlib; from pathlib import Path; import numpy as np
A = sys.argv[1:]; sys.argv = sys.argv[:1]
with contextlib.redirect_stdout(io.StringIO()): sys.path.insert(0, str(Path(__file__).parent)); from strop import T3
T = np.concatenate(T3); a, b, c = T[:, 0], T[:, 1], T[:, 2]
def floor(x, z, top=-295.0, low=-330.0):
    d = (b[:, 2] - c[:, 2]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 2] - c[:, 2]); d = np.where(np.abs(d) < 1e-9, np.nan, d)
    u = ((b[:, 2] - c[:, 2]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (z - c[:, 2])) / d; v = ((c[:, 2] - a[:, 2]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (z - c[:, 2])) / d
    y = (u * a[:, 1] + v * b[:, 1] + (1 - u - v) * c[:, 1])[(u >= 0) & (v >= 0) & (u + v <= 1)]; y = y[(y < top) & (y > low)]; return float(y.max()) if len(y) else None
if __name__ == "__main__":
    if A: [print(q, floor(*map(float, q.split(",")))) for q in A]
    else:
        X = range(310, 450, 8); print("      " + "".join(f"{x:6d}" for x in X))
        for z in range(60, 190, 8): print(f"{z:5d} " + "".join("     -" if (f := floor(x, z)) is None else f"{f:6.0f}" for x in X))
