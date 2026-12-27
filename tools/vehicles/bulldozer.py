"""FALX 42 crawler dozer: two running tracks, a semi-U blade as wide as four and a half blocks on push arms outside them, a cab with one seat over the
hull, and a three-shank ripper behind.

All points are written as P(x, y, h): h = distance from the centre plane towards the vehicle's left (+Z); `sym=True` adds the
right-hand twin. The blade and the dirt are simulated (sim/DirtBike.Sim/Dozer.cs, DirtPile.cs): its face stands
at FACE with the same width, height and wings as there, and the animation `blade` swings it on its push arms, so that the cutting edge is where the simulation has it."""
import math

import numpy as np

from vkit import comps as C
from vkit import mats as M
from vkit import skin as K
from vkit.shape import Vehicle, rot, v3

# ---- the track: belt line H above the ground, wheels of radius R at XF and XR; every run is a whole number of shoes long
PITCH, N, M_ = 3.7, 12, 5                            # = dozer.trackPitch of the entity json; shoes on the ground, round one end
H, R = 1.1, PITCH * M_ / math.pi
XF, XR = 8 - PITCH * N / 2, 8 + PITCH * N / 2        # WheelFront / WheelRear = 1.39 blocks
TH, TW = 15.2, 3.8                                   # middle and half width of the left track (TrackHalf = 0.95 blocks)
CY = H + R

# ---- blade: DirtPile.HalfWidth, BladeHeight, WingFrom, Wing; dozer.bladeAhead
FACE = 8 - 16 * 2.6
BW, BH, WF, WING = 35.2, 23.2, 21.6, .6
BLADE = (-22.4, 19.2, 16)                            # px the animation goes down and up; key frames (see dozer.bladeLow / bladeHigh)
RIP = 48.0                                           # teeth, x = dozer.ripperBehind
RDOWN = 14.0


def P(x, y, h=0.0):
    return np.array([x, y, 8.0 + h])


# ---------------------------------------------------------------- materials

def paint(name, slot="primary", **kw):
    return M.PAINT.but(**{**dict(name=name, paint=slot, graphics=None, reflect=None, grain=.026, mottle=.05, edge=.13, wear=.05, wear_color=(104, 94, 82), dirt=1.0), **kw})


def over(mult, *layers):
    def f(c):
        o = np.full((len(c.P), 3), np.nan)
        for hit, col in layers:
            o[hit(c)] = col
        return (mult(c) if mult else np.ones(len(c.P))), o
    return f


def _polished(c):
    """Blade: the dirt has rubbed the lower two thirds down to steel, in streaks."""
    y, h = c.P[:, 1], c.P[:, 2] - 8
    n = M.fbm(np.stack([h * .8, y * .30, 0 * y], 1), 6, 21)
    k = y + 9 * (n - .5) + .10 * np.abs(h) * .5
    o = np.full((len(y), 3), np.nan)
    bare = k < 15.5
    s = .86 + .28 * M.vnoise(np.stack([h * 1.2, y * .12, 0 * y], 1), .5, 4)
    o[bare] = (np.array([[150, 148, 144]]) * s[:, None])[bare]
    rust = (k >= 15.5) & (k < 16.7)
    o[rust] = (118, 84, 58)
    return np.ones(len(y)), o


def _louvre(c):
    """Two engine doors, each with two columns of louvres and a dark seam round it."""
    x, y = c.P[:, 0], c.P[:, 1]
    row = ((y - 15.9) / 1.2) % 1
    m = np.ones(len(x))
    for a, b in ((-11.6, -8.2), (-7.4, -4.0), (-2.4, 1.0)):
        m = np.where((y > 15.9) & (y < 21.9) & (x > a) & (x < b), np.where(row < .30, .34, .82 + .34 * row), m)
    for a in (-12.5, -3.2, 2.0):
        m = np.where((np.abs(x - a) < .13) & (y > 15.0) & (y < 22.3), .42, m)
    return np.where((np.abs(y - 15.05) < .13) & (x > -12.5) & (x < 2.0), .42, m)


def side_gfx(c):
    x, y = c.P[:, 0], c.P[:, 1]
    g = np.zeros(len(x), int)
    g[(y > 23.0) & (y < 25.6) & (x > -16.6) & (x < 3.9)] = 6
    g[(y > 22.3) & (y < 22.75) & (x > -16.6) & (x < 3.9)] = 2
    return np.where(M.lettering("FALX 42", (-5.0, 24.3), .36)(c), 5, g)


BODY = paint("body")
BLADEF = paint("bladeface", pattern=_polished, seamless=True, density=4, wear=.02, edge=.05, dirt=.5)
BLADEB = paint("bladeback", dirt=1.4)
SIDE = paint("hoodside", graphics=side_gfx, asym=True, pattern=_louvre, density=6)
SUB = M.FRAME.but(name="subframe", color=(50, 52, 57), wear=.06)
DARK = M.PLASTIC_BLACK.but(name="innerblack", color=(27, 28, 31), edge=.10)
BLK = M.PLASTIC_BLACK
ROPS = M.Mat("rops", (46, 48, 53), grain=.035, mottle=.04, edge=.22, wear=.06, wear_color=(132, 132, 134), dirt=.7)
TOOL = M.STEEL.but(name="toolsteel", color=(138, 137, 134), grain=.06, mottle=.10, wear=.12, dirt=1.0, reflect=None)
EDGE = TOOL.but(name="cuttingedge", color=(112, 109, 105), edge=.30, dirt=.7)
SHOE = M.Mat("shoe", (92, 88, 84), grain=.09, mottle=.12, edge=.30, wear=.10, wear_color=(168, 166, 162), dirt=1.6)
GROUSER = SHOE.but(name="grouser", color=(136, 133, 128), dirt=1.0)
LINK = M.Mat("link", (62, 60, 59), grain=.08, mottle=.08, edge=.25, dirt=1.4)
ROLLER = M.Mat("roller", (74, 74, 76), grain=.06, edge=.25, wear=.14, dirt=1.3)
MESH = M.Mat("grille", (26, 27, 30), grain=.05, edge=0, density=6, pattern=lambda c: np.where(((c.P[:, 1]) / .8) % 1 < .45, .55, 1.5))
def _tread(c):
    """Chequer plate: short raised bars, every other one turned."""
    a, b = c.P[:, 0], c.P[:, 2]
    if abs(c.n[1]) < .5:
        return np.ones(len(a))
    u, w = (a + b) / 1.7, (a - b) / 1.7
    i, j = np.floor(u), np.floor(w)
    fu, fw = np.abs(u - i - .5), np.abs(w - j - .5)
    bar = np.where((i + j) % 2 < 1, (fu < .40) & (fw < .15), (fw < .40) & (fu < .15))
    return np.where(bar, 1.17, .96)


GRIP = M.Mat("grate", (66, 68, 73), grain=.05, edge=.2, dirt=1.0, density=5, pattern=_tread)
BORE = M.BLACKMETAL.but(name="bore", color=(13, 13, 15), edge=0, wear=0, dirt=0)
BEACON = M.Mat("beacon", (236, 132, 24), pattern=lambda c: 1.1 - .35 * ((c.P[:, 1] / .36) % 1 < .4), edge=.12, ao=.3, dirt=.2)
HAZARD = M.Mat("hazard", (232, 178, 30), pattern=lambda c: over(None, (lambda c: ((c.P[:, 2] * np.sign(c.P[:, 2] - 8) + c.P[:, 1]) / 2.0) % 1 < .5, (30, 30, 33)))(c),
               grain=.03, edge=.0, wear=.0, dirt=.6, density=6)
PLATE = M.WHITE.but(name="numberplate", asym=True, dirt=.5, density=8, edge=0, pattern=over(None, (
    M.stamp(M.text_mask("FX 42"), (0, 17.6, 8 + 19 * .24 / 2), (0, 0, -1), (0, -1, 0), .24), (28, 29, 33))))
VENT = M.PLASTIC_BLACK.but(name="vent", color=(30, 31, 34), edge=.1, pattern=lambda c: np.where((c.P[:, 0] / .8) % 1 < .45, .5, 1.5))


def _pane(c):
    """Clear pane: two short strokes in one corner and one in the other, nothing in the line of sight."""
    s, t = c.st[:, 0], c.st[:, 1]
    w, h = c.size
    k, r = s + t, min(w, h)
    near = np.minimum(s, t) > .35
    a = (np.abs(k - r * .30) < .30) | (np.abs(k - r * .30 - 1.0) < .12)
    b = np.abs(k - (w + h - r * .22)) < .22
    return (a | b) & near & (np.minimum(w - s, h - t) > .35)


PANE = M.GLASS.but(name="pane", color=(196, 214, 224), alpha=_pane)


# ---------------------------------------------------------------- helpers

def bx(g, x0, x1, y0, y1, h0, h1, mat, **kw):
    return g.box(P(x0, y0, h0), P(x1, y1, h1), mat, **kw)


def rigid_pose(g, bot, top, bot_new, top_new):
    """Like comps.shock_pose for a part that keeps its length: stays on bot and points at top."""
    d = v3(top_new) - v3(bot_new)
    p = C.shock_pose(g, top, bot, v3(bot_new) + d / np.linalg.norm(d) * np.linalg.norm(v3(top) - v3(bot)), bot_new)
    p.pop("stretch")
    return p


def flip(p):
    return np.array([p[0], p[1], 16 - p[2]])


def ram(body, tag, bot, top, r, share):
    """Hydraulic ram: barrel from bot (on the body), rod to top (on what moves). Returns f(where the top goes, left side) -> poses."""
    out = []
    for s in ("L", "R"):
        a, b = (bot, top) if s == "L" else (flip(bot), flip(top))
        barrel, rod = C.spring_group(body, f"{tag}Barrel{s}", b, a), C.spring_group(body, f"{tag}Rod{s}", b, a)
        d = (b - a) / np.linalg.norm(b - a)
        L = np.linalg.norm(b - a)
        barrel.tube(a - d * .4, a + d * L * share, r, M.DARKMETAL, sides=8, name="barrel")
        barrel.cyl(a + d * (L * share), d, r * 1.12, .7, M.STEEL, sides=8, name="gland")
        rod.tube(a + d * L * .2, b, r * .52, M.CHROME, sides=8, name="rod")
        out.append((barrel, rod, a, b))

    def pose(tip):
        r = {}
        for i, (barrel, rod, a, b) in enumerate(out):
            b2 = flip(tip) if i else v3(tip)
            r[barrel.name] = rigid_pose(barrel, a, b, a, b2)
            r[rod.name] = C.shock_pose(rod, b, a, b2, a)
        return r
    return pose


# ---------------------------------------------------------------- the tracks

def on(cx, a):
    a = math.radians(a)
    return np.array([cx + R * math.sin(a), CY - R * math.cos(a)])


def track(v, body):
    side = body.group("TrackL", P(8, H, TH))
    ground, rear = side.group("ShoesGroundL", P(8, H, TH)), side.group("ShoesRearL", P(XR, CY, TH))
    top, front = side.group("ShoesTopL", P(XR, CY + R, TH), (0, 0, 180)), side.group("ShoesFrontL", P(XF, CY, TH))
    o = np.array([XF, H])
    bent = dict(skip=("north", "south"))
    m = bx(ground, XF - PITCH / 2 + .14, XF + PITCH / 2 - .14, H - .6, H - .05, TH - TW, TH + TW, SHOE, name="shoe")
    m += bx(ground, XF - .95, XF - .35, 0, H - .5, TH - TW + .05, TH + TW - .05, GROUSER, name="grouser")
    for h in (-1.25, 1.25):
        m += bx(ground, XF - PITCH / 2 - .2, XF + PITCH / 2 + .2, H - .1, H + 1.0, TH + h - .38, TH + h + .38, LINK, name="link")
    m += ground.cyl(P(XF - PITCH / 2, H + .45, TH), "z", .32, 3.3, M.STEEL, sides=4, name="pin", **{})

    def place(g, at, ang, tag):
        Q = rot(0, 0, ang)
        for p in m:
            c = p.copy(p.name + tag)
            c.c, c.R = v3(P(*at, 0)) + Q @ (p.c - v3(P(*o, 0))), Q @ p.R
            g.parts.append(c)
    for k in range(1, N):
        place(ground, (XF + k * PITCH, H), 0, f"g{k}")
    for k in range(N):
        place(top, (XR - k * PITCH, H + 2 * R), 180, f"t{k}")
    st = 180 / M_
    for k in range(M_):
        place(rear, on(XR, k * st), k * st, f"r{k}")
        place(front, on(XF, 180 + k * st), 180 + k * st, f"f{k}")
    # sprocket and idler look the same after every shoe, so they turn with the shoes
    flat = dict(edge=0, wear=0, seamless=True)
    rear.cyl(P(XR, CY, TH), "z", R - 1.75, 1.7, TOOL, cap=TOOL.but(name="sprocketrim", color=(112, 110, 106), **flat), sides=20, name="sprocketrim")
    rear.radial(P(XR, CY, TH), "z", 2 * M_, lambda g: [g.box(P(XR - .62, CY + R - 2.4, TH - .8), P(XR + .62, CY + R - 1.0, TH + .8), TOOL, name="tooth"),
                                                       g.box(P(XR - .34, CY + R - 1.1, TH - .7), P(XR + .34, CY + R - .35, TH + .7), TOOL, name="toothtip")])
    rear.cyl(P(XR, CY, TH), "z", R - 2.5, 2.3, BODY, cap=paint("sprocket", **flat), sides=20, name="sprocket")
    rear.radial(P(XR, CY, TH), "z", 2 * M_, lambda g: [g.box(P(XR - .3, CY + 2.45, TH - 1.24), P(XR + .3, CY + 3.05, TH + 1.24), BORE, name="sprockethole")], start=18)
    rear.cyl(P(XR, CY, TH), "z", 2.3, 4.6, SUB, cap=M.DARKMETAL.but(name="hubcap", **flat), sides=20, name="hub")
    rear.radial(P(XR, CY, TH), "z", 2 * M_, lambda g: [g.box(P(XR - .22, CY + 1.45, TH - 2.45), P(XR + .22, CY + 1.89, TH + 2.45), M.STEEL, name="bolt")])
    rear.cyl(P(XR, CY, TH), "z", .9, 5.2, SUB, cap=M.DARKMETAL, sides=8, name="hubcentre")
    front.cyl(P(XF, CY, TH), "z", R - 1.05, 1.7, ROLLER, cap=ROLLER.but(name="idlerrim", **flat), sides=20, name="idler")
    front.cyl(P(XF, CY, TH), "z", R - 1.9, 2.3, BODY, cap=paint("idler", **flat), sides=20, name="idlerdisc")
    front.radial(P(XF, CY, TH), "z", 2 * M_, lambda g: [g.box(P(XF - .42, CY + 2.35, TH - 1.24), P(XF + .42, CY + 3.25, TH + 1.24), BORE, name="idlerhole")])
    front.cyl(P(XF, CY, TH), "z", 1.7, 4.0, SUB, cap=M.DARKMETAL.but(name="hubcap", **flat), sides=20, name="hub")
    # frame between the runs, rollers
    bx(side, XF + 3.4, XR - 3.6, 4.2, 8.4, TH - 2.5, TH + 2.5, BODY, name="trackframe")
    bx(side, XF + .2, XF + 5.5, CY - .8, CY + .8, TH - 2.2, TH + 2.2, SUB, name="yoke")
    bx(side, XF + 3.2, XR - 3.4, 3.7, 4.6, TH - 2.8, TH + 2.8, SUB, name="rockguard")
    bx(side, XF + 3.4, XF + 9.4, 4.8, 8.8, TH - 2.9, TH + 2.9, BODY, name="springcover")
    for x in (XF + 4.2, XF + 8.6):
        bx(side, x - .3, x + .3, 4.7, 8.95, TH - 3.05, TH + 3.05, SUB, name="springband")
    bx(side, XF + 11.5, XR - 8.0, 5.4, 7.6, TH + 2.45, TH + 2.8, SUB, name="framecover")
    for x in (XF + 12.3, XF + 20.0, XF + 27.7, XR - 8.8):
        for y in (5.9, 7.1):
            bx(side, x - .2, x + .2, y - .2, y + .2, TH + 2.7, TH + 3.0, M.STEEL, name="framebolt")
    for k in range(7):
        x = XF + 5.2 + k * (XR - XF - 10.4) / 6
        side.cyl(P(x, H + 2.35, TH), "z", 1.4, 4.0, ROLLER, cap=M.DARKMETAL, sides=8, name="roller")
        side.cyl(P(x, H + 2.35, TH), "z", .5, 4.6, M.STEEL, sides=4, name="axle")
    for x in (0.0, 16.0):
        side.cyl(P(x, H + 2 * R - 2.0, TH), "z", 1.0, 4.0, ROLLER, cap=M.DARKMETAL, sides=8, name="carrier")
        bx(side, x - .6, x + .6, 8.3, H + 2 * R - 1.6, TH - 2.6, TH - 2.1, SUB, name="carrierpost")
    names = lambda n: n[:-1] + "R" if n.endswith("L") else n + "R"
    body.mirror(side, names)
    for s in ("L", "R"):
        move = {"ShoesGround" + s: dict(off=(PITCH, 0, 0)), "ShoesTop" + s: dict(off=(PITCH, 0, 0)), "ShoesRear" + s: dict(rot=(0, 0, st)), "ShoesFront" + s: dict(rot=(0, 0, st))}
        v.anim("track" + s.lower(), 11, {0: {n: {k: (0, 0, 0) for k in t} for n, t in move.items()}, 10: move})


# ---------------------------------------------------------------- hull, hood

def hull(b):
    bx(b, -17.0, 34.5, 5.5, 14.2, -10.4, 10.4, SUB, name="hull")
    bx(b, -18.0, 35.0, 4.6, 5.6, -8.5, 8.5, M.BLACKMETAL, name="bellypan")
    bx(b, -18.6, -16.6, 6.0, 14.0, -8.6, 8.6, BODY, name="noseplate")
    bx(b, -18.95, -18.4, 7.0, 13.0, -5.4, 5.4, SUB, name="nosecover")
    for y in (7.7, 12.3):
        for h in (-4.7, 4.7):
            bx(b, -19.2, -18.8, y - .25, y + .25, h - .25, h + .25, M.STEEL, name="nosebolt")
    for h in (-1.3, 1.3):
        bx(b, -20.6, -18.8, 8.6, 11.0, h - .4, h + .4, SUB, name="towlug")
    b.cyl(P(-19.9, 9.8, 0), "z", .5, 4.0, M.STEEL, sides=8, name="towpin")
    # fenders over the tracks, with the steps up to the cab
    top = H + 2 * R + 1.6
    bx(b, 1.5, 35.0, top + .5, top + 1.3, 10.0, 19.3, GRIP, sym=True, name="fender", face_mats={f: BODY for f in ("north", "south", "east", "west", "down")})
    bx(b, 1.5, 35.0, top - .6, top + 1.5, 18.9, 19.6, BODY, sym=True, name="fenderlip")
    # battery and tool boxes at the back of the fenders
    y = top + 1.2
    bx(b, 27.6, 34.4, y, y + 3.6, 11.6, 17.8, BODY, sym=True, name="toolbox")
    bx(b, 27.2, 34.8, y + 3.5, y + 4.2, 11.2, 18.2, SUB, sym=True, name="toolboxlid")
    for x in (29.0, 33.0):
        bx(b, x - .4, x + .4, y + 2.6, y + 3.8, 17.7, 18.5, M.STEEL, sym=True, name="toolboxcatch")
    # step in front of the track frame's rear half, hung from the fender
    for x in (9.4, 15.4):
        bx(b, x - .25, x + .25, top - 2.2, top - .3, 18.95, 19.45, SUB, sym=True, name="stepstay")
    bx(b, 9.0, 15.8, top - 2.6, top - 2.1, 18.2, 19.7, GRIP, sym=True, name="step")
    b.beam(P(1.7, top + .8, 14.7), P(-2.2, top - 1.0 + .4, 14.7), 9.2, .8, BODY, sym=True, name="fenderfront")
    for x in (6.0, 28.0):
        bx(b, x, x + 2.0, 8.6, top + .6, 10.3, 11.6, SUB, sym=True, name="fenderpost")
    # trunnions of the push arms
    b.cyl(P(16.0, 6.4, 19.0), "z", 1.7, 3.4, SUB, cap=M.STEEL, sides=12, sym=True, name="trunnion")


def hood(b, on_):
    """Engine bay: side doors with louvres and the name, chamfered shoulders, grille and lamps in front."""
    x0, x1, w = -17.8, 4.6, 8.4
    y0, s0, t0, s1, t1 = 14.1, 25.4, 27.6, 26.6, 28.8                 # shoulder and top, front and rear
    V = [P(x, y, s * h) for x, (ys, yt) in ((x0, (s0, t0)), (x1, (s1, t1))) for s in (1, -1) for y, h in ((y0, w), (ys, w), (yt, w - 2.4))]
    F, Fr, B_, Br = (0, 1, 2), (3, 4, 5), (6, 7, 8), (9, 10, 11)
    K.skin(b, V, [(F[0], F[1], B_[1], B_[0])], SIDE, out=(0, 0, 1), back=DARK, name="hoodside", rim=False)
    K.skin(b, V, [(Fr[0], Fr[1], Br[1], Br[0])], SIDE, out=(0, 0, -1), back=DARK, name="hoodsider", rim=False)
    K.skin(b, V, [(F[1], F[2], B_[2], B_[1])], BODY, out=(0, 1, 1), back=DARK, name="shoulder", rim=False)
    K.skin(b, V, [(Fr[1], Fr[2], Br[2], Br[1])], BODY, out=(0, 1, -1), back=DARK, name="shoulderr", rim=False)
    K.skin(b, V, [(F[2], Fr[2], Br[2], B_[2])], BODY, out=(0, 1, 0), back=DARK, name="hoodtop", rim=False)
    for i, m in ((0, SUB), (1, BODY), (2, BODY)):
        b.beam(V[i] + [0, 0, -.2], V[i + 6] + [0, 0, -.2], .55, .55, m, sym=True, name="hoodedge")
    bx(b, x0 + .6, x1, y0, s0 - .4, -w + .6, w - .6, DARK, name="enginecore")
    # radiator: a deep frame round a mesh, bars across it
    bx(b, x0 - .1, x0 + .5, 14.6, 25.6, -6.6, 6.6, MESH, name="grille")
    bx(b, x0 - 1.4, x0 + .8, 13.6, t0 + .1, 6.3, w + .5, BODY, sym=True, name="grilleside")
    bx(b, x0 - 1.4, x0 + .8, 25.2, t0 + .45, -6.6, 6.6, BODY, name="grilletop")
    bx(b, x0 - 1.4, x0 + .6, 13.6, 15.2, -6.5, 6.5, BODY, name="grillelow")
    for h in (-3.9, -1.3, 1.3, 3.9):
        bx(b, x0 - .9, x0 - .2, 15.1, 25.3, h - .22, h + .22, SUB, name="grillebar")
    for y in (18.5, 22.0):
        bx(b, x0 - .7, x0 - .1, y - .2, y + .2, -6.4, 6.4, SUB, name="grillebar")
    for y in (14.4, 18.0, 21.4):
        bx(b, x0 - 1.6, x0 - 1.3, y - .25, y + .25, 7.35, 7.85, M.DARKMETAL, sym=True, name="grillebolt")
    bx(b, x0 - 1.5, x0 - 1.25, 25.7, 27.0, -3.4, 3.4, M.WHITE.but(name="badge", color=(24, 25, 29), asym=True, dirt=.2, density=7, pattern=over(None, (
        M.stamp(M.text_mask("FALX"), (0, 26.95, 8 - 15 * .22 / 2 * 1.0), (0, 0, 1), (0, -1, 0), .22), (232, 232, 226)))), name="badge")
    for s in (-1, 1):
        C.lamp(b, on_, P(x0 - 1.55, 24.2, s * 7.6), 1.5, 2.6, depth=.7)
    # doors: handles and hinges; the top: a vent panel, a seam across, grab handles
    for x in (-10.0, -5.4):
        bx(b, x - .7, x + .7, 22.0, 22.5, w + .02, w + .4, M.DARKMETAL, sym=True, name="doorhandle")
    for x in (-12.5, 2.0):
        for y in (16.6, 21.0):
            bx(b, x - .3, x + .3, y - .55, y + .55, w - .05, w + .35, BLK, sym=True, name="doorhinge")
    up = np.array([(t0 - t1) / (x1 - x0), 1, 0])
    for a, c, h, m, nm in ((-12.0, -9.2, 3.4, VENT, "vent"), (-4.6, -3.0, 3.0, VENT, "vent")):
        ya, yc = (t0 + (t1 - t0) * (x - x0) / (x1 - x0) for x in (a, c))
        b.beam(P(a, ya + .02, 0), P(c, yc + .02, 0), 2 * h, .36, m, up=up, name=nm)
        for s in (-1, 1):
            b.beam(P(a - .2, ya + .05, s * h), P(c + .2, yc + .05, s * h), .4, .5, SUB, up=up, name="ventframe")
    # stack with a flap, air cleaner
    b.tube(P(-7.5, 27.4, -4.4), P(-7.5, 31.0, -4.4), 1.55, M.EXHAUST, sides=12, name="silencer")
    b.tube(P(-7.5, 30.6, -4.4), P(-7.5, 39.0, -4.4), .85, M.DARKMETAL, sides=8, cap=BORE, name="stack")
    b.beam(P(-7.0, 39.1, -4.4), P(-5.9, 40.3, -4.4), 1.7, .22, M.DARKMETAL, name="flap")
    b.tube(P(-1.4, 28.0, 4.6), P(-1.4, 32.0, 4.6), .75, BLK, sides=8, name="intake")
    b.cyl(P(-1.4, 33.0, 4.6), "y", 1.7, 2.2, BLK, sides=12, name="precleaner")
    b.cyl(P(-1.4, 34.3, 4.6), "y", 1.3, .5, M.DARKMETAL, sides=12, name="precleanercap")
    b.cyl(P(-15.0, 28.3, 0), "y", 1.0, .7, M.DARKMETAL, sides=8, name="radiatorcap")
    b.cyl(P(-7.5, 28.35, -4.4), "y", 2.1, .5, M.DARKMETAL, sides=12, name="silencerfoot")
    b.cyl(P(-7.5, 30.9, -4.4), "y", 1.7, .4, M.DARKMETAL, sides=12, name="silencerband")
    b.path([P(3.2, 29.4, 7.4), P(3.2, 31.4, 7.4), P(-3.0, 31.0, 7.4), P(-3.0, 28.0, 7.2)], .5, ROPS, round_=True, sym=False, name="handrail")


# ---------------------------------------------------------------- cab

CX0, CX1, CW, CT = 4.8, 27.0, 10.2, 41.2             # front, rear, half width, underside of the roof


def cab(b, on_, brake):
    f = 15.6
    bx(b, CX0, CX1, 14.0, f, -CW, CW, GRIP, name="floor")
    # lower walls: front low so that the blade can be seen, sides are doors with a tall window
    bx(b, CX0 + .25, CX0 + .9, f, 27.4, -CW + .3, CW - .3, BODY, name="frontwall", face_mats={"east": DARK})
    bx(b, CX1 - .9, CX1 - .25, f, 27.0, -CW + .3, CW - .3, BODY, name="rearwall", face_mats={"west": DARK})
    door = paint("door", density=5)
    bx(b, CX0 + .6, CX1 - .6, f, 22.6, CW - .7, CW, door, sym=True, name="door", face_mats={"north": DARK})
    bx(b, 6.2, 25.6, 15.4, 17.4, CW - .05, CW + .3, SUB, sym=True, name="doorkick")
    bx(b, 6.8, 25.0, 18.4, 21.6, CW - .05, CW + .22, door, sym=True, name="doorpanel")
    bx(b, 22.2, 24.6, 20.3, 21.0, CW, CW + .75, M.DARKMETAL, sym=True, name="handle")
    for y in (18.6, 33.0):
        bx(b, CX0 + .8, CX0 + 2.2, y - .5, y + .5, CW - .1, CW + .7, M.DARKMETAL, sym=True, name="hinge")
    # roll-over frame
    for x in (CX0 + .75, CX1 - .75):
        bx(b, x - .75, x + .75, 27.1, CT, CW - 1.3, CW + .4, ROPS, sym=True, name="post")
        bx(b, x - .75, x + .75, 15.6, 27.2, CW - 1.2, CW + .4, ROPS, sym=True, name="post")
        bx(b, x - .7, x + .7, CT - 1.0, CT + .1, -CW + 1.2, CW - 1.2, ROPS, name="header")
    bx(b, CX0 + 1.4, CX1 - 1.4, CT - .9, CT + .1, CW - 1.2, CW + .3, ROPS, sym=True, name="siderail")
    bx(b, CX0 + 1.4, CX1 - 1.4, 22.4, 23.0, CW - .8, CW + .3, BLK, sym=True, name="sill")
    # wire guard bars and corner plates of the roll-over frame
    for x, d in ((CX0 + 1.5, 1), (CX1 - 1.5, -1)):
        b.beam(P(x - .4 * d, CT - 3.4, CW - .1), P(x + 2.6 * d, CT - .6, CW - .1), .5, .9, ROPS, sym=True, name="cornerbrace")
    bx(b, CX0 - .1, CX0 + .8, 27.2, 27.8, -CW + 1.2, CW - 1.2, BLK, name="sill")
    bx(b, CX1 - .8, CX1 + .1, 26.8, 27.4, -CW + 1.2, CW - 1.2, BLK, name="sill")
    # glass
    bx(b, CX0 + .3, CX0 + .42, 27.7, CT - .9, -CW + 1.3, CW - 1.3, PANE, name="windscreen", density=5)
    bx(b, CX1 - .42, CX1 - .3, 27.3, CT - .9, -CW + 1.3, CW - 1.3, PANE, name="rearwindow", density=5)
    bx(b, CX0 + 1.5, CX1 - 1.5, 22.9, CT - .8, CW - .5, CW - .38, PANE, sym=True, name="sidewindow", density=5)
    b.beam(P(CX0 + .15, 28.2, 1.0), P(CX0 + .15, 36.4, 4.6), .25, .25, BLK, name="wiperarm")
    b.beam(P(CX0 + .1, 31.2, 1.5), P(CX0 + .1, 38.6, 4.8), .22, .4, BLK, name="wiper")
    # roof with a lip, lamps front and rear, beacon, air conditioner
    roof = paint("roof", density=5)
    bx(b, CX0 - 1.8, CX1 + 1.4, CT + .1, CT + 1.3, -CW - .6, CW + .6, roof, name="roof", face_mats={"down": M.PLASTIC_GREY.but(name="roofliner")})
    bx(b, CX0 - 1.0, CX1 + .6, CT + 1.2, CT + 1.9, -CW + .2, CW - .2, roof, name="roof")
    for h in (-8.0, 8.0):
        bx(b, CX0 + .6, CX1 - 1.0, CT + 1.8, CT + 2.15, h - .35, h + .35, roof, name="roofrib")
    bx(b, 14.0, 23.0, CT + 1.8, CT + 3.0, -4.6, 4.6, BLK, name="aircon", face_mats={"up": M.PLASTIC_BLACK.but(name="airconfan", pattern=M.fins(1.0, .45, 0))})
    for h in (-7.6, 7.6):
        C.lamp(b, on_, P(CX0 - 2.0, CT - .55, h), 2.8, 1.5, depth=.9)
        bx(b, CX0 - 1.6, CX0 - .9, CT - .4, CT + .3, h - .6, h + .6, M.DARKMETAL, name="lampbracket")
        C.lamp(b, brake, P(CX1 + 1.5, CT + .7, h), 1.8, .8, depth=.5, face="east", lens=M.TAIL, lens_on=M.BRAKE_ON)
        C.lamp(b, None, P(CX1 + 1.6, CT - .65, h * .6), 2.6, 1.4, depth=.9, face="east")
        bx(b, CX1 + .6, CX1 + 1.2, CT - .5, CT + .3, h * .6 - .6, h * .6 + .6, M.DARKMETAL, name="lampbracket")
    b.cyl(P(9.0, CT + 2.05, -6.2), "y", 1.2, .5, M.BLACKMETAL, sides=12, name="beaconbase")
    b.cyl(P(9.0, CT + 3.0, -6.2), "y", .95, 1.5, BEACON, sides=12, name="beacon")
    # mirrors
    b.beam(P(CX0 + .4, 36.0, CW), P(CX0 - 1.2, 36.2, CW + 2.2), .35, .35, BLK, sym=True, name="mirrorarm")
    bx(b, CX0 - 1.6, CX0 - .9, 33.4, 38.0, CW + 1.2, CW + 3.2, BLK, sym=True, name="mirror")
    bx(b, CX0 - 1.0, CX0 - .82, 33.7, 37.7, CW + 1.4, CW + 3.0, M.MIRROR, sym=True, name="mirrorglass")
    # grab rails and the step
    b.path([P(CX1 - .6, 20.0, CW + .2), P(CX1 - .6, 20.0, CW + 1.1), P(CX1 - .6, 32.0, CW + 1.1), P(CX1 - .6, 32.0, CW + .2)], .45, ROPS, round_=True, sym=True, name="grabrail")


SEAT_Y = 22.3


def cockpit(b):
    """Sprung seat on a pedestal, arm consoles with the two levers where the hands of the pose `sitidle2` rest."""
    y = SEAT_Y
    seat = M.SEAT.but(name="seat", pattern=M.stitched(.8, .5, (120, 116, 108)))
    sid = M.SEAT.but(name="seatside", pattern=None)
    fl = {f: sid for f in ("north", "south", "east", "west", "down")}
    bx(b, 13.0, 19.6, 15.6, y - 2.4, -3.4, 3.4, DARK, name="pedestal")
    b.beam(P(20.0, y - 1.2, 0), P(11.6, y - .9, 0), 9.4, 2.0, seat, name="cushion", face_mats=fl)
    b.beam(P(20.2, y - .6, 0), P(21.2, y + 11.0, 0), 9.0, 1.7, seat, up=(-1, 0, 0), name="back", face_mats=fl)
    bx(b, 20.7, 21.9, y + 11.4, y + 15.0, -2.6, 2.6, seat, name="headrest", face_mats=fl)
    for s in (-1, 1):
        bx(b, 9.6, 19.0, 15.6, y + 1.4, s * 7.2 - 1.4, s * 7.2 + 1.4, DARK, name="console")
        bx(b, 12.6, 19.2, y + 1.6, y + 2.6, s * 6.6 - 1.2, s * 6.6 + 1.2, sid, name="armrest")
    bx(b, 5.5, 8.2, 15.6, y + 3.6, -5.2, 5.2, DARK, name="dash")
    # monitor on the right pillar, fire extinguisher behind the seat
    b.beam(P(7.4, y + 3.4, -8.0), P(7.4, y + 6.0, -8.0), .5, .5, BLK, up=(1, 0, 0), name="monitorarm")
    b.beam(P(7.6, y + 5.4, -8.0), P(7.0, y + 8.4, -8.0), 3.4, .7, BLK, up=(1, 0, 0), name="monitor")
    b.beam(P(7.98, y + 5.8, -8.0), P(7.5, y + 8.15, -8.0), 2.8, .2, M.Mat("screen", (54, 92, 104), glow=60, edge=0, dirt=0, density=6,
           pattern=lambda c: np.where((c.st.max(1) * 1.7) % 1 < .3, 1.5, .8)), up=(1, 0, 0), name="screen")
    b.tube(P(24.6, 15.8, 7.0), P(24.6, 20.6, 7.0), 1.0, M.Mat("extinguisher", (186, 32, 28), edge=.15), sides=8, cap=BLK, name="extinguisher")
    dash = M.Mat("dozerdash", (22, 25, 30), grain=.02, edge=.1, dirt=0, glow=70, density=8, pattern=over(None, (
        lambda c: (np.abs(np.hypot((c.P[:, 2] - 8 + 6) % 3 - 1.5, c.st.min(1) - .95) - .72) < .16), (214, 220, 224)), (
        lambda c: (np.abs((c.P[:, 2] - 8 + 6) % 3 - 1.5) < .12) & (c.st.min(1) > .9) & (c.st.min(1) < 1.5), (236, 92, 40))))
    b.beam(P(8.35, y + 1.7, 0), P(7.5, y + 3.5, 0), 9.6, .3, dash, up=(1, 0, 0), name="gauges")
    for s in (-1, 1):
        b.beam(P(8.7, y + .4, s * 3.7), P(7.8, y + 2.9, s * 3.7), .45, .45, M.STEEL, name="lever")
        bx(b, 7.2, 8.4, y + 2.6, y + 4.6, s * 3.7 - .6, s * 3.7 + .6, BLK, name="knob")
        bx(b, 5.6, 8.9, y - .4, y + .7, s * 3.7 - .8, s * 3.7 + .8, DARK, name="leverboot")


def stern(b, brake):
    """Fuel tank behind the cab with a cooler door, carrier of the ripper."""
    tank = paint("tank", density=5)
    bx(b, 27.2, 35.2, 15.8, 25.4, -9.4, 9.4, tank, name="tank")
    bx(b, 27.1, 35.4, 13.9, 15.9, -9.6, 9.6, SUB, name="tanksill")
    b.beam(P(31.2, 25.75, 0), P(27.4, 25.75, 0), 17.6, 1.1, tank, name="tanktop")
    b.beam(P(34.9, 24.9, 0), P(30.9, 25.9, 0), 17.6, .9, tank, name="tankslope")
    b.cyl(P(29.4, 26.6, 5.8), "y", 1.3, .8, M.DARKMETAL, sides=12, name="fuelcap")
    bx(b, 27.0, 28.4, 26.2, 26.7, -5.0, 1.0, SUB, name="tankhandle")
    # framed grille of the oil cooler, plates and lamps beside it
    bx(b, 35.1, 35.45, 18.8, 24.0, -4.6, 4.6, MESH.but(name="coolermesh", dirt=.6), name="cooler")
    for y in (18.6, 24.1):
        bx(b, 35.0, 35.8, y - .35, y + .35, -5.0, 5.0, SUB, name="coolerframe")
    for h in (-4.8, 4.8, -1.6, 1.6):
        w = .35 if abs(h) > 3 else .2
        bx(b, 35.0, 35.75 if abs(h) > 3 else 35.65, 18.6, 24.1, h - w, h + w, SUB, name="coolerframe")
    bx(b, 35.1, 35.5, 16.2, 17.8, -2.9, 2.9, BLK, name="plateframe")
    bx(b, 35.4, 35.65, 16.35, 17.65, -2.6, 2.6, PLATE, name="plate")
    for s in (-1, 1):
        bx(b, 35.1, 35.5, 16.4, 18.4, s * 7.2 - 1.9, s * 7.2 + 1.9, BLK, name="hazardframe")
        bx(b, 35.4, 35.65, 16.65, 18.15, s * 7.2 - 1.6, s * 7.2 + 1.6, HAZARD, name="hazardplate")
        C.lamp(b, brake, P(35.65, 22.6, s * 7.2), 1.8, 1.5, depth=.6, face="east", lens=M.TAIL, lens_on=M.BRAKE_ON)
        C.lamp(b, None, P(35.65, 20.4, s * 7.2), 1.8, 1.0, depth=.6, face="east", lens=M.INDICATOR)
    # carrier: a thick plate, uprights with two lugs each
    bx(b, 34.0, 36.4, 5.4, 13.8, -8.8, 8.8, SUB, name="ripperplate")
    for s in (-1, 1):
        for d in (-1.25, 1.25):
            bx(b, 36.2, 38.0, 5.8, 13.6, s * 6.0 + d - .35, s * 6.0 + d + .35, BODY, name="ripperlug")
        for y in (7.2, 12.2):
            b.cyl(P(37.0, y, s * 6.0), "z", .6, 3.8, M.STEEL, sides=8, name="ripperpin")


# ---------------------------------------------------------------- blade

def wing(h):
    return max(0.0, abs(h) - WF) * WING


COLS = (-BW, -WF, WF, BW)
PROF = [(0.0, 0.0), (1.5, 4.0), (2.6, 9.0), (2.7, 14.0), (1.7, 19.0), (0.0, BH)]     # the plate: back from the face, up


def swept(g, sec, mat, name, strap=None, ends=.3):
    """A closed profile (dx behind the face, y; anticlockwise seen from the left) drawn along the blade's angled line. Its joints lie in the planes where
    the wings begin and are covered by straps; bars along its corners hide the steps of the panels' cut."""
    for h0, h1 in ((-WF, WF), (WF, BW - ends), (ends - BW, -WF)):
        A, B = ([P(FACE + d - wing(h), y, h) for d, y in sec] for h in (h0, h1))
        n, al = len(sec), B[0] - A[0]
        cx, cy = np.mean(sec, 0)
        for i in range(n - 1):
            K.skin(g, [A[i], A[i + 1], B[i + 1], B[i]], [(0, 1, 2, 3)], mat, out=lambda c, i=i: (sec[i + 1][1] - sec[i][1], sec[i][0] - sec[i + 1][0], 0),
                   back=False, along=al, name=name, th=.3, rim=False, flat=False)
        for i in range(1, n - 1):
            g.beam(A[i], B[i], .5, .5, mat, name=name + "edge")
    if strap:
        m = np.mean(sec, 0)
        big = [tuple(m + (np.array(q) - m) * (1 + .3 / np.linalg.norm(np.array(q) - m))) for q in sec]
        plate(g, WF, big, strap, mat, name + "strap", edges=range(len(big) - 1))


def plate(g, h, sec, th, mat, name, sym=True, edges=None, w=.45):
    """An upright plate across the blade at h: outline (dx behind the face, y), bars along the given edges (default: all)."""
    q = [P(FACE + d - wing(h), y, h) for d, y in sec]
    k = max(range(len(q)), key=lambda i: np.linalg.norm(q[i] - q[i - 1]))
    K.skin(g, [a + [0, 0, th / 2] for a in q], [tuple(range(len(q)))], mat, out=(0, 0, 1), th=th, back=mat, along=q[k] - q[k - 1], rim=False, flat=False, name=name, sym=sym)
    m = np.mean(q, 0)
    for i in (range(len(q)) if edges is None else edges):
        a, b = q[i], q[(i + 1) % len(q)]
        d = (b - a) / np.linalg.norm(b - a)
        n = np.array([-d[1], d[0], 0])
        n = n if n @ (m - a) > 0 else -n
        g.beam(a + n * (w / 2 - .06), b + n * (w / 2 - .06), th + .14, w, mat, up=n, name=name + "edge", sym=sym, ext=.05)


def blade(v, body):
    g = body.group("Blade", P(FACE, 0, 0))
    skin = dict(out=(-1, 0, 0), along=(0, 0, 1), crease=40, flat=False)
    V = [P(FACE + d - wing(h), y, h) for d, y in PROF for h in COLS]
    K.skin(g, V, K.grid(len(PROF), 4), BLADEF, th=.5, back=False, name="mould", rimmat=BLADEB, **skin)
    K.skin(g, [q + [.8, 0, 0] for q in V], K.grid(len(PROF), 4), BLADEB, th=.4, back=False, name="mouldback", **{**skin, "out": (1, 0, 0)})
    # cutting edge with its bolts, corner bits
    for a, b in ((-WF, WF), (WF, BW), (-BW, -WF)):
        p = [P(FACE - wing(h), 0, h) for h in (a, b)]
        lean, up = np.array([.70, 1.9, 0]), np.array([-.937, .351, 0])
        g.beam(p[0] + lean + up * .22, p[1] + lean + up * .22, 4.0, .6, EDGE, up=up, name="edge")
        n = max(2, int(abs(b - a) / 4.3))
        for k in range(n):
            q = p[0] + (p[1] - p[0]) * (k + .5) / n + lean + up * .56 + np.array([.351, .937, 0]) * .75
            g.beam(q - [0, 0, .42], q + [0, 0, .42], .84, .4, M.DARKMETAL, up=up, name="edgebolt")
    # the back: a deep box beam below, a lighter one above, a rolled lip on top, all three in one piece from end to end
    swept(g, [(1.8, 1.9), (6.7, 2.4), (6.7, 6.2), (3.0, 7.6)], BLADEB, "beamlow", strap=1.5)
    swept(g, [(3.0, 15.8), (5.3, 16.6), (5.3, 19.3), (2.2, 20.6)], BLADEB, "beamhigh", strap=1.5)
    for h0, h1 in ((-WF, WF), (WF, BW), (-BW, -WF)):
        q0, q1 = (P(FACE + .55 - wing(h), BH - .15, h) for h in (h0, h1))
        g.beam(q0, q1, 1.9, 1.0, BLADEB, name="lip", ext=.15)
    # gussets from beam to beam, evenly spread; a stronger one where the wings begin
    web = [(3.2, 6.6), (6.1, 6.4), (4.9, 16.8), (3.2, 16.8)]
    for h in (12.2, 17.0, 26.2, 30.7):
        plate(g, h, web, .7, BLADEB, "gusset", edges=(1,))
    plate(g, WF, [(3.2, 6.2), (6.7, 6.2), (5.3, 17.0), (3.2, 17.0)], 1.3, BLADEB, "gusset", edges=(1,), w=.8)
    for h in (WF, 30.7, 12.2):
        plate(g, h, [(1.9, 20.0), (3.4, 20.0), (1.7, BH - .4), (1.1, BH - .4)], .7 if h != WF else 1.3, BLADEB, "topgusset", edges=(1,))
    for s in (-1, 1):
        q = P(FACE - wing(BW), 0, s * BW)
        # end plate closes the curve of the blade and both beams
        if s > 0:
            plate(g, BW, [(-.35, .6), (6.6, 1.8), (7.0, 3.0), (7.0, 6.4), (5.6, 19.4), (3.4, BH - .6), (1.6, BH + .5), (-.35, BH + .5)], 1.0, BLADEB, "endplate", w=.6)
        g.box(q + [-.7, 0, -.75], q + [4.2, 5.4, .75], TOOL, name="cornerbit")
        for y in (1.4, 4.0):
            g.box(q + [1.6, y - .35, -.95], q + [2.3, y + .35, .95], M.DARKMETAL, name="cornerbolt")
    # lift rams: two cheeks and a pin each; push arms: a clevis on the lower beam
    for h in (4.35, 6.85):
        plate(g, h, [(3.3, 6.6), (6.0, 6.7), (7.8, 7.9), (7.8, 9.7), (6.6, 10.6), (3.3, 14.4)], .7, SUB, "ramcheek", edges=(1, 2, 3, 4))
    g.cyl(P(FACE + 6.6, 8.8, 5.6), "z", .75, 4.2, M.STEEL, sides=8, sym=True, name="rampin")
    for h in (18.7, 22.1):
        plate(g, h, [(5.6, 2.2), (8.6, 2.6), (9.3, 3.6), (9.3, 5.4), (8.6, 6.4), (5.6, 6.9)], .8, SUB, "armcheek", edges=(1, 2, 3, 4))
    g.cyl(P(FACE + 7.6, 4.4, 20.4), "z", .95, 5.2, M.STEEL, sides=8, sym=True, name="armpin")
    # tilt struts: cheeks on the upper beam
    for h in (19.4, 21.4):
        plate(g, h, [(4.6, 15.2), (6.6, 15.4), (7.3, 16.3), (7.3, 17.8), (6.6, 18.7), (4.6, 19.0)], .6, SUB, "strutcheek", edges=(0, 1, 2, 3, 4))
    g.cyl(P(FACE + 6.2, 17.0, 20.4), "z", .65, 3.4, M.STEEL, sides=8, sym=True, name="strutpin")
    # low guard over the middle, slotted so that one sees through; lifting eyes at its ends
    top = BH + .3
    bx(g, FACE - .1, FACE + .9, top + 2.0, top + 2.8, -13.6, 13.6, BLADEB, name="guardrail")
    for k in range(9):
        h = -13.2 + 26.4 * k / 8
        bx(g, FACE + .05, FACE + .75, top - .2, top + 2.2, h - .4, h + .4, BLADEB, name="guardbar")
    for s in (-1, 1):
        g.beam(P(FACE + .4, top + 2.4, s * 13.4), P(FACE + .4, top + .1, s * 17.0), .8, .8, BLADEB, up=(1, 0, 0), name="guardend", ext=.2)
        g.ring(P(FACE + .6, top + .9, s * 19.0), "z", 1.1, .45, .7, M.DARKMETAL, sides=8, name="liftingeye")

    arms, struts = [], []
    for s, t in ((1, "L"), (-1, "R")):
        a, c = P(16.0, 6.4, s * 20.4), P(FACE + 7.6, 4.4, s * 20.4)
        arm = C.spring_group(body, "Arm" + t, c, a)
        d = (c - a) / np.linalg.norm(c - a)
        n = np.array([d[1], -d[0], 0])                                      # up from the arm
        L = np.linalg.norm(c - a)
        arm.beam(a, a + d * (L - 1.6), 2.0, 3.2, BODY, name="pusharm")
        for k in (-1, 1):
            arm.beam(a + d * 1.5 + n * k * 1.7, a + d * (L - 3.2) + n * k * 1.7, 2.7, .5, BODY, name="armflange")
        arm.beam(a + d * 5, a + d * 22, 2.3, 1.3, SUB, name="armrib")
        for p, r in ((a, 2.0), (c, 1.75)):
            arm.cyl(p, "z", r, 2.5, SUB, cap=M.DARKMETAL.but(name="boss", edge=0, wear=0), sides=12, name="armboss")
        e = a + d * (L * .86) + n * 2.9                                    # foot of the tilt strut
        for k in (-.95, .95):
            arm.beam(e - n * 1.2 + [0, 0, k], e + n * .7 + [0, 0, k], .5, 2.2, SUB, up=d, name="strutlug")
        arm.cyl(e, "z", .6, 3.0, M.STEEL, sides=8, name="strutpin")
        arms.append((arm, a, c))
        b2 = P(FACE + 6.2, 17.0, s * 20.4)
        u = (b2 - e) / np.linalg.norm(b2 - e)
        l2 = np.linalg.norm(b2 - e)
        barrel, rod = C.spring_group(body, "TiltBarrel" + t, b2, e), C.spring_group(body, "TiltRod" + t, b2, e)
        barrel.cyl(e, "z", .95, 1.3, M.DARKMETAL, sides=8, name="eye")
        barrel.tube(e + u * .4, e + u * 7.4, 1.1, M.DARKMETAL, sides=8, name="barrel")
        barrel.cyl(e + u * 7.4, u, 1.25, .7, M.STEEL, sides=8, name="gland")
        barrel.cyl(e + u * 1.9, u, 1.22, .5, M.BLACKMETAL, sides=8, name="band")
        rod.tube(b2 - u * 9.8, b2 - u * .3, .6, M.CHROME, sides=8, name="rod")
        rod.cyl(b2, "z", .95, 1.3, M.DARKMETAL, sides=8, name="eye")
        struts.append((barrel, rod, a, c, e, b2))
    eye = P(FACE + 6.6, 8.8, 5.6)
    rams = ram(body, "Lift", P(-14.6, 23.0, 10.4), eye, 1.25, .62)
    b = body
    bx(b, -17.0, -12.2, 20.8, 25.0, 8.1, 9.1, SUB, sym=True, name="rammount")
    for x in (-16.5, -12.7):
        for y in (21.3, 24.5):
            bx(b, x - .22, x + .22, y - .22, y + .22, 9.0, 9.35, M.STEEL, sym=True, name="mountbolt")
    b.cyl(P(-14.6, 23.0, 10.2), "z", 1.65, 2.2, M.DARKMETAL, sides=12, sym=True, name="rampivot")

    # blade, arms and tilt struts are one stiff frame on the trunnions: it swings, and the blade tips back a little as it comes up
    hub, edge = P(16.0, 6.4), P(FACE, 0)
    reach, rest = math.hypot(*(edge - hub)[:2]), math.atan2(edge[1] - hub[1], hub[0] - edge[0])

    def swung(q, t):
        d = v3(q) - hub
        return hub + np.array([d[0] * math.cos(t) - d[1] * math.sin(t), d[0] * math.sin(t) + d[1] * math.cos(t), d[2]])

    lo, hi, n = BLADE
    keys = {}
    for k in range(n + 1):
        t = -(math.asin((edge[1] + lo + (hi - lo) * k / n - hub[1]) / reach) - rest)       # (the blade is towards -x: up is clockwise)
        off = swung(swung(edge, t) - edge + hub, -t) - hub                                  # in the blade's own, turned axes
        q = {"Blade": dict(rot=(0, 0, math.degrees(t)), off=tuple(off)), **rams(swung(eye, t))}
        q.update({r.name: rigid_pose(r, a, c, a, swung(c, t)) for r, a, c in arms})
        for barrel, rod, a, c, e, b2 in struts:
            q.update({r.name: rigid_pose(r, e, b2, swung(e, t), swung(b2, t)) for r in (barrel, rod)})
        keys[2 * k] = q
    v.anim("blade", 2 * n + 1, keys)


def ripper(v, body):
    g = body.group("Ripper", P(44, 11, 0))
    bx(g, 43.4, 46.8, 9.4, 13.2, -11.5, 11.5, BODY, name="ripperbeam")
    for s in (-1, 1):
        bx(g, 43.1, 47.1, 9.1, 13.5, s * 11.7 - .4, s * 11.7 + .4, SUB, name="beamend")
    for h in (-8.6, 0.0, 8.6):
        # pocket on the beam, the shank through it with its adjusting holes and a pin
        bx(g, 46.2, 49.0, 8.8, 13.8, h - 1.45, h + 1.45, SUB, name="shankpocket")
        bx(g, 46.6, 48.6, 8.0, 18.6, h - .7, h + .7, TOOL, name="shank")
        for y in (15.4, 17.2):
            bx(g, 47.2, 48.0, y - .4, y + .4, h - .8, h + .8, BORE, name="shankhole")
        g.cyl(P(47.6, 11.4, h), "z", .6, 3.6, M.STEEL, sides=8, name="shankpin")
        g.beam(P(47.6, 9.2, h), P(46.5, 4.6, h), 1.4, 2.2, TOOL, up=(1, 0, 0), name="shank")
        g.beam(P(46.7, 5.2, h), P(43.9, 1.9, h), 1.9, 1.7, M.DARKMETAL, up=(1, 0, 0), name="tooth")
        g.beam(P(44.6, 2.7, h), P(42.8, .9, h), 1.3, 1.0, TOOL, up=(1, 0, 0), name="toothtip")
    for s in (-1, 1):
        for d in (-1.25, 1.25):
            bx(g, 41.8, 43.6, 9.6, 13.4, s * 6.0 + d - .35, s * 6.0 + d + .35, BODY, name="lug")
        for y in (10.4, 12.4):
            g.cyl(P(42.8, y, s * 6.0), "z", .55, 3.8, M.STEEL, sides=8, name="lugpin")
    links = []
    for s, t in ((1, "L"), (-1, "R")):
        a, c = P(37.0, 7.2, s * 6.0), P(42.8, 10.4, s * 6.0)
        q = C.spring_group(body, "RipperLow" + t, c, a)
        q.beam(a, c, 1.5, 1.7, BODY, name="ripperlink", ext=.6)
        links.append((q, a, c))
    pin = P(42.8, 12.4, 6.0)
    lift = ram(body, "RipperTop", P(37.0, 12.2, 6.0), pin, .95, .6)
    keys = {}
    for k in range(6):
        off = (0, -RDOWN * k / 5, 0)
        keys[2 * k] = {"Ripper": dict(off=off), **{q.name: C.shock_pose(q, c, a, c + off, a) for q, a, c in links}, **lift(pin + off)}
    v.anim("ripper", 11, keys)


# ---------------------------------------------------------------- the vehicle

def build():
    v = Vehicle("bulldozer")
    b = v.group("Body", (8, 0, 8))
    on_, brake = b.group("LightsOn", P(-5, 32, 0)), b.group("BrakeOn", P(28, 41, 0))
    hull(b)
    hood(b, on_)
    cab(b, on_, brake)
    cockpit(b)
    stern(b, brake)
    track(v, b)
    blade(v, b)
    ripper(v, b)
    v.toggle("lights", "LightsOn")
    v.toggle("brake", "BrakeOn")
    return v, dict(width=1024, density=4.0, dirt=.75, dirt_height=16.0, isolate=("Blade",))
