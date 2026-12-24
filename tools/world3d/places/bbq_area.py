"""Barbecue area: the stainless barbecue, the long table under string lights, wet paving, the pool and the city beyond."""

import math

import numpy as np

from kw3d import garden as G
from kw3d import plants as P
from kw3d import tex
from kw3d.cloth import pillow
from kw3d.core import *
from kw3d.core import glow as halo
from kw3d.props import *

W, D = 9.5, 7.0
WALL = 4.75                 # the lounge's outside wall
HEAD = 2.88
RAIN = [{"size": [18, 7, 14], "at": [0, 0, -5], "count": 900, "opacity": 0.13, "thick": 0.6, "length": 0.26, "clear": 1.6},      # streaks; drops caught by the light
        {"size": [18, 7, 13], "at": [0, 0, -5], "count": 10500, "opacity": 0.34, "thick": 0.62, "length": 0.020, "slant": 0.0, "clear": 2.2}]
LEFT, NEAR = -5.2, -6.3     # the fences the painter does not see: beside him and behind him
VIEW = dict(at=(-3.4, -4.7, 1.42), look=(1.154, 1.877, 1.42), fov=31.25, shift=(0, -0.0469))
EYE = G.Eye(**VIEW)
POOL = dict(calm=1, cream="#9fb0b4", base=0.42, ripple=1.3, mirror=0.55, warm=1.8, reach=0.05, net=0.1, shore="-9.0,1.72,-7.95,-3.58")      # how its water is drawn (calmWater in fx.js)


# the big tree at the left, in the painting's pixels
TREE = dict(rect=(-760, -150, 360, 480), color=(0.074, 0.080, 0.082), lit=(0.245, 0.240, 0.205), bark=(0.150, 0.130, 0.135), rim=(0.60, 0.44, 0.35), leaf=11.0, seed=317, fill=3.2, loose=0.5, twigs=1.3, limbs=(
    ((30, 470, 15), (34, 392, 13), (46, 325, 11), (52, 282, 10), (76, 258, 8), (100, 232, 6), (138, 176, 5), (162, 108, 4), (186, 50, 3), (204, 6, 2)),
    ((52, 282, 9), (40, 246, 8), (26, 200, 7), (12, 150, 5), (2, 90, 4), (-12, 30, 3)), ((26, 200, 5), (44, 150, 4), (62, 92, 3), (70, 30, 2)),
    ((76, 258, 6), (112, 214, 5), (160, 176, 4), (196, 140, 3), (232, 108, 2)), ((100, 232, 5), (150, 206, 4), (196, 196, 3), (226, 160, 2)), ((138, 176, 4), (186, 130, 3), (240, 118, 2)),
    ((162, 108, 3), (210, 72, 3), (262, 54, 2), (296, 50, 2)), ((186, 50, 3), (236, 18, 2), (284, 6, 2)), ((162, 108, 3), (140, 60, 3), (120, 10, 2)), ((46, 325, 6), (84, 262, 5), (108, 236, 4), (128, 222, 2)),
    ((14, 470, 11), (8, 380, 9), (-6, 300, 7), (-22, 200, 5), (-40, 90, 3)), ((-330, 470, 20), (-320, 300, 14), (-290, 150, 8), (-250, 40, 4)), ((-320, 300, 9), (-390, 180, 6), (-470, 90, 3)), ((-600, 470, 18), (-600, 280, 12), (-560, 130, 6))),
    masses=((60, 30, 95, 66), (165, 20, 70, 42), (250, 22, 44, 26), (20, 105, 66, 56), (110, 88, 56, 40), (62, 150, 52, 34), (-6, 190, 40, 40), (130, 142, 40, 24), (212, 142, 30, 22), (112, 224, 26, 14), (196, 84, 34, 22),
            (-90, 60, 80, 110), (-200, 90, 110, 120), (-330, 80, 130, 130), (-470, 110, 130, 130), (-620, 130, 110, 140)))


def paving():
    """Dark stone in long courses; rain stands on it in ragged sheets, less of it by the house."""
    stone = tex.tiles((0.112, 0.103, 0.111), 2, 7, 25, 2048, (0.022, 0.020, 0.025), 10, 0.24, 0.5, 0.18, (0.155, 0.146, 0.158), 2.4)
    y0, y1 = NEAR, 3.24
    for name, x0, x1, wet in (("bbq-paving", LEFT, 2.35, 3.0), ("bbq-paving-dry", 2.35, W / 2, 1.0)):
        m = mat(name, (1, 1, 1), 0.6, image=stone, fx="wet", wet=wet, wetblur=0.50, ripple=0.65, patch=1.0, keep=0.085, cover=0.565, edge=0.030, damp=0.22, glints=0.15, rag=2.6, spit=0.8)
        for a, b, k in ((-D / 2, y1, 1.0), (y0, -D / 2, 0.45)):
            c = [(x0, a, 0), (x1, a, 0), (x1, b, 0), (x0, b, 0)]
            tag(mesh_obj("paving", c, [(0, 1, 2, 3)], m, [(q[0] / 2.1, q[1] / 2.1) for q in c]), texel=k)


def table_set():
    wood = G.timber_mat((0.155, 0.130, 0.125))
    move(G.slat_table(1.14, 2.15, 0.74, wood, 7, leg=0.08, apron=0.085, inset=0.03, sheen=G.table_top((0.31, 0.235, 0.200), wet=0.9, wetblur=1.8), edges=(0.36, 0.30, 0.28)), (1.305, -0.46, 0), 90)
    far, near = G.cushion_mat((0.47, 0.405, 0.375), 73, creases=0.6), G.cushion_mat((0.390, 0.340, 0.330), 74, creases=0.7)
    panel = mat("chair-panel-near", (1, 1, 1), 0.95, image=tex.linen((0.290, 0.258, 0.256), 74, amount=0.12))
    for i, (x, y, r) in enumerate([(0.70, -1.33, 180), (1.49, -1.34, 178), (1.08, 0.60, 2), (1.98, 0.60, -3)]):
        move(G.dining_chair(m=wood, fabric=near if y < 0 else far, panel=panel, seed=i + 1, puff=0.018, edges=(0.215, 0.185, 0.178)), (x, y, 0), r)
    G.esky(0.55, 0.31, 0.39, 0.79, (0.075, -0.715, 0), -90)
    G.shade([(0.25, -1.75), (2.45, -1.75), (2.45, 0.35), (0.25, 0.35)], 0.62, 0.16); G.shade([(-0.10, -1.02), (0.28, -1.02), (0.28, -0.42), (-0.10, -0.42)], 0.55, 0.05)
    t = 0.74
    tray = mat("tray", (0.08, 0.075, 0.08), 0.45)
    lathe("tray", [(0, 0), (.165, 0), (.178, .008), (.180, .024), (.172, .024), (.168, .010), (0, .010)], (1.10, -0.42, t), tray, 40)
    move(candle(0.030, 0.034, False, 9), (1.085, -0.47, t + 0.010)); halo((1.085, -0.47, t + 0.075), 0.40, "#ffb070", 1.0)
    glass = mat("clear-glass", (0.60, 0.53, 0.49), 0.06, alpha=0.07, fx="glass", double=True, rim=0.9, rimtint="#b8a498")
    for x, y, r, h in ((1.085, -0.47, 0.060, 0.135), (1.17, -0.38, 0.030, 0.27), (1.02, -0.345, 0.036, 0.085)):
        g = lathe("tumbler", [(0, 0), (r * .92, 0), (r, .01), (r, h), (r - .003, h), (r - .004, .012), (0, .010)], (x, y, t + 0.010), glass, 28)
        tag(g, light="none", fx="glass"); g.visible_shadow = g.visible_diffuse = False
        G.edge_line([[(x + math.cos(a) * r, y + math.sin(a) * r, t + 0.010 + h) for a in np.linspace(0, 2 * math.pi, 25)]], 0.0013, (0.66, 0.60, 0.57))
    move(P.pot(0.135, 0.185, "taper", (0.105, 0.098, 0.108), 0.6), (1.70, -0.30, t))
    g = P.Greenery(301); P.straps(g, 1.70, -0.30, 0.26, 0.17, 190, 0.019, 0.35); P.straps(g, 1.70, -0.30, 0.19, 0.20, 150, 0.018, 0.1)
    move(g.mesh("table-grass", mat("table-grass", (1, 1, 1), 0.7, image=P.strap_sheet((0.215, 0.220, 0.138), (0.74, 0.66, 0.44), 0.6), double=True)), (0, 0, t + 0.15))
    box("herb-box", (0.16, 0.13, 0.055), (1.36, -0.08, t), tray, 0.01, base=True)
    g, w = P.Greenery(303), P.Greenery(303)
    P._sprigs(g, w, (0, 0, 0), 7, 0.24, 0.12, (0.035, 0.014), g.r, 3, 5, 0.3)
    move([g.mesh("herb-leaves", P.leaf_mat("shrub", True)), w.mesh("herb-stems", P.bark_mat((0.22, 0.2, 0.14)))], (1.36, -0.08, t + 0.05))


def pergola():
    wood = G.timber_mat((0.108, 0.094, 0.100), seed=6)
    x0, y1 = 1.47, 3.18
    out = [G.timber("post", (0.155, 0.155, 3.35), (x0 + 0.02, y1, 0), G.timber_mat((0.135, 0.112, 0.110), seed=16), 0.008, base=True)]
    beams = [G.timber("beam-front", (0.12, 7.0, 0.27), (x0 - 0.02, y1 - 3.4, 3.21), wood, 0.008, base=True), G.timber("beam-end", (3.4, 0.12, 0.27), (x0 + 1.62, y1, 3.21), wood, 0.008, base=True)]
    deep = [x0 + 0.62 + i * 0.62 for i in range(5)]
    for x in deep:
        beams.append(G.timber("rafter", (0.085, 6.6, 0.24), (x, y1 - 3.36, 3.23), G.timber_mat((0.185, 0.150, 0.142), seed=7), 0.005, base=True))
    for i in range(20):
        beams.append(G.timber("batten", (3.2, 0.10, 0.03), (x0 + 1.70, y1 - 0.2 - i * 0.335, 3.475), G.timber_mat((0.130, 0.108, 0.108), seed=9), 0.003, base=True))
    G.edge_line([[(x - 0.044, y1 - 6.6, 3.231), (x - 0.044, y1 - 0.07, 3.231)] for x in deep] + [[(x0 - 0.081, y1 - 6.9, 3.211), (x0 - 0.081, y1 + 0.1, 3.211)]], 0.003, (0.27, 0.215, 0.195))
    beams.append(ghost(mesh_obj("pergola-top", [(x0 - 0.1, y1 - 6.9, 3.52), (WALL, y1 - 6.9, 3.52), (WALL, y1 + 0.1, 3.52), (x0 - 0.1, y1 + 0.1, 3.52)], [(3, 2, 1, 0), (0, 1, 2, 3)], mat("pergola-top", (0.05, 0.046, 0.055), 1.0))))
    tag(beams, part="shell")
    return out


def house():
    """The wall with the lounge doors, and the lower wing further back with its lit window and deep eave."""
    v = lambda o: tag(o, part="vista")
    render = mat("bbq-render", (1, 1, 1), 0.95, image=tex.plaster((0.310, 0.285, 0.288), 45, 0.12))
    dark = mat("bbq-dark-panel", (1, 1, 1), 0.9, image=tex.plaster((0.160, 0.154, 0.172), 46, 0.10))
    grey = mat("bbq-grey", (1, 1, 1), 0.9, image=tex.plaster((0.24, 0.225, 0.25), 47, 0.10))
    y0, y1, top = -2.7, 2.42, 3.75
    vv, f = [], []
    for a, b, p, q in ((y1, 3.41, 0, top), (y0, y1, HEAD, top), (NEAR - 0.1, y0, 0, top), (4.74, 5.20, 0, top)):
        n = len(vv); vv += [(WALL, a, p), (WALL, b, p), (WALL, b, q), (WALL, a, q)]; f.append((n, n + 3, n + 2, n + 1))
    v([ghost(mesh_obj("wall", vv, f, render))])
    v([box("panel", (0.1, 1.33, top), (WALL + 0.14, 4.075, 0), dark, base=True), *[box("panel-side", (0.14, 0.05, top), (WALL + 0.07, y, 0), render, base=True) for y in (3.40, 4.765)]])
    w = y1 - y0
    d = window(w, HEAD, frame=0.085, depth=0.15, mull=0.11, material=G.frame_mat(), glass=G.window_glass(0.09), split=[(y1 - 0.93) / w, (y1 + 0.75) / w])
    G.black_window(move(d, (WALL + 0.05, (y0 + y1) / 2, 0), -90))
    frame = G.frame_mat(); xf = WALL - 0.033                       # light along the frame's profiles
    d.append(G.edge_line([[(xf, y, 0.06), (xf, y, HEAD - 0.07)] for y in (y1 - 0.02, y1 - 0.085, 0.875, 0.985)] + [[(xf, y0 + 0.08, HEAD - 0.085), (xf, y1 - 0.085, HEAD - 0.085)]], 0.0035, (0.185, 0.165, 0.17)))
    v(d + [box("head", (0.12, w + 0.1, 0.10), (WALL - 0.02, (y0 + y1) / 2, HEAD), frame, 0.006, base=True), box("step", (0.10, w, 0.05), (WALL - 0.04, (y0 + y1) / 2, 0), frame, 0.004, base=True)])
    # the wing beyond: wall, window, fascia and soffit
    a, b = 5.72, 8.05
    v([box("wing-pier", (0.35, 0.62, 3.1), (WALL + 0.10, 5.40, 0), grey, 0.006, base=True), box("wing-pier2", (0.35, 1.05, 3.1), (WALL + 0.10, 8.57, 0), grey, 0.006, base=True),
       box("wing-head", (0.30, b - a, 0.45), (WALL + 0.10, (a + b) / 2, 2.66), grey, base=True)])
    v(G.black_window(move(window(b - a, 2.66, 2, frame=0.07, depth=0.12, mull=0.09, material=G.frame_mat(), glass=G.window_glass(0.09), split=[0.62]), (WALL + 0.02, (a + b) / 2, 0), -90)))
    # its eave is cut along the painter's line of sight, so that it runs into the pier and shows no end
    near = lambda x: EYE.wall(753, 100, x=x)[1]
    dark_ = mat("fascia", (0.155, 0.15, 0.178), 0.8); xf, z0, z1 = 4.10, 3.08, 3.50
    v([mesh_obj("fascia", [(xf, 11.05, z0), (xf, near(xf), z0), (xf, near(xf), z1), (xf, 11.05, z1)], [(0, 1, 2, 3)], dark_), box("fascia-end", (3, 0.10, 0.42), (5.6, 11.0, z0), dark_, base=True),
       mesh_obj("fascia-cut", [(xf, near(xf), z0), (WALL + 0.02, near(WALL + 0.02), z0), (WALL + 0.02, near(WALL + 0.02), z1), (xf, near(xf), z1)], [(0, 1, 2, 3)], dark_),
       mesh_obj("wing-soffit", [(xf, 11, z0 + 0.01), (WALL + 0.2, 11, z0 + 0.01), (WALL + 0.2, near(WALL + 0.02), z0 + 0.01), (xf, near(xf), z0 + 0.01)], [(0, 1, 2, 3)], mat("wing-soffit", (0.26, 0.225, 0.22), 0.9)),
       mesh_obj("wing-roof", [(xf, near(xf), z1), (WALL + 2, near(WALL + 0.02), z1), (WALL + 2, 11, z1), (xf, 11, z1)], [(0, 1, 2, 3)], mat("wing-roof", (0.09, 0.09, 0.115), 0.9))])
    G.edge_line([[(xf - 0.004, 11.0, z0 + 0.004), (xf - 0.004, near(xf), z0 + 0.004)], [(xf - 0.004, 11.0, z1), (xf - 0.004, near(xf), z1)]], 0.006, (0.23, 0.215, 0.25))


def lounge_beyond():
    """The lounge through the doors, and the room in the wing."""
    v = lambda *o: tag(list(o), part="vista")
    wall = mat("lb-wall", (1, 1, 1), 0.95, image=tex.plaster((0.42, 0.37, 0.355), 48, 0.06))
    H, yb, xe = 2.95, 2.75, 8.85
    q = lambda n, a, b, c, d, m: v(mesh_obj(n, [a, b, c, d], [(0, 1, 2, 3)], m))
    q("lb-floor", (WALL, -3.4, 0), (12, -3.4, 0), (12, 5, 0), (WALL, 5, 0), mat("lb-floor", (1, 1, 1), 0.5, image=tex.planks((0.27, 0.20, 0.17), 8)))
    q("lb-ceiling", (WALL, 5, H), (12, 5, H), (12, -3.4, H), (WALL, -3.4, H), mat("lb-ceiling", (0.60, 0.52, 0.475), 0.95))
    q("lb-tv-wall", (WALL + 0.1, yb, 0), (xe, yb, 0), (xe, yb, H), (WALL + 0.1, yb, H), wall)
    q("lb-side", (xe, 5, 0), (xe, yb, 0), (xe, yb, H), (xe, 5, H), wall)
    q("lb-back", (12, 5, 0), (12, -3.4, 0), (12, -3.4, H), (12, 5, H), wall); q("lb-end", (xe, 4.2, 0), (12, 4.2, 0), (12, 4.2, H), (xe, 4.2, H), wall)
    q("lb-near", (12, -3.4, 0), (WALL, -3.4, 0), (WALL, -3.4, H), (12, -3.4, H), wall)
    cab = mat("k-cab", (1, 1, 1), 0.6, image=tex.wood((0.155, 0.125, 0.12), 0.7, 12, 512, 10))
    v(box("tv", (1.84, 0.05, 0.99), (6.97, yb - 0.05, 1.47), mat("tv", (0.035, 0.034, 0.040), 0.8), 0.008, base=True))
    s = v(box("tv-glow", (1.8, 0.03, 0.02), (6.97, yb - 0.03, 1.44), mat("tv-glow", (1, 1, 1), 0.5, emit=(1.0, 0.80, 0.64), emit_strength=0.9), base=True)); tag(s, light="none", nolight=1)
    area("tv-wash", (6.97, yb - 0.10, 1.40), (6.97, yb, 0.9), G.INDOORS, 2.2, (1.8, 0.04))
    low = mat("console", (0.115, 0.100, 0.104), 0.6)
    v(box("console", (1.96, 0.42, 0.72), (6.50, yb - 0.24, 0.24), low, 0.008, base=True), box("console-top", (2.0, 0.46, 0.03), (6.50, yb - 0.24, 0.96), low, 0.004, base=True), *[box("console-foot", (0.05, 0.3, 0.24), (6.50 + i * 0.85, yb - 0.24, 0), low, base=True) for i in (-1, 1)])
    G.edge_line([[(5.50, yb - 0.472, 0.99), (7.50, yb - 0.472, 0.99)]] + [[(x_, yb - 0.452, 0.28), (x_, yb - 0.452, 0.94)] for x_ in (6.17, 6.83)], 0.004, (0.24, 0.20, 0.19))
    v(lathe("console-bowl", [(0, 0), (.05, 0), (.13, .06), (.125, .06), (0, .012)], (6.0, yb - 0.24, 0.99), mat("jar-1", (0.12, 0.11, 0.115), 0.5), 20), box("console-books", (0.28, 0.2, 0.07), (6.9, yb - 0.24, 0.99), mat("jar-2", (0.30, 0.24, 0.21), 0.5), 0.006, base=True))
    # sideboard with the lamp, shelves behind
    v(box("shelf-back", (0.05, 2.6, 2.3), (11.9, 2.9, 0), cab, base=True), *[box("shelf", (0.4, 2.6, 0.035), (11.7, 2.9, z), cab, base=True) for z in (0.42, 0.95, 1.45)],
      *[box("shelf-post", (0.4, 0.04, 2.4), (11.7, y, 0), cab, base=True) for y in (1.62, 2.9, 4.15)], *[box("cupboard", (0.42, 0.636, 1.16), (11.69, 1.94 + i * 0.645, 1.76), mat("cupboard", (0.27, 0.228, 0.215), 0.8), 0.006, base=True) for i in range(4)])
    r = np.random.default_rng(6)
    for i in range(16):
        h = 0.12 + r.random() * 0.2
        v(lathe("shelf-jar", [(0, 0), (.05, 0), (.06, h * .5), (.03, h), (0, h)], (11.6, 1.8 + r.random() * 2.2, (0.455, 0.985, 1.485)[i % 3]), mat(f"jar-{i % 3}", ((0.42, 0.34, 0.30), (0.12, 0.11, 0.115), (0.30, 0.24, 0.21))[i % 3], 0.5), 12))
    p = EYE.wall(1207, 362, y=2.35)
    v(box("lamp-table", (1.3, 0.45, 0.05), (p[0] + 0.25, 2.35, p[2] - 0.05), cab, 0.005, base=True), box("lamp-table2", (1.2, 0.40, p[2] - 0.1), (p[0] + 0.25, 2.35, 0.02), cab, 0.005, base=True))
    v(*[tube("tripod", [(p[0] + math.cos(a) * .12, 2.35 + math.sin(a) * .12, p[2]), (p[0], 2.35, p[2] + 0.30)], 0.010, cab, smooth_path=False) for a in (0.4, 2.5, 4.6)])
    sh = v(lathe("lamp-shade", [(.215, 0), (.165, .30)], (p[0], 2.35, p[2] + 0.28), G.shade_mat(0.304), 28)); tag(sh, light="none", nolight=1); sh[0].visible_shadow = False
    point("lb-lamp", (p[0], 2.30, p[2] + 0.42), G.INDOORS, 24, 0.1); spot("lamp-fan", (p[0], 2.45, p[2] + 0.60), (p[0], 2.78, p[2] + 1.35), G.INDOORS, 30, 80, 1.0, 0.05)
    G.wash(p[0], yb - 0.012, p[2] + 0.55, 1.5, 1.35, (1.0, 0.82, 0.66), 0.55, 9.0, soft=True)
    down = G.wash(p[0], yb - 0.014, 0, 1.5, 0.95, (1.0, 0.82, 0.66), 0.45, 9.0, soft=True); move(down, (0, 0, 0)); down.matrix_world = Matrix.Translation((2 * p[0], 0, p[2] + 0.33)) @ Matrix.Rotation(math.pi, 4, "Y")
    # sofa by the glass, its back to us at an angle
    cloth = lambda c, k: mat(f"lb-cloth-{k}", (1, 1, 1), 0.95, image=tex.linen(c, 49 + k, amount=0.10))
    so, mid, deep = cloth((0.265, 0.232, 0.225), 0), cloth((0.31, 0.268, 0.255), 1), cloth((0.20, 0.175, 0.172), 2)
    x, y = 6.7, 0.95
    area("shelf-light", (10.6, 2.6, 2.4), (11.9, 2.7, 1.2), (1.0, 0.86, 0.75), 60, (2.4, 0.4))
    seam = cloth((0.44, 0.38, 0.36), 3)
    v(box("sofa-base", (0.98, 2.9, 0.16), (x + 0.05, y - 0.35, 0.14), so, 0.03, 3, base=True), box("sofa-back", (0.20, 2.9, 0.56), (x + 0.48, y - 0.35, 0.16), so, 0.05, 4, base=True), *[box("sofa-arm", (0.98, 0.18, 0.44), (x + 0.05, q_, 0.14), so, 0.05, 4, base=True) for q_ in (y + 1.05, y - 1.75)],
      *[box("sofa-foot", (0.05, 0.05, 0.14), (x + 0.05 + a * 0.42, y - 0.35 + b * 1.38, 0), cab, base=True) for a in (-1, 1) for b in (-1, 1)])
    for i in range(3):
        cy = y + 0.53 - i * 0.875
        v(G.tilt(G.box_cushion(0.80, 0.855, 0.17, mid, 130 + i, seam), (x - 0.02, cy, 0.385), (0, 0, 0)), G.tilt(G.box_cushion(0.46, 0.84, 0.17, mid, 134 + i, seam, 0.03, 0.03), (x + 0.32, cy, 0.68), (0, 76, 0)))
    for i, (dx, dy, t) in enumerate(((0.12, 0.72, 14), (0.10, -0.22, -12), (0.12, -1.1, 9))):
        v(G.tilt(G.throw_cushion(0.44, 0.40, 0.15, deep, 126 + i, so), (x + dx, y + dy, 0.64), (66, 0, -90 + t)))
    cur = mat("k-curtain", (1, 1, 1), 0.95, emit=(0.80, 0.62, 0.55), emit_strength=0.10, image=tex.linen((0.50, 0.465, 0.465), 23, amount=0.06), double=True)
    v(*move([curtain(0.58, H - 0.06, cur, folds=9, depth=0.05, seed=7)], (WALL + 0.30, 2.43, 0.02), -90))
    for px, py in ((6.4, 1.2), (8.2, 1.4), (6.4, -0.8), (8.2, -0.9), (10.4, 1.5), (10.4, -0.8)):
        v(G.downlight((px, py, H), 40))
    area("lb-up", (7.4, 0.6, 0.6), (7.4, 0.8, 3), (1.0, 0.86, 0.75), 190, (4, 4)); area("lb-fill", (9.6, 0.6, 2.85), (9.8, 0.8, 0), (1.0, 0.86, 0.75), 95, (3, 4))
    # the wing's room
    q("wr-floor", (WALL + 0.1, 5.3, 0), (8, 5.3, 0), (8, 9.05, 0), (WALL + 0.1, 9.05, 0), mat("lb-floor", (0.3, 0.3, 0.3))); q("wr-ceil", (WALL + 0.1, 9.05, 2.9), (8, 9.05, 2.9), (8, 5.3, 2.9), (WALL + 0.1, 5.3, 2.9), wall)
    q("wr-back", (8, 9.05, 0), (8, 5.3, 0), (8, 5.3, 2.9), (8, 9.05, 2.9), wall); q("wr-end", (WALL + 0.1, 9.05, 0), (8, 9.05, 0), (8, 9.05, 2.9), (WALL + 0.1, 9.05, 2.9), wall)
    p = EYE.wall(668, 268, y=9.03)
    v(*move(picture(0.72, 0.92, seed=78, mount=0.16, mount_color=(0.44, 0.38, 0.35)), p))
    v(box("wr-sofa", (2.6, 0.8, 0.75), (6.6, 8.5, 0), mat("wr-sofa", (0.17, 0.14, 0.135), 0.9), 0.1, 4, base=True))
    v(*[o for o in move(P.bushy_pot(0.45, 304, 0.5, (0.11, 0.05), stems=9, pot_r=0.12, pot_h=0.25), (5.5, 7.6, 0.7))], box("wr-stand", (0.4, 0.4, 0.7), (5.5, 7.6, 0), cab, base=True))
    v(*move([curtain(0.6, 2.6, cur, folds=6, depth=0.05, seed=8)], (WALL + 0.25, 8.0, 0.02), -90))
    area("wr-fill", (6.4, 8.6, 2.8), (6.6, 8.6, 0), (1.0, 0.88, 0.80), 170, (2, 4)); area("wr-up", (6.3, 8.6, 0.8), (6.3, 8.6, 3), (1.0, 0.88, 0.80), 170, (2, 4))


def pool_and_garden():
    v = lambda o: tag([x for x in o if x], part="vista")
    stone = mat("coping", (1, 1, 1), 0.4, image=tex.stone((0.26, 0.248, 0.268), (0.40, 0.38, 0.40), 15, 1024, 0.16), fx="wet", wet=0.6, wetblur=1.6, patch=1.0, ripple=0.5)
    G.pool(-9.0, 1.72, 3.58, 7.95, 0.33, G.water_mat("bbq-water", "#243546", "#485f78", 0.95, **POOL), stone, -0.12, 0.85, 0.5, part="vista", lip=0.004)
    pave = mat("beyond-paving", (1, 1, 1), 0.7, image=tex.tiles((0.20, 0.185, 0.205), 2, 5, 25, 1024, (0.06, 0.055, 0.065), 5, 0.1, 0.5, 0.1))
    G.ground("side", 2.05, WALL + 0.2, 3.24, 10, pave, -0.004, 0.5, 0.37); G.ground("far", -9, 2.05, 8.28, 9.7, mat("garden-soil", (0.12, 0.10, 0.095), 1.0), -0.01, 0.6)
    G.ground("past-fence", -45, 35, 9.7, 62, mat("past-fence", (0.16, 0.155, 0.20), 1.0), -0.3, 12)
    # paling fence, upright boards
    fw = mat("paling", (1, 1, 1), 0.85, image=G.boards((0.092, 0.086, 0.098), 31, 8, 1024, 1024, 6, 0.10, joints=False))
    y, x0, x1 = 9.65, -9.5, 6.5
    vv = [(x0, y, 0), (x1, y, 0), (x1, y, 1.62), (x0, y, 1.62)]
    v([mesh_obj("fence", vv, [(0, 1, 2, 3)], fw, [(p[0] / 1.5, p[2] / 3) for p in vv]), G.timber("fence-cap", (x1 - x0, 0.06, 0.05), ((x0 + x1) / 2, y, 1.63), G.timber_mat((0.13, 0.11, 0.11), seed=14))])
    dark, olive, gold = (0.100, 0.112, 0.082), (0.270, 0.242, 0.165), (0.98, 0.86, 0.66)
    twig = (0.36, 0.305, 0.255)
    at = lambda px, y: EYE.wall(px, 400, y=y)[0]
    v(move(P.leafy_tree(1.55, 1.05, 760, 0.16, olive, gold, 311, 4, 0.08, 0.009, 8, 0.36, 0.50, bark=twig), (at(243, 9.0), 9.0, 0)))
    v(move(P.leafy_tree(1.45, 1.00, 640, 0.16, olive, gold, 313, 5, 0.16, 0.010, 8, 0.36, 0.50, bark=twig), (at(400, 8.9), 8.9, 0)))
    v(move(P.leafy_tree(2.85, 1.05, 720, 0.20, dark, (0.32, 0.33, 0.24), 314, 3, 0.25, 0.008, 12, 0.32, 0.36), (at(418, 9.4), 9.4, 0)))
    for i, (px, y, h, w, n) in enumerate(((305, 9.25, 1.65, 1.2, 240), (200, 9.35, 1.6, 1.1, 230), (375, 9.4, 1.3, 0.9, 150), (350, 9.3, 0.8, 0.9, 80), (455, 9.1, 0.9, 1.0, 100), (90, 9.1, 0.95, 1.1, 110), (30, 9.2, 1.1, 1.2, 110), (280, 8.9, 0.4, 0.9, 50), (500, 9.0, 1.2, 1.2, 110), (-80, 9.2, 1.2, 1.8, 120), (-220, 9.2, 1.3, 1.8, 120))):
        v(move(P.bush(h, w, n, 0.21, dark, (0.44, 0.42, 0.27), 320 + i, 9, 0.42, 0.34, 4), (at(px, y), y, 0)))
    for px, y, w in ((243, 8.0, 60), (400, 7.95, 52), (90, 8.3, 12)):
        x = at(px, y)
        spot("bed-light", (x, y, 0.14), (x, y + 1.0, 0.80), (1.0, 0.88, 0.72), w * 19, 84, 1.0, 0.05); point("bed-glow", (x, y + 0.62, 0.28), (1.0, 0.86, 0.68), w * 0.18, 0.04)
    G.wash(at(100, 9.63), 9.632, 0.05, 2.6, 1.55, (0.62, 0.44, 0.35), 0.40, 9.0, soft=True); G.wash(at(243, 9.63), 9.631, 0.05, 2.4, 1.5, (0.62, 0.46, 0.34), 0.45, 9.0, soft=True); G.wash(at(400, 9.63), 9.630, 0.05, 2.2, 1.5, (0.62, 0.46, 0.34), 0.40, 9.0, soft=True)
    for px, w in ((128, 16),):
        point("fence-light", (at(px, 9.45), 9.45, 0.45), (1.0, 0.72, 0.52), w, 0.03)
    # garden seat with a lamp on it, a small chair
    seat = mat("bench-stone", (0.22, 0.20, 0.215), 0.8)
    bx = at(143, 8.70)
    v([box("bench", (0.95, 0.42, 0.05), (bx - 0.03, 8.75, 0.24), seat, 0.01, base=True), box("bench-leg", (0.08, 0.38, 0.24), (bx - 0.44, 8.75, 0), seat, base=True), box("bench-leg", (0.08, 0.38, 0.24), (bx + 0.38, 8.75, 0), seat, base=True),
       box("lawn-chair", (0.45, 0.45, 0.22), (at(342, 8.62), 8.62, 0.05), seat, 0.05, 3, base=True), box("lawn-chair-back", (0.50, 0.12, 0.42), (at(342, 8.84), 8.84, 0.10), seat, 0.05, 3, base=True),
       *[box("lawn-chair-arm", (0.10, 0.48, 0.34), (at(342, 8.62) + i * 0.25, 8.64, 0.02), seat, 0.04, 3, base=True) for i in (-1, 1)]])
    glowb = lathe("bench-lamp", [(0, 0), (.035, .01), (.045, .05), (.035, .10), (.012, .13), (0, .13)], (bx, 8.70, 0.30), mat("bench-lamp", (1, 1, 1), 0.5, emit=(1.0, 0.86, 0.70), emit_strength=3), 14); tag(glowb, light="none", part="vista", nolight=1); glowb.visible_shadow = glowb.visible_diffuse = False
    point("bench-light", (bx, 8.62, 0.50), (1.0, 0.72, 0.42), 9, 0.04); halo((bx, 8.68, 0.37), 0.55, "#ffb880", 0.7)
    pl = EYE.floor(419, 430)
    v([tube("path-post", [(pl[0], pl[1], -0.02), (pl[0], pl[1], 0.03)], 0.010, seat, smooth_path=False)])
    b = lathe("path-lamp", [(0, 0), (.02, .01), (.02, .04), (0, .05)], (pl[0], pl[1], 0.02), mat("bench-lamp", (1, 1, 1)), 10); tag(b, light="none", part="vista", nolight=1); b.visible_shadow = b.visible_diffuse = False
    # the big tree at the left, drawn as the painting has it; straps and the concrete planter at its foot
    foot = EYE.floor(38, 452)
    EYE.hang("big-tree", P.crown(**TREE), TREE["rect"], math.dist(foot[:2], EYE.at[:2]) - 0.3)
    point("tree-foot", (foot[0] + 0.1, foot[1] - 1.0, 0.4), (1.0, 0.72, 0.42), 5, 0.05)
    straps = mat("bbq-straps", (1, 1, 1), 0.7, image=P.strap_sheet((0.125, 0.145, 0.095), (0.55, 0.54, 0.36), 0.7), double=True)
    move(P.pot(0.30, 0.27, "square", (0.27, 0.255, 0.255), 0.8), (-2.12, 2.92, 0))
    g = P.Greenery(318); P.straps(g, -2.14, 2.92, 0.60, 0.36, 90, 0.036, 0.45)
    move(g.mesh("planter-straps", straps), (0, 0, 0.24))
    g = P.Greenery(319); P.straps(g, -2.75, 3.10, 1.0, 0.5, 50, 0.055, 0.5); P.straps(g, -3.4, 3.3, 0.9, 0.6, 50, 0.05, 0.4)
    v([g.mesh("side-straps", straps)])
    # leafy pot by the wall, and leaves close to the painter
    move(P.bushy_pot(0.80, 320, 1.02, (0.23, 0.095), (0.225, 0.235, 0.145), 0.28, 0.66, "taper", (0.115, 0.105, 0.115), 13, True), (2.66, 3.02, 0))
    n = EYE.far(95, 760, 2.5)
    move(P.pot(0.36, 0.24, "square", (0.16, 0.15, 0.155), 0.8), (n[0], n[1], 0), 20)
    move(G.blurred(P.shrub(0.64, 321, 1.15, 1100, (0.125, 0.056), (0.052, 0.070, 0.046), 5, seg=3, flare=0.3), 1.0), (n[0], n[1], 0), 20)


def town():
    """Towers in the rain, a hill with houses, all of it soft with distance."""
    r = (-760, 150, 560, 302)
    dome = ((150, 260), (158, 192), (166, 178), (180, 171), (192, 176), (199, 190), (200, 260)); gable = ((448, 216), (512, 191), (560, 210))
    towers = [(-40, 60, 205, .45), (199, 214, ((199, 204), (206, 204), (206, 198), (214, 198)), .4), (209, 272, ((209, 222), (222, 222), (222, 214), (250, 214), (250, 219), (272, 219)), .55), (326, 378, 240, .35), (105, 152, ((105, 196), (116, 196), (116, 184), (140, 184), (140, 190), (152, 190)), .5), (150, 200, dome, .7), (60, 118, 212, .7), (283, 325, ((283, 193), (287, 193), (287, 187), (318, 187), (318, 192), (325, 192)), 1.0), (376, 452, 243, .55), (330, 350, 247, .7), (0, 40, 226, .6), (266, 332, 258, .3), (448, 560, gable, .85)]
    towers += [(-740 + i * 74, -690 + i * 74, 235 - 40 * ((i * 7) % 5) / 4, .5 + .1 * (i % 4)) for i in range(10)]
    cold, warm = (0.85, 0.92, 1.0), (1.0, 0.82, 0.64)
    seen = ((515, 215, 3.0, cold), (538, 230, 2.6, warm), (517, 232, 2.6, cold), (337, 253, 3.4, cold), (347, 253, 2.3, cold), (337, 275, 3, warm), (484, 281, 3, warm), (536, 283, 3, warm), (262, 268, 2.4, warm), (112, 262, 2.2, warm), (60, 258, 2.4, cold))
    EYE.hang("town", G.skyline(r, tuple(towers), 3, haze=(0.440, 0.395, 0.500), lamps=110, bright=seen), r, 60)
    G.dome(G.dusk(4, (0.255, 0.260, 0.340), (0.345, 0.335, 0.425), (0.50, 0.43, 0.54), (0.64, 0.53, 0.65), 1.15, 0.36, dark=(0.235, 0.23, 0.31)), 18, 150, low=0.5, high=34)


def around():
    """What closes the place where the painter does not look: a fence beside him with the gates to the patio and the pool, one behind
    him, planting and pots along both, trees and roofs beyond."""
    board, wood = G.timber_mat((0.165, 0.138, 0.134), seed=12), G.timber_mat((0.185, 0.150, 0.142), seed=12)
    v = lambda o: tag(o, part="vista", texel=0.35)
    y = 3.16
    for name, gy in (("pool", 1.55), ("patio", -2.0)):          # from the far end toward the painter, facing right
        v(G.fence_run((LEFT, y), (LEFT, gy + 0.65), 1.85, board)); y = gy - 0.65
        v(ghost(G.gate(1.18, 1.76, f"gate-{name}", (LEFT, gy, 0), 90, 1.4, wood)))
        way_out(name, (LEFT, gy, 0), (LEFT + 1.4, gy), f"gate-{name}")
        G.wall_lamp((LEFT + 0.03, gy + 1.0, 1.5), (1, 0), 4.0)
    v(G.fence_run((LEFT, y), (LEFT, NEAR), 1.85, board)); v(G.fence_run((LEFT, NEAR), (WALL, NEAR), 1.85, board))
    v(G.fence_run((-9.4, 3.16), (LEFT, 3.16), 1.85, board)); v(G.fence_run((-9.4, 9.65), (-9.4, 3.16), 1.85, board))
    G.wall_lamp((WALL - 0.02, -4.6, 1.9), (-1, 0), 6.0)
    # a raised bed along the near fence, a bench on the house wall
    stone = mat("bench-stone", (0.22, 0.20, 0.215), 0.8)
    v([box("near-bed", (5.4, 0.50, 0.36), (-0.6, NEAR + 0.30, 0), stone, 0.012, base=True), box("near-bed-soil", (5.3, 0.40, 0.02), (-0.6, NEAR + 0.30, 0.35), mat("garden-soil"), base=True)])
    dark, dim = (0.112, 0.125, 0.088), (0.36, 0.36, 0.24)
    for i in range(9):
        tag(move(P.bush(0.62 + 0.2 * (i % 2), 0.78, 90, 0.20, dark, dim, 360 + i, 9, 0.42, 0.40, 4), (-3.0 + i * 0.6, NEAR + 0.30, 0.35)), part="vista")
    v([G.timber("bench-seat", (0.42, 1.6, 0.05), (WALL - 0.30, -4.6, 0.42), wood, base=True), *[G.timber("bench-leg", (0.38, 0.06, 0.42), (WALL - 0.30, -4.6 + i * 0.68, 0), wood, base=True) for i in (-1, 1)]])
    for x, y, h in ((-6.6, -3.6, 3.2), (-6.8, 0.0, 3.5), (-3.2, NEAR - 1.4, 3.3), (0.6, NEAR - 1.5, 3.6), (3.8, NEAR - 1.4, 3.2), (-10.8, 6.2, 3.4)):
        tag(move(P.bush(h, 2.9, 180, 0.60, dark, dim, int(380 + x * 3), 11, 0.36, 0.44, 5), (x, y, 0)), part="vista")
    soil = mat("garden-soil", (0.12, 0.10, 0.095), 1.0)
    G.ground("round-near", -45, 45, -45, NEAR, soil, -0.03, 6.0); G.ground("round-left", -45, LEFT, NEAR, 3.16, soil, -0.03, 6.0); G.ground("round-left2", -45, -9.0, 3.16, 9.7, soil, -0.03, 6.0)
    G.horizon((0.150, 0.138, 0.180), (0.21, 0.195, 0.235), 7, 46, 10, (-24, 62))
    usable("bbq", (0.82, 1.80, 0.96), (0.82, 1.05), "bbq-lid"); usable("cooler", (0.075, -0.715, 0.39), (-0.55, -0.75), "cooler-lid"); usable("candle", (1.085, -0.47, 0.80), (0.2, 0.1))
    for name, x, y, fy in (("chair-left", 0.70, -1.33, -2.1), ("chair-right", 1.49, -1.34, -2.1), ("far-chair-left", 1.08, 0.60, 1.2), ("far-chair-right", 1.98, 0.60, 1.2)):
        usable("sit", (x, y, 0.47), (x, fy), name=name)
    usable("sit", (WALL - 0.30, -4.6, 0.47), (WALL - 1.1, -4.6), name="bench"); usable("swim", (-2.0, 5.0, -0.1), (-1.6, 3.0), name="pool"); usable("tv", (6.97, 2.70, 1.96), (WALL - 0.7, 0.0))


def build():
    ambient((0.88, 0.91, 0.985), 1.0)
    paving(); table_set(); pergola(); house(); lounge_beyond(); pool_and_garden(); town(); around()
    G.barbecue(at=(0.355, 1.80, 0)); G.shade([(0.33, 1.72), (1.32, 1.72), (1.32, 2.45), (0.33, 2.45)], 0.6, 0.06)
    near = [EYE.wall(px, py, x=4.25) for px, py in ((1203, 13), (1114, 54), (1052, 83), (994, 99), (942, 105), (878, 106))]
    end = [EYE.wall(px, py, y=3.40) for px, py in ((828, 109), (763, 105), (703, 99), (628, 88))]
    more = [(4.25, -0.75, 3.36), (4.2, -1.7, 3.30), (4.0, -2.6, 3.38)]
    G.festoon(more[::-1] + near, 7.0, spare=((3.9, -3.3, 3.5), None), shy=(-0.45, 0, -0.15))
    G.festoon([near[-1]] + end, 6.0, spare=(None, (1.55, 3.3, 3.20)), shy=(0, -0.3, -0.1))
    q = np.random.default_rng(5)
    for x, y, wide, tall, n, k in ((560, 640, 26, 22, 12, .7), (610, 700, 34, 12, 14, .8), (650, 650, 26, 24, 12, .6), (1165, 640, 18, 26, 10, .7), (1180, 695, 22, 14, 10, .8), (430, 530, 14, 12, 6, .5), (750, 690, 40, 14, 8, .4), (940, 690, 50, 14, 8, .4)):      # the lamps' warmth in the wet, in splinters
        for _ in range(n):
            G.glint(EYE, x + q.normal(0, wide), y + q.normal(0, tall), 0.05 + 0.22 * q.random(), 0.04 + 0.12 * q.random(), strength=round(k * (0.35 + 0.8 * q.random()), 1), color=(1.0, 0.76, 0.60))
    for x, y, l, w in ((345, 592, 1.5, 0.9), (285, 640, 1.3, 0.8), (420, 636, 0.9, 0.5)):       # the pale evening in the puddles
        G.glint(EYE, x, y, l, w, strength=0.22, color=(0.64, 0.58, 0.80))
    area("sky-light", (-2.5, 5.0, 6.0), (0, 0, 0), (0.62, 0.58, 0.82), 90, (7, 5))
    spot("bbq-key", (2.6, -0.6, 3.3), (0.8, 1.8, 0.8), (1.0, 0.86, 0.70), 230, 60, 0.8, 0.12)
    someone("barbecue", (0.36, 1.20, 0), (0.75, 2.2), "cook", ("barbecue", "cooking", "bbq", "grill", "grilling"))
    someone("table", (0.80, 0.55, 0.47), (0.8, -1.2), "sit", ("table", "eating", "dinner", "lunch", "sitting", "drink"))
    someone("by-the-pool", (-1.55, 2.5, 0), (-0.6, -2.0), "stand", ("pool", "standing", "rain", "watching", "drink"))
    someone("near-table", (-1.15, 1.05, 0), (0.6, -2.0), "talk", ("talking", "chatting", "laughing"))
    G.people_lamps(((0.2, 0.0, 2.9), 60, G.BULB), ((3.6, 0.2, 2.7), 45, G.BULB), ((-1.6, -1.0, 2.6), 40, G.INDOORS), ((1.1, -0.45, 1.0), 4, G.BULB))
    hero(**VIEW)
    return {"key": {"power": 2.6}, "fill": {"sky": "#b9adb4", "ground": "#5a4c4a", "power": 1.4}, "rain": RAIN, "waterLevel": 0.0, "limits": {"yaw": 0.55, "left": 0.42, "up": 0.30, "down": 0.10}, "probe": [0.6, 1.2, 0.4], "look": {"focus": [10.5, 17.0, 1.5], "contrast": 1.04, "brush": 0.10}}
