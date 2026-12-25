"""The university quad on a wet night: sandstone wings with a carved porch, a glass library let into the north wing, three
jacarandas, wet setts that carry the light of every window, and rain.

The painter stands at (4, -8), a little east of the middle, and looks north-west into the corner of the quad. The west wing
is the plane x = -22.4, the north wing y = 26.4; both were found by fitting the painter's eye to thirty matched points. The
east wing with the cafe's glass front, the railings, the gates and the street behind them are made up in the same style.
"""
import math
import random

import numpy as np

from kit import *

ID = 'university'
VIEW = View((4, -8, 1.5), -41.44, 5.56, 1050)
WX, NY, EX, SY = -22.4, 26.4, 22.0, -19.0                            # the quad's four sides
TOP = 12.15                                                          # the parapet
BOLD = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


# -- frames: every wall has its own way of counting: u along it, w behind it, z up -------------------------------------------

class Wall:
    def __init__(self, at, along, side):
        """side: 1 if what lies behind the wall is on the left when looking along it, -1 on the right."""
        d = Vector((*along, 0)).normalized()
        self.o, self.d, self.n, self.side = Vector((*at, 0)), d, Vector((-d.y, d.x, 0)) * side, side

    def __call__(self, u, w=0, z=0):
        return self.o + self.d * u + self.n * w + Vector((0, 0, z))

    def turn(self):
        return math.degrees(math.atan2(self.d.y, self.d.x))


ROOM = Wall((0, 0), (1, 0), 1)                                       # plain x, y, z
WEST = Wall((WX, 0), (0, 1), 1)
NORTH = Wall((0, NY), (1, 0), 1)
EAST = Wall((EX, 0), (0, 1), -1)
SOUTH = Wall((0, SY), (1, 0), -1)
PORCH = Wall((WX + 1.5, 0), (0, 1), 1)
LIB = Wall((0, NY - 1.0), (1, 0), 1)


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
                n = Vector((0, 0, 0))
                P = [Vector(k0[q]) for q in f]
                for a, b in zip(P, P[1:] + P[:1]):
                    n += a.cross(b)
                j = max(range(3), key=lambda q: abs(n[q]))
                x, y = ((1, 2), (0, 2), (0, 1))[j]
                self.uv += [(k0[q][x] / size[0], k0[q][y] / size[1]) for q in f]
        return self

    def face(self, m, W, pts, uv=None):
        """One flat shape in a wall's frame, its points (u, w, z) going round against the clock as seen from the front."""
        return self.add(m, [W(*p) for p in pts], [tuple(range(len(pts)))], uv, flip=W.side < 0, local=pts)

    def box(self, m, a, b, W=ROOM, skip=()):
        """A box in a wall's frame. skip: faces to leave out: 0 foot, 1 top, 2 front, 3 far end, 4 back, 5 near end."""
        (u0, w0, z0), (u1, w1, z1) = a, b
        L = [(u, w, z) for z in (z0, z1) for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))]
        return self.add(m, [W(*p) for p in L], [f for i, f in enumerate(BOX) if i not in skip], flip=W.side < 0, local=L)

    def quad(self, m, pts, uv=None):
        return self.add(m, pts, [tuple(range(len(pts)))], uv)

    def rod(self, m, p, q, r, sides=6, r1=None):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        V = [c + (a * math.cos(t) + b * math.sin(t)) * s for c, s in ((p, r), (q, r if r1 is None else r1)) for t in (math.tau * k / sides for k in range(sides))]
        F = [(k, (k + 1) % sides, (k + 1) % sides + sides, k + sides) for k in range(sides)]
        return self.add(m, V, F + [tuple(range(sides, 2 * sides))], smooth=True)

    def turned(self, m, at, prof, sides=12, smooth=True):
        """A profile of (radius, height) turned round an upright line at `at`."""
        at = Vector(at)
        V = [at + Vector((r * math.cos(t), r * math.sin(t), z)) for r, z in prof for t in (math.tau * (k + .5) / sides for k in range(sides))]
        n = len(prof)
        F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(n - 1) for k in range(sides)]
        return self.add(m, V, F, smooth=smooth)

    def mould(self, m, W, pts, prof, dark=()):
        """Sweep a profile of (outward, w) steps along a line of (u, z) points: the orders and hoods of arches. dark: the
        hollows, by the number of the step."""
        rows = [offset(pts, d) for d, _ in prof]
        L = [(u, prof[j][1], z) for j, row in enumerate(rows) for u, z in row]
        n = len(pts)
        V = [W(*p) for p in L]
        for j in range(len(prof) - 1):
            k = j * n
            self.add('shade' if j in dark else m, V[k:k + 2 * n], [(i, n + i, n + i + 1, i + 1) for i in range(n - 1)], flip=W.side < 0, local=L[k:k + 2 * n])
        return self

    def string(self, W, u0, u1, z, h=.16, out=.12, m='shade', top='wet', ends=True, w=0):
        """A string course: a moulded band along the wall with rain lying on its top."""
        P = [(w, z), (w - out * .35, z), (w - out * .55, z + h * .35), (w - out, z + h * .5), (w - out, z + h * .82), (w, z + h)]
        for j, (a, b) in enumerate(zip(P, P[1:])):
            self.face(top if j == 4 else 'shade' if j < 2 else m, W, [(u0, *a), (u1, *a), (u1, *b), (u0, *b)])
        self.box(top, (u0, w - out - .008, z + h * .82 - .02), (u1, w - out, z + h * .82 + .008), W, skip=(0, 4))
        if ends:
            self.face(m, W, [(u0, *p) for p in P][::-1])
            self.face(m, W, [(u1, *p) for p in P])
        return self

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


def offset(pts, d):
    """A line of (u, z) points moved outwards (to the left of the way it runs)."""
    if not d:
        return list(pts)
    out, n = [], len(pts)
    for i, p in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        N = []
        for q, r in ((a, p), (p, b)):
            l = math.hypot(r[0] - q[0], r[1] - q[1])
            if l > 1e-9:
                N.append((-(r[1] - q[1]) / l, (r[0] - q[0]) / l))
        x, y = sum(k[0] for k in N) / len(N), sum(k[1] for k in N) / len(N)
        l = max(.35, x * x + y * y)
        out.append((p[0] + x / l * d, p[1] + y / l * d))
    return out


def arch(u0, u1, zb, zs, rise=0, kind='point', n=7):
    """The outline of an opening, up its left side, over, and down its right."""
    h, m = (u1 - u0) / 2, (u0 + u1) / 2
    if not rise:
        return [(u0, zb), (u0, zs), (u1, zs), (u1, zb)]
    if kind == 'round':
        top = [(m - h * math.cos(math.pi * k / (2 * n)), zs + rise * math.sin(math.pi * k / (2 * n))) for k in range(2 * n + 1)]
    else:
        R = (h * h + rise * rise) / (2 * h)
        if R < h:                                                    # a low point: two halves of a flattened curve
            left = [(m - h * math.cos(t), zs + rise * (.86 * math.sin(t) + .14 * (1 - math.cos(t)))) for t in (math.pi / 2 * k / n for k in range(n + 1))]
        else:
            e = math.asin(min(1, rise / R))
            left = [(u0 + R - R * math.cos(e * k / n), zs + R * math.sin(e * k / n)) for k in range(n + 1)]
        top = left + [(2 * m - u, z) for u, z in left[-2::-1]]
    return [(u0, zb)] + top + [(u1, zb)]


ORDERS = [(.30, 0), (.30, .10), (.24, .16), (.19, .10), (.17, .22), (.10, .28), (.07, .22), (.05, .28), (0, .30), (0, .36)]
PLAIN = [(0, 0), (0, .34)]
HOOD = [(.42, 0), (.42, -.07), (.36, -.11), (.31, -.07), (.30, 0)]


def wall(H, W, u0, u1, z0, z1, holes, m='stone', w=0):
    """A stretch of wall with openings (outlines from `arch`, sorted along u)."""
    q = lambda a, b, c, d: H.face(m, W, [(a, w, c), (b, w, c), (b, w, d), (a, w, d)])
    at = u0
    for P in holes:
        a, b, zb = P[0][0], P[-1][0], P[0][1]
        q(at, a, z0, z1)
        if zb > z0:
            q(a, b, z0, zb)
        for (ua, za), (ub, z_) in zip(P[1:-1], P[2:-1]):
            if ub - ua > 1e-5:
                H.face(m, W, [(ua, w, za), (ub, w, z_), (ub, w, z1), (ua, w, z1)])
        at = b
    q(at, u1, z0, z1)


def opening(H, G, W, P, prof=PLAIN, frame='sash', mull=1, bars=(), hood=None, sill=True, w=0, glass='pane', m='ashlar', tall=None):
    """What stands in an opening: its moulded sides, the sill, the window with its bars, and the glass."""
    out = max(d for d, _ in prof)
    deep = prof[-1][1] + w
    H.mould(m, W, P, [(d, q + w) for d, q in prof], [j for j, (p, q) in enumerate(zip(prof, prof[1:])) if abs(p[0] - q[0]) < .001 or q[1] < p[1] - .01] if len(prof) > 3 else ())
    a, b, zb = P[0][0], P[-1][0], P[0][1]
    H.face('wet', W, [(a - out, w, zb), (b + out, w, zb), (b, deep, zb + .02), (a, deep, zb + .02)])
    if sill:
        H.box('ashlar', (a - out - .06, w - .09, zb - .16), (b + out + .06, w + .02, zb), W, skip=(4, 1))
        H.box('wet', (a - out - .06, w - .095, zb - .015), (b + out + .06, w + .03, zb + .012), W, skip=(4, 0))
    if hood:
        zs = P[1][1]
        H.mould('ashlar', W, [(a, zs - .05)] + P[1:-1] + [(b, zs - .05)], [(d, q + w) for d, q in hood])
        L = offset([(a, zs - .05)] + P[1:-1] + [(b, zs - .05)], hood[0][0])
        H.mould('wet', W, L, [(.012, w), (.012, w + hood[1][1]), (0, w + hood[1][1] - .002)])
    if frame:
        i = deep - .06
        H.mould(frame, W, P, [(0, i), (-.055, i), (-.055, i + .05)])
        H.box(frame, (a, i, zb), (b, i + .05, zb + .07), W, skip=(4, 0))
        zt = max(z for _, z in P)
        crown = lambda u: min(max((z0 + (z1 - z0) * (u - u0) / (u1 - u0)) for (u0, z0), (u1, z1) in zip(P[1:-1], P[2:-1]) if u1 - u0 > 1e-6 and u0 - 1e-6 <= u <= u1 + 1e-6), zt)
        for k in range(mull):
            c = a + (b - a) * (k + 1) / (mull + 1)
            H.box(frame, (c - .035, i - .01, zb), (c + .035, i + .05, crown(c)), W, skip=(0, 1, 4))
        for z in bars:
            t = .05 if z == bars[0] else .018
            H.box(frame, (a, i - (.016 if t > .03 else .004), z - t), (b, i + .045, z + t), W, skip=(4, 3, 5))
        if tall:                                                     # thin upright glazing bars
            for c in tall:
                H.box(frame, (c - .012, i, zb), (c + .012, i + .03, crown(c)), W, skip=(0, 1, 4))
        G.face(glass, W, [(u, i + .035, z) for u, z in P[::-1]])


# -- surfaces ----------------------------------------------------------------------------------------------------------------

def gloss(name, a):
    """Give a surface a roughness picture."""
    nt = MATS[name].node_tree
    t, c = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeSeparateColor')
    t.image = image(name + '-rough', a, data=True)
    nt.links.new(t.outputs['Color'], c.inputs['Color'])
    nt.links.new(c.outputs['Green'], nt.nodes['Principled BSDF'].inputs['Roughness'])


def surfaces():
    t, h, g = blocks('#644d42', '#8a6c5d', 12, 1, across=(5, 8), calm=.5)
    mat('stone', tex=t, height=h, depth=3, rough=.6, size=4)
    gloss('stone', g)
    t, h, g = blocks('#38302f', '#524644', 6, 2, across=(3, 6), calm=.6)
    mat('plinth', tex=t, height=h, depth=3, rough=.45, size=3.2)
    gloss('plinth', g * .8)
    t, h, g = blocks('#604f48', '#836d62', 10, 5, across=(5, 8), calm=.7)
    mat('stack', tex=t, height=h, depth=3, rough=.6, size=3)
    grain = .5 + (noise(512, 512, 16, 4, 4) - .5) * .28
    mat('ashlar', '#6b564a', .5, tex=grain, height=noise(512, 512, 40, 5, 3), depth=1, size=1.6)
    mat('shade', '#382d2b', .7, tex=grain, size=1.6)
    mat('step-edge', tex=np.clip(glints() * 1.75, 0, 1), rough=.2, size=(2.6, 2.6))
    mat('wet', tex=glints(), rough=.25, size=(2.6, 2.6))
    t, h = carving()
    mat('frieze', tex=t, height=h, depth=22, rough=.5, size=(2.3, 1.15))
    t, h = slates()
    mat('slate', tex=t, height=h, depth=3, rough=.32, size=3)
    mat('lead', '#55525f', .4, metal=.2)
    t, h, g = setts()
    mat('paving', tex=t, height=h, depth=1.0, rough=.2, size=4.8)
    MATS['paving'].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = 3.1
    gloss('paving', g)
    cut = grain.copy()                                                # kerb stones, .8 m long
    for k in (0, 256):
        cut[:, k:k + 3] *= .4
        cut[:, k + 3:k + 6] *= 1.15
    mat('kerb', '#4b484f', .35, tex=cut, height=noise(512, 512, 30, 7, 3), depth=2, size=1.6)
    mat('soil', '#1c1718', .8)
    mat('pipe', '#26232a', .4, metal=.3)
    mat('steel', '#2a2a32', .3, metal=.4)
    mat('steel-light', '#4c4b55', .3, metal=.4)
    mat('sash', '#54463f', .45)
    mat('timber', tex=wood('#26252b', '#424048', 512, 256, 8, 6)[0], rough=.3, size=(1.4, .7), coat=.3)
    mat('slats', tex=wood('#121217', '#24242b', 512, 256, 8, 6)[0], rough=.35, size=(1.4, .7))
    mat('pane', '#a7a3b4', .04, alpha=.10)
    mat('pane-dark', '#3c3e52', .06, alpha=.62)
    # inside
    mat('hall', tex=hall(), rough=.9, size=(8, 4), glow=.42)
    mat('plaster', '#c09a7c', .85, glow=.1)
    mat('room', tex=room(), rough=.8, size=(4.2, 2.6), glow=.6)
    mat('loft', '#5c5f78', .8, tex=.5 + (noise(512, 256, 5, 19, 3, (.4, 3)) - .5) * .5, size=(6, 3), glow=.85)
    mat('stacks', tex=stacks(), rough=.8, size=(6, 3), glow=.22)
    mat('ceiling', '#c6a68c', .8, glow=.2)
    mat('library-wall', tex=panels(), rough=.85, size=(3, 3), glow=.24)
    mat('library-ceiling', tex=grid(), rough=.8, size=(2.4, 2.4), glow=.30)
    mat('library-floor', '#8d7e76', .3, glow=.14)
    mat('dim', '#4a3c34', .7)
    mat('floor', '#8f7a6b', .3, glow=.10)
    mat('tube', '#ffeedd', glow=3)
    mat('lamp', '#ffd09a', glow=3.4)
    mat('flame', '#fff0d4', glow=12)
    mat('lit', '#ffdfbd', glow=.8)
    mat('violet', '#a48cf0', glow=3.2)
    mat('cafe', tex=cafe(), rough=.8, size=1, glow=1.1)
    # green and violet things
    mat('bark', tex=bark(), height=noise(512, 512, 12, 9, 4, (.4, 4)), depth=5, rough=.36, size=(.8, 1.6))
    mat('blossom', tex=blossoms(), rough=.8, size=1, glow=.24)
    mat('petal', '#8475a0', .5, glow=.10)
    mat('leaves', tex=np.clip(leaves() * np.array([1.3, 1.35, 1.25, 1], np.float32), 0, 1), rough=.4, size=1)
    # the sky, the street and the rain
    mat('sky', tex=clouds(), rough=1, glow=1.8, size=1)
    mat('road', '#3b3a42', .22, tex=grain, height=noise(512, 512, 40, 10, 3), depth=1, size=2)
    mat('render', '#857a80', .75, tex=.5 + (noise(512, 512, 5, 61, 4, (.6, 2)) - .5) * .3, size=3)
    mat('render-b', '#8f766a', .75, tex=.5 + (noise(512, 512, 5, 62, 4, (.6, 2)) - .5) * .3, size=3)
    mat('trim', '#9c908c', .92)
    mat('parlour', tex=parlour(), rough=.9, size=1, glow=1.0)
    mat('halo', tex=halo(), rough=1, size=1, glow=.9)
    mat('streaks', tex=streaks(), rough=.5, size=1, glow=.45)
    mat('splash', '#c4c1d0', .3, glow=.4)
    mat('letters', '#d8b27a', .35, metal=.6, glow=.3)


def blocks(dark, light, rows, seed, across=(5, 8), calm=1):
    """Coursed sandstone blocks, each its own tone, tooled and stained by rain. calm: how much they differ, and how plain the
    joints are to see. Here and there a worn edge has a chip out of it, or catches the wet light."""
    n, r = 1024, np.random.default_rng(seed)
    e = np.cumsum(r.uniform(.75, 1.3, rows))
    e = np.concatenate([[0], np.round(e / e[-1] * n)]).astype(int)
    tone, joint, tilt = np.zeros((n, n), np.float32), np.ones((n, n), np.float32), np.zeros((n, n), np.float32)
    lip = np.zeros((n, n), np.float32)
    hue = np.zeros((n, n), np.float32)
    x = np.arange(n)
    rag = (noise(n, n, 70, seed + 30, 2) - .5) * 7                    # edges knocked about
    for a, b in zip(e, e[1:]):
        k = int(r.integers(*across))
        c = np.cumsum(r.uniform(.6, 1.4, k))
        c = np.round(c / c[-1] * n).astype(int)
        s = int(r.integers(n))
        i = np.searchsorted(c, (x + s) % n, side='right') % k
        edge = np.minimum((x + s)[None] % n - np.concatenate([[0], c])[i], np.concatenate([[0], c])[i + 1] - (x + s) % n)
        y = np.arange(a, b)
        d = np.minimum(np.minimum(y - a, b - 1 - y)[:, None], edge)
        joint[a:b] = np.clip((d + rag[a:b] - 1.2) / 1.7, 0, 1)
        lip[a:b] = np.clip(1 - np.abs(np.broadcast_to((y - a)[:, None], d.shape) - 5) / 2, 0, 1) * (d > 3)
        tone[a:b] = r.uniform(-.24, .24, k)[i] * calm
        hue[a:b] = r.uniform(-1, 1, k)[i] * calm
        tilt[a:b] = r.uniform(-.3, .3, k)[i]
    fine, big = noise(n, n, 60, seed + 20, 3), noise(n, n, 5, seed + 21, 5)
    run = noise(n, n, 14, seed + 22, 4, (.5, 7))                     # rain runs down
    t = np.clip(.5 + tone + (fine - .5) * .45 + (big - .5) * .55 - (run - .5) * .5, 0, 1)
    pic = mix(dark, light, t)
    pic[..., 0] *= 1 + hue * .03
    pic[..., 2] *= 1 - hue * .035
    broken = np.clip((noise(n, n, 16, seed + 23, 3, (2, 1)) - .5) * 9, 0, 1)
    pic *= (1 - (1 - joint) * (.8 if calm == 1 else .30 + .5 * broken))[..., None]
    pic += (lip * np.clip((noise(n, n, 22, seed + 24, 3, (2.5, 1)) - .60) * 9, 0, 1))[..., None] * np.array([.15, .13, .13])
    chip = np.clip((noise(n, n, 60, seed + 25, 2, (2.6, 1)) - .79) * 14, 0, 1)
    pic *= (1 - .4 * chip)[..., None]
    rough = np.clip(.62 - (run - .5) * .9 + (fine - .5) * .3, .22, .9)
    return np.clip(pic, 0, 1), joint * .8 + fine * .35 + tilt * .4, rough


def glints():
    """Where water stands on a ledge: the wet stone, with broken lights along it."""
    n = 1024
    g = noise(n, n, 34, 71, 3, (1, .2)) * .6 + noise(n, n, 7, 72, 3, (1, .1)) * .4
    t = np.clip((g - .47) * 9, 0, 1)
    return mix('#5d5254', '#bdb5bd', t * (.6 + .4 * noise(n, n, 90, 73, 2)))


def carving():
    """Two bands of leafwork in relief: a stem that wanders, curled leaves with deep holes between them, no two the same."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h, k = 1024, 512, 2
    W2, H2, r = w * k, h * k, random.Random(4)
    im = Image.new('L', (W2, H2), 0)
    d = ImageDraw.Draw(im)

    def dot(x, y, s, v):
        for ox in (-W2, 0, W2):
            d.ellipse([x + ox - s, y - s, x + ox + s, y + s], fill=int(v))

    def leaf(x, y, a, ln, curl, v):                                   # a rib that curls, with lobes on both sides, hollow along the middle
        for side in (-1, 0, 1):
            for q in range(4 if side else 1):
                b, u = a, 0
                px, py = x, y
                n = 16
                for i in range(n):
                    t = i / (n - 1)
                    b += curl / n
                    px, py = px + math.cos(b) * ln / n, py + math.sin(b) * ln / n
                    if side and abs(t - (.15 + .25 * q)) < .5 / n:
                        c, e = b + side * .95, ln * .34 * (1 - .15 * q)
                        for m in range(8):
                            f = m / 7
                            dot(px + math.cos(c - side * f * .8) * e * f, py + math.sin(c - side * f * .8) * e * f, ln * .085 * math.sin(math.pi * (.2 + .75 * f)) + 1, v * (.75 + .25 * f))
                    if not side:
                        dot(px, py, ln * .06 * (1.2 - t) + 1.5, v)
    for row in (0, 1):
        for sub in (0, 1):
            cy, H = H2 * (.125 + .25 * sub + .5 * row), H2 * .25
            ph, at = r.uniform(0, 6), 0
            wave = lambda x: cy + math.sin(x / W2 * math.tau * 5 + ph) * H * .22
            while at < W2:                                            # leaves behind, then the stem, then curls in front
                leaf(at, cy + r.uniform(-.38, .38) * H, r.uniform(0, 6.28), H * r.uniform(.35, .55), r.uniform(-2, 2), r.uniform(95, 140))
                at += r.uniform(20, 34)
            for x in range(0, W2, 5):
                dot(x, wave(x), 6, 175)
            at = 0
            while at < W2:
                s = r.choice((-1, 1))
                leaf(at, wave(at), s * r.uniform(.5, 1.5), H * r.uniform(.42, .72), s * r.uniform(1.2, 3.4), r.uniform(180, 250))
                if r.random() < .4:
                    x, y = at + r.uniform(-10, 40), cy - s * H * r.uniform(.15, .3)
                    for q in range(6):
                        dot(x + math.cos(q * 1.047) * 11, y + math.sin(q * 1.047) * 11, 7, 235)
                at += r.uniform(38, 74)
    for y in (0, H2 // 2, H2 - 1):
        d.rectangle([0, y - 9, W2, y + 9], fill=225)
    im = im.resize((w, h), Image.LANCZOS)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), np.float32) / 255
    soft = np.asarray(im.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255
    lit = np.roll(a, 2, 0) - np.roll(a, -2, 0)                        # what rain and a little sky light do to its upper edges
    t = np.clip(.16 + a * .72 + (a - soft) * .35 - lit * .35 + (noise(w, h, 50, 8, 2) - .5) * .12, 0, 1)
    pic = mix('#1b1412', '#957766', t)
    pic += (np.clip(-lit * 2.2 - .55, 0, 1) * np.clip((noise(w, h, 24, 9, 2) - .45) * 6, 0, 1))[..., None] * np.array([.24, .22, .23])
    return np.clip(pic, 0, 1), a


def slates():
    n, r = 1024, np.random.default_rng(6)
    X, Y = np.meshgrid(np.arange(n), np.arange(n))
    ny, nx = 16, 12
    j = Y * ny // n
    i = ((X + (j % 2) * n / nx / 2) * nx / n).astype(int) % nx
    fy, fx = Y * ny / n % 1, (X + (j % 2) * n / nx / 2) * nx / n % 1
    tone = r.uniform(.7, 1.2, (ny, nx))[j, i]
    line = np.clip(np.minimum(np.minimum(fx, 1 - fx) * 9, fy * 1000), 0, 1)
    lip = np.clip((fy - .86) * 7, 0, 1)
    c = mix('#45444c', '#74727b', noise(n, n, 20, 11, 4)) * (tone * (.55 + .45 * line) * (1 - .55 * lip))[..., None]
    c += (np.clip(1 - np.abs(fy - .80) * 24, 0, 1) * .22)[..., None]        # rain along the lower edge
    return np.clip(c, 0, 1), (1 - fy) * .0 + fy * .8 + .2 * line


def setts():
    """Worn flagstones of all shapes, about .7 x .5 m: a black joint round each, a worn edge that holds the light, chips and drops."""
    n, r = 2048, np.random.default_rng(8)
    X, Y = np.meshgrid(np.arange(n, dtype=np.float32), np.arange(n, dtype=np.float32))
    wob, wob2 = (noise(n, n, 14, 12, 3) - .5) * 34, (noise(n, n, 14, 13, 3) - .5) * 34
    ny, nx = 12, 8
    rise = np.concatenate([[0], np.cumsum(r.uniform(.8, 1.24, ny))])
    rise = rise / rise[-1] * n
    y = np.clip(Y + wob2 * np.sin(math.pi * Y / n).clip(0, .2) * 5, 0, n - 1)
    j = np.clip(np.searchsorted(rise, y.ravel(), side='right').reshape(n, n) - 1, 0, ny - 1)
    high = (rise[1:] - rise[:-1])[j]
    fy = (y - rise[j]) / high
    cuts = np.stack([np.cumsum(q) / q.sum() for q in r.uniform(.62, 1.45, (ny, nx))])         # every course has its own lengths
    lean = r.uniform(-50, 50, (ny, 1))[j[:, :1], 0] + (noise(n, n, 8, 17, 1) - .5) * 90       # no joint quite square
    x = ((X + wob + (fy - .5) * lean + r.uniform(0, n, ny)[j]) % n) / n
    i = np.zeros((n, n), int)
    for k in range(nx - 1):
        i += x > cuts[j, k]
    left = np.where(i > 0, cuts[j, np.maximum(i - 1, 0)], 0)
    fx = (x - left) / (cuts[j, i] - left)
    dx, dy = np.minimum(x - left, cuts[j, i] - x) * n, np.minimum(fy, 1 - fy) * high
    c = 26                                                             # rounded corners
    d = np.where((dx < c) & (dy < c), c - np.hypot(c - dx, c - dy), np.minimum(dx, dy)) + (noise(n, n, 60, 19, 2) - .5) * 9
    joint = np.clip((d - 6 - r.uniform(0, 4, (ny, nx))[j, i]) / 3, 0, 1)
    rim = np.clip(1 - np.abs(d - 16) / 4.5, 0, 1) * np.clip((noise(n, n, 22, 18, 3) - .40) * 5, 0, 1)
    tone, warm = r.uniform(.5, 1.42, (ny, nx))[j, i], r.uniform(0, 1, (ny, nx))[j, i]
    pic = mix('#312e34', '#40383a', warm) * (tone * (.7 + .6 * noise(n, n, 60, 14, 4)))[..., None]
    lines = np.clip(1 - np.abs(noise(n, n, 9, 24, 4) - .5) * 60, 0, 1) * np.clip((noise(n, n, 7, 25, 2) - .55) * 7, 0, 1)      # cracks
    pic *= (1 - .55 * lines)[..., None]
    pic = pic * (.10 + .90 * joint)[..., None] + (rim * joint)[..., None] * np.array([.40, .375, .40])
    drop = np.clip((noise(n, n, 200, 26, 1) - .955) * 40, 0, 1)
    pic += (drop * joint)[..., None] * np.array([.30, .29, .33])
    dome = np.clip(d / 24, 0, 1) ** .7
    tx, ty = r.normal(0, 1, (ny, nx))[j, i], r.normal(0, 1, (ny, nx))[j, i]
    ht = dome * 3.0 + (fx - .5) * tx * 5 + (fy - .5) * ty * 3.4 + noise(n, n, 34, 15, 3) * 3.0 + noise(n, n, 120, 27, 2) * 1.6
    dull = (r.random((ny, nx)) < .28) * r.uniform(.18, .32, (ny, nx))   # some stones hardly mirror: that breaks up the lights
    rough = np.clip(.10 + r.uniform(-.04, .07, (ny, nx))[j, i] + dull[j, i] + (noise(n, n, 14, 16, 4) - .5) * .30 + (1 - joint) * .6, .07, .85)
    f = lambda a: a.reshape(n // 2, 2, n // 2, 2, *a.shape[2:]).mean((1, 3))
    return np.clip(f(pic), 0, 1), f(ht), f(rough)


def hall():
    """A lit cloister wall seen through the windows: pointed doors, panels, lamps' glow."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h, r = 1024, 512, random.Random(5)
    im = Image.new('RGB', (w, h), '#b8906c')
    d = ImageDraw.Draw(im)
    for y in range(0, h, 30):
        d.line([0, y, w, y], fill='#a98d76', width=1)
        for x in range((y // 30 % 2) * 32, w, 64):
            d.line([x, y, x, y + 30], fill='#ab8f78', width=1)
    d.rectangle([0, 360, w, h], fill='#75604f')
    for x in range(0, w, 42):
        d.rectangle([x + 5, 372, x + 36, 500], outline='#5f4434', width=2)
    d.rectangle([0, 354, w, 362], fill='#d6bba0')
    for cx, kind in ((130, 0), (386, 1), (640, 0), (896, 2)):
        pts = [(cx - 62, h)] + [(cx - 62 + k * 62 / 8, 190 - math.sin(k / 8 * math.pi / 2) * 90) for k in range(9)] + [(cx + k * 62 / 8, 190 - math.cos(k / 8 * math.pi / 2) * 90) for k in range(9)] + [(cx + 62, h)]
        d.polygon(pts, fill='#8d6b50', outline='#e8c69c')
        q = [(cx + (x - cx) * .8, h - (h - y) * .95) for x, y in pts]
        d.polygon(q, fill=('#3a2c2a', '#e8cfb2', '#4a3730')[kind])
        if kind == 1:
            d.line([cx, 110, cx, h], fill='#a98462', width=5)
            d.line([cx - 50, 230, cx + 50, 230], fill='#a98462', width=5)
    for cx in (258, 768):
        d.rectangle([cx - 38, 190, cx + 38, 290], fill='#5a4438', outline='#d9b685', width=5)
        d.rectangle([cx - 28, 200, cx + 28, 280], fill='#77675c')
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    g = sum(np.exp(-(((X - c + o) / 120) ** 2 + ((Y - 90) / 170) ** 2)) for c in (0, 258, 514, 768) for o in (0, -w))
    a = a * (.62 + .75 * g)[..., None]
    return np.clip(a + (a.mean(2, keepdims=True) - a) * .22, 0, 1)


def room():
    """Dark study rooms behind the upper windows: curtains, a desk lamp here and there."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h = 512, 320
    im = Image.new('RGB', (w, h), '#32313b')
    d = ImageDraw.Draw(im)
    for x in range(0, w, 9):
        c = 56 + (x * 7 % 23)
        if (x // 90) % 3 != 1:
            d.rectangle([x, 0, x + 8, h], fill=(c + 2, c + 2, c + 12))
    for x, y in ((130, 200), (400, 210)):
        d.ellipse([x - 18, y - 10, x + 18, y + 12], fill='#d9b48c')
    d.rectangle([90, 230, 190, h], fill='#1b1a22')
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)), np.float32) / 255
    return a


def books(d, r, x0, x1, y0, y1, dim=1):
    x = x0
    while x < x1 - 3:
        b = r.randint(3, 8)
        t = r.uniform(.68, .97)
        c = r.choice([(150, 92, 66), (96, 72, 66), (178, 140, 100), (84, 86, 104), (118, 58, 50), (196, 170, 136), (74, 80, 74), (132, 112, 96)])
        c = tuple(int(p * .5 + q * .5) for p, q in zip(c, (138, 112, 94)))
        if r.random() > .07:
            d.rectangle([x, y1 - (y1 - y0) * t, min(x + b, x1) - 1, y1], fill=tuple(int(q * dim * r.uniform(.8, 1.1)) for q in c))
        x += b


def panels():
    """The library's inner walls: pale boards with dark joints, tall dark cases let into them."""
    n, r = 512, np.random.default_rng(31)
    a = mix('#8f7a6e', '#ab9486', noise(n, n, 4, 32, 3, (.4, 3)))
    x = 0
    while x < n - 20:
        w = int(r.choice([34, 52, 52, 70, 88]))
        a[:, x:x + 4] *= .42
        if r.random() < .4:                                           # a case, with rows of backs in it
            a[60:, x + 6:x + w - 4] = np.array(linear_free('#4a3d39'))
            for y in range(70, n - 30, 40):
                q = x + 9
                while q < min(x + w - 10, n - 6):
                    b = int(r.integers(3, 8))
                    a[y + int(r.integers(0, 10)):y + 34, q:q + b] = np.array(linear_free(r.choice(['#94705a', '#6a544c', '#b59a7e', '#5d5c68', '#7d4f45'])))
                    q += b + 1
        x += w
    a[238:246] *= .5
    return np.clip(a, 0, 1)


def grid():
    """A ceiling of square panels in a dark grid, a few with a slot for air."""
    n, r = 512, np.random.default_rng(33)
    k = n // 4
    Y, X = np.mgrid[0:n, 0:n]
    a = mix('#ab9688', '#bfa99a', noise(n, n, 3, 34, 3)) * r.uniform(.86, 1.08, (4, 4))[Y // k, X // k][..., None]
    a[(X % k < 5) | (Y % k < 5)] *= .5
    for i, j in ((0, 2), (2, 1), (3, 3)):
        for q in range(30, 100, 14):
            a[i * k + q:i * k + q + 5, j * k + 24:j * k + 104] *= .55
    return np.clip(a, 0, 1)


def stacks():
    """Book stacks under strip light, 6 x 3 m."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h, r = 1024, 512, random.Random(6)
    im = Image.new('RGB', (w, h), '#d9bfa6')
    d = ImageDraw.Draw(im)
    for k in range(6):
        x = 14 + k * 170
        if k in (2, 5):                                              # a gap: the way between, with more shelves behind
            d.rectangle([x, 60, x + 150, h], fill='#b2977f')
            for q in range(5):
                books(d, r, x + 12, x + 138, 90 + q * 78, 150 + q * 78, .85)
            continue
        d.rectangle([x, 40, x + 156, h], fill='#8a7362')
        for q in range(6):
            books(d, r, x + 6, x + 150, 48 + q * 76, 110 + q * 76)
            d.rectangle([x, 111 + q * 76, x + 156, 117 + q * 76], fill='#8f725a')
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), np.float32) / 255
    return np.clip(a * np.linspace(1.15, .75, h)[:, None, None], 0, 1)


def cafe():
    """The cafe behind its glass: counter, shelves, chalkboard, lamps."""
    from PIL import Image, ImageDraw, ImageFilter
    w, h, r = 1024, 384, random.Random(8)
    im = Image.new('RGB', (w, h), '#9c7452')
    d = ImageDraw.Draw(im)
    for x in range(0, w, 30):
        d.line([x, 0, x, h], fill='#8a6446', width=2)
    d.rectangle([90, 40, 420, 150], fill='#26282a', outline='#6b4b34', width=6)
    for q in range(6):
        for s in (110, 270):
            x = s
            while x < s + 120 - r.randint(0, 30):
                b = r.randint(6, 20)
                d.line([x, 60 + q * 14, x + b, 60 + q * 14], fill='#d8d0c0', width=2)
                x += b + 6
    for y in (70, 130, 190):
        d.rectangle([520, y, 930, y + 7], fill='#4c3527')
        for x in range(530, 920, 22):
            c = r.choice(['#e8d8c0', '#b7673f', '#6b7a70', '#f0e6d8', '#3c302c'])
            t = r.randint(16, 40)
            d.rectangle([x, y - t, x + 14, y], fill=c)
    d.rectangle([0, 250, w, h], fill='#4a3226')
    d.rectangle([0, 240, w, 254], fill='#caa27a')
    d.rectangle([600, 190, 760, 246], fill='#8f8f96')
    d.rectangle([200, 180, 420, 244], fill='#e9cfa6', outline='#5c4334', width=4)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255
    X, Y = np.meshgrid(np.arange(w), np.arange(h))
    g = sum(np.exp(-(((X - c) / 130) ** 2 + ((Y - 110) / 150) ** 2)) for c in (140, 400, 660, 900))
    return np.clip(a * (.6 + .8 * g)[..., None], 0, 1)


def bark():
    n = noise(512, 512, 14, 17, 4, (.35, 5))
    f = noise(512, 512, 40, 18, 3, (.5, 3))
    a = mix('#141216', '#443b3a', np.clip((n - .36) * 2.6 + (f - .5) * .7, 0, 1) ** 1.4)
    a += (np.clip((n - .66) * 5, 0, 1) * .10)[..., None]
    q = noise(512, 512, 5, 19, 3, (.6, 5))                            # water that runs down in threads and holds the light
    thread = np.clip(1 - np.abs(q - .52) * 42, 0, 1) * np.clip((noise(512, 512, 9, 20, 3, (1, 2)) - .5) * 9, 0, 1)
    a += thread[..., None] * np.array([.40, .38, .42])
    return np.clip(a, 0, 1)


def blossoms():
    """Four loose sprays of lilac petals on thin black twigs, cut out: few, large and pointed, each with its own tone."""
    from PIL import Image, ImageDraw
    n, r = 2048, random.Random(12)
    big = Image.new('RGBA', (n, n), (82, 68, 112, 0))
    d = ImageDraw.Draw(big)
    c = n // 2
    for q in range(4):
        ox, oy = q % 2 * c + c / 2, q // 2 * c + c / 2
        tips = []
        for k in range(7):                                            # twigs that fork and end in the open
            a, t = k * .9 + r.uniform(-.4, .4), c * r.uniform(.24, .40)
            sx, sy = ox + r.uniform(-70, 70), oy + r.uniform(-70, 70)
            mx, my = sx + math.cos(a) * t * .55, sy + math.sin(a) * t * .55
            d.line([ox, oy, sx, sy, mx, my], fill=(24, 19, 25, 255), width=12)
            tips.append((mx, my, a))
            for _ in range(2):
                b = a + r.uniform(-.9, .9)
                ex, ey = mx + math.cos(b) * t * .45, my + math.sin(b) * t * .45
                d.line([mx, my, ex, ey], fill=(28, 23, 29, 255), width=8)
                tips.append((ex, ey, b))
        r.shuffle(tips)
        for i, (x, y, b) in enumerate(tips):
            f, a0 = i / len(tips), r.uniform(0, 6.28)
            for k in range(r.randint(2, 4)):                          # a tuft: two to four petals that lean outwards
                a = a0 + k * 1.7 + r.uniform(-.5, .5)
                ln, wd = r.uniform(105, 165), r.uniform(36, 58)
                while max(abs(x + math.cos(a) * ln - ox), abs(y + math.sin(a) * ln - oy)) > c / 2 - 8 and ln > 30:
                    ln *= .85
                v = (.60 + .36 * f) * r.uniform(.8, 1.2)
                base = r.choice([(124, 106, 139), (131, 113, 145), (116, 99, 130), (140, 121, 151)])
                P = [(x + math.cos(a) * ln * u - math.sin(a) * wd * o, y + math.sin(a) * ln * u + math.cos(a) * wd * o) for u, o in ((0, .12), (.3, .75), (.62, 1), (.86, .55), (1, 0), (.86, -.55), (.62, -1), (.3, -.75), (0, -.12))]
                d.polygon(P, fill=tuple(min(255, int(z * v)) for z in base) + (255,), outline=tuple(int(z * v * .5) for z in base) + (255,), width=6)
    return np.asarray(big.resize((n // 2, n // 2), Image.LANCZOS), np.float32) / 255


def halo():
    """The glow round a lamp in the rain."""
    y, x = np.mgrid[-1:1:128j, -1:1:128j]
    q = np.clip(1 - np.hypot(x, y), 0, 1)
    a = np.empty((128, 128, 4), np.float32)
    a[..., :3] = linear_free('#ffbf80')
    a[..., 3] = q ** 2.4 * .28 + q ** 9 * .4
    return a


def parlour():
    """Four rooms seen through the terraces' windows, side by side: lamps, curtains, a picture, one with only a hall light on."""
    from PIL import Image, ImageDraw, ImageFilter
    c, h, r = 256, 384, random.Random(33)
    im = Image.new('RGB', (c * 4, h))
    d = ImageDraw.Draw(im)
    for k, (wall_, low) in enumerate((('#a37a58', '#5e4232'), ('#8f6a50', '#4a3630'), ('#b08a62', '#6a4c38'), ('#4a3e44', '#2a2530'))):
        x = k * c
        d.rectangle([x, 0, x + c, h], fill=wall_)
        d.rectangle([x, h * .72, x + c, h], fill=low)
        if k == 0:
            d.rectangle([x + 84, 96, x + 168, 150], fill='#4a3830', outline='#c79a68', width=4)
        elif k == 1:                                                  # a bookcase
            for q in range(5):
                d.rectangle([x + 120, 60 + q * 44, x + 226, 98 + q * 44], fill=r.choice(['#6b4634', '#54403a', '#7a5a40']))
        elif k == 2:                                                  # a hanging lamp, and a blind half down
            d.line([x + 128, 0, x + 128, 120], fill='#3a2c2a', width=3)
            d.ellipse([x + 100, 112, x + 156, 150], fill='#ffe9c4')
        lx = x + r.choice([70, 186])
        d.rectangle([lx - 3, 190, lx + 3, 300], fill='#2c211f')
        d.polygon([(lx - 18, 160), (lx + 18, 160), (lx + 30, 198), (lx - 30, 198)], fill='#ffe3b4' if k < 3 else '#6a5648')
        d.rounded_rectangle([x + 60, 270, x + 200, 370], 16, fill='#3c2c2c')
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32) / 255
    X, Y = np.meshgrid(np.arange(c * 4), np.arange(h))
    a = a * (.7 + .5 * np.exp(-((Y - 170) / 130.) ** 2))[..., None]
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    for k in range(4):                                                # curtains at both sides
        for i in range(8):
            for u in (k * c + i * 7, k * c + c - 7 - i * 7):
                v = .55 + .45 * (i % 2) + r.uniform(-.1, .1)
                d.rectangle([u, 0, u + 6, h], fill=tuple(int(z * v * (1 if k < 3 else .45)) for z in (150, 112, 84)))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255


def leaves():
    """Four tufts of long wet leaves, cut out."""
    from PIL import Image, ImageDraw
    n, r = 1024, random.Random(13)
    im = Image.new('RGBA', (n, n), (40, 46, 42, 0))
    d = ImageDraw.Draw(im)
    c = n // 2
    for q in range(4):
        ox, oy = q % 2 * c, q // 2 * c
        for k in range(130):
            a = -math.pi / 2 + r.uniform(-1.6, 1.6)
            x, y = ox + c / 2 + r.uniform(-c * .28, c * .28), oy + c - 20 - r.uniform(0, c * .72) * (k > 14)
            ln, b = c * r.uniform(.12, .26), r.uniform(9, 17)
            ex, ey = x + math.cos(a) * ln, y + math.sin(a) * ln
            ex, ey = min(max(ex, ox + 8), ox + c - 8), max(ey, oy + 8)
            mx, my, nx, ny = (x + ex) / 2, (y + ey) / 2, -math.sin(a) * b, math.cos(a) * b
            v = .55 + .6 * k / 130 + r.uniform(-.12, .12)
            g = r.choice([(68, 76, 60), (60, 70, 58), (82, 86, 66), (52, 60, 56)])
            d.polygon([(x, y), (mx + nx, my + ny), (ex, ey), (mx - nx, my - ny)], fill=tuple(int(z * v) for z in g) + (255,))
            if r.random() < .4:
                d.line([mx + nx * .6, my + ny * .6, ex, ey], fill=(128, 134, 130, 255), width=3)
    return np.asarray(im, np.float32) / 255


def clouds():
    """The rainy evening all round: x is the compass, y the height."""
    w, h = 2048, 1024
    n = noise(w, h, 6, 21, 6, (1.3, .8)) * .75 + noise(w, h, 3, 22, 4) * .25
    t = np.clip((n - .36) * 3.2, 0, 1)
    a = mix('#514f5a', '#797785', t)
    low = np.clip(1 - np.linspace(1, 0, h) * 2.2, 0, 1)[:, None, None]
    return np.clip(a * (.33 + 1.15 * np.minimum(low, .66) ** 1.5), 0, 1)


def streaks():
    """Falling rain: thin bright threads, a little aslant, that repeat every way."""
    from PIL import Image, ImageDraw, ImageFilter
    n, r = 1024, random.Random(14)
    im = Image.new('L', (n, n))
    d = ImageDraw.Draw(im)
    for _ in range(420):
        x, y, ln, v = r.uniform(0, n), r.uniform(0, n), r.choice([6, 9, 14, 30, 70]) * r.uniform(.7, 1.3), r.randint(16, 76)
        for ox in (-n, 0, n):
            for oy in (-n, 0, n):
                d.line([x + ox, y + oy, x + ox - ln * .10, y + oy + ln], fill=v, width=1)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(.5)), np.float32) / 255
    out = np.empty((n, n, 4), np.float32)
    out[..., :3] = linear_free('#b9b8cc')
    out[..., 3] = np.clip(a * 1.0, 0, 1)
    return out


# -- the stone wings ------------------------------------------------------------------------------------------------------------

def crown(H, W, u0, u1, ends=False):
    """The carved band under the parapet, with its mouldings and the coping, as on every wing."""
    H.string(W, u0, u1, 10.72, .34, .20, ends=ends, m='ashlar')
    H.box('shade', (u0, -.05, 10.56), (u1, 0, 10.72), W, skip=(4, 1))
    H.face('frieze', W, [(u0, -.05, 11.06), (u1, -.05, 11.06), (u1, -.05, 12.0), (u0, -.05, 12.0)], [(u / 4.2, v) for u, v in ((u0, .5), (u1, .5), (u1, 1), (u0, 1))])
    H.string(W, u0, u1, 11.98, .18, .22, ends=ends)
    H.box('ashlar', (u0, 0, 12.0), (u1, .35, TOP), W, skip=(0, 2))


def plinth(H, W, u0, u1, holes=()):
    at = u0
    for a, b in [*holes, (u1, u1)]:
        if a > at:
            H.box('plinth', (at, -.16, 0), (a, .0, .62), W, skip=(0, 4))
            H.box('wet', (at, -.17, .62), (a, .0, .65), W, skip=(0, 4))
            H.string(W, at, a, .98, .10, .10, m='plinth')
        at = b


def carved_head(H, W, u0, u1, z0, z1):
    """A panel of carving over a window, framed."""
    H.face('frieze', W, [(u0, -.012, z0), (u1, -.012, z0), (u1, -.012, z1), (u0, -.012, z1)], [(u / 2.3, z / 1.15) for u, z in ((u0, z0), (u1, z0), (u1, z1), (u0, z1))])
    H.box('ashlar', (u0 - .1, -.05, z0), (u0, .01, z1 + .06), W, skip=(4, 0))
    H.box('ashlar', (u1, -.05, z0), (u1 + .1, .01, z1 + .06), W, skip=(4, 0))
    H.box('ashlar', (u0, -.05, z1), (u1, .01, z1 + .06), W, skip=(4, 3, 5))


def upper(H, G, W, a, b, z1=8.9, head=9.7, hood=10.0):
    """An upper window: two lights and a transom, a carved panel over it and a hood on top."""
    P = arch(a, b, 7.02, z1)
    m = (a + b) / 2
    opening(H, G, W, P, [(.10, 0), (.10, .06), (.05, .12), (0, .12), (0, .3)], mull=1, bars=(z1 - .65,), sill=False, glass='pane-dark', tall=((a + m) / 2, (b + m) / 2))
    if head:
        carved_head(H, W, a - .06, b + .06, z1 + .08, head)
    if hood:
        H.string(W, a - .22, b + .22, hood - .12, .2, .16)
    return offset(P, .10)


def pipe(H, W, u, z0=.65, z1=10.72):
    H.rod('pipe', W(u, -.12, z0), W(u, -.12, z1), 0.048, 8)
    for z in (2.6, 5.0, 7.6, 10.2):
        if z0 < z < z1:
            H.box('pipe', (u - .1, -.2, z), (u + .1, 0, z + .07), W, skip=(4,))
    H.box('pipe', (u - .13, -.24, z1 - .3), (u + .13, 0, z1), W, skip=(4,))


def hole(P, prof):
    return offset(P, max(d for d, _ in prof))


def rooms(H, W, u0, u1, lit=(), deep=2.6):
    """What stands behind a wing's windows: a lit cloister below, dark rooms above. lit: stretches of the upper floor in use."""
    H.face('hall', W, [(u0, deep, 1.05), (u1, deep, 1.05), (u1, deep, 5.1), (u0, deep, 5.1)], [(u / 8, v) for u, v in ((u0, 0), (u1, 0), (u1, 1), (u0, 1))])
    H.face('ceiling', W, [(u0, .1, 5.1), (u0, deep, 5.1), (u1, deep, 5.1), (u1, .1, 5.1)])
    H.face('floor', W, [(u0, .1, 1.05), (u1, .1, 1.05), (u1, deep, 1.05), (u0, deep, 1.05)])
    for u in (u0, u1):
        q = [(u, .1, 1.05), (u, deep, 1.05), (u, deep, 5.1), (u, .1, 5.1)]
        H.face('plaster', W, q if u == u0 else q[::-1])
    n = max(1, round((u1 - u0) / 4))
    for k in range(n):                                               # lanterns
        c = W(u0 + (k + .5) * (u1 - u0) / n, deep * .55, 4.45)
        H.turned('lamp', c, [(.02, -.2), (.13, -.14), (.16, 0), (.12, .14), (.02, .18)], 8)
        H.rod('pipe', c + Vector((0, 0, .17)), c + Vector((0, 0, .65)), .012, 4)
    at = u0
    for a, b in [*lit, (u1, u1)]:
        if a > at:
            H.face('room', W, [(at, .75, 6.4), (a, .75, 6.4), (a, .75, 10.2), (at, .75, 10.2)])
        if b > a:
            H.face('hall', W, [(a, 1.5, 6.4), (b, 1.5, 6.4), (b, 1.5, 9.6), (a, 1.5, 9.6)], [(u / 8, v) for u, v in ((a, .2), (b, .2), (b, 1), (a, 1))])
            H.face('ceiling', W, [(a, .2, 9.4), (a, 1.5, 9.4), (b, 1.5, 9.4), (b, .2, 9.4)])
            H.face('plaster', W, [(a, .1, 6.4), (a, 1.5, 6.4), (a, 1.5, 9.6), (a, .1, 9.6)])
            H.face('plaster', W, [(b, 1.5, 6.4), (b, .1, 6.4), (b, .1, 9.6), (b, 1.5, 9.6)])
        at = b


def ground_window(H, G, W, a, b, zb=1.6, zs=3.7, rise=.62, orders=ORDERS, **k):
    P = arch(a, b, zb, zs, rise)
    opening(H, G, W, P, orders, hood=[(d + orders[0][0] - .30, q) for d, q in HOOD], bars=(zs - .1, zb + .72, zb + 1.4), tall=(a + (b - a) * .25, a + (b - a) * .75), **k)
    return hole(P, orders)


SLIM = [(.16, 0), (.16, .08), (.10, .13), (.07, .10), (.05, .16), (0, .18), (0, .24)]


def column(H, W, u, z0, z1, r=.085, w=.04):
    c = W(u, w, 0)
    H.turned('ashlar', c, [(r * 1.7, z0), (r * 1.7, z0 + .1), (r * 1.25, z0 + .2), (r, z0 + .24)], 10)
    H.turned('ashlar', c, [(r, z0 + .24), (r, z1 - .30)], 10)
    H.turned('shade', c, [(r, z1 - .30), (r * 1.3, z1 - .28), (r * 1.3, z1 - .24), (r * 1.05, z1 - .22)], 10)
    H.turned('ashlar', c, [(r * 1.05, z1 - .22), (r * 1.7, z1 - .08)], 10)
    H.turned('shade', c, [(r * 1.7, z1 - .08), (r * 1.7, z1 - .05)], 10)
    H.turned('ashlar', c, [(r * 1.7, z1 - .05), (r * 2.0, z1 - .04), (r * 2.0, z1), (0, z1)], 10)


def bay(H, G, W, u):
    """A made-up bay, 7 m wide, for the walls the painting does not show: a window, a pair, and two windows above."""
    low = [ground_window(H, G, W, u + .9, u + 1.8), ground_window(H, G, W, u + 3.7, u + 4.75, orders=SLIM, sill=False), ground_window(H, G, W, u + 5.15, u + 6.2, orders=SLIM, sill=False)]
    H.box('ashlar', (u + 3.48, -.09, 1.44), (u + 6.42, .02, 1.6), W, skip=(4,))
    H.box('wet', (u + 3.48, -.095, 1.585), (u + 6.42, .03, 1.607), W, skip=(4, 0))
    column(H, W, u + 4.95, 1.6, 3.75)
    up = [upper(H, G, W, u + .85, u + 1.9), upper(H, G, W, u + 4.4, u + 5.5)]
    return low, up


def wing(H, G, W, u0, u1, low, up, holes=(), strings=(5.68, 6.78), top=True):
    wall(H, W, u0, u1, 0, 5.7, sorted(low, key=lambda P: P[0][0]))
    wall(H, W, u0, u1, 5.7, 10.75, sorted(up, key=lambda P: P[0][0]))
    plinth(H, W, u0, u1, holes)
    for z in strings:
        H.string(W, u0, u1, z, .17, .12)
    if top:
        crown(H, W, u0, u1)


def west_wing():
    H, G = Heap(), Heap()
    W = WEST
    # left of the porch, as painted: a window, a pair, and taller lights above
    pu0, pu1 = 6.45, 12.16
    low, up = [], []
    a = arch(1.50, 2.38, 2.0, 3.45, .70)
    opening(H, G, W, a, ORDERS, hood=HOOD, bars=(3.42,), frame='sash')
    b, c = arch(3.27, 4.42, 1.95, 3.60, .76), arch(4.66, 5.60, 1.95, 3.60, .72)
    for P in (b, c):
        opening(H, G, W, P, [(.12, 0), (.12, .08), (.07, .13), (.05, .10), (.03, .2), (0, .26), (0, .34)], hood=[(d - .18, q - (.006 if P is c else 0)) for d, q in HOOD], sill=False, bars=(3.3,) if P is c else (3.2,))
    column(H, W, 4.54, 1.95, 3.66, .075)
    H.box('ashlar', (3.08, -.09, 1.79), (5.78, .02, 1.95), W, skip=(4,))
    H.box('wet', (3.08, -.095, 1.935), (5.78, .03, 1.955), W, skip=(4, 0))
    d = arch(-1.05, -.05, 2.0, 3.45, .70)
    opening(H, G, W, d, ORDERS, hood=HOOD, bars=(3.42,))
    low += [hole(a, ORDERS), offset(b, .12), offset(c, .12), hole(d, ORDERS)]
    for u0, u1, z in ((1.30, 2.16, 9.0), (3.08, 3.62, 9.0), (4.78, 5.28, 9.3), (-.75, .05, 9.0)):
        up.append(upper(H, G, W, u0, u1, z, None, None))
        carved_head(H, W, u0 - .08, u1 + .08, z + .1, 9.72)
    L0 = -2.6
    wall(H, W, L0, pu0, 0, 5.2, sorted(low, key=lambda P: P[0][0]))
    wall(H, W, L0, pu0, 5.2, TOP, sorted(up, key=lambda P: P[0][0]))
    plinth(H, W, L0, pu0)
    H.string(W, L0, pu0, 1.70, .16, .10)
    for z in (5.12, 5.76, 6.76):
        H.string(W, L0, pu0, z, .16, .12)
    H.string(W, L0, pu0, 9.95, .24, .20)
    H.string(W, L0, pu0, 11.98, .18, .22)
    H.box('ashlar', (L0, 0, 12.0), (pu0, .35, TOP), W, skip=(0, 2))
    # south of that: two more bays the painter had at his left hand
    low, up = [], []
    for u in (-17.6, -10.2):
        p, q = bay(H, G, W, u)
        low += p
        up += q
    wing(H, G, W, SY - .4, L0, low, up)
    buttress(H, W, L0)
    buttress(H, W, -10.5)
    buttress(H, W, -18.0)
    # right of the porch: the window, the arcade, and the windows over it
    low, up = [], []
    w1 = arch(14.56, 15.36, 1.62, 3.55, .66)
    opening(H, G, W, w1, SLIM, hood=[(d - .14, q) for d, q in HOOD], bars=(3.5, 2.6), tall=(14.76, 15.16))
    H.face('frieze', W, [(14.2, -.01, 4.35), (15.75, -.01, 4.35), (15.75, -.01, 5.0), (14.2, -.01, 5.0)], [(q, z) for q, z in ((.1, .2), (.77, .2), (.77, .76), (.1, .76))])
    low.append(offset(w1, .16))
    for u0, u1 in ((16.40, 17.70), (18.42, 19.72), (21.0, 22.3), (23.3, 24.6)):
        P = arch(u0, u1, 1.62, 3.72, .74)
        opening(H, G, W, P, SLIM, hood=[(d - .14, q) for d, q in HOOD], bars=(3.62, 2.35, 3.0), mull=1, tall=(u0 + .33, u1 - .33), glass='pane')
        half, z_at = (u1 - u0) / 2, lambda u: max([z0 + (z1 - z0) * (u - a) / (b - a) for (a, z0), (b, z1) in zip(P[1:-1], P[2:-1]) if b - a > 1e-6 and a <= u <= b] or [0])
        for s in (1, -1):                                             # the arch again at half its width, on both sides of the middle
            arc = [(u + s * half, z) for u, z in P[1:-1] if (u - (u0 + half)) * s <= 1e-6]
            arc = [p for p in arc if z_at(p[0]) >= p[1] - .04]
            for p, q in zip(arc, arc[1:]):
                H.rod('ashlar', W(p[0], .20, p[1]), W(q[0], .20, q[1]), .035, 5)
        low.append(offset(P, .16))
        for u in (u0 - .1, u1 + .1):
            column(H, W, u, 1.62, 3.76, .07, -.03)
    H.box('ashlar', (17.95, -.05, 1.62), (18.17, .05, 3.72), W, skip=(4, 0))
    for u0, u1 in ((14.62, 15.62), (18.75, 19.75), (22.5, 23.5)):
        up.append(upper(H, G, W, u0, u1))
    wing(H, G, W, pu1, NY, low, up)
    for u, z in ((13.85, .65), (18.10, 5.86), (25.9, .65)):
        pipe(H, W, u, z)
    rooms(H, W, SY - .4, 6.8)
    rooms(H, W, 12.75, NY + 2.6)
    H.flush('west-wing')
    G.flush('west-glass')


def buttress(H, W, u, wide=.75, z1=9.4):
    for a, b, d in ((0, 3.6, .62), (3.6, 6.6, .45), (6.6, z1, .28)):
        H.box('stone', (u - wide / 2, -d, a), (u + wide / 2, 0, b), W, skip=(0, 1, 4))
        e = .45 if d == .62 else .28 if d == .45 else 0
        H.face('kerb', W, [(u - wide / 2, -d - .02, b), (u + wide / 2, -d - .02, b), (u + wide / 2, -e, b + .4), (u - wide / 2, -e, b + .4)])
        for s in (-1, 1):
            q = [(u + s * wide / 2, -d, b), (u + s * wide / 2, -e, b), (u + s * wide / 2, -e, b + .4)]
            H.face('stone', W, q if s > 0 else q[::-1])
    H.box('plinth', (u - wide / 2 - .08, -.72, 0), (u + wide / 2 + .08, -.0, .64), W, skip=(0, 4))


def porch():
    """The carved porch: a great arch on the quad, a vaulted lobby up five steps, and four lancets over it."""
    H, G = Heap(), Heap()
    W = PORCH
    u0, u1, fl = 6.45, 12.16, .84
    P = arch(7.30, 11.02, 0, 3.86, 1.34, 'round', 12)
    big = [(.24, 0), (.24, .10), (.17, .18), (.12, .10), (.10, .26), (.04, .32), (0, .28), (0, .55)]
    wall(H, W, u0, u1, 0, 6.05, [offset(P, .24)])
    H.mould('ashlar', W, P, big, (0, 2, 5))
    H.mould('ashlar', W, P[1:-1], [(.40, 0), (.40, -.10), (.33, -.14), (.25, -.08), (.24, 0)], (3,))
    H.mould('wet', W, offset(P[1:-1], .40), [(.012, 0), (.012, -.10), (0, -.102)])
    H.box('ashlar', (8.98, -.24, 5.16), (9.36, .1, 5.86), W, skip=(4,))                         # keystone
    H.box('frieze', (9.03, -.26, 5.24), (9.31, -.24, 5.78), W, skip=(4,))
    # carved corners over the arch
    for s in (-1, 1):
        m, q = 9.16, [p for p in offset(P[1:-1], .42)]
        half = [p for p in q if (p[0] - m) * s > .22]
        half = half if s < 0 else half[::-1]
        e = 7.0 if s < 0 else 11.32
        L = [(m + s * .22, -.012, 5.86), (e, -.012, 5.86), (e, -.012, half[0][1])] + [(u, -.012, z) for u, z in half]
        H.face('frieze', W, L if s < 0 else L[::-1], [((u - 6) / 2.3, z / 1.15) for u, _, z in (L if s < 0 else L[::-1])])
        H.box('ashlar', (e - .05, -.05, 3.9), (e + .05, .0, 5.9), W, skip=(4,))
    H.box('ashlar', (7.0, -.05, 5.86), (11.32, 0, 5.94), W, skip=(4,))
    # impost bands
    for a, b in ((u0, 7.06), (11.26, u1)):
        H.string(W, a, b, 3.72, .20, .10)
        H.box('plinth', (a - .04, -.12, 0), (b, 0, 1.0), W, skip=(0, 4))
        H.string(W, a - .04, b, 1.0, .12, .14, m='plinth')
    # the piers that run up both sides
    for a, b in ((u0 - .02, 6.98), (11.62, u1 + .02)):
        for z0, z1, d in ((1.1, 5.95, .10), (7.02, 10.75, .10), (11.05, 12.2, .12)):
            H.box('stone', (a, -d, z0), (b, 0, z1), W, skip=(0, 1, 4))
            H.box('ashlar', (a + .13, -d - .03, z0 + .3), (b - .13, -d, z1 - .3), W, skip=(4,))
        H.string(W, a - .06, b + .06, 5.96, .18, .24)
        H.box('frieze', (a, -.12, 6.14), (b, 0, 6.88), W, skip=(4, 0, 1))
        H.string(W, a - .06, b + .06, 6.86, .18, .26)
        H.string(W, a - .06, b + .06, 10.72, .34, .32)
        H.string(W, a - .06, b + .06, 12.18, .16, .26)
        H.box('ashlar', (a, 0, 12.18), (b, .5, 12.32), W, skip=(0,))
    # the first band of carving
    H.string(W, u0, u1, 5.93, .16, .16)
    H.face('frieze', W, [(u0, -.03, 6.09), (u1, -.03, 6.09), (u1, -.03, 6.9), (u0, -.03, 6.9)], [(u / 2.0, v) for u, v in ((u0, 0), (u1, 0), (u1, .92), (u0, .92))])
    H.string(W, u0, u1, 6.86, .16, .20)
    # lancets
    Q = [arch(a, b, 7.08, 8.86, .5) for a, b in ((7.22, 7.74), (8.06, 8.58), (8.90, 9.42), (9.86, 10.38))]
    OR = [(.12, 0), (.12, .08), (.06, .14), (.03, .1), (0, .2), (0, .36)]
    wall(H, W, u0, u1, 7.0, 10.75, [offset(q, .12) for q in Q])
    for i, q in enumerate(Q):
        opening(H, G, W, q, OR, mull=0 if i % 2 else 1, bars=(8.3, 7.7), sill=False, glass='pane')
        H.mould('ashlar', W, [(q[0][0], 8.8)] + q[1:-1] + [(q[-1][0], 8.8)], [(d - .16, w) for d, w in HOOD])
    for u in (7.05, 7.90, 8.74, 9.55, 9.72, 10.55):
        column(H, W, u, 7.08, 8.9, .065, -.06)
    H.face('frieze', W, [(6.98, -.02, 9.62), (11.62, -.02, 9.62), (11.62, -.02, 10.66), (6.98, -.02, 10.66)], [(u / 2.3, v) for u, v in ((6.98, 0), (11.62, 0), (11.62, 1), (6.98, 1))])
    H.box('ashlar', (6.98, -.06, 9.54), (11.62, .0, 9.62), W, skip=(4,))
    H.string(W, u0, u1, 10.72, .34, .22)
    H.face('frieze', W, [(u0, -.05, 11.06), (u1, -.05, 11.06), (u1, -.05, 12.1), (u0, -.05, 12.1)], [(u / 2.3 + .3, v) for u, v in ((u0, 0), (u1, 0), (u1, 1), (u0, 1))])
    H.string(W, u0, u1, 12.08, .18, .22)
    H.box('ashlar', (u0, 0, 12.1), (u1, 1.9, 12.26), W, skip=(0, 2))
    pipe(H, W, 11.50, 1.1, 10.72)
    # its two flanks
    for s, u in ((-1, u0), (1, u1)):
        F = Wall((WX + 1.5, u), (-1, 0), s)
        H.face('stone', F, [(0, 0, 0), (1.5, 0, 0), (1.5, 0, 12.2), (0, 0, 12.2)])
        H.box('plinth', (0, -.12, 0), (1.5, 0, 1.0), F, skip=(0, 4))
        for z, h, o in ((1.0, .12, .14), (3.72, .2, .1), (5.93, .16, .16), (6.86, .16, .2), (10.72, .34, .22), (12.08, .18, .22)):
            H.string(F, 0, 1.5, z, h, o)
        H.face('frieze', F, [(0, -.03, 6.09), (1.5, -.03, 6.09), (1.5, -.03, 6.9), (0, -.03, 6.9)], [(q / 2.0, v) for q, v in ((0, 0), (1.5, 0), (1.5, .92), (0, .92))])
        H.face('frieze', F, [(0, -.05, 11.06), (1.5, -.05, 11.06), (1.5, -.05, 12.1), (0, -.05, 12.1)], [(q / 2.3, v) for q, v in ((0, 0), (1.5, 0), (1.5, 1), (0, 1))])
    pipe(H, WEST, 6.25, .65, 10.1)
        # steps up into the arch, and the pedestals beside them
    n = 5
    for i in range(n):
        w0 = -1.62 + i * .30
        H.box('kerb', (6.42, w0, i * fl / n), (11.95, w0 + .32, (i + 1) * fl / n), W, skip=(0, 4))
        H.box('step-edge', (6.42, w0 - .012, (i + 1) * fl / n - .035), (11.95, w0 + .035, (i + 1) * fl / n + .004), W, skip=(0, 4))
    H.box('kerb', (6.42, -.12, fl - .1), (11.95, .02, fl), W, skip=(0, 4))
    H.box('kerb', (7.25, 0, fl - .1), (11.1, 1.05, fl), W, skip=(0, 4))
    for a, b in ((5.75, 6.42), (11.95, 12.62)):
        H.box('plinth', (a, -1.72, 0), (b, 0, .95), W, skip=(0,))
        H.box('kerb', (a - .06, -1.78, .95), (b + .06, 0, 1.07), W, skip=())
        H.box('step-edge', (a - .065, -1.785, 1.045), (b + .065, 0, 1.075), W, skip=(0, 4))
    # the lobby: floor, side walls, the wall with three arches, and a ribbed vault
    b0, b1, back = 7.05, 12.75, 2.5
    H.face('floor', W, [(7.3, 1.0, fl), (11.02, 1.0, fl), (b1, back, fl), (b0, back, fl)])
    H.face('stone', W, [(7.3, .55, 0), (b0, back, 0), (b0, back, 4.0), (7.3, .55, 4.0)])
    H.face('stone', W, [(b1, back, 0), (11.02, .55, 0), (11.02, .55, 4.0), (b1, back, 4.0)])
    m = 24
    f0 = [(9.16 - 1.86 * math.cos(math.pi * k / m), 3.86 + 1.34 * math.sin(math.pi * k / m)) for k in range(m + 1)]
    f1 = [((b0 + b1) / 2 - (b1 - b0) / 2 * math.cos(math.pi * k / m), 3.86 + 1.62 * math.sin(math.pi * k / m)) for k in range(m + 1)]
    pt = lambda k, t: (f0[k][0] + (f1[k][0] - f0[k][0]) * t, .55 + (back - .55) * t, f0[k][1] + (f1[k][1] - f0[k][1]) * t)
    for k in range(m):
        H.face('stone', W, [pt(k, 0), pt(k, 1), pt(k + 1, 1), pt(k + 1, 0)])
    for d in (1, -1):                                                 # crossing ribs
        path = [Vector(W(*pt(round(k if d > 0 else m - k), k / m))) for k in range(m + 1)]
        for p, q in zip(path, path[1:]):
            H.rod('ashlar', p, q, .06, 5)
    H.mould('ashlar', W, f1, [(0, back), (0, back - .16), (-.16, back - .16), (-.16, back)])
    A = [arch(8.72, 9.32, fl, 3.72, .72), arch(9.86, 11.62, fl, 3.86, 1.15), arch(11.88, 12.44, fl, 3.72, .72)]
    wall(H, W, b0, b1, 0, 5.6, A, w=back)
    for q in A:
        H.mould('ashlar', W, q, [(.17, back), (.17, back - .07), (.10, back - .11), (.08, back - .03), (.03, back - .06), (0, back - .01), (0, back + .3)], (0, 2))
    for u in (8.60, 9.44, 9.74, 11.74, 12.56):
        column(H, W, u, fl, 3.86, .10, back - .12)
    for a, b in ((b0, 8.5), (9.5, 9.7), (12.6, b1)):
        H.string(W, a, b, 3.70, .16, .10, w=back)
    for s, p, q in ((1, (7.3, .55), (b0, back)), (-1, (11.02, .55), (b1, back))):       # the band runs round the side walls
        P0, P1 = Vector((*p, 0)), Vector((*q, 0))
        d = (P1 - P0).normalized()
        o = Vector((d.y, -d.x, 0)) * s
        for z0, z1, t, m in ((3.62, 3.70, .05, 'shade'), (3.70, 3.86, .10, 'ashlar'), (fl, fl + .35, .06, 'plinth')):
            L = [tuple(c + Vector((0, 0, z))) for z in (z0, z1) for c in (P0 + o * t, P1 + o * t, P1, P0)]
            H.add(m, [W(*c) for c in L], BOX, flip=s < 0, local=L)
        for t in (.25, .6):
            c = P0.lerp(P1, t) + o * .08
            column(H, W, c.x, fl + .3, 3.64, .07, c.y)
    for u in (7.44, 10.88):
        column(H, W, u, .1, 3.86, .09, .42)
    # the middle arch holds the door, with a panel and a light over it
    i = back + .26
    dz = 3.08
    d0, d1 = 10.36, 11.10
    H.box('ashlar', (9.86, i, fl), (d0 - .06, i + .1, 3.86), W, skip=(0, 4))
    H.box('ashlar', (d1 + .06, i, fl), (11.62, i + .1, 3.86), W, skip=(0, 4))
    H.box('timber', (d0 - .06, i - .03, dz), (d1 + .06, i + .1, 3.84), W, skip=(4,))
    H.box('ashlar', (d0 - .14, i - .06, dz), (d1 + .14, i + .1, dz + .1), W, skip=(4,))
    H.box('ashlar', (9.86, i - .03, 3.80), (11.62, i + .1, 3.92), W, skip=(4,))
    T = arch(10.42, 11.04, 3.98, 4.25, .52)
    L = arch(9.86, 11.62, 3.86, 3.87, 1.15)
    wall(H, W, 9.86, 11.62, 3.86, 5.1, [T], w=i)
    H.face('lit', W, [(u, i + .08, z) for u, z in T[::-1]])
    H.box('timber', (10.72, i + .02, 3.92), (10.76, i + .06, 4.8), W)
    # beyond the side arches: the lit hall
    H.face('hall', W, [(7.0, back + 1.9, fl), (13, back + 1.9, fl), (13, back + 1.9, 5.2), (7.0, back + 1.9, 5.2)], [(q, v) for q, v in ((.12, 0), (.8, 0), (.8, 1), (.12, 1))])
    H.face('ceiling', W, [(7, back, 5.2), (7, back + 1.9, 5.2), (13, back + 1.9, 5.2), (13, back, 5.2)])
    H.face('floor', W, [(7, back, fl), (13, back, fl), (13, back + 1.9, fl), (7, back + 1.9, fl)])
    H.face('plaster', W, [(7.0, back, fl), (7.0, back + 1.9, fl), (7.0, back + 1.9, 5.2), (7.0, back, 5.2)])
    H.face('plaster', W, [(13, back + 1.9, fl), (13, back, fl), (13, back, 5.2), (13, back + 1.9, 5.2)])
    # the room over the porch
    H.face('room', W, [(u0, 1.6, 6.4), (u1, 1.6, 6.4), (u1, 1.6, 10.4), (u0, 1.6, 10.4)])
    H.flush('porch')
    G.flush('porch-glass')
    # the door leaf
    D = Heap()
    w = d1 - d0
    F = Wall((0, 0), (0, 1), 1)
    D.box('timber', (0, 0, 0), (w, .05, 1.0), F)
    D.box('timber', (0, 0, 1.75), (w, .05, dz - fl), F, skip=(0,))
    for a, b in ((0, .08), (w / 2 - .05, w / 2 + .05), (w - .08, w)):
        D.box('timber', (a, 0, 1.0), (b, .05, 1.75), F, skip=(0, 1))
    D.box('hall', (.08, .02, 1.0), (w - .08, .03, 1.75), F, skip=(0, 1, 3, 5))
    D.box('timber', (.08, -.012, .15), (w / 2 - .05, 0, .85), F, skip=(4,))
    D.box('timber', (w / 2 + .05, -.012, .15), (w - .08, 0, .85), F, skip=(4,))
    D.turned('letters', (.05, w - .1, 1.02), [(.0, -.03), (.03, -.01), (.03, .01), (0, .03)], 8)
    o = D.flush('door-porch')
    o.location = W(d0, i + .02, fl)
    mark(o, part='door-porch', motion='hinge', axis='y', amount=1.5, open=0)


def north_wing():
    H, G = Heap(), Heap()
    W = NORTH
    x0, x1 = -14.0, -4.75                                             # the glass building stands between these
    low, up = [], []
    a = arch(-17.45, -16.42, 1.6, 4.55)
    opening(H, G, W, a, [(.14, 0), (.14, .06), (.07, .12), (0, .12), (0, .32)], bars=(3.5, 4.0, 2.5), mull=1, tall=(-17.19, -16.68))
    b = arch(-19.35, -18.6, 1.6, 3.55)
    opening(H, G, W, b, [(.10, 0), (.10, .06), (0, .12), (0, .32)], bars=(2.9,), glass='pane-dark')
    c = arch(-21.6, -21.34, 3.4, 4.05)
    opening(H, G, W, c, [(.08, 0), (0, .1), (0, .3)], frame=None)
    G.face('pane', W, [(u, .28, z) for u, z in c[::-1]])
    low = [offset(c, .08), offset(b, .10), offset(a, .14)]
    H.string(W, -17.75, -16.10, 5.12, .2, .2)
    for u in (-17.72, -16.25):
        H.box('ashlar', (u, -.05, 1.6), (u + .12, 0, 5.12), W, skip=(4, 0))
    H.face('frieze', W, [(-17.6, -.012, 4.62), (-16.25, -.012, 4.62), (-16.25, -.012, 5.12), (-17.6, -.012, 5.12)], [(q, z) for q, z in ((.1, .3), (.7, .3), (.7, .74), (.1, .74))])
    H.box('ashlar', (-19.55, -.05, 1.6), (-19.45, 0, 3.75), W, skip=(4, 0))
    H.box('ashlar', (-18.5, -.05, 1.6), (-18.4, 0, 3.75), W, skip=(4, 0))
    H.string(W, -19.55, -18.4, 3.72, .16, .14)
    for u0, u1 in ((-19.30, -18.45), (-17.20, -16.30)):
        P = arch(u0, u1, 7.02, 9.35)
        opening(H, G, W, P, [(.14, 0), (.14, .06), (.07, .12), (0, .12), (0, .3)], bars=(8.55, 7.8), sill=False, tall=None)
        H.face('frieze', W, [(u0, .2, 8.6), (u1, .2, 8.6), (u1, .2, 9.35), (u0, .2, 9.35)], [(u / 2.3, z / 1.15) for u, z in ((u0, 8.6), (u1, 8.6), (u1, 9.35), (u0, 9.35))])
        up.append(offset(P, .14))
    wing(H, G, W, WX, x0, low, up)
    H.string(W, WX + 1.4, x0, 9.60, .18, .14)
    H.box('ashlar', (-16.08, -.03, 5.9), (-15.95, 0, 9.6), W, skip=(4,))
    H.box('ashlar', (-20.1, -.03, 5.9), (-19.97, 0, 9.6), W, skip=(4,))
    rooms(H, W, WX, x0, lit=((-20.2, -15.9),))
    # east of the library
    low, up = [], []
    P = arch(-3.18, -2.45, 1.62, 3.3)
    opening(H, G, W, P, [(.10, 0), (.10, .06), (0, .12), (0, .32)], bars=(2.9, 2.2))
    low.append(offset(P, .10))
    P = arch(-4.45, -4.15, 2.3, 2.9)
    opening(H, G, W, P, [(.06, 0), (0, .1), (0, .3)], frame=None, sill=False)
    G.face('pane', W, [(u, .28, z) for u, z in P[::-1]])
    low.insert(0, offset(P, .06))
    for u in (-1.2, 6.2, 13.6):
        p, q = bay(H, G, W, u)
        low += p
        up += q
    up.append(upper(H, G, W, -3.6, -2.5))
    wing(H, G, W, x1 + .05, EX + .4, low, up, top=False)
    crown(H, W, 6.4, EX)
    H.string(W, x1, 6.4, 10.72, .34, .20)
    H.face('frieze', W, [(x1, -.05, 11.06), (6.4, -.05, 11.06), (6.4, -.05, 12.0), (x1, -.05, 12.0)], [(u / 2.3, v) for u, v in ((x1, .08), (6.4, .08), (6.4, .92), (x1, .92))])
    H.face('ashlar', W, [(x1, 0, 11.98), (6.4, 0, 11.98), (6.4, 0, 12.95), (x1, 0, 12.95)])
    rooms(H, W, x1 + .05, EX + 2.6, lit=((6.6, 13.2),))
    for u in (5.9, 13.3):
        buttress(H, W, u)
    pipe(H, W, -15.0, 5.9, 10.72)
    pipe(H, W, 21.5)
    H.flush('north-wing')
    G.flush('north-glass')


def library():
    """The glass building: a bright ground floor, a hung glass box over it, and a lower glass storey on the roof."""
    H, G = Heap(), Heap()
    W, L = NORTH, LIB
    x0, x1 = -14.0, -4.62
    zb, zg0, zg1, zt = 4.26, 5.42, 12.04, 12.84
    # the box: pier, fascia bands, mullions
    H.box('steel-light', (x0, 0, zb), (x0 + .5, 1.05, zt - .02), L)
    H.box('steel', (x0 + .5, .05, zb), (x0 + .62, .3, zt), L)
    H.box('steel', (x0 + .6, 0, zb), (x1, 1.0, zg0), L)
    H.box('steel', (x0 + .1, -.06, zt - .8), (x1 + .1, 1.0, zt), L)
    H.box('steel-light', (x0 + .1, -.075, zt - .03), (x1 + .1, .1, zt + .012), L)
    for z in (zg0 - .05, zb + .02):
        H.box('steel-light', (x0 + .6, -.03, z), (x1, .02, z + .05), L)
    H.box('steel-light', (x0 + .5, -.01, zb + .30), (x1, 0, zb + .33), L, skip=(4,))
    H.box('steel', (x1 - .22, -.04, zb - .1), (x1 + .05, 1.0, zt - .8), L)
    mul = (-12.93, -12.03, -10.55, -9.17, -7.62, -6.16)
    for i, x in enumerate(mul):
        t = .03 if i == 0 else .045
        H.box('steel', (x - t, -.07, zb), (x + t, .12, zg1 + .02), L, skip=(4,))
        H.box('steel-light', (x - t * .4, -.075, zb), (x + t * .4, -.07, zg1), L, skip=(4,))
        if i:
            H.box('steel', (x - .02, -.09, zt - .8), (x + .02, -.06, zt - .05), L, skip=(4,))
    H.box('steel', (x0 + .5, -.05, 8.26), (x1, .1, 8.36), L)
    G.face('pane', L, [(x0 + .6, .06, zg0), (x1 - .2, .06, zg0), (x1 - .2, .06, zg1), (x0 + .6, .06, zg1)])
    # the ground floor glass, under the box
    H.box('steel', (x1 - .55, -.02, 0), (x1 - .1, .4, zb), W, skip=(0,))
    H.box('steel', (x0, -.02, 0), (x0 + .16, .4, zb), W, skip=(0,))
    H.box('kerb', (x0, -.5, 0), (x1, .0, .06), W, skip=(0,))
    H.box('tube', (x0 + .2, .02, .075), (x1 - .56, .06, .10), W, skip=(0, 4))
    d0, d1 = -10.32, -8.44
    posts = (-13.78, -12.95, -12.48, -11.0, d0 - .04, d1 + .04, -7.35, -6.04, x1 - .58)
    for i, x in enumerate(posts):
        t = .05 if x not in (-12.95,) else .025
        H.box('steel', (x - t, 0, 0), (x + t, .14, zb), W, skip=(0, 1, 4))
    for a, b in zip(posts, posts[1:]):
        if a == d0 - .04:
            G.face('pane', W, [(a, .06, 2.3), (b, .06, 2.3), (b, .06, zb), (a, .06, zb)])
            continue
        H.box('steel', (a, 0, .0), (b, .12, .08), W, skip=(0, 4))
        G.face('pane', W, [(a, .06, .08), (b, .06, .08), (b, .06, zb), (a, .06, zb)])
    H.box('steel', (x0 + .1, -.01, 2.22), (x1 - .5, .13, 2.32), W, skip=(4,))
    H.box('steel', (x0 + .1, -.01, zb - .1), (x1 - .5, .13, zb), W, skip=(4,))
    H.face('steel', L, [(x0, 0, zb), (x0, 1.4, zb), (x1, 1.4, zb), (x1, 0, zb)])
    # inside: three floors, ceilings with rows of tubes, columns, shelves
    deep = 8.5
    floors = ((.02, zb - .02, 0, 0), (zg0, 8.18, -1, 0), (8.42, 12.0, -1, 1.7))
    for i, (z0, z1, w0, set_) in enumerate(floors):
        fw = w0 + set_
        H.face('library-floor', W, [(x0, fw, z0), (x1, fw, z0), (x1, deep, z0), (x0, deep, z0)])
        H.face('library-ceiling', W, [(x0, w0 if i != 1 else 0.7, z1), (x0, deep, z1), (x1, deep, z1), (x1, w0 if i != 1 else 0.7, z1)])
        H.face('stacks', W, [(x0, deep, z0), (x1, deep, z0), (x1, deep, z0 + 2.4), (x0, deep, z0 + 2.4)])
        H.face('library-wall', W, [(x0, deep, z0 + 2.4), (x1, deep, z0 + 2.4), (x1, deep, z1), (x0, deep, z1)])
        H.face('library-wall', W, [(x0 + .02, w0, z0), (x0 + .02, deep, z0), (x0 + .02, deep, z1), (x0 + .02, w0, z1)])
        H.face('library-wall', W, [(x1 - .02, deep, z0), (x1 - .02, w0, z0), (x1 - .02, w0, z1), (x1 - .02, deep, z1)])
        if i == 2:                                                    # one long light with a short piece across it
            H.box('tube', (x0 + 1.2, 2.2, z1 - .05), (x1 - .6, 2.32, z1 - .015), W, skip=(1,))
            H.box('tube', (-10.9, 1.0, z1 - .05), (-10.8, 2.2, z1 - .015), W, skip=(1,))
        elif i == 1:                                                  # short lights here and there
            for x, w in ((-12.4, 2.6), (-11.2, 2.6), (-9.6, 2.6), (-8.0, 2.6), (-10.4, 5.0), (-7.2, 5.0)):
                H.box('tube', (x, w, z1 - .05), (x + .7, w + .08, z1 - .015), W, skip=(1,))
        else:
            for w in (1.0, 3.0, 5.6):
                H.box('tube', (x0 + .8, w, z1 - .05), (x1 - .8, w + .07, z1 - .015), W, skip=(1,))
        for x in (-12.2, -8.9, -6.2):
            H.rod('plaster', W(x, 2.7, z0), W(x, 2.7, z1), .16, 12)
        for k in range(6):                                            # slim posts between the stacks
            x = x0 + 1.1 + k * 1.55
            H.rod('steel-light', W(x, 5.6, z0), W(x, 5.6, z1), .02, 5)
        r = random.Random(20 + i)
        for k in range(6):                                            # free-standing shelves, end on
            x = x0 + 1.0 + k * 1.45
            if i == 0 and d0 - .5 < x < d1 + .3:
                continue
            w = 5.0 if i == 0 else 4.4
            H.box('stacks', (x, w + .02, z0), (x + .4, w + 2.6, z0 + 1.7), W, skip=(0, 4))
            H.box('dim', (x - .02, w, z0), (x + .42, w + .02, z0 + 1.74), W, skip=(0, 4))
    # dark beams and a duct under the upper ceilings, a dark case along the deck
    for z in (12.0, 8.18):
        for w in (3.4, 5.2, 7.0):
            H.box('dim', (x0, w, z - .16), (x1, w + .12, z), W, skip=(1, 3, 5))
        H.rod('steel-light', W(x0, 4.3, z - .38), W(x1, 4.3, z - .38), .17, 10)
    H.box('dim', (x0 + 1.4, 3.1, 8.42), (x1 - 1.0, 3.5, 9.5), W, skip=(0,))
    H.box('stacks', (x0 + 1.5, 3.08, 8.5), (x1 - 1.1, 3.1, 9.42), W, skip=(0, 1, 3, 4, 5))
    # the deck of the top floor with its rail
    H.box('ashlar', (x0, .72, 8.18), (x1, .78, 8.42), W, skip=(4,))
    H.box('ceiling', (x0, .7, 8.16), (x1, .74, 8.44), W, skip=(4, 0, 1))
    H.box('pane-dark', (x0, .74, 8.44), (x1, .76, 9.4), W, skip=(0, 1, 3, 5))
    H.box('steel', (x0, .72, 9.38), (x1, .80, 9.44), W)
    for k in range(9):
        x = x0 + .5 + k * 1.05
        H.rod('steel', W(x, .76, 8.42), W(x, .76, 9.4), .02, 4)
    H.box('steel', (x0, -.95, zg0 - .02), (x1, .0, zg0), W, skip=(0,))
    # a low rail of balusters inside the ground floor
    for a, b in ((x0 + .3, d0 - .5), (d1 + .5, x1 - .7)):
        H.box('steel-light', (a, .60, .98), (b, .64, 1.02), W)
        for k in range(int((b - a) / .15) + 1):
            H.rod('steel-light', W(a + k * .15, .62, .02), W(a + k * .15, .62, .98), .008, 4)
    # desk and tables on the ground floor
    H.box('timber', (-7.7, 1.6, 0), (-5.6, 2.3, 1.05), W, skip=(0,))
    H.box('ashlar', (-7.8, 1.5, 1.05), (-5.5, 2.4, 1.1), W)
    for x in (-13.0, -11.9):
        H.box('timber', (x, 1.2, .70), (x + .8, 2.6, .74), W)
        for a in (.05, .72):
            H.box('steel', (x + a, 1.25, 0), (x + a + .04, 1.3, .7), W, skip=(0, 1))
            H.box('steel', (x + a, 2.5, 0), (x + a + .04, 2.55, .7), W, skip=(0, 1))
    # the roof storey, violet light in its rooms
    a0, a1, z0, z1 = -10.12, 6.4, 12.95, 14.44
    H.box('steel', (a0, 0, z1 - .34), (a1, 6, z1), L)
    H.box('steel-light', (a0 - .02, -.02, z1 - .02), (a1 + .02, .1, z1 + .02), L)
    H.box('steel', (a0, 0, z0 - .12), (a1, 1.1, z0 + .1), L)
    H.box('steel', (x1, 0, zt - .30), (a1, 1.1, z0 - .1), L)
    H.box('steel-light', (x1, -.015, z0 - .13), (a1, 0, z0 - .10), L, skip=(4,))
    post = (a0 + .14, -8.72, -7.23, -6.45, -4.40, -2.9, -1.2, .6, 2.4, 4.2, a1 - .14)
    for i, x in enumerate(post):
        t = .16 if i in (0, 4, len(post) - 1) else .05
        H.box('steel', (x - t, .02, z0 + .1), (x + t, .14, z1 - .34), L, skip=(0, 1, 4))
    G.face('pane', L, [(a0, .08, z0 + .1), (a1, .08, z0 + .1), (a1, .08, z1 - .3), (a0, .08, z1 - .3)])
    H.face('loft', L, [(a0, 3.0, z0), (a1, 3.0, z0), (a1, 3.0, z1), (a0, 3.0, z1)])
    H.face('floor', L, [(a0, .1, z0 + .1), (a1, .1, z0 + .1), (a1, 3, z0 + .1), (a0, 3, z0 + .1)])
    for i, (a, b) in enumerate(zip(post, post[1:])):
        z = z1 - .42
        if i in (0, 1, 2, 3, 6, 8):
            H.box('violet', (a + .18, .28, z), (b - (.04 if i % 2 else .3), .31, z + .035), L)
        if i in (0, 1, 3, 5, 8):
            q = a + (.2 if i != 5 else 1.3)
            H.box('violet', (q, .28, z0 + .12), (q + .035, .31, z), L)
    H.box('steel', (a0 + .004, .012, z0 - .1), (a0 + .1, 5.98, z1 - .012), L)
    H.box('steel', (a1 - .1, .012, z0 - .1), (a1 - .004, 5.98, z1 - .012), L)
    H.box('steel', (x0, .9, zt - .1), (x1, 9.5, zt), W)
    H.flush('library')
    G.flush('library-glass')
    for name, a, b, s in (('door-library-w', d0, (d0 + d1) / 2, -1), ('door-library-e', (d0 + d1) / 2, d1, 1)):
        leaf_(name, W, a, b, .18, 2.24, s)


def leaf_(name, W, a, b, w, z, way_):
    """One sliding glass leaf, its own object."""
    H, ln = Heap(), b - a
    F = Wall((0, 0), (1, 0), W.side)
    for p, q in (((0, 0, .02), (.06, .05, z)), ((ln - .06, 0, .02), (ln, .05, z)), ((.06, 0, .02), (ln - .06, .05, .14)), ((.06, 0, z - .08), (ln - .06, .05, z))):
        H.box('steel', p, q, F)
    H.box('pane', (.06, .02, .14), (ln - .06, .03, z - .08), F, skip=(0, 1, 3, 5))
    x = .16 if way_ > 0 else ln - .16
    H.rod('steel-light', F(x, -.05, .85), F(x, -.05, 1.35), .014, 8)
    for q in (.9, 1.3):
        H.rod('steel-light', F(x, -.05, q), F(x, .02, q), .009, 6)
    ob = H.flush(name)
    ob.location = W(a, w)
    ob.rotation_euler = (0, 0, math.radians(W.turn()))
    return mark(ob, part=name, motion='slide', axis='x', amount=round((ln - .08) * way_, 2), open=0)


# -- the east wing with the cafe, not in the painting ----------------------------------------------------------------------------

def hinged(name, at, turn, wide, tall, part, amount, m='timber'):
    """A glazed door leaf: its hinge edge at the origin, running along +x, its front to -y."""
    D = Heap()
    for a, b in (((0, 0, .02), (.09, .05, tall)), ((wide - .09, 0, .02), (wide, .05, tall)), ((.09, 0, .02), (wide - .09, .05, .30)), ((.09, 0, tall - .1), (wide - .09, .05, tall))):
        D.box(m, a, b)
    D.box('pane', (.09, .02, .30), (wide - .09, .03, tall - .1), skip=(0, 1, 3, 5))
    for y in (-.06, .11):
        D.rod('letters', (wide - .05, y, .9), (wide - .05, y, 1.25), .013, 8)
        for z in (.94, 1.21):
            D.rod('letters', (wide - .05, y, z), (wide - .05, .025, z), .008, 5)
    o = D.flush(name)
    o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    return mark(o, part=part, motion='hinge', axis='y', amount=amount, open=0)


CAFE = (-9.0, .8)                                                    # the cafe's front, along the east wing


def east_wing():
    H, G = Heap(), Heap()
    W = EAST
    c0, c1 = CAFE
    low, up = [], []
    for u in (2.2, 9.6, 17.2):
        p, q = bay(H, G, W, u)
        low += p
        up += q
    p, q = bay(H, G, W, -17.0)
    low += p
    up += q
    up += [upper(H, G, W, a, a + 1.05) for a in (-8.4, -4.7, -1.1)]
    # the cafe takes the whole height of the ground floor
    shop = arch(c0, c1, 0, 4.2)
    low.append(shop)
    wing(H, G, W, SY - .4, NY + .4, low, up, holes=((c0 - .3, c1 + .3),))
    for u in (-9.65, 1.45, 9.3, 16.9):
        buttress(H, W, u)
    pipe(H, W, -18.2)
    pipe(H, W, 25.8)
    rooms(H, W, c1 + .35, NY + 2.6, lit=((9.8, 16.6),))
    rooms(H, W, SY - .4, c0 - .35)
    H.face('room', W, [(c0 - .35, .75, 6.4), (c1 + .35, .75, 6.4), (c1 + .35, .75, 10.2), (c0 - .35, .75, 10.2)])
    for a, b in ((c0 - .28, c0), (c1, c1 + .28)):
        H.box('ashlar', (a, -.12, 0), (b, .3, 4.5), W, skip=(0,))
    H.box('timber', (c0, -.10, 3.55), (c1, .3, 4.2), W)
    H.string(W, c0 - .35, c1 + .35, 4.42, .2, .26)
    H.box('ashlar', (c0 - .28, -.12, 4.2), (c1 + .28, .1, 4.45), W, skip=(4,))
    d0, d1 = -4.75, -3.05
    posts = [c0 + .05, -7.6, -6.2, d0 - .05, d1 + .05, -1.7, -.45, c1 - .05]
    for u in posts:
        H.box('timber', (u - .05, 0, 0), (u + .05, .14, 3.55), W, skip=(0, 1))
    for a, b in zip(posts, posts[1:]):
        dr = a == d0 - .05
        if not dr:
            H.box('timber', (a, 0, 0), (b, .14, .55), W, skip=(0,))
            H.box('timber', (a + .12, -.02, .1), (b - .12, 0, .45), W, skip=(4,))
        H.box('timber', (a, 0, 2.5), (b, .12, 2.6), W)
        G.face('pane', W, [(a, .07, .55 if not dr else 2.6), (b, .07, .55 if not dr else 2.6), (b, .07, 3.55), (a, .07, 3.55)])
    # inside: floor, walls, counter, lamps, a few tables by the glass
    dp = 3.85
    H.face('floor', W, [(c0, .0, .01), (c1, .0, .01), (c1, dp, .01), (c0, dp, .01)])
    H.face('ceiling', W, [(c0, .1, 3.7), (c0, dp, 3.7), (c1, dp, 3.7), (c1, .1, 3.7)])
    H.face('cafe', W, [(c0, dp, 0), (c1, dp, 0), (c1, dp, 3.7), (c0, dp, 3.7)], [(0, 0), (1, 0), (1, 1), (0, 1)])
    H.face('plaster', W, [(c0, .1, 0), (c0, dp, 0), (c0, dp, 3.7), (c0, .1, 3.7)])
    H.face('plaster', W, [(c1, dp, 0), (c1, .1, 0), (c1, .1, 3.7), (c1, dp, 3.7)])
    H.box('timber', (-8.6, 2.6, 0), (-2.0, 3.2, 1.0), W, skip=(0,))
    H.box('ashlar', (-8.7, 2.5, 1.0), (-1.9, 3.3, 1.05), W)
    for u in (-8.0, -6.6, -5.2, -3.4, -2.0, -.4):
        c = W(u, 1.5 if u > -2.2 or u < -7 else 2.8, 2.5)
        H.turned('lamp', c, [(.02, -.1), (.09, -.06), (.10, 0), (.06, .07)], 10)
        H.turned('pipe', c, [(.17, -.02), (.12, .07), (.04, .15), (.012, .17), (.012, 1.2)], 12)
    for u in (-7.9, -6.7, -1.1, -.1):
        c = W(u, .85, 0)
        H.turned('timber', c, [(.0, .74), (.34, .74), (.34, .70), (.03, .69), (.03, .04), (.2, .02), (.2, 0)][::-1], 16)
        for s in (-1, 1):
            q = W(u + s * .34, 1.35, 0)
            H.box('timber', (u + s * .34 - .19, 1.18, .44), (u + s * .34 + .19, 1.55, .48), W)
            H.box('timber', (u + s * .34 - .19, 1.52, .48), (u + s * .34 + .19, 1.56, .86), W)
            for x in (-.17, .14):
                for y in (1.19, 1.52):
                    H.box('pipe', (u + s * .34 + x, y, 0), (u + s * .34 + x + .03, y + .03, .44), W, skip=(0, 1))
    # an awning strip and the name
    H.box('steel', (c0 - .2, -1.3, 3.30), (c1 + .2, -.1, 3.38), W)
    H.box('steel-light', (c0 - .2, -1.32, 3.29), (c1 + .2, -1.3, 3.39), W)
    H.flush('east-wing')
    G.flush('east-glass')
    words('sign-cafe', MATS['letters'], 'CAFE', .42, W((c0 + c1) / 2, -.13, 3.86), (90, 0, -90), .02, BOLD)
    hinged('door-cafe-s', W(d1, .03), -90, (d1 - d0) / 2 - .01, 2.48, 'door-cafe-s', 1.6)
    hinged('door-cafe-n', W(d0, .08), 90, (d1 - d0) / 2 - .01, 2.48, 'door-cafe-n', -1.6)
    way('campus-cafe', W((d0 + d1) / 2, .1), 270, 'door-cafe-s', (1.7, 2.45))


# -- the south side: railings, hedge, gates, the street ---------------------------------------------------------------------------

GATE = (2.0, 6.4)


def lantern(H, p, s=1):
    """A four-sided lantern on whatever stands under it."""
    p = Vector(p)
    H.turned('pipe', p, [(.05 * s, 0), (.05 * s, .08 * s), (.16 * s, .12 * s), (.16 * s, .15 * s)], 4, False)
    H.turned('lamp', p, [(.12 * s, .15 * s), (.17 * s, .48 * s)], 4, False)
    H.turned('flame', p, [(.03 * s, .2 * s), (.135 * s, .3 * s), (.03 * s, .42 * s)], 4, False)
    c, q = p + Vector((0, 0, .31 * s)), .75 * s                       # its glow in the wet air
    for a in (0, math.pi / 3, math.pi * 2 / 3):
        d = Vector((math.cos(a), math.sin(a), 0)) * q
        u = Vector((0, 0, q))
        H.quad('halo', [c - d - u, c + d - u, c + d + u, c - d + u], [(0, 0), (1, 0), (1, 1), (0, 1)])
    H.turned('pipe', p, [(.21 * s, .48 * s), (.19 * s, .54 * s), (.06 * s, .68 * s), (.03 * s, .78 * s), (0, .82 * s)], 4, False)
    for k in range(4):
        a = math.tau * (k + .5) / 4
        d = Vector((math.cos(a), math.sin(a), 0))
        H.rod('pipe', p + d * .125 * s + Vector((0, 0, .15 * s)), p + d * .175 * s + Vector((0, 0, .48 * s)), .012 * s, 4)


def terrace(H, G, W, u0, u1, seed):
    """A row of two-storey terraces along the street: sash windows with frames, curtains and lit rooms, doors, cornices."""
    r = random.Random(seed)
    n = round((u1 - u0) / 4.8)
    cuts = np.cumsum([r.choice((.88, .95, 1, 1.12, 1.3)) for _ in range(n)])
    cuts = [u0] + [u0 + (u1 - u0) * c / cuts[-1] for c in cuts]
    last = None
    for i in range(n):
        a, wide = cuts[i], cuts[i + 1] - cuts[i]
        m = last = r.choice([q for q in ('stone', 'stone', 'render', 'render-b') if q != last])
        e, f = (wide - 4.0) * r.uniform(.2, .5), r.uniform(-.1, .1)
        flat = r.random() < .3                                        # a wide window over a narrow one, or a pair
        win = [arch(a + e + .75, a + e + 1.95, .95, 2.75), arch(a + wide - 1.05 - e * .5, a + wide - .15 - e * .5, .12, 2.75)]
        up = [arch(a + e + .55, a + e + 2.05, 4.75, 6.5), arch(a + wide - 1.3 - e * .5, a + wide - .5 - e * .5, 4.75, 6.5)] if flat else [arch(a + e + .85 + f, a + e + 1.85 + f, 4.7, 6.6, .22, 'round'), arch(a + wide - 1.35 - e * .5, a + wide - .35 - e * .5, 4.7, 6.6, .22, 'round')]
        wall(H, W, a, a + wide, 0, 3.9, win, m)
        wall(H, W, a, a + wide, 3.9, 9, up, m)
        for k, P in enumerate((win[0], *up)):
            zb, zs = P[0][1], P[1][1]
            opening(H, G, W, P, [(.09, 0), (.09, -.05), (0, -.05), (0, .16)], 'trim', 0, ((zb + zs) / 2,), glass='pane', m='trim')
            on = r.random() < .36
            c = r.randrange(3) if on else 3
            p, q = P[0][0], P[-1][0]
            H.face('parlour', W, [(p - .1, .55, zb - .05), (q + .1, .55, zb - .05), (q + .1, .55, zs + .3), (p - .1, .55, zs + .3)], [((c + x) / 4, z) for x, z in ((.02, 0), (.98, 0), (.98, 1), (.02, 1))])
        P = win[1]                                                    # the front door, with a light over it
        opening(H, G, W, P, [(.11, 0), (.11, -.05), (0, -.05), (0, .22)], None, sill=False, m='trim')
        p, q = P[0][0], P[-1][0]
        H.box('timber', (p, .2, .12), (q, .26, 2.2), W, skip=(4,))
        H.box('trim', (p, .17, 2.2), (q, .26, 2.28), W, skip=(4,))
        H.face('parlour', W, [(p, .24, 2.28), (q, .24, 2.28), (q, .24, 2.75), (p, .24, 2.75)], [(.35, .55), (.6, .55), (.6, .7), (.35, .7)])
        for z0, z1 in ((.35, 1.05), (1.2, 2.05)):
            for x0, x1 in ((p + .1, (p + q) / 2 - .05), ((p + q) / 2 + .05, q - .1)):
                H.box('timber', (x0, .175, z0), (x1, .2, z1), W, skip=(4,))
        H.box('kerb', (p - .15, -.5, 0), (q + .15, .2, .12), W, skip=(0,))
        H.box('pipe', (a - .05, -.07, 0), (a + .05, 0, 8.6), W, skip=(0, 1, 4))
        H.string(W, a + .1, a + wide - .1, 4.45, .14, .12, m='trim')
        if r.random() < .3 and wide > 4.4:                            # a gable over the parapet
            m_ = a + wide / 2
            for w in (-.10, .12):
                q = [(a + .5, w, 8.9), (a + wide - .5, w, 8.9), (m_, w, 11.0)]
                H.face(m, W, q if w < 0 else q[::-1])
            for e in (a + .38, a + wide - .38):
                H.rod('trim', W(e, 0, 8.86), W(m_, 0, 11.06), .15, 4)
            H.face('parlour', W, [(m_ - .3, -.105, 9.35), (m_ + .3, -.105, 9.35), (m_ + .3, -.105, 10.1), (m_ - .3, -.105, 10.1)], [((k_ + x) / 4, z) for k_ in (3,) for x, z in ((.3, .4), (.7, .4), (.7, .8), (.3, .8))])
    H.string(W, u0, u1, 3.75, .2, .14, m='trim')
    H.string(W, u0, u1, 8.55, .35, .28, m='trim')


def south_side():
    H = Heap()
    g0, g1 = GATE
    for a, b in ((WX, g0 - .5), (g1 + .5, EX)):
        H.box('plinth', (a, SY - .45, 0), (b, SY, .75), skip=(0,))
        H.box('kerb', (a, SY - .5, .75), (b, SY + .05, .86), skip=())
        n = round((b - a) / .16)
        for k in range(n + 1):
            x = a + (b - a) * k / n
            big = k % 14 == 0
            H.rod('pipe', (x, SY - .22, .86), (x, SY - .22, 2.72 if big else 2.5), .026 if big else .012, 6 if big else 4)
            H.turned('pipe', (x, SY - .22, 2.72 if big else 2.5), [(.012, 0), (.034 if big else .026, .04), (0, .15)], 4)
        for z in (1.02, 2.36):
            H.box('pipe', (a, SY - .24, z), (b, SY - .20, z + .035))
        # a clipped hedge inside the railings
        hedge(H, a + (.2 if a > 0 else 3.4), b - (3.4 if a > 0 else .2), SY + .35, SY + 1.25, 1.35)
        H.box('kerb', (a, SY + 1.4, 0), (b, SY + 1.55, .13), skip=(0,))
        H.box('soil', (a, SY, 0), (b, SY + 1.4, .09), skip=(0,))
    for x in (g0 - .35, g1 + .35):
        H.box('plinth', (x - .48, SY - .68, 0), (x + .48, SY + .28, .7), skip=(0,))
        H.box('stone', (x - .40, SY - .60, .7), (x + .40, SY + .20, 3.0), skip=(0, 1))
        H.box('frieze', (x - .41, SY - .61, 2.5), (x + .41, SY + .21, 2.95), skip=(0, 1))
        H.box('ashlar', (x - .5, SY - .7, 3.0), (x + .5, SY + .30, 3.16))
        H.box('wet', (x - .51, SY - .71, 3.15), (x + .51, SY + .31, 3.18))
        H.turned('ashlar', (x, SY - .2, 3.18), [(.55, 0), (.30, .22), (.22, .26), (.22, .34), (0, .34)], 4, False)
        lantern(H, (x, SY - .2, 3.5), 1.5)
        point((x, SY - .2, 4.0), 90, '#ffc890', .15, 'gate-lamp')
    # an iron arch over the gates with the name
    for z, h in ((3.25, .85), (3.0, .85)):
        pts = [(g0 + (g1 - g0) * k / 16, SY - .2, z + h * math.sin(math.pi * k / 16)) for k in range(17)]
        for p, q in zip(pts, pts[1:]):
            H.rod('pipe', p, q, .025, 5)
    for k in range(1, 16):
        x, y = g0 + (g1 - g0) * k / 16, .85 * math.sin(math.pi * k / 16)
        H.rod('pipe', (x, SY - .2, 3.0 + y), (x, SY - .2, 3.25 + y), .01, 4)
    # the street: footpath, kerb, road, houses across, and houses that close both ends
    H.quad('paving', [(-34, SY - 4.2, .0), (34, SY - 4.2, .0), (34, SY, .0), (-34, SY, .0)])
    H.box('kerb', (-34, SY - 4.4, -.15), (34, SY - 4.2, .005), skip=(0, 4))
    H.quad('road', [(-34, SY - 11.5, -.14), (34, SY - 11.5, -.14), (34, SY - 4.2, -.14), (-34, SY - 4.2, -.14)])
    H.box('kerb', (-34, SY - 15, -.15), (34, SY - 11.4, .0), skip=(0, 4))
    y = SY - 15
    T = Heap()
    terrace(H, T, Wall((0, y), (1, 0), -1), -36, 36, 5)
    H.quad('slate', [(-36, y, 8.9), (36, y, 8.9), (36, y - 4, 12.2), (-36, y - 4, 12.2)][::-1])
    for x, s in ((-34, 1), (34, -1)):
        terrace(H, T, Wall((x, 0), (0, 1), s), y, SY + .5, 9 + s)
        q = [(x, y - .5, 8.9), (x, SY + 1, 8.9), (x - s * 4, SY + 1, 12.2), (x - s * 4, y - .5, 12.2)]
        H.quad('slate', q if s > 0 else q[::-1])
    T.flush('street-glass')
    for x in range(-34, 35, 9):
        H.box('stone', (x - .5, y - 3.4, 9.5), (x + .5, y - 2.4, 13.2), skip=(0,))
    for a, b in ((-34, WX - .2), (EX + .2, 34)):                       # the wings' ends on the street
        H.quad('stone', [(a, SY - .3, 0), (b, SY - .3, 0), (b, SY - .3, 12.2), (a, SY - .3, 12.2)])
    for x in (-15, 13):                                               # street lamps
        post(H, x, SY - 3.6)
    H.flush('street')
    for i, (at, turn, s) in enumerate((((g0 + .06, SY - .2, 0), 0, 1), ((g1 - .06, SY - .2, 0), 180, -1))):
        D = Heap()
        w = (g1 - g0) / 2 - .09
        for z in (.12, 1.1, 2.3):
            D.box('pipe', (0, -.02, z), (w, .02, z + .05))
        for k in range(13):
            x = w * k / 12
            z = 2.45 + .38 * math.sin(math.pi / 2 * k / 12)
            D.rod('pipe', (x, 0, .06), (x, 0, z), .024 if k in (0, 12) else .013, 6)
            D.turned('pipe', (x, 0, z), [(.012, 0), (.03, .04), (0, .15)], 4)
        for k in range(6):
            c = (w * (k + .5) / 6, 0, 1.0)
            for j in range(8):
                a, b = math.tau * j / 8, math.tau * (j + 1) / 8
                D.rod('pipe', (c[0] + math.cos(a) * .1, 0, .72 + math.sin(a) * .1), (c[0] + math.cos(b) * .1, 0, .72 + math.sin(b) * .1), .008, 4)
        o = D.flush(f'gate-{"we"[i]}')
        o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
        mark(o, part=f'gate-{"we"[i]}', motion='hinge', axis='y', amount=1.5 * s, open=0)
    words('sign-gate', MATS['letters'], 'UNIVERSITY', .34, ((g0 + g1) / 2, SY - .14, 3.98), (90, 0, 180), .015, BOLD)
    way('shannon-world', ((g0 + g1) / 2, SY - .3, 0), 0, 'gate-w', (4.2, 2.5))


def post(H, x, y, z0=0, light=True):
    """An iron lamp post."""
    H.turned('pipe', (x, y, z0), [(.19, 0), (.19, .1), (.13, .2), (.11, .7), (.07, .85), (.05, 1.0), (.045, 3.1), (.08, 3.15), (.05, 3.25)], 12)
    H.rod('pipe', (x - .28, y, z0 + 2.9), (x + .28, y, z0 + 2.9), .018, 5)
    lantern(H, (x, y, z0 + 3.22), 1.3)
    if light:
        point((x, y, z0 + 3.65), 110, '#ffc890', .15, 'post')


# -- the ground, beds, benches ----------------------------------------------------------------------------------------------------

def tuft(H, p, s, r, up=.55):
    """A card or two of leaves standing up from p."""
    p = Vector(p)
    a = r.uniform(0, math.pi)
    for k in range(2):
        b = a + k * 1.5 + r.uniform(-.3, .3)
        d = Vector((math.cos(b), math.sin(b), 0)) * s * .55
        lean = Vector((r.uniform(-.35, .35), r.uniform(-.35, .35), 1)).normalized() * s * r.uniform(.8, 1.1)
        q = r.randint(0, 3)
        u, v = q % 2 * .5, .5 - q // 2 * .5
        H.add('leaves', [p - d, p + d, p + d + lean, p - d + lean], [(0, 1, 2, 3)], [(u, v), (u + .5, v), (u + .5, v + .5), (u, v + .5)])


def hedge(H, x0, x1, y0, y1, z):
    H.box('soil', (x0 + .1, y0 + .1, 0), (x1 - .1, y1 - .1, z - .12), skip=(0,))
    r = random.Random(int(x0 * 10))
    n = int((x1 - x0) * 46)
    for _ in range(n):
        f = r.random()
        x = r.uniform(x0, x1)
        if f < .55:
            p = (x, y1 - .1 + r.uniform(-.05, .05), r.uniform(.05, z - .25))
        elif f < .85:
            p = (x, r.uniform(y0, y1), z - .3)
        else:
            p = (x, y0 + .1, r.uniform(.1, z - .25))
        tuft(H, p, r.uniform(.26, .4), r)


def bed(H, outline, r, n, high=.42, keep=()):
    """A planting bed inside a kerb. outline: its corners; keep: (x, y, radius) to leave clear."""
    P = [Vector((x, y, 0)) for x, y in outline]
    c = sum(P, Vector()) / len(P)
    k = len(P)
    ins = lambda d: [p + ((P[(i + 1) % k] - p).normalized() + (P[i - 1] - p).normalized()).normalized() * d * (1.0 if k > 6 else 1.414) for i, p in enumerate(P)]
    I = ins(.2)
    up = Vector((0, 0, .16))
    for i in range(k):
        j = (i + 1) % k
        H.quad('kerb', [P[i], P[j], P[j] + up, P[i] + up])
        H.quad('kerb', [P[i] + up, P[j] + up, I[j] + up, I[i] + up])
        H.quad('wet', [P[i] + up * 1.02, P[j] + up * 1.02, P[j].lerp(I[j], .12) + up * 1.02, P[i].lerp(I[i], .12) + up * 1.02])
        H.quad('kerb', [I[j] + up * .5, I[i] + up * .5, I[i] + up, I[j] + up])
    H.quad('soil', [p + up * .7 for p in I])
    lo, hi = [min(p[a] for p in I) for a in (0, 1)], [max(p[a] for p in I) for a in (0, 1)]
    m = 0
    while m < n:
        x, y = r.uniform(lo[0], hi[0]), r.uniform(lo[1], hi[1])
        if not inside(x, y, I) or any(math.hypot(x - a, y - b) < d for a, b, d in keep):
            m += .02
            continue
        tuft(H, (x, y, .06), r.uniform(.7, 1.15) * high, r)
        if r.random() < .5:
            tuft(H, (x + r.uniform(-.2, .2), y + r.uniform(-.2, .2), high * .45), r.uniform(.5, .8) * high, r)
        m += 1


def inside(x, y, P):
    s, n = False, len(P)
    for i in range(n):
        a, b = P[i], P[i - 1]
        if (a.y > y) != (b.y > y) and x < (b.x - a.x) * (y - a.y) / (b.y - a.y) + a.x:
            s = not s
    return s


def bench(name, at, turn, ln=2.4):
    """A slatted park bench; it faces -y before turning."""
    H = Heap()
    h = ln / 2
    back = lambda z: .205 + (z - .45) * .22                           # the back leans
    for i in range(6):                                                # the seat: slats with a little light on each edge
        y, z = -.27 + i * .082, .435 + .006 * (i - 2.5) ** 2 * .6
        H.box('slats', (-h, y, z), (h, y + .058, z + .028))
        H.box('wet', (-h, y - .002, z + .022), (h, y + .006, z + .031), skip=(0, 4))
    def bar(x0, x1, z, t, m='slats'):
        H.add(m, [(x, back(z) + b + q * .22, z + q) for q in (0, t) for x, b in ((x0, 0), (x1, 0), (x1, .024), (x0, .024))], BOX)
    n = round(ln / .105)
    for k in range(n):                                                # the back: upright slats between two rails, wet along their edges
        x = -h + .05 + k * (ln - .1) / (n - 1)
        bar(x - .024, x + .024, .55, .35)
        bar(x - .027, x - .023, .56, .33, 'steel-light')
    bar(-h, h, .50, .06)
    bar(-h, h, .89, .085)
    H.box('step-edge', (-h, back(.975) - .004, .97), (h, back(.975) + .028, .981), skip=(0, 4))
    for q in (-h + .12, 0, h - .12):                                  # cast iron: legs that curve out, an arm that rolls over
        legs = [spline([(q, -.20, .43), (q, -.25, .25), (q, -.21, .12), (q, -.30, .0)], .06), spline([(q, .16, .43), (q, .21, .22), (q, .20, .1), (q, .31, .0)], .06), spline([(q, .17, .40), (q, .22, .55), (q, back(.97) + .035, .97)], .1),
                [Vector((q, -.26, .415)), Vector((q, .2, .415))]]
        if q:
            legs.append(spline([(q, back(.72), .72), (q, .02, .705), (q, -.22, .69), (q, -.31, .645), (q, -.28, .59), (q, -.235, .62)], .05))
            legs.append(spline([(q, -.2, .43), (q, -.15, .55), (q, -.21, .685)], .05))
        for L in legs:
            for a, b in zip(L, L[1:]):
                H.rod('pipe', a, b, .02, 6)
    o = H.flush(name)
    o.location, o.rotation_euler = at, (0, 0, math.radians(turn))
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    seats = [[round(at[0] + x * c, 2), round(at[1] + x * s, 2), .46] for x in (-.75, 0, .75)]
    return mark(o, use='sit', part=name, seats=seats, face=round((180 - turn) % 360))


def bin_(H, x, y):
    H.turned('pipe', (x, y, 0), [(.13, 0), (.15, .03), (.15, .68), (.17, .70), (.17, .73), (.11, .78), (.11, .75)], 14)
    for k in range(14):
        a = math.tau * k / 14
        H.rod('steel', (x + math.cos(a) * .155, y + math.sin(a) * .155, .06), (x + math.cos(a) * .155, y + math.sin(a) * .155, .68), .009, 4)
    H.turned('steel-light', (x, y, 0), [(.172, .70), (.176, .715), (.172, .73)], 14)


T1, T2, T3 = (-11.04, -2.93), (-18.0, 16.07), (-.63, 12.63)            # where the painted jacarandas stand


def ground():
    H = Heap()
    x0, x1, y0, y1 = WX - .0, EX + .1, SY - .05, NY + .1
    H.quad('paving', [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)])
    r = random.Random(41)
    bed(H, [(-13.6, -7.6), (-6.55, -7.6), (-6.55, -2.0), (-13.6, -2.0)], r, 420, .5, [(*T1, .5)])
    k = 14
    bed(H, [(T2[0] + 2.35 * math.cos(math.tau * i / k), T2[1] + 2.0 * math.sin(math.tau * i / k)) for i in range(k)], r, 170, .26, [(*T2, .35)])
    bed(H, [(T3[0] + 1.75 * math.cos(math.tau * i / k), T3[1] + 1.6 * math.sin(math.tau * i / k)) for i in range(k)], r, 170, .62, [(*T3, .4)])
    # the made-up half: two beds in front of the east wing, one on each side of the gates' walk
    for a, b, c, d in ((13.4, 5.0, 18.2, 12.0), (12.2, -14.6, 17.4, -10.6), (-8.4, -14.6, -3.0, -11.2)):
        bed(H, [(a, b), (c, b), (c, d), (a, d)], r, int((c - a) * (d - b) * 9), .45, [((a + c) / 2, (b + d) / 2, .4)])
    bin_(H, -.12, 6.5)
    bin_(H, 19.6, -10.4)
    bin_(H, 9.4, 24.6)
    for x, y in ((8.2, -1.5), (8.2, 9.5), (.2, -13.4), (9.8, -13.4), (12.6, 20.6)):
        post(H, x, y)
    H.flush('ground')
    bench('bench-1', (1.37, 4.86, 0), -118, 2.5)                       # its back to the painter
    bench('bench-2', (-21.4, 21.9, 0), 90, 2.2)
    bench('bench-3', (12.9, 8.5, 0), 270, 2.4)
    bench('bench-4', (14.8, -10.1, 0), 180, 2.4)
    bench('bench-5', (-5.7, -10.7, 0), 180, 2.4)
    bench('bench-6', (3.6, 24.9, 0), 0, 2.4)


# -- jacarandas ---------------------------------------------------------------------------------------------------------------------

def grow(start, aims, step, reach, kill, r):
    """Let branches grow towards the aims, each taking the nearest one. start: [(point, parent, radius)]."""
    P = [np.array(p, float) for p, _, _ in start]
    up = [q for _, q, _ in start]
    aims = np.array(aims, float)
    live = np.ones(len(aims), bool)
    near, dist = np.zeros(len(aims), int), np.full(len(aims), 1e9)
    seen = 0
    end = np.full(len(aims), -1)
    for _ in range(90):
        new = np.array(P[seen:])
        D = np.linalg.norm(aims[:, None] - new[None], axis=2)
        k = D.argmin(1)
        better = D[np.arange(len(aims)), k] < dist
        near[better], dist[better] = k[better] + seen, D[np.arange(len(aims)), k][better]
        seen = len(P)
        hit = live & (dist < kill)
        end[hit] = near[hit]
        live &= ~hit
        if not live.any():
            break
        pull = {}
        for i in np.nonzero(live & (dist < reach))[0]:
            d = aims[i] - P[near[i]]
            pull.setdefault(near[i], []).append(d / np.linalg.norm(d))
        if not pull:
            reach *= 1.5
            continue
        for i, ds in pull.items():
            d = np.sum(ds, 0) + np.array([r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(-.2, .3)])
            l = np.linalg.norm(d)
            P.append(P[i] + d / max(l, .05) * step * r.uniform(.8, 1.15))
            up.append(i)
    return P, up, end, aims


def tree(name, limbs, aims, seed, cards, size=.6, step=.34, tip=.0095, open_=.27):
    """limbs: painted lines, each a list of (point, radius), the first the trunk; aims: where blossom hangs."""
    r = random.Random(seed)
    start = []
    for L in limbs:
        pts = spline([p for p, _ in L], step)
        n = len(L) - 1
        ln = [0]
        for (a, _), (b, _) in zip(L, L[1:]):
            ln.append(ln[-1] + (Vector(b) - Vector(a)).length)
        par = None
        if start:
            par = min(range(len(start)), key=lambda i: (start[i][0] - pts[0]).length)
        run, last = 0, pts[0]
        for q in pts:
            run += (q - last).length
            last = q
            t = min(run, ln[-1])
            j = max(k for k in range(n + 1) if ln[k] <= t + 1e-6)
            j = min(j, n - 1)
            f = (t - ln[j]) / max(1e-6, ln[j + 1] - ln[j])
            start.append((q, par, L[j][1] + (L[j + 1][1] - L[j][1]) * min(1, f)))
            par = len(start) - 1
    P, up, end, aims = grow(start, aims, step, 3.2, .42, r)
    n = len(P)
    kids = [[] for _ in range(n)]
    for i, u in enumerate(up):
        if u is not None:
            kids[u].append(i)
    R = [0.] * n
    for i in reversed(range(n)):                                       # children always come after their parents
        R[i] = max((sum(R[k] ** 2.35 for k in kids[i])) ** (1 / 2.35) if kids[i] else tip, 0)
        R[i] = min(R[i], .06) if i >= len(start) else start[i][2]
    # every branch is a tube that follows its thickest child
    H = Heap()
    todo = [(None, 0)]
    while todo:
        a, b = todo.pop()
        chain = [a] if a is not None else []
        i = b
        while True:
            chain.append(i)
            if not kids[i]:
                break
            k = sorted(kids[i], key=lambda q: -R[q])
            todo += [(i, q) for q in k[1:]]
            i = k[0]
        if len(chain) < 2:
            continue
        pts = [Vector(P[q]) for q in chain]
        rad = [R[q] for q in chain]
        if a is not None:
            rad[0] = min(R[a] * .8, R[b] * 1.25)
        sides = 12 if max(rad) > .14 else 7 if max(rad) > .05 else 4 if max(rad) > .018 else 3
        V, T, sd = [], [], None
        ln = 0
        for j, p in enumerate(pts):
            t = (pts[min(j + 1, len(pts) - 1)] - pts[max(0, j - 1)]).normalized()
            sd = t.orthogonal() if sd is None else sd - t * sd.dot(t)
            sd = sd.normalized()
            o = t.cross(sd)
            ln += (p - pts[j - 1]).length if j else 0
            for k in range(sides + 1):
                q = math.tau * k / sides
                lump = 1 + (.07 * math.sin(q * 3 + ln * .7) + .05 * math.sin(q * 5 - ln * 1.1)) * min(1, rad[j] / .15)
                V.append(p + (sd * math.cos(q) + o * math.sin(q)) * rad[j] * lump)
                T.append((k / sides * max(1, round(rad[0] * 7.5)) , ln / 1.6))
        m = sides + 1
        H.add('bark', V, [(j * m + k, j * m + k + 1, (j + 1) * m + k + 1, (j + 1) * m + k) for j in range(len(pts) - 1) for k in range(sides)], T, smooth=True)
    base = Vector(P[0])                                                # roots spreading into the bed
    for k in range(6):
        a = k * 1.05 + r.uniform(-.2, .2)
        d = Vector((math.cos(a), math.sin(a), 0))
        q = [base + d * R[0] * f + Vector((0, 0, z)) for f, z in ((.35, .55), (.8, .22), (1.5, .08), (2.3, -.06))]
        for x, y, s0, s1 in zip(q, q[1:], (.5, .42, .3), (.42, .3, .12)):
            H.rod('bark', x, y, R[0] * s0, 6, R[0] * s1)
    H.flush(name)
    B = Heap()
    gone, few_ = np.zeros(len(aims), bool), random.Random(seed + 90)     # gaps where the sky shows through the crown
    while gone.mean() < open_:
        gone |= np.linalg.norm(aims - aims[few_.randrange(len(aims))], axis=1) < few_.uniform(.25, .5)
    each = cards / len(aims)
    aims = aims[~gone]
    for i, a in enumerate(aims):
        c0 = Vector(a)
        for _ in range(int(each) + (r.random() < each % 1)):
            c = c0 + Vector((r.gauss(0, .19), r.gauss(0, .19), r.gauss(0, .13)))
            nrm = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(.35, .8))).normalized()
            x = nrm.orthogonal().normalized()
            y = nrm.cross(x)
            t = r.uniform(0, 6.28)
            x, y = x * math.cos(t) + y * math.sin(t), y * math.cos(t) - x * math.sin(t)
            s = size * r.uniform(.65, 1.15) / 2
            q = r.randint(0, 3)
            u, v = q % 2 * .5, q // 2 * .5
            bend = nrm * s * r.uniform(.2, .5)
            B.add('blossom', [c - x * s - y * s, c - y * s + bend, c + x * s - y * s, c + x * s + y * s, c + y * s + bend, c - x * s + y * s], [(0, 1, 4, 5), (1, 2, 3, 4)],
                  [(u, v), (u + .25, v), (u + .5, v), (u + .5, v + .5), (u + .25, v + .5), (u, v + .5)])
    B.flush(name + '-blossom')


def spray(at, blobs, r, dens, flat):
    """Aims inside painted patches: (px, py, half width, half height, metres nearer or farther)."""
    out = []
    f = VIEW.ahead
    d0 = (Vector((*at, 3)) - VIEW.at).dot(f)
    for px, py, rx, ry, dz in blobs:
        for _ in range(max(1, round(rx * ry * dens))):
            a, t = r.uniform(0, 6.28), math.sqrt(r.random())
            out.append(VIEW.away(px + math.cos(a) * t * rx, py + math.sin(a) * t * ry, d0 + dz + r.gauss(0, flat)))
    return out


def limb(at, pts, bend=0):
    """A painted limb: (px, py, radius, metres nearer or farther)."""
    d0 = (Vector((*at, 3)) - VIEW.at).dot(VIEW.ahead)
    return [(VIEW.away(px, py, d0 + dz), rad) for px, py, rad, dz in pts]


def trees():
    r = random.Random(51)
    foot = lambda t, z=0: Vector((*t, z))
    # the big one on the left, its crown running out of the picture to the left and overhead
    L = [[(foot(T1, -.05), .34), (foot(T1, .5), .285)] + limb(T1, [(33, 470, .255, 0), (42, 410, .235, 0), (52, 365, .25, 0)]),
         limb(T1, [(48, 385, .19, 0), (34, 310, .165, -.1), (18, 215, .13, -.2), (2, 120, .10, -.4), (-22, 40, .06, -.6), (-40, -30, .04, -.8)]),
         limb(T1, [(56, 365, .20, 0), (84, 300, .17, .1), (108, 228, .15, .1), (125, 175, .12, .1), (130, 115, .085, .2), (137, 60, .06, .3), (150, -10, .045, .3), (165, -70, .03, .3)]),
         limb(T1, [(84, 318, .13, .1), (118, 240, .125, 0), (160, 190, .10, -.1), (205, 135, .075, -.2), (262, 98, .055, -.3), (330, 62, .042, -.4), (400, 42, .03, -.5), (465, 34, .018, -.5)]),
         limb(T1, [(122, 172, .075, .1), (150, 152, .07, 0), (178, 130, .06, .1), (184, 90, .045, .2), (190, 30, .03, .3), (205, -30, .02, .3)]),
         limb(T1, [(88, 328, .085, 0), (122, 306, .072, -.2), (150, 280, .055, -.4), (182, 256, .035, -.6), (195, 251, .02, -.6)]),
         limb(T1, [(148, 281, .05, -.4), (200, 278, .042, -.5), (240, 258, .032, -.6), (290, 235, .02, -.7), (320, 222, .012, -.7)]),
         limb(T1, [(176, 172, .055, -.1), (205, 158, .048, -.3), (245, 157, .038, -.4), (285, 140, .03, -.5), (345, 118, .02, -.5)]),
         limb(T1, [(74, 285, .05, .1), (62, 245, .042, .3), (42, 215, .034, .4), (24, 172, .028, .5), (12, 140, .022, .6), (5, 100, .015, .6)]),
         limb(T1, [(82, 110, .045, .3), (74, 60, .035, .4), (60, 0, .025, .4), (50, -60, .018, .4)]),
         limb(T1, [(46, 400, .10, 0), (20, 250, .085, -1.6), (-10, 90, .06, -3.0), (-30, -60, .04, -3.8)])]
    blobs = [(40, 25, 70, 45, 0), (125, 25, 60, 40, .2), (215, 25, 70, 45, .2), (300, 25, 70, 40, .1), (375, 20, 60, 35, 0), (440, 40, 45, 35, -.1), (490, 68, 45, 22, -.1), (525, 78, 24, 12, -.1),
             (25, 105, 32, 38, 0), (40, 130, 18, 14, 0), (180, 105, 26, 22, .1), (215, 105, 35, 26, 0), (245, 60, 60, 25, .1), (285, 100, 55, 32, 0), (345, 85, 60, 40, 0), (395, 95, 40, 25, -.1), (420, 105, 18, 12, -.1),
             (300, 145, 45, 22, -.1), (345, 150, 35, 26, -.1), (375, 175, 26, 12, -.1), (210, 185, 24, 26, -.2), (200, 210, 20, 12, -.2), (225, 135, 22, 12, -.1), (318, 195, 32, 20, -.2), (335, 215, 14, 8, -.2),
             (300, 255, 40, 24, -.4), (270, 285, 32, 18, -.4), (330, 275, 18, 18, -.4), (250, 235, 18, 10, -.4), (265, 310, 24, 10, -.4),
             (60, -70, 120, 60, 0), (220, -70, 120, 55, .2), (-90, 40, 70, 90, .8), (-150, 130, 60, 70, 2.4)]
    A = spray(T1, blobs, r, .0115, .55)
    top = foot(T1, 6.6)
    for _ in range(330):                                               # the crown away from the painter's sight
        a, t = r.uniform(0, 6.28), math.sqrt(r.random())
        p = top + Vector((math.cos(a) * t * 4.6 - 1.2, math.sin(a) * t * 4.6 - 1.0, 1.9 * math.sqrt(max(0, 1 - t * t)) + r.uniform(-.9, .3)))
        x, y = VIEW.px(p)
        if not (-20 < x < 560 and -10 < y < 400):
            A.append(p)
    tree('jacaranda-1', L, A, 1, 1750, .56)
    # the round one by the corner
    L = [[(foot(T2, -.05), .30), (foot(T2, .4), .24)] + limb(T2, [(621, 466, .215, 0), (623, 438, .20, 0)]),
         limb(T2, [(622, 440, .085, 0), (614, 405, .065, 0), (603, 372, .045, .2), (575, 350, .04, .4), (540, 345, .025, .5)]),
         limb(T2, [(624, 436, .09, 0), (629, 385, .065, 0), (631, 335, .045, .2), (640, 285, .04, .2), (645, 245, .025, .2)]),
         limb(T2, [(626, 438, .07, 0), (650, 416, .055, -.2), (690, 393, .04, -.5), (730, 372, .035, -.7), (765, 360, .02, -.8)]),
         limb(T2, [(628, 425, .07, 0), (648, 388, .05, -.3), (676, 340, .035, -.6), (712, 300, .025, -.8)]),
         limb(T2, [(622, 430, .08, 0), (605, 390, .06, -1.0), (585, 340, .04, -1.8), (575, 300, .035, -2.2)]),
         limb(T2, [(624, 430, .08, 0), (650, 390, .06, 1.0), (670, 340, .04, 1.8), (690, 290, .025, 2.4)]),
         limb(T2, [(619, 415, .05, 0), (596, 378, .035, .3), (565, 362, .025, .4), (535, 360, .014, .5)]),
         limb(T2, [(640, 425, .04, -.1), (672, 402, .03, -.3), (705, 388, .02, -.4), (742, 382, .012, -.5)])]
    blobs = [(648, 232, 34, 22, 0), (615, 262, 34, 22, 0), (690, 258, 38, 24, 0), (640, 288, 95, 34, 0), (565, 295, 36, 26, 0), (550, 278, 16, 10, 0), (725, 292, 40, 26, 0), (640, 325, 115, 30, 0),
             (555, 345, 36, 28, 0), (600, 352, 42, 18, 0), (740, 335, 42, 28, 0), (765, 355, 26, 24, 0), (700, 356, 60, 20, 0), (745, 378, 24, 12, 0), (690, 392, 12, 10, 0)]
    tree('jacaranda-2', L, spray(T2, blobs, r, .021, 1.35), 2, 1700, .70, .34)
    # the right-hand one, before the library
    L = [[(foot(T3, -.05), .36), (foot(T3, .5), .30)] + limb(T3, [(1222, 450, .28, 0), (1222, 400, .27, 0), (1222, 360, .25, 0)]),
         limb(T3, [(1222, 365, .19, 0), (1223, 300, .155, 0), (1220, 245, .12, .1), (1206, 190, .085, .2), (1192, 135, .055, .2), (1185, 100, .03, .2)]),
         limb(T3, [(1206, 402, .13, 0), (1186, 355, .10, -.1), (1160, 326, .08, -.2), (1128, 309, .062, -.3), (1092, 290, .045, -.4), (1060, 272, .025, -.4)]),
         limb(T3, [(1214, 372, .13, 0), (1200, 325, .10, .1), (1172, 296, .08, .2), (1135, 272, .06, .3), (1098, 245, .04, .3), (1070, 225, .022, .3)]),
         limb(T3, [(1196, 312, .075, .1), (1174, 268, .062, -.2), (1166, 215, .05, -.4), (1145, 175, .035, -.5), (1108, 145, .02, -.5)]),
         limb(T3, [(1232, 370, .12, 0), (1252, 342, .095, -.2), (1285, 324, .075, -.3), (1330, 300, .05, -.4), (1380, 270, .03, -.4)]),
         limb(T3, [(1230, 305, .07, 0), (1250, 280, .055, .2), (1288, 252, .042, .4), (1330, 215, .025, .5)]),
         limb(T3, [(1222, 300, .08, 0), (1236, 230, .065, .8), (1246, 170, .045, 1.4), (1255, 110, .025, 1.7)]),
         limb(T3, [(1220, 350, .10, 0), (1210, 260, .08, -1.2), (1225, 180, .055, -1.9), (1235, 120, .03, -2.3)])]
    blobs = [(1208, 96, 50, 20, 0), (1255, 115, 45, 30, .1), (1150, 115, 55, 24, 0), (1190, 150, 75, 34, 0), (1255, 180, 50, 45, 0), (1105, 155, 40, 26, 0), (1130, 205, 60, 30, 0), (1055, 195, 32, 16, 0),
             (1195, 215, 55, 30, 0), (1060, 235, 48, 24, 0), (1110, 262, 55, 26, 0), (1030, 268, 32, 14, 0), (1165, 255, 36, 24, 0), (1255, 240, 40, 32, 0), (1070, 302, 45, 18, 0), (1130, 312, 32, 14, 0), (1088, 340, 36, 16, 0), (1060, 352, 18, 10, 0),
             (1190, 285, 20, 12, 0), (1330, 140, 60, 55, .2), (1345, 230, 55, 55, .2), (1262, 300, 30, 18, 0), (1390, 290, 35, 30, 0)]
    tree('jacaranda-3', L, spray(T3, blobs, r, .0185, .95), 3, 1350, .60, .32, .012)
    # young ones in the beds of the made-up half
    for i, (x, y) in enumerate(((15.8, 8.5), (14.8, -12.6), (-5.7, -12.9))):
        b = Vector((x, y, 0))
        h = 2.0
        L = [[(b, .13), (b + Vector((.05, .05, h)), .10)]] + [[(b + Vector((.05, .05, h - .1)), .06), (b + Vector((math.cos(a) * .7, math.sin(a) * .7, h + 1)), .045), (b + Vector((math.cos(a) * 1.4, math.sin(a) * 1.4, h + 1.9)), .02)] for a in (i, i + 1.6, i + 3.1, i + 4.7)]
        A = []
        for _ in range(110):
            a, t = r.uniform(0, 6.28), math.sqrt(r.random())
            A.append(b + Vector((math.cos(a) * t * 2.1, math.sin(a) * t * 2.1, h + 1.3 + 1.6 * math.sqrt(1 - t * t) * r.uniform(.3, 1))))
        tree(f'jacaranda-{i + 4}', L, A, 10 + i, 620, .56, .32)
    # fallen bells on the setts
    F = Heap()
    for t, rad, n in ((T1, 5.5, 420), (T2, 4.6, 260), (T3, 4.6, 380), ((15.8, 8.5), 2.6, 90), ((14.8, -12.6), 2.6, 90), ((-5.7, -12.9), 2.6, 90)):
        for _ in range(n):
            a, q = r.uniform(0, 6.28), math.sqrt(r.random()) * rad
            x, y, s, b = t[0] + math.cos(a) * q, t[1] + math.sin(a) * q, r.uniform(.035, .08), r.uniform(0, 6.28)
            if not (WX + .3 < x < EX - .3 and y < NY - .8):
                continue
            c, d = Vector((x, y, .012)), Vector((math.cos(b), math.sin(b), 0)) * s
            e = Vector((-d.y, d.x, 0))
            F.quad('petal', [c - d, c - e * .5, c + d, c + e * .5])
    F.flush('fallen')


# -- roofs, chimneys, sky, rain -------------------------------------------------------------------------------------------------------

def chimney(H, x0, x1, y0, y1, z0, z1, cap='flat', pots=2):
    H.box('stack', (x0, y0, z0), (x1, y1, z1 - .45), skip=(0, 1))
    for a, h in ((.05, .10), (.12, .12), (.20, .14)):
        z = z1 - .45 + {.05: 0, .12: .10, .20: .22}[a]
        H.box('stack', (x0 - a, y0 - a, z), (x1 + a, y1 + a, z + h))
    H.box('wet', (x0 - .21, y0 - .21, z1 - .10), (x1 + .21, y1 + .21, z1 - .075))
    H.box('stack', (x0 - .07, y0 - .07, z0 + 1.1), (x1 + .07, y1 + .07, z0 + 1.25))
    t = z1 - .08
    if cap == 'flat':
        q = .12
        V = [(x0 - .15, y0 - .15, t), (x1 + .15, y0 - .15, t), (x1 + .15, y1 + .15, t), (x0 - .15, y1 + .15, t), (x0 + q, y0 + q, t + .2), (x1 - q, y0 + q, t + .2), (x1 - q, y1 - q, t + .2), (x0 + q, y1 - q, t + .2)]
        H.add('stack', V, BOX[1:])
        n = pots
        for k in range(n):
            f = (k + .5) / n
            p = (x0 + (x1 - x0) * f, (y0 + y1) / 2, t + .18) if x1 - x0 > y1 - y0 else ((x0 + x1) / 2, y0 + (y1 - y0) * f, t + .18)
            H.turned('stack', p, [(.14, 0), (.11, .3), (.13, .34), (.10, .36)], 10)
    else:
        c = ((x0 + x1) / 2, (y0 + y1) / 2)
        s = (x1 - x0) / 2 * 1.414 + .1
        H.turned('stack', (*c, t), [(s, 0), (s * .84, .28), (s * .62, .56), (s * .36, .80), (s * .1, .98), (0, 1.0)], 4, False)
        for k in range(4):                                             # sunk panels with ribs between
            a = math.tau * k / 4 + math.pi / 4
            H.rod('stack', (c[0] + math.cos(a) * s * .93, c[1] + math.sin(a) * s * .93, z0), (c[0] + math.cos(a) * s * .93, c[1] + math.sin(a) * s * .93, z1 - .45), .1, 6)
        for f in (.5,):
            for p, q in (((x0 + (x1 - x0) * f, y0 - .02), (.07, .03)), ((x1 + .02, y0 + (y1 - y0) * f), (.03, .07))):
                H.box('stack', (p[0] - q[0], p[1] - q[1], z0 + 1.2), (p[0] + q[0], p[1] + q[1], z1 - .45), skip=(0, 1))


def roofs():
    H = Heap()
    e, zw, zn = 12.05, 14.2, 14.7
    rw, rn, re_ = -26.4, NY + 4, EX + 4
    lead = lambda p, q: H.rod('lead', p, q, .09, 6)
    # west, north (in two halves beside the library) and east, each a plain pitched roof behind its parapet
    H.quad('slate', [(WX - .3, SY - .4, e), (WX - .3, rn, e), (rw, rn, zw), (rw, SY - .4, zw)], [(y / 5, d / 6) for y, d in ((0, 0), (49.8, 0), (49.8, 4.5), (0, 4.5))])
    lead((rw, SY - .4, zw), (rw, rn, zw))
    for x0, x1 in ((WX - 4, -14.05), (6.35, EX + 4)):
        H.quad('slate', [(x1, NY + .3, e), (x0, NY + .3, e), (x0, rn, zn), (x1, rn, zn)][::-1], [(x / 5, d / 6) for x, d in ((x1, 4.6), (x0, 4.6), (x0, 0), (x1, 0))])
        lead((x0, rn, zn), (x1, rn, zn))
    H.quad('slate', [(-14.05, rn - .2, 12.6), (6.35, rn - .2, 12.6), (6.35, rn, zn), (-14.05, rn, zn)])
    H.quad('slate', [(EX + .3, SY - .4, e), (EX + .3, rn, e), (re_, rn, zw), (re_, SY - .4, zw)][::-1], [(y / 5, d / 6) for y, d in ((0, 4.5), (49.8, 4.5), (49.8, 0), (0, 0))])
    lead((re_, SY - .4, zw), (re_, rn, zw))
    # the higher piece beside the library and its little stone gable
    g0, g1, gm, gy, gt = -14.05, -12.05, -13.05, NY - .75, 14.35
    H.add('stack', [(g0, gy, 12.2), (g1, gy, 12.2), (g1, gy, 12.75), (gm, gy, gt), (g0, gy, 12.75)], [(0, 1, 2, 3, 4)])
    for a, s in ((g0, -1), (g1, 1)):
        d = Vector((gm - a, 0, gt - 12.75))
        for w, m, q in ((.0, 'stack', .14), (.14, 'wet', .03)):
            p0, p1 = Vector((a + s * .10, gy - .12, 12.62 + w)), Vector((gm, gy - .12, gt + .02 + w))
            V = [p0, p1, p1 + Vector((0, 0, q)), p0 + Vector((0, 0, q))]
            V += [v + Vector((0, .3, 0)) for v in V]
            F = [(0, 1, 2, 3), (7, 6, 5, 4), (3, 2, 6, 7), (0, 4, 5, 1), (0, 3, 7, 4)]
            H.add(m, V, F if s < 0 else [f[::-1] for f in F])
        b = [(a, gy, 12.75), (gm, gy, gt), (gm, rn, gt), (a, rn, 12.75)]
        H.quad('slate', b if s > 0 else b[::-1])
    H.quad('slate', [(-17.9, NY + 2.2, 13.75), (-10.0, NY + 2.2, 13.75), (-10.0, rn + .2, 15.55), (-17.4, rn + .2, 15.55)])
    H.quad('slate', [(-17.9, NY + 2.2, 13.75), (-17.4, rn + .2, 15.55), (-17.9, rn + .2, 12.2)])
    H.quad('slate', [(-17.9, NY + 2.2, 12.6), (-10.0, NY + 2.2, 12.6), (-10.0, NY + 2.2, 13.75), (-17.9, NY + 2.2, 13.75)])
    lead((-17.4, rn + .2, 15.55), (-10.0, rn + .2, 15.55))
    H.quad('stone', [(g0, gy, 12), (g0, rn, 12), (g0, rn, 12.8), (g0, gy, 12.8)][::-1])
    # closed at the back, so no light comes through under the slates
    for p, q, z in (((rw, SY - .4), (rw, rn), zw), ((re_, SY - .4), (re_, rn), zw), ((rw, rn), (-14.05, rn), zn), ((-4.55, rn), (re_, rn), zn)):
        H.quad('shade', [(*p, 0), (*q, 0), (*q, z), (*p, z)])
    # chimneys, the first three as painted
    chimney(H, -25.0, -23.8, 14.9, 16.1, 12.1, 16.1)
    chimney(H, -25.0, -23.9, 20.65, 21.25, 12.1, 14.35, pots=0)
    chimney(H, -24.85, -23.95, 23.95, 24.85, 12.1, 15.05, 'dome')
    for x0, x1, y0, y1 in ((-25.4, -24.2, -12, -9.6), (-25.4, -24.2, 1.2, 3.0), (24, 25.2, -12, -9.8), (24, 25.2, 4, 6), (24, 25.2, 17, 19), (13.6, 15.8, NY + 1.6, NY + 2.6)):
        chimney(H, x0, x1, y0, y1, 12.1, 15.4)
    H.flush('roofs')


def sky_dome():
    n, k = 48, 14
    H, c, r = Heap(), Vector((0, 0, -4)), 130
    V, T = [], []
    for j in range(k + 1):
        e = -.05 + (math.pi / 2 + .05) * j / k
        for i in range(n + 1):
            a = math.tau * i / n
            V.append(c + Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e))) * r)
            T.append((i / n * 2, max(0.002, min(.998, e / 1.571))))
    F = [(j * (n + 1) + i, (j + 1) * (n + 1) + i, (j + 1) * (n + 1) + i + 1, j * (n + 1) + i + 1) for j in range(k) for i in range(n)]
    H.add('sky', V, F, T, smooth=True)
    H.quad('soil', [(-130, -130, -.4), (130, -130, -.4), (130, 130, -.4), (-130, 130, -.4)])
    H.flush('sky')


def falling():
    """Rain round the painter: rings of see-through cards."""
    H = Heap()
    for rad, n, high, tile in ((3.4, 8, 5.5, 1.9), (6.5, 10, 9, 3.2), (13, 12, 15, 5.5)):
        for k in range(n):
            a, b = math.tau * (k + rad) / n, math.tau * (k + 1.04 + rad) / n
            P = [Vector((VIEW.at.x + math.sin(q) * rad, VIEW.at.y + math.cos(q) * rad, 0)) for q in (a, b)]
            if any(not (WX < p.x < EX and SY < p.y < NY - 1.2) for p in P):
                continue
            w = (P[1] - P[0]).length
            up = Vector((0, 0, high))
            u, v = k * .37, k * .61
            H.quad('streaks', [P[0], P[1], P[1] + up, P[0] + up], [(u, v), (u + w / tile, v), (u + w / tile, v + high / tile), (u, v + high / tile)])
    r = random.Random(77)                                              # drops bursting on the stones
    for i in range(5200):
        x, y = r.uniform(WX + .3, EX - .3), r.uniform(SY + .3, NY - .6)
        if i > 2400:                                                   # most of them where the painter looks
            a, q = VIEW.yaw + r.uniform(-.6, .6), r.uniform(3, 26)
            x, y = VIEW.at.x + math.sin(a) * q, VIEW.at.y + math.cos(a) * q
            if not (WX + .3 < x < EX - .3 and y < NY - 1.2):
                continue
        if math.hypot(x - VIEW.at.x, y - VIEW.at.y) < 2:
            continue
        for k in range(2):
            a, s = r.uniform(0, 6.28), r.uniform(.004, .013)
            d = Vector((math.cos(a), math.sin(a), 0))
            c = Vector((x, y, .004)) + d * s
            H.quad('splash', [c, c + d * s * 1.2, c + d * s * 2.2 + Vector((0, 0, s * 2.4)), c + d * s * 1.6 + Vector((0, 0, s * 2.4))])
    o = H.flush('rain')
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False


# -- light ----------------------------------------------------------------------------------------------------------------------------

def soft(*a):
    """An area light that does not show in the wet stone."""
    o = area(*a)
    o.visible_glossy = False
    return o


def lights():
    warm = '#ffcda6'
    # the cloisters behind the arched windows, spilling over the sills
    for u in (14.8, 18.2, 22.2):
        point(WEST(u, 1.2, 4.3), 17, warm, .16, 'cloister')
    for W, us in ((WEST, (-16, -8, -.5, 3.8)), (NORTH, (-17.4, -2.8, 3, 10, 17)), (EAST, (-14.5, 5.5, 13, 20.5))):
        for u in us:
            point(W(u, 1.2, 4.3), 44 if W is NORTH else 24, warm, .16, 'cloister')
    for u in (7.9, 9.1, 12.1):
        point(PORCH(u, 3.5, 3.9), 16, warm, .16, 'hall')
    point(PORCH(9.3, .9, 4.0), 44, warm, .14, 'vault')
    point(PORCH(8.8, 1.0, 8.6), 10, warm, .12, 'over-porch')
    # the library: rows of tubes
    for z, w0, p in ((4.1, 1.0, 86), (8.05, 1.0, 108), (11.85, .2, 138)):
        soft((-9.3, NY + w0 + 3, z), (-9.3, NY + w0 + 3, 0), (8, 6), p, '#ffe4d2', 'library')
    for x, wide, p in ((-13.2, .5, 8), (-10.3, .9, 14), (-8.3, .6, 11), (-6.3, .5, 7)):
        area((x, NY - .6, 2.2), (x, NY - 9, 1.4), (wide, 3.4), p, '#ffe2d2', 'library-spill')
    # what the lit openings throw on the wet setts
    area(PORCH(10.7, 2.2, 2.4), PORCH(10.7, -9, .8), (.8, 3.0), 6.5, '#ffd9b0', 'porch-spill')
    area(PORCH(9.0, 2.6, 2.4), PORCH(9.0, -9, .8), (.4, 3.0), 2.5, '#ffd9b0', 'porch-spill')
    for u in (17.05, 19.0, 21.6):
        area(WEST(u, .2, 2.9), WEST(u, -9, .8), (.7, 2.2), 3.2, '#ffd9b0', 'arcade-spill')
    area(NORTH(-16.9, .1, 2.6), NORTH(-16.9, -9, .8), (.6, 1.9), 4.5, '#ffd9b0', 'window-spill')
    soft((-6, NY + .2, 13.6), (-6, NY + 3, 13.4), (8, .8), 30, '#9a80f0', 'violet')
    for x, y in ((-5.7, -12.9), (14.8, -12.6), (15.8, 8.5)):             # a little of the lamps' light on the beds
        soft((x, y, 2.4), (x, y, 0), (4.8, 3.4), 55, '#ffd8b0', 'bed-light')
    # the cafe
    for u in (-7.4, -4.1, -.8):
        point(EAST(u, 2.0, 2.9), 90, warm, .16, 'cafe')
    soft(EAST(-4.1, -.3, 2.0), EAST(-4.1, -6, 0), (8, 2.6), 60, warm, 'cafe-spill')
    # the evening sky: cool from above, a little warmth thrown back by the wet ground
    soft((-2, 4, 24), (-6, 8, 0), (44, 44), 8600, '#bdb8c8', 'sky-light')
    soft((9, -5, 21), (-9, 19, 4), (36, 24), 10300, '#c9c0c2', 'sky-fill')
    soft((-2, 6, .3), (-2, 6, 9), (38, 34), 1500, '#bab2b6', 'ground-glow')
    sky('#3a3850', .3)


def build():
    start()
    surfaces()
    ground()
    west_wing()
    porch()
    north_wing()
    library()
    east_wing()
    south_side()
    roofs()
    trees()
    sky_dome()
    falling()
    lights()
    way('library', (-9.38, NY - .1, 0), 180, 'door-library-w', (1.8, 2.24))
    bpy.context.scene.cycles.transparent_max_bounces = 40


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    build()
    tris = sum(len(p.vertices) - 2 for o in bpy.data.objects if o.type == 'MESH' for p in o.data.polygons)
    print(f'{ID}: built in {time.time() - t:.0f}s, {tris} triangles, {len(bpy.data.materials)} surfaces')
    if len(sys.argv) > 1:
        eye = VIEW
        if len(sys.argv) > 4:                                          # x,y,z,yaw,pitch: look from somewhere else
            x, y, z, yaw, pitch = map(float, sys.argv[4].split(','))
            eye = View((x, y, z), yaw, pitch, 800)
        shoot(eye, sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, float(sys.argv[3]) if len(sys.argv) > 3 else 1)
        print(f'shot at {time.time() - t:.0f}s')
