"""The garage: the car asleep under its cover, tools in order, rain past the half-open shutter."""

from kw3d import tex
from kw3d.core import *
from kw3d.cover import car_cover
from kw3d.fixtures import *
from kw3d.outlook import Eye
from kw3d.props import *
from places._garage_things import *

W, D, H = 5.8, 7.0, 3.12
HERO = ((2.933, -7.603, 1.202), (2.523427, -6.690723, 1.202), 27.590177, (0.0, -0.04171875))
X0, X1, LOW, TOP = -2.22, 2.27, 1.90, 2.61         # the shutter: side to side, its foot, its box
DOOR = .95                                          # the door to the hallway, along the right wall
LANE = (380, 120, 1420, 700)


def bench_wall(eye):
    """The bench along the left wall and all that stands on, over and under it."""
    left = lambda parts: move(parts, (-W / 2, 0, 0), 90)
    grey, deep = mat("rack", (0.26, 0.255, 0.265), 0.6), mat("bench-inside", (0.10, 0.098, 0.11), 0.8)
    rack = [box("rack-back", (.47, .02, .27), (0, -.01, .135), deep), box("rack-end", (.03, .11, .27), (-.235, -.055, .135), grey, .003), box("rack-end", (.03, .11, .27), (.235, -.055, .135), grey, .003)]
    rack += [box("rack-shelf", (.46, .11, .014), (0, -.055, z), grey, .002) for z in (.007, .125, .263)] + [box("rack-tray", (.44, .012, .055), (0, -.104, z), grey, .002) for z in (.045, .163)]
    rack += [box("rack-tin", (.12, .08, .055), (x, -.055, .295), mat(f"roll-{x}", c, 0.8), .006) for x, c in ((-.12, (0.30, 0.225, 0.19)), (.03, (0.44, 0.40, 0.39)))]
    rack += catch_light([(-.245, -.112, .268), (.245, -.112, .268)], .004, (0.42, 0.40, 0.41)) + [box("rack-pin", (.05, .012, .012), (x, -.115, .172), mat("rack-pin", (0.5, 0.47, 0.47), 0.5), .003) for x in (-.11, .11)]
    left(move(rack, (.330, 0, 1.262)))
    left(move(workbench(cabinet=(.02, .94)), (-2.62, 0, 0)))
    left(move(tool_cart(.42, .60), (-3.09, 0, 0)))
    left(move(lidded_bin(.40, .32), (-1.36, -.54, 0)))
    tool_wall(eye, W)
    x, z = -W / 2 + .15, .87
    vessel("jar", eye, 183, x, z, 34, .058, (104, 84, 74), (84, 72, 67), 7, (.050, 1.12), seed=2)
    vessel("tub", eye, 239, x, z + .012, 46, .098, (42, 37, 37), (110, 98, 93), 12, (.045, .30), seed=3)
    vessel("tin", eye, 277, x, z + .012, 16, .076, (42, 38, 40), (120, 110, 108), 4, (.022, .6), seed=5)
    vessel("can", eye, 294, x, z + .012, 13, .185, (31, 30, 33), (70, 66, 69), 5, (.018, .5), seed=6)
    tool_pot(eye, 321, x, z + .012)
    vessel("small-can", eye, 345, x, z + .012, 9, .13, (36, 34, 38), (88, 82, 85), 3, (.03, .6), seed=8)
    bench_faces(eye, W, .75, -W / 2 + .75 - .026, z)
    tray = gloss("bench-tray", (44, 40, 42), ())
    even([box("bench-tray", (.26, 1.24, .012), (x, .02, z + .006), tray, .003)])
    even([tube("bench-wire", pts, .0032, gloss("bench-wire", (52, 44, 41), ()), 6) for pts in ([(x + .15, -1.52, z + .004), (x + .10, -1.40, z + .016), (x + .06, -1.24, z + .008), (x + .10, -1.14, z + .004)], [(x + .15, -1.52, z + .004), (x + .17, -1.36, z + .004), (x + .14, -1.16, z + .004)])])
    # the drawing lamp: its foot, the middle of its mouth and of its cap where the painting has them
    foot = Vector((-2.46, -2.33, z))
    away = (foot - eye.at) @ eye.f
    at = lambda px, py, back=0.0: eye.at + (d := eye.ray(px, py)) * ((away + back) / (d @ eye.f))
    foot = at(54, 370); foot.z = z
    rim, cap = at(88, 270), at(77.5, 219, .012)
    bench_lamp(eye, foot, rim, cap, (at(114.5, 263) - at(62, 277)).length / 2, at(48, 250).z)
    spot("lamp", tuple(rim + (cap - rim) * .2), tuple(rim + (rim - cap)), (1.0, 0.86, 0.74), 60, 150, .35, .05)["nolight"] = 1
    return rim


def life(lamp):
    """What can be used here, and where to stand for it."""
    usable("lamp", tuple(lamp), (-1.85, -1.95), name="bench-lamp")
    usable("tools", (-W / 2 + .05, -.9, 1.7), (-1.78, -.9), name="tool-board")
    usable("workbench", (-W / 2 + .4, -.2, .87), (-1.78, -.2), name="bench")
    usable("light", (W / 2, .28, 1.15), (2.2, .28), name="ceiling-light")
    usable("boxes", (2.63, -1.995, .42), (1.95, -2.3), name="boxes")
    usable("car", (.95, -1.4, 1.0), (1.75, -1.4), name="car")
    usable("shutter", (1.95, D / 2, 1.2), (1.85, 2.75), "shutter-home", "shutter")
    usable("bin", (-W / 2 + .7, -1.3, .53), (-1.6, -1.3), name="bin")


def build():
    ambient((0.30, 0.302, 0.318), 1.0)
    wall = mat("garage-wall", (1, 1, 1), 0.85, image=tex.plaster((0.335, 0.332, 0.342), 41, 0.20))
    ceil = mat("ceiling", (0.33, 0.315, 0.325), 0.95)
    floor = mat("concrete", (1, 1, 1), 0.4, image=trowelled((0.462, 0.446, 0.444)), fx="wet", wet=0.62, wetblur=1.7, ripple=0.0)
    mirror_only(floor)
    shell = room_shell(W, D, H, wall, floor, ceil, back=[(X0, X1, 0, TOP)], right=[(DOOR - .41, DOOR + .41, 0, 2.04)], skirting=None)
    by = {o.name: o for o in shell}
    map_uv(by["floor"], 1 / 3.4, (.2, .1))
    apron = tag(mesh_obj("apron", [(-6, -D / 2 - 4, 0), (6, -D / 2 - 4, 0), (6, -D / 2, 0), (-6, -D / 2, 0)], [(0, 1, 2, 3)], floor), part="vista")
    map_uv(apron, 1 / 3.4, (.2, .1))
    for name in ("wall-front", "wall-right"):                     # the painter stands beyond both
        by[name].data.materials[0] = mat("garage-wall-near", (1, 1, 1), 0.9, image=tex.plaster((0.375, 0.345, 0.372), 41, 0.20))
        pooled(by[name], .22, [((0, 1.3, 2.2), .42, 4.0)])
    front_wall(D)
    eye = Eye(HERO)
    back = by["wall-back"]                                         # drawn light: the housing's shadow, the shade under the ceiling
    faces = [tuple(p.vertices) for p in back.data.polygons]; pts = [tuple(back.matrix_world @ v.co) for v in back.data.vertices]
    bpy.data.objects.remove(back)
    drawn("wall-back", eye, pts, faces, BACK, back_wall_strokes())
    lit = mat("return", tuple(as_seen(np.array([(66, 65, 73)]) / 255)[0]), 0.9)
    tag(box("return", (.10, 2.2, H), (W / 2 + .30, D / 2 - .9, H / 2), lit), part="vista", light="vertex", given=LIT)
    side = mat("return-near", (1, 1, 1), 0.85, image=tex.plaster((0.50, 0.50, 0.52), 41, 0.20))              # and on toward the painter, for when the view turns
    tag(box("return", (.10, 9.0, H), (W / 2 + .32, D / 2 - 6.4, H / 2), side), part="vista"); tag(box("return", (.10, 9.0, .06), (W / 2 + .30, D / 2 - 6.4, .0), floor), part="vista")
    tag(box("return", (.40, .06, H), (W / 2 + .19, D / 2 + .02, H / 2), wall), part="vista")

    dark = mat("joint", (0.10, 0.098, 0.11), 0.9)          # the thin dark line where wall meets wall and ceiling
    box("joint", (.012, .012, H), (-W / 2 + .004, D / 2 - .004, H / 2), dark)
    box("joint", (.010, .010, H), (eye.on(1258, 300, y=D / 2 - .006)[0], D / 2 - .006, H / 2), dark)
    box("joint", (.014, D, .012), (-W / 2 + .005, 0, H - .004), dark); box("joint", (W + .4, .012, .012), (.2, D / 2 - .004, H - .004), dark)

    # the shutter, the rain past it, the lane
    shutter(eye, D / 2 - .005, X0, X1, LOW, TOP)
    k = 1 / .95                                                # far from the painter, so the drops are drawn large
    move(mesh_obj("rain-pane", [(X0, 0, .04), (X1, 0, .04), (X1, 0, TOP), (X0, 0, TOP)], [(0, 1, 2, 3)], mat("rain-glass-far", (0.6, 0.62, 0.7), 0.05, alpha=0.05, fx="rainglass", double=True, amount=.15), [(0, 0), ((X1 - X0) * k, 0), ((X1 - X0) * k, TOP * k), (0, TOP * k)]), (0, D / 2 + .05, 0))
    hanging_rain(eye, (605, 120, 1210, 482), D / 2 + .06, columns=190, dust=1.7)
    lane(eye, lane_strokes(LANE), LANE, D / 2 + .02)

    # the car
    car_cover(HERO, (.08, 0, 0))

    lamp = bench_wall(eye)

    # cartons
    move(carton(.27, .67, .42, .046, 1), (2.63, -1.995, 0), 20.4)
    move(carton(.44, .40, .50, .070, 2), (2.66, -.80, 0), 20)
    move(carton(.40, .36, .40, .062, 3, 1.12), (2.68, -.79, .50), 19)
    doorway("hallway", (W / 2, DOOR, 0), -90)

    # light
    mat("tube-lit", (1.0, 0.95, 0.90), 0.6, emit=(1.0, 0.91, 0.84), emit_strength=1.8)
    move(tube_light(1.58, .10, 40, (1.0, 0.92, 0.87)), (.00, 1.36, H))
    area("lane-light", (0, D / 2 + .5, 1.3), (0, 0, .5), (0.68, 0.66, 0.84), 75, (4.2, 1.5))
    # the lamp, the tube and the open door, in the damp floor
    floor_shine(eye, (62, 588, 178, 770), (.92, .77, .67), .95)
    floor_shine(eye, (930, 440, 1170, 690), (.60, .58, .69), .50)
    patch(eye, [(1142, 511), (1201, 528), (1292, 524), (1236, 505)], (.80, .67, .61), .06, (.05, .05, .05, .05), z=.4215)      # the tube on the lid of the near box
    patch(eye, (-80, 632, 420, 780), (.72, .60, .54), .15, (.1, .5, .4, .1), .3, 5, z=.003)
    patch(eye, (840, 560, 1150, 740), (.62, .575, .585), .10, (.4, .4, .3, .1), .3, z=.003)
    patch(eye, [(520, 700), (1000, 700), (1120, 540), (860, 560)], (.05, .045, .055), .34, (.3, .35, .3, .4), z=.0032)          # the car's shade on the floor beside it, before it, and the bench's
    patch(eye, [(180, 626), (560, 700), (560, 640), (250, 600)], (.05, .045, .055), .40, (.3, .3, .2, .5), z=.0034)
    patch(eye, (100, 560, 330, 640), (.80, .66, .58), .16, (.4, .4, .4, .4), .2, 9, z=.0036)
    patch(eye, (310, 170, 520, 345), (.60, .585, .66), .10, (.5, .5, .4, .4), .3, x=-W / 2 + .003)      # the lane's light on the bench wall
    patch(eye, (-40, -20, 420, 120), (.60, .57, .62), .07, (.1, .4, .1, .5), x=-W / 2 + .003)
    patch(eye, (150, 313, 345, 360), (.62, .52, .48), .16, (.5, .5, .05, .1), x=-W / 2 + .004)                 # the lamp, along the wall behind the jars
    for o in (spot("right-fill", (.9, -4.6, 2.3), (2.75, -1.5, .7), (1.0, 0.94, 0.92), 150, 40, 1.0, .2), area("ceiling-wash", (0, .4, 2.0), (0, .6, H), (1.0, 0.95, 0.93), 50, (3.5, 4.5)),
              spot("lane-floor", (2.05, 5.6, 1.8), (1.95, .3, 0), (0.76, 0.75, 0.84), 2900, 36, 1.0, .4), spot("lamp-wall", (-2.40, -2.10, 1.40), (-2.9, -1.80, .92), (1.0, 0.82, 0.70), 215, 88, 1.0, .05),
              spot("lamp-side", (-2.35, -2.9, 1.5), (-.85, -2.6, .55), (1.0, 0.84, 0.70), 60, 60, 1.0, .10),
              spot("floor-glow", (-1.9, -3.2, 2.2), (-1.55, -3.5, 0), (1.0, 0.86, 0.74), 150, 66, 1.0, .2)):
        o["nolight"] = 1
    life(lamp)
    way_out("home", (0, D / 2, 0), (0, 2.6), "shutter-home")
    hero(*HERO)
    someone("bench", (-1.75, -1.05, 0), (-3.5, -1.05), "stand", ("working", "tools", "fixing", "bench"))
    someone("car", (1.75, -1.4, 0), (.3, -1.3), "stand", ("the car", "cover", "looking at the car"))
    someone("doorway", (1.75, 2.6, 0), (1.5, 6), "stand", ("watching the rain", "smoke", "rain", "looking out"))
    rain = {"size": [7, 3.4, 4], "at": [0, 0, -(D / 2 + 2.6)], "count": 900, "opacity": 0.07, "length": 0.05}
    return {"rain": rain, "probe": [0.6, -1.2, 1.4], "look": {"ink": 0.5, "bloom": 0.35, "contrast": 1.0}, "limits": {"yaw": 0.14, "left": 0, "far": 1.0}, "key": {"power": 1.6}}
