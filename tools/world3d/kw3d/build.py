"""Preview, bake and export one place.

    python -m kw3d preview master-bedroom          a quick Cycles picture from the painter's spot
    python -m kw3d bake master-bedroom [--draft]    light baked into the model, packed as a GLB
    python -m kw3d compare master-bedroom           side by side with the painting

Baking joins everything opaque into two meshes. `light='map'` gets one lightmap (irradiance,
square-root encoded); `light='vertex'` gets the same in its vertex colours. The app multiplies
that by each material's own colour, so textures stay sharp and lamps cost nothing at run time."""

from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

import bpy    # first: bmesh and mathutils only exist once bpy is loaded
import bmesh
import numpy as np
from mathutils import Matrix, Vector

from kw3d.core import ghost, to_mesh

OUT = Path(os.environ.get("KW3D_OUT", Path.home() / "w3d" / "out"))
LM_SCALE = 4.0      # irradiance that maps to full white, after the square root


def _cycles(samples, w=960, h=540, bounces=5):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.samples = samples
    c.use_denoising = True
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.03
    c.max_bounces = bounces
    c.diffuse_bounces = bounces
    c.glossy_bounces = 2
    c.transmission_bounces = 2
    c.transparent_max_bounces = 40         # through bushes and grass cut from pictures
    c.sample_clamp_indirect = 4.0
    c.caustics_reflective = c.caustics_refractive = False
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.threads_mode = "FIXED"
    s.render.threads = int(os.environ.get("KW3D_THREADS", "4"))
    s.render.image_settings.file_format = "PNG"


def preview(pid, samples=48, w=960, camera=None, name=None):
    _cycles(samples, w, w * 9 // 16)
    s = bpy.context.scene
    if camera:
        s.camera = camera
    path = OUT / pid / f"{name or 'preview'}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    s.render.filepath = str(path)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"preview {path} {time.time() - t:.0f}s")
    return path


# -- baking ------------------------------------------------------------------------------------------


def _opaque_meshes():
    """Everything the bake touches, by how its light is kept."""
    groups = {"map": [], "vertex": [], "none": []}
    bpy.context.view_layer.update()
    for o in list(bpy.context.scene.objects):
        if o.type in ("CURVE", "SURFACE", "META", "FONT") or (o.type == "MESH" and (o.modifiers or o.data.shape_keys)):
            o = to_mesh(o)
        if o.type != "MESH" or not len(o.data.polygons):
            continue
        groups[o.get("light", "map")].append(o)
    return groups


def _real(o):
    """World-space, single-user copy of the mesh, with one uv layer called UVMap."""
    if o.data.users > 1:
        o.data = o.data.copy()
    flip = o.matrix_world.determinant() < 0
    o.data.transform(o.matrix_world)
    if flip:
        o.data.flip_normals()
    o.matrix_world.identity()
    if o.parent:
        o.parent = None
        o.matrix_world.identity()
    me = o.data
    while len(me.uv_layers) > 1:
        me.uv_layers.remove(me.uv_layers[-1])
    if me.uv_layers:
        me.uv_layers[0].name = "UVMap"
    else:
        me.uv_layers.new(name="UVMap")
    if not me.materials:
        from kw3d.core import mat
        me.materials.append(mat("plain", (0.4, 0.4, 0.42)))


def _select(objs, active=None):
    bpy.context.view_layer.update()
    for o in list(bpy.context.view_layer.objects):
        o.select_set(False)
    for o in objs:
        o.hide_set(False); o.select_set(True)
    bpy.context.view_layer.objects.active = active or (objs[0] if objs else None)


def _join(objs, name):
    if not objs:
        return None
    for o in objs:
        _real(o)
    _select(objs)
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = o.data.name = name
    return o


def _overlaps(me, size=1024):
    """How many texels of the lightmap two triangles claim at once: each would show the other's light."""
    me.calc_loop_triangles()
    at = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("loops", at)
    uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["LM"].data.foreach_get("uv", uv)
    cover = np.zeros((size, size), np.int32)
    for a, b, c in uv.reshape(-1, 2)[at].reshape(-1, 3, 2) * size:
        x0, y0 = np.maximum(np.floor(np.minimum(np.minimum(a, b), c)), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(np.maximum(np.maximum(a, b), c)), size).astype(int)
        x, y = np.arange(x0, x1) + 0.5, np.arange(y0, y1)[:, None] + 0.5
        side = [(q[0] - p[0]) * (y - p[1]) - (q[1] - p[1]) * (x - p[0]) for p, q in ((a, b), (b, c), (c, a))]
        cover[y0:y1, x0:x1] += ((side[0] > .5) & (side[1] > .5) & (side[2] > .5)) | ((side[0] < -.5) & (side[1] < -.5) & (side[2] < -.5))
    return int((cover > 1).sum())


def _lightmap_uv(o, size, margin_px=3):
    me = o.data
    lm = me.uv_layers.new(name="LM")
    me.uv_layers.active = lm
    _select([o])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    if "texel" in me.attributes:      # tag(texel=3): that much finer light on this object
        bpy.ops.object.mode_set(mode="OBJECT")
        k = np.empty(len(me.polygons), np.float32); me.attributes["texel"].data.foreach_get("value", k)
        tot = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", tot)
        uv = np.empty(len(me.loops) * 2, np.float32); lm = me.uv_layers["LM"]; lm.data.foreach_get("uv", uv)
        lm.data.foreach_set("uv", (uv.reshape(-1, 2) * np.repeat(k, tot)[:, None]).ravel())
        me.attributes.remove(me.attributes["texel"])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    loose = np.empty(len(me.loops) * 2, np.float32); me.uv_layers["LM"].data.foreach_get("uv", loose)
    for turn in (True, False):        # turning islands packs tighter, but Blender now and then lays one over another
        me.uv_layers["LM"].data.foreach_set("uv", loose)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
        bpy.ops.uv.pack_islands(rotate=turn, margin_method="FRACTION", margin=margin_px / size, shape_method="AABB")
        bpy.ops.object.mode_set(mode="OBJECT")
        if not _overlaps(me):
            break


def _solid_rims(on, added=[]):
    """Cards cut from a picture have their corners in clear air, where nothing can be lit. While light is baked into
    corners, a hair's breadth along both sides of every card counts as solid, and the leaves are one flat colour."""
    if not on:
        for m, new, cut, b, paint in added:
            for n in new:
                m.node_tree.nodes.remove(n)
            m.node_tree.links.new(cut.outputs[0], b.inputs["Alpha"]); m.node_tree.links.new(paint, b.inputs["Base Color"])
        added.clear()
        return
    for m in bpy.data.materials:
        if not (m.use_nodes and m.get("cut")):
            continue
        nt = m.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"); cut = b.inputs["Alpha"].links[0].from_node
        colour = b.inputs["Base Color"].links[0]; paint = colour.from_socket
        nt.links.remove(colour); b.inputs["Base Color"].default_value = (0.05, 0.06, 0.03, 1)
        uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
        x = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(uv.outputs[0], x.inputs[0])
        new, last = [uv, x], x.outputs[0]
        for op, v in (("MULTIPLY", float(m["cut"])), ("FRACT", None), ("SUBTRACT", 0.5), ("ABSOLUTE", None), ("GREATER_THAN", 0.485), ("MAXIMUM", None)):
            n = nt.nodes.new("ShaderNodeMath"); n.operation = op; nt.links.new(last, n.inputs[0])
            if v is not None:
                n.inputs[1].default_value = v
            new.append(n); last = n.outputs[0]
        nt.links.new(cut.outputs[0], new[-1].inputs[1]); nt.links.new(last, b.inputs["Alpha"])
        added.append((m, new, cut, b, paint))


def _bake(objs, samples, target, image=None):
    s = bpy.context.scene
    _cycles(samples)
    s.cycles.use_adaptive_sampling = False
    _select(objs)
    nodes = []
    if image:
        for m in {sl.material for o in objs for sl in o.material_slots if sl.material}:
            n = m.node_tree.nodes.new("ShaderNodeTexImage"); n.image = image
            for x in m.node_tree.nodes:
                x.select = False
            n.select = True; m.node_tree.nodes.active = n
            nodes.append((m, n))
    b = s.render.bake
    b.use_pass_direct = b.use_pass_indirect = True
    b.use_pass_color = False
    b.margin = 3          # no wider than the gaps between islands, or one mesh paints over another's light
    b.margin_type = "EXTEND"
    b.use_clear = True
    b.target = target
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, target=target,
                        uv_layer="LM" if image else "", use_clear=True, margin=3)
    for m, n in nodes:
        m.node_tree.nodes.remove(n)


def _denoise(px):
    """Clean the baked light with the Open Image Denoise library that ships inside bpy."""
    import ctypes as C
    import importlib.metadata as im
    lib = C.CDLL(str(next(f.locate() for f in im.files("bpy") if f.name.startswith("libOpenImageDenoise.so"))))
    vp, sz = C.c_void_p, C.c_size_t
    lib.oidnNewDevice.restype = lib.oidnNewFilter.restype = vp
    lib.oidnNewDevice.argtypes = [C.c_int]
    lib.oidnNewFilter.argtypes = [vp, C.c_char_p]
    lib.oidnSetSharedFilterImage.argtypes = [vp, C.c_char_p, vp, C.c_int, sz, sz, sz, sz, sz]
    lib.oidnSetFilterBool.argtypes = [vp, C.c_char_p, C.c_bool]
    lib.oidnGetDeviceError.argtypes = [vp, C.POINTER(C.c_char_p)]; lib.oidnGetDeviceError.restype = C.c_int
    for f in ("oidnCommitDevice", "oidnCommitFilter", "oidnExecuteFilter", "oidnReleaseFilter", "oidnReleaseDevice"):
        getattr(lib, f).argtypes = [vp]
    h, w = px.shape[:2]
    src = np.ascontiguousarray(np.clip(px, 0, None), np.float32)
    out = np.zeros_like(src)
    dev = lib.oidnNewDevice(1)       # 1 = CPU
    lib.oidnCommitDevice(dev)
    flt = lib.oidnNewFilter(dev, b"RT")
    for n, a in ((b"color", src), (b"output", out)):
        lib.oidnSetSharedFilterImage(flt, n, a.ctypes.data_as(vp), 3, w, h, 0, 0, 0)
    lib.oidnSetFilterBool(flt, b"hdr", True)
    lib.oidnCommitFilter(flt); lib.oidnExecuteFilter(flt)
    msg = C.c_char_p()
    err = lib.oidnGetDeviceError(dev, C.byref(msg))
    text = (msg.value or b"").decode() if err else ""
    lib.oidnReleaseFilter(flt); lib.oidnReleaseDevice(dev)
    if err:
        raise RuntimeError(f"denoise: {text}")
    return np.clip(out, 0, None)


def _relax(me, light):
    """Even out the grain of vertex light on what was tagged clean=<rounds>: each point leans toward its
    neighbours, but only toward those that face the same way, so folds keep their edges."""
    n = len(me.vertices)
    rounds = np.empty(n, np.float32); me.attributes["clean"].data.foreach_get("value", rounds)
    me.attributes.remove(me.attributes["clean"])
    e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); a, b = e.reshape(-1, 2).T
    nr = np.empty(n * 3, np.float32); me.vertices.foreach_get("normal", nr); nr = nr.reshape(-1, 3)
    w = np.exp(-(1 - np.clip((nr[a] * nr[b]).sum(1), -1, 1)) * 14)
    total = 1 + np.bincount(a, w, n) + np.bincount(b, w, n)
    for k in range(int(rounds.max())):
        near = np.stack([light[:, c] + np.bincount(a, w * light[b, c], n) + np.bincount(b, w * light[a, c], n) for c in range(3)], 1) / total[:, None]
        light = np.where((rounds > k)[:, None], near, light)
    return light


def _encode(rgb):
    rgb = np.clip(rgb / LM_SCALE, 0, None)
    return np.sqrt(rgb / np.maximum(rgb.max(-1, keepdims=True), 1))       # too bright to store: keep its hue, or lamps go green


def bake(pid, size=2048, samples=96, out=None, info=None):
    """Bake the open scene and write out/<pid>/place.glb (uncompressed; pack.mjs squeezes it)."""
    t0 = time.time()
    from PIL import Image
    d = Path(out or OUT / pid); d.mkdir(parents=True, exist_ok=True)
    groups = _opaque_meshes()
    parts = {}
    # Pieces the app can hide (shell, vista) and pieces the fill light passes through (ghost) stay
    # separate meshes, but share one lightmap.
    for o in groups["map"]:
        k = float(o.get("texel", 1.0))
        if o.data.users > 1:
            o.data = o.data.copy()
        o.data.attributes.new("texel", "FLOAT", "FACE").data.foreach_set("value", [k] * len(o.data.polygons))
    for o in groups["vertex"]:
        if o.get("clean"):
            if o.data.users > 1:
                o.data = o.data.copy()
            o.data.attributes.new("clean", "FLOAT", "POINT").data.foreach_set("value", [float(o["clean"])] * len(o.data.vertices))
        if o.get("given"):
            if o.data.users > 1:
                o.data = o.data.copy()
            o.data.attributes.new("given", "FLOAT", "POINT").data.foreach_set("value", [float(o["given"])] * len(o.data.vertices))
    for o in groups["map"] + groups["vertex"]:
        parts.setdefault((o.get("light", "map"), o.get("part", "main"), int(o.get("ghost", 0)), o.get("move", "")), []).append(o)
    maps, vcs = [], []
    for (light, part, gh, moves), objs in sorted(parts.items()):
        j = _join(objs, f"{light}-{part}" + ("-ghost" if gh else "") + (f"-{moves}" if moves else ""))
        j["light"], j["part"], j["ghost"], j["move"] = light, part, gh, moves
        (maps if light == "map" else vcs).append(j)
    if maps:
        # One atlas: join, unwrap, split back, bake them all into the same picture.
        combos = [(j["part"], j["ghost"], j["move"], j.name) for j in maps]
        for i, j in enumerate(maps):
            j.data.attributes.new("part_id", "INT", "FACE").data.foreach_set("value", [i] * len(j.data.polygons))
        _select(maps)
        if len(maps) > 1:
            bpy.ops.object.join()
        one = bpy.context.view_layer.objects.active
        one.name = one.data.name = "atlas"
        _lightmap_uv(one, size)
        maps = []
        for i, (part, gh, moves, name) in enumerate(combos):
            c = one.copy(); c.data = one.data.copy(); bpy.context.scene.collection.objects.link(c)
            bm = bmesh.new(); bm.from_mesh(c.data)
            lay = bm.faces.layers.int["part_id"]
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] != i], context="FACES")
            bm.to_mesh(c.data); bm.free()
            c.data.attributes.remove(c.data.attributes["part_id"])
            c.name = c.data.name = name
            c["light"], c["part"], c["ghost"], c["move"] = "map", part, gh, moves
            maps.append(c)
        bpy.data.objects.remove(one, do_unlink=True)
        for c in maps + vcs:
            ghost(c, c["ghost"])
        img = bpy.data.images.new("lm", size, size, float_buffer=True, alpha=False)
        img.colorspace_settings.name = "Non-Color"
        _bake(maps, samples, "IMAGE_TEXTURES", img)
        px = np.empty(size * size * 4, np.float32); img.pixels.foreach_get(px)
        px = _denoise(px.reshape(size, size, 4)[..., :3])
        enc = _encode(px)[::-1]
        enc = enc + (np.random.default_rng(0).random(enc.shape) - 0.5) / 255
        Image.fromarray((np.clip(enc, 0, 1) * 255 + 0.5).astype(np.uint8)).save(d / "lightmap.png")
        lmi = bpy.data.images.load(str(d / "lightmap.png")); lmi.name = "lightmap"
        lmi.colorspace_settings.name = "Non-Color"
        for c in maps:
            _attach_lightmap(c, lmi)
    print(f"  lightmap {time.time() - t0:.0f}s")
    for j in vcs:
        ca = j.data.color_attributes.new("Light", "FLOAT_COLOR", "POINT")
        j.data.color_attributes.active_color = ca
        _solid_rims(True)
        _bake([j], max(24, samples // 2), "VERTEX_COLORS")
        _solid_rims(False)
        n = len(ca.data)
        px = np.empty(n * 4, np.float32); ca.data.foreach_get("color", px); px = px.reshape(-1, 4)
        if "clean" in j.data.attributes:
            px[:, :3] = _relax(j.data, px[:, :3])
        if "given" in j.data.attributes:         # its light is drawn in its own picture
            k = np.empty(n, np.float32); j.data.attributes["given"].data.foreach_get("value", k)
            j.data.attributes.remove(j.data.attributes["given"])
            px[k > 0, :3] = k[k > 0, None]
        px[:, :3] = _encode(px[:, :3]); px[:, 3] = 1
        ca.data.foreach_set("color", px.ravel())
    print(f"  vertex light {time.time() - t0:.0f}s")
    export(pid, d, info)
    print(f"baked {pid} in {time.time() - t0:.0f}s, {sum(len(o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')} faces")


def _attach_lightmap(o, img):
    """glTF has no lightmap slot. It travels as the occlusion texture on the second uv set, and
    the app moves it where it belongs."""
    grp = bpy.data.node_groups.get("glTF Material Output")
    if not grp:
        grp = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        grp.interface.new_socket("Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
        grp.nodes.new("NodeGroupInput")
    for sl in o.material_slots:
        m = sl.material
        if not m or m.get("_lm"):
            continue
        nt = m.node_tree
        n = nt.nodes.new("ShaderNodeTexImage"); n.image = img
        uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "LM"
        g = nt.nodes.new("ShaderNodeGroup"); g.node_tree = grp
        nt.links.new(uv.outputs[0], n.inputs[0])
        nt.links.new(n.outputs[0], g.inputs[0])
        m["_lm"] = 1


def _hang(meshes, moves):
    """Hang each movable part's meshes on an empty that stands at its hinge or track."""
    out = []
    for name, m in moves.items():
        mine = [o for o in meshes if o.get("move") == name]
        if not mine:
            print(f"  ! movable {name}: nothing left of it"); continue
        e = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(e)
        e.location = m["at"]; e["kw"] = m["kw"]
        for o in mine:
            o.data.transform(Matrix.Translation(-Vector(m["at"])))
            o.parent = e
        out.append(e)
    return out


def export(pid, d, info=None):
    s = bpy.context.scene
    keep = [o for o in s.objects if o.type == "MESH" and len(o.data.polygons)]
    for o in keep:
        if o.get("light") == "none":
            _real(o)
    hero = next((o for o in s.objects if o.type == "CAMERA" and o.get("hero")), None)
    meta = {"id": pid, "lmScale": LM_SCALE}
    if hero:
        h = list(hero["hero"])
        g = lambda v: [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]
        meta["hero"] = {"at": g(h[:3]), "look": g(h[3:6]), "fov": h[6], "shift": [h[7], h[8]], "roll": h[9]}
    lights = []
    for o in s.objects:
        if o.type == "LIGHT" and o.data.type in ("POINT", "SPOT") and not o.get("nolight"):
            p = o.matrix_world.translation
            lights.append({"name": o.name, "type": o.data.type.lower(), "at": [round(p.x, 3), round(p.z, 3), round(-p.y, 3)],
                           "color": [round(c, 4) for c in o.data.color], "watts": round(o.data.energy, 3)})
            if o.data.type == "SPOT":       # where it points (three.js axes), and its cone in radians
                aim = o.matrix_world.to_3x3() @ Vector((0, 0, -1))
                lights[-1] |= {"dir": [round(aim.x, 3), round(aim.z, 3), round(-aim.y, 3)], "cone": round(o.data.spot_size, 3), "soft": round(o.data.spot_blend, 3)}
        elif o.type == "LIGHT" and o.data.type == "AREA":
            p = o.matrix_world.translation
            lights.append({"name": o.name, "type": "area", "at": [round(p.x, 3), round(p.z, 3), round(-p.y, 3)],
                           "color": [round(c, 4) for c in o.data.color], "watts": round(o.data.energy, 3)})
    meta["lights"] = lights
    bg = s.world.node_tree.nodes.get("Background")
    meta["ambient"] = [round(c * bg.inputs[1].default_value, 5) for c in bg.inputs[0].default_value[:3]]
    from kw3d.core import _glows, _moves, _spots
    meta["spots"] = list(_spots)
    if _glows:
        meta["glows"] = list(_glows)
    meta.update(info or {})
    (d / "place.json").write_text(json.dumps(meta, indent=1))
    keep += [o for o in s.objects if o.type == "EMPTY" and o.get("kw")] + _hang(keep, _moves)
    _select(keep)
    bpy.ops.export_scene.gltf(filepath=str(d / "place.glb"), export_format="GLB", use_selection=True,
                              export_apply=False, export_extras=True, export_cameras=False, export_lights=False,
                              export_yup=True, export_animations=False, export_tangents=False,
                              export_vertex_color="ACTIVE", export_image_format="AUTO")
