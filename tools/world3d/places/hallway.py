"""Hallway: rain on the skylight, dark doors standing open, a runner drawing the eye to two small
pendants at the far end; the black lamp and three books on the console at the left.

The painting shows the half of the hall that runs from the middle of the house to the laundry end
(y from 0.3 up). The half behind the painter, with the
front door and a bench for shoes, is finished more plainly."""

import math

import bpy
import numpy as np

from kw3d import tex
from kw3d.bedding import cloth_mat
from kw3d.core import *
from kw3d.core import glow as halo
from kw3d.fixtures import map_uv
from kw3d.living import *
from kw3d.outlook import Sheet
from kw3d.props import *
from kw3d.ways import placed
from mathutils import Matrix, Vector

W, D, H = 2.4, 25.15, 2.654
HERO = ((0.087, 0.300, 0.851), (0.079, 4.300, 0.851), 53.9, (-0.0111, 0.045))
EYE = Eye(HERO)
L, R, F, B = -W / 2, W / 2, -D / 2, D / 2
STEP = (5.38, 6.66, 0.904)          # the right wall ends, an opening, and it goes on further in at x
WELL = (-0.598, 0.905, 1.55, 5.41)  # the skylight


def materials():
    grain = veneer((0.162, 0.134, 0.123), 31, 1024, .85)
    return {"wall": mat("wall", (1, 1, 1), 0.95, image=brushed_plaster((0.45, 0.425, 0.427), 1, .085)),
            "ceil": mat("ceiling", (1, 1, 1), 0.95, image=tex.plaster((0.465, 0.45, 0.475), 4, 0.06)),
            "door": mat("door-timber", (1, 1, 1), 0.55, image=grain),
            "edge": mat("door-edge", (0.42, 0.385, 0.38), 0.5),
            "steel": steel("door-steel", (0.50, 0.48, 0.475), 0.30, 0.1),
            "arris": mat("door-arris", (0, 0, 0), 1, emit=(.30, .27, .27), emit_strength=1.0),
            "trim": mat("door-trim", (1, 1, 1), 0.55, image=veneer((0.135, 0.122, 0.122), 33, 1024, .45)),
            "skirt": mat("skirting", (0.27, 0.25, 0.265), 0.6),
            "dark": mat("beyond", (0.33, 0.30, 0.32), 0.95)}


# -- walls ------------------------------------------------------------------------------------------------

# the openings: from, to, height, and the room behind
LEFT = [(2.72, 3.70, 2.236, "massage-room"), (4.53, 5.53, 2.236, "main-bathroom"), (6.62, 7.55, 2.236, "linen"), (9.60, 10.50, 2.236, "fourth-bedroom"),
        (-1.60, -0.70, 2.15, "guest-room"), (-6.80, -5.90, 2.15, "master-bedroom")]
RIGHT = [(2.99, 3.93, 2.245, "kitchen"), (-4.10, -3.20, 2.15, "lounge-room"), (-9.60, -8.70, 2.15, "garage")]
FAR_RIGHT = (7.74, 8.68, 2.37, "laundry")
FRONT = (-.50, .50, 2.2)            # the front door, x from and to


def walls(m):
    s = m["skirt"]
    wall_run("wall-left", (L, F), (L, B), H, m["wall"], [(a - F, b - F, 0, h) for a, b, h, _ in LEFT], skirting=s)
    y0, y1, x = STEP
    wall_run("wall-right", (R, y0), (R, F), H, m["wall"], [(y0 - b, y0 - a, 0, h) for a, b, h, _ in RIGHT], skirting=s)
    wall_run("wall-right-far", (x, B), (x, y1), H, m["wall"], [(B - FAR_RIGHT[1], B - FAR_RIGHT[0], 0, FAR_RIGHT[2])], skirting=s)
    # the opening on the right: its far side faces us and carries a picture
    q = wall_run("alcove-far", (x, y1), (x + .85, y1), H, mat("alcove", (1, 1, 1), 0.95, image=brushed_plaster((0.30, 0.285, 0.31), 2, .09)), skirting=s)
    q += wall_run("alcove-side", (x + .85, y1), (x + .85, y0), H, m["wall"], skirting=s)
    q += wall_run("alcove-near", (x + .85, y0), (R, y0), H, m["wall"])
    f = mesh_obj("alcove-floor", [(R, y0, .001), (x + .85, y0, .001), (x + .85, y1, .001), (R, y1, .001)], [(0, 1, 2, 3)], floor_mat())
    boards(f); q.append(f)
    c = mesh_obj("alcove-ceiling", [(R, y0, H), (x + .85, y0, H), (x + .85, y1, H), (R, y1, H)], [(3, 2, 1, 0)], m["ceil"])
    q.append(ghost(c))
    q += move(picture(.62, .80, glade(9, 480, 640), mount=.12, frame=.022, depth=.03, seed=95, mount_color=(.40, .37, .375)), (1.585, y1 - .001, 1.557))
    tag(q, part="vista")
    # end wall with a shallow dark recess in it, a little table inside and a panel at its back
    dx0, dx1, dh = -.500, .620, 2.120
    wall_run("wall-end", (L, B), (x, B), H, m["wall"], [(dx0 - L, dx1 - L, 0, dh)], skirting=s)
    move(door_frame(dx1 - dx0, dh, m["trim"], .045, .44), ((dx0 + dx1) / 2, B, 0))
    f = mesh_obj("recess-floor", [(dx0, B, .001), (dx1, B, .001), (dx1, B + .44, .001), (dx0, B + .44, .001)], [(0, 1, 2, 3)], floor_mat())
    boards(f)
    panel = mesh_obj("recess-back", [(dx0, B + .43, 0), (dx1, B + .43, 0), (dx1, B + .43, dh), (dx0, B + .43, dh)], [(0, 1, 2, 3)],
                     mat("recess-back", (0, 0, 0), .8, emit="image", image=recess_panel(), emit_strength=1.0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    tag(ghost(panel), light="none")
    t, lit = mat("end-table", (0.09, 0.075, 0.07), 0.5), mat("end-table-top", (0.40, 0.29, 0.235), 0.5)
    box("end-table", (.46, .26, .030), (.38, B + .20, .600), lit, .003, base=True)
    for a in (-.21, .21):
        for b in (-.10, .10):
            box("end-table-leg", (.032, .032, .60), (.38 + a, B + .20 + b, 0), t, .002, base=True)
    # the end behind the painter: the front door
    wall_run("wall-front", (R, F), (L, F), H, m["wall"], [(R - FRONT[1], R - FRONT[0], 0, FRONT[2])], skirting=s)


@tex.cached
def recess_panel(w=280, h=530):
    """The back of the recess: slate blue, a breath of lamplight under its head and above the floor."""
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None, :]
    warm = np.exp(-(x / .55) ** 2 - ((y - .10) / .13) ** 2) * .16 + np.exp(-((y - 1.0) / .035) ** 2) * .20
    t = (1 + (tex.noise(h, h, 4, 60, 5)[:, :w] - .5) * .16) * (1 - .10 * y) * .82
    return np.clip(np.array((.190, .185, .215)) * t[..., None] + np.array((1, .72, .56)) * warm[..., None], 0, 1)


def floor_mat():
    return mat("floor", (1, 1, 1), 0.40, image=long_boards((0.372, 0.246, 0.170), 6, 6, 1024, .70, .10, .30, .95), fx="wet", wet=0.55, wetblur=1.7, ripple=0.0)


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
    a0, a1, b0, b1 = x0 + fw + k, x1 - fw - k, y0 + fw + k, y1 - fw - k
    pane = lambda name, z, material, uv: mesh_obj(name, [(a0, b0, z), (a1, b0, z), (a1, b1, z), (a0, b1, z)], [(3, 2, 1, 0)], material, uv)
    u, v = 1.35 * (a1 - a0), .46 * (b1 - b0)             # stretched along the roof: the drops run in long strings
    g = pane("skylight", H + t, mat("rain-glass-sky", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=.9, strings=1.7), [(0, 0), (u, 0), (u, v), (0, v)])
    tag(g, light="none", fx="rainglass")
    mist = pane("sky-mist", H + t + .004, mat("sky-mist", (0, 0, 0), 1, image=edge_mist(), alpha_image=True, emit="image", emit_strength=1.0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    tag(mist, light="none")
    bead = mat("sky-bead", (0, 0, 0), 1, emit=(.50, .47, .60), emit_strength=1.0)
    line = tag(tube("sky-bead", [(a0, b0, H + t - .022), (a1, b0, H + t - .022), (a1, b1, H + t - .022), (a0, b1, H + t - .022), (a0, b0, H + t - .022)], .0042, bead, 6, smooth_path=False), light="none")
    parts += [g, mist, line]
    for o in (g, mist, line):
        o.visible_shadow = o.visible_diffuse = False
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
    spot("floor-pool", (.06, 3.72, 2.5), (.06, 3.72, 0), (1, .83, .70), 300, 54, 1.0, .06)
    # light that has bounced off the boards: both walls are brighter low down
    for side in (-1, 1):
        y, n = (3.55, 3.3) if side > 0 else (3.75, 1.4)    # on the left it stops short of the open door
        area("bounce", (side * .62, y, .05), (side * 1.2, y, .85 if side > 0 else .75), (1, .91, .85), (4.5 if side > 0 else 2.6) * n, (n, .25))
        area("bounce", (side * .45, 9.0, .05), (side * 1.0, 9.0, .8), (1, .80, .66), 6, (4.6, .25))
    area("bounce", (.62, 2.55, .05), (1.2, 2.66, .95), (1, .90, .83), 3.4, (.5, .25))         # strongest beside the kitchen door
    area("sky-light", ((x0 + x1) / 2, (y0 + y1) / 2, H + t - .02), ((x0 + x1) / 2, (y0 + y1) / 2, 0), (.89, .86, .96), 10, (x1 - x0 - .12, y1 - y0 - .12))


@tex.cached
def night_cloud(color, seed=3, size=512):
    return np.clip(tex.tint(color, tex.fbm(size, size, 4, 4, 5, seed), .35), 0, 1)


@tex.cached
def edge_mist(color=(.44, .42, .56), size=256):
    """Damp along the edges of the skylight that takes the glow of the town: clear in the middle."""
    from PIL import Image
    a = np.linspace(0, 1, size); near = np.minimum(a, 1 - a)
    e = np.maximum(np.exp(-near / .045)[None, :], np.exp(-near / .020)[:, None]) * (.75 + .5 * tex.fbm(size, size, 6, 6, 3, 4))
    out = np.empty((size, size, 4)); out[..., :3] = color; out[..., 3] = e * .55
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")


# -- doors --------------------------------------------------------------------------------------------------


def dark_room(a, b, h, side, m, x, deep=1.1):
    """What shows through an open door: the first metre of an unlit room."""
    d = deep * side
    p, q = a - .12, b + .12
    if side > 0 and x == R:
        q = min(q, STEP[0] - .02)
    run = [((x + .16 * side, p), (x + d, p)), ((x + d, p), (x + d, q)), ((x + d, q), (x + .16 * side, q))]
    if side > 0:
        run = [(e, s) for s, e in run]
    o = []
    for s, e in run:
        o += wall_run("dark-room", s, e, H, m["dark"], skirting=m["skirt"])
    lo, hi = sorted((x, x + d))
    f = mesh_obj("dark-floor", [(lo, p, .001), (hi, p, .001), (hi, q, .001), (lo, q, .001)], [(0, 1, 2, 3)], floor_mat())
    boards(f)
    lo, hi = sorted((x + .15 * side, x + d))
    o += [f, ghost(mesh_obj("dark-ceiling", [(lo, p, H - .01), (hi, p, H - .01), (hi, q, H - .01), (lo, q, H - .01)], [(3, 2, 1, 0)], m["dark"]))]
    tag(o, part="vista", texel=.4)


def linen(a, b, m):
    """The narrow cupboard: four shelves of folded sheets and towels."""
    r = np.random.default_rng(8)
    shelf = mat("linen-shelf", (.36, .34, .345), .7)
    tones = [mat(f"linen-{i}", c, .95) for i, c in enumerate(((.42, .40, .40), (.30, .28, .30), (.36, .33, .31), (.24, .23, .25)))]
    o = []
    for z in (.45, .85, 1.25, 1.65):
        o.append(box("linen-shelf", (.34, b - a + .16, .022), (L - .38, (a + b) / 2, z), shelf, .002, base=True))
        y = a + .04
        while y < b - .25:
            w, k = r.uniform(.24, .32), r.integers(2, 5)
            for i in range(k):
                o.append(box("linen", (.28, w - .02 * i * r.random(), .052), (L - .38, y + w / 2, z + .024 + i * .054), tones[r.integers(4)], .016, 3, base=True))
            y += w + .04
    tag(o, light="vertex", part="vista")


def lit_edges(lines, m, radius=.0016):
    """The fine light line the painter draws along an edge."""
    for q in lines:
        tag(tube("arris", q, radius, m["arris"], 5, smooth_path=False), light="none")


def frame_edges(x, side, a, b, h, m, trim=.062):
    """Two such lines round a door frame: its outer edge, and where the lining turns in."""
    face = x - side * .0165
    hoop = lambda e: [(face, a - e, .01), (face, a - e, h + e), (face, b + e, h + e), (face, b + e, .01)]
    lit_edges([hoop(trim), hoop(.002)], m)


def swinging(a, b, h, x, side, m, name, **k):
    """A closed door in the wall at `x` that opens away from the hall, with its frame, its mark and its moving part."""
    y = (a + b) / 2
    move(door_frame(b - a, h, m["trim"]), (x, y, 0), -90 * side)
    leaf = move(leaf_door(b - a - .006, h - .006, m["door"], m["edge"], steel_mat=m["steel"], **k), (x + side * .055, a + .003, 0), 90)
    movable(leaf, f"door-{name}", "hinge", (x + side * .055, a + .003, 0), -1.5 * side)
    dark_room(a, b, h, side, m, x)
    frame_edges(x, side, a, b, h, m)
    if name in ("massage-room", "main-bathroom", "linen"):
        return
    way_out(name, (x, y, 0), (x - side, y, 0), f"door-{name}")


def doors(m):
    for a, b, h, name in LEFT[:3]:
        move(door_frame(b - a, h, m["trim"], .078), (L, (a + b) / 2, 0), 90)
        dark_room(a, b, h, -1, m, L, .62 if name == "linen" else 1.1)
        frame_edges(L, -1, a, b, h, m, .078)
    linen(*LEFT[2][:2], m)
    # three stand open, as painted: hinge, where the free edge reaches, how far each still opens and how far it is to shut
    for (hx, hy), (fx, fy), hz, name, more, shut in (((L + .006, 2.728), (-.768, 2.963), .955, "massage-room", -1.1, 1.066), ((L + .02, 5.50), (-.540, 4.775), .985, "main-bathroom", 1.0, -.723),
                                                     ((L + .02, 6.650), (-.352, 6.247), .975, "linen", -.42, 2.023)):
        w, h = math.hypot(fx - hx, fy - hy), 2.225
        turn = math.degrees(math.atan2(fy - hy, fx - hx))
        leaf = move(leaf_door(w, h, m["door"], m["edge"], handle_z=hz, steel_mat=m["steel"]), (hx, hy, 0), turn)
        there = placed((hx, hy, 0), turn)
        rim = tag(tube("arris", [there((w, -.0205, .012)), there((w, -.0205, h - .002)), there((0, -.0205, h - .002))], .0016, m["arris"], 5, smooth_path=False), light="none")
        movable([*leaf, rim], f"door-{name}", "hinge", (hx, hy, 0), more, closed=shut)
    # the first is the near half of a pair; the other half lies folded back along the wall
    a, b, h, _ = LEFT[0]
    leaf = move(leaf_door(.486, 2.225, m["door"], m["edge"], handle_z=.955, steel_mat=m["steel"]), (L + .035, b - .004, 0), 88)
    movable(leaf, "door-massage-room-2", "hinge", (L + .035, b - .004, 0), .02, closed=-3.10)
    for a, b, h, name in LEFT[:2]:
        way_out(name, (L, (a + b) / 2, 0), (L + 1, (a + b) / 2, 0), f"door-{name}")
    for a, b, h, name in LEFT[3:]:
        swinging(a, b, h, L, -1, m, name)
    for a, b, h, name in RIGHT:
        swinging(a, b, h, R, 1, m, name, handle_z=.945)
    a, b, h, name = FAR_RIGHT
    swinging(a, b, h, STEP[2], 1, m, name)
    # the front door, and the porch behind it
    x0, x1, h = FRONT
    move(door_frame(x1 - x0, h, m["trim"]), (0, F, 0), 180)
    leaf = move(leaf_door(x1 - x0 - .01, h - .01, m["door"], m["edge"], steel_mat=m["steel"]), (x1 - .005, F - .05, 0), 180)
    movable(leaf, "door-home", "hinge", (x1 - .005, F - .05, 0), 1.5)
    way_out("home", (0, F, 0), (0, F + 1, 0), "door-home")
    stone = mat("porch-stone", (.20, .19, .215), .8)
    o = [mesh_obj("porch-floor", [(-1.3, F - 2.4, -.01), (1.3, F - 2.4, -.01), (1.3, F, -.01), (-1.3, F, -.01)], [(0, 1, 2, 3)], stone)]
    v = [(-1.3, F - .17, -.01), (-1.3, F - 2.4, -.01), (1.3, F - 2.4, -.01), (1.3, F - .17, -.01)]
    v += [(q, y, 2.7) for q, y, _ in v]
    night = mat("porch-night", (0, 0, 0), 1, emit="image", image=porch_night(), emit_strength=1.0)
    o.append(mesh_obj("porch-night", v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (4, 5, 6, 7)], night,
                      [(0, 0), (.3, 0), (.3, 1), (0, 1), (.3, 0), (.7, 0), (.7, 1), (.3, 1), (.7, 0), (1, 0), (1, 1), (.7, 1), (0, .99), (.3, .99), (.7, .99), (1, .99)]))
    for q in o:
        q.visible_shadow = q.visible_diffuse = False
    o[1].data.materials[0].use_backface_culling = False
    tag(o[1], light="none"); tag(o, part="vista")


@tex.cached
def porch_night():
    """What stands beyond the front step: wet night sky, dark hedges, a path with two low lamps."""
    s = Sheet((0, 0, 1280, 720), 1)
    s.sky([(0, (.10, .10, .14)), (300, (.20, .195, .26)), (430, (.17, .165, .21)), (720, (.08, .08, .10))], .2, 5)
    s.layer(lambda p: [p.dot(x, 430 + 30 * math.sin(x * .02), 70, (.105, .11, .125), 40) for x in range(-40, 1360, 46)], 7, True)
    s.layer(lambda p: p.poly([(600, 430), (680, 430), (820, 720), (460, 720)], (.20, .19, .22)), 5)
    s.layer(lambda p: [p.dot(x, 560 + 26 * math.sin(x * .05), 80, (.075, .08, .085), 50) for x in [*range(-40, 440, 40), *range(860, 1360, 40)]], 5, True)
    s.light(lambda p: [p.dot(x, y, k, (1, .76, .52)) for x, y, k in ((565, 500, 7), (745, 500, 7), (610, 440, 4), (690, 440, 4), (300, 300, 3), (930, 310, 3))], 2, 26, .9, 1.4)
    return s.image()


# -- things ---------------------------------------------------------------------------------------------------


def console(m):
    """The low console at the painter's left hand, with books, the lamp, and a fine chain left on top."""
    x0, x1, y0, y1, z = L, -.537, .45, 1.611, .600
    drawers, deep = [], .30
    was = set(bpy.context.scene.objects)
    top = mat("console-top", (1, 1, 1), 0.45, image=veneer((0.50, 0.455, 0.44), 36, 1024, .22))
    side = mat("console-side", (1, 1, 1), 0.55, image=veneer((0.40, 0.372, 0.36), 37, 1024, .22))
    dark = mat("console-dark", (0.06, 0.055, 0.06), 0.9)
    t = box("console-top", (x1 - x0, y1 - y0, .022), ((x0 + x1) / 2, (y0 + y1) / 2, z - .022), top, .003, base=True)
    map_uv(t, 1.0)
    for y in (y0 + .011, y1 - .011):
        map_uv(box("console-end", (x1 - x0 - .004, .022, z - .022), ((x0 + x1) / 2, y, 0), side, .002, base=True), 1.0)
    c = (y0 + y1) / 2
    for a, b in ((y0 + .024, c - .002), (c + .002, y1 - .024)):
        o = map_uv(box("console-drawer", (.018, b - a, .147), (x1 - .013, (a + b) / 2, z - .034 - .147), side, .002, base=True), 1.0)
        for q in o.data.uv_layers["UVMap"].data:
            q.uv = (q.uv[1], q.uv[0])
        xb = x1 - .022 - deep / 2
        drawers.append([o, box("drawer-floor", (deep, b - a - .03, .008), (xb, (a + b) / 2, z - .172), dark, base=True), box("drawer-back", (.010, b - a - .03, .10), (xb - deep / 2, (a + b) / 2, z - .172), side, base=True),
                        *(box("drawer-side", (deep, .010, .10), (xb, y, z - .172), side, base=True) for y in (a + .02, b - .02))])
    box("console-inside", (.02, y1 - y0 - .05, .19), (x0 + .02, c, z - .215), dark, base=True)
    box("console-under", (x1 - x0 - .03, y1 - y0 - .05, .012), ((x0 + x1) / 2 - .006, c, z - .200), dark, base=True)
    map_uv(box("console-shelf", (x1 - x0 - .01, y1 - y0 - .05, .020), ((x0 + x1) / 2, c, .10), side, .002, base=True), 1.0)
    # its front runs a little askew to the wall: nearer to it at our end
    bpy.context.view_layer.update()
    for o in set(bpy.context.scene.objects) - was:
        for v in o.data.vertices:
            q = o.matrix_world @ v.co
            q.x = L + (q.x - L) * (1 - .30 * max(0, y1 - q.y))
            v.co = o.matrix_world.inverted() @ q
    for name, o in zip(("hall-near", "hall-far"), drawers):
        movable(o, f"drawer-{name}", "slide", (x1, .7 if name == "hall-near" else 1.35, z - .1), .24, "x")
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
    run = [EYE.on(*q, "z", zz) for q in ((98, 484.5), (82, 485), (68, 486.5), (61, 489), (62, 492), (70, 495), (84, 497.5), (100, 499), (118, 499.5), (134, 499), (141, 497.5))]
    tag(tube("chain", run, .0008, chain, 6), light="none")
    soft_pool(EYE, (92, 481, 156, 496), zz + .003, (1, .84, .70), .8)
    tag(box("chain-tag", (.050, .022, .0025), (-.845, 1.52, zz), chain, .001, rot=(0, 0, 20)), light="none")
    # the lamp stands on a drum behind them, three fifths of the usual size
    at = (-.988, 1.555, z + .150)
    lathe("lamp-drum", [(0, 0), (.055, 0), (.056, .002), (.056, .148), (.054, .150), (0, .150)], (*at[:2], z), mat("lamp-drum", (.16, .135, .12), .35, .5), 40, 40)
    lamp = table_lamp(.913, .218, .130, (.6, .6, .70), .17, turn=1, face=-10, stem=.0100)
    move(lamp, at)
    b = Vector((L + .24, EYE.on(88, 270, "x", L)[1], EYE.on(105, 194, "y", at[1])[2]))
    spot("lamp", b, (b[0], b[1], z), (1, .86, .74), 29, 158, .62, .03)
    point("lamp-spill", (b[0] + .12, b[1] + .25, b[2] + .02), (1, .86, .74), 2.2, .12)
    halo(EYE.on(112, 230, "x", L + .20), .40, "#ffc79c", .24)


def pictures(m):
    line = mat("frame-line", (0, 0, 0), .5, emit=(.17, .155, .16), emit_strength=1.0)
    even = mat("mount-lit", (0, 0, 0), .9, emit=(.390, .338, .332), emit_strength=1.0)      # an even mat, whatever falls on the wall
    for (a, b, z0, z1), art in (((1.628, 2.036, 1.045, 1.719), dict(seed=91)), ((2.176, 2.650, 1.054, 1.734), dict(seed=104, path=1.0, open_at=.50)), ((4.302, 4.690, 1.193, 1.787), dict(seed=93, open_at=.45, path=.6))):
        w, h = b - a, z1 - z0
        o = picture(w, h, glade(w=int(1000 * w), h=int(1000 * h), hi=(.74, .69, .675), **art), mount=.080, frame=.013, depth=.026, seed=art["seed"], mount_color=(.70, .635, .605))
        for q in o:
            if q.name.startswith("mount"):
                q.data.materials[0] = even; tag(q, light="none")
        for e, y in ((.0135, -.0265), (.0015, -.0265)):         # a fine bevel round the inside and the outside of the frame
            x, z = w / 2 - e, h / 2 - e
            o.append(tag(tube("frame-line", [(-x, y, -z), (x, y, -z), (x, y, z), (-x, y, z), (-x, y, -z)], .0009, line, 5, smooth_path=False), light="none"))
        move(o, (R - .001, (a + b) / 2, (z0 + z1) / 2), -90)
    move(picture(.66, .84, glade(94, 520, 700), mount=.11, frame=.020, depth=.03, seed=94, mount_color=(.50, .465, .46)), (STEP[2] - .001, 10.65, 1.52), -90)
    for x, y, t, q in ((R - .001, -.8, -90, 96), (R - .001, -6.3, -90, 97), (L + .001, -3.6, 90, 98), (L + .001, -9.2, 90, 99)):
        move(picture(.55, .72, glade(q, 440, 600, (q % 2) * .8), mount=.10, frame=.020, seed=q, mount_color=(.50, .465, .46)), (x, y, 1.45), t)


def by_the_front_door(m):
    """Where people come in: a bench with shoes under it, coats on hooks, a mirror and a lamp on the wall."""
    y, x = -11.0, R - .19
    box("shoe-bench", (.34, 1.15, .045), (x, y, .42), mat("bench-top", (1, 1, 1), .55, image=veneer((.235, .185, .160), 41, 1024, .4)), .004, base=True)
    leg = mat("end-table", (0.09, 0.075, 0.07), 0.5)
    for b in (-.52, .52):
        box("shoe-bench-leg", (.30, .035, .42), (x, y + b, 0), leg, .003, base=True)
    box("shoe-shelf", (.30, 1.00, .018), (x, y, .13), leg, .002, base=True)
    shoe = [mat(f"shoe-{i}", c, .8) for i, c in enumerate(((.10, .09, .095), (.30, .27, .26), (.20, .13, .10)))]
    for i, b in enumerate((-.36, 0, .34)):
        for k in (-.052, .052):
            tag([box("shoe", (.255, .082, .055), (x - .01, y + b + k, .149), shoe[i], .024, 3, base=True), box("shoe", (.12, .078, .085), (x + .055, y + b + k, .149), shoe[i], .026, 3, base=True)], light="vertex")
    box("coat-rail", (.022, 1.10, .09), (R - .011, y, 1.66), leg, .003, base=True)
    cloth = [cloth_mat(f"coat-{i}", c, 60 + i, .95, double=True) for i, c in enumerate(((.17, .165, .20), (.27, .235, .215)))]
    for i, b in enumerate((-.30, .12)):
        tag(tube("coat-hook", [(R - .02, y + b, 1.72), (R - .07, y + b, 1.71), (R - .085, y + b, 1.75)], .006, m["steel"], 8), light="vertex")

        def fall(u, v, b=b, k=i):                          # hung by its loop: narrow at the hook, folds that open downward
            wide = .10 + .20 * min(1, v * 3.2) ** .7 + .03 * v
            q = math.sin(u * 6.283 * 3 + k) * .020 * v + math.sin(u * 6.283 * 5 + 2 * k) * .010 * v
            t = u * math.pi
            return (R - .035 - math.sin(t) * (.045 + .055 * v) - q * math.sin(t), y + b - math.cos(t) * wide, 1.725 - v * (.98 - .12 * k) - .03 * abs(math.cos(t)) * (1 - v))
        tag(grid("coat", 48, 22, fall, cloth[i], (1.4, 1.6)), light="vertex")
    move([box("hall-mirror-edge", (.62, .022, .92), (0, -.011, 0), leg, .003), box("hall-mirror", (.58, .004, .88), (0, -.024, 0), mat("mirror-plain", (0.55, 0.56, 0.62), 0.06, 1.0))], (L + .001, -11.2, 1.45), 90)
    usable("sit", (x, y, .46), (x - .75, y, 0), name="shoe-bench")
    usable("mirror", (L, -11.2, 1.45), (L + .8, -11.2, 0))
    usable("coats", (R - .06, y - .1, 1.4), (R - .8, y - .1, 0))


def runners():
    q = mat("runner", (1, 1, 1), 0.98, image=woven_runner((.63, .55, .51), 6, 1024, 68, .70))
    hem = mat("runner-hem", (.47, .42, .40), 0.95)
    for x0, x1, y0, y1 in ((-.432, .660, -1.4, 5.365), (-.50, .55, -10.6, -3.0)):
        o = box("runner", (x1 - x0, y1 - y0, .010), ((x0 + x1) / 2, (y0 + y1) / 2, 0), q, .003, base=True)
        map_uv(o, 1 / (x1 - x0), (x0, 0))
        rows = np.linspace(y0, y1, int((y1 - y0) / .2))
        for edge, side in ((x0, -1), (x1, 1)):             # a bound edge, lit point by point: too thin for the lightmap
            v = [(edge + side * dx, y, z) for y in rows for dx, z in ((-.006, .0115), (.0005, .0115), (.001, .001))]
            f = [(3 * k + j, 3 * k + j + 1, 3 * k + j + 4, 3 * k + j + 3)[::side] for k in range(len(rows) - 1) for j in (0, 1)]
            tag(mesh_obj("runner-hem", v, f, hem), light="vertex")


def lamps(m):
    for x, y, z, r, w in ((.080, 7.90, 2.112, .142, 235), (.068, 11.35, 1.955, .165, 440), (0, -5.0, 2.05, .15, 150), (0, -9.9, 2.05, .15, 150)):
        move(pendant_dome(r, H - z, w, (0, -1 if y > 0 else 1), 88, True, .055, soft=1.0), (x, y, z))
        point("pendant-spill", (x, y, z + .10), LAMP, 11 if y > 10 else 3 if y > 0 else 16, .06)
        halo((x, y, z - .02), .55 if y > 0 else .40, "#ffc79c", .34)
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
    mat("pages", (1, 1, 1), .9, image=page_lines((.60, .54, .50)))
    walls(m); ceiling(m); doors(m); console(m); pictures(m); runners(); lamps(m); by_the_front_door(m)
    lit_edges([[(R - .0165, a, .1205), (R - .0165, b, .1205)] for a, b in ((.5, 2.915), (4.005, 5.36))], m)      # the top of the skirting
    hero(*HERO)
    someone("runner", (-.12, 3.5, .01), (.05, .3), "stand", ("walking", "passing", "coming", "going"))
    someone("doorway", (.64, 5.95, 0), (.05, 1.0), "talk", ("doorway", "waiting", "talking", "leaning"))
    someone("pictures", (.66, 2.75, .01), (.20, .6), "stand", ("pictures", "looking", "thinking"))
    someone("far-end", (-.12, 6.9, 0), (.1, 2.0), "stand", ("lamp", "far end", "late"))
    usable("lamp", (-.988, 1.555, 1.3), (-.25, 1.30, 0))
    usable("books", (-.80, 1.45, .70), (-.15, 1.45, 0))
    usable("drawer", (-.54, 1.32, .50), (.10, 1.32, 0), "drawer-hall-far")
    usable("picture", (R, 2.0, 1.4), (.35, 2.0, 0))
    usable("linen", (L - .3, 7.08, 1.2), (-.45, 7.45, 0), "door-linen")
    return {"waterLevel": 0.0, "probe": [0, 1.3, -3.2], "halo": 0.35, "limits": {"yaw": .20, "left": .16, "up": .30, "down": .12}, "look": {"neutral": .4, "focus": [7.5, 13, 2.0], "bloom": .25, "brush": .3},
            "key": {"power": 3.4, "side": -1}, "rim": {"from": [4, 2.6, -2], "color": "#8f86d8", "power": .4}}
