"""Scene, materials, meshes, lights and the hero camera.

Local space of a place (Blender, Z up, metres): the origin is the middle of the floor, the
painting's back wall is at +Y, its right-hand wall at +X, and the painter stood toward -Y. In the
app (three.js, Y up) the back wall is at -Z."""

from __future__ import annotations

import math
from pathlib import Path

import bpy    # first: bmesh and mathutils only exist once bpy is loaded
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector


# -- scene ------------------------------------------------------------------------------------------


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.view_settings.view_transform = "Standard"   # the app shows the same plain sRGB
    s.view_settings.look = "None"
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    w = bpy.data.worlds.new("World")
    s.world = w
    ambient((0.02, 0.02, 0.028), 1.0)
    _mats.clear()
    _spots.clear()
    _glows.clear()
    _moves.clear()
    return s


def ambient(color, strength=1.0):
    """The flat light that fills every shadow (sRGB colour)."""
    w = bpy.context.scene.world
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
    bg.inputs[0].default_value = (*lin(color), 1)
    bg.inputs[1].default_value = strength


def lin(c):
    """sRGB tuple (or '#rrggbb') to linear."""
    if isinstance(c, str):
        c = tuple(int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c[:3])


def srgb(c):
    if isinstance(c, str):
        return tuple(int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c[:3])


# -- materials ---------------------------------------------------------------------------------------

_mats: dict = {}


def mat(name, color=(0.5, 0.5, 0.5), rough=0.7, metal=0.0, image=None, normal=None, normal_strength=1.0,
        emit=None, emit_strength=0.0, alpha=1.0, double=False, scale=None, fx=None, alpha_image=False, **extras):
    """A material the glTF exporter understands. `color` is sRGB, or tints `image` when both are
    given (use white to leave the image alone). `scale` = (u, v) repeats. `emit` + `emit_strength`
    glows. `fx` names a shader the app attaches (see README: rainglass, water, flame, steam ...).
    `alpha_image` takes the shape from the image's alpha channel: True blends softly (one flat card per object, or they
    sort wrongly), "cut" cuts it out cleanly (any number of cards in one mesh; `cut`= how many
    columns the sheet has). Other keywords are
    settings for the effect (wet=, wetblur=, ripple=, deep=, pale=, glow=, amount=, tint=)."""
    key = (name,)
    if key in _mats:
        return _mats[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (*lin(color), 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.use_backface_culling = not double

    def img_node(path, data=False):
        n = nt.nodes.new("ShaderNodeTexImage")
        n.image = bpy.data.images.load(str(path), check_existing=True)
        if data:
            n.image.colorspace_settings.name = "Non-Color"
        uv = nt.nodes.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
        if scale:
            mp = nt.nodes.new("ShaderNodeMapping")
            mp.inputs["Scale"].default_value = (scale[0], scale[1], 1)
            nt.links.new(uv.outputs[0], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs[0])
        else:
            nt.links.new(uv.outputs[0], n.inputs[0])
        return n

    if image:
        n = img_node(image)
        if tuple(srgb(color)) not in ((1, 1, 1), (0.5, 0.5, 0.5)):
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
            mx.inputs["Factor"].default_value = 1
            mx.inputs["B"].default_value = (*lin(color), 1)
            nt.links.new(n.outputs[0], mx.inputs["A"]); nt.links.new(mx.outputs["Result"], b.inputs["Base Color"])
        else:
            nt.links.new(n.outputs[0], b.inputs["Base Color"])
        if alpha_image == "cut":
            cut = nt.nodes.new("ShaderNodeMath"); cut.operation = "GREATER_THAN"; cut.inputs[1].default_value = 0.5
            nt.links.new(n.outputs["Alpha"], cut.inputs[0]); nt.links.new(cut.outputs[0], b.inputs["Alpha"])
        elif alpha_image:
            nt.links.new(n.outputs["Alpha"], b.inputs["Alpha"])
        if emit == "image":
            nt.links.new(n.outputs[0], b.inputs["Emission Color"])
            b.inputs["Emission Strength"].default_value = emit_strength
    if normal:
        n = img_node(normal, True)
        nm = nt.nodes.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(n.outputs[0], nm.inputs["Color"]); nt.links.new(nm.outputs[0], b.inputs["Normal"])
    if emit and emit != "image":
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    if fx:
        m["fx"] = fx
    for k, v in extras.items():
        m[k] = v
    _mats[key] = m
    return m


# -- objects -----------------------------------------------------------------------------------------


def link(obj):
    bpy.context.scene.collection.objects.link(obj)
    return obj


def tag(obj, **k):
    """Mark an object for the bake and the app.
      light='map'     baked into the lightmap (default for everything opaque)
      light='vertex'  baked into vertex colours: leaves, books, small things with many faces
      light='none'    not baked: glass, water, flames, lamps' bulbs, backdrops (needs emission)
      part='shell'    hidden in the house overview (ceilings, whole outside walls and roofs)
      part='vista'    hidden in the house overview (what is seen beyond this place)
      clean=4         rounds of smoothing for the grain of vertex light, on one large smooth thing (cloth)
      given=0.8       an even light instead of the baked one, for what carries drawn light in its picture (light='vertex')
      texel=2         twice as fine a share of the lightmap (0.5 for plain walls nobody studies)
      fx='...'        a shader the app attaches; same names as mat(fx=)"""
    for o in (obj if isinstance(obj, (list, tuple)) else [obj]):
        for a, b in k.items():
            o[a] = b
    return obj


def ghost(objs, on=True):
    """Let the ambient light through: walls and ceilings do this, so a closed room is filled softly
    from all sides (with furniture still shading the floor), as the paintings are."""
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        o["ghost"] = int(bool(on))
        o.visible_diffuse = o.visible_shadow = not on
    return objs


def mesh_obj(name, verts, faces, material=None, uvs=None, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if uvs is not None:   # per-vertex uvs
        l = me.uv_layers.new(name="UVMap")
        uv = np.asarray(uvs, float)
        idx = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", idx)
        l.data.foreach_set("uv", uv[idx].ravel())
    o = link(bpy.data.objects.new(name, me))
    if material:
        me.materials.append(material)
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if uvs is None:
        box_uv(o)
    return o


def box_uv(o, scale=1.0):
    """UVs by box projection: one texture repeat per `1/scale` metres, whatever the shape."""
    me = o.data
    l = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    n = len(me.loops)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
    vi = np.empty(n, int); me.loops.foreach_get("vertex_index", vi)
    nr = np.empty(len(me.polygons) * 3); me.polygons.foreach_get("normal", nr); nr = np.abs(nr.reshape(-1, 3))
    tot = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", tot)
    ax = np.repeat(nr.argmax(1), tot)
    p = co[vi] * np.array(o.scale)
    uv = np.where((ax == 0)[:, None], p[:, [1, 2]], np.where((ax == 1)[:, None], p[:, [0, 2]], p[:, [0, 1]]))
    l.data.foreach_set("uv", (uv * scale).ravel())
    return o


def box(name, size, at=(0, 0, 0), material=None, bevel=0.0, seg=2, rot=(0, 0, 0), uv=1.0, base=False):
    """A box centred at `at` (or standing on it, with base=True). `bevel` in metres."""
    sx, sy, sz = (s / 2 for s in size)
    v = [(x, y, z) for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, v, f, material)
    if bevel:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.49), segments=seg, profile=0.5, affect="EDGES")
        bm.to_mesh(o.data); bm.free()
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        smooth_angle(o, 40)
    box_uv(o, uv)
    o.location = (at[0], at[1], at[2] + (sz if base else 0))
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    return o


def smooth_angle(o, deg=35):
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.data.set_sharp_from_angle(angle=math.radians(deg))
    return o


def lathe(name, profile, at=(0, 0, 0), material=None, seg=40, smooth=40, rot=(0, 0, 0), inside=False):
    """Spin a profile [(radius, z), ...] round Z: lamps, mugs, bottles, pots, candles. Faces look
    outward; `inside` turns them to face the axis (the lining of a shade or a bowl). For a vessel
    with thickness, run the profile up the outside, over the rim and down the inside."""
    v, f, uv = [], [], []
    n = len(profile)
    L = np.concatenate([[0], np.cumsum([math.dist(profile[i], profile[i + 1]) for i in range(n - 1)])])
    for i in range(seg + 1):
        a = i / seg * 2 * math.pi
        for j, (r, z) in enumerate(profile):
            v.append((r * math.cos(a), r * math.sin(a), z)); uv.append((i / seg, L[j]))
    for i in range(seg):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) * n + j
            f.append((a, b, b + 1, a + 1))
    o = mesh_obj(name, v, f, material, uv)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.normal_update()
    # The sign of the enclosed volume says which way the faces look, whatever way the profile ran.
    vol = sum(q.normal.dot(q.calc_center_median()) * q.calc_area() for q in bm.faces)
    if (vol < 0) != inside:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.normal_update(); bm.to_mesh(o.data); bm.free()
    smooth_angle(o, smooth)
    o.location = at
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    return o


def tube(name, points, radius=0.01, material=None, seg=10, smooth_path=True, cyclic=False, res=6):
    """A pipe, wire or stem along points."""
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = radius; cu.bevel_resolution = max(0, seg // 4); cu.resolution_u = res; cu.use_fill_caps = True
    sp = cu.splines.new("NURBS" if smooth_path else "POLY")
    sp.points.add(len(points) - 1)
    for p, q in zip(sp.points, points):
        p.co = (*q[:3], 1); p.radius = q[3] if len(q) > 3 else 1
    sp.use_cyclic_u = cyclic
    if smooth_path:
        sp.use_endpoint_u = True; sp.order_u = min(4, len(points))
    o = link(bpy.data.objects.new(name, cu))
    if material:
        cu.materials.append(material)
    return to_mesh(o)


def to_mesh(o):
    """Apply every modifier and turn curves into meshes."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    n = link(bpy.data.objects.new(o.name, me))
    n.matrix_world = o.matrix_world.copy()
    for k in o.keys():
        if k not in ("_RNA_UI",) and isinstance(o[k], (str, int, float)):
            n[k] = o[k]
    name = o.name
    bpy.data.objects.remove(o, do_unlink=True)
    n.name = name
    if not me.uv_layers:
        box_uv(n)
    else:
        me.uv_layers[0].name = "UVMap"
    return n


def grid(name, nx, ny, fn, material=None, uv=(1, 1), smooth=True):
    """A sheet: fn(u, v) -> (x, y, z), u and v in 0..1."""
    vs, uvs, fs = [], [], []
    for j in range(ny + 1):
        for i in range(nx + 1):
            u, v = i / nx, j / ny
            vs.append(fn(u, v)); uvs.append((u * uv[0], v * uv[1]))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            fs.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh_obj(name, vs, fs, material, uvs, smooth)


def join(objs, name):
    """Merge meshes into one object (materials kept)."""
    objs = [o for o in objs if o]
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active
    o.name = name
    return o


def move(objs, at=(0, 0, 0), rot_z=0.0, pivot=(0, 0, 0)):
    """Shift (and turn round Z, degrees) a group built at the origin."""
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(rot_z), 4, "Z") @ Matrix.Translation(-Vector(pivot))
    bpy.context.view_layer.update()
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        if o.parent is None:
            o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    return objs


def modify(o, kind, **k):
    m = o.modifiers.new(kind.lower(), kind)
    for a, b in k.items():
        setattr(m, a, b)
    return o


# -- light -------------------------------------------------------------------------------------------


def point(name, at, color, watts, radius=0.05):
    l = bpy.data.lights.new(name, "POINT"); l.energy = watts; l.color = lin(color); l.shadow_soft_size = radius
    o = link(bpy.data.objects.new(name, l)); o.location = at
    return o


def spot(name, at, to, color, watts, angle=70, blend=0.5, radius=0.04):
    l = bpy.data.lights.new(name, "SPOT"); l.energy = watts; l.color = lin(color); l.shadow_soft_size = radius
    l.spot_size = math.radians(angle); l.spot_blend = blend
    o = link(bpy.data.objects.new(name, l)); o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    return o


def area(name, at, to, color, watts, size=(1, 1)):
    """A soft panel: window light, ceiling bounce."""
    l = bpy.data.lights.new(name, "AREA"); l.energy = watts; l.color = lin(color)
    l.shape = "RECTANGLE"; l.size, l.size_y = size
    o = link(bpy.data.objects.new(name, l)); o.location = at
    o.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False
    return o


# -- where people can be ------------------------------------------------------------------------------

_moves: dict = {}
_AXIS = {"up": ("y", 1), "x": ("x", 1), "depth": ("z", -1)}


def movable(objs, name, motion, at, amount, axis="up", **more):
    """Keep these objects apart from the rest, so the app can move them: a door, a drawer, a tap.
      name    one word for the thing, unique in the place: "door-hall", "washer-left"
      motion  "hinge" (amount in radians), "slide" or "lift" (amount in metres)
      at      the hinge line, or where the track starts: the app moves the part about this point
      axis    "up", "x" (to the painting's right) or "depth" (toward its back wall)
    `amount` is how far it goes from where it is modelled to fully open; give `closed=` the same way when it is
    modelled part open. The light is baked where it stands, so model it the way the painting shows it."""
    a, sign = _AXIS[axis]
    _moves[name] = {"at": tuple(at), "kw": {"part": name, "motion": motion, "axis": a, "amount": round(amount * sign, 4), "open": 0,
                                            **{k: round(v * sign, 4) if k == "closed" else v for k, v in more.items()}}}
    for o in (objs if isinstance(objs, (list, tuple)) else [objs]):
        o["move"] = name
    return objs


def _mark(name, at, facing, kw):
    o = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(o)
    o.location = at
    if facing:      # its front (+Z in the app) looks at `facing`
        o.rotation_euler = (0, 0, math.atan2(facing[0] - at[0], -(facing[1] - at[1])))
    o["kw"] = kw
    return o


def way_out(to, at, facing, part=None):
    """A doorway to another place: `to` its id, `at` the middle of the threshold on the floor, `facing` a point
    inside this place, `part` the movable() that closes it."""
    return _mark(f"exit-{to}", at, facing, {"exit": to, **({"part": part} if part else {})})


def usable(what, at, facing=None, part=None, name=None):
    """Something a person can use: tap, lamp, stove, coffee, tv, candle, shower, washer, bbq, sit, lie, fridge ...
    `at` is the thing itself; `facing` where someone using it would stand."""
    return _mark(f"use-{name or what}", at, facing, {"use": what, **({"part": part} if part else {}), **({"name": name} if name else {})})


_glows: list = []


def glow(at, size=0.35, color="#ffc48a", power=0.35):
    """A soft halo in the air round a small lamp (a string-light bulb, a street light). `size` in metres
    across, `power` 0..1. Drawn by the app, not in the Cycles preview."""
    _glows.append({"at": [round(at[0], 3), round(at[2], 3), round(-at[1], 3)], "size": round(size, 3),
                   "color": [round(float(c), 3) for c in lin(color)[:3]], "power": power})


_spots: list = []


def someone(sid, at, facing, pose="stand", words=(), **k):
    """A spot a person can take. `at` is where they touch the world: the floor under their feet
    when standing, the seat under their hips when sitting, lounging or lying. `facing` is a point
    (x, y) they look toward. `words` match what the engine says they are doing ("coffee", "reading");
    list the most natural spots first. Poses: stand, talk, lean, cook, sit, lounge, lie, swim."""
    dx, dz = facing[0] - at[0], -(facing[1] - at[1])
    _spots.append({"id": sid, "pose": pose, "at": [round(at[0], 3), round(at[2], 3), round(-at[1], 3)],
                   "yaw": round(math.degrees(math.atan2(dx, dz)), 1), "for": list(words), **k})


# -- the painter's camera ----------------------------------------------------------------------------


def hero(at, look, fov=40.0, shift=(0.0, 0.0), roll=0.0):
    """Stand where the painter stood. `fov` is vertical, in degrees, for the 16:9 frame. `shift`
    slides the picture (fractions of the frame's width; +y looks up without tilting)."""
    s = bpy.context.scene
    c = bpy.data.cameras.new("hero")
    o = link(bpy.data.objects.new("hero", c))
    o.location = at
    q = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y")
    o.rotation_euler = (q.to_matrix() @ Matrix.Rotation(math.radians(roll), 3, "Z")).to_euler()
    c.sensor_fit = "VERTICAL"
    c.angle_y = math.radians(fov)
    c.shift_x, c.shift_y = shift[0] * 16 / 9, shift[1] * 16 / 9   # Blender measures by the fitted side
    c.clip_start = 0.02
    s.camera = o
    o["hero"] = [*at, *look, fov, shift[0], shift[1], roll]
    return o
