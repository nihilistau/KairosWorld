"""Patio: the cushioned timber lounge under string lights, the kitchen glowing through the doors, rain on the pool."""

import math

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

from kw3d import garden as G
from kw3d import plants as P
from kw3d import tex
from kw3d.core import *
from kw3d.core import glow as glow_at
from kw3d.props import *

W, D = 6.0, 8.5
WALL = -3.0          # the house wall, with the sliding doors
LOUNGE = (-4.16, -2.70, 2.55)      # the lounge room's door in it, behind the painter: from, to, height
HEAD = 3.00          # top of the doors
VIEW = dict(at=(1.15, -3.45, 1.35), look=(-1.127, 0.431, 1.35), fov=48.4, shift=(0, -0.0305))
EYE = G.Eye(**VIEW)
RAIN = [{"size": [16, 7, 11], "at": [1, 0, -10], "count": 900, "opacity": 0.15, "thick": 0.6, "length": 0.30, "clear": 1.2},      # streaks; drops caught by the light; threads off the roof
        {"size": [16, 6, 6], "at": [1.5, 0, -7.4], "count": 14000, "opacity": 0.42, "thick": 0.62, "length": 0.022, "slant": 0.0, "clear": 2.0},
        {"size": [9, 5, 1.2], "at": [1.5, 0, -5.2], "count": 90, "opacity": 0.35, "thick": 0.5, "length": 1.4, "slant": 0.0, "clear": 1.2}]


GREEN, TIP = (0.165, 0.195, 0.125), (0.56, 0.55, 0.33)      # the potted palms
EDGES = (0.235, 0.21, 0.212)      # light along the furniture's edges


def throw(w, h, at, rot, m, seed, pipe, thick=0.15):
    """A scatter cushion `w` by `h`, stood on edge by `rot`."""
    return G.tilt(G.throw_cushion(w, h, thick, m, seed, pipe), at, rot)


def lounge():
    wood = G.timber_mat((0.135, 0.11, 0.108))
    f = G.cushion_mat((0.385, 0.358, 0.346), creases=2.0)
    dim = G.cushion_mat((0.405, 0.370, 0.356), 53, creases=1.9)
    shade = G.cushion_mat((0.310, 0.290, 0.300), 52, creases=1.9)
    dark = mat("scatter-dark", (1, 1, 1), 0.95, image=G.creased((0.140, 0.130, 0.142), 61, 1.3))
    mid = mat("scatter-mid", (1, 1, 1), 0.95, image=G.creased((0.252, 0.226, 0.226), 62, 1.2))
    seam = lambda *c: mat(f"seam-{c}", c, 0.95)
    pale, grey, black = seam(0.50, 0.46, 0.44), seam(0.44, 0.40, 0.395), seam(0.27, 0.25, 0.262)
    # sofa along the glass, facing the table
    move(G.armchair(2.80, 0.84, 0.46, 0.62, 0.94, 3, wood, f, 1, pads=2, shares=(0.36, 0.25, 0.39), edges=EDGES, firm=True, pipe=pale), (-2.50, 0.21, 0), 90)
    throw(0.42, 0.40, (-2.42, -0.96, 0.69), (62, 0, 78), dark, 11, black)
    throw(0.46, 0.44, (-2.30, -0.76, 0.70), (62, 20, 70), f, 12, pale)
    throw(0.37, 0.41, (-2.31, -0.44, 0.67), (62, -6, 88), dark, 13, black)
    throw(0.70, 0.46, (-2.29, 0.80, 0.70), (66, 3, 96), mid, 14, seam(0.42, 0.37, 0.355), 0.17)
    throw(0.40, 0.40, (-2.52, 1.36, 0.74), (72, 0, 104), dark, 15, black, 0.12)
    # near chair, its slatted back to us; far chair looking back
    move(G.armchair(1.03, 0.90, 0.44, 0.60, 0.93, 1, wood, shade, 2, slat=0.098, slats_n=7, lean=0.125, foot=0.17, edges=EDGES, slat_edge=(0.150, 0.130, 0.130), gap=(0.012, 0.010, 0.012), firm=True, pipe=grey), (-1.04, -1.68, 0), 177)
    throw(0.44, 0.41, (-0.80, -1.62, 0.625), (69, -4, 170), dark, 16, black, 0.13)
    move(G.armchair(0.96, 0.80, 0.48, 0.65, 0.98, 1, wood, dim, 3, edges=EDGES, firm=True, pipe=seam(0.52, 0.47, 0.45)), (-0.61, 1.83, 0), 0)
    throw(0.50, 0.38, (-0.55, 1.77, 0.68), (62, 3, -6), mid, 17, seam(0.42, 0.37, 0.355))
    # low table and what stands on it
    move(G.slat_table(0.96, 1.50, 0.36, wood, 7, sheen=G.table_top(), edges=(0.175, 0.155, 0.157)), (-0.68, 0.13, 0))
    area("seat-light", (-2.90, 0.45, 2.3), (-2.15, 0.45, 0.45), (1.0, 0.82, 0.70), 50, (2.2, 0.3))
    spot("chair-light", (-1.9, -2.3, 2.5), (-1.15, -1.85, 0.85), (1.0, 0.80, 0.64), 100, 40, 0.8, 0.12)
    area("door-glow", (-2.85, 0.1, 2.0), (0.3, -0.7, 0.0), (1.0, 0.76, 0.58), 38, (2.6, 1.4))      # the kitchen's light on the boards
    # what they throw on the boards
    G.shade([EYE.floor(*q)[:2] for q in ((556, 560), (640, 520), (800, 500), (842, 560), (868, 592), (800, 648), (742, 690), (640, 676), (556, 650))], 0.62, 0.035)
    G.shade([(-1.15, 1.45), (-0.05, 1.45), (0.02, 1.62), (0.02, 2.35), (-1.15, 2.35)], 0.45, 0.08)
    G.shade([(-2.95, -1.15), (-2.02, -1.15), (-1.92, -0.9), (-1.92, 1.62), (-2.95, 1.62)], 0.40, 0.09)
    G.shade([(-1.50, -2.0), (-0.52, -2.0), (-0.40, -1.9), (-0.40, -1.25), (-1.50, -1.25)], 0.45, 0.06)


def table_things():
    t = 0.363
    move(book("", 0.44, 0.31, 0.036, 21, (0.42, 0.38, 0.35)), (-0.68, 0.05, t), 62)
    move(book("", 0.40, 0.28, 0.032, 22, (0.20, 0.175, 0.17)), (-0.68, 0.06, t + 0.037), 58)
    g = mat("bowl-glass", (0.42, 0.36, 0.36), 0.06, alpha=0.42, fx="glass", double=True, rim=0.55, rimtint="#a3928c")
    at = (-0.71, 0.05, t + 0.070)
    b = lathe("bowl", [(0, 0), (.055, 0), (.105, .032), (.122, .072), (.118, .072), (.100, .034), (.052, .005), (0, .005)], at, g, 36)
    tag(b, light="none", fx="glass"); b.visible_shadow = False
    G.edge_line([[(at[0] + math.cos(a) * .120, at[1] + math.sin(a) * .120, at[2] + .072) for a in np.linspace(0, 2 * math.pi, 33)]], 0.0016, (0.50, 0.46, 0.47))
    lathe("bowl-wax", [(0, 0), (.07, 0), (.088, .020), (0, .020)], (at[0], at[1], at[2] + 0.005), mat("bowl-wax", (0.24, 0.19, 0.17), 0.7), 24)
    move(P.glazed_pot(0.115, 0.17), (-0.72, 0.52, t))
    move(P.bush(0.34, 0.50, 90, 0.17, (0.22, 0.25, 0.135), (0.60, 0.58, 0.32), 31, 9, 0.44, 0.32, 5), (-0.72, 0.52, t + 0.13))


def lamp():
    """The tall black reading lamp by the glass."""
    m = black_metal()
    x, y = -2.86, -1.55
    lathe("lamp-base", [(0, 0), (.150, 0), (.155, .008), (.155, .045), (.145, .055), (.03, .058), (.022, .075), (0, .075)], (x, y, 0), m, 40)
    tube("lamp-stem", [(x, y, .05), (x, y, 1.80)], 0.0165, m, smooth_path=False)
    lathe("lamp-knuckle", [(0, -.03), (.022, -.028), (.024, .028), (0, .03)], (x, y, 1.80), m, 16)
    tube("lamp-arm", [(x, y, 1.80), (x + 0.34, y, 1.845)], 0.011, m, smooth_path=False)
    r = 0.146
    prof = [(0, r * 1.90), (r * .30, r * 1.90), (r * .345, r * 1.84), (r * .36, r * 1.22), (r * .50, r * 1.12), (r * .66, r * .92), (r * .84, r * .50), (r, 0)]
    sh = lathe("lamp-shade", prof, (0, 0, 0), enamel(), 48)
    ins = lathe("lamp-shade-in", [(r * .985, .003), (r * .82, r * .51), (r * .64, r * .90), (r * .5, r * 1.02), (0, r * 1.04)], (0, 0, 0),
                mat("patio-shade-in", (0.95, 0.80, 0.62), 0.8, emit=(0.98, 0.80, 0.68), emit_strength=0.72, double=True), 48, inside=True)
    bulb = lathe("lamp-bulb", [(0, r * .10), (r * .26, r * .18), (r * .32, r * .40), (r * .18, r * .66), (0, r * .70)], (0, 0, 0), glow(), 20)
    tag([sh, ins, bulb], light="none", nolight=1); ins.visible_shadow = bulb.visible_shadow = False
    up = Matrix.Rotation(math.radians(13), 3, Vector((0.506, -0.862, 0))) @ Vector((0, 0, 1))      # it hangs askew, its mouth toward the sofa
    turn = Vector((0, 0, 1)).rotation_difference(up)
    line = lambda k: [tuple(up * r * k[1] + (turn @ Vector((r * k[0] * math.cos(q), r * k[0] * math.sin(q), 0)))) for q in np.linspace(0, 2 * math.pi, 41)]
    rim = G.edge_line([line((1.004, 0.004))], 0.0013, (0.42, 0.36, 0.33)); shine = G.edge_line([[tuple(turn @ Vector((r * a_ * math.cos(-2.2), r * a_ * math.sin(-2.2), r * z_))) for a_, z_ in ((.352, 1.8), (.368, 1.24), (.51, 1.12), (.67, .92), (.85, .50), (.99, .04))]], 0.0022, (0.23, 0.21, 0.22))
    for o in (sh, ins, bulb, rim, shine):
        o.location = (x + 0.44, y - 0.01, 1.615)
        if o not in (rim, shine):
            o.rotation_mode = "QUATERNION"; o.rotation_quaternion = turn
    spot("lamp", (x + 0.45, y, 1.66), (x + 0.45, y, 0), WARM, 15, 130, 0.5, 0.06)


def kitchen_beyond():
    """The kitchen through the doors: only what shows, a little squashed to fit the painter's perspective."""
    v = lambda *o: tag(list(o), part="vista")
    wall = mat("k-wall", (0.43, 0.395, 0.385), 0.95)
    ceil = mat("k-ceiling", (0.43, 0.392, 0.38), 0.95)
    cab = mat("k-cab", (1, 1, 1), 0.6, image=tex.wood((0.175, 0.152, 0.150), 0.75, 12, 512, 10))
    slab = mat("k-slab", (1, 1, 1), 0.4, image=tex.stone((0.175, 0.165, 0.168), seed=17, veins=0.07))
    x0, x1, y0, y1, H = -7.20, WALL - 0.12, -2.62, 1.50, 3.10
    q = lambda n, a, b, c, d, m: v(mesh_obj(n, [a, b, c, d], [(0, 1, 2, 3)], m))
    q("k-floor", (x0, y0, 0), (x1, y0, 0), (x1, 2.6, 0), (x0, 2.6, 0), mat("k-floor", (0.20, 0.16, 0.14), 0.6))
    q("k-ceiling", (x0, 2.6, H), (x1, 2.6, H), (x1, y0, H), (x0, y0, H), ceil)
    q("k-far", (x0, y0, 0), (x0, y1, 0), (x0, y1, H), (x0, y0, H), wall)
    q("k-near", (x1, y0, 0), (x0, y0, 0), (x0, y0, H), (x1, y0, H), wall)
    q("k-end", (x0, y1, 0), (-3.95, y1, 0), (-3.95, y1, H), (x0, y1, H), wall)
    q("k-return", (x1, 2.6, 0), (x1, 2.0, 0), (x1, 2.0, H), (x1, 2.6, H), wall)
    q("k-recess", (x0, 2.6, 0), (x1, 2.6, 0), (x1, 2.6, H), (x0, 2.6, H), mat("k-recess", (0.14, 0.14, 0.18), 0.9))
    v(box("k-bulkhead", (0.80, y1 - y0 + 0.4, 0.16), (-6.80, (y0 + y1) / 2 + 0.2, H - 0.08), ceil))
    v(box("k-bulkhead2", (2.9, 0.42, 0.16), (-5.15, y1 - 0.20, H - 0.08), ceil))
    # cabinets, splashback and bench on the end wall
    for i in range(4):
        w = 0.60
        v(box("k-upper", (w - 0.008, 0.36, 0.73), (-6.42 + (i + 0.5) * w + 0.02, y1 - 0.18, 2.13), cab, 0.004, base=True))
    v(box("k-splash", (2.42, 0.02, 1.0), (-5.20, y1 - 0.012, 1.08), slab, base=True))
    s = v(box("k-strip", (2.3, 0.02, 0.014), (-5.20, y1 - 0.20, 2.115), mat("k-strip", (1, 1, 1), 0.5, emit=(1.0, 0.80, 0.68), emit_strength=0.9)))
    tag(s, light="none", nolight=1)
    a = area("k-strip-light", (-5.20, y1 - 0.20, 2.06), (-5.20, y1 - 0.10, 1.0), G.INDOORS, 16, (2.3, 0.05))
    v(box("k-bench", (3.6, 0.62, 0.05), (-4.75, y1 - 0.31, 1.02), slab, 0.004, base=True), box("k-lower", (3.5, 0.56, 0.98), (-4.75, y1 - 0.28, 0.03), cab, base=True))
    v(box("k-hob", (0.75, 0.4, 0.02), (-4.95, y1 - 0.33, 1.07), black_metal(), 0.004, base=True))
    v(*[lathe("k-jar", [(0, 0), (r, 0), (r, h), (r * .8, h + .02), (0, h + .02)], (x, y1 - 0.25, 1.07), m, 14) for x, r, h, m in
        [(-6.02, .05, .16, slab), (-5.85, .04, .11, black_metal()), (-5.72, .035, .13, wall), (-5.60, .045, .09, slab), (-3.8, .05, .20, black_metal()), (-3.62, .06, .15, slab), (-3.45, .04, .2, black_metal())]])
    v(*[o for o in P.bushy_pot(0.16, seed=41, width=0.22, stems=4, pot_r=0.05, pot_h=0.10, pot_color=(0.5, 0.46, 0.43)) if move(o, (-6.22, y1 - 0.28, 1.07)) is not None])
    names = ("k-end", "k-upper", "k-splash", "k-strip", "k-bench", "k-lower", "k-hob", "k-jar", "k-bulkhead2", "pot", "soil", "bushy")
    end = [o for o in bpy.context.scene.objects if o.name.startswith(names) and o.get("part") == "vista" or o.name.startswith("k-strip")]
    move(end, (-6.42, y1, 0), 16, (-6.42, y1, 0))                      # the painter turned the end wall a little toward us
    # table and chairs, flowers, pendant
    top = mat("k-table", (1, 1, 1), 0.5, image=tex.wood((0.33, 0.275, 0.255), 0.5, 14, 512, 8))
    v(box("k-table", (1.05, 3.0, 0.05), (-4.35, -0.45, 0.86), top, 0.006, base=True))
    for sy in (-1.5, 0.8):
        v(box("k-table-leg", (0.7, 0.08, 0.86), (-4.35, sy, 0), cab, base=True))
    ch = mat("k-chair", (0.150, 0.130, 0.130), 0.8)
    for x, y, r in ((-3.72, -0.10, 90), (-3.72, 0.78, 90), (-5.1, -0.95, -90), (-5.1, 0.3, -90)):
        c = [box("k-seat", (0.46, 0.44, 0.06), (0, 0, 0.56), ch, 0.025, 3, base=True)]
        c.append(grid("k-back", 8, 5, lambda u, t: ((u - 0.5) * (0.46 - 0.10 * t ** 3), 0.20 + 0.05 * t - 0.10 * (2 * u - 1) ** 2, 0.62 + 0.40 * t + 0.03 * t * (1 - (2 * u - 1) ** 2)), mat("k-chair-back", (0.150, 0.130, 0.130), 0.8, double=True)))
        c += [tube("k-leg", [(sx * .19, sy * .19, 0), (sx * .16, sy * .16, .57)], .012, ch, smooth_path=False) for sx in (-1, 1) for sy in (-1, 1)]
        v(*move(c, (x, y, 0), r))
    v(*move(P.bushy_pot(0.24, seed=42, width=0.46, leaf=(0.06, 0.036), stems=9, pot_r=0.08, pot_h=0.13, pot_style="round", pot_color=(0.45, 0.42, 0.40)), (-4.45, -0.42, 0.91)))
    white = mat("k-petals", (0.86, 0.78, 0.72), 0.8); rr = np.random.default_rng(3)
    v(*[lathe("k-flower", [(0, -.016), (.022, -.004), (.024, .008), (0, .012)], (-4.45 + rr.normal(0, .10), -0.42 + rr.normal(0, .10), 1.12 + .13 * rr.random()), white, 8) for _ in range(14)])
    for y in (0.28, 0.98):
        v(box("k-stripe", (0.02, 0.24, H), (x0 + 0.02, y, 0), mat("k-stripe", (0.375, 0.34, 0.332), 0.9), base=True))
    p = [lathe("k-pendant", [(0, .28), (.05, .27), (.11, .20), (.15, .06), (.155, 0)], (x0 + 0.42, 0.06, 2.34), black_metal(), 28), tube("k-cord", [(x0 + 0.42, 0.06, 2.6), (x0 + 0.42, 0.06, H)], .006, black_metal(), smooth_path=False),
         box("k-oven", (0.3, 0.50, 0.56), (x0 + 0.16, 0.02, 1.84), black_metal(), 0.01, base=True)]
    v(*p)
    # curtains just inside the glass
    cur = mat("k-curtain", (1, 1, 1), 0.95, emit=(0.80, 0.66, 0.62), emit_strength=0.05, image=tex.linen((0.37, 0.335, 0.335), 23, amount=0.10), double=True)
    movable(v(*move([curtain(0.62, 2.95, cur, folds=6, depth=0.045, seed=4)], (WALL - 0.28, 1.50, 0.02), 90)), "curtain-kitchen", "slide", (WALL - 0.28, 1.50, 0), 0.62, "depth")
    v(*move([curtain(0.95, 2.95, cur, folds=8, depth=0.045, seed=5)], (WALL - 0.20, -2.52, 0.02), 90))
    for px, py in ((183, 50), (64, 90), (221, 124), (121, 150), (365, 121)):          # where the painting has them
        h = H - 0.165 if px == 121 else H
        c = EYE.floor(px, py, h)
        v(G.downlight(c, 24, 0.042)); glow_at((c[0], c[1], h - 0.03), 0.34, "#ffc09a", 0.25)
    area("k-fill", (-4.8, -0.8, 2.9), (-4.9, -0.4, 0), (1.0, 0.87, 0.79), 60, (2.6, 3.5))
    area("k-up", (-4.8, -0.8, 0.95), (-4.8, -0.8, 3), (1.0, 0.87, 0.79), 95, (2.6, 3.5))


def house():
    """The wall the doors stand in, its header, the corner pier."""
    render = mat("render", (1, 1, 1), 0.95, image=tex.plaster((0.292, 0.282, 0.330), 5, 0.34))
    y0, y1 = -2.55, 2.10
    top = 4.5
    v, f = [], []
    l0, l1, lh = LOUNGE
    for a, b, p, q in ((y1, 2.92, 0, top), (y0, y1, HEAD, top), (l1, y0, 0, top), (l0, l1, lh, top), (-7.5, l0, 0, top)):
        n = len(v); v += [(WALL, b, p), (WALL, a, p), (WALL, a, q), (WALL, b, q)]; f.append((n + 1, n, n + 3, n + 2))
    tag(ghost(mesh_obj("house-wall", v, f, render)), part="vista")
    frame = G.frame_mat()
    w = y1 - y0
    d = window(w, HEAD, frame=0.075, depth=0.15, mull=0.085, material=G.frame_mat(), glass=False, split=[(-0.39 - y0) / w, (0.73 - y0) / w])
    G.black_window(move(d, (WALL - 0.05, (y0 + y1) / 2, 0), 90))
    d += [box("sill", (0.10, w, 0.05), (WALL + 0.02, (y0 + y1) / 2, 0), frame, 0.004, base=True), box("head", (0.10, w + 0.2, 0.05), (WALL + 0.03, (y0 + y1) / 2, HEAD), frame, 0.006, base=True),
          box("jamb", (0.10, 0.12, HEAD), (WALL + 0.03, y1 + 0.05, 0), frame, 0.006, base=True)]
    edges = [y0 + 0.075, -0.39 - 0.0425, -0.39 + 0.0425, 0.73 - 0.0425, 0.73 + 0.0425, y1 - 0.075]                # the light along every profile
    pane = lambda a, b, x, z0, z1: [(x, a, z0), (x, a, z1), (x, b, z1), (x, b, z0)]
    d.append(G.edge_line([pane(a, b, WALL + 0.028, 0.08, HEAD - 0.077) for a, b in zip(edges[::2], edges[1::2])] + [pane(y0 - 0.05, y1 + 0.108, WALL + 0.083, 0.0, HEAD + 0.052)], 0.0035, (0.175, 0.155, 0.16)))
    pier = G.timber("pier", (0.24, 0.52, top - 0.1), (WALL - 0.06, 3.20, 0), mat("pier", (0.150, 0.152, 0.200), 0.8), 0.01, base=True)
    for a, b in ((y0, -0.39), (-0.39, 0.73)):
        g = mesh_obj("glass", [(WALL - 0.05, a, 0), (WALL - 0.05, b, 0), (WALL - 0.05, b, HEAD), (WALL - 0.05, a, HEAD)], [(0, 1, 2, 3)], G.window_glass(0.07), [(a, 0), (b, 0), (b, HEAD), (a, HEAD)])
        g.visible_shadow = g.visible_diffuse = False
        d.append(tag(g, light="none", fx="rainglass"))
    d += G.sliding_leaf(1.34, HEAD - 0.12, "slider-kitchen", (WALL - 0.115, 1.415, 0.06), 90, -1.22, "depth", 0.045, G.window_glass(0.07), handle=1)
    # the lounge's door, behind the painter
    m = (l0 + l1) / 2; r = l1 - l0
    d += [box("lounge-frame", (0.14, 0.06, lh), (WALL - 0.05, y, 0), frame, 0.004, base=True) for y in (l0 + 0.03, l1 - 0.03)] + [box("lounge-frame", (0.14, r, 0.06), (WALL - 0.05, m, z), frame, 0.004) for z in (0.02, lh - 0.03)]
    still = G.sliding_leaf(r / 2 + 0.03, lh - 0.10, "slider-lounge", (WALL - 0.03, l1 - r / 4 - 0.02, 0.045), 90, -(r / 2 - 0.03), "depth", 0.05, G.window_glass(0.05), handle=1)
    fixed = [box("lounge-pane", (0.03, 0.05, lh - 0.1), (WALL - 0.085, y, 0.045), frame, 0.003, base=True) for y in (l0 + 0.08, m)] + [mesh_obj("glass", [(WALL - 0.085, l0, 0.05), (WALL - 0.085, m, 0.05), (WALL - 0.085, m, lh), (WALL - 0.085, l0, lh)], [(0, 1, 2, 3)], G.window_glass(0.05), [(0, 0), (r / 2, 0), (r / 2, lh), (0, lh)])]
    fixed[-1].visible_shadow = fixed[-1].visible_diffuse = False; tag(fixed[-1], light="none", fx="rainglass")
    d += still + fixed
    # the end of the house past the pier, turned away from the painter
    d.append(ghost(mesh_obj("house-end", [(-10, 3.46, 0), (-3.06, 3.46, 0), (-3.06, 3.46, top), (-10, 3.46, top)], [(1, 0, 3, 2)], render)))
    tag(d + [pier], part="vista")


def roof():
    """Louvred timber roof on a dark frame. It falls a little to the right, as painted."""
    wood, beam = G.timber_mat((0.180, 0.160, 0.168), seed=6), G.timber_mat((0.118, 0.104, 0.112), seed=8)
    rise = lambda x: 3.98 - (x + 3.0) * 0.083
    tl = math.degrees(math.atan(0.083))
    out = [G.timber("beam-end", (5.3, 0.12, 0.34), (-0.65, 4.10, rise(-0.65) + 0.13), beam, rot=(0, tl, 0)),
           G.timber("beam-wall", (0.16, 7.0, 0.26), (-2.86, 0.6, rise(-2.86) - 0.02), beam)]
    for i in range(44):
        y = 3.95 - i * 0.165
        out.append(G.timber("louvre", (5.1, 0.135, 0.022), (-0.55, y, rise(-0.55) + 0.12), wood, 0.003, rot=(28, tl, 0)))
    for x in (-1.2, 0.6):
        out.append(G.timber("rafter", (0.07, 7.6, 0.16), (x, 0.3, rise(x) + 0.26), wood))
    out.append(G.timber("post-r", (0.13, 0.13, 3.6), (1.62, 4.10, 0), beam, base=True))
    out.append(G.timber("post-r2", (0.18, 0.18, 3.7), (1.86, 3.20, 0), beam, base=True))
    out.append(G.edge_line([[(1.62 - 0.066, 4.034, 0.02), (1.62 - 0.066, 4.034, 3.5)], [(1.86 - 0.091, 3.109, 0.02), (1.86 - 0.091, 3.109, 3.6)], [(1.62 + 0.066, 4.034, 0.02), (1.62 + 0.066, 4.034, 3.5)]], 0.0035, (0.27, 0.235, 0.23)))
    tag(ghost(out), part="shell")
    # a dark sheet over the slats, so no sky leaks through
    tag(ghost(mesh_obj("roof-sheet", [(-3.3, -4.3, 4.34), (2.2, -4.3, 3.90), (2.2, 4.1, 3.90), (-3.3, 4.1, 4.34)], [(3, 2, 1, 0)], mat("roof-sheet", (0.05, 0.045, 0.05), 1.0))), part="shell")


def palm(px, py, depth, seed, **k):
    """A palm whose crown springs where the picture has it."""
    x, y, z = EYE.far(px, py, depth)
    return tag(move(P.feather_palm(z, seed=seed, green=(0.165, 0.180, 0.172), lit=(0.40, 0.43, 0.38), bark=(0.19, 0.185, 0.20), **k), (x, y, 0)), part="vista")


def beyond():
    """Pool, garden, palms, the neighbours and the wet violet sky."""
    v = lambda o: tag([x for x in o if x], part="vista")
    G.pool(-0.89, 6.6, 4.66, 9.4, 0.42, G.water_mat(deep="#1c3247", pale="#4a7488", glow=1.0, calm=1, cream="#9fb0b4", base=0.42, ripple=1.5, mirror=0.55, warm=1.3, reach=0.05, net=0.3, shore="-0.89,6.6,-9.4,-4.66"), part="vista", tile=0.95)
    pave = mat("paving", (1, 1, 1), 0.7, image=tex.tiles((0.17, 0.165, 0.20), 2, 2, 19))
    soil = mat("garden-soil", (0.10, 0.095, 0.09), 1.0)
    G.ground("ground", -9, -1.31, 4.25, 13, pave)
    G.ground("ground2", -1.31, 12, 9.8, 13, pave)
    G.ground("ground3", 3.0, 14, -4.25, 4.24, soil); G.ground("ground4", 7.0, 14, 4.24, 13, soil)
    G.ground("ground5", -20, 40, 13, 34, soil, cell=4.0); G.ground("ground6", 14, 40, -14, 13, soil, cell=4.0)
    v([box("bench", (3.2, 0.55, 0.32), (0.4, 11.4, 0), mat("bench-stone", (0.20, 0.19, 0.23), 0.8), 0.01, base=True), box("bench-seat", (0.7, 0.4, 0.12), (0.2, 11.3, 0.32), mat("bench-seat", (0.24, 0.25, 0.32), 0.8), 0.02, base=True)])
    leaf, gold = (0.150, 0.170, 0.125), (0.42, 0.42, 0.26)
    for i, (px, py, h, w, n) in enumerate(((655, 436, 1.0, 0.9, 80), (700, 432, 1.25, 1.1, 120), (738, 424, 1.15, 1.0, 120), (768, 412, 0.9, 1.1, 90), (795, 402, 0.7, 1.2, 80), (840, 398, 0.9, 1.6, 110), (890, 396, 0.8, 1.7, 90),
                                           (945, 395, 0.75, 1.5, 100), (1005, 394, 0.8, 1.8, 90), (1067, 393, 0.95, 1.8, 110), (1130, 392, 1.0, 2.0, 90), (1210, 392, 1.1, 2.2, 90))):
        x, y, _ = EYE.floor(px, py)
        v(move(P.bush(h, w, n, 0.26, leaf, gold, 60 + i, 9, 0.44, 0.30, 4), (x, y + 0.5, 0)))
    for i in range(6):                                   # the hedge to the right of the pool, seen only when the view turns
        v(move(P.bush(2.3, 2.4, 110, 0.55, leaf, gold, 80 + i, 11, 0.34, 0.42, 5), (8.6 - (i > 3) * 1.6, 11.5 - i * 1.9, 0)))
    for px, py, w in ((843, 392, 16), (945, 392, 16), (1067, 390, 16), (728, 428, 12), (1190, 388, 10)):
        x, y, _ = EYE.floor(px, py)
        v(G.garden_light((x, y, 0), w, up=0.28, r=0.035))
    for px, py, d in ((843, 362, 11.5), (945, 379, 12), (1067, 372, 12), (735, 338, 10), (741, 346, 10), (728, 352, 10)):      # and their sparks among the leaves
        big = px > 760
        G.far_light(EYE, px, py, d, (1.0, 0.80, 0.52), 2.6 if big else 1.6, 34 if big else 16, 0.6 if big else 0.35)
        if big:
            c = EYE.far(px, py, d); point("spark", (c[0], c[1], c[2] + 0.12), (1.0, 0.74, 0.42), 7, 0.04)
    palm(686, 168, 12.5, 91, frond=2.1, fronds=30, leaflets=46, long=0.62, wide=0.040)
    palm(1112, 112, 14.5, 92, frond=3.0, fronds=32, leaflets=52, long=0.85, wide=0.050, low=-0.7)
    palm(1262, 78, 13.5, 93, frond=2.8, fronds=26, leaflets=48, long=0.80, wide=0.050)
    neighbours()
    G.dome(G.dusk(1, (0.275, 0.280, 0.350), (0.335, 0.335, 0.425), (0.420, 0.418, 0.515), (0.445, 0.435, 0.535), 0.30, 0.5), -12)


@tex.cached
def distance(rect, k=3):
    """What stands beyond the hedge, drawn over the picture's pixels `rect`: the long two-storey house running away from us under a deep
    eave, its lit upstairs room, and lower blocks behind it fading into the rain."""
    r = tex.rng(5); x0, y0, x1, y1 = rect
    W, H = (x1 - x0) * k, (y1 - y0) * k
    im = Image.new("RGBA", (W, H), (46, 47, 59, 0)); d = ImageDraw.Draw(im)
    q = lambda *p: [((x - x0) * k, (y - y0) * k) for x, y in p]
    c = lambda *v: tuple(int(a * 255) for a in v) + (255,)
    poly = lambda col, *p: d.polygon(q(*p), fill=c(*col))
    rect_ = lambda col, a, b, e, f: d.rectangle(q((a, b), (e, f)), fill=c(*col))
    far, dim = (0.185, 0.187, 0.232), (0.225, 0.226, 0.275)
    # blocks in the distance, windows lit here and there
    for a, b, t, col in ((880, 1016, 262, far), (884, 962, 256, far), (1012, 1120, 270, (0.200, 0.202, 0.248)), (1120, 1300, 262, far), (1240, 2010, 268, far)):
        rect_(col, a, t, b, 420); rect_((0.15, 0.152, 0.19), a, t, b, t + 2)
        for x in range(int(a) + 5, int(b) - 6, 9):
            for y in range(int(t) + 7, 300, 11):
                g = r.random()
                rect_((0.60, 0.44, 0.34) if g < 0.05 else (0.32, 0.30, 0.34) if g < 0.28 else (0.155, 0.157, 0.195), x, y, x + 4, y + 5)
    for x, y, w, h in ((918, 266, 4, 4), (927, 266, 5, 5), (947, 294, 5, 8), (1004, 270, 4, 4), (1011, 269, 5, 6), (1019, 270, 4, 5)):
        rect_((0.98, 0.76, 0.56), x, y, x + w, y + h)
    rect_((0.42, 0.40, 0.44), 1044, 250, 1082, 252); rect_((0.52, 0.47, 0.46), 1096, 275, 1112, 278)
    # the house: its long side, then the front that looks at us
    poly((0.150, 0.152, 0.180), (680, 172), (803, 214), (803, 420), (680, 420))
    poly((0.198, 0.203, 0.246), (803, 214), (884, 238), (884, 420), (803, 420))
    for i in range(26):                                   # cladding, in the perspective of each face
        a = 196 + i * 8
        d.line(q((680, a - 16), (803, a + 8)), fill=c(0.128, 0.130, 0.156), width=2); d.line(q((803, a + 8), (884, a + 18)), fill=c(0.178, 0.182, 0.222), width=1)
    poly((0.40, 0.33, 0.33), (804, 227), (864, 243), (864, 252), (804, 244))                   # the balcony room, lamps on
    poly((0.98, 0.84, 0.72), (806, 230), (836, 237), (836, 243), (806, 238)); poly((0.80, 0.66, 0.58), (840, 239), (862, 244), (862, 249), (840, 245))
    for x in (816, 829, 847, 856):
        d.line(q((x, 230 + (x - 804) * 0.25), (x, 252)), fill=c(0.24, 0.215, 0.24), width=2)
    poly((0.115, 0.115, 0.142), (803, 245), (872, 255), (872, 259), (803, 249))
    for a, b in ((807, 824), (828, 845), (850, 864)):
        rect_((0.262, 0.262, 0.310), a, 262, b, 282); d.line(q((a, 272), (b, 272)), fill=c(0.17, 0.17, 0.21), width=2)
    rect_((0.22, 0.222, 0.27), 803, 288, 822, 420); rect_((0.93, 0.74, 0.58), 806, 285, 813, 300); rect_((0.62, 0.48, 0.42), 806, 302, 813, 309)
    rect_((0.86, 0.62, 0.45), 767, 248, 777, 257); rect_((0.13, 0.13, 0.155), 771, 248, 772, 257); rect_((0.52, 0.41, 0.36), 762, 290, 776, 294); rect_((0.20, 0.20, 0.235), 740, 238, 756, 252); rect_((0.20, 0.20, 0.235), 712, 230, 728, 246)
    poly((0.082, 0.082, 0.104), (676, 158), (760, 196), (888, 235), (888, 242), (803, 224), (676, 178))             # the eave
    d.line(q((676, 157), (760, 195), (888, 234)), fill=c(0.27, 0.27, 0.335), width=3)
    out = np.asarray(im, np.float32) / 255
    rgb = np.dstack([gaussian_filter(out[..., n], 0.55 * k) for n in range(3)]) * (0.94 + 0.12 * tex.fbm(max(W, H), max(W, H), 30, 30, 4, 3)[:H, :W, None])
    lamp = np.clip(out[..., :3].max(2) - 0.5, 0, 1)
    rgb += gaussian_filter(lamp, 5 * k)[..., None] * np.array([1.0, 0.70, 0.45]) * 0.9
    y = np.arange(H)[:, None, None] / H                              # the foot of it all is lost in the rain
    rgb = rgb * (1 - 0.35 * y ** 2) + np.array([0.135, 0.138, 0.165]) * 0.35 * y ** 2
    al = gaussian_filter(out[..., 3], 0.4 * k); al[:3] = al[-3:] = 0; al[:, :3] = al[:, -3:] = 0
    return Image.fromarray((np.clip(np.dstack([rgb, al]), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def neighbours():
    """The two-storey house over the hedge, a timber shed, blocks, trees and lights further off."""
    E = EYE
    r0 = (680, 150, 1480, 420)
    E.hang("distance", distance(r0), r0, 62)
    for x, y, r, c in ((948, 298, 1.5, (1.0, 0.72, 0.46)), (1011, 220, 2.6, (0.80, 0.88, 1.0)), (1013, 272, 1.6, (1.0, 0.84, 0.68)), (1100, 277, 1.2, (1.0, 0.72, 0.5)), (922, 268, 1.3, (0.95, 0.80, 0.66)), (822, 236, 1.2, (1.0, 0.82, 0.66))):
        G.far_light(E, x, y, 38, c, r, 15 + 5 * r, 0.42)
    r1 = (870, 100, 2010, 350)
    E.hang("far-trees", P.foliage(r1, ((1085, 238, 42, 44), (1058, 262, 40, 34), (1112, 215, 28, 26), (1128, 262, 42, 42), (1040, 285, 40, 26), (968, 264, 15, 15), (985, 280, 30, 20), (940, 302, 60, 16), (1200, 225, 50, 90), (1275, 215, 60, 105), (1370, 230, 90, 80), (1500, 210, 100, 100), (1650, 240, 110, 80), (1790, 255, 100, 66), (1900, 290, 80, 36)),
                                  (0.142, 0.148, 0.178), (0.205, 0.212, 0.245), 5, 2.2, 171, 0.8, 0.6, (((1086, 345, 5), (1088, 270, 3)), ((968, 340, 3), (968, 270, 2))), ((0.19, 0.19, 0.24), 0.4), gaps=0.08), r1, 45)
    r3 = (600, 90, 800, 340)
    E.hang("trees-house", P.foliage(r3, ((655, 235, 34, 60), (680, 285, 50, 45), (640, 290, 40, 45)), (0.125, 0.130, 0.155), (0.19, 0.20, 0.215), 5, 2.2, 173, 0.8, 0.5, gaps=0.08), r3, 27)
    j = np.random.default_rng(12)
    hedge = tuple((float(x), 340 + 8 * j.random(), 40.0, 58 + 22 * j.random()) for x in range(812, 1990, 34))
    for name, r2, k in (("hedge", (785, 240, 1300, 405), 2.0), ("hedge-on", (1240, 240, 2010, 405), 1.0)):
        E.hang(name, P.foliage(r2, tuple(c for c in hedge if r2[0] - 60 < c[0] < r2[2] + 60), (0.052, 0.056, 0.058), (0.180, 0.185, 0.135), 5.0, 2.4, 172, k, 0.35, gaps=0.06), r2, 17)
    v = lambda *o: tag(list(o), part="vista")
    shed = [box("shed", (1.9, 1.4, 1.95), (0, 0, 0), mat("shed-gap", (0.05, 0.042, 0.042), 1), base=True)]
    boards = G.timber_mat((0.185, 0.140, 0.128), seed=7)
    for i in range(15):
        shed.append(G.timber("shed-board", (1.92, 0.03, 0.112), (0, -0.71, 0.08 + i * 0.128), boards, 0.003, base=True))
    shed += [box("shed-roof", (2.1, 1.6, 0.07), (0, 0, 1.95), mat("shed-roof", (0.12, 0.115, 0.13), 0.9), 0.01, base=True), G.lit_pane("shed-window", [(0.02, -0.735, 0.95), (0.22, -0.735, 0.95), (0.22, -0.735, 1.24), (0.02, -0.735, 1.24)], (0.98, 0.70, 0.46))]
    v(*move(shed, (-4.75, 12.0, 0), -8))
    point("shed-light", (-4.70, 11.02, 1.12), (1.0, 0.62, 0.36), 7)


def lounge_beyond():
    """The near corner of the lounge room, behind its door."""
    wall, floor, ceil = mat("k-wall"), mat("k-floor"), mat("k-ceiling")
    x0, x1, y0, y1, H = -6.4, WALL - 0.12, -6.2, -2.70, 2.7
    P_ = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    o = [mesh_obj("l-floor", [(*p, 0.0) for p in P_], [(0, 1, 2, 3)], floor), mesh_obj("l-ceiling", [(*p, H) for p in P_], [(3, 2, 1, 0)], ceil)]
    for a, b in ((0, 1), (2, 3), (3, 0)):
        o.append(mesh_obj("l-wall", [(*P_[a], 0), (*P_[b], 0), (*P_[b], H), (*P_[a], H)], [(1, 0, 3, 2)], wall))
    o.append(mesh_obj("l-wall", [(x1, y0, 0), (x1, LOUNGE[0], 0), (x1, LOUNGE[0], H), (x1, y0, H)], [(0, 1, 2, 3)], wall))
    cloth = G.cushion_mat((0.34, 0.305, 0.30), 55, creases=1.2); dark = G.timber_mat((0.135, 0.11, 0.108))
    o += [box("l-sofa", (0.95, 2.1, 0.40), (-5.75, -4.2, 0.05), cloth, 0.05, 3, base=True), box("l-sofa-back", (0.24, 2.1, 0.50), (-6.14, -4.2, 0.36), cloth, 0.07, 3, base=True)]
    o += [box("l-sofa-arm", (0.95, 0.20, 0.30), (-5.75, y, 0.32), cloth, 0.06, 3, base=True) for y in (-5.18, -3.22)]
    o += [G.timber("l-table", (0.55, 1.1, 0.05), (-4.6, -4.4, 0.36), dark, base=True)] + [G.timber("l-table-leg", (0.05, 0.05, 0.36), (-4.6 + a * 0.22, -4.4 + b * 0.5, 0), dark, base=True) for a in (-1, 1) for b in (-1, 1)]
    o += [box("l-rug", (2.2, 2.6, 0.012), (-4.8, -4.4, 0.002), mat("l-rug", (0.30, 0.27, 0.275), 1.0), base=True)]
    o += move(picture(1.0, 0.7, tex.abstract(31), seed=31), (x0 + 0.02, -4.2, 1.55), 90)
    sh = [tube("l-lamp", [(-6.0, -2.98, 0), (-6.0, -2.98, 1.35)], 0.012, black_metal(), smooth_path=False), tag(lathe("l-shade", [(0.13, 0), (0.17, -0.26)], (-6.0, -2.98, 1.56), G.shade_mat(0.26, 0.8), 24), light="none", nolight=1)]
    sh[1].visible_shadow = sh[1].visible_diffuse = False
    point("l-lamp", (-5.75, -3.2, 1.55), G.INDOORS, 26, 0.12); area("l-fill", (-4.8, -4.4, 2.6), (-4.8, -4.4, 0), G.INDOORS, 34, (2, 2.4))
    for a in o:
        a["texel"] = 0.4
    tag(o + sh, part="vista")


def around():
    """What closes the patio where the painter does not look: a screen at the near end, a fence with a gate to the backyard on the
    right, the garden wall round the pool, a path to the barbecue, trees all round."""
    wood = G.timber_mat((0.185, 0.150, 0.142), seed=12)
    v = lambda o: tag(o, part="vista", texel=0.35)
    g0, g1 = -1.95, -0.85                                 # the gate, between these
    for a, b, h in (((-3.05, -4.40), (3.10, -4.40), 2.15), ((3.10, g1 + 0.1), (3.10, 4.40), 1.95), ((3.10, -4.40), (3.10, g0 - 0.1), 1.95), ((3.10, 4.40), (7.60, 4.40), 1.95), ((7.60, 4.40), (7.60, 13.6), 1.95)):
        v(G.fence_run(a, b, h, wood))                     # each faces the patio: left of its direction
    v(ghost(G.gate(g1 - g0 - 0.02, 1.80, "gate-backyard", (3.10, (g0 + g1) / 2, 0), -90, -1.35, wood)))
    v([box("step-stone", (0.42, 0.62, 0.03), (3.55 + i * 0.62, -1.4 + 0.05 * (-1) ** i, -0.02), mat("coping"), 0.01, base=True) for i in range(4)])
    G.wall_lamp((-0.4, -4.37, 1.75), (0, 1), 5.0); G.wall_lamp((3.07, 0.6, 1.55), (-1, 0), 3.0)
    # a long planter under the screen
    v([G.timber("planter", (2.6, 0.42, 0.44), (0.9, -4.08, 0), wood, 0.01, base=True), box("planter-soil", (2.5, 0.34, 0.02), (0.9, -4.08, 0.425), mat("garden-soil"), base=True)])
    leaf, gold = (0.150, 0.170, 0.125), (0.42, 0.42, 0.26)
    for i in range(5):
        tag(move(P.bush(0.62, 0.62, 70, 0.22, leaf, gold, 140 + i, 9, 0.44, 0.30, 4), (-0.1 + i * 0.5, -4.08, 0.42)), part="vista")
    for x, y, h in ((4.6, -3.4, 3.2), (4.8, 1.6, 3.5), (5.2, -5.8, 3.6), (1.6, -5.9, 3.3), (-1.4, -6.0, 3.6), (8.9, 6.8, 3.2), (8.9, 2.4, 3.6)):
        tag(move(P.bush(h, 2.8, 170, 0.62, leaf, gold, int(150 + x * 7), 11, 0.34, 0.42, 5), (x, y, 0)), part="vista")
    for x, y in ((-4.6, 9.6), (-6.2, 9.0), (-7.8, 8.6), (-9.4, 8.4)):         # a hedge past the end of the house, along the way to the barbecue
        tag(move(P.bush(2.0, 2.0, 90, 0.50, leaf, gold, int(170 - x * 5), 11, 0.34, 0.42, 5), (x, y, 0)), part="vista")
    v([box("step-stone", (0.80, 0.46, 0.03), (-1.95 - i * 0.22, 4.75 + i * 0.66, -0.015), mat("coping"), 0.01, base=True) for i in range(6)])
    soil = mat("garden-soil")
    G.ground("ground7", -45, 45, -45, -4.42, soil, cell=6.0); G.ground("ground8", -45, -9, -4.42, 45, soil, cell=6.0)
    G.horizon((0.115, 0.118, 0.142), (0.185, 0.19, 0.20), 4, 47, 10, (-36, 30))


def marks():
    """The ways out, and what a hand or a tired back finds to use."""
    way_out("kitchen", (WALL, 1.80, 0), (-1.6, 2.35), "slider-kitchen")
    way_out("lounge-room", (WALL, LOUNGE[1] - 0.40, 0), (-1.6, -3.1), "slider-lounge")
    way_out("backyard", (3.10, -1.40, 0), (2.0, -1.2), "gate-backyard")
    way_out("bbq-area", (-1.55, 4.25, 0), (-1.2, 3.0))
    usable("lamp", (-2.42, -1.55, 1.70), (-1.95, -1.05)); usable("lamp", (-0.4, -4.3, 1.75), (-0.4, -3.6), name="lamp-screen")
    usable("sit", (-2.45, 0.30, 0.46), (-1.5, 0.30), name="sofa"); usable("sit", (-0.60, 1.80, 0.46), (-0.5, 1.0), name="chair"); usable("sit", (-1.04, -1.60, 0.44), (-1.0, -0.75), name="near-chair")
    usable("books", (-0.68, 0.05, 0.42), (0.15, 0.05)); usable("candle", (-0.71, 0.05, 0.46), (0.15, 0.25)); usable("plant", (1.5, 1.56, 0.9), (0.8, 1.2))


def build():
    ambient((0.645, 0.645, 0.725), 1.0)
    G.deck(-W / 2, W / 2, -D / 2, D / 2, G.deck_mat(color=(0.200, 0.122, 0.098), grain=1.1, boards=0, glints=0.0, wet=1.6, wetblur=0.6, ripple=0.6, cover=0.75, edge=0.30, damp=0.45, gap=9, worn=0.3), "y")
    house()
    kitchen_beyond()
    roof()
    lounge()
    table_things()
    lamp()
    beyond()
    lounge_beyond()
    around()
    marks()
    move(P.cane_palm(1.22, 0.84, 26, 4, green=GREEN, lit=TIP, pot_r=0.29, pot_h=0.615, leaflets=26, long=0.54, wide=0.030, sag=0.75), (1.50, 1.56, 0))
    move(P.cane_palm(1.68, 1.00, 28, 5, green=GREEN, lit=TIP, pot_r=0.36, pot_h=0.62, leaflets=26, long=0.62, wide=0.034, sag=0.75), (-2.60, 2.78, 0), 40)
    move(P.cane_palm(1.10, 0.50, 18, 6, green=GREEN, lit=TIP, pot_r=0.30, pot_h=0.62, leaflets=24, long=0.54, wide=0.032, sag=0.75), (-2.25, 3.85, 0), 100)
    move(P.cane_palm(1.02, 0.30, 22, 7, green=GREEN, lit=TIP, pot_r=0.27, pot_h=0.55, leaflets=22, long=0.34, wide=0.024, sag=0.55), (-2.56, -2.06, 0), 65)
    G.shade(G.ring(1.53, 1.50, 0.33, 0.30), 0.62, 0.05); G.shade(G.ring(-2.57, 2.74, 0.40), 0.5, 0.07); G.shade(G.ring(-2.2, 3.8, 0.34), 0.5, 0.07); G.shade(G.ring(-2.53, -2.1, 0.32), 0.5, 0.06); G.shade(G.ring(-2.84, -1.57, 0.19), 0.5, 0.04)
    # string lights: along the house, then across the front, each bulb where the painting has it
    up = lambda p: (p[0], p[1], p[2] + 0.045)
    a = [up(EYE.wall(px, py, x=-2.86)) for px, py in ((400, 8), (451, 30), (499, 50), (548, 67), (597, 82))]
    b = [up(EYE.wall(px, py, y=3.98)) for px, py in ((641, 90), (695, 96), (750, 99), (811, 99), (868, 98), (930, 91), (991, 81), (1055, 68), (1119, 48), (1197, 16))]
    G.festoon([(-2.86, -1.1, 3.50), (-2.86, -0.35, 3.44)] + a, 5.0, spare=((-2.86, -1.9, 3.62), (-2.90, 3.92, 3.90)), shy=(0.55, 0, -0.35))
    G.festoon(b, 6.0, spare=((-2.90, 3.92, 3.90), (1.90, 3.6, 3.9)))
    q = np.random.default_rng(4)
    for x, y, tall, wide, k in ((975, 638, 34, 13, 1.7), (1120, 666, 20, 7, 1.5), (826, 703, 22, 16, 1.2), (925, 548, 12, 4, 0.7), (1068, 520, 14, 4, 0.5), (884, 640, 26, 6, 0.4)):      # warm streaks on the wet boards, in splinters
        for _ in range(9 if tall > 20 else 5):
            t = q.normal(0, 0.5); G.glint(EYE, x + q.normal(0, 0.45) * wide * (1 - 0.4 * abs(t)), y + t * tall, 0.05 + 0.20 * q.random() * tall / 30, 0.022 + 0.050 * q.random(), strength=round(k * (0.5 + 0.7 * q.random()), 1))
    for x, y, l, w, k in ((1000, 452, 0.5, 0.10, 0.9), (1045, 432, 1.1, 0.12, 1.2), (1088, 430, 0.7, 0.08, 0.8), (962, 440, 0.4, 0.06, 0.6)):      # and in the pool
        G.glint(EYE, x, y, l, w, strength=k)
    point("palm-light", (0.75, 2.4, 2.0), G.INDOORS, 16, 0.3); point("palm-light2", (-1.7, 2.7, 2.2), G.INDOORS, 10, 0.3)
    area("sky-light", (0.5, 9.5, 5.0), (-0.3, 0, 0.3), (0.62, 0.58, 0.82), 90, (7, 4))
    someone("sofa", (-2.55, 0.30, 0.46), (0.5, 0.30), "lounge", ("sofa", "sitting", "relaxing", "coffee", "talking", "rain"))
    someone("chair", (-0.60, 1.80, 0.46), (-0.8, -1.5), "lounge", ("chair", "reading", "drink", "sitting"))
    someone("deck", (0.30, 3.05, 0), (0.9, 8), "stand", ("rain", "looking", "pool", "watching", "standing"))
    someone("table", (0.45, 0.35, 0), (-1.5, 0.3), "talk", ("talking", "chatting", "waiting"))
    G.people_lamps(((-1.2, 0.6, 3.0), 55, G.BULB), ((0.4, 3.4, 3.1), 45, G.BULB), ((1.0, -1.6, 2.4), 30, G.INDOORS), ((-1.0, -0.2, 1.75), 16, G.INDOORS))
    hero(**VIEW)
    return {"key": {"power": 2.4}, "fill": {"sky": "#b9adb4", "ground": "#5a4c4a", "power": 1.5}, "rain": RAIN, "waterLevel": 0.0, "limits": {"yaw": 0.55, "left": 0.50, "up": 0.30, "down": 0.10}, "probe": [0, 1.3, 0.5], "look": {"focus": [16.0, 50.0, 0.9], "contrast": 1.05, "brush": 0.10}}
