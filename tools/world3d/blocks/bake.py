"""Bake the light onto one street block and write it as a small .glb plus a light picture.

    python bake.py <block id> <out folder> [size] [samples]

The .glb holds one mesh: positions, normals, a place in the light picture, and a colour whose alpha says what the surface
is made of (KINDS below), so the map can draw roof tiles, bricks and lit windows without any pictures.
"""
import json
import math
import struct
import sys
import time
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import layout
import palette
from geo import Geo

KINDS = ['plain', 'tiles', 'slates', 'brick', 'paving', 'grass', 'leaf', 'road', 'water', 'timber', 'blocks', 'glass', 'window', 'glow',
         'library', 'cafe', 'food', 'shop', 'damp', 'store']
OF = {'roof-tile': 'tiles', 'roof-home': 'tiles', 'brick-dark': 'brick', 'roof-slate': 'slates', 'brick': 'brick', 'brick-red': 'brick', 'path': 'paving', 'paving': 'paving', 'cobble': 'paving',
      'grass': 'grass', 'road': 'road', 'lane': 'road', 'drive': 'paving', 'water': 'water', 'pond': 'water', 'carpark': 'damp', 'timber': 'timber', 'sand': 'blocks', 'clad': 'plain',
      'glass': 'glass', 'glass-roof': 'glass', 'win-dark': 'glass'}

ROOMS = {'win-glasswall': 'library', 'win-cafe': 'cafe', 'win-food': 'food', 'win-shop': 'shop', 'win-store': 'store'}     # glass with a drawn room behind it


def kind(name):
    if name in ROOMS:
        return ROOMS[name]
    if name in palette.GLOW:
        return 'window' if name.startswith(('win-', 'sky-')) else 'glow'
    if name.startswith(('leaf', 'jacaranda')):
        return 'leaf'
    return OF.get(name, 'plain')


def linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    if name in palette.GLOW:
        colour, strength = palette.GLOW[name]
        p.inputs['Base Color'].default_value = (0, 0, 0, 1)
        p.inputs['Emission Color'].default_value = linear(colour) + [1]
        # lamps are lit by real lights below: tiny bright faces only make noise
        p.inputs['Emission Strength'].default_value = 0 if name == 'lamp' else strength * 1.6
    else:
        p.inputs['Base Color'].default_value = linear(palette.M[name][0]) + [1]
        p.inputs['Roughness'].default_value = 1
    return m


def lamps(parts):
    """The middle of every lamp on the block."""
    v, f = parts.get('lamp', ([], []))
    done = []
    for q in f:
        c = [sum(v[i][a] for i in q) / len(q) for a in range(3)]
        if all(math.dist(c, d) > .8 for d in done):
            done.append(c)
    return done


def scene(parts):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    verts, faces, mats, names = [], [], [], list(parts)
    for i, n in enumerate(names):
        v, f = parts[n]
        k = len(verts)
        verts += v
        faces += [tuple(a + k for a in q) for q in f]
        mats += [i] * len(f)
    me = bpy.data.meshes.new('block')
    me.from_pydata(verts, [], faces)
    for n in names:
        me.materials.append(material(n))
    me.polygons.foreach_set('material_index', mats)
    ob = bpy.data.objects.new('block', me)
    sc.collection.objects.link(ob)
    # street lamps, all as high as in buildings.street_lamp, and the small ones by doors and in gardens
    for c in lamps(parts):
        L = bpy.data.lights.new('lamp', 'POINT')
        L.energy, L.color, L.shadow_soft_size = (4200 if 7 < c[2] < 7.5 else 150), (1, .68, .36), .25
        o = bpy.data.objects.new('lamp', L)
        o.location = (c[0], c[1], c[2] - .45)
        sc.collection.objects.link(o)
    w = bpy.data.worlds.new('sky')
    sc.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.42, .44, .62, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .27
    s = bpy.data.lights.new('moon', 'SUN')
    s.energy, s.angle, s.color = .5, .35, (.72, .78, 1)
    o = bpy.data.objects.new('moon', s)
    o.rotation_euler = (math.radians(46), math.radians(16), math.radians(28))
    sc.collection.objects.link(o)
    return sc, ob, names


def unwrap(ob):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    ob.data.uv_layers.new(name='light')
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0008, area_weight=0, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode='OBJECT')


def bake(sc, ob, size, samples):
    im = bpy.data.images.new('light', size, size, float_buffer=True, alpha=True)
    for m in ob.data.materials:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = im
        m.node_tree.nodes.active = t
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 3
    sc.cycles.sample_clamp_indirect = 3
    b = sc.render.bake
    b.use_pass_direct = b.use_pass_indirect = True
    b.use_pass_color = False
    b.margin = 4
    bpy.ops.object.bake(type='DIFFUSE')
    a = np.empty(size * size * 4, np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(size, size, 4)[..., :3]


def smooth(a):
    """Take the speckle out with Open Image Denoise, which has a mode made for light pictures."""
    import pyoidn
    return pyoidn.denoise(np.ascontiguousarray(a), filter_type='RTLightmap')


def write_glb(path, ob, names, lit):
    me = ob.data
    me.calc_loop_triangles()
    nl, nt = len(me.loops), len(me.loop_triangles)
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    lv = np.empty(nl, np.int32); me.loops.foreach_get('vertex_index', lv)
    uv = np.empty(nl * 2, np.float32); me.uv_layers['light'].data.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
    tri = np.empty(nt * 3, np.int32); me.loop_triangles.foreach_get('loops', tri)
    tp = np.empty(nt, np.int32); me.loop_triangles.foreach_get('polygon_index', tp)
    pn = np.empty(len(me.polygons) * 3, np.float32); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3)
    pm = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', pm)
    table = np.array([[*(np.array(linear((palette.GLOW.get(n) or palette.M[n])[0])) ** (1 / 2.2) * 255).round(), KINDS.index(kind(n))] for n in names], np.uint8)
    p, poly = co[lv[tri]], np.repeat(tp, 3)
    n, c, t = pn[poly], table[pm[poly]], uv[tri]
    p = np.stack([p[:, 0], p[:, 2], -p[:, 1]], 1)      # y up
    n = np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1)
    low, high = p.min(0), p.max(0)
    scale = float((high - low).max())
    q = np.zeros((len(p), 4), np.uint16); q[:, :3] = np.round((p - low) / scale * 65535)
    nn = np.zeros((len(p), 4), np.int8); nn[:, :3] = np.round(n * 127)
    tt = np.round(np.clip(np.stack([t[:, 0], 1 - t[:, 1]], 1), 0, 1) * 65535).astype(np.uint16)
    rows = np.concatenate([q.view(np.uint8).reshape(len(p), -1), nn.view(np.uint8), tt.view(np.uint8).reshape(len(p), -1), c], 1)
    keep, index = np.unique(rows, axis=0, return_inverse=True)
    blob = keep.tobytes()
    big = len(keep) > 65535
    ix = index.astype(np.uint32 if big else np.uint16).tobytes()
    ix += b'\0' * (-len(ix) % 4)
    N, S = len(keep), keep.shape[1]
    qpos = keep[:, :6].copy().view(np.uint16)
    doc = {
        'asset': {'version': '2.0'}, 'extensionsUsed': ['KHR_mesh_quantization'], 'extensionsRequired': ['KHR_mesh_quantization'],
        'scene': 0, 'scenes': [{'nodes': [0]}],
        'nodes': [{'mesh': 0, 'name': 'block', 'translation': [float(x) for x in low], 'scale': [scale] * 3,
                   'extras': {'lamps': [[round(x, 2), round(z, 2), round(-y, 2)] for x, y, z in lit]}}],
        'materials': [{'name': 'block', 'doubleSided': True}],
        'meshes': [{'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'TEXCOORD_0': 2, 'COLOR_0': 3}, 'indices': 4, 'material': 0}]}],
        'buffers': [{'byteLength': len(blob) + len(ix)}],
        'bufferViews': [{'buffer': 0, 'byteOffset': 0, 'byteLength': len(blob), 'byteStride': S, 'target': 34962},
                        {'buffer': 0, 'byteOffset': len(blob), 'byteLength': len(ix), 'target': 34963}],
        'accessors': [
            {'bufferView': 0, 'byteOffset': 0, 'componentType': 5123, 'normalized': True, 'count': N, 'type': 'VEC3',
             'min': [int(x) for x in qpos.min(0)], 'max': [int(x) for x in qpos.max(0)]},
            {'bufferView': 0, 'byteOffset': 8, 'componentType': 5120, 'normalized': True, 'count': N, 'type': 'VEC3'},
            {'bufferView': 0, 'byteOffset': 12, 'componentType': 5123, 'normalized': True, 'count': N, 'type': 'VEC2'},
            {'bufferView': 0, 'byteOffset': 16, 'componentType': 5121, 'normalized': True, 'count': N, 'type': 'VEC4'},
            {'bufferView': 1, 'componentType': 5125 if big else 5123, 'count': len(index), 'type': 'SCALAR'}]}
    head = json.dumps(doc, separators=(',', ':')).encode()
    head += b' ' * (-len(head) % 4)
    body = struct.pack('<II', len(head), 0x4E4F534A) + head + struct.pack('<II', len(blob) + len(ix), 0x004E4942) + blob + ix
    path.write_bytes(struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body)
    return N, nt


def main(block_id, out, size=2048, samples=32):
    from PIL import Image
    t0 = time.time()
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    block = next(b for b in layout.PLAN['blocks'] if b['id'] == block_id)
    parts = layout.tile(block).parts
    sc, ob, names = scene(parts)
    unwrap(ob)
    t1 = time.time()
    light = smooth(bake(sc, ob, size, samples))
    # stored as the square root of the light over 4, so dark corners keep their steps
    im = np.sqrt(np.clip(light / 4, 0, 1))[::-1]
    Image.fromarray((im * 255 + .5).astype(np.uint8)).save(out / f'{block_id}.webp', quality=80, method=6)
    n, t = write_glb(out / f'{block_id}.glb', ob, names, lamps(parts))
    print(f'{block_id}: {t} triangles, {n} points, unwrap {t1 - t0:.0f}s, bake {time.time() - t1:.0f}s, light mean {light.mean():.3f} max {light.max():.2f},',
          f'{(out / f"{block_id}.glb").stat().st_size / 1e6:.1f} MB + {(out / f"{block_id}.webp").stat().st_size / 1e6:.2f} MB')


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], *(int(x) for x in a[2:4]))
