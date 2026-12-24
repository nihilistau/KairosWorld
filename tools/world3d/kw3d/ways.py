"""Ways out and the parts that move: hinged doors with something to see behind them."""

from __future__ import annotations

import math

import bpy    # first: mathutils only exists once bpy is loaded
import numpy as np
from mathutils import Matrix, Vector

from kw3d.core import box, ghost, mat, mesh_obj, movable, move, tag, way_out
from kw3d.living import door_frame, leaf_door


def placed(at, turn):
    """What core.move(at, turn) does to a point, for marks and hinges built at the origin."""
    m = Matrix.Translation(Vector(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    return lambda p: tuple(m @ Vector(p))


def nook(w, h, deep, wall, floor, near=0.16, side=0.06):
    """The first metre of the next room: floor, three walls and a ceiling behind an opening `w` by `h` in a wall at y=0
    that faces -Y. Lit by the room's soft fill; the miniature hides it."""
    a, z, y0, y1 = w / 2 + side, h + .06, near, near + deep
    q = lambda name, p, m, uv: mesh_obj(name, p, [(0, 1, 2, 3)], m, uv)
    flat = lambda u, v: [(0, 0), (u, 0), (u, v), (0, v)]
    out = [q("nook-floor", [(-a, 0, .001), (a, 0, .001), (a, y1, .001), (-a, y1, .001)], floor, flat(w * .5, y1 * .5)),
           q("nook-back", [(-a, y1, 0), (a, y1, 0), (a, y1, z), (-a, y1, z)], wall, flat(2 * a * .4, z * .4)),
           q("nook-left", [(-a, y0, 0), (-a, y1, 0), (-a, y1, z), (-a, y0, z)], wall, flat(deep * .4, z * .4)),
           q("nook-right", [(a, y1, 0), (a, y0, 0), (a, y0, z), (a, y1, z)], wall, flat(deep * .4, z * .4)),
           q("nook-top", [(-a, y1, z), (a, y1, z), (a, y0, z), (-a, y0, z)], wall, flat(2 * a * .4, deep * .4)),
           q("nook-front", [(a, y0, 0), (w / 2, y0, 0), (w / 2, y0, z), (a, y0, z)], wall, flat(side * .4, z * .4)),
           q("nook-front", [(-w / 2, y0, 0), (-a, y0, 0), (-a, y0, z), (-w / 2, y0, z)], wall, flat(side * .4, z * .4))]
    ghost(out)
    return tag(out, part="vista", texel=.35)


def doorway(to, at, turn, leaf, trim, wall, floor, w=0.84, h=2.06, hinge="left", deep=0.95, edge=None, name=None, swing=88, handle_z=1.02, steel_mat=None):
    """A closed door to another place, in an opening the wall already has (room_shell's holes): frame, leaf with handles
    on both sides, the first metre behind it, its movable part "door-<to>" and its way_out mark. Built for a wall at y=0
    that faces -Y, then turned by `turn` degrees and stood at `at`, the middle of the opening on the floor.
    `hinge` is the side it hangs on, seen from this room; it opens away from it."""
    k = -1 if hinge == "left" else 1
    part = name or f"door-{to}"
    there = placed(at, turn)
    out = door_frame(w, h, trim)
    door = leaf_door(w - .008, h - .004, leaf, edge, handle_z=handle_z, steel_mat=steel_mat)
    if k > 0:                                             # hung on the right: the same leaf turned round
        move(door, (0, 0, 0), 180)
    move(door, (k * (w / 2 - .004), .024, 0))
    beyond = nook(w, h, max(deep, w + .06), wall, floor)
    move(out + door + beyond, at, turn)
    movable(door, part, "hinge", there((k * (w / 2 - .004), .024, 0)), math.radians(swing) * -k)
    tag(out, texel=.7)
    way_out(to, there((0, 0, 0)), there((0, -1, 0)), part)
    return out + door + beyond


def cavity(name, x0, x1, y0, y1, z0, z1, color, material=None):
    """The inside of an oven, a fridge or a machine, open toward -Y: five faces that look inward and carry their own dim light,
    since the bake finds none behind a closed door."""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    out = []
    for k, (f, light) in enumerate((((3, 2, 6, 7), 1.0), ((0, 1, 2, 3), .85), ((4, 7, 6, 5), .60), ((0, 3, 7, 4), .72), ((1, 5, 6, 2), .78))):
        m = material or mat(f"{name}-{k}", (0, 0, 0), .8, emit=tuple(c * light for c in color), emit_strength=1.0)
        out.append(mesh_obj(name, [v[i] for i in f], [(0, 1, 2, 3)], m))
    for o in out:
        o.visible_diffuse = o.visible_shadow = False
    return tag(out, light="none")
