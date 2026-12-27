"""Boat trailer for motorboat.py: galvanised single-axle frame with a V drawbar, keel rollers, carpeted bunks, winch post and guide poles.

Points are P(x, y, h) as in _trailer.py. Axle x = 8, coupler at x = -46.4 (trailer.length 3.4), wheels 14.5 px out. The boat's own origin
(x = 8, keel y = 0) sits at x = 2.4, y = 8.0: a boat point (x, y) lies at (x + DX, y + DY) here."""
import math

import numpy as np

from vkit import mats as M
from vkit import skin as K
from vkit.shape import Vehicle

from . import motorboat as MB
from ._trailer import (AMBER, BLK, CAGE, P, SUB, TREADPLATE, ZINC, axle, coupler, finish, jockey, lamps, painted, plate, reflector, wood)
from . import _trailer as T

PX = 8 - 16 * 3.4                       # coupler
AX, WY, WH, WR, WW = 8.0, 5.2, 14.5, 5.2, 3.8
DX, DY = -5.6, 8.0
TRAVEL = .6                             # the fender lies low under the hull: less travel than the other trailers (vehicle.suspension.rear)
RAIL = 9.0                              # main rails, distance from the centre
X0, X1 = -15.0, 28.0                    # main rails, front and rear end
TAIL = 28.4                             # face of the light bar

GALV = M.Mat("zinc", (160, 165, 170), grain=.03, mottle=.09, edge=.16, dirt=.7, pattern=lambda c: .94 + .12 * np.round(M.vnoise(c.P * [.6, 1, .6], .9, 83) * 3) / 3)
GALVD = GALV.but(color=(136, 141, 147))
CARPET = M.Mat("carpet", (52, 56, 66), grain=.16, mottle=.10, edge=.05, dirt=.6)
ROLLER = M.RUBBER.but(name="rollerrubber", color=(44, 44, 48), dirt=.5)
YELLOW = M.Mat("polyroller", (214, 164, 40), grain=.05, edge=.14, dirt=.5)
WEB = M.Mat("belt", (40, 74, 140), pattern=lambda c: np.where((c.st.min(1) / .25) % 1 < .5, .84, 1.08), grain=.04, edge=.06, dirt=.3)
STRAP = MB.STRAP


def bottom(x, h):
    """Height of the hull's bottom above the ground at trailer x, h px from the centre."""
    c = MB.COLS[::-1]
    bx = [q[1][0] for q in c]
    ch, cy, ky = (float(np.interp(x - DX, bx, v)) for v in ([q[1][2] - 8 for q in c], [q[1][1] for q in c], [q[0][1] for q in c]))
    return DY + ky + (cy - ky) * h / ch


# ---------------------------------------------------------------- graphics

def side_gfx(c):
    x, y = c.P[:, 0], c.P[:, 1]
    g = np.zeros(len(x), int)
    if abs(c.n[2]) > .5:
        s = x - .6 * (y - 7.4)
        rear = x.mean() > 8
        for a, b, k in (((24.2, 26.0, 2), (23.0, 23.6, 3)) if rear else ((-12.6, -10.6, 2), (-10.0, -9.4, 3))):
            g[(s > a) & (s < b)] = k
        g[M.lettering("FALX", (19.3, 7.45) if rear else (-4.4, 7.45), .42)(c)] = 2
    return g


def post_gfx(c):
    g = np.zeros(len(c.P), int)
    y = c.P[:, 1]
    if abs(c.n[2]) > .5:
        g[((y - 1.0 * c.P[:, 0]) / 3.2) % 1 < .28] = 2
    return g


def sign_gfx(c):
    h, y = np.abs(c.P[:, 2] - 8), c.P[:, 1]
    g = np.where((h > 1.85) | (np.abs(y - 13.1) > 1.55), 6, 5)
    m = M.text_mask("42")
    g[M.stamp(m, (0, 13.1 + 1.1, 8 - m.shape[1] * .22), (0, 0, 1), (0, -1, 0), .44)(c)] = 6
    return g


SIDE = painted("sideplate", wear=.04, density=2 / .42 * 1.0, asym=True, graphics=side_gfx)
POST = painted("post", wear=.05, density=5, graphics=post_gfx, asym=True)


# ---------------------------------------------------------------- frame

def bolt(b, p, axis, r=.28, t=.22, mat=M.STEEL, sym=True):
    h = np.full(3, r)
    h["xyz".index(axis)] = t
    b.box(p - h, p + h, mat, name="bolt", sym=sym)


def frame(b):
    y0, y1 = 5.9, 8.9
    # main rails: channels with a painted plate on the outside, bent into the drawbar in front
    b.box(P(X0, y0, RAIL - .6), P(X1, y1, RAIL + .5), GALV, sym=True, name="rail")
    b.box(P(X0, y1 - .05, RAIL - .75), P(X1, y1 + .22, RAIL + .75), GALV, sym=True, name="flange")
    b.box(P(X0, y0 - .22, RAIL - .75), P(X1, y0 + .05, RAIL + .75), GALVD, sym=True, name="flange")
    for x0, x1 in ((-13.6, .2), (13.6, 27.0)):
        b.box(P(x0, y0 + .15, RAIL + .45), P(x1, y1 - .12, RAIL + .72), SIDE, sym=True, name="sideplate")
        for x in (x0 + .5, x1 - .5):
            bolt(b, P(x, y1 - .6, RAIL + .75), "z", .2, .14)
            bolt(b, P(x, y0 + .7, RAIL + .75), "z", .2, .14)
    # V drawbar: from the rails to the tongue; it runs down a little so that the bow stays clear
    a, e = P(X0 + .4, 7.2, RAIL - .1), P(-37.2, 6.8, .95)
    b.beam(a, e, 1.1, 2.0, GALV, sym=True, name="drawbar", ext=.3)
    b.beam(a + [0, 1.1, 0], e + [0, 1.08, 0], 1.5, .24, GALV, sym=True, name="drawflange", ext=.2)
    b.box(P(X0 - .7, 5.8, RAIL - .9), P(X0 + 1.3, 9.0, RAIL + .62), GALVD, sym=True, name="knuckle")
    for y in (6.6, 8.2):
        bolt(b, P(X0 + .3, y, RAIL + .66), "z", .26, .16)
    b.box(P(-37.6, 7.72, -2.1), P(-31.4, 8.0, 2.1), GALVD, name="gusset")
    b.box(P(-25.2, 6.0, -4.9), P(-23.9, 7.6, 4.9), GALV, name="cross")
    coupler(b, PX, -31.8)
    jockey(b, -40.2, 2.45)
    b.box(P(-41.1, 6.6, .9), P(-39.3, 7.6, 1.9), GALVD, name="jockeyplate")
    # cross members, each a shallow tube under the keel with uprights to the rails
    for x in (-13.6, -3.0, 13.8, 21.5):
        b.box(P(x - .65, 4.8, -RAIL + .5), P(x + .65, 6.2, RAIL - .5), GALV, name="cross")
        b.box(P(x - .85, 4.65, RAIL - .85), P(x + .85, 6.5, RAIL + .25), GALVD, sym=True, name="crossfoot")
        bolt(b, P(x, 5.5, RAIL + .3), "z", .26, .16)
    # axle: torsion tube, plates on the rails
    x = AX + T.ARM[0]
    b.box(P(x - .75, 5.2, -10.3), P(x + .75, 6.7, 10.3), GALVD, name="axletube")
    b.box(P(x - 1.7, 4.9, RAIL - 1.0), P(x + 1.7, 6.2, RAIL + 1.0), SUB, sym=True, name="axleplate")
    for d in (-1.2, 1.2):
        b.box(P(x + d - .22, 4.6, RAIL + .55), P(x + d + .22, 9.4, RAIL + .95), M.STEEL, sym=True, name="ubolt")
    # brake line and light cable along the left rail
    b.path([P(-30.0, 8.2, 2.9), P(X0 + .6, 9.0, RAIL - 1.1), P(X1 - .6, 8.6, RAIL - 1.0)], .26, M.RUBBER, name="cable")


def supports(b):
    """Keel rollers in brackets on the cross members and two carpeted bunks under the hull."""
    for x in (-24.5, -13.6, -3.0, 13.8, 21.5):
        yk = bottom(x, 0) - .37 if x > -20 else bottom(x, 0) - .5
        r = 1.05 if x > -20 else 1.3
        yc, top = yk - r, 6.2 if x > -20 else 7.6
        for h in (-1.95, 1.95):
            b.box(P(x - .55, top - .1, h - .16), P(x + .55, yc + .55, h + .16), GALVD, name="bracket")
        b.box(P(x - .6, top - .02, -2.1), P(x + .6, top + .2, 2.1), GALVD, name="bracketfoot")
        b.cyl(P(x, yc, 0), "z", .28, 4.6, M.STEEL, sides=8, name="axlepin")
        b.cyl(P(x, yc, 0), "z", r, 1.3, YELLOW, sides=12, name="keelroller")
        for s in (-1, 1):
            b.cyl(P(x, yc, s * 1.15), "z", r + .22, .95, YELLOW, sides=12, name="keelroller")
    # rear roller on the light beam
    x, yk = 27.0, bottom(27.0, 0) - .37
    b.cyl(P(x, yk - 1.05, 0), "z", 1.05, 5.0, ROLLER, sides=12, name="rearroller")
    for h in (-2.8, 2.8):
        b.box(P(x - .5, 5.4, h - .16), P(x + .5, yk - .5, h + .16), GALVD, name="bracket")
    # bunks between the spray rails, tilted like the hull
    h = 6.35
    xs = [-10.5, -2.4, 4.4, 16.4, 26.2]
    lean = math.degrees(math.atan2(bottom(12, 7) - bottom(12, 5), 2))
    n = np.array([0, math.cos(math.radians(lean)), -math.sin(math.radians(lean))])
    for x0, x1 in zip(xs[:-1], xs[1:]):
        p, q = P(x0, bottom(x0, h), h) - n * .58, P(x1, bottom(x1, h), h) - n * .58
        b.beam(p, q, 2.3, 1.1, CARPET, up=n, sym=True, name="bunk", ext=.04)
        b.beam(p - n * .72, q - n * .72, 1.9, .4, wood("bunkwood", (134, 100, 62), 9), up=n, sym=True, name="bunkwood", ext=.04)
    for x in (-3.0, 13.8, 21.5):
        y = bottom(x, h) - 1.3
        b.box(P(x - .5, 6.1, h - .2), P(x + .5, y + .1, h + .2), GALVD, sym=True, name="bunkpost")
        b.box(P(x - .7, y - .25, h - .95), P(x + .7, y + .05, h + .95), GALVD, rot_=(-lean, 0, 0), sym=True, name="bunkplate")
        bolt(b, P(x, 6.9, h + .28), "z", .2, .14)


def fender(b):
    """Round guard over the wheel, folded lip outside, tread plate on top to step on."""
    cx, cy, n = AX, WY, 9
    an = [math.radians(4 + 172 * k / (n - 1)) for k in range(n)]
    V = [P(cx - r * math.cos(a), cy + r * math.sin(a), h) for r, h in ((6.25, 12.35), (6.25, 16.6), (5.65, 17.15), (4.9, 17.2)) for a in an]

    def gfx(c):
        h, r = np.abs(c.P[:, 2] - 8), np.hypot(c.P[:, 0] - cx, c.P[:, 1] - cy)
        g = np.where((h > 13.7) & (h < 14.7) & (r > 5.6), 2, np.where((h > 15.1) & (h < 15.5) & (r > 5.6), 3, 0))
        return np.where((r < 5.15) & (h > 16.9), 6, g)
    K.skin(b, V, K.grid(4, n), painted("fender", wear=0, density=6, graphics=gfx), out=lambda c: (c[0] - cx, c[1] - cy, 3.0 if c[2] > 24.7 else 0), back=BLK,
           sym=True, name="fender", th=.24, ew=.2, crease=22, flat=False)
    for x in (1.95, 14.05):
        b.box(P(x - .45, 5.4, RAIL + .4), P(x + .45, 6.0, 16.6), GALVD, sym=True, name="stay")
        b.box(P(x - .45, 5.4, 12.3), P(x + .45, 7.0, 12.6), GALVD, sym=True, name="stay")
    for x, m in ((14.25, 0),):
        b.box(P(x - .13, 2.2, 12.7), P(x + .13, 5.6, 16.7), M.RUBBER.but(name="flap", dirt=1.2), rot_=(0, 0, 4), sym=True, name="mudflap")
    for x in (-10.8, 19.9):
        b.box(P(x - 1.0, 9.12, RAIL + .35), P(x + 1.0, 9.8, RAIL + .6), AMBER, sym=True, name="marker", density=8)


# ---------------------------------------------------------------- winch post

STOP = (-33.05, 22.6)                   # centre of the bow roller
WINCH = (-37.6, 15.9)                   # drum


def winch(b, load, empty):
    # post: a painted box on the tongue, braced to the rear, with an arm to the bow stop
    f, t = P(-37.0, 7.8, 0), P(-37.0, 21.2, 0)
    b.box(P(-38.0, 7.9, -1.0), P(-36.0, 21.4, 1.0), POST, name="post")
    b.box(P(-38.25, 11.3, -2.1), P(-37.95, 14.9, 2.1), painted("sign", wear=0, density=7, asym=True, graphics=sign_gfx), name="sign")
    b.box(P(-38.6, 7.75, -1.9), P(-35.4, 8.25, 1.9), GALVD, name="postfoot")
    for x in (-38.3, -35.7):
        for h in (1.5,):
            bolt(b, P(x, 8.35, h), "y", .28, .2)
    b.beam(P(-36.2, 11.0, 0), P(-33.0, 8.2, 0), 1.1, .9, painted("postbrace", wear=.05), name="postbrace")
    b.box(P(-38.2, 21.3, -1.2), P(-35.8, 21.8, 1.2), GALVD, name="postcap")
    for h in (1.25,):
        b.beam(P(-37.4, 20.6, h), P(STOP[0] + .3, STOP[1], h), .35, 1.5, GALV, sym=True, name="stoparm")
    b.cyl(P(*STOP, 0), "z", .3, 3.6, M.STEEL, sides=8, name="stoppin")
    b.cyl(P(*STOP, 0), "z", .85, .9, ROLLER, sides=12, name="bowstop")
    for s in (-1, 1):
        b.cyl(P(*STOP, s * .72), "z", 1.12, .55, ROLLER, sides=12, name="bowstop")
    # hand winch on the rear side of the post: cheeks, drum, gears, crank
    x, y = WINCH[0] + 2.9, WINCH[1]
    b.box(P(-36.1, y - 1.7, -1.75), P(-35.8, y + 1.5, 1.75), M.DARKMETAL, name="winchplate")
    for h in (-1.5, 1.5):
        b.box(P(-36.0, y - 1.4, h - .14), P(x + 1.15, y + 1.2, h + .14), painted("winchcheek", "accent", wear=.1), name="winchcheek")
    b.cyl(P(x, y, 0), "z", .55, 3.4, M.STEEL, sides=8, name="drumaxle")
    b.cyl(P(x, y, -1.95), "z", 1.35, .3, M.CASTALU, sides=12, name="gear")
    b.cyl(P(x - .6, y + 1.5, -1.95), "z", .5, .4, M.STEEL, sides=8, name="pinion")
    b.cyl(P(x - .6, y + 1.5, -2.4), "z", .25, 1.0, M.STEEL, sides=8, name="crankaxle")
    b.beam(P(x - .6, y + 1.5, -2.85), P(x + .5, y - 2.0, -3.0), .3, .55, M.STEEL, up=(1, 0, 0), name="crank", ext=.2)
    b.tube(P(x + .5, y - 2.0, -3.0), P(x + .5, y - 2.0, -5.0), .42, BLK, sides=8, name="crankgrip")
    # a boat is on it: the strap goes taut from the drum to the bow eye, the drum is half empty
    eye = P(MB.EYE[0] - .4 + DX, MB.EYE[1] + DY)
    load.cyl(P(x, y, 0), "z", .95, 1.5, WEB, sides=8, name="strapdrum")
    a = P(x - .75, y + .55, 0)
    load.beam(a, eye + [-.75, -.75, 0], 1.0, .16, WEB, name="winchstrap")
    load.box(eye + [-1.05, -1.1, -.55], eye + [-.35, -.45, .55], M.STEEL, name="hookeye")
    load.beam(eye + [-.7, -.7, 0], eye + [.15, .1, 0], .3, .3, M.CHROME, name="hook")
    load.beam(eye + [.12, .45, 0], eye + [.12, -.3, 0], .3, .3, M.CHROME, name="hook")
    # none: strap wound up, its hook over the ring on the post
    empty.cyl(P(x, y, 0), "z", 1.3, 1.5, WEB, sides=12, name="strapdrum")
    r = P(-35.7, 11.9, 0)
    b.box(r + [-.35, .3, -.7], r + [-.05, 1.0, .7], M.STEEL, name="hookring")
    b.box(r + [-.1, .1, -.5], r + [.35, .35, .5], M.STEEL, name="hookring")
    empty.beam(P(x - .2, y - 1.2, 0), r + [.45, 1.9, 0], 1.0, .16, WEB, up=(1, 0, 0), name="winchstrap")
    empty.box(r + [.15, 1.2, -.55], r + [.65, 2.0, .55], M.STEEL, name="hookeye")
    empty.beam(r + [.4, 1.3, 0], r + [.5, .0, 0], .3, .3, M.CHROME, up=(1, 0, 0), name="hook")
    empty.beam(r + [.5, .05, 0], r + [-.1, -.2, 0], .3, .3, M.CHROME, name="hook")


# ---------------------------------------------------------------- rear end

def tail(b, on, brake):
    # rear beam: carries the lamps, the guide poles and the lashing points
    b.box(P(X1 - 1.6, 4.9, -16.2), P(X1 - .2, 6.3, 16.2), GALV, name="rearbeam")
    b.box(P(X1 - 1.8, 4.8, RAIL - .8), P(X1 + .05, 9.05, RAIL + .85), GALVD, sym=True, name="rearplate")
    b.box(P(X1 - .3, 4.0, -13.4), P(TAIL, 6.9, 13.4), painted("lightbar", wear=.05, graphics=lambda c: np.where(c.P[:, 1] > 6.35, 3, 0)), name="lightbar")
    lamps(b, on, brake, TAIL, 5.35, 10.3, w=5.0, t=2.0)
    plate(b, TAIL, 5.3, 0)
    reflector(b, TAIL, 5.3, 5.6, .85)
    # guide poles: up beside the gunwales, soft sleeve, white tube with an amber top
    x = X1 - .9
    for p, q in ((P(x, 5.6, 15.2), P(x, 5.6, 16.4)), (P(x, 5.6, 16.4), P(x, 12.0, 16.4))):
        b.tube(p, q, .62, GALV, sides=8, sym=True, name="polearm", ext=.2)
    b.tube(P(x, 11.4, 16.4), P(x, 24.4, 16.4), .74, M.WHITE.but(name="plasticwhite", color=(222, 222, 214), dirt=.5), sides=8, sym=True, name="guidepole")
    b.cyl(P(x, 11.6, 16.4), "y", .9, .5, BLK, sides=8, sym=True, name="polering")
    b.cyl(P(x, 23.0, 16.4), "y", .80, .8, painted("polemark", wear=0), sides=8, sym=True, name="polemark")
    b.cyl(P(x, 25.2, 16.4), "y", .80, 1.7, AMBER.but(name="amber", pattern=None), sides=8, sym=True, name="poletop")
    on.cyl(P(x, 25.2, 16.4), "y", .86, 1.55, M.INDICATOR.but(name="amberon", color=(255, 168, 40), pattern=None, glow=170, ao=0, dirt=0), sides=8, sym=True, name="poletopon")
    # lashing points in front of the poles
    b.box(P(23.6, 5.9, RAIL + .4), P(24.8, 6.9, 14.6), GALVD, sym=True, name="lashbar")
    b.box(P(23.8, 6.8, 13.6), P(24.6, 7.4, 13.9), M.STEEL, sym=True, name="lashring")
    b.box(P(23.8, 6.8, 14.3), P(24.6, 7.4, 14.6), M.STEEL, sym=True, name="lashring")
    b.box(P(23.8, 7.3, 13.6), P(24.6, 7.6, 14.6), M.STEEL, sym=True, name="lashring")


def straps(g):
    """Two ratchet straps over the stern gunwales, from the frame to the inside of the boat."""
    bx = 24.2 - DX
    s = MB.sheer(bx)
    top, h = s[1] + DY, s[2] - 8
    x = 24.2
    pts = [P(x, 7.5, 14.1), P(x, top - 1.0, h + .72), P(x, top - .02, h + .74), P(x, top + .42, h + .25), P(x, top + .42, h - 1.35), P(x, top - .3, h - 1.6), P(x, 18.7, 12.9)]
    g.path(pts, .95, STRAP, h=.15, name="strap", skip=("east", "west"), sym=True)
    c = P(x, 11.4, 14.1 + (h + .72 - 14.1) * (3.9 / (top - 8.5)))
    g.box(c + [-.75, -1.2, .02], c + [.75, 1.2, .4], M.STEEL, sym=True, name="ratchet")
    g.box(c + [-.6, -.1, .35], c + [.6, 1.5, .75], BLK, rot_=(8, 0, 0), sym=True, name="ratchetgrip")
    g.cyl(c + [0, -.4, .45], "x", .35, 1.7, M.STEEL, sides=8, sym=True, name="ratchetdrum")
    g.beam(P(x, 8.6, 14.1), P(x, 7.2, 14.1), .5, .24, M.CHROME, up=(0, 0, 1), sym=True, name="hook")
    g.box(P(x - .4, 18.2, 12.6), P(x + .4, 18.8, 13.2), M.CHROME, sym=True, name="hook")


def build():
    v = Vehicle("boattrailer")
    b = v.group("Body", (8, 0, 8))
    on = b.group("LightsOn", P(TAIL, 5.4, 0))
    brake = b.group("BrakeOn", P(TAIL, 5.4, 0))
    load = b.group("Loaded", P(-34, 18, 0))
    empty = b.group("Empty", P(-34, 18, 0))
    frame(b)
    supports(b)
    fender(b)
    winch(b, load, empty)
    tail(b, on, brake)
    straps(load)
    axle(v, "RL", AX, WY, 10.7, WH, WR, WW, 3.0)
    finish(v, ["RL"])
    # shorter suspension travel than the shared one
    v.anims = [a for a in v.anims if a["code"] not in ("susprl", "susprr")]
    for s in ("RL", "RR"):
        v.susp("susp" + s.lower(), TRAVEL, lambda d, s=s: {"Arm" + s: dict(rot=(0, 0, T.arm_angle(T.ARM, (0, 0), d)))})
    v.toggle("empty", "Empty")
    return v, dict(width=1024, density=5.0, dirt=0.5, dirt_height=12.0, isolate=("WheelRL", "WheelRR", "Loaded", "Empty"))
