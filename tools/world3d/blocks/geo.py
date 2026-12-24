"""Small mesh builder for the miniature street blocks: plain lists of points and faces, sorted by material.

Metres, x east, y north, z up (Blender's axes). Nothing here needs Blender, so a layout can be checked on its own.
"""
import math
import random


class Geo:
    """Faces by material name. Every shape is added through a stack of moves, so a house can be placed as one thing."""

    def __init__(self):
        self.parts = {}
        self.stack = [(0.0, 0.0, 0.0, 0.0)]

    # placing -------------------------------------------------------------------------------------------------------
    def at(self, x=0.0, y=0.0, z=0.0, turn=0.0):
        """Move what follows (use with `with`): x, y, z in the current frame, turn in degrees anticlockwise."""
        geo = self

        class Frame:
            def __enter__(self):
                X, Y, Z, T = geo.stack[-1]
                c, s = math.cos(T), math.sin(T)
                geo.stack.append((X + x * c - y * s, Y + x * s + y * c, Z + z, T + math.radians(turn)))

            def __exit__(self, *a):
                geo.stack.pop()
        return Frame()

    def world(self, p):
        X, Y, Z, T = self.stack[-1]
        c, s = math.cos(T), math.sin(T)
        return (X + p[0] * c - p[1] * s, Y + p[0] * s + p[1] * c, Z + p[2])

    def add(self, mat, verts, faces):
        v, f = self.parts.setdefault(mat, ([], []))
        n = len(v)
        v.extend(self.world(p) for p in verts)
        f.extend(tuple(i + n for i in face) for face in faces)

    # shapes --------------------------------------------------------------------------------------------------------
    def box(self, mat, x, y, z, w, d, h, bottom=False):
        """A box centred on x, y, standing on z."""
        a, b = w / 2, d / 2
        v = [(x + i * a, y + j * b, z + k * h) for k in (0, 1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        f = [(4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        self.add(mat, v, f + [(3, 2, 1, 0)] if bottom else f)

    def slab(self, mat, points, z, h=0.0, side=None):
        """A flat shape from its outline (anticlockwise), with sides going down by h."""
        n = len(points)
        self.add(mat, [(x, y, z) for x, y in points], [tuple(range(n))])
        if h:
            v = [(x, y, z) for x, y in points] + [(x, y, z - h) for x, y in points]
            self.add(side or mat, v, [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)])

    def quad(self, mat, a, b, c, d):
        self.add(mat, [a, b, c, d], [(0, 1, 2, 3)])

    def pane(self, mat, x, z, w, h, y=0.0):
        """An upright rectangle facing -y (the front), centred on x, standing on z."""
        self.quad(mat, (x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h))

    def tube(self, mat, x, y, z, r, h, n=8, top=None, cap=True):
        r2 = r if top is None else top
        ring = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n)]
        v = [(x + r * c, y + r * s, z) for c, s in ring] + [(x + r2 * c, y + r2 * s, z + h) for c, s in ring]
        f = [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        if cap:
            f.append(tuple(range(n, 2 * n)))
        self.add(mat, v, f)

    def blob(self, mat, x, y, z, r, squash=1.0, rough=0.12, rnd=random):
        """A lumpy ball: hedges, shrubs and tree crowns."""
        t = (1 + 5 ** .5) / 2
        v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t),
             (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
        f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6),
             (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
             (8, 6, 7), (9, 8, 1)]
        v = [_unit(p) for p in v]
        mids, faces = {}, []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in mids:
                mids[key] = len(v)
                v.append(_unit(tuple((p + q) / 2 for p, q in zip(v[a], v[b]))))
            return mids[key]
        for a, b, c in f if r > .95 else ():      # small shrubs stay coarse, there are hundreds of them
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            faces += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        out = []
        faces = faces or f
        for p in v:
            k = r * (1 + rnd.uniform(-rough, rough))
            out.append((x + p[0] * k, y + p[1] * k, z + p[2] * k * squash))
        # nobody ever looks up at one, so the faces underneath are left out
        self.add(mat, out, [q for q in faces if sum(v[i][2] for i in q) > -1.35])

    # roofs ---------------------------------------------------------------------------------------------------------
    def hip(self, mat, w, d, z, h, over=0.45, under='trim'):
        """A hipped roof over a w by d building, with a thin eave."""
        a, b = w / 2 + over, d / 2 + over
        run = min(a, b)
        if a >= b:
            r = [(-a + run, 0, z + h), (a - run, 0, z + h)]
            f = [(0, 1, 5, 4), (1, 2, 5), (2, 3, 4, 5), (3, 0, 4)]
        else:
            r = [(0, -b + run, z + h), (0, b - run, z + h)]
            f = [(0, 1, 4), (1, 2, 5, 4), (2, 3, 5), (3, 0, 4, 5)]
        self.add(mat, [(-a, -b, z), (a, -b, z), (a, b, z), (-a, b, z)] + r, f)
        self.box(under, 0, 0, z - .16, 2 * a, 2 * b, .16, bottom=True)

    def gable(self, mat, w, d, z, h, over=0.35, wall='wall', under='trim'):
        """A gabled roof with its ridge along x; the end walls are filled in."""
        a, b, t = w / 2 + over, d / 2 + over, .14
        self.add(mat, [(-a, -b, z), (a, -b, z), (a, 0, z + h), (-a, 0, z + h), (a, b, z), (-a, b, z)],
                 [(0, 1, 2, 3), (3, 2, 4, 5)])
        self.add(under, [(-a, -b, z - t), (a, -b, z - t), (a, 0, z + h - t), (-a, 0, z + h - t), (a, b, z - t), (-a, b, z - t),
                         (-a, -b, z), (a, -b, z), (a, 0, z + h), (-a, 0, z + h), (a, b, z), (-a, b, z)],
                 [(0, 1, 7, 6), (4, 5, 11, 10), (1, 2, 8, 7), (2, 4, 10, 8), (5, 3, 9, 11), (3, 0, 6, 9),
                  (3, 2, 1, 0), (5, 4, 2, 3)])
        for s in (-1, 1):
            tri = [(s * w / 2, -d / 2, z), (s * w / 2, d / 2, z), (s * w / 2, 0, z + h * (d / 2) / b)]
            self.add(wall, tri, [(0, 1, 2) if s > 0 else (1, 0, 2)])

    def counts(self):
        return sum(len(f) - 2 for _, fs in self.parts.values() for f in fs)


def _unit(p):
    n = math.sqrt(sum(c * c for c in p))
    return tuple(c / n for c in p)


def rounded(w, d, r, n=6):
    """The outline of a rounded rectangle, anticlockwise."""
    out = []
    for cx, cy, a0 in ((w / 2 - r, -d / 2 + r, -90), (w / 2 - r, d / 2 - r, 0), (-w / 2 + r, d / 2 - r, 90), (-w / 2 + r, -d / 2 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            out.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return out
