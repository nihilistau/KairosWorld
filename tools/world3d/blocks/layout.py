"""What stands on each street block. The blocks, streets and place ids come from ui/src/blockmap/neighbourhood.json.

One tile is a block with half of each street around it, so tiles set side by side make whole streets. In a tile, 0,0 is
the middle, x east, y north.
"""
import json
import math
import random
from pathlib import Path

from geo import Geo, rounded
import buildings as b

PLAN = json.loads((Path(__file__).resolve().parents[3] / 'ui/src/blockmap/neighbourhood.json').read_text())
BW, BD, CORNER, PATH = (PLAN['block'][k] for k in ('w', 'd', 'corner', 'path'))
STREET = PLAN['street']['w']
TW, TD = BW + STREET, BD + STREET          # a whole tile
IW, ID = BW - 2 * PATH, BD - 2 * PATH      # the ground inside the footpaths


RIM = 2.5                                  # along the town's edge the road is one lane with a planted strip outside it


def ground(g, rnd, cover='grass', trees=(0, 1, 2, 3)):
    """The tile itself: road, kerbs, footpath, and the ground of the block. `trees` are the sides (south, east, north, west)
    with street trees between the lamps."""
    g.slab('road', _rect(0, 0, TW, TD), -.15)
    g.slab('kerb', rounded(BW + .5, BD + .5, CORNER + .25), 0, .15)
    g.slab('path', rounded(BW, BD, CORNER), .02, .02)
    g.slab(cover, rounded(IW, ID, CORNER - PATH), .06, .05, side='kerb')
    for k, (L, y) in enumerate(((BW, TD / 2), (BD, TW / 2), (BW, TD / 2), (BD, TW / 2))):
        with g.at(turn=90 * k):
            rim = k in g.outer
            if rim:
                a, c = (0 if (k + d) % 4 not in g.outer else 7.5 for d in (3, 1))      # rounded ends come from _corner
                e, m = L + STREET - a - c, (a - c) / 2
                g.slab('path', _rect(m, -y + RIM / 2, e, RIM), 0, .4, side='kerb')
                g.slab('kerb', _rect(m, -y + RIM - .12, e, .24), .02, .02)
                b.bed(g, rnd, m - e / 2 + .8, -y + 1.1, m + e / 2 - .8, -y + 1.1, ('leaf-dark', 'leaf-dark-b'), (.55, .85), 1.5)
            else:
                n = int((L - 16) // 5)
                for i in range(n):     # the middle line sits on the tile's edge, half on each tile
                    g.slab('line', [(x, y) for x, y in _rect((i + .5) * 5 - n * 2.5, -y + .07, 2.4, .14)], -.12)
                for s in (-1, 1):      # crossings at both ends of each side
                    for i in range(5):
                        yy = -y + .75 + i * 1.3
                        if yy < -y + STREET / 2 - .6:
                            g.slab('line', _rect(s * (L / 2 - CORNER - 1.5), yy, 2.2, .6), -.12)
            m = max(2, round(L / 26))
            for i in range(m):
                x = (i + .5) * L / m - L / 2
                # three of the lamps would stand right across the front of John and Lucia's, of the cafe and on the home's drive
                b.street_lamp(g, x + ({('terraces', 0): -5, ('university', 2): 8, ('home', 1): -7}.get((g.block, i), 0) if k == 0 else 0), -y + STREET / 2 + .7)
                if k in trees and i:
                    x = i * L / m - L / 2
                    g.slab('soil', _rect(x, -y + STREET / 2 + .95, 1.3, 1.3), .04)
                    b.tree(g, rnd, x, -y + STREET / 2 + .95, rnd.uniform(4.6, 6), rnd.choice(['leaf', 'leaf-dark', 'leaf-dark']))
            for i in range(m * 2):
                if rnd.random() < (.3 if rim else .5):
                    x = (i + .5) * L / m / 2 - L / 2
                    if abs(x) < L / 2 - CORNER - 5:
                        b.car(g, rnd, x, -y + STREET / 2 - 1.4, 0)
            if rim and (k + 1) % 4 in g.outer:
                _corner(g, rnd, L / 2 + STREET / 2, -y)


def _corner(g, rnd, x, y):
    """The planted strip going round a corner of the town, on the same centre as the base's own corner. x, y is the corner."""
    cx, cy, r = x - 7.5, y + 7.5, 7.5 - RIM
    arc = [(cx + r * math.sin(a), cy - r * math.cos(a)) for a in (i * math.pi / 16 for i in range(9))]
    for (x0, y0), (x1, y1) in zip(arc, arc[1:]):
        far = [(cx + (px - cx) * 2.2, cy + (py - cy) * 2.2) for px, py in ((x0, y0), (x1, y1))]
        far = [(min(px, x), max(py, y)) for px, py in far]
        g.slab('path', [(x0, y0), far[0], far[1], (x1, y1)], 0)
        g.quad('kerb', (x0, y0, -.15), (x1, y1, -.15), (x1, y1, .02), (x0, y0, .02))
        k = 1 + .24 / r
        g.slab('kerb', [(x0, y0), (cx + (x0 - cx) * k, cy + (y0 - cy) * k), (cx + (x1 - cx) * k, cy + (y1 - cy) * k), (x1, y1)], .02)
    for i in range(5):
        a = (i + .5) * math.pi / 10
        g.blob('leaf-dark', cx + 6.3 * math.sin(a), cy - 6.3 * math.cos(a), .5, rnd.uniform(.6, .85), .95, .2, rnd)


def _rect(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


def pad(g, mat, x, y, w, d, z=.08):
    g.slab(mat, _rect(x, y, w, d), z, .06)


DARK = ('leaf', 'leaf-dark', 'leaf-dark')


def yard_trees(g, rnd, spots, h=(4.5, 7), mats=('leaf',)):
    for x, y in spots:
        b.tree(g, rnd, x, y, rnd.uniform(*h), rnd.choice(mats))


SHAPES = [dict(wing='gable'), dict(wing='hip', garage=True), dict(), dict(wing='gable', garage=True), dict(garage=True), dict(wing='hip')]


def house_row(g, rnd, xs, y, turn, depth, first=0):
    """A row of houses on their own lots facing the street: no two neighbours the same shape, fences and planting at the front,
    hedges between, drives beside, a back garden with trees."""
    with g.at(0, y, 0, turn):
        edges = [xs[0] - (xs[1] - xs[0]) / 2] + [(p + q) / 2 for p, q in zip(xs, xs[1:])] + [xs[-1] + (xs[-1] - xs[-2]) / 2]
        for i, x in enumerate(xs):
            shape = dict(SHAPES[(first + i) % len(SHAPES)])
            x0, x1 = edges[i] + .3, edges[i + 1] - .3
            w, d = rnd.uniform(9.5, 10.8), rnd.uniform(8.4, 9.6)
            back = rnd.uniform(-.6, .6)
            cx, drive = x0 + 1.2 + w / 2, x1 - 1.95
            if shape.get('garage'):
                shape['garage'] = drive - cx
            with g.at(cx, back):
                gate = cx + b.house(g, rnd, w, d, 1 if (first + i) % 5 == 4 else 2, ['roof-tile', 'roof-slate', 'roof-tile', 'roof-home'][(first + i) % 4],
                                    ['render', 'brick', 'render-tan', 'render-grey', 'brick-red'][(first * 2 + i) % 5], **shape)
            front, rear = -depth / 2, depth / 2
            f = back - d / 2 - (2.1 if shape.get('wing') else 0)       # how far forward the house comes
            pad(g, 'drive', drive, (front + back - d / 2 + 1.6) / 2 - .5, 2.9, back - d / 2 + 1.6 - front + 1)
            pad(g, 'path', gate, (front + back - d / 2 - .9) / 2, 1.2, back - d / 2 - .9 - front, .12)
            b.fence(g, x0, front + .25, gate - .9, front + .25)
            b.fence(g, gate + .9, front + .25, drive - 1.7, front + .25)
            b.hedge(g, rnd, x0 + .5, front + 1.2, gate - 1.4, front + 1.2)
            b.hedge(g, rnd, gate + 1.6, front + 1.3, drive - 2.2, front + 1.3, mat='leaf')
            b.bed(g, rnd, x0 + 1.2, f - .7, gate - 1.6, f - .7)
            b.fence(g, x1 + .3, front + 1.5, x1 + .3, rear - .3, 1.5, 'fence', False)
            b.bed(g, rnd, x1 - .4, back + d / 2 + 1, x1 - .4, rear - 1, step=1.1)
            if rnd.random() < .7:
                b.car(g, rnd, drive, front + 4.2, 90)
            # trees: a small one in front, a few of different sizes at the back
            if front < f - 4:
                b.tree(g, rnd, x0 + 1.9, (front + f) / 2 + .6, rnd.uniform(3.4, 4.6), rnd.choice(['leaf', 'leaf-dark', 'leaf-gold']))
            for tx, h in ((x0 + rnd.uniform(1.5, 3.5), (5.5, 8)), (x0 + rnd.uniform(7, 9), (4, 6)), (x1 - rnd.uniform(2, 3.5), (5, 7.5))):
                if rnd.random() < .85:
                    b.tree(g, rnd, tx, rear - rnd.uniform(1.6, 3), rnd.uniform(*h), rnd.choice(['leaf', 'leaf-dark', 'leaf-dark', 'leaf-gold']))


def homes(g, rnd):
    ground(g, rnd)
    xs = [-27, -9, 9, 27]
    a = 0 if g.block == 'north-homes' else 3
    house_row(g, rnd, xs, -ID / 4, 0, ID / 2 - .6, a)
    house_row(g, rnd, xs, ID / 4, 180, ID / 2 - .6, a + 2)


def home(g, rnd):
    """The home block: the home on its wide lot, neighbours to the west, trees to the east."""
    ground(g, rnd)
    lot = PLAN.get('home_lot', {'x': 8, 'y': 0, 'w': 46, 'd': 46})
    x0 = lot['x'] - lot['w'] / 2
    x1 = lot['x'] + lot['w'] / 2
    left, right = (-IW / 2 + x0) / 2, (IW / 2 + x1) / 2
    wide = x0 + IW / 2
    for y, turn, wing, wall in ((-ID / 4, 0, 'gable', 'render-tan'), (ID / 4, 180, 'hip', 'brick')):
        with g.at(left, y, 0, turn):
            side = 1 if turn == 0 else -1
            with g.at(-1.5 * side):
                b.house(g, rnd, min(11, wide - 6), 9, 2, 'roof-tile' if turn == 0 else 'roof-slate', wall, wing=wing)
            pad(g, 'drive', (wide / 2 - 2.2) * side, -ID / 8 - .6, 2.8, ID / 4 + 1)
            b.car(g, rnd, (wide / 2 - 2.2) * side, -ID / 8 - 2, 90)
            f0, f1 = sorted((-side * (wide / 2 - .6), side * (wide / 2 - 4.4)))
            b.fence(g, f0, -ID / 4 + .3, f1, -ID / 4 + .3)
            b.hedge(g, rnd, f0 + .4, -ID / 4 + 1.4, f1 - .4, -ID / 4 + 1.4)
            b.bed(g, rnd, f0 + .8, -7.6, f0 + 5.5, -7.6)
            yard_trees(g, rnd, [(-wide / 2 + 2.5, ID / 4 - 3), (wide / 2 - 3, ID / 4 - 4), (0, ID / 4 - 2.4), (-wide / 2 + 2, -9.5)], mats=DARK)
    b.fence(g, -IW / 2 + 1, 0, x0, 0, 1.5, 'fence', False)
    for x in (x0, x1):
        b.fence(g, x, -ID / 2 + 2, x, ID / 2 - 2, 1.6, 'fence', False)
    # the home itself, a little west of the middle of its lot, so the pool side has room
    hx, hy, front = lot['x'] - 5, 2.5, -ID / 2
    wall = hy - 12.5                                                  # its front wall
    with g.at(hx, hy):
        b.home_house(g, rnd)
    pad(g, 'drive', hx - 2.6, (front + wall) / 2 - .6, 8.4, wall - front + 1.4)
    pad(g, 'path', hx + .9, hy - 14.2, 2, 2.4, .12)
    b.fence(g, x0, hy - 11.6, hx - 6.9, hy - 11.6, 1.8, 'fence', False)
    b.fence(g, hx + 7, hy - 12.3, x1, hy - 12.3, 1.8, 'fence', False)
    # planting as painted: strappy plants and low shrubs under the front windows, a small lit tree at the corner
    for (a, c, y), big in (((hx + 2.1, hx + 6.9, wall - .8), (.35, .6)), ((hx + 2.6, hx + 7.4, wall - 1.6), (.25, .42)), ((hx + 7.6, x1 - 1, hy - 13.3), (.45, .9)),
                           ((x0 + .8, hx - 7.6, hy - 12.6), (.45, .85)), ((hx - 7.4, hx - 7.4, 0), (.4, .7))):
        if a == c:
            b.bed(g, rnd, a, front + 1.5, c, wall - .5, big=big)
        else:
            b.bed(g, rnd, a, y, c, y, big=big, step=.6)
    b.tree(g, rnd, hx + 7.9, wall - 2.0, 3.7, 'leaf-gold')
    b.garden_lamp(g, hx + 6.7, wall - 2.3, .7)
    b.bed(g, rnd, hx + 2.4, front + 1, x1 - 1, front + 1, big=(.45, .75))
    b.bed(g, rnd, x0 + .8, front + 1, hx - 7.8, front + 1, big=(.45, .75))
    b.hedge(g, rnd, hx + 15.6, hy - 11, x1 - .8, hy - 11, 1.2)
    b.hedge(g, rnd, x1 - 1.2, hy - 10, x1 - 1.2, hy + 24, 1.4)
    b.hedge(g, rnd, x0 + 1, hy - 10, x0 + 1, hy + 24, 1.2)
    # the back garden: a path of stepping stones to a round table, a shed, a washing line, beds and trees
    for i in range(9):
        g.slab('path', _rect(hx + 9.5 + i * .95, hy + 13 + .9 * math.sin(i * .7), .7, .7), .1, .04)
    with g.at(hx + 19.5, hy + 13.2):
        g.tube('paving', 0, 0, .02, 2.5, .1, 16)
        b.cafe_table(g, 0, 0)
        b.bench(g, 0, 1.6)
        b.garden_lamp(g, -2.2, 1.4, 2.4)
    with g.at(x1 - 4.4, hy + 21.4):
        g.box('fence', 0, 0, 0, 3.6, 2.6, 2.3)
        g.hip('roof-home', 3.6, 2.6, 2.3, .8, .25)
        b.door(g, .4, 1.3, 0, .9, 1.9)
    with g.at(hx + 4, hy + 17.6):
        for s in (-1, 1):
            g.box('metal', s * 2.6, 0, 0, .09, .09, 2.1)
        g.box('metal', 0, 0, 2.0, 5.2, .03, .03, bottom=True)
        for i, m in enumerate(('cloth-b', 'cloth-a', 'cloth-b', 'cloth-c')):
            g.pane(m, -1.7 + i * 1.1, .95 + .15 * (i % 2), .8, 1.05 - .15 * (i % 2), -.02)
    b.bed(g, rnd, hx + 15.5, hy - 5, hx + 15.5, hy + 8, big=(.4, .9))
    b.bed(g, rnd, x0 + 3, hy + 24, x1 - 8, hy + 24, big=(.5, 1.0))
    yard_trees(g, rnd, [(x0 + 3, hy + 17), (x0 + 4, hy + 23), (hx + 11.5, hy + 21.5), (x1 - 4, hy + 4), (x1 - 3.4, hy - 6.5), (x0 + 2.8, hy + 6), (x0 + 2.6, hy - 4), (x0 + 4, hy - 18),
                        (hx + 22, hy - 19)], (5, 8), DARK)
    b.garden_lamp(g, hx + 10.5, front + 3, 4.6)
    if IW / 2 - x1 > 5:
        yard_trees(g, rnd, [(right + rnd.uniform(-1, 1), y) for y in (-23, -16, -9, -2, 5, 12, 19, 25)], (4.5, 8), DARK)
        b.bed(g, rnd, right - 1.5, -26, right - 1.5, 26, step=1.6)


def terraces(g, rnd):
    """Two rows of terrace houses back to back, a lane between. John and Lucia's is on the west end of the south row."""
    ground(g, rnd, 'grass', (1, 2, 3))
    pad(g, 'lane', 0, 0, IW - 1, 5, .09)
    w = 9.5
    for row, turn in ((-1, 0), (1, 180)):
        with g.at(0, row * (ID / 2 - 9.7), 0, turn):
            for i in range(8):
                own = row == -1 and i == 1
                wall = {0: 'brick', 2: 'brick-dark'}.get(i) if row == -1 else None      # so the cream one stands out
                with g.at((i - 3.5) * w):
                    b.terrace(g, rnd, w, 11, own, wall, i == 0)
                    b.fence(g, -w / 2, 5.6, -w / 2, 16, 1.7, 'fence', False)
                    b.fence(g, -w / 2 + .1, 16, w / 2 - 3.4, 16, 1.7, 'fence', False)
                    b.bed(g, rnd, -w / 2 + .9, 9.4, -w / 2 + .9, 15.2, step=.9)
                    if rnd.random() < .8:
                        b.tree(g, rnd, rnd.uniform(-2.4, .6), rnd.uniform(11.5, 14), rnd.uniform(3.8, 6), rnd.choice(DARK))
                    g.box('fence', w / 2 - 2, 14.4, 0, 2.6, 2, 2.2)
                    g.box('metal-dark', w / 2 - 2, 14.4, 2.2, 2.9, 2.3, .12, bottom=True)
                    if i % 3 == 1:
                        b.garden_lamp(g, w / 2 - .2, 16.4, 3.2)
    for x in (-22, 3, 27):
        b.car(g, rnd, x, 1.4, 180)


def mall_block(g, rnd):
    ground(g, rnd, 'paving', (1, 3))
    with g.at(0, 12.5):
        b.mall(g, rnd)
    # car park along the south
    pad(g, 'carpark', 3, -18.5, 66, 17.5, .09)
    for row, y in ((0, -23.7), (1, -13.3)):
        for i in range(23):
            x = -28 + i * 2.75
            g.slab('line', _rect(x, y, .1, 4.6), .115)
            if i < 22 and rnd.random() < .5:
                b.car(g, rnd, x + 1.37, y, 90 if row else 270)
    for x in (-33, -30.8):
        b.hedge(g, rnd, x, -26, x, -11)
    b.bed(g, rnd, -28, -27.9, 23, -27.9, step=1.1)
    for x in (-24, -8, 8, 24):
        b.tree(g, rnd, x, -9.3, 4.6, 'leaf')
        b.tree(g, rnd, x + 3, -27.7, 5.2, 'leaf-gold' if x < -10 else 'leaf-dark')
        b.garden_lamp(g, x - 5, -9.2, 3.8)
    b.bus_stop(g, 26, -29.6, 180)


def shops(g, rnd):
    """Flats over shops: one row on the street, the other on a lit lane in the middle, so both show their windows to the south."""
    ground(g, rnd, 'paving', (1, 2, 3))
    for x, y, w, d, fl, wall in ((-26, -19.5, 23, 14, 3, 'brick'), (-1, -20, 24, 13, 5, 'render-grey'), (24.5, -19.5, 24, 14, 4, 'brick-red'),
                                 (-27, 20, 22, 14, 5, 'render-tan'), (-3, 20.5, 23, 13, 4, 'brick-dark'), (23, 20, 27, 14, 6, 'render-grey')):
        with g.at(x, y):
            b.flats(g, rnd, w, d, fl, wall, True)
    pad(g, 'lane', 0, -4.5, IW - 6, 7, .09)
    for i in range(9):
        if rnd.random() < .5:
            b.car(g, rnd, -30 + i * 7, -6.7, 0)
    for x in (-33, -15.5, 2, 19.5, 34):                             # small lights strung over the lane, between planters
        for i in range(9):
            y = -12 + i * 3.1
            z = 5.2 - 1.5 * math.sin(math.pi * i / 8)
            g.box('bulb', x, y, z, .16, .16, .2, bottom=True)
            if i < 8:
                b.bar(g, 'iron', (x, y, z + .2), (x, y + 3.1, 5.4 - 1.5 * math.sin(math.pi * (i + 1) / 8)), .04)
        g.box('timber', x + 3.5, 3.2, .06, 3.2, 1.0, .55)
        b.bed(g, rnd, x + 2.2, 3.2, x + 4.8, 3.2, big=(.4, .6), step=.6)
        b.garden_lamp(g, x + 6.5, 2.6, 3.6)
        b.cafe_table(g, x + 8.6, 8.6)
    yard_trees(g, rnd, [(-37, -4), (-37, 6), (37, -4), (37, 6), (-20, 2.2), (6, 2.2)], mats=DARK)


def flats_block(g, rnd):
    ground(g, rnd)
    for x, y, w, d, fl, t, wall in ((-23, -17, 26, 14, 5, 0, 'brick'), (22, -17, 28, 14, 4, 0, 'render-grey'), (-22, 17, 28, 14, 4, 180, 'render-tan'), (23, 17, 26, 14, 6, 180, 'brick-red')):
        with g.at(x, y, 0, t):
            b.flats(g, rnd, w, d, fl, wall)
        s = -1 if t == 0 else 1
        pad(g, 'path', x, s * 26, 2, 6.5, .12)
        b.bed(g, rnd, x - w / 2 + .5, s * 24 - s * 14.9, x + w / 2 - .5, s * 24 - s * 14.9, step=1.1)
        b.hedge(g, rnd, x - w / 2, s * 26, x - 2, s * 26)
        b.hedge(g, rnd, x + 2, s * 26, x + w / 2, s * 26, mat='leaf')
    pad(g, 'path', 0, 0, IW - 4, 1.8, .09)
    pad(g, 'path', 0, 0, 1.8, ID - 1, .12)
    yard_trees(g, rnd, [(-32, 4), (-20, -4), (-9, 4.5), (9, -4.5), (20, 4), (31, -4), (-3.6, -24), (3.8, 24), (-37, -24), (37, 24),
                        (-26, 5.5), (-3.5, 9), (4, -10), (15, 5.5), (26, -5.5), (-14, -6), (4.4, -25), (-4, 14), (37.5, -9), (-37.5, 8)], (4.5, 8), DARK)
    for x in (-14, 14):
        b.bench(g, x, 2.0)
        b.garden_lamp(g, x + 2, 2)


def park(g, rnd):
    """The middle block: the street of the neighbourhood painting along the west, the park on the east."""
    ground(g, rnd)
    # the painted street's houses, facing west
    with g.at(-27, 0, 0, -90):
        house_row(g, rnd, [-19.5, 0, 19.5], 0, 0, 22, 1)
    # park
    with g.at(12, 0):
        pond = [(8.5 * math.cos(a) * (1 + .12 * math.sin(3 * a)), 5.6 * math.sin(a) * (1 + .1 * math.cos(2 * a))) for a in [i * math.pi / 14 for i in range(28)]]
        g.slab('stone', [(x * 1.09, y * 1.12) for x, y in pond], .1, .05)
        g.slab('pond', pond, .12)
        ring = [i * 2 * math.pi / 40 for i in range(41)]
        for a0, a1 in zip(ring, ring[1:]):
            q = [(r * 1.25 * math.cos(a), r * math.sin(a)) for r, a in ((12.2, a0), (14.2, a0), (14.2, a1), (12.2, a1))]
            g.slab('path', q, .12)
        for x, y, w, d in ((21.6, 0, 8.4, 2), (-19.2, 0, 3.6, 2), (0, 21.5, 2, 15), (0, -21.5, 2, 15)):
            pad(g, 'path', x, y, w, d, .15)
        for i in range(8):
            a = math.radians(22.5 + 45 * i)
            b.garden_lamp(g, 18.9 * math.cos(a), 15.3 * math.sin(a))
        for a in (45, 135, 225, 315):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            b.bench(g, 19.6 * c, 15.8 * s, a - 90)
        for x, y in ((-15, 21), (-9, 25), (9, 24), (16, 20), (23, 24), (25, 13), (24, -12), (17, -21), (9, -25), (-8, -23), (-15, -19), (-13, 9), (-12.5, -9), (24, -24),
                     (-3.5, 25.5), (4, 20), (20, 25), (26.5, 19), (26.5, 6), (26.5, -6), (22, -17), (13, -25.5), (-4, -19), (4, -25), (-11, -25)):
            b.tree(g, rnd, x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1), rnd.uniform(5.5, 8.5), rnd.choice(['leaf', 'leaf-dark', 'leaf-dark', 'leaf-gold']))
        for x, y in ((10.5, 3.5), (-10.2, -3), (4, 7.4), (-6.5, 6.4)):
            g.blob('leaf-dark', x, y, .4, .8, .8, .15, rnd)
        for i in range(12):                                          # reeds and beds round the water
            a = i * math.pi / 6 + .2
            b.flax(g, rnd, 9.9 * math.cos(a), 6.9 * math.sin(a), rnd.uniform(.9, 1.4), 'leaf')
        for x, y in ((-6, 17.5), (7, 17.8), (6.5, -17.6), (-7, -17.2)):
            b.bed(g, rnd, x - 3, y, x + 3, y, step=.7)
        b.bed(g, rnd, 26.8, -26, 26.8, -2.5, step=1.2)
        b.bed(g, rnd, 26.8, 2.5, 26.8, 26, step=1.2)


def campus(g, rnd):
    """The university: an L of sandstone round a paved quad, the glass library on its corner, jacarandas, the cafe."""
    ground(g, rnd)
    pad(g, 'cobble', -.5, -5.5, 51, 40, .09)
    pad(g, 'cobble', 30.5, 2, 11, 13, .09)
    pad(g, 'cobble', 30.25, -17.5, 10.5, 16, .09)
    pad(g, 'path', 0, -27, 6, 3, .12)                               # ends where the cobbles begin
    with g.at(-10, 20.5):
        b.sandstone_wing(g, rnd, 46, 11)
        with g.at(-6, -6.3):
            b.porch_tower(g)
    with g.at(-28, -.5, 0, 90):
        b.sandstone_wing(g, rnd, 31, 10)
    with g.at(25, 16.5):
        b.glass_wing(g, rnd, 20, 15)
    with g.at(27, -14.5):
        b.cafe(g, rnd)
    for x, y, h in ((-21, 4, 8.6), (3, 6, 7.8), (13, -3, 7.4), (-18, -14, 8.2), (3, -19, 7.0), (36.3, 2, 6.6)):
        g.tube('stone', x, y, .05, 1.5, .4, 12)
        b.tree(g, rnd, x, y, h, 'jacaranda', 1.1)
    for x, y, t in ((-10, 5, 0), (-10, -14, 180), (17, 2, 90), (1, -14, 180)):
        b.bench(g, x, y, t)
    for x, y in ((-15, -4), (-3, -4), (9, -10), (-24, -20), (20, 5), (-6, -22)):
        b.garden_lamp(g, x, y, 3.6)
    for x0, x1 in ((-37, -4), (4, 38)):
        b.hedge(g, rnd, x0, -27.6, x1, -27.6)
    b.bed(g, rnd, -36.5, -18, -36.5, 24, step=1.0)
    b.bed(g, rnd, -31, 27.6, 34, 27.6, step=1.3)
    b.bed(g, rnd, 37.3, -24, 37.3, 22, step=1.2)
    yard_trees(g, rnd, [(-37, -23), (-30, -24.5), (37, -25.2), (37.5, 26), (-37, 26), (-36.8, -8), (-36.8, 6), (-36.6, 17), (-24, -24.8), (-17, 27.8), (6, 27.8)], (4.5, 6.5), DARK)


KINDS = {'homes': homes, 'home': home, 'terraces': terraces, 'mall': mall_block, 'shops': shops, 'flats': flats_block, 'park': park,
         'campus': campus}


def tile(block):
    """The geometry of one block, always the same for the same block id."""
    g = Geo()
    last = max(q['col'] for q in PLAN['blocks']), max(q['row'] for q in PLAN['blocks'])
    g.block = block['id']
    g.outer = {k for k, on in enumerate((block['row'] == last[1], block['col'] == last[0], block['row'] == 0, block['col'] == 0)) if on}
    KINDS[block['kind']](g, random.Random(block['id']))
    return g


def spot(block):
    """Where a tile's middle is in the neighbourhood (x east, y north)."""
    return ((block['col'] - 1) * TW, (1 - block['row']) * TD)


if __name__ == '__main__':
    for one in PLAN['blocks']:
        print(one['id'], tile(one).counts(), 'triangles')
