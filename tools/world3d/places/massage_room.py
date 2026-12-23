"""Massage room: a padded table with fresh towels, oils and candles under the lamp, the pool below."""

import math

from kw3d import core, outlook, tex
from kw3d.bedding import *
from kw3d.core import *
from kw3d.fixtures import door
from kw3d.props import *
from places._massage_room_cloth import CLOTH

W, D, H = 4.8, 4.0, 2.7
HERO = ((-0.669, -1.331, 1.073), (0.019, -0.605, 1.073), 31.12, (0, -0.110))
GLOW = (1.0, 0.90, 0.78)
EYE = Eye(HERO)
TABLE = (0.768, 1.750, 0.595)                   # near side, far side, top of the pad
TY = (-0.575, 1.445)                            # foot and head of the table
UNIT = (-0.30, 0.855, 1.639, 1.985, 0.612)      # low shelf unit: x0, x1, y0, y1, top


# What each drawn sheet covers of the painting, in its pixels; the strokes themselves are in _massage_room_cloth.py.
AREAS = {"wall": (-60, -60, 640, 600), "curtain": (612, -14, 832, 432), "print": (286, -200, 482, 172), "vinyl": (262, 392, 1300, 722), "cover": (588, 406, 1140, 760),
         "towel": (466, 372, 724, 458), "rest": (348, 366, 502, 420), "unit-top": (-10, 392, 270, 466), "shelf": (-20, 478, 140, 572)}

# Ground tones just outside the frame, so that a picture ends quietly there.
BEYOND = {"wall": [(-55, y, (1.0, 1.0, 1.0)) for y in (0, 80, 160, 240, 320, 420, 540)]}


def brushed_mat(name, kit, color, rough=0.92, double=False, **k):
    """Plain cloth or wood with the painter's strokes from CLOTH[kit] on it."""
    return mat(name, (1, 1, 1), rough, image=drawn(color, AREAS[kit], CLOTH[kit]["strokes"], wash=CLOTH[kit]["wash"] + BEYOND.get(kit, []), **k), double=double)


def wood(name, color, seed=6):
    return mat(name, (1, 1, 1), 0.55, image=tex.wood(color, 0.72, seed, grain=9))


def room():
    wall = mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.47, 0.46, 0.475), 3))
    ceil = mat("ceiling", (0.36, 0.35, 0.37), 0.95)
    floor = mat("floor", (1, 1, 1), 0.42, image=turned(tex.planks((0.33, 0.295, 0.285), 12, seed=6, dark=.45, vary=.07)))
    skirt = mat("skirting", (0.50, 0.485, 0.50), 0.6)
    wy, wz = (-1.50, 1.19), (0.52, 2.62)
    room_shell(W, D, H, wall, floor, ceil, right=[(*wy, *wz)], skirting=skirt)
    painted_wall(EYE, W, D / 2, H, brushed_mat("wall-paint", "wall", (0.47, 0.46, 0.475), 0.95, scale=1.6, fill=0, seed=43, hair=.010), AREAS["wall"])
    span = wy[1] - wy[0]
    move(window(span, wz[1] - wz[0], glass=wet_glass(.7), frame=0.035, split=[(wy[1] - 0.337 + 0.79 * i) / span for i in range(3)], mull=0.046), (W / 2 + 0.05, sum(wy) / 2, wz[0]), -90)
    reveal("x", W / 2, wy, wz, 0.10, mat("reveal", (0.16, 0.16, 0.18), 0.7))
    view = (700, -180, 1724, 560)
    outlook.card(HERO, view, 9.0, outlook.poolside(view, 1.6), wing=0.7)
    cur = brushed_mat("curtain", "curtain", (0.315, 0.307, 0.325), 0.95, True, scale=2.4, fill=30, seed=23, size=(200, 5), amount=.03, hair=.010)
    see_uv(move(curtain(0.875, 2.68, cur, folds=8, depth=0.008), (W / 2 - 0.075, 1.937, 0.0), -90), EYE, AREAS["curtain"])
    plain = mat("curtain-far", (1, 1, 1), 0.95, image=tex.linen((0.42, 0.41, 0.43), 23, amount=0.12), double=True)
    move(curtain(0.50, 2.68, plain, folds=6, depth=0.024, seed=9), (W / 2 - 0.075, -1.46, 0.0), -90)
    pier = EYE.on(555, 100, y=D / 2)[0]
    box("wall-pier", (W / 2 - pier, .016, H), ((W / 2 + pier) / 2, D / 2 - .008, 0), mat("wall-pier", (1, 1, 1), 0.95, image=tex.plaster((0.40, 0.39, 0.405), 4)), base=True, uv=.4)
    art = drawn((0.225, 0.22, 0.235), AREAS["print"], CLOTH["print"]["strokes"], wash=CLOTH["print"]["wash"], scale=2.8, fill=120, seed=73, size=(14, 8), amount=.10, grain=.10)
    frame = move(picture(0.813, 1.0, art, seed=73, mount=0.09, mount_color=(0.56, 0.54, 0.56)), (1.845 - 0.4065, D / 2 - 0.002, 1.161 + 0.5))
    see_uv(frame[-1], EYE, AREAS["print"])
    move(door(), (-W / 2, 0.2, 0), 90)


LEFT = [(597, 690), (603, 630), (614, 565), (626, 528), (660, 490), (720, 462), (800, 437), (880, 419), (912, 414)]          # the cover's two edges, near hem to far side
RIGHT = [(831, 730), (836, 650), (846, 595), (868, 553), (920, 521), (1000, 494), (1060, 474), (1108, 461), (1130, 463)]


def glass_strokes(cx, r, top, neck, low, cap):
    """One pump bottle: black fittings from `top` to `neck`, brown glass below, its edges dark, two streaks of lamplight."""
    mid = (neck + low) / 2
    return [([(cx - r - 3, top - 4), (cx + r + 3, top - 4), (cx + r + 3, neck), (cx - r - 3, neck)], None, -.80, .5), ([(cx - cap, top + 1), (cx, top - .5), (cx + cap, top + 1)], 2, .8, .4), ([(cx - cap * .6, top + 6), (cx - cap * .6, neck - 4)], 1.6, .5, .4), ([(cx - r, neck - 13), (cx, neck - 14), (cx + r, neck - 13)], 1.5, .2, .4),
            ([(cx - r, neck + 6), (cx - r + 1, mid), (cx - r, low)], 5, -.62), ([(cx + r, neck + 6), (cx + r - 1, mid), (cx + r, low)], 5, -.62), ([(cx - r, neck + 2), (cx - r * .5, neck + 1), (cx, neck)], 3, -.5), ([(cx + r, neck + 2), (cx + r * .5, neck + 1), (cx, neck)], 3, -.5),
            ([(cx - 1, neck + 12), (cx + 1, mid), (cx - 1, low - 6)], r * .8, -.50), ([(cx - r * .62, neck + 12), (cx - r * .62, mid), (cx - r * .6, low - 6)], 3.2, 1.0), ([(cx + r * .56, neck + 12), (cx + r * .58, mid), (cx + r * .55, low - 6)], 3.6, .85), ([(cx + r * .74, neck + 10), (cx + r * .76, neck + 24)], 1.8, 2.2, .4),
            ([(cx - r * .5, neck + 7), (cx - r * .2, neck + 6)], 4, 4.0, .4), ([(cx + r * .35, neck + 5), (cx + r * .6, neck + 8)], 2.4, 2.2, .4), ([(cx - r, low - 1), (cx, low + 1), (cx + r, low - 1)], 5, -.55), ([(cx + r * .1, low - 3), (cx + r * .3, low - 3)], 2, 2.4, .4)]


BOTTLES = dict(area=(38, 316, 138, 418), strokes=glass_strokes(58, 13, 337, 362, 404, 6) + glass_strokes(86, 14, 324, 352, 409, 6) + glass_strokes(118, 14, 323, 351, 410, 6))
WAX = dict(area=(128, 346, 208, 414), strokes=[
    ([(132, 386), (208, 392), (208, 414), (128, 414)], None, -.12, 5), ([(138, 360), (152, 366), (166, 360)], 12, .30, 3), ([(133, 355), (152, 358), (172, 355)], 5, .42, .8), ([(133, 354), (134, 384), (134, 408)], 5, -.26, 1.2), ([(171, 354), (171, 384), (171, 408)], 5, -.28, 1.2), ([(166, 362), (167, 370), (166, 379)], 4, .55, .6), ([(134, 408), (152, 411), (171, 407)], 3, -.36, .7), ([(154, 406), (158, 408)], 2.4, .7, .4),
    ([(174, 380), (187, 382), (201, 380)], 5, .40, .8), ([(178, 385), (187, 388), (196, 385)], 7, .22, 2), ([(174, 380), (174, 394), (175, 404)], 3.5, -.26, 1), ([(201, 380), (201, 394), (200, 404)], 3.5, -.28, 1), ([(175, 404), (187, 407), (200, 404)], 2.6, -.34, .6), ([(186, 404), (190, 404)], 2.4, .7, .4),
    ([(150, 354), (152, 356), (154, 354)], 3, -.55, .5), ([(185, 379), (187, 380.5), (189, 379)], 2.6, -.5, .5)])


# -- the table ----------------------------------------------------------------------------------------


def pad(name, x0, x1, y0, y1, top, material, t=.122, corner=.062):
    """A padded slab with fat round edges, closed all round so its shading runs on without a seam. Its faces are
    small enough everywhere to take a `see_uv` picture."""
    rg = np.random.default_rng(4)
    w, d = x1 - x0, y1 - y0

    def outline(inset):
        r = max(corner - inset, .004)
        X, Y = w / 2 - inset - r, d / 2 - inset - r
        arc = np.linspace(0, math.pi / 2, 9)
        P = []
        for k, (cx, cy) in enumerate(((X, Y), (-X, Y), (-X, -Y), (X, -Y))):
            P += [(cx + r * math.cos(a + k * math.pi / 2), cy + r * math.sin(a + k * math.pi / 2)) for a in arc]
            ex, ey = ((-X, Y), (-X, -Y), (X, -Y), (X, Y))[k]
            a = (k + 1) * math.pi / 2
            p, q = np.array((cx + r * math.cos(a), cy + r * math.sin(a))), np.array((ex + r * math.cos(a), ey + r * math.sin(a)))
            n = (20, 44)[k % 2]
            P += [tuple(p + (q - p) * i / n) for i in range(1, n)]
        return np.array(P)
    prof = [(.30, 0), (.12, 0), (.034, 0), (.012, .010), (.003, .030), (0, .058), (.003, .080), (.012, .098), (.028, .111), (.050, .118), (.085, .121)] + [(q, t) for q in np.linspace(.13, w / 2 - .012, 8)]
    n = len(outline(0))
    wave = np.interp(np.linspace(0, 60, n, endpoint=False), range(61), rg.uniform(-1, 1, 61)) * .0022          # the filling is not quite even
    V = []
    for inset, h in prof:
        q = outline(inset)
        soft = math.exp(-((h - .07) / .035) ** 2)
        V += [(x + (x0 + x1) / 2 + (x > 0) * wave[i] * soft - (x < 0) * wave[i] * soft, y + (y0 + y1) / 2, top - t + h + wave[i] * .6 * (h > .09)) for i, (x, y) in enumerate(q)]
    m = len(prof)
    f = [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(m - 1) for i in range(n)]
    f += [tuple(range(n))[::-1], tuple((m - 1) * n + i for i in range(n))]
    return mesh_obj(name, V, f, material, np.zeros((len(V), 2)), True)


def table():
    x0, x1, top = TABLE; y0, y1 = TY
    vinyl = brushed_mat("vinyl", "vinyl", (0.290, 0.274, 0.280), 0.6, scale=1.7, fill=420, seed=61, amount=.08, size=(80, 9))
    frame = wood("table-wood", (0.138, 0.120, 0.110))
    along = mat("table-rail", (1, 1, 1), 0.55, image=turned(tex.wood((0.138, 0.120, 0.110), 0.72, 6, grain=9)))
    slab = pad("pad", x0, x1, y0, y1, top, vinyl)
    see_uv(slab, EYE, AREAS["vinyl"]); tag(slab, texel=2.5)
    z = top - .122
    box("table-board", (x1 - x0 - .06, y1 - y0 - .06, .012), ((x0 + x1) / 2, (y0 + y1) / 2, z - .010), mat("table-gap", (0.05, 0.045, 0.05), .9), base=True)
    rails = []
    for x in (x0 + .032, x1 - .032):
        rails.append(box("rail", (.030, y1 - y0 - .09, .056), (x, (y0 + y1) / 2 - .015, z - .062), along, .004, base=True))
    for y in (y0 + .045, y1 - .075):
        box("rail-end", (x1 - x0 - .10, .030, .056), ((x0 + x1) / 2, y, z - .062), along, .004, base=True)
    legs = [(x0 + .060, 1.255), (1.372, 1.215), (x0 + .049, -.40), (x1 - .06, -.42)]
    for x, y in legs:
        box("leg", (.055, .055, z - .063), (x, y, 0), frame, .004, base=True)
    box("post", (.032, .040, .40), (1.345, .99, 0), frame, .003, base=True)
    rails += [box("stretcher", (.030, 1.58, .052), (x0 + .049, .390, .215), along, .003), box("stretcher", (.026, 1.60, .048), (1.40, .41, .215), along, .003)]
    for o in rails:
        cut_up(o.data, .3)                    # in short pieces: long ones were cut wrongly beside the camera
    for y in (1.150, -.40):
        box("stretcher-x", (1.40 - x0 - .05, .026, .048), ((1.40 + x0 + .05) / 2, y + .05, .200), along, .003)
    metal = mat("latch", (0.42, 0.41, 0.42), 0.35, 0.7)
    lx, ly, lz = EYE.on(461, 648, x=x0 + .025)
    box("latch", (.006, .040, .016), (lx, ly, lz), metal, .002); box("latch-hook", (.010, .012, .030), (lx, ly - .02, lz), metal, .003)

    # the face rest, just past the head
    cx, cy, cz = EYE.on(426, 408, z=.578)
    rest = brushed_mat("rest", "rest", (0.29, 0.268, 0.265), 0.6, scale=4, fill=40, seed=62, amount=.05, size=(26, 6))

    def ring(u, v):
        a, q = u * 2 * math.pi, v
        rho = .10 + .90 * q
        h = max(0, 1 - ((rho - .60) / .41) ** 2) ** .55 * .062 + .004
        return (cx - 0.202 * rho * math.cos(a), cy + 0.158 * rho * math.sin(a), cz + h - math.exp(-((a - 1.72 * math.pi) / .10) ** 2) * .012 * q)
    head = [grid("face-rest", 72, 18, ring, rest, (3, .4)),
            grid("face-rest-under", 72, 6, lambda u, v: (cx - 0.202 * (1 - .98 * v) * math.cos(u * 6.2832), cy + 0.158 * (1 - .98 * v) * math.sin(u * 6.2832), cz + .004 - .030 * min(1, v * 4)), rest, (3, .4))]
    see_uv(head, EYE, AREAS["rest"])
    box("rest-arm", (.10, .26, .018), (cx, cy - .13, cz - .045), frame, .004)

    # a towel at the head, a striped cover over the middle
    stack = folded("towel-table", .50, .335, brushed_mat("towel-table", "towel", (0.60, 0.56, 0.555), scale=4, fill=90, seed=5, amount=.05, size=(26, 5), grain=.08), 3, .0290, seed=9, wave=.003, square=.6)
    see_uv(move(stack, (1.297, .905, top - .009), 6), EYE, AREAS["towel"]); tag(stack, texel=3)
    bed = (x0, x1, top)

    def run(px):
        q = EYE.over_bed(bed, px, .015, r=.055)
        return edge(q + [(q[-1][0] + .5, q[-1][1])])
    m = brushed_mat("cover", "cover", (0.545, 0.505, 0.485), scale=2.4, fill=420, seed=19, amount=.07, size=(100, 5), grain=.07)
    cover = spread("cover", bed, 0.335, 0.30, run(LEFT), run(RIGHT), m, lambda S, Y, T: .004 * np.sin(T * 19 + 2.2 * np.sin(T * 11 + S * 4)) * np.clip((.05 - S) / .4, 0, 1), lift=.012, nx=130, ny=60, thickness=.009, r=.055)
    see_uv(cover, EYE, AREAS["cover"]); tag(cover, texel=2.5)


# -- the shelf unit -------------------------------------------------------------------------------------


def glowing(name, color, kit, **k):
    """A drawing shown as it is, with no light falling on it: for glass and wax lit from inside."""
    return mat(name, (0, 0, 0), .6, emit="image", emit_strength=1.0, image=drawn(color, kit["area"], kit["strokes"], scale=5, grain=.02, **k))


def bottle(h, r, material):
    """An amber bottle with a black pump. Origin at the bottom."""
    b = h * .68
    return [lathe("bottle", [(0, 0), (r * .90, 0), (r, .005), (r, b * .74), (r * .96, b * .84), (r * .82, b * .93), (r * .60, b * .985), (r * .56, b), (r * .60, b + .002), (r * .60, b + h * .13), (r * .38, b + h * .145), (r * .34, h - h * .035), (r * .46, h - h * .03), (r * .46, h - .003), (0, h)],
                  (0, 0, 0), material, 28, 60)]


def unit():
    x0, x1, y0, y1, top = UNIT
    m, dark = mat("unit-wood", (1, 1, 1), .55, image=turned(tex.wood((0.245, 0.23, 0.228), .72, 7, grain=9))), mat("unit-inside", (0.13, 0.12, 0.125), 0.8)
    lit, dim = (mat(n, (0, 0, 0), .5, emit=c, emit_strength=1.0) for n, c in (("unit-edge", (.55, .44, .37)), ("unit-edge-dim", (.36, .30, .27))))
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    lid = box("unit-top", (w, d, .036), (cx, cy, top - .036), brushed_mat("unit-top", "unit-top", (0.37, 0.325, 0.30), 0.55, scale=3.4, fill=60, seed=7, amount=.04, size=(90, 3)), .004, base=True)
    see_uv(lid, EYE, AREAS["unit-top"])
    for x in (x0 + .018, x1 - .018):
        box("unit-side", (.036, d, top - .036), (x, cy, 0), m, .003, base=True)
    box("unit-shelf", (w - .07, d - .02, .030), (cx, cy + .01, .262), m, .003, base=True)
    box("unit-back", (w - .07, .012, top - .06), (cx, y1 - .01, .02), dark, base=True)
    box("unit-drawer", (w - .078, .02, .205), (cx, y0 + .016, .045), m, .003, base=True)
    box("unit-plinth", (w - .07, d - .03, .036), (cx, cy + .012, 0), m, base=True)
    rims = [edge_line([(x0, y0, top - .001), (x1 - .001, y0, top - .001)], lit, .0017), edge_line([(x1 - .001, y0, top - .001), (x1 - .001, y1, top - .001)], dim), edge_line([(x0 + .04, y0 + .011, .2915), (x1 - .04, y0 + .011, .2915)], dim, .0015)]
    quiet_bulbs(tag(rims, light="none", nolight=1))
    white, grey = brushed_mat("towel-white", "shelf", (0.62, 0.585, 0.595), scale=4, fill=300, seed=7, amount=.05, size=(5, 3), grain=.15), towelling("towel-grey", (0.27, 0.262, 0.275), 8)
    for k in range(2):
        see_uv(move(tag(folded(f"shelf-towel{k}", .245, .25, white, 2, .030, seed=20 + k, square=.8, wave=.002), texel=2), (.441 - .004 * k, y0 + .224, .294 + k * .0605), 11 - k), EYE, AREAS["shelf"])
    for k in range(5):
        s, t = (1, .0110) if k < 4 else (.84, .0150)
        move(tag(folded(f"shelf-cloth{k}", .185 * s, .20 * s, grey, 2, t, seed=30 + k, wave=.0015, square=1), texel=2), (.708 - .005 * (k % 2), y0 + .215, .294 + k * .0225), 4 - 3 * (k % 3))

    c, s = math.cos(math.radians(-21)), math.sin(math.radians(-21))
    at = lambda px, y: (EYE.on(px, 400, y=y)[0], y, top)
    lx, ly, _ = at(33, 1.80)
    move(quiet_bulbs(desk_lamp(h=.773, reach=.156, shade=.115, turn=-21, light=False, face=3, foot=.094, behind=.022)), (lx + .022 * c, ly + .022 * s, top))
    amber, wax = glowing("amber", (0.175, 0.115, 0.09), BOTTLES), glowing("wax", (0.80, 0.625, 0.50), WAX)
    glass = []
    for px, y, h, r in ((58, 1.89, .165, .032), (86, 1.845, .207, .035), (118, 1.80, .211, .035)):
        glass += move(bottle(h, r * .9, amber), at(px, y))
    waxen = []
    for px, y, h, r in ((152, 1.77, .127, .049), (187, 1.75, .064, .035)):
        o = move(quiet_bulbs(candle(r, h, glass=False, light=.30)), at(px, y))
        o[0].data.materials.clear(); o[0].data.materials.append(wax)
        waxen.append(o[0])
        x, y, _ = at(px, y)
        core.glow((x, y, top + h + .02), .20, "#ffcf9c", .22)
    see_uv(glass, EYE, BOTTLES["area"]); see_uv(waxen, EYE, WAX["area"])
    quiet_bulbs(tag(glass + waxen, light="none", nolight=1))


def build():
    ambient((0.525, 0.525, 0.56), 1.0)
    room(); table(); unit()
    area("window-light", (W / 2 - 0.12, -0.1, 1.8), (0.8, -0.1, 0.5), (0.64, 0.61, 0.82), 13, (2.4, 1.7))
    mouth = EYE.on(105, 190, y=1.75)
    core.glow((mouth[0], 1.74, 1.12), .42, "#ffbf8c", .13)
    spot("lamp", (mouth[0], 1.72, 1.13), (mouth[0] + .04, 1.70, .6), GLOW, 20, 125, 1.0, .10)
    extra = [spot("lamp-wall", (mouth[0] - .08, 1.70, 1.06), (mouth[0] - .10, D / 2, .84), GLOW, 13, 84, 1.0, .06),
             spot("lamp-spill", (0.35, 0.95, 1.25), (0.95, 0.95, 0.5), GLOW, 12, 125, 1.0, 0.3),
             spot("shelf-fill", (0.10, 0.75, 0.75), (0.45, 1.7, 0.36), (1.0, .95, .92), 2.5, 60, 1.0, 0.3),
             area("curtain-edge", (2.02, 0.94, 1.35), (2.33, 1.20, 1.35), (0.76, 0.73, 0.87), 1.5, (0.08, 2.0))]
    for l in extra:
        l["nolight"] = 1
        l.data.use_shadow = l.name != "lamp-wall"
    stool = wood("stool-wood", (0.20, 0.165, 0.15), 8)
    lathe("stool-seat", [(0, .43), (.17, .43), (0.190, .445), (0.190, .47), (.165, .485), (0, .49)], (0.1, -1.1, 0), mat("stool-pad", (0.22, 0.21, 0.22), 0.6), 36)
    for a in (45, 135, 225, 315):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        tube("stool-leg", [(0.1 + .11 * c, -1.1 + .11 * s, .43), (0.1 + .17 * c, -1.1 + .17 * s, 0)], .014, stool, 10, smooth_path=False)
    move(chest(1.3, 0.42, 0.85, 3, 2, wood("chest-wood", (0.275, 0.225, 0.205), 7)), (-1.2, -D / 2, 0), 180)
    someone("table-edge", (0.86, 0.62, 0.62), (-0.5, -0.5), "sit", ("sitting on the table", "relaxing", "talking", "resting", "massage"))
    someone("behind-table", (2.05, 1.15, 0), (0.9, 0.2), "stand", ("giving a massage", "folding towels", "getting ready"))
    someone("window", (2.05, 0.78, 0), (2.6, -0.3), "stand", ("looking at the pool", "watching the rain", "thinking"))
    hero(*HERO)
    return {"look": {"brush": 0, "ink": 0.8, "pen": 1, "bloom": 0.45, "grain": 0.008, "neutral": 0.5}, "key": {"power": 3.0, "side": -1, "color": "#ffd4b0"}, "rim": {"from": [4, 2.6, -2], "color": "#9a8fd8", "power": .4}}
