"""John and Lucia's home: a single storey terrace with a cast iron lace verandah, a brick garden wall with an iron gate, two
bicycles, and a narrow wet cobbled lane that bends away to the left between more terraces, at night in the rain.

The painter stands at the origin on the far footpath and looks north-west. The house stands along north (+y), its front at
x = HX; the lane keeps beside it and then turns nine degrees to the left, which is how the painting has it. The lane can be
walked from y = -28 (the way to the city) to y = 29 (a chain between bollards); beyond both it goes on as scenery.
"""
import math
import random

import numpy as np

from kit import *

ID = 'john-lucia-home'
VIEW = View((0, 0, 1.28), -41.23, 2.31, 932.1)
CLEAR = [(-7.8, 4.3, -4.2, 6.3)]                                         # the path from the gate to the verandah
R = random.Random(7)
HX, PX, WX = -7.84, -6.45, -4.53                                     # house front, verandah posts, brick wall
POSTS = [2.92, 5.11, 7.05, 8.90, 11.04]
PATH, GARDEN, DECK = .12, .16, .20                                   # heights of footpath, garden, verandah floor
SOUTH, NORTH = -28.6, 29.4                                           # where the walkable lane is chained off


# -- the lines of the lane ---------------------------------------------------------------------------------------------

def bend(points, after):
    """A smooth line x(y) through points, then straight on with the slope `after`."""
    ys, xs = zip(*points)
    ys, xs = list(ys) + [ys[-1] + 100], list(xs) + [xs[-1] + 100 * after]
    return lambda y: float(sum(np.interp(y + d, ys, xs) for d in (-1.2, -.6, 0, .6, 1.2)) / 5)


KL = bend([(-60, -3.06), (0, -3.08), (2.4, -3.19), (5.5, -3.49), (8, -3.72), (10.6, -4.02), (14, -4.44), (24, -5.75)], -.157)     # left kerb
KR = bend([(-60, -.06), (0, -.10), (2.4, -.28), (4.2, -.53), (5.65, -.78), (7.9, -1.13), (16.8, -2.42), (24, -3.4)], -.150)       # right kerb
WL = bend([(-60, WX), (9.6, WX), (12, -4.86), (23.3, -6.74)], -.157)                                                            # walls on the left
WR = lambda y: KR(y) + 1.55                                                                                                     # walls on the right


# -- frames: every wall has its own way of counting: u along it, w behind it, z up ----------------------------------------------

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
HOME = Wall((HX, 0), (0, 1), 1)                                      # u = y
NEXT = Wall((-8.5, 16.0), (-.140, 1), 1)                            # the neighbours up the lane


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

    def box(self, m, a, b, W=ROOM, skip=(), shift=(0, 0, 0)):
        """A box in a wall's frame. skip: faces to leave out (bottom, top, front, right, back, left)."""
        (u0, w0, z0), (u1, w1, z1) = a, b
        L = [(u, w, z) for z in (z0, z1) for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))]
        P = [(u + shift[0], w + shift[1], z + shift[2]) for u, w, z in L]
        return self.add(m, [W(*p) for p in L], [f for i, f in enumerate(BOX) if i not in skip], flip=W.side < 0, local=P)

    def quad(self, m, pts, uv=None):
        return self.add(m, pts, [tuple(range(len(pts)))], uv)

    def sheet(self, m, pts, start=(0, 0)):
        """A flat face whose pattern runs in metres along its first edge and square to it."""
        P = [Vector(p) for p in pts]
        x = (P[1] - P[0]).normalized()
        n = next(q for q in (x.cross(p - P[0]) for p in P[2:]) if q.length > 1e-6).normalized()
        y = n.cross(x)
        return self.add(m, P, [tuple(range(len(P)))], local=[((p - P[0]).dot(x) + start[0], (p - P[0]).dot(y) + start[1], 0) for p in P])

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

    def rod(self, m, p, q, r, sides=6, r1=None):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        V = [c + (a * math.cos(t) + b * math.sin(t)) * k for c, k in ((p, r), (q, r if r1 is None else r1)) for t in (math.tau * k / sides for k in range(sides))]
        F = [(k, (k + 1) % sides, (k + 1) % sides + sides, k + sides) for k in range(sides)]
        return self.add(m, V, F, smooth=True)

    def pipe(self, m, points, r, sides=8, closed=False, flat=1, caps=False):
        """A round bar along points; r one radius or one per point; flat squashes it upwards."""
        P = [Vector(p) for p in points]
        n = len(P)
        Q = r if isinstance(r, (list, tuple)) else [r] * n
        V, up = [], None
        for i, p in enumerate(P):
            t = (P[(i + 1) % n] - P[i - 1]) if closed else (P[min(n - 1, i + 1)] - P[max(0, i - 1)])
            t = t.normalized() if t.length > 1e-9 else Vector((0, 0, 1))
            up = up or (Vector((0, 0, 1)) if abs(t.z) < .8 else Vector((1, 0, 0)))
            up = (up - t * up.dot(t)).normalized()
            s = t.cross(up)
            V += [p + (up * math.cos(a) * flat + s * math.sin(a)) * Q[i] for a in (math.tau * k / sides for k in range(sides))]
        F = []
        for i in range(n if closed else n - 1):
            a, b = i * sides, ((i + 1) % n) * sides
            F += [(a + k, a + (k + 1) % sides, b + (k + 1) % sides, b + k) for k in range(sides)]
        if caps:
            F += [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]
        return self.add(m, V, F, smooth=True)

    def turned(self, m, at, profile, sides=12, smooth=True, spin=0):
        """A profile of (radius, height) turned round the upright through `at`."""
        at = Vector(at)
        V = [at + Vector((r * math.cos(a), r * math.sin(a), z)) for r, z in profile for a in (math.tau * k / sides + spin for k in range(sides))]
        F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(profile) - 1) for k in range(sides)]
        return self.add(m, V, F, smooth=smooth)

    def flush(self, name, at=None):
        """Make the object. at: its origin (a hinge), if not the world's."""
        me = bpy.data.meshes.new(name)
        o = Vector(at or (0, 0, 0))
        me.from_pydata([tuple(Vector(p) - o) for p in self.v], [], self.f)
        for n in self.names:
            me.materials.append(MATS[n])
        me.polygons.foreach_set('material_index', self.m)
        me.polygons.foreach_set('use_smooth', self.s)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', np.array(self.uv, np.float32).ravel())
        ob = bpy.data.objects.new(name, me)
        ob.location = o
        bpy.context.scene.collection.objects.link(ob)
        return ob


# -- surfaces ----------------------------------------------------------------------------------------------------------

def gloss(name, a):
    """Give a surface a roughness picture."""
    nt = MATS[name].node_tree
    t, c = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeSeparateColor')
    t.image = image(name + '-rough', a, data=True)
    nt.links.new(t.outputs['Color'], c.inputs['Color'])
    nt.links.new(c.outputs['Green'], nt.nodes['Principled BSDF'].inputs['Roughness'])


def haze(name, colour, much):
    """Distance: a little of the night's colour on top of a surface."""
    p = MATS[name].node_tree.nodes['Principled BSDF']
    p.inputs['Emission Color'].default_value = (*linear(colour), 1)
    p.inputs['Emission Strength'].default_value = much


def surfaces():
    t, h = render()
    mat('wall', tex=t, height=h, depth=1.6, rough=.62, size=(4.5, 2.4))
    mat('upwall', tex=np.clip(t * .74 * np.array([.90, .95, 1.10]), 0, 1), height=h, depth=1.6, rough=.5, size=(4.5, 2.4))
    mat('farwall', tex=np.clip(t * .62, 0, 1), rough=.8, size=(4.5, 2.4))
    haze('farwall', '#57525c', .06)
    t, h, g = bricks()
    mat('brick', tex=t, height=h, depth=2.2, rough=.6, size=(1.84, 1.0))
    gloss('brick', g)
    t, h, g = slates()
    mat('slate', tex=t, height=h, depth=3, rough=.3, size=(2.4, 2.4))
    gloss('slate', g)
    t = t * .5 + t.mean((0, 1)) * .5
    mat('farslate', tex=np.clip(t * 1.0 * np.array([.98, 1.0, 1.03]), 0, 1), height=h, depth=2, rough=.42, size=(2.4, 2.4))
    haze('farslate', '#5a5d70', .04)
    mat('ghost', '#2b2a30', .9)
    haze('ghost', '#4a4450', .11)
    mat('ghostroof', '#2c2c36', .8)
    haze('ghostroof', '#4a4c62', .15)
    t, h, g = sheets()
    mat('vroof', tex=t, height=h, depth=1.2, rough=.3, size=(2.4, 2.4))
    gloss('vroof', g)
    plain = .5 + (noise(256, 256, 5, 4, 4) - .5) * .5
    mat('stone', '#696160', .42, tex=plain, height=noise(256, 256, 14, 5, 4), depth=2, size=1.2)
    mat('reveal', '#a08e80', .6, tex=plain, height=noise(256, 256, 14, 5, 4), depth=2, size=1.2)     # the lit stone round window and door
    mat('sill', '#8a7f78', .4, tex=plain, height=noise(256, 256, 14, 5, 4), depth=2, size=1.2)
    mat('kerb', '#2f2c2d', .2, tex=plain, height=noise(256, 256, 14, 5, 4), depth=2.5, size=1.2)
    mat('moss', '#4a493f', .7, tex=plain, height=noise(256, 256, 22, 16, 3), depth=3, size=.7)
    t, h, g = pavers()
    mat('path', tex=t, height=h, depth=2.4, rough=.25, size=(3, 3))
    gloss('path', g)
    t, h, g = setts()
    mat('lane', tex=t, height=h, depth=1.35, rough=.2, size=(3.2, 3.2))
    gloss('lane', g)
    for n in ('lane', 'path'):
        MATS[n].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 2.3
    mat('soil', '#1d1a17', .85, tex=plain, height=noise(256, 256, 30, 6, 3), depth=3, size=.8)
    # iron, wood, glass
    mat('iron', '#0f1117', .34, metal=.2)
    mat('lace', tex=lace(), rough=.45, metal=.2, size=1)
    mat('bracket', tex=bracket(), rough=.45, metal=.2, size=1)
    mat('frame', '#0f0e10', .3)
    mat('door', '#262524', .32, tex=.5 + (noise(256, 256, 6, 8, 4, (.3, 5)) - .5) * .35, size=1)
    mat('glass', '#9a9184', .04, alpha=.07)
    mat('brass', '#a98a5c', .3, metal=.9)
    mat('lining', '#7d6b5c', .7, tex=np.tile(.5 - .22 * (np.abs(np.linspace(-1, 1, 64)) > .9), (64, 1)), size=.14)   # painted boards under the verandah roof: the lace stands dark before them
    # indoors
    mat('room', '#cc9a68', .9, tex=.5 + (noise(256, 256, 4, 7, 3) - .5) * .16, size=3)
    mat('curtain', tex=drape(), rough=.95, size=1, glow=.55)
    mat('timber', '#664c3c', .5, tex=.5 + (noise(256, 256, 5, 9, 4, (5, .4)) - .5) * .5, size=1)
    mat('paper', '#dcc4a4', .7)
    mat('shade', '#eda562', glow=1.5)
    mat('lit', tex=lit(), rough=.9, glow=1.0, size=1)
    # lamps
    mat('lantern', '#ffa85e', glow=4.4)                             # over 4: the bake lets the lamp inside shine through it
    mat('lamp', '#ffa468', glow=32)
    mat('lamplet', '#ffa260', glow=4.5)
    mat('porchlamp', '#ffa260', glow=1.8)                           # the first ones, under the verandahs: small in the wet lane
    mat('halo', tex=halo(), rough=1, glow=.6, size=1)
    # green things
    mat('leaf', tex=np.clip(leaves_picture() * np.array([.95, .93, .84]), 0, 1), rough=.5, size=1)
    mat('ivy', tex=ivy(), rough=1, size=1)                          # no sheen: along the wall the lamp turned flat sprays to pale paper
    haze('ivy', '#57525f', .012)
    mat('farleaf', tex=leaves_picture() * .55, rough=.6, size=1)
    haze('farleaf', '#4a4c60', .03)
    mat('blade', tex=blade(), rough=.6, size=1)
    mat('hedge', tex=mix('#141a13', '#3a4630', np.clip(noise(512, 512, 40, 17, 3) * 2.4 - .8, 0, 1)), rough=.8, size=.9)
    mat('sheer', tex=sheer(), rough=.95, size=1, glow=.35)
    mat('bark', '#4d4743', .7, tex=.5 + (noise(256, 256, 8, 11, 4, (.5, 3)) - .5) * .9, height=noise(256, 256, 10, 12, 4, (.4, 3)), depth=4, size=.6)
    mat('clay', '#6d4a3a', .6, tex=plain, size=.5)
    # bicycles
    mat('chrome', '#66666f', .16, metal=.6)
    mat('rubber', '#1b1a1f', .5)
    mat('saddle', '#17151a', .3)
    for n, much in (('leaf', .012), ('blade', .02), ('iron', .012), ('door', .04), ('brick', .01), ('lane', .008), ('path', .008), ('rubber', .01), ('soil', .02), ('frame', .004), ('moss', .02), ('kerb', .015), ('vroof', .015), ('slate', .015), ('upwall', .015)):
        haze(n, '#57525f' if n != 'lane' else '#4f4f66', much)
    haze('reveal', '#a88260', .17)
    haze('sill', '#7a6a60', .04)
    haze('chrome', '#8d8c9e', .022)
    haze('saddle', '#6a6874', .03)
    mat('shine', '#e2e2ee', .12, metal=.6)                             # where wet metal catches a lamp: thin lines on the bicycles
    haze('shine', '#c4c2d4', .3)
    mat('spoke', '#7c7c88', .25, metal=.4)
    haze('spoke', '#8a8898', .035)
    mat('edge', '#8f8ea3', .2)                                       # where a wet edge gathers the light of the sky
    haze('edge', '#b0afcc', .13)
    # weather
    mat('sky', tex=clouds(), rough=1, glow=1.0, size=1)
    mat('mist', tex=mist(), rough=1, glow=.55, size=1)
    mat('streaks', tex=streaks(), rough=1, glow=.5, size=1)
    from night import rain
    mat('drops', tex=rain(), rough=.3, glow=.05, size=1)
    mat('splash', '#d8d2dc', .3, glow=1.3)


def render():
    """Rendered walls lined out as blocks .75 x .3 m: hairline joints, runs of damp, blotches."""
    w, h = 1024, 1024
    X, Y = np.meshgrid(np.arange(w) * 4.5 / w, np.arange(h) * 2.4 / h)
    row = (Y / .3).astype(int)
    fx, fy = ((X + (row % 2) * .375) / .75) % 1, (Y / .3) % 1
    ex, ey = np.minimum(fx, 1 - fx) * .75, np.minimum(fy, 1 - fy) * .3
    wob = noise(w, h, 24, 3, 3)
    joint = np.clip(np.minimum(ex, ey) / (.003 + .006 * wob), 0, 1)
    r = np.random.default_rng(4)
    ix = ((X + (row % 2) * .375) / .75).astype(int) % 6
    tone = r.uniform(.96, 1.04, (8, 6))[row % 8, ix]
    c = mix('#746b69', '#867b77', np.clip(noise(w, h, 5, 1, 5) * 1.5 - .25, 0, 1))
    runs = np.clip(noise(w, h, 26, 2, 3, (.6, 9)) * 2.4 - 1.25, 0, 1) * np.clip(noise(w, h, 4, 13, 2) * 2 - .5, 0, 1)
    pits = np.clip(noise(w, h, 70, 14, 2) * 4 - 2.7, 0, 1)
    c = c * (tone * (.45 + .55 * joint) * (1 - .3 * runs) * (1 - .2 * pits))[..., None]
    c = c * (1 - .12 * runs[..., None] * np.array([0, .2, .5]))
    return np.clip(c, 0, 1), joint * .7 + .3 * noise(w, h, 40, 15, 3)


def bricks():
    """Old red bricks, .28 x .1 m with their joints, worn and wet."""
    w, h = 1024, 1024
    X, Y = np.meshgrid(np.arange(w) * 8 / w, np.arange(h) * 16 / h)
    wx, wy = (noise(w, h, 34, 21, 3) - .5) * .06, (noise(w, h, 34, 22, 3) - .5) * .24
    j = np.floor(Y + wy).astype(int)
    q = X + wx + (j % 2) * .5
    i = np.floor(q).astype(int)
    ex, ey = np.minimum(q % 1, 1 - q % 1) * .28, np.minimum((Y + wy) % 1, 1 - (Y + wy) % 1) * .1
    e = np.minimum(ex, ey)
    chip = np.clip(noise(w, h, 90, 28, 2) * 5 - 2.9, 0, 1)
    line = np.clip((e - .0018 - .006 * chip) / .0035, 0, 1)
    arris = np.exp(-((e - .0075) / .0022) ** 2) * ((Y + wy) % 1 < .3) * np.clip(noise(w, h, 40, 29, 3) * 4 - 1.7, 0, 1)     # the upper edge of a brick holds a thin wet light
    r = np.random.default_rng(5)
    a, b = r.uniform(0, 1, (16, 8))[j % 16, i % 8], r.uniform(.84, 1.14, (16, 8))[j % 16, i % 8]
    c = mix('#483229', '#583e34', a) * b[..., None]
    c = c * (.72 + .5 * noise(w, h, 30, 23, 4))[..., None]
    c = c * (1 - .45 * np.clip(noise(w, h, 5, 24, 4) * 3 - 1.6, 0, 1))[..., None]
    c = c + arris[..., None] * np.array(linear_free('#8a7c78')) * .5
    m = mix('#38312f', '#585049', noise(w, h, 16, 25, 3))
    c = c * line[..., None] + m * (1 - line[..., None])
    rough = .62 - .3 * np.clip(noise(w, h, 9, 26, 4) * 2.5 - .9, 0, 1) * line
    return np.clip(c, 0, 1), line * .7 + .3 * noise(w, h, 44, 27, 3) * line, rough


def slates():
    """Roof slates .3 x .2 m, each its own tone, wet: some mirror the sky more than others."""
    w, h = 1024, 1024
    X, Y = np.meshgrid(np.arange(w) * 8 / w, np.arange(h)[::-1] * 12 / h)
    Y = Y + (noise(w, h, 10, 31, 3) - .5) * .22
    j = np.floor(Y).astype(int)
    q = X + (j % 2) * .5 + (noise(w, h, 9, 36, 2) - .5) * .1
    i = np.floor(q).astype(int)
    fy = Y % 1
    ex = np.minimum(q % 1, 1 - q % 1) * .3
    line = np.clip(ex / .006, 0, 1) * np.clip(fy / .07, 0, 1)
    r = np.random.default_rng(6)
    tone = r.uniform(.72, 1.25, (12, 8))[j % 12, i % 8]
    c = mix('#262833', '#474b60', noise(w, h, 12, 32, 4)) * (tone * (.3 + .7 * line))[..., None]
    lip = np.exp(-((fy - .1) / .035) ** 2) * np.clip(noise(w, h, 26, 33, 3) * 6 - 3.3, 0, 1) * (j % 12 > 0)    # water on the lower edge
    c = c + lip[..., None] * np.array(linear_free('#b4b8dc')) * 1.5
    rough = np.clip(r.uniform(.2, .5, (12, 8))[j % 12, i % 8] + (noise(w, h, 30, 34, 3) - .5) * .3, .12, .7)
    return np.clip(c, 0, 1), (1 - fy) * .75 * line + .2 * noise(w, h, 40, 35, 3), rough


def sheets():
    """The verandah roof: broad dark sheets with water running down them."""
    w, h = 1024, 1024
    run = noise(w, h, 22, 41, 4, (.5, 7))
    big = noise(w, h, 5, 42, 4, (.7, 2))
    c = mix('#22252f', '#41465a', np.clip(big * 2.6 - .8, 0, 1))
    wet = np.clip(run * 7 - 4.3, 0, 1) * np.clip(big * 3 - 1, 0, 1)
    c = c + wet[..., None] * np.array(linear_free('#aab0dc')) * .9
    lap = (np.arange(h) * 4 / h % 1)[:, None]
    c = c * (.55 + .45 * np.clip(lap / .03, 0, 1))[..., None]
    return np.clip(c, 0, 1), run * .5 + lap * .5, np.clip(.42 - wet * .28 + (noise(w, h, 24, 43, 3) - .5) * .2, .1, .7)


def pavers():
    """The footpath: worn brick pavers of uneven size in wavy courses along the kerb, with puddles."""
    w = 1024
    X, Y = np.meshgrid(np.arange(w) * 3 / w, np.arange(w) * 3 / w)
    X, Y = X + (noise(w, w, 7, 51, 3) - .5) * .028, Y + (noise(w, w, 7, 52, 3) - .5) * .028
    j = np.floor(X / .25).astype(int)
    r = np.random.default_rng(8)
    q = Y / .5 + r.uniform(0, 1, 12)[j % 12]
    i = np.floor(q).astype(int)
    half = r.random((12, 6))[j % 12, i % 6] < .45                      # some are two halves
    f = q % 1
    ex, ey = np.minimum(X / .25 % 1, 1 - X / .25 % 1) * .25, np.minimum(f, 1 - f) * .5
    ey = np.where(half, np.minimum(ey, np.abs(f - .5) * .5), ey)
    k = i % 6 * 2 + (half & (f > .5))
    line = np.clip((np.minimum(ex, ey) - .002) / .009, 0, 1)
    tone = r.uniform(.62, 1.3, (12, 12))[j % 12, k]
    c = mix('#2a2524', '#3e3632', r.random((12, 12))[j % 12, k]) * (tone * (.7 + .6 * noise(w, w, 24, 53, 4)))[..., None]
    c = c * (.3 + .7 * line)[..., None]
    d = np.minimum(ex, ey)
    c = c + (np.exp(-((d - .014) / .004) ** 2) * np.clip(noise(w, w, 40, 57, 3) * 5 - 2.6, 0, 1))[..., None] * np.array(linear_free('#7d7370')) * .55
    pool = np.clip(noise(w, w, 6, 54, 4) * 4 - 1.9, 0, 1)
    rough = np.clip(.23 - .19 * pool - .08 * (1 - line) + (noise(w, w, 40, 55, 3) - .5) * .12, .05, .6)
    dome = np.clip(np.minimum(ex, ey) / .05, 0, 1) ** .5
    tilt = r.uniform(0, .35, (12, 12))[j % 12, k]
    ht = (line * .4 + dome * .35 + tilt + .3 * noise(w, w, 18, 56, 4)) * (1 - .75 * pool)
    return np.clip(c, 0, 1), ht, rough


def setts():
    """The lane: long worn setts in courses across it, water standing in the joints and in the hollows."""
    w, n, m = 1024, 11, 22
    r = np.random.default_rng(9)
    X, Y = np.meshgrid(np.arange(w) / w, np.arange(w) / w)
    X, Y = X + (noise(w, w, 8, 61, 3) - .5) * .034, Y + (noise(w, w, 6, 62, 4) - .5) * .052
    j = np.floor(Y * m).astype(int)
    q = X * n + r.uniform(0, 1, m)[j % m]
    edge = r.uniform(-.22, .22, (m, n))                                 # uneven lengths
    i = np.floor(q).astype(int)
    f = q % 1
    cut = edge[j % m, i % n]
    nxt = edge[j % m, (i + 1) % n]
    left, right = f - np.maximum(cut, 0), 1 + np.minimum(nxt, 0) - f
    i = np.where(left < 0, i - 1, np.where(right < 0, i + 1, i))
    ex = np.minimum(np.abs(left), np.abs(right)) * 3.2 / n
    g = Y * m % 1
    ey = np.minimum(g, 1 - g) * 3.2 / m
    e = np.minimum(ex, ey)
    line = np.clip((e - .003) / .010, 0, 1)
    tone, hue = r.uniform(.66, 1.28, (m, n))[j % m, i % n], r.random((m, n))[j % m, i % n]
    c = mix('#212127', '#35333a', noise(w, w, 20, 63, 4))
    c = np.where((hue > .84)[..., None], mix('#2e2825', '#3f3731', noise(w, w, 20, 64, 4)), c)
    c = c * (tone * (.38 + .62 * line) * (.75 + .5 * noise(w, w, 46, 65, 3)))[..., None]
    far = np.exp(-(((1 - g) * 3.2 / m - .017) / .0042) ** 2) + .5 * np.exp(-((np.abs(right) * 3.2 / n - .017) / .004) ** 2)
    rim = far * np.clip(e / .008 - .6, 0, 1) * np.clip(noise(w, w, 60, 69, 3) * 4.5 - 1.7, 0, 1)
    c = c + rim[..., None] * np.array(linear_free('#8f8894')) * .75
    pool = np.clip(noise(w, w, 5, 66, 4) * 4.5 - 2.2, 0, 1)
    dome = np.clip(e / .045, 0, 1) ** .55
    tilt = r.uniform(0, .5, (m, n))[j % m, i % n]
    ht = (line * .4 + dome * .5 + tilt * .7 + .12 * noise(w, w, 60, 67, 3)) * (1 - .8 * pool)
    rough = np.clip(.12 + r.uniform(-.06, .08, (m, n))[j % m, i % n] - .1 * pool + (noise(w, w, 60, 68, 2) - .5) * .10, .04, .5)
    return np.clip(c, 0, 1), ht, rough


# -- cast iron lace: drawn once, sharp, as a see-through picture

def _curl(d, cx, cy, r, turns, start, sense, width, s, tail=None):
    """A scroll: a spiral that ends in a bud; tail: a point it grows out of."""
    pts, n = [], int(26 * turns) + 4
    for k in range(n + 1):
        t = k / n
        a = start + sense * turns * math.tau * t
        q = r * (1 - t) ** .8 + r * .16
        pts.append((cx + math.cos(a) * q, cy + math.sin(a) * q))
    if tail:
        a0 = pts[0]
        pts = [tail, ((tail[0] + a0[0]) / 2 + (a0[1] - tail[1]) * .18, (tail[1] + a0[1]) / 2 - (a0[0] - tail[0]) * .18)] + pts
    for (a, b), (e, f) in zip(pts, pts[1:]):
        d.line([a * s, b * s, e * s, f * s], fill=255, width=round(width * s))
        z = width * s / 2
        d.ellipse([e * s - z, f * s - z, e * s + z, f * s + z], fill=255)
    a, b = pts[-1]
    z = width * 1.0 * s
    d.ellipse([a * s - z, b * s - z, a * s + z, b * s + z], fill=255)


def _petal(d, x, y, ang, ln, wd, s):
    c, q = math.cos(ang), math.sin(ang)
    P = []
    for t, o in ((0, 0), (.3, 1), (.62, .85), (1, 0), (.62, -.85), (.3, -1)):
        P.append(((x + c * ln * t - q * wd / 2 * o) * s, (y + q * ln * t + c * wd / 2 * o) * s))
    d.polygon(P, fill=255)


def _iron(a):
    h, w = a.shape
    out = np.empty((h, w, 4), np.float32)
    out[..., :3] = mix('#0b0b0f', '#201f26', noise(w, h, 30, 71, 3))
    soft = (np.roll(a, 2, 0) + np.roll(a, 2, 1)) / 2                     # the upper left edges catch light
    out[..., :3] += (np.clip(a - soft, 0, 1) * .30)[..., None]
    out[..., 3] = np.clip((a - .5) * 3 + .5, 0, 1)
    return out


def lace():
    """One length of frieze, .5 m long and .22 m high: a fine tangle of scrolls in two rows,
    leaning both ways round flowers, between two rails."""
    from PIL import Image, ImageDraw
    W0, H0, s = 1024, 450, 2
    im = Image.new('L', (W0 * s, H0 * s))
    d = ImageDraw.Draw(im)
    for cx in (-512, 0, 512, 1024, 1536):
        for sx in (-1, 1):
            f = lambda x: cx + sx * x
            st = lambda a: a if sx > 0 else math.pi - a
            _curl(d, f(132), 160, 78, 1.5, st(math.pi * .9), sx, 18, s, (f(18), 262))
            _curl(d, f(120), 330, 72, 1.4, st(math.pi * 1.0), -sx, 18, s, (f(16), 236))
            _curl(d, f(232), 246, 52, 1.2, st(0), sx, 17, s, (f(190), 390))
            _petal(d, f(200), 92, st(math.radians(20)), 66, 32, s)
            _petal(d, f(196), 408, st(math.radians(-24)), 66, 32, s)
            _petal(d, f(60), 90, st(math.radians(50)), 54, 26, s)
            _petal(d, f(60), 404, st(math.radians(-60)), 54, 26, s)
        for k in range(8):
            _petal(d, cx, 246, k * math.pi / 4, 50, 28, s)
        d.ellipse([(cx - 17) * s, 229 * s, (cx + 17) * s, 263 * s], fill=255)
        d.line([cx * s, 60 * s, cx * s, 205 * s], fill=255, width=16 * s)
        d.line([cx * s, 290 * s, cx * s, 440 * s], fill=255, width=16 * s)
        d.ellipse([(cx + 236) * s, 66 * s, (cx + 276) * s, 106 * s], fill=255)
        d.ellipse([(cx + 236) * s, 386 * s, (cx + 276) * s, 426 * s], fill=255)
    im = im.resize((W0 // 2, H0 // 2 - 14), Image.LANCZOS)
    a = np.asarray(im, np.float32) / 255
    out = np.zeros((H0, W0), np.float32)
    h, w = a.shape
    out[18:18 + h] = np.tile(a, (1, 2))
    low = np.roll(np.tile(a[::-1], (1, 2)), w // 4, 1)
    out[18 + h - 4:18 + 2 * h - 4] = np.maximum(out[18 + h - 4:18 + 2 * h - 4], low)
    for y, k in ((10, 20), (H0 - 12, 24), (18 + h - 2, 7)):
        out[y - k // 2:y + k // 2 + 1] = 1
    return _iron(out)


def bracket():
    """A corner bracket .62 m wide, .52 m high, its post on the left: scrolls that thin out along a hollow curve, with
    little leaves on its free edge."""
    from PIL import Image, ImageDraw
    W0, H0, s = 1024, 860, 2
    L, D, p = 985., 830., 2.15
    im, cutm = Image.new('L', (W0 * s, H0 * s)), Image.new('L', (W0 * s, H0 * s))
    d, c = ImageDraw.Draw(im), ImageDraw.Draw(cutm)
    arc = []                                                          # from the foot on the post up to the top edge
    for k in range(61):
        a = k / 60 * math.pi / 2
        arc.append((L - (L - 26) * math.cos(a) ** (2 / p), D - (D - 34) * math.sin(a) ** (2 / p)))
    c.polygon([(x * s, y * s) for x, y in [(0, 0)] + [(0, D)] + arc + [(L, 0)]], fill=255)
    r = random.Random(4)
    for cx, cy, q, st, sn, tail in ((150, 130, 92, 2.6, 1, (20, 300)), (350, 118, 78, 2.9, -1, (250, 30)), (112, 330, 78, 3.0, -1, (20, 200)), (530, 92, 60, 2.8, 1, (440, 30)), (82, 510, 56, 3.0, 1, (14, 400)),
                                    (690, 74, 44, 2.8, -1, (610, 24)), (62, 655, 40, 3.1, -1, (12, 580)), (270, 270, 74, .8, 1, (170, 220)), (820, 56, 30, 2.8, 1, (760, 20)), (420, 190, 40, .8, 1, (330, 200)), (190, 400, 42, .8, -1, (190, 330))):
        _curl(d, cx, cy, q, 1.45, st, sn, 21 if q > 50 else 17, s, tail)
        for k in range(3):
            a = r.uniform(0, 6.28)
            _petal(d, cx + math.cos(a) * q, cy + math.sin(a) * q, a + .5, q * .66, q * .44, s)
    d.line([20 * s, 20 * s, 300 * s, 300 * s], fill=255, width=14 * s)
    keep = np.minimum(np.asarray(im), np.asarray(cutm))
    im = Image.fromarray(keep)
    d = ImageDraw.Draw(im)
    d.line([(x * s, y * s) for x, y in arc], fill=255, width=22 * s, joint='curve')
    for k in range(3, 60, 3):
        (x0, y0), (x1, y1) = arc[k - 1], arc[k + 1] if k < 60 else arc[60]
        a = math.atan2(y1 - y0, x1 - x0) + math.pi / 2
        _petal(d, *arc[k], a + (.5 if k % 2 else -.5), 40, 24, s)
        d.ellipse([(arc[k][0] - 13) * s, (arc[k][1] - 13) * s, (arc[k][0] + 13) * s, (arc[k][1] + 13) * s], fill=255)
    d.rectangle([0, 0, 22 * s, D * s], fill=255)
    d.rectangle([0, 0, L * s, 20 * s], fill=255)
    return _iron(np.asarray(im.resize((W0, H0), Image.LANCZOS), np.float32) / 255)


# -- the rest of the pictures

def drape():
    """A curtain's width: folds, lit through."""
    n = noise(256, 512, 9, 81, 3, (.5, 8))
    f = .5 + .5 * np.sin((np.linspace(0, 1, 256)[None] + (n - .5) * .16) * math.tau * 6)
    return mix('#6a4a34', '#c49c74', np.clip(f * .8 + n * .3, 0, 1))


def sheer():
    """A thin inner curtain that lets the room through, thicker in its folds."""
    a = np.empty((256, 512, 4), np.float32)
    n = noise(512, 256, 9, 85, 3, (8, .5))
    f = .5 + .5 * np.sin((np.linspace(0, 1, 512)[None] + (n - .5) * .03) * math.tau * 13 + 2.5 * np.sin(np.linspace(0, 9, 512))[None])
    a[..., :3] = mix('#a87c58', '#e2bd94', f)
    a[..., 3] = .10 + .34 * f ** 2
    return a


def lit():
    """Lit windows of the neighbours, two by two: curtains, lamps, glazing bars."""
    from PIL import Image, ImageDraw, ImageFilter
    im = Image.new('RGB', (512, 512), '#a87040')
    d = ImageDraw.Draw(im)
    for k, (a, b) in enumerate((('#c08a58', '#8c5836'), ('#7a4e33', '#4f3324'), ('#b57d4c', '#7e5032'), ('#33323f', '#22222c'))):
        x, y = k % 2 * 256, k // 2 * 256
        d.rectangle([x, y, x + 256, y + 256], fill=a)
        for i in range(0, 256, 16):
            d.rectangle([x + i, y, x + i + 7, y + 256], fill=b if i < 80 or i > 170 else a)
        if k < 3:
            q, z, w = ((62, 150, 46), (168, 176, 38), (118, 96, 52))[k]
            d.ellipse([x + q, y + z, x + q + w, y + z + w * .7], fill=('#f3c892', '#b98a5e', '#ffd7a0')[k])
            d.rectangle([x + 90 - k * 30, y + 190 + k * 12, x + 200 - k * 24, y + 256], fill=b)
            d.rectangle([x + 150 - k * 50, y + 50, x + 190 - k * 40, y + 90 + k * 9], fill=b)
    im = im.filter(ImageFilter.GaussianBlur(4))
    d = ImageDraw.Draw(im)
    for k in range(4):
        x, y = k % 2 * 256, k // 2 * 256
        d.rectangle([x, y, x + 255, y + 255], outline='#17151a', width=12)
        d.line([x + 128, y, x + 128, y + 256], fill='#17151a', width=8)
        d.line([x, y + 128, x + 256, y + 128], fill='#17151a', width=10)
    return np.asarray(im, np.float32) / 255


def halo():
    n = 128
    x = np.linspace(-1, 1, n)
    q = np.clip(1 - np.hypot(*np.meshgrid(x, x)), 0, 1)
    a = np.empty((n, n, 4), np.float32)
    t = np.arctan2(*np.meshgrid(x, x))
    star = sum(np.exp(-(np.abs(np.sin((t - o) / 2 * k)) / .10) ** 1.2) * b for k, o, b in ((4, .35, 1), (4, 1.02, .5)))      # thin rays, as a lamp makes on wet eyes
    a[..., :3] = linear_free('#f0a35c')
    a[..., 3] = np.clip(q ** 2.4 * .22 + q ** 8 * .7 + star * q ** 2.2 * .3, 0, 1)
    return a


def leaves_picture():
    """Sixteen leaves, blue green to olive, with their ribs. A leaf's stalk is at its cell's foot."""
    n, c = 512, 128
    X, Y = np.meshgrid(np.linspace(-1, 1, c), np.linspace(1, 0, c))
    tones = ['#2c3829', '#37432b', '#2a362d', '#444e2f', '#323e2d', '#27322b', '#4d522f', '#35402e', '#2e3a2b', '#3c4830', '#555636', '#29342d', '#313c2d', '#424b2d', '#5a5838', '#2b372d']
    out = np.zeros((n, n, 3), np.float32)
    for k, t in enumerate(tones):
        q = np.array(linear_free(t), np.float32) * (.75 + .5 * noise(c, c, 5, 90 + k, 3))[..., None]
        rib = np.exp(-(X / .05) ** 2) + .55 * np.exp(-(((Y * 7 - np.abs(X) * 2.4) % 1 - .5) / .09) ** 2)
        q = q * (1 + .55 * np.clip(rib, 0, 1))[..., None] * (1.12 - .3 * np.abs(X))[..., None]
        a, b = divmod(k, 4)
        out[a * c:(a + 1) * c, b * c:(b + 1) * c] = q
    return np.clip(out * 1.62, 0, 1)


def ivy():
    """Four sprays of ivy on a see-through picture: small lobed leaves that overlap, darker underneath, with pale veins."""
    from PIL import Image, ImageDraw
    n, S, r = 1024, 2, random.Random(27)
    k = n // 2 * S
    out = np.zeros((n, n, 4), np.float32)
    lobe = [(0, .0), (.16, .30), (.30, .52), (.36, .24), (.62, .40), (.66, .16), (1.0, 0)]
    for q in range(4):
        im = Image.new('RGBA', (k, k), (24, 30, 22, 0))
        d = ImageDraw.Draw(im)
        for i in range(74):
            t = i / 74                                     # from the deep ones to those on top
            g, a = .43 * math.sqrt(r.random()), r.uniform(0, math.tau)
            x, y, th = k * (.5 + g * math.cos(a)), k * (.5 + g * math.sin(a)), math.pi / 2 + r.uniform(-.9, .9)
            L = k * r.uniform(.10, .165)
            x, y = x - math.cos(th) * L / 2, y - math.sin(th) * L / 2
            f = lambda u, v: (x + math.cos(th) * L * u - math.sin(th) * L * v, y + math.sin(th) * L * u + math.cos(th) * L * v)
            P = [f(u, v) for u, v in lobe] + [f(u, -v) for u, v in lobe[-2::-1]]
            if min(min(p) for p in P) < 4 or max(max(p) for p in P) > k - 4:
                continue
            c = np.array(linear_free(r.choice(['#36452e', '#2f3d2c', '#435031', '#2a372b', '#4c5434']))) * (.42 + .75 * t) * r.uniform(.85, 1.15) * 255
            d.polygon([(u + 7, v + 9) for u, v in P], fill=(9, 11, 9, 255))      # its shadow on the leaves below
            d.polygon(P, fill=(*[int(v) for v in c], 255))
            d.polygon([f(u, v) for u, v in lobe], fill=(*[int(v * 1.22) for v in c], 255))
            for u, v in ((1.0, 0), (.62, .40), (.62, -.40), (.30, .5), (.30, -.5)):
                d.line([f(.06, 0), f(u * .94, v * .94)], fill=(*[min(255, int(v_ * 1.7 + 8)) for v_ in c], 255), width=2)
        i, j = divmod(q, 2)
        out[i * n // 2:(i + 1) * n // 2, j * n // 2:(j + 1) * n // 2] = np.asarray(im.resize((n // 2, n // 2), 3), np.float32) / 255
    return out


def blade():
    """Grass and strappy leaves: four tones side by side, paler towards the edge and the tip."""
    n = 128
    X, Y = np.meshgrid(np.linspace(0, 4, n, endpoint=False), np.linspace(1, 0, n))
    out = np.zeros((n, n, 3), np.float32)
    for k, t in enumerate(('#38432c', '#46502f', '#2f3a2a', '#5e5f39')):
        out[X.astype(int) == k] = linear_free(t)
    return 1.5 * out * (.55 + .7 * Y + .35 * np.abs(X % 1 - .5))[..., None]


def clouds():
    """The rainy night all round: x is the compass, y the height (the horizon is at the middle)."""
    w, h = 2048, 1024
    n = noise(w, h, 9, 21, 7, (1.5, .5)) * .6 + noise(w, h, 4, 22, 5, (1.2, .5)) * .4
    dark = np.clip((noise(w, h, 7, 23, 6, (1.6, .5)) - .46) * 5, 0, 1)   # torn banks before a paler sky
    t = np.clip((n - .42) * 5.2, 0, 1) * (1 - .75 * dark)
    up = np.clip(np.linspace(1, -1, h), 0, 1)[:, None]
    low = mix('#30313d', '#55566a', t)
    high = mix('#14151b', '#3d3f4e', t)
    k = np.clip(up / .42, 0, 1)[..., None] ** .8
    return np.clip((low * (1 - k) + high * k), 0, 1)


def mist():
    n = 128
    X, Y = np.meshgrid(np.linspace(0, 1, n), np.linspace(1, 0, n))
    a = np.empty((n, n, 4), np.float32)
    a[..., :3] = linear_free('#3d3b48')
    a[..., 3] = np.clip((1.02 - Y) * 2.2, 0, 1) ** 1.2 * .18 * (.8 + .4 * noise(n, n, 3, 5, 3))
    return a


def streaks():
    """Falling rain: fine slanting streaks of all lengths."""
    from PIL import Image, ImageDraw, ImageFilter
    n, r = 1024, random.Random(12)
    im = Image.new('L', (n * 2, n * 2))
    d = ImageDraw.Draw(im)
    for _ in range(360):
        x, y, ln, v = r.uniform(0, 2 * n), r.uniform(-100, 2 * n), r.uniform(60, 420) * r.uniform(.4, 1), r.randint(60, 255)
        for k in range(12):                                             # brighter towards the drop
            a, b = k / 12, (k + 1) / 12
            d.line([x - a * ln * .075, y + a * ln, x - b * ln * .075, y + b * ln], fill=int(v * (.25 + .75 * b)), width=1)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.5)).resize((n, n), Image.LANCZOS), np.float32) / 255
    out = np.empty((n, n, 4), np.float32)
    out[..., :3] = linear_free('#a5a8c4')
    e = np.minimum(np.arange(n), np.arange(n)[::-1]) / n
    out[..., 3] = np.clip(a * .42, 0, .3) * np.clip(e * 12, 0, 1)[None] * np.clip(e * 12, 0, 1)[:, None]
    return out


# -- green things ----------------------------------------------------------------------------------------------------------

class Foliage:
    """Thousands of leaves in one mesh, made with numpy."""

    def __init__(self):
        self.v, self.uv = [], []

    def leaves(self, P, D, N, ln, wide, seed=0, fold=.25, cells=range(16)):
        """Leaves at points P that point along D and face N."""
        n, r = len(P), np.random.default_rng(seed)
        P, D, N = (np.asarray(q, np.float32) for q in (P, D, N))
        q = P - np.array(VIEW.at)                                      # nothing hangs before the great street lamp
        far = q @ np.array(VIEW.ahead)
        x, y = W / 2 + VIEW.f * (q @ np.array(VIEW.right)) / far, H / 2 - VIEW.f * (q @ np.array(VIEW.up)) / far
        k = (far < 0) | (far > 19) | (np.hypot((x - 1165) / 42, (y - 262) / 40) > 1)
        P, D, N, n = P[k], D[k], N[k], int(k.sum())
        ln = np.broadcast_to(np.asarray(ln, np.float32), k.shape)[k]
        D = D / np.linalg.norm(D, axis=1, keepdims=True)
        S = np.cross(D, N)
        S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-6
        N = np.cross(S, D)
        ln = np.asarray(ln) * np.ones(n)
        w = (np.asarray(wide) * ln)[:, None]
        ln = ln[:, None]
        cell = r.choice(list(cells), n)
        out, uv = [], []
        for a, b, c in ((0, 0, 0), (.32, .5, fold), (.72, .36, fold * .5), (1, 0, -fold * .9), (.72, -.36, fold * .5), (.32, -.5, fold)):
            out.append(P + D * ln * a + S * w * b + N * w * c)
            uv.append(np.stack([(cell % 4 + .5 + b * .9) / 4, 1 - (cell // 4 + 1 - (.04 + a * .92)) / 4], 1))
        self.v.append(np.stack(out, 1).reshape(-1, 3))
        self.uv.append(np.stack(uv, 1).reshape(-1, 2))
        return self

    def bush(self, at, size, n, ln, wide=.55, seed=0, shell=.55, floor=.2, cells=range(16), droop=.25, lumps=9):
        """A leafy mass: leaves on and just inside a lumpy round shape."""
        r = np.random.default_rng(seed)
        C = r.normal(size=(lumps, 3))
        C /= np.linalg.norm(C, axis=1, keepdims=True)
        C *= .55
        k = r.integers(0, lumps, n)
        d = r.normal(size=(n, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        q = C[k] + d * (shell + (1 - shell) * r.random((n, 1)) ** .5) * .52
        P = np.asarray(at) + q * np.asarray(size)
        P[:, 2] = np.where(P[:, 2] < floor, floor + r.random(n) * .3, P[:, 2])
        D = d + r.normal(size=(n, 3)) * .55 - np.array([0, 0, droop])
        N = d * .5 + np.array([0, 0, .9]) + r.normal(size=(n, 3)) * .45
        return self.leaves(P, D, N, ln * r.uniform(.6, 1.25, n), wide, seed, cells=cells)

    def flush(self, name, m):
        V, U = np.concatenate(self.v), np.concatenate(self.uv)
        n = len(V) // 6
        base = np.arange(n)[:, None] * 6
        L = np.concatenate([base + [0, 1, 2, 3], base + [0, 3, 4, 5]], 1).reshape(-1)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        me.loops.add(len(L))
        me.loops.foreach_set('vertex_index', L.astype(np.int32))
        me.polygons.add(2 * n)
        me.polygons.foreach_set('loop_start', np.arange(2 * n, dtype=np.int32) * 4)
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', U[L].astype(np.float32).ravel())
        me.update(calc_edges=True)
        me.materials.append(MATS[m])
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def blades(H, at, n, ln, wide, seed, spread=1.0, lean=.5, steps=6):
    """A tuft of strappy leaves that arch over."""
    r, at = random.Random(seed), Vector(at)
    for _ in range(n):
        a, k = r.uniform(0, math.tau), r.randrange(4)
        q, up = ln * r.uniform(.55, 1.1), r.uniform(lean, 1.35)
        out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        p, V, T = at + out * r.uniform(0, .07) * spread + side * r.uniform(-.04, .04), [], []
        fall = r.uniform(1.2, 2.3) * spread
        for i in range(steps + 1):
            t = i / steps
            e = up - fall * t * t
            w = wide * (.55 + .9 * t) * (1 - t ** 2.2) / 2 + .0008
            V += [p - side * w, p + side * w]
            T += [((k + .08) / 4, t), ((k + .92) / 4, t)]
            p = p + (out * math.cos(e) + Vector((0, 0, math.sin(e)))) * q / steps
        H.add('blade', V, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(steps)], T, smooth=True)


def twigs(H, at, n, ln, seed, r0=.008):
    r = random.Random(seed)
    for _ in range(n):
        p, a = Vector(at), r.uniform(0, math.tau)
        d = Vector((math.cos(a) * .5, math.sin(a) * .5, 1)).normalized()
        P = [p.copy()]
        for _ in range(4):
            d = (d + Vector((r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(-.1, .2)))).normalized()
            p = p + d * ln / 4
            P.append(p.copy())
        H.pipe('bark', P, [r0 * (1 - .17 * i) for i in range(5)], 4)


# -- parts of houses -------------------------------------------------------------------------------------------------------

def facade(H, W, m, u0, u1, z0, z1, holes=(), deep=.23, w=0, reveal=None):
    """A wall face with openings (u0, u1, z0, z1) and their reveals."""
    U = sorted({u0, u1, *(h[0] for h in holes), *(h[1] for h in holes)})
    Z = sorted({z0, z1, *(h[2] for h in holes), *(h[3] for h in holes)})
    for a, b in zip(U, U[1:]):
        for c, d in zip(Z, Z[1:]):
            if not any(h[0] <= a and b <= h[1] and h[2] <= c and d <= h[3] for h in holes):
                L = [(a, w, c), (b, w, c), (b, w, d), (a, w, d)]
                H.add(m, [W(*p) for p in L], [(0, 1, 2, 3)], flip=W.side < 0, local=L)
    for a, b, c, d in holes:
        for q in (((a, w, c), (a, w + deep, c), (a, w + deep, d), (a, w, d)), ((b, w + deep, c), (b, w, c), (b, w, d), (b, w + deep, d)),
                  ((a, w, d), (a, w + deep, d), (b, w + deep, d), (b, w, d)), ((a, w + deep, c), (a, w, c), (b, w, c), (b, w + deep, c))):
            H.add(reveal or m, [W(*p) for p in q], [(0, 1, 2, 3)], flip=W.side < 0, local=q)


def sash(H, W, u0, u1, z0, z1, w=.13, glass='glass'):
    """A pair of sliding sashes of two panes each in their box, black paint."""
    f, zm = .055, z0 + (z1 - z0) * .475
    for a, b in (((u0, w, z0), (u0 + f, w + .1, z1)), ((u1 - f, w, z0), (u1, w + .1, z1)), ((u0, w, z1 - f), (u1, w + .1, z1)), ((u0, w - .02, z0), (u1, w + .1, z0 + .045))):
        H.box('frame', a, b, W)
    for lo, hi, o in ((zm - .02, z1 - f, .015), (z0 + .045, zm + .02, .05)):
        a, b, k = u0 + f, u1 - f, .038
        for p, q in (((a, w + o, lo), (a + k, w + o + .03, hi)), ((b - k, w + o, lo), (b, w + o + .03, hi)), ((a, w + o, lo), (b, w + o + .03, lo + .042)), ((a, w + o, hi - .036), (b, w + o + .03, hi)),
                     (((a + b) / 2 - .011, w + o + .003, lo), ((a + b) / 2 + .011, w + o + .027, hi))):
            H.box('frame', p, q, W)
        H.quad(glass, [W(*p) for p in ((a, w + o + .015, lo), (b, w + o + .015, lo), (b, w + o + .015, hi), (a, w + o + .015, hi))])


def cheap_window(H, W, u0, u1, z0, z1, cell, w=.12, sill=True):
    """A neighbour's window: a drawn picture behind a frame."""
    c, r = cell % 2, cell // 2
    e = .012
    uv = [(c / 2 + e, 1 - (r + 1) / 2 + e), ((c + 1) / 2 - e, 1 - (r + 1) / 2 + e), ((c + 1) / 2 - e, 1 - r / 2 - e), (c / 2 + e, 1 - r / 2 - e)]
    H.quad('lit', [W(*p) for p in ((u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1))], uv)
    H.box('frame', (u0, w - .05, (z0 + z1) / 2 - .02), (u1, w - .005, (z0 + z1) / 2 + .02), W)
    if sill:
        H.box('stone', (u0 - .1, -.07, z0 - .08), (u1 + .1, w, z0), W)


def roof(H, W, u0, u1, z0, zr, wr, m='slate', deep=None, trim='stone'):
    """A gable roof from the front gutter (w = -.1) up to its ridge at w = wr and down behind."""
    back = 2 * wr
    s = math.hypot(wr + .1, zr - z0)
    n = max(1, round((u1 - u0) / 4))
    for i in range(n):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        H.add(m, [W(a, -.1, z0), W(b, -.1, z0), W(b, wr, zr), W(a, wr, zr)], [(0, 1, 2, 3)], flip=W.side < 0, local=[(a, 0, 0), (b, 0, 0), (b, s, 0), (a, s, 0)])
        H.add(m, [W(a, back, z0), W(b, back, z0), W(b, wr, zr), W(a, wr, zr)], [(3, 2, 1, 0)], flip=W.side < 0, local=[(a, 0, 0), (b, 0, 0), (b, s, 0), (a, s, 0)])
    H.pipe('iron' if m == 'slate' else m, [W(u0, wr, zr + .01), W(u1, wr, zr + .01)], .055, 6)
    if m != 'ghostroof':
        H.pipe('edge', [W(u0, wr - .03, zr + .06), W(u1, wr - .03, zr + .06)], .01, 3)
        if m != 'slate':
            H.beam('edge', W(u0, -.105, z0 + .06), W(u1, -.105, z0 + .06), .014, .008)


def gable(H, W, u, wr, z0, zr, m, thick=.3, top=.16, cap='stone'):
    """The wall between two roofs: up the front slope, over the ridge and down behind, with a coping."""
    L = [(0, z0 + top), (wr, zr + top), (2 * wr, z0 + top)]
    for a, b in ((u, 1), (u + thick, 0)):
        P = [(a, 0, .1), (a, 0, L[0][1]), (a, wr, L[1][1]), (a, 2 * wr, L[2][1]), (a, 2 * wr, .1)]
        H.add(m, [W(*p) for p in P], [(0, 1, 2, 3, 4)[::1 if b else -1]], flip=W.side < 0, local=P)
    H.box(m, (u, -.02, .1), (u + thick, 0, z0 + top), W)
    for (a, b), (c, d) in zip(L, L[1:]):
        H.beam(cap, W(u + thick / 2, a, b + .05), W(u + thick / 2, c, d + .05), thick + .07, .07)
        if cap == 'stone':
            H.beam('edge', W(u - .025, a, b + .058), W(u - .025, c, d + .058), .045, .014)


def verandah(H, W, posts, front, hip=.78, top=4.40, gutter=3.46, fine=True, floor=DECK, m='vroof', base='stone', skew=0, tip=(0, 0)):
    """Posts, frieze and brackets of cast iron lace, a hipped roof of broad sheets. posts: their u; front: their w (< 0).
    skew: how far the last bay's return leans along the house."""
    a, b, o = posts[0], posts[-1], .13
    # the roof: front slope between the hips, and both ends
    F0, F1 = W(a - o, front - o, gutter), W(b + o, front - o, gutter)
    T0, T1 = W(a + hip, 0, top), W(b - hip + skew * .5, 0, top)
    B0, B1 = W(a - o - tip[0], 0, gutter + tip[1]), W(b + o + skew, 0, gutter)
    H.sheet(m, [F0, F1, T1, T0])
    H.sheet(m, [B0, F0, T0], (3, 0))
    H.sheet(m, [F1, B1, T1], (5, 0))
    for p, q in ((F0, T0), (F1, T1)):
        H.pipe('iron' if fine else m, [p + Vector((0, 0, .012)), q + Vector((0, 0, .012))], .028, 6)
    if fine:                                                         # rolled seams between the sheets
        n = round((b - a) / .62)
        for i in range(1, n):
            u = a + (b - a) * i / n
            t = min(1, max(0, (u - a + o) / (hip + o), 0), max(0, (b + o - u) / (hip + o)))
            p, q = W(u, front - o, gutter), W(u, front - o + (-front + o) * t, gutter + (top - gutter) * t)
            H.beam('iron', p + Vector((0, 0, .014)), q + Vector((0, 0, .014)), .026, .022)
            for k in range(3):                                       # the wet seam shines in pieces
                e, g = (k + R.uniform(.05, .4)) / 3, (k + R.uniform(.6, 1)) / 3
                H.beam('edge', p.lerp(q, e) + Vector((0, .012, .017)), p.lerp(q, g) + Vector((0, .012, .017)), .006, .006)
        for z in (.35, .7):
            k = z
            H.beam(m, W(a - o + (hip + o) * k, front - o + (-front + o) * k, gutter + (top - gutter) * k + .006), W(b + o - (hip + o) * k, front - o + (-front + o) * k, gutter + (top - gutter) * k + .006), .02, .008)
    # gutter, fascia
    line = [W(a - o - tip[0], .0, gutter + tip[1]), W(a - o, front - o, gutter), W(b + o, front - o, gutter), W(b + o + skew, .0, gutter)]
    inner = [W(a - tip[0], .0, gutter), W(a, front, gutter), W(b, front, gutter), W(b + skew, .0, gutter)]
    for i in range(3):
        H.beam('iron', line[i], line[i + 1], .10, .075, drop=-.03)
        H.beam('iron', inner[i], inner[i + 1], .07, .11, drop=.045)
        if fine:
            H.beam('iron', inner[i], inner[i + 1], .11, .02, drop=.13)
    if fine:
        for i in range(3):
            H.pipe('edge', [line[i] + Vector((0, 0, .032)), line[i + 1] + Vector((0, 0, .032))], .008, 5)
        for p, q in ((F0, T0), (F1, T1)):
            H.pipe('edge', [p + Vector((0, 0, .04)), q + Vector((0, 0, .04))], .008, 4)
        H.pipe('edge', [T0 + Vector((0, 0, .02)), T1 + Vector((0, 0, .02))], .007, 4)
    # a lining under the roof
    if fine:                                                         # boards that follow the slopes, so that the wall is seen up to the lace
        L0, L1, K0, K1 = W(a, front, gutter - .05), W(b, front, gutter - .05), W(a + hip, 0, top - .07), W(b - hip + skew * .5, 0, top - .07)
        H.quad('lining', [L0, L1, K1, K0])
        H.quad('lining', [W(a - tip[0], 0, gutter - .05), L0, K0])
        H.quad('lining', [L1, W(b + skew, 0, gutter - .05), K1])
    else:
        H.quad('iron', [W(a, front, gutter - .05), W(b, front, gutter - .05), W(b + skew, 0, gutter - .05), W(a, 0, gutter - .05)])
    # posts
    zt = gutter - .1
    for u in posts:
        p = W(u, front, 0)
        if fine:
            H.turned('iron', p, [(.075, floor), (.075, floor + .10), (.058, floor + .13), (.052, floor + .18), (.049, 1.55), (.060, 1.57), (.060, 1.60), (.047, 1.62), (.043, 2.68), (.062, 2.70), (.066, 2.725), (.055, 2.75), (.050, 2.78), (.050, zt)], 12)
        else:
            H.rod('iron', p + Vector((0, 0, floor)), p + Vector((0, 0, zt)), .05, 6)
    # lace: twice, a finger apart, so that it has some depth
    runs = [((posts[i], front), (posts[i + 1], front)) for i in range(len(posts) - 1)] + [((a, front), (a - tip[0], 0)), ((b, front), (b + skew, 0))]
    for k, off in enumerate((-.009, .009) if fine else (0,)):
        for (u0, w0), (u1, w1) in runs:
            p, q = W(u0, w0, 0), W(u1, w1, 0)
            d = (q - p).normalized()
            s = Vector((-d.y, d.x, 0)) * off
            p, q, ln = p + s + d * .045, q + s - d * .045, (q - p).length - .09
            n = max(1, round(ln / .5))
            Z = Vector((0, 0, 1))
            H.quad('lace', [p + Z * (zt - .24), q + Z * (zt - .24), q + Z * zt, p + Z * zt], [(0, 0), (n, 0), (n, 1), (0, 1)])
            bw, bh = min(.70, ln * .49), .60
            H.quad('bracket', [p + Z * (zt - .235 - bh), p + d * bw + Z * (zt - .235 - bh), p + d * bw + Z * (zt - .235), p + Z * (zt - .235)], [(0, 0), (1, 0), (1, 1), (0, 1)])
            H.quad('bracket', [q + Z * (zt - .235 - bh), q - d * bw + Z * (zt - .235 - bh), q - d * bw + Z * (zt - .235), q + Z * (zt - .235)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    # the floor
    H.box(base, (a - .12, front - .12, .1), (b + .12, 0, floor), W, skip=(0, 4))


def chimney(H, p, s, z0, z1, m='wall', ball=True):
    x, y = p
    H.box(m, (x - s / 2, y - s / 2, z0), (x + s / 2, y + s / 2, z1 - .2), skip=(0,))
    H.box('stone', (x - s / 2 - .05, y - s / 2 - .05, z1 - .24), (x + s / 2 + .05, y + s / 2 + .05, z1 - .18))
    H.box('stone', (x - s / 2 - .09, y - s / 2 - .09, z1 - .12), (x + s / 2 + .09, y + s / 2 + .09, z1 - .04))
    H.box(m, (x - s / 2 - .02, y - s / 2 - .02, z1 - .2), (x + s / 2 + .02, y + s / 2 + .02, z1 - .1))
    q = s / 2 + .09
    H.add('stone', [(x - q, y - q, z1 - .04), (x + q, y - q, z1 - .04), (x + q, y + q, z1 - .04), (x - q, y + q, z1 - .04), (x, y, z1 + .06)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    if ball:
        r = .17
        H.turned('stone', (x, y, z1), [(.17, 0), (.17, .06), (.09, .10), (.07, .15), (.10, .18), (.11, .20)] + [(r * math.sin(a), .20 + r + .0 - r * math.cos(a)) for a in (math.pi * k / 8 for k in range(2, 9))], 14)


# -- the house -----------------------------------------------------------------------------------------------------------------

WIN_A, WIN_B, DOOR = (3.75, 4.98, 1.40, 3.29), (9.07, 10.30, 1.40, 3.29), (6.50, 7.45, DECK, 3.30)
EAVE, RIDGE, RW = 4.80, 6.72, 2.42


def home():
    H, W = Heap(), HOME
    facade(H, W, 'wall', 2.72, 12.1, .1, 4.4, [WIN_A, WIN_B, DOOR], reveal='reveal')
    facade(H, W, 'upwall', 2.72, 12.1, 4.4, 4.95)
    # sills with a plain block under them
    for a, b, z, _ in (WIN_A, WIN_B):
        H.box('sill', (a - .15, -.11, z - .155), (b + .15, .19, z), W)
        H.beam('edge', W(a - .15, -.108, z + .002), W(b + .15, -.108, z + .002), .006, .004)
        H.box('wall', (a - .06, -.035, z - .30), (b + .06, 0, z - .155), W)
    H.box('stone', (DOOR[0], -.05, DECK), (DOOR[1], .24, DECK + .015), W)
    # skirting of the wall, cornice, gutter
    H.box('wall', (2.72, -.03, DECK), (DOOR[0] - .02, 0, DECK + .2), W)
    H.box('wall', (DOOR[1] + .02, -.03, DECK), (12.1, 0, DECK + .2), W)
    for z0, z1, w in ((4.50, 4.56, -.04), (4.56, 4.66, -.07), (4.66, 4.70, -.12), (4.70, 4.76, -.05)):
        H.box('upwall' if w > -.1 else 'stone', (2.72, w, z0), (12.0, 0, z1), W, skip=(4,))
    H.pipe('iron', [W(2.72, -.13, 4.79), W(11.95, -.13, 4.79)], .055, 8)
    H.pipe('edge', [W(2.72, -.165, 4.835), W(11.6, -.165, 4.835)], .006, 4)
    # the pier at the party wall, and the corner pier
    H.box('wall', (2.47, -.05, .1), (2.72, .3, 5.25), W, shift=(.3, 0, .1))
    H.box('stone', (2.34, -.11, 5.25), (2.78, .36, 5.33), W)
    H.box('upwall', (11.62, -.06, 4.3), (11.98, .32, 5.22), W)
    H.box('wall', (11.62, -.03, .1), (12.1, 0, 4.4), W)
    H.box('stone', (11.55, -.13, 5.16), (12.05, .39, 5.23), W)
    H.box('stone', (11.51, -.17, 5.23), (12.09, .43, 5.32), W)
    q = [W(11.51, -.17, 5.32), W(12.09, -.17, 5.32), W(12.09, .43, 5.32), W(11.51, .43, 5.32), W(11.8, .13, 5.40)]
    H.add('stone', q, [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
    # roof, party walls, chimneys
    roof(H, W, 2.72, 11.75, EAVE, RIDGE, RW)
    gable(H, W, 11.65, RW, EAVE + .05, RIDGE, 'upwall', .3, .14)
    gable(H, W, 2.42, RW, EAVE + .05, RIDGE, 'upwall', .3, .14)
    facade(H, W, 'wall', 2.72, 11.7, .1, EAVE, w=2 * RW)
    chimney(H, (HX - 2.42, 11.74), .57, 5.9, 7.36, 'upwall')
    chimney(H, (HX - 2.42, 2.57), .64, 5.9, 7.3, 'upwall', ball=False)
    verandah(H, W, POSTS, PX * -1 + HX, hip=.80, skew=.75, tip=(.16, .09))
    H.box('stone', (POSTS[0] - .14, 6.31 + HX, .15), (POSTS[-1] + .14, 6.45 + HX, DECK + .012), W)       # the edge stone
    H.box('stone', (4.70, 6.0 + HX, .15), (5.75, 6.33 + HX, .195), W)                                       # a step from the path
    H.flush('house')
    windows()
    front_door()
    lantern()
    downpipe()


def windows():
    H, W = Heap(), HOME
    for k, (a, b, z0, z1) in enumerate((WIN_A, WIN_B)):
        sash(H, W, a, b, z0, z1, .165)
        # curtains to both sides: hung cloth
        for u0, u1, s in ((a + .02, a + (.50 if k == 0 else .74), 1), (b - (.34 if k == 0 else .10), b + .30, 2)):
            n = 40
            V, T = [], []
            for j in range(7):
                t = j / 6
                for i in range(n + 1):
                    u = u0 + (u1 - u0) * i / n * (1 - .10 * math.sin(t * math.pi)) + (0 if s == 1 else (u1 - u0) * .10 * math.sin(t * math.pi))
                    V.append(W(u, .40 + .035 * math.sin(i / n * math.tau * 5 + j * .35 + s), z0 - .3 + (z1 + .02 - z0 + .3) * t))
                    T.append((i / n * .8, t))
            H.add('curtain', V, [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(6) for i in range(n)], T, smooth=True)
        H.rod('brass', W(a - .15, .42, z1 + .05), W(b + .15, .42, z1 + .05), .014)
        H.quad('drops', [W(a, .188, z0), W(b, .188, z0), W(b, .188, z1), W(a, .188, z1)], [(.2 * k, 0), (.2 * k + .72, 0), (.2 * k + .72, 1), (.2 * k, 1)])
        # the room behind: walls, ceiling, floor
        r0, r1, d, zc = (2.75, 6.36, 3.4, 3.75) if k == 0 else (7.75, 11.55, 3.4, 3.75)
        for m, q in (('room', ((r0, d, .4), (r1, d, .4), (r1, d, zc), (r0, d, zc))), ('room', ((r0, .25, .4), (r0, d, .4), (r0, d, zc), (r0, .25, zc))), ('room', ((r1, d, .4), (r1, .25, .4), (r1, .25, zc), (r1, d, zc))),
                     ('paper', ((r0, .25, zc), (r1, .25, zc), (r1, d, zc), (r0, d, zc))), ('timber', ((r0, .25, .42), (r1, .25, .42), (r1, d, .42), (r0, d, .42)))):
            H.sheet(m, [W(*p) for p in q])
        facade(H, W, 'room', r0, r1, .4, zc, [(a, b, z0, z1)], .02, .25)
        for z, q in ((3.55, .07), (3.0, .03), (.42, .14)):                              # cornice, picture rail, skirting
            H.box('paper', (r0, d - q, z), (r1, d, z + q), W)
            H.box('paper', (r1 - q, .3, z), (r1, d, z + q), W)
    # room one: a chimney breast with a mantelpiece, a mirror and a lamp on it, a tall clock, pictures, a table with chairs
    far = 3.4
    H.box('paper', (5.52, far - .3, .42), (6.36, far, 3.7), W)
    H.box('timber', (5.55, far - .38, .42), (5.68, far - .3, 1.92), W)
    H.box('timber', (6.22, far - .38, .42), (6.35, far - .3, 1.92), W)
    H.box('timber', (5.55, far - .38, 1.62), (6.35, far - .3, 1.92), W)
    H.box('timber', (5.46, far - .46, 1.92), (6.36, far - .3, 1.98), W)
    H.box('soil', (5.70, far - .31, .42), (6.20, far - .30, 1.6), W)
    H.box('brass', (5.72, far - .33, 2.42), (6.30, far - .31, 3.2), W)
    H.box('timber', (5.76, far - .34, 2.46), (6.26, far - .32, 3.16), W)
    H.turned('clay', W(6.12, far - .38, 1.98), [(.05, 0), (.07, .06), (.02, .14), (.015, .2)], 12)
    H.turned('shade', W(6.12, far - .38, 2.14), [(.13, 0), (.085, .2)], 16)
    H.box('timber', (5.60, far - .44, 1.98), (5.80, far - .34, 2.30), W)
    H.box('timber', (5.02, far - .34, .42), (5.46, far - .02, 2.75), W)                # a tall clock
    H.box('paper', (5.09, far - .355, 2.30), (5.39, far - .34, 2.62), W)
    H.box('timber', (4.97, far - .38, 2.75), (5.51, far - .02, 2.86), W)
    H.box('brass', (3.9, far - .04, 1.7), (4.7, far - .01, 2.6), W)
    H.box('clay', (3.95, far - .05, 1.75), (4.65, far - .035, 2.55), W)
    H.box('timber', (6.06, .7, .42), (6.36, 2.5, 1.5), W)                              # low shelves on the side wall, with books and cups
    for w0, w1, z in ((.75, 1.0, 1.78), (1.05, 1.3, 1.72), (1.7, 2.05, 1.8)):
        H.box('clay', (6.12, w0, 1.5), (6.33, w1, z), W)
    H.turned('shade', W(6.2, 1.5, 1.72), [(.12, 0), (.08, .2)], 14)
    H.box('timber', (6.1, .7, 2.1), (6.36, 2.3, 2.14), W)
    for w0, w1, z, m in ((.8, .95, 2.36, 'paper'), (1.0, 1.35, 2.42, 'clay'), (1.4, 1.6, 2.33, 'paper'), (1.7, 2.2, 2.45, 'timber')):
        H.box(m, (6.14, w0, 2.14), (6.33, w1, z), W)
    H.box('timber', (4.5, 1.2, 1.10), (5.6, 1.95, 1.18), W)                             # a table with cups
    for u, w in ((4.56, 1.26), (5.54, 1.26), (4.56, 1.89), (5.54, 1.89)):
        H.rod('timber', W(u, w, .42), W(u, w, 1.1), .028)
    H.box('paper', (4.46, 1.15, 1.18), (5.64, 2.0, 1.195), W)
    for u, w in ((4.75, 1.4), (5.1, 1.5), (5.4, 1.35)):
        H.turned('paper', W(u, w, 1.195), [(.03, 0), (.05, .05), (.055, .1)], 10)
    H.turned('paper', W(4.92, 1.65, 1.195), [(.06, 0), (.11, .08), (.10, .18), (.03, .24), (.02, .27)], 12)
    for u in (5.02, ):                                                                  # a chair
        for q in (-.19, .19):
            H.rod('timber', W(u + q, .70, .42), W(u + q, .66, 1.66), .02)
            H.rod('timber', W(u + q, 1.04, .42), W(u + q, 1.04, .88), .02)
        H.box('timber', (u - .22, .68, .88), (u + .22, 1.06, .92), W)
        for z in (1.12, 1.32, 1.54):
            H.box('timber', (u - .19, .655, z), (u + .19, .68, z + .10), W)
    # and what fills it: a dresser with plates against the end wall, a hanging lamp, a garland, more on the mantelpiece, armchair, fern
    H.box('timber', (6.02, 2.55, .42), (6.36, 3.02, 2.9), W)
    r = random.Random(14)
    for q in range(3):                                                                    # strings of tiny lamps across the room
        for i in range(13):
            t = i / 12
            H.turned('shade', W(3.3 + 2.6 * t, 1.0 + .75 * q + .3 * t, 3.42 - .1 * q - (.16 + .05 * q) * math.sin(math.pi * t) + r.uniform(-.03, .03)), [(0, -.013), (.013, 0), (0, .013)], 4)
    for u, w, z, h, m in ((5.62, far - .38, 1.98, .26, 'clay'), (5.90, far - .39, 1.98, .34, 'brass'), (5.98, far - .39, 1.98, .22, 'paper'), (6.28, far - .37, 1.98, .3, 'clay')):
        H.turned(m, W(u, w, z), [(.045, 0), (.05, h * .3), (.02, h * .7), (.03, h)], 10)
    for i in range(9):
        t = i / 8
        H.turned('shade', W(5.5 + .86 * t, far - .42, 3.36 - .16 * math.sin(math.pi * t)), [(0, -.02), (.02, 0), (0, .02)], 6)
    for k in range(4):                                                                   # books and jars on shelves beside the chimney
        z = 1.25 + k * .42
        H.box('timber', (4.98, far - .62, z - .03), (5.50, far - .34, z), W)
        for i in range(6):
            H.box(('clay', 'paper', 'timber', 'brass', 'clay', 'paper')[(i + k) % 6], (5.0 + i * .08, far - .56, z), (5.06 + i * .08, far - .38, z + .16 + .05 * ((i * 7 + k * 3) % 4)), W)
    H.box('clay', (5.35, .85, .42), (6.0, 1.5, 1.05), W)
    H.box('clay', (5.35, .80, 1.05), (6.0, .98, 1.72), W)
    H.turned('timber', W(4.62, .95, .42), [(.16, 0), (.03, .04), (.03, .78), (.2, .8), (.2, .83), (0, .83)], 14)
    H.turned('paper', W(4.62, .95, 1.25), [(.06, 0), (.09, .1), (.095, .16)], 12)
    for a, b, z0, z1 in (WIN_A, WIN_B):                                                  # sheer curtains on both windows
        H.quad('sheer', [W(a - .05, .50, z0 - .2), W(b + .25, .50, z0 - .2), W(b + .25, .50, z1 + .1), W(a - .05, .50, z1 + .1)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    # room two: a wardrobe, a lamp on a chest, a picture on the far wall
    H.box('paper', (10.95, 1.6, .42), (11.5, 2.6, 2.7), W)
    H.box('brass', (10.3, far - .04, 1.9), (11.1, far - .01, 2.9), W)
    H.box('clay', (10.36, far - .05, 1.96), (11.04, far - .035, 2.84), W)
    H.box('timber', (10.2, far - .5, .42), (11.4, far - .05, 1.3), W)
    H.turned('shade', W(10.8, far - .3, 1.62), [(.2, 0), (.13, .3)], 16)
    H.rod('brass', W(10.8, far - .3, 1.3), W(10.8, far - .3, 1.66), .015)
    H.turned('clay', W(4.13, .36, WIN_A[2]), [(.06, 0), (.085, .13), (.09, .14), (.09, .16)], 14)
    H.flush('rooms')
    F = Foliage()
    F.bush(W(4.13, .37, 1.72), (.17, .17, .2), 220, .085, .55, 5, floor=1.5)
    F.bush(W(4.62, .95, 1.62), (.26, .26, .3), 420, .11, .3, 6, floor=1.35)
    F.flush('sill-plant', 'leaf')


def front_door():
    H, W = Heap(), HOME
    a, b, z0, z1 = DOOR
    zt, w, f = 2.88, .20, .075
    for p, q in (((a, w, z0), (a + f, w + .12, z1)), ((b - f, w, z0), (b, w + .12, z1)), ((a, w, z1 - f), (b, w + .12, z1)), ((a, w - .025, zt - .02), (b, w + .12, zt + .07)), ((a, w - .045, zt + .05), (b, w + .02, zt + .075))):
        H.box('frame', p, q, W)
    H.box('frame', ((a + b) / 2 - .014, w + .03, zt), ((a + b) / 2 + .014, w + .06, z1), W)
    H.quad('glass', [W(*p) for p in ((a, w + .05, zt), (b, w + .05, zt), (b, w + .05, z1), (a, w + .05, z1))])
    # the hall behind
    r0, r1, d, zc = 6.40, 7.70, 3.4, 3.75
    for m, q in (('room', ((r0, d, .4), (r1, d, .4), (r1, d, zc), (r0, d, zc))), ('room', ((r0, .25, .4), (r0, d, .4), (r0, d, zc), (r0, .25, zc))), ('room', ((r1, d, .4), (r1, .25, .4), (r1, .25, zc), (r1, d, zc))),
                 ('paper', ((r0, .25, zc), (r1, .25, zc), (r1, d, zc), (r0, d, zc))), ('timber', ((r0, .25, .425), (r1, .25, .425), (r1, d, .425), (r0, d, .425)))):
        H.sheet(m, [W(*p) for p in q])
    facade(H, W, 'room', r0, r1, .4, zc, [(a, b, z0, z1)], .02, .25)
    H.flush('door-case')
    # the door itself, hung on its north side, opening inwards
    D = Heap()
    a, b, z0, z1 = a + f + .004, b - f - .004, z0 + .04, zt - .024
    w0, w1, t = w + .035, w + .085, .11
    mid = (a + b) / 2
    D.box('door', (a, w0 + .014, z0), (b, w1 - .014, z1), W)                            # the panels' ground
    for p, q in (((a, z0), (a + t, z1)), ((b - t, z0), (b, z1)), ((mid - .05, z0), (mid + .05, z1)), ((a, z0), (b, z0 + .24)), ((a, z1 - .12), (b, z1)), ((a, 1.28), (b, 1.46))):
        D.box('door', (p[0], w0, p[1]), (q[0], w1, q[1]), W)
    for u0, u1 in ((a + t, mid - .05), (mid + .05, b - t)):                              # raised fields
        for c, e in ((z0 + .24, 1.28), (1.46, z1 - .12)):
            D.box('door', (u0 + .035, w0 + .004, c + .035), (u1 - .035, w1 - .004, e - .035), W)
    D.turned('brass', W(a + .06, w0 - .05, 1.36), [(.0, -.03), (.025, -.022), (.032, 0), (.025, .022), (0, .03)], 12)
    D.rod('brass', W(a + .06, w0 - .04, 1.36), W(a + .06, w0, 1.36), .011)
    D.box('brass', (mid - .13, w0 - .008, 1.33), (mid + .13, w0, 1.40), W)
    D.box('brass', (mid - .025, w0 - .012, 1.94), (mid + .025, w0, 2.02), W)               # knocker
    D.pipe('brass', [W(mid + math.sin(t_) * .045, w0 - .02, 1.92 - .05 * math.cos(t_)) for t_ in (math.tau * k / 14 for k in range(14))], .008, 6, closed=True)
    mark(D.flush('door-front', W(b, w1, z0)), part='door-front', motion='hinge', axis='y', amount=-1.5, open=0)
    way('john-lucia-lounge', W((a + b) / 2 - .45, -.1, DECK), 90, 'door-front', (b - a, 2.4))         # a little south of the middle, so that one does not come out facing a post


def lantern():
    """The wall lantern on its scrolled bracket: six panes, a crown and a finial."""
    H, c = Heap(), Vector((-7.46, 6.21, 0))
    wall = Vector((HX, 6.21, 0))
    Z = lambda z: Vector((0, 0, z))
    H.box('iron', (HX, 6.165, 2.50), (HX + .022, 6.255, 2.86))
    H.pipe('iron', spline([wall + Z(2.60), wall + Vector((.12, 0, 2.52)), wall + Vector((.28, 0, 2.55)), c + Z(2.64), c + Z(2.71)], .03), .013, 8)
    H.pipe('iron', spline([wall + Z(2.78), wall + Vector((.10, 0, 2.76)), wall + Vector((.20, 0, 2.68)), wall + Vector((.21, 0, 2.60)), wall + Vector((.15, 0, 2.58)), wall + Vector((.13, 0, 2.63))], .02), .009, 6)
    H.turned('iron', c, [(.012, 2.68), (.045, 2.70), (.05, 2.725), (.062, 2.735)], 12)
    s, lo, hi, rl, rh = 6, 2.735, 2.985, .058, .108
    ring = lambda r, z: [c + Vector((r * math.cos(math.tau * (k + .5) / s), r * math.sin(math.tau * (k + .5) / s), z)) for k in range(s)]
    A, B = ring(rl, lo), ring(rh, hi)
    for k in range(s):
        H.rod('iron', A[k], B[k], .006, 5)
        H.rod('iron', A[k], A[(k + 1) % s], .006, 5)
        H.rod('iron', B[k], B[(k + 1) % s], .008, 5)
    H.turned('iron', c, [(.125, 2.985), (.128, 3.0), (.07, 3.06), (.035, 3.085), (.035, 3.11), (.05, 3.115), (.02, 3.135), (.012, 3.15), (.02, 3.165), (.0, 3.20)], s, False, math.tau * .5 / s)
    G = Heap()
    G.add('lantern', ring(rl - .004, lo) + ring(rh - .004, hi), [(k, (k + 1) % s, (k + 1) % s + s, k + s) for k in range(s)] + [tuple(range(s))])
    g = G.flush('lantern-glass')
    g.visible_shadow = False
    o = H.flush('lantern', (c.x, c.y, 2.86))
    mark(o, use='lamp', part='lantern')


def downpipe():
    """The rainwater pipe on the next house, with its swan neck."""
    H, W = Heap(), Wall((HX, 0), (0, 1), 1)
    P = [W(2.38, -.10, 4.95), W(2.38, -.10, 4.0), W(2.34, -.10, 3.92), W(2.15, -.10, 3.45), W(2.11, -.10, 3.36), W(2.11, -.10, .25)]
    H.pipe('iron', P, .062, 10)
    for z in (4.6, 3.35, 2.1, .9):
        u = 2.38 if z > 4 else 2.11
        H.turned('iron', W(u, -.10, z), [(.06, 0), (.078, .005), (.078, .05), (.06, .055)], 10)
        H.box('iron', (u - .1, -.06, z + .01), (u + .1, 0, z + .045), W)
    H.flush('downpipe')


# -- the garden wall, gate and gardens -----------------------------------------------------------------------------------------

def cap(H, x0, x1, y0, y1, z):
    """A pier's stone: a slab with a low pyramid."""
    o = .035
    a, b, c, d = x0 - o, x1 + o, y0 - o, y1 + o
    H.box('stone', (a, c, z), (b, d, z + .075), skip=(1,))
    H.add('stone', [(a, c, z + .075), (b, c, z + .075), (b, d, z + .075), (a, d, z + .075), ((a + b) / 2, (c + d) / 2, z + .125)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])


def brick_wall(H, y0, y1, X=WL, top=1.06, thick=.2, foot=PATH, crown=True, side=1):
    """A garden wall that follows X(y), its face towards the lane, with bricks on edge along the top and a mossy foot.
    side: 1 when the garden is to the west, -1 to the east."""
    n = max(1, round((y1 - y0) / (1.5 if y0 < 15 else 3)))
    r = random.Random(int(y0 * 10))
    Y = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
    t = top - (.125 if crown else 0)
    for a, b in zip(Y, Y[1:]):
        for off, flip in ((0, side < 0), (-thick * side, side > 0)):
            L = [(X(a) + off, a, foot - .05), (X(b) + off, b, foot - .05), (X(b) + off, b, t), (X(a) + off, a, t)]
            H.add('brick', L, [(0, 1, 2, 3)], flip=flip, local=[(0, p[1], p[2]) for p in L])
        g = .035 * side
        L = [(X(a) + g, a, foot), (X(b) + g, b, foot), (X(b) + g, b, foot + .13), (X(a) + g, a, foot + .13), (X(b), b, foot + .15), (X(a), a, foot + .15)]
        H.add('moss', L, [(0, 1, 2, 3), (3, 2, 4, 5)], flip=side < 0)
        if not crown:
            c = [(X(a) + .04 * side, a), (X(b) + .04 * side, b), (X(b) - (thick + .04) * side, b), (X(a) - (thick + .04) * side, a)]
            H.add('stone', [(*p, t) for p in c] + [(*p, t + .06) for p in c], BOX, flip=side < 0)
    for y in (y0, y1):                                               # the ends
        H.quad('brick', [(X(y), y, foot - .05), (X(y) - thick * side, y, foot - .05), (X(y) - thick * side, y, top), (X(y), y, top)])
    if crown:
        y, step = y0, .098
        while y < y1 - .02:
            e = min(y + step - .008, y1)
            x, h, o = X((y + e) / 2), top - r.uniform(0, .009), r.uniform(-.004, .006)
            c, k = r.randrange(8), r.randrange(16)
            P = [(x + o * side, y, t), (x + o * side, e, t), (x - (thick - o) * side, e, t), (x - (thick - o) * side, y, t)]
            f = .008
            Q = [(x + (o - f) * side, y + f, h), (x + (o - f) * side, e - f, h), (x - (thick - o - f) * side, e - f, h), (x - (thick - o - f) * side, y + f, h)]
            M = [(p[0], p[1], h - f) for p in P]
            u0, v0 = (c + (k % 2) * .5 + .1) / 8, 1 - (k + .9) / 16
            uv = [(u0 + a_, v0 + b_) for b_ in (0, .03, .05) for a_ in (0, .04, .09, .045)]
            if r.random() < .8:                                      # the wet front edge
                z = h + .004
                H.add('edge', [(Q[0][0] - .002 * side, y + f + r.uniform(0, .03), z), (Q[1][0] - .002 * side, e - f - r.uniform(0, .03), z), (Q[1][0] + .0025 * side, e - f - r.uniform(0, .03), z), (Q[0][0] + .0025 * side, y + f + r.uniform(0, .03), z)], [(0, 1, 2, 3)[::-side]])
            H.add('brick', P + M + Q, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 9, 8), (5, 6, 10, 9), (6, 7, 11, 10), (7, 4, 8, 11), (8, 9, 10, 11)], uv, flip=side < 0)
            y += step
        H.quad('brick', [(X(y0) - .01, y0, t + .003), (X(y1) - .01, y1, t + .003), (X(y1) - thick * side, y1, t + .003), (X(y0) - thick * side, y0, t + .003)])


def pier(H, y0, y1, x0, x1, top, stone=True):
    H.box('brick', (x0, y0, .07), (x1, y1, top), skip=(0,))
    H.box('moss', (x0 - .03, y0 - .03, .07), (x1 + .03, y1 + .03, .25), skip=(0,))
    if stone:
        cap(H, x0 + (.05 if x1 - x0 < .28 else 0), x1, y0, y1, top)


def railing(H, y0, y1, X, z0, z1, gap=.13, r=.008):
    """Iron bars with spear heads between two rails."""
    n = max(2, round((y1 - y0) / gap))
    for z in (z0 + .08, z1 - .13):
        m = max(1, round((y1 - y0) / 2))
        for i in range(m):
            a, b = y0 + (y1 - y0) * i / m, y0 + (y1 - y0) * (i + 1) / m
            H.beam('iron', (X(a), a, z), (X(b), b, z), .03, .014)
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        x = X(y)
        H.rod('iron', (x, y, z0), (x, y, z1 - .06), r, 4)
        H.turned('iron', (x, y, z1 - .07), [(r, 0), (.02, .02), (.004, .08)], 4)


def garden_wall():
    H = Heap()
    P1, P2 = (4.27, 4.57), (5.60, 5.90)
    brick_wall(H, .05, P1[0])
    brick_wall(H, P2[1], 9.62)
    for a, b in (P1, P2):
        pier(H, a, b, -4.61, -4.34, 1.165)
    pier(H, 8.45, 8.77, -4.74, -4.46, 1.06)
    pier(H, 9.62, 9.94, WL(9.8) - .30, WL(9.8) + .10, 1.14)
    pier(H, -.25, .05, -4.72, -4.42, 1.12)
    # the step under the gate
    H.box('kerb', (-4.72, P1[1], .1), (-4.40, P2[0], .185), skip=(0,))
    # on from the third pier: a low wall with railings, neighbour after neighbour
    for a, b in ((9.94, 13.9), (14.2, 18.4), (18.7, 23.3), (23.6, 28.6)):
        brick_wall(H, a, b, top=.52, crown=False)
        railing(H, a, b, lambda y: WL(y) - .1, .5, 1.22)
        pier(H, b, b + .3, WL(b) - .32, WL(b) + .06, 1.2)
    # south of the house, along the next gardens
    for a, b in ((-3.2, -.25), (-8.6, -4.4), (-9.6, -8.6), (-14.8, -9.9), (-20.6, -16.0), (-28.4, -20.9)):
        brick_wall(H, a, b, top=1.06 if a > -9 else 1.25, crown=a > -9)
    for a in (-3.5, -4.4, -9.9, -14.8, -16.0, -20.9):
        pier(H, a, a + .3, -4.72, -4.40, 1.18)
    H.flush('garden-wall')
    gate('gate', -4.54, P1[1] + .02, P2[0] - .03, mark_it=True)
    gate('gate-s1', -4.575, -4.08, -3.52)
    gate('gate-s2', -4.575, -15.68, -14.83)


def gate(name, x, y0, y1, mark_it=False):
    """An iron gate hung on its north side."""
    G = Heap()
    zb, zl, zt = .285, .415, .99
    G.rod('iron', (x, y1, .25), (x, y1, 1.10), .019, 8)
    G.turned('iron', (x, y1, 1.10), [(.019, 0), (.032, .012), (.03, .04), (.012, .06), (.0, .085)], 8)
    G.rod('iron', (x, y0, zb - .02), (x, y0, 1.06), .013, 8)
    for z, w in ((zb, .03), (zl, .024), (zt, .028)):
        G.beam('iron', (x, y0, z), (x, y1, z), .016, w)
    G.box('iron', (x - .003, y0, zb), (x + .003, y1, zl - .02))
    n = max(5, round((y1 - y0) / .088))
    for i in range(1, n):
        y = y0 + (y1 - y0) * i / n
        h = 1.04 + .035 * math.sin(math.pi * i / n) + (.02 if i % 2 else 0)
        G.rod('iron', (x, y, zb), (x, y, h), .0065, 5)
        G.turned('iron', (x, y, h - .005), [(.0065, 0), (.017, .014), (.010, .032), (0, .06)], 5)
    G.rod('iron', (x + .01, y0, zl), (x + .01, y1, zt - .03), .006, 5)
    G.box('iron', (x - .02, y0 - .02, .86), (x + .03, y0 + .07, .90))
    o = G.flush(name, (x, y1, .25))
    if mark_it:
        mark(o, part='gate', motion='hinge', axis='y', amount=-1.4, open=0)


def gardens():
    """Earth, the path to the door, and the plants."""
    H = Heap()
    H.box('path', (-6.2, 4.6, .1), (-4.70, 5.62, .19), skip=(0, 5, 3))
    H.box('stone', (-6.2, 4.52, .1), (-4.72, 4.6, .215), skip=(0,))
    H.box('stone', (-6.2, 5.62, .1), (-4.72, 5.70, .215), skip=(0,))
    # hedging fences between the gardens
    for y in (0.0, 12.35):
        H.box('door', (-8.0, y - .02, .15), (WL(y) - .2, y + .02, 1.05 if y < 5 else 1.7), skip=(0,))
    # the back of the side passage
    H.box('farwall', (-9.9, 12.1, .1), (-9.7, 16.4, 2.3), skip=(0,))
    # strappy plants
    blades(H, (-5.45, 4.08, .72), 420, 1.28, .036, 1, 1.0, .8)
    blades(H, (-5.35, 4.48, .62), 190, 1.08, .032, 2, 1.1, .8)
    blades(H, (-5.72, 3.72, .55), 130, .95, .030, 3, 1.1, .7)
    blades(H, (-5.55, 6.15, GARDEN), 46, .66, .028, 4, 1.0, .7)
    blades(H, (-5.2, 7.7, GARDEN), 40, .6, .026, 5)
    # weeds along the wall's foot and in the joints
    r = random.Random(21)
    y = -20.
    while y < 16:
        if not 4.15 < y < 6.0:
            x = WL(y) + .04
            blades(H, (x + r.uniform(0, .05), y, PATH), r.randint(5, 13), r.uniform(.10, .27), .009, r.random(), 1.2, .5, 4)
        y += r.uniform(.10, .34) if -1 < y < 10 else r.uniform(.4, 1.2)
    for y in (4.2, 4.62, 5.55, 5.98, 3.3, 3.1, 2.9):
        blades(H, (WL(y) + .06 if not 4 < y < 6 else -4.28, y, PATH), 16, .24, .011, y, 1.3, .5, 4)
    twigs(H, (-5.55, 1.6, .2), 14, 1.5, 3, .012)
    twigs(H, (-5.5, 5.95, .2), 8, 1.1, 4)
    twigs(H, (-5.6, 9.6, .2), 12, 1.2, 5)
    # window boxes
    for (a, b, z, _) in (WIN_B,):
        H.box('clay', (a - .02, HX * -1 - 7.84 - .30, z - .02), (b + .02, -.09, z + .15), HOME, skip=(1,))
        H.box('soil', (a, -.28, z + .1), (b, -.10, z + .125), HOME)
        for u in (a + .15, b - .15):
            H.beam('iron', HOME(u, 0, z - .06), HOME(u, -.28, z - .02), .02, .015)
    H.flush('garden')
    F = Foliage()
    big, small = .060, .058
    # the great shrub at the painter's left, by the next house's wall
    F.bush((-5.55, 1.65, 1.10), (.80, 1.0, 1.05), 8600, big, .62, 31, .6, lumps=14)
    F.bush((-5.35, .75, .95), (.75, .9, .95), 5000, big, .62, 32, .6, lumps=10)
    F.bush((-5.50, 2.35, .75), (.55, .55, .60), 1500, big * .9, .6, 33, .6)
    # beside the path and the gate
    F.bush((-5.65, 5.95, 1.10), (.42, .52, .75), 620, .10, .32, 34, .5)
    F.bush((-5.10, 3.62, .72), (.3, .5, .42), 420, .055, .6, 35)
    F.bush((-5.55, 5.05 + .85, .55), (.5, .4, .4), 380, .07, .5, 36)
    # the hedge north of the gate, up to the corner
    F.bush((-5.75, 8.75, .95), (.70, .95, .95), 4000, small * 1.15, .62, 37, .6, lumps=12)
    F.bush((-5.75, 10.1, 1.22), (.75, 1.0, 1.15), 5000, small * 1.15, .62, 38, .6, lumps=14)
    F.bush((-5.9, 11.5, 1.15), (.75, .95, 1.1), 4500, small * 1.15, .62, 39, .6, lumps=14)
    F.bush((-5.35, 7.3, .62), (.5, .8, .5), 800, small, .6, 40, .6)
    # window box
    a, b, z, _ = WIN_B
    F.bush(HOME((a + b) / 2, -.19, z + .24), (.2, .66, .20), 620, .075, .5, 41, floor=z + .05, cells=(3, 6, 9, 10, 13, 14, 1, 7), droop=.5, lumps=12)
    F.flush('shrubs', 'leaf')
    C = Heap()                                                        # dark hearts, so that a hedge is a mass and not a net
    for c, q in (((-5.55, 1.65, 1.0), (.62, .8, .8)), ((-5.35, .75, .85), (.58, .7, .75)), ((-5.75, 8.75, .85), (.55, .76, .74)), ((-5.75, 10.1, 1.1), (.6, .8, .92)), ((-5.9, 11.5, 1.05), (.6, .76, .88)), ((-5.35, 7.3, .5), (.36, .62, .38))):
        P = [(math.sin(math.pi * e / 7) * math.cos(t), math.sin(math.pi * e / 7) * math.sin(t), math.cos(math.pi * e / 7)) for e in range(8) for t in (math.tau * g / 12 for g in range(12))]
        w = lambda x, y, z: 1 + .16 * math.sin(5 * x + 3 * z + c[1]) * math.sin(4 * y + 2)
        C.add('hedge', [(c[0] + x * q[0] * w(x, y, z), c[1] + y * q[1] * w(x, y, z), max(.12, c[2] + z * q[2] * w(x, y, z))) for x, y, z in P], [(e * 12 + g, (e + 1) * 12 + g, (e + 1) * 12 + (g + 1) % 12, e * 12 + (g + 1) % 12) for e in range(7) for g in range(12)], smooth=True)
    C.flush('hedge-hearts')
    G = Foliage()
    r = random.Random(5)
    for y in (13.2, 14.9, 16.6, 18.5, 20.6, 22.6, 24.8, 27.2):
        G.bush((WL(y) - 1.25, y, 1.0 + r.uniform(-.1, .35)), (.8, 1.15, 1.0 + r.uniform(0, .3)), 900 if y < 20 else 420, .10 if y < 20 else .15, .62, int(y * 10), .6, lumps=12)
    for y in (32, 36, 41, 47):
        G.bush((WL(y) - 1.2, y, 1.1), (1.0, 2.0, 1.2), 420, .2, .62, int(y * 10), .6)
    for y in (-1.6, -6.2, -8.0, -11.5, -13.6, -18.2, -23.0, -26.3):
        G.bush((-5.7, y, .85 + r.uniform(0, .3)), (.75, 1.2, .9), 520, .11, .62, int(y * -10), .6, lumps=12)
    G.flush('neighbour-shrubs', 'farleaf')


# -- bicycles --------------------------------------------------------------------------------------------------------------------

def bicycle(name, at, lean, scale=1, steer=8, turn=180):
    """A step-through town bicycle made round the ground under its back wheel. s forwards, o out to its left, z up.
    Measured off the painting: wheels .69 m across, 1.06 m apart."""
    H = Heap()
    P = lambda s, z, o=0: Vector((o, s, z))
    WB, HUB, C, T = 1.06, .345, 'chrome', 'iron'
    head_t, head_b, bb = P(.862, .864), P(.905, .705), P(.436, .305)
    ax = (head_t - head_b).normalized()
    M = Matrix.Translation(head_b) @ Matrix.Rotation(math.radians(steer), 4, ax) @ Matrix.Translation(-head_b)       # the steered part
    S = lambda s, z, o=0: M @ P(s, z, o)

    def wheel(F, s, r=.327):
        c = 36
        ring = lambda rr, o: [F(s + rr * math.cos(a), HUB + rr * math.sin(a), o) for a in (math.tau * k / c for k in range(c))]
        H.pipe('rubber', ring(r, 0), .0175, 6, closed=True)
        H.pipe(C, ring(r - .022, 0), .010, 5, closed=True)
        for o in (-.0115, .0115):
            H.pipe('shine', ring(r - .020, o), .0016, 4, closed=True)
        H.rod(C, F(s, HUB, -.045), F(s, HUB, .045), .018, 10)
        for o in (-.03, .03):
            H.rod(C, F(s, HUB, o - .003), F(s, HUB, o + .003), .028, 10)
        for k in range(32):
            a, o, q = math.tau * k / 32, .03 if k % 2 else -.03, (.42 if k % 4 < 2 else -.42)
            H.rod('spoke', F(s + .026 * math.cos(a + q * 2.6), HUB + .026 * math.sin(a + q * 2.6), o), F(s + (r - .03) * math.cos(a), HUB + (r - .03) * math.sin(a), 0), .0014, 3)

    def guard(F, s, a0, a1, r=.363):
        n, V = 26, []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            for o, q in ((-.027, r - .014), (-.016, r), (.016, r), (.027, r - .014)):
                V.append(F(s + q * math.cos(a), HUB + q * math.sin(a), o))
        H.add(C, V, [(i * 4 + k, i * 4 + k + 1, i * 4 + k + 5, i * 4 + k + 4) for i in range(n) for k in range(3)], smooth=True)
        for k in (0, 3):                                             # its rolled edges shine
            H.pipe('shine', V[k::4], .0022, 4)
        for a in (a0, a1):                                           # stays
            a = math.radians(a + (10 if a == min(a0, a1) else -10))
            if math.sin(a) < .5:
                for o in (-.03, .03):
                    H.rod(C, F(s, HUB, o * 1.3), F(s + (r - .006) * math.cos(a), HUB + (r - .006) * math.sin(a), o * .9), .0025, 4)

    wheel(S, WB)
    wheel(P, 0)
    guard(S, WB, 200, 80)
    guard(P, 0, 8, 182)
    # frame
    H.rod(C, head_b - ax * .02, head_t + ax * .02, .0155, 10)
    for p in (head_b, head_t):
        H.rod(T, p - ax * .012, p + ax * .012, .023, 10)
    H.rod(C, P(.875, .775), bb, .0132, 10)
    H.pipe(C, spline([P(.850, .838), P(.752, .705), P(.625, .562), P(.535, .515), P(.468, .508), P(.408, .507)], .04), .0108, 10)
    seat = P(.344, .756)
    H.rod(C, bb, seat, .0132, 10)
    for p, q, k in ((P(.875, .775), bb, .0132), (bb, seat, .0132)):    # a line of light along the tubes, on the side of the lane
        d = Vector((-k * .8, 0, k * .7))
        H.rod('shine', p + d, q + d, .0030, 4)
    H.pipe('shine', [p + Vector((-.008, 0, .0072)) for p in spline([P(.850, .838), P(.752, .705), P(.625, .562), P(.535, .515), P(.468, .508), P(.408, .507)], .04)], .0028, 4)
    H.rod(T, seat - Vector((0, 0, .012)), seat + Vector((0, 0, .014)), .021, 10)
    H.rod(C, seat, P(.313, .885), .012, 10)
    for o in (-.05, .05):
        H.rod(C, P(.350, .735, o * .25), P(0, HUB, o), .0066, 8)
        H.rod(C, P(.430, .305, o * .5), P(0, HUB, o), .0078, 8)
        H.pipe(C, spline([S(.915, .665, o * .7), S(.945, .58, o * .95), S(.985, .45, o), S(WB, HUB, o)], .04), .0088, 8)
    H.rod(C, S(.915, .665, -.05), S(.915, .665, .05), .012, 8)
    # stem and handlebars, swept back, with grips, levers and cables
    H.rod(C, head_t, S(.832, .985), .0115, 10)
    H.rod(C, S(.832, .985), S(.90, 1.0), .0135, 10)
    half = lambda e: [S(.90, 1.0, .01 * e), S(.925, 1.005, .10 * e), S(.93, 1.03, .19 * e), S(.87, 1.05, .25 * e), S(.79, 1.04, .275 * e), S(.725, 1.03, .285 * e)]
    for e in (-1, 1):
        q = spline(half(e), .025)
        H.pipe(C, q, .0092, 8)
        H.pipe('saddle', q[-5:], .0165, 8, caps=True)
        H.pipe('shine', [p + Vector((.004, 0, .0098)) for p in q[:-5]], .0018, 4)
        H.pipe(T, [S(.90, 1.03, .22 * e), S(.86, 1.005, .26 * e), S(.76, .985, .29 * e)], .006, 6)
        H.pipe('rubber', spline([S(.86, 1.02, .22 * e), S(1.0, .99, .15 * e), S(1.02, .90, .05 * e), S(.965, .75, .02 * e), S(.93, .69, .02 * e)], .05), .0026, 5)
    # lamp and brakes at the front, light and reflector behind
    H.rod(T, S(.97, .765, 0), S(1.0, .765, 0), .03, 12, .036)
    H.rod(C, S(1.0, .765, 0), S(1.003, .765, 0), .034, 12, 0)
    H.rod(C, S(.925, .72, 0), S(.98, .75, 0), .006, 6)
    for F, s, z in ((S, .985, .675), (P, .20, .655)):
        for o in (-.03, .03):
            H.pipe(T, [F(s, z + .05, o * .4), F(s, z + .02, o * 1.2), F(s + .01, z - .05, o)], .006, 6)
            H.rod('rubber', F(s - .01, z - .045, o * .7), F(s + .03, z - .035, o * .7), .007, 6)
    # saddle on two rails
    c, prof = P(.33, .925), [(-.135, .070, .030), (-.12, .098, .045), (-.07, .100, .052), (-.02, .078, .050), (.05, .042, .044), (.11, .026, .036), (.145, .016, .022)]
    V, n = [], 12
    for s, w, h in prof:
        for k in range(n):
            a = math.tau * k / n
            y = math.sin(a)
            V.append(c + Vector((math.cos(a) * w, s + .0, y * h * (.45 if y > 0 else .75) + (.012 if s < -.05 else 0))))
    H.add('saddle', V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(prof) - 1) for k in range(n)] + [tuple(range(n))[::-1], tuple(range((len(prof) - 1) * n, len(prof) * n))], smooth=True)
    for o in (-.02, .02):
        H.pipe(C, spline([P(.22, .905, o), P(.27, .885, o), P(.35, .885, o), P(.43, .915, o * .5)], .04), .0035, 5)
    # rack
    loop = [P(.30, .735, -.05), P(.26, .738, -.06), P(-.14, .738, -.06), P(-.185, .732, -.045), P(-.185, .732, .045), P(-.14, .738, .06), P(.26, .738, .06), P(.30, .735, .05)]
    H.pipe(C, spline(loop, .04), .005, 6)
    H.pipe('shine', [p + Vector((.002, 0, .005)) for p in spline(loop, .04)], .0014, 4)
    for q in ([P(.20, .955, .062), P(.24, .966, .066), P(.31, .966, .048), P(.40, .956, .024), P(.46, .944, .010)], [P(.345, .738, .018), P(.17, .54, .036), P(.02, HUB + .02, .052)]):
        H.pipe('shine', [p + Vector((.004, 0, .003)) for p in spline(q, .04)], .0016, 4)      # the saddle's edge and a stay
    for s in (.18, .08, -.02, -.12):
        H.rod(C, P(s, .738, -.06), P(s, .738, .06), .0035, 5)
    H.rod(C, P(.28, .738, 0), P(-.185, .738, 0), .0035, 5)
    for o in (-.055, .055):
        H.rod(C, P(-.10, .735, o), P(-.005, HUB + .01, o), .0035, 5)
        H.rod(C, P(.04, .735, o), P(.0, HUB + .01, o), .0035, 5)
        H.rod(C, P(.30, .735, o), P(.345, .72, o * .35), .004, 5)
    H.box(T, (-.03, -.205, .70), (.03, -.188, .725))
    # chain, chainring, sprocket, cranks and pedals (on the side towards the lane)
    e = .055
    side = lambda r, s, z, n: [P(s + r * math.cos(a), z + r * math.sin(a), e) for a in (math.tau * k / n for k in range(n))]
    H.pipe(T, side(.082, .436, .305, 26), .005, 5, closed=True)
    H.pipe(T, side(.055, .436, .305, 18), .004, 5, closed=True)
    for k in range(5):
        a = math.tau * k / 5
        H.rod(T, P(.436, .305, e), P(.436 + .08 * math.cos(a), .305 + .08 * math.sin(a), e), .006, 5)
    H.rod(T, P(0, HUB, e - .012), P(0, HUB, e + .008), .036, 14, .03)
    H.rod(T, P(.436, .388, e), P(0, HUB + .036, e), .0045, 5)
    H.rod(T, P(.436, .222, e), P(0, HUB - .036, e), .0045, 5)
    H.rod(C, P(.436, .305, -.06), P(.436, .305, .075), .017, 10)
    a = math.radians(-70)
    for o, k in ((.075, 1), (-.065, -1)):
        q = P(.436 + k * .165 * math.cos(a), .305 + k * .165 * math.sin(a), o)
        H.beam(C, P(.436, .305, o), q, .012, .02, up=(1, 0, 0))
        d = .012 if o > 0 else -.012
        u = q + Vector((d, 0, 0))
        w = q + Vector((d * 8, 0, 0))
        H.box('rubber', (min(u.x, w.x), q.y - .045, q.z - .012), (max(u.x, w.x), q.y + .045, q.z + .012))
    # the stand
    H.rod(T, P(.40, .28, -.04), P(.33, .06, -.12), .007, 6)
    ob = H.flush(name)
    ob.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z') @ Matrix.Rotation(math.radians(lean), 4, 'Y') @ Matrix.Scale(scale, 4)
    mark(ob, use='ride', part=name)
    return ob


# -- the lane ------------------------------------------------------------------------------------------------------------------------

def ground():
    H = Heap()
    Y = [-60 + 1.0 * i for i in range(150)]
    for a, b in zip(Y, Y[1:]):
        # the roadway: a little hollow, so that water lies along the kerbs
        n = 4
        for i in range(n):
            s, t = i / n, (i + 1) / n
            z = lambda q: -.0 - .02 * (2 * q - 1) ** 2
            x = lambda y, q: KL(y) + (KR(y) - KL(y)) * q
            V = [(x(a, s), a, z(s)), (x(a, t), a, z(t)), (x(b, t), b, z(t)), (x(b, s), b, z(s))]
            H.add('lane', V, [(0, 1, 2, 3)], smooth=True, local=[(p[0] - KL(p[1]), p[1], 0) for p in V])
        for X, E, sg in ((KL, WL, -1), (KR, WR, 1)):
            V = [(X(a) + .19 * sg, a, PATH), (E(a) + .06 * sg, a, PATH), (E(b) + .06 * sg, b, PATH), (X(b) + .19 * sg, b, PATH)]
            H.add('path', V, [(0, 1, 2, 3)], flip=sg < 0, local=[(p[0] - X(p[1]), p[1], 0) for p in V])
    # kerb stones, each its own length and set
    r = random.Random(3)
    for X, sg in ((KL, -1), (KR, 1)):
        y = -45.
        while y < 75:
            e = y + (r.uniform(.75, 1.05) if y < 25 else 3)
            d, h, g = r.uniform(-.004, .004), r.uniform(-.004, .004), .005
            V = []
            for q in (y + g, e - g):
                x = X(q) + d
                V += [(x, q, -.03), (x, q, PATH + h - .018), (x + .006 * sg, q, PATH + h - .006), (x + .018 * sg, q, PATH + h), (x + .185 * sg, q, PATH + h), (x + .185 * sg, q, 0)]
            F = [(k, k + 6, k + 7, k + 1) for k in range(5)] + [(0, 1, 2, 3, 4, 5), (11, 10, 9, 8, 7, 6)]
            L = [(p[0] * 1. + y * .37, p[1], p[2] + p[0]) for p in V]
            H.add('kerb', V, F, flip=sg > 0, local=L)
            q = y + g + r.uniform(0, .12)
            while q < e - .1 and y < 30:                               # the wet arris catches the light, in pieces
                z = min(e - g, q + r.uniform(.03, .2))
                wet = r.uniform(.0005, .0014)
                k = [(X(v) + d + a * sg, v, PATH + h + b) for v in (q, z) for a, b in ((.012 - wet, -.004), (.012 + wet, .0016))]
                H.add('edge', k, [(0, 2, 3, 1)], flip=sg > 0)
                q = z + r.uniform(.02, .22)
            y = e
    # earth under the gardens and the houses, far out
    H.quad('soil', [(-95, -95, -.06), (95, -95, -.06), (95, 95, -.06), (-95, 95, -.06)])
    for a, b in zip(Y[::3], Y[3::3]):
        H.quad('soil', [(-14, a, GARDEN), (WL(a) - .1, a, GARDEN), (WL(b) - .1, b, GARDEN), (-14, b, GARDEN)])
        H.quad('soil', [(WR(a) + .1, a, GARDEN), (12, a, GARDEN), (12, b, GARDEN), (WR(b) + .1, b, GARDEN)])
    H.flush('ground')


def bollards(y, name):
    """Iron posts with a chain across lane and footpaths: here the walk ends."""
    H = Heap()
    x0, x1 = WL(y) + .12, WR(y) - .12
    n = 6
    X = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]
    P = []
    for x in X:
        z = PATH if x < KL(y) - .05 or x > KR(y) + .05 else -.02
        H.turned('iron', (x, y, z), [(.075, 0), (.075, .06), (.05, .09), (.045, .62), (.062, .64), (.062, .68), (.045, .70), (.05, .76), (.03, .82), (0, .84)], 10)
        P.append(Vector((x, y, z + .66)))
    for p, q in zip(P, P[1:]):
        H.pipe('iron', [p.lerp(q, t) - Vector((0, 0, .17 * math.sin(math.pi * t))) for t in (k / 10 for k in range(11))], .012, 5)
    H.flush(name)


def wire(y):
    """A single thin wire across the lane, where the walk ends: from afar the lane simply runs on."""
    H = Heap()
    for z in (.45, .9):
        H.rod('iron', (WL(y) + .02, y, z), (WR(y) - .02, y, z), .002, 4)
    H.flush('wire-north')


def far_gables():
    """House ends and roofs one behind the other where the lane is lost in the rain: dark, a little paler as they go."""
    H = Heap()
    for x0, x1, eave, ridge, dist, m in ((1082, 1148, 344, 300, 50, 'ghostroof'), (1106, 1168, 366, 326, 60, 'ghost'), (1140, 1186, 384, 352, 72, 'ghostroof'), (1222, 1290, 378, 336, 64, 'ghost'), (1206, 1250, 392, 362, 78, 'ghostroof')):
        a, b, c = VIEW.away(x0, eave, dist), VIEW.away(x1, eave, dist), VIEW.away((x0 + x1) / 2, ridge, dist)
        lo = lambda p: Vector((p.x, p.y, -.4))
        H.add(m, [lo(a), lo(b), b, c, a], [(0, 1, 2, 3, 4)], local=[(0, 0, 0), (4, 0, 0), (4, 3, 0), (2, 4, 0), (0, 3, 0)])
        w = VIEW.away(x0 + (x1 - x0) * .72, ridge + 4, dist)
        H.box(m, (w.x - .35, w.y - .3, w.z - 1.5), (w.x + .35, w.y + .3, w.z + .5))
    H.box('ghost', (-32, 84, -.4), (12, 86, 4.4), skip=(0,))            # and what closes it
    H.box('ghostroof', (-32, 83.8, 4.4), (12, 86, 6.0), skip=(0,))
    H.flush('far-gables')


# -- neighbours ---------------------------------------------------------------------------------------------------------------------------

def terrace(H, W, u0, u1, bays, eave=4.5, rise=1.9, half=2.5, wall='farwall', slate='farslate', porch=None, posts=4, ends=(True, True), stack=(1,), ball=False, front=-1.4, gutter=3.35, top=3.95):
    """A neighbour: bays is a list of (u, kind) with kind a window's picture (0 to 3) or 'door' or 'open' (lit doorway glass)."""
    holes = []
    for u, k in bays:
        holes.append((u - .52, u + .52, .35, 3.0) if k in ('door', 'fan') else (u - .55, u + .55, 1.25, 3.0))
    upper = [(u - .5, u + .5, 3.55, eave - .5) for u, _ in bays] if eave >= 5 and not porch else []
    facade(H, W, wall, u0, u1, .05, eave + .1, holes + upper, .14)
    for i, h in enumerate(upper):
        cheap_window(H, W, *h, (1, 2, 0)[(i + int(abs(u0))) // 3 % 3] if i % 3 == 2 else 3)
    if upper:
        H.box('stone' if wall == 'wall' else wall, (u0, -.05, 3.22), (u1, 0, 3.34), W)
    for (u, k), h in zip(bays, holes):
        if k in ('door', 'fan'):
            H.box('door', (h[0], .10, .3), (h[1], .16, 2.5), W, skip=(4,))
            for a in (h[0] + .1, u + .05):
                for z0, z1 in ((.55, 1.2), (1.4, 2.3)):
                    H.box('door', (a, .085, z0), (a + .37, .10, z1), W, skip=(4,))
            c = 1 if k == 'fan' else 3
            H.quad('lit', [W(*p) for p in ((h[0], .13, 2.55), (h[1], .13, 2.55), (h[1], .13, 3.0), (h[0], .13, 3.0))], [(c % 2 / 2 + .02, .55 - c // 2 / 2), (c % 2 / 2 + .48, .55 - c // 2 / 2), (c % 2 / 2 + .48, .75 - c // 2 / 2), (c % 2 / 2 + .02, .75 - c // 2 / 2)])
            H.box('stone', (h[0] - .1, -.35, .05), (h[1] + .1, .1, .34), W)
        else:
            cheap_window(H, W, *h, k)
    H.box(wall, (u0, -.09, eave - .22), (u1, 0, eave - .08), W)
    H.pipe('iron', [W(u0, -.13, eave), W(u1, -.13, eave)], .055, 6)
    roof(H, W, u0, u1, eave, eave + rise, half, slate)
    facade(H, W, wall, u0, u1, .05, eave, w=2 * half)
    for on, u in zip(ends, (u0 - .15, u1 - .15)):
        if on:
            gable(H, W, u, half, eave, eave + rise, wall, .3, .2, 'stone' if wall != 'farwall' else 'farwall')
            H.box(wall, (u - .03, -.08, eave - .4), (u + .33, .3, eave + .45), W)
    for i in stack:
        p = W(u0 if i == 0 else u1, half, 0)
        chimney(H, (p.x, p.y), .62, eave + rise - .6, eave + rise + .75, wall, ball)
    if porch:
        a, b = porch
        verandah(H, W, [a + (b - a) * i / (posts - 1) for i in range(posts)], front, .7, top, gutter, False, .32, slate, 'farwall')


def neighbours():
    H = Heap()
    # up the lane, on the left
    terrace(H, NEXT, 0, 5.6, [(1.2, 3), (2.9, 'door'), (4.5, 1)], eave=4.35, rise=2.75, half=3.0, porch=(.1, 5.5), posts=4, stack=(), ends=(False, True))
    side = Wall(NEXT(0, 0)[:2], (-NEXT.n)[:2], -1)                                     # its end wall, with a window
    cheap_window(H, side, -1.9, -.9, 1.5, 3.0, 3, -.03)
    p = NEXT(5.6, 3.0, 7.28)
    H.turned('farwall', p, [(.22, 0), (.22, .1), (.12, .16), (.10, .25), (.19, .38), (.17, .52), (0, .6)], 8)
    terrace(H, NEXT, 5.9, 14.2, [(7.3, 0), (9.0, 'fan'), (10.9, 0), (12.9, 2)], eave=4.2, rise=1.5, half=2.7, porch=(6.0, 14.1), posts=6, stack=(1,), ends=(False, True))
    terrace(H, NEXT, 16.0, 24, [(17.4, 1), (19.5, 0), (21.5, 'fan'), (23, 2)], eave=4.6, rise=1.9, half=3, wall='ghost', slate='ghostroof', porch=(16.2, 23.8), posts=5, stack=(1,), gutter=3.2, top=3.9)
    terrace(H, NEXT, 26, 35, [(27.4, 3), (29.5, 0), (31.5, 1), (33.5, 2)], eave=4.6, rise=2.2, half=3, wall='ghost', slate='ghostroof', stack=(0, 1))
    terrace(H, NEXT, 38, 50, [(39.4, 0), (42.5, 1), (45.5, 'fan'), (48.5, 2)], eave=5.0, rise=2.0, half=3.4, wall='ghost', slate='ghostroof', stack=(0, 1))
    # behind them, a bigger roof with iron finials against the sky, and a tower
    p, q = VIEW.away(909, 197, 30), VIEW.away(978, 203, 34)
    d = Vector((q.x - p.x, q.y - p.y, 0))
    n = Vector((-d.y, d.x, 0)).normalized()
    B = Wall((p - n * 2.0)[:2], d[:2], 1)
    terrace(H, B, -.1, d.length + .1, [], eave=p.z - 1.45, rise=1.45, half=2.0, slate='farslate', stack=())
    for u in (.5, d.length / 2 - .5, d.length - 1.5):
        cheap_window(H, B, u, u + 1.0, p.z - 3.6, p.z - 2.0, 3, .06)
    for u, z in ((0, p.z), (d.length, p.z)):
        H.turned('ghost', B(u, 2.0, z - .1), [(.22, 0), (.20, .35), (.10, .5), (.17, .75), (.07, .9), (.06, 1.15), (.20, 1.3), (.05, 1.42), (.0, 2.0)], 6)
    T = VIEW.away(1023, 237, 38)
    for a, z0, z1 in ((.55, 3, T.z - .9), (.42, T.z - .9, T.z - .15), (.6, T.z - .15, T.z)):
        H.box('ghost', (T.x - a, T.y - a, z0), (T.x + a, T.y + a, z1), skip=(0,))
    H.flush('neighbours')
    # down the lane behind the painter's back, on the same side
    H = Heap()
    S = Wall((HX, 0), (0, 1), 1)
    terrace(H, S, -8.9, 2.47, [(.75, 3), (-1.6, 1), (-3.8, 'fan'), (-6.4, 0)], eave=4.75, rise=1.9, half=2.42, wall='wall', slate='slate', stack=(0,), ends=(True, False))
    terrace(H, S, -20.4, -9.3, [(-10.8, 0), (-13.0, 1), (-15.4, 'fan'), (-18.2, 3)], eave=4.5, rise=2.1, half=2.6, porch=(-20.2, -9.5), posts=6, stack=(0,))
    terrace(H, S, -28.8, -20.8, [(-22.2, 1), (-24.6, 'door'), (-27, 0)], eave=5.6, rise=2.0, half=2.6, stack=(0, 1))
    # the far side: backs and fronts of more terraces over a high brick wall
    E = Wall((5.6, 0), (0, 1), -1)
    terrace(H, E, -28.6, -18.5, [(-26.8, 1), (-24.4, 3), (-22, 0), (-19.9, 3)], eave=5.8, rise=2.2, half=3, stack=(0, 1))
    terrace(H, E, -18.2, -6.0, [(-16.4, 0), (-13.6, 1), (-10.6, 3), (-7.6, 2)], eave=5.2, rise=2.2, half=3, stack=(1,))
    terrace(H, E, -5.7, 6.5, [(-4, 3), (-1.2, 1), (1.6, 0), (4.6, 3)], eave=5.6, rise=2.3, half=3, stack=(1,), ball=True)
    E2 = Wall((5.2, 7.2), (-.15, 1), -1)
    terrace(H, E2, 0, 11, [(1.6, 1), (4.4, 3), (7.0, 0), (9.6, 3)], eave=5.2, rise=2.2, half=3, stack=(0, 1))
    terrace(H, E2, 11.4, 23, [(13, 3), (16, 1), (19, 0), (21.6, 2)], eave=5.8, rise=2.2, half=3, stack=(1,))
    E3 = Wall((WR(33) + 1.4, 33), (-.15, 1), -1)
    terrace(H, E3, 0, 12, [(1.6, 0), (4.4, 1), (7.4, 'fan'), (10, 2)], eave=3.4, rise=1.5, half=3, wall='ghost', slate='ghostroof', stack=(0,))
    # the row that closes the lane at each end
    far_gables()
    C = Wall((-22, -39), (1, 0), -1)
    terrace(H, C, 0, 12.6, [(2, 0), (4.8, 1), (7.6, 'fan'), (10.6, 2)], eave=5.8, rise=2.2, half=3, porch=(.2, 12.4), posts=6, stack=(1,))
    terrace(H, C, 13, 25.4, [(14.8, 1), (17.6, 0), (20.4, 'fan'), (23.4, 0)], eave=4.8, rise=2.1, half=3, porch=(13.2, 25.2), posts=6, stack=(1,), ball=True)
    terrace(H, C, 25.8, 40, [(28, 0), (31, 2), (34.4, 'door'), (37.6, 1)], eave=6.2, rise=2.2, half=3, stack=(0, 1))
    H.flush('more-terraces')
    # the high wall on the painter's side of the lane, with a gateway
    H = Heap()
    WX2 = WR
    for a, b in ((-28.4, -14.1), (-12.7, 3.6), (3.9, 18.0), (18.3, 40)):
        brick_wall(H, a, b, WX2, top=2.05, thick=.22, crown=False, side=-1)
    for y in (-28.7, -21.3, -14.1, -13.0, -4.6, 3.6, 11.0, 18.0, 29.2, 40):
        x = WX2(y + .15)
        pier(H, y, y + .32, x - .07, x + .28, 2.12)
    x = WX2(-13.4)
    H.box('door', (x + .06, -13.80, .13), (x + .10, -12.98, 2.0))
    for i in range(6):
        H.box('door', (x + .045, -13.79 + i * .137, .15), (x + .06, -13.79 + i * .137 + .128, 1.98))
    for z in (.5, 1.6):
        H.box('iron', (x + .03, -13.78, z), (x + .045, -13.2, z + .04))
    # closing walls at the cross street
    for x0, x1 in ((-24, WL(-28.7) - .1), (WR(-28.7) + .1, 20)):
        H.box('brick', (x0, -28.95, 0), (x1, -28.7, 2.1), skip=(0,))
        H.box('stone', (x0, -29.0, 2.1), (x1, -28.65, 2.18))
    H.flush('far-wall')


def trees():
    """The plane trees on the painter's side: limbs traced from the painting, leaves in clumps round them."""
    H, F = Heap(), Foliage()
    r = random.Random(17)
    d = 12.6                                                          # how far the first tree stands
    T = lambda px, py, k=0: VIEW.away(px, py, d + k)
    limbs = [([(1269, 486), (1266, 430), (1262, 380), (1257, 320), (1250, 262), (1243, 200), (1232, 140), (1222, 70), (1210, 0), (1200, -70)], .085, .03, 0),
             ([(1262, 380), (1268, 330), (1275, 270), (1284, 200), (1290, 120), (1300, 20)], .06, .025, .5),
             ([(1246, 225), (1225, 190), (1195, 160), (1160, 142), (1120, 128), (1080, 122), (1045, 118)], .040, .008, -.2),
             ([(1232, 140), (1200, 100), (1165, 70), (1130, 45), (1090, 25), (1060, 15)], .034, .008, -.6),
             ([(1195, 160), (1165, 170), (1130, 185), (1105, 200)], .018, .006, .2),
             ([(1222, 70), (1180, 40), (1150, 0), (1130, -50)], .026, .008, .5),
             ([(1160, 142), (1120, 95), (1080, 75), (1055, 80)], .016, .006, -.3),
             ([(1257, 320), (1235, 285), (1210, 262), (1185, 250)], .02, .006, .6)]
    for pts, r0, r1, k in limbs:
        P = spline([T(x, y, k * i / len(pts)) for i, (x, y) in enumerate(pts)], .15)
        H.pipe('bark', P, [r0 + (r1 - r0) * i / (len(P) - 1) for i in range(len(P))], 8)
    # clumps of leaves where the painting has them: (px, py, how far off, size, how many)
    for i, (x, y, k, s, n) in enumerate(((1040, 118, -.2, .34, 260), (1065, 95, 0, .3, 220), (1060, 140, .1, .34, 260), (1035, 165, -.1, .22, 100), (1095, 125, -.2, .42, 380), (1130, 100, .3, .45, 420), (1075, 60, -.4, .22, 90), (1055, 12, -.5, .34, 220), (1090, 20, -.6, .45, 380),
                                         (1130, 40, -.6, .5, 460), (1110, 70, -.3, .4, 320), (1160, 80, .2, .5, 460), (1175, 30, .4, .55, 520), (1220, 20, .2, .6, 560), (1260, 40, .4, .6, 560), (1200, 105, .5, .4, 300), (1150, 130, .2, .38, 300), (1110, 190, .1, .30, 200), (1090, 212, .1, .22, 110),
                                         (1140, 180, .3, .38, 300), (1170, 205, .3, .34, 230), (1165, 165, .1, .4, 300), (1205, 180, .6, .4, 280), (1240, 110, .8, .5, 380), (1280, 130, .6, .6, 420), (1280, 30, .5, .7, 560), (1215, 225, .7, .3, 150), (1130, -20, 0, .6, 460), (1200, -60, .4, .8, 600), (1290, -60, .3, .9, 600))):
        F.bush(T(x, y, k), (s * 1.15, s * 1.15, s * .72), int(n * .8), .092, .5, 200 + i, .4, floor=0, droop=.5, lumps=8)
    base = T(1269, 486)
    for i in range(16):                                               # the crown's other side, over the wall
        a, q = r.uniform(-1.9, 1.9), r.uniform(.6, 2.6)
        F.bush((base.x + math.cos(a) * q, base.y + math.sin(a) * q, r.uniform(4.6, 7.2)), (.9, .9, .6), 330, .10, .5, 300 + i, .4, droop=.5, lumps=8)
    F.flush('tree-leaves', 'leaf')
    # more trees up and down the lane on that side
    G = Foliage()
    for y, h, seed in ((18.2, 5.0, 1), (24.5, 5.6, 2), (35, 6, 3), (41, 6.2, 4), (47, 6.4, 8), (54, 6.6, 9), (63, 7, 10), (58, 5.4, 11), (68, 6, 12), (-7.5, 5.6, 5), (-19, 6, 6), (4.2, 6.4, 7)):
        x = WL(y) + .3 if seed > 10 else KR(y) + (.55 if y < 30 else 1.2) if y > 10 or y < -10 else WR(y) + 1.6
        r = random.Random(seed)
        P = [Vector((x, y, .1))]
        while P[-1].z < h * .62:
            P.append(P[-1] + Vector((r.uniform(-.08, .10), r.uniform(-.1, .1), .45)))
        H.pipe('bark', P, [.10 * (1 - .45 * i / len(P)) for i in range(len(P))], 8)
        for i in range(9):
            a, q = math.tau * i / 9 + r.uniform(-.3, .3), r.uniform(.7, 1.9)
            t = P[-1 - i % 4] + Vector((math.cos(a) * q, math.sin(a) * q, r.uniform(.6, 2.2)))
            m = (P[-1 - i % 4] + t) / 2 + Vector((0, 0, .25))
            H.pipe('bark', [P[-1 - i % 4], m, t], [.045, .028, .012], 5)
            big = y > 30
            G.bush(t, (.95, .95, .65), 120 if big else 210, .22 if big else .15, .5, seed * 40 + i, .4, floor=0, droop=.5)
    G.flush('far-trees', 'farleaf')
    # ivy on the high wall opposite, hanging over it
    q, pts, uvs = np.random.default_rng(12), [], []
    for i, y in enumerate((-9.5, -6.6, -1.6, 1.2, 6.8, 9.0, 13.5, -17, -24)):
        n = 620 if -8 < y < 8 else 330                                   # sprays flat on the brick, thick at the top, thinning out downwards in tongues
        u = q.normal(0, .72, n)
        tongue = .55 + .5 * np.sin(u * 4.3 + i) * np.sin(u * 1.9 + 2 * i) + .25 * np.sin(u * 9 + i)
        z = 2.12 - np.clip(tongue, .12, 1.2) * q.random(n) ** 1.3 * 1.5
        over = q.random(n) < .16                                         # and some of it lies over the coping
        for v, h, o in zip(u, z, over):
            s, t, k = q.uniform(.10, .19), q.uniform(-.5, .5), q.integers(4)
            x = WR(y + v)
            if o:
                c, N = Vector((x + q.uniform(-.05, .2), y + v, 2.10 + q.uniform(.01, .06))), Vector((-.4, q.normal(0, .2), 1))
            else:
                c, N = Vector((x - q.uniform(.02, .10), y + v, h)), Vector((-1, q.normal(0, .3), .12 + q.normal(0, .22)))
            N.normalize()
            A = Vector((0, 1, 0)).cross(N).normalized() if o else Vector((0, 0, 1)).cross(N).normalized()
            A = (Matrix.Rotation(t, 3, N) @ A) * s
            B = N.cross(A)
            pts += [c - A - B, c + A - B, c + A + B, c - A + B]
            a, b = (k % 2) / 2 + .004, 1 - (k // 2 + 1) / 2 + .004
            uvs += [(a, b), (a + .492, b), (a + .492, b + .492), (a, b + .492)]
        for k in range(5):                                               # the stems it climbs by
            v, e = y + (k - 2) * .34, r.uniform(-.25, .25)
            H.pipe('bark', [(WR(v) - .012, v, PATH), (WR(v + e * .4) - .014, v + e * .4, .8), (WR(v + e) - .014, v + e, 1.5), (WR(v + e * .6) - .012, v + e * .6, 2.05)], [.014, .011, .008, .005], 5)
    I = Heap()
    I.add('ivy', pts, [(k, k + 1, k + 2, k + 3) for k in range(0, len(pts), 4)], uvs)
    I.flush('ivy')
    # weeds along its foot
    r = random.Random(8)
    y = -27.
    while y < 27:
        blades(H, (WR(y) - .05, y, PATH), 9, r.uniform(.1, .3), .011, r.random(), 1.2, .5, 4)
        y += r.uniform(.3, 1.2)
    H.flush('trunks')


def lamps():
    """The street lamp over the lane, the leaning wire pole, and the small lights further up."""
    H = Heap()
    x, y = -2.55, 20.0                                                 # the pole of the great lamp, at the right kerb
    H.turned('iron', (x, y, .1), [(.10, 0), (.10, .35), (.065, .45), (.05, 1.2), (.04, 4.0), (.05, 4.05), (.05, 4.1)], 10)
    c = VIEW.away(1165, 257, 18.6)
    H.pipe('iron', spline([(x, y, 3.95), (x - .3, y + .1, 4.25), (c.x + .3, c.y - .02, c.z + .24), (c.x, c.y, c.z + .12)], .08), .018, 6)
    H.turned('iron', c, [(.13, .03), (.10, .10), (.03, .15), (0, .16)], 12)
    # the wire pole on the left, out of true, with its wires
    a, b = VIEW.on(1078, 447, 'z', PATH), VIEW.away(1077, 218, 21.4)
    H.pipe('iron', [a, a.lerp(b, .5) + Vector((.02, 0, 0)), b], [.10, .09, .075], 8)
    # a lamp to light the lane behind the painter
    x2, y2 = KL(-13) - .32, -13.
    H.turned('iron', (x2, y2, PATH), [(.10, 0), (.10, .35), (.065, .45), (.05, 1.2), (.04, 3.3), (.06, 3.32), (.06, 3.36), (.0, 3.37)], 10)
    H.turned('iron', (x2, y2, 3.72), [(.16, 0), (.14, .05), (.05, .14), (.02, .22), (0, .26)], 8)
    H.flush('lamp-posts')
    G = Heap()
    q = lambda r: [(r * math.sin(math.pi * k / 8), -r * math.cos(math.pi * k / 8)) for k in range(9)]
    G.turned('lamp', c, q(.095), 12)
    G.turned('lantern', (x2, y2, 3.55), [(.07, -.18), (.13, .16)], 8)
    small = [(1012, 347, 24.5, .085), (1064, 348, 27, .065), (1083, 328, 25.5, .075), (1163, 368, 42, .12), (1195, 361, 46, .12), (1233, 349, 33, .08), (1203, 402, 60, .07), (1188, 401, 62, .06), (1224, 409, 40, .045)]
    pts = []
    for px, py, dist, r in small:
        p = VIEW.away(px, py, dist)
        pts.append(p)
        G.turned('porchlamp' if dist < 28 else 'lamplet', p, q(r), 8)
    for p in ((-7.3, -36.6, 3.0), (-1.4, -36.6, 3.0), (6, -36.6, 3.2)):
        G.turned('lamplet', p, q(.09), 8)
    B = Heap()
    for y in (-24, -4.45):                                             # lamps on the high wall: a bulb under an iron shade
        p = Vector((WR(y) - .26, y, 2.3))
        G.turned('lamplet', p, q(.045), 10)
        B.turned('iron', p, [(.15, .0), (.13, .035), (.045, .09), (.03, .13), (0, .14)], 14)
        B.pipe('iron', spline([p + Vector((0, 0, .13)), p + Vector((.02, 0, .24)), p + Vector((.14, 0, .27)), p + Vector((.27, 0, .16))], .04), .011, 6)
    B.flush('wall-lamps')
    g = G.flush('lights')
    g.visible_shadow = False
    # glow in the wet air round them: cards across the lane
    K = Heap()
    for p, s in [(c, 1.15)] + [(p, .26 if i < 3 else .75) for i, p in enumerate(pts[:6])] + [(Vector((x2, y2, 3.55)), .5)]:
        X, Z = Vector((1, .15, 0)).normalized() * s, Vector((0, 0, s))
        K.quad('halo', [p - X - Z, p + X - Z, p + X + Z, p - X + Z], [(0, 0), (1, 0), (1, 1), (0, 1)])
    k = K.flush('halos')
    k.visible_shadow = k.visible_glossy = k.visible_diffuse = False
    return c, Vector((x2, y2, 3.5)), pts


def weather():
    # the sky: a dome with clouds all round
    n, k, rad = 48, 16, 92
    V, T, F = [], [], []
    for j in range(k + 1):
        e = -.12 + (math.pi / 2 + .12) * j / k
        for i in range(n + 1):
            a = math.tau * i / n
            V.append((rad * math.cos(e) * math.sin(a), rad * math.cos(e) * math.cos(a), rad * math.sin(e) - 2))
            T.append((i / n, .5 + e / math.pi))
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(k) for i in range(n)]
    Heap().add('sky', V, F, T, smooth=True).flush('sky-dome')
    # mist that thickens up and down the lane, beyond where one can walk
    H = Heap()
    for y, h in ((33, 12), (46, 14), (62, 18), (-31.5, 8)):
        x = (KL(y) + KR(y)) / 2
        H.quad('mist', [(x - 22, y + 3 * (y > 0), 0), (x + 22, y - 3 * (y > 0), 0), (x + 22, y - 3 * (y > 0), h), (x - 22, y + 3 * (y > 0), h)], [(0, 0), (2, 0), (2, 1), (0, 1)])
    o = H.flush('mist')
    o.visible_shadow = o.visible_diffuse = False
    # rain near the painter, and its splashes on the ground
    H = Heap()
    for d, s, k in ((4.6, 1.05, .37), (7.0, 1.1, .61), (11, 1.2, .13)):
        c = VIEW.at + VIEW.ahead * d
        X = VIEW.right * d * .80 * s
        lo = max(.05, c.z - d * .5)
        hi = c.z + d * .55
        u = 2.2 + d * .1
        v = u * (hi - lo) / (2 * X.length)
        a, b = c - X, c + X
        cut = max(0, min(.9, (PX - .15 - a.x) / (b.x - a.x)))              # it does not rain under the verandah
        a, u0 = a.lerp(b, cut), k + u * cut
        H.quad('streaks', [(a.x, a.y, lo), (b.x, b.y, lo), (b.x, b.y, hi), (a.x, a.y, hi)], [(u0, k), (k + u, k), (k + u, k + v), (u0, k + v)])
    r = random.Random(33)
    for _ in range(4600):
        y = 1.2 + 24 * r.random() ** 1.5
        x = r.uniform(KL(y) - 1.0, KR(y) + .6)
        z = (PATH if x < KL(y) or x > KR(y) else 0) + .006
        s = r.choice((.0018, .0024, .003, .0042, .0058)) * (1 + y * .2)
        a = r.uniform(0, 3.14)
        dx, dy = math.cos(a) * s, math.sin(a) * s
        H.quad('splash', [(x - dx, y - dy, z), (x + dy * .4, y - dx * .4, z + .002), (x + dx, y + dy, z), (x - dy * .4, y + dx * .4, z + .003)])
    for _ in range(150):                                               # rings where the last drops fell
        y = 1.6 + 15 * r.random() ** 1.5
        x = r.uniform(KL(y) + .1, KR(y) - .1)
        q, w = r.uniform(.012, .04), .0011 + y * .0003
        P = [(x + math.cos(a) * (q + e), y + math.sin(a) * (q + e) * .95, .004) for a in (math.tau * k / 12 for k in range(12)) for e in (0, w)]
        H.add('splash', P, [(2 * k, 2 * k + 1, (2 * k + 3) % 24, (2 * k + 2) % 24) for k in range(12) if r.random() < .8])
    o = H.flush('rain')
    o.visible_shadow = o.visible_glossy = o.visible_diffuse = False


# -- light -------------------------------------------------------------------------------------------------------------------------------------

def soft(*a):
    """An area light that does not show in the wet ground."""
    o = area(*a)
    o.visible_glossy = False
    return o


def lights(c, c2, pts):
    warm, amber = '#ffdcbc', '#ffbf88'
    W = HOME
    for k, (a, b, z0, z1) in enumerate((WIN_A, WIN_B)):
        r0, r1 = ((2.9, 5.9), (7.9, 11.4))[k]
        soft(W((r0 + r1) / 2, 1.9, 3.7), W((r0 + r1) / 2, 1.9, 0), (2.4, 2.4), 105, warm, 'room')
        soft(W((a + b) / 2, .5, 3.6), W((a + b) / 2, 3.4, 1.6), (1.4, .4), 26, warm, 'room')
        area(W((a + b) / 2, .16, (z0 + z1) / 2), W((a + b) / 2, -2, 1.2), (b - a - .1, z1 - z0 - .1), 26, '#ffb070', 'window').data.spread = 3.1
    soft(W(6.9, 1.6, 3.6), W(6.9, 1.6, 0), (1, 2), 40, warm, 'hall')
    point((-7.46, 6.21, 2.86), 52, '#ffbe88', .05, 'lantern')
    spot((-6.95, 5.62, 2.75), (-3.55, 4.75, 0), 900, '#ffb068', 42, 1, .06, 'gate-light')              # what falls through the gate on the wet path
    spot((-4.28, 5.25, .95), (-2.6, 3.3, 0), 150, '#ffb878', 82, 1, .2, 'gate-glow')                    # and on over the kerb: the window's light in the wet lane
    soft((-7.45, 3.5, 2.4), (-5.4, 1.7, 1.3), (.7, 1.2), 13, '#eebc78', 'window')                       # on the shrub beside the big window
    point(c - Vector((0, 0, .1)), 120, amber, .10, 'street-lamp')
    point(c2, 170, amber, .1, 'street-lamp')
    for p, e in zip(pts[:7], (22, 15, 18, 30, 30, 15, 24)):
        point(p - Vector((0, .3, .2)), e, amber, .08, 'light')
    for u, w, e in ((4.2, -.75, 16), (9.0, -.7, 17), (12.4, -.7, 15), (20, -.7, 30)):
        soft(NEXT(u, w, 3.1), NEXT(u, w * .3, 1.4), (2.2, .4), e, amber, 'porch')
    for y, x in ((-1.6, HX), (-6.4, HX), (-10.8, HX), (-18.2, HX)):
        soft((x + .1, y, 2.1), (x + 3, y, 1), (1, 1.7), 9, amber, 'window')
    for y in (-24, -4.45):
        point((WR(y) - .3, y, 2.2), 42, amber, .32, 'wall-lamp')
    for x in (-15, -4, 6):
        point((x, -36.4, 3.0), 60, amber, .1, 'light')
    # the glow of the city under the clouds
    soft((-3, 6, 13), (-5, 6, 0), (30, 50), 4200, '#a8a6b8', 'night')
    area((4.5, 3.5, 2.6), (-7.8, 6.5, 1.8), (9, 4), 150, '#a6a8bc', 'fill')
    soft((.1, 1.6, 3.3), (-4.6, 3.2, .5), (3, 1.6), 66, '#a6a8b8', 'near')                              # the sky over the lane, on wall, shrub and bicycle
    soft((-6.62, 7, 2.9), (-7.84, 7, 2.7), (8, .4), 7, '#d6c4b4', 'verandah')
    sky('#30344a', .54)


def build():
    start()
    surfaces()
    ground()
    home()
    garden_wall()
    gardens()
    bicycle('bicycle-1', (-4.03, 2.622, PATH), 4, 1, 3)
    bicycle('bicycle-2', (-4.08, 7.98, PATH), 4, 1.1, -10)
    neighbours()
    wire(NORTH)
    bollards(SOUTH, 'chain-south')
    trees()
    c = lamps()
    weather()
    lights(*c)
    way('shannon-world', ((KL(-27.6) + KR(-27.6)) / 2, -27.6, 0), 0, size=(3, 2.4))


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
