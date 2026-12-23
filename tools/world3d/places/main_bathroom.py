"""Main bathroom: a deep white bath steaming by a tall wet window, aged brass, one candle."""

from kw3d import tex
from kw3d.bedding import Eye
from kw3d.core import *
from kw3d.core import glow as halo
from kw3d.fixtures import *
from kw3d.outlook import card
from kw3d.props import *

W, D, H = 4.8, 3.6, 2.6
HERO = ((-2.340, -2.258, 0.958), (-1.6058, -1.5791, 0.958), 24.28, (0.0, -0.0907))
WIN = (-1.62, 1.39, 0.192, 2.6)       # the window: along the wall, and up


def build():
    eye = Eye(HERO)
    ambient((0.305, 0.308, 0.315), 1.0)
    wall = mat("bath-wall", (1, 1, 1), 0.7, image=tex.plaster((0.335, 0.338, 0.355), 3, 0.14))
    ceil = mat("ceiling", (0.32, 0.31, 0.34), 0.95)
    floor = mat("terrazzo", (1, 1, 1), 0.3, image=terrazzo_tiles((0.50, 0.455, 0.42)), fx="wet", wet=0.72, wetblur=1.6, ripple=0.0)
    mirror_only(floor)
    skirt = mat("skirting", (0.27, 0.265, 0.305), 0.6)
    y0, y1, z0, z1 = WIN
    shell = room_shell(W, D, H, wall, floor, ceil, right=[WIN], skirting=skirt, skirt_h=0.088)
    by = {o.name: o for o in shell}
    map_uv(by["floor"], 1 / 1.2, (-.16, -.18))
    by["wall-front"].visible_camera = False                       # the painter stands just outside it

    # window: deep dark frame over a low upstand
    fr = mat("window-frame", (0.115, 0.112, 0.135), 0.5, 0.1)
    mat("window-bead", (0.17, 0.168, 0.20), 0.5)
    w = y1 - y0
    move(window(w, z1 - z0, 3, frame=0.056, depth=0.12, split=[(y1 - .33) / w, (y1 + .72) / w], mull=0.048), (W / 2 + .045, (y0 + y1) / 2, z0), -90)
    finer_rain(1.6)
    sill = mat("sill", (0.29, 0.28, 0.33), 0.45)
    box("sill", (.09, w + .06, .022), (W / 2 + .005, (y0 + y1) / 2, z0 - .012), sill, .004)
    box("post-lip", (.02, .025, H), (W / 2 - .004, y1 + .012, H / 2), mat("lip", (0.30, 0.30, 0.335), 0.5), .004)
    rect = (640, -260, 1760, 640)
    card(HERO, rect, 9.5, street_night(rect), "street", 0.86)

    # the bath, its filler, the steam off the water
    tub, place = Tub(), ((.996, .937, 0), 1.11)
    white = mat("bath-white", (1, 1, 1), 0.2, image=tex.plaster((0.63, 0.605, 0.585), 5, 0.07))
    move(bath(tub, m=white, water=.497), *place)
    move(bath_sheen(tub, (158, 206), (.62, .985), [(.13, .05, .35), (.40, .055, 1), (.58, .05, .4), (.76, .12, .2)], (.88, .69, .57), .40, seed=4), *place)
    move(bath_sheen(tub, (274, 322), (.28, .985), [(.80, .05, .9), (.66, .05, 1), (.45, .06, .7), (.22, .10, .4)], (.62, .57, .72), .5, seed=7), *place)
    overflow(eye.on(504, 390.5, y=1.452), 1.1)
    taps = move(floor_tap(), (1.137, 1.62, 0))
    steam(1.15, 0.66, (1.28, 1.30, .50), 0.34, "#8d8688", 1, soft=.30)
    steam(1.00, 0.66, (1.85, 1.0, .50), 0.34, "#8d8688", 3, soft=.35)
    steam(1.40, 0.45, (.75, .85, .50), 0.12, "#8d8688", 4, soft=.5)

    # towel on its rail, the can light, stool and candle
    rail = move(towel_rail(.815), (-.030, D / 2, 1.186))
    terry = mat("terry", (1, 1, 1), 1.0, image=terry_cloth((0.485, 0.45, 0.445)), double=True)
    move(hung_towel(.445, .775, .69, .0145, terry, 5, 1.3, 6, .009), (.350, D / 2 - .085, 1.186))
    can = move(wall_cylinder(h=.22, watts=8, color=(1.0, 0.78, 0.62)), (1.612, D / 2, 1.487))
    wall_light(1.0, 1.0, (1.612, D / 2 - .006, 1.503), .075, (.95, .77, .64), .47, 46)
    burnish(taps + rail + can, HERO)
    halo((1.612, D / 2 - .09, 1.475), .22, "#ffcfa0", .30)
    sx, sy = -.380, 1.140
    move(timber_stool(r=.184, h=.425, arches=(2,)), (sx, sy, 0), 15)
    c = candle(.049, .095, glass=False, light=.22)
    c[0].data.materials[0] = mat("candle-wax", (0.84, 0.75, 0.66), 0.6, emit=(1.0, 0.78, 0.62), emit_strength=0.27)
    for o in c:
        if o.type == "LIGHT":
            o["nolight"] = 1                     # baked in; too close to its glass to light it again
    move(c + glass_jar(.067, .165), (sx + .012, sy - .01, .425))
    point("stool-top", (sx - .10, sy - .13, .56), (1.0, 0.74, 0.54), .9, .03)["nolight"] = 1

    # the unseen half: basin along the front wall, loo and door on the left
    timber = mat("vanity-timber", (1, 1, 1), 0.5, image=tex.wood((0.30, 0.225, 0.19), 0.6, 44, 1024, 12))
    stone = mat("vanity-stone", (1, 1, 1), 0.3, image=tex.stone((0.42, 0.40, 0.41), (0.66, 0.62, 0.62), 19, 1024, 0.3, 0.12))
    box("vanity", (1.5, .46, .40), (1.15, -D / 2 + .23, .38), timber, .006, base=True)
    box("vanity-gap", (.006, .47, .36), (1.15, -D / 2 + .232, .40), mat("gap", (.05, .045, .05), .8), base=True)
    box("vanity-top", (1.54, .48, .03), (1.15, -D / 2 + .24, .78), stone, .004, base=True)
    move(vessel_basin(.50, .34, .12, mat("basin-white", (0.70, 0.67, 0.67), 0.2)), (1.15, -D / 2 + .25, .81))
    move(wall_tap(brass()), (1.10, -D / 2, 1.06), 90)
    move(picture_mirror(1.3, .80), (1.15, -D / 2, 1.62), 180)
    move(toilet(mat("china", (0.72, 0.69, 0.69), 0.22)), (-1.55, D / 2, 0))
    move(door(.80), (-W / 2, -.75, 0), 90)
    basket = mat("basket", (0.38, 0.30, 0.24), 0.9)
    move(lathe("basket", [(0, 0), (.17, 0), (.20, .20), (.19, .45), (.18, .46), (.175, .44), (0, .40)], (0, 0, 0), basket, 32), (2.10, -1.42, 0))

    # light: window violet, a little warm fill on the bath's near side
    area("window-light", (W / 2 - .10, -.05, 1.45), (.6, -.05, .5), (0.69, 0.67, 0.79), 28, (2.6, 2.0))
    area("near-fill", (-1.6, -2.2, 1.9), (.9, .0, .1), (1.0, 0.90, 0.83), 13, (1.2, 1.2))
    spot("bath-inside", (1.70, 1.70, 1.48), (.95, 1.05, .52), (1.0, 0.89, 0.82), 48, 74, 0.9, .03)["nolight"] = 1
    for o in (point("stool-glow", (sx - .04, 1.54, .62), (1.0, 0.76, 0.58), 4.6, .06),):
        o["nolight"] = 1
    # cool light from the street through the panes, laid across the floor
    outer = mat("outer-wall", (0.12, 0.115, 0.13), 0.9, double=True)
    for sz, at in (((.02, .60, H), (W / 2 + .14, y1 + .30, H / 2)), ((.02, 4.2, z0 + .03), (W / 2 + .14, 0, z0 / 2 + .015)), ((.02, .5, H), (W / 2 + .14, y0 - .25, H / 2))):
        tag(box("outer-wall", sz, at, outer), part="vista")
    spot("street-light", (1.55 + .87 * 8, -.20 + .49 * 8, 3.0), (1.55, -.30, 0), (0.74, 0.72, 0.86), 3600, 27, 0.8, .5)["nolight"] = 1
    # the panes mirrored in the polished floor, upright as the painter sees them; warm light before the bath, shade round its foot
    pale = (.93, .84, .97)
    beads(eye, (815, -10, 1290, 510), 34, 1700, (.62, .61, .72), 11, x=W / 2 + .040)
    patch(eye, ((922, 800), (1036, 800), (1036, 597), (922, 576)), pale, .25, (.10, .07, .07, .85), z=.003)
    patch(eye, ((1084, 800), (1420, 800), (1420, 650), (1084, 604)), (.82, .76, .97), .20, (.06, .3, .10, .8), z=.003)
    patch(eye, (430, 596, 950, 790), (.98, .80, .70), .06, (.4, .4, .5, .3), z=.003)
    patch(eye, (-60, 575, 330, 760), (.06, .05, .06), .22, (.1, .5, .3, .1), z=.003)
    downlight((-1.4, -.5, H), WARM, 5, 100, glow_strength=2.5)
    hero(*HERO)
    someone("bath", (1.40, .95, .20), (-2.2, .2), "lounge", ("bath", "soaking", "relaxing"))
    someone("beside", (1.25, .33, .59), (.55, -1.4), "sit", ("running a bath", "undressing", "towel", "drying off"))
    someone("window", (2.12, .55, 0), (.6, -1.6), "stand", ("looking out", "rain", "window"))
    someone("basin", (1.10, -1.02, 0), (1.10, -3), "stand", ("brushing teeth", "washing", "mirror"))
    return {"waterLevel": 0.0, "probe": [0.3, 1.1, 0.4], "look": {"ink": 0.5, "bloom": 0.5}, "limits": {"yaw": 0.35, "left": 0.15}, "key": {"power": 1.7}}
