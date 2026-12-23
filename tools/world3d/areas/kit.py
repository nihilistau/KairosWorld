"""Shapes, surfaces and light for the full size areas outside the house, on top of Blender's Python module.

Metres, x east, y north, z up. Everything a place needs is made here in code: `Scene` starts a file, `mat` names a
surface, the shape functions return Blender objects, and `shoot` renders the painting's viewpoint for comparing.
Surfaces carry their pattern in metres (UV map "UVMap"), so a plank is as wide on a table as on a floor.
"""
import json
import math
import random
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

W, H = 1280, 720


# -- the file and its surfaces ---------------------------------------------------------------------------------------

def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MATS.clear()
    return bpy.context.scene


MATS = {}


def linear(c):
    if isinstance(c, str):
        c = [int(c.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c[:3])


def image(name, a, data=False):
    """A Blender picture from an array (rows from the top, 0 to 1, 1, 3 or 4 channels, as seen on screen)."""
    a = np.asarray(a, np.float32)
    if a.ndim == 2:
        a = np.repeat(a[..., None], 3, 2)
    if a.shape[2] == 3:
        a = np.concatenate([a, np.ones_like(a[..., :1])], 2)
    im = bpy.data.images.new(name, a.shape[1], a.shape[0], alpha=True)
    if data:
        im.colorspace_settings.name = 'Non-Color'
    im.pixels.foreach_set(np.clip(a[::-1], 0, 1).ravel())
    im.pack()
    return im


def bumps(h, depth):
    """A normal picture from a height picture. depth: how many pixels tall white is."""
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * depth / 2
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * depth / 2
    n = np.stack([-dx, dy, np.ones_like(h)], 2)
    return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def mat(name, colour='#888888', rough=.7, metal=0, tex=None, height=None, depth=2, size=1, glow=0, alpha=1, coat=0, sheen=0):
    """A named surface, made once. tex: picture array (its colours are used as they are) or a grey picture that shades
    `colour`; height: grey picture for bumps; size: metres one picture covers (a number or (w, h)); glow: light it gives."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes['Principled BSDF']
    c = linear(colour)
    p.inputs['Base Color'].default_value = (*c, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Sheen Weight'].default_value = sheen
    m['size'] = list(size) if isinstance(size, (tuple, list)) else [size, size]
    if tex is not None:
        tex = np.asarray(tex, np.float32)
        if tex.ndim == 2:                       # a grey picture shades the colour
            s = np.array([int(colour.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
            tex = np.clip(tex[..., None] * 2 * s, 0, 1)
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = image(name, tex)
        nt.links.new(t.outputs['Color'], p.inputs['Base Color'])
        if tex.shape[2] == 4:
            nt.links.new(t.outputs['Alpha'], p.inputs['Alpha'])
        if glow:
            nt.links.new(t.outputs['Color'], p.inputs['Emission Color'])
    if height is not None:
        t = nt.nodes.new('ShaderNodeTexImage')
        t.image = image(name + '-n', bumps(np.asarray(height, np.float32), depth), data=True)
        n = nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(t.outputs['Color'], n.inputs['Color'])
        nt.links.new(n.outputs['Normal'], p.inputs['Normal'])
    if glow:
        if tex is None:
            p.inputs['Emission Color'].default_value = (*c, 1)
        p.inputs['Emission Strength'].default_value = glow
    if alpha < 1:
        p.inputs['Alpha'].default_value = alpha
    MATS[name] = m
    return m


# -- drawing patterns ------------------------------------------------------------------------------------------------

def noise(w, h, cells, seed=0, octaves=4, stretch=(1, 1)):
    """Soft clouds from 0 to 1 that repeat at the edges."""
    r, out, amp, tot = np.random.default_rng(seed), np.zeros((h, w), np.float32), 1., 0.
    for o in range(octaves):
        nx, ny = max(1, round(cells * 2 ** o / stretch[0])), max(1, round(cells * 2 ** o / stretch[1]))
        g = r.random((ny, nx), np.float32)
        x, y = np.arange(w) * nx / w, np.arange(h) * ny / h
        i, j = x.astype(int), y.astype(int)
        fx, fy = x - i, y - j
        fx, fy = fx * fx * (3 - 2 * fx), (fy * fy * (3 - 2 * fy))[:, None]
        a = g[j % ny][:, i % nx] * (1 - fx) + g[j % ny][:, (i + 1) % nx] * fx
        b = g[(j + 1) % ny][:, i % nx] * (1 - fx) + g[(j + 1) % ny][:, (i + 1) % nx] * fx
        out += (a * (1 - fy) + b * fy) * amp
        tot += amp
        amp *= .5
    return out / tot


def mix(a, b, t):
    a, b = (np.asarray(linear_free(c) if isinstance(c, str) else c, np.float32) for c in (a, b))
    t = np.asarray(t, np.float32)
    return a * (1 - t[..., None]) + b * t[..., None]


def linear_free(h):
    return [int(h.lstrip('#')[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def wood(dark, light, w=1024, h=512, seed=0, rings=9):
    """Grain along the picture's width. Returns (picture, height)."""
    n = noise(w, h, 4, seed, 3, (4, .7))
    f = noise(w, h, 64, seed + 1, 3, (24, .5))
    y = np.linspace(0, 1, h, endpoint=False)[:, None]
    g = .5 + .5 * np.sin((y + n * .55) * math.tau * rings)
    t = np.clip(.52 * g ** 1.4 + .34 * f + .3 * n - .08, 0, 1)
    return mix(dark, light, t), .7 * f + .3 * g


def planks(dark, light, rows=8, w=1024, h=1024, seed=0, gap=.05):
    """Boards along the width, each cut from its own piece of wood."""
    r = np.random.default_rng(seed)
    pic, ht = np.zeros((h, w, 3), np.float32), np.zeros((h, w), np.float32)
    k = h // rows
    for i in range(rows):
        p, q = wood(dark, light, w, k, seed + i * 7, 2)
        cut = int(r.integers(w))
        tone = np.ones(w, np.float32) * r.uniform(.82, 1.12)
        tone[cut:cut + w // 2] = r.uniform(.82, 1.12)
        p = p * tone[None, :, None]
        e = np.minimum(np.arange(k), np.arange(k)[::-1]) / k
        line = np.clip(e / gap, 0, 1)[:, None] * np.ones((1, w))
        for c in (cut, (cut + w // 2) % w):
            line[:, max(0, c - 1):c + 2] = 0
        pic[i * k:(i + 1) * k] = p * (.35 + .65 * line[..., None])
        ht[i * k:(i + 1) * k] = q * .25 + line * .75
    return pic, ht


# -- shapes ----------------------------------------------------------------------------------------------------------

def put(name, verts, faces, m, uv=None, smooth=False, at=(0, 0, 0), turn=(0, 0, 0), auto=None):
    """A mesh object. uv: function (point, normal) -> metres; by default the pattern is laid on from the side a face
    looks to. turn: degrees about x, y, z. auto: smooth only across edges flatter than this many degrees."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.validate()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if m is not None:
        me.materials.append(m)
    lay(ob, uv)
    ob.location = at
    ob.rotation_euler = Euler([math.radians(a) for a in turn])
    if smooth or auto:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if auto:
            me.set_sharp_from_angle(angle=math.radians(auto))
    return ob


def lay(ob, uv=None, along=None):
    """Lay the pattern on in metres. along: 'x', 'y' or 'z' for which way a picture's width runs."""
    me = ob.data
    layer = me.uv_layers.get('UVMap') or me.uv_layers.new(name='UVMap')
    sizes = [(list(m['size']) if m and 'size' in m else [1, 1]) for m in me.materials] or [[1, 1]]
    for p in me.polygons:
        n = p.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        s = sizes[p.material_index]
        for li in p.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if uv:
                u, v = uv(co, n)
            else:
                u, v = ((co.y, co.z), (co.x, co.z), (co.x, co.y))[a]
                if along == 'z' and a < 2 or along == 'y' and a == 2 or along == 'x' and a == 0:
                    u, v = v, u
            layer.data[li].uv = (u / s[0], v / s[1])
    return ob


def bevel(ob, r, seg=2, sharp=40):
    m = ob.modifiers.new('b', 'BEVEL')
    m.width, m.segments, m.limit_method, m.angle_limit = r, seg, 'ANGLE', math.radians(30)
    m.harden_normals = False
    apply(ob)
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(sharp))
    return ob


def apply(ob):
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    return ob


BOX = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def box(name, m, a, b, r=0, seg=2, at=(0, 0, 0), turn=(0, 0, 0), along=None):
    """A box from corner a to corner b, with its edges rounded by r."""
    (x0, y0, z0), (x1, y1, z1) = ([min(p, q) for p, q in zip(a, b)], [max(p, q) for p, q in zip(a, b)])
    v = [(x, y, z) for z in (z0, z1) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    ob = put(name, v, BOX, m, at=at, turn=turn)
    if r:
        bevel(ob, r, seg)
    return lay(ob, along=along)


def cushion(name, m, size, puff=.5, pinch=.0, at=(0, 0, 0), turn=(0, 0, 0), n=18, seed=0, crease=.012, sharp=.12):
    """Stuffed cloth, w x d x h, middle at the origin. puff: how round the big faces are; pinch: how far the sides draw in
    between the corners, as on a scatter cushion."""
    w, d, h = size
    r = random.Random(seed)
    waves = [(r.uniform(2, 6), r.uniform(2, 6), r.uniform(0, 6.3)) for _ in range(5)]
    verts, faces, ix = [], [], {}

    def point(u, v, s):                       # u, v from -1 to 1 on the top (s = 1) or bottom
        e = max(abs(u), abs(v))
        t = max(0, 1 - e ** (2 / max(.05, sharp * 5)))
        fold = sum(math.sin(a * u + b * v + c) for a, b, c in waves) * crease * (1 - e * .3) * (1 if e < 1 else .2)
        x = u * w / 2 * (1 - pinch * (1 - v * v) * abs(u) ** 3)
        y = v * d / 2 * (1 - pinch * (1 - u * u) * abs(v) ** 3)
        edge = (1 - puff) * h / 2
        z = edge + (h / 2 - edge) * ((1 - u ** 4) * (1 - v ** 4)) ** .55 if puff < 1 else h / 2 * ((1 - u ** 4) * (1 - v ** 4)) ** .5
        return (x, y, s * (z + fold * (e < .98)))

    def at_(i, j, s):
        k = (i, j, s)
        if k not in ix:
            f = lambda q: math.sin((q / n * 2 - 1) * math.pi / 2) * .55 + (q / n * 2 - 1) * .45
            ix[k] = len(verts)
            verts.append(point(f(i), f(j), s))
        return ix[k]
    for i in range(n):
        for j in range(n):
            faces.append((at_(i, j, 1), at_(i + 1, j, 1), at_(i + 1, j + 1, 1), at_(i, j + 1, 1)))
            faces.append((at_(i, j, -1), at_(i, j + 1, -1), at_(i + 1, j + 1, -1), at_(i + 1, j, -1)))
    ring = [(i, 0) for i in range(n)] + [(n, j) for j in range(n)] + [(i, n) for i in range(n, 0, -1)] + [(0, j) for j in range(n, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        faces.append((at_(*a, -1), at_(*b, -1), at_(*b, 1), at_(*a, 1)))
    ob = put(name, verts, faces, m, at=at, turn=turn, smooth=True)
    s = ob.modifiers.new('w', 'WELD')
    s.merge_threshold = .0015
    apply(ob)
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    return ob


def spline(points, step=.03, closed=False):
    """Points every `step` metres along a smooth line through `points`."""
    P = [Vector(p) for p in points]
    n, out = len(P), []
    for i in range(n if closed else n - 1):
        g = (lambda k: P[k % n]) if closed else (lambda k: P[max(0, min(n - 1, k))])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        m = max(1, round((c - b).length / step))
        for k in range(m):
            t = k / m
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out if closed else out + [P[-1]]


def tube(name, m, points, r, sides=8, smooth=True, closed=False, caps=True):
    """A round bar along points; r is one radius or one per point."""
    P = [Vector(p) for p in points]
    n = len(P)
    R = r if isinstance(r, (list, tuple)) else [r] * n
    verts, faces = [], []
    up = None
    for i, p in enumerate(P):
        t = (P[(i + 1) % n] - P[i - 1]) if closed else (P[min(n - 1, i + 1)] - P[max(0, i - 1)])
        t = t.normalized() if t.length > 1e-9 else Vector((0, 0, 1))
        if up is None:
            up = t.orthogonal().normalized()
        up = (up - t * up.dot(t)).normalized()
        side = t.cross(up)
        verts += [p + (up * math.cos(a) + side * math.sin(a)) * R[i] for a in (math.tau * k / sides for k in range(sides))]
    for i in range(n if closed else n - 1):
        a, b = i * sides, ((i + 1) % n) * sides
        faces += [(a + k, a + (k + 1) % sides, b + (k + 1) % sides, b + k) for k in range(sides)]
    if caps and not closed:
        faces += [tuple(range(sides))[::-1], tuple(range((n - 1) * sides, n * sides))]
    return put(name, verts, faces, m, smooth=smooth, auto=50)


def lathe(name, m, profile, sides=32, at=(0, 0, 0), turn=(0, 0, 0), auto=35):
    """Turn a profile of (radius, height) points round the z axis."""
    verts, faces = [], []
    for r, z in profile:
        verts += [(r * math.cos(a), r * math.sin(a), z) for a in (math.tau * k / sides for k in range(sides))]
    for i in range(len(profile) - 1):
        a, b = i * sides, (i + 1) * sides
        faces += [(a + k, a + (k + 1) % sides, b + (k + 1) % sides, b + k) for k in range(sides)]
    ob = put(name, verts, faces, m, at=at, turn=turn, auto=auto)
    w = ob.modifiers.new('w', 'WELD')
    w.merge_threshold = 1e-5
    apply(ob)
    ob.data.polygons.foreach_set('use_smooth', [True] * len(ob.data.polygons))
    ob.data.set_sharp_from_angle(angle=math.radians(auto))
    return ob


def slab(name, m, outline, thick, r=0, at=(0, 0, 0), turn=(0, 0, 0), side=None, hole=None):
    """A flat shape (outline of x, y) as thick as `thick`, its back on z = 0."""
    n = len(outline)
    v = [(x, y, 0) for x, y in outline] + [(x, y, thick) for x, y in outline]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    ob = put(name, v, f, m, at=at, turn=turn)
    if side:
        ob.data.materials.append(side)
        for p in list(ob.data.polygons)[2:]:
            p.material_index = 1
    if r:
        bevel(ob, r, 2)
    return ob


def ball(name, m, r, at=(0, 0, 0), scale=(1, 1, 1), seg=16):
    k = seg // 2
    ob = lathe(name, m, [(r * math.sin(math.pi * i / k), -r * math.cos(math.pi * i / k)) for i in range(k + 1)], seg, at, auto=180)
    ob.scale = scale
    return ob


def cloth(name, m, fn, nu, nv, thick=0, uv=None):
    """A sheet from fn(u, v) -> point, u and v from 0 to 1."""
    verts = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    k = nu + 1
    faces = [(j * k + i, j * k + i + 1, (j + 1) * k + i + 1, (j + 1) * k + i) for j in range(nv) for i in range(nu)]
    ob = put(name, verts, faces, m, smooth=True, uv=uv)
    if thick:
        s = ob.modifiers.new('s', 'SOLIDIFY')
        s.thickness, s.offset = thick, 0
        apply(ob)
    return ob


def words(name, m, text, size, at=(0, 0, 0), turn=(0, 0, 0), deep=.001, font=None, align='CENTER'):
    """Letters as a mesh, facing up (z) before turning."""
    c = bpy.data.curves.new(name, 'FONT')
    c.body, c.size, c.extrude, c.align_x, c.align_y = text, size, deep, align, 'CENTER'
    c.resolution_u = 3
    if font:
        c.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new(name, c)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.materials.clear()
    me.materials.append(m)
    ob.location, ob.rotation_euler = at, Euler([math.radians(a) for a in turn])
    return ob


def join(name, obs):
    """Make one object of several (their materials are kept)."""
    obs = [o for o in obs if o]
    bpy.context.view_layer.update()
    first = obs[0]
    with bpy.context.temp_override(active_object=first, selected_editable_objects=obs, selected_objects=obs):
        bpy.ops.object.join()
    first.name = name
    return first


def move(obs, at=(0, 0, 0), turn=(0, 0, 0), scale=1):
    """Move things that were made round the origin to their place, together."""
    M = Matrix.Translation(at) @ Euler([math.radians(a) for a in turn]).to_matrix().to_4x4() @ Matrix.Scale(scale, 4)
    bpy.context.view_layer.update()
    for o in obs if isinstance(obs, (list, tuple)) else [obs]:
        o.matrix_world = M @ o.matrix_world
    return obs


# -- marks for walking and using -----------------------------------------------------------------------------------------

def mark(ob, **kw):
    """Say what an object is for: use=..., part=..., motion=..., axis=..., amount=... (see PLAN.md)."""
    ob['kw'] = json.dumps(kw)
    return ob


def way(to, at, turn, part=None, size=(.9, 2.05)):
    """A way out: an empty on the floor of the doorway. turn: compass degrees it faces into the area (0 = north)."""
    e = bpy.data.objects.new('exit-' + to, None)
    bpy.context.scene.collection.objects.link(e)
    e.location, e.rotation_euler = at, (0, 0, -math.radians(turn))        # y north in Blender is -z in three.js
    return mark(e, exit=to, size=list(size), **({'part': part} if part else {}))


# -- light and camera ------------------------------------------------------------------------------------------------------

def point(at, power, colour='#ffb066', r=.03, name='lamp'):
    L = bpy.data.lights.new(name, 'POINT')
    L.energy, L.color, L.shadow_soft_size = power, linear(colour), r
    return _light(name, L, at)


def area(at, look, size, power, colour='#8fa0ff', name='area'):
    L = bpy.data.lights.new(name, 'AREA')
    L.shape, L.size, L.size_y, L.energy, L.color = 'RECTANGLE', size[0], size[1], power, linear(colour)
    o = _light(name, L, at)
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    return o


def spot(at, look, power, colour='#ffb066', angle=100, blend=.6, r=.04, name='spot'):
    L = bpy.data.lights.new(name, 'SPOT')
    L.energy, L.color, L.shadow_soft_size, L.spot_size, L.spot_blend = power, linear(colour), r, math.radians(angle), blend
    o = _light(name, L, at)
    o.rotation_euler = (Vector(look) - Vector(at)).to_track_quat('-Z', 'Y').to_euler()
    return o


def _light(name, L, at):
    o = bpy.data.objects.new(name, L)
    o.location = at
    bpy.context.scene.collection.objects.link(o)
    return o


def sky(colour, strength):
    w = bpy.data.worlds.new('sky')
    bpy.context.scene.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*linear(colour), 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = strength


class View:
    """The painter's eye. yaw: compass degrees (0 north, 90 east); pitch: up; f: focal length in pixels of 1280."""

    def __init__(self, at, yaw, pitch, f):
        self.at, self.yaw, self.pitch, self.f = Vector(at), math.radians(yaw), math.radians(pitch), f
        c, s, cp, sp = math.cos(self.yaw), math.sin(self.yaw), math.cos(self.pitch), math.sin(self.pitch)
        self.ahead, self.right = Vector((s * cp, c * cp, sp)), Vector((c, -s, 0))
        self.up = self.right.cross(self.ahead)

    def ray(self, px, py):
        return (self.ahead * self.f + self.right * (px - W / 2) - self.up * (py - H / 2)).normalized()

    def on(self, px, py, axis, value):
        """Where the painting's pixel lands on the plane axis = value ('x', 'y' or 'z')."""
        i, d = 'xyz'.index(axis), self.ray(px, py)
        return self.at + d * ((value - self.at[i]) / d[i])

    def away(self, px, py, dist):
        d = self.ray(px, py)
        return self.at + d * (dist / d.dot(self.ahead))

    def px(self, p):
        q = Vector(p) - self.at
        d = q.dot(self.ahead)
        return (W / 2 + self.f * q.dot(self.right) / d, H / 2 - self.f * q.dot(self.up) / d)

    def camera(self):
        c = bpy.data.cameras.new('painter')
        c.sensor_width, c.lens, c.clip_start = 36, 36 * self.f / W, .02
        o = bpy.data.objects.new('painter', c)
        o.location = self.at
        o.rotation_euler = self.ahead.to_track_quat('-Z', 'Y').to_euler()
        bpy.context.scene.collection.objects.link(o)
        return o


def shoot(view, out, samples=24, scale=1, exposure=0, look='AgX - Medium High Contrast'):
    """Render the view with Cycles, clean it, and save it. About 20 seconds at scale 1."""
    sc = bpy.context.scene
    sc.camera = view.camera()
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces = samples, True, 5
    sc.cycles.sample_clamp_indirect = 4
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, round(scale * 100)
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = look
    sc.view_settings.exposure = exposure
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 92
    sc.render.filepath = str(Path(out).resolve())
    bpy.ops.render.render(write_still=True)
