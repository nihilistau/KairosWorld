"""The front of the house on a wet night: warm windows, a mirror of a driveway, one street light."""

from kw3d.core import *
from kw3d.core import glow as halo      # in the air; props.glow is a material
from kw3d.drawn import as_seen, own_paint
from kw3d.fixtures import *
from kw3d.garden import glint, ground
from kw3d.outlook import Eye
from kw3d.props import *
from places._home_garden import bed, drive_plant, lawn, tree, turf_strokes
from places._home_street import (board_strokes, brick_strokes, caps, dome, door_strokes, drape, far_house, far_tree, ledge_strokes, made_bed, matt, paling_fence, print_strokes,
                                 rain_drum, roof, standing_tree, tiled)

W, D = 18.0, 8.0
HERO = ((-7.2272, -7.5853, 0.9488), (-6.7, -6.7355, 0.9488), 32.33224, (0.0, 0.0439364))
F, R, B = 4.0, 4.61, 5.2              # the front wall, the set-back wall to its right, the back of the porch
L0, R0 = -4.70, 5.15                  # the house from side to side
FL, SOF = 0.306, 2.585                # floor and soffit
FAR = -11.4                           # the kerb across the street
GREEN, TIP = (0.335, 0.338, 0.232), (0.55, 0.53, 0.34)


def kerb(x, back=0.0):
    """Where the drive ends at the street; the kerb runs a little askew to the house. `back` is metres out from there."""
    return -3.44 + .03 * (x + .6) - back


def shell(parts):
    """The house body: hidden when the overview opens the roofs."""
    return tag(parts, part="shell")


def vista(parts):
    return tag([o for o in parts if o], part="vista")


def quad(name, pts, material, uv=None):
    return mesh_obj(name, pts, [(0, 1, 2, 3)], material, uv)


def drawn(parts):
    """For what carries its light in its own colour."""
    return tag(parts, light="vertex", given=1.0)


def painted(rgb):
    """The colour a drawn thing must hold to look like `rgb` (0..255) in the picture."""
    return tuple(as_seen(np.array(rgb, float)[None] / 255)[0])


def house():
    """Walls, porch, windows, eaves and roof."""
    brick = mat("brick-dark", (1, 1, 1), 0.85, image=brick_strokes((0.222, 0.211, 0.222), (0.50, 0.48, 0.50)), scale=(1 / .98, 1 / .98))
    lit = mat("brick-porch", (1, 1, 1), 0.85, image=brick_strokes((0.285, 0.264, 0.270), (0.66, 0.60, 0.59)), scale=(1 / .98, 1 / .98))     # paler where the porch lights it
    stone = mat("ledge-stone", (1, 1, 1), 0.85, image=ledge_strokes((0.435, 0.388, 0.352), vary=.30, ink=.28, long=1.3), scale=(1 / 1.25, 1 / .95))
    dull = mat("ledge-dull", (1, 1, 1), 0.85, image=ledge_strokes((0.42, 0.375, 0.36), 8, vary=.22, ink=.50, long=1.3), scale=(1 / 1.6, 1 / 1.35))
    band = mat("band", (1, 1, 1), 0.7, image=board_strokes((0.285, 0.262, 0.262), 4, 11, dark=.3, lip=1.6), scale=(1 / 1.8, 1 / .74))
    clad = mat("cladding", (1, 1, 1), 0.6, image=board_strokes((0.262, 0.182, 0.168), 8, 12, lip=2.2), scale=(1 / 1.8, 1 / 1.0))
    sill = mat("sill", (0.31, 0.29, 0.30), 0.7)
    soffit = mat("soffit", (0.52, 0.46, 0.41), 0.8)
    gutter = mat("gutter", (0.160, 0.157, 0.185), 0.45, 0.1)
    frame = mat("window-frame", (0.085, 0.080, 0.088), 0.45)
    o = []
    s = lambda name, x0, x1, y0, y1, z0, z1, m, b=0.0: o.append(slab(name, x0, x1, y0, y1, z0, z1, m, b))

    # the bay with the big window
    s("pier-left", L0, -4.07, F, F + .24, 0, 2.42, brick); s("under-window", -4.07, -1.17, F, F + .24, 0, .25, brick); s("pier-right", -1.17, -.84, F, F + .24, 0, 2.42, lit); s("porch-left", -.855, -.84, F + .24, B, 0, SOF, brick)
    s("band", L0 - .005, -.84, F - .006, F + .24, 2.42, SOF, band)
    s("window-ledge", -4.10, -1.10, F - .06, F + .20, .235, .31, sill, .006)
    o.extend(move(window(2.80, 2.13, 2, frame=.042, depth=.10, material=frame, mull=.038, glass=False, split=[.445]), (-2.62, F + .08, .30)))
    # the porch: steps, lit stone, its pillar
    s("porch-floor", -.84, 1.70, F - .02, B + .2, .10, FL, sill, .006); s("step-1", -1.02, 1.02, 3.52, F, 0, .10, sill, .006); s("step-2", -.88, .98, 3.78, F, .10, .205, sill, .006)
    for x0, x1, y, z, rgb in ((-1.02, 1.02, 3.515, .10, (176, 142, 114)), (-.88, .98, 3.775, .205, (188, 151, 120)), (-.84, .66, F - .025, FL, (182, 147, 116))):       # each nosing catches the porch lamp
        o.extend(drawn(catch_light([(x0, y, z), (x1, y, z)], .011, painted(rgb))))
    for x, y, z0, z1, wide, rgb in ((-1.185, F, .31, 2.42, .018, (128, 98, 80)), (2.222, R - .03, .46, 2.40, .018, (104, 78, 65)), (4.062, R, .46, 2.40, .024, (114, 86, 71)), (1.29, R, FL, SOF, .010, (96, 74, 62))):
        o.append(drawn(slab("lit-edge", x - wide / 2, x + wide / 2, y - .006, y + .01, z0, z1, mat(f"lit-edge-{rgb}", painted(rgb), 0.9))))      # corners that face a lit window or the porch
    o.append(drawn(slab("lit-edge", .652, .661, F + .004, F + .16, FL, SOF, mat("lit-edge-pillar", painted((138, 103, 82)), 0.9))))
    s("porch-wall", -.84, -.17, B, B + .2, FL, SOF, stone); s("porch-wall", .70, 1.42, B, B + .2, FL, SOF, stone); s("porch-over", -.17, .70, B, B + .2, 2.38, SOF, stone)
    s("porch-side", 1.30, 1.42, R, B, 0, SOF, stone)
    s("pillar", .66, 1.265, F, F + .16, FL - .3, SOF, lit)
    # the set-back wall: two narrow windows either side of dark red boards
    s("wall-stone", 4.05, R0, R, R + .24, 0, SOF, dull); s("under", 1.30, 4.05, R, R + .24, 0, .46, dull)
    s("cladding", 2.21, 3.19, R - .03, R + .24, .40, 2.40, clad); s("band", 1.30, 4.05, R - .012, R + .24, 2.40, SOF, clad)
    for a, b in ((1.42, 2.21), (3.19, 4.05)):
        o.extend(move(window(b - a, 1.94, 1, frame=.058, depth=.10, material=frame, glass=False), ((a + b) / 2, R + .06, .46)))
        s("transom", a, b, R + .02, R + .10, .93, .985, frame)
    # the sides and back; warm windows over the gate, one round the other side
    holes = [(6.05, 6.50, 1.10, 2.34, .30), (9.75, 10.45, 1.30, 2.30, .62), (11.4, 12.7, 1.30, 2.30, .62)]
    y = F + .24
    for a, b, z0, z1, k in holes + [(16.9, None, 0, 0, 0)]:
        s("side", L0, L0 + .24, y, a, 0, SOF, brick)
        if b:
            s("side", L0, L0 + .24, a, b, 0, z0, brick); s("side", L0, L0 + .24, a, b, z1, SOF, brick)
            o.append(quad("side-window", [(L0 + .03, b, z0), (L0 + .03, a, z0), (L0 + .03, a, z1), (L0 + .03, b, z1)], glow(f"side-lit-{k}", (0.86, 0.62, 0.42), k)))
            for q in (a + .02, (a + b) / 2, b - .02):
                s("side-frame", L0 - .005, L0 + .03, q - .02, q + .02, z0, z1, frame)
            y = b
    s("side-right", R0 - .24, R0, R + .24, 8.2, 0, SOF, dull); s("side-right", R0 - .24, R0, 9.8, 16.9, 0, SOF, dull); s("side-right", R0 - .24, R0, 8.2, 9.8, 0, 1.1, dull); s("side-right", R0 - .24, R0, 8.2, 9.8, 2.2, SOF, dull)
    o.append(quad("side-window", [(R0 - .10, 8.2, 1.1), (R0 - .10, 9.8, 1.1), (R0 - .10, 9.8, 2.2), (R0 - .10, 8.2, 2.2)], glow("side-lit-0.30", (0.86, 0.62, 0.42), .30)))
    for q in (8.22, 9.0, 9.78):
        s("side-frame", R0 - .10, R0 - .04, q - .02, q + .02, 1.1, 2.2, frame)
    s("back", L0, R0, 16.7, 16.9, 0, SOF, brick)
    # eaves
    e = SOF + .012
    for pts in ([(-5.10, 17.2, e), (L0 + .2, 17.2, e), (L0 + .2, 3.42, e), (-5.10, 3.42, e)], [(L0 + .2, F + .1, e), (1.82, F + .1, e), (1.82, 3.42, e), (L0 + .2, 3.42, e)], [(-.9, B + .1, e), (1.5, B + .1, e), (1.5, F, e), (-.9, F, e)],
                [(1.30, R + .1, e), (5.55, R + .1, e), (5.55, 4.0, e), (1.30, 4.0, e)], [(R0 - .1, 17.2, e), (5.55, 17.2, e), (5.55, R, e), (R0 - .1, R, e)]):
        o.append(quad("soffit", pts, soffit))
    for a in ((-5.14, 1.86, 3.34, 3.42), (1.80, 1.86, 3.34, 4.02), (1.80, 5.62, 3.94, 4.02), (-5.14, -5.06, 3.34, 17.2), (5.54, 5.62, 3.94, 17.2)):
        s("fascia", *a, e + .008, 2.715, gutter, .006)
        grow = [a[0] - .045 * (a[0] < -5), a[1] + .045 * (a[1] > 5.6), a[2] - .045, a[3]]
        s("gutter", *grow, 2.695, 2.770, gutter, .012)
    for y, z, k in ((3.292, 2.771, .52), (3.292, 2.697, .33), (3.337, 2.606, .40)):       # rain along the gutter's lip, its foot, and the board under it
        o.extend(catch_light([(-5.18, y, z), (1.86, y, z)], .007, (k, k * .97, k * 1.12))); o.extend(catch_light([(1.86, y + .6, z), (5.66, y + .6, z)], .007, (k, k * .97, k * 1.12)))
    o.append(tube("downpipe", [(-5.0, 3.6, 2.68), (-4.97, 3.75, 2.54), (-4.78, 4.12, 2.42), (-4.755, 4.20, 2.28), (-4.755, 4.20, .05)], .042, gutter, 8))
    o += roof(-5.16, 5.64, 3.32, 17.3, 2.75, ((-.35, 8.3, 4.36), (-.35, 12.8, 4.36)), (1.84, 3.94))
    return o


def front_door():
    """Dark timber door with a tall slot of frosted light, a lever on its plate; the lit hall behind it."""
    x0, x1, z = -.115, .640, FL
    leaf = mat("front-door", (1, 1, 1), 0.5, image=door_strokes((.118, .086, .078))); trim = mat("door-trim", (0.115, 0.095, 0.095), 0.5); steel_ = mat("door-pull", (0.17, 0.16, 0.165), 0.35, .3)
    for a, b in ((x0 - .06, x0), (x1, x1 + .06)):
        slab("door-jamb", a, b, B - .05, B + .1, z, z + 2.07, trim, .004)
    slab("door-head", x0 - .06, x1 + .06, B - .05, B + .1, z + 2.02, z + 2.07, trim, .004)
    slot = mat("door-lit", (0.16, 0.14, 0.12), 0.6, emit=(0.80, 0.66, 0.53), emit_strength=0.95)
    h = [slab("door-hardware", .535, .592, B - .018, B - .008, z + .86, z + 1.06, steel_, .004), tube("door-hardware", [(.563, B - .012, z + .985), (.563, B - .065, z + .985), (.470, B - .065, z + .980)], .010, steel_, 8),
         slab("door-hardware", .535, .592, B + .058, B + .068, z + .86, z + 1.06, steel_, .004), tube("door-hardware", [(.563, B + .06, z + .985), (.563, B + .115, z + .985), (.470, B + .115, z + .980)], .010, steel_, 8)]
    parts = [slab("door-leaf", x0 + .003, x1 - .003, B - .008, B + .056, z + .006, z + 2.02, leaf, .004), join(h, "door-hardware"),
             join([slab("door-light", .112, .192, B - .012, B - .006, z + .34, z + 1.74, slot), slab("door-light", .112, .192, B + .054, B + .060, z + .34, z + 1.74, slot)], "door-light")]
    movable(parts, "door-hallway", "hinge", (x0, B + .05, z), math.radians(92))
    wall = mat("hall-wall", (0.62, 0.55, 0.50), 0.9); board = mat("room-floor"); X0, X1, Y0, Y1, top = -.82, 1.30, B + .19, 8.6, 2.45
    hall = [quad("hall-back", [(X0, Y1, z), (X1, Y1, z), (X1, Y1, top), (X0, Y1, top)], wall), quad("hall-side", [(X1, Y1, z), (X1, Y0, z), (X1, Y0, top), (X1, Y1, top)], wall), quad("hall-side", [(X0, Y0, z), (X0, Y1, z), (X0, Y1, top), (X0, Y0, top)], wall),
            quad("hall-floor", [(X0, Y0, z), (X1, Y0, z), (X1, Y1, z), (X0, Y1, z)], board), quad("hall-ceiling", [(X0, Y1, top), (X1, Y1, top), (X1, Y0, top), (X0, Y0, top)], mat("room-ceiling")),
            quad("hall-front", [(X1, Y0 + .012, 2.38), (X0, Y0 + .012, 2.38), (X0, Y0 + .012, top), (X1, Y0 + .012, top)], wall), quad("hall-front", [(-.17, Y0 + .012, z), (X0, Y0 + .012, z), (X0, Y0 + .012, 2.38), (-.17, Y0 + .012, 2.38)], wall),
            quad("hall-front", [(X1, Y0 + .012, z), (.70, Y0 + .012, z), (.70, Y0 + .012, 2.38), (X1, Y0 + .012, 2.38)], wall)]
    hall += move(picture(.70, .90, print_strokes(500, 640, seed=66), .03, .03, seed=66), (.25, Y1 - .01, 1.75))
    shell(tag(hall, texel=.3))
    lit = [point("hall-light", (.25, 7.2, 2.2), (1.0, 0.86, 0.72), 34, .15)]
    way_out("hallway", ((x0 + x1) / 2, B, z), ((x0 + x1) / 2, 3.4), "door-hallway")
    return lit


def rooms():
    """What the windows show: the bedroom, and a slice of the sitting room."""
    wall = mat("room-wall", (1, 1, 1), 0.9, image=tex.plaster((0.62, 0.555, 0.505), 61, 0.10)); ceil = mat("room-ceiling", (0.64, 0.57, 0.51), 0.9)
    board = mat("room-floor", (1, 1, 1), 0.6, image=tex.planks((0.36, 0.29, 0.25), 6, 62)); line = mat("room-line", (0.30, 0.245, 0.215), 0.9)
    side, chest = mat("bed-timber", (0.150, 0.118, 0.106), 0.6), mat("chest-timber", (0.29, 0.225, 0.19), 0.6)
    o = []

    def room(x0, x1, y0, y1, z1):
        o.extend([quad("room-back", [(x0, y1, FL), (x1, y1, FL), (x1, y1, z1), (x0, y1, z1)], wall), quad("room-right", [(x1, y1, FL), (x1, y0, FL), (x1, y0, z1), (x1, y1, z1)], wall),
                  quad("room-left", [(x0, y0, FL), (x0, y1, FL), (x0, y1, z1), (x0, y0, z1)], wall), quad("room-floor", [(x0, y0, FL), (x1, y0, FL), (x1, y1, FL), (x0, y1, FL)], board),
                  quad("room-ceiling", [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], ceil)])
        w = .007                                            # the corners, inked
        edge = [slab("room-line", x0, x1, y1 - w, y1, z1 - w, z1, line), slab("room-line", x1 - w, x1, y0, y1, z1 - w, z1, line), slab("room-line", x1 - w, x1, y1 - w, y1, FL, z1, line)]
        for q in edge:
            q.visible_shadow = q.visible_diffuse = False
        o.extend(edge)
    room(-4.45, -.86, F + .20, 7.60, 2.43)
    o.extend(move(made_bed(1.40, 1.95, .80), (-2.11, 7.58, FL)))
    o.extend(move(picture(.82, .76, print_strokes(seed=63), .012, .028, seed=63), (-2.17, 7.60, 1.67)))
    o.extend(move(picture(.70, .70, print_strokes(640, 640, (.50, .42, .37), (.13, .11, .11), 64, .30), .02, .028, seed=64), (-.86, 6.25, 1.63), -90))
    o.append(slab("bedside", -1.24, -.90, 7.18, 7.56, FL, FL + .42, side, .008)); o.extend(move(table_lamp(.36, 9), (-1.10, 7.34, FL + .42)))
    o.append(slab("bedside", -3.24, -2.90, 7.18, 7.56, FL, FL + .42, side, .008)); o.extend(move(table_lamp(.36, 7), (-3.07, 7.34, FL + .42)))
    # the drawers against the right wall, with what stands on them
    x0, y0, y1, top = -1.27, 5.52, 6.26, FL + .60
    o += [slab("chest", x0, -.88, y0, y1, FL + .10, top, chest, .006), slab("chest-top", x0 - .02, -.87, y0 - .02, y1 + .02, top, top + .022, side, .004)]
    o += [slab("chest-leg", x, x + .035, y, y + .035, FL, FL + .10, side) for x in (x0, -.92) for y in (y0, y1 - .035)]
    for q in range(2):
        a, b = y0 + .02 + q * .365, y0 + .355 + q * .365
        for z0, z1 in ((FL + .115, FL + .33), (FL + .345, FL + .585)):
            o += [slab("chest-door", x0 - .010, x0, a, b, z0, z1, mat("chest-front", (0.335, 0.262, 0.222), 0.6), .003), slab("chest-knob", x0 - .025, x0 - .010, (a + b) / 2 - .02, (a + b) / 2 + .02, (z0 + z1) / 2 - .005, (z0 + z1) / 2 + .005, side)]
    o += [slab("books", -1.20, -.98, 6.02 + .01 * k, 6.24 - .012 * k, top + .022 + .028 * k, top + .048 + .028 * k, m, .002) for k, m in enumerate((side, mat("book-pale", (0.46, 0.38, 0.32), 0.8), side))]
    o += [lathe("vase", [(0, 0), (.055, 0), (.075, .06), (.05, .13), (.038, .16), (0, .16)], (-1.08, 5.78, top + .022), side, 14)]
    r = np.random.default_rng(5)
    for _ in range(12):
        a, q = r.random() * 6.283, .05 + .10 * r.random()
        o.append(tube("sprig", [(-1.08, 5.78, top + .17), (-1.08 + math.cos(a) * q * .5, 5.78 + math.sin(a) * q * .5, top + .27), (-1.08 + math.cos(a) * q, 5.78 + math.sin(a) * q, top + .28 + .08 * r.random())], .010, side, 5))
    drape(-4.07, -3.82, F + .27, FL, 2.43, 2, .025, 5); drape(-1.47, -1.13, F + .30, FL, 2.43, 4, .035, 6)
    room(1.34, 4.90, R + .22, 7.4, 2.43)
    o.extend(move(picture(.36, .48, print_strokes(480, 640, (.60, .52, .46), (.34, .28, .25), 65), .03, .02, seed=65), (4.90, 6.06, 1.72), -90))
    drape(1.80, 2.42, R + .42, FL, 2.43, 5, .03, 7); drape(4.00, 4.28, R + .32, FL, 2.43, 3, .03, 8)
    # a lamp with a dark shade before the curtain; a chair by the far wall
    x, y = 2.10, R + .27
    o += [lathe("lamp-stand", [(0, 0), (.06, 0), (.06, .02), (.009, .03), (.012, .55), (.035, .62), (.012, .72), (.009, 1.0), (0, 1.0)], (x, y, FL), side, 14), lathe("dark-shade", [(.062, .98), (.045, 1.12), (.044, 1.12), (.060, .98)], (x, y, FL), mat("room-shade", (0.33, 0.26, 0.225), 0.9, double=True), 18)]
    seat = mat("room-seat", (0.40, 0.32, 0.27), 0.9)
    o += [slab("chair", 4.45, 4.85, 5.75, 6.2, FL + .42, FL + .47, seat, .012), slab("chair-back", 4.45, 4.85, 6.17, 6.21, FL + .72, FL + .92, seat, .012)] + [slab("chair-leg", a, a + .03, b, b + .03, FL, FL + (.42 if b < 6 else .9), seat) for a in (4.46, 4.81) for b in (5.76, 6.17)]
    return o


def yard():
    """Drive, lawns, kerb, road, gate and fence, as the painter shows them."""
    rect = (-6.6, -3.7, .6, 5.1); cuts = (-5.45, -3.72, -2.0), (-2.0, -.35, 1.55)
    drive = mat("driveway", (1, 1, 1), 0.35, image=paving(rect, (), (), (0.275, 0.262, 0.284)), fx="wet", wet=0.95, wetblur=1.2, ripple=0.55, glints=0.55)
    mirror_only(drive)
    left = lambda y: np.interp(y, [-3.6, 2.2, 5], [-5.95, -6.25, -6.4]); right = lambda y: np.interp(y, [-3.6, 2.2, 3.55, 5], [-1.86, -1.02, -.80, -.80])
    a, b = kerb(-5.95), kerb(-1.86)
    pts = [(-5.95, a), (-1.86, b), (-1.02, 2.2), (-.80, 3.55), (-.80, F + .02), (L0 + .02, F + .02), (L0 + .02, 4.97), (-6.4, 4.97), (-6.25, 2.2)]
    mesh_obj("driveway", [(x, y, 0) for x, y in pts], [tuple(range(len(pts)))], drive, [((x - rect[0]) / (rect[2] - rect[0]), (y - rect[1]) / (rect[3] - rect[1])) for x, y in pts])
    lawn("lawn-right", [(-1.86, b), (9.0, kerb(9)), (9.0, F + .7), (-.80, F + .7), (-.80, 3.55), (-1.02, 2.2)], 13500, eye, GREEN, TIP, 3, .034, bare=((1.88, -1.28, .06),))
    lawn("lawn-left", [(-W / 2, kerb(-9)), (-5.95, a), (-6.25, 2.2), (-6.4, 4.97), (-W / 2, 4.97)], 6000, eye, GREEN, TIP, 4, .034)
    lip = mat("kerb-line", (0.40, 0.385, 0.40), 0.7)
    edge = []
    for p, q in (((-6.235, 2.2), (-5.935, a)), ((-1.035, 2.2), (-1.875, b)), ((-.815, 3.55), (-1.035, 2.2))):
        d = np.array(q) - np.array(p); n = np.array((-d[1], d[0])) / np.linalg.norm(d) * .007
        edge.append(quad("drive-edge", [(p[0] - n[0], p[1] - n[1], .013), (q[0] - n[0], q[1] - n[1], .013), (q[0] + n[0], q[1] + n[1], .013), (p[0] + n[0], p[1] + n[1], .013)], lip))
    # joints: a dark cut with a pale lip, laid over the mirrored windows
    cut, pale = matt(mat("drive-cut", (0.055, 0.052, 0.062), 0.8)), matt(mat("drive-joint", (0.47, 0.435, 0.435), 0.8))
    for y in cuts[1]:
        for m, y0, y1 in ((cut, y - .012, y), (pale, y, y + .008)):
            edge.append(quad("drive-joint", [(left(y), y0, .004), (right(y), y0, .004), (right(y), y1, .004), (left(y), y1, .004)], m))
    for x in cuts[0]:
        y0 = kerb(x)
        for m, x0, x1 in ((cut, x - .010, x), (pale, x, x + .007)):
            edge.append(quad("drive-joint", [(x0, y0, .0035), (x1, y0, .0035), (x1, F - .02, .0035), (x0, F - .02, .0035)], m))
    drawn(edge)
    kerbs()
    slab("lamp-foot", 1.80, 1.96, -1.36, -1.20, .0, .022, mat("kerb-pad", (0.26, 0.25, 0.26), 0.8), .004)
    # side gate, hung on its left post, and the fence that goes on from it
    gate = mat("gate", (1, 1, 1), 0.7, image=board_strokes((0.225, 0.208, 0.210), 9, 76, dark=.25, lip=1.6), scale=(1 / 1.6, 1 / 1.35)); post = mat("gate-post", (0.17, 0.16, 0.175), 0.6)
    leaf = [slab("gate", -6.10, -4.86, 4.95, 4.99, .04, 1.70, gate), slab("gate-cap", -6.11, -4.85, 4.93, 5.01, 1.70, 1.73, post, .004), slab("gate-latch", -4.96, -4.90, 4.925, 4.95, .98, 1.10, post, .004)]
    movable(leaf, "gate-side", "hinge", (-6.10, 4.97, 0), math.radians(80))
    for x in (-6.17, -4.80):
        slab("gate-post", x - .05, x + .05, 4.90, 5.02, 0, 1.76, post, .006)
    slab("gate", -9.2, -6.22, 4.95, 4.99, .04, 1.68, gate)
    # paling fence down the right side
    paling = mat("paling", (1, 1, 1), 0.8, image=board_strokes((0.215, 0.195, 0.198), 9, 77, across=True, dark=.25, lip=1.7), scale=(1 / 1.45, 1 / 1.4))
    a, b = np.array((7.95, -2.2)), np.array((6.35, 6.6)); d = b - a; L = float(np.linalg.norm(d)); turn = math.degrees(math.atan2(-d[1], -d[0]))
    fence = [slab("fence", 0, L, 0, .03, 0, 1.31, paling), slab("fence-cap", 0, L, -.02, .05, 1.30, 1.335, post, .004)] + [slab("fence-post", x - .045, x + .045, -.05, .0, 0, 1.36, post, .005) for x in (.05, 2.3, 4.6, 6.9, L - .05)]
    vista(move(fence, (b[0], b[1], 0), turn))


def kerbs():
    """The near kerb, a worn pale nose over a wet gutter, and the road: crisp before the painter, plain further along."""
    wet = dict(fx="wet", wetblur=1.6, ripple=0.8)
    top = mat("kerb", (1, 1, 1), 0.5, image=tex.concrete((0.50, 0.475, 0.49), 74, 1024, 0.6), scale=(1 / 2.4, 1 / 2.4), wet=0.45, glints=0.4, **wet); face = mat("kerb-face", (0.22, 0.21, 0.225), 0.6)
    pan = mat("kerb-gutter", (1, 1, 1), 0.5, image=tex.concrete((0.36, 0.342, 0.365), 73, 1024, 0.5), scale=(1 / 2.4, 1 / 2.4), wet=0.85, glints=0.6, **wet)
    road = mat("road", (1, 1, 1), 0.35, image=tex.concrete((0.19, 0.188, 0.232), 75, 2048, 0.6), scale=(1 / 6, 1 / 6), wet=.88, glints=1.0, **wet)
    for m in (top, pan, road):
        mirror_only(m)
    drop = lambda q: ((0, .006), (.21, .004), (.25, -.020), (.46, -.026))[q]
    for x0, x1, near in ((-60, -9, False), (-9, 9, True), (9, 60, False)):
        o = []
        for q, m in ((0, top), (1, face), (2, pan)):
            (a, za), (b, zb) = drop(q), drop(q + 1)
            o.append(quad("kerb", [(x0, kerb(x0, b), zb), (x1, kerb(x1, b), zb), (x1, kerb(x1, a), za), (x0, kerb(x0, a), za)], m))
        o.append(quad("road", [(x0, FAR + .25, -.028), (x1, FAR + .25, -.028), (x1, kerb(x1, .46), -.028), (x0, kerb(x0, .46), -.028)], road))
        vista(o if near else own_paint(tag(o, light="vertex")))
    line, dark, shine = (matt(mat(n, c, 0.7)) for n, c in (("kerb-nose", (0.43, 0.405, 0.42)), ("kerb-cut", (0.085, 0.080, 0.092)), ("kerb-shine", (0.36, 0.345, 0.375))))
    o = []
    for back, z, w, m in ((.003, .008, .006, dark), (.200, .007, .007, line), (.232, -.006, .007, dark), (.300, -.019, .005, shine), (.462, -.023, .007, dark)):
        o.append(quad("kerb-line", [(-9, kerb(-9, back + w), z), (9, kerb(9, back + w), z), (9, kerb(9, back - w), z), (-9, kerb(-9, back - w), z)], m))
    for x in np.arange(-8.35, 9, 1.55):
        o.append(quad("kerb-joint", [(x - .006, kerb(x, .205), .008), (x + .006, kerb(x, .205), .008), (x + .006, kerb(x), .010), (x - .006, kerb(x), .010)], dark))
        o.append(quad("kerb-joint", [(x - .006, kerb(x, .46), -.022), (x + .006, kerb(x, .46), -.022), (x + .006, kerb(x, .25), -.016), (x - .006, kerb(x, .25), -.016)], dark))
    vista(drawn(o))


def street():
    """The rest of the world: across the road and on either side, for whoever turns round."""
    grass = mat("far-grass", (1, 1, 1), 0.95, image=turf_strokes(GREEN))
    path = mat("street-path", (0.215, 0.210, 0.232), 0.8); stone = mat("street-kerb", (0.27, 0.262, 0.285), 0.7)
    for x0, x1 in ((-75, -9), (9, 75)):
        n = 12; X = np.linspace(x0, x1, n + 1)
        o = mesh_obj("far-grass", [(x, y, -.004) for x in X for y in (kerb(x), 5.0)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(n)], grass, [(x / 2.2, y / 2.2) for x in X for y in (kerb(x), 5.0)])
        vista([tag(o, light="vertex")])
    ground("far-grass", -75, 75, 4.9, 75, grass, -.03, 4.0, 1 / 2.2); ground("far-grass", -75, 75, -75, FAR - 2.6, grass, -.02, 4.0, 1 / 2.2); ground("far-grass", -75, 75, FAR - 1.25, FAR, grass, -.02, 3.0, 1 / 2.2)
    o = [slab("street-kerb", -75, 75, FAR, FAR + .16, -.06, .0, stone), slab("street-kerb", -75, 75, FAR + .16, FAR + .30, -.06, -.045, stone), slab("street-path", -75, 75, FAR - 2.6, FAR - 1.25, -.03, .0, path)]
    # drives over the way
    for x in (-15.2, 1.2, 17.6):
        o.append(slab("street-path", x - 1.5, x + 1.5, FAR - 7.0, FAR + .16, -.05, .008, path))
    vista(tag(o, light="vertex"))
    far_house(-22.5, -11.0, -27, -18.4, 1, 4); far_house(-6.0, 5.5, -26, -18.4, 1, 1); far_house(10.5, 22.0, -27, -18.4, 1, 6)
    far_house(-24, -12.2, 5.2, 14, -1, 2); far_house(27.5, 39, 6, 15, -1, 3); far_house(-41, -29, 6, 15, -1, 8); far_house(-40, -28.5, -27, -18.4, 1, 9); far_house(27, 38.5, -27, -18.4, 1, 7)
    for x in (-25.6, -8.6, 8.0, 24.8):
        paling_fence((x, -18.6), (x, -34))
    paling_fence((-9.2, 4.97), (-9.2, -1.6)); paling_fence((-9.2, 30), (-9.2, 5.0)); paling_fence((-45, 24), (45, 24)); paling_fence((-45, -34), (45, -34))
    for x, y, h, seed in ((-9.8, -13.9, 5.2, 1), (6.9, -14.2, 4.6, 2), (23.4, -14.0, 5.6, 3), (-26, -14.0, 5.0, 1), (-13.5, 1.6, 4.4, 2), (-24.5, .4, 5.4, 3), (14, .8, 4.2, 1), (26, 1.0, 5.4, 2)):
        standing_tree(x, y, h, seed, (-2, -4))
    for x, y, h, seed in ((-15, -31, 8, 2), (2, -32, 9, 3), (14, -31, 8, 1), (-18, 20, 8, 3), (-32, 19, 7, 2)):
        standing_tree(x, y, h, seed, (-2, -4))
    for x, y, turn, watts in ((-20.0, FAR - .6, 90, 420), (13.0, FAR - .6, 90, 420)):
        lamp = move(street_lamp(4.2, .7, watts, (1.0, 0.86, 0.68)), (x, y, 0), -turn)
        own_paint(tag([q for q in lamp if q.type == "MESH"], light="vertex")); halo((x, y + .7, 4.12), 1.1, "#e0b48c", .30)


def neighbours():
    """Next door's low roof over the fence."""
    wall = matt(mat("next-wall", (1, 1, 1), 0.9, image=ledge_strokes((0.138, 0.132, 0.150), 9, vary=.2, ink=.6), scale=(1 / 2.2, 1 / 1.9)))
    trim, dark = matt(mat("next-trim", (0.165, 0.160, 0.185), 0.7)), matt(mat("next-dark", (0.075, 0.074, 0.090), 0.4))
    x, y = 10.3, 7.5
    o = [slab("next-body", x, x + 13, y, y + 10, 0, 2.42, wall), slab("next-fascia", x - .5, x + 13.5, y - .5, y + 10.5, 2.42, 2.58, trim)]
    a, b = np.array((x + 7.4, y + 5.0, 4.35)), np.array((x + 8.3, y + 5.0, 4.35)); q = [np.array(p) for p in ((x - .52, y - .52, 2.58), (x + 13.5, y - .52, 2.58), (x + 13.5, y + 10.5, 2.58), (x - .52, y + 10.5, 2.58))]
    for k, c in enumerate(([q[0], q[1], b, a], [q[3], q[0], a], [q[1], q[2], b], [q[2], q[3], a, b])):
        o.append(tiled(c, .42, .05, k))
    for p, t in ((q[0], a), (q[1], b), (q[2], b), (q[3], a), (a, b)):
        o.append(caps(p + (0, 0, .05), t + (0, 0, .07), .055, .5, "next-cap", .42))
    panes = []
    for a, k in ((1.20, None), (3.15, .20), (4.72, .07)):
        o.append(slab("next-window", x + a - .06, x + a + .80, y - .02, y + .02, 1.50, 2.14, dark))
        if k:
            panes.append(tag(slab("next-lit", x + a, x + a + .70, y - .03, y, 1.56, 2.08, glow(f"next-lit{k}", (0.80, 0.64, 0.52), k)), light="none"))
    return drawn(o) + panes


eye = Eye(HERO)


def trees():
    """The trees of the skyline, where the painter has them."""
    far_tree(eye, (-190, 40, 200, 450), [(30, 130, 62, 44), (78, 118, 40, 34), (112, 150, 44, 30), (128, 182, 38, 22), (22, 190, 50, 40), (70, 200, 46, 34), (100, 232, 40, 22), (-60, 150, 90, 70), (-120, 220, 70, 60), (45, 262, 40, 22), (8, 262, 36, 26)],
             (.120, .122, .148), (.20, .20, .235), 3, 40, (((38, 450, 13), (44, 300, 10), (40, 210, 7), (30, 130, 3)), ((44, 300, 7), (78, 220, 5), (104, 160, 3)), ((42, 330, 6), (90, 258, 4), (124, 196, 2)), ((40, 250, 5), (8, 190, 3), (-10, 140, 2))), 3.6, density=1.0, gaps=.30, soft=.7)
    far_tree(eye, (800, 165, 955, 430), [(872, 212, 34, 28), (842, 222, 22, 18), (902, 224, 26, 22), (872, 238, 46, 18), (920, 240, 20, 14)], (.200, .198, .236), (.262, .258, .300), 4, 56, (((873, 430, 8), (872, 240, 5), (868, 205, 2)), ((872, 250, 4), (898, 218, 2))), 2.8, density=.9, gaps=.25, soft=1.0)
    far_tree(eye, (925, 172, 1090, 435), [(985, 212, 30, 24), (1018, 224, 30, 24), (962, 232, 26, 22), (1040, 250, 30, 20), (995, 250, 48, 24), (1012, 278, 40, 18), (960, 262, 22, 16)], (.128, .127, .156), (.215, .213, .250), 5, 46, (((1002, 435, 9), (1000, 270, 6), (990, 215, 2)), ((1000, 280, 5), (1030, 240, 2)), ((1000, 285, 4), (962, 240, 2))), 3.2, density=1.0, gaps=.28, soft=.7)
    far_tree(eye, (1080, 245, 1200, 428), [(1145, 276, 20, 16), (1110, 284, 24, 12), (1172, 288, 20, 12)], (.205, .202, .240), (.25, .247, .288), 6, 60, (((1146, 428, 6), (1145, 280, 2)),), 2.6, density=.9, gaps=.25, soft=1.0)
    far_tree(eye, (1175, 185, 1460, 445), [(1240, 232, 32, 24), (1278, 218, 40, 26), (1225, 262, 28, 20), (1262, 262, 44, 24), (1300, 250, 50, 40), (1236, 296, 28, 16), (1280, 300, 40, 20), (1360, 240, 60, 50), (1400, 290, 50, 40)],
             (.125, .123, .148), (.195, .191, .220), 7, 34, (((1259, 445, 9), (1256, 330, 6), (1244, 240, 2)), ((1256, 340, 6), (1282, 290, 4), (1300, 230, 2)), ((1256, 335, 4), (1226, 285, 2))), 3.6, density=1.0, gaps=.30, soft=.7)


def lights():
    """The rooms, the porch, the garden lamps, a breath of blue from the sky."""
    warm = (1.0, 0.885, 0.775)
    lit = [area("bedroom", (-2.5, 5.9, 2.38), (-2.5, 5.9, 0), warm, 58, (2.8, 2.6)), point("bedroom-fill", (-2.9, 5.3, 1.15), warm, 165, .5), area("sitting", (3.0, 6.0, 2.38), (3.0, 6.0, 0), warm, 170, (2.4, 1.8)), point("sitting-fill", (2.6, 5.6, 1.5), warm, 105, .4),
           point("bedside-glow", (-1.12, 7.15, 1.12), (1.0, 0.84, 0.68), 5, .10), spot("porch-lamp", (.29, 4.42, 2.58), (.42, 5.1, .3), (1.0, 0.84, 0.70), 330, 140, .8, .05), point("porch-fill", (.75, 4.35, .95), (1.0, 0.82, 0.68), 7, .25), area("porch-wash", (.5, 4.75, 2.0), (.5, 4.85, 3), (1.0, 0.84, 0.70), 5, (1.4, .4)), area("window-spill", (-2.6, F - .1, 1.4), (-2.6, 0, .2), (1.0, 0.84, 0.70), 3, (2.6, 1.9)),
           spot("bed-lamp", (3.7, 1.9, 1.3), (3.8, 3.2, .1), (1.0, 0.86, 0.66), 420, 60, .9, .08), spot("bed-lamp", (1.7, 1.9, 1.3), (1.6, 3.1, .1), (1.0, 0.86, 0.66), 300, 60, .9, .08), point("tree-lamp", (4.3, 3.0, .35), (1.0, 0.86, 0.66), 14, .1),
           spot("lawn-pool", (1.35, -1.32, 3.0), (2.15, -.95, 0), (1.0, 0.86, 0.68), 3900, 50, 1.0, .035), spot("lawn-pool", (1.35, -1.32, 3.0), (1.9, -1.0, 0), (1.0, 0.87, 0.70), 900, 80, 1.0, .035), spot("fence-wash", (2.6, -1.0, 3.2), (7.3, .6, .5), (1.0, 0.80, 0.60), 700, 44, 1.0, .1),
           area("soffit-wash", (-1.7, 3.70, 2.10), (-1.7, 3.70, 3), (1.0, 0.84, 0.70), 4.2, (5.6, .3)), area("soffit-wash", (3.4, 4.32, 2.15), (3.4, 4.32, 3), (1.0, 0.84, 0.70), 1.8, (3.4, .3)),
           point("side-glow", (-5.0, 10.2, 2.0), (1.0, 0.76, 0.56), 4, .2), point("side-glow", (R0 + .5, 9.0, 1.7), (1.0, 0.76, 0.56), 7, .2)]
    area("sky", (-3, -5, 9), (0, 2, 0), (0.66, 0.67, 0.86), 150, (12, 8))
    return lit


def rain():
    """What the painter drew of it that keeps still: strokes against the sky, drops bursting on edges and wet ground."""
    rain_drum(HERO[0][:2])
    halo((1.33, -1.28, 3.36), 1.15, "#e0b48c", .34)                                                 # the street light in it
    for turn in (-32, 58):
        lamp_in_rain(1.25, 1.35, (1.32, -1.30, 3.38), turn, power=.36)
    r = np.random.default_rng(17)
    line = lambda a, b, n: np.array(a) + (np.array(b) - np.array(a)) * r.random((n, 1)) + r.normal(0, .012, (n, 3))
    splashes(np.concatenate([line((-5.2, 3.27, 2.78), (1.86, 3.27, 2.78), 90), line((1.86, 3.87, 2.78), (5.64, 3.87, 2.78), 50), line((-5.16, 3.3, 2.85), (-.35, 8.3, 4.47), 90), line((5.64, 3.92, 2.85), (-.35, 8.3, 4.47), 120)]), eye, .0062, (.62, .60, .70), .22, 4)
    on = np.stack([r.uniform(-6.0, -.9, 420), kerb(-3) + r.random(420) ** 1.3 * 7.2, np.full(420, .006)], 1)
    splashes(on, eye, .0045, (.56, .53, .55), .30, 5, 2.6)
    splashes(np.stack([r.uniform(-6.5, 3.5, 260), r.uniform(-5.9, -4.1, 260), np.full(260, -.018)], 1), eye, .0040, (.52, .52, .60), .26, 6, 2.6)
    on = np.stack([r.uniform(-6.0, -.9, 2400), kerb(-3) + r.random(2400) ** 1.4 * 7.2, np.full(2400, .005)], 1)      # level ripples, pale and dark
    splashes(on[:1500], eye, .0024, (.50, .455, .44), .20, 7, 9); splashes(on[1500:], eye, .0032, (.055, .052, .062), .30, 8, 9)
    on = np.stack([r.uniform(-4.5, 4.0, 700), r.uniform(-7.0, -4.0, 700), np.full(700, -.02)], 1)
    splashes(on[:380], eye, .0022, (.36, .35, .42), .20, 9, 9); splashes(on[380:], eye, .0026, (.05, .05, .062), .30, 10, 9)
    patch(eye, (262, 515, 560, 640), (1.0, .80, .66), .20, (.3, .35, .3, .75), .35, z=.006)      # the window's glow on the wet concrete
    for x, y, q in ((1132, 704, 1.0), (1134, 672, .8), (1131, 642, .45)):                          # the street light in the wet road
        glint(eye, x, y, 1.0 * q, .34 * q, strength=2.0)


def life():
    """Where people stand, what they can use, and the ways on from here."""
    someone("drive", (-2.95, .5, 0), (-6.5, -6), "stand", ("driveway", "arriving", "outside", "walking", "rain"))
    someone("porch", (.42, 4.50, FL), (-3.0, -3), "stand", ("front door", "porch", "waiting", "leaving", "coming home"))
    someone("kerb", (-.4, -2.4, .018), (-6, -5), "stand", ("street", "lamp", "looking up", "walking"))
    way_out("out", (-3.9, -3.15, 0), (-3.4, 1.0))
    usable("lamp", (.29, 4.42, SOF), (.29, 4.6), name="porch-light")
    usable("sit", (-.35, 3.86, .205), (-.7, 1.0), name="porch-step")
    post, tin = mat("letterbox-post", (0.13, 0.12, 0.13), 0.7), mat("letterbox", (0.20, 0.19, 0.205), 0.5)
    x, y = -7.75, -2.95
    slab("letterbox-post", x - .04, x + .04, y - .04, y + .04, 0, .92, post, .005); slab("letterbox", x - .12, x + .12, y - .17, y + .17, .92, 1.16, tin, .012); slab("letterbox-slot", x - .09, x + .09, y - .176, y - .168, 1.06, 1.08, post)
    usable("mail", (x, y - .17, 1.05), (x, y - .9))
    x, y = R0, 5.5
    tube("tap-pipe", [(x + .03, y, .03), (x + .03, y, .62), (x + .06, y, .66), (x + .13, y, .66), (x + .14, y, .60)], .013, brass(), 8)
    movable([tube("tap-lever", [(x + .08, y - .04, .705), (x + .08, y + .04, .705)], .008, brass(), 8)], "tap-garden", "hinge", (x + .08, y, .70), math.radians(80))
    usable("tap", (x + .1, y, .66), (x + .9, y), "tap-garden")
    usable("gate", (-4.93, 4.93, 1.04), (-5.4, 4.0), "gate-side")


def build():
    ambient((0.40, 0.41, 0.445), 1.0)
    shell(house()); shell(rooms())
    lit = front_door() + lights()
    yard(); street(); trees(); neighbours(); rain(); life()
    bed(eye); tree(eye); drive_plant(eye)
    move(street_lamp(arm=.56, watts=700, color=(1.0, 0.86, 0.68)), (1.88, -1.28, 0))
    dome(HERO[0][:2])
    for o in lit:
        o["nolight"] = 1
    glow_ = glow("downlight", (1.0, 0.86, 0.68), 4.0)
    shell([lathe("downlight", [(0, 0), (.045, 0), (.045, .01), (0, .01)], (.29, 4.42, SOF), glow_, 16)] + [lathe("downlight", [(0, 0), (.034, 0), (.034, .01), (0, .01)], (x, y, 2.418), glow_, 14) for x, y in ((-2.73, 5.46), (-1.415, 6.30))])
    for x, y in ((-2.73, 5.46), (-1.415, 6.30)):
        halo((x, y, 2.40), .34, "#ffd9a8", .28)
    hero(*HERO)
    fall = {"size": [34, 9, 30], "at": [0, 0, 3], "count": 15000, "opacity": 0.11, "length": 0.24, "slant": 0.22, "thick": 0.5, "clear": 2.0}
    drops = {"size": [34, 7, 28], "at": [0, 0, 2], "count": 9000, "opacity": 0.34, "length": 0.012, "slant": 0.0, "thick": 0.8, "clear": 3.0}
    return {"rain": [fall, drops], "waterLevel": 0.0, "probe": [-2.5, 1.4, 0], "look": {"ink": 0.5, "bloom": 0.42, "brush": 0.25}, "key": {"power": 1.6}, "limits": {"yaw": 0.6}}
