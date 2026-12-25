"""The university library at night: a panelled wall of books, brass wall lights, long tables with green banker's lamps, and
rain on the tall windows with the city behind.

The corner where the wall of books meets the window's wall is the origin; the room lies west and south of it.
"""
import math
import random

import numpy as np

from kit import *

ID = 'library'
VIEW = View((-5.946, -6.734, 1.161), 36.21, -1.223, 1557.4)
WEST, SOUTH, TOP = -14.0, -11.0, 3.75
SHELF = (.80, 1.165, 1.527, 1.885, 2.24)                          # tops of the boards the books stand on
OPEN = 2.55                                                       # top of the book bays
DEEP = .38                                                        # how far the bookcases go into the wall
DOOR = (-7.5, -5.7, 2.35)                                         # the double doors in the south wall: from, to, height
T = .75                                                           # table height


# -- surfaces ----------------------------------------------------------------------------------------------------------

def surfaces():
    p, h = grain('#302825', '#463b36', seed=5, soft=.5)
    mat('panel', tex=p, height=h, depth=.25, rough=.42, size=(1.5, .34), coat=.1)
    mat('panel-edge', '#66513f', .36, tex=.5 + (noise(256, 256, 6, 7, 3, (4, 1)) - .5) * .4, size=.8)
    mat('lip', '#42362f', .42, tex=.5 + (noise(256, 256, 6, 7, 3, (4, 1)) - .5) * .4, size=.8)
    mat('case-back', '#2a2422', .9)
    p, h = tabletop()
    mat('top', tex=p, height=h, depth=.45, rough=.36, size=(2.6, 1.0), coat=.1)
    p, h = grain('#1b1614', '#342a26', seed=15)
    mat('table', tex=p, height=h, depth=.5, rough=.36, size=(1.2, .6), coat=.12)
    mat('edge', '#a98468', .34)                                   # corners worn light by many sleeves
    p, h = grain('#3a2c27', '#5d483f', seed=35, soft=.8)
    mat('side', tex=p, height=h, depth=.35, rough=.4, size=(1.2, .3), coat=.1)
    p, h = grain('#2f2725', '#50443f', seed=45, soft=.7)
    mat('leg', tex=p, height=h, depth=.4, rough=.4, size=(1.2, .4), coat=.1)
    p, h = grain('#4c3328', '#8a6049', seed=25)
    mat('rubbed', '#8c6d57', .34)
    mat('chair', tex=p, height=h, depth=.5, rough=.36, size=(.9, .45), coat=.2)
    p, h = boards()
    mat('floor', tex=p, height=h, depth=1.1, rough=.24, size=(3.2, 1.26))
    n = noise(512, 512, 4, 1, 5)
    crack = np.clip(1 - np.abs(noise(512, 512, 3, 9, 4) - .5) * 60, 0, 1) * (noise(512, 512, 2, 10, 2) > .55)
    mat('stone', '#86858e', .9, tex=.5 + (n - .5) * .1 - crack * .025, height=n * .6 - crack * .15, depth=1.2, size=2.4)
    mat('ceiling', '#3c3736', .95, tex=.5 + (n - .5) * .2, size=3)
    mat('frame', '#383846', .5, tex=.5 + (noise(256, 256, 6, 12, 3, (3, 1)) - .5) * .3, size=1)
    mat('rain', tex=drops(), rough=.5, size=(1.6, 1.6), glow=1)
    mat('books', tex=spines(), rough=.62, size=1)
    mat('brass', '#ab9f86', .29, metal=.96)
    mat('brass-dark', '#85776a', .33, metal=.95)
    mat('stem', tex=polish('#17130f', '#4f463a', '#bdaf95', 1), rough=.3, metal=.55, size=1, glow=.12)
    mat('foot', tex=polish('#12100e', '#322d27', '#9a8c74', 2), rough=.32, metal=.5, size=1, glow=.05)
    mat('shade', tex=shade_glow(), rough=.12, size=1, glow=.55, coat=.45)
    mat('under', '#0c0908', .9)
    mat('halo', tex=glimmer(), rough=1, size=1, glow=1)
    mat('lining', '#ffdf9c', .5, glow=1.5)
    mat('bulb', '#ffe2ad', glow=14)
    mat('sconce', tex=candle(), rough=.7, size=1, glow=2.4)
    mat('runner', tex=runner(), height=noise(512, 512, 120, 41, 1), depth=.8, rough=.95, size=(1.1, 2.2))
    mat('paper', '#cdbd9d', .85, tex=page(), size=(.2, .26))
    mat('black', '#17151a', .4, metal=.4)
    p, h = wood('#6a4b3a', '#a57d63', seed=28, rings=4)
    mat('ladder', tex=p, rough=.45, size=(.9, .3))
    mat('ivory', '#cfc3a8', .6)
    mat('ink', '#1d1a1c', .5)
    mat('globe', tex=globe_map(), rough=.4, size=1, coat=.4)
    mat('street', '#15141d', .3)
    for n, k in (('top', .75), ('table', .7), ('chair', .7), ('panel', .7)):   # varnish gives back more than bare wood
        MATS[n].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = k
    for m in MATS.values():                                                    # old varnish: no sharp mirror on top
        m.node_tree.nodes['Principled BSDF'].inputs['Coat Roughness'].default_value = .12 if m.name == 'shade' else .35


def grain(dark, light, w=1024, h=512, seed=0, soft=1):
    """Walnut: fine straight pores over slow, faint waves of light and dark; soft: how strong they are. Returns (picture, height)."""
    wave = noise(w, h, 9, seed, 3, (5, 1))
    fine = noise(w, h, 150, seed + 1, 2, (26, 1))
    pore = np.clip((noise(w, h, 210, seed + 2, 1, (18, 1)) - .66) * 5, 0, 1)
    t = np.clip(.5 + (wave - .5) * .8 + (fine - .5) * .75 * soft, 0, 1)
    return mix(dark, light, t) * (1 - .38 * soft * pore)[..., None], .5 + (fine - .5) * .5 - pore * .4


def boards():
    """Polished floor boards, every one cut from its own piece of walnut, with hair-thin joints."""
    w, h, n = 1024, 1024, 8
    r, k = np.random.default_rng(3), h // n
    pic, ht = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    for i in range(n):
        p, q = grain('#48352c', '#785b4d', w, k, 40 + i * 5)
        cut, tone = int(r.integers(w)), np.ones(w, np.float32)
        a, b = r.uniform(.78, 1.14, 2)
        tone[:] = a
        tone[(np.arange(w) - cut) % w < w * .53] = b
        line = np.ones((k, w), np.float32)
        line[:2] = line[-1:] = 0
        for c in (cut, (cut + int(w * .53)) % w):
            line[:, max(0, c - 1):c + 1] = 0
        pic[i * k:(i + 1) * k] = p * tone[None, :, None] * (.3 + .7 * line[..., None])
        ht[i * k:(i + 1) * k] = q * .16 + line * .8
    return pic, ht


def polish(dark, mid, light, seed):
    """Turned brass, round once along the picture: the bands of dark and light that a polished stem catches from a lamp."""
    w, h = 512, 64
    a = np.arange(w) / w * math.tau
    r = random.Random(seed)
    t, hi = np.zeros(w), np.zeros(w)
    for c, wide in ((.5, .34), (1.75, .2), (2.7, .42), (3.95, .22), (4.75, .36), (5.8, .2)):
        d = np.abs((a - c + math.pi) % math.tau - math.pi)
        t += np.exp(-(d / wide) ** 2) * r.uniform(.6, .95)
        hi += np.exp(-(d / wide * 3.2) ** 2) * r.uniform(.55, 1)
    p = mix(dark, mid, np.clip(t, 0, 1))
    p = p * (1 - np.clip(hi, 0, 1))[:, None] + np.array(linear_free(light)) * np.clip(hi, 0, 1)[:, None]
    return np.repeat(np.float32(p)[None], h, 0)


def glimmer():
    """A soft round glow, nothing at its edge."""
    y, x = np.mgrid[-1:1:128j, -1:1:128j]
    a = np.empty((128, 128, 4), np.float32)
    a[..., :3] = linear_free('#ffb486')
    a[..., 3] = np.clip(1 - np.hypot(x, y), 0, 1) ** 2.2 * .5
    return a


def round_about(ob):
    """Lay a picture once round a turned thing."""
    lay(ob, lambda p, n: (math.atan2(n.y, n.x) / math.tau % 1, p.z / .33))
    uv = ob.data.uv_layers['UVMap'].data
    for f in ob.data.polygons:                                                # each corner by its own place, the seam closed
        us = []
        for i in f.loop_indices:
            c = ob.data.vertices[ob.data.loops[i].vertex_index].co
            us.append(math.atan2(c.y, c.x) / math.tau % 1 if math.hypot(c.x, c.y) > 1e-4 else None)
        k = [u for u in us if u is not None]
        far = max(k) - min(k) > .5
        k = [u + (far and u < .5) for u in k]
        for i, u in zip(f.loop_indices, us):
            uv[i].uv.x = sum(k) / len(k) if u is None else u + (far and u < .5)
    return ob


def drops():
    """Rain on the tall panes: small bright drops, and thin runs that hang from one drop to the next."""
    from PIL import Image, ImageDraw, ImageFilter
    w = h = 1024
    q = random.Random(3)
    fine, runs = Image.new('L', (w, h)), Image.new('L', (w, h))
    d, e = ImageDraw.Draw(fine), ImageDraw.Draw(runs)

    def bead(x, y, s, v):
        for o in (-h, 0, h):
            d.ellipse([x - s, y + o - s * 1.35, x + s, y + o + s * 1.35], fill=v)
    for _ in range(44):                                                       # a run: a broken thread, beads left hanging in it, a drop at its end
        x, y, n, v = q.uniform(0, w), q.uniform(0, h), q.uniform(90, 620), q.randint(60, 120)
        a, k, much = q.uniform(0, 6), 0, q.uniform(.15, .5)
        while k < n:
            p = [x + math.sin((k + t) * .017 + a) * 2.6 for t in (0, 8)]
            if q.random() < .3 + .5 * k / n:
                for o in (-h, 0):
                    e.line([p[0], y + k + o, p[1], y + k + 8 + o], fill=int(v * q.uniform(.6, 1.2)), width=1)
            if q.random() < much:
                bead(p[0] + q.uniform(-1.2, 1.2), (y + k + q.uniform(0, 8)) % h, q.choice([.8, .9, 1, 1.2]), q.randint(150, 255))
            k += 8
        bead(p[1], (y + n) % h, 1.5, 255)
    for _ in range(1350):
        bead(q.uniform(0, w), q.uniform(0, h), q.choice([.65, .7, .8, .8, .9, 1.1]), q.randint(105, 240))
    a = np.maximum(*(np.asarray(i.filter(ImageFilter.GaussianBlur(.45)), np.float32) for i in (fine, runs))) / 255
    rgb = np.empty((h, w, 4), np.float32)
    rgb[..., :3] = linear_free('#dcdff0')
    rgb[..., 3] = np.clip(a * .95, 0, 1)
    return rgb


def tabletop():
    """Three broad boards glued side by side, fine grain running their whole length."""
    w, h = 1024, 1023
    pic, ht = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    k = h // 3
    for i in range(3):
        p, q = grain('#38261d', '#6f4d3b', w, k, 60 + i * 5, 1.25)
        pic[i * k:(i + 1) * k], ht[i * k:(i + 1) * k] = p * (1, .92, .97)[i], q * .4 + .5
        pic[i * k:i * k + 2] *= .5
        ht[i * k:i * k + 2] = 0
    pic *= (.86 + .28 * noise(w, h, 5, 66, 3, (2, 1)))[..., None]
    u = np.arange(w) / w                                                      # the ends that look to the windows have faded to a cooler brown
    cool = np.clip((u - .2) / .28, 0, 1) * np.clip((.55 - u) / .05, 0, 1)
    pic *= 1 + cool[None, :, None] * np.float32([-.2, -.1, .1])
    return np.clip(pic, 0, 1), ht


COLS, ROWS = 32, 4


def spines():
    """128 book spines side by side in one picture: cloth and leather, raised bands, gilt titles, shelf marks at the foot.
    The last six places are plain paper for the tops of the pages."""
    from PIL import Image, ImageDraw, ImageFilter
    s, cw, ch = 1024, 1024 // COLS, 1024 // ROWS
    im = Image.new('RGB', (s, s))
    d = ImageDraw.Draw(im)
    tags = Image.new('L', (s, s))
    tag = ImageDraw.Draw(tags)
    r = random.Random(21)
    tones = ['#8e4a30', '#9a4430', '#7d3a2c', '#3c5070', '#34486a', '#4a5f7c', '#3f5a48', '#6d5242', '#86603f', '#94583f', '#5e4a42', '#a06a48', '#7a6a55', '#91836e', '#ab9a80', '#4c5f48', '#5b7053', '#3c5a68', '#41668a', '#3a4c7c', '#506a90', '#64707c',
             '#808a92', '#a0957f', '#8c4034', '#9c4c3a', '#74353a', '#b07a4c', '#b89a72', '#665270', '#4a4650', '#3f6c60', '#b3a68e', '#6f8296', '#3f5470']
    mul = lambda c, k: tuple(int(max(0, min(255, (v * .88 + sum(linear_free(c)) * .04) * 255 * k))) for v in linear_free(c))
    for i in range(COLS * ROWS):
        x, y = i % COLS * cw, i // COLS * ch
        if i >= COLS * ROWS - 6:
            d.rectangle([x, y, x + cw, y + ch], fill='#a3937a')
            for k in range(cw):
                d.line([x + k, y, x + k, y + ch], fill=mul('#a3937a', r.uniform(.72, 1.1)))
            continue
        c = r.choice(tones)
        d.rectangle([x, y, x + cw, y + ch], fill=mul(c, 1))
        gilt = r.choice(['#c9a865', '#bfa87a', '#d8c9a0', '#a98d58'])
        kind = r.random()
        if kind < .42:                                                   # leather with raised bands
            n = r.choice([4, 5, 5])
            for k in range(n):
                by = y + ch * (.1 + .8 * (k + .5) / n)
                d.rectangle([x, by - 3, x + cw, by - 1], fill=mul(c, 1.5))
                d.rectangle([x, by, x + cw, by + 2], fill=mul(c, .55))
                if r.random() < .5:
                    d.line([x + 3, by - 5, x + cw - 3, by - 5], fill=mul(gilt, .8))
            lab = r.choice(['#6d2420', '#1e2a24', '#1d1b22', '#7a5a2a'])
            ly = y + ch * (.1 + .8 / n * .5) + 6
            d.rectangle([x + 1, ly, x + cw - 1, ly + ch * .8 / n - 12], fill=mul(lab, 1))
            for k in range(3):
                e = r.uniform(3, 9)
                d.rectangle([x + e, ly + 6 + k * 8, x + cw - e, ly + 9 + k * 8], fill=mul(gilt, .7))
        elif kind < .8:                                                   # cloth, the title running down it
            for by in (r.uniform(.04, .1), r.uniform(.88, .94)):
                for o in (0, 4):
                    d.line([x, y + ch * by + o, x + cw, y + ch * by + o], fill=mul(gilt, .85), width=1 + (o == 0))
            t, ty = y + ch * r.uniform(.16, .26), 0
            wide = r.uniform(5, 9)
            while ty < ch * r.uniform(.3, .5):
                q = r.uniform(4, 11)
                d.rectangle([x + cw / 2 - wide / 2 + r.uniform(0, 2), t + ty, x + cw / 2 + wide / 2 - r.uniform(0, 2), t + ty + q * .55], fill=mul(gilt, r.uniform(.55, .8)))
                ty += q
        else:                                                             # a paper wrapper: a block of another colour
            c2 = r.choice(tones)
            a, b = r.uniform(.1, .3), r.uniform(.4, .62)
            d.rectangle([x, y + ch * a, x + cw, y + ch * b], fill=mul(c2, 1.0))
            for k in range(4):
                e = r.uniform(4, 10)
                d.rectangle([x + e, y + ch * (a + .04) + k * 9, x + cw - e, y + ch * (a + .04) + k * 9 + 4], fill=mul(gilt, .7))
        if r.random() < .82:                                              # the library's shelf mark
            m = r.uniform(.855, .87)
            d.rectangle([x + 2, y + ch * m, x + cw - 2, y + ch * (m + .085)], fill=mul('#c4c0ba', r.uniform(.6, 1)))
            tag.rectangle([x + 2, y + ch * m, x + cw - 2, y + ch * (m + .085)], fill=255)
            for k in range(2):
                d.line([x + 8, y + ch * (m + .035) + k * 8, x + cw - 8, y + ch * (m + .035) + k * 8], fill='#3a3330')
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.9)), np.float32) / 255
    u = (np.arange(s) % cw + .5) / cw
    a = a * (.62 + .48 * np.sin(u * math.pi) ** .7)[None, :, None]         # round shoulders
    a = a * (.68 + .32 * noise(s, s, 50, 22, 3, (1, 3)))[..., None]       # wear
    l = a.mean(2, keepdims=True)                                           # old, dusty and dim: no strong colours, no bright cream
    a = l + (a - l) * 1
    t = np.asarray(tags, np.float32)[..., None] / 255
    a = np.minimum(a, (.32 + .16 * t) + (a - .32 - .16 * t) * .4)
    a = (.17 + (a - .17) * .9) * np.float32([.97, .97, 1])
    return np.clip(a, 0, 1)


def candle():
    """A small cloth shade with its flame showing through: bright in the middle, amber at both rims."""
    y = np.linspace(1, 0, 64)
    return np.repeat(mix('#d9834a', '#ffe0b4', np.exp(-((y - .5) / .3) ** 2))[:, None], 16, 1)


def shade_glow():
    """Green glass lit from inside: light in the middle, dark towards the ends."""
    w, h = 512, 256
    x, y = np.meshgrid(np.linspace(-1, 1, w), np.linspace(1, 0, h))       # y from the rim up
    s = np.exp(-((x - .05) / .36) ** 2 - ((y - .5) / .42) ** 2)
    c = mix('#16331c', '#3b7038', np.clip(1.12 - np.abs(x) ** 2.2, 0, 1) * (.55 + .45 * y)) * (1 - .45 * np.clip((y - .9) / .08, 0, 1))[..., None]
    c = c * (1 - s[..., None] * .62) + np.array(linear_free('#a9d06a')) * s[..., None] * .62
    c = c * (.94 + .12 * noise(w, h, 5, 91, 3))[..., None]
    line = lambda d, k: np.exp(-(d / k) ** 2)                                 # bright lines where the glass turns
    hi = line(np.abs(x) - .875 + .2 * y ** 2, .012) * np.clip(1 - abs(y - .5) * 2.1, 0, 1) ** .5 * np.where(x < 0, .95, .4) + line(y - .88, .012) * np.clip(1 - np.abs(x + .25) ** 2 * 3, 0, 1) * .16
    hi += line(y - .30 - .05 * np.sin(x * 3), .007) * np.clip(1 - np.abs(x + .45) * 4, 0, 1) * .3 + line(x + .62 - .1 * y, .006) * np.clip((y - .35) * 4, 0, 1) * np.clip((.85 - y) * 6, 0, 1) * .3
    c = c * (1 - .55 * np.clip((.035 - y) / .02, 0, 1) - .5 * np.clip((np.abs(x) - .955) / .03, 0, 1))[..., None]        # the glass is thick at its rim
    c = c + hi[..., None] * np.array(linear_free('#d2e2c4')) * .9
    return np.clip(c, 0, 1)


def runner():
    """The worn red carpet from the doors: a plain weave with a small faint star every hand's breadth, and a narrow border."""
    w, h = 512, 1024
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    e = np.minimum(X, w - 1 - X)
    out = mix('#3c2020', '#4a2927', noise(w, h, 200, 43, 1, (1, 2)))
    k = 64                                                                    # stars, every other row shifted by half
    u = np.abs((X + (Y // k % 2) * k // 2) % k - k // 2)
    v = np.abs(Y % k - k // 2)
    star = (np.maximum(u, v) + np.minimum(u, v) * 1.6 < 9) & (e > 64)
    out[star] = linear_free('#5d4035')
    out[e < 46] = linear_free('#2a2227')
    for a, wide in ((8, 2), (48, 2), (54, 1)):
        out[np.abs(e - a) < wide] = linear_free('#6a533e')
    weave = .9 + .1 * ((X // 3 + Y // 3) % 2)
    return np.clip(out * weave[..., None] * (.75 + .4 * noise(w, h, 9, 42, 4))[..., None], 0, 1)


def page():
    """Lines of print too small to read."""
    r = random.Random(5)
    a = np.full((512, 400, 3), linear_free('#cdbd9d'), np.float32)
    for y in range(48, 460, 13):
        x = 40 + (18 if r.random() < .15 else 0)
        end = 360 if r.random() < .85 else r.randint(120, 340)
        while x < end:
            n = r.randint(8, 34)
            a[y:y + 5, x:min(end, x + n)] *= .52
            x += n + 6
    return a * (.9 + .2 * noise(400, 512, 4, 6, 3))[..., None]


def globe_map():
    n = noise(1024, 512, 5, 77, 6)
    a = mix('#3a4648', '#535f5a', noise(1024, 512, 20, 78, 3))
    land = np.clip((n - .53) * 40, 0, 1)
    a = a * (1 - land[..., None]) + mix('#7d6644', '#9a855e', noise(1024, 512, 30, 79, 3)) * land[..., None]
    X, Y = np.meshgrid(np.arange(1024), np.arange(512))
    a[(X % 64 < 1) | (Y % 64 < 1)] *= .75
    return a


# -- the city behind the glass --------------------------------------------------------------------------------------------

FAR = 12.0


def city():
    """One soft picture outside: towers, their windows, neon, all blurred by the rain; folded round the ends of the windows."""
    from PIL import Image, ImageDraw, ImageFilter
    y0, y1, z0, z1 = 15.0, -25.0, -7.5, 12.5                                 # left and right edge as seen from inside
    w, h = 2048, 1024
    at = lambda px, py: ((lambda p: ((p.y - y0) / (y1 - y0) * w, (z1 - p.z) / (z1 - z0) * h))(VIEW.on(px, py, 'x', FAR)))
    r = random.Random(12)
    line = at(1000, 325)[1]
    top = np.linspace(0, 1, h)[:, None]
    a = mix('#383b4e', '#5f617a', np.clip(np.repeat(top, w, 1) / (line / h) * .95, 0, 1) ** 2.2)
    a = a * (.86 + .28 * noise(w, h, 7, 90, 4, (2, 1)))[..., None]
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for tone, n, hi in (('#4b4d66', 40, 175), ('#3a3b52', 44, 120), ('#393a56', 46, 62)):
        for i in range(n):
            x, b = r.uniform(-50, w), r.uniform(26, 80)
            t = line + 30 - r.uniform(.2, 1) * hi
            d.rectangle([x, t, x + b, h], fill=tone)
    for px, py, half, tone in ((1064, 148, 26, '#26283a'), (1165, 185, 22, '#30314a'), (1266, 150, 34, '#262738')):      # towers the painting shows
        x, y = at(px, py)
        k = abs(at(px + 10, py)[0] - x) / 10
        for q, f in ((0, .5), (18, .72), (60, .95), (110, 1.25)):
            d.rectangle([x - half * k * f, y + q * k, x + half * k * f, h], fill=tone)
    d.rectangle([0, line + 60, w, h], fill='#37364f')
    for i in range(420):                                                     # dim windows and wet light down in the streets
        x, y, b = r.uniform(0, w), line + 45 + abs(r.gauss(0, 1)) * 150, r.uniform(2, 5)
        d.rectangle([x, y, x + b, y + r.uniform(4, 14)], fill=r.choice(['#5a4a4a', '#4a4358', '#6b5548', '#5c3f58', '#3f4a60']))
    im = im.filter(ImageFilter.GaussianBlur(3))
    glow = Image.new('RGB', (w, h))
    g = ImageDraw.Draw(glow)
    tones = ['#f0905c', '#e8804c', '#f0b898', '#a9c4e8', '#e87fb0', '#d95f98', '#d8dcf0']
    for i in range(420):
        x, y = r.uniform(0, w), line + abs(r.gauss(0, 1)) * 62 - 34
        s = r.choice([.7, 1, 1, 1.4, 2])
        g.ellipse([x - s, y - s, x + s, y + s], fill=r.choice(tones))
    for i in range(46):                                                      # neon and lit floors in the parts the painter did not see
        x, y = r.uniform(620, w), line - r.uniform(-20, 110)
        ww, hh = r.choice([(4, 26), (5, 40), (12, 5), (16, 6), (6, 14)])
        g.rectangle([x, y, x + ww, y + hh], fill=r.choice(['#c4619c', '#d07bb8', '#a9c4e8', '#d8b88a', '#e8e4d8', '#b85a86']))

    def lamp(px, py, ww, hh, c, round_=False):
        x, y = at(px, py)
        k = abs(at(px + 10, py)[0] - x) / 10
        (g.ellipse if round_ else g.rectangle)([x - ww * k * .43, y - hh * k * .43, x + ww * k * .43, y + hh * k * .43], fill=c)
    lamp(872, 150, 7, 16, '#e0608c')
    for i in range(8):
        lamp(871, 170 + i * 10.5, 5, 4, '#98a6b4')
    lamp(868, 251, 10, 13, '#e89a68')
    lamp(870, 270, 6, 16, '#8fa4b8')
    lamp(870, 285, 7, 7, '#d0628c')
    lamp(867, 299, 8, 13, '#9fc0d4')
    lamp(918, 200, 18, 7, '#d4dce4')
    lamp(923, 212, 7, 7, '#8a9bab')
    for i in range(6):
        lamp(934, 203 + i * 11, 5, 6, '#8f98a4')
    for i in range(5):
        for j in range(4):
            lamp(911 + i * 6, 222 + j * 13, 2, 4, '#66748a')
    for px, py in ((910, 307), (921, 296), (933, 292), (934, 303), (921, 306), (965, 271), (964, 312), (888, 317)):
        lamp(px, py, 5, 5, '#d8925c')
    lamp(922, 319, 32, 9, '#e07868')
    lamp(1037, 241, 11, 26, '#cf6aa2')
    lamp(1053, 268, 19, 10, '#fff3de')
    lamp(1042, 282, 9, 13, '#c0507f', True)
    lamp(1050, 318, 12, 58, '#d1669f')
    lamp(1051, 372, 12, 7, '#d49a86')
    lamp(1092, 299, 13, 13, '#e0567c', True)
    lamp(1089, 259, 12, 9, '#e0c0a8')
    lamp(1008, 297, 10, 9, '#e89258')
    lamp(1020, 296, 9, 9, '#e89258')
    lamp(997, 287, 5, 56, '#a18f86')
    lamp(996, 333, 8, 8, '#c4567f', True)
    lamp(1000, 366, 7, 10, '#b0567a')
    lamp(1067, 305, 6, 16, '#7f9dc4')
    lamp(1113, 280, 8, 14, '#c89878')
    lamp(1206, 143, 6, 8, '#d0506c', True)
    lamp(1207, 300, 17, 13, '#c4def0')
    for px, py in ((1157, 286), (1177, 282), (1176, 300), (1191, 360)):
        lamp(px, py, 7, 9, '#dcb494')
    lamp(1190, 319, 24, 6, '#c0607a')
    lamp(1160, 320, 6, 8, '#b84a6c')
    lamp(1193, 228, 4, 12, '#a87a98')
    for py in (208, 260, 280):
        lamp(1274, py, 6, 14, '#9fb8e0')
    big = np.asarray(glow.filter(ImageFilter.GaussianBlur(13)), np.float32) / 255
    small = np.asarray(glow.filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255
    sign = Image.new('RGB', (w, h))                                           # the tall violet sign, sharper than the rest
    s = ImageDraw.Draw(sign)
    for ya, yb, n in ((178, 210, 2), (229, 284, 4)):
        (xa, a0), (xb, b0) = at(1201, ya), at(1217, yb)
        s.rectangle([xa, a0, xb, b0], fill='#b266ab')
        for i in range(n):
            y = a0 + (b0 - a0) * (i + .5) / n
            u, v = (xb - xa) * .32, (b0 - a0) / n * .34
            cx = (xa + xb) / 2
            for q in (((-u, v), (0, -v)), ((0, -v), (u, v)), ((-u, 0), (u, 0)), ((-u, -v), (u, -v)), ((-u, v), (u, v)), ((u, -v), (u, v)))[i % 2:4 + i % 3]:
                s.line([cx + q[0][0], y + q[0][1], cx + q[1][0], y + q[1][1]], fill='#f0d2ee', width=2)
    halo = np.asarray(sign.filter(ImageFilter.GaussianBlur(22)), np.float32) / 255
    sharp = np.asarray(sign.filter(ImageFilter.GaussianBlur(.9)), np.float32) / 255
    a = np.asarray(im, np.float32) / 255 + big * .42 + small * 1.2 + halo * .4
    a = np.where(sharp.max(2, keepdims=True) > .15, np.maximum(a, sharp), a)
    m = mat('city', tex=np.clip(a, 0, 1), rough=1, glow=.62)
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0, 0, 0, 1)
    for l in list(m.node_tree.links):
        if l.to_socket.name == 'Base Color':
            m.node_tree.links.remove(l)
    uv = lambda p, n: ((p.y - y0 - (0 if abs(n.x) > .5 else (FAR - p.x) * (1 if p.y > 0 else -1))) / (y1 - y0), (p.z - z0) / (z1 - z0))
    near = .15
    put('city', [(FAR, y0, z0), (FAR, y1, z0), (FAR, y1, z1), (FAR, y0, z1), (near, y0, z0), (near, y0, z1), (near, y1, z0), (near, y1, z1)],
        [(0, 1, 2, 3), (4, 0, 3, 5), (1, 6, 7, 2)], m, uv=uv)
    put('street', [(near, y1, z0), (FAR, y1, z0), (FAR, y0, z0), (near, y0, z0)], [(0, 1, 2, 3)], mat('street'))
    mat('night', '#1c1d2b', 1, glow=.6)
    put('night', [(near, y1, z1), (near, y0, z1), (FAR, y0, z1), (FAR, y1, z1)], [(0, 1, 2, 3)], mat('night'))


# -- books -------------------------------------------------------------------------------------------------------------------

class Books:
    """All the books of one wall as a single mesh; every book is a box with a rounded spine that looks to -y."""

    def __init__(self, seed):
        self.r, self.v, self.f, self.t, self.full = random.Random(seed), [], [], [], False

    def cell(self, i):
        return i % COLS / COLS, 1 - (i // COLS + 1) / ROWS

    def one(self, x, y, z, w, h, d, lean=0, flat=False, which=None):
        """A book with its spine at y, standing on z from x to x + w; lean: its top moves by this much along x."""
        r = self.r
        cx, cy = self.cell(which if which is not None else r.randrange(COLS * ROWS - 6))
        px, py = self.cell(COLS * ROWS - 1 - r.randrange(5))
        U, V_ = 1 / COLS, 1 / ROWS
        s = [(0, .009), (.22, .0015), (.78, .0015), (1, .009)]
        k = len(self.v)
        for top in (0, 1):
            for a, b in s:
                self.v.append(self.at(x, z, a * w, top * h, y + b, lean, flat))
            for a in (1, 0):
                self.v.append(self.at(x, z, a * w, top * h, y + d, lean, flat))
        us = (.02, .24, .76, .98)
        for i in range(3):
            self.f.append((k + i, k + i + 1, k + 7 + i, k + 6 + i))
            self.t.append([(cx + U * us[i], cy + V_ * .01), (cx + U * us[i + 1], cy + V_ * .01), (cx + U * us[i + 1], cy + V_ * .99), (cx + U * us[i], cy + V_ * .99)])
        for q in ((3, 4, 10, 9), (5, 0, 6, 11)):
            self.f.append(tuple(k + c for c in q))
            self.t.append([(cx + U * a, cy + V_ * b) for a, b in ((.1, .955), (.3, .955), (.3, .985), (.1, .985))])
        self.f.append(tuple(k + c for c in (6, 7, 8, 9, 10, 11)))
        self.t.append([(px + U * a, py + V_ * b) for a, b in ((.1, .1), (.3, .02), (.7, .02), (.9, .1), (.9, .9), (.1, .9))])
        if flat:                                                           # seen from all sides: close the foot and the fore-edge
            self.f.append(tuple(k + c for c in (5, 4, 3, 2, 1, 0)))
            self.t.append([(px + U * a, py + V_ * b) for a, b in ((.1, .9), (.9, .9), (.9, .1), (.7, .02), (.3, .02), (.1, .1))])
            self.f.append(tuple(k + c for c in (4, 5, 11, 10)))
            self.t.append([(px + U * a, py + V_ * b) for a, b in ((.1, .1), (.9, .1), (.9, .9), (.1, .9))])
            for i in range(len(self.f) - 8, len(self.f)):                  # on its side a book is mirrored: turn its faces out again
                self.f[i], self.t[i] = self.f[i][::-1], self.t[i][::-1]

    def at(self, x, z, a, b, y, lean, flat):
        if flat:                                                           # lying on its side
            return (x + b, y, z + a)
        if lean:
            c, s = math.cos(lean), math.sin(lean)
            return (x + a * c + b * s, y, z - a * s + b * c)
        return (x + a, y, z + b)

    def row(self, x0, x1, z, clear, depth=.30, front=.035):
        """Fill a shelf from x0 to x1 with runs of alike books, a gap or a leaning one here and there."""
        r = self.r
        x = x0 + r.uniform(.002, .012)
        while x < x1 - .02:
            run, tall, which = r.randint(1, 4), r.uniform(.72, .9), None
            if r.random() < .03:                                           # a set, all the same binding
                run, which = r.randint(2, 4), r.randrange(COLS * ROWS - 6)
            wide = r.choice([.028, .032, .036, .04, .046, .052])
            for _ in range(run):
                w = wide * (r.uniform(.72, 1.3) if which is None else 1)
                h = clear * tall * (r.uniform(.86, 1.1) if which is None else 1)
                h = min(h, clear * .96)
                if x + w > x1 - .003:
                    if x1 - .003 - x < .012:
                        x = x1
                        break
                    w = x1 - .003 - x                                       # the last one takes what is left
                self.one(x, front + r.uniform(0, .014) * (which is None), z, w, h, min(depth, h * .72), which=which)
                x += w + r.uniform(.0004, .0015)
            q = r.random()
            if self.full and q > .012:                                      # a full wall has no gaps
                continue
            if q < .045 and x < x1 - .16:                                   # one leaning back on its neighbours
                h, w, a = clear * r.uniform(.68, .85), r.uniform(.022, .036), r.uniform(.10, .22)
                self.one(x + h * math.sin(a) + .001, front, z, w, h, .2, -a)
                x += h * math.sin(a) + w * math.cos(a) + .004
            elif .045 < q < .058 and x < x1 - .34:                                 # a few lying down
                zz, n = z, r.randint(2, 4)
                ln = clear * .8
                for _ in range(n):
                    w = r.uniform(.026, .045)
                    self.one(x + .004 + r.uniform(0, .015), front + r.uniform(0, .02), zz, w, ln * r.uniform(.85, 1), .2, flat=True)
                    zz += w
                x += ln + .03
            elif .045 < q < .08:
                x += r.uniform(.01, .03)

    def mesh(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        me.materials.append(mat('books'))
        layer = me.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv', np.array([c for f in self.t for q in f for c in q], np.float32))
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def settle(ob):
    """Put an object's own origin on the world's, its shape staying where it is."""
    bpy.context.view_layer.update()
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = Matrix()
    return ob


# -- the panelled walls ------------------------------------------------------------------------------------------------------

def prism(name, m, profile, x0, x1):
    """A moulding: a profile of (y, z) drawn along x."""
    n = len(profile)
    v = [(x, y, z) for x in (x0, x1) for y, z in profile]
    f = [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)] + [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))]
    return put(name, v, f, m)


def framed(x0, x1, z0, z1, y, w=.055, deep=.014, m='panel', bead=True):
    """A raised frame round a sunk panel, on the plane y (looking to -y), with a small lit bead inside it."""
    p = mat(m)
    out = [box('p', p, (x0, y - deep, z0), (x0 + w, y, z1), .003, 1, along='z'), box('p', p, (x1 - w, y - deep, z0), (x1, y, z1), .003, 1, along='z'),
           box('p', p, (x0 + w, y - deep, z0), (x1 - w, y, z0 + w), .003, 1), box('p', p, (x0 + w, y - deep, z1 - w), (x1 - w, y, z1), .003, 1)]
    if bead:
        a0, a1, b0, b1, q = x0 + w, x1 - w, z0 + w, z1 - w, .012
        e = mat('panel-edge')
        for s, t in (((a0, b0), (a0 + q, b1)), ((a1 - q, b0), (a1, b1)), ((a0, b0), (a1, b0 + q)), ((a0, b1 - q), (a1, b1))):
            out.append(put('p', *slope(s[0], t[0], s[1], t[1], y, deep * .6), e))
    return out


def slope(x0, x1, z0, z1, y, d):
    """A thin wedge: the bead round a panel."""
    v = [(x0, y - d, z0), (x1, y - d, z0), (x1, y - d, z1), (x0, y - d, z1), (x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    return v, [(0, 1, 2, 3), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]


def bookwall(name, bays, seed, at=(0, 0, 0), turn=0, top=True):
    """bays: ('shelf' | 'panel' | 'post', from, to) in metres along the wall. The front is y = 0 and the wall goes to +y."""
    p, e = mat('panel'), mat('panel-edge')
    x0, x1 = bays[0][1], bays[-1][2]
    ps, bk = [], Books(seed)
    bk.full = name == 'shelves-north'
    ps.append(put(name, [(x0, DEEP, 0), (x1, DEEP, 0), (x1, DEEP, OPEN + .05), (x0, DEEP, OPEN + .05)], [(0, 1, 2, 3)], mat('case-back')))
    ps.append(box(name, p, (x0, -.03, 0), (x1, DEEP, SHELF[0] - .04)))                                                   # cupboards below
    ps.append(box(name, p, (x0, -.05, 0), (x1, -.02, .11), .006, 1))
    ps.append(box(name, p, (x0, -.06, SHELF[0] - .04), (x1, DEEP, SHELF[0]), .008, 2))
    ps.append(box(name, p, (x0, -.012, OPEN), (x1, DEEP, OPEN + .05), .003, 1))
    for kind, a, b in bays:
        if kind == 'post':
            ps.append(box(name, p, (a, -.014, SHELF[0]), (b, DEEP, OPEN), .006, 2, along='z'))
            ps += framed(a + .01, b - .01, .13, SHELF[0] - .06, -.03, min(.05, (b - a) * .3), bead=False)
        elif kind == 'shelf':
            n = max(1, round((b - a) / .55))
            for i in range(n):
                q = (b - a) / n
                ps += framed(a + q * i + .012, a + q * (i + 1) - .012, .13, SHELF[0] - .06, -.03, .06, bead=False)
            for s in (a, b):                                                 # cheeks of the case
                ps.append(box(name, p, (s - .02, -.008, SHELF[0]), (s + .02, DEEP, OPEN), .004, 1, along='z'))
            for i, z in enumerate(SHELF):
                if i:
                    ps.append(box(name, p, (a + .02, .016, z - .033), (b - .02, DEEP, z)))
                    ps.append(box(name, mat('lip'), (a + .02, .004, z - .03), (b - .02, .018, z + .001), .005, 2))
                bk.row(a + .022, b - .022, z, (SHELF[i + 1] - .034 if i < 4 else OPEN) - z)
        else:
            w = .055
            ps.append(put(name, [(a, .022, SHELF[0]), (b, .022, SHELF[0]), (b, .022, OPEN), (a, .022, OPEN)], [(0, 1, 2, 3)], p))
            lay(ps[-1], along='z')
            for s in (a, b - w):
                ps.append(box(name, p, (s, -.018, SHELF[0]), (s + w, .05, OPEN), .006, 2, along='z'))
            ps += framed(a + w, b - w, 2.355, OPEN - .02, .022, .035, .012, bead=False)
            ps.append(box(name, p, (a + w, -.012, 2.245), (b - w, .03, 2.355), .004, 1))
            ps.append(box(name, e, (a + w, -.03, 2.232), (b - w, .02, 2.252), .006, 2))
            ps += framed(a + w, b - w, SHELF[0] + .0, 2.235, .022, .05, .02)
            ps += framed(a + .02, b - .02, .13, SHELF[0] - .06, -.03, .06)
    if top:
        ps.append(prism(name, e, [(0, OPEN + .045), (-.03, OPEN + .05), (-.048, OPEN + .07), (-.05, OPEN + .085), (0, OPEN + .09)], x0, x1))          # ledge over the books
        ps.append(put(name, [(x0, .02, OPEN + .05), (x1, .02, OPEN + .05), (x1, .02, 2.9), (x0, .02, 2.9)], [(0, 1, 2, 3)], p))
        n = round((x1 - x0) / .62)
        for i in range(n):
            q = (x1 - x0) / n
            ps += framed(x0 + q * i, x0 + q * (i + 1), OPEN + .09, 2.86, .02, .04, .016, bead=False)
        ps.append(prism(name, p, [(.02, 2.84), (-.02, 2.85), (-.035, 2.88), (-.09, 2.93), (-.12, 2.94), (-.12, 2.975), (.02, 2.975)], x0, x1))
        ps.append(prism(name, e, [(-.118, 2.945), (-.124, 2.95), (-.124, 2.965), (-.118, 2.97)], x0, x1))
        ps.append(put(name, [(x0, .02, 2.97), (x1, .02, 2.97), (x1, .02, TOP), (x0, .02, TOP)], [(0, 1, 2, 3)], p))
        n = max(1, round((x1 - x0) / 1.24))
        for i in range(n):
            q = (x1 - x0) / n
            ps += framed(x0 + q * i, x0 + q * (i + 1), 2.97, TOP - .1, .02, .075, .018)
    c = join(name, ps)
    b = bk.mesh(name + '-books')
    for o in (c, b):
        o.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    mark(b, use='read', part=name)
    return c, b


NORTH = [('post', -14, -13.75), ('shelf', -13.75, -12.95), ('post', -12.95, -12.87), ('shelf', -12.87, -12.07), ('panel', -12.07, -11.63), ('shelf', -11.63, -10.83), ('panel', -10.83, -10.39),
         ('shelf', -10.39, -9.59), ('post', -9.59, -9.51), ('shelf', -9.51, -8.71), ('panel', -8.71, -8.27), ('shelf', -8.27, -7.47), ('panel', -7.47, -7.03), ('shelf', -7.03, -6.23),
         ('post', -6.23, -6.15), ('shelf', -6.15, -5.35), ('panel', -5.35, -4.91), ('shelf', -4.91, -3.70), ('post', -3.70, -3.624), ('shelf', -3.624, -2.996), ('panel', -2.996, -2.55),
         ('shelf', -2.55, -1.74), ('panel', -1.74, -1.14), ('shelf', -1.14, -.23), ('post', -.23, 0)]
LIGHTS_N = [-11.85, -10.61, -8.49, -7.25, -5.13]


def shelves():
    bookwall('shelves-north', NORTH, 31)
    # west wall, looking east: along it x runs from south to north
    w = [('post', -11, -10.7), ('shelf', -10.7, -9.85), ('post', -9.85, -9.77), ('shelf', -9.77, -8.92), ('panel', -8.92, -8.42), ('shelf', -8.42, -7.57), ('post', -7.57, -7.49), ('shelf', -7.49, -6.64),
         ('panel', -6.64, -6.14), ('shelf', -6.14, -5.29), ('post', -5.29, -5.21), ('shelf', -5.21, -4.36), ('panel', -4.36, -3.86), ('shelf', -3.86, -3.01), ('post', -3.01, -2.93), ('shelf', -2.93, -2.08),
         ('panel', -2.08, -1.58), ('shelf', -1.58, -.73), ('post', -.73, 0)]
    bookwall('shelves-west', w, 32, at=(WEST, 0, 0), turn=90)
    # south wall, looking north, on both sides of the doors: along it x runs from east to west
    a, b = -DOOR[1] - .2, -DOOR[0] + .2
    e = [('post', 0, .3), ('shelf', .3, 1.2), ('post', 1.2, 1.28), ('shelf', 1.28, 2.18), ('panel', 2.18, 2.7), ('shelf', 2.7, 3.55), ('post', 3.55, 3.63), ('shelf', 3.63, 4.48), ('panel', 4.48, 5.0), ('post', 5.0, a)]
    bookwall('shelves-south-east', e, 33, at=(0, SOUTH, 0), turn=180)
    q = [('post', b, 8.2), ('panel', 8.2, 8.7), ('shelf', 8.7, 9.6), ('post', 9.6, 9.68), ('shelf', 9.68, 10.58), ('panel', 10.58, 11.1), ('shelf', 11.1, 12.0), ('post', 12.0, 12.08), ('shelf', 12.08, 12.98), ('panel', 12.98, 13.5), ('post', 13.5, 14)]
    bookwall('shelves-south-west', q, 34, at=(0, SOUTH, 0), turn=180)


# -- the room ----------------------------------------------------------------------------------------------------------------

SILL, HEAD, BAR = .92, 3.32, (2.40, 2.45)
WINDOWS = [[(-.525, -1.38), (-1.505, -2.285), (-2.41, -3.19), (-3.315, -4.095), (-4.22, -5.0)], [(-6.2 - .905 * i, -6.2 - .905 * i - .78) for i in range(5)]]
WINDOWS = [[(a + .027 * (i > 0), b - .027 * (i < 4)) for i, (a, b) in enumerate(w)] for w in WINDOWS]   # slim bars between the panes


def room():
    m = mat
    box('floor', m('floor'), (WEST - .5, SOUTH - .5, -.05), (.3, .5, 0), along='x')
    ps = [box('c', m('ceiling'), (WEST - .4, SOUTH - .4, TOP), (.3, .4, TOP + .05))]
    for i in range(1, 6):                                                    # beams over the room
        x = WEST + i * 14 / 6
        ps.append(box('c', m('panel'), (x - .11, SOUTH, TOP - .24), (x + .11, 0, TOP), .012, 1, along='y'))
    for y in (-3.6, -7.4):
        ps.append(box('c', m('panel'), (WEST, y - .09, TOP - .18), (0, y + .09, TOP), .01, 1, along='x'))
    for a, b in (((WEST, -.10, TOP - .12), (0, .0, TOP)), ((WEST, SOUTH, TOP - .12), (0, SOUTH + .10, TOP)), ((WEST, SOUTH, TOP - .12), (WEST + .1, 0, TOP)), ((-.1, SOUTH, TOP - .12), (0, 0, TOP))):
        ps.append(box('c', m('panel'), a, b, .02, 1, along='x' if b[0] - a[0] > 1 else 'y'))
    join('ceiling', ps)
    # behind the bookcases, so that no light gets in
    ps = [box('w', m('case-back'), (WEST - .55, DEEP + .001, 0), (.3, DEEP + .1, TOP)), box('w', m('case-back'), (WEST - DEEP - .1, SOUTH - .5, 0), (WEST - DEEP - .001, .5, TOP))]
    s = SOUTH - DEEP
    for x0, x1, z0 in ((WEST - .5, DOOR[0] - .2, 0), (DOOR[1] + .2, .3, 0), (DOOR[0] - .2, DOOR[1] + .2, DOOR[2] + .3)):
        ps.append(box('w', m('case-back'), (x0, s - .1, z0), (x1, s - .001, TOP)))
    join('shell', ps)
    windows()
    doors()


def windows():
    m = mat
    st, fr = m('stone'), m('frame')
    ps, gl = [], []
    x = .15                                                                    # how thick the outer wall is
    cuts = [0]
    for w in WINDOWS:
        cuts += [w[0][0] + .125, w[-1][1] - .125]
    cuts.append(SOUTH)
    for i in range(0, len(cuts), 2):                                          # piers
        ps.append(box('ew', st, (0, cuts[i + 1], 0), (x, cuts[i], TOP)))
    for w in WINDOWS:
        n, s = w[0][0] + .125, w[-1][1] - .125
        ps.append(box('ew', st, (0, s, 0), (x, n, SILL - .06)))
        ps.append(box('ew', st, (0, s, HEAD + .06), (x, n, TOP)))
        fs = [box('f', fr, (.0, s, SILL - .06), (.10, n, SILL), .006, 1, along='y'), box('f', fr, (.0, s, HEAD), (.10, n, HEAD + .06), .006, 1, along='y'),
              box('f', fr, (.004, s, BAR[0]), (.095, n, BAR[1]), .008, 1, along='y'),
              box('f', mat('sill'), (-.13, s - .12, SILL - .098), (.02, n + .14, SILL - .058), .008, 2, along='y'),             # the sill
              box('f', m('panel'), (-.07, s - .08, SILL - .15), (.0, n + .10, SILL - .098), .012, 2, along='y')]
        edges = [n] + [q for p in w for q in p] + [s]
        for i in range(0, len(edges), 2):
            wide = .0 if 0 < i < len(edges) - 2 else -.02
            fs.append(box('f', fr, (wide, edges[i + 1], SILL - .02), (.10, edges[i], HEAD + .02), .008, 1, along='z'))
        for y0, y1 in w:                                                      # slim inner frames that catch the light
            for z0, z1 in ((SILL, BAR[0]), (BAR[1], HEAD)):
                q = .009
                for a, b in (((y0 - q, z0), (y0, z1)), ((y1, z0), (y1 + q, z1)), ((y1, z0), (y0, z0 + q)), ((y1, z1 - q), (y0, z1))):
                    fs.append(box('f', m('sash'), (.014, a[0], a[1]), (.034, b[0], b[1])))
        ps += fs
        for y0, y1 in w:
            for z0, z1 in ((SILL, BAR[0]), (BAR[1], HEAD)):
                gl.append(put('g', [(.024, y0, z0), (.024, y1, z0), (.024, y1, z1), (.024, y0, z1)], [(0, 1, 2, 3)], m('rain'), uv=lambda p, n, k=y0 * 3.7: (-p.y + k, p.z)))
    # dark panelling below the windows and round the piers
    n = 16
    q = SOUTH / n
    ps.append(box('ew', fr, (-.02, SOUTH, 0), (0, 0, SILL - .15), along='y'))
    ps.append(box('ew', fr, (-.045, SOUTH, 0), (-.015, 0, .11), .006, 1, along='y'))
    ps.append(box('ew', fr, (-.04, SOUTH, SILL - .16), (0, 0, SILL - .13), .008, 2, along='y'))
    pn = []
    for i in range(n):
        pn += framed(-q * i + .02, -q * (i + 1) - .02, .14, SILL - .19, 0, .06, .016, m='frame', bead=False)
    pn = join('pn', pn)
    pn.matrix_world = Matrix.Translation((-.02, SOUTH, 0)) @ Matrix.Rotation(math.radians(-90), 4, 'Z') @ Matrix.Translation((SOUTH, 0, 0))
    ps.append(pn)
    join('window-wall', ps)
    join('window-glass', gl)


def doors():
    m = mat
    a, b, h = DOOR
    y = SOUTH
    p = m('panel')
    ps = []
    for x0, x1 in ((a - .2, a), (b, b + .2)):
        ps.append(box('d', p, (x0, y - DEEP, 0), (x1, y + .06, h), .008, 1, along='z'))
        ps.append(box('d', p, (x0 - .02, y - .02, 0), (x1 + .02, y + .08, .2), .008, 1, along='x'))
    ps.append(box('d', p, (a - .2, y - DEEP, h), (b + .2, y + .06, h + .16), .008, 1, along='x'))
    for z0, z1, out in ((.15, .175, .075), (.175, .205, .10), (.205, .235, .135)):                    # a stepped cornice, closed at its ends
        ps.append(box('d', p, (a - .21 - out * .3, y - .1, h + z0), (b + .21 + out * .3, y + out, h + z1), .005, 2, along='x'))
    ps.append(box('d', p, (a - .2, y - DEEP, h + .2), (b + .2, y - .02, TOP), along='x'))
    o = framed(-b, -a, h + .32, 2.95, 0, .07, .02)
    move(o, (0, y - .02, 0), (0, 0, 180))
    ps += o
    ps.append(put('d', [(a, y - DEEP - .6, 0), (b, y - DEEP - .6, 0), (b, y - DEEP - .6, h), (a, y - DEEP - .6, h), (a, y - .06, 0), (b, y - .06, 0), (b, y - .06, h), (a, y - .06, h)],
                  [(3, 2, 1, 0), (0, 4, 7, 3), (5, 1, 2, 6), (2, 3, 7, 6), (0, 1, 5, 4)], m('stone')))
    # a round clock over the doors
    c = ((a + b) / 2, y + .0, 2.82)
    ps.append(lathe('d', m('brass-dark'), [(0, 0), (.2, 0), (.215, .02), (.205, .05), (.18, .05), (.178, .035), (0, .035)], 40, c, (-90, 0, 0)))
    ps.append(lathe('d', m('ivory'), [(0, .038), (.178, .038)], 40, c, (-90, 0, 0)))
    for i in range(12):
        t = math.tau * i / 12
        ps.append(box('d', m('ink'), (-.004 - .002 * (i % 3 == 0), 0, .135), (.004 + .002 * (i % 3 == 0), .003, .165), at=(c[0], c[1] + .039, c[2]), turn=(0, math.degrees(t), 0)))
    for t, ln, w in ((-62, .10, .006), (150, .15, .004)):
        ps.append(box('d', m('ink'), (-w, 0, -.02), (w, .003, ln), at=(c[0], c[1] + .043, c[2]), turn=(0, t, 0)))
    join('doorway', ps)
    wide = (b - a) / 2
    for k, s in ((0, 1), (1, -1)):
        d = [box('l', m('table'), (0, -.024, .006), (wide - .002, .024, h - .004), .003, 1, along='z')]
        for z0, z1 in ((.12, .82), (.95, 1.55), (1.62, h - .1)):
            for f in (0, 1):
                o = framed(.09, wide - .09, z0, z1, 0, .05, .014)
                move(o, (0, -.024, 0)) if not f else move(o, (wide, .024, 0), (0, 0, 180))
                d += o
        for f in (-1, 1):                                                     # brass plate and long handle
            d.append(box('l', m('brass'), (wide - .078, f * .024, .92), (wide - .022, f * .028, 1.3), .002, 1))
            d.append(tube('l', m('brass'), [(wide - .05, f * .024, .97), (wide - .05, f * .075, .99), (wide - .05, f * .08, 1.11), (wide - .05, f * .075, 1.23), (wide - .05, f * .024, 1.25)], .011, 8))
            d.append(box('l', m('brass'), (.05, f * .024, .02), (wide - .04, f * .027, .2)))
        o = join(f'door-library-{"ab"[k]}', d)
        if s < 0:                                                             # the other leaf is the same one turned in a mirror
            o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
            o.data.flip_normals()
        o.location = (a if s > 0 else b, y - .04, 0)
        mark(o, part='doors-library', motion='hinge', axis='y', amount=1.6 * s, open=0)
    way('university', ((a + b) / 2, y, 0), 0, 'doors-library', size=(1.8, 2.35))


# -- lamps -------------------------------------------------------------------------------------------------------------------

def ring(hl, hw, r, z, n=5, side=4):
    """A rectangle with round corners, seen from above, going round against the clock."""
    r = min(r, hl - 1e-4, hw - 1e-4)
    out = []
    corners = [(hl - r, hw - r, 0), (-hl + r, hw - r, 90), (-hl + r, -hw + r, 180), (hl - r, -hw + r, 270)]
    for k, (cx, cy, a0) in enumerate(corners):
        arc = [(cx + r * math.cos(math.radians(a0 + 90 * i / n)), cy + r * math.sin(math.radians(a0 + 90 * i / n)), z) for i in range(n + 1)]
        out += arc
        nx, ny, na = corners[(k + 1) % 4]
        q = (nx + r * math.cos(math.radians(na)), ny + r * math.sin(math.radians(na)))
        out += [(arc[-1][0] + (q[0] - arc[-1][0]) * i / side, arc[-1][1] + (q[1] - arc[-1][1]) * i / side, z) for i in range(1, side)]
    return out


GLASS = [(0, .158, .089, .02), (.025, .1535, .0875, .022), (.052, .1455, .084, .024), (.075, .1355, .0775, .026), (.093, .126, .067, .027), (.105, .1165, .054, .026), (.112, .107, .039, .022), (.1148, .098, .022, .014), (.115, .091, .008, .0075)]


def shell(name, m, grow=0, flip=False, lift=0):
    rs = [ring(a + grow, max(.002, b + grow), r, z + lift) for z, a, b, r in GLASS]
    n = len(rs[0])
    v = [p for q in rs for p in q]
    f = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rs) - 1) for k in range(n)]
    f.append(tuple(range((len(rs) - 1) * n, len(rs) * n)))
    if flip:
        f = [q[::-1] for q in f]
    return put(name, v, f, m, smooth=True, uv=lambda p, nn: (min(.995, max(.005, p.x / .32 + .5)), min(.99, max(.01, (p.z - lift) / .115))), auto=70)


LAMP = None


def lamp_mesh():
    """A banker's lamp standing on the origin, its shade along x, the chain at its right front."""
    b, k = mat('brass'), mat('brass-dark')
    ring_ = [(0, 0), (.104, 0), (.1075, .003), (.1075, .0225), (.1052, .0265), (.085, .0268)]
    foot = [(.086, .0262),  (.085, .032), (.081, .034), (.066, .037), (.050, .042), (.038, .049), (.031, .057),
            (.0265, .060), (.0268, .066), (.0235, .068), (.0235, .073), (.0258, .076), (.0245, .082), (.019, .085), (.0185, .089), (.022, .1), (.0282, .117), (.0275, .120),
            (.024, .126), (.0185, .142), (.0152, .16), (.0135, .185), (.0122, .21), (.0118, .236), (.0135, .239), (.019, .242), (.0202, .2465), (.019, .251), (.0135, .254), (.0125, .258), (.0145, .285), (.0145, .31), (.018, .312), (.018, .33), (0, .33)]
    ps = [lathe('l', mat('under'), [(0, .0012), (.111, .0012), (.1135, 0)], 48), round_about(lathe('l', mat('foot'), ring_, 48, auto=40)), round_about(lathe('l', mat('stem'), foot, 40, auto=40))]
    z0 = .298
    g = shell('l', mat('shade'))
    i = shell('l', mat('lining'), -.0035, True, -.002)
    rim = [ring(a, w, r, z) for a, w, r, z in ((.158, .089, .020, 0), (.157, .088, .020, -.0022), (.1545, .0855, .020, -.0025))]
    n = len(rim[0])
    lip = put('l', [p for q in rim for p in q], [(q * n + c, (q + 1) * n + c, (q + 1) * n + (c + 1) % n, q * n + (c + 1) % n) for q in range(2) for c in range(n)], mat('lining'), smooth=True)
    for o in (g, i, lip):
        o.location = (0, 0, z0)
    ps += [g, i, lip]
    ps.append(tube('l', mat('rod', '#8d7762', .4, metal=.3, glow=.035), [(-.196, 0, .335), (.17, 0, .335)], .0062, 10))                          # the rod that carries the glass
    for x, s in ((-.146, -1), (.146, 1)):
        ps.append(lathe('l', k, [(0, -.004), (.014, -.004), (.018, 0), (.015, .007), (.006, .009)], 18, (x, 0, .335), (0, 90 * s, 0)))
    ps.append(ball('l', k, .0085, (-.196, 0, .335), (.7, 1, 1), 10))
    ps.append(ball('l', k, .0075, (.17, 0, .335), (.7, 1, 1), 10))
    ps.append(tube('l', mat('bulb'), [(-.06, 0, .336), (-.055, 0, .336), (.055, 0, .336), (.06, 0, .336)], [.006, .013, .013, .006], 10))
    # the chain and its little weight
    c = [(.121, -.05, .315), (.123, -.052, .29), (.125, -.053, .262)]
    ps.append(tube('l', b, spline(c, .006), [.0016 + .0009 * (q % 2) for q in range(len(spline(c, .006)))], 6))
    ps.append(tube('l', b, [(.125, -.053, .264), (.1245, -.053, .259), (.112, -.051, .218), (.110, -.0505, .213)], [.002, .0045, .0045, .002], 8))
    return settle(join('lamp-1', ps))


def lamp(n, x, y, turn=0, z=T, power=38, cone=136, soft=.6):
    global LAMP
    if LAMP is None or LAMP.name not in bpy.data.objects:
        LAMP = o = lamp_mesh()
    else:
        o = bpy.data.objects.new(f'lamp-{n}', LAMP.data)
        bpy.context.scene.collection.objects.link(o)
    o.name = f'lamp-{n}'
    o.location, o.rotation_euler = (x, y, z), (0, 0, math.radians(turn))
    mark(o, use='lamp', part=f'lamp-{n}', chain=[.118, -.052, .24])
    for s in (-1, 1):                                                         # one at each end of the bulb: the stem between them must not swallow the light
        p = x + s * .07 * math.cos(math.radians(turn)), y + s * .07 * math.sin(math.radians(turn))
        spot((*p, z + .30), (*p, z), power / 2, '#ffc692', cone, soft, .02, f'lamp-{n}-light')         # the glass shades it: no glint on tables far off


def sconce(n, x, y, turn=0, power=1.2, z=1.695):
    """Two small candle shades on brass arms."""
    b = mat('brass')
    ps = [lathe('s', b, [(0, 0), (.026, 0), (.024, .008), (.012, .014), (0, .016)], 20, (0, 0, z - .15), (90, 0, 0)),
          tube('s', b, spline([(0, 0, z - .21), (0, -.03, z - .20), (0, -.045, z - .16), (0, -.05, z - .11)], .012), .008, 8), ball('s', b, .013, (0, -.012, z - .222), seg=12),
          ball('s', b, .012, (0, -.05, z - .10), seg=12)]
    sh = []
    for s in (-1, 1):
        sx = .058 * s
        ps.append(tube('s', b, spline([(0, -.05, z - .11), (sx * .5, -.075, z - .125), (sx, -.095, z - .11), (sx, -.095, z - .06)], .01), .0045, 7))
        ps.append(lathe('s', b, [(0, -.075), (.012, -.072), (.019, -.06), (.008, -.056), (.007, -.02), (0, -.02)], 14, (sx, -.095, z)))
        sh.append(lathe('s', mat('sconce'), [(.044, -.058), (.0435, -.04), (.036, 0), (.030, .06), (.029, .06), (.035, 0), (.0425, -.04), (.043, -.058)], 20, (sx, -.095, z)))
        lay(sh[-1], lambda p, n: (.5, (p.z + .058) / .118))
    sh.append(put('s', [(-.24, -.15, z - .25), (.24, -.15, z - .25), (.24, -.15, z + .27), (-.24, -.15, z + .27)], [(0, 1, 2, 3)], mat('halo'), uv=lambda p, n: ((p.x + .24) / .48, (p.z - z + .25) / .52)))
    o = settle(join(f'wall-light-{n}', ps + sh))
    o.matrix_world = Matrix.Translation((x, y, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
    mark(o, use='lamp', part=f'wall-light-{n}')
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    for dy, dz, k in ((-.095, .09, .6), (-.17, -.02, .4)):
        point((x - s * dy, y + c * dy, z + dz), power * k, '#ffbb8c', .04, f'wall-light-{n}-light')


def lamps():
    lamp(1, -4.709, -4.079, -1.5, power=64, cone=160, soft=.6)
    spot((-4.62, -3.93, 1.03), (-4.265, -3.2, .80), 9, '#ffc692', 62, .7, .03, 'fill-lamp-1-chair')              # what the glass throws on the chair behind it
    lamp(2, -1.240, -3.751, -2, power=28)
    lamp(3, -1.342, -.914)
    lamp(4, -4.333, -.918, power=60)
    lamp(5, -8.5, -4.2, 0, power=6)
    lamp(6, -9.0, -1.3, 0, power=6)
    lamp(7, -2.6, -7.75, 0, power=6)
    lamp(8, -10.95, -8.05, 90, z=.78, power=6, cone=96)                          # on the desk only
    c = VIEW.on(339.5, 210, 'y', -.075), VIEW.on(577.5, 224, 'y', -.075)
    sconce(1, c[0].x, .022)
    sconce(2, c[1].x, .022)
    for i, x in enumerate(LIGHTS_N):
        sconce(3 + i, x, .022)
    for i, y in enumerate((-8.67, -6.39, -4.11, -1.83)):
        sconce(8 + i, WEST - .022, y, 90, 9)
    for i, x in enumerate((-2.44, -4.74, -8.45, -10.84, -13.24)):
        sconce(12 + i, x, SOUTH - .022, 180, 9)


# -- tables and chairs --------------------------------------------------------------------------------------------------------

def worn(ob, m='rubbed'):
    """Give the narrow bevelled corners their own, lighter surface, as hands and sleeves do."""
    ob.data.materials.append(mat(m))
    k = len(ob.data.materials) - 1
    for f in ob.data.polygons:
        if max(abs(c) for c in f.normal) < .93:
            f.material_index = k
    return ob


def table(name, x0, x1, y0, y1, turn=0, pivot=None):
    """A long table on four square legs with a neck."""
    w, d = x1 - x0, y1 - y0
    tp, wd, ed = mat('top'), mat('leg'), mat('edge')
    top = box('t', tp, (-w / 2, -d / 2, T - .054), (w / 2, d / 2, T), .005, 1, along='x')
    lay(top, lambda p, n: ((p.x, p.y / d) if abs(n.z) > .5 else (p.x, p.z * .5 + .3) if abs(n.y) > .5 else (p.y, p.z * .5 + .3)))
    top.data.materials.append(ed)
    top.data.materials.append(mat('side'))
    for f in top.data.polygons:                                               # the rubbed upper edge
        f.material_index = 1 if .3 < f.normal.z < .97 else 0 if f.normal.z > .97 else 2
    ps = [top, box('t', wd, (-w / 2 + .03, -d / 2 + .03, T - .066), (w / 2 - .03, d / 2 - .03, T - .053))]
    ix, iy, s = w / 2 - .125 - .065, d / 2 - .085 - .065, .065
    for sy in (-1, 1):
        ps.append(box('t', wd, (-ix, sy * iy - .012 + sy * .03, .61), (ix, sy * iy + .012 + sy * .03, T - .06), .003, 1, along='x'))
    for sx in (-1, 1):
        ps.append(box('t', wd, (sx * ix - .012 + sx * .03, -iy, .61), (sx * ix + .012 + sx * .03, iy, T - .06), .003, 1, along='y'))
        for sy in (-1, 1):
            x, y = sx * ix, sy * iy
            ps.append(box('t', wd, (x - s, y - s, .545), (x + s, y + s, T - .055), .0035, 1, along='z'))
            worn(ps[-1])
            ps.append(box('t', wd, (x - s + .012, y - s + .012, .53), (x + s - .012, y + s - .012, .548), along='z'))
            ps.append(box('t', wd, (x - s + .006, y - s + .006, .515), (x + s - .006, y + s - .006, .532), .004, 1, along='z'))
            worn(ps[-1])
            q = s - .014
            ps.append(worn(box('t', wd, (x - q, y - q, 0), (x + q, y + q, .517), .0035, 1, along='z')))
    o = join(name, ps)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    M = Matrix.Translation((cx, cy, 0))
    if turn:
        px, py = pivot
        M = Matrix.Translation((px, py, 0)) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Translation((cx - px, cy - py, 0))
    o.matrix_world = M
    mark(o, use='table', part=name, top=T)
    return o


def tables():
    table('table-1', -5.95, -3.398, -4.745, -3.655, -1.5, (-3.398, -4.2))
    table('table-2', -2.379, -.34, -4.43, -3.19, -2, (-2.379, -3.81))
    table('table-3', -2.74, -.488, -1.85, -.72)
    table('table-4', -6.15, -3.70, -1.965, -.82, -4, (-3.70, -1.4))
    table('table-5', -9.75, -7.25, -4.75, -3.62)
    table('table-6', -10.3, -7.5, -1.9, -.78)
    table('table-7', -4.0, -1.2, -8.35, -7.2)


CHAIR = None


def chair_mesh():
    """A slatted library chair on the origin, looking to +y."""
    m = mat('chair')
    ps = []
    w = .245                                                                 # middle of a back post from the middle
    # back posts: one bent bar each, square, with a rounded head
    for s in (-1, 1):
        path = [(-.205, 0), (-.205, .44), (-.215, .55), (-.243, .84), (-.246, .862)]
        half = [(.018, .018), (.02, .021), (.02, .02), (.0215, .0195), (.018, .016)]
        v, f = [], []
        for (y, z), (a, b) in zip(path, half):
            v += [(s * w - a, y - b, z), (s * w + a, y - b, z), (s * w + a, y + b, z), (s * w - a, y + b, z)]
        for i in range(len(path) - 1):
            f += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
        f += [(3, 2, 1, 0), tuple(range(len(v) - 4, len(v)))]
        ps.append(worn(lay(bevel(put('c', v, f, m), .005, 1), along='z')))
    # curved rails: a crest above, a slim one below, bent backwards in the middle

    def rail(z0, z1, arch, thick, lean):
        n, v, f = 10, [], []
        for i in range(n + 1):
            u = i / n * 2 - 1
            y = -.238 - .03 * (1 - u * u) + lean
            top = z1 + arch * (1 - u * u)
            v += [(u * (w - .012), y - thick, z0), (u * (w - .012), y + thick, z0), (u * (w - .012), y + thick - .003, top), (u * (w - .012), y - thick - .003, top)]
        for i in range(n):
            a = i * 4
            f += [(a + k, a + (k + 1) % 4, a + 4 + (k + 1) % 4, a + 4 + k)[::-1] for k in range(4)]
        f += [(0, 1, 2, 3), (n * 4 + 3, n * 4 + 2, n * 4 + 1, n * 4)]
        return worn(lay(bevel(put('c', v, f, m), .004, 1), along='x'))
    ps.append(rail(.748, .832, .022, .010, 0))
    ps.append(rail(.505, .545, 0, .009, .024))
    for x in (-.135, 0, .135):
        k = 1 - (x / w) ** 2
        y0, y1 = -.214 - .03 * k, -.238 - .03 * k
        v = [(x + a, y + b, z) for z, y in ((.53, y0), (.76, y1)) for a, b in ((-.0275, -.006), (.0275, -.006), (.0275, .006), (-.0275, .006))]
        ps.append(lay(put('c', v, BOX, m), along='z'))
    # seat, slightly hollow, wider in front
    n, v, f = 8, [], []
    for z in (0, 1):
        for j in range(n + 1):
            for i in range(n + 1):
                a, b = i / n * 2 - 1, j / n
                hw = .225 + .02 * b
                dip = .008 * max(0, 1 - a * a) * math.sin(math.pi * min(1, b * 1.1)) if z else 0
                v.append((a * hw, -.215 + .445 * b, .425 + .03 * z - dip))
    k, q = n + 1, (n + 1) ** 2
    for j in range(n):
        for i in range(n):
            c = j * k + i
            f.append((q + c, q + c + 1, q + c + k + 1, q + c + k))
    f.append((0, n * k, n * k + n, n))
    for i in range(n):
        f += [(i, i + 1, q + i + 1, q + i), (n * k + i + 1, n * k + i, q + n * k + i, q + n * k + i + 1), ((i + 1) * k, i * k, q + i * k, q + (i + 1) * k), (i * k + n, (i + 1) * k + n, q + (i + 1) * k + n, q + i * k + n)]
    ps.append(bevel(put('c', v, f, m), .006, 2, 30))
    lay(ps[-1])
    for s in (-1, 1):
        ps.append(box('c', m, (s * .205 - .018, .165, 0), (s * .205 + .018, .201, .43), .004, 1, along='z'))
        ps.append(box('c', m, (s * .218 - .009, -.2, .365), (s * .205 + .009, .18, .425), .003, 1, along='y'))
        ps.append(box('c', m, (s * .222 - .008, -.2, .2), (s * .222 + .008, .18, .23), .003, 1, along='y'))
    ps.append(box('c', m, (-.2, .175, .365), (.2, .193, .425), .003, 1, along='x'))
    ps.append(box('c', m, (-.215, -.01, .205), (.215, .008, .228), .003, 1, along='x'))
    ps.append(box('c', m, (-.23, -.213, .365), (.23, -.197, .42), .003, 1, along='x'))
    ps.append(box('c', m, (-.23, -.213, .27), (.23, -.197, .30), .003, 1, along='x'))
    return join('chair-1', ps)


def chairs():
    global CHAIR
    CHAIR = o = settle(chair_mesh())
    spots = [(-4.265, -3.44, 180), (-1.645, -3.42, 178), (-1.92, -2.10, 0), (-1.54, -.62, 180), (-4.14, -.66, 180), (-1.885, -4.56, 0),
             (-5.35, -2.16, 2), (-5.3, -.64, 180), (-5.35, -3.42, 180),
             (-9.0, -5.0, 0), (-7.95, -5.05, -6), (-9.05, -3.4, 180), (-7.9, -3.42, 180), (-9.6, -2.15, 0), (-8.2, -2.12, 4), (-9.4, -.6, 180), (-8.3, -.6, 180),
             (-3.35, -8.6, 0), (-1.9, -8.72, 14), (-3.3, -6.98, 180), (-1.95, -6.96, 180), (-11.65, -8.2, -90)]
    for i, (x, y, a) in enumerate(spots):
        c = o if not i else bpy.data.objects.new(f'chair-{i + 1}', o.data)
        if i:
            bpy.context.scene.collection.objects.link(c)
        c.location, c.rotation_euler = (x, y, 0), (0, 0, math.radians(a))
        mark(c, use='sit', part=f'chair-{i + 1}', seats=[[round(x, 3), round(y, 3), .46]], face=(-a) % 360)
    # a low bench pushed under the front table
    m = mat('table')
    ps = [box('b', m, (-.36, -.16, .415), (.36, .16, .45), .006, 2, along='x')]
    for sx in (-1, 1):
        for sy in (-1, 1):
            ps.append(box('b', m, (sx * .3 - .02, sy * .115 - .02, 0), (sx * .3 + .02, sy * .115 + .02, .417), .004, 1, along='z'))
        ps.append(box('b', m, (sx * .3 - .01, -.1, .34), (sx * .3 + .01, .1, .415), along='y'))
    for sy in (-1, 1):
        ps.append(box('b', m, (-.3, sy * .115 - .01, .34), (.3, sy * .115 + .01, .415), along='x'))
    for o in ps:
        o.data.materials[0] = mat('stool', '#1d1a1b', .5)
    b = join('bench', ps)
    b.location = (-4.56, -4.09, 0)
    mark(b, use='sit', part='bench', seats=[[-4.56, -4.09, .45]], face=0)


# -- what the painter had behind them -----------------------------------------------------------------------------------------------

def open_book(name, x, y, z, turn, size=(.17, .24)):
    w, d = size
    ps = [box('b', mat('table'), (-w - .006, -d / 2 - .005, 0), (w + .006, d / 2 + .005, .004))]
    for s in (-1, 1):
        def f(u, v, s=s):
            h = .004 + .020 * math.sin(min(1, u * 3.2) * math.pi / 2) * (1 - .35 * u) if u > 0 else .008
            return (s * u * w, (v - .5) * d, h)
        o = cloth('b', mat('paper'), f, 10, 2, uv=lambda p, n, s=s: ((p.x / w * .2 if s > 0 else .2 + p.x / w * .2), (p.y / d + .5) * .26))
        if s < 0:
            o.data.flip_normals()
        ps.append(o)
        ps.append(put('b', [(s * w, -d / 2, .004), (s * w, d / 2, .004), (s * w, d / 2, .017), (s * w, -d / 2, .017)], [(0, 1, 2, 3)[::s]], mat('ivory')))
        for e in (-1, 1):
            pr = [(s * u * w, e * d / 2, (f(u, .5)[2] if u else .008)) for u in [i / 10 for i in range(11)]]
            v = [(a, b, .004) for a, b, c in pr] + pr
            ps.append(put('b', v, [(i, i + 1, i + 12, i + 11)[::-s * e] for i in range(10)], mat('ivory')))
    o = join(name, ps)
    o.location, o.rotation_euler = (x, y, z), (0, 0, math.radians(turn))
    mark(o, use='read', part=name)
    return o


def pile(name, x, y, z, turn, n, seed):
    b = Books(seed)
    zz = 0
    for i in range(n):
        w = b.r.uniform(.028, .05)
        ln = b.r.uniform(.2, .27) - i * .008
        b.one(-ln / 2 + b.r.uniform(-.012, .012), -.09 + b.r.uniform(-.01, .01), zz, w, ln, .18 - i * .005, flat=True)
        zz += w + .0005
    o = b.mesh(name)
    o.location, o.rotation_euler = (x, y, z), (0, 0, math.radians(turn))
    mark(o, use='read', part=name)
    return o


def desk():
    """The librarian's desk near the doors, with its catalogue, ledger, bell and lamp."""
    p, e = mat('panel'), mat('edge')
    ps = []
    x0, x1, y0, y1, h = -11.35, -10.55, -9.1, -6.9, .78
    ps.append(box('k', p, (x0 + .05, y0 + .05, 0), (x1 - .04, y1 - .05, h - .04), along='z'))
    o = framed(-1.02, 0, .12, h - .1, 0, .07, .018) + framed(0, 1.02, .12, h - .1, 0, .07, .018)            # its front, to the doors' side
    move(o, (x1 - .04, (y0 + y1) / 2, 0), (0, 0, 90))
    ps += o
    for y, a in ((y0 + .05, 0), (y1 - .05, 180)):
        o = framed(-.33, .33, .12, h - .1, 0, .07, .018)
        move(o, ((x0 + x1) / 2, y, 0), (0, 0, a))
        ps += o
    for i in range(3):                                                         # drawers on the librarian's side
        for y in (y0 + .3, y1 - .3):
            ps.append(box('k', mat('table'), (x0 + .034, y - .2, .12 + i * .2), (x0 + .052, y + .2, .30 + i * .2), .004, 1, along='y'))
            ps.append(ball('k', mat('brass'), .014, (x0 + .025, y, .21 + i * .2), seg=10))
    t = box('k', mat('top'), (x0 - .02, y0, h - .04), (x1 + .02, y1, h), .008, 2, along='y')
    ps.append(t)
    ps.append(box('k', mat('ink'), (x0 + .08, -8.32, h), (x0 + .5, -7.72, h + .003), along='y'))
    join('desk', ps)
    open_book('ledger', x0 + .27, -7.62, h + .003, 90, (.19, .30))
    pile('desk-books', -10.8, -7.2, h, 80, 5, 71)
    pile('desk-books-2', -10.85, -8.8, h, 96, 3, 72)
    b = [lathe('bell', mat('brass-dark'), [(0, 0), (.045, 0), (.045, .008), (0, .01)], 24), lathe('bell', mat('brass'), [(.042, .012), (.041, .022), (.034, .036), (.02, .046), (.004, .05), (.004, .058), (.008, .06), (.006, .066), (0, .067)], 24)]
    b = join('bell', b)
    b.location = (-10.66, -7.75, h)
    mark(b, use='ring', part='bell')


def catalogue():
    """Drawers of cards against the pier between the windows."""
    x0, x1, y0, y1 = -.46, -.06, -6.02, -5.06
    w = mat('table')
    ps = [box('a', w, (x0, y0, .42), (x1, y1, 1.12), .005, 1, along='z'), box('a', mat('top'), (x0 - .02, y0 - .02, 1.12), (x1, y1 + .02, 1.15), .006, 2, along='y')]
    for x in (x0 + .03, x1 - .03):
        for y in (y0 + .03, y1 - .03):
            ps.append(box('a', w, (x - .022, y - .022, 0), (x + .022, y + .022, .42), .004, 1, along='z'))
    for i in range(6):
        for j in range(5):
            y, z = y0 + .025 + i * .1525, .44 + j * .135
            ps.append(box('a', mat('chair'), (x0 - .012, y, z), (x0 + .002, y + .146, z + .128), .003, 1, along='y'))
            ps.append(box('a', mat('brass'), (x0 - .016, y + .04, z + .068), (x0 - .011, y + .106, z + .104)))
            ps.append(box('a', mat('ivory'), (x0 - .0175, y + .045, z + .073), (x0 - .0155, y + .101, z + .099)))
            ps.append(ball('a', mat('brass'), .009, (x0 - .02, y + .073, z + .035), seg=8))
    c = join('catalogue', ps)
    mark(c, use='look', part='catalogue')
    pile('catalogue-books', -.27, -5.3, 1.15, 20, 4, 75)


def ladder():
    """A rolling ladder leaning on the west shelves."""
    w = mat('ladder')
    ps = [tube('r', mat('brass-dark'), [(WEST + .055, -9.7, 2.52), (WEST + .055, -1.65, 2.52)], .011, 8)]
    for y in (-9.7, -7.5, -5.25, -3.0, -1.65):
        ps.append(tube('r', mat('brass-dark'), [(WEST - .0, y, 2.52), (WEST + .055, y, 2.52)], .008, 6))
    join('ladder-rail', ps)
    ps = []
    a, b = Vector((WEST + .62, 0, .06)), Vector((WEST + .075, 0, 2.56))
    for y in (-.21, .21):
        v = [q + Vector((dx, y + dy, 0)) for q in (a, b) for dx, dy in ((-.036, -.017), (.036, -.017), (.036, .017), (-.036, .017))]
        ps.append(lay(bevel(put('r', v, BOX, w), .004, 1), along='z'))
        ps.append(lathe('r', mat('brass-dark'), [(0, -.012), (.045, -.012), (.05, -.006), (.05, .006), (.045, .012), (0, .012)], 20, (a.x, y * 1.12, .05), (90, 0, 0)))
        ps.append(tube('r', mat('brass-dark'), [(b.x, y, 2.5), (WEST + .055, y, 2.545), (WEST + .04, y, 2.52)], .007, 6))
    for i in range(8):
        q = a.lerp(b, (i + 1) / 9)
        ps.append(box('r', w, (q.x - .045, -.2, q.z - .012), (q.x + .045, .2, q.z + .012), .004, 1, along='y'))
    o = join('ladder', ps)
    o.location = (0, -5.75, 0)
    mark(o, part='ladder', motion='slide', axis='z', amount=2.2, open=0)


def stack():
    """A low double bookcase standing free at the west end."""
    x, y0, y1, h, d = -12.45, -5.0, -1.3, 1.42, .30
    p = mat('panel')
    ps = [box('k', p, (x - d, y0, 0), (x + d, y1, .1), .004, 1, along='y'), box('k', mat('top'), (x - d - .03, y0 - .03, h), (x + d + .03, y1 + .03, h + .035), .006, 2, along='y'),
          box('k', mat('case-back'), (x - .012, y0, .1), (x + .012, y1, h))]
    n = 4
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        ps.append(box('k', p, (x - d, y - .018, .1), (x + d, y + .018, h), .003, 1, along='z'))
    zs = (.12, .54, .97)
    for z in zs:
        ps.append(box('k', p, (x - d + .008, y0, z - .028), (x + d - .008, y1, z), .003, 1, along='y'))
    for s, a in ((-1, 0), (1, 180)):
        o = framed(-d, d, .1, h, 0, .07, .016)
        move(o, (x, y0 - .018 if s < 0 else y1 + .018, 0), (0, 0, a))
        ps += o
    join('stack', ps)
    for k, a in ((0, 90), (1, -90)):
        b = Books(40 + k)
        for i in range(n):
            q = (y1 - y0) / n
            for z in zs:
                b.row(-(y1 - y0) / 2 + q * i + .02, -(y1 - y0) / 2 + q * (i + 1) - .02, z, .39, .24, .03)
        o = b.mesh(f'stack-books-{k + 1}')
        o.matrix_world = Matrix.Translation((x + (d if k == 0 else -d), (y0 + y1) / 2, 0)) @ Matrix.Rotation(math.radians(a), 4, 'Z')
        mark(o, use='read', part=f'stack-books-{k + 1}')
    pile('stack-pile', x, -2.3, h + .035, 100, 3, 77)


def globe():
    x, y = -12.35, -6.35
    b, w = mat('brass'), mat('chair')
    r = .23
    g = lathe('globe', mat('globe'), [(r * math.sin(math.pi * i / 20), -r * math.cos(math.pi * i / 20)) for i in range(21)], 40, auto=180)
    lay(g, lambda p, n: ((math.atan2(p.y, p.x) / math.tau + .5), p.z / (2 * r) + .5))
    me = g.data                                                               # close the seam where the map meets itself
    uv = me.uv_layers['UVMap'].data
    for f in me.polygons:
        us = [uv[i].uv.x for i in f.loop_indices]
        if max(us) - min(us) > .5:
            for i in f.loop_indices:
                if uv[i].uv.x < .5:
                    uv[i].uv.x += 1
    g.location, g.rotation_euler = (x, y, .78), (0, math.radians(23), 0)
    mark(g, use='turn', part='globe', motion='spin', axis='y')
    ps = [tube('gs', b, [(x + math.cos(t) * .255, y, .78 + math.sin(t) * .255) for t in (math.radians(a) for a in range(-113, 68, 9))], .007, 6),
          lathe('gs', w, [(.262, -.018), (.33, -.018), (.335, 0), (.33, .012), (.262, .012)], 40, (x, y, .78)),
          tube('gs', w, [(x, y, .2), (x, y, .3), (x, y, .52)], [.03, .022, .018], 12), ball('gs', w, .045, (x, y, .24), seg=14)]
    for i in range(3):
        a = math.tau * i / 3 + .4
        c, s = math.cos(a), math.sin(a)
        ps.append(tube('gs', w, spline([(x + c * .30, y + s * .30, .765), (x + c * .27, y + s * .27, .5), (x + c * .16, y + s * .16, .27), (x + c * .3, y + s * .3, .02)], .05), .016, 8))
        ps.append(tube('gs', w, [(x, y, .24), (x + c * .16, y + s * .16, .27)], .012, 8))
    join('globe-stand', ps)


def carpet():
    x = (DOOR[0] + DOOR[1]) / 2
    o = box('runner', mat('runner'), (x - .55, SOUTH + .35, 0), (x + .55, -.35, .008), .003, 1)
    lay(o, lambda p, n: (p.x - x + .55, p.y))


def things():
    """Books left on the tables the painter could not see."""
    open_book('book-open-1', -8.35, -4.45, T, 6)
    pile('books-1', -7.6, -4.0, T, 24, 3, 81)
    open_book('book-open-2', -3.3, -8.0, T, -8)
    pile('books-2', -2.05, -7.6, T, 200, 4, 82)
    pile('books-3', -9.65, -1.4, T, 10, 4, 83)
    open_book('book-open-3', -8.2, -1.55, T, -4)


def lights():
    # the city's glow through the glass, bluer up high and violet from the neon
    for w, k in zip(WINDOWS, (1, .9)):
        y = (w[0][0] + w[-1][1]) / 2
        area((.19, y, 2.1), (-4, y - .4, .4), (4.2, 2.3), 56 * k, '#8d88cc', 'window')
        area((.18, y - .3, 1.35), (-3, y, .6), (3.0, .8), 7 * k, '#c678d8', 'neon')
    area((-4.6, -4.0, 3.4), (-4.6, -4.0, 0), (8, 6), 30, '#a9aab0', 'fill')
    # the violet of the signs on what lies flat near the glass: the end of the front table, the right one, the floor, the sill
    for at, to, size, power, wide, c in (((-3.36, -4.12, 1.6), (-3.36, -4.12, .7), (.3, .8), 1.7, 60, '#6a70e6'), ((-1.4, -3.7, 3.3), (-1.4, -3.7, .7), (1.8, 1.2), 25, 55, '#867cd6'),
                                         ((-2.4, -5.3, 3.3), (-2.4, -5.3, 0), (2.6, 2.2), 150, 50, '#ab9cc0'), ((-.45, -2.8, 2.35), (-.06, -2.8, .86), (.2, 4.4), 28, 50, '#a29ebe'), ((-1.9, -2.6, 1.8), (-1.9, -2.6, 0), (2.4, .5), 8, 30, '#b4a0ac')):
        area(at, to, size, power, c, 'cool').data.spread = math.radians(wide)
    area((-8.2, -8.0, 3.4), (-8.2, -8.4, 0), (10, 4.5), 520, '#b3aca8', 'fill-back')
    area((-8.5, -9.5, 2.3), (-1, -1.5, 1.2), (4, 2.2), 80, '#9a9fb8', 'low-fill')                 # its name keeps its whole half round: no edge on the floor
    area((-9.5, -2.6, 2.6), (0, -2.0, 1.6), (2, 1.6), 90, '#9a9fb4', 'fill-east')
    area((-5.5, -2.3, 3.35), (-5.5, 0, 1.3), (10, .6), 125, '#bdaa98', 'fill-books')
    area((-12.6, -2.2, 3.35), (-12.6, 0, 1.3), (2.8, .6), 50, '#bdaa98', 'fill-books-nw')
    area((-9.9, -3.1, 2.9), (-12.1, -3.1, .75), (3.4, .5), 60, '#bdaa98', 'fill-stack')
    # aimed high, so that their edge does not draw a line on the floor
    area((WEST + 2.05, -5.8, 3.3), (WEST, -5.8, 2.3), (8, .6), 170, '#c2ab96', 'fill-books-w')
    area((-7, SOUTH + 2.6, 3.35), (-7, SOUTH, 2.4), (11, .6), 290, '#c2ab96', 'fill-books-s')
    area((-7, -6.5, 2.9), (-7, -6.5, 5), (12, 8), 340, '#a09aa0', 'fill-up')
    spot((-.16, -1.95, 3.2), (-.95, -1.2, .75), 70, '#a9a2dc', 50, 1, .3, 'window-low')
    for o in bpy.data.objects:                                                 # soft light only: it must not mirror in glass and brass
        if o.name.startswith(('fill', 'low-fill', 'cool')):
            o.visible_glossy = False
    sky('#3d3a5a', .15)


def build():
    global LAMP, CHAIR
    LAMP = CHAIR = None
    start()
    surfaces()
    mat('sash', '#7c7d92', .34)
    mat('sill', '#a29fa8', .36)
    city()
    room()
    shelves()
    tables()
    chairs()
    lamps()
    desk()
    catalogue()
    ladder()
    stack()
    globe()
    carpet()
    things()
    lights()


def triangles():
    return sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    build()
    print(f'{ID}: built in {time.time() - t:.0f}s, {triangles()} triangles')
    if len(sys.argv) > 1:
        shoot(VIEW, sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, float(sys.argv[3]) if len(sys.argv) > 3 else 1)
        print(f'shot at {time.time() - t:.0f}s')
