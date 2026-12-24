"""Ensuite: dark stone, a steaming shower behind black-edged glass, a floating timber vanity, the
houses across the way through a tall wet window."""

from kw3d import tex
from kw3d.bedding import Eye
from kw3d.core import *
from kw3d.drawn import *
from kw3d.fixtures import *
from kw3d.outlook import card
from kw3d.props import *
from places._ensuite_things import *

W, D, H = 3.4, 4.8, 2.6
HERO = ((0.175, -2.31, 1.09), (0.175, 2.4, 1.09), 40.35, (-0.0664, -0.0117))
WARM = (1.0, 0.83, 0.70)      # softer than the lamps elsewhere
PEACH = (1.0, 0.75, 0.62)     # the strip lights
GX, GY = 0.25, 0.80          # the shower's side glass (x) and front glass (y)
TOP = 2.41                   # of the glass
NICHE = (0.775, 2.17, 1.038, 1.354)
MIRROR = (-0.30, 1.565, 1.11, 1.91)
DOOR = -1.92                 # to the bedroom, along the right wall behind the painter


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
    front = pane("glass-front", [(GX, GY, .04), (x1, GY, .04), (x1, GY, TOP), (GX, GY, TOP)], 0.045)
    knob = [lathe("glass-knob", [(0, 0), (.016, 0), (.016, .016), (0, .016)], (x1 - .10, GY + e * .002, 1.02), bm, 20, rot=(e * 90, 0, 0)) for e in (-1, 1)]
    movable([front, *knob], "slider-shower", "slide", (GX, GY, 0), -.92, "x")
    edge = mat("glass-edge", (0.42, 0.42, 0.45), 0.25)
    box("glass-edge", (.012, .008, TOP - .04), (foot[0] - .010, foot[1], .04), edge, .002, base=True)
    box("glass-post", (.012, .012, TOP - .03), (back[0] + .004, D / 2 - .012, .03), bm, .003, base=True)
    side("glass-rail", .010, .010, TOP - .010, bm)
    box("wall-post", (.020, .018, H - .40), (x1 - .009, .525, .40), bm, .004, base=True)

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
    strip_light("niche-light", (x1 + .03, a + .03, z1 - .02), (x1 + .03, b - .03, z1 - .02), (x1 + .06, (a + b) / 2, z0), .62, PEACH)
    move(bottle(.034, .205, pump=True, shine=.5), (x1 + .052, 1.615, z0 + .001), 200)
    move(bottle(.022, .10, shine=.4), (x1 + .045, 1.44, z0 + .001))
    move(bottle(.040, .185, (.075, .07, .072), pump=True, shine=.5), (x1 + .055, 1.335, z0 + .001), 170)

    # the bench: one dark veined slab on a block, with an upstand against the wall that the glass's post stands on
    bench = mat("bench", (1, 1, 1), 0.45, image=slate_tiles((0.33, 0.305, 0.30), 1, 1, 25, 1024, gap=0, rough=0.16, cracks=260, crack=(0.90, 0.82, 0.78), angle=0.9, vary=0))
    slab = mat("bench-slab", (1, 1, 1), 0.4, image=slate_tiles((0.42, 0.37, 0.355), 1, 1, 27, 1024, gap=0, rough=0.14, cracks=300, crack=(0.95, 0.86, 0.80), angle=0.3, vary=0, level=.4))
    map_uv(box("bench", (.115, 0.47, .315), (x1 - .0525, .555, 0), bench, .010, 3, base=True), 0.9)
    map_uv(box("bench-top", (.119, 0.478, .022), (x1 - .0545, .555, .313), slab, .006, 3, base=True), 1.2)
    map_uv(box("bench-back", (.016, 0.478, .068), (x1 - .006, .555, .334), slab, .003, 2, base=True), 1.2)
    bx = x1 - .114
    line = mat("bench-rim", (0.50, 0.46, 0.45), 0.4, emit=SHEEN, emit_strength=.05)
    tube("bench-rim", [(bx + .001, .79, .334), (bx + .001, .318, .334), (x1, .318, .334)], .0025, line, 6, smooth_path=False)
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
    for n, (a, b) in enumerate(((ya + .022, cut - .002), (cut + .002, yb - .022))):
        for z0, z1 in ((za, 0.535), (0.557, 0.738)):
            o = map_uv(box("drawer", (.022, b - a, z1 - z0), (x1 - .011, (a + b) / 2, (z0 + z1) / 2), wood, .003), 1.5)
            l = o.data.uv_layers["UVMap"].data       # the grain runs along the drawer
            for p in o.data.polygons:
                for i in p.loop_indices:
                    u, v = l[i].uv
                    l[i].uv = (v + .37 * z0 * 9, u * .6) if abs(p.normal.x) > .5 else (u, v)
            if z0 > .5:                                      # the upper two pull out, with a box behind the front
                y0, y1, back = a + .02, b - .02, x1 - .36
                tray = mesh_obj("drawer-box", [(x, y, z) for x in (back, x1 - .024) for y in (y0, y1) for z in (z0 + .02, z1 - .03)], [(0, 4, 6, 2), (0, 1, 5, 4), (2, 6, 7, 3), (0, 2, 3, 1)],
                                mat("drawer-box", (0.30, 0.26, 0.245), .8, double=True))
                movable([o, tag(tray, light="vertex")], ("drawer-near", "drawer-far")[n], "slide", (x1, (a + b) / 2, z0), .30, "x")
    map_uv(box("vanity-top", (x1 - x0 + .012, yb - ya + .02, .030), ((x0 + x1) / 2 + .006, (ya + yb) / 2, zb - .03), top, .004, 3, base=True), 1.0)

    tx = x1 + .012
    catch_light([(x0, ya - .01, zb), (tx, ya - .01, zb), (tx, yb + .01, zb)], .0045, (0.66, 0.62, 0.61))
    catch_light([(tx - .012, ya, za + .01), (tx - .012, ya, zb - .035)], .0035, (0.42, 0.37, 0.35))
    for z in (.536, .738):
        catch_light([(x1 + .001, ya + .022, z), (x1 + .001, yb - .022, z)], .003, (0.42, 0.37, 0.35))
    basin = mat("basin-dark", (0.125, 0.12, 0.128), 0.22)
    move(vessel_basin(.345, .560, .105, basin, r=.020, lip=(.92, .85, .82)), (-1.503, .625, zb))
    tap = [o for o in move(wall_tap(), (x0, .60, 1.005)) if not o.name.startswith("glint")]
    lever = next(o for o in tap if o.name.startswith("tap-lever"))
    movable([lever], "tap-basin", "hinge", (x0, .705, 1.005), .9, "x")
    at = lambda px, py: tuple(eye.on(px, py, z=zb))
    vx, vy = at(2, 481)[:2]
    move(lathe("vase", [(0, 0), (.036, 0), (.043, .006), (.044, .10), (.040, .118), (.030, .125), (.026, .124), (.030, .11), (.030, .05), (0, .05)], (0, 0, 0),
               mat("vase", (0.055, 0.052, 0.058), 0.3), 32), (vx, vy, zb))
    move(sprig(h=.21, stems=7, seed=4, color=(0.52, 0.52, 0.44)), (vx, vy, zb + .10))
    move(bottle(.029, .135, label=(0.17, 0.155, 0.155), shine=.28), at(39.5, 470), 60)
    move(bottle(.025, .150, (0.34, 0.325, 0.345), pump=True, cap=(.22, .20, .205), shine=.28), at(273.5, 431), 60)
    for y, r, h in ((1.00, .020, .045), (.945, .017, .055), (1.045, .016, .038)):
        move(candle_jar(r, h), (-1.60, y, zb))
    for px, h in ((216, .085), (222, .10), (229, .09)):           # small bottles between basin and wall
        move(bottle(.012, h, (.20, .19, .195), shine=.3), (-1.655, eye.on(px, 408, x=-1.655)[1], zb))
    patch(eye, [(262, 446), (350, 434), (352, 428), (268, 430)], (.86, .75, .78), .22, (.4, .1, .2, .2), z=zb + .0008)      # the window and the strip, in the stone
    patch(eye, [(20, 738), (270, 738), (350, 588), (238, 600)], (.07, .065, .08), .45, (.2, .5, .3, .1), z=.0045)      # the dark under the cabinet
    return tap


def mirror(wall, eye):
    """A true mirror: what it shows is built behind it, back to front."""
    a, b, z0, z1 = MIRROR
    x = -W / 2 + .035
    fr = mat("mirror-frame", (0.045, 0.045, 0.05), 0.35, 0.4)
    t = .005                                             # a hair of frame round the glass; its outer sides face outward only, so the glass shows none of them
    for sz, at in (((.006, b - a, t), (x, (a + b) / 2, z0)), ((.006, b - a, t), (x, (a + b) / 2, z1)), ((.006, t, z1 - z0), (x, a, (z0 + z1) / 2)), ((.006, t, z1 - z0), (x, b, (z0 + z1) / 2))):
        box("mirror-frame", sz, at, fr, .001)
    w0, w1 = -W / 2, x + .002
    P = [(px, y, z) for px in (w0, w1) for y in (a - t / 2, b + t / 2) for z in (z0 - t / 2, z1 + t / 2)]
    mesh_obj("mirror-side", P, [(0, 1, 5, 4), (3, 2, 6, 7), (1, 3, 7, 5), (2, 0, 4, 6)], fr)
    catch_light([(x + .001, a, z1 + .004), (x + .001, b, z1 + .004), (x + .001, b, z0)], .003, (0.55, 0.46, 0.42))
    g = pane("mirror-glass", [(x - .004, a, z0), (x - .004, b, z0), (x - .004, b, z1), (x - .004, a, z1)], 0.10, (0.30, 0.31, 0.36))
    strip("mirror-led", (.006, b - a - .06, .008), (x - .024, (a + b) / 2, z0 - .010), (1.0, 0.82, 0.70), 1.3)
    lx = -W / 2 + .025
    strip_light("mirror-down", (lx, a, z0 - .012), (lx, b, z0 - .012), (-W / 2, (a + b) / 2, z0 - .12), 4.4, (1.0, .81, .69))
    strip_light("mirror-up", (lx, a, z1 + .012), (lx, b, z1 + .012), (-W / 2, (a + b) / 2, z1 + .12), 1.0, (1.0, .80, .68))
    # the reflected room: the window next to the corner, then tiled wall
    edge = float(eye.on(147, 200, y=D / 2)[0])
    y = D / 2 - .001
    seen = mat("mirror-wall", (1, 1, 1), 0.9, image=tex.tiles((0.27, 0.255, 0.265), 2, 4, 6, 1024, grout=(0.17, 0.16, 0.165), gap=3, vary=0.05, veins=0.1, bevel=0.1))
    o = mesh_obj("mirror-back", [(edge - 3.6, y, 0), (edge, y, 0), (edge, y, H), (edge - 3.6, y, H)], [(0, 1, 2, 3)], seen)
    tag(map_uv(o, 1 / 2.4, (edge - .07, 0)), part="vista")
    dark = mat("mirror-window-frame", (0.06, 0.06, 0.07), 0.6)
    lite = mat("mirror-window-lip", (0.36, 0.34, 0.42), 0.6)
    tag(box("mirror-post", (.10, .06, H), (edge - .02, y - .03, H / 2), dark), part="vista")
    tag(box("mirror-lip", (.035, .05, H), (edge + .045, y - .02, H / 2), lite, .006), part="vista")
    g = mesh_obj("mirror-rain", [(edge, y - .008, 0), (-W / 2, y - .008, 0), (-W / 2, y - .008, H), (edge, y - .008, H)], [(0, 1, 2, 3)], rain_glass(), [(0, 0), (.93, 0), (.93, H), (0, H)])
    g.visible_shadow = g.visible_diffuse = False
    tag(g, light="none", fx="rainglass", part="vista")
    card(HERO, MIRRORED, y + .004 - HERO[0][1], mirror_strokes(), "mirror-outside", 1.0)
    hanging_rain(eye, (149, 62, 262, 345), y - .014, 9, 9, 1.2)
    # the rest of that other room, so that the glass is never empty from the side
    far, dim = -W * 1.5, mat("mirror-dim", (0.16, 0.153, 0.16), .95)
    P = [(far, -D / 2, 0), (-W / 2, -D / 2, 0), (-W / 2, y, 0), (far, y, 0), (far, -D / 2, H), (-W / 2, -D / 2, H), (-W / 2, y, H), (far, y, H)]
    tag(mesh_obj("mirror-room", P, [(0, 1, 2, 3), (4, 7, 6, 5), (0, 3, 7, 4), (1, 0, 4, 5)], dim), part="vista", light="vertex", given=.8)
    tag(box("mirror-door", (.02, .82, 2.04), (far + .02, DOOR, 0), mat("mirror-door", (0.24, 0.22, 0.22), .9), base=True), part="vista", light="vertex", given=.8)
    tag(wisps("mirror-steam", eye, (-330, 60, 150, 420), 4.4, ((.62, .62, .46, .44, 1), (.3, .60, .4, .5, .7)), .17, 24, .65), part="vista")


def life():
    """What can be used here, and where to stand for it."""
    usable("tap", (-1.60, .70, 1.0), (-.95, .66), "tap-basin", "basin-tap")
    usable("mirror", (-W / 2, .7, 1.5), (-.95, .75), name="mirror")
    usable("shower", (1.15, 1.50, 2.2), (.92, 1.62), "slider-shower", "shower")
    usable("drawer", (-1.2, .1, .65), (-.75, .1), "drawer-near", "drawer")
    usable("sit", (W / 2 - .06, .555, .335), (1.2, .45), name="bench")
    usable("toilet", (W / 2 - .35, -1.02, .42), (.85, -1.02), name="toilet")
    usable("towel", (-1.0, -D / 2 + .07, 1.2), (-1.0, -1.7), name="towel")
    usable("window", (-.97, D / 2, 1.3), (-.9, 1.8), name="window")
    usable("light", (W / 2, -1.38, 1.15), (1.15, -1.45), name="switch")


def build():
    ambient((0.262, 0.274, 0.270), 1.0)
    eye = Eye(HERO)
    wall, floor = materials()
    ceil = mat("ceiling", (0.36, 0.35, 0.375), 0.95)
    wx = (-1.69, -0.248)
    shell = room_shell(W, D, H, wall, floor, ceil, back=[(wx[0], W / 2, 0.0, H)], right=[(.525, D / 2, 0.0, H), (DOOR - .41, DOOR + .41, 0.0, 2.04)], left=[MIRROR])
    by = {o.name: o for o in shell}
    shower_walls(eye, W, D, H, wx[1], NICHE)
    map_uv(by["wall-back"], 1 / 2.4, (1.01, 0)); map_uv(by["wall-right"], 1 / 2.4, (1.035, 0)); map_uv(by["wall-left"], 1 / 2.4, (1.70, 0))
    map_uv(by["wall-front"], 1 / 2.4, (1.01, 0)); map_uv(by["floor"], (1 / 2.4, 1 / 2.07), (-.585, 2.4))

    move(window(wx[1] - wx[0], H, 1, frame=0.042, depth=0.10, material=mat("window-frame-soft", (0.135, 0.13, 0.15), 0.45),
                glass=mat("rain-glass-soft", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=.15)), ((wx[0] + wx[1]) / 2, D / 2 + .035, 0))
    finer_rain(1.5)
    blind = mat("blind", (0.11, 0.105, 0.125), 0.8)
    box("blind", (wx[1] - wx[0] - .10, .05, .085), ((wx[0] + wx[1]) / 2, D / 2 + .09, H - .10), blind, .006)
    pale = mat("sill-pale", (0.50, 0.475, 0.52), 0.4, emit=(.92, .85, .93), emit_strength=.085)
    for z, h, out in ((.004, .030, .014), (.040, .040, .004)):
        box("window-sill", (wx[1] - wx[0] - .02, .03, h), ((wx[0] + wx[1]) / 2, D / 2 - out + .015, z), pale, .004, base=True)
    surround(eye, houses_strokes(), VIEW, 7.6, .92, (-84, 84))
    hanging_rain(eye, (353, 62, 627, 560), D / 2 - .001, 8, 34, 1.0)
    metal = shower(wall) + vanity(eye)
    burnish(metal, HERO, "satin-metal", brass_seen(base=(.060, .056, .060), tint=(.62, .60, .64)))
    mirror(wall, eye)

    # hanging bar light over the mirror, on two rods
    bx, y0, y1, z = -1.525, .39, 1.13, 1.955
    bm = black_metal()
    tag(box("bar", (.048, y1 - y0, .050), (bx, (y0 + y1) / 2, z + .012), mat("bar-housing", (0.135, 0.12, 0.115), .6), .003), light="vertex", given=.8)      # its own light never reaches its face
    strip("bar-led", (.034, y1 - y0 - .03, .006), (bx, (y0 + y1) / 2, z - .014), (1.0, 0.80, 0.70), 1.7)
    for y in (y0 + .22, y1 - .22):
        tube("bar-rod", [(bx, y, z + .03), (bx, y, H)], .0045, bm, 8, False)
    strip_light("bar-light", (bx, y0 + .02, z - .02), (bx, y1 - .02, z - .02), (bx + .1, (y0 + y1) / 2, 0), 3.0, PEACH)
    strip_light("bar-wash", (bx - .02, y0, z - .02), (bx - .02, y1, z - .02), (-W / 2 + .02, (y0 + y1) / 2, z - .16), 4.6, (1.0, .80, .68))
    # violet cove along the ceiling
    strip("cove", (.014, D - .05, .010), (-W / 2 + .012, 0, H - .012), (0.78, 0.66, 0.98), 1.6)
    strip_light("cove-light", (-W / 2 + .05, -1.0, H - .03), (-W / 2 + .05, D / 2 - .1, H - .03), (-W / 2 + .02, .9, 1.6), 1.0, (0.60, 0.48, 0.92))
    area("ceiling-bounce", (-.35, 0.2, 1.35), (-.35, 0.2, H), (0.90, 0.88, 0.96), 13, (2.6, 4.2))
    area("room-fill", (0.8, -0.8, 2.3), (-0.9, 0.4, 0.6), (1.0, 0.95, 0.90), 4, (1.0, 1.0))

    downlight((1.03, 1.97, H), WARM, 260, 62, glow_strength=6.0, look=(1.0, 1.80, 0))
    light_shaft(.75, .75, (1.03, 1.97, H - .01), (.62, .53, .48), .14, .22)
    downlight((1.03, 0.35, H), WARM, 3.0, 90, glow_strength=2.5)
    downlight((-0.3, -1.55, H), WARM, 48, 78, glow_strength=2.5, look=(-.35, -1.75, 0))
    area("back-wash", (.2, -1.5, 2.2), (.3, -D / 2, 1.2), WARM, 5, (1.8, .3))

    spot("shower-side", (1.36, 1.57, 2.56), (1.7, 1.48, 1.55), WARM, 6, 78, 1.0, .02)       # past the head, so only the arm draws its shadow
    spot("shower-low", (1.0, .95, 2.4), (1.7, 1.30, .65), WARM, 85, 60, 1.0, .06)
    spot("vanity-end", (-.9, -2.0, 2.2), (-1.35, -.41, .6), (1.0, 0.92, 0.88), 14, 60, 1.0, .1)

    # steam in front of the walls: faint, so that they still show, and none with an edge
    wisps("steam-shower", eye, (770, 110, 1040, 560), 3.9, ((.42, .30, .30, .34, .9), (.62, .72, .40, .26, 1)), .15, 3)
    wisps("steam-floor", eye, (640, 420, 1100, 640), 3.7, ((.25, .62, .30, .24, 1), (.72, .62, .32, .22, .8)), .26, 6)
    # light laid where the painting shows it: the pool in the tray, the lamp in the tiles, the wet floor by the window
    patch(eye, (770, 583, 1035, 672), (.84, .72, .665), .26, (.5, .5, .45, .45), z=.0235)
    patch(eye, (752, 566, 1036, 618), (.60, .52, .515), .55, (.15, .05, .02, .95), .2, 6, z=.024)            # the steam lies on the tray's back edge
    patch(eye, (640, 566, 742, 612), (.52, .47, .48), .40, (.25, .2, .02, .95), .2, 6, z=.004)
    patch(eye, (300, 600, 632, 760), (.85, .72, .69), .10, (.35, .1, .4, .1), .2, 8, z=.0025)
    patch(eye, (345, 574, 632, 700), (.77, .66, .83), .21, (.25, .025, .03, .7), .15, z=.003)               # the window's violet, cut off sharply by its frame
    patch(eye, (632, 574, 752, 730), (.05, .045, .055), .42, (.02, .3, .5, .2), z=.0032)

    patch(eye, [(262, 432), (335, 432), (335, 70), (262, 160)], (.62, .58, .72), .10, (.1, .1, .3, .2), x=-W / 2 + .003)      # the window on the wall beside it
    patch(eye, [(-20, 334), (128, 335), (128, 175), (-20, 120)], (.50, .46, .47), .12, (.02, .35, .5, .5), .3, 7, x=-W / 2 + .0325)      # steam in the mirror

    # the floor's joints and veins, ruled where the painting has them
    joint = mat("floor-joint", (0.15, 0.138, 0.145), 0.8)
    for y in (eye.on(400, 611, z=0)[1], eye.on(400, 667, z=0)[1]):
        tag(mesh_obj("floor-joint", [(-1.68, y - .005, .002), (.21, y - .005, .002), (.21, y + .005, .002), (-1.68, y + .005, .002)], [(0, 1, 2, 3)], joint), part="vista")
    veins(eye, (150, 576, 740, 735), 230, (.66, .57, .56), 6, z=.004)
    veins(eye, (800, 577, 1090, 662), 150, (.80, .68, .62), 7, z=.0245)

    # behind the painter: the way to the bedroom, the loo, towels
    doorway("master-bedroom", (W / 2, DOOR, 0), -90, leaf=(0.30, 0.27, 0.26), trim=(0.22, 0.205, 0.205), light=9)
    move(toilet(), (W / 2, -1.02, 0), -90)
    rail = tube("rail", [(0, 0, 0), (.62, 0, 0)], .010, bm, 12, False)
    ends = [tube("rail-end", [(x, 0, 0), (x, .07, 0)], .008, bm, 10, False) for x in (.02, .60)]
    tw = hung_towel(.44, .60, .50, .010, seed=3)
    move([rail, *ends], (-.70, -D / 2 + .07, 1.25), 180); move(tw, (-1.01, -D / 2 + .07, 1.25), 180)

    life()
    area("window-light", (-.85, D / 2 - .07, 1.65), (-.80, 0, 1.0), (0.70, 0.67, 0.82), 21, (1.1, 1.6))
    spot("window-floor", (-.95, 2.30, 2.45), (-1.02, 1.45, 0), (0.86, 0.82, 0.92), 230, 56, 1.0, .7)
    hero(*HERO)
    someone("vanity", (-.92, .78, 0), (-1.7, .66), "stand", ("getting ready", "brushing teeth", "washing face", "mirror", "makeup", "hair"))
    someone("shower", (0.92, 1.62, .022), (0.2, -1.5), "stand", ("shower", "showering", "washing"))
    someone("window", (-.45, 1.75, 0), (-.9, 4), "stand", ("looking out", "rain", "towel", "drying off"))
    return {"probe": [0.2, 1.3, -0.4], "look": {"ink": 0.5, "bloom": 0.5}, "limits": {"yaw": 0.45, "left": 0.45}, "key": {"power": 1.3}}
