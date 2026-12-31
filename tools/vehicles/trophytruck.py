"""Trophy truck: the desert racer among the pickups. Fibreglass shell on a tube frame, 39 inch tyres, half a block of travel at each
end: long A-arms in front, behind a solid axle on boxed trailing arms, its coilovers and bypass shocks standing up through the open
bed, fuel cell and radiator behind the cab, two spares at the back, round lamps along the roof.

All points are written as P(x, y, h): h = distance from the centre plane towards the vehicle's left (+Z); `sym=True` adds the
right-hand twin. Axles at x = -21 and 36, ride height y = 8, wheels 14 px out. The cockpit is written in the sport UTV's seat
coordinates, Q(x, y, h), and moved as a whole."""
import math

import numpy as np

from vkit import comps as C
from vkit import mats as M
from vkit import skin as K
from vkit.shape import Group, rot, Vehicle, arm_angle
from vehicles import utv as U
from vehicles.utv import BELT, BLK, CAGE, CARBON, COLORS, CORE, DARK, GREY, MESH, P, REDCAN, SKID, SUB, VINYL
from vehicles.utv import _bolts, _leds, annulus, link_group, link_pose, logo, mir, painted, plate, pop, rodend, shock_turn

TRAVEL_F, TRAVEL_R = 7.5, 8.5          # = vehicle.suspension in assets/modernvehicles/entities/trophytruck.json
FX, RX, WY, WH, WR = -21.0, 36.0, 8.0, 14.0, 8.0
LOCK = 24
SX, SY = -5.6, 3.6                     # cockpit against the sport UTV's: riderPos x = .05 - SX / 16, y = .206 + SY / 16
DRIVER = U.DRIVER
FLOOR = 9.35


def Q(x, y, h=0.0):
    return P(x + SX, y + SY, h)


# ---------------------------------------------------------------- materials

ARM = M.Mat("arm", (60, 62, 68), grain=.04, edge=.2, wear=.06, dirt=.9, reflect="mild")               # boxed steel arms
TUBE = CAGE.but(name="tubes", color=(152, 156, 164))
AXLE = M.CASTALU.but(name="axlehousing", color=(92, 95, 102))
BORE = M.BLACKMETAL.but(name="bore", color=(13, 13, 15), edge=0, wear=0, dirt=0)
CHEQ = M.ALU.but(name="cellplate", color=(156, 158, 162), dirt=.6, reflect=None,
                 pattern=lambda c: np.where((np.abs((c.st[:, 0] / 2.6) % 1 - .5) < .03) | (np.abs((c.st[:, 1] / 2.6) % 1 - .5) < .03), .72, 1.0))
NET = M.Mat("net", (32, 33, 37), grain=.05, edge=.06, alpha=lambda c: M.grid(1.05, .4)(c) | U._rim(c, .4))
GLASS = M.GLASS.but(name="windscreen", color=(214, 228, 236),
                    alpha=lambda c: U._rim(c, .3))
DISC = M.STEEL.but(name="disc", density=5, pattern=lambda c: np.where((np.hypot(c.P[:, 0] - c.part.c[0], c.P[:, 1] - c.part.c[1]) % .8) < .2, .7, 1.0))


def _step(v, s=.2):
    return (np.floor(v / s) + .5) * s


def livery(c):
    """One long blade from the nose over the front arch, down across the door and up the bedside to the tail, with a thin line under it;
    shards fall off behind both wheels. Drawn on a coarse grid, so the edges are crisp steps."""
    x, y, h = _step(c.P[:, 0]), _step(c.P[:, 1]), np.abs(c.P[:, 2] - 8)
    g = np.zeros(len(x), int)
    if abs(c.n[2]) < .55:
        # on top: the blade runs along the crest of the fenders and bedsides
        e = np.abs(h - 13.0)
        g[e < 1.9] = 3
        g[e < 1.4] = 2
        return g
    d = y - np.interp(x, [-33, -21, -10, 0, 12, 24, 36, 48, 54], [17.5, 23.4, 19.6, 13.4, 13.0, 16.4, 23.8, 21.6, 20.6])
    w = np.interp(x, [-33, -10, 2, 24, 54], [.6, 1.7, 2.1, 2.2, 2.6])
    g[np.abs(d + .5) < w + .9] = 3
    g[np.abs(d) < w] = 2
    q = x + .6 * (y - 14)
    cell = np.floor(q / 1.6) * 12.9898 + np.floor(y / 1.2) * 3.7
    g[(d < -w - 1.4) & (np.abs(np.sin(cell) * 43758.5453) % 1 < np.interp(q, [12, 15, 24, 28], [0, .5, .15, 0]))] = 2
    return g


BODY = M.PAINT.but(name="body", graphics=livery, density=5, wear=0)
TRIM = M.ACCENT.but(name="trim", density=5, wear=0)
PLAIN = M.PAINT.but(name="plain", wear=0)
NUM = M.text_mask("42")


def door_gfx(c):
    g = livery(c)
    if abs(c.n[2]) < .5:
        return g
    x, y = c.P[:, 0], c.P[:, 1]
    d = 1.0 if c.n[2] > 0 else -1.0
    cx, cy, p = 2.2, 17.0, .92
    s = x - cx + .25 * (y - cy)
    g[(np.abs(s) < 5.2) & (np.abs(y - cy) < 3.35)] = 6
    g[(np.abs(s) < 4.8) & (np.abs(y - cy) < 2.95)] = 5
    g[M.stamp(NUM, (cx - d * NUM.shape[1] * p / 2, cy + NUM.shape[0] * p / 2, 0), (d, 0, 0), (0, -1, 0), p)(c)] = 6
    return g


def hood_gfx(c):
    """Black centre with a double line, the name at its front edge."""
    x, h = c.P[:, 0], np.abs(c.P[:, 2] - 8)
    g = np.zeros(len(x), int)
    e = h - np.interp(x, [-33, -8], [3.0, 4.6])
    g[e < 1.0] = 3
    g[e < .5] = 5
    g[e < 0] = 6
    m = M.text_mask("FALX")
    g[M.stamp(m, (-30.2, 0, 8 - m.shape[1] * .17), (0, 0, 1), (-1, 0, 0), .34)(c)] = 5
    return g


def roof_gfx(c):
    h = np.abs(c.P[:, 2] - 8)
    g = np.zeros(len(h), int)
    if c.n[1] > .9:
        g[(h > 6.6) & (h < 9.0)] = 2
        g[((h > 6.1) & (h < 6.6)) | ((h > 9.0) & (h < 9.5))] = 3
        g[M.stamp(NUM, (1.6, 0, 8 + NUM.shape[1] * .6), (0, 0, -1), (1, 0, 0), 1.2)(c)] = 6
    return g


# ---------------------------------------------------------------- wheels

def wheel(g, c, width=5.2, o=1):
    """39 inch desert tyre on a beadlock wheel with eight round windows; o = 1: the outside is towards +z."""
    cx, cy, cz = c
    flat = ("east", "west", "north", "south")
    R = lambda q: np.hypot(q.P[:, 0] - cx, q.P[:, 1] - cy)  # noqa: E731
    mask, px, r0 = M.text_mask("FALX"), .30, 5.75

    def letters(q):
        x, y = q.P[:, 0] - cx, q.P[:, 1] - cy
        r = np.hypot(x, y)
        x = x * (1.0 if q.n[2] > 0 else -1.0)
        col = np.full((len(x), 3), np.nan)
        for s in (1, -1):                                        # twice round, the right way up at the top and the bottom
            j = np.floor(np.arctan2(x * s, y * s) * r0 / px + mask.shape[1] / 2).astype(int)
            i = np.floor((r0 + 2.5 * px - r) / px).astype(int)
            ok = (i >= 0) & (i < 5) & (j >= 0) & (j < mask.shape[1])
            hit = np.zeros(len(x), bool)
            hit[ok] = mask[i[ok], j[ok]]
            col[hit] = (212, 212, 204)
        return 1 - .25 * (np.abs(r - 4.85) < .12) + .12 * (np.abs(r - 6.7) < .12), col
    side = M.RUBBER.but(name="sidewall", dirt=.7, color=(38, 38, 41), edge=.2)
    tread = M.TREAD.but(name="lug", dirt=1.1, color=(43, 43, 46), edge=.20)
    n = 16
    g.ring(c, "z", 7.35, 2.6, width * .74, M.TREAD.but(name="groove", color=(24, 24, 26), dirt=1.2), sides=n, name="carcass", skip=("down",) + flat)
    annulus(g, c, 7.2, 4.5, (-width * .372, width * .372), M.RUBBER, density=3)
    for p in g.ring(c, "z", 6.95, 2.3, width * .94, side, sides=n, name="sidewall", skip=flat):
        p.face_mats["down"] = M.BLACKMETAL
    annulus(g, c, 6.82, 4.6, (-width * .472, width * .472), side.but(name="sidewalltext", pattern=letters), density=6.5)
    k = 16
    pitch = 2 * math.pi * WR / k

    def lugs(q):
        # two staggered rows of blocks in the middle, shoulder blocks half a pitch on that wrap over the edge
        for s in (-1, 1):
            x = cx + pitch * .16 * s
            q.box((x - pitch * .32, cy + 7.0, cz + s * .74 - .58), (x + pitch * .32, cy + WR, cz + s * .74 + .58), tread, rot_=(0, s * 16, 0), name="lug", skip=("down",))
            x = cx + pitch * (.5 + .10 * s)
            q.box((x - pitch * .34, cy + 6.2, cz + s * 1.92 - .68), (x + pitch * .34, cy + 7.8, cz + s * 1.92 + .68), tread, rot_=(s * 10, s * 7, 0), name="shoulder",
                  skip=("down", "south" if s < 0 else "north"))
    g.radial(c, "z", k, lugs)
    # wheel: dark well, dished alloy face with round windows, bolted beadlock ring in the accent colour
    zf = cz + o * 1.15
    annulus(g, (cx, cy, zf - o * .55), 4.6, -1, (-.1, .1), BORE, density=2)

    def windows(q):
        x, y = q.P[:, 0] - cx, q.P[:, 1] - cy
        r, a = np.hypot(x, y), (np.arctan2(y, x) / (2 * math.pi) * 8) % 1 - .5
        d = np.hypot(a * 2 * math.pi * 2.85 / 8, r - 2.85)
        return (r < 4.5) & (d > .74)
    face = M.ALU.but(name="wheelface", dirt=.5, reflect=None, edge=0, alpha=windows, pattern=lambda q: 1.06 - .30 * M.smooth(R(q), 1.2, 1.5) * (1 - M.smooth(R(q), 1.6, 2.1)) - .16 * (R(q) > 4.0))
    p = g.box((cx - 4.5, cy - 4.5, zf - .2), (cx + 4.5, cy + 4.5, zf + .2), face, name="wheelface", density=6, skip=("up", "down", "east", "west"))[0]
    p.occ = [((0, 0, 0), (.01, .01, .01))]
    g.radial(c, "z", 8, lambda q: q.beam((cx, cy + 1.5, zf + o * .32), (cx, cy + 4.1, zf + o * .55), .55, .3, M.ALU, up=(0, 0, 1), name="rib", skip=("east", "west")), start=22.5)
    lock = M.PAINT.but(name="beadlock", dirt=.6, wear=0, graphics=lambda q: np.where(R(q) > 4.82, 3, 0), pattern=_bolts(cx, cy, 16, 4.66, .2), density=6)
    g.ring((cx, cy, cz + o * 2.38), "z", 5.1, .78, .4, lock, sides=n, name="beadlock", skip=("down",) + flat)
    annulus(g, (cx, cy, cz + o * 2.38), 5.0, 4.25, (-.2, .2), lock, density=6)
    g.ring((cx, cy, cz + o * 1.8), "z", 4.5, .3, 1.3, M.BLACKMETAL, sides=n, name="barrel", skip=("up",) + flat)
    g.cyl((cx, cy, zf + o * .45), "z", 1.35, .9, M.DARKMETAL, cap=M.ALU.but(name="wheelhub", pattern=_bolts(cx, cy, 6, .98, .18), density=7), sides=12, name="centre")
    g.cyl((cx, cy, zf + o * 1.0), "z", .55, .5, pop("hubcap", dirt=.4), sides=8, name="cap")


# ---------------------------------------------------------------- suspension

def bypass(v, tag, top, low, r=.95):
    """Bypass shock: a fat body with tubes along it (Byp<tag>) and a sliding rod (Rod<tag>)."""
    d = (low - top) / np.linalg.norm(low - top)
    L = np.linalg.norm(low - top)
    g = link_group(v, "Byp" + tag, top, low)
    g.box(top - .55, top + .55, M.DARKMETAL, name="eye")
    body = M.TITANIUM.but(name="bypbody", color=(150, 152, 158), dirt=.5)
    g.tube(top + d * .4, top + d * L * .62, r, body, sides=8, cap=M.DARKMETAL, name="body")
    x, z = g.R[:, 0], g.R[:, 2]
    for a in (20, 75, 130, 200, 310):
        q = (x * math.cos(math.radians(a)) + z * math.sin(math.radians(a))) * (r + .22)
        g.tube(top + d * L * .10 + q, top + d * L * (.50 if a % 2 else .56) + q, .26, M.STEEL.but(name="byptube", reflect=None), sides=4, name="byptube")
    g.cyl(top + d * L * .60, d, r * 1.14, .8, pop("bypcap", dirt=.4), sides=8, name="bypcap")
    g.cyl(top + d * L * .08, d, r * 1.12, .6, pop("bypcap", dirt=.4), sides=8, name="bypcap")
    s = g.group("Rod" + tag, low)
    s.R = g.R
    s.tube(top + d * L * .50, low, .36, M.CHROME, sides=4, name="rod")
    s.box(low - .55, low + .55, M.DARKMETAL, name="rodeye")


def bypass_pose(v, tag, top, low, low1):
    return {"Byp" + tag: dict(rot=link_pose(v.find("Byp" + tag), top, low, top, low1)["rot"]),
            "Rod" + tag: dict(off=(0, np.linalg.norm(low1 - top) - np.linalg.norm(low - top), 0))}


def front_corner(v):
    """The left front wheel with everything that moves; returns the joints' end points."""
    t = "FL"
    hub = P(FX, WY, WH)
    lo, up = (P(FX, 7.4, 2.4), P(FX, 6.0, 11.6)), (P(FX, 13.0, 4.0), P(FX, 11.4, 11.4))
    g = link_group(v, "ArmLow" + t, *lo)
    for s in (-1, 1):                                            # boxed arm: two plates that meet at the ball joint, a web between
        a = lo[0] + [s * 4.2, 0, 0]
        g.beam(a, lo[1] + [s * .7, .1, -.4], 1.1, 1.5, ARM, name="leg")
        g.cyl(a, "x", .85, 1.5, M.STEEL, sides=8, name="bush")
    m = lo[0] + (lo[1] - lo[0]) * .55
    plate(g, m + [-2.2, .55, -1.6], m + [2.2, .55, -1.6], m + [-2.2, .3, 3.0], .3, ARM, under=ARM, name="web")
    g.box(P(FX - 3.2, 6.6, 7.9), P(FX + 2.4, 8.0, 8.9), ARM, name="shockmount")
    g.box(lo[1] - .6, lo[1] + .6, M.STEEL, name="balljoint")
    g = link_group(v, "ArmUp" + t, *up)
    for s in (-1, 1):
        a = up[0] + [s * 3.0, 0, 0]
        g.beam(a, up[1] + [s * .5, 0, -.4], .8, .9, ARM, name="leg")
        g.cyl(a, "x", .65, 1.2, M.STEEL, sides=8, name="bush")
    g.box(up[1] - .5, up[1] + .5, M.STEEL, name="balljoint")
    s = v.group("Susp" + t, hub)
    kp = P(FX, WY, 11.8)
    k = s.group("Steer" + t, kp)
    k.box(P(FX - .8, 5.6, 11.1), P(FX + .8, 11.8, 12.0), M.CASTALU, name="upright")
    k.cyl(P(FX, WY, 12.4), "z", 1.7, 1.2, M.CASTALU, sides=8, name="hubcarrier")
    k.beam(P(FX, 7.0, 11.5), P(FX + 3.4, 7.0, 10.8), .7, .7, M.CASTALU, name="steerarm")
    k.box(P(FX - 4.0, 6.8, 11.9), P(FX - 2.2, 10.4, 13.2), pop("caliper"), name="caliper")
    w = k.group("Wheel" + t, hub)
    wheel(w, tuple(hub))
    annulus(w, P(FX, WY, 12.5), 3.9, 1.4, (-.14, .14), DISC, density=5)
    tie = P(FX + 3.0, 8.4, 3.4), P(FX + 3.4, 7.05, 10.8)
    g = link_group(v, "Tie" + t, *tie)
    g.tube(tie[0], tie[1], .32, M.STEEL, sides=4, name="tie")
    g.cyl(tie[0] + (tie[1] - tie[0]) * .13, tie[1] - tie[0], .62, 1.8, M.RUBBER, sides=8, name="gaiter")
    rodend(g, tie[1], .5, "y")
    top, low = P(FX + 2.0, 23.4, 7.3), P(FX + 1.4, 7.6, 8.4)
    U.coilover(v, t, top, low, 1.5, .56, 6, 1.6)
    btop, blow = P(FX - 2.6, 23.0, 7.3), P(FX - 2.2, 7.6, 8.4)
    bypass(v, t, btop, blow, .85)
    return dict(lo=lo, up=up, tie=tie, shock=(top, low), byp=(btop, blow), kp=kp, perch=1.6)


def pose_front(v, side, pts):
    m = (lambda p: p) if side == "FL" else mir

    def pose(d):
        z = -1.1 * (d / TRAVEL_F) ** 2                           # the wheel follows the arms' arc a little
        mv = np.array([0, d, z])
        out = {"Susp" + side: dict(off=(0, d, z if side == "FL" else -z))}
        for key, nm in (("lo", "ArmLow"), ("up", "ArmUp"), ("tie", "Tie")):
            a, b = pts[key]
            out[nm + side] = link_pose(v.find(nm + side), m(a), m(b), m(a), m(b + mv))
        a, b = pts["lo"]
        for key in ("shock", "byp"):                             # both stand on the lower arm
            top, low = pts[key]
            low1 = low + mv * (low[2] - a[2]) / (b[2] - a[2])
            out.update(shock_turn(v, side, m(top), m(low), m(low1), pts["perch"]) if key == "shock" else bypass_pose(v, side, m(top), m(low), m(low1)))
        return out
    return pose


def steer_anim(v, pts):
    keys = {}
    for f in range(0, 21, 2):
        s = (f - 10) / 10
        Rk = rot(0, LOCK * s, 0)
        e = {"SteerFL": dict(rot=(0, LOCK * s, 0)), "SteerFR": dict(rot=(0, LOCK * s, 0)), "SteeringWheel": dict(rot=(0, 0, 130 * s))}
        for side, m in (("FL", lambda p: p), ("FR", mir)):
            a, b, k = m(pts["tie"][0]), m(pts["tie"][1]), m(pts["kp"])
            b1 = k + Rk @ (b - k)
            e["Tie" + side] = link_pose(v.find("Tie" + side), a, b, a + np.array([0, 0, b1[2] - b[2]]), b1)
        keys[f] = e
    v.anim("steer", 21, keys)


ARM_H, ARM_A, ARM_B = 9.5, (14.2, 10.0), (RX - .6, 7.6)          # trailing arms: h, pivot, end on the axle
UP_A, UP_B, UP_HA, UP_HB = (21.0, 14.6), (RX - .4, 11.4), 5.6, 1.6
COIL_R = (P(24.6, 28.6, 8.4), P(28.6, 9.6, 9.5))
BYP_R = (P(30.6, 30.2, 8.4), P(32.2, 9.6, 9.5))
PROP = (12.0, 10.4), (RX - 3.0, 8.2)
ARM_L = math.dist(ARM_A, ARM_B)


def rear_axle(v):
    """Solid axle on two boxed trailing arms and a pair of upper links. Its two animations add up: each wheel lifts its own end."""
    g = v.group("Axle", P(RX, WY, 0))
    g.tube(P(RX, WY, -12.2), P(RX, WY, 12.2), 1.2, AXLE, sides=8, name="axletube")
    g.cyl(P(RX, WY, 0), "x", 2.9, 2.8, AXLE, sides=12, name="diff")
    g.cyl(P(RX + 1.7, WY, 0), "x", 2.2, .9, M.ALU.but(name="diffcover", dirt=.8, pattern=lambda c: np.where((c.P[:, 1] / .8) % 1 < .3, .7, 1.05)), sides=8, name="diffcover")
    g.tube(P(RX - 1.2, WY, 0), P(RX - 3.2, WY + .1, 0), 1.0, AXLE, sides=8, name="pinion")
    for s in (-1, 1):                                            # truss over the housing, tabs of the upper links, bump pads, brakes
        g.beam(P(RX, 10.9, s * 1.4), P(RX, 9.2, s * 9.0), 1.0, .5, ARM, name="truss")
        g.box(P(RX - .9, 9.8, s * UP_HB - .8), P(RX + .3, 12.0, s * UP_HB + .8), ARM, name="linktab")
        g.box(P(RX - 1.4, 6.6, s * ARM_H - .9), P(RX + 1.3, 9.4, s * ARM_H + .9), ARM, name="armclamp")
        g.box(P(RX + 1.9, 6.8, s * 12.6 - .7), P(RX + 3.7, 10.4, s * 12.6 + .7), pop("caliper2"), name="caliper")
    w = g.group("WheelRL", P(RX, WY, WH))
    wheel(w, (RX, WY, 8 + WH))
    annulus(w, P(RX, WY, 12.4), 3.9, 1.4, (-.14, .14), DISC, density=5)
    g.mirror(w, lambda n: n.replace("RL", "RR"))
    for t, s in (("RL", 1), ("RR", -1)):
        m = (lambda p: p) if s > 0 else mir
        a, b = P(*ARM_A, ARM_H * s), P(*ARM_B, ARM_H * s)
        q = v.group("Trail" + t, a)
        k = a + (b - a) * .62 + [0, -.3, 0]
        q.cyl(a, "z", 1.05, 2.0, M.STEEL, sides=8, name="pivot")
        q.beam(a, k, 1.5, 1.9, ARM, name="arm", ext=.1)
        q.beam(k, b, 1.5, 2.5, ARM, name="arm", ext=.1)
        q.beam(a + (k - a) * .16, a + (k - a) * .9, 1.62, .8, painted("armflash", dirt=.8), name="inlay")
        for x, y in ((28.6, 9.6), (32.2, 9.6)):
            q.box(P(x - .8, y - 1.6, s * ARM_H - .85), P(x + .8, y - .1, s * ARM_H + .85), ARM, name="shocktab")
        a, b = P(*UP_A, UP_HA * s), P(*UP_B, UP_HB * s)
        q = link_group(v, "Link" + t, a, b)
        q.tube(a, b, .62, U.LINK, sides=8, name="link")
        rodend(q, a, .7)
        rodend(q, b, .7)
        U.coilover(v, t, m(COIL_R[0]), m(COIL_R[1]), 1.6, .6, 7, 1.8)
        bypass(v, t, m(BYP_R[0]), m(BYP_R[1]), 1.15)
    p = v.group("Prop", P(*PROP[0]))
    p.tube(P(*PROP[0]), P(*PROP[1]), .72, M.STEEL.but(name="prop", dirt=.9, reflect=None), sides=8, name="prop")
    p.box(P(PROP[0][0] - .5, PROP[0][1] - .85, -.85), P(PROP[0][0] + 1.0, PROP[0][1] + .85, .85), M.DARKMETAL, name="ujoint")


def pose_rear(v, s):
    """Travel d of one wheel (s = 1 left, -1 right) while the other stays: its share of the axle, arms, links and shocks."""
    def f(d):
        roll = -s * math.degrees(math.asin(d / 2 / WH))
        back = math.sqrt(ARM_L ** 2 - (ARM_B[1] - ARM_A[1] + d / 2) ** 2) - (ARM_B[0] - ARM_A[0])       # the axle swings on its arms
        Ra, hub, off = rot(roll, 0, 0), P(RX, WY, 0), np.array([back, d / 2, 0])
        out = {"Axle": dict(off=tuple(off), rot=(roll, 0, 0)), "Prop": dict(rot=(0, 0, arm_angle(*PROP, d / 2)))}
        for t, e in (("RL", 1), ("RR", -1)):
            m = (lambda p: p) if e > 0 else mir
            lift = d * (.5 + .5 * s * e * ARM_H / WH)
            a = arm_angle(ARM_A, ARM_B, lift)
            piv, Rz = P(*ARM_A, ARM_H * e), rot(0, 0, a)
            out["Trail" + t] = dict(rot=(0, 0, a))
            for key, (top, low) in (("shock", COIL_R), ("byp", BYP_R)):
                low1 = piv + Rz @ (m(low) - piv)
                out.update(shock_turn(v, t, m(top), m(low), low1, 1.8) if key == "shock" else bypass_pose(v, t, m(top), m(low), low1))
            i, o = P(*UP_A, UP_HA * e), P(*UP_B, UP_HB * e)
            out["Link" + t] = link_pose(v.find("Link" + t), i, o, i, hub + Ra @ (o - hub) + off)
        return out
    return f


# ---------------------------------------------------------------- frame

A0, A1 = P(-8.0, 24.2, 12.6), P(-.6, 33.0, 10.6)
B1, B0, BB = P(12.0, 33.4, 10.6), P(12.8, 23.4, 12.6), P(12.8, 10.4, 12.6)
HOOP1, HOOP2 = P(25.0, 29.0, 9.6), P(31.0, 30.6, 9.6)            # cross tubes that carry the rear shocks
TAIL_ = P(51.6, 23.0, 9.0)


def frame(b):
    r = .68
    tube = lambda p, q, w=r, m=TUBE, sides=8, sym=True, **kw: b.tube(p, q, w, m, sides=sides, sym=sym, **{**dict(name="cage", ext=.2), **kw})  # noqa: E731
    # cab
    for p, q in ((P(-8.6, 10.2, 12.6), A0), (A0, A1), (A1, B1), (B1, B0), (B0, BB), (P(-8.6, 10.2, 12.6), BB)):
        tube(p, q)
    for q in (A1, B1):
        tube(mir(q), q, .6, sym=False)
    tube(mir(B0), B0, .55, sym=False)
    tube(P(12.3, 30.2, -10.9), P(12.6, 23.8, 11.8), .45, SUB, sides=4, sym=False)
    tube(P(12.3, 30.2, 10.9), P(12.6, 23.8, -11.8), .45, SUB, sides=4, sym=False)
    # stays from the main hoop over the shock hoops to the tail
    tube(B1 + [0, -.3, -.2], HOOP2 + [0, 0, 0])
    tube(HOOP2, TAIL_)
    for q, w in ((HOOP2, .62), (P(24.6, 28.8, 9.9), .62)):
        tube(mir(q), q, w, sym=False)
    tube(P(24.6, 28.8, 9.7), P(21.6, 11.6, 7.4), .5)
    tube(HOOP2, P(28.4, 20.8, 6.4), .5)
    # lower rails: belly, a hump over the axle, the tail
    rail = [P(-31.0, 13.2, 3.4), P(-26.5, 9.0, 4.0), P(-9.0, 9.0, 6.0), P(14.0, 9.6, 6.6), P(24.0, 11.2, 6.4), P(28.4, 20.8, 6.2), P(42.6, 20.8, 6.2), P(49.6, 13.6, 6.6)]
    for p, q in zip(rail[:-1], rail[1:]):
        tube(p, q, .62)
    tube(P(42.6, 20.8, 6.2), TAIL_, .5)
    tube(P(49.6, 13.6, 6.6), TAIL_, .55)
    for x, y, h in ((28.4, 20.8, 6.2), (42.6, 20.8, 6.2), (49.6, 13.6, 6.6)):
        tube(P(x, y, -h), P(x, y, h), .5, sides=4, sym=False)
    # brackets of the arms and links
    for s in (-1, 1):
        for e in (-1.5, 1.5):
            b.box(P(12.6, 8.8, s * ARM_H + e - .22), P(15.6, 11.2, s * ARM_H + e + .22), ARM, name="armbracket")
        b.box(P(20.0, 13.4, s * UP_HA - .9), P(21.4, 15.8, s * UP_HA + .9), ARM, name="linkbracket")
    tube(P(14.0, 9.6, -11.2), P(14.0, 9.6, 11.2), .6, sides=4, sym=False)
    # front: shock towers, bulkhead tubes to the nose
    for x in (FX - 4.4, FX + 4.4):
        tube(P(x, 9.0, 4.2), P(x * .55 + FX * .45, 23.4, 6.4), .5, SUB)
    tube(P(FX - 2.8, 23.4, 6.3), P(FX + 2.4, 23.6, 6.3), .5, SUB)
    tube(P(FX + 2.4, 23.6, 6.3), P(-8.6, 23.0, 11.6), .55, SUB)
    tube(P(FX - 2.8, 23.4, 6.3), P(-31.0, 16.4, 3.8), .5, SUB)
    for x, y, h in ((FX - 2.8, 23.2, 6.3), (FX + 2.4, 23.4, 6.3)):
        b.box(P(x - .3, y - 1.0, h - .6), P(x + .3, y + .8, h + 2.0), SUB, sym=True, name="shocktab")
    # belly pan and the big skid plate
    b.box(P(-9.0, 8.7, -6.4), P(20.0, 9.0, 6.4), SKID, name="skid")
    b.box(P(-8.9, 8.95, -12.4), P(13.0, 9.3, 12.4), DARK, name="floor")
    plate(b, P(-9.0, 8.7, -5.6), P(-26.4, 8.8, -4.4), P(-9.0, 8.7, 5.6), .3, SKID, out=(0, -1, 0), name="skidfront")
    plate(b, P(-26.2, 8.8, -4.6), P(-32.6, 15.2, -4.6), P(-26.2, 8.8, 4.6), .34, SKID.but(name="skidnose", color=(154, 156, 160)), out=(-1, -1, 0), name="skidnose")
    # engine: what shows between the wheels and through the scoop
    b.box(P(-25.0, 9.6, -2.6), P(-10.0, 13.4, 2.6), M.CASTALU, name="crankcase")
    b.beam(P(-24.4, 15.0, 2.9), P(-11.6, 15.0, 2.9), 3.0, 4.4, M.ENGINE, roll=-38, sym=True, name="bank")
    b.beam(P(-24.6, 17.0, 4.3), P(-11.4, 17.0, 4.3), 2.6, 1.3, painted("valvecover"), roll=-38, sym=True, name="valvecover")
    for k in range(4):
        x = -23.0 + 3.2 * k
        b.path([P(x, 14.2, 4.6), P(x + .8, 12.4, 6.4), P(x + 2.4, 10.6, 6.6)], .85, M.EXHAUST, sym=True, name="header")
    b.tube(P(-21.0, 10.4, 6.7), P(-8.0, 10.2, 7.4), .95, M.EXHAUST, sides=8, sym=True, name="collector")
    # side pipes out in front of the rear wheels
    b.path([P(-8.4, 10.2, 7.6), P(8.0, 9.9, 11.0), P(17.6, 10.4, 12.2), P(21.0, 11.2, 14.0)], 1.7, M.EXHAUST, round_=True, sym=True, name="sidepipe")
    b.cyl(P(3.0, 10.0, 10.2), P(16.0, -.3, 3.4) - P(0, 0, 0), 1.45, 9.0, M.ALU.but(name="silencer", pattern=M.brushed(0)), cap=M.DARKMETAL, sides=8, sym=True, name="silencer")
    b.tube(P(20.6, 11.1, 13.8), P(23.4, 11.9, 15.6), 1.15, M.CHROME, sides=8, cap=BORE, sym=True, name="tip")


# ---------------------------------------------------------------- body

def shell(b, rows, name, lip, back=DARK):
    """Fender or bedside: rows of (x, y, inner h, crest h, outer h, lower edge y, h there), a crowned top and a side cut out for the
    wheel; `lip` = the rows between which a black lip runs along the cut."""
    V = [p for x, y, h0, h1, h2, y1, h3 in rows for p in (P(x, y, h0), P(x, y + .35, h1), P(x, y - .7, h2), P(x, y * .45 + y1 * .55, h2 * .4 + h3 * .6 + .25), P(x, y1, h3))]
    K.skin(b, V, K.grid(len(rows), 5), BODY, out=lambda c: (0, 1, .3) if c[1] > np.interp(c[0], [r[0] for r in rows], [r[1] for r in rows]) - .6 else (0, 0, 1),
           back=back, rimmat=TRIM, sym=True, name=name)
    e = [P(r[0], r[5], r[6] + .1) for r in rows[lip[0]:lip[1] + 1]]
    for p, q in zip(e[:-1], e[1:]):
        b.beam(p, q, .7, .55, BLK, name=name + "lip", sym=True, ext=.12)


def nose(b, on):
    V = []
    for x, y, w2, w1, w0, d in ((-8.2, 24.7, 8.3, 5.6, 4.6, 1.0), (-15.5, 24.5, 8.2, 5.4, 4.3, 1.0), (-23.0, 23.5, 7.8, 5.1, 3.9, .8), (-29.4, 20.6, 6.9, 4.6, 3.4, .7), (-32.8, 17.2, 5.8, 4.2, 3.1, .6)):
        V += [P(x, y - d * k, h) for h, k in ((w2, 1), (w1, .5), (w0, 0), (-w0, 0), (-w1, .5), (-w2, 1))]
    K.skin(b, V, K.grid(5, 6), BODY.but(name="hood", asym=True, graphics=hood_gfx), out=(0, 1, 0), back=DARK, rimmat=TRIM, name="hood", density=6, crease=12)
    # scoop over the intake, louvres beside it, hood pins
    K.skin(b, [P(-21.4, 23.3, 2.6), P(-20.8, 25.6, 2.2), P(-13.2, 25.0, 2.7), P(-13.0, 24.5, 3.1), P(-21.4, 23.3, -2.6), P(-20.8, 25.6, -2.2), P(-13.2, 25.0, -2.7), P(-13.0, 24.5, -3.1)],
           [(1, 2, 6, 5), (0, 1, 2, 3), (4, 5, 6, 7)], PLAIN.but(name="scoop"), out=lambda c: (0, 1, np.sign(c[2] - 8) * (abs(c[2] - 8) > 1)), back=DARK, name="scoop")
    b.box(P(-21.2, 23.2, -2.3), P(-20.9, 25.3, 2.3), MESH, name="scoopmesh")
    for x in (-28.6, -10.4):
        b.cyl(P(x, float(np.interp(x, [-29.4, -8.2], [20.2, 24.4])) + .1, 6.0), "y", .5, .5, M.CHROME, sides=8, sym=True, name="hoodpin")
    shell(b, [(-8.4, 24.3, 8.2, 12.4, 15.0, 10.6, 14.4), (-11.4, 25.0, 8.2, 12.8, 16.2, 12.4, 15.4), (-14.2, 25.6, 8.1, 13.0, 17.0, 19.6, 17.3), (-21.0, 25.9, 7.8, 13.0, 17.4, 22.0, 17.8),
              (-27.4, 22.7, 7.1, 12.2, 16.6, 19.0, 17.0), (-30.8, 19.3, 6.3, 10.6, 14.8, 14.6, 15.2)], "fender", (0, 5))
    # inner walls close the gap between hood and fender
    V = [p for x, y, h in ((-8.4, 24.3, 8.2), (-14.2, 25.6, 8.1), (-21.0, 25.9, 7.8), (-27.4, 22.7, 7.1), (-30.8, 19.3, 6.3)) for p in (P(x, y - .1, h + .05), P(x, y - 3.4, h + .05))]
    K.skin(b, V, K.grid(5, 2), painted("wall", pattern=lambda c: np.full(len(c.P), .82), dirt=.5), out=(0, 0, -1), back=DARK, rim=False, sym=True, name="wall")
    b.box(P(-9.4, 9.2, -8.2), P(-9.0, 24.2, 8.2), DARK, name="firewall")
    plate(b, P(-9.6, 23.8, 8.0), P(-9.4, 9.6, 8.0), P(-9.6, 23.8, 14.6), .4, BLK, out=(-1, 0, 0), under=DARK, sym=True, name="splash")
    # face: mesh grille framed in paint, slanted light blades running into the fenders
    b.box(P(-32.6, 13.4, -4.8), P(-32.2, 16.7, 4.8), MESH, name="grille", density=5)
    b.box(P(-31.9, 13.2, -4.6), P(-31.2, 16.8, 4.6), CORE, name="oilcooler")
    b.box(P(-32.9, 14.85, -4.9), P(-32.4, 15.3, 4.9), PLAIN, name="grillebar")
    face = [P(-33.0, 17.0, 4.6), P(-30.9, 19.5, 14.4), P(-30.9, 14.8, 14.8), P(-32.6, 12.9, 4.8)]
    K.skin(b, face, [(0, 1, 2, 3)], PLAIN.but(name="cheek", density=5), out=(-1, 0, 0), back=DARK, sym=True, name="cheek", rimmat=TRIM)
    li, lo = P(-33.35, 16.3, 5.6), P(-31.35, 18.35, 13.8)
    dn = np.array([.05, -1, .1])
    plate(b, li + [.05, .35, -.3], lo + [.05, .35, .3], li + dn * 2.2, .8, BLK, out=(-1, 0, 0), sym=True, name="lampsocket")
    for grp, m, e, th in ((b, M.LAMP.but(name="ledlens", pattern=_leds(6)), -.08, .3), (on, M.LAMP_ON.but(name="ledon", pattern=M.lit(_leds(6))), -.18, .09)):
        q = np.array([e, 0, 0])
        plate(grp, li + q, lo + q, li + q + dn * 1.3, th, m, out=(-1, 0, 0), under=None, sym=True, name="lens", density=6)
    # bumper: a hoop of tube with a long light bar in it
    for p, q in ((P(-34.6, 15.2, -5.4), P(-34.6, 15.2, 5.4)), (P(-34.2, 11.0, -4.6), P(-34.2, 11.0, 4.6))):
        b.tube(p, q, .62, TUBE, sides=8, name="bumper", ext=.15)
    for p, q in ((P(-34.6, 15.2, 5.4), P(-32.6, 14.4, 9.6)), (P(-34.6, 15.2, 5.4), P(-34.2, 11.0, 4.6)), (P(-34.2, 11.0, 4.6), P(-28.6, 9.4, 4.2)), (P(-32.6, 14.4, 9.6), P(-28.4, 12.6, 6.0))):
        b.tube(p, q, .55, TUBE, sides=8, sym=True, name="bumper", ext=.15)
    b.box(P(-35.0, 11.9, -4.3), P(-34.0, 14.2, 4.3), M.BLACKMETAL.but(name="barfins", pattern=lambda c: np.where((c.P[:, 2] / .8) % 1 < .4, .6, 1.1)), name="barhousing")
    for grp, m, x, w in ((b, M.LAMP.but(name="barlens", pattern=_leds(12, 2)), -35.2, .25), (on, M.LAMP_ON.but(name="baron", pattern=M.lit(_leds(12, 2))), -35.31, .1)):
        grp.box(P(x, 12.2, -4.0), P(x + w, 13.9, 4.0), m, name="barlens", density=6)
    b.beam(P(-34.9, 10.6, 2.6), P(-35.8, 10.0, 2.6), .4, .9, REDCAN, sym=True, name="towhook")


def door(b):
    """Tall sides of the cab: rolled shoulder, a flat centre with the number, the sill tucked in; a net in the rear of the window."""
    o = (0, 0, 1)
    X = (-8.3, -3.0, 4.5, 12.6)
    V = [P(x, y, 13.7) for x, y in zip(X, (24.2, 23.5, 23.3, 24.0))] + [P(x, y, 15.0) for x, y in zip(X, (21.7, 21.3, 21.2, 21.6))] + [P(x, 13.2, 14.9) for x in X] + [P(x, 10.4, 14.0) for x in X]
    K.skin(b, V, K.grid(4, 4), BODY.but(name="door", asym=True, graphics=door_gfx), out=o, back=DARK, rimmat=TRIM, sym=True, name="door", flat=False)
    b.tube(P(-8.2, 24.3, 13.5), P(12.5, 24.1, 13.5), .4, BLK, sides=4, sym=True, name="doorpad")
    b.box(P(-8.0, 9.4, 11.8), P(12.6, 10.6, 14.1), GREY, sym=True, name="sill")
    b.box(P(9.0, 21.9, 14.4), P(11.0, 22.6, 15.2), BLK, sym=True, name="latch")
    for y in (14.6, 20.0):
        b.box(P(-8.6, y - .45, 14.6), P(-7.4, y + .45, 15.3), M.DARKMETAL, sym=True, name="hinge")
    plate(b, P(4.6, 24.6, 12.9), P(12.2, 24.4, 12.9), P(5.8, 32.6, 11.3), .1, NET, out=o, under=NET, sym=True, name="net", density=5)
    for p, q in ((P(4.7, 24.6, 13.0), P(6.0, 32.6, 11.3)), (P(8.4, 24.5, 13.0), P(9.0, 32.8, 11.3))):
        b.beam(p, q, .2, .7, pop("nettape", dirt=.2), up=(1, 0, 0), sym=True, name="nettape")


def roof(b, on):
    def octagon(x0, x1, w, cx, cw, y0, y1):
        q = [(x0, w - cw), (x0 + cx, w), (x1 - cx, w), (x1, w - cw)]
        Y = lambda x: y0 + (y1 - y0) * (x - x0) / (x1 - x0)  # noqa: E731
        return [P(x, Y(x), h) for x, h in q] + [P(x, Y(x), -h) for x, h in reversed(q)]
    V = octagon(-3.4, 14.8, 12.2, 2.6, 2.8, 33.7, 34.3) + octagon(-.2, 12.6, 9.7, 1.8, 2.0, 34.8, 35.3)
    m = M.PAINT.but(name="roof", graphics=roof_gfx, asym=True, density=5, wear=0)
    K.skin(b, V, [tuple(range(8, 16))] + [(k, (k + 1) % 8, (k + 1) % 8 + 8, k + 8) for k in range(8)], m, out=(0, 1, 0), th=.3, ew=.36,
           back=GREY.but(name="roofliner"), rimmat=TRIM, name="roof")
    # air scoop for the crew at the back of the roof
    b.box(P(7.4, 34.9, -2.2), P(11.8, 36.6, 2.2), PLAIN.but(name="airscoop"), name="airscoop", face_mats={"west": MESH})
    # five round lamps on a tube along the front edge
    b.tube(P(-3.6, 34.3, -10.6), P(-3.6, 34.3, 10.6), .42, TUBE, sides=8, name="lampbar")
    b.tube(P(-3.6, 34.3, 10.6), P(-.4, 33.4, 11.0), .42, TUBE, sides=8, sym=True, name="lampbar", ext=.1)
    shellm = M.BLACKMETAL.but(name="lampshell")

    def glass(c, on_=False):
        r = np.hypot(c.P[:, 1] - 36.4, c.P[:, 2] - c.part.c[2]) / 1.75
        o = np.full((len(r), 3), np.nan)
        cell = ((c.P[:, 2] / .6) % 1 < .14) | ((c.P[:, 1] / .6) % 1 < .14)
        o[(r < .34)] = (120, 122, 126) if not on_ else (255, 255, 250)
        return (np.where(cell, .86, 1.04) - .22 * M.smooth(r, .7, 1.0)) if not on_ else np.where(cell, .97, 1.0) - .05 * r, o
    for h in (-9.0, -4.5, 0, 4.5, 9.0):
        b.box(P(-4.1, 34.3, h - .4), P(-3.1, 35.2, h + .4), M.DARKMETAL, name="lampfoot")
        b.cyl(P(-3.3, 36.4, h), "x", 1.95, 1.5, shellm, sides=12, name="lampshell")
        b.cyl(P(-2.3, 36.4, h), "x", 1.3, .8, shellm, sides=8, name="lampback")
        b.cyl(P(-4.1, 36.4, h), "x", 1.72, .3, M.LAMP.but(name="roundlens", pattern=glass), sides=12, name="roundlens")
        on.cyl(P(-4.24, 36.4, h), "x", 1.72, .1, M.LAMP_ON.but(name="roundon", pattern=lambda c: glass(c, True)), sides=12, name="roundlens")
    # windscreen, its frame, wing mirrors, whips
    plate(b, P(-7.9, 24.6, -12.2), P(-1.1, 32.7, -10.7), P(-7.9, 24.6, 12.2), .12, GLASS, out=(-1, 1, 0), under=GLASS, name="windscreen", density=4)
    b.beam(P(-8.1, 24.7, -11.9), P(-8.1, 24.7, 11.9), .7, .6, BLK, name="cowltrim")
    plate(b, P(-3.1, 31.6, -10.2), P(-1.3, 33.4, -10.2), P(-3.1, 31.6, 10.2), .15, painted("visor", "accent"), out=(-1, 1, 0), name="visor")
    b.beam(P(-6.2, 26.2, 12.6), P(-6.0, 26.8, 14.6), .4, .4, BLK, sym=True, name="mirrorarm")
    b.box(P(-6.9, 25.8, 14.4), P(-6.0, 28.2, 16.6), BLK, rot_=(0, 12, 0), sym=True, name="mirror")
    b.box(P(-6.05, 26.0, 14.6), P(-5.85, 28.0, 16.4), M.MIRROR, rot_=(0, 12, 0), pivot=P(-6.4, 27.0, 15.5), sym=True, name="mirrorglass")
    for h, y in ((10.2, 45.0), (-10.2, 42.0)):
        b.cyl(P(13.2, 34.2, h), "y", .45, 1.2, M.DARKMETAL, sides=8, name="whipfoot")
        b.beam(P(13.2, 34.4, h), P(15.0, y, h), .2, .2, BLK, up=(1, 0, 0), name="whip")
    b.box(P(14.9, 42.6, 10.1), P(18.2, 44.9, 10.3), pop("flag", dirt=.2), rot_=(0, 0, -8), name="flag")


def bedsides(b, on, brake):
    shell(b, [(12.7, 24.2, 10.4, 13.0, 14.9, 10.6, 14.2), (19.4, 24.8, 10.6, 13.3, 16.2, 11.4, 15.6), (25.4, 25.5, 10.8, 13.6, 17.0, 15.6, 17.2), (29.6, 26.1, 10.8, 13.8, 17.5, 21.6, 17.9),
              (36.0, 26.6, 10.8, 13.8, 17.6, 23.2, 18.1), (42.4, 26.8, 10.8, 13.8, 17.6, 21.6, 17.9), (47.0, 26.6, 10.5, 13.4, 17.2, 16.6, 17.2), (53.2, 25.9, 10.0, 12.8, 16.2, 15.4, 16.2)], "bedside", (1, 7))
    # tail: end panel with the lamps, a tube bumper, light strip between the bedsides
    b.box(P(52.9, 15.6, 9.9), P(53.4, 25.7, 16.0), PLAIN.but(name="endpanel"), sym=True, name="endpanel")
    b.box(P(53.3, 18.4, 11.0), P(53.75, 24.8, 14.9), BLK, sym=True, name="lampbox")
    for grp, m, e in ((b, U.TAIL, 0), (on, M.TAIL_ON, .1)):
        grp.box(P(53.7 + e, 18.8, 13.5), P(53.9 + e, 24.4, 14.5), m, sym=True, name="tail")
        grp.box(P(53.7 + e, 23.4, 11.4), P(53.88 + e, 24.4, 13.5), m, sym=True, name="tail")
    b.box(P(53.7, 20.4, 11.4), P(53.9, 22.8, 13.1), U.TAIL, sym=True, name="brakelens")
    brake.box(P(53.92, 20.4, 11.4), P(54.04, 22.8, 13.1), M.BRAKE_ON, sym=True, name="brakeon")
    b.box(P(53.7, 18.8, 11.4), P(53.88, 19.9, 13.1), M.INDICATOR, sym=True, name="indicator")
    b.tube(TAIL_ + [0, 0, -18.0], TAIL_, .6, TUBE, sides=8, name="tailbar")
    b.box(P(51.9, 23.5, -4.6), P(52.7, 24.7, 4.6), BLK, name="stripbox")
    b.box(P(52.65, 23.7, -4.3), P(52.85, 24.5, 4.3), U.TAIL, name="third")
    brake.box(P(52.87, 23.7, -4.3), P(52.97, 24.5, 4.3), M.BRAKE_ON.but(name="b3", pattern=_leds(12)), name="thirdon")
    for p, q in ((P(49.6, 13.6, 6.6), P(54.4, 14.6, 6.8)), (P(54.4, 14.6, 6.8), P(52.8, 17.4, 11.8)), (P(54.4, 14.6, 6.8), TAIL_)):
        b.tube(p, q, .55, TUBE, sides=8, sym=True, name="rbumper", ext=.15)
    b.tube(P(54.4, 14.6, -6.8), P(54.4, 14.6, 6.8), .62, TUBE, sides=8, name="rbumper", ext=.15)
    b.beam(P(54.6, 14.4, 2.4), P(55.6, 13.9, 2.4), .4, .9, REDCAN, name="towhook")
    # number plate the way racers carry it
    b.box(P(53.6, 16.4, -4.2), P(53.9, 21.6, 4.2), M.PAINT.but(name="tailplate", wear=0, density=5, asym=True, graphics=tail_gfx), name="tailplate", face_mats={"west": BLK})
    for h in (-3.6, 3.6):
        b.beam(P(53.7, 16.6, h), P(54.3, 14.8, h), .35, .35, M.DARKMETAL, name="platestay")
        b.beam(P(53.6, 21.2, h), P(51.8, 22.8, h), .35, .35, M.DARKMETAL, name="platestay")
    # mud flaps behind the front and in front of the rear wheels' lee side
    b.box(P(48.0, 9.0, 11.6), P(48.3, 16.8, 16.8), M.RUBBER.but(name="flap", dirt=.9), rot_=(0, 0, 6), sym=True, name="rmudflap")


def tail_gfx(c):
    y, h = c.P[:, 1], np.abs(c.P[:, 2] - 8)
    g = np.full(len(y), 5)
    g[(h > 3.85) | (y > 21.25) | (y < 16.75)] = 6
    p = .8
    g[M.stamp(NUM, (0, 19.0 + NUM.shape[0] * p / 2, 8 + NUM.shape[1] * p / 2), (0, 0, -1), (0, -1, 0), p)(c)] = 6
    return g


def bed(b, w):
    """Between the bedsides: fuel cell, the crew's parts box on top of it, the radiator with its fans, two spares on a rack."""
    b.box(P(15.2, 11.0, -5.6), P(23.0, 18.4, 5.6), CHEQ, name="fuelcell")
    for h in (-3.8, 3.8):
        b.box(P(15.05, 10.9, h - .5), P(23.15, 18.55, h + .5), BLK, name="cellstrap")
    b.cyl(P(21.6, 18.7, 0), "y", 1.0, .8, REDCAN, cap=M.DARKMETAL, sides=8, name="fillercap")
    b.path([P(22.0, 17.6, -4.4), P(24.0, 15.0, -4.8), P(23.0, 11.0, -5.8)], .5, M.RUBBER, name="hose")
    # radiator behind the cab, leaning back
    b.box(P(13.9, 21.2, -9.0), P(15.6, 30.8, 9.0), CORE, rot_=(0, 0, -6), name="radiator")
    b.box(P(13.6, 30.4, -9.3), P(16.0, 31.6, 9.3), M.ALU, rot_=(0, 0, -6), pivot=P(14.75, 26.0, 0), name="radtank")
    b.box(P(13.6, 20.4, -9.3), P(16.0, 21.4, 9.3), M.ALU, rot_=(0, 0, -6), pivot=P(14.75, 26.0, 0), name="radtank")
    fan = BLK.but(name="fan", pattern=lambda c: _fan(c))
    n = rot(0, 0, -6) @ np.array([1.0, 0, 0])
    for h in (-4.4, 4.4):
        b.cyl(P(14.75, 26.0, h) + n * 1.25, n, 4.0, .8, BLK, cap=fan, sides=12, name="fan")
    b.path([P(14.6, 30.8, 7.6), P(16.0, 31.0, 9.8), P(14.4, 24.0, 10.4), P(13.6, 12.0, 8.2)], .9, M.RUBBER, name="hose")
    # parts box: the only storage
    x0, x1, h, y0, ys, y1 = 17.6, 23.4, 6.6, 19.2, 23.0, 24.7
    shellm = BLK.but(name="locker", color=(58, 60, 66), pattern=lambda c: np.where((np.abs(c.n[1]) < .5) & ((c.P[:, 2] / 1.7) % 1 < .16), .68, 1.0))
    b.box(P(x0, y0, -h), P(x1, ys, h), shellm, name="locker")
    b.box(P(x0 - .1, ys - .28, -h - .12), P(x1 + .1, ys + .06, h + .12), BLK, name="lockerseam")

    def lid(c):
        g = np.zeros(len(c.P), int)
        e = np.abs(c.P[:, 2] - 8)
        g[(e > 5.0) & (e < 5.7)] = 2
        if c.n[1] > .9:
            g[(e < 4.6) & (c.P[:, 0] > x0 + 1.0) & (c.P[:, 0] < x1 - 1.0)] = 6
            m = M.text_mask("SPARES")
            g[M.stamp(m, (x0 + 1.9, 0, 8 + m.shape[1] * .18), (0, 0, -1), (1, 0, 0), .36)(c)] = 5
        return g
    m = M.PAINT.but(name="lockerlid", dirt=.4, wear=.03, density=2 / .36, asym=True, graphics=lid)
    b.box(P(x0 - .08, ys, -h - .1), P(x1 + .14, y1 - .35, h + .1), m, name="lockerlid")
    b.box(P(x0 + .22, y1 - .4, -h + .2), P(x1 - .16, y1, h - .2), m, name="lockerlid")
    for s in (-1, 1):
        b.box(P(x1 - .05, ys - .4, s * 3.8 - .7), P(x1 + .22, ys + 1.0, s * 3.8 + .7), M.DARKMETAL, name="latchplate")
        b.box(P(x1 + .1, ys - .32, s * 3.8 - .42), P(x1 + .46, ys + .75, s * 3.8 + .42), M.CHROME, name="latch")
    # two spares, one on the other, lying on the rails with their tails low; copies of the road wheel
    al = math.radians(-24)
    u, n = np.array([math.cos(al), math.sin(al), 0]), np.array([-math.sin(al), math.cos(al), 0])
    Rq = np.stack([np.array([0, 0, 1.0]), u, n], 1)
    if np.linalg.det(Rq) < 0:
        Rq = np.stack([np.array([0, 0, -1.0]), u, n], 1)
    c0 = P(44.8, 22.9)
    for k in range(2):
        cen = c0 + n * 5.3 * k
        for p in w.parts:
            if p.mat.name != "disc":
                q = p.copy(p.name + f"Spare{k}")
                q.c, q.R = cen + Rq @ (p.c - w.pivot), Rq @ p.R
                b.parts.append(q)

    def at(a, o, h=0.0):
        return c0 + u * a + n * o + np.array([0, 0, h])
    b.cyl(at(0, 3.0), n, .5, 13.0, M.STEEL, sides=8, name="sparepost")
    b.cyl(at(0, 8.7), n, 1.0, .7, pop("wingnut", dirt=.2), sides=8, name="wingnut")
    for s in (-1, 1):
        h = s * 5.2
        r = math.sqrt(WR ** 2 - h ** 2) + .1
        b.path([at(-r - .1, -3.2, h), at(-r, 7.0, h), at(-r * .8, 8.05, h), at(r * .8, 8.05, h), at(r, 7.0, h), at(r + .1, -2.6, h)], 1.1, BELT, h=.16, name="strap", skip=("east", "west", "down"))
        b.beam(at(-1.0, 8.2, h), at(1.0, 8.2, h), 1.4, .36, M.STEEL, up=tuple(n), name="ratchet")
    for x in (-6.4, 6.4):
        b.beam(at(x, -2.85, -6.6), at(x, -2.85, 6.6), .7, .5, M.DARKMETAL, up=tuple(n), name="sparerack")
    # extinguisher and a jack strapped to the right rail
    b.cyl(P(20.0, 20.6, -8.6), "x", 1.0, 5.0, REDCAN, cap=M.DARKMETAL, sides=8, name="extinguisher")


def _fan(c):
    q = c.P - c.part.c
    q = q @ c.part.R
    r, a = np.hypot(q[:, 1], q[:, 2]), np.arctan2(q[:, 2], q[:, 1]) / (2 * math.pi)
    blade = ((a * 7 + r * .10) % 1) < .55
    return np.where(r > 3.6, 1.2, np.where(r < 1.0, 1.35, np.where(blade, 1.15, .4)))


# ---------------------------------------------------------------- cockpit

def _gauge(c):
    """Race dash: shift lights over a big rev bar, gear and speed blocks."""
    s, t = c.st[:, 0] / c.size[0], c.st[:, 1] / c.size[1]
    o = np.tile(np.array([14.0, 18, 24]), (len(s), 1))
    led = (t > .06) & (t < .16) & ((s * 10) % 1 < .6) & (s > .05) & (s < .95)
    o[led] = np.where(s[led, None] > .8, (240, 50, 40), np.where(s[led, None] > .5, (240, 190, 40), (70, 220, 90)))
    bar = (t > .24) & (t < .42) & (s > .06) & (s < .06 + .62)
    o[bar] = (80, 210, 240)
    for a, b, y0, y1, col in ((.42, .58, .52, .9, (250, 250, 240)), (.08, .34, .54, .68, (200, 214, 224)), (.08, .26, .76, .9, (240, 170, 50)), (.66, .92, .54, .68, (200, 214, 224)), (.66, .84, .76, .9, (90, 220, 120))):
        o[(t > y0) & (t < y1) & (s > a) & (s < b)] = col
    return o


def cockpit(b, v):
    lcd = dict(grain=0, mottle=0, edge=0, dirt=0)
    d = DRIVER
    # dash: a flat carbon board on tubes, the driver's display behind the wheel, two navigation screens for the co-driver
    b.box(Q(-3.0, 16.6, -12.4), Q(1.0, 18.8, 12.4), DARK, name="dashdeck")
    plate(b, Q(1.4, 19.1, -12.2), Q(.4, 13.4, -12.2), Q(1.4, 19.1, 12.2), .5, CARBON, out=(1, 0, 0), name="dashface")
    plate(b, Q(-3.0, 19.0, -12.4), Q(1.5, 19.3, -12.4), Q(-3.0, 19.0, 12.4), .35, VINYL, name="dashtop")
    b.tube(Q(.6, 13.2, -12.4), Q(.6, 13.2, 12.4), .5, TUBE, sides=8, name="dashtube")
    b.box(Q(.6, 17.6, d - 2.8), Q(2.4, 20.6, d + 2.8), BLK, rot_=(0, 0, -8), name="binnacle")
    b.box(Q(2.3, 17.9, d - 2.4), Q(2.56, 20.3, d + 2.4), M.Mat("gauge", (20, 24, 30), pattern=_gauge, ao=.2, glow=120, **lcd), rot_=(0, 0, -8), pivot=Q(1.5, 19.1, d), name="gauge", density=8)
    for h, w, m in ((-3.0, 2.0, U._map), (-8.6, 2.4, U._map)):
        b.box(Q(.9, 15.2, h - w), Q(2.0, 18.7, h + w), BLK, rot_=(0, 0, -10), name="screenbox")
        b.box(Q(1.92, 15.5, h - w + .3), Q(2.16, 18.4, h + w - .3), M.Mat("screen", (20, 30, 30), pattern=m, ao=.2, glow=110, **lcd), rot_=(0, 0, -10), pivot=Q(1.45, 16.95, h), name="screen", density=8)
    for k, col in enumerate([(206, 60, 40), (220, 170, 40), (90, 200, 90), (200, 204, 208), (200, 204, 208), (70, 150, 220)]):
        h = .4 + k * .62
        b.box(Q(.7, 14.6, h), Q(1.35, 15.7, h + .42), M.STEEL if k else REDCAN, name="switch")
        b.box(Q(.9, 16.0, h), Q(1.4, 16.4, h + .42), M.Mat(f"led{k}", col, ao=0, glow=90, **lcd), name="switchled")
    hx, hy = U.HAND
    b.tube(Q(hx - .1, hy, -d - 3.0), Q(hx - .1, hy, -d + 3.0), .42, M.GRIP, sides=8, name="grabbar")
    for e in (-1, 1):
        b.tube(Q(hx - .1, hy, -d + e * 3.0), Q(1.0, hy - 1.6, -d + e * 2.4), .36, TUBE, sides=4, name="grabstem", ext=.15)
    # steering wheel: spins about its column (local z)
    q = v.group("SteeringWheel", Q(hx - .35, hy + .05, d), rest=(-90, 68, 0))
    ax, c = q.R @ np.array([0, 0, 1.0]), q.pivot
    q.ring(c, ax, 2.75, .56, .6, M.GRIP.but(name="wheelrim", pattern=None, color=(40, 38, 38)), sides=12, name="rim")
    up, side = np.array([-ax[1], ax[0], 0]), np.array([0, 0, 1.0])
    for k in (-side, side, -up):
        q.beam(c + k * .5 - ax * .12, c + k * 2.38, .8, .24, M.BLACKMETAL, up=ax, name="spoke")
    q.cyl(c - ax * .05, ax, 1.05, .5, BLK, sides=12, name="boss")
    for k, (a, w) in enumerate(((-.5, pop("horn", dirt=0)), (.5, painted("radio", "secondary", dirt=0)))):
        q.cyl(c + ax * .25 + side * a, ax, .32, .2, w, sides=8, name="button")
    q.beam(c + up * 2.2, c + up * 2.8, .55, .66, painted("mark", "secondary", dirt=0), up=ax, name="mark")
    b.tube(c - ax * .2, c - ax * 3.0, .42, M.DARKMETAL, sides=8, name="column")
    b.cyl(c - ax * .75, ax, .8, .5, pop("quickrelease", dirt=0), sides=8, name="quickrelease")
    for h, w in ((d - 1.6, 1.3), (d + 1.5, 1.0)):
        b.beam(Q(-1.6, 12.0, h), Q(1.2, 8.0, h), .35, .35, M.DARKMETAL, name="pedalarm")
        b.beam(Q(.8, 8.7, h), Q(1.7, 6.9, h), w, .3, M.ALU, up=(1, .6, 0), name="pedal")
    # tunnel with the selector, radio stack behind it, padded door bars
    b.box(Q(-2.6, 5.7, -1.9), Q(18.0, 10.4, 1.9), BLK, name="tunnel")
    b.beam(Q(1.2, 10.7, 0), Q(8.8, 10.7, 0), 2.6, .6, CARBON, name="gate")
    b.beam(Q(5.0, 10.8, .4), Q(4.0, 14.6, .4), .4, .4, M.CHROME, up=(1, 0, 0), name="shifter")
    b.cyl(Q(3.95, 14.9, .4), "y", .62, 1.0, pop("knob", dirt=0), sides=8, name="knob")
    b.box(Q(10.2, 10.3, -1.6), Q(14.6, 13.2, 1.6), M.DARKMETAL, name="radio")
    for h in (-.8, .8):
        b.box(Q(10.05, 11.0, h - .55), Q(10.25, 12.6, h + .55), M.Mat("radiolcd", (230, 150, 50), ao=0, glow=70, **lcd), name="radiolcd")
    b.tube(Q(-2.0, 13.6, 12.6), Q(17.8, 13.0, 12.6), .75, VINYL, sides=8, sym=True, name="doorbar")
    # back wall
    b.box(P(12.9, 9.4, -12.0), P(13.4, 23.4, 12.0), DARK.but(name="backwall", pattern=M.louvres(1.5)), name="backwall")


def seats(b):
    """The sport UTV's bucket seats, moved to this cab, with a head surround."""
    g = Group("Seats", (0, 0, 0))
    for s in (1, -1):
        U.seat(g, s)
        for e in (-1, 1):
            g.beam(P(16.4, 26.0, s * DRIVER + e * 2.5), P(18.8, 26.4, s * DRIVER + e * 2.5), 1.0, 3.6, VINYL, name="headwing")
    for p in g.parts:
        p.c = p.c + np.array([SX, SY, 0])
    b.parts += g.parts


def build():
    v = Vehicle("trophytruck")
    b = v.group("Body", (8, 0, 8))
    on = b.group("LightsOn", P(8, 18, 0))
    brake = b.group("BrakeOn", P(53, 21, 0))
    frame(b)
    nose(b, on)
    door(b)
    roof(b, on)
    bedsides(b, on, brake)
    cockpit(b, v)
    seats(b)

    fp = front_corner(v)
    for r in [g for g in v.roots if g.name.endswith("FL")]:
        v.mirror(r, lambda n: n.replace("FL", "FR"))
    rear_axle(v)
    bed(b, v.find("WheelRL"))
    for s in ("FL", "FR"):
        v.susp("susp" + s.lower(), TRAVEL_F, pose_front(v, s, fp))
    v.susp("susprl", TRAVEL_R, pose_rear(v, 1))
    v.susp("susprr", TRAVEL_R, pose_rear(v, -1))
    steer_anim(v, fp)
    v.spin("wheelspinfront", ["WheelFL", "WheelFR"])
    v.spin("wheelspinrear", ["WheelRL", "WheelRR"])
    v.toggle("lights", "LightsOn")
    v.toggle("brake", "BrakeOn")
    return v, dict(colors=COLORS, width=1024, density=3.8, dirt=.5, dirt_height=15.0, isolate=("WheelFL", "WheelFR", "WheelRL", "WheelRR"))
