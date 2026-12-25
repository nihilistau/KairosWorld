"""John and Lucia's lounge: teal and mustard sofa, knitted throw, guitar, bulbs on a string, rain on the big window.

The corner where the sofa's wall meets the window's wall is the origin; the room lies west and south of it.
"""
import math
import random

import numpy as np

from kit import *

ID = 'john-lucia-lounge'
VIEW = View((-4.997, -4.574, 1.103), 44.8, -5.7, 1363)
WEST, SOUTH, TOP = -6.1, -5.5, 2.7
R = random.Random(4)


# -- surfaces ----------------------------------------------------------------------------------------------------------

def surfaces():
    wall = .5 + (noise(512, 512, 5, 1) - .5) * .1 + (noise(512, 512, 40, 2, 2) - .5) * .06
    mat('wall', '#5a5450', .92, tex=wall, height=noise(512, 512, 60, 3, 3), depth=.35, size=2.2)
    mat('trim', '#4b4745', .55)
    mat('ceiling', '#6b6763', .95, tex=.5 + (wall - .5) * .4, size=3)
    p, h = planks('#2c1d17', '#6a4631', 8, seed=5)
    mat('floor', tex=p, height=h, depth=3, rough=.42, size=(2.4, 1.2))
    p, h = grain('#3d1e0a', '#743a12', 9)
    mat('walnut', tex=p, height=h, depth=.3, rough=.3, size=(1.3, .65), coat=.35)
    mat('walnut-rim', '#c08d62', .35)
    p, h = grain('#48291a', '#6c4028', 12)
    mat('leg', tex=p, rough=.42, size=(.8, .3))
    mat('sofa-leg', '#604431', .45)
    nap = .5 + (noise(512, 512, 5, 21, 4, (3, .8)) - .5) * .42
    mat('teal', '#204b4f', .72, tex=nap, height=noise(512, 512, 90, 22, 2), depth=.6, size=.9, sheen=.5)
    mat('teal-pipe', '#3a737d', .6, sheen=.4)
    mat('teal-front', '#1a4044', .74, tex=nap, height=noise(512, 512, 90, 22, 2), depth=.6, size=.9, sheen=.4)
    mat('mustard-pipe', '#c0893a', .65)
    mat('mustard', '#8c591a', .74, tex=nap[::-1], height=noise(512, 512, 90, 23, 2), depth=.6, size=.9, sheen=.4)
    mat('ochre', '#74471d', .74, tex=nap, height=noise(512, 512, 90, 24, 2), depth=.6, size=.8, sheen=.3)
    p, h = creased('#6b451d')
    mat('pillow', tex=p, height=h, depth=1.6, rough=.74, size=1, sheen=.3)
    p, h = creased('#1e484c', 5)
    mat('pillow-dark', tex=p, height=h, depth=1.6, rough=.74, size=1, sheen=.4)
    mat('plum', '#602733', .74, tex=nap, height=noise(512, 512, 90, 25, 2), depth=.6, size=.8, sheen=.3)
    mat('black', '#17151a', .32, metal=.3)
    mat('steel', '#8d8a8c', .28, metal=.9)
    mat('chrome', '#d8d2ca', .2, metal=.35)
    mat('white-in', tex=enamel(), glow=2.4, size=1)
    mat('shade', tex=linen(), glow=4.2, size=1)                                 # over 4, so that it lets its lamp's light out; areas.js dims it
    mat('bulb', '#ffcf8a', glow=9)
    mat('lamp-bulb', '#ffd9a0', glow=14)
    mat('paper', '#a8998a', .85, tex=.46 + .08 * np.repeat(noise(8, 256, 60, 6, 1, (90, .5)), 32, 1), size=.06)
    fold = .5 + (noise(256, 512, 3, 31, 3, (.3, 6)) - .5) * .12
    mat('curtain', '#7a6e64', .9, tex=fold, size=1)
    mat('sheer', '#908c9c', .9, tex=fold, size=1, alpha=.5)
    mat('frame', '#36343a', .45)
    mat('frame-lit', '#5d5b74', .4, glow=.12)
    mat('mat-board', '#8f8079', .9)
    mat('mount', '#94857d', .9)
    mat('ink', tex=abstract(), rough=.6, size=1)
    mat('rug', tex=kilim(), height=np.tile(.5 + .5 * np.sin(np.arange(768) * math.pi / 2)[:, None], (1, 1024)) * .5 + noise(1024, 768, 200, 41, 1) * .5, depth=1, rough=.95, size=(3.37, 2.46))
    mat('fringe', '#b9a487', .95)
    w = noise(512, 256, 5, 51, 4)
    p, h = grain('#7f4e25', '#a26c39', 33)
    mat('spruce', tex=np.rot90(p), rough=.28, size=(.3, .6), coat=.5)
    p, h = grain('#41200f', '#7a4427', 35)
    mat('mahogany', tex=p, rough=.32, size=(.6, .3), coat=.5)
    mat('rosewood', '#2c1a15', .5)
    mat('head', '#7a4a30', .4)
    mat('head-rim', '#c79468', .4)
    mat('pegs', '#7f7a78', .35)
    mat('ivory', '#e8dcc3', .4)
    mat('string', '#d8ccb0', .35, metal=.2)
    for n, c in YARN.items():
        mat('yarn-' + n, c, .95, sheen=.2)
    mat('under', '#33282c', .95)
    for i, c in enumerate(('#23364a', '#4d4638', '#8c3524', '#5f5a68')):
        mat(f'book{i}', c, .6, tex=.5 + (w - .5) * .25, size=.3)
    mat('gilt', '#b5a888', .5)
    mat('gilt-dim', '#8d7a55', .5)
    mat('door', '#4c4149', .55, tex=.5 + (noise(256, 512, 5, 61, 3, (.6, 4)) - .5) * .16, size=1)
    mat('brass', '#a8813f', .3, metal=.9)


YARN = {'rust': '#a5492a', 'cream': '#a8947b', 'plum': '#5f3442', 'sun': '#bd7c31', 'moss': '#4f5c38', 'red': '#a03c2a', 'slate': '#37505f', 'sea': '#2e5a5c'}
KNIT = {'rust': '#9a4e29', 'cream': '#ad9983', 'plum': '#603a49', 'sun': '#b07636', 'moss': '#555f3c', 'red': '#963a26', 'slate': '#3f5266', 'sea': '#33595e'}      # the throws', deeper


def creased(colour, seed=2):
    """A cushion's cloth: pulled tight between its corners, so that long folds run out of them. Laid on once."""
    w, h = 512, 384
    r = np.random.default_rng(seed)
    X, Y = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    z = noise(w, h, 4, seed, 3) * .35
    for cx, cy in ((0, 0), (1, 0), (0, 1), (1, 1)):
        dx, dy = np.abs(X - cx) * 1.3, np.abs(Y - cy)
        far, turn = np.hypot(dx, dy), np.arctan2(dy, dx)
        for _ in range(6):
            at_, wide, reach = r.uniform(.15, 1.42), r.uniform(.035, .07), r.uniform(.35, .85)
            z += r.uniform(.35, .8) * np.exp(-((turn - at_ + .25 * (far - .3) * r.normal()) / wide * np.maximum(far, .08) * 3.2) ** 2) * np.clip(far * 7, 0, 1) * np.clip(1 - far / reach, 0, 1)
    slope = (np.roll(z, -2, 0) - np.roll(z, 2, 0)) + .6 * (np.roll(z, -2, 1) - np.roll(z, 2, 1))
    t = 1 + np.clip(slope * 2.6, -.30, .30) + (noise(w, h, 90, seed + 1, 2, (1.5, .8)) - .5) * .12
    return np.clip(np.array(linear_free(colour), np.float32) * t[..., None], 0, 1), z


def grain(dark, light, seed, w=1024, h=512):
    """Close, quiet grain along the picture's width: fine streaks, a slow change of tone, short dark pores."""
    a, b = noise(w, h, 90, seed, 3, (60, .6)), noise(w, h, 5, seed + 1, 3, (5, .6))
    pores = np.clip((noise(w, h, 220, seed + 2, 1, (16, .9)) - .74) * 5, 0, 1)
    return mix(dark, light, np.clip(.5 + (a - .5) * 1.0 + (b - .5) * .9 - pores * .35, 0, 1)), a - pores * .5


def enamel():
    """The lamp shade's inside: bright by the bulb, cream at the rim."""
    v = np.linspace(1, 0, 256)[:, None] * np.ones((1, 16))                       # 1 deep inside, 0 at the mouth's rim
    return mix('#8f6642', '#ffe6c0', np.clip(v * 1.25, 0, 1) ** 1.1)


def linen():
    """A cloth shade with its lamp on: brightest a little above the middle, a weave over it."""
    v = np.linspace(1, 0, 256)[:, None]
    t = np.exp(-((v - .45) / .42) ** 2) * (.9 + .2 * (noise(256, 256, 70, 91, 2) - .5))
    return mix('#7a4a24', '#ffd395', t)


def abstract():
    """The dark ink picture on the wall: torn shreds of black over grey, their edges sharp."""
    n, k = noise(512, 512, 5, 71, 5, (.8, 1.3)), noise(512, 512, 22, 72, 4, (.8, 1.3))
    t = np.clip((n * .66 + k * .34 - .5) * 16 + .5, 0, 1)
    f = np.clip((noise(512, 512, 13, 74, 5, (.8, 1.4)) - .53) * 14, 0, 1) * .45
    return mix('#262426', '#5a5353', np.clip(t * .75 + f * .55, 0, 1)) * (.8 + .4 * noise(512, 512, 40, 73, 3))[..., None]


def kilim():
    """A flat-woven rug: serrated medallions outlined in cream on a red ground, sprinkled with ragged little flowers, in three borders."""
    w, h = 2048, 1536
    c = {k: np.array(linear_free(v), np.float32) for k, v in dict(red='#93301c', brick='#762318', dark='#3a1a1a', navy='#29344a', rust='#a8431f', cream='#a98f78', blue='#3c566b', sun='#b0702f', orange='#b8551f', olive='#4c4a36', plum='#4a2530').items()}
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    wob = (noise(w, h, 5, 81, 3) - .5) * 46                                     # nobody weaves two alike
    wool = (noise(w, h, 340, 86, 2, (1, 1)) - .5) * 9                          # and wool frays every edge a little
    st, sv = 9, 8                                                               # one step of the weave
    x = np.floor((X + wob + wool) / st) * st + st / 2
    y = np.floor((Y + np.roll(wob, 600, 1) * .7 + np.roll(wool, 77, 0)) / sv) * sv + sv / 2
    out = np.empty((h, w, 3), np.float32)
    out[:] = c['red']
    cx, cy = w / 2, h / 2

    def patches(px, py, cells, seed, cut):
        """Ragged little shapes with stepped edges: where a cloud, read stitch by stitch, is high."""
        n = noise(w, h, cells, seed, 3, (1.25, .8))
        return n[np.clip(py, 0, h - 1).astype(int), np.clip(px, 0, w - 1).astype(int)] > cut

    def teeth(t, long, deep):
        """A saw's edge: how far out it reaches at t."""
        return np.abs((t / long) % 1 - .5) * 2 * deep
    gx, gy = np.abs(x - cx), np.abs(y - cy)
    for cells, seed, cut, name in ((26, 5, .61, 'brick'), (34, 6, .645, 'navy'), (38, 8, .66, 'orange'), (46, 12, .70, 'blue'), (44, 9, .725, 'cream'), (50, 14, .71, 'sun')):
        out[patches(gx + 9 * (seed % 3), y, cells, seed, cut)] = c[name]
    # flowers in the ground: a stepped star with another in it
    r = random.Random(17)
    for _ in range(46):
        a, b = r.uniform(270, w - 270), r.uniform(270, h - 270)
        dx, dy, q = np.abs(x - a), np.abs(y - b), r.uniform(26, 46)
        e = np.minimum(dx + dy * .55, dx * .55 + dy) / q
        for lim, name in ((1, r.choice(('orange', 'sun', 'navy', 'cream', 'blue'))), (.45, r.choice(('red', 'navy', 'brick', 'sun')))):
            out[e < lim] = c[name]
    fields = [(cx - 530, 'navy', 'orange', 11), (cx, 'red', 'blue', 21), (cx + 530, 'olive', 'rust', 31)]
    for mx, one, two, seed in fields:
        dx, dy = np.abs(x - mx), np.abs(y - cy)
        e = np.maximum(dx / 300 + dy / 640, dy / 520)                        # a tall lozenge with its points cut off
        e = e + teeth(y + dx * .2, 46, .055) * (e > .3)
        q = e < 1
        out[q & (e > .93)] = c['cream']
        for lim, name in ((.955, 'dark'), (.94, one), (.76, 'cream'), (.725, 'red'), (.52, 'cream'), (.485, two), (.29, 'dark'), (.265, 'sun'), (.17, 'cream'), (.14, 'red')):
            out[e < lim] = c[name]
        rings = ((.93, .77, (('orange', 34, .62), ('red', 40, .64), ('blue', 46, .67), ('sun', 50, .70))),
                 (.71, .53, (('orange', 34, .60), ('navy', 38, .64), ('olive', 42, .66), ('cream', 50, .70))),
                 (.47, .30, (('red', 36, .60), ('sun', 44, .66), ('navy', 42, .66), ('cream', 50, .72))))
        for k, (hi, lo, what) in enumerate(rings):
            for j, (name, cells, cut) in enumerate(what):
                out[(e < hi) & (e > lo) & patches(dx + 80 * k, y + 60 * j, cells, seed + k * 5 + j, cut)] = c[name]
        for sx in (-1, 1):                                                      # hooks that reach from its sides into the ground
            for ty in (-390, -260, -130, 0, 130, 260, 390):
                px = 300 * (1 - abs(ty) / 640) + 26
                o = np.abs((x - mx) * sx - px) / 30 + np.abs(y - cy - ty) / 26
                out[(o < 1) & (e > 1)] = c['cream' if ty % 260 else 'sun']
                out[(o < .55) & (e > 1)] = c['navy' if ty % 260 else 'red']
    # half lozenges along the long sides, in the gaps
    for mx, name in ((cx - 265, 'blue'), (cx + 265, 'navy'), (cx - 795, 'navy'), (cx + 795, 'blue')):
        for my in (232, h - 232):
            dx, dy = np.abs(x - mx), np.abs(y - my)
            e = dx / 235 + dy / 330
            e = e + teeth(x + dy * .2, 40, .06)
            for lim, col in ((1, 'cream'), (.92, name), (.56, 'brick'), (.50, 'orange'), (.26, 'navy')):
                out[e < lim] = c[col]
            for col, cells, seed, cut in (('red', 40, 41, .63), ('plum', 34, 43, .62), ('orange', 50, 42, .69), ('cream', 54, 44, .74)):
                out[(e < .90) & (e > .58) & patches(dx, y, cells, seed, cut)] = c[col]
    # borders, from the edge in
    ex, ey = np.minimum(X, w - 1 - X) + wool * .35, np.minimum(Y, h - 1 - Y) + np.roll(wool, 50, 0) * .35
    e, along = np.minimum(ex, ey), np.where(ex < ey, Y, X)
    s, m = np.floor(e / 7) * 7, np.floor((along + wool) / 7) * 7
    out[e < 232] = c['brick']
    wide = (e >= 104) & (e < 222)
    out[wide] = c['red']
    k = (along // 104).astype(int)
    d = np.minimum(np.abs((m % 104) - 52) * .62 + np.abs(s - 163), np.abs((m % 104) - 52) + np.abs(s - 163) * .62)
    for n, (p, q) in enumerate((('navy', 'sun'), ('orange', 'navy'), ('blue', 'cream'), ('plum', 'orange'))):
        out[wide & (k % 4 == n) & (d < 40)] = c[p]
        out[wide & (k % 4 == n) & (d < 17)] = c[q]
    for col, cells, seed, cut in (('navy', 52, 51, .65), ('orange', 56, 52, .67), ('brick', 44, 54, .62), ('cream', 60, 53, .74)):
        out[wide & (d > 44) & patches(X, Y, cells, seed, cut)] = c[col]
    line = lambda a, b, name: out.__setitem__((e >= a) & (e < b), c[name])
    line(222, 227, 'dark')
    line(227, 234, 'cream')
    line(96, 104, 'dark')
    band = (e >= 62) & (e < 96)
    out[band] = c['cream']
    out[band & (e >= 69) & (e < 89) & ((along + e * .8) % 40 < 27)] = c['red']
    line(56, 62, 'dark')
    line(0, 56, 'red')
    line(0, 9, 'dark')
    # wear, and wool that never took the dye evenly
    t, n, a = noise(w, h, 7, 82, 4), noise(w, h, 150, 83, 2, (3, .8)), noise(w, h, 380, 84, 1)
    out *= np.interp(X, (900, 1750), (1, .74)).astype(np.float32)[..., None] * (.70 + .42 * t + .26 * (n - .5) + .34 * (a - .5) + .10 * (np.sin(Y * 1.05) > 0))[..., None]
    fade = np.clip((noise(w, h, 6, 85, 4) - .58) * 4, 0, .3)[..., None]
    return np.clip(out * (1 - fade) + np.array(linear_free('#855d4a')) * fade, 0, 1)


# -- the city behind the glass --------------------------------------------------------------------------------------------

def hills():
    """A print of folded hills under a pale sun."""
    h, w = 512, 384
    X, Y = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    a = mix('#c9a77c', '#d9c4a0', Y)
    a[np.hypot((X - .66) * .75, Y - .26) < .085] = linear_free('#b4512c')
    for i, c in enumerate(('#a9764a', '#7d5a4a', '#47595a', '#2b3d44')):
        line = .42 + i * .13 + .05 * np.sin(X * (5 + i * 2) + i * 2.1) + .025 * np.sin(X * 13 + i)
        a = np.where((Y > line)[..., None], np.array(linear_free(c)), a)
    return a * (.88 + .24 * noise(w, h, 40, 95, 3))[..., None]


def fern():
    """A print of one pressed fern on cream paper."""
    from PIL import Image, ImageDraw
    w, h = 384, 512
    im = Image.new('RGB', (w, h), '#b9ab93')
    d = ImageDraw.Draw(im)
    stem = [(w * .5 + 26 * math.sin(t * 2.2), h * (.92 - .8 * t)) for t in (i / 40 for i in range(41))]
    d.line(stem, fill='#33463a', width=4)
    for i in range(3, 40):
        (x, y), ln = stem[i], 118 * math.sin(math.pi * min(1, (41 - i) / 34)) ** .8 * .9 + 6
        for s in (-1, 1):
            for j in range(9):
                t = j / 9
                px, py, q = x + s * ln * t, y - ln * .42 * t, 8 * (1 - t) + 2
                d.ellipse([px - q, py - q * .7, px + q, py + q * .7], fill=('#3d5443', '#4a6350', '#334a3c')[(i + j) % 3])
    return np.asarray(im, np.float32) / 255 * (.88 + .24 * noise(w, h, 30, 96, 3))[..., None]


def moon():
    """A print of a pale moon over dark water."""
    w, h = 384, 512
    X, Y = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    n = noise(w, h, 40, 97, 4, (12, .5))
    a = mix('#22303f', '#5a6a76', np.clip(1.3 * Y * (Y < .62) + (Y >= .62) * (.25 + (n - .5)), 0, 1))
    a = np.where(((np.hypot((X - .5) * .75, Y - .30) < .12) | ((Y > .64) & (np.abs(X - .5) < .10 + .1 * (n - .5)) & (n > .5)))[..., None], np.array(linear_free('#d8cbb0'), np.float32), a)
    return a * (.9 + .2 * noise(w, h, 60, 98, 2))[..., None]


def city(far=9.0):
    """One soft picture a few metres outside: a blue evening, towers, their windows and signs, and all of it again on the wet street."""
    from PIL import Image, ImageDraw, ImageFilter
    y0, y1, z0, z1 = 14.0, -14.0, -7.0, 9.0                                  # left and right edge as seen from inside
    w, h = 2048, 1170
    at = lambda px, py: ((lambda p: ((p.y - y0) / (y1 - y0) * w, (z1 - p.z) / (z1 - z0) * h))(VIEW.on(px, py, 'x', far)))
    r = random.Random(12)
    hz, foot = at(1000, 300)[1], at(1000, 412)[1]                              # where the street begins; the sill
    Y = np.arange(h)[:, None] * np.ones((1, w))
    n = noise(w, h, 4, 15, 4, (2, 1))
    a = mix('#1d202b', '#363a48', np.clip((Y / hz) ** 1.8 * .9 + (n - .5) * .5, 0, 1))

    def lay_on(shape, colour, soft, strength=1):
        nonlocal a
        m = np.asarray(shape.filter(ImageFilter.GaussianBlur(soft)), np.float32)[..., None] / 255 * strength
        a = a * (1 - m) + np.array(linear_free(colour), np.float32) * m
    k = abs(at(1010, 260)[0] - at(1000, 260)[0]) / 10                           # dots of this picture for one of the painting's
    for tone, count, lo, hi in (('#383a48', 30, 40, 130), ('#2b2c38', 34, 20, 90), ('#20212b', 34, 5, 60)):
        im = Image.new('L', (w, h))
        d = ImageDraw.Draw(im)
        for i in range(count):
            x, b = r.uniform(-50, w), r.uniform(26, 84)
            t = hz - r.uniform(lo, hi) * k
            d.rectangle([x, t, x + b, hz + 8], fill=255)
            if r.random() < .5:
                d.rectangle([x + b * .2, t - r.uniform(5, 14), x + b * .7, t], fill=255)
        lay_on(im, tone, 2.2, .85)
    im = Image.new('L', (w, h))
    d = ImageDraw.Draw(im)
    for px0, px1, py in ((884, 956, 156), (890, 948, 152), (912, 948, 146), (926, 944, 138), (930, 936, 128), (957, 996, 192), (1002, 1040, 205), (1090, 1128, 196), (1205, 1245, 180), (1246, 1300, 120)):       # the stepped tower and its neighbours
        (xa, ya), (xb, yb) = at(px0, py), at(px1, 306)
        d.rectangle([xa, ya, xb, yb], fill=255)
    lay_on(im, '#191a23', 1.6, .9)
    # the wet street: it holds the sky's light and grows paler towards the sill
    rip = noise(w, h, 40, 16, 4, (9, .6))
    t = np.clip((Y - hz) / (foot - hz), 0, 1)
    street = mix('#22222d', '#464556', np.clip(t * .85 + (rip - .5) * .5 + (n - .5) * .5, 0, 1))
    g = np.clip((Y - hz) / 10, 0, 1)[..., None]
    a = a * (1 - g) + street * g
    glow, wet = Image.new('RGB', (w, h)), Image.new('RGB', (w, h))
    g, q = ImageDraw.Draw(glow), ImageDraw.Draw(wet)
    dim = lambda c, f: tuple(int(int(c[i:i + 2], 16) * f) for i in (1, 3, 5))

    def lamp_(x, y, ww, hh, c, f=1.0):
        """A light, and under it a long shaky smear on the street."""
        (g.ellipse if ww < 12 and hh < 12 else g.rectangle)([x - ww / 2, y - hh / 2, x + ww / 2, y + hh / 2], fill=dim(c, f))
        yy = hz + (hz - y) * .5 + 14
        for _ in range(int(7 + ww * .6)):
            v = r.random() ** 1.3
            b, j, z = ww * r.uniform(.25, .6), r.gauss(0, 1.6), yy + v * (30 + hh * .9) * k
            q.rectangle([x - b + j, z, x + b + j, z + r.uniform(2, 9)], fill=dim(c, f * .8 * (1 - .6 * v)))
    warm, amber, pink, cold = '#ffcf98', '#ffa850', '#f0609a', '#a8bcdc'
    for i in range(260):                                                     # small lit windows and lamps, close to the street
        s = r.choice([1.6, 2, 2.6, 3.4])
        lamp_(r.uniform(0, w), hz - abs(r.gauss(0, 1)) * 38 * k + 5, s, s, r.choice([warm, amber, warm, cold, cold, '#8f8590', pink]), r.uniform(.3, .85))
    for i in range(260):                                                   # dim rows of windows in the towers
        x, y = r.uniform(0, w), hz - r.uniform(5, 100) * k
        g.rectangle([x, y, x + r.uniform(2, 5), y + r.uniform(3, 8)], fill=dim(r.choice([cold, warm, cold]), r.uniform(.05, .26)))
    for px, py, ww, hh, c, f in ((868, 212, 13, 74, '#8fa6cc', .85), (1005, 228, 9, 28, '#ff62a8', .95), (966, 254, 14, 11, '#ff5aa4', 1), (930, 268, 26, 6, amber, .55), (932, 267, 7, 7, warm, 1), (946, 268, 6, 6, warm, 1), (867, 268, 22, 5, amber, .45), (954, 268, 4, 4, warm, 1),
                              (868, 304, 16, 9, '#ff5a8a', .8), (988, 235, 5, 26, cold, .6), (955, 205, 4, 34, cold, .28), (1016, 256, 6, 6, '#b8d0f0', .8), (1030, 262, 9, 4, amber, .8), (1056, 262, 8, 12, warm, .7), (926, 226, 5, 5, cold, .7), (1104, 270, 11, 8, '#ff5a98', .9), (1114, 204, 5, 16, warm, .55),
                              (1149, 297, 13, 15, amber, 1), (1191, 286, 7, 9, warm, .5), (1185, 302, 13, 6, cold, .55), (1105, 262, 14, 4, amber, .5), (1266, 90, 34, 34, '#6f88ba', .7), (1272, 256, 26, 22, '#c0c4dc', .7), (1270, 272, 34, 12, '#7f86a4', .7), (1268, 200, 30, 20, '#77706c', .35), (1236, 262, 10, 20, '#a07860', .4),
                              (912, 300, 12, 9, warm, .3), (925, 312, 8, 7, '#ff9a80', .6), (1120, 317, 10, 6, warm, .3)):
        lamp_(*at(px, py), ww * k, hh * k, c, f)
    # the tall pink sign, sharper than the rest
    sign = Image.new('RGB', (w, h))
    s = ImageDraw.Draw(sign)
    (xa, ya), (xb, yb) = at(1163, 138), at(1189, 242)
    s.rectangle([xa, ya, xb, yb], fill='#c0489c')
    s.rectangle([xa + 1.5, ya + 1.5, xb - 1.5, yb - 1.5], outline='#e07cc4')
    m, cx = 7, (xa + xb) / 2
    marks = (((-1, 1), (0, -1), (1, 1)), ((1, -1), (-1, -1), (-1, 1), (1, 1), (1, 0)), ((-1, -1), (1, 1)), ((-1, -1), (1, -1), (-1, 0), (1, 1), (-1, 1)), ((-1, 1), (-1, -1), (1, -1), (1, 1)), ((-1, 1), (0, -1), (1, 1)), ((-1, 0), (0, -1), (1, 0), (0, 1), (-1, 0)))
    for i, line in enumerate(marks):
        y, u, v = ya + (yb - ya) * (i + .5) / m, (xb - xa) * .24, (yb - ya) / m * .31
        s.line([(cx + p * u, y + b * v) for p, b in line], fill='#ffd8f6', width=3, joint='curve')
    for i in range(16):
        v = i / 15
        z, b = at(1178, 316 + 76 * v)[1], (xb - xa) * r.uniform(.12, .32) * (1 - v * .5)
        q.rectangle([cx - b + r.gauss(0, 2), z, cx + b, z + r.uniform(3, 9)], fill=dim('#ff62b4', .85 * (1 - .6 * v)))
    f = lambda i, soft: np.asarray(i.filter(ImageFilter.GaussianBlur(soft)), np.float32) / 255
    a = a + f(glow, 12) * .55 + f(glow, 1.4) * .9 + f(wet, 3.2) * .62 + f(sign, 26) * .40
    sharp = f(sign, 1.2)
    a = np.where(sharp.max(2, keepdims=True) > .3, np.maximum(a * .4, sharp), a)
    mat('city', tex=np.clip(a, 0, 1), rough=1, glow=.9)
    put('city', [(far, y0, z0), (far, y1, z0), (far, y1, z1), (far, y0, z1)], [(0, 1, 2, 3)][::1], mat('city'), uv=lambda p, n: ((p.y - y0) / (y1 - y0), (p.z - z0) / (z1 - z0)))


def trails():
    """Fine sharp drops on the panes, and thin unbroken runs with the drop that made them at the lower end."""
    from PIL import Image, ImageDraw, ImageFilter
    w, k = 1024, 2                                                             # drawn twice as large, for clean thin lines
    r = random.Random(3)
    im = Image.new('L', (w * k, w * k))
    d = ImageDraw.Draw(im)

    def drop(x, y, s, v, long=1.5):
        for dy in (-w, 0, w):
            d.ellipse([(x - s) * k, (y + dy - s * long) * k, (x + s) * k, (y + dy + s * long) * k], fill=v)
    for _ in range(52):
        x, y, n = r.uniform(4, w - 4), r.uniform(0, w), r.uniform(70, 450)
        v, a, b, c = r.randint(24, 66), r.uniform(0, 6), r.uniform(.6, 3), r.uniform(.4, 2)
        on = lambda t: x + b * math.sin(t * .02 + a) + c * math.sin(t * .05 + a * 3)
        for dy in (-w, 0):
            d.line([(on(t) * k, (y + t + dy) * k) for t in range(0, int(n), 6)], fill=v, width=1 if r.random() < .5 else 2)
        drop(on(n), (y + n) % w, r.uniform(.7, 1.0), r.randint(190, 255), 1.8)
        for _ in range(int(n / 38)):                                           # and beads it left behind
            t = r.uniform(0, n)
            drop(on(t), (y + t) % w, r.uniform(.4, .7), r.randint(120, 235), 1.8)
    for _ in range(2300):
        drop(r.uniform(2, w - 2), r.uniform(0, w), r.choice([.35, .4, .45, .5, .6, .75]), r.randint(90, 255), r.uniform(1.1, 1.8))
    a = np.asarray(im.resize((w, w), Image.LANCZOS), np.float32) / 255
    out = np.empty((w, w, 4), np.float32)
    out[..., :3], out[..., 3] = linear_free('#d6def6'), np.clip(a * 1.1 + .008, 0, 1)
    return out


# -- the room ----------------------------------------------------------------------------------------------------------------

SILL, HEAD = .42, 2.42
PANES = [(-.90, -1.925), (-2.0, -3.04), (-3.115, -4.155)]          # y from, to, of each pane


def room():
    m = mat
    box('floor', m('floor'), (WEST, SOUTH, -.05), (0, 0, 0), along='x')
    box('ceiling', m('ceiling'), (WEST, SOUTH, TOP), (.15, .15, TOP + .05))
    box('wall-north', m('wall'), (WEST, 0, 0), (.15, .15, TOP))
    box('wall-west', m('wall'), (WEST - .15, SOUTH, 0), (WEST, .15, TOP))
    # the hall door is in the south wall
    a, b = -4.6, -3.72
    box('wall-south-w', m('wall'), (WEST, SOUTH - .15, 0), (a, SOUTH, TOP))
    box('wall-south-e', m('wall'), (b, SOUTH - .15, 0), (.15, SOUTH, TOP))
    box('wall-south-t', m('wall'), (a, SOUTH - .15, 2.05), (b, SOUTH, TOP))
    # window wall
    n, s = PANES[0][0] + .06, PANES[-1][1] - .06
    box('wall-east-low', m('wall'), (0, SOUTH, 0), (.15, 0, SILL - .05))
    box('wall-east-top', m('wall'), (0, SOUTH, HEAD + .05), (.15, 0, TOP))
    box('wall-east-n', m('wall'), (0, n, SILL - .05), (.15, 0, HEAD + .05))
    box('wall-east-s', m('wall'), (0, SOUTH, SILL - .05), (.15, s, HEAD + .05))
    box('sill', m('frame'), (-.07, s - .05, SILL - .085), (.15, n + .05, SILL - .045), .008)
    for z0, z1 in ((SILL - .05, SILL), (HEAD, HEAD + .05)):
        box('frame', m('frame'), (.0, s, z0), (.09, n, z1), .006)
    edges = [n] + [q for p in PANES for q in p] + [s]
    for i in range(0, len(edges), 2):
        box('frame', m('frame'), (-.004, edges[i + 1], SILL - .02), (.09, edges[i], HEAD + .02), .006)
    m('rain', tex=trails(), rough=.4, size=(1.1, 1.1), glow=.7)
    for y0, y1 in PANES:
        q = put('glass', [(.05, y0, SILL), (.05, y1, SILL), (.05, y1, HEAD), (.05, y0, HEAD)], [(0, 1, 2, 3)], m('rain'), uv=lambda p, n: (-p.y, p.z))
    for y0, y1 in PANES:                                                    # the evening catches the frames' inner edges
        for a_, b_ in (((-.0052, y0 - .003, SILL), (-.0035, y0 + .001, HEAD)), ((-.0052, y1 - .001, SILL), (-.0035, y1 + .003, HEAD)), ((-.0052, y1, SILL - .001), (-.0015, y0, SILL + .003))):
            box('frame-edge', m('frame-lit'), a_, b_)
    # skirting boards
    for a0, b0 in (((WEST, -.018, 0), (0, 0, .11)), ((-.018, SOUTH, 0), (0, 0, .13)), ((WEST, SOUTH, 0), (WEST + .018, 0, .11)), ((WEST, SOUTH, 0), (a - .07, SOUTH + .018, .11)), ((b + .07, SOUTH, 0), (0, SOUTH + .018, .11))):
        box('skirting', m('trim'), a0, b0, .005)
    # door and its frame
    for x0, x1, z0, z1 in ((a - .07, a, 0, 2.12), (b, b + .07, 0, 2.12), (a, b, 2.05, 2.12)):
        box('door-frame', m('trim'), (x0, SOUTH - .15, z0), (x1, SOUTH + .02, z1), .005)
    d = [box('d', m('door'), (0, -.02, .006), (b - a, .02, 2.045), .003)]
    for z0, z1 in ((.18, .95), (1.1, 1.9)):
        for x0, x1 in ((.1, .41), (.47, .78)):
            d.append(box('d', m('door'), (x0, -.028, z0), (x1, .028, z1), .012))
    for s_ in (-1, 1):
        d.append(tube('d', m('brass'), [(.82, 0, 1.02), (.82, .055 * s_, 1.02), (.72, .06 * s_, 1.02)], .009))
    door = join('door-hall', d)
    door.location = (a, SOUTH - .05, 0)
    mark(door, part='door-hall', motion='hinge', axis='y', amount=1.6, open=0)
    way('john-lucia-home', ((a + b) / 2, SOUTH, 0), 0, 'door-hall')


def curtains():
    def hang(name, m, y0, y1, folds, deep, x, part=None, way_=1):
        n = folds * 8

        def f(u, v):
            z = 2.5 - v * 2.47
            a = u * folds * math.tau
            k = .55 + .45 * v
            return (x - deep * (.5 + .5 * math.sin(a + math.sin(a * .37 + v * 1.2) * .7)) * k, y0 + (y1 - y0) * u + .012 * math.sin(a * 2 + 1) + .02 * math.sin(v * 3 + u * 9), z)
        return mark(cloth(name, m, f, n, 22), part=name, motion='slide', axis='z', amount=.4 * way_, open=0) if part else cloth(name, m, f, n, 22)
    hang('curtain', mat('curtain'), -.04, -.72, 9, .085, -.05, True)
    hang('sheer', mat('sheer'), -.55, -.98, 7, .08, -.04)
    hang('curtain-south', mat('curtain'), -4.2, -4.95, 8, .13, -.05, True, -1)
    tube('rail', mat('black'), [(-.1, -.01, 2.53), (-.1, -5.1, 2.53)], .012)


# -- the sofa and what lies on it ----------------------------------------------------------------------------------------------

SX0, SX1, SF, SB = -3.40, -.74, -1.385, -.14            # sofa: west, east, front, back
ARM = .19


def rounded(w, d, r, n=6):
    """The outline of a box with round corners."""
    out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for i in range(n + 1):
            a = math.pi / 2 * (k + i / n)
            out.append((sx * (w / 2 - r) + r * math.cos(a), sy * (d / 2 - r) + r * math.sin(a)))
    dense = []
    for (a, b), (c, e) in zip(out, out[1:] + out[:1]):
        m = max(1, round(math.hypot(c - a, e - b) / .05))
        dense += [(a + (c - a) * i / m, b + (e - b) * i / m) for i in range(m)]
    return dense


def plump(ob, w, d, r, puff=0, folds=0, seed=0, low=True):
    """Round a cushion's four corners in plan (r), let its faces swell (puff), and draw creases out of its corners (folds, in metres). low: the two corners at -y are rounded as well."""
    q = random.Random(seed)
    ph = [(q.uniform(0, 6), q.uniform(.7, 1.2)) for _ in range(4)]
    for v in ob.data.vertices:
        x, y, z = v.co
        a, b = abs(x) - (w / 2 - r), abs(y) - (d / 2 - r)
        u, t = min(1, abs(x) / (w / 2)), min(1, abs(y) / (d / 2))
        if a > 0 and b > 0 and (low or y > 0):                                                     # squeeze the corner's square into a quarter round
            k = max(a, b) / math.hypot(a, b)
            v.co.x, v.co.y = math.copysign(w / 2 - r + a * k, x), math.copysign(d / 2 - r + b * k, y)
        v.co.z = z * (1 + puff * (1 - u * u) * (1 - t * t))
        if folds and max(u, t) < .97:
            for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
                gx, gy = w / 2 - x * sx, d / 2 - y * sy
                far, turn = math.hypot(gx, gy), math.atan2(gy, gx)
                v.co.z += math.copysign(folds * ph[k][1] * abs(math.sin(turn * 4.2 + ph[k][0] + far * 2)) ** 2.5 * math.exp(-((far - .16) / .11) ** 2), z)
    return ob


def rimmed(ob, m):
    """The worn, rounded edges of a box in a lighter surface: a thin line of light all round it."""
    ob.data.materials.append(m)
    for p in ob.data.polygons:
        if max(abs(a) for a in p.normal) < .96 and p.normal.z > -.2:
            p.material_index = len(ob.data.materials) - 1
    return ob


def sofa():
    t, y, pipe = mat('teal'), mat('mustard'), mat('teal-pipe')
    xs, xe = SX0 + ARM, SX1 - ARM
    parts = [box('s', t, (xs - .02, SF + .03, .17), (xe + .02, SB, .325), .015, 2),
             box('s', t, (xs - .03, SB - .16, .17), (SX1 - .06, SB, .8), .04, 3)]
    for x, s in ((SX0, 1), (SX1, -1)):                         # arms, a little fuller at the top
        a = box('s', t, (min(x, x + s * ARM), SF, .165), (max(x, x + s * ARM), SB + .01, .69), .05, 4)
        for v in a.data.vertices:
            v.co.x += -s * .012 * max(0, (v.co.z - .2) / .5) ** 1.5
        parts.append(a)
        mid, high = x + s * ARM / 2 - s * .004, .515
        parts.append(plump(cushion('s', mat('teal-front'), (ARM - .004, high, .075), .55, at=(mid, SF + .018, .168 + high / 2), turn=(90, 0, 0), n=20, sharp=.06, crease=.0015, seed=int(x * 9)), ARM - .004, high, .045, .1, low=False))
        ring = [q for q in rounded(ARM - .010, high - .006, .044) if q[1] > 0] + [(-ARM / 2 + .005, -high / 2 + .003), (ARM / 2 - .005, -high / 2 + .003)]
        turn = max(range(len(ring) - 2), key=lambda i: math.dist(ring[i], ring[(i + 1) % (len(ring) - 2)]))      # where the upper round begins and ends
        ring = ring[turn + 1:-2] + ring[:turn + 1] + ring[-2:]
        parts.append(tube('s', pipe, [(mid + px, SF - .003, .168 + high / 2 + py) for px, py in ring], .0038, 6, closed=True))      # piping
    split = VIEW.on(580, 455, 'y', SF).x                          # two seats
    for w0, w1 in ((xs, split), (split, xe)):
        c = plump(cushion('s', t, (w1 - w0 - .012, 1.0, .17), .32, at=((w0 + w1) / 2, SF + .505, .385), n=24, sharp=.05, crease=.005, seed=int(w0 * 50)), w1 - w0 - .012, 1.0, .035, .1)
        parts.append(c)
        for z in (.437, .345):
            q = [(w0 + .03, SF + .03), (w0 + .014, SF + .012), (w1 - .014, SF + .012), (w1 - .03, SF + .03)]
            parts.append(tube('s', pipe, spline([(px, py - .004, z) for px, py in q], .05), .0036, 6))
    # one teal cushion under the throw, two mustard ones, their seams where the painting has them
    seam, end = VIEW.on(442, 340, 'y', SB - .33).x, VIEW.on(648, 340, 'y', SB - .33).x
    for w0, w1, m, k, up in ((xs - .1, xs + .36, t, pipe, .008), (xs + .36, seam, y, mat('mustard-pipe'), 0), (seam, end, y, mat('mustard-pipe'), .004), (end, xe + .02, t, pipe, -.05)):
        wide, at_, turn_ = w1 - w0 - .022, ((w0 + w1) / 2, SB - .27, .645 + up), (78, 0, 0)
        parts.append(plump(cushion('s', m, (wide, .50, .19), .12, at=at_, turn=turn_, n=30, sharp=.07, crease=.003, seed=int(w0 * 70)), wide, .50, .05, .16, .002, int(w0 * 70)))      # nearly flat to its edge, or its light breaks up there
        ring = tube('s', k, [(px, py, .0865) for px, py in rounded(wide, .50, .05)], .0050, 6, closed=True)                       # piping round its front
        parts.append(move(ring, at_, turn_))
    s = join('sofa', parts)
    front = VIEW.on(230, 636, 'z', 0)
    legs = [lathe('l', mat('sofa-leg'), [(0, 0), (.015, 0), (.027, .17), (0, .17)], 14, (x, yy, 0)) for x in (max(front.x, SX0 + .07), SX1 - .12) for yy in (SF + .06, SB - .1)]
    join('sofa-legs', legs)
    mark(s, use='sit', part='sofa', seats=[[-2.05, -.95, .46], [-1.35, -.95, .46], [-2.75, -.95, .48]], face=180)
    def seam(m, w, d, pinch, at, turn):                                          # the piping round a loose cushion
        c, n = [], 26
        for k, (u, v) in enumerate(((1, 0), (0, 1), (-1, 0), (0, -1))):
            for i in range(n):
                q = -1 + 2 * i / n
                x, y = (u, q) if k == 0 else (-q, v) if k == 1 else (u, -q) if k == 2 else (q, v)
                c.append((x * w / 2 * (1 - pinch * (1 - y * y) * abs(x) ** 3), y * d / 2 * (1 - pinch * (1 - x * x) * abs(y) ** 3), 0))
        move(tube('seam', m, c, .0045, 6, closed=True), at, turn)
    a = plump(cushion('pillow-ochre', mat('pillow'), (.62, .46, .17), .9, .1, at=(-2.955, -.88, .655), turn=(52, 12, 14), crease=.005, seed=2, sharp=.3, n=52), .62, .46, .02, .1, .009, 3)
    teal, plum = VIEW.on(640, 352, 'y', -1.10), VIEW.on(734, 345, 'y', -1.08)       # clear of the arm, which would hide the second one
    b = plump(cushion('pillow-teal', mat('pillow-dark'), (.51, .37, .15), .9, .08, at=teal, turn=(62, -7, -8), crease=.005, seed=5, sharp=.3, n=36), .51, .37, .02, .1, .003, 6)
    lay(a, lambda p, n: (p.x / .62 + .5, p.y / .46 + .5))
    lay(b, lambda p, n: (p.x / .51 + .5, p.y / .37 + .5))
    cushion('pillow-plum', mat('plum'), (.30, .31, .12), .9, .08, at=plum, turn=(68, 6, -38), crease=.006, seed=8, sharp=.3, n=24)
    seam(mat('ochre-pipe', '#a56f34', .7), .62, .46, .1, (-2.955, -.88, .655), (52, 12, 14))
    seam(mat('teal-seam', '#3c7480', .6), .51, .37, .08, teal, (62, -7, -8))
    seam(mat('plum-seam', '#9a4a5c', .6), .30, .31, .08, plum, (68, 6, -38))


STITCHES, PITCH = 8, .62                                                    # one repeat of the chain, and a stitch's length in widths of it


def chain():
    """Eight chain stitches of thick yarn, no two alike: how high they stand, what they look like and where one sees through them.
    x runs across from -.6 to .6, y along, in widths of the chain."""
    w, h = 256, 1056
    r = random.Random(5)
    long = STITCHES * PITCH
    X, Y = np.meshgrid(((np.arange(w) + .5) / w - .5) * 1.2, (np.arange(h) + .5) / h * long)
    Z, tone, D, S = (np.zeros((h, w), np.float32) for _ in range(4))
    for k in range(STITCHES):
        wide, lean, thick, much = r.uniform(.25, .36), r.uniform(-.09, .09), r.uniform(.115, .15), r.uniform(.78, 1.18)
        at, L = k * PITCH + r.uniform(-.05, .05), PITCH * r.uniform(1.5, 1.8)
        kink = [r.uniform(-.04, .04) for _ in range(6)]
        loop = spline([(lean * .3, 0, 0), (-wide * .75 + kink[0], L * .22, 0), (-wide + lean + kink[1], L * .5, 0), (-wide * .6 + lean + kink[2], L * .82, 0), (lean, L * .97, 0), (wide * .6 + lean + kink[3], L * .82, 0), (wide + lean + kink[4], L * .5, 0), (wide * .75 + kink[5], L * .22, 0)], .03, True)
        n = len(loop)
        for i, p in enumerate(loop):
            t = p.y / L
            top = .34 - .30 * t + .07 * math.sin(i / n * math.tau * 2)          # its point lies on the stitch before, its far end dives under the next
            q = thick * (1 + .12 * math.sin(i * 1.3 + k))
            for turn in (-long, 0, long):
                y0 = at + p.y + turn
                a, b = int((y0 - q) / long * h) - 1, int((y0 + q) / long * h) + 2
                if b <= 0 or a >= h:
                    continue
                a, b = max(a, 0), min(b, h)
                dx, dy = X[a:b] - p.x, Y[a:b] - y0
                d2 = (dx * dx + dy * dy) / (q * q)
                z = np.where(d2 < 1, top + q * np.sqrt(np.clip(1 - d2, 0, 1)), 0)
                m = z > Z[a:b]
                Z[a:b][m], tone[a:b][m], D[a:b][m], S[a:b][m] = z[m], much, np.sqrt(d2[m]), i * .9 + math.copysign(1, p.x) * (dx[m] - dy[m]) * 9
    hit = Z > 0
    twist, fuzz, old = .5 + .5 * np.sin(S * 2.1), noise(w, h, 60, 61, 2, (1, .25)), noise(w, h, 3, 62, 3, (1, .3))
    deep = np.clip(Z / .45, 0, 1)
    side = np.clip((np.roll(Z, 5, 0) - np.roll(Z, -5, 0)) * 2.2 + (np.roll(Z, -4, 1) - np.roll(Z, 4, 1)) * 1.2, -.3, .34)
    t = tone * (.10 + .66 * deep ** 1.4) * (1 - .72 * D ** 3) * (.80 + .3 * twist) * (.80 + .4 * fuzz) * (.72 + .56 * old) * (1 + side)
    return Z, np.clip(np.where(hit, t, .05) * 1.0, .02, 1), hit


def stitches():
    """The chain as a picture with holes, and its height."""
    z, t, hit = chain()
    return z, np.dstack([np.repeat(t[..., None], 3, 2), hit]).astype(np.float32), z + .015 * t


def throw(name, path, n, colours, seed):
    """A throw of n thick plaits lying side by side. path(u, s) -> point: u across from 0 to 1, s in metres along; and the length for u."""
    r = random.Random(seed)
    fn, length = path
    groups = {}
    tall, look, bump = stitches()
    cuts = np.cumsum([0] + [r.uniform(.72, 1.28) for _ in range(n)])
    cuts = cuts / cuts[-1]
    step, across = .0072, np.linspace(-.6, .6, 13)
    column = np.clip(((across / 1.2 + .5) * tall.shape[1]).astype(int), 0, tall.shape[1] - 1)
    for k in range(n):
        u, share = (cuts[k] + cuts[k + 1]) / 2, cuts[k + 1] - cuts[k]
        L = length(u) + r.uniform(-.07, .035)
        i, turn = k, r.uniform(.35, 1.2)                                       # the wool changes along a plait
        sway, phase, last, lift, size = r.uniform(0, 6), r.uniform(0, 6), None, r.uniform(0, .008), r.uniform(1.0, 1.3)
        for q in range(int(L / step) + 1):
            s = q * step
            if s > turn:
                i, turn = i + r.choice((3, 5, 8)), turn + r.uniform(.4, 1.1)
            x = min(1, max(0, u + share * (.30 * math.sin(s * 8 + sway) + .15 * math.sin(s * 21 + sway * 3))))
            p, along = fn(x, s), (fn(x, s + .02) - fn(x, max(0, s - .02))).normalized()
            side = fn(min(1, x + .02), s) - fn(max(0, x - .02), s)
            wide = max(.036, side.length / (.04 if .02 < x < .98 else .02) * share) * 1.16 * size * (1 + .10 * math.sin(s * 15 + sway * 2))
            wide = min(wide, .078)
            side = (side - along * side.dot(along)).normalized()
            up = along.cross(side).normalized()
            c = colours[i % len(colours)]
            v, f, uv = groups.setdefault(c, ([], [], []))
            high = tall[int(phase / math.tau % 1 * tall.shape[0]) % tall.shape[0], column]
            end = min(1, (L - s) / .035)                                       # the last loop is drawn together
            g = len(v)
            for a, hh in zip(across, high):
                v.append(p + side * (a * wide * (.45 + .55 * end)) + up * (.003 + lift + wide * .62 * float(hh)))
                uv.append((a / 1.2 + .5, 1 - phase / math.tau))
            if last and last[0] == c:
                e = last[1]
                f += [(e + j, e + j + 1, g + j + 1, g + j) for j in range(12)]
            elif last:                                                         # the new wool is tied on where the old one ends
                v0, f0, uv0 = groups[last[0]]
                g0 = len(v0)
                v0 += [Vector(p_) for p_ in v[g:]]
                uv0 += uv[g:]
                f0 += [(last[1] + j, last[1] + j + 1, g0 + j + 1, g0 + j) for j in range(12)]
            last = (c, g)
            phase += step * math.tau / (wide * STITCHES * PITCH * (1 + .22 * math.sin(s * 13 + sway * 5)))
    obs = []
    for c, (v, f, uv) in groups.items():
        o = put(name, v, f, mat('yarn-knit-' + c, tex=np.dstack([look[..., :3] * 2.15 * np.array(linear_free(KNIT[c]), np.float32), look[..., 3]]), rough=.95, height=bump, depth=9, size=1, sheen=.2), smooth=True)
        layer = o.data.uv_layers['UVMap'].data
        for l in o.data.loops:
            layer[l.index].uv = uv[l.vertex_index]
        obs.append(o)
    obs.append(cloth(name, mat('under'), lambda u, v: fn(.04 + .92 * u, v * (length(u) - .14)), 12, 60))
    return join(name, obs)


def bent(points, r=.05):
    """A path with rounded corners through points; returns (length, at(s))."""
    P = [Vector(p) for p in points]
    out = [P[0]]
    for a, b, c in zip(P, P[1:], P[2:]):
        ra, rc = min(r, (a - b).length / 2), min(r, (c - b).length / 2)
        p, q = b + (a - b).normalized() * ra, b + (c - b).normalized() * rc
        out += [p.lerp(b, t).lerp(b.lerp(q, t), t) for t in (0, .25, .5, .75, 1)]
    out.append(P[-1])
    d = [0]
    for a, b in zip(out, out[1:]):
        d.append(d[-1] + (b - a).length)

    def at(s):
        s = max(0, min(s, d[-1] - 1e-6))
        i = max(0, int(np.searchsorted(d, s, 'right')) - 1)
        return out[i].lerp(out[i + 1], (s - d[i]) / max(1e-9, d[i + 1] - d[i]))
    return d[-1], at


def drape(path, over, ns=70, nu=11, lift=.004):
    """Let a throw's rough path fall onto what lies under it."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update()
    trees = [(BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get()), o.matrix_world.copy()) for o in over]
    fn, length = path
    L = max(length(u / 8) for u in range(9)) + .06
    G = np.empty((nu, ns, 3))
    for i in range(nu):
        for j in range(ns):
            u, s_ = i / (nu - 1), j / (ns - 1) * L
            p, a = fn(u, s_), fn(u, s_ + .02) - fn(u, max(0, s_ - .02))
            side = fn(min(1, u + .05), s_) - fn(max(0, u - .05), s_)
            up = a.cross(side).normalized()
            best = 9
            for t, m in trees:
                inv = m.inverted()
                hit = t.ray_cast(inv @ (p + up * .3), (inv.to_3x3() @ -up).normalized(), .42)
                if hit[0] is not None:
                    best = min(best, hit[3])
            G[i, j] = p if best > 1 else p + up * (.3 - best + lift)
    for _ in range(3):                                                       # wool does not follow every dent
        G[:, 1:-1] = (G[:, :-2] + 2 * G[:, 1:-1] + G[:, 2:]) / 4
        G[1:-1] = (G[:-2] + 2 * G[1:-1] + G[2:]) / 4

    def on(u, s_):
        x, y = min(max(u, 0), 1) * (nu - 1), min(max(s_ / L, 0), 1) * (ns - 1)
        i, j = min(int(x), nu - 2), min(int(y), ns - 2)
        g, h = x - i, y - j
        return Vector((G[i, j] * (1 - g) + G[i + 1, j] * g) * (1 - h) + (G[i, j + 1] * (1 - g) + G[i + 1, j + 1] * g) * h)
    return on, length


def throws():
    wob = lambda u, s, a, p: a * math.sin(s * 9 + u * 7 + p) + a * .6 * math.sin(s * 17 - u * 11 + p)

    def back(u):
        x0, x1, x2, x3 = -2.93 + .70 * u, -2.86 + .73 * u, -2.98 + .69 * u, -2.98 + .56 * u
        return bent([(x0, SB - .02, .66), (x0, SB - .04, .955), (x0 + .01, SB - .2, .955), (x1, SB - .46, .52), (x1 + .02, SB - .52, .492), (x2, SF + .02, .492), (x3, SF - .04, .43), (x3, SF - .055, .03)], .07)

    def f(u, s):
        p = back(u)[1](s).copy()
        p.x += wob(u, s, .008, 1)
        p.z += abs(wob(u, s, .006, 2)) + (.014 * math.sin(u * 17 + s * 5) if .95 < s < 1.7 else 0)
        return p
    under = [bpy.data.objects['sofa']]
    throw('throw', drape((f, lambda u: back(u)[0] - .02 - .27 * u ** 1.4 - .02 * math.sin(u * 13)), under), 14, ['red', 'cream', 'plum', 'slate', 'sun', 'moss', 'rust', 'red', 'plum', 'cream', 'sun', 'sea', 'rust', 'slate'], 1)

    def arm(u):
        y = -.62 - .66 * u
        return bent([(-3.13, y + .03, .50), (-3.215, y, .70), (-3.29, y, .728), (-3.42, y - .01, .715), (-3.452, y - .02, .60), (-3.428, y - .03 - .03 * u, .02)], .06)

    def g(u, s):
        p = arm(u)[1](s).copy()
        p.y += wob(u, s, .01, 4)
        p.x -= abs(wob(u, s, .009, 5))
        return p
    throw('throw-arm', drape((g, lambda u: arm(u)[0] - .02 - .10 * u - .03 * math.sin(u * 9 + 1)), under), 12, ['cream', 'slate', 'sea', 'sun', 'red', 'rust', 'plum', 'slate', 'rust', 'plum', 'sun', 'sea', 'rust'], 2)


# -- the other things -------------------------------------------------------------------------------------------------------------

def guitar():
    """Made lying on its back, neck along +y, then stood against the sofa."""
    m = mat
    half = [(0, 0), (.09, .002), (.155, .03), (.192, .085), (.198, .15), (.172, .215), (.137, .262), (.128, .30), (.142, .355), (.146, .405), (.125, .455), (.07, .487), (0, .492)]
    side = [p for p in spline([(x, y, 0) for x, y in half], .015)]
    out = [(p.x, p.y) for p in side] + [(-p.x, p.y) for p in reversed(side[1:-1])]
    big = lambda k: [(x * k, .245 + (y - .245) * k) for x, y in out]
    parts = [slab('g', m('spruce'), out, .1, .004, side=m('mahogany')),
             tube('g', m('ivory'), [(x, y, .0985) for x, y in big(1.004)], .0028, 6, closed=True),
             lathe('g', m('black'), [(0, 0), (.049, 0)], 32, (0, .318, .1008)),
             ]
    for r, w in ((.054, .0022), (.062, .0012)):
        parts.append(lathe('g', m('ivory') if w < .002 else m('rosewood'), [(r - w, .1006), (r - w, .1014), (r + w, .1014), (r + w, .1006)], 40, (0, .318, 0)))
    guard = spline([(.035, .355, 0), (.07, .37, 0), (.115, .32, 0), (.128, .25, 0), (.095, .205, 0), (.06, .235, 0), (.053, .285, 0), (.062, .32, 0)], .012, True)
    parts.append(slab('g', m('black'), [(p.x, p.y) for p in guard], .0018, at=(0, 0, .1002)))
    parts.append(box('g', m('rosewood'), (-.075, .128, .1), (.075, .158, .108), .004))
    parts.append(box('g', m('ivory'), (-.038, .149, .108), (.038, .152, .111), .001))
    # neck, frets and head
    nut, join_ = .855, .365
    parts.append(put('g', [(-.028, join_, .1), (.028, join_, .1), (.0215, nut, .1), (-.0215, nut, .1), (-.028, join_, .107), (.028, join_, .107), (.0215, nut, .107), (-.0215, nut, .107)], BOX, m('rosewood')))
    parts.append(tube('g', m('mahogany'), [(0, .47, .092), (0, .52, .089), (0, nut, .092)], [.026, .024, .0205], 14))
    bridge = .1505
    scale = nut - bridge
    for k in range(1, 20):
        y = bridge + scale * 2 ** (-k / 12)
        if y > join_:
            w = .028 - (.0065) * (y - join_) / (nut - join_)
            parts.append(box('g', m('chrome'), (-w, y - .0012, .107), (w, y + .0012, .1086)))
        if k in (3, 5, 7, 9, 12):
            parts.append(lathe('g', m('ivory'), [(0, 0), (.0035, 0)], 10, (0, (y + bridge + scale * 2 ** (-(k - 1) / 12)) / 2, .1073)))
    parts.append(box('g', m('ivory'), (-.0215, nut, .1), (.0215, nut + .005, .1095)))
    head = [(-.0215, 0), (.0215, 0), (.033, .035), (.036, .165), (.02, .178), (0, .172), (-.02, .178), (-.036, .165), (-.033, .035)]
    hd = [rimmed(slab('h', m('head'), head, .016, .0025, at=(0, 0, -.006)), m('head-rim'))]
    for s in (-1, 1):
        for k in range(3):
            y = .05 + k * .042
            hd += [lathe('h', m('steel'), [(0, .024), (.004, .024), (.004, .0), (0, 0)], 10, (s * .021, y, 0)), tube('h', m('steel'), [(s * .03, y, .003), (s * .05, y, .003)], .0032, 6),
                   ball('h', m('pegs'), .0095, (s * .056, y, .003), (1, .75, .5), 8)]
    move(hd, (0, nut + .004, .096), (-12, 0, 0))
    parts += hd
    for k in range(6):
        a, b = -.026 + k * .0104, -.0175 + k * .007
        parts.append(tube('g', m('string'), [(a, bridge - .012, .1095), (a, bridge, .1118), (b, nut + .003, .1098), (b * .9, nut + .05, .098)], .0009 - k * .00005, 4))
        parts.append(ball('g', m('ivory'), .003, (a, bridge - .014, .1085), seg=8))
    g = join('guitar', parts)
    # stood so that its sound hole, nut and bridge fall where the painting has them
    from scipy.optimize import least_squares
    want = [((0, .318, .1), (713, 420)), ((0, .855, .1), (656, 276)), ((0, .143, .1), (731, 471)), ((0, 1.03, .062), (631, 238)), ((-.052, .318, .1), (692.5, 421)), ((.052, .318, .1), (733, 419))]

    def place(q):
        x, y, lean, roll, yaw, k = q
        return Matrix.Translation((x, y, .13)) @ Euler((0, 0, yaw)).to_matrix().to_4x4() @ Euler((lean, 0, 0)).to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Scale(k, 4)
    err = lambda q: np.concatenate([np.array([np.subtract(VIEW.px(place(q) @ Vector(a)), b) for a, b in want]).ravel(), [(q[5] - 1.06) * 60, (q[1] + 1.7) * 300]])
    s = least_squares(err, [-1.6, -1.7, 1.1, .3, -.4, 1.05], diff_step=1e-3)
    print('guitar', s.x.round(2), 'px off', np.abs(s.fun[:12]).max().round(1))
    g.matrix_world = place(s.x)
    mark(g, use='play', part='guitar')
    # a low stand under it
    c, a = Vector((s.x[0], s.x[1], .115)), s.x[4]
    along, out_ = Vector((math.cos(a), math.sin(a), 0)), Vector((math.sin(a), -math.cos(a), 0))
    st = [tube('gs', m('black'), spline([c + along * (k * .11) + out_ * .13 + Vector((0, 0, .05)), c + along * (k * .11) + out_ * .12, c + along * (k * .11) - out_ * .02, c + along * (k * .12) - out_ * .06 - Vector((0, 0, .02)), c + along * (k * .2) - out_ * .02 - Vector((0, 0, .107))], .02), .007, 8) for k in (-1, 1)]
    st += [tube('gs', m('black'), [c - along * .12 - out_ * .06 - Vector((0, 0, .02)), c + along * .12 - out_ * .06 - Vector((0, 0, .02))], .007, 8), tube('gs', m('black'), [c - out_ * .06 - Vector((0, 0, .02)), c - out_ * .2 - Vector((0, 0, .107))], .007, 8)]
    join('guitar-stand', st)


def table():
    m = mat('walnut')
    x0, x1, y0, y1 = -2.94, -1.73, -2.955, -2.18
    rim = mat('walnut-rim')
    ps = [rimmed(box('t', m, (x0, y0, .386), (x1, y1, .42), .0045, 2, along='x'), rim), box('t', m, (x0 + .07, y0 + .07, .345), (x1 - .07, y1 - .07, .387), .003)]
    for x, sx in ((x0 + .12, -1), (x1 - .12, 1)):
        for y, sy in ((y0 + .12, -1), (y1 - .12, 1)):                          # square legs that taper and lean out
            o = box('t', mat('leg'), (-1, -1, 0), (1, 1, 1))
            for v in o.data.vertices:
                k = .026 if v.co.z > .5 else .0155
                v.co = (x + v.co.x * k + (0 if v.co.z > .5 else sx * .055), y + v.co.y * k + (0 if v.co.z > .5 else sy * .045), v.co.z * .386)
            bevel(o, .0035, 2)
            lay(o, along='z')
            ps.append(rimmed(o, mat('leg-rim', '#74513a', .45)))
    t = join('table', ps)
    mark(t, use='table', part='table', top=.42)
    f = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    z, turn = .42, 4
    for i, (w, d, h, text, dx, a) in enumerate(((.345, .235, .043, 'NONLINEAR DYNAMICS', 0, 3), (.325, .225, .044, 'ELECTRICITY & MATERIALS', -.004, 1), (.305, .21, .034, 'THE LONG WAY HOME', .012, 5), (.29, .2, .032, 'FIELD NOTES', .0, 1))):
        c = mat(f'book{i}')
        o = [box('b', c, (-w / 2, -d / 2, 0), (w / 2, d / 2, .0035), .001), rimmed(box('b', c, (-w / 2, -d / 2, h - .0035), (w / 2, d / 2, h), .0016), mat(f'book{i}-rim', ('#56708a', '#8d8268', '#c8644c', '#9d98b4')[i], .5)),
             tube('b', c, [(-w / 2, -d / 2 + .004, h / 2), (w / 2, -d / 2 + .004, h / 2)], h / 2, 12), box('b', mat('paper'), (-w / 2 + .004, -d / 2 + .006, .0035), (w / 2 - .005, d / 2 - .006, h - .0035)),
             ]
        o[2].scale = (1, .35, 1)
        o[2].location.y = (-d / 2 + .004) * .65
        t_ = words('b', mat('gilt-dim' if i else 'gilt'), text, min(.024, w / len(text) * 1.15), (-.02, -d / 2 - h * .5 * .35 + .0035, h / 2), (90, 0, 0), .0006, f)
        o.append(t_)
        if i == 3:
            o.append(words('b', mat('gilt-dim'), text, .022, (0, .02, h + .0002), (0, 0, 0), .0004, f))
        b = join(f'book-{i}', o)
        b.location, b.rotation_euler = (-2.285 + dx, -2.715, z), (0, 0, math.radians(a + turn - 90))
        mark(b, use='read', part=f'book-{i}')
        z += h + .0008


def rug():
    x0, x1, y0, y1 = -3.72, -.35, -3.5, -1.04
    box('rug', mat('rug'), (x0, y0, 0), (x1, y1, .012), .004)
    lay(bpy.data.objects['rug'], lambda p, n: (p.x - x0, p.y - y0))
    r = random.Random(2)
    v, f = [], []
    for s, x in ((-1, x0), (1, x1)):
        y = y0 + .01
        v += [(x - s * .004, y0, .0125), (x + s * .016, y0, .009), (x + s * .016, y1, .009), (x - s * .004, y1, .0125)]
        f.append((len(v) - 4, len(v) - 3, len(v) - 2, len(v) - 1))
        while y < y1:
            bend, ln = r.gauss(0, .012), r.uniform(.055, .085)
            k = len(v)
            for t in (0, .5, 1):
                for w in (-1, 1):
                    v.append((x + s * ln * t, y + bend * t * t + w * .0062 * (1 - t * .35), .010 - .006 * t))
            f += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4)]
            y += r.uniform(.013, .0165)
    put('fringe', v, f, mat('fringe'))


def lamp():
    m = mat('black')
    x, y = -3.50, -.50
    top = VIEW.on(20, 122, 'y', y).z
    ps = [lathe('p', m, [(0, 0), (.15, 0), (.152, .012), (.13, .022), (.03, .028), (.012, .05), (0, .05)], 64, (x, y, 0)),
          tube('p', m, [(x, y, .03), (x, y, top - .02)] + spline([(x, y, top - .02), (x + .01, y - .005, top + .015), (x + .05, y - .02, top + .025), (x + .11, y - .05, top + .01)], .02)[1:], .011, 12)]
    # the shade, from the painting: neck at (75, 90), mouth centred on (100, 178)
    d = VIEW.at.y - y
    a = VIEW.away(74, 82, 3.7)
    far = min(np.arange(3.5, 4.2, .01), key=lambda k: abs((VIEW.away(99, 180, k) - a).normalized().dot(VIEW.ray(99, 180)) + .3))
    b = VIEW.away(99, 180, far)          # its mouth is turned a little to the painter
    ax = (b - a).normalized()
    ln = (b - a).length
    prof = [(0, 0), (.040, 0), (.046, .01), (.046, .075), (.052, .085), (.085, .11), (.122, .155), (.143, .205), (.150, ln - .003), (.150, ln), (.146, ln), (.138, .207), (.117, .158), (.08, .115), (0, .10)]
    sh = lathe('p', m, prof, 48)
    sh.data.materials.append(mat('white-in'))
    for p in sh.data.polygons:
        c = p.center
        if p.normal.x * c.x + p.normal.y * c.y < -.0001 or (p.normal.z > .2 and c.z > .09 and math.hypot(c.x, c.y) < .12):
            p.material_index = 1
    for q, li in ((q, li) for q in sh.data.polygons if q.material_index for li in q.loop_indices):           # its brightness follows its depth
        sh.data.uv_layers['UVMap'].data[li].uv = (.5, min(.995, max(.005, 1 - (sh.data.vertices[sh.data.loops[li].vertex_index].co.z - .1) / (ln - .1))))
    M = Matrix.Translation(a) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    sh.matrix_world = M
    ps.append(sh)
    lip = lathe('p', mat('lamp-edge', '#8f7a66', .35), [(.1475, ln - .003), (.1505, ln + .001), (.1525, ln - .003)], 64)
    lip.matrix_world = M
    ps.append(lip)
    ps.append(tube('p', mat('lamp-edge'), [(x - .003, y - .0100, .06), (x - .003, y - .0100, top - .03)], .0026, 6))              # the light that runs down its pole
    ps.append(lathe('p', mat('lamp-edge'), [(.1495, .0135), (.1535, .0115), (.1495, .0095)], 64, (x, y, 0)))
    ps.append(tube('p', m, [(x + .09, y - .04, top + .012), a + ax * .04], .012, 10))
    L = join('floor-lamp', ps)
    mark(L, use='lamp', part='floor-lamp', at=[round(c, 3) for c in (a + ax * ln)])
    bl = ball('lamp-bulb', mat('lamp-bulb'), .036, a + ax * (ln - .066))
    point(a + ax * (ln - .075), 36, '#ffbe80', .03, 'floor-lamp')
    pool = VIEW.on(112, 206, 'y', -.17)                                                      # what the shade throws on the wall: an arc that begins under its rim
    spot(pool, pool + Vector((.02, .10, -1)), 30, '#ffb878', 134, .7, .05, 'floor-lamp-wall')
    return a, ax


def bulbs():
    at = [VIEW.on(px, py, 'y', -.07) for px, py in ((121, 20), (210, 65), (300, 90), (379, 101), (456, 100), (519, 85), (575, 58), (625, 22))]
    wire = [p + Vector((0, 0, .062)) for p in at]
    hook, far = wire[0] + Vector((-.40, 0, .25)), Vector((WEST + .12, -.05, 2.42))          # from hook to hook it hangs in one arc
    arc = [far.lerp(hook, t) - Vector((0, 0, 4 * .30 * t * (1 - t))) for t in (k / 12 for k in range(13))]
    line = [hook] + wire + [VIEW.on(653, -12, 'y', -.05)]
    m = mat('black')
    ps = [tube('w', m, spline(line, .03), .004, 6), tube('w', m, arc, .004, 6)]
    for p in (hook, far):                                                    # a brass hook, its plate on the wall
        ps += [lathe('w', mat('brass'), [(0, 0), (.02, 0), (.02, .004), (.008, .009), (0, .009)], 20, (p.x, -.0005, p.z + .012), (90, 0, 0)), tube('w', mat('brass'), spline([(p.x, -.004, p.z + .012), (p.x, p.y - .012, p.z + .012), (p.x, p.y - .020, p.z), (p.x, p.y - .004, p.z - .010), (p.x, p.y + .010, p.z)], .008), .0042, 8)]
    end = line[-1]
    down = [end, VIEW.on(652, 60, 'y', -.05), VIEW.on(651, 100, 'y', -.05), VIEW.on(655, 170, 'y', -.045), VIEW.on(655, 240, 'y', -.04), Vector((end.x + .02, -.03, .5))]
    ps.append(tube('w', m, spline(down, .03), .0035, 6))
    extra = [VIEW.on(651, 113, 'y', -.07)] + [arc[k] + Vector((0, -.02, -.062)) for k in (2, 4, 6, 8, 10)]
    glass = []
    for p in at + extra:
        ps.append(lathe('w', m, [(0, .062), (.013, .06), (.0165, .05), (.0165, .024), (.012, .018)], 12, p))
        glass.append(ball('string-bulbs', mat('bulb'), .031, p, seg=16))
        point(p + Vector((0, -.012, -.02)), 1.6, '#ffaa62', .025, 'bulb')
    join('string-wire', ps)
    mark(join('string-bulbs', glass), use='lamp', part='string-bulbs')


def picture():
    x0, x1 = -2.165, -1.085
    z0, z1 = 1.12, 2.4
    q, e = .095, .036                                                       # the mount is four strips that end at the frame, so that no shade creeps in from under it
    ps = []
    for (xa, za), (xb, zb) in (((x0 + e, z0 + e), (x1 - e, z0 + q)), ((x0 + e, z1 - q), (x1 - e, z1 - e)), ((x0 + e, z0 + q), (x0 + q, z1 - q)), ((x1 - q, z0 + q), (x1 - e, z1 - q))):
        ps.append(put('pic', [(xa, -.027, za), (xb, -.027, za), (xb, -.027, zb), (xa, -.027, zb)], [(0, 1, 2, 3)], mat('mount')))
    ps.append(put('pic', [(x0 + q, -.024, z0 + q), (x1 - q, -.024, z0 + q), (x1 - q, -.024, z1 - q), (x0 + q, -.024, z1 - q)], [(0, 1, 2, 3)], mat('ink'), uv=lambda p, n: ((p.x - x0 - q) / (x1 - x0 - 2 * q), (p.z - z0 - q) / (z1 - z0 - 2 * q))))
    for (xa, za), (xb, zb) in (((x0 + q - .004, z0 + q - .004), (x1 - q + .004, z0 + q)), ((x0 + q - .004, z0 + q), (x0 + q, z1 - q)), ((x1 - q, z0 + q), (x1 - q + .004, z1 - q))):
        ps.append(put('pic', [(xa, -.0275, za), (xb, -.0275, za), (xb, -.0275, zb), (xa, -.0275, zb)], [(0, 1, 2, 3)], mat('rosewood')))
    for a, b in (((x0, z0), (x1, z0 + .035)), ((x0, z1 - .035), (x1, z1)), ((x0, z0), (x0 + .035, z1)), ((x1 - .035, z0), (x1, z1))):
        ps.append(box('pic', mat('frame'), (a[0], -.045, a[1]), (b[0], 0, b[1]), .005))
    join('picture', ps)


def behind():
    """What the painter had behind them: a shelf of records, a small desk with a chair, a plant, coats by the door."""
    m = mat
    x = WEST + .02
    ps = []
    for z in (0.06, .46, .86, 1.26):
        ps.append(box('sh', m('walnut'), (x, -3.6, z), (x + .36, -2.0, z + .025), .003, along='y'))
    for y in (-3.6, -2.82, -2.025):
        ps.append(box('sh', m('walnut'), (x, y, 0), (x + .36, y + .025, 1.285), .003, along='z'))
    join('record-shelf', ps)
    r = random.Random(6)
    rec = []
    cols = ['book0', 'book1', 'book2', 'book3', 'yarn-sun', 'yarn-cream', 'yarn-plum', 'yarn-sea']
    for z in (.087, .487):
        for y0, y1 in ((-3.56, -2.85), (-2.78, -2.05)):
            y = y0
            while y < y1:
                t = r.uniform(.004, .012)
                h = .312 + r.uniform(-.004, .004)
                rec.append(box('rec', m(r.choice(cols)), (x + .02 + r.uniform(0, .012), y, z), (x + .335, y + t, z + h)))
                y += t + .001
    y = -3.55
    while y < -2.9:
        t, h = r.uniform(.018, .045), r.uniform(.19, .27)
        rec.append(box('rec', m(r.choice(cols)), (x + .15, y, .887), (x + .15 + h * .7, y + t, .887 + h), .002))
        y += t + .001
    # the other top cubby: two boxes, a camera, a jar of pencils
    rec += [box('rec', m('yarn-cream'), (x + .06, -2.76, .887), (x + .33, -2.47, 1.07), .006), box('rec', m('yarn-sea'), (x + .08, -2.74, 1.071), (x + .31, -2.50, 1.19), .006), box('rec', m('mount'), (x + .3305, -2.66, .95), (x + .332, -2.57, 1.0)),
            box('rec', m('black'), (x + .20, -2.40, .887), (x + .28, -2.25, .985), .008, 3), lathe('rec', m('steel'), [(0, 0), (.036, 0), (.036, .04), (.030, .045), (0, .04)], 24, (x + .28, -2.325, .935), (0, 90, 0)),
            lathe('rec', m('yarn-rust'), [(0, 0), (.036, 0), (.04, .1), (.035, .1), (0, .02)], 20, (x + .27, -2.13, .887))]
    for i in range(6):
        rec.append(tube('rec', m('yarn-sun' if i % 2 else 'yarn-cream'), [(x + .27 + .01 * math.cos(i), -2.13 + .01 * math.sin(i), .90), (x + .27 + .03 * math.cos(i), -2.13 + .03 * math.sin(i), 1.05 + .01 * (i % 3))], .0035, 6))
    mark(join('records', rec), use='read', part='records')
    # turntable on top
    tt = [box('tt', m('leg'), (x + .02, -2.6, 1.287), (x + .35, -2.16, 1.37), .006), lathe('tt', m('black'), [(0, 0), (.15, 0), (.15, .012), (0, .013)], 48, (x + .18, -2.43, 1.372)), lathe('tt', m('yarn-rust'), [(.0, 0), (.05, 0)], 24, (x + .18, -2.43, 1.3865)),
          tube('tt', m('steel'), [(x + .30, -2.21, 1.375), (x + .30, -2.21, 1.40), (x + .2, -2.31, 1.392)], .004, 8)]
    mark(join('turntable', tt), use='music', part='turntable')
    # desk and chair in the south-east corner
    dk = [box('dk', m('walnut'), (-1.75, SOUTH + .02, .715), (-.45, SOUTH + .62, .745), .005, along='x')]
    for px in (-1.70, -.50):
        for py in (SOUTH + .07, SOUTH + .57):
            dk.append(tube('dk', m('black'), [(px, py, 0), (px, py, .715)], .013, 8))
    dk.append(box('dk', m('leg'), (-1.05, SOUTH + .04, .60), (-.5, SOUTH + .6, .712), .004, along='x'))
    join('desk', dk)
    lp = [box('lap', m('steel'), (-1.42, SOUTH + .22, .746), (-1.08, SOUTH + .45, .757), .003), box('lap', m('black'), (-1.4, SOUTH + .12, 0), (-1.1, SOUTH + .128, .2))]
    lp[1].location, lp[1].rotation_euler = (0, 0, .757), (0, 0, 0)
    join('laptop', lp)
    ch = [cushion('ch', m('mustard'), (.44, .42, .07), .4, at=(-1.25, SOUTH + .88, .45), n=10, sharp=.1, crease=.003), cushion('ch', m('mustard'), (.42, .3, .05), .4, at=(-1.25, SOUTH + 1.1, .74), turn=(98, 0, 0), n=10, sharp=.1, crease=.002)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            ch.append(tube('ch', m('leg'), [(-1.25 + sx * .17, SOUTH + .88 + sy * .15, .42), (-1.25 + sx * .21, SOUTH + .88 + sy * .2, 0)], [.017, .012], 10))
        ch.append(tube('ch', m('leg'), [(-1.25 + sx * .17, SOUTH + 1.05, .42), (-1.25 + sx * .17, SOUTH + 1.13, .8)], .012, 8))
    mark(join('chair', ch), use='sit', part='chair', seats=[[-1.25, SOUTH + .88, .48]], face=180)
    # a rubber plant in the north-west corner
    px, py = WEST + .5, -.55
    pl = [lathe('pl', m('yarn-cream'), [(0, 0), (.13, 0), (.17, .3), (.155, .3), (.14, .27), (0, .27)], 56, (px, py, 0))]
    mat('leaf', '#4b7450', .35, coat=.4)
    for i in range(26):
        z, a = .45 + i * .045, i * 2.4
        b, ln = Vector((px + math.cos(a) * .02, py + math.sin(a) * .02, z)), .26 - i * .003
        o = Vector((math.cos(a), math.sin(a), .55 - i * .008)).normalized()
        w = Vector((-math.sin(a), math.cos(a), 0))
        pts = [(t, math.sin(math.pi * min(1, t * .95 + .03)) ** .8 * .06) for t in (0, .2, .4, .6, .8, 1)]
        v, f = [], []
        for t, wd in pts:
            c = b + o * ln * t + Vector((0, 0, -.12 * t * t))
            v += [c - w * wd + Vector((0, 0, .012)), c, c + w * wd + Vector((0, 0, .012))]
        for k in range(5):
            f += [(k * 3, k * 3 + 1, k * 3 + 4, k * 3 + 3), (k * 3 + 1, k * 3 + 2, k * 3 + 5, k * 3 + 4)]
        pl.append(put('pl', v, f, mat('leaf'), smooth=True))
    pl.append(tube('pl', m('leg'), [(px, py, .25), (px + .01, py, .9), (px, py + .01, 1.62)], [.012, .009, .004], 8))
    join('plant', pl)
    # coats by the door
    ck = [box('ck', m('leg'), (-3.5, SOUTH + .0, 1.62), (-2.7, SOUTH + .025, 1.7), .004, along='x')]
    for i, c in enumerate(('book3', 'yarn-rust', 'book0')):
        cx = -3.35 + i * .25
        ck.append(tube('ck', m('brass'), [(cx, SOUTH + .02, 1.65), (cx, SOUTH + .07, 1.645), (cx, SOUTH + .075, 1.675)], .006, 8))
        ck.append(cloth('ck', m(c), lambda u, v, cx=cx, i=i: (cx + (u - .5) * (.1 + .26 * min(1, v * 3)) + .01 * math.sin(v * 7), SOUTH + .035 + .05 * (1 - abs(u - .5) * 1.6) * min(1, .3 + v * 4) + .012 * math.sin(u * 22 + i), 1.66 - v * (.8 + .1 * i)), 16, 14))
    join('coats', ck)
    # a small lamp on the desk and another on the records
    for name, at, k, power in (('desk-lamp', (-.72, SOUTH + .33, .745), .85, 14), ('shelf-lamp', (WEST + .2, -3.25, 1.285), 1, 18), ('corner-lamp', (WEST + .15, SOUTH + .21, 1.342), .86, 15)):
        o = [lathe('q', m('yarn-sea'), [(0, 0), (.055, 0), (.075, .03), (.082, .075), (.066, .125), (.03, .155), (.012, .165), (.012, .20), (0, .20)], 28), tube('q', m('brass'), [(0, 0, .19), (0, 0, .27)], .005, 8),
             lathe('q', m('shade'), [(.125, .20), (.085, .37)], 36), lathe('q', m('brass'), [(.1245, .198), (.1265, .198), (.1265, .204), (.1245, .204)], 36), lathe('q', m('brass'), [(.0845, .366), (.0865, .366), (.0865, .372), (.0845, .372)], 36)]
        lay(o[2], lambda p, n: (.5, (p.z - .2) / .17))
        o = join(name, o)
        o.location, o.scale = at, (k, k, k)
        mark(o, use='lamp', part=name, at=[at[0], at[1], at[2] + .28 * k])
        point((at[0], at[1], at[2] + .28 * k), power, '#ffbe84', .05, name)
    # pictures over the records, and on the bit of wall between the plant and the lamp a shelf with small things
    def framed(name, at, w, h, turn, k):
        o = [box('f', m('mat-board'), (-w / 2, -.012, 0), (w / 2, 0, h)), put('f', [(-w / 2 + .06, -.014, .06), (w / 2 - .06, -.014, .06), (w / 2 - .06, -.014, h - .06), (-w / 2 + .06, -.014, h - .06)], [(0, 1, 2, 3)], m(('print', 'ink', 'fern', 'moon')[k]), uv=lambda p, n: ((p.x + w / 2) / w, p.z / h))]
        for a_, b_ in (((-w / 2, 0), (w / 2, .02)), ((-w / 2, h - .02), (w / 2, h)), ((-w / 2, 0), (-w / 2 + .02, h)), ((w / 2 - .02, 0), (w / 2, h))):
            o.append(box('f', m('leg'), (a_[0], -.03, a_[1]), (b_[0], 0, b_[1]), .003))
        o = join(name, o)
        o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    m('print', tex=hills(), rough=.7, size=1)
    m('fern', tex=fern(), rough=.7, size=1)
    m('moon', tex=moon(), rough=.7, size=1)
    framed('print-1', (WEST, -2.35, 1.72), .46, .60, 90, 0)
    framed('print-2', (WEST, -2.95, 1.78), .36, .48, 90, 1)
    framed('print-3', (-5.05, 0, 1.18), .44, .58, 0, 2)
    o = [box('w', m('walnut'), (-4.72, -.2, 1.30), (-3.98, 0, 1.33), .003, along='x')]
    x = -4.68
    for i in range(9):
        t, h = r.uniform(.018, .04), r.uniform(.16, .23)
        o.append(box('w', m(r.choice(cols)), (x, -.17, 1.33), (x + t, -.03, 1.33 + h), .002))
        x += t + .001
    o += [lathe('w', m('yarn-rust'), [(0, 0), (.035, 0), (.055, .05), (.045, .11), (.02, .14), (.024, .17), (0, .165)], 24, (-4.30, -.10, 1.33)), lathe('w', m('yarn-cream'), [(0, 0), (.04, 0), (.05, .075), (.045, .075), (0, .06)], 24, (-4.12, -.10, 1.33))]
    for i in range(9):                                                       # a trailing plant
        a = i * 2.3
        q = spline([(-4.12, -.10, 1.40), (-4.12 + .05 * math.cos(a), -.10 + .04 * math.sin(a), 1.45), (-4.12 + .10 * math.cos(a), -.12 + .06 * math.sin(a), 1.36), (-4.12 + .12 * math.cos(a), -.13 + .06 * math.sin(a), 1.30 - .035 * i)], .03)
        o.append(tube('w', mat('leaf'), q, .002, 4))
        o += [ball('w', mat('leaf'), .015, p, (1, .5, 1.2), 6) for p in q[2:]]
    join('wall-shelf', o)
    # the corner by the hall door: a narrow set of shelves with a lamp in it, a picture beside it, a basket
    o = [box('co', m('leg'), (x_, y_, 0), (x_ + .022, y_ + .022, 1.78), .003, along='z') for x_ in (WEST + .02, WEST + .258) for y_ in (SOUTH + .03, SOUTH + .558)]
    for z in (.10, .50, .90, 1.32, 1.72):
        o.append(box('co', m('walnut'), (WEST + .02, SOUTH + .03, z), (WEST + .28, SOUTH + .58, z + .022), .003, along='y'))
    for z, y0, y1 in ((.122, SOUTH + .06, SOUTH + .54), (.522, SOUTH + .06, SOUTH + .40), (.922, SOUTH + .06, SOUTH + .36), (1.342, SOUTH + .37, SOUTH + .53)):
        y = y0
        while y < y1:
            t, h = r.uniform(.018, .042), r.uniform(.19, .28)
            o.append(box('co', m(r.choice(cols)), (WEST + .24 - h * .7, y, z), (WEST + .24, y + t, z + h), .002))
            y += t + .001
    o += [lathe('co', m('yarn-rust'), [(0, 0), (.04, 0), (.06, .06), (.05, .13), (.022, .16), (.026, .19), (0, .18)], 28, (WEST + .15, SOUTH + .485, .522)), lathe('co', m('yarn-cream'), [(0, 0), (.036, 0), (.045, .08), (.04, .08), (0, .07)], 24, (WEST + .17, SOUTH + .46, .922)),
          lathe('co', m('yarn-sea'), [(0, 0), (.045, 0), (.06, .08), (.054, .08), (0, .07)], 24, (WEST + .15, SOUTH + .40, 1.742))]
    for i in range(12):                                                    # a small plant on the top board
        a = i * 2.4
        q = spline([(WEST + .15, SOUTH + .40, 1.82), (WEST + .15 + .06 * math.cos(a), SOUTH + .40 + .06 * math.sin(a), 1.92 + .015 * (i % 4)), (WEST + .15 + .12 * math.cos(a), SOUTH + .40 + .12 * math.sin(a), 1.87)], .02)
        o += [tube('co', m('leaf'), q, .002, 4)] + [ball('co', m('leaf'), .016, p, (1, .5, 1.2), 6) for p in q[1:]]
    join('corner-shelf', o)
    framed('print-4', (WEST + .72, SOUTH, 1.18), .46, .62, 180, 3)
    o = [lathe('ba', m('yarn-sun'), [(0, .01), (.15, .01), (.17, .13), (.165, .26), (.15, .26), (.15, .05), (0, .05)], 36, (WEST + .62, SOUTH + .24, 0))]
    o += [cushion('ba', m('yarn-slate'), (.24, .24, .12), .9, .05, at=(WEST + .62, SOUTH + .24, .23), n=10, seed=3), ball('ba', m('yarn-red'), .055, (WEST + .57, SOUTH + .29, .30), seg=14), ball('ba', m('yarn-cream'), .05, (WEST + .69, SOUTH + .22, .30), seg=14)]
    join('wool-basket', o)
    # a paper lamp on the floor by the plant
    o = [lathe('pa', m('shade'), [(p.x, p.z) for p in spline([(.05, 0, .03), (.10, 0, .06), (.135, 0, .13), (.14, 0, .19), (.125, 0, .26), (.085, 0, .32), (.045, 0, .345)], .018)], 64), lathe('pa', m('leg'), [(0, 0), (.06, 0), (.06, .025), (.05, .034), (0, .034)], 56)]
    lay(o[0], lambda p, n: (.5, (p.z - .03) / .32))
    o = join('paper-lamp', o)
    o.location = (WEST + .46, -1.12, 0)
    mark(o, use='lamp', part='paper-lamp', at=[round(WEST + .46, 3), -1.12, .19])
    point((WEST + .46, -1.12, .19), 11, '#ffb87a', .06, 'paper-lamp')
    # the ceiling: a moulding all round, a rose with a lamp that is off
    for (x0, y0), (x1, y1) in (((WEST, -.05), (0, 0)), ((WEST, SOUTH), (0, SOUTH + .05)), ((WEST, SOUTH), (WEST + .05, 0)), ((-.05, SOUTH), (0, 0))):
        box('moulding', m('trim'), (x0, y0, TOP - .07), (x1, y1, TOP), .012)
    lathe('rose', m('ceiling'), [(0, TOP - .03), (.16, TOP - .03), (.2, TOP - .02), (.21, TOP - .008), (.25, TOP - .006), (.26, TOP)], 48, (-3.05, -2.9, 0))
    join('ceiling-lamp', [lathe('c', m('brass'), [(0, 0), (.045, 0), (.05, -.02), (.012, -.03), (.012, -.10), (.05, -.11), (.06, -.13), (0, -.13)], 28, (-3.05, -2.9, TOP - .03)), ball('c', m('mat-board'), .085, (-3.05, -2.9, TOP - .22), seg=28)])


def lights():
    # the city's glow through the glass
    y = (PANES[0][0] + PANES[-1][1]) / 2
    area((.35, y, 1.5), (-3, y, .6), (3.2, 1.9), 66, '#a3a7bd', 'window')
    area((.35, -2.2, 1.0), (-3, -2, .5), (.7, .9), 2.5, '#ff6fc0', 'neon')
    area((-4.2, -4.2, 2.1), (-2, -1.2, .3), (2.6, 1.3), 62, '#b0aba4', 'fill')                 # clear of the ceiling, or it draws a line there
    area((-3.6, -3.6, 2.60), (-3.6, -3.6, 0), (3.6, 3.0), 46, '#b0a89e', 'fill-room')
    area((-.12, -1.60, 1.75), (-1.0, -.95, .55), (.5, .9), 24, '#8fb4e6', 'evening')            # the window's own light on the arm, the seat's end and the curtain
    area((-.14, -2.55, 1.25), (-1.95, -2.55, .42), (.7, .5), 5, '#a690dc', 'evening-table')                  # and violet on the table's near end
    area((-5.0, -4.6, 2.55), (-5.0, -4.6, 0), (1.6, 1.2), 14, '#b0a89e', 'fill-back')
    sky('#3d3d46', .22)



def build():
    start()
    surfaces()
    city()
    room()
    curtains()
    sofa()
    throws()
    guitar()
    table()
    rug()
    lamp()
    bulbs()
    picture()
    behind()
    lights()


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    build()
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print(f'{ID}: built in {time.time() - t:.0f}s, {tris} triangles')
    if len(sys.argv) > 1:
        shoot(VIEW, sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24)
        print(f'shot at {time.time() - t:.0f}s')
