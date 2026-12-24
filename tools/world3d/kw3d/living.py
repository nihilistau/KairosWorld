"""Props of the living spaces: sofa, throw, bookshelves, tables, doors, kitchen and laundry things.

Built at the origin unless a note says otherwise; place them with core.move(). Upholstery and small
things keep their light in vertex colours, big flat things in the lightmap."""

from __future__ import annotations

import math

import bpy    # first: bmesh and mathutils only exist once bpy is loaded
import bmesh
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from mathutils import Matrix, Vector

from kw3d import tex
from kw3d.bedding import _leaf
from kw3d.core import box, box_uv, lathe, mat, mesh_obj, move, point, smooth_angle, spot, tag, to_mesh, tube
from kw3d.fixtures import map_uv
from kw3d.props import black_metal, desk_lamp, glow, rain_glass


LAMP = (1.0, 0.88, 0.76)      # what the paintings' lamps do to a grey wall: paler than the bulbs look


# -- the painter's eye --------------------------------------------------------------------------------


class Eye:
    """Turns pixels of the 1280x720 painting into points of the room, for a hero = (at, look, fov, shift)."""

    def __init__(self, hero):
        at, look, fov, shift = hero
        self.at = np.array(at, float)
        f = np.array(look, float) - self.at; self.f = f / np.linalg.norm(f)
        r = np.cross(self.f, [0, 0, 1.0]); self.r = r / np.linalg.norm(r)
        self.u = np.cross(self.r, self.f)
        self.k = 0.5 / math.tan(math.radians(fov) / 2); self.s = shift

    def ray(self, px, py):
        x = (px / 1280 - 0.5 + self.s[0]) * 16 / 9 / self.k
        y = (0.5 - py / 720 + self.s[1] * 16 / 9) / self.k
        return self.f + self.r * x + self.u * y

    def on(self, px, py, axis, value):
        """Where the ray through a pixel meets the plane x, y or z = value."""
        i = "xyz".index(axis); d = self.ray(px, py)
        return self.at + d * (value - self.at[i]) / d[i]

    def onto(self, px, py, at, turn):
        """Where rays through pixels (arrays) meet the upright plane through at=(x, y) whose face looks `turn`
        degrees round from -Y (toward -X when negative)."""
        x = (np.asarray(px, float) / 1280 - 0.5 + self.s[0]) * 16 / 9 / self.k
        y = (0.5 - np.asarray(py, float) / 720 + self.s[1] * 16 / 9) / self.k
        d = self.f + self.r * x[..., None] + self.u * y[..., None]
        a = math.radians(turn); n = np.array([math.sin(a), -math.cos(a), 0])
        return self.at + d * ((np.array([*at[:2], 0]) - self.at) @ n / (d @ n))[..., None]


# -- textures -------------------------------------------------------------------------------------------


@tex.cached
def spines(seed=1, size=1024, n=64, rows=2, pale=0.45, warm=0.35):
    """Two rows of book spines: cloth and paper colours, bands, little lines of lettering."""
    r = tex.rng(seed)
    im = Image.new("RGB", (size, size)); d = ImageDraw.Draw(im)
    w, h = size / n, size / rows
    for j in range(rows):
        for i in range(n):
            k = r.random()
            if k < pale:
                c = np.array([0.52, 0.49, 0.46]) * (0.62 + 0.55 * r.random())
            elif k < pale + 0.12:
                c = np.array([0.33, 0.25, 0.215]) * (0.6 + 0.5 * r.random())
            elif k < pale + warm:
                c = np.array([0.24, 0.23, 0.25]) * (0.6 + 0.7 * r.random())
            else:
                c = np.array([0.20, 0.23, 0.27]) * (0.5 + 0.7 * r.random())
            x0, y0 = i * w, j * h
            c = c.mean() * np.array([1.05, .99, .97]) * .62 + c * .38        # old cloth and paper, hardly a colour among them
            t = lambda f: tuple(int(255 * min(1, max(0, v))) for v in c * f)
            d.rectangle([x0, y0, x0 + w, y0 + h], fill=t(1))
            lum = c.mean(); ink = 0.45 if lum > 0.3 else 2.1
            for y in sorted(r.random(r.integers(0, 4)) * 0.9 + 0.05):
                d.rectangle([x0, y0 + y * h, x0 + w, y0 + y * h + 2 + r.integers(0, 8)], fill=t(0.7 if r.random() < 0.5 else 1.35))
            a, b = 0.18 + 0.2 * r.random(), 0.6 + 0.25 * r.random()
            y = a
            while y < b:                                   # lettering, sideways: a broken line
                q = 0.012 + 0.03 * r.random()
                d.rectangle([x0 + w * .36, y0 + y * h, x0 + w * .62, y0 + (y + q) * h], fill=t(ink))
                y += q + 0.010
            d.line([x0, y0, x0, y0 + h], fill=t(0.6)); d.line([x0 + w - 1, y0, x0 + w - 1, y0 + h], fill=t(0.55))
    return im.filter(ImageFilter.GaussianBlur(0.7))


@tex.cached
def worn_rug(color, dark=0.62, seed=9, w=1024, h=1024, cells=(7, 5), dash=(34, 20), drift=2.4, row=7, crisp=1.0, bite=1.5):
    """A big hand-loomed rug: broken sideways dashes (`dash`: the length of two sorts, in pixels) over
    drifting darker patches (`drift`: how strong). `row`: how tall a dash is; `crisp`: how sharply it is cut;
    `bite`: how far the dashes stand out."""
    big = tex.fbm(h, w, cells[0], cells[1], 4, seed)
    marks = tex.noise(h, w, h // row, w // dash[0], seed + 1) * 0.6 + tex.noise(h, w, h * 7 // (row * 5), w // dash[1], seed + 2) * 0.4
    marks = .5 + .5 * np.tanh((marks - .5) * 2 * crisp) if crisp != 1 else marks
    fine = tex.noise(h, w, h // 3, w // 4, seed + 4)
    t = np.clip((big - 0.5) * drift + 0.5 + (marks - 0.5) * bite, 0, 1)
    t = t * t * (3 - 2 * t)
    c = np.asarray(color)
    return np.clip((c * dark)[None, None] * (1 - t[..., None]) + c[None, None] * t[..., None] + (fine[..., None] - 0.5) * 0.07, 0, 1)


@tex.cached
def rug_strokes(color, dark=0.62, seed=9, size=2048, ticks=90000, length=(6, 15), thick=(3, 6), drift=1.5, lean=26):
    """A low looped rug as a painter sets it down: worn paler and darker patches, and over them thousands of short crisp dark
    ticks, thickest where it is dark, a few pale ones between. Repeats without a seam."""
    r = np.random.default_rng(seed); k = 2; n = size * k // 2
    big = tex.fbm(size, size, 5, 4, 4, seed); t = np.clip((big - .5) * drift + .5, 0, 1); t = t * t * (3 - 2 * t)
    c = np.asarray(color)
    out = (c * dark)[None, None] * (1 - t[..., None]) + c[None, None] * t[..., None]
    for tone, share, want in ((-1, .82, lambda q: 1.10 - .85 * q), (1, .18, lambda q: .25 + q)):
        im = Image.new("L", (n, n), 0); d = ImageDraw.Draw(im)
        for _ in range(int(ticks * share)):
            x, y = r.random(2) * n
            if r.random() > want(t[int(y / n * size) % size, int(x / n * size) % size]):
                continue
            a = math.radians(r.normal(0, lean)); ln, w = r.uniform(*length) * n / size, r.uniform(*thick) * n / size
            dx, dy = math.cos(a) * ln / 2, math.sin(a) * ln / 2
            v = int(255 * r.uniform(.35, 1))
            for ox in (-n, 0, n):
                for oy in (-n, 0, n):
                    if -40 < x + ox < n + 40 and -40 < y + oy < n + 40:
                        d.line([(x + ox - dx, y + oy - dy), (x + ox + dx, y + oy + dy)], fill=v, width=max(1, round(w)))
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)).resize((size, size), Image.LANCZOS), np.float32)[..., None] / 255
        out = out * (1 + tone * m * (.50 if tone < 0 else .22))
    fine = tex.noise(size, size, size // 3, size // 4, seed + 4)
    return np.clip(out + (fine[..., None] - .5) * .05, 0, 1)


@tex.cached
def woven_runner(color, seed=3, size=1024, lines=58, strength=.62):
    """A flat-woven runner: a dark ground with broken pale threads running along V, some stronger."""
    x = np.arange(size)[None, :] / size
    r = tex.rng(seed)
    k = (x * lines).astype(int) % lines
    strong = (0.25 + 0.85 * r.random(lines) ** 1.2)[k]
    thread = np.clip(1.6 * np.cos((x * lines % 1 - 0.5) * 2 * np.pi) - 0.5, 0, 1)
    broken = 0.35 + 1.1 * tex.noise(size, size, 200, lines * 2, seed + 1)
    spk = tex.noise(size, size, 260, lines * 4, seed + 2)
    knots = tex.noise(size, size, 150, lines * 3, seed + 5)
    t = 0.42 + (.62 - strength) * .45 + 0.22 * spk + strength * thread * strong * broken + (knots - .5) * .30
    return np.clip(np.asarray(color)[None, None] * t[..., None], 0, 1)


def _grain(h, w, seed, fine=300, contrast=0.5):
    """Straight, fine timber grain running down the picture: 0..1."""
    n = max(h, w)
    line = tex.noise(n, n, 3, fine, seed) * .5 + tex.noise(n, n, 6, fine // 3, seed + 1) * .3 + tex.noise(n, n, 2, fine // 12, seed + 2) * .2
    pores = np.clip(tex.noise(n, n, 40, fine, seed + 3) - .62, 0, 1) * 1.6
    return np.clip(.5 + (line - .5) * 2 * contrast - pores * contrast, 0, 1)[:h, :w]


@tex.cached
def veneer(color, seed=3, size=1024, contrast=0.55):
    """A dark door's timber: straight fine grain up and down, no figure."""
    t = _grain(size, size, seed, 260, contrast)
    return tex.ramp(t, [(0, np.asarray(color) * .45), (.5, np.asarray(color)), (1, np.asarray(color) * 1.6)])


@tex.cached
def long_boards(color, n=8, seed=4, size=1024, contrast=0.35, vary=0.12, seam=0.35, pale=.22):
    """Floorboards running up the picture, `n` across: quiet grain, thin dark seams with a `pale` lip."""
    r = tex.rng(seed)
    t = _grain(size, size, seed + 9, 200, contrast)
    w = size / n
    x = np.arange(size); k = (x / w).astype(int) % n; at = x - k * w
    tone = np.ones((size, size))
    joint = np.zeros((size, size))
    for i in range(n):
        cols = k == i
        cuts = sorted(int(q * size) for q in (r.random() * .5, .5 + r.random() * .5))
        a, b, c = 1 + vary * (r.random(3) * 2 - 1)
        col = np.full(size, a); col[cuts[0]:cuts[1]] = b; col[cuts[1]:] = a
        tone[:, cols] = col[:, None]
        for q in cuts:
            joint[q:q + 2, cols] = 1
    joint[:, at < 2] = 1
    lip = np.zeros((size, size)); lip[:, (at >= 2) & (at < 4)] = 1
    c = np.asarray(color)
    out = tex.ramp(t, [(0, c * .62), (.5, c), (1, c * 1.32)])
    out = np.asarray(out, float) * tone[..., None] * (1 - joint[..., None] * (1 - seam)) * (1 + pale * lip[..., None])
    return np.clip(out, 0, 1)


@tex.cached
def misty_view(seed=3, w=640, h=880, lo=(0.10, 0.10, 0.115), hi=(0.42, 0.385, 0.38)):
    """An ink-wash landscape: smoky cloud, a dark wood that falls away toward the right, a pale track through it."""
    n = max(w, h)
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    cloud = tex.fbm(n, n, 4, 3, 6, seed)[:h, :w] - .5; curl = tex.fbm(n, n, 11, 9, 5, seed + 3)[:h, :w] - .5
    leaf = tex.fbm(n, n, 22, 22, 5, seed + 9)[:h, :w] - .5
    sky = .46 + .20 * np.sin(np.clip(y / .5, 0, 1) * 2.4) * np.exp(-((x - .62) / .42) ** 2) + cloud * .55 + curl * .22
    tops = np.interp(x, (0, .12, .25, .40, .55, .66, .78, .90, 1), (.30, .33, .40, .47, .56, .63, .58, .50, .46))
    wood = np.clip((y - tops + leaf * .20 + curl * .16) * 9, 0, 1)
    dark = .05 + np.clip(leaf + .1, 0, 1) * .30 * np.clip(1.5 - y, 0, 1) + np.clip(cloud, 0, 1) * .22
    t = sky * (1 - wood) + dark * wood
    middle = .70 + .035 * np.sin(y * 11) + .02 * np.sin(y * 31)
    track = np.exp(-((x - middle) / np.interp(y, (.5, .72, 1), (.03, .035, .085))) ** 2) * np.clip((y - .56) * 6, 0, 1)
    return tex.ramp(np.clip(t + track * .24 * (.7 + curl), 0, 1), [(0, lo), (1, hi)])


@tex.cached
def ravine(seed=3, w=640, h=880, lo=(0.10, 0.10, 0.115), hi=(0.50, 0.47, 0.465), wide=1.0, sway=0.0):
    """An old etching: a pale gap between dark trees and rock, stones at the foot. `wide` opens the gap to a
    valley under the sky, `sway` makes it wind like a stream."""
    n = max(w, h); r = tex.rng(seed)
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    cut = lambda a: a[:h, :w]
    big, mid = cut(tex.fbm(n, n, 3, 3, 6, seed)), cut(tex.fbm(n, n, 9, 9, 5, seed + 3))
    lean = r.uniform(-.25, .25); c = r.uniform(.42, .58)
    gap = np.exp(-((x - c - lean * (y - .4) - sway * np.sin(y * 7) + (big - .5) * 1.1) / (.16 + wide * .30 * (1 - y))) ** 2)
    st = cut(tex.strokes(n, n, 5200, 34, 5, seed + 5, 1.1, .9)); fine = cut(tex.strokes(n, n, 9000, 13, 2.6, seed + 6, .7, 1.2))
    t = .16 + .20 * (mid - .3) + gap * (.78 - .45 * y) * (.55 + .8 * mid)
    trees = np.clip((cut(tex.fbm(n, n, 6, 5, 6, seed + 8)) + np.abs(x - c) * .55 - .54) * 9, 0, 1)
    t = t * (1 - .72 * trees) + trees * .06
    t = np.clip(t + (st - .5) * .42 * (.3 + gap), .02, 1) * (.40 + 1.2 * fine)
    im = Image.fromarray((np.clip(t, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(170):                                  # stones and litter at the foot
        q = r.random() ** .6; px, py = r.random() * w, h * (.70 + .29 * q); k = w * (.006 + .016 * r.random()) * (.6 + q)
        v = int(255 * r.uniform(.12, .55)); d.ellipse((px - k, py - k * .6, px + k, py + k * .6), fill=v); d.arc((px - k, py - k * .6, px + k, py + k * .6), 0, 180, fill=int(v * .35), width=2)
    for _ in range(9):                                    # bare branches across the gap
        px, py = w * (c + r.normal() * .16), h * r.uniform(.45, .75); a = -math.pi / 2 + r.normal() * .5
        for _ in range(9):
            ln = h * .022; qx, qy = px + math.cos(a) * ln, py + math.sin(a) * ln
            d.line((px, py, qx, qy), fill=30, width=2); px, py = qx, qy; a += r.normal() * .35
    t = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), float) / 255
    return tex.ramp(np.clip(t * 1.25, 0, 1), [(0, lo), (1, hi)])


@tex.cached
def glade(seed=3, w=640, h=880, path=.0, open_at=.52, lo=(0.085, 0.085, 0.10), hi=(0.47, 0.44, 0.435)):
    """An ink landscape one can read: pale sky low between hills, three depths of wood closing in from both sides, reeds and
    lit stones at the foot. `open_at` is where the gap stands, `path` how strongly a pale track winds up to it."""
    r = np.random.default_rng(seed); n = max(w, h)
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    cloud = tex.fbm(n, n, 3, 5, 5, seed)[:h, :w]
    sky = .34 + .50 * np.exp(-((x - open_at) / .30) ** 2 - ((y - .36) / .26) ** 2) + (cloud - .5) * .42
    im = Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)

    def crown(cx, cy, rx, ry, tone, count, size):            # a tree's ragged head, clump by clump
        for _ in range(count):
            a, q = r.uniform(0, 6.283), r.random() ** .5
            k = (1 + .25 * math.sin(3 * a + cx * 9)) * q
            px, py, z = (cx + math.cos(a) * rx * k) * w, (cy + math.sin(a) * ry * k) * h, size * w * r.uniform(.5, 1.4) * (1.3 - q * .7)
            v = int(255 * np.clip(tone * r.uniform(.72, 1.35) * (1.18 - .35 * (py / h - cy + ry) / ry), 0, 1))
            d.ellipse((px - z, py - z * .62, px + z, py + z * .62), fill=v)

    def soften(k):
        nonlocal im, d
        im = im.filter(ImageFilter.GaussianBlur(k * w / 640)); d = ImageDraw.Draw(im)

    def hill(points, tone):
        d.polygon([(0, h), *((a * w, b * h) for a, b in points), (w, h)], fill=int(tone * 255))
    hill([(0, .40), (.18, .36), (.36, .47), (open_at, .53), (.70, .45), (.86, .34), (1, .38)], .40); soften(5)
    hill([(0, .50), (.20, .50), (.42, .585), (open_at + .04, .60), (.76, .53), (1, .47)], .22)
    for cx in np.concatenate([r.uniform(0, open_at - .10, 9), r.uniform(open_at + .13, 1, 8)]):
        crown(cx, .50 + r.uniform(-.03, .05), .07, .075, .27, 60, .016)
    soften(2.2)
    if path:                                              # the track, wide in front and lost between the trees
        t = np.linspace(0, 1, 60); mid = open_at + (.10 * np.sin(t * 6.5) - .16 * t) * (1.05 - .4 * t); half = .010 + .115 * t ** 1.6
        edge = [((m - q) * w, (.60 + .40 * k) * h) for m, q, k in zip(mid, half, t)] + [((m + q) * w, (.60 + .40 * k) * h) for m, q, k in zip(mid[::-1], half[::-1], t[::-1])]
        d.polygon(edge, fill=int(255 * (.30 + .34 * path))); soften(1.6)
    for side in (-1, 1):                                   # the near wood, dark, with its trunks
        for i in range(5):
            cx = open_at + side * (.27 + .11 * i + r.uniform(-.03, .03)); top = .34 - .055 * i + r.uniform(-.05, .05)
            d.line([(cx * w, h * .86), ((cx + side * .012) * w, h * .60), ((cx - side * .01) * w, h * top)], fill=14, width=max(2, int(w * .013)))
            crown(cx, top + .13, .115, .17, .115, 170, .018); crown(cx - side * .05, .66, .10, .10, .085, 90, .016)
    for _ in range(420):                                  # undergrowth
        px, py = r.random() * w, h * (.70 + .30 * r.random() ** .7)
        if path and abs(px / w - (open_at - .10)) < .13 and r.random() < .8:
            continue
        z = w * r.uniform(.006, .022); d.ellipse((px - z, py - z * .5, px + z, py + z * .5), fill=int(255 * r.uniform(.03, .15)))
    for _ in range(26):                                   # bare saplings and reeds across the light
        px, py = w * (open_at + r.normal() * .13), h * r.uniform(.62, .80); a = -math.pi / 2 + r.normal() * .22
        for k in range(int(r.integers(6, 15))):
            ln = h * .021; qx, qy = px + math.cos(a) * ln, py + math.sin(a) * ln
            d.line((px, py, qx, qy), fill=22, width=max(1, int(w * .005 * (1 - k * .05)))); px, py = qx, qy; a += r.normal() * .16
    for _ in range(130):                                  # stones and pale leaves that catch the sky
        px, py = r.random() * w, h * (.76 + .22 * r.random()); z = w * r.uniform(.003, .011)
        d.ellipse((px - z, py - z * .55, px + z, py + z * .55), fill=int(255 * r.uniform(.22, .52)))
    st = tex.strokes(n, n, 5200, 26, 4, seed + 5, 1.1, .9)[:h, :w]
    t = np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), float) / 255
    return tex.ramp(np.clip(t * (.84 + .32 * st) * 1.10, 0, 1), [(0, lo), (1, hi)])


@tex.cached
def brushed_plaster(color, seed=1, amount=.10, size=1024):
    """Painted plaster with the brush still in it: broad dry strokes, mostly upright, over a soft mottle. Repeats."""
    mottle = tex.fbm(size, size, 4, 4, 4, seed) - .5
    broad = tex.strokes(size, size, 900, 150, 26, seed + 1, math.pi / 2 - .25, .35) - .5
    fine = tex.strokes(size, size, 4200, 70, 5, seed + 2, math.pi / 2 - .15, .30) - .5
    t = 1 + mottle * amount * 1.2 + broad * amount * 1.1 + fine * amount * .45
    return np.clip(np.asarray(color)[None, None] * t[..., None], 0, 1)


@tex.cached
def page_lines(color=(.30, .27, .25), seed=2, size=512):
    """The edge of a stack of leaves: fine level lines, some darker. A quarter of a metre across."""
    r = tex.rng(seed); line = .78 + .34 * r.random(size)
    line = np.where(r.random(size) < .10, line * .62, line)
    along = tex.noise(size, size, 5, 90, seed + 1).T
    return np.clip(np.asarray(color)[None, None] * (line[:, None] * (.86 + .28 * along))[..., None], 0, 1)


# -- upholstery -------------------------------------------------------------------------------------------


_shapes: dict = {}


def soft_block(name, w, d, h, r=0.03, puff=(0.0, 0.0, 0.02), n=(16, 14, 5), material=None, seed=0, rumple=0.004, uv=1.2, sag=0.0,
               creases=0, crease=0.006):
    """A stuffed block with round edges, standing on z=0: `puff` swells the sides (x, y) and the top,
    `sag` lets the top edge dip in the middle (worn back cushions), `creases` lays that many folds into
    the front and the top. Dense enough for vertex light. piping() can follow its edges."""
    half = np.array([w, d, h]) / 2
    N = tex.fbm(64, 64, 4, 4, 3, seed + 3)
    look = lambda a, b: N[np.clip((a * .5 + .5) * 63, 0, 63).astype(int), np.clip((b * .5 + .5) * 63, 0, 63).astype(int)] - .5
    q = np.random.default_rng(seed + 100)
    folds = []
    for i in range(creases):                              # most run in from the seams
        sx, L = q.choice([-1, 1]), q.uniform(.08, .26)
        x, z = sx * (half[0] - L * .45 * q.random() - .01), q.uniform(-.9, .95)
        folds.append((x, z, (math.pi if sx > 0 else 0) + q.normal() * .5, L, q.uniform(.012, .035), crease * q.uniform(.4, 1.3) * (1 if q.random() < .7 else -.8), 1 if q.random() < .5 else -1))

    def place(P):
        X = P * half
        core = np.clip(X, -(half - r), half - r)
        off = X - core; L = np.linalg.norm(off, axis=1, keepdims=True)
        X = core + off / np.maximum(L, 1e-9) * r
        k = 1 - P ** 2
        up = np.clip((P[:, 2] + 1) / 2, 0, 1)
        X[:, 0] += np.sign(P[:, 0]) * puff[0] * (np.abs(P[:, 0]) > .8) * k[:, 1] ** .6 * k[:, 2] ** .6
        X[:, 1] += np.sign(P[:, 1]) * puff[1] * (np.abs(P[:, 1]) > .8) * k[:, 0] ** .6 * k[:, 2] ** .6
        X[:, 2] += up * (puff[2] * (k[:, 0] * k[:, 1]) ** .45 - sag * k[:, 0]) + look(P[:, 0], P[:, 1]) * rumple * 2 * up
        X[:, 1] += look(P[:, 0], P[:, 2]) * rumple * 2
        for x, z, a, ln, wd, amp, flip in folds:
            f = _leaf(P[:, 0] * half[0], P[:, 2] * half[2], x, z * half[2], a, ln, wd, amp, flip) * (P[:, 1] < -.9)
            g = _leaf(P[:, 0] * half[0], P[:, 1] * half[1], x, z * half[1], a, ln, wd, amp, flip) * (P[:, 2] > .9)
            X[:, 1] -= f; X[:, 2] += g
        X[:, 2] += half[2]
        return X

    def axis(k, a):                                       # points gather in the rounded edges
        e = min(0.98, r / half[a])
        return np.concatenate([[-1, -1 + e * .35], np.linspace(-1 + e, 1 - e, k + 1), [1 - e * .35, 1]])
    ax = [axis(n[i], i) for i in range(3)]
    v, f, idx = [], [], {}

    def vid(p):
        key = tuple(np.round(p, 5))
        if key not in idx:
            idx[key] = len(v); v.append(p)
        return idx[key]
    for a in range(3):
        b, c = (a + 1) % 3, (a + 2) % 3
        for s in (-1, 1):
            for i in range(len(ax[b]) - 1):
                for j in range(len(ax[c]) - 1):
                    quad = []
                    for ii, jj in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = [0, 0, 0]; p[a] = s; p[b] = ax[b][ii]; p[c] = ax[c][jj]
                        quad.append(vid(tuple(p)))
                    f.append(quad if s > 0 else quad[::-1])
    o = mesh_obj(name, place(np.array(v, float)), f, material, None, True)
    box_uv(o, uv)
    _shapes[o.name] = (place, ax)
    return tag(o, light="vertex")


def piping(block, level=0.9, r=0.0035, material=None, face="top"):
    """A corded seam on a soft_block. face 'top' runs round it level with `level` (-1 bottom, 1 top);
    face 'front' runs round its front panel."""
    place, ax = _shapes[block.name]
    a, b = (0, 1) if face == "top" else (0, 2)
    A, B = ax[a][1:-1], ax[b][1:-1]
    loop = [(t, -1) for t in A] + [(1, t) for t in B] + [(t, 1) for t in A[::-1]] + [(-1, t) for t in B[::-1]]
    P = np.zeros((len(loop), 3))
    P[:, a] = [q[0] for q in loop]; P[:, b] = [q[1] for q in loop]
    P[:, 3 - a - b] = level if face == "top" else -level
    X = place(P)
    mid = X.mean(0)
    out = X - mid; out[:, 3 - a - b] = 0
    X += out / np.linalg.norm(out, axis=1, keepdims=True) * r * .4
    if face == "front":
        X[:, 1] -= r * .4
    return tag(tube("piping", [tuple(q) for q in X], r, material, 6, True, True, 2), light="vertex")


# -- shelves and tables ------------------------------------------------------------------------------------


def books_row(width, height, depth=0.16, seed=1, fill=1.0, lean=True, seed_tex=1, stacks=0.25, thick=(0.016, 0.042), soft=0, warm=.35):
    """Books on a shelf, spines toward -Y, from x=0 to `width`; `height` is the clear space above the
    board. Upright runs, some leaning, now and then a flat pile. One mesh, light in its vertices.
    `warm`: how many brown and red spines."""
    r = np.random.default_rng(seed)
    m = mat(f"spines-{seed_tex}-{warm}", (1, 1, 1), 0.75, image=spines(seed_tex, warm=warm), soft=soft)
    v, f, uv = [], [], []
    N, ROWS = 64, 2

    def one(cx, z0, t, h, d, ang=0.0, flat=False, y0=0.0):
        i, j = r.integers(N), r.integers(ROWS)
        u0, u1 = (i + .06) / N, (i + .94) / N; v0, v1 = 1 - (j + 1) / ROWS, 1 - j / ROWS
        s, c = math.sin(ang), math.cos(ang)
        k = len(v)
        zs = (0, .33, .67, 1)
        for q in zs:                                      # four rings of four corners
            for x, y in ((-t / 2, y0), (t / 2, y0), (t / 2, y0 + d), (-t / 2, y0 + d)):
                if flat:
                    v.append((cx + (q - .5) * h, y, z0 + (x + t / 2)))
                else:
                    v.append((cx + x * c + q * h * s, y, z0 + q * h * c - x * s + abs(t / 2 * s)))
        for q in range(3):
            for a in range(4):
                b = (a + 1) % 4
                f.append((k + q * 4 + a, k + q * 4 + b, k + q * 4 + 4 + b, k + q * 4 + 4 + a) if not flat else (k + q * 4 + a, k + q * 4 + 4 + a, k + q * 4 + 4 + b, k + q * 4 + b))
                ua, ub = (u0, u1) if a == 0 else ((u1 - .001, u1) if a == 1 else (u0, u0 + .001))
                w0, w1 = v0 + (v1 - v0) * zs[q], v0 + (v1 - v0) * zs[q + 1]
                uv.append([(ua, w0), (ub, w0), (ub, w1), (ua, w1)] if not flat else [(ua, w0), (ua, w1), (ub, w1), (ub, w0)])
        um = (u0 + u1) / 2
        top = (k + 12, k + 13, k + 14, k + 15); bot = (k + 3, k + 2, k + 1, k)
        for q in (top, bot):
            f.append(q if not flat else q[::-1]); uv.append([(um, v0 + .01)] * 4)
    x = 0.004
    while x < width - thick[0]:
        if r.random() > fill:
            x += 0.05 + 0.10 * r.random(); continue
        if r.random() < stacks and width - x > 0.21:
            L = 0.17 + 0.06 * r.random(); z = 0.0
            for _ in range(r.integers(2, 5)):
                t = 0.018 + 0.022 * r.random()
                if z + t > height * .8:
                    break
                one(x + L / 2 + r.normal() * .006, z, t, L * (.9 + .15 * r.random()), depth * (.85 + .2 * r.random()), flat=True, y0=r.random() * .02); z += t + .0005
            x += L + 0.012; continue
        n = r.integers(4, 12)
        base = height * (0.62 + 0.28 * r.random())
        for _ in range(n):
            t = thick[0] + (thick[1] - thick[0]) * r.random() ** 1.6
            if x + t > width:
                break
            one(x + t / 2, 0, t, min(height * .97, base * (0.86 + 0.24 * r.random())), depth * (0.8 + 0.25 * r.random()), y0=r.random() * 0.022)
            x += t + 0.0008
        if lean and r.random() < 0.6 and x + 0.10 < width:
            t = 0.022; h = base * .95; a = 0.16 + 0.12 * r.random()
            one(x + t / 2 + h * math.sin(a), 0, t, h, depth * .9, -a, y0=.01)
            x += h * math.sin(a) + t + .01
        elif r.random() < 0.35:
            x += 0.03 + 0.05 * r.random()
    o = mesh_obj("books", v, f, m)
    lay = o.data.uv_layers["UVMap"].data
    lay.foreach_set("uv", np.array([c for q in uv for c in q], float).ravel())
    return tag(o, light="vertex")


@tex.cached
def spine_print(title, color, aspect, start=.16, end=.75, ink=(.74, .72, .70), h=200):
    """A spine lying flat: the title in plain capitals from `start` to `end` of its length, a small device at the far end."""
    from PIL import ImageFont
    w = int(h * aspect); im = Image.new("RGB", (w, h), tuple(int(c * 255) for c in color)); d = ImageDraw.Draw(im)
    f = ImageFont.load_default(size=int(h * .50)); b = d.textbbox((0, 0), title, font=f)
    word = Image.new("L", (b[2] - b[0] + 8, h), 0); ImageDraw.Draw(word).text((4 - b[0], (h - b[3] - b[1]) / 2), title, font=f, fill=235)
    word = word.resize((int(w * (end - start)), h), Image.LANCZOS)
    im.paste(tuple(int(c * 255) for c in ink), (int(w * start), 0), word)
    x, k = w * .925, h * .17
    d.ellipse((x - k, h / 2 - k, x + k, h / 2 + k), outline=(96, 93, 92), width=5); d.line((x, h / 2 - k, x, h / 2 + k), fill=(96, 93, 92), width=5)
    return im


def titled_book(title, w=.24, d=.17, h=.032, seed=0, color=(.075, .072, .075)):
    """props.book() with a sharp title along its spine, which faces -Y."""
    from kw3d.props import book
    out = book("", w, d, h, seed, color)
    m = mat(f"spine-{title}", (1, 1, 1), .5, image=spine_print(title, color, (w - .008) / (h - .004)), emit="image", emit_strength=.55)
    x = w / 2 - .004; y = -d / 2 - .0008
    out.append(tag(mesh_obj("book-spine-print", [(-x, y, .002), (x, y, .002), (x, y, h - .002), (-x, y, h - .002)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)]), texel=2))
    return out


def frame_table(w, d, h, top=0.05, bar=0.028, inset=0.045, top_mat=None, frame_mat=None, rail_z=0.045):
    """A slab on a black box frame: legs at the corners, a rail round the bottom, another under the top.
    Origin at the front left corner of the slab, on the floor."""
    fm = frame_mat or black_metal()
    out = [box("table-top", (w, d, top), (w / 2, d / 2, h - top / 2), top_mat, 0.0035, 2)]
    x0, x1, y0, y1 = inset, w - inset, inset, d - inset
    for x in (x0, x1):
        for y in (y0, y1):
            out.append(box("table-leg", (bar, bar, h - top - rail_z + bar / 2), (x, y, rail_z - bar / 2), fm, 0.002, base=True))
    for z in (rail_z, h - top - bar / 2):
        for y in (y0, y1):
            out.append(box("table-rail", (x1 - x0 - bar, bar, bar), ((x0 + x1) / 2, y, z), fm, 0.002))
        for x in (x0, x1):
            out.append(box("table-rail", (bar, y1 - y0 - bar, bar), (x, (y0 + y1) / 2, z), fm, 0.002))
    return out


def wine_glass(h=0.215, bowl=0.040, fill=0.42, shine=()):
    """A stemmed glass a third full of red. Origin under its foot. `shine` = [(angle, from, to, strength)]: long
    highlights down the bowl, by their angle round it and shares of its height."""
    k = h / 0.215
    b = bowl
    outer = [(0.0, 0.0), (.036 * k, 0.0), (.037 * k, .0015), (.030 * k, .0035), (.012 * k, .007 * k), (.0042, .016 * k), (.0034, .05 * k), (.0036, .085 * k), (.008, .098 * k),
             (b * .55, .107 * k), (b * .86, .121 * k), (b * .99, .141 * k), (b, .155 * k), (b * .95, .178 * k), (b * .86, .200 * k), (b * .815, h)]
    inner = [(b * .815 - .0012, h), (b * .86 - .0014, .200 * k), (b * .95 - .0014, .178 * k), (b - .0014, .155 * k), (b * .99 - .0016, .141 * k), (b * .84, .123 * k), (b * .5, .1095 * k), (0, .1035 * k)]
    foot_disc = lathe("wine-foot", outer[:5], (0, 0, 0), mat("wine-foot", (0.55, 0.55, 0.60), 0.04, alpha=0.05, fx="glass", double=True, rim=0.16, rimtint="#b3a9a6"), 36)
    g = lathe("wine-glass", outer[4:] + inner, (0, 0, 0), mat("wine-crystal", (0.55, 0.55, 0.60), 0.04, alpha=0.05, fx="glass", double=True, rim=0.75, rimtint="#b3a9a6"), 36)
    top = .1035 * k + fill * (h - .1035 * k) * .82
    prof = [(0, .105 * k)] + [(r - .0022, z) for r, z in outer[9:] if z < top - .003] + [(float(np.interp(top, [q[1] for q in outer[9:]], [q[0] for q in outer[9:]])) - .0022, top), (0, top)]
    w = lathe("wine", prof, (0, 0, 0), mat("wine-red", (0.115, 0.035, 0.045), 0.12), 32)
    rim = lathe("wine-rim", [(b * .815, h - .0008), (b * .82, h + .0006), (b * .806, h + .0006), (b * .806, h - .0008)], (0, 0, 0), catch(), 40)
    foot = lathe("wine-foot-rim", [(.0355 * k, .0002), (.0372 * k, .0012), (.0355 * k, .0022)], (0, 0, 0), catch(), 40)
    for o in (g, foot_disc):
        tag(o, light="none", fx="glass"); o.visible_shadow = o.visible_diffuse = False
    tag(w, light="vertex"); tag([rim, foot], light="none")
    lines = []
    for a, z0, z1, k in shine:
        a = math.radians(a); zs = np.linspace(z0, z1, 9) * h
        rr = np.interp(zs, [q[1] for q in outer], [q[0] for q in outer]) + .0004
        lines.append(tag(tube("wine-shine", [(q * math.cos(a), q * math.sin(a), z, math.sin(math.pi * (.06 + .88 * i / 8))) for i, (q, z) in enumerate(zip(rr, zs))], .0013,
                              mat(f"wine-shine-{k}", (0, 0, 0), .5, emit=tuple(k * q for q in (.86, .78, .72)), emit_strength=1.0), 6), light="none"))
    return [g, foot_disc, w, rim, foot, *lines]


def catch(name="glass-catch", color=(0.40, 0.36, 0.34)):
    """The bright line along a rim: it carries its own light, as painters give it."""
    return mat(name, (0, 0, 0), 0.5, emit=color, emit_strength=1.0)


@tex.cached
def gloss(stops, along=(), w=128, h=64):
    """What a polished tube shows across its visible half: `stops` = [(place, colour)], 0 at its left (or
    upper) edge, 1 at the other. `along` = [(place, brightness)] from its start to its end."""
    t = np.repeat(np.linspace(0, 1, w)[None, :], h, 0)
    k = np.interp(1 - np.arange(h) / (h - 1), [q[0] for q in along], [q[1] for q in along]) if along else np.ones(h)
    return np.clip(tex.ramp(t, stops) * k[:, None, None], 0, 1)


STEEL_DARK = ((0, (.05, .047, .057)), (.16, (.085, .08, .092)), (.26, (.42, .39, .385)), (.36, (.24, .22, .225)), (.46, (.11, .102, .115)), (.80, (.062, .058, .070)), (1, (.11, .105, .125)))


def gloss_pipe(name, points, r, eye, stops=STEEL_DARK, along=(), seg=16, smooth=False, res=8):
    """A polished tube with its highlight painted on, as the paintings draw metal: it carries its own light.
    The gloss is laid out for someone at `eye` and turns with the tube."""
    P = np.array(points, float)
    if smooth:                                            # a smooth run through the points
        from scipy.interpolate import PchipInterpolator
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
        P = PchipInterpolator(s, P)(np.linspace(0, s[-1], (len(P) - 1) * res + 1))
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]); s /= s[-1]
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    look = np.array(eye, float) - P; look -= (look * T).sum(1, keepdims=True) * T
    look /= np.linalg.norm(look, axis=1, keepdims=True)
    side = np.cross(look, T)                              # toward the viewer's right on an upright, down on a level run
    side *= np.where(np.abs(T[:, 2:]) > .7, np.sign(T[:, 2:]) * -1, np.sign(side[:, 2:]) * -1)
    v, f, uv = [], [], []
    a = np.linspace(-math.pi, math.pi, seg + 1)
    for p, l, d, t in zip(P, look, side, s):
        for q in a:
            v.append(p + (l * math.cos(q) + d * math.sin(q)) * r)
            uv.append((min(1, max(0, .5 + math.sin(q) * .5)) * .98 + .01, .02 + .96 * t))
    n = seg + 1
    f = [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(P) - 1) for j in range(seg)]
    m = mat(f"gloss-{abs(hash((stops, tuple(along)))) % 99999}", (0, 0, 0), .4, image=gloss(stops, along), emit="image", emit_strength=1.0)
    o = mesh_obj(name, v, f, m, uv, True)
    c = np.repeat(P[:-1], seg, 0)
    if sum(q.normal.dot(q.center - type(q.center)(k)) for q, k in zip(o.data.polygons, c)) < 0:
        o.data.flip_normals()
    return tag(o, light="none")


@tex.cached
def round_gloss(lights, base, bands=((0, 1), (1, 1)), w=1024, h=64):
    """Light on a turned ring, unrolled: across = the angle (0 at the right, going up), up = from its first
    radius to its last. `lights` = [(angle, spread, colour, sharp)]: `sharp` cuts the side it starts from.
    `bands` = [(place, brightness)] across the ring."""
    a = np.linspace(0, 360, w, endpoint=False)[None, :]; v = 1 - np.arange(h)[:, None] / (h - 1)
    out = np.empty((h, w, 3)); out[:] = base
    for at, spread, c, sharp in lights:
        d = (a - at + 180) % 360 - 180
        k = np.exp(-(d / spread) ** 2)
        if sharp:
            k = np.where(d * sharp < 0, k * np.clip(1 + d * sharp / 2.5, 0, 1), k)
        out = out + k[..., None] * np.asarray(c)
    return np.clip(out * np.interp(v, [q[0] for q in bands], [q[1] for q in bands])[..., None], 0, 1)


def gloss_ring(name, profile, at, lights, base, bands=((0, 1), (1, 1)), rot=(90, 0, 0), seg=72, inside=False):
    """A turned ring that carries painted reflections (round_gloss), profile as for core.lathe()."""
    im = round_gloss(tuple(lights), base, bands)
    m = mat(f"ring-{name}-{abs(hash(im)) % 99999}", (0, 0, 0), .3, image=im, emit="image", emit_strength=1.0, double=True)
    o = lathe(name, profile, at, m, seg, 60, rot, inside)
    lay = o.data.uv_layers["UVMap"].data
    top = max(q.uv[1] for q in lay) or 1
    for q in lay:
        q.uv = (q.uv[0], .01 + .98 * q.uv[1] / top)
    return tag(o, light="none")


@tex.cached
def wax_glow(low, high, size=128):
    """Candle wax: glowing at the top, dull at the foot."""
    y = 1 - np.arange(size)[:, None] / size
    t = np.repeat(np.clip(y * 1.15 - .1, 0, 1) ** 1.5, 16, 1) + (tex.fbm(size, size, 6, 3, 3, 5)[:, :16] - .5) * .12
    return tex.ramp(np.clip(t, 0, 1), [(0, low), (1, high)])


def tumbler_candle(r=0.042, h=0.10, wax=0.55, light=1.0):
    """A candle in a straight glass tumbler, wax part way up, lit. Origin under the glass."""
    top = h * wax + .006
    q = r * .90
    prof = [(0, .006), (q, .006), (q, top - .004), (q * .96, top), (q * .7, top - .002), (0, top - .004)]
    body = lathe("candle", prof, (0, 0, 0), mat("candle-wax", (0, 0, 0), 0.7, image=wax_glow((0.27, 0.215, 0.195), (0.88, 0.72, 0.61)), emit="image", emit_strength=1.0), 40)
    uv = body.data.uv_layers["UVMap"].data
    for l in body.data.loops:
        v = body.data.vertices[l.vertex_index].co
        uv[l.index].uv = (math.atan2(v.y, v.x) / 7 + .5, min(.99, max(.01, (v.z - .006) / (top - .006))))
    body.visible_diffuse = False
    fl = lathe("flame", [(0, 0), (.0042, .004), (.0062, .011), (.0045, .022), (.0016, .032), (0, .037)], (0, 0, top), mat("flame", (1, 1, 1), 0.5, emit=(1.0, 0.76, 0.42), emit_strength=9, fx="flame"), 12)
    tag(fl, light="none", fx="flame", nolight=1); fl.visible_shadow = False
    wall = lathe("tumbler", [(0, 0), (r, 0), (r, h), (r - .0025, h), (r - .0025, .006), (0, .006)], (0, 0, 0),
                 mat("tumbler-glass", (0.60, 0.55, 0.52), 0.06, alpha=0.07, fx="glass", double=True, rim=0.55, rimtint="#a8968a"), 40)
    tag(wall, light="none", fx="glass"); wall.visible_shadow = wall.visible_diffuse = False
    rim = lathe("tumbler-rim", [(r + .0004, h - .0012), (r - .001, h + .0008), (r - .0028, h - .0012)], (0, 0, 0), catch(), 44)
    base = lathe("tumbler-base", [(r * .97, .0005), (r + .0003, .002), (r + .0003, .004), (r * .97, .005)], (0, 0, 0), catch("glass-catch-low", (0.22, 0.195, 0.185)), 44)
    tag([body, rim, base], light="none")
    lit = lathe("tumbler-lit", [(r - .004, top), (r - .004, h * .985)], (0, 0, 0), mat("tumbler-lit", (0, 0, 0), .8, emit=(.80, .60, .46), emit_strength=1.0, alpha=.20, double=True), 32)
    tag(lit, light="none"); lit.visible_shadow = lit.visible_diffuse = False
    return [body, fl, wall, lit, rim, base, point("candle-light", (0, 0, top + .03), LAMP, light, 0.012)]


@tex.cached
def soft_shade(power=.6, size=128):
    """The dimness under a low table: a dark patch with soft edges, to lay on the floor (alpha)."""
    q = np.minimum(np.arange(size), np.arange(size)[::-1]) / size
    k = np.clip(q / .22, 0, 1); k = k * k * (3 - 2 * k)
    out = np.zeros((size, size, 4)); out[..., 3] = power * k[None] * k[:, None]
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")


@tex.cached
def streak(color, seed=1, w=96, h=256, power=1.0):
    """The long broken smear a light leaves on wet paving, as a see-through picture."""
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(-1, 1, w)[None, :]
    n = tex.fbm(h, h, 24, 5, 3, seed)[:, :w]
    a = np.exp(-(x + (n - .5) * .7) ** 2 * 4.5) * np.sin(np.pi * y ** .8) ** .8 * (.35 + 1.1 * n) * power
    a *= np.clip((1 - np.abs(x)) * 4, 0, 1)
    torn = tex.noise(h, h, 34, 4, seed + 6)[:, :w] * .6 + tex.noise(h, h, 80, 9, seed + 7)[:, :w] * .4
    a *= .22 + 1.1 * np.clip((torn - .40) * 5, 0, 1)      # wavelets and joints break it up
    out = np.empty((h, w, 4)); out[..., :3] = color; out[..., 3] = np.clip(a, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")


@tex.cached
def glints(color, seed=1, w=256, h=768, power=1.0):
    """What a lamp becomes on wet slabs: many short level dashes, thick in the middle and scattered at the
    edges, broken where the joints run. A see-through picture."""
    r = np.random.default_rng(seed); k = 2
    im = Image.new("L", (w * k, h * k), 0); d = ImageDraw.Draw(im)
    joints = np.sort(r.uniform(0, 1, 5))
    for _ in range(520):
        y = r.random(); x = .5 + r.normal(0, .13) * (.6 + .8 * y)
        if np.abs(joints - y).min() < .012:
            continue
        ln = r.uniform(.02, .16) * (1 - min(1, abs(x - .5) * 2)) + .01; t = r.uniform(.5, 2.6) * k * (.7 + .8 * y)
        v = int(255 * min(1, r.uniform(.10, 1) ** 1.6 * power * math.exp(-((x - .5) / .20) ** 2) * math.sin(math.pi * (.08 + .88 * y)) ** .6))
        d.ellipse(((x - ln / 2) * w * k, y * h * k - t, (x + ln / 2) * w * k, y * h * k + t), fill=v)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)).resize((w, h), Image.LANCZOS), float) / 255
    out = np.empty((h, w, 4)); out[..., :3] = color; out[..., 3] = np.clip(a, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")


@tex.cached
def glitter(color, seed=1, size=512, n=900):
    """Specks of light caught by drops on wet paving, thickest in the middle, as a see-through picture."""
    r = tex.rng(seed); a = np.zeros((size, size))
    for _ in range(n):
        x, y = np.clip(r.normal(.5, .24, 2), .03, .97) * size
        w, h = r.integers(1, 5), r.integers(2, 5)
        a[int(y):int(y) + h, int(x):int(x) + w] = r.uniform(.15, .85) ** 1.5
    out = np.empty((size, size, 4)); out[..., :3] = color; out[..., 3] = a
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")


@tex.cached
def soft_glow(color, size=128, power=1.0):
    """A smooth pool of light, longer than wide, as a see-through picture."""
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    a = np.clip(1 - np.abs(x), 0, 1) ** 1.3 * np.clip(1 - np.abs(y), 0, 1) ** .8 * np.exp(-(x / .55) ** 2 - (y / .75) ** 2)
    out = np.empty((size, size, 4)); out[..., :3] = color; out[..., 3] = a * power
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")


def soft_pool(eye, rect, z, color, power=.4):
    """Lay a smooth pool of light on a table top at height z so that it covers `rect` of the painting."""
    x0, y0, x1, y1 = rect
    p = [eye.on(x, y, "z", z) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    m = mat(f"pool-{color}-{power}", (0, 0, 0), 1.0, image=soft_glow(color, power=power), alpha_image=True, emit="image", emit_strength=1.0)
    o = mesh_obj("light-pool", p, [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none")


@tex.cached
def cone_glow(color, power=.5, size=256):
    """What a small lamp set close to a wall draws on it: a soft cone from its foot down, as a see-through picture."""
    y = np.linspace(0, 1, size)[:, None]; x = np.linspace(-1, 1, size)[None, :]
    wide = .10 + .62 * y ** .75
    a = np.exp(-np.abs(x / wide) ** 2.4 * 1.2) * np.clip(y / .16, 0, 1) ** .7 * np.exp(-np.clip(y - .16, 0, 1) * 2.3) * np.clip((1 - y) * 2.2, 0, 1)
    out = np.empty((size, size, 4)); out[..., :3] = color; out[..., 3] = a * power
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8), "RGBA")


def wall_cone(eye, rect, y, color, power=.5):
    """Lay such a cone on a wall at depth y so that it covers `rect` of the painting."""
    x0, y0, x1, y1 = rect
    p = [eye.on(a, b, "y", y) for a, b in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    m = mat(f"cone-{color}-{power}", (0, 0, 0), 1.0, image=cone_glow(color, power), alpha_image=True, emit="image", emit_strength=1.0)
    o = mesh_obj("wall-cone", p, [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none")


def wet_streak(eye, rect, z, color, seed=1, power=1.0, slabs=False):
    """Lay a streak on ground at height z so that it covers `rect` of the painting; on `slabs` it breaks into glints."""
    x0, y0, x1, y1 = rect
    p = [eye.on(x, y, "z", z) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    m = mat(f"streak-{color}-{seed}-{power}", (1, 1, 1), 1.0, image=(glints if slabs else streak)(color, seed, power=power), alpha_image=True)
    o = mesh_obj("streak", p, [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


# -- kitchen -----------------------------------------------------------------------------------------------


def steel(name="steel", color=(0.42, 0.40, 0.40), rough=0.32, metal=0.55, **k):
    return mat(name, color, rough, metal, **k)


@tex.cached
def veined_stone(color, vein, seed=5, size=1024, cells=(14, 14), width=1.3, veins=0.25, cloud=0.16, scratch=0.0, slant=0.0, spread=0.3, grain=0.05, net=1.0):
    """Honed grey-brown stone with hair-thin broken pale veins, `width` pixels wide. `cells` = how many patches
    the veins outline down and across, `slant` leans them, `scratch` adds short loose strokes along the lean, give or take `spread`; `net` fades the outlines."""
    from scipy.spatial import cKDTree
    r = tex.rng(seed)
    base = tex.tint(color, tex.fbm(size, size, max(2, cells[0] // 4), max(2, cells[1] // 4), 6, seed) * .45 + tex.fbm(size, size, cells[0], cells[1], 4, seed + 2) * .55, cloud)
    yy, xx = np.mgrid[0:size, 0:size] / size
    out = np.zeros((size, size))
    for k, (cy, cx, amp, keep) in enumerate(((max(2, cells[0] // 3), max(2, cells[1] // 3), 1.0, .52), (*cells, .75, .50), (int(cells[0] * 1.9), int(cells[1] * 1.9), .5, .56))):
        p = r.random((cy * cx, 2)); q = np.concatenate([p + (i, j) for i in (-1, 0, 1) for j in (-1, 0, 1)]) * (cy, cx)
        bend = lambda n: (tex.fbm(size, size, cy * 2, cx * 2, 4, n) - .5) * .75 + (tex.fbm(size, size, cy * 7, cx * 7, 2, n + 3) - .5) * .20
        u = np.stack([(yy * cy + bend(seed + 9 * k)).ravel(), ((xx + slant * yy) * cx + bend(seed + 9 * k + 4)).ravel()], 1)
        e = np.diff(cKDTree(q).query(u, k=2)[0], axis=1)[:, 0].reshape(size, size)
        gy, gx = np.gradient(e); near = e / (np.hypot(gy, gx) + 1e-6)              # pixels to the nearest line
        m = tex.fbm(size, size, cy * 2, cx * 2, 3, seed + 21 + k)
        out = np.maximum(out, np.exp(-(near / width) ** 2) * amp * net * np.clip((m - keep) * 9, 0, 1))
    if scratch:
        im = Image.new("L", (size, size)); d = ImageDraw.Draw(im)
        for _ in range(int(cells[0] * cells[1] * 5)):
            x, y = r.random(2) * size; a = math.atan2(-1, slant * 1.0 + 1e-6) + r.normal(0, spread); ln = r.uniform(.10, .55) * size / cells[0]
            d.line((x, y, x + math.cos(a) * ln, y + math.sin(a) * ln), fill=int(255 * scratch * r.uniform(.2, 1)), width=max(1, round(width)))
        out = np.maximum(out, np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), float) / 255)
    base = base * (1 + (r.random((size, size)) - .5) * grain * 2)[..., None]
    k = np.clip(out * veins, 0, 1)[..., None]
    return np.clip(base * (1 - k) + np.asarray(vein)[None, None] * k, 0, 1)


@tex.cached
def stone_strokes(color, vein, seed=5, size=2048, veins=130, step=26, wander=.62, lean=None, power=.75, wide=(.7, 2.6), cloud=.22, pits=2600, cracks=.45):
    """Honed stone with its veins drawn one by one: crisp angular threads that kink, fork and thin out, a few dark ones among
    them, small pits and chips between. `lean` = (angle, spread) in degrees when they run one way, `step` how long the
    straight bits are in pixels, `cracks` how strong the dark ones are. Repeats without a seam."""
    r = np.random.default_rng(seed)
    n1, n2 = tex.fbm(size, size, 5, 5, 5, seed) - .5, tex.fbm(size, size, 24, 24, 4, seed + 1) - .5
    out = np.asarray(color)[None, None] * (1 + n1 * 2 * cloud + n2 * cloud * 1.3)[..., None]
    for dark in (0, 1):
        im = Image.new("L", (size, size), 0); d = ImageDraw.Draw(im)

        def run(x, y, a, left, w, k):
            while left > 0 and w > .35:
                ln = step * r.uniform(.4, 1.5)
                q = (x + math.cos(a) * ln, y + math.sin(a) * ln)
                v = int(255 * k * r.uniform(.45, 1))
                for ox in (-size, 0, size):
                    for oy in (-size, 0, size):
                        if -60 < x + ox < size + 60 and -60 < y + oy < size + 60:
                            d.line([(x + ox, y + oy), (q[0] + ox, q[1] + oy)], fill=v, width=max(1, round(w)))
                x, y = q[0] % size, q[1] % size
                a += r.normal(0, wander) if lean is None else r.normal(0, wander) - .35 * math.sin(a - math.radians(lean[0]))
                if r.random() < .16:
                    run(x, y, a + r.choice((-1, 1)) * r.uniform(.5, 1.2), left * r.uniform(.2, .5), w * .7, k * .75)
                left -= 1; w *= r.uniform(.90, 1.02); k *= r.uniform(.93, 1.05)
        for _ in range(veins if not dark else veins // 3):
            a = r.uniform(0, 6.28) if lean is None else math.radians(r.normal(*lean))
            run(*(r.random(2) * size), a, r.integers(5, 26), r.uniform(*wide), r.uniform(.25, 1))
        m = np.asarray(im.filter(ImageFilter.GaussianBlur(.8)), np.float32)[..., None] / 255
        m = m + .35 * np.asarray(im.filter(ImageFilter.GaussianBlur(5)), np.float32)[..., None] / 255
        out = out * (1 - m * cracks) if dark else out * (1 - m * power) + np.asarray(vein) * m * power
    im = Image.new("L", (size, size), 128); d = ImageDraw.Draw(im)
    for _ in range(pits):
        x, y = r.random(2) * size; q = r.uniform(.8, 3.2)
        d.ellipse((x - q * r.uniform(.6, 1.8), y - q, x + q, y + q * r.uniform(.5, 1.2)), fill=int(128 + r.choice((-1, 1), p=(.6, .4)) * r.uniform(12, 46)))
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(.6)), np.float32)[..., None] / 128
    grain = tex.noise(size, size, size // 4, size // 4, seed + 3)[..., None] - .5
    return np.clip(out * m * (1 + grain * .10), 0, 1)


@tex.cached
def crackled_stone(color, vein, seed=9, size=1024, cells=(30, 8), veins=.55, cloud=.22, sharp=34, facets=0.0):
    """Polished stone crossed by dense, wavy, soft-edged pale veins that all run level, like creased silk.
    `facets`: how much the stone changes tone from one side of a vein to the other."""
    t = tex.fbm(size, size, max(2, cells[0] // 5), max(2, cells[1] // 4), 4, seed) * .6 + tex.fbm(size, size, cells[0] * 2, cells[1], 3, seed + 2) * .4
    out, sides = np.zeros((size, size)), np.zeros((size, size))
    for i, (k, amp) in enumerate(((1, 1.0), (1.6, .85), (2.6, .60), (4.0, .40))):
        n = tex.fbm(size, size, int(cells[0] * k), int(cells[1] * k), 3, seed + 20 + 7 * i, .42)
        gy, gx = np.gradient(n); line = np.exp(-(np.abs(n - .5) / (np.hypot(gy, gx) + 1e-6) / 1.25) ** 2)      # about two pixels wide
        soft = np.exp(-np.abs(n - .5) * sharp)
        keep = np.clip((tex.fbm(size, size, int(cells[0] * k), int(cells[1] * k * 1.5), 2, seed + 50 + i) - .44) * 6, 0, 1)
        out = np.maximum(out, (line * .8 + soft * .35) * keep * amp)
        sides += np.tanh((n - .5) * 38) * amp
    k = np.clip(out * veins, 0, 1)[..., None]
    return np.clip(tex.tint(color, t, cloud) * (1 + facets * sides[..., None] / 2) * (1 - k) + np.asarray(vein) * k, 0, 1)


@tex.cached
def leaf_tones(dark, mid, light, rim, tones=10, w=1280, h=128, straps=False):
    """Painted leaves side by side from the darkest to the lightest: one half in shade, a rib, a pale rim."""
    cw = w // tones
    x = (np.arange(w) % cw + .5) / cw * 2 - 1; k = np.arange(w) // cw / (tones - 1)
    v = 1 - np.arange(h) / (h - 1)
    c = tex.ramp(np.repeat(k[None], h, 0), ((0, dark), (.5, mid), (1, light)))
    shade = np.where(x < 0, .78, 1.08) + .28 * np.exp(-(x / .07) ** 2) - (.10 * np.cos(x * 9) if straps else 0)
    n = tex.noise(h, w, 5, tones * 5, 3) - .5
    out = c * (shade[None] * np.interp(v, (0, .3, 1), (.62, .95, 1.12))[:, None] * (1 + n * .35))[..., None]
    edge = (np.clip((np.abs(x) - .70) / .22, 0, 1) * np.where(x > 0, 1, .55))[None] * np.interp(v, (0, .4, 1), (.15, .7, 1))[:, None] * (.15 + .75 * k)[None]
    return np.clip(out * (1 - edge[..., None]) + np.asarray(rim) * edge[..., None], 0, 1)


class Leaves:
    """Leaves and stems traced in the painting's pixels on an upright plane through `at` that faces the painter.
    They carry painted light; every leaf bows a little toward or away from that plane."""

    def __init__(self, eye, at, seed=1):
        self.eye, self.at, self.r = eye, np.array(at[:2], float), np.random.default_rng(seed)
        self.back = self.at - eye.at[:2]; self.back /= np.linalg.norm(self.back)
        self.turn = math.degrees(math.atan2(-self.back[0], self.back[1]))
        self.v, self.f, self.uv, self.stems = [], [], [], []

    def onto(self, p, depth):
        p = np.atleast_2d(np.asarray(p, float))
        depth = np.broadcast_to(depth, len(p))
        return np.concatenate([self.eye.onto(p[i:i + 1, 0], p[i:i + 1, 1], self.at + self.back * d, self.turn) for i, d in enumerate(depth)])

    def leaf(self, points, width, tone, depth=0.0, bow=.02, fat=.45, n=7, tones=10):
        """One leaf along pixel `points`, `width` pixels wide, widest at `fat` of its length."""
        P = np.asarray(points, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))]); s /= s[-1]
        q = np.linspace(0, 1, n)
        if len(P) > 2:
            from scipy.interpolate import PchipInterpolator
            c = PchipInterpolator(s, P)(q)
        else:
            c = P[0] + (P[1] - P[0]) * q[:, None]
        T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
        N = np.stack([-T[:, 1], T[:, 0]], 1); N *= 1 if N[:, 1].mean() < 0 else -1      # +u is the upper, lit side
        half = width / 2 * np.where(q < fat, np.sin(np.clip(q / fat, .06, 1) * math.pi / 2) ** .8, np.cos(np.clip((q - fat) / (1 - fat), 0, .985) * math.pi / 2) ** .8)
        d = depth + bow * (np.sin(q * math.pi) - q)
        i = len(self.v); col = (min(tones - 1, max(0, int(tone * tones))))
        for k, (u, dd) in enumerate(((-1, .0), (0, .004), (1, .0))):
            self.v += list(self.onto(c + N * (half * u)[:, None], d + dd))
            self.uv += [((col + .5 + u * .46) / tones, .02 + .96 * t) for t in q]
        self.f += [(i + k * n + j, i + k * n + j + 1, i + (k + 1) * n + j + 1, i + (k + 1) * n + j) for k in (0, 1) for j in range(n - 1)]

    def spray(self, points, length, tone, depth=0.0, start=.28, gap=8.5, thick=.0016, ratio=.46, droop=0.0):
        """A stem with leaves in loose pairs and one at its tip."""
        from scipy.interpolate import PchipInterpolator
        P = np.asarray(points, float); s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        at = PchipInterpolator(s, P); r = self.r
        run = np.linspace(0, s[-1], 12); lean = depth * run / s[-1]
        self.stems.append((self.onto(at(run), lean), thick))
        d = start * s[-1]; k = int(r.integers(2))
        while d < s[-1] - 3:
            t = at(d + .5) - at(d - .5); a = math.atan2(t[1], t[0]); f = d / s[-1]
            for side in ((1, -1) if r.random() < .55 else ((1,) if k % 2 else (-1,))):
                b = a + side * r.uniform(.55, 1.15); ln = length * r.uniform(.75, 1.15) * (1.05 - .25 * f)
                p = at(d); e = p + ln * np.array([math.cos(b), math.sin(b) + droop]); m = (p + e) / 2 + r.normal(0, .9, 2) - (0, droop * ln * .25)
                self.leaf((p, m, e), ln * ratio * r.uniform(.8, 1.1), tone + .42 * (f - .55) + r.normal(0, .19), depth * f + r.normal(0, .012), r.uniform(-.03, .03))
            d += gap * r.uniform(.8, 1.3); k += 1
        t = at(s[-1]) - at(s[-1] - 2); t /= np.linalg.norm(t) + 1e-9
        self.leaf((at(s[-1] - 1), at(s[-1]) + t * length * .9), length * ratio * .9, tone + .28, depth)

    def mesh(self, name, image, stem=(.17, .165, .11)):
        m = mat(f"{name}-tones", (0, 0, 0), .8, image=image, emit="image", emit_strength=1.0, double=True)
        out = [mesh_obj(name, self.v, self.f, m, self.uv, True)]
        green = mat(f"{name}-stem", (0, 0, 0), .8, emit=stem, emit_strength=1.0)
        out += [tube(f"{name}-stem", [(*p, 1 - .6 * i / len(q)) for i, p in enumerate(q)], r, green, 0, False) for q, r in self.stems]
        for o in out:
            o.visible_diffuse = False
        return tag(out, light="none")


def table_lamp(h, reach, shade, scale=(1, 1, 1), upright=0.0, **more):
    """The black desk lamp with a peach mouth, stretched by `scale`; `upright` stands the shade up from its
    lean by that much per metre of height. It carries no light of its own; only its foot casts a shadow."""
    out = desk_lamp(h, reach, shade, light=False, **more)
    peach = {"lamp-shade-in": mat("shade-inside-peach", (0, 0, 0), .8, emit=(1.0, .86, .73), emit_strength=1.0),
             "lamp-bulb": mat("lamp-bulb-peach", (0, 0, 0), .5, emit=(1.0, .95, .88), emit_strength=1.15),
             "lamp-gleam": mat("lamp-gleam-soft", (0, 0, 0), .5, emit=(.46, .41, .38), emit_strength=1.0)}
    bpy.context.view_layer.update()
    mouth, stem = h - shade * 2.1, -.045
    for o in out:
        name = o.name.split(".")[0]
        if name in peach:
            o.data.materials[0] = peach[name]
        if name == "lamp-shade-in":                       # kept well clear of the shade, or it glints through at the edges
            for v in o.data.vertices:
                k = 1 - .10 * min(1, max(0, v.co.z) / (shade * .2)); v.co.x *= k; v.co.y *= k
        o.data.transform(o.matrix_world); o.matrix_world = Matrix()
        if name in ("lamp-shade", "lamp-shade-in", "lamp-bulb", "lamp-arm", "lamp-sheen"):
            for v in o.data.vertices:
                v.co.x += upright * (v.co.z - mouth) * min(1, max(0, (v.co.x - stem) / (reach * .5)))
        o.data.transform(Matrix.Diagonal((*scale, 1)))
        o.visible_shadow = name.startswith("lamp-base")
    return out


def pendant_dome(r=0.15, drop=0.9, watts=30, eye=(0, -1), angle=142, aged=False, rose=0.0, soft=None):
    """An enamelled dome on a cord, white inside. Origin at the middle of its rim. `eye` = (x, y) says which way
    the painter stands, for the gloss; `angle` is the width of the light it throws; `aged` makes it worn
    steel; `rose` the radius of the plate that carries it, `drop` metres up; `soft` the edge of its pool, 0..1."""
    m = black_metal()
    dome = [(0, r * .98), (r * .10, r * .975), (r * .16, r * .95), (r * .36, r * .88), (r * .58, r * .74), (r * .76, r * .56), (r * .885, r * .36), (r * .96, r * .16), (r * .99, r * .05), (r, 0)]
    to = math.degrees(math.atan2(eye[1], eye[0]))
    if aged:
        lights, base = ((to - 38, 13, (.26, .23, .21), 0), (to + 45, 16, (.16, .145, .135), 0), (to - 84, 8, (.16, .145, .14), 0)), (.20, .18, .172)
    else:
        lights, base = ((to - 36, 7, (.050, .046, .046), 0), (to - 14, 5, (.040, .036, .032), 0), (to + 22, 10, (.045, .041, .040), 0), (to + 48, 4, (.090, .085, .090), 0),
                        (to + 82, 7, (.21, .20, .235), 0), (to - 82, 7, (.13, .125, .15), 0)), (.092, .085, .084)
    lights = tuple((round(a % 360, 1), *q) for a, *q in lights)
    out = [gloss_ring("pendant", dome, (0, 0, 0), lights, base, ((0, 1.1), (.5, 1), (.86, .95), (1, .75)), (0, 0, 0), 64),
           gloss_ring("pendant-rim", [(r + .0002, -.002), (r + .0022, .002), (r - .0008, .0065)], (0, 0, 0), ((to % 360, 80, (.10, .075, .06), 0),), (.13, .105, .095), rot=(0, 0, 0), seg=64),
           gloss_ring("pendant-cap", [(0, r * 1.32), (r * .08, r * 1.32), (r * .13, r * 1.20), (r * .13, r * .96)], (0, 0, 0), lights, base, rot=(0, 0, 0), seg=28),
           tag(tube("pendant-cord", [(0, 0, r * 1.3), (0, 0, drop)], .0040 if aged else .0035, m, 8, False), light="vertex")]
    if rose:
        out.append(gloss_ring("pendant-rose", [(0, -.030), (rose, -.028), (rose * 1.04, -.022), (rose * 1.04, 0)], (0, 0, drop), lights, base, rot=(0, 0, 0), seg=32))
    inn = lathe("pendant-in", [(q * (.985 - .07 * min(1, z / (r * .2))), z * .94 + .001) for q, z in dome[::-1]], (0, 0, 0),
                mat("pendant-white", (0, 0, 0), 0.8, emit=(.95, .835, .755), emit_strength=1.0), 64, inside=True)
    bulb = lathe("pendant-bulb", [(0, r * .02), (r * .18, r * .06), (r * .27, r * .24), (r * .2, r * .44), (0, r * .52)], (0, 0, 0), glow("pendant-bulb", (1, .95, .88), 1.5), 28)
    tag([inn, bulb], light="none")
    for o in out + [inn, bulb]:
        o.visible_shadow = o.visible_diffuse = False
    return out + [inn, bulb, spot("pendant-light", (0, 0, r * .10), (0, 0, -1), LAMP, watts, angle, soft if soft is not None else 0.35 if angle > 100 else .6, r * .5)]


def mug(r=0.042, h=0.118, material=None, eye=None):
    """A straight stoneware mug, handle toward +X. With `eye` its lip and sides catch the light."""
    m = material or mat("mug", (1, 1, 1), 0.42, image=tex.concrete((0.315, 0.29, 0.28), 44, 512, 0.10))
    t = .0045
    body = lathe("mug", [(0, 0), (r * .86, 0), (r * .95, .003), (r, .010), (r, h - .003), (r - t * .3, h), (r - t * .8, h), (r - t, h - .003), (r - t, .012), (0, .010)], (0, 0, 0), m, 44)
    tea = lathe("mug-drink", [(0, h * .86), (r - t, h * .86)], (0, 0, 0), mat("coffee", (0.10, 0.065, 0.05), 0.15), 32, rot=(0, 0, 0))
    if tea.data.polygons[0].normal.z < 0:
        tea.data.flip_normals()
    q = [(r - .002, 0, h * .83)] + [(r + .010 + .023 * math.cos(a), 0, h * (.535 + .305 * math.sin(a))) for a in np.linspace(1.45, -1.45, 11)] + [(r - .002, 0, h * .24)]
    if eye is None:
        handle = tube("mug-handle", q, .0058, m, 14, True, False, 8)
    else:
        handle = gloss_pipe("mug-handle", q, .0060, eye, ((0, (.30, .25, .23)), (.12, (.60, .50, .45)), (.32, (.33, .275, .25)), (.75, (.25, .212, .198)), (1, (.36, .30, .275))), (), 14, True)
    out = tag([body, tea] + ([handle] if eye is None else []), light="vertex") + ([] if eye is None else [handle])
    if eye is not None:
        to = math.degrees(math.atan2(eye[1], eye[0]))
        lights = ((round((to - 84) % 360, 1), 40, (.26, .20, .17), 0), (round((to + 84) % 360, 1), 40, (.22, .17, .15), 0))
        out.append(gloss_ring("mug-lip", [(r - .0002, h - .0022), (r + .0006, h - .0004), (r - .0012, h + .0008), (r - t, h - .0008)], (0, 0, 0), lights, (.56, .46, .41), rot=(0, 0, 0), seg=44))
        out.append(gloss_ring("mug-side", [(r + .0004, h * .10), (r + .0004, h * .97)], (0, 0, 0), ((round((to + 88) % 360, 1), 5, (.24, .20, .17), 0), (round((to - 88) % 360, 1), 5, (.14, .115, .10), 0), (round((to + 52) % 360, 1), 9, (.05, .04, .035), 0), (round((to - 45) % 360, 1), 7, (.05, .035, .03), 0)), (.292, .245, .226), ((0, .85), (.5, .98), (1, 1.05)), (0, 0, 0), 44))
    return out


@tex.cached
def drawn(w, h, base, marks, ppm=2200, seed=3, brushed=.0, up=True):
    """A picture w x h metres, drawn mark by mark in metres from its lower left corner. Colours are 0-255.
    marks: ("across", ((x, colour), ...)) shades from left to right, ("up", ((z, factor), ...)) darkens by
    height, ("line", points, width, colour, softness), ("poly", points, colour, softness)."""
    W, H = max(8, int(w * ppm)), max(8, int(h * ppm))
    a = np.empty((H, W, 3)); a[:] = np.asarray(base, float)
    xs = (np.arange(W) + .5) / W * w; zs = h - (np.arange(H) + .5) / H * h
    for kind, *q in marks:
        if kind == "across":
            c = np.stack([np.interp(xs, [p[0] for p in q[0]], [p[1][i] for p in q[0]]) for i in range(3)], 1)
            a = np.repeat(c[None], H, 0)
        elif kind == "up":
            a = a * np.interp(zs, [p[0] for p in q[0]], [p[1] for p in q[0]])[:, None, None]
        else:
            s = 3
            im = Image.new("L", (W * s, H * s)); d = ImageDraw.Draw(im)
            pts = [(x / w * W * s, (1 - z / h) * H * s) for x, z in q[0]]
            if kind == "line":
                _, wide, color, soft = q; d.line(pts, fill=255, width=max(1, int(wide * ppm * s)), joint="curve")
            else:
                _, color, soft = q; d.polygon(pts, fill=255)
            im = im.resize((W, H), Image.BOX)
            if soft:
                im = im.filter(ImageFilter.GaussianBlur(soft * ppm))
            k = np.asarray(im, float)[..., None] / 255
            a = a * (1 - k) + np.asarray(color, float) * k
    if brushed:
        n = tex.noise(H, W, 3, max(4, W // 5), seed) if up else tex.noise(H, W, max(4, H // 4), 3, seed)
        a = a * (1 + (n - .5) * brushed)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGB")


def plate(name, corners, image, eye, outline=None):
    """A flat piece that carries its picture as it is, facing `eye`. Corners: lower left, lower right, upper
    right, upper left. `outline` = [(u, v)] cuts it to a shape."""
    a, b, c, d = (np.array(p, float) for p in corners)
    at = lambda u, v: (a * (1 - u) + b * u) * (1 - v) + (d * (1 - u) + c * u) * v
    if outline:
        uv, f = list(outline), [tuple(range(len(outline)))]
    else:
        g = np.linspace(0, 1, 5)
        uv = [(u, v) for v in g for u in g]; f = [(j * 5 + i, j * 5 + i + 1, j * 5 + i + 6, j * 5 + i + 5) for j in range(4) for i in range(4)]
    o = mesh_obj(name, [at(u, v) for u, v in uv], f, mat(f"plate-{name}-{abs(hash(image)) % 99999}", (0, 0, 0), .4, image=image, emit="image", emit_strength=1.0), uv)
    p = o.data.polygons[0]
    if p.normal.dot(Vector(eye) - p.center) < 0:
        o.data.flip_normals()
    return tag(o, light="none")


def espresso(eye):
    """A semi-automatic coffee machine: slanted steel fascia, black flank with a steam knob, chrome group,
    long-handled portafilter, bent steam wand, drip tray. Front toward -Y, x -.10 to .168, on z=0. All its
    metal is painted, with the reflections laid out for someone at `eye`."""
    x0, x1, y0, y1, h = -.100, .168, -.143, .134, .381
    pale = lambda k, c=(170, 144, 126): tuple(round(min(1, q / 255 * k * 1.35), 3) for q in c)
    edge = lambda name, pts, k, along=(), r=.0022, c=(218, 184, 162): gloss_pipe(name, pts, r, eye, ((0, pale(k * .7, c)), (.4, pale(k, c)), (1, pale(k * .6, c))), along, 6)
    dark = mat("machine-black", (0.088, 0.080, 0.083), 0.40, 0.2)
    out = [box("m-core", (x1 - x0 - .008, y1 + .028, h - .012), ((x0 + x1) / 2, (y1 - .032) / 2, .006), dark, .006, base=True),
           box("m-core", (x1 - x0 - .030, .10, .100), ((x0 + x1) / 2 + .004, -.070, .2755), dark, .004, base=True),
           box("m-core", (x1 - x0 - .008, y1 - y0 - .030, .040), ((x0 + x1) / 2, (y0 + y1) / 2 + .010, .006), dark, .004, base=True),
           box("m-top", (x1 - x0 - .024, y1 - y0 - .030, .006), ((x0 + x1) / 2 + .006, (y0 + y1) / 2 + .012, h - .0075), dark, .002, base=True)]
    for x in (x0 + .03, x1 - .025):
        for y in (y0 + .03, y1 - .03):
            out.append(lathe("m-foot", [(0, 0), (.012, 0), (.012, .008), (0, .008)], (x, y, 0), dark, 16))
    # the flank: head, column and tray in one black sheet
    w = y1 + .146
    s = lambda y, z: (y + .146, z)
    flank = drawn(w, h, (26, 25, 30), (
        ("poly", (s(-.15, .27), s(.082, .27), s(.082, .39), s(-.15, .39)), (26, 26, 30), 0),
        ("poly", (s(-.15, .345), s(.134, .345), s(.134, .39), s(-.15, .39)), (42, 39, 42), .010),
        ("poly", (s(.016, .052), s(.082, .052), s(.082, .274), s(.016, .274)), (34, 33, 36), .003),
        ("poly", (s(.014, .052), s(.026, .052), s(.026, .274), s(.014, .274)), (47, 43, 47), .003),
        ("poly", (s(.0825, 0), s(.140, 0), s(.140, .39), s(.0825, .39)), (20, 20, 25), .0008),
        ("poly", (s(-.130, 0), s(-.080, 0), s(-.080, .054), s(-.130, .054)), (46, 43, 45), .008),
        ("line", (s(-.146, .2745), s(.082, .2745)), .0014, (46, 43, 45), .0003), ("line", (s(-.146, .277), s(.082, .277)), .0012, (17, 16, 20), .0003),
        ("line", (s(.014, .0535), s(.134, .0535)), .0014, (50, 48, 53), .0003), ("line", (s(.012, 0), s(.012, .05)), .0012, (15, 15, 18), 0),
        ("line", (s(.0826, 0), s(.0826, .39)), .0014, (12, 12, 15), 0), ("line", (s(.0846, .05), s(.0846, .37)), .0010, (40, 39, 45), 0),
        ("poly", (s(-.10, .283), s(-.02, .283), s(.03, .372), s(-.05, .372)), (39, 36, 38), .012), ("poly", (s(.100, .02), s(.118, .02), s(.118, .36), s(.100, .36)), (33, 32, 40), .006),
        ("line", (s(-.140, .3705), s(.126, .3705)), .0016, (88, 78, 73), .0004), ("line", (s(-.140, .283), s(-.130, .371)), .0016, (96, 84, 76), .0004)), seed=5)
    shape = [s(*q) for q in ((-.146, .279), (-.146, .2745), (.016, .2745), (.016, .052), (-.126, .052), (-.126, .005), (.128, .005), (y1, .012), (y1, .352), (.128, .370), (.112, h), (-.112, h), (-.129, .377))]
    out.append(plate("m-flank", [(x1, -.146, 0), (x1, y1, 0), (x1, y1, h), (x1, -.146, h)], flank, eye, [(a / w, b / h) for a, b in shape]))
    # fascia: brushed steel, darker toward its right, one bright upright band near the corner
    w = x1 - x0
    glyph = ()
    for gx, kind in ((.152, 0), (.171, 1), (.190, 2)):
        ring = tuple((gx + .0062 * math.cos(a), .054 + .0072 * math.sin(a)) for a in np.linspace(.6 + kind, 5.4 + kind, 12))
        glyph += (("line", ring, .0015, (150, 134, 122), .0002), ("line", ((gx, .052), (gx + .002, .057)), .0010, (140, 125, 114), .0002), ("line", ((gx - .002, .036), (gx + .002, .036)), .0013, (165, 148, 135), .0002))
    glyph += (("line", ((.046, .050), (.050, .054), (.046, .058), (.042, .054), (.046, .050)), .0016, (180, 162, 148), .0002), ("line", ((.045, .036), (.047, .036)), .0020, (170, 152, 138), 0))
    fascia = drawn(w, .100, (62, 54, 50), (("across", ((0, (76, 65, 58)), (.012, (64, 55, 50)), (.09, (61, 54, 49)), (.13, (55, 49, 45)), (.215, (54, 49, 46)), (.228, (66, 58, 55)), (.233, (34, 32, 32)), (.243, (40, 38, 38)), (.246, (62, 55, 52)), (w, (40, 38, 38)))),
                                           ("up", ((0, .92), (.08, 1.0), (.094, 1.3), (.1, 1.9)))) + glyph, brushed=.10)
    out.append(plate("m-fascia", [(-.098, -.146, .280), (x1, -.146, .280), (x1, -.129, .377), (-.079, -.129, .377)], fascia, eye))
    # chrome lip under it, full of broken reflections, turning the corner
    chrome = drawn(.25, .030, (60, 54, 50), (("across", ((0, (96, 84, 75)), (.02, (74, 65, 60)), (.055, (86, 74, 68)), (.09, (96, 82, 74)), (.12, (84, 74, 69)), (.145, (66, 60, 56)), (.155, (31, 28, 29)), (.18, (54, 47, 44)), (.21, (70, 61, 58)), (.225, (56, 52, 51)), (.25, (24, 21, 21)))),
                                             ("poly", ((.075, .012), (.19, .012), (.19, .030), (.07, .030)), (30, 28, 28), .001), ("line", ((0, .0015), (.25, .0015)), .002, (84, 74, 68), .0004), ("line", ((0, .0286), (.25, .0286)), .0016, (20, 18, 18), 0)))
    out.append(plate("m-lip", [(-.086, -.130, .2545), (.128, -.130, .2545), (x1, -.146, .280), (-.098, -.146, .280)], chrome, eye))
    under = drawn(.16, .02, (24, 21, 22), (("up", ((0, .8), (.02, 1.1))),))
    out.append(plate("m-lip-side", [(.128, -.130, .2545), (.150, .010, .2545), (x1, .016, .2745), (x1, -.146, .2745)], under, eye))
    # the sheet behind the cups, and the bright cheek between it and the flank
    w = .262
    back = drawn(w, .206, (60, 52, 48), (("across", ((0, (84, 73, 67)), (.004, (62, 53, 49)), (.024, (80, 69, 63)), (.05, (71, 61, 56)), (.075, (74, 62, 57)), (.105, (60, 51, 47)), (.125, (52, 45, 42)), (.150, (46, 41, 39)), (.185, (39, 37, 36)), (.225, (44, 39, 37)), (.25, (40, 36, 34)), (w, (30, 27, 27)))),
                                         ("up", ((0, 1.12), (.07, 1.02), (.16, .86), (.206, .60))),
                                         ("poly", tuple((.155 + .085 * math.cos(a), .004 + .020 * math.sin(a)) for a in np.linspace(0, math.pi, 24)), (46, 41, 38), .0016),
                                         ("line", tuple((.155 + .085 * math.cos(a), .004 + .020 * math.sin(a)) for a in np.linspace(0, math.pi, 24)), .0010, (70, 62, 57), .0004)), brushed=.16)
    out.append(plate("m-splash", [(-.104, -.035, .054), (.1665, -.035, .054), (.1665, -.035, .260), (-.104, -.035, .260)], back, eye))
    cheek = drawn(.050, .206, (40, 36, 36), (("across", ((0, (28, 25, 25)), (.012, (34, 30, 30)), (.017, (104, 89, 83)), (.026, (70, 61, 58)), (.038, (50, 45, 46)), (.045, (88, 78, 75)), (.05, (36, 34, 38)))), ("up", ((0, 1.1), (.12, 1), (.206, .75)))))
    out.append(plate("m-cheek", [(.1665, -.034, .054), (x1, .016, .054), (x1, .016, .262), (.1665, -.034, .260)], cheek, eye))
    # tray
    w = x1 - x0
    front = drawn(w, .046, (46, 41, 38), (("across", ((0, (60, 52, 48)), (.10, (45, 41, 38)), (w, (42, 38, 36)))),
                                          ("up", ((0, .35), (.004, .62), (.02, .9), (.042, 1.0), (.046, 1.25)))) +
                  tuple(("line", ((.105 + i * .0065, .030), (.108 + i * .0065, .030)), .0050, (100, 89, 82), .0003) for i in range(7)))
    cut = drawn(.036, .046, (90, 78, 72), (("across", ((0, (60, 50, 44)), (.006, (128, 110, 100)), (.016, (116, 99, 89)), (.021, (62, 54, 51)), (.028, (98, 85, 80)), (.036, (56, 51, 51)))), ("up", ((0, .35), (.004, .60), (.02, .85), (.042, 1.0), (.046, 1.4)))))
    out.append(plate("m-tray", [(x0, y0, .005), (.137, y0, .005), (.137, y0, .051), (x0, y0, .051)], front, eye))
    out.append(plate("m-tray-corner", [(.137, y0, .005), (x1, -.126, .005), (x1, -.126, .051), (.137, y0, .051)], cut, eye))
    r = np.random.default_rng(4)
    slots = tuple(("line", ((.02 + .0145 * i + r.uniform(-.001, .001), .018 + .024 * j), (.028 + .0145 * i, .018 + .024 * j)), .0050, (30, 27, 26), .0004) for i in range(16) for j in range(3))
    grille = drawn(w, .108, (62, 55, 50), (("across", ((0, (66, 58, 53)), (.12, (56, 49, 45)), (.19, (44, 39, 36)), (w, (48, 42, 39)))),) + slots + (("line", ((0, .004), (w, .004)), .006, (72, 63, 58), .001),))
    out.append(plate("m-grille", [(x0, y0, .0515), (x1, y0, .0515), (x1, -.035, .0535), (x0, -.035, .0535)], grille, eye, [(0, 0), (.885, 0), (1, .157), (1, 1), (0, 1)]))
    # bright arrises
    out += [edge("m-edge", [(-.080, -.128, .379), (.166, -.128, .379)], 1.0, ((0, .62), (.25, .85), (.7, 1), (1, .95)), .0036),
            edge("m-edge", [(x1 - .001, -.122, .3805), (x1 - .001, .110, .3805)], .78, ((0, 1.1), (.5, .9), (1, .75)), .0028, (163, 146, 140)),
            edge("m-edge", [(x1 - .001, .110, .3805), (x1 - .001, .128, .370), (x1 - .001, y1 - .001, .352), (x1 - .001, y1, .200), (x1 - .001, y1, .012)], .62, ((0, 1.1), (.10, 1.3), (.3, .7), (.5, .45), (1, .8)), .0022, (150, 148, 165)),
            edge("m-edge", [(-.098, -.146, .280), (-.079, -.129, .377)], .85, ((0, 1), (1, .8)), .0024), edge("m-edge", [(-.093, -.1465, .280), (-.0745, -.1295, .377)], .50, (), .0012),
            edge("m-edge", [(x1, -.146, .280), (x1, -.129, .377)], .44, ((0, .8), (1, 1.2)), .0018), edge("m-edge", [(-.098, -.146, .280), (x1, -.146, .280)], .34, (), .0013),
            edge("m-edge", [(x0, y0, .052), (.137, y0, .052), (x1, -.126, .052)], .60, ((0, .7), (.7, .85), (.86, 2.0), (1, 1.3)), .0026), edge("m-edge", [(x1, -.126, .052), (x1, .012, .053)], .55, ((0, 1.1), (1, .7)), .0022),
            edge("m-edge", [(-.104, -.036, .054), (-.104, -.036, .257)], .62, (), .0018), edge("m-edge", [(-.104, -.037, .055), (.166, -.037, .055)], .48, (), .0015)]
    # lids
    for a, b, c, d, z in ((-.066, .060, -.095, .02, .394), (.068, .150, -.096, .046, .402)):
        out.append(box("m-lid", (b - a, d - c, z - h + .004), ((a + b) / 2, (c + d) / 2, h - .004), dark, .003, base=True))
        out += [edge("m-lid-edge", [(a, c, z), (b, c, z)], .85, (), .0019), edge("m-lid-edge", [(b, c, z), (b, d, z)], .75, (), .0019)]
    # dial and steam knob: black caps in a bright ring
    ring = ((200, 50, (.50, .45, .40), 0), (330, 40, (.24, .22, .20), 0), (90, 40, (.28, .25, .23), 0))
    for name, at, rot, r, dep in (("m-dial", (.010, -.1385, .3265), (80, 0, 0), .0270, .020), ("m-knob", (x1, -.082, .327), (0, 90, 0), .0190, .020)):
        out.append(gloss_ring(name, [(r * 1.16, 0), (r * 1.10, .003), (r, .003), (r, dep), (r * .97, dep + .001)], at, ((300, 26, (.12, .11, .115), 0),), (.075, .070, .072), rot=rot, seg=40))
        out.append(gloss_ring(name + "-ring", [(r * .985, dep - .0005), (r * .965, dep + .0018), (r * .86, dep + .0014)], at, ring, (.20, .18, .165), rot=rot, seg=40))
        out.append(gloss_ring(name + "-face", [(r * .87, dep + .001), (r * .3, dep + .0012), (0, dep + .0012)], at, ((60, 60, (.05, .045, .045), 0),), (.085, .080, .082), rot=rot, seg=32))
    # group, basket, spout
    to = math.degrees(math.atan2(eye[1], eye[0])) % 360
    bars = tuple(((to + math.degrees(math.asin(max(-1, min(1, u)))) + (-14 if u == -1 else 0)) % 360, sp, (q, q * .92, q * .88), 0) for u, sp, q in ((-1, 8, .46), (-.5, 6, .34), (0, 4, .38), (.57, 6, .46), (1, 9, .18)))
    out += [gloss_ring("m-group", [(.046, .026), (.046, .002), (.044, 0)], (.020, -.105, .229), bars, (.085, .078, .078), ((0, 1), (.9, .9), (1, 1.4)), (0, 0, 0), 48),
            gloss_ring("m-collar", [(.047, .004), (.047, 0), (.044, -.002)], (.020, -.105, .226), ((to, 60, (.18, .16, .15), 0),), (.10, .095, .095), rot=(0, 0, 0), seg=48),
            gloss_ring("m-basket", [(.024, .026), (.0235, .004), (.020, 0)], (.020, -.100, .200), bars, (.13, .12, .115), rot=(0, 0, 0), seg=36)]
    black = ((0, (.075, .07, .075)), (.18, (.20, .185, .175)), (.34, (.11, .105, .105)), (.55, (.066, .070, .086)), (.85, (.062, .064, .080)), (1, (.10, .10, .11)))
    out += [gloss_pipe("m-neck", [(.020, -.140, .2165), (.020, -.170, .2160)], .0085, eye, STEEL_DARK, (), 14),
            gloss_pipe("m-handle", [(.020, -.163, .2160), (.020, -.180, .2155)], .0145, eye, black, (), 18), gloss_pipe("m-handle", [(.020, -.178, .2155), (.020, -.281, .2095)], .0185, eye, black, ((0, .8), (.6, 1), (1, 1.15)), 20),
            gloss_ring("m-handle-cap", [(.0192, 0), (.0196, .003), (.0165, .0042), (.0155, .003), (0, .003)], (.020, -.280, .2095), ((120, 50, (.42, .38, .34), 0), (300, 60, (.20, .18, .17), 0)), (.24, .215, .20), ((0, 1.2), (.45, 1.3), (.6, .75), (1, 1)), (93, 0, 0), 32)]
    # steam wand: down, out to the side, down again into a steel sleeve
    tubey = ((0, (.05, .047, .055)), (.25, (.30, .275, .265)), (.45, (.13, .122, .125)), (1, (.06, .057, .065)))
    out += [gloss_pipe("m-wand", [(.120, -.086, .258), (.120, -.086, .234), (.124, -.086, .224), (.134, -.086, .218), (.158, -.086, .213), (.169, -.086, .207), (.174, -.086, .196), (.174, -.086, .182)], .0062, eye, tubey, (), 14, True),
            gloss_pipe("m-sleeve", [(.174, -.087, .184), (.168, -.088, .078)], .0078, eye, ((0, (.09, .083, .085)), (.22, (.42, .38, .36)), (.40, (.30, .27, .255)), (.55, (.12, .11, .11)), (1, (.085, .08, .085))), ((0, .9), (.5, 1), (1, 1.1)), 16),
            gloss_ring("m-tip", [(0, -.003), (.0055, -.002), (.0078, .003)], (.168, -.088, .077), (), (.07, .066, .07), rot=(0, 0, 0), seg=20)]
    return out


@tex.cached
def seat_light(size=512):
    """The top of a leather stool as the painter saw it: in shade, with one wedge of lamplight across it."""
    y, x = np.mgrid[0:size, 0:size]; a = (x + .5) / size * 2 - 1; b = 1 - (y + .5) / size * 2
    n = tex.fbm(size, size, 3, 9, 4, 5) - .5; fine = tex.noise(size, size, 60, 5, 6) - .5
    line = np.interp(a, (-1, -.64, -.44, -.1, .28, .84, 1), (-1.6, -.80, -.06, .34, .56, .80, .85)) + n * .06      # the lit side lies below this
    lit = np.clip((line - b) / .10 + .5, 0, 1) * np.clip((a + .70) / .08, 0, 1)
    hot = np.exp(-(((a + .24) / .34) ** 2 + ((b + .56) / .17) ** 2))
    c = np.array((23, 22.5, 25.))[None, None] * (1 + fine * .25 + np.clip(a, 0, 1) * .15)[..., None]
    warm = np.array((60, 50, 47.))[None, None] * (1 + fine * .22 + n * .5)[..., None] + hot[..., None] * np.array((52, 38, 31))
    rim = np.clip((np.hypot(a, b) - .88) / .12, 0, 1)[..., None]
    c = c * (1 - lit[..., None]) + warm * lit[..., None]
    return c * (1 - rim * .45) / 255


def stool(r=0.184, h=0.732, seat=0.072, eye=(0, -1)):
    """A round leather bar stool on four splayed legs, its light painted for someone at `eye` (x, y)."""
    to = math.degrees(math.atan2(eye[1], eye[0])); z0 = h - seat
    lights = tuple((round((to + a) % 360, 1), sp, c, 0) for a, sp, c in ((-22, 26, (.034, .027, .025)), (8, 30, (.030, .023, .022)), (78, 7, (.05, .046, .06)), (-80, 7, (.034, .029, .037))))
    out = [gloss_ring("stool-side", [(r * .93, z0), (r * .99, z0 + .006), (r, z0 + .016), (r, h - .034), (r * .996, h - .027)], (0, 0, 0), lights, (.080, .069, .070), ((0, .5), (.12, .85), (.8, 1.0), (1, .95)), (0, 0, 0), 72),
           gloss_ring("stool-seam", [(r * .996, h - .0275), (r * 1.006, h - .0245), (r * .992, h - .0215)], (0, 0, 0), ((round((to - 14) % 360, 1), 34, (.10, .082, .074), 0), (round((to + 50) % 360, 1), 30, (.08, .07, .075), 0)), (.052, .048, .052), rot=(0, 0, 0), seg=72)]
    top = lathe("stool-top", [(r * .993, h - .0225), (r * .978, h - .0150), (r * .935, h - .0085), (r * .85, h - .0040), (r * .68, h - .0012), (r * .35, h), (0, h)], (0, 0, 0), mat("stool-top", (0, 0, 0), .5, image=seat_light(), emit="image", emit_strength=1.0, double=True), 64, 60)
    f = -np.array(eye[:2], float); f /= np.linalg.norm(f); right = (f[1], -f[0])
    uv = top.data.uv_layers["UVMap"].data
    for l in top.data.loops:
        p = top.data.vertices[l.vertex_index].co
        uv[l.index].uv = (.5 + .49 * (p.x * right[0] + p.y * right[1]) / r, .5 + .49 * (p.x * f[0] + p.y * f[1]) / r)
    out.append(tag(top, light="none"))
    legs = ((0, (.036, .036, .048)), (.55, (.040, .040, .050)), (.68, (.115, .108, .122)), (.80, (.050, .050, .062)), (1, (.036, .036, .046)))
    look = (eye[0] * 9, eye[1] * 9, 1.2)
    for i in range(4):
        a = math.radians(to) + i * math.pi / 2 + .10
        c, s = math.cos(a), math.sin(a)
        out.append(gloss_pipe("stool-leg", [(c * r * .80, s * r * .80, z0 + .002), (c * r * 1.02, s * r * 1.02, 0)], .0165, look, legs, (), 12))
    k = .30; q = r * (1.02 + (.80 - 1.02) * k / z0)
    out.append(gloss_ring("stool-ring", [(q - .007, k), (q, k + .008), (q + .007, k), (q, k - .008), (q - .007, k)], (0, 0, 0), ((round(to % 360, 1), 60, (.05, .048, .06), 0),), (.06, .058, .070), rot=(0, 0, 0), seg=48))
    return out


def hob(w=0.92, d=0.52, eye=(0, -3, 1)):
    """A five-burner gas cooktop let into a bench; origin at its middle, on the bench. Separate cast trivets
    over burner caps, with small glints on the edges that face the painter."""
    plate = mat("hob-glass", (0.040, 0.037, 0.038), 0.6)
    iron = mat("hob-iron", (0.060, 0.056, 0.056), 0.6); cap = mat("hob-cap", (0.17, 0.155, 0.150), 0.45, 0.1)
    glint = catch("hob-glint", (.46, .41, .38)); dull = catch("hob-edge", (.27, .24, .23))
    r = np.random.default_rng(8)
    out = [box("hob-plate", (w, d, .010), (0, 0, .001), plate, .003, base=True)]
    small = [box("hob-lip", (w, .003, .002), (0, -d / 2 - .0005, .0095), dull, 0, base=True)]
    spots = ((-w * .335, d * .22, .040), (-w * .335, -d * .20, .034), (0, .02, .056), (w * .335, d * .22, .034), (w * .335, -d * .20, .044))
    for x, y, q in spots:
        small += [lathe("hob-ring", [(q * 1.02, 0), (q * 1.36, 0), (q * 1.3, .006), (q * 1.02, .007)], (x, y, .011), cap, 28),
                  lathe("hob-burner", [(0, 0), (q, 0), (q * 1.02, .010), (q * .84, .016), (q * .80, .023), (0, .025)], (x, y, .011), iron, 28),
                  tube("hob-shine", [(x + q * .82 * math.cos(a), y + q * .82 * math.sin(a), .0345) for a in np.linspace(math.radians(195), math.radians(300), 9)], .0024, glint, 5)]
    z = .034
    for x, y, q in spots:                                  # one trivet to a burner: a frame on feet and fingers reaching in
        gw, gd = (w * .285, d * .40) if q < .05 else (w * .27, d * .62)
        for s in (-1, 1):
            small += [box("hob-bar", (gw, .010, .013), (x, y + s * gd / 2, z), iron, .002), box("hob-bar", (.010, gd, .013), (x + s * gw / 2, y, z), iron, .002),
                      box("hob-finger", (gw * .30, .009, .015), (x + s * gw * .34, y, z + .003), iron, .002), box("hob-finger", (.009, gd * .30, .015), (x, y + s * gd * .34, z + .003), iron, .002)]
            for t in (-1, 1):
                small.append(box("hob-foot", (.015, .015, z - .008), (x + s * gw / 2, y + t * gd / 2, .010), iron, .002, base=True))
                if r.random() < .7:
                    small.append(box("hob-spark", (r.uniform(.012, .030), .004, .0065), (x + s * gw / 2 + r.uniform(-.02, .02), y + t * gd / 2 - .006, z + r.uniform(.0, .006)), glint, 0))
        small += [box("hob-spark", (gw * r.uniform(.3, .7), .003, .0034), (x + r.uniform(-.05, .05), y - gd / 2 - .0055, z + .0065), dull, 0), box("hob-spark", (r.uniform(.012, .03), .004, .006), (x + r.uniform(-.06, .06), y - gd * .2, z + .010), glint, 0)]
    for i in range(5):
        small.append(lathe("hob-knob", [(0, 0), (.017, 0), (.016, .020), (0, .022)], ((i - 2) * .060, -d / 2 + .040, .011), iron, 20))
        small.append(box("hob-spark", (.013, .003, .006), ((i - 2) * .060 - .004, -d / 2 + .023, .026), glint, 0))
    lines = [o for o in small if o.data.materials[0] in (glint, dull)]
    return out + tag([o for o in small if o not in lines], light="vertex") + tag(lines, light="none")


def seen_from(eye, at, turn=0.0):
    """Where the eye is for a thing built at the origin and then moved to `at` and turned `turn` degrees."""
    d = np.asarray(eye, float) - np.asarray(at, float); a = math.radians(-turn)
    return (d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2])


def shoulder_jar(r, h, toward):
    """A clear jar with round shoulders and a short neck, drawn mostly by its outline as seen from `toward` (x, y)."""
    shape = [(.88, 0), (.97, .02), (1, .07), (1, .62), (.985, .69), (.93, .755), (.80, .81), (.64, .85), (.57, .885), (.555, .93), (.59, .965), (.62, .985), (.61, 1)]
    g = lathe("jar", [(0, 0)] + [(q * r, z * h) for q, z in shape], (0, 0, 0), mat("clear-glass", (0.8, 0.82, 0.88), 0.06, alpha=0.16, fx="glass", double=True), 40)
    g.visible_shadow = g.visible_diffuse = False
    tag(g, light="none", fx="glass")
    a = math.atan2(toward[1], toward[0]) + math.pi / 2; m, dim = catch("jar-line", (.60, .54, .52)), catch("jar-dim", (.32, .285, .28))
    side = lambda s, k, z0, z1, mm, t: tube("jar-side", [(s * q * k * r * math.cos(a), s * q * k * r * math.sin(a), z * h) for q, z in shape if z0 <= z <= z1], t, mm, 5)
    ring = lambda q, z, mm, t: tube("jar-ring", [(q * r * math.cos(v), q * r * math.sin(v), z * h) for v in np.linspace(0, 2 * math.pi, 41)[:-1]], t, mm, 5, cyclic=True, res=2)
    lines = [side(s, 1, 0, 1, m, .0016) for s in (-1, 1)] + [side(-1, .90, .05, .70, dim, .0009), side(1, .88, .05, .62, dim, .0009), ring(.62, .985, m, .0011), ring(.57, .90, dim, .0008), ring(.90, .012, dim, .0010)]
    return [g] + tag(lines, light="none")


def gooseneck(h=0.42, reach=0.21, eye=(0, -3, 1), side=1):
    """A tall black kitchen tap that arches toward +X, its lever on a side arm toward -Y (+Y with `side` -1), for someone
    at `eye`.
    Origin at its foot."""
    r = reach / 2
    black = ((0, (.10, .096, .115)), (.14, (.13, .125, .14)), (.30, (.205, .20, .215)), (.42, (.12, .115, .12)), (.75, (.095, .092, .11)), (1, (.15, .145, .175)))
    neck = [(0, 0, z) for z in np.linspace(.10, h - r, 9)] + [(r - r * math.cos(a), 0, h - r + r * math.sin(a)) for a in np.linspace(.12, math.pi - .30, 25)]
    ex, ez = neck[-1][0], neck[-1][2]
    neck.append((ex + .008, 0, ez - .03))
    lit = ((0, (.12, .115, .125)), (.3, (.42, .40, .40)), (.5, (.17, .16, .165)), (1, (.10, .097, .11)))
    return [gloss_pipe("tap-neck", neck, .0125, eye, black, (), 14), gloss_pipe("tap-body", [(0, 0, 0), (0, 0, .125)], .0205, eye, black, (), 18),
            gloss_pipe("tap-foot", [(0, 0, 0), (0, 0, .006)], .027, eye, black, (), 20), gloss_pipe("tap-collar", [(0, 0, .123), (0, 0, .129)], .0215, eye, lit, (), 18),
            gloss_pipe("tap-head", [(ex + .007, 0, ez - .020), (ex + .013, 0, ez - .060), (ex + .018, 0, ez - .100)], .0170, eye, black, (), 16),
            gloss_pipe("tap-side", [(0, -.010 * side, .088), (0, -.078 * side, .088)], .0155, eye, lit, (), 16), gloss_ring("tap-side-end", [(.0155, 0), (.012, .001), (0, .001)], (0, -.078 * side, .088), (), (.15, .145, .16), rot=(90 * side, 0, 0), seg=20),
            gloss_pipe("tap-lever", [(0, -.066 * side, .100), (0, -.074 * side, .165)], .0036, eye, black, (), 8)]


def cutting_board(w=0.20, h=0.32, t=0.018):
    """A paddle board standing up, facing -Y, handle on top."""
    r = .022
    pts = []
    def arc(cx, cz, rr, a0, a1, n=6):
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n); pts.append((cx + rr * math.cos(a), cz + rr * math.sin(a)))
    x = w / 2; hh = h * .74; n = .026
    arc(-x + r, r, r, 180, 270); arc(x - r, r, r, 270, 360); arc(x - r, hh - r, r, 0, 90)
    pts += [(n + .012, hh), (n, hh + .010)]
    arc(0, h - n, n, 0, 180, 10)
    pts += [(-n, hh + .010), (-n - .012, hh)]
    arc(-x + r, hh - r, r, 90, 180)
    k = len(pts)
    v = [(a, -t / 2, b) for a, b in pts] + [(a, t / 2, b) for a, b in pts]
    f = [tuple(range(k)), tuple(range(2 * k - 1, k - 1, -1))] + [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
    o = mesh_obj("board", v, f, mat("board", (1, 1, 1), 0.6, image=tex.wood((0.47, 0.370, 0.310), 0.62, 48, 1024, 7)))
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=.003, segments=2, profile=.5, affect="EDGES"); bm.to_mesh(o.data); bm.free()
    smooth_angle(o, 40); box_uv(o, 1.6)
    hole = lathe("board-hole", [(0, 0), (.008, 0)], (0, -t / 2 - .0008, h - n), mat("board-hole", (0.10, 0.07, 0.05), 0.9), 16, rot=(90, 0, 0))
    return [o, hole]


def utensils(r=0.064, h=0.158, eye=(0, -3, 1)):
    """A straight wooden crock holding a balloon whisk and a flat black spatula."""
    wood = mat("crock", (1, 1, 1), 0.55, image=tex.wood((0.52, 0.425, 0.365), 0.74, 49, 512, 5))
    out = [lathe("crock", [(0, 0), (r * .97, 0), (r, .004), (r, h * .86), (r, h - .003), (r * .97, h), (r * .88, h), (r * .88, h * .3), (0, h * .3)], (0, 0, 0), wood, 40)]
    dark = ((0, (.10, .09, .095)), (.3, (.30, .27, .26)), (.5, (.13, .12, .125)), (1, (.10, .095, .10)))
    kit = []
    for a in np.linspace(0, math.pi, 4)[:-1]:               # the whisk's wires, leaning right
        side = np.array((math.cos(a), math.sin(a) * .8, 0)); up = np.array((.42, 0, .90)); foot = np.array((.004, 0, h - .012))
        loop = [foot + up * (.125 * (1 - math.cos(t)) / 2) + side * (.030 * math.sin(t) * (1 - .35 * math.cos(t))) for t in np.linspace(.12, 2 * math.pi - .12, 17)]
        kit.append(gloss_pipe("whisk", loop, .0030, eye, dark, (), 6))
    kit.append(gloss_pipe("whisk-grip", [(-.03, 0, h * .4), (.006, 0, h + .004)], .0065, eye, dark, (), 8))
    k = drawn(.026, .080, (52, 47, 46), (("across", ((0, (24, 22, 24)), (.006, (70, 60, 56)), (.013, (44, 40, 40)), (.026, (26, 25, 27)))),))
    kit.append(plate("spatula", [(-.050, -.01, h - .02), (-.030, -.01, h - .02), (-.034, -.012, h + .068), (-.058, -.012, h + .060)], k, eye))
    return tag(out, light="vertex") + kit


def range_hood(w=0.997, d=0.457, lip=0.092, body=0.85, neck=(0.42, 0.36), m=None, hollow=4.2):
    """A flared canopy hood against a wall at y=0, facing -Y; origin under the middle of its back edge. `hollow`: how upright
    the neck stays before it sweeps out."""
    from kw3d.fixtures import loft
    m = m or mat("hood", (0.138, 0.136, 0.140), 0.45, 0.25)
    band = mat("hood-band", (0.185, 0.180, 0.188), 0.35, 0.35)
    out = [box("hood-lip", (w, d, lip), (0, -d / 2, 0), band, .004, base=True)]
    line = lambda pts, k: tag(tube("hood-edge", pts, .0016, catch(f"hood-edge-{k}", (.27 * k, .262 * k, .285 * k)), 5, False), light="none")
    x, y = w / 2, -d - .001
    out += [line([(-x, y, lip), (x, y, lip)], 1.0), line([(-x, y, .001), (x, y, .001)], .8), line([(-x, y, 0), (-x, y, lip)], 1.1), line([(x, y, 0), (x, y, lip)], .8), line([(-x, y, lip), (-x, 0, lip)], .6)]
    rings = []
    for i in range(17):
        t = i / 16
        k = (1 - t) ** hollow
        ww = neck[0] + (w - .02 - neck[0]) * k; dd = neck[1] + (d - .02 - neck[1]) * k
        z = lip + body * t
        c = .004
        rings.append(np.array([(-ww / 2 + c, -dd, z), (ww / 2 - c, -dd, z), (ww / 2, -dd + c, z), (ww / 2, 0, z), (-ww / 2, 0, z), (-ww / 2, -dd + c, z)]))
    out.append(loft("hood-body", rings, m, False, True, 35))
    out += [tag(tube("hood-edge", [tuple(q[i] + np.array([sx * .001, -.001, 0])) for q in rings[1:]], .0014, catch(f"hood-corner-{i}", tone), 5, False), light="none") for i, sx, tone in ((0, -1, (.150, .146, .158)), (1, 1, (.17, .165, .182)))]
    bottom = drawn(w - .02, d - .02, (46, 42, 41), (("across", ((0, (39, 36, 37)), (.12, (44, 39, 37)), (.28, (58, 50, 49)), (.44, (88, 76, 70)), (.60, (80, 68, 63)), (.70, (62, 53, 51)), (.86, (50, 44, 42)), (w, (42, 40, 44)))),
             ("line", ((.10, .10), (.44, .10), (.44, .34), (.10, .34), (.10, .10)), .004, (30, 27, 28), .0006), ("line", ((.54, .10), (.88, .10), (.88, .34), (.54, .34), (.54, .10)), .004, (30, 27, 28), .0006)), ppm=700)
    z = -.0006
    out.append(plate("hood-under", [(-w / 2 + .01, -d + .01, z), (w / 2 - .01, -d + .01, z), (w / 2 - .01, -.01, z), (-w / 2 + .01, -.01, z)], bottom, (0, -d, -5)))
    return out


# -- hallway: walls that step, doors with lever handles --------------------------------------------------------


def wall_run(name, a, b, height, material, holes=(), uv=0.4, skirting=None, skirt_h=0.12, z0=0.0):
    """One face of wall from a=(x, y) to b, seen from its right-hand side as you walk from a to b.
    `holes` are (from, to, bottom, top) in metres along the run. Returns [wall, skirting ...]."""
    from kw3d.core import ghost
    a, b = np.array(a, float), np.array(b, float)
    L = np.linalg.norm(b - a); d = (b - a) / L
    inward = np.array([d[1], -d[0]])
    ss = sorted({0.0, L, *[h[0] for h in holes], *[h[1] for h in holes]}); zs = sorted({z0, height, *[max(z0, h[2]) for h in holes], *[h[3] for h in holes]})
    v, f = [], []
    for p, q in zip(ss, ss[1:]):
        for r, s in zip(zs, zs[1:]):
            if any(h[0] - 1e-6 <= p and q <= h[1] + 1e-6 and h[2] - 1e-6 <= r and s <= h[3] + 1e-6 for h in holes):
                continue
            n = len(v)
            v += [(*(a + d * p), r), (*(a + d * q), r), (*(a + d * q), s), (*(a + d * p), s)]; f.append((n, n + 1, n + 2, n + 3))
    o = mesh_obj(name, v, f, material)
    box_uv(o, uv)
    out = [ghost(o)]
    if skirting:
        cur = 0.0
        for h in [*sorted(q for q in holes if q[2] < skirt_h), (L, L, 0, 0)]:
            if h[0] - cur > .03:
                c = a + d * (cur + h[0]) / 2 + inward * .008
                s = box("skirting", (h[0] - cur, .016, skirt_h), (c[0], c[1], 0), skirting, .003, base=True, rot=(0, 0, math.degrees(math.atan2(d[1], d[0]))))
                out.append(s)
            cur = h[1]
    return out


def lever_steel():
    """Brushed steel for door furniture."""
    return steel("lever-steel", (0.40, 0.375, 0.365), 0.30, 0.1)


def lever(m=None, flip=False):
    """Lever handle on a long plate with a keyhole, on a face that looks toward -Y; the lever points
    toward -X (or +X with `flip`). Origin at the spindle."""
    m = m or lever_steel()
    k = 1 if flip else -1
    out = [box("lever-plate", (.046, .007, .205), (0, -.0035, -.040), m, .003),
           lathe("lever-boss", [(0, 0), (.014, 0), (.012, .034), (0, .034)], (0, -.007, 0), m, 20, rot=(90, 0, 0)),
           tube("lever-bar", [(0, -.036, 0), (k * .012, -.046, 0), (k * .045, -.048, 0), (k * .132, -.048, -.001)], .0085, m, 12),
           lathe("lever-key", [(0, 0), (.0045, 0)], (0, -.0076, -.100), mat("lever-key", (0.03, 0.03, 0.03), 0.8), 12, rot=(90, 0, 0)),
           box("lever-key", (.004, .001, .012), (0, -.0076, -.107), mat("lever-key", (0.03, 0.03, 0.03), 0.8))]
    return tag(out, light="vertex")


def leaf_door(w, h, material, edge=None, t=0.040, handle_z=1.02, steel_mat=None):
    """A flush timber door hung at the origin, reaching along +X, faces toward -Y and +Y; lever handles
    on both sides and three hinges."""
    o = box("door-leaf", (w, t, h - .012), (w / 2, 0, .010), material, .002, base=True)
    map_uv(o, 1.0, (w * .7, .1))
    out = [o]
    if edge:
        out.append(box("door-edge", (.002, t - .002, h - .014), (w + .0005, 0, .011), edge, base=True))
    front = move(lever(steel_mat), (w - .062, -t / 2, handle_z))
    back = move(lever(steel_mat, True), (0, 0, 0), 180)
    out += front + move(back, (w - .062, t / 2, handle_z))
    out.append(box("door-latch", (.003, .020, .16), (w + .001, 0, handle_z - .04), steel("latch-steel", (0.34, 0.32, 0.31), 0.35, 0.3), base=True))
    for z in (.22, h * .5, h - .24):
        out.append(tag(lathe("hinge", [(0, 0), (.007, 0), (.007, .095), (0, .095)], (-.004, -t / 2 - .004, z), black_metal(), 10), light="vertex"))
    return out


def door_frame(w, h, material, trim=0.062, depth=0.16, proud=0.016):
    """Architrave and lining round an opening `w` by `h` in a wall at y=0 that faces -Y; origin at the
    bottom middle of the opening."""
    out = []
    for x in (-1, 1):
        out.append(map_uv(box("architrave", (trim, proud, h + trim), (x * (w / 2 + trim / 2), -proud / 2, 0), material, .003, base=True), 1.0))
        out.append(map_uv(box("jamb", (.020, depth, h), (x * (w / 2 + .010), depth / 2, 0), material, .002, base=True), 1.0))
        out.append(map_uv(box("door-stop", (.012, .030, h), (x * (w / 2 - .006), .060, 0), material, .001, base=True), 1.0))
    out.append(map_uv(box("architrave", (w, proud, trim), (0, -proud / 2, h), material, .003, base=True), 1.0))
    out.append(map_uv(box("jamb", (w, depth, .020), (0, depth / 2, h), material, .002, base=True), 1.0))
    return out


# -- laundry -------------------------------------------------------------------------------------------


@tex.cached
def ink_print(seed=3, w=640, h=860, lo=(0.055, 0.055, 0.062), hi=(0.40, 0.375, 0.375)):
    """Black ink with one large pale torn shape in it, sharp on its left, and pale flames rising from below."""
    n = max(w, h); cut = lambda a: a[:h, :w]
    y = np.linspace(0, 1, h)[:, None]; x = np.linspace(0, 1, w)[None, :]
    a, b, c = (cut(tex.fbm(n, n, q, q, 6, seed + i)) - .5 for i, q in enumerate((4, 9, 22)))
    left = np.interp(y, (0, .34, .56, .62, .88, 1), (.50, .30, .22, .19, .42, .50)) + b * .03
    right = np.interp(y, (0, .30, .55, .70, .90, 1), (.80, .72, .60, .62, .52, .50)) + a * .55 + b * .3
    shape = np.clip((x - left) * 60, 0, 1) * np.clip((right - x) * 14, 0, 1) * np.clip((y - .28 + a * .3) * 9, 0, 1)
    shape *= np.clip(1.1 - 9 * np.clip(b + .02 - .22 * np.abs(y - .60), 0, 1), .15, 1)
    top = np.interp(x, (0, .12, .25, .45, .55, .66, .78, .88, 1), (.90, .76, .92, .84, .70, .76, .86, .64, .70)) + b * .28 + c * .10
    flame = np.clip((y - top) * 10, 0, 1) * np.clip(.75 + 2.2 * c + 1.2 * b, .1, 1)
    smoke = np.clip(.13 + a * .55 + c * .25, 0, .4)
    t = np.maximum(np.maximum(shape * (.72 + .8 * c), flame * .70), smoke)
    return tex.ramp(np.clip(t * (.86 + .5 * cut(tex.noise(n, n, 260, 260, seed + 9)) - .1), 0, 1), [(0, lo), (1, hi)])


@tex.cached
def washer_panel(part, seed=1):
    """What is printed on the washing machine: 'name', 'dial' (programmes round the knob), 'screen', 'keys'."""
    from PIL import ImageFont
    W, H = {"name": (256, 64), "dial": (512, 256), "screen": (512, 256), "keys": (96, 256)}[part]
    im = Image.new("RGBA", (W, H), (150, 146, 146, 0)) if part in ("name", "dial") else Image.new("RGB", (W, H), (9, 9, 12))
    d = ImageDraw.Draw(im)
    f = lambda s: ImageFont.load_default(size=s)
    r = np.random.default_rng(seed)
    ink = (150, 146, 146)
    if part == "name":
        d.text((W / 2, H / 2), "Somers", font=f(40), fill=(172, 168, 168), anchor="mm")
    elif part == "dial":
        for side in (-1, 1):
            for i in range(6):
                y = 34 + i * 38
                x = W / 2 + side * 150
                word = "".join(r.choice(list("aeinorstlmuc"), r.integers(5, 9)))
                d.text((x, y), word, font=f(19), fill=ink, anchor="rm" if side < 0 else "lm")
                d.line([(x - side * 8, y), (x - side * 30, y + (128 - y) * .16)], fill=(110, 106, 106), width=2)
    elif part == "screen":
        for i in range(5):
            for x, n in ((26, 4), (96, 5), (456, 4)):
                if x != 96 or i in (0, 1, 3):
                    d.text((x, 30 + i * 47), "".join(r.choice(list("aeinorst"), n)), font=f(18), fill=(112, 110, 118), anchor="lm")
        for i in range(6):
            d.text((120 + i * 58, 214), "".join(r.choice(list("aeinorst"), 3)), font=f(17), fill=(105, 103, 112), anchor="lm")
        d.rectangle((168, 44, 420, 176), fill=(12, 12, 17))
        d.line((190, 60, 400, 52), fill=(40, 40, 50), width=3)
    else:
        for i in range(5):
            d.text((48, 32 + i * 48), "".join(r.choice(list("aeinorst"), 3)), font=f(26), fill=(120, 118, 124), anchor="mm")
            d.line((24, 50 + i * 48, 72, 50 + i * 48), fill=(66, 64, 70), width=2)
    return im


WASHER = (0.355, 0.335, 0.332)


@tex.cached
def drum_glint(size=1024, seed=3):
    """The inside of a steel drum seen through dark glass: rows of pierced holes between turned lines, the lifters, and
    a few clean arcs of light with small hard sparks."""
    r = np.random.default_rng(seed); k = 2; n = size * k; c = n / 2
    im = Image.new("RGB", (n, n), (9, 9, 11)); d = ImageDraw.Draw(im)
    tone = lambda v, warm=1.0: (int(v), int(v * (.95 - .04 * warm)), int(v * (.95 - .10 * warm)))
    at = lambda a, R: (c + R * math.cos(a), c + R * math.sin(a))
    for _ in range(150):                                  # broad dim planes of the room bent round the wall
        a, R, ln, w = r.uniform(0, 6.28), n * .49 * r.random() ** .6, r.uniform(.25, .9), n * r.uniform(.006, .030)
        t = np.linspace(0, 1, 12)
        d.polygon([at(a + ln * q, R + w * math.sin(q * 3.14)) for q in t] + [at(a + ln * q, R - w * .6 * math.sin(q * 3.14)) for q in t[::-1]], fill=tone(r.uniform(12, 34) * (1.3 if .1 < a < 1.9 else 1), r.random()))
    for R in np.linspace(n * .13, n * .49, 17):           # turned lines, long and even
        a = r.uniform(0, 60)
        while a < 400:
            e = a + r.uniform(40, 150)
            d.arc((c - R, c - R, c + R, c + R), a, e, fill=tone(r.uniform(24, 58) * (1.35 if a % 360 < 110 else 1)), width=int(r.integers(2, 4)))
            a = e + r.uniform(6, 40)
    for i in range(6, 21):                                # the holes
        R = i * n / 42
        for a in np.arange(0, 6.28, 17 * k / R):
            x, y = at(a + (i % 2) * 8.5 * k / R, R); w = 3.4 + i * .09
            d.ellipse((x - w, y - w, x + w, y + w), fill=(3, 3, 4)); d.arc((x - w, y - w, x + w, y + w), 20, 160, fill=tone(r.uniform(34, 80)), width=2)
    for a0 in (.5, 2.6, 4.7):                              # three lifters
        t = np.linspace(.16, .485, 9)
        d.polygon([at(a0 + .35 * q, n * q) for q in t] + [at(a0 + .20 + .35 * q, n * q) for q in t[::-1]], fill=tone(20, .3)); d.line([at(a0 + .35 * q, n * q) for q in t], fill=tone(46), width=3)
    for _ in range(16):                                   # long clean glints, most at the lower right
        R, a = n * r.uniform(.20, .485), r.uniform(-5, 110) if r.random() < .7 else r.uniform(150, 300)
        d.arc((c - R, c - R, c + R, c + R), a, a + r.uniform(16, 52), fill=tone(r.uniform(62, 128)), width=int(r.integers(2, 4)))
    for _ in range(90):                                   # sparks
        x, y = at(r.uniform(0, 6.28), n * .47 * r.random() ** .5); w = r.uniform(1.5, 4) * k * .7
        d.polygon([(x - w, y), (x, y - w * .6), (x + w, y), (x, y + w * .6)], fill=tone(r.uniform(70, 200)))
    a = np.asarray(im.resize((size, size), Image.LANCZOS), float) / 255
    return np.clip(a * (.70 + 1.5 * tex.fbm(size, size, 3, 3, 3, seed))[..., None], 0, 1)


@tex.cached
def crinkle(color, seed=1, size=1024, depth=.30):
    """A woven cotton blanket: rows of short raised wrinkles, each with its lit and its shaded side."""
    a = tex.strokes(size, size, 5200, 34, 7, seed, .25, .45); b = tex.strokes(size, size, 5200, 22, 5, seed + 3, 2.7, .5)
    h = tex.gaussian_filter((a + b) / 2, 1.0, mode="wrap")
    lit = (np.roll(h, 3, 0) - np.roll(h, -3, 0)) * -1.0 + (np.roll(h, 2, 1) - np.roll(h, -2, 1)) * .4
    t = np.clip(lit / (np.abs(lit).std() * 3 + 1e-6), -1, 1) * depth + (tex.fbm(size, size, 3, 3, 4, seed) - .5) * .16
    return np.clip(np.asarray(color)[None, None] * (1 + t[..., None]), 0, 1)


def thick_towel(w, d, h, material, wraps=2, seed=1, wave=0.0035, ends=None):
    """A thick towel folded over itself: `wraps` soft U-shaped layers, one inside another, round fold
    toward -Y, layers showing at both ends (in the cloth `ends`, if given). Stands on z=0, w along X."""
    r = np.random.default_rng(seed)
    N = tex.fbm(64, 64, 5, 5, 3, seed) - .5
    t = h / 2 / wraps                                     # thickness of one layer
    out = []
    nx = 34
    for k in range(wraps):
        R = h / 2 - t * (k + .5)                          # middle of this layer, measured from the fold's axis
        front, back = -d / 2 + h / 2, d / 2 - r.uniform(.0, .012) - .004 * k
        path = [(y, R) for y in np.linspace(back, front, 9)] + [(front - R * math.sin(a), R * math.cos(a)) for a in np.linspace(0, math.pi, 13)[1:-1]] + [(y, -R) for y in np.linspace(front, back, 9)]
        P = np.array(path); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); M = np.stack([-T[:, 1], T[:, 0]], 1)
        m = len(P)
        half = w / 2 - .003 * k - r.uniform(0, .003)
        xs, fat = [], []
        for q in np.linspace(0, 1, 5):                    # the ends are rounded over
            xs.append(-half + t * .75 * (1 - math.cos(q * math.pi / 2))); fat.append(max(.12, math.sin(q * math.pi / 2)))
        xs = np.array(xs + list(np.linspace(-half + t, half - t, nx)) + [-x for x in xs[::-1]]); fat = np.array(fat + [1.0] * nx + fat[::-1])
        v, uv = [], []
        for x, f_ in zip(xs, fat):
            loop = np.concatenate([P + M * t * .495 * f_, (P - M * t * .495 * f_)[::-1]])
            for j, (y, z) in enumerate(loop):
                b = N[int((x / w + .5) * 62) % 64, int(j / len(loop) * 63)] * 2 * wave
                v.append((x + (N[j % 64, 9 + k] * .006 if f_ < 1 else 0), y + (b if y < front else 0), z + h / 2 + b * (z + h / 2) / h)); uv.append((x * 4, j * d / m * 4))
        L = 2 * m
        f = [(i * L + j, i * L + (j + 1) % L, (i + 1) * L + (j + 1) % L, (i + 1) * L + j) for i in range(len(xs) - 1) for j in range(L)]
        for i, flip in ((0, 1), (len(xs) - 1, 0)):
            for j in range(m - 1):
                q = (i * L + j, i * L + j + 1, i * L + L - 2 - j, i * L + L - 1 - j)
                f.append(q if flip else q[::-1])
        o = mesh_obj("towel", v, f, material, uv, True)
        if ends:
            o.data.materials.append(ends)
            for q in o.data.polygons:
                q.material_index = int(abs(q.center.x) > half - t * .75)
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
        out.append(o)
    return tag(out, light="vertex", clean=2)


def washer(w=0.637, h=0.859, d=0.56, seed=1):
    """A dark front-loader; origin at the bottom middle of its front, which faces -Y."""
    body = mat("washer-body", WASHER, 0.42, 0.25)
    line = mat("washer-line", (0.10, 0.10, 0.11), 0.6)
    lip = mat("washer-lip", (0.52, 0.49, 0.48), 0.35, 0.4)
    black = mat("washer-black", (0.05, 0.05, 0.06), 0.18, 0.2)
    line_ = catch("washer-line-lit", (.27, .25, .245))
    panel = h - .122                                       # the control panel starts here
    c, R, wide = (-.013, -.004, .459), .254, 1.065                       # the door: its middle, its radius, and how much wider than round the painting has it
    r = R - .070                                           # the opening you see the drum through
    corner = [math.atan2(z - c[2], (x - c[0]) / wide) % (2 * math.pi) for x in (-w / 2, w / 2) for z in (0, panel - .004)]
    hole = [(c[0] + r * wide * math.cos(q), c[2] + r * math.sin(q)) for q in sorted([*np.linspace(0, 2 * math.pi, 45)[:-1], *corner])]
    rim = []
    for x, z in hole:                                      # each point's partner on the edge of the front
        dx, dz = x - c[0], z - c[2]
        k = min(((w / 2) * np.sign(dx) - c[0]) / dx if abs(dx) > 1e-6 else 99, ((panel - .004 if dz > 0 else 0) - c[2]) / dz if abs(dz) > 1e-6 else 99)
        rim.append((c[0] + dx * k, c[2] + dz * k))
    n = len(hole)
    front = mesh_obj("washer-front", [(x, 0, z) for x, z in hole] + [(x, 0, z) for x, z in rim], [(i, n + i, n + (i + 1) % n, (i + 1) % n) for i in range(n)], body)
    map_uv(front, 1.0)
    out = [front, box("washer-side", (.01, d, panel - .004), (-w / 2 + .005, d / 2, 0), body, base=True), box("washer-side", (.01, d, panel - .004), (w / 2 - .005, d / 2, 0), body, base=True),
           box("washer-top", (w, d, h - panel), (0, d / 2, panel), body, .0035, base=True),
           box("washer-gap", (w - .010, d - .02, .005), (0, d / 2 + .003, panel - .0045), line, base=True),
           box("washer-lip", (w - .010, .0008, .0012), (0, -.0003, panel - .0052), lip, base=True),
           box("washer-lip", (w - .016, .0015, .0016), (0, -.0004, panel + .003), lip, base=True),
           box("washer-lip", (w - .016, .0015, .0016), (0, -.0004, h - .0035), lip, base=True),
           box("washer-split", (.0022, .002, h - panel - .010), (-.095, -.0004, panel + .005), line, base=True),
           box("washer-kick", (w - .01, .012, .002), (0, .002, .085), line, base=True)]

    def print_(part, x0, x1, z0, z1, glow_=None):
        k = dict(alpha_image=True, emit="image", emit_strength=.55) if glow_ is None else dict(emit="image", emit_strength=glow_)
        m = mat(f"washer-{part}", (1, 1, 1), .42, .25, image=washer_panel(part), **k)
        o = mesh_obj(f"washer-{part}", [(x0, -.0012, z0), (x1, -.0012, z0), (x1, -.0012, z1), (x0, -.0012, z1)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
        out.append(tag(o, light="none") if glow_ is None else o)
    print_("name", -.245, -.165, h - .046, h - .026)
    print_("dial", -.075, .100, h - .104, h - .016)
    print_("screen", .098, .250, h - .100, h - .022, .35); print_("keys", .258, .290, h - .098, h - .024, .25)
    # detergent drawer: a hollow you can put your fingers in, its right end cut on the slant
    x0, x1, z0, z1 = -.285, -.128, h - .108, h - .072
    f = -.0008
    out.append(mesh_obj("drawer-hollow", [(x0, f, z0), (x1, f, z0), (x1, f, z1), (x0, f, z1), (x0 + .004, f - .0004, z0 + .004), (x1 - .045, f - .0004, z0 + .004), (x1 - .045, f - .0004, z1 - .004), (x0 + .004, f - .0004, z1 - .004)],
                        [(0, 1, 2, 3)], mat("drawer-side", (.21, .20, .205), .5)))
    out.append(mesh_obj("drawer-deep", [(x0 + .004, f - .0006, z0 + .004), (x1 - .040, f - .0006, z0 + .004), (x1 - .052, f - .0006, z1 - .003), (x0 + .004, f - .0006, z1 - .003)], [(0, 1, 2, 3)], black))
    out.append(tag(tube("drawer-lip", [(x0, f - .001, z1), (x0, f - .001, z0), (x1, f - .001, z0), (x1, f - .001, z1)], .0011, line_, 5, False), light="none"))
    out.append(tag(tube("drawer-lip", [(x0, f - .001, z1), (x1, f - .001, z1)], .0007, line_, 5, False), light="none"))
    k = (.006, 0, h - .060)
    face = catch("washer-dial", (.040, .038, .046))
    out += [tag(lathe("dial", [(0, .0142), (.0272, .0142)], k, face, 40, 30, rot=(90, 0, 0)), light="none"),
            gloss_ring("dial-side", [(.0310, .013), (.0325, .002), (.0360, .001), (.0360, 0)], k, ((140, 50, (.12, .11, .10), 0),), (.075, .070, .075)),
            gloss_ring("dial-ring", [(.0312, .0125), (.0300, .0155), (.0272, .0142)], k, ((140, 60, (.34, .31, .28), 0), (330, 50, (.12, .11, .10), 0)), (.20, .19, .187)),
            tag(tube("dial-mark", [(k[0] + .010, k[1] - .0146, k[2] + .012), (k[0] + .018, k[1] - .0146, k[2] + .0215)], .0009, line_, 4, False), light="none")]
    door = len(out)
    # the door: chrome rim, black ring, a darker cone of glass, the grey seal, then the drum
    spin = lambda name, prof, m, inside=False: out.append(lathe(name, prof, c, m, 72, 60, rot=(90, 0, 0), inside=inside))
    ring = lambda name, prof, lights, base, bands=((0, 1), (1, 1)), inside=False: out.append(gloss_ring(name, prof, c, lights, base, bands, inside=inside))
    warm, cool = np.array([1, .87, .80]), np.array([.92, .91, 1.08])
    q = lambda col, k: tuple(np.round(col * k, 3))
    spin("door-side", [(R, 0), (R, .026), (R - .003, .032)], black)
    ring("door-rim", [(R - .003, .032), (R - .005, .0365), (R - .008, .0370), (R - .0095, .036)],
         ((170, 50, q(warm, .24), 0), (150, 13, q(warm, .30), 0), (44, 20, q(cool, .50), 0), (318, 40, q(warm, .16), 0), (232, 30, q(warm, .12), 0)), (.18, .168, .172), ((0, .35), (.35, 1), (.75, 1.1), (1, .5)))
    ring("door-ring", [(R - .010, .036), (R - .020, .0405), (R - .034, .042)],
         ((55, 26, q(cool, .085), 0), (138, 14, q(warm, .035), 0), (300, 40, q(warm, .025), 0)), (.050, .048, .060), ((0, .9), (.8, 1), (.93, 1.1), (.95, 2.6), (1, 2.2)))
    ring("door-cone", [(R - .034, .042), (R - .060, .038), (R - .080, .026), (r + .004, .010)],
         ((292, 17, q(warm, .145), 1), (318, 26, q(warm, .060), 0), (262, 9, q(cool, .125), 1), (246, 4, q(cool, .050), 0), (30, 50, q(warm, .022), 0)), (.052, .050, .058), ((0, 1.15), (.6, 1), (1, .75)))
    ring("door-lip", [(r + .004, .010), (r + .001, .013), (r - .003, .010)], ((300, 60, q(warm, .30), 0), (308, 7, q(warm, .55), 0), (215, 45, q(cool, .14), 0), (30, 50, q(cool, .10), 0)), (.13, .125, .135), ((0, .7), (.5, 1.2), (1, .5)))
    out.append(lathe("door-back", [(R - .003, .0), (r + .020, .0), (r + .004, .008)], c, mat("washer-seal", (0.20, 0.195, 0.21), .4, .3), 48, 60, rot=(90, 0, 0), inside=True))
    # what stays behind it: one smooth dark collar running in to the drum, a single soft light low on its right
    bowl = r - .032
    ring("collar", [(r + .002, .006), (r - .004, -.004), (r - .010, -.018), (r - .020, -.040), (bowl + .002, -.064)],
         ((316, 34, q(warm, .085), 1), (300, 10, q(warm, .10), 0), (232, 22, q(cool, .045), 1), (38, 40, q(cool, .030), 0)), (.040, .038, .046), ((0, .6), (.10, 1.5), (.22, 1.0), (.55, 1.15), (.8, .8), (1, .5)), True)
    ring("bowl-rim", [(bowl + .003, -.066), (bowl + .001, -.063), (bowl - .001, -.066)], ((318, 50, q(warm, .30), 0), (240, 22, q(warm, .16), 0)), (.10, .095, .10))
    steel_ = mat("washer-drum", (0, 0, 0), 0.4, image=drum_glint(), emit="image", emit_strength=1.0)
    ring_n = 48
    for rad0, y0_, rad1, y1_ in ((bowl, .067, .150, .330),):      # the drum: picture laid across it from the front
        v = [(rad0 * math.cos(t), y0_, rad0 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, ring_n + 1)[:-1]] + [(rad1 * math.cos(t), y1_, rad1 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, ring_n + 1)[:-1]] + [(0, y1_, 0)]
        f = [(i, (i + 1) % ring_n, ring_n + (i + 1) % ring_n, ring_n + i) for i in range(ring_n)] + [(ring_n + i, ring_n + (i + 1) % ring_n, 2 * ring_n) for i in range(ring_n)]
        flat = [(.5 + .49 * math.cos(t), .5 + .49 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, ring_n + 1)[:-1]]
        uv = flat + [(.5 + (a - .5) * .62, .5 + (b - .5) * .62) for a, b in flat] + [(.5, .5)]
        o = mesh_obj("washer-drum", v, f, steel_, uv, True)
        if sum(p.normal.y for p in o.data.polygons) > 0:
            o.data.flip_normals()
        out.append(tag(move(o, (c[0], 0, c[2])), light="none"))
    bpy.context.view_layer.update()
    for o in out[door:]:
        o.data.transform(Matrix.Translation((c[0], 0, 0)) @ Matrix.Scale(wide, 4, (1, 0, 0)) @ Matrix.Translation((-c[0], 0, 0)) @ o.matrix_world); o.matrix_world = Matrix()
    out.append(box("washer-flap", (.120, .0012, .095), (.22, -.0006, .095), mat("washer-flap", tuple(q * .92 for q in WASHER), .45, .25), .004, base=True))
    return out


def line_through(points, n):
    """`n` points evenly along a smooth line through a few (pixels, or anything flat)."""
    from scipy.interpolate import PchipInterpolator
    p = np.array(points, float)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    t = np.linspace(0, s[-1], n)
    return np.stack([PchipInterpolator(s, p[:, i])(t) for i in (0, 1)], 1)


def falls(top, bottom, n, seed=1, width=(4, 9), depth=(.004, .014), reach=1.0, bend=3.0):
    """`n` folds dropping from the line `top` to the line `bottom` (pixels), the way gathered cloth hangs:
    unevenly spaced, some deep, some dying out half way down (`reach` < 1: more of them)."""
    r = np.random.default_rng(seed)
    a, b = line_through(top, 101), line_through(bottom, 101)
    q = np.cumsum(r.uniform(.45, 1.6, n + 1)); q = (q - q[0] * .5) / q[-1]
    out = []
    for t in q[:n]:
        p0, p1 = a[int(t * 100)], b[int(np.clip(t + r.normal() * .025, 0, 1) * 100)]
        k0 = r.uniform(0, .22) if r.random() < .5 else 0.0
        k1 = 1.0 if r.random() < .35 + .5 * reach else r.uniform(.45, .85)
        side = r.normal() * bend
        w, d = r.uniform(.6, 1.4), r.uniform(.5, 1.3) * (1 if r.random() < .75 else -.6)
        pts = [p0 + (p1 - p0) * k + np.array([side * math.sin(k * math.pi), 0]) for k in np.linspace(k0, k1, 5)]
        out.append((pts, (width[0] * w, width[1] * w), (depth[0] * d, depth[1] * d), r.uniform(-.55, .55), (.16 if k0 == 0 else .4, 0 if k1 == 1 else .5)))
    return out


def fold(points, width, depth, skew=0.0, fade=(.2, .2)):
    """One fold by hand, for hung(): its line in pixels, half width in pixels and height in metres (each a
    number, or start and end), which side is steeper (-1..1), and what share of it dies away at each end."""
    two = lambda q: q if isinstance(q, (tuple, list)) else (q, q)
    return (points, two(width), two(depth), skew, fade)


def _fold_heights(X, Y, folds):
    """Metres of cloth standing toward the viewer at every texel of a sheet that covers the pixels X, Y."""
    out = np.zeros_like(X)
    ramp = lambda t: (lambda q: q * q * (3 - 2 * q))(np.clip(t, 0, 1))
    for pts, (w0, w1), (d0, d1), skew, (f0, f1) in folds:
        p = line_through(pts, 24)
        up = abs(p[-1, 1] - p[0, 1]) >= abs(p[-1, 0] - p[0, 0])
        i, A, B = (1, Y, X) if up else (0, X, Y)
        if p[-1, i] < p[0, i]:
            p = p[::-1]; w0, w1, d0, d1, f0, f1 = w1, w0, d1, d0, f1, f0
        t = (A - p[0, i]) / max(1e-6, p[-1, i] - p[0, i])
        s = B - np.interp(A, p[:, i], p[:, 1 - i])
        T = np.clip(t, 0, 1)
        w = (w0 + (w1 - w0) * T) * (1 + skew * np.sign(s))
        a = (d0 + (d1 - d0) * T) * (ramp(t / f0) if f0 else (t >= 0)) * (ramp((1 - t) / f1) if f1 else (t <= 1))
        out += a * np.exp(-(s / w) ** 2)
    return out


def wedge_marks(size, n, power, seed=1):
    """Creases as a painter sets them: long thin wedges with one hard and one soft side that fan out of the corners and edges
    of a cloth, light beside dark. Multiplies the colour; 1 is untouched."""
    r = np.random.default_rng(seed); w, h = size
    y, x = np.mgrid[0:h, 0:w]; t = np.zeros((h, w))
    for _ in range(n):
        if r.random() < .65:                              # out of a corner, toward the middle
            cx, cy = r.integers(2), r.integers(2)
            p = np.array([cx + (1 - 2 * cx) * abs(r.normal(0, .10)), cy + (1 - 2 * cy) * abs(r.normal(0, .16))])
            a = math.atan2(.5 - cy, .5 - cx) + r.normal(0, .42)
        else:
            side = r.integers(4); q = r.uniform(.12, .88)
            p = np.array([(q, .0), (1., q), (q, 1.), (.0, q)][side]); a = (math.pi / 2, math.pi, -math.pi / 2, 0)[side] + r.normal(0, .55)
        ln = r.uniform(.12, .42) * h; wd = r.uniform(.012, .038) * h
        dx, dy = x - p[0] * w, y - p[1] * h
        s = (dx * math.cos(a) + dy * math.sin(a)) / ln; k = (-dx * math.sin(a) + dy * math.cos(a)) / (wd * (1.1 - np.clip(s, 0, 1)) + .6)
        k = k * (1 if r.random() < .5 else -1)
        body = np.where(k < 0, np.clip(1 + k * 3.0, 0, 1), np.clip(1 - k / 2.2, 0, 1)) * np.clip(s * 7, 0, 1) * np.clip((1 - s) * 3, 0, 1)
        t += body * r.uniform(.35, 1) * (-1 if r.random() < .62 else .8)
    from scipy.ndimage import gaussian_filter
    return 1 + power * np.tanh(gaussian_filter(t, .8))


def hung(name, eye, at, turn, edges, folds, color, seed=1, n=(44, 60), body=.030, light=(.32, .38), lines=(), tone=None, size=(448, 896), rough=.92, weave=.035,
         surface=None, puff=False, wedges=()):
    """A piece of hanging cloth traced from the painting. `edges` = (top, bottom, left, right), each a few
    pixels to run through; it hangs in the upright plane through at=(x, y) facing `turn` (Eye.onto) and
    is as thick as `body`. `folds` come from fold() and falls(): they shape the sheet, and are shaded into its
    cloth with `light` = (how strongly from the left, how dark the valleys). `lines` = [(points, half width,
    how much darker)] are seams and edges; tone(u, v) varies the colour. `surface`(px, py, u, v) gives the points
    of the room it lies on instead of the plane. `puff` stuffs it: thick in the middle, closed all round (a cushion).
    `wedges` = (how many, strength, seed): small angular creases the way a brush sets them, thickest near the corners.
    Returns the front and the back."""
    top, bottom, left, right = edges

    def patch(nx, ny):                                    # the pixels a sheet of nx by ny covers
        T, B, L, R = line_through(top, nx), line_through(bottom, nx), line_through(left, ny), line_through(right, ny)
        u, v = np.meshgrid(np.linspace(0, 1, nx), np.linspace(0, 1, ny))
        u, v = u[..., None], v[..., None]
        return (1 - v) * T[None] + v * B[None] + (1 - u) * L[:, None] + u * R[:, None] - ((1 - u) * (1 - v) * T[0] + u * (1 - v) * T[-1] + (1 - u) * v * B[0] + u * v * B[-1])

    @tex.cached
    def hung_picture(name, edges, folds, color, seed, light, lines, size, weave, toned, **more):
        P = patch(*size)
        H = _fold_heights(P[..., 0], P[..., 1], folds)
        H = tex.gaussian_filter(H, .8)
        px = np.gradient(P[..., 0], axis=1); px = np.where(np.abs(px) < 1e-3, 1e-3, px)
        slope = np.gradient(H, axis=1) / px / .0025
        hollow = H - tex.gaussian_filter(H, size[0] / 22)
        t = (1 + light[0] * np.tanh(slope * 1.1)) * (1 + light[1] * np.tanh(hollow / .005))
        for pts, w, k in lines:
            t *= 1 - k * np.clip(_fold_heights(P[..., 0], P[..., 1], [(pts, (w, w), (1, 1), 0, (.06, .06))]), 0, 1)
        grain = tex.noise(size[1], size[0], size[1] // 60, size[0] // 3, seed) * .6 + tex.noise(size[1], size[0], size[1] // 3, size[0] // 3, seed + 1) * .4
        t *= 1 + (grain - .5) * 2 * weave
        if toned:
            t *= np.asarray(Image.fromarray(np.array(toned, np.float32)).resize(size, Image.BILINEAR))
        if more:
            t *= wedge_marks(size, *more["wedges"])
        return np.clip(np.asarray(color)[None, None] * t[..., None], 0, 1)
    toned = tone and [[round(float(tone(np.float64(u), np.float64(v))), 3) for u in np.linspace(0, 1, 9)] for v in np.linspace(0, 1, 33)]
    plain = lambda q: [[round(float(c), 2) for c in p] for p in q]
    drawn = [(plain(p), *rest) for p, *rest in folds]
    m = mat(f"cloth-{name}", (1, 1, 1), rough, image=hung_picture(name, [plain(e) for e in edges], drawn, tuple(color), seed, light, [(plain(p), w, k) for p, w, k in lines], size, weave, toned, **({"wedges": tuple(wedges)} if wedges else {})), double=True)
    out = []
    for side, (nx, ny) in ((1, n), (-1, (max(8, n[0] // 4), max(8, n[1] // 5)))):
        P = patch(nx + 1, ny + 1)
        H = _fold_heights(P[..., 0], P[..., 1], folds) if side > 0 else np.zeros(P.shape[:2])
        u, v = np.meshgrid(np.linspace(-1, 1, nx + 1), np.linspace(0, 1, ny + 1))
        edge = np.sqrt(np.clip(1 - np.abs(u) ** 5, 0, 1))
        if puff:
            edge = np.clip((1 - np.abs(u) ** 2.6) * (1 - np.abs(2 * v - 1) ** 2.4), 0, 1) ** .55
        X = eye.onto(P[..., 0], P[..., 1], at, turn) if surface is None else surface(P[..., 0], P[..., 1], (u + 1) / 2, v)
        d = eye.at - X; d /= np.linalg.norm(d, axis=-1, keepdims=True)
        X = X + d * (side * edge * (body / 2 + np.clip(H, -body / 2, 1)))[..., None]
        q = np.arange((nx + 1) * (ny + 1)).reshape(ny + 1, nx + 1)
        f = np.stack([q[:-1, :-1], q[1:, :-1], q[1:, 1:], q[:-1, 1:]], -1).reshape(-1, 4)
        if side < 0:
            f = f[:, ::-1]
        o = mesh_obj(name, X.reshape(-1, 3), f.tolist(), m, np.stack([(u + 1) / 2, 1 - v], -1).reshape(-1, 2), True)
        out.append(o)
    return tag(out, light="vertex", clean=4)


def cushion(name, eye, at, turn, edges, folds, color, pipe, seed=1, thick=.17, cord=.0030, n=(40, 36), **k):
    """A stuffed cushion traced from the painting (see hung) with a corded seam in the colour `pipe`."""
    out = hung(name, eye, at, turn, edges, folds, color, seed, n=n, body=thick, puff=True, size=(640, 512), **{"light": (.22, .34), "weave": .055, **k})
    top, bottom, left, right = (line_through(e, 14) for e in edges)
    run = np.concatenate([top, right[1:], bottom[::-1][1:], left[::-1][1:-1]])
    seam = eye.onto(run[:, 0], run[:, 1], at, turn)
    return out + [tag(tube(f"{name}-seam", [tuple(q) for q in seam], cord, mat(f"cushion-seam-{pipe}", pipe, .8), 6, False, True), light="vertex")]


def pipe_rack(eye, length, rail_z, stay_z, wall, spread=0.09, r=0.0122):
    """A clothes rail of dark pipe seen by the painter at `eye` (in the rack's own space): the left post bends
    over at `stay_z` and runs to a plate on the wall at wall=(x, y, z); the rail joins it at `rail_z` and turns
    down into the right post; feet joined by two long pipes at the floor. Origin at the floor under the left
    post; the rail runs along +X."""
    dim = ((0, .62), (.5, .8), (1, 1))
    bend = lambda p, q, w, k=.045, n=6: [tuple(np.array(q, float) + (1 - t) ** 2 * k * _to(q, p) + t ** 2 * k * _to(q, w)) for t in np.linspace(0, 1, n)]
    foot, corner, plate = (0, 0, .06), (0, 0, stay_z), tuple(wall)
    out = [gloss_pipe("post", [foot, (0, 0, rail_z * .5), *bend(foot, corner, plate), plate], r, eye, along=dim),
           gloss_pipe("rail", [(0, 0, rail_z), (length * .5, 0, rail_z), *bend((0, 0, rail_z), (length, 0, rail_z), (length, 0, 0), .032), (length, 0, rail_z * .5), (length, 0, .06)], r, eye,
                      ((0, (.16, .15, .17)), (.16, (.24, .23, .25)), (.27, (.46, .44, .47)), (.38, (.22, .21, .225)), (.55, (.15, .14, .155)), (.85, (.085, .08, .095)), (1, (.12, .115, .13))), ((0, .8), (.2, .95), (.45, .85), (.55, .38), (1, .30)))]
    for x in (0, length):
        out.append(gloss_pipe("foot", [(x, -spread, .06), (x, spread, .06)], r, eye))
    bright = ((0, (.10, .095, .11)), (.2, (.24, .22, .225)), (.33, (.66, .61, .59)), (.45, (.26, .24, .245)), (.65, (.12, .112, .125)), (1, (.075, .07, .085)))
    for y in (-spread, spread):
        out.append(gloss_pipe("floor-pipe", [(0, y, .06), (length, y, .06)], r, eye, bright, ((0, .85), (.5, 1), (1, .8)) if y < 0 else ((0, .55), (1, .4))))
        for x in (0, length):
            out.append(gloss_pipe("foot-end", [(x, y, .006), (x, y, .056)], r * 1.3, eye, along=((0, .4), (1, .9))))
    joint = catch("pipe-joint", (.13, .122, .135))
    for at, rot in (((0, 0, rail_z), (0, 90, 0)), ((0, 0, rail_z), (0, 0, 0)), ((0, 0, .06), (0, 0, 0)), ((length, 0, .06), (0, 0, 0))):
        out.append(tag(lathe("collar", [(r, -.022), (r * 1.28, -.020), (r * 1.28, .020), (r, .022)], (at[0] + (.022 if rot[1] else 0), at[1], at[2]), joint, 20, rot=rot), light="none"))
    for x in (0, length):
        for y in (-spread, spread):
            out.append(tag(lathe("elbow", [(0, .016), (r * .8, .014), (r * 1.3, .004), (r * 1.3, -.016), (r, -.018)], (x, y, .062), joint, 18), light="none"))
    out.append(move(gloss_ring("stay-plate", [(.040, 0), (.040, .007), (.036, .010), (.018, .011), (.015, .018), (0, .018)], (0, 0, 0), ((60, 40, (.10, .095, .11), 0), (150, 30, (.08, .075, .08), 0)), (.10, .095, .105)), wall))
    return out


def _to(p, q):
    d = np.array(q, float) - np.array(p, float)
    return d / np.linalg.norm(d)


def garden_door(w, h, material, glass_from, panel, glass=None):
    """A half-glazed door hung at the origin, reaching along +X, facing -Y: glass above, a sunk flat panel
    `panel` = (z0, z1) below, lever and lock on both sides. Returns (frame parts, pane)."""
    t, stile = .044, .080
    z0, z1 = glass_from, h - .062
    out = [box("leaf-stile", (stile, t, h), (stile / 2, 0, 0), material, .003, base=True), box("leaf-stile", (stile, t, h), (w - stile / 2, 0, 0), material, .003, base=True),
           box("leaf-rail", (w - 2 * stile, t, h - z1), (w / 2, 0, z1), material, .003, base=True), box("leaf-rail", (w - 2 * stile, t, z0 - panel[1]), (w / 2, 0, panel[1]), material, .003, base=True),
           box("leaf-rail", (w - 2 * stile, t, panel[0]), (w / 2, 0, 0), material, .003, base=True)]
    out.append(box("leaf-panel", (w - 2 * stile, t * .35, panel[1] - panel[0]), (w / 2, 0, panel[0]), material, base=True))
    lip = mat("leaf-lip", (0.36, 0.35, 0.385), 0.5)
    shade = mat("leaf-shade", (.05, .048, .056), .8)
    for s in (-1, 1):
        for a, b in ((panel[0], panel[1]), (z0, z1)):
            for x in (stile, w - stile):
                out.append(box("leaf-bead", (.005, .010, b - a), (x, s * t * .46, a), lip, .001, base=True))
                out.append(box("leaf-shade", (.012, .003, b - a), (x + (.007 if x == stile else -.007), s * t * .19, a), shade, base=True))
            for z in (a, b):
                out.append(box("leaf-bead", (w - 2 * stile, .010, .005), (w / 2, s * t * .46, z - .0025), lip, .001, base=True))
    for z in (.12, .52 * h, h - .20):
        out.append(tag(lathe("leaf-hinge", [(0, 0), (.0085, 0), (.0085, .11), (0, .11)], (-.007, -t / 2 - .002, z), black_metal(), 12), light="vertex"))
    m = steel("latch-steel-pale", (0.38, 0.365, 0.38), 0.3, 0.1)
    hz = z0 - .045
    for s in (-1, 1):
        for z in (hz, hz + .082):
            out += [box("lever-plate", (.030, .010, .060), (w - .036, s * (t / 2 + .005), z), m, .003),
                    tube("lever-bar", [(w - .040, s * t / 2, z), (w - .040, s * (t / 2 + .045), z), (w - .055, s * (t / 2 + .050), z), (w - .135, s * (t / 2 + .050), z - .004)], .0075, m, 10)]
    pane_ = mesh_obj("leaf-glass", [(stile, 0, z0), (w - stile, 0, z0), (w - stile, 0, z1), (stile, 0, z1)], [(0, 1, 2, 3)], glass or rain_glass(), [(0, 0), (w - 2 * stile, 0), (w - 2 * stile, z1 - z0), (0, z1 - z0)])
    pane_.visible_shadow = pane_.visible_diffuse = False
    return out, tag(pane_, light="none", fx="rainglass")


# -- the knitted blanket ------------------------------------------------------------------------------------


@tex.cached
def cable_knit(cables=13, links=27, kind="cable", size=(1024, 2048), seed=5):
    """Grey picture of a chunky cable blanket, once over: pairs of twisted strands that part and cross again in a
    chain of diamonds, a thin dark line on both sides of each, rows of short stitches between. 0.5 is its flat."""
    w, h = size
    y, x = np.mgrid[0:h, 0:w]; x = x / w; y = y / h
    n = max(w, h)
    wob = tex.fbm(n, n, 9, 5, 3, seed)[:h, :w] - .5
    c = (x + wob * .010) * cables; r = (y + wob * .006) * links
    if kind == "lattice":                                    # raised cords crossing in diamonds, a small knot in every second one
        c = c + (tex.fbm(n, n, 5, 3, 3, seed + 7)[:h, :w] - .5) * .9; r = r + (tex.fbm(n, n, 6, 3, 3, seed + 8)[:h, :w] - .5) * 1.3
        a, b = c + r, c - r
        da, db = (np.abs((q % 1) - .5) for q in (a, b))
        cord = np.maximum(np.exp(-((da - .5) / .11) ** 2), np.exp(-((db - .5) / .11) ** 2))
        under = np.maximum(np.exp(-((da - .31) / .075) ** 2), np.exp(-((db - .31) / .075) ** 2)) * (1 - cord)
        knot = np.exp(-((da ** 2 + db ** 2) / .016)) * ((np.floor(a) + np.floor(b)) % 4 < 1)
        purl = .5 + .5 * np.cos((r * 5 + np.abs(((c * 4) % 1) - .5)) * 2 * np.pi)
        f = tex.noise(n, n, 420, 300, seed + 2)[:h, :w] - .5
        worn = .45 + .85 * tex.noise(n, n, 34, 13, seed + 9)[:h, :w]                  # here crisp, there felted
        t = .42 + (.20 * cord - .26 * under + .14 * knot) * worn + .14 * purl * (1 - cord) + .20 * f
        return np.repeat(np.clip(t, 0, 1)[..., None], 3, 2)
    col = np.floor(c); cx = (c % 1) - .5; r = r + .5 * (col % 2)
    strand, line = np.zeros((h, w)), np.zeros((h, w))
    for k in (-1, 1):                                        # the two strands of a cable
        mid = k * .33 * np.sin(np.pi * r); d = (cx - mid) / np.sqrt(1 + (.33 * np.pi * np.cos(np.pi * r) * links / cables / 2.4) ** 2)
        twist = .5 + .5 * np.cos((r * 7 + k * d * 7) * 2 * np.pi)
        body = np.clip(1 - (d / .105) ** 2, 0, 1) ** .5
        strand = np.maximum(strand, body * (.62 + .38 * twist))
        line = np.maximum(line * np.clip(np.abs(d) / .105, 0, 1), np.exp(-((np.abs(d) - .135) / .030) ** 2))
    side = np.exp(-((np.abs(cx) - .5) / .022) ** 2)          # where one cable ends and the next begins
    row = r * 9 + np.abs(((c * 5) % 1) - .5) * .9            # small V stitches in the ground
    ground = (.5 + .5 * np.cos(row * 2 * np.pi)) * (1 - .6 * np.exp(-((((c * 5) % 1) - .5) / .12) ** 2))
    f = tex.noise(n, n, 420, 300, seed + 2)[:h, :w] - .5
    t = .36 + .24 * ground * (strand < .05) + .32 * strand - .28 * line - .16 * side + .10 * f
    return np.repeat(np.clip(t, 0, 1)[..., None], 3, 2)


def blanket(name, eye, ribs, folds, color, seed=1, n=(60, 250), body=.016, relief=.004, columns=9, ink=.55, side=.24, knit=.62, tone=None, size=(1024, 2048), over=(), stitch=(13, 27)):
    """One chunky knitted blanket laid over things. `ribs` are lines across it, from its first end to its last,
    each a few points (x, y, z) from one long edge to the other: the cloth is skinned smoothly through them.
    `folds` = [([pixels of its line], half width in pixels, height in metres (negative: a crease), skew, (fade, fade))]
    run wherever the painting shows them. `ink` darkens the creases, `side` shades the folds from the left, `knit` is how
    strongly the stitches are drawn. tone(px, py) varies the colour over the picture. `over` = [(x0, x1, y0, y1, z0, z1)] are
    the boxes under it: nothing of them comes through. `stitch` = (cables across, links along) sets how fine the knit is;
    a third entry "lattice" makes it diamonds instead of cables.
    Returns (mesh, edge) where edge(pixels) finds the points of the cloth nearest to those pixels, for its fringe."""
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import gaussian_filter, map_coordinates
    nt, ns = n
    q = np.linspace(0, 1, columns)
    C = []
    for rib in ribs:
        p = np.array(rib, float)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); s /= s[-1]
        C.append(PchipInterpolator(s, p)(q))
    C = np.array(C)
    run = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C.mean(1), axis=0), axis=1))])
    X = PchipInterpolator(run, C)(np.linspace(0, run[-1], ns + 1))
    X = PchipInterpolator(q, X, axis=1)(np.linspace(0, 1, nt + 1))
    X = np.stack([gaussian_filter(X[..., k], (3.0, 1.5), mode="nearest") for k in range(3)], -1)

    def lifted(P, gap, r=.03):                            # out of the round-edged boxes below, `gap` clear of them
        for x0, x1, y0, y1, z0, z1 in over:
            mid, half = np.array([x0 + x1, y0 + y1, z0 + z1]) / 2, np.array([x1 - x0, y1 - y0, z1 - z0]) / 2 - r
            q = P - mid; a = np.abs(q) - half
            out = np.maximum(a, 0); far = np.linalg.norm(out, axis=-1, keepdims=True)
            inner = a.max(-1, keepdims=True)
            way = np.where(far > 1e-6, out / np.maximum(far, 1e-6), (a == inner).astype(float)) * np.sign(q)
            P = P + way * np.maximum(r + gap - np.where(far > 1e-6, far, inner), 0)
        return P

    def seen(P):                                          # the painting's pixel for each point
        d = P - eye.at; z = d @ eye.f
        return np.stack([((d @ eye.r) / z * eye.k * 9 / 16 + .5 - eye.s[0]) * 1280, (.5 - (d @ eye.u) / z * eye.k + eye.s[1] * 16 / 9) * 720], -1)

    def normals(P):
        k = np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))
        return k / np.maximum(np.linalg.norm(k, axis=-1, keepdims=True), 1e-9)
    X = lifted(X, .004)
    N = normals(X)
    way = 1 if ((eye.at - X) * N).sum(-1).mean() > 0 else -1
    N *= way
    lean = np.stack([gaussian_filter(N[..., k], (7, 4), mode="nearest") for k in range(3)], -1)      # folds rise along a calmer normal
    N = lean / np.linalg.norm(lean, axis=-1, keepdims=True)
    px = seen(X)
    H, crease = np.zeros(px.shape[:2]), np.zeros(px.shape[:2])
    ease = lambda t: (lambda k: k * k * (3 - 2 * k))(np.clip(t, 0, 1))
    for pts, w, deep, skew, (f0, f1) in folds:
        line = line_through(pts, 48); T = np.gradient(line, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
        d = px[:, :, None] - line[None, None]
        i = (d ** 2).sum(-1).argmin(-1)
        d = np.take_along_axis(d, i[..., None, None], 2)[:, :, 0]
        across = d[..., 0] * T[i][..., 1] - d[..., 1] * T[i][..., 0]
        past = np.abs((d * T[i]).sum(-1)) * ((i == 0) | (i == len(line) - 1))
        t = i / (len(line) - 1)
        k = np.exp(-(across / (w * (1 + skew * np.sign(across)))) ** 2 - (past / w) ** 2)
        k *= (ease(t / f0) if f0 else 1) * (ease((1 - t) / f1) if f1 else 1)
        H += deep * k
        if deep < 0:
            crease = np.maximum(crease, np.exp(-(across / 1.9) ** 2) * k ** .5 * min(1, -deep / .012))
    u = np.linspace(0, 1, nt + 1)[None]
    rim = 1 - (np.abs(2 * u - 1) ** 9)                     # the long edges roll under
    relief_map = np.asarray(Image.open(cable_knit(*stitch, seed=seed)).convert("L"), float) / 255
    at = np.meshgrid(np.linspace(0, relief_map.shape[0] - 1, ns + 1), np.linspace(0, relief_map.shape[1] - 1, nt + 1), indexing="ij")
    rough = map_coordinates(gaussian_filter(relief_map, 22), at, order=1) - .35
    X = lifted(X + N * (body * rim + H + rough * 2 * relief)[..., None], .003)

    @tex.cached
    def blanket_strokes(name, H, crease, tones, color, seed, ink, side, knit, size, stitch=(13, 27)):
        big = lambda a: np.asarray(Image.fromarray(np.asarray(a, np.float32)).resize(size, Image.BICUBIC))
        k = np.asarray(Image.open(cable_knit(*stitch, seed=seed)).convert("L").resize(size), float) / 255
        slope = np.gradient(big(H), axis=1) * size[0] / 60 / .010
        t = (1 + side * np.tanh(slope * 1.2)) * (1 - ink * np.clip(big(crease), 0, 1)) * (1 + 2.0 * knit * (k - .44)) * big(tones)
        return np.clip(np.asarray(color)[None, None] * np.clip(t, .12, 3)[..., None], 0, 1)
    tones = np.ones(H.shape) if tone is None else tone(px[..., 0], px[..., 1])
    rounded = lambda a, k: [[round(float(c), k) for c in row] for row in a]
    # the picture's left is t = 0; light comes from the painting's left, wherever that is on the cloth
    hand = np.sign(np.gradient(px[..., 0], axis=1)); hand = gaussian_filter(np.where(hand == 0, 1, hand).astype(float), 6)
    m = mat(f"cloth-{name}", (1, 1, 1), .97, image=blanket_strokes(name, rounded(H * hand, 5), rounded(crease, 3), rounded(tones, 3), tuple(color), seed, ink, side, knit, size, tuple(stitch)), double=True)
    g = np.arange((ns + 1) * (nt + 1)).reshape(ns + 1, nt + 1)
    f = np.stack([g[:-1, :-1], g[:-1, 1:], g[1:, 1:], g[1:, :-1]], -1).reshape(-1, 4)
    uu, vv = np.meshgrid(np.linspace(0, 1, nt + 1), np.linspace(0, 1, ns + 1))
    o = mesh_obj(name, X.reshape(-1, 3), f.tolist(), m, np.stack([uu, 1 - vv], -1).reshape(-1, 2), True)
    facing = np.array([p.normal for p in o.data.polygons]); mids = np.array([p.center for p in o.data.polygons])
    if ((eye.at - mids) * facing).sum(1).mean() < 0:
        o.data.flip_normals()
    where = seen(X)

    def edge(points, count=40):
        near = [((where - p) ** 2).sum(-1).argmin() for p in line_through(points, count)]
        return X.reshape(-1, 3)[near]
    return tag(o, light="vertex", clean=2), edge


def tassels(edge, length=.075, every=.013, material=None, seed=1, lean=(0, 0, -1), width=.0042, sway=.18, drop=.35):
    """A blanket's fringe along a run of points: twisted yarn, uneven, starting out along `lean` and falling with
    its own weight; ends thin out."""
    r = np.random.default_rng(seed)
    e = np.array(edge, float)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(e, axis=0), axis=1))])
    v, f, uv = [], [], []
    turn, rings = 5, 7
    drift = 0.0
    for s in np.arange(every / 2, L[-1], every):
        p = np.array([np.interp(s + r.normal() * every * .2, L, e[:, k]) for k in range(3)])
        side = np.array([np.interp(min(L[-1], s + .02), L, e[:, k]) - np.interp(max(0, s - .02), L, e[:, k]) for k in range(3)])
        side /= np.linalg.norm(side) + 1e-9
        drift = .7 * drift + r.normal(0, sway)
        way = np.array(lean, float) + side * drift + r.normal(0, .05, 3); way /= np.linalg.norm(way)
        ln = length * r.uniform(.72, 1.15); fat = width * r.uniform(.8, 1.2); bend = r.normal(0, .012); spin = r.random() * 6
        path = [p + way * ln * t + np.array([0, 0, -1]) * ln * drop * t * t + side * bend * math.sin(t * 3.0) for t in np.linspace(0, 1, rings)]
        k0 = len(v)
        nrm = np.cross(side, way); nrm /= np.linalg.norm(nrm) + 1e-9
        for j, c in enumerate(path):
            t = j / (rings - 1)
            q = fat * (1.15 - .35 * t) * (1.25 if j == 1 else 1) * (.35 if j == rings - 1 else 1)
            for a in range(turn):
                b = a / turn * 2 * math.pi + spin + t * 2.4
                v.append(c + (side * math.cos(b) + nrm * math.sin(b)) * q); uv.append((a / turn * .02 + .2 * r.random(), t * .2))
        f += [(k0 + j * turn + a, k0 + j * turn + (a + 1) % turn, k0 + (j + 1) * turn + (a + 1) % turn, k0 + (j + 1) * turn + a) for j in range(rings - 1) for a in range(turn)]
    o = mesh_obj("tassels", v, f, material, uv, True)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    return tag(o, light="vertex")
