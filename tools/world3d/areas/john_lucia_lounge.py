"""John and Lucia's lounge: teal and mustard sofa, knitted throw, guitar, bulbs on a string, rain on the big window.

The corner where the sofa's wall meets the window's wall is the origin; the room lies west and south of it.
"""
import math
import random

import numpy as np

from kit import *
from night import rain

ID = 'john-lucia-lounge'
VIEW = View((-4.997, -4.574, 1.103), 44.8, -5.7, 1363)
WEST, SOUTH, TOP = -6.1, -5.5, 2.7
R = random.Random(4)


# -- surfaces ----------------------------------------------------------------------------------------------------------

def surfaces():
    wall = .5 + (noise(512, 512, 5, 1) - .5) * .22 + (noise(512, 512, 40, 2, 2) - .5) * .06
    mat('wall', '#565059', .92, tex=wall, height=noise(512, 512, 60, 3, 3), depth=.35, size=2.2)
    mat('trim', '#4a4450', .6)
    mat('ceiling', '#6d6872', .95, tex=wall, size=3)
    p, h = planks('#2c1d17', '#6a4631', 8, seed=5)
    mat('floor', tex=p, height=h, depth=3, rough=.42, size=(2.4, 1.2))
    p, h = wood('#35241c', '#75523c', seed=9, rings=5)
    mat('walnut', tex=p, height=h, depth=.8, rough=.34, size=(1.3, .65), coat=.25)
    p, h = wood('#38211a', '#6d4531', seed=12, rings=5)
    mat('leg', tex=p, rough=.45, size=(.8, .3))
    nap = .5 + (noise(512, 512, 5, 21, 4, (3, .8)) - .5) * .42
    mat('teal', '#1d4a50', .72, tex=nap, height=noise(512, 512, 90, 22, 2), depth=.6, size=.9, sheen=.5)
    mat('mustard', '#96692a', .74, tex=nap[::-1], height=noise(512, 512, 90, 23, 2), depth=.6, size=.9, sheen=.4)
    mat('ochre', '#b97a36', .74, tex=nap, height=noise(512, 512, 90, 24, 2), depth=.6, size=.8, sheen=.3)
    mat('plum', '#6d2436', .74, tex=nap, height=noise(512, 512, 90, 25, 2), depth=.6, size=.8, sheen=.3)
    mat('black', '#17151a', .32, metal=.3)
    mat('steel', '#8d8a8c', .28, metal=.9)
    mat('white-in', '#b9a88c', .6)
    mat('bulb', '#ffcf8a', glow=9)
    mat('lamp-bulb', '#ffd9a0', glow=14)
    mat('paper', '#d9cbb3', .85, tex=.46 + .08 * np.repeat(noise(8, 256, 60, 6, 1, (90, .5)), 32, 1), size=.06)
    fold = .5 + (noise(256, 512, 3, 31, 3, (.3, 6)) - .5) * .3
    mat('curtain', '#4a4346', .9, tex=fold, size=1)
    mat('sheer', '#8f7fa8', .9, tex=fold, size=1, alpha=.42)
    mat('frame', '#35313c', .5)
    mat('mat-board', '#8f8079', .9)
    mat('ink', tex=abstract(), rough=.6, size=1)
    mat('rug', tex=kilim(), height=noise(1024, 768, 200, 41, 1), depth=1, rough=.95, size=(3.37, 2.46))
    mat('fringe', '#b9a487', .95)
    w = noise(512, 256, 5, 51, 4)
    p, h = wood('#b87a3c', '#dda565', seed=33, rings=14)
    mat('spruce', tex=p, rough=.32, size=(.9, .45), coat=.5)
    p, h = wood('#3a1c12', '#74402a', seed=35, rings=6)
    mat('mahogany', tex=p, rough=.32, size=(.6, .3), coat=.5)
    mat('rosewood', '#2c1a15', .5)
    mat('ivory', '#e8dcc3', .4)
    mat('string', '#cdbf9f', .3, metal=.8)
    for n, c in YARN.items():
        mat('yarn-' + n, c, .95, sheen=.2)
    mat('under', '#33282c', .95)
    for i, c in enumerate(('#23364a', '#4d4638', '#8c3524', '#454552')):
        mat(f'book{i}', c, .6, tex=.5 + (w - .5) * .25, size=.3)
    mat('gilt', '#c9b98d', .5)
    mat('door', '#4c4149', .55, tex=.5 + (noise(256, 512, 5, 61, 3, (.6, 4)) - .5) * .16, size=1)
    mat('brass', '#a8813f', .3, metal=.9)


YARN = {'rust': '#b8452a', 'cream': '#d3c3a8', 'plum': '#6a3346', 'sun': '#d1913a', 'moss': '#5a6b3a', 'red': '#c23f2c', 'slate': '#3e5a70', 'sea': '#2f6467'}


def abstract():
    """The dark ink picture on the wall."""
    n, k = noise(512, 512, 4, 71, 5), noise(512, 512, 11, 72, 5)
    t = np.clip((n * .6 + k * .4 - .47) * 6 + .5, 0, 1)
    return mix('#26242a', '#6a6468', t) * (.86 + .28 * noise(512, 512, 60, 73, 2))[..., None]


def kilim():
    """Stepped diamonds in red, navy, rust and cream, worn at the edges of each colour."""
    w, h = 1024, 768
    c = {k: np.array(linear_free(v), np.float32) for k, v in dict(red='#8a2a22', dark='#54191d', navy='#23304a', rust='#a94a2a', cream='#a38a70', blue='#3a4f6b', sun='#b0743a').items()}
    st = 6                                                                  # the size of a knot step
    wob = (noise(w, h, 60, 81, 2) - .5) * 20
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    x, y = ((X + wob) // st) * st, ((Y + wob[::-1]) // st) * st
    out = np.empty((h, w, 3), np.float32)
    out[:] = c['red']

    def diamond(cx, cy, r, k, name, ring=None):
        d = np.abs(x - cx) * k + np.abs(y - cy)
        m = d < r if ring is None else (d < r) & (d > r - ring)
        out[m] = c[name]
    for cx in range(0, w + 200, 192):
        for cy, big in ((h // 2, 1), (h // 2 - 192, .8), (h // 2 + 192, .8), (h // 2 - 384, 1), (h // 2 + 384, 1)):
            o = 96 if big < 1 else 0
            s = (cx // 192) % 2
            for r, n in ((142, 'navy' if s else 'dark'), (124, 'cream'), (116, 'rust' if s else 'navy'), (90, 'red'), (70, 'cream'), (62, 'navy' if s else 'rust'), (38, 'sun'), (20, 'dark')):
                diamond(cx + o, cy, r * big, .8, n)
    # small hooked figures scattered in the ground
    r = np.random.default_rng(8)
    for _ in range(420):
        cx, cy, n = r.integers(w), r.integers(h), list(c)[r.integers(7)]
        a, b = r.integers(2, 5) * st, r.integers(1, 3) * st
        m = (np.abs(x - cx) < a) & (np.abs(y - cy) < b) | (np.abs(x - cx) < b) & (np.abs(y - cy) < a * .7)
        out[m] = c[n]
    # borders: a dark band with a cream chain, then a zigzag
    e = np.minimum(np.minimum(X, w - 1 - X), np.minimum(Y, h - 1 - Y))
    along = np.where(np.minimum(X, w - 1 - X) < np.minimum(Y, h - 1 - Y), Y, X)
    out[e < 92] = c['dark']
    zig = np.abs((along % 64) - 32)
    band = (e >= 40) & (e < 84)
    out[band] = c['navy']
    out[band & (np.abs(e - 46 - zig * 1.0) < 12)] = c['rust']
    out[(e >= 84) & (e < 92)] = c['cream']
    out[(e >= 14) & (e < 34)] = c['red']
    out[(e >= 19) & (e < 29) & ((along // 14) % 2 == 0)] = c['cream']
    out[e < 6] = c['dark']
    t = noise(w, h, 9, 82, 4)
    out *= (.72 + .5 * t + .1 * ((Y % 4) < 2))[..., None]
    return np.clip(out, 0, 1)


# -- the city behind the glass --------------------------------------------------------------------------------------------

def city(far=9.0):
    """One soft picture a few metres outside: towers, their windows, neon, all blurred by the rain."""
    from PIL import Image, ImageDraw, ImageFilter
    y0, y1, z0, z1 = 14.0, -14.0, -7.0, 9.0                                  # left and right edge as seen from inside
    w, h = 1792, 1024
    at = lambda px, py: ((lambda p: ((p.y - y0) / (y1 - y0) * w, (z1 - p.z) / (z1 - z0) * h))(VIEW.on(px, py, 'x', far)))
    r = random.Random(12)
    top = np.linspace(0, 1, h)[:, None, None]
    a = np.array(linear_free('#1c1e2e')) * (1 - top) + np.array(linear_free('#3c3c54')) * top
    sky_ = Image.fromarray((np.repeat(a, w, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(sky_)
    line = at(900, 260)[1]
    for tone, n, hi in (('#2b2d42', 26, 190), ('#1f2032', 30, 130), ('#161724', 34, 80)):
        for i in range(n):
            x, b = r.uniform(-50, w), r.uniform(30, 90)
            t = line + 40 - r.uniform(.25, 1) * hi
            d.rectangle([x, t, x + b, h], fill=tone)
    x, y = at(935, 140)
    d.rectangle([x - 45, y, x + 50, h], fill='#14151f')
    im = sky_.filter(ImageFilter.GaussianBlur(2.5))
    glow = Image.new('RGB', (w, h))
    g = ImageDraw.Draw(glow)
    tones = ['#ffc47a', '#ffb060', '#ffd9a8', '#a9c4e8', '#ff6fae', '#ff5fa0', '#d8dcf0']
    for i in range(620):
        x, y = r.uniform(0, w), line + abs(r.gauss(0, 1)) * 85 - 45
        s = r.choice([.8, 1.2, 1.6, 2, 3.4])
        g.ellipse([x - s, y - s, x + s, y + s], fill=r.choice(tones))
        if r.random() < .35:                                                  # its reflection on the wet street
            g.rectangle([x - s * .6, line + 110, x + s * .6, line + 110 + r.uniform(20, 120)], fill=r.choice(['#7a3560', '#6a4c3a', '#54506e']))
    for px, py, ww, hh, c in ((868, 200, 14, 60, '#b8cfee'), (1005, 226, 6, 30, '#ff7fc0'), (1270, 90, 40, 34, '#6f86ac'), (1270, 258, 26, 40, '#8d94ac'),
                              (966, 255, 9, 7, '#ff69b4'), (930, 268, 34, 5, '#ffcc88'), (1150, 297, 9, 9, '#ffe0b0'), (1104, 270, 10, 7, '#ff6aa0'), (1007, 330, 5, 22, '#ff5a90')):
        x, y = at(px, py)
        k = abs(at(px + 10, py)[0] - x) / 10
        g.ellipse([x - ww * k * .6, y - hh * k * .6, x + ww * k * .6, y + hh * k * .6], fill=c) if ww < 12 and hh < 12 else g.rectangle([x - ww * k / 2, y - hh * k / 2, x + ww * k / 2, y + hh * k / 2], fill=c)
    big = np.asarray(glow.filter(ImageFilter.GaussianBlur(11)), np.float32) / 255
    small = np.asarray(glow.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
    # the tall pink sign, sharper than the rest
    sign = Image.new('RGB', (w, h))
    s = ImageDraw.Draw(sign)
    (xa, ya), (xb, yb) = at(1163, 138), at(1189, 242)
    s.rectangle([xa, ya, xb, yb], fill='#c93f9c')
    n = 6
    for i in range(n):
        y = ya + (yb - ya) * (i + .5) / n
        u, v = (xb - xa) * .3, (yb - ya) / n * .33
        cx = (xa + xb) / 2
        for q in (((-u, v), (0, -v)), ((0, -v), (u, v)), ((-u, 0), (u, 0)), ((-u, -v), (u, -v)), ((-u, v), (u, v)), ((u, -v), (u, v)))[i % 2:4 + i % 3]:
            s.line([cx + q[0][0], y + q[0][1], cx + q[1][0], y + q[1][1]], fill='#ffe0fa', width=3)
    halo = np.asarray(sign.filter(ImageFilter.GaussianBlur(26)), np.float32) / 255
    sharp = np.asarray(sign.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    a = np.asarray(im, np.float32) / 255 + big * .75 + small * .8 + halo * .5
    a = np.where(sharp.max(2, keepdims=True) > .15, np.maximum(a, sharp), a)
    mat('city', tex=np.clip(a, 0, 1), rough=1, glow=.9)
    put('city', [(far, y0, z0), (far, y1, z0), (far, y1, z1), (far, y0, z1)], [(0, 1, 2, 3)][::1], mat('city'), uv=lambda p, n: ((p.y - y0) / (y1 - y0), (p.z - z0) / (z1 - z0)))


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
    m('rain', tex=rain(), rough=.4, size=(1.3, 1.3), glow=.35)
    for y0, y1 in PANES:
        q = put('glass', [(.05, y0, SILL), (.05, y1, SILL), (.05, y1, HEAD), (.05, y0, HEAD)], [(0, 1, 2, 3)], m('rain'), uv=lambda p, n: (-p.y, p.z))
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
    hang('curtain', mat('curtain'), -.04, -.72, 8, .13, -.05, True)
    hang('sheer', mat('sheer'), -.55, -.98, 7, .08, -.04)
    hang('curtain-south', mat('curtain'), -4.2, -4.95, 8, .13, -.05, True, -1)
    tube('rail', mat('black'), [(-.1, -.01, 2.53), (-.1, -5.1, 2.53)], .012)


# -- the sofa and what lies on it ----------------------------------------------------------------------------------------------

SX0, SX1, SF, SB = -3.40, -.74, -1.385, -.14            # sofa: west, east, front, back
ARM = .19


def sofa():
    t, y = mat('teal'), mat('mustard')
    xs, xe = SX0 + ARM, SX1 - ARM
    parts = [box('s', t, (xs - .02, SF + .03, .17), (xe + .02, SB, .325), .015, 2),
             box('s', t, (SX0 + .06, SB - .16, .17), (SX1 - .06, SB, .8), .04, 3)]
    for x, s in ((SX0, 1), (SX1, -1)):                         # arms, a little fuller at the top
        a = box('s', t, (min(x, x + s * ARM), SF, .165), (max(x, x + s * ARM), SB + .01, .69), .05, 4)
        for v in a.data.vertices:
            v.co.x += -s * .012 * max(0, (v.co.z - .2) / .5) ** 1.5
        parts.append(a)
        l, r_ = min(x, x + s * ARM) + .012, max(x, x + s * ARM) - .012
        o = [(l, .19), (r_, .19), (r_, .3), (r_, .45), (r_, .6), (r_ - .02, .665), (r_ - .05, .679), (l + .05, .679), (l + .02, .665), (l, .6), (l, .45), (l, .3)]
        o = [(px - s * .012 * max(0, (pz - .2) / .5) ** 1.5, pz) for px, pz in o]
        parts.append(tube('s', t, spline([(px, SF + .002, pz) for px, pz in o], .03, True), .004, 6, closed=True))       # piping
    n = (xe - xs) / 2.0
    for w0, w1 in ((xs, xs + .72), (xs + .72, xs + 1.13 + .39), (xs + 1.52, xe)):
        c = cushion('s', t, (w1 - w0 - .006, 1.0, .17), .32, at=((w0 + w1) / 2, SF + .505, .385), n=16, sharp=.05, crease=.004, seed=int(w0 * 50))
        parts.append(c)
        for z in (.43, .345):
            q = [(w0 + .03, SF + .03), (w0 + .012, SF + .012), (w1 - .012, SF + .012), (w1 - .03, SF + .03)]
            parts.append(tube('s', t, spline([(px, py - .004, z) for px, py in q], .05), .005, 6))
    for w0, w1, m in ((xs - .1, xs + .4, t), (xs + .4, xs + 1.09, y), (xs + 1.09, xe + .1, y)):
        parts.append(cushion('s', m, (w1 - w0 - .006, .50, .24), .42, at=((w0 + w1) / 2, SB - .27, .645), turn=(78, 0, 0), n=16, sharp=.06, crease=.006, seed=int(w0 * 70)))
    s = join('sofa', parts)
    legs = [lathe('l', mat('leg'), [(0, 0), (.017, 0), (.027, .17), (0, .17)], 14, (x, yy, 0)) for x in (SX0 + .12, SX1 - .12) for yy in (SF + .09, SB - .1)]
    join('sofa-legs', legs)
    mark(s, use='sit', part='sofa', seats=[[-2.05, -.95, .46], [-1.35, -.95, .46], [-2.75, -.95, .48]], face=180)
    cushion('pillow-ochre', mat('ochre'), (.62, .44, .19), .9, .1, at=(-2.83, -.86, .635), turn=(52, 12, 14), crease=.006, seed=2, sharp=.3, n=22)
    cushion('pillow-teal', mat('teal'), (.52, .48, .17), .9, .1, at=(-1.22, -.72, .66), turn=(64, -6, -8), crease=.01, seed=5, sharp=.3, n=22)
    cushion('pillow-plum', mat('plum'), (.46, .44, .16), .9, .1, at=(-.97, -.62, .66), turn=(66, 8, -22), crease=.01, seed=8, sharp=.3, n=22)


def stitch(verts, faces, p, along, side, up, lean, size):
    """One loop of thick yarn: a fat grain of rice lying along the braid, leaning to a side."""
    ln, wd, ht = size
    a = along * math.cos(lean) + side * math.sin(lean)
    b = up.cross(a).normalized()
    k = len(verts)
    ring, seg = 5, 7
    for i in range(1, ring):
        t = math.pi * i / ring
        r, x = math.sin(t) ** .8, -math.cos(t)
        for j in range(seg):
            q = math.tau * j / seg
            verts.append(p + a * (x * ln / 2) + b * (math.cos(q) * r * wd / 2) + up * (math.sin(q) * r * ht / 2 + (1 - x * x) * .003))
    verts += [p - a * (ln / 2), p + a * (ln / 2)]
    for i in range(ring - 2):
        for j in range(seg):
            faces.append((k + i * seg + j, k + i * seg + (j + 1) % seg, k + (i + 1) * seg + (j + 1) % seg, k + (i + 1) * seg + j))
    lo, hi = k + (ring - 1) * seg, k + (ring - 1) * seg + 1
    for j in range(seg):
        faces.append((lo, k + (j + 1) % seg, k + j))
        faces.append((hi, k + (ring - 2) * seg + j, k + (ring - 2) * seg + (j + 1) % seg))


def throw(name, path, n, colours, seed):
    """A knitted throw of n braids. path(u, s) -> point: u across from 0 to 1, s in metres along; and the length for u."""
    r = random.Random(seed)
    fn, length = path
    groups = {}
    for k in range(n):
        u = (k + .5) / n
        L = length(u) + r.uniform(-.05, .05)
        tone = colours[k % len(colours)]
        second = colours[(k + 3) % len(colours)]
        change = r.uniform(.55, .8) * L if r.random() < .5 else 9
        s, step = 0, .031
        while s < L:
            p, q = fn(u, s), fn(u, s + .01)
            along = (q - p).normalized()
            side = (fn(min(1, u + .02), s) - fn(max(0, u - .02), s))
            wide = side.length / (.04 if .02 < u < .98 else .02)
            side = (side - along * side.dot(along)).normalized()
            up = along.cross(side).normalized()
            half = wide / n
            c = second if s > change else tone
            v, f = groups.setdefault(c, ([], []))
            for sgn in (-1, 1):
                j = Vector((r.gauss(0, .0016), r.gauss(0, .0016), r.gauss(0, .0016)))
                stitch(v, f, p + side * (sgn * half * .27) + up * (.008 + r.uniform(0, .004)) + j + along * (.5 * step * (sgn > 0)), along, side, up, sgn * -.52 + r.gauss(0, .07), (half * .86, half * .47, .026))
            s += step
    obs = [put(name, v, f, mat('yarn-' + c), smooth=True) for c, (v, f) in groups.items()]
    top = max(length(u / 8) for u in range(9))
    obs.append(cloth(name, mat('under'), lambda u, v: fn(u, v * length(u) * .97), 12, 60))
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
        x0, x1, x2, x3 = -2.93 + .70 * u, -2.86 + .76 * u, -3.0 + .92 * u, -3.0 + .66 * u
        return bent([(x0, SB - .02, .66), (x0, SB - .04, .955), (x0 + .01, SB - .2, .955), (x1, SB - .46, .52), (x1 + .02, SB - .52, .492), (x2, SF + .02, .492), (x3, SF - .04, .43), (x3, SF - .055, .1)], .07)

    def f(u, s):
        p = back(u)[1](s).copy()
        p.x += wob(u, s, .008, 1)
        p.z += abs(wob(u, s, .006, 2)) + (.012 * math.sin(u * 14 + s * 4) if .95 < s < 1.7 else 0)
        return p
    under = [bpy.data.objects['sofa']]
    throw('throw', drape((f, lambda u: back(u)[0] - .02 - .19 * abs(math.sin(u * 5 + .6)) * (.4 + u)), under), 10, ['rust', 'cream', 'plum', 'sun', 'moss', 'red', 'slate', 'plum', 'sun', 'slate'], 1)

    def arm(u):
        y = -.62 - .66 * u
        return bent([(-3.13, y + .03, .50), (-3.215, y, .70), (-3.29, y, .728), (-3.43, y - .01, .715), (-3.492, y - .02, .60), (-3.46, y - .03 - .03 * u, .02)], .06)

    def g(u, s):
        p = arm(u)[1](s).copy()
        p.y += wob(u, s, .01, 4)
        p.x -= abs(wob(u, s, .010, 5)) + .02 * max(0, s - .5)
        return p
    throw('throw-arm', drape((g, lambda u: arm(u)[0] - .03 - .17 * abs(math.cos(u * 4.2))), under), 9, ['cream', 'slate', 'sea', 'sun', 'red', 'plum', 'rust', 'plum', 'sun'], 2)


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
            parts.append(box('g', m('steel'), (-w, y - .001, .107), (w, y + .001, .1083)))
        if k in (3, 5, 7, 9, 12):
            parts.append(lathe('g', m('ivory'), [(0, 0), (.0035, 0)], 10, (0, (y + bridge + scale * 2 ** (-(k - 1) / 12)) / 2, .1073)))
    parts.append(box('g', m('ivory'), (-.0215, nut, .1), (.0215, nut + .005, .1095)))
    head = [(-.0215, 0), (.0215, 0), (.033, .035), (.036, .165), (.02, .178), (0, .172), (-.02, .178), (-.036, .165), (-.033, .035)]
    hd = [slab('h', m('mahogany'), head, .016, .002, at=(0, 0, -.006))]
    for s in (-1, 1):
        for k in range(3):
            y = .05 + k * .042
            hd += [lathe('h', m('steel'), [(0, .024), (.004, .024), (.004, .0), (0, 0)], 10, (s * .021, y, 0)), tube('h', m('steel'), [(s * .03, y, .003), (s * .05, y, .003)], .0025, 6),
                   ball('h', m('steel'), .008, (s * .056, y, .003), (1, .75, .5), 8)]
    move(hd, (0, nut + .004, .096), (-12, 0, 0))
    parts += hd
    for k in range(6):
        a, b = -.026 + k * .0104, -.0175 + k * .007
        parts.append(tube('g', m('string'), [(a, bridge - .012, .1095), (a, bridge, .1118), (b, nut + .003, .1098), (b * .9, nut + .05, .098)], .0007 - k * .00005, 4))
    g = join('guitar', parts)
    # stood so that its sound hole, nut and bridge fall where the painting has them
    from scipy.optimize import least_squares
    want = [((0, .318, .1), (713, 420)), ((0, .855, .1), (657, 277)), ((0, .143, .1), (731, 471)), ((0, 1.03, .062), (631, 240))]

    def place(q):
        x, y, lean, roll, yaw, k = q
        return Matrix.Translation((x, y, .02)) @ Euler((0, 0, yaw)).to_matrix().to_4x4() @ Euler((lean, 0, 0)).to_matrix().to_4x4() @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Scale(k, 4)
    err = lambda q: np.concatenate([np.array([np.subtract(VIEW.px(place(q) @ Vector(a)), b) for a, b in want]).ravel(), [(q[2] - 1.2) * 30, (q[4] + .55) * 12, (q[5] - 1.08) * 200, (q[1] + 1.66) * 8]])
    s = least_squares(err, [-1.6, -1.72, 1.22, .35, -.5, 1.05])
    print('guitar', s.x.round(2), 'px off', np.abs(s.fun[:8]).max().round(1))
    g.matrix_world = place(s.x)
    mark(g, use='play', part='guitar')


def table():
    m = mat('walnut')
    x0, x1, y0, y1 = -2.97, -1.73, -2.97, -2.17
    ps = [box('t', m, (x0, y0, .388), (x1, y1, .42), .006, 2), box('t', m, (x0 + .07, y0 + .07, .345), (x1 - .07, y1 - .07, .389), .003)]
    for x, sx in ((x0 + .12, -1), (x1 - .12, 1)):
        for y, sy in ((y0 + .12, -1), (y1 - .12, 1)):
            ps.append(tube('t', mat('leg'), [(x, y, .385), (x + sx * .055, y + sy * .045, 0)], [.029, .0155], 14))
    t = join('table', ps)
    mark(t, use='table', part='table', top=.42)
    f = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    z, turn = .42, 4
    for i, (w, d, h, text, dx, a) in enumerate(((.345, .235, .043, 'NONLINEAR DYNAMICS', 0, 3), (.325, .225, .044, 'ELECTRICITY & MATERIALS', -.004, 1), (.305, .21, .034, 'THE LONG WAY HOME', .012, 5), (.29, .2, .032, 'FIELD NOTES', .0, 1))):
        c = mat(f'book{i}')
        o = [box('b', c, (-w / 2, -d / 2, 0), (w / 2, d / 2, .0035), .001), box('b', c, (-w / 2, -d / 2, h - .0035), (w / 2, d / 2, h), .001),
             tube('b', c, [(-w / 2, -d / 2 + .004, h / 2), (w / 2, -d / 2 + .004, h / 2)], h / 2, 12), box('b', mat('paper'), (-w / 2 + .004, -d / 2 + .006, .0035), (w / 2 - .005, d / 2 - .006, h - .0035)),
             ]
        o[2].scale = (1, .35, 1)
        o[2].location.y = (-d / 2 + .004) * .65
        t_ = words('b', mat('gilt'), text, min(.024, w / len(text) * 1.15), (-.02, -d / 2 - h * .5 * .35 + .0035, h / 2), (90, 0, 0), .0006, f)
        o.append(t_)
        if i == 3:
            o.append(words('b', mat('gilt'), text, .022, (0, .02, h + .0002), (0, 0, 0), .0004, f))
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
        while y < y1:
            bend, ln = r.gauss(0, .012), r.uniform(.055, .085)
            k = len(v)
            for t in (0, .5, 1):
                for w in (-1, 1):
                    v.append((x + s * ln * t, y + bend * t * t + w * .0045 * (1 - t * .5), .009 - .006 * t))
            f += [(k, k + 1, k + 3, k + 2), (k + 2, k + 3, k + 5, k + 4)]
            y += r.uniform(.013, .019)
    put('fringe', v, f, mat('fringe'))


def lamp():
    m = mat('black')
    x, y = -3.50, -.50
    top = VIEW.on(20, 122, 'y', y).z
    ps = [lathe('p', m, [(0, 0), (.15, 0), (.152, .012), (.13, .022), (.03, .028), (.012, .05), (0, .05)], 40, (x, y, 0)),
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
    M = Matrix.Translation(a) @ ax.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    sh.matrix_world = M
    ps.append(sh)
    ps.append(tube('p', m, [(x + .09, y - .04, top + .012), a + ax * .04], .012, 10))
    L = join('floor-lamp', ps)
    mark(L, use='lamp', part='floor-lamp', at=[round(c, 3) for c in (a + ax * ln)])
    bl = ball('lamp-bulb', mat('lamp-bulb'), .033, a + ax * (ln - .055))
    point(a + ax * (ln - .02), 42, '#ffbe80', .035, 'floor-lamp')
    return a, ax


def bulbs():
    at = [VIEW.on(px, py, 'y', -.07) for px, py in ((121, 20), (210, 65), (300, 90), (379, 101), (456, 100), (519, 85), (575, 58), (625, 22))]
    wire = [p + Vector((0, 0, .062)) for p in at]
    far = Vector((WEST + .05, -.05, 2.25))
    left = wire[0] + Vector((-.42, 0, .25))
    line = [Vector((-4.6, -.05, 2.3)), Vector((-4.05, -.05, 2.09)), left] + wire + [VIEW.on(653, -12, 'y', -.05)]
    m = mat('black')
    ps = [tube('w', m, spline(line, .03), .004, 6)]
    end = line[-1]
    down = [end, VIEW.on(652, 60, 'y', -.05), VIEW.on(651, 100, 'y', -.05), VIEW.on(655, 170, 'y', -.045), VIEW.on(655, 240, 'y', -.04), Vector((end.x + .02, -.03, .5))]
    ps.append(tube('w', m, spline(down, .03), .0035, 6))
    extra = [VIEW.on(651, 113, 'y', -.07), Vector((-3.52, -.07, 1.99)), Vector((-4.02, -.07, 2.0)), Vector((-4.45, -.07, 2.18))]
    glass = []
    for p in at + extra:
        ps.append(lathe('w', m, [(0, .062), (.013, .06), (.0165, .05), (.0165, .024), (.012, .018)], 12, p))
        glass.append(ball('string-bulbs', mat('bulb'), .0265, p, seg=14))
        point(p + Vector((0, -.035, -.005)), 4.2, '#ffac62', .03, 'bulb')
    join('string-wire', ps)
    mark(join('string-bulbs', glass), use='lamp', part='string-bulbs')


def picture():
    x0, x1 = -2.165, -1.085
    z0, z1 = 1.12, 2.4
    ps = [box('pic', mat('mat-board'), (x0 + .03, -.025, z0 + .03), (x1 - .03, -.005, z1 - .03))]
    q = .095
    ps.append(put('pic', [(x0 + q, -.027, z0 + q), (x1 - q, -.027, z0 + q), (x1 - q, -.027, z1 - q), (x0 + q, -.027, z1 - q)], [(0, 1, 2, 3)], mat('ink'), uv=lambda p, n: ((p.x - x0) / 1.1, p.z)))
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
        rec.append(box('rec', m(r.choice(cols)), (x + .05, y, .887), (x + .05 + h * .7, y + t, .887 + h), .002))
        y += t + .001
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
    pl = [lathe('pl', m('yarn-cream'), [(0, 0), (.13, 0), (.17, .3), (.155, .3), (.14, .27), (0, .27)], 28, (px, py, 0))]
    mat('leaf', '#2c4a35', .35, coat=.4)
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


def lights():
    # the city's glow through the glass
    y = (PANES[0][0] + PANES[-1][1]) / 2
    area((.35, y, 1.5), (-3, y, .6), (3.2, 1.9), 70, '#9aa0cc', 'window')
    area((.35, -2.2, 1.0), (-3, -2, .5), (.7, .9), 5, '#ff6fc0', 'neon')
    area((-4.2, -4.2, 2.1), (-2, -1.2, .3), (2.6, 1.3), 52, '#a8a0ac', 'fill')                 # clear of the ceiling, or it draws a line there
    sky('#3d3a5a', .22)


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
