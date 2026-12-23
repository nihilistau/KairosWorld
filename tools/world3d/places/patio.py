"""Patio: the cushioned timber lounge under string lights, the kitchen glowing through the doors, rain on the pool."""

import math

import numpy as np

from kw3d import garden as G
from kw3d import plants as P
from kw3d import tex
from kw3d.cloth import pillow
from kw3d.core import *
from kw3d.core import glow as glow_at
from kw3d.props import *

W, D = 6.0, 8.5
WALL = -3.0          # the house wall, with the sliding doors
HEAD = 3.00          # top of the doors
VIEW = dict(at=(1.15, -3.45, 1.35), look=(-1.127, 0.431, 1.35), fov=48.4, shift=(0, -0.0305))
EYE = G.Eye(**VIEW)


def scatter(name, w, d, at, rot, m, seed, puff=1.0):
    """A throw cushion leaning against something."""
    return G.tilt(pillow(name, w, d, puff, m, seed, res=16), at, rot)


EDGES = (0.28, 0.255, 0.26)      # light along the furniture's edges


def lounge():
    wood = G.timber_mat((0.135, 0.11, 0.108))
    f = G.cushion_mat((0.51, 0.452, 0.418), creases=0.75)
    dim = G.cushion_mat((0.42, 0.365, 0.345), 53, creases=0.75)
    shade = G.cushion_mat((0.302, 0.272, 0.272), 52, creases=0.9)
    dark = mat("scatter-dark", (1, 1, 1), 0.95, image=G.creased((0.145, 0.137, 0.148), 61, 0.9))
    mid = mat("scatter-mid", (1, 1, 1), 0.95, image=G.creased((0.29, 0.25, 0.242), 62, 0.8))
    # sofa along the glass, facing the table
    move(G.armchair(2.80, 0.84, 0.46, 0.62, 0.94, 3, wood, f, 1, pads=2, shares=(0.36, 0.25, 0.39), edges=EDGES), (-2.50, 0.21, 0), 90)
    lean = 62
    scatter("sc1", 0.44, 0.42, (-2.42, -0.78, 0.70), (lean, 0, 78), dark, 11)
    scatter("sc2", 0.50, 0.46, (-2.30, -0.50, 0.71), (lean, 22, 70), f, 12)
    scatter("sc3", 0.40, 0.40, (-2.33, -0.17, 0.68), (lean, -6, 84), dark, 13)
    scatter("sc4", 0.64, 0.46, (-2.30, 0.92, 0.70), (66, 3, 96), mid, 14, 0.7)
    scatter("sc5", 0.40, 0.40, (-2.56, 1.38, 0.78), (72, 0, 112), dark, 15)
    # near chair, its slatted back to us; far chair looking back
    move(G.armchair(1.12, 0.84, 0.44, 0.60, 0.88, 1, wood, shade, 2, slat=0.070, edges=EDGES), (-1.10, -1.66, 0), 173)
    scatter("sc6", 0.50, 0.48, (-0.86, -1.60, 0.63), (68, -14, 168), dark, 16, 0.62)
    move(G.armchair(0.96, 0.80, 0.48, 0.65, 0.98, 1, wood, dim, 3, edges=EDGES), (-0.61, 1.83, 0), 0)
    scatter("sc7", 0.46, 0.36, (-0.55, 1.77, 0.67), (62, 3, -6), mid, 17)
    # low table and what stands on it
    move(G.slat_table(0.96, 1.50, 0.36, wood, 7, sheen=G.table_top(), edges=EDGES), (-0.68, 0.13, 0))
    area("seat-light", (-2.90, 0.45, 2.3), (-2.15, 0.45, 0.45), (1.0, 0.82, 0.70), 50, (2.2, 0.3))
    spot("chair-light", (-1.9, -2.3, 2.5), (-1.15, -1.85, 0.85), (1.0, 0.80, 0.64), 100, 40, 0.8, 0.12)


def table_things():
    t = 0.363
    move(book("", 0.44, 0.31, 0.036, 21, (0.42, 0.38, 0.35)), (-0.68, 0.05, t), 62)
    move(book("", 0.40, 0.28, 0.032, 22, (0.20, 0.175, 0.17)), (-0.68, 0.06, t + 0.037), 58)
    g = mat("bowl-glass", (0.8, 0.82, 0.88), 0.06, alpha=0.16, fx="glass", double=True, rim=0.85)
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
    r = 0.168
    prof = [(0, r * 1.90), (r * .30, r * 1.90), (r * .345, r * 1.84), (r * .36, r * 1.22), (r * .50, r * 1.12), (r * .66, r * .92), (r * .84, r * .50), (r, 0)]
    sh = lathe("lamp-shade", prof, (0, 0, 0), mat("lamp-black", (0.055, 0.052, 0.058), 0.35, 0.3), 48)
    ins = lathe("lamp-shade-in", [(r * .985, .003), (r * .82, r * .51), (r * .64, r * .90), (r * .5, r * 1.02), (0, r * 1.04)], (0, 0, 0),
                mat("patio-shade-in", (0.95, 0.80, 0.62), 0.8, emit=(0.98, 0.80, 0.68), emit_strength=0.72, double=True), 48, inside=True)
    bulb = lathe("lamp-bulb", [(0, r * .10), (r * .26, r * .18), (r * .32, r * .40), (r * .18, r * .66), (0, r * .70)], (0, 0, 0), glow(), 20)
    tag([ins, bulb], light="none", nolight=1); ins.visible_shadow = bulb.visible_shadow = False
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
    slab = mat("k-slab", (1, 1, 1), 0.4, image=tex.stone((0.175, 0.165, 0.168), seed=17, veins=0.2))
    x0, x1, y0, y1, H = -6.55, WALL - 0.12, -5.2, 1.50, 3.10
    q = lambda n, a, b, c, d, m: v(mesh_obj(n, [a, b, c, d], [(0, 1, 2, 3)], m))
    q("k-floor", (x0, y0, 0), (x1, y0, 0), (x1, 2.6, 0), (x0, 2.6, 0), mat("k-floor", (0.20, 0.16, 0.14), 0.6))
    q("k-ceiling", (x0, 2.6, H), (x1, 2.6, H), (x1, y0, H), (x0, y0, H), ceil)
    q("k-far", (x0, y0, 0), (x0, y1, 0), (x0, y1, H), (x0, y0, H), wall)
    q("k-end", (x0, y1, 0), (-3.95, y1, 0), (-3.95, y1, H), (x0, y1, H), wall)
    q("k-return", (x1, 2.6, 0), (x1, 2.0, 0), (x1, 2.0, H), (x1, 2.6, H), wall)
    q("k-recess", (-4.6, 2.6, 0), (x1, 2.6, 0), (x1, 2.6, H), (-4.6, 2.6, H), mat("k-recess", (0.14, 0.14, 0.18), 0.9))
    v(box("k-bulkhead", (1.05, y1 - y0 + 0.4, 0.16), (x0 + 0.52, (y0 + y1) / 2 + 0.2, H - 0.08), ceil))
    v(box("k-bulkhead2", (2.9, 0.42, 0.16), (-5.15, y1 - 0.20, H - 0.08), ceil))
    # cabinets, splashback and bench on the end wall
    for i in range(4):
        w = 0.60
        v(box("k-upper", (w - 0.008, 0.36, 0.80), (-6.42 + (i + 0.5) * w + 0.02, y1 - 0.18, 2.10), cab, 0.004, base=True))
    v(box("k-splash", (2.42, 0.02, 1.0), (-5.20, y1 - 0.012, 1.08), slab, base=True))
    s = v(box("k-strip", (2.3, 0.02, 0.014), (-5.20, y1 - 0.20, 2.085), mat("k-strip", (1, 1, 1), 0.5, emit=(1.0, 0.80, 0.68), emit_strength=0.9)))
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
    top = mat("k-table", (1, 1, 1), 0.5, image=tex.wood((0.36, 0.28, 0.25), 0.5, 14, 512, 8))
    v(box("k-table", (1.05, 3.0, 0.05), (-4.35, -0.45, 0.86), top, 0.006, base=True))
    for sy in (-1.5, 0.8):
        v(box("k-table-leg", (0.7, 0.08, 0.86), (-4.35, sy, 0), cab, base=True))
    ch = mat("k-chair", (0.21, 0.175, 0.17), 0.8)
    for y in (-0.95, 0.55):
        for x, r in ((-3.62, 90), (-5.1, -90)):
            c = [box("k-seat", (0.44, 0.44, 0.06), (0, 0, 0.46), ch, 0.025, 3, base=True), box("k-back", (0.48, 0.06, 0.40), (0, 0.21, 0.52), ch, 0.028, 4, base=True)]
            c += [tube("k-leg", [(sx * .19, sy * .19, 0), (sx * .16, sy * .16, .47)], .012, ch, smooth_path=False) for sx in (-1, 1) for sy in (-1, 1)]
            v(*move(c, (x, y, 0), r))
    v(*move(P.bushy_pot(0.24, seed=42, width=0.46, leaf=(0.06, 0.036), stems=9, pot_r=0.08, pot_h=0.13, pot_style="round", pot_color=(0.45, 0.42, 0.40)), (-4.45, -0.42, 0.91)))
    white = mat("k-petals", (0.86, 0.78, 0.72), 0.8); rr = np.random.default_rng(3)
    v(*[lathe("k-flower", [(0, -.016), (.022, -.004), (.024, .008), (0, .012)], (-4.45 + rr.normal(0, .10), -0.42 + rr.normal(0, .10), 1.12 + .13 * rr.random()), white, 8) for _ in range(14)])
    for y in (-0.10, 0.62):
        v(box("k-stripe", (0.02, 0.16, H), (x0 + 0.02, y, 0), mat("k-stripe", (0.24, 0.215, 0.21), 0.9), base=True))
    p = [lathe("k-pendant", [(0, .28), (.05, .27), (.11, .20), (.15, .06), (.155, 0)], (x0 + 0.42, -0.28, 2.34), black_metal(), 28), tube("k-cord", [(x0 + 0.42, -0.28, 2.6), (x0 + 0.42, -0.28, H)], .006, black_metal(), smooth_path=False),
         box("k-oven", (0.3, 0.46, 0.52), (x0 + 0.16, -0.32, 1.80), black_metal(), 0.01, base=True)]
    v(*p)
    # curtains just inside the glass
    cur = mat("k-curtain", (1, 1, 1), 0.95, emit=(0.80, 0.66, 0.62), emit_strength=0.05, image=tex.linen((0.37, 0.335, 0.335), 23, amount=0.10), double=True)
    v(*move([curtain(0.70, 2.9, cur, folds=6, depth=0.045, seed=4)], (WALL - 0.28, 1.40, 0.02), 90))
    v(*move([curtain(0.75, 2.9, cur, folds=6, depth=0.045, seed=5)], (WALL - 0.22, -2.45, 0.02), 90))
    for px, py in ((183, 50), (64, 90), (221, 124), (121, 150), (365, 121)):          # where the painting has them
        h = H - 0.17 if px == 121 else H
        c = EYE.floor(px, py, h)
        v(G.downlight(c, 30, 0.036)); glow_at((c[0], c[1], h - 0.03), 0.34, "#ffc09a", 0.25)
    area("k-fill", (-4.8, -0.8, 2.9), (-4.9, -0.4, 0), (1.0, 0.87, 0.79), 60, (2.6, 3.5))
    area("k-up", (-4.8, -0.8, 0.95), (-4.8, -0.8, 3), (1.0, 0.87, 0.79), 95, (2.6, 3.5))


def house():
    """The wall the doors stand in, its header, the corner pier."""
    render = mat("render", (1, 1, 1), 0.95, image=tex.plaster((0.242, 0.226, 0.252), 5, 0.14))
    y0, y1 = -2.55, 2.10
    top = 4.5
    v, f = [], []
    for a, b, p, q in ((y1, 2.92, 0, top), (y0, y1, HEAD, top), (-D / 2, y0, 0, top)):
        n = len(v); v += [(WALL, b, p), (WALL, a, p), (WALL, a, q), (WALL, b, q)]; f.append((n + 1, n, n + 3, n + 2))
    tag(ghost(mesh_obj("house-wall", v, f, render)), part="vista")
    frame = G.frame_mat()
    w = y1 - y0
    d = window(w, HEAD, frame=0.075, depth=0.15, mull=0.085, material=G.frame_mat(), glass=G.window_glass(0.07), split=[(-0.39 - y0) / w, (0.73 - y0) / w])
    G.black_window(move(d, (WALL - 0.05, (y0 + y1) / 2, 0), 90))
    d += [box("sill", (0.10, w, 0.05), (WALL + 0.02, (y0 + y1) / 2, 0), frame, 0.004, base=True), box("head", (0.10, w + 0.2, 0.05), (WALL + 0.03, (y0 + y1) / 2, HEAD), frame, 0.006, base=True),
          box("jamb", (0.10, 0.12, HEAD), (WALL + 0.03, y1 + 0.05, 0), frame, 0.006, base=True)]
    edges = [y0 + 0.075, -0.39 - 0.0425, -0.39 + 0.0425, 0.73 - 0.0425, 0.73 + 0.0425, y1 - 0.075]                # the light along every profile
    pane = lambda a, b, x, z0, z1: [(x, a, z0), (x, a, z1), (x, b, z1), (x, b, z0)]
    d.append(G.edge_line([pane(a, b, WALL + 0.028, 0.08, HEAD - 0.077) for a, b in zip(edges[::2], edges[1::2])] + [pane(y0 - 0.05, y1 + 0.108, WALL + 0.083, 0.0, HEAD + 0.052)], 0.0035, (0.175, 0.155, 0.16)))
    pier = G.timber("pier", (0.24, 0.52, top - 0.1), (WALL - 0.06, 3.20, 0), mat("pier", (0.215, 0.205, 0.245), 0.8), 0.01, base=True)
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
    return tag(move(P.tall_palm(z, seed=seed, green=(0.250, 0.285, 0.295), lit=(0.40, 0.44, 0.44), bark=(0.27, 0.265, 0.29), ratio=0.034, **k), (x, y, 0)), part="vista")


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
    palm(690, 160, 12.5, 91, frond=2.3, fronds=32, leaflets=58, width=1.15)
    palm(1118, 118, 14.5, 92, frond=3.3, fronds=34, leaflets=58, width=1.45)
    palm(1262, 78, 13.5, 93, frond=3.0, fronds=30, leaflets=58, width=1.35)
    neighbours()
    G.sky(G.dusk(1, (0.275, 0.280, 0.350), (0.335, 0.335, 0.425), (0.420, 0.418, 0.515), (0.445, 0.435, 0.535), 0.30, 0.5), -12)


def neighbours():
    """The two-storey house over the hedge, a timber shed, blocks, trees and lights further off."""
    E = EYE
    side, front, roof, dim = G.flat("n-side", (0.135, 0.13, 0.16)), G.flat("n-front", (0.175, 0.17, 0.21)), G.flat("n-roof", (0.09, 0.09, 0.115)), G.flat("n-dim", (0.24, 0.225, 0.27))
    warm, pale = G.flat("n-warm", (0.66, 0.48, 0.36)), G.flat("n-pale", (0.56, 0.46, 0.43))
    d = 30
    far = [E.shape("n-side", [(690, 330), (803, 330), (803, 222), (690, 190)], [24, d, d, 24], side), E.shape("n-front", [(803, 330), (886, 330), (886, 243), (803, 224)], [d, 40, 40, d], front),
           E.shape("n-eave", [(690, 176), (786, 200), (886, 236), (886, 247), (803, 228), (690, 196)], [23, 28, 39, 39, 29, 23], roof),
           E.shape("n-win1", [(806, 241), (850, 249), (850, 239), (806, 230)], 28.5, pale), E.shape("n-win2", [(804, 300), (812, 300), (812, 283), (804, 283)], 28.5, warm),
           E.shape("n-win3", [(766, 257), (777, 259), (777, 248), (766, 246)], 23.5, warm), E.shape("n-win4", [(808, 292), (850, 292), (850, 262), (808, 256)], 28.6, dim),
           E.shape("far-block", [(886, 335), (1010, 335), (1010, 262), (960, 262), (960, 256), (886, 256)], 60, G.flat("far-block", (0.165, 0.16, 0.205))),
           E.shape("far-ground", [(690, 420), (2000, 420), (2000, 286), (886, 286), (690, 322)], 62, G.flat("far-ground", (0.105, 0.108, 0.128)))]
    G.unlit(far)
    for x, y, r, c in ((921, 268, 1.5, (0.95, 0.80, 0.66)), (931, 268, 1.5, (0.95, 0.80, 0.66)), (904, 290, 1.5, (0.7, 0.55, 0.45)), (950, 298, 2.0, (1.0, 0.72, 0.46)), (1011, 220, 2.6, (0.80, 0.88, 1.0)), (1006, 272, 1.5, (1.0, 0.84, 0.68)), (1016, 273, 1.8, (1.0, 0.84, 0.68)),
                       (1040, 268, 1.4, (0.9, 0.66, 0.5)), (1100, 277, 1.6, (1.0, 0.72, 0.5)), (974, 270, 1.2, (0.9, 0.7, 0.55)), (808, 292, 1.5, (1.0, 0.74, 0.5))):
        G.far_light(E, x, y, 38, c, r, 15 + 5 * r, 0.42)
    r1 = (870, 100, 2010, 350)
    E.hang("far-trees", P.foliage(r1, ((1085, 238, 42, 44), (1058, 262, 40, 34), (1112, 215, 28, 26), (1128, 262, 42, 42), (1040, 285, 40, 26), (968, 264, 15, 15), (985, 280, 30, 20), (940, 302, 60, 16), (1200, 225, 50, 90), (1275, 215, 60, 105), (1370, 230, 90, 80), (1500, 210, 100, 100), (1650, 240, 110, 80), (1790, 255, 100, 66), (1900, 290, 80, 36)),
                                  (0.142, 0.148, 0.178), (0.205, 0.212, 0.245), 6, 2.2, 171, 0.8, 1.0, (((1086, 345, 5), (1088, 270, 3)), ((968, 340, 3), (968, 270, 2))), ((0.19, 0.19, 0.24), 0.4), gaps=0.08), r1, 45)
    r3 = (600, 90, 800, 340)
    E.hang("trees-house", P.foliage(r3, ((655, 235, 34, 60), (680, 285, 50, 45), (640, 290, 40, 45)), (0.125, 0.130, 0.155), (0.19, 0.20, 0.215), 7, 2.0, 173, 0.8, 0.9, gaps=0.08), r3, 27)
    r2 = (785, 240, 2010, 405)
    j = np.random.default_rng(12)
    hedge = tuple((float(x), 344 + 8 * j.random(), 42.0, 46 + 26 * j.random()) for x in range(818, 1990, 38))
    E.hang("hedge", P.foliage(r2, hedge, (0.074, 0.081, 0.084), (0.150, 0.160, 0.135), 6.5, 1.9, 172, 0.8, 0.7, gaps=0.08), r2, 17)
    v = lambda *o: tag(list(o), part="vista")
    shed = [box("shed", (1.25, 1.4, 1.75), (0, 0, 0), G.timber_mat((0.125, 0.11, 0.115), seed=7), base=True)]
    for i in range(13):
        shed.append(box("shed-gap", (1.29, 0.02, 0.012), (0, -0.70, 0.12 + i * 0.13), mat("shed-gap", (0.04, 0.035, 0.035), 1)))
    shed.append(G.lit_pane("shed-window", [(-0.05, -0.73, 0.95), (0.12, -0.73, 0.95), (0.12, -0.73, 1.25), (-0.05, -0.73, 1.25)], (0.95, 0.60, 0.34)))
    v(*move(shed, (-4.75, 12.0, 0), -8))
    point("shed-light", (-4.75, 11.0, 1.1), (1.0, 0.68, 0.42), 3)


def build():
    ambient((0.645, 0.645, 0.725), 1.0)
    G.deck(-W / 2, W / 2, -D / 2, D / 2, G.deck_mat(color=(0.158, 0.102, 0.093), grain=1.1, glints=0.7, wet=1.50, wetblur=1.0, ripple=0.8, cover=0.56, edge=0.10, damp=0.22, slant=0.06, gap=12, worn=1.2), "y")
    house()
    kitchen_beyond()
    roof()
    lounge()
    table_things()
    lamp()
    beyond()
    move(P.cane_palm(1.22, 0.92, 30, 4, green=(0.185, 0.215, 0.130), pot_r=0.275, pot_h=0.60, leaflets=34, long=0.44, wide=0.026, sag=0.75), (1.50, 1.66, 0))
    move(P.cane_palm(1.68, 1.12, 32, 5, green=(0.180, 0.210, 0.130), pot_r=0.36, pot_h=0.62, leaflets=34, long=0.50, wide=0.030, sag=0.75), (-2.60, 2.78, 0), 40)
    move(P.cane_palm(1.20, 0.80, 18, 6, green=(0.180, 0.210, 0.130), pot_r=0.30, pot_h=0.62, leaflets=30, long=0.46, wide=0.032, sag=0.75), (-2.25, 3.85, 0), 100)
    move(P.cane_palm(1.02, 0.44, 26, 7, green=(0.185, 0.210, 0.132), pot_r=0.27, pot_h=0.55, leaflets=30, long=0.34, wide=0.022, sag=1.0), (-2.56, -2.06, 0), 65)
    # string lights: along the house, then across the front, each bulb where the painting has it
    up = lambda p: (p[0], p[1], p[2] + 0.045)
    a = [up(EYE.wall(px, py, x=-2.86)) for px, py in ((400, 8), (451, 30), (499, 50), (548, 67), (597, 82))]
    b = [up(EYE.wall(px, py, y=3.98)) for px, py in ((641, 90), (695, 96), (750, 99), (811, 99), (868, 98), (930, 91), (991, 81), (1055, 68), (1119, 48), (1197, 16))]
    G.festoon([(-2.86, -1.1, 3.50), (-2.86, -0.35, 3.44)] + a, 5.0, spare=((-2.86, -1.9, 3.62), (-2.90, 3.92, 3.90)), shy=(0.55, 0, -0.35))
    G.festoon(b, 6.0, spare=((-2.90, 3.92, 3.90), (1.90, 3.6, 3.9)))
    for x, y, l, w, k in ((973, 645, 0.42, 0.11, 1.0), (1120, 670, 0.26, 0.07, 0.9), (828, 708, 0.35, 0.08, 0.6), (925, 548, 0.5, 0.05, 0.35), (1000, 452, 0.5, 0.10, 0.9), (1045, 432, 1.1, 0.12, 1.2), (1088, 430, 0.7, 0.08, 0.8), (962, 440, 0.4, 0.06, 0.6)):
        G.glint(EYE, x, y, l, w, strength=k)
    point("palm-light", (0.75, 2.4, 2.0), G.INDOORS, 16, 0.3); point("palm-light2", (-1.7, 2.7, 2.2), G.INDOORS, 10, 0.3)
    area("sky-light", (0.5, 9.5, 5.0), (-0.3, 0, 0.3), (0.62, 0.58, 0.82), 90, (7, 4))
    someone("sofa", (-2.35, 0.45, 0.46), (0.5, 0.45), "sit", ("sofa", "sitting", "relaxing", "coffee", "talking", "rain"))
    someone("chair", (-0.61, 1.72, 0.48), (-0.8, -1.5), "sit", ("chair", "reading", "drink", "sitting"))
    someone("deck", (0.30, 3.05, 0), (0.9, 8), "stand", ("rain", "looking", "pool", "watching", "standing"))
    someone("table", (0.45, 0.35, 0), (-1.5, 0.3), "talk", ("talking", "chatting", "waiting"))
    G.people_lamps(((-1.2, 0.6, 3.0), 55, G.BULB), ((0.4, 3.4, 3.1), 45, G.BULB), ((1.0, -1.6, 2.4), 30, G.INDOORS), ((-1.0, -0.2, 1.75), 16, G.INDOORS))
    hero(**VIEW)
    return {"key": {"power": 2.4}, "fill": {"sky": "#b9adb4", "ground": "#5a4c4a", "power": 1.5}, "rain": {"size": [16, 7, 11], "at": [1, 0, -10], "count": 1700, "opacity": 0.15, "thick": 0.6, "length": 0.30, "clear": 1.2}, "waterLevel": 0.0, "probe": [0, 1.3, 0.5], "look": {"focus": [16.0, 50.0, 0.9], "contrast": 1.05, "brush": 0.10}}
