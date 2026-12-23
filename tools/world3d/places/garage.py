"""The garage: the car asleep under its cover, tools in order, rain past the half-open shutter."""

from kw3d import tex
from kw3d.core import *
from kw3d.cover import car_cover
from kw3d.fixtures import *
from kw3d.outlook import Eye, card
from kw3d.props import *

W, D, H = 5.8, 7.0, 3.12
HERO = ((2.933, -7.603, 1.202), (2.523427, -6.690723, 1.202), 27.590177, (0.0, -0.04171875))
X0, X1, LOW, TOP = -2.22, 2.27, 1.90, 2.61         # the shutter: side to side, its foot, its box


def tools():
    """Everything that hangs on the board; x runs along the wall, z is height above the floor."""
    red, dark, tan = (0.21, 0.135, 0.118), (0.085, 0.08, 0.088), (0.26, 0.205, 0.175)
    wood = mat("haft", (0.33, 0.215, 0.165), 0.6)
    out = []
    put = lambda parts, x, z: out.extend(move(parts, (x, -.024, z)))
    for x, L in ((-2.170, .470), (-2.070, .425), (-1.955, .415), (-1.830, .410), (-1.700, .395), (-1.615, .390), (-1.530, .410), (-1.440, .375)):
        put(spanner(L), x, 2.172 - (.02 if L == .41 else 0))
    put(flat_bar(.40, .036), -1.29, 2.15)
    for x, grip, L, open_ in ((-1.05, dark, .385, .055), (-.89, dark, .345, .045), (-.72, red, .36, .060), (-.52, dark, .375, .050)):
        put(pliers(L, grip, .5, open_), x, 2.13)
    put(screwdriver(.40, .014, red), -.32, 2.09)
    for x in (-.16, -.02):
        put(spanner(.40, None, mat("red-grip", red, 0.6), False), x, 2.10)
    put([tube("tool-bar", [(-.20, -.03, 0), (.22, -.03, 0)], .008, black_metal(), 8)] + [lathe("bar-end", [(0, 0), (.02, 0), (.02, .03), (0, .03)], (x, -.03, -.015), black_metal(), 12) for x in (-.16, .0, .15)], .38, 2.10)
    for x, L, m in ((.23, .42, None), (.37, .40, wood), (.415, .37, None), (.525, .40, wood)):
        put(flat_bar(L, .026, m, False, .7), x, 2.09)
    # the lower row
    put(ratchet(.375), -2.16, 1.625)
    put([box("roll", (.13, .03, .035), (0, -.02, 0), mat("roll-tan", tan, 0.8), .006)], -1.93, 1.625)
    for x, L, w in ((-1.31, .20, .034), (-1.25, .20, .022)):
        put(flat_bar(L, w, None, False, .9), x, 1.49)
    for x, L in ((-1.165, .28), (-1.085, .27)):
        put(screwdriver(L, .013, dark), x, 1.50)
    put(pliers(.275, (0.36, 0.345, 0.34), .8, .035), -.985, 1.50)
    for x, L, w, m in ((-.81, .36, .012, None), (-.695, .37, .030, None), (-.61, .36, .026, None), (-.51, .345, .024, None), (-.385, .38, .040, None), (-.315, .36, .030, wood), (-.245, .33, .020, None), (-.17, .35, .026, None)):
        put(flat_bar(L, w * 1.4, m, w > .025, .6), x, 1.665)
    put(pliers(.24, dark, .7, .045), -.055, 1.55)
    # small-parts rack
    grey, deep = mat("rack", (0.26, 0.255, 0.265), 0.6), mat("bench-inside", (0.10, 0.098, 0.11), 0.8)
    put([box("rack-back", (.52, .02, .27), (0, -.01, .135), deep), box("rack-end", (.03, .11, .27), (-.25, -.055, .135), grey, .003), box("rack-end", (.03, .11, .27), (.25, -.055, .135), grey, .003)]
        + [box("rack-shelf", (.50, .11, .014), (0, -.055, z), grey, .002) for z in (.007, .125, .263)]
        + [box("rack-tray", (.46, .012, .055), (0, -.104, z), grey, .002) for z in (.045, .163)]
        + [box("rack-tin", (.10, .08, .05), (x, -.055, .29), mat("roll-tan", tan, 0.8), .006) for x in (-.14, .02)]
        + [tube("rack-wire", [(.10, -.115, .20), (.27, -.115, .20), (.27, -.115, -.02), (.10, -.115, -.02)], .005, black_metal(), 6)] + catch_light([(-.265, -.112, .268), (.265, -.112, .268)], .004, (0.42, 0.40, 0.41)), .33, 1.305)
    return out


def bench_things():
    """What stands on the bench, laid out like the tools."""
    tin, dark = mat("tin", (0.38, 0.37, 0.37), 0.4, 0.3), mat("bin-dark", (0.15, 0.147, 0.155), 0.6)
    glass = mat("jar-glass", (0.62, 0.62, 0.64), 0.1, alpha=0.22, double=True)
    jx, tx = -1.165, -.70
    o = [lathe("jar", [(.080, 0), (.085, .01), (.085, .075), (.080, .085)], (jx, -.15, .87), glass, 28), lathe("jar-in", [(0, 0), (.075, 0), (.075, .05), (0, .055)], (jx, -.15, .875), mat("nails", (0.40, 0.335, 0.29), 0.8), 24),
         lathe("jar-lid", [(0, .085), (.092, .085), (.092, .12), (.086, .125), (0, .125)], (jx, -.15, .87), glass, 28), lathe("jar-band", [(.0925, .084), (.0935, .088), (.0935, .096), (.0925, .100)], (jx, -.15, .87), tin, 28)]
    o += [lathe("tub", [(0, 0), (.105, 0), (.115, .115), (.122, .115), (.122, .128), (0, .128)], (tx, -.15, .87), tin, 28), lathe("tub-cap", [(0, 0), (.036, 0), (.036, .045), (0, .045)], (tx + .06, -.15, .998), dark, 20),
          lathe("tub", [(0, 0), (.055, 0), (.055, .12), (.06, .125), (0, .125)], (-.47, -.13, .87), tin, 24),
          lathe("oilcan", [(0, 0), (.045, 0), (.045, .075), (.028, .10), (.028, .118), (.034, .12), (.034, .135), (0, .135)], (-.33, -.18, .87), tin, 24)]
    o.append(box("tray", (1.12, .24, .016), (-.17, -.15, .878), dark, .004))
    o.append(lathe("flask", [(0, 0), (.042, 0), (.042, .20), (.028, .215), (.015, .225), (.015, .25), (0, .25)], (-.165, -.13, .886), mat("flask", (0.17, 0.17, 0.185), 0.35), 22))
    for x, r in ((.02, .060), (.19, .062)):
        o.append(lathe("pot", [(0, 0), (r, 0), (r, .13), (r - .005, .13), (r - .005, .02), (0, .02)], (x, -.13, .886), tin, 22))
        for i in range(8):
            a = i * .79 + x * 9
            c, s = math.cos(a) * r * .75, math.sin(a) * r * .6
            top = 1.075 + .05 * ((i * 7) % 3) / 2
            o.append(tube("handle", [(x + c * .5, -.13 + s * .5, .92), (x + c, -.13 + s, top)], .012, mat("grip-mix" + str(i % 3), ((0.12, 0.115, 0.12), (0.20, 0.155, 0.135), (0.16, 0.155, 0.165))[i % 3], 0.6), 8))
    for pts in ([(-1.62, -.36, .876), (-1.48, -.32, .885), (-1.34, -.30, .876), (-1.22, -.34, .876)], [(-1.62, -.36, .876), (-1.46, -.40, .876), (-1.24, -.37, .876)]):
        o.append(tube("wire", pts, .004, steel(), 6))
    return o


def build():
    ambient((0.30, 0.302, 0.318), 1.0)
    wall = mat("garage-wall", (1, 1, 1), 0.85, image=tex.plaster((0.335, 0.332, 0.342), 41, 0.20))
    ceil = mat("ceiling", (0.33, 0.315, 0.325), 0.95)
    floor = mat("concrete", (1, 1, 1), 0.4, image=trowelled((0.462, 0.446, 0.444)), fx="wet", wet=0.62, wetblur=1.7, ripple=0.0)
    mirror_only(floor)
    shell = room_shell(W, D, H, wall, floor, ceil, back=[(X0, X1, 0, TOP)], skirting=None)
    by = {o.name: o for o in shell}
    map_uv(by["floor"], 1 / 3.4, (.2, .1))
    apron = tag(mesh_obj("apron", [(-6, -D / 2 - 4, 0), (6, -D / 2 - 4, 0), (6, -D / 2, 0), (-6, -D / 2, 0)], [(0, 1, 2, 3)], floor), part="vista")
    map_uv(apron, 1 / 3.4, (.2, .1))
    for name in ("wall-front", "wall-right"):                     # the painter stands beyond both
        by[name].visible_camera = False
    tag(box("return", (.10, 2.2, H), (W / 2 + .30, D / 2 - .9, H / 2), mat("return", (0.62, 0.60, 0.67), 0.9)), part="vista")
    side = mat("return-near", (1, 1, 1), 0.85, image=tex.plaster((0.50, 0.50, 0.52), 41, 0.20))              # and on toward the painter, for when the view turns
    tag(box("return", (.10, 9.0, H), (W / 2 + .32, D / 2 - 6.4, H / 2), side), part="vista"); tag(box("return", (.10, 9.0, .06), (W / 2 + .30, D / 2 - 6.4, .0), floor), part="vista")
    tag(box("return", (.40, .06, H), (W / 2 + .19, D / 2 + .02, H / 2), wall), part="vista")

    dark = mat("joint", (0.10, 0.098, 0.11), 0.9)          # the thin dark line where wall meets wall and ceiling
    box("joint", (.012, .012, H), (-W / 2 + .004, D / 2 - .004, H / 2), dark)
    box("joint", (.014, D, .012), (-W / 2 + .005, 0, H - .004), dark); box("joint", (W + .4, .012, .012), (.2, D / 2 - .004, H - .004), dark)

    # the shutter, the rain past it, the lane
    move(roller_door(X0, X1, LOW, TOP), (0, D / 2 - .005, 0))
    k = 1 / .95                                                # far from the painter, so the drops are drawn large
    move(mesh_obj("rain-pane", [(X0, 0, .04), (X1, 0, .04), (X1, 0, LOW), (X0, 0, LOW)], [(0, 1, 2, 3)], mat("rain-glass-far", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=.6), [(0, 0), ((X1 - X0) * k, 0), ((X1 - X0) * k, LOW * k), (0, LOW * k)]), (0, D / 2 + .05, 0))
    rect = (380, 120, 1420, 700)
    card(HERO, rect, 24, lane_night(rect), "lane", 0.68)

    # the car
    car_cover(HERO, (.08, 0, 0))

    # the bench wall (built facing -Y, then turned to the left wall)
    left = lambda parts: move(parts, (-W / 2, 0, 0), 90)
    left(move(pegboard(2.926, 1.094), (-2.31, 0, 1.186)))
    left(tools())
    left(move(workbench(cabinet=(.02, .94)), (-2.62, 0, 0)))
    left(bench_things())
    left(move(tool_cart(.42, .60), (-3.09, 0, 0)))
    left(move(lidded_bin(.40, .32), (-1.36, -.54, 0)))
    move(desk_lamp(.735, .185, .124, 60, 75, face=17, stem=.011, color=(1.0, 0.86, 0.74)), (-2.46, -2.385, .87))

    # cartons
    move(carton(.67, .27, .42, 1), (2.63, -1.995, 0), -69.6)
    move(carton(.44, .40, .50, 2), (2.66, -.80, 0), 20)
    move(carton(.40, .36, .40, 3), (2.68, -.79, .50), 19)
    move(door(.84), (W / 2, .95, 0), -90)

    # light
    move(tube_light(1.50, .10, 40, (1.0, 0.95, 0.915)), (-.03, 1.36, H))
    area("lane-light", (0, D / 2 + .5, 1.3), (0, 0, .5), (0.68, 0.66, 0.84), 75, (4.2, 1.5))
    eye = Eye(HERO)                                       # the lamp, the tube and the open door, in the damp floor
    floor_shine(eye, (62, 588, 178, 770), (.92, .77, .67), .95)
    floor_shine(eye, (930, 440, 1170, 690), (.60, .58, .69), .50)
    patch(eye, [(1142, 511), (1201, 528), (1292, 524), (1236, 505)], (.80, .67, .61), .15, (.05, .05, .05, .05), z=.4215)      # the tube on the lid of the near box
    for px in (1212, 1262):                               # the door's channel and the room's far corner, ruled in
        box("joint", (.010, .010, H), (eye.on(px, 300, y=D / 2 - .006)[0], D / 2 - .006, H / 2), dark)
    beads(eye, (605, 200, 1205, 482), 62, 2600, (.66, .655, .76), 12, y=D / 2 + .06)
    patch(eye, (-80, 632, 420, 780), (.72, .60, .54), .15, (.1, .5, .4, .1), .3, 5, z=.003)
    patch(eye, (840, 560, 1150, 740), (.62, .575, .585), .17, (.4, .4, .3, .1), .3, z=.003)
    patch(eye, (310, 170, 520, 345), (.60, .585, .66), .10, (.5, .5, .4, .4), .3, x=-W / 2 + .003)      # the lane's light on the bench wall
    patch(eye, (-40, -20, 420, 120), (.60, .57, .62), .07, (.1, .4, .1, .5), x=-W / 2 + .003)
    for o in (area("shutter-wash", (.35, 2.9, 2.95), (.45, 3.5, 2.75), (1.0, 0.95, 0.90), 2.2, (.7, .06)),
              spot("right-fill", (.9, -4.6, 2.3), (2.75, -1.5, .7), (1.0, 0.94, 0.92), 150, 40, 1.0, .2), area("ceiling-wash", (0, .4, 2.0), (0, .6, H), (1.0, 0.98, 0.96), 32, (3.5, 4.5)),
              spot("lane-floor", (2.05, 5.6, 1.8), (1.95, .3, 0), (0.76, 0.75, 0.84), 2900, 36, 1.0, .4), spot("lamp-wall", (-2.40, -2.10, 1.40), (-2.9, -1.80, .92), (1.0, 0.82, 0.70), 215, 88, 1.0, .05),
              spot("lamp-side", (-2.35, -2.9, 1.5), (-.85, -2.6, .55), (1.0, 0.84, 0.70), 60, 60, 1.0, .10),
              spot("floor-glow", (-1.9, -3.2, 2.2), (-1.55, -3.5, 0), (1.0, 0.86, 0.74), 150, 66, 1.0, .2)):
        o["nolight"] = 1
    hero(*HERO)
    someone("bench", (-1.75, -1.05, 0), (-3.5, -1.05), "stand", ("working", "tools", "fixing", "bench"))
    someone("car", (1.75, -1.4, 0), (.3, -1.3), "stand", ("the car", "cover", "looking at the car"))
    someone("doorway", (1.75, 2.6, 0), (1.5, 6), "stand", ("watching the rain", "smoke", "rain", "looking out"))
    rain = {"size": [7, 3.4, 4], "at": [0, 0, -(D / 2 + 2.6)], "count": 2600, "opacity": 0.20, "length": 0.05}
    return {"rain": rain, "probe": [0.6, -1.2, 1.4], "look": {"ink": 0.5, "bloom": 0.35, "contrast": 1.0}, "limits": {"yaw": 0.14, "left": 0, "far": 1.0}, "key": {"power": 1.6}}
