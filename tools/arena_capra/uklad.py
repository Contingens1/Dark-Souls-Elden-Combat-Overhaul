"""uklad.py - the layout of the new Capra Demon arena, one place for all numbers (arena axes of scena.py: u across, h up, w depth behind the fog door; metres).

The houses on the right (three blocks, u 2.2-10.4) step back by SHIFT; behind them the ground and the north wall of the original map already exist. Stairs, landing and the planters go."""
SHIFT = 8.0                 # how far the right-hand houses move back
E1_K = .5                   # the house next to the fog keeps its front, its depth is halved: behind it the plateau ends (u 14 at the south edge)
E1_U0 = 3.1                 # front of that house in the original
FLOOR = -.02                # height of the original ground mesh
# walls of the collision (clockwise seen from above, the arena on the right-hand side); they follow the visible fronts
WALL = [(-1.95, .05), (-1.95, 4.75), (-3.22, 4.95), (-3.22, 17.25), (-3.0, 17.35), (-3.0, 18.4), (-1.2, 20.45), (3.0, 20.45), (3.0, 20.95), (10.75, 20.95), (10.75, 18.55), (10.35, 18.45), (10.35, 16.7), (11.05, 16.55), (11.05, 13.1), (11.25, 13.0), (11.3, 8.45),
        (11.05, 8.4), (11.05, 7.4), (11.45, 7.3), (11.45, .65), (11.05, .55), (11.05, .05)]
GATE = (-1.05, 1.05)        # the fog door in the south wall
WALL_TOP = 16.0
TREE = (-1.7, 1.0)          # the tree next to the gate moves into the corner behind the slanted wall piece


def shift_e1(p):
    p = p.copy(); p[:, 0] = E1_U0 + SHIFT + (p[:, 0] - E1_U0) * E1_K; return p


def shift(du, dw=0.0):
    def f(p): p = p.copy(); p[:, 0] += du; p[:, 2] += dw; return p
    return f
# who stands where (entity: u, w); all look at the fog door. The second pair of dogs is switched off by the stock script at all times (event 11010902) and just goes along.
PLACES = {1010750: (7.4, 18.4), 1010500: (4.2, 19.1), 1010501: (9.3, 16.4), 1010510: (4.2, 19.1), 1010511: (9.3, 16.4)}
MUSIC = (1012880, 4.1, 22.0)   # region that wakes the boss and starts the music: centre u, extent across (stock 13 m around u -0.2)
# region that starts the fight (event 11015373). Stock: from w 0.06 on, reached 2.4 s after the key, while the player still walks in and has no controls (they come back at 3.70 s, he stands at w 1.24-1.27 then). From 1.10
# on it is reached at 3.47 s; the dogs need 2.2 s for the way, so the first hit comes about 2 s after the controls. Not deeper than 1.2: a player who stands still would not start the fight.
START = (1012886, .2, 26.0, 1.10, 20.0)   # entity, centre u, extent across, first w, length
