"""Open riveted aluminium work boat, about 16 ft: modified-V hull, side console, two rows of pedestal seats, a stern locker
and an outboard with remote steering.

Points are P(x, y, h), h = distance from the centre plane towards the left (port, +Z). y = 0 is the lowest point of the keel, the
boat floats at y = 4.5. The hull is a lattice of stations (COLS); outline(y) and hb(x, y) give its half width for everything fitted into it
and for the trailer (boattrailer.py)."""
import math

import numpy as np

from vkit import comps as C
from vkit import mats as M
from vkit import skin as K
from vkit.shape import Vehicle, frame_along

from ._trailer import BLK, CAGE, DARK, P, ROPE, TREADPLATE, ZINC, crate, painted, wood

DK = 5.5                                # cockpit deck
BOWDECK, BULK = 13.4, -16.4             # small bow deck and the bulkhead that closes it
TRANSOM = 33.0
SEATS = (18.9, -1.0)                    # front surface of the seat backs, helm row and front row; the seats of a row stand side by side
SEAT_H, FRONT_H = 6.0, 5.5              # distance of the seats from the centre plane, helm and front row (the bow is narrower)
EYE = (-26.35, 11.6)                    # bow eye
STEER = (35.2, 13.2)                    # x of the steering axis, y of the tilt axis
PROP = (41.3, -1.9)                     # propeller
LOCK, TILT = 30, 55
LOCKER = (21.3, 31.0, 13.0, 9.4)        # x0, x1, top, half width


# ---------------------------------------------------------------- hull lines

# x, sheer (half width, y), chine (half width, y), keel y; the last column is the stem
ST = [(33.0, 14.1, 14.9, 11.7, 3.9, .35), (22.0, 14.6, 14.9, 12.1, 4.0, .35), (10.0, 14.6, 15.0, 12.2, 4.2, .35), (0.0, 14.5, 15.1, 12.1, 4.5, .35),
      (-8.0, 14.1, 15.35, 11.7, 4.95, .45), (-14.0, 13.0, 15.75, 10.7, 5.65, .8), (-19.0, 10.4, 16.3, 7.5, 7.1, 2.0), (-23.0, 6.3, 16.9, 3.3, 9.3, 5.0)]
STEM = ((-25.6, 11.0), (-27.0, 17.6))
BAND = (.38, .88)                       # the painted band, as shares of the topsides
COLS = [[P(x, k), P(x, d, c), *(P(x, d + (s - d) * t, c + (b - c) * t) for t in BAND), P(x, s, b)] for x, b, s, c, d, k in ST]
_a, _b = P(*STEM[0], .32), P(*STEM[1], .32)
COLS.append([P(*STEM[0]), _a, *(_a + (_b - _a) * t for t in BAND), _b])


def outline(y, inset=0.0):
    """Half outline of the hull at height y: [(x, h)] from the transom to the bow."""
    out = []
    for i, col in enumerate(COLS):
        for a, b in ((col[0], col[1]), (col[1], col[4])):
            if b is col[4] and y > b[1]:            # above the gunwale: its own half width
                out.append((b[0], max(0.0, b[2] - 8 - inset)))
                break
            if a[1] <= y <= b[1] and b[1] > a[1]:
                p = a + (b - a) * ((y - a[1]) / (b[1] - a[1]))
                out.append((p[0], max(0.0, p[2] - 8 - inset)))
                break
        else:                                   # the keel has risen above y: the outline ends between the two columns
            a, b = COLS[i - 1][0], col[0]
            out.append(((a + (b - a) * ((y - a[1]) / (b[1] - a[1])))[0], 0.0))
            break
    return out


def hb(x, y, inset=0.0):
    """Half width of the hull at x, y."""
    o = outline(y)[::-1]
    return float(np.interp(x, [p[0] for p in o], [p[1] for p in o])) - inset


def keel(x):
    q = [c[0] for c in COLS][::-1]
    return float(np.interp(x, [p[0] for p in q], [p[1] for p in q]))


def line(x, r):
    """y of lattice row r (1 chine, 2 / 3 band, 4 sheer) at x."""
    q = [c[r] for c in COLS][::-1]
    return np.interp(x, [p[0] for p in q], [p[1] for p in q])


def sheer(x, up=0.0, inset=0.0):
    q = [c[4] for c in COLS][::-1]
    return P(x, float(line(x, 4)) + up, float(np.interp(x, [p[0] for p in q], [p[2] - 8 for p in q])) - inset)


# ---------------------------------------------------------------- materials

RIBS = (27.0, 20.5, 14.0, 7.5, 1.0, -5.5, -11.5)
LAPS = (10.6, -9.0)                     # where two plates overlap


def _dots(u, v, pitch, r=.13):
    """Rivet row: v = distance from the row, u = position along it. 1 head, 2 the shadow under it."""
    a = np.abs((u / pitch) % 1 - .5) * pitch
    return np.where((a < r) & (np.abs(v) < r), 1, np.where((a < r + .02) & (np.abs(v + .24) < r), 2, 0))


def _plating(rows):
    def f(c):
        x, y, h = c.P[:, 0], c.P[:, 1], np.abs(c.P[:, 2] - 8)
        q = c.P * [.07, 1, 1]
        m = 1 + .10 * (M.vnoise(q, .45, 5) - .5) + .10 * (M.vnoise(c.P, 7.0, 15) - .5)
        side = abs(c.n[2]) > .62
        v = y if side else h
        k = np.zeros(len(x), int)
        for r, o in rows:
            k = np.maximum(k, _dots(x, v - (line(x, r) if side else np.interp(x, [s[0] for s in ST][::-1], [s[3] for s in ST][::-1])) - o, 1.1))
        for rx in RIBS:
            k = np.maximum(k, _dots(v, x - rx, 1.1))
        for lx in LAPS:
            m = np.where(np.abs(x - lx) < .11, .62, np.where(np.abs(x - lx - .2) < .11, 1.12, m))
            for o in (.55, 1.05):
                k = np.maximum(k, _dots(v, x - lx - o, .8))
        return np.where(k == 1, 1.16, np.where(k == 2, .72, m))
    return f


HULLC = (176, 180, 184)
HULL = M.ALU.but(name="alu", color=HULLC, reflect=None, grain=.02, mottle=.03, edge=.10, dirt=.35, density=5, pattern=_plating(((1, .45), (2, -.4))))
TOPSTRAKE = HULL.but(pattern=_plating(((3, .42),)))
BOTTOM = HULL.but(color=(160, 164, 168), pattern=_plating(((1, -.5),)), dirt=.5)
TRIMALU = HULL.but(pattern=None, color=(188, 191, 194), edge=.16)
INNER = HULL.but(name="alu", color=(164, 168, 171), pattern=lambda c: 1 + .08 * (M.vnoise(c.P * [.1, 1, 1], .5, 5) - .5), density=2.5)
RIBM = TRIMALU.but(color=(174, 178, 181), density=3)
CHEQ = TREADPLATE.but(reflect=None, density=6, dirt=.5, color=(146, 149, 153))
RUB = M.RUBBER.but(name="rubrail", dirt=.4, color=(36, 37, 41))
PLY = wood("transomwood", (134, 98, 60), 9)
MARINE = M.Mat("vinylwhite", (206, 204, 194), pattern=M.stitched(.8, .5, (150, 148, 140)), grain=.03, mottle=.03, edge=.10, dirt=.4)
GRAYV = MARINE.but(name="vinylgrey", color=(86, 90, 98), pattern=M.stitched(.8, .5, (112, 116, 124)))
SHELL = M.PLASTIC_GREY.but(name="shellplastic", color=(70, 73, 80))
ORANGE = M.Mat("ringorange", (228, 96, 28), grain=.04, edge=.12, dirt=.3)
REDCAN = M.Mat("jerrycan", (184, 36, 28), grain=.04, edge=.2, dirt=.4)
STRAP = M.Mat("belt", (226, 112, 26), pattern=lambda c: np.where((c.st.min(1) / .25) % 1 < .5, .86, 1.06), grain=.04, edge=.06, dirt=.3)
SMOKE = M.GLASS.but(name="smoke", color=(150, 168, 182))
LCD = dict(grain=0, mottle=0, edge=0, dirt=0)


def band_gfx(c):
    """Primary band with a pinstripe along its lower edge, a slanted block of the second colour aft, the name and the race number."""
    x, y = c.P[:, 0], c.P[:, 1]
    g = np.zeros(len(x), int)
    lo, hi = line(x, 2), line(x, 3)
    u = (y - lo) / (hi - lo)
    s = x - .75 * (y - 11)
    for a, b, k in ((28.4, 40, 2), (26.9, 27.6, 3), (-.2, 3.0, 2), (3.8, 4.5, 3)):
        g[(s > a) & (s < b)] = k
    g[u < .15] = 3
    g[(u > .15) & (u < .22)] = 5
    cx, cy = -11.2, 11.6
    q = x - cx - .25 * (y - cy)
    if x.mean() < 0:
        g[(np.abs(q) < 3.2) & (np.abs(y - cy) < 2.15)] = 6
        g[(np.abs(q) < 2.95) & (np.abs(y - cy) < 1.9)] = 5
        g[M.lettering("42", (cx, cy), .5)(c)] = 6
    else:
        g[M.lettering("FALX", (15.8, 11.4), 4 / 6)(c)] = 2
    return g


def stern_gfx(c):
    x = np.zeros(len(c.P), int)
    if c.n[0] > .7:
        x[(c.P[:, 1] < 8.6)] = 3
        for text, h in (("FALX", 8.8), ("FX42", -8.8)):
            m = M.text_mask(text)
            x[M.stamp(m, (0, 11.4 + 1.25, 8 + h + m.shape[1] * .25), (0, 0, -1), (0, -1, 0), .5)(c)] = 2
    return x


BANDM = painted("band", wear=0, density=6, graphics=band_gfx, asym=True)
STERN = painted("sternband", wear=0, density=6, graphics=stern_gfx, asym=True)


# ---------------------------------------------------------------- small helpers

def prism(g, prof, h0, h1, mat, top=None, name="prism", faces=(), ends=True, **kw):
    """Side-view polygon prof [(x, y)...] (convex, clockwise seen from the left) extruded from h0 to h1; faces: {edge number: material}."""
    faces, n = dict(faces), len(prof)
    c = np.mean(prof, 0)
    for i in range(n):
        a, b = prof[i], prof[(i + 1) % n]
        m = faces.get(i, mat)
        if m is None:
            continue
        d = np.array([(a[0] + b[0]) / 2 - c[0], (a[1] + b[1]) / 2 - c[1], 0])
        K.skin(g, [P(*a, h0), P(*b, h0), P(*b, h1), P(*a, h1)], [(0, 1, 2, 3)], m, out=d, back=False, name=name, flat=False, **kw)
    if ends:
        for h, s in ((h0, -1), (h1, 1)):
            K.poly(g, [P(*p, h) for p in prof], mat, out=(0, 0, s), back=False, name=name + "end", flat=False, **kw)


def sheet(g, pts, mat, out, **kw):
    return K.poly(g, pts, mat, out=out, flat=False, **kw)


def bolts(g, pts, r=.2, mat=M.STEEL, up=(0, 1, 0), t=.16, sym=False):
    up = np.asarray(up, float)
    h = np.full(3, r) * (1 - np.abs(up)) + np.abs(up) * t
    for p in pts:
        g.box(p - h, p + h, mat, name="bolt", sym=sym)


# ---------------------------------------------------------------- hull

def hull(b):
    n = len(COLS)
    V = [p for c in COLS for p in c]

    def q(i, r):
        return (i * 5 + r, (i + 1) * 5 + r, (i + 1) * 5 + r + 1, i * 5 + r + 1)
    side = lambda c: (-.3 if c[0] < -14 else 0, 0, 1)
    for r, m in ((1, HULL), (2, BANDM), (3, TOPSTRAKE)):
        K.skin(b, V, [q(i, r) for i in range(n - 1)], m, out=side, back=INNER, sym=True, rimmat=TRIMALU, name=("", "strake", "band", "topstrake")[r], flat=False, crease=30)
    # the facets of the flared bow are not flat, so the paint shows through the inside at their corners: a lining over it
    L = [p - [-.12, 0, .34] if p[2] > 8.4 else p + [.3, 0, 0] for p in V]
    for r in (2, 3):
        T = [t for i in range(n - 4, n - 1) for a, d, e, f in [q(i, r)] for t in ((a, d, e), (a, e, f))]
        K.skin(b, L, T, INNER, out=lambda c: -np.asarray(side(c), float), th=.12, back=False, rim=False, sym=True, name="lining", flat=False, crease=60)
    F = []
    for i in range(n - 1):
        a, d, e, f = i * 5, (i + 1) * 5, (i + 1) * 5 + 1, i * 5 + 1
        F += [(a, d, e, f)] if i < 3 else [(a, d, f)] if i == n - 2 else [(a, e, f), (a, d, e)]
    K.skin(b, V, F, BOTTOM, out=(-.2, -1, .4), back=False, sym=True, name="bottom", flat=False, crease=40)
    # keel bar and stem, the chine's extrusion, two spray rails on each side of the bottom
    kp = [P(p[0], p[1] - .12) for p in (c[0] for c in COLS)] + [P(STEM[1][0] - .12, STEM[1][1] - .2)]
    for p1, p2 in zip(kp[:-1], kp[1:]):
        b.beam(p1, p2, .75, .46, TRIMALU, name="keel", ext=.1)
    for i in range(n - 1):
        b.beam(COLS[i][1], COLS[i + 1][1], .5, .42, TRIMALU, name="chine", sym=True, ext=.06, density=3)
    for f, end in ((.36, n - 3), (.68, n - 3)):
        s = [c[0] + (c[1] - c[0]) * f - [0, .14, 0] for c in COLS]
        for i in range(end):
            b.beam(s[i], s[i + 1], .62, .34, TRIMALU, name="sprayrail", sym=True, ext=.06, roll=-14, density=3)
    # gunwale: flat cap, rub rail outside with a bright insert, corner castings
    for i in range(n - 1):
        a, d = COLS[i][4], COLS[i + 1][4]
        o = np.array([0, 0, .55])
        if i == n - 2:
            a, d = a - o * .9, d
        else:
            a, d = a - o, d - o * (1 if i < n - 3 else .9)
        b.beam(a + [0, .14, 0], d + [0, .14, 0], 1.5, .42, TRIMALU, name="gunwale", sym=True, ext=.10)
        r = np.array([0, -.42, .22])
        b.beam(COLS[i][4] + r, COLS[i + 1][4] + r, .62, .72, RUB, name="rubrail", sym=True, ext=.08)
        r = np.array([0, -.42, .5])
        b.beam(COLS[i][4] + r, COLS[i + 1][4] + r, .2, .24, painted("rubinsert", "secondary", wear=0, dirt=.3), name="rubinsert", sym=True, ext=.05, skip=("east", "west", "north"))
    b.box(P(32.0, 14.7, 12.6), P(33.35, 15.3, 14.5), M.CASTALU, sym=True, name="corner")
    sheet(b, [P(-27.1, 17.92, 0), P(-26.7, 17.88, .75), P(-23.4, 17.32, 5.4), P(-23.4, 17.32, 0)], TRIMALU, (0, 1, 0), back=INNER, sym=True, name="breasthook", th=.2)
    # transom: bare foot, painted upper part, the reinforced middle for the motor
    x, z8 = TRANSOM + .02, hb(33, 7.4)
    top = 13.0
    sheet(b, [P(x, .35, 0), P(x, 3.9, 11.7), P(x, 7.4, z8), P(x, 7.4, 0)], BOTTOM, (1, 0, 0), back=False, sym=True, name="transom")
    sheet(b, [P(x, 7.4, 0), P(x, 7.4, z8), P(x, 14.9, 14.1), P(x, 14.9, 6.0), P(x, top, 4.3), P(x, top, 0)], STERN, (1, 0, 0), back=INNER, sym=True, name="stern")
    sheet(b, [P(x - .26, DK, 0), P(x - .26, DK, 12.1), P(x - .26, 7.4, z8), P(x - .26, 7.4, 0)], INNER, (-1, 0, 0), back=False, sym=True, name="transomin")
    b.box(P(31.9, 5.5, -4.4), P(32.8, 13.0, 4.4), PLY, name="knee")
    b.box(P(31.8, 12.9, -4.5), P(33.4, 13.25, 4.5), TRIMALU, name="transomcap")
    b.box(P(32.95, 5.8, -3.6), P(33.35, 12.95, 3.6), M.CASTALU, name="transompad")
    b.beam(P(32.7, 13.15, 4.4), P(32.7, 15.05, 6.1), 1.4, .4, TRIMALU, sym=True, name="transomcap", up=(0, 1, 0), ext=.1)
    b.box(P(32.0, 14.85, 5.9), P(33.4, 15.25, 13.0), TRIMALU, sym=True, name="transomcap")
    for h in (6.4, 9.6):
        b.beam(P(32.8, 13.6, h), P(30.9, 14.75, h), .4, .8, RIBM, sym=True, name="brace")
    b.cyl(P(33.1, 1.7, 2.6), "x", .5, .4, M.BRASS, sides=8, name="drainplug")
    b.box(P(33.0, 1.5, -5.6), P(34.0, 2.5, -4.2), BLK, name="transducer")
    b.path([P(33.2, 2.4, -4.9), P(33.25, 7.0, -4.6), P(33.3, 12.9, -4.4)], .24, BLK, name="cable")
    # bow eye: U-bolt on a plate; stern eyes and tow rings
    a = P(EYE[0] + .45, EYE[1])
    b.box(a + [-.12, -.95, -.55], a + [.3, .95, .55], M.STEEL, rot_=(0, 0, 13), name="eyeplate")
    for d in (-.5, .5):
        b.beam(a + [0, d, 0], P(EYE[0] - .35, EYE[1] + d), .3, .3, M.CHROME, name="boweye")
    b.beam(P(EYE[0] - .35, EYE[1] - .62), P(EYE[0] - .35, EYE[1] + .62), .32, .32, M.CHROME, name="boweye")
    for h in (8.3,):
        b.box(P(33.0, 9.0 - 2.7, h - .5), P(33.25, 9.0 - 1.4, h + .5), M.STEEL, sym=True, name="eyeplate")
        b.box(P(33.2, 6.55, h - .32), P(33.75, 6.8, h + .32), M.CHROME, sym=True, name="sterneye")
        b.box(P(33.5, 6.55, h - .32), P(33.75, 7.4, h + .32), M.CHROME, sym=True, name="sterneye")


def inside(b):
    """Deck, ribs, side stringers and what hangs on the sides."""
    o = [(x, h) for x, h in outline(DK, .22) if x > BULK] + [(BULK - .3, hb(BULK - .3, DK, .22))]
    o[0] = (32.9, o[0][1])
    V = [P(x, DK, h) for x, h in o] + [P(x, DK, 0) for x, h in o]
    n = len(o)
    K.skin(b, V, [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], CHEQ, out=(0, 1, 0), back=False, sym=True, rim=False, name="deck", flat=False)
    for x in RIBS:
        if x < BULK:
            continue
        y1 = float(line(x, 4)) - .1
        b.beam(P(x, DK, hb(x, DK, .5)), P(x, y1, hb(x, y1, .5)), .9, .7, RIBM, up=(0, 0, 1), name="rib", sym=True)
        b.beam(P(x, DK + .25, hb(x, DK + .2, .7)), P(x, DK + .25, hb(x, DK + .2, 2.6)), .9, .5, RIBM, name="ribfoot", sym=True)
    xs = [32.7, 22, 10, 0, -8, -14, BULK]
    for y, w, t in ((10.4, .5, .9), (DK + .3, .5, .6)):
        for x0, x1 in zip(xs[:-1], xs[1:]):
            if x1 < -8 and y < 7:                           # here the bottom rises through the deck
                continue
            b.beam(P(x0, y, hb(x0, y, .55)), P(x1, y, hb(x1, y, .55)), w, t, RIBM, name="stringer", sym=True, ext=.05)
    # a paddle clipped to each side, under the gunwale
    for s, x0 in ((1, 9.0),):
        a, d = P(x0 + 12.5, 12.55, hb(16, 12.5, 1.15)), P(x0 - 3.5, 12.55, hb(4, 12.5, 1.15))
        pw = wood("paddlewood", (176, 128, 74), 9)
        b.tube(a, d, .34, pw, sides=8, name="paddle")
        b.beam(d + [.3, 0, 0], d - [5.0, 0, .12], .3, 1.9, painted("paddleblade", "secondary", wear=.2), name="paddleblade")
        b.beam(a, a + [.7, 0, 0], .5, 1.7, BLK, name="paddlegrip")
        for x in (x0 + .5, x0 + 9.0):
            b.box(P(x - .3, 11.9, hb(x, 12.5, 1.75)), P(x + .3, 13.2, hb(x, 12.5, .3)), BLK, name="clip")
    # fire extinguisher and a rolled hose on the starboard side
    h = -hb(18, 9, 1.75)
    b.cyl(P(18.0, 8.4, h), "y", 1.05, 4.6, M.Mat("redcan", (188, 32, 28), grain=.04, edge=.2, dirt=.3), cap=M.DARKMETAL, sides=8, name="extinguisher")
    b.cyl(P(18.0, 11.0, h), "y", .45, .8, M.DARKMETAL, sides=8, name="extvalve")
    b.beam(P(18.4, 11.4, h), P(16.9, 11.2, h), .4, .3, BLK, name="extlever")
    for y in (7.2, 9.6):
        b.box(P(16.85, y, h - 1.15), P(19.15, y + .35, h + 1.15), M.STEEL, name="extband")
    # cleats and rod holders in the gunwales
    for x in (29.4, -7.4):
        s = sheer(x, .36, .75)
        b.box(s + [-.7, 0, -.32], s + [.7, .4, .32], M.CHROME, sym=True, name="cleatfoot")
        b.box(s + [-1.35, .38, -.24], s + [1.35, .74, .24], M.CHROME, sym=True, name="cleat")
    for x in (25.4,):
        s = sheer(x, .36, .7)
        b.cyl(s + [0, .05, 0], "y", .72, .3, M.CHROME, cap=DARK, sides=8, name="rodholder", sym=True)
        b.tube(s + [0, 0, 0], s + [-.4, -3.0, -1.0], .5, BLK, sides=8, name="rodtube", sym=True)
    # steering and shift cables from the console to the stern under the starboard gunwale
    ys = 13.9
    for e, r in ((0, .34), (.42, .28)):
        b.path([P(2.6, 9.0 + e, -11.4), P(4.4, ys - 1.6 + e, -hb(4, 12, 1.0)), P(22, ys + e - .2, -hb(22, 13, .9)), P(31.0, ys + e - .2, -hb(31, 13, 1.0)), P(32.2, 14.1 + e, -9.0), P(32.4, 14.0 + e, -5.0),
                P(33.6, 14.1 + e * .5, -2.6), P(34.6, 14.0 + e * .5, -.9)], r, RUB, name="cable")


def bow(b, on):
    # bulkhead, deck of tread plate, the hatch of the anchor locker
    x = BULK
    o = [(x, h) for x, h in outline(BOWDECK, .2) if x < BULK]
    o = [(BULK - .5, hb(BULK - .5, BOWDECK, .2))] + o
    V = [P(x, BOWDECK, h) for x, h in o] + [P(x, BOWDECK, 0) for x, h in o]
    n = len(o)
    K.skin(b, V, [(i, i + 1, n + i + 1, n + i) if o[i + 1][1] > .3 else (i, i + 1, n + i) for i in range(n - 1)], CHEQ, out=(0, 1, 0), back=False, sym=True, rim=False, name="bowdeck", flat=False)
    yc = float(line(BULK, 1))
    V = [P(x, DK - .4, 0), P(x, DK - .4, hb(x, DK - .4, .25)), P(x, yc, hb(x, yc, .25)), P(x, BOWDECK, hb(x, BOWDECK, .25)), P(x, BOWDECK, 0)]
    sheet(b, V, INNER.but(density=4), (1, 0, 0), back=False, sym=True, name="bulkhead")
    b.beam(P(BULK - .1, BOWDECK - .05, -hb(BULK - .5, 13.3, .4)), P(BULK - .1, BOWDECK - .05, hb(BULK - .5, 13.3, .4)), .8, .7, TRIMALU, name="deckedge")
    b.box(P(BULK + .02, 7.4, -3.6), P(BULK + .3, 12.0, 3.6), painted("lockerdoor", wear=.05), name="lockerdoor")
    b.box(P(BULK, 7.1, -3.9), P(BULK + .16, 12.3, 3.9), TRIMALU, name="doorframe")
    b.box(P(BULK + .25, 9.2, 2.3), P(BULK + .6, 10.2, 3.1), M.CHROME, name="latch")
    for y in (8.2, 11.0):
        b.box(P(BULK + .2, y - .4, -3.95), P(BULK + .5, y + .4, -3.1), M.STEEL, name="hinge")
    b.box(P(-22.6, BOWDECK, -3.0), P(-18.0, BOWDECK + .35, 3.0), painted("hatch", wear=.08, graphics=lambda c: np.where(np.abs(c.P[:, 2] - 8) > 2.35, 2, 0)), name="hatch")
    b.box(P(-18.2, BOWDECK, -2.2), P(-17.7, BOWDECK + .45, -1.2), M.STEEL, sym=True, name="hinge")
    b.box(P(-22.75, BOWDECK + .1, -.6), P(-22.3, BOWDECK + .55, .6), M.CHROME, name="latch")
    # the anchor on the hatch (fluke anchor, its stock across), chain, the rope flaked down beside it
    y = BOWDECK + .62
    g = M.CASTALU.but(name="anchorzinc", color=(136, 140, 146))
    b.beam(P(-18.3, y + .15, .5), P(-22.6, y + .3, -.5), .5, .42, g, name="shank")
    b.tube(P(-22.1, y, -2.7), P(-22.7, y, 2.0), .26, g, sides=4, name="stock")
    for s in (-1, 1):
        c = P(-22.3, y + .1, -.4 + s * .85)
        b.beam(c, c + [2.7, -.05, s * .55], 1.0, .22, g, name="fluke")
        b.beam(c + [2.5, -.05, s * .5], c + [3.4, -.05, s * .75], .5, .22, g, name="fluke")
    b.path([P(-18.3, y + .2, .5), P(-17.7, y, 1.8), P(-18.1, y - .1, 3.1), P(-19.0, y - .1, 3.6)], .34, ZINC, name="chain")
    coil(b, P(-19.6, BOWDECK + .05, 5.0), 1.75, 3)
    # combined bow light on the breasthook: red to port, green to starboard
    c = P(-25.0, 17.75)
    b.cyl(c + [0, .16, 0], "y", .95, .5, BLK, sides=8, name="navfoot")
    b.box(c + [-.5, .4, -.14], c + [.75, 1.45, .14], BLK, name="navlight")
    b.cyl(c + [.05, 1.55, 0], "y", .85, .26, M.CHROME, sides=8, name="navcap")
    red, green = M.TAIL.but(name="lensred", color=(196, 30, 26), ao=.2, pattern=None), M.TAIL.but(name="lensgreen", color=(26, 130, 66), ao=.2, pattern=None)
    for s, m, l in ((1, red, M.TAIL_ON.but(name="navred", pattern=None, glow=220)), (-1, green, M.TAIL_ON.but(name="navgreen", color=(48, 236, 110), pattern=None, glow=220))):
        lo, hi = sorted((s * .12, s * .72))
        b.box(c + [-.72, .42, lo], c + [.5, 1.42, hi], m, name="navlens")
        lo, hi = sorted((s * .10, s * .80))
        on.box(c + [-.80, .46, lo], c + [.55, 1.38, hi], l, name="navlenson")
    # rail round the bow with two work lamps
    top = [sheer(x, u, i) for x, u, i in ((-7.6, .3, .5), (-10.2, 3.6, .6), (-14.0, 3.9, .7), (-19.0, 4.1, 1.0), (-23.0, 4.2, 1.4))] + [P(-24.7, 21.35, 2.3)]
    for p1, p2 in zip(top[:-1], top[1:]):
        b.tube(p1, p2, .36, CAGE, sides=8, sym=True, name="bowrail", ext=.12)
    b.tube(top[-1], P(-24.7, 21.35, -2.3), .36, CAGE, sides=8, name="bowrail", ext=.12)
    for x, i in ((-14.0, 2), (-19.4, 3), (-23.0, 4)):
        f = sheer(x, .3, .55)
        b.tube(f, top[i] if x != -19.4 else sheer(-19.4, 4.1, 1.05), .3, CAGE, sides=4, sym=True, name="railpost")
        b.box(f + [-.55, -.05, -.45], f + [.55, .2, .45], M.STEEL, sym=True, name="railfoot")
    c = P(-24.5, 20.1, 2.9)
    leds = lambda c: 1.08 - .55 * M.smooth(np.hypot((c.st[:, 0] / c.size[0] * 3) % 1 - .5, (c.st[:, 1] / c.size[1] * 2) % 1 - .5), .22, .5)
    C.lamp(b, on, c, 2.0, 1.2, depth=1.0, lens=M.LAMP.but(name="cube", pattern=leds), lens_on=M.LAMP_ON.but(name="cubeon", pattern=M.lit(leds)), sym=True)
    b.box(c + [.3, .7, -.25], c + [.7, 1.2, .25], M.DARKMETAL, sym=True, name="lampfoot")
    # grab rail for the front seats, on the edge of the bow deck
    y = 16.2
    b.tube(P(-14.9, y, -9.9), P(-14.9, y, 9.9), .40, M.GRIP.but(name="gripfoam", color=(44, 45, 50)), sides=8, name="grabrail")
    for h in (0, 9.7):
        b.path([P(-14.9, y, h), P(-15.6, y - .6, h), P(BULK - .3, BOWDECK, h)], .55, CAGE, name="grabstem", sym=h > 0)


def coil(g, c, r, n, mat=ROPE):
    """Rope laid down in rings."""
    for k in range(n):
        rr = r * (1 - .10 * (k % 2)) - .08 * k
        q = g.ring(c + [(-.08, .1, .0)[k % 3], .32 + .52 * k, (.1, -.08, 0)[k % 3]], "y", rr, .62, .56, mat, sides=10, name="coil")
    g.path([c + [r * .7, .52 * n + .1, 0], c + [0, .52 * n + .2, .3], c + [-r * .6, .52 * n, -.4]], .5, mat, name="ropeend")
    return q


# ---------------------------------------------------------------- cockpit

def seat(g, X, h):
    """Bolted boat seat with a low back on its pedestal; X = front surface of the back rest."""
    y = DK + 8.7                                            # middle of the cushion's top: a rider's feet then stand on the deck
    acc = painted("seataccent", wear=0, edge=.08, dirt=.2, reflect=None)
    g.box(P(X - 7.2, DK, h - 2.3), P(X - 2.6, DK + .35, h + 2.3), M.CASTALU, name="pedestalfoot")
    bolts(g, [P(X - 4.9 + a * 1.9, DK + .42, h + c * 1.9) for a in (-1, 1) for c in (-1, 1)])
    g.cyl(P(X - 4.9, DK + .6, h), "y", 1.35, .6, M.CASTALU, sides=8, name="pedestal")
    g.tube(P(X - 4.9, DK + .3, h), P(X - 4.9, y - 2.4, h), .8, M.STEEL, sides=8, name="pedestal")
    g.box(P(X - 7.0, y - 2.75, h - 2.0), P(X - 2.6, y - 2.35, h + 2.0), M.DARKMETAL, name="swivel")
    g.beam(P(X - 7.3, y - 2.45, h + 2.0), P(X - 7.3, y - 2.45, h + 3.4), .3, .3, M.STEEL, name="swivellever")
    e = 1.05 / 8.3                                          # the cushion rises towards the back as in the UTVs
    f = lambda x, d=0.0: P(x, y + (x - (X - 4.6)) * e + d, h)
    g.beam(f(X + .5, -1.85), f(X - 9.0, -1.85), 6.6, .75, SHELL, name="seatpan")
    g.beam(f(X + .1, -.78), f(X - 8.9, -.78), 4.2, 1.56, MARINE, name="cushion")
    for s in (-1, 1):
        g.beam(f(X + .1, -.72) + [0, 0, s * 2.62], f(X - 8.7, -.72) + [0, 0, s * 2.62], 1.15, 1.6, GRAYV, name="cushionside", roll=-s * 6)
    g.beam(f(X - 8.75, -.9), f(X - 9.25, -1.0), 5.2, 1.1, GRAYV, name="cushionnose")
    lo, hi = np.array([X + .62, y + .3]), np.array([X + 1.5, y + 7.4])
    u = (hi - lo) / np.linalg.norm(hi - lo)
    q = lambda t, d=0.0: P(*(lo + u * t + np.array([u[1], -u[0]]) * d), h)
    g.beam(q(-1.6, .75), q(7.0, .75), 6.4, .45, SHELL, up=(-1, 0, 0), name="backshell")
    g.beam(q(.1), q(6.2), 3.6, 1.2, MARINE, up=(-1, 0, 0), name="back")
    for s in (-1, 1):
        g.beam(q(.1, -.05) + [0, 0, s * 2.35], q(6.2, -.05) + [0, 0, s * 2.35], 1.2, 1.3, GRAYV, up=(-1, 0, 0), name="backside")
    g.beam(q(6.15, .05), q(6.95, .15), 5.0, 1.25, GRAYV, up=(-1, 0, 0), name="backroll")
    g.beam(q(4.6, -.62), q(5.8, -.62), 3.0, .14, acc, up=(-1, 0, 0), name="accent")
    g.beam(q(1.2, 1.05), q(6.2, 1.05), 4.4, .2, acc, up=(-1, 0, 0), name="accentback")
    for s in (-1, 1):
        g.beam(q(-1.9, .7) + [0, 0, s * 2.6], q(1.6, 1.1) + [0, 0, s * 2.6], .7, .35, M.STEEL, up=(-1, 0, 0), name="hinge")


def _gauges(c):
    s, t = c.st[:, 0], c.st[:, 1]
    o = np.full((len(s), 3), np.nan)
    w, hh = c.size
    n = 3
    a = (s / w * n) % 1 - .5
    r = np.hypot(a * w / n, t - hh * .5)
    R = min(w / n, hh) * .44
    o[r < R] = (190, 194, 198)
    o[r < R * .82] = (18, 22, 28)
    k = np.floor(s / w * n)
    ang = np.arctan2(t - hh * .5, a * w / n) + .9 * k
    o[(r < R * .74) & (r > R * .5) & ((ang * 2.5) % 1 < .3)] = (226, 232, 236)
    o[(r < R * .6) & (np.abs(np.sin(ang + .8)) < .22) & (np.cos(ang + .8) < 0)] = (244, 96, 40)
    return o


def _sonar(c):
    s, t = c.st[:, 0] / c.size[0], c.st[:, 1] / c.size[1]
    o = np.tile(np.array([18.0, 52, 96]), (len(s), 1))
    bed = .68 + .08 * np.sin(s * 9) + .05 * np.sin(s * 23)
    o[t > bed] = (222, 150, 48)
    o[t > bed + .12] = (150, 66, 34)
    for x, y in ((.3, .42), (.55, .3), (.7, .5)):
        o[(np.hypot((s - x) * 2, (t - y) * 3 + 2 * (s - x) ** 2 * 6) < .16)] = (110, 236, 150)
    o[t < .1] = (10, 18, 28)
    return o


CONSOLE = (-12.4, -.9)


def console(b, v):
    """Small side console to starboard: storage body, sloped dash with gauges and fish finder, wheel, throttle, low windscreen."""
    h0, h1 = CONSOLE
    d = -SEAT_H
    body = painted("console", wear=.04, graphics=lambda c: np.where((c.P[:, 1] > 7.4) & (c.P[:, 1] < 8.3), 2, np.where((c.P[:, 1] > 6.9) & (c.P[:, 1] < 7.15), 3, 0)))
    prism(b, [(.2, DK), (-.3, 14.6), (3.7, 13.0), (3.1, DK)], h0, h1, body, faces={1: None, 3: None}, name="console")
    prism(b, [(-.5, 14.4), (-.2, 16.6), (1.5, 17.0), (4.0, 15.4), (3.9, 13.0)], h0 - .3, h1 + .3, painted("dash", wear=.04), faces={2: DARK, 3: BLK, 4: BLK}, name="dash")
    b.box(P(.1, DK, h0 - .1), P(3.3, DK + .7, h1 + .1), RUB, name="consolefoot")
    b.box(P(3.05, 7.0, h1 - 5.8), P(3.5, 11.6, h1 - 1.2), BLK, rot_=(0, 0, -4), name="cubby")
    b.box(P(3.42, 7.5, h1 - 5.3), P(3.6, 11.2, h1 - 1.7), DARK, rot_=(0, 0, -4), name="cubbyhole")
    # dash: normal of the sloped face
    a, e = np.array([1.5, 17.0]), np.array([4.0, 15.4])
    u = (e - a) / np.linalg.norm(e - a)
    n = np.array([-u[1], u[0]])

    def on_dash(t, o, h):
        return P(*(a + u * t + n * o), h)

    def panel(t0, t1, ha, hb_, o, th, mat, **kw):
        p, q = on_dash(t0, o - th / 2, (ha + hb_) / 2), on_dash(t1, o - th / 2, (ha + hb_) / 2)
        return b.beam(p, q, abs(hb_ - ha), th, mat, up=(n[0], n[1], 0), **kw)
    panel(.15, 1.75, d - 2.6, d + 2.6, .10, .2, M.PLASTIC_BLACK.but(name="gauge", pattern=_gauges, ao=.3, density=9, glow=60, **LCD), name="gauges")
    for k in range(4):
        panel(.4 + .0, 1.2, h1 - 3.3 + k * .75, h1 - 2.85 + k * .75, .28, .3, M.Mat(f"ledsw{k}", ((206, 60, 40), (200, 204, 208), (200, 204, 208), (220, 170, 40))[k], ao=0, glow=50, **LCD), name="switch")
    # fish finder on a bracket
    b.box(P(1.1, 17.0, h1 - 3.0), P(1.6, 17.8, h1 - 1.4), BLK, name="finderfoot")
    b.box(P(.7, 17.5, h1 - 4.2), P(1.6, 20.1, h1 - .3), BLK, rot_=(0, 0, -10), name="finder")
    b.box(P(1.55, 17.8, h1 - 3.9), P(1.72, 19.8, h1 - .6), M.Mat("screen", (20, 40, 70), pattern=_sonar, ao=.1, glow=120, density=8, **LCD), rot_=(0, 0, -10), pivot=P(1.15, 18.8, h1 - 2.25), name="findscreen")
    # wheel (as in the UTV: spins about its column, local z)
    w = v.find("Body").group("SteeringWheel", P(SEATS[0] - 10 - 3.65, DK - 2.33 + 12.95, d), rest=(-90, 62, 0))
    ax, c = w.R @ np.array([0, 0, 1.0]), w.pivot
    w.ring(c, ax, 2.75, .5, .5, M.GRIP.but(name="wheelrim", pattern=None, color=(36, 37, 41)), sides=12, name="rim")
    up, side = np.array([-ax[1], ax[0], 0]), np.array([0, 0, 1.0])
    for t in (0, 120, 240):
        k = -up * math.cos(math.radians(t)) + side * math.sin(math.radians(t))
        w.beam(c + k * .4 - ax * .12, c + k * 2.42, .62, .22, M.CHROME, up=ax, name="spoke")
    w.cyl(c - ax * .02, ax, .85, .5, BLK, sides=8, name="boss")
    w.cyl(c + ax * .25, ax, .5, .16, painted("horn", wear=0, dirt=0), sides=8, name="horn")
    b.tube(c - ax * .2, c - ax * 2.3, .42, M.DARKMETAL, sides=8, name="column")
    b.cyl(c - ax * 1.9, ax, 1.0, .7, BLK, sides=8, name="columnflange")
    # throttle: a binnacle on the starboard end, the lever leaning forward
    b.box(P(2.0, 15.6, h0 - .2), P(4.6, 17.0, h0 + 1.5), BLK, rot_=(0, 0, -20), name="binnacle")
    b.cyl(P(3.3, 16.7, h0 + 1.55), "z", .75, .35, M.CHROME, sides=8, name="throttlehub")
    b.beam(P(3.3, 16.7, h0 + 1.75), P(2.8, 19.4, h0 + 1.75), .3, .42, M.CHROME, up=(1, 0, 0), name="throttle")
    b.tube(P(2.75, 19.4, h0 + .7), P(2.75, 19.4, h0 + 2.2), .45, BLK, sides=8, name="throttlegrip")
    b.box(P(3.05, 18.6, h0 + 1.55), P(3.3, 19.0, h0 + 1.95), M.Mat("ledtrim", (206, 40, 32), ao=0, **LCD), name="trimswitch")
    # low windscreen in a frame, a grab rail over it
    q = [(-.1, 16.75), (1.7, 21.0)]
    f = [P(*q[0], h0 + .1), P(*q[0], h1 - .1), P(*q[1], h1 - 1.2), P(*q[1], h0 + 1.2)]
    sheet(b, f, SMOKE.but(density=5), (-1, .5, 0), back=SMOKE, name="windscreen", th=.1, rim=False)
    for p1, p2 in ((f[0], f[3]), (f[3], f[2]), (f[2], f[1])):
        b.beam(p1, p2, .34, .34, BLK, name="screentrim", ext=.1)
    b.beam(f[0], f[1], .5, .4, M.STEEL, name="screenfoot")
    # life ring on the port end, facing the gangway
    c = P(1.6, 11.0, h1 + .55)
    r = b.ring(c, "z", 2.25, .95, .75, ORANGE, sides=12, name="lifering")
    for i, p in enumerate(r):
        if i % 3 == 0:
            p.mat = p.face_mats["east"] = p.face_mats["west"] = M.WHITE
    b.box(c + [-.3, 1.9, -.6], c + [.3, 2.5, .5], BLK, name="ringhook")
    # grab hoop in front of the port seat
    hx, hy = SEATS[0] - 10 - 3.5, DK - 2.33 + 12.9
    m = SEAT_H
    b.tube(P(hx, hy, m - 2.9), P(hx, hy, m + 2.9), .42, M.GRIP.but(name="gripfoam", color=(44, 45, 50)), sides=8, name="grabbar")
    for s in (-1, 1):
        b.path([P(hx, hy, m + s * 2.9), P(hx - .7, hy - .9, m + s * 3.2), P(hx - 2.2, DK + .2, m + s * 3.4)], .6, CAGE, round_=True, name="grabstem")
        b.box(P(hx - 2.9, DK, m + s * 3.4 - .7), P(hx - 1.5, DK + .25, m + s * 3.4 + .7), M.STEEL, name="grabfoot")
    b.tube(P(hx - 1.6, 9.2, m - 3.3), P(hx - 1.6, 9.2, m + 3.3), .28, CAGE, sides=4, name="grabcross")


def locker(b):
    """Stern locker: riveted tread plate with a painted lid on two gas springs, latches, a splash well behind it."""
    x0, x1, y1, h = LOCKER
    yl = y1 - .95
    b.box(P(x0, DK, -h), P(x1, yl, h), CHEQ, name="locker", face_mats={"east": INNER})
    for z in (-h, h):
        for x in (x0, x1):
            b.box(P(x - .2, DK, z - .2), P(x + .2, yl, z + .2), TRIMALU, name="lockercorner")
    b.box(P(x0 - .12, yl - .25, -h - .12), P(x1 + .1, yl + .05, h + .12), BLK, name="lockerseam")

    def lid(c):
        g = np.zeros(len(c.P), int)
        e = np.abs(c.P[:, 2] - 8)
        g[(e > 6.6) & (e < 7.6)] = 2
        g[(e > 6.0) & (e < 6.3)] = 3
        if c.n[1] > .9:
            m = M.text_mask("FALX")
            g[M.stamp(m, (26.4, 0, 8 + m.shape[1] * .3), (0, 0, -1), (1, 0, 0), .6)(c)] = 2
        return g
    m = painted("lockerlid", wear=.05, dirt=.4, density=5, graphics=lid, asym=True)
    b.box(P(x0 - .25, yl, -h - .2), P(x1 + .15, y1 - .3, h + .2), m, name="lockerlid")
    b.box(P(x0 + .15, y1 - .35, -h + .2), P(x1 - .25, y1, h - .2), m, name="lockerlid")
    for z in (-5.2, 5.2):
        b.box(P(x0 - .35, yl - 1.5, z - .7), P(x0 - .1, yl + .3, z + .7), M.STEEL, name="latchplate")
        b.box(P(x0 - .6, yl - 1.1, z - .4), P(x0 - .3, yl + .2, z + .4), M.CHROME, name="latch")
        b.box(P(x0 - .16, DK + 1.6, z - 2.4), P(x0 - .04, DK + 4.0, z + 2.4), DARK.but(name="vent", pattern=M.louvres(.8)), name="lockervent")
    for z in (-6.4, 0, 6.4):
        b.cyl(P(x1 + .12, yl + .1, z), "z", .3, 1.8, M.STEEL, sides=8, name="hinge")
    for z in (-h - .15, h + .15):
        for x in (22.6, 29.4):
            b.box(P(x - .5, yl - 1.4, z - .18), P(x + .5, yl - 1.1, z + .18), M.CHROME, name="lashing")
    # battery box to port, fuel tank to starboard of the locker
    b.box(P(27.2, DK, 9.75), P(30.6, DK + 3.2, 11.7), BLK, name="battery")
    b.box(P(27.05, DK + 3.1, 9.65), P(30.75, DK + 3.7, 11.8), M.PLASTIC_GREY, name="batterylid")
    b.box(P(28.5, DK, 9.6), P(29.2, DK + 3.85, 11.9), RUB, name="batterystrap")
    # splash well
    b.box(P(31.1, 10.4, -7.0), P(32.0, 10.75, 7.0), TRIMALU, name="well")


def stern_light(b, on):
    p = P(31.3, 15.2, -11.9)
    b.box(p + [-.7, -.1, -.6], p + [.7, .5, .6], BLK, name="polefoot")
    b.tube(p, p + [0, 8.3, 0], .28, M.CHROME, sides=4, name="pole")
    b.cyl(p + [0, 8.4, 0], "y", .7, .4, BLK, sides=8, name="polecap")
    b.cyl(p + [0, 9.0, 0], "y", .62, .9, M.LAMP.but(pattern=None), sides=8, name="sternlens")
    on.cyl(p + [0, 9.0, 0], "y", .70, .84, M.LAMP_ON.but(pattern=None), sides=8, name="sternlenson")
    b.cyl(p + [0, 9.6, 0], "y", .75, .35, BLK, sides=8, name="polecap")


# ---------------------------------------------------------------- outboard

def oct_ring(x0, x1, w, y, c=.21, cf=None):
    """Rounded rectangle in plan (8 corners) at height y."""
    cf = c if cf is None else cf
    L = x1 - x0
    a, f = min(L, 2 * w) * c, min(L, 2 * w) * cf
    return [P(x0, y, w - f), P(x0 + f * .8, y, w), P(x1 - a, y, w), P(x1, y, w - a), P(x1, y, -w + a), P(x1 - a, y, -w), P(x0 + f * .8, y, -w), P(x0, y, -w + f)]


def loft(g, rings, mat, name, cap=True, mats=None, **kw):
    n = len(rings[0])
    V = [p for r in rings for p in r]
    ctr = np.mean(V, 0)
    F = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(len(rings) - 1) for i in range(n)]

    def out(c):
        d = c - ctr
        return (d[0], d[1] * .35, d[2] * 1.4)
    if mats is None:
        K.skin(g, V, F, mat, out=out, back=False, rim=False, name=name, flat=False, **kw)
    if cap:
        K.poly(g, rings[-1], mat, out=(0, 1, 0), back=False, rim=False, name=name + "top", flat=False, **kw)


def cowl_gfx(c):
    x, y, h = c.P[:, 0], c.P[:, 1], np.abs(c.P[:, 2] - 8)
    g = np.zeros(len(x), int)
    s = y - .22 * (x - 38)
    g[s < 16.0] = 6
    g[(s > 16.0) & (s < 16.35)] = 3
    g[(s > 20.9) & (s < 21.7)] = 2
    if abs(c.n[2]) > .8:
        g[M.lettering("FALX", (38.55, 18.6), .40)(c)] = 2
    if c.n[0] > .7:
        g[(h < 1.5) & (y > 17.4) & (y < 20.2) & ((y / .7) % 1 < .5)] = 6
    if c.n[1] > .8:
        g[h < .8] = 2
    return g


LEGC = (72, 75, 82)
LEG = M.DARKMETAL.but(name="legpaint", color=LEGC, wear=.10, dirt=.12, edge=.2)


def outboard(b, v):
    x, y = STEER
    # clamp bracket on the transom (stays with the boat)
    for h in (1.75,):
        b.box(P(32.9 + .4, 7.2, h - .3), P(35.0, 14.2, h + .3), LEG, sym=True, name="clamp")
        b.box(P(31.5, 13.2, h - .45), P(35.0, 14.2, h + .45), LEG, sym=True, name="clamp")
        b.box(P(31.4, 10.6, h - .45), P(31.9, 13.4, h + .45), LEG, sym=True, name="clamp")
        b.cyl(P(31.2, 11.6, h), "x", .65, .5, M.STEEL, sides=8, name="clampscrew", sym=True)
    bolts(b, [P(33.45, yy, 2.6) for yy in (7.7, 9.9, 12.0)], .26, up=(1, 0, 0), sym=True)
    b.box(P(33.3, 7.3, -2.9), P(33.5, 12.6, 2.9), LEG, name="clampplate")
    b.tube(P(34.3, y + .2, -2.6), P(34.3, y + .2, 2.6), .5, M.STEEL, sides=8, name="tilttube")
    # turning part: swivel bracket with the steering arm
    o = b.group("Outboard", P(x, 0, 0))
    o.cyl(P(x, 10.4, 0), "y", .95, 6.4, LEG, sides=8, name="swivel")
    o.box(P(x - 1.0, 11.8, -1.35), P(x + .9, 13.9, 1.35), LEG, name="swivelhead")
    o.box(P(x - .7, 7.3, -1.2), P(x + .7, 8.4, 1.2), LEG, name="swivelfoot")
    o.beam(P(x, 14.05, 0), P(x - 2.4, 14.25, 0), 1.0, .4, M.STEEL, name="steerarm")
    o.cyl(P(x - 2.2, 14.55, 0), "y", .35, .5, M.CHROME, sides=8, name="steerpin")
    # tilting part
    t = o.group("Tilt", P(x, y, 0))
    t.box(P(x + .85, 11.9, -1.7), P(x + 2.0, 14.0, 1.7), LEG, name="mount")
    t.box(P(x + .8, 7.6, -1.35), P(x + 1.9, 8.8, 1.35), LEG, name="mount")
    for h in (1.55,):
        t.cyl(P(x + 1.1, 12.9, h), "z", .55, .5, M.RUBBER, sides=8, name="damper", sym=True)
    # powerhead: pan, cowling in the boat's colour, air intake at the back, carrying handle
    pan = BLK.but(name="cowlpan", color=(44, 46, 51))
    x0 = x - 1.4
    loft(t, [oct_ring(x0 + 1.2, x0 + 7.6, 2.3, 13.6), oct_ring(x0 + .4, x0 + 8.6, 3.0, 14.7)], pan, "pan", cap=False)
    t.box(P(x0 + 1.4, 13.4, -2.0), P(x0 + 7.4, 13.7, 2.0), pan, name="panfloor")
    t.box(P(x0 + .3, 14.6, -2.2), P(x0 + 8.8, 15.0, 2.2), RUB, name="cowlseal")
    t.box(P(x0 + 1.9, 14.6, -3.1), P(x0 + 7.4, 15.0, 3.1), RUB, name="cowlseal")
    cowl = painted("cowling", wear=0, density=7.5, graphics=cowl_gfx, asym=True, dirt=.3, edge=.10)
    rings = [oct_ring(x0 + .25, x0 + 8.85, 3.15, 14.95), oct_ring(x0 + .05, x0 + 9.2, 3.35, 17.0), oct_ring(x0 + .15, x0 + 9.1, 3.3, 20.2),
             oct_ring(x0 + .7, x0 + 8.4, 2.9, 22.2), oct_ring(x0 + 1.7, x0 + 7.0, 2.1, 23.1)]
    loft(t, rings, cowl, "cowling", density=7.5, crease=16)
    t.box(P(x0 + 6.6, 22.0, -1.6), P(x0 + 8.0, 22.9, 1.6), pan, rot_=(0, 0, -34), name="intake")
    t.box(P(x0 + 9.0, 15.4, -1.1), P(x0 + 9.55, 16.3, 1.1), pan, name="cowllatch")
    t.box(P(x0 - .15, 15.6, -1.3), P(x0 + .2, 17.2, 1.3), pan, name="frontplate")
    t.cyl(P(x0 - .1, 16.4, .7), "x", .3, .3, M.CHROME, sides=8, name="keylock")
    # exhaust housing, tapering down to the splash plate
    t.box(P(x + 1.6, 9.6, -1.35), P(x + 5.6, 13.6, 1.35), LEG, name="housing")
    t.box(P(x + 1.8, 3.5, -1.1), P(x + 5.0, 9.8, 1.1), LEG, name="housing")
    t.beam(P(x + 5.3, 10.8, 0), P(x + 4.6, 3.6, 0), 1.7, 1.1, LEG, up=(1, 0, 0), name="housingback")
    t.beam(P(x + 1.75, 12.0, 0), P(x + 1.85, 3.6, 0), 1.5, .7, LEG, up=(1, 0, 0), name="housingfront")
    t.box(P(x + 2.2, 5.6, -1.2), P(x + 4.4, 9.2, 1.2), painted("legflash", "secondary", wear=.05, dirt=.4, graphics=lambda c: np.where((c.P[:, 1] / 1.2 - c.P[:, 0] / 2.4) % 1 < .5, 1, 2)), name="legflash")
    t.box(P(x + 1.4, 3.1, -1.75), P(x + 5.4, 3.55, 1.75), LEG, name="splashplate")
    t.box(P(x + 5.3, 11.0, -.45), P(x + 5.75, 11.7, .45), DARK, name="relief")
    # lower unit: strut, anti-ventilation plate, torpedo, skeg, water intakes, zinc
    t.box(P(x + 1.9, -1.4, -.72), P(x + 4.6, 3.2, .72), LEG, name="strut")
    t.beam(P(x + 1.75, 3.2, 0), P(x + 1.5, -1.6, 0), .8, .8, LEG, up=(1, 0, 0), name="strutfront")
    t.beam(P(x + 4.7, 3.2, 0), P(x + 4.5, -1.2, 0), .8, .8, LEG, up=(1, 0, 0), name="strutback")
    t.box(P(x + 1.5, .72, -1.5), P(x + 7.2, 1.08, 1.5), LEG, name="plate")
    t.box(P(x + 3.6, .70, -2.15), P(x + 7.4, 1.06, 2.15), LEG, name="plate")
    t.box(P(x + 5.8, -.1, -.25), P(x + 6.9, .75, .25), ZINC, name="anode")
    py = PROP[1]
    t.cyl(P(x + 3.3, py, 0), "x", 1.02, 4.0, LEG, sides=12, name="torpedo")
    t.cyl(P(x + 1.1, py, 0), "x", .82, .7, LEG, sides=8, name="torpedo")
    t.cyl(P(x + .65, py, 0), "x", .5, .6, LEG, sides=8, name="torpedo")
    t.beam(P(x + 2.4, py - .6, 0), P(x + 3.5, -3.6, 0), .34, 2.1, LEG, up=(1, .3, 0), name="skeg")
    t.beam(P(x + 3.6, py - .6, 0), P(x + 3.9, -3.6, 0), .32, 1.5, LEG, up=(1, .1, 0), name="skeg")
    for k in range(3):
        t.box(P(x + 2.3 + k * .6, -.5, .7), P(x + 2.6 + k * .6, .3, .78), DARK, sym=True, name="waterintake")
    # propeller: three wide blades at an angle on a hollow hub, the exhaust leaves through it
    p = t.group("Prop", P(PROP[0], py, 0))
    al = M.ALU.but(name="propalu", color=(150, 154, 160), reflect="medium", dirt=.05)
    p.cyl(P(PROP[0] - .15, py, 0), "x", .82, 2.2, al, sides=8, name="hub", cap=DARK)
    p.cyl(P(PROP[0] + .95, py, 0), "x", .92, .3, al, sides=8, name="hubring", cap=DARK)
    p.cyl(P(PROP[0] + 1.05, py, 0), "x", .4, .5, M.STEEL, sides=8, name="propnut")

    def blade(g):
        c = P(PROP[0], py, 0)
        a = 50
        g.box(c + [-.75, .6, -.12], c + [.75, 1.2, .12], al, rot_=(0, a, 0), pivot=c, name="blade")
        g.box(c + [-1.1, 1.05, -.1], c + [1.05, 1.75, .1], al, rot_=(0, a - 5, 3), pivot=c, name="blade")
        g.box(c + [-.8, 1.7, -.09], c + [.9, 2.12, .09], al, rot_=(0, a - 9, 6), pivot=c, name="blade")
    p_parts = p.radial(P(PROP[0], py, 0), "x", 3, blade)
    return p_parts


# ---------------------------------------------------------------- cargo

def _weave(c):
    k = {"up": (0, 2), "down": (0, 2), "east": (2, 1), "west": (2, 1)}.get(c.face, (0, 1))
    a, b = c.P[:, k[0]] / .55, c.P[:, k[1]] / .4
    return np.where((np.floor(a) + np.floor(b)) % 2 < 1, .74, 1.08)


def _fish(c):
    t = c.P[:, 1] - c.part.c[1]
    over = np.full((len(c.P), 3), np.nan)
    m = 1 + .16 * (((c.P[:, 0] + c.P[:, 2]) / .35) % 1 < .5) * (np.abs(t) < .3)
    return m, over


def fish(g, c, L, ry, rz, color):
    """A fat trout: body in three boxes, tail fin, eye."""
    F = frame_along((math.cos(math.radians(rz)) * math.cos(math.radians(ry)), math.sin(math.radians(rz)), -math.cos(math.radians(rz)) * math.sin(math.radians(ry))))
    m = M.Mat("fishskin", color, pattern=_fish, grain=.05, edge=.12, dirt=0)
    belly = m.but(color=(206, 204, 190), pattern=None)
    at = lambda *d: c + F @ np.array(d, float)
    g.beam(at(-L * .28, 0, 0), at(L * .22, 0, 0), .75, 1.35, m, name="fish", face_mats={"down": belly})
    g.beam(at(-L * .5, -.05, 0), at(-L * .26, 0, 0), .6, .95, m, name="fish")
    g.beam(at(L * .2, 0, 0), at(L * .40, .05, 0), .45, .8, m, name="fish")
    g.beam(at(L * .38, .05, 0), at(L * .55, .1, 0), .16, 1.5, m, name="fishtail")
    g.beam(at(-L * .05, .8, 0), at(L * .12, .75, 0), .12, .5, m, name="fishfin")
    g.beam(at(-L * .43, .15, 0), at(-L * .37, .15, 0), .68, .22, M.Mat("fisheye", (20, 20, 24), dirt=0), name="fisheye")


def cargo(g):
    """On the lid: a crate, the fuel can, a coil of rope, a fish basket and the landing net, all lashed down; two rods in their holders.
    The middle behind x = 26 stays free for the motor when it is tilted up."""
    x0, x1, y, h = LOCKER
    crate(g, 21.8, 28.0, y, y + 4.9, 3.7, 9.2, mark="42", tone=(172, 130, 80))
    # jerry can
    a, c0 = P(21.9, y, -8.8), P(24.4, y + 4.7, -4.3)
    g.box(a, c0, REDCAN.but(pattern=lambda c: np.where(np.abs(np.abs(c.P[:, 2] - 1.45) - np.abs(c.P[:, 1] - y - 2.3) * .9) < .16, .7, 1.0)), name="can")
    g.box(a + [.15, 4.6, .3], P(24.25, y + 5.1, -4.7), REDCAN, name="can")
    for s in (-.45, .45):
        g.beam(P(23.15 + s, y + 5.7, -7.6), P(23.15 + s, y + 5.7, -5.8), .35, .35, REDCAN, name="canhandle")
    for z in (-7.6, -5.8):
        g.box(P(22.5, y + 5.0, z - .2), P(23.8, y + 5.85, z + .2), REDCAN, name="canhandle")
    g.tube(P(23.15, y + 5.0, -4.9), P(23.15, y + 6.0, -4.5), .5, BLK, sides=8, name="spout")
    coil(g, P(24.2, y, -.3), 2.3, 3)
    # basket with the catch
    bx0, bx1, bz0, bz1, by = 25.6, 30.6, -9.0, -4.4, y + 3.0
    wk = M.Mat("hamperweave", (170, 128, 76), pattern=_weave, grain=.05, edge=.10, dirt=.3)
    for lo, hi in (((bx0, bz0), (bx1, bz0 + .4)), ((bx0, bz1 - .4), (bx1, bz1)), ((bx0, bz0 + .3), (bx0 + .4, bz1 - .3)), ((bx1 - .4, bz0 + .3), (bx1, bz1 - .3))):
        g.box(P(lo[0], y, lo[1]), P(hi[0], by, hi[1]), wk, name="basket")
    for p1, p2 in ((P(bx0, by, bz0), P(bx1, by, bz0)), (P(bx0, by, bz1), P(bx1, by, bz1)), (P(bx0, by, bz0), P(bx0, by, bz1)), (P(bx1, by, bz0), P(bx1, by, bz1))):
        g.beam(p1, p2, .6, .5, wk, name="basketrim", ext=.25)
    g.box(P(bx0 + .3, y + 1.6, bz0 + .3), P(bx1 - .3, y + 1.9, bz1 - .3), M.Mat("leafgreen", (82, 104, 52), grain=.12, mottle=.2, dirt=0), name="basketfill")
    fish(g, P(28.0, y + 2.9, -7.6), 4.6, 8, 6, (112, 126, 120))
    fish(g, P(28.1, y + 2.8, -6.3), 4.2, -14, 3, (146, 122, 84))
    fish(g, P(28.4, y + 3.5, -5.6), 5.0, 22, 16, (104, 122, 134))
    # landing net: laid over the crate, the handle towards the bow
    c, r = P(25.4, y + 5.5, 6.6), 2.5
    g.ring(c, "y", r, .32, .32, M.ALU.but(name="nethoop"), sides=12, name="hoop")
    mesh = M.Mat("netmesh", (52, 98, 84), grain=.05, edge=0, dirt=.2, alpha=lambda q: (np.hypot(q.P[:, 0] - c[0], q.P[:, 2] - c[2]) < r - .1) & (((q.P[:, 0] / .62) % 1 < .34) | ((q.P[:, 2] / .62) % 1 < .34)), density=6)
    g.box(c - [r, .22, r], c + [r, -.12, r], mesh, name="netmesh", skip=("north", "south", "east", "west"))[0].occ = [((0, 0, 0), (.01, .01, .01))]
    g.tube(c - [r - .1, 0, 0], c - [r + 5.6, .0, 1.6], .26, M.ALU.but(name="nethandle"), sides=4, name="nethandle")
    g.tube(c - [r + 3.9, .0, 1.1], c - [r + 5.7, .0, 1.62], .36, BLK, sides=8, name="netgrip")
    # lashing straps
    def strap(pts, w=.8):
        g.path(pts, w, STRAP, h=.14, name="strap", skip=("east", "west", "down"))
    for x in (23.2, 27.0):
        strap([P(x, y - .9, h + .38), P(x, y + .1, h + .30), P(x, y + 4.95, 9.38), P(x, y + 5.05, 9.1), P(x, y + 5.05, 3.8), P(x, y + 4.9, 3.58), P(x, y + .05, 3.2)])
        g.box(P(x - .55, y + 2.6, 9.4), P(x + .55, y + 3.8, 9.85), M.STEEL, name="ratchet")
    strap([P(23.15, y - .9, -h - .38), P(23.15, y + .1, -h - .30), P(23.15, y + 4.6, -8.98), P(23.15, y + 5.18, -8.4), P(23.15, y + 5.18, -4.6), P(23.15, y + 4.6, -4.15), P(23.15, y + .05, -3.7)])
    strap([P(28.2, y - .9, -h - .38), P(28.2, y + .1, -h - .30), P(28.2, y + 3.3, -9.3), P(28.2, y + 4.5, -6.9), P(28.2, y + 3.3, -4.05), P(28.2, y + .05, -3.6)], .6)
    # rods in the gunwale holders
    for s, col in ((1, (196, 40, 32)), (-1, (40, 84, 160))):
        f = sheer(25.4, .3, .7)
        f[2] = 8 + s * (f[2] - 8)
        d = np.array([.42, 1, s * .04])
        d /= np.linalg.norm(d)
        g.tube(f, f + d * 3.2, .34, M.Mat("corkgrip", (176, 132, 84), grain=.1, mottle=.12, edge=.1), sides=8, name="rodgrip")
        g.tube(f + d * 3.0, f + d * 11.0, .15, M.BLACKMETAL, sides=4, name="rod")
        g.tube(f + d * 10.8, f + d * 17.5, .10, M.Mat("rodtip", col, edge=.1), sides=4, name="rod")
        q = f + d * 2.6 + np.array([.62, -.25, 0])
        g.cyl(q, "z", .62, .8, M.BLACKMETAL, cap=M.CHROME, sides=8, name="reel")
        g.beam(q + [0, 0, s * .5], q + [.7, .3, s * .5], .2, .2, M.CHROME, name="reelcrank")
        for e in (5.5, 8.5, 12, 15):
            g.box(f + d * e + [.05, -.12, -.12], f + d * e + [.42, .12, .12], M.CHROME, name="rodeye")


# ---------------------------------------------------------------- the lid that hides the water inside the hull

def hide_water(v, y=13.0, t=.1, inset=.34):
    g = v.group("HideWater", (8, 0, 8))
    m = M.Mat("lid", (120, 120, 120), grain=0, mottle=0, edge=0, dirt=0, ao=0, density=.05)
    o = outline(y, inset)
    o[0] = (TRANSOM - .3, o[0][1])
    for (xa, ha), (xb, hb_) in zip(o[:-1], o[1:]):
        g.box(P(xb, y - t, -min(ha, hb_)), P(xa, y, min(ha, hb_)), m, name="lid")
        if abs(ha - hb_) < .02:
            continue
        a, b = P(xa, y - t / 2, ha), P(xb, y - t / 2, hb_)
        L = np.linalg.norm(b - a)
        n = np.array([-(b - a)[2], 0, (b - a)[0]]) / L         # inwards
        if n[2] > 0:
            n = -n
        # deep enough to meet the straight box, never through the other side
        w = abs(ha - hb_) * abs(xa - xb) / L + .05
        g.beam(a + n * w / 2, b + n * w / 2, w, t, m, name="lid", sym=True)
    return o


# ---------------------------------------------------------------- everything

def build_into(v, animate=True):
    b = v.group("Body", (8, 0, 8))
    on = b.group("LightsOn", P(-24, 19, 0))
    load = b.group("Loaded", P(26, 13, 0))
    hull(b)
    inside(b)
    bow(b, on)
    n0 = len(b.parts)
    seat(b, SEATS[0], SEAT_H)
    s = b.parts[n0:]
    b.instance(s, (0, 0, -2 * SEAT_H), "R")
    for tag, z in (("F", 0), ("G", -2 * SEAT_H)):
        b.instance(s, (SEATS[1] - SEATS[0], 0, z + (FRONT_H - SEAT_H) * (1 if z == 0 else -1)), tag)
    console(b, v)
    locker(b)
    stern_light(b, on)
    outboard(b, v)
    cargo(load)
    return b


def build():
    v = Vehicle("motorboat")
    build_into(v)
    hide_water(v)
    # full left: the propeller's end swings to port and pushes the bow to port
    v.steer({"Outboard": (0, -LOCK, 0), "SteeringWheel": (0, 0, 150)})
    v.anim("tilt", 11, {0: {"Tilt": dict(rot=(0, 0, 0))}, 10: {"Tilt": dict(rot=(0, 0, TILT))}})
    v.anim("prop", 36, {0: {"Prop": dict(rot=(0, 0, 0))}, 35: {"Prop": dict(rot=(360, 0, 0))}})
    v.toggle("lights", "LightsOn")
    v.toggle("loaded", "Loaded")
    return v, dict(width=1024, density=5.0, dirt=.35, dirt_height=8.0, isolate=("HideWater", "Prop", "Loaded"))
