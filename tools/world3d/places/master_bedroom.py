"""Master bedroom: charcoal linen, the black lamp, three chaos books, rain on the city window."""

import math

from kw3d import outlook, tex
from kw3d.bedding import *
from kw3d.core import *
from kw3d.fixtures import doorway, floor_lamp, picture_mirror
from kw3d.props import *
from places._master_bedroom_cloth import CLOTH

W, D, H = 4.8, 5.2, 2.7
GLOW = (1.0, 0.875, 0.765)         # the lamp, a shade paler than elsewhere
HERO = ((-0.709, 0.624, 0.909), (0.135, 1.160, 0.909), 40.25, (0, -0.079))

EYE = Eye(HERO)
HALL, BATH = -.08, -1.92        # middles of the two doors: y on the left wall, x on the back wall
MULLION = 1.151                 # y of the window's bar in the picture
BED = (0.36, 2.22, 0.56)        # near side, far side, top of the mattress
HEAD, LENGTH = 2.50, 2.14
STAND = (-0.62, 0.0235, 1.424, 2.40, 0.608)       # bedside cabinet: x0, x1, y0, y1, top


def room():
    wall = mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.47, 0.455, 0.478), 1, .17))
    ceil = mat("ceiling", (0.36, 0.35, 0.37), 0.95)
    floor = mat("floor", (1, 1, 1), 0.5, image=turned(tex.planks((0.22, 0.17, 0.155), 8)))
    skirt = mat("skirting", (0.20, 0.20, 0.22), 0.6)
    wy, wz = (-1.99, 1.985), (0.34, 2.62)
    room_shell(W, D, H, wall, floor, ceil, right=[(*wy, *wz)], left=[(HALL - .41, HALL + .41, 0, 2.04)], back=[(BATH - .41, BATH + .41, 0, 2.04)], skirting=skirt)
    picture_wall(EYE, D / 2, H, W / 2, brushed_mat("wall-paint", "wall", (0.47, 0.455, 0.478), 0.95, scale=1.6, fill=0, seed=41, hair=.012), AREAS["wall"])
    span = wy[1] - wy[0]
    win = window(span, wz[1] - wz[0], glass=wet_glass(.8, .6), frame=0.075, split=[(wy[1] - MULLION + 0.75 * i) / span for i in range(4)], mull=0.041)
    move(win, (W / 2 + 0.05, sum(wy) / 2, wz[0]), -90)
    reveal("x", W / 2, wy, wz, 0.10, mat("reveal", (0.16, 0.16, 0.18), 0.7))
    for px, r, c in ((803, .0055, (.22, .215, .275)), (817.5, .0030, (.46, .45, .54))):          # the jamb's two edges, lit from outside
        tag(tube("window-edge", [EYE.on(px, -90, x=W / 2 - .002), EYE.on(px, 338, x=W / 2 - .002)], r, mat(f"window-edge-{px:.0f}", (0, 0, 0), .6, emit=c, emit_strength=1.0), 6, smooth_path=False), light="none")
    view = (560, -260, 1980, 520)
    outlook.around(HERO, view, 9.0, outlook.city(view, 1.4), "city")
    cur = brushed_mat("curtain", "curtain", (0.40, 0.395, 0.415), 0.95, True, scale=2.4, fill=60, seed=21, size=(190, 5), amount=.05)
    drape = see_uv(move(curtain(0.55, 2.68, cur, folds=5, depth=0.010), (W / 2 - 0.075, D / 2 - 0.01, 0.0), -90), EYE, AREAS["curtain"])
    movable(drape, "curtain-left", "slide", (W / 2 - .075, D / 2, 0), -1.35, "depth")
    plain = mat("curtain-far", (1, 1, 1), 0.95, image=tex.linen((0.45, 0.445, 0.465), 21, amount=0.12), double=True)
    movable(move(curtain(0.60, 2.68, plain, folds=5, depth=0.024, seed=9), (W / 2 - 0.075, -1.92, 0.0), -90), "curtain-right", "slide", (W / 2 - .075, -2.5, 0), 1.35, "depth")
    pier = EYE.on(581, 100, y=D / 2)[0]
    box("wall-pier", (W / 2 - pier, .016, H), ((W / 2 + pier) / 2, D / 2 - .008, 0), mat("wall-pier", (1, 1, 1), 0.95, image=tex.plaster((0.41, 0.395, 0.41), 4, .17)), base=True, uv=.4)
    doorway("hallway", (-W / 2, HALL, 0), 90, hinge=1)
    doorway("ensuite", (BATH, D / 2, 0), 0, paint=(.30, .30, .315))
    art = drawn((0.225, 0.22, 0.24), AREAS["print"], CLOTH["print"]["strokes"], wash=CLOTH["print"]["wash"], scale=2.6, fill=160, seed=71, size=(18, 7), amount=.28, grain=.14)
    frame = move(picture(0.95, 0.78, art, seed=71, mount=0.075, mount_color=(0.66, 0.64, 0.67)), (1.655 - 0.475, D / 2 - 0.002, 1.28 + 0.39))
    see_uv(frame[-1], EYE, AREAS["print"])


# -- the bed, drawn after the painting ----------------------------------------------------------------
# Outlines are in the painting's own pixels; the brushwork on each piece is in _master_bedroom_cloth.py.

PILLOWS = {
    "rear-left": dict(
        sides=([(106, 240), (112, 234), (180, 232), (240, 235), (295, 239), (325, 231), (370, 226), (402, 229)], [(402, 229), (422, 249), (440, 273), (452, 300)],
               [(245, 441), (290, 434), (330, 425), (400, 395), (452, 300)], [(106, 240), (118, 272), (145, 321), (160, 350), (190, 391), (205, 407), (226, 431), (245, 441)]),
        plane=(((108, 235), "y", 2.34), ((418, 241), "y", 2.34), ((245, 441), "z", .575)), peak=-.25, front=.13, back=.05,
        seam=None,
        folds=[([(196, 352), (216, 335), (240, 318)], .008, 9), ([(200, 384), (218, 378), (240, 381)], .009, 6), ([(236, 415), (262, 408), (285, 411)], .009, 6)], **CLOTH["rear-left"]),
    "front-left": dict(
        sides=([(216, 298), (245, 291), (280, 286), (350, 284), (385, 275), (425, 273), (440, 275)], [(440, 275), (470, 291), (500, 315), (530, 345), (552, 372), (563, 393)],
               [(390, 454), (440, 433), (500, 409), (563, 393)], [(216, 298), (223, 313), (245, 341), (270, 369), (300, 394), (330, 418), (360, 438), (390, 454)]),
        plane=(((216, 298), "y", 2.13), ((470, 275), "y", 2.13), ((390, 453), "z", .575)), peak=-.10, front=.15, back=.06,
        seam=None,
        folds=[([(333, 386), (346, 365), (372, 350)], .009, 10), ([(379, 420), (392, 395), (412, 357)], .010, 8), ([(370, 412), (386, 400), (406, 374)], -.007, 7), ([(270, 335), (292, 318), (322, 302)], .006, 10)], **CLOTH["front-left"]),
    "rear-right": dict(
        sides=([(405, 226), (440, 229), (480, 236), (520, 236), (570, 233), (597, 233)], [(597, 233), (612, 250), (628, 280)], [(470, 300), (550, 300), (628, 280)], [(405, 226), (430, 256), (470, 300)]),
        plane=(((405, 226), "y", 2.36), ((597, 233), "y", 2.36), ((560, 300), "y", 2.26)), front=.08, back=.05, seam=None, **CLOTH["rear-right"]),
    "far-right": dict(
        sides=([(441, 254), (480, 252), (520, 254), (570, 251), (610, 249), (640, 252), (665, 262)], [(665, 262), (700, 289), (730, 319), (745, 336), (757, 344)], [(520, 372), (640, 370), (757, 344)], [(441, 254), (470, 300), (520, 372)]),
        plane=(((441, 254), "y", 2.28), ((640, 252), "y", 2.24), ((745, 336), "y", 2.04)), front=.10, back=.05, peak=.15, seam=None, **CLOTH["far-right"]),
    "dark": dict(
        sides=([(472, 278), (490, 279), (520, 281), (580, 278), (615, 270)], [(615, 270), (640, 289), (670, 312), (700, 342), (713, 353)], [(580, 392), (610, 392), (660, 378), (713, 353)], [(472, 278), (490, 303), (520, 335), (550, 366), (580, 392)]),
        plane=(((472, 278), "y", 2.14), ((615, 270), "y", 2.10), ((580, 390), "z", .64)), front=.13, back=.06,
        seam=None, **CLOTH["dark"]),
}

AREAS = {"fold": (340, 310, 1040, 770), "duvet": (540, 320, 1420, 770), "throw": (700, 340, 1420, 770), "sheet": (100, 400, 520, 620),
         "headboard": (-60, 100, 660, 460), "print": (275, -130, 510, 118), "curtain": (620, -12, 800, 350), "nightstand": (-60, 430, 400, 740), "booktop": (-60, 440, 300, 510), "wall": (-60, -60, 660, 240)}
FOLD, DUVET, THROW, SHEET, BOOKTOP = (dict(area=AREAS[k], **CLOTH[k]) for k in ("fold", "duvet", "throw", "sheet", "booktop"))

# Ground tones just outside the frame, so that a picture ends quietly there.
BEYOND = {"wall": [(-56, y, (1.0, 1.0, 1.0)) for y in range(-50, 240, 22)] + [(x, -54, (1.0, 1.0, 1.0)) for x in range(-40, 660, 30)],
          "nightstand": [(-55, y, (.70, .72, .74)) for y in range(440, 740, 20)],
          "headboard": [(-50, y, (k, k, k * .95)) for y, k in ((130, .6), (190, .65), (240, 1.0), (290, 1.2), (340, 1.2), (400, .8))]}


def brushed_mat(name, kit, color, rough=0.92, double=False, **k):
    """Plain cloth or wood with the painter's strokes from CLOTH[kit] on it."""
    return mat(name, (1, 1, 1), rough, image=drawn(color, AREAS[kit], CLOTH[kit]["strokes"], wash=CLOTH[kit]["wash"] + BEYOND.get(kit, []), **k), double=double)


# The throw's folds: crest lines from the little peaks on top of the bed, over its edge and down. Each has a height and a
# width (metres).
CRESTS = [
    ([(757, 718), (790, 640), (815, 575), (835, 535), (870, 500), (930, 465), (985, 450), (1060, 428), (1105, 410)], .024, .022),
    ([(825, 488), (830, 515), (838, 532)], .010, .008),
    ([(846, 690), (846, 640), (850, 600), (870, 550), (888, 522)], .018, .013),
    ([(882, 640), (886, 570), (900, 535), (925, 505), (975, 485), (1010, 473)], .020, .018),
    ([(960, 660), (953, 600), (948, 545)], .013, .009),
    ([(955, 700), (1000, 630), (1025, 580), (1050, 545), (1100, 495), (1150, 447), (1210, 443), (1280, 438)], .024, .022),
    ([(1012, 481), (1060, 475), (1110, 467), (1150, 447)], .010, .012),
    ([(1050, 610), (1062, 570), (1075, 540)], .010, .009),
    ([(930, 437), (990, 418), (1023, 392), (1060, 402), (1105, 410)], .030, .022), ([(1023, 392), (1016, 418), (1004, 434)], .016, .012),
    ([(1085, 402), (1142, 384), (1195, 414)], .032, .022), ([(1150, 382), (1190, 370), (1220, 372), (1280, 383)], .034, .024),
    ([(1220, 372), (1210, 392), (1195, 414)], .018, .013), ([(1105, 430), (1160, 425), (1230, 410), (1280, 418)], .014, .014)]


def bed():
    x0, x1, top = BED
    pipe, pipe_dark = mat("piping", (0.56, 0.525, 0.51), 0.8), mat("piping-dark", (0.33, 0.315, 0.31), 0.8)
    board = headboard(-0.75, 2.206, D / 2 - 0.005, 1.16, brushed_mat("headboard", "headboard", (0.40, 0.385, 0.405), scale=1.6, fill=16, seed=33, size=(120, 14), amount=.03, hair=.010),
                     mat("headboard-piping", (0.88, 0.79, 0.78), 0.7), thick=0.095, pipe=.007)
    board[1].name = "headboard-edge"
    for px, c in ((400, (.80, .755, .81)), (520, (.72, .705, .83))):          # its piping turns from lamplight to window light
        board[1].data.materials.append(mat(f"headboard-piping-{px}", c, .7))
        x = EYE.on(px, 170, y=D / 2 - .1)[0]
        for p in board[1].data.polygons:
            if p.center.x > x:
                p.material_index = len(board[1].data.materials) - 1
    see_uv(board[0], EYE, AREAS["headboard"], cut=.12, hold=True)
    mattress, _ = bed_frame(x0, x1, HEAD, LENGTH, top, drawn_cloth("sheet", (0.53, 0.495, 0.478), SHEET, fill=80, seed=31, amount=.06), mat("bed-base", (0.115, 0.108, 0.12), 0.85))
    see_uv(mattress, EYE, SHEET["area"], cut=.15)

    drawn_pillows(EYE, PILLOWS, (0.455, 0.435, 0.435), (0.165, 0.158, 0.158), pipe, pipe_dark, amount=.05, scale=2.8, fill=36, hair=.008)

    far = lambda s: np.clip((s - .7) / .7, 0, 1) * .040            # the far side lies a little higher
    puff = lambda s: 1 - np.abs(2 * np.clip(s / 1.66, 0, 1) - 1) ** 3
    p = lambda pts: EYE.over_bed(BED, pts, lambda s: .072 + far(s))
    head_edge = edge(p([(350, 676), (356, 600), (373, 548), (386, 513), (399, 487), (417, 463), (445, 439), (480, 425), (530, 399), (575, 381), (640, 362), (700, 351)]) + [(1.8, 2.10), (2.4, 2.10)])
    fold_edge = edge(p([(540, 712), (548, 660), (552, 602), (576, 568), (592, 545), (603, 503), (625, 484), (648, 458), (690, 427), (745, 412), (790, 390), (860, 372)]) + [(1.6, 1.50), (2.4, 1.50)])

    def folds(lines, seed, n, rise=0.0):
        """The long folds the painting shows, and a few lazy ones for the rest of the cloth."""
        lines = [(p(px), high, wide) for px, high, wide in lines]

        def relief(S, Y, T):
            h = sum(crest(S, Y, pts, high, wide, fade=.10) for pts, high, wide in lines) + far(S) + rise * np.clip((S - .95) / .5, 0, 1)
            return h + creases(S, Y, n, (0, 1.6, .2, 2.0), .5, .50, .07, .009, np.random.default_rng(seed), .5)
        return relief
    body = spread("duvet", BED, 0.29, 0.30, lambda s: head_edge(s) - .04, lambda s: 0.30, drawn_cloth("duvet", (0.325, 0.312, 0.32), DUVET, scale=1.4, fill=560, seed=32, amount=.10, size=(95, 10)),
                  folds([([(619, 690), (619, 562), (650, 496)], .014, .035), ([(655, 690), (660, 560), (690, 497)], .016, .045), ([(712, 690), (706, 580), (712, 505)], .014, .03),
                         ([(1090, 700), (1130, 600), (1210, 540)], .014, .05), ([(1180, 700), (1240, 600), (1300, 540)], .014, .05)], 5, 26),
                  lift=0.03, crown=0.055, nx=110, ny=88, thickness=0.02, ease=.8)
    fold = spread("fold", BED, 0.30, 0.30, head_edge, fold_edge, drawn_cloth("duvet-fold", (0.385, 0.37, 0.378), FOLD, scale=1.45, fill=500, seed=35, amount=.09, size=(90, 9)),
                  folds([([(410, 640), (440, 565), (500, 470)], .014, .045), ([(470, 660), (500, 560), (560, 480)], .013, .045), ([(516, 680), (522, 590), (560, 510)], .010, .03), ([(600, 392), (720, 385), (860, 380)], -.010, .03)], 6, 8, .028),
                  lift=0.058, crown=0.060, nx=110, ny=48, thickness=0.010, piping=pipe, pipe=.0024, curl=0.10, drop=.018, ease=.8)
    see_uv(body[:1], EYE, DUVET["area"]); see_uv(fold[:1], EYE, FOLD["area"])
    foot_drop(body, BED, .29, .30, lambda s: .30, .34, mat("duvet-foot", (1, 1, 1), .94, image=tex.linen((0.27, 0.26, 0.268), 32, amount=.10), double=True), seed=4)
    tag(body + fold + satin_throw(body, lambda pts: EYE.over_bed(BED, pts, lambda s: .072 + .05 * puff(s) + far(s))), texel=3)


def satin_throw(under, p):
    """The silver satin thrown over the foot of the bed."""
    lines = [(p(px), high, wide) for px, high, wide in CRESTS]
    left = edge(p([(735, 718), (748, 620), (768, 545), (790, 500), (830, 470), (880, 445), (930, 438), (990, 418)]) + [(-.6, 1.17), (.45, .955), (.62, .965), (.70, .90), (.84, .825), (1.02, .825), (1.15, .72), (1.55, .60), (2.4, .50)])
    right = edge(p([(1028, 718), (1050, 640), (1075, 560), (1100, 515), (1160, 497), (1220, 475), (1280, 458)]) + [(-.6, .82), (1.2, .36), (2.4, .32)])

    def folds(S, Y, T):
        h = np.max([crest(S, Y, pts, high, wide) for pts, high, wide in lines], axis=0)
        return h + creases(S, Y, 26, (.5, 1.7, .4, 1.0), 2.4, .30, .035, .006, np.random.default_rng(8), .6)
    out = spread("satin", BED, 0.55, 0.10, left, right, drawn_cloth("silver", (0.41, 0.395, 0.40), THROW, scale=1.6, fill=300, seed=34, amount=.08), folds, lift=0.026, nx=190, ny=115, thickness=0, over=under, ease=1.3)
    see_uv(out[:1], EYE, THROW["area"])
    return out


def cabinet():
    x0, x1, y0, y1, top = STAND
    m = brushed_mat("nightstand", "nightstand", (0.325, 0.292, 0.265), 0.6, scale=2.2, fill=150, seed=6, size=(150, 5), amount=.018, hair=.016)
    plain = mat("nightstand-plain", (1, 1, 1), .6, image=tex.wood((0.235, 0.215, 0.20), .8, 6, grain=6))
    dark = mat("cabinet-gap", (0.05, 0.05, 0.055), 0.9)
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    box("cabinet", (w - .05, d - .03, .112), (cx, cy + .01, top - .142), dark, base=True)
    drawer = [box("drawer", (w - .054, 0.018, .105), (cx, y0 + .010, .470), m, 0.003, base=True)]
    parts = [box("cabinet-top", (w, d, 0.026), (cx, cy, top - .026), m, 0.003, base=True), *drawer,
             box("cabinet-floor", (w - .044, d - .02, .06), (cx, cy, .0), m, base=True), box("cabinet-shelf", (w - .044, d - .02, .012), (cx, cy + .01, .458), m, base=True)]
    parts += [box("cabinet-side", (.022, d, top - .026), (x, cy, 0), m, 0.003, base=True) for x in (x0 + .011, x1 - .011)]
    unseen(see_uv(parts, EYE, AREAS["nightstand"], cut=.1, hold=True), EYE, plain, frame=(-400, -70, 1350, 900))
    drawer += [box("drawer-side", (.012, .52, .075), (x, y0 + .28, .478), plain, base=True) for x in (x0 + .040, x1 - .040)] + [box("drawer-floor", (w - .09, .52, .008), (cx, y0 + .28, .478), plain, base=True)]
    movable(drawer, "drawer-bedside", "slide", (cx, y0, .52), -.34, "depth")
    lit, dim = mat("nightstand-edge", (0, 0, 0), .6, emit=(.47, .41, .37), emit_strength=1), mat("nightstand-edge-dim", (0, 0, 0), .6, emit=(.43, .375, .35), emit_strength=1)
    rims = [edge_line([(x0, y0 - .0004, top - .0015), (x1 - .001, y0 - .0004, top - .0015)], lit, .0012), edge_line([(x1 - .0008, y0 - .0004, .02), (x1 - .0008, y0 - .0004, top - .004)], dim, .0010)]
    quiet_bulbs(tag(rims, light="none", nolight=1))
    box("cabinet-back", (w - .04, .012, .40), (cx, y1 - .012, .06), dark, base=True)
    mat("lamp-base-rim", (0.34, 0.30, 0.28), .4); mat("lamp-base-top", (0.115, 0.10, 0.096), .4)            # darker than the other rooms': it lies right under the light

    move(quiet_bulbs(desk_lamp(h=0.570, reach=0.104, shade=0.082, turn=-28, light=False, face=3, foot=.068)), (0.058, 2.135, top))
    mat("pages", (0.42, 0.40, 0.395), 0.9)
    face, bh = "/usr/share/fonts/truetype/crosextra/Carlito-Regular.ttf", .029
    for i, (t, corner, turn, bw, bd, span) in enumerate([("THE BUTTERFLY EFFECT", (-.240, 1.500), -6.7, .226, .196, (.175, .79)), ("NONLINEAR DYNAMICS", (-.239, 1.500), -7.4, .214, .192, (.17, .80)),
                                                         ("CHAOS AND FRACTALS", (-.243, 1.492), -7.6, .203, .189, (.185, .81))]):
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        parts = book(t, bw, bd, bh, i, (0.052, 0.052, 0.060), size=.44, shine=.40, font=face, at=span, emblems=(.055, .925) if i == 0 else (.925,))
        if i == 2:                                           # its cover lies in the lamplight
            cover = drawn((0.125, 0.12, 0.125), BOOKTOP["area"], BOOKTOP["strokes"], wash=BOOKTOP["wash"], fill=60, size=(60, 6), amount=.05)
            parts.append(grid("book-top", 8, 8, lambda u, v: ((u - .5) * (bw - .003), (v - .5) * (bd - .003), bh + .0004), mat("book-top", (1, 1, 1), .6, image=cover)))
        for o in parts:                                      # the painting has their sides run a little askew
            o.data.transform(Matrix(((1, -.15, 0, 0), (0, 1, 0, 0), (0, 0, 1, 0), (0, 0, 0, 1)))); o.location.x -= .15 * (o.location.y + bd / 2)
        move(parts, (corner[0] + c * bw / 2 - s * bd / 2, corner[1] + s * bw / 2 + c * bd / 2, top + i * .030), turn)
    see_uv(parts[-1], EYE, BOOKTOP["area"])
    # the silver chain and its engraved tag, lying on the top book
    silver = mat("chain-silver", (0.78, 0.76, 0.76), 0.3, 0.2)
    z = top + 3 * .030 + .0012
    q = lambda pts: [EYE.on(*p, z=z) for p in pts]
    loop = q([(159, 482), (140, 480), (110, 475), (82, 471), (72, 466), (78, 460), (96, 456), (120, 459), (150, 465), (178, 471)])
    path = smooth_line(loop, 90)
    tag([box("chain-link", (.0040, .0021, .0014), pt, silver, .0006, 1, rot=(0, 0, a)) for pt, a in path], texel=2)
    a, b, c = q([(176, 471), (195, 468.5), (189, 481)])
    c0, e = (Vector(b) + Vector(c)) / 2, Vector(b) - Vector(a)
    move(tag_plate(silver), (c0.x - e.x * .3, c0.y - e.y * .3, z), math.degrees(math.atan2(e.y, e.x)))


def smooth_line(pts, n):
    """n evenly spaced (point, heading) along a soft curve through pts."""
    from scipy.interpolate import splev, splprep
    P = np.array(pts)
    tck, _ = splprep(P[:, :2].T, s=0, k=3)
    u = np.linspace(0, 1, 600); c = np.stack(splev(u, tck), 1)
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(c, axis=0).T))])
    at = np.interp(np.linspace(0, L[-1], n), L, u)
    x, y = splev(at, tck); dx, dy = splev(at, tck, der=1)
    return [((a, b, P[0][2]), math.degrees(math.atan2(d, c))) for a, b, c, d in zip(x, y, dx, dy)]


def tag_plate(m, w=.026, d=.030):
    """A small engraved plate: a frame with a maze of raised strokes."""
    out = [box("tag-back", (w, d, .0010), (0, 0, 0), mat("tag-dark", (0.10, 0.10, 0.105), .5), .0003, 1)]
    bar = lambda x0, y0, x1, y1: out.append(box("tag-stroke", (max(abs(x1 - x0), .0014) , max(abs(y1 - y0), .0014), .0008), ((x0 + x1) / 2, (y0 + y1) / 2, .0008), m))
    X, Y = w / 2 - .0007, d / 2 - .0007
    for a in ((-X, -Y, X, -Y), (-X, Y, X, Y), (-X, -Y, -X, Y), (X, -Y, X, Y)):
        bar(*a)
    for a in ((-X * .5, -Y * .55, X * .55, -Y * .55), (-X * .5, -Y * .55, -X * .5, Y * .1), (0, -Y * .2, X, -Y * .2), (-X * .5, Y * .1, X * .5, Y * .1),
              (X * .5, Y * .1, X * .5, Y * .6), (-X, Y * .5, 0, Y * .5), (0, Y * .5, 0, Y)):
        bar(*a)
    return out


def rest():
    """What the painting leaves out: a rug, a chest of drawers with a mirror, a chair by the window."""
    rug = mat("rug", (1, 1, 1), 0.98, image=tex.rug((0.30, 0.285, 0.30), 9))
    box("rug", (2.6, 1.7, .012), (0.2, -0.95, 0), rug, .004, base=True, uv=.7)
    wood = mat("chest-wood", (1, 1, 1), 0.6, image=tex.wood((0.30, 0.285, 0.295), 0.88, 6, grain=6))
    move(chest(1.5, 0.45, 0.80, 3, 2, wood), (-0.9, -D / 2, 0), 180)
    move(picture_mirror(0.9, 0.8), (-0.9, -D / 2 + .002, 1.45), 180)
    move(reading_chair(), (1.45, -1.75, 0), 125)
    floor_lamp((2.05, -2.25, 0), watts=26)


def build():
    ambient((0.51, 0.51, 0.535), 1.45)
    room(); bed(); cabinet(); rest()
    area("window-light", (W / 2 - 0.12, 0.2, 1.7), (0.6, 0.6, 0.6), (0.68, 0.66, 0.74), 8, (3.2, 1.8))
    area("room-fill", (-1.3, -1.7, H - .12), (-1.3, -1.7, 0), GLOW, 7, (1.6, .9))["nolight"] = 1          # a soft warm bounce for the half behind the painter
    spot("lamp", (0.10, 2.08, 1.02), (0.12, 2.06, 0.6), GLOW, 26, 125, 1.0, 0.12)
    for l in (spot("lamp-wall", (0.15, 2.17, 0.89), (0.15, 2.50, 0.86), GLOW, 4.2, 95, 1.0, 0.05),
              spot("lamp-spill", (-0.10, 1.25, 1.20), (0.50, 1.80, 0.62), GLOW, 4, 120, 1.0, 0.20),
              spot("lamp-sheet", (-0.04, 1.80, 1.06), (0.40, 1.80, 0.60), GLOW, 2.5, 110, 1.0, .10),
              spot("lamp-low", (-0.30, 1.42, 0.86), (0.50, 1.75, 0.60), GLOW, 8, 100, 1.0, .14),
              spot("lamp-books", (-0.28, 1.85, 1.10), (-0.42, 1.55, 0.62), GLOW, 3, 110, 1.0, .08),
              area("window-rim", (2.33, 0.85, 1.10), (1.75, 0.95, 0.66), (0.74, 0.71, 0.87), 13, (2.3, .5)),
              area("curtain-edge", (2.02, 1.84, 1.35), (2.33, 2.10, 1.35), (0.76, 0.73, 0.87), 1.2, (0.08, 2.0))):
        l["nolight"] = 1
        l.data.use_shadow = l.name != "lamp-wall"
    someone("bed", (1.36, 1.95, 0.70), (0.85, 0.2), "recline", ("resting", "reading in bed", "sleeping", "cuddling", "waking up"))
    someone("bed-edge", (0.66, 1.30, 0.66), (-0.306, 1.041), "sit", ("sitting on the bed", "talking", "reading", "getting dressed"))
    someone("window", (1.50, 0.70, 0.66), (1.241, -0.266), "sit", ("looking out", "thinking", "watching the rain", "window"))
    someone("stand", (0.10, -0.70, 0.012), (1.0, 0.6), "stand", ("standing", "talking", "walking in", "getting ready"))
    usable("lamp", (0.11, 2.12, 1.0), (-0.30, 1.05), name="bedside-lamp")
    usable("lamp", (2.05, -2.25, 1.35), (1.45, -1.30), name="floor-lamp")
    usable("lie", (1.36, 1.95, 0.70), (0.05, 0.95), name="bed")
    usable("sit", (0.62, 1.30, 0.66), (0.0, 1.15), name="bed-edge")
    usable("sit", (1.45, -1.75, 0.47), (0.95, -1.40), name="chair")
    usable("books", (-0.13, 1.55, 0.70), (-0.30, 1.05), name="books")
    usable("drawer", (-0.30, 1.42, 0.52), (-0.30, 0.85), "drawer-bedside", "bedside-drawer")
    usable("mirror", (-0.9, -2.55, 1.45), (-0.9, -1.55), name="mirror")
    usable("curtain", (2.32, 2.3, 1.2), (1.9, -0.1), "curtain-left", "curtain-left")
    usable("curtain", (2.32, -2.2, 1.2), (1.75, -1.0), "curtain-right", "curtain-right")
    hero(*HERO)
    return {"look": {"brush": 0, "ink": 0.8, "pen": 1, "bloom": 0.4, "grain": 0.008, "neutral": 0.5}, "key": {"power": 3.0, "side": -1, "color": "#ffd4b0"}, "rim": {"from": [4, 2.6, -2], "color": "#9a8fd8", "power": .4}}
