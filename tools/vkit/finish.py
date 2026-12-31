"""The two weathered finishes: `rusty` and `patchwork`. They are chosen like a paint colour, but change more than the paint.

rusty       faded, chalky paint with rust along edges, seams, in the lower parts and running down from there, bare metal where
            boots and hands rub; dull lamps, chrome and rubber. Own sheets: <name>-paint-rusty.png, <name>-base-rusty.png.
patchwork   panels from several donor machines (by the names of the parts), cut and welded, and real extra parts riveted, nailed and
            taped on: sheet metal, planks, tread plate, a door number, odd rims, a taped lamp. Own sheets: <name>-paint-patchwork.png
            and <name>-patch.png (the extra parts); everything else borrows <name>-base-rusty.png.
The extra parts sit in groups called Patchwork<group>, which the entity and item types hide for every other finish (ignoreElements).
Nothing here touches the six colours: their sheets and parts come out the same with and without the finishes.
"""
import math
import re
import zlib

import numpy as np
from numba import njit

from . import mats as M
from .shape import Group, Part, frame_along, rot, v3

RUST = np.array([(50, 30, 24), (82, 46, 31), (116, 64, 37), (147, 82, 43), (178, 110, 62)], float)
BARE = np.array([150, 144, 135.0])

CREAM, OFFWHITE, SOOT = (204, 191, 158), (196, 192, 178), (58, 56, 54)


def _p(primary, secondary=CREAM, accent=SOOT, dark=None):
    return dict(primary=primary, secondary=secondary, accent=accent, dark=dark or tuple(int(c * .55) for c in primary))


# faded paint of the rusty finish; machines that work together match
FARM = _p((84, 118, 148), CREAM)
RUSTY = {
    "dirtbike": _p((126, 146, 84), OFFWHITE), "enduro": _p((190, 156, 82), (70, 92, 104)), "atv": _p((112, 116, 78), (196, 186, 150)),
    "clunker": _p((132, 154, 134), CREAM), "golfcart": _p((122, 166, 158), CREAM), "utv": _p((198, 190, 168), SOOT, (150, 66, 46)),
    "farmutv": _p((92, 118, 80), (206, 178, 92)), "pickup": _p((118, 148, 164), CREAM), "trophytruck": _p((196, 186, 160), (164, 74, 48), (74, 98, 112)), "buggy": _p((204, 168, 84), (150, 66, 46)),
    "snowmobile": _p((112, 134, 168), (206, 198, 172)), "bulldozer": _p((198, 154, 62), SOOT, OFFWHITE), "tractor": FARM, "plough": FARM,
    "seeder": FARM, "harvester": FARM, "spreader": FARM, "sprayer": FARM, "mower": FARM, "trailer": _p((118, 148, 164), CREAM),
    "cargotrailer": _p((150, 146, 112), (88, 98, 84)), "sleepertrailer": _p((136, 164, 146), CREAM), "traveltrailer": _p((112, 158, 156), CREAM),
    "tooltrailer": _p((122, 166, 158), CREAM),
    "motorboat": _p((104, 142, 124), CREAM, (150, 66, 46)), "boattrailer": _p((104, 142, 124), CREAM, (150, 66, 46)),
    "livestocktrailer": _p((164, 88, 66), CREAM),
    "jetski": _p((92, 142, 146), (208, 196, 164), (168, 84, 60)), "jetskitrailer": _p((172, 96, 66), CREAM),
}
# where the panels of the patchwork finish come from
DONORS = {
    "cream": _p((202, 188, 150), (150, 62, 46)), "teal": _p((78, 132, 130), CREAM), "mustard": _p((198, 150, 56), SOOT, OFFWHITE),
    "grey": _p((134, 133, 126), (112, 111, 106), (150, 149, 141)), "oxide": _p((126, 64, 48), (110, 56, 43), (140, 76, 58)), "olive": _p((104, 109, 72), OFFWHITE),
    "sky": _p((120, 154, 174), OFFWHITE), "brick": _p((164, 66, 48), CREAM), "navy": _p((56, 74, 108), (200, 156, 66), OFFWHITE), "mint": _p((146, 176, 150), CREAM),
    "orange": _p((200, 108, 48), SOOT, OFFWHITE), "black": _p((66, 64, 62), (150, 148, 142), (160, 70, 50)),
}
# main donor and the others, in the order the panels take them
PATCHWORK = {
    "dirtbike": "sky brick grey mustard", "enduro": "teal cream oxide orange", "atv": "brick grey mustard olive", "clunker": "mustard sky oxide cream",
    "golfcart": "cream brick sky grey", "utv": "olive orange grey cream", "farmutv": "mustard olive oxide sky", "pickup": "teal cream oxide mustard",
    "trophytruck": "orange sky cream oxide", "buggy": "sky orange grey cream", "snowmobile": "mint brick grey navy", "bulldozer": "mustard oxide grey sky", "tractor": "sky brick grey mustard",
    "plough": "sky brick grey", "seeder": "mustard sky oxide grey", "harvester": "brick sky mustard grey", "spreader": "grey sky brick mustard",
    "sprayer": "cream sky oxide grey", "mower": "olive brick grey sky", "trailer": "oxide teal mustard grey", "cargotrailer": "olive cream oxide sky",
    "sleepertrailer": "cream teal brick grey", "traveltrailer": "brick mustard sky", "tooltrailer": "navy cream grey orange",
    "motorboat": "teal cream oxide mustard", "boattrailer": "brick sky mustard grey",
    "livestocktrailer": "sky oxide cream olive",
    "jetski": "orange teal cream grey", "jetskitrailer": "grey sky mustard oxide",
}
NUMBER = {"dirtbike": "7", "enduro": "31", "atv": "4", "clunker": "13", "golfcart": "9", "utv": "66", "farmutv": "2", "pickup": "13", "trophytruck": "88", "buggy": "53",
          "snowmobile": "8", "bulldozer": "1", "tractor": "5",
          "livestocktrailer": "42", "jetski": "21", "motorboat": "23"}

# ---------------------------------------------------------------- what the parts outside the paint are made of

KEEP = (r"^(hay|sack|grain|seed$|fertil|cactus|leaf|bloom|mattress|drape|carpet|bottle|book|pages|maple|trimin|creampanel|runner|gasket|linen|crock|pot$|radio|fringe|"
        r"blanket|ash$|oak|plaid|plywood|bedroll|duffel|hemp|jute|feed|map|flask|cup|card|ball$|argyle|hamper|root|loaves|cork|ammo|soil|phone|pencil|fly$|can$|whitew|"
        r"saddle|board$|milkcan|cooler|case$|lanternglass|ivorytrim|enamel|headliner|jerry|tarp|roll$|rollend|bag$|rope|synthrope|line$|scabbard|root|fold|foam|"
        r"innerblack|well$|bore|groove|soot|cave|core$|vent$|deep)")
LENS = r"(glass|pane$|lamp$|tail$|tailred|lens|mirror|indicator|amber$|halogen$|reflex|reflector|led|stopred|cubeon|marker|work$|drl|sightglass|visor|smoke|film|solar|beacon|dome)"
SOFT = (r"(rubber|sidewall|tread(?!plate)|lug|grip|vinyl|seat|pad$|plastic|dash|hose|boot|flap|belt|strap|leather|cover|pleat|sill|floormat|tape|net$|canvas|cloth|liner|suction|tube$"
        r"|hide|softdash|piping|flare|trim|black$|gloss|handguard|wrap|seal|turf|crown|paddle|cable|foam|gauge|dial|screen|badge|plate$|letter|logo|mark$)")
WOOD = r"(plank|stave|crate|batten|slat\d|wood|crib|lid$)"


FABRIC = re.compile(r"tarp|awning|flaproll|^flag")     # painted, but cloth
HULL = {"traveltrailer": re.compile(r"^polish$")}       # bare metal bodies that take patches like a painted one


def kind(m):
    if m.glow:
        return "keep"
    n = m.name
    if m.reflect in ("strong", "medium"):
        return "bright"
    if re.search(KEEP, n):
        return "keep"
    if re.search(WOOD, n):
        return "wood"
    if re.search(r"treadplate|tread(?=plate)", n):
        return "metal"
    if re.search(LENS, n):
        return "lens"
    if re.search(SOFT, n):
        return "soft"
    if n in ("polish", "brightwork", "alu", "castalu", "whitewall", "zinc"):
        return "bright"
    return "metal"


# ---------------------------------------------------------------- weathering

def _mix(a, b, w):
    return a * (1 - w[:, None]) + b * w[:, None]


def score(r, height):
    """How likely every point rusts, and what that was made of: big and small patches, distance to an open edge, runs."""
    if "rust" in r:
        return r["rust"]
    m, P, n = r["m"], r["P"], r["n"]
    up, upright = max(0.0, float(n[1])), abs(float(n[1])) < .6
    n1, n2, n3 = M.fbm(P, 11.0, 41), M.fbm(P, 3.4, 43), M.vnoise(P, .8, 47)
    low = 1 - M.smooth(P[:, 1], 1.0, min(24.0, .6 * height))
    crease = np.clip((.62 - r["a"]) / .62, 0, 1)
    # distance to the nearest edge of the part that lies open
    near = np.full(len(P), 9.0)
    w, h = r["w"], r["h"]
    if not m.seamless:
        for k, d, al, L in ((0, r["t"], r["s"], w), (1, h - r["t"], r["s"], w), (2, r["s"], r["t"], h), (3, w - r["s"], r["t"], h)):
            near = np.minimum(near, np.where(r["expo"][k][np.clip((al / L * 5).astype(int), 0, 4)] > .5, d, 9.0))
    edge = np.clip(1 - near / (.5 + 1.6 * n2), 0, 1)
    if min(r["tw"], r["th"]) <= 3:
        edge = edge * .45                                # thin bars are all edge
    run = np.zeros(len(P))
    if upright:                                         # water carries the rust down
        run = M.smooth(M.fbm(P * [1, .09, 1], 1.0, 61, 2), .52, .76) * M.smooth(n1, .38, .6)
    s = .50 * n1 + .34 * n2 + .16 * n3 + .10 * low * (.6 + .8 * n2) + .10 * edge + .10 * crease + .045 * up * M.smooth(n1, .4, .6) + .05 * run
    r["rust"] = s, n1, n2, n3, near, run, low, up
    return r["rust"]


def limit(cover):
    return .80 - .22 * cover


def weather(r, col, height, cover, what, rub=(), fade=.5, T=None):
    """The colours col (N,3) of a face after years outside. cover: how far the rust has got (0.3 = specks, 1 = a wreck); or T, the score
    from which it rusts."""
    P = r["P"]
    s, n1, n2, n3, near, run, low, up = score(r, height)
    T = limit(cover) if T is None else T
    out = col.copy()
    lum = (out @ [.3, .59, .11])[:, None]
    if what in ("paint", "metal", "bright", "sheet"):
        if what == "paint":                             # chalk: the sun takes the colour, first on top
            c = fade * (.22 + .5 * M.smooth(M.fbm(P, 7.0, 31), .3, .75) * (.45 + .55 * up))
            out = _mix(out, .45 * out + .30 * lum + np.array([62, 60, 54.0]), c)
        elif what == "bright":
            T += .075
            out = .62 * out + .22 * lum + np.array([6, 4, 0.0])
            out *= (1 - .28 * M.smooth(n2, .45, .72))[:, None]
            out = _mix(out, np.array([[128, 104, 78.0]]), .30 * M.smooth(n3 * .5 + n1 * .5, .5, .66))
        elif what == "metal":
            T -= .035
            out = .8 * out + .12 * lum + np.array([9, 5, 1.0])
        halo = M.smooth(s, T - .085, T)
        out = _mix(out, out * [.86, .66, .50] + [16, 7, 1], .72 * halo + .42 * run * (1 - halo))
        lip = (s > T - .012) & (s <= T)
        if what == "paint":
            out[lip] = .6 * out[lip] + .4 * np.array([176, 164, 144.0])
        core = s > T
        v = np.clip(.12 + .95 * M.fbm(P, 1.7, 51, 2) + .30 * (n3 - .5) - 1.1 * np.clip(s - T - .03, 0, .16) + .10 * (r["rnd"] - .5), 0, 1)
        q = np.clip(np.round(v * 9) / 9, 0, 1) * (len(RUST) - 1)      # few tones: reads as flakes, and packs well
        i = np.minimum(q.astype(int), len(RUST) - 2)
        rust = RUST[i] + (RUST[i + 1] - RUST[i]) * (q - i)[:, None]
        rust = rust * (.80 + .2 * np.clip(r["mult"], .5, 1.3))[:, None]
        out = _mix(out, rust, np.where(core, .94, 0))
        # bare metal: knocked edges, and where boots and hands go
        chips = (near < .28) & (M.fbm(P, 1.5, 21) > .56) & (s < T + .03)
        if min(r["tw"], r["th"]) <= 2:
            chips &= r["rnd"] > .7
        out[chips] = .35 * out[chips] + .65 * BARE
        for at, rad in rub:
            d = np.linalg.norm((P - at) / rad, axis=1)
            g = np.clip(1.25 - d, 0, 1) * (.35 + .65 * up)
            worn = g * 1.15 + .9 * (n2 - .5) + .5 * (n3 - .5) > .52
            out[worn] = .25 * out[worn] + .75 * BARE * (.86 + .22 * M.vnoise(P[worn] * [.15, 1, 1], .4, 9))[:, None]
    elif what == "cloth":                               # canvas does not rust: bleached, stained by rain, mildew where it stays wet
        out = _mix(out, .5 * out + .3 * lum + np.array([50, 47, 40.0]), fade * (.25 + .4 * M.smooth(M.fbm(P, 7.0, 31), .3, .75) * (.5 + .5 * up)))
        damp = M.smooth(.6 * n1 + .4 * n2 + .12 * low, .52, .66)
        tide = np.exp(-((.6 * n1 + .4 * n2 + .12 * low - .55) / .012) ** 2)
        out = _mix(out, out * [.74, .72, .62], .8 * damp + .5 * tide * (1 - damp))
        spots = (n3 > .74) & (damp > .35)
        out[spots] = .55 * out[spots] + .45 * np.array([52, 54, 42.0])
        streak = M.smooth(M.fbm(P * [1, .07, 1], 1.0, 61, 2), .56, .78) * (up < .7)
        out = _mix(out, out * [.90, .78, .64], .6 * streak)
    elif what == "soft":
        out = .86 * out + .06 * lum + np.array([13, 11, 8.0])
        out = _mix(out, np.array([[116, 100, 78.0]]), .30 * M.smooth(n2 + .16 * low + .1 * up, .5, .78))
        crack = np.abs(M.vnoise(P, 1.5, 71) - .5) < .022
        out[crack & (n1 > .47)] *= .62
    elif what == "wood":
        out = _mix(out, .35 * out + .5 * lum + [18, 17, 16], .45 + .35 * M.smooth(n1, .35, .65))
        out[(np.abs(M.vnoise(P * [.12, 1, .12], .5, 73) - .5) < .03)] *= .68
    elif what == "lens":
        out = _mix(out * .86, np.array([[150, 138, 112.0]]), .10 + .32 * M.smooth(n2, .42, .7))
    return out


def shade(r, col):
    """Dirt and baked shadow, as for the six colours (vkit.bake._compose)."""
    d = np.clip(r["dm"] * 1.15, 0, .9)[:, None]
    col = col * (1 - d) + np.array([110, 88, 62.0]) * (.8 + .3 * np.clip(r["mult"], 0, 1.3))[:, None] * d
    col = col * r["shade"][:, None]
    col[:, 2] += 4 * (1 - r["shade"])
    return np.clip(col, 0, 255)


def _lut(pal):
    return np.array([(0, 0, 0), pal["primary"], pal["secondary"], pal["accent"], pal["dark"], (204, 199, 184), (54, 52, 50)], float)


def _plain(r, col):
    if r["over"] is not None:
        ok = ~np.isnan(r["over"][:, 0])
        col[ok] = r["over"][ok]
    mu = 1 + (r["mult"] - 1) * .85
    return col * mu[:, None] + 60 * np.clip(mu - 1, 0, 1)[:, None]


class Finish:
    """Everything the bake needs for one vehicle."""

    def __init__(self, name, recs, parts, height, rub):
        self.name, self.height, self.rub = name, height, rub
        self.rusty = _lut(RUSTY.get(name, FARM))
        self.rng = np.random.RandomState(zlib.crc32(name.encode()) & 0x7fffffff)
        self.donors = PATCHWORK.get(name, "sky brick grey mustard").split()
        self._deal(recs, parts)

    # ---- which panel comes from where
    def _deal(self, recs, parts):
        area, lo, hi = {}, {}, {}
        raw = {}
        for r in recs:
            if r["m"].paint and not r["drop"]:
                raw.setdefault(parts[r["pi"]].name.split("_")[0], []).append(r)
        names = set(raw)

        def key(k):
            k2 = re.sub(r"\d+$", "", k)
            for tail in ("e", "l", "r", "back"):
                if k2.endswith(tail) and k2[:-len(tail)] in names:
                    k2 = k2[:-len(tail)]
            return k2
        self.key = {k: key(k) for k in names}
        for k, rs in raw.items():
            q = self.key[k]
            for r in rs:
                area[q] = area.get(q, 0) + r["w"] * r["h"]
                a, b = r["P"].min(0), r["P"].max(0)
                lo[q], hi[q] = np.minimum(lo.get(q, a), a), np.maximum(hi.get(q, b), b)
        total, main, k = sum(area.values()) or 1, 0.0, 0
        self.of, self.cut = {}, {}
        for i, q in enumerate(sorted(area, key=lambda t: -area[t])):
            if i == 0 or (main < .34 * total and i % 3 == 0):
                d = 0
                main += area[q]
            else:
                d = 1 + k % (len(self.donors) - 1)
                k += 1
            self.of[q] = d
            ext = hi[q] - lo[q]
            if area[q] > .16 * total and ext[0] > 20:   # a big panel is cut and welded from two
                self.cut[q] = (lo[q][0] + ext[0] * (.36 + .3 * self.rng.rand()), 1 + (d + 1) % (len(self.donors) - 1) if d else 1 + k % (len(self.donors) - 1))
        self.luts = np.array([_lut(DONORS[d]) for d in self.donors])

        # every panel gets its share of rust: none is left clean, none is all brown
        self.T = {}
        for q in area:
            s = np.concatenate([score(r, self.height)[0] for k, rs in raw.items() if self.key[k] == q for r in rs if not FABRIC.search(r["m"].name)] or [np.zeros(1)])
            t = limit(.92)
            share = float((s > t).mean())
            self.T[q] = float(np.quantile(s, 1 - np.clip(share, .20, .36)))

    def paint(self, r, part, style):
        q = self.key[part.name.split("_")[0]]
        cloth = bool(FABRIC.search(r["m"].name))
        if style == "rusty":
            col = _plain(r, self.rusty[r["slot"]])
            return shade(r, weather(r, col, self.height, .92, "cloth" if cloth else "paint", self.rub, 1.0, self.T[q]))
        d = np.full(len(r["P"]), self.of[q])
        weld = None
        if q in self.cut:
            x, other = self.cut[q]
            off = r["P"][:, 0] - x
            d[off > 0] = other
            weld = np.abs(off) < .34
        col = _plain(r, self.luts[d, r["slot"]])
        out = weather(r, col, self.height, .42, "cloth" if cloth else "paint", self.rub, .8)
        if weld is not None and weld.any():
            bead = .72 + .5 * ((r["P"][weld, 1] * 1.6 + r["P"][weld, 2] * 1.6) % 1.0)
            out[weld] = np.array([112, 104, 96.0]) * bead[:, None]
        return shade(r, out)

    def base(self, r):
        k = kind(r["m"])
        col = _plain(r, np.repeat(np.array([r["m"].color], float), len(r["P"]), 0)) if k != "keep" else None
        if col is None:
            return None
        return shade(r, weather(r, col, self.height, .92, k, self.rub, 1.0))

    def patch(self, r):
        m = r["m"]
        col = _plain(r, np.repeat(np.array([m.color], float), len(r["P"]), 0))
        what, cover = WEAR.get(m.name, ("paint", .4))
        return shade(r, weather(r, col, self.height, cover, what, (), .6) if what else col)


# ---------------------------------------------------------------- the extra parts

def _rivets(c, inset=.55, step=1.7, r=.2):
    """Distance pattern of a row of rivets along the border: 1 on a head, 2 in its shadow."""
    s, t = c.st[:, 0], c.st[:, 1]
    w, h = c.size
    if min(w, h) < 1.3:
        return np.zeros(len(s), int)
    out = np.zeros(len(s), int)
    nx, ny = max(2, int(round((w - 2 * inset) / step)) + 1), max(2, int(round((h - 2 * inset) / step)) + 1)
    xs, ys = np.linspace(inset, w - inset, nx), np.linspace(inset, h - inset, ny)
    pts = [(x, y) for x in xs for y in (ys[0], ys[-1])] + [(x, y) for y in ys[1:-1] for x in (xs[0], xs[-1])]
    for x, y in pts:
        out[(np.abs(s - x - .22) < r) & (np.abs(t - y - .22) < r) & (out == 0)] = 2
        out[(np.abs(s - x) < r) & (np.abs(t - y) < r)] = 1
    return out


def _riveted(base=None):
    def f(c):
        m = base(c) if base else np.ones(len(c.P))
        over = np.full((len(c.P), 3), np.nan)
        if min(c.size) > 1:
            q = _rivets(c)
            over[q == 1], over[q == 2] = (176, 170, 158), (52, 44, 38)
        return m, over
    return f


def _spangle(c):
    return .86 + .26 * np.round(M.vnoise(c.P, 1.1, 83) * 4) / 4


def _tread(c):
    s, t = c.st[:, 0], c.st[:, 1]
    i, j = np.floor(s / .8), np.floor(t / .8)
    a, b = s / .8 - i - .5, t / .8 - j - .5
    d = np.where((i + j) % 2 == 0, a + b, a - b)
    e = np.where((i + j) % 2 == 0, a - b, a + b)
    return np.where((np.abs(d) < .2) & (np.abs(e) < .62), 1.22, .9)


def _boards(c):
    q = c.st[:, 0] if c.size[0] >= c.size[1] else c.st[:, 1]
    x = c.st[:, 1] if c.size[0] >= c.size[1] else c.st[:, 0]
    L = max(c.size)
    g = .84 + .3 * M.vnoise(np.stack([q * .12, x, np.full(len(q), c.P[0, 0])], 1), .35, 87)
    over = np.full((len(q), 3), np.nan)
    if min(c.size) > 1:
        for e in (.5, L - .5):
            over[(np.abs(q - e) < .17) & (np.abs(x - min(c.size) * .3) < .17)] = (58, 52, 48)
            over[(np.abs(q - e) < .17) & (np.abs(x - min(c.size) * .72) < .17)] = (58, 52, 48)
    return g, over


def _tape(c):
    q = c.st[:, 0] if c.size[0] >= c.size[1] else c.st[:, 1]
    return .93 + .12 * ((q * 1.35) % 1 < .5) + .12 * (M.vnoise(c.P, 1.2, 89) - .5)


def _number(text, colour):
    mask = M.text_mask(text)

    def f(c):
        m, over = _riveted()(c)
        w, h = c.size
        if min(w, h) < 2.5:
            return m, over
        px = min((h - 1.7) / 5, (w - 1.7) / mask.shape[1])
        wob = .22 * (M.fbm(c.P, 1.4, 91, 2) - .5) * 2           # by hand
        s, t = c.st[:, 0] - (w - px * mask.shape[1]) / 2 + wob, c.st[:, 1] - (h - 5 * px) / 2 + wob * .8
        i, j = np.floor(t / px).astype(int), np.floor(s / px).astype(int)
        ok = (i >= 0) & (j >= 0) & (i < 5) & (j < mask.shape[1])
        on = np.zeros(len(s), bool)
        on[ok] = mask[i[ok], j[ok]]
        # a few runs of paint from the lower ends
        for k in range(mask.shape[1]):
            if mask[4, k] and k % 2 == 0:
                on |= (np.abs(s - (k + .5) * px) < .15) & (t >= 5 * px - .1) & (t < 5 * px + .3 + .5 * (k % 3))
        over[on] = colour
        return m, over
    return f


def _wheel(centre, r0, r1):
    """Steel disc wheel: dished, with round holes."""
    def f(c):
        q = c.P - centre
        d, a = np.hypot(q[:, 0], q[:, 1]), np.arctan2(q[:, 1], q[:, 0])
        u = (d - r0) / max(r1 - r0, .1)
        m = 1.05 - .22 * M.smooth(u, .1, .5) + .25 * M.smooth(u, .72, .86)
        over = np.full((len(d), 3), np.nan)
        hole = (np.abs(((a / (2 * math.pi) * 8) % 1) - .5) * 2 * math.pi / 8 * d < .13 * r1) & (np.abs(u - .48) < .16)
        over[hole] = (30, 28, 27)
        return m, over
    return f


def _colour(n):
    return DONORS[n]["primary"]


SHEET = M.Mat("pwsheet", (146, 149, 146), pattern=_riveted(_spangle), grain=.03, edge=.16, dirt=.8)
TIN = M.Mat("pwtin", (134, 120, 104), pattern=_riveted(_spangle), grain=.04, edge=.14)
TREADP = M.Mat("pwtread", (128, 130, 130), pattern=_tread, grain=.04, edge=.16)
BOARD = M.Mat("pwboard", (148, 116, 78), pattern=_boards, grain=.05, edge=.12)
TAPE = M.Mat("pwtape", (150, 152, 150), pattern=_tape, grain=.02, edge=.05, dirt=.6)
BLACKTAPE = TAPE.but(name="pwtapeb", color=(48, 47, 46))
SIGN = M.Mat("pwsign", (196, 158, 52), pattern=_riveted(), grain=.03, edge=.12)
BRACKET = M.Mat("pwbracket", (92, 84, 76), grain=.05, edge=.16)
WEAR = {"pwsheet": ("bright", .75), "pwtin": ("metal", .85), "pwtread": ("bright", .7), "pwboard": ("wood", 0), "pwtape": (None, 0), "pwtapeb": (None, 0),
        "pwbracket": ("metal", .7)}


def panel(colour):
    return M.Mat("pwpanel", colour, pattern=_riveted(), grain=.02, edge=.16, dirt=.9)


@njit(cache=True, fastmath=True)
def _cast(P, D, C, H, R, far):
    """Distance along D to the first box and its number; -1 when the point lies inside one."""
    n, m = P.shape[0], C.shape[0]
    out, who = np.full(n, far), np.full(n, -1, np.int64)
    for i in range(n):
        for b in range(m):
            dx, dy, dz = P[i, 0] - C[b, 0], P[i, 1] - C[b, 1], P[i, 2] - C[b, 2]
            t0, t1, hit = -1e9, out[i], True
            for e in range(3):
                o = dx * R[b, 0, e] + dy * R[b, 1, e] + dz * R[b, 2, e]
                d = D[i, 0] * R[b, 0, e] + D[i, 1] * R[b, 1, e] + D[i, 2] * R[b, 2, e]
                if abs(d) < 1e-9:
                    if abs(o) > H[b, e]:
                        hit = False
                        break
                    continue
                ta, tb = (-H[b, e] - o) / d, (H[b, e] - o) / d
                if ta > tb:
                    ta, tb = tb, ta
                t0, t1 = max(t0, ta), min(t1, tb)
                if t0 > t1:
                    hit = False
                    break
            if hit and t1 > 1e-6:
                if t0 < 0:
                    out[i], who[i] = -1.0, b
                    break
                out[i], who[i] = t0, b
    return out, who


NOT_ON = re.compile(r"LightsOn|BrakeOn|Loaded|Wheel|Track|Idler|Bogie|Sprocket|Shoe|Belt|Chain|Spring|Shock|Barrel|Rod|Ram|Reel|Disc|Fan|Crank|Pedal|Stand", re.I)


class Extras:
    """Finds places for the extra parts on the outside of the vehicle and makes them."""

    def __init__(self, fin, veh, parts, owner, recs, C, H, R, spinning):
        self.f, self.veh, self.parts, self.recs = fin, veh, parts, recs
        self.owner, self.C, self.H, self.R = owner, C, H, R
        self.host = {id(p): g for g in veh.groups() for p in g.parts}
        self.groups, self.done, self.rng, self.n = {}, [], fin.rng, 0
        self.spinning = spinning
        self.lit = {i for i, p in enumerate(parts) if NOT_LIT.search(self.host[id(p)].name)}
        self.seen = ~np.isin(owner, list(self.lit)) if self.lit else np.ones(len(owner), bool)

    def add(self, host, lo_hi):
        g = self.groups.get(host.name)
        if g is None:
            g = self.groups[host.name] = Group("Patchwork" + host.name, host.pivot)
            g.R = host.R
        g.parts += lo_hi

    def _part(self, name, c, h, R, mat, **kw):
        self.n += 1
        return Part(f"{name}_pw{self.n}", c, h, R, mat, **kw)

    def cast(self, P, D):
        k = self.seen
        t, w = _cast(np.asarray(P, float).reshape(-1, 3), np.asarray(D, float).reshape(-1, 3), self.C[k], self.H[k], self.R[k], 30.0)
        return t, np.where(w >= 0, self.owner[np.nonzero(k)[0][np.maximum(w, 0)]], -1)

    def body(self, m):
        hull = HULL.get(self.f.name)
        return bool(m.paint) or (hull is not None and bool(hull.search(m.name)))

    def spots(self):
        """Painted faces one can see, with their weights."""
        rs = [r for r in self.recs if self.body(r["m"]) and not r["drop"] and r["n"][1] > -.25 and r["w"] * r["h"] > 5
              and not NOT_ON.search(self.host[id(self.parts[r["pi"]])].name) and self.host[id(self.parts[r["pi"]])].name not in self.spinning]
        w = np.array([(r["w"] * r["h"]) ** .8 * (1.0 if abs(r["n"][1]) < .7 else .7) for r in rs])
        return rs, w / w.sum() if len(rs) else w

    def place(self, rs, wt, w, h, th, give, upright=False, roll=5.0, tries=260, long=None):
        """A place for a w x h plate: (centre on the surface, R with x along w, y outwards, z along h; host group) or None."""
        g = np.stack(np.meshgrid(np.linspace(-.5, .5, 7), np.linspace(-.5, .5, 5)), -1).reshape(-1, 2)
        for _ in range(tries):
            r = rs[self.rng.choice(len(rs), p=wt)]
            k = self.rng.randint(len(r["P"]))
            if not r["open"][k] or r["alpha"][k] < .5:
                continue
            p, n = r["P"][k].copy(), r["n"].copy()
            if upright and abs(n[1]) > .45:
                continue
            if self.rng.rand() < .5:
                p[2], n[2] = 16 - p[2], -n[2]
            if abs(n[1]) < .75:
                y = np.array([0, 1.0, 0])
            else:
                y = np.array([-1.0, 0, 0]) if long is None else np.array([0, 0, 1.0])
            y = y - (y @ n) * n
            y /= np.linalg.norm(y)
            x = np.cross(n, -y)                         # x right, seen from outside with y up
            a = math.radians(self.rng.normal(0, roll))
            x, y = x * math.cos(a) + y * math.sin(a), y * math.cos(a) - x * math.sin(a)
            if x @ np.cross(y, n) < 0:
                x = -x
            q = p + g[:, :1] * w * x + g[:, 1:] * h * y
            if any(np.linalg.norm(p - c) < .62 * (rad + max(w, h) / 2 * 1.1) and n @ m > .2 for c, rad, m in self.done):
                continue
            t, who = self.cast(q + 1.2 * n, np.repeat([-n], len(q), 0))
            dev = 1.2 - t
            if (who < 0).any() or dev.max() - dev.min() > give or np.abs(dev).max() > .9:
                continue
            hosts = {self.host[id(self.parts[i])].name for i in who}
            mid = self.parts[who[len(who) // 2]]
            if len(hosts) > 1 or NOT_ON.search(next(iter(hosts))) or not any(m is not None and self.body(m) for m in [mid.mat, *mid.face_mats.values()]):
                continue
            free, _ = self.cast(q[::4] + (dev.max() + .15) * n, np.repeat([n], len(q[::4]), 0))
            if free.min() < 4:
                continue
            self.done.append((p, max(w, h) / 2, n))
            R = np.stack([x, n, np.cross(x, n)], 1)
            return p + n * (dev.max() + th / 2 - .03), R, self.host[id(mid)]
        return None

    def plates(self, count, size):
        rs, wt = self.spots()
        if not rs:
            return
        d = self.f.donors
        rng = self.rng
        num = NUMBER.get(self.f.name)
        jobs = [("number", 6.4, 5.0)] * (1 if num else 0) + [("panel", 8.5, 6), ("sheet", 7.5, 5), ("board", 9, 2), ("tread", 6, 4.5), ("panel", 5, 4.4), ("tape", 6, 1),
                                                             ("tin", 5, 3.6), ("sheet", 4.4, 3.2), ("tape", 4.6, 1), ("sign", 4.4, 4.4), ("board", 7, 1.8), ("panel", 3.8, 3), ("tape", 4.5, 1), ("tin", 3.4, 2.6)]
        made = 0
        for i in range(60):
            if made >= count:
                break
            what, w, h = jobs[i % len(jobs)]
            if i >= len(jobs) and what in ("number", "sign"):
                continue
            k = size * (.85 + .35 * rng.rand()) * (1 if i < len(jobs) else .75)
            for shrink in (1.0, .72, .5):
                ww, hh = w * k * shrink, h * k * shrink
                if min(ww, hh) < .8:
                    break
                th = dict(board=.62, tape=.13, tread=.3).get(what, .24)
                s = self.place(rs, wt, ww, hh, th, dict(tape=.22, board=.7).get(what, .5), upright=what in ("number", "sign"), roll=dict(tape=22.0, board=4.0).get(what, 6.0), tries=140)
                if s is not None:
                    break
            else:
                continue
            if s is None:
                continue
            c, R, host = s
            half = np.array([ww / 2, th / 2, hh / 2])
            low = ("down",)
            if what == "board":
                e = hh * .52
                self.add(host, [self._part("board", c + R @ np.array([.15 * j * ww * .3, 0, j * e / 2]), (ww / 2 * (1 - .06 * (j > 0)), th / 2, e / 2 - .06), R @ rot(0, 1.6 * j, 0), BOARD, skip=low) for j in (-1, 1)])
            elif what == "tape":
                self.add(host, [self._part("tape", c, half, R, TAPE, skip=low)])
                if rng.rand() < .6:
                    self.add(host, [self._part("tape", c + R @ np.array([0, .05, 0]), half * [.9, 1, 1], R @ rot(0, 55 + 40 * rng.rand(), 0), TAPE, skip=low)])
            else:
                mat = {"sheet": SHEET, "tin": TIN, "tread": TREADP, "sign": SIGN}.get(what)
                if what == "panel":
                    mat = panel(_colour(d[rng.randint(1, len(d))]))
                elif what == "number":
                    bg = _colour("cream") if d[0] != "cream" else _colour("oxide")
                    mat = panel(bg).but(name="pwnumber", pattern=_number(num, (52, 48, 46) if d[0] != "cream" else (210, 200, 176)))
                self.add(host, [self._part(what, c, half, R, mat, skip=low)])
            made += 1
        self.made = made

    def rims(self):
        """One or two wheels got discs from something else."""
        tyre = re.compile(r"rubber|sidewall|tread|lug|groove|crown|carcass|mud|tyre", re.I)
        wheels = []
        for g in self.veh.groups():
            if g.name not in self.spinning or abs(g.pivot[2] - 8) < 4:
                continue
            side = 1.0 if g.pivot[2] > 8 else -1.0
            out, rr = [], 0
            for p in [q for s in g.walk() for q in s.parts]:
                ext = np.abs(p.R) @ p.h
                d = np.hypot(*(p.c - g.pivot)[:2])
                far = math.hypot(*(np.abs((p.c - g.pivot)[:2]) + ext[:2])) if d > 1 else max(ext[:2])
                rubber = p.mat is not None and bool(tyre.search(p.mat.name))
                out.append((d, max(ext[0], ext[1]), side * (p.c[2] - 8) + ext[2], rubber, p))
                if not rubber and p.mat is not None:
                    rr = max(rr, min(far, d + p.h[1]) if d > 1 else p.h[1])
            tyres = [d - e for d, e, z, ru, p in out if ru and d > 2]
            if not tyres:
                continue
            inner = min(d - min(p.h) for d, e, z, ru, p in out if ru and d > 2)
            wheels.append((g, side, min(rr, inner + .4), out))
        if not wheels:
            return
        want = [wheels[0]] + ([w for w in wheels if w[1] != wheels[0][1]][-1:])
        for i, (g, side, r1, out) in enumerate(want):
            r1 *= .97
            r0 = r1 * .36
            z = 0
            for d, e, zz, ru, p in out:
                # only what reaches into the ring
                if d - max(p.h[0], p.h[1]) < r1 and d + e > r0 * 1.1 and not ru:
                    z = max(z, zz)
            c = np.array([g.pivot[0], g.pivot[1], 8 + side * (z + .05)])
            col = _colour(self.f.donors[1 + i % (len(self.f.donors) - 1)])
            mat = panel(col).but(name="pwrim", pattern=_wheel(c, r0, r1))
            tmp = Group("tmp", (0, 0, 0))
            ps = tmp.ring(c, "z", r1, r1 - r0, .3, mat, sides=16)
            for p in ps:
                p.name = f"rim_pw{self.n}"
                self.n += 1
                p.skip = {"up", "down", "north", "south"} | ({"west"} if side > 0 else {"east"})
                if (p.R @ np.array([1, 0, 0]))[2] * side < 0:
                    p.skip = {"up", "down", "north", "south", "east"}
                else:
                    p.skip = {"up", "down", "north", "south", "west"}
            self.add(g, ps)

    def lamp(self):
        """The left (or only) headlamp has a bezel from another car and tape across the cracked glass."""
        for g in self.veh.groups():
            if g.name != "LightsOn" or not g.parts:
                continue
            ps = [p for p in g.parts if p.mat is not None and re.search(r"lamp|lens|halogen|led|light", p.mat.name)]
            ps = ps or g.parts
            front = [p for p in ps if p.c[0] < min(q.c[0] for q in ps) + 6]
            if min(p.c[0] for p in ps) > 4:
                return
            p = max(front, key=lambda q: (q.c[2], q.h[1] * q.h[2]))
            twin = [q for q in ps if np.linalg.norm(q.c - p.c) < .5]        # round lamps are several crossed boxes
            ax = int(np.argmin(p.h)) if len(twin) == 1 else 0
            n = p.R[:, ax] * (-1 if p.R[0, ax] > 0 else 1)
            up = np.array([0, 1.0, 0]) - n[1] * n
            up /= np.linalg.norm(up)
            side = np.cross(n, up)
            hu, hs = (max(abs(q.R.T @ v) @ q.h for q in twin) for v in (up, side))
            nose = max(abs(q.R.T @ n) @ q.h for q in twin)
            if min(hu, hs) < .5:
                return
            host = next(h for h in self.veh.groups() if g in h.groups)
            c = p.c + n * (nose + .10)
            self.add(host, [self._part("lamptape", c + n * .05 * k, (math.hypot(hu, hs) * 1.02, .07, .2), np.stack([v, n, np.cross(v, n)], 1), BLACKTAPE, skip=("down",))
                            for k, v in enumerate([(up * hu + side * hs) / math.hypot(hu, hs), (up * hu - side * hs) / math.hypot(hu, hs)])])
            col = _colour(self.f.donors[-1])
            if abs(hu - hs) < .25 * hu:
                tmp = Group("tmp", (0, 0, 0))
                ring = tmp.ring(c - n * .25, n, max(hu, hs) * 1.32, max(hu, hs) * .26, .7, panel(col).but(name="pwbezel", pattern=None), sides=12)
                for q in ring:
                    q.name = f"bezel_pw{self.n}"
                    self.n += 1
                self.add(host, ring)
            return


NOT_LIT = re.compile(r"LightsOn|BrakeOn|^Loaded|BedLoaded")


def extras(fin, veh, parts, owner, recs, C, H, R):
    spin = {g for a in veh.anims if a["code"].startswith("wheelspin") for kf in a["keyframes"] for g in kf["elements"]}
    e = Extras(fin, veh, parts, owner, recs, C, H, R, spin)
    area = sum(r["w"] * r["h"] for r in recs if e.body(r["m"]) and not r["drop"])
    size = float(np.clip((area / 2600) ** .33, .42, 1.25))
    if fin.name in HULL:
        size *= 1.9
    e.plates(int(np.clip(6 + area / 320, 7, 20)), size)
    e.rims()
    e.lamp()
    return e.groups


def rub_spots(seats):
    """Where people climb in and sit: beside and below each seat."""
    out = []
    for x, y, z in seats:                               # blocks from the middle, x to the front, z to the left
        sx, sy, sz = 8 - 16 * x, 16 * y, 8 + 16 * z
        side = 1 if sz >= 8 else -1
        out.append((np.array([sx - 6, sy - 1, sz + side * 9]), np.array([6.0, 5.0, 6.0])))
        if abs(sz - 8) < 3:
            out.append((np.array([sx - 6, sy - 1, sz - 9]), np.array([6.0, 5.0, 6.0])))
    return out
