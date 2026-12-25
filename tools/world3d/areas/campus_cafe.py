"""The campus cafe on a wet evening: a long timber counter with the espresso machine and the pastry case, a chalkboard, one
pendant lamp, tables by tall rainy glass, the quad's lamps outside.

The chalkboard's wall is x = 0 and the floor under the painter's feet is y = 0; the counter runs north along that wall. The wall
stops at y = 4.9, where the low ceiling stops too, and the room opens to its full width in front of the window wall.
"""
import math
import random

import numpy as np

from kit import *
from mathutils import noise as mnoise          # kit first: Blender brings mathutils with it

ID = 'campus-cafe'
VIEW = View((2.71, 0, 1.42), -30.79, -2.37, 1490.85)
WEST, EAST, SOUTH, NORTH = -2.75, 4.3, -2.2, 9.56       # the room; WEST only north of the wall's end
END, LOW, TOP = 4.907, 2.43, 3.42                       # where the chalkboard wall stops; the two ceilings
FAR = 18.0                                              # the picture of the quad
CX, CY0, CY1, CT = .845, SOUTH, 4.49, 1.0               # counter: front, south end, north end, top
R = random.Random(11)


def spot_on(px, py, z):
    p = VIEW.on(px, py, 'z', z)
    return p.x, p.y, z


# -- surfaces ----------------------------------------------------------------------------------------------------------------

def surfaces():
    n5, n40 = noise(512, 512, 5, 1), noise(512, 512, 40, 2, 2)
    wall = .5 + (n5 - .5) * .2 + (n40 - .5) * .06
    seam = np.ones((512, 512), np.float32)
    for k in range(4):                                             # painted boards, upright, 35 cm wide
        seam[:, k * 128:k * 128 + 3] = .62
        seam[:, k * 128 + 3:k * 128 + 5] = 1.12
    mat('wall', '#59534f', .85, tex=wall * seam, height=np.minimum(seam, 1) * .8 + n40 * .06, depth=1.5, size=1.4)
    mat('plaster', '#57565a', .9, tex=wall, height=noise(512, 512, 60, 3, 3), depth=.35, size=2.2)
    mat('ceiling', '#5b5958', .95, tex=.5 + (wall - .5) * .4, size=3)
    mat('band', '#5a5756', .9, tex=.5 + (wall - .5) * .4, size=2)
    mat('frame', '#45444c', .42)
    mat('floor', tex=tiles(), height=tiles(True), depth=1.6, rough=.26, size=2.4)
    p, h = close_grain('#2a241c', '#3c3327', 5)
    mat('panel-lip', '#8a7768', .4)
    mat('seam', '#1a1718', .6)
    mat('seam-lit', '#6a5a4c', .5)
    mat('panel', tex=p, height=h, depth=.04, rough=.42, size=(1.6, .7))
    p, h = close_grain('#524230', '#735c46', 9)
    worn(mat('table', tex=p, rough=.36, size=(1.6, .8), coat=.3), .52, .20)
    p, h = close_grain('#6c5a54', '#8f7a72', 9)
    worn(mat('table-far', tex=p, rough=.3, size=(1.6, .8), coat=.3), .46, .16)       # by the window: its polish holds the evening
    p, h = close_grain('#50433e', '#6c5c56', 9)
    worn(mat('table-left', tex=p, rough=.3, size=(1.6, .8), coat=.3), .46, .16)
    mat('chair-steel', '#34323a', .34, metal=.4)
    mat('steel-rim', '#75727c', .4, glow=.10)
    mat('table-rim', '#a48873', .4)
    p, h = close_grain('#3c2c22', '#5a4535', 14)
    mat('ply', tex=p, height=h, depth=.4, rough=.68, size=(.8, .36))
    mat('ply-edge', '#93755f', .5)
    p, h = close_grain('#4e4036', '#705d4e', 21)
    mat('shelf', tex=p, height=h, depth=.6, rough=.55, size=(1.4, .4))
    p, h = close_grain('#5c4737', '#7f6550', 25)
    mat('board-frame', tex=p, rough=.55, size=(1.4, .3))
    s = noise(512, 512, 6, 31, 5)
    vein = np.exp(-((noise(512, 512, 3, 33, 5) - .5) / .012) ** 2) * noise(512, 512, 6, 34, 2)
    mat('stone-front', '#47433f', .3, tex=.47 + (s - .5) * .14, size=1.4)
    mat('stone', '#8a817b', .13, tex=.47 + (s - .5) * .14 + (noise(512, 512, 70, 32, 2) - .5) * .1 + vein * .22, size=1.4)
    mat('stone-lip', '#77716e', .3)
    mat('rail', '#2d2927', .45)
    mat('black', '#1c1b1f', .35)
    mat('gloss', '#0b0b0e', .12, coat=.5)
    mat('iron', '#1e1d22', .4, metal=.5)
    mat('case', '#242325', .28)
    mat('steel', tex=shine('#1f1d1d', '#b0a69d', 3, .85), rough=.26, metal=.2, size=1, glow=.06)
    mat('body', '#17161a', .2, coat=.4)
    mat('head', tex=polished(1), rough=.2, size=1, glow=.05)
    mat('tray-front', tex=polished(2), rough=.2, size=1, glow=.05)
    grain = .5 + (noise(512, 512, 60, 42, 2, (40, .4)) - .5) * .2
    mat('steel-head', '#2f2d2f', .24, tex=grain, size=.6)
    mat('steel-dark', '#746e6d', .32, metal=.35, tex=grain, size=.5)
    mat('chrome', tex=shine('#0d0c0e', '#efe7dd', 2, 1), rough=.14, metal=.25, size=1, glow=.09)          # polished: it has some light wherever it stands
    mat('splash', tex=splash(), rough=.2, size=1, glow=.05)
    mat('edge', '#5a544d', .3, glow=.6)                                   # the thin lit line along every polished edge
    mat('digits', '#f0e6d8', glow=1.1)
    mat('glass', '#a5a8b4', .06, alpha=.07)
    mat('glass-jar', tex=blown('#c9c3bc', .16), rough=.08, size=1, coat=.4)
    mat('glass-sheen', tex=sheen_(), rough=.08, size=1, glow=.3)
    mat('case-back', tex=reflected(), rough=.2, size=1, glow=.1)
    mat('side', '#1b1a1d', .3)
    mat('glass-smoke', tex=blown('#77706c', .5), rough=.08, size=1, coat=.4)
    low = .42 + (noise(512, 256, 12, 55, 4, (5, .8)) - .5) * .9
    mat('glass-low', '#474a60', .2, alpha=.32, tex=np.clip(low, .1, 1), size=(2.4, .8))
    mat('glass-shelf', '#6d6b6c', .1, alpha=.3)
    mat('strip', '#ffe6c8', glow=6)
    mat('bulb', '#ffe0b4', glow=16)
    mat('shade-in', '#d9b490', .55, glow=.35)
    mat('china', '#ab9f95', .24, coat=.4)
    mat('china-dark', '#7d7571', .3, coat=.4)
    mat('tray', '#a38e7b', .5)
    mat('paper', '#d8cabd', .85)
    leaves_ = np.clip(.44 + .22 * (np.random.default_rng(6).random((32, 1), np.float32) - .5) + .10 * (noise(256, 32, 6, 73, 2) - .5), 0, 1)
    mat('leaves', '#a89a8c', .85, tex=leaves_.astype(np.float32), size=(.4, .022))
    mat('page', tex=page(), rough=.85, size=1)
    mat('page-ruled', tex=page(True), rough=.85, size=1)
    mat('card', '#a09286', .8, tex=.5 + (n5 - .5) * .15, size=.3)
    mat('sleeve', '#6f5b4b', .85, tex=.5 + (n5 - .5) * .15, size=.2)
    mat('board', tex=menu(), rough=.88, size=1)
    mat('sign', tex=small_sign(), rough=.88, size=1)
    mat('poster-a', tex=poster(0), rough=.7, size=1)
    mat('poster-b', tex=poster(1), rough=.7, size=1)
    mat('poster-c', tex=poster(2), rough=.7, size=1)
    mat('box-label', tex=poster(3), rough=.7, size=1)
    mat('label', tex=poster(4), rough=.8, size=1)
    mat('tin-label', tex=poster(5), rough=.75, size=1)
    mat('note', '#9a8f88', .9, tex=.5 + (n5 - .5) * .2, size=.4)
    mat('crust', tex=crust(), rough=.42, size=1, coat=.15)
    mat('bun', tex=pastry('#55331f', '#b07e53', '#eec79a', 1), rough=.5, size=1)
    mat('pie', tex=pastry('#55301d', '#ac784c', '#eec79a', 2), rough=.5, size=1)
    mat('choc', tex=pastry('#2a1a13', '#553726', '#c9b09a', 3), rough=.88, size=1)
    mat('tart', tex=pastry('#2a120b', '#6b3a20', '#c99663', 4), rough=.4, size=1)
    fold = np.repeat((.46 + .11 * np.sin(np.arange(64) / 64 * math.tau))[None], 16, 0).astype(np.float32)
    mat('liner', '#8c6447', .75, tex=fold, size=1)
    mat('liner-dark', '#5e4334', .8, tex=fold, size=1)
    mat('beans', '#2b1b14', .6, tex=noise(256, 256, 40, 51, 2), size=.12)
    mat('sugar', '#7f746a', .9)
    mat('bottle', '#15161a', .12, coat=.5)
    mat('leaf', '#4d5b42', .5)
    mat('flask', tex=flask(), rough=.2, size=1, glow=.12)
    for i, c in enumerate(('#4a3a36', '#2f3b47', '#6e5a43', '#5c2f2a', '#3f4a3c', '#8a7a68')):
        mat(f'book{i}', c, .7, tex=.5 + (n5 - .5) * .25, size=.3)
    mat('cup-edge', '#6b625d', .4)
    mat('leather', '#4a3128', .5, tex=.5 + (n5 - .5) * .3, size=.6)


def worn(m, middle, swing):
    """Polish that is worn along the grain: a picture of roughness in long streaks, so that a light smears with the wood."""
    n = .7 * noise(512, 256, 40, 71, 3, (30, .6)) + .3 * noise(512, 256, 5, 72, 3, (3, 1))
    nt = m.node_tree
    t = nt.nodes.new('ShaderNodeTexImage')
    t.image = image(m.name + '-r', np.clip(middle + (n - .5) * swing * 2, .05, 1), data=True)
    nt.links.new(t.outputs['Color'], nt.nodes['Principled BSDF'].inputs['Roughness'])
    return m


def close_grain(dark, light, seed, w=1024, h=512):
    """Close, quiet grain along the picture's width: fine streaks, a slow change of tone, short dark pores."""
    a, b = noise(w, h, 90, seed, 3, (60, .6)), noise(w, h, 5, seed + 1, 3, (5, .6))
    pores = np.clip((noise(w, h, 220, seed + 2, 1, (16, .9)) - .74) * 5, 0, 1)
    return mix(dark, light, np.clip(.5 + (a - .5) * 1.0 + (b - .5) * .8 - pores * .35, 0, 1)), a - pores * .5


# Polished metal shows the room in hard bands. A lit surface here has one soft reflection of the whole room, so the bands are drawn.

def shine(dark, light, seed, hard):
    """What a polished round thing shows: upright bands of black and light. `spin` lays it round something turned."""
    r = np.random.default_rng(seed)
    w = 512
    x = np.arange(w) / w
    t = np.full(w, .22)
    for c, q, v in ((.06, .035, .95), (.12, .02, .0), (.20, .05, .42), (.27, .012, .9), (.33, .05, .04), (.43, .03, .6), (.49, .015, 1), (.53, .03, .02), (.63, .06, .5), (.70, .012, .95), (.76, .045, .06), (.87, .05, .45), (.94, .02, .0)):
        k = np.clip((q - np.abs((x - c + .5) % 1 - .5)) / .008, 0, 1)
        t = t * (1 - k) + v * k
    t = t * hard + (1 - hard) * .4 + (noise(w, 64, 120, seed, 2, (.4, 20)) - .5) * .06 + r.normal(0, .005, w)
    return mix(dark, light, np.clip(t, 0, 1))


def spin(ob, k=1):
    """Lay a picture once (or k times) round something turned about its own z."""
    me = ob.data
    uv = me.uv_layers['UVMap'].data
    z = [v.co.z for v in me.vertices]
    lo, hi = min(z), max(max(z), min(z) + 1e-6)
    for p in me.polygons:
        c = math.atan2(p.center.y, p.center.x)
        for li in p.loop_indices:
            q = me.vertices[me.loops[li].vertex_index].co
            a = math.atan2(q.y, q.x) if q.x * q.x + q.y * q.y > 1e-10 else c
            a = c + (a - c + math.pi) % math.tau - math.pi
            uv[li].uv = (a / math.tau * k, (q.z - lo) / (hi - lo))
    return ob


def polished(kind):
    """The machine's front (1) and its drip tray's (2): dark, with the counter's light and a window lying along it."""
    w, h = 768, 128
    x, y = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    n = noise(w, h, 4, 140 + kind, 4, (3, .5))
    a = mix('#2b2a2c', '#55504f', np.clip(.25 + (n - .5) * 1.3 + (y - .5) * .5, 0, 1))
    slant = lambda c, q, s: np.clip((q - np.abs(x - c - (y - .5) * s)) / .01, 0, 1)
    for c, q, s, v in ((.07, .03, .05, .10), (.33, .10, -.08, .055), (.62, .05, -.08, .09), (.70, .012, -.08, .12), (.88, .05, .05, .06)):
        a = a + (slant(c, q, s) * v * .55 * (.5 + y * .6))[..., None]
    for c, q, v in ((.05, .03, .30), (.93, .05, .16)) if kind == 1 else ((.07, .05, .22), (.90, .05, .1)):
        a = a + (np.clip((q - np.abs(y - c)) / .03, 0, 1) * v * (.6 + .8 * n))[..., None]
    return np.clip(a, 0, 1)


def blown(colour, clear):
    """Glass that is round: seen through in the middle, with bright upright streaks where it turns to a lamp."""
    w = 256
    x = np.arange(w) / w
    t = np.full(w, clear)
    for c, q, v in ((.04, .012, .9), (.09, .035, .42), (.24, .01, .7), (.31, .04, .36), (.47, .012, .85), (.55, .03, .4), (.71, .01, .8), (.79, .04, .36), (.95, .012, .6)):
        k = np.clip((q - np.abs((x - c + .5) % 1 - .5)) / .01, 0, 1)
        t = np.maximum(t, v * k)
    out = np.empty((64, w, 4), np.float32)
    out[..., :3] = mix(colour, '#fff4e6', np.clip((t - clear) * 1.3, 0, 1))[None]
    out[..., 3] = t[None] * np.linspace(1, .75, 64)[:, None]
    return out


def sheen_():
    """What a flat pane shows of the room: broad slanting veils with sharp sides, faint drops of light. A see-through picture."""
    w, h = 768, 384
    x, y = np.meshgrid(np.arange(w) / w, np.arange(h) / h)
    r = np.random.default_rng(51)
    t = np.full((h, w), .035)
    for c, q, v in ((.10, .025, .13), (.16, .008, .2), (.38, .05, .09), (.47, .010, .2), (.66, .03, .12), (.72, .006, .22), (.90, .04, .1)):
        k = np.clip((q - np.abs(x - c + (y - .5) * .05)) / .006, 0, 1)
        t = np.maximum(t, v * k * (1 - .55 * y))
    for _ in range(120):
        a, b, q = r.uniform(0, 1), r.uniform(0, 1), r.uniform(.6, 1.6) / w
        t = np.maximum(t, .42 * r.uniform(.3, 1) * (np.hypot(x - a, (y - b) / 2) < q))
    out = np.empty((h, w, 4), np.float32)
    out[..., :3], out[..., 3] = linear_free('#c9ccd6'), t * (.75 + .5 * noise(w, h, 4, 52, 3))
    return out


def reflected():
    """The case's back pane: clear enough to see the wall through, with the dim room lying in it. A see-through picture."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 768, 384
    r = random.Random(53)
    im = Image.new('L', (w, h), 60)
    d = ImageDraw.Draw(im)
    for _ in range(34):
        x, y, a, b = r.uniform(0, w), r.uniform(0, h), r.uniform(6, 60), r.uniform(20, 150)
        d.rectangle([x, y, x + a, y + b], fill=r.choice((20, 40, 80, 100, 130)))
    for _ in range(26):
        x, y, q = r.uniform(0, w), r.uniform(0, h), r.uniform(1.5, 4)
        d.ellipse([x - q, y - q, x + q, y + q], fill=r.randint(170, 255))
    t = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    t = np.clip(t * .9 + (noise(w, h, 5, 54, 4) - .5) * .4, 0, 1)
    return np.concatenate([mix('#1c1c22', '#55555f', t), (.58 + .3 * t)[..., None]], 2)


def flask():
    """Dark enamel, turned: one sharp upright light on the right of what the painter sees, a faint one on the left."""
    u = np.arange(512) / 512
    t = .10 + .10 * np.exp(-((u - .69) / .07) ** 2)
    for c, q, v in ((.815, .007, 1), (.845, .02, .22), (.545, .005, .6), (.30, .006, .8), (.10, .01, .5)):
        t = np.maximum(t, v * np.clip((q - np.abs(u - c)) / .003, 0, 1))
    return np.repeat(mix('#1a1a1e', '#c4c2ca', np.clip(t, 0, 1))[None], 64, 0)


def splash():
    """The polished plate behind the groups, with the room's soft shapes and the handles' long shadows in it."""
    from PIL import Image, ImageDraw, ImageFilter
    r = random.Random(9)
    w, h = 768, 256
    dark, light = Image.new('L', (w, h)), Image.new('L', (w, h))
    d, e = ImageDraw.Draw(dark), ImageDraw.Draw(light)
    for x in (150, 205, 320, 372, 520, 575, 660):
        q = r.uniform(18, 40)
        d.polygon([(x, 0), (x + q, 0), (x + q * .8 - 24, 90), (x + q - 80, 215), (x - 78, 225), (x - 20, 80)], fill=r.randint(150, 245))
    for x in (185, 440):                                                   # the groups' round bodies upside down
        d.ellipse([x - 62, 20, x + 62, 120], fill=190)
    d.rectangle([0, 0, w, 22], fill=230)
    for _ in range(44):
        x, y, a = r.uniform(0, w), r.uniform(110, 252), r.uniform(20, 120)
        e.line([(x, y), (x + a * .5, y - a * .10), (x + a, y - a * r.uniform(.05, .3))], fill=r.randint(60, 230), width=r.choice([1, 1, 2, 3, 6]), joint='curve')
    for x0, a in ((40, 14), (268, 40), (330, 6), (600, 26), (700, 5)):            # upright bits of window
        e.polygon([(x0, 40), (x0 + a, 30), (x0 + a - 14, 236), (x0 - 14, 240)], fill=r.randint(70, 120))
    f = lambda i, s: np.asarray(i.filter(ImageFilter.GaussianBlur(s)), np.float32) / 255
    y = np.linspace(0, 1, h)[:, None]
    n = noise(w, h, 5, 44, 4, (.7, 2))
    a = mix('#2b2826', '#8f847a', np.clip(.05 + y * .62 + (n - .5) * .9, 0, 1))
    return np.clip(a * (1 - .72 * f(dark, 4))[..., None] + f(light, 1.3)[..., None] * np.array([.36, .34, .32], np.float32), 0, 1)


def tiles(height=False):
    """Slate squares of 60 cm, each its own shade."""
    w, k = 1024, 4
    r = np.random.default_rng(17)
    y, x = np.mgrid[0:w, 0:w]
    c = w // k
    e = np.minimum(np.minimum(x % c, c - 1 - x % c), np.minimum(y % c, c - 1 - y % c))
    joint = np.clip((e - 1.5) / 2.5, 0, 1).astype(np.float32)
    n = noise(w, w, 7, 18, 5)
    if height:
        return joint * .8 + n * .2
    tone = r.uniform(.8, 1.16, (k, k)).astype(np.float32)[y // c, x // c]
    return mix('#2e2d31', '#6c696f', np.clip((n - .15) * .95, 0, 1)) * (tone * (.4 + .6 * joint))[..., None]


# -- handwriting -----------------------------------------------------------------------------------------------------------------

GLYPH = {
    'a': '4 4 1 4 0 2 1 0 3 .6 4 3|4 4 3.9 1 4.6 0', 'b': '0 8 .1 0|0 3 2 4 4 2 3 0 0 .5', 'c': '4 3.5 2 4 0 2 1.5 0 4 .6', 'd': '4 8 4 0|4 3 2 4 0 2 1 0 4 1',
    'e': '0 2 4 2.4 3 4 1 3.8 0 2 1 0 4 .7', 'f': '3.6 7.4 2 8 1.3 6 1.3 0|0 4 3 4.2', 'g': '4 4 1 4 0 2 1 .2 3.7 1.2|4 4 3.9 -2 2 -3 0 -2', 'h': '0 8 0 0|0 2.5 2 4 4 3 4 0',
    'i': '.5 4 .5 0|.5 5.8 .7 6', 'j': '1.5 4 1.5 -2 0 -3|1.5 5.8 1.7 6', 'k': '0 8 0 0|3.6 4 0 1.8|.8 2.2 3.8 0', 'l': '0 8 0 1 .8 0', 'm': '0 4 0 0|0 2.5 1.5 4 2.5 3 2.5 0|2.5 2.5 4 4 5 3 5 0',
    'n': '0 4 0 0|0 2.5 2 4 3.6 3 3.6 0', 'o': '2 4 0 2.4 .8 0 3 0 4 2 3 3.8 1.8 4', 'p': '0 4 0 -3|0 3 2 4 4 2.4 2.6 0 0 .6', 'r': '0 4 0 0|0 2 1.4 3.8 3 3.8', 's': '3.4 3.8 1.5 4 .4 3 3 1.4 2.4 .1 0 .3',
    't': '1.5 7 1.5 .8 2.4 0 3.4 .5|0 4.6 3.2 4.7', 'u': '0 4 0 1 1.4 0 3.6 1.4|3.6 4 3.6 0', 'v': '0 4 1.8 0|1.8 0 3.6 4', 'w': '0 4 1.2 0|1.2 0 2.5 3|2.5 3 3.8 0|3.8 0 5 4', 'y': '0 4 0 1.6 1.6 .6 3.6 2|3.6 4 3.4 -2 1.5 -3 0 -2.4',
    'z': '0 4 3.4 4|3.4 4 0 0|0 0 3.6 0', 'q': '4 4 1 4 0 2 1 .2 4 1|4 4 4 -3', 'x': '0 4 3.4 0|3.4 4 0 0',
    'E': '4 8 0 8|0 8 0 0|0 0 4 0|0 4.2 3 4.2', 'F': '4 8 0 8|0 8 0 0|0 4.2 3 4.2', 'L': '0 8 0 0|0 0 4 0', 'D': '0 8 0 0|0 8 3 7.4 4.6 4 3 .6 0 0', 'V': '0 8 2.4 0|2.4 0 4.8 8', 'R': '0 8 0 0|0 8 3.4 7.6 3.4 4.6 0 4.2|1.4 4.2 4.2 0',
    'P': '0 8 0 0|0 8 3.6 7.6 3.6 4.4 0 4', 'M': '0 0 0 8|0 8 2.6 3|2.6 3 5.2 8|5.2 8 5.2 0', 'C': '4.6 7 2.6 8 0 4.4 2 0 4.8 1', 'T': '0 8 5 8|2.5 8 2.5 0', 'B': '0 8 0 0|0 8 3.2 7.6 3 4.6 0 4.3|0 4.3 4 3.6 3.6 .4 0 0', 'S': '4 7.2 2 8 .4 6.2 3.8 2.8 2.4 0 0 .8',
    'H': '0 8 0 0|4.4 8 4.4 0|0 4 4.4 4', 'A': '0 0 2.4 8|2.4 8 4.8 0|.9 3 4 3', 'O': '2.4 8 0 4.4 1.8 0 4.6 2.6 4.2 6.8 2.2 8', 'W': '0 8 1.4 0|1.4 0 3 6|3 6 4.6 0|4.6 0 6 8', 'I': '0 8 0 0', 'G': '4.4 7 2.4 8 0 4 2.2 0 4.4 1 4.4 3.6 2.6 3.6',
    '0': '2 8 0 4 2 0 4 4 2 8', '1': '.4 6.6 2 8|2 8 2 0', '2': '0 6.6 2 8 3.8 6 0 0|0 0 4 0', '3': '0 7.4 2.4 8 3.4 6 1.4 4.4 3.8 2.4 2 0 0 .6', '4': '2.8 8 0 2.6|0 2.6 4 2.6|3 5 3 0', '5': '3.8 8 .4 8|.4 8 .2 4.6 2.6 5 3.8 2.4 2 0 0 .6',
    '6': '3.4 8 .6 4.4 .4 1.4 2.2 0 3.8 2 2 4 .4 2.4', '7': '0 8 4 8|4 8 1.4 0', '8': '2 4.4 .4 6.2 2 8 3.6 6.2 2 4.4 0 2 2 0 4 2 2 4.4', '9': '3.6 6 2 8 .2 6 1.8 4.2 3.6 6 3.2 0', '.': '0 .1 .3 0', '-': '0 3 2.6 3.2', '&': '4 0 .8 6.4 2 8 2.8 6.4 0 2.2 1.6 0 4 3'}


def write(d, text, x, y, size, r, fill=200, width=2, slant=.12, wob=.35):
    """Chalk letters drawn stroke by stroke; y is the base line. Returns where the text ends."""
    k = size / 8
    for ch in text:
        if ch == ' ':
            x += 3.4 * k
            continue
        g = GLYPH[ch]
        sx, dy = r.uniform(.88, 1.12), r.uniform(-.5, .5) * k
        w = 0
        for st in g.split('|'):
            v = [float(q) for q in st.split()]
            pts = [((a + r.gauss(0, wob * .5)) * sx, b + r.gauss(0, wob * .5), 0) for a, b in zip(v[::2], v[1::2])]
            w = max(w, max(p[0] for p in pts))
            if len(pts) > 2:
                pts = [(p.x, p.y) for p in spline(pts, .45)]
            line = [(x + (p[0] + p[1] * slant) * k, y - p[1] * k + dy) for p in pts]
            d.line(line, fill=int(fill * r.uniform(.8, 1.1)), width=width, joint='curve')
        x += (w + 1.5) * k
    return x


def chalk(mask, ground='#191a1e', ink='#c9c4c0', seed=0):
    from PIL import ImageFilter
    a = np.asarray(mask.filter(ImageFilter.GaussianBlur(.5)), np.float32) / 255
    h, w = a.shape
    a = a * np.clip(.35 + 1.1 * noise(w, h, 180, seed + 1, 2), 0, 1)
    sm = np.clip(noise(w, h, 4, seed + 2, 4, (3, .8)) - .42, 0, 1) * .22 + (noise(w, h, 90, seed + 3, 2) - .5) * .03
    return np.clip(mix(ground, ink, np.clip(a + sm, 0, 1)), 0, 1)


BW, BH, BOARD = 1.168, .503, (2.487, 1.718)              # the slate inside its frame; its south-west lower corner (y, z)


def menu():
    """The menu: drinks on the left of a chalk line, food on the right."""
    from PIL import Image, ImageDraw
    r = random.Random(5)
    w = 1024
    h = round(w * BH / BW)
    im = Image.new('L', (w, h))
    d = ImageDraw.Draw(im)
    write(d, 'Coffee', 190, 62, 40, r, 190, 3)
    d.line([(180, 74), (260, 70), (345, 76)], fill=120, width=2)
    for i, (t, p) in enumerate((('Espresso', '3.50'), ('Flat white', '4.80'), ('Doppio', '4.20'), ('Vienna', '5.50'), ('Rosetta latte', '5.20'), ('Pour over', '6.00'))):
        y = 124 + i * 39 + r.uniform(-3, 3)
        e = write(d, t, 34 + r.uniform(-5, 5), y, 30, r, 200, 2)
        for x in range(int(e) + 12, 330, 17):
            d.line([(x, y - 2), (x + 5, y - 2)], fill=80, width=2)
        write(d, p, 340 + r.uniform(-6, 6), y, 28, r, 185, 2)
    # a big steaming cup, and what the students scribbled round it
    write(d, 'Rainy', 425, 74, 48, r, 170, 2, .3)
    write(d, 'day', 470, 122, 40, r, 170, 2, .3)
    cup = [(436, 208), (446, 262), (478, 278), (512, 262), (522, 208)]
    d.line(cup, fill=170, width=2)
    d.ellipse([436, 196, 522, 220], outline=170, width=2)
    d.arc([512, 214, 548, 254], -90, 100, fill=160, width=2)
    d.arc([418, 262, 542, 298], 10, 170, fill=150, width=2)
    for k in range(3):
        d.line([(458 + k * 20 + 5 * math.sin(j * .8 + k), 190 - j * 5) for j in range(9)], fill=130, width=2)
    write(d, 'free refill', 420, 326, 22, r, 150, 2)
    write(d, 'before 9', 440, 354, 22, r, 150, 2)
    e = write(d, 'ask about our beans', 40, 372, 25, r, 170, 2, .25)
    d.line([(40, 384), (160, 380), (e, 386)], fill=120, width=2)
    write(d, 'oat - soy', 54, 418, 22, r, 140, 2)
    for k in range(5):                                                   # a sprig
        d.line([(420 + k * 22, 418 - k * 6), (434 + k * 22, 398 - k * 6), (446 + k * 22, 410 - k * 6)], fill=130, width=2)
    d.line([(300, 424), (540, 392)], fill=130, width=2)
    d.line([(588, 26), (590, 424)], fill=190, width=2)
    write(d, 'Pastries', 640, 72, 40, r, 200, 3)
    d.line([(628, 84), (720, 88), (838, 82)], fill=130, width=2)
    for i, (t, p) in enumerate((('butter croissant', '5'), ('almond', '6'), ('Apple pie', '7'), ('Choc muffin', '5.5'), ('Potato and leek', '9'), ('Bread and butter', '4'), ('Soup of the day', '11'))):
        y = 116 + i * 40 + r.uniform(-4, 4)
        write(d, t, 622 + r.uniform(-5, 5), y, 27, r, 200 if i % 2 else 170, 2)
        write(d, p, 940 + r.uniform(-8, 4), y, 26, r, 180, 2)
    write(d, 'pay it forward', 640, 422, 22, r, 150, 2, .25)
    d.arc([860, 396, 930, 430], 20, 330, fill=130, width=2)
    return chalk(im, seed=61)


def small_sign():
    from PIL import Image, ImageDraw
    r = random.Random(8)
    im = Image.new('L', (256, 448))
    d = ImageDraw.Draw(im)
    for i, (t, s) in enumerate((('today', 46), ('soup', 54), ('& toast', 46), ('9.50', 54))):
        write(d, t, 40 + r.uniform(-8, 8), 96 + i * 74, s, r, 210, 4, .15)
    d.line([(36, 344), (120, 356), (214, 340)], fill=170, width=4)
    write(d, 'yum', 70, 414, 40, r, 170, 3, .2)
    return chalk(im, '#1b1b1d', '#d0c6bc', 63)


def page(ruled=False):
    """Handwritten notes: small wavy lines of ink."""
    from PIL import Image, ImageDraw
    r = random.Random(20 + ruled)
    im = Image.new('L', (512, 768))
    d = ImageDraw.Draw(im)
    words_ = 'the rain on the quad is still going so read the next chapter again and make a list of what we know then ask her about the lamp notes from the lecture on tides and light'.split()
    y = 70
    while y < 730:
        if ruled:
            d.line([(20, y + 5), (492, y + 5)], fill=70, width=1)
        x = 40 + (r.random() < .2) * 40
        stop = r.uniform(300, 470)
        while x < stop:
            x = write(d, r.choice(words_), x, y, 19, r, 215, 2, .2) + 9
        y += 32 if ruled else 40
    a = np.asarray(im, np.float32) / 255
    n = noise(512, 768, 4, 71 + ruled, 4)
    return mix('#b9aca1', '#332e2d', np.clip(a * .8 + (n - .5) * .14, 0, 1))


def poster(kind):
    from PIL import Image, ImageDraw, ImageFilter
    r = random.Random(40 + kind)
    w, h = (256, 384) if kind != 3 else (256, 320)
    base = Image.new('RGB', (w, h), ('#7d736d', '#a89c93', '#8f847c', '#89786a', '#b0a190', '#948779')[kind])
    d = ImageDraw.Draw(base)
    dark, mid = '#3a3432', '#6b605a'
    if kind == 0:                                        # tall trees and a tower, ink on grey
        d.rectangle([22, 22, w - 22, h - 22], fill='#8d827b')
        for i in range(9):
            x = 36 + i * 22 + r.uniform(-5, 5)
            t = r.uniform(60, 190)
            d.polygon([(x, h - 60), (x + 5, t), (x + 12, t + 8), (x + 18, h - 60)], fill=r.choice(['#5a504b', '#6d625c', '#473f3c']))
        d.rectangle([22, h - 66, w - 22, h - 22], fill='#544a46')
        base = base.filter(ImageFilter.GaussianBlur(1.2))
    elif kind == 1:                                      # a printed notice
        d.text((28, 28), 'OPEN LATE', fill=mid, font=face(32))
        d.text((30, 66), 'all through exam weeks', fill='#7b6f68', font=face(14))
        rows = ('Mon  7 - 23', 'Tue  7 - 23', 'Wed  7 - 24', 'Thu  7 - 24', 'Fri  8 - 22', 'Sat  9 - 20', 'Sun  9 - 18')
        for i, t in enumerate(rows):
            d.text((30, 98 + i * 20), t, fill='#6f645e', font=face(13))
            d.text((140, 98 + i * 20), ('soup', 'pie', 'quiz 19h', 'open mic', 'soup', 'waffles', 'leftovers')[i], fill='#857972', font=face(13))
        d.rectangle([28, 250, 228, 252], fill=mid)
        for i, t in enumerate(('Lost: one grey scarf,', 'much loved. Ask at', 'the counter, please.')):
            d.text((40, 268 + i * 22), t, fill='#8c6b66', font=face(15))
    elif kind == 2:
        d.rectangle([26, 60, w - 26, 200], fill=mid)
        d.ellipse([80, 84, 176, 180], fill='#a2968c')
        for i in range(6):
            d.rectangle([30, 230 + i * 20, 200 - r.uniform(0, 60), 236 + i * 20], fill=mid)
    elif kind == 3:                                      # the coffee sack box on the pastry case
        d.rectangle([0, 0, w, 118], fill='#4a3a32')
        for i in range(26):
            x, y = r.uniform(10, w - 30), r.uniform(8, 100)
            s = r.uniform(12, 24)
            d.ellipse([x, y, x + s * 1.3, y + s], fill=r.choice(['#2b1d17', '#6d513f', '#372720']))
            d.line([(x + 3, y + s / 2), (x + s * 1.3 - 3, y + s / 2)], fill='#8b6c56', width=2)
        d.text((24, 134), 'QUAD', fill=dark, font=face(48))
        d.text((24, 186), 'ROASTERS', fill=dark, font=face(26))
        for i in range(4):
            d.rectangle([24, 232 + i * 18, 150 - r.uniform(0, 40), 239 + i * 18], fill=mid)
        d.ellipse([172, 210, 232, 270], outline=dark, width=4)
        d.polygon([(202, 218), (190, 262), (214, 262)], fill=mid)
    elif kind == 5:                                      # a tea tin's paper
        d.rectangle([12, 12, w - 12, h - 12], outline='#6b5a4c', width=4)
        d.rectangle([12, 60, w - 12, 150], fill='#5d4a40')
        d.text((44, 72), 'LEAF', fill='#c9b9a6', font=face(60))
        d.text((60, 172), 'black tea', fill=dark, font=face(26))
        for i in range(5):
            d.text((36, 226 + i * 24), ('second flush', 'steep 4 min', 'keep it dry', 'lot 1183', 'net 120 g')[i], fill=mid, font=face(17))
    else:                                                # a bottle's or tin's label
        d.rectangle([10, 10, w - 10, h - 10], outline=dark, width=5)
        d.text((38, 40), 'No. 7', fill=dark, font=face(56))
        d.polygon([(128, 120), (70, 230), (186, 230)], outline=dark, width=6)
        d.ellipse([104, 160, 152, 208], fill=mid)
        for i in range(5):
            d.rectangle([40, 262 + i * 20, 210 - r.uniform(0, 50), 269 + i * 20], fill=mid)
    a = np.asarray(base, np.float32) / 255
    return a * (.86 + .28 * noise(w, h, 6, 80 + kind, 4))[..., None]


def face(size):
    from PIL import ImageFont
    return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)


# -- the skin of the pastries --------------------------------------------------------------------------------------------------------

def crust():
    """A croissant's skin: u runs along it and crosses one rolled layer in each eighth, v goes round it."""
    w, h, k = 1024, 256, 8
    y, x = np.mgrid[0:h, 0:w]
    f = (x % (w // k)) / (w // k)
    n, s = noise(w, h, 24, 91, 4, (1, .6)), noise(w, h, 10, 92, 3, (.35, 5))
    t = np.clip(.40 + .38 * np.sin(np.clip(f * 1.12, 0, 1) * math.pi) ** .6 * (.55 + .5 * s) + (n - .5) * .8, 0, 1)
    a = mix('#5a3521', '#b07f56', t)
    over = np.clip(np.sin(f * math.pi) * 1.3 - .25, 0, 1)
    back = np.exp(-((y / h - .74) / .13) ** 2)                                   # its upper side
    broken = np.clip((noise(w, h, 26, 93, 3, (.5, 3)) - .50) * 9, 0, 1)
    hi = np.clip(np.clip((s - .5) * 3, 0, 1) * over * .45 + back * broken * over * .95, 0, 1)
    a = a * (1 - hi[..., None] * .75) + np.array(linear_free('#eec79a'), np.float32) * hi[..., None] * .75
    a *= (1 - .66 * np.exp(-(f / .032) ** 2) - .45 * np.exp(-((1 - f) / .04) ** 2))[..., None]
    a *= (1 - .30 * np.exp(-((y / h - .24) / .20) ** 2))[..., None]                # and its belly is dark
    return np.clip(a, 0, 1)


def pastry(dark, main, light, kind):
    """The top of a round pastry seen from above; its rim is at the picture's edge."""
    from PIL import Image, ImageDraw, ImageFilter
    w = 256
    y, x = np.mgrid[0:w, 0:w] / (w / 2) - 1
    rr = np.hypot(x, y)
    n = noise(w, w, 7, 100 + kind, 4)
    t = np.clip(.62 + (n - .5) * 1.1 - np.clip(rr - .72, 0, 1) * 1.6, 0, 1)
    a = mix(dark, main, t)
    r = random.Random(kind)
    m = Image.new('L', (w, w))
    d = ImageDraw.Draw(m)
    if kind == 3:                                         # cream threads over chocolate
        for i in range(70):
            cx, cy, g, ln = r.uniform(20, 236), r.uniform(20, 236), r.uniform(0, 6.3), r.uniform(9, 24)
            d.line([(cx, cy), (cx + math.cos(g) * ln * .6, cy + math.sin(g) * ln * .6), (cx + math.cos(g + .7) * ln, cy + math.sin(g + .7) * ln)], fill=r.randint(130, 255), width=r.choice([4, 6, 8]), joint='curve')
    elif kind == 4:
        for i in range(-3, 4):
            d.line([(128 + i * 36 - 100, 0), (128 + i * 36 + 100, 256)], fill=255, width=9)
            d.line([(128 + i * 36 + 100, 0), (128 + i * 36 - 100, 256)], fill=255, width=9)
    else:
        for i in range(22 if kind == 1 else 18):
            q, u = r.uniform(0, 6.3), r.uniform(0, 80)
            cx, cy = 128 + math.cos(q) * u, 128 + math.sin(q) * u
            ln, g = r.uniform(16, 46), q + r.uniform(1, 2)
            d.line([(cx - math.cos(g) * ln, cy - math.sin(g) * ln), (cx + 5, cy + 5), (cx + math.cos(g) * ln, cy + math.sin(g) * ln)], fill=255, width=r.choice([4, 6, 9]), joint='curve')
    k = np.asarray(m.filter(ImageFilter.GaussianBlur(1.3 if kind > 2 else 1.6)), np.float32) / 255 * (.55 + .7 * n)
    k = np.clip(k * (.95 if kind > 2 else .8) * (rr < .92), 0, 1)
    a = a * (1 - k[..., None]) + np.array(linear_free(light), np.float32) * k[..., None]
    if kind < 3:                                          # and a few darker cracks beside the light ridges
        dk = np.roll(np.roll(k, 6, 0), 6, 1) * (1 - k)
        a *= (1 - .95 * np.clip(dk * 1.5, 0, 1))[..., None]
    a *= (1 - .22 * np.clip((rr - .55) / .4, 0, 1))[..., None]
    return np.clip(a, 0, 1)


# -- shapes of this place --------------------------------------------------------------------------------------------------------------

def sheet(name, m, P, uv, wrap=False, caps=False):
    """A grid of points P[i][j] with its own picture places uv(i, j) (0 to 1). wrap: the last j joins the first."""
    ni, nj = len(P), len(P[0])
    v = [q for row in P for q in row]
    f, U = [], []
    for i in range(ni - 1):
        for j in range(nj if wrap else nj - 1):
            k = (j + 1) % nj
            f.append((i * nj + j, i * nj + k, (i + 1) * nj + k, (i + 1) * nj + j))
            U += [uv(i, j), uv(i, j + 1), uv(i + 1, j + 1), uv(i + 1, j)]
    if caps:
        for i, o in ((0, -1), (ni - 1, 1)):
            f.append(tuple(i * nj + j for j in range(nj))[::o])
            U += [uv(i, 0)] * nj
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in v], [], f)
    me.materials.append(m)
    layer = me.uv_layers.new(name='UVMap')
    layer.data.foreach_set('uv', [c for q in U for c in q])
    me.polygons.foreach_set('use_smooth', [True] * len(f))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def lumps(p, size, seed):
    return mnoise.noise(Vector(p) / size + Vector((seed * 3.7, seed * 1.3, seed * 7.1)))


def croissant(at, turn, long=.16, fat=.036, bend=100, seed=0, tip=0):
    """Rolled layers, thick in the middle, each lapping over the next, bent like a horn. Lies on z = 0 of `at`."""
    nu, nv, k = 56, 20, 5
    r = random.Random(seed)
    arc = math.radians(bend)
    rad = long / (2 * math.sin(arc / 2)) if bend > 5 else 9
    P = []
    for i in range(nu + 1):
        t = i / nu * 2 - 1
        a = t * arc / 2
        c = Vector((rad * math.sin(a), rad * math.cos(a) - rad * math.cos(arc / 2) * .5 - rad * .5, 0))
        ax = Vector((math.sin(a), math.cos(a), 0))
        env = fat * (max(0, 1 - abs(t) ** 1.9)) ** .8 + .006
        row = []
        for j in range(nv):
            q = math.tau * j / nv
            s = (t * .5 + .5) * k + .42 * math.sin(q) * (1 if t < 0 else -1)
            f = s - math.floor(s)
            g = f if t > 0 else 1 - f                                 # layers face the tips
            lap = .90 + .14 * (1 - g) ** .8 if g > .08 else .90 + 1.64 * g
            rr = env * lap * (1 + .1 * lumps((c.x, c.y, q * .02), .02, seed))
            z = math.sin(q) * rr * .92
            row.append(c + ax * (math.cos(q) * rr * 1.12) + Vector((0, 0, max(z, -env * .55) + env * .55)))
        P.append(row)
    ob = sheet('croissant', mat('crust'), P, lambda i, j: (((i / nu) * k + .42 * math.sin(math.tau * j / nv) * (1 if i < nu / 2 else -1)) / 8 + .05, j / nv), True, True)
    return move(ob, at, (r.uniform(-4, 4), tip, turn))


def cupcake(at, r0, r1, h, dome, top, liner, seed=0, pleats=22, rough=.12, frill=0, turn=0):
    """A muffin or pie: a pleated case or crust, and a lumpy top."""
    rd = random.Random(seed)
    n = pleats * 2
    case = []
    for i, (t, w) in enumerate(((0, 0), (0, .96), (.02, 1), (.5, 1), (1, 1), (1.02, .97))):
        rr = r0 + (r1 - r0) * t
        case.append([Vector((math.cos(a) * rr * w * (1 + (.035 * (1 if j % 2 else -1) if i > 1 else 0)), math.sin(a) * rr * w * (1 + (.035 * (1 if j % 2 else -1) if i > 1 else 0)), h * t)) for j, a in ((j, math.tau * j / n) for j in range(n))])
    a = sheet('cup', liner, case, lambda i, j: (j / 2, i / 5), True)
    nr, na = 13, 40
    P = []
    for i in range(nr + 1):
        t = i / nr                                                   # from the rim's underside over the edge to the middle
        q = math.pi * .5 * (t * 1.25 - .25)
        rr, z = r1 * 1.07 * math.cos(q) ** .85, h * 1.0 + dome * math.sin(max(q, -.3))
        row = []
        for j in range(na):
            b = math.tau * j / na
            e = 1 + (frill * (.6 + .4 * math.cos(b * 16)) if t < .2 else 0)
            p = Vector((math.cos(b) * rr * e, math.sin(b) * rr * e, z))
            crumb = lumps(p, .0075, seed + 9) * (.0016 if top.name in ('choc', 'tart') else .0012)
            row.append(p + Vector((0, 0, 1)) * lumps(p, .017, seed) * rough * dome * 1.6 + Vector((p.x, p.y, 0)) * lumps(p, .022, seed + 5) * rough + Vector((p.x, p.y, p.z - h + .01)).normalized() * crumb)
        P.append(row)
    b = sheet('top', top, P, lambda i, j: (.5 + .5 * math.cos(math.tau * j / na) * min(1, 1.12 - i / nr * 1.12), .5 + .5 * math.sin(math.tau * j / na) * min(1, 1.12 - i / nr * 1.12)), True)
    o = join('muffin', [a, b])
    return move(o, at, (0, 0, turn))


def loaf(at, size, top, turn=0, seed=0, rough=.1):
    """A long lumpy cake."""
    w, d, h = size
    P = []
    for i in range(13):
        q = math.pi / 2 * (i / 12)
        row = []
        for j in range(36):
            b = math.tau * j / 36
            c, s = math.cos(b), math.sin(b)
            p = Vector((math.copysign(abs(c) ** .7, c) * w / 2 * math.cos(q) ** .6, math.copysign(abs(s) ** .7, s) * d / 2 * math.cos(q) ** .6, h * math.sin(q)))
            row.append(p * (1 + lumps(p, .018, seed) * rough))
        P.append(row)
    o = sheet('loaf', top, P, lambda i, j: (.5 + .5 * math.cos(math.tau * j / 36) * (1 - i / 12), .5 + .5 * math.sin(math.tau * j / 36) * (1 - i / 12)), True)
    return move(o, at, (0, 0, turn))


def dish(at, w, d, h=.014, r=.012, m=None, turn=0):
    """A shallow tray with a raised rim."""
    m = m or mat('tray')
    P = []
    for k, z in ((0, .001), (-.004, 0), (0, h * .5), (.006, h), (.003, h + .002), (0, h), (-.006, .004), (-.03, .004)):
        c = []
        for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
            for i in range(4):
                a = math.radians(a0 + i * 30)
                c.append(Vector((sx * (w / 2 - r) + math.cos(a) * (r + k), sy * (d / 2 - r) + math.sin(a) * (r + k), z)))
        P.append(c)
    o = sheet('dish', m, P, lambda i, j: (j / 16, i / 7), True, True)
    return move(o, at, (0, 0, turn))


def jar(at, r, h, inside=None, level=.75, lid=None, glass='glass-jar', knob=False, sides=20):
    o = [spin(lathe('jar', mat(glass), [(0, .002), (r * .94, .002), (r, .012), (r, h * .9), (r * .9, h)], sides)), lathe('jar', mat('edge'), [(r * .9, h - .0002), (r * .92, h + .0012), (r * .945, h - .0014)], sides)]
    if inside:
        o.append(lathe('jar', mat(inside), [(0, .005), (r * .9, .005), (r * .92, h * level), (r * .5, h * level + .006), (0, h * level + .008)], sides))
    if lid:
        p = [(0, h), (r * .98, h), (r * 1.02, h + .006), (r * .98, h + .022), (r * .5, h + .03), (0, h + .031)]
        o.append(lathe('jar', mat(lid), p, sides))
        if knob:
            o.append(ball('jar', mat(lid), r * .24, (0, 0, h + .036), seg=10))
    return move(o, at)


def bottle(at, r, h, label=True, m='bottle', turn=0):
    o = [tube('bt', mat('edge'), [(r * 1.0 * math.cos(a), r * 1.0 * math.sin(a), z) for a, z in ((math.radians(-52), h * .1), (math.radians(-52), h * .52))], .0008, 5), lathe('bt', mat(m), [(0, 0), (r * .95, 0), (r, .006), (r, h * .56), (r * .9, h * .64), (r * .42, h * .74), (r * .34, h * .78), (r * .34, h * .9), (r * .42, h * .9), (r * .42, h), (0, h)], 24)]
    if label:
        o.append(wrap('bt', mat('label'), r * 1.012, h * .14, h * .48, turn, 150))
    return move(o, at)


def wrap(name, m, r, z0, z1, turn, wide, n=14, r2=None):
    """A label bent round something turned; `turn` is the compass way it looks, `wide` its angle. r2: radius at the top."""
    a0 = math.radians(90 - turn + wide / 2)
    P = [[Vector((math.cos(a0 - math.radians(wide) * j / n) * q, math.sin(a0 - math.radians(wide) * j / n) * q, z)) for j in range(n + 1)] for q, z in ((r, z0), (r2 or r, z1))]
    return sheet(name, m, P, lambda i, j: (1 - j / n, i))


def picture(name, m, x, y0, y1, z0, z1, frame=None, deep=.018, w=.012, tilt=0):
    """Something flat on the chalkboard's wall (looking east), y0 < y1 its south and north side."""
    o = []
    if frame:
        o += [box(name, mat(frame), (0, y0 - w, z0 - w), (deep, y1 + w, z0), .002), box(name, mat(frame), (0, y0 - w, z1), (deep, y1 + w, z1 + w), .002),
              box(name, mat(frame), (0, y0 - w, z0), (deep, y0, z1), .002), box(name, mat(frame), (0, y1, z0), (deep, y1 + w, z1), .002)]
    d = deep * .55 if frame else .003
    o.append(put(name, [(d, y0, z0), (d, y1, z0), (d, y1, z1), (d, y0, z1)], [(0, 1, 2, 3)], m, uv=lambda p, n: ((p.y - y0) / (y1 - y0), (p.z - z0) / (z1 - z0))))
    ob = join(name, o) if len(o) > 1 else o[0]
    if tilt:
        c = Vector((0, (y0 + y1) / 2, z1))
        ob.data.transform(Matrix.Translation(c) @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Translation(-c))
    ob.location.x = x
    return ob


def grass(at, h=.12, n=14, seed=0, spread=.6, w=.006):
    """Long pointed leaves from one root."""
    r = random.Random(seed)
    v, f = [], []
    for i in range(n):
        a, e, ln = r.uniform(0, 6.3), r.uniform(.05, spread), h * r.uniform(.6, 1.1)
        o, s = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        k = len(v)
        for t in (0, .35, .7, 1):
            c = Vector(at) + o * (ln * e * (t + t * t * .6)) + Vector((0, 0, ln * (t - .22 * e * t * t)))
            q = w * (1 - t) ** .7 * (1.2 if t else .8)
            v += [c - s * q, c + o * (-q * .5), c + s * q]
        for b in range(3):
            f += [(k + b * 3, k + b * 3 + 1, k + b * 3 + 4, k + b * 3 + 3), (k + b * 3 + 1, k + b * 3 + 2, k + b * 3 + 5, k + b * 3 + 4)]
    return put('grass', v, f, mat('leaf'), smooth=True)


# -- the quad outside ---------------------------------------------------------------------------------------------------------------------

def drops():
    """Rain on tall glass: thin unbroken runs with a bright drop at the lower end, and small sharp drops between them. A see-through picture."""
    from PIL import Image, ImageDraw
    w, k = 1024, 2                                                             # drawn twice as large, for clean thin lines
    r = random.Random(23)
    im = Image.new('L', (w * k, w * k))
    d = ImageDraw.Draw(im)

    def drop(x, y, q, v, long=1.5):
        for dy in (-w, 0, w):
            d.ellipse([(x - q) * k, (y + dy - q * long) * k, (x + q) * k, (y + dy + q * long) * k], fill=v)
    for _ in range(34):
        x, y, n = r.uniform(4, w - 4), r.uniform(0, w), r.uniform(120, 620)
        v, a, b, c = r.randint(22, 58), r.uniform(0, 6), r.uniform(1, 4), r.uniform(.8, 3)
        on = lambda t: x + b * math.sin(t * .017 + a) + c * math.sin(t * .043 + a * 3)
        for dy in (-w, 0):
            d.line([(on(t) * k, (y + t + dy) * k) for t in range(0, int(n * .55), 6)], fill=int(v * .6), width=1)
            d.line([(on(t) * k, (y + t + dy) * k) for t in range(int(n * .5), int(n), 6)], fill=v, width=r.choice([1, 2]))
        drop(on(n), (y + n) % w, r.uniform(.75, 1.15), r.randint(200, 255), 1.9)
        for _ in range(int(n / 26)):
            t = r.uniform(0, n)
            drop(on(t), (y + t) % w, r.uniform(.4, .75), r.randint(120, 240), r.uniform(1.6, 3))
    for _ in range(2500):
        drop(r.uniform(4, w - 4), r.uniform(0, w), r.choice([.35, .4, .45, .5, .6, .8]), r.randint(90, 255), r.uniform(1.1, 1.9))
    a = np.asarray(im.resize((w, w), Image.LANCZOS), np.float32) / 255
    out = np.empty((w, w, 4), np.float32)
    out[..., :3] = linear_free('#d8dcec')
    out[..., 3] = np.clip(a * 1.1 + .008, 0, 1)
    return out


def quad():
    """The wet evening behind the glass: one picture to the north, drawn from where the painter saw things, one to the east."""
    from PIL import Image, ImageDraw, ImageFilter
    X0, X1, Z0, Z1 = -17.0, 9.0, -.3, 10.7
    W_, H_ = 2048, 1024
    k = W_ / (X1 - X0)
    col = lambda c: np.array(linear_free(c), np.float32)

    def at(px, py):
        p = VIEW.on(px, py, 'y', FAR)
        return (p.x - X0) * k, (Z1 - p.z) / (Z1 - Z0) * H_
    r = random.Random(12)
    X, Y = np.meshgrid(np.arange(W_), np.arange(H_))
    hz = at(960, 298)[1]
    a = mix('#25272f', '#40424f', np.clip((Y / hz) ** 1.5 * .85 + (noise(W_, H_, 5, 111, 4, (2, 1)) - .5) * .35, 0, 1))

    def lay_on(shape, colour, soft, tone=None, strength=1):
        nonlocal a
        m = np.asarray(shape.filter(ImageFilter.GaussianBlur(soft)), np.float32)[..., None] / 255 * strength
        c = col(colour) * (1 if tone is None else tone[..., None])
        a = a * (1 - m) + c * m

    def poly(points, colour, soft=2.2, tone=None, strength=1):
        im = Image.new('L', (W_, H_))
        ImageDraw.Draw(im).polygon(points, fill=255)
        lay_on(im, colour, soft, tone, strength)
    mott = .8 + .4 * noise(W_, H_, 26, 115, 4)
    # far roofs on the right, then the long sandstone wing on the left with its roof line running down to the right
    poly([at(1000, 222), at(1022, 210), at(1060, 203), at(1100, 200), at(1330, 194), at(1500, 176), at(1640, 178), at(1642, 150), at(1900, 146), at(1902, 182), at(2440, 170), at(2440, 330), at(960, 330), at(960, 226)], '#2a2a34', 3, mott)
    left = [at(*p) for p in ((520, 60), (690, 98), (752, 86), (772, 92), (800, 108), (804, 100), (816, 100), (818, 112), (850, 122), (852, 94), (856, 94), (858, 118), (886, 128), (889, 140), (916, 138), (918, 122), (932, 122), (934, 137), (960, 142), (985, 160), (999, 200), (999, 320))]
    poly([(0, left[0][1] - 40)] + left + [(0, left[-1][1])], '#20202a', 1.8, mott)
    poly([at(520, 110), at(690, 118), at(752, 106), at(886, 146), at(886, 156), at(752, 124), at(690, 136), at(520, 130)], '#3a3c48', 1.8, mott, .85)
    for k_, c_ in ((26, '#393a46'), (58, '#30313b'), (92, '#33343e'), (126, '#2d2e37')):                # its ledges, one under each row of windows
        poly([at(520, 122 + k_), at(690, 130 + k_), at(752, 120 + k_), at(960, 156 + k_), at(960, 161 + k_), at(752, 126 + k_), at(690, 137 + k_), at(520, 129 + k_)], c_, 1.3, mott, .6)
    im = Image.new('L', (W_, H_))
    d = ImageDraw.Draw(im)
    for px in range(560, 950, 23):                                     # dim rows of windows
        for row in range(4):
            x, yy = at(px, 150 + row * 30 + (px - 690) * .10)
            d.rectangle([x, yy, x + 9, yy + 15], fill=r.randint(40, 150))
    lay_on(im, '#464450', 1.4)

    leaf, fine = [noise(W_, H_, 26, 131 + i, 5, (1, 2)) for i in range(2)], noise(W_, H_, 150, 135, 3, (1, 2))

    def tree(px, py, w, h, tone='#1b1b22', i=0, dense=1.0):
        """Foliage: a round mass whose edge breaks up into leaves."""
        nonlocal a
        x, y = at(px, py)
        x1, y1 = at(px + w, py + h)
        e = 1 - ((X - x) / (x1 - x)) ** 2 - ((Y - y) / (y1 - y)) ** 2
        m = np.clip((e * 1.0 + .12 + (leaf[i % 2] - .5) * 1.9 + (fine - .5) * 3.0) * 1.1, 0, 1)[..., None] * dense * (e > -1.2)[..., None]
        a = a * (1 - m) + col(tone) * (.8 + .5 * leaf[1 - i % 2])[..., None] * m
    for t in ((620, 235, 80, 80), (735, 262, 50, 52), (800, 240, 52, 70), (862, 250, 48, 62), (925, 235, 40, 70), (985, 205, 22, 48)):
        tree(*t, '#191920', int(t[0]))
    for t in ((1095, 190, 32, 40), (1090, 260, 42, 55), (1130, 235, 50, 90)):
        tree(*t, '#20202a', int(t[0]), .85)
    for t in ((1165, 130, 55, 70), (1190, 215, 60, 100), (1255, 90, 60, 70), (1260, 210, 55, 110), (1210, 160, 60, 70), (1370, 160, 80, 150), (1520, 190, 90, 130), (1650, 150, 110, 150), (1790, 210, 100, 110), (1900, 140, 120, 170), (2040, 200, 110, 120), (2160, 150, 130, 160), (2300, 200, 120, 130), (2410, 150, 120, 170)):
        tree(*t, '#1c1c23', int(t[0] / 5), .92)
    im = Image.new('L', (W_, H_))
    d = ImageDraw.Draw(im)
    for px, w in ((1108, 3), (1150, 5), (1178, 4), (1235, 6), (1262, 4), (1300, 6), (800, 3), (905, 3), (1655, 8), (1905, 9), (2165, 9), (2400, 9)):                    # trunks
        (x, y0), (x1, y1) = at(px, 215), at(px + 2, 328)
        d.polygon([(x - w * .6, y0), (x + w * .6, y0), (x1 + w, y1), (x1 - w, y1)], fill=235)
    lay_on(im, '#131318', 1.5)
    poly([(0, at(0, 306)[1]), at(700, 308), at(1000, 312), at(1400, 306), (W_, at(0, 304)[1]), (W_, at(0, 326)[1]), (0, at(0, 326)[1])], '#1a1a20', 3, mott)
    # the wet ground, brushed with the sky's light
    ya = at(960, 325)[1]
    rip = noise(W_, H_, 30, 113, 4, (16, .5))
    pool = noise(W_, H_, 9, 114, 4, (8, .7))
    t = np.clip((Y - ya) / (H_ - ya), 0, 1)
    tone = np.clip(.3 + (pool - .5) * 1.3 + (rip - .5) * 1.1, 0, 1)
    ground = mix('#1f1f25', '#3e3c46', tone * (1 - t) + .34 * t)                  # it runs out in the paving's own tone
    g = np.clip((Y - ya) / 6, 0, 1)[..., None]
    a = a * (1 - g) + ground * g
    # lamps: where, how big, colour, a post or not; each is drawn again on the wet ground
    glow, halo, wet = (Image.new('RGB', (W_, H_)) for _ in range(3))
    g1, g2, g4 = (ImageDraw.Draw(q) for q in (glow, halo, wet))
    post = Image.new('L', (W_, H_))
    g3 = ImageDraw.Draw(post)
    warm, pink, cold = '#ffb27c', '#e0808c', '#a4b4da'
    dim = lambda c, f: tuple(int(int(c[i:i + 2], 16) * f) for i in (1, 3, 5))
    lamps = [(796, 276, 4.5, warm, 1), (729, 253, 4, warm, 0), (867, 264, 3.2, '#e8a880', 0), (876, 294, 4, warm, 0), (1005, 214, 3.6, '#ffc890', 0), (990, 271, 3, pink, 0), (1044, 286, 6.5, warm, 0), (1133, 262, 4.5, '#ffb8a0', 1),
             (1117, 302, 4, warm, 0), (1148, 286, 2.6, cold, 0), (1187, 286, 3.4, warm, 0), (998, 305, 3, warm, 0), (1229, 303, 3, warm, 0), (1240, 262, 4, '#a87468', 0), (1268, 267, 4, '#a87468', 0), (1211, 311, 2.4, cold, 0), (1066, 307, 2.4, warm, 0),
             (1086, 304, 2.2, warm, 0), (1185, 310, 2.4, cold, 0), (916, 288, 2.2, pink, 0), (1048, 266, 3, '#9a5f5a', 0), (690, 270, 4, warm, 0), (640, 290, 4.5, warm, 1), (560, 262, 4, warm, 0), (1330, 270, 4.5, warm, 1), (1400, 300, 4, warm, 0), (1500, 280, 4.5, warm, 1), (1600, 300, 3.4, warm, 0), (1700, 268, 5, warm, 1), (1815, 292, 4, '#e8a880', 0), (1930, 274, 5, warm, 1), (2050, 298, 4, pink, 0), (2200, 270, 5.5, warm, 1), (2330, 290, 4.5, warm, 0)]
    for px, py, s, c, pole in lamps:
        x, yy = at(px, py)
        g1.ellipse([x - s, yy - s, x + s, yy + s], fill=c)
        g2.ellipse([x - s * 3.6, yy - s * 3.6, x + s * 3.6, yy + s * 3.6], fill=c)
        yb = at(px, 331)[1]
        for _ in range(int(7 + s * 2)):
            q = r.uniform(0, 1) ** 1.1
            w, j = s * r.uniform(.5, 1.3) * (1 - q * .4), r.gauss(0, 1.6)
            z = yb + q * (30 + 11 * s)
            g4.rectangle([x - w + j, z, x + w + j, z + r.uniform(2, 6)], fill=dim(c, .95 * (1 - q * .55)))
        if pole:
            g3.rectangle([x - 1.4, yy + s + 1, x + 1.4, at(px, 334)[1]], fill=235)
    for px, py, w, h, c in ((705, 190, 4, 17, '#96745c'), (768, 212, 6, 13, '#8e6f58'), (787, 216, 6, 13, '#c69a78'), (939, 183, 3.4, 12, '#b08a6a'), (951, 185, 3, 12, '#c79b78'), (838, 294, 11, 30, '#3f4659'), (936, 306, 7, 7, '#6d788a'),
                            (1000, 300, 5, 30, '#38312f'), (1190, 292, 9, 26, '#352d2e'), (700, 250, 6, 10, '#80634f')):
        x, yy = at(px, py)
        g1.rectangle([x - w * .7, yy - h * .7, x + w * .7, yy + h * .7], fill=c)
    x, yy = at(838, 294)
    g3.rectangle([x - 1.5, yy - 18, x + 1, yy + 18], fill=120)
    # the big lantern on the right
    (x, yy), (_, yb) = at(1221, 206), at(1221, 373)
    q = .62
    g1.polygon([(x - 13 * q, yy - 15 * q), (x + 13 * q, yy - 15 * q), (x + 8 * q, yy + 14 * q), (x - 8 * q, yy + 14 * q)], fill='#ffe2ba')
    g2.ellipse([x - 40, yy - 40, x + 40, yy + 40], fill='#e8b07c')
    g3.rectangle([x - 10 * q, yy + 12 * q, x + 10 * q, yy + 16 * q], fill=255)
    g3.polygon([(x - 4.6, yy + 16 * q), (x + 4.6, yy + 16 * q), (x + 7, yb), (x - 7, yb)], fill=255)
    g3.polygon([(x - 6, yb - 60), (x + 6, yb - 60), (x + 11, yb), (x - 11, yb)], fill=255)
    g3.line([(x - 15 * q, yy - 17 * q), (x, yy - 25 * q), (x + 15 * q, yy - 17 * q)], fill=255, width=3)
    lit = Image.new('RGB', (W_, H_))                                       # each post has its own lamp's light down one side, and a pool at its foot
    g5 = ImageDraw.Draw(lit)
    for i in range(60):
        v = i / 59
        z = yy + 20 * q + (yb - yy - 24 * q) * v
        g5.line([(x - 4.4 - 2 * v, z), (x - 4.4 - 2 * v, z + (yb - yy) / 58)], fill=dim('#d8a078', .42 * (1 - .75 * v)), width=2)
    g5.ellipse([x - 40, yb - 4, x + 40, yb + 7], fill=dim('#d8a078', .10))
    for px, py, s, c, pole in lamps:
        if pole:
            (x_, y_), y2 = at(px, py), at(px, 334)[1]
            g5.line([(x_ - 2.2, y_ + s + 1), (x_ - 2.2, y2)], fill=dim(c, .26), width=1)
    f = lambda i, s: np.asarray(i.filter(ImageFilter.GaussianBlur(s)), np.float32) / 255
    m = f(post, 1.1)[..., None]
    a = a * (1 - m) + col('#0d0d12') * m
    a = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255      # out of focus: the drops on the glass are what is sharp
    a = np.clip(a + f(lit, 1.4) + f(halo, 15) * .30 + f(glow, 2.2) * 1.15 + f(glow, 8) * .7 + f(wet, 3.4) * .5, 0, 1)
    mat('quad', tex=a, rough=1, glow=1.0)
    put('quad-north', [(X0, FAR, Z0), (X1, FAR, Z0), (X1, FAR, Z1), (X0, FAR, Z1)], [(0, 1, 2, 3)], mat('quad'), uv=lambda p, n: ((p.x - X0) / (X1 - X0), (p.z - Z0) / (Z1 - Z0)))
    # east, seen through the door: the same evening, mirrored so that it meets the first at the corner
    E1 = X1 - .02
    Y0, Y1 = -9.0, FAR
    fold = 3.5                                                             # turned back on itself once, to keep its scale
    for name, a0, b0, u0, u1 in (('quad-east', Y1, fold, .98, .42), ('quad-east-2', fold, Y0, .42, .90)):
        put(name, [(E1, a0, Z0), (E1, b0, Z0), (E1, b0, Z1), (E1, a0, Z1)], [(0, 1, 2, 3)], mat('quad'), uv=lambda p, n, a0=a0, b0=b0, u0=u0, u1=u1: (u0 + (a0 - p.y) / (a0 - b0) * (u1 - u0), (p.z - Z0) / (Z1 - Z0)))
    put('quad-south', [(E1, Y0, Z0), (EAST, Y0, Z0), (EAST, Y0, Z1), (E1, Y0, Z1)], [(0, 1, 2, 3)], mat('quad'), uv=lambda p, n: (.90 - (E1 - p.x) / (X1 - X0), (p.z - Z0) / (Z1 - Z0)))      # and round the last corner
    # wet paving right up to the glass
    w = noise(512, 512, 6, 121, 5)
    mat('paving', tex=mix('#1f1f25', '#33323b', np.clip(.32 + (w - .5) * 1.2 + (noise(512, 512, 24, 122, 3, (3, .6)) - .5) * .5, 0, 1)), glow=1.0, size=4)
    put('paving', [(X0, NORTH + .14, -.03), (X1, NORTH + .14, -.03), (X1, FAR, -.03), (X0, FAR, -.03)], [(0, 1, 2, 3)], mat('paving'))
    put('paving-east', [(EAST + .14, Y0, -.03), (X1, Y0, -.03), (X1, NORTH + .14, -.03), (EAST + .14, NORTH + .14, -.03)], [(0, 1, 2, 3)], mat('paving'))


# -- the room ----------------------------------------------------------------------------------------------------------------------------------

SILL, HEAD, T = .885, 3.155, .14
NPANES = [(WEST, -2.194), (-2.10, -.577), (-.47, 1.95), (2.09, EAST - .02)]         # window wall: x from, to
DOOR = (.55, 1.5)                                                                     # street door in the east wall: y from, to
EPANES = [(-1.95, .43), (1.62, 3.1), (3.2, 4.68)]                                     # low east windows
EPANES2 = [(5.1, 7.2), (7.34, NORTH - .05)]


def glass(name, pts, m='rain'):
    ax = 0 if abs(pts[0][0] - pts[1][0]) > .01 else 1
    return put(name, pts, [(0, 1, 2, 3)], mat(m), uv=lambda p, n: (p[ax], p.z))


def room():
    m = mat
    mat('rain', tex=drops(), rough=.4, size=(1.7, 1.7), glow=.6)
    mat('duct', '#55545a', .34, metal=.3)
    box('floor', m('floor'), (WEST, SOUTH, -.05), (EAST, NORTH + T, 0))
    # ceilings: low over the counter, high by the glass
    box('ceiling-low', m('ceiling'), (-.15, SOUTH, LOW), (EAST + T, END, LOW + .08))
    box('ceiling-drop', m('band'), (-.15, END - .1, LOW), (EAST + T, END, TOP))
    box('ceiling-high', m('ceiling'), (WEST - .1, END - .1, TOP), (EAST + T, NORTH + T, TOP + .08))
    for y in (6.4, 7.95):
        box('beam', m('iron'), (WEST, y - .06, TOP - .09), (EAST, y + .06, TOP), .005)
    # dark timbers under the low ceiling, a black track with spots that are off, a round duct under the high one
    for y in (-1.85, -.95, -.2, .95, 1.75, 2.55, 3.55, 4.2):
        box('beam', m('panel'), (0, y - .045, LOW - .1), (EAST, y + .045, LOW), .004, along='x')
        box('beam', m('panel-lip'), (0, y + .0445, LOW - .1005), (EAST, y + .0462, LOW - .098))
    x, z = 1.72, LOW - .115
    o = [box('tk', m('black'), (x - .018, -1.7, z), (x + .018, 3.9, z + .02), .003)]
    for i, y in enumerate((-1.3, -.55, .4, 1.4, 2.2, 3.1)):
        c = [lathe('tk', m('black'), [(0, 0), (.034, 0), (.036, .004), (.036, .11), (.024, .125), (0, .125)], 24), lathe('tk', m('gloss'), [(0, -.0005), (.029, -.0005)], 20), lathe('tk', m('edge'), [(.0335, -.001), (.0368, -.001), (.0368, .0012), (.0335, .0012)], 24)]
        move(c, (x + .03, y, z - .14), (0, 28 if i % 2 else -24, 0))
        o += c + [tube('tk', m('black'), [(x, y, z + .005), (x, y, z - .06)], .008, 8)]
    join('track', o)
    o = [tube('duct', m('duct'), [(WEST, 7.2, TOP - .24), (EAST, 7.2, TOP - .24)], .15, 32)]
    for i in range(9):
        q = WEST + .5 + i * .78
        o.append(tube('duct', m('steel-dark'), [(q - .012, 7.2, TOP - .24), (q + .012, 7.2, TOP - .24)], .155, 32))
    for q in (-1.2, 1.4, 3.6):
        o.append(tube('duct', m('black'), [(q, 7.2, TOP - .1), (q, 7.2, TOP)], .006, 6))
    join('duct', o)
    box('wall-counter', m('wall'), (-.15, SOUTH - .15, 0), (0, END, LOW + .02))
    box('wall-back', m('plaster'), (WEST - .15, END - .15, 0), (-.15, END, TOP))
    box('wall-back-e', m('plaster'), (-.15, END - .01, 0), (0, END + .002, LOW))
    box('wall-west', m('wall'), (WEST - .15, END - .15, 0), (WEST, NORTH + T, TOP))
    box('wall-south', m('plaster'), (-.15, SOUTH - .15, 0), (EAST + T, SOUTH, LOW + .02))
    # window wall to the north
    fr = m('frame')
    box('north-top', m('band'), (WEST, NORTH, HEAD + .085), (EAST + T, NORTH + T, TOP), .004)
    n = [box('f', fr, (WEST, NORTH - .02, HEAD), (EAST, NORTH + T, HEAD + .085), .006),
         box('f', fr, (WEST, NORTH - .05, SILL - .055), (EAST, NORTH + T, SILL), .008),
         box('f', fr, (WEST, NORTH - .02, 0), (EAST, NORTH + T, .15), .006)]
    n += [box('f', m('note'), (WEST, NORTH - .0525, SILL - .006), (EAST, NORTH - .049, SILL + .001)), box('f', m('note'), (WEST, NORTH - .0225, .142), (EAST, NORTH - .019, .151))]
    e = [q for p in NPANES for q in p]
    for a, b in list(zip(e[1::2], e[2::2])) + [(EAST - .02, EAST + T)]:
        n.append(box('f', fr, (a, NORTH - .03, 0), (b, NORTH + T, HEAD + .02), .008))
    join('frames-north', n)
    for x0, x1 in NPANES:
        glass('glass', [(x0, NORTH + .05, SILL), (x1, NORTH + .05, SILL), (x1, NORTH + .05, HEAD), (x0, NORTH + .05, HEAD)])
        glass('glass-low', [(x0, NORTH + .05, .15), (x1, NORTH + .05, .15), (x1, NORTH + .05, SILL - .05), (x0, NORTH + .05, SILL - .05)], 'glass-low')
    # the east wall: low windows, the glass door, tall windows at the north end
    o = []
    for z0, z1, y0, y1 in ((0, .5, SOUTH, DOOR[0] - .07), (0, .5, DOOR[1] + .07, END), (2.12, LOW + .02, SOUTH, END)):
        o.append(box('w', m('plaster'), (EAST, y0, z0), (EAST + T, y1, z1)))
    o.append(box('w', m('plaster'), (EAST, SOUTH, .5), (EAST + T, EPANES[0][0] - .07, 2.12)))
    o.append(box('w', m('plaster'), (EAST, EPANES[2][1] + .07, .5), (EAST + T, END, 2.12)))
    o.append(box('w', m('band'), (EAST, END, HEAD + .085), (EAST + T, NORTH + T, TOP)))
    o.append(box('w', m('plaster'), (EAST, END - .1, LOW), (EAST + T, EPANES2[0][0] - .07, HEAD + .09)))
    o.append(box('w', m('plaster'), (EAST, END, 0), (EAST + T, EPANES2[0][0] - .07, LOW)))
    join('wall-east', o)
    f = [box('f', fr, (EAST - .03, SOUTH + .18, .47), (EAST + T, DOOR[0] - .07, .53), .006), box('f', fr, (EAST - .03, DOOR[1] + .07, .47), (EAST + T, EPANES[2][1] + .07, .53), .006),
         box('f', fr, (EAST - .02, SOUTH + .18, 2.07), (EAST + T, EPANES[2][1] + .07, 2.14), .006)]
    for y0, y1 in ((EPANES[0][0] - .07, EPANES[0][0]), (EPANES[0][1], DOOR[0]), (DOOR[1], EPANES[1][0]), (EPANES[1][1], EPANES[2][0]), (EPANES[2][1], EPANES[2][1] + .07)):
        f.append(box('f', fr, (EAST - .02, y0, 0 if y1 == DOOR[0] or y0 == DOOR[1] else .5), (EAST + T, y1, 2.1), .006))
    a, b = EPANES2[0][0] - .07, NORTH + T
    for z0, z1 in ((0, .15), (SILL - .055, SILL), (HEAD, HEAD + .085)):
        f.append(box('f', fr, (EAST - .02, a, z0), (EAST + T, b, z1), .006))
    for y0, y1 in ((a, a + .07), (EPANES2[0][1], EPANES2[1][0])):
        f.append(box('f', fr, (EAST - .02, y0, 0), (EAST + T, y1, HEAD + .02), .006))
    join('frames-east', f)
    x = EAST + .05
    for y0, y1 in EPANES:
        glass('glass', [(x, y0, .53), (x, y1, .53), (x, y1, 2.07), (x, y0, 2.07)])
    for y0, y1 in EPANES2:
        glass('glass', [(x, y0, SILL), (x, y1, SILL), (x, y1, HEAD), (x, y0, HEAD)])
        glass('glass-low', [(x, y0, .15), (x, y1, .15), (x, y1, SILL - .05), (x, y0, SILL - .05)], 'glass-low')
    # the street door, hung at its south side
    w = DOOR[1] - DOOR[0]
    d = [box('d', fr, (-.022, .006, .008), (.022, .09, 2.06), .004), box('d', fr, (-.022, w - .09, .008), (.022, w - .006, 2.06), .004),
         box('d', fr, (-.022, .09, .008), (.022, w - .09, .24), .004), box('d', fr, (-.022, .09, 1.97), (.022, w - .09, 2.06), .004),
         put('d', [(0, .09, .24), (0, w - .09, .24), (0, w - .09, 1.97), (0, .09, 1.97)], [(0, 1, 2, 3)], m('rain'), uv=lambda p, n: (p.y, p.z))]
    for s in (-1, 1):
        d.append(tube('d', m('board-frame'), [(s * .02, w - .045, .85), (s * .065, w - .045, .87), (s * .065, w - .045, 1.33), (s * .02, w - .045, 1.35)], .011, 10))
    d.append(box('d', m('note'), (-.012, .32, 1.42), (-.004, .64, 1.60), .001))
    d.append(words('d', m('gloss'), 'OPEN', .085, (-.0135, .48, 1.51), (90, 0, -90), .0005))
    dr = join('door-cafe', d)
    dr.location = (EAST + .06, DOOR[0], 0)
    mark(dr, part='door-cafe', motion='hinge', axis='y', amount=1.6, open=0)
    way('university', (EAST, sum(DOOR) / 2, 0), 270, 'door-cafe', (w, 2.06))
    box('mat', m('black'), (EAST - .75, DOOR[0] + .05, 0), (EAST - .06, DOOR[1] - .05, .012), .004)
    box('cornice', m('band'), (EAST - .06, SOUTH, LOW - .07), (EAST, END - .1, LOW), .012)
    box('cornice', m('band'), (0, SOUTH, LOW - .07), (EAST, SOUTH + .06, LOW), .012)
    # skirting
    for p, q in (((-.0, SOUTH, 0), (EAST, SOUTH + .016, .11)), ((0, CY1 + .02, 0), (.016, END, .11)), ((WEST, END, 0), (0, END + .016, .11)), ((WEST, END, 0), (WEST + .016, NORTH, .11)),
                 ((EAST - .016, SOUTH, 0), (EAST, DOOR[0] - .08, .11)), ((EAST - .016, DOOR[1] + .08, 0), (EAST, EPANES2[0][0] - .07, .11))):
        box('skirting', m('iron'), p, q, .004)


# -- the counter ------------------------------------------------------------------------------------------------------------------------------------

def counter():
    m = mat
    x = CX - .035
    s = [box('c', m('stone'), (.002, CY0, CT - .05), (CX, CY1, CT), .007, 3)]
    s[0].data.materials.append(m('stone-front'))                              # its edge faces the dark room
    for f in s[0].data.polygons:
        f.material_index = int(f.normal.z < .75)
    s.append(box('c', m('stone-lip'), (CX - .0045, CY0, CT - .0018), (CX - .0012, CY1 - .004, CT - .0002)))
    s.append(box('c', m('panel'), (.02, CY0, CT - .125), (x, CY1 - .03, CT - .052), .003, along='y'))
    s.append(box('c', m('rail'), (.02, CY0, .1), (x - .032, CY1 - .05, CT - .12)))
    s.append(box('c', m('black'), (.02, CY0, 0), (x - .06, CY1 - .09, .1)))
    s.append(box('c', m('panel'), (x - .03, CY0, .1), (x, CY1 - .03, .185), .003, along='y'))
    s.append(box('c', m('panel'), (x - .03, CY0, CT - .165), (x, CY1 - .03, CT - .125), .003, along='y'))
    # panels sunk between flat stiles, two of the joints read off the painting; a small moulding catches the light round each
    cuts = [VIEW.on(px, 640, 'x', x).y for px in (350, 377, 700, 713)]
    joints = [CY0, -1.37, -.54, .29, 1.12, (cuts[0] + cuts[1]) / 2, (cuts[2] + cuts[3]) / 2, CY1 - .085]
    for y in joints[1:-1]:
        s.append(box('c', m('panel'), (x - .03, y - .036, .18), (x, y + .036, CT - .16), .003, along='z'))
    s.append(box('c', m('rail'), (x - .03, CY1 - .1, .1), (x, CY1 - .03, CT - .12), .004))
    z0, z1 = .185, CT - .165
    for a, b in zip(joints, joints[1:]):
        a, b = a + .036, b - .036
        s.append(box('c', m('panel'), (x - .036, a, z0), (x - .003, b, z1), along='z'))
        for (ya, za), (yb, zb) in (((a, z0), (b, z0 + .003)), ((a, z1 - .003), (b, z1)), ((a, z0), (a + .003, z1)), ((b - .003, z0), (b, z1))):       # a hairline joint round each
            s.append(box('c', m('seam'), (x - .004, ya, za), (x - .0024, yb, zb)))
        s.append(box('c', m('seam-lit'), (x - .004, a + .004, z1 - .0044), (x - .0026, b - .004, z1 - .0034)))
    s.append(box('c', m('panel'), (.02, CY1 - .05, .1), (x - .01, CY1 - .03, CT - .12), .003, along='z'))
    join('counter', s)


def shelves():
    m = mat
    d, y1 = .22, 2.27
    s = []
    for z in (1.712, 1.936):
        s.append(box('sh', m('shelf'), (0, SOUTH + .4, z - .021), (d, y1, z), .003, along='y'))
    s.append(box('sh', m('shelf'), (0, y1 - .02, 1.712), (d - .035, y1, LOW), .002, along='z'))
    for y in (1.06, -.2, SOUTH + .4):
        s.append(box('sh', m('shelf'), (0, y, 1.712), (d - .035, y + .02, LOW), .002, along='z'))
    join('shelves', s)
    # what stands on them, from the painting's right edge southwards: (pixel, plane x, kind, radius, height)
    o = []
    z = 1.712

    def y_at(px, x):
        return VIEW.on(px, 150, 'x', x).y
    ya, yb = y_at(5, .15), y_at(46, .15)
    front = lambda name, y0_, y1_, z0_, z1_, x_: put('it', [(x_, y0_, z0_), (x_, y1_, z0_), (x_, y1_, z1_), (x_, y0_, z1_)], [(0, 1, 2, 3)], m(name), uv=lambda p, n: ((p.y - y0_) / (y1_ - y0_), (p.z - z0_) / (z1_ - z0_)))
    o += [box('it', m('card'), (.06, ya, z), (.15, yb, z + .085), .004), front('tin-label', ya + .003, yb - .003, z + .004, z + .078, .1512), box('it', m('china-dark'), (.058, ya - .002, z + .079), (.152, yb + .002, z + .087), .003),
          put('it', *carton(.06, .15, y_at(16, .15), y_at(36, .15), z + .088), m('sleeve')), front('label', y_at(16, .15) + .002, y_at(36, .15) - .002, z + .09, z + .136, .1508)]
    for px, h, r in ((58, .176, .031), (93, .163, .033)):
        o += bottle((.13, y_at(px, .13), z), r, h, turn=125)
    for px, q, h, g in ((127, .031, .066, 'china'), (160, .03, .05, 'china-dark')):
        o += jar((.13, y_at(px, .13), z), q, h, None, lid='steel-dark', glass=g)
        o.append(move(wrap('it', m('tin-label'), q * 1.015, h * .16, h * .84, 125, 150), (.13, y_at(px, .13), z)))
    o += [lathe('it', m('china-dark'), [(0, 0), (.016, 0), (.014, .05), (.018, .056), (.018, .066), (0, .067)], 14, (.13, y_at(161, .13), z + .078))]
    z = 1.936
    for px, r, h, i, l, g in ((40, .035, .13, 'sugar', 'steel-dark', 'glass-jar'), (81, .04, .13, 'beans', 'steel-dark', 'glass-jar'), (126, .038, .062, 'beans', None, 'glass-jar'), (157, .024, .062, 'beans', 'china-dark', 'glass-jar')):
        o += jar((.13, y_at(px, .13), z), r, h, i, .7, l, g)
    o += [tube('it', m('steel'), [(.13, y_at(126, .13), z + .03), (.13, y_at(126, .13) - .01, z + .1)], .003, 6)]
    # further south, out of the painting
    r = random.Random(31)

    def group(kind, y, z):
        """A few things of one sort, close together; returns how far they reach."""
        if kind == 'mugs':
            for i in range(r.randint(2, 3)):
                for c in range(r.randint(1, 4)):
                    o.append(mug((.12 - .03 * (i % 2), y + .04 + i * .078, z + c * .034), .034, .05, 'china' if i % 3 else 'china-dark', turn=r.uniform(0, 90), handle=True))
            return .04 + (i + 1) * .078
        if kind == 'beans':
            h, q = r.uniform(.13, .19), r.uniform(.042, .05)
            for i in range(r.randint(1, 3)):
                o.extend(jar((.12, y + q + i * 2.15 * q, z), q, h * (1 - .12 * i), 'beans', r.uniform(.45, .85), r.choice(['steel-dark', 'shelf'])))
            return (i + 1) * 2.15 * q
        if kind == 'small':
            for i in range(r.randint(2, 4)):
                o.extend(jar((.13 - .045 * (i % 2), y + .026 + i * .046, z), .022, r.uniform(.05, .085), r.choice(['sugar', 'beans']), .7, r.choice(['steel-dark', 'board-frame'])))
            return .03 + i * .046 + .03
        if kind == 'bottles':
            for i in range(r.randint(1, 3)):
                o.extend(bottle((.12 + .02 * (i % 2), y + .034 + i * .07, z), .031, r.uniform(.15, .21), label=i != 1, turn=r.uniform(75, 110)))
            return (i + 1) * .07
        if kind == 'tins':
            q, h = .038, r.uniform(.07, .1)
            for c in range(r.randint(1, 2)):
                o.extend(jar((.12, y + q, z + c * (h + .031)), q, h, None, lid='steel-dark', glass='china-dark'))
                o.append(move(wrap('it', m('tin-label'), q * 1.015, h * .14, h * .86, 90 + r.uniform(-20, 20), 160), (.12, y + q, z + c * (h + .031))))
            return 2 * q
        w_, h = r.uniform(.10, .15), r.uniform(.12, .19)                    # a printed box, sometimes a second lying on it
        o.append(box('it', m('card'), (.05, y, z), (.16, y + w_, z + h), .003))
        o.append(put('it', [(.1612, y + .003, z + .003), (.1612, y + w_ - .003, z + .003), (.1612, y + w_ - .003, z + h - .003), (.1612, y + .003, z + h - .003)], [(0, 1, 2, 3)], m('box-label'), uv=lambda p, n: ((p.y - y) / w_, (p.z - z) / h)))
        return w_
    for z, stop, kinds in ((1.712, 1.0, ('box', 'small', 'mugs', 'gap', 'beans', 'bottles', 'gap', 'tins', 'mugs', 'gap', 'small', 'beans', 'box', 'gap', 'mugs')), (1.936, 1.35, ('mugs', 'gap', 'bottles', 'tins', 'beans', 'gap', 'gap', 'small', 'box', 'gap', 'mugs', 'beans', 'gap', 'bottles', 'tins', 'small'))):
        y = SOUTH + .47
        for kind in kinds:
            if min(abs(y - 1.07), abs(y + .19)) < .15 and y < (1.07 if y > .5 else -.19) + .02:
                y = (1.07 if y > .5 else -.19) + .05
            if y > stop - .1:
                break
            y += r.uniform(.12, .26) if kind == 'gap' else group(kind, y, z) + r.uniform(.012, .05)
    join('shelf-things', o)


def carton(x0, x1, y0, y1, z):
    """The gable top of a milk carton: (points, faces)."""
    h, ym = .05, (y0 + y1) / 2
    v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, y0, z + h), (x1, y0, z + h), (x1, y1, z + h), (x0, y1, z + h), (x0, ym, z + h + .03), (x1, ym, z + h + .03), (x0, ym, z + h + .045), (x1, ym, z + h + .045)]
    return v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 9, 8), (6, 7, 8, 9), (5, 6, 9), (7, 4, 8), (8, 9, 11, 10)]


def mug(at, r, h, m='china', turn=0, tip=0, handle=False, flare=0):
    o = [lathe('mug', mat('edge'), [(r * .975, h - .0004), (r * .995, h + .0008), (r * 1.004, h - .001)], 22), lathe('mug', mat(m), [(0, .001), (r * .6, .001), (r * (.72 - flare * .3), .005), (r * (.94 - flare * .2), h * .35), (r, h * .97), (r * .985, h), (r * .93, h * .97), (r * .86, h * .3), (r * .5, h * .12), (0, h * .1)], 22)]
    if handle:
        o.append(tube('mug', mat(m), spline([(r * .9, 0, h * .78), (r * 1.4, 0, h * .8), (r * 1.55, 0, h * .5), (r * 1.3, 0, h * .24), (r * .82, 0, h * .22)], .006), .0042, 7))
    o = join('mug', o)
    return move(o, at, (tip, 0, turn))


def chalkboard():
    y0, z0 = BOARD
    y1, z1 = y0 + BW, z0 + BH
    f, w = mat('board-frame'), .028
    o = [put('b', [(.018, y0, z0), (.018, y1, z0), (.018, y1, z1), (.018, y0, z1)], [(0, 1, 2, 3)], mat('board'), uv=lambda p, n: ((p.y - y0) / BW, (p.z - z0) / BH)),
         box('b', f, (0, y0 - w, z0 - w), (.032, y1 + w, z0), .003, along='y'), box('b', f, (0, y0 - w, z1), (.032, y1 + w, z1 + w), .003, along='y'),
         box('b', f, (0, y0 - w, z0), (.032, y0, z1), .003, along='z'), box('b', f, (0, y1, z0), (.032, y1 + w, z1), .003, along='z')]
    mark(join('chalkboard', o), use='read', part='chalkboard')
    # papers and pictures between the board and the window
    Y = lambda px: VIEW.on(px, 120, 'x', 0).y
    Z = lambda px, py: VIEW.on(px, py, 'x', 0).z
    picture('note-1', mat('note'), 0, Y(613), Y(655), Z(613, 58), Z(613, 24), tilt=4)
    picture('note-2', mat('paper'), .004, Y(625), Y(640), Z(630, 47), Z(630, 33), tilt=-8)
    picture('note-3', mat('note'), .006, Y(632), Y(657), Z(640, 75), Z(640, 52), tilt=-3)
    picture('poster', mat('poster-a'), 0, Y(543), Y(595), Z(543, 163), Z(543, 91), 'iron', .014, .008)
    picture('poster-small', mat('poster-c'), 0, Y(599), Y(625), Z(599, 181), Z(599, 132))
    picture('scrap', mat('note'), 0, Y(502), Y(515), Z(502, 125), Z(502, 106), tilt=12)
    picture('scrap-2', mat('note'), .003, Y(508), Y(529), Z(508, 137), Z(508, 117), tilt=-20)
    picture('notice', mat('poster-b'), 0, Y(633), Y(674), Z(633, 178), Z(633, 104), 'black', .02, .012)


# -- the espresso machine -----------------------------------------------------------------------------------------------------------------------------------

def machine():
    m = mat
    y0, y1 = 1.60, 2.285
    dy = y1 - y0
    st, ch, bk, dk = m('steel'), m('chrome'), m('black'), m('body')
    turned = lambda *a, **b: spin(lathe(*a, **b), 2)
    xf, xb, xs = .76, .2, .625                       # front of the head, back, the splash plate
    hz0, hz1 = 1.356, 1.468
    o = [box('m', dk, (xb, y0, 1.06), (xs - .012, y1 - .01, hz1 - .004), .006),                                     # body behind the splash plate
         box('m', dk, (xb, y0 + .003, hz0), (xf - .004, y1 - .013, hz1), .008, 3),                                      # the head
         lay(box('m', m('head'), (xf - .012, y0 + .012, hz0 + .003), (xf, y1 - .022, hz1 - .003), .004), lambda p, n: ((p.y - y0) / dy, (p.z - hz0) / (hz1 - hz0))),
         box('m', m('side'), (xb + .01, y0 - .008, hz0 - .004), (xf + .003, y0 + .010, hz1 + .002), .005),
         box('m', bk, (xb + .01, y1 - .022, hz0 - .004), (xf + .003, y1 - .002, hz1 + .002), .005),
         box('m', m('side'), (xb, y0 - .008, 1.055), (xs, y0 + .008, hz0), .004), box('m', bk, (xb, y1 - .02, 1.055), (xs, y1 - .002, hz0), .004),
         box('m', dk, (xs - .012, y0 + .008, 1.12), (xs - .001, y1 - .018, hz0)),
         put('m', [(xs, y0 + .008, 1.12), (xs, y1 - .018, 1.12), (xs, y1 - .018, hz0), (xs, y0 + .008, hz0)], [(0, 1, 2, 3)], m('splash'), uv=lambda p, n: ((p.y - y0) / dy, (p.z - 1.12) / (hz0 - 1.12))),
         box('m', m('edge'), (xs - .002, y0 + .006, 1.12), (xs + .004, y1 - .016, 1.1235), .0008), box('m', m('edge'), (xs - .001, y1 - .021, 1.12), (xs + .002, y1 - .019, hz0)), box('m', m('edge'), (xf + .0022, y0 + .0095, hz0), (xf + .0036, y0 + .0115, hz1)),
         box('m', m('edge'), (xf - .004, y0 + .01, hz1 + .0002), (xf + .0005, y1 - .02, hz1 + .0014)),
         box('m', m('edge'), (xf - .001, y0 + .012, hz0 + .0005), (xf + .0015, y1 - .022, hz0 + .0028))]
    e = m('edge')
    o += [box('m', e, (xb + .01, y0 - .0086, hz1 + .0012), (xf + .002, y0 - .0072, hz1 + .0026)), box('m', e, (xf + .0024, y0 - .0088, hz0 - .003), (xf + .0036, y0 - .0076, hz1 + .001)),
          box('m', e, (xs - .0005, y0 - .0088, 1.125), (xs + .0007, y0 - .0076, hz0 - .004)), box('m', e, (xf + .0024, y1 - .0225, hz0), (xf + .0036, y1 - .0213, hz1))]
    # drip tray with its grid
    tx, tz0, tz1 = .806, 1.062, 1.124
    o += [lay(box('m', m('tray-front'), (xs - .03, y0, tz0), (tx, y1 - .012, tz1 - .008), .006, 3), lambda p, n: ((p.y - y0) / dy, (p.z - tz0) / (tz1 - tz0))), box('m', m('edge'), (tx - .001, y0 + .008, tz1 - .0125), (tx + .0012, y1 - .02, tz1 - .0108)), box('m', m('edge'), (tx - .004, y0 - .0012, tz0 + .006), (tx - .002, y0 + .001, tz1 - .012)),
          box('m', bk, (xs + .002, y0 + .012, tz1 - .010), (tx - .012, y1 - .024, tz1 - .0045))]
    for a, b in (((xs, y0 + .001, tz1 - .012), (tx - .002, y0 + .014, tz1)), ((xs, y1 - .026, tz1 - .012), (tx - .002, y1 - .013, tz1)), ((tx - .014, y0 + .001, tz1 - .012), (tx - .002, y1 - .013, tz1))):
        o.append(box('m', st, a, b, .003))
    n = 9
    for i in range(n):
        x = xs + .012 + (tx - xs - .032) * i / (n - 1)
        o.append(box('m', m('edge') if i % 2 else m('gloss'), (x - (.0009 if i % 2 else .0018), y0 + .012, tz1 - .006), (x + .0018, y1 - .024, tz1 - .0005)))
    for i in range(7):
        y = y0 + .06 + (dy - .1) * i / 6
        o.append(box('m', m('gloss'), (xs + .008, y - .002, tz1 - .008), (tx - .016, y + .002, tz1 - .003)))
    for fx, fy in ((.72, y0 + .07), (.72, y1 - .07), (.28, y0 + .07), (.28, y1 - .07)):
        o.append(turned('m', st, [(0, 0), (.030, 0), (.033, .012), (.033, .045), (.028, .064), (0, .064)], 20, (fx, fy, 1.0)))
    o.append(box('m', bk, (xs - .04, y0 + .02, 1.05), (tx - .03, y1 - .02, 1.064)))
    # two groups: collar, basket, spouts, handle
    for px in (185, 271):
        gx = .69
        gy = VIEW.on(px, 345, 'x', gx).y
        h0 = hz0
        o += [turned('m', ch, [(0, h0 + .004), (.052, h0 + .004), (.0535, h0 - .002), (.0535, h0 - .034), (.051, h0 - .038), (.051, h0 - .044), (.046, h0 - .047), (.046, h0 - .05)], 36, (gx, gy, 0)),
              lathe('m', m('edge'), [(.0532, h0 - .0335), (.0545, h0 - .035), (.0532, h0 - .0365)], 36, (gx, gy, 0)),
              turned('m', st, [(.034, h0 - .046), (.033, h0 - .058), (.029, h0 - .066), (.029, h0 - .070), (.021, h0 - .076), (0, h0 - .076)], 28, (gx, gy, 0)),
              turned('m', ch, [(0, h0 - .07), (.012, h0 - .07), (.012, h0 - .086), (0, h0 - .086)], 16, (gx, gy, 0))]
        for s in (-1, 1):                                                                       # the two spouts, a wishbone
            o.append(tube('m', ch, spline([(gx, gy, h0 - .080), (gx, gy + s * .016, h0 - .082), (gx, gy + s * .026, h0 - .093), (gx, gy + s * .027, h0 - .108)], .006), .0072, 10))
            o.append(lathe('m', bk, [(0, 0), (.0052, 0), (.0052, .001), (0, .001)], 10, (gx, gy + s * .027, h0 - .1092)))
        a = Vector((gx, gy, h0 - .054))
        e = VIEW.on(px + 53, 383 if px < 200 else 379, 'x', gx + .125)
        d = (e - a).normalized()
        L = (e - a).length
        o += [tube('m', ch, [a + d * .035, a + d * .06], [.009, .0085], 12), tube('m', ch, [a + d * .058, a + d * .064], .0135, 14),
              tube('m', m('gloss'), [a + d * L * t for t in (.42, .46, .55, .75, .93, .98, 1)], [.0125, .0145, .0145, .0165, .018, .017, .0135], 18), tube('m', st, [a + d * (L * .999), a + d * (L + .002)], .0105, 14)]
    # knobs and little screens
    def knob(px, py, r, x=xf, deep=.03):
        p = VIEW.on(px, py, 'x', x + deep)
        c = (x, p.y, p.z)
        o.extend([turned('m', ch, [(0, 0), (r * 1.06, 0), (r * 1.06, .004), (0, .005)], 28, c, (0, 90, 0)), lathe('m', m('gloss'), [(r, .003), (r, deep * .6), (r * .94, deep * .85), (r * .8, deep), (0, deep)], 28, c, (0, 90, 0)), lathe('m', m('edge'), [(r * .80, deep + .0002), (r * .83, deep - .0008), (r * .83, deep + .0006), (r * .80, deep + .001)], 28, c, (0, 90, 0)),
                  turned('m', st, [(0, deep), (r * .55, deep), (r * .53, deep + .002), (0, deep + .002)], 24, c, (0, 90, 0)),
                  box('m', bk, (deep - .001, -r * .1, -r * .85), (deep + .005, r * .1, r * .85), .001, at=c, turn=(38, 0, 0))])
    knob(127, 301, .029, deep=.034)
    knob(349, 302, .0245)
    knob(382, 302, .0245, deep=.036)
    for (a, b), text in (((154, 212), '93.5 C'), ((242, 294), '9.0 BAR')):
        p, q = VIEW.on(a, 288, 'x', xf + .002), VIEW.on(b, 314, 'x', xf + .002)
        o.append(box('m', m('gloss'), (xf - .001, p.y, q.z), (xf + .002, q.y, p.z + .002), .0008))
        o.append(words('m', m('digits'), text, .024, (xf + .0024, (p.y + q.y) / 2, (p.z + q.z) / 2 + .001), (90, 0, 90), .0002, '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'))
    # steam wands
    for pts in (((112, 338), (111, 368), (118, 380), (138, 394), (143, 414), (148, 452)), ((333, 338), (333, 362), (343, 373), (362, 383), (366, 398), (359, 432))):
        P = [VIEW.on(a, b, 'x', .70 + .012 * i) for i, (a, b) in enumerate(pts)]
        o += [tube('m', ch, spline([(p.x, p.y, p.z) for p in P], .008), .0052, 10), turned('m', ch, [(0, hz0 + .002), (.013, hz0 + .002), (.013, hz0 - .012), (.009, hz0 - .02), (0, hz0 - .02)], 16, (P[0].x, P[0].y, 0)),
              tube('m', st, [P[-1] + (P[-2] - P[-1]).normalized() * .02, P[-1]], [.0062, .0058], 10)]
    p = VIEW.on(132, 362, 'x', .66)
    o += [lathe('m', bk, [(0, 0), (.012, 0), (.012, .022), (.009, .026), (0, .026)], 16, (.632, p.y, p.z), (0, 90, 0)), turned('m', st, [(0, .026), (.006, .026), (0, .027)], 12, (.632, p.y, p.z), (0, 90, 0))]
    p = VIEW.on(68, 417, 'x', xs)                                                                                              # the maker's round badge
    o += [lathe('m', dk, [(.0135, .0005), (.0135, .002), (.0165, .002), (.0165, .0005)], 28, (xs, p.y, p.z), (0, 90, 0)), words('m', dk, 'K', .018, (xs + .001, p.y, p.z), (90, 0, 90), .0004)]
    # the rail round the cups
    rz = hz1 + .036
    ring = [(xb + .03, y0 + .012, rz), (xf - .03, y0 + .012, rz), (xf - .012, y0 + .03, rz), (xf - .012, y1 - .05, rz), (xf - .03, y1 - .03, rz), (xb + .03, y1 - .03, rz)]
    o.append(tube('m', ch, ring, .0035, 8))
    for x, y in ((xf - .014, y0 + .018), (xf - .014, y1 - .036), (xf - .25, y0 + .012), (xf - .25, y1 - .03), (xb + .03, y0 + .012), (xb + .03, y1 - .03)):
        o.append(tube('m', ch, [(x, y, hz1 - .002), (x, y, rz)], .0035, 8))
    mark(join('espresso-machine', o), use='coffee', part='espresso-machine')
    cups(hz1 + .001)


def glassy(name, m, profile, sides=24, at=(0, 0, 0)):
    """Something turned, with its streaks of light laid round it and a thin bright rim."""
    o = spin(lathe(name, m, profile, sides, at))
    rr, z = max(profile, key=lambda q: (round(q[1], 3), q[0]))
    if rr < .012:
        return o
    return join(name, [o, lathe(name, mat('edge'), [(rr - .0012, z), (rr, z + .0009), (rr + .0006, z - .0002)], sides, at)])


def cups(z):
    """Glasses, mugs and china on the machine's warm top, set where the painting has them."""
    m = mat
    o = []

    def on(px, x):
        return VIEW.on(px, 268, 'x', x).y
    # the big glass bowl at the left, standing in a dark tin
    y, top = on(50, .50), VIEW.on(50, 184, 'x', .50).z - z
    o += [glassy('c', m('glass-smoke'), [(0, 0), (.056, 0), (.058, .004), (.058, top * .62), (0, top * .62)], 28, (.50, y, z)),
          lathe('c', m('glass'), [(.05, top * .5), (.068, top * .62), (.080, top * .8), (.087, top), (.090, top), (.082, top * .79), (.070, top * .64), (.05, top * .5)], 40, (.50, y, z)),
          lathe('c', m('edge'), [(.0862, top - .0005), (.0862, top + .0015), (.0906, top + .0015), (.0906, top - .0005)], 40, (.50, y, z)),
          lathe('c', m('steel-dark'), [(.0585, top * .58), (.0605, top * .58), (.0605, top * .62), (.0585, top * .62)], 28, (.50, y, z))]
    o += [glassy('c', m('glass-smoke'), [(0, 0), (.026, 0), (.028, .085), (.026, .085), (.023, .01), (0, .01)], 20, (.60, on(8, .60), z)),
          glassy('c', m('glass-smoke'), [(0, 0), (.028, 0), (.0295, .09), (.0275, .09), (.025, .01), (0, .01)], 20, (.66, on(80, .66), z))]
    for px, x, r0, r1, h in ((126, .69, .033, .026, .104), (162, .70, .026, .022, .080), (207, .5, .020, .022, .084)):
        o.append(glassy('c', m('glass-smoke' if px != 207 else 'china-dark'), [(0, 0), (r0, 0), (r0 * .99, .004), (r1, h - .01), (r1 * .92, h), (r1 * .8, h), (0, h * .9)], 24, (x, on(px, x), z)))
        o.append(lathe('c', m('steel-dark'), [(0, h * .16), (r0 * 1.004, h * .16 - .001), (r0 * .99, h * .3), (0, h * .3)], 24, (x, on(px, x), z)))
    for px, x, r0, hh in ((8, .60, .021, .070), (80, .66, .023, .074), (126, .69, .024, .070), (162, .70, .019, .055)):          # what is in them
        o.append(lathe('c', m('beans' if px < 100 else 'gloss'), [(0, .011), (r0, .011), (r0, hh), (0, hh + .002)], 20, (x, on(px, x), z)))
    y = on(50, .50)
    o.append(lathe('c', m('beans'), [(.048, top * .625), (.064, top * .64), (.0745, top * .80), (.05, top * .84), (0, top * .86)], 32, (.50, y, z)))
    for px, x, r, h, a in ((186, .56, .029, .078, 30), (224, .67, .026, .046, 200), (247, .70, .025, .038, 160), (309, .56, .031, .092, 20), (331, .63, .026, .058, 240), (146, .55, .028, .082, 100), (276, .40, .030, .115, 0)):
        o.append(mug((x, on(px, x), z), r, h, 'china', turn=a, handle=a % 40 == 0))
    y = on(168, .42)
    o.append(box('c', m('china-dark'), (.36, y - .035, z), (.46, y + .05, z + .118), .008, 3))
    b = on(204, .70)
    o.append(mug((.70, b, z), .043, .055, 'china', flare=1))
    for px, x, r, k, h in ((231, .60, .029, 3, .05), (256, .50, .030, 3, .05), (289, .47, .029, 2, .05)):
        for i in range(k):
            o.append(mug((x, on(px, x), z + i * .029), r, h, 'china', turn=40 * i + 200, handle=i % 2 == 0))
    for px, x, a, r in ((273, .62, 62, .046), (292, .67, 58, .043)):                       # saucers leaning together
        s = lathe('c', m('china'), [(0, 0), (r * .5, 0), (r, .01), (r * .99, .012), (r * .5, .003), (0, .003)], 28)
        o.append(move(s, (x, on(px, x), z + r * .87), (-a, 0, 68)))
    o.append(mug((.68, on(268, .68), z), .028, .042, 'china', turn=250, handle=True))
    o.append(mug((.66, on(318, .66), z), .031, .068, 'china', turn=60, handle=False))
    o.append(mug((.70, on(306, .70), z), .026, .036, 'china-dark', turn=60, handle=False))
    join('cups', o)


def barista_things():
    """Sticks, canisters, tongs, jugs, the knock box: what stands round the machine."""
    m = mat
    o = []
    x, y, z = spot_on(24, 545, CT)
    x, y = .60, VIEW.on(24, 545, 'x', .60).y
    o.append(glassy('t', m('steel'), [(0, 0), (.036, 0), (.038, .004), (.038, .122), (.0365, .125), (.0345, .122), (.034, .01), (0, .008)], 28, (x, y, z)))
    r = random.Random(3)
    for i in range(9):
        a, b = r.uniform(-.02, .02), r.uniform(-.02, .02)
        s = box('t', m('ply-edge'), (-.0035, -.001, .0), (.0035, .001, r.uniform(.165, .2)), .0005)
        o.append(move(s, (x + a * .6, y + b * .6, z + .012), (b * -700, a * 500, r.uniform(0, 180))))
    # behind and beside the tray: jug, knife block with tongs, two canisters
    y = VIEW.on(355, 470, 'x', .5).y
    o += jug((.47, y, CT), .042, .1, turn=30)
    p = VIEW.on(394, 417, 'x', .42)
    o.append(box('t', m('steel-dark'), (.36, p.y - .05, CT), (.46, p.y + .055, CT + .235), .004))
    for i in range(6):
        o += move([box('t', m('gloss' if i % 2 else 'steel'), (-.004, -.008, 0), (.004, .008, .1), .003)], (.41 + .02 * (i % 2), p.y - .035 + i * .015, CT + .16), (r.uniform(-9, 9), r.uniform(-6, 6), 0))
    x, y = .625, VIEW.on(402, 480, 'x', .625).y
    o.append(glassy('t', m('steel'), [(0, 0), (.036, 0), (.0375, .004), (.0375, .165), (.036, .168), (.034, .165), (.034, .01), (0, .01)], 26, (x, y, CT)))
    for i, (dx, dy, h, tip) in enumerate(((-.01, -.018, .30, 5), (.006, -.006, .28, -3), (.012, .012, .27, -8), (-.012, .014, .29, 8), (0, .02, .24, -14))):
        s = [box('t', m('gloss' if i % 2 else 'steel-dark'), (-.0045, -.008, .0), (.0045, .008, h), .0035)]
        o += move(s, (x + dx, y + dy, CT + .01), (tip, tip * .5, 20 * i))
    x, y = .67, VIEW.on(437, 480, 'x', .67).y
    o.append(glassy('t', m('steel'), [(0, 0), (.037, 0), (.0385, .004), (.0385, .142), (.0375, .146), (.037, .15), (.037, .165), (.035, .17), (.0325, .168), (0, .165)], 28, (x, y, CT)))
    for i, (dx, dy, tx, ty) in enumerate(((.004, .012, -12, 8), (-.006, .018, -20, 0), (.0, .004, -5, -6), (.01, -.004, 6, 6))):
        s = [tube('t', m('chrome'), [(0, 0, 0), (0, 0, .058)], .0028, 8), ball('t', m('chrome'), .0062, (0, 0, .062), (1, .6, 1.3), 10)]
        o += move(s, (x + dx, y + dy, CT + .163), (tx, ty, 0))
    join('barista-things', o)


def jug(at, r, h, turn=0):
    b = lathe('j', mat('steel'), [(0, 0), (r * .96, 0), (r, .004), (r * .98, h * .4), (r * .78, h * .8), (r * .82, h), (r * .78, h), (r * .74, h * .8), (r * .9, h * .3), (0, .006)], 26)
    spin(b)
    for v in b.data.vertices:                                                                    # pull out the lip
        if v.co.z > h * .85 and v.co.x < -r * .4:
            v.co.x -= (v.co.z - h * .85) * 1.1
    a = tube('j', mat('steel'), spline([(r * .8, 0, h * .9), (r * 1.5, 0, h * .88), (r * 1.55, 0, h * .5), (r * .96, 0, h * .2)], .008), .004, 8)
    return move([b, a], at, (0, 0, turn))


# -- the pastry case -----------------------------------------------------------------------------------------------------------------------------------------

def pastry_case():
    m = mat
    y0, y1 = 2.785, 3.921
    x0, xb, xt = .16, .677, .654                                     # back; front at the counter and at the top
    zt = CT + .602
    c, w = m('case'), .03
    fx = lambda z: xb + (xt - xb) * (z - CT) / (zt - CT)
    o = [box('p', c, (x0, y0, CT), (xb, y1, CT + .036), .004)]
    # top: a thin slab of dark metal
    o.append(box('p', c, (x0, y0, zt - .026), (xt, y1, zt), .004))
    for y in (y0, y1 - w):                                           # corner posts, the front ones leaning
        for a, b, k in ((x0, x0 + .022, 0), (xb - w, xb, xt - xb)):
            v = [(a, y, CT + .03), (b, y, CT + .03), (b, y + w, CT + .03), (a, y + w, CT + .03), (a + k, y, zt - .02), (b + k, y, zt - .02), (b + k, y + w, zt - .02), (a + k, y + w, zt - .02)]
            o.append(bevel(put('p', v, BOX, c), .003, 2))
    # thin lit lines along the frame's front corners
    e = m('edge')
    for a, b in (((xb + .0004, y0 + .0008, CT + .034), (xt + .0004, y0 + .0008, zt - .004)), ((xb + .0004, y0 + w - .001, CT + .034), (xt + .0004, y0 + w - .001, zt - .026)), ((xb + .0004, y1 - w + .001, CT + .034), (xt + .0004, y1 - w + .001, zt - .026)), ((xb + .0004, y1 - .0008, CT + .034), (xt + .0004, y1 - .0008, zt - .004)),
                 ((xt + .0004, y0, zt - .0012), (xt + .0004, y1, zt - .0012)), ((xb - .001, y0 + w, CT + .0365), (xb - .001, y1 - w, CT + .0365)), ((x0, y0 - .0004, zt - .0012), (xt, y0 - .0004, zt - .0012)), ((xb - w, y0 + .001, CT + .034), (xt - w, y0 + .001, zt - .026))):
        o.append(tube('p', e, [a, b], .0014, 5))
    ym = 3.42
    o.append(box('p', m('steel-dark'), (x0, ym - .009, CT + .03), (x0 + .018, ym + .009, zt - .02), .002))
    Z1, Z2 = 1.400, 1.222
    for z in (Z1, Z2):                                               # glass shelves with a metal nose
        f = fx(z) - .008
        o += [box('p', m('glass-shelf'), (x0 + .012, y0 + .012, z - .008), (f - .004, y1 - .012, z)), box('p', c, (f - .010, y0 + .01, z - .024), (f - .002, y1 - .01, z - .0036), .0015), box('p', e, (f - .0046, y0 + .012, z - .0036), (f - .0028, y1 - .012, z - .0006)),
              box('p', c, (x0 + .01, y0 + .006, z - .0125), (f, y0 + .014, z - .001), .0015), box('p', e, (x0 + .01, y0 + .0052, z - .0022), (f, y0 + .0062, z - .0008)), box('p', c, (x0 + .01, y1 - .014, z - .0125), (f, y1 - .006, z - .001), .0015)]
    for x, a, b in ((.36, y0 + .04, y0 + .95), (xt - .035, y0 + .035, y1 - .05)):              # the two light strips
        o += [box('p', m('steel-dark'), (x - .010, a, zt - .034), (x + .010, b, zt - .025)), box('p', m('strip'), (x - .005, a + .004, zt - .038), (x + .005, b - .004, zt - .0335))]
    across = lambda p, n: ((p.x - x0) / (xb - x0) * .5 + .05, (p.z - CT) / .6)
    for y, g in ((y0 + .012, 'glass-sheen'), (y1 - .012, 'glass')):
        o.append(put('p', [(x0 + .02, y, CT + .036), (xb - w, y, CT + .036), (xt - w, y, zt - .026), (x0 + .02, y, zt - .026)], [(0, 1, 2, 3)], m(g), uv=across))
    o.append(put('p', [(x0 + .006, y0 + .02, CT + .036), (x0 + .006, y1 - .02, CT + .036), (x0 + .006, y1 - .02, zt - .026), (x0 + .006, y0 + .02, zt - .026)], [(0, 1, 2, 3)], m('case-back'), uv=lambda p, n: ((p.y - y0) / (y1 - y0), (p.z - CT) / .6)))
    join('pastry-case', o)
    # the front glass lifts on a hinge along the top
    h = zt - .026 - CT - .04
    g = [put('g', [(-(xt - xb) * h / .602, .032, -h), (-(xt - xb) * h / .602, y1 - y0 - .032, -h), (0, y1 - y0 - .032, 0), (0, .032, 0)], [(0, 1, 2, 3)], m('glass-sheen'), uv=lambda p, n: (p.y / (y1 - y0), 1 + p.z / h)),
         box('g', m('steel-dark'), (.016, (y1 - y0) / 2 - .05, -h + .01), (.026, (y1 - y0) / 2 + .05, -h + .02), .002)]
    g = join('case-door', g)
    g.location = (xt - .012, y0, zt - .027)
    mark(g, part='case-door', motion='hinge', axis='z', amount=1.2, open=0)
    # -- what is for sale. at(px, x) finds where on a shelf something stands
    Y = lambda px, x: VIEW.on(px, 330, 'x', x).y
    s = []
    z = Z1
    s.append(dish((.485, Y(470, .485), z), .29, .25, .020))
    for px, x, a, ln, f, zz in ((447, .52, 60, .13, .034, .006), (478, .44, 80, .15, .040, .010), (488, .53, 100, .12, .03, .006)):
        s.append(croissant((x, Y(px, x), z + zz), a - 38, ln * 1.1, f * 1.22, 80, px))
    s.append(croissant((.50, Y(521, .50), z + .004), 24, 0.204, 0.060, 60, 7))
    s.append(croissant((.56, Y(537, .56), z), 57, 0.143, 0.032, 50, 8))
    s.append(dish((.52, Y(574, .52), z), .22, .15, .020))
    s.append(croissant((.50, Y(562, .50), z + .006), 28, 0.165, 0.052, 70, 9))
    s.append(croissant((.40, Y(597, .40), z + .002), 42, 0.154, 0.054, 80, 10))
    s.append(cupcake((.53, Y(626, .53), z), 0.0440, 0.0560, 0.0360, 0.0442, m('pie'), m('liner'), 1, rough=.10, turn=40))
    s.append(cupcake((.47, Y(664, .47), z), 0.0407, 0.0482, 0.0460, 0.0468, m('choc'), m('liner-dark'), 2, rough=.09, turn=70))
    z = Z2
    s.append(dish((.485, Y(503, .485), z), .28, .34, .022))
    for px, x, a, ln, f, zz, bd in ((455, .50, 40, .12, .032, .008, 80), (478, .49, 95, .14, .040, .008, 60), (522, .40, 30, .16, .046, .010, 70), (508, .55, 110, .13, .034, .006, 70), (541, .52, 70, .13, .036, .008, 70), (560, .47, 100, .09, .028, .008, 50)):
        s.append(croissant((x, Y(px, x), z + zz), a - 38, ln * 1.1, f * 1.22, bd, px))
    s.append(dish((.50, Y(611, .50), z), .19, .18, .022))
    s.append(loaf((.49, Y(611, .49), z + .008), (.125, .15, .056), m('choc'), 80, 4, .12))
    s.append(cupcake((.38, Y(642, .38), z), 0.0462, 0.0504, 0.0340, 0.0598, m('bun'), m('liner'), 5, rough=.10, turn=10))
    s.append(cupcake((.50, Y(660, .50), z), 0.0396, 0.0493, 0.0340, 0.0520, m('bun'), m('liner'), 6, rough=.14, turn=130))
    z = CT + .037
    s.append(box('tr', m('tray'), (.24, y0 + .33, z - .001), (.625, y1 - .05, z + .006), .002))
    s.append(dish((.50, Y(500, .50), z), .27, .25, .018))
    s.append(croissant((.46, Y(475, .46), z + .006), 12, 0.176, 0.049, 60, 21))
    s.append(croissant((.54, Y(490, .54), z + .006), 37, 0.165, 0.044, 60, 22))
    s.append(cupcake((.555, Y(524, .555), z + .006), 0.0484, 0.0560, 0.0340, 0.0520, m('pie'), m('liner'), 7, 26, .08, .05, 60))
    s.append(cupcake((.55, Y(559, .55), z + .004), 0.0396, 0.0515, 0.0420, 0.0572, m('choc'), m('liner-dark'), 8, 24, .09, 0, 15))
    s.append(cupcake((.52, Y(598, .52), z + .004), 0.0440, 0.0538, 0.0340, 0.0468, m('pie'), m('liner'), 9, 26, .08, .05, 170))
    s.append(cupcake((.38, Y(628, .38), z + .004), 0.0484, 0.0605, 0.0360, 0.0572, m('bun'), m('liner'), 10, 24, .06, 0, 200))
    s.append(cupcake((.54, Y(642, .54), z + .004), 0.0462, 0.0504, 0.0280, 0.0312, m('tart'), m('liner'), 11, 26, .10, .06, 20))
    s.append(cupcake((.46, Y(673, .46), z + .004), 0.0473, 0.0549, 0.0300, 0.0416, m('bun'), m('liner'), 12, 24, .06, 0, 80))
    mark(join('pastries', s), use='look', part='pastries')
    on_top(zt)


def on_top(z):
    m = mat
    Y = lambda px, x: VIEW.on(px, 205, 'x', x).y
    o = []
    y = Y(449, .40)
    o.append(lathe('t', m('black'), [(0, 0), (.036, 0), (.040, .004), (.041, .05), (.044, .051), (.044, .056), (.036, .066), (.012, .069), (.012, .076), (0, .077)], 26, (.40, y, z)))
    # the coffee box, its picture to the room
    yc, w, h, d = Y(493, .42), .128, .158, .075
    b = [box('t', m('card'), (-d / 2, -w / 2, 0), (d / 2, w / 2, h), .002),
         put('t', [(d / 2 + .001, -w / 2 + .003, .003), (d / 2 + .001, w / 2 - .003, .003), (d / 2 + .001, w / 2 - .003, h - .003), (d / 2 + .001, -w / 2 + .003, h - .003)], [(0, 1, 2, 3)], m('box-label'), uv=lambda p, n: ((p.y + w / 2) / w, p.z / h))]
    o += move(b, (.42, yc, z), (0, 0, -22))
    for px, x, r, h, i, l, g in ((532, .42, .027, .078, 'beans', 'steel-dark', 'glass-jar'), (550, .38, .016, .058, 'beans', 'china-dark', 'glass-smoke'), (562, .46, .029, .072, 'beans', 'steel-dark', 'glass-jar'),
                                 (578, .42, .031, .076, 'sugar', 'card', 'glass-jar'), (603, .42, .027, .068, 'beans', 'steel-dark', 'glass-jar'), (616, .32, .02, .062, None, None, 'glass-jar')):
        o += jar((x, Y(px, x), z), r, h, i, .8, l, g)
    o += bottle((.32, Y(541, .32), z), .019, .115, False)
    x, y = .44, Y(640, .44)
    o += [lathe('t', m('black'), [(0, 0), (.026, 0), (.031, .048), (.028, .048), (.026, .042), (0, .042)], 24, (x, y, z)), lathe('t', m('beans'), [(0, .0425), (.026, .0425)], 16, (x, y, z)), grass((x, y, z + .04), .125, 22, 4, .5, .0075)]
    join('case-top-things', o)


def counter_end():
    """Past the case: the grinder, a small slate with today's soup, two paper-potted herbs."""
    m = mat
    o = []
    y = VIEW.on(748, 400, 'x', .40).y
    o += [box('t', m('black'), (.28, y - .08, CT), (.50, y + .10, CT + .03), .006), box('t', m('case'), (.30, y - .06, CT + .03), (.46, y + .08, CT + .235), .012, 3),
          box('t', m('case'), (.28, y - .075, CT + .235), (.52, y + .095, CT + .262), .006), lathe('t', m('glass-smoke'), [(.055, 0), (.058, .018), (.05, .024), (0, .026)], 24, (.37, y + .01, CT + .262)),
          tube('t', m('chrome'), [(.46, y, CT + .17), (.51, y, CT + .165)], .012, 12), lathe('t', m('steel-dark'), [(0, 0), (.022, 0), (.022, .02), (0, .022)], 18, (.45, y - .03, CT + .262))]
    grinder = join('grinder', o)
    mark(grinder, use='coffee', part='grinder')
    # the slate leans back a little
    p = VIEW.on(762, 432, 'z', CT)
    w, h = .135, .235
    b = [box('s', m('black'), (-w / 2, 0, 0), (w / 2, .008, h), .003), put('s', [(-w / 2 + .006, -.001, .006), (w / 2 - .006, -.001, .006), (w / 2 - .006, -.001, h - .006), (-w / 2 + .006, -.001, h - .006)], [(0, 1, 2, 3)], m('sign'), uv=lambda p, n: ((p.x + w / 2) / w, p.z / h)),
         box('s', m('black'), (-.01, .008, 0), (.01, .012, .15), .001, turn=(-24, 0, 0), at=(0, .05, 0))]
    move(b, (p.x - .02, p.y + .04, CT), (-9, 0, 32))
    mark(join('soup-sign', b), use='read', part='soup-sign')
    o = []
    for px, py, r in ((744, 438, .034), (789, 430, .034)):
        x, y, z = spot_on(px, py, CT)
        x -= .02
        y += .02
        o += [lathe('t', m('china-dark'), [(0, 0), (r * .8, 0), (r, .062), (r * .92, .062), (r * .86, .052), (0, .052)], 22, (x, y, z)), lathe('t', m('beans'), [(0, .053), (r * .88, .053)], 18, (x, y, z)), grass((x, y, z + .05), .03, 10, int(px), .9, .004)]
    join('herbs', o)


def pendant(name, at, drop, power, part):
    """The dark enamelled shade: at is the bulb."""
    m = mat
    r = .148
    out = [(r, 0), (r * .985, .012), (r * .93, .036), (r * .8, .066), (r * .6, .092), (r * .4, .108), (r * .30, .116), (r * .285, .122), (r * .285, .168), (r * .22, .176), (r * .22, .215), (0, .216)]
    inn = [(r, 0), (r * .965, .012), (r * .9, .035), (r * .77, .062), (r * .57, .087), (r * .36, .103), (0, .106)]
    o = [lathe('l', m('side'), out, 48), lathe('l', m('shade-in'), inn[::-1], 48), lathe('l', m('iron'), [(r - .002, -.002), (r + .003, -.001), (r + .003, .004), (r - .002, .004)], 48),
         lathe('l', m('iron'), [(r * .284, .124), (r * .294, .126), (r * .294, .130), (r * .284, .132)], 32),
         ball('l', m('bulb'), .031, (0, 0, .032), (1, 1, 1.05), 18), lathe('l', m('steel-dark'), [(.014, .06), (.018, .064), (.018, .1), (0, .1)], 16), tube('l', m('black'), [(0, 0, .21), (0, 0, drop)], .0045, 8),
         lathe('l', m('black'), [(.045, drop), (.045, drop - .02), (0, drop - .024)], 24)]
    o = join(name, o)
    o.location = at
    mark(o, use='lamp', part=part)
    spot((at[0], at[1], at[2] + .03), (at[0], at[1], 0), power, '#ffd9b6', 142, .5, .03, 'light-' + part)
    point((at[0], at[1], at[2] - .03), power * .07, '#ffc894', .03, 'glow-' + part)


# -- tables, chairs and what lies on them ------------------------------------------------------------------------------------------------------------------------

def table(name, x, y, w, d, turn=0, leg='post', top='table'):
    """x, y: its south-west corner before turning about it."""
    m = mat
    o = [box('t', m(top), (0, 0, .708), (w, d, .74), .004, 3, along='y' if d > w else 'x')]
    o[0].data.materials.append(m('leather'))
    for f in o[0].data.polygons:
        f.material_index = int(abs(f.normal.z) < .5)
    q = .0022
    for a, b in (((0, 0), (w, q)), ((0, d - q), (w, d)), ((0, 0), (q, d)), ((w - q, 0), (w, d))):
        o.append(box('t', m('table-rim'), (a[0] - .0004, a[1] - .0004, .7375), (b[0] + .0004, b[1] + .0004, .7404)))
    if leg == 'post':
        cx, cy = w / 2, d / 2
        o += [lathe('t', m('iron'), [(0, 0), (.27, 0), (.27, .008), (.25, .016), (.07, .026), (.045, .05), (0, .05)], 40, (cx, cy, 0)), box('t', m('iron'), (cx - .035, cy - .035, .02), (cx + .035, cy + .035, .70), .006), box('t', m('iron'), (cx - .2, cy - .2, .695), (cx + .2, cy + .2, .708), .003)]
    else:
        for a in (.09, w - .09):
            for b in (.12, d - .12):
                o.append(box('t', m('iron'), (a - .02, b - .02, 0), (a + .02, b + .02, .70), .004))
        for a, b in (((.07, .10, .66), (w - .07, .14, .708)), ((.07, d - .14, .66), (w - .07, d - .10, .708)), ((.07, .10, .66), (.11, d - .1, .708)), ((w - .11, .10, .66), (w - .07, d - .1, .708))):
            o.append(box('t', m('iron'), a, b, .003))
    t = join(name, o)
    t.location, t.rotation_euler = (x, y, 0), (0, 0, -math.radians(turn))
    mark(t, use='table', part=name, top=.74)
    return t


def chair(name, x, y, turn, k=1.0, wide=1.0):
    """Bent plywood on black steel tube. turn: the compass way the sitter looks."""
    m = mat
    ply, ir = m('ply'), m('chair-steel')

    def seat(u, v):
        a, b = u * 2 - 1, v * 2 - 1                                       # b = 1 is the front
        e = max(abs(a), abs(b))
        q = 1 / max(1e-6, (abs(a / max(e, 1e-6)) ** 5 + abs(b / max(e, 1e-6)) ** 5) ** (1 / 5)) if e else 1
        a, b = a * q, b * q
        return ((.205 - .018 * (1 - b) / 2) * a, .205 * b, .452 + .012 * a * a - .010 * (1 - b * b) - (.022 * max(0, b - .55) ** 1.5 * 3))

    def back(u, v):
        a, b = u * 2 - 1, v * 2 - 1
        e = max(abs(a), abs(b))
        q = 1 / max(1e-6, (abs(a / max(e, 1e-6)) ** 4.5 + abs(b / max(e, 1e-6)) ** 4.5) ** (1 / 4.5)) if e else 1
        a, b = a * q, b * q
        return (.206 * a, -.232 + .05 * a * a - .022 * b, .755 + .10 * b + .008 * (1 - a * a) * (b > 0))
    o = [thick('ch', ply, seat, 16, 12, .012), thick('ch', ply, back, 16, 8, .013)]
    for s in (-1, 1):
        o.append(tube('ch', ir, spline([(s * .19, -.235, 0), (s * .172, -.185, .30), (s * .165, -.185, .44), (s * .16, -.222, .62), (s * .155, -.247, .80)], .05), .0105, 9))        # back leg and upright
        o.append(tube('ch', ir, spline([(s * .195, .205, 0), (s * .178, .165, .30), (s * .165, .13, .425), (s * .15, .06, .436), (s * .15, -.12, .436), (s * .165, -.18, .42)], .05), .0105, 9))
        for z in (.70, .775):
            o.append(ball('ch', m('steel-dark'), .005, (s * .156, -.217 + .02, z), (1, .5, 1), 8))
    for s in (-1, 1):                                                         # light along the tubes, on both sides
        for d in (-.0095, .0095):
            o.append(tube('ch', m('steel-rim'), spline([(s * .19 + d, -.239, .01), (s * .172 + d, -.189, .30), (s * .165 + d, -.189, .44), (s * .16 + d, -.226, .62), (s * .155 + d, -.251, .80)], .08), .0017, 5))
    o += [tube('ch', ir, [(-.17, .145, .40), (.17, .145, .40)], .008, 8), tube('ch', ir, [(-.17, -.18, .40), (.17, -.18, .40)], .008, 8)]
    c = join(name, o)
    c.location, c.rotation_euler, c.scale = (x, y, 0), (0, 0, -math.radians(turn)), (k * wide, k, k)
    mark(c, use='sit', part=name, seats=[[round(x, 2), round(y, 2), round(.46 * k, 2)]], face=turn % 360)
    return c


def thick(name, m, fn, nu, nv, t):
    """A bent board from fn(u, v), its cut edge paler than its faces."""
    o = cloth(name, m, fn, nu, nv)
    o.data.materials.append(mat('ply-edge'))
    q = o.modifiers.new('s', 'SOLIDIFY')
    q.thickness, q.offset, q.material_offset_rim = t, 0, 1
    apply(o)
    bevel(o, .003, 1, 50)
    return lay(o)


def tables():
    m = mat
    table('table-near', 1.474, 2.28, 1.03, 1.70, 0, 'frame')
    table('table-corner', -.745, 7.70, .87, 1.02, 0, top='table-left')
    table('table-window', .765, 7.02, 1.45, 1.0, 12, 'frame', 'table-far')
    chair('chair-near', 1.385, 3.06, 104, .97, 1.32)
    chair('chair-window', 1.29, 5.86, 14, 1.06)
    chair('chair-window-2', 1.22, 7.98, 178, 1.04)
    chair('chair-near-2', 2.10, 4.42, 172, .97)
    chair('chair-corner', -.70, 8.32, 122, 1.04)
    chair('chair-corner-2', -.17, 8.92, 292, 1.03)
    chair('chair-near-3', 2.76, 3.30, 268, 1.0)
    chair('chair-window-3', 2.45, 7.35, 262, 1.0)
    # on the near table
    x, y, z = spot_on(992, 646, .74)
    cup_to_go('cup', (x, y, z), 1.0)
    x, y, z = spot_on(1189, 612, .74)
    drink('bottle', (x, y, z))
    notebook('notebook', (1.862, 3.42, .74), .255, .44, .024, 10, 'page')
    pen('black', VIEW.on(1072, 604, 'z', .7725), VIEW.on(1088, 573, 'z', .7725))
    notebook('notebook-spiral', (2.19, 2.985, .74), .335, .47, .026, 2, 'page-ruled', True)
    # on the table by the window
    x, y, z = spot_on(1121, 432, .74)
    cup_to_go('cup-2', (x, y, z), .95)
    x, y, z = spot_on(1190, 445, .741)
    o = [dish((0, .02, 0), .34, .20, .006, m=m('case'))]
    for i, (dx, w, h) in enumerate(((-.07, .19, .062), (.10, .15, .046))):
        o.append(cloth('n', m('note'), lambda u, v, dx=dx, w=w, h=h, i=i: (dx + (u - .5) * w, .02 + (v - .5) * .15, .008 + h * max(0, 1 - abs(u - .45 + .1 * math.sin(v * 7 + i)) * 2.1) * max(0, 1 - abs(v - .5) * 1.7) ** .7 * (.6 + .4 * abs(math.sin(u * 11 + i))) + .012 * abs(math.sin(u * 15 + v * 9 + i)) + .010 * abs(math.sin(v * 19 - u * 6))), 12, 10, .0012))
    move(o, (x, y, z), (0, 0, -12))
    join('napkins', o)
    x, y, z = spot_on(1281, 439, .74)
    o = [lathe('p', m('black'), [(0, 0), (.05, 0), (.066, .13), (.061, .13), (.056, .115), (0, .115)], 26, (x, y, z)), lathe('p', m('beans'), [(0, .116), (.057, .116)], 18, (x, y, z)), grass((x, y, z + .11), .19, 24, 9, .7, .010)]
    join('plant-window', o)


def cup_to_go(name, at, k):
    m = mat
    r0, r1, h = .044, .058, .148
    q = lambda t: r0 + (r1 - r0) * t
    o = [lathe('c', m('card'), [(0, .003), (r0 * .94, .003), (r0 * .96, 0), (r0, .001), (r1, h), (0, h)], 72), lathe('c', m('sleeve'), [(q(.24) + .0002, h * .24), (q(.24) + .0016, h * .24), (q(.79) + .0016, h * .79), (q(.79) + .0002, h * .79)], 72),
         lathe('c', m('black'), [(r1 - .001, h - .006), (r1 + .003, h - .006), (r1 + .005, h - .002), (r1 + .005, h + .004), (r1 + .001, h + .008), (r1 - .002, h + .010), (r1 - .004, h + .028), (r1 - .007, h + .032), (r1 - .011, h + .030), (r1 - .014, h + .022), (0, h + .021)], 72),
         lathe('c', m('cup-edge'), [(r1 + .0046, h + .0015), (r1 + .0056, h + .003), (r1 + .0046, h + .0045)], 72), lathe('c', m('cup-edge'), [(r1 - .0075, h + .0312), (r1 - .0070, h + .0326), (r1 - .0085, h + .0326)], 72),
         box('c', m('black'), (-.007, r1 * .5, h + .0215), (.007, r1 * .5 + .004, h + .0225))]
    move(o, at, scale=k)
    return mark(join(name, o), use='drink', part=name)


def drink(name, at):
    m = mat
    o = [spin(lathe('b', m('flask'), [(0, 0), (.037, 0), (.0395, .003), (.0395, .118), (.037, .124), (.034, .127)], 34)), lathe('b', m('gloss'), [(.034, .124), (.0385, .126), (.0385, .150), (.036, .154), (.026, .157), (.024, .168), (.030, .169), (.030, .182), (.027, .186), (0, .186)], 34)]
    o.append(tube('b', m('gloss'), spline([(-.026, 0, .176), (-.052, 0, .186), (-.060, 0, .162), (-.050, 0, .138), (-.038, 0, .134)], .006), .0042, 8))
    o.append(box('b', m('gloss'), (-.012, -.032, .182), (.012, .012, .194), .003))
    move(o, at, (0, 0, 20), 1.08)
    return mark(join(name, o), use='drink', part=name)


def notebook(name, at, w, d, h, turn, top, spiral=False):
    m = mat
    o = [box('n', m('black'), (-w / 2 - .003, -d / 2 - .003, 0), (w / 2 + .003, d / 2 + .003, .0045), .001), box('n', m('leaves'), (-w / 2 + .004, -d / 2 + .003, .003), (w / 2 - .004, d / 2 - .004, h - .0006), .0015)]
    o.append(cloth('n', m(top), lambda u, v: (-w / 2 + .004 + (w - .008) * u, -d / 2 + .003 + (d - .007) * v, h + .0005 + .0012 * (1 + math.sin(u * 5 + 1)) * v + (.012 * max(0, v - .8) * u if spiral else 0)), 10, 10, uv=lambda p, n: ((p.x + w / 2) / w, (p.y + d / 2) / d)))
    if spiral:
        k = int(w / .0115)
        for i in range(k):
            x = -w / 2 + .012 + (w - .024) * i / (k - 1)
            o.append(tube('n', m('iron'), [(x, -d / 2 + .012 + .013 * math.cos(a), h * .5 + (h * .5 + .005) * math.sin(a)) for a in [math.tau * j / 12 for j in range(12)]], .0011, 5, closed=True))
        o.append(tube('n', m('iron'), [(-w / 2 + .008, -d / 2 - .001, h * .5), (w / 2 - .008, -d / 2 - .001, h * .5)], .0012, 5))
    b = join(name, o)
    b.location, b.rotation_euler = at, (0, 0, -math.radians(turn))
    return mark(b, use='read', part=name)


def pen(name, a, b):
    m = mat
    d = (b - a).normalized()
    L = (b - a).length
    o = [tube('p', m('black'), [a + d * L * t for t in (.1, .14, .62, .64, .97, 1)], [.003, .0046, .005, .0056, .0056, .004], 12), tube('p', m('chrome'), [a, a + d * L * .1], [.0008, .003], 10), tube('p', m('chrome'), [a + d * L * .62, a + d * L * .64], .0059, 12),
         tube('p', m('chrome'), [a + d * L * .97 + Vector((0, 0, .008)), a + d * L * .72 + Vector((0, 0, .008))], .0011, 6)]
    return mark(join(name, o), use='write', part=name)


# -- what the painter had behind them -------------------------------------------------------------------------------------------------------------------------------

def behind():
    m = mat
    r = random.Random(16)
    # till, card reader, sink and tap at the counter's south end
    o = [box('t', m('black'), (.30, .30, CT), (.62, .66, CT + .06), .006), move(box('t', m('case'), (-.012, -.17, 0), (.012, .17, .23), .006), (.44, .48, CT + .10), (0, -18, 0)), move(box('t', m('gloss'), (.012, -.158, .012), (.0135, .158, .218)), (.44, .48, CT + .10), (0, -18, 0)),
         tube('t', m('case'), [(.44, .48, CT + .05), (.44, .48, CT + .13)], .018, 12), box('t', m('gloss'), (.66, .74, CT), (.74, .82, CT + .02), .004)]
    mark(join('till', o), use='pay', part='till')
    sy = -.95
    o = [box('t', m('steel'), (.24, sy - .27, CT - .001), (.68, sy + .27, CT + .003), .001), box('t', m('gloss'), (.27, sy - .24, CT + .002), (.65, sy + .24, CT + .0036))]
    join('sink', o)
    o = [lathe('t', m('chrome'), [(0, 0), (.026, 0), (.026, .008), (.014, .014), (.014, .06), (0, .06)], 20, (.19, sy, CT)), tube('t', m('chrome'), spline([(.19, sy, CT + .05), (.19, sy, CT + .24), (.23, sy, CT + .30), (.31, sy, CT + .31), (.37, sy, CT + .27), (.375, sy, CT + .2)], .015), .0105, 12),
         tube('t', m('chrome'), [(.19, sy + .012, CT + .04), (.19, sy + .07, CT + .07)], .006, 8)]
    mark(join('tap', o), use='tap', part='tap')
    o = []
    for i in range(7):                                                                          # paper cups in towers, lids, a crate of beans
        a, b = .32 + (i % 2) * .1, -.35 + (i // 2) * .1
        h = r.uniform(.16, .30)
        o.append(lathe('t', m('card' if i % 3 else 'sleeve'), [(0, 0), (.040, 0), (.031, h), (0, h)], 20, (a, b, CT)))
        for k in range(5):
            o.append(lathe('t', m('note'), [(.0400 - .0018 * k, .012 + k * .012), (.0425 - .0018 * k, .012 + k * .012), (.0425 - .0018 * k, .016 + k * .012), (.0400 - .0018 * k, .016 + k * .012)], 20, (a, b, CT)))
    o += [box('t', m('shelf'), (.12, -1.75, CT), (.46, -1.42, CT + .16), .004), lathe('t', m('beans'), [(0, .19), (.1, .18), (.15, .16)], 20, (.29, -1.585, CT))]
    o += jug((.55, -.45, CT), .045, .12, 200) + jug((.52, -.58, CT), .038, .1, 160)
    # and the grinder that serves the machine
    o += [box('t', m('case'), (.26, 1.12, CT), (.46, 1.30, CT + .34), .012, 3), lathe('t', m('glass-smoke'), [(.04, 0), (.075, .06), (.08, .19), (.078, .2), (0, .2)], 28, (.36, 1.21, CT + .34)), tube('t', m('chrome'), [(.45, 1.21, CT + .2), (.53, 1.21, CT + .19)], .016, 14)]
    join('counter-south-things', o)
    # bookshelf in the south-east corner
    x0, x1, y0, d = 2.95, 4.18, SOUTH + .002, .30
    s = [box('b', m('shelf'), (x0, y0, .06 + i * .36), (x1, y0 + d, .085 + i * .36), .003, along='x') for i in range(6)]
    s += [box('b', m('shelf'), (x, y0, 0), (x + .025, y0 + d, 1.90), .003, along='z') for x in (x0, (x0 + x1) / 2 - .0125, x1 - .025)]
    s += [box('b', m('panel-lip'), (x0 + .025, y0 + d - .0005, .0835 + i * .36), (x1 - .025, y0 + d + .0012, .0852 + i * .36)) for i in range(6)]
    s.append(box('b', m('panel'), (x0, y0, .06), (x1, y0 + .012, 1.88), along='z'))
    join('bookshelf', s)
    o = []
    for i in range(5):
        for a, b in ((x0 + .035, (x0 + x1) / 2 - .02), ((x0 + x1) / 2 + .02, x1 - .035)):
            x, z = a, .085 + i * .36
            stop = b - r.choice([0, .05, .16, .22])
            while x < stop:
                t, h = r.uniform(.016, .042), r.uniform(.19, .30)
                if x + t > b:
                    break
                o.append(box('k', m(f'book{r.randrange(6)}'), (x, y0 + .03, z), (x + t, y0 + .03 + h * .72, z + h), .002, 1))
                front = y0 + .0305 + h * .72
                if t > .03 and r.random() < .22:                              # a few have a paper label, all at one height
                    o.append(box('k', m('sleeve'), (x + .004, front - .001, z + .035), (x + t - .004, front, z + .06)))
                elif r.random() < .5:                                         # others two thin printed lines
                    for q in (.8, .84):
                        o.append(box('k', m('tray'), (x + .002, front - .001, z + h * q), (x + t - .002, front - .0002, z + h * q + .0022)))
                x += t + .0015
            if b - x > .12:
                o += [lathe('k', m('china-dark'), [(0, 0), (.036, 0), (.046, .07), (.041, .07), (0, .06)], 18, ((x + b) / 2, y0 + .16, z)), grass(((x + b) / 2, y0 + .16, z + .06), .12, 14, i, .8, .007)]
    mark(join('books', o), use='read', part='books')
    # the bench seat along the south wall with its little tables
    a, b = 1.05, 2.85
    s = [box('s', m('panel'), (a, SOUTH + .002, 0), (b, SOUTH + .50, .36), .004, along='x'), box('s', m('panel'), (a, SOUTH + .002, .36), (b, SOUTH + .06, .98), .004, along='x')]
    n = 3
    for i in range(n):
        u0, u1 = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
        s += [cushion('s', m('leather'), (u1 - u0 - .008, .47, .11), .35, at=((u0 + u1) / 2, SOUTH + .285, .41), n=12, sharp=.06, crease=.004, seed=i),
              cushion('s', m('leather'), (u1 - u0 - .008, .42, .10), .35, at=((u0 + u1) / 2, SOUTH + .12, .72), turn=(82, 0, 0), n=12, sharp=.06, crease=.004, seed=i + 7)]
    mark(join('bench', s), use='sit', part='bench', seats=[[round(a + (b - a) * (i + .5) / n, 2), round(SOUTH + .3, 2), .46] for i in range(n)], face=0)
    for i, x in enumerate((1.5, 2.4)):
        t = [lathe('t', m('table'), [(0, .708), (.29, .708), (.30, .714), (.30, .734), (.296, .74), (0, .74)], 48), lathe('t', m('iron'), [(0, 0), (.21, 0), (.21, .008), (.05, .024), (.022, .05), (.022, .708), (0, .708)], 32)]
        for q in t:
            q.location = (x, SOUTH + .86, 0)
        t = join(f'table-bench-{i + 1}', t)
        mark(t, use='table', part=t.name, top=.74)
    chair('chair-bench', 1.52, SOUTH + 1.36, 184)
    o = [mug((1.42, SOUTH + .80, .754), .04, .05, 'china', 30, handle=True), lathe('u', m('china'), [(0, .741), (.04, .741), (.07, .750), (.069, .752), (.04, .745), (0, .745)], 28, (1.42, SOUTH + .80, 0))]
    join('coffee-left', o)
    book = [box('u', m('book1'), (-.075, -.11, 0), (.075, .11, .024), .002), box('u', m('card'), (-.071, -.107, .003), (.076, .107, .021))]
    move(book, (2.42, SOUTH + .84, .741), (0, 0, 24))
    mark(join('book-left', book), use='read', part='book-left')
    # pictures over the bench
    for i, (x, w, h, k) in enumerate(((1.45, .42, .60, 'poster-a'), (2.02, .34, .46, 'poster-c'), (2.55, .40, .56, 'poster-b'))):
        z0 = 1.42 + (.6 - h) / 2
        q = picture(f'print-{i}', m(k), 0, -w / 2, w / 2, z0, z0 + h, 'black', .022, .016)
        q.location, q.rotation_euler = (x, SOUTH, 0), (0, 0, math.radians(90))
    # the wall that ends the counter's side, seen from the window tables: a coat rail, a slate, a low shelf with plants
    y = END + .002
    o = [box('c', m('shelf'), (-2.25, y, 1.62), (-.95, y + .025, 1.71), .004, along='x')]
    for i in range(6):
        x = -2.12 + i * .21
        o.append(tube('c', m('board-frame'), [(x, y + .02, 1.665), (x, y + .075, 1.66), (x, y + .085, 1.69)], .006, 8))
    for i, c in enumerate(('book1', 'leather', 'book4')):
        cx = -2.12 + i * .42
        o.append(cloth('c', m(c), lambda u, v, cx=cx, i=i: (cx + (u - .5) * (.1 + .30 * min(1, v * 3)) + .01 * math.sin(v * 7), y + .035 + .07 * (1 - abs(u - .5) * 1.6) * min(1, .3 + v * 4) + .014 * math.sin(u * 22 + i), 1.68 - v * (.78 + .12 * i)), 16, 14, .004))
    join('coats', o)
    q = picture('print-hall', m('poster-a'), 0, -.23, .23, 2.0, 2.68, 'black', .022, .016)
    q.location, q.rotation_euler = (-1.6, END, 0), (0, 0, math.radians(90))
    q = picture('print-corner', m('poster-b'), 0, -.2, .2, 1.35, 1.95, 'black', .022, .016)
    q.location, q.rotation_euler = (-.42, END, 0), (0, 0, math.radians(90))
    # west wall: a long shelf with plants and stacked games
    x = WEST + .002
    s = [box('w', m('shelf'), (x, 5.6, z), (x + .30, 9.0, z + .03), .003, along='y') for z in (.42, .84)] + [box('w', m('shelf'), (x, yy, 0), (x + .28, yy + .03, .84), .003, along='z') for yy in (5.6, 7.28, 8.97)]
    for i in range(16):
        yy, z = 5.72 + (i % 8) * .42, (.45, .87)[i // 8]
        if i % 3 == 0 or z > .8 and i % 2:
            s += [lathe('w', m('china-dark' if i % 2 else 'black'), [(0, 0), (.05, 0), (.068, .11), (.062, .11), (0, .1)], 20, (x + .15, yy, z)), grass((x + .15, yy, z + .09), r.uniform(.18, .30), 20, i, .9, .011)]
        else:
            for c in range(r.randint(1, 4)):
                s.append(box('w', m(f'book{r.randrange(6)}'), (x + .03, yy - .12 + r.uniform(0, .02), z + c * .045), (x + .26, yy + .12, z + c * .045 + .043), .003))
    join('low-shelf', s)
    for i, (yy, w, h, k) in enumerate(((6.1, .5, .7, 'poster-c'), (7.0, .6, .84, 'poster-a'), (8.0, .5, .7, 'poster-b'))):
        picture(f'print-west-{i}', m(k), WEST, yy - w / 2, yy + w / 2, 1.4, 1.4 + h, 'black', .022, .016)


def lights():
    pendant('pendant', VIEW_LAMP, LOW - VIEW_LAMP[2], 17, 'pendant')
    pendant('pendant-2', (.62, .55, VIEW_LAMP[2]), LOW - VIEW_LAMP[2], 13, 'pendant-2')
    pendant('pendant-3', (2.0, SOUTH + .86, 1.95), LOW - 1.95, 22, 'pendant-3')
    y0, y1 = 2.785, 3.921
    def strip(x, z, power):
        o = area((x, (y0 + y1) / 2, z), (x, (y0 + y1) / 2, 0), (.03, 1.0), power, '#ffe6d0', 'case-light')
        o.rotation_euler = (0, 0, 0)                                      # its length runs with the case
    for x in (.36, .60):
        strip(x, 1.56, 2.6)
        for z in (1.376, 1.198):                                          # and one under each shelf
            strip(x - .02, z, 1.5)
    # the evening through the glass, and dim fills
    area(((WEST + EAST) / 2, NORTH - .12, 1.9), ((WEST + EAST) / 2, 4, .7), (6.6, 2.2), 66, '#a6a8b6', 'window')
    area((EAST - .1, 3.0, 1.3), (0, 2.6, 1.0), (4.4, 1.6), 82, '#bab4b8', 'fill-side')
    area((2.4, .6, LOW - .16), (2.0, 1.6, 0), (3.2, 4.6), 66, '#c4b4a8', 'fill')
    area((.8, 7.3, TOP - .12), (.8, 7.2, 0), (5.5, 3.8), 112, '#a8a9b4', 'fill-north')
    area((2.6, -1.0, LOW - .16), (2.6, -1.0, 0), (2.4, 2.0), 46, '#c0b2a8', 'fill-south')
    area((.7, NORTH - .25, 2.75), (.7, 7.6, .7), (5.4, .7), 76, '#9295ba', 'window-low')                 # the evening on what stands by the window
    area((.8, 8.1, 2.45), (.8, 9.5, 3.38), (5.5, .5), 20, '#9a9cae', 'head')                              # and a little on the wall over it
    area((.62, 1.95, 2.22), (0, 1.95, 1.86), (.7, .3), 3.2, '#d9c8ba', 'shelf-light')
    area((.75, -.3, 2.22), (0, -.3, 1.86), (2.8, .3), 7, '#d9c8ba', 'shelf-light-south')
    area((1.12, 1.5, .60), (.8, 1.5, .50), (6.0, .7), 4.2, '#d9bfa4', 'counter-fill')
    area((1.0, 3.55, .56), (.8, 3.55, .5), (1.5, .6), 1.6, '#d9bfa4', 'counter-fill-2')                       # so that the counter's wood is never a black hole
    area((1.25, 1.95, 2.05), (.55, 1.95, 1.5), (.8, .25), 6, '#ffe4c8', 'cup-light')
    area((3.3, -.9, 1.7), (3.3, -.9, 2.4), (1.6, 2.0), 7, '#8f8c98', 'ceiling-south')
    sky('#3b3c52', .2)


VIEW_LAMP = tuple(VIEW.on(557, 81, 'x', .60))


def build():
    start()
    surfaces()
    quad()
    room()
    counter()
    shelves()
    chalkboard()
    machine()
    barista_things()
    pastry_case()
    counter_end()
    tables()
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
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 24
        views = {'back': View((1.6, 5.6, 1.6), 158, -6, 800), 'window': View((3.4, 1.2, 1.6), -28, -4, 760), 'rear': View((3.6, 8.9, 1.6), 232, -6, 760)}
        shoot(views.get(sys.argv[3], VIEW) if len(sys.argv) > 3 else VIEW, sys.argv[1], n, float(sys.argv[4]) if len(sys.argv) > 4 else 1)
        print(f'shot at {time.time() - t:.0f}s')
