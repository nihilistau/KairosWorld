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
BACK = 6.10                              # fence
VIEW = dict(at=(-6.53, -6.90, 1.21), look=(-1.471, 0.544, 1.21), fov=31.77, shift=(0, -0.0820))
EYE = G.Eye(**VIEW)
LOOK = dict(calm=1, cream="#b9c4b4", base=0.42, mirror=0.62, warm=0.8, reach=0.055, net=0.7, shore=f"{X0},{X1},{-Y1},{-Y0}", lens="0.50,1.72;0.50,-1.70;-0.90,-3.58",
            lamp="-1.70,3.70,0.95,0.85;-2.0,2.7,1.1,0.35;0.5,-0.3,1.6,-0.30;-3.1,4.0,0.7,-0.12;-1.5,-1.4,1.6,0.08;0.6,1.0,0.8,-0.10")      # how the water is drawn (calmWater in fx.js)


def ground():
    deck = dict(grain=1.0, color=(0.215, 0.152, 0.132), along="x", rough=0.6, gap=11, worn=1.3)
    m = G.deck_mat(wet=0.62, wetblur=1.1, ripple=0.8, cover=0.62, edge=0.2, slant=0.03, glints=0.45, **deck)
    by_eye = G.deck_mat("deck-by-eye", wet=0.42, wetblur=1.1, ripple=0.8, cover=0.62, edge=0.2, slant=0.03, glints=0.45, **deck)
    dry = G.deck_mat("deck-dry", wet=0.10, **{**deck, "color": (0.165, 0.130, 0.120)})                                       # under and behind the loungers
    c, L = 0.25, -5.55
    G.ground("deck-near", -12, GLASS, -11, -5.0, dry, 0.0, 0.7, 1.0)
    G.deck(-12, -6.8, -5.0, 0, dry, "x", name="deck-side")
    x0, x1, y0, y1 = X0 - c, X1 + c, Y0 - c, Y1 + c
    G.deck(-6.8, L, -5.0, 1.2, dry, "x"); G.deck(-6.8, L, 1.2, 5.55, m, "x"); G.deck(L, x0, -5.0, 5.55, m, "x"); G.deck(x1, GLASS, y0, 5.55, m, "x")
    G.deck(x0, GLASS, -5.0, y0, by_eye, "x"); G.deck(x0, x1, y1, 5.55, m, "x")
    stone = mat("coping", (1, 1, 1), 0.6, image=tex.stone((0.160, 0.172, 0.212), (0.28, 0.288, 0.33), 15, 1024, 0.22), fx="wet", wet=0.28, wetblur=1.2, patch=1.0, cover=0.55, edge=0.10, ripple=1.4)
    G.pool(X0, X1, Y0, Y1, c, G.water_mat("pool-water", "#27545d", "#64a4a5", 1.0, **LOOK), stone, -0.13, 1.4, 0.5, lip=0.004)
    e = 0.006
    ring = lambda a, b, c_, d: [(a, b, e), (c_, b, e), (c_, d, e), (a, d, e), (a, b, e)]
    G.edge_line([ring(X0, Y0, X1, Y1)], 0.0026, (0.33, 0.32, 0.35)); G.edge_line([ring(x0 - .004, y0 - .004, x1 + .004, y1 + .004)], 0.0045, (0.055, 0.050, 0.055))
    G.edge_line([ring(x0 + .006, y0 + .006, x1 - .006, y1 - .006), [(X0, Y0, e), (x0, y0, e)]], 0.0016, (0.27, 0.25, 0.275))
    # what the water throws back: bulbs in dotted columns, the lamps in the garden, the lit room
    for x, y0_, y1_, k in ((592, 462, 552, .8), (610, 400, 428, .8), (659, 396, 548, .8), (671, 398, 505, .8), (686, 394, 562, .9), (731, 488, 592, 1.5), (740, 425, 482, .5), (755, 430, 545, .4), (788, 425, 640, 1.0), (623, 520, 548, .6)):
        n = round((y1_ - y0_) / 11)
        for i in range(n):
            G.glint(EYE, x + 2.0 * math.sin(i * 2.3 + x), y0_ + (y1_ - y0_) * (i + 0.5) / n, 0.10, 0.030 + 0.012 * math.sin(i * 1.7 + x), strength=round(k * 2.6, 2), color=(1.0, 0.90, 0.80))
    for x, y, l, w, k in ((527, 412, 1.0, .20, 1.0), (380, 422, 0.8, .16, .9), (607, 408, .7, .10, .8), (517, 497, .3, .22, .9), (905, 455, 0.9, .24, .55), (903, 510, 0.7, .20, .40), (1078, 495, .8, .08, .40), (1160, 580, 0.25, .20, .45)):
        G.glint(EYE, x, y, l, w, strength=k * 2.4, color=(1.0, 0.86, 0.72))


def fold(u, v):
    """The towel's folds: height -1..1 across (u) and along (v) it. Round ridges, narrow valleys, no two alike; a few run out half way."""
    k = u + 0.055 * np.sin(u * 9 + 1.3) + 0.050 * np.sin(v * 4.2 + u * 3) + 0.028 * np.sin(v * 9 + 2 + u * 6)
    big = np.abs(np.sin(k * math.pi * 3.6 + 0.4)) ** 0.62
    small = np.abs(np.sin(k * math.pi * 8.3 + 1.1 + 0.8 * np.sin(v * 5))) ** 0.7
    w = 0.28 + 0.22 * np.sin(v * 6 + u * 8)
    return (big * (1 - w) + small * w) * 2 - 1.15


@tex.cached
def folded_cloth(color=(0.215, 0.212, 0.262), size=1024):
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
    path = [(-2.86, top + .010), (-3.02, top + .03), (-3.25, top + .03), (edge + .05, top + .014), (edge - .008, top - .012), (edge - .028, top - .07), (edge - .036, .16), (edge - .046, .05), (edge - .075, .016), (edge - .125, .010)]
    run = np.concatenate([[0], np.cumsum([math.dist(a, b) for a, b in zip(path, path[1:])])]); run /= run[-1]
    fall = run[4]

    def at(u, v):
        y, z = np.interp(v, run, [q[0] for q in path]), np.interp(v, run, [q[1] for q in path])
        down = min(1.0, max(0.0, (v - fall) / (1 - fall)))                                 # 0 on the mattress, 1 at the hem
        wide = np.interp(v, (0, fall * .25, fall * .6, fall, .75, .92, 1), (.26, .40, .40, .30, .285, .33, .42))
        mid = np.interp(v, (0, fall * .3, fall * .7, fall, .8, 1), (-5.14, -5.20, -5.14, -5.095, -5.085, -5.06))
        f = fold(u, v)
        if v <= fall:
            q = v / fall
            z += .017 * (1 + f) * (.5 + .5 * q) + .080 * math.exp(-((q - .42) / .26) ** 2) * (.55 + .45 * math.sin(u * 6 + q * 5)) * math.sin(math.pi * min(1, max(0, u * .9 + .05)))
            y += .035 * math.sin(u * 7 + 1) * (1 - q)
        else:
            z += .014 * (1 + f) * (1 - down) + .012 * (1 + f) * max(0.0, (down - .80) / .20)
        out = min(1.0, down * 5) * (1 - max(0.0, (down - .82) / .18) * .5)
        y -= out * .024 * (1 + f) + (.035 * math.sin(u * 5.2 + .6) + .02 * math.sin(u * 11)) * max(0.0, down - .75) * 3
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
    move(G.side_table(0.140, 0.50, leg=0.017, turn=-1.86, feet=(8, 48), edges=(0.42, 0.34, 0.30)), (-5.665, -3.99, 0))
    move(book("", 0.165, 0.120, 0.020, 86, (0.085, 0.082, 0.090)) + [G.edge_line([[(cx + r * math.cos(a), cy + r * .8 * math.sin(a), .0212) for a in np.linspace(0, 6.283, 21)] for cx, cy, r in ((-.02, .012, .032), (-.028, .015, .015), (-.006, .012, .013), (.052, -.012, .014))]
                                                                                 + [[(-.082, -.0605, .019), (.082, -.0605, .019), (.082, .0605, .019)]], 0.0008, (0.40, 0.37, 0.37))], (-5.69, -3.965, 0.50), -24)
    move(G.side_table(0.175, 0.42, top=(0.20, 0.155, 0.13), leg=0.012, edges=(0.42, 0.33, 0.28)), (-5.51, -2.62, 0), 40)
    move(G.lantern(0.057, 0.128, 1.6), (-5.572, -2.60, 0.42)); halo((-5.572, -2.60, 0.49), 0.26, "#ffb98a", 0.40)
    lathe("dish", [(0, 0), (.022, 0), (.034, .014), (.033, .026), (.029, .026), (.028, .014), (0, .008)], (-5.44, -2.66, 0.42), mat("dish", (0.10, 0.095, 0.10), 0.4), 20)
    lathe("smoked-stool", [(0, 0), (.20, 0), (.215, .02), (.225, .17), (.218, .33), (.21, .345), (.20, .345), (.20, .325), (0, .32)], (-5.10, 0.70, 0), mat("smoked", (1, 1, 1), 0.18, 0.2, image=P.glaze((0.135, 0.105, 0.098), (0.42, 0.31, 0.26), 31)), 36)
    G.edge_line([[(-5.10 + .212 * math.cos(a), 0.70 + .212 * math.sin(a), .347) for a in np.linspace(0, 6.283, 41)]], 0.0016, (0.36, 0.28, 0.24))


def beds():
    """The planter by the fence, its shrubs, and the lamps hidden among them."""
    stone = mat("planter", (1, 1, 1), 0.85, image=tex.concrete((0.20, 0.195, 0.205), 33, 1024, 0.12))
    board = mat("fence-board", (1, 1, 1), 0.9, image=tex.linen((0.098, 0.093, 0.100), 12, amount=0.10))
    G.slat_fence(-9.5, 7.5, BACK, 1.88, material=board, posts=(-6.88, -3.52, -0.16, 1.46))
    tag(move(G.slat_fence(-11, 6.0, 0, 1.88, material=board, posts=(-3.2, 0.2, 3.6)), (-9.5, 0, 0), 90), part="vista")      # the side the painter does not see
    for i, x in enumerate((-2.86, -1.35, 0.16, 1.67)):
        box("planter", (1.50, 0.07, 0.30), (x, 5.55, 0), stone, 0.006, base=True)
    box("planter-end", (0.07, 0.55, 0.30), (-3.60, 5.82, 0), stone, 0.006, base=True); box("planter-end", (0.07, 0.55, 0.30), (2.40, 5.82, 0), stone, 0.006, base=True)
    G.edge_line([[(-3.60, 5.515, 0.30), (2.42, 5.515, 0.30)]], 0.004, (0.27, 0.26, 0.28))
    G.deck(-3.6, 2.4, 5.57, 6.09, mat("soil", (1, 1, 1), 1.0, image=tex.carpet((0.11, 0.085, 0.07), 14, 256, 0.6)), z=0.25, name="bed")
    z = 0.24
    at = lambda px, y=5.84: EYE.wall(px, 330, y=y)[0]                                      # where a pixel's plant stands
    dark, olive, gold = (0.132, 0.148, 0.088), (0.262, 0.258, 0.140), (0.96, 0.88, 0.62)
    for i, (px, h, w, n, size, c) in enumerate(((205, .74, 1.0, 520, .13, dark), (240, 1.10, .9, 420, .13, dark), (318, .66, .8, 380, .12, dark), (505, 1.00, 1.0, 460, .12, dark), (562, .72, .9, 420, .12, dark), (640, .60, .8, 340, .12, dark), (452, .52, .6, 260, .11, dark), (350, .74, .7, 340, .13, (0.25, 0.225, 0.18)))):
        move(P.bush(h, w, n, size, c, gold, 201 + i, 9, 0.40, 0.42, 5, flare=0.45), (at(px), 5.86, z))
    lamps = ((262, 34), (380, 18), (525, 26), (612, 18), (455, 5))
    move(P.leafy_tree(1.46, 1.25, 1700, .13, olive, gold, 201, 6, 0.08, 0.009, 10, 0.38, 0.48, bark=(0.46, 0.41, 0.37)), (at(262), 5.86, z))
    move(P.leafy_tree(1.08, 1.10, 1350, .12, (0.155, 0.168, 0.110), gold, 202, 6, 0.06, 0.008, 10, 0.38, 0.48, bark=(0.42, 0.38, 0.34)), (at(515), 5.86, z))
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
        spot("bed-light", (x, 5.36, 0.40), (x, 5.84, 0.80), (1.0, 0.87, 0.67), w * 52, 95, 0.9, 0.04)
        point("bed-glow", (x, 5.66, 0.46), (1.0, 0.83, 0.60), w * 2.8, 0.03)
        lens = lathe("bed-lens", [(0, 0), (.018, 0), (.012, .012), (0, .015)], (x, 5.64, 0.30), mat("spike-lens", (1, 1, 1), 0.5, emit=(1.0, 0.86, 0.64), emit_strength=2.4), 10)
        tag(lens, light="none", nolight=1); lens.visible_diffuse = lens.visible_shadow = False
        halo((x, 5.60, 0.36), 0.60, "#ffc27a", 0.15 + w * 0.010)
    # wall-washers: a tall cone behind the left tree, a small one in the middle of the fence
    for px, z0, w, h, k in ((100, 0.14, 0.95, 1.55, 0.46), (455, 0.32, 0.55, 0.60, 0.62), (20, 0.10, 1.2, 1.6, 0.30), (262, 0.3, 1.5, 0.9, 0.12), (525, 0.3, 1.5, 0.8, 0.12)):
        G.wash(at(px, BACK), BACK - 0.034, z0, w, h, strength=k)
    # the airy tree by the pier, with pots under it
    twig = (0.56, 0.50, 0.44)
    move(P.leafy_tree(3.7, 2.1, 1500, 0.17, olive, gold, 211, 6, 0.12, 0.008, 10, 0.36, 0.5, bark=twig), (at(664, 5.95), 5.92, 0.05))
    spot("pier-tree-light", (at(655, 5.1), 5.1, 0.25), (at(664, 5.95), 5.95, 1.7), (1.0, 0.88, 0.72), 350, 75, 0.9, 0.05)
    x, y, _ = EYE.floor(744, 361)
    move(P.glazed_pot(0.27, 0.46), (x, y, 0))
    g = P.Greenery(262); P.straps(g, x, y, 0.64, 0.46, 54, 0.105, 0.62)
    move(g.mesh("pier-plant", leaf((0.125, 0.145, 0.095), (0.52, 0.52, 0.34))), (0, 0, 0.40))
    x, y, _ = EYE.floor(694, 356)
    move(P.glazed_pot(0.21, 0.34), (x, y, 0))
    # left: the big uplit tree, straps at its foot, small pots
    move(P.leafy_tree(4.7, 3.9, 900, 0.36, olive, gold, 214, 6, 0.10, 0.011, 10, 0.36, 0.5, bark=(0.46, 0.41, 0.37)), (-4.95, 6.0, 0))
    spot("tree-light", (-4.75, 4.9, 0.55), (-4.95, 6.0, 1.8), (1.0, 0.86, 0.68), 340, 85, 0.8, 0.06)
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
    bx, by = 6.42, 2.95
    grey = mat("b-grey", (1, 1, 1), 0.95, image=tex.linen((0.25, 0.235, 0.24), 41, amount=0.10))
    v(box("b-head", (2.35, 0.09, 1.18), (6.20, 3.93, 0), timber, 0.012, base=True), box("b-headpad", (2.1, 0.05, 0.55), (6.20, 3.88, 0.55), timber, 0.02, 3, base=True),
      box("b-base", (2.16, 1.95, 0.20), (bx, by - 0.05, 0.12), timber, 0.01, base=True), *[box("b-leg", (.07, .07, .14), (bx + i * 1.02, by - .97, 0), timber, base=True) for i in (-1, 1)], box("b-mattress", (1.90, 1.62, 0.24), (bx, by + 0.12, 0.28), white, 0.06, 4, base=True))
    r = tex.fbm(64, 64, 4, 4, 4, 9)
    quilt = lambda x0, x1, y0, y1, lift, m, n: v(grid(n, 40, 28, lambda a, b: (x0 + (x1 - x0) * a, y0 + (y1 - y0) * b, max(0.26, 0.56 + lift + (r[int(b * 60), int(a * 60)] - .5) * .09 + .012 * abs(math.sin(a * 23 + 3 * math.sin(b * 7))) + .010 * math.sin(b * 19 + a * 6)
                                                 - 0.42 * max(0, (abs((x0 + (x1 - x0) * a - bx)) - 0.98)) * 8 - 0.42 * max(0, (by - 0.90) - (y0 + (y1 - y0) * b)) * 8)), m, (2, 2)))
    quilt(bx - 1.10, bx + 1.10, by - 1.02, by + 0.45, 0, linen, "b-quilt"); quilt(bx - 1.11, bx + 1.11, by - 0.52, by + 0.02, 0.03, dark, "b-throw")
    for i, (x, y, z, m) in enumerate([(-.52, .74, .72, white), (.50, .74, .72, grey), (-.40, .56, .69, white), (.42, .56, .69, grey), (-.02, .44, .66, grey)]):
        v(G.tilt(pillow(f"b-pillow{i}", 0.66 if i < 4 else 0.5, 0.42 if i < 4 else 0.3, 1, m, 90 + i, res=12), (bx + x, by + y, z), (55, 0, (i * 7) % 11 - 5)))
    shade = G.shade_mat(0.254)
    jar = mat("b-jar", (0.20, 0.18, 0.19), 0.35)
    for x in (4.72, 7.72):
        v(box("b-side", (0.62, 0.46, 0.05), (x, 3.72, 0.60), timber, 0.006, base=True), box("b-side2", (0.58, 0.42, 0.20), (x, 3.72, 0.40), timber, 0.006, base=True),
          *[box("b-sideleg", (0.05, 0.05, 0.6), (x + a * .27, 3.72 + b * .18, 0), timber, base=True) for a in (-1, 1) for b in (-1, 1)])
        v(lathe("b-lampjar", [(0, 0), (.07, 0), (.09, .06), (.095, .17), (.06, .27), (.025, .30), (.02, .36), (0, .36)], (x, 3.70, 0.65), jar, 24))
        sh = v(lathe("b-lampshade", [(.17, 0), (.125, .25)], (x, 3.70, 1.02), shade, 28)); tag(sh, light="none", nolight=1); sh[0].visible_shadow = False
        point("b-lamp", (x, 3.62, 1.12), G.INDOORS, 26, 0.08)
    v(*move(picture(1.72, 1.05, seed=77, mount=0.09, mount_color=(0.40, 0.34, 0.32)), (5.98, 3.995, 1.93)))
    cur = mat("k-curtain", (1, 1, 1), 0.95, emit=(0.80, 0.62, 0.55), emit_strength=0.06, image=tex.linen((0.50, 0.44, 0.42), 23, amount=0.10), double=True)
    v(*move([curtain(0.45, H - 0.04, cur, folds=5, depth=0.05, seed=6)], (GLASS + 0.30, 3.90, 0.02), -90))
    # kitchenette against the far wall
    cab = mat("k-cab", (1, 1, 1), 0.6, image=tex.wood((0.155, 0.125, 0.12), 0.7, 12, 512, 10))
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
    r1 = (-760, -160, 420, 300)
    E.hang("trees-left", P.foliage(r1, ((60, 50, 110, 80), (180, 60, 100, 70), (285, 40, 80, 55), (250, 105, 70, 50), (130, 140, 90, 60), (330, 20, 45, 35), (20, 170, 90, 70), (-90, 80, 120, 120), (-240, 60, 130, 130), (-400, 110, 130, 120), (-560, 90, 130, 130), (-690, 130, 70, 110)),
                                   (0.075, 0.082, 0.078), (0.165, 0.175, 0.125), 8, 1.7, 271, 0.9, 0.7, (((70, 300, 12), (90, 180, 9), (170, 90, 6)),), gaps=0.10), r1, 16)
    r2 = (560, -40, 860, 290)
    E.hang("tree-pier", P.foliage(r2, ((655, 45, 34, 34), (645, 90, 45, 45), (665, 130, 60, 40), (735, 130, 60, 40), (740, 185, 60, 55), (650, 190, 60, 50), (800, 170, 45, 80)), (0.082, 0.090, 0.086), (0.170, 0.180, 0.135), 7, 1.8, 272, 1.0, 0.7, (((668, 285, 8), (660, 120, 5)),), gaps=0.10), r2, 17.5)
    G.ground("beyond-ground", -24, 9, 6.2, 14, mat("garden-soil", (0.10, 0.095, 0.09), 1.0), -0.03, 1.5)
    G.ground("beside", -13, -6.8, 0, 6.2, mat("garden-soil", (0.10, 0.095, 0.09), 1.0), -0.03, 1.5)
    G.sky(G.dusk(2, (0.212, 0.220, 0.305), (0.252, 0.262, 0.355), (0.288, 0.292, 0.385), (0.298, 0.298, 0.39), 0.35, 0.4), 15, 170)


def build():
    ambient((0.560, 0.562, 0.625), 1.0)
    ground(); loungers(); beds(); house(); bedroom(); beyond()
    row = [(62, 75), (131, 96), (191, 112), (251, 124), (307, 135), (359, 143), (409, 149), (452, 153), (498, 157), (527, 158), (566, 158), (601, 157), (639, 156), (664, 153), (690, 152), (722, 147), (751, 143), (769, 138), (782, 134)]
    at = []
    for px, py in row:
        d = EYE.ray(px, py); t = (5.0 - EYE.at.y) / d.y
        at.append(tuple(EYE.at + d * t))
    G.festoon(at, 5.0, 0.045, 0.047, wire=0.008, halo=0.50, spare=((-5.2, 5.0, 3.05), (3.25, 4.6, 3.0)))
    area("sky-light", (-3, -2, 7), (-1, 0.5, 0), (0.60, 0.60, 0.85), 60, (8, 8))
    area("near-fill", (-7.5, -6.5, 3.2), (-5, -3, 0.3), (1.0, 0.90, 0.84), 45, (2, 1.5))
    area("house-side", (-3.2, -0.6, 3.6), (-5.0, -2.5, 0.3), (1.0, 0.80, 0.66), 75, (1.6, 1.6))
    someone("lounger", (-5.44, -1.73, 0.36), (-3.0, -1.73), "recline", ("lounger", "lying", "reading", "relaxing", "sunbathing", "resting"))
    someone("poolside", (1.7, 1.2, 0), (-1.0, -1.5), "stand", ("standing", "watching", "towel", "waiting"))
    someone("water", (-1.6, -0.6, -0.14), (-5.0, -4.2), "swim", ("swimming", "swim", "pool", "floating", "water"))
    someone("deck", (-4.55, 2.4, 0), (-5.6, -5.0), "talk", ("talking", "chatting", "walking"))
    G.people_lamps(((-5.3, -4.6, 2.4), 45, G.INDOORS), ((-3.9, -0.6, 2.7), 60, G.BULB), ((2.4, -0.5, 2.8), 45, G.INDOORS), ((-1.5, -0.8, 0.1), 3, (0.70, 0.90, 0.92)))
    hero(**VIEW)
    return {"key": {"power": 2.6}, "fill": {"sky": "#b9adb4", "ground": "#5a4c4a", "power": 1.4}, "rain": {"size": [16, 7, 16], "at": [-1, 0, 0], "count": 1500, "opacity": 0.10, "thick": 0.55, "length": 0.22, "clear": 1.6}, "probe": [-1.5, 1.6, 0.5], "look": {"brush": 0.12}}
