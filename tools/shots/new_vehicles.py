"""In-game ModDB pictures of the vehicles and trailers added in 0.600-0.700, plus two group shots.

    python tools/shots/session.py --seed 421337 --playstyle surviveandbuild --option morvFuel=false --with <outdoorpower zip>
    python tools/shots/new_vehicles.py [names]      (once out.txt says READY; without names: all of them)

Names: lake (before the next five) hero workboat jetski launch livestock colours camo finishes portraits rv clunker pickup tooltrailer sleepertrailer garage convoy trophytruck. Pictures are <root>/run/bot/<number>-<name>.png (3840x2160);
look at each one before using it (other sessions' screenshots can land in the same folder). Site A: the mesa with the
waterfall, morning sun behind the camera (see the vs-screenshot-automation notes)."""
import math
import sys
from stage import Cam, CLEAR, WHO, ride, race, send, towards

SETUP = ["cmd /gamemode creative", "wait 500", "cmd /worldconfig creatureHostility off", "cmd /weather setprecip -1",
         "cmd /weather set clearsky", "cmd /time setmonth jul", "cmd /time add 24", "cmd /time set 7:30", "fov 45"]
# Not /time stop: with the calendar stopped the client spawns no particles at all (no dust, no exhaust, no torch flames).
# Instead every shot sets the clock again.
A = Cam(512041.5, 114, 511798.5, 240, -4)          # site A, looking at the mesa
PLAYER = "eXception386"                              # the rig's player, who hands the tools to the rack
O = "outdoorpower:"
RACK = [O + "chainsaw-orange", O + "polesaw-red", O + "trimmer-yellow", O + "brushcutter-orange", "game:shovel-copper",
        O + "cutoffsaw-orange", O + "grinder-yellow", "game:axe-felling-copper"]


# /shot mow can leave loose stones drawn on the client that the server has removed; filling the layer and emptying it again
# makes the client redraw it (a 49 x 49 area around the camera, one block above the ground)
REDRAW = ["cmd /shot set game:glass-plain -24 0 -24 24 0 24", "wait 1500", "cmd /shot set game:air -24 0 -24 24 0 24", "wait 1500"]


def home(c):
    return c.go() + ["cmd /time set 7:30", "cmd /weather seti clearsky", "cmd /weather setprecip -1", "wait 2500", "cmd /shot mow 40",
                     "wait 600"] + REDRAW + CLEAR


def near(c, f, r):
    """Stands the player 2 blocks short of (f, r), within reach for a right click."""
    dx, dz = c.at(f, r)
    return [f"tp {c.x + dx:.1f} {c.y} {c.z + dz:.1f}", f"look {c.h} 0", "wait 900"]


def rack(code):
    """Hands the tools one by one to the tool trailer (right click with a tool puts it away on the rack)."""
    out = ["slot 2"]
    for i, t in enumerate(RACK):
        out += [f"cmd /giveitem {t} 1 {PLAYER}", "wait 200", f"mount {code} {10 + i}", "wait 200"]
    return out


def takes(code, f, r, face, d, who, name, mss, keys="f"):
    """The same run several times, the picture after each of the times in mss (the timing jitters by ~100 ms): pick one."""
    for k, ms in enumerate(mss):
        send(home(A))
        race(A, [(code, f, r, face, d, who)], ms, f"{name}-{'abcdefgh'[k]}", keys)


def clunker():
    """Crossing towards the camera, its dark smoke and the dirt behind it."""
    takes("clunker-orange", 7, 0, 120, 8, "c", "33-clunker", (750, 850, 950))


def pickup():
    takes("pickup-red", 9, 0, 125, 10, "a", "34-pickup", (800, 900, 1000))


def behind(f, r, face, d):
    """The point d blocks behind a vehicle at (f, r) facing face (stage.Cam.place angles)."""
    a = math.radians(180 - face)
    return f + math.cos(a) * d, r - math.sin(a) * d


def towing(code, trailer, f, r, face, back, who=None):
    """A vehicle at (f, r) with its trailer placed back blocks behind it and hitched."""
    tf, tr = behind(f, r, face, back)
    out = [A.place(trailer, tf, tr, face), "wait 600", A.place(code, f, r, face), "wait 900", "cmd /shot hitch 25", "wait 600"]
    return out + (["cmd /shot rider 25 " + WHO[who], "wait 400"] if who else [])


def tooltrailer():
    """The golf cart as a groundskeeper's cart, its tool trailer full."""
    send(home(A) + towing("golfcart-green", "tooltrailer-green", 7.5, 0.5, 115, 3.2, "b")
         + near(A, 7.5, -2.5) + rack("tooltrailer") + A.go() + ["wait 900", "mega 35-tooltrailer"] + CLEAR)


def sleepertrailer():
    """A sport ATV pulling the teardrop past the camera."""
    for k, ms in enumerate((800, 900, 1000)):
        sf, sr = behind(8, -2, 115, 9)
        send(home(A) + towing("atv-blue", "sleepertrailer-blue", sf, sr, 115, 2.6, "c")
             + ["wait 1200", "cmd /shot drive 40 2500 f", f"wait {ms}", f"mega 36-sleepertrailer-{'abc'[k]}"] + CLEAR)


def trophytruck():
    """Off the ground in front of the camera, after a full jump on the run."""
    for k, ms in enumerate((850, 950)):
        send(home(A) + towards(A, "trophytruck-red", 10.8, 2, 125, 10.5, "a") + Cam(A.x, A.y, A.z, A.h, 5).go()
             + ["wait 1500", "cmd /shot drive 90 900 fj", f"wait {ms}", f"mega 61-trophytruck-{'abcd'[k]}", "wait 600"] + CLEAR)


GARAGE = [  # (code, f, r, face): the machines at the back, the four-wheelers, then the bikes, the ATV and the snowmobile in front
    ("bulldozer-yellow", 25, -7, 150), ("tractor-red", 24, 7.5, 150), ("trophytruck-white", 25.5, 0.8, 150),
    ("farmutv-green", 15, -9, 150), ("utv-blue", 15.5, -4.5, 150), ("pickup-red", 16, 0.5, 150), ("buggy-orange", 16, 5.5, 150),
    ("golfcart-yellow", 16, 10, 150), ("atv-yellow", 10, -6.5, 155), ("enduro-blue", 10, -3, 155), ("clunker-orange", 10, 0, 155),
    ("dirtbike-red", 10, 3, 155), ("snowmobile-black", 10.3, 5.8, 155)]
# the bush in front of the mesa (f 16, r 2 from site A), relative to the player at site A: taken out for the group shots
BUSH = "cmd /shot set game:air -19 0 2 -11 5 11"


def garage():
    """All thirteen, in three rows."""
    lines = home(A) + [BUSH, "wait 300"]
    for code, f, r, face in GARAGE:
        lines += [A.place(code, f, r, face), "wait 400"]
    send(lines + ["fly"] + Cam(A.x, A.y + 4, A.z, A.h, -10).go() + ["wait 1500", "mega 37-garage", "wait 500", "fly off"] + CLEAR)


FINISHES = [  # Rusty on the left, Patchwork on the right
    ("bulldozer-rusty", 21, -8, 150), ("bulldozer-patchwork", 21, 5.5, 150), ("pickup-rusty", 14.5, -4.5, 150), ("pickup-patchwork", 14.5, 2.5, 150),
    ("tractor-rusty", 14, -9, 150), ("tractor-patchwork", 14, 8, 150), ("golfcart-rusty", 9.5, -5.5, 155), ("dirtbike-rusty", 9, -2, 155),
    ("enduro-patchwork", 9, 1.5, 155), ("buggy-patchwork", 9.5, 5, 155)]


def finishes():
    """The two worn finishes, half and half."""
    lines = home(A) + [BUSH, "wait 300"]
    for code, f, r, face in FINISHES:
        lines += [A.place(code, f, r, face), "wait 400"]
    send(lines + ["fly"] + Cam(A.x, A.y + 3, A.z, A.h, -9).go() + ["wait 1500", "mega 53-finishes", "wait 500", "fly off"] + CLEAR)


def colours():
    """A dune buggy in each of the ten colours, in two rows."""
    lines = home(A) + [BUSH, "wait 300"]
    for i, c in enumerate(("red", "orange", "yellow", "green", "blue", "black", "white", "gray", "purple", "pink")):
        lines += [A.place("buggy-" + c, 10.5 + 5.5 * (i // 5), (3.2 + 0.9 * (i // 5)) * (i % 5 - 2) + 0.1, 150), "wait 400"]
    send(lines + ["fly"] + Cam(A.x, A.y + 2.5, A.z, A.h, -10).go() + ["wait 1500", "mega 58-colours", "wait 500", "fly off"] + CLEAR)


CAMO = [("pickup", 14, -5.5, 145), ("utv", 13, 0.5, 145), ("tractor", 15, 6, 150), ("atv", 8.5, -3.5, 150), ("dirtbike", 8, 0, 150), ("bulldozer", 21, 0, 150), ("buggy", 9, 4, 150)]


def camo():
    """Forest camo on the bigger ones."""
    lines = home(A) + [BUSH, "wait 300"]
    for code, f, r, face in CAMO:
        lines += [A.place(code + "-camo", f, r, face), "wait 400"]
    send(lines + ["fly"] + Cam(A.x, A.y + 2, A.z, A.h, -9).go() + ["wait 1500", "mega 59-camo", "wait 500", "fly off"] + CLEAR)


def lane(p, face, back, side):
    """From (f, r): back blocks behind along the heading face and side blocks to the left of it (seen from behind)."""
    a = math.radians(180 - face)
    return p[0] + math.cos(a) * back - math.sin(a) * side, p[1] - math.sin(a) * back - math.cos(a) * side


def convoy(mss=(500, 800)):
    """The working vehicles on the road together: pickup with the travel trailer, utility UTV with the cargo trailer,
    golf cart with the tool trailer, and the clunker and the dirt bike alongside."""
    face, lead = 140, (14, 0.5)
    for k, ms in enumerate(mss):
        lines = home(A) + [BUSH, "wait 300"]
        for code, trailer, back, side, hitch in (("pickup-blue", "traveltrailer-blue", 0, 0, 6.2),
                                                 ("farmutv-green", "cargotrailer-green", 6, 4, 3.9),
                                                 ("golfcart-yellow", "tooltrailer-yellow", 14, 0.5, 3.3)):
            f, r = lane(lead, face, back, side)
            lines += towing(code, trailer, f, r, face, hitch)
        for code, back, side, who in (("clunker-orange", 2, -3, "c"), ("dirtbike-red", 9, -3.5, "e")):
            f, r = lane(lead, face, back, side)
            lines += ride(A, code, f, r, face, who)
        send(lines + ["cmd /shot rider 60 " + WHO["a"], "wait 1500", "cmd /shot drive 80 2500 f", f"wait {ms}",
                      f"mega 38-convoy-{'abc'[k]}"] + CLEAR)


def portraits(names=("dirtbike", "enduro", "atv")):
    """01-03: one rider, still, three-quarter front, in the morning light of the other pictures. The clock is stopped so
    all three get the same light (no particles then, which a still picture does not need; old ones freeze in place, so
    the clock runs a few seconds first)."""
    look = dict(dirtbike=("dirtbike-red", "b", "01-dirtbike", 4.4), enduro=("enduro-yellow", "d", "02-enduro", 4.7),
                atv=("atv-blue", "c", "03-atv", 4.9))
    send(home(A) + [BUSH, "wait 4000", "cmd /time set 7:30", "cmd /time stop", "wait 1500"])
    for n in names:
        code, who, name, f = look[n]
        send(ride(A, code, f, 0.3, 228, who) + Cam(A.x, A.y, A.z, A.h, -6).go() + ["wait 1800", f"mega {name}"] + CLEAR)
    send(["cmd /time resume"])


def aim(c, at, to, pitch):
    """Stands at (f, r) of c and looks at (f, r), both as seen from c."""
    ax, az = c.at(*at)
    tx, tz = c.at(*to)
    h = math.degrees(math.atan2(tx - ax, -(tz - az))) % 360
    return [f"tp {c.x + ax:.2f} {c.y} {c.z + az:.2f}", f"look {h:.0f} {pitch}"]


def rv():
    """The travel trailer set up (39) and inside it (40), with the pickup parked by its drawbar."""
    tx, tz = A.at(12, 0)
    gone = f"cmd /shot set game:air {tx - 8:.0f} 0 {tz - 8:.0f} {tx + 8:.0f} 6 {tz + 8:.0f}"   # a camp of an earlier run
    lines = home(A) + [BUSH, gone, "wait 1000", A.place("traveltrailer-blue", 12, 0, 90), "wait 1500"] + near(A, 9, 0) \
        + ["mount traveltrailer 3", "wait 2500", A.place("pickup-blue", 12.3, 8.2, 90), "wait 800"]
    lines += aim(A, (2, 0), (12, 1.5), -3) + ["wait 1800", "mega 39-traveltrailer-camp"]
    ix, iz = A.at(12, 0)   # the middle of the trailer, by the stove
    lines += [f"tp {ix + A.x:.2f} {A.y + 1} {iz + A.z:.2f}", "wait 1500", f"look {A.h + 90} -10", "wait 800", "mega 40-traveltrailer-inside"]
    send(lines + A.go() + ["wait 500"] + CLEAR)


# ---------------------------------------------------------------- on the water
# There is no lake near site A, so "lake" digs one north-west of it (three and a half minutes; do it once per session).
LX, LZ, RX, RZ = -32, -24, 34, 25                    # its middle from site A, and its half axes
CX, CZ = 512041 + LX, 511798 + LZ


def shape(x, z):
    a = math.atan2(z / RZ, x / RX)
    return math.hypot(x / RX, z / RZ) / (1 + .11 * math.sin(2 * a + 1) + .07 * math.sin(3 * a + 2))


def row(z, lim):
    xs = [x for x in range(-RX - 12, RX + 13) if shape(x, z) < lim]
    return (min(xs), max(xs)) if xs else None


def lake():
    """An irregular lake up to five blocks deep with a strip of sand around it."""
    lines, rows = [], range(-RZ - 8, RZ + 9)
    for z in rows:
        for what, lim, y0, y1 in (("air", 1.14, 0, 13), ("sand-granite", 1.09, -7, -1)):
            r = row(z, lim)
            if r:
                lines.append(f"cmd /shot set game:{what} {r[0]} {y0} {z} {r[1]} {y1} {z}")
    for z in rows:
        for d, lim in ((1, 1.0), (2, .91), (3, .82), (4, .7), (5, .5)):
            r = row(z, lim)
            if r:
                lines.append(f"cmd /shot water {r[0]} {-d} {z} {r[1]} {-d} {z}")
    send(["fly", f"tp {CX} 114 {CZ}", "wait 4000"])
    for i in range(0, len(lines), 60):
        send(lines[i:i + 60], 120)
    # the ponds that were there: their water runs over the new one until it is all gone
    send(["cmd /shot dry -50 0 -40 50 3 40", "wait 2500"] * 3)
    send([f"cmd /shot set game:air {row(z, 1.1)[0]} 0 {z} {row(z, 1.1)[1]} 1 {z}" for z in rows if row(z, 1.1)])


def at_lake(x, z, h, p=0, up=0.0):
    """The camera at (x, z) from the middle of the lake (x east, z south), up blocks over the shore."""
    return [f"tp {CX + x + .5} {114 + up} {CZ + z + .5}", f"look {h} {p}"]


def float_(code, cam, x, z, h, dy="-2"):
    return f"cmd /shot place modernvehicles:{code} {x - cam[0]} {dy} {z - cam[1]} {(180 - h) % 360}"


LAKELIGHT = ["cmd /shot clear 120", "cmd /time set 8:30", "cmd /weather seti clearsky", "cmd /weather setprecip -1", "wait 500"]


def on_water(code, name, cam, look, start, heading, run, turn, mss, up=1.0, crew=3):
    """A boat with its crew from start for run ms straight on, then in a turn ("l" / "r"); the picture mss ms after that."""
    for k, ms in enumerate(mss):
        send(LAKELIGHT + ["fly"] + at_lake(*cam, *look, up=up) + ["wait 900", float_(code, cam, *start, heading, f"{-1 - int(up)}"), "wait 1200", "cmd /shot rider 80 " + WHO["a"],
             f"cmd /shot crew 80 {crew}", "wait 1500", f"cmd /shot drive 80 {run + 100} f", f"wait {run}", f"cmd /shot drive 80 2500 f{turn}", f"wait {ms}", f"mega {name}-{'abcd'[k]}"] + CLEAR)


def workboat():
    on_water("motorboat-red", "54-workboat", (-5, 4), (28, -7), (24, -9), 270, 1900, "l", (300, 550))


def jetski():
    on_water("jetski-yellow", "55-jetski", (-5, 1), (28, -7), (24, -9), 270, 1200, "l", (250, 400), up=.6, crew=1)


def shore(x):
    return max(z for z in range(0, RZ + 12) if shape(x, z) < 1)


def launch():
    """The pickup backs the boat trailer into the lake."""
    x, s = 2, shore(2)
    cam = (x - 10.5, s + 1.5)
    send(LAKELIGHT + ["fly"] + at_lake(*cam, 90, -9, up=1.4) + ["wait 900", "cmd /shot mow 14 3", float_("boattrailer-blue", cam, x, s - .4, 180, "g"), "wait 700", float_("pickup-blue", cam, x, s + 6.2, 180, "g"), "wait 900",
         "cmd /shot hitch 25", "wait 700", float_("motorboat-red", cam, x, s - .4, 180, "1"), "wait 700", "cmd /shot load 25", "cmd /shot rider 25 " + WHO["b"], "wait 2500", "mega 56-launch"])


def livestock():
    """A small herd walks up the ramp; the player lures it with grain, so the hand is emptied just before the picture."""
    z = shore(0) + 6
    cam = (-7.5, z + 4.5)
    lines = LAKELIGHT + ["cmd /clearinv", "fly"] + at_lake(*cam, 50, -9, up=.9) + ["wait 900", "cmd /shot mow 16 3", float_("livestocktrailer-red", cam, 0, z, 90, "g"), "wait 700",
        float_("pickup-red", cam, 6.2, z, 90, "g"), "wait 900", "cmd /shot hitch 25", "wait 500", "mount livestocktrailer 0", f"cmd /giveitem game:grain-rye 16 {PLAYER}", "wait 1500"]
    for a, dx, dz in (("sheep-bighorn-adult-female", -3.2, .4), ("sheep-bighorn-adult-female", -5.2, -.5), ("pig-eurasian-adult-female", -6.6, .5), ("goat-angora-adult-female", -8.4, -.4)):
        lines.append(f"cmd /entity spawnat game:{a} 1 ={CX + dx + .5} =114 ={CZ + z + dz + .5} 0")
    send(lines + ["wait 300", "slot 0", "cmd /shot gen 3 30"] + [q for i in range(6) for q in ("wait 250", f"mega 57-livestock-{'abcdef'[i]}")] + ["slot 1"])


def hero(ms=1150):
    """The page's top picture (cropped to 1280x540): on the shore and on the water at once. Needs the lake."""
    cam = Cam(CX + 28.5, 114, CZ + 20.5, 262)
    lines = LAKELIGHT + ["fly"] + at_lake(28, 20, 262, -4, up=.6) + ["wait 900", "cmd /shot set game:air -26 0 2 -3 9 17", "cmd /shot mow 40"]   # the bushes on the left
    for code, f, r, face, d, who, dy, crew in (
            ("motorboat-blue", 15, 6.5, 168, 8, "a", "-1", 3), ("jetski-yellow", 24, 5, 172, 11, "c", "-1", 0), ("trophytruck-red", 8.3, -2.5, 150, 19, "b", "g", 0),
            ("bulldozer-yellow", 18, -8.5, 140, 4, "d", "g", 0), ("dirtbike-green", 8, .3, 164, 18.5, "e", "g", 0)):
        sf, sr = behind(f, r, face, d)
        lines += [cam.place(code, sf, sr, face, dy), "wait 600", "cmd /shot rider 80 " + WHO[who], "wait 200"] + ([f"cmd /shot crew 80 {crew}", "wait 300"] if crew else [])
    send(lines + ["wait 1000", "cmd /shot drive 80 2600 f", f"wait {ms}", "mega hero", "wait 300"] + CLEAR)


SHOTS = dict(lake=lake, hero=hero, workboat=workboat, jetski=jetski, launch=launch, livestock=livestock, colours=colours, camo=camo, finishes=finishes, portraits=portraits, rv=rv, clunker=clunker, pickup=pickup, tooltrailer=tooltrailer, sleepertrailer=sleepertrailer, garage=garage, trophytruck=trophytruck, convoy=convoy)

if __name__ == "__main__":
    send(SETUP)
    for n in sys.argv[1:] or SHOTS:
        print(n)
        SHOTS[n]()
