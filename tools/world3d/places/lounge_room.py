"""Lounge room: the deep charcoal sofa with its knitted throw, candles on the low table, books in
lamplight, and big sliding doors on to a rainy patio with the city beyond."""

import math

import numpy as np

from kw3d import tex
from kw3d.bedding import cloth_mat
from kw3d.core import *
from kw3d.core import glow as halo
from kw3d.fixtures import downlight, map_uv
from kw3d.living import *
from kw3d.outlook import Sheet, card
from kw3d.plants import bushy_pot, shrub, strappy_pot, vase, vase_stems
from kw3d.props import *

W, D, H = 5.8, 7.0, 2.645
HERO = ((-2.122, -2.392, 0.951), (-0.071, 0.446, 0.951), 34.9, (-0.0046, -0.0284))
EYE = Eye(HERO)
DOORS = (-1.80, 3.10, 0.0, 2.47)          # the glass wall: y from, y to, z from, z to
CONSOLE = 0.868                           # top of the cabinets along the back wall
SHELF_Y = D / 2 - 0.38                    # their front
TABLE = (-0.931, -0.815, 0.391)           # front left corner and height of the coffee table


def timber(name, color, rough=0.55, seed=12, grain=16, dark=0.6, **k):
    return mat(name, (1, 1, 1), rough, image=tex.wood(color, dark, seed, 1024, grain), **k)


def blur(*objs):
    """The far wall is out of focus in the painting."""
    for o in objs:
        for m in o.data.materials:
            m["soft"] = 1


# -- the back wall -------------------------------------------------------------------------------------


def joinery():
    """Cabinets right across, a bookcase at each side, the picture between them."""
    wood = timber("joinery", (0.188, 0.158, 0.148), soft=1)
    inside = mat("shelf-back", (0.10, 0.085, 0.085), 0.9, soft=1)
    x0, x1 = -W / 2, 2.27
    y1 = D / 2
    map_uv(box("console-top", (x1 - x0, 0.40, 0.045), ((x0 + x1) / 2, y1 - 0.20, CONSOLE - 0.045), wood, 0.004, base=True), (0.5, 2.2))
    box("console-body", (x1 - x0, 0.36, CONSOLE - 0.125), ((x0 + x1) / 2, y1 - 0.18, 0.08), mat("console-gap", (0.05, 0.045, 0.05), 0.9), base=True)
    box("console-plinth", (x1 - x0, 0.33, 0.08), ((x0 + x1) / 2, y1 - 0.165, 0), mat("console-gap", (0.05, 0.045, 0.05), 0.9), base=True)
    n = 7
    for i in range(n):
        a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
        map_uv(box("console-door", (b - a - 0.006, 0.02, 0.50), ((a + b) / 2, SHELF_Y + 0.01, 0.09), wood, 0.003, base=True), 1.4, (i * .37, 0))
        map_uv(box("console-drawer", (b - a - 0.006, 0.02, 0.20), ((a + b) / 2, SHELF_Y + 0.01, 0.60), wood, 0.003, base=True), 1.4, (i * .61, .3))

    def case(a, b, boards, top, seed, rows):
        t = 0.045
        for x in (a + t / 2, b - t / 2):
            map_uv(box("case-side", (t, 0.36, H - CONSOLE), (x, y1 - 0.18, CONSOLE), wood, 0.003, base=True), 1.3)
        map_uv(box("case-top", (b - a - 2 * t, 0.355, H - top), ((a + b) / 2, y1 - 0.1775, top), wood, 0.003, base=True), (0.5, 2))
        q = mesh_obj("case-back", [(a, y1 - .012, CONSOLE), (b, y1 - .012, CONSOLE), (b, y1 - .012, H), (a, y1 - .012, H)], [(0, 1, 2, 3)], inside)
        for z in boards:
            map_uv(box("case-board", (b - a - 2 * t, 0.33, 0.034), ((a + b) / 2, y1 - 0.175, z - 0.034), timber("shelf-board", (0.255, 0.205, 0.185), soft=1), 0.002, base=True), (0.6, 2))
        for i, (z0, z1) in enumerate(zip([CONSOLE, *boards, top], [*boards, top])):
            for p0, p1, kind in rows[i]:                  # what stands between two of the painting's pixels
                x, w = (EYE.on(p, 200, "y", SHELF_Y + .07)[0] for p in (p0, p1)); w -= x
                if kind == "jar":
                    things.append(lathe("shelf-jar", [(0, 0), (w * .36, 0), (w * .5, w * .15), (w * .5, w * .9), (w * .3, w * 1.1), (w * .32, w * 1.25), (0, w * 1.2)], (x + w / 2, SHELF_Y + .15, z0), grey, 24))
                elif kind == "globe":
                    things.append(lathe("shelf-globe", [(0, 0), (w * .3, 0), (w * .46, w * .2), (w * .5, w * .45), (w * .42, w * .75), (w * .2, w * .92), (0, w * .95)], (x + w / 2, SHELF_Y + .16, z0), dim, 24))
                elif kind == "frame":
                    things.append(box("shelf-frame", (w, .02, w * 1.15), (x + w / 2, SHELF_Y + .10, z0), dim, .004, base=True))
                else:
                    pile = kind == "pile"
                    things.append(move(books_row(w, (z1 - z0 - .034) * (.62 if pile else 1), .17, seed + i * 7 + int(p0) % 13, 1, seed_tex=1 + (seed + i) % 2, lean=False, stacks=1 if pile else 0, soft=1, warm=.12), (x, SHELF_Y + .07, z0)))
    things = []
    grey, dim = mat("shelf-jar", (.26, .245, .245), .7, soft=1), mat("shelf-dim", (.115, .105, .105), .7, soft=1)
    case(0.905, 1.985, (1.250, 1.622, 2.022), 2.44, 21, [[(512, 575, "books"), (577, 588, "jar"), (590, 640, "books")], [(512, 527, "books"), (572, 586, "jar"), (588, 624, "books"), (626, 640, "globe")],
                                                        [(512, 544, "books"), (548, 580, "pile"), (582, 648, "books")], [(512, 558, "books"), (559, 603, "pile"), (594, 648, "books")]])
    case(-W / 2, -0.80, (1.272, 1.692, 2.093), 2.52, 41, [[(-400, -290, "books"), (-265, -215, "pile"), (-205, -90, "books"), (-40, -10, "books"), (0, 26, "frame"), (84, 130, "pile"), (133, 166, "books")], [(-410, -230, "books"), (-215, -165, "pile"), (-150, 52, "books"), (60, 120, "pile"), (122, 150, "globe")],
                                                         [(-405, -350, "pile"), (-335, -120, "books"), (-105, -85, "jar"), (-70, 92, "books"), (96, 154, "pile")], [(-410, -240, "books"), (-225, -195, "globe"), (-180, -60, "books"), (-60, 62, "books"), (70, 88, "globe"), (92, 160, "books")]])
    tag([o for o in things if o.name.startswith("shelf-")], light="vertex")
    lit = mat("shelf-back-lit", (.46, .39, .355), .9, soft=1)     # the lamp shines right into the lowest bay
    mesh_obj("case-back-low", [(-W / 2, y1 - .015, CONSOLE), (-.85, y1 - .015, CONSOLE), (-.85, y1 - .015, 1.24), (-W / 2, y1 - .015, 1.24)], [(0, 1, 2, 3)], lit)
    pic = picture(0.965, 1.25, tex_view(), mount=0.098, frame=0.028, depth=0.035, seed=81, mount_color=(0.54, 0.50, 0.49))
    for o in move(pic, (0.061, y1 - 0.002, 1.690)):
        blur(o)


def tex_view():
    return misty_view(5, 660, 900, hi=(0.78, 0.72, 0.70))


def console_things():
    z = CONSOLE
    y = 3.27
    px, _, foot = EYE.on(197, 338, "y", y)
    pot = lathe("console-pot", [(0, 0), (.066, 0), (.082, .024), (.092, .075), (.090, .120), (.080, .160), (.074, .168), (.068, .160), (0, .14)], (px, y, z), mat("console-pot", (.215, .20, .205), .7), 36)
    tag(pot, light="vertex")
    g = Leaves(EYE, (px, y), 7)
    twigs = ("197,303 196,270 193,236 187,208", "197,303 200,268 204,232 206,200", "198,303 188,276 180,250 176,224", "198,303 210,268 222,240 236,222", "198,303 216,272 236,250 262,238", "198,303 214,282 230,268 246,262", "198,303 186,286 180,276 176,268", "197,303 192,284 190,262 194,246", "198,303 206,284 214,262 222,254", "198,303 208,292 222,284 236,284")
    for i, path in enumerate(twigs):
        stem = [tuple(map(float, k.split(","))) for k in path.split()]
        g.spray(stem, 23, .30, (-.08, .05, -.03, .06, -.07, -.10, .04, .02, -.02, -.05, .08)[i], .30, 9.5, .0060, .30, .30)
    for pts, w, t in ((((240, 236), (264, 229), (283, 243)), 6, .85), (((236, 232), (268, 218), (296, 222)), 5, .75), (((240, 244), (262, 240), (276, 246)), 5, .7), (((236, 256), (250, 262), (254, 278)), 7, .45), (((226, 268), (238, 278), (246, 296)), 7, .5),
                      (((206, 200), (196, 192), (183, 191)), 6, .3), (((222, 272), (224, 286), (225, 300)), 7, .35), (((182, 280), (180, 288), (180, 297)), 6, .3)):
        g.leaf(pts, w, t, -.05)
    green = g.mesh("console-leaves", leaf_tones((.13, .13, .125), (.25, .245, .21), (.43, .41, .31), (.62, .58, .45)))
    lit = mat("console-leaf", (1, 1, 1), .85, image=leaf_tones((.13, .13, .125), (.25, .245, .21), (.43, .41, .31), (.62, .58, .45)), double=True)
    stem = mat("console-stem", (.15, .145, .125), .85)
    for i, o in enumerate(green):                         # out of focus, so lit by the room and not painted
        o.data.materials.clear(); o.data.materials.append(stem if i else lit)
    tag(green, light="vertex"); blur(pot, *green)
    move(tumbler_candle(0.056, 0.165, 0.45, 6.0), (-0.415, 3.24, z))
    move(tumbler_candle(0.045, 0.14, 0.62, 1.5), (-0.53, 3.36, z))
    move(tumbler_candle(0.040, 0.215, 0.72, 6.5), (0.492, 3.25, z))
    for at in ((-0.415, 3.20, z + .13), (0.492, 3.21, z + .21)):
        halo(at, .34, "#ffb988", .38)
    pot = mat("dark-ceramic", (0.12, 0.115, 0.125), 0.45)
    a = lathe("jar", [(0, 0), (.045, 0), (.058, .02), (.060, .07), (.042, .11), (.030, .125), (.034, .135), (.028, .135), (.026, .12), (0, .12)], (0.635, 3.27, z), pot, 32)
    b = lathe("bowl", [(0, 0), (.035, 0), (.070, .05), (.078, .095), (.073, .095), (.064, .05), (0, .012)], (0.790, 3.24, z), pot, 32)
    tag([a, b], light="vertex"); blur(a, b)
    blur(*move(vase_stems(0.10, 9, 0.06, 5, (0.03, 0.012), vase_r=0.03, vase_h=0.10, vase_color=(0.12, 0.115, 0.125)), (0.70, 3.33, z)))
    # the lamp's dim likeness in front of the right-hand books, far out of focus
    x, y, zz = EYE.on(558, 230, "y", 3.17)
    hat = lathe("glow-lamp-hat", [(0, .150), (.018, .148), (.045, .125), (.074, .080), (.094, .030), (.098, 0)], (x, y, zz), mat("glow-lamp-hat", (.11, .10, .10), .6, soft=1), 36)
    globe = lathe("glow-lamp-bulb", [(0, -.030), (.030, -.026), (.048, -.010), (.050, 0), (0, .004)], (x, y, zz), mat("glow-lamp", (0, 0, 0), .5, emit=(1.0, .80, .60), emit_strength=1.0, soft=1), 28)
    tag(globe, light="none"); globe.visible_shadow = globe.visible_diffuse = False
    halo((x, y - .05, zz - .06), .46, "#ffb48c", .30)
    point("shelf-lamp", (x, y - 0.03, zz - 0.09), LAMP, 4.6, 0.06)


# -- the sofa ------------------------------------------------------------------------------------------


X0, X1 = -1.477, 1.437
Y0, Y1 = 0.659, 1.76
SEAT, ARM_Z = 0.442, 0.645


def cloths():
    return {"sofa": cloth_mat("sofa", (0.196, 0.184, 0.196), 51, 0.88, amount=0.13, n=1500, length=120, width=10, lean=0.5, spread=0.7),
            "pipe": mat("sofa-pipe", (0.25, 0.235, 0.24), 0.7)}


def sofa(c):
    """Three seats, square arms, loose back cushions that slump a little."""
    s, p = c["sofa"], c["pipe"]
    aw = 0.150
    for x in (X0 + aw / 2, X1 - aw / 2):
        a = soft_block("sofa-arm", aw, Y1 - Y0, ARM_Z - 0.145, 0.028, (0.004, 0.004, 0.006), (5, 22, 12), s, 3, 0.002)
        q = piping(a, .985, .0034, p, "front")
        move([a, q], (x, (Y0 + Y1) / 2, 0.145))
    base = soft_block("sofa-base", X1 - X0 - 2 * aw, Y1 - Y0 - .05, 0.135, 0.02, (0, 0, 0), (30, 6, 4), s, 4, 0.001)
    move(base, ((X0 + X1) / 2, (Y0 + Y1) / 2 + .02, 0.145))
    back = soft_block("sofa-back", X1 - X0 - 2 * aw + .02, 0.15, 0.62, 0.03, (0, 0, 0), (30, 4, 10), s, 5, 0.002)
    move(back, ((X0 + X1) / 2, Y1 - 0.075, 0.145))
    cuts = [X0 + aw, -0.425, 0.340, X1 - aw]
    for i, (a, b) in enumerate(zip(cuts, cuts[1:])):
        q = soft_block(f"seat{i}", b - a - .006, 0.83, 0.150, 0.030, (0.003, 0.012, 0.022), (24, 20, 4), s, 10 + i, 0.006, creases=16, crease=.005)
        move([q, piping(q, .72, .0034, p)], ((a + b) / 2, Y0 - 0.012 + 0.415, 0.283))
        z, y = .430, Y0 - .016                            # the lit cord along the front of each seat
        a = -.86 if i == 0 else a                         # the blanket covers the rest of the first
        gloss_pipe("seat-light", [(a + .03, y, z), ((a + b) / 2, y - .006, z + .004), (b - .03, y, z)], .0026, EYE.at, ((0, (.27, .235, .23)), (1, (.27, .235, .23))), ((0, .75), (.5, 1), (1, .7)), 6)
    back_cushions()
    leg = mat("sofa-leg", (0.13, 0.10, 0.085), 0.5)
    at = EYE.on(151, 672, "z", .014)
    for x in (at[0], X1 - .09):
        for y in (at[1], Y1 - .07):
            tag(lathe("sofa-leg", [(0, 0), (.028, 0), (.040, .15), (0, .15)], (x, y, 0), leg, 4, 20, rot=(0, 0, 45)), light="vertex")


def back_cushions():
    """Five loose cushions along the back, traced: smooth full tops, faint creases running in from the seams."""
    w = (3, 6)
    crease = lambda *q, d=.006, skew=.6, fade=(.05, .7): fold(q, w, (d, d * .5), skew, fade)
    look = dict(light=(.26, .30), weave=.05, thick=.20, cord=.0036, n=(34, 28))
    cloth, seam = (.232, .214, .220), (.30, .275, .275)
    dim = lambda k: (lambda u, v: 1.08 - k * v)
    cushion("back-corner", EYE, (-1.18, 1.46), 12, ([(105, 349), (120, 346), (165, 349), (232, 353)], [(146, 482), (200, 480), (260, 478)], [(105, 349), (103, 372), (112, 420), (146, 482)], [(232, 353), (244, 400), (260, 478)]),
            [crease((106, 352), (134, 362), (176, 364)), crease((112, 392), (136, 388), (160, 392), skew=-.5), crease((108, 372), (128, 380), (150, 380))], (.250, .222, .215), (.36, .31, .29), 70, tone=lambda u, v: 1.25 - .5 * u, **look)
    cushion("back-left", EYE, (-.76, 1.46), 0, ([(231, 351), (246, 349), (310, 346), (376, 344), (393, 347)], [(270, 482), (360, 478), (452, 466)], [(231, 351), (238, 390), (252, 440), (270, 482)], [(393, 347), (408, 376), (430, 420), (452, 466)]),
            [crease((234, 354), (268, 366), (318, 362)), crease((391, 350), (366, 362), (336, 376)), crease((400, 372), (386, 380), (360, 384), skew=-.5), crease((262, 362), (300, 356), (340, 358), d=-.004)], cloth, seam, 71, tone=dim(.42), **look)
    cushion("back-mid", EYE, (-.11, 1.46), 0, ([(395, 348), (404, 345), (470, 345), (548, 344), (562, 347)], [(446, 462), (520, 459), (590, 452)], [(395, 348), (409, 382), (428, 424), (446, 462)], [(562, 347), (573, 376), (583, 414), (590, 452)]),
            [crease((398, 352), (424, 364), (470, 360)), crease((560, 350), (536, 362), (506, 370)), crease((570, 374), (552, 388), (520, 398), skew=-.5), crease((586, 440), (562, 436), (526, 440)), crease((436, 446), (470, 440), (508, 444), skew=-.5),
             crease((416, 402), (442, 398), (470, 404), d=.004)], cloth, seam, 72, tone=dim(.34), **look)
    cushion("back-right", EYE, (.62, 1.46), 0, ([(565, 349), (574, 346), (630, 344), (690, 342), (704, 346)], [(592, 454), (660, 452), (726, 448)], [(565, 349), (575, 380), (585, 418), (592, 454)], [(704, 346), (712, 380), (720, 414), (726, 448)]),
            [crease((568, 353), (600, 362), (640, 359)), crease((702, 350), (676, 358), (640, 366), skew=-.5), crease((578, 392), (592, 398), (600, 412))], cloth, seam, 73, tone=dim(.36), **look)
    cushion("back-end", EYE, (1.16, 1.46), -8, ([(686, 342), (700, 339), (736, 338), (747, 343)], [(720, 446), (760, 446), (790, 444)], [(686, 342), (698, 376), (710, 412), (720, 446)], [(747, 343), (764, 378), (780, 414), (790, 444)]),
            [crease((744, 346), (728, 352), (706, 352))], cloth, (.40, .38, .43), 74, tone=dim(.36), **look)


def cushions():
    """Four of them, their outlines and creases read off the painting."""
    w = (3.5, 7)
    crease = lambda *q, d=.011, skew=.6, fade=(.05, .7): fold(q, w, (d, d * .5), skew, fade)
    down = lambda k: (lambda u, v: (1.10 - k * v) * (1 + .12 * u))
    cushion("cushion-brown", EYE, (-.86, 1.24), 4, ([(154, 370), (190, 363), (237, 356)], [(214, 474), (260, 474), (316, 468)], [(154, 370), (165, 398), (184, 432), (214, 474)], [(237, 356), (258, 381), (282, 414), (316, 468)]),
            [crease((156, 372), (184, 386), (222, 379)), crease((162, 392), (190, 407), (232, 400), skew=-.6), crease((172, 412), (202, 424), (248, 424), d=.014), crease((236, 360), (247, 386), (252, 424), skew=-.5),
             crease((304, 450), (272, 432), (238, 436)), crease((190, 442), (218, 448), (262, 446), d=.009)], (.200, .178, .172), (.29, .27, .265), 60, light=(.24, .32), tone=down(.42))
    cushion("cushion-left", EYE, (-.52, 1.20), -2, ([(286, 374), (325, 379), (362, 380), (404, 372)], [(322, 471), (380, 470), (449, 469)], [(286, 374), (293, 396), (305, 428), (322, 471)], [(404, 372), (418, 397), (434, 432), (449, 469)]),
            [crease((288, 377), (308, 400), (330, 428)), crease((298, 402), (318, 424), (346, 430), d=.015, skew=-.6), crease((402, 375), (372, 394), (328, 408)), crease((424, 408), (392, 409), (350, 422), skew=-.5),
             crease((446, 466), (414, 446), (368, 436)), crease((326, 466), (350, 452), (388, 450), d=.008)], (.264, .243, .250), (.34, .31, .31), 61, light=(.22, .30), tone=down(.40))
    cushion("cushion-dark", EYE, (1.12, 1.22), -12, ([(687, 342), (722, 351), (765, 358), (818, 358)], [(738, 448), (785, 447), (829, 445)], [(687, 342), (704, 366), (722, 402), (738, 448)], [(818, 358), (812, 386), (815, 416), (829, 445)]),
            [crease((689, 344), (727, 363), (772, 374)), crease((816, 361), (786, 381), (742, 394), skew=-.6), crease((813, 398), (788, 401), (752, 416)), crease((827, 443), (796, 426), (750, 426), skew=-.5)],
            (.165, .160, .168), (.26, .24, .27), 62, light=(.28, .34), tone=down(.45))
    cushion("cushion-right", EYE, (.62, 1.10), -4, ([(596, 360), (640, 364), (690, 365), (729, 363)], [(593, 456), (650, 454), (700, 451), (739, 447)], [(596, 360), (602, 386), (600, 422), (593, 456)], [(729, 363), (728, 390), (731, 420), (739, 447)]),
            [crease((599, 363), (622, 382), (660, 384)), crease((603, 404), (636, 391), (692, 394), d=.013), crease((727, 366), (702, 386), (664, 400), skew=-.6), crease((736, 445), (702, 426), (652, 416)),
             crease((596, 452), (630, 433), (682, 428), skew=-.6), crease((602, 432), (634, 414), (668, 410), d=.009)], (.264, .243, .250), (.34, .31, .31), 63, light=(.22, .30), tone=down(.34))


def throw():
    """The chunky knitted blanket, one piece: up the outside of the left arm, rolled over the top of it, down
    into the corner and fanned out across the seat, over its front edge, with a fringe round the end."""
    lip, top = Y0 - .030, SEAT + .012

    def seat(px, py):                                     # on the seat, or down its front
        flat = EYE.on(px, py, "z", top)
        return flat if flat[1] > lip else EYE.on(px, py, "y", lip)
    out, on, inn = X0 - .030, ARM_Z + .008, X0 + .165
    at = lambda *q: [EYE.on(*k) if len(k) == 4 else seat(*k) for k in q]
    ribs = [at((104, 657, "x", out), (74, 656, "x", out - .06), (44, 652, "x", out - .13)),
            at((104, 600, "x", out), (68, 600, "x", out - .06), (34, 606, "x", out - .15)),
            at((104, 540, "x", out), (64, 540, "x", out - .06), (27, 545, "x", out - .16)),
            at((105, 490, "x", out), (64, 480, "x", out - .06), (26, 488, "x", out - .15)),
            at((108, 455, "x", out + .004), (66, 442, "x", out - .04), (28, 446, "x", out - .13)),
            at((119, 440, "z", on - .01), (80, 416, "z", on + .05), (40, 418, "x", out - .09)),
            at((143, 434, "z", on), (112, 409, "z", on + .07), (74, 408, "y", 1.45)),
            at((172, 434, "z", on), (150, 407, "z", on + .06), (118, 406, "y", 1.50)),
            at((191, 449, "x", inn), (182, 426, "x", inn + .01), (163, 414, "y", 1.45)),
            at((201, 476, "x", inn), (200, 450, "x", inn + .02), (193, 435, "y", 1.38)),
            at((205, 502), (209, 476, "z", top + .035), (212, 459, "z", top + .06)),
            at((222, 508), (232, 486, "z", top + .03), (240, 462, "z", top + .05)),
            at((239, 520), (262, 494, "z", top + .02), (276, 471, "z", top + .04)),
            at((245, 552), (285, 512, "z", top + .01), (326, 462, "z", top + .05)),
            at((250, 586), (296, 548), (330, 500), (366, 458, "z", top + .06)),
            at((262, 622), (306, 584), (350, 530), (398, 462, "z", top + .04)),
            at((276, 648), (308, 630), (340, 596), (386, 556), (420, 512), (444, 483, "z", top + .01))]
    crest = lambda w, h, skew, fade, *q: (q, w, h, skew, fade)
    folds = [
        # over the arm: ropes of cloth that follow its front edge
        crest(7, .016, .3, (0, .2), (104, 640), (103, 560), (106, 480), (116, 436), (142, 421), (170, 425), (189, 443), (200, 474)),
        crest(3.4, -.020, 0, (.1, .1), (92, 600), (93, 500), (98, 440), (118, 416), (146, 409), (174, 417), (193, 438), (205, 470)),
        crest(8, .015, .3, (0, .1), (82, 650), (80, 560), (82, 480), (90, 430), (112, 408), (142, 403), (170, 412)),
        crest(3.2, -.018, 0, (.1, .3), (70, 610), (66, 520), (68, 450), (78, 418), (96, 407)),
        crest(9, .014, -.2, (0, .2), (58, 650), (52, 560), (50, 480), (54, 432), (72, 410)),
        crest(3.2, -.016, 0, (.1, .2), (44, 600), (39, 520), (39, 460), (46, 430)),
        crest(3.0, -.010, 0, (.4, .1), (104, 600), (88, 560), (80, 510)),
        # from the corner across the seat and over its edge
        crest(9, .014, .3, (.25, .1), (212, 486), (238, 492), (256, 520), (262, 570), (268, 636)),
        crest(3.2, -.020, -.3, (.3, .1), (222, 472), (252, 475), (276, 490), (283, 516), (277, 550), (264, 584)),
        crest(10, .019, .2, (.3, .15), (246, 468), (278, 480), (298, 505), (303, 545), (297, 605)),
        crest(3.4, -.024, .3, (.25, .05), (256, 468), (292, 482), (316, 508), (326, 545), (323, 590), (327, 616)),
        crest(11, .017, -.2, (.3, .1), (290, 470), (324, 490), (346, 522), (350, 560), (344, 600)),
        crest(3.0, -.017, .2, (.2, .3), (292, 468), (322, 478), (342, 496), (353, 520)),
        crest(3.4, -.022, .2, (.25, .05), (322, 470), (354, 482), (378, 502), (390, 530), (387, 556)),
        crest(10, .016, -.2, (.25, .1), (344, 464), (378, 476), (402, 498), (410, 522)),
        crest(3.2, -.018, 0, (.2, .1), (362, 462), (384, 480), (402, 498), (414, 512)),
        crest(8, .013, 0, (.2, .1), (384, 460), (410, 474), (430, 492)),
        crest(2.8, -.014, 0, (.2, .2), (394, 461), (414, 468), (438, 478)),
        crest(2.6, -.009, 0, (.4, .4), (304, 530), (301, 575), (290, 615)),
        crest(2.6, -.009, 0, (.4, .4), (364, 520), (369, 545), (362, 580)),
        crest(2.6, -.008, 0, (.4, .4), (238, 508), (250, 540), (252, 580))]
    wool, yarn = (.262, .238, .236), mat("throw-fringe", (0.255, 0.230, 0.230), 0.97, double=True)
    under = ((X0, X0 + .15, Y0, Y1, .1, ARM_Z), (X0 + .14, X1, Y0 - .014, Y1, .1, SEAT))
    lamplit = lambda x, y: (.94 + 1.5 * np.exp(-((x - 112) / 72) ** 2 - ((y - 405) / 18) ** 2)) * np.interp(y, (440, 480, 640), (1, .90, .68))
    _, edge = blanket("throw", EYE, ribs, folds, wool, 5, over=under, tone=lamplit, ink=.75, side=.34)
    hem = [(276, 648), (308, 630), (340, 596), (386, 556), (420, 512), (444, 483)]
    tassels(edge(hem[:4], 40), .092, .0105, yarn, 3, (.06, -.12, -1), .0046, .10)
    tassels(edge(hem[3:], 24), .080, .0105, yarn, 5, (.30, -.32, -.75), .0046, .10, .6)
    tassels(edge([(239, 520), (245, 552), (250, 586), (262, 622), (276, 648)], 30), .044, .0105, yarn, 6, (-.50, -.22, -.9), .0042, .12)


def edge_light():
    """The thin lilac line the window draws along the right arm and the tops of the back."""
    pale = (.62, .60, .69)
    line = lambda pts, k, r=.0030: gloss_pipe("edge-light", pts, r, EYE.at, ((0, tuple(c * k for c in pale)), (1, tuple(c * k for c in pale))), ((0, .75), (.6, 1), (1, .9)), 6)
    line([(X1 - .012, y, ARM_Z + .008) for y in (1.62, 1.3, 1.0, Y0 + .04)] + [(X1 - .008, Y0 + .008, ARM_Z), (X1 - .004, Y0 - .008, ARM_Z - .02)], 1.0)
    line([(X1 - .004, Y0 - .010, ARM_Z - .02), (X1 - .003, Y0 - .012, .30), (X1 - .004, Y0 - .010, .16)], .55)


# -- the coffee table, the side table, the lamp ----------------------------------------------------------------


def coffee_table():
    top = mat("table-top", (1, 1, 1), 0.38, image=tex.wood((0.182, 0.120, 0.090), 0.50, 19, 1024, 10), fx="wet", wet=0.45, wetblur=1.2, ripple=0.12)
    fm = mat("table-frame", (0.055, 0.055, 0.065), 0.35, 0.5)
    edge = mat("table-edge", (0.062, 0.054, 0.057), 0.5)
    t = frame_table(1.432, 0.786, TABLE[2], 0.048, 0.030, 0.066, top, fm)
    t[0].data.materials.append(edge)
    for q in t[0].data.polygons:
        q.material_index = 0 if q.normal.z > .5 else 1
    uv = t[0].data.uv_layers["UVMap"].data
    for q in uv:                                           # grain along the table
        q.uv = (q.uv[1] * 1.1, q.uv[0] * 0.55)
    move(t, (TABLE[0], TABLE[1], 0))
    x0, y0, x1, y1 = TABLE[0], TABLE[1], TABLE[0] + 1.432, TABLE[1] + 0.786
    shade = mesh_obj("table-shade", [(x0 - .22, y0 - .22, .0155), (x1 + .10, y0 - .22, .0155), (x1 + .10, y1 + .20, .0155), (x0 - .22, y1 + .20, .0155)], [(0, 1, 2, 3)],
                     mat("table-shade", (1, 1, 1), 1.0, image=soft_shade(.62), alpha_image=True), [(0, 0), (1, 0), (1, 1), (0, 1)])
    shade.visible_shadow = shade.visible_diffuse = False
    tag(shade, light="none")
    line = mat("table-arris", (0.46, 0.41, 0.395), 0.4)
    for a, b in (((x0, y1), (x0, y0)), ((x0, y0), (x1, y0)), ((x1, y0), (x1, y1))):
        tag(tube("arris", [(*a, TABLE[2] - .001), (*b, TABLE[2] - .001)], .0014, line, 6, False), light="vertex")
    for q in ((700, 566, 800, 652), (752, 572, 846, 648), (736, 584, 768, 632), (782, 588, 808, 630)):      # what the candles pour on the lacquer
        soft_pool(EYE, q, TABLE[2] + .0006, (.90, .66, .50), .34)
    z = TABLE[2] + .0005
    move(wine_glass(0.222, 0.043, shine=((226, .56, .95, .95), (256, .52, .92, .30), (318, .56, .93, .75), (240, .08, .46, .7))), (-0.640, -0.330, z))
    ahead = np.array([*EYE.f[:2], 0]) / np.linalg.norm(EYE.f[:2])
    stand = lambda px, py, r: tuple(EYE.on(px, py, "z", z) + ahead * r)      # a round thing whose foot meets the table at this pixel
    move(tumbler_candle(0.0485, 0.112, 0.56, 0.35), stand(746, 580, .0485))
    move(tumbler_candle(0.0430, 0.112, 0.60, 0.3), stand(780, 572, .043))
    move(tumbler_candle(0.0390, 0.090, 0.62, 0.3), stand(795, 587, .039))
    px, py, _ = stand(850, 566, .070)
    to = math.degrees(math.atan2(EYE.at[1] - py, EYE.at[0] - px))
    lights = tuple((round((to + a) % 360, 1), w, c, 0) for a, w, c in ((-58, 3, (.24, .19, .155)), (-50, 9, (.10, .078, .066)), (-24, 1.6, (.20, .155, .13)), (-4, 14, (.035, .028, .026)), (24, 1.8, (.24, .19, .16)), (30, 6, (.07, .056, .05)), (52, 2.4, (.34, .27, .23)), (78, 5, (.20, .18, .19))))
    shape = [(.78, 0), (.90, .04), (.98, .14), (1, .28), (.995, .60), (.955, .80), (.93, .91), (.955, 1)]
    gloss_ring("vase", [(0, 0)] + [(q * .076, h * .138) for q, h in shape], (px, py, z), lights, (.058, .050, .051), ((0, .4), (.12, .7), (.22, 1.3), (.34, .55), (.55, 1.0), (.74, 1.3), (.84, .5), (.95, .7), (.97, 2.4), (1, 2.0)), (0, 0, 0), 56)
    lathe("vase-in", [(.070, .136), (.066, .10), (0, .10)], (px, py, z), mat("vase-dark", (.02, .018, .018), .9), 32, inside=True)
    g = Leaves(EYE, (px, py), 12)
    for path, depth in (("846,520 835,503 815,494 796,488 779,489", .0), ("848,520 836,495 822,480 806,470", .06), ("850,520 838,480 828,462 820,447", -.05), ("850,520 846,480 842,455 838,440", .05), ("852,520 856,480 862,450 866,430", -.03),
                        ("854,520 868,485 872,455 878,432", .07), ("854,520 872,490 886,470 893,458", -.06), ("856,520 878,500 900,480 912,466", .02), ("856,520 882,508 906,496 922,490", -.04), ("858,520 886,515 910,508 938,494", .05),
                        ("846,520 830,510 812,508 798,512", -.06), ("852,520 846,470 850,450 852,440", .0), ("853,520 864,500 882,482 884,470", .08), ("848,520 842,500 830,484 826,470", -.08), ("854,520 870,512 890,512 902,518", -.07)):
        stem = [tuple(map(float, k.split(","))) for k in path.split()]
        g.spray([(x + 5 * (y < 500), y + 9) for x, y in stem], 9.0, .12, depth + .07, .12, 5.6, .0012, .46)
        g.spray(stem, 9.2, .42, depth, .22, 5.8, .0014, .45)
    g.mesh("table-leaves", leaf_tones((.085, .080, .070), (.215, .20, .165), (.375, .345, .30), (.60, .55, .47)), (.17, .15, .12))
    move(book("", 0.27, 0.20, 0.040, 61, (0.42, 0.37, 0.36)), (0.170, -0.495, z), 8)
    move(book("", 0.235, 0.175, 0.036, 62, (0.47, 0.385, 0.36)), (0.155, -0.485, z + .0405), 12)
    cover = mat("book-photo", (1, 1, 1), 0.5, image=tex.abstract(66, 512, 380, (0.26, 0.21, 0.20), (0.95, 0.78, 0.70)))
    q = mesh_obj("book-photo", [(-.10, -.075, 0), (.105, -.075, 0), (.105, .08, 0), (-.10, .08, 0)], [(0, 1, 2, 3)], cover, [(0, 0), (1, 0), (1, 1), (0, 1)])
    move(q, (0.155, -0.485, z + .0775), 12)


def side_things():
    fm = mat("table-frame", (0.055, 0.055, 0.065), 0.35, 0.5)
    top = mat("side-top", (0.085, 0.08, 0.085), 0.3, 0.3)
    x0, x1, y0, y1, h = -1.96, -1.575, 0.825, 1.20, 0.50
    box("side-top", (x1 - x0, y1 - y0, .018), ((x0 + x1) / 2, (y0 + y1) / 2, h - .009), top, .004)
    for x in (x0 + .012, x1 - .070):
        for y in (y0 + .012, y1 - .012):
            box("side-leg", (.014, .014, h - .018), (x, y, 0), fm, .002, base=True)
    # a wire stand with a leaning tablet, half out of the picture
    ring = [(-1.69 + .055 * math.cos(a), 0.99 + .055 * math.sin(a), h + .006) for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    tube("stand-ring", ring, .004, fm, 8, False, True)
    tube("stand-arm", [(-1.645, .99, h + .005), (-1.650, .99, h + .13), (-1.70, 1.0, h + .20), (-1.80, 1.02, h + .235)], .004, fm, 8)
    # the floor lamp behind the arm
    x, y = -1.383, 1.90
    bm = black_metal()
    z = EYE.on(85, 299, "y", y)[2]
    r = 0.131
    dome = [(0, r * 1.44), (r * .16, r * 1.43), (r * .36, r * 1.34), (r * .56, r * 1.14), (r * .74, r * .84), (r * .87, r * .50), (r * .96, r * .18), (r, 0)]
    to = math.degrees(math.atan2(EYE.at[1] - y, EYE.at[0] - x))
    lights = tuple((round((to + a) % 360, 1), w, c, 0) for a, w, c in ((-34, 5, (.12, .11, .105)), (-22, 11, (.045, .04, .04)), (34, 9, (.05, .045, .045)), (-84, 5, (.11, .10, .10)), (84, 5, (.09, .08, .085))))
    gloss_ring("floor-lamp-shade", dome, (x, y, z), lights, (.066, .062, .066), ((0, .8), (.35, 1.05), (.8, 1), (1, .85)), (0, 0, 0), 56)
    gloss_ring("floor-lamp-knob", [(0, r * 1.62), (.009, r * 1.60), (.011, r * 1.52), (.007, r * 1.42)], (x, y, z), lights, (.12, .11, .11), rot=(0, 0, 0), seg=20)
    gloss_ring("floor-lamp-rim", [(r * 1.004, .003), (r * 1.004, -.004), (r * .985, -.010)], (x, y, z), ((round(to % 360, 1), 52, (.95, .80, .62), 0),), (.16, .13, .11), rot=(0, 0, 0), seg=56)
    inn = lathe("floor-lamp-in", [(r * .985, .001), (r * .92, r * .10), (r * .5, r * .13), (0, r * .14)], (x, y, z),
                mat("shade-warm", (0.95, 0.80, 0.62), 0.8, emit=WARM, emit_strength=3.0), 56, inside=True)
    bulb = lathe("floor-lamp-bulb", [(0, .012), (.03, .02), (.036, .045), (.02, .08), (0, .09)], (x, y, z), glow(), 24)
    tag([inn, bulb], light="none"); inn.visible_shadow = bulb.visible_shadow = False
    tube("floor-lamp-pole", [(x - .012, y, .02), (x - .012, y, z + r * 1.0)], .0065, mat("brass-dark", (0.30, 0.25, 0.21), 0.35, 0.7), 10, False)
    lathe("floor-lamp-foot", [(0, 0), (.13, 0), (.13, .015), (.02, .022), (0, .022)], (x - .012, y, 0), bm, 40)
    spot("floor-lamp", (x, y, z + .02), (x, y, 0), LAMP, 30, 178, 0.35, 0.05)


# -- outside ---------------------------------------------------------------------------------------------


@tex.cached
def lounge_city(rect, scale=0.8, seed=8):
    """What the glass shows: rain cloud, one tall pink sign, blue panels, amber dots over dark gardens."""
    s = Sheet(rect, scale)
    r = np.random.default_rng(seed)
    s.sky([(-300, (.185, .185, .23)), (0, (.22, .22, .275)), (110, (.265, .265, .34)), (190, (.30, .30, .385)), (300, (.23, .23, .30)), (600, (.12, .12, .16))], .22, seed)
    ground = 432

    def blocks(shade, lo, hi, step):
        def go(p):
            x = rect[0]
            while x < rect[2]:
                w = step * (.5 + r.random()); top = lo + (hi - lo) * r.random()
                p.rect(x, top, x + w, ground + 40, tuple(shade * q for q in (1, 1, 1.22)))
                x += w * (.8 + r.random() * .8)
        return go
    s.layer(blocks(.185, 205, 290, 60), 8)
    s.layer(lambda p: (p.rect(1230, 95, 1330, 420, (.125, .125, .16)), p.rect(1150, 215, 1215, 420, (.13, .13, .165)), p.rect(1000, 225, 1080, 420, (.115, .115, .145))), 7)
    s.layer(blocks(.12, 250, 330, 70), 6)

    def trees(p):
        for _ in range(170):
            x = rect[0] + r.random() * (rect[2] - rect[0]); y = 345 + 70 * r.random()
            p.dot(x, y, 16 + 26 * r.random(), (.04, .044, .055))
        for _ in range(60):
            p.dot(1000 + r.random() * 95, 225 + 95 * r.random(), 10 + 12 * r.random(), (.075, .078, .10))
    s.layer(trees, 7)
    s.layer(lambda p: (p.poly([(560, 40), (872, 108), (1008, 140), (985, 162), (960, 190), (880, 240), (560, 300)], (.105, .105, .13)),
                       p.poly([(560, 260), (905, 215), (925, 420), (560, 440)], (.085, .085, .11))), 4)
    s.layer(lambda p: p.line([(560, 34), (872, 104), (1006, 138)], (.42, .42, .52), 5), 2)

    far = [(1420 + q * 110, 120 + 90 * r.random(), 40 + 50 * r.random(), 18 + 60 * r.random()) for q in range(7)]
    specks = []
    for _ in range(150):
        c = [(1, .74, .5), (1, .88, .76), (.75, .8, 1), (1, .4, .55)][r.integers(4)]
        g = .10 + .45 * r.random() ** 2.4
        specks.append((rect[0] + r.random() * (rect[2] - rect[0]), 262 + 95 * r.random(), 1.6 + 3.2 * r.random(), tuple(q * g for q in c)))

    def panels(p):
        p.rect(1240, 152, 1340, 177, (.50, .56, .74)); p.rect(1241, 225, 1330, 246, (.27, .25, .31)); p.rect(1243, 266, 1330, 283, (.56, .60, .72)); p.rect(1247, 288, 1320, 303, (.44, .48, .60))
        p.rect(1028, 186, 1041, 216, (.80, .78, .90)); p.rect(1040, 183, 1043, 214, (.6, .25, .4))
        p.rect(1040, 212, 1075, 215, (.42, .38, .46)); p.rect(975, 267, 1016, 275, (.60, .44, .50)); p.rect(945, 257, 962, 263, (.5, .42, .5))
        for x, y, w, h in far:
            for i in range(int(w / 9)):                    # office floors, some windows lit
                for j in range(int(h / 11)):
                    if (i * 7 + j * 5 + int(x)) % 3:
                        p.rect(x + i * 9, y + j * 11, x + i * 9 + 5, y + j * 11 + 5, (.40, .42, .52) if (i + j) % 4 else (.66, .55, .45))
    s.light(panels, 2.6, 15, .55, .9)
    s.light(lambda p: p.rect(1182, 193, 1203, 272, (.82, .36, .70), 2), 1.6, 24, .85, 1.0)
    s.layer(lambda p: [p.rect(1188, 199 + i * 10.4, 1197, 205 + i * 10.4, (1, .80, .98), 2) for i in range(7)], 1.2, True, .6)

    def dots(p):
        for x, y, q, c in [(991, 327, 5.5, (1, .71, .50)), (1038, 330, 5, (1, .73, .55)), (1030, 356, 5, (.95, .81, .83)), (1050, 291, 5, (1, .76, .65)), (1059, 283, 4.5, (1, .73, .57)),
                           (1028, 275, 4, (.9, .60, .40)), (984, 298, 5, (.75, .55, .42)), (1080, 280, 4.5, (.8, .62, .48)), (1070, 269, 3.5, (.75, .65, .65)), (1098, 288, 5, (1, .76, .65)),
                           (1190, 312, 5, (1, .75, .61)), (1209, 311, 5, (1, .75, .57)), (1132, 316, 4, (1, .63, .55)), (1142, 330, 6, (.9, .45, .45)), (1162, 315, 6, (.60, .66, .74)),
                           (1195, 340, 5, (.75, .28, .42)), (1010, 327, 3.5, (.62, .65, .75)), (1088, 348, 4, (.55, .60, .70)), (1201, 399, 4.5, (.95, .76, .65)), (935, 327, 4, (.8, .55, .4)),
                           (1077, 321, 3.5, (.8, .5, .4)), (1131, 250, 4, (.8, .75, .6)), (1050, 318, 9, (.45, .32, .36)), (880, 255, 4, (.45, .45, .55)), (1258, 360, 9, (.40, .32, .30))]:
            p.dot(x, y, q * .78, c)
        for q in specks:
            p.dot(*q)
    s.light(dots, 1.7, 12, .6, .95)
    s.mirror(ground, rect[3], .5, (12, 2), .9, .35)
    return s.image()


def patio():
    """The wet paving just outside, a round table, pots, the corner of next door's roof; then the city."""
    x0 = W / 2 + .10
    pave = mat("patio-pavers", (1, 1, 1), 0.4, image=tex.tiles((0.250, 0.238, 0.300), 3, 3, 14, 1024, grout=(0.030, 0.029, 0.042), gap=26, vary=0.30, stagger=0.5, veins=0.1, bevel=0.5),
               fx="wet", wet=0.55, wetblur=1.2, ripple=0.5)
    a, b = EYE.on(1000, 430, "z", -.03), EYE.on(1200, 432, "z", -.03)         # where the paving stops and the garden begins
    end = lambda y: a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
    g = mesh_obj("patio-ground", [(x0, -5, -.03), (end(-5), -5, -.03), (end(9), 9, -.03), (x0, 9, -.03)], [(0, 1, 2, 3)], pave)
    map_uv(g, 0.62)
    hedge = [move(shrub(.55 + .12 * (i % 3), 70 + i, 1.0, 230, (.13, .05), (.050, .056, .055), 5), (end(y) + .25, y, -.05)) for i, y in enumerate(np.arange(-3.2, 7.4, .85))]
    dark = mat("patio-dark", (0.13, 0.125, 0.155), 0.5)
    tx, ty, tz = 5.40, 3.44, .435
    tag([lathe("patio-table-leg", [(0, 0), (.13, 0), (.10, .2), (.10, tz + .03), (0, tz + .03)], (tx - .12, ty, -.03), dark, 20), box("patio-table-leg", (.07, .07, tz + .03), (tx + .50, ty - .22, -.03), dark, .01, base=True)], part="vista")
    top = lathe("patio-table", [(0, 0), (.58, 0), (.60, .012), (.60, .028), (0, .032)], (tx, ty, tz), mat("wet-stone", (0.62, 0.61, 0.70), 0.25), 48)
    pots = [move(bushy_pot(0.42, 5, 0.52, (0.10, 0.055), "deep", 0.145, 0.27, "round", (0.50, 0.46, 0.48), 14, True), (4.62, 3.14, -.03)),
            move(strappy_pot(0.66, 6, 0.40, 26, 0.05, "deep", 0.18, 0.40, "round", (0.18, 0.18, 0.20), wet=True), (3.95, 3.45, -.03)),
            move(bushy_pot(0.55, 8, 0.75, (0.12, 0.06), "deep", 0.20, 0.38, "round", (0.22, 0.22, 0.24), 12, True), (4.6, 4.3, -.03))]
    parts = [top]
    for q in pots + hedge:
        parts += q
    tag([g, *parts], part="vista"); blur(*parts)
    for q in pots:
        tag([o for o in q], light="vertex")
    area("sky", (6.2, 2.5, 5.5), (5.6, 2.5, 0), (0.56, 0.55, 0.80), 45, (6, 8))
    for r, c, n, k in (((1174, 425, 1214, 536), (.78, .46, .70), 1, .75), ((1012, 420, 1046, 510), (.72, .40, .62), 2, .7), ((1068, 425, 1092, 500), (.60, .42, .55), 4, .5), ((1240, 480, 1285, 520), (.62, .60, .70), 5, .5)):
        wet_streak(EYE, r, -.022, c, n, k)
    rect = (560, -260, 2300, 760)
    card(HERO, rect, 16, lounge_city(rect), "city")


def glass_wall(frame):
    y0, y1, _, z1 = DOORS
    rain = mat("rain-glass", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=1.15, strings=1.0)
    w = window(y1 - y0, z1, glass=rain, frame=0.075, depth=0.10, material=frame, mull=0.044, split=[(y1 - 1.94) / (y1 - y0), (y1 - 0.735) / (y1 - y0), (y1 + 0.52) / (y1 - y0)])
    move(w, (W / 2 + .02, (y0 + y1) / 2, 0), -90)
    box("door-stile", (.04, .026, z1 - .1), (W / 2 - .035, 0.785, .04), frame, .004, base=True)
    box("door-track", (.13, y1 - y0, .018), (W / 2 - .06, (y0 + y1) / 2, 0), frame, .003, base=True)
    h = EYE.on(1107, 300, "x", W / 2 - .06)
    box("door-pull", (.022, .02, .24), (W / 2 - .065, 0.775, h[2] - .12), black_metal(), .006, base=True)
    box("door-head", (.10, y1 - y0 + .1, .05), (W / 2 - .02, (y0 + y1) / 2, z1 - .02), frame, .004, base=True)


def rest_of_room(c):
    """What the painting does not show: an armchair in the corner, a low media bench, the way in."""
    s = c["sofa"]
    ax, ay, t = 1.75, -2.45, 40
    parts = [move(soft_block("chair-seat", .62, .66, .17, .03, (.004, .01, .02), (14, 14, 5), s, 31, .006), (0, -.02, .27)),
             move(soft_block("chair-base", .62, .66, .12, .02, (0, 0, 0), (12, 12, 3), s, 32, .001), (0, 0, .15)),
             move(soft_block("chair-back", .82, .17, .62, .05, (.005, .03, .01), (16, 5, 14), s, 33, .01), (0, .38, .15))]
    for x in (-.37, .37):
        parts.append(move(soft_block("chair-arm", .12, .76, .44, .03, (.004, .004, .005), (4, 16, 10), s, 34, .002), (x, .02, .15)))
    move(parts, (ax, ay, 0), 180 - t)
    wood = timber("joinery", (0.205, 0.165, 0.150))
    map_uv(box("media-bench", (2.2, .42, .42), (-.35, -D / 2 + .22, .08), wood, .006, base=True), (.6, 1.6))
    box("media-plinth", (2.1, .34, .08), (-.35, -D / 2 + .20, 0), mat("console-gap", (0.05, 0.045, 0.05), 0.9), base=True)
    box("tv", (1.35, .05, .78), (-.35, -D / 2 + .07, .78), mat("tv-black", (0.03, 0.03, 0.035), 0.12), .008, base=True)


def build():
    mat("pages", (0.30, 0.275, 0.26), 0.9)
    ambient((0.59, 0.59, 0.605), 1.0)
    wall = mat("wall", (1, 1, 1), 0.95, image=tex.plaster((0.36, 0.34, 0.355), 1, 0.08), scale=(1, 1), soft=1)
    ceil = mat("ceiling", (1, 1, 1), 0.95, image=tex.plaster((0.68, 0.64, 0.64), 4, 0.06))
    floor = mat("floor", (1, 1, 1), 0.42, image=tex.planks((0.185, 0.132, 0.114), 6, 5, 1024, 0.62, 2, 0.14), fx="wet", wet=0.9, wetblur=4.4, ripple=0.0)
    skirt = mat("skirting", (0.30, 0.285, 0.30), 0.6)
    room_shell(W, D, H, wall, floor, ceil, right=[DOORS], skirting=skirt)
    nib = mat("nib", (1, 1, 1), 0.95, image=tex.plaster((0.42, 0.395, 0.41), 1, 0.08))
    ghost(box("nib", (W / 2 - 2.272, D / 2 - 3.2, H), ((W / 2 + 2.272) / 2, (D / 2 + 3.2) / 2, 0), nib, base=True, uv=0.4))
    frame = mat("window-frame", (0.040, 0.039, 0.046), 0.5)
    mat("window-bead", (0.15, 0.148, 0.175), 0.5)
    glass_wall(frame)
    patio()
    top, low = [(728, 6), (795, -10), (868, -28)], [(712, 452), (790, 470), (868, 492)]
    folds = [fold([(x0, y0), (x1, 200), (x1 + 1, 330), (x2, 470)], w, d, k, (0, 0)) for x0, x1, x2, y0, w, d, k in ((735, 733, 728, 0, 7, .009, .4), (751, 749, 745, -2, 9, .010, -.3), (770, 769, 766, -6, 9, .013, .3), (788, 788, 786, -10, 9, .010, -.3),
             (808, 809, 809, -14, 11, .017, .2), (827, 829, 830, -18, 11, .018, -.2), (844, 846, 848, -22, 8, .010, .2), (859, 860, 862, -24, 8, .016, .2))]
    valleys = [([(x0, 0), (x1, 230), (x2, 470)], w, k) for x0, x1, x2, w, k in ((748, 743, 735, 5, .22), (766, 762, 757, 7, .26), (787, 783, 779, 8, .28), (806, 803, 801, 4, .16), (829, 826, 825, 4, .22), (850, 848, 847, 5, .24))]
    hung("curtain", EYE, (2.44, 2.80), -81, (top, low, [(728, 6), (719, 180), (716, 300), (712, 452)], [(868, -28), (867, 180), (867, 300), (868, 492)]), folds, (.345, .347, .392), 21, (30, 14), .02, (.18, .22), valleys,
         tone=lambda u, v: np.interp(u, (0, .30, .60, .90, 1), (.70, .70, 1.0, 1.36, .95)) * np.interp(v, (0, .35, 1), (.62, 1.0, 1.05)), size=(768, 512), weave=.012)

    joinery(); console_things()
    c = cloths()
    sofa(c)
    cushions()
    throw()
    edge_light()
    coffee_table(); side_things(); rest_of_room(c)
    rug_m = mat("rug", (1, 1, 1), 0.98, image=worn_rug((0.440, 0.385, 0.372), 0.50, 9, cells=(6, 4), dash=(18, 11), drift=1.45, row=7, crisp=1.5, bite=.85))
    x0, x1, y0, y1 = -1.70, 2.20, -2.35, 1.18
    r = box("rug", (x1 - x0, y1 - y0, .014), ((x0 + x1) / 2, (y0 + y1) / 2, 0), rug_m, .005, base=True)
    map_uv(r, (1 / 1.35, 1 / 0.85))
    move(downlight((0, 0, H), watts=5, angle=95, radius=0.036), (1.460, 2.877, 0))
    move(downlight((0, 0, H), watts=5, angle=95, radius=0.036), (-1.0, -1.6, 0))

    area("window-light", (W / 2 - 0.10, 0.6, 1.35), (0, 0.4, 0.5), VIOLET, 22, (3.4, 2.2))
    area("window-graze", (2.25, 1.55, 1.45), (2.74, 2.45, 1.45), (0.72, 0.68, 0.76), 6, (0.25, 2.2))
    area("floor-sheen", (2.80, 0.6, 0.55), (2.35, 0.5, 0), (0.74, 0.72, 0.90), 17, (3.0, 0.4))
    area("lamp-side", (-2.6, 2.0, 2.4), (0.1, 0.9, 0.4), LAMP, 14, (0.7, 0.7))
    area("downlights", (0.3, 0.2, 2.62), (0.3, 0.2, 0), LAMP, 10, (3.6, 2.6))
    point("console-glow", (-1.75, 2.95, 1.12), LAMP, 4.5, 0.10)
    point("lamp-behind", (-1.72, 3.02, 1.16), LAMP, 7.0, 0.12)
    point("wall-low", (0.15, 2.95, 1.02), LAMP, 2.6, 0.12)
    area("ceiling-bounce", (-0.1, 1.9, 2.15), (-0.1, 2.0, 2.8), (1.0, .93, .88), 5, (2.6, 1.6))
    point("nib-fill", (1.95, 2.45, 1.15), LAMP, 4.5, 0.15)
    area("seat-light", (-0.1, 0.55, 1.9), (0.0, 1.0, 0.45), LAMP, 9, (2.2, 0.3))
    spot("lamp-on-cushion", (-1.62, 1.55, 1.50), (-1.36, 1.25, .72), LAMP, 84, 66, 1.0, .06)
    hero(*HERO)
    someone("sofa", (0.02, 0.98, 0.46), (-0.9, -1.5), "sit", ("sofa", "sitting", "wine", "reading", "talking", "watching"))
    someone("sofa-end", (0.98, 0.94, 0.46), (-0.6, -1.6), "sit", ("curled up", "lounging", "relaxing", "resting"))
    someone("doors", (2.10, 0.35, 0), (.2, -1.2), "stand", ("window", "rain", "looking out", "thinking"))
    someone("bookshelf", (1.85, 2.45, 0), (.2, .6), "stand", ("books", "choosing", "shelf"))
    return {"waterLevel": TABLE[2], "rain": {"size": [6, 4, 12], "at": [6.4, 0, -2], "count": 350, "opacity": 0.10}, "probe": [0.2, 1.1, 1.0], "halo": 0.05,
            "look": {"focus": [1000, 10000, 2.5], "brush": 0.3, "bloom": .4, "neutral": .5, "ink": .4}, "key": {"power": 2.7, "side": -1}, "rim": {"from": [4, 2.6, -2], "color": "#8f86d8", "power": .35}}
