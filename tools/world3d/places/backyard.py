"""Backyard after rain: the frangipani over a wet timber path to the lit door, the lawn with its shining puddle, and the
glowing frosted fence.

The painting is seen square on, with the eye far to the left of its middle, and its garden is some 80 cm wider than
the plan's six metres: the last strip of lawn and the glass fence stand past the plan's edge, marked as vista."""

import math

import numpy as np
from PIL import Image

from kw3d import garden as G
from kw3d import plants as P
from kw3d import tex
from kw3d.cloth import pillow
from kw3d.core import *
from kw3d.props import *

W, D = 6.0, 9.35
AT = (-2.437, -5.825)                 # the painter's spot on the plan
LEFT = -3.0                           # the house's side wall
DOOR = 2.215                          # the wall with the door
LAUNDRY = -6.25                       # the middle of the laundry door, in the side wall behind the painter
WING = 4.675                          # the wall with the wide window
FENCE = 3.813
RAIN = [{"size": [16, 7, 14], "at": [2, 0, -3], "count": 900, "opacity": 0.13, "thick": 0.6, "length": 0.28, "clear": 1.6},      # streaks; drops caught by the light
        {"size": [16, 7, 12], "at": [2, 0, -2.5], "count": 9000, "opacity": 0.36, "thick": 0.62, "length": 0.020, "slant": 0.0, "clear": 2.2}]
NEAR = -7.2                           # the fence behind the painter
EDGE = -1.592                         # where path meets lawn
VIEW = dict(at=(*AT, 0.90), look=(AT[0], AT[1] + 8, 0.90), fov=39.6, shift=(0.3477, 0))
EYE = G.Eye(**VIEW)

SLATE = (0.233, 0.224, 0.265)
FRAME = G.frame_mat


def ground():
    m = G.deck_mat("path", (0.086, 0.064, 0.060), 7, 1.25, 0.6, 0.6, along="x", rough=0.45, joints=False, boards=0, slant=0.03, cover=0.62, edge=0.22, damp=0.24, glints=0.0, gap=19)
    G.deck(-2.70, EDGE, NEAR, DOOR, m, "x", 0.035)
    box("path-edge", (0.03, DOOR - NEAR, 0.05), (EDGE + 0.012, (DOOR + NEAR) / 2, -0.012), G.timber_mat((0.15, 0.12, 0.115), seed=8), 0.004, base=True)
    soil = mat("soil", (1, 1, 1), 1.0, image=tex.carpet((0.085, 0.07, 0.062), 14, 256, 0.6))
    G.ground("bed-left", LEFT, -2.70, NEAR, DOOR, soil, 0.0, 0.7)
    G.ground("bed-back", EDGE, FENCE + 0.3, 2.45, WING + 0.6, soil, 0.004, 0.7)
    turf = mat("lawn", (1, 1, 1), 0.95, image=P.turf((0.108, 0.138, 0.082)))
    for name, x0, x1, part in (("lawn", EDGE, W / 2, None), ("lawn-far", W / 2, FENCE, "vista")):
        c = [(x0, NEAR, 0), (x1, NEAR, 0), (x1, 2.5, 0), (x0, 2.5, 0)]
        o = mesh_obj(name, c, [(0, 1, 2, 3)], turf, [(p[0] * 0.55, p[1] * 0.55) for p in c])
        if part:
            tag(o, part=part)
    G.shade([(-2.70, -4.4), (EDGE, -4.4), (EDGE, -2.6), (-2.70, -2.6)], 0.34, 0.7, 0.037)
    grass()


POOLS = ((820, 606, 80, 20), (905, 603, 82, 24), (965, 610, 62, 30), (960, 655, 60, 26), (890, 690, 120, 30), (800, 702, 60, 14), (960, 700, 60, 18), (780, 604, 34, 9), (925, 634, 60, 40), (870, 682, 110, 32), (1000, 600, 40, 16))
ROUGH = tex.fbm(256, 256, 7, 7, 5, 33, 0.6)


def wetness(px, py):
    """How deep the rain stands at a pixel of the picture: above 0 is water, by the painter's outline (POOLS)."""
    d = max(1 - math.hypot((px - a) / c, (py - b) / e) for a, b, c, e in POOLS)
    return max(-1.0, d) * 0.8 + 0.17 + (float(ROUGH[int(py * 1.7) % 256, int(px * 0.55) % 256]) - 0.5) * 2.0


TURF = ((2.6, (0.118, 0.166, 0.106), (0.52, 0.58, 0.36)), (3.6, (0.166, 0.212, 0.130), (0.46, 0.50, 0.30)), (4.6, (0.190, 0.228, 0.140), (0.50, 0.52, 0.31)), (6.4, (0.222, 0.254, 0.154), (0.54, 0.56, 0.34)))


def grass():
    """Fine upright blades over the whole lawn, drawn as tufts: thick as far as the picture shows blades, thinner where the rain
    stands. One ramp of colour from the painter's feet to the house (TURF), its steps mixed over metres."""
    r = np.random.default_rng(21)
    n = 34000
    z = 2.35 * (8.6 / 2.35) ** (r.random(n) ** 1.05)                      # even over the picture, not over the ground
    px = -40 + 1420 * r.random(n)
    x = AT[0] + (px - EYE.cx) / EYE.k * z; y = AT[1] + z
    ok = (x > EDGE + 0.03) & (x < FENCE - 0.06) & (y < 2.52) & (np.hypot(x + 1.02, y - 0.62) > 0.16)
    x, y, z, px = x[ok], y[ok], z[ok], px[ok]
    long = np.interp(z, (2.4, 3.6, 5.2, 7.5), (1.65, 1.30, 0.85, 0.62))     # blades stand out near the eye, and melt together far off
    foot = EYE.cy + 0.9 / z * EYE.k; tip = foot - 0.09 * long * EYE.k / z * 0.75
    d = np.array([max(wetness(a, b), wetness(a, c)) for a, b, c in zip(px, foot, tip)])      # nor any that would hide the water
    keep = r.random(len(d)) > np.clip(d * 3.5 - 0.15, 0, 0.93)
    x, y, z, d, long = x[keep], y[keep], z[keep], d[keep], long[keep]
    # outside the painter's view, so the garden is grown over from any side
    ex, ey = EDGE + 0.05 + (FENCE - EDGE - 0.1) * r.random(11500), NEAR + 0.05 + (2.5 - NEAR) * r.random(11500)
    ez = ey - AT[1]
    out = (ez < 2.40) | ((ex - AT[0]) * EYE.k > (1375 - EYE.cx) * ez)
    ex, ey = ex[out], ey[out]; m = len(ex)
    p = np.c_[np.r_[x, ex], np.r_[y, ey]]
    far = np.r_[z, 3.0 + 2.0 * r.random(m)]
    tall = (0.070 + 0.007 * far) * np.r_[np.clip(0.75 - d * 0.9, 0.55, 1), np.ones(m)] * np.r_[long, np.ones(m)]; wide = np.r_[0.075 + 0.019 * z, np.full(m, 0.19)]
    at = np.interp(far + r.normal(0, 0.35, len(far)), [q[0] for q in TURF], range(4))
    step = np.clip(np.floor(at + r.random(len(at))), 0, 3)
    for i, (_, color, tip) in enumerate(TURF):
        on = step == i
        P.tufts(p[on], tall[on], wide[on], color, tip, 22 + i, 2, (12, 16, 20, 20)[i], (0.62, 0.62, 0.8, 0.9)[i], 0.20)


@tex.cached
def puddle_sheet(rect, pools, k=1.0):
    """The puddle seen from above; its rim thins out to nothing."""
    x0, x1, y0, y1 = rect
    w, h = int((x1 - x0) * 300 * k), int((y1 - y0) * 300 * k)
    a = np.zeros((h, w))
    for j in range(h):
        z = y1 - (j + 0.5) / h * (y1 - y0) - AT[1]
        py = EYE.cy + 0.9 / z * EYE.k
        for i in range(0, w, 2):
            a[j, i:i + 2] = wetness(EYE.cx + (x0 + (i + 0.5) / w * (x1 - x0) - AT[0]) / z * EYE.k, py)
    a = np.clip(a / 0.16 + 0.15, 0, 1)
    img = np.zeros((h, w, 4)); img[..., :3] = (0.23, 0.31, 0.38); img[..., 3] = a
    return Image.fromarray((img * 255).astype(np.uint8), "RGBA")


def puddle():
    """Rain standing in the low part of the lawn, by the painter's outline."""
    x0, x1, y0, y1 = rect = (-1.40, 1.15, -4.10, -1.45)
    m = mat("puddle", (1, 1, 1), 0.3, image=puddle_sheet(rect, POOLS), alpha_image=True, fx="wet", wet=1.45, wetblur=0.35, ripple=2.6, crest=0.9)
    nx, ny = 12, 10
    o = grid("puddle", nx, ny, lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, 0.010), m)
    o.visible_shadow = False
    tag(o, light="vertex")


@tex.cached
def damp_wall(color, seed):
    """Plaster that darkens toward the wet bed at its foot."""
    img = np.asarray(Image.open(tex.plaster(color, seed, 0.14)).convert("RGB"), float) / 255
    return img * (0.52 + 0.48 * np.clip((1 - np.arange(len(img)) / len(img)) / 0.42, 0, 1) ** 1.5)[:, None, None]


def house():
    v = lambda *o: tag(list(o), part="vista")
    side = mat("by-side", (1, 1, 1), 0.95, image=damp_wall((0.302, 0.290, 0.330), 71))
    front = mat("by-front", (1, 1, 1), 0.95, image=tex.plaster((0.270, 0.256, 0.292), 72, 0.12))
    wing = mat("by-wing", (1, 1, 1), 0.95, image=tex.plaster((0.278, 0.264, 0.282), 73, 0.12))
    soffit, eave = mat("by-soffit", (0.27, 0.262, 0.255), 0.95), mat("by-eave", (0.44, 0.43, 0.43), 0.95)
    H = 2.83
    # side wall with its window (y0..y1, z0..z1)
    y0, y1, z0, z1 = -3.55, -0.72, 0.71, 2.14
    vv, f = [], []
    for a, b, p, q in ((NEAR - 0.1, LAUNDRY - 0.46, 0, H), (LAUNDRY - 0.46, LAUNDRY + 0.46, 2.12, H), (LAUNDRY + 0.46, y0, 0, H), (y1, DOOR, 0, H), (y0, y1, 0, z0), (y0, y1, z1, H)):
        n = len(vv); vv += [(LEFT, a, p), (LEFT, b, p), (LEFT, b, q), (LEFT, a, q)]; f.append((n, n + 1, n + 2, n + 3))
    ghost(mesh_obj("side-wall", vv, f, side, [(p[1] / 2.5, p[2] / H) for p in vv]))
    w = y1 - y0
    slim = G.flat("side-frame", (0.105, 0.102, 0.116))                  # lamplight from the room would turn it brown
    pane = G.black_window(move(window(w, z1 - z0, frame=0.035, depth=0.05, mull=0.040, material=slim, glass=G.window_glass(0.14), split=[(-2.46 - y0) / w, 0.82]), (LEFT - 0.02, (y0 + y1) / 2, z0), 90))
    bars = [o for o in pane if o.data.materials[0] is slim]
    bars.append(box("side-jamb", (0.04, 0.10, z1 - z0), (LEFT - 0.02, y1 - 0.05, z0), slim, 0.004, base=True))
    bars.append(box("side-mullion", (0.04, 0.05, z1 - z0), (LEFT - 0.02, -2.46, z0), slim, 0.004, base=True))
    bars.append(box("side-sill", (0.05, w + 0.06, 0.045), (LEFT + 0.01, (y0 + y1) / 2, z0 - 0.055), slim, 0.006, base=True))
    bars.append(box("side-head", (0.06, w + 0.16, 0.045), (LEFT + 0.02, (y0 + y1) / 2, z1), slim, 0.005, base=True))
    tag(bars, light="none")
    G.edge_line([[(LEFT + 0.008, y0, z0 + 0.012), (LEFT + 0.008, y1 - 0.02, z0 + 0.012), (LEFT + 0.008, y1 - 0.02, z1)], [(LEFT + 0.036, y0, z0 - 0.002), (LEFT + 0.036, y1 + 0.03, z0 - 0.002)], [(LEFT + 0.008, -2.424, z0), (LEFT + 0.008, -2.424, z1)]], 0.003, (0.19, 0.175, 0.18))
    # wall round the door
    dx0, dx1, top = -2.60, EDGE, 2.07
    vv, f = [], []
    for a, b, p, q in ((LEFT, dx0, 0, H), (dx1, -1.30, 0, H), (dx0, dx1, top, H)):
        n = len(vv); vv += [(a, DOOR, p), (b, DOOR, p), (b, DOOR, q), (a, DOOR, q)]; f.append((n, n + 1, n + 2, n + 3))
    v(ghost(mesh_obj("door-wall", vv, f, front, [(p[0] / 2.5, p[2] / 2.5) for p in vv])))
    v(box("door-wall-end", (0.04, WING - DOOR, H), (-1.32, (DOOR + WING) / 2, 0), front, base=True))
    for x in (dx0 - 0.03, dx1 + 0.03):
        v(box("door-frame", (0.075, 0.14, top + 0.12), (x, DOOR, 0), FRAME(), 0.006, base=True))
    v(box("door-head", (dx1 - dx0 + 0.13, 0.14, 0.12), ((dx0 + dx1) / 2, DOOR, top), FRAME(), 0.006, base=True), box("door-sill", (dx1 - dx0, 0.20, 0.05), ((dx0 + dx1) / 2, DOOR + 0.02, 0), FRAME(), 0.006, base=True))
    # eave over the side wall: soffit, fascia, gutter
    tag([box("eave", (0.48, 11.2, 0.04), (LEFT + 0.22, -1.8, H), eave, base=True), box("eave-fascia", (0.05, 11.2, 0.20), (LEFT + 0.47, -1.8, H - 0.01), FRAME(), 0.006, base=True)], part="shell")
    # the wing: wall, wide window, deep eave with a slate roof
    x0, x1, a, b, p, q = -1.32, 3.02, 0.19, 2.165, 0.67, 2.09
    vv, f = [], []
    for s, t, m, n_ in ((x0, a, 0, 2.55), (b, x1, 0, 2.55), (a, b, 0, p), (a, b, q, 2.55)):
        n = len(vv); vv += [(s, WING, m), (t, WING, m), (t, WING, n_), (s, WING, n_)]; f.append((n, n + 1, n + 2, n + 3))
    v(ghost(mesh_obj("wing-wall", vv, f, wing, [(k[0] / 2.5, k[2] / 2.5) for k in vv])))
    v(box("wing-end", (0.05, 4, 2.55), (x1 - 0.02, WING + 2.01, 0), wing, base=True))
    v(*move(window(b - a, q - p, 2, frame=0.045, depth=0.10, mull=0.045, material=FRAME(), glass=G.window_glass(0.18), split=[0.44]), ((a + b) / 2, WING, p)))
    v(box("wing-eave", (5.4, 1.0, 0.03), (1.0, WING - 0.45, 2.45), soffit, base=True), box("wing-fascia", (5.4, 0.05, 0.17), (1.0, WING - 0.95, 2.44), mat("by-fascia", (0.15, 0.145, 0.17), 0.7), 0.006, base=True),
      box("wing-fascia-end", (0.05, 4.9, 0.17), (3.70, WING + 1.45, 2.44), mat("by-fascia", (0.15, 0.145, 0.17), 0.7), base=True))
    roof = mat("by-roof", (1, 1, 1), 0.7, image=G.boards((0.235, 0.245, 0.305), 41, 8, 512, 512, 5, 0.10, joints=False))
    e = WING - 0.98
    v(mesh_obj("wing-roof", [(-1.7, e, 2.61), (3.73, e, 2.61), (1.6, e + 3.2, 3.5), (-1.7, e + 3.2, 3.5), (3.73, e + 5, 2.61)], [(0, 1, 2, 3), (1, 4, 2)], roof, [(-1.7, 0), (3.73, 0), (1.6, 1.6), (-1.7, 1.6), (3.73, 2.5)]),
      mesh_obj("side-roof", [(LEFT + 0.47, 3.8, 3.02), (LEFT + 0.47, -7.4, 3.02), (LEFT - 4, -7.4, 4.9), (LEFT - 4, 3.8, 4.9)], [(3, 2, 1, 0)], roof, [(3.8, 0), (-7.4, 0), (-7.4, 2.2), (3.8, 2.2)]))


def room_shells():
    """The lit rooms: behind the door, behind the wing's window and behind the side window."""
    v = lambda *o: tag(list(o), part="vista")
    wall = mat("by-room", (1, 1, 1), 0.95, image=tex.plaster((0.485, 0.452, 0.438), 74, 0.06))
    floor = mat("by-floor", (1, 1, 1), 0.5, image=tex.planks((0.34, 0.27, 0.235), 9))
    q = lambda n, m, *c: v(mesh_obj(n, list(c), [(0, 1, 2, 3)], m, [(0, 0), (2, 0), (2, 2), (0, 2)]))
    # behind the door
    x0, x1, y0, y1, H = -3.6, -1.36, DOOR + 0.06, DOOR + 2.95, 2.6
    q("dr-floor", floor, (x0, y0, 0.03), (x1, y0, 0.03), (x1, y1, 0.03), (x0, y1, 0.03)); q("dr-ceil", wall, (x0, y1, H), (x1, y1, H), (x1, y0, H), (x0, y0, H))
    q("dr-back", wall, (x0, y1, 0), (x1, y1, 0), (x1, y1, H), (x0, y1, H)); q("dr-left", wall, (x0, y0, 0), (x0, y1, 0), (x0, y1, H), (x0, y0, H)); q("dr-right", wall, (x1, y1, 0), (x1, y0, 0), (x1, y0, H), (x1, y1, H))
    pale = mat("by-chaise", (1, 1, 1), 0.95, image=tex.linen((0.405, 0.370, 0.355), 75, amount=0.10))
    leg = mat("by-leg", (0.16, 0.12, 0.10), 0.6)
    cx, cy = -1.86, DOOR + 2.0
    v(box("chaise", (0.95, 0.75, 0.20), (cx, cy, 0.20), pale, 0.05, 4, base=True), box("chaise-back", (0.90, 0.18, 0.42), (cx, cy + 0.32, 0.30), pale, 0.07, 4, base=True), box("chaise-arm", (0.16, 0.75, 0.46), (cx + 0.42, cy, 0.22), pale, 0.06, 4, base=True),
      *[box("chaise-leg", (0.035, 0.035, 0.20), (cx + a, cy + b, 0.03), leg, base=True) for a in (-0.40, 0.42) for b in (-0.32, 0.32)])
    dark = mat("by-pillow", (1, 1, 1), 0.95, image=tex.linen((0.17, 0.165, 0.19), 76))
    for i, (x, m, a) in enumerate(((cx - 0.24, pale, 12), (cx + 0.10, dark, -8))):
        v(G.tilt(pillow(f"by-pillow{i}", 0.36, 0.30, 0.9, m, 160 + i, res=10), (x, cy + 0.14, 0.52), (66, 0, a)))
    # side table with the lamp, a stool with a plant
    tx, ty = -2.46, DOOR + 2.15
    v(box("lamp-table", (0.42, 0.42, 0.04), (tx + 0.05, ty, 0.62), pale, 0.006, base=True), *[box("lamp-table-leg", (0.035, 0.035, 0.6), (tx + 0.05 + a, ty + b, 0.03), pale, base=True) for a in (-0.17, 0.17) for b in (-0.17, 0.17)])
    v(tube("lamp-stem", [(tx, ty, 0.66), (tx, ty, 0.90)], 0.012, leg))
    s = v(lathe("lamp-shade", [(.11, 0), (.075, .16)], (tx, ty, 0.88), mat("by-shade", (0.9, 0.78, 0.66), 0.9, emit=(1.0, 0.87, 0.74), emit_strength=1.25, double=True), 24)); tag(s, light="none", nolight=1); s[0].visible_shadow = False
    point("dr-lamp", (tx, ty - 0.05, 1.02), G.INDOORS, 27, 0.08)
    v(tube("arc-lamp", [(tx + 0.22, ty + 0.3, 0.05), (tx + 0.22, ty + 0.3, 1.20), (tx + 0.24, ty + 0.3, 1.22), (tx + 0.62, ty + 0.35, 1.42)], 0.006, leg, smooth_path=False))
    v(box("stool", (0.30, 0.26, 0.03), (-2.55, DOOR + 0.62, 0.50), leg, 0.005, base=True), *[box("stool-leg", (0.025, 0.025, 0.48), (-2.55 + a, DOOR + 0.62 + b, 0.03), leg, base=True) for a in (-0.12, 0.12) for b in (-0.10, 0.10)])
    v(*move(P.vase_stems(0.30, 401, 0.2), (-2.55, DOOR + 0.62, 0.53)))
    v(*move(picture(0.60, 1.16, seed=81, mount=0.0, frame=0.012, image=tex.abstract(81, 512, 990, (0.34, 0.30, 0.29), (0.60, 0.54, 0.51))), (-1.66, y1 - 0.03, 1.72)))
    area("dr-up", (-2.4, DOOR + 1.4, 1.0), (-2.4, DOOR + 1.5, 3), (1.0, 0.83, 0.70), 9, (1.6, 1.8)); area("dr-fill", (-2.4, DOOR + 1.4, 2.5), (-2.4, DOOR + 1.45, 0), (1.0, 0.83, 0.70), 12, (1.6, 2))
    # behind the wing's window
    x0, x1, y0, y1 = -1.2, 3.0, WING + 0.07, WING + 3.2
    q("wr-floor", floor, (x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)); q("wr-ceil", wall, (x0, y1, 2.5), (x1, y1, 2.5), (x1, y0, 2.5), (x0, y0, 2.5))
    q("wr-back", wall, (x0, y1, 0), (x1, y1, 0), (x1, y1, 2.5), (x0, y1, 2.5)); q("wr-right", wall, (x1, y1, 0), (x1, y0, 0), (x1, y0, 2.5), (x1, y1, 2.5)); q("wr-left", wall, (x0, y0, 0), (x0, y1, 0), (x0, y1, 2.5), (x0, y0, 2.5))
    cur = mat("by-curtain", (1, 1, 1), 0.95, emit=(0.86, 0.69, 0.56), emit_strength=0.44, image=tex.linen((0.56, 0.48, 0.45), 77, amount=0.08), double=True)
    for x, wd, sd in ((0.38, 0.40, 3), (1.10, 0.24, 5), (1.98, 0.42, 4)):
        v(*move([curtain(wd, 2.3, cur, folds=5, depth=0.045, seed=sd, res=6)], (x, WING + 0.20, 0.02)))
    @tex.cached
    def garden_in_pane(w=128, h=256):
        """What the pane mirrors: a cool window with bars, its rim lost in the glass."""
        x, y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(-1, 1, h))
        a = np.clip((1 - np.abs(x)) / 0.18, 0, 1) * np.clip((1 - np.abs(y)) / 0.12, 0, 1) * 0.55
        bars = np.exp(-(np.minimum(np.abs(x + 0.2), np.abs(x - 0.45)) / 0.06) ** 2) + np.exp(-(np.abs(y + 0.62) / 0.03) ** 2)
        img = np.zeros((h, w, 4)); img[..., :3] = np.array([0.40, 0.385, 0.41]) * (1 - 0.35 * np.clip(bars, 0, 1))[..., None]; img[..., 3] = a
        return Image.fromarray((img * 255).astype(np.uint8), "RGBA")
    pane = mesh_obj("pane-mirror", [EYE.far(558, 378, 10.42), EYE.far(597, 378, 10.42), EYE.far(597, 300, 10.42), EYE.far(558, 300, 10.42)], [(0, 1, 2, 3)], mat("pane-mirror", (1, 1, 1), 0.8, image=garden_in_pane(), alpha_image=True), [(0, 0), (1, 0), (1, 1), (0, 1)])
    v(tag(pane, light="none"))
    wood = mat("by-dining", (0.17, 0.13, 0.115), 0.6)
    lift = 0.22                                             # the painter saw the table higher than a table stands
    v(box("dining-top", (1.9, 0.8, 0.05), (1.0, WING + 1.7, 0.70 + lift), wood, 0.01, base=True), box("dining-leg", (0.5, 0.4, 0.7 + lift), (1.2, WING + 1.7, 0), wood, base=True),
      *[box("dining-chair", (0.40, 0.05, 0.40), (x, WING + 1.2, 0.60 + lift), wood, 0.04, 3, base=True) for x in (0.42, 0.95, 1.45)], *[box("dining-chair-leg", (0.05, 0.05, 0.62 + lift), (x + a, WING + 1.2, 0), wood, base=True) for x in (0.42, 0.95, 1.45) for a in (-0.16, 0.16)],
      *[lathe("dining-cup", [(0, 0), (.05, 0), (.06, .10), (0, .10)], (x, WING + 1.5, 0.75 + lift), mat("dining-cup", (0.62, 0.52, 0.45), 0.6), 14) for x in (0.70, 1.62)], box("cupboard", (0.7, 0.4, 1.4), (1.9, y1 - 0.25, 0), mat("by-cupboard", (0.36, 0.34, 0.36), 0.8), 0.01, base=True))
    area("wr-up", (0.9, WING + 1.6, 1.1), (0.9, WING + 1.7, 3), (1.0, 0.86, 0.75), 160, (3, 2)); area("wr-fill", (0.9, WING + 1.6, 2.4), (0.9, WING + 1.7, 0), G.INDOORS, 105, (3, 2))
    # behind the side window: sheer curtains with a blind over the near pane
    xb = LEFT - 1.6
    q("sr-back", wall, (xb, -5, 0), (xb, 1.6, 0), (xb, 1.6, 2.6), (xb, -5, 2.6)); q("sr-end", wall, (xb, 1.6, 0), (LEFT - 0.02, 1.6, 0), (LEFT - 0.02, 1.6, 2.6), (xb, 1.6, 2.6)); q("sr-near", wall, (LEFT - 0.02, -5, 0), (xb, -5, 0), (xb, -5, 2.6), (LEFT - 0.02, -5, 2.6))
    q("sr-ceil", wall, (xb, 1.6, 2.6), (LEFT - 0.02, 1.6, 2.6), (LEFT - 0.02, -5, 2.6), (xb, -5, 2.6)); q("sr-floor", floor, (xb, -5, 0), (LEFT - 0.02, -5, 0), (LEFT - 0.02, 1.6, 0), (xb, 1.6, 0))
    cur = mat("by-sheer", (1, 1, 1), 0.95, emit=(0.90, 0.72, 0.58), emit_strength=0.64, image=tex.linen((0.56, 0.48, 0.45), 77, amount=0.08), double=True)
    for y, wd, sd in ((-1.42, 1.25, 8), (-3.0, 1.45, 10)):
        v(*move([curtain(wd, 2.1, cur, folds=7, depth=0.05, seed=sd, res=6)], (LEFT - 0.17, y, 0.15), 90))
    v(box("blind", (0.02, 1.0, 0.46), (LEFT - 0.08, -2.98, 1.68), mat("by-blind", (0.52, 0.45, 0.42), 0.9), base=True))
    area("sr-light", (LEFT - 1.0, -2.0, 1.6), (LEFT, -2.0, 1.4), G.INDOORS, 110, (3, 1.6))


def fence():
    """Frosted glass between dark posts, lit from the foot; a piece of paling fence closes the back."""
    @tex.cached
    def frost(seed=5, w=512, h=512):
        t = np.linspace(1, 0, h)[:, None]                       # 0 at the foot
        n = tex.fbm(h, w, 3, 4, 5, seed); s = tex.fbm(h, w, 1, 40, 3, seed + 1)
        k = np.clip(t * 1.05 + (n - 0.5) * 0.10, 0, 1)
        img = tex.ramp(k, [(0.0, (0.98, 0.84, 0.69)), (0.13, (0.90, 0.72, 0.58)), (0.38, (0.50, 0.41, 0.37)), (0.68, (0.325, 0.295, 0.305)), (1.0, (0.275, 0.26, 0.285))])
        return img * (1 + (s[..., None] - 0.5) * 0.05)
    glass = mat("frosted", (0.05, 0.05, 0.055), 0.6, emit="image", image=frost(), emit_strength=1.0)
    dark = mat("fence-dark", (0.15, 0.14, 0.155), 0.55, 0.2)
    ys = [3.62, 3.165, 1.775, 0.695, -0.42, -1.54, -2.66, -3.78, -4.95, -6.07, NEAR]
    out = []
    for a, b in zip(ys[1:], ys):
        c = [(FENCE, b, 0.15), (FENCE, a, 0.15), (FENCE, a, 1.215), (FENCE, b, 1.215)]
        o = mesh_obj("frosted-panel", c, [(0, 1, 2, 3)], glass, [(0, 0.004), (1, 0.004), (1, 0.994), (0, 0.994)])
        o.visible_diffuse = False
        out.append(tag(o, light="none"))
        area("fence-glow", (FENCE - 0.05, (a + b) / 2, 0.55), (FENCE - 0.35, (a + b) / 2, 0.0), (1.0, 0.80, 0.60), 7.5 * (b - a), (0.3, b - a))
    for y in ys:
        out.append(box("fence-post", (0.045, 0.036, 1.27), (FENCE - 0.02, y, 0), dark, 0.004, base=True))
    L = ys[0] - ys[-1]; m = (ys[0] + ys[-1]) / 2
    out += [box("fence-rail", (0.07, L, 0.05), (FENCE - 0.01, m, 1.205), dark, 0.005, base=True), box("fence-plinth", (0.10, L, 0.13), (FENCE - 0.02, m, 0), dark, 0.008, base=True),
            box("fence-shoe", (0.05, L, 0.03), (FENCE - 0.01, m, 0.125), dark, 0.004, base=True)]
    tag(out, part="vista")
    wood = mat("back-paling", (1, 1, 1), 0.85, image=G.boards((0.222, 0.174, 0.150), 32, 8, 1024, 1024, 6, 0.10, joints=False))
    y = 3.72; x0, x1 = 2.55, FENCE + 0.05
    vv = [(x0, y, 0), (x1, y, 0), (x1, y, 1.27), (x0, y, 1.27)]
    tag([mesh_obj("back-fence", vv, [(0, 1, 2, 3)], wood, [(p[0] / 1.0, p[2] / 2) for p in vv])], part="vista")


BARK = (0.215, 0.172, 0.150)

# The frangipani by the painter's drawing: control points in picture pixels, (x, y, metres nearer (-) or farther (+) than the
# trunk, thickness in pixels). A limb's first point lies inside the limb it leaves.
TREE = 6.43
LIMBS = (
    ((411, 512, 0, 40), (412, 470, 0, 36), (416, 432, 0, 34), (412, 395, 0, 34), (408, 362, 0, 30), (409, 335, 0, 24), (406, 300, .05, 21), (402, 262, .1, 19), (400, 215, .2, 17), (391, 175, .3, 14), (374, 138, .35, 12), (362, 100, .4, 10)),
    ((420, 415, 0, 26), (437, 382, -.02, 25), (455, 356, -.05, 23), (470, 333, -.08, 21), (482, 302, -.1, 18), (497, 268, -.1, 16), (513, 240, -.05, 14), (538, 216, 0, 13), (566, 188, .1, 11), (592, 164, .2, 9)),
    ((468, 338, -.08, 17), (490, 318, -.15, 16), (530, 290, -.25, 14), (570, 252, -.35, 13), (608, 227, -.4, 11), (640, 203, -.45, 10), (672, 160, -.5, 8), (712, 134, -.55, 7)),
    ((411, 350, 0, 18), (396, 318, -.1, 17), (380, 290, -.2, 16), (368, 262, -.3, 15), (350, 234, -.4, 14), (322, 207, -.5, 13), (294, 176, -.6, 11), (272, 146, -.7, 9)),
    ((411, 345, 0, 17), (423, 318, .1, 16), (438, 276, .2, 15), (450, 230, .25, 13), (459, 188, .3, 12), (463, 146, .35, 10), (468, 100, .4, 8)),
    ((404, 290, .05, 13), (396, 248, .25, 12), (374, 220, .4, 11), (357, 190, .5, 10), (348, 150, .6, 8)),
    ((368, 262, -.3, 11), (350, 232, -.1, 11), (340, 190, 0, 10), (334, 150, .1, 9), (314, 104, .2, 8)),
    ((402, 240, .1, 11), (409, 200, -.1, 10), (411, 160, -.2, 9), (420, 122, -.3, 8)),
    ((452, 222, .25, 10), (468, 195, .1, 10), (488, 170, 0, 9), (508, 146, -.1, 8)),
    ((514, 242, -.05, 11), (522, 208, .15, 10), (531, 172, .3, 9), (526, 130, .4, 8)),
    ((574, 250, -.35, 9), (578, 224, -.15, 9), (584, 196, 0, 8), (597, 150, .1, 7)),
    ((610, 226, -.4, 8), (640, 190, -.2, 8), (668, 140, 0, 7), (690, 92, .1, 6)),
    ((294, 176, -.6, 8), (262, 160, -.75, 8), (232, 132, -.85, 7)),
    ((566, 188, .1, 8), (600, 140, .3, 8), (622, 92, .4, 7)),
)
# rosettes of leaves: (x, y, metres nearer or farther, leaf length, how many)
CROWN = ((250, 122, -.75, .50, 13), (178, 128, -1.0, .46, 10), (176, 88, -.8, .46, 9), (228, 112, -.95, .52, 11), (290, 60, -.3, .48, 11), (205, 60, -.4, .48, 10), (330, 95, -.2, .46, 11), (345, 30, -.5, .5, 11), (270, 10, .1, .5, 11), (372, 88, .1, .46, 11),
         (420, 60, -.6, .48, 11), (400, 10, -.2, .5, 11), (478, 118, -.75, .42, 10), (468, 40, .2, .5, 11), (516, 84, -.55, .50, 12), (540, 20, -.3, .5, 11), (520, 125, .2, .44, 10), (585, 62, -.3, .48, 11), (598, 135, .1, .44, 10),
         (640, 28, -.5, .48, 11), (655, 110, -.2, .46, 11), (690, 66, -.3, .46, 11), (712, 128, -.7, .48, 14), (700, 14, .1, .48, 11), (742, 70, -.4, .40, 9), (610, 0, .4, .5, 11), (310, 128, .4, .45, 10), (430, 118, .5, .45, 10), (560, 100, .6, .46, 10),
         (660, 150, .3, .42, 9), (250, 70, .5, .48, 10))


def tree_at(px, py, off):
    return EYE.far(px, py, TREE + off)


def frangipani():
    """The tree the painting is about: every limb where it was drawn, a crown closed with big wet leaves."""
    wood, near, gold, back, high = (P.Greenery(i) for i in (411, 412, 415, 413, 414))
    for path in LIMBS:
        slim = 0.90 if path[0][3] > 30 else 0.64
        P.limb(wood, [(*tree_at(x, y, d), w / 2 / EYE.k * (TREE + d) * slim) for x, y, d, w in path], 0.10, 0.045, 10 if path[0][3] > 15 else 7, 0.012 if path[0][3] < 30 else 0.004)
    wood.mesh("frangipani-wood", mat("frangipani-bark", (1, 1, 1), 0.7, image=P.plate_sheet(BARK)))
    mid = Vector(tree_at(440, 215, 0))
    for i, (x, y, d, L, n) in enumerate(CROWN):
        t = Vector(tree_at(x, y, d)); size = L * (1.12 + 0.36 * near.r.random())
        P.rosette((gold if i % 5 in (1, 3) else near) if y > 72 else high, t, (t - mid) * Vector((1, 1, 0.5)) + Vector((0, 0, .12)), int(n * 1.20), size, size * 0.27, -0.75, 1.0, 0.62, 6, "paddle")
    r = back.r
    for i in range(74):                                    # the far side and the top, dark, closing the crown against the sky
        x = 185 + 545 * (i * 0.618 % 1); y = -70 + (235 - 60 * abs(x - 460) / 270) * r.random() ** 0.95
        d = 0.35 + 1.1 * r.random()
        t = Vector(tree_at(x, y, d))
        P.rosette(back, t, (t - mid) * Vector((1, 1, 0.6)) + Vector((0, 0, .15)), 10, 0.58, 0.15, -0.7, 1.0, 0.7, seg=3)
    sheet = lambda name, *a: mat(name, (1, 1, 1), 0.95, image=P.paddle_sheet(*a), double=True)
    near.mesh("frangipani-leaves", sheet("frangipani-leaf", (0.196, 0.206, 0.124), (0.44, 0.40, 0.20), (0.66, 0.57, 0.34), 14))
    gold.mesh("frangipani-olive", sheet("frangipani-olive", (0.262, 0.246, 0.130), (0.50, 0.44, 0.21), (0.76, 0.64, 0.38), 16, 5))
    high.mesh("frangipani-top", sheet("frangipani-high", (0.164, 0.180, 0.150), (0.31, 0.31, 0.20), (0.44, 0.44, 0.40), 10, 4))
    back.mesh("frangipani-back", sheet("frangipani-dark", (0.140, 0.148, 0.120), (0.23, 0.23, 0.16), (0.26, 0.25, 0.20), 4, 3))
    petal = mat("petal-bright", (1, 1, 1), 0.7, image=P.petal_sheet(), emit="image", emit_strength=0.16, double=True)
    at = Vector(VIEW["at"])
    for i, (px, py, d, size) in enumerate(((466, 88, -.95, .150), (490, 100, -1.05, .165), (757, 110, -.95, .120), (786, 111, -1.0, .130), (784, 134, -1.02, .135))):
        p = Vector(tree_at(px, py, d)); to = (at - p).normalized()
        o = P.frangipani_flower(size, i, petal, 6, 10)
        o.rotation_euler = (to + Vector(r.normal(0, 0.22, 3)) + Vector((0, 0, 0.1))).to_track_quat("Z", "Y").to_euler()
        o.location = p


def garden():
    v = lambda o: tag([x for x in o if x], part="vista")
    frangipani()
    strap = lambda c, e, s=0.5: mat(f"strap-{c}", (1, 1, 1), 0.7, image=P.strap_sheet(c, e, s), double=True)
    # round the foot of the tree
    g, lit = P.Greenery(420), P.Greenery(421)
    for i, (px, py, h, n) in enumerate(((345, 528, 0.36, 40), (392, 548, 0.34, 44), (445, 552, 0.34, 44), (486, 536, 0.34, 40), (370, 506, 0.44, 34), (448, 508, 0.48, 40), (482, 510, 0.42, 34), (415, 530, 0.38, 34), (345, 505, 0.38, 26))):
        x, y, _ = EYE.floor(px, py); x = max(x, EDGE + 0.14)
        P.tongues(g, x, y, h, n, 0.040, 0.32); P.tongues(lit, x, y, h * 1.08, n // 3, 0.040, 0.32)
        if i % 2:
            P.straps(g, x, y, h, 0.34, 16, 0.040, 0.5)
    g.mesh("tree-bed", strap((0.120, 0.128, 0.088), (0.70, 0.62, 0.40), 0.5)); lit.mesh("tree-bed-lit", strap((0.215, 0.205, 0.122), (0.95, 0.82, 0.55), 1.0))
    # along the house: a dark clump by the door, lit ones under the window's far end, low leaves up to the wall, the painter's own
    # shoulder-high one out of focus
    g, lit = P.Greenery(430), P.Greenery(431)
    for i in range(17):
        y = 1.85 - i * 0.27; tall = float(np.interp(y, (-2.5, -0.6, 1.8), (0.44, 0.52, 0.66)))
        P.tongues(g, -2.93 + 0.05 * (i % 2), y, tall, 34, 0.048, 0.18, 0.9, (i * 2.4) % 6.283 if i % 3 else 0.0)
        if i % 2:
            P.straps(g, -2.93, y, tall * 0.95, 0.20, 18, 0.040, 0.7)
        P.tongues(g, -2.94, y + 0.12, tall * 0.62, 14, 0.055, 0.16)
        if -1.6 < y < 0.35:
            P.tongues(lit, -2.92, y, tall * 0.92, 20, 0.048, 0.18, 1.1, -0.4)
    g.mesh("house-bed", strap((0.108, 0.120, 0.086), (0.46, 0.44, 0.30), 0.35)); lit.mesh("house-bed-lit", strap((0.250, 0.232, 0.132), (0.98, 0.84, 0.56), 1.0))
    g, lit = P.Greenery(441), P.Greenery(442)
    for x, y, h, n in ((-2.94, -1.75, 0.58, 30), (-2.94, -2.15, 0.60, 34), (-2.93, -2.50, 0.58, 34), (-2.90, -2.75, 0.50, 36), (-2.88, -3.15, 0.42, 36), (-2.88, -3.55, 0.38, 30), (-2.90, -4.1, 0.34, 26)):
        P.tongues(g, x, y, h, n, 0.054, 0.26, 1.0); P.tongues(lit, x + 0.04, y, h * 1.05, 6, 0.056, 0.26, 1.0, 0.0)
    G.blurred([g.mesh("shoulder-bed", strap((0.080, 0.098, 0.082), (0.20, 0.21, 0.16), 0.1)), lit.mesh("shoulder-bed-lit", strap((0.165, 0.165, 0.102), (0.36, 0.33, 0.20), 0.1))], 0.9)
    area("under-crown", (-0.6, 0.2, 0.7), (-0.7, 0.4, 3.0), (1.0, 0.80, 0.58), 20, (3.0, 2.0))
    # the bed under the wing's window, a lamp hidden in it
    lit, deep, gold = (0.190, 0.195, 0.128), (0.105, 0.120, 0.086), (0.70, 0.64, 0.44)
    for i, (px, h, w, n, c, z) in enumerate(((585, 0.50, 0.8, 90, deep, 9.3), (650, 0.56, 0.9, 130, lit, 9.0), (712, 0.46, 0.8, 100, lit, 9.1), (770, 0.44, 0.9, 90, deep, 9.0), (812, 0.40, 0.6, 80, deep, 8.9), (722, 0.62, 0.95, 150, deep, 9.62), (765, 0.50, 0.75, 100, deep, 9.35), (700, 0.52, 0.7, 80, lit, 9.5), (520, 0.36, 0.7, 60, deep, 9.2),
                                             (480, 0.36, 0.7, 50, deep, 9.6), (722, 0.70, 0.60, 90, (0.095, 0.108, 0.080), 9.40), (740, 0.60, 0.8, 80, deep, 9.9), (610, 0.34, 0.8, 60, lit, 8.7), (690, 0.32, 0.8, 60, lit, 8.6), (790, 0.30, 0.8, 60, deep, 8.6))):
        c_ = EYE.far(px, 460, z)
        v(G.blurred(move(P.bush(h, w, n, 0.30, c, gold, 450 + i, 9, 0.44, 0.30, 4, sheet=2), (c_[0], c_[1], 0)), 0.6))
    g = P.Greenery(460)
    for px, z in ((355, 8.0), (460, 8.6)):
        c_ = EYE.far(px, 460, z); P.straps(g, c_[0], c_[1], 0.5, 0.42, 40, 0.05)
    v([g.mesh("wall-bed", strap((0.12, 0.14, 0.10), (0.22, 0.22, 0.15), 0.2))])
    disc = mat("bokeh", (0, 0, 0), 1.0, emit=(0.92, 0.80, 0.52), emit_strength=0.80, alpha=0.75); rr = np.random.default_rng(17); discs = []
    for i in range(34):                                     # lit leaf tips out of focus, round as the lens is
        px, py, s = (636 + 20 * rr.normal(), 436 + 13 * rr.normal(), 1.6 + 2.0 * rr.random()) if i < 24 else (560 + 260 * rr.random(), 430 + 20 * rr.random(), 1.0 + 1.6 * rr.random())
        k = 7.75; discs.append(mesh_obj("bokeh", [EYE.far(px + s * math.cos(q * math.pi / 6), py - s * math.sin(q * math.pi / 6), k) for q in range(12)], [tuple(range(12))], disc))
    discs = join(discs, "bokeh"); discs.visible_diffuse = discs.visible_shadow = False; v([tag(discs, light="none", nolight=1)])
    for px, z, w in ((642, 8.05, 110), (672, 8.05, 70), (600, 8.2, 26), (712, 8.05, 40), (790, 8.2, 24)):
        c_ = EYE.far(px, 460, z)
        spot("bed-light", (c_[0], c_[1] - 0.35, 0.55), (c_[0] + 0.02, c_[1] + 0.7, 0.30), (1.0, 0.88, 0.74), w * 0.85, 75, 1.0, 0.05)
    c_ = EYE.far(800, 440, 9.3)
    spot("paling-light", (c_[0], 3.3, 0.12), (c_[0], 3.8, 0.45), (1.0, 0.74, 0.50), 170, 110, 1.0, 0.05)
    # light under the frangipani, on its trunk and the leaves above; the house's window on its left side
    spot("tree-light", (-2.0, 0.75, 0.35), (-1.0, 0.65, 0.95), (1.0, 0.82, 0.62), 125, 62, 1.0, 0.05); spot("tree-light2", (-0.15, 0.55, 0.3), (-0.95, 0.65, 0.95), (1.0, 0.82, 0.62), 85, 62, 1.0, 0.05)
    spot("tree-bed-light", (-1.75, -0.55, 1.25), (-0.95, 0.3, 0.25), (1.0, 0.86, 0.66), 36, 70, 1.0, 0.1); spot("house-bed-light", (-2.35, -0.7, 1.35), (-2.75, -0.5, 0.40), (1.0, 0.88, 0.64), 150, 70, 1.0, 0.1)
    spot("window-side", (-2.75, -0.9, 1.7), (-1.7, 0.6, 2.2), (1.0, 0.82, 0.58), 60, 75, 1.0, 0.2)


def dew():
    """Drops catching the light on grass and leaves: tiny bright flecks turned to the painter."""
    r = np.random.default_rng(9)
    warm = mat("dew-warm", (0, 0, 0), 1.0, emit=(1.0, 0.88, 0.66), emit_strength=0.95); cool = mat("dew-cool", (0, 0, 0), 1.0, emit=(0.62, 0.66, 0.74), emit_strength=0.9)
    at = Vector((*AT, 0.90))
    groups = {"w": [], "c": []}
    for px, py, sx, sy, n, k in ((1075, 542, 55, 11, 70, "w"), (640, 540, 110, 40, 26, "w"), (900, 520, 160, 26, 36, "w"), (540, 590, 40, 25, 30, "w"), (840, 600, 100, 30, 90, "c"), (1000, 640, 120, 50, 40, "c"), (930, 600, 80, 22, 60, "c"), (330, 590, 60, 50, 24, "p"), (430, 640, 50, 40, 40, "p"), (250, 520, 40, 30, 14, "p")):
        for _ in range(n):
            x, y = px + r.normal() * sx, min(716, max(476, py + r.normal() * sy))
            p = EYE.floor(x, y, 0.040 if k == "p" else 0.035 + 0.03 * r.random())
            if (-2.5 < p[0] < EDGE) if k == "p" else (EDGE + 0.05 < p[0] < FENCE - 0.05):
                groups["c" if k == "c" or k == "p" and r.random() < 0.5 else "w"].append((Vector(p), 3.2 if k == "p" else 1.2, 1.0))
    for _ in range(60):                                     # drops running down the nearest pane
        q = EYE.wall(1165 + 115 * r.random() ** 0.7, 325 + 150 * r.random(), x=FENCE - 0.012)
        groups["w"].append((Vector(q), 0.7, 0.55))
    for k, m in (("w", warm), ("c", cool)):
        v, f = [], []
        for p, flat, big in groups[k]:                            # on the boards they lie along the grain, wider than high
            d = (at - p); s = d.length * 0.00055 * big * (0.35 + 1.3 * r.random() ** 2); d.normalize()
            a = d.cross(Vector((0, 0, 1))).normalized(); b = a.cross(d); n = len(v)
            v += [tuple(p + a * s * flat), tuple(p + b * s), tuple(p - a * s * flat), tuple(p - b * s)]; f.append((n + 3, n + 2, n + 1, n))
        o = mesh_obj("dew", v, f, m); o.data.materials[0].use_backface_culling = False
        o.visible_diffuse = o.visible_shadow = False
        tag(o, light="none", nolight=1)


def beyond():
    """What stands past the fence: big soft trees, the neighbours' roof, the low clouds."""
    v = lambda o: tag([x for x in o if x], part="vista")
    E = EYE
    hazy, dark = (0.165, 0.180, 0.200), (0.118, 0.128, 0.125)
    r1 = (560, -60, 1000, 340)
    E.hang("tree-middle", P.foliage(r1, ((800, 130, 62, 58), (800, 160, 60, 60), (775, 215, 95, 75), (850, 215, 58, 62), (840, 285, 95, 55), (790, 270, 80, 60), (700, 250, 110, 80)), (0.150, 0.165, 0.180), (0.225, 0.245, 0.25), 8, 1.6, 471, 1.0, 1.6, (((800, 340, 7), (806, 250, 5), (815, 150, 3)),), ((0.27, 0.28, 0.32), 0.35)), r1, 19)
    r2 = (560, 200, 1020, 350)
    E.hang("shrubs-behind", P.foliage(r2, ((738, 215, 34, 60), (752, 165, 26, 40), (725, 280, 60, 70), (770, 270, 40, 45), (800, 312, 60, 38), (870, 318, 55, 28), (690, 290, 70, 70), (930, 330, 60, 18)), dark, (0.33, 0.33, 0.20), 8, 1.1, 472, 1.0, 1.4), r2, 14)
    r3 = (960, -120, 2000, 330)
    warm = (0.80, 0.64, 0.42)
    E.hang("tree-right", P.foliage(r3, ((1215, 40, 130, 95), (1260, 90, 90, 90), (1190, 130, 80, 60), (1130, 105, 85, 65), (1050, 185, 62, 26), (1235, 160, 130, 80), (1130, 220, 70, 45), (1290, 250, 120, 55), (1380, 60, 160, 150), (1200, 255, 70, 38), (1090, 200, 70, 40), (1160, 170, 80, 50), (1290, 190, 90, 60),
                                              (1560, 90, 190, 160), (1520, 260, 200, 60), (1800, 100, 200, 150), (1750, 270, 220, 60)), (0.130, 0.140, 0.146), (0.245, 0.248, 0.220), 13, 1.35, 473, 1.0, 0.9,
                                       (((1156, 335, 15), (1155, 296, 12), (1148, 268, 8), (1118, 235, 5), (1100, 200, 3)), ((1156, 300, 10), (1163, 262, 8), (1172, 200, 6), (1200, 120, 4)), ((1165, 325, 10), (1190, 285, 7), (1215, 262, 5), (1260, 200, 4)), ((1530, 335, 16), (1535, 240, 10), (1560, 120, 6))),
                                       None, (0.30, 0.235, 0.19), glints=((1079, 288, 5, warm), (1262, 232, 3, warm), (1256, 266, 3.5, warm), (1206, 299, 4, (0.66, 0.55, 0.32)), (1238, 246, 2, warm), (1246, 282, 2.5, warm), (1230, 262, 2, warm), (1270, 296, 2.5, warm), (1140, 220, 3, (0.42, 0.42, 0.36)), (1284, 280, 6, warm), (1100, 250, 3, (0.5, 0.45, 0.3)))), r3, 12.2)
    r4 = (1000, 150, 1700, 330)
    E.hang("shrubs-right", P.foliage(r4, ((1215, 285, 70, 32), (1290, 262, 70, 48), (1100, 300, 40, 24), (1400, 270, 120, 50), (1560, 280, 130, 45)), (0.17, 0.165, 0.105), (0.50, 0.44, 0.25), 9, 0.7, 474, 1.0, 1.2), r4, 11.6)
    G.ground("past-fence", FENCE + 0.1, 62, -14, 62, mat("past-fence", (0.13, 0.135, 0.15), 1.0), -0.3, 12)
    roof, wall, pale, eave = G.flat("n-roof", (0.275, 0.285, 0.350)), G.flat("n-wall", (0.165, 0.165, 0.20)), G.flat("n-pale", (0.27, 0.265, 0.31)), G.flat("n-eave", (0.125, 0.125, 0.155))
    far = [E.shape("n-roof", [(896, 247), (1130, 231), (1130, 200), (1010, 193), (978, 196), (926, 221)], 30, roof), E.shape("n-eave", [(902, 262), (1130, 249), (1130, 231), (896, 247)], 29.8, eave),
           E.shape("n-wall", [(924, 330), (1130, 330), (1130, 248), (924, 260)], 29.9, wall), E.shape("n-beam", [(908, 276), (1130, 266), (1130, 260), (908, 270)], 29.6, pale)]
    for x, w in ((906, 7), (996, 9), (1046, 7)):              # the posts of the verandah
        far.append(E.shape("n-post", [(x, 330), (x + w, 330), (x + w, 256), (x, 258)], 29.5, pale))
    for x in (936, 960, 1016):
        far.append(E.shape("n-window", [(x, 330), (x + 15, 330), (x + 15, 285), (x, 286)], 29.8, eave))
    G.unlit(far)
    G.dome(G.dusk(12, (0.480, 0.492, 0.590), (0.49, 0.497, 0.595), (0.49, 0.49, 0.585), (0.72, 0.70, 0.79), 1.35, 0.50, dark=(0.27, 0.28, 0.35), glow_up=0.32, glow_size=(0.085, 0.15), glow_gain=1.2), 38, 150, low=2, high=34)


def laundry():
    """The end of the laundry behind the painter: its glazed door in the side wall, and what the pane shows of the room."""
    v = lambda *o: tag(list(o), part="vista", texel=0.35)
    wall, tile = mat("lr-wall", (1, 1, 1), 0.95, image=tex.plaster((0.50, 0.475, 0.465), 78, 0.05)), mat("lr-floor", (1, 1, 1), 0.6, image=tex.stone((0.30, 0.285, 0.29), (0.37, 0.35, 0.35), 79, 512, 0.5))
    x0, x1, y0, y1, H = LEFT - 2.0, LEFT - 0.05, NEAR + 0.05, -5.06, 2.5
    for name, m, c in (("lr-floor", tile, ((x0, y0, 0.02), (x1, y0, 0.02), (x1, y1, 0.02), (x0, y1, 0.02))), ("lr-ceil", wall, ((x0, y1, H), (x1, y1, H), (x1, y0, H), (x0, y0, H))), ("lr-back", wall, ((x0, y0, 0), (x0, y1, 0), (x0, y1, H), (x0, y0, H))),
                       ("lr-far", wall, ((x0, y1, 0), (x1, y1, 0), (x1, y1, H), (x0, y1, H))), ("lr-near", wall, ((x1, y0, 0), (x0, y0, 0), (x0, y0, H), (x1, y0, H)))):
        v(mesh_obj(name, list(c), [(0, 1, 2, 3)], m, [(0, 0), (1.5, 0), (1.5, 1.5), (0, 1.5)]))
    white, dark, steel = mat("lr-white", (0.60, 0.58, 0.58), 0.5), mat("lr-dark", (0.09, 0.09, 0.105), 0.3), mat("lr-steel", (0.42, 0.40, 0.41), 0.4)
    for y in (-6.62, -5.98):                              # washer and dryer against the back wall
        v(box("lr-machine", (0.60, 0.60, 0.85), (x0 + 0.32, y, 0.02), white, 0.015, base=True), *[lathe(n, [(0, 0), (r, 0), (r, d), (0, d)], (x0 + 0.62, y, 0.44), m, 24, rot=(0, 90, 0)) for n, r, d, m in (("lr-ring", 0.20, 0.03, steel), ("lr-drum", 0.16, 0.04, dark))], box("lr-panel", (0.01, 0.54, 0.09), (x0 + 0.622, y, 0.74), steel, base=True))
    v(box("lr-bench", (0.64, 2.05, 0.04), (x0 + 0.33, (y0 + y1) / 2, 0.88), mat("lr-bench", (0.34, 0.27, 0.23), 0.6), 0.006, base=True), box("lr-shelf", (0.28, 2.0, 0.03), (x0 + 0.15, (y0 + y1) / 2, 1.55), mat("lr-bench"), 0.004, base=True),
      *[box("lr-towels", (0.22, 0.30, 0.055), (x0 + 0.17, -6.7, 1.58 + i * 0.058), m, 0.02, 3, base=True) for i, m in enumerate((white, steel, white))], box("lr-basket", (0.24, 0.36, 0.20), (x0 + 0.17, -6.05, 1.58), mat("lr-basket", (0.40, 0.31, 0.24), 0.9), 0.03, 3, base=True))
    area("lr-light", ((x0 + x1) / 2, (y0 + y1) / 2, 2.4), ((x0 + x1) / 2, (y0 + y1) / 2, 0), G.INDOORS, 34, (1.2, 1.4)); area("lr-up", ((x0 + x1) / 2, (y0 + y1) / 2, 1.2), ((x0 + x1) / 2, (y0 + y1) / 2 + 0.1, 3), G.INDOORS, 12, (1.0, 1.2))
    # frame and leaf, hinged at the far side
    f = FRAME()
    v(*[box("laundry-frame", (0.12, 0.06, 2.12), (LEFT - 0.02, LAUNDRY + a * 0.45, 0), f, 0.004, base=True) for a in (-1, 1)], box("laundry-head", (0.12, 0.96, 0.07), (LEFT - 0.02, LAUNDRY, 2.06), f, 0.004, base=True), box("laundry-step", (0.34, 1.0, 0.05), (LEFT + 0.12, LAUNDRY, 0), mat("lr-step", (0.26, 0.25, 0.265), 0.9), 0.008, base=True))
    leaf = [box("laundry-stile", (0.045, 0.09, 2.0), (LEFT - 0.01, LAUNDRY + a * 0.37, 0.04), f, 0.004, base=True) for a in (-1, 1)] + [box("laundry-rail", (0.045, 0.66, h), (LEFT - 0.01, LAUNDRY, z), f, 0.004, base=True) for z, h in ((0.04, 0.70), (1.95, 0.09))]
    handle = tube("laundry-handle", [(LEFT + 0.012, LAUNDRY - 0.37, 1.02), (LEFT + 0.055, LAUNDRY - 0.37, 1.02), (LEFT + 0.055, LAUNDRY - 0.27, 1.02)], 0.009, steel, smooth_path=False)
    pane = mesh_obj("laundry-pane", [(LEFT - 0.01, LAUNDRY - 0.33, 0.74), (LEFT - 0.01, LAUNDRY + 0.33, 0.74), (LEFT - 0.01, LAUNDRY + 0.33, 1.95), (LEFT - 0.01, LAUNDRY - 0.33, 1.95)], [(0, 1, 2, 3)], G.window_glass(0.14))
    pane.visible_shadow = pane.visible_diffuse = False
    parts = [join(leaf, "laundry-leaf"), handle, pane]; v(*parts)
    movable(parts, "door-laundry", "hinge", (LEFT - 0.01, LAUNDRY + 0.42, 0), 1.45)
    way_out("laundry", (LEFT, LAUNDRY, 0), (-2.0, LAUNDRY), "door-laundry")
    G.wall_lamp((LEFT + 0.01, LAUNDRY - 0.68, 1.75), (1, 0), 5.0)


def around():
    """What closes the garden where the painter does not look: the fence behind him with the gates to the patio and the pool, a bed
    along it, trees beyond, and what there is to use."""
    board, wood = G.timber_mat((0.165, 0.138, 0.134), seed=12), G.timber_mat((0.185, 0.150, 0.142), seed=13)
    v = lambda o: tag(o, part="vista", texel=0.35)
    x = LEFT
    for name, gx in (("patio", -2.15), ("pool", 2.55)):
        v(G.fence_run((x, NEAR), (gx - 0.65, NEAR), 1.85, board)); x = gx + 0.65
        v(ghost(G.gate(1.18, 1.76, f"gate-{name}", (gx, NEAR, 0), 180, 1.4, wood)))
        way_out(name, (gx, NEAR, 0), (gx, NEAR + 1.4), f"gate-{name}")
        G.wall_lamp((gx + 0.92, NEAR + 0.03, 1.5), (0, 1), 5.0)
    v(G.fence_run((x, NEAR), (FENCE + 0.05, NEAR), 1.85, board))
    soil = mat("soil")
    G.ground("bed-near", -1.0, 1.7, NEAR, NEAR + 0.6, soil, 0.012, 0.7)
    dark, dim = (0.112, 0.125, 0.088), (0.36, 0.36, 0.24)
    for i in range(6):
        tag(move(P.bush(0.85 + 0.25 * (i % 2), 0.80, 100, 0.22, dark, dim, 480 + i, 9, 0.42, 0.40, 4), (-0.75 + i * 0.45, NEAR + 0.32, 0)), part="vista")
    for x, y, h in ((-1.6, NEAR - 1.5, 3.3), (1.4, NEAR - 1.6, 3.7), (4.6, NEAR - 1.2, 3.2), (6.0, -4.6, 3.4), (6.2, -7.2, 3.6)):
        tag(move(P.bush(h, 2.9, 150, 0.62, dark, dim, int(500 + x * 3), 9, 0.42, 0.40, 5), (x, y, 0)), part="vista")
    G.ground("round-near", -45, 62, -45, NEAR, mat("past-fence"), -0.05, 12)
    G.horizon((0.150, 0.150, 0.180), (0.21, 0.21, 0.235), 7, 46, 10, (-30, 59))
    usable("lamp", (-2.46, DOOR + 0.3, 1.0), (-2.05, DOOR - 0.5), name="door-light"); usable("flower", tree_at(478, 96, -1.0), (-0.75, -1.2), name="frangipani"); usable("puddle", (-0.1, -2.3, 0.0), (0.5, -1.5))
    usable("sit", (EDGE + 0.05, -0.75, 0.05), (EDGE - 0.4, -1.1), name="path-edge"); usable("lamp", (FENCE - 0.05, -1.0, 0.6), (FENCE - 0.8, -1.0), name="fence-light")


def build():
    ambient((1.12, 1.19, 1.22), 1.0)
    ground(); puddle(); house(); room_shells(); fence(); garden(); dew(); beyond(); laundry(); around()
    # lamplight falling out of door and windows
    spot("door-spill", (-2.1, DOOR + 1.6, 2.0), (-2.05, 0.2, 0.0), G.INDOORS, 340, 50, 0.6, 0.15)
    area("window-spill", (LEFT + 0.30, -2.1, 1.4), (-2.5, -1.4, 0.0), G.INDOORS, 14, (2.4, 1.2))
    for px, py, w in ((1085, 543, 330), (730, 507, 300), (900, 497, 190), (1040, 510, 170), (850, 540, 90), (560, 590, 60)):       # patches of lamplight on the grass
        c = EYE.floor(px, py)
        spot("lawn-patch", (c[0] + 0.7, c[1] + 0.7, 0.75), (c[0], c[1], 0), (1.0, 0.89, 0.70), w, 58, 1.0, 0.1)
    area("wing-spill", (1.2, WING - 0.12, 1.4), (1.4, 1.0, 0.0), G.INDOORS, 26, (1.8, 1.2))
    area("sky-light", (3.0, -2.0, 7.0), (0.6, 0, 0), (0.62, 0.62, 0.80), 110, (8, 8))
    for x, y, l, w, s in ((208, 505, 2.2, 0.26, 4.2), (212, 590, 1.2, 0.20, 2.4), (424, 640, 0.5, 0.05, 0.5), (408, 700, 0.4, 0.07, 0.5)):
        G.glint(EYE, x, y, l, w, strength=s)
    for x, y, l, w, s in ((446, 632, 0.45, 0.22, 3.4), (470, 655, 0.36, 0.26, 3.0), (498, 684, 0.32, 0.26, 2.6), (470, 694, 0.28, 0.24, 1.4)):       # the pale sky at the path's edge
        G.glint(EYE, x, y, l, w, strength=s, color=(0.66, 0.68, 0.86))
    someone("path", (-1.80, -0.90, 0.035), (-1.6, -3.0), "stand", ("path", "door", "standing", "rain", "arriving", "leaving"))
    someone("lawn", (0.75, -0.55, -0.03), (-1.0, -4.0), "talk", ("lawn", "grass", "talking", "chatting", "garden"))
    someone("by-the-fence", (2.35, 1.05, -0.03), (0.2, -2.5), "stand", ("fence", "night air", "looking out", "drink"))
    someone("frangipani", (0.25, 0.25, -0.03), (-0.6, -3.0), "talk", ("tree", "flowers", "frangipani", "picking"))
    G.people_lamps(((-1.4, -2.0, 2.5), 45, G.INDOORS), ((1.2, -3.0, 2.8), 55, G.INDOORS), ((3.2, -0.6, 0.6), 12, G.BULB), ((-2.1, 1.7, 1.9), 14, G.INDOORS))
    hero(**VIEW)
    return {"key": {"power": 1.7}, "fill": {"sky": "#b9adb4", "ground": "#5a4c4a", "power": 1.2}, "rain": RAIN, "waterLevel": 0.0, "probe": [0.0, 1.2, 0.0], "limits": {"yaw": 0.5, "left": 0.30, "up": 0.30, "down": 0.10}, "look": {"focus": [7.6, 11.5, 4.5], "brush": 0.2, "bloom": 0.42, "contrast": 1.05}}
