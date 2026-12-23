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


def ground(g, rnd, cover='grass'):
    """The tile itself: road, kerbs, footpath, and the ground of the block."""
    g.box('road', 0, 0, -.35, TW, TD, .2)
    g.slab('kerb', rounded(BW + .5, BD + .5, CORNER + .25), 0, .15)
    g.slab('path', rounded(BW, BD, CORNER), .02, .02)
    g.slab(cover, rounded(IW, ID, CORNER - PATH), .06, .05, side='kerb')
    for k, (L, y) in enumerate(((BW, TD / 2), (BD, TW / 2), (BW, TD / 2), (BD, TW / 2))):
        with g.at(turn=90 * k):
            n = int((L - 16) // 5)
            for i in range(n):     # the middle line sits on the tile's edge, half on each tile
                g.slab('line', [(x, y) for x, y in _rect((i + .5) * 5 - n * 2.5, -y + .07, 2.4, .14)], -.14)
            for s in (-1, 1):      # crossings at both ends of each side
                for i in range(5):
                    yy = -y + .75 + i * 1.3
                    if yy < -y + STREET / 2 - .6:
                        g.slab('line', _rect(s * (L / 2 - CORNER - 1.5), yy, 2.2, .6), -.14)
            m = max(2, round(L / 26))
            for i in range(m):
                b.street_lamp(g, (i + .5) * L / m - L / 2, -y + STREET / 2 + .7)
            for i in range(m * 2):
                if rnd.random() < .5:
                    x = (i + .5) * L / m / 2 - L / 2
                    if abs(x) < L / 2 - CORNER - 5:
                        b.car(g, rnd, x, -y + STREET / 2 - 1.4, 0)


def _rect(x, y, w, d):
    return [(x - w / 2, y - d / 2), (x + w / 2, y - d / 2), (x + w / 2, y + d / 2), (x - w / 2, y + d / 2)]


def pad(g, mat, x, y, w, d, z=.08):
    g.slab(mat, _rect(x, y, w, d), z, .06)


def yard_trees(g, rnd, spots, h=(4.5, 7)):
    for x, y in spots:
        b.tree(g, rnd, x, y, rnd.uniform(*h))


def house_row(g, rnd, xs, y, turn, depth):
    """A row of houses on their own lots facing the street: fences at the front, hedges between, drives beside."""
    with g.at(0, y, 0, turn):
        edges = [xs[0] - (xs[1] - xs[0]) / 2] + [(p + q) / 2 for p, q in zip(xs, xs[1:])] + [xs[-1] + (xs[-1] - xs[-2]) / 2]
        for i, x in enumerate(xs):
            x0, x1 = edges[i] + .3, edges[i + 1] - .3
            w, d = rnd.uniform(9.5, 11), rnd.uniform(8.4, 9.6)
            back = rnd.uniform(-.6, .6)
            side = 1 if x1 - x0 > 16.5 else 0
            cx = x0 + .8 + w / 2 + .4
            with g.at(cx, back):
                b.house(g, rnd, w, d, rnd.choice([1, 2, 2]), rnd.choice(['roof-tile', 'roof-tile', 'roof-slate']),
                        rnd.choice(['render', 'render-tan', 'render-grey', 'brick']))
            front = -depth / 2
            drive = x1 - 1.9
            pad(g, 'drive', drive, front / 2 - .8, 2.9, abs(front) + 3.6)
            pad(g, 'path', cx, front / 2 - d / 4 + .3, 1.2, abs(front) - d / 2 - .4, .09)
            b.fence(g, x0, front + .25, cx - .9, front + .25)
            b.fence(g, cx + .9, front + .25, drive - 1.7, front + .25)
            b.hedge(g, rnd, x0 + .5, front + 1.2, cx - 1.4, front + 1.2)
            b.hedge(g, rnd, cx + 1.6, front + 1.3, drive - 2.2, front + 1.3, mat='leaf')
            b.fence(g, x1 + .3, front + 1.5, x1 + .3, depth / 2 - .3, 1.5, 'timber', False)
            if rnd.random() < .7:
                b.car(g, rnd, drive, front + 4.6, 90)
            b.tree(g, rnd, rnd.uniform(x0 + 1.5, x0 + 5), depth / 2 - rnd.uniform(1.8, 3), rnd.uniform(5, 7.5))
            if rnd.random() < .6:
                b.tree(g, rnd, x1 - rnd.uniform(2, 4), depth / 2 - rnd.uniform(1.5, 3), rnd.uniform(3.5, 5.5), rnd.choice(['leaf', 'leaf-gold']))


def homes(g, rnd):
    ground(g, rnd)
    xs = [-31, -13, 5, 23]
    xs = [x + 4 for x in xs]
    house_row(g, rnd, xs, -ID / 4, 0, ID / 2 - .6)
    house_row(g, rnd, [-x for x in reversed(xs)], ID / 4, 180, ID / 2 - .6)


def home(g, rnd):
    """The home block: the home on its wide lot, neighbours to the west, trees to the east."""
    ground(g, rnd)
    lot = PLAN.get('home_lot', {'x': 8, 'y': 0, 'w': 46, 'd': 46})
    x0 = lot['x'] - lot['w'] / 2
    x1 = lot['x'] + lot['w'] / 2
    left, right = (-IW / 2 + x0) / 2, (IW / 2 + x1) / 2
    wide = x0 + IW / 2
    for y, turn in ((-ID / 4, 0), (ID / 4, 180)):
        with g.at(left, y, 0, turn):
            with g.at(-1.5 if turn == 0 else 1.5):
                b.house(g, rnd, min(11, wide - 6), 9, 2, rnd.choice(['roof-tile', 'roof-slate']), rnd.choice(['render', 'render-tan']))
            pad(g, 'drive', (wide / 2 - 2.2) * (1 if turn == 0 else -1), -ID / 8 - .6, 2.8, ID / 4 + 1)
            b.fence(g, -wide / 2 + .6, -ID / 4 + .3, wide / 2 - 4.4, -ID / 4 + .3)
            b.hedge(g, rnd, -wide / 2 + 1, -ID / 4 + 1.4, wide / 2 - 5, -ID / 4 + 1.4)
            yard_trees(g, rnd, [(-wide / 2 + 2.5, ID / 4 - 3), (wide / 2 - 3, ID / 4 - 4)])
    for x in (x0, x1):
        b.fence(g, x, -ID / 2 + 2, x, ID / 2 - 2, 1.6, 'timber', False)
    # the home itself, a little west of the middle of its lot, so the pool side has room
    hx, hy, front = lot['x'] - 5, 2.5, -ID / 2
    with g.at(hx, hy):
        b.home_house(g, rnd)
    pad(g, 'drive', hx - 2.6, (front + hy - 12.5) / 2 - .6, 8.4, hy - 12.5 - front + 1.4)
    pad(g, 'path', hx + .9, hy - 14.2, 2, 2.4, .09)
    b.fence(g, x0, hy - 11.6, hx - 6.9, hy - 11.6, 1.8, 'timber', False)
    b.fence(g, hx + 7, hy - 12.3, x1, hy - 12.3, 1.8, 'timber', False)
    b.hedge(g, rnd, hx + 2.2, hy - 13.5, hx + 6.6, hy - 13.5, .8, mat='leaf')
    b.hedge(g, rnd, hx + 15.6, hy - 11, x1 - .8, hy - 11, 1.2)
    b.hedge(g, rnd, x1 - 1.2, hy - 10, x1 - 1.2, hy + 14, 1.4)
    b.tree(g, rnd, hx + 7.6, hy - 14.6, 3.6, 'leaf-gold')
    yard_trees(g, rnd, [(x0 + 3, hy + 17), (hx + 4, hy + 18), (x1 - 4, hy + 16), (x0 + 2.6, hy - 4), (hx - 10.5, hy - 17)])
    b.garden_lamp(g, hx + 10.5, front + 3, 4.6)
    if IW / 2 - x1 > 5:
        yard_trees(g, rnd, [(right + rnd.uniform(-1, 1), y) for y in (-22, -13, -4, 6, 15, 23)])


def terraces(g, rnd):
    """Two rows of terrace houses back to back, a lane between. John and Lucia's is on the west end of the south row."""
    ground(g, rnd, 'grass')
    pad(g, 'lane', 0, 0, IW - 1, 5, .09)
    w = 9.5
    for row, turn in ((-1, 0), (1, 180)):
        with g.at(0, row * (ID / 2 - 9.7), 0, turn):
            for i in range(8):
                own = row == -1 and i == 1
                with g.at((i - 3.5) * w):
                    b.terrace(g, rnd, w, 11, own)
                    b.fence(g, -w / 2, 5.6, -w / 2, 13, 1.7, 'timber', False)
                    if rnd.random() < .6:
                        b.tree(g, rnd, rnd.uniform(-2, 2), 9.5, rnd.uniform(3.5, 5))
                    g.box('timber', w / 2 - 2, 12, 0, 2.6, 2, 2.2)
                    g.box('metal-dark', w / 2 - 2, 12, 2.2, 2.9, 2.3, .12, bottom=True)


def mall_block(g, rnd):
    ground(g, rnd, 'paving')
    with g.at(0, 12.5):
        b.mall(g, rnd)
    # car park along the south
    pad(g, 'road', 3, -18.5, 66, 17.5, .09)
    for row, y in ((0, -23.7), (1, -13.3)):
        for i in range(23):
            x = -28 + i * 2.75
            g.slab('line', _rect(x, y, .1, 4.6), .1)
            if i < 22 and rnd.random() < .5:
                b.car(g, rnd, x + 1.37, y, 90 if row else 270)
    for x in (-33, -30.8):
        b.hedge(g, rnd, x, -26, x, -11)
    for x in (-24, -8, 8, 24):
        b.tree(g, rnd, x, -9.3, 4.6, 'leaf')
        b.tree(g, rnd, x + 3, -27.7, 5.2, 'leaf-gold' if x < 0 else 'leaf')
    b.bus_stop(g, 26, -29.6, 180)


def shops(g, rnd):
    ground(g, rnd, 'paving')
    for x, y, w, d, fl, t, wall in ((-26, -19.5, 23, 14, 3, 0, 'brick'), (-1, -20, 24, 13, 5, 0, 'render-grey'), (24.5, -19.5, 24, 14, 4, 0, 'brick-red'),
                                    (-27, 19.5, 22, 14, 5, 180, 'render-tan'), (-3, 20, 23, 13, 3, 180, 'brick'), (23, 19.5, 27, 14, 6, 180, 'render-grey')):
        with g.at(x, y, 0, t):
            b.flats(g, rnd, w, d, fl, wall, True)
    pad(g, 'lane', 0, 0, IW - 6, 9, .09)
    for i in range(9):
        if rnd.random() < .6:
            b.car(g, rnd, -30 + i * 7, 2.6, 0)
    yard_trees(g, rnd, [(-37, -8), (-37, 8), (37, -9), (37, 9)])


def flats_block(g, rnd):
    ground(g, rnd)
    for x, y, w, d, fl, t, wall in ((-23, -17, 26, 14, 5, 0, 'brick'), (22, -17, 28, 14, 4, 0, 'render-grey'), (-22, 17, 28, 14, 4, 180, 'render-tan'), (23, 17, 26, 14, 6, 180, 'brick-red')):
        with g.at(x, y, 0, t):
            b.flats(g, rnd, w, d, fl, wall)
        s = -1 if t == 0 else 1
        pad(g, 'path', x, s * 26, 2, 6.5, .09)
        b.hedge(g, rnd, x - w / 2, s * 26, x - 2, s * 26)
        b.hedge(g, rnd, x + 2, s * 26, x + w / 2, s * 26, mat='leaf')
    pad(g, 'path', 0, 0, IW - 4, 1.8, .09)
    pad(g, 'path', 0, 0, 1.8, ID - 1, .092)
    yard_trees(g, rnd, [(-32, 4), (-20, -4), (-9, 4.5), (9, -4.5), (20, 4), (31, -4), (-3.6, -24), (3.8, 24), (-37, -24), (37, 24)])
    for x in (-14, 14):
        b.bench(g, x, 2.0)
        b.garden_lamp(g, x + 2, 2)


def park(g, rnd):
    """The middle block: the street of the neighbourhood painting along the west, the park on the east."""
    ground(g, rnd)
    # the painted street's houses, facing west
    with g.at(-27, 0, 0, -90):
        house_row(g, rnd, [-19.5, 0, 19.5], 0, 0, 22)
    # park
    with g.at(12, 0):
        pond = [(8.5 * math.cos(a) * (1 + .12 * math.sin(3 * a)), 5.6 * math.sin(a) * (1 + .1 * math.cos(2 * a))) for a in [i * math.pi / 14 for i in range(28)]]
        g.slab('stone', [(x * 1.09, y * 1.12) for x, y in pond], .1, .05)
        g.slab('water', pond, .12)
        ring = [i * 2 * math.pi / 40 for i in range(41)]
        for a0, a1 in zip(ring, ring[1:]):
            q = [(r * 1.25 * math.cos(a), r * math.sin(a)) for r, a in ((12.2, a0), (14.2, a0), (14.2, a1), (12.2, a1))]
            g.slab('path', q, .09)
        for x, y, w, d in ((21.6, 0, 8.4, 2), (-19.2, 0, 3.6, 2), (0, 21.5, 2, 15), (0, -21.5, 2, 15)):
            pad(g, 'path', x, y, w, d, .092)
        for i in range(8):
            a = math.radians(22.5 + 45 * i)
            b.garden_lamp(g, 18.9 * math.cos(a), 15.3 * math.sin(a))
        for a in (45, 135, 225, 315):
            c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
            b.bench(g, 19.6 * c, 15.8 * s, a - 90)
        for x, y in ((-15, 21), (-9, 25), (9, 24), (16, 20), (23, 24), (25, 13), (24, -12), (17, -21), (9, -25), (-8, -23), (-15, -19), (-13, 9), (-12.5, -9), (24, -24)):
            b.tree(g, rnd, x + rnd.uniform(-1, 1), y + rnd.uniform(-1, 1), rnd.uniform(5.5, 8.5), rnd.choice(['leaf', 'leaf', 'leaf-gold']))
        for x, y in ((10.5, 3.5), (-10.2, -3), (4, 7.4), (-6.5, 6.4)):
            g.blob('leaf-dark', x, y, .4, .8, .8, .15, rnd)


def campus(g, rnd):
    """The university: an L of sandstone round a paved quad, the glass library on its corner, jacarandas, the cafe."""
    ground(g, rnd)
    pad(g, 'cobble', -.5, -5.5, 51, 40, .09)
    pad(g, 'cobble', 30.5, 2, 11, 13, .09)
    pad(g, 'path', 0, -26, 6, 5, .092)
    with g.at(-10, 20.5):
        b.sandstone_wing(g, rnd, 46, 11)
        with g.at(-6, -6.3):
            b.porch_tower(g)
    with g.at(-28, -.5, 0, 90):
        b.sandstone_wing(g, rnd, 31, 10)
    with g.at(25, 16.5):
        b.glass_wing(g, rnd, 20, 15)
    with g.at(27, -16.5, 0, -90):
        b.cafe(g, rnd)
    for x, y, h in ((-21, 4, 8.6), (3, 6, 7.8), (13, -3, 7.4), (-18, -14, 8.2), (3, -20, 7.0), (36, 3, 6.6)):
        g.tube('stone', x, y, .05, 1.5, .4, 12)
        b.tree(g, rnd, x, y, h, 'jacaranda', 1.1)
    for x, y, t in ((-10, 5, 0), (-10, -14, 180), (17, 2, 90), (1, -14, 180)):
        b.bench(g, x, y, t)
    for x, y in ((-15, -4), (-3, -4), (9, -10), (-24, -20), (20, 5), (-6, -22)):
        b.garden_lamp(g, x, y, 3.6)
    for x0, x1 in ((-37, -4), (4, 38)):
        b.hedge(g, rnd, x0, -27.6, x1, -27.6)
    yard_trees(g, rnd, [(-37, -23), (-30, -25), (37, -25), (37.5, 26), (-37, 26)])


KINDS = {'homes': homes, 'home': home, 'terraces': terraces, 'mall': mall_block, 'shops': shops, 'flats': flats_block, 'park': park,
         'campus': campus}


def tile(block):
    """The geometry of one block, always the same for the same block id."""
    g = Geo()
    KINDS[block['kind']](g, random.Random(block['id']))
    return g


def spot(block):
    """Where a tile's middle is in the neighbourhood (x east, y north)."""
    return ((block['col'] - 1) * TW, (1 - block['row']) * TD)


if __name__ == '__main__':
    for one in PLAN['blocks']:
        print(one['id'], tile(one).counts(), 'triangles')
