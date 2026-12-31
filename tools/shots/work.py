"""In-game ModDB pictures of the bulldozer and the tractor at work (added in 0.710).

    python tools/shots/session.py --seed 421337 --playstyle surviveandbuild
    python tools/shots/work.py [names]      (once out.txt says READY; without names: all of them)

Names: plough seeder harvester spreader sprayer mower dozer bank tree ripper. Every scene is taken several times while the
machine drives (<root>/run/bot/<name>-a.png, -b, ...): pick one. The blade and the implements only work with a real driver, so
the rig's player drives and the riding camera is turned to look past the machine at the mesa. Site A as in new_vehicles.py.
Space and Ctrl reach the vehicle even while the game window does not hold the mouse: ShotBot sees to that."""
import sys
from new_vehicles import A, SETUP, home
from stage import send

# the machine drives north through this column (blocks from the player's block at site A), the camera looks along A.h
X0, Z1 = -12, 6
HITCH = dict(plough=2.2, seeder=2.0, harvester=2.7, spreader=1.9, sprayer=2.0, mower=2.7)
ABC = "abcdefgh"
FARM, WET, SOIL = "farmland-dry-medium", "farmland-moist-medium", "soil-medium-normal"


def fill(code, x0, z0, x1, z1, y=0, y1=None):
    return [f"cmd /shot fill {code} {x0} {y} {z0} {x1} {y if y1 is None else y1} {z1}", "wait 150"]


def meadow():
    """Even grass where the field goes: nothing of the last scene stays."""
    return fill("air", -34, -22, 2, 34, 0, 9) + fill(SOIL, -34, -22, 2, 34, -3, -1)


def scene(name, code, field, back, start, ms, view, imp=None, cargo=(), before=(), after=(), lower=700, fov=40):
    """field: lines that lay it out; back: blocks south of (X0, Z1) where the machine starts; view: orbit (degrees, down)."""
    col = code.split("-")[1]
    z = Z1 + back
    out = A.go() + ["cmd /time set 7:30", "hud off", f"fov {fov}"] + meadow() + field
    out += [f"cmd /shot place modernvehicles:{code} {X0} 0 {z} 180"]
    if imp:
        out += [f"cmd /shot place modernvehicles:{imp}-{col} {X0} 0 {z + 1.94 + HITCH[imp]:.2f} 180", "wait 900", "cmd /shot hitch 60", "wait 500"]
    out += [f"cmd /shot cargo 60 {c} {n}" for c, n in cargo]
    out += [f"tp {A.x + X0 + 3:.1f} {A.y} {A.z + z:.1f}", "wait 700", "mount " + code.split("-")[0], f"orbit {view}", "wait 500", *before]
    if lower:
        out += [f"hold {lower} sprint", "wait 700"]
    out += [f"holdbg {ms[-1] + 700} walkforward", f"wait {ms[0]}"]
    for k, t in enumerate(ms):
        out += [f"shot {name}-{ABC[k]}"] + ([f"wait {ms[k + 1] - t - 300}"] if k + 1 < len(ms) else [])
    send(out + ["wait 900", *after, "hold 250 sneak", "wait 400"] + A.go() + ["cmd /shot clear 120", "wait 300"], 60)


def work(name, col, field, cargo=(), **kw):
    scene(name, "tractor-" + col, field, 9, 0, kw.pop("ms", (2200, 3000)), kw.pop("view", "118 -9"), imp=name, cargo=cargo, lower=150, **kw)


W, E, N, S = -30, 1, -20, 32        # the field's edges
SHOTS = dict(
    plough=lambda: work("plough", "red", fill(FARM, X0 + 2, N, E - 4, S, -1) + fill("tallgrass-tall-free", W, N, X0 - 3, S)),
    seeder=lambda: work("seeder", "blue", fill(WET, W, N, E - 4, S, -1) + fill("crop-rye-1", W, N, X0 - 2, S), [("game:seeds-rye", 64)] * 7),
    harvester=lambda: work("harvester", "green", fill(FARM, W, N, E - 4, S, -1) + fill("crop-rye-9", W, N, X0 - 2, S), [("game:grain-rye", 64)] * 16),
    spreader=lambda: work("spreader", "orange", fill(FARM, W, N, E - 4, S, -1), [("game:compost", 64)] * 9),
    sprayer=lambda: work("sprayer", "blue", fill(FARM, W, N, E - 4, S, -1) + fill("water-still-7", X0 + 3, Z1 + 10, X0 + 6, Z1 + 16, -1),
                         before=["wait 7000"], ms=(2900, 3700)),
    mower=lambda: work("mower", "yellow", fill("tallgrass-tall-free", W, N, X0 + 1, S)),
    # half a block below the held grade: deeper and the blade disappears in its own cut
    dozer=lambda: scene("dozer", "bulldozer-yellow", [], 9, 0, (700, 1300, 1900), "88 -1", lower=250, before=["hotkey modernvehicles-gradehold", "wait 1500"]),
    dozerside=lambda: scene("dozerside", "bulldozer-yellow", [], 9, 0, (1600, 2200, 2800), "68 0", lower=1000),
    bank=lambda: scene("bank", "bulldozer-orange", fill(SOIL, W, N, X0 + 5, Z1 - 4, 0, 3), 9, 0, (3600, 4200), "62 -2", lower=560),
    tree=lambda: scene("tree", "bulldozer-red", sum([[f"tp {A.x + X0 + x:.1f} {A.y} {A.z + z:.1f}", "look 0 0", "wait 250", f"cmd /wgen tree {k} {h} 3", "wait 250"]
                       for x, z, k, h in ((0, 6, "silverbirch", .65), (-7, 0, "larch", .7), (-6, 12, "silverbirch", .9), (1, -8, "larch", .5))], []) + A.go(),
                       9, 0, (1700, 2200, 2700, 3200), "75 -4", lower=0, before=["hold 250 jump"]),
    ripper=lambda: scene("ripper", "bulldozer-yellow", fill("rock-limestone", X0 - 7, N, X0 + 5, S, -1), 9, 0, (4500, 5500), "88 6", lower=0,
                         before=["hold 400 jump", "hotkey modernvehicles-ripper", "wait 700"]),
)

if __name__ == "__main__":
    send(SETUP + home(A))
    for n in sys.argv[1:] or SHOTS:
        print(n)
        SHOTS[n]()
