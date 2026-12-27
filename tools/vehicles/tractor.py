"""FALX 42 farm tractor in the manner of the fifties: long narrow bonnet over a four-cylinder diesel, steered front wheels on a pivoting beam, tall
rear tyres under shell fenders, a sprung pan seat in the open and a two-post roll bar behind it.

Points are P(x, y, h) as in _farm.py. Axles at x = -13 (WheelFront 1.3125, r 6.4) and 22 (WheelRear -0.875, r 12.2), wheels 10.4 and 12.6 px out."""
import math

import numpy as np

from vkit import comps as C
from vkit import mats as M
from vkit import skin as K
from vkit.shape import Vehicle

from ._farm import BLK, BODY, DARK, GUARD, IRON, P, RIM, SUB, bx, farm_wheel, paint, rib_wheel
from .farmutv import disc
from .hitch import tow_ball

FX, FR, FH = -13.0, 6.4, 10.4
RX, RR, RH = 22.0, 12.2, 12.6
TRAVEL = 1.6                            # = vehicle.suspension.front
LOCK = 26
HAND = (15.7, 24.9)                     # the hands of the pose sitidle2 with riderPos (-0.7, 0.75)
SEAT = (24.2, 21.4)
STACK = (-3.0, -3.0)                    # = vehicle.exhaust


# ---------------------------------------------------------------- materials

def side_gfx(c):
    x, y = c.P[:, 0], c.P[:, 1]
    g = np.zeros(len(x), int)
    g[(y > 21.0) & (y < 23.6)] = 2
    g[(y > 20.4) & (y < 20.8)] = 3
    return np.where(M.lettering("FALX 42", (-6.2, 22.3), .36)(c), 1, g)


def _slots(c):
    """Pressed cooling slots along the lower edge of the bonnet side: a dark mouth under a lit lip."""
    x, y = c.P[:, 0], c.P[:, 1]
    k = ((x + 12.0) / (10 / 6)) % 1
    on = (x > -12.0) & (x < 1.33) & (y > 17.95) & (y < 19.75)
    return np.where(on & (k > .25) & (k < .65), .34, np.where(on & (k >= .65) & (k < .85), 1.22, 1.0))


def _tread_plate(c):
    """Chequer plate: small raised bars, every other one turned, hardly lighter than the plate."""
    a, b = c.P[:, 0] / 1.25, c.P[:, 2] / 1.25
    i, j = np.floor(a), np.floor(b)
    u, v = a - i - .5, b - j - .5
    s = np.where((i + j) % 2 < 1, 1, -1)
    p, q = (u + s * v) * .7071, (u - s * v) * .7071
    return np.where((np.abs(p) < .40) & (np.abs(q) < .13) & (abs(c.n[1]) > .5), 1.17, .97)


SIDE = paint("hoodside", wear=.01, graphics=side_gfx, asym=True, density=6, pattern=_slots)
MESH = M.Mat("grille", (24, 25, 28), grain=.05, edge=0, density=6,
             pattern=lambda c: np.where(((c.P[:, 1] / .5) % 1 < .5) ^ ((c.P[:, 2] / .5) % 1 < .5), 1.3, .75))
CASTING = M.Mat("casting", (96, 98, 101), grain=.06, mottle=.08, edge=.2, wear=.02, wear_color=(140, 138, 134), dirt=1.3)
BLOCK = M.Mat("block", (74, 77, 82), grain=.06, mottle=.09, edge=.2, dirt=1.2)
HEAD = M.Mat("head", (108, 110, 112), grain=.06, mottle=.07, edge=.2, dirt=1.0)
PLATE = M.Mat("footplate", (88, 90, 95), grain=.04, edge=.16, dirt=1.4, density=8, pattern=_tread_plate)
PLATE_EDGE = PLATE.but(name="footplateedge", pattern=None, density=4)
ROPS = SUB.but(name="rollbar", wear=.02, wear_color=(96, 96, 98), edge=.16)
ENAMEL = M.Mat("enamel", (30, 31, 34), grain=.02, mottle=.03, edge=.2, dirt=.6)
WEIGHT = paint("weight", "dark", wear=0)
NOSE = paint("nose", wear=0)
BUCKET = ENAMEL.but(name="bucket", edge=.05)
HOSE = M.RUBBER.but(name="hose", color=(40, 40, 43), edge=.2)
BORE = M.BLACKMETAL.but(name="bore", color=(12, 12, 14), edge=0, wear=0, dirt=0)
PIPE = M.STEEL.but(name="pipe", color=(150, 152, 156))
TUBE = M.Mat("tubing", (120, 122, 127), grain=.03, edge=.2, dirt=.8)


def bolts(g, pts, r=.26, t=.3, axis="z", **kw):
    """Hex heads, each one small box."""
    k = "xyz".index(axis)
    h = np.full(3, r)
    h[k] = t / 2
    for q in pts:
        g.box(np.asarray(q) - h, np.asarray(q) + h, M.STEEL, name="bolt", **kw)


# ---------------------------------------------------------------- engine, gearbox, axle: they are the frame

def engine(b):
    cyl = [-8.4 + 3.1 * k for k in range(4)]
    bx(b, -10.6, 3.0, 9.0, 16.4, -2.55, 2.55, BLOCK, name="block")
    # cylinders bulge out of the block above a stepped crankcase
    for x in cyl:
        for s in (-1, 1):
            b.cyl(P(x, 13.7, s * 1.95), "y", 1.42, 5.0, BLOCK, sides=12, name="cylinder")
    bx(b, -10.7, 3.0, 8.3, 11.2, -3.25, 3.25, BLOCK, name="crankcase")
    bx(b, -10.8, 3.05, 7.75, 8.35, -3.55, 3.55, CASTING, name="sumprail")
    bx(b, -10.75, 3.05, 16.1, 16.75, -3.55, 3.55, HEAD, name="deck")
    bx(b, -9.8, 2.2, 5.9, 7.8, -2.7, 2.7, M.BLACKMETAL, name="sump")
    b.cyl(P(-3.6, 5.8, 0), "y", .55, .4, M.STEEL, sides=8, name="drainplug")
    for s in (-1, 1):
        bolts(b, [P(x, 8.05, s * 3.6) for x in np.linspace(-9.9, 2.2, 6)], r=.2)
        bolts(b, [P(x, 9.8, s * 3.3) for x in (-9.6, -5.4, -1.2)], r=.24)
    # head and valve cover under the bonnet
    bx(b, -10.2, 2.6, 16.7, 20.2, -2.7, 2.7, HEAD, name="head")
    bx(b, -9.6, 2.0, 20.1, 21.2, -2.0, 2.0, BODY, name="valvecover")

    # left side: timing case, injection pump with its four pipes, fuel bowl, oil filter, dipstick
    bx(b, -10.9, -9.7, 9.0, 16.2, -3.5, 3.5, CASTING, name="timingcase")
    b.cyl(P(-9.2, 13.0, 4.3), "x", 1.15, 1.2, M.DARKMETAL, sides=12, name="pumpflange")
    bx(b, -8.6, -3.0, 11.9, 13.6, 3.4, 5.1, M.CASTALU, name="pump")
    bx(b, -8.3, -4.0, 13.5, 14.1, 3.7, 4.8, M.CASTALU, name="pumptop")
    b.cyl(P(-2.4, 12.7, 4.25), "x", .95, 1.3, M.DARKMETAL, sides=8, name="governor")
    bolts(b, [P(-8.0, 12.3, 5.15), P(-3.6, 12.3, 5.15), P(-5.8, 13.0, 5.15)], r=.2)
    for k, x in enumerate(cyl):
        q = -7.8 + 1.1 * k
        b.cyl(P(q, 14.35, 4.25), "y", .3, .6, M.BRASS, sides=8, name="pumpnut")
        b.path([P(q, 14.5, 4.25), P(q + .1, 15.5, 4.35), P(x + .9, 16.2, 4.15), P(x + .9, 17.4, 3.4)], .26, PIPE, name="fuelpipe")
    b.cyl(P(-.4, 15.3, 4.2), "y", .85, .5, M.CASTALU, sides=8, name="bowlhead")
    b.cyl(P(-.4, 14.3, 4.2), "y", .7, 1.5, M.GLASS.but(name="fuelbowl", color=(196, 150, 74), alpha=None), sides=8, name="fuelbowl")
    b.beam(P(-.4, 15.3, 3.6), P(-.4, 15.3, 2.6), .7, .5, M.CASTALU, name="bowlarm")
    b.cyl(P(1.5, 12.0, 4.3), "y", 1.15, 3.2, paint("oilfilter", "accent", dirt=.8), sides=12, name="oilfilter")
    b.cyl(P(1.5, 13.8, 4.3), "y", 1.0, .6, M.DARKMETAL, sides=12, name="filterhead")
    bx(b, .7, 2.3, 13.0, 14.0, 2.4, 3.6, CASTING, name="filterboss")
    b.path([P(-2.6, 10.6, 3.4), P(-2.2, 11.4, 4.0), P(-1.2, 15.9, 3.9)], .24, PIPE, name="dipstick")

    # right side: exhaust manifold tucked under the bonnet's edge, starter, side covers
    for x in cyl:
        b.beam(P(x, 15.5, -2.6), P(x, 15.2, -4.3), 1.2, 1.2, M.EXHAUST, name="port", ext=.1)
        bx(b, x - .9, x + .9, 14.7, 16.0, -3.6, -3.3, M.DARKMETAL, name="portflange")
    b.tube(P(-9.3, 15.1, -4.4), P(1.7, 15.1, -4.4), .85, M.EXHAUST, sides=12, name="manifold")
    b.path([P(-3.0, 15.4, -4.3), P(-3.0, 17.4, -3.7), P(-3.0, 19.0, -3.1)], 1.5, M.EXHAUST, round_=True, name="downpipe")
    bx(b, -9.2, -4.4, 11.5, 14.2, -3.75, -3.3, CASTING, name="sidecover")
    bolts(b, [P(x, y, -3.8) for x in (-8.8, -4.8) for y in (11.9, 13.8)], r=.2)
    b.tube(P(-2.4, 11.2, -4.5), P(2.4, 11.2, -4.5), 1.1, M.DARKMETAL, sides=12, name="starter")
    b.cyl(P(-2.5, 11.2, -4.5), "x", .75, .5, M.CASTALU, sides=8, name="starterend")
    b.cyl(P(2.4, 11.2, -4.4), "x", 1.35, .7, M.CASTALU, sides=12, name="starternose")
    b.tube(P(-.6, 12.8, -4.3), P(2.0, 12.8, -4.3), .55, M.CASTALU, sides=8, name="solenoid")
    b.path([P(-.7, 12.8, -4.5), P(-1.8, 13.2, -4.8), P(-3.4, 12.4, -4.2), P(-4.4, 10.4, -3.5)], .3, HOSE, name="cable")

    # dynamo, belt, fan, water hoses to the radiator
    b.tube(P(-9.6, 15.0, 4.6), P(-7.0, 15.0, 4.6), .9, M.DARKMETAL, sides=8, name="dynamo")
    b.cyl(P(-11.2, 15.0, 4.6), "x", .85, .4, M.STEEL, sides=8, name="pulley")
    b.cyl(P(-11.2, 10.6, 0), "x", 1.7, .5, M.DARKMETAL, sides=12, name="crankpulley")
    b.cyl(P(-11.6, 17.6, 0), "x", 3.4, .3, M.PLASTIC_BLACK, sides=12, name="fan")
    b.path([P(-11.2, 15.9, 4.8), P(-11.2, 17.9, .6), P(-11.2, 9.0, -.9), P(-11.2, 9.1, .8), P(-11.2, 14.2, 5.0)], .36, M.RUBBER, name="belt")
    b.path([P(-9.8, 12.4, -3.4), P(-11.4, 11.6, -3.9), P(-13.8, 13.2, -3.9)], 1.2, HOSE, round_=True, name="lowerhose")
    b.cyl(P(-13.0, 12.7, -3.9), (.83, -.55, 0), .72, .3, M.STEEL, sides=8, name="hoseclip")


def driveline(b):
    # front bolster with the radiator on it
    bx(b, -17.4, -11.6, 9.4, 12.6, -3.3, 3.3, CASTING, name="bolster")
    b.beam(P(-17.2, 10.2, 0), P(-11.6, 8.6, 0), 5.0, 1.8, CASTING, name="bolsterfoot")
    bx(b, -16.6, -13.6, 12.5, 17.4, -4.1, 4.1, M.BLACKMETAL, name="radiator")
    for s in (-1, 1):
        bolts(b, [P(x, 11.0, s * 3.35) for x in (-16.4, -12.6)], r=.34)
    # clutch housing, flanged to the engine and to the gearbox; ribs along the gearbox
    bx(b, 3.0, 8.8, 7.4, 16.6, -3.9, 3.9, CASTING, name="bellhousing")
    bx(b, 2.8, 3.6, 7.0, 17.0, -4.3, 4.3, IRON, name="flange")
    bx(b, 8.6, 9.4, 7.0, 16.8, -4.3, 4.3, IRON, name="flange")
    for s in (-1, 1):
        for x in (3.75, 8.45):
            bolts(b, [P(x, y, s * 4.1) for y in (8.2, 11.8, 15.4)], r=.24, t=.3)
        bx(b, 5.0, 7.4, 10.0, 14.0, *sorted((s * 3.85, s * 4.15)), M.DARKMETAL, name="clutchcover")
    bx(b, 9.4, 27.0, 7.8, 15.4, -3.3, 3.3, CASTING, name="gearbox")
    bx(b, 9.4, 27.0, 15.2, 15.9, -3.7, 3.7, CASTING, name="gearboxlid")
    for y in (9.2, 13.4):
        bx(b, 9.3, 18.6, y - .3, y + .3, -3.6, 3.6, CASTING, name="rib")
    b.cyl(P(14.0, 11.3, 0), "z", .8, 7.2, M.STEEL, sides=8, name="plug")
    b.cyl(P(RX, RR, 0), "z", 2.6, 14.0, CASTING, sides=12, name="axlehousing")
    b.cyl(P(RX, RR, 5.2), "z", 3.5, 2.2, CASTING, sides=16, sym=True, name="finaldrive")
    b.radial(P(RX, RR, 0), "z", 8, lambda g: [g.box(P(RX - .3, RR + 2.75, s * 6.4 - .2), P(RX + .3, RR + 3.35, s * 6.4 + .2), M.STEEL, name="bolt") for s in (-1, 1)])
    b.cyl(P(RX, RR, 8.4), "z", 1.5, 4.0, M.DARKMETAL, sides=8, sym=True, name="halfshaft")
    # suitcase weights: a slab each, hung on the bracket by its top, with an open grip
    bx(b, -20.0, -17.2, 13.0, 13.8, -5.2, 5.2, IRON, name="weightrail")
    for h in (-4.05, -1.35, 1.35, 4.05):
        w = 1.2
        b.beam(P(-20.5, 11.0, h), P(-17.8, 11.0, h), 2 * w, 5.4, WEIGHT, name="weight")
        bx(b, -20.1, -18.0, 7.6, 8.4, h - w + .08, h + w - .08, WEIGHT, name="weightfoot")
        for x in (-20.5, -18.5):
            bx(b, x, x + .7, 13.6, 14.7, h - .5, h + .5, WEIGHT, name="gripleg")
        bx(b, -20.5, -17.8, 14.6, 15.1, h - .5, h + .5, WEIGHT, name="weightgrip")


# ---------------------------------------------------------------- bonnet

X0, X1 = -17.4, 7.2
PROF = ((17.0, 4.9), (23.6, 4.9), (25.4, 4.1), (26.2, 2.4))      # straight sides, a rounded shoulder, a slightly crowned top


def section(x, dy=0.0, dx=0.0, k=1.0, grow=0.0):
    return [P(x + dx * (y - 17) / 9, y + (dy + grow) * (y > 18), h * k + grow) for y, h in PROF]


def bonnet(b, on):
    x0, x1 = X0, X1
    n = len(PROF)
    F, R = section(x0, -.5, 1.0, .97), section(x1, .4)             # the nose leans back
    V = F + R
    K.skin(b, V, [(0, 1, n + 1, n)], SIDE, out=(0, 0, 1), back=DARK, name="side", rimmat=BODY)
    W = [np.array([p[0], p[1], 16 - p[2]]) for p in V]
    K.skin(b, W, [(0, 1, n + 1, n)], SIDE, out=(0, 0, -1), back=DARK, name="sider", rimmat=BODY)
    m = n - 1
    T = V[1:n] + W[1:n][::-1] + V[n + 1:] + W[n + 1:][::-1]
    K.skin(b, T, [(i, i + 1, 2 * m + i + 1, 2 * m + i) for i in range(2 * m - 1)], NOSE, out=lambda c: (0, 1, (c[2] - 8) * .35), back=DARK, name="top", flat=False)
    # hinge down the middle, latches, the edge that stiffens the side
    b.beam(P(x0 + 1.5, 25.75, 0), P(x1 - .3, 26.65, 0), .5, .3, BODY.but(name="hinge", wear=.02), name="hinge")
    b.beam(P(x0 + 1.5, 25.88, 0), P(x1 - .3, 26.78, 0), .2, .2, TUBE, name="hingepin")
    for x in (-13.4, 3.8):
        bx(b, x - .32, x + .32, 17.2, 18.5, 4.85, 5.12, TUBE, sym=True, name="latch")
        b.cyl(P(x, 18.4, 5.15), "z", .36, .3, TUBE, sides=8, sym=True, name="latchknob")
    bx(b, 2.8, x1 - .2, 17.2, 24.0, -4.2, 4.2, DARK, name="bulkhead")

    # nose: mesh well behind the bars, a frame round it, the name on the brow
    K.skin(b, [P(x0 + .5, 14.8, 4.5), P(x0 + .5, 14.8, -4.5), P(x0 + 1.4, 24.6, -4.5), P(x0 + 1.4, 24.6, 4.5)], [(0, 1, 2, 3)], MESH, out=(-1, 0, 0), back=DARK, name="mesh", rim=False)
    for h in np.linspace(-3.75, 3.75, 8):
        b.beam(P(x0 + .1, 15.0, h), P(x0 + 1.0, 24.4, h), .38, .5, RIM, up=(-1, 0, 0), name="bar")
    for y in (18.2, 21.4):
        b.beam(P(x0 + .3 + (y - 14.8) * .092, y, -4.4), P(x0 + .3 + (y - 14.8) * .092, y, 4.4), .3, .3, DARK, name="crossbar")
    b.beam(P(x0 - .25, 14.6, 0), P(x0 + .8, 25.0, 0), .8, .6, NOSE, up=(-1, 0, 0), name="spine")
    b.beam(P(x0 + .1, 14.6, 4.62), P(x0 + 1.1, 24.6, 4.62), .75, 1.2, NOSE, up=(-1, 0, 0), sym=True, name="surround")
    bx(b, x0 - .35, x0 + 1.1, 13.9, 15.1, -5.0, 5.0, NOSE, name="chin")
    # brow in three pieces so that it follows the rounded shoulders
    bx(b, x0 + .35, x0 + 1.7, 24.1, 25.95, -2.7, 2.7, NOSE, name="brow")
    for s in (-1, 1):
        b.beam(P(x0 + 1.0, 25.0, s * 2.5), P(x0 + 1.0, 24.0, s * 4.75), 1.3, 1.7, NOSE, name="browside", ext=.1)
    badge = M.WHITE.but(name="badge", color=(24, 25, 29), asym=True, dirt=.2, density=8,
                        pattern=lambda c: np.where(M.stamp(M.text_mask("FALX"), (0, 25.65, 8 - 15 * .24 / 2), (0, 0, 1), (0, -1, 0), .24)(c)[:, None], (232., 232., 226.), np.full((len(c.P), 3), np.nan)))
    bx(b, x0 + .1, x0 + .4, 24.45, 25.8, -2.3, 2.3, badge, name="badge")
    bx(b, x0 + .2, x0 + .37, 24.3, 25.95, -2.45, 2.45, TUBE, name="badgeframe")

    # head lamps: a drawn bucket with a bright bezel, on an arm that rises from the bonnet's lower corner
    for s in (-1, 1):
        c = lambda x, y=21.9: P(x, y, s * 7.4)
        b.path([P(x0 + 3.4, 18.4, s * 4.8), P(x0 + 3.4, 18.5, s * 6.4), P(x0 + 3.0, 19.3, s * 7.4), P(x0 + 3.0, 20.6, s * 7.4)], .7, ENAMEL, round_=True, name="lampstalk")
        bx(b, x0 + 2.6, x0 + 4.2, 17.6, 19.2, *sorted((s * 4.85, s * 5.15)), ENAMEL, name="lampfoot")
        for x, r, t in ((2.0, 1.85, .9), (2.75, 1.66, .8), (3.4, 1.25, .7), (3.85, .7, .5)):
            b.cyl(c(x0 + x), "x", r, t, BUCKET, sides=16, name="lampbucket")
        b.ring(c(x0 + 1.55), "x", 2.0, .32, .5, M.CHROME, sides=16, name="bezel")
        disc(b, c(x0 + 1.42), "x", 1.76, .2, M.LAMP, name="lens", density=8)
        disc(on, c(x0 + 1.32), "x", 1.76, .2, M.LAMP_ON, name="lenson", density=8)

    # stack: clamp, silencer with drawn-in ends, tail pipe and flap
    sx, sh = STACK
    b.cyl(P(sx, 26.55, sh), "y", 1.5, .4, M.DARKMETAL, sides=12, name="grommet")
    b.tube(P(sx, 26.0, sh), P(sx, 30.0, sh), .72, M.EXHAUST, sides=8, name="stacklow")
    b.cyl(P(sx, 28.0, sh), "y", .95, .5, M.STEEL, sides=8, name="clamp")
    b.cyl(P(sx, 29.7, sh), "y", 1.1, .7, M.EXHAUST, sides=12, name="cone")
    b.tube(P(sx, 29.9, sh), P(sx, 35.9, sh), 1.45, M.EXHAUST, sides=12, name="silencer")
    for y in (30.3, 35.5):
        b.cyl(P(sx, y, sh), "y", 1.55, .3, M.EXHAUST.but(name="seam", color=(124, 112, 102)), sides=12, name="seam")
    b.cyl(P(sx, 36.1, sh), "y", 1.1, .7, M.EXHAUST, sides=12, name="cone")
    b.tube(P(sx, 36.0, sh), P(sx, 42.4, sh), .72, M.EXHAUST, sides=8, cap=BORE, name="stack")
    b.cyl(P(sx, 42.1, sh), "y", .84, .5, M.DARKMETAL, sides=8, name="lip", caps=False)
    b.beam(P(sx + .75, 42.5, sh), P(sx - .15, 43.75, sh), 1.5, .2, M.DARKMETAL, name="flap")
    b.beam(P(sx + .7, 42.4, sh), P(sx + 1.6, 42.0, sh), .5, .5, M.DARKMETAL, name="flapweight")
    # air cleaner: pipe, dust bowl with its band, cap with a wing nut
    ax, ah = -11.4, 2.2
    b.cyl(P(ax, 26.2, ah), "y", 1.1, .4, M.DARKMETAL, sides=12, name="grommet")
    b.tube(P(ax, 25.6, ah), P(ax, 29.8, ah), .7, ENAMEL, sides=8, name="intake")
    b.cyl(P(ax, 29.75, ah), "y", 1.15, .5, ENAMEL, sides=12, name="bowlfoot")
    b.cyl(P(ax, 30.9, ah), "y", 1.5, 1.9, M.GLASS.but(name="bowl", color=(166, 150, 112), alpha=None, pattern=lambda c: np.where(c.P[:, 1] < 30.7, .78, 1.12)), sides=12, name="bowl")
    b.cyl(P(ax, 31.95, ah), "y", 1.75, .4, ENAMEL, sides=12, name="bowlcap")
    b.cyl(P(ax, 32.3, ah), "y", 1.2, .4, ENAMEL, sides=12, name="bowlcap")
    bx(b, ax - .2, ax + .2, 32.4, 32.95, ah - .5, ah + .5, M.STEEL, name="wingnut")
    # caps of the radiator and the tank
    for x, y, r in ((-15.0, 26.05, .95), (4.0, 26.75, 1.15)):
        b.cyl(P(x, y, 0), "y", r * .75, .5, TUBE, sides=8, name="capneck")
        b.cyl(P(x, y + .45, 0), "y", r, .5, M.STEEL.but(name="cap", pattern=None), sides=12, name="cap")
        b.beam(P(x, y + .75, -r * .7), P(x, y + .75, r * .7), .35, .3, TUBE, name="capgrip")


# ---------------------------------------------------------------- driver's place

def cockpit(b, v):
    # the dash carries the bonnet's section on a little larger, its back wall takes the instruments
    n = len(PROF)
    F, R = section(X1 - .5, .4, grow=.22), section(9.4, .4, grow=.22)
    F[0], R[0] = P(X1 - .5, 16.0, 5.12), P(9.4, 16.0, 5.12)
    half, back_ = F, R
    loop = lambda S: S + [np.array([p[0], p[1], 16 - p[2]]) for p in S][::-1]
    V = loop(half) + loop(back_)
    k = 2 * n
    K.skin(b, V, [(i, i + 1, k + i + 1, k + i) for i in range(k - 1)], BODY, out=lambda c: (0, max(0, c[1] - 22), (c[2] - 8)), back=DARK, name="cowl", flat=False, th=.3)
    K.poly(b, loop(back_), BODY, out=(1, 0, 0), back=DARK, name="dashwall", th=.3)
    panel = M.Mat("panel", (26, 28, 32), grain=.02, edge=.12, dirt=.2)
    bx(b, 9.3, 9.62, 21.2, 25.6, -3.8, 3.8, panel, name="panel")

    def dial(a0, h):
        c0 = P(0, 23.7, h)

        def f(c):
            z, y = -(c.P[:, 2] - c0[2]), c.P[:, 1] - c0[1]
            r, a = np.hypot(z, y), np.degrees(np.arctan2(y, z))
            o = np.full((len(z), 3), (20., 22., 26.))
            o[(r > .72) & (r < 1.0) & ((a + 45) % 30 < 11) & (a > -50) | (r > .72) & (r < 1.0) & (a < -130) & ((a + 45) % 30 < 11)] = (222, 224, 220)
            u = math.radians(a0)
            t = z * math.cos(u) + y * math.sin(u)
            o[(np.abs(-z * math.sin(u) + y * math.cos(u)) < .1) & (t > -.15) & (t < .8)] = (240, 98, 44)
            return o
        return M.Mat(f"dial{h}", (20, 22, 26), pattern=f, grain=0, edge=0, dirt=0, glow=70, density=12)
    for h, r, a in ((-2.45, .95, 120), (0, 1.3, 60), (2.45, .95, 95)):
        b.ring(P(9.7, 23.7, h), "x", r + .22, .26, .3, M.CHROME, sides=12, name="dialring")
        disc(b, P(9.72, 23.7, h), "x", r + .06, .1, dial(a, h), name="dial")
    for h, m in ((-2.4, M.STEEL), (-1.2, paint("knob", "accent", dirt=0)), (1.2, M.STEEL), (2.4, M.STEEL)):
        b.cyl(P(9.8, 21.9, h), "x", .32, .5, m, sides=8, name="switch")

    c = P(HAND[0] - 3.5, HAND[1] + 2.0, 0)
    q = v.group("SteeringWheel", c, rest=(-90, 58, 0))
    ax = q.R @ np.array([0, 0, 1.0])
    q.ring(c, ax, 4.4, .55, .6, M.GRIP.but(name="wheelrim", pattern=None, color=(34, 34, 38)), sides=20, name="rim")
    up, side = np.array([-ax[1], ax[0], 0]), np.array([0, 0, 1.0])
    for d in (up, -.5 * up + .866 * side, -.5 * up - .866 * side):
        q.beam(c + d * .5 - ax * .4, c + d * 4.05, .5, .22, TUBE, up=ax, name="spoke")
    q.cyl(c - ax * .2, ax, 1.0, .7, BLK, sides=12, name="boss")
    q.cyl(c + ax * .2, ax, .5, .25, M.CHROME, sides=8, name="bosscap")
    b.tube(c - ax * .4, c - ax * 5.2, .55, ENAMEL, sides=8, name="column")
    b.tube(c - ax * 2.9, c - ax * 3.7, .85, ENAMEL, sides=8, name="columnboss")
    b.beam(c - ax * 1.6 - side * .3, c - ax * 1.2 - side * 2.6 + up * .4, .28, .28, M.STEEL, name="throttle")
    b.cyl(c - ax * 1.2 - side * 2.8 + up * .4, "z", .42, .7, paint("knob", "accent", dirt=0), sides=8, name="throttleknob")
    # gear lever in its boot, hydraulics lever in a quadrant, pedals, foot plates with a turned-up front
    b.cyl(P(13.0, 16.1, -.8), "y", 1.1, .8, M.RUBBER, sides=8, name="boot")
    b.cyl(P(13.15, 16.7, -.82), "y", .7, .7, M.RUBBER, sides=8, name="boot")
    b.path([P(13.2, 16.6, -.8), P(13.6, 18.8, -.9), P(15.0, 21.4, -1.0)], .38, TUBE, round_=True, name="gearlever")
    b.cyl(P(15.1, 21.8, -1.0), "y", .65, 1.0, BLK, sides=12, name="gearknob")
    bx(b, 21.4, 26.0, 15.8, 18.2, -6.2, -5.8, ENAMEL, name="quadrant")
    b.beam(P(24.2, 16.4, -6.4), P(21.2, 21.8, -6.4), .35, .5, TUBE, up=(1, 0, 0), name="hydlever")
    b.cyl(P(21.0, 22.2, -6.4), "y", .6, 1.1, paint("knob", "accent", dirt=0), sides=8, name="hydknob")
    side_ = {f: PLATE_EDGE for f in ("north", "south", "east", "west", "down")}
    bx(b, 8.9, 18.6, 10.7, 11.15, 3.3, 9.0, PLATE, sym=True, name="footplate", face_mats=side_)
    b.beam(P(9.0, 10.95, 6.15), P(7.6, 12.3, 6.15), 5.7, .45, PLATE, sym=True, name="footfront", face_mats=side_)
    bx(b, 8.9, 18.6, 10.1, 10.75, 8.6, 9.05, PLATE_EDGE, sym=True, name="footlip")
    for x in (10.6, 16.0):
        b.beam(P(x, 9.4, 3.2), P(x, 10.4, 8.6), 1.0, .6, SUB, sym=True, name="footbracket")
    for h, w in ((-5.6, 1.4), (-7.4, 1.4), (5.8, 1.7)):
        b.beam(P(11.4, 11.0, h), P(10.3, 13.9, h), .4, .4, M.DARKMETAL, up=(1, 0, 0), name="pedalarm")
        b.beam(P(9.9, 13.5, h), P(10.9, 15.0, h), w, .35, M.RUBBER, up=(1, -.6, 0), name="pedal")
        b.beam(P(9.8, 13.35, h), P(10.8, 14.85, h), w + .2, .2, M.DARKMETAL, up=(1, -.6, 0), name="pedalplate")

    # pan seat on a leaf spring with a damper coil
    sx, sy = SEAT
    seat = paint("pan", dirt=.6, wear=.03)
    pad = M.SEAT.but(name="seatpad", pattern=None, color=(52, 48, 46))
    b.beam(P(27.4, 15.6, 0), P(28.4, 17.6, 0), 2.0, .45, TUBE, up=(1, 0, 0), name="spring", ext=.1)
    b.beam(P(28.4, 17.6, 0), P(22.6, 19.2, 0), 2.0, .45, TUBE, name="spring", ext=.1)
    b.coil(P(24.6, 15.8, 0), P(24.6, 19.4, 0), .9, .32, 4, M.SPRING, name="seatcoil")
    b.cyl(P(24.6, 15.95, 0), "y", 1.15, .3, M.DARKMETAL, sides=8, name="springcup")
    bx(b, 23.2, 26.0, 19.0, 19.9, -1.6, 1.6, M.DARKMETAL, name="seatbracket")
    b.beam(P(28.6, sy - 1.2, 0), P(21.4, sy - .9, 0), 7.6, .8, seat, name="pan")
    b.beam(P(21.6, sy - .9, 0), P(20.3, sy - 1.3, 0), 6.6, .75, seat, name="panlip")
    for s in (-1, 1):
        b.beam(P(28.4, sy - .55, s * 4.15), P(21.4, sy - .35, s * 4.15), .7, 1.5, seat, name="panside", roll=0)
    b.beam(P(27.7, sy - .45, 0), P(21.2, sy - .2, 0), 7.2, .8, pad, name="pad")
    # back: rounded corners, a wrapped edge, a pad in front
    d = np.array([1.4, 6.0, 0]) / math.hypot(1.4, 6.0)
    o = P(28.6, sy - 1.1, 0)
    pts = [o + d * a + np.array([0, 0, h]) for a, h in ((0, 4.2), (4.0, 4.4), (5.6, 3.5), (6.1, 1.8), (6.1, -1.8), (5.6, -3.5), (4.0, -4.4), (0, -4.2))]
    K.poly(b, pts, seat, out=(1, -.2, 0), back=seat, name="panback", th=.6, ew=.6)
    b.beam(o + d * 1.4 + [-.75, .1, 0], o + d * 5.2 + [-.75, .1, 0], 6.8, .7, pad, up=(-1, 0, 0), name="padback")


# ---------------------------------------------------------------- fenders, lamps, roll bar

def fenders(b, on, brake):
    r0, h0, h1 = RR + 1.6, 9.0, 15.95
    n = 13
    an = [math.radians(18 + 142 * k / (n - 1)) for k in range(n)]                # from behind over the top to the front

    def pt(r, a, h):
        return P(RX + r * math.cos(a), RR + r * math.sin(a), h)
    rows = ((r0, h0), (r0 + .15, h1 - 1.0), (r0 - .25, h1 - .15), (r0 - .85, h1))
    V = [pt(r, a, h) for r, h in rows for a in an]
    K.skin(b, V, K.grid(len(rows), n), paint("fender", density=5, wear=.02), out=lambda c: (c[0] - RX, c[1] - RR, max(0, c[2] - 8 - 14.6) * 9), back=ENAMEL, sym=True, name="fender",
           th=.3, ew=.3, crease=30, flat=False)
    # a pressed rib in the second colour, geometry so that its edges stay straight
    rib = paint("fenderrib", "secondary", wear=0, seamless=True)
    hr = 12.5
    rr = r0 + .15 * (hr - h0) / (h1 - 1 - h0) + .1
    for a0, a1 in zip(an[:-1], an[1:]):
        am = (a0 + a1) / 2
        b.beam(pt(rr, a0, hr), pt(rr, a1, hr), 1.1, .34, rib, up=(math.cos(am), math.sin(am), 0), sym=True, name="rib", ext=.04)
    # inner wall down to the axle housing
    a_, q = [pt(r0 - .15, a, h0 + .02) for a in an], len(an)
    W = a_ + [P(RX + 7.5, RR + 2.6, h0), P(RX, RR + 3.6, h0), P(RX - 7.5, RR + 2.6, h0)]
    c_ = q + 1
    K.skin(b, W, [(k, k + 1, c_) for k in range(2, q - 3)] + [(0, 1, q), (1, 2, q), (2, c_, q), (q - 3, q - 2, q + 2), (q - 2, q - 1, q + 2), (q - 3, q + 2, c_)], BODY,
           out=(0, 0, -1), back=ENAMEL, sym=True, name="fenderwall", th=.3, flat=False)
    for x in (16.8, 26.6):
        b.beam(P(x, 14.6, 5.4), P(x, 17.4, 9.0), 1.6, .6, SUB, sym=True, name="fenderstay")
    # grab handles
    b.path([P(19.2, 25.7, 9.5), P(19.4, 27.0, 9.5), P(20.0, 27.4, 9.5), P(24.4, 27.4, 9.5), P(25.0, 27.0, 9.5), P(25.2, 25.5, 9.5)], .5, ENAMEL, round_=True, sym=True, name="handle")
    # tail lamps on a bracket that stands on the fender
    a = math.radians(34)
    x, y = RX + (r0 + .3) * math.cos(a), RR + (r0 + .3) * math.sin(a)
    for s in (-1, 1):
        h = s * 13.9
        b.beam(P(x - .9, y - .3, h), P(x + .3, y + .3, h), 1.6, .5, SUB, name="tailbracket")
        bx(b, x - .5, x + 1.0, y - 1.3, y + 1.5, h - 1.15, h + 1.15, ENAMEL, name="tailbox")
        b.beam(P(x - .7, y + 1.55, h), P(x + 1.3, y + 1.45, h), 2.5, .25, ENAMEL, name="tailhood")
        C.lamp(b, on, P(x + 1.05, y + .75, h), 1.7, 1.0, depth=.3, face="east", lens=M.TAIL, lens_on=M.TAIL_ON, bezel=.12)
        C.lamp(b, brake, P(x + 1.05, y - .5, h), 1.7, 1.0, depth=.3, face="east", lens=M.TAIL, lens_on=M.BRAKE_ON, bezel=.12)


def stern(b, on):
    # roll bar: two posts braced to the axle, a rounded top, a cross bar with a work lamp and the triangle of slow machines
    y0, y1, hb = 14.0, 43.6, 7.4
    path = [P(31.0, y0, hb), P(31.0, y1 - 2.4, hb), P(31.0, y1 - .7, hb - .75), P(31.0, y1, hb - 2.4)]
    for s in (-1, 1):
        q = [np.array([p[0], p[1], 8 + s * (p[2] - 8)]) for p in path]
        b.beam(q[0], q[1], 1.4, 1.5, ROPS, name="rollpost", up=(1, 0, 0), ext=.05)
        b.beam(q[1], q[2], 1.4, 1.46, ROPS, name="rollcorner", up=(1, 0, 0), ext=.22)
        b.beam(q[2], q[3], 1.4, 1.48, ROPS, name="rollcorner", up=(1, 0, 0), ext=.22)
        bx(b, 29.5, 32.5, y0 - .8, y0 + .1, s * hb - 1.5, s * hb + 1.5, ROPS, name="rollfoot")
        for x in (29.9, 32.1):
            bolts(b, [P(x, y0 + .2, s * hb + k) for k in (-1.1, 1.1)], r=.24, axis="y")
        b.beam(P(30.4, 20.6, s * hb), P(26.8, 14.8, s * hb), .9, .9, ROPS, up=(1, 0, 0), name="brace")
        b.beam(P(29.6, 13.6, s * hb), P(24.4, 13.6, s * 6.2), 1.6, .9, SUB, name="rollarm")
    b.beam(P(31.0, y1, -hb + 2.4), P(31.0, y1, hb - 2.4), 1.5, 1.4, ROPS, name="rolltop")
    bx(b, 29.4, 30.8, 13.2, 14.4, -hb - .4, hb + .4, SUB, name="rollbase")
    b.tube(P(31.0, 34.0, -hb), P(31.0, 34.0, hb), .5, ROPS, sides=8, name="crossrail")
    b.path([P(31.0, y1 - .6, -4.4), P(31.6, 41.6, -4.4)], .5, M.DARKMETAL, name="worklampstay")
    C.lamp(b, None, P(32.5, 41.0, -4.4), 2.2, 1.6, depth=.9, face="east", housing=ENAMEL)
    b.cyl(P(31.5, 41.0, -4.4), "x", .7, .5, ENAMEL, sides=8, name="worklampback")
    # triangle: orange plate in a red border
    tri = [P(32.05, y, h) for y, h in ((30.0, -3.5), (30.0, 3.5), (31.0, 4.2), (37.0, .75), (37.0, -.75), (31.0, -4.2))]      # corners cut off, as on the real plate
    plate = M.Mat("slow", (240, 118, 26), grain=.03, edge=0, dirt=.3, glow=40)
    red = M.Mat("slowrim", (196, 28, 24), grain=.03, edge=.06, dirt=.3, glow=30)
    K.poly(b, tri, plate, out=(1, 0, 0), back=M.DARKMETAL, name="triangle", th=.2, ew=.9, rimmat=red)
    bx(b, 31.3, 31.9, 32.6, 35.0, -.5, .5, M.DARKMETAL, name="trianglestay")

    # rear cover with the hydraulic couplers, three-point linkage carried high, PTO stub under its shield, draw bar with the ball
    bx(b, 26.8, 28.8, 8.6, 15.2, -3.4, 3.4, CASTING, name="rearcover")
    bolts(b, [P(28.85, y, h) for y in (9.2, 14.6) for h in (-2.8, 2.8)], r=.26, axis="x")
    bx(b, 27.0, 30.0, 15.0, 17.2, -3.0, 3.0, CASTING, name="liftcase")
    b.cyl(P(28.4, 16.3, 0), "z", .85, 8.4, M.DARKMETAL, sides=8, name="liftshaft")
    for h, m in ((2.0, M.Mat("capred", (176, 40, 32), dirt=.4)), (3.0, M.Mat("capblue", (44, 84, 150), dirt=.4))):
        b.cyl(P(29.0, 13.4, h), "x", .4, .9, M.STEEL, sides=8, name="coupler")
        b.cyl(P(29.5, 13.4, h), "x", .46, .4, m, sides=8, name="couplercap")
    for s in (-1, 1):
        a, c = P(27.6, 9.4, s * 4.2), P(35.0, 10.4, s * 5.5)
        b.cyl(a, "z", .8, 1.2, M.DARKMETAL, sides=8, name="linkpin")
        b.beam(a, c, .7, 1.25, IRON, name="lowerlink")
        b.cyl(P(35.5, 10.47, s * 5.6), "z", 1.0, .75, IRON, sides=12, name="linkeye")
        b.cyl(P(35.5, 10.47, s * 5.6), "z", .6, 1.1, M.STEEL, sides=8, name="linkball")
        b.beam(P(28.4, 16.3, s * 4.4), P(32.6, 17.6, s * 4.9), .7, 1.1, IRON, name="liftarm", ext=.25)
        b.tube(P(32.5, 17.4, s * 4.95), P(32.1, 10.2, s * 5.0), .32, M.STEEL, sides=8, name="liftrod")
        b.tube(P(32.4, 15.2, s * 4.96), P(32.25, 12.6, s * 4.99), .52, M.DARKMETAL, sides=8, name="turnbuckle")
        b.beam(P(32.2, 9.9, s * 3.8), P(27.8, 8.8, s * 2.4), .3, .3, M.DARKMETAL, name="checkchain")
    b.beam(P(29.8, 15.6, 0), P(30.7, 16.2, 0), 1.4, 1.0, IRON, name="toplinklug", ext=.2)
    b.cyl(P(30.6, 16.1, 0), "z", .35, 2.0, M.STEEL, sides=8, name="toplinkpin")
    b.cyl(P(29.4, 10.6, 0), "x", .75, 1.6, M.STEEL, sides=8, name="ptostub")
    b.cyl(P(28.9, 10.6, 0), "x", 1.2, .5, CASTING, sides=12, name="ptoseal")
    bx(b, 28.7, 31.0, 12.1, 12.5, -1.7, 1.7, GUARD, name="ptoshield")
    for s in (-1, 1):
        b.beam(P(28.7, 12.2, s * 1.65), P(31.0, 12.2, s * 1.65), .3, .5, GUARD, name="ptoshield")
        b.beam(P(28.7, 11.5, s * 1.85), P(30.4, 11.5, s * 1.85), .3, 1.1, GUARD, name="ptoshield")
    bx(b, 16.0, 29.0, 6.6, 7.8, -1.4, 1.4, IRON, name="drawbarhanger")
    tow_ball(b, 39.0, (28.0, 34.4), 6.2)
    # tool box with a hasp on the left, battery box on the right
    bx(b, 10.2, 15.2, 12.0, 14.9, 3.5, 5.3, BODY, name="toolbox")
    bx(b, 10.05, 15.35, 14.8, 15.3, 3.45, 5.45, BODY, name="toollid")
    bx(b, 12.3, 13.1, 14.0, 15.1, 5.4, 5.65, TUBE, name="toolcatch")


# ---------------------------------------------------------------- front axle

def front(v, b):
    # rocking beam with king pins; each wheel on its own post that slides a little, a tie rod that follows both
    b.beam(P(FX, 8.3, 0), P(FX, 7.9, 6.4), 2.2, 1.9, IRON, up=(0, 1, 0), sym=True, name="beam")
    bx(b, FX - 1.6, FX + 1.6, 7.2, 9.7, -2.2, 2.2, IRON, name="beamhub")
    b.cyl(P(FX, 8.6, 0), "x", 1.0, 4.4, M.STEEL, sides=8, name="beampivot")
    b.beam(P(FX + .8, 7.4, 5.2), P(3.2, 8.0, 3.4), .75, .75, IRON, sym=True, name="radiusrod")
    s = v.group("SuspFL", P(FX, FR, 7.4))
    s.tube(P(FX, 5.0, 7.4), P(FX, 11.2, 7.4), .62, M.STEEL, sides=8, name="kingpin")
    s.cyl(P(FX, 11.3, 7.4), "y", .85, .5, M.DARKMETAL, sides=8, name="kingcap")
    b.cyl(P(FX, 8.2, 7.4), "y", 1.25, 3.2, IRON, sides=12, sym=True, name="kingboss")
    k = s.group("SteerFL", P(FX, FR, 7.4))
    bx(k, FX - .8, FX + .8, 5.2, 6.5, 6.6, 8.6, IRON, name="knuckle")
    k.cyl(P(FX, FR, 8.6), "z", .9, 1.6, IRON, sides=8, name="stub")
    k.beam(P(FX, 6.0, 7.2), P(FX + 3.4, 6.0, 6.6), .7, .6, IRON, name="steerarm")
    k.cyl(P(FX + 3.4, 6.2, 6.6), "y", .5, .8, M.STEEL, sides=8, name="joint")
    c = P(FX, FR, FH)
    w = k.group("WheelFL", c)
    rib_wheel(w, c, FR, 3.2, 3.7)
    v.mirror(s, lambda n: n.replace("FL", "FR"))
    t = v.group("TieRod", P(FX + 3.4, 6.4, 0))
    t.tube(P(FX + 3.4, 6.4, -6.6), P(FX + 3.4, 6.4, 6.6), .34, M.STEEL, sides=8, name="tierod")
    for h in (-5.4, 5.4):
        t.cyl(P(FX + 3.4, 6.4, h), "z", .5, 1.2, M.DARKMETAL, sides=8, name="tierodend")


def tie_susp(s, d):
    """The tie rod's end goes along with its wheel, the other one stays."""
    side = 1 if s == "FL" else -1
    return dict(off=(0, d / 2, 0), rot=(-side * math.degrees(math.atan(d / 13.2)), 0, 0))


def build():
    v = Vehicle("tractor")
    b = v.group("Body", (8, 0, 8))
    on, brake = b.group("LightsOn", P(-15, 22, 0)), b.group("BrakeOn", P(33, 20, 0))
    engine(b)
    driveline(b)
    bonnet(b, on)
    cockpit(b, v)
    fenders(b, on, brake)
    stern(b, on)
    front(v, b)
    c = P(RX, RR, RH)
    r = v.group("WheelRL", c)
    farm_wheel(r, c, RR, 5.6, 7.0, 16, lug=1.15, bar=1.15)
    v.mirror(r, lambda n: n.replace("RL", "RR"))
    for s in ("FL", "FR"):
        v.susp("susp" + s.lower(), TRAVEL, lambda d, s=s: {"Susp" + s: dict(off=(0, d, 0)), "TieRod": tie_susp(s, d)})
    v.steer({"SteerFL": (0, LOCK, 0), "SteerFR": (0, LOCK, 0), "SteeringWheel": (0, 0, 150)})
    a = 3.4 * math.sin(math.radians(LOCK))
    for f, k in ((0, 1), (20, -1)):                                         # the steering arms push the tie rod sideways
        v.anims[-1]["keyframes"][f // 20]["elements"]["TieRod"] = dict(offsetX=round(-3.4 * (1 - math.cos(math.radians(LOCK))), 4), offsetY=0, offsetZ=round(k * a, 4))
    v.anims[-1]["keyframes"].insert(1, {"frame": 10, "elements": {n: dict.fromkeys(e, 0) for n, e in v.anims[-1]["keyframes"][0]["elements"].items()}})
    v.spin("wheelspinfront", ["WheelFL", "WheelFR"])
    v.spin("wheelspinrear", ["WheelRL", "WheelRR"])
    v.toggle("lights", "LightsOn")
    v.toggle("brake", "BrakeOn")
    return v, dict(width=1024, density=4.0, dirt=.6, dirt_height=14.0, isolate=("WheelFL", "WheelFR", "WheelRL", "WheelRR"))
