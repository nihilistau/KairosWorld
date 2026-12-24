"""The house's own surfaces, drawn crisp; its tiled roof; the bed in the window; and the street all the way round."""

from __future__ import annotations

import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

from kw3d import plants as P
from kw3d import tex
from kw3d.core import box, grid, mat, mesh_obj, tag
from kw3d.fixtures import rain_strokes, slab

# -- surfaces -----------------------------------------------------------------------------------------


@tex.cached
def brick_strokes(color, mortar, nx=5, ny=12, seed=3, size=2048, joint=.044, vary=.30):
    """Brickwork as the painter inks it: flat dark bricks, a thin pale joint that comes and goes, worn upper edges."""
    r = tex.rng(seed); im = Image.new("RGB", (size, size)); d = ImageDraw.Draw(im)
    w, h = size / nx, size / ny; g = max(2, int(h * joint))
    faint = tex.fbm(size, size, 9, 9, 3, seed + 3)
    tone = r.random((ny, nx)) * r.random((ny, nx)) ** .3
    d.rectangle((0, 0, size, size), fill=tuple(int(255 * v) for v in mortar))
    for j in range(ny):
        for i in range(-1, nx + 1):
            c = np.array(color) * (1 - vary / 2 + vary * tone[j, i % nx]); x = (i + .5 * (j % 2)) * w
            q = (x + g, j * h + g, x + w - g, (j + 1) * h - g)
            d.rectangle(q, fill=tuple(int(255 * v) for v in c))
            d.line((q[0], q[1] + 2, q[2], q[1] + 2), fill=tuple(int(255 * min(1, v * 1.35)) for v in c), width=3)
            d.line((q[0], q[3], q[2], q[3]), fill=tuple(int(255 * v * .55) for v in c), width=4)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.0)), float) / 255
    dull = np.clip((faint - .30) * 4, .45, 1)[..., None]
    a = np.array(color) + (a - np.array(color)) * np.where(a.mean(2, keepdims=True) > np.mean(color) * 1.25, dull, 1)
    return a * (.88 + .24 * tex.fbm(size, size, 7, 7, 5, seed))[..., None]


@tex.cached
def ledge_strokes(color, seed=5, size=2048, ny=24, long=1.0, vary=.40, ink=.42):
    """Thin split stones in uneven courses: each its own tone, an inked joint under it and a pale lip above."""
    r = tex.rng(seed); im = Image.new("RGB", (size, size), tuple(int(255 * v * ink) for v in color)); d = ImageDraw.Draw(im)
    y, c = 0, np.array(color)
    while y < size:
        h = size / ny * r.choice((.7, 1, 1, 1.35)); x = -r.random() * 300
        while x < size:
            w = (200 + 420 * r.random() ** 1.5) * long; k = .98 + vary * (r.random() - .5); s = r.normal(0, 1.5)
            q = [(x, y + 9 + s), (x + w - 9, y + 9 - s), (x + w - 9, y + h - 1), (x, y + h - 1)]
            d.polygon(q, fill=tuple(int(255 * min(1, v * k)) for v in c))
            for _ in range(3):
                b = y + h * (.2 + .7 * r.random()); u = x + w * r.random() * .6
                d.line((u, b, u + w * .35 * r.random(), b + r.normal(0, 1.5)), fill=tuple(int(255 * min(1, v * k * r.choice((.82, 1.12)))) for v in c), width=2)
            d.line((q[0], (q[1][0], q[1][1])), fill=tuple(int(255 * min(1, v * k * 1.45)) for v in c), width=8)
            x += w
        y += h
    return np.asarray(im.filter(ImageFilter.GaussianBlur(.7)), float) / 255 * (.86 + .28 * tex.fbm(size, size, 7, 4, 5, seed))[..., None]


@tex.cached
def board_strokes(color, n=8, seed=9, size=2048, across=False, dark=.22, lip=1.9):
    """Boards laid level (cladding, gates) or upright (`across`, a fence): long grain strokes, an inked gap, a thin pale edge."""
    r = tex.rng(seed); c = np.array(color)
    grain = tex.strokes(size, size, 3400, 420, 4, seed, 0.0, .02) * .6 + tex.strokes(size, size, 900, 700, 12, seed + 1, 0.0, .01) * .4
    k = np.ones((size, 1)); h = size / n
    for i in range(n):
        a, b = int(i * h), int((i + 1) * h); g = max(3, int(h * .085))
        k[a:b] = .86 + .28 * r.random(); k[a:a + g] = dark; k[a + g:a + 2 * g] = lip; k[b - g:b] = .62
    out = (k * (.70 + .62 * grain))[..., None] * c
    return out.transpose(1, 0, 2) if across else out


@tex.cached
def door_strokes(color=(.215, .150, .130), seed=51, w=512, h=1024):
    """The front door: dark timber in upright strokes, no figure to speak of."""
    g = tex.strokes(1024, 1024, 1500, 420, 9, seed, math.pi / 2, .015)[:h, :w]
    return np.array(color) * (.62 + .80 * g + .16 * tex.fbm(1024, 1024, 2, 9, 3, seed)[:h, :w])[..., None]


@tex.cached
def drape_strokes(color=(.93, .80, .67), seed=5, w=1024, h=512, folds=16):
    """A curtain with the lamps behind it: soft upright folds, a few inked."""
    r = tex.rng(seed); x = np.arange(w) / w
    c = np.sort(r.random(folds)); k = np.ones(w) * .94
    for q in c:
        s = .010 + .022 * r.random(); a = .10 + .30 * r.random()
        d = (x - q + .5) % 1 - .5
        k -= a * np.exp(-(d / s) ** 2); k += a * .55 * np.exp(-((d - s * 1.7) / s) ** 2)
        if r.random() < .6:
            k -= .34 * np.exp(-(d / .0022) ** 2)
    k = np.clip(k, .35, 1.12)[None] * np.linspace(1.03, .92, h)[:, None]
    return k[..., None] * np.array(color) ** np.clip(1.6 - .6 * k, .8, 1.5)[..., None]


@tex.cached
def tile_strokes(color=(.142, .142, .184), seed=6, size=2048, rows=4, across=9):
    """Four rows of concrete tiles, wet: the lap's shadow, a pale broken lip, a notch between tiles, streaks where water runs."""
    r = tex.rng(seed); im = Image.new("RGB", (size, size)); d = ImageDraw.Draw(im); c = np.array(color)
    h, w = size / rows, size / across
    col = lambda k: tuple(int(255 * min(1, max(0, v))) for v in c * k)
    for j in range(rows):                                   # a row runs from its upper edge (under the lap) to its lip
        y = j * h
        for i in range(-1, across + 1):
            x = (i + .5 * (j % 2)) * w; k = .90 + .20 * r.random()
            d.rectangle((x, y, x + w, y + h), fill=col(k))
            d.rectangle((x, y, x + w, y + h * .20), fill=col(k * .34))
            d.rectangle((x + w * .30, y + h * .22, x + w * .62, y + h * .86), fill=col(k * 1.08))
            d.line((x, y, x, y + h), fill=col(.62), width=6)
            a = r.uniform(1.15, 1.75)
            d.rectangle((x + 8, y + h * .80, x + w - 6, y + h * .965), fill=col(a if r.random() < .8 else 1.1))
            if r.random() < .35:
                u = x + w * r.random(); d.line((u, y + h * .3, u, y + h * .85), fill=col(k * 1.7), width=5)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(3)), float) / 255
    return a * (.86 + .28 * tex.fbm(size, size, 6, 6, 5, seed))[..., None]


@tex.cached
def print_strokes(w=768, h=680, sky=(.33, .295, .28), dark=(.10, .092, .095), seed=1, ridge=.42):
    """The prints in the rooms: a wood in rain, scratched in ink, with pale flecks on it."""
    r = tex.rng(seed); n = max(w, h)
    a = np.array(sky) * (.70 + .6 * tex.fbm(n, n, 5, 7, 5, seed)[:h, :w, None])
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    line = ridge + .14 * (tex.fbm(n, n, 3, 5, 4, seed + 2)[0, :w] - .5) * 3
    for _ in range(420):
        x = r.random() * w; t = r.random(); foot = h * (line[int(x)] + .75 * t + .10)
        tall, wide = h * (.10 + .24 * r.random()), w * (.008 + .012 * r.random()); c = np.array(sky) * (.62 - .3 * t) * .9 + (np.array(dark) - np.array(sky) * .5) * t * .5
        for q in np.linspace(0, 1, 9):
            s = wide * (.2 + q) * (.6 + .8 * r.random())
            d.polygon([(x, foot - tall * (1.06 - q)), (x - s, foot - tall * (.90 - q)), (x + s, foot - tall * (.90 - q))], fill=tuple(int(255 * max(v, .03)) for v in c))
    for _ in range(70):
        x, y, L = r.random() * w, r.random() * h, 6 + 40 * r.random() ** 2
        d.line((x, y, x + r.normal(0, 3), y + L), fill=tuple(int(255 * v) for v in np.array((.66, .56, .49)) * (.5 + .5 * r.random())), width=int(r.integers(1, 4)))
    return im


def matt(m):
    """No shine from the room on it: its darks stay dark."""
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    return m


# -- the roof ------------------------------------------------------------------------------------------


def _clip(poly, t0, t1):
    """The part of a flat polygon [(s, t), ...] between two levels of t."""
    for level, keep in ((t0, 1), (t1, -1)):
        out = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            ia, ib = (a[1] - level) * keep >= -1e-9, (b[1] - level) * keep >= -1e-9
            if ia:
                out.append(a)
            if ia != ib:
                q = (level - a[1]) / (b[1] - a[1]); out.append((a[0] + (b[0] - a[0]) * q, level))
        poly = out
        if len(poly) < 3:
            return []
    return poly


def tiled(corners, pitch=.345, lift=.040, seed=0):
    """One slope of the roof, its eave first (two corners), laid in stepped rows of tiles that lap each other."""
    c = [np.array(p, float) for p in corners]
    along = (c[1] - c[0]) / np.linalg.norm(c[1] - c[0]); n = np.cross(along, c[-1] - c[0]); n /= np.linalg.norm(n)
    n = n if n[2] > 0 else -n
    up = np.cross(n, along); up = up if up[2] > 0 else -up
    flat = [((p - c[0]) @ along, (p - c[0]) @ up) for p in c]
    top = max(t for _, t in flat); v, f, uv = [], [], []
    for k in range(int(math.ceil(top / pitch))):
        row = _clip(flat, k * pitch, min((k + 1) * pitch, top))
        if not row:
            continue
        at = lambda s, t, h: c[0] + along * s + up * t + n * h
        i = len(v)
        for s, t in row:
            q = (t - k * pitch) / pitch
            v.append(at(s, t, lift * (1 - q) + .006)); uv.append((s / 2.75, 1 - ((k + seed) % 4 + 1 - q) / 4))
        f.append(tuple(range(i, len(v))))
        low = sorted(s for s, t in row if abs(t - k * pitch) < 1e-6)
        if len(low) > 1:                                   # the thickness of the lip: a wet pale edge over shade
            i = len(v); y = 1 - ((k + seed) % 4 + .03) / 4
            v += [at(low[0], k * pitch, -.01), at(low[-1], k * pitch, -.01), at(low[-1], k * pitch, lift + .006), at(low[0], k * pitch, lift + .006)]
            uv += [(low[0] / 2.75, y - .285), (low[-1] / 2.75, y - .285), (low[-1] / 2.75, y - .205), (low[0] / 2.75, y - .205)]; f.append((i, i + 1, i + 2, i + 3))
    fixed = []
    for q in f:                                            # every face looks up or out
        a, b, d = (np.array(v[i]) for i in q[:3]); m = np.cross(b - a, d - b)
        fixed.append(q if m @ (n - up * .4) > 0 else q[::-1])
    return tag(mesh_obj("roof", v, fixed, matt(mat("roof-tiles", (1, 1, 1), 0.9, image=tile_strokes())), uv), light="vertex", given=1.0)


@tex.cached
def cap_tone(size=128):
    """Round a ridge tile: dark undersides, a wet pale line along its back."""
    t = np.linspace(0, 1, size)
    k = np.stack([np.interp(t, (0, .32, .44, .5, .58, .70, 1), c) for c in ((.08, .15, .30, .62, .38, .17, .08), (.08, .15, .30, .61, .38, .17, .08), (.095, .18, .35, .70, .44, .20, .095))], -1)
    return np.repeat(k[None], 8, 0)


def caps(a, b, r=.075, long=.42, name="roof-cap", tone=1.0):
    """Ridge tiles from a to b, each lapping the next, so the skyline steps."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); d /= L
    side = np.cross(d, (0, 0, 1.0)); side /= np.linalg.norm(side); up = np.cross(side, d)
    v, f, uv = [], [], []; n = max(1, round(L / long)); S = 8
    for i in range(n):
        p, q = a + d * L * i / n, a + d * (L * (i + 1) / n + .03)
        k = len(v)
        for e, rad in ((p, r * 1.12), (q, r * .86)):
            for j in range(S + 1):
                w = math.pi * (j / S * 1.24 - .12)
                v.append(e + side * math.cos(w) * rad * 1.25 + up * (math.sin(w) * rad - .012)); uv.append((j / S, .5))
        f += [(k + j, k + S + 1 + j, k + S + 2 + j, k + j + 1) for j in range(S)] + [tuple(k + j for j in range(S + 1))]
    return tag(mesh_obj("roof-cap", v, f, matt(mat(name, (tone, tone, tone), 0.8, image=cap_tone(), double=True)), uv), light="vertex", given=1.0)


def roof(x0, x1, y0, y1, z, ridge, step):
    """The hipped roof on eaves at height z: the front eave steps back at `step` = (x, y). `ridge` = its front and back ends."""
    a, b = (np.array(p, float) for p in ridge)
    p = lambda x, y: np.array((x, y, z), float)
    sx, sy = step
    o = [tiled([p(x0, y0), p(sx, y0), a]), tiled([p(sx, sy), p(x1, sy), a], seed=1), tiled([p(x0, y1), p(x0, y0), a, b], seed=2), tiled([p(x1, sy), p(x1, y1), b, a], seed=3), tiled([p(x1, y1), p(x0, y1), b])]
    o.append(tag(mesh_obj("roof", [p(sx, y0), p(sx, sy), a], [(0, 1, 2)], mat("roof-tiles"), [(0, .7), (.2, .7), (1, .7)]), light="vertex", given=1.0))
    for q, w in ((p(x0, y0), a), (p(x1, sy), a), (a, b), (p(x0, y1), b), (p(x1, y1), b)):
        o.append(caps(q + (0, 0, .055), w + (0, 0, .075)))
    return o


# -- the bed in the window --------------------------------------------------------------------------------


@tex.cached
def quilt_strokes(color=(.190, .166, .172), size=2048, seed=4):
    """The quilt: soft dark cloth, long drawn folds that fan from its corners, stitched squares, a pale hem.
    Across runs from the painter's side to the far side, up from the foot to the turned-back end."""
    r = tex.rng(seed); c = np.array(color)
    a = c * (.86 + .28 * tex.fbm(size, size, 5, 5, 5, seed))[..., None] * (.94 + .12 * tex.strokes(size, size, 4000, 90, 4, seed, .8, .6))[..., None]
    lines = Image.new("F", (size, size), 0.0); d = ImageDraw.Draw(lines)

    def fold(p, q, bend, width, dark):
        t = np.linspace(0, 1, 24); n = np.array((-(q[1] - p[1]), q[0] - p[0]))
        pts = [tuple((np.array(p) + (np.array(q) - np.array(p)) * u + n * bend * math.sin(u * math.pi)) * size) for u in t]
        for i in range(23):
            w = max(1, int(width * math.sin((i + .5) / 23 * math.pi) + 1))
            d.line([pts[i], pts[i + 1]], fill=-dark, width=w); d.line([(x + w * 1.3, y - w * .6) for x, y in pts[i:i + 2]], fill=dark * .75, width=max(1, w // 2))
    for _ in range(64):
        x, y = r.random(2); g = r.normal(1.2, .7); L = .06 + .22 * r.random()
        fold((x, y), (x + math.cos(g) * L, y + math.sin(g) * L), r.normal(0, .10), 9 + 14 * r.random(), .34 + .30 * r.random())
    for u in np.linspace(.12, .88, 6):
        d.line([(u * size, 0), (u * size, size)], fill=-.10, width=4); d.line([(0, u * size), (size, u * size)], fill=-.10, width=4)
    s = np.asarray(lines, np.float32)
    a = a * (1 + gaussian_filter(s, 3.0) + .5 * gaussian_filter(s, 12))[..., None]
    e = int(size * .018)
    for sl in (np.s_[:e], np.s_[-e:], np.s_[:, :e], np.s_[:, -e:]):
        a[sl] = a[sl] * 1.7
    return a


def shaded(o, low=.62, top=.62, side=(-.5, -.6)):
    """Drawn light on cloth: lighter where it lies flat or turns to `side`, dark where it falls away."""
    n = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", n); n = n.reshape(-1, 3); n *= np.where(n[:, 2:] < 0, -1, 1)
    k = low + top * n[:, 2] ** 2 + .28 * np.clip(n[:, 0] * side[0] + n[:, 1] * side[1], -1, 1)
    o.data.attributes.new("given", "FLOAT", "POINT").data.foreach_set("value", k.astype(np.float32))
    return tag(o, light="vertex", given=1.0)


def made_bed(w=1.42, L=1.95, head=.80):
    """The bed the painter saw from its foot corner: a panelled headboard, white pillows with a dark one before them, a sheet turned
    back, and a quilt that rolls smoothly over the edge, falling to a point at each corner. Head at y 0, foot toward -Y."""
    from kw3d.garden import cushion
    timber = mat("bed-timber-drawn", (1, 1, 1), 0.7, image=board_strokes((.235, .172, .148), 3, 12, 1024, False, .5, 1.2))
    white = mat("bed-linen", (0.64, 0.58, 0.53), 0.95, double=True); shade = mat("bed-timber-foot", (0.17, 0.125, 0.11), 0.7)
    o = [box("bed-head", (w + .10, .07, head), (0, -.035, head / 2), timber, .012, uv=.8), box("bed-head-cap", (w + .13, .085, .02), (0, -.04, head), shade, .005),
         box("bed-base", (w + .04, L - .06, .15), (0, -L / 2 - .04, .13), timber, .012, uv=.8), box("bed-mattress", (w, L - .04, .10), (0, -L / 2 - .05, .20), white, .06, 4)]
    o += [box("bed-foot", (.07, .07, .09), (x, y, .045), shade, .008) for x in (-w / 2 + .03, w / 2 - .03) for y in (-.12, -L + .04)]
    top, R = .375, .10

    def cloth(over, y_head, out, hang, foot, bump, wave):
        """A sheet of cloth over the bed: u across, v from its upper end to the foot; it rolls over the edge and hangs `hang` down."""
        W, D = w / 2 + .012 + out, L + .02 + out

        def go(u, v):
            s = (u - .5) * 2 * (W + hang); t = y_head + v * (D + foot - y_head)
            a, b = max(abs(s) - W + R, 0), max(t - D + R, 0)
            q = math.hypot(a, b)
            arc = min(q / (R * 1.571), 1)
            reach, drop = R * math.sin(arc * 1.571), R * (1 - math.cos(arc * 1.571)) + max(q - R * 1.571, 0)
            fall = max(q - R, 0)
            reach += .06 * min(1, fall / .25) ** 1.5 + wave * min(1, fall / .22) * (math.sin(t * 17 + s * 2) if a > b else math.sin(s * 15 + 1.3))
            ux, uy = (a / q, b / q) if q > 1e-6 else (0, 0)
            x = math.copysign(min(abs(s), W - R) + ux * reach, s); y = -(min(t, D - R) + uy * reach)
            z = over + bump * (math.sin(s * 5 + t * 2.4) * .5 + math.sin(s * 2.1 - t * 6) * .5) * max(0, 1 - q * 8) - drop - .13 * min(t, D) / D
            return (x, y, max(z, .03))
        return go
    o.append(grid("bed-sheet", 40, 16, cloth(top + .004, .34, .004, .30, -1.18, .006, .012), white))
    quilt = matt(mat("bed-quilt", (1, 1, 1), 0.95, image=quilt_strokes(), double=True))
    o.append(grid("bed-quilt", 72, 72, cloth(top + .055, .60, .030, .17, .13, .034, .012), quilt))
    shaded(o[-1], .30, .85)
    fold = matt(mat("bed-fold", (1, 1, 1), 0.95, image=quilt_strokes((.235, .200, .200), 1024, 9), double=True))

    def turned(k, y0, y1, thick):
        """The quilt's turned-back end: a thick soft roll across the bed that hangs in folds at both sides."""
        go = cloth(top + .055, y0, .038 + k * .012, .30 - .03 * k, 0, 0, .0)

        def f(u, v):
            W = w / 2 + .05 + k * .012
            t = y0 + (y1 - y0) * v
            x, y, z = go(u, 0)
            swell = math.sin(min(max(v, 0), 1) * math.pi) ** .6 * thick * (1 + .22 * math.sin(u * 19 + k * 2) + .15 * math.sin(u * 43))
            side = max(0, abs(u - .5) * 2 * (W + .26) - W) / .26
            y = -(t + side * (.05 + .06 * math.sin(v * 9 + k)) + .035 * math.sin(u * 8 + k * 1.7))
            return (x + math.copysign(swell * side * .8, u - .5), y, z + swell * (1 - side * .7))
        return shaded(grid("bed-fold", 64, 14, f, fold), .25, .95)
    o += [turned(0, .52, .72, .040), turned(1, .66, .84, .036), turned(2, .80, .94, .026)]
    grey = matt(mat("bed-pillow-dark", (1, 1, 1), 0.95, image=quilt_strokes((.27, .245, .245), 1024, 6), double=True))
    for x, m, y, tilt, pw, turn in ((-.37, white, -.15, 58, .66, 3), (.36, white, -.15, 58, .66, -4), (-.40, white, -.24, 48, .62, -5), (.38, white, -.23, 50, .60, 6), (-.16, grey, -.36, 46, .50, 8)):
        p = cushion(pw, .36, .15, m, 3 + int(abs(x) * 20), res=.06, crumple=.03)
        p.rotation_euler = (math.radians(tilt), 0, math.radians(turn)); p.location = (x, y, .47)
        o.append(p)
    return o


def drape(x0, x1, y, z0, z1, folds=6, deep=.035, seed=1, color=(.80, .655, .535)):
    """A curtain drawn aside, from x0 to x1, with the room's light in its folds."""
    r = np.random.default_rng(seed); ph = r.random(3) * 6
    w = lambda u, v: y + deep * (math.sin(u * folds * 6.283 + ph[0]) + .4 * math.sin(u * folds * 13.1 + ph[1])) * (.75 + .25 * v) + .008 * math.sin(v * 9 + u * 20)
    m = matt(mat("room-curtain", (1, 1, 1), 0.95, image=drape_strokes(color), double=True))
    s = (x1 - x0) / .62; o = grid("room-curtain", folds * 8, 6, lambda u, v: (x0 + (x1 - x0) * u, w(u, v), z0 + (z1 - z0) * v), m, (s, 1))
    return tag(o, light="vertex", given=1.0)


# -- the street all the way round -------------------------------------------------------------------------


@tex.cached
def _sky_night(scale=5.0, seed=31):
    """The rainy sky right round: `scale` pixels to the degree, 360 across, from 12 below the horizon to 60 above. Tones by height as the
    painter has them, torn cloud, and the dark line of far trees and roofs that closes the view."""
    W, H = int(360 * scale), int(72 * scale)
    up = np.linspace(60, -12, H)
    y = 416 - 1241 * np.tan(np.radians(np.clip(up, -12, 60)))                 # that height in the painter's pixels
    stops = [(-900, (.115, .115, .140)), (-300, (.150, .147, .178)), (0, (.176, .172, .210)), (90, (.215, .208, .252)), (150, (.285, .277, .332)), (230, (.335, .325, .380)), (330, (.350, .338, .392)), (420, (.33, .32, .37))]
    base = np.stack([np.interp(y, [s[0] for s in stops], [s[1][k] for s in stops]) for k in range(3)], -1)[:, None]
    n = W
    c = tex.fbm(n, n, 24, 14, 5, seed)[:H] * .55 + tex.fbm(n, n, 50, 22, 4, seed + 5)[:H] * .45
    lean = np.add.outer(np.arange(H) * .5, np.arange(W)).astype(int) % W        # the cloud is drawn out, falling to the left
    c = np.take_along_axis(c, lean, 1)
    a = base * (1 + (c[..., None] - .5) * 1.10)
    r = tex.rng(seed); k = 2
    im = Image.new("L", (W * k, H * k), 0); d = ImageDraw.Draw(im); px = lambda az, el: ((az % 360) * scale * k, (60 - el) * scale * k)
    for az in np.arange(0, 360, .35):                       # the far trees, a wood of rounded heads
        el = 2.2 + 1.3 * math.sin(math.radians(az * 5)) + 1.0 * math.sin(math.radians(az * 13 + 40)) + r.normal(0, .5)
        x, y = px(az, max(el, .6)); s = scale * k * r.uniform(.5, 1.3); d.ellipse((x - s, y - s, x + s, y + s), fill=255)
    top = [px(az, max(.4, 1.4 + 1.3 * math.sin(math.radians(az * 5)) + 1.0 * math.sin(math.radians(az * 13 + 40)))) for az in np.arange(0, 360.01, .5)][:-1]
    d.polygon([(0, H * k), (0, top[0][1])] + top + [(W * k, top[0][1]), (W * k, H * k)], fill=255)
    m = np.asarray(im.filter(ImageFilter.GaussianBlur(2.2 * k)).resize((W, H), Image.LANCZOS), float)[..., None] / 255
    a = a * (1 - m) + np.array((.148, .145, .172)) * m
    return a


def dome(centre, radius=88, strength=1.17):
    """The sky as a closed drum with a domed top, seen from inside; the picture's left edge looks along +Y."""
    n, rows = 72, [-12, 0, 6, 12, 20, 30, 42, 60]
    v, uv, f = [], [], []
    for el in rows:
        e = math.radians(el)
        for i in range(n + 1):
            a = i / n * 2 * math.pi
            v.append((centre[0] + math.sin(a) * math.cos(e) * radius, centre[1] + math.cos(a) * math.cos(e) * radius, .95 + math.sin(e) * radius)); uv.append((i / n, (el + 12) / 72))
    for j in range(len(rows) - 1):
        for i in range(n):
            k = j * (n + 1) + i; f.append((k, k + 1, k + n + 2, k + n + 1))
    v.append((centre[0], centre[1], radius)); uv.append((.5, .999)); top = len(v) - 1; k = (len(rows) - 1) * (n + 1)
    f += [(k + i, k + i + 1, top) for i in range(n)]
    o = mesh_obj("sky", v, f, mat("sky-round", (0, 0, 0), 1.0, emit="image", image=_sky_night(), emit_strength=strength, double=True, fx="backdrop"), uv, True)
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", part="vista", fx="backdrop")


def far_tree(eye, rect, crowns, color, lit, seed, depth, trunks=(), leaf=6.0, gaps=.45, density=1.0, scale=1.0, soft=.5):
    """A tree drawn over the painter's pixels `rect`, standing `depth` metres into the picture."""
    m = mat(f"street-far-tree-{seed}", (1, 1, 1), 1.0, image=P.foliage(rect, crowns, color, lit, leaf, density, seed, scale, soft, trunks, None, tuple(c * .8 for c in color), .3, gaps), alpha_image=True, double=True)
    x0, y0, x1, y1 = rect
    p = lambda x, y: tuple(np.array(eye.at) + np.array(eye.ray(x, y)) * depth)
    o = mesh_obj("far-tree", [p(x0, y1), p(x1, y1), p(x1, y0), p(x0, y0)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


@tex.cached
def _tree_strokes(seed=1, color=(.105, .105, .130), lit=(.17, .17, .20)):
    """One street tree in the dark, whole, on clear ground: for cards that stand about the street."""
    r = tex.rng(seed)
    crowns = [(250 + r.normal(0, 62), 150 + r.normal(0, 46), 70 + 40 * r.random(), 52 + 30 * r.random()) for _ in range(9)]
    limbs = [[(250, 498, 15), (250 + r.normal(0, 8), 380, 11), (250 + r.normal(0, 70), 190, 4)] for _ in range(5)]
    return Image.open(P.foliage((0, 0, 500, 500), crowns, color, lit, 11.0, 1.0, seed, 1.4, .5, limbs, None, tuple(c * .85 for c in color), .3, .5))


def standing_tree(x, y, h, seed, toward):
    """A drawn tree on two crossed cards, facing `toward` first."""
    m = mat(f"street-tree-{seed}", (1, 1, 1), 1.0, image=_tree_strokes(seed), alpha_image=True, double=True)
    a = math.atan2(toward[1] - y, toward[0] - x) + math.pi / 2; out = []
    s = h * .5
    q = np.array((math.cos(a), math.sin(a), 0)) * s
    o = mesh_obj("street-tree", [np.array((x, y, -.05)) - q, np.array((x, y, -.05)) + q, np.array((x, y, h)) + q, np.array((x, y, h)) - q], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    out.append(tag(o, light="none", part="vista"))
    return out


def plain(name, color, image=None, scale=None):
    """Paint for the houses round about: it keeps an even light of its own."""
    return matt(mat(name, (1, 1, 1) if image else color, 0.9, image=image, scale=scale))


def far_house(x0, x1, y0, y1, face, seed=1, h=2.6):
    """A neighbour's low house: brick, a hipped roof, a garage door, a porch lamp and two or three lit rooms. `face` = -1 when its front looks
    along -Y, 1 along +Y."""
    r = np.random.default_rng(seed)
    wall = plain("street-wall", None, brick_strokes((.150, .147, .170), (.25, .245, .27), 5, 12, 3), (1 / 1.5, 1 / 1.2)); trim = plain("street-trim", (.20, .195, .225)); dark = plain("street-dark", (.075, .075, .092))
    lit = lambda k: mat(f"street-lit-{k}", (0, 0, 0), 1.0, emit=(.86, .68, .52), emit_strength=k)
    o = [slab("street-house", x0, x1, y0, y1, 0, h, wall), slab("street-eave", x0 - .5, x1 + .5, y0 - .5, y1 + .5, h, h + .16, trim)]
    cx, cy, W, D = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    half = min(W, D) / 2; a = max(0, (W - D) / 2)
    ends = [(cx - a, cy), (cx + a, cy)]
    p = lambda x, y: (x, y, h + .16)
    q = [p(x0 - .5, y0 - .5), p(x1 + .5, y0 - .5), p(x1 + .5, y1 + .5), p(x0 - .5, y1 + .5)]; z = h + .16 + half * .42
    A, B = (*ends[0], z), (*ends[1], z)
    tiles = matt(mat("roof-tiles", (1, 1, 1), 0.9, image=tile_strokes()))
    for poly in ((q[0], q[1], B, A), (q[1], q[2], B), (q[2], q[3], A, B), (q[3], q[0], A)):
        P_ = [np.array(c) for c in poly]; al = (P_[1] - P_[0]) / np.linalg.norm(P_[1] - P_[0]); u = P_[-1] - P_[0]; u = u - al * (u @ al); u /= np.linalg.norm(u)
        o.append(mesh_obj("street-roof", poly, [tuple(range(len(poly)))], tiles, [((c - P_[0]) @ al / 2.75, (c - P_[0]) @ u / 1.38) for c in P_]))
    f = y1 if face > 0 else y0
    put = lambda name, a, b, z0, z1, m, out=.03: o.append(slab(name, a, b, min(f, f + face * out), max(f, f + face * out), z0, z1, m))
    glows = []
    side = 1 if r.random() < .5 else -1
    g0 = cx + side * W * .30
    put("street-garage", g0 - 1.3, g0 + 1.3, 0, 2.15, plain("street-garage", None, board_strokes((.20, .195, .225), 6, 21, 1024), (1 / 2.6, 1 / 2.15)))
    for k, (at, w, z0, z1) in enumerate(((-.36, 1.7, .7, 2.1), (-.10, .9, .1, 2.1), (.06, 1.3, .8, 2.1))):
        x = cx + side * at * W
        put("street-frame", x - w / 2 - .07, x + w / 2 + .07, z0 - .07, z1 + .07, dark, .035)
        n = len(o); put("street-lit", x - w / 2, x + w / 2, z0, z1, lit((.62, .26, .40)[(k + seed) % 3]), .05); glows.append(o.pop(n))
        put("street-bar", x - .025, x + .025, z0, z1, dark, .07)
    tag(o, light="vertex", given=1.0, part="vista")
    for g in glows:
        g.visible_diffuse = g.visible_shadow = False
    return o + tag(glows, light="none", part="vista")


def paling_fence(a, b, h=1.35, seed=77):
    """A paling fence from a to b, seen from both sides."""
    a, b = np.array(a, float), np.array(b, float); L = float(np.linalg.norm(b - a)); d = (b - a) / L; n = np.array((-d[1], d[0])) * .016
    m = matt(mat("street-paling", (1, 1, 1), 0.9, image=board_strokes((.150, .140, .146), 12, seed, 1024, True), scale=(1 / 1.6, 1 / 1.4)))
    v = []
    for e in (a - n, b - n, b + n, a + n):
        v += [(*e, 0), (*e, h)]
    f = [(0, 2, 3, 1), (2, 4, 5, 3), (4, 6, 7, 5), (6, 0, 1, 7), (1, 3, 5, 7)]
    return tag(mesh_obj("street-fence", v, f, m), light="vertex", given=1.0, part="vista")


def rain_drum(centre, radius=62, count=3600, drops=2600):
    """Falling rain drawn on a drum round the street, eight times the same 45 degrees: it shows against the sky."""
    m = mat("street-rain", (1, 1, 1), 1.0, image=rain_strokes(975, 1085, count, drops, scale=1.6), alpha_image=True, double=True)
    n, rows, v, uv, f = 48, 5, [], [], []
    for j in range(rows + 1):
        e = math.radians(-2 + 50 * j / rows)
        for i in range(n + 1):
            a = i / n * 2 * math.pi
            v.append((centre[0] + math.sin(a) * radius * math.cos(e), centre[1] + math.cos(a) * radius * math.cos(e), .95 + math.sin(e) * radius)); uv.append((i / n * 8, j / rows))
    for j in range(rows):
        for i in range(n):
            k = j * (n + 1) + i; f.append((k, k + 1, k + n + 2, k + n + 1))
    o = mesh_obj("street-rain", v, f, m, uv)
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")
