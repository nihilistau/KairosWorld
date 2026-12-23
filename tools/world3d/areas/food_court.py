"""The food court: dark tables on grey tiles, two lit stalls with a pink and a cream neon, four tall rainy windows.

The corner where the stalls' wall (west, x = 0) meets the windows' wall (north, y = 0) is the origin; the hall lies east and
south of it. The painter sits at a table and looks north-west into that corner.
"""
import math
import random

import numpy as np

from kit import *

ID = 'food-court'
VIEW = View((7.321, -9.855, 1.244), -39.76, -2.3, 1225)
EAST, SOUTH, TOP = 16.0, -14.0, 3.95
R = random.Random(7)
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

# the stalls, along the west wall: opening from y to y, counter height, sign from z to z
ONE, TWO = (-9.0, -5.16), (-4.60, -.64)
COUNTER, LOW, HIGH = .93, 1.887, 2.473
BACK = -1.75                                                                 # the kitchens' back wall
# the windows, along the north wall: panes from x to x
PANES = [(.48, 1.81), (1.91, 3.10), (3.19, 4.28), (4.37, 5.60)]
MORE = [(6.75, 8.0), (8.1, 9.35), (9.45, 10.7), (10.8, 12.05), (12.7, 13.95), (14.05, 15.3)]
SILL, HEAD = .835, 3.35
GATE = (8.7, 13.3, 2.95)                                                     # the opening to the mall, in the south wall

# tables: middle x, y, turn, width (x), depth (y); the first twelve stand where the painting has them
SEEN = [(4.35, -8.76, -1, 1.23, .88), (4.07, -7.10, 2.5, 1.06, .97), (1.87, -7.24, 0, 1.12, .74), (1.36, -5.61, -1, 1.15, .84),
        (2.45, -4.22, -2, 1.17, .96), (4.43, -4.23, -7, 1.16, .70), (4.01, -1.26, -8, 1.09, .92), (2.12, -1.39, -6, 1.15, .86),
        (6.45, -4.96, -1, 1.10, 1.0), (6.71, -7.68, -2, 1.12, 1.03), (6.02, -1.42, 0, 1.12, .92), (1.45, -2.52, 0, 1.1, .8)]
REST = [(8.9, -2.0, 2, 1.12, .92), (11.3, -1.9, -2, 1.12, .92), (13.6, -2.1, 1, 1.12, .92), (8.9, -4.7, 0, 1.12, .92), (11.4, -4.6, 2, 1.12, .92),
        (9.4, -7.3, -3, 1.12, .92), (11.9, -7.2, 1, 1.12, .92), (1.9, -10.0, 1, 1.12, .92), (4.4, -11.2, -1, 1.12, .92), (1.9, -12.0, 0, 1.0, .8)]
BENCH = [-3.6, -5.5, -7.4, -9.3]                                             # tables in front of the long bench on the east wall
# chairs: middle x, y and the way they face (compass degrees); first those of the painting
CHAIRS = [(4.46, -8.38, 166), (4.09, -7.59, -13), (4.19, -6.75, 170), (1.61, -6.93, 169), (.94, -6.88, 69), (1.94, -6.26, -5), (.34, -4.84, 80),
          (1.58, -5.27, 173), (1.84, -4.68, -7), (3.00, -5.00, 3), (1.23, -3.18, -4), (1.70, -3.22, 4), (2.61, -3.78, 178), (2.36, -2.20, -5),
          (4.27, -5.02, 3), (4.83, -5.08, 7), (4.10, -3.86, 179), (4.54, -3.75, 185), (4.39, -2.29, -1), (4.80, -1.30, 272), (5.55, -2.10, 12),
          (6.31, -5.69, 2), (6.52, -7.15, 182), (6.42, -8.155, -15), (3.90, -9.35, 3), (4.75, -9.30, -4), (2.3, -.80, 180), (6.3, -.80, 180),
          (6.05, -4.30, 180), (6.8, -4.28, 180), (6.35, -2.05, 0)]


# -- surfaces ----------------------------------------------------------------------------------------------------------

def surfaces():
    soft = .5 + (noise(512, 512, 5, 1) - .5) * .3 + (noise(512, 512, 40, 2, 2) - .5) * .08
    p, h = tiles()
    mat('floor', tex=p, height=h, depth=1.6, rough=.26, size=2, coat=.15)
    worn('floor', .16, .42, noise(512, 512, 4, 72, 4))
    p, h = planks('#443e3c', '#544d4c', 6, seed=3, gap=.008)
    mat('boards', tex=p, height=h, depth=.5, rough=.66, size=(3.4, 3.4))
    mat('concrete', '#403e44', .85, tex=soft, height=noise(512, 512, 50, 4, 3), depth=.5, size=2.4)
    mat('plaster', '#4a464c', .9, tex=soft, size=3)
    mat('ceiling', '#232229', .95, tex=soft, size=3)
    mat('beam', '#34343f', .6, tex=soft, size=2)
    mat('frame', '#4b4a5e', .42, metal=.3)
    mat('dark', '#1d1d24', .5, metal=.2)
    mat('panel', '#443f42', .55, tex=soft, size=1.6)
    mat('panel-n', '#454454', .6, tex=soft, size=1.6)
    mat('stone', '#8a7565', .35, tex=.5 + (noise(512, 512, 40, 6, 3) - .5) * .2, size=.9)
    p, h = wood('#3a2d29', '#54433d', seed=9, rings=11)
    mat('table', tex=p, height=h, depth=.25, rough=.33, size=(1.5, .75))
    worn('table', .24, .38, noise(512, 256, 7, 71, 4, (3, .7)))
    mat('rim', '#8f7d73', .42, metal=.35)
    mat('edge', '#4d413d', .5)
    mat('steel', '#2a2b35', .5, metal=.55)
    p, h = wood('#2d2624', '#40352f', w=512, h=256, seed=12, rings=8)
    mat('ply', tex=p, rough=.36, size=(.7, .35), coat=.2)
    mat('ply-edge', '#8b6a50', .4)
    mat('seat', '#2c2322', .42, tex=.5 + (noise(256, 256, 6, 14, 3) - .5) * .25, height=noise(256, 256, 60, 15, 2), depth=.4, size=.5)
    # the stalls
    p, h = wood('#665a55', '#827268', seed=21, rings=6)
    mat('warm', tex=p, rough=.55, size=(1.4, .7))
    mat('kitchen', '#6d5a52', .7, tex=soft, size=1.5)
    mat('hood', '#8f8a88', .35, metal=.6)
    for n, c in GOODS.items():
        mat('g-' + n, c, .6, tex=package(n), size=(.42, .42))
    mat('disc', '#ffe2b8', glow=7)
    mat('bulb', '#ffdcb0', glow=16)
    mat('shade-in', '#ffdcae', .5, glow=2.6)
    mat('n-pink', '#ff6a66', glow=3.6)
    mat('n-core', '#e8190f', glow=.55)
    mat('n-cream', '#ffd592', glow=3.0)
    mat('n-coral', '#f0401c', glow=.6)
    mat('n-white', '#ffe3cc', glow=2.6)
    mat('n-off', '#77707a', .3)
    mat('notice', '#4a2c2c', .7)
    for i in range(4):
        mat(f'menu{i}', tex=menu(i) * np.float32([.93, .80, .62]), rough=.6, size=1, glow=1.35)
    mat('menu-dim', tex=menu(9) * np.float32([.62, .42, .36]), rough=.6, size=1, glow=.35)
    mat('poster', tex=menu(5) * np.float32([.95, .8, .66]), rough=.7, size=1, glow=.45)
    # behind the painter
    mat('shutter', '#5b5a63', .45, metal=.5, tex=soft, size=2)
    p, h = wood('#2c211e', '#5a443a', seed=31, rings=8)
    mat('slats', tex=p, rough=.5, size=(1.6, .8))
    mat('bench', '#4a2f33', .5, tex=soft, height=noise(256, 256, 60, 15, 2), depth=.4, size=.8)
    mat('print0', tex=printed(0), rough=.6, size=1)
    mat('print1', tex=printed(1), rough=.6, size=1)
    mat('mall-floor', '#8c858c', .25, tex=soft, size=2)
    mat('mall-wall', '#8d8088', .8, tex=soft, size=3)
    mat('mall-glow', tex=shopfront(), rough=1, size=1, glow=1.1)
    mat('strip', '#a884ff', glow=5)
    mat('leaf', '#2c4636', .4, coat=.3)
    mat('earth', '#241c19', .95)


def worn(name, low, high, a):
    """Give a surface a shine that comes and goes: the grey picture a runs from low to high roughness."""
    m = MATS[name]
    t = m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image = image(name + '-r', low + (high - low) * np.clip((a - .3) * 2.5, 0, 1), data=True)
    m.node_tree.links.new(t.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Roughness'])


GOODS = {'cream': '#c8a986', 'white': '#c0ae9a', 'red': '#8c3a33', 'orange': '#c4683c', 'dark': '#2c2629', 'brown': '#5a3b30', 'blue': '#7c8a94', 'grey': '#746a66', 'green': '#5d6a56', 'tan': '#a37e5e'}


def tiles():
    """Four by four big grey floor tiles, half a metre each, no two quite alike."""
    n, r = 1024, np.random.default_rng(5)
    k = n // 4
    tone = r.uniform(.9, 1.1, (4, 4)).repeat(k, 0).repeat(k, 1)
    c = noise(n, n, 6, 6, 5)
    a = mix('#3a3638', '#514c4d', np.clip((c - .5) * 1.6 + .5, 0, 1)) * tone[..., None]
    y, x = np.mgrid[:n, :n] % k
    e = np.minimum(np.minimum(x, k - 1 - x), np.minimum(y, k - 1 - y))
    line = np.clip((e - 1) / 2.2, 0, 1)
    a = a * (.6 + .4 * line[..., None])
    return np.float32(a), np.float32(line * .85 + .15 * noise(n, n, 10, 8, 3))


def package(name):
    """Printed cartons: a few bands, labels and lines, in greys that shade the carton's colour."""
    from PIL import Image, ImageDraw
    r = random.Random(name)
    im = Image.new('L', (256, 256), 122)
    d = ImageDraw.Draw(im)
    for i in range(4):
        for j in range(4):
            x, y = i * 64, j * 64
            d.rectangle([x, y, x + 63, y + 63], fill=r.randint(92, 140))
            if r.random() < .7:
                a, b = r.randint(6, 18), r.randint(8, 24)
                d.rectangle([x + a, y + b, x + 60 - a // 2, y + b + r.randint(12, 26)], fill=r.choice([70, 170, 185, 90]))
            for k in range(r.randint(0, 3)):
                d.line([x + 8, y + 46 + k * 5, x + r.randint(26, 56), y + 46 + k * 5], fill=r.choice([60, 180]), width=2)
            d.line([x, y, x + 63, y], fill=60, width=2)
    return np.asarray(im, np.float32) / 255


def menu(seed):
    """A lit menu board: columns of scribbled lines, prices and little pictures of dishes. No real words."""
    from PIL import Image, ImageDraw, ImageFilter
    r = random.Random(seed + 40)
    w, h = 384, 384
    im = Image.new('RGB', (w, h), '#f3dcb8')
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, h], outline='#b99a72', width=8)
    d.rectangle([24, 22, w - 24, 62], fill=r.choice(['#b5613e', '#8a5a3e', '#c08a4c']))
    for q in range(12):
        d.rectangle([40 + q * 25, 34, 40 + q * 25 + r.randint(8, 18), 50], fill='#f7e6c8')
    for c in range(2):
        x = 26 + c * 175
        y = 84
        while y < h - 40:
            if r.random() < .42 and y < h - 100:
                d.ellipse([x + 20, y, x + 130, y + 62], fill='#fff3dc', outline='#caa67c', width=3)
                for _ in range(9):
                    a, b = x + r.uniform(45, 105), y + r.uniform(16, 44)
                    s = r.uniform(5, 13)
                    d.ellipse([a - s, b - s * .7, a + s, b + s * .7], fill=r.choice(['#c4683c', '#a13c2c', '#7d8a45', '#e0a553', '#7a4a30']))
                y += 74
            else:
                n = r.randint(60, 105)
                for q in range(0, n, 11):
                    d.line([x + 8 + q, y + r.uniform(-2, 2), x + 15 + q, y + r.uniform(4, 9)], fill='#6d4a38', width=4)
                d.rectangle([x + 124, y, x + 150, y + 8], fill='#a8512f')
                y += 23
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255


def printed(seed):
    """The framed pictures on the far wall: bowls and leaves in flat colours."""
    from PIL import Image, ImageDraw
    r = random.Random(seed + 3)
    im = Image.new('RGB', (256, 384), ('#4a3a3c', '#38404a')[seed])
    d = ImageDraw.Draw(im)
    d.ellipse([40, 60, 216, 236], fill=('#a8583c', '#b08a4c')[seed])
    d.pieslice([38, 170, 218, 340], 0, 180, fill=('#c9b08c', '#8c4438')[seed])
    for i in range(7):
        x = 70 + i * 19
        d.line([x, 256, x + r.uniform(-30, 30), 110 + r.uniform(0, 50)], fill=('#6a7a50', '#d3bd92')[seed], width=7)
    a = np.asarray(im, np.float32) / 255
    return a * (.8 + .3 * noise(256, 384, 6, seed, 4))[..., None]


def shopfront():
    """What shows through the opening: the mall's lit walk, soft, with its violet strips and closed clothes shops."""
    from PIL import Image, ImageDraw, ImageFilter
    r = random.Random(2)
    w, h = 1024, 512
    im = Image.new('RGB', (w, h), '#2f2938')
    d = ImageDraw.Draw(im)
    for i in range(4):
        x = 24 + i * 250
        d.rectangle([x, 118, x + 220, 446], fill=('#6b5648', '#5c4c54', '#74604c', '#54485a')[i])
        for k in range(5):                                                   # lamps on the shop's ceiling and their pools on the wall
            d.ellipse([x + 14 + k * 42, 150, x + 46 + k * 42, 260], fill=('#8f7460', '#7c6a72', '#98805f', '#756680')[i])
            d.ellipse([x + 24 + k * 42, 126, x + 36 + k * 42, 133], fill='#fff0d2')
        d.rectangle([x, 74, x + 220, 114], fill='#1f1a27')
        d.rectangle([x + 62, 88, x + 158, 100], fill=('#ffd9ec', '#d8c4ff', '#ffe3bd', '#cfe0ff')[i])
        for rail in (238, 338):                                              # clothes on two rails
            d.rectangle([x + 12, rail, x + 208, rail + 3], fill='#221d28')
            a = x + 16
            while a < x + 192:
                n, ln = r.uniform(9, 17), r.uniform(52, 84)
                d.polygon([(a + n * .3, rail + 4), (a + n * .7, rail + 4), (a + n, rail + 14), (a + n * .95, rail + ln), (a, rail + ln), (a, rail + 14)], fill=r.choice(['#3f323c', '#584440', '#2e3344', '#6b5d58', '#4f2e38', '#7a6a5e', '#39403c']))
                a += n + r.uniform(-1, 5)
        for q in (x + 92, x + 128):                                          # a figure in the window
            d.ellipse([q - 6, 252, q + 6, 268], fill='#cdbcae')
            d.polygon([(q - 14, 276), (q + 14, 276), (q + 11, 345), (q + 16, 412), (q - 16, 412), (q - 11, 345)], fill=r.choice(['#8c4a56', '#46506e', '#a08a70']))
        for q in (x, x + 73, x + 146, x + 217):
            d.rectangle([q, 116, q + 4, 448], fill='#1f1a27')
    d.rectangle([0, 40, w, 48], fill='#a78bff')
    d.rectangle([0, 446, w, h], fill='#3f3847')
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255


def drops():
    """Rain on these large panes: round bright drops and thin beaded runs, big enough to read from across the hall."""
    from PIL import Image, ImageDraw, ImageFilter
    n, r = 1024, random.Random(3)
    im = Image.new('L', (n, n))
    d = ImageDraw.Draw(im)
    for _ in range(40):                                                      # runs
        x, y, ln, v = r.uniform(0, n), r.uniform(0, n), r.uniform(120, 620), r.randint(18, 48)
        k = 0
        while k < ln:
            q = r.uniform(14, 46)
            x += r.uniform(-1.2, 1.2)
            for o in (0, -n):
                d.line([x, y + k + o, x, y + k + q + o], fill=v, width=2)
                if r.random() < .45:
                    s = r.uniform(1.5, 2.5)
                    d.ellipse([x - s, y + k + o - s * 1.5, x + s, y + k + o + s * 1.5], fill=r.randint(120, 215))
            k += q + r.uniform(0, 12)
    for _ in range(720):
        x, y, s = r.uniform(0, n), r.uniform(0, n), r.choice([1.4, 1.7, 2, 2.4, 3])
        d.ellipse([x - s, y - s * 1.25, x + s, y + s * 1.25], fill=r.randint(70, 235))
    a = np.empty((n, n, 4), np.float32)
    a[..., :3] = linear_free('#c9c8dc')
    a[..., 3] = np.clip(np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), np.float32) / 255 * 1.05 + .008, 0, 1)
    return a


# -- the city behind the glass --------------------------------------------------------------------------------------------

def city(far=6.0):
    """One soft picture outside the windows: towers in the mist, lit signs, lamps and their shine on the water, all blurred."""
    from PIL import Image, ImageDraw, ImageFilter
    x0, x1, z0, z1 = -14.0, 26.0, -7.0, 13.0
    w, h = 2048, 1024
    k = w / (x1 - x0)

    def at(px, py):
        p = VIEW.on(px, py, 'y', far)
        return (p.x - x0) * k, (z1 - p.z) * k
    r = random.Random(12)
    hor = at(1000, 330)[1]
    t = np.clip(np.linspace(0, 1, h) * h / hor, 0, 1)[:, None, None]
    a = np.array(linear_free('#303142')) * (1 - t) + np.array(linear_free('#545568')) * t
    a = np.repeat(a, w, 1) * (.86 + .28 * noise(w, h, 5, 3, 3, (3, 1)))[..., None]
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for tone, n, lo, hi in (('#40404e', 34, 40, 150), ('#363646', 34, 20, 100), ('#2b2b38', 40, 0, 60)):
        for i in range(n):
            x, b = r.uniform(-50, w), r.uniform(25, 80)
            d.rectangle([x, hor - r.uniform(lo, hi), x + b, h], fill=tone)
    # the big shapes of the painting
    for px0, px1, py, c in ((735, 800, 205, '#2e2e3b'), (800, 860, 168, '#2c2c38'), (775, 830, 190, '#2d2d3a'), (878, 930, 214, '#2d2d39'), (930, 975, 200, '#2b2b37'), (960, 1018, 197, '#2c2c38'),
                            (1018, 1040, 232, '#30303e'), (1040, 1150, 246, '#363645'), (1150, 1215, 150, '#333342'), (1215, 1300, 120, '#31313f')):
        (xa, ya), (xb, _) = at(px0, py), at(px1, py)
        d.rectangle([xa, ya, xb, h], fill=c)
    d.rectangle([0, hor + 28, w, h], fill='#2a2a38')
    im = im.filter(ImageFilter.GaussianBlur(5))
    glow = Image.new('RGB', (w, h))
    g = ImageDraw.Draw(glow)
    warm = ['#ffc47a', '#ffb060', '#ffd9a8', '#ffd0a0', '#d8dcf0', '#a9c4e8', '#ff7fb6']
    for i in range(210):
        x, y = r.uniform(0, w), hor - 20 + r.gauss(0, 1) * 22
        s = r.choice([1.5, 2, 2, 3, 4])
        c = r.choice(warm)
        g.ellipse([x - s, y - s, x + s, y + s], fill=c)
        if r.random() < .3:
            g.rectangle([x - s * .8, hor + 14, x + s * .8, hor + 14 + r.uniform(8, 40)], fill=r.choice(['#7a3560', '#8a4a6c', '#6a4c3a', '#54506e']))
    # lamps and little signs that the painting shows
    for px, py, ww, hh, c in ((832, 277, 22, 12, '#e8a565'), (858, 272, 14, 14, '#ffc98a'), (762, 298, 16, 8, '#c99a70'), (786, 314, 9, 14, '#b06a8a'), (812, 300, 10, 9, '#9fb0c4'), (840, 304, 18, 8, '#c08a68'),
                              (822, 318, 10, 14, '#a87860'), (776, 346, 10, 8, '#ff7fa8'), (802, 346, 8, 8, '#e87a98'), (846, 337, 7, 8, '#d88a80'), (858, 203, 6, 20, '#6f98a8'), (853, 240, 12, 8, '#8a90a4'), (758, 237, 10, 10, '#6a6c82'),
                              (956, 280, 16, 9, '#ffc890'), (980, 269, 14, 10, '#b89070'), (998, 281, 10, 12, '#ffd9a0'), (940, 312, 32, 12, '#d8587c'), (944, 336, 14, 18, '#8a3c5c'), (978, 338, 10, 10, '#c85a7c'), (893, 321, 10, 8, '#c8c8d8'), (905, 341, 8, 10, '#8890a8'),
                              (1036, 271, 11, 18, '#ff5f98'), (1064, 260, 10, 22, '#ff62a8'), (1053, 266, 6, 24, '#8ab0b8'), (1062, 305, 18, 12, '#e0b088'), (1088, 290, 12, 22, '#d8c0a0'), (1108, 281, 12, 10, '#f0dcc0'), (1134, 262, 9, 24, '#c87870'), (1134, 285, 8, 8, '#ffd0b0'),
                              (1034, 316, 9, 12, '#d08878'), (1034, 340, 11, 14, '#ff6a98'), (1064, 344, 7, 32, '#e85a94'), (1102, 332, 7, 40, '#98486c'), (1140, 322, 10, 14, '#7c6c80'),
                              (1172, 320, 14, 10, '#d8b088'), (1192, 335, 9, 9, '#ff7ab0'), (1189, 355, 13, 14, '#ff70a8'), (1239, 354, 8, 24, '#c0ccdc'), (1255, 247, 34, 16, '#6a5a54'), (1222, 294, 10, 12, '#8c7060'), (1262, 322, 26, 6, '#7078a0')):
        x, y = at(px, py)
        e = abs(at(px + 10, py)[0] - x) / 10
        g.ellipse([x - ww * e * .4, y - hh * e * .32, x + ww * e * .4, y + hh * e * .32], fill=c)
    big = np.asarray(glow.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
    small = np.asarray(glow.filter(ImageFilter.GaussianBlur(2.4)), np.float32) / 255
    sign = Image.new('RGB', (w, h))
    s = ImageDraw.Draw(sign)

    def board(px0, py0, px1, py1, fill, ink, rows, up):
        (xa, ya), (xb, yb) = at(px0, py0), at(px1, py1)
        s.rectangle([xa, ya, xb, yb], fill=fill)
        q = random.Random(px0)
        for i in range(rows):
            if up:                                                           # one glyph over the other
                y, u, v = ya + (yb - ya) * (i + .5) / rows, (xb - xa) * .26, (yb - ya) / rows * .3
                cx = (xa + xb) / 2
                for a_, b_ in q.sample([((-u, -v), (u, -v)), ((-u, v), (u, v)), ((-u, -v), (-u, v)), ((u, -v), (u, v)), ((-u, 0), (u, 0)), ((0, -v), (0, v))], 4):
                    s.line([cx + a_[0], y + a_[1], cx + b_[0], y + b_[1]], fill=ink, width=2)
            else:
                y, x = ya + (yb - ya) * (i + .5) / rows, xa + 5
                while x < xb - 8:
                    n = q.uniform(3, 9)
                    s.rectangle([x, y - 2.2, x + n, y + 2.2], fill=ink)
                    x += n + 3
    board(1177, 211, 1196, 284, '#dc48cc', '#ffe0fa', 7, True)
    board(799, 243, 814, 276, '#e85fc4', '#ffd8f4', 3, True)
    board(925, 207, 953, 268, '#7690bc', '#dfe9f8', 6, False)
    board(1225, 154, 1278, 186, '#6d84b4', '#cfdcf4', 2, False)
    board(1234, 275, 1285, 306, '#6a82ae', '#f2f0ea', 2, False)
    for i in range(14):                                                      # more of them along the other windows
        x = r.uniform(1080, 2000)
        px_, y = x, hor - r.uniform(30, 150)
        s.rectangle([x, y, x + r.choice([12, 16, 40]), y + r.choice([22, 50, 60])], fill=r.choice(['#d8439c', '#6d84b4', '#7d98b4', '#c98a5c', '#8a5ac8']))
    halo = np.asarray(sign.filter(ImageFilter.GaussianBlur(15)), np.float32) / 255
    sharp = np.asarray(sign.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    a = np.asarray(im, np.float32) / 255 + big * .35 + small * .95 + halo * .4
    m = np.clip(sharp.max(2, keepdims=True) * 3, 0, 1)
    a = a * (1 - m) + np.maximum(a, sharp) * m
    mat('city', tex=np.clip(a, 0, 1), rough=1, glow=.67)
    uv = lambda p, n: ((p.x - x0) / (x1 - x0) if p.y > far - .01 else (.03 if p.x < 0 else .97) + (p.y - far) * .004, (p.z - z0) / (z1 - z0))
    v = [(x0, .3, z0), (x0, far, z0), (x1, far, z0), (x1, .3, z0), (x0, .3, z1), (x0, far, z1), (x1, far, z1), (x1, .3, z1)]
    put('city', v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)], mat('city'), uv=uv)


# -- the hall ----------------------------------------------------------------------------------------------------------------

def hall():
    m = mat
    f = box('floor', m('floor'), (BACK - .1, SOUTH - 3.2, -.06), (EAST, 0, 0))
    lay(f, lambda p, n: (p.x - .42, p.y - .13))
    box('ceiling', m('ceiling'), (-.3, SOUTH - .2, TOP), (EAST + .2, .2, TOP + .06))
    # west wall, round the stalls
    box('wall-w', m('boards'), (-.2, SOUTH, 0), (0, ONE[0], TOP), along='y')
    box('wall-w-top', m('boards'), (-.2, ONE[0], LOW - .02), (0, .2, TOP), along='y')
    box('wall-w-n', m('concrete'), (-.2, TWO[1], 0), (0, .2, LOW))
    box('pier', m('concrete'), (-.2, ONE[1], 0), (.07, TWO[0], TOP), .008)
    box('ledge', m('beam'), (0, SOUTH, 3.36), (.16, 0, 3.62), .008)
    box('pier-plinth', m('panel'), (.0, ONE[1] - .01, 0), (.09, TWO[0] + .01, COUNTER - .05), .006)
    box('notice', m('notice'), (.07, -4.98, 1.52), (.078, -4.72, 1.73), .002)
    # the ribbed column in the corner
    c = [box('c', m('concrete'), (0, -.28, 0), (.40, .0, TOP), .012)]
    for i in range(5):
        c.append(box('c', m('concrete'), (.03 + i * .075, -.30, .12), (.065 + i * .075, -.27, 3.36), .006))
    for i in range(3):
        c.append(box('c', m('concrete'), (.39, -.255 + i * .08, .12), (.415, -.22 + i * .08, 3.36), .006))
    join('column', c)
    # north wall and its windows
    allp = PANES + MORE
    box('wall-n-low', m('panel-n'), (0, 0, 0), (EAST, .2, SILL - .05))
    box('wall-n-top', m('beam'), (0, 0, HEAD + .05), (EAST, .2, TOP))
    gaps = [(0, PANES[0][0] - .05), (PANES[-1][1] + .05, MORE[0][0] - .05), (MORE[3][1] + .05, MORE[4][0] - .05), (MORE[-1][1] + .05, EAST)]
    for a, b in gaps:
        box('wall-n', m('concrete'), (a, 0, SILL - .05), (b, .2, HEAD + .05))
    m('rain', tex=drops(), rough=.4, size=(1.2, 1.2), glow=.75)
    fr = []
    for grp in (PANES, MORE[:4], MORE[4:]):
        x0, x1 = grp[0][0] - .05, grp[-1][1] + .05
        fr.append(box('f', m('frame'), (x0 - .06, -.10, SILL - .065), (x1 + .06, .12, SILL - .02), .006))
        fr.append(box('f', m('frame'), (x0, -.03, SILL - .03), (x1, .10, SILL + .005), .004))
        fr.append(box('f', m('frame'), (x0, -.03, HEAD - .005), (x1, .10, HEAD + .05), .004))
        fr.append(box('f', m('frame'), (x0 - .06, -.09, HEAD + .05), (x1 + .06, .02, HEAD + .11), .006))
        edges = [x0] + [q for p in grp for q in p] + [x1]
        for i in range(0, len(edges), 2):
            fr.append(box('f', m('frame'), (edges[i], -.045, SILL), (edges[i + 1], .10, HEAD), .005))
        for a, b in grp:
            put('glass', [(a, .05, SILL), (b, .05, SILL), (b, .05, HEAD), (a, .05, HEAD)], [(0, 1, 2, 3)], m('rain'), uv=lambda p, n: (p.x, p.z))
    join('window-frames', fr)
    # panels under the windows, a heater rail
    pn = []
    x = .45
    while x < EAST - .3:
        b = min(EAST - .1, x + 1.2)
        pn.append(box('p', m('panel-n'), (x, -.02, .14), (b - .04, 0, SILL - .12), .006))
        x = b
    pn.append(box('p', m('dark'), (.4, -.03, 0), (EAST, 0, .1), .004))
    join('panels-n', pn)
    # beams
    bm = [box('b', m('beam'), (x - .07, SOUTH, 3.55), (x + .07, 0, TOP), .006) for x in (2.12, 6.6, 11.1, 15.0)]
    bm += [box('b', m('beam'), (0, y - .07, 3.60), (EAST, y + .07, TOP), .006) for y in (-.95, -4.4, -7.9, -11.4)]
    bm += [tube('b', m('dark'), [(.92, SOUTH, 3.66), (.92, 0, 3.66)], .045, 12), box('b', m('beam'), (9.0, SOUTH, 3.62), (9.45, 0, 3.9), .01)]
    for y in np.arange(-13, 0, 2.2):
        bm.append(box('b', m('dark'), (8.98, y, 3.6), (9.47, y + .04, 3.92)))
    join('beams', bm)
    # south wall with the opening, east wall
    a, b, t = GATE
    box('wall-s-w', m('plaster'), (-.2, SOUTH - .2, 0), (a, SOUTH, TOP))
    box('wall-s-e', m('plaster'), (b, SOUTH - .2, 0), (EAST + .2, SOUTH, TOP))
    box('wall-s-t', m('plaster'), (a, SOUTH - .2, t), (b, SOUTH, TOP))
    box('wall-e', m('plaster'), (EAST, SOUTH - .2, 0), (EAST + .2, .2, TOP))
    sk = [box('s', m('dark'), (0, SOUTH, 0), (a, SOUTH + .02, .1), .004), box('s', m('dark'), (b, SOUTH, 0), (EAST, SOUTH + .02, .1), .004), box('s', m('dark'), (0, SOUTH, 0), (.02, ONE[0], .1), .004)]
    for x0, x1, z0, z1 in ((a - .12, a + .02, 0, t + .12), (b - .02, b + .12, 0, t + .12), (a, b, t - .02, t + .12)):
        sk.append(box('s', m('dark'), (x0, SOUTH - .22, z0), (x1, SOUTH + .05, z1), .008))
    join('skirting', sk)
    way('shopping-mall', ((a + b) / 2, SOUTH, 0), 0, None, (b - a, t))
    # the piece of the mall that shows through the opening
    y0 = SOUTH - 3.2
    box('mall-floor', m('mall-floor'), (a - 1, y0, -.02), (b + 1, SOUTH - .2, .002))
    box('mall-ceiling', m('mall-wall'), (a - 1, y0, 3.3), (b + 1, SOUTH - .2, 3.36))
    put('mall-back', [(b + 1, y0, 0), (a - 1, y0, 0), (a - 1, y0, 3.3), (b + 1, y0, 3.3)], [(0, 1, 2, 3)], m('mall-glow'), uv=lambda p, n: ((b + 1 - p.x) / (b - a + 2), p.z / 3.3))
    for x in (a - 1, b + 1):
        box('mall-side', m('mall-wall'), (x - .1, y0, 0), (x + .1, SOUTH - .2, 3.3))
    for y in (SOUTH - .9, SOUTH - 2.3):
        box('mall-strip', m('strip'), (a - .8, y - .03, 3.285), (b + .8, y + .03, 3.3))


def screen(px, py, x):
    return VIEW.on(px, py, 'x', x)


def neon(name, m, px, r, x=.10, closed=False, step=.02):
    """A glowing tube along the painting's pixels, laid on the sign."""
    return tube(name, mat(m), spline([screen(a, b, x) for a, b in px], step, closed), r, 8, closed=closed)


NUERGI = dict(
    N=[(23, 184), (31, 156), (39, 132), (46, 122), (53, 127), (58, 143), (62, 153), (70, 139), (81, 126), (91, 121), (98, 127), (96, 139), (86, 143), (76, 157), (69, 175), (60, 182), (54, 175), (49, 158), (45, 149), (40, 162), (34, 181), (28, 189)],
    core=[(29, 176), (38, 153), (47, 134), (53, 152), (59, 170), (68, 152), (78, 138), (89, 129)],
    u=[(83, 151), (81, 163), (85, 173), (92, 173), (97, 164), (99, 150), (99, 165), (103, 173)],
    e=[(105, 164), (114, 160), (116, 152), (110, 149), (105, 157), (106, 169), (112, 174), (120, 170)],
    r=[(126, 151), (127, 175), (127, 162), (131, 153), (139, 152)],
    g=[(163, 155), (154, 150), (146, 156), (145, 167), (151, 173), (159, 169), (164, 155), (165, 172), (163, 188), (154, 195), (145, 190), (145, 181), (153, 178)],
    i=[(180, 152), (179, 168), (182, 175), (188, 172)])
AAGO = dict(
    A=[(390, 157), (400, 153), (411, 157), (413, 170), (420, 184), (421, 199), (413, 204), (406, 199), (401, 192), (395, 200), (387, 205), (378, 198), (380, 186), (389, 175)],
    core=[(389, 196), (396, 180), (402, 163), (408, 180), (414, 196)],
    a=[(431, 166), (439, 163), (448, 169), (452, 184), (449, 199), (439, 204), (429, 199), (426, 189), (431, 180), (440, 178), (449, 184)],
    g=[(458, 188), (462, 176), (472, 171), (482, 177), (485, 189), (481, 201), (471, 205), (461, 200)],
    bar=[(459, 213), (471, 212), (485, 215), (484, 222), (471, 221), (460, 220)],
    o=[(490, 193), (494, 180), (503, 175), (512, 183), (515, 196), (511, 209), (502, 213), (493, 206)])


def halo(y0, y1, ground, marks):
    """The board of a sign: dark boards with the tubes' glow on them, drawn from the same lines as the tubes."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1024, 160
    a = np.array(linear_free(ground), np.float32) * (.75 + .5 * noise(w, h, 9, 5, 4, (.4, 6)))[..., None]
    y, x = np.mgrid[:h, :w]
    a *= (.8 + .2 * np.clip(np.minimum(x % 128, 128 - x % 128) / 3, 0, 1))[..., None]
    for pts, colour, wide, blur, k in marks:
        im = Image.new('L', (w, h))
        d = ImageDraw.Draw(im)
        q = [screen(*p, .06) for p in pts]
        d.line([((p.y - y0) / (y1 - y0) * w, (HIGH - p.z) / (HIGH - LOW) * h) for p in q], fill=255, width=wide)
        for b in (blur, blur * 3.2):
            g = np.asarray(im.filter(ImageFilter.GaussianBlur(b)), np.float32) / 255
            a += g[..., None] * np.array(linear_free(colour), np.float32) * k
    return np.clip(a, 0, 1)


def signs():
    m = mat
    red = [(NUERGI[k], '#ff4a44', 9, 7, .34) for k in ('N', 'u', 'e', 'r', 'g', 'i')]
    gold = [(AAGO[k], '#ffb878', 10, 7, .42) for k in ('A', 'a', 'g', 'o', 'bar')]
    for (y0, y1), n, ground, marks in ((ONE, 'one', '#3d2829', red), (TWO, 'two', '#302626', gold)):
        mat('board-' + n, tex=halo(y0, y1, ground, marks), rough=.6, size=1, glow=.8)
        put('sign-' + n, [(.055, y0, LOW), (.055, y1, LOW), (.055, y1, HIGH), (.055, y0, HIGH)], [(0, 1, 2, 3)], m('board-' + n), uv=lambda p, _: ((p.y - y0) / (y1 - y0), (p.z - LOW) / (HIGH - LOW)))
        fr = [box('f', m('dark'), (0, y0, z0), (x, y1, z1), .006) for z0, z1, x in ((LOW - .05, LOW + .035, .11), (HIGH - .035, HIGH + .06, .12))]
        fr += [box('f', m('dark'), (0, a, LOW), (.10, a + .05, HIGH), .006) for a in (y0, y1 - .05)]
        join('sign-frame-' + n, fr)
    t = [neon('n', 'n-pink', NUERGI['N'], .015, closed=True)] + [neon('n', 'n-pink', NUERGI[k], .023) for k in 'uergi']
    p = screen(181, 140, .10)
    t.append(ball('n', m('n-pink'), .032, p, seg=10))
    t.append(neon('n', 'n-core', NUERGI['core'], .03, .075))
    mark(join('neon-nuergi', t), use='lamp', part='neon-nuergi')
    t = [neon('n', 'n-cream', AAGO[k], .031, closed=True) for k in ('A', 'g', 'o', 'bar')] + [neon('n', 'n-cream', AAGO['a'], .031), neon('n', 'n-coral', AAGO['core'], .05, .09)]
    mark(join('neon-aago', t), use='lamp', part='neon-aago')
    # painted letters on the part of the first sign that the painting leaves out
    words('sign-letters', m('g-cream'), 'soups and bowls', .2, (.058, -7.95, (LOW + HIGH) / 2 - .02), (90, 0, 90), .004, FONT)
    # the small white sign in its dark box
    a, b = screen(559, 212, .13), screen(656, 212, .13)
    bx = [box('w', m('dark'), (.05, a.y, LOW + .02), (.13, b.y, HIGH - .06), .012)]
    c, e = screen(568, 206, .135), screen(645, 213, .135)
    w = words('w', m('n-white'), 'omuni', .27, (.133, (c.y + e.y) / 2, (c.z + e.z) / 2 + .005), (90, 0, 90), .008, FONT)
    s = (e.y - c.y) / max(.01, w.dimensions.x)
    w.scale = (s, 1.0, 1)
    bx.append(w)
    join('sign-small', bx)


# -- the stalls --------------------------------------------------------------------------------------------------------------

def thing(m, px0, py0, px1, py1, x, deep, stand=None, r=.004):
    """A box whose front covers these pixels of the painting on the plane x; stand: the height it stands on."""
    p, q = screen(px0, py1, x), screen(px1, py0, x)
    z = p.z if stand is None else stand
    return box('t', mat(m), (x - deep, p.y, z), (x, q.y, max(q.z, z + .02)), r, 1)


def stack(m, px0, py0, px1, py1, x, deep, r):
    """Goods heaped up inside these pixels of the painting, standing on the counter: small cartons, tubs and jars."""
    p, q = screen(px0, py1, x), screen(px1, py0, x)
    out, tones = [], [m, m, m, 'cream', 'white', 'grey', 'tan', 'brown', 'dark']
    z, top = COUNTER, q.z
    while z < top - .015:
        h = min(top - z, r.uniform(.07, .13))
        h = top - z if top - z - h < .05 else h
        y = p.y
        while y < q.y - .01:
            w = r.uniform(.07, .17)
            w = q.y - y if q.y - y - w < .05 else w
            c, k = mat('g-' + r.choice(tones)), h * r.uniform(.86, 1) if z + h >= top - .01 else h
            if r.random() < .2 and w < .15:
                out.append(lathe('t', c, [(0, 0), (w * .44, 0), (w * .46, k * .8), (w * .3, k * .9), (w * .3, k), (0, k)], 14, (x - deep / 2, y + w / 2, z)))
            else:
                j = r.uniform(0, .03)
                out.append(box('t', c, (x - deep + j, y + .003, z), (x - j, y + w - .003, z + k - .002), .004, 1))
            y += w
        z += h
    return out


def flat(m, px0, py0, px1, py1, x):
    p, q = screen(px0, py1, x), screen(px1, py0, x)
    o = put('t', [(x, p.y, p.z), (x, q.y, p.z), (x, q.y, q.z), (x, p.y, q.z)], [(0, 1, 2, 3)], mat(m), uv=lambda c, n: ((c.y - p.y) / (q.y - p.y), (c.z - p.z) / (q.z - p.z)))
    return [o, box('t', mat('dark'), (x - .035, p.y - .015, p.z - .015), (x - .002, q.y + .015, q.z + .015), .003, 1)]


def rack(px0, py0, px1, py1, r):
    """A dark open cupboard on the kitchens' back wall with two rows of jars and boxes in it."""
    p, q = screen(px0, py1, BACK + .3), screen(px1, py0, BACK + .3)
    d, x0, x1 = mat('panel'), BACK, BACK + .3
    out = [box('t', d, (x0, p.y, z), (x1, q.y, z + .015)) for z in (p.z, (p.z + q.z) / 2, q.z)] + [box('t', d, (x0, y, p.z), (x1, y + .015, q.z + .015)) for y in (p.y, q.y - .015)]
    out.append(box('t', mat('dark'), (x0, p.y, p.z), (x0 + .02, q.y, q.z)))
    for z in (p.z + .015, (p.z + q.z) / 2 + .015):
        y = p.y + .03
        while y < q.y - .08:
            w, h = r.uniform(.05, .11), (q.z - p.z) / 2 * r.uniform(.45, .8)
            c = mat('g-' + r.choice(['grey', 'dark', 'brown', 'blue', 'tan', 'white', 'dark']))
            out.append(box('t', c, (x1 - .16, y, z), (x1 - .04, min(q.y - .02, y + w), z + h), .003, 1))
            y += w + r.uniform(.005, .04)
    return out


def cabinet(px0, py0, px1, py1, x, deep, r):
    """A warm glass cabinet with trays of food, on legs."""
    p, q = screen(px0, py1, x), screen(px1, py0, x)
    st, out = mat('hood'), []
    for z in (p.z, q.z - .02):
        out.append(box('t', st, (x - deep, p.y, z), (x, q.y, z + .02), .003, 1))
    for y in (p.y, q.y - .015):
        for a in (x - deep, x - .015):
            out.append(box('t', st, (a, y, .0), (a + .015, y + .015, q.z)))
    out.append(box('t', mat('g-cream'), (x - deep + .01, p.y + .015, p.z + .02), (x - deep + .02, q.y - .015, q.z - .02)))
    for z in (p.z + .02, (p.z + q.z) / 2):
        out.append(box('t', st, (x - deep, p.y + .015, z), (x - .02, q.y - .015, z + .008)))
        y = p.y + .06
        while y < q.y - .05:
            out.append(ball('t', mat('g-' + r.choice(['tan', 'orange', 'cream'])), .035, (x - .1, y, z + .025), (1.4, 1, .7), 10))
            y += .078
    return out


def pots(x, y, z, kind, r):
    m = mat
    if kind == 'cups':
        return [lathe('t', m('g-white'), [(0, 0), (.028, 0), (.038, .1 + .05 * k), (0, .1 + .05 * k)], 12, (x, y + k * .085, z)) for k in range(r.randint(2, 4))]
    if kind == 'bottles':
        return [lathe('t', m(r.choice(['g-red', 'g-orange', 'g-dark', 'g-green'])), [(0, 0), (.03, 0), (.032, .13), (.012, .18), (.012, .21), (0, .21)], 12, (x, y + k * .075, z)) for k in range(r.randint(2, 4))]
    if kind == 'bowls':
        return [lathe('t', m('g-cream'), [(0, 0), (.045, 0), (.085, .045 + k * .014), (.08, .045 + k * .014), (0, .02 + k * .014)], 16, (x, y, z + k * .014)) for k in range(4)]
    return [lathe('t', m('hood'), [(0, 0), (.1, 0), (.1, .14), (.106, .14), (.106, .15), (0, .16), (0, .16)], 20, (x, y, z)), ball('t', m('dark'), .014, (x, y, z + .17), seg=8)]


def stalls():
    m = mat
    r = random.Random(3)
    side0, side1 = ONE[0] - .3, -.30
    # shell of the two kitchens, with a wall between them where the painter cannot see it
    sh = [box('k', m('kitchen'), (BACK - .1, side0, 0), (BACK, side1, 2.5)), box('k', m('kitchen'), (BACK, side0 - .1, 0), (-.2, side0, 2.5)), box('k', m('warm'), (BACK, side1, 0), (-.2, side1 + .1, 2.5), along='z'),
          box('k', m('kitchen'), (BACK, -4.02, 0), (-.92, -3.96, 2.5)), box('k', m('plaster'), (BACK - .1, side0 - .1, 2.5), (-.2, side1 + .1, 2.56))]
    join('kitchen-shell', sh)
    # warm boards on the right of each opening, as in the painting
    w = [box('k', m('warm'), (-.70, ONE[1] - .02, COUNTER), (.0, ONE[1] + .05, LOW + .1), along='z'), box('k', m('dark'), (-.70, ONE[1] - .03, 1.52), (.0, ONE[1], 1.535)),
         box('k', m('warm'), (-1.36, TWO[1] - .02, 0), (.0, TWO[1] + .05, LOW + .1), along='z'), box('k', m('warm'), (-1.40, TWO[1], 0), (-1.36, side1, 2.4), along='z'), box('k', m('dark'), (-1.36, TWO[1] - .03, 1.50), (-.0, TWO[1], 1.515))]
    a = screen(628, 300, -.06)
    w.append(box('k', m('dark'), (-.10, a.y - .025, COUNTER), (-.04, a.y + .025, LOW + .02), .004))
    join('kitchen-boards', w)
    for (y0, y1), n in ((ONE, 'one'), (TWO, 'two')):
        c = [box('c', m('stone'), (-.62, y0, COUNTER - .045), (.075, y1, COUNTER), .008, along='y'), box('c', m('panel'), (-.58, y0, .1), (-.02, y1, COUNTER - .045), along='y'), box('c', m('dark'), (-.55, y0, 0), (-.05, y1, .1))]
        k = round((y1 - y0) / .62)
        for i in range(k):
            s = (y1 - y0) / k
            c.append(box('c', m('panel'), (-.02, y0 + i * s + .015, .13), (.004, y0 + (i + 1) * s - .015, COUNTER - .075), .006, along='y'))
        mark(join('counter-' + n, c), use='order', part='counter-' + n)
        # the working side: benches along the back wall with a shelf over them
        b = [box('c', m('hood'), (BACK, max(y0, side0) if n == 'one' else -3.95, .86), (BACK + .5, y1 + (1.1 if n == 'one' else 0), .9), .005), box('c', m('panel'), (BACK, y0 if n == 'one' else -3.95, .1), (BACK + .47, y1 + (1.1 if n == 'one' else 0), .86))]
        join('bench-' + n, b)
    one, two = [], []
    # stall one, from the painting: lit boards, lamps, dark cupboards, papers, white boxes, goods on the counter
    X = BACK + .04
    one += flat('menu0', -46, 219, 20, 271, X) + flat('menu1', 24, 219, 70, 272, X) + flat('menu2', -112, 219, -50, 271, X) + flat('menu3', -190, 219, -118, 271, X)
    one += rack(74, 235, 119, 274, r) + rack(121, 235, 150, 274, r) + rack(-300, 235, -205, 274, r)
    one += [thing('g-blue', 155, 237, 172, 263, X, .01), thing('g-orange', 173, 232, 197, 263, X, .01), thing('g-grey', 38, 276, 68, 320, X, .02), thing('dark', 74, 280, 128, 332, X, .02)]
    for z in (1.34, 1.60):
        one.append(box('t', m('hood'), (BACK, -8.15, z), (BACK + .28, -3.95, z + .02), .003))
    for px0, py0, px1, py1, c in ((142, 266, 158, 281, 'white'), (160, 264, 176, 281, 'blue'), (178, 265, 195, 281, 'white'), (130, 284, 146, 303, 'cream'), (148, 282, 172, 303, 'green'), (175, 283, 194, 303, 'grey'), (124, 300, 140, 322, 'white'), (142, 306, 166, 322, 'cream'), (170, 305, 194, 322, 'blue'),
                                  (0, 287, 14, 306, 'white'), (16, 289, 32, 306, 'grey'), (-60, 285, -30, 306, 'cream'), (-26, 290, -6, 306, 'red'), (-100, 280, -70, 306, 'blue')):
        one.append(thing('g-' + c, px0, py0, px1, py1, BACK + .24, .18))
    Y = -.10
    for px0, py0, px1, c in ((-40, 330, -14, 'white'), (-10, 308, 9, 'red'), (11, 318, 22, 'cream'), (20, 341, 50, 'cream'), (52, 336, 74, 'white'), (60, 306, 92, 'cream'), (78, 322, 124, 'red'), (78, 341, 107, 'brown'), (111, 317, 122, 'cream'), (116, 341, 146, 'dark'), (126, 330, 150, 'white'),
                             (150, 340, 170, 'brown'), (162, 324, 183, 'cream'), (184, 330, 230, 'brown'), (195, 311, 213, 'white')):
        back = py0 < 326 and c != 'brown'
        one += stack(c, px0, py0, px1, 358, Y - (.24 if back else 0), .2, r)
    one += [lathe('t', m('dark'), [(0, 0), (.09, 0), (.09, .03), (.06, .05), (.07, .2), (.05, .33), (.02, .36), (0, .36)], 16, (-.38, screen(34, 330, -.38).y, COUNTER))]
    # stall two
    two += flat('menu3', 300, 233, 345, 268, X) + flat('menu1', 348, 234, 391, 269, X) + flat('menu-dim', 394, 234, 430, 270, X) + flat('menu-dim', 434, 235, 470, 270, X) + flat('menu2', 526, 253, 565, 283, BACK + .32)
    two += flat('poster', 350, 284, 386, 322, X) + flat('poster', 477, 266, 504, 285, X)
    two += [thing('g-red', 526, 240, 562, 249, BACK + .32, .05), thing('hood', 425, 283, 474, 299, BACK + .3, .28), thing('dark', 430, 301, 480, 332, BACK + .42, .4), thing('dark', 508, 240, 512, 290, X, .02), thing('warm', 420, 286, 423, 348, X, .02)]
    two += cabinet(482, 287, 531, 321, -.95, .32, r)
    for z in (1.40,):
        two.append(box('t', m('hood'), (BACK, -3.95, z), (BACK + .28, -1.7, z + .02), .003))
    for px0, py0, px1, py1, c in ((392, 286, 406, 300, 'blue'), (408, 284, 420, 300, 'white'), (534, 300, 552, 313, 'dark'), (554, 303, 566, 313, 'grey')):
        two.append(thing('g-' + c, px0, py0, px1, py1, BACK + .24, .18))
    for px0, py0, px1, c in ((322, 338, 334, 'tan'), (336, 334, 348, 'cream'), (350, 335, 364, 'red'), (364, 326, 384, 'blue'), (374, 338, 390, 'white'), (391, 329, 424, 'brown'), (430, 336, 452, 'grey'), (454, 332, 474, 'dark'), (478, 331, 505, 'cream'), (508, 326, 528, 'white'), (530, 322, 552, 'cream'),
                             (554, 320, 580, 'white'), (583, 318, 604, 'grey'), (606, 326, 622, 'tan'), (632, 328, 667, 'brown')):
        back = py0 < 328
        two += stack(c, px0, py0, px1, 349, Y - (.24 if back else 0), .2, r)
    # more goods for those who walk up to the counter
    for obs, y0, y1, shelf in ((one, -8.8, -5.4, (1.36, 1.62)), (two, -3.9, -1.8, (1.42,))):
        y = y0
        while y < y1:
            k = r.choice(['cups', 'bottles', 'bowls', 'pan', 'cups', 'bottles'])
            obs += pots(BACK + r.uniform(.2, .34), y, .9, k, r)
            y += r.uniform(.34, .5)
        y = y0
        while y < y1:
            obs += pots(-.52, y, COUNTER, r.choice(['cups', 'bowls', 'bottles']), r)
            y += r.uniform(.5, .8)
    # a cold cupboard of bottles at the far end, and jars on the long shelf
    fx, y0, y1 = BACK + .62, -9.2, -8.3
    one += [box('t', m('dark'), (BACK, y0, 0), (fx - .5, y1, 1.98), .006), box('t', m('g-cream'), (fx - .5, y0 + .05, .15), (fx - .49, y1 - .05, 1.8))]
    one += [box('t', m('dark'), (fx - .5, a, 0), (fx, a + .05, 1.98), .006) for a in (y0, y1 - .05)] + [box('t', m('dark'), (fx - .5, y0, a), (fx, y1, b), .006) for a, b in ((0, .15), (1.8, 1.98))]
    for z in (.15, .55, .95, 1.35):
        one.append(box('t', m('hood'), (fx - .49, y0 + .05, z), (fx - .03, y1 - .05, z + .012)))
        for k in range(10):
            one.append(lathe('t', m('g-' + ('red', 'orange', 'green', 'blue')[int(z * 5 + k // 3) % 4]), [(0, 0), (.032, 0), (.032, .17), (.012, .22), (.012, .26), (0, .26)], 10, (fx - .1, y0 + .1 + k * .078, z + .012)))
    y = -8.1
    while y < -7.45:
        one += pots(BACK + .15, y, 1.62, r.choice(['bowls', 'cups', 'bottles']), r) + pots(BACK + .15, y, 1.36, r.choice(['bowls', 'cups']), r)
        y += .33
    # tills, facing the kitchen
    for obs, y in ((one, -7.6), (two, -3.62)):
        obs += [box('t', m('dark'), (-.42, y, COUNTER), (-.2, y + .3, COUNTER + .1), .008), box('t', m('dark'), (-.02, -.15, -.1), (0, .15, .1), .006, at=(-.33, y + .15, COUNTER + .22), turn=(0, 14, 0))]
    # small round lamps under the kitchens' ceiling
    lit = []
    for obs, px, py, x in ((one, 98, 219, -.75), (one, 149, 223, -.75), (one, 20, 214, -.75), (one, -90, 214, -.75), (two, 372, 226, -.75), (two, 480, 233, -.75)):
        p = screen(px, py, x)
        lit.append(lathe('d', m('disc'), [(0, 0), (.13, 0)], 24, (p.x, p.y, p.z - .012), (180, 0, 0)))
        obs += [lathe('t', m('hood'), [(0, -.008), (.14, -.008), (.14, .02), (.02, .035), (0, .035)], 24, p), tube('t', m('dark'), [p, (p.x, p.y, 2.5)], .008, 6)]
    join('kitchen-lamps', lit)
    join('stall-one', one)
    join('stall-two', two)


# -- tables and chairs ----------------------------------------------------------------------------------------------------------

CORNER = (0, .3, .6, .9, 1.25, 1.571)                                        # the steps round a corner of its back


def chair():
    """One chair, facing north, its middle on the origin."""
    st = mat('steel')
    ps = []
    for s in (-1, 1):
        ps.append(tube('c', st, [(s * .235, .235, 0), (s * .19, .185, .425)], [.0155, .0185], 4, smooth=False))
        ps.append(tube('c', st, [(s * .235, -.255, 0), (s * .188, -.195, .40), (s * .182, -.193, .48), (s * .163, -.232, .70), (s * .160, -.238, .775)], [.0155, .019, .019, .016, .014], 4, smooth=False))
        ps.append(box('c', st, (s * .176, -.2, .395), (s * .2, .19, .42)))
        ps.append(ball('c', st, .0165, (s * .160, -.238, .776), seg=8))
    ps += [box('c', st, (-.19, .172, .395), (.19, .196, .42)), box('c', st, (-.19, -.208, .395), (.19, -.184, .42))]
    pad = cushion('c', mat('seat'), (.425, .415, .052), .42, at=(0, .0, .444), n=9, sharp=.07, crease=.0015)
    ps.append(pad)
    # the plywood back: rounded corners, bent round the sitter
    W_, z0, z1, rad, t = .215, .605, .815, .062, .013
    zs = [z0 + rad * (1 - math.cos(a)) for a in CORNER] + [z1 - rad * (1 - math.cos(a)) for a in CORNER[::-1]]
    half = [W_ - rad * (1 - math.sin(a)) for a in CORNER] + [W_ - rad * (1 - math.sin(a)) for a in CORNER[::-1]]
    nu, v, f, ids = 10, [], [], []
    for side in (0, 1):
        for z, hw in zip(zs, half):
            for i in range(nu + 1):
                x = (i / nu * 2 - 1) * hw
                y = -.222 + .038 * (x / W_) ** 2 - (z - z0) * .16 + (t if side else 0)
                v.append((x, y, z))
    nv = len(zs)
    ix = lambda s, j, i: s * nv * (nu + 1) + j * (nu + 1) + i
    for j in range(nv - 1):
        for i in range(nu):
            f.append((ix(0, j, i), ix(0, j, i + 1), ix(0, j + 1, i + 1), ix(0, j + 1, i)))
            f.append((ix(1, j, i), ix(1, j + 1, i), ix(1, j + 1, i + 1), ix(1, j, i + 1)))
    n = len(f)
    ring = [(0, i) for i in range(nu)] + [(j, nu) for j in range(nv - 1)] + [(nv - 1, i) for i in range(nu, 0, -1)] + [(j, 0) for j in range(nv - 1, 0, -1)]
    for (j, i), (k, l) in zip(ring, ring[1:] + ring[:1]):
        f.append((ix(1, j, i), ix(1, k, l), ix(0, k, l), ix(0, j, i)))
    b = put('c', v, f, mat('ply'), auto=50)
    b.data.materials.append(mat('ply-edge'))
    for p in list(b.data.polygons)[n:]:
        p.material_index = 1
    ps.append(b)
    return join('chair', ps)


def table(name, x, y, turn, w, d):
    m = mat
    top = .74
    a, b, e, r = w / 2, d / 2, .045, .012
    out = lambda k: [(sx * (a - k - (r if i else 0)), sy * (b - k - (0 if i else r))) for sx, sy, o in ((1, -1, 0), (1, 1, 1), (-1, 1, 0), (-1, -1, 1)) for i in ((1, 0) if not o else (0, 1))]
    ps = [box('t', m('steel'), (-.042, -.042, .012), (.042, .042, top - e), .004, 1)]
    ps += [slab('t', m('table'), out(.007), .004, at=(0, 0, top - .0035), side=m('rim')), slab('t', m('rim'), out(.0), .009, .002, at=(0, 0, top - .009)), slab('t', m('edge'), out(.002), e - .009, at=(0, 0, top - e))]
    lay(ps[1], along='y')
    ps.append(box('t', m('steel'), (-.225, -.225, 0), (.225, .225, .012), .004, 1))
    t = join(name, ps)
    t.location, t.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
    return mark(t, use='table', part=name, top=top)


def furniture():
    for i, q in enumerate(SEEN + REST + [(14.62, y, 0, .8, .9) for y in BENCH]):
        table(f'table-{i}', *q)
    one = chair()
    more = list(CHAIRS)
    r = random.Random(11)
    for x, y, a, w, d in REST:
        for dx, dy, f in ((-.27, -.62, 0), (.27, -.62, 0), (-.27, .62, 180), (.27, .62, 180)):
            if r.random() < .78:
                more.append((x + dx + r.uniform(-.04, .04), y + dy + r.uniform(-.1, .06) * (1 if dy > 0 else 1), f + r.uniform(-9, 9)))
    for y in BENCH:
        more.append((13.98, y + r.uniform(-.05, .05), 90 + r.uniform(-8, 8)))
    for i, (x, y, f) in enumerate(more):
        o = one if i == 0 else bpy.data.objects.new('chair', one.data)
        if i:
            bpy.context.scene.collection.objects.link(o)
        o.name = f'chair-{i}'
        o.location, o.rotation_euler = (x, y, 0), (0, 0, -math.radians(f))
        mark(o, use='sit', part=f'chair-{i}', seats=[[round(x, 2), round(y, 2), .47]], face=round(f) % 360)


# -- lamps -----------------------------------------------------------------------------------------------------------------------

def lamps():
    m = mat
    a, b = VIEW.away(451, 50, 7.4), VIEW.away(583, 134, 9.4)
    spots = [(a, .145), (b, .127)]
    for x, y in ((8.9, -2.0), (11.4, -4.6), (13.6, -2.1), (9.4, -7.3), (11.9, -7.2), (1.9, -10.6), (4.4, -11.2), (14.3, -4.5), (14.3, -8.4), (7.2, -12.4)):
        spots.append((Vector((x, y, 2.72)), .16))
    ps, bl = [], []
    for p, r_ in spots:
        s = lathe('l', m('steel'), [(.022, .16), (.026, .10), (.05, .085), (.62 * r_, .06), (r_, 0)], 28, p)
        ps.append(lathe('l', m('shade-in'), [(0, .06), (.04, .058), (.6 * r_, .045), (r_ - .002, 0)], 28, p))
        ps += [s, tube('l', m('steel'), [(p.x, p.y, p.z + .15), (p.x, p.y, 3.95)], .0065, 6), lathe('l', m('steel'), [(0, 0), (.05, 0), (.05, .02), (0, .02)], 16, (p.x, p.y, 3.93))]
        bl.append(ball('bulb', m('bulb'), .036, p + Vector((0, 0, .018)), (1, 1, .8), 12))
        spot(p + Vector((0, 0, -.02)), p + Vector((0, 0, -2)), 26 if p.x < 3 and p.y > -9 else 75, '#ffcba4', 128, .8, .04, 'pendant')
        point(p + Vector((0, 0, -.03)), 2.2, '#ffc48e', .03, 'pendant-soft')
    # the little ceiling light in front of the corner
    p = VIEW.away(721, 45, 9.9)
    ps += [lathe('l', m('steel'), [(.0, .10), (.085, .10), (.095, 0), (.085, 0), (0, .02)], 24, p), tube('l', m('steel'), [(p.x, p.y, p.z + .1), (p.x, p.y, 3.95)], .01, 6)]
    bl.append(ball('bulb', m('bulb'), .06, p + Vector((0, 0, .015)), (1, 1, .45), 12))
    spot(p + Vector((0, 0, -.03)), p + Vector((-1.0, 1.5, -1.6)), 60, '#ffcfae', 130, .8, .05, 'corner')
    join('pendants', ps)
    mark(join('pendant-bulbs', bl), use='lamp', part='pendants')


# -- behind the painter ------------------------------------------------------------------------------------------------------------

def behind():
    m = mat
    # the third stall, closed for the night
    a, b, y = 1.2, 5.6, SOUTH
    ps = [box('c', m('stone'), (a, y, COUNTER - .045), (b, y + .34, COUNTER), .008), box('c', m('panel'), (a + .03, y, 0), (b - .03, y + .28, COUNTER - .045)), box('c', m('dark'), (a - .1, y, 0), (a, y + .36, 2.75), .008), box('c', m('dark'), (b, y, 0), (b + .1, y + .36, 2.75), .008),
          box('c', m('dark'), (a, y, 2.1), (b, y + .36, 2.75), .008), box('c', m('panel'), (a + .15, y + .3, 2.2), (b - .15, y + .375, 2.65), .006), box('c', m('dark'), (a, y, COUNTER), (b, y + .02, 2.1))]
    for i in range(6):
        w = (b - a - .06) / 6
        ps.append(box('c', m('panel'), (a + .03 + i * w + .015, y + .28, .12), (a + .03 + (i + 1) * w - .015, y + .30, COUNTER - .08), .006))
    n = 24                                                                   # the shutter's ribs
    v, f = [], []
    for i in range(n * 4 + 1):
        z = COUNTER + .004 + i / (n * 4) * (2.1 - COUNTER)
        q = y + .10 + .012 * abs(math.sin(i / 4 * math.pi)) ** .6
        v += [(a, q, z), (b, q, z)]
        if i:
            f.append((2 * i, 2 * i + 1, 2 * i - 1, 2 * i - 2))
    ps.append(put('c', v, f, m('shutter'), smooth=True))
    ps += [box('c', m('hood'), (a, y + .085, COUNTER), (b, y + .13, COUNTER + .05), .006), box('c', m('hood'), (3.32, y + .13, COUNTER + .012), (3.48, y + .15, COUNTER + .035), .004)]
    ps.append(words('c', m('n-off'), 'Pilomi', .36, (3.4, y + .385, 2.43), (90, 0, 180), .012, FONT))
    join('stall-three', ps)
    # bins with a shelf for trays, beside the opening
    bs = []
    for i, c in enumerate(('g-green', 'g-blue', 'g-dark')):
        x = 6.35 + i * .62
        bs += [box('b', m('slats'), (x, y + .02, .05), (x + .6, y + .56, 1.12), .008, along='z'), box('b', m('dark'), (x + .1, y + .55, .72), (x + .5, y + .565, .94), .01), box('b', m(c), (x + .16, y + .56, .98), (x + .44, y + .568, 1.04), .003), box('b', m('dark'), (x + .02, y + .04, 0), (x + .58, y + .53, .05))]
    bs.append(box('b', m('steel'), (6.33, y + .01, 1.12), (8.21, y + .59, 1.15), .006))
    for k in range(9):
        bs.append(box('b', m('g-brown' if k % 3 else 'g-dark'), (6.45 + .004 * (k % 2), y + .1, 1.15 + k * .014), (6.9 + .004 * (k % 2), y + .46, 1.161 + k * .014), .005, 1))
    mark(join('bins', bs), use='bin', part='bins')
    # the long bench on the east wall, its slatted back, prints and wall lights
    x = EAST
    bn = [box('b', m('slats'), (x - .56, -10.2, .08), (x - .02, -2.7, .36), .006, along='y'), box('b', m('dark'), (x - .5, -10.15, 0), (x - .02, -2.75, .08))]
    for i in range(5):
        y0 = -10.2 + i * 1.5
        bn += [cushion('b', m('bench'), (.54, 1.49, .12), .3, at=(x - .30, y0 + .75, .41), n=10, sharp=.04, crease=.002), cushion('b', m('bench'), (.42, 1.49, .1), .3, at=(x - .085, y0 + .75, .72), turn=(0, 84, 0), n=10, sharp=.04, crease=.002)]
    mark(join('bench', bn), use='sit', part='bench', seats=[[EAST - .3, y_, .47] for y_ in BENCH], face=270)
    sl = [box('s', m('slats'), (x - .02, SOUTH, .98), (x, 0, 1.06), .004, along='y')]
    yy = SOUTH + .05
    while yy < -.1:
        sl.append(box('s', m('slats'), (x - .022, yy, 0), (x, yy + .07, .98), along='z'))
        yy += .1
    join('slats', sl)
    pc = []
    for i, yy in enumerate((-3.4, -5.0, -7.3, -8.9, -11.8)):
        q = f'print{i % 2}'
        pc += [box('p', m('dark'), (x - .035, yy - .37, 1.45), (x, yy + .37, 2.5), .006), put('p', [(x - .037, yy + .33, 1.49), (x - .037, yy - .33, 1.49), (x - .037, yy - .33, 2.46), (x - .037, yy + .33, 2.46)], [(0, 1, 2, 3)], m(q), uv=lambda c, n, yy=yy: ((yy + .33 - c.y) / .66, (c.z - 1.49) / .97))]
    for x_ in (6.8, 7.75):                                                    # two over the bins
        pc += [box('p', m('dark'), (x_ - .37, SOUTH, 1.5), (x_ + .37, SOUTH + .035, 2.55), .006), put('p', [(x_ + .33, SOUTH + .037, 1.54), (x_ - .33, SOUTH + .037, 1.54), (x_ - .33, SOUTH + .037, 2.51), (x_ + .33, SOUTH + .037, 2.51)], [(0, 1, 2, 3)], m('print1' if x_ < 7 else 'print0'), uv=lambda c, n, x_=x_: ((x_ + .33 - c.x) / .66, (c.z - 1.54) / .97))]
    join('prints', pc)
    # planters either side of the opening, and one by the windows
    r = random.Random(9)
    for k, (px, py) in enumerate(((8.42, -13.55), (13.75, -13.5), (15.5, -.5), (.45, -13.5))):
        pl = [box('p', m('concrete'), (px - .2, py - .2, 0), (px + .2, py + .2, .5), .015), box('p', m('earth'), (px - .18, py - .18, .5), (px + .18, py + .18, .505))]
        v, f = [], []
        for i in range(46):
            q, up = r.uniform(0, math.tau), r.uniform(.5, 1.35)
            ln, o = r.uniform(.5, .85), Vector((math.cos(q), math.sin(q), 0))
            side = Vector((-math.sin(q), math.cos(q), 0))
            s = len(v)
            for t in range(6):
                u = t / 5
                c = Vector((px, py, .5)) + o * (.05 + ln * .42 * u ** 1.4) + Vector((0, 0, up * u - .28 * u ** 3))
                wd = .026 * math.sin(math.pi * min(1, u * .93 + .06)) ** .7
                v += [c - side * wd, c + side * wd]
                if t:
                    f.append((s + 2 * t - 2, s + 2 * t - 1, s + 2 * t + 1, s + 2 * t))
        pl.append(put('p', v, f, m('leaf'), smooth=True))
        join(f'planter-{k}', pl)
    # the west wall south of the stalls: a board of notices and a stand with sauces and napkins
    nb = [box('n', m('dark'), (0, -12.1, 1.15), (.03, -10.3, 2.25), .006)]
    for i in range(11):
        yy, zz = -12.0 + (i % 6) * .285, 1.24 + (i // 6) * .5
        nb.append(box('n', m('g-' + r.choice(['cream', 'white', 'tan', 'red', 'blue'])), (.03, yy, zz), (.034, yy + r.uniform(.17, .24), zz + r.uniform(.28, .42))))
    join('notices', nb)
    st = [box('s', m('slats'), (.02, -10.0, 0), (.5, -9.25, .92), .006, along='z'), box('s', m('stone'), (0, -10.03, .92), (.53, -9.22, .95), .006)]
    for i in range(3):
        st += pots(.2 + .1 * i, -9.95 + i * .24, .95, ('bottles', 'cups', 'bottles')[i], r)
    join('stand', st)


def soft(o, shine=0):
    """Take a lamp's own shape out of the reflections; shine: the part of its power that stays in them, as a second lamp."""
    if shine:
        c = bpy.data.objects.new(o.name + '-shine', o.data.copy())
        c.rotation_euler = o.rotation_euler
        c.location = o.location + o.rotation_euler.to_matrix() @ Vector((0, 0, -.03))           # just in front, or the first hides it
        c.data.energy = o.data.energy * shine
        bpy.context.scene.collection.objects.link(c)
        o.data.energy *= 1 - shine
    o.visible_glossy = False
    return o


def lights():
    # the night through the glass
    soft(area((3.0, .4, 2.1), (3.6, -5, .3), (5.2, 2.4), 380, '#a08cc8', 'window-a'))
    soft(area((9.4, .4, 2.1), (9.0, -5, .3), (5.4, 2.4), 300, '#a08cc8', 'window-b'))
    soft(area((14.0, .4, 2.1), (13.0, -5, .3), (2.5, 2.4), 120, '#a08cc8', 'window-c'))
    soft(area((5.3, .4, 1.6), (6.5, -6, .5), (.6, 1.2), 26, '#e070d0', 'neon-out'), .10)
    for x, w, p in ((3.0, 5.2, 50), (9.4, 5.4, 40), (14.0, 2.5, 18)):         # its sheen on tables and floor, low, so that it lies on the far ones
        area((x, .36, 1.3), (x, -5, 1.0), (w, 1.0), p, '#a08cd0', 'window-sheen').visible_diffuse = False
    # the kitchens, and what they throw into the hall
    for y0, y1, n in ((ONE[0], -4.1, 'one'), (-3.9, TWO[1], 'two')):
        soft(area((-.9, (y0 + y1) / 2, 2.42), (-.9, (y0 + y1) / 2, 0), (.9, y1 - y0), 90, '#ffd2aa', 'kitchen-' + n))
    for y0, y1, n in ((*ONE, 'one'), (*TWO, 'two')):
        soft(area((.02, (y0 + y1) / 2, 1.42), (4, (y0 + y1) / 2, .6), (y1 - y0, .85), 72, '#ffc4a8', 'spill-' + n), .10)
    for px, py in ((45, 155), (90, 150), (155, 170)):
        point(screen(px, py, .32), .9, '#ff6a62', .08, 'neon-pink')
    area((.16, -6.35, 2.12), (4, -7.5, .8), (1.2, .36), 7, '#ff8f84', 'neon-sheen').visible_diffuse = False
    for px, py in ((400, 180), (470, 190)):
        point(screen(px, py, .32), 3, '#ffbf80', .08, 'neon-cream')
    # the mall
    soft(area((11, SOUTH - .3, 2.7), (11, SOUTH + 4, 0), (4.2, .8), 70, '#d9b8e0', 'mall'), .15)
    # the dim light that fills the hall: down from the ceiling, and a little onto the ceiling
    soft(area((8, -7, 3.40), (8, -7, 0), (15.6, 13.6), 2300, '#a8a4ac', 'fill'))
    soft(area((8, -7, 3.42), (8, -7, 5), (15.6, 13.6), 260, '#a8a0a4', 'fill-up'))
    sky('#45414e', .15)


def build():
    start()
    surfaces()
    city()
    hall()
    signs()
    stalls()
    furniture()
    lamps()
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
