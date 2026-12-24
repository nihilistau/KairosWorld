"""What the bedrooms look out on, drawn (never photographed) at night in the rain.

A view is drawn in the painting's own pixels and hung on a card that covers exactly those pixels
from where the painter stood, so everything lands where the painting has it."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from kw3d import tex
from kw3d.bedding import Eye
from kw3d.core import mat, mesh_obj, tag


def card(hero, rect, dist, image, name="outlook", strength=1.0, wing=0.0):
    """Hang `image` so that it fills the pixel rectangle (x0, y0, x1, y1) of the 1280x720 painting,
    `dist` metres in front of a painter at `hero` = (at, look, fov, shift). `wing` carries it on to the
    right, mirrored, by that share of its width, for when the camera swings round and sees further."""
    eye = Eye(hero)
    p = lambda x, y: eye.at + eye.ray(x, y) * dist
    x0, y0, x1, y1 = rect
    far = mat(f"{name}-haze", (0, 0, 0), 1.0, emit="image", image=haze(image), emit_strength=strength)
    q = lambda x, y: eye.at + eye.ray(x, y) * dist * 1.6
    wide, tall = (x1 - x0) * 1.1, (y1 - y0) * .8          # the same light carried on past the picture's edges
    big = mesh_obj(f"{name}-haze", [q(x0 - wide, y1 + tall), q(x1 + wide, y1 + tall), q(x1 + wide, y0 - tall), q(x0 - wide, y0 - tall)], [(0, 1, 2, 3)], far,
                   [(0, 0), (1, 0), (1, 1), (0, 1)])
    m = mat(f"{name}-picture", (0, 0, 0), 1.0, emit="image", image=image, emit_strength=strength)
    o = mesh_obj(name, [p(x0, y1), p(x1, y1), p(x1, y0), p(x0, y0)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    out = [o, big]
    if wing:
        x2, u = x1 + (x1 - x0) * wing, 1 - wing
        out.append(mesh_obj(f"{name}-wing", [p(x1, y1), p(x2, y1), p(x2, y0), p(x1, y0)], [(0, 1, 2, 3)], m, [(1, 0), (u, 0), (u, 1), (1, 1)]))
    for a in out:
        a.visible_diffuse = a.visible_shadow = False
    return tag(out, light="none", part="vista", fx="backdrop")


def round_card(hero, rect, dist, pieces, straight, name="outlook", strength=1.0, step=60, foot=None):
    """A drawing hung all round, for a window people can walk up to. Up to pixel x = `straight` it stands where card() would
    show it, bent to a drum of radius `dist` round the painter; past that every pixel turns the same angle, so a wide `rect`
    goes on round behind him. `pieces` = [(x0, x1, picture)] side by side; a lid in the colour of the top row closes it. `foot`: the height it stands on, cut off below."""
    eye = Eye(hero); o0 = np.array(eye.at, float)

    def at(x, y):
        s = min(x, straight); d = np.array(eye.ray(s, y), float); flat = math.hypot(d[0], d[1])
        px = 1280 * 9 / 16 * eye.k; t = (straight - 640) / px
        a = -max(0, x - straight) / px / (1 + t * t)
        c, q = math.cos(a), math.sin(a)
        return o0 + np.array([d[0] * c - d[1] * q, d[0] * q + d[1] * c, d[2]]) / flat * dist
    out = []
    for i, (x0, x1, image) in enumerate(pieces):
        m = mat(f"{name}-picture{i}", (0, 0, 0), 1.0, emit="image", image=image, emit_strength=strength)
        n = max(1, round((x1 - x0) / step)); v, uv, fc = [], [], []
        for j in range(n + 1):
            x = x0 + (x1 - x0) * j / n; u = .0005 + .999 * j / n
            low, high = at(x, rect[3]), at(x, rect[1]); v0 = .001
            if foot is not None:
                v0 = (foot - low[2]) / (high[2] - low[2]); low = low + (high - low) * v0
            mid = o0 + (high - o0) * (.25, .25, 1) + (0, 0, dist * .55)
            v += [low, high, mid]; uv += [(u, v0), (u, .999), (u, .999)]
        fc = [(j * 3 + k, j * 3 + 3 + k, j * 3 + 4 + k, j * 3 + 1 + k) for j in range(n) for k in (0, 1)]
        o = mesh_obj(f"{name}-{i}", v, fc, m, uv)
        o.visible_diffuse = o.visible_shadow = False
        out.append(o)
    return tag(out, light="none", part="vista", fx="backdrop")


def around(hero, rect, dist, image, scene, name="outlook", strength=1.0, side=2.42, seed=1, floor=-.9, high=9.0):
    """`card`, and the night carried on all the way round, for people who walk up to the window: a wing on each side with
    its own drawing (`beyond`: scene is "city", "street" or "garden"), sky above and ground right up to the wall at x =
    `side`, which is this room's window wall. `floor` is how deep the ground lies below the room's floor."""
    eye = Eye(hero)
    p = lambda x, y: eye.at + eye.ray(x, y) * dist
    x0, y0, x1, y1 = rect
    a, b, top, low = p(x0, y0), p(x1, y0), p(x0, y0).z, p(x0, y1).z
    ppm = (x1 - x0) / math.hypot(b.x - a.x, b.y - a.y)                       # the drawing's pixels per metre on the card
    ends = [(side - 1.5, eye.at.y + s * 16) for s in (1, -1)]                 # far up and down along the wall
    plan = [ends[0], (a.x, a.y), (b.x, b.y), ends[1]]
    span = [math.dist(q, r) for q, r in zip(plan, plan[1:])]
    pictures = [beyond(image, scene, "left", round(span[0] * ppm), y0, y1, seed), image, beyond(image, scene, "right", round(span[2] * ppm), y0, y1, seed + 1)]
    lid, ground = edges(tuple(pictures), "top"), edges(tuple(pictures), "bottom")
    glow = lambda n, im: mat(f"{name}-{n}", (0, 0, 0), 1.0, emit="image", image=im, emit_strength=strength)
    out = []
    for n, (q, r), im in zip(("left", "picture", "right"), zip(plan, plan[1:]), pictures):
        out.append(mesh_obj(name if n == "picture" else f"{name}-{n}", [(*q, low), (*r, low), (*r, top), (*q, top)], [(0, 1, 2, 3)], glow(n, im), [(0, 0), (1, 0), (1, 1), (0, 1)]))
    marks = np.concatenate([[0], np.cumsum(span)]) / sum(span)

    def rim(u):
        return np.array([np.interp(u, marks, [q[i] for q in plan]) for i in (0, 1)])
    us = np.unique(np.concatenate([np.linspace(0, 1, 40), marks]))
    k = np.array([(eye.at.x + side) / 2 + 1, eye.at.y])
    bowl = [(q, floor + (low - floor) * (1 - q) ** 6) for q in np.linspace(0, 1, 22)]          # round, for a crease would be inked
    for n, im, rings in (("sky", lid, [(0, top), (0, top + high * .55), (.55, top + high), (1, top + high)]), ("ground", ground, bowl)):
        v, uv = [], []
        for j, (q, z) in enumerate(rings):
            for u in us:
                w = rim(u)
                near = k if n == "sky" else np.array([side + .04, np.clip(w[1], -9, 9) * .7 + eye.at.y * .3])
                v.append((*(w * (1 - q) + near * q), z)); uv.append((u, 1 - j / (len(rings) - 1)))
        m = len(us)
        out.append(mesh_obj(f"{name}-{n}", v, [(j * m + i, j * m + i + 1, j * m + m + i + 1, j * m + m + i) for j in range(len(rings) - 1) for i in range(m - 1)], glow(n, im), uv))
    for o in out:
        o.visible_diffuse = o.visible_shadow = False
    return tag(out, light="none", part="vista", fx="backdrop")


@tex.cached
def edges(pictures, which, w=1024, h=192, seed=3):
    """What carries on from the `top` or `bottom` rows of pictures hung side by side: their colours, soon even, darker further
    off; the ground keeps a wet, level grain."""
    from scipy.ndimage import gaussian_filter
    ims = [np.asarray(Image.open(q).convert("RGB"), np.float32) / 255 for q in pictures]
    row = np.concatenate([(a[:6] if which == "top" else a[-6:]).mean(0) for a in ims])
    row = np.asarray(Image.fromarray((row[None] * 255).astype(np.uint8)).resize((w, 1), Image.BOX), np.float32)[0] / 255
    v = np.linspace(0, 1, h)[:, None, None]
    soft = np.stack([gaussian_filter(row, (s, 0), mode="nearest") for s in (0, 6, 30, 120)])
    at = np.clip(v[:, 0, 0] * 9, 0, 2.999); i = at.astype(int); f = (at - i)[:, None, None]
    a = soft[i] * (1 - f) + soft[i + 1] * f
    if which == "top":
        return a * (1 - .35 * v)
    g = tex.fbm(w, w, 14, 60, 4, seed)[:h] - .5
    return np.clip(a * (1 - .30 * v) * (1 + g[..., None] * .5 * np.clip(v * 6, 0, 1)), 0, 1)


@tex.cached
def beyond(image, scene, side, width, y0, y1, seed=1):
    """The drawing next to `image`, on its `side`: the same sky and ground, other houses. It starts as a reflection of the
    picture's edge and has left it behind after a hand's breadth."""
    from scipy.ndimage import gaussian_filter, gaussian_filter1d
    src = np.asarray(Image.open(image).convert("RGB"), np.float32) / 255
    s = Sheet((0, y0, width, y1), 1.0)
    src = np.asarray(Image.fromarray((src * 255).astype(np.uint8)).resize((round(src.shape[1] * s.h / src.shape[0]), s.h), Image.LANCZOS), np.float32) / 255
    if side == "left":
        src = src[:, ::-1]                                    # drawn as a right wing, turned round at the end
    r = np.random.default_rng(seed)
    rows = gaussian_filter1d(np.median(src[:, -240:], axis=1), 8, axis=0, mode="nearest")   # the light next door
    cloud = tex.fbm(2048, 2048, 7, 4, 5, seed + 11)
    cloud = np.asarray(Image.fromarray((cloud * 255).astype(np.uint8)).resize((s.w, s.h), Image.BICUBIC), np.float32) / 255 - .5
    s.a = rows[:, None] * (1 + cloud[..., None] * .55)
    mid = 318                                                 # where the far side of the ground lies in all the paintings
    warm = np.array((.72, .50, .345))
    xs = lambda step: np.arange(40, width + 60, step) + r.uniform(-.3, .3, len(np.arange(40, width + 60, step))) * step

    if scene == "city":
        for base, lo, hi, blur in (((.235, .235, .28), 150, 250, 5), ((.17, .17, .205), 110, 260, 3.5)):
            lots = [(x, r.uniform(lo, hi), r.uniform(40, 95), r.uniform(.9, 1.15)) for x in xs(78)]
            s.layer(lambda p: [p.rect(x, y, x + w, mid + 14, tuple(c * k for c in base)) for x, y, w, k in lots], blur)
            dots = [(x + r.uniform(8, w - 8), r.uniform(y + 10, mid - 10), r.uniform(1.6, 4.2), tuple(np.array(((.55, .60, .66), (.62, .47, .33), (.42, .47, .54))[r.integers(3)]) * r.uniform(.25, .8))) for x, y, w, _ in lots for _ in range(5)]
            s.light(lambda p: [p.dot(*q) for q in dots], 1.8, 7, .3, .8)
        cols = [(.62, .44, .30), (.66, .53, .40), (.50, .57, .64), (.62, .26, .42), (.62, .62, .66)]
        spots = [(r.uniform(40, width), r.uniform(mid - 66, mid + 6), r.uniform(3, 6.5), tuple(np.array(cols[r.integers(5)]) * r.uniform(.4, 1.1))) for _ in range(width // 13)]
        s.light(lambda p: [p.dot(x, y, q, c) for x, y, q, c in spots], 1.7, 9, .5, .95)
        s.light(lambda p: [p.rect(x, y, x + w, y + h, c) for x, y, w, h, c in ((width * .34, 150, 20, 84, (.30, .42, .56)), (width * .62, 120, 74, 30, (.27, .30, .38)), (width * .8, 190, 16, 60, (.50, .22, .38)))], 1.8, 9, .4, .9)
        s.ripples([(x, mid + 8, mid + 60, 9, tuple(.6 * v for v in c)) for x, y, q, c in spots[::3]], seed)
    else:
        dark = (.082, .086, .098)
        s.foliage([(x, 205 + 22 * math.sin(x * .013) + r.uniform(-12, 12), 52, 46) for x in xs(46)], (.125, .128, .155), 2.6, .8, seed, 2.0)
        s.layer(lambda p: p.rect(0, 236, width, mid + 6, (.095, .095, .11)), 3)
        lots = [(x, r.uniform(150, 210), r.uniform(196, 214), r.random()) for x in np.arange(120, width + 60, 330)]

        def houses(p):
            for x, w, y, k in lots:
                wall, roof, trim = tuple(c * (1 + .2 * k) for c in (.185, .172, .182)), (.12, .118, .14), (.29, .28, .32)
                if k > .45:                                   # a gable
                    p.poly([(x - 12, y + 8), (x + w * .5, y - 34), (x + w + 12, y + 8)], roof); p.line([(x - 12, y + 8), (x + w * .5, y - 34), (x + w + 12, y + 8)], trim, 3)
                else:
                    p.poly([(x - 14, y + 8), (x + 26, y - 20), (x + w - 26, y - 20), (x + w + 14, y + 8)], roof); p.line([(x - 14, y + 8), (x + w + 14, y + 8)], trim, 3)
                p.rect(x, y + 8, x + w, mid + 4, wall)
                for q in np.arange(y + 14, mid, 5.5):
                    p.line([(x, q), (x + w, q)], tuple(c * .9 for c in wall), .8)
                p.rect(x + w * .55, 262, x + w, 266, trim); p.rect(x + w * .97, 266, x + w, mid, trim)
        s.layer(houses, 1.0)

        def windows(p):
            for x, w, y, k in lots:
                for q, z, ww, hh, g in ((.12, 226, 24, 26, .75), (.62, 222, 30, 24, .5), (.14, 270, 34, 32, .9), (.68, 274, 26, 34, .7)):
                    if (q * 7 + k * 5) % 1 < .72:
                        X = x + w * q
                        p.rect(X, z, X + ww, z + hh, tuple(warm * g)); p.poly([(X, z), (X + ww * .4, z), (X + ww * .3, z + hh), (X, z + hh)], tuple(warm * g * 1.2))
                        p.rect(X + ww * .48, z, X + ww * .53, z + hh, (.15, .12, .11))
        s.light(windows, 1.2, 14, .7, 1.0)
        s.foliage([(x, 306 + r.uniform(-6, 4), 30, 18) for x in xs(38)], dark, 1.9, 1.1, seed + 3, 1.0)
        trees = [x for x in np.arange(300, width + 100, 330)]
        for i, x in enumerate(trees):
            y = r.uniform(150, 190)
            s.foliage([(x, y, 44, 38), (x - 34, y + 34, 36, 34), (x + 36, y + 30, 38, 36), (x, y + 62, 48, 34)], dark, 2.4, 1.05, seed + 7 + i, 1.2, trunk=(x, y + 60, x + 3, mid + 10, 7))
        if scene == "garden":                                 # a timber fence, lawn, lamps in the beds
            s.layer(lambda p: [p.rect(0, 262 + k * 5, width, 265.8 + k * 5, tuple(np.array((.215, .162, .142)) * r.uniform(.9, 1.1))) for k in range(10)], .6)
            s.foliage([(x, 312 + r.uniform(-5, 5), 26, 16) for x in xs(30)], dark, 1.5, 1.15, seed + 4, .6)
            lamps = xs(170)
            s.light(lambda p: [p.dot(x, 300, 3, (.9, .72, .48)) for x in lamps], .8, 16, .9, 1.0)
            s.foliage([(x, 330, 40, 9) for x in xs(28)], (.115, .135, .105), 1.6, 1.0, seed + 5, .8)
        else:                                                 # a verge, the wet road, a street lamp
            s.layer(lambda p: (p.rect(0, mid + 4, width, mid + 22, (.115, .13, .115)), p.rect(0, mid + 22, width, mid + 25, (.27, .265, .30))), 1.2)
            s.ripples([(x + w * q, mid + 30, mid + 86, 12, (.40, .31, .25)) for x, w, y, k in lots for q in (.2, .75)], seed)
            for x in np.arange(430, width, 640):
                s.layer(lambda p: (p.line([(x, mid + 30), (x, 146)], (.33, .32, .37), 4), p.line([(x, 147), (x - 6, 136), (x - 20, 128), (x - 42, 124)], (.33, .32, .37), 3.2)), .6)
                s.light(lambda p: p.dot(x - 48, 125, 8, (1, .93, .80), 3.6), .9, 13, 1.7, 1.0)
    seam = src[:, ::-1][:, :110]                              # the picture's last strip, mirrored
    k = (1 - np.clip((np.arange(seam.shape[1]) - 24) / 80, 0, 1)) ** 1.5
    s.a[:, :seam.shape[1]] = s.a[:, :seam.shape[1]] * (1 - k[None, :, None]) + seam * k[None, :, None]
    a = gaussian_filter(s.a, (.5, .5, 0))
    return np.clip(a[:, ::-1] if side == "left" else a, 0, 1)


@tex.cached
def haze(image):
    """A picture's light with nothing in it: its rows averaged, softened, held beyond top and bottom."""
    from scipy.ndimage import gaussian_filter1d
    a = np.asarray(Image.open(image).convert("RGB"), np.float32) / 255
    rows = gaussian_filter1d(a.mean(1), a.shape[0] / 14, axis=0, mode="nearest")
    n = 416                                                 # .8 above, the picture, .8 below
    at = np.clip((np.linspace(0, 2.6, n) - .8), 0, 1) * (len(rows) - 1)
    return np.repeat(rows[at.astype(int)][:, None], 32, 1)


class Sheet:
    """A drawing in painting pixels: paint in layers, each with its own softness."""

    def __init__(self, rect, scale=1.0):
        self.x0, self.y0, x1, y1 = rect
        self.k = scale
        self.w, self.h = round((x1 - self.x0) * scale), round((y1 - self.y0) * scale)
        self.a = np.zeros((self.h, self.w, 3), np.float32)
        self.yy = np.linspace(self.y0, y1, self.h)[:, None]
        self.xx = np.linspace(self.x0, x1, self.w)[None, :]

    def pt(self, x, y):
        return (x - self.x0) * self.k, (y - self.y0) * self.k

    def layer(self, draw, blur=0.0, add=False, gain=1.0):
        """draw(pen) with colours 0..1. Normal layers cover; `add` layers are light."""
        k = 2                                             # drawn at twice the size for clean edges
        im = Image.new("RGBA", (self.w * k, self.h * k), (0, 0, 0, 0))
        draw(Pen(self, ImageDraw.Draw(im), k))
        im = im.resize((self.w, self.h), Image.LANCZOS)
        q = np.asarray(im, np.float32) / 255
        rgb, al = q[..., :3] * q[..., 3:], q[..., 3:]
        if blur:
            from scipy.ndimage import gaussian_filter
            s = blur * self.k
            rgb = gaussian_filter(rgb, (s, s, 0)); al = gaussian_filter(al, (s, s, 0))
        if add:
            self.a = 1 - (1 - self.a) * (1 - np.clip(rgb * gain, 0, 1))
        else:
            self.a = self.a * (1 - al) + rgb
        return self

    def light(self, draw, tight=1.5, wide=16, halo=0.6, gain=1.0):
        """Something that glows: itself, then a halo."""
        self.layer(draw, wide, True, halo)
        return self.layer(draw, tight, True, gain)

    def sky(self, stops, cloud=0.35, seed=1, stretch=2.2):
        """Vertical colour stops [(y, colour)] stirred by streaky cloud."""
        n = max(self.w, self.h)
        c = tex.fbm(n, n, 5, 2, 5, seed)[:self.h, :self.w]
        c = c * .6 + tex.fbm(n, n, 9, 3, 4, seed + 5)[:self.h, :self.w] * .4
        base = np.stack([np.interp(self.yy[:, 0], [s[0] for s in stops], [s[1][i] for s in stops]) for i in range(3)], -1)[:, None, :]
        self.a = np.clip(base * (1 + (c[..., None] - .5) * 2 * cloud * stretch), 0, 1).astype(np.float32)
        return self

    def foliage(self, blobs, color, leaf=2.4, density=1.0, seed=1, blur=.6, lit=None, trunk=None):
        """Trees, hedges: leafy clumps [(x, y, rx, ry), ...]. `lit` = (x, y, reach, colour) picks out
        leaves near a lamp; `trunk` = (x0, y0, x1, y1, width)."""
        r = np.random.default_rng(seed)

        def go(p):
            if trunk:
                p.line([trunk[:2], trunk[2:4]], tuple(c * .8 for c in color), trunk[4])
            for x, y, rx, ry in blobs:
                p.dot(x, y, rx * .62, tuple(c * .92 for c in color), ry * .62)
                for _ in range(int(rx * ry * density * 1.5 / leaf)):
                    a = r.random() * 6.28
                    q = r.random() ** .5 * (1 + .16 * math.sin(a * 5 + x) + .12 * math.sin(a * 9 + y))
                    u, v = x + math.cos(a) * rx * q, y + math.sin(a) * ry * q
                    k = r.uniform(.65, 1.45) * (1.12 - .25 * (v - y) / ry)
                    c = np.array(color) * k
                    if lit:
                        c = c + np.array(lit[3]) * math.exp(-(math.hypot(u - lit[0], v - lit[1]) / lit[2]) ** 2) * r.random()
                    s = leaf * r.uniform(.35, .85)
                    p.dot(u, v, s, tuple(c), s * r.uniform(.5, 1))
        return self.layer(go, blur)

    def mirror(self, y, y_end, strength=0.5, blur=(9, 2), squash=1.0, dark=0.35, mask=None):
        """Wet ground: below `y` the picture above it returns, smeared downward."""
        from scipy.ndimage import gaussian_filter
        g, e = int((y - self.y0) * self.k), min(self.h, int((y_end - self.y0) * self.k))
        rows = np.clip(g - (np.arange(g, e) - g) * squash, 0, self.h - 1).astype(int)
        r = gaussian_filter(self.a[rows], (blur[0] * self.k, blur[1] * self.k, 0))
        m = 1.0 if mask is None else mask[g:e, :, None]
        self.a[g:e] = self.a[g:e] * (1 - m) + m * np.clip(self.a[g:e] * dark + r * strength, 0, 1)
        return self

    def ripples(self, lamps, seed=1, step=3.4):
        """Lamps lying in a wet road: each (x, y0, y1, half width, colour) breaks into short level dashes that scatter
        and fade on the way down, over a faint soft glow."""
        r = np.random.default_rng(seed)
        dashes = []
        for x, y0, y1, w, c in lamps:
            y = y0
            while y < y1:
                q = (y - y0) / (y1 - y0)
                k = (1 - q) ** .7 * r.uniform(.25, 1.1)
                u, half = x + r.normal() * w * .28, w * r.uniform(.35, 1.0)
                dashes.append(([(u - half, y), (u - half * .3, y - .9), (u + half * .5, y - .7), (u + half, y + .3), (u + half * .2, y + 1.1), (u - half * .6, y + .9)], tuple(k * v for v in c)))
                y += step * r.uniform(.6, 1.5)
        self.layer(lambda p: [p.rect(x - w * .8, y0, x + w * .8, y0 + (y1 - y0) * .8, tuple(.34 * v for v in c)) for x, y0, y1, w, c in lamps], 7, True)
        return self.layer(lambda p: [p.poly(*d) for d in dashes], .9, True)

    def image(self, soft=0.0):
        a = self.a
        if soft:
            from scipy.ndimage import gaussian_filter
            a = gaussian_filter(a, (soft * self.k, soft * self.k, 0))
        return np.clip(a, 0, 1)


class Pen:
    """ImageDraw in painting pixels and 0..1 colours."""

    def __init__(self, sheet, d, k):
        self.s, self.d, self.k = sheet, d, k

    def _p(self, pts):
        return [tuple(c * self.k for c in self.s.pt(x, y)) for x, y in pts]

    @staticmethod
    def _c(c):
        return tuple(int(255 * min(1, max(0, v))) for v in c) + ((255,) if len(c) == 3 else ())

    def rect(self, x0, y0, x1, y1, c, r=0):
        a, b = self._p([(x0, y0), (x1, y1)])
        if r:
            self.d.rounded_rectangle([a, b], r * self.s.k * self.k, fill=self._c(c))
        else:
            self.d.rectangle([a, b], fill=self._c(c))

    def poly(self, pts, c):
        self.d.polygon(self._p(pts), fill=self._c(c))

    def line(self, pts, c, w=1.0):
        self.d.line(self._p(pts), fill=self._c(c), width=max(1, round(w * self.s.k * self.k)), joint="curve")

    def dot(self, x, y, r, c, ry=None):
        ry = ry or r
        self.d.ellipse(self._p([(x - r, y - ry), (x + r, y + ry)]), fill=self._c(c))

    def text(self, x, y, s, size, c):
        from PIL import ImageFont
        f = ImageFont.load_default(size=int(size * self.s.k * self.k))
        self.d.text(self._p([(x, y)])[0], s, font=f, fill=self._c(c), anchor="mm")


# -- master bedroom: the city --------------------------------------------------------------------------


@tex.cached
def city(rect, scale=1.0, seed=4):
    """The city out of focus behind wet glass: dim towers in haze, a pink neon sign, blue panels, amber traffic, all of it
    soft balls and bars of light with hot middles, returning as broken streaks on the wet street."""
    from scipy.ndimage import gaussian_filter
    s = Sheet(rect, scale)
    r = np.random.default_rng(seed)
    s.sky([(-300, (.15, .152, .18)), (10, (.205, .208, .246)), (60, (.236, .240, .284)), (120, (.274, .279, .326)), (185, (.330, .337, .388)), (240, (.305, .310, .356)), (300, (.295, .30, .345)), (600, (.20, .20, .24))], .13, seed, 1.5)
    # heavier cloud toward the top and right
    s.layer(lambda p: (p.dot(960, -10, 90, (.19, .20, .235), 26), p.dot(1190, 30, 110, (.17, .17, .205), 60), p.dot(1190, 110, 30, (.18, .175, .21), 80), p.dot(1340, 20, 160, (.18, .18, .215), 60)), 26)
    s.layer(lambda p: (p.dot(900, 128, 34, (.38, .385, .43), 14), p.dot(950, 172, 40, (.41, .418, .47), 16), p.dot(1120, 128, 34, (.33, .335, .39), 20), p.dot(1085, 190, 40, (.38, .38, .435), 30)), 14)

    def towers(c, lots, blur):
        s.layer(lambda p: [p.rect(x0, y0, x1, 330, tuple(k * q for q in c)) for x0, y0, x1, k in lots], blur)
    towers((.245, .245, .292), [(985, 176, 1050, 1.25), (940, 178, 1000, 1.0), (1072, 206, 1112, .98), (1290, 150, 1380, .95), (1420, 180, 1500, 1), (1540, 130, 1610, .9), (700, 160, 790, 1), (1660, 170, 1800, 1)], 5)
    towers((.168, .168, .203), [(858, 150, 940, 1.0), (905, 130, 930, 1.04), (820, 252, 872, 1.0), (1108, 176, 1150, 1.0), (1150, 238, 1172, .95), (1172, 150, 1222, 1.0), (1222, 108, 1290, 1.0), (1330, 200, 1420, 1), (1480, 210, 1560, 1), (580, 150, 700, .95), (1600, 220, 1720, .9)], 4)
    s.layer(lambda p: (p.rect(987, 96, 990, 180, (.25, .25, .29)), p.rect(998, 80, 1001, 180, (.28, .28, .33)), p.rect(928, 160, 936, 262, (.29, .29, .34))), 2.5)
    s.layer(lambda p: (p.rect(rect[0], 262, 1010, 300, (.205, .20, .235)), p.rect(1072, 268, rect[2], 330, (.205, .202, .24)), p.rect(820, 296, 960, 330, (.25, .245, .285))), 8)
    # the wet street
    s.layer(lambda p: (p.rect(rect[0], 318, rect[2], rect[3], (.238, .238, .278)), p.rect(1075, 306, 1230, 330, (.20, .20, .238))), 9)
    s.layer(lambda p: [p.rect(x, y, x + w, y + 4, (.17, .17, .205)) for x, y, w in ((840, 309, 60), (930, 300, 46), (1000, 318, 50), (1085, 296, 60), (1180, 312, 44), (1130, 336, 70), (890, 334, 70), (1235, 300, 40))], 2.5)

    lit = np.zeros_like(s.a)

    def ball(x, y, w, h, c, core=.8, edge=2.2):
        """A soft light: a flat-topped spot of colour `c`, `w` by `h` pixels, white-hot by `core`, with a faint wide bloom."""
        reach = 3.4 * max(w, h) + 14
        i0, j0 = (max(0, int(v)) for v in s.pt(x - reach, y - reach)); i1, j1 = (int(v) + 1 for v in s.pt(x + reach, y + reach))
        yy, xx = s.yy[j0:j1], s.xx[:, i0:i1]
        if not (yy.size and xx.size):
            return
        w, h = w * 1.22, h * 1.22
        d = np.sqrt(((xx - x) / (w / 2)) ** 2 + ((yy - y) / (h / 2)) ** 2)
        body, wide = np.exp(-d ** edge * .8), np.exp(-(d / 2.4) ** 1.5) * .20
        hot = np.exp(-(d / .62) ** 2) * core
        c = np.array(c)
        lit[j0:j1, i0:i1] += (body + wide)[..., None] * c + hot[..., None] * (1 - c * .3) * .55

    def bar(x0, y0, x1, y1, c, soft=2.0, rough=0.0):
        """A lit panel or streak with soft sides; `rough` breaks it into patches."""
        q = np.zeros(s.a.shape[:2], np.float32)
        (a, b), (e, f) = s.pt(x0, y0), s.pt(x1, y1)
        q[max(0, int(b)):max(0, int(f)), max(0, int(a)):max(0, int(e))] = 1
        q = gaussian_filter(q, soft * s.k)
        if rough:
            n = max(q.shape)
            q *= 1 - rough + 2 * rough * tex.fbm(n, n, 90, 60, 3, int(x0))[:q.shape[0], :q.shape[1]]
        lit[:] += q[..., None] * np.array(c)

    white, ice, amber, gold, rose, red = (.62, .62, .66), (.50, .57, .64), (.58, .42, .29), (.66, .53, .40), (.62, .26, .42), (.56, .26, .34)
    # the blue office block and the panels at the right
    bar(824, 168, 857, 250, (.17, .20, .245), 2.4); bar(857, 172, 866, 246, (.08, .09, .11), 3)
    for x, y, w, h, k in [(847, 176, 10, 12, .9), (848, 190, 11, 10, 1), (846, 203, 10, 9, .8), (848, 212, 11, 8, .75), (846, 230, 12, 9, .85), (832, 199, 14, 8, .6), (831, 185, 10, 7, .35), (832, 221, 12, 7, .45), (834, 212, 9, 6, .25), (846, 244, 12, 5, .3), (830, 174, 9, 6, .3)]:
        ball(x, y, w * 1.5, h * 1.35, (.36 * k, .40 * k, .43 * k), .16 * k, 2.6)
    bar(1224, 67, 1420, 106, (.32, .36, .45), 1.6); bar(1226, 90, 1420, 103, (.06, .07, .08), 2)
    for x, w, k in [(1249, 14, 1), (1263, 10, .7), (1272, 13, .9), (1292, 12, .8), (1310, 16, .7), (1334, 12, .8)]:
        ball(x, 94, w, 9, (.16 * k, .16 * k, .15 * k), .06 * k, 2.4)
    bar(1233, 180, 1330, 205, (.19, .175, .185), 2.0, .15); bar(1238, 230, 1330, 253, (.30, .28, .33), 2.6)
    ball(1258, 243, 34, 17, (.30, .29, .28), .55); ball(1250, 236, 26, 10, (.10, .10, .12), .1)
    bar(1238, 262, 1300, 274, (.27, .275, .345), 2.4); ball(1277, 262, 13, 20, (.42, .52, .58), .3); ball(1257, 219, 9, 8, gold, .2)
    # neon
    bar(1147, 135, 1171, 238, (.62, .33, .54), 1.2); bar(1140, 128, 1178, 245, (.07, .02, .06), 6)
    ball(986, 221, 11, 30, (.48, .23, .33), .12, 3); ball(970, 232, 8, 24, (.40, .43, .46), .15, 3); ball(971, 216, 6, 9, (.16, .18, .2), 0); ball(998, 233, 6, 18, (.13, .15, .17), 0)
    ball(1000, 165, 4, 28, (.27, .31, .33), .1, 3); ball(1000, 152, 4, 5, white, .2)
    # a column of windows, and odd lit ones
    for y, k in [(162, .5), (179, 1), (188, .7), (198, 1.1), (208, .7), (219, .4)]:
        ball(935, y, 7, 7, (.24 * k, .27 * k, .32 * k), .05)
    for x, y, w, h, c in [(907, 123, 6, 6, (.22, .23, .25)), (915, 143, 11, 6, (.24, .15, .16)), (908, 220, 8, 7, (.34, .36, .48)), (914, 176, 6, 6, (.14, .15, .2)), (1096, 189, 10, 6, (.38, .39, .37)), (1097, 202, 6, 9, (.46, .45, .40)), (1090, 210, 20, 4, (.24, .25, .25)), (1076, 216, 5, 8, (.34, .24, .26)),
                          (1208, 152, 12, 7, (.12, .12, .15)), (1246, 137, 8, 9, (.10, .07, .07)), (1222, 252, 9, 18, (.24, .16, .13)), (1190, 206, 20, 16, (.07, .04, .06)), (1104, 230, 7, 5, (.16, .14, .11)), (1130, 238, 9, 5, (.14, .11, .09)), (1040, 236, 6, 6, (.38, .44, .46))]:
        ball(x, y, w, h, c, .04)
    # the bridge with its headlights, brake lights, lamps
    bar(842, 261, 938, 267, (.24, .165, .105), 1.6, .3); bar(862, 262, 905, 266, (.06, .045, .03), 1.5); bar(824, 261, 836, 267, (.12, .09, .07), 2)
    for x, y, q, c, k in [(911, 262, 10, gold, .9), (926, 263, 8, gold, .75), (934, 263, 7, gold, .5), (946, 250, 12, rose, .75), (953, 250, 8, rose, .5), (846, 299, 11, red, .85), (840, 300, 22, (.20, .08, .12), 0), (1086, 264, 12, rose, .8), (1076, 264, 7, (.4, .15, .26), .1), (1081, 254, 9, (.42, .47, .50), .35),
                          (1042, 257, 14, (.60, .57, .50), .85), (1033, 258, 8, gold, .3), (1026, 262, 9, gold, .15), (997, 252, 8, (.55, .62, .68), .7), (1015, 261, 7, (.46, .54, .58), .45), (1006, 268, 7, gold, .25), (1030, 276, 9, (.36, .36, .38), .1), (1072, 270, 6, (.38, .24, .28), .1),
                          (1132, 292, 15, (.60, .43, .27), .75), (1175, 279, 9, (.40, .42, .38), .25), (1167, 296, 16, (.30, .29, .34), .15), (1111, 311, 7, (.30, .30, .33), .2), (1107, 293, 8, (.36, .33, .27), .15), (1122, 312, 10, (.24, .25, .29), .1), (1085, 311, 13, (.36, .30, .24), .1), (1041, 297, 13, (.50, .45, .39), .35), (1042, 315, 13, (.48, .42, .37), .25),
                          (952, 302, 9, (.42, .34, .31), .25), (958, 289, 7, (.40, .46, .42), .2), (1242, 298, 10, (.40, .46, .50), .25), (1262, 300, 14, (.10, .11, .13), 0), (990, 299, 6, (.24, .24, .29), .1), (920, 302, 4, white, .2), (888, 291, 8, (.32, .26, .20), .15), (900, 297, 5, (.36, .31, .24), .15), (1112, 268, 4, white, .1)]:
        ball(x, y, q, q * .92, c, k)
    bar(895, 293, 932, 296, (.16, .12, .09), 1.4, .4); bar(884, 298, 925, 306, (.10, .085, .07), 2.5, .4); bar(880, 243, 930, 250, (.10, .085, .07), 3, .4); bar(1150, 298, 1225, 304, (.07, .07, .09), 3)
    # their streaks on the wet street
    for x, y0, y1, w, c in [(988, 300, 346, 8, (.30, .14, .22)), (1166, 306, 318, 9, (.36, .13, .26)), (1163, 322, 338, 12, (.38, .19, .31)), (946, 320, 332, 9, (.42, .17, .27)), (954, 320, 330, 8, (.32, .16, .22)), (890, 322, 332, 7, (.40, .17, .22)), (900, 324, 332, 6, (.32, .33, .29)), (846, 318, 330, 12, (.20, .16, .16)), (925, 322, 330, 10, (.18, .13, .13)),
                            (1241, 322, 334, 7, (.28, .32, .34)), (1241, 336, 354, 7, (.42, .48, .50)), (1264, 338, 352, 14, (.18, .17, .14)), (1134, 320, 342, 9, (.18, .14, .12)), (1042, 325, 345, 10, (.20, .19, .19)), (1074, 322, 346, 6, (.24, .15, .18)), (1010, 300, 330, 14, (.07, .07, .08)), (962, 310, 335, 10, (.10, .09, .10))]:
        bar(x - w / 2, y0, x + w / 2, y1, c, 1.8, .35)
    # more of the same for when the view swings round
    for _ in range(90):
        x = r.uniform(1300, rect[2]) if r.random() < .75 else r.uniform(rect[0], 800)
        c = [amber, gold, ice, rose, white][r.integers(5)]; k = r.uniform(.2, .8)
        ball(x, 240 + 80 * r.random(), r.uniform(5, 13), r.uniform(5, 11), tuple(k * q for q in c), .4 * k)
    for x, y0, w, h in ((1452, 120, 60, 40), (1610, 200, 44, 28), (1700, 90, 80, 34), (690, 120, 50, 60)):
        bar(x, y0, x + w, y0 + h, (.20, .23, .29), 2.4)
    s.a = 1 - (1 - s.a) * (1 - np.clip(lit, 0, .97))
    s.layer(lambda p: [p.text(1159.3, 143.8 + i * 13.6, ch, 16.5, (1, .93, .98)) for i, ch in enumerate("AUXESSB")] + [p.text(1159.8, 143.8 + i * 13.6, ch, 16.5, (1, .93, .98)) for i, ch in enumerate("AUXESSB")], .8)
    return s.image()


# -- guest room: the quiet street -----------------------------------------------------------------------


@tex.cached
def suburb(rect, scale=1.0, seed=7):
    """Two houses with their lights on among dark trees, a street lamp, a wet road."""
    s = Sheet(rect, scale)
    s.sky([(-300, (.115, .12, .155)), (0, (.15, .155, .20)), (100, (.225, .23, .295)), (180, (.30, .30, .385)), (320, (.16, .16, .20)), (600, (.13, .13, .16))], .24, seed)
    dark = (.075, .078, .092)
    s.foliage([(x, 196 + 14 * math.sin(x * .05) + 9 * math.sin(x * .021), 42, 34) for x in range(int(rect[0]), int(rect[2]) + 40, 34)], (.12, .122, .15), 2.6, .8, 1, 2.2)
    s.layer(lambda p: p.rect(rect[0], 215, rect[2], 345, (.085, .085, .10)), 3)

    def houses(p):
        wall, roof, trim, brick, white = (.225, .195, .190), (.120, .116, .138), (.33, .315, .365), (.285, .222, .192), (.275, .258, .315)
        p.poly([(972, 216), (1018, 191), (1066, 214), (1066, 246), (972, 246)], wall)
        for k in range(9):
            p.line([(973, 220 + k * 3.2), (1066, 220 + k * 3.2)], (.195, .168, .168), .6)
        p.poly([(1018, 188), (1072, 212), (1072, 217), (1018, 194)], roof); p.line([(964, 214), (1018, 189)], trim, 2.6); p.line([(966, 217), (1018, 193)], (.10, .095, .11), 1.4)
        p.rect(970, 212, 973, 242, (.26, .245, .28)); p.rect(1000, 211, 1037, 230, (.135, .118, .122))
        p.poly([(930, 247), (950, 241), (1070, 241), (1078, 247)], roof); p.line([(930, 248), (1078, 248)], (.235, .222, .255), 1.2); p.rect(936, 249, 1072, 322, (.135, .118, .125))
        p.rect(1022, 244, 1070, 250, (.27, .255, .295))
        for x, w, k in ((974, 11, 1.0), (1020, 6, 1.25), (950, 3, .7)):               # brick posts in the porch light
            p.poly([(x, 249), (x + w, 249), (x + w * 1.1, 318), (x - w * .1, 318)], tuple(c * k * .8 for c in brick))
            for q in range(9):
                p.line([(x, 253 + q * 4), (x + w, 253 + q * 4)], tuple(c * k * .62 for c in brick), .5)
        p.rect(1145, 204, 1240, 330, (.155, .142, .16)); p.poly([(1140, 206), (1160, 198), (1232, 198), (1246, 206)], roof)
        p.rect(1145, 205, 1240, 208, white); p.rect(1145, 206, 1150, 232, white); p.rect(1235, 206, 1240, 232, white); p.rect(1150, 208, 1198, 231, (.115, .105, .125)); p.rect(1198, 208, 1235, 231, (.205, .186, .20))
        p.rect(1145, 230, 1240, 247, (.30, .283, .345)); p.line([(1145, 230.5), (1240, 230.5)], (.37, .35, .41), 1); p.rect(1150, 247, 1240, 251, (.085, .08, .095)); p.rect(1203, 256, 1242, 297, (.105, .09, .098))
        for x in (1330, 1520):
            p.poly([(x - 14, 226), (x + 50, 194), (x + 116, 226)], roof); p.rect(x, 224, x + 102, 330, (.175, .158, .17)); p.line([(x - 14, 226), (x + 50, 194), (x + 116, 226)], trim, 2)
    s.layer(houses, .75)

    def lights(p):
        warm = np.array((.80, .545, .385))
        for x0, y0, x1, y1, g in [(1004, 214, 1013, 227, 1.0), (1016, 214, 1023, 227, .78), (1027, 214, 1035, 227, .30), (955, 257, 963, 283, .84), (964, 257, 972, 281, .62), (990, 256, 1001, 272, .66),
                                  (1027, 257, 1033, 277, .72), (1035, 255, 1052, 262, .28), (1126, 253, 1138.5, 276, .92), (1207, 263, 1238, 291, .60), (1002, 273, 1012, 282, .80), (929, 262, 933, 284, .26), (1345, 250, 1362, 276, .7), (1420, 250, 1440, 276, .5),
                                  (1556, 246, 1580, 270, .7)]:
            p.rect(x0, y0, x1, y1, tuple(warm * g)); p.poly([(x0, y0 + (y1 - y0) * .55), (x1, y0 + (y1 - y0) * .7), (x1, y1), (x0, y1)], tuple(warm * g * .80))
        p.rect(1200, 208, 1220, 227, (.56, .33, .21)); p.rect(1175, 216, 1180, 226, (.24, .14, .10)); p.rect(1211, 208, 1212.2, 227, (.33, .19, .13))
        for x, y, q, g in [(853, 264, 3, .5), (907, 287, 2.6, .95), (1104, 256, 2.6, .9), (1259, 314.5, 2.4, 1), (1260, 319, 2.2, .9), (947, 311, 1.6, .7), (960, 299, 3, .25), (1223, 267, 3.0, 1.0), (1001, 267, 3.6, 1.05), (960, 266, 3, 1.0), (1009, 297, 1.6, .6)]:
            p.dot(x, y, q, tuple(c * g for c in (1, .83, .64)))
    s.light(lights, .8, 11, .85, 1.0)
    s.layer(lambda p: [p.rect(x, a, x + w, b, (.15, .11, .10)) for x, a, b, w in ((963, 256, 283, 1.2), (1208.5, 262, 292, 1), (1217, 266, 291, .9), (1230, 266, 291, .9), (995, 256, 272, .8), (1132, 252, 276, .8), (1007.8, 214, 227, .7))]
            + [p.rect(1207, 274, 1238, 275, (.22, .16, .14)), p.rect(1126, 264, 1139, 264.8, (.22, .16, .14))], .4)

    s.layer(lambda p: (p.rect(rect[0], 316, rect[2], 340, (.105, .115, .115)), p.rect(rect[0], 336, rect[2], rect[3], (.175, .175, .205)), p.rect(rect[0], 333, rect[2], 337, (.215, .215, .245))), 2.4)
    s.mirror(338, rect[3], .42, (7, 1.6), .9, .72)
    s.layer(lambda p: (p.poly([(1085, 334), (1290, 343), (rect[2], 352), (rect[2], 356), (1290, 347), (1085, 338)], (.275, .255, .27)), p.poly([(rect[0], 326), (1090, 326), (rect[2], 338), (rect[2], 348), (1290, 342), (1085, 333), (rect[0], 334)], (.125, .135, .118))), 1.0)
    s.layer(lambda p: [p.rect(878 + k * 4.6, 304, 880.4 + k * 4.6, 326, (.185, .135, .125)) for k in range(12)], .7)
    s.ripples([(1001, 322, 352, 9, (.62, .47, .37)), (1222, 338, 372, 14, (.52, .41, .33)), (1134, 338, 366, 9, (.34, .27, .22)), (960, 330, 360, 12, (.26, .21, .2)), (1183, 346, 372, 8, (.2, .2, .23))], 3)
    s.foliage([(x, 316 + 4 * math.sin(x), 24, 13) for x in range(int(rect[0]), int(rect[2]), 30) if not 985 < x < 1020], (.075, .082, .085), 1.8, 1, 3, 1.4)
    s.foliage([(862, 140, 30, 26), (893, 160, 32, 26), (915, 200, 22, 16), (845, 185, 40, 44), (880, 225, 44, 40), (850, 270, 44, 44), (905, 290, 34, 26), (800, 170, 60, 70), (740, 190, 60, 80)], dark, 2.6, 1.1, 4, 1.8, trunk=(868, 200, 870, 345, 7))
    s.foliage([(1050, 158, 20, 26), (1100, 170, 30, 28), (1098, 205, 40, 30), (1060, 200, 22, 26)], dark, 2.4, 1, 5, 2.2)
    s.foliage([(1205, 300, 17, 9), (1192, 306, 12, 8), (1228, 306, 14, 8)], (.150, .150, .098), 1.7, 1.2, 12, .8)
    s.foliage([(1160, 318, 30, 12), (1120, 312, 26, 14), (1090, 300, 18, 20)], (.082, .086, .092), 1.8, 1.1, 13, 1.0)
    s.foliage([(1270, 160, 40, 36), (1240, 172, 26, 20), (1290, 215, 46, 42), (1262, 262, 22, 26), (1370, 150, 60, 50), (1460, 190, 50, 50)], dark, 2.6, 1, 6, 1.8, trunk=(1280, 200, 1282, 330, 6))

    s.layer(lambda p: (p.line([(1183, 366), (1183, 146)], (.37, .345, .375), 4.4), p.line([(1183, 148), (1180, 139), (1172, 132), (1158, 126), (1143, 123)], (.40, .375, .41), 3.4), p.line([(1181.8, 340), (1181.8, 146)], (.50, .45, .455), 1.2)), .5)
    s.light(lambda p: p.dot(1134, 124, 8.2, (1, .92, .80), 3.4), .8, 11, 1.5, 1.05)
    s.layer(lambda p: p.dot(1138, 136, 30, (.22, .19, .185), 22), 20, True)
    return s.image(.65)


# -- massage room: the pool below ------------------------------------------------------------------------


@tex.cached
def poolside(rect, scale=1.0, seed=9):
    """The back of a two-storey house in the rain, lamps on, its lit pool and garden below."""
    s = Sheet(rect, scale)
    s.sky([(-300, (.16, .16, .20)), (0, (.21, .21, .26)), (70, (.28, .28, .345)), (130, (.36, .36, .43)), (220, (.22, .22, .28)), (600, (.1, .1, .12))], .38, seed, 1.9)
    # long bands of cloud, drawn up toward the right
    s.layer(lambda p: [p.poly([(x, y), (x + w * .5, y - w * .10 - h), (x + w, y - w * .22), (x + w * .5, y - w * .10 + h)], c) for x, y, w, h, c in (
        (1090, 96, 210, 12, (.19, .19, .235)), (1040, 40, 260, 12, (.18, .18, .225)), (1120, 122, 180, 7, (.33, .33, .395)), (1000, 86, 200, 6, (.30, .30, .365)), (1080, 66, 240, 6, (.27, .27, .335)), (860, 30, 200, 9, (.18, .18, .22)))], 9)
    r = np.random.default_rng(seed)
    s.foliage([(925, 66, 16, 16), (945, 82, 28, 22), (965, 92, 22, 18)], (.165, .165, .20), 2, 1, 1, 1.4)
    s.foliage([(1030, 140, 40, 34), (1065, 150, 34, 34), (1160, 165, 60, 26), (1220, 165, 60, 30), (1300, 160, 60, 40), (1400, 150, 80, 50), (1550, 160, 90, 50)], (.17, .17, .21), 2.2, 1, 2, 2)
    warm, glass = (.50, .405, .345), (.40, .325, .28)

    def far_houses(p):
        p.rect(1004, 142, 1090, 216, (.175, .175, .21)); p.poly([(1000, 142), (1016, 134), (1090, 134), (1090, 142)], (.13, .13, .16))
        p.rect(1008, 181, 1038, 206, (.10, .092, .10)); p.rect(1010, 183.5, 1021, 203, (.66, .53, .445)); p.rect(1023, 183.5, 1036, 203, (.56, .44, .37)); p.poly([(1023, 197), (1036, 196), (1036, 203), (1023, 203)], (.40, .31, .27)); p.rect(1034.5, 183.5, 1036, 203, (.72, .59, .50))
        p.rect(1090, 184, 1185, 232, (.175, .17, .20)); p.rect(1004, 215, 1290, 229, (.26, .255, .295)); p.rect(1004, 229, 1290, 262, (.105, .105, .125))
        p.poly([(1155, 177), (1282, 110), (1400, 66), (1560, 177)], (.14, .14, .178)); p.poly([(1155, 177), (1560, 177), (1560, 181), (1160, 181)], (.27, .262, .30))
        p.rect(1179, 183, 1560, 216, (.225, .218, .252)); p.rect(1209, 184, 1262, 213, (.165, .158, .182)); p.rect(1179, 215, 1560, 219, (.33, .32, .355)); p.rect(1179, 219, 1240, 229, (.20, .195, .22)); p.rect(1196, 229, 1232, 239, (.33, .322, .36))
        for k in range(8):
            p.line([(1179 + k * 4, 184), (1179 + k * 4, 214)], (.19, .185, .215), .5)
        p.rect(1158, 194, 1166, 216, (.10, .092, .10)); p.rect(1159.5, 196, 1164.5, 215, (.70, .57, .475)); p.line([(1159.5, 206), (1164.5, 206)], (.12, .10, .10), .8)
        p.rect(1213, 186, 1217, 211, (.62, .48, .39)); p.rect(1214.4, 187, 1216, 210, (.86, .73, .62)); p.rect(1262, 174, 1290, 190, (.50, .385, .305))
        for x in (1330, 1400, 1470):
            p.rect(x, 192, x + 36, 214, (.62, .5, .4))
    s.layer(far_houses, .3)
    s.layer(lambda p: [p.line([(1155 + 127 * k / 14, 177 - 67 * k / 14), (1560 - 160 * k / 25, 177 - 67 * k / 14)], (.148, .148, .182), .6) for k in range(1, 15)], .3)

    # the timber fence with lamps at its foot
    def fence(p):
        p.rect(1052, 250, rect[2], 300, (.115, .085, .078))
        for k in range(12):
            q = 1 + .10 * r.normal()
            p.rect(1052, 251 + k * 4, rect[2], 254.2 + k * 4, (.255 * q, .185 * q, .158 * q)); p.line([(1052, 251.3 + k * 4), (rect[2], 251.3 + k * 4)], (.31, .23, .195), .5)
    s.layer(fence, .25)
    s.light(lambda p: [(p.dot(x, 293, 9, (.50, .32, .20), 9), p.dot(x, 278, 11, (.34, .22, .14), 24)) for x in (1149, 1254, 1345, 1450)], 4, 13, .45, .62)

    # the house
    def house(p):
        p.poly([(700, 84), (828, 98), (897, 108), (1004, 126), (1004, 306), (700, 312)], (.232, .228, .262))
        for k in range(40):                                                       # weatherboards
            y = 112 + k * 2.75
            p.line([(700, y - 10), (828, y - 2), (997, y + 3)], (.182, .179, .208) if k % 2 else (.256, .251, .285), .55)
        p.poly([(829, 40), (700, -28), (700, 84), (828, 99), (897, 108), (1030, 131), (1036, 128)], (.100, .102, .132))
        for k in range(1, 19):                                                    # rows of tiles, each with its lit lip and its shadow
            q = k / 19
            a, b = (700, -28 + 112 * q), (1036, 128 + 1.5 * q)
            m = (829, 39.5 + 59 * q)
            p.line([a, m, (m[0] + (b[0] - m[0]) * .995, m[1] + (b[1] - m[1]) * .985)], (.178, .180, .222), .75); p.line([(a[0], a[1] + 1.2), (m[0], m[1] + 1.2), (b[0] - 3, m[1] + 1.2 + (b[1] - m[1]) * .98)], (.070, .071, .095), .8)
        p.line([(829, 39), (930, 82), (1036, 128)], (.215, .215, .262), 1.0)
        p.poly([(828, 97), (897, 106), (1034, 129), (1034, 133), (897, 110), (828, 101)], (.075, .073, .090))
        p.poly([(897, 109), (1031, 131.5), (1004, 134), (897, 118)], (.40, .325, .275)); p.line([(897, 118), (1004, 135)], (.20, .165, .150), 1)
        p.poly([(860, 212), (1007, 216), (1007, 229), (860, 227)], (.292, .278, .312)); p.poly([(700, 206), (860, 211), (860, 227), (700, 226)], (.292, .278, .312))
        p.line([(700, 207), (860, 212), (1007, 216)], (.37, .35, .385), .8); p.line([(700, 227), (860, 228), (1007, 230)], (.09, .083, .09), 1.3)
        p.rect(997, 229, 1005, 304, (.325, .30, .315)); p.rect(997, 133, 1005, 215, (.270, .262, .295)); p.line([(997, 133), (997, 304)], (.16, .15, .16), .7)
        frame = (.120, .098, .095)
        p.poly([(899, 119), (995, 131), (995, 190), (899, 183)], frame)
        for (a, ta, ba), (b, tb, bb) in (((901, 121, 180), (931.5, 125, 182)), ((936.5, 126, 183), (961, 129.5, 184.5)), ((965.5, 130.5, 185), (988, 133.5, 186.5))):
            p.poly([(a, ta), (b, tb), (b, bb), (a, ba)], (.500, .385, .320))
        p.poly([(993, 131), (996, 131.5), (996, 191), (993, 189)], (.52, .41, .34))
        p.poly([(700, 108), (866, 125), (866, 159), (700, 148)], frame)
        for a, b in ((750, 820), (828, 837), (841, 857)):
            p.poly([(a, 126), (b, 128), (b, 153), (a, 151)], (.52, .40, .33))
        p.poly([(861, 126), (865, 126.5), (865, 157), (861, 156)], (.45, .35, .29))
        p.poly([(700, 231), (995, 231), (995, 304), (700, 309)], frame)
        for a, b, c in ((760, 806, .8), (810, 872.5, .95), (876, 906.5, .66), (910, 931, .90), (935.5, 962.5, 1.10), (967, 990, .42)):
            p.poly([(a, 233), (b, 233), (b, 303), (a, 305)], tuple(q * c for q in (.480, .370, .310)))
    s.layer(house, .22)

    def inside(p):
        dim, low, pale = (.255, .195, .175), (.392, .308, .275), (.714, .577, .497)
        # upstairs: a ceiling, the back wall, a rail, a table, the curtain at the right
        p.poly([(901.5, 121.5), (931, 125.5), (931, 137), (901.5, 136)], (.638, .510, .439)); p.poly([(901.5, 136), (924, 137), (924, 181.5), (901.5, 180)], (.452, .353, .310)); p.poly([(914, 137), (917, 137), (917, 172), (914, 172)], (.600, .482, .415))
        p.poly([(923, 137), (931, 137), (931, 182), (923, 181.5)], (.589, .476, .415)); p.poly([(937, 127), (960.5, 130), (960.5, 136), (937, 134)], (.681, .549, .474)); p.poly([(937, 134.5), (951, 136), (951, 183), (937, 182.5)], (.605, .487, .421))
        p.poly([(951.5, 137), (960.5, 137.5), (960.5, 184), (951.5, 183.5)], pale); p.line([(937, 134), (960.5, 135)], (.807, .672, .585), .7)
        for k in range(6):
            p.line([(939 + k * 2.1, 137), (939 + k * 2.1, 181)], (.512, .409, .351), .5)
        for k in range(8):
            x = 967 + k * 2.75
            p.line([(x, 133 + k * .4), (x, 185 + k * .2)], (.436, .342, .298), .9); p.line([(x + 1.2, 133 + k * .4), (x + 1.2, 185 + k * .2)], (.665, .532, .462), .9)
        p.line([(902, 167), (931, 168)], dim, .8); [p.line([(x, 167), (x, 181)], dim, .7) for x in (904, 909, 914, 919, 925)]; p.rect(903, 173, 911, 180, dim); p.rect(921, 172, 929, 181, (.300, .230, .200))
        p.poly([(937, 169), (952, 169), (952, 171), (937, 171)], dim); p.poly([(941, 171), (947, 171), (945, 176), (942, 176)], dim); p.rect(945, 177, 957, 183.5, (.480, .375, .328)); p.rect(937, 178, 944, 182.5, (.392, .302, .269))
        p.line([(828.5, 128), (828.5, 151)], pale, 1); p.rect(842, 129, 856, 134, (.654, .526, .456)); p.dot(852, 143, 4, (.458, .358, .316), 5); p.dot(846, 147, 3, (.491, .386, .339), 4); p.line([(841, 152.5), (858, 153)], (.654, .526, .456), .8)
        # downstairs: a dining table and its chairs, a long curtain, the lounge with a plant and a picture
        p.poly([(860, 233), (872, 233), (872, 290), (838, 290), (838, 246)], (.594, .476, .415)); p.rect(876, 233, 906, 285, (.270, .205, .185))
        for k in range(13):
            p.line([(877 + k * 2.3, 233), (877 + k * 2.3, 285)], (.360, .286, .263) if k % 2 else (.235, .180, .165), .7)
        p.rect(906.5, 233, 910, 292, (.130, .105, .100)); p.rect(910, 233, 916, 292, (.567, .454, .392)); p.rect(916, 238, 919, 292, (.270, .205, .180)); p.rect(919, 233, 931, 275, (.654, .526, .456)); p.poly([(910, 275), (931, 275), (931, 303), (910, 303)], (.300, .230, .200))
        p.rect(935.5, 234, 962.5, 280, (.698, .571, .497)); p.poly([(935.5, 234), (962.5, 234), (962.5, 236), (935.5, 236)], (.807, .683, .608)); p.rect(935.5, 236, 939, 280, (.567, .454, .392))
        p.rect(941, 266, 956, 281, (.300, .230, .200)); p.rect(942.2, 267.2, 954.8, 279.6, (.545, .437, .386)); [p.line([(948, 272), (948 + dx, 262 + dy)], (.220, .175, .155), .8) for dx, dy in ((-6, 2), (-3, -1), (1, -3), (4, 0), (6, 3))]
        p.poly([(935.5, 281), (962.5, 281), (962.5, 287), (935.5, 288)], (.436, .342, .298)); p.poly([(935.5, 290), (962.5, 292), (962.5, 295), (935.5, 294)], (.600, .482, .421)); p.poly([(935.5, 296), (962.5, 298), (962.5, 303), (935.5, 304)], (.280, .215, .185))
        p.rect(969, 236, 984, 300, (.225, .175, .160)); p.line([(966, 262), (966, 276)], (.785, .661, .585), .9); [p.line([(970 + k * 3, 236), (970 + k * 3, 299)], (.280, .220, .200), .7) for k in range(5)]; p.rect(985, 235, 987.5, 302, (.480, .386, .339))
        p.poly([(838, 290), (906, 288), (906, 304), (838, 307)], (.270, .205, .180)); p.line([(845, 304), (930, 300)], (.567, .459, .398), 1)
        p.poly([(842, 279), (884, 279), (884, 282), (842, 282)], (.654, .526, .450)); p.rect(842, 282, 844, 300, low); p.rect(846, 284, 862, 288, (.545, .431, .369))
        for x, k in ((848, .9), (864, 1.0), (884, .75)):                             # chairs
            c = tuple(q * k for q in (.365, .286, .257))
            p.poly([(x, 283), (x + 15, 282), (x + 14, 293), (x + 1, 294)], c); p.line([(x + 1, 293), (x, 304)], c, 1.1); p.line([(x + 14, 292), (x + 15, 303)], c, 1.1); p.line([(x, 283), (x + 15, 282)], (.610, .493, .427), .7)
        p.line([(889, 252), (888, 270), (891, 278)], (.150, .120, .115), .8); [p.dot(x, y, 1.8, (.150, .130, .120), 2.6) for x, y in ((887, 254), (891, 258), (885, 263), (893, 266))]
    s.layer(inside, .28)
    s.layer(lambda p: ([p.rect(x, y0, x + 3.4, y1, (.135, .118, .12)) for x, y0, y1 in ((931.4, 230, 307), (963.2, 231, 304), (906.5, 232, 304), (873, 232, 290))]
                       + [p.line([(x, y0), (x, y1)], (.36, .29, .255), .6) for x, y0, y1 in ((935, 232, 305), (932.3, 126, 183), (961.8, 130, 185))]), .25)
    s.light(lambda p: (p.rect(905, 124, 985, 180, (.30, .23, .17)), p.rect(860, 236, 990, 300, (.32, .24, .18))), 5, 20, .22, .10)

    # terrace
    s.layer(lambda p: p.poly([(rect[0], 304), (935, 304), (1040, 304), (rect[2], 322), (rect[2], rect[3]), (rect[0], rect[3])], (.188, .148, .148)), .5)
    def paving(p):                                                                # rows of bricks, joints broken from row to row
        rows_ = [322 + 2.9 * k + .105 * k * k for k in range(46)]
        for i, (y, e) in enumerate(zip(rows_, rows_[1:])):
            n = 7 + i * .62
            for x in np.arange(rect[0] + (i % 2) * n * .8, rect[2], n * 1.6):
                k = 1 + .10 * r.normal()
                p.poly([(x, y), (x + n * 1.5, y - .2), (x + n * 1.5, e - .7), (x, e - .5)], (.200 * k, .164 * k, .166 * k))
    s.layer(paving, .3)
    s.ripples([(x, 326, 360, w, c) for x, w, c in ((950, 22, (.44, .32, .25)), (983, 16, (.40, .29, .23)), (1005, 9, (.36, .26, .2)), (1040, 5, (.62, .48, .36)), (1101, 5, (.62, .48, .36)), (1020, 6, (.5, .38, .28)), (1147, 8, (.42, .29, .22)))], 4, 2.6)
    s.layer(lambda p: [p.rect(x - w, y - .8, x + w, y + .8, (.26, .225, .225)) for x, y, w in zip(r.uniform(860, 1700, 150), r.uniform(324, 470, 150), r.uniform(4, 20, 150))], .8, True, .55)
    s.layer(lambda p: (p.poly([(933, 307), (1006, 304), (1010, 311), (933, 314)], (.40, .345, .335)), p.poly([(932, 314), (1012, 310), (1018, 317), (932, 321)], (.335, .29, .29)),
                       p.poly([(930, 321), (1020, 317), (1028, 323), (930, 329)], (.275, .24, .245)), p.line([(933, 307), (1006, 304)], (.53, .45, .42), .8), p.line([(933, 314), (1011, 311)], (.13, .11, .12), 1), p.line([(932, 315.2), (1012, 312)], (.46, .40, .39), .7),
                       p.line([(931, 321), (1019, 317)], (.12, .10, .11), 1), p.line([(930, 322.2), (1020, 318.4)], (.40, .35, .35), .7)), .25)
    s.foliage([(1125, 322, 40, 6), (1100, 323, 20, 5), (1170, 326, 24, 4)], (.115, .145, .088), 1.1, 1.3, 14, .3)

    # the pool
    s.layer(lambda p: (p.poly([(849, 365), (1055, 335), (1100, 336), (1290, 355), (1500, 372), (1500, 402), (1242, 440), (1060, 412), (985, 398), (930, 385)], (.42, .395, .43)),
                       p.poly([(872, 366), (1060, 341), (1100, 342), (1290, 361), (1500, 380), (1500, 385), (1218, 426)], (.12, .15, .185)),
                       p.line([(849, 365), (1055, 335), (1100, 336), (1290, 355), (1500, 372)], (.58, .55, .59), .8), p.line([(872, 366), (1060, 341), (1100, 342), (1290, 361), (1500, 380)], (.09, .11, .14), .9),
                       p.line([(849, 366), (930, 386), (985, 399), (1060, 413), (1242, 441)], (.20, .185, .20), 1.2)), .3)
    water = [(872, 370), (1060, 345), (1100, 346), (1290, 365), (1480, 383), (1218, 425)]
    s.layer(lambda p: p.poly(water, (.175, .290, .368)), .35)
    n = tex.fbm(s.h, s.w, 60, 18, 3, 5) if s.h == s.w else tex.fbm(max(s.h, s.w), max(s.h, s.w), 70, 22, 3, 5)[:s.h, :s.w]
    im = Image.new("L", (s.w, s.h)); ImageDraw.Draw(im).polygon([s.pt(*q) for q in water], fill=255)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), np.float32)[..., None] / 255
    deep = np.clip((s.xx - 900) / 330, 0, 1)[..., None] * np.clip((s.yy - 340) / 70, 0, 1)[..., None]
    s.a = s.a * (1 + m * ((n[..., None] - .5) * .9)) + m * deep * np.array((.075, .135, .165)) * (.6 + n[..., None] * .9)
    net = np.exp(-np.abs(n - .5) * 46)[..., None]
    s.a = s.a + m * net * np.array((.07, .11, .11)) * (.3 + deep)
    s.a = s.a * (1 - m) + m * (s.a * .9 + s.a.mean(-1, keepdims=True) * .06)
    r2 = np.random.default_rng(31)
    inside = [(x, y) for x, y in zip(r2.uniform(880, 1480, 900), r2.uniform(346, 424, 900)) if np.asarray(im)[min(s.h - 1, int(s.pt(x, y)[1])), min(s.w - 1, int(s.pt(x, y)[0]))] > 200]
    near = lambda y: .5 + (y - 340) / 55                                          # ripples open out toward the painter
    s.layer(lambda p: [p.line([(x - 9 * near(y) * k, y), (x, y - .8 * near(y)), (x + 8 * near(y) * k, y + .3)], c, .6 + .4 * near(y))
                       for (x, y), k, c in zip(inside, r2.uniform(.4, 1.3, 900), [(.225, .335, .405), (.155, .255, .325), (.19, .30, .37), (.27, .37, .425), (.15, .245, .315)] * 180)], .45)
    s.light(lambda p: [p.dot(x, y, w, c, h) for x, y, w, h, c in ((990, 369, 10, 2.0, (.78, .78, .62)), (1096, 366, 14, 3.0, (.74, .76, .62)), (1268, 389, 17, 4, (.72, .74, .60)), (1236, 405, 26, 3, (.40, .47, .40)), (1200, 401, 16, 3, (.22, .32, .30)))], 1.3, 9, .55, .95)
    trails = [(x + r.normal() * .9, y, r.uniform(.8, 2.4), r.uniform(.4, 1)) for x, y0, y1 in ((1019, 346, 400), (1041, 345, 386), (1101, 348, 372), (1147, 354, 388), (1233, 366, 392), (1250, 368, 384)) for y in np.arange(y0, y1, 1.9)]
    s.layer(lambda p: [p.dot(x, y, w, (.86 * k, .78 * k, .62 * k), .8) for x, y, w, k in trails], .3, True, .85)

    # garden: hedges with small lamps in them, trees, the lounger
    leaf, lamp = (.080, .088, .084), (.44, .32, .19)
    s.foliage([(x, 306 + 5 * math.sin(x), 17, 14) for x in range(1020, 1300, 15)] + [(x, 300, 30, 20) for x in range(1300, 1740, 30)], leaf, 1.25, 1.1, 3, .5, (1146, 292, 16, lamp))
    s.foliage([(1030, 268, 26, 30), (1048, 250, 18, 26), (1020, 296, 22, 18)], leaf, 1.25, 1.1, 4, .5, (1030, 268, 26, lamp))
    s.foliage([(1108, 146, 19, 24), (1104, 172, 28, 34), (1110, 206, 30, 38), (1124, 226, 24, 26), (1092, 236, 22, 22)], (.105, .108, .115), 1.2, 1.15, 5, .6, trunk=(1101, 235, 1101, 310, 2.2))
    s.foliage([(1262, 215, 26, 30), (1280, 240, 40, 34), (1250, 262, 20, 16), (1300, 200, 36, 30)], (.105, .108, .105), 1.5, 1.15, 6, .4, (1256, 266, 24, (.42, .30, .18)), trunk=(1284, 330, 1276, 270, 4))
    s.layer(lambda p: ([p.line(q, (.30, .225, .165), 1.6) for q in ([(1282, 330), (1279, 300), (1268, 276), (1250, 262)], [(1280, 306), (1284, 280), (1296, 262)], [(1272, 282), (1262, 262), (1262, 244)])]), .4)
    s.foliage([(1262, 330, 26, 16), (1290, 336, 30, 20)], leaf, 1.25, 1.1, 7, .5)
    s.foliage([(842, 190, 18, 30), (850, 238, 18, 22), (836, 268, 14, 20), (820, 220, 26, 60)], (.08, .085, .09), 1.4, 1.0, 8, .5, trunk=(836, 230, 832, 330, 3))
    s.foliage([(x, 324 + 4 * math.sin(x * .7), 13, 10) for x in range(826, 908, 11)], leaf, 1.25, 1.1, 9, .5)
    s.foliage([(838, 336, 20, 20), (838, 362, 18, 20), (842, 387, 22, 12), (800, 360, 40, 44)], leaf, 1.25, 1.1, 10, .5, (840, 350, 22, lamp))
    s.foliage([(1268, 385, 16, 12), (1278, 430, 34, 24), (1300, 405, 24, 22)], leaf, 2.2, 1.2, 11, .5)

    fairy = [(x + r.normal() * 14, y + r.normal() * 13, .5 + .8 * r.random(), r.uniform(.35, 1))
             for x, y, n_ in ((1032, 262, 34), (1040, 288, 16), (848, 340, 34), (842, 372, 30), (1150, 300, 18), (1100, 300, 10), (1262, 250, 22), (1230, 300, 12), (880, 316, 12))
             for _ in range(n_)]

    def lounger(p):
        c, d, e = (.35, .33, .37), (.21, .20, .23), (.46, .44, .48)
        for x, y in ((1175, 330), (1202, 331), (1221, 328), (1234, 324)):
            p.line([(x, y - 3), (x - 1, y + 12)], (.30, .28, .305), 1.2)
        p.line([(1174, 334), (1202, 338)], (.22, .205, .225), .9)
        p.poly([(1167, 322), (1172, 319.5), (1202, 317.5), (1230, 321), (1206, 329), (1174, 326.5)], c); p.poly([(1167, 322), (1174, 326.5), (1206, 329), (1230, 321), (1230, 324), (1207, 332), (1173, 330), (1167, 325)], d)
        p.poly([(1201, 317.5), (1216, 304.5), (1253, 309), (1247, 314), (1232, 322)], c); p.poly([(1253, 309), (1252, 312), (1234, 325), (1230, 322), (1246, 313)], d); p.line([(1216, 304.5), (1253, 309)], e, 1.0); p.line([(1167, 322), (1172, 319.5), (1202, 317.5)], e, .8)
        p.line([(1209, 311), (1243, 315)], (.33, .305, .335), .8); p.line([(1188, 318.6), (1190, 328)], (.34, .315, .345), .7)
        p.poly([(1203, 318), (1208, 312.5), (1228, 314), (1230, 317), (1224, 321)], (.28, .265, .30)); p.poly([(1222, 320), (1228, 313), (1231, 313), (1228, 321)], (.22, .20, .22))
    s.layer(lounger, .25)
    s.layer(lambda p: p.rect(1099, 307, 1104, 316, (.42, .33, .26)), .3)
    s.light(lambda p: ([p.dot(1101, 309, 2.0, (.95, .74, .50), 1.6), p.dot(1027, 294, 1.0, (.95, .72, .46), 4), p.dot(1042, 308, 1.8, (.9, .70, .46), 1.6), p.dot(1149, 293, 3.4, (.66, .45, .27), 5), p.dot(1031, 262, 6, (.34, .24, .12), 6)]
                       + [p.dot(x, y, q * .8, (.7 * k, .58 * k, .39 * k)) for x, y, q, k in fairy[::2]]), .5, 6, .5, 1.0)
    return s.image()


# -- fourth bedroom: the street in the rain ----------------------------------------------------------------


@tex.cached
def street(rect, scale=1.0, seed=12):
    """A wet street at dusk: a big tree and a lamp on the left, a flat-roofed house lit on the right."""
    s = Sheet(rect, scale)
    s.sky([(-300, (.15, .155, .185)), (0, (.19, .195, .235)), (90, (.235, .24, .295)), (170, (.33, .33, .395)), (250, (.36, .355, .42)), (330, (.30, .30, .36)), (600, (.2, .2, .24))], .30, seed, 2.0)
    r = np.random.default_rng(seed)
    s.layer(lambda p: (p.rect(1130, 238, 1186, 330, (.21, .21, .255)), p.rect(1030, 262, 1088, 346, (.17, .165, .195)), p.rect(1026, 260, 1090, 265, (.23, .225, .26)),
                       p.poly([(955, 284), (985, 272), (1022, 284), (1022, 340), (955, 340)], (.155, .155, .185)), p.rect(rect[0], 300, 960, 345, (.15, .15, .18)), p.rect(1440, 246, 1560, 350, (.17, .165, .195)), p.poly([(1430, 248), (1500, 222), (1570, 248)], (.13, .127, .15))), 1.8)
    s.foliage([(x, 306 + 8 * math.sin(x * .09), 26, 24) for x in range(int(rect[0]), 1040, 20)] + [(1110, 285, 30, 28), (1130, 310, 34, 34), (1160, 330, 26, 24), (1100, 330, 24, 26)], (.115, .118, .135), 2.2, 1, 2, 1.4)
    s.layer(lambda p: (p.rect(980, 338, 1090, 372, (.225, .185, .20)), p.rect(980, 337, 1090, 339, (.31, .285, .315)), p.rect(980, 338, 982, 374, (.29, .27, .30)), p.rect(1011, 338, 1013, 360, (.27, .25, .28))), .7)

    def house(p):
        p.poly([(1163, 199), (1200, 192), (1420, 176), (1420, 193), (1172, 209)], (.125, .12, .143)); p.line([(1163, 199.5), (1200, 192.5), (1420, 177)], (.21, .205, .24), .9); p.rect(1230, 184, 1252, 192, (.15, .15, .17))
        p.poly([(1184, 208), (1420, 192), (1420, 292), (1184, 292)], (.205, .187, .20)); p.rect(1172, 208, 1206, 292, (.165, .155, .175))
        for k in range(20):
            p.line([(1206, 209 + k * 4.2), (1420, 200 + k * 4.4)], (.178, .163, .175), .7)
        p.poly([(1206, 228), (1420, 222), (1420, 236), (1206, 240)], (.285, .275, .305))
        p.rect(1184, 268, 1420, 293, (.165, .16, .185))
        p.poly([(1171, 301), (1280, 299), (1420, 297), (1420, 304), (1173, 308)], (.335, .315, .345)); p.line([(1171, 300), (1420, 296)], (.10, .095, .11), 1.4); p.rect(1176, 307, 1420, 382, (.17, .155, .165))
        p.rect(1228, 238, 1420, 268, (.12, .11, .12))
        p.rect(1190, 316, 1258, 370, (.13, .12, .125)); p.rect(1145, 334, 1174, 374, (.14, .13, .135))
    s.layer(house, .5)

    def lights(p):
        warm = (.735, .53, .395)
        for x0, y0, x1, y1, g in [(1194, 319, 1211, 363, 1.02), (1216, 319, 1231, 363, .86), (1235, 318, 1254, 362, .90), (1148, 338, 1159, 372, .80), (1164.5, 338, 1172, 358, .78), (1245, 243, 1259, 285, .60), (1263, 241.5, 1277, 284, .66),
                                  (1234, 244, 1239.5, 285, .42), (1285, 241, 1300, 283, .7), (1330, 318, 1372, 364, .8), (1052, 314, 1063, 336, .34), (1198, 374, 1234, 378.5, .62), (965, 282, 985, 291, .24), (907, 270, 927, 279, .28), (893, 318, 898, 340, .22), (980, 343, 1000, 349, .14)]:
            p.rect(x0, y0, x1, y1, tuple(c * g for c in warm))
            p.poly([(x0, y0), (x0 + (x1 - x0) * .55, y0), (x0 + (x1 - x0) * .45, y1), (x0, y1)], tuple(c * g * k for c, k in zip(warm, (1.14, 1.2, 1.26))))
        p.poly([(1220, 335), (1225, 329), (1231, 331), (1231, 358), (1222, 356)], (.50, .345, .25)); p.poly([(1245, 319), (1254, 319), (1254, 362), (1245, 362)], (.56, .385, .275)); p.rect(1194, 360, 1254, 364, (.40, .29, .22))
    s.light(lights, .75, 12, .75, 1.0)
    s.layer(lambda p: [p.rect(1183, y, 1420, y + 1, (.20, .195, .22)) for y in (270, 276, 282)] + [p.rect(x, 268, x + 1.2, 292, (.19, .185, .21)) for x in range(1186, 1420, 13)] + [p.rect(1183, 266, 1420, 268.4, (.21, .195, .215)), p.rect(1211, 317, 1216, 366, (.17, .14, .14)), p.rect(1231, 317, 1235, 366, (.17, .14, .14)), p.rect(1259, 241, 1263, 286, (.17, .145, .15))], .45)
    s.layer(lambda p: (p.rect(1030, 262, 1088, 268, (.215, .205, .235)), p.rect(1036, 268, 1039, 338, (.255, .24, .275)), p.rect(1036, 274, 1088, 279, (.25, .235, .27)), p.rect(1036, 306, 1088, 312, (.125, .115, .135)), p.rect(1056, 287, 1059, 300, (.42, .39, .43))), .8)
    s.light(lambda p: p.rect(1144.5, 205, 1149.5, 238, (.80, .80, .90)), .8, 8, .6, .95)

    # ground: verge, road, lawn, path
    s.layer(lambda p: p.rect(rect[0], 372, rect[2], rect[3], (.205, .20, .24)), 1.5)
    s.layer(lambda p: (p.poly([(rect[0], 372), (1020, 372), (1000, 391), (rect[0], 389)], (.17, .185, .15)), p.poly([(1000, 394), (1100, 392), (rect[2], 394), (rect[2], 424), (1290, 428), (1150, 418), (1060, 410)], (.172, .176, .148)),
                       p.poly([(990, 396), (1060, 411), (1150, 419), (1290, 429), (rect[2], 425), (rect[2], 430), (1290, 434), (1140, 424), (1050, 416)], (.33, .32, .355))), 1.0)
    g = np.asarray(Image.fromarray((tex.fbm(1024, 1024, 60, 6, 4, 3) * 255).astype(np.uint8)).resize((s.w, s.h)), np.float32)[..., None] / 255
    road = np.clip((s.yy - 386) / 12, 0, 1)[..., None]
    s.a = s.a * (1 + road * (g - .5) * .55)
    pools = [(943, 405, 6, 2.6, 1), (943, 415, 6, 2.4, .8), (942, 426, 7, 3, .45), (1003, 410, 9, 1.8, .75), (1003, 417, 9, 2.0, .85), (1001, 430, 10, 2.2, .75), (1220, 441, 20, 5, .52), (1224, 459, 15, 4.5, .62), (1222, 475, 16, 2.4, .66),
             (1222, 491, 13, 4, .60), (1217, 511, 13, 4.5, .52), (1217, 532, 12, 5, .42)]
    pools = [(x + r.normal() * w * .3, y + r.normal() * h * .5, w * r.uniform(.4, .95), h * r.uniform(.25, .6), k * r.uniform(.45, .85)) for x, y, w, h, k in pools for _ in range(4)]
    s.light(lambda p: [p.dot(x, y, w, tuple(k * c for c in (.86, .66, .52)), h) for x, y, w, h, k in pools], 1.0, 8, .30, .80)
    s.ripples([(943, 392, 442, 9, (.45, .34, .27)), (1003, 400, 434, 13, (.40, .31, .24)), (907, 390, 404, 9, (.35, .34, .38)), (1222, 430, 545, 21, (.50, .38, .30)), (1206, 432, 470, 16, (.45, .34, .27)),
               (1246, 434, 496, 7, (.40, .31, .26)), (1160, 426, 470, 10, (.22, .19, .18)), (1350, 430, 540, 24, (.42, .33, .27)), (870, 388, 420, 12, (.24, .23, .26))], 5)
    streak = np.clip(np.asarray(Image.fromarray((tex.fbm(1024, 1024, 90, 5, 2, 8) * 255).astype(np.uint8)).resize((s.w, s.h)), np.float32) / 255 * 2.6 - 1, 0, 1)[..., None]
    s.a = s.a * (1 - road * .28 * streak)
    s.layer(lambda p: (p.poly([(935, 430), (985, 437), (1062, 458), (1040, 466), (960, 484), (900, 490)], (.185, .190, .155)), p.poly([(1062, 459), (1088, 463), (1101, 530), (1150, 575), (1250, 612), (840, 612), (900, 510), (930, 495), (985, 480), (1040, 466)], (.240, .225, .262)), p.line([(1088, 463), (1101, 530), (1150, 575), (1250, 612)], (.31, .295, .33), 2.2), p.poly([(990, 482), (1062, 463), (1085, 464), (1010, 492)], (.33, .30, .33))), .9)
    s.light(lambda p: (p.dot(952, 492, 26, (.24, .20, .19), 6), p.dot(1003, 508, 22, (.2, .17, .17), 6)), 5, 14, .3, .8)

    dark = (.075, .08, .088)
    s.foliage([(990, 318, 34, 22), (960, 312, 26, 22), (1115, 262, 18, 20), (1108, 345, 18, 26), (1140, 352, 20, 18), (925, 350, 44, 16), (1040, 372, 50, 9)], (.095, .10, .112), 2.2, 1.1, 8, 1.6)
    s.foliage([(1460, 260, 50, 60), (1500, 320, 60, 40), (1600, 280, 70, 60), (1690, 300, 70, 60)], (.095, .10, .112), 2.4, 1.0, 15, 1.4)
    s.foliage([(1195, 366, 14, 10), (1172, 376, 22, 16), (1258, 370, 26, 18), (1280, 380, 34, 20), (1340, 380, 40, 18)], (.085, .095, .09), 1.8, 1.1, 3, 1.3)
    s.foliage([(1020, 362, 20, 14), (1060, 368, 26, 12), (985, 382, 24, 8)], (.105, .115, .11), 1.8, 1, 4, 1)
    s.foliage([(868, 138, 30, 26), (892, 165, 26, 24), (850, 175, 40, 50), (905, 205, 34, 28), (925, 225, 22, 24), (870, 240, 46, 40), (900, 268, 36, 24), (850, 300, 34, 34), (800, 200, 60, 90), (740, 220, 60, 100)], dark, 2.8, 1.15, 5, 1.9, trunk=(872, 250, 876, 420, 8))
    s.foliage([(862, 425, 26, 22), (890, 444, 40, 28), (870, 474, 44, 30), (925, 462, 32, 22), (955, 470, 34, 16), (840, 484, 44, 34), (790, 450, 60, 60)], (.092, .096, .108), 2.6, 1.35, 6, 1.2)
    s.foliage([(985, 450, 34, 9), (1008, 458, 34, 6), (952, 440, 18, 7)], (.165, .170, .135), 1.3, 1.1, 9, .8)
    s.layer(lambda p: (p.line([(948, 378), (948, 214)], (.165, .16, .185), 4), p.line([(948, 216), (950, 204), (957, 195), (968, 190), (978, 189)], (.155, .15, .175), 3.2)), .6)
    s.light(lambda p: p.dot(983, 191, 7, (1, .96, .90), 3.8), .9, 14, 1.8, 1.0)
    s.layer(lambda p: p.dot(988, 208, 38, (.27, .26, .28), 34), 24, True)
    s.light(lambda p: (p.dot(951, 318, 3.6, (1, .76, .5)), p.dot(933, 322, 3.6, (1, .76, .5)), p.dot(907, 349, 3.0, (.95, .95, 1), 3.0), p.dot(1026, 325, 2.8, (.9, .9, 1)), p.dot(1190, 247, 2.6, (.9, .9, .95)), p.dot(1005, 358.5, 6, (.80, .60, .44), 1.5), p.dot(968, 344, 6, (.34, .24, .16), 3),
                       p.dot(853, 326, 2, (.8, .8, .9)), p.dot(1251, 474, 2.6, (.9, .85, .85), 2.4)), .9, 9, .8, 1)
    s.layer(lambda p: p.dot(908, 352, 9, (.36, .35, .43), 8), 4, True, .8)
    return s.image(.35)
