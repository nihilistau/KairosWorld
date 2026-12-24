"""What the garage is drawn and built from: the tool wall, the shutter, the desk lamp, jars, cartons, rain on the open doorway.

Flat things that the painter drew with a pen (tools on their board, the slats) are drawn here too, in his pixels, and laid on
real surfaces in the room: a plane keeps the right shapes from anywhere, because the drawing is taken through his eye."""

import math

import numpy as np
from PIL import Image

from kw3d import tex
from kw3d.core import *
from kw3d.drawn import *
from kw3d.fixtures import *
from kw3d.props import *

# -- the tool wall ------------------------------------------------------------------------------------------

BOARD = (0, 80, 362, 320)
BOARD_TONES = [(14, 100, 27, 26, 31), (14, 200, 29, 29, 31), (14, 290, 62, 52, 47), (50, 112, 29, 29, 32), (92, 150, 27, 26, 31), (145, 170, 29, 29, 31), (170, 130, 28, 27, 32), (230, 140, 29, 28, 33), (300, 150, 28, 27, 32),
               (345, 160, 28, 27, 32), (40, 210, 28, 28, 30), (110, 215, 33, 33, 35), (150, 225, 35, 35, 36), (190, 235, 31, 31, 33), (300, 225, 30, 30, 33), (345, 225, 27, 26, 29), (45, 290, 71, 58, 50), (80, 285, 117, 95, 82),
               (110, 295, 92, 74, 65), (140, 300, 59, 49, 47), (170, 290, 38, 34, 35), (230, 300, 34, 33, 35), (300, 300, 29, 28, 33), (345, 300, 27, 26, 31), (100, 275, 128, 104, 89), (35, 260, 34, 32, 32), (75, 215, 30, 30, 32)]


def _board_edge(x):
    """The board's top edge in the painting at x, and its foot."""
    return 89 + (x - 5) * .1576, 310


def _spanner(x, top, foot, head=4.2, lean=0.0):
    """Shapes of a double-ended spanner drawn in ink: outline, body, its light and its shaded side."""
    a, b = (x + lean, top + head), (x, foot - head * 1.3)
    jaw = lambda p, r, s: ("arc", p[0], p[1], r, r, *((132, 408) if s < 0 else (312, 588)), r * .52)
    shade = [("line", [a, b], 3.0)] + [jaw(a, head, 1), jaw(b, head * 1.45, -1)]
    return {"ink": [("line", [a, b], 4.6), jaw(a, head + .8, 1), jaw(b, head * 1.45 + .8, -1)], "body": shade,
            "light": [("line", [(a[0] - .7, a[1] + head), (b[0] - .7, b[1] - head)], .9), ("arc", *a, head - .5, head - .5, 180, 300, .8), ("arc", *b, head * 1.45 - .6, head * 1.45 - .6, 170, 262, .9)],
            "dark": [("line", [(a[0] + 1.1, a[1] + head), (b[0] + 1.1, b[1] - head)], .7)]}


def _pliers(x, top, foot, wide=8, nose=4.5):
    """Pliers hung by the jaws: polished head, two bowed handles."""
    j = top + (foot - top) * .42
    grip = [("line", [(x + s * 1.6, j - 3), (x + s * wide * .72, j + 8), (x + s * wide * .95, j + 22), (x + s * wide, foot)], 2.6) for s in (-1, 1)]
    head = [("poly", [(x - 1, top), (x + 1.4, top), (x + nose, j - 14), (x + nose * .8, j - 6), (x + 2, j + 1), (x - 2, j + 1), (x - nose * .8, j - 6), (x - nose, j - 14)])]
    return {"ink": [(k, p, w + 1.6) for k, p, w in grip] + [("line", head[0][1] + head[0][1][:1], 1.6)], "grip": grip, "body": head,
            "light": [("line", [(x - .4, top + 2), (x - nose + 1.2, j - 14), (x - 2.4, j - 5)], .9), ("arc", x, j - 5, 2.4, 2.4, 0, 360, .7)] + [("line", [(p[1][0] - .6, p[1][1]), (p[2][0] - .7, p[2][1])], .6) for _, p, _ in grip],
            "dark": [("line", [(x + .4, top + 1), (x + .4, j - 10)], .8)]}


def _bar(x, top, foot, wide, ring=True, sleeve=None):
    """A file, chisel or ring bar: a flat stroke with a hole or a dark sleeve."""
    s = {"ink": [("line", [(x, top), (x, foot)], wide + 1.6)], "body": [("line", [(x, top), (x, foot)], wide)], "light": [("line", [(x - wide * .22, top + 5), (x - wide * .22, foot - 2)], max(.7, wide * .28))], "dark": [("line", [(x + wide * .34, top + 4), (x + wide * .34, foot - 3)], .6)]}
    if ring:
        s["dark"].append(("dot", x, top + wide * .3, wide * .26))
    if sleeve:
        s["grip"] = [("line", [(x, foot - sleeve), (x, foot)], wide)]
    return s


def _tools():
    """Every tool on the board as the painting has it: (shapes, colour of the metal, colour of the grips)."""
    steel_, soft, black, red, tan = (92, 87, 89), (66, 62, 65), (30, 29, 33), (56, 43, 42), (70, 60, 55)
    out = [(_spanner(x, a, b, h, lean), steel_, black) for x, a, b, h, lean in ((27, 118, 210, 4.4, 1), (43, 116, 208, 4.4, 0), (60, 118, 206, 4.4, 0), (80, 121, 207, 4.0, 0), (95, 123, 206, 4.0, 3), (108, 124, 206, 3.8, 0), (121, 126, 212, 3.8, 1), (133, 128, 206, 3.8, 0))]
    out += [(_bar(153, 137, 209, 4, True, 15), (96, 90, 90), (62, 50, 48))]
    out += [(_pliers(x, a, b, w, n), (78, 74, 77), g) for x, a, b, w, n, g in ((184, 144, 212, 7, 5, (44, 40, 42)), (203, 145, 201, 6.5, 4, black), (221, 146, 208, 7, 4, (66, 53, 50)), (243, 155, 212, 7, 4.6, black))]
    out += [(_bar(265, 156, 202, 4.6, False), (66, 55, 54), red), (_spanner(281, 157, 217, 3, 0), soft, black), (_spanner(296, 160, 219, 3.2, 0), (62, 49, 48), red)]
    out += [({"ink": [("line", [(315, 164), (354, 172)], 3.6)], "body": [("line", [(315, 164), (354, 172)], 1.8), ("dot", 318, 165, 2.6), ("dot", 331, 166, 2.2), ("dot", 346, 169, 2.2)], "light": [("line", [(316, 163.4), (353, 171)], .6)]}, (52, 49, 52), black)]
    out += [(_bar(318, 172, 224, 1.6, False), soft, black), (_bar(331, 172, 218, 4.4, False), (54, 43, 42), red), (_bar(337, 172, 224, 1.6, False), soft, black), (_bar(346, 174, 222, 3.6, False), (62, 50, 48), red)]
    # the lower row
    out += [({"ink": [("line", [(29, 226), (29, 297)], 4.2), ("arc", 29, 227, 5, 6, 0, 360, 3)], "body": [("line", [(29, 230), (29, 268)], 3), ("line", [(29, 272), (29, 297)], 2), ("arc", 29, 227, 4.2, 5.2, -60, 240, 2.4)], "light": [("line", [(28.2, 234), (28.2, 266)], .9)], "dark": [("line", [(26, 270), (32, 270)], 1.6)]}, (74, 68, 68), black)]
    out += [({"ink": [("poly", [(40, 223), (59, 226), (60, 235), (41, 233)])], "body": [("poly", [(41.4, 224.4), (57.6, 227), (58, 233), (42, 231.6)])], "light": [("line", [(42, 225), (57, 227.4)], .7)]}, tan, black)]
    out += [(_bar(132, 258, 288, 5, False), (82, 75, 74), black), (_bar(139.5, 258, 284, 2, False), soft, black)]
    out += [(_spanner(152, 254, 303, 2.6, 0), (84, 78, 78), black), (_bar(162, 257, 301, 2.6, True), (78, 72, 73), black), (_bar(166, 256, 294, 1.8, False), soft, black)]
    out += [({"ink": [("line", [(175.6, 262), (175.6, 299)], 3), ("line", [(180.6, 262), (180.6, 299)], 3), ("arc", 178, 299, 4.6, 5.6, -10, 190, 3.2), ("line", [(174, 259), (184, 260)], 5)], "body": [("line", [(175.6, 268), (175.6, 299)], 1.5), ("line", [(180.6, 268), (180.6, 299)], 1.5), ("arc", 178, 299, 3.8, 4.8, 0, 180, 1.6)], "light": [("line", [(175.2, 270), (175.2, 297)], .7)]}, (96, 88, 87), black)]
    out += [(_bar(198, 238, 288, 2, True), (44, 42, 46), black), (_bar(212, 228, 290, 5.4, True), (90, 84, 86), black), (_bar(222, 228, 286, 4.2, True), (70, 66, 69), black), (_bar(234, 235, 291, 4.2, True), (74, 69, 71), black)]
    out += [(_bar(249, 236, 292, 7, True), (60, 56, 59), black), (_bar(257, 238, 293, 4.6, False), (66, 62, 64), black), (_bar(264, 240, 286, 2.4, True), (42, 40, 44), black), (_bar(271, 238, 292, 3, False), (82, 76, 78), black), (_bar(281, 256, 280, 2.4, False), (74, 69, 72), black)]
    out += [(_pliers(287, 247, 292, 4.5, 2.6), (54, 51, 54), black)]
    return out


@tex.cached
def board_strokes(k=5, seed=3):
    """The perforated board: its tones by the lamp, a grid of holes with a lit lower lip, the tools' shadows."""
    d = Drawing(BOARD, k).tones(BOARD_TONES)
    grit = tex.fbm(1024, 1024, 60, 60, 4, seed); d.rgb *= .95 + .10 * np.tile(grit, (2, 2))[:d.h, :d.w, None]
    holes, lips = [], []
    for i in range(48):                                    # the holes stand closer together as the wall runs away from him
        u = i / 47; x = 17 + 333 * (u * (1.16 - .16 * u))
        a, b = _board_edge(x)
        for j in range(17):
            y = a + 7 + (b - a - 14) * j / 16
            holes.append(("dot", x, y, .95)); lips.append(("arc", x, y, 1.15, 1.15, 25, 155, .45))
    d.layer(holes, (9, 9, 12), .18, .9).layer(lips, (80, 74, 74), .2, .45)
    for shapes, *_ in _tools():                            # thrown down and to the right of each
        moved = [(kind, [(x + 2.2, y + 2.4) for x, y in v[0]], *v[1:]) if kind in ("line", "poly") else (kind, v[0] + 2.2, v[1] + 2.4, *v[2:]) for kind, *v in shapes["ink"]]
        d.layer(moved, (9, 9, 12), 1.3, .62)
    a, b, c, e = (5, 89), (354, 144), (354, 310), (5, 310)
    d.layer([("line", [a, b], 3.2), ("line", [b, c], 3), ("line", [e, c], 3.4), ("line", [a, e], 4)], (19, 18, 22), .3, .9)
    return d.layer([("line", [(6, 91), (353, 145.6)], .6), ("line", [(352, 146), (352, 308)], .5)], (58, 55, 60), .2, .6).layer([("line", [(8, 307.6), (150, 307.6)], .7)], (120, 98, 86), .3, .5).picture()


@tex.cached
def tool_strokes(k=5):
    """The tools alone, on nothing: they hang a little way off the board."""
    d = Drawing(BOARD, k); d.rgb[:] = INK; d.alpha[:] = 0
    lamp = np.array((88, 290.))
    for shapes, metal, grip in _tools():
        x, y = np.mean(np.array(shapes["ink"][0][1], float), axis=0)
        warm = np.array((.97, .95, .95)) * (1 + .22 * math.exp(-np.linalg.norm(lamp - (x, y)) / 60)) * (1.05 if y < 200 and x < 160 else .92)
        d.layer(shapes["ink"], INK, .15, .95)
        if "grip" in shapes:
            d.layer(shapes["grip"], np.array(grip) * warm, .15)
        d.layer(shapes["body"], np.array(metal) * .88 * warm, .15)
        d.layer(shapes.get("dark", []), np.array(metal) * .34, .18, .85)
        d.layer(shapes["light"], np.minimum(np.array(metal) * 1.85 * warm, 215), .14, .95)
    return d.picture(True)


def tool_wall(eye, W, at=(-2.302, .636), z=(1.182, 2.288)):
    """The board and its tools on the left wall."""
    place = lambda x: lambda u, v: (x, u, v)
    us, vs = np.linspace(*at, 25), np.linspace(*z, 9)
    face = drawn("tool-board", eye, *sheet(place(-W / 2 + .024), us, vs), BOARD, board_strokes())
    tools = drawn("tools", eye, *sheet(place(-W / 2 + .050), us, vs), BOARD, tool_strokes(), True)
    tools.visible_shadow = False
    frame = mat("peg-frame", (0.085, 0.082, 0.090), 0.5)
    mid, half = (at[0] + at[1]) / 2, (at[1] - at[0]) / 2
    rim = [box("peg-frame", s, p, frame, .002) for s, p in (((.022, 2 * half, .006), (-W / 2 + .012, mid, z[0] - .003)), ((.022, 2 * half, .006), (-W / 2 + .012, mid, z[1] + .003)), ((.022, .006, z[1] - z[0]), (-W / 2 + .012, at[0] - .003, (z[0] + z[1]) / 2)), ((.022, .006, z[1] - z[0]), (-W / 2 + .012, at[1] + .003, (z[0] + z[1]) / 2)))]
    return [face, tools, *rim]


# -- the shutter -------------------------------------------------------------------------------------------

BACK = (470, 40, 1262, 420)
WALL_TONES = [(600, 90, 31, 29, 34), (700, 85, 42, 41, 46), (800, 78, 53, 51, 54), (850, 74, 55, 53, 56), (900, 76, 46, 45, 47), (1000, 70, 37, 36, 41), (1150, 62, 33, 32, 38), (1240, 60, 30, 29, 34), (560, 100, 29, 28, 33), (580, 200, 39, 37, 44), (560, 300, 40, 38, 45), (500, 200, 36, 34, 40),
              (1210, 150, 33, 32, 37), (1235, 100, 30, 29, 34), (1235, 250, 47, 45, 51), (1240, 350, 46, 45, 51), (1235, 400, 45, 44, 50)]
SLAT_TONES = [(630, 150, 32, 31, 36), (640, 200, 40, 38, 43), (800, 150, 43, 41, 46), (800, 200, 48, 45, 50), (1000, 130, 52, 48, 52), (1000, 155, 73, 67, 71), (1000, 200, 60, 57, 62), (1100, 160, 44, 42, 48), (1100, 185, 56, 54, 59), (1190, 130, 36, 35, 40), (1190, 190, 48, 46, 52)]
HOOD_TONES = [(600, 110, 32, 31, 36), (620, 110, 34, 33, 38), (720, 105, 48, 46, 49), (800, 100, 80, 75, 74), (850, 98, 108, 97, 94), (910, 95, 100, 89, 86), (1000, 88, 72, 65, 66), (1080, 85, 46, 44, 48), (1150, 80, 35, 34, 40), (1210, 80, 33, 32, 38)]


@tex.cached
def back_wall_strokes(k=2.5, seed=8):
    """The wall round the doorway, with the ceiling's shade along it."""
    d = Drawing(BACK, k).tones(WALL_TONES)
    d.rgb *= (.92 + .16 * tex.strokes(2048, 2048, 2600, 220, 9, seed, .4, .5)[:d.h, :d.w, None])
    return d.layer([("line", [(596, 101), (1214, 61)], 5)], (15, 14, 18), 3, .6).layer([("line", [(612, 146), (616, 420)], 5), ("line", [(1217, 112), (1214, 420)], 4)], (18, 17, 21), 2, .6).picture()


@tex.cached
def shutter_strokes(k=3, seed=5):
    """The curtain of flat slats, each with a thin dark joint, a lit upper lip and long brushed lines."""
    d = Drawing(BACK, k).tones(SLAT_TONES)
    d.rgb *= .90 + .20 * tex.strokes(2560, 2560, 2600, 500, 5, seed, 0, .5)[:d.h, :d.w, None]
    left, right = lambda j: 135.5 + 11.55 * j, lambda j: 98.6 + 11.95 * j
    rows = range(1, 9)
    ends = lambda j, e: [(612, left(j) + e), (1206, right(j) + e)]
    d.rgb *= 1.10
    d.layer([("line", ends(j, -1.8), 2) for j in rows], (24, 23, 27), .8, .45)
    d.layer([("line", ends(j, 0), 1.35) for j in rows], (15, 14, 18), .25, .92)
    d.layer([("line", ends(j, 1.7), .8) for j in rows], (92, 86, 90), .25, .5)
    d.layer([("poly", [(600, 133), (1212, 95), (1212, 112), (600, 150)])], (17, 16, 20), 3.5, .72)               # the shade its housing throws
    return d.layer([("line", [(612, 220), (1206, 205.6)], 2.4)], (54, 51, 58), .3, .9).layer([("line", [(612, 221.6), (1206, 207)], .9)], (150, 144, 160), .25, .85).picture()


@tex.cached
def hood_strokes(k=3, seed=6):
    """The housing's face: brushed steel with the tube's warm light across it, darker where it turns under."""
    d = Drawing(BACK, k).tones(HOOD_TONES)
    d.rgb *= .88 + .24 * tex.strokes(2560, 2560, 2600, 420, 4, seed, 0, .5)[:d.h, :d.w, None]
    d.layer([("poly", [(590, 125), (1220, 86), (1220, 118), (590, 150)])], (27, 25, 30), 1.2, .62)
    d.layer([("line", [(590, 124), (1220, 85)], 1.2)], (18, 17, 21), .35, .8).layer([("line", [(590, 106.6), (1220, 65.6)], 1)], (96, 90, 92), .3, .55)
    return d.layer([("line", [(590, 139.6), (1220, 107)], 1.6)], (12, 11, 15), .4, .9).picture()


def shutter(eye, y, x0, x1, low, top):
    """A roller shutter part way down on the back wall at `y`: curtain (it slides up behind the wall), side channels, housing."""
    rail, dark = mat("shutter-rail", (0.27, 0.262, 0.295), 0.5), mat("shutter-roll", (0.17, 0.165, 0.18), 0.6)
    us = np.linspace(x0 - .02, x1 + .02, 17)
    curtain = [drawn("shutter", eye, *sheet(lambda u, v: (u, y + .030, v), us, np.linspace(low, top + .05, 6)), BACK, shutter_strokes()),
               box("shutter-foot", (x1 - x0, .034, .036), ((x0 + x1) / 2, y + .040, low + .016), rail, .005)]
    behind = mesh_obj("shutter-outside", [(x0 - .02, y + .034, low), (x1 + .02, y + .034, low), (x1 + .02, y + .034, top + .05), (x0 - .02, y + .034, top + .05)], [(3, 2, 1, 0)], rail); curtain.append(own_paint(tag(behind, light="vertex")))
    a, b, z0, z1, deep = x0 - .20, x1 + .105, top, top + .315, .13
    ends = np.linspace(a, b, 17)
    out = [drawn("shutter-box", eye, *sheet(lambda u, v: (u, y - deep, v), ends, (z0 + .012, (z0 + z1) / 2, z1)), BACK, hood_strokes())]
    out += [mesh_obj("shutter-box", [(a, y - deep, z1), (b, y - deep, z1), (b, y, z1), (a, y, z1)], [(0, 1, 2, 3)], rail), mesh_obj("shutter-box", [(a, y - deep, z0 + .012), (b, y - deep, z0 + .012), (b, y, z0), (a, y, z0)], [(3, 2, 1, 0)], dark)]
    for x in (a, b):
        out.append(box("shutter-cheek", (.030, deep + .03, z1 - z0 + .045), (x, y - deep / 2 - .006, (z0 + z1) / 2), rail, .012))
        out += catch_light([(x - .011, y - deep - .023, z0 + .02), (x - .011, y - deep - .023, z1 - .02)], .004, (0.34, 0.33, 0.35))
    for s, x in ((-1, x0), (1, x1)):
        out.append(box("shutter-rail", (.085, .06, top), (x + s * .036, y - .012, top / 2), rail, .004))
        out += catch_light([(x - s * .008, y - .043, .02), (x - s * .008, y - .043, low)], .006, (0.78, 0.76, 0.92))
    out.append(box("door-sill", (x1 - x0 + .1, .09, .035), ((x0 + x1) / 2, y, .017), rail, .005))
    movable(curtain, "shutter-home", "slide", ((x0 + x1) / 2, y, low), top - low - .03, "up", closed=-(low - .04))
    return out + curtain


# -- rain and the lane --------------------------------------------------------------------------------------

@tex.cached
def lane_strokes(rect, k=2, seed=31):
    """`lane_night` with its far lamps drawn softly down the wet lane, under fine level ripples."""
    d = Drawing(rect, k)
    d.rgb = np.asarray(Image.open(lane_night(rect, k, rain=False, trails=False)).convert("RGB").resize((d.w, d.h)), np.float32) * 1.36
    r = np.random.default_rng(seed)
    for x, y0, y1, w, c, p in ((1056, 388, 436, 3.5, (150, 112, 94), .8), (1141, 384, 462, 7, (150, 116, 102), .85), (1130, 390, 450, 3, (112, 90, 84), .6), (1152, 388, 456, 3, (112, 90, 84), .6), (1018, 384, 404, 3, (120, 120, 140), .6), (927, 384, 410, 4, (120, 120, 140), .5), (1290, 385, 450, 8, (130, 100, 80), .6)):
        d.layer([("line", [(x, y0), (x, y1)], w)], c, 3.2, p * .6).layer([("line", [(x + r.normal() * w * .3 - w * .5, y), (x + r.normal() * w * .3 + w * .5, y)], .9) for y in np.arange(y0, y1, 2.6)], c, .6, p * .7)
    lines = lambda n, long: [("line", [(x := rect[0] + r.random() * (rect[2] - rect[0]), y := 383 + 130 * r.random() ** 1.3), (x + long * (.3 + r.random()), y + r.normal() * .4)], .45 + .4 * r.random()) for _ in range(n)]
    d.layer(lines(900, 34), (112, 110, 134), .35, .30).layer(lines(700, 40), (30, 30, 38), .4, .35).layer(lines(120, 26), (168, 166, 186), .3, .35)
    return d.layer([("line", [(1040, 441), (1096, 402)], 1.2)], (112, 110, 128), .5, .5).picture(lit=False)


def lane(eye, image, rect, y, strength=.68, radius=23.0):
    """The lane beyond the doorway: its picture on the wet ground from the sill outward, and above that on a drum round the
    room, mirrored on to either side, so that it goes on wherever one stands."""
    m = mat("lane-picture", (0, 0, 0), 1.0, emit="image", image=image, emit_strength=strength, double=True)
    x0, y0, x1, y1 = rect
    def uv(p):
        q = eye.see(np.array([p], float))[0]
        u, v = (q[0] - x0) / (x1 - x0), 1 - (q[1] - y0) / (y1 - y0)
        u = abs((u + 1) % 2 - 1)
        return min(max(u, .003), .997), min(max(v, .004), .996)
    ways = np.linspace(-math.pi / 2, math.pi / 2, 61)
    ring = lambda r, z: [(r * math.sin(a), y + r * math.cos(a), z) for a in ways]
    pts, faces = [], []
    ground = [ring(r, -.03) for r in (.03, .3, .8, 1.6, 3, 5, 8, 12, 17, radius)]
    for rows in (ground, [ring(radius, z) for z in (-.03, .6, 1.5, 3, 5, 8, 12)]):
        first = len(pts); pts += [p for row in rows for p in row]
        faces += [(k, k + 61, k + 62, k + 1) for j in range(len(rows) - 1) for i in range(60) for k in [first + j * 61 + i]]
    o = mesh_obj("lane", pts, faces, m, [uv(p) for p in pts], True)
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista", fx="backdrop")


# -- things on the bench -------------------------------------------------------------------------------------

def bench_lamp(eye, foot, rim, cap, radius, bend, base=.112):
    """The lamp in black enamel: a round foot, a steel stem that bends to a rounded bell. `rim` and `cap` are the middle of its
    mouth and of its top."""
    rim, cap, foot = Vector(rim), Vector(cap), Vector(foot)
    axis = cap - rim; L = axis.length / radius
    prof = [(.0, L), (.30, L), (.335, L - .05), (.345, L * .73), (.42, L * .70), (.60, L * .655), (.76, L * .57), (.88, L * .44), (.955, L * .27), (.99, L * .10), (1.0, 0)]
    turn = Vector((0, 0, 1)).rotation_difference(axis.normalized())
    face = math.atan2(eye.at.y - foot.y, eye.at.x - foot.x) / (2 * math.pi) % 1       # where round it the painter looks from
    ring = lambda *s: tuple(((face + a) % 1, w, c, p) for a, w, c, p in s)
    enamel_ = gloss("lamp-enamel", (24, 23, 27), ring((.055, .016, (150, 140, 134), .85), (.085, .010, (70, 66, 68), .7), (-.11, .030, (52, 49, 53), .8), (.16, .02, (44, 41, 44), .7)))
    steel_ = gloss("lamp-steel", (38, 34, 34), ring((.03, .055, (158, 138, 124), .9), (-.10, .04, (92, 80, 74), .8)))
    shell = lathe("lamp-shade", [(r * radius, z * radius) for r, z in prof][::-1], (0, 0, 0), enamel_, 64, 40)
    lip = lathe("lamp-lip", [(radius * 1.0, 0), (radius * 1.012, .004), (radius * 1.0, .008)], (0, 0, 0), gloss("lamp-lip", (60, 53, 50), ring((.03, .10, (190, 170, 152), .9))), 64)
    glow = mat("shade-inside", (0, 0, 0), 0.8, emit=(1.0, 0.86, 0.72), emit_strength=.95, double=True)
    core = mat("shade-core", (0, 0, 0), 0.8, emit=(1.0, 0.97, 0.90), emit_strength=1.35, double=True)
    inner = lathe("lamp-shade-in", [(radius * .975, .004), (radius * .93, radius * .24), (radius * .74, radius * .75), (0, radius * .95)], (0, 0, 0), glow, 48, inside=True)
    bulb = lathe("lamp-bulb", [(0, radius * .12), (radius * .42, radius * .20), (radius * .55, radius * .45), (0, radius * .8)], (0, 0, 0), core, 32)
    for o in (shell, lip, inner, bulb):
        o.rotation_mode = "QUATERNION"; o.rotation_quaternion = turn; o.location = rim
    even([shell, lip]); tag([inner, bulb], light="none", nolight=1)
    top = Vector((foot.x, foot.y, bend))
    stem = [lathe("lamp-stem", [(.0125, .03), (.0125, bend - foot.z)], tuple(foot), steel_, 20, 50), lathe("lamp-collar", [(0, .030), (.026, .030), (.026, .052), (.014, .058), (.0125, .058)], tuple(foot), enamel_, 24, 50)]
    arm = tube("lamp-arm", [tuple(top - Vector((0, 0, .012))), tuple(top + (cap - top) * .10 + Vector((0, 0, .010))), tuple(rim + axis * .72)], .0085, gloss("lamp-arm", (30, 28, 32), ((.3, .1, (92, 84, 82), .8),)), 10, smooth_path=False)
    stand = [lathe("lamp-base", [(0, 0), (base, 0), (base + .002, .006), (base + .002, .026), (base - .004, .032), (0, .034)], tuple(foot), gloss("lamp-base", (44, 38, 36), ring((.02, .09, (92, 77, 68), .9), (-.14, .05, (30, 28, 31), .9), (.16, .05, (30, 28, 31), .9))), 48, 40)]
    even([*stem, arm, *stand])
    for o in (shell, lip, inner, bulb):
        o.visible_shadow = False
    return [shell, lip, inner, bulb, *stem, arm, *stand]


def vessel(name, eye, px, x, z, wide, h, colour, rim=(120, 112, 112), ribs=0, lid=None, seed=1):
    """A jar, tin or can on the bench, its middle at his pixel column `px` and `wide` of his pixels across: ink and catches of light down
    its sides, a pale rim. `lid` = (height, share of the width)."""
    rnd = np.random.default_rng(seed); c = np.array(colour, float)
    at = (x, float(eye.on(px, 360, x=x)[1]), z)
    r = wide / 2 * float((np.array(at) - np.array(eye.at)) @ np.array(eye.f)) / (720 * eye.k)
    face = math.atan2(eye.at.y - at[1], eye.at.x - at[0]) / (2 * math.pi)
    streaks = [(-.13, .014, c * 1.9, .8), (-.09, .05, c * 1.3, .7), (.19, .05, c * .45, .8), (.10, .016, c * 1.5, .6), (-.22, .02, c * .4, .8)]
    streaks += [(-.2 + .4 * rnd.random(), .006, c * (.42 if i % 2 else 1.6), .8) for i in range(ribs)]
    ring = lambda marks: tuple((float(face + a) % 1, w, tuple(float(q) for q in np.minimum(v, 235)), p) for a, w, v, p in marks)
    body = gloss(f"vessel-{name}", colour, ring(streaks))
    ink, line = gloss("vessel-ink", (14, 13, 16), ()), gloss(f"vessel-rim-{rim}", tuple(v * .7 for v in rim), ring([(-.08, .10, np.array(rim) * 1.25, .9)]))
    o = [lathe(name, [(0, 0), (r * .97, 0), (r, .006), (r, h - .004), (r * .94, h), (0, h)], at, body, 28, 40), lathe(name, [(r * 1.012, h - .010), (r * 1.03, h - .006), (r * 1.012, h - .002)], at, line, 28)]
    o += [lathe(name, [(r * 1.002, z0 - .003), (r * 1.016, z0), (r * 1.002, z0 + .003)], at, ink, 28) for z0 in (.004, h - .015)]
    if lid:
        up, share = lid
        o += [lathe(name, [(0, 0), (r * share, 0), (r * share, up), (r * share * .9, up + .006), (0, up + .006)], (at[0], at[1], z + h), gloss(f"vessel-lid-{name}", (36, 33, 36), ring([(-.10, .03, (112, 102, 102), .8), (.15, .05, (18, 17, 20), .8)])), 24, 40)]
    return even(o)


def tool_pot(eye, px, x, z, seed=4):
    """A tin packed with handles, blades and brushes."""
    rnd = np.random.default_rng(seed)
    o = vessel("tool-pot", eye, px, x, z, 34, .105, (44, 41, 44), (96, 90, 92), 12, seed=seed)
    y0 = float(eye.on(px, 360, x=x)[1])
    for i in range(15):
        a = i * 2.4; q = .060 * math.sqrt((i + .5) / 15)
        x1, y, top = x + q * math.cos(a), y0 + q * math.sin(a), .15 + .075 * rnd.random()
        k = (.0065, .009, .011, .013)[i % 4]
        m = gloss(f"pot-grip-{i % 5}", ((26, 24, 28), (46, 43, 46), (33, 30, 32), (54, 44, 41), (21, 20, 24))[i % 5], ((.78, .05, (112, 104, 104), .8), (.98, .06, (13, 12, 15), .8)))
        o += even([lathe("pot-tool", [(0, 0), (k * .8, 0), (k * .8, top * .72), (k * 1.25, top * .76), (k * 1.25, top * .95), (k * .7, top), (0, top)], (x1, y, z + .02), m, 10, 40)])
    return o


# -- the bench -------------------------------------------------------------------------------------------------

BENCH = (0, 350, 400, 600)
CABINET = [(73, 450, 27, 27, 28), (195, 450, 29, 29, 31), (65, 450, 22, 21, 26), (85, 407, 28, 28, 30), (150, 405, 28, 28, 30), (85, 455, 29, 29, 31), (150, 440, 29, 29, 31), (100, 510, 34, 32, 35), (150, 500, 32, 31, 34), (180, 490, 30, 30, 32), (73, 555, 34, 32, 34), (195, 535, 34, 33, 36),
           (236, 470, 30, 30, 32), (250, 434, 31, 31, 33), (265, 470, 31, 30, 31), (250, 520, 32, 31, 34), (285, 500, 34, 33, 36)]
TIMBER = [(0, 372, 48, 38, 37), (30, 373, 70, 55, 50), (60, 374, 160, 130, 108), (90, 372, 206, 168, 139), (110, 372, 196, 158, 131), (130, 374, 160, 135, 114), (155, 373, 112, 88, 74), (180, 372, 90, 68, 56), (210, 370, 86, 67, 57), (240, 368, 58, 46, 42), (280, 366, 48, 40, 38), (320, 363, 42, 37, 38),
          (350, 361, 40, 37, 40), (380, 362, 55, 51, 50)]


@tex.cached
def cabinet_strokes(k=4, seed=2):
    """The drawers under the bench and the bin beside them, seen square on: flat tones, ink joints, a thin light under each (alpha)."""
    d = Drawing(BENCH, k).tones(CABINET); d.alpha[:] = 0
    d.rgb *= (.94 + .12 * tex.strokes(1600, 1600, 2600, 160, 4, seed, .05, .5)[:d.h, :d.w, None])
    base = d.rgb.copy()
    d.layer([("poly", [(66, 383), (201, 375), (201, 543), (190, 543), (190, 525), (80, 543), (80, 566), (66, 566)])], (0, 0, 0))
    d.layer([("poly", [(218, 431), (300, 431), (300, 534), (230, 534), (229, 441), (219, 439)])], (0, 0, 0))
    d.rgb = base
    d.layer([("poly", [(66, 383), (201, 375), (201, 386), (66, 395)])], (19, 18, 22), 1, .8)
    rows = ((397, 390), (418, 409), (438.5, 427), (466, 453.5), (490, 474.5), (533, 515.5))
    d.layer([("line", [(80, a), (191, b)], 1.2) for a, b in rows], (11, 11, 14), .2, .95).layer([("line", [(80, a + 1.5), (191, b + 1.5)], .8) for a, b in rows], (50, 48, 50), .2, .7)
    d.layer([("line", [(x, a), (x, b)], 1.1) for x, a, b in ((79.6, 386, 566), (190.8, 378, 543), (200.6, 376, 543), (67.6, 384, 566))], (11, 11, 14), .2, .9).layer([("line", [(x, a), (x, b)], .7) for x, a, b in ((69, 388, 564), (192.2, 380, 541), (81, 398, 540))], (54, 51, 53), .2, .6)
    d.layer([("line", [(68, 566), (80, 565.4)], 1.2), ("line", [(80, 543), (190, 525)], 1.4)], (10, 10, 13), .2, .9)
    # the bin: lid with a rolled lip, a corner that catches the light, the pull plate
    d.layer([("poly", [(219, 431), (300, 431), (300, 440), (236, 441), (219, 438)])], (42, 41, 44), .3).layer([("line", [(222, 436), (240, 439.6), (300, 438)], 1.2)], (62, 60, 63), .3, .8).layer([("line", [(222, 440.6), (236, 442.4), (300, 441.4)], 1.4)], (11, 11, 14), .3, .9)
    d.layer([("poly", [(229, 442), (236, 442), (236, 534), (231, 534)])], (21, 20, 25), .8, .7).layer([("line", [(237, 443), (237, 532)], 1)], (52, 50, 53), .3, .7)
    d.layer([("line", [(241, 452), (241, 476)], .9), ("line", [(241, 451.6), (300, 449)], 1.1), ("line", [(241, 465.6), (300, 460)], 1.1)], (12, 12, 15), .25, .9).layer([("line", [(242, 453), (300, 450.4)], .7)], (56, 54, 57), .2, .6)
    return d.picture(True)


@tex.cached
def timber_strokes(front, k=4, seed=3):
    """The bench's top in the lamp's light, scrubbed timber, with a worn front edge along `front` (his pixels)."""
    d = Drawing(BENCH, k).tones(TIMBER)
    d.rgb *= .86 + .28 * tex.strokes(1600, 1600, 2600, 260, 2.5, seed, -.03, .5)[:d.h, :d.w, None]
    near, corner, far = front
    d.layer([("poly", [*front, (far[0], 420), (near[0], 420)])], (41, 35, 33), .15).layer([("poly", [(corner[0], corner[1] + 1), (170, corner[1] - 5), (170, corner[1] + 5), (corner[0], corner[1] + 10)])], (54, 44, 39), 3, .7)
    return d.layer([("line", front, .9)], (124, 102, 88), .25, .7).layer([("line", [corner, (corner[0], corner[1] + 13)], 1)], (19, 17, 19), .3, .8).picture()


def bench_faces(eye, W, front, x, z, along=(-2.62, -.10), cabinet=(-2.60, -1.68)):
    """Those drawings on the bench: its top, `front` metres deep with its face, and the drawers with the bin."""
    ys = np.linspace(*along, 15)
    line = eye.see(np.array([(-W / 2, along[0], z), (-W / 2 + front, along[0], z), (-W / 2 + front, along[1], z)]))
    timber = timber_strokes(tuple((round(float(x), 1), round(float(y), 1)) for x, y in line))
    top = drawn("bench-top", eye, *sheet(lambda u, v: (-W / 2 + v, u, z + .004), ys, np.linspace(.0, front, 5)), BENCH, timber)
    edge = drawn("bench-edge", eye, *sheet(lambda u, v: (-W / 2 + front + .004, u, v), ys, (z - .044, z + .004)), BENCH, timber)
    end = drawn("bench-end", eye, *sheet(lambda u, v: (-W / 2 + u, along[0] - .004, v), (0, front), (z - .044, z + .004)), BENCH, timber)
    for o in (top,):                                         # its grid runs the other way round
        o.data.flip_normals()
    face = drawn("bench-front", eye, *sheet(lambda u, v: (x, u, v), np.linspace(cabinet[0], cabinet[1] + 1.2, 15), np.linspace(0, z - .04, 6)), BENCH, cabinet_strokes(), True)
    face.visible_shadow = False
    return [top, edge, end, face]


def carton(w, d, h, lid, seed=1, warm=1.0):
    """An archive box drawn as he has it: lit top, warm side toward the lamp, front in shade, ink along its edges, a hand slot. Its lit side
    faces -X, its front -Y; sits on z 0."""
    tone = lambda name, rgb: mat(f"carton-{name}-{seed}", tuple(as_seen(np.array(rgb, float)[None] / 255 * warm)[0]), 1.0)
    side, front, top, back, ink, edge = tone("side", (50, 42, 39)), tone("front", (28, 27, 28)), tone("top", (74, 62, 58)), tone("back", (36, 32, 32)), tone("slot", (9, 9, 11)), tone("edge", (92, 78, 72))
    rim = tone("lid", (62, 52, 48))
    o = []
    for x, y, z0, z1, gap in ((w / 2 - .005, d / 2 - .005, 0, h - lid + .004, 0), (w / 2, d / 2, h - lid, h, 1)):
        P = [(sx * x, sy * y, z) for z in (z0, z1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for face, m in (((0, 1, 5, 4), front), ((3, 0, 4, 7), rim if gap else side), ((1, 2, 6, 5), back), ((2, 3, 7, 6), back), ((4, 5, 6, 7), top), ((3, 2, 1, 0), ink)):
            o.append(mesh_obj("carton", [P[i] for i in face], [(0, 1, 2, 3)], m))
    t = .0035
    X, Y = w / 2, d / 2
    lines = [((2 * X, t, t), (0, -Y - t / 2, h - lid - t)), ((t, 2 * Y, t), (-X - t / 2, 0, h - lid - t)), ((t, t, h), (-X, -Y, h / 2)), ((t, t, h - lid), (X, -Y, (h - lid) / 2))]
    o += [box("carton-ink", s, p, ink, .0005, 1) for s, p in lines]
    o += [box("carton-edge", s, p, edge, .0005, 1) for s, p in (((2 * X, t, t), (0, -Y + t / 2, h)), ((t, 2 * Y, t), (-X + t / 2, 0, h)))]
    o += [box("carton-slot", (w * .24, .004, .030), (0, -Y + .003, h - lid - .042), ink, .001), box("carton-slot", (.004, d * .28, .030), (-X + .003, 0, h - lid - .042), ink, .001)]
    return even(o)


# -- behind the painter ---------------------------------------------------------------------------------------

@tex.cached
def garden_tools_strokes(w=1100, h=620):
    """What hangs on the front wall, where only someone inside looks: a rack with spade, rake, broom and hose, and a year planner (alpha)."""
    d = Drawing((0, 0, w, h), 1.6); d.rgb[:] = INK; d.alpha[:] = 0
    wood, steel_ = (92, 74, 64), (88, 84, 88)
    d.layer([("poly", [(20, 34), (640, 34), (640, 56), (20, 56)])], INK, .3).layer([("poly", [(23, 37), (637, 37), (637, 53), (23, 53)])], wood, .3)
    for x, foot, kind in ((80, 560, "spade"), (190, 585, "rake"), (300, 575, "broom"), (400, 520, "fork")):
        d.layer([("line", [(x, 44), (x, foot - 120)], 12)], INK, .3).layer([("line", [(x, 46), (x, foot - 122)], 8)], wood, .3).layer([("line", [(x - 2, 50), (x - 2, foot - 126)], 2)], (150, 126, 110), .4, .8)
        if kind == "spade":
            shape = [(x - 36, foot - 130), (x + 36, foot - 130), (x + 36, foot - 40), (x, foot), (x - 36, foot - 40)]
            d.layer([("poly", shape)], steel_, .3).layer([("line", shape + shape[:1], 3)], INK, .3).layer([("line", [(x - 26, foot - 122), (x - 26, foot - 46)], 4)], (150, 144, 148), .8, .7)
        elif kind == "broom":
            d.layer([("poly", [(x - 50, foot - 122), (x + 50, foot - 122), (x + 50, foot - 100), (x - 50, foot - 100)])], (70, 54, 48), .3).layer([("line", [(x - 48 + i * 6, foot - 100), (x - 50 + i * 6.4, foot - 20)], 3.4) for i in range(17)], (84, 70, 58), .4)
        else:
            n = 11 if kind == "rake" else 4; r = 58 if kind == "rake" else 27
            d.layer([("line", [(x - r, foot - 116), (x + r, foot - 116)], 8)] + [("line", [(x - r + 2 * r * i / (n - 1), foot - 116), (x - r + 2 * r * i / (n - 1), foot - (74 if kind == "rake" else 10))], 5) for i in range(n)], steel_, .3)
    for r in range(5):                                                       # a hose in loops over its bracket
        d.layer([("arc", 548, 190, 74 - r * 9, 120 - r * 9, 0, 360, 9)], INK, .3).layer([("arc", 548, 190, 72 - r * 9, 118 - r * 9, 0, 360, 5)], (52, 64, 58), .4)
    d.layer([("poly", [(760, 60), (1060, 60), (1060, 470), (760, 470)])], INK, .3).layer([("poly", [(764, 64), (1056, 64), (1056, 466), (764, 466)])], (118, 112, 110), .3)
    d.layer([("poly", [(764, 64), (1056, 64), (1056, 150), (764, 150)])], (70, 74, 88), .3).layer([("poly", [(780, 150), (850, 96), (900, 128), (960, 84), (1040, 150)])], (44, 48, 60), 1)
    d.layer([("line", [(780, 180 + 34 * j), (1040, 180 + 34 * j)], 1.5) for j in range(9)] + [("line", [(780 + 43.3 * i, 180), (780 + 43.3 * i, 452)], 1.5) for i in range(7)], (60, 56, 58), .3, .8)
    return d.picture(True)


def front_wall(D):
    """The garden tools and the planner, one-sided: the painter looks through this wall."""
    m = mat("garden-tools", (1, 1, 1), 1.0, image=garden_tools_strokes(), alpha_image=True)
    a, b, z0, z1, y = 1.2, -1.75, .72, 2.38, -D / 2 + .012
    o = mesh_obj("garden-tools", [(a, y, z0), (b, y, z0), (b, y, z1), (a, y, z1)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    return tag(o, light="vertex", given=.58)
