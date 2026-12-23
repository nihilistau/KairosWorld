"""Painted textures, made with numpy and cached as PNGs. Every function returns a path.

They are drawn, not photographed: flat colour, soft noise, and long brush strokes, to sit beside
the reference paintings. Colours are sRGB 0..1 tuples. All of them tile."""

from __future__ import annotations

import hashlib
import inspect
import os
from functools import wraps
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import gaussian_filter

CACHE = Path(os.environ.get("KW3D_CACHE", Path.home() / "w3d" / "cache")) / "tex"


def cached(fn):
    """Cache by function source + arguments, so editing a texture redraws it."""
    src = hashlib.sha1(inspect.getsource(fn).encode()).hexdigest()[:8]

    @wraps(fn)
    def go(*a, **k):
        key = hashlib.sha1(repr((fn.__name__, src, a, sorted(k.items()))).encode()).hexdigest()[:12]
        path = CACHE / f"{fn.__name__}-{key}.png"
        if not path.is_file():
            CACHE.mkdir(parents=True, exist_ok=True)
            img = fn(*a, **k)
            if isinstance(img, np.ndarray):
                img = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8))
            tmp = path.with_suffix(f".{os.getpid()}.tmp.png")
            img.save(tmp)
            os.replace(tmp, path)
        return str(path)
    return go


# -- building blocks ------------------------------------------------------------------------------


def rng(seed):
    return np.random.default_rng(seed)


def _smooth(t):
    return t * t * (3 - 2 * t)


def noise(h, w, fy, fx, seed=0):
    """Tiling value noise, `fy` by `fx` cells, 0..1."""
    g = rng(seed).random((fy, fx))
    y = np.arange(h) / h * fy
    x = np.arange(w) / w * fx
    y0, x0 = y.astype(int), x.astype(int)
    ty, tx = _smooth(y - y0)[:, None], _smooth(x - x0)[None, :]
    y1, x1 = (y0 + 1) % fy, (x0 + 1) % fx
    y0, x0 = y0 % fy, x0 % fx
    a = g[np.ix_(y0, x0)] * (1 - tx) + g[np.ix_(y0, x1)] * tx
    b = g[np.ix_(y1, x0)] * (1 - tx) + g[np.ix_(y1, x1)] * tx
    return a * (1 - ty) + b * ty


def fbm(h, w, fy, fx, oct=5, seed=0, gain=0.5):
    out, amp, tot = np.zeros((h, w)), 1.0, 0.0
    for i in range(oct):
        if fy * 2 ** i > h or fx * 2 ** i > w:
            break
        out += amp * noise(h, w, fy * 2 ** i, fx * 2 ** i, seed + i * 17)
        tot += amp
        amp *= gain
    return out / tot


def ramp(t, stops):
    """Map 0..1 through colour stops [(pos, (r, g, b)), ...]."""
    pos = [s[0] for s in stops]
    return np.stack([np.interp(t, pos, [s[1][c] for s in stops]) for c in range(3)], -1)


def tint(base, t, amount):
    """Colour `base` lightened/darkened by (t - 0.5) * amount."""
    return np.asarray(base)[None, None, :] * (1 + (t[..., None] - 0.5) * 2 * amount)


def strokes(h, w, n, length, width, seed=0, angle=0.0, spread=0.25):
    """A tiling field of soft brush strokes, 0..1 around 0.5."""
    r = rng(seed)
    img = Image.new("F", (w, h), 0.0)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x, y = r.random() * w, r.random() * h
        a = angle + r.normal() * spread
        L, W = length * (0.5 + r.random()), max(1, int(width * (0.5 + r.random())))
        dx, dy = np.cos(a) * L / 2, np.sin(a) * L / 2
        v = r.normal() * 0.5
        for ox in (-w, 0, w):
            for oy in (-h, 0, h):
                if -L < x + ox < w + L and -L < y + oy < h + L:
                    p = [x + ox - dx, y + oy - dy, x + ox + dx, y + oy + dy]
                    d.line(p, fill=v, width=W)
    a = gaussian_filter(np.asarray(img, np.float32), max(0.6, width * 0.25), mode="wrap")
    return np.clip(0.5 + a * 0.35, 0, 1)


def height_to_normal(hgt, strength=2.0):
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * strength
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(hgt)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n * 0.5 + 0.5


# -- surfaces -------------------------------------------------------------------------------------


@cached
def plaster(color, seed=1, amount=0.10, size=1024):
    """Painted wall: broad cloudy brushwork."""
    t = fbm(size, size, 3, 3, 5, seed) * 0.6 + strokes(size, size, 1800, 150, 16, seed, 1.2, 0.5) * 0.4
    return tint(color, t, amount)


@cached
def wood(color, dark=0.55, seed=2, size=1024, grain=26, amount=1.0):
    """Straight-grained timber, grain along V (vertical)."""
    warp = fbm(size, size, 2, 4, 3, seed) * 0.12
    x = np.arange(size)[None, :] / size + warp
    rings = 0.5 + 0.5 * np.sin(x * grain * 2 * np.pi + fbm(size, size, 2, 8, 4, seed + 5) * 9)
    fine = noise(size, size, 6, 256, seed + 9) * 0.5 + noise(size, size, 3, 512, seed + 11) * 0.5
    t = np.clip(rings * 0.35 + fine * 0.65, 0, 1)
    c = np.asarray(color)
    return ramp(t, [(0, c * dark), (0.5, c * 0.85), (1, c * 1.15)]) * amount + c * (1 - amount)


@cached
def planks(color, n=8, seed=3, size=1024, dark=0.6, gap=2, vary=0.18, lengths=2):
    """Floorboards running along V, `n` across the tile."""
    r = rng(seed)
    out = np.zeros((size, size, 3))
    w = size // n
    c = np.asarray(color)
    base = np.asarray(Image.open(wood(color, dark, seed, size)), np.float32) / 255
    for i in range(n):
        off = int(r.random() * size)
        cuts = sorted(int(r.random() * size) for _ in range(lengths))
        col = np.roll(base, (off, int(r.random() * size)), (0, 1))[:, :w].copy()
        prev = cuts[-1] - size
        for cut in cuts:
            k = 1 + (r.random() - 0.5) * 2 * vary
            idx = np.arange(prev, cut) % size
            col[idx] *= k
            col[np.arange(cut - gap // 2 - 1, cut + 1) % size] *= 0.35
            prev = cut
        col[:, :gap] *= 0.3
        col[:, gap:gap + 2] *= 1.12
        out[:, i * w:(i + 1) * w] = col
    out[:, n * w:] = out[:, :size - n * w]
    return out


@cached
def linen(color, seed=4, size=1024, amount=0.10, weave=0.05):
    """Bed linen and upholstery: soft folds of brushwork with a fine weave."""
    t = strokes(size, size, 2600, 120, 10, seed, 0.9, 0.7) * 0.6 + fbm(size, size, 4, 4, 5, seed) * 0.4
    yy, xx = np.mgrid[0:size, 0:size]
    wv = (np.sin(xx * np.pi / 2) * np.sin(yy * np.pi / 2)) * weave
    return np.clip(tint(color, t, amount) * (1 + wv[..., None]), 0, 1)


@cached
def stone(color, vein=(0.75, 0.72, 0.72), seed=5, size=1024, veins=0.35, cloud=0.22):
    """Honed stone with soft cracks of paler vein."""
    t = fbm(size, size, 3, 3, 6, seed)
    v = np.zeros((size, size))
    for i, f in enumerate((3, 5, 9)):
        n = fbm(size, size, f, f, 4, seed + 20 + i * 7)
        v = np.maximum(v, np.exp(-np.abs(n - 0.5) * (60 + 30 * i)) * (1 - i * 0.25))
    v *= fbm(size, size, 4, 4, 3, seed + 50)
    return np.clip(tint(color, t, cloud) * (1 - v[..., None] * veins) + np.asarray(vein) * v[..., None] * veins, 0, 1)


@cached
def tiles(color, nx=1, ny=1, seed=6, size=1024, grout=(0.10, 0.10, 0.11), gap=4, vary=0.06, stagger=0.0,
          veins=0.25, vein=(0.6, 0.58, 0.58), bevel=0.25):
    """Large-format stone tiles (or bricks, with `stagger` 0.5)."""
    r = rng(seed)
    base = np.asarray(Image.open(stone(color, vein, seed, size, veins)), np.float32) / 255
    out = np.empty((size, size, 3)); out[:] = grout
    tw, th = size / nx, size / ny
    for j in range(ny):
        shift = tw * stagger * (j % 2)
        for i in range(nx):
            x0, x1 = int(i * tw + shift), int((i + 1) * tw + shift)
            y0, y1 = int(j * th), int((j + 1) * th)
            k = 1 + (r.random() - 0.5) * 2 * vary
            ys = np.arange(y0 + gap // 2, y1 - (gap + 1) // 2)
            xs = np.arange(x0 + gap // 2, x1 - (gap + 1) // 2)
            src = np.roll(base, (int(r.random() * size), int(r.random() * size)), (0, 1))[np.ix_(ys % size, xs % size)] * k
            e = max(1, gap // 2)
            src[:e] *= 1 + bevel; src[:, :e] *= 1 + bevel * 0.6
            src[-e:] *= 1 - bevel; src[:, -e:] *= 1 - bevel * 0.6
            out[np.ix_(ys % size, xs % size)] = src
    return out


@cached
def concrete(color, seed=7, size=1024, amount=0.16):
    t = fbm(size, size, 2, 2, 7, seed) * 0.7 + strokes(size, size, 900, 220, 22, seed, 0.3, 1.5) * 0.3
    s = (noise(size, size, 256, 256, seed + 3) > 0.93) * 0.05
    return np.clip(tint(color, t, amount) - s[..., None], 0, 1)


@cached
def terrazzo(color, seed=8, size=1024, chips=2600):
    r = rng(seed)
    img = Image.fromarray((np.clip(tint(color, fbm(size, size, 3, 3, 4, seed), 0.08), 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img)
    pal = [(0.32, 0.29, 0.28), (0.62, 0.58, 0.55), (0.22, 0.21, 0.22), (0.48, 0.42, 0.38), (0.72, 0.68, 0.64)]
    for _ in range(chips):
        x, y, s = r.random() * size, r.random() * size, 2 + r.random() ** 3 * 13
        n = r.integers(4, 7)
        ang = np.sort(r.random(n)) * 2 * np.pi
        pts = np.stack([np.cos(ang), np.sin(ang) * (0.5 + 0.5 * r.random())], 1) * s * (0.6 + 0.4 * r.random((n, 1)))
        col = tuple(int(c * 255 * (0.8 + 0.4 * r.random())) for c in pal[r.integers(len(pal))])
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                d.polygon([(px + x + ox, py + y + oy) for px, py in pts], fill=col)
    return img.filter(ImageFilter.GaussianBlur(0.6))


@cached
def rug(color, seed=9, size=1024, amount=0.35, rows=160):
    """Woven runner: short dashes in rows."""
    n = noise(size, size, rows, 90, seed) * 0.6 + noise(size, size, rows * 2, 40, seed + 1) * 0.4
    yy = np.arange(size)[:, None] / size * rows
    row = 0.85 + 0.15 * np.sin(yy * 2 * np.pi)
    return np.clip(tint(color, n, amount) * row[..., None], 0, 1)


@cached
def carpet(color, seed=10, size=1024, amount=0.28):
    n = fbm(size, size, 4, 4, 8, seed, 0.75)
    return np.clip(tint(color, n, amount), 0, 1)


@cached
def abstract(seed=11, w=640, h=480, lo=(0.04, 0.04, 0.05), hi=(0.42, 0.42, 0.44)):
    """The moody ink-wash abstracts that hang in the house."""
    big = max(w, h)
    t = fbm(big, big, 3, 3, 7, seed, 0.58)
    t = 0.65 * t + 0.35 * strokes(big, big, 900, 120, 26, seed + 3, 1.9, 0.6)
    t = np.clip((t - 0.38) / 0.34, 0, 1) ** 1.7
    return ramp(t, [(0, lo), (0.5, tuple((a + b) * 0.35 for a, b in zip(lo, hi))), (1, hi)])[:h, :w]


# -- what is outside the windows ------------------------------------------------------------------


@cached
def city_night(seed=12, w=1024, h=1024, horizon=0.72, sky=((0.10, 0.10, 0.13), (0.22, 0.21, 0.27)), pink=True, blur=5,
               density=1.0):
    """Blurred city beyond a wet window: towers, lit windows, bokeh, one pink neon sign.
    `horizon` is measured from the top."""
    r = rng(seed)
    yy = np.linspace(0, 1, h)[:, None]
    cloud = fbm(max(w, h), max(w, h), 3, 3, 5, seed)[:h, :w]
    img = ramp(np.clip(yy * 1.1 + (cloud - 0.5) * 0.7, 0, 1), [(0, sky[0]), (0.7, sky[1]), (1, tuple(c * 0.7 for c in sky[1]))])
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).convert("RGB")
    d = ImageDraw.Draw(im)
    hy = horizon * h
    for layer, (shade, tall) in enumerate(((0.16, 0.42), (0.115, 0.30), (0.075, 0.17))):
        x = -20
        while x < w:
            bw = int(w * (0.03 + r.random() * 0.075))
            bh = int(h * tall * (0.25 + 0.75 * r.random()))
            top = int(hy - bh + layer * h * 0.05)
            c = tuple(int(255 * shade * k) for k in (1.0, 1.0, 1.18))
            d.rectangle([x, top, x + bw, h], fill=c)
            for _ in range(int(bw * bh / 700 * density)):
                if r.random() < 0.45:
                    wx, wy = x + r.random() * bw, top + r.random() * bh
                    warm = r.random() < 0.7
                    col = (255, 205, 140) if warm else (190, 210, 255)
                    k = 0.25 + r.random() * 0.6
                    d.rectangle([wx, wy, wx + 3 + r.random() * 5, wy + 4 + r.random() * 5], fill=tuple(int(q * k) for q in col))
            x += int(bw * (0.8 + r.random() * 0.6))
    im = im.filter(ImageFilter.GaussianBlur(blur))
    glow = Image.new("RGB", (w, h))
    g = ImageDraw.Draw(glow)
    for _ in range(int(95 * density)):
        x, y = r.random() * w, hy + (r.random() - 0.35) * h * 0.26
        s = 3 + r.random() ** 2 * 13
        col = [(255, 190, 120), (255, 225, 190), (210, 225, 255), (255, 120, 170), (255, 170, 90)][r.integers(5)]
        k = 0.25 + r.random() * 0.75
        g.ellipse([x - s, y - s, x + s, y + s], fill=tuple(int(q * k) for q in col))
    a = np.asarray(im, np.float32) / 255
    soft = np.asarray(glow.filter(ImageFilter.GaussianBlur(2.2)), np.float32) / 255
    wide = np.asarray(glow.filter(ImageFilter.GaussianBlur(22)), np.float32) / 255
    a = 1 - (1 - a) * (1 - soft * 0.75) * (1 - wide * 0.8)
    if pink:
        n = Image.new("RGB", (w, h)); nd = ImageDraw.Draw(n)
        px, py = int(w * 0.62), int(h * 0.36)
        nd.rounded_rectangle([px, py, px + w * 0.045, py + h * 0.25], 6, fill=(236, 120, 200))
        for i in range(7):
            yy0 = py + h * 0.02 + i * h * 0.032
            nd.rounded_rectangle([px + w * .012, yy0, px + w * .033, yy0 + h * .02], 3, outline=(255, 225, 250), width=3)
        sharp = np.asarray(n.filter(ImageFilter.GaussianBlur(2)), np.float32) / 255
        halo = np.asarray(n.filter(ImageFilter.GaussianBlur(34)), np.float32) / 255
        a = 1 - (1 - a) * (1 - sharp * 0.85) * (1 - halo * 0.9)
    # wet ground: the lower part mirrors the lights, stretched
    gy = int(min(h - 2, hy + h * 0.10))
    rows = np.clip(gy - (np.arange(gy, h) - gy) * 0.8, 0, h - 1).astype(int)
    a[gy:] = a[rows] * 0.45 + a[gy:] * 0.15
    return np.clip(a, 0, 1)
