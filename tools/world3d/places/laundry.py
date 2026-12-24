"""Laundry: two dark front-loaders under a timber counter, folded towels in the lamp's pool, a pipe
rack with a robe and two pale dresses, and the garden door standing open on a wet night."""

import math

import numpy as np

from kw3d import tex
from kw3d.bedding import cloth_mat
from kw3d.core import *
from kw3d.fixtures import bottle, downlight, map_uv
from kw3d.living import *
from kw3d.outlook import Sheet, round_card
from kw3d.plants import bush, leafy_tree, tufts, turf
from kw3d.props import *
from kw3d.ways import doorway

W, D, H = 5.8, 4.9, 2.65
HERO = ((-1.062, -0.269, 1.143), (1.432, 1.398, 1.143), 28.03, (-0.0347, -0.0834))
EYE = Eye(HERO)
TOP = 0.923                     # the counter
FRONT, BACK = 1.83, D / 2       # its front edge, the wall behind
END = 1.826                     # its right-hand end
NIB = (2.715, 1.773)            # the wall steps in here before the glass
GLASS = (-1.30, 1.773, 2.20)    # the glazed side: from y, to y, head height
HINGE = 1.676
HALL = (-2.36, -1.46)           # the hallway's door in the left wall, y from and to
POST = (EYE.on(1123, 300, "x", W / 2)[1], EYE.on(1102, 300, "x", W / 2)[1])      # between the doorway and the big pane


def materials():
    return {"wall": mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.40, 0.385, 0.40), 1, 0.07)),
            "ceil": mat("ceiling", (1, 1, 1), 0.95, image=tex.plaster((0.44, 0.42, 0.43), 4, 0.06)),
            "top": mat("counter", (1, 1, 1), 0.40, image=veneer((0.185, 0.160, 0.148), 12, 1024, 0.38)),
            "case": mat("cabinet", (1, 1, 1), 0.55, image=veneer((0.205, 0.180, 0.168), 13, 1024, 0.20)),
            "skirt": mat("skirting", (0.44, 0.42, 0.44), 0.6),
            "frame": mat("window-frame", (0.130, 0.128, 0.148), 0.45, 0.2),
            "leaf": mat("garden-door", (0.272, 0.266, 0.296), 0.5, 0.1)}


def wet_glass():
    """Rain on the panes, strung down in broken trails."""
    return mat("rain-glass-thin", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=.85, strings=1.0)


def grain_along(o, scale=1.0):
    """Turn a veneer so that its grain runs with the length of a board lying along X."""
    map_uv(o, scale)
    for q in o.data.uv_layers["UVMap"].data:
        q.uv = (q.uv[1], q.uv[0])
    return o


# -- the room ---------------------------------------------------------------------------------------------


def shell(m):
    floor = mat("floor", (1, 1, 1), 0.38, image=long_boards((0.335, 0.262, 0.238), 5, 7, 1024, 0.50, 0.16, 0.55, .60), fx="wet", wet=1.0, wetblur=1.6, ripple=0.0)
    f = mesh_obj("floor", [(-W / 2, -D / 2, 0), (W / 2 + .1, -D / 2, 0), (W / 2 + .1, D / 2, 0), (-W / 2, D / 2, 0)], [(0, 1, 2, 3)], floor)
    map_uv(f, (1 / 2.4, 1 / 0.95))
    for q in f.data.uv_layers["UVMap"].data:
        q.uv = (q.uv[1], q.uv[0])                          # boards run toward the garden
    c = mesh_obj("ceiling", [(-W / 2, -D / 2, H), (W / 2, -D / 2, H), (W / 2, D / 2, H), (-W / 2, D / 2, H)], [(3, 2, 1, 0)], m["ceil"])
    box_uv(c, .4); ghost(c)
    w, s = m["wall"], m["skirt"]
    wall_run("wall-back", (-W / 2, D / 2), (NIB[0], D / 2), H, w, skirting=s, skirt_h=.11)
    wall_run("wall-nib", (NIB[0], D / 2), NIB, H, w, skirting=s, skirt_h=.11)
    pale = mat("nib-face", (1, 1, 1), 0.95, image=tex.plaster((0.44, 0.418, 0.424), 6, 0.05))
    wall_run("wall-nib-face", NIB, (W / 2 + .06, NIB[1]), H, pale, skirting=mat("skirting-pale", (0.52, 0.49, 0.495), 0.6), skirt_h=.11)
    wall_run("wall-over-glass", (W / 2, GLASS[1]), (W / 2, GLASS[0]), H, w, z0=GLASS[2])
    wall_run("wall-right", (W / 2, GLASS[0]), (W / 2, -D / 2), H, w, skirting=s)
    wall_run("wall-front", (W / 2, -D / 2), (-W / 2, -D / 2), H, w, skirting=s)
    a, b = HALL
    wall_run("wall-left", (-W / 2, -D / 2), (-W / 2, D / 2), H, w, [(a + D / 2, b + D / 2, 0, 2.12)], skirting=s)
    timber = mat("door-timber", (1, 1, 1), 0.55, image=veneer((0.185, 0.155, 0.150), 31))
    doorway("hallway", (-W / 2, (a + b) / 2, 0), 90, timber, mat("door-trim", (0.17, 0.15, 0.155), 0.55),
            mat("nook-wall", (.36, .34, .345), .95), mat("nook-floor", (.30, .205, .15), .6), b - a, 2.12, "right")


def glazed_side(m):
    """Frame, post and threshold of the garden side; the door is hinged at the nib and stands open."""
    f = m["frame"]
    y0, y1, h = GLASS
    x = W / 2
    box("glass-head", (.12, y1 - y0, .07), (x + .02, (y0 + y1) / 2, h - .07), f, .004, base=True)
    box("glass-sill", (.13, y1 - y0, .030), (x + .02, (y0 + y1) / 2, 0), f, .004, base=True)
    box("glass-track", (.05, y1 - y0, .042), (x + .045, (y0 + y1) / 2, 0), f, .003, base=True)
    box("post", (.11, POST[1] - POST[0], h), (x + .02, (POST[0] + POST[1]) / 2, 0), f, .004, base=True)
    box("post-hinge", (.11, y1 - HINGE - .012, h), (x + .02, (y1 + HINGE + .012) / 2, 0), f, .004, base=True)
    box("post-lip", (.03, .020, h), (x + .02, HINGE + .004, 0), f, .003, base=True)
    box("post-end", (.11, .07, h), (x + .02, y0 + .035, 0), f, .004, base=True)
    box("pane-bottom", (.07, POST[0] - y0, .040), (x + .03, (y0 + POST[0]) / 2, .03), f, .004, base=True)
    for a, b, z0 in ((y0 + .07, POST[0], .070),):
        g = mesh_obj("big-pane", [(x + .03, a, z0), (x + .03, b, z0), (x + .03, b, h - .07), (x + .03, a, h - .07)], [(0, 1, 2, 3)], wet_glass(), [(b - a, 0), (0, 0), (0, h), (b - a, h)])
        g.visible_shadow = g.visible_diffuse = False
        tag(g, light="none", fx="rainglass")
    # where the metal turns, it catches the night
    edge = catch("frame-edge", (.185, .180, .215)); dim = catch("frame-edge-dim", (.115, .112, .135))
    lines = [("a", (x - .036, POST[0] - .004, .07), (x - .036, POST[0] - .004, h)), ("a", (x - .006, y0, .071), (x - .006, POST[0], .071)), ("b", (x - .046, y0, .031), (x - .046, y1, .031)),
             ("b", (x - .036, POST[1], .03), (x - .036, POST[1], h)), ("b", (x - .036, HINGE + .02, .03), (x - .036, HINGE + .02, h))]
    tag([tube("frame-line", [p, q], .0020, edge if k == "a" else dim, 4, False) for k, p, q in lines], light="none")
    leaf, pane = garden_door(.615, 1.875, m["leaf"], .852, (.135, .786), wet_glass())
    move([*leaf, pane], (x + .055, HINGE, .030), -5)
    leaf += move(tag([tube("lever-glint", [(.560, -.0795, z), (.480, -.0795, z - .003)], .0026, catch("lever-glint", (.46, .44, .47)), 4, False) for z in (.813, .895)], light="none"), (x + .055, HINGE, .030), -5)
    movable([*leaf, pane], "door-backyard", "hinge", (x + .055, HINGE, .030), .9, closed=-1.484)
    way_out("backyard", (x + .02, (POST[1] + HINGE) / 2, 0), (x - 1, (POST[1] + HINGE) / 2 - .1, 0), "door-backyard")
    tag(tube("frame-line", [(x + .040, HINGE + .010, .05), (x + .040, HINGE + .010, 1.86)], .0022, edge, 4, False), light="none")      # the crack along the hinges


# -- counter and machines -----------------------------------------------------------------------------------


def counter(m):
    x0 = -1.50
    o = grain_along(box("counter", (END - x0, BACK - FRONT, .045), ((x0 + END) / 2, (FRONT + BACK) / 2, TOP - .045), m["top"], .004, base=True), 1.1)
    o.data.materials.append(mat("counter-front", (1, 1, 1), 0.5, image=veneer((0.182, 0.160, 0.152), 12, 1024, 0.38)))
    for q in o.data.polygons:
        q.material_index = int(q.normal.z < .5)
    z = TOP - .045
    dark = mat("counter-shadow", (0.05, 0.048, 0.055), 0.9)
    box("counter-back", (END - x0 - .04, .02, z), ((x0 + END) / 2, BACK - .02, 0), dark, base=True)
    for x, t in ((END - .025, .042), (.391 + .012, .024), (x0 + .012, .024)):
        map_uv(box("counter-end", (t, BACK - FRONT - .012, z), (x, (FRONT + BACK) / 2 + .006, 0), m["case"], .003, base=True), 1.3)
    c = (.33, .285, .265)
    gloss_pipe("counter-lip", [(x0, FRONT - .001, TOP - .001), (END, FRONT - .001, TOP - .001)], .0012, EYE.at, ((0, c), (1, c)), ((0, .5), (.50, 1), (.62, .95), (.72, .5), (.85, .38), (1, .42)), 4)
    # cupboards left of the machines
    xs = [x0 + .026, -.88, -.25, .385]
    for a, b in zip(xs, xs[1:]):
        map_uv(box("cupboard", (b - a - .004, .020, z - .115), ((a + b) / 2, FRONT + .024, .100), m["case"], .002, base=True), 1.3, (a * 3, 0))
    box("cupboard-kick", (xs[-1] - xs[0], .02, .10), ((xs[0] + xs[-1]) / 2, FRONT + .07, 0), dark, base=True)
    box("cupboard-gap", (xs[-1] - xs[0], .01, .02), ((xs[0] + xs[-1]) / 2, FRONT + .04, z - .02), dark, base=True)
    for i, x in enumerate((.770, 1.445)):
        name = ("washer-left", "washer-right")[i]
        parts = move(washer(.637, .859, .53, 1), (x, FRONT + .040, .008))
        movable([o for o in parts if o.name.startswith("door-")], name, "hinge", (x - .285, FRONT + .036, .467), -1.9)
        usable("washer", (x, FRONT, .47), (x - .1, 1.05, 0), name, name)
    soft_pool(EYE, (30, 350, 330, 380), TOP + .0006, (.80, .62, .50), .34)             # the lamp lying on the varnish


def lamp():
    """The black desk lamp, a little under life size."""
    k, y = .88, 2.318
    move(table_lamp(.71, .200, .122, (k, k, k), .10, turn=1, face=12), (EYE.on(20, 200, "y", y)[0] + .045 * k, y, TOP))
    # one light under the shade, straight down: the edge of its cone draws the arc on the wall
    b = EYE.on(146, 144, "y", BACK - .31)
    spot("lamp", b, (b[0], b[1], TOP), (1, .825, .70), 48, 149, .46, .025)
    point("lamp-spill", (b[0] + .10, b[1], b[2]), (1, .86, .74), 2.4, .10)


def towels():
    """Three thick towels, their folded ends to the left."""
    z, y0, y1 = TOP, 2.00, 2.25
    for i, (x0, x1, h, n, tone) in enumerate(((168, 428, .086, 2, (.405, .380, .376)), (182, 422, .064, 1, (.395, .371, .368)), (197, 411, .070, 1, (.415, .388, .382)))):
        a, b = EYE.on(x0, 320 - i * 30, "y", y1)[0], EYE.on(x1, 320 - i * 30, "y", y0)[0]
        o = thick_towel(b - a, y1 - y0, h, mat(f"towel-{i}", (1, 1, 1), .95, image=crinkle(tone, 3 + i)), n, 5 + i,
                        ends=mat(f"towel-end-{i}", (1, 1, 1), .95, image=crinkle(tuple(.80 * c for c in tone), 13 + i)))
        o = [box_uv(q, 3.2) for q in o]
        for q in o:                                        # they bulge in the middle and sag at the ends
            for v in q.data.vertices:
                x, up = v.co.x / (b - a) * 2, v.co.z / h
                v.co.z += up * h * (.07 * math.cos(x * 1.5 + i) - .13 * abs(x) ** 4 + .035 * math.sin(x * 5 + i * 2))
                v.co.y -= .010 * math.sin(up * math.pi) * math.cos(x * 2.4 + i) + .004 * math.sin(x * 7 + i)
        move(o, ((a + b) / 2, (y0 + y1) / 2, z), (-1.5, 1, 0)[i])
        z += h - .002


def wall_picture():
    a, b = EYE.on(228, 100, "y", BACK), EYE.on(461, 100, "y", BACK)
    low = EYE.on(467, 166, "y", BACK)[2]
    w, h = b[0] - a[0], .95
    line = mat("frame-line", (0, 0, 0), .5, emit=(.15, .14, .15), emit_strength=1.0)
    o = picture(w, h, ink_print(21, 640, 860, hi=(.50, .47, .475)), mount=.082, frame=.020, depth=.035, seed=121, mount_color=(.50, .465, .485))
    for e in (.0195, .0015):                               # a bevel on the frame
        x, z = w / 2 - e, h / 2 - e
        o.append(tag(tube("frame-line", [(-x, -.0355, -z), (x, -.0355, -z), (x, -.0355, z), (-x, -.0355, z), (-x, -.0355, -z)], .0011, line, 5, smooth_path=False), light="none"))
    move(o, ((a[0] + b[0]) / 2, BACK - .001, low + h / 2))
    shade = mat("picture-shade", (1, 1, 1), 1.0, image=soft_shade(.42), alpha_image=True)
    x0, x1, z0, z1 = a[0] - .055, b[0] + .010, low - .050, low + h
    q = tag(mesh_obj("picture-shade", [(x0, BACK - .0012, z0), (x1, BACK - .0012, z0), (x1, BACK - .0012, z1), (x0, BACK - .0012, z1)], [(0, 1, 2, 3)], shade, [(0, 0), (1, 0), (1, 1), (0, 1)]), light="none")
    q.visible_shadow = q.visible_diffuse = False


@tex.cached
def rack_shadow(w=300, h=460):
    """What the rail and the clothes throw on the wall: two soft steps, darker near the cloth."""
    from PIL import Image, ImageDraw, ImageFilter
    out = np.zeros((h, w))
    for grow, blur, k in ((0, 5, .26), (34, 9, .16)):
        im = Image.new("L", (w, h), 0); d = ImageDraw.Draw(im)
        d.polygon([(62 - grow, 470), (88 - grow, 240), (104 - grow, 130), (128 - grow, 96), (300, 84), (300, 470)], fill=255)
        d.line([(74 - grow, 470), (74 - grow, 22), (120 - grow, 12)], fill=170, width=9)
        out += np.asarray(im.filter(ImageFilter.GaussianBlur(blur)), float) / 255 * k
    rgba = np.zeros((h, w, 4)); rgba[..., :3] = (.02, .018, .025); rgba[..., 3] = out * np.clip((h - np.arange(h)) / 60, 0, 1)[:, None]
    return Image.fromarray((np.clip(rgba, 0, 1) * 255).astype(np.uint8), "RGBA")


# -- the rack ----------------------------------------------------------------------------------------------


ROBE, SLEEVE = (.146, .138, .152), (.155, .146, .168)
DRESS, SHADOW = (.630, .555, .540), (.30, .28, .285)


def rack():
    """The rail, and what hangs on it. Every sheet of cloth is traced in the painting's own pixels."""
    y = 1.912
    x0, x1 = EYE.on(610, 200, "y", y)[0], EYE.on(778, 200, "y", y)[0]
    z, stay = EYE.on(700, 50.5, "y", y)[2], EYE.on(607, 14, "y", y)[2]
    wall = EYE.on(543, 24, "y", BACK)
    eye = tuple(EYE.at - (x0, y, 0))
    move(pipe_rack(eye, x1 - x0, z, stay, (wall[0] - x0, BACK - y, wall[2])), (x0, y, 0))
    hooks = [EYE.on(px, py, "y", y) for px, py in ((634, 38), (671, 46), (706, 53), (734, 59))]
    for (x, _, zz), (nx, ny) in zip(hooks, ((630, 63), (667, 68), (702, 77), (730, 84))):
        e = EYE.onto(np.array([nx]), np.array([ny]), (x, y), -80)[0]
        w = np.array([(x, y - .015, zz - .004), (x, y - .012, zz + .012), (x, y + .004, zz + .018), (x, y + .016, zz + .004), (x, y + .010, zz - .018), (e[0], e[1], e[2] + .022), (e[0], e[1], e[2] - .01)])
        gloss_pipe("hook", w, .0021, EYE.at, smooth=True, seg=8, res=5)
    for i, (x, _, _) in enumerate(hooks):
        hanger_arms(i, x, y)
    robe_cloth(hooks[0][0], y)
    dresses(hooks[2][0], hooks[3][0], y)
    bulk("robe-top", (hooks[0][0], y), [((584, 112), (674, 106)), ((588, 170), (672, 170)), ((588, 232), (672, 231))], .075, ROBE)
    bulk("robe-skirt", (hooks[0][0], y), [((587, 236), (672, 235)), ((579, 330), (682, 330)), ((570, 480), (698, 470)), ((562, 630), (710, 594))], .105, ROBE)
    bulk("dress-a-back", (hooks[2][0] - .01, y), [((702, 112), (726, 118)), ((704, 262), (721, 258)), ((700, 440), (736, 450)), ((700, 636), (743, 634))], .065, (.40, .355, .345))
    bulk("dress-b-back", (hooks[3][0], y), [((752, 111), (770, 115)), ((738, 170), (763, 180)), ((727, 262), (760, 260)), ((735, 400), (770, 400)), ((730, 530), (775, 520)), ((726, 612), (776, 574))], .070, (.58, .51, .50))
    corner = [EYE.on(*q, "y", BACK) for q in ((462, 352), (712, 352), (712, -40), (462, -40))]
    x0, x1, z0, z1 = corner[0][0], corner[1][0], corner[0][2], corner[2][2]
    f = BACK - .0010
    q = mesh_obj("rack-shadow", [(x0, f, z0), (x1, f, z0), (x1, f, z1), (x0, f, z1)], [(0, 1, 2, 3)], mat("rack-shadow", (1, 1, 1), 1.0, image=rack_shadow(), alpha_image=True), [(0, 0), (1, 0), (1, 1), (0, 1)])
    q.visible_shadow = q.visible_diffuse = False
    tag(q, light="none")


def bulk(name, at, rows, deep, color):
    """The far side of a hanging garment, so that it has some body when one walks round the rail: half a tube behind the
    traced sheet. `rows` = pairs of pixels, its left and right edge from the top down."""
    ends = [EYE.onto(np.array([a[0], b[0]], float), np.array([a[1], b[1]], float), at, -80) for a, b in rows]
    along = np.array(ends[0][1] - ends[0][0]); along[2] = 0; along /= np.linalg.norm(along)
    away = np.array([-along[1], along[0], 0]); away *= np.sign(away @ (np.array([*at, 0]) - np.array([EYE.at[0], EYE.at[1], 0])))

    def fn(u, v):
        q = v * (len(ends) - 1); i = min(int(q), len(ends) - 2); q -= i
        a, b = (ends[i][k] * (1 - q) + ends[i + 1][k] * q for k in (0, 1))
        t = u * math.pi
        k = deep * (.75 + .5 * v) * (1 + .16 * math.sin(u * 23 + 2 * math.sin(v * 3)) * v)
        p = (a + b) / 2 - (b - a) / 2 * math.cos(t) * .93 + away * (.004 + k * math.sin(t))
        return tuple(p)
    m = cloth_mat(f"bulk-{name.split('-')[0]}-{color[0]}", color, 71, .95, double=True)
    return tag(grid(name, 26, 18, fn, m, (1.2, 1.6)), light="vertex")


def hanger_arms(i, x, y):
    """Shaped shoulders of black wood."""
    top, low = (([(579, 107), (596, 93), (609, 85), (617, 70), (625, 63), (634, 61), (642, 65), (651, 80), (664, 92), (676, 100)], [(580, 112), (600, 100), (617, 87), (631, 81), (645, 86), (660, 99), (674, 107)]),
                ([(626, 110), (640, 100), (651, 86), (656, 73), (667, 67), (678, 74), (688, 88), (700, 97), (712, 106)], [(630, 113), (645, 104), (656, 91), (668, 86), (680, 91), (696, 104), (710, 111)]),
                ([(687, 88), (692, 80), (700, 76), (709, 77), (716, 84), (724, 95), (737, 102), (750, 111)], [(688, 96), (696, 91), (706, 88), (716, 93), (728, 105), (742, 113), (750, 117)]),
                ([(717, 92), (724, 84), (733, 82), (741, 86), (749, 99), (764, 108), (777, 117), (783, 123)], [(718, 100), (728, 95), (737, 96), (746, 106), (760, 116), (774, 124), (782, 127)]))[i]
    ends = [(top[0], low[0]), (top[-1], low[-1])]
    hung(f"hanger-{i}", EYE, (x, y), -80, (top, low, *ends), [fold([(a + 1, b + 4) for a, b in top], 5, .004, 0, (.1, .1))], (.115, .108, .115), 60 + i, (26, 5), .016, (.1, .2),
         [([(a, b + 1.2) for a, b in top[len(top) // 2:]], 1.0, -2.2)], None, (320, 64), .4, .05)


def robe_cloth(x, y):
    """Crossed front, tied sash, a gathered skirt and wide sleeves."""
    part = lambda name, off, edges, folds, color, seed, **k: hung(f"robe-{name}", EYE, (x - off, y), -80, edges, folds, color, seed, **k)
    part("inside", -.02, ([(582, 109), (600, 117), (625, 119), (650, 117), (665, 105)], [(600, 228), (628, 230), (655, 228)], [(582, 109), (600, 228)], [(665, 105), (655, 228)]),
         [], (.085, .082, .10), 1, n=(8, 8), body=.01, lines=(([(582, 116), (625, 118), (662, 115)], 1.4, -.8), ([(584, 130), (625, 131), (655, 127)], 1.2, .5)), size=(256, 256))
    # skirt first, then what lies over it
    waist, hem = [(585, 235), (628, 238), (674, 235)], [(556, 640), (600, 636), (627, 633), (650, 621), (672, 621), (695, 619), (701, 605), (714, 594)]
    big = [fold([(606, 242), (604, 330), (598, 450), (590, 640)], (5, 14), (.006, .020), .3, (.1, 0)), fold([(631, 244), (632, 300), (636, 420), (640, 625)], (4, 10), (.010, .020), -.4, (.1, 0)),
           fold([(648, 242), (652, 330), (654, 450), (657, 622)], (4, 9), (.004, .022), .45, (.1, 0)), fold([(662, 240), (671, 330), (677, 450), (684, 620)], (4, 10), (.006, .020), -.35, (.1, 0)),
           fold([(670, 240), (683, 330), (695, 440), (707, 598)], (3, 7), (.006, .020), .4, (.1, 0))]
    part("skirt", .0, (waist, hem, [(585, 235), (577, 330), (568, 480), (556, 640)], [(674, 235), (684, 330), (697, 430), (705, 510), (714, 594)]),
         big + falls(waist, hem, 13, 5, (2.6, 5.5), (.005, .012), .55), ROBE, 5, n=(64, 60), body=.05, light=(.62, .75),
         lines=(([(632, 240), (633, 262), (640, 300)], 2.2, .5), ([(664, 616), (690, 617)], 1.2, .4)), tone=lambda u, v: 1.0 + .22 * (u - .45) - .10 * v)
    gather = lambda a, b, n, s: falls(a, b, n, s, (3.2, 2.6), (.007, .006), .9, 5)
    part("left", .016, ([(570, 114), (579, 107), (590, 103)], [(586, 232), (606, 233), (638, 233)], [(570, 114), (573, 150), (579, 190), (586, 232)], [(590, 103), (598, 140), (610, 180), (623, 208), (638, 233)]),
         gather([(573, 116), (589, 108)], [(590, 230), (634, 232)], 9, 11), ROBE, 11, n=(34, 34), body=.03, light=(.58, .70), lines=(([(589, 104), (597, 140), (609, 180), (622, 208), (637, 233)], 1.3, -.55), ([(585, 108), (593, 142), (605, 182), (618, 210), (630, 233)], 1.1, .45)), size=(384, 512))
    part("right", .010, ([(661, 103), (672, 101), (686, 107)], [(612, 233), (640, 233), (674, 231)], [(661, 103), (648, 138), (632, 163), (617, 185), (612, 233)], [(686, 107), (682, 150), (677, 195), (674, 231)]),
         gather([(664, 106), (684, 110)], [(622, 231), (672, 231)], 11, 12), (.150, .143, .163), 12, n=(40, 34), body=.03, light=(.60, .70), lines=(([(661, 104), (647, 138), (631, 163), (617, 185)], 1.3, -.55), ([(667, 105), (653, 142), (638, 175), (627, 205)], 1.1, .5)), size=(448, 512))
    tie = [fold([(586, 232), (628, 234), (671, 231)], 2.5, .006, .2, (.05, .05)), fold([(624, 230), (636, 237), (668, 234)], 1.6, .005, 0, (.2, .3)), fold([(588, 237), (610, 236), (630, 239)], 1.5, .005, 0, (.2, .2))]
    part("sash", .040, ([(585, 228), (628, 230), (673, 227)], [(585, 239), (628, 242), (673, 239)], [(585, 228), (585, 239)], [(673, 227), (673, 239)]), tie, (.135, .128, .150), 13, n=(36, 6), body=.012, light=(.2, .7), size=(512, 96))
    part("knot", .052, ([(624, 229), (631, 228), (638, 231)], [(626, 241), (633, 244), (640, 242)], [(624, 229), (626, 241)], [(638, 231), (640, 242)]), [fold([(626, 231), (636, 241)], 2.4, .006, .3)], (.150, .142, .165), 14, n=(10, 8), body=.016, size=(128, 128))
    # sleeves
    part("sleeve-l", -.006, ([(563, 113), (570, 109), (578, 109)], [(523, 392), (548, 396), (576, 392)], [(563, 113), (556, 150), (548, 215), (538, 285), (523, 392)], [(578, 109), (581, 160), (588, 230), (586, 300), (580, 392)]),
         falls([(565, 114), (577, 112)], [(528, 390), (574, 390)], 8, 21, (2.6, 5), (.005, .014), .9, 3), SLEEVE, 21, n=(34, 40), body=.045, light=(.60, .70), lines=(([(566, 111), (559, 150), (551, 215), (541, 285)], 1.0, -.5),))
    part("cuff", .012, ([(690, 352), (710, 350), (729, 362)], [(698, 409), (704, 421), (711, 411)], [(690, 352), (692, 388), (698, 409)], [(729, 362), (722, 380), (712, 391), (711, 411)]),
         [fold([(700, 360), (700, 390), (704, 418)], (4, 3), .010, .3, (0, 0)), fold([(716, 362), (712, 392)], 4, .008, -.3, (0, .2))], (.095, .092, .118), 23, n=(18, 18), body=.012, light=(.3, .45), lines=(([(691, 354), (693, 388), (699, 409), (704, 420), (711, 411), (712, 391), (728, 366)], 1.1, -.6),), size=(192, 256))
    part("sleeve-r", .045, ([(681, 104), (690, 105), (699, 114)], [(666, 361), (680, 366), (695, 370), (706, 365), (713, 359), (722, 365), (730, 370)], [(681, 104), (678, 160), (675, 225), (670, 295), (666, 361)], [(699, 114), (704, 150), (711, 205), (719, 265), (725, 315), (730, 370)]),
         [fold([(687, 110), (684, 170), (682, 240), (677, 320), (675, 362)], (4, 8), (.008, .018), .5, (.1, 0)), fold([(693, 110), (696, 180), (698, 260), (697, 340), (694, 366)], (3, 9), (.006, .018), -.5, (.1, 0)),
          fold([(697, 116), (706, 200), (713, 290), (718, 362)], (2.5, 6), (.005, .014), .4, (.1, 0)), *falls([(683, 108), (697, 112)], [(670, 360), (728, 364)], 6, 22, (2, 4), (.004, .010), .6, 2)],
         SLEEVE, 22, n=(44, 50), body=.050, light=(.62, .75), lines=(([(697, 113), (703, 150), (710, 205), (718, 265), (724, 315), (729, 368)], 1.0, -.6), ([(668, 356), (692, 354), (713, 338), (728, 348)], 1.2, .55), ([(666, 361), (680, 366), (695, 370), (706, 365), (713, 359), (722, 365), (730, 370)], 1.1, -.4)),
         tone=lambda u, v: .92 + .22 * u)


def dresses(xa, xb, y):
    """Two sleeveless dresses: one mostly hidden by the robe, the paler one belted in front of the post."""
    def part(name, x, edges, folds, color, seed, **k):
        return hung(f"dress-{name}", EYE, (x, y), -80, edges, folds, color, seed, **{"light": (.20, .30), "weave": .006, **k})
    a = xa - .01
    part("a-inside", a + .02, ([(696, 110), (712, 107), (727, 116)], [(704, 262), (712, 266), (724, 256)], [(696, 110), (704, 262)], [(727, 116), (724, 256)]), [], SHADOW, 31, n=(8, 8), body=.01, size=(128, 128))
    part("a-left", a, ([(695, 110), (704, 107), (715, 106)], [(702, 158), (704, 156), (706, 152)], [(695, 110), (699, 135), (702, 158)], [(715, 106), (712, 128), (706, 152)]), falls([(698, 110), (713, 109)], [(702, 155), (706, 152)], 4, 32, (2, 1.5), (.003, .003)), (.44, .39, .375), 32, n=(14, 14), body=.02, size=(192, 256))
    part("a-right", a - .012, ([(713, 112), (720, 111), (728, 118)], [(712, 268), (716, 264), (722, 256)], [(713, 112), (717, 150), (716, 200), (712, 268)], [(728, 118), (729, 160), (733, 205), (735, 232), (722, 256)]),
         [fold([(724, 118), (724, 170), (727, 226)], (2.5, 4), (.006, .008), .4), fold([(718, 122), (721, 180), (717, 260)], 2.6, .005, -.3), fold([(733, 228), (724, 240), (714, 262)], 3, .006, .3)], (.43, .38, .365), 33, n=(20, 30), body=.03,
         lines=(([(727, 118), (728, 160), (732, 205), (734, 231)], 1.0, -.45), ([(713, 124), (725, 118)], 1.3, .35)), size=(224, 512))
    low = [(697, 640), (704, 648), (717, 651), (731, 646), (746, 638)]
    part("a-skirt", a + .004, ([(702, 266), (712, 268), (722, 262)], low, [(702, 266), (698, 340), (698, 440), (700, 540), (697, 640)], [(722, 262), (728, 340), (738, 450), (744, 560), (746, 638)]),
         [fold([(714, 270), (718, 380), (722, 500), (722, 640)], (3, 9), (.004, .014), .4, (.1, 0)), *falls([(704, 268), (721, 265)], [(702, 645), (742, 640)], 4, 34, (3, 7), (.003, .008), .7, 2)], (.43, .385, .372), 34, n=(34, 46), body=.05, light=(.24, .42),
         lines=(([(698, 618), (720, 621), (745, 610)], 1.2, .25), (low, 1.4, -.35)), tone=lambda u, v: np.where(v > .93, .95, 1.0) * (1 + .35 * v))
    b = xb
    part("b-inside", b + .025, ([(727, 122), (740, 116), (754, 112)], [(731, 205), (734, 206), (737, 204)], [(727, 122), (731, 205)], [(754, 112), (737, 204)]), [], (.27, .252, .258), 41, n=(8, 8), body=.01, lines=(([(728, 131), (746, 130)], 1.3, .7),), size=(128, 128))
    part("b-side", b + .012, ([(768, 113), (773, 113), (779, 127)], [(764, 234), (765, 236), (767, 232)], [(768, 113), (764, 170), (764, 234)], [(779, 127), (777, 165), (772, 205), (767, 232)]), [fold([(774, 122), (771, 170), (767, 222)], 3, .006, .3)], (.50, .43, .425), 42, n=(10, 20), body=.02, lines=(([(778, 128), (776, 165), (771, 205)], 1.1, -.45),), size=(128, 384))
    top, low = [(753, 107), (761, 107), (771, 113)], [(725, 260), (742, 260), (762, 258)]
    part("b-front", b, (top, low, [(753, 107), (746, 135), (736, 162), (732, 190), (731, 225), (725, 260)], [(771, 113), (767, 145), (763, 180), (763, 212), (768, 236), (762, 258)]),
         [fold([(760, 110), (754, 150), (745, 200), (740, 256)], (3, 5), (.006, .010), .45, (.05, .1)), fold([(766, 114), (760, 160), (755, 210), (752, 256)], (2.6, 4), (.005, .009), -.4, (.05, .1)), fold([(767, 236), (757, 243), (750, 256)], 2.5, .005, .3),
          *falls(top, [(728, 258), (760, 256)], 4, 43, (2.4, 4), (.003, .005), .9, 3)], DRESS, 43, n=(32, 34), body=.040, lines=(([(753, 108), (746, 135), (736, 162), (732, 190)], 1.0, .35), ([(770, 114), (766, 145), (762, 180), (762, 212), (767, 236)], 1.1, .4)), size=(320, 640),
         tone=lambda u, v: .92 + .16 * u)
    waist = [(723, 266), (742, 267), (762, 264)]
    hem = [(723, 617), (733, 621), (743, 616), (756, 602), (767, 590), (778, 577)]
    part("b-under", b + .02, ([(735, 560), (750, 555), (764, 550)], [(738, 624), (750, 618), (764, 606)], [(735, 560), (738, 624)], [(764, 550), (764, 606)]), [], (.33, .30, .30), 45, n=(6, 6), body=.01, lines=(([(738, 623), (750, 617), (763, 605)], 1.2, -.5),), size=(128, 128))
    part("b-skirt", b, (waist, hem, [(723, 266), (728, 330), (734, 400), (731, 480), (726, 560), (723, 617)], [(762, 264), (767, 320), (772, 400), (775, 470), (777, 530), (778, 577)]),
         [fold([(757, 268), (763, 340), (768, 440), (771, 580)], (3, 5), (.006, .014), .45, (.08, 0)), fold([(748, 268), (750, 340), (755, 440), (757, 600)], (3, 7), (.006, .016), -.4, (.08, 0)), fold([(739, 268), (743, 350), (745, 450), (741, 614)], (2.6, 6), (.005, .016), .4, (.08, 0)),
          fold([(730, 268), (736, 350), (737, 450), (731, 616)], (2.4, 5), (.004, .012), -.3, (.08, 0)), *falls(waist, hem, 4, 44, (2.4, 6), (.002, .006), .6, 2)], DRESS, 44, n=(50, 56), body=.055, light=(.24, .42),
         lines=((hem, 1.2, -.35), ([(761, 266), (766, 320), (771, 400), (774, 470), (776, 530), (777, 577)], 1.2, -.30)), tone=lambda u, v: .86 + .26 * u + .08 * v)
    part("b-belt", b - .030, ([(722, 257), (742, 259), (763, 256)], [(722, 267), (742, 268), (763, 265)], [(722, 257), (722, 267)], [(763, 256), (763, 265)]), [fold([(723, 261), (742, 263), (762, 260)], 2.2, .005, .2, (.05, .05))], (.50, .435, .42), 46, n=(20, 5), body=.012, light=(.1, .4), size=(320, 80))


# -- outside --------------------------------------------------------------------------------------------------


SKY = (-1500, -300, 5100, 620)            # the drawing of the garden in the painting's pixels; past ONWARD it turns on round the house
ONWARD = 1700


@tex.cached
def garden_night(rect, cut, scale=1.0, seed=23):
    """Beyond the lawn: a paling fence with lamps at its foot, next door's roof and lit windows, trees, and the same
    kind of gardens on both sides. `cut` = (x0, x1) is the piece wanted."""
    s = Sheet(rect, scale)
    r = np.random.default_rng(seed)
    more = [x for x in range(int(rect[0]) + 90, int(rect[2]), 260) if not 820 < x < 1420]          # lamps past the painting's edges
    s.sky([(-300, (.20, .20, .245)), (0, (.235, .24, .30)), (110, (.30, .30, .375)), (210, (.36, .355, .435)), (320, (.24, .235, .295)), (600, (.08, .08, .10))], .22, seed, 1.8)

    def town(p):
        p.rect(rect[0], 214, 1160, 290, (.115, .115, .145)); p.rect(1035, 176, 1110, 290, (.135, .135, .17)); p.rect(1062, 160, 1072, 200, (.15, .15, .19))
        x = rect[0]
        while x < rect[2]:
            if not 900 < x < 1900:
                p.rect(x, r.uniform(170, 226), x + r.uniform(40, 110), 290, tuple(r.uniform(.95, 1.15) * c for c in (.12, .12, .152)))
            x += r.uniform(60, 150)
    s.layer(town, 3)
    s.light(lambda p: (p.rect(1068, 164, 1074, 176, (.55, .60, .72)), p.rect(1066, 182, 1084, 189, (.42, .46, .58)), p.rect(1084, 214, 1100, 220, (.55, .38, .30))), 2, 9, .5, .8)
    houses = [(1132, 1750)] + [(x, x + w) for x, w in ((-1250, 560), (-300, 620), (2250, 640), (3300, 560), (4300, 600))]

    def homes(p):
        for a, b in houses:                                # a hipped roof, the wall lit from under its eave
            p.poly([(a - 16, 214), (a + 18, 205), (a + 106, 151), (a + 168, 146), (b - 150, 146), (b - 40, 200), (b + 14, 214)], (.092, .092, .117))
            for k in range(12):
                p.rect(a, 214 + k * 5.6, b, 220 + k * 5.6, tuple(c * (1.30 - .055 * k) for c in (.235, .182, .170)))
            p.rect(a, 212, b, 217, (.20, .165, .16))
    s.layer(homes, 1.0)

    def panes(p):
        for a, _ in houses:
            for x, w, k in ((74, 48, 1), (130, 60, .55), (370, 50, .7)):
                p.rect(a + x - 3, 227, a + x + w + 3, 271, (.10, .085, .085))
                for q in range(5):                         # curtained: paler above, brown below
                    p.rect(a + x, 230 + q * 5, a + x + w, 236 + q * 5, tuple(c * k * (1.0 - .10 * q) for c in (.86, .66, .50)))
                p.rect(a + x + w * .46, 229, a + x + w * .52, 256, (.12, .10, .10)); p.rect(a + x, 256, a + x + w, 268, (.20, .155, .14))
    s.layer(panes, .8)
    s.layer(lambda p: [p.dot(a + 98, 243, 34, (.34, .22, .15), 20) for a, _ in houses], 14, True, .8)

    boards = [(x, 1 + .16 * r.normal()) for x in np.arange(rect[0], rect[2], 11)]

    def fence(p):
        p.rect(rect[0], 276, rect[2], 480, (.05, .042, .048))
        for x, k in boards:
            p.rect(x, 277, x + 9.6, 480, tuple(k * c for c in (.108, .083, .080)))
        p.rect(rect[0], 275, rect[2], 278, (.15, .13, .14))
    s.layer(fence, .7)
    s.layer(lambda p: p.rect(rect[0], 478, rect[2], 640, (.052, .054, .050)), 1.5)            # earth
    glow_ = [(1082, 400, 30, 58, 1.0), (1052, 385, 26, 60, .55), (1010, 325, 30, 34, .35), (1064, 316, 22, 34, .25), (1157, 432, 14, 16, .8), (1254, 380, 26, 52, 1.0)] + [(x, 395, 30, 56, .75) for x in more]
    s.layer(lambda p: [p.dot(x, y, w, (.41 * k, .262 * k, .185 * k), h) for x, y, w, h, k in glow_], 14, True, 1.0)
    s.layer(lambda p: [p.line([(x, 277), (x, 480)], (.040, .034, .040), 1.3) for x, _ in boards], .5)

    def leaf(p, x, y, a, ln, w, c):
        u, v = math.cos(a), math.sin(a)
        p.poly([(x, y), (x + u * ln * .4 - v * w, y + v * ln * .4 + u * w), (x + u * ln, y + v * ln), (x + u * ln * .4 + v * w, y + v * ln * .4 - u * w)], c)

    def boughs(p, x, y, rx, ry, n, color, lamp=None):      # sprays of pointed leaves, the outer ones paler
        for _ in range(n):
            a, q = r.uniform(0, 6.283), r.random() ** .55
            bx, by = x + math.cos(a) * rx * q, y + math.sin(a) * ry * q; to = a + r.normal() * .7 + .35 * math.cos(a)
            ln = r.uniform(16, 30); k = r.uniform(.55, 1.25) * (.72 + .55 * q)
            for i in range(9):
                t = i / 8; px, py = bx + math.cos(to) * ln * t, by + math.sin(to) * ln * t + 5 * t * t
                c = np.array(color) * k * (1 + .55 * t) * r.uniform(.8, 1.25)
                if lamp:
                    c = c + np.array(lamp[3]) * math.exp(-(math.hypot(px - lamp[0], py - lamp[1]) / lamp[2]) ** 2) * r.uniform(.15, 1)
                leaf(p, px, py, to + (-1) ** i * r.uniform(.5, 1.0), r.uniform(6, 11) * (1.1 - .4 * t), r.uniform(1.3, 2.3), tuple(np.clip(c, 0, 1)))
    dark, mid = (.062, .067, .075), (.092, .100, .104)
    crown = [(880, 40, 60, 60), (935, 90, 60, 60), (985, 50, 34, 60), (960, 160, 56, 56), (1000, 118, 30, 28), (1006, 176, 28, 24), (905, 220, 56, 60), (975, 225, 42, 40), (990, 262, 26, 26), (930, 300, 60, 46), (840, 150, 60, 200)]
    s.foliage(crown, dark, 2.7, 1.0, 4, .7, trunk=(930, 250, 936, 470, 6))
    lit_low = (940, 285, 62, (.26, .18, .10))
    s.layer(lambda p: [boughs(p, x, y, rx * .95, ry * .95, int(rx * ry / 90), mid, lit_low) for x, y, rx, ry in crown if x > 860], .35)
    s.layer(lambda p: [boughs(p, x, y, rx, ry, 9, (.115, .124, .128)) for x, y, rx, ry in ((1010, 20, 26, 26), (1016, 70, 24, 22), (1010, 118, 24, 18), (1024, 168, 22, 16), (1008, 205, 30, 20), (1000, 250, 28, 18), (980, 290, 28, 16))], .3)
    far_trees = [x for x in range(int(rect[0]) + 200, int(rect[2]), 520) if not 700 < x < 1500]
    s.foliage([(x + dx, y, 60, 60) for x in far_trees for dx, y in ((0, 130), (-40, 180), (44, 176), (0, 230))], dark, 2.9, .8, 14, .8)
    s.layer(lambda p: [boughs(p, x, 170, 86, 86, 70, mid) for x in far_trees], .4)
    bush_ = (.050, .057, .053)
    s.foliage([(x, 442 + 9 * math.sin(x * .13), 24, 26) for x in range(int(rect[0]), int(rect[2]), 24)], bush_, 2.2, 1.0, 7, .6)
    s.foliage([(1040, 400, 36, 34), (1075, 425, 30, 30), (1010, 420, 34, 34), (985, 390, 26, 30), (1250, 430, 34, 36), (1284, 424, 30, 36), (1222, 446, 26, 22)] + [(x + dx, 424, 46, 38) for x in more for dx in (-24, 30)], bush_, 2.2, 1.1, 8, .5)

    def beds(p):                                           # leaves over that, warm near each lamp
        gold = (.62, .47, .24)
        for x, y, rx, ry, n, lamp in ((1012, 400, 40, 34, 34, (1002, 455, 26, gold)), (1050, 416, 38, 30, 30, (1081, 405, 24, (.66, .42, .24))), (1004, 450, 26, 20, 34, (1002, 455, 21, (.95, .78, .40))),
                                      (1246, 420, 34, 38, 40, (1252, 412, 30, (.74, .52, .28))), (1282, 422, 30, 34, 26, (1258, 412, 30, gold)), (1218, 446, 26, 18, 16, (1252, 418, 30, gold))):
            boughs(p, x, y, rx, ry, n, (.085, .096, .088), lamp)
        for x in more:
            boughs(p, x - 20, 424, 48, 34, 34, (.085, .096, .088), (x, 414, 30, gold)); boughs(p, x + 34, 424, 44, 34, 28, (.085, .096, .088), (x, 414, 30, gold))
    s.layer(beds, .3)
    s.layer(lambda p: [p.dot(x, y, w, (.30 * k, .19 * k, .10 * k), h) for x, y, w, h, k in [(1002, 455, 20, 16, .45), (1081, 405, 18, 28, .6), (1254, 392, 18, 32, .5), (1157, 430, 10, 12, .8)] + [(x, 412, 20, 26, .5) for x in more]], 9, True, 1.0)
    bulbs = [(1020, 304, 3, 1), (1030, 307, 3.2, 1), (1055, 302, 2.8, 1), (1062, 295, 2.0, .8), (1068, 290, 2.2, .8), (917, 281, 2.8, .9), (946, 287, 2.6, .8), (952, 297, 2, .6), (1054, 245, 3.6, .9), (1078, 269, 3.0, .9),
             (1089, 270, 2.4, .7), (1232, 271, 2.0, .7), (1254, 372, 3.0, 1), (1157, 428, 2.8, 1), (1081, 405, 2.8, 1), (1258, 408, 2.0, .9), (1251, 442, 2.0, .9), (1002, 455, 2.4, 1), (996, 446, 1.8, .9), (1010, 449, 1.6, .8)]
    for x in more:
        bulbs += [(x, 408, 2.8, 1)] + [(x + 14 * k, 300 + 7 * math.sin(k * .8), 2.4, .8) for k in range(-5, 6, 2)]
    s.light(lambda p: [p.dot(x, y, q, (k, .74 * k, .50 * k)) for x, y, q, k in bulbs], .8, 8, .7, 1.0)
    k0, k1 = (int(round((q - rect[0]) * scale)) for q in cut)
    return s.image()[:, k0:k1]


WET = (-1500, 470, 5100, 800)


@tex.cached
def wet_garden(rect, cut, scale=.7, seed=6):
    """What the wet pavers give back: slate dusk, and under every lamp a long warm streak torn into level slivers."""
    s = Sheet(rect, scale); r = np.random.default_rng(seed)
    s.sky([(470, (.15, .14, .18)), (560, (.19, .175, .225)), (680, (.18, .165, .21)), (800, (.10, .09, .12))], .25, seed, 1.6)
    lamps = [(1015, .62), (1075, 1.35), (1150, 1.0), (1094, .4), (928, .3), (1197, .3)] + [(x + dx, k) for x in range(int(rect[0]) + 90, int(rect[2]), 260) if not 820 < x < 1420 for dx, k in ((0, 1.0), (70, .45))]
    s.layer(lambda p: [p.dot(x, 600, 9, tuple(.62 * k * c for c in (1, .62, .42)), 74) for x, k in lamps], 12, True)

    def slivers(p):
        for x, k in lamps:
            y = 535.0
            while y < 700:
                w = r.uniform(2, 9) * (.6 + .6 * k); u = x + r.normal() * 3.5; q = min(1, k) * r.uniform(.25, 1) * math.exp(-((y - 600) / 62) ** 2)
                p.poly([(u - w, y), (u - w * .3, y - 1.3), (u + w * .6, y - 1.0), (u + w, y + .4), (u, y + 1.6)], (1.75 * q, 1.08 * q, .66 * q)); y += r.uniform(1.6, 5.5)
    s.layer(slivers, .7, True, 1.0)
    k0, k1 = (int(round((q - rect[0]) * scale)) for q in cut)
    return s.image()[:, k0:k1]


def garden():
    """Wet pavers, then lawn, then the drawing of what lies past it, all the way round the house."""
    edge, x0 = EYE.on(1000, 545, "z", 0)[0], W / 2 + .085
    eye = np.array(EYE.at[:2])
    ring = lambda q, a: tuple(eye + q * np.array([math.cos(a), math.sin(a)]))
    pave = mat("garden-pavers", (1, 1, 1), 0.4, image=tex.tiles((0.255, 0.226, 0.272), 2, 4, 24, 1024, grout=(0.022, 0.020, 0.026), gap=30, vary=0.42, stagger=0.5, veins=0.05, bevel=0.0), alpha=.60)
    south, north = -8.0, 7.0
    p = mesh_obj("garden-pavers", [(x0, south, -.004), (edge, south, -.004), (edge, north, -.004), (x0, north, -.004)], [(0, 1, 2, 3)], pave)
    map_uv(p, 2.1)
    # the lawn runs from the pavers to a curve in front of the fence
    reach, v = 8.25, []
    for y in np.linspace(south, north, 60):
        far = eye[0] + math.sqrt(max(.01, reach ** 2 - (y - eye[1]) ** 2))
        v += [(edge, y, .012), (max(edge + .02, far), y, .012)]
    green = (0.172, 0.205, 0.150)
    g = mesh_obj("garden-lawn", v, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(59)], mat("garden-turf", (1, 1, 1), 0.95, image=turf(green)))
    map_uv(g, 2.6)
    dip = [(*ring(q, a), z) for a in np.linspace(-1.45, 1.45, 48) for q, z in ((reach - .02, .008), (9.62, -.36))]             # a bed that falls away to the fence, out of the painter's sight
    bed = mesh_obj("garden-bed", dip, [(2 * k, 2 * k + 1, 2 * k + 3, 2 * k + 2) for k in range(47)], mat("garden-bed", (.085, .088, .080), .95))
    r = np.random.default_rng(12)                          # blades, thick where the painter looks, thin elsewhere
    seen = np.stack([r.uniform(edge + .03, edge + 4.6, 5200), r.uniform(-1.6, 5.6, 5200)], 1)
    rest = np.stack([r.uniform(edge + .03, edge + 4.6, 1300), r.uniform(-7.5, -1.6, 1300)], 1)
    q = np.concatenate([seen, rest]); q = q[np.hypot(*(q - eye).T) < reach - .05]
    blades = tufts(np.c_[q, np.full(len(q), .008)], .030, .10, (.35, .40, .31), (.42, .46, .32), 11, blades=13)
    parts = [p, g, bed, blades]
    ground = lambda px, py: EYE.on(px, py, "z", 0)[:2]
    for px, py, h, w, n, size, k in ((1000, 470, .34, .60, 50, .17, 21), (1062, 462, .36, .60, 40, .17, 22), (1236, 466, .34, .52, 40, .18, 23), (1272, 662, .30, .34, 46, .19, 24), (986, 540, .24, .36, 44, .15, 25)):
        x, y = ground(px, py)
        parts += move(bush(h, w, n, size, (.105, .125, .098), (.44, .43, .30), k, 9, .36, .34), (x, y, .0))
    for i, y in enumerate((-2.2, -3.9, -5.4, 5.4)):        # and round the corner, where only walkers look
        parts += move(bush(.7, .95, 60, .28, (.105, .125, .098), (.40, .40, .28), 31 + i, 9, .36, .34), (6.4 - .35 * i * (i < 3), y, 0))
    x, y = ground(934, 462)
    parts += move(leafy_tree(3.3, 1.42, 420, .32, (.095, .112, .098), (.36, .38, .29), 5, 2, .22, leaves=10, ratio=.36, bark=(.050, .050, .050), fork=.17), (x, y, 0))
    tag(parts, part="vista")
    low, _, high, _ = SKY
    pieces = lambda draw, rect, *scales: [(a, b, draw(rect, (a, b), k)) for a, b, k in zip((low, 500, ONWARD), (500, ONWARD, high), scales)]
    round_card(HERO, SKY, 9.6, pieces(garden_night, SKY, .6, 1.25, .6), ONWARD, "garden", foot=-.36)
    round_card(HERO, WET, 20, pieces(wet_garden, WET, .5, 1.0, .5), ONWARD, "wet-garden")
    deep = mesh_obj("wet-deep", [(x0 - 3, -26, -6.6), (24, -26, -6.6), (24, 26, -6.6), (x0 - 3, 26, -6.6)], [(0, 1, 2, 3)], mat("wet-deep", (0, 0, 0), 1, emit=(.12, .11, .14), emit_strength=1.0))
    deep.visible_diffuse = deep.visible_shadow = False
    tag(deep, light="none", part="vista")
    area("night-sky", (5.5, 1.0, 5.0), (4.6, 1.0, 0), (0.62, 0.60, 0.82), 46, (4, 9))
    for px, py, w in ((1002, 474, 1.0), (1081, 470, 1.4), (1254, 470, 1.3)):
        x, y = ground(px, py)
        point("garden-lamp", (x - .12, y - .10, .22), (1, .74, .46), 2.4 * w, .05)


# -- the rest --------------------------------------------------------------------------------------------------


def rest_of_room(m):
    """What the painting leaves out: a sink further along the counter, a tall cupboard, basket, ironing board."""
    sink = steel("sink-steel")
    x = -.72
    tag([box("sink-rim", (.50, .42, .004), (x, 2.12, TOP), sink, .002, base=True), box("sink-bowl", (.42, .34, .002), (x, 2.12, TOP + .0035), mat("sink-inside", (.07, .07, .08), .4, .3), base=True)], light="vertex")
    tap = move(gooseneck(.34, .20, (.6, -2.6, .3)), (x, 2.36, TOP))
    movable([o for o in tap if o.name.startswith("tap-lever")], "tap-sink", "hinge", (x + .078, 2.36, TOP + .088), .5, "x")
    usable("tap", (x, 2.2, TOP + .2), (x, 1.40, 0), "tap-sink")
    move(bottle(.036, .15, (.36, .33, .33), pump=True), (x + .33, 2.28, TOP))
    map_uv(box("tall-cupboard", (1.36, .60, 2.32), (-2.20, BACK - .30, 0), m["case"], .004, base=True), 1.3)
    line = mat("counter-shadow", (0.05, 0.048, 0.055), 0.9)
    box("tall-line", (.006, .004, 2.2), (-2.20, BACK - .602, .08), line, base=True)
    for q in (-2.25, -2.15):
        box("tall-grip", (.012, .022, .26), (q, BACK - .612, 1.0), black_metal(), .004, base=True)
    # washing basket with a towel over its edge
    cane = mat("basket", (1, 1, 1), 0.9, image=tex.linen((.34, .275, .23), 51, amount=.35, weave=.3))
    bx, by = -2.30, 1.10
    tag([lathe("basket", [(0, .01), (.20, .01), (.235, .40), (.243, .42), (.228, .42), (.19, .03), (0, .03)], (bx, by, 0), cane, 48)], light="vertex")
    move(thick_towel(.30, .26, .13, mat("towel-1", (1, 1, 1)), 2, 9), (bx, by, .30), 20)
    # ironing board folded against the front wall
    cover = mat("board-cover", (1, 1, 1), 0.95, image=tex.linen((.34, .325, .345), 52, amount=.08))
    b = [box("board", (.36, .035, 1.20), (.55, -D / 2 + .075, .22), cover, .017, 3, base=True)]
    b += [tube("board-leg", [(.55 + s * .15, -D / 2 + .035, .01), (.55 - s * .10, -D / 2 + .035, 1.15)], .010, steel("pipe"), 10, False) for s in (-1, 1)]
    tag(b, light="vertex")
    # the small rug by the door, and a second lamp's worth of light from the ceiling
    x0, x1, y0, y1 = 1.45, 2.27, .35, 1.58
    rug_m = mat("laundry-rug", (1, 1, 1), 0.98, image=worn_rug((0.33, 0.31, 0.335), 0.45, 29, cells=(4, 5)))
    map_uv(box("rug", (x1 - x0, y1 - y0, .010), ((x0 + x1) / 2, (y0 + y1) / 2, 0), rug_m, .004, base=True), 1.1)
    hem = mat("rug-hem", (.46, .43, .46), .95)
    for sz, at in (((x1 - x0, .012), ((x0 + x1) / 2, y1 - .008)), ((x1 - x0, .012), ((x0 + x1) / 2, y0 + .008)), ((.012, y1 - y0), (x0 + .008, (y0 + y1) / 2)), ((.012, y1 - y0), (x1 - .008, (y0 + y1) / 2))):
        box("rug-hem", (*sz, .012), (*at, 0), hem, .003, base=True)
    for q in (-1.4, 1.0):
        move(downlight((0, 0, H), watts=12, angle=105), (q, -1.5, 0))
    # over the ironing board's neighbour: a shelf with soap, jars and a folded pile, and a hamper under it
    y = -D / 2
    map_uv(box("wall-shelf", (1.30, .22, .030), (-1.05, y + .11, 1.42), m["case"], .003, base=True), 1.3)
    for q in (-1.55, -.55):
        box("shelf-arm", (.02, .18, .10), (q, y + .09, 1.32), black_metal(), .003, base=True)
    for q, rad, hh, tone in ((-1.58, .050, .17, (.40, .37, .36)), (-1.44, .040, .22, (.30, .29, .33)), (-1.32, .046, .14, (.44, .38, .34)), (-.52, .055, .19, (.33, .33, .36))):
        tag(lathe("jar", [(0, 0), (rad, 0), (rad, hh * .78), (rad * .62, hh * .88), (rad * .66, hh), (0, hh)], (q, y + .11, 1.45), mat(f"jar-{tone}", tone, .6), 28), light="vertex")
    for i in range(3):
        move(thick_towel(.34 - .02 * i, .18, .060, mat(f"towel-{i}", (1, 1, 1)), 1, 15 + i), (-.92, y + .115, 1.45 + i * .058), 180)
    tag([lathe("hamper", [(0, .01), (.21, .01), (.235, .55), (.243, .57), (.228, .57), (.20, .03), (0, .03)], (-1.05, y + .30, 0), cane, 44), lathe("hamper-lid", [(0, .60), (.10, .598), (.24, .580), (.245, .570)], (-1.05, y + .30, 0), cane, 44)], light="vertex")


def build():
    ambient((0.59, 0.59, 0.60), 1.0)
    m = materials()
    shell(m); glazed_side(m); counter(m); lamp(); towels(); wall_picture(); rack(); garden(); rest_of_room(m)
    area("garden-light", (NIB[0] - .01, .75, 1.30), (1.45, 1.0, .9), (.76, .76, .86), 4.5, (1.6, 1.8))
    soft_pool(EYE, (740, 615, 1400, 800), .0016, (.47, .42, .47), .50)              # the night lying on the varnish
    area("room-light", (-.6, -.6, 2.3), (1.3, 1.9, .7), (1, .93, .88), 13, (1.4, 1.4))
    hero(*HERO)
    someone("machines", (.86, 1.42, 0), (.2, .5), "stand", ("washing", "machines", "folding", "laundry"))
    someone("door", (2.62, .84, .01), (.6, .4), "stand", ("doorway", "rain", "garden", "looking out", "thinking"))
    someone("counter", (1.98, 1.24, 0), (.2, .3), "talk", ("counter", "talking", "lamp", "leaning"))
    usable("lamp", (-.82, 2.32, TOP + .4), (-.60, 1.35, 0))
    usable("towels", (.10, 2.1, TOP + .1), (.10, 1.35, 0))
    usable("clothes", (2.05, 1.912, 1.3), (1.95, 1.10, 0))
    usable("iron", (.55, -D / 2 + .08, .9), (.55, -1.55, 0))
    usable("hamper", (-1.05, -D / 2 + .3, .5), (-1.05, -1.45, 0))
    return {"limits": {"yaw": .8, "left": .30, "up": .30, "down": .12}, "waterLevel": 0.0, "rain": {"size": [3.4, 4, 9], "at": [5.2, 0, -1], "count": 240, "opacity": 0.09}, "probe": [.8, 1.2, -.6], "look": {"neutral": .4, "bloom": .3, "brush": .3},
            "key": {"power": 1.9, "side": -1, "color": "#ffdcc4"}, "rim": {"from": [4, 2.6, -2], "color": "#8f86d8", "power": .4}}
