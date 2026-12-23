"""Hallway: rain on the skylight, dark doors standing open, a runner drawing the eye to two small
pendants at the far end; the black lamp and three books on the console at the left.

The painting shows the half of the hall that runs from the middle of the house to the laundry end
(y from 0.3 up). The half behind the painter is finished more plainly."""

import math

import bpy
import numpy as np

from kw3d import tex
from kw3d.core import *
from kw3d.core import glow as halo
from kw3d.fixtures import map_uv
from kw3d.living import *
from kw3d.props import *
from mathutils import Matrix, Vector

W, D, H = 2.4, 25.15, 2.654
HERO = ((0.087, 0.300, 0.851), (0.079, 4.300, 0.851), 53.9, (-0.0111, 0.045))
EYE = Eye(HERO)
L, R, F, B = -W / 2, W / 2, -D / 2, D / 2
STEP = (5.38, 6.66, 0.904)          # the right wall ends, an opening, and it goes on further in at x
WELL = (-0.598, 0.905, 1.55, 5.41)  # the skylight


def materials():
    grain = veneer((0.158, 0.135, 0.126), 31, 1024, .62)
    return {"wall": mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.45, 0.427, 0.43), 1, 0.08)),
            "ceil": mat("ceiling", (1, 1, 1), 0.95, image=tex.plaster((0.465, 0.45, 0.475), 4, 0.06)),
            "door": mat("door-timber", (1, 1, 1), 0.55, image=grain),
            "edge": mat("door-edge", (0.50, 0.46, 0.455), 0.5),
            "trim": mat("door-trim", (1, 1, 1), 0.55, image=veneer((0.135, 0.122, 0.122), 33, 1024, .45)),
            "skirt": mat("skirting", (0.27, 0.25, 0.265), 0.6),
            "dark": mat("beyond", (0.33, 0.30, 0.32), 0.95)}


# -- walls ------------------------------------------------------------------------------------------------

LEFT = [(2.72, 3.70, 2.236), (4.53, 5.53, 2.236), (6.62, 7.55, 2.236), (9.60, 10.50, 2.236), (-1.60, -0.70, 2.15), (-6.80, -5.90, 2.15)]     # openings: from, to, height
RIGHT = [(2.99, 3.93, 2.245), (-4.10, -3.20, 2.15), (-9.60, -8.70, 2.15)]
FAR_RIGHT = (7.35, 8.36, 2.37)


def walls(m):
    s = m["skirt"]
    wall_run("wall-left", (L, F), (L, B), H, m["wall"], [(a - F, b - F, 0, h) for a, b, h in LEFT], skirting=s)
    y0, y1, x = STEP
    wall_run("wall-right", (R, y0), (R, F), H, m["wall"], [(y0 - b, y0 - a, 0, h) for a, b, h in RIGHT], skirting=s)
    wall_run("wall-right-far", (x, B), (x, y1), H, m["wall"], [(B - FAR_RIGHT[1], B - FAR_RIGHT[0], 0, FAR_RIGHT[2])], skirting=s)
    # the opening on the right: its far side faces us and carries a picture
    q = wall_run("alcove-far", (x, y1), (x + .85, y1), H, mat("alcove", (1, 1, 1), 0.95, image=tex.plaster((0.30, 0.285, 0.31), 2, 0.08)), skirting=s)
    q += wall_run("alcove-side", (x + .85, y1), (x + .85, y0), H, m["wall"], skirting=s)
    q += wall_run("alcove-near", (x + .85, y0), (R, y0), H, m["wall"])
    f = mesh_obj("alcove-floor", [(R, y0, .001), (x + .85, y0, .001), (x + .85, y1, .001), (R, y1, .001)], [(0, 1, 2, 3)], floor_mat())
    boards(f); q.append(f)
    c = mesh_obj("alcove-ceiling", [(R, y0, H), (x + .85, y0, H), (x + .85, y1, H), (R, y1, H)], [(3, 2, 1, 0)], m["ceil"])
    q.append(ghost(c))
    q += move(picture(.62, .80, ravine(9, 480, 640), mount=.12, frame=.026, depth=.03, seed=95, mount_color=(.40, .37, .375)), (1.585, y1 - .001, 1.557))
    tag(q, part="vista")
    # end wall with a dark doorway, and the little room behind it
    dx0, dx1, dh = -.500, .620, 2.120
    wall_run("wall-end", (L, B), (x, B), H, m["wall"], [(dx0 - L, dx1 - L, 0, dh)], skirting=s)
    move(door_frame(dx1 - dx0, dh, m["trim"], .045), ((dx0 + dx1) / 2, B, 0))
    q = wall_run("beyond", (dx0 - .2, B + .95), (dx1 + .2, B + .95), H, m["dark"], skirting=s)
    q += wall_run("beyond", (dx0 - .2, B + .02), (dx0 - .2, B + .95), H, m["dark"])
    q += wall_run("beyond", (dx1 + .2, B + .95), (dx1 + .2, B + .02), H, m["dark"])
    f = mesh_obj("beyond-floor", [(dx0 - .2, B, .001), (dx1 + .2, B, .001), (dx1 + .2, B + .95, .001), (dx0 - .2, B + .95, .001)], [(0, 1, 2, 3)], floor_mat())
    boards(f); q.append(f)
    t = mat("end-table", (0.09, 0.075, 0.07), 0.5)
    q += [box("end-table", (.46, .30, .030), (.43, B + .50, .600), t, .003, base=True)] + [box("end-table-leg", (.032, .032, .60), (.43 + a, B + .50 + b, 0), t, .002, base=True) for a in (-.21, .21) for b in (-.12, .12)]
    tag(q, part="vista")
    # the end behind the painter: the front door
    wall_run("wall-front", (R, F), (L, F), H, m["wall"], [(.70, 1.70, 0, 2.2)], skirting=s)
    move(door_frame(1.0, 2.2, m["trim"]), (0, F, 0), 180)
    move(leaf_door(.99, 2.19, m["door"], m["edge"]), (.495, F - .05, 0), 180)


def floor_mat():
    return mat("floor", (1, 1, 1), 0.40, image=long_boards((0.395, 0.268, 0.186), 6, 6, 1024, .55, .06, .12, .75), fx="wet", wet=0.45, wetblur=2.2, ripple=0.0)


def boards(o):
    map_uv(o, (1 / 1.05, 1 / 3.4))


def ceiling(m):
    """Ceiling with the skylight's shaft cut through it."""
    x0, x1, y0, y1 = WELL
    c = m["ceil"]
    parts = []
    for a, b, p, q in ((L, x0, F, B), (x1, R, F, B), (x0, x1, F, y0), (x0, x1, y1, B)):
        parts.append(mesh_obj("ceiling", [(a, p, H), (b, p, H), (b, q, H), (a, q, H)], [(3, 2, 1, 0)], c))
        box_uv(parts[-1], .4)
    ghost(parts)
    lilac = mat("well", (1, 1, 1), 0.9, image=tex.plaster((0.64, 0.61, 0.665), 8, 0.05))
    t = .30
    k = .012                                             # the shaft narrows a little
    A = [(x0, y0, H), (x1, y0, H), (x1, y1, H), (x0, y1, H)]
    T = [(x0 + k, y0 + k, H + t), (x1 - k, y0 + k, H + t), (x1 - k, y1 - k, H + t), (x0 + k, y1 - k, H + t)]
    w = mesh_obj("well", A + T, [(4, 5, 1, 0), (5, 6, 2, 1), (6, 7, 3, 2), (7, 4, 0, 3)], lilac)
    parts.append(w)
    frame = mat("window-frame", (0.075, 0.072, 0.085), 0.45, 0.3)
    fw = .045
    for sz, at in (((x1 - x0, fw, .05), ((x0 + x1) / 2, y1 - fw / 2 - k)), ((x1 - x0, fw, .05), ((x0 + x1) / 2, y0 + fw / 2 + k)),
                   ((fw, y1 - y0, .05), (x0 + fw / 2 + k, (y0 + y1) / 2)), ((fw, y1 - y0, .05), (x1 - fw / 2 - k, (y0 + y1) / 2))):
        parts.append(box("well-frame", sz, (*at, H + t - .02), frame, .003, base=True))
    g = mesh_obj("skylight", [(x0, y0, H + t), (x1, y0, H + t), (x1, y1, H + t), (x0, y1, H + t)], [(3, 2, 1, 0)], mat("rain-glass-sky", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=1.2, strings=1.0), [(0, 0), (1.5 * (x1 - x0), 0), (1.5 * (x1 - x0), 1.3 * (y1 - y0)), (0, 1.3 * (y1 - y0))])
    tag(g, light="none", fx="rainglass"); g.visible_shadow = g.visible_diffuse = False
    parts.append(g)
    lip = mat("well-lip", (0, 0, 0), 1, emit=(.215, .195, .245), emit_strength=1.0)
    parts.append(tag(tube("well-lip", [*A, A[0]], .003, lip, 6, smooth_path=False), light="none"))
    # the drawn line where wall meets ceiling
    gap = mat("shadow-gap", (.03, .028, .032), .9)
    for x, a, b in ((L, F, B), (R, F, STEP[0]), (STEP[2], STEP[1], B)):
        parts.append(tag(box("shadow-gap", (.007, b - a, .008), (x - math.copysign(.003, x), (a + b) / 2, H - .008), gap, base=True), light="vertex"))
    tag(parts, part="shell")
    sky = mesh_obj("sky", [(-4, -4, H + .8), (4, -4, H + .8), (4, 9, H + .8), (-4, 9, H + .8)], [(3, 2, 1, 0)],
                   mat("night-sky", (0, 0, 0), 1, emit="image", image=night_cloud((.18, .175, .225), 3), emit_strength=1.0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    tag(sky, light="none", part="vista", fx="backdrop"); sky.visible_diffuse = sky.visible_shadow = False
    spot("floor-pool", (.06, 3.72, 2.5), (.06, 3.72, 0), (1, .83, .70), 250, 56, 1.0, .06)
    # light that has bounced off the boards: both walls are brighter low down
    for side in (-1, 1):
        y, n = (3.0, 5.0) if side > 0 else (3.75, 1.4)    # on the left it stops short of the open door
        area("bounce", (side * .62, y, .05), (side * 1.2, y, .75), (1, .91, .85), (3.7 if side > 0 else 2.6) * n, (n, .25))
        area("bounce", (side * .45, 9.0, .05), (side * 1.0, 9.0, .8), (1, .80, .66), 6, (4.6, .25))
    area("sky-light", ((x0 + x1) / 2, (y0 + y1) / 2, H + t - .02), ((x0 + x1) / 2, (y0 + y1) / 2, 0), (.89, .86, .96), 10, (x1 - x0 - .12, y1 - y0 - .12))


@tex.cached
def night_cloud(color, seed=3, size=512):
    return np.clip(tex.tint(color, tex.fbm(size, size, 4, 4, 5, seed), .35), 0, 1)


# -- doors --------------------------------------------------------------------------------------------------


def threshold(x, a, b, side, m):
    """The bit of floor under a closed door."""
    box("threshold", (.16, b - a, .004), (x + side * .08, (a + b) / 2, -.003), m["dark"], base=True)


def dark_room(a, b, h, side, m):
    """What shows through an open door: a shallow unlit space."""
    d = 1.1 * side
    x = L if side < 0 else R
    p, q = a - .25, b + .25
    run = [((x, p), (x + d, p)), ((x + d, p), (x + d, q)), ((x + d, q), (x, q))]
    if side > 0:
        run = [(e, s) for s, e in run]
    o = []
    for s, e in run:
        o += wall_run("dark-room", s, e, H, m["dark"], skirting=m["skirt"])
    lo, hi = sorted((x, x + d))
    f = mesh_obj("dark-floor", [(lo, p, .001), (hi, p, .001), (hi, q, .001), (lo, q, .001)], [(0, 1, 2, 3)], floor_mat())
    boards(f)
    tag([*o, f], part="vista")


def doors(m):
    d, e = m["door"], m["edge"]
    for a, b, h in LEFT:
        move(door_frame(b - a, h, m["trim"], .078), (L, (a + b) / 2, 0), 90)
    # three stand open, as painted: hinge, then where the free edge reaches
    for (hx, hy), (fx, fy), h, hz in (((L + .006, 2.728), (-.768, 2.963), 2.225, .955), ((L + .02, 5.50), (-.540, 4.775), 2.225, .985), ((L + .02, 6.650), (-.352, 6.247), 2.225, .975)):
        w = math.hypot(fx - hx, fy - hy)
        move(leaf_door(w, h, d, e, handle_z=hz), (hx, hy, 0), math.degrees(math.atan2(fy - hy, fx - hx)))
    for a, b, h in LEFT[:3]:
        dark_room(a, b, h, -1, m)
    for a, b, h in LEFT[3:]:
        threshold(L, a, b, -1, m)
        move(leaf_door(b - a - .006, h - .006, d, e), (L - .055, a + .003, 0), 90)
    for a, b, h in RIGHT:
        threshold(R, a, b, 1, m)
        move(door_frame(b - a, h, m["trim"]), (R, (a + b) / 2, 0), -90)
        move(leaf_door(b - a - .006, h - .006, d, e, handle_z=.945), (R + .055, a + .003, 0), 90)
    a, b, h = FAR_RIGHT
    x = STEP[2]
    threshold(x, a, b, 1, m)
    move(door_frame(b - a, h, m["trim"]), (x, (a + b) / 2, 0), -90)
    move(leaf_door(b - a - .006, h - .006, d, e), (x + .055, a + .003, 0), 90)


# -- things ---------------------------------------------------------------------------------------------------


def console(m):
    """The low console at the painter's left hand, with books, the lamp, and a fine chain left on top."""
    x0, x1, y0, y1, z = L, -.537, .45, 1.611, .600
    was = set(bpy.context.scene.objects)
    top = mat("console-top", (1, 1, 1), 0.45, image=veneer((0.36, 0.33, 0.325), 36, 1024, .22))
    side = mat("console-side", (1, 1, 1), 0.55, image=veneer((0.32, 0.302, 0.295), 37, 1024, .22))
    dark = mat("console-dark", (0.06, 0.055, 0.06), 0.9)
    t = box("console-top", (x1 - x0, y1 - y0, .022), ((x0 + x1) / 2, (y0 + y1) / 2, z - .022), top, .003, base=True)
    map_uv(t, 1.0)
    for y in (y0 + .011, y1 - .011):
        map_uv(box("console-end", (x1 - x0 - .004, .022, z - .022), ((x0 + x1) / 2, y, 0), side, .002, base=True), 1.0)
    c = (y0 + y1) / 2
    for a, b in ((y0 + .024, c - .002), (c + .002, y1 - .024)):
        o = map_uv(box("console-drawer", (.018, b - a, .185), (x1 - .013, (a + b) / 2, z - .030 - .185), side, .002, base=True), 1.0)
        for q in o.data.uv_layers["UVMap"].data:
            q.uv = (q.uv[1], q.uv[0])
    box("console-inside", (x1 - x0 - .05, y1 - y0 - .05, .18), ((x0 + x1) / 2 - .012, c, z - .21), dark, base=True)
    map_uv(box("console-shelf", (x1 - x0 - .01, y1 - y0 - .05, .020), ((x0 + x1) / 2, c, .10), side, .002, base=True), 1.0)
    # its front runs a little askew to the wall: nearer to it at our end
    bpy.context.view_layer.update()
    for o in set(bpy.context.scene.objects) - was:
        for v in o.data.vertices:
            q = o.matrix_world @ v.co
            q.x = L + (q.x - L) * (1 - .30 * max(0, y1 - q.y))
            v.co = o.matrix_world.inverted() @ q
    gloss_pipe("console-lip", [(x1 + .001, y1, z), (L + (x1 - L) * (1 - .30 * (y1 - y0)), y0, z)], .0012, EYE.at, ((0, (.62, .54, .49)), (1, (.62, .54, .49))), ((0, 1), (.5, .9), (1, .5)), 4)
    # books, spines to the light
    for i, (title, w, dd, off, turn) in enumerate((("THE BUTTERFLY EFFECT", .292, .235, 0, 77), ("NONLINEAR DYNAMICS", .270, .225, .004, 78), ("CHAOS AND FRACTALS", .262, .225, .006, 76.5))):
        o = titled_book(title, w, dd, .0405, 90 + i, (.105, .100, .108))
        if i == 2:                                       # the top one rides up a little at the back
            lit = mat("book-lit", (0, 0, 0), 1.0, image=soft_glow((.46, .385, .34), power=.85), alpha_image=True, emit="image", emit_strength=1.0)
            x, y = w / 2 - .003, dd / 2 - .003               # and the lamp browns its whole cover
            o.append(tag(mesh_obj("book-lit", [(-x, -y, .0424), (x, -y, .0424), (x, y, .0424), (-x, y, .0424)], [(0, 1, 2, 3)], lit, [(0, 0), (1, 0), (1, 1), (0, 1)]), light="none"))
            bpy.context.view_layer.update()
            for q in o:
                q.matrix_world = Matrix.Translation((0, -dd / 2, 0)) @ Matrix.Rotation(math.radians(4), 4, "X") @ Matrix.Translation((0, dd / 2, 0)) @ q.matrix_world
        move(o, (-.812 - off, 1.462 + off, z + .0005 + i * .041), turn)
    chain = catch("chain", (.78, .70, .64))
    zz = z + .131
    run = [EYE.on(*q, "z", zz) for q in ((92, 485), (72, 487), (62, 490), (64, 494), (84, 497), (110, 500), (135, 504))]
    tag(tube("chain", run, .0011, chain, 6), light="none")
    soft_pool(EYE, (92, 481, 156, 496), zz + .003, (1, .84, .70), .8)
    tag(box("chain-tag", (.050, .022, .0025), (-.845, 1.52, zz), chain, .001, rot=(0, 0, 20)), light="none")
    # the lamp stands on a drum behind them, three fifths of the usual size
    at = (-.988, 1.555, z + .150)
    lathe("lamp-drum", [(0, 0), (.055, 0), (.056, .002), (.056, .148), (.054, .150), (0, .150)], (*at[:2], z), mat("lamp-drum", (.16, .135, .12), .35, .5), 40, 40)
    lamp = table_lamp(.913, .218, .130, (.6, .6, .70), .17, turn=1, face=-10, stem=.0100)
    move(lamp, at)
    b = Vector((L + .24, EYE.on(88, 270, "x", L)[1], EYE.on(105, 194, "y", at[1])[2]))
    spot("lamp", b, (b[0], b[1], z), (1, .86, .74), 22, 146, .30, .02)
    point("lamp-spill", (b[0] + .10, b[1], b[2]), (1, .86, .74), 1.2, .10)
    halo(EYE.on(112, 230, "x", L + .20), .40, "#ffc79c", .24)


def pictures():
    line = mat("frame-line", (.19, .175, .18), .5)
    for (a, b, z0, z1), art in (((1.628, 2.036, 1.045, 1.719), dict(seed=91, wide=1.9, hi=(.52, .49, .49))), ((2.176, 2.650, 1.054, 1.734), dict(seed=104, wide=.75, sway=.16)),
                                ((4.302, 4.690, 1.193, 1.787), dict(seed=93, wide=1.1, sway=-.1))):
        w, h = b - a, z1 - z0
        o = picture(w, h, ravine(w=int(1000 * w), h=int(1000 * h), **art), mount=.080, frame=.014, depth=.042, seed=art["seed"], mount_color=(.70, .635, .605))
        x, z, y = w / 2 - .0145, h / 2 - .0145, -.0425     # a fine bevel round the inside of the frame
        o.append(tag(tube("frame-line", [(-x, y, -z), (x, y, -z), (x, y, z), (-x, y, z), (-x, y, -z)], .0011, line, 5, smooth_path=False), light="vertex"))
        move(o, (R - .001, (a + b) / 2, (z0 + z1) / 2), -90)
    move(picture(.66, .84, ravine(94, 520, 700), mount=.11, frame=.024, depth=.03, seed=94, mount_color=(.50, .465, .46)), (STEP[2] - .001, 10.65, 1.52), -90)
    for x, y, t, s in ((R - .001, -.8, -90, 96), (R - .001, -6.3, -90, 97), (L + .001, -3.6, 90, 98), (L + .001, -9.6, 90, 99)):
        move(picture(.55, .72, ravine(s, 440, 600), mount=.10, frame=.024, seed=s, mount_color=(.50, .465, .46)), (x, y, 1.45), t)


def runners():
    q = mat("runner", (1, 1, 1), 0.98, image=woven_runner((.63, .55, .51), 6, 1024, 68, .70))
    hem = mat("runner-hem", (.30, .27, .265), 0.95)
    for x0, x1, y0, y1 in ((-.432, .660, -1.4, 5.365), (-.50, .55, -10.6, -3.0)):
        o = box("runner", (x1 - x0, y1 - y0, .010), ((x0 + x1) / 2, (y0 + y1) / 2, 0), q, .003, base=True)
        map_uv(o, 1 / (x1 - x0), (x0, 0))
        for x in (x0 + .006, x1 - .006):
            box("runner-hem", (.012, y1 - y0, .012), (x, (y0 + y1) / 2, 0), hem, .003, base=True)


def lamps(m):
    for x, y, z, r, w in ((.080, 7.90, 2.112, .142, 235), (.068, 11.35, 1.955, .165, 440), (0, -5.0, 2.05, .15, 60), (0, -10.2, 2.05, .15, 60)):
        move(pendant_dome(r, H - z, w, (0, -1 if y > 0 else 1), 88, True, .055, soft=1.0), (x, y, z))
        point("pendant-spill", (x, y, z + .10), LAMP, 20 if y > 10 else 11, .06)
    for x, y in ((.098, 5.959), (0, -1.6), (0, -7.6)):
        o = [lathe("ceiling-light", [(0, -.012), (.040, -.012), (.052, -.006), (.056, 0), (0, 0)], (x, y, H - .008), mat("ceiling-light", (.60, .56, .55), .5), 32),
             lathe("ceiling-light-in", [(0, -.0125), (.028, -.0125)], (x, y, H), mat("ceiling-light-in", (.30, .27, .265), .5), 28, rot=(180, 0, 0))]
        o[1].location.z = H - .033
        tag(o, part="shell")


def build():
    ambient((0.300, 0.332, 0.372), 1.0)
    m = materials()
    f = mesh_obj("floor", [(L, F, 0), (R, F, 0), (R, B, 0), (L, B, 0)], [(0, 1, 2, 3)], floor_mat())
    boards(f)
    walls(m); ceiling(m); doors(m); console(m); pictures(); runners(); lamps(m)
    hero(*HERO)
    someone("runner", (-.12, 3.5, .01), (.05, .3), "stand", ("walking", "passing", "coming", "going"))
    someone("doorway", (.64, 5.95, 0), (.05, 1.0), "talk", ("doorway", "waiting", "talking", "leaning"))
    someone("pictures", (.66, 2.75, .01), (.20, .6), "stand", ("pictures", "looking", "thinking"))
    someone("far-end", (-.12, 6.9, 0), (.1, 2.0), "stand", ("lamp", "far end", "late"))
    return {"waterLevel": 0.0, "probe": [0, 1.3, -3.2], "halo": 0.35, "limits": {"yaw": 0.20, "left": 0.12}, "look": {"neutral": .4, "focus": [7.5, 13, 2.0], "bloom": .25, "brush": .3},
            "key": {"power": 3.4, "side": -1}, "rim": {"from": [4, 2.6, -2], "color": "#8f86d8", "power": .4}}
