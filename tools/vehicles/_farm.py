"""What the tractor and its six implements share: painted farm steel, tyres, the drawbar with its stand, the frame of the animations.

Points are P(x, y, h), h = distance from the centre plane towards the left (+Z). On an implement x = 8 is the axle (the origin of the entity),
the coupler sits over the tow ball at x = 8 - 16 * trailer.length, y = 6."""
import math

import numpy as np

from vkit import mats as M
from vkit.shape import Part, arm_angle, frame_along, rot  # noqa: F401

from ._trailer import BLK, DARK, SUB, ZINC, LEVER, JOCKEY_UP, coupler, disc_cut, jockey  # noqa: F401


def P(x, y, h=0.0):
    return np.array([x, y, 8.0 + h])


def bx(g, x0, x1, y0, y1, h0, h1, mat, **kw):
    return g.box(P(x0, y0, h0), P(x1, y1, h1), mat, **kw)


def paint(name, slot="primary", **kw):
    """Matte paint of a machine that stands in the weather."""
    return M.PAINT.but(**{**dict(name=name, paint=slot, graphics=None, reflect=None, grain=.03, mottle=.05, edge=.14, wear=.05, wear_color=(134, 126, 120), dirt=1.1), **kw})


BODY = paint("body")
RIM = paint("rim", "secondary", wear=.03)
TOOL = M.STEEL.but(name="toolsteel", color=(150, 149, 146), grain=.06, mottle=.10, wear=.12, dirt=.9, reflect=None)
IRON = M.Mat("iron", (84, 82, 80), grain=.08, mottle=.09, edge=.22, wear=.08, wear_color=(150, 148, 144), dirt=1.2)
GUARD = M.Mat("ptoguard", (226, 170, 32), grain=.04, edge=.12, dirt=.9)
SOILY = 1.8


def farm_wheel(g, c, R, w, rim, n, lug=.9, o=1, bar=.95, face=RIM):
    """Drive tyre with chevron bars on a painted steel wheel; o = 1: the outside is towards +z. R over the bars."""
    cx, cy, cz = c
    body = R - lug
    side = M.RUBBER.but(name="sidewall", dirt=1.0, color=(38, 38, 41), edge=.12,
                        pattern=lambda q: 1 - .22 * (np.abs(np.hypot(q.P[:, 0] - cx, q.P[:, 1] - cy) - rim - .9) < .16))
    tread = M.TREAD.but(name="lug", dirt=SOILY, color=(45, 44, 44), edge=.2)
    sides = 20 if R > 8 else 16
    flat = ("down", "north", "south", "east", "west")
    g.ring(c, "z", body, 1.4, w * .84, M.TREAD.but(name="groove", color=(25, 24, 25), dirt=2.0), sides=sides, name="carcass", skip=flat)
    disc_cut(g, c, body - .06, rim + .4, -w * .42, w * .42, side, density=5)
    g.ring(c, "z", body - .5, body - .5 - rim, w * .98, side, sides=sides, name="wall", skip=flat)
    disc_cut(g, c, body - .56, rim - .05, -w * .49, w * .49, side, density=5)

    def lugs(q):
        # chevron: on each side one bar from just past the middle to the shoulder, half a pitch apart; its middle end leads and touches the ground
        # first. The bar runs on over the edge as a foot on the sidewall.
        a = min(w * .30, math.pi * R / n * .62)
        for s in (-1, 1):
            Rk = rot(0, 0, (s + 1) * 90 / n)
            y = (body - .35 + R) / 2
            p1, p2 = np.array([-a, y, -s * w * .03]), np.array([a, y - .06, s * w * .49])
            foot = [a + bar * .10, body - lug * .62, s * w * .475]
            d = p2 - p1
            for m in (Part(q._name("lug"), (p1 + p2) / 2, (np.linalg.norm(d) / 2, (R - body + .35) / 2, bar / 2), frame_along(d), tread, skip=("down",)),
                      Part(q._name("foot"), foot, (bar * .62, lug * .92, w * .05), rot(0, 0, 14), tread, skip=("up", "south" if s < 0 else "north"))):
                m.c, m.R = np.array(c) + Rk @ m.c, Rk @ m.R
                q._add([m], False)
    g.radial(c, "z", n, lugs)
    rim_disc(g, c, w, rim, o, face)


def rib_wheel(g, c, R, w, rim, o=1, ribs=3, face=RIM):
    """Steering or carrying tyre: smooth with ribs running round it."""
    cx, cy, cz = c
    side = M.RUBBER.but(name="sidewall", dirt=1.0, color=(38, 38, 41), edge=.12,
                        pattern=lambda q: 1 - .22 * (np.abs(np.hypot(q.P[:, 0] - cx, q.P[:, 1] - cy) - rim - .6) < .12))
    tread = M.TREAD.but(name="rib", dirt=SOILY, color=(45, 44, 44), edge=.2)
    flat = ("down", "north", "south", "east", "west")
    g.ring(c, "z", R - .45, 1.2, w * .86, M.TREAD.but(name="groove", color=(25, 24, 25), dirt=2.0), sides=16, name="carcass", skip=flat)
    for k in range(ribs):
        z = (k - (ribs - 1) / 2) * w * .86 / ribs
        g.ring((cx, cy, cz + z), "z", R + .08, .7, w * .5 / ribs, tread, sides=16, name="rib", skip=("down",))
    disc_cut(g, c, R - .5, rim + .3, -w * .43, w * .43, side, density=5)
    g.ring(c, "z", R - .9, R - .9 - rim, w * .98, side, sides=16, name="wall", skip=flat)
    disc_cut(g, c, R - .95, rim - .05, -w * .49, w * .49, side, density=5)
    rim_disc(g, c, w, rim, o, face)


def rim_disc(g, c, w, rim, o, face):
    cx, cy, cz = c
    flat = ("up", "north", "south", "east", "west")
    n = 8
    for p in g.ring(c, "z", rim + .06, .3, w * .94, face, sides=16, name="barrel", skip=flat):
        p.face_mats["down"] = face
    disc_cut(g, c, rim + .12, rim - .55, -w * .5, w * .5, face, density=7)
    zf = o * w * .14

    def relief(q):
        x, y = q.P[:, 0] - cx, q.P[:, 1] - cy
        r = np.hypot(x, y)
        a = (np.arctan2(y, x) / (2 * math.pi) * n) % 1 - .5
        d = np.hypot(a * 2 * math.pi * rim * .68 / n, r - rim * .68)
        return 1.03 - .22 * M.smooth(r, rim * .82, rim) + .14 * ((d > rim * .13) & (d < rim * .18)) - .2 * (np.abs(r - rim * .44) < .1)
    disc_cut(g, c, rim - .02, -1, zf - .15, zf + .15, face.but(name="wheeldisc", pattern=relief), holes=n, hr=rim * .68, hs=rim * .12, density=7)
    disc_cut(g, c, rim - .05, -1, zf - o * .9 - .1, zf - o * .9 + .1, M.BLACKMETAL.but(name="well", color=(24, 24, 27)), density=4)
    g.cyl((cx, cy, cz + zf + o * .35), "z", rim * .38, .8, face, sides=12, name="hat")
    g.cyl((cx, cy, cz + zf + o * .95), "z", rim * .19, .9, M.DARKMETAL, sides=8, name="hub")
    k = min(1.0, rim / 5)
    g.radial(c, "z", 6, lambda q: q.box((cx - .24 * k, cy + rim * .28 - .24 * k, zf + cz + o * .85 - .2), (cx + .24 * k, cy + rim * .28 + .24 * k, zf + cz + o * .85 + .2),
                                        M.STEEL, name="nut", skip=("down",)))


# ---------------------------------------------------------------- implements

def wheels(v, x, r, h, w, rim, n=12, kind="farm", centre=0.0, name="Wheel", sides=("L", "R")):
    """The two carrying wheels at centre +- h, all that `wheelspinrear` turns. Returns their names."""
    out = []
    for s in sides:
        o = 1 if s == "L" else -1
        c = P(x, r, centre + o * h)
        g = v.group(f"{name}R{s}", c)
        (farm_wheel if kind == "farm" else rib_wheel)(g, c, r, w, rim, *((n,) if kind == "farm" else ()), o=o)
        out.append(g.name)
    return out


def tongue(b, px, apex, h0=0.0, stand=None):
    """Coupler on the ball, the square beam back to x = apex; the stand that winds down while nothing pulls it."""
    coupler(b, px, apex)
    jockey(b, stand if stand is not None else px + 12, h0)


def shaft(b, x0, x1, y=9.6, h=0.0):
    """Power take-off: the telescoping shaft in its yellow guard from the tractor to the gearbox."""
    b.tube(P(x0, y - .5, h), P((x0 + x1) / 2 + .6, y - .2, h), .85, GUARD, sides=8, cap=M.BLACKMETAL, name="ptoguard")
    b.tube(P((x0 + x1) / 2 - .6, y - .2, h), P(x1, y, h), 1.05, GUARD, sides=8, cap=M.BLACKMETAL, name="ptoguard")
    b.cyl(P(x0 - .3, y - .5, h), "x", .62, 1.4, M.STEEL, sides=8, name="ptoyoke")


def hoses(b, px, x1, y1, h):
    """Two hydraulic hoses along the tongue."""
    for k, m in ((0, M.RUBBER), (.6, M.RUBBER.but(name="hosered", color=(120, 34, 28)))):
        b.path([P(px + 4.4, 8.0, h * .8 + k), P(px + 7, 9.0, h + k), P((px + x1) / 2, 9.0, h + k), P(x1, y1, h + k)], .42, m, name="hose")


def close(v, wheel_names, loaded=False, lights=True):
    v.spin("wheelspinrear", wheel_names)
    if lights:
        v.toggle("lights", "LightsOn")
        v.toggle("brake", "BrakeOn")
    if loaded:
        v.toggle("loaded", "Loaded")
    v.anim("parked", 2, {0: {"Parked": dict(off=(0, JOCKEY_UP, 0))}, 1: {"Parked": dict(off=(0, 0, 0))}})


def tail_lamps(b, on, brake, x, y, h):
    """Small round-the-corner lamps and a triangle, enough for the lane."""
    from vkit import comps as C
    for s in (-1, 1):
        C.lamp(b, on, P(x, y, s * h), 1.7, 1.1, depth=.6, face="east", lens=M.TAIL, lens_on=M.TAIL_ON)
        C.lamp(b, brake, P(x, y - 1.6, s * h), 1.7, 1.1, depth=.6, face="east", lens=M.TAIL, lens_on=M.BRAKE_ON)
