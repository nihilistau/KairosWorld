"""Things drawn for the main bathroom: terrazzo, the towel, the stool, the candle in its jar, steam, and the street all round the window."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import map_coordinates

from kw3d import tex
from kw3d.drawn import *
from kw3d.core import lathe, mat, mesh_obj, move, tag, tube
from kw3d.fixtures import loft, map_uv, street_night


@tex.cached
def terrazzo_strokes(color, size=2048, seed=8, joint=(0.74, 0.67, 0.64)):
    """Two by two terrazzo tiles, crisp: pale worms, many small dark chips with an edge to them, thin pale joints."""
    r = tex.rng(seed); c0 = np.asarray(color)
    base = np.clip(tex.tint(color, tex.fbm(size, size, 6, 6, 5, seed), 0.16), 0, 1)
    im = Image.fromarray((base * 255).astype(np.uint8)); d = ImageDraw.Draw(im)

    def chips(n, lo, hi, tones, flat, lip=False):
        for _ in range(n):
            x, y, s = r.random() * size, r.random() * size, lo + (hi - lo) * r.random() ** 2
            k = r.integers(5, 8); a = np.sort(r.random(k)) * 6.283; t = r.random() * 3.14
            q = np.stack([np.cos(a), np.sin(a) * (flat + (1 - flat) * r.random())], 1) * s * (.7 + .3 * r.random((k, 1)))
            q = q @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
            col = np.clip(c0 * tones[r.integers(len(tones))] * (.92 + .16 * r.random()), 0, 1)
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    if -40 < x + ox < size + 40 and -40 < y + oy < size + 40:
                        if lip:
                            d.polygon([(px + x + ox + 2, py + y + oy + 3) for px, py in q], fill=tuple(int(min(v * 1.45, 1) * 255) for v in c0))
                        d.polygon([(px + x + ox, py + y + oy) for px, py in q], fill=tuple(int(v * 255) for v in col))
    chips(3200, 9, 36, (.66, .78, .88, 1.18, 1.32, 1.50), .24)
    chips(2700, 8, 20, (.05, .09, .15, .26), .42, True)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255
    a = a.copy()
    for i in range(2):
        c = i * size // 2
        for off in range(-4, 4):
            a[(c + off) % size] = joint; a[:, (c + off) % size] = joint
    return a


# -- the towel ---------------------------------------------------------------------------------------------


@tex.cached
def terry_strokes(color, w=1024, h=2048, front=.52, bands=(.0735, .0880, .1025, .1170, .1315, .1460), seed=6):
    """The towel laid flat, its front half at the foot of the sheet (`front` of its height): thick loops drawn one by one, six woven
    bands above the hem (shares of the front, from below), a rolled edge."""
    r = tex.rng(seed); c = np.array(color)
    im = Image.new("RGB", (w, h), tuple(int(255 * v * .74) for v in c)); d = ImageDraw.Draw(im)
    for i in range(46000):
        x, y, s = r.random() * w, r.random() * h, r.uniform(2.2, 4.6); k = .66 + .62 * r.random() ** 1.3 * (.6 + .4 * i / 46000) + .05 * r.normal()
        d.ellipse((x - s, y - s * .8, x + s, y + s * .8), fill=tuple(int(255 * min(1, v * k * .72)) for v in c))
        d.ellipse((x - s * .75, y - s * .85, x + s * .55, y + s * .35), fill=tuple(int(255 * min(1, v * k)) for v in c))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float) / 255
    a *= (.90 + .20 * tex.fbm(h, h, 3, 9, 4, seed)[:, :w])[..., None]
    u, v = np.meshgrid(np.linspace(0, 1, w), (h - np.arange(h)) / (front * h))
    a *= 1 + np.exp(-((u + .05) / .42) ** 2 - ((v - .02) / .42) ** 2)[..., None] * np.array((.74, .54, .42))         # the candle, on its near corner
    hang = lambda at, wide: np.exp(-((u + .012 * np.sin(v * 5) - at) / wide) ** 2)                # how it hangs: a fold near the left edge, slack in the middle
    a *= (1 - .42 * hang(.115, .014) + .20 * hang(.150, .030) - .16 * hang(.36, .09) + .12 * hang(.74, .10) - .45 * hang(0, .012) - .45 * hang(1, .012))[..., None]
    H = front * h; y = (h - np.arange(h)) / H                         # up from the front hem
    k = np.ones(h)
    for b in bands:
        k *= 1 + .30 * np.exp(-((y - b - .0035) / .0026) ** 2) - .50 * np.exp(-((y - b + .0045) / .0022) ** 2)
    k *= 1 - .35 * np.exp(-((y - .012) / .003) ** 2) + .16 * np.exp(-((y - .004) / .004) ** 2)
    return a * k[:, None, None]


def towel(w=.445, front=.775, back=.69, r=.0145, thick=.013, seed=5, bands=(.0735, .0880, .1025, .1170, .1315, .1460)):
    """A thick bath towel over a rail along X at the origin, front toward -Y: soft upright folds, ridged bands, round edges, and its
    own drawn light, so nothing coloured lies on it."""
    rr = r + thick / 2 + .003; over = math.pi * rr; L = front + over + back
    ph = np.random.default_rng(seed).random(6) * 6.28
    nx, ny = 44, 150

    def mid(u, s):
        if s < front:
            y, z, drop, side = -rr, s - front, (front - s) / front, -1
        elif s < front + over:
            a = (s - front) / rr; y, z, drop, side = -math.cos(a) * rr, math.sin(a) * rr, 0, 0
        else:
            y, z, drop, side = rr, -(s - front - over), (s - front - over) / back, 1
        k = min(1, drop * 2.4)
        fold = .018 * math.sin(u * 8.6 + ph[0] + drop * .5) + .007 * math.sin(u * 19 + ph[1] - drop) + .004 * math.sin(drop * 6 + u * 3 + ph[2])
        y += (-abs(fold) if side < 0 else abs(fold) * .6) * k * (1 if side else 0)
        x = (u - .5) * w * (1 + .035 * drop - .022 * math.sin(min(1, drop * 1.6) * 3.14))
        if side > 0:
            x -= .034 * k                                   # the back half hangs a hand to the left, and shows
        if side < 0:
            y -= sum(.0042 * math.exp(-((s / front - b) / .0042) ** 2) for b in bands)
        return x, y, z + .004 * math.sin(u * 5 + ph[4]) * k

    def sheet(sign):
        def f(u, v):                                    # rows gather where the bands are
            s = L * (v if v > .30 else v ** 1.25 * .30 ** -.25)
            x, y, z = mid(u, s)
            edge = min(u, 1 - u) * w; e2 = min(s, L - s)
            t = thick / 2 * math.sqrt(max(0, 1 - (1 - min(1, edge / .010)) ** 2)) * math.sqrt(max(0, 1 - (1 - min(1, e2 / .010)) ** 2))
            a = min(max((s - front) / rr, 0), math.pi)
            return x, y - math.cos(a) * t * sign, z + math.sin(a) * t * sign
        vs, uv = [], []
        us = np.concatenate([[0, .004, .010, .020], np.linspace(.04, .96, nx - 7), [.98, .990, .996, 1]]); vv = np.concatenate([[0, .002, .005, .010], np.linspace(.016, .30, 74), np.linspace(.31, .99, ny - 82), [.995, .998, 1]])
        for v in vv:
            for u in us:
                s = L * (v if v > .30 else v ** 1.25 * .30 ** -.25)
                vs.append(f(u, v)); uv.append((u, s / front * .52 if s < front else .52 + (s - front) / (L - front) * .48))
        m, n = len(us), len(vv)
        fs = [(j * m + i, j * m + i + 1, (j + 1) * m + i + 1, (j + 1) * m + i) for j in range(n - 1) for i in range(m - 1)]
        return mesh_obj("towel", vs, fs if sign > 0 else [q[::-1] for q in fs], cloth, uv, True)
    cloth = mat("terry", (1, 1, 1), 1.0, image=terry_strokes((.395, .338, .342)), double=True)
    cloth.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    return [shaded(sheet(s), .26, [((-.75, -.5, .15), .14), ((.85, -.5, .2), .34), ((0, -.2, 1), .25)]) for s in (1, -1)]


# -- the stool ----------------------------------------------------------------------------------------------


@tex.cached
def walnut_strokes(color, w=1024, h=1024, seed=42, across=False):
    """Dark timber, its grain running up the sheet (or `across` it): fine lines that drift together and part, streaks of paler wood, a worn sheen."""
    n = max(w, h)
    a = tex.fbm(n, n, 3, 1, 3, seed)[:h, :w]; b = tex.fbm(n, n, 9, 1, 3, seed + 1)[:h, :w]
    x = np.linspace(0, 1, w)[None] + .07 * (a - .5) + .02 * (b - .5)
    wander = tex.fbm(n, n, 40, 1, 3, seed + 2); row = np.arange(h)[:, None] * np.ones((1, w))
    grain = map_coordinates(wander, [row, np.mod(x * n, n)], order=1, mode="wrap") - .5
    fine = tex.strokes(n, n, 9000, 220, 2, seed, math.pi / 2, .02)[:h, :w] - .5
    k = .80 + 1.05 * grain + .70 * fine + .55 * (b - .5)
    k = np.clip(k, .25, 1.6)
    return (k.T if across else k)[..., None] * np.array(color)


def stool(r=.184, h=.425, foot=.225, arches=(2,)):
    """A round-topped stool on four broad legs splayed wide at the foot, a deep crease between each, arched out at `arches`."""
    top = mat("stool-top", (1, 1, 1), 0.45, image=walnut_strokes((.365, .275, .230), seed=41))
    side = mat("stool-side", (1, 1, 1), 0.6, image=walnut_strokes((.31, .24, .20), across=True)); dark = mat("stool-dark", (.05, .04, .04), .9)
    t = .040; H = h - t
    disc = map_uv(lathe("stool-top", [(0, 0), (r - .010, 0), (r - .002, .004), (r, .012), (r, t - .010), (r - .003, t - .003), (r - .010, t), (0, t)], (0, 0, H), top, 72), 2.0)
    out = [disc, lathe("stool-core", [(.055, .16), (.10, .28), (.10, H)], (0, 0, 0), dark, 24)]
    for k in range(4):
        a = math.radians(45 + 90 * k); rings = []
        for z in np.concatenate([[0, .012], np.linspace(.04, .52, 13), [.65, .8, 1]]):
            ro = foot - (foot - .148) * z ** .8
            cut = math.sqrt(max(0.0, 1 - (z / .50) ** 2))
            lo, hi = (math.radians(45 - (3.0 + 2.2 * (1 - z)) - (15.0 if g in arches else 0) * cut) for g in ((k - 1) % 4, k))
            ri = .110 - .050 * min(1, z / .5); pts = []
            soft = .010 if z > 0 else .016                 # a round arris either side of the crease
            for q in np.linspace(-lo, hi, 17):
                bulge = math.cos(.62) / math.cos(q * .80); near = min(q + lo, hi - q) * ro
                rad = ro * bulge - soft * max(0, 1 - near / .014) ** 2 - (.004 if z == 0 else 0)
                pts.append((rad * math.cos(a + q), rad * math.sin(a + q), z * H))
            pts += [(ri * math.cos(a + q), ri * math.sin(a + q), z * H) for q in np.linspace(hi, -lo, 5)]
            rings.append(np.array(pts))
        out.append(map_uv(loft("stool-leg", rings, side, True, False, 60), 2.4, (k * .23, 0)))
    return out


# -- the candle ----------------------------------------------------------------------------------------------


@tex.cached
def wax_glow(h=256):
    """The candle from foot to rim: brown below, lit through near the wick."""
    t = np.linspace(1, 0, h)
    a = np.stack([np.interp(t, (0, .22, .55, .80, .93, 1), c) for c in ((.40, .50, .66, .84, .95, .98), (.285, .365, .50, .66, .80, .86), (.215, .28, .385, .52, .66, .72))], -1)
    return np.repeat(a[:, None], 8, 1)


def pillar(r=.046, h=.104):
    """The candle itself: a smooth pillar that keeps its own light, a hollow round the wick."""
    m = mat("candle-wax", (0, 0, 0), 0.7, emit="image", image=wax_glow(), emit_strength=1.0)
    prof = [(0, 0), (r * .985, 0), (r, .004), (r, h * .3), (r, h * .6), (r, h - .008), (r * .95, h - .001), (r * .86, h), (r * .60, h - .005), (.004, h - .007)]
    o = lathe("candle", prof, (0, 0, 0), m, 56)
    z = np.empty(len(o.data.loops), int); o.data.loops.foreach_get("vertex_index", z)
    co = np.array([v.co.z for v in o.data.vertices]); rad = np.array([math.hypot(v.co.x, v.co.y) for v in o.data.vertices])
    v = np.where(rad < r * .9, np.where(co > h * .5, .97, .02), co / h)
    l = o.data.uv_layers.get("UVMap") or o.data.uv_layers.new(name="UVMap")
    l.data.foreach_set("uv", np.stack([np.full(len(z), .5), np.clip(v[z], .01, .99)], 1).ravel())
    o.visible_shadow = False
    wick = tube("candle-wick", [(0, 0, h - .008), (.001, 0, h + .006)], .0012, mat("wick", (.06, .045, .04), .9), 6)
    return [tag(o, light="none"), wick]


def jar(r=.0625, h=.150, eye_way=(-.5, -.85)):
    """A thin glass round the candle: a clear wall, one even line for its lip and foot, its two sides as the painter sees them, a highlight."""
    g = lathe("clear-glass", [(r * .96, .001), (r, .006), (r, h)], (0, 0, 0), mat("jar-glass", (0.8, 0.82, 0.88), 0.06, alpha=0.05, fx="glass", double=True, rim=.30, rimtint="#a8927f"), 56)
    line = mat("glass-line", (0, 0, 0), 0.5, emit=(.52, .44, .385), emit_strength=1.0); lit = mat("glass-shine", (0, 0, 0), 0.5, emit=(.86, .72, .58), emit_strength=1.0)
    circle = lambda z, q: [(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 57)[:-1]]
    side = math.atan2(eye_way[1], eye_way[0])
    out = [tube("glass-lip", circle(h, r), .0011, line, 5, cyclic=True, res=1), tube("glass-foot", circle(.004, r * .98), .0010, line, 5, cyclic=True, res=1)]
    for a, m, w, z0, z1 in ((side + 1.55, line, .0009, .006, h), (side - 1.55, line, .0009, .006, h), (side - 1.02, lit, .0016, h * .30, h * .82), (side + 1.15, line, .0008, h * .2, h * .9)):
        out.append(tube("glass-streak", [(r * math.cos(a), r * math.sin(a), z0), (r * math.cos(a), r * math.sin(a), z1)], w, m, 5, False))
    for o in [g] + out:
        o.visible_shadow = o.visible_diffuse = False
    return [tag(g, light="none", fx="glass"), *tag(out, light="none")]


# -- the water ------------------------------------------------------------------------------------------------


@tex.cached
def ripple_strokes(rect, k=4, seed=4):
    """The light on the bath's water: long level strokes, broken where they cross, thicker toward the far end."""
    d = Drawing(rect, k); d.rgb[:] = (168, 166, 160); d.alpha[:] = 0
    r = np.random.default_rng(seed); x0, y0, x1, y1 = rect; thin, broad = [], []
    for _ in range(150):
        v = r.random(); y = y0 + 5 + (y1 - y0 - 10) * v; x = x0 + (x1 - x0) * r.random(); long = 14 + 46 * r.random()
        line = [(x + long * t, y - .052 * long * t + 1.1 * math.sin(t * 5 + v * 30) * r.random()) for t in np.linspace(0, 1, 9)]
        (broad if r.random() < .3 else thin).append(("line", line, .5 + .7 * r.random()))
    u, v = np.meshgrid(np.linspace(0, 1, d.w), np.linspace(0, 1, d.h))
    d.layer(thin, (176, 172, 166), .35, .42).layer(broad, (206, 198, 190), .3, .62)
    edge = np.clip(np.minimum(u, 1 - u) / .12, 0, 1) * np.clip(np.minimum(v, 1 - v) / .15, 0, 1)
    d.alpha *= edge[..., None]
    return d.picture(True, False)


def ripples(eye, tub, at, turn, z):
    """`ripple_strokes` on the water at height z of a `tub` that stands at `at`, turned by `turn` degrees."""
    a = math.radians(turn); q = tub.loop(z / tub.h, -.050, z=z + .003)
    q = np.stack([at[0] + q[:, 0] * math.cos(a) - q[:, 1] * math.sin(a), at[1] + q[:, 0] * math.sin(a) + q[:, 1] * math.cos(a), q[:, 2]], 1)
    s = eye.see(q); x0, y0 = np.floor(s.min(0)).astype(int); x1, y1 = np.ceil(s.max(0)).astype(int)
    m = mat("bath-ripples", (1, 1, 1), 1.0, image=ripple_strokes((int(x0), int(y0), int(x1), int(y1))), alpha_image=True, double=True)
    uv = np.stack([(s[:, 0] - x0) / (x1 - x0), 1 - (s[:, 1] - y0) / (y1 - y0)], 1)
    o = mesh_obj("bath-ripples", [tuple(p) for p in q], [tuple(range(len(q)))], m, uv)
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none")


def overflow(at, turn=0.0, w=.094, h=.017):
    """The slot under the bath's rim, on a side that faces -Y: a shallow lozenge in a fine pale outline."""
    r = h / 2; ends = [(s * (w / 2 - r) + r * math.sin(a) * s, 0, r * math.cos(a) * s) for s in (1, -1) for a in np.linspace(0, math.pi, 9)]
    out = [mesh_obj("overflow", [(x, -.004, z) for x, _, z in ends], [tuple(range(len(ends)))], mat("overflow", (.30, .27, .26), .5, double=True)),
           tube("overflow-rim", [(x, -.005, z) for x, _, z in ends], .0016, mat("overflow-rim", (.62, .57, .55), .4), 5, cyclic=True, res=1)]
    return move(tag(out, light="vertex", given=.62), at, turn)


# -- brass ---------------------------------------------------------------------------------------------------------


@tex.cached
def brass_polish(size=256):
    """A polished round tube by the way it faces the eye: black-brown sides, a soft bronze belly, one hard bright line, a second faint one."""
    y, x = np.mgrid[1:-1:size * 1j, -1:1:size * 1j]
    lobe = lambda q, c, w: np.exp(-((q - c) / w) ** 2)
    up = 1 - np.clip(np.abs(y) * 1.3, 0, 1); level = 1 - np.clip(np.abs(x) * 1.2, 0, 1)
    c = np.ones((size, size, 1)) * (.105, .083, .070)
    for k, col in ((lobe(x, .30, .36) * up, (.20, .150, .110)), (lobe(x, .44, .085) * up, (.52, .435, .355)), (lobe(x, -.55, .11) * up, (.17, .14, .115)), (lobe(y, .50, .10) * level, (.50, .43, .36)), (lobe(y, .1, .30) * level, (.13, .10, .078))):
        c = c + k[..., None] * np.array(col)
    return c * np.clip((1.02 - np.sqrt(x * x + y * y)) / .16, .30, 1)[..., None]


# -- outside --------------------------------------------------------------------------------------------------------


@tex.cached
def street_strokes(rect, scale=1.2):
    """`street_night` with its lamp posts drawn dark before the lights, and a breath of mist round each lamp."""
    a = np.asarray(Image.open(street_night(rect, scale)).convert("RGB"), float) / 255
    h, w = a.shape[:2]; k = w / (rect[2] - rect[0]); x0, y0 = rect[:2]
    glow = np.zeros((h, w)); yy, xx = np.mgrid[0:h, 0:w]
    lamps = ((994, 267, 1.0), (1165, 267, .9), (1440, 262, .9))
    for x, y, q in lamps:
        d = np.hypot((xx - (x - x0) * k), (yy - (y - y0) * k)) / k
        glow += q * (.34 * np.exp(-(d / 34) ** 1.2) + .75 * np.exp(-(d / 9) ** 2))
    post = Image.new("L", (w, h)); d = ImageDraw.Draw(post)
    for x, y, _ in lamps:
        d.rectangle(((x - 2.2 - x0) * k, (y + 5 - y0) * k, (x + 2.2 - x0) * k, (y + 94 - y0) * k), fill=255); d.rectangle(((x - 5 - x0) * k, (y + 3 - y0) * k, (x + 5 - x0) * k, (y + 9 - y0) * k), fill=230)
    p = np.asarray(post.filter(ImageFilter.GaussianBlur(1.1)), float)[..., None] / 255
    a = a * (1 - p * .85) + np.array((.05, .045, .06)) * p * .85
    a = a + glow[..., None] * np.array((1, .74, .54))
    near = np.clip((yy / k + y0 - 505) / 95, 0, 1)[..., None]              # below what he saw, plain wet ground
    grit = .85 + .3 * tex.fbm(1024, 1024, 24, 60, 4, 5)[np.minimum(yy, 1023), xx % 1024][..., None]
    return np.clip(a * (1 - near * .9) + np.array((.115, .108, .140)) * grit * near * .9, 0, 1)
