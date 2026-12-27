"""Livestock trailer: a farm stock trailer on two torsion axles. Slatted sides, open top with bows, a hood over the front third
whose nose holds the hay rack (so the floor stays free for the animals), and a tailgate that folds down as a ramp.

Points are P(x, y, h) as in _trailer.py. Axles at x = 8 -/+ 6.2, coupler at x = -39.2 (trailer.length 2.95), wheels 15.6 px out.
The animals stand on FL between IN[0] and IN[1], up to HI from the centre plane.
Extra joint: `ramp` (21 frames: 0 closed, 20 on the ground); the cables of the ramp follow it."""
import math

import numpy as np

from vkit import comps as C
from vkit import mats as M
from vkit import skin as K
from vkit.shape import Vehicle, rot

from ._trailer import (AMBER, BLK, CAGE, DARK, LEVER, P, ROPE, SUB, TREADPLATE, ZINC, axle, coupler, finish, jockey, lamps, mudflap, painted, plate,
                       pressed, reflector, turned, wood)

PX = 8 - 16 * 2.95                      # coupler
AXLES, WY, WH, WR, WW = (1.8, 14.2), 5.6, 15.6, 5.6, 3.2
IN, HI, FL = (-21.0, 31.0), 13.0, 9.0   # inside: from x to x, half width, floor
HW = 13.7                               # outside of the side frames
X0, X1 = -21.7, 31.4                    # box, outside
CAP, RAIL = 15.2, 33.2                  # top of the lower panel, top of the top rail
SLATS = (20.2, 26.2)                    # lower edges of the slats, 1 px high: 5 px open between them
POSTS = (-21.2, -13.1, -5.2, 6.9, 19.0, 30.9)
BOWS = (6.9, 19.0, 30.9)
ARCH = [(13.75, 33.0), (13.2, 36.7), (10.8, 39.3), (5.8, 40.5), (0.0, 40.9)]       # cross section of the hood (h, y)
NOSE, NY = -26.3, (17.8, 32.4)          # front of the nose, its lower and upper edge
RX = 31.6                               # inner face of the closed ramp, its hinge ...
RY, RT = 8.5, 33.5                      # ... and its upper end
RTH = 1.3                               # thickness at the end that lies on the ground
RAMP_DOWN = -106.9
CABLE = (P(31.3, 30.4, 0), P(RX + .9, 25.6, 0))         # rear post -> ramp


# ---------------------------------------------------------------- graphics

def _word(c, text, y, px, d=1.0, z=0.0):
    """Lettering on a face looking towards +x (d = 1) or -x (d = -1)."""
    m = M.text_mask(text)
    return M.stamp(m, (0, y + 2.5 * px, 8 + z + d * m.shape[1] * px / 2), (0, 0, -d), (0, -1, 0), px)(c)


def side_gfx(c):
    """Name on the front bay, number on the rear one, slanted stripes beside them."""
    x, y = c.P[:, 0], c.P[:, 1]
    g = np.zeros(len(x), int)
    if abs(c.n[2]) < .5:
        return g
    s = x - .5 * (y - 12.2)
    for a, b, k in ((-7.6, -6.9, 3), (20.9, 21.6, 3), (22.0, 23.6, 2)):
        g[(s > a) & (s < b)] = k
    g[M.lettering("FALX", (-14.2, 12.2), .78)(c)] = 2
    g[M.lettering("42", (27.4, 12.2), .74)(c)] = 2
    return g


def gate_gfx(c):
    g = np.zeros(len(c.P), int)
    if c.n[0] > .8:
        s = np.abs(c.P[:, 2] - 8) - .5 * (c.P[:, 1] - 16)
        g[(s > 9.3) & (s < 10.9)] = 2
        g[(s > 8.3) & (s < 8.8)] = 3
        g[_word(c, "FALX", 16.0, .96)] = 2
    return g


def hood_gfx(c):
    """Two stripes along the flanks, the name on the roof to be read from behind, and on the slope to be read from the front."""
    x, y, h = c.P[:, 0], c.P[:, 1], np.abs(c.P[:, 2] - 8)
    g = np.zeros(len(x), int)
    if abs(c.n[2]) > .8 and x.mean() > -20:
        g[(y > 34.0) & (y < 35.2)] = 2
        g[(y > 35.7) & (y < 36.1) & (x > -13.4)] = 3
    if abs(c.n[1]) < .1 and x.mean() < -21:                 # band round the nose
        g[(y > 19.0) & (y < 20.6)] = 2
        g[(y > 21.1) & (y < 21.6)] = 3
    if c.n[1] > .5:
        m = M.text_mask("FALX")
        w = m.shape[1] * .42
        g[M.stamp(m, (-11.2, 0, 8 + w), (0, 0, -1), (1, 0, 0), .84)(c)] = 2
        if c.n[0] < -.2:
            w = m.shape[1] * .37
            g[M.stamp(m, (-15.6, 0, 8 - w), (0, 0, 1), (-1, 0, 0), .74)(c)] = 2
    return g


def fender_gfx(c):
    h = np.abs(c.P[:, 2] - 8)
    return np.where(h > 16.85, 6, np.where((h > 15.3) & (h < 16.2), 2, 0))


# ---------------------------------------------------------------- materials

PLAIN = painted("panel", wear=.08)
TOP = painted("flange", wear=.04)
SIDE = painted("side", wear=0, density=6, graphics=side_gfx, asym=True)
GATE = painted("gatefield", wear=0, density=6, graphics=gate_gfx)
HOOD = painted("hood", wear=0, density=5, graphics=hood_gfx)
LINER = M.ALU.but(name="hoodliner", color=(150, 153, 156), pattern=lambda c: 1 - .22 * (np.abs((c.P[:, 0] / 4.3) % 1 - .5) < .03), reflect=None, dirt=.7, density=2.8)
SLAT = CAGE.but(name="slatalu", color=(172, 176, 182), pattern=lambda c: np.where(np.abs(c.st[:, 1] - c.size[1] / 2) < .09, .72, 1.0), dirt=.7)
KICK = wood("kickwood", (146, 110, 70), 2.05, 1, 0, joint=8.1)
DECK = wood("deckwood", (150, 114, 72), 2.4, 2, 0, joint=8.1, density=2.2)
RAMPWOOD = wood("rampwood", (156, 118, 74), 3.1, 1, 2, joint=6.3)
GALV = ZINC.but(name="galvanized", pattern=lambda c: .9 + .2 * M.vnoise(c.P, .8, 21))
MATR = M.RUBBER.but(name="mat", color=(46, 46, 49), dirt=.5)


def straw(c):
    """Rubber mats with moulded grooves, straw strewn over them: thick at the walls, trodden thin in the middle."""
    x, z = c.P[:, 0], c.P[:, 2]
    groove = (np.abs((x / 13.0 + .385) % 1 - .5) > .488) | (np.abs(z - 8) < .10)
    base = np.array([98, 84, 60]) * np.where(groove, .62, np.where(((x / .9) % 1 < .25), .84, 1.0))[:, None]
    wall = M.smooth(np.maximum(np.abs(z - 8) - 5, np.abs(x - 5) - 17), 0, 8)
    thick = M.vnoise(c.P * [1, 0, 1], 4.6, 12) + .30 * wall
    for k, (a, col) in enumerate(((.3, (146, 118, 64)), (1.5, (172, 142, 80)), (2.5, (188, 160, 94)), (.9, (204, 178, 112)), (2.0, (160, 130, 70)))):
        q = np.stack([(x * math.cos(a) + z * math.sin(a)) * .16, c.P[:, 1] * 0 + k * 3.7, -x * math.sin(a) + z * math.cos(a)], 1)
        hit = M.vnoise(q, .30, 40 + k) > .98 - .62 * thick
        base[hit] = np.array(col) * (.88 + .24 * c.rnd[hit])[:, None]
    return base


STRAW = M.Mat("haymat", (120, 100, 60), pattern=straw, grain=.04, mottle=.05, edge=0, dirt=.2, density=4.2)
HAY = M.Mat("hay", (216, 184, 96), ao=.7, pattern=lambda c: .72 + .56 * M.vnoise(c.P * ([1, .35, 1] if abs(c.n[1]) < .5 else [1, 1, .4]), .42, 3), grain=.10, mottle=.10, edge=.08, dirt=0)
HAYG = HAY.but(name="haygreen", color=(190, 182, 98))


# ---------------------------------------------------------------- chassis and box

def box(b):
    b.box(P(X0 + .3, 8.2, -HW + .5), P(X1 - .1, FL, HW - .5), STRAW, face_mats={"down": DECK, "east": DECK, "west": DECK}, name="floor")
    b.box(P(X0, 6.4, 9.8), P(X1 - .9, 8.25, 11.2), SUB, sym=True, name="rail")
    for x in (-17.6, -12.0, -7.0, 2.6, 8.0, 21.0, 25.6):
        b.box(P(x - .55, 7.1, -HW + .8), P(x + .55, 8.22, HW - .8), SUB, name="cross")
    for x in AXLES:
        b.box(P(x - 6.3, 5.7, -11.3), P(x - 4.9, 7.1, 11.3), ZINC, name="axletube")
        b.box(P(x - 6.8, 5.4, 9.5), P(x - 4.4, 7.2, 11.4), SUB, sym=True, name="axleplate")
    # side frames: sill, posts, panel with its cap, slats, top rail
    b.box(P(X0, 8.1, 12.9), P(X1, 9.3, HW + .02), TOP, sym=True, name="sill")
    b.box(P(X0 + .2, 9.2, HI + .12), P(X1 - .1, CAP - .3, 13.42), SIDE, face_mats={"north": KICK}, sym=True, name="wall")
    b.box(P(X0, CAP - .5, HI), P(X1, CAP, HW + .04), TOP, sym=True, name="flange")
    b.box(P(X0 + .1, RAIL - 1.0, HI), P(X1, RAIL, HW), TOP, sym=True, name="toprail")
    for x in POSTS:
        b.box(P(x - .5, CAP - .1, HI + .02), P(x + .5, RAIL - .9, HW - .02), TOP, sym=True, name="post")
        b.box(P(x - .5, 9.2, HI + .3), P(x + .5, CAP - .4, HW - .02), TOP, sym=True, name="post")
    for y in SLATS:
        b.box(P(X0 + .3, y, HI + .04), P(X1 - .2, y + 1.0, HI + .46), SLAT, sym=True, name="slat")
        for x in POSTS:                                                                # carriage bolts
            b.box(P(x - .18, y + .32, HW - .05), P(x + .18, y + .68, HW + .14), M.STEEL, sym=True, name="bolt", skip=("north",))
    for x in POSTS[1:-1]:                                                              # gussets where the posts meet the cap
        for s in (-1, 1):
            b.beam(P(x + s * .4, CAP + 1.5, 13.35), P(x + s * 1.5, CAP - .1, 13.35), .3, .55, TOP, sym=True, name="gusset")
    for x0, x1 in ((-20.5, -5.9), (22.4, 30.2)):
        field(b, x0, x1, 9.6, CAP - .75)
    # rope rings inside on the cap, lashing eyes outside
    for x in (-9.0, 1.0, 13.0, 25.0):
        b.ring(P(x, CAP - 1.15, HI - .12), "z", .62, .2, .2, M.STEEL, sides=8, sym=True, name="ring")
        b.box(P(x - .3, CAP - .75, HI - .3), P(x + .3, CAP - .35, HI + .1), ZINC, sym=True, name="ringeye")
    # rear corner posts: heavier, they carry the hinges and the cables
    b.box(P(30.3, 7.6, HI + .05), P(X1 + .02, RAIL + .02, HW + .1), TOP, sym=True, name="cornerpost")


def field(b, x0, x1, y0, y1, d=.38, bev=.6):
    """Pressed field of a side bay, standing out of the wall."""
    z = 13.42
    V = [P(x0, y0, z), P(x1, y0, z), P(x1, y1, z), P(x0, y1, z)]
    W = [P(x0 + bev, y0 + bev, z + d), P(x1 - bev, y0 + bev, z + d), P(x1 - bev, y1 - bev, z + d), P(x0 + bev, y1 - bev, z + d)]
    F = [(4, 5, 6, 7)] + [(k, (k + 1) % 4, (k + 1) % 4 + 4, k + 4) for k in range(4)]
    K.skin(b, V + W, F, SIDE, out=(0, 0, 1), back=False, rim=False, flat=False, name="field", sym=True, ew=.2)


def litter(b):
    """Straw lying on the floor: flat tufts in the corners and along the walls, single stalks."""
    rs = np.random.RandomState(4)
    tone = [HAY.but(name="stalk%d" % k, color=c, pattern=None) for k, c in enumerate(((214, 184, 104), (188, 152, 76), (226, 202, 134)))]
    for x, h, r in ((-18.6, 10.6, 2.0), (-18.9, -10.4, 1.8), (-3.0, 11.4, 1.5), (4.0, -11.4, 1.6), (15.8, 11.3, 1.7), (27.6, -10.8, 2.0), (28.4, 10.6, 1.5), (-19.6, .4, 1.4)):
        for k in range(3):
            q = r * (1 - .27 * k)
            b.box(P(x - q * 1.2, FL - .05, h - q * .75), P(x + q * 1.2, FL + .16 + .14 * k, h + q * .75), HAY, rot_=(0, rs.uniform(-40, 40), 0), name="haytuft", skip=("down",))
    for k in range(52):
        x, h, a = rs.uniform(-20, 30), rs.uniform(-12, 12), rs.uniform(0, math.pi)
        l = rs.uniform(.8, 1.6)
        d = np.array([math.cos(a), rs.uniform(-.03, .12), math.sin(a)]) * l
        if abs(h + d[2]) < 12.7 and abs(h - d[2]) < 12.7:
            b.beam(P(x, FL + .10, h) - d * [1, 0, 1], P(x, FL + .10, h) + d, .15, .13, tone[k % 3], name="haystalk", skip=("down", "east", "west"))


# ---------------------------------------------------------------- hood, nose, bows

def hood(b, on):
    n = len(ARCH)
    col = [(-22.0, 13.6), (-24.3, 11.3), (NOSE, 9.0), (NOSE, 4.6), (NOSE, 0.0)]          # plan of the nose
    rows = [[P(-4.7, y, h) for h, y in ARCH], [P(-13.6, y, h) for h, y in ARCH],
            [P(-21.5, 33.0, 13.72), P(-21.5, 35.4, 12.6), P(-21.5, 36.9, 9.7), P(-21.5, 37.5, 5.2), P(-21.5, 37.7, 0)],
            [P(x, NY[1], h) for x, h in col], [P(x, NY[0], h) for x, h in col], [P(-21.8, 14.4, h) for _, h in col]]
    V = []
    for r in rows:
        V += r + [p * [1, 1, -1] + [0, 0, 16] for p in r[-2::-1]]
    w = 2 * n - 1

    def out(c):
        return (-1.0 if c[0] < -14 else 0, (c[1] - 26) * .12, (c[2] - 8) * .10)
    F = []
    for f in K.grid(len(rows), w):                          # the bent facets become two triangles, the same on both sides
        k = f[0] // w
        i, j, m, l = f
        F += [f] if k in (0, 3) else [(i, j, m), (i, m, l)] if f[0] % w < n - 1 else [(i, j, l), (j, m, l)]
    K.skin(b, V, F, HOOD, out=out, back=LINER.but(density=1.5), name="hood", th=.26, ew=.32, crease=17, flat=False)
    # inner lining, a skin of its own: the cut facets of the outer one leave gaps at their seams through which the paint would shine
    V = np.array(V)
    N = np.zeros_like(V)
    for f in F:
        q = V[list(f)]
        k = np.cross(q[1] - q[0], q[2] - q[0])
        k = k / np.linalg.norm(k)
        N[list(f)] += k * np.sign(k @ (P(-12.0, 24.0, 0) - q.mean(0)))
    N /= np.linalg.norm(N, axis=1)[:, None]
    K.skin(b, V + N * .42, [f for f in F if min(f) < 3 * w], LINER, out=lambda c: P(-12.0, 24.0, 0) - c, back=False, rim=False, flat=False, name="lining", th=.10, crease=90)
    # rolled edge at the rear of the hood, bows of tube behind it with the same curve
    ring = [P(-4.7, y - .2, h - .15) for h, y in ARCH]
    b.path(ring, .8, TOP, name="hoodrim", sym=True)
    b.path([P(-13.4, y - .5, h * .97) for h, y in ARCH], .55, GALV, name="hoodrib", sym=True)
    for x in BOWS:
        b.path([P(x, RAIL - .1, 13.35)] + [P(x, y - .35, h - .35) for h, y in ARCH[1:-1]] + [P(x, ARCH[-1][1] - .35, 0)], .72, CAGE, name="bow", sym=True)
        b.box(P(x - .62, RAIL - .1, HI - .02), P(x + .62, RAIL + .9, HW + .06), BLK, sym=True, name="bowfoot")
    # louvred vents in the slanted corners of the nose
    u = np.array([4.3, 0, 4.6]) / math.hypot(4.3, 4.6)
    m = P(-24.32, 27.4, 11.45)
    b.beam(m - u * 1.9, m + u * 1.9, .34, 5.2, TOP, sym=True, name="ventframe")
    b.beam(m - u * 1.55, m + u * 1.55, .46, 4.5, BLK.but(name="vent", pattern=M.louvres(.9)), sym=True, name="vent")
    for y in (18.4, 31.6):                                  # rivets along the edges of the nose
        for t in (-2.6, -1.3, 0, 1.3, 2.6):
            q = P(-24.32, y, 11.45) + u * t
            b.beam(q - u * .16, q + u * .16, .5, .32, M.STEEL, sym=True, name="rivet")
        for h in (2.0, 4.0, 6.0, 8.0):
            b.box(P(NOSE - .1, y - .16, h - .16), P(NOSE + .1, y + .16, h + .16), M.STEEL, sym=True, name="rivet")
    # marker lamps on the shoulders of the nose, an air vent in the roof
    for s in (-1, 1):
        for h in (6.6, 0) if s > 0 else (6.6,):
            c = P(-23.0, 36.45, s * h)
            b.box(c - [.62, .3, .8], c + [.62, .34, .8], BLK, rot_=(0, 0, 47), name="markerbox")
            b.box(c - [.42, 0, .6], c + [.42, .5, .6], M.INDICATOR, rot_=(0, 0, 47), name="marker", density=8)
            on.box(c - [.46, 0, .64], c + [.46, .58, .64], M.INDICATOR.but(name="markeron", color=(255, 176, 60), glow=200, ao=0), rot_=(0, 0, 47), name="markeron", density=8)


def rack(b):
    """Hay rack in the nose, water bucket on its bracket, lantern hook."""
    lo, hi = P(-24.3, 17.4, 0), P(-21.3, 27.6, 0)
    h0, h1 = -3.6, 10.2
    for p, r in ((lo, .3), (hi, .34)):
        b.tube(p + [0, 0, h0], p + [0, 0, h1], r, GALV, sides=8, name="rackbar")
    for k in range(8):
        h = h0 + .2 + k * (h1 - h0 - .4) / 7
        b.beam(lo + [0, 0, h], hi + [0, 0, h], .34, .34, GALV, name="rackrod")
    for h in (h0, h1):
        b.beam(hi + [0, 0, h], P(-25.9 if abs(h) < 9 else -24.9, 27.6, h), .34, .34, GALV, name="rackarm")
    rs = np.random.RandomState(9)
    for k in range(7):                                     # the hay: tumbled flakes, more of it below the bars than above
        h = h0 + 1.5 + k * 1.82
        x = -23.7 + max(0, abs(h) - 7) * .45
        for y, l, t in ((21.0, 1.1, 2.6), (24.4, 1.5, 2.9), (27.5, 1.4, 1.9)):
            m = HAYG if rs.rand() < .3 else HAY
            b.box(P(x - l + (y - 20) * .04, y - t, h - 1.25), P(x + l + (y - 20) * .10, y + t * .7, h + 1.25), m, rot_=(rs.uniform(-12, 12), rs.uniform(-14, 14), rs.uniform(-24, -8)), name="hay")
    for k in range(44):                                    # stalks sticking out between the bars and over the top
        t, h = rs.uniform(.12, 1.12), rs.uniform(h0 + .4, h1 - .4)
        p = lo + (hi - lo) * t + [-.3, 0, h]
        d = np.array([rs.uniform(.5, 1.0), rs.uniform(-.7, .6), rs.uniform(-.6, .6)]) * rs.uniform(1.0, 1.7)
        b.beam(p, p + d, .17, .15, HAY if k % 3 else HAYG, name="haystalk", skip=("east", "west"))
    # bucket, half full
    x, y, h = -23.5, 17.52, -7.3
    can = M.ALU.but(name="bucketzinc", color=(164, 168, 172), pattern=lambda c: M.brushed(1)(c) * np.where(np.abs((c.P[:, 1] - y) % 1.7 - .25) < .12, .72, 1), dirt=.3)
    b.cyl(P(x, y + .9, h), "y", 1.75, 1.8, can, sides=12, name="bucket")
    b.ring(P(x, y + 2.6, h), "y", 2.0, .24, 2.0, can, sides=12, name="bucketwall")
    b.cyl(P(x, y + 2.7, h), "y", 1.84, .3, M.Mat("cupwater", (70, 118, 150), pattern=lambda c: .84 + .4 * M.vnoise(c.P * [1, 1, 2], .7, 8), grain=.02, edge=0, ao=.5, dirt=0, reflect="medium"), sides=12, name="water")
    b.ring(P(x, y + 3.6, h), "y", 2.12, .3, .3, can, sides=12, name="bucketrim")
    b.path([P(x, y + 3.4, h - 2.1), P(x + 1.7, y + 3.9, h - 1.5), P(x + 2.2, y + 4.0, h), P(x + 1.7, y + 3.9, h + 1.5), P(x, y + 3.4, h + 2.1)], .22, M.DARKMETAL, name="bail")
    # shelf in the nose and the boards below it
    side = [(-21.7, 13.1), (-24.1, 11.1), (-26.05, 8.9)]
    K.poly(b, [P(x, 17.5, h) for x, h in side] + [P(x, 17.5, -h) for x, h in side[::-1]], GALV.but(name="noseshelf", density=3.5), out=(0, 1, 0), back=False, name="noseshelf", th=.2)
    b.box(P(X0, 14.5, -HI), P(X0 + .4, 17.2, HI), KICK, name="nosewall")
    b.box(P(X0 - .1, 17.0, -HI), P(X0 + .55, 17.7, HI), GALV, name="nosesill")
    # lantern hook under the ridge of the hood
    x, y = -14.0, 40.3
    b.box(P(x - .7, y - .5, -.5), P(x + .7, y - .1, .5), M.DARKMETAL, name="hookplate")
    b.path([P(x, y - .4, 0), P(x, y - 1.5, 0), P(x + .5, y - 1.95, 0), P(x + 1.0, y - 1.6, 0), P(x + 1.0, y - 1.2, 0)], .26, M.DARKMETAL, name="lanternhook")


def divider(b):
    """Gate that parts the box in two, hinged at the post x = 6.9 and folded back against the right wall; its bars lie on the slats."""
    x0, x1, z = 7.7, 18.4, -(HI - .32)

    def bar(a, e, y0, y1, m, n, t=.24):
        b.box(P(a, y0, z - t), P(e, y1, z + t), m, name=n)
    acc = painted("dividergate", "accent", wear=.16)
    for a in (x0, x1 - .7):
        bar(a, a + .7, 10.2, 28.4, acc, "gateframe")
    for y in (10.2, 14.2, *SLATS, 27.6):
        bar(x0 + .1, x1 - .1, y + .08, y + .84, acc, "gatebar", .20)
    b.beam(P(x0 + .6, 10.9, z), P(x1 - .6, 14.4, z), .3, .6, acc, up=(0, 1, 0), name="gatebrace")
    for y in (12.4, 24.0):
        b.cyl(P(x0 - .3, y, z), "y", .32, 1.5, M.DARKMETAL, sides=8, name="gatehinge")
        b.box(P(x0 - .4, y - .4, z - .2), P(x0 + .3, y + .4, z + .3), M.DARKMETAL, name="gateleaf")
    b.box(P(x1 - .9, 18.0, z + .1), P(x1 + .5, 18.6, z + .5), LEVER, name="gatelatch")
    b.box(P(x1 - .7, 17.6, z + .05), P(x1 - .1, 19.0, z + .32), ZINC, name="gatelatchplate")


# ---------------------------------------------------------------- fenders

def fenders(b):
    a, e = AXLES
    top = 14.15
    line = [(a - 6.7, 8.2), (a - 6.0, 10.9), (a - 3.7, 13.3), (a - 1.1, top), (8.0, top), (e + 1.1, top), (e + 3.7, 13.3), (e + 6.0, 10.9), (e + 6.7, 8.2)]
    cen = [(min(max(x, a + 1), e - 1), 8.0) for x, _ in line]
    V = []
    for k, h in ((0, 13.4), (0, 17.0), (.55, 17.46)):
        for (x, y), (cx, cy) in zip(line, cen):
            d = np.array([cx - x, cy - y])
            d = d / np.linalg.norm(d) * k
            V.append(P(x + d[0], y + d[1], h))

    def out(c):
        return (0 if abs(c[0] - 8) < 4 else c[0] - 8, 6.0, 8.0 if c[2] > 25.1 else 0)
    K.skin(b, V, K.grid(3, len(line)), painted("fender", wear=0, density=6, graphics=fender_gfx), out=out, back=BLK, sym=True, name="fender", th=.24, ew=.2, crease=18)
    for x in (a - 1.0, 8.0, e + 1.0):                       # non-slip treads: one climbs up here to look at the animals
        b.box(P(x - 1.7, top - .02, 13.9), P(x + 1.7, top + .12, 15.1), BLK, sym=True, name="tread")
    mudflap(b, e + 6.95, 3.4, 8.2, 14.0, 17.2)
    for x in (a - 6.4, e + 6.7):
        b.box(P(x - .3, 7.9, 12.0), P(x + .3, 8.5, 16.6), ZINC, sym=True, name="stay")
    for x in (-17.6, 25.6):
        b.box(P(x - 1.2, 8.3, HW), P(x + 1.2, 9.05, HW + .2), AMBER, sym=True, name="marker", density=8)


# ---------------------------------------------------------------- ramp and rear end

def ramp_gate(b, r):
    x, w = RX, 13.5
    # frame
    for s in (-1, 1):
        r.box(P(x + .1, RY + .9, min(s * w, s * (w - .9))), P(x + RTH, RT, max(s * w, s * (w - .9))), TOP, name="rampside")
    r.box(P(x + .12, RY + .9, -w + .8), P(x + RTH - .02, RY + 1.9, w - .8), TOP, name="rampfoot")
    r.box(P(x + .12, RT - 1.0, -w + .8), P(x + RTH - .02, RT - .02, w - .8), TOP, name="ramphead")
    r.box(P(x + .02, RT - .5, -w + 1.2), P(x + .5, RT + .06, w - 1.2), M.RUBBER, name="ramplip")
    # inside: planks with cleats; the upper boards stand apart like the slats of the sides
    r.box(P(x + .25, RY + 1.8, -w + .8), P(x + .7, 22.9, w - .8), RAMPWOOD, face_mats={"east": BLK}, name="rampplank")
    for k in range(4):
        y = 23.9 + k * 2.25
        r.box(P(x + .25, y, -w + .8), P(x + .7, y + 1.35, w - .8), RAMPWOOD, name="rampplank")
        for h in (-6.6, 0, 6.6):
            for s in (-.35, .35):
                r.box(P(x + .68, y + .5, h + s - .15), P(x + RTH + .1, y + .8, h + s + .15), M.STEEL, name="bolt")
    for h in (-6.6, 0, 6.6):
        r.box(P(x + .68, 22.2, h - .8), P(x + RTH - .06, RT - .9, h + .8), TOP, name="rampstile")
    for k in range(9):
        y = RY + 2.9 + k * 2.42 + (.12 if k > 5 else 0)
        r.box(P(x, y, -w + 1.3), P(x + .34, y + .55, w - 1.3), MATR, name="cleat")
        for h in (-10.6, -3.6, 3.6, 10.6):
            r.box(P(x - .06, y + .15, h - .13), P(x + .02, y + .4, h + .13), M.STEEL, name="cleatbolt", skip=("east",))
    for s in (-1, 1):                                       # low edges, so that no hoof slips off
        r.box(P(x - .28, RY + 2.2, s * (w - .45) - .2), P(x + .15, RT - 1.2, s * (w - .45) + .2), GALV, name="rampedge")
    # outside: painted sheet with a pressed field for the name
    r.box(P(x + .68, RY + 1.8, -w + .8), P(x + .95, 22.9, w - .8), PLAIN, name="gate")
    pressed(r, x + .95, 1, RY + 2.3, 22.0, -w + 1.4, w - 1.4, GATE, d=.36)
    r.box(P(x + .7, 22.1, -w + .8), P(x + RTH + .05, 23.1, w - .8), TOP, name="ramprib")
    # hinges with their springs
    for h in (-11.6, 0, 11.6):
        b.cyl(P(x, RY, h), "z", .46, 2.2, ZINC, sides=8, name="hinge")
        b.box(P(X1 - .6, RY - .5, h - .8), P(x + .1, RY - .1, h + .8), ZINC, name="hingeleaf")
        r.box(P(x + .1, RY - .1, h - .8), P(x + .5, RY + 1.5, h + .8), ZINC, name="hingestrap")
        r.box(P(x + RTH - .04, RY + .95, h - .7), P(x + RTH + .12, RY + 2.6, h + .7), ZINC, name="hingestrap")
        for s in (-.35, .35):
            r.box(P(x + RTH + .1, RY + 1.9, h + s - .15), P(x + RTH + .24, RY + 2.2, h + s + .15), M.STEEL, name="bolt")
    spring = M.SPRING.but(name="rampspring", color=(52, 54, 60))
    for s in (-1, 1):
        b.tube(P(x, RY, s * 1.0), P(x, RY, s * 10.6), .2, M.STEEL, sides=4, name="hingerod")
        b.coil(P(x, RY, s * 2.6), P(x, RY, s * 9.0), .52, .24, 7, spring, segs=6)
    # latches: levers on the ramp, keepers on the corner posts
    for s in (-1, 1):
        for y in (20.4, 31.2):
            b.box(P(X1 - .7, y - .55, s * 13.95 - .2), P(X1 + .3, y + .55, s * 13.95 + .2), ZINC, name="keeper")
            r.box(P(x + .25, y - .4, s * 13.85 - .4), P(x + RTH + .25, y + .4, s * 13.85 + .4), M.DARKMETAL, name="latch")
        r.beam(P(x + RTH + .4, 31.4, s * 13.75), P(x + RTH + .55, 28.6, s * 13.2), .55, .4, LEVER, up=(1, 0, 0), name="latchlever")
        r.beam(P(x + RTH + .4, 20.6, s * 13.75), P(x + RTH + .55, 17.8, s * 13.2), .55, .4, LEVER, up=(1, 0, 0), name="latchlever")
        b.box(P(CABLE[0][0] - .7, CABLE[0][1] - .45, s * 14.05 - .35), P(CABLE[0][0] + .35, CABLE[0][1] + .45, s * 14.05 + .35), ZINC, name="cableeye")
        r.box(P(CABLE[1][0] - .5, CABLE[1][1] - .4, s * 13.95 - .5), P(CABLE[1][0] + .4, CABLE[1][1] + .4, s * 13.95 + .3), ZINC, name="cableeye")


def cable_group(b):
    """Joint at the corner post whose y axis points along the cables; they grow with the ramp."""
    a, e = CABLE
    y = (e - a) / np.linalg.norm(e - a)
    x = np.array([y[1], -y[0], 0])
    g = b.group("RampCable", a)
    g.R = np.stack([x, y, np.cross(x, y)], 1)
    g.tube(a + [0, 0, 14.3], e + [0, 0, 14.3], .2, M.Mat("wirecable", (150, 152, 156), grain=.12, edge=.1, dirt=.3), sides=8, sym=True, name="cable")
    return g


def ramp_pose(g, f):
    t = RAMP_DOWN * f / 20
    p = np.array([RX, RY, 8.0])
    e = p + rot(0, 0, t) @ (CABLE[1] - p)
    return {"Ramp": dict(rot=(0, 0, t)), "RampCable": C.shock_pose(g, CABLE[1], CABLE[0], e, CABLE[0])}


def rear(b, on, brake):
    xb = 31.0
    b.box(P(29.6, 4.7, -HW - .2), P(xb, 7.5, HW + .2), SUB, name="rearbeam")
    for s in (-1, 1):
        b.box(P(29.4, 4.5, s * 14.2 - .4), P(xb + .5, 7.7, s * 14.2 + .4), M.RUBBER, name="buffer")
    lamps(b, on, brake, xb, 6.0, 10.8, w=5.4, t=2.2)
    plate(b, xb, 5.9, 0)
    b.box(P(30.2, 2.9, 11.4), P(30.5, 4.8, 13.6), BLK, sym=True, name="reflexplate")
    reflector(b, 30.5, 3.85, 12.5, .9)
    b.box(P(30.3, 2.9, -5.0), P(31.6, 3.5, 5.0), TREADPLATE, name="step")
    for s in (-1, 1):
        b.box(P(30.4, 3.4, s * 4.2 - .35), P(30.9, 4.9, s * 4.2 + .35), SUB, name="stephanger")


# ---------------------------------------------------------------- drawbar

def drawbar(b, w):
    b.beam(P(-18.0, 7.3, 11.2), P(-31.6, 6.9, .9), 1.2, 1.9, SUB, sym=True, name="drawbar", ext=.3)
    b.box(P(X0 - .5, 6.3, -HW + .3), P(X0 + .7, 8.3, HW - .3), SUB, name="headbeam")
    b.box(P(-27.6, 6.3, -4.2), P(-26.4, 7.7, 4.2), SUB, name="crossbar")
    b.box(P(-32.6, 7.7, -1.7), P(-28.8, 8.05, 1.7), SUB, name="gusset")
    b.box(P(X0, 8.2, -HI), P(X0 + .4, 14.6, HI), PLAIN, face_mats={"east": KICK}, name="front")
    for h0, h1 in ((-12.6, -6.6), (6.6, 12.6)):
        pressed(b, X0, -1, 8.9, 14.2, h0, h1, PLAIN, d=.3)
    coupler(b, PX, PX + 8.6)
    jockey(b, -30.4, 3.7)
    b.box(P(-31.0, 6.4, 1.9), P(-29.8, 7.8, 3.2), M.DARKMETAL, name="clampfoot")
    # feed box of tread plate
    b.box(P(-28.4, 8.1, -5.6), P(-22.6, 12.4, 5.6), TREADPLATE, name="toolbox")
    b.box(P(-28.65, 12.3, -5.85), P(-22.5, 12.95, 5.85), TREADPLATE, name="toollid")
    for h in (-3.7, 3.7):
        b.box(P(-28.85, 11.3, h - .45), P(-28.4, 12.7, h + .45), M.CHROME, name="toollatch")
        b.box(P(-28.2, 7.4, h - .5), P(-22.8, 8.2, h + .5), SUB, name="toolfoot")
    b.box(P(-28.62, 10.0, -1.4), P(-28.4, 10.5, 1.4), BLK, name="toolhandle")
    # spare wheel on the nose, facing forwards
    y = 24.6
    c = P(NOSE - 2.2, y, 0)
    turned(w.parts, w.pivot, c, rot(0, -90, 0), b)
    b.box(P(NOSE - .7, y - 2.2, -2.2), P(NOSE + .1, y + 2.2, 2.2), SUB, name="sparehub")
    b.box(P(NOSE - .35, NY[0] + .3, -1.0), P(NOSE + .05, 27.5, 1.0), SUB, name="sparepost")
    b.cyl(P(NOSE - 4.0, y, 0), "x", .42, .9, M.CHROME, sides=8, name="sparenut")
    b.beam(P(NOSE - 4.3, y + 1.3, 0), P(NOSE - 4.3, y - 1.3, 0), .5, .35, M.STEEL, up=(1, 0, 0), name="sparewing")
    # lead ropes on a hook at the front post
    x, h = -21.2, 14.2
    b.box(P(x - .4, 29.6, HW - .1), P(x + .4, 30.3, 15.0), M.DARKMETAL, name="ropehook")
    b.box(P(x - .4, 30.2, 14.75), P(x + .4, 30.8, 15.0), M.DARKMETAL, name="ropehook")
    for k, (r, m) in enumerate(((2.0, ROPE), (1.75, ROPE.but(name="ropered", color=(182, 60, 44))))):
        n = 12
        q = [P(x + r * .72 * math.sin(2 * math.pi * i / n) * (1 + .1 * k), 28.5 - 1.5 * k * .3 + (r * 1.25) * math.cos(2 * math.pi * i / n) - .5, h + .3 * k) for i in range(n + 1)]
        b.path(q, .42, m, name="rope")


def build():
    v = Vehicle("livestocktrailer")
    b = v.group("Body", (8, 0, 8))
    on = b.group("LightsOn", P(X1, 6, 0))
    brake = b.group("BrakeOn", P(X1, 6, 0))
    ramp = b.group("Ramp", P(RX, RY, 0))
    cable = cable_group(b)
    box(b)
    litter(b)
    hood(b, on)
    rack(b)
    divider(b)
    fenders(b)
    ramp_gate(b, ramp)
    rear(b, on, brake)
    w = axle(v, "RL1", AXLES[0], WY, 11.9, WH, WR, WW, 3.2)
    axle(v, "RL2", AXLES[1], WY, 11.9, WH, WR, WW, 3.2, share=(list(w.parts), AXLES[0]))
    drawbar(b, w)
    finish(v, ["RL1", "RL2"])
    v.anims = [a for a in v.anims if a["code"] != "loaded"]
    v.anim("ramp", 21, {f: ramp_pose(cable, f) for f in range(21)})
    return v, dict(width=1024, density=4.1, dirt=.5, dirt_height=12.0, isolate=("WheelRL1", "WheelRL2", "WheelRR1", "WheelRR2"))
