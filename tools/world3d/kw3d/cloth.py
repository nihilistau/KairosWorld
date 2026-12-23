"""Cloth made by simulation, cached: pillows, bedding, throws, towels, covers.

Every function builds at the origin or in world space as noted and returns a mesh object."""

from __future__ import annotations

import hashlib
import math
import os
from pathlib import Path

import bpy
import numpy as np

from kw3d.core import box, grid, link, mesh_obj, modify, to_mesh

CACHE = Path(os.environ.get("KW3D_CACHE", Path.home() / "w3d" / "cache")) / "cloth"


def _key(*a):
    return hashlib.sha1(repr(a).encode()).hexdigest()[:14]


def _coords(o):
    n = len(o.data.vertices)
    co = np.empty(n * 3, np.float32); o.data.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


def _run(o, frames, colliders=(), quality=6, mass=0.3, tension=15, bend=0.5, pressure=None, shrink=0.0,
         self_collide=True, damping=5, gravity=1.0, pin=None, dist=0.008, friction=8, wind=None, loose=None, loose_shrink=-0.08):
    """Simulate `o` for `frames` and freeze it there (mesh coordinates stay in object space)."""
    s = bpy.context.scene
    s.frame_start, s.frame_end = 1, frames
    s.frame_set(1)
    for c in colliders:
        m = c.modifiers.new("Collision", "COLLISION")
        c.collision.thickness_outer = dist
        c.collision.cloth_friction = friction
        c.collision.damping = 0.6
    m = o.modifiers.new("Cloth", "CLOTH")
    cs = m.settings
    cs.quality = quality; cs.mass = mass
    cs.tension_stiffness = cs.compression_stiffness = tension
    cs.shear_stiffness = tension / 3
    cs.bending_stiffness = bend
    cs.tension_damping = cs.compression_damping = damping
    cs.shear_damping = damping
    cs.air_damping = 1.5
    cs.effector_weights.gravity = gravity
    if pressure is not None:
        cs.use_pressure = True; cs.uniform_pressure_force = pressure
    cs.shrink_min = shrink
    if loose is not None:      # a weight per vertex: where the cloth is cut fuller than it needs to be, so it folds
        g = o.vertex_groups.new(name="loose")
        for i, w in enumerate(loose):
            g.add([i], float(w), "REPLACE")
        cs.vertex_group_shrink = "loose"
        cs.shrink_max = loose_shrink
    if pin is not None:
        g = o.vertex_groups.new(name="pin")
        for i, w in pin:
            g.add([int(i)], float(w), "REPLACE")
        cs.vertex_group_mass = "pin"
    col = m.collision_settings
    col.collision_quality = 3
    col.distance_min = dist
    col.use_self_collision = self_collide
    col.self_distance_min = dist * 0.7
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    for f in range(1, frames + 1):
        s.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    o.modifiers.remove(m)
    o.vertex_groups.clear()
    o.data.vertices.foreach_set("co", co); o.data.update()
    for c in colliders:
        for k in [k for k in c.modifiers if k.type == "COLLISION"]:
            c.modifiers.remove(k)
    s.frame_set(1)
    return o


def settle(o, key, frames=60, colliders=(), subdiv=1, thickness=0.0, **k):
    """Drop or inflate `o`, reuse the cached shape when nothing changed, then smooth it."""
    sig = [np.round(_coords(o), 4).tobytes(), np.round(np.array(o.matrix_world), 4).tobytes()]
    for c in colliders:
        bpy.context.view_layer.update()
        sig += [np.round(_coords(c), 4).tobytes(), np.round(np.array(c.matrix_world), 4).tobytes()]
    kk = sorted((a, b if a != "pin" else str(b)) for a, b in k.items())
    path = CACHE / f"{key}-{_key(sig, kk, frames)}.npy"
    if path.is_file():
        o.data.vertices.foreach_set("co", np.load(path).ravel()); o.data.update()
    else:
        _run(o, frames, colliders, **k)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, _coords(o))
    if thickness:
        modify(o, "SOLIDIFY", thickness=thickness, offset=1)
    if subdiv:
        modify(o, "SUBSURF", levels=subdiv, render_levels=subdiv)
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return to_mesh(o) if o.modifiers else o


def pillow(name, w=0.70, d=0.45, puff=1.0, material=None, seed=1, res=26, crease=0.16):
    """A stuffed pillow lying flat, middle at the origin, w along X, d along Y."""
    nx, ny = res, max(8, round(res * d / w))
    r = np.random.default_rng(seed)
    v, f, uv = [], [], []
    idx = {}
    for side in (1, -1):
        for j in range(ny + 1):
            for i in range(nx + 1):
                edge = i in (0, nx) or j in (0, ny)
                if edge and side < 0:
                    idx[(side, i, j)] = idx[(1, i, j)]; continue
                idx[(side, i, j)] = len(v)
                x, y = (i / nx - 0.5) * w, (j / ny - 0.5) * d
                v.append((x, y, 0 if edge else side * (0.012 + 0.006 * r.random())))
                uv.append((i / nx * w * 1.6, j / ny * d * 1.6))
        for j in range(ny):
            for i in range(nx):
                q = [idx[(side, i, j)], idx[(side, i + 1, j)], idx[(side, i + 1, j + 1)], idx[(side, i, j + 1)]]
                f.append(q if side > 0 else q[::-1])
    o = mesh_obj(name, v, f, material, uv, True)
    return settle(o, f"pillow{seed}", frames=34, pressure=6.5 * puff, shrink=-crease, gravity=0.0, tension=18, bend=0.15,
                  self_collide=False, mass=0.25, subdiv=1)


def drape(name, w, d, at, colliders, material=None, nx=70, ny=70, frames=70, rumple=0.0, seed=1, rot_z=0.0, uv=1.5,
          thickness=0.0, subdiv=1, **k):
    """A sheet of cloth w by d dropped from `at` (its middle) on to `colliders`. `rumple` pushes it
    into folds first (metres of random lift; 0.02 to 0.08)."""
    from kw3d.tex import fbm
    n = fbm(ny + 1, nx + 1, 3, 3, 4, seed)
    a = math.radians(rot_z)

    def fn(u, t):
        x, y = (u - 0.5) * w, (t - 0.5) * d
        z = (n[int(t * ny + 0.5), int(u * nx + 0.5)] - 0.5) * 2 * rumple
        return (at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a), at[2] + z)

    o = grid(name, nx, ny, fn, material, (w * uv, d * uv))
    return settle(o, name, frames=frames, colliders=colliders, thickness=thickness, subdiv=subdiv, **k)
