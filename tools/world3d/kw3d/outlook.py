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
        wall, roof, trim = (.185, .17, .18), (.13, .125, .15), (.30, .29, .345)
        p.poly([(964, 213), (1016, 186), (1072, 210), (1072, 216), (1016, 193), (966, 219)], trim)
        p.poly([(972, 216), (1016, 192), (1066, 214), (1066, 322), (972, 322)], wall)
        p.poly([(940, 246), (972, 238), (1070, 238), (1078, 246)], roof); p.rect(946, 246, 1072, 322, (.15, .14, .15))
        p.rect(984, 246, 1012, 318, (.11, .10, .11)); p.rect(1014, 250, 1018, 318, trim); p.rect(980, 250, 984, 318, trim)
        p.rect(1147, 204, 1242, 330, (.125, .12, .14)); p.poly([(1140, 206), (1160, 196), (1232, 196), (1250, 206)], roof)
        p.rect(1146, 231, 1242, 247, (.30, .285, .345)); p.rect(1150, 247, 1240, 250, (.10, .10, .12))
        for x in (1330, 1520):
            p.poly([(x - 14, 226), (x + 50, 194), (x + 116, 226)], roof); p.rect(x, 224, x + 102, 330, (.15, .14, .155))
    s.layer(houses, 1.3)

    def lights(p):
        warm = (.90, .61, .42)
        for x0, y0, x1, y1, g in [(1003, 214, 1012, 227, .95), (1015, 214, 1022, 227, .75), (954, 257, 962, 281, .8), (964, 257, 971, 281, .62), (992, 257, 1008, 271, .85),
                                  (1027, 257, 1036, 276, .55), (1126, 253, 1138, 276, .9), (1208, 263, 1238, 289, .62), (1000, 274, 1010, 281, .5), (1345, 250, 1362, 276, .7), (1420, 250, 1440, 276, .5),
                                  (1556, 246, 1580, 270, .7)]:
            p.rect(x0, y0, x1, y1, tuple(c * g * .8 for c in warm))
            p.dot(x0 + (x1 - x0) * .55, y0 + (y1 - y0) * .35, (x1 - x0) * .3, (1.0 * g, .84 * g, .66 * g), (y1 - y0) * .22)       # its lamp
        p.rect(1200, 207, 1221, 228, (.62, .36, .22))
        for x, y, q, g in [(853, 264, 3, .7), (907, 287, 3, .85), (1104, 256, 3, .8), (1259, 316, 4, .9), (1262, 322, 3, .6), (947, 311, 2, .5), (960, 299, 3, .3), (1218, 268, 5, .5), (1001, 267, 4, .8)]:
            p.dot(x, y, q, tuple(c * g for c in (1, .80, .58)))
    s.light(lights, 1.6, 13, 1.15, 1.1)
    s.layer(lambda p: [p.rect(x, a, x + 1.4, b, (.10, .09, .10)) for x, a, b in ((1210.5, 206, 229), (1222.5, 262, 290), (1007.4, 213, 228), (962, 256, 282))] + [p.rect(1000, 219.5, 1023, 220.7, (.12, .1, .1)), p.rect(1206, 275, 1240, 276, (.12, .1, .1))], .5)

    s.layer(lambda p: (p.rect(rect[0], 316, rect[2], 340, (.105, .115, .115)), p.rect(rect[0], 336, rect[2], rect[3], (.175, .175, .205)), p.rect(rect[0], 333, rect[2], 337, (.215, .215, .245))), 2.4)
    s.mirror(338, 420, .42, (7, 1.6), .9, .72)
    s.ripples([(1003, 326, 372, 14, (.56, .44, .36)), (1222, 338, 372, 14, (.52, .41, .33)), (1134, 338, 366, 9, (.34, .27, .22)), (960, 330, 360, 12, (.26, .21, .2)), (1183, 346, 372, 8, (.2, .2, .23))], 3)
    s.foliage([(x, 316 + 4 * math.sin(x), 24, 13) for x in range(int(rect[0]), int(rect[2]), 30) if not 985 < x < 1020], (.075, .082, .085), 1.8, 1, 3, 1.4)
    s.foliage([(862, 140, 30, 26), (893, 160, 32, 26), (915, 200, 22, 16), (845, 185, 40, 44), (880, 225, 44, 40), (850, 270, 44, 44), (905, 290, 34, 26), (800, 170, 60, 70), (740, 190, 60, 80)], dark, 2.6, 1.1, 4, 1.8, trunk=(868, 200, 870, 345, 7))
    s.foliage([(1050, 158, 20, 26), (1100, 170, 30, 28), (1098, 205, 40, 30), (1060, 200, 22, 26)], dark, 2.4, 1, 5, 2.2)
    s.foliage([(1270, 160, 40, 36), (1240, 172, 26, 20), (1290, 215, 46, 42), (1262, 262, 22, 26), (1370, 150, 60, 50), (1460, 190, 50, 50)], dark, 2.6, 1, 6, 1.8, trunk=(1280, 200, 1282, 330, 6))

    s.layer(lambda p: (p.line([(1183, 366), (1183, 146)], (.38, .37, .42), 4.0), p.line([(1183, 148), (1180, 139), (1172, 132), (1158, 126), (1143, 123)], (.38, .37, .42), 3.4)), .6)
    s.light(lambda p: p.dot(1134, 124, 8.5, (1, .93, .80), 3.6), .9, 13, 1.7, 1.0)
    s.layer(lambda p: p.dot(1140, 134, 26, (.20, .185, .19), 20), 20, True)
    return s.image(.75)


# -- massage room: the pool below ------------------------------------------------------------------------


@tex.cached
def poolside(rect, scale=1.0, seed=9):
    """The back of a two-storey house in the rain, lamps on, its lit pool and garden below."""
    s = Sheet(rect, scale)
    s.sky([(-300, (.16, .16, .20)), (0, (.21, .21, .26)), (70, (.28, .28, .345)), (130, (.36, .36, .43)), (220, (.22, .22, .28)), (600, (.1, .1, .12))], .38, seed, 1.9)
    # long bands of cloud, drawn up toward the right
    s.layer(lambda p: [p.poly([(x, y), (x + w * .5, y - w * .10 - h), (x + w, y - w * .22), (x + w * .5, y - w * .10 + h)], c) for x, y, w, h, c in (
        (1090, 96, 210, 9, (.17, .17, .215)), (1040, 40, 260, 8, (.18, .18, .225)), (1120, 122, 180, 7, (.33, .33, .395)), (1000, 86, 200, 6, (.30, .30, .365)), (1080, 66, 240, 6, (.27, .27, .335)), (860, 30, 200, 9, (.18, .18, .22)))], 7)
    r = np.random.default_rng(seed)
    s.foliage([(925, 66, 16, 16), (945, 82, 28, 22), (965, 92, 22, 18)], (.165, .165, .20), 2, 1, 1, 1.4)
    s.foliage([(1030, 140, 40, 34), (1065, 150, 34, 34), (1160, 165, 60, 26), (1220, 165, 60, 30), (1300, 160, 60, 40), (1400, 150, 80, 50), (1550, 160, 90, 50)], (.17, .17, .21), 2.2, 1, 2, 2)
    warm, glass = (.50, .405, .345), (.40, .325, .28)

    def far_houses(p):
        p.rect(1004, 142, 1090, 216, (.155, .155, .185)); p.poly([(1000, 142), (1016, 134), (1090, 134), (1090, 142)], (.13, .13, .16))
        p.rect(1010, 183, 1035, 204, (.70, .58, .47)); p.rect(1019, 183, 1022, 204, (.12, .11, .12))
        p.rect(1090, 184, 1185, 232, (.175, .17, .20)); p.rect(1004, 215, 1290, 229, (.26, .255, .295)); p.rect(1004, 229, 1290, 262, (.105, .105, .125))
        p.poly([(1155, 178), (1282, 108), (1420, 60), (1560, 178)], (.125, .125, .155)); p.poly([(1155, 178), (1560, 178), (1560, 183), (1160, 183)], (.27, .265, .30))
        p.rect(1180, 183, 1560, 229, (.235, .23, .265)); p.rect(1196, 187, 1206, 214, (.20, .195, .225)); p.rect(1196, 229, 1232, 240, (.31, .30, .34))
        p.rect(1159, 196, 1165, 214, (.74, .62, .50)); p.rect(1212, 186, 1216, 211, (.72, .60, .50)); p.rect(1262, 174, 1290, 190, (.60, .47, .37))
        for x in (1330, 1400, 1470):
            p.rect(x, 192, x + 36, 214, (.62, .5, .4))
    s.layer(far_houses, .8)
    s.layer(lambda p: [p.line([(1155 + k * 9, 178 - k * 5), (1560, 178 - k * 5)], (.155, .155, .185), .8) for k in range(1, 20)], .5)

    # the timber fence with lamps at its foot
    def fence(p):
        for k in range(12):
            q = 1 + .10 * r.normal()
            p.rect(1052, 250 + k * 4, rect[2], 253.0 + k * 4, (.25 * q, .185 * q, .16 * q))
    s.layer(fence, .5)
    s.light(lambda p: [p.dot(x, 286, 13, (.56, .37, .25), 26) for x in (1149, 1254, 1345, 1450)], 5, 12, .5, .8)

    # the house
    def house(p):
        p.poly([(700, 88), (828, 98), (897, 108), (1004, 126), (1004, 306), (700, 312)], (.235, .23, .26))
        for k in range(30):
            y = 118 + k * 3.4
            p.line([(700, y - 12), (828, y - 3), (1003, y + 2)], (.19, .185, .21) if k % 2 else (.235, .23, .255), .7)
        p.poly([(700, -28), (828, 38), (1033, 125), (1031, 131), (897, 110), (828, 99), (700, 88)], (.125, .125, .155))
        for k in range(1, 15):
            q = k / 15
            p.line([(700, -28 + 116 * q), (828, 38 + 60 * q), (828 + 205 * (.12 + .88 * q), 38 + 87 * (.12 + .88 * q) - 2)], (.175, .175, .205), .8)
        p.poly([(897, 108), (1030, 129), (1002, 133), (897, 116)], (.42, .35, .30))
        p.poly([(700, 208), (1005, 215), (1005, 229), (700, 226)], (.30, .295, .325))
        p.rect(996, 229, 1005, 304, (.36, .345, .36)); p.rect(996, 131, 1005, 215, (.26, .255, .285))
        frame = (.115, .105, .11)
        p.poly([(899, 119), (994, 129), (994, 188), (899, 181)], frame)
        for a, b in ((902, 933), (937, 961), (966, 988)):
            ya, yb = 121 + (a - 900) * .106, 121 + (b - 900) * .106
            p.poly([(a, ya), (b, yb), (b, 185 - (988 - b) * .06), (a, 185 - (988 - a) * .06)], warm)
        p.poly([(700, 108), (862, 126), (862, 158), (700, 146)], frame)
        for a, b in ((750, 820), (828, 836), (841, 858)):
            p.poly([(a, 126), (b, 128.5), (b, 153), (a, 151)], (.55, .43, .34))
        p.poly([(700, 232), (994, 231), (994, 304), (700, 309)], frame)
        for a, b, c in ((760, 808, .8), (812, 872, .9), (876, 905, .85), (910, 931, 1.08), (936, 962, 1.12), (967, 990, .55)):
            p.poly([(a, 233), (b, 233), (b, 303), (a, 305)], tuple(q * c for q in glass))
    s.layer(house, .55)

    def inside(p):
        dim, pale = (.31, .245, .215), (.80, .68, .59)
        p.rect(908, 128, 926, 160, (.76, .63, .53)); p.rect(938, 128, 960, 158, (.80, .67, .56))
        for x in range(967, 988, 3):
            p.rect(x, 131, x + 1.4, 184, (.60, .49, .41)); p.rect(x + 1.6, 131, x + 2.4, 184, (.38, .31, .27))
        p.poly([(903, 121), (933, 124), (933, 129), (903, 126)], (.60, .49, .41)); p.rect(903, 122, 907, 181, (.40, .32, .27)); p.rect(927, 126, 932, 181, (.62, .51, .43))
        for x, y, w, h, c in ((909, 172, 9, 8, .26), (920, 170, 6, 11, .36), (940, 173, 5, 9, .30), (950, 166, 3, 17, .62), (766, 262, 20, 40, .22), (816, 240, 14, 34, .52), (834, 236, 3, 66, .30), (870, 238, 5, 66, .56),
                              (914, 288, 12, 5, .20), (940, 291, 18, 3, .30), (944, 236, 3, 26, .55), (970, 238, 4, 62, .40), (979, 236, 3, 66, .22), (985, 240, 4, 62, .34)):
            p.rect(x, y, x + w, y + h, (c, c * .81, c * .68))
        p.line([(851, 233), (851, 243)], (.16, .13, .12), .8); p.dot(851, 245, 3.2, (.86, .73, .62), 2)
        p.rect(903, 168, 932, 180, (.34, .28, .24)); p.rect(938, 168, 951, 171, dim); p.rect(943, 171, 945, 176, dim); p.rect(948, 176, 960, 183, (.72, .6, .5))
        p.rect(912, 233, 930, 268, pale); p.rect(938, 236, 961, 262, pale); p.rect(941, 264, 956, 280, (.42, .36, .30)); p.rect(943, 266, 954, 278, (.62, .55, .47))
        p.rect(878, 250, 904, 300, (.48, .38, .31)); p.dot(888, 262, 4, dim, 9); p.rect(936, 283, 962, 290, (.70, .58, .47)); p.rect(911, 270, 930, 294, (.52, .43, .35))
        p.rect(842, 279, 884, 282, (.66, .54, .43))                                  # table and chairs
        for x in (846, 862, 880):
            p.rect(x, 282, x + 2, 302, dim)
        for x in (851, 869, 890):
            p.rect(x, 285, x + 12, 288, (.46, .36, .29)); p.rect(x, 275, x + 2, 303, dim); p.rect(x + 10, 285, x + 12, 303, dim)
        p.rect(958, 231, 959.5, 304, (.13, .12, .12))
    s.layer(inside, .7)
    s.layer(lambda p: [p.rect(x, y0, x + 2, y1, (.12, .11, .115)) for x, y0, y1 in ((933.5, 232, 306), (963.5, 232, 304), (874, 232, 306), (906, 232, 304), (934, 123, 184), (962, 126, 186), (947, 236, 262))], .5)
    s.light(lambda p: (p.rect(905, 124, 985, 180, (.30, .23, .17)), p.rect(860, 236, 990, 300, (.32, .24, .18))), 5, 22, .5, .3)

    # terrace
    s.layer(lambda p: p.poly([(rect[0], 304), (935, 304), (1040, 304), (rect[2], 322), (rect[2], rect[3]), (rect[0], rect[3])], (.205, .165, .165)), 1)
    s.layer(lambda p: ([p.line([(rect[0], 330 + 6 * k + k * k * 1.1), (rect[2], 318 + 7 * k + k * k * 1.9)], (.15, .125, .13), .9) for k in range(1, 12)]
                       + [p.line([(1300 - 60 * k, 318), (1290 - 118 * k, 560)], (.155, .13, .135), .8) for k in range(-6, 12)]), .5)
    s.layer(lambda p: [p.rect(x - w, 322, x + w, 356, c) for x, w, c in ((950, 26, (.45, .32, .24)), (1005, 14, (.35, .25, .2)), (1040, 5, (.5, .38, .28)), (1101, 5, (.5, .38, .28)), (1147, 9, (.40, .27, .2)))], 5, True, .75)
    s.layer(lambda p: [p.rect(x - w, y - 1.5, x + w, y + 1.5, (.30, .26, .26)) for x, y, w in zip(r.uniform(860, 1700, 60), r.uniform(330, 470, 60), r.uniform(5, 26, 60))], 2.5, True, .5)
    s.layer(lambda p: (p.poly([(933, 307), (1006, 304), (1010, 311), (933, 314)], (.47, .42, .41)), p.poly([(932, 314), (1012, 310), (1018, 317), (932, 321)], (.40, .36, .36)),
                       p.poly([(930, 321), (1020, 317), (1028, 323), (930, 329)], (.33, .30, .305)), p.line([(933, 314), (1011, 311)], (.16, .14, .15), 1), p.line([(931, 321), (1019, 317)], (.15, .13, .14), 1)), .6)
    s.layer(lambda p: p.poly([(1085, 317), (1165, 317), (1190, 328), (1085, 328)], (.13, .155, .115)), 1.5)

    # the pool
    s.layer(lambda p: (p.poly([(849, 365), (1055, 335), (1100, 336), (1290, 355), (1500, 372), (1500, 400), (1242, 438)], (.47, .45, .48)),
                       p.poly([(872, 366), (1060, 341), (1100, 342), (1290, 361), (1500, 380), (1500, 385), (1218, 426)], (.13, .16, .19))), .7)
    water = [(872, 370), (1060, 345), (1100, 346), (1290, 365), (1480, 383), (1218, 425)]
    s.layer(lambda p: p.poly(water, (.19, .305, .385)), .6)
    n = tex.fbm(s.h, s.w, 60, 18, 3, 5) if s.h == s.w else tex.fbm(max(s.h, s.w), max(s.h, s.w), 70, 22, 3, 5)[:s.h, :s.w]
    im = Image.new("L", (s.w, s.h)); ImageDraw.Draw(im).polygon([s.pt(*q) for q in water], fill=255)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(1)), np.float32)[..., None] / 255
    deep = np.clip((s.xx - 900) / 330, 0, 1)[..., None] * np.clip((s.yy - 340) / 70, 0, 1)[..., None]
    s.a = s.a * (1 + m * ((n[..., None] - .5) * .9)) + m * deep * np.array((.075, .135, .165)) * (.6 + n[..., None] * .9)
    net = np.exp(-np.abs(n - .5) * 46)[..., None]
    s.a = s.a + m * net * np.array((.07, .11, .11)) * (.3 + deep)
    r2 = np.random.default_rng(31)
    inside = [(x, y) for x, y in zip(r2.uniform(880, 1480, 900), r2.uniform(346, 424, 900)) if np.asarray(im)[min(s.h - 1, int(s.pt(x, y)[1])), min(s.w - 1, int(s.pt(x, y)[0]))] > 200]
    near = lambda y: .5 + (y - 340) / 55                                          # ripples open out toward the painter
    s.layer(lambda p: [p.line([(x - 9 * near(y) * k, y), (x, y - .8 * near(y)), (x + 8 * near(y) * k, y + .3)], c, .8 + .5 * near(y))
                       for (x, y), k, c in zip(inside, r2.uniform(.4, 1.3, 900), [(.27, .385, .455), (.165, .275, .35), (.21, .335, .415), (.32, .42, .475), (.16, .265, .34)] * 180)], .6)
    s.light(lambda p: [p.dot(x, y, w, c, h) for x, y, w, h, c in ((990, 369, 11, 2.2, (.85, .88, .72)), (1096, 365, 13, 2.6, (.8, .86, .74)), (1262, 390, 18, 4, (.78, .82, .70)), (1240, 400, 22, 3, (.24, .36, .35)), (1205, 408, 18, 2, (.18, .32, .32)))], 1.4, 9, .7, .95)
    s.layer(lambda p: [p.rect(x - 1.3, y, x + 1.3, y + 2.5, (.75, .72, .62)) for x, y0, y1 in ((1019, 346, 384), (1041, 345, 376), (1101, 346, 362), (1147, 354, 388), (1233, 366, 392), (1250, 368, 384)) for y in np.arange(y0, y1, 4.2)], .7, True, .7)

    # garden: hedges with small lamps in them, trees, the lounger
    leaf, lamp = (.080, .088, .084), (.44, .32, .19)
    s.foliage([(x, 306 + 5 * math.sin(x), 17, 14) for x in range(1020, 1300, 15)] + [(x, 300, 30, 20) for x in range(1300, 1740, 30)], leaf, 1.25, 1.1, 3, .5, (1146, 292, 16, lamp))
    s.foliage([(1030, 268, 26, 30), (1048, 250, 18, 26), (1020, 296, 22, 18)], leaf, 1.25, 1.1, 4, .5, (1030, 268, 26, lamp))
    s.foliage([(1105, 160, 22, 34), (1100, 200, 28, 38), (1118, 215, 24, 30), (1090, 232, 20, 20)], (.115, .12, .125), 1.2, 1.0, 5, .6, trunk=(1101, 235, 1101, 310, 2.2))
    s.foliage([(1262, 215, 26, 30), (1280, 240, 40, 34), (1250, 262, 20, 16), (1300, 200, 36, 30)], (.11, .115, .11), 1.4, 1.0, 6, .5, (1262, 262, 26, (.40, .29, .17)), trunk=(1282, 330, 1270, 262, 4))
    s.foliage([(1262, 330, 26, 16), (1290, 336, 30, 20)], leaf, 1.25, 1.1, 7, .5)
    s.foliage([(842, 190, 18, 30), (850, 238, 18, 22), (836, 268, 14, 20), (820, 220, 26, 60)], (.08, .085, .09), 1.4, 1.0, 8, .5, trunk=(836, 230, 832, 330, 3))
    s.foliage([(x, 324 + 4 * math.sin(x * .7), 13, 10) for x in range(826, 908, 11)], leaf, 1.25, 1.1, 9, .5)
    s.foliage([(838, 336, 20, 20), (838, 362, 18, 20), (842, 387, 22, 12), (800, 360, 40, 44)], leaf, 1.25, 1.1, 10, .5, (840, 350, 22, lamp))
    s.foliage([(1268, 385, 16, 12), (1278, 430, 34, 24), (1300, 405, 24, 22)], leaf, 2.2, 1.2, 11, .5)

    fairy = [(x + r.normal() * 14, y + r.normal() * 13, .5 + .8 * r.random(), r.uniform(.35, 1))
             for x, y, n_ in ((1032, 262, 34), (1040, 288, 16), (848, 340, 34), (842, 372, 30), (1150, 300, 18), (1100, 300, 10), (1262, 250, 22), (1230, 300, 12), (880, 316, 12))
             for _ in range(n_)]

    def lounger(p):
        c, d = (.52, .50, .54), (.33, .315, .345)
        p.poly([(1167, 322), (1200, 318), (1232, 322), (1206, 329), (1172, 327)], c); p.poly([(1200, 318), (1216, 304), (1253, 308), (1234, 322)], c)
        p.poly([(1167, 322), (1172, 327), (1206, 329), (1206, 332), (1171, 330)], d); p.poly([(1206, 329), (1232, 322), (1253, 308), (1253, 311), (1233, 326), (1206, 332)], d)
        p.poly([(1204, 317), (1212, 311), (1232, 314), (1224, 320)], (.60, .58, .62))
        for x, y in ((1175, 330), (1203, 332), (1218, 331), (1244, 318)):
            p.line([(x, y), (x, y + 11)], (.36, .34, .37), 1.3)
    s.layer(lounger, .5)
    s.light(lambda p: ([p.dot(1101, 309, 3.2, (1, .84, .60)), p.dot(1031, 306, 2.6, (.9, .74, .5)), p.dot(1149, 291, 3, (.9, .7, .45)), p.dot(1040, 304, 1.8, (.9, .74, .5))]
                       + [p.dot(x, y, q * .8, (.7 * k, .58 * k, .39 * k)) for x, y, q, k in fairy[::2]]), .5, 6, .5, 1.0)
    return s.image(.2)


# -- fourth bedroom: the street in the rain ----------------------------------------------------------------


@tex.cached
def street(rect, scale=1.0, seed=12):
    """A wet street at dusk: a big tree and a lamp on the left, a flat-roofed house lit on the right."""
    s = Sheet(rect, scale)
    s.sky([(-300, (.15, .155, .185)), (0, (.19, .195, .235)), (90, (.235, .24, .295)), (170, (.33, .33, .395)), (250, (.36, .355, .42)), (330, (.30, .30, .36)), (600, (.2, .2, .24))], .30, seed, 2.0)
    r = np.random.default_rng(seed)
    s.layer(lambda p: (p.rect(1130, 238, 1186, 330, (.21, .21, .255)), p.rect(1030, 262, 1088, 346, (.17, .165, .195)), p.rect(1026, 260, 1090, 265, (.23, .225, .26)),
                       p.poly([(955, 284), (985, 272), (1022, 284), (1022, 340), (955, 340)], (.155, .155, .185)), p.rect(rect[0], 300, 960, 345, (.15, .15, .18)), p.rect(1380, 230, 1760, 350, (.17, .165, .195))), 1.8)
    s.foliage([(x, 306 + 8 * math.sin(x * .09), 26, 24) for x in range(int(rect[0]), 1040, 20)] + [(1110, 285, 30, 28), (1130, 310, 34, 34), (1160, 330, 26, 24), (1100, 330, 24, 26)], (.115, .118, .135), 2.2, 1, 2, 1.4)
    s.layer(lambda p: (p.rect(980, 338, 1090, 372, (.185, .165, .175)), p.rect(980, 337, 1090, 340, (.25, .24, .27))), 1.2)

    def house(p):
        p.poly([(1163, 199), (1200, 192), (1420, 182), (1420, 196), (1172, 207)], (.165, .16, .185)); p.rect(1230, 184, 1252, 192, (.15, .15, .17))
        p.rect(1184, 204, 1420, 292, (.235, .22, .235)); p.rect(1184, 204, 1206, 292, (.19, .18, .20))
        for k in range(20):
            p.line([(1206, 208 + k * 4.2), (1420, 207 + k * 4.2)], (.205, .19, .205), .7)
        p.poly([(1206, 228), (1420, 222), (1420, 236), (1206, 240)], (.285, .275, .305))
        p.rect(1184, 268, 1420, 293, (.165, .16, .185))
        p.poly([(1168, 299), (1420, 290), (1420, 302), (1168, 307)], (.30, .29, .32)); p.rect(1176, 307, 1420, 382, (.17, .155, .165))
        p.rect(1228, 238, 1420, 268, (.12, .11, .12))
        p.rect(1190, 316, 1258, 370, (.13, .12, .125)); p.rect(1145, 334, 1174, 374, (.14, .13, .135))
    s.layer(house, .9)

    def lights(p):
        warm = (.80, .545, .37)
        for x0, y0, x1, y1, g in [(1193, 319, 1210, 364, 1.02), (1214, 319, 1231, 364, .95), (1236, 319, 1253, 364, .98), (1148, 338, 1159, 372, .75), (1163, 338, 1171, 372, .7), (1243, 242, 1259, 283, .74), (1263, 241, 1279, 283, .8),
                                  (1232, 242, 1240, 283, .35), (1285, 241, 1300, 283, .7), (1330, 318, 1372, 364, .8), (1052, 314, 1062, 336, .42), (1196, 373, 1234, 379, .62), (964, 280, 982, 291, .25), (908, 270, 928, 278, .3)]:
            p.rect(x0, y0, x1, y1, tuple(c * g for c in warm))
            p.poly([(x0, y0), (x1, y0), (x1 - (x1 - x0) * .4, y1), (x0, y1)], tuple(c * g * k for c, k in zip(warm, (1.12, 1.2, 1.28))))
    s.light(lights, 1.3, 14, .9, 1.05)
    s.layer(lambda p: [p.rect(1183, y, 1420, y + 1, (.20, .195, .22)) for y in (270, 276, 282)] + [p.rect(x, 268, x + 1.2, 292, (.19, .185, .21)) for x in range(1186, 1420, 13)] + [p.rect(1218, 340, 1224, 364, (.52, .40, .30))], .5)
    s.light(lambda p: p.rect(1144.5, 205, 1149.5, 238, (.80, .80, .90)), .8, 8, .6, .95)

    # ground: verge, road, lawn, path
    s.layer(lambda p: p.rect(rect[0], 372, rect[2], rect[3], (.205, .20, .24)), 1.5)
    s.layer(lambda p: (p.poly([(rect[0], 372), (1020, 372), (1000, 391), (rect[0], 389)], (.15, .165, .145)), p.poly([(1000, 394), (1100, 388), (rect[2], 384), (rect[2], 424), (1290, 428), (1150, 418), (1060, 410)], (.125, .14, .12)),
                       p.poly([(990, 396), (1060, 411), (1150, 419), (1290, 429), (rect[2], 425), (rect[2], 430), (1290, 434), (1140, 424), (1050, 416)], (.33, .32, .355))), 1.0)
    g = np.asarray(Image.fromarray((tex.fbm(1024, 1024, 60, 6, 4, 3) * 255).astype(np.uint8)).resize((s.w, s.h)), np.float32)[..., None] / 255
    road = np.clip((s.yy - 386) / 12, 0, 1)[..., None]
    s.a = s.a * (1 + road * (g - .5) * .55)
    s.ripples([(943, 392, 442, 9, (.90, .69, .54)), (1003, 400, 434, 13, (.80, .62, .48)), (907, 390, 404, 9, (.35, .34, .38)), (1222, 430, 545, 21, (.88, .67, .52)), (1206, 432, 470, 16, (.70, .53, .42)),
               (1246, 434, 496, 7, (.62, .49, .40)), (1160, 426, 470, 10, (.22, .19, .18)), (1350, 430, 540, 24, (.42, .33, .27)), (870, 388, 420, 12, (.24, .23, .26))], 5)
    streak = np.clip(np.asarray(Image.fromarray((tex.fbm(1024, 1024, 90, 5, 2, 8) * 255).astype(np.uint8)).resize((s.w, s.h)), np.float32) / 255 * 2.6 - 1, 0, 1)[..., None]
    s.a = s.a * (1 - road * .28 * streak)
    s.layer(lambda p: (p.poly([(935, 430), (985, 437), (1056, 456), (1040, 463), (930, 482), (900, 480)], (.13, .145, .125)), p.poly([(1056, 456), (1090, 462), (1090, 530), (900, 500), (930, 482), (1040, 463)], (.225, .22, .26))), 1.5)
    s.light(lambda p: (p.dot(952, 492, 26, (.24, .20, .19), 6), p.dot(1003, 508, 22, (.2, .17, .17), 6)), 5, 14, .3, .8)

    dark = (.075, .08, .088)
    s.foliage([(990, 318, 34, 22), (960, 312, 26, 22), (1115, 262, 18, 20), (1108, 345, 18, 26), (1140, 352, 20, 18), (925, 350, 44, 16), (1040, 372, 50, 9)], (.095, .10, .112), 2.2, 1.1, 8, 1.6)
    s.foliage([(1195, 366, 14, 10), (1172, 376, 22, 16), (1258, 370, 26, 18), (1280, 380, 34, 20), (1340, 380, 40, 18)], (.085, .095, .09), 1.8, 1.1, 3, 1.3)
    s.foliage([(1020, 362, 20, 14), (1060, 368, 26, 12), (985, 382, 24, 8)], (.105, .115, .11), 1.8, 1, 4, 1)
    s.foliage([(868, 138, 30, 26), (892, 165, 26, 24), (850, 175, 40, 50), (905, 205, 34, 28), (925, 225, 22, 24), (870, 240, 46, 40), (900, 268, 36, 24), (850, 300, 34, 34), (800, 200, 60, 90), (740, 220, 60, 100)], dark, 2.8, 1.15, 5, 1.9, trunk=(872, 250, 876, 420, 8))
    s.foliage([(862, 425, 26, 22), (890, 440, 34, 26), (870, 470, 40, 28), (920, 462, 24, 18), (840, 480, 40, 34), (790, 450, 60, 60)], (.082, .09, .085), 2.2, 1.2, 6, 1.6)
    s.foliage([(960, 452, 40, 12), (990, 460, 36, 9), (930, 440, 24, 12)], (.11, .125, .10), 1.8, 1.1, 9, 1.2)
    s.layer(lambda p: (p.line([(948, 378), (948, 214)], (.15, .15, .175), 4), p.line([(948, 216), (950, 204), (957, 195), (968, 190), (978, 189)], (.15, .15, .175), 3.2)), .6)
    s.light(lambda p: p.dot(983, 191, 7, (1, .96, .90), 3.8), .9, 14, 1.8, 1.0)
    s.layer(lambda p: p.dot(988, 208, 38, (.27, .26, .28), 34), 24, True)
    s.light(lambda p: (p.dot(951, 318, 3.6, (1, .76, .5)), p.dot(933, 322, 3.6, (1, .76, .5)), p.dot(907, 349, 6.5, (.95, .95, 1), 5.5), p.dot(1026, 325, 2.8, (.9, .9, 1)), p.dot(1190, 247, 2.6, (.9, .9, .95)), p.dot(1004, 358, 5, (.6, .45, .32), 3), p.dot(968, 344, 6, (.4, .28, .18), 3),
                       p.dot(853, 326, 2, (.8, .8, .9)), p.dot(1251, 474, 3, (.85, .8, .8), 2)), 1, 9, .8, 1)
    return s.image(.7)
