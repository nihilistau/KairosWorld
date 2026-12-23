"""Ensuite: dark stone, a steaming shower behind black-edged glass, a floating timber vanity, the
houses across the way through a tall wet window."""

from kw3d import tex
from kw3d.bedding import Eye
from kw3d.core import *
from kw3d.fixtures import *
from kw3d.outlook import card
from kw3d.props import *

W, D, H = 3.4, 4.8, 2.6
HERO = ((0.175, -2.31, 1.09), (0.175, 2.4, 1.09), 40.35, (-0.0664, -0.0117))
WARM = (1.0, 0.83, 0.70)      # softer than the lamps elsewhere
PEACH = (1.0, 0.75, 0.62)     # the strip lights
GX, GY = 0.25, 0.80          # the shower's side glass (x) and front glass (y)
TOP = 2.41                   # of the glass
NICHE = (0.775, 2.17, 1.038, 1.354)
MIRROR = (-0.30, 1.565, 1.11, 1.91)
# how light the painter saw the steam, every 40 pixels from (640, 60); nudged where the wall behind is darker or lighter than his
STEAM = [(33, 33, 34, 35, 37, 42, 52, 58, 35, 30, 30), (33, 33, 32, 34, 42, 52, 63, 59, 41, 34, 30), (34, 35, 33, 36, 42, 57, 73, 67, 49, 36, 34), (38, 37, 35, 43, 52, 77, 93, 95, 63, 50, 43),
         (40, 42, 43, 45, 51, 61, 74, 81, 74, 58, 39), (40, 47, 55, 58, 69, 61, 62, 66, 82, 69, 51), (44, 45, 49, 52, 66, 62, 55, 52, 81, 88, 65), (69, 64, 73, 49, 57, 60, 59, 57, 84, 86, 74),
         (63, 78, 81, 51, 56, 53, 64, 60, 79, 67, 73), (81, 87, 93, 70, 62, 61, 87, 90, 88, 80, 70), (109, 95, 100, 87, 69, 64, 92, 100, 94, 91, 70), (124, 129, 131, 88, 71, 82, 98, 103, 93, 78, 74),
         (114, 125, 133, 77, 73, 79, 103, 110, 87, 83, 98), (102, 115, 122, 72, 70, 76, 98, 104, 85, 80, 90)]


def materials():
    wall = mat("tile-wall", (1, 1, 1), 0.55, image=slate_tiles((0.375, 0.366, 0.360), 2, 4, 6, grout=(0.27, 0.256, 0.262), gap=6, rough=0.24, cracks=70, crack=(0.58, 0.54, 0.53)))
    floor = mat("tile-floor", (1, 1, 1), 0.42, image=slate_tiles((0.36, 0.340, 0.335), 2, 3, 9, grout=(0.24, 0.225, 0.23), rough=0.12, cracks=520, crack=(0.95, 0.86, 0.84), angle=0.3, level=.35),
                fx="wet", wet=0.62, wetblur=2.6, ripple=0.0)
    mirror_only(floor)
    return wall, floor


def shower(wall):
    """Glass on two sides, rain head, hand shower, valve, lit niche and the bench beside it."""
    bm = satin()
    x1 = W / 2
    # tray: a slab a little above the floor, channel drains along both sides, black sill
    tray = mat("tray", (1, 1, 1), 0.45, image=slate_tiles((0.335, 0.312, 0.306), 1, 1, 15, 1024, gap=0, rough=0.16, cracks=420, crack=(0.95, 0.86, 0.82), angle=0.2, vary=0, level=.35))
    map_uv(box("tray", (x1 - GX, D / 2 - GY, 0.022), ((x1 + GX) / 2, (D / 2 + GY) / 2, 0), tray, base=True), 0.55)
    dark = mat("drain", (0.12, 0.115, 0.12), 0.5)
    for x, a, b in ((GX + .21, GY + .12, D / 2 - .02), (x1 - .14, GY + .03, D / 2 - .02), (x1 - .105, GY + .03, D / 2 - .02)):
        box("drain", (.007, b - a, .004), (x, (a + b) / 2, .0225), dark)
    box("drain", (.22, .007, .004), (GX + .32, GY + .12, .0225), dark)
    box("sill-front", (x1 - GX + .02, .03, .030), ((x1 + GX) / 2, GY, 0), bm, .004, base=True)
    foot, back = (GX + .010, GY - .006), (GX - .028, D / 2)          # the side glass stands a hair askew to the room
    lean = math.degrees(math.atan2(foot[0] - back[0], back[1] - foot[1]))
    side = lambda name, wide, tall, z, m: move(box(name, (wide, D / 2 - GY, tall), (0, (D / 2 - GY) / 2, z), m, .003, base=True), (*foot, 0), lean)
    side("sill-side", .020, .030, 0, dark)
    pane("glass-side", [(*back, .03), (*foot, .03), (*foot, TOP), (*back, TOP)], 0.05)
    pane("glass-front", [(GX, GY, .04), (x1, GY, .04), (x1, GY, TOP), (GX, GY, TOP)], 0.045)
    edge = mat("glass-edge", (0.42, 0.42, 0.45), 0.25)
    box("glass-edge", (.012, .008, TOP - .04), (foot[0] - .010, foot[1], .04), edge, .002, base=True)
    box("glass-post", (.012, .012, TOP - .03), (back[0] + .004, D / 2 - .012, .03), bm, .003, base=True)
    side("glass-rail", .010, .010, TOP - .010, bm)
    box("wall-post", (.020, .018, H), (x1 - .009, .525, 0), bm, .004, base=True)

    catch_light([(GX, GY - .015, .031), (x1, GY - .015, .031)], .005, (0.40, 0.38, 0.38))
    catch_light([(foot[0], foot[1] - .008, .04), (foot[0], foot[1] - .008, TOP)], .0055, (0.92, 0.88, 0.88))
    side("sill-gleam", .003, .003, .030, mat("sill-gleam", (0.30, 0.28, 0.28), 0.4, emit=SHEEN, emit_strength=.07))
    move(mixer_plate(m=mat("mixer", (0.075, 0.072, 0.076), 0.4)), (1.015, D / 2, 1.015))
    metal = [*move(rain_shower(0.555, 0.31, 0.09), (x1 - .001, 1.50, 2.27)), *move(hand_shower(), (x1 - .001, 1.60, .955))]

    # the niche, with its strip light under the top edge
    a, b, z0, z1 = NICHE
    dp = .105
    lining = [reveal("x", x1, (a, b), (z0, z1), dp, wall)]
    lining.append(mesh_obj("niche-back", [(x1 + dp, b, z0), (x1 + dp, a, z0), (x1 + dp, a, z1), (x1 + dp, b, z1)], [(0, 1, 2, 3)], wall))
    ghost(lining, False)
    for o in lining:
        map_uv(o, 1 / 2.4, (0.3, 0.1))
    rim = mat("niche-rim", (0.10, 0.095, 0.10), 0.4, 0.4)
    for sz, at in (((.008, b - a + .02, .008), (x1 - .002, (a + b) / 2, z0)), ((.008, b - a + .02, .008), (x1 - .002, (a + b) / 2, z1)),
                   ((.008, .008, z1 - z0), (x1 - .002, a, (z0 + z1) / 2)), ((.008, .008, z1 - z0), (x1 - .002, b, (z0 + z1) / 2))):
        box("niche-rim", sz, at, rim, .002)
    strip("niche-led", (.014, b - a - .05, .008), (x1 + .022, (a + b) / 2, z1 - .010), (1.0, 0.80, 0.67), 1.1)
    strip_light("niche-light", (x1 + .03, a + .03, z1 - .02), (x1 + .03, b - .03, z1 - .02), (x1 + .06, (a + b) / 2, z0), .36, PEACH)
    move(bottle(.034, .205, pump=True, shine=.28), (x1 + .052, 1.70, z0 + .001), 200)
    move(bottle(.022, .10, shine=.28), (x1 + .045, 1.535, z0 + .001))
    move(bottle(.040, .185, (.075, .07, .072), pump=True, shine=.28), (x1 + .055, 1.42, z0 + .001), 170)

    bench = mat("bench", (1, 1, 1), 0.45, image=slate_tiles((0.36, 0.335, 0.335), 1, 1, 25, 1024, gap=0, rough=0.16, cracks=260, crack=(0.90, 0.82, 0.78), angle=0.9, vary=0))
    map_uv(box("bench", (.115, 0.47, .335), (x1 - .0525, .555, 0), bench, .026, 5, base=True), 0.9)
    bx = x1 - .110
    rim = [(bx + .007, .78, .328), (bx + .007, .70, .328), (bx + .007, .345, .328), (bx + .014, .328, .328), (bx + .04, .325, .328), (x1, .325, .328)]
    tube("bench-rim", rim, .0035, mat("bench-rim", (0.62, 0.59, 0.60), 0.4, emit=SHEEN, emit_strength=.10), 6)
    return metal


def vanity(eye):
    """Timber drawers hung on the left wall, stone top, black basin, wall tap, bottles and a sprig."""
    x0, x1 = -W / 2, -1.210
    ya, yb = -0.247, 1.244
    za, zb = 0.335, 0.780
    dark = mat("vanity-gap", (0.03, 0.028, 0.03), 0.8)
    wood = mat("vanity-timber", (1, 1, 1), 0.5, image=tex.wood((0.32, 0.27, 0.25), 0.62, 14, 1024, 12))
    end = mat("vanity-end", (1, 1, 1), 0.55, image=tex.wood((0.185, 0.165, 0.165), 0.6, 15, 1024, 40))
    top = mat("vanity-top", (1, 1, 1), 0.35, image=tex.stone((0.30, 0.28, 0.28), (0.62, 0.58, 0.56), 18, 1024, 0.3, 0.12))
    box("vanity-carcass", (x1 - x0 - .03, yb - ya - .02, zb - za - .03), ((x0 + x1) / 2 - .015, (ya + yb) / 2, za + .004), dark, base=True)
    for y in (ya, yb):
        map_uv(box("vanity-end", (x1 - x0, .020, zb - za - .026), ((x0 + x1) / 2, y + (.01 if y == ya else -.01), za), end, .002, base=True), 1.4)
    map_uv(box("vanity-floor", (x1 - x0 - .01, yb - ya - .02, .016), ((x0 + x1) / 2, (ya + yb) / 2, za), end, base=True), 1.4)
    cut = eye.on(253, 530, x=x1)[1]
    for a, b in ((ya + .022, cut - .002), (cut + .002, yb - .022)):
        for z0, z1 in ((za, 0.535), (0.557, 0.738)):
            o = map_uv(box("drawer", (.022, b - a, z1 - z0), (x1 - .011, (a + b) / 2, (z0 + z1) / 2), wood, .003), 1.5)
            l = o.data.uv_layers["UVMap"].data       # the grain runs along the drawer
            for p in o.data.polygons:
                for i in p.loop_indices:
                    u, v = l[i].uv
                    l[i].uv = (v + .37 * z0 * 9, u * .6) if abs(p.normal.x) > .5 else (u, v)
    map_uv(box("vanity-top", (x1 - x0 + .012, yb - ya + .02, .030), ((x0 + x1) / 2 + .006, (ya + yb) / 2, zb - .03), top, .004, 3, base=True), 1.0)

    tx = x1 + .012
    catch_light([(x0, ya - .01, zb), (tx, ya - .01, zb), (tx, yb + .01, zb)], .0045, (0.66, 0.62, 0.61))
    catch_light([(tx - .012, ya, za + .01), (tx - .012, ya, zb - .035)], .0035, (0.42, 0.37, 0.35))
    for z in (.536, .738):
        catch_light([(x1 + .001, ya + .022, z), (x1 + .001, yb - .022, z)], .003, (0.42, 0.37, 0.35))
    move(vessel_basin(.345, .545, .105, r=.010, lip=(.80, .74, .73)), (-1.503, .605, zb))
    tap = [o for o in move(wall_tap(), (x0, .60, 1.005)) if not o.name.startswith("glint")]
    at = lambda px, py: tuple(eye.on(px, py, z=zb))
    vx, vy = at(2, 481)[:2]
    move(lathe("vase", [(0, 0), (.036, 0), (.043, .006), (.044, .10), (.040, .118), (.030, .125), (.026, .124), (.030, .11), (.030, .05), (0, .05)], (0, 0, 0),
               mat("vase", (0.055, 0.052, 0.058), 0.3), 32), (vx, vy, zb))
    move(sprig(h=.21, stems=7, seed=4, color=(0.52, 0.52, 0.44)), (vx, vy, zb + .10))
    move(bottle(.029, .135, label=(0.17, 0.155, 0.155), shine=.28), at(39.5, 470), 60)
    move(bottle(.025, .150, (0.34, 0.325, 0.345), pump=True, cap=(.22, .20, .205), shine=.28), at(273.5, 431), 60)
    for y, r, h in ((1.00, .020, .045), (.945, .017, .055), (1.045, .016, .038)):
        move(candle_jar(r, h), (-1.60, y, zb))
    patch(eye, [(262, 446), (350, 434), (352, 428), (268, 430)], (.86, .75, .78), .22, (.4, .1, .2, .2), z=zb + .0008)      # the window and the strip, in the stone
    patch(eye, [(20, 738), (270, 738), (350, 588), (238, 600)], (.07, .065, .08), .45, (.2, .5, .3, .1), z=.0045)      # the dark under the cabinet
    return tap


def mirror(wall, eye):
    """A true mirror: what it shows is built behind it, back to front."""
    a, b, z0, z1 = MIRROR
    x = -W / 2 + .035
    fr = mat("mirror-frame", (0.045, 0.045, 0.05), 0.35, 0.4)
    for sz, at in (((.035, b - a, .010), (x - .017, (a + b) / 2, z0)), ((.035, b - a, .010), (x - .017, (a + b) / 2, z1)),
                   ((.035, .010, z1 - z0), (x - .017, a, (z0 + z1) / 2)), ((.035, .010, z1 - z0), (x - .017, b, (z0 + z1) / 2))):
        box("mirror-frame", sz, at, fr, .002)
    catch_light([(x + .001, a, z1 + .004), (x + .001, b, z1 + .004), (x + .001, b, z0)], .003, (0.55, 0.46, 0.42))
    g = pane("mirror-glass", [(x - .004, a, z0), (x - .004, b, z0), (x - .004, b, z1), (x - .004, a, z1)], 0.10, (0.30, 0.31, 0.36))
    strip("mirror-led", (.006, b - a - .06, .008), (x - .024, (a + b) / 2, z0 - .010), (1.0, 0.82, 0.70), 1.3)
    lx = -W / 2 + .025
    strip_light("mirror-down", (lx, a, z0 - .012), (lx, b, z0 - .012), (-W / 2, (a + b) / 2, z0 - .12), 4.4, (1.0, .81, .69))
    strip_light("mirror-up", (lx, a, z1 + .012), (lx, b, z1 + .012), (-W / 2, (a + b) / 2, z1 + .12), 1.0, (1.0, .80, .68))
    # the reflected room: the window next to the corner, then tiled wall
    edge = -W / 2 - 0.93
    y = D / 2 - .001
    seen = mat("mirror-wall", (1, 1, 1), 0.9, image=tex.tiles((0.27, 0.255, 0.265), 2, 4, 6, 1024, grout=(0.17, 0.16, 0.165), gap=3, vary=0.05, veins=0.1, bevel=0.1))
    o = mesh_obj("mirror-back", [(edge - 3.6, y, 0), (edge, y, 0), (edge, y, H), (edge - 3.6, y, H)], [(0, 1, 2, 3)], seen)
    tag(map_uv(o, 1 / 2.4, (edge - .07, 0)), part="vista")
    dark = mat("mirror-window-frame", (0.06, 0.06, 0.07), 0.6)
    lite = mat("mirror-window-lip", (0.36, 0.34, 0.42), 0.6)
    tag(box("mirror-post", (.10, .06, H), (edge - .02, y - .03, H / 2), dark), part="vista")
    tag(box("mirror-lip", (.035, .05, H), (edge + .045, y - .02, H / 2), lite, .006), part="vista")
    g = mesh_obj("mirror-rain", [(edge, y, 0), (-W / 2, y, 0), (-W / 2, y, H), (edge, y, H)], [(0, 1, 2, 3)], rain_glass(), [(0, 0), (.93, 0), (.93, H), (0, H)])
    g.visible_shadow = g.visible_diffuse = False
    tag(g, light="none", fx="rainglass", part="vista")
    card(HERO, (-60, 40, 330, 420), 6.4, houses_night((-60, 40, 330, 420), 1.0, 5.0, 0.70, lamps=((180, 290, 7, .95), (170, 300, 5, .6), (196, 282, 4, .5), (234, 262, 4, .35))), "mirror-outside")
    beads(eye, (147, 40, 262, 350), 12, 900, (.50, .49, .57), 9, y=y - .004)
    s = steam(1.9, 1.7, (edge - 1.0, y - .3, .85), 0.80, "#8a8286", 3)
    tag(s, part="vista")


def build():
    ambient((0.262, 0.274, 0.270), 1.0)
    eye = Eye(HERO)
    wall, floor = materials()
    ceil = mat("ceiling", (0.36, 0.35, 0.375), 0.95)
    wx = (-1.69, -0.248)
    a, b, z0, z1 = NICHE
    shell = room_shell(W, D, H, wall, floor, ceil, back=[(*wx, 0.0, H)], right=[NICHE], left=[MIRROR])
    by = {o.name: o for o in shell}
    map_uv(by["wall-back"], 1 / 2.4, (1.01, 0)); map_uv(by["wall-right"], 1 / 2.4, (1.035, 0)); map_uv(by["wall-left"], 1 / 2.4, (1.70, 0))
    map_uv(by["wall-front"], 1 / 2.4, (1.01, 0)); map_uv(by["floor"], (1 / 2.4, 1 / 2.07), (-.585, 2.4))

    move(window(wx[1] - wx[0], H, 1, frame=0.042, depth=0.10, material=mat("window-frame-soft", (0.135, 0.13, 0.15), 0.45),
                glass=mat("rain-glass-soft", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=.5)), ((wx[0] + wx[1]) / 2, D / 2 + .035, 0))
    finer_rain(1.5)
    blind = mat("blind", (0.11, 0.105, 0.125), 0.8)
    box("blind", (wx[1] - wx[0] - .10, .05, .085), ((wx[0] + wx[1]) / 2, D / 2 + .09, H - .10), blind, .006)
    pale = mat("sill-pale", (0.50, 0.475, 0.52), 0.4, emit=(.92, .85, .93), emit_strength=.085)
    for z, h, out in ((.004, .030, .014), (.040, .040, .004)):
        box("window-sill", (wx[1] - wx[0] - .02, .03, h), ((wx[0] + wx[1]) / 2, D / 2 - out + .015, z), pale, .004, base=True)
    card(HERO, (150, -200, 900, 760), 7.6, houses_night((150, -200, 900, 760), soft=.4), "houses", 0.92)

    beads(eye, (353, 66, 627, 560), y=D / 2 - .001)
    metal = shower(wall) + vanity(eye)
    burnish(metal, HERO, "satin-metal", brass_seen(base=(.060, .056, .060), tint=(.62, .60, .64)))
    mirror(wall, eye)

    # hanging bar light over the mirror, on two rods
    bx, y0, y1, z = -1.525, .39, 1.13, 1.955
    bm = black_metal()
    box("bar", (.048, y1 - y0, .050), (bx, (y0 + y1) / 2, z + .012), bm, .003)
    strip("bar-led", (.034, y1 - y0 - .03, .006), (bx, (y0 + y1) / 2, z - .014), (1.0, 0.80, 0.70), 1.7)
    for y in (y0 + .22, y1 - .22):
        tube("bar-rod", [(bx, y, z + .03), (bx, y, H)], .0045, bm, 8, False)
    strip_light("bar-light", (bx, y0 + .02, z - .02), (bx, y1 - .02, z - .02), (bx + .1, (y0 + y1) / 2, 0), 3.0, PEACH)
    strip_light("bar-wash", (bx - .02, y0, z - .02), (bx - .02, y1, z - .02), (-W / 2 + .02, (y0 + y1) / 2, z - .16), 7.5, (1.0, .80, .68))
    # violet cove along the ceiling
    strip("cove", (.014, D - .05, .010), (-W / 2 + .012, 0, H - .012), (0.78, 0.66, 0.98), 1.6)
    strip_light("cove-light", (-W / 2 + .05, -1.0, H - .03), (-W / 2 + .05, D / 2 - .1, H - .03), (-W / 2 + .02, .9, 1.6), 1.0, (0.60, 0.48, 0.92))
    area("ceiling-bounce", (-.45, 0.6, H - .06), (-.45, 0.6, H), (0.88, 0.88, 0.96), 17, (1.6, 3.2))
    area("room-fill", (0.8, -0.8, 2.3), (-0.9, 0.4, 0.6), (1.0, 0.95, 0.90), 4, (1.0, 1.0))

    downlight((1.03, 1.97, H), WARM, 260, 62, glow_strength=6.0, look=(1.0, 1.80, 0))
    light_shaft(1.35, 1.6, (1.03, 1.97, H - .01), (.62, .53, .48), .30, .18)
    downlight((1.03, 0.35, H), WARM, 3.0, 90, glow_strength=2.5)
    downlight((-0.3, -1.3, H), WARM, 5, 100, glow_strength=2.5)

    spot("shower-side", (1.36, 1.57, 2.56), (1.7, 1.48, 1.55), WARM, 6, 78, 1.0, .02)       # past the head, so only the arm draws its shadow
    spot("shower-low", (1.0, .95, 2.4), (1.7, 1.30, .65), WARM, 85, 60, 1.0, .06)
    spot("vanity-end", (-.9, -2.0, 2.2), (-1.35, -.41, .6), (1.0, 0.92, 0.88), 14, 60, 1.0, .1)

    # steam in the shower, over the glass and across the floor
    drawn_steam(eye, (600, 20, 1080, 620), STEAM, 52, 168, (.62, .53, .535), y=D / 2 - .003)
    steam(1.60, 2.0, (0.93, 2.36, 0.0), 0.08, "#8f8482", 1, soft=.45)
    steam(1.40, 1.3, (1.02, 1.20, 0.03), 0.16, "#8d8280", 5, soft=.6)
    steam(1.60, 1.4, (0.05, 2.20, 0.0), 0.14, "#7a7078", 6, soft=.5)
    # light laid where the painting shows it: the pool in the tray, the wall over the niche, the lamp in the tiles, the wet floor by the window
    patch(eye, (770, 583, 1035, 672), (.84, .72, .665), .30, (.5, .5, .45, .45), z=.0235)
    patch(eye, [(1046, 262), (1196, 235), (1180, 20), (1046, 60)], (.66, .56, .52), .20, (.45, .5, .4, .5), .15, x=W / 2 - .002)
    patch(eye, [(1037, 566), (1195, 675), (1195, 380), (1037, 290)], (.60, .52, .52), .62, (.005, .9, .7, .15), .25, 5, x=W / 2 - .004)      # the steam against the right wall, and along the tray's back
    patch(eye, (758, 566, 1036, 612), (.62, .53, .52), .50, (.1, .05, .02, .9), .2, 6, z=.024)
    patch(eye, [(1183, 583), (1212, 583), (1290, 622), (1250, 622)], (.80, .70, .67), .34, (.1, .1, .1, .1), z=.3358)      # the bench top
    patch(eye, (864, 80, 880, 90), (.62, .56, .57), .60, (.35, .35, .35, .35), y=D / 2 - .002)
    patch(eye, (300, 600, 770, 760), (.85, .72, .69), .13, (.35, .2, .4, .1), .2, 8, z=.0025)
    patch(eye, (345, 574, 632, 650), (.80, .72, .84), .24, (.3, .06, .03, .75), .15, z=.003)

    patch(eye, [(262, 432), (335, 432), (335, 70), (262, 160)], (.62, .58, .72), .10, (.1, .1, .3, .2), x=-W / 2 + .003)      # the window on the wall beside it
    patch(eye, [(-20, 334), (128, 335), (128, 175), (-20, 120)], (.50, .47, .475), .20, (.02, .35, .5, .1), .3, 7, x=-W / 2 + .0325)      # steam in the mirror

    # the floor's joints and veins, ruled where the painting has them
    joint = mat("floor-joint", (0.15, 0.138, 0.145), 0.8)
    for y in (eye.on(400, 611, z=0)[1], eye.on(400, 667, z=0)[1]):
        tag(mesh_obj("floor-joint", [(-1.68, y - .005, .002), (.21, y - .005, .002), (.21, y + .005, .002), (-1.68, y + .005, .002)], [(0, 1, 2, 3)], joint), part="vista")
    veins(eye, (150, 576, 740, 735), 230, (.66, .57, .56), 6, z=.004)
    veins(eye, (800, 577, 1090, 662), 150, (.80, .68, .62), 7, z=.0245)

    # behind the painter: the way to the bedroom, the loo, towels
    move(door(0.80), (W / 2, -1.92, 0), -90)
    move(toilet(), (W / 2, -1.02, 0), -90)
    rail = tube("rail", [(0, 0, 0), (.62, 0, 0)], .010, bm, 12, False)
    ends = [tube("rail-end", [(x, 0, 0), (x, .07, 0)], .008, bm, 10, False) for x in (.02, .60)]
    tw = hung_towel(.44, .60, .50, .010, seed=3)
    move([rail, *ends], (-.70, -D / 2 + .07, 1.25), 180); move(tw, (-1.01, -D / 2 + .07, 1.25), 180)

    area("window-light", (-.85, D / 2 - .07, 1.65), (-.80, 0, 1.0), (0.70, 0.67, 0.82), 21, (1.1, 1.6))
    spot("window-floor", (-.95, 2.30, 2.45), (-1.02, 1.45, 0), (0.86, 0.82, 0.92), 230, 56, 1.0, .7)
    hero(*HERO)
    someone("vanity", (-.92, .78, 0), (-1.7, .66), "stand", ("getting ready", "brushing teeth", "washing face", "mirror", "makeup", "hair"))
    someone("shower", (0.92, 1.62, .022), (0.2, -1.5), "stand", ("shower", "showering", "washing"))
    someone("window", (-.45, 1.75, 0), (-.9, 4), "stand", ("looking out", "rain", "towel", "drying off"))
    return {"probe": [0.2, 1.3, -0.4], "look": {"ink": 0.5, "bloom": 0.5}, "limits": {"yaw": 0.2, "left": 0.35}, "key": {"power": 1.3}}
