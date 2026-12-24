"""Plants, drawn leaf by leaf as small curved meshes and lit in their vertices.

Every function builds at the origin (standing on z = 0), takes a `seed`, and returns a list of
objects for core.move(). Sizes are in metres; `h` is the height of the greenery above the floor or
the rim it grows from, so a potted plant stands `pot height + h` tall.

Indoors:   vase_stems   sprigs of small leaves in a vase (kitchen island, coffee tables)
           bushy_pot    a round bushy plant in a small pot (benches, sideboards); `leaf` sets its look
           strappy_pot  arching strap leaves in a pot (kitchen sill); low and stiff makes a succulent
           palm_pot     a feathery palm in a big round pot (patio, corners of rooms)
Garden:    strap_clump  liriope and agapanthus along paths      shrub       round leafy bush
           small_tree   several thin stems, airy crown           frangipani  the one in the backyard
           palm_tree    a tall palm                              big_tree    soft shape for far away
           lawn         turf with real blades near a point       pot         an empty pot with soil
Drawn:     bush         round bush of drawn sprigs (dense, cheap) leafy_tree  thin stems, a full crown of sprigs
           tufts        grass from drawn tufts                   limb        one branch with bark you can see
           rosette      big wet leaves round a branch tip        foliage     a picture of far trees, for Eye.hang()
           cane_palm    a potted palm, leaflet by leaflet        tall_palm   a palm against the sky
           crown        one near tree against the sky, for Eye.hang()
           straps       a spray of long blades, added to a mesh  glazed_pot  a big dark pot with a sheen

`green` picks a palette from GREENS or is an sRGB tuple. Leaves are double-sided and never shiny
unless `wet=True` (outdoors in the rain)."""

from __future__ import annotations

import math

import bpy
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter

from kw3d import tex
from kw3d.core import lathe, link, mat, mesh_obj, move, tag, tube

GREENS = {
    "leaf": (0.29, 0.34, 0.20),      # the soft olive green of the vases and pots
    "deep": (0.20, 0.26, 0.17),      # palms, garden straps
    "shrub": (0.33, 0.36, 0.19),     # small-leaved bushes that glow yellow when lit from below
    "grey": (0.30, 0.33, 0.28),      # eucalyptus and olive sprigs
    "far": (0.13, 0.155, 0.14),      # trees beyond the fence
}


# -- leaf texture and materials ------------------------------------------------------------------------


@tex.cached
def leaf_sheet(color, veins=0.5, seed=3, columns=8, w=1024, h=256):
    """Eight leaves side by side, stalk at the bottom: each a slightly different green, with a pale
    midrib, side veins and a few brush strokes."""
    r = tex.rng(seed)
    out = np.zeros((h, w, 3))
    cw = w // columns
    t = 1 - np.arange(h)[:, None] / h
    x = np.abs(np.arange(cw)[None, :] / cw - 0.5) * 2
    for i in range(columns):
        k = r.random()
        c = np.asarray(color) * (0.80 + 0.42 * r.random()) * (1 + (k - 0.5) * np.array([0.30, 0.05, -0.25]))
        shade = 0.82 + 0.30 * t ** 0.8 - 0.10 * x ** 2
        rib = np.exp(-(x / 0.07) ** 2) * (1 - 0.7 * t)
        side = 0.5 + 0.5 * np.cos((t * 9 - x * 1.1) * 2 * np.pi)
        lines = side ** 12 * (1 - x) * veins
        brush = tex.fbm(h, cw, 4, 6, 4, seed + i) - 0.5
        out[:, i * cw:(i + 1) * cw] = c * (shade * (1 + 0.35 * brush))[..., None] + \
            np.array([0.95, 1.0, 0.62]) * ((rib * 0.10 + lines * 0.05))[..., None]
    return out


def _green(green):
    return GREENS[green] if isinstance(green, str) else tuple(green)


def leaf_mat(green="leaf", wet=False, veins=0.5):
    c = _green(green)
    return mat(f"leaf-{c}-{int(wet)}-{veins}", (1, 1, 1), 0.38 if wet else 0.7, image=leaf_sheet(c, veins), double=True)


def bark_mat(color=(0.24, 0.20, 0.17)):
    return mat(f"bark-{color}", (1, 1, 1), 0.85, image=tex.concrete(color, 27, 512, 0.45))


# -- drawn leaves -----------------------------------------------------------------------------------------


def _leaf_shape(x, y, a, L, W, bend=0.0, n=9, fat=0.8):
    """The two halves and the midrib of a leaf from (x, y), setting out at angle `a` (radians, y down)."""
    t = np.linspace(0, 1, n)
    b = a + bend * t
    cx = x + np.concatenate([[0], np.cumsum(np.cos(b[1:]))]) * L / (n - 1)
    cy = y + np.concatenate([[0], np.cumsum(np.sin(b[1:]))]) * L / (n - 1)
    w = W / 2 * np.sin(np.pi * t ** fat)
    nx, ny = -np.sin(b), np.cos(b)
    mid = list(zip(cx, cy))
    up, down = [(q[0] + i * k, q[1] + j * k) for q, i, j, k in zip(mid, nx, ny, w)], [(q[0] - i * k, q[1] - j * k) for q, i, j, k in zip(mid, nx, ny, w)]
    return mid + up[::-1], mid + down[::-1], mid


def _ink(c, k=1.0):
    return tuple(int(255 * min(1, max(0, v * k))) for v in c[:3])


@tex.cached
def sprig_sheet(color, lit=(0.62, 0.60, 0.34), leaves=11, length=0.34, ratio=0.42, seed=1, drops=0.5, size=1024):
    """Eight leafy twigs in two rows of four, stalk at the bottom, cut out by alpha. Leaves toward the tip are younger and
    catch more light; `lit` is the colour of the brightest, `drops` how many carry rain."""
    r = tex.rng(seed)
    k = 2; c = size // 4 * k
    base = np.asarray(color)
    img = Image.new("RGB", (4 * c, 2 * c), _ink(base, 0.7)); al = Image.new("L", (4 * c, 2 * c), 0)
    for cell in range(8):
        im = Image.new("RGB", (c, c), _ink(base, 0.7)); a = Image.new("L", (c, c), 0)
        d, m = ImageDraw.Draw(im), ImageDraw.Draw(a)
        lean = r.normal(0, 0.12)
        t = np.linspace(0, 1, 14)
        sx, sy = c * (0.5 + lean * t ** 1.6), c * (1.0 - 0.72 * t)
        stem = list(zip(sx, sy))
        d.line(stem, fill=_ink(base * 0.55 + 0.05), width=int(c * 0.012)); m.line(stem, fill=255, width=int(c * 0.012))
        for i in range(leaves):
            q = (i + 0.4) / leaves
            x, y = np.interp(q, t, sx), np.interp(q, t, sy)
            side = 1 if i % 2 else -1
            out = side * (1.25 - 0.75 * q) + r.normal(0, 0.22) if i < leaves - 1 else r.normal(0, 0.2)
            ang = -math.pi / 2 + out
            L = c * length * (0.75 + 0.45 * r.random()) * (1.1 - 0.35 * q)
            A, B, mid = _leaf_shape(x, y, ang, L, L * ratio * (0.8 + 0.4 * r.random()), side * r.normal(0.35, 0.3))
            g = r.random() * (0.35 + 0.65 * q)
            tone = base * (0.62 + 0.75 * r.random()) * (1 - g ** 2) + np.asarray(lit) * g ** 2
            for part, f in ((A, 1.14 if side > 0 else 0.80), (B, 0.80 if side > 0 else 1.14)):
                d.polygon(part, fill=_ink(tone, f)); m.polygon(part, fill=255)
            d.line(mid[:-1], fill=_ink(tone * 1.35 + 0.03), width=max(1, int(c * 0.004)))
            for _ in range(r.poisson(drops)):
                j = r.integers(2, 7); s = c * 0.0045 * (0.7 + r.random())
                px, py = mid[j][0] + r.normal(0, L * ratio * 0.12), mid[j][1] + r.normal(0, L * ratio * 0.12)
                d.ellipse([px - s, py - s, px + s, py + s], fill=(236, 230, 205))
        at = (cell % 4 * c, cell // 4 * c)
        img.paste(im, at); al.paste(a, at)
    out = img.resize((4 * c // k, 2 * c // k), Image.LANCZOS); out.putalpha(al.resize(out.size, Image.LANCZOS))
    return out


@tex.cached
def frond_sheet(color, lit=(0.60, 0.60, 0.32), leaflets=26, spread=0.94, ratio=0.075, sweep=1.05, seed=1, bright=0.3, size=1024):
    """Four palm fronds side by side, stalk at the bottom, cut out by alpha: slender leaflets in two combs along a pale rib,
    a `bright` share of them turned to the light. `spread` is how much of the card's half width the longest reach, `sweep`
    their angle to the rib at the foot (radians)."""
    r = tex.rng(seed); k = 2
    c, H = size // 4 * k, size // 2 * k
    base, hi = np.asarray(color), np.asarray(lit)
    img = Image.new("RGB", (4 * c, H), _ink(base, 0.7)); al = Image.new("L", (4 * c, H), 0)
    for cell in range(4):
        im = Image.new("RGB", (c, H), _ink(base, 0.7)); a = Image.new("L", (c, H), 0)
        d, m = ImageDraw.Draw(im), ImageDraw.Draw(a)
        todo = []
        for i in range(leaflets):
            q = 0.13 + 0.86 * (i + r.random() * 0.4) / leaflets
            for side in (-1, 1):
                ang = sweep * (1 - 0.72 * q ** 1.4) + r.normal(0, 0.06)
                L = c / 2 * spread * (0.42 + 0.58 * math.sin(math.pi * min(1, 0.10 + 0.95 * q) ** 0.9)) * (0.82 + 0.25 * r.random()) / max(0.35, math.sin(ang) + 0.12)
                todo.append((q, side, ang, L))
        r.shuffle(todo)
        for q, side, ang, L in todo:
            y = H * (1 - 0.86 * q); L = min(L, (y - H * 0.01) / max(0.2, math.cos(ang * 0.8)))
            A, B, mid = _leaf_shape(c / 2, y, -math.pi / 2 + side * ang, L, max(c * 0.018, L * ratio * (0.8 + 0.5 * r.random())), side * r.normal(0.22, 0.10), 9, 0.62)
            g = 0.55 + 0.45 * r.random() if r.random() < bright else 0.25 * r.random()
            tone = base * (0.60 + 0.75 * r.random()) * (1 - g) + hi * g
            d.polygon(A, fill=_ink(tone, 1.15)); d.polygon(B, fill=_ink(tone, 0.72)); m.polygon(A, fill=255); m.polygon(B, fill=255)
        for q in (d, m):
            q.line([(c / 2, H), (c / 2, H * 0.12)], fill=255 if q is m else _ink(base * 1.3 + 0.06), width=max(2, int(c * 0.014)))
        img.paste(im, (cell * c, 0)); al.paste(a, (cell * c, 0))
    out = img.resize((size, size // 2), Image.LANCZOS); out.putalpha(al.resize(out.size, Image.LANCZOS))
    return out


@tex.cached
def tuft_sheet(color, tip=(0.42, 0.42, 0.20), blades=15, seed=1, w=1024, h=256, fat=1.0, lean=0.30):
    """Eight tufts of grass side by side, dark at the root, cut out by alpha."""
    r = tex.rng(seed); k = 2
    base = np.asarray(color)
    img = Image.new("RGB", (w * k, h * k), _ink(base, 0.6)); al = Image.new("L", (w * k, h * k), 0)
    c, H = w * k // 8, h * k
    for cell in range(8):
        im = Image.new("RGB", (c, H), _ink(base, 0.6)); a = Image.new("L", (c, H), 0)
        d, m = ImageDraw.Draw(im), ImageDraw.Draw(a)
        for i in range(blades):
            x = c * (0.14 + 0.72 * r.random()); L = H * (0.45 + 0.52 * r.random()); ang = r.normal(0, lean); W = c * 0.045 * fat * (0.7 + 0.6 * r.random())
            t = np.linspace(0, 1, 9); b = ang + ang * 1.5 * t ** 1.5
            cx, cy = x + np.cumsum(np.sin(b)) * L / 9, H - np.cumsum(np.cos(b)) * L / 9
            cx = cx - max(0, cx.max() - c * 0.97) + max(0, c * 0.03 - cx.min())      # stay inside the cell
            wd = W * (1 - t) ** 0.7
            g = (i / blades) * r.random() ** 0.7; dim = 0.55 + 0.75 * r.random()
            for j in range(8):
                tone = (base * dim * (0.40 + 1.1 * t[j]) * (1 - g * t[j]) + np.asarray(tip) * g * t[j])
                q = [(cx[j] - wd[j], cy[j]), (cx[j] + wd[j], cy[j]), (cx[j + 1] + wd[j + 1], cy[j + 1]), (cx[j + 1] - wd[j + 1], cy[j + 1])]
                d.polygon(q, fill=_ink(tone)); m.polygon(q, fill=255)
        img.paste(im, (cell * c, 0)); al.paste(a, (cell * c, 0))
    out = img.resize((w, h), Image.LANCZOS); out.putalpha(al.resize((w, h), Image.LANCZOS))
    return out


@tex.cached
def wet_leaf_sheet(color, lit=(0.62, 0.62, 0.30), shine=0.5, drops=34, seed=2, w=1024, h=512):
    """Eight big leaves side by side, stalk at the bottom, wet: one half turned to the light, a pale midrib, veins that
    bow toward the tip, broken streaks of shine and beads of rain. Two of them are young and yellow-green."""
    r = tex.rng(seed); cw = w // 8
    out = np.zeros((h, w, 3))
    t = 1 - (np.arange(h)[:, None] + 0.5) / h
    x = ((np.arange(cw)[None, :] + 0.5) / cw - 0.5) * 2
    for i in range(8):
        young = 0.60 if i in (2, 5) else 0.12 * r.random()
        c = np.asarray(color) * (0.72 + 0.5 * r.random()) * (1 - young) + np.asarray(lit) * young
        half = np.where(x * (1 if i % 2 else -1) > 0, 1.22, 0.78)
        tone = half * (0.80 + 0.35 * t) * (1 - 0.18 * np.abs(x)) * (1 + 0.5 * (tex.fbm(h, cw, 5, 3, 4, seed + i) - 0.5))
        rib = np.exp(-(x / 0.045) ** 2) * (1 - 0.6 * t)
        vein = (0.5 + 0.5 * np.cos((t * 13 - np.abs(x) ** 1.4 * 1.6) * 2 * np.pi)) ** 16 * (1 - np.abs(x))
        a = c * tone[..., None] + np.array([0.80, 0.85, 0.52]) * (rib * 0.16 + vein * 0.05)[..., None]
        n = tex.fbm(h, cw, 9, 2, 4, seed + 50 + i)
        streak = np.exp(-((np.abs(x) - 0.42 - 0.3 * (n - 0.5)) / (0.02 + 0.08 * np.clip((n - 0.5) * 5, 0, 1))) ** 2) * np.clip((n - 0.53) * 7, 0, 1) * (x * (1 if i % 2 else -1) > 0)
        a = a + np.array([0.95, 0.94, 0.80]) * (streak * shine)[..., None]
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for _ in range(drops):
            px, py, s = cw * (0.5 + r.normal(0, 0.17)), h * r.random(), 0.8 + 1.5 * r.random() ** 2
            d.ellipse([px - s, py - s * 1.6, px + s, py + s * 1.6], fill=(238, 232, 205))
        out[:, i * cw:(i + 1) * cw] = np.asarray(im, np.float32) / 255
    return out


@tex.cached
def paddle_sheet(color, lit=(0.46, 0.42, 0.20), rim=(0.62, 0.55, 0.32), drops=9, seed=2, w=1024, h=512):
    """Eight matt paddle leaves side by side (shape "paddle"), stalk at the bottom: a pale midrib, side veins with a darker fold
    beside each, a thin lit edge on one side, and a few beads of rain lying along the veins."""
    r = tex.rng(seed); cw = w // 8
    out = np.zeros((h, w, 3))
    t = 1 - (np.arange(h)[:, None] + 0.5) / h
    x = ((np.arange(cw)[None, :] + 0.5) / cw - 0.5) * 2 / 0.88
    for i in range(8):
        s = 1 if i % 2 else -1
        c = np.asarray(color) * (0.70 + 0.55 * r.random()); young = (0.34 if i in (2, 5) else 0.0) + 0.10 * r.random()
        c = c * (1 - young) + np.asarray(lit) * young
        n = tex.fbm(h, cw, 5, 3, 4, seed + i)
        tone = np.where(x * s > 0, 1.16, 0.80) * (0.72 + 0.42 * t) * (1 + 0.55 * (n - 0.5))
        phase = (t * 11 - np.abs(x) ** 1.3 * 1.1) * 2 * np.pi
        vein, fold = (0.5 + 0.5 * np.cos(phase)) ** 14, (0.5 + 0.5 * np.cos(phase - 0.9)) ** 4
        rib = np.exp(-(x / 0.05) ** 2) * (1 - 0.7 * t)
        edge = np.exp(-((x * s - 0.90) / 0.07) ** 2) * np.clip((tex.fbm(h, cw, 4, 2, 3, seed + 40 + i) - 0.40) * 5, 0, 1)
        a = c * (tone * (1 - 0.20 * fold))[..., None] + np.asarray(rim) * (rib * 0.22 + vein * (1 - np.abs(x)).clip(0, 1) * 0.07 + edge * 0.42)[..., None]
        im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
        for _ in range(int(r.integers(0, 2 * drops + 1))):
            px, py, q, side = cw * (0.5 + r.normal(0, 0.18)), h * (0.1 + 0.8 * r.random()), 0.7 + 1.6 * r.random() ** 2, 1 if r.random() < 0.5 else -1
            d.line([px, py, px + side * q * 2.2, py - q * 2.4], fill=(214, 205, 176), width=max(1, int(q)))
        out[:, i * cw:(i + 1) * cw] = np.asarray(im, np.float32) / 255
    return out


@tex.cached
def plate_sheet(color=(0.20, 0.165, 0.145), light=(0.72, 0.55, 0.40), seed=6, size=512):
    """Knobbly wet bark, running along V: short plates of different tone with dark cracks round them, and here and there a wet edge
    that shines."""
    n = tex.fbm(size, size, 7, 9, 4, seed, 0.6); m = tex.fbm(size, size, 13, 9, 4, seed + 9, 0.6)
    crack = np.exp(-(np.minimum(np.abs(n - 0.5), np.abs(m - 0.5)) / 0.018) ** 2)
    plate = 0.55 + 0.9 * np.round(n * 9) / 9 * (0.7 + 0.6 * np.round(m * 7) / 7)
    e = np.clip((np.roll(n + m, 4, 1) - (n + m)) * 6, 0, 1) * np.clip((tex.fbm(size, size, 6, 5, 3, seed + 20) - 0.52) * 7, 0, 1)
    c = np.asarray(color) * (plate * (1 - 0.72 * crack))[..., None]
    return np.clip(c + np.asarray(light) * (e * 1.3)[..., None], 0, 1)


@tex.cached
def strap_sheet(color, edge=(0.66, 0.64, 0.40), shine=0.5, seed=4, w=1024, h=512):
    """Eight strap leaves side by side: a channel down the middle, a thin pale edge on the side toward the light, wet streaks."""
    r = tex.rng(seed); cw = w // 8
    out = np.zeros((h, w, 3))
    t = 1 - (np.arange(h)[:, None] + 0.5) / h
    x = ((np.arange(cw)[None, :] + 0.5) / cw - 0.5) * 2 / 0.9
    for i in range(8):
        s = 1 if i % 2 else -1
        c = np.asarray(color) * (0.65 + 0.7 * r.random())
        tone = np.where(x * s > 0, 1.18, 0.80) * (0.45 + 0.75 * t ** 0.7) * (1 + 0.35 * (tex.fbm(h, cw, 4, 8, 4, seed + i) - 0.5))
        n = tex.fbm(h, cw, 7, 2, 4, seed + 30 + i)
        rim = np.exp(-((x * s - 0.62) / 0.16) ** 2) * t ** 0.8 * np.clip((n - 0.35) * 4, 0, 1)
        gl = np.exp(-((x * s - 0.25) / 0.12) ** 2) * np.clip((n - 0.56) * 9, 0, 1) * t
        out[:, i * cw:(i + 1) * cw] = c * tone[..., None] + np.asarray(edge) * (rim * 0.55)[..., None] + np.array([0.95, 0.93, 0.80]) * (gl * shine)[..., None]
    return out


@tex.cached
def bark_sheet(color, light=(0.62, 0.46, 0.33), seed=6, size=512):
    """Rough wet bark, running along V: dark furrows between short broken plates whose edges catch the light."""
    n = tex.fbm(size, size, 5, 16, 4, seed, 0.6)
    s = tex.strokes(size, size, 1500, 90, 9, seed, math.pi / 2, 0.22)
    q = 0.55 * n + 0.45 * s
    e = np.clip((np.roll(q, 3, 1) - q) * 7, 0, 1)
    c = tex.ramp(np.clip((q - 0.30) / 0.42, 0, 1), [(0, np.asarray(color) * 0.20), (0.45, np.asarray(color) * 0.75), (1, np.asarray(color) * 1.5)])
    return c + np.asarray(light) * (e ** 1.5 * 0.8)[..., None]


def sprig_mat(green="shrub", lit=(0.62, 0.60, 0.34), leaves=11, length=0.34, ratio=0.42, seed=1, drops=0.5):
    c = _green(green)
    return mat(f"sprig-{c}-{lit}-{leaves}-{length}-{ratio}-{seed}", (1, 1, 1), 0.7, image=sprig_sheet(c, lit, leaves, length, ratio, seed, drops), double=True, alpha_image="cut", cut=4)


# -- the mesh kit: many leaves or stems at once ---------------------------------------------------------


class Greenery:
    """Collects leaves and stems as arrays, then makes one mesh of each."""

    def __init__(self, seed=1):
        self.r = np.random.default_rng(seed)
        self.v, self.f, self.uv, self.n, self.count = [], [], [], [], 0

    def leaves(self, base, heading, lift, length, width, shape="oval", seg=3, droop=0.6, fold=0.25, roll=None, curl=0.15,
               soft=0.0, centre=None):
        """N leaves. `base` (N, 3); `heading` and `lift` say where each sets out (radians round Z, and
        above the horizon); `droop` is how far it bends over along its length; `fold` raises the two halves into
        a V (None gives a flat leaf, half the faces); `soft` 0..1 turns normals outward from `centre`, so a
        bush takes light as one round thing."""
        r = self.r
        base = np.atleast_2d(np.asarray(base, float)); N = len(base)
        full = lambda a: np.broadcast_to(np.asarray(a, float), (N,)).astype(float)
        heading, lift, length, width, droop = map(full, (heading, lift, length, width, droop))
        roll = r.normal(0, 0.25, N) if roll is None else full(roll)
        curl = r.normal(0, 1, N) * curl
        t = np.linspace(0, 1, seg + 1)
        prof = {"oval": np.sin(np.pi * np.clip(t, 0.0, 1) ** 0.78) * 1.0 + 0.07 * (1 - t),
                "round": np.sin(np.pi * np.clip(t, 0.0, 1) ** 0.95) ** 0.7 + 0.07 * (1 - t),
                "paddle": np.minimum(1, 0.10 + 1.12 * t ** 0.85) * (1 - t ** 7) ** 0.75,
                "tongue": np.minimum(1, 0.50 + 1.3 * t) * (1 - t ** 5) ** 0.8,
                "strap": np.minimum(1, 0.62 + 1.3 * t) * (1 - t ** 3.2),
                "blade": (1 - t) ** 0.75,
                "needle": np.sin(np.pi * np.clip(0.12 + 0.88 * t, 0, 1)) ** 0.8}[shape]
        e = lift[:, None] - droop[:, None] * t[None, :] ** 1.25
        a = heading[:, None] + curl[:, None] * t[None, :]
        tan = np.stack([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)], -1)
        step = (tan[:, 1:] + tan[:, :-1]) / 2 * (length / seg)[:, None, None]
        p = np.concatenate([np.zeros((N, 1, 3)), np.cumsum(step, 1)], 1) + base[:, None, :]
        side = np.stack([-np.sin(a), np.cos(a), np.zeros_like(a)], -1)
        up = np.cross(tan, side)
        cr, sr = np.cos(roll)[:, None, None], np.sin(roll)[:, None, None]
        side, up = side * cr + up * sr, up * cr - side * sr
        hw = (width[:, None] / 2 * prof[None, :])[..., None]
        col = r.integers(0, 8, N)
        u0 = (col + 0.5) / 8
        flat = fold is None
        fo = 0.0 if flat else fold
        cols = 2 if flat else 3
        L, R = p - side * hw * math.cos(fo) + up * hw * math.sin(fo), p + side * hw * math.cos(fo) + up * hw * math.sin(fo)
        rows = [L, R] if flat else [L, p, R]
        us = [-0.055, 0.055] if flat else [-0.055, 0.0, 0.055]
        V = np.stack(rows, 2)[:, :-1].reshape(N, -1, 3)           # rings but the last
        V = np.concatenate([V, p[:, -1:]], 1)                      # one point at the tip
        UV = np.stack([np.stack([u0[:, None] + du * np.ones(seg)[None, :], np.broadcast_to(t[:-1], (N, seg))], -1) for du in us], 2).reshape(N, -1, 2)
        UV = np.concatenate([UV, np.stack([u0, np.full(N, 0.995)], -1)[:, None]], 1)
        nr = np.repeat(up[:, :-1, None, :], cols, 2)
        if not flat:
            nr = nr + np.stack([side * fo, side * 0, -side * fo], 2)[:, :-1]
        NR = np.concatenate([nr.reshape(N, -1, 3), up[:, -1:]], 1)
        NR = NR / (np.linalg.norm(NR, axis=-1, keepdims=True) + 1e-9)
        if soft:
            c = np.asarray(centre if centre is not None else base.mean(0))
            out = V - c; out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
            face = np.where((NR.mean(1) * out.mean(1)).sum(-1) < 0, -1.0, 1.0)     # the front looks out of the bush
            swap = face < 0
            V[swap, :-1] = V[swap, :-1].reshape(-1, seg, cols, 3)[:, :, ::-1].reshape(-1, seg * cols, 3)
            NR = NR * face[:, None, None] * (1 - soft) + out * soft
            NR = NR / (np.linalg.norm(NR, axis=-1, keepdims=True) + 1e-9)
        k = V.shape[1]
        faces = []
        for s in range(seg - 1):
            for c in range(cols - 1):
                q = s * cols + c
                faces.append((q, q + cols, q + cols + 1, q + 1))
        last = (seg - 1) * cols
        tips = [(last + c, k - 1, last + c + 1) for c in range(cols - 1)]
        off = self.count + np.arange(N)[:, None, None] * k
        if faces:
            self.f.append((np.asarray(faces)[None] + off).reshape(-1, 4))
        self.f.append((np.asarray(tips)[None] + off).reshape(-1, 3))
        self._add(V.reshape(-1, 3), UV.reshape(-1, 2), NR.reshape(-1, 3))
        return p

    def cards(self, base, heading, lift, length, width, cols=4, rows=2, droop=0.5, roll=None, soft=0.6, centre=None, seg=2, up=False):
        """N drawn sprigs or tufts: cards that set out from `base` like leaves do and bend by `droop`, each showing one
        cell of a sheet of `cols` by `rows`. `soft` turns their normals outward from `centre`, so a bush is lit as one
        round thing; `up` turns them all to the sky, as grass is."""
        r = self.r
        base = np.atleast_2d(np.asarray(base, float)); N = len(base)
        full = lambda a: np.broadcast_to(np.asarray(a, float), (N,)).astype(float)
        heading, lift, length, width, droop = map(full, (heading, lift, length, width, droop))
        roll = r.normal(0, 0.6, N) if roll is None else full(roll)
        t = np.linspace(0, 1, seg + 1)
        e = lift[:, None] - droop[:, None] * t[None, :]
        tan = np.stack([np.cos(e) * np.cos(heading)[:, None], np.cos(e) * np.sin(heading)[:, None], np.sin(e)], -1)
        p = np.concatenate([np.zeros((N, 1, 3)), np.cumsum((tan[:, 1:] + tan[:, :-1]) / 2 * (length / seg)[:, None, None], 1)], 1) + base[:, None]
        side = np.repeat(np.stack([-np.sin(heading), np.cos(heading), 0 * heading], -1)[:, None], seg + 1, 1)
        nr = np.cross(tan, side)
        cr, sr = np.cos(roll)[:, None, None], np.sin(roll)[:, None, None]
        side, nr = side * cr + nr * sr, nr * cr - side * sr
        V = np.stack([p - side * width[:, None, None] / 2, p + side * width[:, None, None] / 2], 2).reshape(N, -1, 3)
        cell = r.integers(0, cols * rows, N); flip = r.random(N) < 0.5
        u0, v0 = (cell % cols) / cols, 1 - (cell // cols + 1) / rows
        a, b = np.where(flip, 0.99, 0.01) / cols, np.where(flip, 0.01, 0.99) / cols
        UV = np.stack([np.stack([u0 + a, u0 + b], 1)[:, None].repeat(seg + 1, 1), np.broadcast_to((v0[:, None] + (0.004 + 0.99 * t) / rows)[..., None], (N, seg + 1, 2))], -1).reshape(N, -1, 2)
        NR = np.repeat(nr, 2, 1)
        if up:
            NR = np.zeros_like(V); NR[..., 2] = 1
        elif soft:
            c = np.asarray(centre if centre is not None else base.mean(0))
            out = V - c; out /= np.linalg.norm(out, axis=-1, keepdims=True) + 1e-9
            face = np.where((NR.mean(1) * out.mean(1)).sum(-1) < 0, -1.0, 1.0)
            swap = face < 0
            V[swap] = V[swap].reshape(-1, seg + 1, 2, 3)[:, :, ::-1].reshape(-1, 2 * seg + 2, 3)
            NR = NR * face[:, None, None] * (1 - soft) + out * soft
            NR /= np.linalg.norm(NR, axis=-1, keepdims=True) + 1e-9
        q = np.array([(2 * s, 2 * s + 2, 2 * s + 3, 2 * s + 1) for s in range(seg)])
        self.f.append((q[None] + self.count + np.arange(N)[:, None, None] * (2 * seg + 2)).reshape(-1, 4))
        self._add(V.reshape(-1, 3), UV.reshape(-1, 2), NR.reshape(-1, 3))

    def fronds(self, paths, width, hang=0.35, cols=4):
        """Drawn palm fronds laid along `paths` (N, K, 3): each a strip folded along its rib, its sides hanging down by
        `hang` of its half width. `width` is one number or one per frond."""
        r = self.r
        p = np.asarray(paths, float); N, K = p.shape[:2]
        w = np.broadcast_to(np.asarray(width, float), (N,))[:, None, None] / 2
        t = np.gradient(p, axis=1); t /= np.linalg.norm(t, axis=2, keepdims=True) + 1e-9
        out = p[:, -1] - p[:, 0]; a = np.arctan2(out[:, 1], out[:, 0])
        side = np.repeat(np.stack([-np.sin(a), np.cos(a), 0 * a], 1)[:, None], K, 1)
        up = np.cross(t, side); up *= np.sign(up[..., 2:] + 1e-6)
        low = up * hang * w
        V = np.stack([p - side * w - low, p, p + side * w - low], 2).reshape(N, -1, 3)
        NR = np.stack([up - side * 0.5, up, up + side * 0.5], 2).reshape(N, -1, 3); NR /= np.linalg.norm(NR, axis=2, keepdims=True)
        v = np.linspace(0.004, 0.996, K); cell = r.integers(0, cols, N)
        UV = np.stack([(cell[:, None, None] + np.array([0.01, 0.5, 0.99])[None, None]).repeat(K, 1) / cols, np.broadcast_to(v[None, :, None], (N, K, 3))], -1).reshape(N, -1, 2)
        q = np.array([(3 * i + c, 3 * i + c + 1, 3 * i + c + 4, 3 * i + c + 3) for i in range(K - 1) for c in (0, 1)])
        self.f.append((q[None] + self.count + np.arange(N)[:, None, None] * 3 * K).reshape(-1, 4))
        self._add(V.reshape(-1, 3), UV.reshape(-1, 2), NR.reshape(-1, 3))

    def stem(self, points, r0, r1=None, sides=5):
        """A tapering stem along points (K, 3); radius from r0 to r1, or one radius per point."""
        p = np.asarray(points, float); K = len(p)
        rad = np.asarray(r0, float) if np.ndim(r0) else np.linspace(r0, r0 if r1 is None else r1, K)
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        ref = np.array([1.0, 0, 0]) if abs(t[0][2]) > 0.8 else np.array([0, 0, 1.0])
        s = np.cross(t, ref); s /= np.linalg.norm(s, axis=1, keepdims=True) + 1e-9
        b = np.cross(t, s)
        a = np.arange(sides + 1) / sides * 2 * np.pi
        ring = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * b[:, None]
        V = p[:, None] + ring * rad[:, None, None]
        L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
        UV = np.stack(np.broadcast_arrays(a[None, :] / (2 * np.pi) * 0.4, L[:, None] * 2.0), -1)
        i, j = np.meshgrid(np.arange(K - 1), np.arange(sides), indexing="ij")
        q = (i * (sides + 1) + j).ravel()
        self.f.append(np.stack([q, q + 1, q + sides + 2, q + sides + 1], 1) + self.count)
        self._add(V.reshape(-1, 3), UV.reshape(-1, 2), ring.reshape(-1, 3))
        return self

    def _add(self, v, uv, n):
        self.v.append(v); self.uv.append(uv); self.n.append(n); self.count += len(v)

    def mesh(self, name, material, light="vertex"):
        """One object of everything collected (None if there is nothing)."""
        if not self.count:
            return None
        v, uv, n = np.concatenate(self.v), np.concatenate(self.uv), np.concatenate(self.n)
        tot = np.concatenate([np.full(len(f), f.shape[1]) for f in self.f])
        idx = np.concatenate([f.ravel() for f in self.f])
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(v)); me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.loops.add(len(idx)); me.loops.foreach_set("vertex_index", idx.astype(np.int32))
        me.polygons.add(len(tot))
        me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32))
        me.update(calc_edges=True)
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", uv[idx].astype(np.float32).ravel())
        me.polygons.foreach_set("use_smooth", [True] * len(tot))
        me.normals_split_custom_set_from_vertices(n.astype(np.float32).tolist())
        me.materials.append(material)
        return tag(link(bpy.data.objects.new(name, me)), light=light)


def _bend(p0, direction, length, k=6, sag=0.0, wobble=0.0, r=None):
    """Points of a stem that sets out along `direction`, sags (negative reaches up) and wanders."""
    d = np.asarray(direction, float); d = d / np.linalg.norm(d)
    p = [np.asarray(p0, float)]
    w = r.normal(0, wobble, (k, 3)) if r is not None and wobble else np.zeros((k, 3))
    for i in range(k):
        d = d + np.array([0, 0, -sag / k]) + w[i]; d /= np.linalg.norm(d)
        p.append(p[-1] + d * length / k)
    return np.array(p)


def _along(pts, t):
    """Point and unit direction at fraction t of a polyline."""
    x = np.clip(t, 0, 1) * (len(pts) - 1); i = np.minimum(int(x), len(pts) - 2)
    d = pts[i + 1] - pts[i]
    return pts[i] + d * (x - i), d / (np.linalg.norm(d) + 1e-9)


def _angles(d):
    return math.atan2(d[1], d[0]), math.asin(np.clip(d[2] / (np.linalg.norm(d) + 1e-9), -1, 1))


# -- pots ------------------------------------------------------------------------------------------------


def pot(r=0.09, h=0.14, style="taper", color=(0.30, 0.29, 0.29), rough=0.6, soil=True):
    """An open pot, origin under its middle. `style`: taper (straight, wider at the top), round (the
    patio's big glazed pots), bowl, square (a concrete cube). Returns [pot, soil]."""
    m = mat(f"pot-{color}-{rough}", (1, 1, 1), rough, image=tex.concrete(color, 23, 512, 0.10))
    if style == "square":
        w = r * 2; t = 0.03
        o = []
        from kw3d.core import box
        o.append(box("pot-body", (w, w, h - 0.02), (0, 0, 0), m, 0.008, base=True))
        for sx, sy, x, y in ((w, t, 0, -w / 2 + t / 2), (w, t, 0, w / 2 - t / 2), (t, w, -w / 2 + t / 2, 0), (t, w, w / 2 - t / 2, 0)):
            o.append(box("pot-rim", (sx, sy, 0.05), (x, y, h - 0.045), m, 0.006, base=True))
        rim, lip = w * 0.45, h - 0.018
    else:
        out = {"taper": [(0.70, 0), (0.74, 0.02), (0.97, 0.94), (1.0, 0.97)],
               "round": [(0.62, 0), (0.70, 0.02), (0.88, 0.16), (0.985, 0.40), (1.0, 0.62), (0.965, 0.84), (0.93, 0.93), (0.95, 0.975)],
               "bowl": [(0.45, 0), (0.52, 0.02), (0.80, 0.25), (0.96, 0.62), (1.0, 0.95)]}[style]
        t = max(0.006, r * 0.09)
        prof = [(0, 0)] + [(a * r, b * h) for a, b in out] + [(out[-1][0] * r - t * 0.3, h), (out[-1][0] * r - t, h), (out[-1][0] * r - t * 1.15, h * 0.80), (0, h * 0.80)]
        o = [lathe("pot", prof, (0, 0, 0), m, 40 if r > 0.12 else 28)]
        rim, lip = out[-1][0] * r - t * 1.02, h * 0.92
    if soil:
        n = 5; k = 24
        rr = np.random.default_rng(int(r * 1e4))
        v = [(0, 0, lip)] + [(rim * (i + 1) / n * math.cos(a), rim * (i + 1) / n * math.sin(a), lip + rr.normal(0, r * 0.02) * (i < n - 1))
                             for i in range(n) for a in np.arange(k) / k * 2 * math.pi]
        f = [(0, 1 + j, 1 + (j + 1) % k) for j in range(k)]
        f += [(1 + i * k + j, 1 + (i + 1) * k + j, 1 + (i + 1) * k + (j + 1) % k, 1 + i * k + (j + 1) % k) for i in range(n - 1) for j in range(k)]
        o.append(mesh_obj("soil", v, f, mat("soil", (1, 1, 1), 1.0, image=tex.carpet((0.11, 0.085, 0.07), 14, 256, 0.6)), None, True))
    return o


@tex.cached
def glaze(color=(0.17, 0.155, 0.165), light=(0.42, 0.37, 0.37), seed=24, w=1024, h=512):
    """Dark glaze for a big pot, as far as a lathe unrolls it: brushed bands, soft upright shines round it, a pale worn rim."""
    band = tex.fbm(h, w, 40, 2, 4, seed); drip = tex.fbm(h, w, 2, 28, 5, seed + 1)
    img = np.asarray(color)[None, None] * (0.72 + 0.42 * band + 0.34 * (drip - 0.4))[..., None]
    u = np.arange(w)[None, :] / w
    v = 1 - np.arange(h)[:, None] / h
    s = sum(a * np.exp(-((u - c) / q) ** 2) for c, a, q in ((0.08, .5, .02), (0.13, .25, .035), (0.40, .5, .018), (0.46, .3, .03), (0.66, .45, .02), (0.90, .45, .022), (0.95, .22, .03)))
    s = s * np.exp(-((v - 0.62) / 0.26) ** 2) * (0.55 + 0.9 * drip)
    return img + (np.asarray(light) - img) * np.clip(s, 0, 1)[..., None]


def glazed_pot(r=0.29, h=0.56, rim=(0.46, 0.41, 0.42), color=(0.17, 0.155, 0.165), turn=0.0):
    """The patio's big round pot in a dark shining glaze, its rim drawn in light. [pot, soil, rim line]"""
    m = mat(f"glaze-{color}", (1, 1, 1), 0.38, image=glaze(color))
    o = pot(r, h, "round")
    o[0].data.materials[0] = m
    uv = o[0].data.uv_layers["UVMap"].data
    k = 1 / (h * 1.12)                                      # the outside of the pot takes the whole sheet
    for l in uv:
        l.uv = (l.uv[0], min(1.0, max(0.0, (l.uv[1] - r * 0.62) * k)))
    line = tube("pot-rim-line", [(math.cos(a) * r * 0.945, math.sin(a) * r * 0.945, h * 0.992) for a in np.arange(36) / 36 * 2 * math.pi], 0.0032, mat(f"rim-{rim}", (0, 0, 0), 1.0, emit=rim, emit_strength=1.0), 4, smooth_path=False, cyclic=True)
    line.visible_diffuse = line.visible_shadow = False
    tag(line, light="none", nolight=1)
    return move(o + [line], (0, 0, 0), turn)


def _potted(make, r, h, style, color, rough=0.6):
    """Greenery standing in a pot; `make(z)` builds it with its foot at height z."""
    return pot(r, h, style, color, rough) + make(h * 0.92)


# -- indoors -----------------------------------------------------------------------------------------------


def _sprigs(g, wood, foot, n, h, spread, leaf, r, twigs=5, per_twig=9, bare=0.35, up=0.95, neck=None, shape="oval"):
    """Stems that fan out of one spot, each with twigs carrying pairs of leaves."""
    for i in range(n):
        a = (i + r.random() * 0.8) / n * 2 * math.pi
        out = spread * (0.35 + 0.65 * r.random()) if i else 0.1 * spread
        H = h * (0.72 + 0.28 * r.random())
        d = np.array([math.cos(a) * out, math.sin(a) * out, H * up])
        p0 = np.asarray(foot) + np.array([math.cos(a + 2.6), math.sin(a + 2.6), 0]) * (neck or 0) * 0.6
        main = _bend(p0, d, np.linalg.norm(d) * 1.02, 7, 0.12, 0.05, r)
        wood.stem(main, h * 0.0075, h * 0.003, 4)
        for j in range(twigs + 1):
            if j < twigs:
                t = bare + (1 - bare) * (j + r.random() * 0.6) / twigs
                q, dd = _along(main, t)
                b = r.random() * 2 * math.pi
                td = dd + np.array([math.cos(b), math.sin(b), 0.15]) * (0.8 + 0.3 * r.random())
                tw = _bend(q, td, h * (0.20 + 0.14 * r.random()) * (1.1 - 0.35 * t), 4, -0.10, 0.06, r)
                wood.stem(tw, h * 0.003, h * 0.0015, 3)
            else:
                tw = main[-4:]
            m = per_twig
            ts = np.linspace(0.15, 1.0, m)
            base, head, lift = [], [], []
            for k, tt in enumerate(ts):
                q, dd = _along(tw, tt)
                hd, el = _angles(dd)
                s = (1 if k % 2 else -1) * (0.35 if k == m - 1 else 1.0)
                base.append(q); head.append(hd + s * (0.95 + r.normal() * 0.2)); lift.append(el * 0.6 + 0.25 + r.normal() * 0.25)
            g.leaves(base, head, lift, leaf[0] * (0.7 + 0.5 * r.random(m)), leaf[1] * (0.75 + 0.45 * r.random(m)), shape, 3, 0.45, 0.22)


def vase(r=0.05, h=0.12, style="jar", color=None):
    """A vase. style 'jar' (shoulders and a neck), 'round' or 'tube'. `color` None makes it clear glass
    with water in it; a colour makes it solid."""
    shape = {"jar": [(0.86, 0), (0.97, 0.04), (1.0, 0.12), (1.0, 0.60), (0.92, 0.72), (0.66, 0.84), (0.62, 0.92), (0.70, 1.0)],
             "round": [(0.55, 0), (0.75, 0.05), (0.97, 0.28), (1.0, 0.45), (0.90, 0.72), (0.72, 0.92), (0.74, 1.0)],
             "tube": [(0.9, 0), (1.0, 0.03), (1.0, 1.0)]}[style]
    out = [(0, 0)] + [(a * r, b * h) for a, b in shape]
    t = max(0.0022, r * 0.05)
    inn = [(a * r - t, max(b * h, t)) for a, b in shape[::-1]] + [(0, t)]
    if color is not None:
        return [lathe("vase", out + inn, (0, 0, 0), mat(f"vase-{color}", color, 0.32, 0.1), 32)]
    g = lathe("vase", out + inn, (0, 0, 0), mat("clear-glass", (0.8, 0.82, 0.88), 0.06, alpha=0.16, fx="glass", double=True), 32)
    w = lathe("vase-water", [(0, t * 1.5)] + [(a * r - t * 1.3, max(b * h, t * 1.5)) for a, b in shape if b <= 0.62] + [(0, 0.60 * h)], (0, 0, 0),
              mat("vase-water", (0.55, 0.60, 0.58), 0.1, alpha=0.13, fx="glass", double=True), 28)
    for o in (g, w):
        tag(o, light="none", fx="glass"); o.visible_shadow = o.visible_diffuse = False
    return [g, w]


def vase_stems(h=0.30, seed=1, spread=0.17, stems=9, leaf=(0.034, 0.017), green="leaf", vase_r=0.05, vase_h=0.12, vase_style="jar",
               vase_color=None, twigs=5):
    """Leafy sprigs in a vase. `h` is how far they rise above the rim. Clear glass by default; pass a
    `vase_color` for a solid one. Longer, thinner `leaf=(length, width)` gives olive or eucalyptus (ensuite)."""
    g, w = Greenery(seed), Greenery(seed)
    _sprigs(g, w, (0, 0, 0.012), stems, h + vase_h, spread, leaf, g.r, twigs, 9, vase_h / (h + vase_h) + 0.12, neck=vase_r * 0.6)
    return vase(vase_r, vase_h, vase_style, vase_color) + [g.mesh("vase-leaves", leaf_mat(green)), w.mesh("vase-twigs", bark_mat((0.25, 0.23, 0.15)))]


def bushy_pot(h=0.20, seed=2, width=0.28, leaf=(0.055, 0.030), green="leaf", pot_r=0.055, pot_h=0.10, pot_style="taper", pot_color=(0.33, 0.32, 0.32),
              stems=13, wet=False):
    """A round bushy plant in a small pot. Bigger leaves and fewer stems make the airy plant on the
    lounge sideboard: bushy_pot(0.34, leaf=(0.09, 0.05), stems=8)."""
    def make(z):
        g, w = Greenery(seed), Greenery(seed)
        _sprigs(g, w, (0, 0, z), stems, h, width / 2, leaf, g.r, 4, 9, 0.22, 0.92, neck=pot_r * 0.6)
        return [g.mesh("bushy-leaves", leaf_mat(green, wet)), w.mesh("bushy-twigs", bark_mat((0.22, 0.22, 0.13)))]
    return _potted(make, pot_r, pot_h, pot_style, pot_color)


def _straps(g, n, h, spread, width, r, stiff=0.4, z=0.0, foot=0.03, seg=5, fold=0.35, soft=0.0):
    """Strap leaves from one crown: inner ones upright, outer ones arching over."""
    k = (np.arange(n) + r.random(n)) / n
    a = np.arange(n) * 2.39996 + r.normal(0, 0.25, n)
    lift = 1.50 - (0.18 + 0.75 * k) * (1 - 0.35 * stiff) + r.normal(0, 0.06, n)
    droop = (0.35 + 1.75 * k) * (1.15 - stiff) + r.random(n) * 0.35
    L = np.hypot(h, spread * k) * (0.78 + 0.34 * r.random(n)) * (1 + 0.28 * droop * 0.6)
    base = np.stack([np.cos(a) * foot * k, np.sin(a) * foot * k, np.full(n, z)], 1)
    g.leaves(base, a, lift, L, width * (0.75 + 0.45 * r.random(n)), "strap", seg, droop, fold, r.normal(0, 0.3, n), 0.25, soft, (0, 0, z))


def strappy_pot(h=0.24, seed=3, spread=0.22, leaves=22, leaf_w=0.026, green="leaf", pot_r=0.065, pot_h=0.11, pot_style="taper",
                pot_color=(0.33, 0.32, 0.32), stiff=0.35, wet=False):
    """Arching strap leaves in a pot (the kitchen sill). stiff=0.95 with small h and more leaves gives the
    spiky little succulent by the hob."""
    def make(z):
        g = Greenery(seed)
        _straps(g, leaves, h, spread, leaf_w, g.r, stiff, z, pot_r * 0.35, 6)
        return [g.mesh("strap-leaves", leaf_mat(green, wet, 0.1))]
    return _potted(make, pot_r, pot_h, pot_style, pot_color)


def _frond(g, w, p, leaflets, L, width, r, sag=0.9, start=0.22, seg=3):
    """A feather leaf: a midrib along points p with drooping leaflets on both sides."""
    w.stem(p, 0.0075 * L ** 0.5, 0.0022, 4)
    t = np.linspace(start, 0.995, leaflets)
    pos, hd, el = [], [], []
    for tt in t:
        q, d = _along(p, tt); a, e = _angles(d); pos.append(q); hd.append(a); el.append(e)
    pos, hd, el = np.array(pos), np.array(hd), np.array(el)
    s = (t - start) / (1 - start)
    size = L * (0.55 + 0.45 * np.sin(np.pi * np.clip(s * 0.85 + 0.12, 0, 1))) * (1 - 0.35 * s ** 4)
    for side in (1, -1):
        sweep = 1.05 - 0.75 * s ** 1.5
        n = len(t)
        g.leaves(pos, hd + side * (sweep + r.normal(0, 0.07, n)), el * (0.35 + 0.65 * s) + 0.28 + r.normal(0, 0.08, n), size * (0.85 + 0.3 * r.random(n)),
                 width, "needle", seg, sag * (0.7 + 0.6 * r.random(n)), 0.30, side * 0.25, 0.12)


def palm_pot(h=1.25, seed=4, spread=0.85, fronds=17, leaflets=16, green="deep", pot_r=0.27, pot_h=0.52, pot_style="round", pot_color=(0.19, 0.18, 0.19),
             wet=False, leaf_w=0.026):
    """A feathery cane palm in a big round pot, as on the patio. About 500 faces per frond."""
    def make(z):
        g, w = Greenery(seed), Greenery(seed); r = g.r
        for i in range(fronds):
            k = (i + 0.5) / fronds
            a = i * 2.39996 + r.normal() * 0.2
            lift = 1.45 - 0.62 * k + r.normal() * 0.05
            L = h * (1.0 + 0.22 * r.random()) * (1.02 - 0.30 * k)
            f = pot_r * 0.42 * k ** 0.5
            p = _bend((math.cos(a) * f, math.sin(a) * f, z), (math.cos(a) * math.cos(lift) * spread / 0.85, math.sin(a) * math.cos(lift) * spread / 0.85, math.sin(lift)),
                      L, 9, 0.45 + 0.75 * k, 0.03, r)
            _frond(g, w, p, leaflets, h * 0.34, leaf_w, r, 0.9, 0.30)
        return [g.mesh("palm-leaves", leaf_mat(green, wet, 0.0)), w.mesh("palm-stems", mat("palm-stem", (0.24, 0.27, 0.15), 0.6))]
    return _potted(make, pot_r, pot_h, pot_style, pot_color, 0.35)


# -- the garden --------------------------------------------------------------------------------------------


def strap_clump(h=0.45, seed=5, spread=0.45, leaves=46, leaf_w=0.030, green="deep", stiff=0.15, wet=True, seg=4):
    """A clump of arching strap leaves growing from the ground."""
    g = Greenery(seed)
    _straps(g, leaves, h, spread, leaf_w, g.r, stiff, 0.0, spread * 0.22, seg)
    return [g.mesh("clump", leaf_mat(green, wet, 0.1))]


def shrub(h=0.8, seed=6, width=0.8, leaves=900, leaf=(0.055, 0.032), green="shrub", stems=7, wet=True, seg=2, flare=0.75, fold=0.22):
    """A round bush of small leaves on thin stems, airy enough to glow when a lamp stands under it.
    `flare` 0..1: how much wider the top is than the foot. fold=None halves the faces, for bushes far away."""
    g, w = Greenery(seed), Greenery(seed); r = g.r
    c = np.array([0, 0, h * 0.56])
    tips = []
    for i in range(stems * 3):
        a = r.random() * 2 * math.pi; q = r.random() ** 0.6
        end = np.array([math.cos(a) * width / 2 * q * 0.8, math.sin(a) * width / 2 * q * 0.8, h * (0.45 + 0.5 * r.random() * (1 - 0.4 * q))])
        foot = end * np.array([0.12, 0.12, 0]) + r.normal(0, 0.02 * width, 3) * (1, 1, 0)
        p = _bend(foot, end - foot + np.array([0, 0, 0.15 * h]), np.linalg.norm(end - foot), 5, 0.15, 0.08, r)
        w.stem(p, 0.009 * h ** 0.5, 0.002, 4); tips.append(p)
    # leaves gather on a lumpy shell and thin out inside
    d = r.normal(0, 1, (leaves, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    lump = 1 + 0.14 * np.sin(d[:, 0] * 5 + seed) + 0.12 * np.sin(d[:, 1] * 6 + d[:, 2] * 4 + seed * 2)
    rad = (0.45 + 0.55 * r.random(leaves) ** 0.45) * lump
    q = d * rad[:, None] * np.array([width / 2, width / 2, h * 0.46])
    q[:, :2] *= (1 - flare * 0.45 + flare * 0.45 * np.clip(q[:, 2:] / (h * 0.46) + 1, 0, 1))
    q += c
    keep = q[:, 2] > 0.03; q, d = q[keep], d[keep]; n = len(q)
    g.leaves(q, np.arctan2(d[:, 1], d[:, 0]) + r.normal(0, 0.8, n), d[:, 2] * 0.7 + 0.25 + r.normal(0, 0.45, n), leaf[0] * (0.7 + 0.6 * r.random(n)),
             leaf[1] * (0.7 + 0.6 * r.random(n)), "oval", seg, 0.5, fold, None, 0.2, 0.35, c - np.array([0, 0, h * 0.2]))
    return [g.mesh("shrub-leaves", leaf_mat(green, wet)), w.mesh("shrub-stems", bark_mat())]


def _grow(w, p0, d, length, radius, depth, r, split=2, spread=0.55, shorten=0.74, up=0.25, sides=6, k=5, wob=0.05, tips=None, taper=0.70):
    """Fork a branch `depth` times; returns the last twigs as [(points, radius)]."""
    tips = [] if tips is None else tips
    p = _bend(p0, d, length, k, -up, wob, r)
    end = radius * taper
    w.stem(p, radius, end, max(3, sides))
    if depth == 0:
        tips.append((p, end)); return tips
    dd = p[-1] - p[-2]; dd /= np.linalg.norm(dd)
    side = np.cross(dd, [0, 0, 1.0]) if abs(dd[2]) < 0.97 else np.array([1.0, 0, 0])
    side /= np.linalg.norm(side); other = np.cross(dd, side)
    turn = r.random() * 2 * math.pi
    n = split + (r.random() < 0.3)
    for i in range(n):
        a = turn + i / n * 2 * math.pi + r.normal() * 0.3
        s = spread * (0.75 + 0.5 * r.random())
        _grow(w, p[-1], dd * math.cos(s) + (side * math.cos(a) + other * math.sin(a)) * math.sin(s), length * shorten * (0.8 + 0.4 * r.random()), end * 0.92,
              depth - 1, r, split, spread, shorten, up, sides - 1, max(3, k - 1), wob, tips, taper)
    return tips


def small_tree(h=2.6, seed=7, width=1.6, stems=4, leaves=2200, leaf=(0.085, 0.05), green="shrub", clear=0.35, wet=True, bark=(0.34, 0.28, 0.22), seg=2, fold=0.2):
    """A small tree with several thin stems from the ground and an airy crown that starts at `clear` of
    its height. fold=None halves the faces, for trees far away."""
    g, w = Greenery(seed), Greenery(seed); r = g.r
    tips = []
    for i in range(stems):
        a = (i + r.random() * 0.6) / stems * 2 * math.pi
        lean = 0.12 + 0.20 * r.random()
        _grow(w, (math.cos(a) * 0.05, math.sin(a) * 0.05, 0), (math.cos(a) * lean, math.sin(a) * lean, 1), h * (clear + 0.02), 0.020 * h ** 0.7, 3, r, 2, 0.42, 0.62, 0.18, 6, 5, 0.05, tips)
    # squeeze the crown to the size asked for
    ends = np.array([p[-1] for p, _ in tips])
    c = np.array([ends[:, 0].mean(), ends[:, 1].mean(), h * (clear + 1) / 2])
    per = max(1, leaves // len(tips))
    base = []
    for p, _ in tips:
        t = r.random(per)
        q = np.array([_along(p, x)[0] for x in t]) + r.normal(0, 1, (per, 3)) * np.array([width, width, h * 0.7]) * 0.075
        base.append(q)
    q = np.concatenate(base)
    s = np.minimum(1, width / 2 / (np.linalg.norm(q[:, :2] - c[:2], axis=1) + 1e-6))
    q[:, :2] = c[:2] + (q[:, :2] - c[:2]) * s[:, None] ** 0.8
    q[:, 2] = np.clip(q[:, 2], h * clear * 0.8, h * 1.02)
    d = q - c; n = len(q)
    g.leaves(q, np.arctan2(d[:, 1], d[:, 0]) + r.normal(0, 0.9, n), r.normal(0.05, 0.45, n), leaf[0] * (0.7 + 0.6 * r.random(n)), leaf[1] * (0.7 + 0.6 * r.random(n)),
             "oval", seg, 0.6, fold, None, 0.2, 0.35, c)
    return [g.mesh("tree-leaves", leaf_mat(green, wet)), w.mesh("tree-stems", bark_mat(bark))]


@tex.cached
def petal_sheet(w=256, h=256):
    """Frangipani petal: butter yellow at the throat, warm white at the edge."""
    t = 1 - np.arange(h)[:, None] / h
    x = np.arange(w)[None, :] / w
    k = np.clip(t * 1.5 + (tex.fbm(h, w, 3, 8, 3, 5) - 0.5) * 0.18 + (x - 0.5) * 0.12, 0, 1)
    return tex.ramp(k, [(0, (0.90, 0.52, 0.14)), (0.25, (0.95, 0.72, 0.36)), (0.45, (0.94, 0.85, 0.71)), (1, (0.90, 0.85, 0.80))]) * (1.0 - 0.28 * x ** 1.5 * t)[..., None]


def petal_white():
    """Petals of a flower that is the brightest thing in its picture: they hold a little light of their own."""
    return mat("petal-white", (1, 1, 1), 0.6, image=petal_sheet(), emit="image", emit_strength=0.07, double=True)


def frangipani_flower(size=0.075, seed=1, petal=None, nu=4, nv=6):
    """One five-petalled flower facing +Z, petals overlapping like a pinwheel."""
    v, f, uv = [], [], []
    for k in range(5):
        a = k / 5 * 2 * math.pi + 0.2 * (seed % 5)
        o = len(v)
        for j in range(nv + 1):
            t = j / nv
            wd = size * 0.40 * math.sin(math.pi * min(1, 0.07 + 0.80 * t) ** 1.25) ** 0.70
            for i in range(nu + 1):
                s = i / nu - 0.5
                x = t * size * 0.56 + 0.002
                y = s * 2 * wd * 0.55 + 0.10 * size * t * t
                z = size * (0.16 * t ** 0.7 - 0.10 * t ** 3) + s * size * 0.12 * (1 - 0.3 * t) - 1.2 * s * s * size * 0.10
                v.append((x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)); uv.append((i / nu, t))
        for j in range(nv):
            for i in range(nu):
                q = o + j * (nu + 1) + i
                f.append((q, q + 1, q + nu + 2, q + nu + 1))
    return tag(mesh_obj("flower", v, f, petal or mat("petal", (1, 1, 1), 0.6, image=petal_sheet(), double=True), uv, True), light="vertex")


def frangipani(h=2.6, seed=8, width=2.6, trunk=0.06, clear=0.30, flowers=((0.1, -0.6, 0.62),), leaf=(0.30, 0.085), green="deep", per_tip=12, wet=True, depth=4,
               lean=(0.0, 0.0)):
    """The frangipani: a stubby grey trunk that forks again and again like a candelabra, a rosette of long
    leaves on every tip, and white flowers with yellow throats. `flowers` lists cluster positions as fractions of
    the crown (x and y -1..1, z 0..1 of `h`); each goes to the nearest branch tip. `clear` is where the first fork is."""
    from kw3d.core import join
    g, w = Greenery(seed), Greenery(seed); r = g.r
    first = h * clear
    tr = _bend((0, 0, 0), (lean[0], lean[1], 1), first, 7, 0, 0.025, r)
    rad = trunk * np.array([1.25, 1.05, 1.0, 0.96, 0.93, 0.90, 0.86, 0.70])
    w.stem(tr, rad, sides=12)
    tips = []
    rest = h * (0.92 - clear)
    for i in range(4):
        a = i / 4 * 2 * math.pi + 0.5 + r.normal() * 0.15
        out = width / 2 / rest * 0.62
        _grow(w, tr[-1] - np.array([0, 0, 0.8 * trunk]), (math.cos(a) * out, math.sin(a) * out, 1), math.hypot(rest, width / 2) * (0.40 if depth < 5 else 0.33), trunk * 0.60, depth - 1, r, 2, 0.46, 0.70, 0.22, 7, 5,
              0.045, tips, 0.70)
    for p, _ in tips:
        q, d = p[-1], p[-1] - p[-2]; d /= np.linalg.norm(d)
        n = per_tip
        k = (np.arange(n) + 0.5) / n
        a = np.arange(n) * 2.39996 + r.random() * 6
        lift = 1.15 - 1.35 * k + r.normal(0, 0.12, n)
        base = q - d * (k * 0.07)[:, None]
        g.leaves(base, a, lift, leaf[0] * (0.72 + 0.4 * r.random(n)) * (0.75 + 0.35 * k), leaf[1] * (0.8 + 0.3 * r.random(n)), "oval", 5, 0.75 + 0.35 * r.random(n), 0.28, None, 0.2)
    out = [g.mesh("frangipani-leaves", leaf_mat(green, wet, 0.9)), w.mesh("frangipani-wood", bark_mat((0.25, 0.205, 0.18)))]
    ends = np.array([p[-1] for p, _ in tips])
    from mathutils import Vector
    from kw3d.core import move
    fl = []
    for fx, fy, fz in flowers:
        c = ends[np.argmin(np.linalg.norm(ends - np.array([fx * width / 2, fy * width / 2, fz * h]), axis=1))]
        out_dir = Vector((c[0], c[1] - 0.6, 0.35)).normalized()
        for i in range(5):
            o = frangipani_flower(0.085 * (0.85 + 0.3 * r.random()), i)
            o.rotation_euler = (out_dir + Vector(r.normal(0, 0.35, 3))).to_track_quat("Z", "Y").to_euler()
            o.location = Vector(c) + out_dir * 0.10 + Vector(r.normal(0, 0.048, 3))
            fl.append(o)
    if fl:
        out.append(join(fl, "frangipani-flowers"))
    return out


def palm_tree(h=5.0, seed=9, frond=2.0, fronds=15, leaflets=20, green="deep", wet=False, trunk=0.09, seg=2):
    """A tall palm: bare ringed trunk and a crown of feather leaves `frond` metres long."""
    g, w, b = Greenery(seed), Greenery(seed), Greenery(seed); r = g.r
    p = _bend((0, 0, 0), (r.normal() * 0.05, r.normal() * 0.05, 1), h, 14, 0, 0.012, r)
    b.stem(p, trunk * (np.linspace(1.15, 0.8, 15) + 0.05 * (np.arange(15) % 2)), sides=8)
    for i in range(fronds):
        k = (i + 0.5) / fronds; a = i * 2.39996 + r.normal() * 0.15; lift = 1.25 - 1.35 * k
        q = _bend(p[-1], (math.cos(a) * math.cos(lift), math.sin(a) * math.cos(lift), math.sin(lift)), frond * (0.85 + 0.25 * r.random()), 8, 0.9 + 0.5 * k, 0.02, r)
        _frond(g, w, q, leaflets, frond * 0.34, frond * 0.021, r, 1.5, 0.12, seg)
    return [g.mesh("palmtree-leaves", leaf_mat(green, wet, 0.0)), w.mesh("palmtree-ribs", mat("palm-stem", (0.24, 0.27, 0.15), 0.6)), b.mesh("palmtree-trunk", bark_mat((0.22, 0.19, 0.18)))]


def big_tree(h=6.0, seed=10, width=4.0, green="far", leaves=3600, clear=0.28, leaf=None):
    """A soft tree for the distance: a dark crown of overlapping blobs, fringed with flat leaves (three faces each)."""
    g, w = Greenery(seed), Greenery(seed); r = g.r
    c0 = h * (clear + 1) / 2; hh = h * (1 - clear) / 2
    blobs = [(np.array([0, 0, c0]), 0.62)]
    for i in range(9):
        a = r.random() * 2 * math.pi; q = 0.35 + 0.35 * r.random(); z = r.random() * 1.5 - 0.75
        blobs.append((np.array([math.cos(a) * width / 2 * q, math.sin(a) * width / 2 * q, c0 + z * hh * 0.8]), 0.24 + 0.20 * r.random()))
    leaf = leaf or (width * 0.060, width * 0.036)
    nu, nv = 9, 6
    core = Greenery(seed)
    for c, s in blobs:
        R = np.array([width / 2, width / 2, hh]) * s
        n = max(20, int(leaves * s * s / sum(b[1] ** 2 for b in blobs)))
        d = r.normal(0, 1, (n, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
        q = c + d * R * (0.58 + 0.60 * r.random((n, 1)) ** 0.8)
        g.leaves(q, np.arctan2(d[:, 1], d[:, 0]) + r.normal(0, 0.9, n), d[:, 2] * 0.5 + r.normal(0, 0.5, n), leaf[0] * (0.6 + 0.8 * r.random(n)), leaf[1] * (0.6 + 0.8 * r.random(n)),
                 "oval", 2, 0.5, None, None, 0.2, 0.6, c)
        th = np.linspace(-1.45, 1.45, nv); ph = np.arange(nu + 1) / nu * 2 * np.pi
        sp = np.stack([np.cos(th)[:, None] * np.cos(ph)[None], np.cos(th)[:, None] * np.sin(ph)[None], np.repeat(np.sin(th)[:, None], nu + 1, 1)], -1)
        i, j = np.meshgrid(np.arange(nv - 1), np.arange(nu), indexing="ij"); q0 = (i * (nu + 1) + j).ravel()
        core.f.append(np.stack([q0, q0 + 1, q0 + nu + 2, q0 + nu + 1], 1) + core.count)
        core._add((c + sp * R * 0.52 * (1 + 0.10 * np.sin(sp[..., :1] * 7 + sp[..., 2:] * 5))).reshape(-1, 3), np.zeros((nv * (nu + 1), 2)), sp.reshape(-1, 3))
    w.stem(_bend((0, 0, 0), (0.05, 0, 1), c0, 5, 0, 0.03, r), 0.032 * h ** 0.9, 0.02 * h ** 0.9, 7)
    for i in range(3):
        a = i * 2.1 + r.random()
        w.stem(_bend((0, 0, h * clear * 0.75), (math.cos(a) * 0.6, math.sin(a) * 0.6, 1), hh * 1.3, 4, 0, 0.05, r), 0.017 * h ** 0.9, 0.006 * h, 5)
    c = _green(green)
    return [g.mesh("bigtree-leaves", leaf_mat(green, False, 0.0)), core.mesh("bigtree-core", mat(f"tree-core-{c}", tuple(x * 0.62 for x in c), 1.0)), w.mesh("bigtree-wood", bark_mat((0.17, 0.15, 0.14)))]


# -- grass ---------------------------------------------------------------------------------------------------


@tex.cached
def turf(color=(0.17, 0.215, 0.105), seed=15, size=1024):
    """Lawn from a little way off: thousands of short upright strokes over soft patches."""
    a = tex.strokes(size, size, 9000, 26, 2.2, seed, math.pi / 2, 0.35)
    b = tex.strokes(size, size, 5000, 18, 1.6, seed + 4, math.pi / 2, 0.5)
    t = np.clip(a * 0.55 + b * 0.45 + (tex.fbm(size, size, 4, 4, 5, seed) - 0.5) * 0.5, 0, 1)
    c = np.asarray(color)
    return tex.ramp(t, [(0.2, c * 0.45), (0.5, c * 0.95), (0.62, c * np.array([1.35, 1.3, 1.15])), (0.8, c * np.array([1.9, 1.75, 1.3]))])


@tex.cached
def blade_sheet(color, w=64, h=128):
    """Grass blades: dark at the root, pale toward the tip."""
    t = 1 - np.arange(h)[:, None] / h
    k = (0.35 + 1.35 * t ** 1.2) * (0.90 + 0.20 * tex.rng(3).random(w)[None, :])
    return np.asarray(color) * k[..., None]


def lawn(w=4.0, d=4.0, near=(0.0, -2.0), seed=11, blades=14000, tall=0.05, color=(0.17, 0.215, 0.105), reach=2.2, holes=(), wet=True, ground=True):
    """Turf w by d, middle at the origin. Blades stand thickest within `reach` metres of `near` (where the
    painter's eye is closest) and thin out beyond, where the drawn turf takes over; they grow a little taller with
    distance so the far edge still looks soft. `holes` are (x, y, radius) kept nearly bare (puddles, trunks). Each blade
    is three faces: 14000 blades are 42k triangles. ground=False leaves out the flat turf."""
    r = np.random.default_rng(seed)
    pts = np.zeros((0, 2))
    while len(pts) < blades:
        q = (r.random((blades * 4, 2)) - 0.5) * (w, d)
        dist = np.hypot(q[:, 0] - near[0], q[:, 1] - near[1])
        p = 1 / (1 + (dist / reach) ** 2.4)
        for hx, hy, hr in holes:
            p = p * (0.06 + 0.94 * np.clip((np.hypot(q[:, 0] - hx, q[:, 1] - hy) - hr * 0.7) / (hr * 0.5), 0, 1))
        pts = np.concatenate([pts, q[r.random(len(q)) < p]])
    q = pts[:blades]; n = blades
    dist = np.hypot(q[:, 0] - near[0], q[:, 1] - near[1])
    g = Greenery(seed)
    clump = 0.7 + 0.6 * np.sin(q[:, 0] * 9 + np.sin(q[:, 1] * 7) * 2) * np.cos(q[:, 1] * 8) * 0.5
    g.leaves(np.c_[q, np.full(n, -0.004)], r.random(n) * 6.283, 1.45 - 0.75 * r.random(n) ** 1.4, tall * (0.55 + 0.7 * r.random(n)) * clump * (1 + 0.06 * dist),
             tall * 0.085 * (1 + 0.35 * dist), "blade", 2, 0.75 * r.random(n), None, None, 0.3, 1.0, (0, 0, -1e4))      # faces up: lit as the lawn is
    out = [g.mesh("grass-blades", mat(f"grass-{color}", (1, 1, 1), 0.5 if wet else 0.8, image=blade_sheet(tuple(round(c * 1.18, 4) for c in color)), double=True))]
    if ground:
        o = mesh_obj("lawn", [(-w / 2, -d / 2, 0), (w / 2, -d / 2, 0), (w / 2, d / 2, 0), (-w / 2, d / 2, 0)], [(0, 1, 2, 3)],
                     mat(f"turf-{color}", (1, 1, 1), 0.95, image=turf(color)))
        out.append(o)
    return out


# -- drawn foliage ---------------------------------------------------------------------------------------------


def tufts(points, tall=0.09, wide=0.13, color=(0.17, 0.215, 0.105), tip=(0.42, 0.42, 0.20), seed=11, sheet=1, blades=15, fat=1.0, lean=0.30):
    """Grass from drawn tufts standing at `points` (N, 2 or 3): two triangles each, about fifteen blades. `tall` and `wide`
    may be one number per tuft; close to the eye use fewer, fatter `blades`. `lean`: how far the
    blades fall apart."""
    g = Greenery(seed); r = g.r
    p = np.asarray(points, float); n = len(p)
    if p.shape[1] == 2:
        p = np.c_[p, np.full(n, -0.004)]
    k = 0.75 + 0.5 * r.random(n)
    turn = np.where(r.random(n) < 0.5, 1, -1) * math.pi / 2 + r.normal(0, 0.55, n)       # broadside to the painter, more or less
    g.cards(p, turn, 1.50 - 0.35 * r.random(n), np.asarray(tall) * k, np.asarray(wide) * k, 8, 1, 0.25, 0.0, 0, None, 1, True)
    m = mat(f"grass-tufts-{color}-{tip}-{blades}", (1, 1, 1), 0.8, image=tuft_sheet(color, tip, blades, sheet, fat=fat, lean=lean), double=True, alpha_image="cut", cut=8)
    o = g.mesh("grass-tufts", m)
    o.visible_diffuse = o.visible_shadow = False       # each stands in open light; the dark at the root is drawn
    return o


def bush(h=0.8, width=0.9, cards=150, size=0.30, green="shrub", lit=(0.62, 0.60, 0.34), seed=6, leaves=11, length=0.34, ratio=0.42, stems=6, flare=0.5, drops=0.5, sheet=1):
    """A dense round bush of drawn sprigs, `size` metres long each. `length` and `ratio` shape its leaves (shares of the sprig
    and of the leaf); `flare` narrows its foot. Four triangles a sprig."""
    g, w = Greenery(seed), Greenery(seed); r = g.r
    c = np.array([0, 0, h * 0.45])
    d = r.normal(0, 1, (cards, 3)); d[:, 2] = np.abs(d[:, 2]) * 1.0 - 0.35; d /= np.linalg.norm(d, axis=1, keepdims=True)
    lump = 1 + 0.16 * np.sin(d[:, 0] * 5 + seed) + 0.14 * np.sin(d[:, 1] * 6 + d[:, 2] * 4 + seed * 2)
    far = (0.35 + 0.65 * r.random(cards) ** 0.6) * lump
    tip = c + d * far[:, None] * np.array([width / 2, width / 2, h * 0.58])
    tip[:, :2] *= (1 - flare + flare * np.clip(tip[:, 2:] / (h * 0.55), 0, 1))
    head = np.arctan2(d[:, 1], d[:, 0]) + r.normal(0, 0.6, cards); lift = np.clip(0.55 + d[:, 2] * 0.7 + r.normal(0, 0.3, cards), -0.2, 1.5)
    L = size * (0.7 + 0.6 * r.random(cards))
    base = tip - np.stack([np.cos(lift) * np.cos(head), np.cos(lift) * np.sin(head), np.sin(lift)], 1) * L[:, None] * 0.8
    base[:, 2] = np.maximum(base[:, 2], 0.0)
    g.cards(base, head, lift, L, L, droop=0.5, soft=0.65, centre=(0, 0, h * 0.15))
    for i in range(stems):
        a = r.random() * 6.283
        w.stem(_bend((0.03 * math.cos(a), 0.03 * math.sin(a), 0), (math.cos(a) * width * 0.35, math.sin(a) * width * 0.35, h), h * 0.8, 5, 0.1, 0.08, r), 0.010 * h ** 0.5, 0.003, 4)
    return [g.mesh("bush-sprigs", sprig_mat(green, lit, leaves, length, ratio, sheet, drops)), w.mesh("bush-stems", bark_mat())]


def leafy_tree(h=2.6, width=1.6, cards=420, size=0.34, green="shrub", lit=(0.62, 0.60, 0.34), seed=7, stems=4, clear=0.15, thick=0.011, leaves=11, length=0.34, ratio=0.42,
               bark=(0.30, 0.27, 0.24), drops=0.4, sheet=1, fork=0.42):
    """A slim tree: `stems` thin poles that fork above `fork` of its height, clothed in drawn sprigs from `clear` of its height up."""
    g, w = Greenery(seed), Greenery(seed); r = g.r
    tips = []
    for i in range(stems):
        a = (i + r.random() * 0.6) / stems * 2 * math.pi; lean = 0.10 + 0.14 * r.random()
        _grow(w, (math.cos(a) * 0.05, math.sin(a) * 0.05, 0), (math.cos(a) * lean, math.sin(a) * lean, 1), h * fork, thick * h ** 0.7, 2, r, 2, 0.40, 0.60, 0.2, 6, 6, 0.045, tips)
    c = np.array([0, 0, h * (clear + 1) * 0.5]); hh = h * (1 - clear) / 2
    d = r.normal(0, 1, (cards, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    lump = 1 + 0.20 * np.sin(d[:, 0] * 5 + seed) + 0.18 * np.sin(d[:, 1] * 6 + d[:, 2] * 5 + seed * 2)
    tip = c + d * ((0.30 + 0.70 * r.random(cards) ** 0.6) * lump)[:, None] * np.array([width / 2, width / 2, hh])
    head = np.arctan2(d[:, 1], d[:, 0]) + r.normal(0, 0.8, cards); lift = 0.25 + d[:, 2] * 0.6 + r.normal(0, 0.4, cards)
    L = size * (0.7 + 0.6 * r.random(cards))
    base = tip - np.stack([np.cos(lift) * np.cos(head), np.cos(lift) * np.sin(head), np.sin(lift)], 1) * L[:, None] * 0.6
    g.cards(base, head, lift, L, L, droop=0.7, soft=0.65, centre=c - np.array([0, 0, hh * 0.5]))
    return [g.mesh("tree-sprigs", sprig_mat(green, lit, leaves, length, ratio, sheet, drops)), w.mesh("tree-stems", bark_mat(bark))]


def _smooth_path(pts, step):
    """Catmull-Rom through control points (x, y, z, radius), resampled about every `step` metres."""
    p = np.asarray(pts, float)
    q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(q) - 2):
        a, b, c, d = q[i - 1:i + 3]
        n = max(2, int(np.linalg.norm(c[:3] - b[:3]) / step))
        t = np.arange(n)[:, None] / n
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-1:]])


def limb(g, pts, rough=0.10, step=0.04, sides=10, wander=0.010):
    """One branch, added to the Greenery `g`: through control points (x, y, z, radius), a little crooked, with lumps and old leaf
    scars. Use bark_wet() for it."""
    r = g.r
    p = _smooth_path(pts, step); K = len(p)
    if K > 6:
        w = gaussian_filter(r.normal(0, 1, (K, 3)), (2.5, 0)); w *= np.sin(np.linspace(0, np.pi, K))[:, None] ** 0.5
        p[:, :3] += w * wander * 2.5
    rad = np.maximum(p[:, 3], 0.003)
    t = np.gradient(p[:, :3], axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    s = np.cross(t, (0.31, 0.95, 0.05)); s /= np.linalg.norm(s, axis=1, keepdims=True); b = np.cross(t, s)
    a = np.arange(sides + 1) / sides * 2 * np.pi
    lump = gaussian_filter(r.normal(0, 1, (K, sides)), (1.0, 0.7), mode=("nearest", "wrap")); lump = np.c_[lump, lump[:, :1]] / (lump.std() + 1e-9)
    ring = np.cos(a)[None, :, None] * s[:, None] + np.sin(a)[None, :, None] * b[:, None]
    V = p[:, None, :3] + ring * (rad[:, None] * (1 + rough * lump))[..., None]
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1))])
    UV = np.stack(np.broadcast_arrays(a[None] / (2 * np.pi) * max(1, round(rad.mean() * 2 * math.pi / 0.16 * 2)) * 0.5, L[:, None] * 2.6), -1)
    i, j = np.meshgrid(np.arange(K - 1), np.arange(sides), indexing="ij"); q = (i * (sides + 1) + j).ravel()
    g.f.append(np.stack([q, q + 1, q + sides + 2, q + sides + 1], 1) + g.count)
    g._add(V.reshape(-1, 3), UV.reshape(-1, 2), ring.reshape(-1, 3))
    return p[:, :3]


def bark_wet(color=(0.25, 0.20, 0.17), light=(0.62, 0.46, 0.33)):
    return mat(f"barkwet-{color}", (1, 1, 1), 0.7, image=bark_sheet(color, light))


def straps(g, x, y, h, spread, n, w=0.045, stiff=0.35, lean=0.0):
    """One clump of broad arching leaves, added to `g`, standing at (x, y)."""
    r = g.r
    k = (np.arange(n) + r.random(n)) / n
    a = np.arange(n) * 2.39996 + r.normal(0, 0.3, n)
    lift = 1.45 - (0.25 + 0.85 * k) * (1 - 0.3 * stiff) + r.normal(0, 0.10, n)
    droop = (0.5 + 1.7 * k) * (1.15 - stiff) + r.random(n) * 0.4
    L = np.hypot(h, spread * k) * (0.66 + 0.46 * r.random(n)) * (1.05 + 0.15 * droop)
    q = spread * 0.32 * np.sqrt(k)
    g.leaves(np.stack([x + np.cos(a) * q, y + np.sin(a) * q, np.zeros(n)], 1), a, lift, L, w * (0.7 + 0.5 * r.random(n)), "strap", 5, droop, 0.32, None, 0.35, 0.25, (x, y, -0.1))


def tongues(g, x, y, h, n, w=0.07, reach=0.25, curl=0.9, towards=None):
    """A clump of broad leaves with round tips at (x, y), added to `g`, each going its own way: some stand, some curl right over.
    `towards` (radians) is the side most of them lean to."""
    r = g.r
    a = r.random(n) * 6.283 if towards is None else towards + r.normal(0, 1.1, n)
    q = reach * 0.45 * np.sqrt(r.random(n)); b = r.random(n) * 6.283
    up = r.random(n)
    g.leaves(np.stack([x + np.cos(b) * q, y + np.sin(b) * q, np.zeros(n)], 1), a, 0.85 + 0.65 * up, h * (0.75 + 0.55 * r.random(n)) * (0.85 + 0.35 * up), w * (0.65 + 0.6 * r.random(n)),
             "tongue", 7, 0.7 + 2.0 * r.random(n) ** 1.5, 0.30, r.normal(0, 0.55, n), curl, 0.25, (x, y, -0.1))


def rosette(g, tip, along, n=11, length=0.5, width=0.15, low=-0.5, high=1.1, droop=1.1, seg=5, shape="oval"):
    """Long leaves whorled round a branch tip, added to the Greenery `g`: upper ones stand, lower ones hang."""
    r = g.r
    d = np.asarray(along, float); d = d / np.linalg.norm(d)
    k = (np.arange(n) + 0.5) / n
    a = np.arange(n) * 2.39996 + r.random() * 6
    lift = high + (low - high) * k + r.normal(0, 0.15, n) + 0.35 * np.cos(a - math.atan2(d[1], d[0])) * d[2]
    g.leaves(np.asarray(tip) - d * (k * 0.08)[:, None], a, lift, length * (0.70 + 0.45 * r.random(n)) * (0.72 + 0.36 * k), width * (0.8 + 0.35 * r.random(n)), shape, seg,
             droop * (0.7 + 0.6 * r.random(n)), 0.30, None, 0.25)


@tex.cached
def foliage(rect, crowns, color, lit, leaf=7.0, density=1.0, seed=1, scale=1.0, soft=0.8, trunks=(), mist=None, bark=(0.10, 0.09, 0.09), sway=0.35, gaps=0.25, glints=()):
    """Trees a long way off, drawn leaf by leaf on a clear sheet covering the picture's pixels `rect` (x0, y0, x1, y1).
    `crowns` are (cx, cy, rx, ry) clouds of leaves; every crown is built of lit-from-above clumps, thin at the rim, with sky
    showing through (`gaps`). `leaf` is a leaf's length in pixels, `soft` the blur of distance, `mist` = (colour, amount at the foot).
    `trunks` are ((x, y, width), ...) polylines, `glints` (x, y, radius, colour) round lights among the leaves."""
    r = tex.rng(seed); k = 2 * scale
    x0, y0, x1, y1 = rect; W, H = int((x1 - x0) * k), int((y1 - y0) * k)
    base, hi = np.asarray(color), np.asarray(lit)
    img = Image.new("RGB", (W, H), _ink(base)); al = Image.new("L", (W, H), 0)
    d, m = ImageDraw.Draw(img), ImageDraw.Draw(al)
    at = lambda x, y: ((x - x0) * k, (y - y0) * k)
    for path in trunks:
        for (ax, ay, aw), (bx, by, bw) in zip(path, path[1:]):
            for q, f in ((d, _ink(bark)), (m, 255)):
                q.line([at(ax, ay), at(bx, by)], fill=f, width=max(1, int((aw + bw) / 2 * k)))
    marks = []
    for cx, cy, rx, ry in crowns:
        nc = max(5, int(rx * ry / (leaf * 5.0) ** 2 * 6))
        for _ in range(nc):
            a, q = r.random() * 6.283, r.random() ** 0.55
            ux, uy = cx + math.cos(a) * rx * q, cy + math.sin(a) * ry * q
            s = leaf * (2.6 + 2.6 * r.random()) * (1.15 - 0.45 * q)
            tone = r.random()
            for _ in range(int(48 * density * (s / leaf / 3.6) ** 2)):
                b, v = r.random() * 6.283, abs(r.normal(0, 0.55))
                dx, dy = math.cos(b) * v, math.sin(b) * v * 0.8
                if r.random() < gaps * (0.4 + 0.6 * q) and v < 0.25:
                    continue
                light = np.clip(0.30 - dy * 0.75 + (tone - 0.5) * 0.5 - 0.25 * (uy - cy) / ry + r.normal(0, 0.16), 0, 1)
                marks.append((light + 0.35 * r.random(), ux + dx * s, uy + dy * s, light))
    marks.sort(key=lambda q: q[0])                       # the lit leaves lie on top
    for _, x, y, light in marks:
        a = r.random() * 6.283; L = leaf * (0.6 + 0.8 * r.random()) * k
        A, B, _m = _leaf_shape(*at(x, y), a if r.random() > sway else 1.57 + r.normal(0, 0.5), L, L * 0.45, r.normal(0, 0.5), 5)
        c = base * (0.62 + 0.55 * light) * (1 - light ** 2) + hi * light ** 2
        q = A[:5] + A[5:] + B[5:][::-1]
        d.polygon(q, fill=_ink(c)); m.polygon(q, fill=255)
    for x, y, s, c in glints:
        px, py = at(x, y)
        d.ellipse([px - s * k, py - s * k, px + s * k, py + s * k], fill=_ink(c)); m.ellipse([px - s * k, py - s * k, px + s * k, py + s * k], fill=255)
    rgb, a = np.asarray(img, np.float32) / 255, np.asarray(al, np.float32) / 255
    b = soft * k
    num = gaussian_filter(rgb * a[..., None], (b, b, 0)); den = gaussian_filter(a, b)
    rgb = np.where(den[..., None] > 0.004, num / np.maximum(den, 0.004)[..., None], base)
    e = max(4, W // 100)
    den[:e] = den[-e:] = 0; den[:, :e] = den[:, -e:] = 0      # clear edges, so nothing wraps round
    if mist:
        t = np.linspace(0, 1, H)[:, None, None] ** 1.5 * mist[1]
        rgb = rgb * (1 - t) + np.asarray(mist[0]) * t
    out = Image.fromarray((np.clip(np.dstack([rgb, den]), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    return out.resize((int(W / 2), int(H / 2)), Image.LANCZOS)


@tex.cached
def crown(rect, limbs, masses, color, lit, bark=(0.13, 0.115, 0.12), rim=None, leaf=13.0, seed=1, scale=1.25, soft=0.35, twigs=1.0, fill=1.0, loose=0.0):
    """One big tree seen from under it, drawn on a clear sheet covering the picture's pixels `rect`: `limbs` are ((x, y, width), ...)
    paths that fork into twigs along their outer half, each twig set with narrow leaves and ending in a whorl of them; `masses`
    (cx, cy, rx, ry) are the thick of the crown behind. `rim` is is the colour of lamplight on the right side of the bark, near the foot.
    `loose` 0..1: small oval leaves strewn in clusters instead of whorls that all start from one point."""
    r = tex.rng(seed); k = 2 * scale
    x0, y0, x1, y1 = rect; W, H = int((x1 - x0) * k), int((y1 - y0) * k)
    base, hi = np.asarray(color), np.asarray(lit)
    img = Image.new("RGB", (W, H), _ink(base)); al = Image.new("L", (W, H), 0)
    d, m = ImageDraw.Draw(img), ImageDraw.Draw(al)

    def blade(x, y, a, L, tone):
        A, B, _mid = _leaf_shape((x - x0) * k, (y - y0) * k, a, L * k, L * k * (0.26 + 0.16 * loose + 0.12 * r.random()), r.normal(0, 0.35), 7, 0.85)
        up = 0.55 + 0.45 * math.cos(a)                   # the half that faces the sky is the lighter one
        for q, t in ((A, tone * (0.6 + 0.5 * up)), (B, tone * (1.05 - 0.5 * up))):
            d.polygon(q, fill=_ink(base * (0.75 + 0.5 * t) * (1 - t * t) + hi * t * t)); m.polygon(q, fill=255)

    def whorl(x, y, a, n, L, tone):
        for i in range(n):
            j = r.normal(0, 1.15 * L * loose, 2) if loose else (0.0, 0.0)
            blade(x + j[0], y + j[1], a + (i - (n - 1) / 2) * (2.6 / n) + r.normal(0, 0.18 + 0.7 * loose), L * (0.65 + 0.5 * r.random()), np.clip(tone + r.normal(0, 0.16), 0, 1))

    def stem(path, c, side=0.0):
        for (ax, ay, aw), (bx, by, bw) in zip(path, path[1:]):
            w = max(1, int((aw + bw) / 2 * k)); q = [((ax + side * aw - x0) * k, (ay - y0) * k), ((bx + side * bw - x0) * k, (by - y0) * k)]
            w = w if not side else max(1, int(w * 0.36))
            d.line(q, fill=_ink(c), width=w); m.line(q, fill=255, width=w)
            if w > 5:
                for e in q:
                    d.ellipse([e[0] - w / 2, e[1] - w / 2, e[0] + w / 2, e[1] + w / 2], fill=_ink(c)); m.ellipse([e[0] - w / 2, e[1] - w / 2, e[0] + w / 2, e[1] + w / 2], fill=255)

    for cx, cy, rx, ry in masses:
        for _ in range(int(rx * ry / leaf ** 2 * 1.1 * fill)):
            a, q = r.random() * 6.283, r.random() ** 0.6
            whorl(cx + math.cos(a) * rx * q, cy + math.sin(a) * ry * q, r.random() * 6.283, 5, leaf * 0.95, 0.10 + 0.25 * r.random() ** 2)
    sprays = []
    for path in limbs:
        q = np.asarray(path, float); t = np.linspace(0, len(q) - 1, 14 * (len(q) - 1) + 1)
        line = PchipInterpolator(np.arange(len(q)), q)(t)
        line[:, 0] += gaussian_filter(r.normal(0, 1, len(line)), 3) * 3
        stem(line, bark)
        if rim is not None:                              # lamplight climbs the bark and dies away
            foot = max(p[1] for l in limbs for p in l)
            for i in range(len(line) - 1):
                g = max(0.0, 1 - (foot - line[i, 1]) / 260) ** 1.5
                stem(line[i:i + 2], np.asarray(bark) * (1.25 - g) + np.asarray(rim) * g, 0.24)
        for i in range(len(line)):
            u = i / (len(line) - 1)
            if u < 0.42 or line[i, 2] > 7 or r.random() > 0.55 * twigs:
                continue
            j = min(i + 1, len(line) - 1); f = math.atan2(line[j, 1] - line[j - 1, 1], line[j, 0] - line[j - 1, 0])
            sprays.append((line[i, 0], line[i, 1], f + (1 if r.random() < 0.5 else -1) * (0.45 + 0.7 * r.random()), 16 + 34 * r.random()))
        sprays.append((*line[-1, :2], math.atan2(*(line[-1, :2] - line[-4, :2])[::-1]), 18))
    for x, y, a, L in sprays:
        n, tone, pts = 6, 0.25 + 0.45 * r.random(), [(x, y, 1.6)]
        for i in range(n):
            a += r.normal(0.03, 0.12); pts.append((pts[-1][0] + math.cos(a) * L / n, pts[-1][1] + math.sin(a) * L / n, 1.5 - 0.14 * i))
        stem(pts, np.asarray(bark) * 0.9)
        for i, (px, py, _w) in enumerate(pts[2:]):
            blade(px, py, a + (0.75 if i % 2 else -0.75) + r.normal(0, 0.2), leaf * (0.7 + 0.5 * r.random()), np.clip(tone + r.normal(0, 0.15), 0, 1))
        whorl(pts[-1][0], pts[-1][1], a, 6, leaf * 1.1, tone)
    rgb, a = np.asarray(img, np.float32) / 255, np.asarray(al, np.float32) / 255
    b = soft * k; num, den = gaussian_filter(rgb * a[..., None], (b, b, 0)), gaussian_filter(a, b)
    rgb = np.where(den[..., None] > 0.004, num / np.maximum(den, 0.004)[..., None], base)
    e = max(4, W // 100); den[:e] = 0; den[:, :e] = den[:, -e:] = 0
    out = Image.fromarray((np.clip(np.dstack([rgb, den]), 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
    return out.resize((W // 2, H // 2), Image.LANCZOS)


def frond_mat(green="deep", lit=(0.60, 0.60, 0.32), leaflets=26, spread=0.94, ratio=0.075, sweep=1.05, seed=1, bright=0.3):
    c = _green(green)
    return mat(f"frond-{c}-{lit}-{leaflets}-{ratio}-{sweep}-{seed}-{bright}", (1, 1, 1), 0.75, image=frond_sheet(c, lit, leaflets, spread, ratio, sweep, seed, bright), double=True, alpha_image="cut", cut=4)


def cane_palm(h=1.3, spread=0.8, fronds=24, seed=4, green=(0.165, 0.190, 0.120), lit=(0.80, 0.76, 0.46), pot_r=0.27, pot_h=0.52, pot_color=(0.17, 0.155, 0.165), leaflets=30, long=0.40, wide=0.026, sag=0.9, shine=0.8):
    """A full palm in a big glazed pot: canes that rise together and arch over, `spread` metres out and `h` above the rim, each with
    two rows of narrow leaflets (`long` by `wide`) swept toward its tip."""
    g, w = Greenery(seed), Greenery(seed); r = g.r
    for i in range(fronds):
        k = (i + 0.5) / fronds; a = i * 2.39996 + r.normal() * 0.25
        lift = 1.52 - 0.72 * k ** 0.9 + r.normal() * 0.05
        f = pot_r * 0.45 * k ** 0.5
        p = np.array(_bend((math.cos(a) * f, math.sin(a) * f, pot_h * 0.9), (math.cos(a) * math.cos(lift), math.sin(a) * math.cos(lift), math.sin(lift)), math.hypot(h, spread * k) * (0.82 + 0.25 * r.random()), 8, sag * (0.45 + 0.85 * k), 0.03, r), float)
        w.stem(p, 0.0065, 0.002, 4)
        t = np.repeat(np.linspace(0.20, 0.99, leaflets // 2), 2) + r.normal(0, 0.012, leaflets // 2 * 2)
        t = np.clip(t, 0.05, 1.0); q = t * (len(p) - 1); n = np.minimum(q.astype(int), len(p) - 2)
        at = p[n] + (p[n + 1] - p[n]) * (q - n)[:, None]
        T = p[n + 1] - p[n]; T /= np.linalg.norm(T, axis=1, keepdims=True)
        S = np.cross(T, (0, 0, 1.0)); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9
        side = np.tile([1.0, -1.0], leaflets // 2)[:, None]
        open_ = (0.95 - 0.60 * t + r.normal(0, 0.09, len(t)))[:, None]            # the last ones run on along the cane
        d = T * np.cos(open_) + S * side * np.sin(open_) + np.array([0, 0, 1.0]) * 0.12
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        size = np.sin(np.pi * np.clip(0.16 + 0.70 * t, 0, 1)) * (0.85 + 0.3 * r.random(len(t)))
        g.leaves(at, np.arctan2(d[:, 1], d[:, 0]), np.arcsin(d[:, 2]), long * size, wide * (0.8 + 0.4 * r.random(len(t))), "strap", 3, 0.55 + 0.5 * r.random(len(t)), None, None, 0.10, 0.15, (0, 0, pot_h + h * 0.2))
    leaf = mat(f"cane-{green}-{lit}", (1, 1, 1), 0.7, image=strap_sheet(green, lit, shine), double=True)
    return glazed_pot(pot_r, pot_h, color=pot_color) + [g.mesh("palm-leaves", leaf), w.mesh("palm-canes", mat("palm-cane", (0.20, 0.215, 0.13), 0.8))]


def tall_palm(h=5.0, frond=2.2, fronds=20, width=0.95, seed=9, green="deep", lit=(0.42, 0.45, 0.34), trunk=0.09, leaflets=34, ratio=0.05, bright=0.2, hang=0.55, lean=(0.0, 0.0), bark=(0.22, 0.19, 0.18)):
    """A palm with a bare ringed trunk and a full crown of drawn fronds `frond` metres long."""
    g, b = Greenery(seed), Greenery(seed); r = g.r
    p = _bend((0, 0, 0), (lean[0], lean[1], 1), h, 14, 0, 0.012, r)
    b.stem(p, trunk * (np.linspace(1.15, 0.8, 15) + 0.05 * (np.arange(15) % 2)), sides=8)
    paths = []
    for i in range(fronds):
        k = (i + 0.5) / fronds; a = i * 2.39996 + r.normal() * 0.15; lift = 1.30 - 1.45 * k
        paths.append(_bend(p[-1], (math.cos(a) * math.cos(lift), math.sin(a) * math.cos(lift), math.sin(lift)), frond * (0.85 + 0.25 * r.random()), 8, 0.9 + 0.6 * k, 0.02, r))
    g.fronds(paths, width, hang)
    return [g.mesh("tallpalm-fronds", frond_mat(green, lit, leaflets, 0.94, ratio, 1.0, 2, bright)), b.mesh("tallpalm-trunk", bark_mat(bark))]


def feather_palm(h=5.0, frond=2.4, fronds=30, leaflets=44, long=0.62, wide=0.045, seed=9, green=(0.13, 0.15, 0.135), lit=(0.34, 0.37, 0.32), trunk=0.09, lean=(0.0, 0.0), bark=(0.20, 0.19, 0.19), top=1.30, low=-0.55, sag=1.0):
    """A tall palm whose leaflets are real, each hanging on its own from the rib: for a palm that stands against the sky, where every
    one of them shows. `top` and `low`: how steeply the youngest and the oldest fronds set out (radians). Four triangles a leaflet."""
    g, b, w = Greenery(seed), Greenery(seed), Greenery(seed); r = g.r
    p = np.array(_bend((0, 0, 0), (lean[0], lean[1], 1), h, 14, 0, 0.012, r), float)
    b.stem(p, trunk * (np.linspace(1.15, 0.8, 15) + 0.05 * (np.arange(15) % 2)), sides=8)
    n2 = leaflets // 2
    for i in range(fronds):
        k = (i + 0.5) / fronds; a = i * 2.39996 + r.normal() * 0.15; lift = top + (low - top) * k ** 1.15
        q = np.array(_bend(p[-1] - (0, 0, 0.10 * k), (math.cos(a) * math.cos(lift), math.sin(a) * math.cos(lift), math.sin(lift)), frond * (0.85 + 0.25 * r.random()), 9, sag * (0.75 + 0.45 * k), 0.02, r), float)
        w.stem(q, 0.018, 0.004, 3)
        t = np.clip(np.repeat(np.linspace(0.13, 0.99, n2), 2) + r.normal(0, 0.008, n2 * 2), 0.02, 1.0)
        u = t * (len(q) - 1); m = np.minimum(u.astype(int), len(q) - 2)
        at = q[m] + (q[m + 1] - q[m]) * (u - m)[:, None]
        T = q[m + 1] - q[m]; T /= np.linalg.norm(T, axis=1, keepdims=True)
        S = np.cross(T, (0, 0, 1.0)); S /= np.linalg.norm(S, axis=1, keepdims=True) + 1e-9
        side = np.tile([1.0, -1.0], n2)[:, None]
        out = (1.10 - 0.72 * t + r.normal(0, 0.10, len(t)))[:, None]
        d = T * np.cos(out) + S * side * np.sin(out); d /= np.linalg.norm(d, axis=1, keepdims=True)
        size = np.sin(np.pi * np.clip(0.20 + 0.68 * t, 0, 1)) * (0.80 + 0.35 * r.random(len(t)))
        g.leaves(at, np.arctan2(d[:, 1], d[:, 0]), np.arcsin(np.clip(d[:, 2], -1, 1)), long * size, wide * (0.75 + 0.5 * r.random(len(t))), "strap", 2, 0.75 + 0.7 * r.random(len(t)), None, None, 0.06, 0.35, (p[-1][0], p[-1][1], h - 0.5))
    leaf = mat(f"feather-{green}-{lit}", (1, 1, 1), 0.8, image=strap_sheet(green, lit, 0.4), double=True)
    return [g.mesh("tallpalm-leaves", leaf), w.mesh("tallpalm-ribs", mat("tallpalm-rib", (0.17, 0.18, 0.13), 0.9)), b.mesh("tallpalm-trunk", bark_mat(bark))]
