"""The buildings, trees and street things of the miniature blocks. Each one stands on 0,0 with its front facing south (-y)."""
import math
import random

FLOOR = 2.9


def lit(rnd, share=0.45, cool=0.0):
    r = rnd.random()
    return 'win-cool' if r < cool else 'win-warm' if r < cool + share else 'win-dark'


def window(g, x, z, w, h, y, glass, bars=1, frame='frame'):
    """A framed window on a wall whose face is at -y."""
    t = .09
    g.box(frame, x, -y - .03, z - t, w + 2 * t, .1, h + 2 * t)
    g.pane(glass, x, z, w, h, -y - .09)
    for i in range(1, bars + 1):
        g.pane(frame, x - w / 2 + w * i / (bars + 1), z, .06, h, -y - .11)
    g.pane(frame, x, z + h * .52, w, .06, -y - .11)
    g.box('trim-light', x, -y - .12, z - t - .1, w + .4, .24, .1)


def door(g, x, y, z=0.0, w=1.0, h=2.15, mat='door'):
    g.box('frame', x, -y - .03, z, w + .22, .12, h + .12)
    g.box(mat, x, -y - .08, z, w, .1, h)
    g.pane('win-warm', x, z + h - .5, w * .7, .3, -y - .14)


def chimney(g, x, y, z, h, mat='brick', w=.8, d=.6):
    g.box(mat, x, y, z, w, d, h)
    g.box(mat, x, y, z + h - .25, w + .18, d + .18, .18)
    for s in (-1, 1):
        g.tube('roof-tile', x + s * w * .22, y, z + h, .13, .35, 6)


def each_side(g, w, d):
    """Go round the four walls: yields (which, width of this wall, distance to its face) with the frame turned to it."""
    for k, (across, out) in enumerate(((w, d), (d, w), (w, d), (d, w))):
        with g.at(turn=90 * k):
            yield k, across, out / 2


def house(g, rnd, w=11, d=9, floors=2, roof='roof-tile', wall='render', porch=True, chim=True, garage=None, wing=None):
    """A suburban house like the ones along the street in the neighbourhood painting: hipped tiles, cream walls.
    `wing` puts a room out in front on the left under its own 'gable' or 'hip'; `garage` is how far right a garage stands.
    Returns where the front door is."""
    H = floors * FLOOR
    top, n0 = .35 + H, max(1, int(w // 3.6))
    fx = w * .25 if wing else ((n0 // 2) + .5) * w / n0 - w / 2
    g.box('stone', 0, 0, 0, w + .1, d + .1, .35)
    g.box(wall, 0, 0, .35, w, d, H)
    if floors > 1:
        g.box('trim-light', 0, 0, .35 + FLOOR - .1, w + .12, d + .12, .16)
    g.hip(roof, w, d, top, min(w, d) * .3)
    for k, across, y in each_side(g, w, d):
        n = max(1, int(across // 3.6))
        for fl in range(floors):
            if k == 0 and wing:
                if fl:
                    window(g, fx, .35 + fl * FLOOR + .95, 1.5, 1.35, y, lit(rnd, .6))
                continue
            for i in range(n):
                x = (i + .5) * across / n - across / 2
                if k == 0 and fl == 0 and i == n // 2:
                    continue
                if k in (1, 3) and rnd.random() < .35:
                    continue
                window(g, x, .35 + fl * FLOOR + .95, 1.5 if k in (0, 2) else 1.1, 1.35, y, lit(rnd, .6 if k == 0 else .4))
        if k == 2 and rnd.random() < .7:                           # a light over the back door
            door(g, 0, y, .1)
            g.box('lamp', .8, -y - .14, 2.2, .16, .16, .24, bottom=True)
            g.box('path', 0, -y - 1.3, 0, 4.2, 2.6, .1)
    if wing:
        ww, wd = w * .44, 2.1
        with g.at(-w / 2 + ww / 2, -d / 2 - wd / 2):
            g.box('stone', 0, 0, 0, ww + .1, wd + .1, .35)
            g.box(wall, 0, 0, .35, ww, wd, H)
            for fl in range(floors):
                window(g, 0, .35 + fl * FLOOR + .8, 2.2, 1.55, wd / 2, lit(rnd, .75), 2)
            with g.at(0, 1.8, 0, 90):
                if wing == 'gable':
                    g.gable(roof, wd + 3.6, ww, top, ww * .4, .35, wall, 'trim-light')
                else:
                    g.hip(roof, wd + 3.6, ww, top, ww * .34)
    door(g, fx, d / 2, .35)
    g.box('stone', fx, -d / 2 - .5, 0, 1.8, 1.0, .33)
    if porch:
        v = [(fx - 1.7, -d / 2, 3.05), (fx + 1.7, -d / 2, 3.05), (fx + 1.7, -d / 2 - 1.7, 2.65), (fx - 1.7, -d / 2 - 1.7, 2.65)]
        g.quad('roof-slate', v[3], v[2], v[1], v[0])
        g.quad('trim', v[0], v[1], v[2], v[3])
        for s in (-1, 1):
            g.box('trim-light', fx + s * 1.5, -d / 2 - 1.55, 0, .12, .12, 2.68)
        g.box('lamp', fx + .85, -d / 2 - .14, 2.15, .16, .16, .24, bottom=True)
    if chim:
        chimney(g, w * .22, d * .08, top + .6, 2.1)
    if garage:
        with g.at(garage, .8):
            gw = 3.7
            g.box(wall, 0, 0, 0, gw, d - 1.6, 2.6)
            g.gable(roof, gw, d - 1.6, 2.6, .9, .3, wall) if floors > 1 else g.box('roof-slate', 0, 0, 2.6, gw + .4, d - 1.2, .18, bottom=True)
            for i in range(6):
                g.box('metal-dark', 0, -(d - 1.6) / 2 - .04, .1 + i * .37, 2.9, .1, .34)
    return fx


def home_house(g, rnd):
    """The home from its painting: long and low, dark brick, a wide tiled hip roof, the lit bedroom behind big glass, and the
    pool, deck and barbecue down its east side. Its front faces south; 0,0 is the middle of the house itself."""
    w, d, H = 13.6, 25, 2.85
    f = -d / 2
    g.box('stone', 0, 0, 0, w + .1, d + .1, .3)
    porch0, porch1 = -.6, 1.9                                     # the porch is a bay between the bedroom and the timber wall
    x0, x1, deep = -w / 2 + 1.3, porch0 - .5, 3.4
    m, ww = (x0 + x1) / 2, x1 - x0
    g.box('brick-dark', (porch0 + w / 2) / 2, .9, .3, w / 2 - porch0, d - 1.8, H)
    g.box('brick-dark', (-w / 2 + porch0) / 2, deep / 2, .3, porch0 + w / 2, d - deep, H)
    g.box('brick-dark', (-w / 2 + x0) / 2, f + deep / 2, .3, x0 + w / 2, deep, H)
    g.box('brick-dark', (x1 + porch0) / 2, f + deep / 2, .3, porch0 - x1, deep, H)
    g.box('brick-dark', m, f + .2, .3, ww, .4, .22)
    g.box('brick-dark', (w / 2 + porch1) / 2, f + .9, .3, w / 2 - porch1, 1.8, H)
    g.box('brick-dark', porch1 - .35, f + .35, .3, .7, .7, H)
    g.box('trim', 0, 0, .3 + H - .12, w + 1.5, d + 1.5, .2)
    g.hip('roof-home', w, d, .3 + H + .08, 2.7)
    # the bedroom, a real room behind glass from floor to eaves: bed, bedside lamps, two pictures, curtains
    back = f + deep
    g.quad('timber', (x0, f + .1, .5), (x1, f + .1, .5), (x1, back, .5), (x0, back, .5))
    g.pane('room', m, .5, ww, H - .3, back - .02)
    for x in (x0 + .01, x1 - .01):
        g.quad('room', (x, f + .1, .5), (x, back, .5), (x, back, .3 + H), (x, f + .1, .3 + H))
    g.quad('room-light', (x0, f + .3, H + .1), (x1, f + .3, H + .1), (x1, back, H + .1), (x0, back, H + .1))
    g.box('timber', m + .3, back - .14, .5, 2.3, .12, 1.15)
    g.box('cloth-b', m + .3, back - 1.25, .5, 1.9, 2.1, .42)
    g.box('cloth-a', m + .3, back - 1.6, .92, 2.0, 1.4, .1)
    for s in (-1, 1):
        g.box('cloth-c' if s > 0 else 'cloth-b', m + .3 + s * .45, back - .42, .92, .7, .4, .18)
        g.box('timber', m + .3 + s * 1.45, back - .3, .5, .45, .45, .45)
        g.tube('bulb', m + .3 + s * 1.45, back - .3, 1.05, .15, .24, 8, .1)
        g.box('trim', m + .3 + s * .75, back - .06, 1.85, .75, .05, .6)
    g.box('cloth-b', x1 - .25, f + .32, .5, .45, .1, H - .3)
    g.box('cloth-b', x0 + .2, f + .32, .5, .36, .1, H - .3)
    for x, z, fw, fh in ((m, .44, ww + .16, .1), (m, H - .02, ww + .16, .14), (x0, .5, .1, H - .45), (x1, .5, .1, H - .45), (m - ww * .08, .5, .08, H - .45)):
        g.box('frame', x, f - .02, z, fw, .12, fh)
    # porch: steps, timber door, its light
    pc = (porch0 + porch1 - .7) / 2
    with g.at(pc, f + 1.8):
        door(g, 0, 0, .3, 1.05, 2.2, 'timber')
    g.box('stone', pc, f + .55, 0, 1.9, 2.3, .28)
    g.box('stone', pc, f - .75, 0, 2.3, .6, .15)
    g.box('lamp', pc, f + .9, H - .02, .16, .16, .1, bottom=True)
    # timber cladding with two tall windows
    for i in range(6):
        g.box('timber', 3.55, f - .04, .55 + i * .4, 1.5, .1, .36)
    for x in (2.4, 4.9):
        g.box('frame', x, f - .02, .5, .8, .12, 2.4)
        g.pane('win-warm', x, .58, .66, 2.24, f - .1)
        g.box('cloth-b', x + .22, f - .11, .58, .2, .02, 2.24)
    # the other sides
    with g.at(turn=-90):
        for x in (-8.5, -4.2, 0, 4, 8.4):
            window(g, x, 1.35, 1.5, 1.2, w / 2, lit(rnd, .5))
    with g.at(turn=180):
        for x in (-4, 3.4):
            window(g, x, 1.1, 1.7, 1.45, d / 2, lit(rnd, .5))
    with g.at(turn=90):                                            # wide glass to the deck and the pool
        for x, ww in ((-8.2, 2.6), (-2, 5), (4.6, 4.2), (9.6, 1.6)):
            g.box('frame', x, -w / 2 - .02, .32, ww + .2, .14, 2.4)
            g.pane('win-warm', x, .4, ww, 2.25, -w / 2 - .1)
            for i in range(1, max(2, round(ww / 1.3))):
                g.box('frame', x - ww / 2 + i * ww / max(2, round(ww / 1.3)), -w / 2 - .12, .4, .07, .05, 2.25)
    # east side: pool, covered deck, barbecue, lawn
    e = w / 2 + .3
    g.box('paving', e + 4, -7.2, 0, 7.8, 10.6, .12)
    g.box('trim-light', e + 4.1, -7.2, .1, 5.2, 8.4, .08)
    g.slab('water', [(e + 1.8, -11.1), (e + 6.4, -11.1), (e + 6.4, -3.3), (e + 1.8, -3.3)], .2)
    g.pane('win-cool', e + 4.1, .24, .5, .16, -11.15)
    for i in range(3):
        with g.at(e + .75, -9.8 + i * 1.7, .12, 90):
            g.box('cloth-b', 0, 0, .22, .62, 1.5, .1)
            g.box('timber', 0, 0, 0, .62, 1.6, .2)
    g.box('timber', e + 3.2, 1.6, 0, 6.4, 6.6, .28)
    for x, y in ((e + 6, -1.3), (e + 6, 4.5), (e + 6, 1.6)):
        g.box('trim', x, y, .28, .16, .16, 2.5)
    g.box('trim', e + 3.1, 1.6, 2.75, 6.8, 6.9, .16, bottom=True)
    for i in range(7):                                             # lights on a string along the deck
        g.box('lamp', e + 6.25, -1.4 + i, 2.42 - .22 * math.sin(math.pi * i / 6), .11, .11, .14, bottom=True)
    g.box('cloth-a', e + 1.4, 3.6, .28, 2.2, .9, .42)
    g.box('timber', e + 2.9, 1.2, .28, 1.9, 1.0, .45)
    g.box('paving', e + 3.6, 8.2, 0, 6.4, 5.4, .1)
    g.box('stone', e + 5.9, 8.2, .1, .9, 3.4, .9)
    g.box('metal-dark', e + 5.85, 8.2, 1.0, .75, 1.3, .32)
    cafe_table(g, e + 2.6, 8.2)


def lace(g, x0, x1, y, z, deep=.26):
    """The iron lacework under a verandah roof: an openwork band, and a fine bracket curving down to each post."""
    m, w = (x0 + x1) / 2, x1 - x0
    for zz, t in ((z - .06, .07), (z - deep - .03, .045)):
        g.pane('iron', m, zz, w, t, y)
    n = max(4, round(w / .15))
    for i in range(n):
        x = x0 + (i + .5) * w / n
        g.quad('iron', (x - .055, y, z - deep / 2 - .03), (x, y, z - deep), (x + .055, y, z - deep / 2 - .03), (x, y, z - .05))
        g.pane('iron', x + w / n / 2, z - deep, .022, deep, y)
    r, k = min(.75, w * .3), 5
    for s, px in ((1, x0), (-1, x1)):
        c = [(px + s * r * (1 - math.cos(math.pi / 2 * i / k)), z - deep - r + r * math.sin(math.pi / 2 * i / k)) for i in range(k + 1)]
        for (xa, za), (xb, zb) in zip(c, c[1:]):
            g.quad('iron', (xa, y, za - .05), (xb, y, zb - .05), (xb, y, zb + .01), (xa, y, za + .01))
        for i in (2, 3, 4):                                         # curls between the bracket and the band
            g.pane('iron', c[i][0], c[i][1], .035, z - deep - c[i][1], y)
        g.pane('iron', px + s * r * .22, z - deep - r * .42, r * .44, .035, y)


def terrace(g, rnd, w=9.5, d=11, own=False, wall=None, left=True):
    """One terrace house: rendered front, verandah with iron lace, slate roof between parapets, brick wall with a gate.
    `own` is John and Lucia's, with every window lit, small lights under the verandah and the two bikes. The parapet on the
    left belongs to the house next door, except on the first one of a row."""
    H = 3.7
    wall = 'render' if own else wall or rnd.choice(['render-grey', 'brick', 'render-tan', 'brick-dark'])
    g.box(wall, 0, 0, 0, w, d, H)
    a, b, z, h = w / 2, d / 2, H, 2.5
    g.add('roof-slate', [(-a, -b - .2, z), (a, -b - .2, z), (a, 0, z + h), (-a, 0, z + h), (a, b + .2, z), (-a, b + .2, z)],
          [(0, 1, 2, 3), (3, 2, 4, 5)])
    for s in (-1, 1) if left else (1,):   # the parapet walls between neighbours step up past the slates
        x = s * (a - .14 if left and s < 0 else a)
        side = [(-b - .35, 0), (b + .35, 0), (b + .35, z + .35), (0, z + h + .4), (-b - .35, z + .35)]
        for sx in (-.14, .14):
            pts = [(x + sx, yy, zz) for yy, zz in side]
            g.add(wall, pts, [tuple(range(5)) if sx > 0 else tuple(range(4, -1, -1))])
        for (y1, z1), (y2, z2) in zip(side[2:], side[3:]):
            g.quad('trim-light', (x - .18, y2, z2 + .03), (x + .18, y2, z2 + .03), (x + .18, y1, z1 + .03), (x - .18, y1, z1 + .03))
        g.quad(wall, (x - .14, -b - .35, 0), (x + .14, -b - .35, 0), (x + .14, -b - .35, z + .35), (x - .14, -b - .35, z + .35))
    chimney(g, -a + .5, 1.2, z + h - 1.2, 2.3, wall if wall != 'brick' else 'brick')
    # verandah
    vy, vz = -b - 2.0, 3.0
    g.quad('roof-slate', (-a, vy, vz), (a, vy, vz), (a, -b, vz + .75), (-a, -b, vz + .75))
    g.quad('trim', (-a, -b, vz + .7), (a, -b, vz + .7), (a, vy, vz - .05), (-a, vy, vz - .05))
    g.box('stone', 0, -b - 1.05, 0, w, 2.1, .18)
    posts = [-a + .15, -a + w * .36, -a + w * .66, a - .15]
    for x in posts:
        g.tube('iron', x, vy + .1, .15, .07, vz - .15, 6)
    for x0, x1 in zip(posts, posts[1:]):
        lace(g, x0, x1, vy + .1, vz)
    share = 1.0 if own else .45
    window(g, -w * .27, .95, 1.5, 1.95, b, lit(rnd, share))
    window(g, w * .31, 1.0, 1.1, 1.75, b, lit(rnd, share))
    door(g, w * .03, b, .18, 1.0, 2.2)
    g.box('lamp', -w * .07, -b - .22, 2.1, .2, .2, .34, bottom=True)
    if own:
        for i in range(17):
            g.box('bulb', -a + .5 + i * (w - 1) / 16, vy + .2, vz - .42 - .1 * abs(math.sin(math.pi * i / 4)), .1, .1, .12, bottom=True)
    # the back: a lean-to kitchen, a door with a light, a window or two
    with g.at(turn=180):
        kx, kw, kd = -w * .24, 3.6, 2.6
        g.box(wall, kx, -b - kd / 2, 0, kw, kd, 2.35)
        g.quad('roof-slate', (kx - kw / 2 - .15, -b - kd - .25, 2.35), (kx + kw / 2 + .15, -b - kd - .25, 2.35), (kx + kw / 2 + .15, -b, 3.2), (kx - kw / 2 - .15, -b, 3.2))
        for s in (-1, 1):
            g.add(wall, [(kx + s * kw / 2, -b - kd, 2.35), (kx + s * kw / 2, -b, 2.35), (kx + s * kw / 2, -b, 3.17)], [(0, 1, 2)])
        window(g, kx, 1.05, 1.6, 1.0, b + kd, lit(rnd, .6))
        door(g, w * .09, b, .1)
        window(g, w * .32, 1.0, 1.3, 1.5, b, lit(rnd, .5))
        if rnd.random() < .6:
            g.box('lamp', w * .18, -b - .14, 2.2, .16, .16, .24, bottom=True)
        g.box('path', w * .2, -b - 1.4, 0, w * .56, 2.8, .1)
    # front garden, brick wall, gate
    gy = -b - 4.0
    for x0, x1 in ((-a, w * .03 - .65), (w * .03 + .65, a)):
        g.box('brick-red', (x0 + x1) / 2, gy, 0, x1 - x0, .3, .95)
        g.box('stone', (x0 + x1) / 2, gy, .95, x1 - x0, .4, .08)
    for s in (-1, 1):
        g.box('brick-red', w * .03 + s * .75, gy, 0, .45, .45, 1.3)
        g.box('stone', w * .03 + s * .75, gy, 1.3, .56, .56, .1)
    for i in range(6):
        g.box('iron', w * .03 - .45 + i * .18, gy, .1, .03, .03, 1.0)
    g.box('iron', w * .03, gy, .95, 1.05, .04, .05)
    g.box('path', w * .03, -b - 3.0, 0, 1.1, 2.0, .05)
    for i in range(14 if own else 9):
        x, big = rnd.uniform(-a + .5, a - .5), rnd.uniform(.5, .85) if own else rnd.uniform(.4, .7)
        if abs(x - w * .03) < .55 + big or abs(x + w * .27) < 1.0 and big > .6:
            continue
        if i % 3 == 2:
            flax(g, rnd, x, -b - rnd.uniform(2.7, 3.2), .9)
        else:
            g.blob(rnd.choice(['leaf-dark', 'leaf-dark-b', 'leaf']), x, -b - rnd.uniform(2.7, 3.3), big * .7, big, 1.05, .2, rnd)
    if own:
        for s in (-1, 1):                                          # the big shrubs at the ends of the painted wall
            for i in range(3):
                g.blob('leaf-dark' if i else 'leaf', s * (a - .75) + rnd.uniform(-.35, .35), gy + 1.0 + rnd.uniform(-.2, .3), .6 + .45 * i, .75 - .08 * i, .9, .2, rnd)
        for x, s in ((-a + 2.0, 1.3), (a - 2.0, 1.22)):
            with g.at(x, gy - .5):
                bike(g, s)


def bike(g, s=1.0):
    n, r = 14, .34 * s
    for cx in (-.52 * s, .52 * s):
        ring = [(cx + rr * math.cos(2 * math.pi * i / n), .0, r + rr * math.sin(2 * math.pi * i / n)) for rr in (r, r * .82) for i in range(n)]
        f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        g.add('bike', ring, f)
    P = {'b': (-.52, .34), 'f': (.52, .34), 'c': (-.05, .32), 's': (-.18, .82), 'h': (.38, .86)}
    for p, q in ('bc', 'cs', 'sb', 'ch', 'sh', 'hf'):
        (x1, z1), (x2, z2) = P[p], P[q]
        nx, nz = (z1 - z2), (x2 - x1)
        k = .028 / math.hypot(nx, nz)
        v = [((x1 + nx * k) * s, 0, (z1 + nz * k) * s), ((x1 - nx * k) * s, 0, (z1 - nz * k) * s), ((x2 - nx * k) * s, 0, (z2 - nz * k) * s),
             ((x2 + nx * k) * s, 0, (z2 + nz * k) * s)]
        g.add('bike', v, [(0, 1, 2, 3)])
    g.box('trim', -.2 * s, 0, .84 * s, .26 * s, .12 * s, .05 * s)
    g.box('bike', .38 * s, 0, .92 * s, .05, .5 * s, .04)


def balcony(g, x, y, z, w=2.7, out=1.0):
    """A thin slab with a rail of upright bars, its floor at z, on a wall whose face is at -y."""
    g.box('stone', x, -y - out / 2, z - .14, w, out, .14, bottom=True)
    g.box('iron', x, -y - out + .03, z + .95, w, .06, .06, bottom=True)
    for i in range(8):
        g.pane('iron', x - w / 2 + .03 + i * (w - .06) / 7, z, .05, .95, -y - out + .03)
    for s in (-1, 1):
        xx = x + s * (w / 2 - .03)
        for yy in (-y - .15, -y - out * .5):
            g.quad('iron', (xx, yy, z), (xx, yy + .05, z), (xx, yy + .05, z + .95), (xx, yy, z + .95))
        g.quad('iron', (xx, -y - out, z + .95), (xx, -y, z + .95), (xx, -y, z + 1.01), (xx, -y - out, z + 1.01))


def flats(g, rnd, w=20, d=13, floors=4, wall='brick', shop=False):
    H = floors * 3.0 + (.6 if shop else 0)
    g.box(wall, 0, 0, 0, w, d, H)
    # the roof: a parapet round wet felt, the stair head with its light, vents, pipes and a dish
    r = H + .02
    g.box('roof-flat', 0, 0, r, w - .4, d - .4, .1)
    for x, y, a, b in ((0, -d / 2 + .1, w + .3, .4), (0, d / 2 - .1, w + .3, .4), (-w / 2 + .1, 0, .4, d - .5), (w / 2 - .1, 0, .4, d - .5)):
        g.box('trim-light', x, y, H, a, b, .55)
    with g.at(w * rnd.choice([-.24, .24]), d * .12):
        g.box(wall, 0, 0, r, 3.4, 2.8, 2.5)
        g.box('trim', 0, 0, r + 2.5, 3.8, 3.2, .16, bottom=True)
        with g.at(z=r):
            door(g, .5, 1.4, .1)
            g.box('lamp', -.5, -1.55, 2.1, .16, .16, .24, bottom=True)
    for _ in range(3):
        x, y = rnd.uniform(-w * .4, w * .4), rnd.uniform(-d * .33, -d * .12)
        g.box('metal-dark', x, y, r + .1, 1.5, 1.1, .8)
        g.tube('trim', x, y, r + .9, .4, .08, 8)
    for _ in range(4):
        g.tube('metal', rnd.uniform(-w * .42, w * .42), rnd.uniform(-d * .4, d * .4), r + .1, .14, rnd.uniform(.5, 1.1), 6)
    for k, across, y in each_side(g, w, d):
        n = max(2, int(across // 3.3))
        for fl in range(1 if shop else 0, floors):
            z = fl * 3.0 + (.6 if shop else 0) + .95
            for i in range(n):
                x = (i + .5) * across / n - across / 2
                if k == 0 and i % 2 == 0 and fl >= (2 if shop else 1):
                    window(g, x, z - .85, 1.7, 2.25, y, lit(rnd, .5, .05))
                    balcony(g, x, y, z - .95)
                elif not (k == 0 and fl == 0 and abs(x) < 1.9):
                    window(g, x, z, 1.7, 1.45, y, lit(rnd, .45, .06))
        if k == 2 and shop:                                       # the service side: a door with a lamp, small windows, bins
            door(g, 0, y, 0, 1.3, 2.2, 'metal-dark')
            g.box('lamp', 1.1, -y - .14, 2.3, .2, .2, .24, bottom=True)
            for x in (-w * .36, -w * .2, w * .28):
                window(g, x, 1.3, 1.5, 1.0, y, lit(rnd, .6, .2))
            for i in range(3):
                g.box(('bin', 'metal-dark')[i % 2], -w * .1 + i * .8 - 2.2, -y - .55, 0, .65, .7, 1.05)
    if shop:
        n = max(2, round(w / 6))
        for i in range(n):
            x, sw = (i + .5) * w / n - w / 2, w / n - .5
            shopfront(g, rnd, x, d / 2, sw, 3.0, ['neon-pink', 'neon-cool', 'neon-amber', 'violet'][(i + rnd.randrange(2)) % 4], i)
    else:
        door(g, 0, d / 2, 0, 1.8, 2.3)
        g.box('trim', 0, -d / 2 - .8, 2.6, 3.2, 1.6, .16, bottom=True)
        g.box('lamp', 0, -d / 2 - .9, 2.46, .4, .3, .12, bottom=True)


def shopfront(g, rnd, x, y, w, h, sign, i=0):
    g.box('trim', x, -y - .08, 0, w, .2, h)
    g.pane('win-shop', x, .3, w - .4, h - 1.05, -y - .2)
    for k in range(1, 3):
        g.box('frame', x - w / 2 + w * k / 3, -y - .2, .1, .07, .07, h - .85)
    if i % 2:
        awning(g, x, y + .15, h - .72, w, .95, .4, ('awning', 'cloth-b') if i % 4 == 1 else ('awning-b', 'cloth-b'))
    else:
        g.box('trim', x, -y - .4, h - .7, w, .8, .1, bottom=True)
    g.box('trim', x, -y - .2, h - .58, w * .66, .1, .56)
    g.pane(sign, x, h - .46, w * .5, .34, -y - .27)


def awning(g, x, y, z, w, out, drop, mats, n=None):
    """A striped canvas awning, its back edge at z on a wall whose face is at -y."""
    n = n or max(4, round(w / .55))
    for i in range(n):
        xa, xb = x - w / 2 + i * w / n, x - w / 2 + (i + 1) * w / n
        g.quad(mats[i % 2], (xa, -y - out, z - drop), (xb, -y - out, z - drop), (xb, -y, z), (xa, -y, z))
        g.quad(mats[i % 2], (xa, -y - out, z - drop - .2), (xb, -y - out, z - drop - .2), (xb, -y - out, z - drop), (xa, -y - out, z - drop))


def mall(g, rnd):
    """The shopping mall: a dark clad box, violet strips along its edges, a long glass roof, the food court on the west end."""
    w, d, h = 62, 27, 8.4
    g.box('clad', 0, 0, 0, w, d, h)
    g.box('trim', 0, 0, h, w + .5, d + .5, .5, bottom=True)
    for i in range(1, 14):    # joints in the cladding
        g.box('trim', -w / 2 + i * w / 14, 0, 5.2, .08, d + .12, h - 5.2)
    # the glass roof over the walk, faceted like the skylight in the painting
    rw, rd, z = 44, 7.5, h + .5
    n = 8
    for i in range(n):
        x0, x1 = -rw / 2 + i * rw / n, -rw / 2 + (i + 1) * rw / n
        a, b, c, e = (x0, -rd / 2, z + .2), (x1, -rd / 2, z + .2), (x1, rd / 2, z + .2), (x0, rd / 2, z + .2)
        m = ((x0 + x1) / 2, 0, z + 1.9)
        for p, q in ((a, b), (b, c), (c, e), (e, a)):
            g.add('sky-lit', [p, q, m], [(0, 1, 2)])
        for p in (a, b, c, e):
            bar(g, 'frame', p, m, .07)
    for y in (-rd / 2, rd / 2):
        g.box('trim', 0, y, h + .5, rw + .4, .3, .35)
    for x in (-rw / 2, rw / 2):
        g.box('trim', x, 0, h + .5, .3, rd, .35)
    # violet light strips
    for y in (-d / 2 - .3, d / 2 + .3):
        g.box('violet', 0, y, h - .55, w + .2, .1, .16, bottom=True)
    for x in (-w / 2 - .3, w / 2 + .3):
        g.box('violet', x, 0, h - .55, .1, d + .2, .16, bottom=True)
    # shop windows on the south front, each in a line of violet light, and the way in; the two at the west end are the food court's
    for i in range(8):
        x = -w / 2 + (i + .5) * w / 8
        if i == 4:
            continue
        g.box('trim', x, -d / 2 - .1, 0, 6.6, .25, 4.6)
        g.pane('win-food' if i < 2 else 'win-store', x, .35, 6.0, 3.7, -d / 2 - .24)
        for k in (1, 2):
            g.box('frame', x - 3 + 2 * k, -d / 2 - .24, .35, .08, .06, 3.7)
        if i > 1:
            for s in (-1, 1):
                g.box('violet', x + s * 3.38, -d / 2 - .2, .1, .1, .1, 4.65)
            g.box('violet', x, -d / 2 - .2, 4.7, 6.86, .1, .1, bottom=True)
    fx = -w / 2 + w / 8
    g.box('trim', fx, -d / 2 - .12, 5.15, 14.2, .2, 1.75)
    neon(g, 'neon-pink', fx - 3.5, -d / 2 - .26, 5.65, 5.4, 1.05, 'Nuuryi')
    neon(g, 'neon-amber', fx + 3.7, -d / 2 - .26, 5.65, 4.4, 1.05, 'Aago')
    ex = -w / 2 + 4.5 * w / 8
    g.box('clad', ex, -d / 2 - 1.8, 0, 8.4, 3.6, 6.2)
    g.pane('win-warm', ex, 0, 6.8, 4.6, -d / 2 - 3.63)
    for k in range(5):
        g.box('frame', ex - 3.4 + 1.7 * k, -d / 2 - 3.65, 0, .1, .08, 4.6)
    for s in (-1, 1):
        g.box('violet', ex + s * 3.75, -d / 2 - 3.66, 0, .14, .1, 5.4)
    g.box('violet', ex, -d / 2 - 3.66, 5.3, 7.6, .1, .14, bottom=True)
    g.box('trim', ex, -d / 2 - 4.9, 4.75, 8.8, 2.8, .2, bottom=True)
    g.box('mall-sign', ex, -d / 2 - 3.68, 5.55, 4.2, .1, .5, bottom=True)
    # the food court's big windows round the west end, with two neon signs
    with g.at(-w / 2, 0, 0, -90):
        for i in range(5):
            x = -10 + i * 5
            g.box('frame', x, -.1, .8, 4.6, .2, 4.6)
            g.pane('win-food', x, .95, 4.3, 4.3, -.22)
            g.box('frame', x, -.24, .95, .08, .05, 4.3)
        g.box('trim', 0, -.12, 5.9, 12, .2, 1.4)
        neon(g, 'neon-pink', -3, -.24, 6.3, 4.2, .82, 'Nuuryi')
        neon(g, 'neon-amber', 3, -.24, 6.3, 3.4, .82, 'Aago')
    # back of house
    with g.at(0, 0, 0, 180):
        for x in (-20, -14, 16):
            for i in range(7):
                g.box('metal-dark', x, -d / 2 - .06, .2 + i * .48, 4, .1, .44)
    for x, y in ((-26, 8), (-20, 9), (26, -8), (25, 8), (18, 9.5)):
        g.box('metal', x, y, h + .5, 3.0, 2.2, 1.5)
        g.tube('metal-dark', x, y, h + 2.0, .7, .12, 10)


def bar(g, mat, p, q, t, ends=True):
    """A thin square bar from p to q."""
    d = [b - a for a, b in zip(p, q)]
    n = math.sqrt(sum(c * c for c in d))
    d = [c / n for c in d]
    up = (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0)
    s = (d[1] * up[2] - d[2] * up[1], d[2] * up[0] - d[0] * up[2], d[0] * up[1] - d[1] * up[0])
    k = math.sqrt(sum(c * c for c in s))
    s = [c / k * t / 2 for c in s]
    u = [(s[1] * d[2] - s[2] * d[1]), (s[2] * d[0] - s[0] * d[2]), (s[0] * d[1] - s[1] * d[0])]
    v = []
    for e in (p, q):
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            v.append(tuple(e[c] + s[c] * i + u[c] * j for c in range(3)))
    g.add(mat, v, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)] + ([(3, 2, 1, 0), (4, 5, 6, 7)] if ends else []))


def arch(g, x, z, w, h, y, glass, frame='sand-dark'):
    """A pointed-top gothic window."""
    n, a = 6, w / 2
    top = [(x + a * math.cos(math.pi * i / n), z + h - a + a * 1.25 * math.sin(math.pi * i / n)) for i in range(n + 1)]
    pts = [(x - a, z), (x + a, z)] + top
    g.add(glass, [(px, -y - .06, pz) for px, pz in pts], [tuple(range(len(pts)))])
    big = [(x + (px - x) * 1.22, z - .12 if pz == z else pz + .14) for px, pz in pts]
    g.add(frame, [(px, -y - .03, pz) for px, pz in big], [tuple(range(len(big)))])
    g.box(frame, x, -y - .1, z, .09, .06, h - a * .2)


def sandstone_wing(g, rnd, w, d, floors=2, back=True):
    H = floors * 4.4
    g.box('sand', 0, 0, 0, w, d, H)
    g.box('sand-dark', 0, 0, 0, w + .25, d + .25, .7)
    for z in (4.25, H - .5):
        g.box('sand-dark', 0, 0, z, w + .3, d + .3, .3)
    g.gable('roof-slate', w, d, H, 3.1, .3, 'sand', 'sand-dark')
    for k, across, y in each_side(g, w, d):
        n = max(1, int(across // 3.1))
        for i in range(n):
            x = (i + .5) * across / n - across / 2
            arch(g, x, 1.0, 1.35, 2.5, y, lit(rnd, .6))
            window(g, x, 5.35, 1.2, 1.9, y, lit(rnd, .25), frame='sand-dark')
    n = max(1, int(w // 11))
    for i in range(n):
        chimney(g, (i + .5) * w / n - w / 2, .4, H + 1.9, 3.1, 'sand', 1.0, .8)


def porch_tower(g):
    """The carved entrance: a taller bay with one big arch and steps."""
    g.box('sand', 0, 0, 0, 8.0, 3.2, 10.2)
    g.box('sand-dark', 0, 0, 10.2, 8.5, 3.7, .5, bottom=True)
    for z in (4.9, 8.9):
        g.box('sand-dark', 0, 0, z, 8.3, 3.5, .35)
    arch(g, 0, .7, 3.6, 4.2, 1.6, 'win-warm')
    g.box('door', 0, -1.72, .7, 1.4, .12, 2.7)
    for s in (-1, 1):
        g.box('sand-dark', s * 3.4, -1.75, 0, .8, .7, 10.2)
        g.tube('sand-dark', s * 3.4, -1.6, 10.7, .45, 1.6, 4, 0.02, cap=False)
    for x in (-1.5, 0, 1.5):
        arch(g, x, 5.9, 1.0, 2.3, 1.6, 'win-dark')
    for i in range(4):
        g.box('stone', 0, -2.0 - .45 * i, 0, 6.4 + .3 * i, .5, .7 - .17 * i)


def glass_wing(g, rnd, w=17, d=13):
    """The modern library building: a glass box in a dark frame, floors showing inside, a violet lit top floor."""
    h = 11.4
    g.box('clad', 0, 1.0, 0, w - 1, d - 2.4, h)
    for k, across, y in each_side(g, w, d):
        if k == 2:
            continue
        g.pane('win-glasswall', 0, .2, across - .5, 3.7, -y)
        g.pane('win-glasswall', 0, 4.8, across - .5, 6.2, -y)
        for i in range(int(across // 1.9) + 1):
            x = -across / 2 + .25 + i * (across - .5) / int(across // 1.9)
            g.box('frame', x, -y - .05, .1, .1, .12, h - .4)
        for z in (3.9, 7.8, h - .3):
            g.box('frame', 0, -y - .06, z, across, .22, .75 if z < 5 else .22)
    g.box('trim', 0, 0, h, w + .5, d + .5, .5, bottom=True)
    g.box('clad', 1.5, 1, h + .5, w - 5, d - 4, 2.8)
    for k in range(4):
        g.pane('win-dark', -3 + k * 3, h + .9, 2.7, 1.8, 1 - (d - 4) / 2 - .05)
        g.box('violet', -3 + k * 3, 1 - (d - 4) / 2 - .1, h + 2.7, 2.7, .08, .09, bottom=True)
        g.box('violet', -4.35 + k * 3, 1 - (d - 4) / 2 - .1, h + .9, .08, .08, 1.8)
    g.box('trim', 1.5, 1, h + 3.3, w - 4.6, d - 3.6, .25, bottom=True)


# strokes of a few letters on a grid one unit high; the word is bent from tube like the signs in the food court painting
def _curve(cx, cy, rx, ry, a0, a1, n=8):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


LETTERS = {
    'N': (.8, [[(.05, 0), (.15, 1), (.6, 0), (.75, 1)]]), 'A': (.8, [[(0, 0), (.4, 1), (.75, 0)], [(.17, .38), (.6, .38)]]),
    'C': (.75, [_curve(.4, .5, .36, .5, 50, 310, 10)]),
    'u': (.52, [[(.05, .6)] + _curve(.24, .2, .19, .2, 180, 360, 6) + [(.43, .6), (.45, 0)]]),
    'r': (.4, [[(.06, 0), (.06, .6)], _curve(.26, .38, .2, .2, 180, 50, 5)]),
    'y': (.5, [[(.05, .6), (.24, .06)], [(.45, .6), (.12, -.3)]]), 'i': (.2, [[(.08, 0), (.08, .55)], [(.08, .74), (.09, .82)]]),
    'a': (.55, [_curve(.24, .29, .2, .29, 30, 330, 9), [(.44, .6), (.46, 0)]]),
    'g': (.55, [_curve(.24, .3, .2, .28, 30, 330, 9), [(.44, .6), (.44, -.12)] + _curve(.25, -.12, .19, .2, 0, -160, 6)]),
    'o': (.55, [_curve(.25, .3, .21, .3, 0, 360, 11)]), 'f': (.4, [_curve(.32, .78, .16, .2, 80, 180, 5) + [(.16, 0)], [(.02, .52), (.34, .52)]]),
    'e': (.5, [[(.06, .32), (.42, .32)] + _curve(.24, .3, .19, .3, 10, 310, 9)]),
}


def neon(g, mat, x, y, z, w, h, word):
    """A word in bent neon tube, facing -y, w wide and h high."""
    wide = sum(LETTERS[c][0] for c in word)
    k, at = min(w / wide, h * 1.4), 0
    for c in word:
        for line in LETTERS[c][1]:
            for p, q in zip(line, line[1:]):
                if math.dist(p, q) < 1e-6:
                    continue
                bar(g, mat, (x + (at + p[0] - wide / 2) * k, y, z + p[1] * h), (x + (at + q[0] - wide / 2) * k, y, z + q[1] * h), h * .12, False)
        at += LETTERS[c][0]


def cafe(g, rnd):
    """The campus cafe: a low pavilion with a glass front, warm inside, a striped awning over it and its name lit on the roof."""
    w, d = 13, 8
    g.box('timber', 0, .6, 0, w, d - 1.2, 3.5)
    g.box('trim', 0, .5, 3.5, w + .9, d - .2, .32, bottom=True)
    g.box('trim', 0, -2.92, 0, w, .2, 3.4)
    for i in range(4):
        x = -w / 2 + (i + .5) * w / 4
        g.pane('win-cafe', x, .35, w / 4 - .18, 2.85, -3.04)
    g.box('counter', 1.6, -3.06, .35, 6.0, .03, .95)
    awning(g, 0, 3.35, 3.6, w + .6, 1.35, .62, ('awning', 'cloth-b'), 20)
    for k in (1, 3):                                               # the ends and the back have windows too
        with g.at(0, .6, 0, 90 * k):
            window(g, .3, .9, 3.4, 1.9, w / 2, 'win-warm', 2)
    with g.at(0, .6, 0, 180):
        for x in (-3.6, 3.2):
            window(g, x, 1.0, 2.6, 1.6, (d - 1.2) / 2, 'win-warm', 2)
        door(g, 0, (d - 1.2) / 2, 0)
    # on the roof: the name in neon, a lit skylight, a flue
    g.box('trim', 0, -2.6, 3.82, 6.2, .14, 1.75)
    for s in (-1, 1):
        bar(g, 'metal-dark', (s * 2.6, -2.5, 5.2), (s * 2.6, -1.2, 3.85), .08)
    neon(g, 'neon-amber', 0, -2.75, 4.12, 5.2, 1.2, 'Cafe')
    g.box('frame', 1.2, 1.7, 3.82, 5.4, 2.3, .4)
    for i in range(3):
        g.quad('sky-lit', (1.2 - 2.6 + i * 1.75, .65, 4.24), (1.2 - 2.6 + i * 1.75 + 1.65, .65, 4.24), (1.2 - 2.6 + i * 1.75 + 1.65, 2.75, 4.24), (1.2 - 2.6 + i * 1.75, 2.75, 4.24))
    g.tube('metal', -4.4, 2, 3.8, .22, 1.5, 8)
    g.tube('metal-dark', -4.4, 2, 5.3, .34, .16, 8)
    for x in (-3.0, .5, 3.6):
        g.tube('lamp', x, -4.35, 2.45, .16, .16, 8)
        g.tube('trim', x, -4.35, 2.58, .28, .2, 8, .06)
    for x in (-4.6, -1.4, 1.8, 5.0):
        cafe_table(g, x, -6.2)
    for x, y in ((-3.0, -8.4), (3.4, -8.4)):                       # two umbrellas over the outer tables
        cafe_table(g, x, y)
        g.tube('metal-dark', x, y, 0, .04, 2.5, 6)
        g.tube('awning', x, y, 2.2, 1.45, .5, 8, .05, cap=False)


def cafe_table(g, x, y):
    g.tube('table', x, y, .72, .48, .05, 10)
    g.tube('metal-dark', x, y, 0, .05, .72, 6)
    for a in (20, 200):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        with g.at(x + c * .85, y + s * .85, 0, a - 90):
            g.box('table', 0, 0, .42, .42, .42, .05, bottom=True)
            g.box('table', 0, .19, .47, .42, .04, .42)
            for i in (-1, 1):
                for j in (-1, 1):
                    g.box('metal-dark', i * .17, j * .17, 0, .04, .04, .42)


# trees and street things ------------------------------------------------------------------------------------------------
def tree(g, rnd, x, y, h=6.0, leaf='leaf', spread=1.0):
    """A trunk, a handful of limbs, and a crown of leaf clumps that each hang on a limb."""
    jac = leaf == 'jacaranda'
    with g.at(x, y, 0, rnd.uniform(0, 360)):
        r, trunk, t = h * .24 * spread, h * (.34 if jac else .4), h / 6
        g.tube('trunk', 0, 0, 0, h * .03 + .06, trunk, 6, h * .02 + .04)
        limbs = [(0, 0, h * .7)]
        for i in range(6 if jac else 4):
            a = i * (2.4 if jac else 1.6) + rnd.uniform(-.3, .3)
            k = r * ((.95 if i % 2 else .55) if jac else .6)
            limbs.append((k * math.cos(a), k * math.sin(a), h * (.58 + .05 * (i % 3))))
        for p in limbs:
            bar(g, 'trunk', (0, 0, trunk * .85), p, (.12 if jac else .1) * t, False)
        n = 46 if jac else 10
        for i in range(n):         # over a wide low dome on a jacaranda, a rounder one on the rest
            a, up = i * 2.4 + rnd.uniform(-.3, .3), (i + .5) / n
            k = r * (1.55 if jac else 1.0) * math.sqrt(1 - up * up * .9) * (rnd.uniform(.5, 1.05) if jac else rnd.uniform(.85, 1.1))
            c = (k * math.cos(a), k * math.sin(a), h * (.56 + .36 * up) if jac else h * (.5 + .4 * up))
            size = r * (rnd.uniform(.27, .44) if jac else rnd.uniform(.46, .68))
            if jac and i % 2 == 0:
                bar(g, 'trunk', min(limbs, key=lambda q: math.dist(q, c)), c, .05 * t, False)
            g.blob(leaf if rnd.random() < .6 else leaf + '-b', *c, size, .75, .22, rnd)


def flax(g, rnd, x, y, h=1.0, mat='leaf-dark-b', n=9):
    """A clump of long strappy leaves, like the ones along the painted garden walls."""
    for i in range(n):
        a, k, t = 2 * math.pi * i / n + rnd.uniform(-.3, .3), h * rnd.uniform(.35, .75), h * rnd.uniform(.7, 1.1)
        c, s = math.cos(a), math.sin(a)
        b, m = .05 * h, (x + c * k * .45, y + s * k * .45, t * .8)
        g.add(mat, [(x + s * b, y - c * b, 0), (x - s * b, y + c * b, 0), (m[0] - s * b, m[1] + c * b, m[2]), (m[0] + s * b, m[1] - c * b, m[2]), (x + c * k, y + s * k, t * .72)],
              [(0, 1, 2, 3), (3, 2, 4)])


def bed(g, rnd, x0, y0, x1, y1, mats=('leaf-dark', 'leaf-dark-b', 'leaf'), big=(.35, .75), step=.75):
    """A loose planting along a line: shrubs of all sizes with strappy plants between them."""
    n = max(1, round(math.hypot(x1 - x0, y1 - y0) / step))
    for i in range(n):
        t = (i + .5) / n
        x, y = x0 + (x1 - x0) * t + rnd.uniform(-.25, .25), y0 + (y1 - y0) * t + rnd.uniform(-.3, .3)
        if rnd.random() < .28:
            flax(g, rnd, x, y, rnd.uniform(.8, 1.2))
        else:
            r = rnd.uniform(*big)
            g.blob(rnd.choice(mats), x, y, r * .65, r, .95, .2, rnd)


def hedge(g, rnd, x0, y0, x1, y1, h=.9, w=.8, mat='leaf-dark'):
    n = max(1, round(math.hypot(x1 - x0, y1 - y0) / .8))
    for i in range(n):
        t = (i + .5) / n
        g.blob(mat if rnd.random() < .7 else 'leaf', x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h * .45, w * rnd.uniform(.55, .75), h / w * .9, .15, rnd)


def fence(g, x0, y0, x1, y1, h=1.1, mat='fence', piers=True):
    """Dark boards laid level between posts, as beside the painted home; `piers` for brick ones along a front garden."""
    L = math.hypot(x1 - x0, y1 - y0)
    with g.at((x0 + x1) / 2, (y0 + y1) / 2, 0, math.degrees(math.atan2(y1 - y0, x1 - x0))):
        n = max(3, round(h / .27))
        for i in range(n):
            g.box(mat, 0, 0, .06 + i * (h - .06) / n, L, .05, (h - .06) / n - .035)
        m = max(1, round(L / 4.5 if piers else L / 2.6))
        for i in range(m + 1):
            x = -L / 2 + i * L / m
            if piers:
                g.box('brick', x, 0, 0, .4, .4, h + .15)
                g.box('stone', x, 0, h + .15, .5, .5, .08)
            else:
                g.box(mat, x, 0, 0, .11, .12, h + .06)


def street_lamp(g, x, y, turn=0.0, h=7.0):
    """The tall grey street light of the painting: a post with an arm reaching out over the road (towards -y)."""
    with g.at(x, y, 0, turn):
        g.tube('metal', 0, 0, 0, .1, h, 6, .06)
        bar(g, 'metal', (0, 0, h - .1), (0, -1.8, h + .35), .09)
        g.box('metal', 0, -2.1, h + .3, .3, .8, .1, bottom=True)
        g.box('lamp', 0, -2.15, h + .22, .24, .6, .08, bottom=True)


def garden_lamp(g, x, y, h=3.4):
    g.tube('iron', x, y, 0, .07, h, 6, .05)
    g.tube('lamp', x, y, h, .17, .36, 8, .12)
    g.tube('iron', x, y, h + .36, .26, .16, 8, .03)


def bench(g, x, y, turn=0.0):
    with g.at(x, y, 0, turn):
        for i in range(3):
            g.box('timber', 0, -.17 + i * .17, .43, 1.8, .13, .05, bottom=True)
            g.box('timber', 0, .27, .55 + i * .16, 1.8, .05, .12, bottom=True)
        for s in (-1, 1):
            g.box('iron', s * .75, .05, 0, .06, .5, .43)


CARS = ['car-a', 'car-b', 'car-c', 'car-d']


def car(g, rnd, x, y, turn=0.0, paint=None):
    """A small hatch or sedan, nose towards +x."""
    paint = paint or rnd.choice(CARS)
    L, W = 4.3, 1.8
    with g.at(x, y, 0, turn):
        side = [(-L / 2, .38), (L / 2, .38), (L / 2, .78), (L * .27, .95), (-L * .46, .98), (-L / 2, .8)]
        cab = [(L * .22, .93), (L * .06, 1.42), (-L * .27, 1.44), (-L * .43, .96)]
        tall = rnd.random() < .4                                   # a wagon: taller, its roof running to the back
        if tall:
            side = [(-L / 2, .42), (L / 2, .42), (L / 2, .86), (L * .3, 1.02), (-L * .5, 1.04)]
            cab = [(L * .24, 1.0), (L * .1, 1.6), (-L * .42, 1.62), (-L * .485, 1.02)]
        for prof, w, mat in ((side, W, paint), (cab, W - .26, 'win-dark')):
            n = len(prof)
            v = [(px, s * w / 2, pz) for s in (-1, 1) for px, pz in prof]
            ccw = [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
            g.add(mat, v, ccw + [(tuple(range(n)) if mat == paint else tuple(range(n - 1, -1, -1))),
                                 (tuple(range(2 * n - 1, n - 1, -1)) if mat == paint else tuple(range(n, 2 * n)))])
        g.box(paint, -L * (.16 if tall else .1), 0, 1.61 if tall else 1.43, L * (.52 if tall else .34), W - .3, .05)
        for wx in (-L * .3, L * .31):
            for s in (-1, 1):
                wheel(g, wx, s * (W / 2 - .06), .33)
        for s in (-1, 1):
            g.box('win-warm', L / 2 + .01, s * .62, .6, .04, .34, .14, bottom=True)
            g.box('tail', -L / 2 - .01, s * .66, .66, .04, .28, .14, bottom=True)


def wheel(g, x, y, r, w=.2, n=10):
    out = 1 if y > 0 else 0                                        # only the side you can see has a face
    ring = [(x + r * math.cos(2 * math.pi * i / n), y + s * w / 2, r + r * math.sin(2 * math.pi * i / n)) for s in (-1, 1) for i in range(n)]
    g.add('tyre', ring, [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)] + [tuple(range(2 * n - 1, n - 1, -1)) if out else tuple(range(n))])


def bus_stop(g, x, y, turn=0.0):
    with g.at(x, y, 0, turn):
        g.box('trim', 0, 0, 2.4, 3.6, 1.5, .12, bottom=True)
        g.box('glass', 0, .65, .3, 3.4, .05, 2.0)
        for s in (-1, 1):
            g.box('metal-dark', s * 1.7, .65, 0, .08, .08, 2.4)
            g.box('metal-dark', s * 1.7, -.6, 0, .08, .08, 2.4)
        g.box('timber', 0, .4, .45, 2.6, .4, .06, bottom=True)
        g.box('win-cool', 1.72, 0, .7, .06, 1.0, 1.5, bottom=True)
