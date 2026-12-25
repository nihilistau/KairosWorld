"""The street above the city on a rainy evening: a wet road between tiled two-storey houses, warm lamps, and the suburbs
running out to the lit towers.

The street runs north (y) with its middle on x = 0; the footpaths are at z = 0 and the road lies .1 lower. The painter floats
eight metres up over the tiled roof of the house on the left and looks north and a little east. People can walk from
y = -30 to 30, fence to fence. The houses on the right stand a few degrees off the street, as the painting has them.
"""
import math
import random

import numpy as np

from kit import *

ID = 'shannon-world'
VIEW = View((-9.161, -22, 8.121), 19.423, -.875, 1247.6)
R = random.Random(23)
KERB, FENCE, DROP = 3.25, 5.09, -.1                       # half the road, the fences, the road's height
LANE = (-17.6, -13.2)                                      # the lane on the east side
END = 30.0                                                 # as far as people can walk
LAMP_Y = [6.93 + 25.8 * k for k in range(9)]
NEAR_EAVE = (-7.817, -10.52, 6.113)                        # the roof corner in front of the painter
PITCH = .448


# -- frames: every wall has its own way of counting: u along it, w behind it, z up -----------------------------------------

class Frame:
    def __init__(self, at, along, side, up=0):
        """side: 1 if what lies behind the wall is on the left when looking along it, -1 on the right."""
        d = Vector((along[0], along[1], 0)).normalized()
        self.o, self.d, self.n, self.side = Vector((at[0], at[1], up)), d, Vector((-d.y, d.x, 0)) * side, side

    def __call__(self, u, w=0, z=0):
        return self.o + self.d * u + self.n * w + Vector((0, 0, z))

    def hit(self, px, py, w=0):
        """Where the painting's pixel meets the plane w behind the wall: (u, z)."""
        r = VIEW.ray(px, py)
        p = VIEW.at + r * ((w - (VIEW.at - self.o).dot(self.n)) / r.dot(self.n))
        return (p - self.o).dot(self.d), p.z

    def side_wall(self, u, far):
        """The wall that runs back from this one at u; far: True for the end with the larger u."""
        f = Frame((0, 0), (1, 0), 1)
        f.o, f.d, f.n, f.side = self(u), self.n.copy(), (-self.d if far else self.d.copy()), self.side if far else -self.side
        return f


WORLD = Frame((0, 0), (1, 0), 1)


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

    def box(self, m, a, b, W=WORLD, skip=(), cell=None):
        """A box in a wall's frame. skip: faces to leave out: 0 under, 1 top, 2 front (small w), 3 high u, 4 back, 5 low u."""
        (u0, w0, z0), (u1, w1, z1) = a, b
        L = [(u, w, z) for z in (z0, z1) for u, w in ((u0, w0), (u1, w0), (u1, w1), (u0, w1))]
        uv = [cell] * 8 if cell else None
        return self.add(m, [W(*p) for p in L], [f for i, f in enumerate(BOX) if i not in skip], uv, flip=W.side < 0, local=L)

    def quad(self, m, pts, uv=None):
        return self.add(m, pts, [tuple(range(len(pts)))], uv)

    def pane(self, m, W, u0, u1, z0, z1, w=0, uv=None):
        """An upright rectangle in a wall's frame, facing out."""
        L = [(u0, w, z0), (u1, w, z0), (u1, w, z1), (u0, w, z1)]
        return self.add(m, [W(*p) for p in L], [(0, 1, 2, 3)], uv, flip=W.side < 0, local=L)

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

    def rod(self, m, p, q, r, sides=6, r2=None, caps=False):
        p, q = Vector(p), Vector(q)
        d = (q - p).normalized()
        a = d.orthogonal().normalized()
        b = d.cross(a)
        V = [c + (a * math.cos(t) + b * math.sin(t)) * k for c, k in ((p, r), (q, r2 or r)) for t in (math.tau * k / sides for k in range(sides))]
        F = [(k, (k + 1) % sides, (k + 1) % sides + sides, k + sides) for k in range(sides)]
        if caps:
            F += [tuple(range(sides))[::-1], tuple(range(sides, 2 * sides))]
        ln = (q - p).length
        T = [(j / sides * math.tau * r / MATS[m]['size'][0], z / MATS[m]['size'][1]) for z in (0, ln) for j in range(sides)]
        return self.add(m, V, F, T, smooth=True)

    def turned(self, m, at, profile, sides=14, smooth=True, tilt=None):
        """A round thing standing at `at` from (radius, height) pairs."""
        at = Vector(at)
        V = [at + (tilt or (lambda q: q))(Vector((r * math.cos(t), r * math.sin(t), z))) for r, z in profile for t in (math.tau * k / sides for k in range(sides))]
        F = [(i * sides + k, i * sides + (k + 1) % sides, (i + 1) * sides + (k + 1) % sides, (i + 1) * sides + k) for i in range(len(profile) - 1) for k in range(sides)]
        return self.add(m, V, F, smooth=smooth)

    def flush(self, name):
        if not self.v:
            return None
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


def origin(ob, at):
    """Move an object's origin without moving the object."""
    ob.data.transform(Matrix.Translation(-Vector(at)))
    ob.location = at
    return ob


# -- surfaces ----------------------------------------------------------------------------------------------------------

GREY = ([0, 1, 4, 10, 23, 33, 50, 70, 92, 125, 160, 187, 208, 229, 244], [0, .002, .005, .01, .02, .03, .05, .08, .12, .2, .35, .6, 1, 2, 4])


def seen(a):
    """What a glowing picture (glow 1) must hold so that the camera's film shows the colours a (0 to 1)."""
    x = np.interp(np.asarray(a, np.float32) * 255, *GREY)
    return np.clip(np.where(x <= .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055), 0, 1).astype(np.float32)


def gloss(name, a):
    """Give a surface a roughness picture."""
    nt = MATS[name].node_tree
    t, c = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeSeparateColor')
    t.image = image(name + '-rough', a, data=True)
    nt.links.new(t.outputs['Color'], c.inputs['Color'])
    nt.links.new(c.outputs['Green'], nt.nodes['Principled BSDF'].inputs['Roughness'])


def ior(name, v):
    MATS[name].node_tree.nodes['Principled BSDF'].inputs['IOR'].default_value = v


def surfaces():
    c, h, r = asphalt()
    mat('road', tex=c, height=h, depth=1.3, rough=.2, size=(6.5, 13))
    gloss('road', r)
    ior('road', 3.0)
    c, h, r = slabs()
    mat('slabs', tex=c, height=h, depth=1.3, size=(1.8, 3.6))
    gloss('slabs', r)
    ior('slabs', 2.2)
    c, h = cobbles()
    mat('cobbles', tex=c, height=h, depth=1.6, rough=.34, size=(2, 2))
    chips = np.clip(noise(512, 512, 70, 5, 3) * 5 - 3.1, 0, 1)
    stone = .5 + (noise(512, 512, 10, 5, 4) - .5) * .3 + (noise(512, 512, 90, 6, 2) - .5) * .3 - .16 * chips
    grit = noise(512, 512, 110, 6, 2) - .8 * chips
    mat('kerb', '#434044', .22, tex=stone, height=grit, depth=.4, size=(1.5, 1.5))
    mat('worn', '#8f8a90', .1, tex=.5 + (noise(512, 512, 26, 7, 3) - .5) * 1.1, size=(1.5, 1.5))
    for n_ in ('kerb', 'worn'):
        ior(n_, 2.2)
    mat('cap', '#7d7068', .42, tex=stone, height=grit, depth=.5, size=(.8, .8))
    c, h = iron_cover()
    mat('cover', tex=c, height=h, depth=2.6, rough=.2, size=1)
    ior('cover', 2.2)
    mat('soil', '#33352a', .7, tex=np.clip(stone * 1.0 + (noise(512, 512, 60, 7, 2) - .5) * .5, 0, 1), size=(3, 3))
    # walls: render with rain runs
    run, grain = painted_brick()
    mat('cream', '#7a6f65', .62, tex=run, height=grain, depth=1.5, size=(4, 4))
    mat('tan', '#5e5650', .62, tex=run[:, ::-1], height=grain[:, ::-1], depth=1.5, size=(4, 4))
    mat('greywall', '#6f6b6e', .62, tex=run, height=grain, depth=1.5, size=(4, 4))
    c, h = bricks('#6a4438', '#4b3029', '#5c544f')
    mat('brick', tex=c, height=h, depth=1.6, rough=.6, size=(1.8, 1.8))
    c, h = bricks('#836453', '#604a40', '#6a5f58')
    mat('post', tex=c, height=h, depth=1.3, rough=.5, size=(1.8, 1.8))
    p, h = wood('#5f544f', '#8a7b72', 512, 256, seed=3, rings=4)
    p = p * .66
    mat('paling', tex=np.rot90(p), rough=.42, size=(.3, 1.4))
    mat('boards', tex=np.clip(weatherboards() * np.array([1.02, .92, .78]), 0, 1), rough=.55, size=(2, 2))
    # roofs
    for name, tones in (('tile-red', ('#643832', '#502c28', '#74463f', '#563c3b', '#422826')), ('tile-slate', ('#525a78', '#454c68', '#626a86', '#4d546c', '#3f4558'))):
        c, h, r = tile_field(tones, 7 if name == 'tile-red' else 8)
        mat(name, tex=c, height=h, depth=2.2, size=(2.4, 2.64))
        gloss(name, r)
    c, r = one_tile()
    mat('tile-near', tex=c, size=1)
    gloss('tile-near', r)
    c, h, r = slate_field()
    mat('slate', tex=c, height=h, depth=2.6, size=(2.7, 2.4))
    gloss('slate', r)
    mat('slate-lee', tex=c * .45, rough=.8, size=(2.7, 2.4))     # its side towards the street lamps, seen along its face
    # joinery and metal
    mat('trim', '#8f8f9b', .35, tex=.5 + (stone - .5) * .5, size=(2, 2))
    mat('gutter', '#8f8f9c', .28, metal=.15)
    mat('wetline', '#a7a4b4', .14, glow=.035)
    mat('dark', '#2a2729', .45)
    mat('awning', '#33373f', .3, tex=.5 + (noise(256, 256, 8, 13, 3, (.4, 3)) - .5) * .4, size=(1, 1), metal=.2)
    mat('pole', '#8d8884', .3, metal=.4)
    mat('panes', tex=panes(), rough=.07, glow=1, size=1)
    mat('door', '#5a3f35', .4, tex=.5 + (noise(256, 256, 6, 14, 3, (.3, 3)) - .5) * .4, size=(1, 2))
    mat('bulb', '#ffe0b0', glow=9)
    mat('lens', '#ffa25c', glow=11)
    # plants
    mat('leaf', tex=leaves(), rough=.42, size=1, glow=.055)
    mat('core', tex=thicket(), rough=.8, size=(1.1, 1.1), glow=.05)
    mat('bark', '#4a3f37', .8, tex=.5 + (noise(256, 256, 8, 15, 4, (.4, 3)) - .5) * .8, size=(.6, 1.2))
    # far away
    mat('far', tex=haze_table(), rough=1, glow=1, size=1)
    mat('halo', tex=halo(), rough=1, glow=.9, size=1)
    dull('halo')
    mat('lights', tex=dots(), rough=1, glow=1.5, size=1)
    mat('towers', tex=facades(), rough=1, glow=1, size=1)
    mat('sky', tex=clouds(), rough=1, glow=1, size=1)
    for n in ('far', 'towers', 'sky', 'lights'):          # they give their own light and take none
        dull(n)
    mat('falling', tex=streaks(), rough=.5, glow=1, size=1)
    # things on the street
    mat('car', '#3f4656', .16, metal=.4, coat=.8)
    mat('car2', '#6d3a38', .16, metal=.3, coat=.8)
    mat('glass', '#1c1e27', .05, coat=.5)
    mat('rubber', '#17171a', .7)
    mat('stripes', tex=stripes(), rough=.35, size=(1.2, .3))
    mat('amber', '#ff9a3a', glow=7)
    mat('red', '#ff4a3a', glow=3)
    mat('letters', '#e9e4da', .5, glow=.12)


def dull(name):
    """Turn a picture into pure light."""
    nt = MATS[name].node_tree
    p = nt.nodes['Principled BSDF']
    for l in list(p.inputs['Base Color'].links):
        nt.links.remove(l)
    p.inputs['Base Color'].default_value = (0, 0, 0, 1)
    p.inputs['Specular IOR Level'].default_value = 0


def asphalt():
    """Wet road, 6.5 x 13 m: patched asphalt with puddles that lie long across it. (colour, height, roughness)"""
    n = 1024
    big = noise(n, n, 8, 51, 6, (1.5, .5)) * .5 + noise(n, n, 22, 52, 4, (2, .7)) * .5
    fine = noise(n, n, 160, 53, 2)
    mid = noise(n, n, 24, 54, 4)
    rag = noise(n, n, 60, 56, 3, (1.6, .8))
    pud = np.clip((big + (mid - .5) * .2 + (rag - .5) * .14 - .47) * 16, 0, 1)   # water with torn edges
    r = np.random.default_rng(4)
    grit = np.clip(r.normal(.5, .22, (n, n)), 0, 1).astype(np.float32)
    grit = (grit + np.roll(grit, 1, 1)) / 2                # the stones in it, a centimetre and less
    c = mix('#16171d', '#2f3038', np.clip(mid * .5 + fine * .3 + (grit - .5) * .9 * (1 - .6 * pud) + .1, 0, 1))
    Y, X = np.mgrid[0:n, 0:n] / n
    seam = np.ones((n, n), np.float32)
    bend_ = (noise(n, n, 9, 57, 4) - .5) * .03
    for y in (.06, .13, .22, .31, .41, .47, .58, .66, .77, .9):        # joints across, some of them half worn away, and one down the middle
        gone = 2.5 * np.clip(noise(n, n, 6, 300 + int(y * 100), 2) - (.62 if y in (.13, .41, .66, .9) else .48), 0, 1) * 8
        seam = np.minimum(seam, np.clip(np.abs(Y - y - bend_ * (.3 if y in (.13, .41, .66, .9) else 1)) * n / 2.4 + gone, .2, 1))
    seam = np.minimum(seam, np.clip(np.abs(X - .5 - bend_ * .2) * n / 2, .3, 1))
    crack = np.abs(noise(n, n, 6, 58, 5) - .5)             # fine cracks that wander over it
    seam = np.minimum(seam, np.clip(crack / .009 + 3 * np.clip(noise(n, n, 5, 59, 2) - .45, 0, 1), .25, 1))
    for _ in range(5):                                     # patches where the road was opened
        x, y, w, h = r.uniform(.05, .7), r.uniform(.05, .8), r.uniform(.1, .28), r.uniform(.05, .14)
        m = (X > x) & (X < x + w) & (Y > y) & (Y < y + h)
        c[m] *= r.uniform(.72, .9)
    c = c * (seam * (1 - .3 * pud))[..., None]
    height = (1 - pud) * (.2 + .4 * fine + .4 * mid + .5 * seam + .16 * grit) + .10 * noise(n, n, 22, 55, 2)
    rough = pud * .04 + (1 - pud) * (.13 + .2 * mid + .1 * fine)
    return np.clip(c, 0, 1), height, np.clip(rough, 0, 1)


def slabs():
    """Footpath slabs, .9 m, two across. (colour, height, roughness)"""
    n, r = 1024, np.random.default_rng(6)
    Y, X = np.mgrid[0:n, 0:n] / n
    gx, gy = X * 2, Y * 4
    tone = r.uniform(.8, 1.12, (4, 2))[gy.astype(int), gx.astype(int)]
    e = np.minimum(np.minimum(gx % 1, 1 - gx % 1) * n / 2, np.minimum(gy % 1, 1 - gy % 1) * n / 4)
    line = np.clip(e / 5, 0, 1)
    k = noise(n, n, 6, 61, 5)
    f = noise(n, n, 150, 62, 2)
    c = mix('#1b1b20', '#2d2d32', np.clip(k * .8 + f * .3, 0, 1)) * (tone * (.45 + .55 * line))[..., None]
    wet = np.clip((k + (noise(n, n, 40, 63, 3) - .5) * .2 - .44) * 14, 0, 1)
    tilt = r.uniform(0, .5, (4, 2))[gy.astype(int), gx.astype(int)] * (gx % 1)
    return np.clip(c * (1 - .2 * wet)[..., None], 0, 1), line * .6 + (f * .2 + k * .2 + tilt) * (1 - .7 * wet), np.clip(.42 - .17 * wet + .1 * f, .05, 1)


def iron_cover():
    """A round cast iron cover seen from above: a rim, a ring of bars and a chequer, worn bright on top. (colour, height)"""
    n = 256
    y, x = (np.mgrid[0:n, 0:n] + .5) / n * 2 - 1
    q, t = np.hypot(x, y), np.arctan2(y, x)
    up = ((np.floor(x * 7) + np.floor(y * 7)) % 2) * (np.minimum(np.abs((x * 7) % 1 - .5), np.abs((y * 7) % 1 - .5)) < .36)
    bars = (np.abs((t / math.tau * 32) % 1 - .5) < .3).astype(float)
    h = np.where(q > .93, 1, np.where(q > .88, 0, np.where(q > .72, bars, np.where(q > .68, 0, up))))
    from scipy.ndimage import gaussian_filter
    h = gaussian_filter(h.astype(np.float32), .9)
    k = noise(n, n, 14, 65, 4)
    return mix('#141316', '#37343a', np.clip(h * (.45 + .7 * k), 0, 1)), h + .15 * noise(n, n, 60, 66, 2)


def painted_brick():
    """Painted brick, 4 x 4 m: courses that just show, rain runs, blotches, a few cracks. (grey picture, height)"""
    n, r = 1024, np.random.default_rng(13)
    X, Y = np.meshgrid(np.arange(n) / n, np.arange(n) / n)
    rows, cols = 46, 16
    wob = (noise(n, n, 26, 8, 3) - .5) * .12
    v = Y * rows + wob
    j = np.floor(v).astype(int) % rows
    u = X * cols + (j % 2) * .5 + wob
    i = np.floor(u).astype(int) % cols
    e = np.minimum(np.minimum(u % 1, 1 - u % 1) * n / cols, np.minimum(v % 1, 1 - v % 1) * n / rows)
    line = np.clip((e - .6) / 2.2, 0, 1)
    tone = r.uniform(-.06, .06, (rows, cols))[j, i]
    stain = noise(n, n, 4, 9, 5) - .5
    runs = np.clip(noise(n, n, 30, 10, 3, (.5, 9)) * 3 - 1.7, 0, 1) * np.clip(noise(n, n, 5, 11, 2) * 2.4 - .8, 0, 1)
    crack = np.clip(1 - np.abs(noise(n, n, 5, 12, 5) - .5) / .0022, 0, 1) * (noise(n, n, 4, 14, 2) > .6)
    flake = np.clip(noise(n, n, 22, 15, 4) * 6 - 4, 0, 1)
    g = .5 + tone * line + stain * .26 - .15 * (1 - line) - .13 * runs - .22 * crack - .12 * flake + (noise(n, n, 160, 16, 2) - .5) * .09
    return g, line * .8 + .35 * noise(n, n, 120, 17, 2) + tone * 2 - .5 * crack - .3 * flake


def cobbles():
    n, r = 1024, np.random.default_rng(16)
    Y, X = np.mgrid[0:n, 0:n] / n
    row = np.floor(Y * 14).astype(int)
    gx = X * 9 + (row % 2) * .5
    e = np.minimum(np.minimum(gx % 1, 1 - gx % 1) * n / 9, np.minimum(Y * 14 % 1, 1 - Y * 14 % 1) * n / 14)
    dome = np.clip(e / 16, 0, 1) ** .5 * .5 + .5 * noise(n, n, 34, 21, 3) + .4 * r.random((14, 9))[row, gx.astype(int) % 9]
    tone = r.uniform(.7, 1.15, (14, 9))[row, gx.astype(int) % 9]
    c = mix('#39363c', '#5d5759', noise(n, n, 9, 17, 4)) * (tone * (.35 + .65 * np.clip(e / 5, 0, 1)))[..., None]
    return np.clip(c, 0, 1), dome


def bricks(a, b, mortar):
    n, r = 1024, np.random.default_rng(12)
    Y, X = np.mgrid[0:n, 0:n] / n
    rows, cols = 21, 8
    row = np.floor(Y * rows).astype(int)
    gx = X * cols + (row % 2) * .5
    e = np.minimum(np.minimum(gx % 1, 1 - gx % 1) * n / cols, np.minimum(Y * rows % 1, 1 - Y * rows % 1) * n / rows)
    line = np.clip((e - 1.5) / 2.5, 0, 1)
    t = r.random((rows, cols))[row, gx.astype(int) % cols]
    c = mix(a, b, np.clip(t * .8 + noise(n, n, 40, 18, 3) * .4 - .1, 0, 1))
    return mix(np.array(linear_free(mortar), np.float32) * .7, (1, 1, 1), np.zeros((n, n))) * (1 - line[..., None]) + c * line[..., None], line


def weatherboards():
    n = 512
    Y, X = np.mgrid[0:n, 0:n] / n
    g = (Y * 14) % 1
    a = mix('#7d6654', '#a68a70', noise(n, n, 10, 19, 4, (6, .5)))
    return a * (np.clip((1 - g) * 9, .25, 1) * (.8 + .2 * g))[..., None]


def tile_field(tones, seed):
    """Eight by eight interlocking tiles for roofs that are not close by. (colour, height, roughness)"""
    n, r = 1024, np.random.default_rng(seed)
    Y, X = np.mgrid[0:n, 0:n] / n
    gx, gy = X * 8, (1 - Y) * 7.9999                          # gy counts up the roof
    i, j = gx.astype(int), gy.astype(int)
    pal = np.array([linear_free(t) for t in tones], np.float32)
    pick = r.choice(len(tones), (8, 8), p=[.34, .24, .16, .14, .12])
    c = pal[pick[j, i]] * r.uniform(.85, 1.15, (8, 8))[j, i][..., None]
    fx, fy = gx % 1, gy % 1
    roll = np.where(fx < .42, np.sin(np.clip(fx / .42, 0, 1) * math.pi) ** .8, .22 * np.sin((fx - .42) / .58 * math.pi))
    shade = np.clip(np.minimum(fx, 1 - fx) * 22, .3, 1) * np.clip(fy * 14, .35, 1) * np.clip(.45 + (1 - fy) * 9, 0, 1)
    k = noise(n, n, 20, seed + 60, 4)
    c = c * (shade * (.72 + .5 * k))[..., None]
    lip = np.exp(-((fy - .1) / .035) ** 2) * np.clip(noise(n, n, 44, seed + 62, 3) * 6 - 3.1, 0, 1) + .6 * np.exp(-((fx - .2) / .05) ** 2) * np.clip(noise(n, n, 30, seed + 63, 3) * 6 - 3.6, 0, 1)      # wet light on their feet and rolls
    moss = np.clip((noise(n, n, 5, seed + 61, 4) - .56) * 6, 0, .6)[..., None]
    c = c * (1 - moss) + c.mean(2, keepdims=True) * np.array([.95, .98, .95], np.float32) * moss
    c = c + lip[..., None] * np.array(linear_free('#a7a2ae'), np.float32) * .42
    return np.clip(c, 0, 1), roll * .9 + .1 * k, np.clip(.2 + .22 * k + .1 * r.random((8, 8))[j, i], 0, 1)


def slate_field():
    """Old flat shingles, wet and patched, for the grey roof on the left."""
    n, r = 1024, np.random.default_rng(31)
    Y, X = np.mgrid[0:n, 0:n] / n
    rows, cols = 12, 9
    gy = (1 - Y) * (rows - 1e-4)
    row = gy.astype(int)
    gx = X * cols + r.random(rows)[row]
    col = gx.astype(int) % cols
    c = mix('#33333c', '#565663', r.random((rows, cols))[row, col] * .8 + noise(n, n, 20, 32, 4) * .4)
    c *= np.clip((gy % 1) * 9, .3, 1)[..., None] * np.clip(np.minimum(gx % 1, 1 - gx % 1) * 40, .55, 1)[..., None]
    return np.clip(c, 0, 1), np.clip(1 - gy % 1, 0, 1) * .8 + noise(n, n, 60, 33, 3) * .3, np.clip(.24 + .25 * noise(n, n, 14, 34, 4), 0, 1)


NT = 6                                                     # the close tile picture has 6 x 6 different tiles


def one_tile():
    """Six by six single tiles seen from above, foot at the bottom: reds, a few grey and chalky wet ones."""
    n, r = 1020, np.random.default_rng(41)
    k = n // NT
    tones = ['#7d4338', '#6c382f', '#8a4e40', '#5d332d', '#74463d', '#93594a', '#69403b', '#7f4a3c', '#553436', '#86493c', '#5e4a50', '#714035',
             '#7a3f33', '#64352d', '#8b5545', '#573a3b', '#77483e', '#6a3a32', '#82503f', '#5a3029', '#7c5148', '#6f3c31', '#91604f', '#4e3336',
             '#5c5058', '#524c56', '#665a60', '#5a4a50', '#4d4450', '#5e4c50', '#a19eac', '#aeabb9', '#9592a0', '#888592', '#7b7885', '#9996a3']
    out, rough = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32)
    streak = noise(n, n, 40, 42, 4, (.35, 4))              # rain runs down the tile
    cloud = noise(n, n, 16, 43, 4)
    fine = noise(n, n, 140, 44, 2)
    Y, X = np.mgrid[0:k, 0:k] / k
    edge = np.clip(np.minimum(X, 1 - X) * 17, .2, 1) * np.clip((1 - Y) * 14, .3, 1) * np.clip(.25 + Y * 5, 0, 1)
    for i in range(NT):
        for j in range(NT):
            s = (slice(i * k, (i + 1) * k), slice(j * k, (j + 1) * k))
            c = np.array(linear_free(tones[i * NT + j]), np.float32)
            t = np.clip(.72 + .17 * (streak[s] - .5) * 2 + .3 * (cloud[s] - .5) * 2 + (fine[s] - .5) * .3, .2, 1.3)
            if i == 5:                                     # chalk and water lie in patches, red shows between
                m = np.clip((cloud[s] * .9 + streak[s] * .25 - .5) * 6, 0, 1)[..., None]
                q = c * m + np.array(linear_free('#64403b'), np.float32) * (1 - m)
            else:
                q = c * np.ones((k, k, 1), np.float32)
            q = q * (t * edge)[..., None]
            lip = np.exp(-((Y - .905) / .022) ** 2) * np.clip(streak[s] * 3 - .9, 0, 1) + .5 * np.exp(-((X - .12) / .02) ** 2) * np.clip(cloud[s] * 4 - 2, 0, 1)
            out[s] = q + (np.array(linear_free('#a39aa8'), np.float32) * .5) * lip[..., None]      # water along its foot and on its roll
            rough[s] = np.clip(.16 + .3 * cloud[s] + (.0 if i < 4 else -.08), .06, 1)
    g = out.mean(2, keepdims=True)
    return np.clip((out * .92 + g * .08) * 1.2, 0, 1), rough


CELLS = 4                                                  # the window picture has 4 x 4 windows


def panes():
    """Windows as the street sees them: warm rooms behind curtains, and dark ones that hold the sky."""
    from PIL import Image, ImageDraw, ImageFilter
    n, k, r = 1024, 256, random.Random(5)
    im = Image.new('RGB', (n, n), '#22222a')
    X = np.arange(k) / k

    def lit(cell, hot, wide, blinds=False, dim=1., things=True):
        y = np.linspace(0, 1, k)[:, None]
        base = np.array(linear_free(hot), np.float32) * (1.02 - .3 * y - .3 * np.abs(X - .5) + .07 * np.sin(X * 60 + 2 * np.sin(X * 9)) * (y < .8))[..., None]
        a = Image.fromarray((np.clip(base * dim, 0, 1) * 255).astype(np.uint8))
        d = ImageDraw.Draw(a)
        if things:                                         # a room: shelf, picture, lamp, plant, all soft
            for _ in range(3):
                x, w, h = r.uniform(60, 180), r.uniform(18, 40), r.uniform(30, 90)
                c = r.choice(['#b98a58', '#a5784c', '#c79a68', '#8d6a4c'])
                d.rectangle([x, 256 - h, x + w, 256], fill=tuple(int(v * 255 * dim) for v in linear_free(c)))
            d.rectangle([110, 70, 150, 105], fill=tuple(int(v * 255 * dim) for v in linear_free('#c08f5c')))
        a = a.filter(ImageFilter.GaussianBlur(3))
        a = np.asarray(a, np.float32) / 255
        for s in (0, 1):                                   # the curtains hang from both sides
            u = X if s == 0 else 1 - X
            w = wide[s]
            m = np.clip((w * (1 - .15 * y ** 2) - u) * 40, 0, 1) * (np.ones((k, 1)))
            fold = .74 + .2 * np.sin(u * 83 + s + .8 * np.sin(u * 17)) + .14 * np.sin(u * 47 + 2)
            cloth_ = np.array(linear_free('#c4865a'), np.float32) * (fold * (1.02 - .3 * y) * dim)[..., None]
            a = a * (1 - m[..., None]) + cloth_ * m[..., None]
        if blinds:
            a *= (.72 + .28 * (np.sin(np.arange(k) / k * 24 * math.tau) > -.3))[:, None, None]
        a[:4] *= .5
        a[-3:] *= .7
        put_(cell, a)

    def dark(cell, wide, tone, blinds=False, shine=.0):
        y = np.linspace(0, 1, k)[:, None]
        a = np.ones((k, k, 3), np.float32) * np.array(linear_free('#1d1d24'), np.float32) * (1.25 - .4 * y)[..., None]
        for s in (0, 1):
            u = X if s == 0 else 1 - X
            m = np.clip((wide[s] - u) * 40, 0, 1) * np.ones((k, 1))
            fold = .66 + .26 * np.sin(u * 88 + s) + .08 * np.sin(u * 190)
            a = a * (1 - m[..., None]) + (np.array(linear_free(tone), np.float32) * (fold * (1 - .25 * y))[..., None]) * m[..., None]
        if blinds:
            a = np.array(linear_free(tone), np.float32) * (.55 + .45 * ((np.arange(k) / k * 26) % 1))[:, None, None] * np.ones((k, k, 3), np.float32) * .8
        a += shine * np.clip(1 - np.abs((X + y * .5) - .8) * 6, 0, 1)[..., None] * np.array([.5, .5, .62], np.float32)
        put_(cell, a)

    def put_(cell, a):
        i, j = divmod(cell, CELLS)
        im.paste(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)), (j * k, i * k))
    lit(0, '#d89c62', (.46, .24))
    lit(1, '#dea56a', (.16, .42))
    lit(2, '#cc8854', (.52, .52), dim=.62, things=False)   # curtains drawn, a glow behind
    lit(3, '#e8b070', (.0, .0), blinds=True, dim=.8, things=False)
    dark(4, (.42, .2), '#4b4a52')
    dark(5, (.25, .38), '#45454f')
    dark(6, (0, 0), '#4a4a55', blinds=True)
    dark(7, (.12, .1), '#3a3a44', shine=.12)
    lit(8, '#d8955f', (.46, .1), dim=.8)
    lit(9, '#eab679', (0, 0), dim=.95)
    dark(10, (.55, .55), '#50463f')
    dark(11, (.0, .0), '#33333c', shine=.08)
    lit(12, '#de9860', (.0, .0), dim=.55, things=False)
    lit(13, '#f0bb7c', (.2, .2), dim=.72)
    dark(14, (.3, .3), '#5a5a66')
    dark(15, (.2, .5), '#3f3a3c')
    return seen(np.asarray(im, np.float32) / 255)


def cell(k, u0=0, u1=1, v0=0, v1=1, grid=CELLS):
    """The corners of one window in the picture."""
    i, j = divmod(k, grid)
    f = lambda u, v: ((j + .02 + .96 * u) / grid, 1 - (i + .98 - .96 * v) / grid)
    return [f(u0, v0), f(u1, v0), f(u1, v1), f(u0, v1)]


def leaves():
    """Four sprigs of small pointed leaves on a see-through picture: two dark greens, a gold and a pale gold."""
    from PIL import Image, ImageDraw
    n, S, r = 1024, 2, random.Random(8)
    k = n // 2 * S
    out = np.zeros((n, n, 4), np.float32)
    for q, (a, b) in enumerate((('#2f3a27', '#85905f'), ('#3f3625', '#967846'), ('#29342b', '#6b7a62'), ('#463a22', '#b08a50'))):
        im = Image.new('RGBA', (k, k), (*[int(v * 255 * .7) for v in linear_free(a)], 0))
        d = ImageDraw.Draw(im)
        spots = []
        for tw in range(30):                               # little twigs all over it, leaning outwards, leaves in pairs along them
            g, ang = .34 * math.sqrt((tw + .5) / 30), tw * 2.4 + r.uniform(-.3, .3)
            x, y, th = k * (.5 + g * math.cos(ang)), k * (.5 - g * math.sin(ang)), ang + r.uniform(-.7, .7)
            d.line([(k * .5, k * .5), (x, y)], fill=(52, 44, 36, 255), width=2 * S)
            for st in range(3):
                x1, y1 = x + math.cos(th) * k * .045, y - math.sin(th) * k * .045
                d.line([(x, y), (x1, y1)], fill=(52, 44, 36, 255), width=2 * S)
                x, y, th = x1, y1, th + r.uniform(-.35, .35)
                spots += [(x, y, th + s * r.uniform(.5, 1.2), st) for s in (-1, 1)] + ([(x, y, th, st)] if st == 2 else [])
        r.shuffle(spots)
        for m, (x, y, th, st) in enumerate(spots):
            t = min(1, max(0, m / len(spots) * .75 + r.uniform(-.1, .3)))      # the upper leaves catch more light
            if r.random() < .09:
                t = 1.4
            c = [min(255, int((u * (1 - t) + v * t) * 255)) for u, v in zip(linear_free(a), linear_free(b))]
            L = k * r.uniform(.085, .13)
            w = L * r.uniform(.15, .21)
            P = [(g, math.sin(min(1, g ** .75) * math.pi) * w) for g in (h / 8 for h in range(9))]
            f = lambda g, o: (x + math.cos(th) * L * g + math.sin(th) * o, y - math.sin(th) * L * g + math.cos(th) * o)
            if max(abs(f(1, 0)[0] - k / 2), abs(f(1, 0)[1] - k / 2)) > k * .485:
                continue
            d.polygon([f(g, o) for g, o in P] + [f(g, -o) for g, o in P[::-1]], fill=(*c, 255))
            d.polygon([f(g, o) for g, o in P] + [f(g, 0) for g, o in P[::-1]], fill=(*[int(v * .66) for v in c], 255))
        i, j = divmod(q, 2)
        out[i * n // 2:(i + 1) * n // 2, j * n // 2:(j + 1) * n // 2] = np.asarray(im.resize((n // 2, n // 2), 3), np.float32) / 255
    return out


def thicket():
    """What is seen between the outer leaves: the same leaves, darker, without gaps."""
    a = leaves()[:512, :512]
    out = np.ones((512, 512, 3), np.float32) * np.array(linear_free('#12150f'), np.float32)
    for k, (dx, dy) in enumerate(((0, 0), (256, 256), (256, 0), (0, 256))):
        b = np.roll(a, (dx, dy), (0, 1))
        out = out * (1 - b[..., 3:]) + b[..., :3] * (.3 + .07 * k) * b[..., 3:]
    return out


# the far suburbs take their colours from one picture: a row for each thing, haze from left to right
FAR = {k: i for i, k in enumerate(('red-top', 'red-side', 'slate-top', 'slate-side', 'wall-warm', 'wall-grey', 'wall-dark', 'tree-top', 'tree-side', 'ground', 'warm-lit', 'brick', 'pale', 'tower', 'tower-side', 'haze'))}
SHOW = ['#2f2427', '#20191c', '#2b2b34', '#1e1d24', '#3b322f', '#33313a', '#222026', '#191b1c', '#121315', '#151519', '#a27252', '#332422', '#47424a', '#2d2b35', '#232129', '#3a3843']
HAZE = '#4b4855'


def haze_table():
    t = np.linspace(0, 1, 64)
    a = np.zeros((128, 64, 3), np.float32)
    for i, c in enumerate(SHOW):
        a[i * 8:(i + 1) * 8] = seen(mix(c, HAZE, t))
    return a


def far_uv(what, dist):
    return ((.5 + 63 * min(.97, 1 - math.exp(-max(0, dist - 60) / 1500))) / 64, 1 - (FAR[what] + .5) / 16)


def dots():
    """Soft round lights: warm, amber, cool, red, then the same warm, amber and cool ones fainter, and two that are hardly there."""
    n = 64
    y, x = np.mgrid[0:n, 0:n] / n * 2 - 1 + 1 / n
    q = np.hypot(x, y)
    out = np.zeros((3 * n, 3 * n, 4), np.float32)
    for k, (c, a) in enumerate((('#ffd2a4', 1), ('#ffa964', 1), ('#dfe6ff', 1), ('#ff5a48', 1), ('#f0c8a0', .5), ('#f09a5c', .45), ('#c4cfee', .45), ('#e0b48c', .22), ('#b8c0dc', .2))):
        i, j = divmod(k, 3)
        s = (slice(i * n, (i + 1) * n), slice(j * n, (j + 1) * n))
        out[s][..., :3] = linear_free(c)
        out[s][..., 3] = a * np.exp(-(q / .42) ** 2) * np.clip((1 - q) * 4, 0, 1)
    return np.clip(out, 0, 1)


def halo():
    """The glow that hangs in the rain round a lamp."""
    n = 128
    y, x = np.mgrid[0:n, 0:n] / n * 2 - 1 + 1 / n
    q = np.clip(1 - np.hypot(x, y), 0, 1)
    out = np.empty((n, n, 4), np.float32)
    out[..., :3] = linear_free('#e8994e')
    out[..., 3] = .2 * q ** 2.6 + .5 * q ** 9
    return out


def facades():
    """Sixteen tower fronts, 30 x 62 m each, a little out of focus as the painting has them: dark, with lit windows in loose
    clusters on every floor. Most are faint, a few bright, and here and there part of a floor is lit from end to end."""
    from PIL import Image, ImageFilter
    n, k = 1024, 256
    out = np.zeros((n, n, 3), np.float32)
    r = np.random.default_rng(15)
    warm = ['#f6c8a0', '#eeb688', '#fbd8be', '#e0a274', '#dcd2e2']
    for q in range(16):
        base = np.array(linear_free(('#2a2833', '#2e2c37', '#272630', '#312f3b')[q % 4]), np.float32)
        rows, cols = ((25, 13), (23, 14), (27, 12), (22, 11))[q % 4]
        a = np.ones((k, k, 3), np.float32) * base
        a *= (1 + .05 * np.sin(np.arange(k) / k * cols * math.tau))[None, :, None]     # piers between the windows
        busy = q >= 8                                      # the towers of the middle have more on
        crowd = noise(cols * 4, rows * 4, 4, 200 + q, 3)[::4, ::4] + r.uniform(-.2, .2, (rows, cols))
        on = crowd > np.quantile(crowd, 1 - ((.48 if busy else .15) + r.uniform(-.05, .05)))
        for i in range(rows):
            floor = busy and r.random() < .09
            j0, j1 = sorted(r.integers(0, cols + 1, 2))
            for j in range(cols):
                f = floor and j0 <= j < j1
                if not (on[i, j] or f):
                    continue
                y0, x0 = int((i + .28) * k / rows), int((j + .22) * k / cols)
                y1, x1 = int((i + .74) * k / rows), int((j + r.uniform(.6, .84)) * k / cols)
                c = np.array(linear_free(r.choice(warm, p=[.36, .27, .2, .12, .05])), np.float32)
                a[y0:y1, x0:x1] = c * (r.uniform(.8, 1.15) if f else r.choice([.42, .58, .78, 1.1, 1.4], p=[.24, .25, .24, .18, .09]))
        a = np.asarray(Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.3)), np.float32) / 255
        a = a + (np.array(linear_free('#3d3a47'), np.float32) - a) * (.05 + .22 * np.linspace(0, 1, k)[:, None, None] ** 2)      # the foot stands in more haze than the top
        i, j = divmod(q, 4)
        out[i * k:(i + 1) * k, j * k:(j + 1) * k] = a
    return seen(np.clip(out, 0, 1))


SKY_TOP, SKY_LOW = 90, -4                                  # degrees the sky picture covers; three copies go round


def sky_v(e):
    """Height in the picture (0 at its foot) for an elevation in degrees: most of it goes to the low sky."""
    return (np.clip((np.asarray(e, float) - SKY_LOW) / (SKY_TOP - SKY_LOW), 0, 1)) ** .5


def puffs(n, cells, seed, octaves=3):
    """A picture of round billows, big ones made of small ones, that repeats both ways."""
    from scipy.spatial import cKDTree
    r, out, k = np.random.default_rng(seed), np.zeros((n, n), np.float32), 1.
    g = (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1) + .5) / n
    for o in range(octaves):
        c = cells * 2.2 ** o
        near = cKDTree(r.uniform(0, 1, (int(c * c), 2)), boxsize=1).query(g, 1)[0] * c
        out += k * np.clip(1 - near * near * 1.3, 0, 1)
        k *= .5
    return out / (2 - 2 * k)


def clouds():
    """Heavy rain clouds in rolls, torn open where the last light comes through. The middle of the picture is the painter's view."""
    w, h, n = 2048, 1024, 1024
    v = np.linspace(1, 0, h)
    el = SKY_LOW + (SKY_TOP - SKY_LOW) * v ** 2
    az = (np.arange(w) + .5) / w * 120 - 60
    A, E = np.meshgrid(np.radians(az), np.radians(el))
    # where each point of the picture stands in the painting
    X = W / 2 + VIEW.f * np.tan(np.clip(A, -1.0, 1.0))
    Y = 341 - VIEW.f * np.tan(np.clip(E, -.1, 1.2)) / np.cos(np.clip(A, -1.0, 1.0))
    # and on the clouds, which lie flatter towards the horizon
    P = (A / math.radians(120)) % 1
    Q = (E + .16 * (1 - np.exp(-np.maximum(E, -.07) / .12))) / math.radians(120)

    def at(g, dx=0, dy=0, flat=1.35):
        """A noise picture read between its points, bent by dx, dy."""
        x, y = ((P + dx) % 1) * n, ((Q * flat + dy) % 1) * n
        i, j = x.astype(int) % n, y.astype(int) % n
        fx, fy = x - np.floor(x), y - np.floor(y)
        k, l = (i + 1) % n, (j + 1) % n
        return (g[j, i] * (1 - fx) + g[j, k] * fx) * (1 - fy) + (g[l, i] * (1 - fx) + g[l, k] * fx) * fy
    step = lambda x, a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
    a_, b_ = at(noise(n, n, 9, 71, 6)) - .5, at(noise(n, n, 9, 72, 6)) - .5
    form = at(noise(n, n, 12, 73, 6), a_ * .05, b_ * .05) - .5
    lump = at(puffs(n, 34, 5, 4), a_ * .035, b_ * .035)
    curl = at(puffs(n, 95, 6), b_ * .03, a_ * .03)
    # big shapes: + lighter, - darker, laid out as the painting has them
    big = np.zeros((h, w), np.float32)
    X, Y = X + a_ * 260 + (curl - .4) * 46, Y + b_ * 120 + (lump - .45) * 40      # no edge runs straight
    for x, y, a, b, t, k in ((405, 140, 105, 34, 10, .74), (330, 122, 80, 26, 12, .34), (520, 176, 180, 20, 6, .22), (640, 85, 110, 46, 6, .40), (800, 128, 150, 24, -6, .30), (700, 40, 90, 40, 30, .22), (240, 72, 60, 18, 14, .22),
                             (60, 180, 200, 30, 4, .26), (900, 185, 420, 34, -2, .28), (1180, 150, 200, 40, 0, .20), (460, 20, 60, 30, 40, .16), (300, 196, 260, 22, 0, .26),
                             (130, 105, 260, 44, 10, -.55), (330, 60, 230, 34, 12, -.60), (500, 88, 90, 34, 26, -.50), (560, 128, 90, 16, 16, -.30), (810, 62, 170, 46, -4, -.50), (1090, 66, 300, 60, 6, -.55), (120, 20, 300, 34, 4, -.35), (690, 128, 60, 14, 6, -.3)):
        t = math.radians(t)
        p, q = (X - x) * math.cos(t) + (Y - y) * math.sin(t), -(X - x) * math.sin(t) + (Y - y) * math.cos(t)
        big += k * np.exp(-((p / a) ** 2 + (q / b) ** 2) * .9)
    big *= np.clip((58 - np.abs(az)) / 14, 0, 1)[None]     # the copies meet on plain cloud
    low = np.clip(1 - (el - 1) / 11, 0, 1)[:, None]
    fine = at(noise(n, n, 60, 74, 4), a_ * .04, b_ * .04) - .5
    tex_ = at(noise(n, n, 120, 75, 3), b_ * .03, a_ * .03)
    d = .5 + big + form * 1.45 * (1 - .4 * low) + fine * .34 + .12 * low
    bump = (lump - .45) * .7 + (curl - .45) * .42          # billows push out of every dark edge
    # three sheets, each nearer and darker than the one behind it
    back = .50 + .22 * np.clip(d - .5, -1, 1) + (lump - .45) * .26 + (curl - .45) * .16 + form * .2 + fine * .2
    t = back
    for edge, soft, tone in ((.66, .022, .38), (.50, .02, .21), (.32, .03, .08)):
        m = 1 - step(d - bump, edge - soft, edge + soft)
        body = tone + (curl - .45) * .13 + (lump - .45) * .14 + form * .14 + fine * .16 + .09 * step(d - bump, edge - .25, edge)
        t = t * (1 - m * .86) + body * m * .86
        torn = np.exp(-((d - bump - edge - soft * 1.2) / (soft * 1.5)) ** 2)      # the last light catches the torn edge of what is behind
        t = t + torn * np.clip(.25 + big * 1.6 + (curl - .4) * .9, 0, 1) * np.clip((tex_ - .42) * 4, 0, 1) * .30 * (1 - .6 * low)
    t = (t - .12) * 1.2
    t = np.clip(t * (1 - .62 * low) + .62 * low * (.56 + big * .4), 0, 1.1)
    a = mix('#1f202b', '#7b7a91', t)
    hot = np.clip(big * 1.9 - .4, 0, 1) * step(t + (lump - .45) * .5 + fine * .5, .56, .86)
    a = a + (np.array(linear_free('#a29eb4'), np.float32) - a) * (hot * .6)[..., None]
    return seen(a * (1 - .3 * np.clip((el - 14) / 50, 0, 1)[:, None, None]))


def streaks():
    """Falling rain: short thin lines, leaning a little."""
    from PIL import Image, ImageDraw, ImageFilter
    n, S, r = 1024, 2, random.Random(3)
    im = Image.new('L', (n * S, n * S))
    d = ImageDraw.Draw(im)
    for _ in range(210):
        x, y, L = r.uniform(0, n) * S, r.uniform(0, n) * S, r.uniform(16, 60) * S
        d.line([x, y, x - L * .16, y + L], fill=r.choice([60, 80, 110, 150, 230]), width=1)
    a = np.asarray(im.resize((n, n), 3).filter(ImageFilter.GaussianBlur(.4)), np.float32) / 255
    out = np.empty((n, n, 4), np.float32)
    out[..., :3] = seen(linear_free('#a5a5ba'))
    out[..., 3] = np.clip(a * .13, 0, 1)
    return out


def stripes():
    n = 128
    Y, X = np.mgrid[0:n, 0:n * 4]
    m = ((X + Y) // 64) % 2
    return mix('#8d8a88', '#a34a2c', m)


# -- the ground -----------------------------------------------------------------------------------------------------------

BEND = -46.0
ARC = 15.0


def dip(y):
    """How far the street sinks where storm water crosses it, north of the walk: deeper than feet go, so the walk ends there."""
    return .165 * math.sin(math.pi * (y - 30.2) / 8.8) ** .8 if 30.2 < y < 39 else 0


def street():
    H = Heap()
    path = [(0, 215)] + [(0, y) for y in range(190, 40, -30)] + [(0, y) for y in (39, 37.5, 36.2, 35, 34, 33, 32, 31, 30.2, 28)] + [(0, y) for y in range(20, int(BEND), -10)] + [(0, BEND)]
    path += [(ARC - ARC * math.cos(math.radians(a)), BEND - ARC * math.sin(math.radians(a))) for a in range(9, 82, 9)]
    a = math.radians(80)
    e = Vector((ARC - ARC * math.cos(a), BEND - ARC * math.sin(a)))
    path += [tuple(e + Vector((math.sin(a), -math.cos(a))) * k) for k in (12, 30, 60)]
    P = [Vector((*p, 0)) for p in path]
    S, T = [], [0.]
    for i, p in enumerate(P):
        d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
        S.append(Vector((-d.y, d.x, 0)))                   # towards the east on the straight
        if i:
            T.append(T[-1] + (p - P[i - 1]).length)

    def strip(m, x0, z0, x1, z1, i, j, size=None, swap=False):
        """A long face between two lines beside the road's middle."""
        s = MATS[m]['size']
        across = math.hypot(x1 - x0, z1 - z0)
        V, U = [], []
        for k in range(i, j + 1):
            h = dip(P[k].y)
            V += [P[k] + S[k] * x0 + Vector((0, 0, z0 - h)), P[k] + S[k] * x1 + Vector((0, 0, z1 - h))]
            t = -T[k] / s[1]
            U += [(x0 / s[0] + .5 if size is None else 0, t), ((x0 + across) / s[0] + .5 if size is None else across / s[0], t)]
        F = [(2 * k, 2 * k + 2, 2 * k + 3, 2 * k + 1)[::1] for k in range(j - i)]
        H.add(m, V, F, U)
    n = len(P) - 1
    strip('road', -KERB + .3, DROP, KERB - .3, DROP, 0, n)
    cut = [k for k, p in enumerate(path) if p == (0, LANE[1]) or p == (0, LANE[0])]
    for s in (-1, 1):
        runs = [(0, n)]
        for i, j in runs:
            a, b = (s * (KERB - .3), DROP + .002), (s * KERB, DROP + .012)
            pair = lambda m, p, q, **kw: strip(m, *(p + q if s > 0 else q + p), i, j, **kw)
            pair('kerb', a, b, size=1)
            pair('kerb', b, (s * (KERB + .015), -.012), size=1)
            pair('worn', (s * (KERB + .015), -.012), (s * (KERB + .04), 0), size=1)      # its wet edge
            pair('kerb', (s * (KERB + .04), 0), (s * (KERB + .15), 0), size=1)
            pair('dark', (s * (KERB + .15), 0), (s * (KERB + .175), 0), size=1)
            pair('slabs', (s * (KERB + .175), 0), (s * FENCE, 0), size=1)
            pair('kerb', (s * FENCE, 0), (s * (FENCE + .02), -.3), size=1)
            H.quad('kerb', [(s * (FENCE - .005), 30, -.4), (s * (FENCE - .005), 39, -.4), (s * (FENCE - .005), 39, .02), (s * (FENCE - .005), 30, .02)][::-s])
    # the lane, over the footpath
    y0, y1 = LANE
    V = [(KERB - .02, y0 - .5, DROP + .015), (KERB - .02, y1 + .5, DROP + .015), (KERB + .55, y0, .012), (KERB + .55, y1, .012), (FENCE, y0, .012), (FENCE, y1, .012)]
    H.add('cobbles', V, [(0, 2, 3, 1), (2, 4, 5, 3)])
    x = [FENCE, 14, 22, 30, 38, 46]
    for a, b in zip(x, x[1:]):
        H.quad('cobbles', [(a, y0, .012), (b, y0, .012), (b, y1, .012), (a, y1, .012)])
        for y, q in ((y0, 1), (y1, -1)):                   # stone gutters
            H.quad('kerb', [(a, y, .02), (b, y, .02), (b, y + .22 * q, .016), (a, y + .22 * q, .016)][::q])
    # gardens: two long beds and what lies under everything
    for x0, x1, a, b in ((FENCE, 75, LANE[1], 215), (FENCE, 75, BEND - 1, LANE[0]), (-75, -FENCE, BEND - 1, 215)):
        ys = np.linspace(a, b, max(2, int((b - a) / 25)))
        for p, q in zip(ys, ys[1:]):
            H.quad('soil', [(x0, p, -.01), (x1, p, -.01), (x1, q, -.01), (x0, q, -.01)])
    for i in range(-3, 3):
        H.quad('soil', [(i * 30, -140, -.16), (i * 30 + 30, -140, -.16), (i * 30 + 30, BEND + 6, -.16), (i * 30, BEND + 6, -.16)])
    # drains, covers
    for y in (14, -6, -24):
        for s in (-1, 1):
            H.box('dark', (s * (KERB - .36), y - .3, DROP), (s * (KERB - .08), y + .3, DROP + .008), skip=(0,))
            for k in range(6):
                H.box('pole', (s * (KERB - .34), y - .27 + k * .1, DROP + .008), (s * (KERB - .10), y - .22 + k * .1, DROP + .014), skip=(0,))
    for x, y in ((-.9, 3.5), (1.2, -19)):
        n, q = 28, .36
        ring = [(math.cos(math.tau * k / n), math.sin(math.tau * k / n)) for k in range(n)]
        H.add('cover', [(x + a * q, y + b * q, DROP + .007) for a, b in ring], [tuple(range(n))], [(.5 + a * .49, .5 + b * .49) for a, b in ring])
    H.flush('ground')


# -- fences -----------------------------------------------------------------------------------------------------------------

def post(H, W, u, top=1.62, wide=.3, m='post'):
    H.box(m, (u - wide / 2, -.02, -.1), (u + wide / 2, wide - .02, top - .09), W, skip=(0, 1))
    H.box('cap', (u - wide / 2 - .035, -.055, top - .09), (u + wide / 2 + .035, wide + .015, top - .035), W, skip=())
    H.box('cap', (u - wide / 2, -.02, top - .035), (u + wide / 2, wide - .02, top), W, skip=(0,))


def panel(H, W, a, b, top=1.24, near=True, foot=.24, w=.06):
    """Palings between two posts on a low plinth, with a rail along the top."""
    H.box('post', (a, w - .02, -.1), (b, w + .16, foot), W, skip=(0, 3, 5))
    H.box('paling', (a, w, top - .07), (b, w + .09, top), W, skip=(3, 5))
    H.box('paling', (a, w + .03, foot + .06), (b, w + .07, foot + .13), W, skip=(3, 5))
    if near:
        n = max(2, round((b - a) / .125))
        for i in range(n):
            u = a + (i + .5) * (b - a) / n
            H.box('paling', (u - .046, w + .02, foot + .02), (u + .046, w + .045, top - .07), W, skip=(0, 1))
    else:
        H.pane('paling', W, a, b, foot, top - .05, w + .03)
        H.pane('paling', Frame((W(b).x, W(b).y), -W.d, W.side), 0, b - a, foot, top - .05, -w - .05)


def gate(name, W, u0, u1, top=1.25, swing=-1.5):
    """A timber gate with a brace, hung on its u0 side."""
    H = Heap()
    a, b = u0 + .02, u1 - .02
    for u in (a, b - .07):
        H.box('paling', (u, .04, .06), (u + .07, .085, top), W)
    for z in (.1, top - .28, top - .07):
        H.box('paling', (a + .07, .045, z), (b - .07, .08, z + .07), W, skip=(3, 5))
    n = round((b - a) / .115)
    for i in range(1, n):
        u = a + .035 + i * (b - a - .07) / n
        H.box('paling', (u - .035, .055, .17), (u + .035, .072, top - .28), W, skip=(0, 1))
        H.box('paling', (u - .012, .055, top - .21), (u + .012, .072, top - .07), W, skip=(0, 1))
    H.beam('paling', W(a + .07, .09, .16), W(b - .07, .09, top - .3), .02, .07)
    H.box('pole', (b - .16, .02, top - .42), (b - .03, .04, top - .38), W)
    ob = origin(H.flush(name), W(a, .06, 0))
    return mark(ob, part=name, motion='hinge', axis='y', amount=swing, open=0)


EASTF = Frame((FENCE, 0), (0, 1), -1)
WESTF = Frame((-FENCE, 0), (0, 1), 1)
HOME_GATE = (-16.55, -15.45)
LANE_WALL = {1: Frame((FENCE, LANE[1]), (1, 0), 1), 0: Frame((FENCE, LANE[0]), (1, 0), -1)}


def fences():
    H = Heap()
    # the posts of the painting
    us = [EASTF.hit(x, y)[0] for x, y in ((903, 644), (835, 617), (769, 586), (650, 535), (616, 519), (564, 501), (550, 492), (528, 485), (496, 469.5))]
    us.insert(3, us[2] + 1.12)                              # the gate's other post
    us.insert(4, EASTF.hit(695, 556)[0])
    us.sort()
    g = us.index(min(us, key=lambda q: abs(q - EASTF.hit(769, 586)[0])))
    low = us[0]
    first = []
    while low - 2.6 > LANE[1] + 1.2:
        low -= 2.6
        first.append(low)
    us = first[::-1] + us
    g += len(first)
    us = [LANE[1] + .15] + us
    g += 1
    while us[-1] < 200:
        us.append(us[-1] + (2.6 if us[-1] < 90 else 5.2))
    for i, u in enumerate(us):
        post(H, EASTF, u)
        if i + 1 < len(us):
            if i == g:
                gate('gate-east', EASTF, u + .15, us[i + 1] - .15)
            else:
                panel(H, EASTF, u + .15, us[i + 1] - .15, near=us[i + 1] < 52)
    # south of the lane
    v = [LANE[0] - .15 - 2.55 * k for k in range(12)]
    for a, b in zip(v[1:], v):
        post(H, EASTF, b)
        if b == v[3]:
            gate('gate-south', EASTF, a + .7, b - .15)
            for p, q in (((a + .42, .34, 0), (a + .47, 1.9, 1.1)), ((b - .1, .34, 0), (b - .05, 1.9, 1.1)), ((a + .42, 1.85, 0), (b - .05, 1.9, 1.1))):   # a fenced step behind it: the gardens are no way out
                H.box('paling', p, q, EASTF, skip=(0,))
            panel(H, EASTF, a + .15, a + .66)
        else:
            panel(H, EASTF, a + .15, b - .15, near=b > -37)
    # the west side: the gate of home first, then both ways
    a, b = HOME_GATE
    post(H, WESTF, a - .15)
    post(H, WESTF, b + .15)
    gate('gate-home', WESTF, a, b, swing=1.5)
    u, k = b + .15, 0
    while u < 190:
        q = u + (2.6 if u < 90 else 5.2)
        post(H, WESTF, q)
        if k == 9:
            gate('gate-west', WESTF, u + .15, u + 1.25, swing=1.5)
            panel(H, WESTF, u + 1.27, q - .15)
        else:
            panel(H, WESTF, u + .15, q - .15, near=q < 52)
        u, k = q, k + 1
    u = a - .15
    while u > BEND + 3:
        q = u - 2.6
        post(H, WESTF, q)
        panel(H, WESTF, q + .15, u - .15, near=q > -37)
        u = q
    # the lane's sides: tall brick walls with a coping
    for s, W in LANE_WALL.items():
        H.box('brick', (.1, 0, -.1), (41, .22, 2.0), W, skip=(0,))
        H.box('kerb', (.05, -.04, 2.0), (41, .26, 2.07), W)
        for u in range(3, 41, 5):
            H.box('brick', (u, -.06, -.1), (u + .4, .02, 2.0), W, skip=(0, 4))
    H.flush('fences')


# -- houses -----------------------------------------------------------------------------------------------------------------

def window(H, W, u0, u1, z0, z1, k=4, parts=2, bar=0, trim='trim', sill=True, k2=None):
    """A timber window on the wall: frame, mullions, glass (a cell of the window picture), sill. bar: height of a transom (0 to 1)."""
    t = .075
    H.box(trim, (u0 - t, -.055, z1), (u1 + t, .0, z1 + t), W, skip=(4,))
    H.box(trim, (u0 - t, -.055, z0), (u0, .0, z1), W, skip=(0, 1, 4))
    H.box(trim, (u1, -.055, z0), (u1 + t, .0, z1), W, skip=(0, 1, 4))
    if sill:
        H.box(trim, (u0 - t - .05, -.12, z0 - .07), (u1 + t + .05, .0, z0), W, skip=(4,))
    else:
        H.box(trim, (u0 - t, -.055, z0 - t), (u1 + t, .0, z0), W, skip=(4,))
    m, w = .05 if parts == 2 else .035, (u1 - u0) / parts
    for i in range(parts):
        a, b = u0 + i * w, u0 + (i + 1) * w
        q = k if k2 is None or i % 2 == 0 else k2
        e = cell(q) if W.side > 0 else [cell(q)[j] for j in (1, 0, 3, 2)]
        if parts > 1 and k2 is None:
            e = cell(q, i / parts, (i + 1) / parts)
            if W.side < 0:
                e = cell(q, 1 - i / parts, 1 - (i + 1) / parts)
        H.pane('panes', W, a, b, z0, z1, -.012, e)
        if i:
            H.box(trim, (a - m, -.055, z0), (a + m, -.012, z1), W, skip=(0, 1, 4))
        s = .035                                           # the sash
        a, b = a + (m if i else 0), b - (m if i < parts - 1 else 0)
        for p, r_ in (((a, z0), (a + s, z1)), ((b - s, z0), (b, z1)), ((a + s, z0), (b - s, z0 + s)), ((a + s, z1 - s), (b - s, z1))):
            H.box(trim, (p[0], -.034, p[1]), (r_[0], -.012, r_[1]), W, skip=(4,))
        if bar:
            z = z0 + (z1 - z0) * bar
            H.box(trim, (a + s, -.032, z - .02), (b - s, -.012, z + .02), W, skip=(3, 4, 5))
            c = (a + b) / 2
            H.box(trim, (c - .012, -.028, z), (c + .012, -.012, z1), W, skip=(0, 1, 4))


def door(H, W, u0, u1, z1=2.1, z0=0, glass=None, m='door', step=True):
    t = .08
    H.box('trim', (u0 - t, -.06, z0), (u0, 0, z1 + t), W, skip=(0, 4))
    H.box('trim', (u1, -.06, z0), (u1 + t, 0, z1 + t), W, skip=(0, 4))
    H.box('trim', (u0, -.06, z1), (u1, 0, z1 + t), W, skip=(3, 4, 5))
    H.pane(m, W, u0, u1, z0, z1, -.01)
    w = u1 - u0
    for a, b, p, q in ((.13, .87, .08, .4), (.13, .87, .47, .93)):
        if glass is not None and p > .4:
            H.pane('panes', W, u0 + a * w, u0 + b * w, z0 + p * (z1 - z0), z0 + q * (z1 - z0), -.02, cell(glass))
        else:
            H.box(m, (u0 + a * w, -.03, z0 + p * (z1 - z0)), (u0 + b * w, -.01, z0 + q * (z1 - z0)), W, skip=(4,))
    H.box('gutter', (u1 - .12, -.07, z0 + .98), (u1 - .08, -.01, z0 + 1.1), W)
    if step:
        H.box('kerb', (u0 - .3, -.9, -.05), (u1 + .3, 0, .06), W, skip=(0, 4))


def pipe(H, W, u, top, w=-.07):
    """A downpipe with a swan neck from the gutter."""
    H.rod('gutter', W(u, w, .05), W(u, w, top - .45), .042, 8)
    H.rod('gutter', W(u, w, top - .45), W(u, w - .36, top - .08), .042, 8)
    for z in (1.4, 3.6):
        H.box('gutter', (u - .07, w - .01, z), (u + .07, 0, z + .04), W, skip=(4,))


def awning(H, W, u0, u1, z0, z1, deep, lamp=True, posts=True):
    """A sloping porch roof from the wall at z1 down to z0, `deep` metres out, with a light under it."""
    P = [W(u0, 0, z1), W(u1, 0, z1), W(u1, -deep, z0), W(u0, -deep, z0)]
    dn = Vector((0, 0, -.06))
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (3, 7, 6, 2), (0, 4, 7, 3), (1, 2, 6, 5)]
    H.add('awning', P + [p + dn for p in P], F, flip=W.side < 0)
    n = round((u1 - u0) / .8)
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        H.beam('awning', W(u, 0, z1 + .012), W(u, -deep, z0 + .012), .025, .014)
    H.beam('trim', W(u0, -deep, z0 + .01), W(u1, -deep, z0 + .01), .05, .12)
    H.beam('wetline', W(u0, -deep, z0 + .022), W(u1, -deep, z0 + .022), .054, .012)
    for u in (u0, u1):
        H.beam('wetline', W(u, 0, z1 + .022), W(u, -deep, z0 + .022), .02, .01)
    if posts:
        for u in (u0 + .06, u1 - .06):
            H.box('trim', (u - .045, -deep + .02, 0), (u + .045, -deep + .11, z0 - .05), W, skip=(0, 1))


def hip_tiles(H, m, a, b, r=.11, n=None, sides=6):
    """Cap tiles over an edge from a up to b, each overlapping the next."""
    a, b = Vector(a), Vector(b)
    n = n or max(1, round((b - a).length / .42))
    size = MATS[m]['size']
    for i in range(n):
        p, q = a.lerp(b, i / n), a.lerp(b, (i + 1.12) / n) if i < n - 1 else b
        d = (q - p).normalized()
        s = d.cross(Vector((0, 0, 1))).normalized()
        t = s.cross(d)
        k = R.randrange(64)
        V, U = [], []
        for c, rr in ((p, r * 1.12), (q, r * .9)):
            for j in range(sides):
                g = math.pi * (j / (sides - 1))
                V.append(c + s * math.cos(g) * rr + t * (math.sin(g) * rr - .02))
                if m == 'tile-near':
                    row, col = divmod(k % 24, NT)
                    U.append(((col + .1 + .8 * j / (sides - 1)) / NT, 1 - (row + (.9 if c is p else .1)) / NT))
                else:
                    U.append(((k % 8 + .1 + .8 * j / (sides - 1)) / 8, (k // 8 + (.12 if c is p else .8)) / 8))
        F = [(j, j + sides, j + 1 + sides, j + 1) for j in range(sides - 1)]
        F.append(tuple(range(sides)))
        H.add(m, V, F, U, smooth=False)


def roof(H, W, u0, u1, w0, w1, ze, pitch, m, cap=None, near=False, skip=(), course=.33, lee=None):
    """A hip roof over a rectangle in a wall's frame, in courses that each lift a little over the next. Returns the ridge ends.
    cap: how far in from the eaves the slopes stop (a flat top, unseen from below and level with the painter's eye)."""
    half = min(u1 - u0, w1 - w0) / 2
    top = min(half, cap or half)
    size = MATS[m]['size']
    sides_ = {'front': ((u0, w0), (1, 0), (0, 1), u1 - u0), 'back': ((u1, w1), (-1, 0), (0, -1), u1 - u0),
              'low': ((u0, w1), (0, -1), (1, 0), w1 - w0), 'high': ((u1, w0), (0, 1), (-1, 0), w1 - w0)}
    sl = math.hypot(1, pitch)
    n = max(1, round(top * sl / course))
    for k, (o, d, up, ln) in sides_.items():
        if k in skip:
            continue
        off = R.random(), R.random()
        for i in range(n):
            s0, s1 = top * i / n, top * (i + 1) / n
            A = lambda s, t, z: W(o[0] + d[0] * t + up[0] * s, o[1] + d[1] * t + up[1] * s, ze + pitch * s + z)
            lift = .035
            V = [A(s0, s0, lift), A(s0, ln - s0, lift), A(s1, ln - s1, .004), A(s1, s1, .004), A(s0, s0, -.01), A(s0, ln - s0, -.01)]
            v0, v1 = i / 8 + .003, (i + 1) / 8 - .003
            U = [(s0 / size[0] + off[0], v0), ((ln - s0) / size[0] + off[0], v0), ((ln - s1) / size[0] + off[0], v1), (s1 / size[0] + off[0], v1), (s0 / size[0] + off[0], v0), ((ln - s0) / size[0] + off[0], v0 + .01)]
            H.add(lee if lee and k == 'front' else m, V, [(0, 1, 2, 3), (4, 5, 1, 0)], U, flip=W.side < 0)
    zt = ze + pitch * top
    C = [W(u0 + top, w0 + top, zt), W(u1 - top, w0 + top, zt), W(u1 - top, w1 - top, zt), W(u0 + top, w1 - top, zt)]
    if cap and top < half - .01:
        H.add('awning', C, [(0, 1, 2, 3)], flip=W.side < 0)
    E = [W(u0, w0, ze + .02), W(u1, w0, ze + .02), W(u1, w1, ze + .02), W(u0, w1, ze + .02)]
    up_ = Vector((0, 0, .03))
    for e, c in zip(E, C):
        hip_tiles(H, m, e + up_, c + up_)
    for p, q in zip(C, C[1:] + C[:1]):
        if (q - p).length > .3:
            hip_tiles(H, m, p + up_, q + up_)
    q_ = random.Random(int(u1 * 100))
    for e, c in zip(E, C):                                 # the wet hips and the ridge hold a thin light, in pieces
        for t in (0, .27, .55, .8):
            H.beam('wetline', (e + up_).lerp(c + up_, t + q_.uniform(0, .06)) + Vector((0, 0, .1)), (e + up_).lerp(c + up_, t + q_.uniform(.14, .2)) + Vector((0, 0, .1)), .02, .008)
    for p, q in ((C[0], C[1]), (C[1], C[2])):
        if (q - p).length > .3:
            H.beam('wetline', p + Vector((0, 0, .14)), q + Vector((0, 0, .14)), .022, .008)
    # gutters, fascia, soffit
    for a, b, i in ((0, 1, 'front'), (1, 2, 'high'), (2, 3, 'back'), (3, 0, 'low')):
        if i in skip:
            continue
        H.beam('gutter', E[a] - Vector((0, 0, .02)), E[b] - Vector((0, 0, .02)), .11, .1)
        H.beam('wetline', E[a] - Vector((0, 0, .012)), E[b] - Vector((0, 0, .012)), .116, .012)
    H.add('trim', [e - Vector((0, 0, .11)) for e in E], [(3, 2, 1, 0)], flip=W.side < 0)
    return C


def chimney(H, at, turn, w, d, z0, z1, pots=2):
    a = math.radians(turn)
    W = Frame(at[:2], (math.cos(a), math.sin(a)), 1)
    H.box('brick', (-w / 2, -d / 2, z0), (w / 2, d / 2, z1), W, skip=(0,))
    H.box('brick', (-w / 2 - .05, -d / 2 - .05, z1 - .28), (w / 2 + .05, d / 2 + .05, z1 - .12), W)
    H.box('kerb', (-w / 2 - .03, -d / 2 - .03, z1), (w / 2 + .03, d / 2 + .03, z1 + .05), W, skip=(0,))
    for i in range(pots):
        c = W((i - (pots - 1) / 2) * w / max(1, pots) * .95, 0, z1 + .05)
        H.turned('post', c, [(.12, 0), (.11, .2), (.13, .22), (.13, .27), (.08, .27)], 10)


class House:
    """A two-storey house: eaves from u 0 to `wide` along its front, `deep` back. The walls stand .45 inside them."""

    def __init__(self, H, at, turn, wide, deep, ze, side, wall='cream', tiles='tile-red', pitch=.44, cap=None, over=.45, skip=()):
        a = math.radians(turn)
        self.H, self.wide, self.deep, self.ze, self.wall = H, wide, deep, ze, wall
        self.E = Frame(at, (math.sin(a), math.cos(a)), side)
        self.F = Frame(self.E(over, over)[:2], (math.sin(a), math.cos(a)), side)
        self.w, self.d = wide - 2 * over, deep - 2 * over
        self.S = self.F.side_wall(0, False)                # its end towards the start of u
        self.N = self.F.side_wall(self.w, True)
        z = ze - .09
        H.pane(wall, self.F, 0, self.w, -.05, z)
        H.pane(wall, self.S, 0, self.d, -.05, z)
        H.pane(wall, self.N, 0, self.d, -.05, z)
        B = self.F.side_wall(0, False)
        H.add(wall, [self.F(0, self.d, 0), self.F(self.w, self.d, 0), self.F(self.w, self.d, z), self.F(0, self.d, z)], [(3, 2, 1, 0)], flip=side < 0)
        self.top = roof(H, self.E, 0, wide, 0, deep, ze, pitch, tiles, cap, skip=skip, lee='slate-lee' if tiles == 'slate' else None)
        for W, ln in ((self.F, self.w), (self.S, self.d), (self.N, self.d)):
            H.box('kerb', (0, -.03, -.05), (ln, 0, .28), W, skip=(0, 4))

    def quick(self, seed, porch=True):
        """Openings for the houses the painting does not show."""
        r, H, F, w = random.Random(seed), self.H, self.F, self.w
        lit = [0, 1, 8, 9, 13, 2]
        dark = [4, 5, 6, 7, 14]
        pick = lambda p: r.choice(lit) if r.random() < p else r.choice(dark)
        H.box('trim', (-.02, -.05, 2.72), (w + .02, 0, 2.92), F, skip=(4,))
        n = 2 if w < 9 else 3
        for i in range(n):
            c = w * (i + .5) / n + r.uniform(-.2, .2)
            h = r.choice([.65, .85, .95])
            window(H, F, c - h, c + h, 3.65, 4.95, pick(.45), bar=r.choice([0, .68]))
        c = w * r.choice([.3, .7])
        door(H, F, c - .45, c + .45, glass=r.choice([3, 12]))
        if porch:
            awning(H, F, c - 1.15, c + 1.15, 2.36, 2.72, 1.25)
            H.turned('bulb', F(c + .75, -.16, 2.05), [(.0, 0), (.06, .03), (.07, .09), (.0, .14)], 8)
        o = w - c
        h = min(1.15, abs(w / 2 - abs(o - w / 2)) - .5)
        window(H, F, o - h, o + h, .85, 2.25, pick(.6), 2, bar=r.choice([0, .7]))
        for W in (self.S, self.N):
            for u in (self.d * .25, self.d * .68):
                k = pick(.35)
                window(H, W, u - .5, u + .5, 3.75, 4.9, k, 2)
                if r.random() < .7:
                    window(H, W, u - .55, u + .55, 1.0, 2.2, pick(.35), 2)
        pipe(H, F, .12, self.ze)
        pipe(H, F, w - .12, self.ze)
        for W, a, b in ((F, 0, c - .54), (F, c + .54, w), (self.S, 0, self.d), (self.N, 0, self.d)):      # brick up to the knee
            H.box('brick', (a, -.04, -.05), (b, 0, .62), W, skip=(0, 4))
            H.box('kerb', (a, -.06, .62), (b, 0, .67), W, skip=(4,))
        for u, z in ((w * .5, 5.0), (w * .5 + .3, 2.45)):               # vents, the meter's box, and a pipe that runs up from it
            H.box('trim', (u - .13, -.02, z), (u + .13, 0, z + .17), F, skip=(4,))
            for i in range(4):
                H.box('dark', (u - .11, -.026, z + .02 + i * .037), (u + .11, -.018, z + .04 + i * .037), F, skip=(4,))
        u = w * .5
        H.box('greywall', (u - .2, -.17, 1.0), (u + .2, 0, 1.62), F, skip=(4,))
        H.box('dark', (u - .16, -.18, 1.2), (u + .02, -.168, 1.52), F, skip=(4,))
        H.box('trim', (u - .23, -.2, 1.62), (u + .23, 0, 1.65), F, skip=(4,))
        H.rod('gutter', F(u + .1, -.04, 1.65), F(u + .1, -.04, 2.72), .018, 6)
        H.rod('gutter', F(u - .1, -.05, .1), F(u - .1, -.05, 1.0), .024, 6)
        return self


def on_roof(E, ze, pitch, px, py):
    """Where the painting's pixel meets the front slope of a roof whose eaves run along the frame E."""
    r, o = VIEW.ray(px, py), VIEW.at - E.o
    k = (ze + pitch * o.dot(E.n) - VIEW.at.z) / (r.z - pitch * r.dot(E.n))
    return VIEW.at + r * k


LIT = []                                                   # where lit windows and porches throw light: (at, towards, watts, size)


def houses():
    H = Heap()
    # the red roof on the right
    a = 10.2
    E = Frame((10.552, -.96), (math.sin(math.radians(a)), math.cos(math.radians(a))), -1)
    wide = E.hit(952, 416)[0]
    h1 = House(H, (10.552, -.96), a, wide, 13.5, 5.449, -1, 'tan', 'tile-red', PITCH, cap=4.95)
    F = h1.F
    f = lambda x, y, w=0: F.hit(x, y, w)
    u0, u1 = f(1149.8, 473)[0], f(1088.4, 461)[0]
    window(H, F, u0 + .07, u1 - .07, f(1118, 532)[1] + .03, f(1118, 466)[1] - .1, 0, bar=.66, k2=1)
    LIT.append((F((u0 + u1) / 2, -.35, 4.1), F((u0 + u1) / 2, -4, 1.5), 16, 1.4))
    v0, v1 = f(1038, 450)[0], f(982.6, 436)[0]
    window(H, F, v0 + .07, v1 - .07, f(1010, 497)[1] + .03, f(1010, 443)[1] - .1, 4, bar=0, k2=5)
    a0, a1 = f(1067.9, 538)[0], f(970.3, 509)[0]
    za = f(1067.9, 538)[1]
    dp = 1.35
    zf = f(1025.5, 567, -dp)[1]
    awning(H, F, a0, a1 + .3, zf, za, dp, posts=False)
    h1.porch = (a0, a1, zf)
    for u in (a1 + .22,):
        H.rod('gutter', F(u, -dp + .06, 0), F(u, -dp + .06, zf - .08), .035, 8)
    # under it: a slatted screen, the glazed door with its side lights, a pier
    H.box(h1.wall, (a0 - .02, -.4, 0), (a0 + .42, 0, zf - .06), F, skip=(0, 4))
    for i in range(20):
        H.box('paling', (a1 - .55, -.12, .1 + i * .118), (a1 + .28, -.08, .19 + i * .118), F)
    for u in (a1 - .57, a1 + .26):
        H.box('paling', (u, -.13, 0), (u + .05, -.07, 2.5), F, skip=(0,))
    d0 = a0 + .62
    H.pane('boards', F, a0 + .42, a1 - .55, 0, zf, -.006)
    door(H, F, d0 + 1.25, d0 + 2.15, 2.08, glass=3)
    window(H, F, d0 + .1, d0 + .8, .75, 2.08, 12, 1, sill=False)
    if a1 - .7 > d0 + 2.75:
        door(H, F, d0 + 2.42, min(a1 - .66, d0 + 3.2), 2.08, glass=12, step=False)
    H.turned('bulb', F(a0 + .72, -.3, zf - .28), [(0, 0), (.07, .02), (.095, .07), (.08, .13), (0, .15)], 12)
    LIT.append((F(a0 + .9, -.72, zf - .36), None, 60, .08))
    # the window under the lit one, with a hood over it
    zb = f(1070, 566)[1]
    H.box('dark', (-.0, -.12, zb - .3), (a0 - .1, 0, zb), F, skip=(4,))
    window(H, F, .7, a0 - .6, .75, zb - .42, 8, 3, k2=2)
    LIT.append((F(1.7, -.4, 1.6), F(1.7, -4, .3), 8, 1.2))
    pipe(H, F, .1, 5.449)
    pipe(H, F, h1.w - .1, 5.449)
    window(H, h1.S, 3.0, 4.4, 3.7, 5.0, 5)
    window(H, h1.S, 7.4, 8.6, 3.7, 5.0, 2)
    window(H, h1.S, 3.2, 5.0, .95, 2.2, 6)
    window(H, h1.N, 3.0, 4.0, 3.7, 4.9, 7)
    window(H, h1.N, 7.0, 8.0, 3.7, 4.9, 4)
    p = on_roof(E, 5.449, PITCH, 1163, 409)
    chimney(H, (p.x, p.y), 10, .62, .6, p.z - .6, p.z + 1.2, 0)
    # the slate roof beside it
    a = 9.5
    E = Frame((13.86, 14.83), (math.sin(math.radians(a)), math.cos(math.radians(a))), -1)
    wide = E.hit(834, 406)[0]
    h2 = House(H, (13.86, 14.83), a, wide, 13, 5.394, -1, 'cream', 'tile-slate', PITCH + .02)
    F = h2.F
    f = lambda x, y, w=0: F.hit(x, y, w)
    a_, b_ = f(910, 428)[0], f(880, 424)[0]
    window(H, F, a_ + .06, b_ - .02, f(895, 474)[1] + .05, f(895, 427)[1] - .05, 8, k2=4)
    LIT.append((F((a_ + b_) / 2, -.35, 4.1), F((a_ + b_) / 2, -4, 1.5), 7, 1.))
    a_, b_ = f(856, 420)[0], f(844.5, 418)[0]
    window(H, F, a_, b_, f(850, 457)[1], f(850, 419)[1], 7, 1)
    zb = f(880, 501)[1]
    H.box('trim', (-.03, -.16, zb - .17), (h2.w + .03, 0, zb + .12), F, skip=(4,))
    a_, b_ = f(867.5, 505)[0], f(846, 500)[0]
    window(H, F, a_, b_, .85, zb - .42, 14)
    c = f(877, 540)[0]
    door(H, F, c - .45, c + .45, 2.05, glass=12)
    H.pane('tan', F, .15, c - .6, 0, zb - .2, -.01)
    pipe(H, F, .12, 5.39)
    window(H, h2.S, 3.2, 4.4, 3.7, 4.9, 6)
    window(H, h2.S, 7.2, 8.4, 3.7, 4.9, 2)
    window(H, h2.S, 6.2, 7.6, 1.0, 2.2, 13)
    # the pair behind the lit tree
    h3 = House(H, (8.177, 25.12), 5.3, 7.69, 12, 5.3, -1, 'tan', 'tile-red', PITCH)
    F = h3.F
    f = lambda x, y, w=0: F.hit(x, y, w)
    a_, b_ = f(647, 430)[0], f(634.5, 430)[0]
    window(H, F, a_, b_, f(641, 443)[1], f(641, 416)[1], 14, bar=.5)
    a_, b_ = f(632, 430)[0], f(628.5, 430)[0]
    window(H, F, a_, b_, f(630, 435)[1], f(630, 413)[1], 7, 1)
    zb = f(640, 456)[1]
    H.box('trim', (-.03, -.1, zb - .1), (h3.w + .03, 0, zb + .1), F, skip=(4,))
    window(H, F, .9, 3.0, .7, 2.2, 13, 3)
    door(H, F, 4.3, 5.2, glass=3)
    window(H, h3.S, 2.4, 3.6, 3.7, 4.8, 5)
    window(H, h3.S, 6.4, 7.6, 3.7, 4.8, 9)
    window(H, h3.S, 4.4, 6.0, 1.0, 2.2, 6)
    pipe(H, F, .1, 5.3)
    c = VIEW.on(717, 360, 'x', 14.0)
    chimney(H, (14.0, c.y), 0, 1.8, .8, 6.6, 8.0, 0)
    h4 = House(H, (7.883, 32.95), 4.2, 9.6, 12, 5.36, -1, 'greywall', 'tile-slate', PITCH)
    F = h4.F
    a_, b_ = F.hit(580, 425)[0], F.hit(575, 425)[0]
    window(H, F, a_, b_ + .1, 3.55, 4.75, 7, 1)
    a_, b_ = F.hit(565.5, 425)[0], F.hit(561, 425)[0]
    window(H, F, a_, b_, 3.55, 4.75, 9, 1)
    H.box('trim', (-.03, -.1, 2.7), (h4.w + .03, 0, 2.9), F, skip=(4,))
    window(H, F, 5.8, 7.8, .8, 2.2, 8)
    door(H, F, 2.6, 3.5, glass=12)
    awning(H, F, 1.8, 4.3, 2.3, 2.65, 1.2)
    window(H, h4.S, 2.4, 3.6, 3.7, 4.8, 5)
    # east, further on and behind the painter
    walls, tiles = ('tan', 'cream', 'greywall', 'brick', 'cream'), ('tile-slate', 'tile-red', 'tile-red', 'tile-slate', 'tile-red')
    y, k = 45.5, 0
    while y < 190:
        w = (10.5, 12.5, 9.5, 11.2)[k % 4]
        e = 4.7 if k == 0 else (4.4, 5.3, 5.2)[k % 3]
        x = 8.6 + (.0, .9, .4)[k % 3]
        h = House(H, (x, y), 2.5 if y < 90 else 0, w, 12, e if y < 90 else 5.2, -1, walls[k % 5], tiles[k % 5], PITCH, skip=('back',))
        if y < 100:
            h.quick(70 + k)
        elif y < 200:
            for q in (.25, .7):
                H.pane('panes', h.F, h.w * q - .7, h.w * q + .7, 3.6, 4.8, -.02, cell(R.choice([0, 9, 4, 5, 13])))
                H.pane('panes', h.F, h.w * q - .7, h.w * q + .7, .9, 2.2, -.02, cell(R.choice([0, 9, 4, 5, 13])))
        y, k = y + w + (2.4, 3.6, 3)[k % 3], k + 1
    House(H, (8.3, -30.2), 1.5, 10.6, 12, 5.4, -1, 'cream', 'tile-slate', PITCH).quick(5)
    House(H, (8.5, -43.8), -2, 10.4, 12, 5.3, -1, 'brick', 'tile-red', PITCH).quick(6)
    # west: home, the grey roof, and the rest behind the trees
    y, k = 21.5, 0
    while y < 190:
        w = (10.8, 9.8, 12)[k % 3]
        h = House(H, (-8.6 - .5 * (k % 2), y), 0, w, 12, 5.0, 1, walls[(k + 2) % 5], tiles[(k + 1) % 5], PITCH, skip=('back',))
        if y < 60:
            h.quick(40 + k)
        else:
            for q in (.25, .7):
                H.pane('panes', h.F, h.w * q - .7, h.w * q + .7, 3.5, 4.6, -.02, cell(R.choice([0, 9, 4, 5])))
        y, k = y + w + 3.4, k + 1
    House(H, (-8.4, -43.2), 1, 11, 12, 5.4, 1, 'tan', 'tile-slate', PITCH).quick(9)
    # the outside of the bend, which closes the street to the south
    a = Frame((-17, -70.5), (1, 0), -1)
    for i, (x, w) in enumerate(((-22, 11), (-8.5, 12), (6.5, 10.5), (20, 12), (35, 11))):
        House(H, (x, -69.5 - .17 * max(0, x)), 90, w, 11, 5.3, -1, walls[i], tiles[(i + 1) % 5], PITCH, skip=('back',)).quick(20 + i)
    # the end of the lane
    House(H, (47, -21.5), 0, 12, 10, 5.2, -1, 'brick', 'tile-slate', PITCH, skip=('back',)).quick(31)
    House(H, (24, -11.8), 0, 10, 14, 5.2, -1, 'tan', 'tile-red', PITCH, skip=('back',)).quick(32, False)
    H.flush('houses')
    left_houses()
    return h1, h2


def left_houses():
    """Home, whose tiled roof lies right under the painter, and the grey roof beyond it."""
    H = Heap()
    x, y1, ze = NEAR_EAVE
    y0, run = -27.2, 4.45
    E = Frame((x, y0), (0, 1), 1)                          # u north, w west
    L, D, over = y1 - y0, 2 * run, .5
    F = Frame((x - over, y0 + .3), (0, 1), 1)
    w = L - .6
    z = ze - .1
    H.pane('cream', F, 0, w, -.05, z)
    for W in (F.side_wall(0, False), F.side_wall(w, True)):  # gables
        d = D - 2 * over
        zr = ze + PITCH * run - .06
        P = [(0, 0, -.05), (d, 0, -.05), (d, 0, z + PITCH * over), (d / 2, 0, zr), (0, 0, z + PITCH * over)]
        H.add('cream', [W(*p) for p in P], [(0, 1, 2, 3, 4)], flip=W.side < 0, local=P)
        window(H, W, 1.6, 2.8, 3.8, 5.0, 5)
        window(H, W, 5.0, 6.2, 3.8, 5.0, 2)
        window(H, W, 1.8, 3.2, .95, 2.2, 13)
        H.box('kerb', (0, -.03, -.05), (d, 0, .28), W, skip=(0, 4))
    H.box('kerb', (0, -.03, -.05), (w, 0, .28), F, skip=(0, 4))
    H.box('trim', (-.02, -.05, 2.75), (w + .02, 0, 2.95), F, skip=(4,))
    g = sum(HOME_GATE) / 2 - (y0 + .3)                     # the front door stands at the end of the path
    door(H, F, g - .46, g + .46, 2.08, glass=3)
    awning(H, F, g - 1.3, g + 1.3, 2.3, 2.72, 1.35)
    H.turned('bulb', F(g + .82, -.16, 1.98), [(0, 0), (.06, .02), (.08, .08), (.07, .13), (0, .15)], 12)
    LIT.append((F(g + .8, -.5, 2.0), None, 22, .08))
    window(H, F, 1.6, 3.7, .85, 2.25, 0, 3, bar=.7)
    LIT.append((F(2.65, -.4, 1.6), F(2.65, -4, .3), 14, 1.4))
    window(H, F, 13.0, 15.0, .85, 2.25, 14, 2)
    for u, k in ((2.6, 4), (6.8, 6), (g, 8), (14.2, 5)):
        window(H, F, u - .85, u + .85, 3.75, 5.0, k, 2, bar=.66)
    pipe(H, F, .12, ze)
    pipe(H, F, w - .15, ze)
    # the path from the gate
    a, b = HOME_GATE
    H.box('slabs', (x - over, a + .05, -.02), (-FENCE - .02, b - .05, .015), skip=(0, 2, 3, 4, 5))
    for y in (a, b):
        H.box('kerb', (x - over, y - .05, -.02), (-FENCE - .1, y + .05, .05), skip=(0,))
    # the tiles, every one of them on the side the painter sees
    near_roof(H, x, y0, y1, ze, run)
    # the back slope, the gutter, the boards along the gables
    n = 14
    size = MATS['tile-red']['size']
    for i in range(n):
        s0, s1 = run * i / n, run * (i + 1) / n
        A = lambda s, y, q: (x - D + s, y, ze + PITCH * s + q)
        V = [A(s0, y1, .035), A(s0, y0, .035), A(s1, y0, .004), A(s1, y1, .004)]
        H.add('tile-red', V, [(0, 1, 2, 3)], [(0, i / 8), (L / size[0], i / 8), (L / size[0], (i + 1) / 8 - .004), (0, (i + 1) / 8 - .004)])
    for y in (y0 + .03, y1 - .03):
        for s in (0, 1):
            p, q = (x - s * D, y, ze - .0), (x - run, y, ze + PITCH * run)
            H.beam('trim', p, q, .04, .16)
    H.beam('dark', (x + .05, y0, ze + .005), (x + .05, y1, ze + .005), .08, .09)
    H.add('trim', [(x, y0, ze - .08), (x, y1, ze - .08), (x - over, y1, ze - .08), (x - over, y0, ze - .08)], [(0, 1, 2, 3)[::-1]])
    # the grey roof: its corner, eaves and hip from the painting
    c = VIEW.on(264, 470, 'z', 5.35)
    C = (c.x, c.y)
    h = House(H, C, 0, 14.4, 15, 5.35, 1, 'greywall', 'slate', .5)
    window(H, h.F, 1.2, 3.0, 3.6, 4.8, 5)
    window(H, h.F, 6.2, 8.0, 3.6, 4.8, 8)
    window(H, h.F, 1.0, 3.2, .85, 2.25, 13, 3)
    door(H, h.F, 5.0, 5.9, glass=12)
    awning(H, h.F, 4.2, 6.7, 2.3, 2.65, 1.2)
    window(H, h.S, 3.2, 4.4, 3.5, 4.6, 4)
    window(H, h.S, 6.4, 7.6, 1.0, 2.2, 6)
    pipe(H, h.F, .1, 5.35)
    S = h.E.side_wall(0, False)
    # chimneys on it, and the dormer at the picture's edge
    for px_, py, inn, w, m, top in ((130, 400, 2.6, .85, 2, 352), (72, 362, 5.4, .9, 1, 335)):
        q = VIEW.ray(px_, py)
        k = (C[1] + inn - VIEW.at.y) / q.y
        p = VIEW.at + q * k
        zt = (VIEW.at + VIEW.ray(px_, top) * k).z
        chimney(H, (p.x, p.y), 0, w, .6, p.z - 1.2, zt - .2, m)
    u, _ = S.hit(20, 400, 1.6)
    H.box('greywall', (u - .75, 1.0, 5.6), (u + .75, 3.4, 7.05), S, skip=(0, 4))
    window(H, Frame(S(u, 1.0)[:2], S.d, S.side), -.55, .55, 6.0, 6.85, 14)
    H.box('slate', (u - .95, .85, 7.05), (u + .95, 3.8, 7.15), S)
    H.flush('left-houses')


def near_tile(px, py, q):
    """Metres along the near roof, its course and a size, for a pixel of the painting."""
    x, y1, ze = NEAR_EAVE
    E = Frame((x, -27.2), (0, 1), 1)
    p = on_roof(E, ze, PITCH, px, py)
    return p.y + 27.2, (x - p.x) * math.hypot(1, PITCH) / .215, q


def near_roof(H, x, y0, y1, ze, run):
    """Each tile has its roll, its foot and its own colour."""
    sl = math.hypot(1, PITCH)
    course, wide = .215, .345
    n, m = round(run * sl / course), round((y1 - y0 - .12) / wide)
    dy, ds = (y1 - y0 - .12) / m, run / n
    prof = ((0, .008), (.05, .021), (.13, .023), (.20, .006), (.34, .002), (.46, .010), (.56, .010), (.68, .002), (.86, .002), (.94, .005), (1.0, .008))
    up = Vector((-PITCH, 0, 0)) / sl + Vector((0, 0, 1 / sl))
    up = Vector((PITCH, 0, 1)) / sl
    r = random.Random(77)
    chalk = [near_tile(x, y, q) for x, y, q in ((175, 560, 1.2), (235, 592, 1.5), (45, 494, .8), (330, 640, .7), (120, 680, .8), (300, 600, .7), (20, 560, .5), (150, 520, .5))]
    k = len(prof)
    for i in range(n):
        for j in range(m):
            y = y0 + .06 + j * dy
            a, b = Vector((x - i * ds, y, ze + PITCH * i * ds)), Vector((x - (i + 1.06) * ds, y, ze + PITCH * (i + 1.06) * ds))
            jig = r.uniform(-.004, .006)
            t = r.random()
            white = any(math.hypot((y - y0 - c) / q, (i - e) / q / 1.9) < r.uniform(.3, 1.0) for c, e, q in chalk)
            row, col = (5, r.randrange(NT)) if white and t < .75 else (4, r.randrange(NT)) if t < .16 else (r.randrange(4), r.randrange(NT))
            V, U = [], []
            for c, g, v in ((a, .024 + jig, .97), (b, .002, .02)):
                for u, h in prof:
                    V.append(c + Vector((0, u * dy, 0)) + up * (h * (1.0 if v > .5 else .9) + g))
                    U.append(((col + .02 + .96 * u) / NT, 1 - (row + v) / NT))
            for u, h in prof[::1]:                         # the foot, down to the tile below
                V.append(a + Vector((0, u * dy, 0)) + up * -.004)
                U.append(((col + .02 + .96 * u) / NT, 1 - (row + .99) / NT))
            F = [(q, q + 1, q + 1 + k, q + k) for q in range(k - 1)]
            G = [(2 * k + q, 2 * k + q + 1, q + 1, q) for q in range(k - 1)]
            H.add('tile-near', V, F, U, smooth=True)
            H.add('rubber', V, G, U)                       # the feet stay dark, whatever lamp shines up the roof
    for q in (-.012, -.05):                                # felt and boards, so that no light comes through the joints
        L = [(x + .02, y0, ze + q), (x + .02, y1, ze + q), (x - run, y1, ze + PITCH * run + q), (x - run, y0, ze + PITCH * run + q)]
        H.quad('rubber', L[::-1] if q < -.02 else L)
    H.box('rubber', (x - .52, y0 + .01, ze - .1), (x + .04, y1 - .01, ze - .06))
    H.beam('trim', (x + .035, y0, ze + .078), (x + .035, y1, ze + .078), .026, .09)
    lift = Vector((0, 0, .085))
    for y in (y0 + .05, y1 - .05):                         # caps along the gables, then the ridge
        hip_tiles(H, 'tile-near', Vector((x + .04, y, ze)) + lift, Vector((x - run, y, ze + PITCH * run)) + lift * .7, .115, sides=8)
    hip_tiles(H, 'tile-near', Vector((x - run, y0, ze + PITCH * run + .03)), Vector((x - run, y1, ze + PITCH * run + .03)), .12, sides=8)


# -- lamps and poles -----------------------------------------------------------------------------------------------------------

def lamp(H, x, y, top=5.62, reach=1.3, lit=True, sides=10):
    """A tall steel pole whose arm sweeps up and out over the road."""
    s = -1 if x > 0 else 1
    H.turned('pole', (x, y, 0), [(.13, 0), (.13, .05), (.1, .06), (.085, .95), (.06, 1.05), (.05, top - .25)], sides)
    arm = spline([(x, y, top - .25), (x, y, top - .08), (x + s * .14, y, top), (x + s * reach * .55, y, top + .16), (x + s * reach, y, top + .27)], .2)
    for p, q in zip(arm, arm[1:]):
        H.rod('pole', p, q, .036, 8 if sides > 8 else 5)
    c = Vector((x + s * (reach + .22), y, top + .27))
    # the head: a flat oval lantern with a glowing underside
    n = 14
    ring = lambda a, b, z: [c + Vector((math.cos(t) * a, math.sin(t) * b, z)) for t in (math.tau * k / n for k in range(n))]
    V = ring(.3, .12, 0) + ring(.27, .1, .06) + ring(.1, .04, .1)
    H.add('pole', V, [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(2) for k in range(n)] + [tuple(range(2 * n, 3 * n))], smooth=True)
    V = ring(.28, .11, .01) + ring(.2, .085, -.1)
    H.add('lens' if lit else 'gutter', V, [(k, k + n, (k + 1) % n + n, (k + 1) % n) for k in range(n)] + [tuple(range(n, 2 * n))[::-1]], smooth=True)
    return c


HEADS = []
TREE_LIT = (((6.7, 17.4, 3.2), 26, 7500), ((6.6, 33.9, 2.7), 42, 1500))      # the trees the painter sees under the first two lamps: at, cone, watts
GLOW = Heap()


def lamps():
    H = Heap()
    for y in LAMP_Y:
        HEADS.append(lamp(H, 3.91, y, sides=12 if y < 40 else 6, reach=1.3 if y < 40 else .25))      # the far ones hang less far out: their light in the wet road stays in the painter's sight
    for y in (-18.9, -44.7):
        HEADS.append(lamp(H, 3.91, y))
    for y in (72, 98, 124, 150):
        HEADS.append(lamp(H, -3.91, y, sides=6))
    p = LANE_WALL[1](20, .4, 0)
    HEADS.append(Vector((26.5, LANE[0] + .5, 2.9)))
    H.box('dark', (26.4, LANE[0] - .02, 2.75), (26.6, LANE[0] + .3, 2.8))
    H.box('bulb', (26.42, LANE[0] + .36, 2.55), (26.58, LANE[0] + .52, 2.8))
    for c in HEADS[2:]:                                    # far off, only their glow is left
        if c.y > 50:
            card(GLOW, c - Vector((0, .3, .1)), .3 + c.y / 520, 1, Vector((0, -20, 7)))
    for c in HEADS[:2]:                                    # and the near ones shine into the rain
        p = c + (VIEW.at - c).normalized() * .35 - Vector((0, 0, .12))
        card(GLOW, p, .85, 0, VIEW.at, 'halo')
    # timber power poles on the west side, with their wires
    ys = (17.5, 55, 92, 130, 168)
    tops = []
    for y in ys:
        z = 8.0
        if y < 20:                                         # the first is a thin steel mast without wires
            H.rod('pole', (-3.95, y, -.05), (-3.95, y, z), .06, 8, .045, caps=True)
            H.turned('pole', (-3.95, y, 0), [(.11, 0), (.11, .5), (.06, .6)], 8)
            continue
        H.rod('bark', (-3.95, y, -.05), (-3.95, y, z), .13, 10, .1, caps=True)
        H.box('bark', (-4.85, y - .05, z - .7), (-3.05, y + .05, z - .58))
        for x in (-4.7, -4.2, -3.7, -3.2):
            H.turned('kerb', (x, y, z - .58), [(.03, 0), (.045, .05), (.03, .08), (.045, .11), (0, .13)], 6)
        tops.append([(x, y, z - .46) for x in (-4.7, -4.2, -3.7, -3.2)])
    for A, B in zip(tops, tops[1:]):
        for p, q in zip(A, B):
            L = [Vector(p).lerp(Vector(q), t) - Vector((0, 0, .9 * 4 * t * (1 - t))) for t in np.linspace(0, 1, 9)]
            for a, b in zip(L, L[1:]):
                H.rod('dark', a, b, .009, 3)
    H.flush('lamps')


# -- plants ---------------------------------------------------------------------------------------------------------------------

CLEARING = ((383, 244), (410, 262), (440, 296), (470, 322), (505, 356), (535, 392), (555, 401), (580, 428), (640, 505), (720, 530))      # the painting: left end of the road at each height


def in_the_way(p, reach=0.):
    """Which of the points (n x 3) west of the road stand between the painter and the road he shows."""
    q = np.asarray(p, float) - np.array(VIEW.at)
    d = np.maximum(q @ np.array(VIEW.ahead), .1)
    px_, py = W / 2 + VIEW.f * (q @ np.array(VIEW.right)) / d, H / 2 - VIEW.f * (q @ np.array(VIEW.up)) / d
    y, x = zip(*CLEARING)
    return (py > 380) & (px_ + VIEW.f * reach / d > np.interp(py, y, x)) & (np.asarray(p)[:, 0] < -3) & (d < 260)


class Leaves:
    """Sprigs of leaves on cards, lit as one soft mass."""

    def __init__(self):
        self.p, self.t, self.n = [], [], []
        self.cores = Heap()
        self.r = np.random.default_rng(9)

    def bush(self, c, size, lobes=6, cards=260, leaf=.42, tone=(0, 1, 2), core=True, flat=.0):
        """A shrub or crown round c (its middle), `size` the half widths."""
        r, c, size = self.r, np.array(c, float), np.array(size, float)
        d = r.normal(size=(lobes, 3))
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        L = c + d * size * r.uniform(.35, .6, (lobes, 1))
        rad = size * r.uniform(.45, .62, (lobes, 1))
        L = np.vstack([L, c[None]])
        rad = np.vstack([rad, (size * .72)[None]])
        more = cards * 4
        i = r.integers(lobes + 1, size=more)
        q = r.normal(size=(more, 3))
        q[:, 2] = q[:, 2] * .8 + .25
        q /= np.linalg.norm(q, axis=1, keepdims=True)
        out = np.where(r.random((more, 1)) < .16, r.uniform(1.08, 1.3, (more, 1)), r.uniform(.78, 1.08, (more, 1)))   # some stand out of the round
        pos = L[i] + q * rad[i] * out
        deep = (((pos[:, None] - L[None]) / rad[None]) ** 2).sum(2).min(1)     # keep those on the outside
        keep = np.argsort(-np.minimum(deep, .62 + .1 * r.random(more)), kind='stable')[:cards]
        keep = keep[~in_the_way(pos[keep], leaf * .4)]
        if not len(keep):
            return
        i, q, pos, cards = i[keep], q[keep], pos[keep], len(keep)
        pos[:, 2] = np.maximum(pos[:, 2], .12)
        face = q + r.normal(size=(cards, 3)) * .55
        face /= np.linalg.norm(face, axis=1, keepdims=True)
        up = np.array([0, 0, 1.]) + r.normal(size=(cards, 3)) * .6
        a = np.cross(up, face)
        a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9
        b = np.cross(face, a)
        s = leaf * r.uniform(.55, 1.2, (cards, 1)) / 2
        self.p.append(np.stack([pos - a * s - b * s, pos + a * s - b * s, pos + a * s + b * s, pos - a * s + b * s], 1))
        n = (pos - c) / size
        n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9) * .6 + q * .6 + np.array([0, 0, .25])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        self.n.append(np.repeat(n[:, None], 4, 1))
        k = np.array(tone)[r.integers(len(tone), size=cards)]
        i, j = k // 2, k % 2
        u0, v0 = j * .5 + .01, 1 - (i + 1) * .5 + .01
        self.t.append(np.stack([np.stack([u0, v0], 1), np.stack([u0 + .48, v0], 1), np.stack([u0 + .48, v0 + .48], 1), np.stack([u0, v0 + .48], 1)], 1))
        if core:
            for l, q in zip(L, rad):                       # dark hearts, so that nothing shines through
                if in_the_way(l[None], .66 * float(max(q)))[0]:
                    continue
                k_ = 6
                P = [(math.sin(math.pi * e / 4) * math.cos(t), math.sin(math.pi * e / 4) * math.sin(t), math.cos(math.pi * e / 4)) for e in range(1, 4) for t in (math.tau * g / k_ for g in range(k_))]
                P += [(0, 0, 1), (0, 0, -1)]
                V = [(l[0] + x * q[0] * .66, l[1] + y * q[1] * .66, max(.0, l[2] + z * q[2] * .66)) for x, y, z in P]
                F = [(e * k_ + g, (e + 1) * k_ + g, (e + 1) * k_ + (g + 1) % k_, e * k_ + (g + 1) % k_) for e in range(2) for g in range(k_)]
                F += [(18, g, (g + 1) % k_) for g in range(k_)] + [(19, 12 + (g + 1) % k_, 12 + g) for g in range(k_)]
                self.cores.add('core', V, F, smooth=True)

    def tree(self, at, height, size, trunk=.12, **kw):
        """at: foot; height: of the crown's middle."""
        x, y = at
        c = Vector((x, y, height))
        for k in range(3):
            q = c + Vector((self.r.uniform(-.5, .5) * size[0], self.r.uniform(-.5, .5) * size[1], self.r.uniform(-.1, .3) * size[2]))
            f = Vector((x, y, max(.3, height - size[2] * .9)))
            self.cores.rod('bark', f, q, trunk * .6, 6, trunk * .3)
        self.cores.rod('bark', (x, y, -.05), (x, y, max(.35, height - size[2] * .85)), trunk, 7, trunk * .75)
        self.bush(c, size, **kw)

    def flush(self, name):
        P, T, N = np.concatenate(self.p).reshape(-1, 3), np.concatenate(self.t).reshape(-1, 2), np.concatenate(self.n).reshape(-1, 3)
        me = bpy.data.meshes.new(name)
        n = len(P) // 4
        me.from_pydata(P.tolist(), [], np.arange(4 * n).reshape(-1, 4).tolist())
        me.materials.append(MATS['leaf'])
        me.uv_layers.new(name='UVMap').data.foreach_set('uv', T.astype(np.float32).ravel())
        me.polygons.foreach_set('use_smooth', [True] * n)
        me.normals_split_custom_set(N.tolist())
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        self.cores.flush(name + '-wood')
        return ob


def seen_at(px, py, x):
    """Where the painting's pixel lies on the plane x = value: (y, z)."""
    p = VIEW.on(px, py, 'x', x)
    return p.y, p.z


def spread(px, py, x, wide, high):
    """The half sizes of something `wide` x `high` pixels big there."""
    k = (VIEW.on(px, py, 'x', x) - VIEW.at).dot(VIEW.ahead) / VIEW.f
    return wide * k / 2, high * k / 2


def plants():
    P = Leaves()
    G, D, Y = (0, 0, 1, 2), (0, 2, 2), (1, 3, 3)
    # east, from the painting: middle (px, py), size in pixels, the garden depth x it stands at
    for px_, py, x, w, h, tone, n, leaf, tree in (
            (692, 508, 6.7, 150, 130, (1, 3, 1, 1), 1000, .44, True), (560, 474, 6.6, 66, 74, (0, 1, 1), 300, .5, True), (482, 424, 6.6, 70, 46, (1, 3), 240, .6, True), (436, 408, 6.4, 40, 34, (1, 3, 0), 120, .7, True),
            (782, 440, 11.4, 104, 185, D, 1100, .56, True),
            (782, 578, 6.5, 62, 66, (1, 1, 0), 280, .4, False), (836, 586, 7.2, 96, 80, G, 380, .42, False), (905, 600, 7.4, 96, 92, G, 420, .42, False),
            (1150, 640, 6.9, 190, 150, G, 900, .42, False), (1255, 625, 7.4, 190, 230, D, 1100, .46, False), (1010, 655, 7.3, 130, 74, G, 420, .36, False), (950, 640, 6.4, 80, 50, (0, 1), 240, .34, False),
            (1030, 640, 8.8, 70, 60, G, 240, .34, False)):
        y, z = seen_at(px_, py, x)
        a, b = spread(px_, py, x, w, h)
        z = max(z, b * .8)
        s = (min(a, 1.9 if x < 9 else 3), a, b)
        if tree:
            P.tree((x, y), z, s, .1 if x < 9 else .2, lobes=9, cards=n, leaf=leaf, tone=tone)
        else:
            P.bush((x, y, z), s, 7, n, leaf, tone)
    # hedges along the fences where the painting shows only dark green
    r = random.Random(41)
    for a, b, x, dense in ((14, 34, 6.6, 1), (34, 60, 6.6, .7), (60, 205, 6.6, .3), (-12, -6, 7.0, 1), (-45, -19, 6.7, 1)):
        y = a
        while y < b:
            h = r.uniform(.65, 1.25)
            if not -27.2 < y < -24.6:
                P.bush((x + r.uniform(-.3, .5), y, h * .8), (.9, r.uniform(.9, 1.3), h), 4, int(170 * dense), .42 if dense == 1 else .6, r.choice([G, D, (0, 1)]), core=True)
            y += r.uniform(1.9, 3.0) / max(.5, dense)
    # west: the shrubs and trees beside the road, whose tops the painting shows
    for px_, py, x, w, h, tone, n, leaf in ((452, 684, -6.4, 128, 140, G, 900, .4), (392, 596, -6.5, 66, 100, D, 500, .4), (306, 508, -6.9, 120, 165, (0, 1, 2, 1), 1200, .46), (262, 446, -7.2, 84, 110, G, 600, .55),
                                            (222, 412, -7.4, 64, 80, D, 400, .6), (185, 384, -8.0, 90, 70, D, 400, .8), (196, 352, -9.0, 60, 44, D, 260, .9)):
        y, z = seen_at(px_, py, x)
        a, b = spread(px_, py, x, w, h)
        z = max(z, b * .7)
        P.tree((x, y), z, (min(a, 1.7), a, b), .13, lobes=9, cards=n, leaf=leaf, tone=tone)
        if z > b * 1.1:
            P.bush((x - .1, y + .3, z * .42), (1.25, a * 1.15, z * .45), 7, int(n * .7), leaf, tone)
    y = -12.6                                              # one long hedge behind the west fence, that hangs a little over it
    while y < 27:
        h = 1.55 + .3 * math.sin(y * .9) + r.uniform(-.2, .3)
        P.bush((-6.3 + r.uniform(-.15, .15), y, h * .86), (1.12, 1.35, h), 6, 380 if y < 8 else 240, .3 if y < 8 else .42, r.choice([D, G, (0, 2)]))
        y += r.uniform(1.25, 1.75)
    for y, z in ((-7.6, 2.7), (-4.9, 3.1), (-2.4, 3.35), (.2, 3.5), (2.9, 3.5), (5.4, 3.6)):      # and trees growing out of it
        P.tree((-6.6 + r.uniform(-.1, .1), y), z, (1.2, 1.75, 1.35), .11, lobes=9, cards=560, leaf=.36, tone=D)
    y = 27
    while y < 205:
        P.tree((-7.3 + r.uniform(-.3, .2), y), r.uniform(2.2, 3.1), (1.3, 2.0, 1.6), .12, lobes=6, cards=260 if y < 60 else 130, leaf=.6 if y < 60 else .9, tone=r.choice([G, D]))
        y += r.uniform(4, 6.5)
    for x, y, z in ((-2.5, 224, 4.6), (2.5, 228, 4.2), (0, 236, 6.5), (-7, 221, 5.5), (7, 224, 5.2)):   # trees close the street far off
        P.bush((x, y, z), (3.4, 3.4, z), 9, 260, 1.0, D)
    for y in (-13.7, -12.0, -18.6, -20.7, -23.2, -25.8, -29.4, -32, -35, -38, -41):
        h = r.uniform(.5, .95)
        P.bush((-6.35 + r.uniform(-.2, .3), y, h * .8), (.8, r.uniform(.8, 1.15), h), 4, 200, .38, r.choice([G, D, (0, 1)]))
    # big trees: behind the grey roof, over the red one, and around the ends of the street
    for px_, py, d, w, h, n in ((62, 318, 46, 140, 96, 900), (1168, 342, 42, 76, 46, 420), (482, 316, 100, 74, 50, 420), (700, 312, 190, 50, 38, 260), (792, 316, 160, 78, 40, 300), (228, 322, 140, 80, 32, 260), (150, 336, 90, 80, 44, 260)):
        p = VIEW.away(px_, py, d)
        k = d / VIEW.f / 2
        for q in (-.95, -.3, .45, 1.0):                    # its skirts, down to the roofs in front
            for e, g in ((1.0, 1), (2.1, 1.25)):
                P.bush((p.x + w * k * q * g, p.y + q * 2, p.z - h * k * (e + R.uniform(-.2, .2))), (w * k * .75, w * k * .7, h * k * .9), 6, int(n * .28), max(.55, d / 75), D)
        P.bush(p, (w * k, w * k, h * k), 11, n, max(.55, d / 75), D)
    for x, y, z, s in ((-16, -4, 5.0, 3.2), (-15.5, -50, 5.4, 3.4), (17, -54, 5.2, 3.0), (3, -64.5, 3.6, 2.2), (-9, -62, 4.4, 2.8), (33, -61, 4.6, 2.6), (19, -9.5, 5, 2.4), (15, -21.8, 5.6, 2.6), (32, -21, 5, 2.4), (40, -10, 5.5, 2.6),
                       (22, 12.6, 5.2, 2.6), (24, 24, 5.6, 2.6)):
        P.bush((x, y, z - s * .8), (s * 1.25, s * 1.2, s * .75), 8, 380, .75, D)
        P.tree((x, y), z, (s, s, s * .85), .2, lobes=10, cards=520, leaf=.75, tone=r.choice([D, G]))
    P.flush('plants')


# -- the suburbs, the city and the sky ---------------------------------------------------------------------------------------------

def rise(x, y):
    """How high the land lies: flat round the street, then up to the ridge the city stands on."""
    d = math.hypot(x, y)
    if d < 150:
        return -.2
    a = math.degrees(math.atan2(x, y))
    crest = 47 + 9 * math.sin(math.radians(a * 2 + 200)) + 5 * math.sin(math.radians(a * 5 + 40))
    w = math.radians(a - (19.4 - 24))                      # the left of the painting stands higher
    crest += 12 * math.exp(-(w / .2) ** 2)
    t = min(1, (d - 150) / 520)
    return -.2 + crest * (t * t * (1.6 - .6 * t) * .55 + t * .45)


def suburbs():
    H, r = Heap(), random.Random(51)
    # the land
    rings = [58, 90, 130, 170, 220, 290, 380, 480, 580, 680, 760]
    n = 72
    V, U = [], []
    for d in rings:
        for k in range(n):
            x, y = math.sin(math.tau * k / n) * d, math.cos(math.tau * k / n) * d
            V.append((x, y, rise(x, y) - .1))
            U.append(far_uv('ground', d))
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(rings) - 1) for k in range(n)]
    F = [f for f in F if not (rings[f[0] // n] < 215 and all(abs(V[q][0]) < 26 for q in f) and V[f[0]][1] > 0)]
    H.add('far', V, F, U, flip=True)
    for a, b in ((-60, -26), (-26, 0), (0, 26), (26, 60)):        # the bank at the street's end, up to the hill
        H.quad('far', [(a, 213, -.4), (b, 213, -.4), (b, 222, 4.4), (a, 222, 4.4)], [far_uv('tree-side', 200)] * 4)
    eye = Vector((0, 0, 4))
    spots = []
    # houses in rough rows; more and smaller as they go
    for lo, hi, count, s0 in ((44, 90, 90, 1), (90, 150, 210, 1), (150, 260, 380, .85), (260, 420, 520, .9), (420, 640, 620, 1.0)):
        got = tries = 0
        while got < count and tries < count * 9:
            tries += 1
            a, d = r.uniform(0, math.tau), math.sqrt(r.uniform(lo * lo, hi * hi))
            if r.random() < .45:                           # most of them where the painter looks
                a = math.radians(r.uniform(-14, 52))
            x, y = math.sin(a) * d, math.cos(a) * d
            if abs(x) < 27 and y > -20 and y < 225 or (-33 < x < 52 and -88 < y < 20) or any(abs(x - p) < 11 * s0 and abs(y - q) < 10 * s0 for p, q in spots[-420:]):
                continue
            spots.append((x, y))
            got += 1
            w, l, e, p = r.uniform(4, 6) * s0, r.uniform(5, 9) * s0, r.uniform(3.0, 5.4) * s0, r.uniform(.4, .55)
            if lo == 44:
                e = r.uniform(3.4, 5.2)
            t = r.choice((0, 0, .1, math.pi / 2)) + r.uniform(-.06, .06)
            c, s = math.cos(t), math.sin(t)
            z = rise(x, y)
            q = lambda u, v, h: Vector((x + u * c - v * s, y + u * s + v * c, z + h))
            kind = r.choice(('red', 'red', 'slate', 'slate', 'slate'))
            wall = r.choice(('wall-warm', 'wall-grey', 'wall-dark', 'wall-dark', 'brick', 'pale' if d > 150 else 'wall-dark'))
            o = .4 * s0
            E = [q(-w - o, -l - o, e), q(w + o, -l - o, e), q(w + o, l + o, e), q(-w - o, l + o, e)]
            rg = [q(0, -l + w, e + p * w), q(0, l - w, e + p * w)] if l > w else [q(0, -.1, e + p * w), q(0, .1, e + p * w)]
            for f in ((E[0], E[1], rg[0]), (E[2], E[3], rg[1]), (E[1], E[2], rg[1], rg[0]), (E[3], E[0], rg[0], rg[1])):
                n_ = (f[1] - f[0]).cross(f[2] - f[0])
                if n_.dot(Vector((0, 0, 6)) - f[0]) <= 0 and d < 260:
                    pass
                elif n_.dot(Vector((0, 0, 9)) - f[0]) <= 0:
                    continue
                top = kind + ('-top' if n_.normalized().dot(Vector((-.45, -.3, .85))) > .78 else '-side')
                if d < 150:                                # close enough to show their tiles
                    g, ux = 'tile-red' if kind == 'red' else 'tile-slate', (f[1] - f[0]).normalized()
                    uy = n_.normalized().cross(ux)
                    H.quad(g, f, [((v - f[0]).dot(ux) / 2.4, (v - f[0]).dot(uy) / 2.64) for v in f])
                else:
                    H.quad('far', f, [far_uv(top, d)] * len(f))
            B = [q(-w, -l, 0), q(w, -l, 0), q(w, l, 0), q(-w, l, 0)]
            for i in range(4):
                p0, p1 = B[i] - Vector((0, 0, 3)), B[(i + 1) % 4] - Vector((0, 0, 3))
                n_ = (p1 - p0).cross(Vector((0, 0, 1)))
                if n_.dot(Vector((0, 0, 6)) - p0) <= 0:
                    continue
                m_ = wall if r.random() > .03 or d < 130 else 'warm-lit'
                P = (p0, p1, p1 + Vector((0, 0, e + 3)), p0 + Vector((0, 0, e + 3)))
                if d < 150:
                    H.quad({'wall-warm': 'cream', 'wall-grey': 'greywall', 'brick': 'brick'}.get(m_, 'tan'), P)
                else:
                    H.quad('far', P, [far_uv(m_, d)] * 4)
                if d < 460 and r.random() < .85:           # windows
                    n_.normalize()
                    ln = (p1 - p0).length
                    along = (p1 - p0).normalized()
                    for g in range(r.randint(1, 2 if d < 150 else 3)):
                        u = r.uniform(.15, .8) * ln
                        b0 = B[i] + along * u + n_ * .08 + Vector((0, 0, e * r.uniform(.3, .62)))
                        hh, ww = r.uniform(.9, 1.3), r.uniform(1, 2.2)
                        H.quad('panes', (b0, b0 + along * ww, b0 + along * ww + Vector((0, 0, hh)), b0 + Vector((0, 0, hh))), cell(r.choice([0, 1, 9, 13, 2, 8, 5, 4, 14] if d < 150 else [0, 1, 9, 13, 8, 5])))
            if d < 200 and r.random() < .5:                # a chimney
                u, v = r.uniform(-.5, .5) * w, r.uniform(-.5, .5) * l
                for i, (du, dv) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
                    k = .45
                    a0, a1 = q(u + k * (du - dv), v + k * (dv + du), 0), q(u + k * (du + dv), v + k * (dv - du), 0)
                    H.quad('far', (a1 + Vector((0, 0, e)), a0 + Vector((0, 0, e)), a0 + Vector((0, 0, e + p * w + .9)), a1 + Vector((0, 0, e + p * w + .9))), [far_uv('brick', d + 60)] * 4)
    # trees between them
    for lo, hi, count in ((46, 100, 90), (100, 200, 150), (200, 380, 170), (380, 640, 190)):
        for _ in range(count):
            a, d = r.uniform(0, math.tau), math.sqrt(r.uniform(lo * lo, hi * hi))
            if r.random() < .4:
                a = math.radians(r.uniform(-14, 52))
            x, y = math.sin(a) * d, math.cos(a) * d
            if abs(x) < 24 and y > -20 and y < 225 or (-33 < x < 52 and -88 < y < 20):
                continue
            s = r.uniform(1.8, 3.6) * (1 + d / 1500)
            blob(H, r, (x, y, rise(x, y) + s * r.uniform(.8, 1.15)), s, s * r.uniform(.7, 1), d, 7 if d < 200 else 6)
    H.flush('suburbs')


def blob(H, r, c, s, h, d, k=7):
    """A far tree: a lumpy ball, lighter on top."""
    V, U = [], []
    for e in range(5):
        for g in range(k):
            t, f = math.tau * (g + .5 * (e % 2)) / k, math.pi * (e + .35) / 4.7
            q = r.uniform(.78, 1.15)
            V.append((c[0] + math.sin(f) * math.cos(t) * s * q, c[1] + math.sin(f) * math.sin(t) * s * q, c[2] + math.cos(f) * h * q))
            U.append(far_uv('tree-top' if e < 2 else 'tree-side', d))
    F = [(e * k + g, (e + 1) * k + g, (e + 1) * k + (g + 1) % k, e * k + (g + 1) % k) for e in range(4) for g in range(k)] + [tuple(range(k))]
    H.add('far', V, F, U, smooth=True)


def card(H, p, size, kind, to=Vector((0, 0, 4)), m='lights'):
    """A soft light that looks at the street."""
    if (p - VIEW.at).length > 285:                         # the game keeps no order among things beyond 300 m: bring it nearer, as big to the eye
        k = 285 / (p - VIEW.at).length
        p, size = VIEW.at + (p - VIEW.at) * k, size * k
    n = (to - p).normalized()
    a = Vector((0, 0, 1)).cross(n).normalized() * size
    b = n.cross(a).normalized() * size
    H.quad(m, [p - a - b, p + a - b, p + a + b, p - a + b], cell(kind, grid=3 if m == 'lights' else 1))


def block(H, x, y, w, l, z0, z1, k, turn=0, top=True):
    """A tower: its fronts from the picture, one window pattern for every 60 m of height."""
    c, s = math.cos(turn), math.sin(turn)
    P = [(x + u * c - v * s, y + u * s + v * c) for u, v in ((-w, -l), (w, -l), (w, l), (-w, l))]
    d = math.hypot(x, y)
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        n = ((b[1] - a[1]), -(b[0] - a[0]))
        if n[0] * -a[0] + n[1] * -a[1] <= 0:
            continue
        g, h = math.dist(a, b), z1 - z0
        u1, v1 = min(1, g / 30), min(1, h / 62)
        q = cell(k, 0, u1, 1 - v1, 1)
        H.quad('towers', [(*a, z0), (*b, z0), (*b, z1), (*a, z1)], q)
    return P


def city():
    H, L, r = Heap(), GLOW, random.Random(61)
    far = 720
    # the towers of the painting: left, right, top (pixels), pattern, distance, crown
    T = [(718, 740, 198, 9, 0), (749, 784, 186, 11, 0), (780, 792, 206, 10, 0), (816, 850, 212, 8, 0), (850, 874, 216, 13, 0), (880, 911, 172, 13, 0), (963, 1000, 176, 12, 1), (984, 1012, 186, 15, 0), (1000, 1030, 140, 13, 0), (1026, 1043, 206, 5, 0), (1060, 1101, 196, 14, 0), (1065, 1091, 152, 14, 0),
         (1101, 1139, 217, 8, 0), (1170, 1196, 222, 9, 0), (1206, 1240, 219, 8, 0), (1236, 1280, 216, 11, 0), (1280, 1330, 208, 13, 0), (1345, 1380, 196, 11, 0),
         (508, 525, 230, 2, 0), (561, 584, 236, 1, 0), (625, 645, 236, 0, 0), (655, 684, 231, 2, 0), (696, 709, 240, 2, 0),
         (2, 34, 212, 0, 0), (34, 73, 200, 2, 0), (110, 139, 205, 1, 0), (139, 166, 218, 0, 0), (190, 207, 213, 2, 0), (243, 266, 224, 3, 0), (80, 110, 226, 1, 0), (-60, -22, 206, 0, 0), (470, 484, 238, 2, 0)]
    for x0, x1, top, k, _ in T:
        d = far + r.uniform(-60, 50)
        a, b = VIEW.away(x0, top, d), VIEW.away(x1, top, d)
        c = (a + b) / 2
        w = (b - a).length / 2
        block(H, c.x, c.y, w * .97, w * r.uniform(.6, .9), 18, a.z, k, -VIEW.yaw + r.uniform(-.05, .05))
        roofs(H, L, r, c, w, a.z, d)
    # their signs and beacons
    for x, y, s, k in ((835, 203, 4.0, 2), (835, 198, 3.2, 2), (993, 183, 5.0, 2), (1006, 139, 4.2, 2), (1020, 139, 3.4, 0), (1016, 128, 2.4, 3), (890, 167, 1.6, 3), (1066, 152, 1.7, 3), (1088, 152, 1.7, 3), (1077, 161, 3.0, 0), (703, 235, 4.6, 0), (516, 234, 4.0, 2), (861, 228, 3.0, 2), (1070, 252, 3, 2)):
        card(L, VIEW.away(x, y, far - 75), s * .72, k)
    needle(H, L, far - 40)
    # a lower skyline all round, crowded behind the towers
    for i in range(330):
        a = math.radians(r.uniform(-9, 50)) if r.random() < .5 else r.uniform(0, math.tau)
        d = r.uniform(590, 730)
        x, y = math.sin(a) * d, math.cos(a) * d
        z = rise(x, y)
        h = r.uniform(7, 17) if r.random() < .8 else r.uniform(17, 27)
        g = math.degrees(a) % 360
        if 60 < g < 330 and r.random() < .16:
            h = r.uniform(30, 62)
        w = r.uniform(5, 13)
        if 0 < g < 17:                                     # left of the middle only haze stands over the hill, and a tower or two
            h, w = h * (.42 if i % 9 else .85), w * .7
        block(H, x, y, w, w * .8, z - 12, z + h, r.randrange(8), -a)
        c = Vector((x, y, z + h))
        if r.random() < .4:
            roofs(H, L, r, c, w, z + h, d)
    # the low town that climbs into them: flats and offices on the hillside, thinner towards the street
    for i in range(300):
        a = math.radians(r.uniform(-11, 52) if i % 6 else r.uniform(52, 349))
        d = 640 - 290 * r.random() ** 1.5
        x, y = math.sin(a) * d, math.cos(a) * d
        z, w, h = rise(x, y), r.uniform(3.5, 9.5), r.choice((3.5, 4.5, 6, 6, 7.5, 9, 13))
        if .5 + .5 * math.sin(x * .023 + 1.1 * math.sin(y * .019) + .7) < .28:      # gardens and streets between
            continue
        block(H, x, y, w, w * r.uniform(.5, .9), z - 7, z + h, r.randrange(8), -a + r.uniform(-.35, .35))
    # lights over the whole hillside, in clusters with dark gardens between; most are faint, a few are bright
    kinds = (0,) * 7 + (1,) * 3 + (2,) * 1 + (4,) * 20 + (5,) * 7 + (6,) * 4 + (7,) * 28 + (8,) * 8
    glow_ = lambda x, y, z, d, big: card(L, Vector((x, y, z)), d / 1250 * (r.uniform(2.4, 3.4) if big else r.choice((.7, .8, .9, 1.0, 1.2, 1.5, 2.0))), r.choice((0, 1, 1, 2)) if big else r.choice(kinds), VIEW.at if y > 0 else Vector((0, 0, 4)))
    crowd = lambda x, y: .5 + .5 * math.sin(x * .031 + 1.3 * math.sin(y * .017)) * math.sin(y * .023 + 1.7 * math.sin(x * .013) + 2)
    for i in range(1500):
        a = r.uniform(0, math.tau)
        d = math.sqrt(r.uniform(95 ** 2, 660 ** 2))
        x, y = math.sin(a) * d, math.cos(a) * d
        if abs(x) < 27 and y < 235 or (-33 < x < 52 and -88 < y < 20):
            continue
        glow_(x, y, rise(x, y) + r.uniform(2.5, 8.5) * (1 + d / 900), d, r.random() < .04)
    for i in range(3300):
        px_, py = r.uniform(-90, 1370), 238 + 104 * r.random() ** 1.9
        q = VIEW.ray(px_, py)
        d, up = r.uniform(100, 160), r.uniform(2.5, 7)
        while d < 690:                                     # out along the look, until the hill is met
            p = VIEW.at + q * d
            if p.z < rise(p.x, p.y) + up:
                break
            d += 9
        if d >= 690 or abs(p.x) < 25 and p.y < 235 or r.random() > .06 + 1.2 * crowd(p.x, p.y) ** 2.4:
            continue
        glow_(p.x, p.y, p.z, d, r.random() < .03)
    H.flush('city')
    ob = L.flush('city-lights')
    ob.visible_shadow = False


def roofs(H, L, r, c, w, z, d):
    """Plant rooms, masts and red lights on a tower."""
    u = Vector((math.cos(VIEW.yaw), -math.sin(VIEW.yaw), 0))
    if r.random() < .7:
        q = c + u * r.uniform(-.3, .3) * w
        P = [(q.x - w * .4, q.y, z), (q.x + w * .4, q.y - .1, z), (q.x + w * .4, q.y - .1, z + 3), (q.x - w * .4, q.y, z + 3)]
        H.quad('far', P, [far_uv('tower-side', d * 1.1)] * 4)
    if r.random() < .5:
        q = c + u * r.uniform(-.6, .6) * w
        h = r.uniform(4, 11)
        H.quad('far', [(q.x - .35, q.y, z), (q.x + .35, q.y, z), (q.x + .2, q.y, z + h), (q.x - .2, q.y, z + h)], [far_uv('tower-side', d)] * 4)
        if r.random() < .07:
            card(L, Vector((q.x, q.y, z + h)), 1.1, 3)


def needle(H, L, d):
    """The city's tall tower: a thin shaft with guys, a golden turret and a spire."""
    at = VIEW.away(939, 250, d)
    k = d / VIEW.f
    z = lambda py: VIEW.away(939, py, d).z
    dark, side = [far_uv('tower-side', d * .5)], [far_uv('tower', d * .4)]
    S = 12

    def ring(rad, py):
        return [(at.x + math.cos(math.tau * i / S) * rad * k, at.y + math.sin(math.tau * i / S) * rad * k, z(py)) for i in range(S)]
    prof = [(3.0, 262, 0), (2.6, 200, 0), (2.4, 163, 0), (6.0, 161, 0), (8.6, 157.5, 1), (8.8, 154.5, 0), (8.0, 150.5, 0), (8.6, 149, 1), (8.2, 146, 0), (7.0, 142.5, 0), (6.8, 141, 1), (5.6, 138, 0), (3.6, 134, 0), (3.0, 131, 0), (1.7, 128, 0), (1.5, 118, 0), (1.0, 108, 0)]
    for (r0, y0, g), (r1, y1, _) in zip(prof, prof[1:]):
        V = ring(r0, y0) + ring(r1, y1)
        F = [(i, (i + 1) % S, (i + 1) % S + S, i + S) for i in range(S)]
        if g:
            H.add('panes', V, F, [((12 % 4 + .3 + .12 * (i % 2)) / 4, 1 - (12 // 4 + .4) / 4) for i in range(S)] * 2)
        else:
            H.add('far', V, F, dark * (2 * S))
    for i in range(10):                                    # the guys, drawn in at the waist
        t = math.tau * i / 10
        p = [Vector((at.x + math.cos(t) * q * k, at.y + math.sin(t) * q * k, z(py))) for q, py in ((9, 256), (3.4, 214), (2.6, 200))]
        for a, b in zip(p, p[1:]):
            H.rod('far', a, b, .16, 3)
            H.uv[-12:] = dark * 12
    front = Vector((-at.x, -at.y, 0)).normalized() * 9
    for py, s, q in ((143.5, 2.6, 5), (153.5, 2.6, 5), (112, 2.3, 3), (113, 1.2, 3), (133, 1.6, 3), (203, 1.8, 1), (222, 1.4, 1)):
        card(L, Vector((at.x, at.y, z(py))) + front, s, q)


def dome():
    """The sky: three copies of one picture round the whole, the painter's clouds in the middle of the first."""
    H = Heap()
    rad, n = 900, 72
    els = [-4, 0, 2, 4, 6, 8, 10, 12, 15, 18, 22, 27, 33, 40, 50, 62, 76, 90]
    a0 = VIEW.yaw
    V, U = [], []
    for e in els:
        for k in range(n + 1):
            a = a0 + math.tau * k / n - math.pi / 3
            c = math.cos(math.radians(e))
            V.append((math.sin(a) * c * rad, math.cos(a) * c * rad, 8 + math.sin(math.radians(e)) * rad))
            U.append((k * 3 / n, float(np.clip(sky_v(e), .002, .998))))
    m = n + 1
    H.add('sky', V, [(i * m + k, i * m + k + 1, (i + 1) * m + k + 1, (i + 1) * m + k) for i in range(len(els) - 1) for k in range(n)], U, smooth=True)
    H.flush('sky-dome')


def rain():
    """A few sheets of streaks in front of the painter, and some over the road."""
    H = Heap()
    for d, w, u, v in ((2.6, 2.75, .0, .0), (7.5, 7.9, .37, .21)):
        c = VIEW.at + VIEW.ahead * d
        a, b = VIEW.right * w / 2, VIEW.up * w / 2
        H.quad('falling', [c - a - b, c + a - b, c + a + b, c - a + b], [(u, v), (u + 1.9, v), (u + 1.9, v + 1.9), (u, v + 1.9)])
    for i, (y, t) in enumerate(((9, 4), (20, -3), (-7, 5), (-23, -4))):
        c = Vector((0, y, 3.6))
        a, b = Vector((5.6, .1 * t, 0)), Vector((0, 0, 3.8))
        H.quad('falling', [c - a - b, c + a - b, c + a + b, c - a + b], [(.2 * i, 0), (.2 * i + 1.4, 0), (.2 * i + 1.4, .95), (.2 * i, .95)])
    ob = H.flush('rain')
    ob.visible_shadow = ob.visible_glossy = ob.visible_diffuse = False


# -- things on the street --------------------------------------------------------------------------------------------------------------

def car(H, x, y, turn, paint):
    """A parked hatchback: body and cabin as rounded sections along its length (x forward)."""
    a = math.radians(turn)
    W = Frame((x, y), (math.cos(a), math.sin(a)), 1, DROP)
    st = [(-2.02, .42, .7, .66, .8), (-1.96, .28, .9, .76, .82), (-1.3, .22, .94, .82, .84), (0, .2, .92, .84, .84), (.85, .2, .9, .84, .84), (1.6, .24, .82, .8, .8), (1.98, .32, .66, .7, .74), (2.06, .42, .58, .55, .62)]
    V, F = [], []
    for u, lo, hi, wt, wb in st:
        for p in ((-wb, lo), (-wb - .02, (lo + hi) / 2), (-wt, hi - .03), (-wt + .1, hi), (wt - .1, hi), (wt, hi - .03), (wb + .02, (lo + hi) / 2), (wb, lo)):
            V.append(W(u, *p))
    n = 8
    F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(st) - 1) for k in range(n)] + [tuple(range(n))[::-1], tuple(range((len(st) - 1) * n, len(st) * n))]
    H.add(paint, V, [f[::-1] for f in F], smooth=True)
    cab = [(-1.9, .88, .86, .74), (-1.35, 1.36, .62, .6), (-.2, 1.44, .6, .58), (.35, 1.4, .58, .56), (1.12, .88, .78, .7)]
    lo = [W(u, s * .78, .86) for u, *_ in cab for s in (-1, 1)]
    hi = [W(u, s * w, z) for u, z, w, _ in cab for s in (-1, 1)]
    V, k = lo + hi, 2 * len(cab)
    F = []
    for i in range(len(cab) - 1):
        F += [(2 * i + k, 2 * i + 1 + k, 2 * i + 3 + k, 2 * i + 2 + k)]
    H.add('glass', V, [(2 * i, 2 * i + 2, 2 * i + 2 + k, 2 * i + k) for i in range(4)] + [(2 * i + 3, 2 * i + 1, 2 * i + 1 + k, 2 * i + 3 + k) for i in range(4)] + [F[0][::-1], F[3][::-1]])
    H.add(paint, [p + Vector((0, 0, .012)) for p in V], [F[1][::-1], F[2][::-1]])
    for s in (-1, 1):                                      # pillars
        for p, q in ((0, 1), (3, 4)):
            H.beam(paint, lo[2 * p + (s > 0)] if p else lo[s > 0], hi[2 * q + (s > 0)] if p == 0 else hi[2 * p + (s > 0)], .07, .05)
        if s:
            H.beam(paint, W(-.25, s * .775, .88), W(-.25, s * .6, 1.42), .09, .04)
            H.beam(paint, hi[2 + (s > 0)], hi[6 + (s > 0)], .06, .05)
        H.beam(paint, lo[8 + (s > 0)], hi[6 + (s > 0)], .06, .05)
        for u in (-1.28, 1.28):
            c = W(u, s * .8, .31)
            t = W.n * s
            H.rod('rubber', c - t * .16, c + t * .03, .31, 16, caps=True)
            H.rod('gutter', c + t * .02, c + t * .036, .2, 10, caps=True)
        H.box('red', (-2.03, s * .62 - .12, .62), (-1.97, s * .62 + .12, .74), W)
        H.box('trim', (1.98, s * .56 - .14, .5), (2.05, s * .56 + .14, .6), W)
        H.box(paint, (.55, s * .86 - .07, .9), (.68, s * .86 + .07, 1.02), W)
    H.box('letters', (-2.05, -.25, .48), (-2.03, .25, .59), W)


def bench(name, W, u):
    """A slatted seat with its back to the fence."""
    H = Heap()
    for a in (u - .72, u + .72):
        H.box('dark', (a - .025, -.52, 0), (a + .025, -.47, .44), W, skip=(0,))
        H.box('dark', (a - .025, -.12, 0), (a + .025, -.07, .86), W, skip=(0,))
        H.box('dark', (a - .025, -.52, .4), (a + .025, -.07, .44), W)
        H.box('dark', (a - .025, -.52, .62), (a + .025, -.07, .65), W)
        H.box('dark', (a - .025, -.52, .44), (a + .025, -.49, .62), W)
    for i in range(4):
        H.box('paling', (u - .9, -.52 + i * .108, .44), (u + .9, -.43 + i * .108, .47), W)
    for i in range(3):
        H.box('paling', (u - .9, -.145, .56 + i * .11), (u + .9, -.12, .645 + i * .11), W)
    ob = H.flush(name)
    f = round(math.degrees(math.atan2(-W.n.x, -W.n.y))) % 360
    seats = [[round(c, 2) for c in W(u + k, -.3, .47)] for k in (-.45, .45)]
    return mark(ob, use='sit', part=name, seats=seats, face=f)


def letterbox(H, W, u):
    H.box('post', (u - .16, .32, 0), (u + .16, .62, .95), W, skip=(0,))
    H.box('trim', (u - .19, .29, .95), (u + .19, .65, 1.0), W)
    H.box('dark', (u - .11, .312, .74), (u + .11, .325, .78), W)


def barrier(H, x0, x1, y, lamps_=True):
    """Striped boards on feet, with amber lamps."""
    n, y0 = max(1, round((x1 - x0) / 1.9)), y
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n + .05, x0 + (x1 - x0) * (i + 1) / n - .05
        y = y0 + (.0, .10, -.07, .04, -.12)[i % 5]
        for z in (.45, .82):
            H.box('stripes', (a, y - .02, z), (b, y + .02, z + .22))
        for x in (a + .12, b - .12):
            H.box('pole', (x - .025, y - .025, DROP), (x + .025, y + .025, 1.08), skip=(0,))
            H.box('pole', (x - .04, y - .32, DROP), (x + .04, y + .32, DROP + .06), skip=(0,))
        if lamps_:
            H.box('rubber', (a + .05, y - .06, 1.08), (a + .19, y + .06, 1.13))
            H.turned('gutter' if i == 1 else 'amber', (a + .12, y, 1.13), [(.0, 0), (.065, .01), (.07, .08), (.05, .13), (0, .14)], 10)


def cone(H, x, y, z=DROP):
    H.box('rubber', (x - .16, y - .16, z), (x + .16, y + .16, z + .03), skip=(0,))
    H.turned('stripes', (x, y, z + .03), [(.12, 0), (.03, .5), (0, .5)], 10)


def furniture():
    H = Heap()
    # south: roadworks, a hole with a heap beside it, and a car that waits
    barrier(H, -4.95, 4.95, -31.2)
    for x, y in ((-2.4, -32.6), (2.2, -32.9), (-2.7, -37.5), (2.6, -37)):
        cone(H, x, y)
    H.box('rubber', (-1.6, -36.6, DROP), (1.1, -34, DROP + .012), skip=(0,))
    barrier(H, -2.4, 2.2, -38.4, False)
    H.turned('soil', (1.9, -35.3, DROP), [(.95, 0), (.7, .32), (.35, .55), (.0, .62)], 11)
    car(H, -2.25, -41.5, 90, 'car')
    # the lane: two bollards behind its way out
    for y in (LANE[0] + 1.25, LANE[1] - 1.25):
        H.turned('dark', (9.4, y, 0), [(.1, 0), (.1, .05), (.06, .07), (.055, .8), (.07, .82), (.07, .9), (0, .95)], 10)
    car(H, 33, LANE[0] + 1.35, 0, 'car2')
    letterbox(H, EASTF, 5.05)
    letterbox(H, WESTF, HOME_GATE[1] + .75)
    letterbox(H, EASTF, -26.9)
    # wheelie bins by the south fence, a post box
    for y in (-22.2, -22.95):
        P = [(4.36, y - .27), (4.94, y - .27), (4.94, y + .27), (4.36, y + .27)]
        V = [(x_ + (.05 if x_ < 4.6 else -.03), y_ * 1.0 + (.03 if y_ < y else -.03), .06) for x_, y_ in P] + [(x_, y_, .98) for x_, y_ in P]
        H.add('car' if y > -22.5 else 'dark', V, BOX)
        H.box('dark', (4.32, y - .29, .98), (4.98, y + .29, 1.04))
    H.box('car2', (-4.98, -8.1, 0), (-4.55, -7.6, 1.15), skip=(0,))
    H.turned('car2', (-4.765, -7.85, 1.15), [(.33, 0), (.3, .06), (.0, .1)], 4, False)
    H.box('letters', (-4.548, -8.0, .72), (-4.54, -7.7, .9), skip=(4,))
    H.box('dark', (-4.555, -8.02, 1.0), (-4.53, -7.68, 1.05))
    # names on the corner of the lane
    H.rod('pole', (4.7, LANE[1] + .45, 0), (4.7, LANE[1] + .45, 2.9), .035, 8, caps=True)
    H.box('awning', (4.68, LANE[1] + .5, 2.55), (4.72, LANE[1] + 1.75, 2.78))
    H.box('awning', (4.75, LANE[1] + .43, 2.28), (5.95, LANE[1] + .47, 2.5))
    H.flush('street-things')
    words('sign-lane', MATS['letters'], 'WREN LANE', .15, (5.35, LANE[1] + .425, 2.39), (90, 0, 0), .002)
    words('sign-street', MATS['letters'], 'ALDER ST', .15, (4.675, LANE[1] + 1.12, 2.665), (90, 0, -90), .002)
    bench('bench-east', EASTF, -11.0)
    bench('bench-west', WESTF, -4.2)


def ways():
    way('home', (-FENCE - .02, sum(HOME_GATE) / 2, 0), 90, 'gate-home', (1.1, 2.1))
    way('john-lucia-home', (8.2, sum(LANE) / 2, .012), 270, None, (round(LANE[1] - LANE[0], 2), 2.6))
    way('shopping-mall', (0, END - .4, DROP), 180, None, (2 * FENCE, 2.6))
    way('university', (0, -END + .4, DROP), 0, None, (2 * FENCE, 2.6))


# -- light ------------------------------------------------------------------------------------------------------------------------------

def soft(*a):
    """An area light that does not show in the wet road."""
    o = area(*a)
    o.visible_glossy = False
    return o


def lights():
    warm = '#ffbd88'
    for i, c in enumerate(HEADS):
        if c.y > 100:
            continue
        if c.x > 20:
            point(c - Vector((0, 0, .5)), 30, warm, .08, 'lane-lamp')
            continue
        p = c - Vector((0, 0, .2))
        point(p, 170, warm, .13, 'street-lamp')
        if 0 < c.y < 40:                                   # over the fence, into the trees and on the wall behind
            to, cone, watts = TREE_LIT[c.y > 20]            # stops at the leaves: the houses behind stay dark
            spot(p, to, watts, '#ffbe78', cone, 1, .13, 'street-lamp-tree')
        spot(p, p + Vector((-1.0 if c.x > 0 else 1.0, 0, -5)), 6500, '#ffa866', 38, 1, .1, 'street-lamp-pool')
    for at, to, watts, size in LIT:
        if to is None:
            point(at, watts * 1.35, '#ffa75c', .06, 'porch')
        else:
            soft(at, to, (size, 1.0), watts, '#ffb878', 'window')
    for x in (-4.0, 0, 4.0):
        point((x, -31.5, 1.3), 3, '#ff9a3a', .07, 'warning')
    soft((-34, 4, 17), (13, 10, 3), (40, 12), 1300, '#b5afba', 'west')
    soft((-15, -31, 13), (-10, -14, 6), (9, 9), 330, '#b9b2bd', 'behind')       # the same grey light from behind the painter, on the tiles in front of him
    # the last of the day: a grey violet sky, and a paler side over the street
    sky('#827d90', 2.5)
    for o in bpy.data.objects:
        if o.name in ('sky-dome', 'suburbs', 'city'):
            o.visible_diffuse = o.visible_shadow = False


def build():
    start()
    LIT.clear(), HEADS.clear(), GLOW.__init__(), R.seed(23)
    surfaces()
    street()
    fences()
    houses()
    lamps()
    plants()
    suburbs()
    city()
    dome()
    rain()
    furniture()
    ways()
    lights()


if __name__ == '__main__':
    import sys
    import time
    t = time.time()
    build()
    count = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH'}
    print(f'{ID}: built in {time.time() - t:.0f}s, {sum(count.values())} triangles, {len(bpy.data.materials)} surfaces', count)
    if len(sys.argv) > 1:
        shoot(VIEW, sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 24, float(sys.argv[3]) if len(sys.argv) > 3 else 1)
        print(f'shot at {time.time() - t:.0f}s')
