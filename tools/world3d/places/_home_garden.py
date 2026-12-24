"""What grows in front of the house, leaf by leaf. Its light is the painter's: every leaf carries its tone (`TONE`: where the
garden lamps fall, in his pixels) through a colour ramp, so blades stay crisp and dark hearts stay dark."""

from __future__ import annotations

import math

import numpy as np

from kw3d import tex
from kw3d.core import mat, mesh_obj, tag

OLIVE, BLUE, CREAM, BARK = range(4)


@tex.cached
def leaf_ramp(size=256):
    """Tone (across, dark to lit) for four kinds: olive leaves, blue-green ones, pale strappy ones, bark."""
    rows = (((15, 15, 17), (32, 31, 27), (64, 57, 40), (122, 105, 70), (190, 166, 116)),
            ((15, 15, 17), (28, 28, 27), (49, 47, 40), (82, 77, 58), (136, 126, 96)),
            ((19, 18, 18), (48, 42, 33), (94, 80, 55), (148, 126, 86), (204, 178, 128)),
            ((22, 19, 20), (52, 42, 38), (112, 86, 68), (178, 140, 108), (226, 188, 148)))
    t = np.linspace(0, 1, size)
    a = np.stack([np.stack([np.interp(t, (0, .25, .5, .75, 1), [c[k] / 255 for c in row]) for k in range(3)], -1) for row in rows])
    return np.repeat(np.clip(a * 1.14, 0, 1), 16, 0)      # the app's picture comes out a little darker than its paint


class Leaves:
    """Gathers painted faces: points with a tone (0..1) and a kind, as one mesh that keeps its own light."""

    def __init__(self, seed=1):
        self.v, self.f, self.uv, self.r = [], [], [], np.random.default_rng(seed)

    def face(self, pts, tones, kind):
        n = len(self.v)
        self.v += [tuple(p) for p in pts]
        self.uv += [(.5 / 256 + min(max(float(t), 0), 1) * 255 / 256, 1 - (kind + .5) / 4) for t in tones]
        self.f.append(tuple(range(n, n + len(pts))))

    def blade(self, foot, way, length, width, tone, kind=OLIVE, droop=.6, seg=4, fat=.45, lit=1.0, fold=.25):
        """One leaf from `foot` along `way`, bending down by `droop`; `tone(p)` is the light at a point; `fat` where it is widest."""
        way = np.asarray(way, float); way = way / np.linalg.norm(way)
        side = np.cross(way, (0, 0, 1.0)); n = np.linalg.norm(side)
        side = side / n if n > .05 else np.array((1.0, 0, 0))
        up = np.cross(side, way)
        t = np.linspace(0, 1, seg + 1)
        mid = np.asarray(foot) + np.outer(t, way) * length + np.outer(t ** 2, (0, 0, -1.0)) * length * droop * .5
        mid[:, 2] = np.maximum(mid[:, 2], .02)
        w = np.where(t < fat, .35 + .65 * np.sin(t / fat * np.pi / 2), np.cos((t - fat) / (1 - fat) * np.pi / 2) ** .8) * width / 2
        k = np.array([tone(p) for p in mid]) * (.42 + .75 * t) * lit
        a, b = (1.18, .70) if self.r.random() < .5 else (.72, 1.12)
        for s, q in ((-1, a), (1, b)):
            e = mid + side * (w * s)[:, None] + up * (w * fold)[:, None]
            for i in range(seg):
                p = (mid[i], e[i], e[i + 1], mid[i + 1]) if i < seg - 1 else (mid[i], e[i], mid[i + 1])
                z = (k[i] * q, k[i] * q * 1.12, k[i + 1] * q * 1.12, k[i + 1] * q) if i < seg - 1 else (k[i] * q, k[i] * q * 1.12, k[i + 1] * q * 1.15)
                self.face(p, z, kind)

    def clump(self, x, y, n, h, w, tone, kind=OLIVE, spread=.8, droop=.7, foot=.07, lit=1.0, seg=4, fat=.4):
        """Straps from one crown: the inner ones stand, the outer ones lie over."""
        for i in range(n):
            a = self.r.random() * 6.283; q = self.r.random() ** .7 * spread
            way = (math.cos(a) * q, math.sin(a) * q, 1.02 - .55 * q)
            self.blade((x + math.cos(a) * foot * q, y + math.sin(a) * foot * q, .01), way, h * (.72 + .45 * self.r.random()), w * (.75 + .5 * self.r.random()), tone, kind,
                       droop * q * (.45 + .7 * self.r.random()), seg, fat, lit * (.62 + .75 * self.r.random() ** 1.5))

    def mound(self, x, y, wide, h, n, leaf, tone, kind=OLIVE, deep=None, lit=1.0, floor=.02):
        """A shrub: small leaves over a dark heart, a few of them wet and shining."""
        deep = deep or wide * .8
        for _ in range(n):
            d = self.r.normal(0, 1, 3); d[2] = abs(d[2]) * .9; d /= np.linalg.norm(d)
            q = (.62 + .42 * self.r.random()) * (1 + .10 * math.sin(d[0] * 9 + x * 5) + .08 * math.sin(d[2] * 11 + x))
            p = np.array((x, y, floor)) + d * q * (wide / 2, deep / 2, h)
            way = d * .9 + self.r.normal(0, .45, 3) + (0, 0, .25)
            self.blade(p, way, leaf * (.7 + .7 * self.r.random()), leaf * .40, tone, kind, .5, 2, .45, lit * (.55 + .95 * self.r.random() ** 2.2))

    def heart(self, x, y, wide, h, tone=.10, kind=BLUE, deep=None):
        """The dark inside of a bush, so nothing shows through it."""
        u, v = 10, 5; deep = deep or wide * .8
        P = [[(x + math.cos(i / u * 6.283) * math.cos(j / v * 1.571) * wide / 2 * (1 + .12 * math.sin(i * 2.4 + j)), y + math.sin(i / u * 6.283) * math.cos(j / v * 1.571) * deep / 2, math.sin(j / v * 1.571) * h) for i in range(u)] for j in range(v + 1)]
        for j in range(v):
            for i in range(u):
                q = (P[j][i], P[j][(i + 1) % u], P[j + 1][(i + 1) % u], P[j + 1][i])
                self.face(q, [tone * (.6 + .6 * (j + d) / v) for d in (0, 0, 1, 1)], kind)

    def stem(self, pts, r0, r1, tone, sides=5):
        """A twig along points, lit from the left and in front."""
        p = np.asarray(pts, float); n = len(p)
        rad = np.linspace(r0, r1, n)
        rings = []
        for i in range(n):
            d = p[min(i + 1, n - 1)] - p[max(i - 1, 0)]; d /= np.linalg.norm(d)
            a = np.cross(d, (0, 1.0, 0)); a /= np.linalg.norm(a); b = np.cross(d, a)
            rings.append([(p[i] + (a * math.cos(q) + b * math.sin(q)) * rad[i], a * math.cos(q) + b * math.sin(q)) for q in np.arange(sides) / sides * 6.283])
        for i in range(n - 1):
            for j in range(sides):
                q = [rings[i][j], rings[i][(j + 1) % sides], rings[i + 1][(j + 1) % sides], rings[i + 1][j]]
                self.face([c for c, _ in q], [tone(c) * (.62 + .42 * float(m @ np.array((-.75, -.62, .2)))) for c, m in q], BARK)

    def drops(self, pts, size, right, tone=1.0, kind=CREAM):
        """Wet specks that catch a lamp."""
        for p in pts:
            s = size * (.5 + self.r.random()); a = np.asarray(right) * s
            u = np.array((0, 0, s * (.7 + self.r.random())))
            self.face((p - a, p + a, p + a * .7 + u, p - a * .7 + u), [tone * (.6 + .4 * self.r.random())] * 4, kind)

    def mesh(self, name):
        m = mat("leaf-painted", (1, 1, 1), 1.0, image=leaf_ramp(), double=True)
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
        o = mesh_obj(name, self.v, self.f, m, self.uv)
        return tag(o, light="vertex", given=1.0)


def lamps(eye, base, pools):
    """The light on the plants as the painter drew it: `pools` = (x, y, across, down, strength) in his pixels."""
    q = np.array(pools, float)

    def tone(p):
        x, y = eye.see(np.asarray(p)[None])[0]
        return base + float((q[:, 4] * np.exp(-((x - q[:, 0]) / q[:, 2]) ** 2 - ((y - q[:, 1]) / q[:, 3]) ** 2)).sum())
    return tone


def bed(eye):
    """The planting under the windows, from the steps to the fence: strappy clumps, pale lit ones before them, low shrubs between."""
    g = Leaves(5); r = g.r
    tone = lamps(eye, .19, [(726, 488, 26, 18, .56), (792, 470, 40, 22, .20), (838, 466, 22, 18, .34), (884, 480, 32, 17, .60), (978, 484, 42, 14, .60), (948, 472, 24, 14, .28), (1060, 468, 60, 24, .10)])
    at = lambda px, py=500, back=0.0: (lambda p: (p[0] + back * .5, p[1] + back))(eye.on(px, py, z=0))
    for px, py, wide, h in ((765, 503, .95, .42), (812, 500, .95, .46), (850, 500, .8, .34), (895, 497, .95, .42), (935, 495, .85, .42), (1010, 491, 1.0, .40), (1050, 490, 1.0, .46), (1085, 489, .75, .36)):
        x, y = at(px, py, .35); g.heart(x, y, wide * 1.05, h, .11, OLIVE)
    # the big dark clump by the steps, and the ones behind
    for px, py, back, n, h, w, sp, kind, lit in ((748, 503, .20, 84, .80, .070, .95, OLIVE, 1.25), (888, 497, .62, 64, .92, .062, .8, OLIVE, 1.15), (925, 497, .30, 66, .74, .054, .9, BLUE, 1.25),
                                                 (842, 500, .20, 46, .72, .040, .85, OLIVE, 1.0), (1012, 491, .3, 48, .68, .042, .9, BLUE, 1.05), (1052, 490, .35, 54, .76, .042, .9, OLIVE, .90), (1083, 489, .25, 46, .62, .040, .95, OLIVE, .85), (806, 499, .4, 46, .74, .042, .85, BLUE, .85), (975, 494, .4, 36, .60, .036, .9, OLIVE, .8)):
        g.clump(*at(px, py, back), int(n * 1.5), h * 1.06, w * 1.18, tone, kind, sp, .8, .10, lit)
    # the pale ones in the lamplight
    for px, py, back, n, h, w, sp, lit in ((728, 508, .04, 40, .42, .034, 1.0, 1.0), (868, 500, .06, 34, .46, .036, 1.05, .9), (952, 496, .05, 26, .42, .034, 1.0, .8)):
        g.clump(*at(px, py, back), int(n * 1.5), h, w * 1.1, tone, CREAM, sp, .8, .08, lit)
    # leafy ones that catch the lamps: long pointed leaves, tier over tier
    for px, py, back, wide, h, n, leaf, lit in ((880, 501, .02, .74, .40, 300, .125, 1.0), (902, 500, -.02, .50, .24, 150, .105, 1.05), (724, 508, .0, .46, .24, 120, .11, .95), (978, 495, .02, .78, .27, 270, .11, 1.05), (950, 497, .02, .50, .26, 120, .11, .8)):
        g.mound(*at(px, py, back), wide, h, n, leaf, tone, CREAM, None, lit)
    # shrubs between, and a low hem of small leaves along the grass
    for px, py, back, wide, h, n, leaf, kind, lit in ((806, 500, .15, .85, .52, 250, .085, OLIVE, 1.0), (850, 500, .05, .6, .26, 150, .06, CREAM, .7), (822, 504, -.05, .9, .17, 190, .055, BLUE, 1.35), (1030, 490, .1, 1.0, .46, 260, .085, BLUE, 1.0), (1070, 489, .1, .95, .44, 240, .085, OLIVE, .9), (760, 505, .0, .8, .20, 140, .07, OLIVE, .9), (930, 497, .0, .8, .2, 150, .06, OLIVE, 1.0)):
        g.mound(*at(px, py, back), wide, h, n, leaf, tone, kind, None, lit)
    for px in np.linspace(712, 1098, 330):
        x, y = at(px + r.normal(0, 3), 509 - (px - 705) * .047, abs(r.normal(0, .10)))
        way = np.array((r.normal(0, .8), -.5 + r.normal(0, .4), .7))
        g.blade((x, y, .02), way, .07 + .10 * r.random(), .022, tone, (OLIVE, BLUE, CREAM)[r.integers(3)], .6, 2, .4, .6 + .9 * r.random())
    q = np.stack([r.uniform(715, 1092, 150), r.uniform(452, 505, 150)], 1)
    q = [np.array(eye.on(*p, y=eye.on(p[0], 500, z=0)[1] - .15)) for p in q]
    g.drops([p for p in q if p[2] < .55], .0075, eye.right, .9)
    return g.mesh("garden-bed")


STEMS = [[(972.5, 477), (973.3, 455), (973.3, 441), (974, 422), (973, 400), (972, 377), (974, 352), (976, 325)], [(969, 470), (966, 447), (964, 432), (961.7, 420), (957.5, 400), (951.7, 380), (945, 360), (940, 338)],
         [(979.7, 475), (983, 452), (985, 437), (985, 428), (988, 417), (989, 403), (991, 387), (996, 362), (1000, 338)], [(973.3, 441), (964, 428), (959, 418), (950, 413), (944, 407), (936, 401), (928, 398)], [(974, 422), (966, 407), (960, 400), (948, 388), (936, 378)],
         [(962.5, 422), (968, 403), (971, 397), (970, 384), (966, 366), (962, 345)], [(985, 437), (997.5, 418), (1010, 409), (1020, 402), (1030, 396)], [(988, 417), (998, 405), (1007, 390), (1015, 380), (1026, 366)], [(985, 428), (983, 417), (981, 408), (979, 398)],
         [(974, 420), (981, 409), (986, 400)], [(973, 392), (977.5, 388), (982, 380), (986, 360), (988, 330)], [(972, 377), (964, 362), (955, 345), (950, 322)], [(991, 387), (1002, 372), (1016, 352), (1024, 336)], [(951.7, 380), (940, 372), (928, 362), (920, 352)]]


def tree(eye, depth=3.42):
    """The little tree lit from its foot: thin pale stems that fork and fork, an airy round crown, dark above and golden below."""
    g = Leaves(9); r = g.r
    light = lambda z: .20 + .84 * math.exp(-(max(z - .25, 0) / 1.25) ** 2)
    tips = []
    for n, path in enumerate(STEMS):
        a, q = r.uniform(-1, 1), np.linspace(0, 1, len(path))
        lean = np.zeros(len(path)) if n < 3 else None
        off = (a * .55 * q ** 1.5) if lean is not None else (a * .30 + (r.uniform(-1, 1) * .55) * q ** 1.3) * min(1, n)
        pts = np.array([eye.on(x, y, y=depth + float(np.atleast_1d(off)[i])) for i, (x, y) in enumerate(path)])
        thick = .0165 if n < 3 else .0085
        g.stem(pts, thick, .0035, lambda p: light(p[2]) * .92, 6)
        for i in range(2, len(pts)):
            tips.append(pts[i])
            for _ in range(2):
                e = pts[i] + (r.normal(0, .17), r.normal(0, .17), .10 + .16 * r.random())
                g.stem([pts[i], (pts[i] + e) / 2 + (0, 0, .015), e], .0035, .002, lambda p: light(p[2]) * .5, 4); tips.append(e)
    mid = np.array(eye.on(976, 350, y=depth)); size = np.array((.80, .72, .74))
    crown = lambda p: float((((p - mid) / size) ** 2).sum())
    heads = [mid + size * d / np.linalg.norm(d) * (.25 + .60 * r.random() ** .6) for d in r.normal(0, 1, (84, 3))] + [np.array(t) for t in tips if t[2] > 1.0]
    for h in heads:
        glow = r.random() < .42
        for _ in range(32):
            p = h + r.normal(0, .115, 3)
            if crown(p) > 1.25 or p[2] < .85:
                continue
            up = (p[2] - 1.0) / 1.4
            k = .11 + .10 * r.random() + (1.0 * r.random() ** 1.1 if glow else .25 * r.random()) * math.exp(-(max(up, 0) / .50) ** 2)
            way = (p - mid) * .5 + r.normal(0, .5, 3)
            g.blade(p, way, .070 + .050 * r.random(), .038, lambda _p, k=k: k * 1.05, OLIVE if k < .45 else CREAM if r.random() < .22 else OLIVE, .4, 2, .45, 1.0, .1)
    q = mid + r.normal(0, .42, (90, 3))
    g.drops([p for p in q if crown(p) < 1.1], .0065, eye.right, .85)
    return g.mesh("little-tree")


def drive_plant(eye):
    """The big plant beside the drive: two whorls of broad pointed leaves over a dark leafy foot."""
    g = Leaves(13); r = g.r
    x0, y0 = eye.on(52, 612, z=0)[:2]
    depth = float((np.array((x0, y0, 0)) - np.array(eye.at)) @ np.array(eye.f))
    put = lambda px, py, off=0.0: np.array(eye.at) + np.array(eye.ray(px, py)) * (depth + off)
    k = 1241 / depth                                      # pixels to the metre there

    def leaf(a, b, w, tone, off=0.0, kind=OLIVE, droop=.18):
        p, q = put(*a, off * .3), put(*b, off)
        L = np.linalg.norm(q - p)
        way = (q - p) / L + (0, 0, droop * .5)
        g.blade(p, way, L * 1.02, w / k, lambda _p: tone * 1.15, kind, droop, 6, .5, 1.0, .18)
    for i, (x, y, w) in enumerate(((2, 468, 12), (17, 470, 9), (30, 470, 11), (62, 464, 12), (52, 474, 8), (74, 482, 13), (78, 491, 8), (92, 497, 11), (97, 511, 9), (-14, 484, 12), (12, 512, 8), (-22, 505, 12))):
        leaf((26 + r.normal(0, 2), 530), (x, y), w, .56 + .07 * r.normal(), r.uniform(-.25, .25))
    for x, y, w in ((91, 521, 14), (105, 528, 9), (100, 545, 11), (84, 556, 9), (140, 559, 6), (117, 548, 5), (88, 583, 6), (108, 590, 5), (72, 536, 9), (46, 569, 12), (92, 575, 5), (128, 566, 4), (100, 598, 5), (76, 600, 6)):
        leaf((58 + r.normal(0, 4), 556 + r.normal(0, 3)), (x, y), w, .54 + .08 * r.normal(), r.uniform(-.3, .2), CREAM if x > 115 else OLIVE)
    for _ in range(46):                                   # and round the back, for whoever walks past
        a = r.random() * 6.283; q = .35 + .55 * r.random()
        g.blade((x0 + math.cos(a) * .05, y0 + .15 + math.sin(a) * .05, .28 + .30 * r.random()), (math.cos(a) * q, abs(math.sin(a)) * q + .1, 1 - q * .7), .30 + .14 * r.random(), .055, lambda p: .36 + .12 * r.random(), OLIVE, .5, 5, .5)
    g.heart(x0 - .02, y0 + .12, .62, .36, .07, OLIVE, .5)
    for _ in range(330):                                  # the dark round leaves of its foot
        d = r.normal(0, 1, 3); d[2] = abs(d[2]) * .8; d /= np.linalg.norm(d)
        p = np.array((x0 - .02, y0 + .10, .02)) + d * (.42, .36, .50) * (.85 + .3 * r.random())
        g.blade(p, d + r.normal(0, .5, 3), .085 + .05 * r.random(), .058, lambda _p, k=.22 + .26 * r.random() ** 1.5: k, BLUE, .5, 3, .5)
    for _ in range(130):                                  # trailing grassy ones toward the drive
        x, y = eye.on(r.uniform(62, 150), r.uniform(585, 615), z=0)[:2]
        g.blade((x, y, .01), (r.normal(.4, .6), r.normal(0, .5), .5), .12 + .14 * r.random(), .012, lambda _p, k=.22 + .34 * r.random() ** 2: k, OLIVE, .9, 3, .4)
    q = [put(r.uniform(0, 130), r.uniform(500, 590), r.uniform(-.4, -.1)) for _ in range(26)]
    g.drops(q, .0055, eye.right, .8)
    return g.mesh("drive-plant")


@tex.cached
def tuft_strokes(color, tip, blades=22, seed=3, w=2048, h=256):
    """Eight tufts of short wet turf side by side, dark at the root, some blades pale; cut out by alpha."""
    from PIL import Image, ImageDraw
    r = tex.rng(seed); k = 2
    img, al = Image.new("RGB", (w * k, h * k), tuple(int(c * 150) for c in color)), Image.new("L", (w * k, h * k), 0)
    d, m = ImageDraw.Draw(img), ImageDraw.Draw(al)
    c, H = w * k / 8, h * k
    for cell in range(8):
        for _ in range(blades):
            L, a, W = H * (.35 + .6 * r.random()), r.normal(0, .5), c * .020 * (.7 + .8 * r.random())
            x = c * (.18 + .64 * r.random()); dim = .5 + .8 * r.random(); g = .55 * r.random() ** 4
            t = np.linspace(0, 1, 7)
            X = np.clip(x + np.sin(a) * t ** 1.4 * L * .6, c * .03, c * .97) + cell * c; Y = H - t * L * math.cos(a * .6)
            for j in range(6):
                q = [(X[j] - W * (1 - t[j]), Y[j]), (X[j] + W * (1 - t[j]), Y[j]), (X[j + 1] + W * (1 - t[j + 1]), Y[j + 1]), (X[j + 1] - W * (1 - t[j + 1]), Y[j + 1])]
                tone = np.asarray(color) * (.72 + .30 * dim) * (.62 + .5 * t[j]) * (1 - g) + np.asarray(tip) * g
                d.polygon(q, fill=tuple(int(255 * min(1, v)) for v in tone)); m.polygon(q, fill=255)
    out = img.resize((w, h), Image.LANCZOS); out.putalpha(al.resize((w, h), Image.LANCZOS))
    return out


@tex.cached
def turf_strokes(color, size=1024, seed=15):
    """Mown grass seen from above: short leaning strokes, dark between, a pale one here and there."""
    from PIL import Image, ImageDraw
    r = tex.rng(seed); c = np.asarray(color)
    im = Image.new("RGB", (size, size), tuple(int(255 * v * .7) for v in c)); d = ImageDraw.Draw(im)
    for i in range(30000):
        x, y = r.random(2) * size; a = r.normal(0, .8); L = 7 + 13 * r.random()
        k = (.45 + .5 * i / 30000 + .55 * r.random() ** 2) * (1.5 if r.random() < .04 else 1)
        dx, dy = math.sin(a) * L, -math.cos(a) * L
        for ox in (0, -size) if x + 30 > size or x < 30 else (0,):
            for oy in (0, size) if y < 30 else (0,):
                d.line((x + ox, y + oy, x + ox + dx, y + oy + dy), fill=tuple(int(255 * min(1, v * k)) for v in c * (1, .98, .92 + .1 * r.random())), width=int(r.integers(1, 4)))
    return np.asarray(im, float) / 255 * (.93 + .14 * tex.fbm(size, size, 5, 5, 4, seed))[..., None]


def inside(outline, p):
    """Which of the points `p` (N, 2) lie inside a polygon."""
    q = np.asarray(outline, float); a, b = q, np.roll(q, -1, 0)
    x, y = p[:, :1], p[:, 1:]
    cut = (a[:, 1] > y) != (b[:, 1] > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = a[:, 0] + (y - a[:, 1]) / (b[:, 1] - a[:, 1]) * (b[:, 0] - a[:, 0])
    return (cut & (x < at)).sum(1) % 2 == 1


def lawn(name, outline, count, eye, color, tip, seed=1, tall=.052, z=.018, bare=()):
    """Turf inside a polygon (metres): the ground, drawn, and tufts standing on it, as many to a square of the painter's picture near as far,
    with a ragged row along the edge. `bare` = (x, y, radius) kept free."""
    from kw3d.plants import Greenery
    ground = mat("front-lawn", (1, 1, 1), 0.95, image=turf_strokes(color), scale=(1 / 2.2, 1 / 2.2))
    o = [mesh_obj(name, [(x, y, z) for x, y in outline], [tuple(range(len(outline)))], ground)]
    r = np.random.default_rng(seed); q = np.array(outline, float); lo, hi = q.min(0), q.max(0)
    pts = np.zeros((0, 2))
    while len(pts) < count:
        p = r.uniform(lo, hi, (count * 6, 2)); far = np.hypot(*(p - np.array(eye.at)[:2]).T)
        p = p[(r.random(len(p)) < np.clip(5 / far, 0, 1) ** 1.5) & inside(outline, p)]
        pts = np.concatenate([pts, p])
    pts = pts[:count]
    for a, b in zip(q, np.roll(q, -1, 0)):
        n = int(np.linalg.norm(b - a) * 16)
        pts = np.concatenate([pts, a + (b - a) * r.random((n, 1)) + r.normal(0, .012, (n, 2))])
    for x, y, k in bare:
        pts = pts[np.hypot(pts[:, 0] - x, pts[:, 1] - y) > k]
    far = np.hypot(*(pts - np.array(eye.at)[:2]).T); n = len(pts)
    g = Greenery(seed); k = (.7 + .6 * r.random(n)) * tall * (1 + .035 * far)
    turn = np.where(r.random(n) < .5, 1, -1) * math.pi / 2 + r.normal(math.radians(-32), .6, n)
    g.cards(np.c_[pts, np.full(n, z + .003)], turn, 1.45 - .4 * r.random(n), k, k * 2.6, 8, 1, .25, 0.0, 0, None, 1, True)
    m = mat("front-lawn-tufts", (1, 1, 1), 0.9, image=tuft_strokes(color, tip), double=True, alpha_image="cut", cut=8)
    t = g.mesh("lawn-tufts", m)
    t.visible_diffuse = t.visible_shadow = False
    return o + [t]
