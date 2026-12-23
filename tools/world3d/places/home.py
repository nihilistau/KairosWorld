"""The front of the house on a wet night: warm windows, a mirror of a driveway, one street light."""

from kw3d import plants as P
from kw3d import tex
from kw3d.core import *
from kw3d.core import glow as halo      # in the air; props.glow is a material
from kw3d.fixtures import *
from kw3d.garden import glint, ground
from kw3d.outlook import Eye, card
from kw3d.props import *

W, D = 18.0, 8.0
HERO = ((-7.2272, -7.5853, 0.9488), (-6.7, -6.7355, 0.9488), 32.33224, (0.0, 0.0439364))
F, R, B = 4.0, 4.61, 5.2              # the front wall, the set-back wall to its right, the back of the porch
L0, R0 = -4.70, 5.15                  # the house from side to side
FL, SOF = 0.306, 2.64                 # floor and soffit
KERB = -3.62


def shell(parts):
    """The house body: hidden when the overview opens the roofs."""
    return tag(parts, part="shell")


def vista(parts):
    return tag([o for o in parts if o], part="vista")


def quad(name, pts, material, uv=None):
    return mesh_obj(name, pts, [(0, 1, 2, 3)], material, uv)


def house():
    """Walls, porch, windows, eaves and roof."""
    brick = mat("brick-dark", (1, 1, 1), 0.85, image=bricks((0.172, 0.178, 0.208), (0.47, 0.465, 0.50), size=2048, gap=22), scale=(1 / .74, 1 / .62))
    stone = mat("ledge-stone", (1, 1, 1), 0.85, image=ledge_stone((0.40, 0.355, 0.325), size=2048, ny=32, long=2.6, vary=.34), scale=(1 / 1.6, 1 / 1.0))
    band = mat("band", (1, 1, 1), 0.7, image=boards_level((0.27, 0.245, 0.24), 4, 11), scale=(1 / 1.8, 1 / .44))
    clad = mat("cladding", (1, 1, 1), 0.6, image=boards_level((0.225, 0.128, 0.114), 9, 12, gap=2.4), scale=(1 / 1.8, 1 / 1.05))
    sill = mat("sill", (0.31, 0.29, 0.30), 0.7)
    soffit = mat("soffit", (0.52, 0.46, 0.41), 0.8)
    gutter = mat("gutter", (0.185, 0.18, 0.205), 0.45, 0.1)
    frame = mat("window-frame", (0.085, 0.080, 0.088), 0.45)
    o = []
    s = lambda name, x0, x1, y0, y1, z0, z1, m, b=0.0: o.append(slab(name, x0, x1, y0, y1, z0, z1, m, b))

    # the bay with the big window
    s("pier-left", L0, -4.07, F, F + .24, 0, 2.42, brick); s("under-window", -4.07, -1.17, F, F + .24, 0, .25, brick); s("pier-right", -1.17, -.84, F, F + .24, 0, SOF, brick); s("porch-left", -.855, -.84, F + .24, B, 0, SOF, brick)
    s("band", L0 - .005, -1.17, F - .006, F + .24, 2.42, SOF, band)
    s("window-ledge", -4.10, -1.10, F - .06, F + .20, .235, .31, sill, .006)
    o.extend(move(window(2.80, 2.13, 2, frame=.042, depth=.10, material=frame, mull=.038, glass=False, split=[.445]), (-2.62, F + .08, .30)))
    # the porch: steps, lit stone, the front door, its pillar
    s("porch-floor", -.84, 1.70, F - .02, B + .2, .10, FL, sill, .006); s("step-1", -1.02, 1.02, 3.52, F, 0, .10, sill, .006); s("step-2", -.88, .98, 3.78, F, .10, .205, sill, .006)
    o.extend(catch_light([(-1.02, 3.515, .10), (1.02, 3.515, .10)], .006, (0.62, 0.55, 0.50))); o.extend(catch_light([(-.88, 3.775, .205), (.98, 3.775, .205)], .006, (0.70, 0.60, 0.53))); o.extend(catch_light([(-.84, F - .025, FL), (.66, F - .025, FL)], .006, (0.80, 0.68, 0.58)))
    s("porch-wall", -.84, -.17, B, B + .2, FL, SOF, stone); s("porch-wall", .75, 1.42, B, B + .2, FL, SOF, stone); s("porch-over", -.17, .75, B, B + .2, 2.38, SOF, stone)
    s("porch-side", 1.30, 1.42, R, B, 0, SOF, stone)
    s("pillar", .66, 1.265, F, F + .16, FL - .3, SOF, brick)
    o.extend(front_door(.92, 2.07, (-.17 + .75) / 2, B, FL))
    # the set-back wall: two narrow windows either side of dark red boards
    s("wall-stone", 4.05, R0, R, R + .24, 0, SOF, stone); s("under", 1.30, 4.05, R, R + .24, 0, .46, stone)
    s("cladding", 2.21, 3.19, R - .03, R + .24, .40, 2.40, clad); s("band", 1.30, 4.05, R - .012, R + .24, 2.40, SOF, band)
    for a, b in ((1.42, 2.21), (3.19, 4.05)):
        o.extend(move(window(b - a, 1.94, 1, frame=.045, depth=.10, material=frame, glass=False), ((a + b) / 2, R + .06, .46)))
        s("transom", a, b, R + .02, R + .10, .93, .985, frame)
    # the sides and back, with the side windows over the gate
    holes = [(5.66, 6.50), (9.60, 10.9), (12.6, 13.6)]
    y = F + .24
    for a, b in holes + [(16.9, None)]:
        s("side", L0, L0 + .24, y, a, 0, SOF, brick)
        if b:
            s("side", L0, L0 + .24, a, b, 0, 1.30, brick); s("side", L0, L0 + .24, a, b, 2.34, SOF, brick)
            o.append(quad("side-window", [(L0 + .10, b, 1.30), (L0 + .10, a, 1.30), (L0 + .10, a, 2.34), (L0 + .10, b, 2.34)], glow("side-lit", (0.86, 0.62, 0.42), 0.62)))
            for q in (a + .02, (a + b) / 2, b - .02):
                s("side-frame", L0 + .04, L0 + .10, q - .02, q + .02, 1.30, 2.34, frame)
            y = b
    s("side-right", R0 - .24, R0, R + .24, 16.9, 0, SOF, stone); s("back", L0, R0, 16.7, 16.9, 0, SOF, brick)
    # eaves
    e = 2.655
    for pts in ([(-5.10, 17.2, e), (L0 + .2, 17.2, e), (L0 + .2, 3.42, e), (-5.10, 3.42, e)], [(L0 + .2, F + .1, e), (1.82, F + .1, e), (1.82, 3.42, e), (L0 + .2, 3.42, e)], [(-.9, B + .1, e), (1.5, B + .1, e), (1.5, F, e), (-.9, F, e)],
                [(1.30, R + .1, e), (5.55, R + .1, e), (5.55, 4.0, e), (1.30, 4.0, e)], [(R0 - .1, 17.2, e), (5.55, 17.2, e), (5.55, R, e), (R0 - .1, R, e)]):
        o.append(quad("soffit", pts, soffit))
    for a in ((-5.18, 1.86, 3.34, 3.42), (1.80, 1.86, 3.34, 4.02), (1.80, 5.62, 3.94, 4.02), (-5.18, -5.10, 3.34, 17.2), (5.54, 5.62, 3.94, 17.2)):
        s("fascia", *a, 2.665, 2.80, gutter, .006)
        grow = [a[0] - .045 * (a[0] < -5), a[1] + .045 * (a[1] > 5.6), a[2] - .045, a[3]]
        s("gutter", *grow, 2.775, 2.86, gutter, .02)
    o.extend(catch_light([(-5.22, 3.29, 2.862), (1.86, 3.29, 2.862)], .008, (0.40, 0.39, 0.45)))
    o.append(tube("downpipe", [(-5.0, 3.6, 2.70), (-4.97, 3.75, 2.56), (-4.78, 4.12, 2.44), (-4.755, 4.20, 2.30), (-4.755, 4.20, .05)], .042, gutter, 8))
    tiles_ = mat("roof-tiles", (1, 1, 1), 0.55, image=roof_tiles((0.100, 0.113, 0.155)))
    o += hip_roof(-5.20, 5.64, 3.32, 17.3, 2.85, ((-.35, 8.3, 4.52), (-.35, 12.8, 4.52)), tiles_, mat("roof-cap", (0.25, 0.25, 0.30), 0.5), [(1.84, 3.94)])
    return o


def front_door(w, h, x, y, z):
    """Dark red timber door with a tall slot of frosted light and a long pull."""
    leaf = mat("front-door", (1, 1, 1), 0.5, image=tex.wood((0.165, 0.118, 0.102), 0.6, 51, 1024, 8))
    trim = mat("door-trim", (0.12, 0.10, 0.10), 0.5)
    o = [slab("door-leaf", x - w / 2 + .05, x + w / 2 - .05, y - .01, y + .05, z, z + h - .05, leaf, .004)]
    for a, b in ((x - w / 2 - .01, x - w / 2 + .05), (x + w / 2 - .05, x + w / 2 + .01)):
        o.append(slab("door-jamb", a, b, y - .05, y + .1, z, z + h, trim, .004))
    o.append(slab("door-head", x - w / 2 - .01, x + w / 2 + .01, y - .05, y + .1, z + h - .05, z + h, trim, .004))
    o.append(slab("door-light", x - .20, x - .105, y - .016, y, z + .32, z + 1.73, mat("door-lit", (0.16, 0.14, 0.12), 0.6, emit=(0.80, 0.66, 0.53), emit_strength=0.55)))
    steel_ = mat("door-pull", (0.42, 0.40, 0.40), 0.35)
    o += [tube("door-pull", [(x + .30, y - .06, z + .88), (x + .30, y - .06, z + 1.14)], .011, steel_, 8), tube("door-lever", [(x + .30, y - .01, z + .98), (x + .30, y - .06, z + .98), (x + .20, y - .06, z + .98)], .009, steel_, 8)]
    return o


def rooms():
    """What the windows show: the bedroom, and a slice of the sitting room."""
    wall = mat("room-wall", (1, 1, 1), 0.9, image=tex.plaster((0.62, 0.555, 0.505), 61, 0.10)); ceil = mat("room-ceiling", (0.64, 0.57, 0.51), 0.9)
    board = mat("room-floor", (1, 1, 1), 0.6, image=tex.planks((0.36, 0.29, 0.25), 6, 62))
    drape = mat("room-curtain", (0.80, 0.72, 0.65), 0.95, emit=(0.80, 0.64, 0.50), emit_strength=0.30, double=True)
    o = []

    def room(x0, x1, y0, y1, z1):
        o.extend([quad("room-back", [(x0, y1, FL), (x1, y1, FL), (x1, y1, z1), (x0, y1, z1)], wall), quad("room-right", [(x1, y1, FL), (x1, y0, FL), (x1, y0, z1), (x1, y1, z1)], wall),
                  quad("room-left", [(x0, y0, FL), (x0, y1, FL), (x0, y1, z1), (x0, y0, z1)], wall), quad("room-floor", [(x0, y0, FL), (x1, y0, FL), (x1, y1, FL), (x0, y1, FL)], board),
                  quad("room-ceiling", [(x0, y1, z1), (x1, y1, z1), (x1, y0, z1), (x0, y0, z1)], ceil)])
    room(-4.45, -.86, F + .20, 7.60, 2.43)
    o.extend(move(plain_bed(1.50, 1.70, .82), (-2.05, 7.58, FL)))
    o.extend(move(picture(.86, .80, treeline(640, 590, seed=63), .015, .03, seed=63), (-2.17, 7.60, 1.67)))
    o.extend(move(picture(.62, .74, treeline(512, 640, (.62, .58, .55), seed=64), .03, .03, seed=64), (-.86, 6.20, 1.62), -90))
    side = mat("bed-timber", (0.150, 0.118, 0.106), 0.6)
    o.append(slab("bedside", -1.24, -.90, 7.18, 7.56, FL, FL + .42, side, .008)); o.extend(move(table_lamp(.36, 9), (-1.10, 7.34, FL + .42)))
    o.append(slab("bedside", -3.24, -2.90, 7.18, 7.56, FL, FL + .42, side, .008)); o.extend(move(table_lamp(.36, 7), (-3.07, 7.34, FL + .42)))
    chest = mat("chest-timber", (0.27, 0.215, 0.185), 0.6)
    o.append(slab("chest", -1.28, -.88, 5.30, 6.60, FL, FL + .64, chest, .008))
    for q in (0, 1):
        o.append(slab("chest-door", -1.29, -1.28, 5.34 + q * .62, 5.94 + q * .62, FL + .06, FL + .58, side, .003))
    o.extend(move(P.bushy_pot(.16, 5, .22, stems=8), (-1.08, 5.62, FL + .64)))
    o.append(slab("books", -1.16, -.96, 6.0, 6.26, FL + .64, FL + .72, side))
    o.extend(curtain_pair(drape))
    room(1.34, 4.90, R + .22, 7.4, 2.43)
    o.extend(move(picture(.95, .80, tex.abstract(65, 640, 560, (.30, .28, .27), (.62, .56, .50)), .02, seed=65), (4.90, 6.15, 1.55), -90))
    o.extend(move(table_lamp(.42, 9), (4.35, 7.1, 1.02))); o.append(slab("console", 2.6, 4.4, 6.85, 7.35, FL + .62, 1.02, chest, .006))
    o.append(slab("chair", 4.3, 4.75, 5.5, 5.95, FL, FL + .45, side, .02)); o.append(slab("chair-back", 4.3, 4.75, 5.92, 5.98, FL + .45, FL + .92, side, .02))
    return o


def curtain_pair(m):
    """The curtains drawn back at each window's edge."""
    out = []
    for x, y, w, seed in ((-4.05, F + .20, .15, 5), (-1.53, F + .27, .36, 6), (3.72, R + .30, .34, 7), (1.44, R + .30, .52, 8)):
        c = curtain(w, 2.10, m, 3 if w < .2 else 5, .055, seed)
        out += move(c if isinstance(c, list) else [c], (x, y, FL + .01))
    return out


def yard():
    """Drive, lawn, kerb, road, gate and fence."""
    rect = (-6.6, -3.7, .6, 5.1)
    drive = mat("driveway", (1, 1, 1), 0.35, image=paving(rect, (-5.45, -3.72, -2.0), (-2.95, -1.45, .25, 2.15), (0.105, 0.112, 0.140), pale=(0.36, 0.355, 0.38)), fx="wet", wet=1.3, wetblur=1.1, ripple=0.6, glints=1.0)
    mirror_only(drive)
    pts = [(-5.95, KERB), (-1.86, KERB), (-1.02, 2.2), (-.80, 3.55), (-.80, F + .02), (L0 + .02, F + .02), (L0 + .02, 4.97), (-6.4, 4.97), (-6.25, 2.2)]
    uv = [((x - rect[0]) / (rect[2] - rect[0]), (y - rect[1]) / (rect[3] - rect[1])) for x, y in pts]
    mesh_obj("driveway", [(x, y, 0) for x, y in pts], [tuple(range(len(pts)))], drive, uv)
    green = (0.212, 0.232, 0.128)
    turf = mat("front-lawn", (1, 1, 1), 0.95, image=P.turf(green, 71, 2048), scale=(1 / 3.1, 1 / 3.1))
    for name, q in (("lawn-right", [(-1.86, KERB), (W / 2, KERB), (W / 2, F + .7), (-.80, F + .7), (-.80, 3.55), (-1.02, 2.2)]), ("lawn-left", [(-W / 2, KERB), (-5.95, KERB), (-6.25, 2.2), (-6.4, 4.97), (-W / 2, 4.97)])):
        mesh_obj(name, [(x, y, .018) for x, y in q], [tuple(range(len(q)))], turf)
    move(P.lawn(3.0, 6.2, (.6, -2.6), 72, 11000, .055, green, 1.6, ground=False), (-7.50, -.45, 0))
    move(P.lawn(5.6, 5.4, (-2.4, -2.4), 73, 6000, .046, green, 3.2, ground=False), (1.75, -.75, 0))
    lip = mat("kerb-line", (0.44, 0.43, 0.46), 0.7)
    for a, b in (((-6.225, 2.2), (-5.925, KERB)), ((-1.045, 2.2), (-1.885, KERB)), ((-.825, 3.55), (-1.045, 2.2))):
        d = np.array(b) - np.array(a); n = np.array((-d[1], d[0])) / np.linalg.norm(d) * .008
        quad("drive-edge", [(a[0] - n[0], a[1] - n[1], .013), (b[0] - n[0], b[1] - n[1], .013), (b[0] + n[0], b[1] + n[1], .013), (a[0] + n[0], a[1] + n[1], .013)], lip)
    joint = mat("drive-joint", (0.36, 0.345, 0.37), 0.8)         # cut lines stay visible across the mirrored windows
    side = lambda y: (np.interp(y, [KERB, 2.2, 5], [-5.95, -6.25, -6.4]), np.interp(y, [KERB, 2.2, 3.55, 5], [-1.86, -1.02, -.80, -.80]))
    for y in (-2.95, -1.45, .25, 2.15):
        a, b = side(y); quad("drive-joint", [(a, y - .010, .004), (b, y - .010, .004), (b, y + .010, .004), (a, y + .010, .004)], joint)
    for x in (-5.45, -3.72, -2.0):
        y1 = np.interp(x, [-1.86, -1.02], [KERB, 2.2]) if x > -1.86 else KERB
        quad("drive-joint", [(x - .006, y1, .0035), (x + .006, y1, .0035), (x + .006, F - .02, .0035), (x - .006, F - .02, .0035)], joint)
    # kerb, gutter and road
    wet = dict(fx="wet", wetblur=1.6, ripple=0.8)
    stone = mat("kerb", (1, 1, 1), 0.5, image=tex.concrete((0.285, 0.285, 0.305), 74, 1024, 0.5), wet=1.1, glints=1.0, **wet); face = mat("kerb-face", (0.13, 0.13, 0.15), 0.6)
    nose = mat("kerb-top", (1, 1, 1), 0.6, image=tex.concrete((0.40, 0.385, 0.435), 74, 1024, 0.5))
    vis = []
    for (y0, z0), (y1, z1), m in (((0, .004), (-.115, 0), nose), ((-.115, 0), (-.145, -.055), face), ((-.145, -.055), (-.27, -.05), stone)):
        vis.append(quad("kerb", [(-22, KERB + y1, z1), (26, KERB + y1, z1), (26, KERB + y0, z0), (-22, KERB + y0, z0)], m))
    road = mat("road", (1, 1, 1), 0.35, image=tex.concrete((0.120, 0.125, 0.170), 75, 2048, 0.6), wet=1.2, glints=1.2, **wet)
    mirror_only(road); mirror_only(stone)
    for y, z, w in ((KERB - .112, .003, .0035), (KERB - .185, -.047, .006)):        # the pale nose of the kerb, water shining in the gutter
        vis.append(quad("kerb-edge", [(-22, y - w, z), (26, y - w, z), (26, y + w, z), (-22, y + w, z)], lip))
    for x in (-6.55, -4.05, -1.72, .70, 3.1, 5.5):
        vis.append(quad("kerb-joint", [(x - .008, KERB - .118, .004), (x + .008, KERB - .118, .004), (x + .008, KERB, .008), (x - .008, KERB, .008)], face))
    vis.append(quad("road", [(-22, -13, -.05), (26, -13, -.05), (26, KERB - .27, -.05), (-22, KERB - .27, -.05)], road))
    vis.append(ground("far-grass", -30, 40, KERB, 34, mat("far-grass", (0.115, 0.122, 0.085), 0.95), -.05, 2.0))
    # side gate
    gate = mat("gate", (1, 1, 1), 0.7, image=boards_level((0.27, 0.25, 0.25), 9, 76), scale=(1 / 1.6, 1 / 1.35)); post = mat("gate-post", (0.17, 0.16, 0.175), 0.6)
    slab("gate", -6.10, -4.86, 4.95, 4.99, .04, 1.70, gate); slab("gate-cap", -6.12, -4.84, 4.93, 5.01, 1.70, 1.73, post, .004)
    for x in (-6.17, -4.80):
        slab("gate-post", x - .05, x + .05, 4.90, 5.02, 0, 1.76, post, .006)
    slab("gate", -W / 2, -6.22, 4.95, 4.99, .04, 1.68, gate)
    # paling fence down the right side
    paling = mat("paling", (1, 1, 1), 0.8, image=boards_level((0.215, 0.205, 0.212), 9, 77, across=True), scale=(1 / 1.25, 1 / 1.4))
    a, b = np.array((7.95, -2.2)), np.array((6.35, 6.6)); d = b - a; L = float(np.linalg.norm(d)); turn = math.degrees(math.atan2(-d[1], -d[0]))
    fence = [slab("fence", 0, L, 0, .03, 0, 1.31, paling), slab("fence-cap", 0, L, -.02, .05, 1.30, 1.335, post, .004)] + [slab("fence-post", x - .045, x + .045, -.05, .0, 0, 1.36, post, .005) for x in (.05, 2.3, 4.6, 6.9, L - .05)]
    move(fence, (b[0], b[1], 0), turn)
    return vis


def garden():
    """The bed under the windows, the little lit tree, the big strappy plant by the drive."""
    pale, deep, mid = (0.37, 0.36, 0.24), (0.12, 0.132, 0.09), (0.185, 0.195, 0.125)
    put = lambda parts, x, y: move(parts, (x, y, 0))
    put(P.strap_clump(.80, 81, .66, 110, .046, mid, .45), 1.30, 3.20); put(P.strap_clump(.44, 82, .40, 80, .026, pale, .3), .92, 2.95)
    put(P.shrub(.62, 83, .90, 1000, (.055, .032), mid, 7, wet=False), 2.05, 3.25); put(P.shrub(.42, 84, .90, 800, (.045, .026), pale, 7, wet=False), 2.45, 2.95)
    put(P.strap_clump(.78, 85, .60, 90, .040, deep, .4), 2.95, 3.55); put(P.strap_clump(.48, 86, .55, 110, .024, pale, .2), 3.05, 3.0)
    put(P.strap_clump(.78, 87, .62, 100, .040, mid, .4), 3.75, 3.5); put(P.shrub(.36, 88, .95, 900, (.045, .025), pale, 8, wet=False), 4.05, 3.05)
    put(P.strap_clump(.60, 89, .6, 100, .028, mid, .3), 4.85, 3.35); put(P.shrub(.58, 90, .95, 800, (.06, .03), deep, 7, wet=False), 5.55, 3.65); put(P.shrub(.48, 91, .9, 700, (.06, .03), mid, 7, wet=False), 6.25, 3.5)
    tree = P.small_tree(3.35, 92, 1.95, 7, 6400, (.088, .046), (0.31, 0.300, 0.19), .30, bark=(0.42, 0.36, 0.31))
    bpy.data.objects.remove(tree[1], do_unlink=True)              # its own stems are a trunk; the painter's are a spray of thin ones
    r = np.random.default_rng(92); bark = mat("tree-spray", (0.62, 0.535, 0.44), 0.8); stems = []
    for i in range(9):
        a = i / 9 * 6.283 + r.random() * .5; q = .35 + .55 * r.random(); top = 2.0 + .9 * r.random()
        way = lambda t, a=a, q=q, top=top: (math.cos(a) * (.04 + q * t ** 1.5), math.sin(a) * (.04 + q * t ** 1.5), top * t)
        stems.append(tube("tree-stem", [(*way(t), 1.35 - .95 * t) for t in np.linspace(0, 1, 6)], .014, bark, 6))
        for t in (.45, .62, .78):
            p = np.array(way(t)); b = a + r.normal(0, .9)
            stems.append(tube("tree-twig", [(*p, 1), (*(p + (math.cos(b) * .18, math.sin(b) * .18, .22)), .8), (*(p + (math.cos(b) * .34, math.sin(b) * .34, .52)), .4)], .007, bark, 5))
    put([tree[0]] + stems, 4.57, 3.42)
    put(P.strap_clump(.66, 93, .46, 120, .046, (0.36, 0.36, 0.24), .75, seg=5), -6.74, -1.0); put(P.shrub(.34, 94, .80, 520, (.085, .045), (0.17, 0.18, 0.125), 7, wet=False), -6.62, -1.15)


def neighbours():
    """Next door's low roof over the fence."""
    wall = mat("next-wall", (1, 1, 1), 0.9, image=ledge_stone((0.47, 0.45, 0.48), 9), scale=(1 / 2.2, 1 / 1.6)); roof_ = mat("next-roof", (1, 1, 1), 0.6, image=roof_tiles((0.235, 0.24, 0.30), 8))
    trim, dark = mat("next-trim", (0.33, 0.32, 0.36), 0.7), mat("next-dark", (0.06, 0.06, 0.075), 0.4)
    x, y = 12.9, 7.5
    o = [slab("next-body", x, x + 11, y, y + 10, 0, 2.42, wall), slab("next-fascia", x - .5, x + 11.5, y - .5, y + 10.5, 2.42, 2.58, trim)]
    o += hip_roof(x - .52, x + 11.5, y - .52, y + 10.5, 2.58, ((x + 5.3, y + 5.0, 4.35), (x + 6.2, y + 5.0, 4.35)), roof_, trim)
    o.append(slab("next-window", x - .02, x + .02, y + 1.9, y + 3.2, 1.25, 2.05, dark))
    for a, k in ((.95, .26), (2.6, .12)):
        o += [slab("next-window", x + a - .06, x + a + .86, y - .02, y + .02, 1.0, 2.12, dark), tag(slab("next-lit", x + a, x + a + .52, y - .03, y, 1.0, 2.06, glow(f"next-lit{k}", (0.80, 0.64, 0.52), k * .50)), light="none")]
    return o


def build():
    ambient((0.40, 0.41, 0.445), 1.0)
    shell(house()); shell(rooms())
    vista(yard()); garden()
    vista(neighbours())
    move(street_lamp(arm=.56, watts=700, color=(1.0, 0.86, 0.68)), (1.88, -1.28, 0))
    rect = (-700, -560, 1980, 470)
    card(HERO, rect, 58, rainy_night(rect, 1.3), "night", 1.45)
    drawn_rain(Eye(HERO), (-200, -40, 1480, 330), 45)
    halo((1.33, -1.28, 3.36), 1.15, "#e0b48c", .34)                                                 # its light in the rain
    lamp_in_rain(1.7, 1.75, (1.32, -1.30, 3.38), -32, power=.55)
    eye, r = Eye(HERO), np.random.default_rng(17)
    line = lambda a, b, n: np.array(a) + (np.array(b) - np.array(a)) * r.random((n, 1)) + r.normal(0, .012, (n, 3))
    splashes(np.concatenate([line((-5.2, 3.27, 2.87), (1.86, 3.27, 2.87), 90), line((1.86, 3.87, 2.87), (5.64, 3.87, 2.87), 50), line((-5.2, 3.3, 2.90), (-.35, 8.3, 4.60), 70), line((5.64, 3.92, 2.90), (-.35, 8.3, 4.60), 90)]), eye, .0062, (.62, .60, .70), .22, 4)
    on = np.stack([r.uniform(-6.0, -.9, 420), KERB + r.random(420) ** 1.3 * 7.2, np.full(420, .006)], 1)
    splashes(on, eye, .0045, (.56, .53, .55), .30, 5, 2.6)
    splashes(np.stack([r.uniform(-6.5, 3.5, 260), r.uniform(-5.6, KERB - .3, 260), np.full(260, -.044)], 1), eye, .0040, (.52, .52, .60), .26, 6, 2.6)
    dark = (.13, .125, .15)
    drawn_grass(eye, (590, 488, 1300, 606), [(608, 512), (700, 505), (800, 498), (1000, 488), (1300, 488), (1300, 576), (1122, 598), (1000, 578), (860, 552), (700, 526)], (.165, .165, .125),
                ((1168, 523, 120, 13, (.34, .25, .13)), (1130, 528, 270, 34, (.13, .10, .055)), (860, 506, 110, 12, (.09, .08, .04))), 5)
    drawn_grass(eye, (-60, 585, 340, 760), [(-60, 600), (110, 590), (150, 600), (340, 726), (340, 760), (-60, 760)], (.115, .118, .098), (), 6, blades=16000)
    # the windows burn brightest in the drive close to the house, and sink toward the painter
    patch(eye, (278, 522, 400, 625), (1.0, .80, .66), .20, (.1, .1, .15, .6), .5, z=.006); patch(eye, (402, 522, 545, 625), (1.0, .80, .66), .24, (.05, .1, .15, .6), .5, 4, z=.006)
    patch(eye, (250, 610, 720, 745), dark, .34, (.2, .3, .5, .1), z=.005)
    for box_, k in (((726, 530, 772, 660), .42), ((826, 590, 890, 668), .30), ((850, 636, 1100, 760), .30)):      # the narrow windows are faint there, and the road is dark
        patch(eye, box_, dark, k, (.25, .25, .3, .25), z=.006 if box_[3] < 700 else -.043)
    for x, y, q in ((1132, 704, 1.0), (1134, 672, .8), (1131, 642, .45)):                          # the street light in the wet road
        glint(Eye(HERO), x, y, 1.0 * q, .34 * q, strength=2.0)

    # light: the rooms, the porch, the garden lamps, a breath of blue from the sky
    lit = [area("bedroom", (-2.5, 5.9, 2.38), (-2.5, 5.9, 0), (1.0, 0.885, 0.775), 62, (2.8, 2.6)), point("bedroom-fill", (-2.9, 5.3, 1.15), (1.0, 0.885, 0.775), 190, .5), area("sitting", (3.0, 6.0, 2.38), (3.0, 6.0, 0), (1.0, 0.885, 0.775), 190, (2.4, 1.8)), point("sitting-fill", (2.6, 5.6, 1.5), (1.0, 0.885, 0.775), 110, .4),
           point("bedside-glow", (-1.12, 7.15, 1.12), (1.0, 0.84, 0.68), 9, .10), spot("porch-lamp", (.30, 4.55, 2.62), (.42, 5.1, .3), (1.0, 0.84, 0.70), 330, 140, .8, .05), area("porch-wash", (.5, 4.75, 2.0), (.5, 4.85, 3), (1.0, 0.84, 0.70), 5, (1.4, .4)), area("window-spill", (-2.6, F - .1, 1.4), (-2.6, 0, .2), (1.0, 0.84, 0.70), .8, (2.6, 1.9)),
           spot("tree-lamp", (3.7, 1.7, 1.1), (4.5, 3.42, 1.9), (1.0, 0.88, 0.70), 560, 66, 1.0, .05), spot("bed-lamp", (3.7, 1.9, 1.3), (3.8, 3.2, .1), (1.0, 0.86, 0.66), 1200, 60, .9, .08), spot("bed-lamp", (1.7, 1.9, 1.3), (1.6, 3.1, .1), (1.0, 0.86, 0.66), 950, 60, .9, .08),
           spot("lawn-pool", (1.4, -1.40, 2.8), (2.05, -.95, 0), (1.0, 0.88, 0.66), 2600, 52, 1.0, .1), spot("fence-wash", (2.6, -1.0, 3.2), (7.3, .6, .5), (1.0, 0.80, 0.60), 700, 44, 1.0, .1),
           area("soffit-wash", (-1.7, 3.70, 2.10), (-1.7, 3.70, 3), (1.0, 0.84, 0.70), 4.2, (5.6, .3)), area("soffit-wash", (3.4, 4.32, 2.15), (3.4, 4.32, 3), (1.0, 0.84, 0.70), 1.8, (3.4, .3)),
           point("side-glow", (-5.0, 10.2, 2.0), (1.0, 0.76, 0.56), 4, .2), spot("plant-light", (-5.2, -2.4, 1.6), (-6.6, -.9, .3), (1.0, 0.90, 0.74), 190, 70, .9, .2)]
    for o in lit:
        o["nolight"] = 1
    area("sky", (-3, -5, 9), (0, 2, 0), (0.66, 0.67, 0.86), 150, (12, 8))
    glow_ = glow("downlight", (1.0, 0.86, 0.68), 4.0)
    shell([lathe("downlight", [(0, 0), (.045, 0), (.045, .01), (0, .01)], (.30, 4.62, 2.642), glow_, 16)] + [lathe("downlight", [(0, 0), (.04, 0), (.04, .01), (0, .01)], (x, y, 2.418), glow_, 14) for x, y in ((-3.0, 6.3), (-1.75, 5.9))])
    hero(*HERO)
    someone("drive", (-2.95, .5, 0), (-6.5, -6), "stand", ("driveway", "arriving", "outside", "walking", "rain"))
    someone("porch", (.42, 4.50, FL), (-3.0, -3), "stand", ("front door", "porch", "waiting", "leaving", "coming home"))
    someone("kerb", (-.4, -2.4, 0), (-6, -5), "stand", ("street", "lamp", "looking up", "walking"))
    fall = {"size": [22, 9, 16], "at": [0, 0, 1], "count": 9000, "opacity": 0.14, "length": 0.24, "slant": 0.22, "thick": 0.5, "clear": 2.0}
    drops = {"size": [22, 7, 14], "at": [0, 0, 0], "count": 6500, "opacity": 0.40, "length": 0.012, "slant": 0.0, "thick": 0.8, "clear": 3.0}
    return {"rain": [fall, drops], "waterLevel": 0.0, "probe": [-2.5, 1.4, 0], "look": {"ink": 0.5, "bloom": 0.42, "brush": 0.6}, "key": {"power": 1.6}, "limits": {"yaw": 0.3}}
