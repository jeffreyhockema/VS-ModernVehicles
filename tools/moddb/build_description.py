"""Builds docs/moddb-description.html: the ModDB description, one inline-styled block for the ModDB HTML editor.

    python tools/moddb/build_description.py [--img-base https://.../docs/moddb/img/] [--links https://github.com/<user>/<repo>]

By default the images and buttons point at the GitHub repository (jeffreyhockema/VS-ModernVehicles, branch main).

The layout follows the Modern Arsenal page (hero, tagline, stat tiles, pre-release box, section cards with image cards,
the vehicle table, getting started, servers, notes and credits). ModDB only shows images from public URLs, so the
images point at the repository's raw files; the preview page uses the local copies.
It also writes docs/moddb/index.html, a preview of the page with the summary, a copy button and the gallery list.
The images are docs/moddb/img/*.jpg (1280x720, hero 1280x540), made from in-game shots (tools/shots); 10 to 20, 25 to 28, 30, 41, 42, 60, 62
and 63 are offline renders of the models (tools/moddb/portraits.py).
"""
import argparse
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))

INK, PAPER, LINE, DARK, GOLD, CREAM = "#23251f", "#fbfaf5", "#dcd8c8", "#22261f", "#d9a84a", "#e9e4d2"
BOX = f"margin: 20px 32px; background: #ffffff; border: 1px solid {LINE}; border-radius: 12px; overflow: hidden;"
HEAD = (f"padding: 12px 20px; background: {DARK}; color: {GOLD}; font-weight: 800; font-size: 1.05em; "
        f"letter-spacing: 0.02em; border-left: 6px solid {GOLD};")
GRID = "padding: 16px 20px; display: flex; flex-wrap: wrap; gap: 14px;"
CARD = "background: #f4f2e9; border: 1px solid #e3dfcf; border-radius: 10px; overflow: hidden;"
IMG = "display: block; width: 100%; height: auto;"
CAP = "padding: 10px 12px 12px; font-size: 0.92em;"
TD_HEAD = "padding: 7px 10px; border-top: 1px solid #e3dfcf; font-weight: bold; white-space: nowrap; vertical-align: top;"
TD = "padding: 7px 10px; border-top: 1px solid #e3dfcf; vertical-align: top;"
LI = "margin: 0 0 6px;"


def shared(name):
    """docs/moddb/ai-top.html and ai-transparency.html: the same on all my mods' pages, written by ai_transparency.py in the
    shared folder "VS AI Transparency" (run it before this script to refresh the numbers; don't edit the two files by hand)."""
    with open(os.path.join(REPO, "docs", "moddb", name), encoding="utf-8") as f:
        return f.read().rstrip("\n")


def e(s):
    return html.escape(s, quote=False)


def build(img_base, links):
    ver = json.load(open(os.path.join(REPO, "modinfo.json"), encoding="utf-8"))["version"]
    img = lambda f: img_base + f  # noqa: E731

    def card(f, alt, title, text, cols=3):
        basis = {3: "calc(33.3% - 14px)", 2: "calc(50% - 14px)", 1: "100%"}[cols]
        mn = 190  # still fits a 360 px wide phone inside ModDB's own margins
        return (f'<div style="flex: 1 1 {basis}; min-width: {mn}px; {CARD}"><img style="{IMG}" src="{img(f)}" alt="{e(alt)}" width="1280" />\n'
                f'<div style="{CAP}"><strong style="font-size: 1.08em;">{e(title)}</strong><br />{text}</div>\n</div>')

    def section(title, inner):
        return f'<div style="{BOX}">\n<div style="{HEAD}">{e(title)}</div>\n{inner}\n</div>'

    def tile(n, label):
        return (f'<div style="flex: 1 1 calc(33.3% - 40px); min-width: 150px; background: {DARK}; color: {GOLD}; border-radius: 12px; padding: 14px 16px; text-align: center;">\n'
                f'<div style="font-size: 1.9em; font-weight: 800; line-height: 1.1;">{n}</div>\n'
                f'<div style="font-size: 0.9em; color: {CREAM}; margin-top: 4px;">{e(label)}</div>\n</div>')

    def button(href, text, primary=False):
        bg, weight = (GOLD, "bold") if primary else ("#fbf1da", "600")
        return (f'<a style="flex: 1 1 calc(33.3% - 40px); min-width: 150px; display: block; text-align: center; padding: 11px 14px; '
                f'background: {bg}; color: {DARK}; border-radius: 10px; font-weight: {weight}; text-decoration: none; border: 1px solid #e2c27c;" '
                f'href="{href}" target="_blank" rel="noopener">{e(text)}</a>')

    def ul(items):
        return '<ul style="margin: 0; padding-left: 20px;">\n' + "\n".join(f'<li style="{LI}">{i}</li>' for i in items) + "\n</ul>"

    out = []
    out.append(f'<div style="max-width: 1080px; margin: 0 auto; font-family: Inter, \'Segoe UI\', Roboto, Helvetica, Arial, sans-serif; '
               f'font-size: 16.5px; line-height: 1.65; color: {INK}; background: {PAPER}; border: 1px solid {LINE}; border-radius: 16px; '
               f'overflow: hidden; box-shadow: 0 10px 30px rgba(0,0,0,0.07);"><img style="{IMG}" src="{img("hero.jpg")}" alt="Modern Vehicles" width="1280" />')
    out.append('<div style="padding: 28px 32px 8px;">')
    out.append('<p style="margin: 0 0 8px; font-size: 1.65em; font-weight: bold; line-height: 1.2; letter-spacing: -0.01em;">Blocky hills ride like dirt.</p>')
    out.append('<p style="margin: 0 0 18px; font-size: 1.1em; color: #4b4e44;">Modern Vehicles adds fifteen vehicles to Vintage Story. Eleven are for covering ground: a smoking wreck of a starter bike, a dirt bike, a big enduro, a sport ATV, '
               'a dune buggy, a turbocharged sport UTV, a trophy truck, a utility UTV, a snowmobile, an electric golf cart and a crew cab pickup. Two are for work: a bulldozer that really moves the ground, and a farm tractor that ploughs, sows and harvests. '
               'A work boat and a jet ski take to the water. Eight trailers hitch up behind, one of them a home you can walk into and one for your animals.</p>\n'
               '<p style="margin: 0 0 18px; font-size: 1.1em; color: #4b4e44;">On land, long-travel suspension turns the blocky landscape into dirt: steps become mounds and crests launch you. Sand, snow, ice and mud each feel different, '
               'and a mistake never costs you the ride.</p>')
    out.append('<div style="display: flex; flex-wrap: wrap; gap: 12px; margin: 0 0 16px;">')
    out.append(tile("15", "vehicles, two of them boats"))
    out.append(tile("8", "trailers, one to live in"))
    out.append(tile("6", "farm implements for the tractor"))
    out.append("</div>")
    if links:
        out.append('<div style="display: flex; flex-wrap: wrap; gap: 10px; margin: 0 0 8px;">'
                   + " ".join([button(links + "#readme", "Player guide", True),
                               button(links + "#changelog", "Changelog"),
                               button(links + "/issues", "Report a bug")]) + "</div>")
    out.append('<p style="margin: 10px 0 0; font-size: 0.92em; color: #6b6e62;"><strong>Requires Vintage Story 1.22.</strong> '
               'Install on the server and on every client, with the same version for everyone. No other mods required; with Modern Power Tools the vehicles run on petrol and battery packs.</p>')
    out.append(shared("ai-top.html"))
    out.append("</div>")

    out.append('<div style="margin: 20px 32px; background: #fff1d6; border: 1px solid #e0a93a; border-radius: 12px; overflow: hidden;">\n'
               f'<div style="padding: 12px 20px; background: #e7a537; color: {DARK}; font-weight: 800; font-size: 1.05em; letter-spacing: 0.02em;">'
               f'Pre-release {e(ver)}, for testers</div>\n<div style="padding: 14px 20px 6px;">\n'
               '<p style="margin: 0 0 10px;"><strong>Back up your world</strong>, and expect the handling and the engine sounds to keep '
               'changing until 1.0. I would most like to hear about the new machines (the bulldozer, the tractor, the boats, the trophy truck and the livestock trailer), how everything rides on your terrain, '
               'how the engines sound, and how it all works with several players. Tell me in the comments.</p>\n</div>\n</div>')

    out.append(section("Fifteen ways to get around", f'<div style="{GRID}">\n' + "\n".join([
        card("10-lineup.jpg", "The land vehicles and some of the trailers", "The garage",
             "The thirteen land vehicles and some of the trailers. Each of these vehicles is built from more than 1,400 parts, with suspension, steering and lights that work.", cols=1),
        card("26-clunker.jpg", "Clunker", "Clunker",
             "What the old world left you: rust, tape and wire around a 350 cc single with a leaking pipe. It smokes and it rattles, but it still does 25 blocks/s, 38 on boost."),
        card("11-dirtbike.jpg", "Dirt bike", "Dirt bike",
             "A 250 cc four-stroke motocross bike. It is light and jumps the highest: 28 blocks/s, 44 on boost."),
        card("12-enduro.jpg", "Enduro", "Enduro",
             "An 890 cc parallel twin with panniers, for long distances. Heavy, planted, and the fastest on land: 35 blocks/s, 53 on boost."),
        card("13-atv.jpg", "Sport ATV", "Sport ATV",
             "A 450 cc single on four wheels, for one. The rear steps out in hard turns, and it keeps some grip even on ice: 27 blocks/s, 42 on boost."),
        card("16-buggy.jpg", "Dune buggy", "Dune buggy",
             "Rear-engined, light and loose. Its paddle tyres make it the only one that sand doesn't slow down: 29 blocks/s, 45 on boost."),
        card("14-utv.jpg", "Sport UTV", "Sport UTV",
             "A turbocharged side-by-side with a roll cage and two bucket seats. Made for power slides and big, flat jumps: 31 blocks/s, 48 on boost."),
        card("17-farmutv.jpg", "Utility UTV", "Utility UTV",
             "The workhorse. It has a 24-slot bed, and hills and trailers slow it down less than the others: 20 blocks/s, 29 on boost."),
        card("18-snowmobile.jpg", "Snowmobile", "Snowmobile",
             "Skis and a driven track. The fastest on snow (34 blocks/s, 53 on boost), sure-footed on ice, and slow on bare ground."),
        card("15-golfcart.jpg", "Golf cart", "Golf cart",
             "Two seats, a roof and a cargo basket. Electric, quiet and in no hurry: 11 blocks/s, 15 on boost."),
        card("27-pickup.jpg", "Pickup", "Pickup",
             "A modern crew cab with a five-litre V8, five seats and a 32-slot bed. It tows every trailer, even the travel trailer: 27 blocks/s, 40 on boost.", cols=2),
        card("60-trophytruck.jpg", "Trophy truck", "Trophy truck",
             "A desert racer with a 7.4-litre V8 and open side pipes. Rough ground hardly shakes it, and it lands big jumps level. Two seats, 8 slots for spares and no tow ball: 34 blocks/s, 52 on boost.", cols=2),
        card("41-bulldozer.jpg", "Bulldozer", "Bulldozer",
             "A 13.6-litre diesel on tracks, with a blade in front and a ripper behind. 8 blocks/s on the road, about 5 with the blade working.", cols=2),
        card("42-tractor.jpg", "Tractor", "Tractor",
             "A classic open farm tractor with a 3.9-litre diesel. Slow and strong, and it turns round within six blocks: 9 blocks/s, 4 to 5 with an implement at work.", cols=2),
        card("62-motorboat.jpg", "Work boat", "Work boat",
             "An open aluminium boat with an outboard motor, a flat deck, four seats and a 24-slot locker: 16 blocks/s, 22 on boost.", cols=2),
        card("63-jetski.jpg", "Jet ski", "Jet ski",
             "The fastest and most nimble thing on the water, with room for two and a 6-slot hatch in front: 21 blocks/s, 30 on boost.", cols=2),
    ]) + "\n</div>"))

    out.append(section("Move the ground", '<div style="padding: 16px 20px 0;">\n<p style="margin: 0 0 8px;">The bulldozer works like a real one. The blade shaves the ground, '
                       'and the dirt mounds up in front of it, rolls forward, spills off the ends and fills whatever hole you push it into. What you leave behind is real ground again, in half-block steps. '
                       'A full blade is heavy: the engine lugs and the tracks slip, but lifting the blade a little always gets you going again.</p>\n'
                       '<p style="margin: 0;">Press R to hold the grade. The blade goes to the level the tracks stand on and stays there, however the machine rocks. You can also set an even slope for a ramp or a road. '
                       'Buildings, roads and solid rock stop the blade, and it leaves claimed land and reinforced blocks alone.</p>\n</div>\n'
                       f'<div style="{GRID}">\n' + "\n".join([
        card("43-bulldozer-mound.jpg", "The bulldozer pushing a mound of soil", "Cut, carry and fill",
             "It moves soil, sand, gravel, clay, peat and snow. The mound is live: it grows, slumps and spills as you drive.", cols=1),
        card("44-bulldozer-bank.jpg", "The bulldozer cutting into a high bank", "High banks",
             "A bank higher than the blade caves in and slides down in front of it, up to about six blocks."),
        card("45-bulldozer-trees.jpg", "A birch falling in front of the blade", "Trees and stones",
             "Small trees tip over in the direction you drive, and bushes, saplings and fences go down too. Logs, stones and everything else end up beside the track for you to pick up. Big trees stop it."),
        card("46-bulldozer-ripper.jpg", "The ripper breaking rock into gravel", "Ripper",
             "Lower the ripper and drive slowly over soft rock such as limestone or sandstone. It breaks into gravel, which you can push."),
    ]) + "\n</div>"))

    out.append(section("Work the fields", '<div style="padding: 16px 20px 0;">\n<p style="margin: 0 0 8px;">The tractor pulls one of six implements, each three blocks wide. They work on the game\'s own farmland, '
                       'so nutrients, seeds and yields are the same as by hand. It just goes much faster.</p>\n'
                       '<p style="margin: 0;">Hitch one up, press R to hold the row and Ctrl to lower the implement, and drive. At the end of the row press Space, turn round and press R again: '
                       'the tractor takes the strip right beside the last one.</p>\n</div>\n'
                       f'<div style="{GRID}">\n' + "\n".join([
        card("47-plough.jpg", "The tractor with the plough", "Plough",
             "Turns soil into farmland. Grass, flowers and loose stones go under; crops, bushes and saplings are left alone."),
        card("48-seed-drill.jpg", "The tractor with the seed drill", "Seed drill", "Sows three rows at a time from a box with 8 slots."),
        card("49-harvester.jpg", "The tractor with the harvester in a rye field", "Harvester",
             "Runs beside the tractor, so the wheels stay off the crop. It cuts what is ripe, leaves pumpkins standing, and keeps the harvest in 24 slots."),
        card("50-spreader.jpg", "The tractor with the fertiliser spreader", "Fertiliser spreader",
             "Spreads compost, bone meal, potash and the like, and skips ground that has enough."),
        card("51-sprayer.jpg", "The tractor with the water sprayer", "Water sprayer", "Moistens dry farmland. Its 200-litre tank refills while you stand beside fresh water."),
        card("52-mower.jpg", "The tractor with the mower", "Mower", "Cuts tall grass and stores the dry grass in 16 slots. The grass grows back."),
    ]) + "\n</div>"))

    out.append(section("Out on the water", '<div style="padding: 16px 20px 0;">\n<p style="margin: 0;">Half a block of water is enough for both boats. Launching works as in real life: back the trailer in until the boat floats, '
                       'get in and drive off backwards. When you come back, drive up onto the trailer and it catches the boat.</p>\n</div>\n'
                       f'<div style="{GRID}">\n' + "\n".join([
        card("54-workboat.jpg", "The work boat with four people on a lake", "Room for four",
             "The bow comes up as the boat picks up speed, and it leans into its turns.", cols=1),
        card("55-jetski.jpg", "The jet ski at speed", "Full throttle",
             "The jet ski steers with its water jet, so keep some throttle on in the turn.", cols=2),
        card("56-launch.jpg", "The pickup backing the boat trailer into a lake", "At the ramp",
             "The boat trailer needs a UTV, the pickup, the tractor or the bulldozer. The jet ski trailer is light enough for everything with a tow ball.", cols=2),
    ]) + "\n</div>"))

    out.append(section("Bring your home", '<div style="padding: 16px 20px 0;">\n<p style="margin: 0;">On the road, the travel trailer rolls along behind the pickup or the tractor. '
                       'Unhitch it on level ground and it turns into real blocks: a room with a door that closes, a stove, an icebox, cupboards, a dinette and two beds. '
                       'Move the furniture around, add your own blocks and fill the cupboards. When you hitch up again, everything comes along.</p>\n</div>\n'
                       f'<div style="{GRID}">\n' + "\n".join([
        card("31-camp.jpg", "The pickup and the travel trailer on the road", "On the road",
             "Polished aluminium with a stripe in your colour. It is the heaviest trailer: only the pickup and the tractor can pull it.", cols=1),
        card("39-traveltrailer-camp.jpg", "The travel trailer set up next to the pickup", "Set up", "It needs mostly level ground, 5 blocks wide and 11 long. It stands on its own feet, with the step out and a lamp by the door.", cols=2),
        card("40-traveltrailer-inside.jpg", "The kitchen and dinette inside the travel trailer", "Inside", "Warm wood and lamps. It counts as a closed room, dry and warm. The stove works like a firepit, and the beds like wooden beds.", cols=2),
    ]) + "\n</div>"))

    out.append(section("Haul it home", '<div style="padding: 16px 20px 0;">\n<p style="margin: 0;">Back up to a trailer and it couples '
                       'by itself; press U to let it go. It follows on its own wheels, over steps and round corners, and when you back up you have to steer it like a real one. '
                       'It costs some speed and a lot of jump, and it stays hitched when you leave and come back.</p>\n</div>\n'
                       f'<div style="{GRID}">\n' + "\n".join([
        card("21-towing.jpg", "A utility UTV with the cargo trailer", "Room for a big load",
             "Hitched or parked, a trailer's storage opens like a chest.", cols=1),
        card("19-trailer.jpg", "Utility trailer", "Utility trailer",
             "16 slots, and light enough for everything with a tow ball.", cols=2),
        card("20-cargotrailer.jpg", "Cargo trailer", "Cargo trailer",
             "40 slots under a canvas cover, for the two UTVs, the pickup, the tractor and the bulldozer.", cols=2),
        card("57-livestock.jpg", "Animals walking up the ramp of the livestock trailer", "Livestock trailer",
             "Room for four small animals such as sheep, pigs or goats, or two large ones such as elk. Lead them up the ramp on a rope or with feed in your hand, and close the gate. It takes one of the UTVs, the pickup, the tractor or the bulldozer to pull it.", cols=1),
        card("30-tooltrailer.jpg", "Tool trailer with power tools on its rack", "Tool trailer",
             "18 places for the tools, cans and battery packs of Modern Power Tools, or for ordinary axes, saws, shovels and hammers. The drawers have 12 slots.", cols=2),
        card("25-sleepertrailer.jpg", "Sleeper trailer", "Sleeper trailer",
             "A teardrop camper for one, light enough for everything with a tow ball. The bed keeps you dry and warm, and there are 12 slots behind the rear hatch. "
             "The bed itself holds three more on the road; clear them before you sleep.", cols=2),
    ]) + "\n</div>"))

    out.append(section("Ride together", f'<div style="{GRID}">\n' + card(
        "04-ride-together.jpg", "A dune buggy, a sport UTV, a dirt bike, an ATV and a snowmobile with their riders", "Bring your friends",
        "It all works in multiplayer, and you hear the other engines go past. "
        "The bikes, the snowmobile and the jet ski carry a passenger on the back. The buggy, the UTVs, the golf cart and the trophy truck seat two side by side, the work boat takes four and the pickup five.", cols=1) + "\n</div>"))

    feats = [
        "<strong>Rides blocks like dirt.</strong> Block stairs ride like a slope, a single block is a mound and slabs are gentle ramps. "
        "The suspension soaks up what is left, loads up at the bottom of a ramp and pops at the lip.",
        "<strong>Jumps.</strong> Tap Space to hop, or hold it to squat and let go for a big jump. Let go right at the lip of a ramp and you fly even higher. In the air W and S tilt the nose, and you always land on your wheels.",
        "<strong>Momentum climbing.</strong> At a crawl you climb steps up to 1.25 blocks. With speed you roll up taller ones: about 2 blocks "
        "at 15 blocks/s and 3 blocks from 24 blocks/s. Each step costs speed.",
        "<strong>Hills that matter.</strong> Climbs bleed off speed and bog the engine down, and descents give speed back.",
        "<strong>Surfaces feel different.</strong> Soil grips best, gravel is loose, sand spins the wheels, snow drags and needs a run-up, ice "
        "slides and mud is heavy and slow. Too much throttle on loose ground throws up a roost of dirt.",
        "<strong>Water.</strong> You can ford water up to about a block deep, with a big spray. At boost speed you can skim a short stretch of deep "
        "water. Drive a land vehicle into a lake and it sinks, and you swim.",
        "<strong>Forests.</strong> You push through grass, leaves and branches. At speed some leaves break, and branches drop sticks. "
        "Crops, land claims and leaves placed by players are safe, and only the bulldozer clears saplings.",
        "<strong>Suspension you can see.</strong> Forks, swingarms, A-arms and shocks move with every wheel, and the tyres leave tracks on soft ground.",
        "<strong>Working lights.</strong> Headlights come on by themselves in the dark, and brake lights glow when you slow down.",
        "<strong>Engine sound.</strong> Every land vehicle has an engine of its own, rendered with a physical engine simulation, from the start to the gear changes and the pops when you "
        "let off. The sport UTV adds a turbo, the clunker coughs, and the golf cart just whirs.",
        "<strong>Forgiving.</strong> You take no damage and are never thrown off, and if you clip a wall you scrape along it instead of stopping dead.",
    ]
    out.append(section("Built for the terrain", '<div style="padding: 16px 20px 10px;">\n' + ul(feats) + "\n</div>"))

    out.append(section("Snow, sand and the dark", f'<div style="{GRID}">\n' + "\n".join([
        card("22-snow.jpg", "Snowmobile in the snow", "Winter", "Everything else sinks into deep snow and slows down. The snowmobile stays on top."),
        card("23-sand.jpg", "Dune buggy on sand", "Dunes", "Sand slows everything but the buggy."),
        card("24-night.jpg", "Headlights at night", "Night", "The headlights switch themselves on and light the ground ahead."),
    ]) + "\n</div>"))

    out.append(section("Pick your paint", f'<div style="{GRID}">\n' + "\n".join([
        card("58-colours.jpg", "Dune buggies in all ten colours", "Ten colours",
             "Red, orange, yellow, green, blue, black, white, grey, purple and pink, for every vehicle, trailer and implement. There is a forest camo as well.", cols=1),
        card("53-finishes.jpg", "Rusty and Patchwork vehicles side by side", "Rusty and Patchwork",
             "Two worn finishes for machines that have seen some life.", cols=1),
    ]) + "\n</div>"))

    rows = [
        ("Clunker", "25 / 38", "350 cc single, worn out", "2", "&ndash;", "&ndash;", "The starter bike. Smokes. Slips through 1-block gaps"),
        ("Dirt bike", "28 / 44", "250 cc four-stroke single", "2", "&ndash;", "&ndash;", "Light, the best jumper. Slips through 1-block gaps"),
        ("Enduro", "35 / 53", "890 cc 270&deg; parallel twin", "2", "&ndash;", "&ndash;", "Heavy and planted, fastest on land. Slips through 1-block gaps"),
        ("Sport ATV", "27 / 42", "450 cc four-stroke single", "1", "&ndash;", "Light trailers", "Slides in hard turns, grips on ice"),
        ("Dune buggy", "29 / 45", "1600 cc air-cooled flat four", "2", "&ndash;", "Light trailers", "Light, loose tail, as fast on sand as on soil"),
        ("Sport UTV", "31 / 48", "1000 cc turbo twin, belt drive", "2", "6 slots", "Light, cargo", "Planted, long suspension, power slides, big flat jumps"),
        ("Utility UTV", "20 / 29", "900 cc three-cylinder diesel", "2", "24 slots", "Light, cargo", "Strong and sure-footed, low jumps"),
        ("Snowmobile", "34 / 53 on snow", "850 cc two-stroke twin", "2", "&ndash;", "Light trailers", "Fastest on snow, bites on ice, about 21 at most on soil"),
        ("Golf cart", "11 / 15", "Electric", "2", "6 slots", "Light trailers", "Soft and quiet, small hops, climbs 1-block steps"),
        ("Pickup", "27 / 40", "5-litre V8", "5", "32 slots", "Every trailer", "Long and heavy, hills hardly slow it, hardly jumps"),
        ("Trophy truck", "34 / 52", "7.4-litre race V8", "2", "8 slots", "&ndash;", "Fastest on four wheels, very long suspension, rear-wheel drive, big level landings"),
        ("Bulldozer", "8, about 5 at work", "13.6-litre diesel four", "1", "&ndash;", "Light, cargo", "On tracks, turns on the spot; cuts, pushes and fills. Does not jump"),
        ("Tractor", "9, 4 to 5 at work", "3.9-litre diesel four", "1", "&ndash;", "Every trailer, all implements", "Slow and strong, turns within six blocks. Does not jump"),
        ("Work boat", "16 / 22 on water", "Four-stroke outboard", "4", "24 slots", "&ndash;", "Open and roomy, needs half a block of water. Has its own trailer"),
        ("Jet ski", "21 / 30 on water", "Two-stroke twin", "2", "6 slots", "&ndash;", "Fast and nimble, steers only under throttle. Has its own trailer"),
    ]
    th = f"padding: 7px 10px; text-align: left; color: {DARK};"
    table = ('<table style="width: 100%; min-width: 680px; border-collapse: collapse; font-size: 0.95em;">\n<tbody>\n'
             '<tr>' + "".join(f'<th style="{th}">{n}</th>' for n in ("", "Blocks/s, boost", "Engine", "Seats", "Storage", "Tows", "Character")) + "</tr>\n"
             + "\n".join(f'<tr><td style="{TD_HEAD}">{r[0]}</td>' + "".join(f'<td style="{TD}">{c}</td>' for c in r[1:]) + "</tr>" for r in rows)
             + "\n</tbody>\n</table>\n"
             '<p style="margin: 10px 0 0; font-size: 0.9em; color: #6b6e62;">Light trailers are the utility, tool, sleeper and jet ski trailer; &quot;cargo&quot; stands for the cargo, boat and livestock trailer. Everything but the bikes needs more than a 1-block gap; the buggy, the UTVs and the golf cart need 2 blocks of width and height, the pickup, the trophy truck, the tractor and its implements 3, the bulldozer\'s blade 4.</p>')
    out.append(section("The vehicles", '<div style="padding: 16px 20px 10px; overflow-x: auto;">\n' + table + "\n</div>"))

    pre = "margin: 0; padding: 10px 12px; background: #f4f2e9; border: 1px solid #e3dfcf; border-radius: 8px; font-family: Consolas, monospace; font-size: 0.95em; line-height: 1.35;"
    recipes = ('<div style="display: flex; flex-wrap: wrap; gap: 12px; margin: 8px 0 6px;">'
               + "".join(f'<div style="flex: 1 1 120px;"><strong>{n}</strong><pre style="{pre}">{g}</pre></div>'
                         for n, g in [("Clunker", ". L I\nO R O\n4Y O 4Y"), ("Dirt bike", ". L .\nP G P\nP . P"), ("Enduro", ". L .\nS G S\nC G C"), ("Sport ATV", ". L .\nS G S\nS G S"),
                                      ("Dune buggy", "P L P\nS G S\nC G C"), ("Sport UTV", "2S L 2S\n G 2S G\n C  G C"), ("Utility UTV", "2S L 2S\n W G W\n C G C"),
                                      ("Snowmobile", ". L .\nS G S\nC C C"), ("Golf cart", "W L W\nM G M\nW . W"), ("Pickup", "3S L 3S\n3S 2G 3S\n C 2G C"), ("Trophy truck", "3S L 3S\n C G C\n G 3S G"),
                                      ("Bulldozer", "4S L 4S\n4S 2G 4S\n2C 2G 2C"), ("Tractor", " S L S\n2P G 2P\n C . C"), ("Plough", ". L .\nN P N\nP P P"),
                                      ("Seed drill", ". L .\n2W H 2W\nP N P"), ("Harvester", "2P L 2P\nCi H Ci\n2P N 2P"), ("Spreader", ". L .\nP Ho P\nN . N"),
                                      ("Sprayer", ". L .\nP Ba P\nN P N"), ("Mower", "2W L 2W\n P Ci P\n N 2W N"),
                                      ("Utility trailer", ". L .\nW W W\nN M N"), ("Cargo trailer", " P L P\n2W 2W 2W\n N P N"), ("Tool trailer", "P L P\nW W W\nN P N"), ("Sleeper trailer", " P L P\n2W B 2W\n N 2W N"), ("Travel trailer", "4P L 4P\n B H B\n N 8W N"),
                                      ("Work boat", ". L G\nP 4W P\nP P P"), ("Jet ski", " . L .\n S G S\n4Re 2Li 4Re"), ("Boat trailer", "Ci L Ci\nP P P\nN . N"),
                                      ("Jet ski trailer", ". L .\nP . P\nN . N"), ("Livestock trailer", " P L P\n2W 8D 2W\n N P N")])
               + "</div>")
    controls = [
        ("Place", "Right-click a block with the vehicle (it faces where you look)"),
        ("Ride", "Right-click the vehicle; the first one in drives"),
        ("Storage", "Right-click the bed, locker, basket, hatch or trailer box, standing next to it"),
        ("Fill up", "Right-click with a can of petrol, or the golf cart with a battery pack (only with Modern Power Tools)"),
        ("Hitch / unhitch", "Back up to a trailer: it couples by itself. U, or a right-click on the drawbar, hitches and unhitches"),
        ("Travel trailer", "Unhitch it on level ground to set it up; back up to it and press U to pack up"),
        ("Boats", "Back the trailer into the water, get in and reverse off. Drive up onto the trailer to load, or press U close to it"),
        ("Livestock trailer", "Right-click: gate down. Lead animals in, right-click the gate to close it. Gate down, right-click the trailer: one animal walks out"),
        ("Tool trailer", "Right-click it anywhere with a tool to put it away; right-click a tool with an empty hand to take it"),
        ("Sleep", "Right-click the sleeper trailer's cabin; the three bed slots have to be empty"),
        ("Throttle / brake, reverse", "W / S"),
        ("Steer", "A / D"),
        ("Boost", "Sprint + W"),
        ("Jump", "Tap Space, or hold it and let go"),
        ("In the air", "W tilts the nose down, S tilts it up"),
        ("Lights", "L: auto, on, off"),
        ("Bulldozer", "Space / Ctrl: blade up / down. R: hold the grade, then Space / Ctrl move it by half a block and the up / down arrows pick a slope. N: ripper"),
        ("Tractor", "Ctrl / Space: lower / raise the implement. R: hold the row; tap A or D to move one block over"),
        ("Get off / pick up", "Sneak / Shift + right-click an empty vehicle or trailer (empty its storage first)"),
    ]
    ctable = ('<table style="width: 100%; border-collapse: collapse; font-size: 0.95em;">\n<tbody>\n'
              + "\n".join(f'<tr><td style="{TD_HEAD.replace(" white-space: nowrap;", "")}">{a}</td><td style="{TD}">{b}</td></tr>' for a, b in controls) + "\n</tbody>\n</table>")
    out.append(section("Getting started", '<div style="padding: 16px 20px 10px;">\n'
                       '<div style="display: flex; flex-wrap: wrap; gap: 18px;">\n'
                       '<div style="flex: 1 1 calc(50% - 18px); min-width: 190px;">\n'
                       '<p style="margin: 0 0 6px;"><strong>From the start:</strong> every new player finds a Clunker parked next to them. The world creation screen has a tab to change that.</p>\n'
                       '<p style="margin: 0 0 6px;"><strong>Creative:</strong> open the "Modern Vehicles" tab.</p>\n'
                       '<p style="margin: 0 0 6px;"><strong>Survival:</strong> craft one in a 3&times;3 grid. The leather\'s colour picks the paint; plain leather gives red. Put cattail or papyrus tops there for Forest Camo, a rusty gear for Rusty, or any plank for Patchwork.</p>\n'
                       + recipes +
                       '\n<p style="margin: 0; font-size: 0.9em; color: #6b6e62;">L leather, G temporal gear, P iron plate, S steel plate (2S: two in one slot), C steel chain, W planks (2W: two in one slot), M copper, bronze or iron plate, N copper, bronze or iron nails and strips, B wooden bed, H chest, O copper plate, Y rusty gear, R rope, I stick, Ci iron chain, Ho hopper, Ba barrel, D dry grass, Re resin, Li linen; a number means that many in the slot</p>\n</div>\n'
                       '<div style="flex: 1 1 calc(50% - 18px); min-width: 190px;">\n' + ctable + "\n</div>\n</div>\n</div>"))

    out.append(section("Servers and other mods", '<div style="padding: 16px 20px 10px;">\n'
                       '<p style="margin: 0 0 10px;">Physics settings are in <code>ModConfig/modernvehicles.json</code>, which the server sends to every '
                       'player. They are set for the dirt bike and the others scale with it, so a faster dirt bike means a faster fleet. '
                       'Camera, sound and effects settings are in each player\'s own <code>ModConfig/modernvehicles-client.json</code>. If you just '
                       'want a fast way to travel, set <code>TerrainEffect</code> to 0 and every block rides like stone.</p>\n'
                       '<p style="margin: 0 0 6px;">You need no other mods. With <strong>Modern Power Tools</strong> the vehicles run on its petrol and battery packs, '
                       'and the tool trailer holds its tools. <code>FuelUse</code> and the world options set how much they burn, down to nothing. Slabs, including those from terrain slab mods, ride as gentle slopes.</p>\n</div>'))

    notes = [
        f"Built for Vintage Story 1.22. Version {e(ver)} is a pre-release for testers.",
        "The engine sounds are rendered with Engine Simulator by AngeTheGreat (MIT licence), including its exhaust impulse responses, and "
        "tone-matched to \"Quad - Accelerations\" by Joseph Sardin, BigSoundBank.com (CC0). ChatGPT helped review them.",
        "The garage and the vehicle and trailer portraits are renders of the game models. The other pictures are in-game screenshots with stand-in riders.",
    ] + ([f'Open source (<a style="color: #9a6f14; font-weight: 600;" href="{links}" target="_blank" rel="noopener">GitHub</a>): the code is GPL-3.0, and the models, textures, sounds and text are CC BY-SA 4.0. Third-party credits are in <code>CREDITS.md</code> inside the download.'] if links else [])
    # The strip of my other mods, the same on every page: written by more_mods.py in the Modern Power Tools repository
    #   python "../VS OPE/tools/moddb/more_mods.py" --page vehicles > docs/moddb/more-mods.html
    # Only its side margin is changed here, to line up with this page's sections.
    out.append(shared("more-mods.html").replace("margin: 20px 3%;", "margin: 20px 32px;"))
    out.append(f'<div style="{BOX}">\n<div style="{HEAD}">Notes and credits</div>\n<div style="padding: 16px 20px 10px;">\n' + ul(notes)
               + '\n</div>\n<p style="margin: 0 20px 16px; font-size: 0.95em;">Bug reports, opinions on the handling and videos of your best jumps are very welcome.</p>\n</div>')

    out.append(shared("ai-transparency.html"))
    out.append("</div>")
    return "\n".join(out) + "\n"


GITHUB = "https://github.com/jeffreyhockema/VS-ModernVehicles"
GITHUB_RAW = "https://raw.githubusercontent.com/jeffreyhockema/VS-ModernVehicles/main/"
SUMMARY = "Fifteen vehicles from dirt bike to bulldozer, tractor and boats, and a camper you can live in."
GALLERY = [  # the images for ModDB's own image gallery, in upload order, with their captions
    ("hero.jpg", "On land and on water"),
    ("04-ride-together.jpg", "Riding together"),
    ("43-bulldozer-mound.jpg", "The bulldozer pushing a mound"),
    ("44-bulldozer-bank.jpg", "Cutting into a high bank"),
    ("45-bulldozer-trees.jpg", "Small trees tip over"),
    ("46-bulldozer-ripper.jpg", "The ripper breaks soft rock"),
    ("47-plough.jpg", "Ploughing"),
    ("48-seed-drill.jpg", "Sowing"),
    ("49-harvester.jpg", "Harvesting rye"),
    ("50-spreader.jpg", "Spreading fertiliser"),
    ("51-sprayer.jpg", "Watering"),
    ("52-mower.jpg", "Mowing"),
    ("21-towing.jpg", "The utility UTV with the cargo trailer"),
    ("31-camp.jpg", "The pickup with the travel trailer"),
    ("54-workboat.jpg", "The work boat"),
    ("55-jetski.jpg", "The jet ski"),
    ("56-launch.jpg", "Launching the work boat"),
    ("57-livestock.jpg", "Loading the livestock trailer"),
    ("22-snow.jpg", "The snowmobile in its element"),
    ("23-sand.jpg", "The dune buggy on sand"),
    ("24-night.jpg", "Headlights at night"),
    ("53-finishes.jpg", "The Rusty and Patchwork finishes"),
    ("10-lineup.jpg", "The garage (render)"),
    ("26-clunker.jpg", "The clunker (render)"),
    ("27-pickup.jpg", "The pickup (render)"),
    ("60-trophytruck.jpg", "The trophy truck (render)"),
    ("41-bulldozer.jpg", "The bulldozer (render)"),
    ("42-tractor.jpg", "The tractor (render)"),
    ("62-motorboat.jpg", "The work boat (render)"),
    ("63-jetski.jpg", "The jet ski (render)"),
    ("39-traveltrailer-camp.jpg", "The travel trailer, set up"),
    ("40-traveltrailer-inside.jpg", "Inside the travel trailer"),
    ("30-tooltrailer.jpg", "The tool trailer (render)"),
    ("11-dirtbike.jpg", "The dirt bike (render)"),
    ("12-enduro.jpg", "The enduro (render)"),
    ("13-atv.jpg", "The sport ATV (render)"),
    ("16-buggy.jpg", "The dune buggy (render)"),
    ("14-utv.jpg", "The sport UTV (render)"),
    ("17-farmutv.jpg", "The utility UTV (render)"),
    ("18-snowmobile.jpg", "The snowmobile (render)"),
    ("15-golfcart.jpg", "The golf cart (render)"),
    ("19-trailer.jpg", "The utility trailer (render)"),
    ("20-cargotrailer.jpg", "The cargo trailer (render)"),
    ("25-sleepertrailer.jpg", "The sleeper trailer (render)"),
    ("58-colours.jpg", "Ten colours"),
]


def preview_page(desc):
    """docs/moddb/index.html: the description as ModDB shows it, with the summary, a copy button and the gallery list."""
    gal = "\n".join(f'<li><a href="img/{f}" target="_blank"><img src="img/{f}" alt="" loading="lazy"></a><span>{e(c)}</span></li>' for f, c in GALLERY)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Modern Vehicles ModDB Page</title>
<link rel="artifact-thumbnail" href="img/hero.jpg">
<style>
  :root {{ color-scheme: light; }}
  body {{ margin: 0; background: #ecebe4; color: #23251f; font-family: Inter, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; }}
  .kit {{ max-width: 1080px; margin: 0 auto; padding: 22px 16px 10px; }}
  .kit h1 {{ font-size: 1.15rem; margin: 0 0 4px; }}
  .kit p {{ margin: 0 0 12px; font-size: 0.92rem; color: #4b4e44; line-height: 1.5; }}
  .row {{ display: flex; flex-wrap: wrap; gap: 10px; align-items: center; margin: 0 0 12px; }}
  .summary {{ flex: 1 1 420px; background: #fbfaf5; border: 1px solid #dcd8c8; border-radius: 10px; padding: 9px 12px; font-size: 0.95rem; }}
  input {{ flex: 1 1 420px; font: inherit; font-size: 0.9rem; padding: 9px 12px; border: 1px solid #dcd8c8; border-radius: 10px; background: #fff; }}
  button {{ font: inherit; font-weight: 700; font-size: 0.9rem; padding: 9px 16px; border-radius: 10px; border: 1px solid #c99a3c; background: #d9a84a; color: #22261f; cursor: pointer; }}
  button:focus-visible, input:focus-visible {{ outline: 3px solid #22261f; outline-offset: 2px; }}
  .note {{ font-size: 0.85rem; color: #6b6e62; min-height: 1.2em; }}
  .page {{ padding: 6px 16px 30px; }}
  details {{ max-width: 1080px; margin: 0 auto 40px; padding: 0 16px; }}
  summary {{ cursor: pointer; font-weight: 700; margin: 0 0 10px; }}
  ol {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 12px; padding: 0; list-style: none; counter-reset: g; }}
  ol li {{ counter-increment: g; font-size: 0.85rem; }}
  ol li img {{ display: block; width: 100%; border-radius: 8px; }}
  ol li span::before {{ content: counter(g) ". "; font-weight: 700; }}
</style>
</head>
<body>
<div class="kit">
  <h1>Modern Vehicles: the ModDB page</h1>
  <p>Below is the description exactly as it goes into ModDB's HTML editor, laid out like the Modern Arsenal page. The copied
  HTML loads its images from the address below (the GitHub repository); the same text is in docs/moddb-description.html.</p>
  <div class="row"><div class="summary" id="sum">{e(SUMMARY)}</div><button type="button" id="copySum">Copy summary</button></div>
  <div class="row"><input id="base" type="url" value="{GITHUB_RAW}docs/moddb/img/" placeholder="Public address of the img folder, e.g. https://example.org/dirtbike/img/" aria-label="Public address of the image folder"><button type="button" id="copyDesc">Copy description HTML</button></div>
  <div class="note" id="note" role="status"></div>
</div>
<div class="page" id="desc">
{desc}</div>
<details>
<summary>Gallery uploads, in order ({len(GALLERY)} images, 1280&times;720; the hero is 1280&times;540)</summary>
<ol>
{gal}
</ol>
</details>
<script>
const note = document.getElementById('note');
async function put(text, what) {{
  try {{ await navigator.clipboard.writeText(text); note.textContent = what + ' copied.'; }}
  catch (err) {{ note.textContent = 'The browser blocked the clipboard: select the text and copy it by hand.'; }}
}}
document.getElementById('copySum').addEventListener('click', () => put(document.getElementById('sum').textContent, 'Summary'));
document.getElementById('copyDesc').addEventListener('click', () => {{
  let base = document.getElementById('base').value.trim();
  if (!base) {{ note.textContent = 'Paste the public address of the img folder first; without it ModDB shows no images.'; return; }}
  if (!base.endsWith('/')) base += '/';
  put(document.getElementById('desc').innerHTML.trim().split('src="img/').join('src="' + base), 'Description HTML');
}});
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--img-base", default=GITHUB_RAW + "docs/moddb/img/", help="the public folder of docs/moddb/img (trailing slash)")
    ap.add_argument("--links", default=GITHUB, help="the public repository, for the guide / changelog / bug buttons ('' for none)")
    ap.add_argument("--out", default=os.path.join(REPO, "docs", "moddb-description.html"))
    a = ap.parse_args()
    links = a.links.rstrip("/") if a.links else None
    s = build(a.img_base, links)
    with open(a.out, "w", encoding="utf-8", newline="\n") as f:
        f.write(s)
    print(a.out, len(s), "chars")
    page = os.path.join(REPO, "docs", "moddb", "index.html")
    with open(page, "w", encoding="utf-8", newline="\n") as f:
        f.write(preview_page(build("img/", links)))
    print(page)


if __name__ == "__main__":
    main()
