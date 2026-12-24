"""The pool at night: turquoise water, loungers and a lantern, the uplit bed by the fence, a lit bedroom behind glass.

The painting shows a longer deck than the plan's 7 by 10 metres. The painter's proportions are kept, so the deck
runs on past the left edge (the loungers' side) and a little past the back; nothing stands there in the house plan."""

import math

import numpy as np
from PIL import Image

from kw3d import garden as G
from kw3d import plants as P
from kw3d import tex
from kw3d.cloth import pillow
from kw3d.core import *
from kw3d.core import glow as halo
from kw3d.props import *

W, D = 7.0, 10.0
GLASS = 3.5                              # the house's glass wall
X0, X1, Y0, Y1 = -3.72, 0.56, -4.33, 3.62   # water
BACK, NEAR = 6.10, -8.30                 # fence behind the pool, fence behind the painter
RAIN = [{"size": [16, 7, 16], "at": [-1, 0, 0], "count": 1300, "opacity": 0.13, "thick": 0.55, "length": 0.24, "clear": 1.6},      # streaks; drops caught by the light
        {"size": [16, 7, 14], "at": [-1, 0, 0], "count": 10500, "opacity": 0.31, "thick": 0.60, "length": 0.018, "slant": 0.0, "clear": 2.2}]
VIEW = dict(at=(-6.53, -6.90, 1.21), look=(-1.471, 0.544, 1.21), fov=31.77, shift=(0, -0.0820))
EYE = G.Eye(**VIEW)
LOOK = dict(calm=1, cream="#b9c4b4", base=0.42, mirror=0.62, warm=0.8, reach=0.055, net=0.7, shore=f"{X0},{X1},{-Y1},{-Y0}", lens="0.50,1.72;0.50,-1.70;-0.90,-3.58",
            lamp="-1.70,3.70,0.95,0.85;-2.0,2.7,1.1,0.35;0.5,-0.3,1.6,-0.30;-3.1,4.0,0.7,-0.12;-1.5,-1.4,1.6,0.08;0.6,1.0,0.8,-0.10")      # how the water is drawn (calmWater in fx.js)


def ground():
    m = G.deck_mat(color=(0.158, 0.092, 0.073), along="x", rough=0.6, grain=1.3, gap=22, worn=0.40, boards=0, wet=0.68, wetblur=0.8, ripple=0.6, cover=0.58, edge=0.20, damp=0.14, glints=0.25)
    c, L = 0.25, -5.55
    x0, x1, y0, y1 = X0 - c, X1 + c, Y0 - c, Y1 + c
    G.deck(-9.5, L, -5.0, 5.55, m, "x"); G.deck(L, x0, -5.0, 5.55, m, "x"); G.deck(x1, GLASS, y0, 5.55, m, "x")
    G.deck(x0, GLASS, -5.0, y0, m, "x"); G.deck(x0, x1, y1, 5.55, m, "x"); tag(G.deck(-9.5, GLASS + 0.2, NEAR, -5.0, m, "x"), texel=0.5)
    G.deck(-9.5, -3.6, 5.55, BACK, m, "x")
    seams = [(-9.5, x0, y1 - i * 0.14) for i in range(30)] + [(-9.5, GLASS, y1 + 0.07 + i * 0.14) for i in range(13)] + [(x1, GLASS, y1 - i * 0.14) for i in range(48)]
    G.edge_line([[(a, y, 0.001), (b, y, 0.001)] for a, b, y in seams], 0.0042, (0.046, 0.036, 0.036))        # far off, the texture's own seams would melt
    G.edge_line([[(a, y + 0.012, 0.001), (b, y + 0.012, 0.001)] for a, b, y in seams[30:]], 0.0022, (0.24, 0.165, 0.135))
    G.shade([(-9.4, 1.6), (-4.1, 1.6), (-4.1, 5.5), (-9.4, 5.5)], 0.34, 0.5)
    stone = mat("coping", (1, 1, 1), 0.6, image=tex.stone((0.160, 0.172, 0.212), (0.28, 0.288, 0.33), 15, 1024, 0.22), fx="wet", wet=0.62, wetblur=0.9, patch=1.0, cover=0.62, edge=0.22, damp=0.45, ripple=1.0)
    G.pool(X0, X1, Y0, Y1, c, G.water_mat("pool-water", "#27545d", "#64a4a5", 1.0, **LOOK), stone, -0.13, 1.4, 0.5, lip=0.004)
    e = 0.006
    ring = lambda a, b, c_, d: [(a, b, e), (c_, b, e), (c_, d, e), (a, d, e), (a, b, e)]
    G.edge_line([ring(X0, Y0, X1, Y1)], 0.0026, (0.33, 0.32, 0.35)); G.edge_line([ring(x0 - .004, y0 - .004, x1 + .004, y1 + .004)], 0.0045, (0.055, 0.050, 0.055))
    G.edge_line([ring(x0 + .006, y0 + .006, x1 - .006, y1 - .006), [(X0, Y0, e), (x0, y0, e)]], 0.0016, (0.27, 0.25, 0.275))
    # what the water throws back: bulbs in dotted columns, the lamps in the garden, the lit room
    for x, y0_, y1_, k in ((592, 462, 552, .8), (610, 400, 428, .8), (659, 396, 548, .8), (671, 398, 505, .8), (686, 394, 562, .9), (731, 488, 592, 1.5), (740, 425, 482, .5), (755, 430, 545, .4), (788, 425, 640, 1.0), (623, 520, 548, .6)):
        n = round((y1_ - y0_) / 11)
        for i in range(n):
            G.glint(EYE, x + 2.0 * math.sin(i * 2.3 + x), y0_ + (y1_ - y0_) * (i + 0.5) / n, 0.10, 0.030 + 0.012 * math.sin(i * 1.7 + x), strength=round(k * 2.6, 1), color=(1.0, 0.90, 0.80))
    for x, y, l, w, k in ((527, 404, 0.4, .15, .9), (526, 420, 0.35, .13, .9), (529, 436, 0.25, .10, .7), (380, 422, 0.8, .16, .9), (607, 408, .7, .10, .8), (517, 497, .3, .22, .9), (903, 452, 0.35, .13, .42), (899, 478, 0.22, .12, .40), (904, 502, 0.18, .10, .36), (900, 524, 0.14, .09, .30), (906, 545, 0.10, .07, .25), (1078, 495, .8, .08, .40), (1160, 580, 0.25, .20, .45)):
        G.glint(EYE, x, y, l, w, strength=round(k * 2.4, 1), color=(1.0, 0.86, 0.72))
    r = np.random.default_rng(8)                                             # warm splinters on the wet boards below the lamps and the room
    for x, y, n, k in ((574, 368, 5, 1.3), (520, 366, 5, 1.1), (612, 367, 4, 1.0), (262, 372, 5, .9), (870, 378, 7, 1.3), (1010, 388, 7, 1.3), (1130, 398, 7, 1.2), (930, 384, 4, .8), (1230, 420, 5, .9), (780, 372, 4, .7), (250, 410, 4, .8), (300, 398, 3, .7)):
        for _ in range(n):
            G.glint(EYE, x + r.normal(0, 9), y + r.normal(0, 5), 0.25 + 0.5 * r.random(), 0.03 + 0.05 * r.random(), strength=round(k * (0.7 + 0.8 * r.random()), 1), color=(1.0, 0.78, 0.60))


def fold(u, v):
    """The towel's folds: height -1..1 across (u) and along (v) it. Round ridges, narrow valleys, no two alike; a few run out half way."""
    k = u + 0.075 * np.sin(u * 9 + 1.3) + 0.105 * np.sin(v * 4.6 + u * 3.4) + 0.050 * np.sin(v * 9.5 + 2 + u * 7) + 0.020 * np.sin(v * 21 + u * 15)
    big = np.abs(np.sin(k * math.pi * 3.6 + 0.4)) ** 0.62
    small = np.abs(np.sin(k * math.pi * 8.3 + 1.1 + 0.8 * np.sin(v * 5))) ** 0.7
    w = 0.28 + 0.22 * np.sin(v * 6 + u * 8)
    return (big * (1 - w) + small * w) * 2 - 1.15


@tex.cached
def folded_cloth(color=(0.255, 0.245, 0.285), size=1024):
    """The towel's cloth with its folds drawn in as the painter does: light on the ridges, a dark line down every valley."""
    v, u = np.mgrid[0:size, 0:size] / size
    f = fold(u, 1 - v)
    s = np.gradient(f, axis=1) * size / 30
    valley = np.exp(-((f + 1.10) / 0.34) ** 2)
    weave = np.asarray(Image.open(tex.linen(color, 81, size, 0.10)).convert("RGB").resize((size, size)), float) / 255
    return weave * np.clip(0.98 + 0.22 * f - 0.22 * np.tanh(s) - 0.55 * valley, 0.15, 2)[..., None]


def towel(top):
    """The grey towel thrown over the near lounger, whose mattress top is at `top`: bunched there, then hanging in long folds down to
    the deck, where the hem spreads."""
    cloth = mat("towel", (1, 1, 1), 0.95, image=folded_cloth(), double=True)
    edge = -3.475                                                                        # the mattress's near edge
    path = [(-2.86, top + .010), (-3.02, top + .03), (-3.25, top + .03), (edge + .05, top + .014), (edge - .008, top - .012), (edge - .028, top - .07), (edge - .036, .17), (edge - .044, .080), (edge - .058, .034), (edge - .090, .014), (edge - .130, .012), (edge - .165, .010)]
    run = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(path, path[1:])])]); run /= run[-1]
    fall = run[4]

    def at(u, v):
        y, z = np.interp(v, run, [q[0] for q in path]), np.interp(v, run, [q[1] for q in path])
        down = min(1.0, max(0.0, (v - fall) / (1 - fall)))                                 # 0 on the mattress, 1 at the hem
        wide = np.interp(v, (0, fall * .25, fall * .6, fall, .72, .88, 1), (.24, .42, .42, .33, .32, .37, .42))
        mid = np.interp(v, (0, fall * .3, fall * .7, fall, .8, 1), (-5.14, -5.20, -5.14, -5.095, -5.085, -5.06))
        f = fold(u, v)
        if v <= fall:
            q = v / fall
            z += .017 * (1 + f) * (.5 + .5 * q) + .080 * math.exp(-((q - .42) / .26) ** 2) * (.55 + .45 * math.sin(u * 6 + q * 5)) * math.sin(math.pi * min(1, max(0, u * .9 + .05)))
            y += .035 * math.sin(u * 7 + 1) * (1 - q)
        else:
            z += .014 * (1 + f) * (1 - down) + max(0.0, (down - .62) / .38) * (.013 * (1 + f) + .020 * math.sin(u * 17 + v * 30) * math.sin(u * 7 + 2))
        out = min(1.0, down * 5) * (1 - max(0.0, (down - .82) / .18) * .5)
        y -= out * .024 * (1 + f) + (.040 * math.sin(u * 5.2 + .6) + .025 * math.sin(u * 11)) * max(0.0, down - .62) * 2.6
        return (mid + (u - .5) * wide + .012 * f * math.cos(u * 20), y, z)
    tag(smooth_angle(grid("pool-towel", 120, 70, at, cloth), 80), light="vertex")


def loungers():
    fabric, oak = G.cushion_mat((0.415, 0.372, 0.362), 71), G.timber_mat((0.235, 0.195, 0.165), seed=9)
    rim = (0.40, 0.355, 0.335)
    move(G.lounger(1.90, 0.70, 0.312, 43, 1.165, oak, fabric, seed=70, t=0.078, firm=True, edges=rim)[0], (-4.49, -3.125, 0))
    move(G.lounger(1.90, 0.70, 0.312, 38, 1.08, oak, fabric, seed=74, t=0.078, firm=True, edges=rim)[0], (-4.42, -1.355, 0))
    towel(0.314)
    G.tilt(pillow("pool-pillow", 0.46, 0.34, 0.9, mat("pool-pillow", (1, 1, 1), 0.95, image=tex.linen((0.150, 0.145, 0.185), 83)), 84, res=16), (-5.60, -1.47, 0.445), (0, 56, 0))
    # near table with the notebook, far table with the lantern and a bowl
    move(G.side_table(0.140, 0.50, leg=0.0090, turn=-1.86, feet=(3, 30, 150, 177), edges=(0.46, 0.37, 0.32)), (-5.665, -3.99, 0))
    move(book("", 0.165, 0.120, 0.020, 86, (0.085, 0.082, 0.090)) + [G.edge_line([[(cx + r * math.cos(a), cy + r * .8 * math.sin(a), .0212) for a in np.linspace(0, 6.283, 21)] for cx, cy, r in ((-.02, .012, .032), (-.028, .015, .015), (-.006, .012, .013), (.052, -.012, .014))]
                                                                                 + [[(-.082, -.0605, .019), (.082, -.0605, .019), (.082, .0605, .019)]], 0.0008, (0.40, 0.37, 0.37))], (-5.69, -3.965, 0.50), -24)
    move(G.side_table(0.175, 0.42, top=(0.20, 0.155, 0.13), leg=0.010, edges=(0.62, 0.47, 0.38)), (-5.51, -2.62, 0), 40)
    move(G.lantern(0.057, 0.128, 1.6), (-5.572, -2.60, 0.42)); halo((-5.572, -2.60, 0.49), 0.30, "#ffb27c", 0.60); halo((-5.572, -2.60, 0.475), 0.13, "#ffd2a4", 0.75)
    G.edge_line([[(-5.572 + 0.806 * r_ * a, -2.60 - 0.592 * r_ * a, 0.42 + z_) for r_, z_ in ((.031, .002), (.048, .020), (.057, .051), (.049, .084), (.030, .113), (.018, .127))] for a in (-1, 1)], 0.0011, (0.85, 0.62, 0.44))
    lathe("dish", [(0, 0), (.022, 0), (.034, .014), (.033, .026), (.029, .026), (.028, .014), (0, .008)], (-5.44, -2.66, 0.42), mat("dish", (0.10, 0.095, 0.10), 0.4), 20)
    smoke = mat("smoked", (0.62, 0.46, 0.38), 0.12, alpha=0.50, fx="glass", double=True, rim=0.55, rimtint="#9a7a68")
    st = lathe("smoked-stool", [(.20, 0), (.215, .02), (.225, .17), (.218, .33), (.21, .345), (.20, .345)], (-5.10, 0.70, 0), smoke, 36)
    lid = lathe("smoked-lid", [(0, .338), (.20, .338), (.205, .343), (0, .343)], (-5.10, 0.70, 0), mat("smoked-lid", (0.105, 0.085, 0.080), 0.4), 36)
    tag(st, light="none", fx="glass", nolight=1); st.visible_shadow = st.visible_diffuse = False
    lathe("smoked-foot", [(0, 0), (.19, 0), (.19, .02), (0, .02)], (-5.10, 0.70, 0), mat("smoked-lid"), 30)
    G.edge_line([[(-5.10 + .226 * math.cos(a), 0.70 + .226 * math.sin(a), z) for z in (.05, .17, .30)] for a in (-2.75, -2.35, -1.75, -1.15, -0.85)], 0.0035, (0.34, 0.225, 0.165))
    G.edge_line([[(-5.10 + .212 * math.cos(a), 0.70 + .212 * math.sin(a), .347) for a in np.linspace(0, 6.283, 41)]], 0.0026, (0.55, 0.42, 0.34))


def beds():
    """The planter by the fence, its shrubs, and the lamps hidden among them."""
    stone = mat("planter", (1, 1, 1), 0.85, image=tex.concrete((0.20, 0.195, 0.205), 33, 1024, 0.12))
    board = mat("fence-board", (1, 1, 1), 0.9, image=tex.linen((0.140, 0.120, 0.120), 12, amount=0.10))
    G.slat_fence(-9.5, 7.5, BACK, 1.88, material=board, posts=(-6.88, -3.52, -0.16, 1.46))
    for i, x in enumerate((-2.86, -1.35, 0.16, 1.67)):
        box("planter", (1.50, 0.07, 0.30), (x, 5.55, 0), stone, 0.006, base=True)
    box("planter-end", (0.07, 0.55, 0.30), (-3.60, 5.82, 0), stone, 0.006, base=True); box("planter-end", (0.07, 0.55, 0.30), (2.40, 5.82, 0), stone, 0.006, base=True)
    G.edge_line([[(-3.60, 5.515, 0.30), (2.42, 5.515, 0.30)]], 0.004, (0.27, 0.26, 0.28))
    G.deck(-3.6, 2.4, 5.57, 6.09, mat("soil", (1, 1, 1), 1.0, image=tex.carpet((0.11, 0.085, 0.07), 14, 256, 0.6)), z=0.25, name="bed")
    z = 0.24
    at = lambda px, y=5.84: EYE.wall(px, 330, y=y)[0]                                      # where a pixel's plant stands
    dark, lamplit, gold = (0.092, 0.110, 0.076), (0.440, 0.405, 0.235), (1.0, 0.92, 0.66)
    for i, (px, h, w, n, size, c) in enumerate(((205, .74, 1.0, 400, .17, dark), (248, 1.36, .80, 320, .16, dark), (285, 1.12, .70, 300, .16, dark), (318, .66, .8, 300, .16, dark), (490, 1.00, .9, 400, .17, dark), (535, .92, 1.0, 400, .17, dark), (575, .70, .9, 330, .16, dark), (640, .60, .8, 280, .15, dark),
                                                (452, .52, .6, 220, .14, dark), (350, .74, .7, 260, .16, (0.25, 0.225, 0.18)))):
        move(P.bush(h, w, n, size, c, (0.56, 0.52, 0.34), 201 + i, 9, 0.44, 0.44, 5, flare=0.35), (at(px), 5.94, z))
    lamps = ((262, 34), (380, 18), (525, 30), (612, 20), (455, 5))
    move(P.leafy_tree(1.22, 1.00, 420, .19, lamplit, gold, 201, 5, 0.12, 0.009, 7, 0.34, 0.50, bark=(0.62, 0.50, 0.40)), (at(262), 5.56, z))
    for i, (px, h, w, n) in enumerate(((262, .34, .74, 230), (525, .46, .84, 260), (612, .34, .60, 160), (380, .24, .46, 90))):       # a golden pool of leaves hides each lamp
        move(P.bush(h, w, n, .14, (0.44, 0.385, 0.265), (1.0, 0.92, 0.74), 281 + i, 9, 0.44, 0.44, 2, flare=0.1), (at(px, 5.70), 5.72, z))
    for i in range(11):                                                                  # the hedge behind them all, unbroken
        move(P.bush(0.50 + 0.10 * (i % 2), 0.80, 170, 0.12, dark, (0.42, 0.40, 0.28), 300 + i, 9, 0.42, 0.34, 3, flare=0.2), (-3.30 + i * 0.54, 5.98, z))
    for i in range(13):                                                                  # low and dark along the planter, but for its lamps
        if min(abs(at(px, 5.66) + 3.36 - i * 0.46) for px, _ in lamps) < 0.24:
            continue
        move(P.bush(0.36 + 0.08 * (i % 3), 0.66, 190, 0.11, dark, (0.42, 0.40, 0.24), 230 + i, 9, 0.44, 0.3, 4), (-3.36 + i * 0.46, 5.76, z))
    leaf = lambda c, e, k=0.6: mat(f"strap-{c}-{e}", (1, 1, 1), 0.7, image=P.strap_sheet(c, e, k), double=True)
    g, d = P.Greenery(260), P.Greenery(261)
    P.straps(g, at(380), 5.76, 0.55, 0.42, 60, 0.026, 0.5); P.straps(g, at(612), 5.76, 0.50, 0.42, 60, 0.026, 0.5)
    P.straps(d, at(420), 5.86, 0.92, 0.55, 80, 0.036, 0.7); P.straps(d, at(300), 5.74, 0.42, 0.4, 46, 0.024, 0.5); P.straps(d, at(470), 5.74, 0.42, 0.36, 46, 0.022, 0.5)
    move([g.mesh("bed-grass", leaf((0.31, 0.285, 0.19), (0.92, 0.84, 0.62))), d.mesh("bed-straps", leaf((0.105, 0.120, 0.085), (0.45, 0.45, 0.30)))], (0, 0, z))
    for px, w in lamps:
        x = at(px, 5.66)
        spot("bed-light", (x, 5.30, 0.42), (x, 5.84, 0.46), (1.0, 0.86, 0.64), w * 62, 74, 1.0, 0.05)
        point("bed-glow", (x, 5.66, 0.46), (1.0, 0.83, 0.60), w * 4.6, 0.03)
        lens = lathe("bed-lens", [(0, 0), (.018, 0), (.012, .012), (0, .015)], (x, 5.64, 0.30), mat("spike-lens", (1, 1, 1), 0.5, emit=(1.0, 0.86, 0.64), emit_strength=2.4), 10)
        tag(lens, light="none", nolight=1); lens.visible_diffuse = lens.visible_shadow = False
        halo((x, 5.60, 0.36), 0.60, "#ffc27a", 0.15 + w * 0.010)
    # wall-washers: a tall cone behind the left tree, a small one in the middle of the fence
    for px, z0, w, h, k in ((96, 0.12, 1.25, 1.75, 0.72), (457, 0.30, 0.80, 0.80, 0.75), (20, 0.10, 1.3, 1.6, 0.35), (262, 0.3, 1.8, 1.1, 0.24), (525, 0.3, 1.6, 1.0, 0.24), (690, 0.3, 1.2, 1.3, 0.34)):
        G.wash(at(px, BACK), BACK - 0.034, z0, w, h, strength=k, soft=True)
    # the airy tree by the pier, with pots under it
    twig = (0.78, 0.62, 0.48)
    move(P.leafy_tree(2.4, 1.6, 720, 0.21, lamplit, gold, 211, 7, 0.14, 0.010, 7, 0.34, 0.5, bark=twig), (at(664, 5.55), 5.55, 0.05))
    move(P.leafy_tree(3.7, 2.1, 1150, 0.22, (0.140, 0.152, 0.098), (0.42, 0.42, 0.28), 212, 6, 0.50, 0.008, 10, 0.40, 0.5, bark=(0.30, 0.26, 0.22)), (at(664, 6.0), 6.05, 0.05))
    spot("pier-tree-light", (at(655, 5.1), 5.1, 0.25), (at(664, 5.95), 5.95, 0.95), (1.0, 0.86, 0.68), 460, 74, 0.9, 0.05)
    for (x, y, z0), aim, w in (((at(650, 4.5), 4.5, 1.0), (at(664, 5.55), 5.55, 1.45), 210), ((-4.45, 4.0, 1.2), (-4.95, 5.55, 1.75), 260), ((at(262, 4.9), 4.9, 0.75), (at(262), 5.56, 0.95), 60)):      # their lamplight goes on up through the leaves
        spot("leaf-light", (x, y, z0), aim, (1.0, 0.86, 0.56), w, 62, 1.0, 0.1)
    x, y, _ = EYE.floor(744, 361)
    move(P.glazed_pot(0.27, 0.46), (x, y, 0))
    g = P.Greenery(262); P.straps(g, x, y, 0.64, 0.46, 54, 0.105, 0.62)
    move(g.mesh("pier-plant", leaf((0.125, 0.145, 0.095), (0.52, 0.52, 0.34))), (0, 0, 0.40))
    x, y, _ = EYE.floor(694, 356)
    move(P.glazed_pot(0.21, 0.34), (x, y, 0))
    # left: the big uplit tree, straps at its foot, small pots
    move(P.leafy_tree(3.0, 2.3, 520, 0.30, lamplit, gold, 214, 6, 0.10, 0.013, 6, 0.36, 0.52, bark=(0.60, 0.48, 0.38)), (-4.98, 5.55, 0))
    move(P.leafy_tree(4.7, 4.1, 1150, 0.32, (0.105, 0.118, 0.085), (0.34, 0.34, 0.25), 215, 6, 0.36, 0.011, 7, 0.36, 0.5, bark=(0.30, 0.26, 0.23)), (-4.95, 6.55, 0))
    spot("tree-light", (-4.75, 4.4, 0.45), (-4.95, 5.7, 1.25), (1.0, 0.86, 0.68), 420, 78, 0.8, 0.06)
    halo((-4.75, 5.1, 0.3), 0.7, "#ffc27a", 0.3)
    g = P.Greenery(263)
    for x, y, h in ((-4.95, 4.3, 0.95), (-5.25, 5.2, 0.8), (-4.45, 5.4, 0.45), (-5.6, 3.4, 0.7)):
        P.straps(g, x, y, h, h * 0.6, 50, 0.055, 0.6)
    g.mesh("tree-straps", leaf((0.125, 0.145, 0.095), (0.52, 0.52, 0.34)))
    for px, py, r in ((108, 381, 0.13), (140, 377, 0.12)):
        x, y, _ = EYE.floor(px, py)
        move(P.glazed_pot(r, 0.21), (x, y, 0))
        g = P.Greenery(270 + px); P.straps(g, x, y, 0.24, 0.24, 40, 0.026, 0.4)
        move(g.mesh("pot-straps", leaf((0.105, 0.120, 0.085), (0.45, 0.45, 0.30))), (0, 0, 0.18))
    # broad arching leaves close to the painter
    g = P.Greenery(264); r = g.r
    for x, y, n, big in ((-5.90, -3.62, 46, 1.0), (-5.99, -3.85, 40, .9), (-5.78, -3.90, 30, .8), (-6.12, -3.70, 34, 1.05)):
        k = (np.arange(n) + .5) / n
        g.leaves(np.stack([x + r.normal(0, .045, n), y + r.normal(0, .045, n), .02 + .12 * r.random(n)], 1), np.arange(n) * 2.39996 + r.normal(0, .3, n), 1.42 - .95 * k + r.normal(0, .12, n),
                 big * (.24 + .10 * r.random(n)), .058 + .020 * r.random(n), "oval", 7, 1.0 + 1.1 * k + r.normal(0, .15, n), .30, None, .3, .2, (x, y, -.1))
    g.mesh("near-plant", leaf((0.165, 0.190, 0.150), (0.44, 0.47, 0.38), 0.25))


def house():
    """The glass wall, its pier and soffit, and the dark storey above."""
    frame = G.frame_mat()
    y0, y1, h = -5.0, 3.80, 3.05
    w = y1 - y0
    d = window(w, h, frame=0.085, depth=0.14, mull=0.11, material=G.frame_mat(), glass=G.window_glass(0.08), split=[(y1 - 1.87) / w, (y1 - 0.20) / w, (y1 + 1.95) / w])
    G.black_window(move(d, (GLASS + 0.05, (y0 + y1) / 2, 0), -90))
    pier = mat("pier", (1, 1, 1), 0.85, image=tex.concrete((0.225, 0.205, 0.215), 35, 1024, 0.10))
    out = d + [box("pier", (0.42, 0.42, h + 0.1), (GLASS - 0.18, 4.02, 0), pier, 0.008, base=True), box("house-end", (4.5, 0.2, h + 0.1), (GLASS + 2.35, 4.12, 0), pier, base=True), box("head", (0.16, w, 0.12), (GLASS + 0.05, (y0 + y1) / 2, h - 0.01), frame, base=True)]
    tag(out, part="vista")
    soffit = mat("soffit", (0.50, 0.42, 0.40), 0.9)
    dark = mat("upper-wall", (1, 1, 1), 0.85, image=tex.plaster((0.165, 0.16, 0.20), 36, 0.12))
    x0, ye, z = 2.0, 4.42, 3.13
    up = [mesh_obj("soffit", [(x0, ye, z), (x0, -5.1, z), (GLASS + 0.2, -5.1, z), (GLASS + 0.2, 4.0, z)], [(0, 3, 2, 1)], soffit), box("fascia", (0.10, 9.5, 0.42), (x0 + 0.02, ye - 4.75, z - 0.01), dark, 0.006, base=True),
          box("upper", (0.10, 9.5, 2.6), (x0 + 0.10, ye - 4.75, z + 0.41), dark, base=True), box("upper-end", (2.2, 0.1, 3.0), (x0 + 1.1, ye - 0.05, z), dark, base=True)]
    up += move(window(1.9, 1.5, 2, frame=0.06, glass=False), (x0 + 0.04, 2.55, z + 0.52), -90)
    up.append(mesh_obj("upper-pane", [(x0 + 0.045, 3.5, z + .55), (x0 + 0.045, 1.6, z + .55), (x0 + 0.045, 1.6, z + 2), (x0 + 0.045, 3.5, z + 2)], [(0, 1, 2, 3)], mat("upper-pane", (0.28, 0.27, 0.32), 0.3)))
    tag(ghost(up), part="shell")
    for y in (2.28, 0.10, -2.1, -4.0):
        tag(G.downlight((2.85, y, z), 16), part="shell")


def bedroom():
    """What shows behind the glass: the lit bedroom, and a kitchenette further in."""
    v = lambda *o: tag(list(o), part="vista")
    wall = mat("b-wall", (1, 1, 1), 0.95, image=tex.plaster((0.285, 0.272, 0.278), 37, 0.06))
    lightw = mat("b-wall2", (0.60, 0.52, 0.475), 0.95)
    H = 3.0
    q = lambda n, a, b, c, d, m: v(mesh_obj(n, [a, b, c, d], [(0, 1, 2, 3)], m))
    q("b-floor", (GLASS, -5, 0.0), (11, -5, 0.0), (11, 6, 0.0), (GLASS, 6, 0.0), mat("b-floor", (1, 1, 1), 0.5, image=tex.planks((0.30, 0.235, 0.205), 8)))
    top = mat("b-ceiling", (0.52, 0.470, 0.455), 0.95)
    q("b-ceiling", (GLASS, 4.0, H), (7.88, 4.0, H), (7.88, -5, H), (GLASS, -5, H), top); q("b-ceiling", (7.88, 6, H), (11, 6, H), (11, -5, H), (7.88, -5, H), top)
    q("b-back", (GLASS, 4.0, 0), (7.88, 4.0, 0), (7.88, 4.0, H), (GLASS, 4.0, H), wall)
    q("b-back2", (7.88, 5.6, 0), (11, 5.6, 0), (11, 5.6, H), (7.88, 5.6, H), lightw)
    q("b-far", (10, 5.6, 0), (10, -5, 0), (10, -5, H), (10, 5.6, H), lightw)
    door = mat("b-door", (0.64, 0.555, 0.505), 0.8)
    v(box("b-door", (0.04, 0.95, 2.45), (9.97, 5.05, 0), door, 0.01, base=True), box("b-door2", (0.04, 0.85, 2.45), (9.97, 4.12, 0), door, 0.01, base=True))
    # bed, headboard, quilt, throw, pillows
    timber = G.timber_mat((0.205, 0.165, 0.150), seed=13)
    linen = mat("b-linen", (1, 1, 1), 0.95, image=tex.linen((0.190, 0.182, 0.198), 38, amount=0.12))
    dark = mat("b-throw", (1, 1, 1), 0.95, image=tex.linen((0.105, 0.102, 0.120), 39, amount=0.12))
    white = mat("b-white", (1, 1, 1), 0.95, image=tex.linen((0.44, 0.40, 0.39), 40, amount=0.10))
    bx, by = 6.44, 2.95
    grey = mat("b-grey", (1, 1, 1), 0.95, image=tex.linen((0.25, 0.235, 0.24), 41, amount=0.10))
    v(box("b-head", (2.35, 0.09, 1.18), (6.20, 3.93, 0), timber, 0.012, base=True), *[box("b-headpad", (0.57, 0.07, 0.62), (5.33 + i * 0.58, 3.87, 0.56), mat("b-pad", (1, 1, 1), 0.95, image=tex.linen((0.255, 0.222, 0.215), 43, amount=0.12)), 0.03, 3, base=True) for i in range(4)],
      box("b-base", (2.36, 1.95, 0.20), (bx, by - 0.05, 0.12), timber, 0.01, base=True), *[box("b-leg", (.07, .07, .14), (bx + i * 1.12, by - .97, 0), timber, base=True) for i in (-1, 1)], box("b-mattress", (2.10, 1.62, 0.24), (bx, by + 0.12, 0.28), white, 0.06, 4, base=True))
    r = tex.fbm(64, 64, 4, 4, 4, 9)
    quilt = lambda x0, x1, y0, y1, lift, m, n: v(grid(n, 40, 28, lambda a, b: (x0 + (x1 - x0) * a, y0 + (y1 - y0) * b, max(0.26, 0.56 + lift + (r[int(b * 60), int(a * 60)] - .5) * .09 + .012 * abs(math.sin(a * 23 + 3 * math.sin(b * 7))) + .010 * math.sin(b * 19 + a * 6)
                                                 - 0.42 * max(0, (abs((x0 + (x1 - x0) * a - bx)) - 1.08)) * 8 - 0.42 * max(0, (by - 0.90) - (y0 + (y1 - y0) * b)) * 8)), m, (2, 2)))
    quilt(bx - 1.20, bx + 1.20, by - 1.02, by + 0.45, 0, linen, "b-quilt"); quilt(bx - 1.21, bx + 1.21, by - 0.52, by + 0.02, 0.03, dark, "b-throw")
    for i, (x, y, z, m) in enumerate([(-.52, .74, .72, white), (.50, .74, .72, grey), (-.40, .56, .69, white), (.42, .56, .69, grey), (-.02, .44, .66, grey)]):
        v(G.tilt(pillow(f"b-pillow{i}", 0.66 if i < 4 else 0.5, 0.42 if i < 4 else 0.3, 1, m, 90 + i, res=12), (bx + x, by + y, z), (55, 0, (i * 7) % 11 - 5)))
    shade = G.shade_mat(0.254)
    jar = mat("b-jar", (0.20, 0.18, 0.19), 0.35)
    for x in (4.50, 7.55):
        v(box("b-side", (0.62, 0.46, 0.05), (x, 3.72, 0.60), timber, 0.006, base=True), box("b-side2", (0.58, 0.42, 0.20), (x, 3.72, 0.40), timber, 0.006, base=True),
          *[box("b-sideleg", (0.05, 0.05, 0.6), (x + a * .27, 3.72 + b * .18, 0), timber, base=True) for a in (-1, 1) for b in (-1, 1)])
        v(lathe("b-lampjar", [(0, 0), (.07, 0), (.09, .06), (.095, .17), (.06, .27), (.025, .30), (.02, .36), (0, .36)], (x, 3.70, 0.65), jar, 24))
        sh = v(lathe("b-lampshade", [(.17, 0), (.125, .25)], (x, 3.70, 1.02), shade, 28)); tag(sh, light="none", nolight=1); sh[0].visible_shadow = False
        point("b-lamp", (x, 3.62, 1.12), G.INDOORS, 26, 0.08)
    v(*move(picture(1.72, 1.05, tex.abstract(77, lo=(0.10, 0.10, 0.11), hi=(0.47, 0.45, 0.45)), seed=77, mount=0.09, mount_color=(0.40, 0.34, 0.32)), (5.98, 3.995, 1.93)))
    cur = mat("k-curtain", (1, 1, 1), 0.95, emit=(0.80, 0.62, 0.55), emit_strength=0.06, image=tex.linen((0.50, 0.44, 0.42), 23, amount=0.10), double=True)
    v(*move([curtain(0.45, H - 0.04, cur, folds=5, depth=0.05, seed=6)], (GLASS + 0.30, 3.90, 0.02), -90))
    # kitchenette against the far wall
    cab = mat("k-cab", (1, 1, 1), 0.6, image=tex.wood((0.215, 0.175, 0.165), 0.7, 12, 512, 10))
    slab = mat("k-slab", (1, 1, 1), 0.4, image=tex.stone((0.36, 0.30, 0.28), seed=17, veins=0.2))
    for i in range(6):
        v(box("b-upper", (0.36, 0.60, 0.80), (9.80, 2.80 - i * 0.62, 1.58), cab, 0.004, base=True))
    v(box("b-hood", (0.44, 0.75, 0.24), (9.76, 2.20, 1.60), G.frame_mat(), 0.004, base=True))
    v(box("b-strip", (0.02, 3.2, 0.014), (9.62, 1.5, 1.57), mat("k-strip", (1, 1, 1), 0.5, emit=(1.0, 0.82, 0.68), emit_strength=1.0)))
    area("b-strip-light", (9.70, 1.5, 1.54), (9.9, 1.5, 0.9), G.INDOORS, 44, (0.05, 3.2))
    v(box("b-splash", (0.02, 3.5, 0.62), (9.96, 1.35, 0.95), slab, base=True), box("b-bench", (0.65, 4.2, 0.05), (9.65, 1.25, 0.90), slab, 0.004, base=True), box("b-under", (0.55, 4.1, 0.88), (9.70, 1.25, 0), cab, base=True))
    v(box("b-bar", (0.7, 3.2, 0.06), (8.75, 1.4, 0.94), slab, 0.004, base=True), *[box("b-barleg", (0.6, 0.06, 0.94), (8.75, y, 0), timber, base=True) for y in (2.90, 2.05, -0.1)], box("b-barrail", (0.05, 3.1, 0.10), (8.50, 1.4, 0.84), timber, base=True))
    for y in (2.48, 1.72, 1.10):
        v(box("b-stool", (0.36, 0.40, 0.05), (8.42, y, 0.62), cab, 0.01, base=True), box("b-stoolback", (0.03, 0.40, 0.24), (8.25, y, 0.66), cab, 0.01, base=True), *[box("b-stoolleg", (0.03, 0.03, 0.62), (8.42 + i * .15, y + j * .17, 0), cab, base=True) for i in (-1, 1) for j in (-1, 1)])
    pen = (0.30, 0.245, 0.215)                                                              # the painter's lines round the tall doors
    door_line = lambda x, ya, yb, zt: [(x, ya, 0), (x, ya, zt), (x, yb, zt), (x, yb, 0)]
    v(G.edge_line([door_line(9.945, 5.52, 4.58, 2.46), door_line(9.945, 4.54, 3.70, 2.46), door_line(9.985, 3.62, 3.12, 2.60), [(9.99, 5.6, 2.98), (9.99, -5, 2.98)], [(7.88, 5.59, 2.98), (10, 5.59, 2.98)]], 0.008, pen))
    v(box("b-ottoman", (0.8, 1.9, 0.44), (7.5, 0.0, 0), cab, 0.03, 3, base=True), box("b-ottoman-top", (0.86, 1.96, 0.05), (7.5, 0.0, 0.44), slab, 0.01, base=True))
    for y, r2, hh in ((2.6, .06, .2), (2.3, .05, .16), (1.9, .04, .24), (1.2, .05, .2)):
        v(lathe("b-jar2", [(0, 0), (r2, 0), (r2, hh * .7), (r2 * .5, hh), (0, hh)], (9.6, y, 0.95), jar, 14))
    for x, y in ((5.2, 1.6), (6.9, 1.6), (8.6, 3.6), (5.2, -1.2), (6.9, -1.2), (8.9, 0.6), (8.9, 2.2)):
        v(G.downlight((x, y, H), 40, 0.035))
    area("b-fill", (6.8, 0.8, 2.9), (6.8, 1.2, 0), G.INDOORS, 160, (5, 6))
    area("b-up", (6.6, 0.4, 0.8), (6.6, 0.8, 3), G.INDOORS, 305, (4, 5))


def beyond():
    """Neighbours over the fence, the tall tree by the house, the night sky."""
    E = EYE
    wall, wall2, roof, eave = G.flat("p-wall", (0.150, 0.145, 0.185)), G.flat("p-wall2", (0.125, 0.12, 0.155)), G.flat("p-roof", (0.105, 0.105, 0.14)), G.flat("p-eave", (0.215, 0.205, 0.25))
    warm, ink = G.flat("p-warm", (0.43, 0.345, 0.32)), G.flat("p-ink", (0.085, 0.085, 0.105))
    tile, pale = G.flat("p-tile", (0.120, 0.118, 0.150)), G.flat("p-pale", (0.36, 0.30, 0.30))
    far = [E.shape("p-roof1", [(180, 170), (455, 170), (452, 86), (348, 54), (180, 60)], 34, roof), E.shape("p-low", [(170, 250), (720, 250), (720, 150), (170, 150)], 32, wall2),
           E.shape("p-lowroof", [(196, 180), (400, 192), (400, 162), (212, 152)], 31.5, roof),
           E.shape("p-house", [(512, 260), (720, 260), (720, 92), (512, 84)], 30, wall), E.shape("p-corner", [(424, 260), (512, 260), (512, 86), (424, 112)], 29.9, G.flat("p-wall3", (0.165, 0.16, 0.205))),
           E.shape("p-roof2", [(388, 114), (512, 78), (548, 48)], 29.5, tile), E.shape("p-roof3", [(512, 78), (720, 92), (690, 62), (612, 51), (548, 48)], 29.5, roof),
           E.shape("p-hip", [(511, 78), (547, 47), (549, 48), (514, 79)], 29.4, eave), E.shape("p-eave", [(386, 119), (512, 83), (720, 97), (720, 91), (512, 77), (386, 113)], 29.3, eave),
           E.shape("p-soffit", [(388, 119), (424, 127), (512, 91), (512, 83)], 29.4, G.flat("p-soffit", (0.10, 0.10, 0.13))), E.shape("p-soffit2", [(512, 91), (720, 104), (720, 97), (512, 83)], 29.4, G.flat("p-soffit", (0.10, 0.10, 0.13))),
           E.shape("p-frame", [(474, 140), (506, 134), (506, 97), (474, 103)], 29.2, ink), E.shape("p-win1", [(477, 137), (489, 135), (489, 102), (477, 104)], 29.1, warm), E.shape("p-win2", [(491, 134), (504, 132), (504, 99), (491, 101)], 29.1, pale),
           E.shape("p-win3", [(430, 134), (460, 130), (460, 111), (430, 115)], 29.2, ink), E.shape("p-winl", [(565, 134), (570, 134), (570, 131), (565, 131)], 29, warm)]
    for k in range(6):                                                                   # clapboards and tile courses
        far.append(E.shape("p-board", [(424, 142 + k * 11), (512, 126 + k * 11), (720, 132 + k * 11), (720, 133 + k * 11), (512, 127.2 + k * 11), (424, 143.2 + k * 11)], 29.6, wall2))
        t = k / 6
        far.append(E.shape("p-course", [(512 + 36 * t, 78 - 30 * t), (720 - 30 * t, 92 - 30 * t), (720 - 30 * t, 92.9 - 30 * t), (512 + 36 * t, 79 - 30 * t)], 29.45, tile))
    G.unlit(far)
    crowns = ((60, 50, 110, 80), (180, 60, 100, 70), (285, 40, 80, 55), (250, 105, 70, 50), (130, 140, 90, 60), (330, 20, 45, 35), (20, 170, 90, 70), (-90, 80, 120, 120), (-240, 60, 130, 130), (-400, 110, 130, 120), (-560, 90, 130, 130), (-690, 130, 70, 110))
    for name, r1, k in (("trees-left", (-60, -120, 420, 260), 2.0), ("trees-left-on", (-760, -160, 0, 300), 0.8)):
        E.hang(name, P.foliage(r1, tuple(c for c in crowns if r1[0] - 60 < c[0] < r1[2] + 30), (0.066, 0.073, 0.066), (0.185, 0.190, 0.125), 8, 1.8, 271, k, 0.35, (((70, 300, 12), (90, 180, 9), (170, 90, 6)),), gaps=0.10), r1, 16)
    r2 = (560, -40, 860, 290)
    E.hang("tree-pier", P.foliage(r2, ((655, 45, 34, 34), (645, 90, 45, 45), (665, 130, 60, 40), (735, 130, 60, 40), (740, 185, 60, 55), (650, 190, 60, 50), (800, 170, 45, 80)), (0.082, 0.090, 0.086), (0.170, 0.180, 0.135), 7, 2.0, 272, 1.8, 0.35, (((668, 285, 8), (660, 120, 5)),), gaps=0.10), r2, 17.5)
    G.ground("beyond-ground", -24, 9, 6.2, 14, mat("garden-soil", (0.10, 0.095, 0.09), 1.0), -0.03, 1.5)
    G.dome(G.dusk(2, (0.212, 0.220, 0.305), (0.252, 0.262, 0.355), (0.288, 0.292, 0.385), (0.298, 0.298, 0.39), 0.35, 0.4), 15, 170)


def around():
    """What closes the place where the painter does not look: fences to the left and behind him with the gates to the barbecue and the
    backyard, the end of the house, trees beyond."""
    board = mat("fence-side", (1, 1, 1), 0.9, image=tex.linen((0.165, 0.152, 0.160), 12, amount=0.12))
    wood = G.timber_mat((0.185, 0.150, 0.142), seed=12)
    v = lambda o: tag(o, part="vista", texel=0.35)
    gates = (("bbq-area", 0.9), ("backyard", -3.4))
    v(G.fence_run((-9.5, BACK), (-9.5, NEAR), 1.88, board))
    x = -9.5
    for name, gx in sorted(gates, key=lambda q: q[1]):
        v(G.fence_run((x, NEAR), (gx - 0.65, NEAR), 1.88, board)); x = gx + 0.65
        v(ghost(G.gate(1.18, 1.78, f"gate-{name}", (gx, NEAR, 0), 180, 1.4, wood)))
        way_out(name, (gx, NEAR, 0), (gx, NEAR + 1.4), f"gate-{name}")
        G.wall_lamp((gx + 0.95, NEAR + 0.03, 1.55), (0, 1), 5.0)
    v(G.fence_run((x, NEAR), (GLASS + 0.3, NEAR), 1.88, board)); v(G.fence_run((GLASS + 0.3, NEAR), (GLASS + 0.3, -5.1), 1.88, board))
    # the near end of the house, both storeys
    pier, dark = mat("pier"), mat("upper-wall")
    out = [mesh_obj("house-near", [(GLASS - 0.05, -5.1, 0), (11.5, -5.1, 0), (11.5, -5.1, 3.2), (GLASS - 0.05, -5.1, 3.2)], [(0, 1, 2, 3)], pier), box("upper-near", (9.5, 0.1, 2.9), (6.75, -5.12, 3.12), dark, base=True), box("house-corner", (0.30, 0.20, 3.13), (GLASS + 0.05, -5.02, 0), pier, 0.006, base=True)]
    v(ghost(out))
    q = mesh_obj("b-near", [(GLASS, -4.98, 0), (11, -4.98, 0), (11, -4.98, 3.0), (GLASS, -4.98, 3.0)], [(1, 0, 3, 2)], mat("b-wall2")); v([q])
    # planting along the fences, pots by the gates
    leaf = lambda c, e, k=0.6: mat(f"strap-{c}-{e}", (1, 1, 1), 0.7, image=P.strap_sheet(c, e, k), double=True)
    g = P.Greenery(290); r = g.r
    for i in range(9):
        P.straps(g, -9.15 + 0.1 * r.random(), 4.6 - i * 1.25, 0.65 + 0.35 * r.random(), 0.45, 34, 0.05, 0.6)
    for i in range(4):
        P.straps(g, 2.1 + i * 0.42, NEAR + 0.30, 0.6 + 0.3 * r.random(), 0.4, 34, 0.05, 0.6)
    tag(g.mesh("fence-straps", leaf((0.125, 0.145, 0.095), (0.52, 0.52, 0.34))), part="vista")
    for gx in (-4.5, -0.3):
        v(move(P.glazed_pot(0.24, 0.42), (gx, NEAR + 0.45, 0)))
        v(move(P.bush(0.55, 0.62, 110, 0.18, (0.150, 0.170, 0.115), (0.42, 0.42, 0.26), int(300 + gx * 7), 9, 0.44, 0.4, 4), (gx, NEAR + 0.45, 0.36)))
    dim, lit = (0.125, 0.140, 0.095), (0.36, 0.37, 0.24)
    for x, y, h in ((-10.8, 3.0, 3.2), (-11.0, -1.5, 3.6), (-10.9, -6.0, 3.3), (-7.5, NEAR - 1.5, 3.4), (-1.5, NEAR - 1.6, 3.2), (3.0, NEAR - 1.7, 3.6)):
        tag(move(P.bush(h, 3.0, 190, 0.60, dim, lit, int(310 + x * 3), 11, 0.36, 0.44, 5), (x, y, 0)), part="vista")
    G.ground("beyond-side", -45, -9.5, -45, 45, mat("garden-soil"), -0.03, 6.0); G.ground("beyond-near", -9.5, 45, -45, NEAR, mat("garden-soil"), -0.03, 6.0)
    G.ground("beyond-back", -9.5, 45, 14, 45, mat("garden-soil"), -0.03, 6.0)
    G.horizon((0.095, 0.098, 0.125), (0.155, 0.16, 0.17), 6, 45, 10, (-10, 70), centre=(-3, 0))
    # what there is to use
    usable("swim", (-1.6, -0.6, -0.1), (-4.4, -0.2), name="pool"); usable("lie", (-5.36, -1.48, 0.36), (-4.9, -2.1), name="lounger"); usable("lie", (-5.4, -3.1, 0.36), (-4.9, -2.4), name="near-lounger")
    usable("candle", (-5.572, -2.60, 0.48), (-5.0, -2.25), name="lantern"); usable("read", (-5.69, -3.965, 0.52), (-5.0, -3.9), name="notebook"); usable("towel", (-5.1, -3.3, 0.33), (-4.4, -3.9))
    usable("sit", (-5.10, 0.70, 0.345), (-4.4, 0.3), name="stool"); usable("lamp", (at_lamp := EYE.wall(262, 330, y=5.6)[0], 5.6, 0.4), (at_lamp, 4.9), name="garden-lights")


def build():
    ambient((0.560, 0.562, 0.625), 1.0)
    ground(); loungers(); beds(); house(); bedroom(); beyond(); around()
    row = [(62, 75), (131, 96), (191, 112), (251, 124), (307, 135), (359, 143), (409, 149), (452, 153), (498, 157), (527, 158), (566, 158), (601, 157), (639, 156), (664, 153), (690, 152), (722, 147), (751, 143), (769, 138), (782, 134)]
    at = []
    for px, py in row:
        d = EYE.ray(px, py); t = (5.0 - EYE.at.y) / d.y
        at.append(tuple(EYE.at + d * t))
    G.festoon(at, 5.0, 0.045, 0.040, wire=0.0065, wire_color=(0.30, 0.25, 0.23), halo=0.30, spare=((-5.2, 5.0, 3.05), (3.25, 4.6, 3.0)))
    area("sky-light", (-3, -2, 7), (-1, 0.5, 0), (0.60, 0.60, 0.85), 60, (8, 8))
    area("near-fill", (-7.5, -6.5, 3.2), (-5, -3, 0.3), (1.0, 0.90, 0.84), 45, (2, 1.5))
    area("room-spill", (GLASS - 0.10, -0.4, 1.5), (1.6, -0.4, 0.0), G.INDOORS, 48, (8.0, 1.6)); area("lamp-spill", (-0.4, 5.3, 0.55), (-0.4, 4.3, 0.0), (1.0, 0.76, 0.55), 9, (5.0, 0.2))
    area("house-side", (-3.2, -0.6, 3.6), (-5.0, -2.5, 0.3), (1.0, 0.80, 0.66), 75, (1.6, 1.6))
    someone("lounger", (-5.36, -1.48, 0.36), (-3.0, -1.48), "recline", ("lounger", "lying", "reading", "relaxing", "sunbathing", "resting"))
    someone("poolside", (1.7, 1.2, 0), (-1.0, -1.5), "stand", ("standing", "watching", "towel", "waiting"))
    someone("water", (-1.6, -0.6, -0.14), (-5.0, -4.2), "swim", ("swimming", "swim", "pool", "floating", "water"))
    someone("deck", (-4.55, 2.4, 0), (-5.6, -5.0), "talk", ("talking", "chatting", "walking"))
    G.people_lamps(((-5.3, -4.6, 2.4), 45, G.INDOORS), ((-3.9, -0.6, 2.7), 60, G.BULB), ((2.4, -0.5, 2.8), 45, G.INDOORS), ((-1.5, -0.8, 0.1), 3, (0.70, 0.90, 0.92)))
    hero(**VIEW)
    return {"key": {"power": 2.6}, "fill": {"sky": "#b9adb4", "ground": "#5a4c4a", "power": 1.4}, "rain": RAIN, "probe": [-1.5, 1.6, 0.5], "look": {"brush": 0.12}, "limits": {"yaw": 0.55, "left": 0.42, "up": 0.30, "down": 0.10}}
