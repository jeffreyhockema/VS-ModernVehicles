"""Trailer for the jet ski (jetski.py): a light galvanized frame on one torsion axle with two carpeted bunks and a winch post.

Points are P(x, y, h) as in _trailer.py. Axle x = 8, coupler at x = -28.8 (trailer.length 2.3), wheels 12 px out. The jet ski's own
origin (its x = 8, keel y = 0) sits at x = 5, y = 6: ski() turns its coordinates into the trailer's."""
import math

import numpy as np

from vkit import mats as M
from vkit import skin as K
from vkit.shape import Vehicle

from ._trailer import AMBER, BLK, P, SUB, ZINC, axle, coupler, finish, jockey, lamps, painted, plate, reflector

PX = 8 - 16 * 2.3                       # coupler
AX, WY, WH, WR, WW = 8.0, 4.8, 12.0, 4.8, 3.0
RAIL = 6.6                              # side rails, distance from the centre
TAIL = 23.4                             # outside of the light bar
SLOPE = math.atan(.55)           # deadrise of the hull above the bunks


def ski(x, y, h=0.0):
    return P(x - 3, y + 6, h)


# ---------------------------------------------------------------- materials

def _spangle(c):
    """Hot-dip zinc: big faint crystals, a few runs."""
    q = np.floor(c.P * .9 + .7 * (M.vnoise(c.P, 1.1, 7)[:, None] - .5)) * 3.7
    return .93 + .15 * M.vnoise(q, 1.0, 33)


GALV = ZINC.but(name="galv", color=(166, 171, 176), pattern=_spangle, mottle=.06, dirt=.6)
CARPET = M.Mat("carpet", (58, 64, 76), pattern=lambda c: .8 + .42 * M.vnoise(c.P * [1, 1, 1], .28, 19), grain=.10, mottle=.08, edge=.06, dirt=.4)
BOARD = M.Mat("plank", (150, 116, 74), grain=.06, edge=.1)
STRAP = M.Mat("strap", (232, 120, 28), pattern=lambda c: np.where((c.P.sum(1) / .5) % 1 < .2, .86, 1.03), grain=.04, edge=.10, dirt=.3)
WEB = M.Mat("strapblue", (44, 92, 170), pattern=lambda c: np.where((c.P.sum(1) / .5) % 1 < .2, .84, 1.04), grain=.04, edge=.10, dirt=.3)
ROLL = M.RUBBER.but(name="keelrubber", color=(44, 45, 49), edge=.2, dirt=.5)


def _word(c, text, y, px, d):
    m = M.text_mask(text)
    return M.stamp(m, (0, y + 2.5 * px, 8 + d * m.shape[1] * px / 2), (0, 0, -d), (0, -1, 0), px)(c)


def rail_gfx(c):
    x = c.P[:, 0] - .8 * (c.P[:, 1] - 5)
    g = np.select([(x > 14.7) & (x < 15.4), (x > 15.8) & (x < 16.3), (x > -1.2) & (x < -.5), (x > -.1) & (x < .4)], [2, 3, 2, 3], 0)
    return np.where(M.lettering("FALX", (18.9, 5.1), .21)(c), 5, g)


def tongue_gfx(c):
    return np.where(M.lettering("FALX", (-15.7, 6.8), .25)(c), 5, 0)


def board_gfx(c):
    if c.n[0] > -.6:
        return np.zeros(len(c.P), int)
    return np.where(_word(c, "42", 13.25, .42, -1), 6, 5)


POST = painted("post", wear=.05, density=6)


# ---------------------------------------------------------------- frame

def frame(b):
    # side rails with painted, lettered plates on the outside
    b.box(P(-3.4, 4.5, RAIL - .55), P(TAIL - .9, 5.7, RAIL + .55), GALV, sym=True, name="rail")
    rp = painted("railpaint", wear=0, density=7, graphics=rail_gfx, asym=True)
    b.box(P(14.3, 4.55, RAIL + .5), P(TAIL - 1.1, 5.65, RAIL + .68), rp, sym=True, name="railpaint")
    b.box(P(-3.2, 4.55, RAIL + .5), P(1.2, 5.65, RAIL + .68), rp, sym=True, name="railpaint")
    for x in (-2.6, 20.4):
        b.box(P(x - .55, 4.55, -RAIL), P(x + .55, 5.6, RAIL), GALV, name="cross")
    b.box(P(1.7, 4.65, -7.5), P(3.1, 5.75, 7.5), GALV, name="axletube")
    b.box(P(1.2, 4.2, 5.9), P(3.6, 6.0, 7.6), SUB, sym=True, name="axleplate")
    for x in (1.5, 3.3):
        b.box(P(x - .16, 4.0, 7.2), P(x + .16, 4.3, 7.5), M.STEEL, sym=True, name="bolt")
    # tongue: runs down under the keel to the front cross member, braced to the rails
    b.beam(P(-14.4, 6.75), P(-2.4, 4.95), 2.0, 1.15, GALV, name="tongue2")
    b.beam(P(-12.6, 6.35, .9), P(-3.0, 5.1, RAIL - .1), .95, 1.05, GALV, sym=True, name="brace")
    b.box(P(-13.9, 6.0, -1.25), P(-11.6, 7.45, 1.25), GALV, name="sleeve")
    for x in (-13.4, -12.1):
        for y in (6.4, 7.05):
            b.box(P(x - .17, y - .17, 1.2), P(x + .17, y + .17, 1.42), M.STEEL, sym=True, name="bolt")
    coupler(b, PX, -13.2)
    b.box(P(-18.2, 5.98, 1.0), P(-12.0 - 1.9, 7.62, 1.18), painted("tonguepaint", wear=0, density=7, graphics=tongue_gfx, asym=True), sym=True, name="tongueplate")
    b.box(P(-20.2, 6.4, .9), P(-18.6, 7.5, 1.6), GALV, name="jockeyarm")
    jockey(b, -19.4, 2.25)
    # keel roller where the bow comes down to the tongue
    c = ski(-10.0, 2.72 - .84)
    b.cyl(c, "z", .72, 2.2, ROLL, sides=8, name="roller")
    b.cyl(c + [0, 0, 1.25], "z", 1.0, .5, ROLL, sides=8, sym=True, name="rollerend")
    b.cyl(c, "z", .24, 3.7, M.STEEL, sides=4, name="rollerpin")
    b.beam(c + [0, .1, 1.7], P(c[0], 6.4, 1.3), 1.0, .3, GALV, up=(0, 0, 1), sym=True, name="rollerarm")
    # tie-down eyes at the rear ends of the rails
    b.path([P(21.4, 5.6, RAIL), P(21.4, 6.2, RAIL + .1), P(22.2, 6.2, RAIL + .1), P(22.2, 5.6, RAIL)], .3, M.STEEL, sym=True, round_=True, name="eye")
    # wiring clipped along the left rail
    b.path([P(-13.0, 6.0, .7), P(-3.4, 4.75, 5.5), P(20.0, 4.75, 5.95), P(22.6, 4.9, 6.6)], .24, M.RUBBER, name="wire")


def bunks(b):
    """Carpeted boards on tilting brackets, flush with the bottom of the hull between two strakes."""
    n = np.array([0, math.cos(SLOPE), -math.sin(SLOPE)])
    top = ski(0, .02 + (4.95 - 2.22) * math.tan(SLOPE), 4.95)
    mid = top - n * .55
    a, e = mid + [-.4 - top[0], 0, 0], mid + [21.6 - top[0], 0, 0]
    b.beam(a, e, 1.75, 1.1, CARPET, up=tuple(n), sym=True, name="bunk")
    b.beam(a + [-.06, 0, 0], e + [.06, 0, 0], 1.35, .7, BOARD, up=tuple(n), sym=True, name="bunkcore")
    for x in (.6, 8.6, 14.5, 20.4):
        q = np.array([x, mid[1], mid[2]]) - n * .62
        b.beam(q - [.55, 0, 0], q + [.55, 0, 0], 2.0, .24, GALV, up=tuple(n), sym=True, name="bunkplate")
        for k in (-.7, .7):
            s = q + np.array([0, math.sin(SLOPE), math.cos(SLOPE)]) * k - n * .15
            b.box(s - .16, s + .16, M.STEEL, sym=True, name="bolt")
        if x in (8.6, 14.5, .6):                    # their own cross members, the last one stands on the rear one
            b.box(P(x - .4, 4.6, -RAIL), P(x + .4, 5.4, RAIL), GALV, name="crossbar")
        b.box(P(x - .4, 5.2, q[2] - 8 - .2), P(x + .4, q[1] + .05, q[2] - 8 + .15), GALV, sym=True, name="bracket")
        b.box(P(x - .13, 5.2, q[2] - 8 - .9), P(x + .13, q[1] - .3, q[2] - 8 + .5), GALV, sym=True, name="bracketrib")


def fender(b):
    """Small round guard over the wheel on two stays; the tread plate on top is a step."""
    cx, cy, n = AX, 6.5, 9
    an = [math.radians(10 + 160 * k / (n - 1)) for k in range(n)]
    V = [P(cx - r * math.cos(a), cy + r * math.sin(a), h) for r, h in ((5.65, 10.15), (5.65, 13.3), (5.05, 13.85)) for a in an]

    def gfx(c):
        h, x = np.abs(c.P[:, 2] - 8), c.P[:, 0]
        return np.where(h > 13.26, 6, np.where((h > 11.9) & (h < 12.75), 2, np.where((h > 11.35) & (h < 11.65), 3, 0)))
    K.skin(b, V, K.grid(3, n), painted("fender", wear=0, density=6, graphics=gfx), out=lambda c: (c[0] - cx, c[1] - cy, 3.0 if c[2] > 21.35 else 0), back=BLK,
           sym=True, name="fender", th=.24, ew=.2, crease=22)
    for x in (2.15, 13.85):
        b.box(P(x - .35, 7.25, RAIL - .1), P(x + .35, 7.65, 13.2), GALV, sym=True, name="stay")
        b.box(P(x - .35, 5.6, RAIL - .3), P(x + .35, 7.65, RAIL + .1), GALV, sym=True, name="staypost")
        b.beam(P(x, 5.7, RAIL + .4), P(x, 7.3, RAIL + 2.0), .5, .3, GALV, sym=True, name="staybrace")
        b.box(P(x - .2, 7.6, 11.5), P(x + .2, 7.8, 11.9), M.STEEL, sym=True, name="bolt")
    b.box(P(7.0, 11.0, 13.62), P(9.0, 11.65, 13.95), AMBER, sym=True, name="marker", density=8)


def winch_post(b):
    x0, x1 = -22.4, -21.0
    b.box(P(x0, 7.5, -.72), P(x1, 14.9, .72), POST, name="post")
    b.box(P(x0 - .5, 7.4, -1.5), P(x1 + .7, 7.85, 1.5), GALV, name="postfoot")
    for x in (x0 - .25, x1 + .4):
        b.path([P(x, 8.1, 1.25), P(x, 5.7, 1.25), P(x, 5.7, -1.25), P(x, 8.1, -1.25)], .28, M.STEEL, name="ubolt")
        b.box(P(x - .22, 7.85, 1.02), P(x + .22, 8.12, 1.48), M.CHROME, sym=True, name="nut")
    b.beam(P(-18.4, 7.6), P(x1 - .1, 11.2), 1.0, .8, POST, name="poststrut", ext=.1)
    b.box(P(-19.0, 7.45, -.95), P(-17.8, 7.8, .95), GALV, name="strutfoot")
    # number board looking forward
    b.box(P(x0 - .3, 12.0, -1.75), P(x0 + .05, 14.5, 1.75), painted("postboard", wear=0, density=8, graphics=board_gfx, asym=True), name="board")
    # bow stop: rubber roller in a fork
    c = ski(-17.35 - .82, 9.65)
    b.cyl(c, "z", .8, 3.0, ROLL, sides=8, name="bowroller")
    b.cyl(c, "z", .26, 4.1, M.STEEL, sides=4, name="bowpin")
    b.beam(P(x0 + .5, 14.3, 1.85), c + [.1, 0, 1.85], .3, .95, POST, sym=True, name="fork", ext=.35)
    b.box(P(x0 + .1, 13.9, -2.0), P(x1 + .1, 14.75, 2.0), POST, name="forkbase")
    # hand winch: side plates, drum, gear, crank on the right
    w = P(-19.95, 10.4)
    for s in (-1.05, 1.05):
        b.box(P(x1 - .1, 9.3, s - .1), P(-19.0, 11.4, s + .1), GALV, name="winchplate")
    b.box(P(x1 - .05, 9.2, -1.3), P(x1 + .25, 11.6, 1.3), GALV, name="winchback")
    b.cyl(w, "z", .32, 2.7, M.STEEL, sides=8, name="winchshaft")
    b.cyl(w + [0, 0, -1.4], "z", 1.0, .3, M.STEEL.but(name="gear", pattern=lambda c: np.where((np.arctan2(c.P[:, 1] - w[1], c.P[:, 0] - w[0]) / (2 * math.pi) * 16) % 1 < .4, .6, 1.05)),
          sides=12, name="gear")
    b.cyl(w + [-.55, -.95, -1.5], "z", .3, .8, M.DARKMETAL, sides=8, name="pinion")
    k = w + [-.55, -.95, -1.95]
    b.beam(k, k + [-1.6, 1.9, -.1], .35, .3, M.STEEL, name="crank", ext=.15)
    b.tube(k + [-1.6, 1.9, -.1], k + [-1.6, 1.9, -1.5], .36, BLK, sides=8, name="crankgrip")
    return w


def light_bar(b, on, brake):
    b.box(P(TAIL - .95, 3.9, -10.5), P(TAIL, 5.65, 10.5), painted("lightbar", wear=.05), name="lightbar")
    b.box(P(TAIL - 1.05, 3.8, 10.4), P(TAIL + .1, 5.75, 10.75), BLK, sym=True, name="barend")
    lamps(b, on, brake, TAIL, 4.78, 8.1, w=4.3, t=1.65)
    plate(b, TAIL, 4.5, 0)
    b.box(P(TAIL - .1, 3.95, 3.75), P(TAIL + .1, 5.6, 5.65), BLK, sym=True, name="reflexplate")
    reflector(b, TAIL + .1, 4.75, 4.7, .68)
    for h in (9.0, 7.2):
        b.box(P(TAIL - 1.12, 4.3, h - .2), P(TAIL - .9, 4.7, h + .2), M.STEEL, sym=True, name="bolt")


# ---------------------------------------------------------------- straps

def hook(g, p, d):
    """Snap hook at p, pointing along d (x, y)."""
    d = np.array([*d, 0.0]) / np.hypot(*d)
    n = np.array([-d[1], d[0], 0])
    g.box(p - d * .1 - [.2, .2, .5], p - d * .1 + [.2, .2, .5], M.STEEL, name="hookeye")
    g.path([p, p + d * .8, p + d * 1.15 - n * .45, p + d * .6 - n * .75], .3, M.STEEL, name="hook")


def straps(load, empty, w):
    # winch strap: drum, run, hook in the bow eye
    load.cyl(w, "z", .62, 1.7, STRAP, sides=8, name="drumstrap")
    eye = ski(-15.65, 6.45)
    a = w + [.15, .6, 0]
    d = (eye - a) / np.linalg.norm(eye - a)
    load.beam(a, eye - d * .9, 1.15, .16, STRAP, name="winchstrap")
    hook(load, eye - d * .85, d[:2])
    # ratchet strap over the stern platform, down to the eyes at the ends of the rails
    x = 22.0
    y = 13.32
    load.beam(P(x, y, -5.5), P(x, y, 5.5), 1.1, .16, WEB, name="web", ext=.05)
    q = [P(x, y, 5.5), P(x, y - .10, 8.55), P(x, y - .55, 8.86), P(x, 12.3, 8.86), P(21.8, 6.5, RAIL + .55)]
    for s, e in zip(q[:-1], q[1:]):
        load.beam(s, e, 1.1, .16, WEB, up=(0, 1, 0) if abs((e - s)[1]) < .3 else (0, 0, 1), sym=True, name="web", ext=.05)
    load.box(P(21.6, 5.9, RAIL - .1), P(22.0, 6.75, RAIL + .85), M.STEEL, sym=True, name="webhook")
    # ratchet on the left
    c = P(x, y + .3, 3.2)
    load.box(c - [.75, .2, 1.1], c + [.75, .12, 1.1], M.STEEL, name="ratchet")
    load.cyl(c + [0, .3, .4], "x", .42, 1.7, M.DARKMETAL, sides=8, name="ratchetdrum")
    load.beam(c + [0, .35, .4], c + [0, .75, -1.6], 1.35, .22, STRAP.but(name="lever", color=(196, 40, 32), pattern=None), name="ratchethandle")
    # nothing on the trailer: all strap on the drum, the hook hangs in an eye of the post
    empty.cyl(w, "z", .84, 1.7, STRAP, sides=8, name="drumfull")
    e = P(-20.75, 13.0)
    a = w + [-.25, .85, 0]
    d = (e - a) / np.linalg.norm(e - a)
    empty.beam(a, e - d * .8, 1.15, .16, STRAP, up=(1, 0, 0), name="strapup")
    hook(empty, e - d * .85, d[:2])


def build():
    v = Vehicle("jetskitrailer")
    b = v.group("Body", (8, 0, 8))
    on = b.group("LightsOn", P(TAIL, 4.8, 0))
    brake = b.group("BrakeOn", P(TAIL, 4.8, 0))
    load, empty = b.group("Loaded", P(8, 6, 0)), b.group("Empty", P(-20.5, 11, 0))
    frame(b)
    bunks(b)
    fender(b)
    w = winch_post(b)
    b.path([P(-21.1, 12.75, -.4), P(-20.6, 13.0, -.4), P(-20.6, 13.0, .4), P(-21.1, 12.75, .4)], .24, M.STEEL, name="posteye")
    light_bar(b, on, brake)
    straps(load, empty, w)
    axle(v, "RL", AX, WY, 8.2, WH, WR, WW, 2.6)
    finish(v, ["RL"])
    v.toggle("empty", "Empty")
    return v, dict(width=1024, density=5.0, dirt=.45, dirt_height=10.0, isolate=("WheelRL", "WheelRR", "Loaded", "Empty"))
