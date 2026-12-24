"""Guest room: a made-up bed with towels waiting on it, a reading chair, the quiet street in the rain."""

import math

from kw3d import outlook, tex
from kw3d.bedding import *
from kw3d.core import *
from kw3d.fixtures import doorway, floor_lamp, picture_mirror
from kw3d.props import *
from places._guest_room_cloth import CLOTH

W, D, H = 4.8, 4.0, 2.7
HERO = ((-0.767, -0.362, 0.980), (0.042, 0.226, 0.980), 36.81, (0, -0.097))
GLOW = (1.0, 0.875, 0.765)
EYE = Eye(HERO)
BED = (0.584, 2.22, 0.55)       # near side, far side, top of the mattress
HEAD, LENGTH = 1.90, 2.14
HALL = -.53                     # y of the hallway door's middle, in the left wall
MULLION = .468                  # y of the window's bar in the picture
STAND = (-0.20, 0.332, 1.183, 1.80, 0.622)      # bedside drawers: x0, x1, y0, y1, top


def room():
    wall = mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.50, 0.49, 0.505), 2))
    ceil = mat("ceiling", (0.36, 0.35, 0.37), 0.95)
    floor = mat("floor", (1, 1, 1), 0.5, image=turned(tex.planks((0.22, 0.17, 0.155), 8, seed=5)))
    skirt = mat("skirting", (0.30, 0.30, 0.32), 0.6)
    wy, wz = (-1.45, 1.30), (0.34, 2.62)
    room_shell(W, D, H, wall, floor, ceil, right=[(*wy, *wz)], left=[(HALL - .41, HALL + .41, 0, 2.04)], skirting=skirt)
    picture_wall(EYE, D / 2, H, W / 2, brushed_mat("wall-paint", "wall", (0.50, 0.49, 0.505), 0.95, scale=1.6, fill=0, seed=42, hair=.010), AREAS["wall"])
    span = wy[1] - wy[0]
    win = window(span, wz[1] - wz[0], glass=wet_glass(.8, .6), frame=0.09, split=[(wy[1] - MULLION + 0.73 * i) / span for i in range(3)], mull=0.050)
    move(win, (W / 2 + 0.05, sum(wy) / 2, wz[0]), -90)
    reveal("x", W / 2, wy, wz, 0.10, mat("reveal", (0.16, 0.16, 0.18), 0.7))
    view = (640, -200, 1664, 500)
    outlook.around(HERO, view, 9.0, outlook.suburb(view, 2.0), "street")
    cur = brushed_mat("curtain", "curtain", (0.38, 0.37, 0.39), 0.95, True, scale=2.4, fill=0, seed=22, hair=.012)
    drape = see_uv(move(curtain(0.735, 2.68, cur, folds=5, depth=0.008), (W / 2 - 0.075, D / 2 - 0.145, 0.0), -90), EYE, AREAS["curtain"])
    movable(drape, "curtain-left", "slide", (W / 2 - .075, D / 2 - .145, 0), -1.1, "depth")
    # the corner behind the curtain lies in its shade
    box("wall-pier", (W / 2 - EYE.on(627, 100, y=D / 2 - .02)[0] + .10, .016, H), (W / 2, D / 2 - .010, 0), mat("wall-pier", (0.30, 0.29, 0.31), .95), base=True)
    plain = mat("curtain-far", (1, 1, 1), 0.95, image=tex.linen((0.43, 0.42, 0.44), 22, amount=0.12), double=True)
    movable(move(curtain(0.55, 2.68, plain, folds=5, depth=0.024, seed=9), (W / 2 - 0.075, -1.41, 0.0), -90), "curtain-right", "slide", (W / 2 - .075, -1.96, 0), 1.1, "depth")
    art = drawn((0.20, 0.195, 0.21), AREAS["print"], CLOTH["print"]["strokes"], wash=CLOTH["print"]["wash"], scale=2.8, fill=120, seed=72, size=(14, 8), amount=.10, grain=.10)
    frame = move(picture(0.94, 0.80, art, seed=72, mount=0.075, mount_color=(0.62, 0.60, 0.62)), (1.807 - 0.47, D / 2 - 0.002, 1.281 + 0.40))
    see_uv(frame[-1], EYE, AREAS["print"])
    doorway("hallway", (-W / 2, HALL, 0), 90, hinge=1)


PILLOWS = {
    "rear-left": dict(
        sides=([(169, 267), (200, 264), (300, 261), (380, 255), (430, 252)], [(430, 252), (441, 268), (456, 292)], [(268, 440), (300, 432), (345, 416), (456, 292)], [(169, 267), (189, 312), (219, 362), (243, 401), (268, 440)]),
        plane=(((169, 267), "y", 1.72), ((430, 252), "y", 1.72), ((268, 440), "z", .565)), front=.11, back=.05, peak=-.2,
        seam=None,
        folds=[([(236, 370), (256, 350), (280, 340)], .007, 8), ([(262, 428), (278, 413), (300, 404)], .008, 7)], **CLOTH["rear-left"]),
    "front-left": dict(
        sides=([(262, 303), (320, 298), (400, 294), (460, 287), (478, 286)], [(478, 286), (501, 310), (526, 345), (548, 382)], [(376, 447), (420, 436), (480, 415), (548, 382)], [(262, 303), (279, 336), (309, 376), (344, 418), (376, 447)]),
        plane=(((262, 303), "y", 1.54), ((478, 286), "y", 1.54), ((376, 447), "z", .565)), front=.14, back=.05, peak=-.1,
        seam=None,
        folds=[([(318, 372), (336, 352), (360, 342)], .007, 9), ([(352, 416), (368, 392), (392, 376)], .008, 8), ([(376, 440), (386, 414), (398, 390)], .007, 7)], **CLOTH["front-left"]),
    "rear-right": dict(
        sides=([(430, 251), (460, 256), (540, 255), (590, 253), (603, 250)], [(603, 250), (621, 275), (640, 300)], [(480, 310), (560, 310), (640, 300)], [(430, 251), (450, 284), (480, 310)]),
        plane=(((430, 251), "y", 1.74), ((603, 250), "y", 1.74), ((560, 310), "y", 1.64)), front=.07, back=.05, seam=None, **CLOTH["rear-right"]),
    "far-right": dict(
        sides=([(479, 280), (520, 282), (600, 279), (640, 275), (662, 272)], [(662, 272), (690, 298), (715, 325), (733, 350)], [(530, 384), (640, 378), (733, 350)], [(479, 280), (500, 315), (530, 384)]),
        plane=(((479, 280), "y", 1.65), ((662, 272), "y", 1.60), ((733, 348), "y", 1.42)), front=.08, back=.05, peak=.1, seam=None, **CLOTH["far-right"]),
    "dark": dict(
        sides=([(487, 293), (560, 293), (612, 290), (645, 282)], [(645, 282), (670, 308), (690, 330), (706, 352)], [(562, 390), (620, 384), (660, 372), (706, 352)], [(487, 293), (510, 325), (538, 362), (562, 390)]),
        plane=(((487, 293), "y", 1.50), ((645, 282), "y", 1.46), ((562, 388), "z", .64)), front=.11, back=.05, seam=None, **CLOTH["dark"]),
}

# What each drawn sheet covers of the painting, in its pixels; the strokes themselves are in _guest_room_cloth.py.
AREAS = {"fold": (340, 330, 1040, 740), "duvet": (480, 340, 1420, 740), "sheet": (170, 400, 480, 620), "towel": (900, 386, 1200, 504), "headboard": (-60, 170, 640, 450),
         "print": (292, -150, 508, 116), "curtain": (605, -14, 840, 356), "chair": (-60, 370, 420, 740), "nightstand": (120, 425, 290, 580), "wall": (-60, -60, 660, 260)}

# Ground tones just outside the frame, so that a picture ends quietly there.
BEYOND = {"wall": [(-56, y, (1.0, 1.0, 1.0)) for y in range(-50, 260, 22)] + [(x, -54, (1.0, 1.0, 1.0)) for x in range(-40, 660, 30)],
          "nightstand": [(122, y, (.84, .84, .84)) for y in range(425, 580, 16)]}


def brushed_mat(name, kit, color, rough=0.92, double=False, **k):
    """Plain cloth or wood with the painter's strokes from CLOTH[kit] on it."""
    return mat(name, (1, 1, 1), rough, image=drawn(color, AREAS[kit], CLOTH[kit]["strokes"], wash=CLOTH[kit]["wash"] + BEYOND.get(kit, []), **k), double=double)


def bed():
    x0, x1, top = BED
    pipe, pipe_dark = mat("piping", (0.64, 0.59, 0.57), 0.8), mat("piping-dark", (0.31, 0.295, 0.295), 0.8)
    board = headboard(0.234, 2.228, D / 2 - 0.005, 1.079, brushed_mat("headboard", "headboard", (0.40, 0.385, 0.40), scale=1.8, fill=0, seed=33, hair=.010),
                      mat("headboard-piping", (0.19, 0.185, 0.195), 0.8), thick=0.095)
    board[1].name = "headboard-edge"
    see_uv(board[0], EYE, AREAS["headboard"], cut=.12)
    mattress, _ = bed_frame(x0, x1, HEAD, LENGTH, top, brushed_mat("sheet", "sheet", (0.48, 0.446, 0.448), fill=80, seed=31, amount=.06), mat("bed-base", (1, 1, 1), 0.9, image=tex.linen((0.24, 0.23, 0.24), 34, amount=0.06)), thick=0.27, base_h=0.21)
    see_uv(mattress, EYE, AREAS["sheet"], cut=.15)
    drawn_pillows(EYE, PILLOWS, (0.48, 0.455, 0.452), (0.165, 0.157, 0.157), pipe, pipe_dark, amount=.05, scale=2.8, fill=36, hair=.008)

    far = lambda s: np.clip((s - .7) / .7, 0, 1) * .016            # the far side lies a little higher
    puff = lambda s: 1 - np.abs(2 * np.clip(s / 1.436, 0, 1) - 1) ** 3
    p = lambda pts: EYE.over_bed(BED, pts, lambda s: .085 + far(s))
    on_top = lambda pts: EYE.over_bed(BED, pts, lambda s: .104 + .06 * puff(s) + far(s))
    head_edge = edge(p([(352, 640), (364, 590), (377, 545), (389, 508), (403, 470), (425, 442), (460, 418), (500, 401), (560, 380), (620, 364), (690, 346), (725, 340)]) + [(1.6, 1.58), (2.4, 1.56)])
    hem_edge = edge(on_top([(489, 680), (498, 630), (512, 580), (532, 530), (552, 492), (580, 458), (626, 432), (690, 410), (775, 391), (860, 371)]) + [(1.6, .76), (2.4, .74)])

    def folds(lines, seed, n, rise=1):
        lines = [(p(px), high, wide) for px, high, wide in lines]

        def relief(S, Y, T):
            h = sum(crest(S, Y, pts, high, wide, fade=.10) for pts, high, wide in lines) + far(S) * rise
            return h + creases(S, Y, n, (0, 1.4, -.4, 1.4), .5, .5, .07, .006, np.random.default_rng(seed), .5)
        return relief
    body = spread("duvet", BED, 0.345, 0.30, lambda s: head_edge(s) - .04, lambda s: -0.46, brushed_mat("duvet", "duvet", (0.38, 0.36, 0.348), scale=1.45, fill=300, seed=36, amount=.06, size=(110, 10), hair=.013),
                  folds([([(655, 690), (672, 580), (700, 510)], .010, .04), ([(800, 700), (815, 600), (850, 520)], .011, .05), ([(980, 700), (1005, 610), (1050, 530)], .011, .05), ([(1118, 700), (1145, 620), (1190, 540)], .011, .05)], 15, 18),
                  lift=0.045, crown=0.06, nx=115, ny=92, thickness=0.02, ease=.8)
    fold = spread("fold", BED, 0.36, 0.30, head_edge, hem_edge, brushed_mat("duvet-fold", "fold", (0.40, 0.372, 0.36), scale=1.8, fill=220, seed=37, amount=.06, size=(90, 9), hair=.013),
                  folds([([(425, 640), (442, 560), (478, 480)], .010, .035), ([(470, 660), (486, 580), (520, 500)], .009, .03)], 16, 8, 0), lift=0.026, crown=0.010, over=body, nx=115, ny=48, thickness=0.012, curl=0.06, ease=.8)
    foot_drop(body, BED, .345, .30, lambda s: -.46, .34, mat("duvet-foot", (1, 1, 1), .94, image=tex.linen((0.30, 0.285, 0.28), 36, amount=.10), double=True), seed=6)
    see_uv(body[:1], EYE, AREAS["duvet"]); see_uv(fold[:1], EYE, AREAS["fold"])
    tag(body + fold, texel=2.5)

    drawing = drawn((0.62, 0.575, 0.585), AREAS["towel"], CLOTH["towel"]["strokes"], wash=CLOTH["towel"]["wash"], scale=4, fill=0, seed=3, hair=.008)
    terry_m = mat("towel", (1, 1, 1), .98, image=woven(drawing, 4.6, .055))
    for k in range(2):
        t = towel_fold(f"towel{k}", .372 - .006 * k, .258 - .004 * k, .0365, terry_m, seed=k + 3)
        move(tag(t, texel=3), (0.897 + .006 * k, 0.098 + .003 * k, top + .096 + k * .0345), -7 + k)
        unseen(see_uv(t, EYE, AREAS["towel"]), EYE, towelling("towel-plain", (.40, .37, .38)), uv=3)


def drawers():
    x0, x1, y0, y1, top = STAND
    m = brushed_mat("nightstand", "nightstand", (0.27, 0.245, 0.235), 0.55, scale=3.4, fill=120, seed=8, size=(110, 3), amount=.05, hair=.018)
    gap = mat("cabinet-gap", (0.05, 0.045, 0.045), 0.9)
    cx, cy, w, d = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    box("stand", (w - .03, d - .03, top - .10), (cx, cy + .01, 0.05), gap, base=True)
    parts = [box("stand-top", (w, d, .022), (cx, cy, top - .022), m, .003, base=True)]
    for x in (x0 + .010, x1 - .010):
        parts.append(box("stand-side", (.020, d, top - .022), (x, cy, 0), m, .003, base=True))
    gaps = [top - .022, EYE.on(230, 541, y=y0)[2], EYE.on(230, 541, y=y0)[2] - .175, .05]
    for hi, lo in zip(gaps, gaps[1:]):
        parts.append(box("stand-drawer", (w - .048, .018, hi - lo - .010), (cx, y0 + .010, lo + .002), m, .003, base=True))
        box("stand-grip", (.15, .012, .011), (cx - .03, y0 + .0025, hi - .019), gap, .002, base=True)
        edge_line([(x0 + .026, y0 + .0005, hi - .0085), (x1 - .026, y0 + .0005, hi - .0085)], mat("edge-dim", (0.36, 0.31, 0.285), .6), .0009)
    unseen(see_uv(parts, EYE, AREAS["nightstand"], cut=.1, hold=True), EYE, mat("nightstand-plain", (1, 1, 1), .55, image=tex.wood((0.23, 0.205, 0.19), .8, 8, grain=6)))
    mat("lamp-base-rim", (0.34, 0.30, 0.28), .4); mat("lamp-base-top", (0.115, 0.10, 0.092), .4)           # darker than the other rooms': it lies right under the light
    stem = EYE.on(86, 400, y=1.42)
    c, s = math.cos(math.radians(-28)), math.sin(math.radians(-28))
    move(quiet_bulbs(desk_lamp(h=0.573, reach=0.132, shade=0.087, turn=-28, light=False, face=4, foot=.084)), (stem[0] + .045 * c, 1.42 + .045 * s, top))


def chair():
    """Seen over its shoulder, a cushion showing above the back."""
    drawing = drawn((0.40, 0.365, 0.35), AREAS["chair"], CLOTH["chair"]["strokes"], wash=CLOTH["chair"]["wash"], scale=2.6, hair=.004, grain=0)
    cloth, plain = mat("chair-cloth", (1, 1, 1), .95, image=woven(drawing, 2.9, .050)), mat("chair-plain", (1, 1, 1), .95, image=tweed((0.36, 0.325, 0.315), 51))
    wood = mat("chair-wood", (1, 1, 1), 0.5, image=tex.wood((0.215, 0.180, 0.165), 0.75, 9))
    seat = move(reading_chair(cloth, wood), (-0.005, 0.935, 0))
    unseen(see_uv([o for o in seat if o.name.startswith(("chair-back", "chair-seat"))], EYE, AREAS["chair"]), EYE, plain, uv=1.25)
    low = [tuple(q) for q in EYE.see([(-.050, 1.375, .49), (-.040, .935, .49)])]          # it stands on the seat
    side = tuple(EYE.see([(-.055, 1.385, .75)])[0])
    for o in sculpted_pillow("cushion", EYE, cloth, mat("cushion-piping", (.40, .36, .345), .8), ([side, (4, 392), (60, 387), (112, 383)], [(112, 383), (120, 424), (138, 474), low[1]], low, [side, low[0]]),
                             (((112, 383), "x", -.055), ((0, 393), "x", -.055), (low[1], "x", -.040)), front=.045, back=.065, seam=[(-20, 394), (4, 392), (60, 387), (111, 384)], pipe=.0022, nx=30, ny=22):
        unseen(see_uv(o, EYE, AREAS["chair"]), EYE, plain, uv=1.25)


def rest():
    """What the painting leaves out: a chest of drawers with a mirror, a rug, a standing lamp and somewhere to put a bag."""
    wood = mat("chest-wood", (1, 1, 1), 0.55, image=tex.wood((0.245, 0.20, 0.18), 0.7, 8, grain=9))
    move(chest(1.1, 0.42, 0.78, 3, 2, wood), (0.2, -D / 2, 0), 180)
    move(picture_mirror(0.7, 0.8), (0.2, -D / 2 + .002, 1.42), 180)
    box("rug", (2.3, 1.2, .012), (0.1, -1.02, 0), mat("rug", (1, 1, 1), 0.98, image=tex.rug((0.30, 0.285, 0.30), 9)), .004, base=True, uv=.7)
    floor_lamp((-1.95, -1.65, 0), watts=26)
    bench = mat("bench-cloth", (1, 1, 1), .95, image=tweed((0.33, 0.31, 0.32), 52))
    tag([box("bench-seat", (.42, .95, .07), (-2.12, .95, .40), bench, .025, 3, base=True)], texel=.6)
    for x in (-2.29, -1.95):
        for y in (.52, 1.38):
            box("bench-leg", (.032, .032, .40), (x, y, 0), wood, .003, base=True)


def build():
    ambient((0.53, 0.53, 0.557), 1.0)
    room(); bed(); drawers(); chair(); rest()
    area("window-light", (W / 2 - 0.12, -0.1, 1.7), (0.6, 0.3, 0.6), (0.70, 0.67, 0.82), 14, (2.6, 1.8))
    lamp = EYE.on(170, 235, y=1.40)
    area("room-fill", (-0.9, -1.15, H - .12), (-0.9, -1.15, 0), GLOW, 7, (1.6, .9))["nolight"] = 1          # a soft warm bounce for the half behind the painter
    spot("lamp", (lamp[0], 1.40, lamp[2]), (lamp[0] + .03, 1.36, .6), GLOW, 24, 125, 1.0, .12)
    extra = [spot("lamp-spill", (-0.10, 0.80, 1.20), (0.70, 1.30, 0.62), GLOW, 8, 120, 1.0, 0.20),
             spot("lamp-low", (0.0, 0.75, 0.86), (0.72, 1.20, 0.62), GLOW, 5, 100, 1.0, .14),
             spot("lamp-chair", (0.02, 0.95, 1.30), (0.12, 0.98, 0.46), GLOW, 7, 60, 1.0, .12),
             area("window-rim", (2.33, 0.10, 1.22), (1.75, 0.20, 0.66), (0.70, 0.66, 0.90), 4.5, (2.6, .5)),
             area("curtain-edge", (2.02, 1.00, 1.35), (2.33, 1.26, 1.35), (0.76, 0.73, 0.87), 2.5, (0.08, 2.0))]
    for l in extra:
        l["nolight"] = 1
    someone("bed", (1.46, 1.12, 0.67), (0.92, -0.35), "recline", ("resting", "reading", "sleeping", "guest"))
    someone("bed-edge", (0.86, 0.72, 0.68), (-0.30, 0.42), "sit", ("sitting on the bed", "talking", "settling in", "unpacking"))
    someone("window", (1.80, -0.86, 0), (2.4, -0.35), "stand", ("looking out", "thinking", "watching the rain", "window"))
    someone("stand", (-0.45, -1.05, 0), (1.0, 0.4), "stand", ("standing", "talking", "walking in", "putting a bag down"))
    usable("lamp", (lamp[0], lamp[1], lamp[2]), (-.55, 1.20), name="bedside-lamp")
    usable("lamp", (-1.95, -1.65, 1.35), (-1.45, -1.05), name="floor-lamp")
    usable("lie", (1.46, 1.12, 0.67), (0.30, 0.10), name="bed")
    usable("sit", (0.86, 0.72, 0.68), (0.30, 0.55), name="bed-edge")
    usable("sit", (0.09, 1.02, 0.48), (0.45, 0.80), name="chair")
    usable("sit", (-2.12, .95, .47), (-1.60, .95), name="bench")
    usable("towel", (0.897, 0.098, 0.72), (0.25, -0.05), name="towels")
    usable("mirror", (0.2, -1.95, 1.42), (0.2, -1.05), name="mirror")
    usable("curtain", (2.32, 1.7, 1.2), (1.9, -0.75), "curtain-left", "curtain-left")
    usable("curtain", (2.32, -1.7, 1.2), (1.85, -1.1), "curtain-right", "curtain-right")
    hero(*HERO)
    return {"look": {"brush": 0, "ink": 0.8, "pen": 1, "bloom": 0.4, "grain": 0.008, "neutral": 0.5}, "key": {"power": 3.0, "side": -1, "color": "#ffd4b0"}, "rim": {"from": [4, 2.6, -2], "color": "#9a8fd8", "power": .4}}
