"""FALX 42 personal watercraft: a two-seater with a V hull of cut facets (vkit.skin), foot wells, a stepped seat and a jet pump
whose nozzle swings with the handlebars.

Keel y = 0, water line y = 3.5, bow at x = -17, stern platform to x = 29. Points are P(x, y, h), h px left of the centre line."""
import math

import numpy as np

from vkit import mats as M
from vkit import skin as K
from vkit.shape import Vehicle, euler, rot, v3

from .snowmobile import GLOSS, LENS, LENS_ON, PB, SMOKE, P, screen, unit

LOCK = 27                                           # handlebars; the nozzle swings a little less
LOCK_JET = 22
POST, RAKE = (-2.85, 9.75, 8.0), 27.0               # steering column, leaning back
JET = (25.0, 2.45)                                  # pivot of the nozzle
SEAT_Y = [(4.2, 15.2, 1.5), (5.9, 15.3, 2.0), (8.4, 14.9, 2.5), (11.8, 14.9, 2.75), (13.4, 15.2, 2.75), (14.7, 15.75, 2.7), (18.6, 15.7, 2.6), (21.2, 16.1, 2.25),
          (22.1, 15.7, 1.95)]                       # top of the cushion: x, y, half width


# ------------------------------------------------------------------ materials
def livery(c):
    """Hood: two darts running to the bow, a thin line outside them; 0 own colour, 2 secondary, 3 accent, 6 black."""
    x, s = c.P[:, 0], np.abs(c.P[:, 2] - 8)
    g = np.zeros(len(x), int)
    if c.n[1] < -.5:
        return np.full(len(x), 6)
    e = 1.0 + .20 * (x + 16)
    w = .14 + .062 * (x + 16)
    g[(np.abs(s - e) < w) & (x > -15.2)] = 2
    g[(s > e + w + .24) & (s < e + w + .64) & (x > -8.8)] = 3
    g[x > -1.2] = 6                                 # console
    return g


def side_gfx(c):
    """Fairing: the name on a black flash, a raked slash behind it."""
    x, y = c.P[:, 0], c.P[:, 1]
    v = x - .8 * (y - 10)
    g = np.select([v > 3.0, v > 2.5, v > 1.0, v > .55], [6, 1, 2, 3], 0)
    top = 11.95 + .05 * x
    g = np.where((y < top) & (y > top - 2.2) & (v > -8.6) & (v < .2), 6, g)
    g = np.where((y < top - 2.4) & (y > top - 2.72) & (v > -8.2) & (v < .2), 3, g)
    return np.where(M.lettering("FALX", (-1.65, 10.45), .26)(c), 5, g)


def deck_gfx(c):
    """Strip above the bumper: raked blocks towards the stern."""
    v = c.P[:, 0] - .9 * c.P[:, 1]
    return np.select([(v > 9.6) & (v < 10.2), (v > 10.7) & (v < 11.9), (v > 12.4) & (v < 14.8)], [3, 2, 2], 0)


def pod_gfx(c):
    """Seat base: slashes in front of the board, a line under the seat."""
    x, y = c.P[:, 0], c.P[:, 1]
    v = x + .9 * (y - 10)
    return np.select([(v > 9.0) & (v < 9.5), (v > 9.9) & (v < 11.7), (v > 12.1) & (v < 12.4), v > 22.6], [3, 2, 3, 6], 0)


PT = M.PAINT.but(name="skipaint", graphics=livery, wear=.03, edge=.13, density=6, seamless=True)
PP = PT.but(name="skiplain", graphics=None)
PS = PT.but(name="skiside", graphics=side_gfx, asym=True, density=7)
PD = PT.but(name="skideck", graphics=deck_gfx)
POD = PT.but(name="skipod", graphics=pod_gfx)
TRIM = M.ACCENT.but(name="skitrim", wear=.03, density=5)


def _gel(c):
    """White gelcoat: a tide mark, faint scratches from the beach."""
    q = c.P * [.07, 1, 1]
    return .97 + .07 * (M.vnoise(q, .4, 5) - .5) - .10 * M.smooth(M.vnoise(q, .5, 15), .80, .92)


GEL = M.WHITE.but(name="gelcover", color=(222, 223, 218), pattern=_gel, density=4.5, dirt=.6, seamless=True, reflect="weak", ao=.22)     # hardly any baked shade: it swims


def hull_side(c):
    """Dark gelcoat between chine and bumper: name, registration, speed lines."""
    x, y = c.P[:, 0], c.P[:, 1]
    out = np.full((len(x), 3), np.nan)
    if abs(c.n[2]) < .5:
        return out
    k = 3.35 + .075 * np.clip(-x - 1, 0, 20) ** 1.35            # follows the chine up to the bow
    out[(y > k + .15) & (y < k + .45) & (x > -13) & (x < 23.4)] = (222, 223, 218)
    for a, b, h in ((-1.6, .2, 5.6), (-3.0, .5, 5.0), (-4.4, .8, 4.4)):
        v = x + .9 * (y - 5)
        out[(np.abs(y - h) < .16) & (v > a + 1.4) & (v < b + 5.0)] = (150, 153, 160)
    out[M.lettering("FALX", (12.6, 5.2), .50)(c)] = (232, 233, 228)
    out[M.lettering("FX 42", (-5.7, 6.35), .20)(c)] = (232, 233, 228)
    return out


HULL = M.Mat("hullcover", (47, 49, 55), pattern=hull_side, grain=.03, mottle=.04, edge=.12, dirt=.6, density=6, seamless=True, asym=True, ao=.6)
HULLP = HULL.but(name="hullcoverplain", pattern=None, asym=False, density=4)


def _mat(c):
    """Foam mat: diamond grooves, a plain border line."""
    if abs(c.n[1]) < .5:
        return np.ones(len(c.P))
    a, b = (c.P[:, 0] + c.P[:, 2]) / 1.25, (c.P[:, 0] - c.P[:, 2]) / 1.25
    return np.where((a % 1 < .2) | (b % 1 < .2), .55, 1.08)


MAT = M.Mat("foam", (74, 77, 84), pattern=_mat, grain=.05, edge=.10, dirt=.5, density=6)
BUMP = M.RUBBER.but(name="bumperrubber", color=(33, 34, 38), dirt=.4, edge=.2, density=4)


def seat_tex(c):
    """Gripper cover: ribs where you sit, piping along the edges, a cross seam at the step."""
    x, s = c.P[:, 0], np.abs(c.P[:, 2] - 8)
    m = 1 + .10 * (M.vnoise(c.P, .45, 8) - .5)
    top = (c.n[1] > .6) & (np.abs(c.n[2]) < .3)
    m = m * np.where(top & (s < 1.2) & ((x / 1.1) % 1 < .24) & (x > 6.4) & (np.abs(x - 14.2) > 1.0), .60, 1.0)
    out = np.full((len(x), 3), np.nan)
    out[top & (np.abs(s - 1.5) < .10) & ((x / .8) % 1 < .62)] = (186, 186, 180)
    return m, out


SEAT = M.SEAT.but(name="skiseat", pattern=seat_tex, density=5)


def seat_side(c):
    """Coloured vinyl in the flanks of the cushion, sewn on."""
    x, y = c.P[:, 0], c.P[:, 1]
    v = x + .8 * (y - 14)
    return np.where(((v > 6.6) & (v < 12.6)) | ((v > 15.6) & (v < 20.6)), 2, 6)


def seat_seam(c):
    v = c.P[:, 0] + .8 * (c.P[:, 1] - 14)
    m = 1 + .08 * (M.vnoise(c.P, .45, 8) - .5)
    return m * np.where(np.min([np.abs(v - k) for k in (6.6, 12.6, 15.6, 20.6)], 0) < .16, .5, 1.0)


SEATS = M.PAINT.but(name="seatvinyl", graphics=seat_side, pattern=seat_seam, grain=.04, mottle=.05, edge=.08, wear=0, density=5, reflect=None)
SEATB = M.SEAT.but(name="seatback", pattern=lambda c: 1 + .1 * (M.vnoise(c.P, .45, 8) - .5), density=5)
BORE = M.BLACKMETAL.but(name="bore", color=(11, 11, 13), edge=.04)
TUNNEL = M.BLACKMETAL.but(name="jettunnel", color=(30, 31, 35), wear=0)
INOX = M.STEEL.but(name="inox", color=(182, 186, 192))
PUMP = M.CASTALU.but(name="pump", color=(150, 153, 158))


# ------------------------------------------------------------------ hull and bodywork: one mesh, so that all seams close
# x, y, half width. K edge of the flat pad under the keel, H chine, R bumper rail, G gunwale; hood: A spine, E edge, L lamp band,
# C crease of the fairing, B its lower edge over the foot well
ROWS = dict(
    K=[(-16.1, 8.4, .35), (-12.9, 4.6, .5), (-8.6, 1.7, .9), (-3.4, .35, 1.5), (3, .1, 2.2), (12, .12, 2.2), (20.4, .12, 2.2), (25.6, .05, 2.2)],
    H=[(-16.4, 8.9, 1.0), (-12.8, 6.5, 3.0), (-8.4, 4.5, 5.2), (-3.2, 3.2, 6.6), (3, 2.7, 7.2), (12, 2.6, 7.3), (20.4, 2.6, 7.25), (25.6, 2.6, 7.0)],
    R=[(-16.8, 9.6, 1.6), (-13.2, 9.0, 4.6), (-8.6, 8.2, 7.0), (-3.2, 7.5, 8.1), (3, 7.05, 8.5), (12, 6.9, 8.5), (20.4, 6.9, 8.4), (25.6, 6.9, 8.0)],
    G=[(-16.5, 10.3, 1.4), (-13.0, 9.9, 4.2), (-8.6, 9.3, 6.6), (-3.2, 8.7, 7.8), (3, 8.4, 8.15), (12, 8.35, 8.15), (20.4, 8.2, 8.05), (25.0, 7.3, 7.8)],
    A=[(-15.9, 11.0, .5), (-12.9, 12.4, 1.0), (-9.0, 13.7, 1.4), (-5.2, 14.7, 1.8), (-1.8, 15.3, 2.0), (2.0, 15.3, 1.8), (4.7, 15.0, 1.6)],
    E=[(-15.9, 10.8, 1.3), (-12.7, 11.6, 3.3), (-8.6, 12.5, 4.6), (-4.9, 13.4, 5.1), (-1.4, 14.2, 4.8), (2.2, 14.2, 4.0), (4.9, 13.8, 3.1)],
    L=[(0, 0, 0), (-12.7, 10.5, 3.9), (-8.4, 11.0, 5.6)],
    C=[(0, 0, 0)] * 3 + [(-4.2, 11.3, 6.6), (-.6, 11.6, 6.2), (2.8, 11.7, 4.9), (5.4, 11.6, 3.7)],
    B=[(0, 0, 0)] * 4 + [(.4, 8.8, 5.8), (3.2, 9.2, 4.6), (5.6, 9.6, 3.5)])


def two(*facets):
    return [[n + m for n in f.split()] for f in facets for m in ("", "-")]


def strip(a, b, k0, k1):
    return [f"{a}{k} {a}{k+1} {b}{k+1} {b}{k}" for k in range(k0, k1)]


def shell(b):
    """Returns name -> point; a trailing - is the right side."""
    ix, V = {}, []
    for tag, row in ROWS.items():
        for k, (x, y, h) in enumerate(row):
            for s, m in ((1, ""), (-1, "-")):
                ix[f"{tag}{k}{m}"] = len(V)
                V.append(P(x, y, s * h))
    pad = [f"K{k} K{k+1} K{k+1}- K{k}-".split() for k in range(6)]
    bottom = two(*strip("K", "H", 0, 7))
    side = two(*strip("H", "R", 0, 7))
    deck = two(*strip("R", "G", 0, 7))
    nose = [f"{a}0 {c}0 {c}0- {a}0-".split() for a, c in ("KH", "HR", "RG", "GE")]
    hood = two(*strip("A", "E", 0, 6)) + [f"A{k} A{k+1} A{k+1}- A{k}-".split() for k in range(6)] + ["A0 E0 E0- A0-".split()]
    band = two("E0 E1 L1 G0", "E1 E2 L2 L1")
    fair = two("G0 L1 G1", "L1 L2 G2 G1", "E2 E3 L2", "L2 E3 C3", "L2 C3 G3 G2", *strip("E", "C", 3, 6), "C3 C4 B4 G3", *strip("C", "B", 4, 6))
    every = pad + bottom + side + deck + nose + hood + band + fair
    V = K.planarize(V, [[ix[n] for n in f] for f in every], 250)

    def put(facets, mat, **kw):
        use = sorted({ix[n] for f in facets for n in f})
        K.skin(b, [V[i] for i in use], [tuple(use.index(ix[n]) for n in f) for f in facets], mat, flat=False, **{"back": PB, **kw})

    def outw(c):
        return c - np.array([np.clip(c[0], -9, 21), 8.0, 8])
    put(pad, GEL, out=(0, -1, 0), name="keel", back=False)
    put(bottom, GEL, out=lambda c: (-.4 if c[0] < -9 else 0, -1, .1 * (c[2] - 8)), name="bottom", back=False)
    put(side, HULL, out=lambda c: (-3 if c[0] < -9 else 0, 0, c[2] - 8), name="side", back=False)
    put(nose[:1], GEL, out=(-1, -.4, 0), name="keelstem", back=False, rim=False)
    put(nose[1:2], HULLP, out=(-1, -.2, 0), name="stem", back=False, rim=False)
    put(deck, PD, out=lambda c: (-3 if c[0] < -9 else 0, .3, c[2] - 8), name="deck", back=False, rim=False)
    put(nose[2:], GLOSS, out=(-1, 0, 0), name="nose", back=False, rim=False)
    put(hood, PT, out=lambda c: (-.6 if c[0] < -12 else 0, 1, 0), name="hood")
    put(band, GLOSS, out=outw, name="band", rim=False)
    put(fair, PS, out=lambda c: (-2 if c[0] < -9 else 0, 0, c[2] - 8), name="fairing", rimmat=PB)
    return lambda n: V[ix[n]]


def hull(b, p):
    # spray rails: two strakes a side and the chine
    for f, k0, k1 in ((.30, 1, 6), (.80, 1, 6)):
        q = [p(f"K{k}") * (1 - f) + p(f"H{k}") * f for k in range(k0, k1 + 1)] + [p("K7") * (1 - f) + p("H7") * f - [1.6, 0, 0]]
        q[0] = q[0] + [-.3, .45, 0]                 # runs out into the hull
        b.path([a + [0, -.04, 0] for a in q], .5, GEL, h=.42, sym=True, name="strake")
    b.path([p(f"H{k}") + [0, -.02, .02] for k in range(8)], .62, HULLP, h=.42, sym=True, name="chine")
    # sponsons: fins bolted to the hull side
    a, e = p("H6") * .74 + p("R6") * .26, p("H7") * .74 + p("R7") * .26
    a, e = a + [-1.7, 0, .25], e + [-.7, 0, .3]
    b.beam(a, e, .7, 1.15, PB, name="sponson", sym=True)
    b.beam(a + [-1.4, .15, -.25], a + [.1, 0, 0], .6, .9, PB, name="sponson", sym=True)
    b.beam(a + [.2, -.55, .3], e + [0, -.55, .3], .5, .35, PB, name="sponsonfin", sym=True)
    for t in (.12, .5, .88):
        o = a + (e - a) * t
        b.box(o + [-.18, .02, .3], o + [.18, .38, .42], INOX, name="bolt", sym=True)
    # bumper all round, with a coloured insert
    r = [p(f"R{k}") for k in range(8)]
    stern = [P(26.9, 6.75, 7.6), P(28.7, 6.7, 6.2), P(29.05, 6.7, 4.4)]
    b.path([q + [0, .05, .12] for q in r] + stern, .95, BUMP, h=.9, sym=True, name="bumper")
    b.beam(P(29.05, 6.7, -4.4), P(29.05, 6.7, 4.4), .95, .9, BUMP, name="bumper", ext=.2)
    ins = [q + [0, .05, .47] for q in r[2:]] + [P(27.05, 6.75, 8.0)]
    b.path(ins, .4, TRIM, h=.32, sym=True, name="insert")
    b.box(P(-17.35, 9.1, -1.5), P(-16.3, 10.2, 1.5), BUMP, name="bowpad")
    # bow eye for the winch strap
    b.box(P(-15.15, 6.2, -.55), P(-14.3, 7.5, .55), INOX, rot_=(0, 0, 38), name="eyeplate")
    b.path([P(-14.8, 7.15, 0), P(-15.75, 6.75, 0), P(-15.45, 6.0, 0), P(-14.35, 6.05, 0)], .34, INOX, round_=True, name="boweye")


def jet(v, b, p):
    # intake grate in the pad
    b.box(P(12.4, .02, -1.75), P(19.0, .5, 1.75), BORE, name="intake")
    b.box(P(12.0, .0, -2.0), P(12.5, .3, 2.0), PUMP, name="grateend")
    b.box(P(18.9, .0, -2.0), P(19.4, .3, 2.0), PUMP, name="grateend")
    b.box(P(12.0, .0, 1.7), P(19.4, .3, 2.0), PUMP, name="gratebar", sym=True)
    for h in (-1.05, -.35, .35, 1.05):
        b.box(P(12.5, .0, h - .15), P(18.9, .25, h + .15), PUMP, name="gratebar")
    # tunnel with the ride plate, the pump inside
    b.box(P(20.3, .3, -2.25), P(20.7, 5.0, 2.25), TUNNEL, name="tunnel")
    b.box(P(20.4, .02, 2.12), P(25.7, 5.0, 2.4), TUNNEL, name="tunnel", sym=True)
    b.box(P(20.4, 4.8, -2.3), P(25.7, 5.1, 2.3), TUNNEL, name="tunnel")
    b.box(P(20.2, .04, -2.1), P(26.8, .34, 2.1), PUMP, name="rideplate")
    for x in (21.0, 23.6, 26.2):
        b.box(P(x - .2, .0, 1.4), P(x + .2, .1, 1.8), INOX, name="bolt", sym=True)
    b.cyl(P(22.4, JET[1]), "x", 1.95, 3.0, PUMP, sides=12, name="pumphousing")
    b.cyl(P(23.95, JET[1]), "x", 2.08, .45, INOX, sides=12, name="pumpflange")
    b.cyl(P(24.5, JET[1]), "x", 1.6, 1.0, M.DARKMETAL, sides=12, name="venturi")
    b.box(P(24.6, JET[1] + 1.25, -.4), P(25.4, JET[1] + 1.75, .4), INOX, name="hinge")
    b.box(P(24.6, JET[1] - 1.75, -.4), P(25.4, JET[1] - 1.25, .4), INOX, name="hinge")
    # transom
    t = {n: p(n) for n in ("K7", "H7", "R7")}
    up = P(25.6, 6.9, 2.3)
    K.skin(b, [t["K7"], t["H7"], t["R7"], up], [(0, 1, 2, 3)], HULLP, out=(1, 0, 0), sym=True, name="transom", back=False)
    b.box(P(25.3, 5.0, -2.35), P(25.62, 6.9, 2.35), HULLP, name="transommid")
    for h in (4.2, 5.4):
        b.cyl(P(25.75, 1.9 if h < 5 else 2.35, h), "x", .3, .3, INOX, sides=8, name="drain", sym=True)
    b.cyl(P(25.7, 4.5, -5.0), "x", 1.0, .5, PB, sides=8, name="outletring")
    b.cyl(P(25.95, 4.5, -5.0), "x", .72, .9, INOX, cap=BORE, sides=8, name="outlet")
    b.box(P(25.6, 5.25, -.7), P(25.85, 6.25, .7), INOX, name="towplate")
    b.path([P(25.7, 5.75, -.45), P(26.6, 5.75, -.45), P(26.6, 5.75, .45), P(25.7, 5.75, .45)], .3, INOX, round_=True, name="toweye")
    label = M.Mat("label", (236, 196, 40), pattern=lambda c: np.where((np.abs(c.P[:, 2] - 13.3) < .75) & ((c.P[:, 1] / .32) % 1 < .45), .25, 1.0), edge=.05, density=8)
    b.box(P(25.6, 5.15, 4.2), P(25.68, 6.3, 6.4), label, name="label")
    b.box(P(25.6, 5.15, -6.4), P(25.68, 6.3, -4.4), label.but(name="labelr", color=(226, 226, 222), pattern=None), name="label")
    # fold-up boarding step on the left
    b.path([P(25.7, 4.9, 3.9), P(26.6, 4.9, 3.9), P(26.9, 3.4, 3.9), P(26.9, 3.4, 6.3), P(26.6, 4.9, 6.3), P(25.7, 4.9, 6.3)], .42, INOX, round_=True, name="step")
    b.box(P(26.5, 3.2, 4.2), P(27.3, 3.62, 6.0), PB, name="steptread")
    # the nozzle: swings with the handlebars, carries the reverse bucket (raised)
    g = v.group("Nozzle", P(*JET))
    y = JET[1]
    g.cyl(P(25.5, y), "x", 1.42, 1.1, PUMP, sides=12, name="nozzle")
    g.cyl(P(26.5, y), "x", 1.2, 1.2, PUMP, sides=12, name="nozzle")
    g.cyl(P(27.35, y), "x", 1.0, .9, PUMP, cap=BORE, sides=12, name="nozzle")
    g.ring(P(27.75, y), "x", 1.22, .3, .45, INOX, sides=12, name="nozzlelip")
    g.box(P(25.1, y - 1.75, -.35), P(25.7, y + 1.75, .35), INOX, name="pivotlug")
    g.box(P(26.2, y - .3, 1.05), P(26.9, y + .3, 1.65), INOX, name="steerlug", sym=True)
    g.beam(P(26.4, y + .25, 1.75), P(27.0, y + 2.4, 1.75), .3, .8, M.DARKMETAL, name="bucketarm", sym=True)
    a = [(26.0, y + 1.75), (26.9, y + 2.35), (28.0, y + 2.3), (28.9, y + 1.55)]
    for q, e in zip(a[:-1], a[1:]):
        g.beam(P(*q), P(*e), 3.4, .32, PB, name="bucket", ext=.12)
    g.beam(P(27.0, y + 1.95, 1.68), P(28.5, y + 1.7, 1.68), .3, .9, PB, name="bucketside", sym=True)


def nose_details(b, p, on):
    """Lamps, storage hatch in the hood, visor, console."""
    e0, e1, l0, l1 = p("E0"), p("E1"), p("G0"), p("L1")
    q0, q1 = (e0 + (e1 - e0) * .16) * .60 + (l0 + (l1 - l0) * .16) * .40, (e0 + (e1 - e0) * .97) * .56 + (l0 + (l1 - l0) * .97) * .44
    n = unit(np.cross(q1 - q0, (l0 + l1 - e0 - e1) / 2))
    n = -n if n[0] > 0 else n
    kw = dict(up=tuple(n), sym=True, skip=("down",))
    b.beam(q0 + n * .05, q1 + n * .05, .80, .3, M.BLACKMETAL, up=tuple(n), name="lamphousing", sym=True, ext=.1)
    b.beam(q0 + n * .13, q1 + n * .13, .56, .3, M.BLACKMETAL, face_mats={"up": LENS}, name="lens", **kw)
    on.beam(q0 + n * .16, q1 + n * .16, .58, .3, LENS_ON, name="lenson", **kw)
    r0, r1 = p("E1") * .55 + l1 * .45 + [.4, .05, .1], p("E2") * .55 + p("L2") * .45
    n = unit(np.cross(p("E2") - p("E1"), p("L1") - p("E1")))
    n = n if n[2] > 0 else -n
    kw["up"] = tuple(n)
    b.beam(r0 + n * .03, r1 + n * .03, .28, .3, M.BLACKMETAL, face_mats={"up": LENS}, name="drl", **kw)
    on.beam(r0 + n * .06, r1 + n * .06, .30, .3, LENS_ON, name="drlon", **kw)

    # hatch: a lid standing proud of the hood, black seal round it, latch at the rear, hinges at the front
    def at(k, t, f):
        """Point on the hood: column k + t, share f from the spine to the edge."""
        a, e = p(f"A{k}") * (1 - t) + p(f"A{k+1}") * t, p(f"E{k}") * (1 - t) + p(f"E{k+1}") * t
        return a * (1 - f) + e * f
    cols = [(0, .72, .55), (1, .12, .72), (2, 0, .76), (2, .97, .76)]
    A, E = [at(k, t, 0) for k, t, f in cols], [at(k, t, f) for k, t, f in cols]
    A[1], E[1] = at(1, .02, 0), at(1, .02, .72)
    m = [1, 1, -1]

    def lid(lift, grow, mat, name, **kw):
        c = np.mean(A + E, 0) * [1, 1, 0]
        V = [[(q - c) * [grow, 1, 1] + c + [-.25 * lift, lift, 0] for q in r] for r in (A, E)]
        if grow > 1:
            V[1] = [q + [0, -.06, .22] for q in V[1]]
        V = [q * m + [0, 0, 16] for q in V[1]] + [q * m + [0, 0, 16] for q in V[0]] + V[0] + V[1]
        K.skin(b, V, K.grid(4, 4), mat, out=(-.2, 1, 0), name=name, back=False, **kw)
    lid(.10, 1.035, BUMP, "hatchseal", rim=False)
    word = M.stamp(M.text_mask("42"), (-5.4, 0, 8 - 3.5 * .5), (0, 0, 1), (-1, 0, 0), .5)

    def gfx(c):
        g = livery(c)
        x, s = c.P[:, 0], np.abs(c.P[:, 2] - 8)
        return np.where((c.n[1] > .5) & word(c), 5, np.where((s < 2.15) & (x > -8.6) & (x < -5.0) & (s < 2.6 + .3 * (x + 5)), 6, g))
    lid(.30, 1.0, PT.but(name="hatchpaint", graphics=gfx, density=7), "hatch")
    q = at(3, .06, 0) * [1, 1, 0] + [0, .28, 8]
    b.box(q - [.55, .3, .9], q + [.35, .25, .9], PB, rot_=(0, 0, 12), name="latch")
    b.box(q + [-.45, .2, -.4], q + [.1, .4, .4], INOX, rot_=(0, 0, 12), name="latchkey")
    # low smoked visor wrapped round the console
    rows = [[(-4.9, 14.75, 0), (-4.3, 14.6, 1.9), (-2.4, 14.6, 3.5), (.2, 14.6, 4.15)],
            [(-3.0, 16.4, 0), (-2.5, 16.2, 1.7), (-.7, 15.8, 3.1), (1.6, 15.3, 3.95)],
            [(-2.0, 17.1, 0), (-1.6, 16.9, 1.45), (.1, 16.4, 2.85), (2.3, 15.6, 3.8)]]
    V = [P(x, y, s * h) for r in rows for s, c in ((-1, r[:0:-1]), (1, r)) for x, y, h in c]
    K.skin(b, V, K.grid(3, 7), SMOKE, out=(-1, .6, 0), back=PB, name="visor", rimmat=GLOSS, th=.2, ew=.2)
    b.box(P(-1.7, 14.9, -2.1), P(-.3, 16.5, 2.1), PB, rot_=(0, 0, -24), name="binnacle")
    scr = M.Mat("skiscreen", (20, 24, 30), pattern=screen, grain=0, mottle=0, edge=0, ao=0, dirt=0, glow=90, density=9)
    b.box(P(-.4, 15.15, -1.5), P(-.22, 16.35, 1.5), scr, rot_=(0, 0, -24), pivot=P(-1.0, 15.7), name="screen")
    # console: filler cap, start and mode buttons
    b.cyl(P(3.1, 15.35), "y", .85, .5, M.DARKMETAL, sides=12, name="cap")
    b.cyl(P(3.1, 15.68), "y", .5, .25, M.ALU, sides=8, name="captop")
    # mirrors
    b.beam(P(-1.8, 14.0, 4.6), P(-1.9, 15.5, 6.0), .7, .5, PB, name="mirrorstalk", sym=True, ext=.1)
    b.box(P(-2.6, 15.1, 5.2), P(-1.3, 16.3, 7.6), PP, rot_=(0, -10, 6), name="mirrorhousing", sym=True)
    b.box(P(-1.4, 15.05, 5.1), P(-1.2, 16.35, 7.7), PB, rot_=(0, -10, 6), pivot=P(-1.95, 15.7, 6.4), name="mirrorframe", sym=True)
    b.box(P(-1.3, 15.2, 5.3), P(-1.1, 16.2, 7.5), M.MIRROR, rot_=(0, -10, 6), pivot=P(-1.95, 15.7, 6.4), name="mirrorglass", sym=True)


def cockpit(b, p):
    """Foot wells, gunwales, seat base, stern platform."""
    # gunwale: painted top, inner wall down to the floor
    g = [p(f"G{k}") for k in range(3, 8)]
    V = g + [q + [0, .02, -1.05] for q in g] + [np.array([q[0], 6.0, q[2] - 1.35]) for q in g]
    K.skin(b, V, [f for f in K.grid(3, 5)[:4]], PP, out=(0, 1, 0), sym=True, name="gunwale", back=False)
    K.skin(b, V, K.grid(3, 5)[4:], PB, out=(0, .2, -1), sym=True, name="wellwall", back=False, rim=False)
    # floor with foam mat, toe ramp at the front, heel stop at the rear
    b.box(P(-1.0, 5.3, 2.8), P(22.8, 5.9, 7.35), PB, sym=True, name="floor")
    b.box(P(1.0, 5.8, 3.75), P(21.9, 6.04, 6.75), MAT, sym=True, name="floormat")
    b.beam(P(.9, 5.75, 4.9), P(-1.6, 8.05, 4.9), 4.0, .5, PB, sym=True, name="ramp")
    b.beam(P(.6, 6.15, 4.9), P(-1.2, 7.8, 4.9), 3.0, .3, MAT, sym=True, name="rampmat")
    b.box(P(22.3, 5.5, 2.8), P(22.9, 6.9, 7.3), PB, sym=True, name="heelstop")
    # seat base
    T = [(5.0, 13.3, 2.5), (9.6, 12.95, 3.0), (14.2, 13.5, 3.1), (18.8, 13.8, 2.9), (22.6, 14.2, 2.2)]
    C = [(5.2, 10.4, 3.6), (9.6, 9.8, 3.95), (14.2, 10.0, 3.95), (18.9, 10.5, 3.7), (23.6, 11.4, 2.9)]
    B = [(5.2, 6.0, 3.2), (9.6, 6.0, 3.4), (14.2, 6.0, 3.4), (19.0, 6.0, 3.3), (24.2, 7.0, 2.8)]
    V = K.planarize([P(*q) for q in T + C + B], K.grid(3, 5))
    K.skin(b, V, K.grid(3, 5), POD, out=(0, 0, 1), sym=True, name="pod", back=False, rimmat=PB)
    b.box(P(3.0, 6.0, -3.0), P(21.8, 13.6, 3.0), PB, name="seatbase")
    b.box(P(-3.0, 6.0, -3.4), P(5.6, 13.0, 3.4), PB, name="column")
    # rear face of the base with the tail lamp
    e = [V[4], V[9], V[14]]
    M_ = [q * [1, 1, -1] + [0, 0, 16] for q in e]
    name = M.stamp(M.text_mask("FALX"), P(0, 10.4, 7.5 * .25), (0, 0, -1), (0, -1, 0), .25)

    def tail(c):
        y, s = c.P[:, 1], np.abs(c.P[:, 2] - 8)
        return np.where(name(c), 5, np.where((y > 9.5) & (y < 9.0 + 6 * s), 0, np.where((y < 8.8) & (s < 1.9) & ((y / .5) % 1 < .5), 4, 6)))
    K.skin(b, e + M_, [(0, 1, 4, 3), (1, 2, 5, 4)], PT.but(name="skitail", graphics=tail), out=(1, .1, 0), along=(0, 0, 1), name="tailpanel", back=False, rimmat=PB)
    b.beam(P(21.0, 12.6), P(22.5, 13.6), 4.2, 2.0, PB, name="seattail")
    # number board
    q = (V[7] + V[8]) / 2 * .80 + (V[12] + V[13]) / 2 * .20 + [-.2, .1, 0]
    n = unit(np.cross(V[8] - V[7], V[12] - V[7]))
    n = n if n[2] > 0 else -n
    u = unit(np.cross((1, 0, 0), n))
    u = u if u[1] > 0 else -u
    digits = M.lettering("42", (q[0], q[1]), .46)
    board = M.PAINT.but(name="board42", graphics=lambda c: np.where(digits(c), 6, 5), wear=0, density=8, mottle=.015, edge=.05, asym=True)
    K.poly(b, [q + n * .16 + v3((x, 0, 0)) + u * y for x, y in ((-2.0, 1.55), (2.3, 1.55), (1.9, -1.55), (-2.4, -1.55))], board, out=tuple(n), sym=True, name="board",
           rimmat=GLOSS, back=False)
    # stern platform
    o = [(22.6, 7.55), (26.6, 7.3), (28.5, 5.95), (28.95, 4.3)]
    V = [P(x, 7.0, h) for x, h in o] + [P(x, 7.0, -h) for x, h in o]
    K.skin(b, V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], PP, out=(0, 1, 0), name="platform", back=False, rim=False)
    b.box(P(25.4, 6.1, -7.2), P(27.0, 6.8, 7.2), PB, name="platformbase")
    b.box(P(26.9, 6.1, -5.8), P(28.8, 6.8, 5.8), PB, name="platformbase")
    word = M.stamp(M.text_mask("FALX"), P(25.6, 0, 7.5 * .30), (0, 0, -1), (1, 0, 0), .30)
    logo = MAT.but(name="foamlogo", asym=True, pattern=lambda c: (_mat(c), np.where((word(c) & (c.n[1] > .5))[:, None], (226, 226, 222), np.nan)))
    b.box(P(24.9, 6.9, -5.4), P(28.0, 7.2, 5.4), logo, name="sternmat")
    b.box(P(23.3, 6.9, 3.3), P(24.7, 7.2, 6.6), MAT, sym=True, name="sternmat")


def seat(b):
    for (x0, y0, w0), (x1, y1, w1) in zip(SEAT_Y[:-1], SEAT_Y[1:]):
        b.beam(P(x0, y0 - .6), P(x1, y1 - .6), w0 + w1 - 1.0, 1.2, SEAT, ext=.08, name="seat")
        b.beam(P(x0, y0 - .42, w0 - .33), P(x1, y1 - .42, w1 - .33), .95, .62, SEATS, roll=36, ext=.06, name="seatroll", sym=True)
        b.beam(P(x0, y0 - 1.3, w0 + .02), P(x1, y1 - 1.3, w1 + .02), .5, 1.6, SEATS, ext=.06, name="seatside", sym=True)
    b.box(P(3.9, 13.6, -1.7), P(4.6, 15.1, 1.7), SEATB, rot_=(0, 0, -8), name="seatfront")
    b.box(P(21.7, 13.7, -2.0), P(22.4, 15.6, 2.0), SEATB, rot_=(0, 0, 10), name="seatend")
    b.beam(P(14.1, 14.75, -2.9), P(14.1, 14.75, 2.9), .9, 1.5, M.RUBBER.but(name="strap"), name="strap")
    # grab handle round the tail of the seat
    b.path([P(19.6, 13.9, 3.0), P(21.6, 14.5, 3.3), P(24.0, 15.1, 2.8), P(24.9, 15.3, 1.7)], .55, M.BLACKMETAL, round_=True, sym=True, name="handle")
    b.tube(P(24.95, 15.3, -1.8), P(24.95, 15.3, 1.8), .4, M.GRIP, name="handlegrip")
    b.beam(P(24.0, 15.0, 2.5), P(22.9, 13.0, 2.0), .5, .5, M.BLACKMETAL, sym=True, name="handlestay")


def tail_lamps(b, on):
    """Small red lamps beside the tail panel and in the edge of the platform."""
    T = M.TAIL.but(name="tail", color=(176, 26, 22), ao=.1)
    c = P(23.35, 12.1)
    b.box(P(22.9, 11.7, -1.7), P(23.45, 12.6, 1.7), M.BLACKMETAL, rot_=(0, 0, 20), name="lamphousing")
    b.box(P(23.3, 11.85, -1.5), P(23.56, 12.42, 1.5), T, rot_=(0, 0, 20), pivot=c, name="taillens")
    for q in on.box(P(23.3, 11.85, -1.5), P(23.56, 12.42, 1.5), M.TAIL_ON, rot_=(0, 0, 20), pivot=c, name="tailon"):
        q.h += .035
    b.box(P(29.4, 6.45, 3.0), P(29.62, 6.95, 4.4), T, sym=True, name="taillens")
    on.box(P(29.42, 6.42, 2.97), P(29.66, 6.98, 4.43), M.TAIL_ON, sym=True, name="tailon")


# ------------------------------------------------------------------ controls
def handlebars(v):
    a = math.radians(RAKE)
    ax, px = np.array([math.sin(a), math.cos(a), 0]), np.array([math.cos(a), -math.sin(a), 0])
    s = v3(POST)
    g = v.group("Bars", POST, (0, 0, -RAKE))
    top = s + ax * 7.6
    g.tube(s + ax * 4, top, .7, PB, sides=8, name="post")
    q = top + ax * 1.3                              # bar centre
    B = M.BLACKMETAL.but(name="bar", color=(52, 54, 60))

    def at(u, w, h):
        """u back, w up along the column, h to the left of the bar centre."""
        return q + px * u + ax * w + v3((0, 0, h))

    def block(u, w, h, half, mat, name, **kw):
        c = at(u, w, h)
        g.box(c - v3(half), c + v3(half), mat, rot_=(0, 0, -RAKE), name=name, **kw)
    # moulded cover over the clamp: painted cap with the name, black skirt
    block(-.1, -.75, 0, (.9, .75, 1.4), PB, "cover")
    block(-.1, .15, 0, (1.0, .5, 2.1), PB, "cover")
    word = M.stamp(M.text_mask("FALX"), at(-.35, .9, 7.5 * .19), (0, 0, -1), tuple(px), .19)
    block(0, .72, 0, (.85, .3, 1.75), PP.but(name="padpaint", density=8, asym=True, graphics=lambda k: np.where(word(k) & (k.n[1] > .5), 5, 6)), "pad")
    G = [at(*t) for t in ((-.75, 1.0, 1.75), (-1.0, 1.0, .9), (-1.0, 1.0, -.9), (-.75, 1.0, -1.75), (-1.2, .1, 2.1), (-1.75, .1, 1.0), (-1.75, .1, -1.0), (-1.2, .1, -2.1),
                          (-1.0, -1.2, 1.5), (-1.4, -1.3, .8), (-1.4, -1.3, -.8), (-1.0, -1.2, -1.5))]
    K.skin(g, G, K.grid(3, 4), PP.but(name="cowl", graphics=lambda k: np.where(np.abs(k.P[:, 2] - 8) < .5, 2, 0)), out=tuple(-px), name="cowl", back=PB, rimmat=PB)
    g.path([at(0, .1, 1.7), at(.1, .6, 2.7), at(.5, .75, 3.4), at(.95, .7, 6.4)], .6, B, round_=True, sym=True, name="bar")
    g.tube(at(.48, .76, 3.5), at(.95, .7, 6.4), .48, M.GRIP, sides=8, name="grip", sym=True)
    g.cyl(at(.46, .76, 3.35), "z", .7, .2, M.RUBBER, sides=8, name="flange", sym=True)
    g.cyl(at(.97, .7, 6.52), "z", .62, .3, TRIM, sides=8, name="barend", sym=True)
    # throttle lever right, reverse lever left, switch blocks, lanyard
    block(.3, .75, 2.85, (.5, .5, .42), PB, "switch", sym=True)
    g.path([at(-.4, .7, -3.1), at(-1.05, .6, -3.7), at(-.75, .55, -5.6)], .34, M.ALU, h=.3, name="throttle")
    g.path([at(-.4, .7, 3.1), at(-1.05, .6, 3.7), at(-.75, .55, 5.4)], .34, M.DARKMETAL, h=.3, name="reverse")
    block(.45, 1.3, 2.85, (.24, .16, .22), M.Mat("startbutton", (56, 170, 80), edge=.15), "start")
    red = M.Mat("lanyard", (204, 34, 28), edge=.15, dirt=.3)
    block(.62, 1.3, -2.85, (.24, .2, .24), red, "stop")
    g.path([at(.7, 1.3, -2.85), at(1.7, .7, -2.6), at(1.9, -.5, -2.2), at(1.5, -1.3, -1.4)], .2, red, name="cord")
    R = M.RUBBER.but(name="cable", dirt=.4)
    for h in (2.6, -2.6):
        g.path([at(-.3, .6, h), at(-.9, -.4, h * .85), at(-.6, -1.9, h * .5)], .24, R, name="cable")


def build():
    v = Vehicle("jetski")
    b = v.group("Body", (8, 0, 8))
    on = b.group("LightsOn", (8, 10, 8))
    p = shell(b)
    hull(b, p)
    jet(v, b, p)
    nose_details(b, p, on)
    cockpit(b, p)
    seat(b)
    tail_lamps(b, on)
    handlebars(v)
    rest, keys = np.array([0, 0, -RAKE]), {}
    for f in range(21):
        q = LOCK * (f - 10) / 10
        keys[f] = {"Bars": dict(rot=tuple(np.array(euler(rot(*rest) @ rot(0, q, 0))) - rest)), "Nozzle": dict(rot=(0, -LOCK_JET * (f - 10) / 10, 0))}
    v.anim("steer", 21, keys)
    v.toggle("lights", "LightsOn")
    return v, dict(width=1024, density=4.5, dirt=.15, dirt_height=6.0)
