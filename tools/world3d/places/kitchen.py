"""Kitchen: a stone island under two black domes, the coffee machine and two mugs, warm strips on the
splashback, rain on the window over the sink."""

import math

import bpy
import numpy as np

from kw3d import tex
from kw3d.core import *
from kw3d.core import glow as halo
from kw3d.fixtures import map_uv
from kw3d.living import *
from kw3d.outlook import Sheet, round_card
from kw3d.plants import pot, shrub, vase_stems
from kw3d.props import *
from kw3d.ways import cavity, doorway

W, D, H = 5.8, 5.8, 2.7
HERO = ((-1.447, -2.679, 1.303), (1.300, 1.016, 1.303), 25.53, (-0.0094, -0.0818))
EYE = Eye(HERO)
TOP = 0.912                                              # every bench is this high
BACK_Y, RIGHT_X = 2.262, 2.424                           # bench fronts
CAB_Z, CAB_Y = 1.592, 2.438                              # bottom and front of the wall cupboards
WINDOW = (-1.95, 1.768, 0.937, 2.247)
HALL, LOUNGE, PATIO = (-1.63, -.70), (-2.77, -1.95), (-2.83, -2.05)    # doors: y in the left wall, x in the wall behind the painter, y in the right wall
ISLAND = (-0.192, 1.377, -0.810, 1.033)                  # x0, x1, y0, y1


def materials():
    return {
        "splash": mat("splash", (1, 1, 1), 0.7, image=stone_strokes((0.330, 0.312, 0.306), (0.74, 0.67, 0.63), 7, veins=300, step=20, wide=(1.2, 3.2), power=.62, cloud=.07, pits=5200, cracks=.40)),
        "bench": mat("bench", (1, 1, 1), 0.30, image=stone_strokes((0.285, 0.250, 0.240), (0.62, 0.54, 0.51), 9, veins=900, step=17, wander=.85, wide=(1.4, 4.4), power=.80, cloud=.13, pits=2600, cracks=.55), fx="wet", wet=0.95, wetblur=0.9, ripple=0.0),
        "edge": mat("bench-edge", (1, 1, 1), 0.55, image=stone_strokes((0.235, 0.214, 0.206), (0.62, 0.53, 0.49), 12, veins=520, step=20, wander=.40, lean=(-48, 22), wide=(1.2, 4.0), power=.80, cloud=.20, pits=4200, cracks=.55)),
        "sill-bench": mat("sill-bench", (1, 1, 1), 0.30, image=crackled_stone((0.425, 0.400, 0.420), (0.72, 0.665, 0.68), 19, 1024, (40, 12), .40, .22, 26), fx="wet", wet=0.85, wetblur=1.8, ripple=0.0),
        "timber": mat("timber", (1, 1, 1), 0.6, image=veneer((0.155, 0.143, 0.137), 22, 1024, .17)),
        "cab": mat("cabinet", (1, 1, 1), 0.6, image=veneer((0.182, 0.180, 0.181), 23, 1024, .09)),
        "low": mat("cabinet-low", (1, 1, 1), 0.55, image=veneer((0.196, 0.193, 0.190), 24, 1024, .08)),
        "gap": mat("gap", (0.055, 0.052, 0.060), 0.9)}


def slab(m, x0, x1, y0, y1, thick, arris=(), top="bench"):
    """A stone top: polished face, honed sides, and a thin catch of light along the edges named."""
    o = box("slab", (x1 - x0, y1 - y0, thick), ((x0 + x1) / 2, (y0 + y1) / 2, TOP - thick), m[top], 0.004, 2, base=True)
    o.data.materials.append(m["edge"])
    for q in o.data.polygons:
        q.material_index = 0 if q.normal.z > .5 else 1
    # on top the veins run level across the picture; down the sides they lean
    uv, v = o.data.uv_layers.active.data, o.data.vertices
    for q in o.data.polygons:
        for l in q.loop_indices:
            p = o.matrix_world @ v[o.data.loops[l].vertex_index].co
            if q.normal.z > .5:
                uv[l].uv = ((p.x * EYE.r[0] + p.y * EYE.r[1]) * .62, (p.x * EYE.f[0] + p.y * EYE.f[1]) * .44)
            else:
                uv[l].uv = ((p.x if abs(q.normal.y) > .5 else -p.y) * 1.1, p.z * 1.1)
    for a, b, bright in arris:
        c = tuple(k * bright for k in (.64, .575, .535))
        gloss_pipe("arris", [(*a, TOP - .0012), (*b, TOP - .0012)], .0015, EYE.at, ((0, c), (1, c)), ((0, 1.1), (.5, .92), (1, .66)), 6)
    return o


def island(m):
    x0, x1, y0, y1 = ISLAND
    slab(m, x0, x1, y0, y1, .061, (((x0, y0), (x0, y1), 1.0), ((x0, y0), (x1, y0), 1.08)))
    tag(tube("arris", [(x0 - .001, y0 - .001, TOP - .004), (x0 - .001, y0 - .001, TOP - .060)], .0016, catch("corner-line", (.42, .375, .355)), 6, False), light="none")
    t = m["timber"]
    a, b, c, d = x0 + .020, x1 - .020, y0 + .029, y1 - .020
    top = TOP - .061
    z = top - .012
    box("island-core", (b - a - .05, d - c - .05, z - .02), ((a + b) / 2 + .01, (c + d) / 2, .0), m["gap"], base=True)
    box("island-shadow", (b - a - .02, d - c - .02, .014), ((a + b) / 2, (c + d) / 2, top - .014), m["gap"], base=True)
    # left side: two wide panels and the corner post, seams a few millimetres wide
    cuts = [c + .187, .217, .983, d]
    for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
        map_uv(box("island-side", (.022, q - p - .005, z), (a + .011, (p + q) / 2, 0), t, .002, base=True), 1.0, (i * .31, 0))
    map_uv(box("island-post", (.092, .184, z), (a + .046, c + .092, 0), t, .002, base=True), 1.0, (.7, 0))
    # the seating side: a recess between two posts
    map_uv(box("island-post", (.134, .184, z), (b - .067, c + .092, 0), t, .002, base=True), 1.0, (.2, 0))
    n = 4
    for i in range(n):
        p, q = a + .09 + (b - .134 - a - .09) * i / n, a + .09 + (b - .134 - a - .09) * (i + 1) / n
        map_uv(box("island-back", (q - p - .004, .02, z), ((p + q) / 2, c + .36, 0), t, .002, base=True), 1.0, (i * .4, 0))
    map_uv(box("island-wing", (.02, .30, z), (a + .10, c + .25, 0), t, base=True), 1.0)
    map_uv(box("island-wing", (.02, .30, z), (b - .125, c + .25, 0), t, base=True), 1.0)
    map_uv(box("island-end", (.022, d - c - .18, z), (b - .011, (c + d) / 2 + .09, 0), t, .002, base=True), 1.0)
    map_uv(box("island-far", (b - a - .05, .02, z), ((a + b) / 2, d - .01, 0), t, .002, base=True), 1.0)


def fronts(m, spans, axis, face, rows, kick=0.10):
    """Handleless doors and drawers: spans along the bench, rows of (z0, z1), a dark gap between."""
    out = []
    for i, (a, b) in enumerate(spans):
        for z0, z1 in rows[i % len(rows)]:
            size = (b - a - .005, .02, z1 - z0) if axis == "x" else (.02, b - a - .005, z1 - z0)
            at = ((a + b) / 2, face + .01, z0) if axis == "x" else (face + .01, (a + b) / 2, z0)
            out.append(map_uv(box("front", size, at, m["low"], .002, base=True), 1.0, (i * .37 + z0, .2)))
    return out


def benches(m):
    back = D / 2
    slab(m, -.073, RIGHT_X + .02, BACK_Y, back, .040, (((-.073, BACK_Y), (RIGHT_X, BACK_Y), .62),))
    y0 = -2.0
    # the right-hand bench is cut round the sink
    sx0, sx1, sy0, sy1 = 2.505, 2.835, .50, 1.21
    for x0, x1, a, b in ((RIGHT_X, W / 2, sy1, back), (RIGHT_X, W / 2, y0, sy0), (RIGHT_X, sx0, sy0, sy1), (sx1, W / 2, sy0, sy1)):
        slab(m, x0, x1, a, b, .040, (), "sill-bench")
    gloss_pipe("arris", [(RIGHT_X, y0, TOP - .0012), (RIGHT_X, BACK_Y, TOP - .0012)], .0021, EYE.at, ((0, (.44, .41, .45)), (1, (.44, .41, .45))), ((0, 1), (1, .8)), 6)
    bowl = mat("sink", (0.10, 0.098, 0.105), 0.3, 0.4)
    mid = .725
    for a, b in ((sy0, mid - .012), (mid + .012, sy1)):
        w, d, h = sx1 - sx0, b - a, .19
        v = [(sx0, a, TOP - .012), (sx1, a, TOP - .012), (sx1, b, TOP - .012), (sx0, b, TOP - .012), (sx0 + .01, a + .01, TOP - h), (sx1 - .01, a + .01, TOP - h), (sx1 - .01, b - .01, TOP - h), (sx0 + .01, b - .01, TOP - h)]
        mesh_obj("sink", v, [(4, 5, 6, 7), (0, 4, 7, 3), (1, 2, 6, 5), (0, 1, 5, 4), (3, 7, 6, 2)], bowl)
        lathe("sink-waste", [(0, 0), (.032, 0), (.030, .003), (0, .003)], ((sx0 + sx1) / 2, (a + b) / 2, TOP - h + .001), steel(), 24)
    box("sink-divide", (sx1 - sx0, .024, .06), ((sx0 + sx1) / 2, mid, TOP - .080), bowl, .004, base=True)
    ring = [(sx0, sy0), (sx1, sy0), (sx1, sy1), (sx0, sy1), (sx0, sy0)]
    tag(tube("sink-rim", [(x, y, TOP + .0005) for x, y in ring], .0022, mat("sink-rim", (0.20, 0.19, 0.20), 0.3, 0.4), 6, False), light="vertex")
    at = (2.868, EYE.on(1052, 366, "x", 2.868)[1], TOP)
    tap = move(gooseneck(.415, .16, seen_from(EYE.at, at, 150), -1), at, 150)
    turn = math.radians(150)
    movable([o for o in tap if o.name.startswith("tap-lever")], "tap-sink", "hinge", (at[0] - math.sin(turn) * .078, at[1] + math.cos(turn) * .078, TOP + .088), .5, "x")

    drawers = [(.150, .463), (.477, .668), (.673, .852)]
    doors = [(.150, .852)]
    top = TOP - .040
    box("bench-core", (RIGHT_X + .073, .55, top - .14), ((RIGHT_X - .073) / 2, BACK_Y + .33, .14), m["gap"], base=True)
    box("bench-core", (.44, back - y0, top), (RIGHT_X + .28, (back + y0) / 2, 0), m["gap"], base=True)
    run = fronts(m, [(-.073, .558), (.558, 1.49), (1.49, 2.02), (2.02, RIGHT_X)], "x", BACK_Y + .022, [drawers, drawers, doors, doors])
    # the drawers beside the oven slide out, each a front with a shallow box behind it
    for n, (o, (z0, z1)) in enumerate(zip(run[:3], drawers)):
        xa, xb, ya, yb, za = -.055, .540, BACK_Y + .045, BACK_Y + .47, z0 + .020
        tall = min(.13, z1 - z0 - .06)
        tray = [box("drawer-floor", (xb - xa, yb - ya, .010), ((xa + xb) / 2, (ya + yb) / 2, za), m["low"], base=True), box("drawer-back", (xb - xa, .012, tall), ((xa + xb) / 2, yb, za), m["low"], base=True),
                *(box("drawer-side", (.012, yb - ya, tall), (x, (ya + yb) / 2, za), m["low"], base=True) for x in (xa, xb))]
        tag(tray, texel=.4)
        movable([o, *tray], f"drawer-{n + 1}", "slide", (.24, BACK_Y, z0), -.38, "depth")
    fronts(m, [(1.62, BACK_Y), (1.10, 1.62), (.381, 1.10), (-.150, .381), (-.75, -.150), (-1.35, -.75), (y0, -1.35)], "y", RIGHT_X + .022, [doors])
    box("kick", (RIGHT_X + .073, .02, .14), ((RIGHT_X - .073) / 2, BACK_Y + .250, 0), mat("kick", (.30, .29, .30), .8), base=True)
    box("kick", (.02, BACK_Y - y0, .14), (RIGHT_X + .075, (BACK_Y + y0) / 2, 0), m["low"], base=True)
    box("bench-end", (W / 2 - RIGHT_X - .02, .02, top), ((W / 2 + RIGHT_X) / 2 + .01, y0 + .01, 0), m["low"], base=True)


def splashback(m):
    """Three slabs behind the hob, one more turning the corner to the window."""
    y = D / 2 - .012
    for a, b, k in ((-.073, .470, 0), (.470, 1.577, .37), (1.577, W / 2 - .012, .8)):
        o = box("splash", (b - a - .003, .012, H - TOP), ((a + b) / 2, y + .006, TOP), m["splash"], .0012, base=True)
        map_uv(o, .74, (k, k * .5))
    o = box("splash", (.012, D / 2 - 1.885, H - TOP), (W / 2 - .006, (D / 2 + 1.885) / 2, TOP), m["splash"], base=True)
    map_uv(o, .74, (.2, .1))


def cupboards(m):
    c = m["cab"]
    y0, y1 = CAB_Y, D / 2 - .012
    h = H - CAB_Z
    for a, b, seams in ((-.073, .475, ()), (1.547, W / 2, (.41,))):
        box("cab-body", (b - a - .004, y1 - y0 - .025, h - .01), ((a + b) / 2, (y0 + y1) / 2 + .012, CAB_Z + .01), m["cab"], .001, base=True, uv=1.0)
        map_uv(box("cab-floor", (b - a, y1 - y0, .018), ((a + b) / 2, (y0 + y1) / 2, CAB_Z), mat("cab-floor", (0.26, 0.225, 0.205), 0.6), .002, base=True), 1)
        cuts = [a + (b - a) * k for k in (0, *seams, 1)]
        for i, (p, q) in enumerate(zip(cuts, cuts[1:])):
            map_uv(box("cab-door", (q - p - .005, .02, h - .004), ((p + q) / 2, y0 + .01, CAB_Z + .002), c, .002, base=True), 1.0, (i * .33 + a, 0))
        for x in (a + .009, b - .009):
            map_uv(box("cab-side", (.018, y1 - y0 - .02, h), (x, (y0 + y1) / 2 + .01, CAB_Z), c, .002, base=True), 1.0)
        edge = ((0, (.23, .212, .212)), (1, (.23, .212, .212)))
        gloss_pipe("cab-edge", [(a + .003, y0 - .001, CAB_Z + .001), (b - .003, y0 - .001, CAB_Z + .001)], .0016, EYE.at, edge, ((0, .8), (.5, 1), (1, .8)), 5)
        for x in cuts[1:-1]:
            gloss_pipe("cab-edge", [(x + .004, y0 - .001, CAB_Z + .004), (x + .004, y0 - .001, H - .01)], .0012, EYE.at, edge, ((0, .9), (1, .55)), 5)
    # warm strips under them
    for a, b in ((-.06, .43), (1.585, 2.80)):
        led = tag(tube("led", [(a, 2.79, CAB_Z - .004), (b, 2.79, CAB_Z - .004)], .0052, glow("led-glow", (1.0, .85, .71), 1.15), 8, False), light="none")
        led.visible_diffuse = led.visible_shadow = False
        area("under-cab", ((a + b) / 2, 2.79, CAB_Z - .012), ((a + b) / 2, 2.84, TOP), LAMP, 6.6 * (b - a), (b - a, .03))


def hood():
    move(range_hood(.997, .457, .092, .84), (.526 + .4985, D / 2 - .012, 1.768))
    for px, py in ((247, 123), (355, 128)):
        x, y, z = EYE.on(px, py, "z", 1.765)
        d = lathe("hood-lamp", [(0, 0), (.026, 0)], (x, y, z), glow("hood-lamp", (1.0, .90, .80), 3.0), 24, rot=(180, 0, 0))
        tag(d, light="none"); d.visible_diffuse = d.visible_shadow = False
        halo((x, y, z - .004), .075, (1.0, .84, .70), 1.0)
    wall_cone(EYE, (222, 128, 440, 352), D / 2 - .0135, (.95, .80, .71), .52)
    wall_cone(EYE, (150, 130, 310, 290), D / 2 - .0132, (.93, .76, .66), .05)
    spot("hood-light", (1.02, D / 2 - .26, 1.762), (1.02, D / 2 - .18, 1.0), LAMP, 1.6, 130, 1.0, .03)
    bx, by, _ = EYE.on(118, 376, "z", TOP)
    area("bench-left", (bx, by, 1.45), (bx, by, TOP), LAMP, 1.6, (.45, .10))
    area("hood-spill", (1.02, D / 2 - .25, 1.75), (1.02, D / 2 - .2, TOP), LAMP, 1.6, (.7, .1))


def tower(m):
    """The oven stack and the tall units beyond the left edge of the picture."""
    st = steel("oven-steel", (0.44, 0.415, 0.41), 0.40, 0.3)
    glass = mat("oven-glass", (0.052, 0.052, 0.066), 0.12, 0.1)
    c = m["low"]
    y0, y1 = BACK_Y - .004, D / 2
    map_uv(box("tower-stile", (.024, y1 - y0 + .01, H), (-.085, (y0 + y1) / 2 - .005, 0), c, .002, base=True), 1)
    x0, x1 = -.73, -.099
    xc, w = (x0 + x1) / 2, x1 - x0 - .006
    box("tower-core", (w, y1 - y0 - .45, H), (xc, y1 - (y1 - y0 - .45) / 2, 0), m["gap"], base=True)
    parts = {}
    for z0, z1, q, d in ((.167, .406, c, 0), (.415, .474, st, 0), (.483, .930, glass, 0), (.937, 1.052, st, 0), (1.059, 1.440, glass, 0), (1.447, 1.582, st, 0), (1.592, H - .002, m["cab"], 0)):
        o = map_uv(box("tower-front", (w, .022, z1 - z0), (xc, y0 + .011, z0), q, .003, base=True), 1)
        if q is glass:
            parts[z0] = [o]
    line = catch("oven-line", (.20, .185, .18))
    for z0, z1 in ((.483, .930), (1.059, 1.440)):          # a steel surround to each oven's glass, a hairline round it
        parts[z0] += [box("oven-side", (.030, .006, z1 - z0), (x1 - .018, y0 - .001, z0), st, .001, base=True), box("oven-foot", (w, .006, .028), (xc, y0 - .001, z0), st, .001, base=True),
                      tag(tube("oven-line", [(x1 - .034, y0 - .0045, z1), (x1 - .034, y0 - .0045, z0 + .028), (x0, y0 - .0045, z0 + .028)], .0012, line, 5, False), light="none")]
        cavity("oven-inside", x0 + .05, x1 - .05, y0 + .023, y0 + .40, z0 + .03, z1 - .04, (.105, .092, .088))
        rack = mat("oven-rack", (0, 0, 0), .5, emit=(.24, .22, .21), emit_strength=1.0)
        for zz in (z0 + .13, z0 + .25):
            tag([tube("oven-rack", [(x, y0 + .05, zz), (x, y0 + .38, zz)], .002, rack, 4, False) for x in np.linspace(x0 + .07, x1 - .07, 9)] + [tube("oven-rack", [(x0 + .05, y, zz), (x1 - .05, y, zz)], .003, rack, 4, False) for y in (y0 + .05, y0 + .38)], light="none")
    for z in (.474, 1.052, 1.582):
        tag(tube("oven-line", [(x0, y0 - .001, z), (x1 - .003, y0 - .001, z)], .0012, line, 5, False), light="none")
    for z in (.905, 1.418):
        mine = parts[.483 if z < 1 else 1.059]
        mine.append(gloss_pipe("oven-handle", [(x0 + .05, y0 - .035, z), (x1 - .03, y0 - .035, z)], .010, EYE.at, ((0, (.12, .11, .115)), (.22, (.46, .41, .385)), (.45, (.26, .235, .225)), (1, (.085, .08, .085))), (), 14))
        for x in (x0 + .07, x1 - .06):
            mine.append(tube("oven-handle-post", [(x, y0, z), (x, y0 - .035, z)], .006, st, 10, False))
    movable(parts[.483], "oven-lower", "hinge", (xc, y0 + .011, .487), 1.45, "x")
    movable(parts[1.059], "oven-upper", "hinge", (xc, y0 + .011, 1.063), 1.45, "x")
    box("tower-kick", (w, .02, .15), (xc, y0 + .06, 0), c, base=True)
    # fridge and pantry
    for i, (a, b) in enumerate(((-1.62, -.74), (-2.26, -1.63), (-2.89, -2.27))):
        q = steel("fridge", (0.20, 0.195, 0.205), 0.4, 0.4) if i == 0 else c
        deep = .10 if i == 0 else y1 - y0 - .03
        box("tall-core", (b - a, deep, H), ((a + b) / 2, y1 - deep / 2 + .005, 0), m["gap"], base=True)
        if i == 0:
            chest, door = (box("fridge-door", (b - a - .012, .04, z1 - z0), ((a + b) / 2, y0, z0), q, .008, base=True) for z0, z1 in ((.10, .72), (.73, 1.95)))
            pulls = [tube("fridge-pull", [(b - .06, y0 - .055, .85), (b - .06, y0 - .055, 1.55)], .009, st, 12, False), *(tube("fridge-pull", [(b - .06, y0 - .055, z), (b - .06, y0 - .018, z)], .007, st, 8, False) for z in (.90, 1.50))]
            movable([door, *pulls], "fridge", "hinge", (a + .006, y0 + .015, .73), -1.75)
            low = [tube("fridge-pull", [(a + .20, y0 - .055, .64), (b - .20, y0 - .055, .64)], .009, st, 12, False), *(tube("fridge-pull", [(x, y0 - .055, .64), (x, y0 - .018, .64)], .007, st, 8, False) for x in (a + .24, b - .24)),
                   box("freezer-box", (b - a - .10, .36, .40), ((a + b) / 2, y0 + .21, .16), mat("freezer-box", (.40, .41, .44), .6), .01, base=True)]
            movable([chest, *low], "freezer", "slide", ((a + b) / 2, y0, .10), -.34, "depth")
            cavity("fridge-inside", a + .035, b - .035, y0 + .022, y1 - .11, .76, 1.92, (.70, .73, .78))
            white, r = mat("fridge-shelf", (0, 0, 0), .5, emit=(.80, .83, .88), emit_strength=1.0), np.random.default_rng(6)
            for zz in (1.02, 1.30, 1.58):
                tag(box("fridge-shelf", (b - a - .08, y1 - y0 - .20, .008), ((a + b) / 2, y0 + .24, zz), white), light="none")
            for zz in (.765, 1.03, 1.31, 1.59):
                x = a + .10
                while x < b - .10:
                    hh, rr = r.uniform(.07, .20), r.uniform(.028, .045)
                    food = [(.46, .30, .20), (.30, .38, .24), (.52, .47, .38), (.40, .22, .20), (.55, .55, .56)][r.integers(5)]
                    tag(lathe("fridge-food", [(0, 0), (rr, 0), (rr, hh * .75), (rr * .55, hh * .86), (rr * .55, hh), (0, hh)], (x, y0 + r.uniform(.14, .30), zz), mat(f"food-{food}", (0, 0, 0), .6, emit=food, emit_strength=1.0), 14), light="none")
                    x += rr * 2 + r.uniform(.02, .09)
            for x in (a, b):
                box("fridge-cheek", (.030, y1 - y0 - .06, 1.86), (x + (.017 if x == a else -.017), (y0 + y1) / 2 + .02, .10), q, base=True)
            map_uv(box("fridge-top", (b - a - .006, .02, H - 1.965), ((a + b) / 2, y0 + .01, 1.96), m["cab"], .002, base=True), 1)
        else:
            map_uv(box("tall-door", (b - a - .006, .02, H - .152), ((a + b) / 2, y0 + .01, .15), q, .002, base=True), 1, (i * .3, 0))
            box("tall-kick", (b - a, .02, .15), ((a + b) / 2, y0 + .06, 0), c, base=True)


def on_the_benches(m):
    """Pots, board and crock along the back; plants and tap at the window."""
    z = TOP
    y = 2.60
    def glaze(c, r, h, at, foot=.80):
        tag(lathe("pot", [(0, 0), (r * foot, 0), (r * (foot + .06), .004), (r * .97, h * .16), (r, h * .30), (r, h * .97), (r * .985, h), (r * .92, h), (r * .91, h * .85), (0, h * .85)], at,
              mat(f"glaze-{c}", c, .6), 40), light="vertex")
    glaze((.325, .305, .305), .074, .130, (.094, y, z))
    g = Leaves(EYE, (.094, y), 7)
    for q in ("38,300 46,315", "42,289 53,310", "46,300 54,318", "54,283 58,305", "60,287 61,305", "70,287 64,308", "81,288 68,308", "88,297 70,315", "97,302 72,319", "96,311 72,322", "94,317 70,320",
              "92,326 70,325", "38,308 52,320", "38,318 52,325", "38,330 52,328", "74,297 65,314", "49,293 58,312", "84,305 68,318", "66,300 62,316", "44,322 55,327", "82,322 68,327", "56,306 60,322"):
        a, b = (tuple(map(float, k.split(","))) for k in q.split())
        base = (60 + (b[0] - 60) * .35, 334)
        g.leaf((base, b, a), g.r.uniform(5.5, 7.5), .30 + .45 * (334 - a[1]) / 50 + g.r.normal(0, .10), g.r.uniform(-.05, .03), .03, .6)
    g.mesh("spiky-leaves", leaf_tones((.09, .092, .065), (.205, .205, .125), (.42, .41, .26), (.66, .62, .45), straps=True))
    b = cutting_board(.208, .455, .018)
    for o in b:
        o.rotation_euler = (math.radians(-7) if o.name.startswith("board") and not o.name.startswith("board-h") else math.radians(83), 0, 0)
    b[1].location = (0, -.012 + math.sin(math.radians(7)) * .429, math.cos(math.radians(7)) * .429)
    move(b, (.250, 2.815, z + .002))
    move(utensils(.064, .158, seen_from(EYE.at, (.268, 2.615, z))), (.268, 2.615, z))
    move(hob(.94, .52, seen_from(EYE.at, (1.02, 2.587, z))), (1.02, 2.262 + .325, z))
    lathe("dark-crock", [(0, 0), (.070, 0), (.072, .003), (.072, .135), (.069, .138), (.065, .134), (.064, .05), (0, .05)], (2.215, 2.64, z), mat("dark-crock", (0.195, 0.180, 0.180), 0.6), 40)
    # the bush in the corner, behind the vase
    glaze((.305, .280, .270), .086, .182, (2.575, 2.645, z))
    g = Leaves(EYE, (2.575, 2.645), 22)
    for tip in ((606, 246), (621, 229), (632, 226), (648, 224), (662, 213), (676, 218), (690, 224), (703, 228), (715, 236), (716, 251), (709, 263), (713, 278), (700, 289), (611, 263), (618, 279), (629, 291), (641, 291),
                (688, 291), (655, 246), (672, 242), (687, 252), (644, 262), (660, 266), (634, 252), (700, 268), (676, 270), (650, 282), (668, 286), (625, 246), (694, 240)):
        foot = (665 + (tip[0] - 665) * .22, 300); mid = ((foot[0] * .45 + tip[0] * .55), 300 + (tip[1] - 300) * .68)
        tip = (tip[0], 300 - (300 - tip[1]) * .86)
        g.spray((foot, mid, tip), 15.5, .28 + .26 * (300 - tip[1]) / 75, g.r.uniform(-.13, .12), .34, 8.6, .0014, .44, .45)
    g.mesh("bush-leaves", leaf_tones((.085, .090, .068), (.205, .205, .135), (.40, .385, .25), (.52, .48, .36)), (.17, .16, .11))
    # on the sill: a small upright one and a big arching one
    at = (2.66, 1.312)
    glaze((.33, .305, .285), .064, .078, (*at, z), .90)
    g = Leaves(EYE, at, 23)
    for q in ("897,300", "892,310", "903,295", "912,284", "918,283", "908,303", "915,302", "922,303", "927,309", "900,309", "905,312", "918,311", "923,318", "896,320", "911,316"):
        a = tuple(map(float, q.split(",")))
        g.leaf(((910 + (a[0] - 910) * .55, 335), (910 + (a[0] - 910) * .85, (335 + a[1]) / 2), a), 6.0, .25 + .4 * (335 - a[1]) / 50 + g.r.normal(0, .1), g.r.uniform(-.04, .04), .01, .6)
    g.mesh("sill-leaves", leaf_tones((.085, .095, .075), (.18, .20, .12), (.36, .38, .22), (.55, .55, .50), straps=True))
    at = (2.655, -.012)
    move(tag(pot(.105, .168, "round", (.315, .290, .265), .6), light="vertex"), (*at, z + .008))
    lathe("saucer", [(0, 0), (.080, 0), (.092, .010), (.088, .012), (0, .008)], (*at, z), mat("saucer", (0.24, 0.225, 0.23), 0.5), 40)
    g = Leaves(EYE, at, 24)
    for q, wide, tone in (("1233,325 1224,296 1206,282 1186,275 1163,284 1134,309", 9, .55), ("1234,322 1218,303 1200,292 1180,289 1152,297", 8, .35), ("1232,316 1224,291 1212,271 1200,255 1181,240", 13.5, .62),
                          ("1240,318 1240,290 1238,268 1230,250 1218,227", 12, .50), ("1243,315 1247,282 1254,258 1264,238 1281,220", 14.5, .62), ("1245,320 1252,295 1264,281 1284,269 1302,268", 13.5, .55),
                          ("1246,325 1259,306 1276,300 1298,303", 10, .40), ("1230,322 1213,305 1197,304 1183,313 1167,327", 13.5, .48), ("1229,330 1211,324 1194,336 1183,352 1179,376", 13, .55),
                          ("1232,334 1222,333 1214,342 1211,352", 11, .42), ("1250,328 1266,313 1281,317 1294,331", 12, .42), ("1252,332 1265,327 1273,332 1275,344", 9, .35), ("1237,330 1234,306 1231,294 1236,289", 9, .50),
                          ("1240,331 1229,318 1217,312 1208,313", 7, .18), ("1244,331 1254,318 1262,313 1270,316", 7, .16), ("1238,330 1246,310 1250,300 1258,296", 7, .22)):
        g.leaf([tuple(map(float, k.split(","))) for k in q.split()], wide, tone, g.r.uniform(-.05, .05), g.r.uniform(-.09, .05), .5, 12)
    g.mesh("arching-leaves", leaf_tones((.085, .095, .070), (.185, .205, .125), (.30, .325, .195), (.50, .50, .43), straps=True))


def on_the_island():
    z = TOP + .0006
    tx, ty = .455, .372
    tray = mat("tray", (0.150, 0.135, 0.132), 0.42, 0.1)
    lathe("tray", [(0, 0), (.104, 0), (.124, .005), (.141, .024), (.147, .047), (.143, .049), (.136, .028), (.119, .011), (0, .009)], (tx, ty, z), tray, 72)
    to = math.degrees(math.atan2(EYE.at[1] - ty, EYE.at[0] - tx))
    gloss_ring("tray-lip", [(.1472, .0455), (.1470, .0492), (.1435, .0498)], (tx, ty, z), ((round((to - 78) % 360, 1), 50, (.24, .20, .18), 0), (round((to + 80) % 360, 1), 40, (.26, .21, .19), 0)), (.26, .23, .215), rot=(0, 0, 0), seg=72)
    vx, vy = .503, .432                                    # the jar stands toward the back of it
    move(shoulder_jar(.0600, .165, (EYE.at[0] - vx, EYE.at[1] - vy)), (vx, vy, z + .009))
    g = Leaves(EYE, (vx, vy), 31)
    for path, depth in (("521,400 518,338 499,300 487,268 473,234 467,227", .02), ("515,402 519,338 500,303 478,273 460,256 441,251", .08), ("511,398 517,338 500,309 480,297 455,290 434,287", -.05),
                        ("530,403 516,340 498,319 478,308 455,306 444,311", -.10), ("534,402 522,338 519,300 516,264 512,242 517,229", .10), ("517,404 524,338 527,296 530,263 528,238 530,224", -.02),
                        ("511,403 526,338 540,291 553,256 565,236 580,217", .04), ("523,404 527,338 545,301 560,276 577,259 594,252", .10), ("506,400 527,340 548,313 570,296 590,281 607,274", -.06),
                        ("538,404 527,341 546,326 558,320 567,330", -.09), ("526,402 525,338 536,311 545,290 549,264 551,247", -.09), ("541,400 518,341 508,327 494,323 486,326", .05),
                        ("528,398 521,338 510,310 500,285 498,262 494,248", -.10), ("520,398 526,338 538,316 556,304 574,303 585,307", .03), ("518,398 522,338 531,312 536,285 540,268", .08)):
        pts = [tuple(map(float, k.split(","))) for k in path.split()]
        g.spray([(x + 4 * (y < 320), y + 12 * (y < 320)) for x, y in pts[1:]], 13.0, .22, depth + .07, .16, 11.5, .0008, .52)
        g.spray(pts, 15.0, .56, depth, .42, 9.8, .0013, .52)
    g.mesh("vase-leaves", leaf_tones((.115, .115, .085), (.215, .21, .14), (.40, .375, .25), (.95, .86, .68)), (.215, .185, .130))
    for (mx, my), r, h, turn in (((.500, -.045), .047, .118, 148), ((.366, -.398), .045, .120, 150)):
        move(mug(r, h, None, seen_from(EYE.at, (mx, my, z), turn)), (mx, my, z), turn)
    at = (.9265, -.0015, z)
    move(espresso(seen_from(EYE.at, at, -90)), at, -90)


def lamps():
    for px, py, x, y in ((582, 53, .344, -.038), (813, 55, .750, -.274)):
        p = EYE.on(px, py, "y", y)
        move(pendant_dome(.150, H - p[2], 30, (EYE.at[0] - x, EYE.at[1] - y)), (p[0], y, p[2]))
        halo((p[0], y, p[2] - .004), .20, (1.0, .90, .78), .55)


SKY = (-650, -300, 5450, 520)              # the drawing outside, in the painting's pixels; past ONWARD it turns on round the room
ONWARD = 1400


@tex.cached
def kitchen_night(rect, cut, scale=1.0, seed=18):
    """Night city through wet air: one blue screen, a pink upright sign, dark crowns of trees, amber traffic. `cut` =
    (x0, x1) is the piece wanted."""
    s = Sheet(rect, scale)
    r = np.random.default_rng(seed)
    x0, _, x1, _ = rect
    s.sky([(-300, (.19, .19, .23)), (20, (.225, .225, .275)), (110, (.27, .27, .33)), (200, (.31, .30, .375)), (300, (.26, .25, .31)), (420, (.13, .125, .155))], .18, seed)

    def blocks(tone, lo, hi, step):
        def go(p):
            x = x0
            while x < x1:
                w = step * (.4 + r.random()); top = lo + (hi - lo) * r.random()
                p.rect(x, top, x + w, 520, tuple(q * r.uniform(.94, 1.06) for q in tone))
                x += w * (.7 + r.random() * .7)
        return go
    s.layer(blocks((.265, .255, .32), 150, 235, 50), 8)
    s.layer(lambda p: (p.rect(1185, 78, 1420, 520, (.165, .16, .20)), p.rect(1135, 128, 1200, 520, (.20, .195, .245)), p.rect(1210, 104, 1300, 520, (.145, .142, .178)), *(p.rect(x, y, x + w, 520, (.18, .175, .22)) for x, y, w in ((1700, 90, 130), (2300, 60, 110), (3150, 100, 160), (4200, 70, 120), (-420, 110, 110), (420, 120, 130)))), 5)

    def crown(p, x, y, rx, ry, c, n):
        for _ in range(n):
            a, q = r.uniform(0, 6.28), r.random() ** .5
            d = 1 + .2 * math.sin(3 * a + x) + .14 * math.sin(7 * a + y); t = r.uniform(3, 10) * (1.25 - q)
            p.dot(x + math.cos(a) * rx * q * d, y + math.sin(a) * ry * q * d, t, tuple(k * r.uniform(.88, 1.12) for k in c), t * r.uniform(.5, .9))
    s.layer(lambda p: [crown(p, x, y, a, b, (.145, .143, .175), n) for x, y, a, b, n in ((960, 172, 46, 40, 420), (985, 215, 50, 46, 420), (915, 232, 34, 40, 260), (1152, 188, 30, 40, 240), (1560, 200, 70, 44, 300), (2050, 190, 90, 50, 320), (2800, 205, 100, 50, 320), (3700, 195, 90, 48, 300), (700, 200, 60, 44, 260), (120, 195, 80, 44, 300))], 3.5)

    def specks(n, lo, hi, small, big, k):
        """Lights of a town through wet air: mostly amber, here and there white, blue or red."""
        out = []
        for _ in range(n):
            c = [(1, .74, .5), (1, .80, .60), (1, .88, .76), (.75, .8, 1), (1, .45, .55)][r.choice(5, p=(.36, .24, .16, .18, .06))]
            g = k * (.18 + .82 * r.random() ** 2.6)
            out.append((x0 + r.random() * (x1 - x0), lo + (hi - lo) * r.beta(2, 2), r.uniform(small, big), tuple(q * g for q in c)))
        return lambda p: [p.dot(*q) for q in out]
    s.light(specks(700, 165, 330, 1.1, 2.8, .66), 1.0, 9, .6, 1.0)
    s.layer(blocks((.165, .16, .195), 236, 300, 60), 6)
    s.light(specks(560, 220, 345, 1.1, 2.6, .62), 1.0, 9, .6, 1.0)
    s.layer(blocks((.115, .112, .138), 300, 345, 80), 6)

    def panels(p):
        p.rect(906, 160, 934, 174, (.74, .84, .95)); p.rect(896, 176, 944, 212, (.10, .11, .145))
        for i in range(5):
            p.rect(900, 180 + i * 7, 942, 183 + i * 7, (.25, .29, .37))
        p.rect(1162, 209, 1183, 223, (.52, .62, .82)); p.rect(1050, 154, 1075, 159, (.55, .48, .52))
        p.rect(1136, 215, 1146, 228, (.38, .46, .6)); p.rect(1000, 178, 1006, 210, (.34, .36, .46))
        for x, y, w, h in ((1720, 120, 60, 18), (2320, 100, 70, 14), (3180, 150, 90, 16), (4230, 120, 60, 20), (-400, 140, 70, 14), (450, 160, 60, 16), (2650, 210, 50, 9), (3900, 205, 60, 10)):
            p.rect(x, y, x + w, y + h, (.46, .54, .72))
        for x in (*np.arange(1330.0, x1 - 80, 130), *np.arange(x0 + 20, 840, 130)):          # office floors, some windows lit
            x += r.uniform(-40, 40); y, cols, rows = r.uniform(120, 215), r.integers(3, 8), r.integers(3, 8)
            for i in range(cols):
                for j in range(rows):
                    if r.random() < .40:
                        p.rect(x + i * 9, y + j * 11, x + i * 9 + 5, y + j * 11 + 5, (.36, .38, .47) if r.random() < .7 else (.62, .50, .40))
    s.light(panels, 1.9, 14, .5, .95)
    s.light(lambda p: (p.rect(1192, 160, 1214, 238, (.88, .42, .76), 2), p.rect(994, 235, 1003, 250, (.80, .35, .62)), p.rect(995, 256, 1003, 268, (.85, .35, .60)), p.rect(2940, 140, 2958, 206, (.62, .32, .58), 2)), 1.4, 22, .85, 1.0)
    s.layer(lambda p: p.rect(1196, 164, 1210, 234, (.42, .36, .40), 3), 1.4, True, .8)
    s.layer(lambda p: [p.rect(1198, 166 + i * 11.5, 1208, 174 + i * 11.5, (1, .90, 1), 2) for i in range(6)], .9, True, .7)

    def dots(p):
        for x, y, q, c in [(910, 260, 7.5, (1, .80, .56)), (1096, 262, 7, (1, .80, .56)), (994, 224, 6, (.95, .90, .74)), (972, 246, 5.5, (1, .84, .66)), (985, 245, 5, (1, .84, .66)),
                           (1060, 258, 5, (1, .82, .60)), (938, 300, 5, (.95, .66, .48)), (998, 290, 8, (.80, .50, .46)), (955, 249, 4.5, (.8, .58, .45)), (1042, 213, 5, (.70, .60, .50)),
                           (1050, 224, 4, (.72, .62, .55)), (940, 241, 5, (.62, .45, .38)), (1144, 327, 8, (.86, .48, .42)), (1249, 226, 7, (.60, .55, .50)), (1232, 88, 4, (.72, .80, .85)),
                           (1249, 87, 4.5, (.80, .88, .92)), (1171, 134, 4.5, (.55, .70, .80)), (1192, 120, 3, (.5, .6, .7)), (1270, 180, 5, (.45, .48, .55)), (1075, 227, 7, (.40, .46, .58)),
                           (1142, 268, 6, (.55, .48, .42)), (1140, 295, 7, (.62, .50, .44)), (1238, 300, 7, (.45, .38, .40)), (905, 235, 4, (.7, .5, .4)), (1085, 300, 6, (.5, .42, .46))]:
            p.dot(x, y, q * .9, tuple(v * .92 for v in c))
        for _ in range(110):
            x = r.uniform(1310, x1) if r.random() < .8 else r.uniform(x0, 860)
            g = r.uniform(.4, 1)
            p.dot(x, r.uniform(215, 320), r.uniform(2.5, 6.5), (g, g * .78, g * .57))
    s.light(dots, 1.7, 13, .6, 1.0)
    k0, k1 = (int(round((q - x0) * scale)) for q in cut)
    return s.image()[:, k0:k1]


def window_wall():
    a, b, z0, z1 = WINDOW
    frame = mat("window-frame", (0.092, 0.088, 0.102), 0.45, 0.3)
    mat("window-bead", (.17, .165, .19), .5)
    rain = mat("rain-glass", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=1.0, strings=1.0)
    w = window(b - a, z1 - z0, glass=rain, frame=.062, depth=.10, material=frame, mull=.040, split=[(b - .662) / (b - a), (b + .62) / (b - a)])
    move(w, (W / 2 + .045, (a + b) / 2, z0), -90)
    for y0, y1, stile in ((.665, b - .062, b - .075), (-.578, .620, -.565)):     # inner casements, none beside the post
        box("casement", (.05, .026, z1 - z0 - .12), (W / 2 + .03, stile, z0 + .06), frame, .003, base=True)
        for z in (z0 + .062, z1 - .088):
            box("casement", (.05, y1 - y0, .026), (W / 2 + .03, (y0 + y1) / 2, z), frame, .003, base=True)
    rev = mat("reveal", (0.38, 0.35, 0.36), 0.9)
    reveal("x", W / 2, (a, b), (z0, z1), .12, rev)
    trim = mat("trim", (0.52, 0.485, 0.53), 0.7)           # a slim casing all round, standing on the bench
    for y in (b + .034, a - .034):
        box("trim", (.018, .066, z1 - z0 + .066), (W / 2 - .008, y, z0), trim, .003, base=True)
    box("trim", (.018, b - a, .066), (W / 2 - .008, (a + b) / 2, z1), trim, .003, base=True)
    for y in (.620, -.640):                                # what the night lends the edge of the posts
        gloss_pipe("post-edge", [(W / 2 + .012, y, z0 + .07), (W / 2 + .012, y, z1 - .07)], .0045, EYE.at, ((0, (.20, .20, .27)), (1, (.15, .15, .20))), (), 5)
    x0, _, x1, _ = SKY
    round_card(HERO, SKY, 14, [(p, q, kitchen_night(SKY, (p, q))) for p, q in ((x0, ONWARD), (ONWARD, x1))], ONWARD, "city", foot=-.25)
    # what lies under the window, for someone who leans to the glass: wet paving and a hedge
    pave = mat("patio-pavers", (1, 1, 1), 0.4, image=tex.tiles((0.215, 0.205, 0.262), 3, 3, 14, 1024, grout=(0.030, 0.029, 0.042), gap=14, vary=0.34, stagger=0.5, veins=0.1, bevel=0.5))
    g = mesh_obj("patio-ground", [(W / 2 + .12, -11, -.12), (10, -11, -.12), (10, 11, -.12), (W / 2 + .12, 11, -.12)], [(0, 1, 2, 3)], pave)
    map_uv(g, .62)
    hedge = [move(shrub(.75 + .2 * (i % 3), 50 + i, 1.7, 150, (.20, .08), (.060, .066, .066), 5), (x, y, -.12)) for i, (x, y) in enumerate([(9.4, y) for y in np.arange(-8, 9, 1.7)])]
    tag([g, *(o for q in hedge for o in q)], part="vista")
    tag(g, texel=.3)


def rest_of_room(m):
    """Out of the picture: a round breakfast table by the way in, and a runner by the sink."""
    x, y = -1.95, .35
    fm = black_metal()
    lathe("breakfast-top", [(0, .715), (.44, .715), (.45, .722), (.45, .738), (.44, .745), (0, .745)], (x, y, 0), m["timber"], 56)
    lathe("breakfast-stem", [(0, 0), (.24, 0), (.24, .012), (.04, .03), (.03, .06), (.03, .70), (.10, .715), (0, .715)], (x, y, 0), fm, 36)
    for a in (25, 205):
        move(stool(.19, .46, .06), (x + math.cos(math.radians(a)) * .62, y + math.sin(math.radians(a)) * .62, 0))
    move(tag(vase_stems(.16, 41, .13, 7, (.036, .02), "leaf", .045, .11, "round", (.2, .185, .185)), light="vertex"), (x, y, .745))
    # the corner behind him: a lamp over the little table, a picture, a shelf of jars, and the three doors
    lamp = pendant_dome(.13, .92, 9, (.5, -3), 118, soft=.8)
    move(lamp, (x, y, H - .92))
    move(picture(.60, .80, ink_print(21, 480, 640), .085, .022, .03, 93, (.44, .41, .405)), (-W / 2 + .001, 1.25, 1.52), 90)
    move(picture(.80, .60, misty_view(22, 640, 480, hi=(.48, .44, .42)), .080, .022, .03, 94, (.44, .41, .405)), (1.75, -D / 2 + .001, 1.55), 180)
    board = mat("shelf-oak", (1, 1, 1), .6, image=tex.wood((.30, .215, .165), .6, 31, 1024, 14))
    for z in (1.32, 1.68):
        map_uv(box("jar-shelf", (.95, .16, .024), (-.55, -D / 2 + .081, z), board, .002, base=True), 1.0)
        r = np.random.default_rng(int(z * 10))
        for i in range(6):
            q, tall = r.uniform(.035, .050), r.uniform(.09, .19)
            c = [(.33, .305, .295), (.22, .205, .20), (.42, .36, .31), (.27, .27, .25)][r.integers(4)]
            tag(lathe("jar-stored", [(0, 0), (q, 0), (q, tall * .82), (q * .8, tall * .9), (q * .8, tall), (0, tall)], (-.95 + i * .16, -D / 2 + .085, z + .024), mat(f"jar-{c}", c, .5), 20), light="vertex")
    leaf, trim, plain, boards = mat("room-door", (1, 1, 1), .6, image=veneer((.205, .185, .178), 32, 1024, .12)), mat("skirting", (0.34, 0.32, 0.335), 0.6), mat("nook-wall", (.40, .38, .385), .95), mat("nook-floor", (.33, .245, .205), .6)
    out = lambda to, span, at, turn, hinge, *k: doorway(to, at, turn, leaf, trim, plain, boards, span[1] - span[0], 2.06, hinge, *k)
    out("hallway", HALL, (-W / 2, sum(HALL) / 2, 0), 90, "right")
    out("lounge-room", LOUNGE, (sum(LOUNGE) / 2, -D / 2, 0), 180, "right")
    for o in out("patio", PATIO, (W / 2, sum(PATIO) / 2, 0), -90, "left"):
        if o.name.startswith("nook"):                      # this one opens on the night itself
            bpy.data.objects.remove(o)
    rug_m = mat("runner", (1, 1, 1), 0.98, image=woven_runner((.44, .38, .36), 6, 1024, 40))
    map_uv(box("runner", (.62, 1.9, .010), (1.90, .35, 0), rug_m, .004, base=True), (1 / .62, 1 / .62))


def build():
    ambient((0.69, 0.69, 0.745), 1.0)
    m = materials()
    wall = mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.44, 0.415, 0.42), 1, 0.08), scale=(1, 1))
    ceil = mat("ceiling", (1, 1, 1), 0.95, image=tex.plaster((0.44, 0.41, 0.415), 4, 0.06))
    floor = mat("floor", (1, 1, 1), 0.5, image=long_boards((0.52, 0.385, 0.32), 6, 5, 1024, .4, .10))
    room_shell(W, D, H, wall, floor, ceil, right=[WINDOW, (*PATIO, 0, 2.06)], left=[(*HALL, 0, 2.06)], front=[(*LOUNGE, 0, 2.06)], skirting=mat("skirting", (0.34, 0.32, 0.335), 0.6))
    splashback(m); benches(m); cupboards(m); hood(); tower(m); island(m)
    on_the_benches(m); on_the_island(); lamps(); window_wall(); rest_of_room(m)
    for x, y in ((.222, -.945), (.800, -.962)):
        move(stool(.188, .757, .072, (EYE.at[0] - x, EYE.at[1] - y)), (x, y, 0))

    area("window-light", (W / 2 - .08, .1, 1.6), (0, .1, .8), (.60, .57, .80), 25, (3.2, 1.2))
    area("island-cool", (2.25, .10, 1.75), (1.20, -.1, TOP), (.60, .57, .95), 19, (.3, 1.6))
    x, y, _ = EYE.on(596, 462, "z", TOP)                    # the pendants' pool in the middle of the island
    spot("island-pool", (x, y, 1.62), (x, y, TOP), LAMP, 9, 58, 1.0, .10)
    area("floor-light", (-1.1, 1.0, 2.4), (-.75, 1.5, 0), LAMP, 22, (.5, .5))
    area("bench-light", (1.3, 2.36, 1.57), (1.3, 2.42, TOP), LAMP, 9, (2.6, .2))
    area("sill-light", (2.35, .3, 1.95), (2.62, .3, TOP), (.66, .64, .78), 13, (.3, 2.4))
    area("room-light", (-.6, -1.2, 2.55), (.2, -.2, .6), LAMP, 14, (2.4, 2.0))
    area("recess-light", (.60, -1.0, .30), (.60, -.45, .56), (.95, .90, .92), 5.5, (1.3, .4))
    area("front-fill", (.6, -2.55, 1.9), (.7, -.9, .55), (1, .93, .90), 9, (1.6, 1.0))
    hero(*HERO)
    someone("stool", (.815, -.930, .735), (-.75, -2.2), "sit", ("stool", "sitting", "coffee", "breakfast", "talking"))
    someone("hob", (1.00, 1.84, 0), (-.5, -.8), "stand", ("cooking", "stove", "dinner", "kettle"))
    someone("sink", (1.88, .32, 0), (.1, -1.4), "stand", ("dishes", "sink", "washing up", "water"))
    someone("island-end", (.36, 1.44, 0), (-.6, -.9), "lean", ("leaning", "chatting", "tea", "waiting"))
    usable("coffee", (.93, 0, TOP + .2), (.70, -.98, 0))
    usable("stove", (1.02, 2.587, TOP), (1.02, 1.75, 0))
    usable("oven", (-.415, BACK_Y, 1.25), (-.415, 1.45, 0), "oven-upper")
    usable("oven", (-.415, BACK_Y, .70), (-.415, 1.35, 0), "oven-lower", "oven-below")
    usable("fridge", (-1.18, BACK_Y, 1.25), (-1.10, 1.45, 0), "fridge")
    usable("tap", (2.80, .85, TOP + .25), (1.92, .85, 0), "tap-sink")
    usable("sit", (.815, -.980, .757), (1.0, -1.55, 0), name="stool")
    usable("drawer", (.24, BACK_Y, .76), (.24, 1.55, 0), "drawer-3")
    usable("lamp", (-1.95, .35, 1.75), (-1.45, -.35, 0), name="table-lamp")
    return {"limits": {"yaw": .42, "left": .42, "up": .30, "down": .10}, "waterLevel": TOP, "probe": [0.2, 1.35, 0.6], "halo": 0.3, "look": {"bloom": .25, "brush": .25, "neutral": .5, "ink": .45, "lift": [.002, .002, .003]},
            "key": {"power": 1.6, "side": -1}, "rim": {"from": [4, 2.6, -2], "color": "#a89ad0", "power": .35}}
