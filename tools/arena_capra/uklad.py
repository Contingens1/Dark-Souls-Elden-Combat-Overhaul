"""uklad.py - the layout of the new Capra Demon arena, one place for all numbers (arena axes of scena.py: u across, h up, w depth behind the fog door; metres).

The houses on the right (three blocks, u 2.2-10.4) step back by SHIFT; behind them the ground and the north wall of the original map already exist. The stairs with their landing on the left stay as they were."""
SHIFT = 8.0                 # how far the right-hand houses move back
E1_K = .5                   # the house next to the fog keeps its front, its depth is halved: behind it the plateau ends (u 14 at the south edge)
E1_U0 = 3.1                 # front of that house in the original
FLOOR = -.02                # height of the original ground mesh
# walls of the collision, broken lines with their height; they follow the visible fronts. The stairs with their side wall, the landing and the wall behind them keep the stock collision.
WALLS = [([(-1.05, .05), (-1.95, .05), (-1.95, 4.75), (-3.22, 4.95), (-3.22, 11.4)], 16.0),
         ([(-1.26, 16.9), (-1.08, 17.25), (-1.08, 19.6), (-.45, 19.66), (-.45, 20.45), (2.75, 20.45)], 3.6),        # pier under the landing, closed gate: lower than the stairs beside it, so nothing stands in the way of a jump from there
         ([(2.75, 20.45), (2.62, 18.92), (3.9, 18.92), (4.05, 19.22), (8.25, 19.22), (10.35, 16.95), (10.4, 16.7), (11.05, 16.55), (11.05, 13.1), (11.25, 13.0), (11.3, 8.45), (11.05, 8.4), (11.05, 7.4), (11.45, 7.3), (11.45, 3.75), (8.78, .60), (7.76, .60), (7.4, .08), (4.82, .08), (4.46, .60), (3.44, .60), (3.08, .06), (1.05, .05)], 16.0),
         ([(11.35, 10.2), (10.3, 10.2), (10.38, 13.08), (11.1, 13.1)], .56)]   # the wooden porch on the right: as high as it looks, the camera passes over it
LIDS = [(.56, [(11.35, 10.2), (10.3, 10.2), (10.38, 13.08), (11.35, 13.1)])]   # its top
GATE = (-1.05, 1.05)        # the fog door in the south wall
TREE_SE, TREE_NE = (10.4, -16.5), (7.6, 9.3)   # how far the tall tree by the gate and the tree of the middle move into their corners


def shift_e1(p):
    p = p.copy(); p[:, 0] = E1_U0 + SHIFT + (p[:, 0] - E1_U0) * E1_K; return p


def shift(du, dw=0.0):
    def f(p): p = p.copy(); p[:, 0] += du; p[:, 2] += dw; return p
    return f
# who stands where (entity: u, w); all look at the fog door. The second pair of dogs is switched off by the stock script at all times (event 11010902) and just goes along.
PLACES = {1010750: (6.4, 17.4), 1010500: (3.4, 17.4), 1010501: (8.9, 15.8), 1010510: (3.4, 17.4), 1010511: (8.9, 15.8)}
MUSIC = (1012880, 4.1, 22.0)   # region that wakes the boss and starts the music: centre u, extent across (stock 13 m around u -0.2)
# region that starts the fight (event 11015373). Stock: from w 0.06 on, reached 2.4 s after the key, while the player still walks in and has no controls (they come back at 3.70 s, he stands at w 1.24-1.27 then). From 1.10
# on it is reached at 3.47 s; the dogs need 2.2 s for the way, so the first hit comes about 2 s after the controls. Not deeper than 1.2: a player who stands still would not start the fight.
START = (1012886, .2, 26.0, 1.10, 20.0)   # entity, centre u, extent across, first w, length

# --- look (uroda.py, swiatlo.py)
TORCH_R, TORCH_POWER = 6.5, 1.1   # reach and strength of the painted torch light: chosen by eye from pictures in the game
TORCH_SFX, TORCH_LIGHT = 530, 15                    # flame effect and point light of the 41 stock wall torches of this map
# wall point of the bracket (u, h, w) and the side the torch looks to
TORCHES = [(-3.22, 2.35, 6.55, "+u"), (5.95, 2.45, 19.33, "-w"), (8.95, 2.45, 19.33, "-w"), (11.30, 2.55, 12.72, "-u"), (4.95, 2.6, .06, "+w"), (7.25, 2.6, .06, "+w")]
SIDE = {"-u": 0, "+w": 1, "+u": 2, "-w": 3}         # quarter turns from the stock torch, which looks to -u


def turned(d):
    """3 x 3 rotation (arena axes) that takes -u to d."""
    import numpy as np
    R = np.array([[0, 0, 1.], [0, 1, 0], [-1, 0, 0]]); return np.linalg.matrix_power(R, SIDE[d])


def flame(p, d):
    import numpy as np
    return np.array(p, float) + turned(d) @ np.array([-.29, .42, 0.0])
WAY = [(0, -.6), (.1, 2.5), (1.6, 7), (2.6, 12), (2.1, 16.5), (1.0, 20.8)]            # cobbled way from the fog door to the north gate
YARD = (4.6, 10.2, 4.3, 5.0)                                                           # paved yard: centre u, w, half axes
SPURS = [[(3, 10), (-2.2, 9.6)], [(5, 12), (11.3, 15.2)], [(5, 8), (11, 4.4)], [(4, 6), (6.1, .2)]]   # to the stairs, the portal, the arcade house, the closed gate
ARCADE = (20.45, 17.32)     # north arcade: u = source w + this, w = this - source u (its back wall lands on the stock wall, w 20.9)
STRETCH, TOP = 6.12, 6.25   # copy of the fog door wall this far to the right; its height
PIERS = (3.95, 8.27)
IVY_S = [(14.6, .4, 0), (10.6, 1.0, 1), (19.4, .2, 1)]   # ivy sheets of the left house on the south wall: u = this - source w, lift, every second sheet from
RUBBLE = [(9.4, 2.6), (3.6, 1.3), (-.4, 16.9), (9.6, 17.0), (3.6, 18.4), (10.4, 8.9), (-2.5, 5.6), (7.0, 18.6)]
STAIRS = (.55, 10.4)        # stock collision and navmesh stay left of this u and behind this w: stairs, landing, the wall behind it
OWN = "arena torch"         # name of our own entries in the MSB
