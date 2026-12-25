"""The shopping mall: lit clothes shops on both sides of a wide polished walk, violet light strips, a faceted glass roof
with rain on it, a bridge over the walk, and a second glazed hall that narrows to the doors of the food court.

The painter stands at the origin, six metres inside the street doors, and looks along the walk (north) and a little left.
The left wall runs two degrees off north, and the soffits climb gently towards the bridge: that is how the painting has it.
"""
import math
import random

import numpy as np

from kit import *
from night import rain

ID = 'shopping-mall'
VIEW = View((0, 0, 1.15), -20.956, 5.899, 807.7)
SOUTH, NORTH = -6.2, 39.5
R = random.Random(11)
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

soffit = lambda y: 4.70 + .034 * min(max(y, SOUTH), 22)              # under the bulkheads, where the light strips run
band = lambda y: 3.80 + .030 * min(max(y, SOUTH), 22)                # head of the shop fronts
crown = lambda y: 5.72 + .044 * y                                    # top of the left bulkhead
ledge = lambda y: 5.30 + .020 * y                                    # top of the right bulkhead
BY0, BY1 = 18.4, 22.0                                                # the bridge
FACE_L = lambda y: -8.81 + .031 * y
FACE_R = 1.566


# -- frames: every wall has its own way of counting: u along it (north), w behind it, z up ---------------------------------

class Wall:
    def __init__(self, at, along, side):
        """side: 1 if what lies behind the wall is on the left when looking along it, -1 on the right."""
        d = Vector((*along, 0)).normalized()
        self.o, self.d, self.n, self.side = Vector((*at, 0)), d, Vector((-d.y, d.x, 0)) * side, side

    def __call__(self, u, w=0, z=0):
        return self.o + self.d * u + self.n * w + Vector((0, 0, z))

    def turn(self):
        return math.degrees(math.atan2(self.d.y, self.d.x))

    def hit(self, px, py, w=0):
        """Where the painting's pixel meets the plane w behind the wall: (u, z)."""
        r = VIEW.ray(px, py)
        p = VIEW.at + r * ((w - (VIEW.at - self.o).dot(self.n)) / r.dot(self.n))
        return (p - self.o).dot(self.d), p.z


ROOM = Wall((0, 0), (1, 0), 1)                                       # plain x, y, z
LEFT = Wall((-10.99, 0), (.031, 1), 1)
RIGHT = Wall((2.70, 0), (0, 1), -1)
SPLAY = Wall((-10.10, 21.6), (6.63, 17.8), 1)
EAST = Wall((5.2, 0), (0, 1), -1)
END = Wall((0, NORTH), (1, 0), 1)
STREET = Wall((0, SOUTH), (1, 0), -1)


class Heap:
    """Many small shapes gathered into one object: quick to make, one draw call per surface."""

    def __init__(self):
        self.v, self.f, self.m, self.uv, self.s, self.names = [], [], [], [], [], []

    def add(self, m, V, F, uv=None, smooth=False, flip=False, local=None):
        """uv: one (u, v) per point, 0 to 1 over the picture; without it the pattern is laid on in metres (from `local`)."""
        if m not in self.names:
            self.names.append(m)
        k, i, k0 = len(self.v), self.names.index(m), local if local is not None else V
        self.v += [tuple(p) for p in V]
        size = MATS[m]['size']
        for f in F:
            f = tuple(f)[::-1] if flip else tuple(f)
            self.f.append(tuple(k + q for q in f))
            self.m.append(i)
            self.s.append(smooth)
            if uv is not None:
                self.uv += [uv[q] for q in f]
            else:
                a, b, c = (Vector(k0[q]) for q in f[:3])
                n = (b - a).cross(c - a)
                j = max(range(3), key=lambda q: abs(n[q]))
                x, y = ((1, 2), (0, 2), (0, 1))[j]
                self.uv += [(k0[q][x] / size[0], k0[q][y] / size[1]) for q in f]
        return self

    def box(self, m, a, b, W=ROOM, skip=()):
        """A box in a wall's frame. A height may be a function of u, for the slopes. skip: faces to leave out (see BOX)."""
        z = lambda q, u: q(u) if callable(q) else q
        (u0, w0, z0), (u1, w1, z1) = a, b
        L = [(u, w, z(q, u)) for q in (z0, z1) for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))]
        return self.add(m, [W(*p) for p in L], [f for i, f in enumerate(BOX) if i not in skip], flip=W.side < 0, local=L)

    def quad(self, m, pts, uv=None):
        return self.add(m, pts, [tuple(range(len(pts)))], uv)

    def beam(self, m, p, q, wide, deep, up=(0, 0, 1), drop=0):
        """A square bar from p to q, its top `drop` under the line."""
        p, q, up = Vector(p), Vector(q), Vector(up)
        d = (q - p).normalized()
        s = d.cross(up).normalized() * wide / 2
        t = s.cross(d).normalized()
        a, b = -t * drop, -t * (drop + deep)
        V = [p - s + b, p + s + b, p + s + a, p - s + a, q - s + b, q + s + b, q + s + a, q - s + a]
        ln = (q - p).length
        L = [(0, x, z) for x, z in ((0, 0), (wide, 0), (wide, deep), (0, deep))] + [(ln, x, z) for x, z in ((0, 0), (wide, 0), (wide, deep), (0, deep))]
        return self.add(m, V, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)], local=L)

    def rod(self, m, p, q, r, sides=6):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        V = [c + (a * math.cos(t) + b * math.sin(t)) * r for c in (p, q) for t in (math.tau * k / sides for k in range(sides))]
        F = [(k, (k + 1) % sides, (k + 1) % sides + sides, k + sides) for k in range(sides)]
        return self.add(m, V, F, smooth=True)

    def disc(self, m, c, r, sides=12, down=True):
        c = Vector(c)
        V = [c + Vector((math.cos(t) * r, math.sin(t) * r, 0)) for t in (math.tau * k / sides for k in range(sides))]
        return self.add(m, V, [tuple(range(sides))[::-1 if down else 1]])

    def loft(self, m, rings, uv=None, caps=(True, True), smooth=True):
        """A skin over rings of points. uv: function (round 0 to 1, along 0 to 1)."""
        n, k = len(rings[0]), len(rings)
        V = [p for r in rings for p in r]
        F = [(i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j) for i in range(k - 1) for j in range(n)]
        if caps[0]:
            F.append(tuple(range(n))[::-1])
        if caps[1]:
            F.append(tuple(range((k - 1) * n, k * n)))
        T = [uv(abs(2 * j / n - 1), i / (k - 1)) for i in range(k) for j in range(n)] if uv else None
        return self.add(m, V, F, T, smooth)

    def flush(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        for n in self.names:
            me.materials.append(MATS[n])
        me.polygons.foreach_set('material_index', self.m)
        me.polygons.foreach_set('use_smooth', self.s)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(self.uv, np.float32).ravel())
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


# -- surfaces ----------------------------------------------------------------------------------------------------------

def surfaces():
    # dark satin metal: broad soft sheens that run up and down, nothing blotchy
    sheen = .5 + (noise(512, 512, 5, 1, 3, (.5, 5)) - .5) * .16 + (noise(512, 512, 40, 2, 2, (.5, 40)) - .5) * .05
    mat('panel', '#53525e', .33, metal=.2, tex=sheen, size=(3, 6))
    mat('band', '#39373e', .36, metal=.2, tex=sheen[:, ::-1], size=(3, 6))
    mat('soffit', '#5a5150', .42, metal=.1, tex=.5 + (noise(512, 512, 2, 3, 2) - .5) * .1, size=6)
    mat('pilaster', '#494650', .34, metal=.2, tex=sheen, size=(2.4, 6))
    mat('upstand', '#56556f', .3, glow=.2)
    mat('timber', '#4e4443', .34, metal=.2, tex=sheen, size=(1.6, 6))
    mat('frame', '#131216', .3, metal=.3)
    mat('steel', '#4a4858', .35, metal=.3)
    mat('trim', '#8d88ab', .3, metal=.2, glow=.05)
    mat('joint', '#0c0b0e', .7)
    mat('edge', '#8f8088', .3, glow=.10)
    mat('poster', tex=posters(), rough=.4, size=1, glow=.35)
    t, h = tiles()
    mat('floor', tex=t, height=h, depth=3, rough=.12, size=(8.0, 8.0))
    MATS['floor'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 2.75
    gloss('floor', sheen_of_tiles())
    mat('strip', '#d8a6b6', glow=1.1)
    mat('strip-v', '#b290cc', glow=.93)
    mat('core', '#eab4be', glow=1.9)
    mat('core-v', '#cfb0e2', glow=.95)
    mat('halo', tex=halo('#a97fcc', .8), rough=1, glow=.55, size=1)
    mat('halo-top', tex=halo('#c08c9c', .55), rough=1, glow=.45, size=1)
    mat('lamp', '#ffd9b4', glow=7)
    mat('glass', '#8d8796', .03, alpha=.10)
    mat('glass-dark', '#232433', .08, alpha=.3)
    # inside the shops
    wall = .5 + (noise(256, 256, 4, 7, 3) - .5) * .12
    mat('shop-wall', '#b99e8b', .85, tex=wall, size=3)
    mat('shop-ceiling', '#a08c80', .9, tex=wall, size=3)
    p, h = planks('#8c7b6d', '#b19d8d', 8, 512, 512, seed=8, gap=.03)
    mat('shop-floor', tex=p, rough=.4, size=(2.4, 1.6))
    p, h = wood('#7a5c46', '#a5836a', 512, 256, seed=9, rings=5)
    mat('oak', tex=p, rough=.5, size=(1.4, .7))
    mat('cloth', tex=swatches(), rough=.9, size=1, sheen=.2)
    mat('cream', '#d9c3a8', .55)
    mat('metal', '#2a2629', .3, metal=.7)
    mat('strip-warm', '#ffd9b0', glow=2.2)
    mat('brass', '#a98a5c', .3, metal=.9)
    mat('mirror', '#c9c6cc', .04, metal=1)
    # outside and above
    mat('drops', tex=drops(), rough=.3, size=(4.4, 4.4), glow=1.3)
    mat('rain', tex=rain(), rough=.95, size=(1.6, 1.6), glow=.3)
    mat('falling', '#e4e8fa', glow=1.5)
    mat('streaks', tex=tones_of_glass(), glow=1.15, size=1)
    mat('sky', tex=clouds(), rough=1, glow=.42, size=1)
    mat('tower', tex=tower(), rough=.9, size=(24, 48), glow=.75)
    mat('gallery', tex=gallery(), rough=.9, size=1, glow=1.9)
    mat('street', tex=street(), rough=1, size=1, glow=.9)
    mat('bulb', '#ffcfa6', glow=3)
    # green things and the rest
    mat('leaf', tex=leaf(), rough=.45, size=1)
    mat('pot', '#57505a', .6, tex=wall, size=1)
    mat('soil', '#241d1b', .95)
    mat('letters', '#ffd9a8', glow=1.1)
    mat('court', tex=court(), rough=1, size=1, glow=.62)


def tiles():
    """Large polished stone tiles, 1 x .5 m, brushed along their length: runs of two to five share a tone, so that broad
    planks of light and dark lie across the walk; the joints are hair-thin."""
    n, r = 2048, np.random.default_rng(3)
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    nx, ny = 8, 16
    gx, gy = X * nx / n, Y * ny / n
    i, j = gx.astype(int), gy.astype(int)
    tone = r.uniform(.96, 1.04, (ny, nx))
    for q in range(ny):
        at, s0 = 0, int(r.integers(nx))
        while at < nx:
            k = int(r.integers(2, 6))
            tone[q, [(s0 + c) % nx for c in range(at, min(nx, at + k))]] *= r.choice([.78, .88, .95, 1.02, 1.08, 1.15])
            at += k
    ex, ey = np.minimum(gx % 1, 1 - gx % 1) * n / nx, np.minimum(gy % 1, 1 - gy % 1) * n / ny
    line = np.clip(np.minimum(ex, ey) / 1.6, 0, 1)
    c = mix('#5e5669', '#786a76', noise(n, n, 3, 31, 3))
    brush = noise(n, n, 90, 32, 3, (14, 1)) * .6 + noise(n, n, 20, 33, 3, (7, 1)) * .4
    c = c * (tone[j, i] * (.72 + .56 * brush) * (.70 + .30 * line))[..., None]
    # each lies a hair out of level, and the brushing breaks what it mirrors into short level glints
    n //= 2
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    gx, gy = X * nx / n, Y * ny / n
    i, j = gx.astype(int), gy.astype(int)
    a, b = r.uniform(-1, 1, (ny, nx)), r.uniform(-1, 1, (ny, nx))
    h = .5 + (a[j, i] * (gx % 1 - .5) * 1.2 + b[j, i] * (gy % 1 - .5)) * .42
    return np.clip(c, 0, 1), h + (noise(n, n, 24, 34, 4, (14, 1)) - .5) * .8


def halo(tone, much):
    """The violet bloom beside a light strip: strongest at the picture's foot, gone at its top."""
    a = np.empty((64, 8, 4), np.float32)
    a[..., :3] = linear_free(tone)
    k = np.linspace(0, 1, 64)[:, None]
    a[..., 3] = (.45 * k ** 2 + .55 * k ** 7) * much
    return a


def sheen_of_tiles():
    """How rough the tiles are: a soft polish, duller in some runs, with streaks of the brush in it."""
    n, r = 1024, np.random.default_rng(13)
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    t = np.repeat(r.choice([.13, .16, .19, .23], (16, 4)), 2, 1)[Y * 16 // n, X * 8 // n]
    return np.clip(t + np.clip(noise(n, n, 56, 14, 3, (12, 1)) - .46, -.1, 1) * 1.1, .08, .55)


def gloss(name, a):
    """Give a surface a roughness picture."""
    nt = MATS[name].node_tree
    t, c = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeSeparateColor')
    t.image = image(name + '-rough', a, data=True)
    nt.links.new(t.outputs['Color'], c.inputs['Color'])
    nt.links.new(c.outputs['Green'], nt.nodes['Principled BSDF'].inputs['Roughness'])


SWATCH = 8                                                           # the cloth picture has 8 x 8 cells
TONES = [['#d0bfa9', '#dccfbd', '#bfa98d', '#b19a83', '#e2d8c9', '#c6b4a4', '#bcad9a', '#d1c4b2'],
         ['#806251', '#7d5846', '#66493b', '#97775b', '#765a4b', '#574036', '#a07f66', '#816b5c'],
         ['#373d4b', '#4a5261', '#2b303c', '#5e6673', '#40464f', '#6c737d', '#2f3440', '#4e525d'],
         ['#1f1d22', '#29262b', '#322c2e', '#18171b', '#3a3436', '#242229', '#2d2a31', '#201c1f'],
         ['#7d7478', '#968b8a', '#5e565c', '#aaa09a', '#6d6467', '#8a7f80', '#4b454c', '#9e9288'],
         ['#c9b59a', '#6a4a3b', '#39405a', '#8c7a68', '#b7a18a', '#4a3a38', '#a07e63', '#5b5f74'],
         ['#57393f', '#55564a', '#96805c', '#8f7270', '#474e52', '#74606a', '#6c634f', '#66483f'],
         ['#cdb8a0', '#a88f7c', '#e2d5c4', '#857062', '#5f4e47', '#b9a494', '#d6c3a6', '#97806e']]


def swatches():
    lift = [1, 1.06, 1.12, 1.3, 1, 1, 1, 1]                          # black cloth must still show its folds
    n, c = 1024, 1024 // SWATCH
    r = np.random.default_rng(5)
    X, Y = np.meshgrid(np.arange(c), np.arange(c))
    out = np.zeros((n, n, 3), np.float32)
    fold = noise(c, c, 5, 41, 3, (.6, 5)) * .5 + .72
    weave = noise(c, c, 40, 42, 2) * .16 + .92
    for a in range(SWATCH):
        for b in range(SWATCH):
            q = np.array(linear_free(TONES[a][b]), np.float32) * np.ones((c, c, 1), np.float32)
            if a == 5:                                               # checks
                k = 10 + 3 * (b % 4)
                m = ((X // k) % 2 * .5 + (Y // k) % 2 * .5)
                q = q * (1.2 - .65 * m[..., None])
                q[(X % (k * 2) < 2) | (Y % (k * 2) < 2)] *= 1.35
            elif a == 7 and b % 2 == 0:                              # stripes
                q[(Y // 8) % 2 == 0] *= .62
            elif a == 7:                                             # knit
                q *= (.94 + .1 * ((X + np.abs((Y % 6) - 3)) % 6 < 4))[..., None]
            out[a * c:(a + 1) * c, b * c:(b + 1) * c] = q * (fold * weave)[..., None] * r.uniform(.94, 1.06) * lift[a]
    return np.clip(out, 0, 1)


def cell(row, col):
    """Lays a garment on one cell of the cloth picture."""
    return lambda s, t: ((col + .06 + .88 * s) / SWATCH, 1 - (row + .06 + .88 * t) / SWATCH)


def drops():
    """Rain lying on the roof glass: few beads, most of them tiny, over glass that is barely there."""
    from PIL import Image, ImageDraw, ImageFilter
    n, r = 1024, random.Random(9)
    im = Image.new('L', (n * 2, n * 2))
    d = ImageDraw.Draw(im)
    for _ in range(1900):
        x, y, s = r.uniform(0, n * 2), r.uniform(0, n * 2), r.choice([.7, .8, 1, 1.2, 1.5, 2])
        d.ellipse([x - s, y - s * 1.6, x + s, y + s * 1.6], fill=r.choice([50, 70, 90, 130, 180, 235]))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)).resize((n, n), Image.BOX), np.float32) / 255
    out = np.empty((n, n, 4), np.float32)
    out[..., :3] = linear_free('#c3c8e6')
    out[..., 3] = np.clip(a + .004 + .02 * noise(n, n, 5, 13, 3), 0, 1)
    return out


def tones_of_glass():
    """Flat tones side by side for what stands sharp on the roof: three brightnesses of water, then a bar's foot, side and edge."""
    a = np.empty((8, 256, 3), np.float32)
    for k, c in enumerate(('#dfe3fb', '#a3a7c2', '#6d7088', '#1b1a26', '#2b2a3a', '#73738e', '#3b3a4b', '#000000')):
        a[:, k * 32:(k + 1) * 32] = linear_free(c)
    return a


GLASS = lambda k, n=4: [((k + .5) / 8, .5)] * n


def clouds():
    """The rainy night all round: x is the compass, y the height."""
    w, h = 2048, 1024
    n = noise(w, h, 9, 21, 7, (1.6, .8)) * .6 + noise(w, h, 4, 22, 4) * .4
    n = n + (noise(w, h, 26, 24, 5, (1.8, .7)) - .5) * .22            # torn edges
    t = np.clip((n - .40) * 3.4, 0, 1) ** 1.5 * (.55 + .9 * noise(w, h, 14, 25, 5, (2, .6)))
    a = mix('#191b2a', '#7d83aa', t)
    x = (np.arange(w) / w - .79 + .5) % 1 - .5                       # heavier cloud over the painter's left
    a = a * .72 * (1 + .55 * np.exp(-((x - .10) / .03) ** 2) - .18 * np.exp(-((x - .20) / .04) ** 2))[None, :, None]
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    for px0, px1, py, dark in ((470, 521, 78, .5), (482, 508, 60, .5), (617, 697, 122, .62), (640, 672, 104, .62), (700, 735, 160, .6)):      # towers lost in it, where the painter sees them
        q = [VIEW.ray(p, py) for p in (px0, px1)]
        x0, x1 = (math.atan2(v.x, v.y) / math.tau * 2 % 1 * w for v in q)
        top_ = (1 - math.asin(q[0].z) / 1.6) * h
        soft_ = lambda d: np.clip(d / 4 + .5, 0, 1)
        a = a * (1 - (1 - dark) * soft_(X - x0) * soft_(x1 - X) * soft_(Y - top_))[..., None]
    return np.clip(a, 0, 1)


def tower():
    n, r = 512, np.random.default_rng(6)
    a = np.ones((n, n, 3), np.float32) * np.array(linear_free('#2b2c3c'), np.float32)
    k = 16
    for i in range(0, n, k):
        for j in range(0, n, k):
            if r.random() < .012:
                a[i + 4:i + 12, j + 3:j + 13] = np.array(linear_free(r.choice(['#6d6353', '#4b5468', '#7a6a50'])))
    return a


def gallery():
    """What stands behind the upper glass: a dim blue floor of the mall, its beams, and the city's lights beyond."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 2048, 512
    r = random.Random(17)
    base = Image.new('RGB', (w, h), '#3b3b50')
    d = ImageDraw.Draw(base)
    for _ in range(70):
        x, b, t = r.uniform(0, w), r.uniform(30, 150), r.uniform(60, 400)
        d.rectangle([x, t, x + b, h], fill=r.choice(['#34344a', '#434459', '#4e4f68', '#2c2c3e', '#3a3a52']))
    for y in (70, 150, 236, 318, 400):
        d.rectangle([0, y, w, y + r.choice([6, 9])], fill='#27273a')
        for _ in range(26):
            x = r.uniform(0, w)
            d.rectangle([x, y + 12, x + r.uniform(20, 90), y + r.uniform(30, 60)], fill=r.choice(['#5d607a', '#6a6d88', '#4a4a62', '#777a94']))
    base = base.filter(ImageFilter.GaussianBlur(3))
    glow = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(glow)
    for _ in range(150):
        x, y, s = r.uniform(0, w), r.uniform(60, h - 30), r.choice([2, 3, 4, 6])
        d.ellipse([x - s, y - s, x + s, y + s], fill=r.choice(['#ffd9a8', '#ffe9cc', '#c9d6f0', '#ffc98a', '#9fb0d8']))
    g = np.asarray(glow.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255 + np.asarray(glow.filter(ImageFilter.GaussianBlur(14)), np.float32) / 255
    return np.clip(np.asarray(base, np.float32) / 255 * (.8 + .4 * noise(w, h, 6, 23, 4))[..., None] + g * .8, 0, 1)[::2, ::2]


def street():
    """The street outside the doors: wet road, lamps, shop lights across the way, all softened by the rain."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1536, 768                                                  # drawn large, kept at 1024
    r = random.Random(19)
    top = np.linspace(0, 1, h)[:, None, None]
    a = np.array(linear_free('#20222f')) * (1 - top) + np.array(linear_free('#3c3b4e')) * top
    im = Image.fromarray((np.repeat(a, w, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    line = h * .60
    x = -20
    while x < w:
        b, t = r.uniform(70, 190), r.uniform(120, 330)
        d.rectangle([x, line - t, x + b, line], fill=r.choice(['#262635', '#2e2d3d', '#1d1e2a', '#34303c']))
        for i in range(int(b // 22)):
            for j in range(int(t // 34)):
                if r.random() < .3:
                    d.rectangle([x + 6 + i * 22, line - t + 10 + j * 34, x + 17 + i * 22, line - t + 28 + j * 34], fill=r.choice(['#c79a68', '#8f7a63', '#5b6785']))
        if r.random() < .8:                                          # a shop: window, goods in it, an awning
            hi = r.uniform(40, 62)
            d.rectangle([x + 8, line - hi, x + b - 8, line - 5], fill=r.choice(['#b98d68', '#94745a', '#7a6590', '#a58770', '#6d5f58']))
            for _ in range(int(b / 14)):
                u = r.uniform(x + 10, x + b - 24)
                d.rectangle([u, line - r.uniform(14, hi - 8), u + r.uniform(4, 13), line - 5], fill=r.choice(['#3a3036', '#574848', '#e2bd92', '#2a2830']))
            for u in range(int(x + 8), int(x + b - 8), 36):
                d.rectangle([u, line - hi, u + 3, line], fill='#1d1b22')
            d.rectangle([x + 4, line - hi - 10, x + b - 4, line - hi], fill=r.choice(['#4a2f3c', '#2d3547', '#3c3a44', '#51402f']))
        x += b
    d.rectangle([0, line, w, h], fill='#23232f')
    d.rectangle([0, line + 4, w, line + 12], fill='#34333f')
    for _ in range(5):                                               # parked cars
        u, c = r.uniform(40, w - 160), r.choice(['#15151d', '#2c2f3e', '#3b2730', '#4a4c56'])
        d.rounded_rectangle([u, line - 8, u + 128, line + 20], 9, fill=c)
        d.polygon([(u + 22, line - 7), (u + 38, line - 26), (u + 88, line - 26), (u + 108, line - 7)], fill=c)
        d.rectangle([u + 40, line - 22, u + 84, line - 9], fill='#59607a')
        d.rectangle([u, line, u + 7, line + 7], fill='#ff7a5a')
        for q in (26, 102):
            d.ellipse([u + q - 11, line + 9, u + q + 11, line + 31], fill='#0e0e13')
    im = im.filter(ImageFilter.GaussianBlur(3))
    glow = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(glow)
    for _ in range(70):
        x, y, s = r.uniform(0, w), line - r.uniform(0, 210), r.choice([3, 5, 8])
        c = r.choice(['#ffc98a', '#ffe0b0', '#e86aa0', '#a9c4e8', '#ffb060'])
        d.ellipse([x - s, y - s, x + s, y + s], fill=c)
    road = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(road)
    for _ in range(60):                                              # the lights again, long and broken, in the wet road
        x, s, y = r.uniform(0, w), r.uniform(3, 9), line + r.uniform(8, 60)
        c = r.choice(['#9a6c48', '#a8835c', '#6a4a62', '#5c617e'])
        for _ in range(r.randint(3, 8)):
            d.ellipse([x - s, y, x + s, y + r.uniform(5, 16)], fill=c)
            y += r.uniform(10, 34)
    g = np.asarray(glow.filter(ImageFilter.GaussianBlur(4)), np.float32) / 255 * .8 + np.asarray(glow.filter(ImageFilter.GaussianBlur(20)), np.float32) / 255 * .7
    q = np.asarray(road.filter(ImageFilter.BoxBlur((3, 16))).filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    a = np.clip(np.asarray(im, np.float32) / 255 * (.85 + .3 * noise(w, h, 5, 44, 4))[..., None] + g + q * .9, 0, 1)
    return np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((1024, 512), 3), np.float32) / 255


def posters():
    """Four posters side by side: a coat, a city at night, a cup, a branch in flower."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    c, h, r = 256, 384, random.Random(37)
    im = Image.new('RGB', (c * 4, h))
    d = ImageDraw.Draw(im)
    f, g = ImageFont.truetype(BOLD, 30), ImageFont.truetype(BOLD, 13)
    for k, (up, low, word, line) in enumerate((('#c9ab92', '#8a6652', 'NOVEMBER', 'coats for wet days'), ('#2a2745', '#7d5a86', 'LATE', 'open until midnight'), ('#5b4038', '#a87a55', 'WARM UP', 'ground floor, by the stairs'), ('#c3b7cf', '#8878a6', 'BLOOM', 'new this week'))):
        x, a, b = k * c, np.array(linear_free(up)), np.array(linear_free(low))
        for y in range(h):
            d.line([x, y, x + c, y], fill=tuple(int(q * 255) for q in a + (b - a) * y / h))
        m = x + c // 2
        if k == 0:
            d.ellipse([m - 80, 70, m + 80, 230], fill='#dcc3a8')
            d.polygon([(m - 20, 86), (m + 20, 86), (m + 58, 110), (m + 74, 220), (m + 54, 224), (m + 44, 160), (m + 58, 300), (m - 58, 300), (m - 44, 160), (m - 54, 224), (m - 74, 220), (m - 58, 110)], fill='#2f3143')
            d.polygon([(m - 12, 86), (m + 12, 86), (m, 150)], fill='#d9c9b8')
            d.line([m, 150, m + 2, 298], fill='#1b1c28', width=3)
            d.line([m - 48, 190, m + 48, 190], fill='#1b1c28', width=8)
        elif k == 1:
            for q in range(9):
                u, t = x + q * 30 - 6, r.randint(70, 190)
                d.rectangle([u, 300 - t, u + 27, 300], fill=r.choice(['#17152a', '#211d38', '#2c2547']))
                for v in range(300 - t + 8, 292, 13):
                    for w in (5, 14):
                        if r.random() < .45:
                            d.rectangle([u + w, v, u + w + 5, v + 6], fill=r.choice(['#f0c890', '#e6a860', '#9fb4e0']))
            d.ellipse([m + 40, 40, m + 78, 78], fill='#e8dcd0')
        elif k == 2:
            d.ellipse([m - 78, 236, m + 78, 268], fill='#d9c0a4')
            d.polygon([(m - 58, 150), (m + 58, 150), (m + 40, 248), (m - 40, 248)], fill='#efe2d0')
            d.arc([m + 36, 160, m + 88, 222], -100, 110, fill='#efe2d0', width=11)
            d.ellipse([m - 58, 138, m + 58, 164], fill='#4a2c1e', outline='#efe2d0', width=5)
            for q in (-24, 4, 30):
                d.line([(m + q + 8 * math.sin(t * .5), 126 - t * 6) for t in range(12)], fill='#c9a98c', width=4)
        else:
            L = [(x + 20, 300), (m - 30, 220), (m + 20, 150), (m + 84, 70)]
            d.line(L, fill='#3a2c3a', width=7)
            for _ in range(70):
                t = r.uniform(0, 2.99)
                p, q = L[int(t)], L[int(t) + 1]
                u, v, s = p[0] + (q[0] - p[0]) * (t % 1) + r.gauss(0, 24), p[1] + (q[1] - p[1]) * (t % 1) + r.gauss(0, 22), r.randint(5, 12)
                d.ellipse([max(x + 4, u - s), v - s, min(x + c - 4, u + s), v + s * .7], fill=r.choice(['#7a5fa6', '#9b83c4', '#5f4a88', '#b7a2d6']))
        dark = k in (0, 3)
        d.text((m, 326), word, font=f, fill='#2a2430' if dark else '#f2e4d4', anchor='mm')
        d.text((m, 354), line, font=g, fill='#3a3340' if dark else '#d9c8bc', anchor='mm')
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), np.float32) / 255


def poster(H, W, u0, u1, w, z0, z1, k):
    """One of the four, on a wall."""
    L = [(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)]
    T = [(k / 4 + .004, 0), ((k + 1) / 4 - .004, 0), ((k + 1) / 4 - .004, 1), (k / 4 + .004, 1)]
    if W.side < 0:                                                    # there u runs to the left
        T = [T[1], T[0], T[3], T[2]]
    H.add('poster', [W(*p) for p in L], [(0, 1, 2, 3)], T, flip=W.side < 0)


def court():
    """The food court seen through its doors: a dim hall, lit stalls, hanging lamps, chairs in front."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 1024, 512
    r = random.Random(29)
    top = np.linspace(0, 1, h)[:, None, None]
    a = np.array(linear_free('#7f6a62')) * (1 - top) + np.array(linear_free('#b08e78')) * top
    im = Image.fromarray((np.repeat(a, w, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 60], fill='#5a5a78')
    d.rectangle([0, 60, w, 70], fill='#2c272d')
    x = -30
    while x < w:                                                     # stalls: a sign, a bright counter, a dark front
        b = r.uniform(150, 260)
        d.rectangle([x, 120, x + b, 380], fill=r.choice(['#c9a386', '#a98872', '#d8b292', '#8f7466']))
        d.rectangle([x + 10, 128, x + b - 10, 160], fill=r.choice(['#5b4a4c', '#8c5a6c', '#a87a4c', '#40404e']))
        for _ in range(12):
            u, v = r.uniform(x + 10, x + b - 20), r.uniform(190, 280)
            d.rectangle([u, v, u + r.uniform(8, 34), v + r.uniform(8, 30)], fill=r.choice(['#6e564c', '#e8c8a4', '#584850', '#b98a5e']))
        d.rectangle([x, 300, x + b, 400], fill=r.choice(['#5a4640', '#6b5448', '#4a3e42']))
        d.rectangle([x + b - 12, 70, x + b, 420], fill='#4a3f42')
        x += b
    d.rectangle([0, 400, w, h], fill='#6f5c56')
    for _ in range(46):
        x, y = r.uniform(0, w), r.uniform(360, 440)
        c = r.choice(['#2e282c', '#3a3032', '#4a3b38'])
        d.rectangle([x, y, x + 22, y + 4], fill=c)
        d.line([x + 3, y - 26, x + 3, y + 34], fill=c, width=3)
        d.line([x + 20, y, x + 20, y + 34], fill=c, width=3)
    im = im.filter(ImageFilter.GaussianBlur(6))
    glow = Image.new('RGB', (w, h))
    d = ImageDraw.Draw(glow)
    for _ in range(16):
        x, y, s = r.uniform(0, w), r.uniform(150, 260), r.choice([7, 9, 12])
        d.ellipse([x - s, y - s, x + s, y + s], fill='#ffdcb0')
    g = np.asarray(glow.filter(ImageFilter.GaussianBlur(3)), np.float32) / 255 * .8 + np.asarray(glow.filter(ImageFilter.GaussianBlur(22)), np.float32) / 255
    return np.clip(np.asarray(im, np.float32) / 255 + g, 0, 1)


def leaf():
    y = np.abs(np.linspace(-1, 1, 64))[:, None] * np.ones((1, 128))
    x = np.linspace(0, 1, 128)[None]
    v = np.clip(1 - np.abs(((x * 9 + y * 1.6) % 1) - .5) * 9, 0, 1) * .25
    return np.clip(mix('#22402c', '#4d7048', .35 + .5 * (y < .06) + v * .6 + .2 * noise(128, 64, 6, 3, 2)), 0, 1)


# -- clothes: made hanging from (0, 0, 0) with the shoulders along x, then turned and moved ---------------------------------

class Place:
    """Where a piece of clothing hangs: a point and a turn about z (radians)."""

    def __init__(self, at, turn=0, lean=0, k=1):
        self.at, self.c, self.s, self.lean, self.k = Vector(at), math.cos(turn), math.sin(turn), lean, k

    def __call__(self, x, y, z):
        x, y, z = x * self.k, y * self.k, z * self.k
        x += z * self.lean
        return (self.at.x + x * self.c - y * self.s, self.at.y + x * self.s + y * self.c, self.at.z + z)


def ring(P, cx, cy, z, a, b, n, ripple=0, k=3, ph=0):
    """An oval at height z; ripple: folds round it."""
    out = []
    for j in range(n):
        t = math.tau * j / n + .001
        q = 1 + ripple * math.sin(k * t + ph)
        out.append(P(cx + a * q * math.cos(t), cy + b * (1 + 2 * ripple * math.sin(k * t + ph)) * math.sin(t), z))
    return out


def top(H, P, tone, long=.72, wide=.21, flare=.02, sleeve=.58, n=10, r=R, inner=None, belt=None):
    """A jacket, shirt, coat or dress on its hanger."""
    uv, ph, k = cell(*tone), r.uniform(0, 6), r.choice([3, 4, 5])
    rows = [(0, .055, .045), (-.035, .09, .055), (-.075, wide * .74, .064), (-.12, wide * .93, .074), (-.2, wide * .98, .09), (-long * .55, wide * .92, .085), (-long, wide + flare, .10 + flare * .5)]
    if long > .9:
        rows.insert(-1, (-long * .8, wide * .96 + flare * .5, .095))
    H.loft('cloth', [ring(P, 0, 0, z, a, b, n, .0 if i < 3 else .05 * (i - 2) / 2, k, ph) for i, (z, a, b) in enumerate(rows)], uv, (False, True))
    if sleeve:
        for s in (-1, 1):
            out = r.uniform(.035, .075)
            q = [(s * wide * .52, 0, -.045, .03, .045), (s * wide * .86, 0, -.092, .058, .064), (s * (wide + .035), .005, -.20, .056, .062), (s * (wide + out), .02, -.10 - sleeve * .55, .047, .054), (s * (wide + out * .9), .035, -.10 - sleeve, .042, .048)]
            H.loft('cloth', [ring(P, x, y, z, a, b, 6) for x, y, z, a, b in q], uv, (True, True))
    if inner:                                                         # the shirt that shows in the open neck
        f = cell(*inner)
        for s in (-1, 1):
            V = [P(-.05, s * .062, -.03), P(.05, s * .062, -.03), P(.035, s * .098, -.26), P(0, s * .1, -.40), P(-.035, s * .098, -.26)]
            H.add('cloth', V, [(0, 1, 2, 3, 4) if s < 0 else (4, 3, 2, 1, 0)], [f(.2, .1), f(.8, .1), f(.8, .6), f(.5, .9), f(.2, .6)])
    if n >= 10 and flare < .07:
        dark = cell(3, tone[1] % 4) if tone[0] != 3 else cell(4, 6)
        H.loft('cloth', [ring(P, 0, 0, z, a, b, 10) for z, a, b in ((.012, .062, .052), (-.03, .098, .07), (-.05, .10, .073))], uv, (False, False))
        for s in (-1, 1):
            H.add('cloth', [P(x, s * y, z) for x, y, z in ((-.006, .101, -.40), (.006, .101, -.40), (.006, .098, -long * .97), (-.006, .098, -long * .97))], [(0, 1, 2, 3) if s < 0 else (3, 2, 1, 0)], [dark(.4, .5)] * 4)
            for q in (-1, 1):                                         # lapels, then pocket flaps
                V = [(q * .045, .070, -.03), (q * .098, .078, -.10), (q * .085, .096, -.20), (q * .004, .104, -.41), (q * .032, .102, -.24)]
                order = (0, 1, 2, 3, 4)
                H.add('cloth', [P(x, s * y, z) for x, y, z in V], [order if s * q > 0 else order[::-1]], [uv(.5 + .1 * k, .05 + .05 * k) for k in range(5)])
                V = [(q * .07, .098, -long * .62), (q * .15, .080, -long * .62), (q * .15, .082, -long * .62 - .045), (q * .07, .100, -long * .62 - .045)]
                H.add('cloth', [P(x, s * y, z) for x, y, z in V], [(3, 2, 1, 0) if s * q > 0 else (0, 1, 2, 3)], [dark(.4, .5)] * 4)
    if belt:
        H.loft('cloth', [ring(P, 0, 0, z, wide * .96, .098, n) for z in (-long * .52, -long * .58)], cell(*belt), (False, False))


def trousers(H, P, tone, long=1.0, wide=.17, n=7, r=R, drop=0):
    uv = cell(*tone)
    for s in (-1, 1):
        H.loft('cloth', [ring(P, s * x, 0, -drop - z, a, b, n, .03, 3, r.uniform(0, 6)) for z, x, a, b in ((0, wide * .46, wide * .52, .05), (.22, wide * .5, wide * .52, .075), (.6, wide * .53, .07, .065), (long, wide * .54, .075, .055))], uv, (True, True))


def hanger(H, P, m='metal', wide=.19):
    a = [P(0, 0, .0), P(0, 0, .055), P(.02, 0, .075), P(.012, 0, .098)]
    for p, q in zip(a, a[1:]):
        H.rod(m, p, q, .004, 3)
    for s in (-1, 1):
        H.rod(m, P(0, 0, .01), P(s * wide * .9, 0, -.07), .008, 3)


MIX = [(0, b) for b in range(8)] * 2 + [(1, b) for b in range(8)] + [(2, b) for b in range(8)] + [(3, b) for b in range(8)] * 2 + [(4, b) for b in range(8)] + [(5, b) for b in range(8)] + [(6, b) for b in range(8)] + [(7, b) for b in range(8)]


def outfit(H, P, r=R, tone=None, kind=None, legs=.55, n=8):
    """Something from the rail: returns how far it hangs down."""
    hanger(H, P)
    tone = tone or r.choice(MIX)
    kind = kind or r.choices(['jacket', 'shirt', 'coat', 'dress', 'trousers'], [5, 4, 3, 2, 1.6])[0]
    P0 = Place(P.at, math.atan2(P.s, P.c) , r.uniform(-.02, .02), P.k)
    if kind == 'jacket':
        top(H, P0, tone, r.uniform(.72, .86), .205, .015, r.uniform(.54, .6), n, r, r.choice([(0, 4), (0, 1), (3, 0), (2, 3)] + [None] * (n < 10)))
    elif kind == 'shirt':
        top(H, P0, tone, r.uniform(.6, .74), .195, .02, r.choice([.2, .52, .55]), n, r)
    elif kind == 'coat':
        top(H, P0, tone, r.uniform(1.0, 1.22), .215, .04, .6, n, r, r.choice([(0, 4), (0, 1), (0, 5)] + [None] * (n < 10)), r.choice([None, None, (3, 0)]))
        return 1.25
    elif kind == 'dress':
        top(H, P0, tone, r.uniform(.95, 1.15), .18, r.uniform(.05, .1), r.choice([0, .15, .5]), n, r)
        return 1.2
    else:
        trousers(H, P0, tone, r.uniform(.95, 1.05), r=r)
        return 1.1
    if r.random() < legs:
        trousers(H, P0, r.choice([(3, 0), (3, 3), (2, 2), (4, 2), (1, 5), (0, 3), (3, 5)]), r.uniform(.8, .92), .15, 6, r, .62)
        return 1.5
    return .8


def folded(H, at, turn, r=R, n=None, wide=.3, deep=.24, tones=None):
    """A stack of folded knits, its round folds to the front (-y before turning)."""
    P, z = Place(at, turn), 0
    row = r.choice([0, 0, 4, 7, 2, 1, 3])
    for _ in range(n or r.randint(3, 6)):
        t = r.uniform(.028, .045)
        uv = cell(*(r.choice(tones) if tones else (row, r.randrange(8))))
        w, d, dx = wide / 2 * r.uniform(.94, 1.03), deep / 2, r.uniform(-.008, .008)
        prof = [(d, 0), (-d + t * .4, 0), (-d, t * .5), (-d + t * .4, t), (d, t)]
        V = [P(dx + s * w, y, z + h) for s in (-1, 1) for y, h in prof]
        F = [(i, i + 1, i + 6, i + 5) for i in range(1, 4)] + [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)]
        H.add('cloth', V, F, [uv(s, i / 4) for s in (0, 1) for i in range(5)])
        z += t
    return z


def bag(H, at, turn, tone, w=.3, h=.24, d=.12):
    P, uv = Place(at, turn), cell(*tone)
    H.loft('cloth', [[P(x * w * k, y * d * k, z) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))] for z, k in ((0, 1), (h * .7, .96), (h, .8))], uv, smooth=False)
    a = [P(w * .28 * math.cos(t), 0, h + .13 * math.sin(t)) for t in (math.pi * k / 6 for k in range(7))]
    for p, q in zip(a, a[1:]):
        H.rod('metal', p, q, .006, 4)


def shoes(H, at, turn, tone):
    for s in (-.055, .055):
        P, uv = Place(at, turn), cell(*tone)
        H.loft('cloth', [[P(s + x * w, y, z * h + .001) for x, z in ((-1, 0), (1, 0), (.8, 1), (-.8, 1))] for y, w, h in ((-.13, .022, .035), (-.08, .042, .05), (.0, .036, .075), (.09, .034, .1), (.13, .028, .1))], uv)


def figure(H, at, turn, r=R, wear=None, skin='cream', head=True, stand=True):
    """A shop mannequin, 1.83 tall, looking along -y before turning. wear: (top kind, tone, trousers tone, inner tone)."""
    P, r = Place(at, turn), random.Random(r.random())
    kind, a, b, c = wear or (r.choice(['jacket', 'coat', 'dress']), r.choice(MIX), r.choice([(3, 0), (2, 2), (0, 3), (4, 2)]), (0, 4))
    if stand:
        H.loft('metal', [ring(P, 0, 0, z, .17, .17, 14) for z in (0, .012)], caps=(False, True), smooth=False)
    step = r.uniform(-.05, .05)
    for s in (-1, 1):
        q = [(.085, s * step - .03, .03, .035, .06), (.085, s * step, .11, .033, .038), (.09, s * step * .8, .42, .05, .055), (.09, s * step * .5, .55, .048, .052), (.088, 0, .92, .083, .09)]
        H.loft(skin, [ring(P, s * x, y, z, u, v, 8) for x, y, z, u, v in q])
        q = [(.17, 0, 1.45, .045, .05), (.215, .02, 1.17, .036, .04), (.225, -.02, .93, .027, .03), (.215, -.05, .84, .022, .035), (.21, -.06, .76, .012, .02)]
        if kind != 'dress':                                           # in a sleeve only the hand is there
            q = [(.243, .05, .91, .026, .03), (.24, .045, .84, .022, .035), (.235, .04, .76, .012, .02)]
        H.loft(skin, [ring(P, s * x, y, z, u, v, 6) for x, y, z, u, v in q])
    H.loft(skin, [ring(P, 0, 0, z, u, v, 10) for z, u, v in ((.86, .13, .085), (.98, .14, .09), (1.12, .115, .08), (1.3, .13, .085), (1.42, .13, .065), (1.5, .06, .05), (1.57, .05, .05))])
    if head:
        H.loft(skin, [ring(P, 0, -.015, z, u, v, 10) for z, u, v in ((1.555, .045, .05), (1.60, .062, .078), (1.68, .076, .095), (1.76, .072, .09), (1.81, .045, .055), (1.83, .01, .01))])
    own = Place(P(0, 0, 1.525), turn)
    N = lambda x, y, z: own(x, y * 1.4, z)                            # cloth stands off a body more than off a hanger
    if kind == 'dress':
        top(H, N, a, 1.0, .185, .09, .0, 12, r)
    else:
        top(H, N, a, .74 if kind == 'jacket' else 1.08, .2, .03, .62, 12, r, c, None if kind == 'jacket' else r.choice([None, (3, 0)]))
        trousers(H, Place(P(0, 0, .96), turn), b, .88, .155, 8, r)


# -- the shell of the mall ---------------------------------------------------------------------------------------------------

XL = lambda y: LEFT(y).x


def shell():
    H = Heap()
    H.box('floor', (-13.2, SOUTH - 5, -.05), (6.4, NORTH + 5, 0), skip=(0, 2, 3, 4, 5))
    H.flush('floor')
    H = Heap()
    ys = [SOUTH, -2, 2.5, 7, 12.6, BY0]
    joints = [-3.4, -.4, 2.6, 5.55, 8.0, 11.0, 13.9, 16.6]
    for a, b in zip(ys, ys[1:]):
        zs = lambda f, *q: [f(y) for y in q]
        # soffits and the faces of the bulkheads
        H.quad('soffit', [(XL(b), b, soffit(b)), (FACE_L(b), b, soffit(b)), (FACE_L(a), a, soffit(a)), (XL(a), a, soffit(a))])
        H.quad('soffit', [(FACE_R, b, soffit(b)), (2.70, b, soffit(b)), (2.70, a, soffit(a)), (FACE_R, a, soffit(a))])
        H.quad('panel', [(FACE_L(b), b, soffit(b)), (FACE_L(b), b, crown(b)), (FACE_L(a), a, crown(a)), (FACE_L(a), a, soffit(a))])
        top_r = ledge if b < 13 else (lambda y: 6.62 + .1 * min(BY0 - y, 7))
        H.quad('panel', [(FACE_R, a, soffit(a)), (FACE_R, a, top_r(a)), (FACE_R, b, top_r(b)), (FACE_R, b, soffit(b))])
        # the upstand of glass on the left bulkhead, a dim wall behind it
        H.quad('panel', [(FACE_L(b), b, crown(b)), (FACE_L(b) - .5, b, crown(b)), (FACE_L(a) - .5, a, crown(a)), (FACE_L(a), a, crown(a))])
        H.quad('upstand', [(FACE_L(b) - .5, b, crown(b)), (FACE_L(b) - .5, b, 6.8), (FACE_L(a) - .5, a, 6.8), (FACE_L(a) - .5, a, crown(a))])
        H.beam('trim', (FACE_L(a), a, crown(a) + .02), (FACE_L(b), b, crown(b) + .02), .05, .035)
        if b < 13:                                                    # on the right a dark gallery looks down
            H.quad('panel', [(FACE_R, a, ledge(a)), (2.6, a, ledge(a)), (2.6, b, ledge(b)), (FACE_R, b, ledge(b))])
            H.quad('upstand', [(2.6, a, ledge(a)), (2.6, a, 7.34), (2.6, b, 7.34), (2.6, b, ledge(b))])
            H.beam('trim', (FACE_R + .01, a, ledge(a) + .02), (FACE_R + .01, b, ledge(b) + .02), .05, .03)
            H.box('glass-dark', (a + .05, .85, lambda y: ledge(y) + .05), (b - .05, .87, 7.33), Wall((FACE_R, 0), (0, 1), -1), skip=(0, 1))
            for q in (a, (a + b) / 2):
                H.box('frame', (q - .05, .8, lambda y: ledge(y)), (q + .05, .9, 7.33), Wall((FACE_R, 0), (0, 1), -1), skip=(0, 1))
    H.quad('panel', [(FACE_R, 12.6, ledge(12.6)), (2.6, 12.6, ledge(12.6)), (2.6, 12.6, 7.2), (FACE_R, 12.6, 7.2)][::-1])
    H.box('panel', (SOUTH, 0, 7.33), (12.7, 1.1, 7.38), Wall((FACE_R, 0), (0, 1), -1))
    for y in joints:                                                  # joints of the cladding
        H.beam('joint', (FACE_L(y) + .002, y, soffit(y) + .01), (FACE_L(y) + .002, y, crown(y) - .02), .012, .006, (1, 0, 0))
        H.beam('joint', (FACE_R - .002, y + .7, soffit(y) + .01), (FACE_R - .002, y + .7, ledge(y) - .02), .012, .006, (-1, 0, 0))
    H.beam('joint', (FACE_R - .002, SOUTH, 5.02), (FACE_R - .002, BY0, 5.55), .010, .006, (-1, 0, 0))

    # the bridge: its face with the pink strip, its underside, and its back in the second hall
    z0, z1 = soffit(BY0), 6.62
    xl, xr = FACE_L(BY0), FACE_R
    H.quad('panel', [(xl, BY0, z0), (xr, BY0, z0), (xr, BY0, z1), (xl, BY0, z1)])
    H.quad('soffit', [(XL(BY0), BY0, z0), (XL(BY1) - .3, BY1, soffit(BY1)), (2.70, BY1, soffit(BY1)), (2.70, BY0, z0)])
    H.quad('panel', [(xl, BY0, z1), (xr, BY0, z1), (xr, BY0 + .5, z1), (xl, BY0 + .5, z1)])
    for x in (-6.1, -3.6, -1.0):
        H.beam('joint', (x, BY0 - .002, z0 + .1), (x, BY0 - .002, z1 - .03), .012, .006, (0, -1, 0))
    for x in (-7.2, -4.4, -1.6):
        H.beam('joint', (x, BY0, z0 - .001), (x, BY1, soffit(BY1) - .001), .012, .004)
    H.beam('strip', (xl + .03, BY0 - .03, z0 + .115), (xr - .03, BY0 - .03, z0 + .115), .06, .10)
    H.beam('core', (xl + .04, BY0 - .072, z0 + .09), (xr - .04, BY0 - .072, z0 + .09), .008, .05)
    H.add('halo-top', [(xl, BY0 - .01, z0 - .002), (xr, BY0 - .01, z0 - .002), (xr, BY0 + .7, z0 - .002), (xl, BY0 + .7, z0 - .002)], [(0, 1, 2, 3)], [(0, .01), (1, .01), (1, .99), (0, .99)])
    H.add('halo-top', [(xl, BY0 - .004, z0 + .115), (xr, BY0 - .004, z0 + .115), (xr, BY0 - .004, z0 + .75), (xl, BY0 - .004, z0 + .75)], [(0, 1, 2, 3)], [(0, .01), (1, .01), (1, .99), (0, .99)])
    # pier under the right end of the bridge
    H.box('pilaster', (1.5, 22.6, 0), (5.2, 23.6, 7.4), skip=(0, 1))
    H.box('frame', (1.485, 22.585, 0), (5.21, 23.61, .1), skip=(0, 1))
    for z in (2.6, 5.12):
        H.box('joint', (1.5, 23.6, z), (5.2, 23.604, z + .012))
    H.box('frame', (2.5, 23.6, .75), (4.2, 23.66, 2.35), skip=(2,))
    for k, a in ((1, 2.56), (0, 3.38)):                               # two posters, seen from the second hall
        H.quad('poster', [(a + .76, 23.664, .81), (a, 23.664, .81), (a, 23.664, 2.29), (a + .76, 23.664, 2.29)], [((k + x) / 4, z) for x, z in ((.01, 0), (.99, 0), (.99, 1), (.01, 1))])
    for a, b, z0, z1 in ((1.5, 5.2, 3.86, 3.872), (3.35, 3.362, .1, .75), (3.35, 3.362, 2.35, 7.3)):
        H.box('joint', (a, 23.6, z0), (b, 23.604, z1))
    H.box('timber', (1.7, 23.6, 5.3), (5.0, 23.63, 6.9), skip=(2,))
    for q in range(12):                                               # slats over them
        H.box('panel', (1.78 + q * .27, 23.63, 5.36), (1.9 + q * .27, 23.66, 6.84), skip=(2,))
    H.box('strip-v', (1.52, 23.6, .1), (1.60, 23.64, 5.0), skip=(2,))
    H.box('panel', (1.5, BY1, soffit(BY1)), (2.72, 22.6, 7.4), skip=(1,))
    H.quad('soffit', [(1.5, BY1, soffit(BY1) + .001), (1.5, 22.62, soffit(BY1)), (2.72, 22.62, soffit(BY1)), (2.72, BY1, soffit(BY1) + .001)])
    H.flush('shell')

    # strips along the soffits, broken by the pilasters, and down one side of each pilaster
    S = Heap()
    for W, bays, sgn in ((LEFT, ((-5.8, .9), (2.2, 10.55), (11.75, 20.2)), 1), (RIGHT, ((-5.8, 3.4), (4.6, 14.9), (16.1, 22.45)), 1)):
        for a, b in bays:
            S.box('strip', (a, -.04, lambda y: soffit(y) - .115), (b, .01, lambda y: soffit(y) - .02), W)
            S.box('strip-v', (b, -.035, .02), (b + .07, .01, lambda y: soffit(y) - .02), W)
            S.box('core', (a + .02, -.062, lambda y: soffit(y) - .092), (b - .01, -.04, lambda y: soffit(y) - .043), W)
            S.box('core-v', (b + .019, -.056, .03), (b + .051, -.035, lambda y: soffit(y) - .04), W)
            for k, (p, q, z0, z1, up) in enumerate(((a, b, 0, 0, 0), (b + .07, b + .85, .02, 0, 1), (b, b - .45, .15, 0, 1))):
                g = -.016 if k < 2 else 0
                if up:
                    V = [W(p, g, z0), W(q, g, z0), W(q, g, soffit(q) - .02), W(p, g, soffit(p) - .02)]
                    T = [(0, .01), (0, .99), (1, .99), (1, .01)]
                else:
                    V = [W(p, -.004, soffit(p) - .115), W(q, -.004, soffit(q) - .115), W(q, -.004, soffit(q) - .86), W(p, -.004, soffit(p) - .86)]
                    T = [(0, .01), (1, .01), (1, .99), (0, .99)]
                if k == 2:                                            # over the recess there is no wall to shine on
                    V[0], V[1] = W(p, -.004, band(p)), W(q, -.004, band(q))
                S.add('halo' if up else 'halo-top', V, [(0, 1, 2, 3)], T)
                if not up:                                            # and along the soffit
                    S.add('halo-top', [W(p, -.04, soffit(p) - .003), W(q, -.04, soffit(q) - .003), W(q, -.75, soffit(q) - .003), W(p, -.75, soffit(p) - .003)], [(0, 1, 2, 3)], T)
    S.flush('light-strips')


def glazing(H, W, u0, u1, w, z0, z1, posts=(), door=None, thick=.09, plinth=.17, over='glass'):
    """A shop's glass front in its black frame, from u0 to u1, w behind the wall's face. door: (from, to) is left open."""
    spans = [(u0, u1)] if not door else [(u0, door[0]), (door[1], u1)]
    for a, b in spans:
        if b - a < .05:
            continue
        H.box('frame', (a, w - .06, 0), (b, w + .06, plinth), W, skip=(0,))
        cuts = sorted([a] + [p for p in posts if a < p < b] + [b])
        for p, q in zip(cuts, cuts[1:]):
            H.box('glass', (p, w - .006, plinth), (q, w + .006, z1), W, skip=(0, 1, 3, 5))
    for p in posts:
        H.box('frame', (p - thick / 2, w - thick * .55, 0), (p + thick / 2, w + thick * .45, z1), W, skip=(0, 1))
    for p in posts:                                                   # where the frame's edges catch the light
        H.box('edge', (p - thick / 2 - .001, w - thick * .56, plinth), (p - thick / 2 + .007, w - thick * .55, z1), W, skip=(0, 1, 3, 4, 5))
        H.box('edge', (p + thick / 2 - .005, w - thick * .56, plinth), (p + thick / 2, w - thick * .55, z1), W, skip=(0, 1, 3, 4, 5))
    for a, b in spans:
        if b - a > .05:
            H.box('edge', (a, w - .062, plinth - .008), (b, w - .055, plinth + .002), W, skip=(0, 3, 4, 5))
            H.box('edge', (a, w - .062, plinth * .42), (b, w - .06, plinth * .42 + .006), W, skip=(0, 1, 3, 4, 5))
    top_ = lambda u: (z1(u) if callable(z1) else z1)
    H.box('frame', (u0, w - .06, lambda u: top_(u) - .09), (u1, w + .05, lambda u: top_(u) + .05), W)
    for a, b in ((u0, u0 + .07), (u1 - .07, u1)):
        H.box('frame', (a, w - .07, 0), (b, w + .06, z1), W, skip=(0, 1))
    if door:
        a, b = door
        for p, q in ((a - .05, a), (b, b + .05)):
            H.box('frame', (p, w - .07, 0), (q, w + .06, z1), W, skip=(0, 1))
        H.box('frame', (a, w - .07, 2.42), (b, w + .06, 2.52), W)
        H.box(over, (a, w - .006, 2.52), (b, w + .006, z1), W, skip=(0, 1, 3, 5))


def sliding(name, W, a, b, w, z=2.42, wood=False, way_=1, pane='glass'):
    """One sliding leaf in front of the opening a to b, its own object that runs along the wall."""
    H, ln = Heap(), b - a + .06
    F = Wall((0, 0), (1, 0), W.side)
    for p, q in (((0, 0, .01), (.06, .04, z)), ((ln - .06, 0, .01), (ln, .04, z)), ((.06, 0, .01), (ln - .06, .04, .12)), ((.06, 0, z - .08), (ln - .06, .04, z))):
        H.box('frame', p, q, F)
    H.box('timber' if wood else pane, (.06, .015, .12), (ln - .06, .025, z - .08), F, skip=(0, 1, 3, 5))
    for s in (-.05, .065):
        H.rod('brass', F(ln - .14, s, .85), F(ln - .14, s, 1.35), .012, 8)
        for q in (.9, 1.3):
            H.rod('brass', F(ln - .14, s, q), F(ln - .14, .02, q), .008, 6)
    ob = H.flush(name)
    ob.location = W(a - .03, w)
    ob.rotation_euler = (0, 0, math.radians(W.turn()))
    return mark(ob, part=name, motion='slide', axis='x', amount=round((b - a - .05) * way_, 2), open=0)


def front(W, u0, u1, rec, posts, door, name, wood=False, after=1.2, thick=.09):
    """A bay on the mall's own walls: the black band, the recess, the glass, and the pilaster after it."""
    H = Heap()
    H.box('band', (u0, 0, band), (u1, .12, soffit), W, skip=(0, 1))
    H.box('timber', (u0, 0, lambda u: band(u) - .02), (u1, rec, band), W, skip=(1,))
    H.box('timber' if W.side < 0 or wood else 'band', (u1, .0, 0), (u1 + after, rec, soffit), W, skip=(0, 1, 2))            # the jamb and the pilaster's body
    H.box('pilaster', (u1 + .11, -.012, 0), (u1 + after - .02, .02, soffit), W, skip=(0, 1, 4))
    H.box('frame', (u1 - .01, -.02, 0), (u1 + after, .03, .13), W, skip=(0,))
    H.box('frame', (u1 - .015, 0, 0), (u1 + .02, rec, .13), W, skip=(0,))
    H.box('frame', (u1 + after - .035, -.02, .13), (u1 + after, .02, soffit), W, skip=(0, 1))
    glazing(H, W, u0, u1, rec, 0, lambda u: band(u) + .02, posts, door, over='timber' if wood else 'glass', thick=thick)
    if wood:
        H.box('timber', (door[1], rec - .03, 0), (u1, rec + .03, band), W, skip=(0,))
    H.flush('front-' + name)
    if door:
        sliding('door-' + name, W, *door, rec + .08, wood=wood, way_=1 if door[1] + 1.3 < u1 else -1)


def room(W, u0, u1, w0, w1, ceil, name, floor='shop-floor'):
    """A shop's own room behind the glass: floor, walls, ceiling, a lit wall of shelves and rails, tables, lamps."""
    H = Heap()
    H.box(floor, (u0, w0 - .02, 0), (u1, w1, .012), W, skip=(0, 2, 3, 4, 5))
    H.box('shop-ceiling', (u0, w0 - .0, ceil), (u1, w1, ceil + .1), W, skip=(1, 2, 3, 4, 5))
    H.box('shop-wall', (u0 - .12, w0, 0), (u0, w1, ceil), W, skip=(0, 1, 2, 4, 5))
    H.box('shop-wall', (u1, w0, 0), (u1 + .12, w1, ceil), W, skip=(0, 1, 2, 3, 4))
    H.box('shop-wall', (u0, w1, 0), (u1, w1 + .1, ceil), W, skip=(0, 1, 3, 4, 5))
    H.box('oak', (u0, w1 - .02, 0), (u1, w1, .1), W, skip=(0, 4))
    H.flush('shop-' + name)


def lamps(H, W, us, ws, z, r=.075):
    for u in us:
        for w in ws:
            H.disc('lamp', W(u, w, z - .006), r)
            H.loft('cream', [[tuple(p + Vector((math.cos(t) * q, math.sin(t) * q, h))) for t in (math.tau * k / 12 for k in range(12))] for p in (W(u, w, z),) for q, h in ((r, -.006), (r + .025, -.009), (r + .025, 0))], caps=(False, False))


def shelf(H, W, u0, u1, w, seed, levels=(.35, .75, 1.15, 1.55, 1.95), deep=.36):
    """A lit wall case with folded clothes, bags and shoes; its back on w."""
    r = random.Random(seed)
    face = math.radians(W.turn()) + (math.pi if W.side > 0 else 0)
    face += math.pi if W.side > 0 else 0
    for u in (u0, u1 - .03):
        H.box('oak', (u, w - deep, 0), (u + .03, w, levels[-1] + .42), W, skip=(0,))
    H.box('oak', (u0, w - deep, levels[-1] + .40), (u1, w, levels[-1] + .43), W)
    H.box('oak', (u0, w - deep, .0), (u1, w, .12), W, skip=(0,))
    for z in levels:
        H.box('oak', (u0 + .03, w - deep, z - .025), (u1 - .03, w, z), W, skip=(3, 5))
        u = u0 + .22
        while u < u1 - .2:
            q = r.random()
            at, turn = W(u, w - deep / 2, z + .001), face + r.uniform(-.06, .06)
            if q < .72:
                folded(H, at, turn, r)
                u += .36
            elif q < .86:
                bag(H, at, turn, (r.choice([1, 3, 6]), r.randrange(8)), .26, .2)
                u += .38
            else:
                shoes(H, at, turn, (r.choice([1, 3, 0]), r.randrange(8)))
                u += .3


def rail(name, W, u0, u1, w, z, r, ceil=None, gap=.17, legs=.4, tones=None, plan=None, k=1.22):
    """Clothes on a rail along the wall. ceil: hung on rods from there, else it stands on feet. plan: [(u, tone, kind, turn)]."""
    H = Heap()
    H.rod('metal', W(u0, w, z), W(u1, w, z), .014, 8)
    for u in (u0 + .06, u1 - .06):
        if ceil:
            H.rod('metal', W(u, w, z), W(u, w, ceil), .009, 6)
        else:
            H.rod('metal', W(u, w, z), W(u, w, .02), .014, 6)
            H.rod('metal', W(u, w - .25, .03), W(u, w + .25, .03), .014, 6)
    base = math.radians(W.turn()) + math.pi / 2
    if plan:
        for u, tone, kind, t in plan:
            outfit(H, Place(W(u, w, z - .12), base + t, 0, k), r, tone, kind, legs, 12)
    else:
        u = u0 + .16
        while u < u1 - .14:
            outfit(H, Place(W(u, w, z - .098), base + r.uniform(-.28, .28) + (math.pi if r.random() < .5 else 0)), r, r.choice(tones) if tones else None, None, legs)
            u += gap * r.uniform(.75, 1.35)
    return mark(H.flush(name), use='look', part=name)


def table(H, W, u, w, a, b, h, r, busy=True, m='oak'):
    """A low table with folded clothes on it. a along the wall, b deep."""
    H.box(m, (u - a / 2, w - b / 2, h - .05), (u + a / 2, w + b / 2, h), W)
    for s in (-1, 1):
        H.box(m, (u + s * (a / 2 - .06) - .025, w - b / 2 + .03, 0), (u + s * (a / 2 - .06) + .025, w + b / 2 - .03, h - .05), W, skip=(0, 1))
    H.box(m, (u - a / 2 + .06, w - b / 2 + .08, .16), (u + a / 2 - .06, w + b / 2 - .08, .19), W)
    if busy:
        t = math.radians(W.turn())
        nx, ny = int(a / .4), max(1, int(b / .36))
        for i in range(nx):
            for j in range(ny):
                p = W(u - a / 2 + (i + .5) * a / nx, w - b / 2 + (j + .5) * b / ny, h)
                if r.random() < .8:
                    folded(H, p, t + (0 if j else math.pi) * (1 if W.side < 0 else 1) + r.uniform(-.08, .08), r, r.randint(1, 5))
                else:
                    bag(H, p, t + r.uniform(-.4, .4), (r.choice([1, 3, 6]), r.randrange(8)), .24, .18)


def endwall(W, u, way_, w0, w1, ceil, name, seed, rails=True):
    """The short wall of a shop at u, which looks along way_ (1 or -1): boards with a rail and a shelf on it, or a case."""
    n = -W.d * way_                                                   # what lies behind it
    d = W.n
    E = Wall(W(u, w0)[:2], d[:2], 1 if Vector((-d.y, d.x, 0)).dot(n) > 0 else -1)
    r, H, ln = random.Random(seed), Heap(), w1 - w0
    if not rails:
        shelf(H, E, .9, ln - .9, -.005, seed)
        H.flush('end-' + name)
        return
    H.box('oak', (.8, -.03, .1), (ln - .8, -.004, 2.75), E, skip=(3,))
    H.box('oak', (.8, -.36, 2.02), (ln - .8, -.03, 2.06), E)
    H.box('strip-warm', (.85, -.35, 2.0), (ln - .85, -.31, 2.019), E)
    q = 1.05
    while q < ln - 1.0:
        folded(H, E(q, -.19, 2.06), math.radians(E.turn()) + (0 if E.side > 0 else math.pi), r)
        q += .37
    H.box('oak', (.95, -.62, 0), (ln - .95, -.06, .14), E, skip=(0,))
    for q in np.arange(1.15, ln - 1.1, .42):
        shoes(H, E(q, -.3, .14), math.radians(E.turn()) + (0 if E.side > 0 else math.pi), (r.choice([1, 3, 0]), r.randrange(8)))
    H.flush('end-' + name)
    rail(f'rail-{name}-end', E, .95, ln - .95, -.36, 1.78, r, 2.02, gap=.15, legs=.1)


def dress_shop(W, u0, u1, w0, w1, ceil, name, seed, front_rail=True, till=True, island=True, door=(99, 99)):
    """Fills a shop the painting does not show closely."""
    r = random.Random(seed)
    H = Heap()
    n = max(2, round((u1 - u0) / 1.9))
    lamps(H, W, [u0 + (i + .5) * (u1 - u0) / n for i in range(n)], [w0 + .9, (w0 + w1) / 2, w1 - .8], ceil)
    a, ln = u0 + .25, u1 - u0 - .5
    k = max(1, round(ln / 3.6))
    for i in range(k):                                               # the back wall: a case of shelves, then a rail, and so on
        p, q = a + i * ln / k, a + (i + 1) * ln / k
        m = (p + q) / 2
        shelf(H, W, p + .05, m - .05, w1, seed + i)
        H.box('cream', (m + .05, w1 - .03, .5), (q - .05, w1 - .005, 2.55), W, skip=(4,))
        rail(f'rail-{name}-back{i}', W, m + .12, q - .12, w1 - .42, 1.72, r, gap=.19, legs=.2)
    mid = (w0 + w1) / 2
    if island:
        for i in range(max(1, int((u1 - u0) / 4.2))):
            table(H, W, u0 + 2.0 + i * 3.6, mid + .3, 1.7, .85, .78, r)
    if till:
        u = u1 - .6
        H.box('oak', (u - .55, w1 - 2.4, 0), (u, w1 - .9, 1.0), W, skip=(0,))
        H.box('cream', (u - .6, w1 - 2.45, 1.0), (u + .03, w1 - .85, 1.04), W)
        H.box('frame', (u - .34, w1 - 1.9, 1.04), (u - .31, w1 - 1.55, 1.36), W)
    H.box('mirror', (u0 + .012, w1 - .68, .15), (u0 + .02, w1 - .12, 2.1), W, skip=(0, 1, 5))
    endwall(W, u0, 1, w0, w1, ceil, name + '-a', seed + 40)
    endwall(W, u1, -1, w0, w1, ceil, name + '-b', seed + 41, rails=False)
    if front_rail:
        u = u0 + .9
        while u < u1 - 1.2:
            if door[0] - 1.4 < u < door[1] + .5:                       # keep the way in free
                u = door[1] + .5
            elif r.random() < .6 or door[0] - 2.6 < u < door[1]:
                figure(H, W(u, w0 + .75, .012), math.radians(W.turn()) + (math.pi if W.side < 0 else 0) + r.uniform(-.5, .5) + math.pi, r, head=r.random() < .7)
                u += 1.0
            else:
                e = min(u + r.uniform(1.2, 2.0), u1 - .5)
                rail(f'rail-{name}-{int(u * 10)}', W, u, e, w0 + 1.0, 1.75, r)
                u = e + .7
    H.flush('goods-' + name)


# -- the three shops the painting shows ------------------------------------------------------------------------------------------

def shop_l1():
    W, r = LEFT, random.Random(21)
    c, back = 4.22, 7.2
    room(W, 1.4, 10.95, 1.3, back, c, 'l1')
    H = Heap()
    for px, py, w in ((14, 239, 2.2), (62, 252, 2.8), (93, 255, 3.4), (13, 296, 5.0), (48, 302, 5.6)):       # lamps where the painting has them
        u = W.hit(px, py, w)[0]
        lamps(H, W, [u], [w], c, .085)
    lamps(H, W, [2.4, 4.4, 6.4], [2.4, 4.4, 6.2], c)
    # a black portal round the back of the display
    u1, z1 = W.hit(128, 302, 4.4)
    for a, b in (((3.0, 4.37, z1 - .07), (u1, 4.44, z1)), ((u1 - .07, 4.37, 0), (u1, 4.44, z1)), ((3.0, 4.37, 0), (3.07, 4.44, z1))):
        H.box('metal', a, b, W)
    # the crate, a bag and shoes on it, a low plinth under the rail
    a, b = W.hit(34, 480, 2.1)[0], W.hit(82, 480, 2.1)[0]
    zc = W.hit(60, 464, 2.1)[1]
    H.box('oak', (a, 2.1, 0), (b, 2.75, zc), W, skip=(0,))
    folded(H, W((a + b) / 2 - .25, 2.42, zc), math.radians(W.turn()) + math.pi / 2, r, 5, tones=[(0, 1), (0, 4), (0, 0)])
    folded(H, W((a + b) / 2 + .18, 2.42, zc), math.radians(W.turn()) + math.pi / 2, r, 4, tones=[(0, 1), (0, 5)])
    H.box('cream', (2.6, 2.55, 0), (u1 + .5, 3.6, .13), W, skip=(0,))
    # rails along the glass
    for i in range(3):
        p = 2.0 + i * 1.95
        shelf(H, W, p, p + 1.75, back, 30 + i)
    table(H, W, 4.4, 5.6, 1.8, .9, .78, r)
    figure(H, W(2.35, 2.0, .012), math.radians(W.turn()) - math.pi / 2 + .4, r, ('coat', (1, 3), (3, 0), (0, 4)))
    figure(H, W(5.6, 2.0, .012), math.radians(W.turn()) - math.pi / 2 - .3, r, ('jacket', (5, 0), (2, 2), (0, 4)))
    H.box('oak', (8.2, back - 2.3, 0), (8.8, back - .9, 1.0), W, skip=(0,))
    H.box('cream', (8.15, back - 2.35, 1.0), (8.85, back - .85, 1.04), W)
    H.box('frame', (8.4, back - 1.8, 1.04), (8.43, back - 1.45, 1.36), W)
    H.flush('goods-l1')
    endwall(W, 1.4, 1, 1.3, back, c, 'l1-a', 71)
    rail('rail-l1-d', W, 5.2, 7.9, 5.0, 1.75, r)
    w = 2.95
    hit = lambda px, py=376: W.hit(px, py, w)
    z = hit(90, 374)[1]
    dark = [(3, 0), (3, 3), (3, 1), (3, 5), (3, 2)]
    plan = [(hit(px)[0], t, k, a) for px, t, k, a in ((-34, (3, 6), 'coat', .2), (-22, (2, 2), 'coat', -.1), (-10, dark[0], 'coat', .1), (0, dark[1], 'coat', .3), (10, dark[2], 'jacket', .35), (19, dark[3], 'coat', .5))]
    rail('rail-l1-a', W, hit(-44)[0], hit(26)[0], w, z, r, c, plan=plan, legs=1)
    plan = [(hit(px)[0], t, k, a) for px, t, k, a in ((46, (5, 2), 'jacket', .75), (58, (0, 1), 'shirt', .7), (68, (0, 2), 'shirt', .2), (77, (2, 0), 'coat', .15), (86, (1, 1), 'jacket', .3), (95, (2, 5), 'jacket', .0), (103, (0, 0), 'shirt', .35), (112, (0, 3), 'jacket', .2),
                                                      (122, (3, 1), 'jacket', .45), (131, (3, 4), 'jacket', .3), (139, (0, 1), 'shirt', .4))]
    rail('rail-l1-b', W, hit(38)[0], hit(146)[0], w, z, r, c, plan=plan, legs=.9)
    a, zz = W.hit(177, 380, 2.7)
    rail('rail-l1-c', W, W.hit(158, 380, 2.7)[0], W.hit(183, 380, 2.7)[0] + .1, 2.7, zz, r, c, plan=[(a - .16, (0, 4), 'coat', .75), (a, (0, 1), 'coat', .95)], legs=0)


def shop_l2():
    W, r = LEFT, random.Random(22)
    c, back = 4.50, 7.4
    room(W, 11.35, 20.7, 1.0, back, c, 'l2')
    H = Heap()
    for px, py, w in ((343, 312, 3.0), (352, 320, 3.8), (369, 316, 2.6), (383, 317, 2.4), (435, 338, 2.2)):
        u = W.hit(px, py, w)[0]
        lamps(H, W, [u], [w], c, .085)
    lamps(H, W, [13, 15, 17, 19], [5.4], c)
    u1, z1 = W.hit(447, 324, 3.2)
    H.box('metal', (u1 - .06, 3.2, 0), (u1, 3.27, c), W)
    H.box('metal', (12.0, 3.2, z1), (u1, 3.27, z1 + .06), W)
    H.box('cream', (12.2, 2.3, 0), (17.4, 3.3, .13), W, skip=(0,))
    f = math.radians(W.turn()) - math.pi / 2
    figure(H, W(W.hit(438, 440, 2.3)[0], 2.3, .13), f - .3, r, ('jacket', (3, 0), (3, 3), (3, 1)), 'metal', head=False)
    figure(H, W(W.hit(471, 440, 2.0)[0], 2.0, .012), f + .3, r, ('jacket', (3, 5), (3, 3), (3, 1)), 'metal', head=False)
    for i in range(4):
        p = 11.7 + i * 2.05
        shelf(H, W, p, p + 1.8, back, 40 + i)
    table(H, W, 13.6, 5.3, 1.8, .9, .78, r)
    table(H, W, 16.6, 5.3, 1.8, .9, .78, r)
    H.flush('goods-l2')
    endwall(W, 11.35, 1, 1.0, back, c, 'l2-a', 72)
    w = 2.8
    hit = lambda px, py=392: W.hit(px, py, w)
    z = hit(350, 389)[1]
    plan = [(hit(px)[0], t, k, a) for px, t, k, a in ((318, (4, 1), 'coat', .3), (326, (1, 0), 'coat', .2), (333, (0, 4), 'shirt', .4), (341, (0, 1), 'jacket', .3), (349, (1, 4), 'jacket', .2), (356, (3, 1), 'jacket', .1), (363, (3, 0), 'coat', .2), (370, (0, 3), 'jacket', .3), (377, (4, 0), 'shirt', .0),
                                                      (386, (2, 0), 'jacket', .4), (396, (0, 1), 'jacket', .8), (404, (0, 5), 'shirt', .5), (411, (2, 5), 'jacket', .3))]
    rail('rail-l2-a', W, hit(312)[0], hit(418)[0], w, z, r, c, plan=plan, legs=.9)
    rail('rail-l2-b', W, 12.2, 15.6, 3.9, 1.8, r)


def shop_r1():
    W, r = RIGHT, random.Random(23)
    c, back = 4.32, 6.0
    room(W, 4.2, 15.35, .5, back, c, 'r1')
    H = Heap()
    for px, py, w in ((1261, 214, 1.4), (1219, 252, 1.7), (1243, 252, 2.2)):
        lamps(H, W, [W.hit(px, py, w)[0]], [w], c, .085)
    lamps(H, W, [5.2, 7.2, 9.2, 11.6], [3.4, 5.0], c)
    lamps(H, W, [5.2, 7.2], [1.4], c)
    f = math.radians(W.turn()) + math.pi / 2                            # faces the walk
    # the coat on its stand in the corner of the window
    w = 1.0
    u, zt = W.hit(1213, 397, w)
    zb = W.hit(1213, 460, w)[1]
    P = Place(W(u, w, zt), f - .25)
    hanger(H, P, 'brass')
    top(H, P, (1, 2), (zt - zb) * .62, .15, .02, .60, 14, r, (0, 4), (3, 1))
    skirt = cell(1, 5)                                                # and a pleated skirt under it, fuller at one side
    H.loft('cloth', [[P((q * .12 + .02 * (1 - q)) * math.cos(t) * (1 + .22 * k * (j % 2)) + .03 * k * (math.cos(t) > 0), .09 * math.sin(t) * (1 + .22 * k * (j % 2)), -(zt - zb) * (.56 + .46 * k) - .02 * k * math.sin(t * 2)) for j, t in ((j, math.tau * j / 28) for j in range(28))] for k, q in ((0, 1.05), (.5, 1.35), (1, 1.75))], skirt, (False, True))
    H.rod('metal', W(u, w, .05), W(u, w, zt + .04), .014, 6)
    for s in (-.15, .15):                                             # its foot, on small wheels
        H.box('metal', (u - .26, w + s - .02, .07), (u + .26, w + s + .02, .11), W)
        for t in (-.22, .22):
            H.rod('metal', W(u + t, w + s - .014, .04), W(u + t, w + s + .014, .04), .034, 10)
    H.box('metal', (u - .03, w - .15, .075), (u + .03, w + .15, .105), W)
    q, zb = W.hit(1247, 470, 1.2)
    bag(H, W(q, 1.2, zb), f + .3, (3, 1), .30, .34, .1)
    for px in (1186, 1238):                                          # a second, inner frame behind the glass
        q = W.hit(px, 400, .78)[0]
        H.box('frame', (q - .02, .76, .17), (q + .02, .80, c), W, skip=(0, 1))
    H.box('frame', (4.7, .765, 3.32), (14.6, .795, 3.36), W)
    # low bench with shoes and a bag
    b0, b1 = W.hit(1240, 516, 1.05)[0], 7.8
    H.box('oak', (b1, .85, .30), (b0, 1.45, .36), W)
    for q in (b1 + .2, (b0 + b1) / 2, b0 - .2):
        H.box('oak', (q - .04, .95, 0), (q + .04, 1.35, .30), W, skip=(0, 1))
    bag(H, W(b0 - .55, 1.1, .36), f, (3, 1), .36, .34, .16)
    for q in (.95, 1.3, 1.9):
        shoes(H, W(b0 - q, 1.1, .36), f + .3, (r.choice([1, 3]), r.randrange(8)))
    folded(H, W(b0 - 2.4, 1.15, .36), f + math.pi, r, 5)
    # track with spots
    tu0, tz = W.hit(1236, 277, 1.6)
    H.box('metal', (6.0, 1.58, c - .22), (13.6, 1.62, c - .18), W)
    for q in (7.0, 8.6, 10.0, 11.0, 12.6):
        p = W(q, 1.6, c - .2)
        H.rod('metal', p, p + Vector((-.04, .02, -.12)), .012, 6)
        H.rod('metal', p + Vector((-.02, -.02, -.1)), p + Vector((.10, .1, -.24)), .04, 10)
        H.rod('metal', W(q, 1.6, c - .2), W(q, 1.6, c), .008, 5)
    for i in range(4):
        p = 4.6 + i * 2.3
        shelf(H, W, p, p + 2.0, back, 50 + i)
    H.box('cream', (15.31, 1.6, .9), (15.345, 3.4, 2.7), W)               # a pale board on the end wall
    table(H, W, 7.0, 3.6, 1.8, .9, .78, r)
    table(H, W, 10.4, 3.6, 1.8, .9, .78, r)
    figure(H, W(5.2, 1.3, .012), f, r, ('dress', (6, 0), (3, 0), (0, 4)))
    H.flush('goods-r1')
    endwall(W, 4.2, 1, .5, back, c, 'r1-a', 73)
    rail('rail-r1-b', W, 10.2, 12.6, 2.2, 1.75, r)
    w = 1.45
    hit = lambda px, py=372: W.hit(px, py, w)
    z = hit(1262, 354)[1]
    plan = [(hit(px)[0], t, k, a) for px, t, k, a in ((1263, (7, 4), 'coat', -.42), (1288, (3, 1), 'coat', -.5), (1304, (1, 5), 'coat', -.2), (1313, (0, 3), 'coat', .1), (1325, (4, 0), 'jacket', -.2), (1338, (2, 2), 'coat', .2), (1350, (0, 1), 'dress', -.1), (1366, (6, 1), 'coat', .1))]
    rail('rail-r1-a', W, hit(1386)[0], hit(1246)[0], w, z, r, c, plan=plan, legs=.6, k=1.34)


def shops():
    H = Heap()
    H.box('pilaster', (SOUTH - .1, 0, 0), (-5.8, 1.3, soffit), LEFT, skip=(0, 1))
    H.box('pilaster', (SOUTH - .1, 0, 0), (-5.8, 1.3, soffit), RIGHT, skip=(0, 1))
    for W in (LEFT, RIGHT):
        H.box('frame', (SOUTH, -.02, 0), (-5.79, 0, .13), W, skip=(0,))
    H.flush('corners')
    front(LEFT, -5.8, .9, 1.0, (-3.6, -1.35), (-3.4, -1.55), 'l0', after=1.3)
    front(LEFT, 2.2, 10.55, 1.3, (LEFT.hit(32, 400, 1.3)[0], 4.95), (3.1, 4.7), 'l1')
    front(LEFT, 11.75, 20.2, 1.0, (14.6, 18.05), (18.15, 19.65), 'l2', wood=True, after=1.5)
    front(RIGHT, -5.8, 3.4, .5, (-3.1, -.2), (-2.9, -1.3), 'r0')
    front(RIGHT, 4.6, 14.9, .5, (RIGHT.hit(1226, 300, .5)[0], 7.7), (5.6, 7.4), 'r1', thick=.05)
    front(RIGHT, 16.1, 22.45, .5, (18.2, 20.6), (20.8, 22.2), 'r2', after=.2, thick=.05)
    G = Heap()                                                        # a lit niche on the far shop's end wall: all the painter sees of it
    G.box('cream', (22.86, .52, .3), (22.9, 1.5, 3.3), RIGHT, skip=(3,))
    for z in (.95, 1.75, 2.55):
        G.box('oak', (22.66, .56, z - .03), (22.86, 1.46, z), RIGHT)
        G.box('strip-warm', (22.80, .60, z - .055), (22.85, 1.42, z - .03), RIGHT)
        for w in (.68, .95, 1.22):
            bag(G, RIGHT(22.76, w, z), math.radians(RIGHT.turn()) + math.pi / 2, random.Random(z * w).choice([(1, 3), (0, 1), (3, 1)]), .2, .24, .1)
    for w, z in ((.62, 3.05), (.80, 2.35)):
        G.loft('bulb', [ring(Place(RIGHT(22.4, w, z)), 0, 0, .07 * math.sin(t), .07 * math.cos(t), .07 * math.cos(t), 10) for t in (-1.5, -.8, 0, .8, 1.5)])
        G.rod('frame', RIGHT(22.4, w, z), RIGHT(22.4, w, 4.5), .006, 4)
    G.flush('niche')
    shop_l1()
    shop_l2()
    shop_r1()
    room(LEFT, -5.75, 1.0, 1.0, 6.4, 3.95, 'l0')
    dress_shop(LEFT, -5.75, 1.0, 1.0, 6.4, 3.95, 'l0', 60, door=(-3.4, -1.55))
    room(RIGHT, -5.75, 3.8, .5, 5.6, 3.95, 'r0')
    dress_shop(RIGHT, -5.75, 3.8, .5, 5.6, 3.95, 'r0', 61, door=(-2.9, -1.3))
    room(RIGHT, 15.7, 22.9, .5, 5.2, 4.50, 'r2')
    dress_shop(RIGHT, 15.7, 22.5, .5, 5.2, 4.50, 'r2', 62, door=(20.8, 22.2))


# -- the second hall: a wall that swings in towards the doors, glass above, and the food court's doors --------------------------------

s_low = lambda u: 5.34 - .062 * u                                     # foot and top of its bulkhead
s_top = lambda u: 6.85 - .094 * u
roof2 = lambda y: 7.25 + (y - BY1) * .118
SLEN = 19.05


def second_hall():
    W, H = SPLAY, Heap()
    hu = lambda px, py=470: W.hit(px, py)[0]
    # windows from the painting: a pair, a dark door, a pilaster, a narrow one, a blade of light, a black pillar, a wide one
    a0, a1, b0, b1 = hu(587), hu(623), hu(640), hu(695)
    d0, d1 = hu(700), hu(719)
    p0, p1, c0, c1 = hu(722), hu(740), hu(753), hu(779)
    k0, k1, e0, e1 = hu(801), hu(819), hu(821), hu(868)
    head = 4.05
    wall = lambda u0, u1, m='band', w=0: H.box(m, (u0, w, 0), (u1, .3, s_low), W, skip=(0, 1))
    H.box('band', (a0 - .2, 0, head), (d1, .3, s_low), W, skip=(1,))
    H.box('band', (d1, 0, 3.8), (SLEN, .3, s_low), W, skip=(1,))
    wall(-.3, a0, 'pilaster')
    wall(a1, b0, 'pilaster')
    wall(b1, d0, 'pilaster')
    wall(d1, p0, 'pilaster')
    wall(p0, p1, 'pilaster', -.22)
    wall(p1, c0, 'band')
    wall(c1, k0, 'pilaster')
    wall(k0, k1, 'band', -.3)
    for z in (1.3, 2.6, 3.9):
        H.box('joint', (k0 - .003, -.303, z), (k1 + .003, 0, z + .012), W, skip=(0, 1))
    H.box('strip-v', (k1, -.225, .02), (k1 + .02, -.185, lambda u: s_low(u) - .01), W, skip=(5,))
    H.box('core-v', (k1 + .02, -.212, .03), (k1 + .024, -.198, lambda u: s_low(u) - .02), W, skip=(5,))
    wall(e1, SLEN, 'band')
    for a, b, z in ((a0, a1, head), (b0, b1, head), (c0, c1, 3.8), (e0, e1, 3.8)):
        ps = [a + (b - a) * i / max(1, round((b - a) / 1.6)) for i in range(1, max(1, round((b - a) / 1.6)))]
        glazing(H, W, a, b, .12, 0, z, ps, thick=.06)
    H.box('frame', (d0, .1, 2.42), (d1, .2, 2.55), W)
    H.box('glass-dark', (d0, .14, 2.55), (d1, .16, head), W, skip=(0, 1, 3, 5))
    sliding('door-s1', W, d0, d1, .2, wood=False, way_=-1)
    H.box('strip-v', (hu(795), -.05, 3.25), (hu(799), .0, s_low), W, skip=())
    for u, w, m, q in ((k0 + .22, -.3, 'timber', 'cream'), (e1 + .35, 0, 'cream', 'strip-v'), (e1 + 1.7, 0, 'band', 'cream')):
        if u + 1.0 < (k1 - .1 if w else SLEN):
            H.box('frame', (u, w - .03, 1.0), (u + 1.0, w, 2.55), W)
            poster(H, W, u + .04, u + .96, w - .034, 1.05, 2.5, {'timber': 0, 'cream': 1}.get(m, 2))
    # the bulkhead over them
    H.box('panel', (-.4, -.3, s_low), (SLEN + .1, .3, s_top), W, skip=(3, 5))
    for u in range(2, 19, 3):
        H.beam('joint', W(u, -.302, s_low(u) + .01), W(u, -.302, s_top(u) - .02), .012, .006, -W.n)
    # upper glass and the dim gallery behind it: on the left, over the doors, and on the right
    E = Heap()
    e_top = 5.12
    X0, X1 = W(SLEN).x, 5.2

    def upper(F, u0, u1, low, w=0, step=1.55):
        hi = lambda u: roof2(F(u).y) - .05
        n = max(1, round((u1 - u0) / step))
        for i in range(n):
            p, q = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
            E.box('glass-dark', (p, w, low), (q, w + .012, hi), F, skip=(0, 1, 3, 5))
            E.box('steel', (p - .03, w - .05, low), (p + .035, w + .07, hi), F, skip=(0, 1))
        lo = lambda u: low(u) if callable(low) else low
        for h_ in (1.05, 2.0):
            E.box('steel', (u0, w - .02, lambda u: lo(u) + h_), (u1, w + .05, lambda u: lo(u) + h_ + .05), F)
        # the picture stands two metres behind
        L = [(u0 - 1.5, w + 2.2, lo(u0) - .3), (u1 + 1.5, w + 2.2, lo(u1) - .3), (u1 + 1.5, w + 2.2, hi(u1) + 1), (u0 - 1.5, w + 2.2, hi(u0) + 1)]
        a = u0 * .021 + F.o.x * .013
        E.add('gallery', [F(*p) for p in L], [(0, 1, 2, 3) if F.side > 0 else (3, 2, 1, 0)], [(a, 0), (a + (u1 - u0) / 30, 0), (a + (u1 - u0) / 30, 1), (a, 1)])
        E.box('soffit', (u0 - 1.5, w + .1, lambda u: lo(u) - .12), (u1 + 1.5, w + 2.2, lambda u: lo(u) - .02), F, skip=(0,))
    upper(W, -.2, SLEN, s_top, .1)
    upper(END, X0 - .2, X1 + .2, e_top, .1)
    upper(EAST, 23.6, NORTH, 5.12, .1)
    # lamps hung in the gallery over the doors
    for px, py, w in ((963, 294, 1.2), (969, 321, .9), (885, 331, .9), (847, 335, 1.0), (1007, 337, 1.0), (850, 312, 1.4), (930, 300, 1.7)):
        r_ = VIEW.ray(px, py)
        p = VIEW.at + r_ * ((NORTH + w) / r_.y)
        E.loft('bulb', [ring(Place(p), 0, 0, .13 * math.sin(t), .13 * math.cos(t), .13 * math.cos(t), 8) for t in (-1.5, -.8, 0, .8, 1.5)])
        E.rod('frame', p, p + Vector((0, 0, 3)), .008, 4)
    E.flush('gallery')

    # the end wall with the doors to the food court
    x = lambda px: VIEW.on(px, 440, 'y', NORTH).x
    dl, dr = x(890), x(945)
    H.box('panel', (X0 - .3, -.25, 3.72), (X1, .3, e_top), END, skip=(4,))
    H.box('frame', (X0 - .3, -.02, 3.5), (X1, .2, 3.72), END, skip=(1,))
    H.box('strip-v', (x(889), -.28, 3.74), (x(930), -.25, 3.82), END)
    H.box('joint', (x(930), -.30, 3.80), (x(1011), -.25, 4.52), END)
    H.box('frame', (dl, -.03, 2.42), (dr, .16, 2.92), END)
    for px0, px1 in ((dl - .12, dl), (dr, dr + .12), (x(993), x(996)), (3.4, 3.5), (X1 - .1, X1)):
        H.box('frame', (px0, -.04, 0), (px1, .16, 3.5), END, skip=(0, 1))
    H.box('band', (X0 - .3, 0, 0), (dl - .12, .2, 3.5), END, skip=(0, 1))
    H.box('glass', (dl, .05, 2.92), (dr, .06, 3.5), END, skip=(0, 1, 3, 5))
    for a, b in ((dr + .12, x(993)), (x(996), 3.4), (3.5, X1 - .1)):
        H.box('frame', (a, 0, 0), (b, .12, .16), END, skip=(0,))
        H.box('glass', (a, .05, .16), (b, .06, 3.5), END, skip=(0, 1, 3, 5))
        H.box('frame', (a, .02, 2.42), (b, .1, 2.5), END)
    # right side: a shop, then a quiet corner with a bench and plants
    H.box('band', (23.6, 0, 3.8), (NORTH, .25, 4.1), EAST, skip=(1,))
    H.box('panel', (23.6, -.25, 4.1), (NORTH, .25, 5.12), EAST, skip=(3, 5))
    H.box('pilaster', (32.6, 0, 0), (NORTH, .3, 3.8), EAST, skip=(0, 1))
    H.box('pilaster', (23.6, 0, 0), (24.2, .3, 3.8), EAST, skip=(0, 1))
    H.box('strip', (24.2, -.04, 3.94), (32.6, .01, 4.06), EAST)
    H.box('strip-v', (32.62, -.04, .02), (32.73, .01, 4.06), EAST)
    glazing(H, EAST, 24.2, 32.6, .15, 0, 3.8, (26.2, 28.2, 29.9), (30.1, 31.7), thick=.07)
    for y in (34.6, 36.6, 38.4):
        H.box('joint', (y, -.004, .1), (y + .012, 0, 3.8), EAST)
    for y, m, q in ((35.2, 'cream', 'strip-v'), (37.6, 'timber', 'cream')):  # two posters over the bench
        H.box('frame', (y, -.03, 1.15), (y + 1.0, 0, 2.55), EAST)
        poster(H, EAST, y + .05, y + .95, -.034, 1.2, 2.5, 3 if m == 'cream' else 2)
    H.box('frame', (32.75, -.015, 0), (NORTH, .02, .12), EAST)
    H.flush('second-hall')
    sliding('door-r3', EAST, 30.1, 31.7, .22, way_=-1)
    words('sign-food', mat('letters'), 'FOOD COURT', .30, (x(970), NORTH - .305, 4.16), (90, 0, 0), .004, BOLD)

    # sliding doors in the middle
    mid = (dl + dr) / 2
    sliding('door-food-w', END, dl, mid - .03, .17, way_=-1, pane='glass-dark')
    o = sliding('door-food-e', END, mid + .03, dr, .17, way_=1, pane='glass-dark')
    way('food-court', (mid, NORTH + .1, 0), 180, 'door-food-w', (round(dr - dl, 2), 2.4))
    beyond(dl, dr, X0, X1)

    # rooms behind the splay's windows and the right hand shop
    room(W, .15, d1 + .15, .3, 5.0, 4.3, 's1')
    dress_shop(W, .15, d1 + .15, .3, 5.0, 4.3, 's1', 63, door=(d0, d1))
    L = Heap()
    for px, py, w, big in ((600, 397, 1.4, .12), (612, 418, 1.8, .11), (652, 397, 1.5, .12), (841, 435, 1.6, .12), (767, 405, 1.6, .1)):
        u, z = W.hit(px, py, w)
        p = W(u, w, z)
        L.loft('bulb', [ring(Place(p), 0, 0, big * math.sin(t), big * math.cos(t), big * math.cos(t), 10) for t in (-1.5, -.8, 0, .8, 1.5)])
        L.rod('frame', p, W(u, w, 4.05), .008, 4)
    u, z = W.hit(650, 373, 1.4)
    L.box('bulb', (u - .5, 1.36, z - .05), (u + .5, 1.44, z + .05), W)
    rr, f = random.Random(8), math.radians(W.turn()) - math.pi / 2      # figures in the windows
    for px, q in ((674, .5), (687, .1), (846, .4), (858, -.1)):
        L.box('cream', (hu(px) - .35, .55, 0), (hu(px) + .35, 1.25, .14), W, skip=(0,))
        figure(L, W(hu(px), .9, .14), f + q, rr, head=q > 0)
    L.flush('lamps-s')
    room(W, p1 + .1, e1 + .1, .3, 4.6, 4.1, 's2')
    dress_shop(W, p1 + .1, e1 + .1, .3, 4.6, 4.1, 's2', 64, till=False)
    room(EAST, 23.9, 32.9, .3, 5.0, 4.0, 'r3')
    dress_shop(EAST, 23.9, 32.9, .3, 5.0, 4.0, 'r3', 65, door=(30.1, 31.7))


def beyond(dl, dr, X0, X1):
    """A few metres of the food court behind the end doors."""
    H, y1 = Heap(), NORTH + 4.4
    H.quad('court', [(X0 - 1, y1, 0), (X1 + .3, y1, 0), (X1 + .3, y1, 3.9), (X0 - 1, y1, 3.9)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    H.box('shop-wall', (X0 - 1.1, NORTH + .2, 0), (X0 - 1, y1, 3.9), skip=(0, 1))
    H.box('shop-wall', (X1 + .2, NORTH + .2, 0), (X1 + .3, y1, 3.9), skip=(0, 1))
    H.quad('shop-ceiling', [(X0 - 1, NORTH + .1, 3.6), (X0 - 1, y1, 3.6), (X1 + .3, y1, 3.6), (X1 + .3, NORTH + .1, 3.6)])
    lamps(H, ROOM, [-3, -1.4, .3, 1.9, 3.6], [NORTH + 1.4, NORTH + 3.2], 3.6, .1)
    r = random.Random(5)
    for x in (-2.7, .75, 2.6, 4.3):
        for (px, py, pr) in ((x, NORTH + 2.6, .42),):
            H.loft('oak', [ring(Place((px, py, 0)), 0, 0, z, pr, pr, 18) for z in (.71, .74)], smooth=False)
            H.rod('metal', (px, py, .02), (px, py, .71), .03, 8)
            H.loft('metal', [ring(Place((px, py, 0)), 0, 0, z, .24, .24, 14) for z in (.0, .02)], caps=(False, True), smooth=False)
            for s in (-1, 1):
                H.box('oak', (px + s * .62 - .2, py - .2, .43), (px + s * .62 + .2, py + .2, .46))
                H.box('oak', (px + s * .82 - .015, py - .2, .46), (px + s * .82 + .015, py + .2, .85))
                for a in (-.17, .17):
                    for b in (-.17, .17):
                        H.rod('metal', (px + s * .62 + a, py + b, 0), (px + s * .62 + a, py + b, .43), .011, 5)
        p = Vector((x, NORTH + 2.6, 2.2))
        H.loft('bulb', [ring(Place(p), 0, 0, .11 * math.sin(t), .11 * math.cos(t), .11 * math.cos(t), 10) for t in (-1.5, -.8, 0, .8, 1.5)])
        H.rod('frame', p, p + Vector((0, 0, 1.4)), .008, 4)
    H.flush('food-court-glimpse')


# -- the roof ------------------------------------------------------------------------------------------------------------------------

def roof():
    H, G = Heap(), Heap()
    on = lambda px, py, z: VIEW.on(px, py, 'z', z)
    l = lambda px, py: Vector((lambda y: (FACE_L(y), y, 6.76))(on(px, py, 6.76).y))            # a point on the left edge
    zr = lambda y: 6.62 + .10 * min(BY0 - y, 7)
    rgt = lambda y: Vector((FACE_R, y, zr(y)))
    N = dict(L0=Vector((FACE_L(BY0), BY0, 6.74)), F=Vector((VIEW.on(753, 213, 'y', BY0).x, BY0, 6.62)), G=Vector((VIEW.on(893, 198, 'y', BY0).x, BY0, 6.62)), R0=Vector((FACE_R, BY0, 6.62)),
             C=l(520, 172), A=l(368, 93), B=on(510, 0, 7.7), J=on(790, 0, 7.7), U=on(373, 0, 7.5), I=rgt(VIEW.on(1037, 70, 'x', FACE_R).y))
    at = lambda a, b, px: min((a.lerp(b, k / 400) for k in range(401)), key=lambda p: abs(VIEW.px(p)[0] - px))
    N['D'], N['E'], N['H'] = at(N['F'], N['B'], 637), at(N['F'], N['B'], 663), at(N['G'], N['J'], 841)
    print('roof', {k: tuple(round(c, 1) for c in v) for k, v in N.items()})
    yb = min(N['B'].y, N['J'].y)
    left = lambda y: Vector((FACE_L(y), y, 6.76))
    N['Jr'] = rgt(yb + .4)
    # behind the painting's edge the same pattern goes on, turned about
    y1, y2 = yb - 5.2, SOUTH
    N.update(P=Vector((-5.6, y1 + .6, 7.7)), Q=Vector((-1.4, y1 - .4, 7.7)), Ql=left(y1 + 2.2), Qr=rgt(y1 + 1.2), S0=Vector((FACE_L(y2), y2, 6.76)), S1=Vector((-5.9, y2, 6.76)), S2=Vector((-1.9, y2, 6.76)), S3=Vector((FACE_R, y2, 7.1)), M=left(y1 - 2.4), Mr=rgt(y1 - 3.4))
    panes = ['L0 C D F', 'C A B D', 'A U B', 'F E H G', 'D B J H E', 'G H I R0', 'H J Jr I', 'A Ql U', 'U Ql P', 'U P B', 'B P Q J', 'J Q Qr Jr', 'Ql M P', 'M S0 S1 P', 'P S1 S2 Q', 'Q S2 Mr Qr', 'S2 S3 Mr']
    seen, tris, edges = set(), [], []
    for q in panes:
        K = q.split()
        pts = [N[k] for k in K]
        for i in range(1, len(pts) - 1):
            t = [pts[0], pts[i], pts[i + 1]]
            tris.append(t)
            G.add('drops', t, [(0, 1, 2)], [(p.x / 4.4, p.y / 4.4) for p in t])
        for a, b in zip(K, K[1:] + K[:1]):
            e = tuple(sorted((a, b)))
            if e in seen:
                continue
            seen.add(e)
            rim = {a, b} <= {'L0', 'C', 'A', 'Ql', 'M', 'S0'} or {a, b} <= {'L0', 'F', 'G', 'R0'} or {a, b} <= {'R0', 'I', 'Jr', 'Qr', 'Mr', 'S3'} or {a, b} <= {'S0', 'S1', 'S2', 'S3'}
            wide, deep = (.10, .10) if rim else (.075, .07)
            edges.append((N[a], N[b], wide, deep))
    H.beam('steel', at(N['F'], N['B'], 625), on(777, 0, 7.7), .05, .07)
    # the upstand between bulkhead and roof on the left: posts and glass
    ys = [N['C'].y, N['A'].y, N['Ql'].y, N['M'].y, 16.6, 12.3]
    for y in ys:
        H.beam('steel', (FACE_L(y), y, crown(y)), (FACE_L(y), y, 6.76), .07, .07, (0, 1, 0))
    G.quad('glass', [(FACE_L(SOUTH), SOUTH, crown(SOUTH)), (FACE_L(BY0), BY0, crown(BY0)), (FACE_L(BY0), BY0, 6.7), (FACE_L(SOUTH), SOUTH, 6.7)])
    # close the edges against the sky
    H.quad('band', [(FACE_L(BY0) - .55, BY0, 6.80), (FACE_L(BY0), BY0, 6.80), (FACE_L(SOUTH), SOUTH, 6.80), (FACE_L(SOUTH) - .55, SOUTH, 6.80)][::-1])
    # the second hall's roof: straight bars, rising to the north
    xs = lambda y: -10.6 + (y - BY1) * .372
    n = 9
    for i in range(n + 1):
        y = BY1 + (NORTH + .2 - BY1) * i / n
        a, b = Vector((xs(y) - .3, y, roof2(y))), Vector((5.4, y, roof2(y)))
        H.beam('frame', a, b, .1, .22)
        if i:
            G.quad('drops', [a0, b0, b, a], [(p.x / 4.4, p.y / 4.4) for p in (a0, b0, b, a)])
        a0, b0 = a, b
    for k in range(5):
        x = -8 + k * 3
        y0 = max(BY1, BY1 + (x + 10.4) / .372)
        H.beam('frame', (x, min(y0, 38), roof2(min(y0, 38))), (x, NORTH + .2, roof2(NORTH + .2)), .06, .14) if y0 < 38 else None
    # the bridge's back, seen from the second hall
    H.box('panel', (-11.2, BY1 - .1, soffit(BY1)), (2.8, BY1, 7.4), skip=(0, 1, 2))
    H.box('glass-dark', (-9.8, BY1 + .0, 5.95), (1.4, BY1 + .012, 7.0), skip=(0, 1, 2, 3, 5))
    for x in range(-10, 2, 2):
        H.box('frame', (x - .03, BY1 - .02, 5.9), (x + .03, BY1 + .04, 7.05), skip=(0, 1, 2))
    H.box('strip', (-10.3, BY1, soffit(BY1) + .04), (1.45, BY1 + .04, soffit(BY1) + .15))
    H.quad('band', [(-11, BY0 + .4, 6.61), (3, BY0 + .4, 6.61), (3, BY1, 7.3), (-11, BY1, 7.3)])
    H.flush('roof-frame')
    G.flush('roof-glass')

    # Beads and runs standing on the glass, as upright slivers turned to the painter: solid, so that a soft distance leaves them sharp.
    F, r = Heap(), random.Random(7)

    def glass(x, y):
        if y > BY1:
            return roof2(y)
        for a, b, c in tris:
            d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y)
            if abs(d) < 1e-6:
                continue
            u, v = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d, ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d
            if u >= 0 and v >= 0 and u + v <= 1:
                return u * a.z + v * b.z + (1 - u - v) * c.z
        return None

    def fleck(m, x, y, z, w, ln):
        d = Vector((y, -x, 0)).normalized() * w
        c = Vector((x, y, z))
        F.add(m, [c, c + d + Vector((0, 0, ln * .4)), c + Vector((0, 0, ln)), c - d + Vector((0, 0, ln * .4))], [(0, 1, 2, 3)], GLASS(r.choice((0, 0, 1, 1, 2))))
    for p, q, wide, deep in edges:                                    # the bars, with wet light along them, broken here and there
        d = q - p
        o, z = Vector((d.y, -d.x, 0)).normalized() * wide / 2, Vector((0, 0, 1))
        F.quad('streaks', [p - o - z * deep, p + o - z * deep, q + o - z * deep, q - o - z * deep][::-1], GLASS(3))
        for s in (-1, 1):
            F.quad('streaks', [p + o * s - z * deep, q + o * s - z * deep, q + o * s + z * .04, p + o * s + z * .04][::s], GLASS(4))
            F.quad('streaks', [p + o * s * 1.02 - z * (deep + .001), q + o * s * 1.02 - z * (deep + .001), q + o * s * .84 - z * (deep + .001), p + o * s * .84 - z * (deep + .001)][::-s], GLASS(6))
        o, n = o.normalized(), max(2, round(d.length / .9))
        for k in range(n):
            if r.random() < .3:
                continue
            a = r.uniform(0, .5)
            a, b = p + d * ((k + a) / n), p + d * ((k + a + r.uniform(.2, .9)) / n)
            for s in (-1, 1):
                c, w = o * s * (wide / 2 + .001), r.uniform(.001, .0028)
                F.add('streaks', [a + c + Vector((0, 0, w - deep)), b + c + Vector((0, 0, w - deep)), b + c - Vector((0, 0, deep + w)), a + c - Vector((0, 0, deep + w))], [(0, 1, 2, 3)], GLASS(5))
    for k in range(14000):
        x, y = r.uniform(-8.7, 3.2), r.uniform(-6, 37) if k < 7000 else r.uniform(7, 18.3)
        z = glass(x, y)
        if z is None or BY0 < y < BY1:
            continue
        far = max(.5, math.hypot(x, y) / 12)
        w = r.choice([.0022, .0026, .003, .0036, .0046, .0065, .009]) * far
        fleck('streaks', x, y, z + .02, w, min(.15, max(w * 2.4, r.choice([.010, .014, .018, .026, .05]) * far)))
    def run(x, y, ln, w, k):
        """A thread of water along the glass, towards the painter or away: he sees it upright."""
        d = Vector((x, y, 0)).normalized()
        o = Vector((d.y, -d.x, 0)) * w
        L = [Vector((x, y, 0)) - d * ln * k / 6 for k in range(7)]
        zs = [glass(p.x, p.y) for p in L]
        for (p, a), (q, b) in zip(zip(L, zs), zip(L[1:], zs[1:])):
            if a is not None and b is not None and not (BY0 < p.y < BY1):
                p, q = p + Vector((0, 0, a + .015)), q + Vector((0, 0, b + .015))
                F.quad('streaks', [p - o, p + o, q + o, q - o], GLASS(k))
    for _ in range(270):                                              # water that runs: one unbroken thin thread, brighter at its foot
        x, y = r.uniform(-8.6, 3), r.uniform(-4, 36)
        if glass(x, y) is None:
            continue
        far = max(.5, math.hypot(x, y) / 12)
        ln, w = r.choice([.3, .5, .8, 1.2, 2.4]) * r.uniform(.7, 1.3) * (far if y < BY0 else .25 * far), r.uniform(.0022, .0045) * far
        run(x, y, ln, w, r.choice((1, 2, 2)))
        run(x, y, ln * r.uniform(.05, .25), w * 1.8, 0)
    F.flush('rain-falling')
    # The clouds hang just over the glass, laid on as the painter sees them: a soft distance then blurs neither them nor the rain.
    C = Heap()

    def lid(P):
        V = [Vector(p) for p in P]
        az = [math.atan2(p.x, p.y) for p in V]
        az = [a + math.tau * round((az[0] - a) / math.tau) for a in az]
        C.add('sky', V, [(0, 1, 2, 3)], [(a / math.tau * 2, math.asin((p - VIEW.at).normalized().z) / 1.6) for a, p in zip(az, V)], smooth=True)
    hi = lambda x, y: (glass(min(max(x, -8.2), 1.5), min(max(y, -6.1), 18.3)) or 6.9) + .22
    for i in range(22):
        for j in range(50):
            x0, x1, y0, y1 = -9.5 + i * .52, -9.5 + (i + 1) * .52, SOUTH - .3 + j * .5, SOUTH - .3 + (j + 1) * .5
            lid([(x, y, hi(x, y)) for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))])
    for i in range(24):
        for j in range(18):
            x0, x1, y0, y1 = -10.9 + i * .7, -10.9 + (i + 1) * .7, BY1 + j, BY1 + j + 1.01
            lid([(x, y, roof2(y) + .3) for x, y in ((x0, y0), (x0, y1), (x1, y1), (x1, y0))])
    C.flush('clouds')


def sky_and_city():
    n, k = 48, 14
    H, c, r = Heap(), Vector((-4, 16, -6)), 120
    V, T = [], []
    for j in range(k + 1):
        e = -.05 + (math.pi / 2 + .05) * j / k
        for i in range(n + 1):
            a = math.tau * i / n
            V.append(c + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * r)
            T.append((i / n * 2, e / 1.6))
    F = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(k) for i in range(n)]
    H.add('sky', V, F, T, smooth=True)
    H.flush('sky')
    H = Heap()
    # the dark towers that show through the roof, then others all round
    for px0, px1, py, dist in ((474, 521, 72, 80), (617, 697, 118, 70), (700, 735, 160, 95)):
        a, b = VIEW.away(px0, py, dist), VIEW.away(px1, py, dist)
        T, ln, top_ = Wall((a.x, a.y), (b.x - a.x, b.y - a.y), 1), (b - a).to_2d().length, min(a.z, b.z)
        for p, q, h in ((0, 1, -.14), (.10, .93, -.05), (.24, .66, 0), (.42, .45, .07)):       # it steps back towards a mast
            H.box('tower', (ln * p, q, top_ - 60 if p else -5), (ln * q, 1.5 + q, top_ + h * ln * 2), T, skip=(0,))
    r_ = random.Random(3)
    for i in range(26):
        a, d = r_.uniform(.5, 5.6), r_.uniform(60, 100)
        x, y, w = -4 + math.sin(a) * d, 16 + math.cos(a) * d, r_.uniform(8, 18)
        H.box('tower', (x - w / 2, y - w / 2, -5), (x + w / 2, y + w / 2, r_.uniform(14, 46)), skip=(0,))
    H.flush('towers')


# -- behind the painter: the street doors, a planter, benches ------------------------------------------------------------------------

def leafy(H, at, high, n, r, big=.34):
    """A broad leaved plant on a few stems."""
    at = Vector(at)
    for s in range(max(1, n // 12)):
        lean = Vector((r.uniform(-.16, .16), r.uniform(-.16, .16), 0))
        t0 = at + Vector((r.uniform(-.08, .08), r.uniform(-.08, .08), 0))
        H.rod('timber', t0, t0 + lean + Vector((0, 0, high * .9)), .012, 5)
        for i in range(12):
            k = .25 + .75 * i / 11
            a = i * 2.4 + s
            b = t0 + lean * k + Vector((0, 0, high * .9 * k))
            o = Vector((math.cos(a), math.sin(a), .9 - .5 * r.random())).normalized()
            side = Vector((-math.sin(a), math.cos(a), 0))
            ln = big * r.uniform(.75, 1.15) * (1.1 - .3 * k)
            V, T = [], []
            for q, w in ((0, .012), (.25, .75), (.55, 1), (.8, .7), (1, .03)):
                c = b + o * ln * q + Vector((0, 0, -.45 * ln * q * q))
                w *= ln * .24
                V += [c - side * w + Vector((0, 0, w * .4)), c, c + side * w + Vector((0, 0, w * .4))]
                T += [(q, 0), (q, .5), (q, 1)]
            F = [f for m in range(4) for f in ((m * 3, m * 3 + 1, m * 3 + 4, m * 3 + 3), (m * 3 + 1, m * 3 + 2, m * 3 + 5, m * 3 + 4))]
            H.add('leaf', V, F, T, smooth=True)


def planter(H, x0, x1, y0, y1, r, h=.52):
    H.box('pot', (x0, y0, .05), (x1, y1, h), skip=(1,))
    H.box('frame', (x0 + .05, y0 + .05, 0), (x1 - .05, y1 - .05, .05), skip=(0, 1))
    for a, b in (((x0, y0), (x1, y0 + .05)), ((x0, y1 - .05), (x1, y1)), ((x0, y0 + .05), (x0 + .05, y1 - .05)), ((x1 - .05, y0 + .05), (x1, y1 - .05))):
        H.box('pot', (*a, h - .001), (*b, h + .015), skip=(0,))
    H.box('soil', (x0 + .05, y0 + .05, h - .06), (x1 - .05, y1 - .05, h - .04), skip=(0, 2, 3, 4, 5))
    n = max(2, round(max(x1 - x0, y1 - y0) / .5))
    for i in range(n):
        k = (i + .5) / n
        p = (x0 + (x1 - x0) * k, (y0 + y1) / 2) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * k)
        leafy(H, (*p, h - .05), r.uniform(.6, 1.25), 36, r)
        leafy(H, (*(c + r.uniform(-.12, .12) for c in p), h - .08), r.uniform(.25, .4), 24, r, .26)


def bench(name, W, u, w, ln, face):
    H = Heap()
    for i in range(5):
        a = w - .22 + i * .092
        H.box('oak', (u - ln / 2, a, .41), (u + ln / 2, a + .075, .45), W)
    for s in (-1, 1):
        q = u + s * (ln / 2 - .25)
        H.box('frame', (q - .03, w - .2, .0), (q + .03, w + .22, .04), W)
        H.box('frame', (q - .03, w - .03, .04), (q + .03, w + .03, .37), W)
        H.box('frame', (q - .03, w - .2, .37), (q + .03, w + .22, .41), W)
    seats = [[round(c, 2) for c in W(u + k * ln / 4, w, .45)] for k in (-1.2, 0, 1.2)]
    return mark(H.flush(name), use='sit', part=name, seats=seats, face=face)


def entrance():
    W, H = STREET, Heap()
    r = random.Random(31)
    x0, x1 = XL(SOUTH) - .1, 2.72
    dl, dr = -5.6, -2.4
    top_ = 4.45
    H.box('panel', (x0, -.02, soffit(SOUTH) - .25), (x1, .3, 6.9), W, skip=(4,))
    H.box('panel', (FACE_R, -.02, 6.6), (x1, .3, 7.4), W, skip=(4,))
    H.box('strip', (x0 + .1, -.06, soffit(SOUTH) - .2), (x1 - .1, -.02, soffit(SOUTH) - .08), W)
    H.box('frame', (x0, -.03, top_ - .1), (x1, .15, soffit(SOUTH) - .25), W)
    posts = [x0 + .05, -9.2, -7.4, dl - .06, dr + .06, -.6, 1.1, x1 - .05]
    for p in posts:
        H.box('frame', (p - .05, -.04, 0), (p + .05, .14, top_), W, skip=(0, 1))
    for p, q in zip(posts, posts[1:]):
        if p > dl - .1 and q < dr + .1:
            H.box('frame', (p, -.03, 2.5), (q, .14, 2.72), W)
            H.box('glass', (p, .05, 2.72), (q, .06, top_), W, skip=(0, 1, 3, 5))
            continue
        H.box('frame', (p, -.02, 0), (q, .12, .2), W, skip=(0,))
        H.box('frame', (p, 0, 2.5), (q, .1, 2.58), W)
        H.box('glass', (p, .05, .2), (q, .06, top_), W, skip=(0, 1, 3, 5))
        a, b = W(p, .07, .2), W(q, .07, top_)
        H.quad('rain', [a, (b.x, a.y, .2), b, (a.x, a.y, top_)][::1], [(a.x / 1.6, .1), (b.x / 1.6, .1), (b.x / 1.6, 2.7), (a.x / 1.6, 2.7)])
    # a mat inside the doors
    H.box('joint', (dl + .1, SOUTH + .3, 0), (dr - .1, SOUTH + 1.9, .008), skip=(0,))
    # the street outside, under a shallow canopy
    far = SOUTH - 4.8
    H.quad('street', [(3.6, far, -.6), (-13.4, far, -.6), (-13.4, far, 6.2), (3.6, far, 6.2)], [(0, .22), (1, .22), (1, 1), (0, 1)])
    for x0_, x1_ in ((3.4, 3.6), (-13.4, -13.2)):                      # the porch's own side walls, dark stone piers
        H.box('band', (x0_, far, 0), (x1_, SOUTH - .15, 4.9), skip=(0, 1))
        for y in (SOUTH - 1.6, SOUTH - 3.1):
            H.box('pilaster', (min(x0_, x1_) - .12, y, 0), (max(x0_, x1_) + .12, y + .5, 4.9), skip=(0, 1))
    for x in (-9.6, 1.4):                                             # lamps on the footpath
        H.rod('frame', (x, SOUTH - 2.6, 0), (x, SOUTH - 2.6, 3.7), .05, 10)
        H.loft('bulb', [ring(Place((x, SOUTH - 2.6, 3.9)), 0, 0, .19 * math.sin(t), .19 * math.cos(t), .19 * math.cos(t), 14) for t in (-1.5, -.9, -.4, 0, .4, .9, 1.5)])
        H.loft('frame', [ring(Place((x, SOUTH - 2.6, 0)), 0, 0, z, q, q, 12) for z, q in ((0, .16), (.1, .15), (.3, .07))], caps=(False, True))
    H.box('band', (-13.4, far, 4.9), (3.6, SOUTH - .15, 5.0), skip=(1,))
    # a planter with a bench on either side
    planter(H, -8.75, -8.05, -4.5, -1.9, r, .46)
    # a post with the plan of the mall, a bin
    H.box('frame', (.62, -4.3, 0), (.74, -3.5, 2.05), skip=(0,))
    H.box('panel', (.612, -4.22, .75), (.618, -3.58, 1.95), skip=(0, 1, 3))
    for i, (z, y, w, h) in enumerate(((1.75, -4.1, .4, .05), (1.2, -4.12, .16, .36), (1.2, -3.9, .22, .14), (1.42, -3.9, .22, .14), (.95, -4.12, .44, .16))):
        H.box('strip-v' if i == 0 else 'cream', (.606, y, z), (.611, y + w, z + h), skip=(0, 1, 3))
    H.loft('frame', [ring(Place((.9, -2.4, 0)), 0, 0, z, q, q, 20) for z, q in ((0, .2), (.02, .22), (.8, .22), (.82, .21), (.82, .14), (.7, .13))], caps=(False, True), smooth=False)
    words('sign-out', mat('letters'), 'STREET', .34, (-4, SOUTH + .025, 4.62 + .55), (90, 0, 180), .004, BOLD)
    # plants and a bin in the corner by the food court
    planter(H, 4.35, 5.0, 33.2, 34.6, r)
    planter(H, 4.35, 5.0, 37.6, 39.0, r)
    H.flush('entrance')
    bench('bench-1', Wall((-7.45, 0), (0, 1), -1), -3.2, 0, 2.4, 90)
    bench('bench-2', Wall((.66, 0), (0, 1), -1), -.2, 0, 2.4, 270)
    bench('bench-3', Wall((4.55, 0), (0, 1), -1), 36.1, 0, 2.2, 270)
    sliding('door-street-w', W, dl, (dl + dr) / 2 - .03, .15, 2.5, way_=-1)
    sliding('door-street-e', W, (dl + dr) / 2 + .03, dr, .15, 2.5, way_=1)
    way('shannon-world', ((dl + dr) / 2, SOUTH - .1, 0), 0, 'door-street-w', (3.2, 2.45))


# -- light ------------------------------------------------------------------------------------------------------------------------------

def soft(*a):
    """An area light that does not show in the polished floor."""
    o = area(*a)
    o.visible_glossy = False
    return o


def lights():
    warm = '#ffd8b8'
    shop = [(LEFT, -5.75, 1.0, 1.0, 6.4, 3.1, 3.95), (LEFT, 1.4, 10.95, 1.3, 7.2, 3.0, 4.22), (LEFT, 11.35, 20.7, 1.0, 7.4, 3.2, 4.5), (RIGHT, -5.75, 3.8, .5, 5.6, 3.1, 3.95), (RIGHT, 4.2, 15.35, .5, 6.0, 3.3, 4.32), (RIGHT, 15.7, 22.9, .5, 5.2, 3.5, 4.5),
            (SPLAY, .15, 6.9, .3, 5.0, 3.4, 4.3), (SPLAY, 8.2, 18.6, .3, 4.6, 3.2, 4.1), (EAST, 23.9, 32.9, .3, 5.0, 3.1, 4.0)]
    for W, u0, u1, w0, w1, z, c in shop:
        p = W((u0 + u1) / 2, (w0 + w1) / 2, z)
        o = soft(p, p - Vector((0, 0, 1)), (w1 - w0 - 1.2, u1 - u0 - 1), {(LEFT, 1.4): 4.2, (LEFT, 11.35): 13.0, (RIGHT, 4.2): 13.5, (SPLAY, .15): 7.6, (SPLAY, 8.2): 7.6}.get((W, u0), 9.0) * (u1 - u0) * (w1 - w0), warm, 'shop')
        o.rotation_euler = (0, 0, math.radians(W.turn() - 90))
        p.z = c - .015
        o = soft(p, p - Vector((0, 0, 1)), (w1 - w0 - .1, u1 - u0 - .1), (1.8 if (W, u0) == (LEFT, 1.4) else 3.0) * (u1 - u0) * (w1 - w0), '#efd9c6', 'shop')
        o.rotation_euler = (0, 0, math.radians(W.turn() - 90))
    for W, u0, u1, w1, z in ((LEFT, -5.4, .7, 6.4, 3.9), (LEFT, 1.8, 10.6, 7.2, 4.1), (LEFT, 11.8, 20.3, 7.4, 4.3), (RIGHT, -5.4, 3.5, 5.6, 3.9), (RIGHT, 4.6, 15, 6.0, 4.2), (RIGHT, 16, 22.6, 5.2, 4.3), (EAST, 24.2, 32.6, 5.0, 3.9)):
        n = round((u1 - u0) / 1.9)                                    # pools of light down the back walls
        for i in range(n):
            u = u0 + (i + .5) * (u1 - u0) / n
            spot(W(u, w1 - 1.1, z), W(u, w1 - .1, 1.6), 58, warm, 54, .8, .05, 'back')
    soft((.4, NORTH + 2.3, 3.5), (.4, NORTH + 2.3, 0), (7, 3), 160, warm, 'food-court')
    # washers on the shops' end walls
    for W, u, w, v in ((LEFT, 10.2, 2.2, 10.95), (LEFT, 10.0, 4.0, 10.95), (LEFT, 20.0, 3.4, 20.7), (RIGHT, 14.6, 1.8, 15.35)):
        spot(W(u, w, 3.9), W(v, w, 1.7), 90, warm, 60, .8, .05, 'washer')
    # narrow spots on the shoulders of what hangs near the glass, and a soft light from the front for what is below
    for W, w, z, pxs, py, c, p in ((LEFT, 2.95, 1.7, (4, 48, 84, 118, 146, 176), 376, 4.1, 46), (LEFT, 2.8, 1.7, (322, 345, 368, 390, 408), 392, 4.4, 62), (RIGHT, 1.45, 1.75, (1263, 1292, 1325, 1360), 372, 4.2, 56)):
        us = [W.hit(px, py, w)[0] for px in pxs]
        for u in us:
            spot(W(u, w - .75, c), W(u, w, z - .1), p, '#ffe6cc', 40, .8, .04, 'fill-rail')
        m = (us[0] + us[-1]) / 2
        q = W(m, w - .95, .9)
        o = soft(q, q + W.n, (.9, abs(us[-1] - us[0]) + .6), 6 * abs(us[-1] - us[0]), warm, 'fill-low')
        o.rotation_euler = _facing(W.n + Vector((0, 0, .15)), W.d)
    spot(RIGHT(21.5, 1.3, 4.2), RIGHT(22.9, 1.3, 1.5), 120, warm, 80, .8, .05, 'washer')
    # what the windows throw on the polished floor before them
    for W, a, b, w, p in ((LEFT, -5.6, .8, -.05, 9), (LEFT, 2.3, 10.4, -.05, 11), (LEFT, 11.9, 20.0, -.05, 11), (RIGHT, -5.6, 3.2, -.05, 8), (RIGHT, 4.7, 14.8, -.05, 11), (RIGHT, 16.2, 22.4, -.05, 11), (SPLAY, .4, 6.6, -.05, 19), (SPLAY, 9, 18, -.05, 19), (EAST, 24.3, 32.5, -.05, 17)):
        q = W((a + b) / 2, w, 1.5)
        o = soft(q, q - W.n, (1.2, b - a), 1.8 * p * (b - a), '#ffc79c', 'window-spill')
        o.rotation_euler = _facing(-W.n + Vector((0, 0, -1.3)), W.d)
    # the strips
    pink, violet = '#f4c8c8', '#bd96de'
    for W, bays in ((LEFT, ((-5.8, .9), (2.2, 10.55), (11.75, 20.2))), (RIGHT, ((-5.8, 3.4), (4.6, 14.9), (16.1, 22.45)))):
        for a, b in bays:
            m = (a + b) / 2
            p = W(m, -.12, soffit(m) - .1)
            o = soft(p, p - W.n, (.1, b - a), 1.5 * (b - a), pink, 'strip')
            o.rotation_euler = (W(b, 0, 0) - W(a, 0, 0)).to_track_quat('Y', 'Z').to_euler()
            o.rotation_euler = _facing(-W.n + Vector((0, 0, -.6)), W.d)
            q = W(b + .055, -.1, 2.5)
            o = soft(q, q - W.n, (.1, 4.6), 5, violet, 'strip-v')
            o.rotation_euler = _facing(-W.n, Vector((0, 0, 1)))
    p = Vector((-3.4, BY0 - .1, soffit(BY0) + .06))
    o = soft(p, p + Vector((0, -1, 0)), (9.6, .1), 26, pink, 'strip')
    for x in (-6.2, -4, -1.8):
        spot((x, SOUTH + .5, 6.4), (x, SOUTH + 3.4, 0), 70, warm, 80, .9, .06, 'down')
    # downlights under the bridge and the soffits
    H = Heap()
    for px, py in ((726, 284), (852, 273), (923, 266)):
        q = VIEW.on(px, py, 'z', 5.37)
        lamps(H, ROOM, [q.x], [q.y], soffit(q.y), .08)
        spot(q - Vector((0, 0, .08)), q - Vector((0, 0, 3)), 60, warm, 110, .8, .06, 'down')
    for y in (-4, 0, 4.0, 9.0, 14.0):
        for x in (XL(y) + 1.1, 2.15):
            H.disc('lamp', (x, y, soffit(y) - .006), .022, 8)
            spot((x, y, soffit(y) - .08), (x, y, 0), 16, warm, 100, .8, .05, 'down')
    H.flush('downlights')
    # the night through the roofs, and a soft fill
    soft((-3.6, 7, 6.5), (-3.6, 7, 0), (9, 20), 560, '#a4aacc', 'roof')
    soft((-1.5, 31, 7.4), (-1.5, 31, 0), (6, 13), 560, '#a4aacc', 'roof')
    soft((-3.6, 8, .15), (-3.6, 8, 5), (11, 27), 1150, '#cdc0ba', 'fill')
    soft((-1.5, 30, .15), (-1.5, 30, 5), (6, 17), 900, '#cbbcbc', 'fill')
    soft((-4, SOUTH - .4, 2.4), (-4, 5, 1.5), (12, 3.6), 50, '#a99ac8', 'street')
    sky('#3a3850', .3)


def _facing(ahead, along):
    """The turn of a light that shines along `ahead` with its long side (y) along `along`."""
    z = -Vector(ahead).normalized()
    y = (Vector(along) - z * z.dot(Vector(along))).normalized()
    x = y.cross(z)
    return Matrix((x, y, z)).transposed().to_euler()


def build():
    start()
    surfaces()
    shell()
    shops()
    second_hall()
    roof()
    sky_and_city()
    entrance()
    lights()


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    build()
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print(f'{ID}: built in {time.time() - t:.0f}s, {tris} triangles, {len(bpy.data.materials)} surfaces')
    if len(sys.argv) > 1:
        shoot(VIEW, sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, float(sys.argv[3]) if len(sys.argv) > 3 else 1)
        print(f'shot at {time.time() - t:.0f}s')
