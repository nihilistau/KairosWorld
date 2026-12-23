"""Bake the light onto one place and write it as a .glb plus its light pictures.

    python bake.py <module name> <out folder> [light size] [samples]

Out come <place id>.glb and two pictures: <place id>-light.webp, all the light that falls on every surface, stored as
sqrt(light / (light + scale)) so that dark corners and the pool under a lamp both fit in 8 bits (the scale is in the scene's
extras), and <place id>-lamps.webp, the square root of the share of it that is left when every lamp with a switch is off. KEEP=<folder> keeps the raw light there, so that a
stopped bake goes on where it was, and MINUTES=<n> writes what there is once that much time is up.

The file's own space is three.js': x east, y up, z south. See README.md for the marks.
"""
import hashlib
import importlib
import json
import math
import os
import re
import struct
import sys
import time
from io import BytesIO
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

GLOW = .6                       # from this glow on a surface is all its own light and gets none of the room's
KEEPS = {'lamp', 'tv', 'candle'}  # uses whose glowing parts must be able to change
OUTSIDE = {'shannon-world', 'university', 'john-lucia-home'}
AIR = {'streaks', 'falling', 'halo', 'mist', 'haze', 'splash'}   # surfaces one walks through: rain, glows, mist
SEE = 16                        # how many places to look round from

T0 = time.time()


def say(*a):
    print(f'{time.time() - T0:5.0f}s', *a, flush=True)


def turned(p):
    """Blender's x, y, z to three.js'."""
    p = np.asarray(p)
    return np.stack([p[..., 0], p[..., 2], -p[..., 1]], -1)


# -- what a surface is ------------------------------------------------------------------------------------------------------

def picture(socket):
    """The picture that feeds a socket, straight or through one step (a normal map, one channel of a colour)."""
    while socket.is_linked:
        n = socket.links[0].from_node
        if n.type == 'TEX_IMAGE':
            return n.image
        socket = n.inputs.get('Color')
        if socket is None:
            print('  unknown node', n.type)
            return None
    return None


def surface(m):
    p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    get = lambda k: p.inputs[k].default_value
    s = dict(name=m.name, mat=m, colour=[float(c) for c in get('Base Color')][:3], alpha=float(get('Alpha')), rough=float(get('Roughness')), metal=float(get('Metallic')),
             coat=float(get('Coat Weight')), sheen=float(get('Sheen Weight')), glow=float(get('Emission Strength')), glow_colour=[float(c) for c in get('Emission Color')][:3],
             tex=picture(p.inputs['Base Color']), alpha_tex=picture(p.inputs['Alpha']), rough_tex=picture(p.inputs['Roughness']), normal=picture(p.inputs['Normal']),
             glow_tex=picture(p.inputs['Emission Color']), f0=((get('IOR') - 1) / (get('IOR') + 1)) ** 2 * 2 * get('Specular IOR Level'))
    if s['glow'] and not s['glow_tex'] and max(s['glow_colour']) == 0:
        s['glow'] = 0
    see = 1
    if s['alpha_tex']:
        a = pixels(s['alpha_tex'])[..., 3]
        see = float(a.mean())
        s['cut'] = bool(((a > .1) & (a < .9)).mean() < .12 and see > .2)
    s['see'] = see * s['alpha']
    s['through'] = s['see'] < .999 and not s.get('cut')
    # bake: light comes from the picture. glow: only its own. live: lit in the game like people are.
    s['lit'] = 'glow' if s['glow'] >= GLOW and not s['through'] else 'live' if s['through'] and (s['see'] < .3 or s['rough'] < .3 or s['alpha_tex']) else 'bake'
    return s


PIX = {}


def pixels(im):
    """A Blender picture as rows from the top, 0 to 1."""
    if im.name not in PIX:
        w, h = im.size
        a = np.empty(w * h * 4, np.float32)
        im.pixels.foreach_get(a)
        PIX[im.name] = a.reshape(h, w, 4)[::-1]
    return PIX[im.name]


# -- the model as arrays --------------------------------------------------------------------------------------------------------

class Piece:
    """One object: corners and faces in the world, one surface for each face."""


def gather(surfaces):
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out, index = [], {n: i for i, n in enumerate(surfaces)}
    for ob in bpy.data.objects:
        if ob.type != 'MESH' or ob.hide_render:
            continue
        me = ob.evaluated_get(dg).to_mesh()
        n, nl = len(me.polygons), len(me.loops)
        if not n:
            continue
        p = Piece()
        p.ob, p.name, p.M = ob, ob.name, np.array(ob.matrix_world)
        p.kw = json.loads(ob['kw']) if 'kw' in ob else None
        co = np.empty(len(me.vertices) * 3, np.float64); me.vertices.foreach_get('co', co)
        p.co = co.reshape(-1, 3) @ p.M[:3, :3].T + p.M[:3, 3]
        p.vi = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', p.vi)
        p.start = np.empty(n, np.int32); me.polygons.foreach_get('loop_start', p.start)
        p.count = np.empty(n, np.int32); me.polygons.foreach_get('loop_total', p.count)
        order = np.argsort(p.start, kind='stable')
        assert (order == np.arange(n)).all()
        mi = np.empty(n, np.int32); me.polygons.foreach_get('material_index', mi)
        slots = [index[s.material.name] for s in ob.material_slots] or [0]
        p.m = np.array(slots)[np.clip(mi, 0, len(slots) - 1)]
        no = np.empty(nl * 3, np.float32); me.corner_normals.foreach_get('vector', no)
        no = no.reshape(-1, 3) @ np.linalg.inv(p.M[:3, :3])
        p.no = no / np.maximum(np.linalg.norm(no, axis=1, keepdims=True), 1e-9)
        uv = np.zeros(nl * 2, np.float32)
        if 'UVMap' in me.uv_layers:
            me.uv_layers['UVMap'].data.foreach_get('uv', uv)
        p.uv = uv.reshape(-1, 2)
        p.poly = np.repeat(np.arange(n), p.count)
        if np.linalg.det(p.M[:3, :3]) < 0:
            turn_over(p, np.ones(n, bool), False)
        out.append(p)
        ob.evaluated_get(dg).to_mesh_clear()
    return out


def turn_over(p, which, normals=True):
    """Turn the marked faces round."""
    ix = np.arange(len(p.vi))
    for f in np.nonzero(which)[0]:
        a, k = p.start[f], p.count[f]
        ix[a:a + k] = ix[a:a + k][::-1]
    p.vi, p.no, p.uv = p.vi[ix], p.no[ix], p.uv[ix]
    if normals:
        p.no[which[p.poly]] *= -1


def measure(p):
    """Flat normal, area and middle of every face, and which faces share an edge."""
    n = len(p.start)
    P = p.co[p.vi]
    nx = np.arange(len(p.vi)) + 1
    last = p.start + p.count - 1
    nx[last] = p.start
    c = np.cross(P - P[p.start][p.poly], P[nx] - P[p.start][p.poly])
    N = np.stack([np.bincount(p.poly, c[:, i], n) for i in range(3)], 1)
    l = np.linalg.norm(N, axis=1)
    p.fn, p.area = N / np.maximum(l, 1e-12)[:, None], l / 2
    p.mid = np.stack([np.bincount(p.poly, P[:, i], n) for i in range(3)], 1) / p.count[:, None]
    a, b = p.vi, p.vi[nx]
    key = np.minimum(a, b).astype(np.int64) * len(p.co) + np.maximum(a, b)
    o = np.argsort(key, kind='stable')
    same = key[o][1:] == key[o][:-1]
    i, j = p.poly[o][:-1][same], p.poly[o][1:][same]
    p.links = np.stack([i, j], 1)
    _, uses = np.unique(key, return_counts=True)
    p.closed_edges = np.isin(key, np.unique(key)[uses >= 2])
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    p.graph = coo_matrix((np.ones(len(i), np.int8), (i, j)), (n, n)).tocsr()
    p.graph = (p.graph + p.graph.T).tocsr()
    p.parts, p.part = connected_components(p.graph, False)


# -- where one can stand, and what is seen from there -------------------------------------------------------------------------------

def tree(pieces, skip=lambda p: np.zeros(len(p.start), bool)):
    co, faces, k = [], [], 0
    for p in pieces:
        for f in np.nonzero(~skip(p))[0]:
            faces.append((p.vi[p.start[f]:p.start[f] + p.count[f]] + k).tolist())
        co.append(p.co)
        k += len(p.co)
    return BVHTree.FromPolygons(np.concatenate(co).tolist(), faces)


def inner_doors(pieces):
    """Moving parts that do not close a way out: one can walk past them, into a shop for example."""
    base = lambda n: re.sub('-[a-z]$', '', n)
    ways = {base(json.loads(o['kw']).get('part', '')) for o in bpy.data.objects if o.type == 'EMPTY' and 'kw' in o}
    return [p for p in pieces if p.kw and 'motion' in p.kw and base(p.kw['part']) not in ways]


def standing(bvh, eye, most=6000):
    """Spots half a metre apart that can be walked to from the painter's eye."""
    step, z, out, seen, todo = .5, 1.25, [], {(0, 0)}, [(0, 0)]
    while todo and len(out) < most:
        i, j = todo.pop(0)
        c = Vector((eye.x + i * step, eye.y + j * step, z))
        hit = bvh.ray_cast(c, Vector((0, 0, -1)), 3)
        if hit[0] is None or hit[0].z < -.3:
            continue
        near = bvh.find_nearest(c, .22)
        if hit[0].z < .1 and near[0] is None:
            out.append((c.x, c.y, 1.5))
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            q = (i + a, j + b)
            if q not in seen and bvh.ray_cast(c, Vector((a, b, 0)), step)[0] is None:
                seen.add(q)
                todo.append(q)
    return np.array(out) if out else np.array([[eye.x, eye.y, 1.5]])


def spread(points, n):
    """n of the points, as far apart as they go, the first one first."""
    got = [0]
    d = np.linalg.norm(points - points[0], axis=1)
    while len(got) < min(n, len(points)):
        k = int(d.argmax())
        got.append(k)
        d = np.minimum(d, np.linalg.norm(points - points[k], axis=1))
    return points[got]


def room_box(bvh, stand):
    """The room's walls and ceiling: where most looks along each axis end."""
    pts = spread(stand, 80)
    lo, hi = [], []
    for axis in range(3):
        for sign, out in ((-1, lo), (1, hi)):
            d = Vector([sign if i == axis else 0 for i in range(3)])
            hits = [h[0][axis] for h in (bvh.ray_cast(Vector((x, y, z)), d) for x, y, _ in pts for z in (1.1, 1.9)) if h[0] is not None]
            out.append(float(np.quantile(hits, .12 if sign < 0 else .88)) if hits else None)
    if None in lo[:2] + hi:
        return None
    return [lo[0], lo[1], 0.], hi


def face_room(pieces, bvh, eyes):
    """Turn sheets and shells so that their fronts look at the room, and note which faces nobody can see."""
    turned_ = 0
    E = [Vector(e) for e in eyes]
    for p in pieces:
        n = len(p.start)
        vote, p.seen = np.zeros(n), np.zeros(n, bool)
        for f in range(n):
            c, nn, r = Vector(p.mid[f]), Vector(p.fn[f]), math.sqrt(p.area[f])
            spots = [c]
            if r > .15:
                spots += [c.lerp(Vector(p.co[v]), .7) for v in p.vi[p.start[f]:p.start[f] + min(p.count[f], 8)]]
            for e in E:
                d = e - c
                s = 1 if d.dot(nn) > 0 else -1
                for q in spots:
                    o = q + nn * (s * .002)
                    if bvh.ray_cast(o, (e - o).normalized(), (e - o).length)[0] is None:
                        vote[f] += s
                        p.seen[f] = True
                        break
        closed = np.bincount(p.part, np.bincount(p.poly[~p.closed_edges], minlength=n), p.parts) == 0
        vol = np.bincount(p.part, p.area * (p.fn * (p.mid - p.co.mean(0))).sum(1), p.parts)
        votes = np.bincount(p.part, vote * p.area, p.parts)
        flip = np.where(closed, vol < 0, votes < 0)
        if flip.any():
            w = flip[p.part]
            turned_ += int(w.sum())
            turn_over(p, w)
            measure(p)
    return turned_


# -- a place for every face in the light picture ----------------------------------------------------------------------------------------

def patches(p, need, texel):
    """Cut a piece into nearly flat patches of joined faces. Returns the patch of each face (-1: none)."""
    out = np.full(len(p.start), -1, np.int32)
    ptr, ind, fn = p.graph.indptr, p.graph.indices, p.fn.tolist()
    # small and thin things may bend more in one patch
    lo = np.full((p.parts, 3), 1e9); hi = -lo
    np.minimum.at(lo, p.part, p.mid); np.maximum.at(hi, p.part, p.mid)
    small = np.linalg.norm(hi - lo, axis=1) < 10 * texel
    k = 0
    for seed in np.argsort(-p.area, kind='stable').tolist():
        if out[seed] >= 0 or not need[seed]:
            continue
        x, y, z = fn[seed]
        lim = .08 if small[p.part[seed]] else .62
        out[seed] = k
        todo = [seed]
        while todo:
            f = todo.pop()
            for g in ind[ptr[f]:ptr[f + 1]]:
                if out[g] < 0 and need[g]:
                    q = fn[g]
                    if q[0] * x + q[1] * y + q[2] * z > lim:
                        out[g] = k
                        todo.append(g)
        k += 1
    return out, k


def flat(points, normal):
    """Lay points down along a normal, turned so that they fill the smallest box, long side first."""
    a = np.cross(normal, (0, 0, 1.) if abs(normal[2]) < .9 else (0, 1., 0))
    a /= np.linalg.norm(a)
    q = np.stack([points @ a, points @ np.cross(normal, a)], 1)
    q -= q.mean(0)
    best = None
    d = np.roll(q, -1, 0) - q
    turns = np.linspace(0, math.pi / 2, 19)[:-1].tolist()
    if len(q) < 60:
        turns += np.unique(np.arctan2(d[:, 1], d[:, 0]).round(3)).tolist()
    c, s = np.cos(turns), np.sin(turns)
    u, v = np.outer(q[:, 0], c) + np.outer(q[:, 1], s), np.outer(q[:, 1], c) - np.outer(q[:, 0], s)
    w, h = np.ptp(u, 0), np.ptp(v, 0)
    k = int((w * h + 1e-4 * (w + h)).argmin())
    best = np.stack([u[:, k] - u[:, k].min(), v[:, k] - v[:, k].min()], 1)
    return best if w[k] >= h[k] else best[:, ::-1]


def pack(sizes, S, first):
    """Rows of boxes, tallest first. Returns corners, or None when they do not fit."""
    order = np.lexsort((-sizes[:, 0], -sizes[:, 1]))
    at = np.zeros((len(sizes), 2), np.int32)
    rows = []                                   # [y, height, x]
    y = first
    W, Ht = sizes[order, 0].tolist(), sizes[order, 1].tolist()
    live = 0
    for i, w, h in zip(order.tolist(), W, Ht):
        for r in rows[live:]:
            if r[2] + w <= S:
                at[i] = r[2], r[0]
                r[2] += w
                break
        else:
            if y + h > S or w > S:
                return None
            at[i] = 0, y
            rows.append([y, h, w])
            y += h
        while live < len(rows) and S - rows[live][2] < 4:
            live += 1
        if len(rows) - live > 60:
            live = len(rows) - 60
    return at


def atlas(pieces, surfaces, S, eyes, eye):
    """Give every face that needs light its corner of the picture (p.lt), more of it to what is near and seen."""
    lit = np.array([s['lit'] == 'bake' for s in surfaces.values()])
    total = sum(float(p.area[lit[p.m]].sum()) for p in pieces)
    texel = math.sqrt(total / (S * S * .6))
    boxes, dens, who, mids = [], [], [], []
    for p in pieces:
        need = lit[p.m]
        p.patch, k = patches(p, need, texel)
        p.lt = np.zeros((len(p.vi), 2), np.float64)
        fp = p.patch[p.poly]
        o = np.argsort(fp, kind='stable')
        cuts = np.searchsorted(fp[o], np.arange(k + 1))
        fo = np.argsort(p.patch, kind='stable')
        fc = np.searchsorted(p.patch[fo], np.arange(k + 1))
        P = p.co[p.vi]
        for i in range(k):
            c, f = o[cuts[i]:cuts[i + 1]], fo[fc[i]:fc[i + 1]]
            n = (p.fn[f] * (p.area[f] + 1e-9)[:, None]).sum(0)
            l = np.linalg.norm(n)
            q = flat(P[c], n / l if l > 1e-12 else np.array([0, 0, 1.]))
            p.lt[c] = q
            mid = P[c].mean(0)
            near = min(max(0., np.linalg.norm(eyes - mid, axis=1).min()), max(0, np.linalg.norm(eyes - P[c][:1], axis=1).min()))
            d = min(1, (3.5 / max(near, .1)) ** .8) * min(1, max(.5, (7 / max(1, np.linalg.norm(eye - mid))) ** .5))
            if not p.seen[f].any():
                d *= .3 if p.area[f].sum() < .5 else .12
            boxes.append(q.max(0) if len(q) else (0, 0)); dens.append(d); who.append((p, c)); mids.append(np.r_[mid, n / max(l, 1e-12) * .05])
    boxes, dens = np.array(boxes), np.array(dens)
    pad = 2
    lo, hi, best = 1 / texel * .2, 1 / texel * 3, None
    for turn in range(26):
        if turn > 11 and (lo < 2.9 / texel or turn == 12 and not (hi := 24 / texel)):
            break
        mid = math.sqrt(lo * hi)
        px = np.clip(np.ceil(boxes * (dens * mid)[:, None]), 1, S - 2 * pad - 2).astype(int)
        px[(px.max(1) > 1) & (px.min(1) < 2), 1] = 2
        gap = np.where(px.max(1, keepdims=True) > 5, pad, 1)
        at = pack(px + 2 * gap, S, 8)
        if at is None:
            hi = mid
        else:
            lo, best = mid, (px, at + gap)
    px, at = best
    for (p, c), b, w, a in zip(who, boxes, px, at):
        p.lt[c] = (p.lt[c] / np.maximum(b, 1e-9) * w + a) / S
    for p in pieces:
        p.lt[~lit[p.m][p.poly]] = 2 / S
    say(f'{len(px)} patches, {lo:.0f} dots a metre close by, {(px.prod(1)).sum() / S / S:.0%} of the picture used')
    return np.concatenate([at, px], 1), np.array(mids)


# -- baking --------------------------------------------------------------------------------------------------------------------------------

def bake_mesh(pieces, surfaces):
    """The whole place as one mesh, so that it is baked in one go."""
    k = 0
    vi, start, count, m = [], [], [], []
    nl = 0
    for p in pieces:
        vi.append(p.vi + k); start.append(p.start + nl); count.append(p.count); m.append(p.m)
        k += len(p.co); nl += len(p.vi)
    me = bpy.data.meshes.new('all')
    me.vertices.add(k); me.vertices.foreach_set('co', np.concatenate([p.co for p in pieces]).astype(np.float32).ravel())
    me.loops.add(nl); me.loops.foreach_set('vertex_index', np.concatenate(vi))
    f = np.concatenate(start)
    me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', f)
    for s in surfaces.values():
        me.materials.append(s['mat'])
    me.polygons.foreach_set('material_index', np.concatenate(m).astype(np.int32))
    me.polygons.foreach_set('use_smooth', np.ones(len(f), bool))
    for name, key in (('UVMap', 'uv'), ('light', 'lt')):
        me.uv_layers.new(name=name).data.foreach_set('uv', np.concatenate([getattr(p, key) for p in pieces]).astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.normals_split_custom_set(np.concatenate([p.no for p in pieces]).astype(np.float32))
    ob = bpy.data.objects.new('all', me)
    bpy.context.scene.collection.objects.link(ob)
    # each piece's triangles, cut the way Blender cuts them
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32); me.loop_triangles.foreach_get('loops', tri)
    tp = np.empty(len(me.loop_triangles), np.int32); me.loop_triangles.foreach_get('polygon_index', tp)
    tri, a, b, k, shape = tri.reshape(-1, 3), 0, 0, 0, np.empty(len(tp), np.int32)
    for p in pieces:
        w = (tp >= b) & (tp < b + len(p.start))
        p.tri, p.tm = tri[w] - a, p.m[tp[w] - b]
        shape[w] = p.part[tp[w] - b] + k
        k += p.parts
        a += len(p.vi); b += len(p.start)
    return ob, shape


def gathered(ob, surfaces, S, samples, keep, name, step=8):
    """Bake a few samples at a time and keep the sum, so that a long bake can be stopped and gone on with."""
    total, n = np.zeros((S, S, 3), np.float64), 0
    path = keep and keep.with_name(f'{keep.name}-{name}.npz')
    if path and path.exists():
        z = np.load(path)
        total, n = z['total'].astype(np.float64), int(z['n'])
    while n < samples:
        if n and time.time() - T0 > 60 * float(os.environ.get('MINUTES', 1e9)):
            say(f'{name}: out of time at {n} samples of {samples}')
            break
        total += bake(ob, surfaces, S, step, n) * step
        n += step
        say(f'{name}: {n} samples')
        if path:
            path.parent.mkdir(parents=True, exist_ok=True)
            np.savez(path.with_suffix('.tmp.npz'), total=total.astype(np.float32), n=n)
            path.with_suffix('.tmp.npz').replace(path)
    return (total / n).astype(np.float32)


def bake(ob, surfaces, S, samples, seed=0):
    im = bpy.data.images.new('light', S, S, float_buffer=True, alpha=True)
    im.generated_color = (0, 0, 0, 0)
    for s in surfaces.values():
        nt = s['mat'].node_tree
        t = nt.nodes.get('bake') or nt.nodes.new('ShaderNodeTexImage')
        t.name, t.image = 'bake', im
        nt.nodes.active = t
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples, sc.cycles.use_adaptive_sampling, sc.cycles.max_bounces, sc.cycles.seed = samples, False, 4, seed
    sc.cycles.sample_clamp_indirect, sc.cycles.blur_glossy, sc.cycles.caustics_reflective, sc.cycles.caustics_refractive = 4, 1, False, False
    b = sc.render.bake
    b.use_pass_direct = b.use_pass_indirect = True
    b.use_pass_color, b.margin, b.use_clear = False, 0, True
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    ob.data.uv_layers.active = ob.data.uv_layers['light']
    bpy.ops.object.bake(type='DIFFUSE', uv_layer='light')
    a = np.empty(S * S * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    a = a.reshape(S, S, 4)
    return a[..., :3].copy()


def plain(s):
    """Make a surface ready for baking: smooth, for bumps are drawn in the game, and white where the light is measured, so that
    dividing by its colour leaves no speckle. Light that bounces off it keeps its colour."""
    nt = s['mat'].node_tree
    b = next(q for q in nt.nodes if q.type == 'BSDF_PRINCIPLED')
    for l in list(b.inputs['Normal'].links):
        nt.links.remove(l)
    b.inputs['Coat Weight'].default_value = b.inputs['Sheen Weight'].default_value = 0
    path = nt.nodes.new('ShaderNodeLightPath').outputs['Is Camera Ray']
    c = b.inputs['Base Color']
    m = nt.nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    a, w = [i for i in m.inputs if i.type == 'RGBA'][:2]
    if c.is_linked:
        nt.links.new(c.links[0].from_socket, a)
    else:
        a.default_value = c.default_value
    w.default_value = (.8, .8, .8, 1)
    nt.links.new(path, m.inputs[0])
    nt.links.new(next(o for o in m.outputs if o.type == 'RGBA'), c)
    k = nt.nodes.new('ShaderNodeMath')
    k.operation = 'MULTIPLY_ADD'                       # metal, but not where the light is measured
    k.inputs[1].default_value, k.inputs[2].default_value = -s['metal'], s['metal']
    nt.links.new(path, k.inputs[0])
    nt.links.new(k.outputs[0], b.inputs['Metallic'])
    return b


def dots(ob, S, part):
    """For every dot of the picture: is there a surface under its middle, where is it in the room, which way does it
    look, and which joined-up shape is it (part: the shape of each triangle)."""
    me = ob.data
    get = lambda src, key, n, t=np.float32: (lambda v: (src.foreach_get(key, v), v)[1])(np.empty(n, t))
    tri = get(me.loop_triangles, 'loops', len(me.loop_triangles) * 3, np.int32)
    q = get(me.uv_layers['light'].data, 'uv', len(me.loops) * 2).reshape(-1, 2)[tri].reshape(-1, 3, 2).astype(np.float64) * S - .5
    P = get(me.vertices, 'co', len(me.vertices) * 3).reshape(-1, 3)[get(me.loops, 'vertex_index', len(me.loops), np.int32)[tri]].reshape(-1, 3, 3)
    N = get(me.corner_normals, 'vector', len(me.loops) * 3).reshape(-1, 3)[tri].reshape(-1, 3, 3)
    mask, at, look = np.zeros((S, S), bool), np.zeros((S, S, 3), np.float32), np.zeros((S, S, 3), np.float32)
    shape = np.zeros((S, S), np.int32)
    lo, hi = np.ceil(q.min(1) - 1e-4).astype(int), np.floor(q.max(1) + 1e-4).astype(int)
    e = np.roll(q, -1, 1) - q
    area = e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]
    for i in np.nonzero((np.abs(area) > 1e-9) & (hi >= lo).all(1))[0]:
        (x0, y0), (x1, y1) = lo[i], hi[i]
        X, Y = np.arange(x0, x1 + 1)[None, :], np.arange(y0, y1 + 1)[:, None]
        w = np.stack([(e[i, k, 0] * (Y - q[i, k, 1]) - e[i, k, 1] * (X - q[i, k, 0])) / area[i] for k in (1, 2, 0)], -1)
        t = (w >= -1e-4).all(-1)
        if t.any():
            box = np.s_[y0:y1 + 1, x0:x1 + 1]
            mask[box] |= t
            at[box][t], look[box][t], shape[box][t] = w[t] @ P[i], w[t] @ N[i], part[i]
    return mask, at, look, shape


def settle(a, mask, at, look, shape, patch_at, S, k=24):
    """Small and narrow patches have no neighbours in the picture that a cleaner could learn from, so each of their dots is
    averaged with the nearest dots in the room that look the same way, most of all with those of its own shape. Returns which dots were done."""
    from scipy.spatial import cKDTree
    small = np.zeros((S, S), bool)
    for x, y, w, h in patch_at[0].tolist():
        if min(w, h) < 28:
            small[y:y + h, x:x + w] = True
    done = small & mask
    P, N, c, own = at[done], look[done], a[done], shape[done]
    N = N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-6)
    d, ix = cKDTree(P + N * .012).query(P + N * .012, k=min(k, len(P)), workers=-1)
    reach = np.maximum(np.median(d[:, -1]), 1e-4) * 1.2
    w = np.exp(-(d / reach) ** 2 * 2) * np.maximum((N[ix] * N[:, None]).sum(2) - .3, 0) ** 2 * np.where(own[ix] == own[:, None], 1, .06)
    w[:, 0] = np.maximum(w[:, 0], 1e-3)
    w = (w / w.sum(1, keepdims=True)).astype(np.float32)[..., None]
    for _ in range(2):
        c = (c[ix] * w).sum(1)
    a[done] = c
    return done


def blanks(patch_at, mask):
    """Patches so small that no dot lies on them, each with the nearest patch in the room that has one."""
    from scipy.spatial import cKDTree
    box, mid = patch_at
    hit = np.array([mask[y:y + h, x:x + w].any() for x, y, w, h in box])
    if hit.all():
        return []
    _, k = cKDTree(mid[hit]).query(mid[~hit])
    return list(zip(box[~hit].tolist(), box[hit][k].tolist()))


def smooth(a, ob, part, patch_at, S):
    """Take the speckle out, with every patch's edge carried outwards so that patches do not run into each other."""
    import pyoidn
    from scipy.ndimage import distance_transform_edt
    mask, at, look, shape = dots(ob, S, part)
    a = np.maximum(a, 0)
    done = settle(a, mask, at, look, shape, patch_at, S)
    ix = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    clean = pyoidn.denoise(np.ascontiguousarray(a[ix[0], ix[1]]), filter_type='RTLightmap')
    clean[done] = a[done]
    a = np.maximum(clean, 0)[ix[0], ix[1]]
    lend = blanks(patch_at, mask)
    for (x, y, w, h), (X, Y, W, H) in lend:
        a[max(0, y - 1):y + h + 1, max(0, x - 1):x + w + 1] = a[Y:Y + H, X:X + W][mask[Y:Y + H, X:X + W]].mean(0)
    say(f'{mask.mean():.0%} of the dots used, {done.mean():.0%} in small patches, {len(lend)} patches too small for a dot')
    return a


# -- lamps --------------------------------------------------------------------------------------------------------------------------------------

def lamps(pieces, surfaces):
    """Which lights belong to which thing with a switch. Returns {part: [light objects]} and the others."""
    from scipy.spatial import cKDTree
    things = [p for p in pieces if p.kw and p.kw.get('use') in KEEPS]
    trees = [cKDTree(p.co) for p in things]
    own, rest = {p.kw['part']: [] for p in things}, []
    for o in bpy.data.objects:
        if o.type != 'LIGHT':
            continue
        named = [p.kw['part'] for p in things if p.kw['part'] in o.name.split('.')[0]]
        d = [t.query(np.array(o.matrix_world.translation))[0] for t in trees]
        if named:
            own[max(named, key=len)].append(o)
        elif o.data.type != 'AREA' and d and min(d) < .3:
            own[things[int(np.argmin(d))].kw['part']].append(o)
        else:
            rest.append(o)
    # a bulb that is its own object goes with the lamp it sits in
    glowing = {i for i, s in enumerate(surfaces.values()) if s['glow'] >= GLOW}
    for p in pieces:
        p.group = p.kw['part'] if p in things else None
        if p.kw is None and things and set(p.m.tolist()) <= glowing:
            d = [np.median(t.query(p.co)[0]) for t in trees]
            if min(d) < .12:
                p.group = things[int(np.argmin(d))].kw['part']
    return own, rest


def hexed(c):
    c = np.clip(np.asarray(c, float) / max(max(c), 1e-6), 0, 1)
    c = np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
    return '#%02x%02x%02x' % tuple(int(round(x * 255)) for x in c)


def lamp_marks(own, rest, most=12):
    """At most `most` lights for people and highlights, near ones made into one."""
    L = []
    for part, obs in list(own.items()) + [(None, rest)]:
        for o in obs:
            d = o.data
            if d.type not in ('POINT', 'SPOT') or o.name.startswith('fill'):
                continue
            c = np.array(d.color) * d.energy * (2 ** getattr(d, 'exposure', 0))
            aim = np.array(o.matrix_world.to_3x3() @ Vector((0, 0, -1))) if d.type == 'SPOT' else np.zeros(3)
            L.append(dict(part={part} if part else set(), at=np.array(o.matrix_world.translation), c=c, aim=aim * c.sum(), cone=math.degrees(d.spot_size) if d.type == 'SPOT' else 360, blend=getattr(d, 'spot_blend', 0)))
    weight = lambda l: l['c'].sum()
    # a light made of a spot and a weak glow at one place is one spot
    while True:
        best = None
        for i in range(len(L)):
            for j in range(i):
                d = np.linalg.norm(L[i]['at'] - L[j]['at'])
                same = L[i]['part'] == L[j]['part']
                cost = d * (1 if same else 2.5) * math.sqrt(min(weight(L[i]), weight(L[j])))
                if (L[i]['cone'] < 360) != (L[j]['cone'] < 360) and d > .2:
                    cost *= 2
                if (same and d < .2) or len(L) > most:
                    if best is None or cost < best[0]:
                        best = cost, i, j
        if best is None:
            break
        b, a = L.pop(best[1]), L.pop(best[2])
        wa, wb = weight(a), weight(b)
        big = a if wa >= wb else b
        L.append(dict(part=a['part'] | b['part'], at=(a['at'] * wa + b['at'] * wb) / (wa + wb), c=a['c'] + b['c'], aim=a['aim'] + b['aim'], cone=big['cone'], blend=big['blend']))
    out = []
    for l in sorted(L, key=lambda l: -weight(l)):
        q = dict(color=hexed(l['c']), power=round(float(l['c'].max()), 2))
        if l['cone'] < 175:
            a = turned(l['aim'] / max(np.linalg.norm(l['aim']), 1e-9))
            q |= dict(cone=round(l['cone'], 1), blend=round(l['blend'], 2), aim=[round(float(x), 3) for x in a])
        out.append((turned(l['at']), {'light': q, **({'part': sorted(l['part'])} if l['part'] else {})}))
    return out


def few(obs, most=3):
    """One lamp's lights as at most three points: [x, y, z, power]."""
    q = [[*turned(np.array(o.matrix_world.translation)), o.data.energy] for o in obs]
    while len(q) > most:
        _, i, j = min((math.dist(a[:3], b[:3]), i, j) for i, a in enumerate(q) for j, b in enumerate(q[:i]))
        a, b = q.pop(i), q.pop(j)
        w = a[3] + b[3]
        q.append([(x * a[3] + y * b[3]) / w for x, y in zip(a[:3], b[:3])] + [w])
    return [[round(float(x), 3) for x in p] for p in q]


# -- writing --------------------------------------------------------------------------------------------------------------------------------------

class File:
    def __init__(self):
        import meshoptimizer
        self.mo = meshoptimizer
        meshoptimizer.encode_vertex_version(0)
        meshoptimizer.encode_index_version(1)
        self.blob, self.views, self.acc, self.plain = bytearray(), [], [], 0
        self.nodes, self.meshes, self.materials, self.textures, self.images, self.seen = [], [], [], [], [], {}

    def put(self, data):
        self.blob += b'\0' * (-len(self.blob) % 4)
        at = len(self.blob)
        self.blob += data
        return at

    def view(self, raw, stride, count, mode, target):
        if mode == 'ATTRIBUTES':
            code = self.mo.encode_vertex_buffer(raw, count, stride)
        else:
            code = self.mo.encode_index_buffer(raw, count, int(raw.max()) + 1)
        at = self.put(code)
        self.plain += -self.plain % 4
        v = {'buffer': 1, 'byteOffset': self.plain, 'byteLength': stride * count, 'target': target,
             'extensions': {'EXT_meshopt_compression': {'buffer': 0, 'byteOffset': at, 'byteLength': len(code), 'byteStride': stride, 'count': count, 'mode': mode}}}
        if mode == 'ATTRIBUTES':
            v['byteStride'] = stride
        self.plain += stride * count
        self.views.append(v)
        return len(self.views) - 1

    def accessor(self, raw, kind, code, norm=False, mode='ATTRIBUTES', **more):
        stride = raw.shape[1] * raw.itemsize if raw.ndim == 2 else 4
        v = self.view(raw, stride, len(raw), mode, 34962 if mode == 'ATTRIBUTES' else 34963)
        self.acc.append({'bufferView': v, 'componentType': code, 'count': len(raw), 'type': kind, **({'normalized': True} if norm else {}), **more})
        return len(self.acc) - 1

    def mesh(self, prims):
        """prims: [(material, positions, normals, uv, light uv or None)], three rows for each triangle. Returns node fields."""
        P = np.concatenate([q[1] for q in prims])
        low, high = P.min(0), P.max(0)
        scale = max(float((high - low).max()), 1e-4)
        out = []
        for m, p, n, uv, lt in prims:
            a = np.zeros((len(p), 4), np.uint16); a[:, :3] = np.round((p - low) / scale * 65535)
            b = np.zeros((len(p), 4), np.int16); b[:, :3] = np.clip(np.round(n * 1023) * 32, -32736, 32736)
            c = np.round(uv.astype(np.float32) * 4096) / 4096
            cols = [a.view(np.uint8).reshape(len(p), -1), b.view(np.uint8).reshape(len(p), -1), c.astype(np.float32).view(np.uint8).reshape(len(p), -1)]
            if lt is not None:
                d = np.round(np.clip(lt, 0, 1) * 65535).astype(np.uint16)
                cols.append(d.view(np.uint8).reshape(len(p), -1))
            rows = np.ascontiguousarray(np.concatenate(cols, 1))
            _, first, ix = np.unique(rows.view(np.dtype((np.void, rows.shape[1]))).ravel(), return_index=True, return_inverse=True)
            ix = ix.astype(np.uint32).ravel()
            t = ix.reshape(-1, 3)
            ix = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])].ravel()
            if not len(ix):
                continue
            # good order for the card, and for squeezing
            buf = np.empty_like(ix)
            self.mo.optimize_vertex_cache(buf, ix, len(ix), len(first))
            order, seen = np.unique(buf, return_index=True)
            order = order[np.argsort(seen)]
            back = np.empty(len(first), np.uint32); back[order] = np.arange(len(order))
            ix, keep = back[buf].astype(np.uint32), first[order]
            at = {'POSITION': self.accessor(a[keep], 'VEC3', 5123, True, min=[int(x) for x in a[keep][:, :3].min(0)], max=[int(x) for x in a[keep][:, :3].max(0)]),
                  'NORMAL': self.accessor(b[keep], 'VEC3', 5122, True), 'TEXCOORD_0': self.accessor(c[keep].astype(np.float32), 'VEC2', 5126)}
            if lt is not None:
                at['TEXCOORD_1'] = self.accessor(d[keep], 'VEC2', 5123, True)
            out.append({'attributes': at, 'indices': self.accessor(ix, 'SCALAR', 5125, mode='TRIANGLES'), 'material': m})
        self.meshes.append({'primitives': out})
        return {'mesh': len(self.meshes) - 1, 'translation': [float(x) for x in low], 'scale': [scale] * 3}

    def texture(self, a, kind):
        """a: rows from the top, 0 to 1. Colour goes to WebP, data (normals, roughness) to JPEG that keeps every dot's tone."""
        a = np.ascontiguousarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
        key = hashlib.md5(a.tobytes() + kind.encode()).hexdigest()
        if key in self.seen:
            return self.seen[key]
        f = BytesIO()
        im = Image.fromarray(a)
        if kind == 'colour':
            im.save(f, 'WEBP', quality=86, alpha_quality=90, method=5)
        else:
            im.save(f, 'JPEG', quality=88 if kind == 'normal' else 80, subsampling=0, optimize=True)
        at = self.put(f.getvalue())
        self.views.append({'buffer': 0, 'byteOffset': at, 'byteLength': len(f.getvalue())})
        self.images.append({'bufferView': len(self.views) - 1, 'mimeType': 'image/webp' if kind == 'colour' else 'image/jpeg'})
        i = len(self.images) - 1
        self.textures.append({'sampler': 0, **({'extensions': {'EXT_texture_webp': {'source': i}}} if kind == 'colour' else {'source': i})})
        self.seen[key] = len(self.textures) - 1
        return self.seen[key]

    def material(self, s):
        pbr = {'metallicFactor': round(s['metal'], 3), 'roughnessFactor': round(s['rough'], 3)}
        out = {'name': s['name'], 'doubleSided': True, 'pbrMetallicRoughness': pbr, 'extras': {'lit': s['lit'], 'coat': round(s['coat'], 2), 'sheen': round(s['sheen'], 2), 'f0': round(s['f0'], 3), **({'air': 1} if s['name'] in AIR else {})}}
        ex = {}
        tex = pixels(s['tex']) if s['tex'] else None
        if s['lit'] == 'glow':
            pbr['baseColorFactor'] = [0, 0, 0, 1]
        elif tex is not None:
            a = tex if s['alpha_tex'] else tex[..., :3]
            pbr['baseColorTexture'] = {'index': self.texture(a, 'colour')}
            if s['alpha'] < 1 and not s['alpha_tex']:
                pbr['baseColorFactor'] = [1, 1, 1, round(s['alpha'], 3)]
        else:
            pbr['baseColorFactor'] = [round(c, 4) for c in s['colour']] + [round(s['alpha'], 3)]
            if s['alpha_tex']:                       # one plain colour cut out by a picture
                pbr['baseColorTexture'] = {'index': self.texture(np.dstack([np.ones_like(pixels(s['alpha_tex'])[..., :3]), pixels(s['alpha_tex'])[..., 3:]]), 'colour')}
        if s['rough_tex']:
            r = pixels(s['rough_tex'])[..., 1]
            pbr['metallicRoughnessTexture'] = {'index': self.texture(np.stack([np.zeros_like(r), r, np.ones_like(r)], 2), 'rough')}
            pbr['roughnessFactor'] = 1
        if s['normal']:
            out['normalTexture'] = {'index': self.texture(pixels(s['normal'])[..., :3], 'normal')}
        if s['glow']:
            k = s['glow']
            if s['glow_tex']:
                out['emissiveTexture'] = {'index': self.texture(pixels(s['glow_tex']) if s['alpha_tex'] else pixels(s['glow_tex'])[..., :3], 'colour')}
                out['emissiveFactor'] = [1, 1, 1]
            else:
                out['emissiveFactor'] = [round(c, 4) for c in s['glow_colour']]
            ex['KHR_materials_emissive_strength'] = {'emissiveStrength': round(k, 3)}
        if s['through']:
            out['alphaMode'] = 'BLEND'
        elif s.get('cut'):
            out['alphaMode'], out['alphaCutoff'] = 'MASK', .4
        if ex:
            out['extensions'] = ex
        self.materials.append(out)
        return len(self.materials) - 1

    def save(self, path, extras):
        used = ['KHR_mesh_quantization', 'EXT_meshopt_compression', 'EXT_texture_webp', 'KHR_materials_emissive_strength']
        roots = sorted(set(range(len(self.nodes))) - {c for n in self.nodes for c in n.get('children', [])})
        self.blob += b'\0' * (-len(self.blob) % 4)
        doc = {'asset': {'version': '2.0', 'generator': 'tools/world3d/areas/bake.py'}, 'extensionsUsed': used, 'extensionsRequired': used[:3],
               'scene': 0, 'scenes': [{'nodes': roots, 'extras': extras}], 'nodes': self.nodes, 'meshes': self.meshes, 'materials': self.materials, 'textures': self.textures,
               'images': self.images, 'samplers': [{'magFilter': 9729, 'minFilter': 9987, 'wrapS': 10497, 'wrapT': 10497}], 'accessors': self.acc, 'bufferViews': self.views,
               'buffers': [{'byteLength': len(self.blob)}, {'byteLength': self.plain, 'extensions': {'EXT_meshopt_compression': {'fallback': True}}}]}
        head = json.dumps(doc, separators=(',', ':')).encode()
        head += b' ' * (-len(head) % 4)
        body = struct.pack('<II', len(head), 0x4E4F534A) + head + struct.pack('<II', len(self.blob), 0x004E4942) + bytes(self.blob)
        path.write_bytes(struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body)


def pose(M):
    """A Blender matrix as a glTF node's place and turn (scale is left in the mesh)."""
    from mathutils import Matrix
    C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))
    m = C @ Matrix(M.tolist()) @ C.inverted()
    t, q, _ = m.decompose()
    return {'translation': [float(x) for x in t], 'rotation': [float(q.x), float(q.y), float(q.z), float(q.w)]}, np.array(Matrix.LocRotScale(t, q, None).inverted())


def write(path, pieces, surfaces, lights, extras):
    f = File()
    mats, S = {}, list(surfaces.values())

    def material(i, live=False):
        if (i, live) not in mats:
            mats[i, live] = f.material(S[i])
        return mats[i, live]
    still, own, draws, tris = {}, [], 0, 0
    for p in pieces:
        P, N = turned(p.co[p.vi]), turned(p.no)
        moves = p.kw is not None and 'motion' in p.kw
        glow = []
        for m in np.unique(p.tm):
            c = p.tri[p.tm == m].ravel()
            row = (P[c], N[c], np.stack([p.uv[c][:, 0], 1 - p.uv[c][:, 1]], 1), np.stack([p.lt[c][:, 0], 1 - p.lt[c][:, 1]], 1) if S[m]['lit'] == 'bake' else None)
            if moves or (p.group and S[m]['glow'] > .2):
                glow.append((int(m), row))
            else:
                still.setdefault(int(m), []).append(row)
        if p.kw or glow:
            own.append((p, glow))
    for p, rows in own:
        kw = dict(p.kw or {'part': p.group, 'glows': True})
        lo, hi = turned(p.co).min(0), turned(p.co).max(0)
        if p.kw:
            kw['box'] = [[round(float(x), 3) for x in lo], [round(float(x), 3) for x in hi]]
        for k in ('seats', 'chain'):
            if k in kw:
                kw[k] = [[round(float(x), 3) for x in turned(q)] for q in kw[k]] if k == 'seats' else [round(float(x), 3) for x in turned(kw[k])]
        if 'at' in kw:
            kw['at'] = [round(float(x), 3) for x in turned(kw['at'])]
        place, inv = pose(p.M)
        n = {'name': p.name, **place, 'extras': {'kw': kw}}
        if rows:
            prims = [(material(m), a @ inv[:3, :3].T + inv[:3, 3], b @ inv[:3, :3].T, uv, lt) for m, (a, b, uv, lt) in rows]
            f.nodes.append({'name': p.name + '-mesh', **f.mesh(prims)})
            n['children'] = [len(f.nodes) - 1]
            draws += len(prims); tris += sum(len(q[1]) // 3 for q in prims)
        f.nodes.append(n)
    for m, rows in still.items():
        cat = [None if rows[0][k] is None else np.concatenate([r[k] for r in rows]) for k in range(4)]
        f.nodes.append({'name': 'still-' + S[m]['name'], **f.mesh([(material(m), *cat)])})
        draws += 1; tris += len(cat[0]) // 3
    for ob in bpy.data.objects:
        if ob.type == 'EMPTY' and 'kw' in ob:
            f.nodes.append({'name': ob.name, **pose(np.array(ob.matrix_world))[0], 'extras': {'kw': json.loads(ob['kw'])}})
    for i, (at, kw) in enumerate(lights):
        f.nodes.append({'name': f'light-{i}', 'translation': [float(x) for x in at], 'extras': {'kw': kw}})
    f.save(path, extras)
    return draws, tris


# -- everything ------------------------------------------------------------------------------------------------------------------------------------

def store(path, a, **how):
    Image.fromarray(np.ascontiguousarray((np.sqrt(np.clip(a, 0, 1))[::-1] * 255 + .5).astype(np.uint8))).save(path, method=4, **how)


def main(name, out, S=2048, samples=64):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    mod = importlib.import_module(name)
    mod.build()
    ID, eye = mod.ID, mod.VIEW.at
    say(f'{ID} built')
    bpy.context.view_layer.update()
    for o in bpy.data.objects:                       # a slanting fill must not draw a line where it grazes a ceiling
        if o.type == 'LIGHT' and o.data.type == 'AREA' and o.name.startswith('fill') and abs((o.matrix_world.to_3x3() @ Vector((0, 0, 1))).z) < .97:
            o.data.spread = math.radians(110)
    surfaces = {m.name: surface(m) for m in bpy.data.materials if m.node_tree and any(n.type == 'BSDF_PRINCIPLED' for n in m.node_tree.nodes)}
    pieces = gather(surfaces)
    for p in pieces:
        measure(p)
    free = inner_doors(pieces)
    airy = np.array([n in AIR for n in surfaces])
    bvh = tree(pieces, lambda p: airy[p.m] | (p in free))
    start = eye
    if eye.z > 2.5:                                  # a painter in the air: start at a way out instead
        w = next(o for o in bpy.data.objects if o.type == 'EMPTY' and 'exit' in o.get('kw', ''))
        start = w.matrix_world @ Vector((0, 0, 0)) + w.matrix_world.to_3x3() @ Vector((0, 1, 0))
    stand = standing(bvh, start, 30000 if ID in OUTSIDE else 6000)
    eyes = spread(np.concatenate([[list(eye)], stand]), SEE)
    walls = None if ID in OUTSIDE else room_box(bvh, stand)
    say(f'{len(pieces)} objects, {len(stand)} spots to stand, walls {walls and [[round(x, 2) for x in w] for w in walls]}')
    clear = np.array([s['through'] for s in surfaces.values()])
    n = face_room(pieces, tree(pieces, lambda p: clear[p.m]), eyes)
    say(f'{n} faces turned round, {sum(int((~p.seen).sum()) for p in pieces)} never seen')
    patch_at = atlas(pieces, surfaces, S, stand, np.array(eye))
    own, rest = lamps(pieces, surfaces)
    marks = lamp_marks(own, rest)
    say(f'{len(marks)} lamps, switches: ' + ', '.join(f'{k} {len(v)}' for k, v in own.items()))
    for o in list(bpy.data.objects):
        if o.type == 'MESH':
            bpy.data.objects.remove(o)
    for p in pieces:
        p.ob = None
    ob, shape = bake_mesh(pieces, surfaces)
    # a lamp's little bulb only makes speckle, and a shadow: its light stands beside it
    swaps = {i for p in pieces if p.group for i in np.unique(p.m)}
    for i, s in enumerate(surfaces.values()):
        b = plain(s)
        if i in swaps and s['glow'] > 4:
            b.inputs['Emission Strength'].default_value = b.inputs['Alpha'].default_value = 0
    lt = np.concatenate([p.lt for p in pieces]).astype(np.float32)
    key = hashlib.md5(lt.tobytes() + np.concatenate([p.co for p in pieces]).astype(np.float32).tobytes() + f'2 {S} {[(o.name, round(o.data.energy, 3)) for o in bpy.data.objects if o.type == "LIGHT"]}'.encode()).hexdigest()[:12]
    keep = Path(os.environ['KEEP']) / f'{ID}-{key}' if 'KEEP' in os.environ else None
    switched = [o for v in own.values() for o in v]
    light = smooth(gathered(ob, surfaces, S, samples, keep, 'light'), ob, shape, patch_at, S)
    q, part = S // 2, None
    if switched:                                         # once more with every lamp that has a switch off
        for o in switched:
            o.hide_render = True
        for i, s in enumerate(surfaces.values()):
            if i in swaps:
                next(n for n in s['mat'].node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = 0
        box, mid = patch_at
        box = np.stack([box[:, 0] // 2, box[:, 1] // 2, np.maximum(1, (box[:, 2] + 1) // 2), np.maximum(1, (box[:, 3] + 1) // 2)], 1)
        part = smooth(gathered(ob, surfaces, q, samples, keep, 'off'), ob, shape, (box, mid), q)
        part = np.clip((part + .004) / (light.reshape(q, 2, q, 2, 3).mean((1, 3)) + .004), 0, 1)
    scale = float(np.clip(np.quantile(light.max(2), .98), .2, 4))
    store(out / f'{ID}-light.webp', np.minimum(light / (light + scale), .992), lossless=True, quality=60)
    V = mod.VIEW
    extras = {'id': ID, 'view': {'at': [round(float(x), 4) for x in turned(eye)], 'yaw': round(math.degrees(V.yaw), 3), 'pitch': round(math.degrees(V.pitch), 3), 'fov': round(math.degrees(2 * math.atan(360 / V.f)), 3)},
              'light': {'map': f'{ID}-light.webp', 'scale': round(scale, 4)}, 'outside': ID in OUTSIDE}
    if switched:
        store(out / f'{ID}-lamps.webp', part, quality=92)
        extras['light'] |= {'lamps': f'{ID}-lamps.webp'}
        # where each switch's light comes from, for sharing the lamps' part out between them
        extras['switches'] = [{'part': k, 'from': few(v)} for k, v in own.items() if v]
    s = turned(stand)
    extras['walk'] = [round(float(x), 2) for x in (s[:, 0].min() - 1.3, s[:, 2].min() - 1.3, s[:, 0].max() + 1.3, s[:, 2].max() + 1.3)]
    if hasattr(mod, 'CLEAR'):                             # where leaves may hang over a path without being in the way
        extras['clear'] = [[round(float(x), 2) for x in (a, -d, c, -b)] for a, b, c, d in mod.CLEAR]
    if walls:
        a, b = turned(walls[0]), turned(walls[1])
        extras['walls'] = {'min': [round(float(x), 3) for x in np.minimum(a, b)], 'max': [round(float(x), 3) for x in np.maximum(a, b)]}
    draws, tris = write(out / f'{ID}.glb', pieces, surfaces, marks, extras)
    ids = sorted(p.stem for p in out.glob('*.glb'))
    (out / 'index.json').write_text(json.dumps(ids) + '\n')
    mb = lambda q: (out / q).stat().st_size / 1e6
    say(f'{ID}: {tris} triangles, {draws} draws, light x{scale:.2f}, {mb(ID + ".glb"):.1f} MB + light {mb(ID + "-light.webp"):.1f} MB' + (f' + lamps {mb(ID + "-lamps.webp"):.1f} MB' if switched else ''))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], *(int(x) for x in a[2:4]))
