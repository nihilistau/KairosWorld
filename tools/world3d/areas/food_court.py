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
    mat('floor', tex=p, height=h, depth=1.0, rough=.2, size=2, coat=.15)
    worn('floor', .13, .3, noise(512, 512, 4, 72, 4))
    p, h = cladding()
    mat('boards', tex=p, height=h, depth=.5, rough=.66, size=(3.4, 3.4))
    mat('concrete', '#3d3e47', .8, tex=soft, height=noise(512, 512, 50, 4, 3), depth=.5, size=2.4)
    p, h = plaster()
    mat('plaster', tex=p, height=h, depth=1.4, rough=.8, size=(2.4, 2.4))
    mat('ceiling', '#45434a', .95, tex=soft, size=3)
    mat('beam', '#454650', .55, tex=soft, size=2)
    mat('frame', '#383a4c', .4)
    mat('frame-lip', '#7e7fae', .4, glow=.03)
    mat('dark', '#1d1d24', .5, metal=.2)
    mat('panel', '#443f42', .55, tex=soft, size=1.6)
    mat('panel-n', '#474a5c', .6, tex=soft, size=1.6)
    n = noise(1024, 1024, 60, 6, 3)
    mat('stone', '#857367', .35, tex=.5 + (n - .5) * .12 + np.clip((noise(1024, 1024, 220, 7, 1) - .72) * 1.2, 0, 1) - np.clip((noise(1024, 1024, 190, 8, 1) - .74) * 1.4, 0, 1), size=.9)
    p, h = brushed('#2b2324', '#463837', 9, 1.2)
    mat('table', tex=p, height=h, depth=.22, rough=.27, size=(1.5, .75))
    worn('table', .24, .29, noise(512, 256, 7, 71, 4, (3, .7)))
    mat('rim', '#c2ab9a', .26, metal=.3)
    mat('edge', '#3d3534', .4)
    mat('steel', '#2a2b35', .5, metal=.55)
    p, h = brushed('#2b2422', '#3f332d', 12)
    mat('ply', tex=p, rough=.36, size=(.7, .35), coat=.2)
    mat('ply-edge', '#94775f', .38)
    mat('bolt', '#55504f', .35, metal=.4)
    mat('seat', '#262121', .36, tex=.5 + (noise(256, 256, 6, 14, 3) - .5) * .25, height=noise(256, 256, 60, 15, 2), depth=.4, size=.5)
    for n, ior in (('table', 1.85), ('rim', 1.8), ('seat', 1.6), ('ply', 1.6)):    # satin varnish gives back more of the lights than bare wood
        MATS[n].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = ior
    # the stalls
    p, h = brushed('#6a5c52', '#8b7868', 21)
    mat('warm', tex=p, rough=.55, size=(1.4, .7))
    p, h = glazed()
    mat('kitchen', tex=p, height=h, depth=1.2, rough=.3, size=(1.2, 1.2))
    mat('hood', '#a29e9e', .3, metal=.6)
    mat('oven', '#ffa04c', glow=1.5)
    mat('jar', '#a9a096', .12, coat=.5)
    for n, c in GOODS.items():
        mat('g-' + n, c, .6, tex=.5 + (noise(128, 128, 5, 60, 2) - .5) * .12, size=.6)
    mat('tray', '#8a6a55', .4)
    mat('paper-bag', '#a98457', .8, tex=soft, size=.5)
    mat('disc', '#ffe2b8', glow=7)
    mat('bulb', '#ffd2ac', glow=16)
    mat('shade-in', '#ffc9a0', .5, glow=2.6)
    mat('shade', '#4a4650', .45, metal=.3)
    mat('n-pink', '#ff9a90', glow=4.6)
    mat('n-red', '#ff3b38', glow=2.4)
    mat('n-amber', '#ffae58', glow=2.2)
    mat('n-core', '#e8190f', glow=.55)
    mat('n-cream', '#ffe2b4', glow=4.6)
    mat('n-coral', '#f0401c', glow=.6)
    mat('n-white', '#ffe3cc', glow=2.6)
    mat('n-off', '#77707a', .3)
    mat('notice', '#4a2c2c', .7)
    for i in range(4):
        mat(f'menu{i}', tex=menu(i) * np.float32([1, .82, .66]), rough=.6, size=1, glow=2.5)
    mat('menu-dim', tex=menu(9) * np.float32([.66, .42, .38]), rough=.6, size=1, glow=.5)
    mat('poster', tex=menu(5) * np.float32([.95, .8, .66]), rough=.7, size=1, glow=.45)
    # behind the painter
    mat('shutter', '#5b5a63', .45, metal=.5, tex=soft, size=2)
    p, h = brushed('#33261f', '#5a4335', 31, 1.5)
    mat('slats', tex=p, height=h, depth=.4, rough=.42, size=(1.6, .8))
    mat('bench', '#4a2f33', .5, tex=soft, height=noise(256, 256, 60, 15, 2), depth=.4, size=.8)
    mat('print0', tex=printed(0), rough=.6, size=1)
    for i in range(1, 7):
        mat(f'print{i}', tex=printed(i), rough=.6, size=1)
    p, h = tiles()
    mat('mall-floor', tex=np.clip(p * 1.35, 0, 1), height=h, depth=1, rough=.2, size=2)
    p, h = plaster()
    mat('mall-wall', tex=np.clip(p * 1.2, 0, 1), height=h, depth=1.2, rough=.8, size=(2.4, 2.4))
    mat('mall-glow', tex=shopfront(), rough=1, size=1, glow=.6)
    mat('door', '#3a3840', .45, tex=soft, size=1.1)
    mat('halo', tex=glimmer(), rough=1, size=1, glow=1)
    mat('strip', '#a884ff', glow=5)
    mat('leaf', '#2f4c39', .4, coat=.3)
    mat('leaf-2', '#4c6a48', .4, coat=.3)
    mat('earth', '#241c19', .95)


def worn(name, low, high, a):
    """Give a surface a shine that comes and goes: the grey picture a runs from low to high roughness."""
    m = MATS[name]
    t = m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image = image(name + '-r', low + (high - low) * np.clip((a - .3) * 2.5, 0, 1), data=True)
    m.node_tree.links.new(t.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Roughness'])


def brushed(dark, light, seed, strong=1):
    """Dark wood under satin varnish: faint, fine, straight grain. Returns (picture, height)."""
    w, h = 1024, 512
    fine = noise(w, h, 170, seed, 2, (24, 1))
    wave = noise(w, h, 8, seed + 1, 3, (5, 1))
    t = np.clip(.5 + ((fine - .5) * .55 + (wave - .5) * .7) * strong, 0, 1)
    return mix(dark, light, t), .5 + (fine - .5) * .5


def cladding():
    """Long dark wall panels, six to a picture's height: one calm surface with faint seams. Returns (picture, height)."""
    n, r = 1024, np.random.default_rng(3)
    k = n // 6 + 1
    y, x = np.mgrid[:n, :n]
    row = y // k
    cut = r.integers(0, n, 6)[row]
    a, b = (x - cut) % (n // 2), y % k
    tone = r.uniform(.97, 1.03, (6, 2))[row, ((x - cut) % n) // (n // 2)]
    line = np.clip(np.minimum(np.minimum(a, n // 2 - 1 - a), b) / 2, 0, 1)
    grain = noise(n, n, 170, 4, 2, (24, 1))
    p = mix('#36343a', '#403d43', np.clip(.5 + (noise(n, n, 5, 5, 4) - .5) * .9 + (grain - .5) * .4, 0, 1)) * tone[..., None]
    return np.float32(p * (.72 + .28 * line)[..., None]), np.float32(line * .7 + grain * .2)


def glimmer():
    """A soft round glow, nothing at its edge."""
    y, x = np.mgrid[-1:1:128j, -1:1:128j]
    d = np.clip(1 - np.hypot(x, y), 0, 1)
    a = np.empty((128, 128, 4), np.float32)
    a[..., :3] = linear_free('#ffc6a2')
    a[..., 3] = d ** 2.6 * .2
    return a


def plaster():
    """Cast wall panels 1.2 m wide and .8 m high: fine sand, thin joints, four plugged holes in each."""
    n = 1024
    y, x = np.mgrid[:n, :n]
    kx, ky = n // 2, n // 3
    a, b = x % kx, y % ky
    e = np.minimum(np.minimum(a, kx - 1 - a), np.minimum(b, ky - 1 - b))
    line = np.clip((e - .5) / 2, 0, 1)
    hole = np.minimum(np.hypot(np.minimum(a, kx - a) - 60, np.minimum(b, ky - b) - 60) / 7, 1.4)
    hole = np.clip((hole - .7) / .5, 0, 1)
    tone = np.random.default_rng(8).uniform(.93, 1.07, (4, 2))[np.minimum(y // ky, 3), x // kx]
    sand, pit = noise(n, n, 160, 81, 2), np.clip((noise(n, n, 110, 82, 1) - .86) * 8, 0, 1)
    p = mix('#474346', '#565154', np.clip(.5 + (noise(n, n, 7, 83, 4) - .5) * .7 + (sand - .5) * .5, 0, 1)) * tone[..., None]
    return np.float32(p * (.55 + .45 * line)[..., None] * (.6 + .4 * hole)[..., None] * (1 - .16 * pit)[..., None]), np.float32(line * .5 + hole * .3 + sand * .16 - pit * .15)


def glazed():
    """Small cream tiles on the kitchens' walls, a dozen to the picture, laid like bricks."""
    n, k = 768, 64
    y, x = np.mgrid[:n, :n]
    x = x + (y // k % 2) * k
    a, b = x % (2 * k), y % k
    e = np.minimum(np.minimum(a, 2 * k - 1 - a), np.minimum(b, k - 1 - b))
    line = np.clip((e - 1) / 3, 0, 1)
    tone = np.random.default_rng(4).uniform(.86, 1.08, (12, 7))[y // k, x // (2 * k) % 6]
    p = mix('#8e7863', '#a48c74', noise(n, n, 5, 55, 3)) * tone[..., None]
    return np.float32(p * (.5 + .5 * line)[..., None]), np.float32(line)


GOODS = {'cream': '#c8a986', 'white': '#c0ae9a', 'red': '#8c3a33', 'orange': '#c4683c', 'dark': '#2c2629', 'brown': '#5a3b30', 'blue': '#7c8a94', 'grey': '#746a66', 'green': '#5d6a56', 'tan': '#a37e5e', 'pink': '#a86a60'}


def tiles():
    """Four by four big grey floor tiles, half a metre each, no two quite alike."""
    n, r = 1024, np.random.default_rng(5)
    k = n // 4
    tone = r.uniform(.94, 1.06, (4, 4)).repeat(k, 0).repeat(k, 1)
    c = noise(n, n, 6, 6, 5)
    a = mix('#403c3d', '#4e494a', np.clip((c - .5) * 1.2 + .5, 0, 1)) * tone[..., None]
    y, x = np.mgrid[:n, :n] % k
    e = np.minimum(np.minimum(x, k - 1 - x), np.minimum(y, k - 1 - y))
    line = np.clip((e - .5) / 1.6, 0, 1)
    a = a * (.72 + .28 * line[..., None])
    return np.float32(a), np.float32(line * .85 + .15 * noise(n, n, 10, 8, 3))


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
    """The framed pictures on the walls: seven dishes and drinks in flat colours, no two alike."""
    from PIL import Image, ImageDraw
    r = random.Random(seed + 3)
    w, h = 512, 768
    ground, one, two, three = (('#3b3536', '#a8583c', '#c9b08c', '#6a7a50'), ('#2f3a45', '#b08a4c', '#8c4438', '#d3bd92'), ('#5a4632', '#d9c39a', '#3a3230', '#b5613e'), ('#2f3d36', '#c98a5a', '#e0d0b0', '#8c3a33'),
                               ('#6b3a30', '#e2b06a', '#f0dcc0', '#2f3d36'), ('#27303c', '#c4683c', '#dcd0bc', '#7c8a94'), ('#40343c', '#d8a08a', '#ead9c4', '#7a4a30'))[seed]
    im = Image.new('RGB', (w, h), ground)
    d = ImageDraw.Draw(im)
    if seed == 0:                                                            # a bowl before the sun, leaves standing in it
        d.ellipse([80, 120, 432, 472], fill=one)
        for i in range(7):
            x = 150 + i * 36
            d.line([x, 512, x + r.uniform(-50, 50), 220 + r.uniform(0, 100)], fill=three, width=13)
        d.pieslice([76, 340, 436, 680], 0, 180, fill=two)
    elif seed == 1:                                                          # noodles lifted from a bowl
        for i in range(9):
            x = 176 + i * 20
            d.line([x, 470, x + 6 * math.sin(i), 150], fill=three, width=9)
        d.line([120, 176, 460, 120], fill=one, width=12)
        d.line([120, 204, 460, 160], fill=one, width=12)
        d.pieslice([80, 300, 432, 640], 0, 180, fill=two)
        d.rectangle([200, 620, 312, 650], fill=two)
    elif seed == 2:                                                          # a cup from above on its saucer
        d.ellipse([56, 184, 456, 584], fill=one)
        d.ellipse([116, 244, 396, 524], fill=two)
        d.ellipse([140, 268, 372, 500], fill=three)
        d.pieslice([170, 298, 342, 470], 200, 330, fill=one)
    elif seed == 3:                                                          # a steaming pot
        d.rounded_rectangle([110, 380, 402, 600], 40, fill=one)
        d.rectangle([84, 360, 428, 388], fill=two)
        for x in (180, 256, 332):
            d.line([(x + 18 * math.sin(y / 26), y) for y in range(120, 330, 4)], fill=two, width=10)
    elif seed == 4:                                                          # three round cakes in a row, one over the other
        for i, y in enumerate((90, 300, 510)):
            d.ellipse([156, y, 356, y + 180], fill=(one, two, one)[i])
            d.arc([176, y + 20, 336, y + 160], 200, 320, fill=three, width=9)
    elif seed == 5:                                                          # a fish on a plate
        d.ellipse([36, 200, 476, 560], fill=two)
        d.ellipse([120, 310, 370, 450], fill=one)
        d.polygon([(350, 380), (440, 310), (440, 450)], fill=one)
        d.ellipse([160, 356, 180, 376], fill=ground)
        for x in range(220, 340, 34):
            d.arc([x - 30, 330, x + 10, 430], 290, 70, fill=three, width=7)
    else:                                                                    # tall glasses with straws
        for x, c in ((70, one), (206, two), (342, three)):
            d.line([x + 60, 420, x + 92, 170], fill=two, width=9)
            d.polygon([(x, 270), (x + 104, 270), (x + 88, 620), (x + 16, 620)], fill=c)
    d.rectangle([60, 700, 452, 706], fill=two)
    a = np.asarray(im.resize((256, 384), Image.LANCZOS), np.float32) / 255
    return a * (.88 + .16 * noise(256, 384, 60, seed, 3))[..., None]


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
        for q in (x, x + 73, x + 146, x + 217):
            d.rectangle([q, 116, q + 4, 448], fill='#1f1a27')
    d.rectangle([0, 40, w, 48], fill='#a78bff')
    d.rectangle([0, 446, w, h], fill='#3f3847')
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.9)), np.float32) / 255 * .8


def drops():
    """Rain on these large panes: many fine, sharp drops, a good part of them in lines down the glass, and thin threads between."""
    from PIL import Image, ImageDraw, ImageFilter
    n, r = 1024, random.Random(3)
    im = Image.new('L', (n, n))
    d = ImageDraw.Draw(im)

    def bead(x, y, s, v):
        for o in (-n, 0, n):
            d.ellipse([x - s, y + o - s * 1.4, x + s, y + o + s * 1.4], fill=v)
    for _ in range(26):                                                      # runs: a broken thread that sways a little, drops hanging on it
        x, y, ln, v, a, much = r.uniform(4, n - 4), r.uniform(0, n), r.uniform(100, 640), r.randint(50, 95), r.uniform(0, 6), r.uniform(.12, .4)
        for k in range(0, int(ln), 8):
            p = [x + math.sin((k + t) * .015 + a) * 3 for t in (0, 9)]
            if r.random() < .5:
                for o in (-n, 0):
                    d.line([p[0], y + k + o, p[1], y + k + 9 + o], fill=int(v * r.uniform(.6, 1.2)), width=2)
            if r.random() < much:
                bead(p[0] + r.gauss(0, 1.5), (y + k + r.uniform(0, 8)) % n, r.choice([1.3, 1.5, 1.7]), r.randint(170, 255))
        bead(x + math.sin(ln * .015 + a) * 3, (y + ln) % n, 2.4, 255)
    for _ in range(760):                                                     # smaller or fainter ones would be lost between two dots of the screen
        bead(r.uniform(0, n), r.uniform(0, n), r.choice([1.3, 1.4, 1.5, 1.6, 1.8]), r.randint(185, 255))
    a = np.empty((n, n, 4), np.float32)
    a[..., :3] = linear_free('#dcdcee')
    a[..., 3] = np.clip(np.asarray(im.filter(ImageFilter.GaussianBlur(.45)), np.float32) / 255, 0, 1)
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
    a = np.array(linear_free('#282937')) * (1 - t) + np.array(linear_free('#41424f')) * t
    a = np.repeat(a, w, 1) * (.86 + .28 * noise(w, h, 5, 3, 3, (3, 1)))[..., None]
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for tone, n, lo, hi in (('#30303d', 34, 40, 150), ('#2a2a37', 34, 20, 100), ('#2f2f3f', 40, 0, 60)):
        for i in range(n):
            x, b = r.uniform(-50, w), r.uniform(25, 80)
            d.rectangle([x, hor - r.uniform(lo, hi), x + b, h], fill=tone)
    # the big shapes of the painting
    for px0, px1, py, c in ((735, 800, 205, '#21212a'), (800, 860, 168, '#1f1f28'), (775, 830, 190, '#202029'), (878, 930, 214, '#202029'), (930, 975, 200, '#1e1e27'), (960, 1018, 197, '#1f1f28'),
                            (1018, 1040, 232, '#22222c'), (1040, 1150, 246, '#262631'), (1150, 1215, 150, '#24242f'), (1215, 1300, 120, '#23232d')):
        (xa, ya), (xb, _) = at(px0, py), at(px1, py)
        d.rectangle([xa, ya, xb, h], fill=c)
    d.rectangle([0, hor + 28, w, h], fill='#38384a')
    im = im.filter(ImageFilter.GaussianBlur(5))
    glow = Image.new('RGB', (w, h))
    g = ImageDraw.Draw(glow)
    warm = ['#e8853c', '#d9743a', '#e89a58', '#d8885a', '#e8b48c', '#9aa6c8', '#e0588c']
    groups = [(r.uniform(0, w), hor - r.uniform(2, 34), r.uniform(12, 34)) for _ in range(46)]
    for i in range(190):
        gx, gy, wide = r.choice(groups)
        x, y = gx + r.gauss(0, 1) * wide, gy + r.gauss(0, 1) * 3.5
        q = r.choice([.8, 1, 1.3, 1.8, 2.4])
        c = r.choice(warm)
        g.ellipse([x - q, y - q * .8, x + q, y + q * .8], fill=c)
        if r.random() < .22:                                                 # its streak in the wet below
            g.rectangle([x - q * .7, hor + 12, x + q * .7, hor + 12 + r.uniform(14, 52)], fill=r.choice(['#5e2a4a', '#6c3a54', '#5a4030', '#42405a']))
    # lamps and little signs that the painting shows
    for px, py, ww, hh, c in ((832, 277, 22, 12, '#e08a4c'), (858, 272, 14, 14, '#f0a468'), (762, 298, 16, 8, '#c99a70'), (786, 314, 9, 14, '#b06a8a'), (812, 300, 10, 9, '#9fb0c4'), (840, 304, 18, 8, '#c08a68'),
                              (822, 318, 10, 14, '#a87860'), (776, 346, 10, 8, '#ff7fa8'), (802, 346, 8, 8, '#e87a98'), (846, 337, 7, 8, '#d88a80'), (858, 203, 6, 20, '#6f98a8'), (853, 240, 12, 8, '#8a90a4'), (758, 237, 10, 10, '#6a6c82'),
                              (956, 280, 16, 9, '#eca06c'), (980, 269, 14, 10, '#b89070'), (998, 281, 10, 12, '#eeb080'), (940, 312, 32, 12, '#d8587c'), (944, 336, 14, 18, '#8a3c5c'), (978, 338, 10, 10, '#c85a7c'), (893, 321, 10, 8, '#c8c8d8'), (905, 341, 8, 10, '#8890a8'),
                              (1036, 271, 11, 18, '#ff5f98'), (1064, 260, 10, 22, '#ff62a8'), (1053, 266, 6, 24, '#8ab0b8'), (1062, 305, 18, 12, '#dc9a78'), (1088, 290, 12, 22, '#d8c0a0'), (1108, 281, 12, 10, '#ecc4a8'), (1134, 262, 9, 24, '#c87870'), (1134, 285, 8, 8, '#ffd0b0'),
                              (1034, 316, 9, 12, '#d08878'), (1034, 340, 11, 14, '#ff6a98'), (1064, 344, 7, 32, '#e85a94'), (1102, 332, 7, 40, '#98486c'), (1140, 322, 10, 14, '#7c6c80'),
                              (1172, 320, 14, 10, '#d89a70'), (1192, 335, 9, 9, '#ff7ab0'), (1189, 355, 13, 14, '#ff70a8'), (1239, 354, 8, 24, '#c0ccdc'), (1255, 247, 34, 16, '#6a5a54'), (1222, 294, 10, 12, '#8c7060'), (1262, 322, 26, 6, '#7078a0')):
        x, y = at(px, py)
        e = abs(at(px + 10, py)[0] - x) / 10
        g.ellipse([x - ww * e * .27, y - hh * e * .22, x + ww * e * .27, y + hh * e * .22], fill=c)
        if 255 < py < 320 and int(c[1:3], 16) > 190:
            g.rectangle([x - ww * e * .16, hor + 10, x + ww * e * .16, hor + 10 + 44], fill='#' + ''.join('%02x' % int(int(c[k:k + 2], 16) * .4) for k in (1, 3, 5)))
    big = np.asarray(glow.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
    small = np.asarray(glow.filter(ImageFilter.GaussianBlur(1.7)), np.float32) / 255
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
    for i in range(16):                                                      # more of them along the other windows
        x, y, up = r.uniform(1080, 2000), hor - r.uniform(20, 130), r.random() < .6
        ww, hh = (r.uniform(6, 10), r.uniform(26, 46)) if up else (r.uniform(20, 32), r.uniform(9, 14))
        s.rectangle([x, y, x + ww, y + hh], fill=r.choice(['#b83a86', '#56699a', '#5f7690', '#a06a40', '#6f48a0']))
        for k in range(5 if up else 3):
            q = y + hh * (k + .5) / (5 if up else 3)
            s.line([x + 2, q, x + ww - r.uniform(2, ww * .5), q], fill='#e8dcea', width=2)
    halo = np.asarray(sign.filter(ImageFilter.GaussianBlur(15)), np.float32) / 255
    sharp = np.asarray(sign.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    a = np.asarray(im, np.float32) / 255 + big * .95 + small * 1.0 + halo * .4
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
    cu = mat('curtain', '#474860', .8, tex=.5 + (noise(256, 256, 6, 14, 3) - .5) * .3, size=1.5)
    c = [box('c', cu, (0, -.28, 0), (.40, .0, TOP), .012)]
    for i in range(5):
        c.append(box('c', cu, (.03 + i * .075, -.30, .12), (.065 + i * .075, -.27, 3.36), .006))
    for i in range(3):
        c.append(box('c', cu, (.39, -.255 + i * .08, .12), (.415, -.22 + i * .08, 3.36), .006))
    join('column', c)
    # north wall and its windows
    allp = PANES + MORE
    box('wall-n-low', m('panel-n'), (0, 0, 0), (EAST, .2, SILL - .05))
    box('wall-n-top', m('beam'), (0, 0, HEAD + .05), (EAST, .2, TOP))
    gaps = [(0, PANES[0][0] - .05), (PANES[-1][1] + .05, MORE[0][0] - .05), (MORE[3][1] + .05, MORE[4][0] - .05), (MORE[-1][1] + .05, EAST)]
    for a, b in gaps:
        box('wall-n', m('concrete'), (a, 0, SILL - .05), (b, .2, HEAD + .05))
    m('rain', tex=drops(), rough=.4, size=(1.5, 1.5), glow=1)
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
            for q, on in ((edges[i] + .002, i > 0), (edges[i + 1] - .009, i + 2 < len(edges))):
                if on:
                    fr.append(box('f', m('frame-lip'), (q, -.047, SILL + .01), (q + .007, -.043, HEAD)))
        fr.append(box('f', m('frame-lip'), (x0, -.034, SILL - .008), (x1, -.029, SILL + .006)))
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
    fg = [box('m', m('dark'), (a - .9, y0, 0), (b + .9, y0 + .5, .22), .01)]                         # clothes figures in the shop windows
    for i in range(5):
        x, c = a - .2 + i * (b - a + .4) / 4, m(('g-red', 'g-blue', 'g-cream', 'g-green', 'g-orange')[i])
        fg += [lathe('m', c, [(0, .55), (.2, .55), (.19, .62), (.13, .98), (.105, 1.08), (.12, 1.2), (.15, 1.34), (.13, 1.41), (.05, 1.45), (.035, 1.46)], 16, (x, y0 + .27, .22)), lathe('m', m('g-white'), [(.035, 1.45), (.033, 1.52), (.06, 1.57), (.075, 1.66), (.06, 1.76), (0, 1.79)], 14, (x, y0 + .27, .22)),
               tube('m', m('dark'), [(x, y0 + .27, .22), (x, y0 + .27, .8)], .012, 6), lathe('m', m('dark'), [(0, 0), (.13, 0), (.13, .012), (0, .012)], 16, (x, y0 + .27, .22))]
        for s in (-1, 1):
            fg.append(tube('m', c if i % 2 else m('g-white'), [(x + s * .13, y0 + .27, 1.58), (x + s * .2, y0 + .28, 1.36), (x + s * .19, y0 + .33, 1.12)], [.045, .035, .026], 8))
    join('mall-figures', fg)
    r, ck = random.Random(6), []
    for i in range(4):
        x0 = a + .05 + i * (b - a + .4) / 4
        for z in (1.02, 1.86):
            ck.append(tube('m', m('hood'), [(x0 + .12, y0 + .16, z), (x0 + .98, y0 + .16, z)], .01, 6))
            x = x0 + .16
            while x < x0 + .92:
                w_, ln, c = r.uniform(.035, .06), r.uniform(.46, .68), m(r.choice(['g-dark', 'g-brown', 'g-grey', 'g-blue', 'g-tan', 'bench', 'panel', 'dark']))
                v = [(x + u * w_ / 2 * k_, y0 + .16 + q * d_, zz) for zz, k_, d_ in ((z - ln, 1.2, .13), (z - .07, 1, .125), (z - .01, .5, .02)) for u, q in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                ck.append(put('m', v, [(k + j, (k + 1) % 4 + j, (k + 1) % 4 + j + 4, k + j + 4) for j in (0, 4) for k in range(4)] + [(8, 9, 10, 11)], c))
                x += w_ + r.uniform(.004, .03)
        ck.append(box('m', m('slats'), (x0 + .08, y0 + .01, 2.02), (x0 + 1.02, y0 + .3, 2.045), .003, 1))
        for k in range(4):
            for j in range(r.randint(1, 4)):
                ck.append(box('m', m(r.choice(['g-dark', 'g-grey', 'g-blue', 'g-tan', 'g-red'])), (x0 + .13 + k * .22, y0 + .05, 2.045 + j * .032), (x0 + .31 + k * .22, y0 + .27, 2.074 + j * .032), .01, 1))
    join('mall-clothes', ck)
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
    """The board of a sign: dark boards washed by the tubes' light, drawn from the same lines as the tubes."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1024, 160
    y, x = np.mgrid[:h, :w]
    a = np.array(linear_free(ground), np.float32) * (.82 + .36 * noise(w, h, 9, 5, 4, (.4, 6)))[..., None]
    a *= (.8 + .2 * np.clip(np.minimum(x % 128, 128 - x % 128) / 3, 0, 1))[..., None]
    im = Image.new('L', (w, h))
    d = ImageDraw.Draw(im)
    for pts, colour, wide in marks:
        d.line([((p.y - y0) / (y1 - y0) * w, (HIGH - p.z) / (HIGH - LOW) * h) for p in (screen(*q, .06) for q in pts)], fill=255, width=wide)
    c = np.array(linear_free(marks[0][1]), np.float32)
    for b, k in ((4, .5), (11, .55), (30, .6), (70, .5)):                     # close to the tube bright, then a wide wash
        g = np.asarray(im.filter(ImageFilter.GaussianBlur(b)), np.float32) / 255
        a += np.sqrt(g)[..., None] * c * k * .55
    return np.clip(a, 0, 1)


def signs():
    m = mat
    red = [(NUERGI[k], '#f0302c', 7) for k in ('N', 'u', 'e', 'r', 'g', 'i')]
    gold = [(AAGO[k], '#e08a3c', 8) for k in ('A', 'a', 'g', 'o', 'bar')]
    for (y0, y1), n, ground, marks in ((ONE, 'one', '#241819', red), (TWO, 'two', '#1f1918', gold)):
        mat('board-' + n, tex=halo(y0, y1, ground, marks), rough=.6, size=1, glow=1.0)
        put('sign-' + n, [(.055, y0, LOW), (.055, y1, LOW), (.055, y1, HIGH), (.055, y0, HIGH)], [(0, 1, 2, 3)], m('board-' + n), uv=lambda p, _: ((p.y - y0) / (y1 - y0), (p.z - LOW) / (HIGH - LOW)))
        fr = [box('f', m('dark'), (0, y0, z0), (x, y1, z1), .006) for z0, z1, x in ((LOW - .05, LOW + .035, .11), (HIGH - .035, HIGH + .06, .12))]
        fr += [box('f', m('dark'), (0, a, LOW), (.10, a + .05, HIGH), .006) for a in (y0, y1 - .05)]
        join('sign-frame-' + n, fr)
    t = [neon('n', 'n-pink', NUERGI['N'], .0125, .105, closed=True), neon('n', 'n-red', NUERGI['N'], .021, .088, closed=True)]
    for k in 'uergi':
        t += [neon('n', 'n-pink', NUERGI[k], .017, .108), neon('n', 'n-red', NUERGI[k], .027, .088)]
    p = screen(181, 140, .10)
    t += [ball('n', m('n-pink'), .024, p + Vector((.012, 0, 0)), seg=10), ball('n', m('n-red'), .033, p - Vector((.008, 0, 0)), seg=10)]
    t.append(neon('n', 'n-core', NUERGI['core'], .03, .07))
    mark(join('neon-nuergi', t), use='lamp', part='neon-nuergi')
    t = [neon('n', 'n-coral', AAGO['core'], .05, .08)]
    for k in ('A', 'g', 'o', 'bar', 'a'):
        t += [neon('n', 'n-cream', AAGO[k], .024, .112, closed=k != 'a'), neon('n', 'n-amber', AAGO[k], .035, .09, closed=k != 'a')]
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


def goods(px0, py0, px1, py1, x, deep, r):
    """What stands on a stall's counter inside these pixels of the painting: bowls, cups, bottles, trays, jars, never above them."""
    p, q = screen(px0, py1, x), screen(px1, py0, x)
    out, y, last = [], p.y, None
    while y < q.y - .05:
        k = r.choice([k for k in ('bowls', 'cups', 'sauces', 'plates', 'jar', 'napkins', 'tray', 'bag', 'urn') if WIDE[k] <= max(.135, q.y - y + .04) and (k != last or q.y - y < .14)])
        out += gear(k, x - deep * r.uniform(.35, .6), y + WIDE[k] / 2, COUNTER, max(.1, q.z - COUNTER), r)
        y += WIDE[k] + r.uniform(.01, .04)
        last = k
    return out


WIDE = dict(bowls=.18, cups=.17, sauces=.2, plates=.24, jar=.13, napkins=.14, tray=.36, bag=.17, urn=.22, pan=.3, knives=.16)


def gear(kind, x, y, z, high, r):
    """One thing of a kitchen, its middle at x, y, standing on z and at most `high` tall; its front looks to +x."""
    m, o = mat, []
    if kind == 'bowls':                                                      # nested, with a dark band
        c, n = m(r.choice(['g-cream', 'g-white', 'g-red', 'g-white'])), max(2, min(9, int((high - .05) / .016)))
        for k in range(n):
            o.append(lathe('t', c, [(.04, 0), (.07, .022), (.084, .052), (.079, .052), (.04, .012)], 16, (x, y, z + k * .016)))
    elif kind == 'cups':                                                     # two towers of paper cups, mouth down
        for s in (-1, 1):
            n = max(1, min(14, int((high * r.uniform(.6, 1) - .09) / .011)))
            t = .09 + n * .011
            o.append(lathe('t', m('g-white' if s < 0 else r.choice(['g-cream', 'g-red', 'g-white'])), [(.04, 0), (.041, .008)] + [(.0395 - .0002 * k + (.0015 if k % 2 else 0), .01 + k * .011) for k in range(n)] + [(.028, t), (0, t)], 14, (x, y + s * .042, z)))
    elif kind == 'sauces':                                                   # squeeze bottles with their nozzles
        for k in range(3):
            c = m(('g-red', 'g-orange', 'g-dark', 'g-green')[(k + r.randrange(4)) % 4])
            h = min(high, .2) * r.uniform(.9, 1)
            o.append(lathe('t', c, [(0, 0), (.027, 0), (.029, .01), (.029, h * .62), (.024, h * .7), (.012, h * .74), (.004, h), (0, h)], 14, (x + r.uniform(-.02, .02), y - .065 + k * .065, z)))
    elif kind == 'plates':
        n = max(3, min(12, int(high / .012)))
        o = [lathe('t', m('g-white'), [(.05, 0), (.11, .012), (.112, .015), (.05, .006)], 20, (x, y, z + k * .011)) for k in range(n)]
    elif kind == 'jar':                                                      # a glass jar, its fill showing, a steel lid
        h = min(high, r.uniform(.15, .22))
        o = [lathe('t', m(r.choice(['g-orange', 'g-brown', 'g-green', 'g-tan', 'g-red'])), [(0, 0), (.047, 0), (.05, .008), (.05, h * .62), (0, h * .62)], 16, (x, y, z)), lathe('t', m('jar'), [(.05, h * .62), (.05, h * .8), (.038, h * .87)], 16, (x, y, z)),
             lathe('t', m('hood'), [(.041, h * .85), (.043, h * .87), (.043, h * .97), (.03, h), (0, h)], 16, (x, y, z))]
    elif kind == 'napkins':
        o = [box('t', m('hood'), (x - .06, y - .05, z), (x + .06, y + .05, z + min(high, .13)), .008, 2), box('t', m('g-white'), (x + .055, y - .035, z + .025), (x + .066, y + .035, z + .085), .003, 1), box('t', m('dark'), (x + .058, y - .042, z + .02), (x + .0615, y + .042, z + .092))]
    elif kind == 'tray':                                                     # buns, rolls or dumplings on a steel tray
        o = [box('t', m('hood'), (x - .11, y - .165, z), (x + .11, y + .165, z + .014), .005, 1)]
        c, n = m(r.choice(['g-tan', 'g-orange', 'g-cream'])), 5
        for i in range(3):
            for k in range(n):
                o.append(ball('t', c, .031, (x - .07 + i * .07, y - .126 + k * .063, z + .032), (1, 1, .75), 10))
        if high > .15:                                                       # a glass hood would only show its rims
            o += [tube('t', m('hood'), [(x + s * .11, y - .165, z + .13), (x + s * .11, y + .165, z + .13)], .004, 6) for s in (-1, 1)]
            o += [tube('t', m('hood'), [(x + s * .11, y + e * .165, z), (x + s * .11, y + e * .165, z + .13)], .004, 6) for s in (-1, 1) for e in (-1, 1)]
    elif kind == 'bag':                                                      # paper bags, folded over
        for k in range(2):
            h, a = min(high, r.uniform(.19, .27)), y - .035 + k * .075
            v = [(x + u * .05, a + w * .055, z) for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x + u * .046, a + w * .054, z + h * .8) for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [(x + u * .006, a + w * .054, z + h) for u, w in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            f = [(i + q, (i + 1) % 4 + q, (i + 1) % 4 + q + 4, i + q + 4) for q in (0, 4) for i in range(4)] + [(8, 9, 10, 11)]
            o += [put('t', v, f, m('paper-bag')), box('t', m('g-red' if k else 'g-dark'), (x + .0475, a - .025, z + h * .3), (x + .052, a + .025, z + h * .5))]
    elif kind == 'urn':                                                      # a steel urn with a tap
        h = min(high, .36)
        o = [lathe('t', m('hood'), [(0, .03), (.085, .03), (.09, .04), (.09, h * .8), (.095, h * .81), (.095, h * .84), (.05, h * .93), (.018, h * .95), (.018, h), (0, h)], 24, (x, y, z)), lathe('t', m('dark'), [(0, 0), (.095, 0), (.095, .03), (0, .03)], 24, (x, y, z)),
             tube('t', m('hood'), [(x + .08, y, z + .1), (x + .13, y, z + .1), (x + .135, y, z + .07)], .008, 8), ball('t', m('dark'), .012, (x + .125, y, z + .118), seg=8)]
    elif kind == 'pan':                                                      # a pot with its lid and two handles
        a, h = .12, min(high, r.uniform(.14, .24))
        o = [lathe('t', m('hood'), [(0, 0), (a - .01, 0), (a, .01), (a, h * .8), (a + .006, h * .81), (a + .006, h * .85), (.03, h * .95), (0, h * .95)], 24, (x, y, z)), ball('t', m('dark'), .015, (x, y, z + h * .98), seg=8)]
        o += [tube('t', m('hood'), [(x - .03, y + s * a, z + h * .62), (x - .03, y + s * (a + .04), z + h * .63), (x + .03, y + s * (a + .04), z + h * .63), (x + .03, y + s * a, z + h * .62)], .006, 6) for s in (-1, 1)]
    elif kind == 'knives':
        o = [box('t', m('warm'), (x - .05, y - .06, z), (x + .05, y + .06, z + .16), .006, 1)] + [box('t', m('dark'), (x - .03, y - .045 + k * .03, z + .15), (x - .005, y - .03 + k * .03, z + .24), .003, 1) for k in range(4)]
    return o


def trays(x0, y0, x1, y1, z, n):
    """A stack of canteen trays: round corners, a lighter lip on each."""
    c, o = .035, []
    out = [(cx + c * math.cos(a), cy + c * math.sin(a)) for cx, cy, q in ((x1 - c, y1 - c, 0), (x0 + c, y1 - c, 1), (x0 + c, y0 + c, 2), (x1 - c, y0 + c, 3)) for a in [(q + i / 5) * math.pi / 2 for i in range(6)]]
    for k in range(n):
        at = (.0025 * math.sin(k * 2.4), .0025 * math.cos(k * 1.7), z + k * .0135)
        o += [slab('t', mat('g-brown'), [(p, q) for p, q in out], .008, .002, at=(at[0], at[1], at[2] + .005), side=mat('tray')), slab('t', mat('dark'), [((p - (x0 + x1) / 2) * .94 + (x0 + x1) / 2, (q - (y0 + y1) / 2) * .92 + (y0 + y1) / 2) for p, q in out], .005, at=at)]
    return o


def rail(y0, y1, z, x, r):
    """Ladles, turners and sieves on a steel rail."""
    m = mat('hood')
    o, y = [tube('t', m, [(x, y0, z), (x, y1, z)], .006, 8)], y0 + .06
    while y < y1 - .04:
        ln = r.uniform(.2, .28)
        o.append(tube('t', m, [(x + .012, y, z + .012), (x + .012, y, z - ln)], .0045, 6))
        k = r.random()
        if k < .4:
            o.append(lathe('t', m, [(0, -.035), (.026, -.026), (.04, 0), (.036, 0), (0, -.03)], 14, (x + .03, y, z - ln)))
        elif k < .75:
            o.append(box('t', m, (x + .009, y - .035, z - ln - .09), (x + .014, y + .035, z - ln), .002, 1))
        else:
            o.append(lathe('t', m, [(0, 0), (.05, 0), (.052, .008), (0, .008)], 16, (x + .014, y, z - ln - .05), (0, 90, 0)))
        y += r.uniform(.1, .15)
    return o


def extractor(y0, y1, z0, z1, deep):
    """A steel hood over a cooker, narrow above, with a lit strip under its front."""
    x0, x1, q = BACK, BACK + deep, (y1 - y0) * .22
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z0 + .07), (x1, y0, z0 + .07), (x1, y1, z0 + .07), (x0, y1, z0 + .07), (x0, y0 + q, z1), (x0 + deep * .5, y0 + q, z1), (x0 + deep * .5, y1 - q, z1), (x0, y1 - q, z1)]
    f = [(3, 2, 1, 0)] + [(i + k, (i + 1) % 4 + k, (i + 1) % 4 + k + 4, i + k + 4) for k in (0, 4) for i in range(4)] + [(8, 9, 10, 11)]
    return [put('t', v, f, mat('hood')), box('t', mat('disc'), (x1 - .1, y0 + .08, z0 - .008), (x1 - .06, y1 - .08, z0 - .001))]


def cooker(y0, y1, z, r):
    """A range: a dark top with burners and pots on it, knobs, two oven doors with light behind their glass."""
    m, x = mat, BACK + .56
    o = [box('t', m('hood'), (BACK, y0, .1), (x - .02, y1, z), .006, 1), box('t', m('dark'), (BACK + .02, y0 + .02, z), (x - .03, y1 - .02, z + .018), .003, 1), box('t', m('hood'), (BACK, y0, z), (BACK + .03, y1, z + .22), .004, 1)]
    n = max(2, round((y1 - y0) / .38))
    for i in range(n):
        y = y0 + (y1 - y0) * (i + .5) / n
        o += [lathe('t', m('dark'), [(.05, 0), (.13, 0), (.13, .018), (.05, .018)], 18, (BACK + .27, y, z + .018)), *gear('pan', BACK + .27, y, z + .036, r.uniform(.17, .3), r)]
        o.append(lathe('t', m('dark'), [(0, 0), (.022, 0), (.018, .025), (0, .025)], 12, (x - .02, y, z - .05), (0, 90, 0)))
        w = (y1 - y0) / n / 2 - .02
        o += [box('t', m('dark'), (x - .02, y - w, .24), (x, y + w, z - .11), .006, 1), box('t', m('oven'), (x, y - w + .06, .36), (x + .002, y + w - .06, z - .26)), tube('t', m('hood'), [(x + .03, y - w + .03, z - .16), (x + .03, y + w - .03, z - .16)], .009, 8)]
    return o


def coffee(x, y, z):
    """An espresso machine seen from the hall's side: steel back, cups on its warm top."""
    m = mat
    o = [box('t', m('hood'), (x - .24, y - .32, z + .05), (x + .02, y + .32, z + .40), .02, 2), box('t', m('dark'), (x - .24, y - .30, z), (x + .0, y + .30, z + .05), .006, 1), box('t', m('dark'), (x + .02, y - .27, z + .12), (x + .026, y + .27, z + .33), .004, 1)]
    o += [tube('t', m('hood'), [(x + .0, y - .31, z + .44), (x + .0, y + .31, z + .44)], .005, 6)]
    for k in range(7):
        o.append(lathe('t', m('g-white'), [(.02, 0), (.034, .05), (.031, .05), (.0, .01)], 12, (x - .06, y - .26 + k * .085, z + .40)))
    return o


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
        y, h = p.y + .1, (q.z - p.z) / 2 * .86
        while y < q.y - .08:
            out += gear(r.choice(['jar', 'bowls', 'cups', 'jar']) if h > .14 else 'bowls', x1 - .1, y, z, h, r)
            y += r.uniform(.15, .19)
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
    free = screen(74, 235, X).y                                                # from here on shelves: before it the lit boards are to be seen
    one += flat('menu0', -46, 219, 20, 271, X) + flat('menu1', 24, 219, 70, 272, X) + flat('menu2', -112, 219, -50, 271, X) + flat('menu3', -190, 219, -118, 271, X)
    one += rack(74, 235, 119, 274, r) + rack(121, 235, 150, 274, r) + rack(-300, 235, -205, 274, r)
    one += [thing('g-blue', 155, 237, 172, 263, X, .01), thing('g-orange', 173, 232, 197, 263, X, .01)]
    one += cooker(-7.05, -5.95, .9, r) + rail(-7.9, -7.1, 1.30, BACK + .05, r) + rail(-5.8, -4.3, 1.30, BACK + .05, r)
    for z in (1.34, 1.60):
        one.append(box('t', m('hood'), (BACK, free, z), (BACK + .28, -3.95, z + .02), .003))
    for z, high in ((1.36, .22), (1.62, .26)):                               # crockery along both shelves
        y = free + .05
        while y < -4.1:
            k = r.choice(['bowls', 'cups', 'plates', 'jar', 'bowls', 'cups', 'urn'])
            one += gear(k, BACK + .14, y + WIDE[k] / 2, z, high * r.uniform(.8, 1), r)
            y += WIDE[k] + r.uniform(.01, .06)
    Y = -.10
    one += goods(-60, 326, 60, 358, Y, .2, r) + goods(60, 332, 178, 358, Y, .2, r) + goods(-40, 306, 30, 358, Y - .24, .2, r)
    one += [thing('g-brown', 192, 332, 232, 358, Y - .02, .2), thing('g-cream', 196, 318, 214, 332, Y - .05, .12, r=.003), thing('g-dark', 112, 340, 138, 358, Y + .05, .1), thing('g-pink', 80, 338, 100, 349, Y + .06, .08), thing('g-grey', 62, 345, 78, 358, Y + .06, .08), thing('g-white', 101, 336, 110, 347, Y + .06, .08), thing('g-tan', 142, 344, 156, 358, Y + .05, .1)]
    lo, hi = screen(70, 336, -.62), screen(188, 336, -.62)                     # an open steel rack in the middle of the picture, all its shelves full of small things
    zs = [COUNTER + .02, COUNTER + .27, COUNTER + .49, COUNTER + .70]
    for q in (lo.y, (lo.y + hi.y) / 2, hi.y):
        for x in (-.74, -.5):
            one.append(tube('t', m('hood'), [(x, q, COUNTER), (x, q, zs[-1] + .03)], .008, 6))
    for i, z in enumerate(zs):
        if i:
            one.append(box('t', m('hood'), (-.75, lo.y - .01, z - .012), (-.49, hi.y + .01, z), .002, 1))
        y, high = lo.y + .04, (.2 if i < 3 else .17)
        while y < hi.y - .07:
            k = r.choice(['cups', 'bowls', 'plates', 'cartons', 'cartons', 'cartons', 'cups', 'bowls', 'jar', 'tins'])
            if k in ('cartons', 'tins'):                                       # little packets with a label, or a pair of tins
                wide = r.uniform(.07, .13)
                for j in range(r.randint(1, 3)):
                    if k == 'tins':
                        one.append(lathe('t', m(r.choice(['hood', 'g-red', 'g-grey'])), [(0, 0), (.036, 0), (.036, .06), (0, .06)], 14, (-.55, y + .04, z + j * .061)))
                        continue
                    h, c = r.uniform(.035, .06), r.choice(['g-white', 'g-white', 'g-white', 'g-grey', 'g-cream', 'g-blue', 'g-pink'])
                    one.append(box('t', m(c), (-.66, y, z + j * .061), (-.5 + r.uniform(-.02, .015), y + wide, z + j * .061 + h), .003, 1))
                    if r.random() < .6:
                        one.append(box('t', m(r.choice(['g-red', 'g-dark', 'g-orange'])), (-.6, y + wide * .25, z + j * .061 + h * .25), (-.484, y + wide * .75, z + j * .061 + h * .7)))
                y += wide + r.uniform(.01, .03)
            else:
                one += gear(k, -.6, y + WIDE[k] / 2, z, high * r.uniform(.75, 1), r)
                y += WIDE[k] + r.uniform(.0, .02)
    one += gear('urn', -.38, screen(34, 330, -.38).y, COUNTER, .33, r) + gear('knives', -.36, screen(8, 330, -.36).y, COUNTER, .3, r)
    # stall two
    two += flat('menu3', 300, 233, 345, 268, X) + flat('menu1', 348, 234, 391, 269, X) + flat('menu-dim', 394, 234, 430, 270, X) + flat('menu-dim', 434, 235, 470, 270, X) + flat('menu2', 526, 253, 565, 283, BACK + .32)
    two += flat('poster', 350, 284, 386, 322, X) + flat('poster', 477, 266, 504, 285, X)
    two += [thing('g-red', 526, 240, 562, 249, BACK + .32, .05), thing('dark', 508, 240, 512, 290, X, .02)]
    a, b = screen(420, 290, BACK + .3).y, screen(486, 290, BACK + .3).y
    two += [thing('panel', 398, 284, 440, 330, BACK + .4, .36), thing('dark', 442, 290, 476, 330, BACK + .4, .36), thing('steel', 404, 290, 434, 306, BACK + .403, .01)] + cooker(a + .06, b - .06, .9, r) + rail(-3.85, a - .1, 1.32, BACK + .05, r)
    two += cabinet(482, 287, 531, 321, -.95, .32, r)
    for z in (1.40,):
        two += [box('t', m('hood'), (BACK, y0, z), (BACK + .28, y1, z + .02), .003) for y0, y1 in ((-3.95, a - .06), (b + .06, -1.7))]
        for y0, y1 in ((-3.9, a - .2), (b + .12, -1.75)):
            y = y0
            while y < y1:
                k = r.choice(['bowls', 'cups', 'plates', 'jar'])
                two += gear(k, BACK + .14, y + WIDE[k] / 2, z + .02, .24 * r.uniform(.8, 1), r)
                y += WIDE[k] + r.uniform(.01, .06)
    for px0, py0, px1, c in ((322, 338, 334, 'tan'), (336, 334, 348, 'cream'), (350, 335, 364, 'red'), (364, 326, 384, 'blue'), (374, 338, 390, 'white'), (391, 329, 424, 'brown'), (430, 336, 452, 'grey'), (454, 332, 474, 'dark'), (478, 331, 505, 'cream'), (508, 326, 528, 'white'), (530, 322, 552, 'cream'),
                             (554, 320, 580, 'white'), (583, 318, 604, 'grey'), (606, 326, 622, 'tan'), (632, 328, 667, 'brown')):
        back = py0 < 328
        if px1 - px0 > 17 or back:
            two += goods(px0, py0, px1, 349, Y - (.24 if back else 0), .2, r)
    two += coffee(-.4, -1.5, COUNTER)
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
    for s in (-1, 1):                                                         # what holds the back to them: a long rounded head each
        ps.append(tube('c', mat('bolt'), [(s * .160, -.232, .682), (s * .160, -.237, .69), (s * .160, -.2465, .745), (s * .160, -.243, .753)], [.006, .0115, .0115, .006], 8))
    ps += [box('c', st, (-.19, .172, .395), (.19, .196, .42)), box('c', st, (-.19, -.208, .395), (.19, -.184, .42))]
    pad = cushion('c', mat('seat'), (.435, .425, .066), .5, at=(0, .0, .442), n=13, sharp=.16, crease=.0015)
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
    b = bevel(put('c', v, f, mat('ply')), .0045, 2, 60)                        # soft rims, worn a little lighter
    b.data.materials.append(mat('ply-edge'))
    for p in b.data.polygons:
        p.material_index = int(abs(p.normal.y) < .86)
    ps.append(b)
    return join('chair', ps)


def table(name, x, y, turn, w, d):
    m = mat
    top = .74
    a, b, e, r = w / 2, d / 2, .05, .014
    out = lambda k: [(sx * (a - k - (r if i else 0)), sy * (b - k - (0 if i else r))) for sx, sy, o in ((1, -1, 0), (1, 1, 1), (-1, 1, 0), (-1, -1, 1)) for i in ((1, 0) if not o else (0, 1))]
    ps = [box('t', m('steel'), (-.042, -.042, .012), (.042, .042, top - e), .004, 1)]
    ps += [slab('t', m('table'), out(.006), .001, at=(0, 0, top - .0003), side=m('rim')), slab('t', m('rim'), out(.0), .009, .0035, at=(0, 0, top - .009)), slab('t', m('edge'), out(.003), e - .009, .003, at=(0, 0, top - e))]
    lay(ps[1], along='y')
    ps.append(box('t', m('steel'), (-.225, -.225, 0), (.225, .225, .012), .004, 1))
    t = join(name, ps)
    t.location, t.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
    return mark(t, use='table', part=name, top=top)


def contact(chairs, tables):
    """Soft dark under every foot and under the tables' plates, finer than the baked light can draw it."""
    y, x = np.mgrid[-1:1:64j, -1:1:64j]
    a = np.zeros((64, 64, 4), np.float32)
    a[..., 3] = np.clip(1 - np.hypot(x, y), 0, 1) ** 1.3 * .7
    m, wide = mat('haze', tex=a, rough=1, size=1), mat('mist', tex=a * .45, rough=1, size=1)          # feet go through what is called so
    v, f, far = [], [], []

    def spot_(x, y, a, b, t):
        c, s, k = math.cos(t), math.sin(t), len(v)
        v.extend((x + p * a * c - q * b * s, y + p * a * s + q * b * c, .0022) for p, q in ((-1, -1), (1, -1), (1, 1), (-1, 1)))
        f.append((k, k + 1, k + 2, k + 3))
        far.append(a > .1)
    for x, y, turn in chairs:
        t = -math.radians(turn)
        for p, q in ((-.235, .235), (.235, .235), (-.235, -.255), (.235, -.255)):
            spot_(x + p * math.cos(t) - q * math.sin(t), y + p * math.sin(t) + q * math.cos(t), .062, .062, t)
        spot_(x, y, .40, .40, t)
    for x, y, turn, w, d in tables:
        spot_(x, y, .40, .40, math.radians(turn))
        spot_(x, y, w * .72, d * .72, math.radians(turn))
    o = put('contact', v, f, m)
    o.data.materials.append(wide)
    o.data.polygons.foreach_set('material_index', far)
    for q in o.data.polygons:
        for i, c in zip(q.loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))):
            o.data.uv_layers['UVMap'].data[i].uv = c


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
    contact(more, SEEN + REST + [(14.62, y, 0, .8, .9) for y in BENCH])


# -- lamps -----------------------------------------------------------------------------------------------------------------------

def lamps():
    m = mat
    a, b = VIEW.away(451, 50, 7.4), VIEW.away(583, 134, 9.4)
    spots = [(a, .145), (b, .127)]
    for x, y in ((8.9, -2.0), (11.4, -4.6), (13.6, -2.1), (9.4, -7.3), (11.9, -7.2), (1.9, -10.6), (4.4, -11.2), (14.3, -4.5), (14.3, -8.4), (7.2, -12.4)):
        spots.append((Vector((x, y, 2.72)), .16))
    ps, bl = [], []
    for p, r_ in spots:
        s = lathe('l', m('shade'), [(.02, .205), (.03, .2), (.034, .155), (.05, .14), (.66 * r_, .075), (r_, .006), (r_, 0)], 28, p)
        ps.append(lathe('l', m('shade-in'), [(0, .11), (.045, .108), (.64 * r_, .06), (r_ - .002, 0)], 28, p))
        ps += [s, tube('l', m('steel'), [(p.x, p.y, p.z + .15), (p.x, p.y, 3.95)], .0065, 6), lathe('l', m('steel'), [(0, 0), (.05, 0), (.05, .02), (0, .02)], 16, (p.x, p.y, 3.93))]
        bl.append(ball('bulb', m('bulb'), .036, p + Vector((0, 0, .018)), (1, 1, .8), 12))
        if p in (a, b):                                                        # the mist round the two in front
            q, u, v = p - VIEW.ahead * .2 - Vector((0, 0, .03)), VIEW.right * .3, Vector((0, 0, .3))
            put('halo', [q - u - v, q + u - v, q + u + v, q - u + v], [(0, 1, 2, 3)], m('halo'), uv=lambda c, n, q=q, u=u: (.5 + (c - q).dot(u) / .18, .5 + (c.z - q.z) / .6))
        spot(p + Vector((0, 0, -.02)), p + Vector((0, 0, -2)), 20 if p.x < 3 and p.y > -9 else 75, '#ffcba4', 128, .8, .04, 'pendant')
        point(p + Vector((0, 0, -.03)), 2.2, '#ffc48e', .03, 'pendant-soft')
    # the little ceiling light in front of the corner
    p = VIEW.away(721, 45, 9.9)
    ps += [lathe('l', m('steel'), [(.0, .10), (.085, .10), (.095, 0), (.085, 0), (0, .02)], 24, p), tube('l', m('steel'), [(p.x, p.y, p.z + .1), (p.x, p.y, 3.95)], .01, 6)]
    bl.append(ball('bulb', m('bulb'), .06, p + Vector((0, 0, .015)), (1, 1, .45), 12))
    spot(p + Vector((0, 0, -.03)), p + Vector((-1.0, 1.5, -1.6)), 36, '#e8c8c8', 130, .8, .05, 'fill-corner')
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
    bs += trays(6.45, y + .1, 6.9, y + .46, 1.15, 9)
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
    pc, r_ = [], random.Random(21)
    for i, yy in enumerate((-3.4, -5.0, -7.3, -8.9, -11.8)):
        q = f'print{i}'
        area((x - .5, yy, 2.95), (x, yy, 1.95), (.5, .05), 9, '#ffd9b0', 'picture-light')
        pc += [box('p', m('dark'), (x - .035, yy - .37, 1.45), (x, yy + .37, 2.5), .006), put('p', [(x - .037, yy + .33, 1.49), (x - .037, yy - .33, 1.49), (x - .037, yy - .33, 2.46), (x - .037, yy + .33, 2.46)], [(0, 1, 2, 3)], m(q), uv=lambda c, n, yy=yy: ((yy + .33 - c.y) / .66, (c.z - 1.49) / .97))]
    for x_ in (6.8, 7.75):                                                    # two over the bins
        pc += [box('p', m('dark'), (x_ - .37, SOUTH, 1.5), (x_ + .37, SOUTH + .035, 2.55), .006), put('p', [(x_ + .33, SOUTH + .037, 1.54), (x_ - .33, SOUTH + .037, 1.54), (x_ - .33, SOUTH + .037, 2.51), (x_ + .33, SOUTH + .037, 2.51)], [(0, 1, 2, 3)], m('print5' if x_ < 7 else 'print6'), uv=lambda c, n, x_=x_: ((x_ + .33 - c.x) / .66, (c.z - 1.54) / .97))]
    join('prints', pc)
    # what the empty tables wait with: napkins and sauces, a card in a stand
    tt = []
    for x_, y_, *_ in [q for q in REST if q[0] > 8] + [(14.62, y_) for y_ in BENCH]:
        tt += gear('napkins', x_ + .1, y_ - .08, .74, .13, r_) + gear('sauces', x_ + .1, y_ + .11, .74, .17, r_)
        tt.append(box('t', m('dark'), (-.02, -.05, 0), (.02, .05, .012), .003, 1, at=(x_ - .06, y_ + .02, .74)))
        tt.append(put('t', [(x_ - .06, y_ - .045, .75), (x_ - .06, y_ + .085, .75), (x_ - .06, y_ + .085, .92), (x_ - .06, y_ - .045, .92)], [(0, 1, 2, 3)], m(f'print{r_.randrange(7)}'), uv=lambda c, n, y_=y_: ((c.y - y_ + .045) / .13, (c.z - .75) / .17)))
    join('table-things', tt)
    # a station in the middle of the hall: trays, cutlery, cups and water
    a, b = 9.3, -10.4
    ps = [box('t', m('slats'), (a, b, .08), (a + 1.5, b + .6, .9), .006, along='z'), box('t', m('dark'), (a + .03, b + .03, 0), (a + 1.47, b + .57, .08)), box('t', m('stone'), (a - .02, b - .02, .9), (a + 1.52, b + .62, .935), .006)]
    for k in range(3):
        x0, x1 = a + .055 + k * .47, a + .505 + k * .47 - .012
        ps += [box('t', m('dark'), (x0 - .006, b - .003, .12), (x1 + .006, b + .001, .87)), box('t', m('door'), (x0, b - .02, .126), (x1, b - .002, .55), .004, 1), box('t', m('door'), (x0, b - .02, .562), (x1, b - .002, .862), .004, 1),
               box('t', m('hood'), (x0 + .05, b - .024, .63), (x1 - .05, b - .018, .79), .004, 1), box('t', m('dark'), (x0 + .06, b - .026, .64), (x1 - .06, b - .02, .78)),
               box('t', m('door'), (x0 + .06, b - .032, .70), (x1 - .06, b - .024, .775), .003, 1)]
        ps += [tube('t', m('hood'), [(a + .2 + k * .47, b - .04, .50), (a + .34 + k * .47, b - .04, .50)], .006, 6)]
    ps += trays(a + .06, b + .1, a + .5, b + .46, .935, 12)
    for k, g in enumerate(('cups', 'urn', 'cups', 'napkins', 'sauces')):
        ps += gear(g, a + .68 + k * .18, b + (.2 if k % 2 else .4), .935, .34, r_)
    mark(join('station', ps), use='look', part='station')
    # planters either side of the opening, and one by the windows
    r = random.Random(9)
    for k, (px, py) in enumerate(((8.42, -13.55), (13.75, -13.5), (15.5, -.5), (.45, -13.5))):
        pl = [box('p', m('concrete'), (px - .2, py - .2, 0), (px + .2, py + .2, .5), .015), box('p', m('earth'), (px - .18, py - .18, .5), (px + .18, py + .18, .505))]
        v, f = [], []
        for i in range(84):
            q, up = r.uniform(0, math.tau), r.uniform(.5, 1.35)
            ln, o = r.uniform(.5, .85), Vector((math.cos(q), math.sin(q), 0))
            side = Vector((-math.sin(q), math.cos(q), 0))
            s = len(v)
            for t in range(6):
                u = t / 5
                c = Vector((px, py, .5)) + o * (.05 + ln * .42 * u ** 1.4) + Vector((0, 0, up * u - .28 * u ** 3))
                wd = .036 * math.sin(math.pi * min(1, u * .93 + .06)) ** .7
                v += [c - side * wd, c + side * wd]
                if t:
                    f.append((s + 2 * t - 2, s + 2 * t - 1, s + 2 * t + 1, s + 2 * t))
        o = put('p', v, f, m('leaf'), smooth=True)
        o.data.materials.append(m('leaf-2'))
        for i, q in enumerate(o.data.polygons):
            q.material_index = i // 5 % 3 == 0
        pl.append(o)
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
    soft(area((3.0, .4, 2.1), (3.6, -5, .3), (5.2, 2.4), 380, '#9294b0', 'window-a'))
    soft(area((9.4, .4, 2.1), (9.0, -5, .3), (5.4, 2.4), 300, '#9294b0', 'window-b'))
    soft(area((14.0, .4, 2.1), (13.0, -5, .3), (2.5, 2.4), 120, '#9294b0', 'window-c'))
    soft(area((5.3, .4, 1.6), (6.5, -6, .5), (.6, 1.2), 26, '#e070d0', 'neon-out'), .10)
    for x, w, p in ((3.0, 5.2, 50), (9.4, 5.4, 40), (14.0, 2.5, 18)):         # its sheen on tables and floor, low, so that it lies on the far ones
        area((x, .36, 1.3), (x, -5, 1.0), (w, 1.0), p, '#a08cd0', 'window-sheen').visible_diffuse = False
    # the violet of the signs outside, on what lies flat near the glass; from inside, so that the frames stay grey
    soft(area((3.2, -.7, 3.3), (3.6, -2.6, .7), (6, .8), 210, '#847cb8', 'fill-violet'))
    soft(area((9.6, -.7, 3.3), (9.4, -2.6, .7), (6, .8), 180, '#847cb8', 'fill-violet'))
    # what the table tops send back of windows and signs, each from a small light close above it, so that only the top takes it
    for i, dx, dy, w, d, p, c in ((9, -.32, 0, .5, .9, 4, '#ffb088'), (9, .1, .25, .9, .6, 5, '#9a9cf0'), (9, 0, 0, 1, .9, 1, '#a0b0b8'), (6, 0, 0, .9, .7, 20, '#9c9cec'), (7, .1, 0, .9, .6, 8, '#9c9cec'), (10, 0, 0, .9, .7, 17, '#9c9cec'), (5, .1, .05, .8, .5, 5, '#a096e8'), (8, -.3, .15, .5, .6, 4, '#a884ff'),
                                  (0, -.12, -.05, .7, .45, 7, '#ff5648'), (3, 0, 0, .8, .5, 2, '#ff7a60'), (12, 0, 0, .9, .7, 4, '#8a80ff'), (13, 0, 0, .9, .7, 4, '#8a80ff'), (14, 0, 0, .9, .7, 4, '#8a80ff')):
        x, y = (SEEN + REST)[i][:2]
        area((x + dx, y + dy, 1.12), (x + dx, y + dy, .74), (w, d), p, c, 'fill-top').data.spread = math.radians(70)
    # the kitchens, and what they throw into the hall
    for y0, y1, n in ((ONE[0], -4.1, 'one'), (-3.9, TWO[1], 'two')):
        soft(area((-.9, (y0 + y1) / 2, 2.42), (-.9, (y0 + y1) / 2, 0), (.9, y1 - y0), 185, '#ffe0d0', 'kitchen-' + n))
    for y0, y1, n in ((*ONE, 'one'), (*TWO, 'two')):
        soft(area((.02, (y0 + y1) / 2, 1.42), (4, (y0 + y1) / 2, .6), (y1 - y0, .85), 165, '#ffb88e', 'spill-' + n), .10)
    for px, py in ((45, 155), (90, 150), (155, 170)):
        point(screen(px, py, .32), 4, '#ff5a50', .08, 'fill-neon-pink')
    area((.16, -6.35, 2.12), (4, -7.5, .8), (1.2, .36), 7, '#ff8f84', 'neon-sheen').visible_diffuse = False
    soft(area((1.0, -8.3, 2.4), (4.1, -8.7, .74), (1.4, .3), 40, '#ff5646', 'fill-neon-table'))
    for px, py in ((400, 180), (470, 190)):
        point(screen(px, py, .32), 6, '#ffb870', .08, 'fill-neon-cream')
    # the mall
    soft(area((11, SOUTH - .3, 2.7), (11, SOUTH + 4, 0), (4.2, .8), 70, '#d9b8e0', 'mall'), .15)
    # the dim light that fills the hall: down from the ceiling, and a little onto the ceiling
    soft(area((8, -7, 3.40), (8, -7, 0), (15.6, 13.6), 1900, '#a9a7a8', 'fill'))
    soft(area((8, -7, 3.42), (8, -7, 5), (15.6, 13.6), 900, '#a4a4a8', 'fill-up'))
    sky('#434248', .15)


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
