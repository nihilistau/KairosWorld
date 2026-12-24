"""Fourth bedroom: nearly empty. A bare bulb, moving cartons, an easel, a mat, the wet street outside."""

import math

from kw3d import core, outlook, tex
from kw3d.bedding import *
from kw3d.core import *
from kw3d.fixtures import doorway, floor_lamp
from kw3d.props import *
from places._fourth_bedroom_cloth import CLOTH

W, D, H = 4.8, 4.2, 2.7
HERO = ((-1.948, -1.867, 0.771), (-1.241, -1.160, 0.771), 31.35, (0, -0.012))
GLOW = (1.0, 0.82, 0.62)
EYE = Eye(HERO)
HALL = .40                      # y of the hallway door's middle, in the left wall

# What each drawn sheet covers of the painting, in its pixels; the strokes themselves are in _fourth_bedroom_cloth.py.
AREAS = {"wall": (-40, -60, 730, 560), "curtain": (690, -14, 856, 536), "mat": (420, 545, 1170, 740)}


def brushed_mat(name, kit, color, rough=0.92, double=False, **k):
    """Plain cloth or wood with the painter's strokes from CLOTH[kit] on it."""
    return mat(name, (1, 1, 1), rough, image=drawn(color, AREAS[kit], CLOTH[kit]["strokes"], wash=CLOTH[kit]["wash"], **k), double=double)


def room():
    wall = mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.43, 0.42, 0.435), 5, .10))
    ceil = mat("ceiling", (0.36, 0.35, 0.37), 0.95)
    on_floor = [(*EYE.on(x, y, z=0)[:2], k) for x, y, k in CLOTH["floor"]["wash"]]
    stand = [((-.76, .00, 1.33, 1.45), .06, .36), ((-.80, .06, 1.15, 1.46), .16, .72), ((1.08, 1.63, 1.41, 1.53), .06, .36), ((1.06, 1.66, 1.12, 1.50), .18, (.74, .72, .74)),
             ((1.62, 2.40, 1.42, 2.10), .20, (.62, .60, .56)), ((1.915, 1.955, .95, 1.38), .03, .80), ((-2.4, -.72, .2, 2.1), .5, .80)]          # shadows and reflections of what stands there
    floor = mat("floor", (1, 1, 1), 0.38, image=boards((0.262, 0.225, 0.208), (-W / 2, W / 2, -D / 2, D / 2), on_floor, joint_dark=.90, joint=.0095, shade=stand))
    skirt = mat("skirting", (0.52, 0.50, 0.505), 0.6)
    wy, wz = (-1.93, 1.300), (0.085, 2.10)
    ground = room_shell(W, D, H, wall, floor, ceil, right=[(*wy, *wz)], left=[(HALL - .41, HALL + .41, 0, 2.04)], skirting=skirt, skirt_h=.085)[0]
    ground.data.uv_layers["UVMap"].data.foreach_set("uv", [0, 0, 1, 0, 1, 1, 0, 1])          # one picture over the whole floor
    lit_wall()
    edge_line([(-W / 2, D / 2 - .0165, .0855), (W / 2, D / 2 - .0165, .0855)], mat("skirting-lit", (0.58, 0.54, 0.53), .6), .0034)
    edge_line([(-W / 2, D / 2 - .0165, .0015), (W / 2, D / 2 - .0165, .0015)], mat("skirting-foot", (0.07, 0.06, 0.065), .9), .0032)
    edge_line([tuple(EYE.on(701, y, x=W / 2 - .006)) for y in (-60, 516)], mat("corner-line", (0.10, 0.09, 0.105), .9), .0050)          # the dark corner by the curtain
    span = wy[1] - wy[0]
    move(window(span, wz[1] - wz[0], glass=wet_glass(.8, .6), frame=0.030, split=[(wy[1] - 0.235 + 1.02 * i) / span for i in range(3)], mull=0.052), (W / 2 + 0.04, sum(wy) / 2, wz[0]), -90)
    reveal("x", W / 2, wy, wz, 0.08, mat("reveal", (0.17, 0.17, 0.19), 0.7))
    box("sill", (.034, span + .1, .020), (W / 2 - .017, sum(wy) / 2, .062), mat("sill", (0.36, 0.35, 0.375), .6), .003, base=True)          # a stepped ledge under the glass
    box("sill-track", (.016, span, .012), (W / 2 - .008, sum(wy) / 2, .083), mat("sill-track", (0.075, 0.075, 0.085), .6), base=True)
    view = (700, -160, 1724, 600)
    outlook.around(HERO, view, 9.0, outlook.street(view, 2.0), "street")
    cur = brushed_mat("curtain", "curtain", (0.315, 0.31, 0.325), 0.95, True, scale=2.4, fill=30, seed=24, size=(220, 5), amount=.03, hair=.010)
    drape = see_uv(move(curtain(0.825, 2.685, cur, folds=7, depth=0.020, seed=6), (W / 2 - 0.075, 2.025, 0.004), -90), EYE, AREAS["curtain"])
    movable(drape, "curtain-left", "slide", (W / 2 - .075, 2.025, 0), -1.5, "depth")
    plain = mat("curtain-far", (1, 1, 1), 0.95, image=tex.linen((0.40, 0.395, 0.41), 24, amount=0.12), double=True)
    movable(move(curtain(0.25, 2.68, plain, folds=3, depth=0.024, seed=9), (W / 2 - 0.075, -1.83, 0.01), -90), "curtain-right", "slide", (W / 2 - .075, -2.08, 0), 1.5, "depth")
    doorway("hallway", (-W / 2, HALL, 0), 90, hinge=1)


def lit_wall():
    """The back wall as the bulb shows it: paint dried in drifts whose ragged edges ring the light, each a shade darker."""
    even = (1.15, 1.13, 1.15)                                 # the bare wall's own shade, where the picture ends
    ring = [(-38, y, even) for y in range(-56, 560, 24)] + [(x, -57, even) for x in range(-20, 730, 30)]
    paint = mat("wall-paint", (1, 1, 1), 0.95, image=drifts((0.372, 0.370, 0.378), AREAS["wall"], CLOTH["wall"]["wash"] + ring))
    return picture_wall(EYE, D / 2, H, W / 2, paint, AREAS["wall"])


@tex.cached
def drifts(color, area, light, scale=2.2, seed=5):
    """Old paint in the painting's own pixels over `area`: the shade runs through the spots of `light` = [(x, y, colour), ...],
    but in steps, each ending in a ragged edge."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    x0, y0, x1, y1 = area
    w, h = round((x1 - x0) * scale), round((y1 - y0) * scale)
    r = np.random.default_rng(seed)
    blot = lambda sx, sy: (lambda n: n / n.std())(gaussian_filter(r.normal(size=(h, w)).astype(np.float32), (sy * scale, sx * scale)))
    X, Y = np.meshgrid(np.linspace(x0, x1, w // 8), np.linspace(y0, y1, h // 8))
    lit = between(light, X, Y, 22)
    lit = np.stack([np.asarray(Image.fromarray(lit[..., c].astype(np.float32)).resize((w, h), Image.BICUBIC)) for c in range(3)], -1)
    level = np.log2(np.maximum(lit.mean(-1), .05)) / .20                                         # a step is a seventh lighter or darker
    ragged = level + blot(18, 26) * .22 + blot(5, 7) * .08 + blot(1.6, 2.2) * .07
    step = np.floor(ragged) + 1 / (1 + np.exp(-np.clip((ragged - np.floor(ragged) - .5) / .030, -30, 30)))
    stroke = blot(1.2, 16) * .006 + blot(5, 40) * .008 + blot(.6, .6) * .008
    return np.clip(np.asarray(color) * lit * (2 ** (.20 * .55 * (step - level)) * (1 + stroke))[..., None], 0, 1)


# -- cartons ---------------------------------------------------------------------------------------------


@tex.cached
def cardboard(color, seed=1, size=512):
    r = np.random.default_rng(seed)
    t = tex.strokes(size, size, 700, 210, 22, seed, 1.55, .08) * .6 + tex.fbm(size, size, 3, 3, 4, seed) * .4
    flute = np.sin(np.arange(size)[None, :] * np.pi / 3) * .012
    return tex.tint(color, t, .09) * (1 + flute[..., None])


def carton(w, d, h, seed=1, tape=((0, .5, 1), (1, .5, 1)), shade=False):
    """A taped-up carton; origin on the floor at its middle. `tape` = [(face, where, top), ...]: a
    strip end folded over the top (or bottom) edge of the front (0) or left (1) or right (2) face. `shade` darkens the
    left side, which looks away from the bulb."""
    m = mat("carton", (1, 1, 1), 0.92, image=cardboard((0.455, 0.393, 0.324)), scale=(1.4, 1.4))
    tp, dull = mat("carton-tape", (0.405, 0.350, 0.290), 0.7), mat("carton-tape-shade", (0.215, 0.190, 0.178), 0.7)
    edge_m, seam = mat("carton-edge", (0, 0, 0), 0.9, emit=(.40, .335, .28), emit_strength=1), mat("carton-seam", (0.16, 0.12, 0.10), 0.9)
    out = [box("carton", (w, d, h), (0, 0, 0), m, .0035, 2, base=True)]
    if shade:
        out[0].data.materials.append(mat("carton-shade", (1, 1, 1), 0.92, image=cardboard((0.275, 0.250, 0.232)), scale=(1.4, 1.4)))
        for q in out[0].data.polygons:
            q.material_index = int(q.normal.x < -.9)
    out.append(box("carton-seam", (w - .01, .003, .001), (0, 0, h), seam))
    out.append(box("carton-strip", (w + .002, .055, .0012), (0, 0, h + .0002), tp))
    for face, at, top in tape:
        L, tw = min(.07, h * .24), .058
        z = h - L / 2 if top else L / 2
        if face == 0:
            out.append(box("carton-tape", (tw, .0012, L), (-w / 2 + at * w, -d / 2 - .0004, z), tp))
        else:
            out.append(box("carton-tape", (.0012, tw, L), ((-1 if face == 1 else 1) * (w / 2 + .0004), -d / 2 + at * d, z), dull if shade and face == 1 else tp))
    e, i = .0006, .0045                                       # each edge: a thin worn light line with a dark one beside it
    light = [[(-w / 2 - e, d / 2, h), (-w / 2 - e, -d / 2 - e, h), (w / 2, -d / 2 - e, h)], [(-w / 2 + i, -d / 2 - e, .006), (-w / 2 + i, -d / 2 - e, h - .003)], [(w / 2 - i, -d / 2 - e, .006), (w / 2 - i, -d / 2 - e, h - .003)]]
    out += quiet_bulbs(tag([edge_line(q, edge_m, .0011) for q in light], light="none", nolight=1))
    out.append(edge_line([(-w / 2 - e, -d / 2 - e, .004), (-w / 2 - e, -d / 2 - e, h - .003)], seam, .0017))
    out.append(edge_line([(-w / 2 - e, d / 2, .0015), (-w / 2 - e, -d / 2 - e, .0015), (w / 2 + e, -d / 2 - e, .0015), (w / 2 + e, -d / 2 - e, h - .003)], seam, .0022))
    return out


def cartons():
    move(carton(.697, .52, .352, tape=((0, .78, 1), (1, .5, 1)), shade=True), (-.374, 1.403 + .26, 0))
    move(carton(.452, .42, .338, tape=((0, .55, 1), (0, .55, 0)), shade=True), (-.522, 1.42 + .21, .353))
    move(carton(.498, .471, .330, tape=((0, .55, 1), (1, .55, 1))), (1.104 + .249, 1.477 + .2355, 0))
    nx, ny, _ = EYE.on(615, 466, z=.331)
    move(carton(.36, .43, .312, tape=((0, .5, 1), (1, .45, 1))), (nx + .13, ny + .215, .331))
    # more, behind the painter, and what has been unpacked so far
    move(carton(.55, .42, .36), (-1.95, 1.55, 0), 4); move(carton(.40, .36, .30), (-1.98, 1.57, .362), -7); move(carton(.46, .40, .34), (1.35, -1.80, 0), 8)
    move(chest(1.1, .42, .78, 3, 2, mat("chest-wood", (1, 1, 1), 0.55, image=tex.wood((0.29, 0.245, 0.215), 0.7, 8, grain=9))), (-.35, -D / 2, 0), 180)
    floor_lamp((2.02, -1.70, 0), watts=24)
    canvas = mat("canvas", (1, 1, 1), .95, image=tex.linen((.60, .58, .56), 41, amount=.06))
    for k, (cw, ch) in enumerate(((.62, .82), (.50, .60))):          # two blank canvases against the wall
        o = box("canvas", (cw, .022, ch), (0, 0, 0), canvas, .003, base=True)
        o.data.transform(Matrix.Rotation(math.radians(-9 - 2 * k), 4, "X"))
        move(o, (-1.60 + .10 * k, -D / 2 + .17 + .055 * k, .004), 180)


# -- easel ------------------------------------------------------------------------------------------------


def easel():
    """A studio easel: two front legs, a mast and two ledges in one leaning plane, a strut behind. It stands turned toward the
    painter, its left foot in the gap beside the cartons."""
    m = mat("easel-wood", (1, 1, 1), 0.65, image=tex.wood((0.46, 0.36, 0.272), .75, 12, grain=10))
    foot, turn, lean = Vector(EYE.on(755, 541, z=0)), 1.5, .12
    front = Vector((-turn, -1, lean)).normalized()

    def at(px, py, out=0.0):
        """Where a pixel meets the easel's plane, `out` metres in front of it."""
        o, d = Vector(EYE.at), EYE.ray(px, py)
        return o + d * ((foot + front * out - o).dot(front) / d.dot(front))

    def stick(a, b, w=.030, t=.020):
        """A square-cut stick from a to b, its wide face to the front."""
        d = (b - a).normalized(); s = d.cross(front).normalized(); n = s.cross(d).normalized()
        v = [p + s * i * w / 2 + n * j * t / 2 for p in (a, b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        o = mesh_obj("easel", v, [(0, 1, 2, 3), (7, 6, 5, 4), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], m)
        L = (b - a).length
        for f in o.data.polygons:                             # the grain runs along the stick
            for k, uv in zip(f.loop_indices, ((0, 0), (.06, 0), (.06, L), (0, L))):
                o.data.uv_layers["UVMap"].data[k].uv = (uv[0] + .1 * f.index, uv[1])
        face_out(o); modify(o, "BEVEL", width=.0025, segments=2)
        return to_mesh(o)
    head, knee = at(693, 257), at(664, 372)
    left_foot = head + (knee - head) * (head.z / (head.z - knee.z))
    strut = Vector(EYE.on(741, 521, z=0))
    parts = [stick(foot, at(736, 256)), stick(left_foot, head), stick(at(695.5, 452), at(727, 163), .032, .022), stick(at(710.5, 452), at(722, 300), .026, .018),
             stick(Vector((min(strut.x, W / 2 - .09), strut.y, 0)), at(723, 296, -.022), .026, .020), stick(at(668, 309, .023), at(751, 309, .023), .030, .024), stick(at(671, 446, .027), at(758, 451, .027), .034, .032)]
    line = edge_line([tuple(at(669, 308.5, .036)), tuple(at(750, 308.5, .036))], mat("easel-line", (.16, .12, .10), .7), .0014)
    return parts + [line, stick(at(712, 299, -.012), at(734, 299, -.012), .034, .030)]


# -- the bulb, the mat -----------------------------------------------------------------------------------------


GLOBE = dict(area=(470, 124, 518, 186), strokes=[       # the bulb, in the painting's pixels: a white heart, warm glass, a fine rim
    ([(484, 124), (502, 124), (505, 142), (482, 142)], None, -.16, 3), ([(478, 150), (494, 144), (510, 150), (511, 170), (494, 180), (478, 170)], None, .10, 2), ([(483, 154), (493, 146), (503, 154), (503, 166), (493, 172), (484, 166)], None, .32, 2.2), ([(486, 156), (493, 150), (500, 156), (499, 165), (493, 168), (487, 165)], None, .9, 1.4),
    ([(476.5, 158), (478, 168), (486, 177)], 2, -.22, .5), ([(511, 158), (509, 168), (501, 177)], 2, -.22, .5), ([(484, 177), (493.5, 179), (503, 177)], 2, -.10, .5), ([(481, 166), (485, 173), (492, 176)], 1.8, .35, .5), ([(490, 134), (493, 144), (491, 150)], 1.8, .5, .5), ([(497, 134), (494, 144), (496, 150)], 1.8, .5, .5)])


def bulb():
    x, y, z = .621, 1.362, 1.357
    black = mat("socket", (0.045, 0.042, 0.045), 0.4)
    tube("cord", [(x, y, H), (x, y, 1.54)], .0035, black, 8, smooth_path=False)
    lathe("rose", [(0, 0), (.045, 0), (.045, -.012), (.03, -.026), (0, -.028)], (x, y, H), black, 28)
    lathe("socket", [(0, .100), (.009, .100), (.010, .090), (.019, .084), (.021, .078), (.021, .012), (.0235, .010), (.0235, 0), (0, 0)], (x, y, 1.447), black, 24)
    r = .056
    prof = [(.0165, z + .092), (.0175, z + .080), (.0225, z + .066), (.0325, z + .051)] + [(r * math.cos(a), z + r * math.sin(a)) for a in np.radians(np.linspace(46, -90, 18))]
    glass = lathe("bulb-glass", prof, (x, y, 0), mat("bulb-glass", (0, 0, 0), .3, emit="image", emit_strength=1.0, image=drawn((.82, .69, .56), GLOBE["area"], GLOBE["strokes"], scale=8, grain=.01)), 40)
    unseen(see_uv(glass, EYE, GLOBE["area"]), EYE, mat("bulb-even", (0, 0, 0), .3, emit=(1.0, .86, .70), emit_strength=1.0), slant=.02)
    tag(glass, light="none")
    glass.visible_shadow = glass.visible_diffuse = False
    point("bulb", (x, y, z), GLOW, 4, .05)
    core.glow((x, y, z), .30, "#ffdcb8", .28)


def exercise_mat():
    x0, x1, y0, y1 = -.062, 1.872, -.262, .760
    m = brushed_mat("mat", "mat", (0.205, 0.197, 0.205), 0.85, scale=2, fill=240, seed=71, size=(150, 3), amount=.035, hair=.045)
    r, n = .060, 10
    pts = []
    for cx, cy, a0 in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        pts += [(cx + r * math.cos(math.radians(a0 + 90 * k / n)), cy + r * math.sin(math.radians(a0 + 90 * k / n))) for k in range(n + 1)]
    N = len(pts)
    v = [(x, y, .001) for x, y in pts] + [(x, y, .010) for x, y in pts]
    f = [tuple(range(N, 2 * N))] + [(i, (i + 1) % N, N + (i + 1) % N, N + i) for i in range(N)]
    see_uv(mesh_obj("mat", v, f, m), EYE, AREAS["mat"], cut=.12)
    edge_line([(x, y, .0102) for x, y in pts] + [(*pts[0], .0102)], mat("mat-edge", (0.42, 0.40, 0.42), 0.8), .0011)


def build():
    ambient((0.47, 0.475, 0.525), 1.0)
    room(); cartons(); easel(); bulb(); exercise_mat()
    area("window-light", (W / 2 - 0.12, -0.3, 1.2), (0.9, -0.2, 0.0), (0.68, 0.67, 0.82), 15, (2.8, 1.7))
    wx, _, wz = EYE.on(460, 185, y=D / 2)
    pool = spot("bulb-pool", (.45, .85, 1.25), (.45, .85, 0), GLOW, 30, 110, 1.0, .25)
    halo = point("bulb-halo", (wx, D / 2 - .55, wz - .10), (1.0, .84, .655), 13, .16)                  # what the bulb throws on the wall beside it
    wash = area("curtain-edge", (2.02, 1.09, 1.35), (2.33, 1.35, 1.35), (0.76, 0.73, 0.87), 1.5, (0.08, 2.0))
    sheen = area("window-sheen", (2.25, -0.5, .75), (1.70, -0.5, 0), (0.72, 0.68, 0.86), 6, (2.6, .5))
    ceiling = spot("bulb-up", (.621, 1.10, 1.45), (.45, -.2, H), GLOW, 7, 150, 1.0, .10)            # and on the ceiling and the walls behind him
    behind = point("bulb-behind", (.10, -.95, 1.75), GLOW, 7, .25)
    for l in (pool, halo, wash, sheen, ceiling, behind):
        l["nolight"] = 1
    someone("mat", (0.72, 0.28, -0.015), (-0.8, 0.28), "lie", ("stretching", "yoga", "exercise", "working out"))
    someone("easel", (1.46, 0.98, 0), (1.80, 1.55), "stand", ("painting", "drawing", "at the easel"))
    someone("window", (2.0, 0.10, 0), (2.4, 0.4), "stand", ("watching the rain", "looking out", "thinking"))
    someone("stand", (1.10, -1.20, 0), (-0.2, 0.4), "stand", ("standing", "talking", "walking in", "unpacking"))
    usable("lamp", (.621, 1.362, 1.45), (.45, .85), name="bulb")
    usable("lamp", (2.02, -1.70, 1.35), (1.50, -1.25), name="floor-lamp")
    usable("lie", (.90, .25, .012), (-.35, .25), name="mat")
    usable("easel", (1.85, 1.62, .95), (1.45, .95), name="easel")
    usable("box", (-.37, 1.66, .69), (-.37, 1.00), name="cartons")
    usable("drawer", (-.35, -1.70, .55), (-.35, -1.10), name="chest")
    usable("curtain", (2.32, 1.7, 1.2), (2.0, 0.85), "curtain-left", "curtain-left")
    usable("curtain", (2.32, -1.95, 1.2), (1.9, -1.15), "curtain-right", "curtain-right")
    hero(*HERO)
    return {"look": {"brush": 0, "ink": 0.75, "pen": 1, "bloom": 0.45, "grain": 0.008, "neutral": 0.5}, "key": {"power": 3.0, "side": -1, "color": "#ffd4b0"}, "rim": {"from": [4, 2.6, -2], "color": "#9a8fd8", "power": .4}}
