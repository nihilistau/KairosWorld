"""Painting on a mesh: every texel knows the 3D point it covers, so colours, ribs, stitches and
freckles are laid down in space, not in texture coordinates."""

from __future__ import annotations

import numpy as np
from PIL import Image
from scipy import ndimage

from .raster import raster, spread


class Canvas:
    """A texture under work. `p` point, `n` normal, and any extra per-vertex values, per texel."""

    def __init__(self, uv, tris, size, **attrs):
        self.w, self.h = size
        self.uv = uv; self.tris = tris
        xy = np.stack([uv[:, 0] * self.w, uv[:, 1] * self.h], 1)      # v runs down, as glTF has it
        tid, b = raster(xy, tris, size)
        self.tid, self.bary = tid, b; self.on = tid >= 0
        # grow a few texels past the seams so nothing bleeds in from the background
        _, (iy, ix) = ndimage.distance_transform_edt(~self.on, return_indices=True)
        self.iy, self.ix = iy, ix
        self.a = {}
        for k, x in attrs.items():
            self.a[k] = spread(tid, b, tris, np.asarray(x, float).reshape(len(uv), -1)).astype(np.float32)
            if self.a[k].shape[2] == 1:
                self.a[k] = self.a[k][..., 0]

    def __getattr__(self, k):
        try:
            return self.__dict__["a"][k]
        except KeyError:
            raise AttributeError(k) from None

    def fill(self, im):
        return im[self.iy, self.ix]

    def image(self, rgb):
        return Image.fromarray((self.fill(rgb).clip(0, 1) * 255 + 0.5).astype(np.uint8))

    def normal_map(self, height):
        """A tangent-space normal map from a height field in metres."""
        height = self.fill(height)
        dpx, dpy = (np.linalg.norm(np.gradient(self.fill(self.a["p"]), axis=a), axis=2) for a in (1, 0))
        dpx = ndimage.gaussian_filter(dpx, 6).clip(1e-5); dpy = ndimage.gaussian_filter(dpy, 6).clip(1e-5)
        gx = np.gradient(height, axis=1) / dpx; gy = np.gradient(height, axis=0) / dpy
        n = np.stack([-gx, gy, np.ones_like(gx)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True)
        n[~ndimage.binary_dilation(self.on, iterations=8)] = (0, 0, 1)
        return Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).astype(np.uint8))


def smooth(a, b, x):
    t = ((x - a) / (b - a)).clip(0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t)
    if t.ndim == 2:
        if t.size > 200000 and np.shape(a) == (*t.shape, 3):          # a spot on a big picture: work only where it is
            on = np.abs(t) > 1e-4; r, c = np.nonzero(on.any(1))[0], np.nonzero(on.any(0))[0]; a = np.array(a, np.float32)
            if len(r):
                box = np.s_[r[0]:r[-1] + 1, c[0]:c[-1] + 1]; b = np.asarray(b); s = t[box][..., None]
                a[box] = a[box] * (1 - s) + (b[box] if b.ndim == 3 else b) * s
            return a
        t = t[..., None]
    return a * (1 - t) + np.asarray(b) * t


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


_grids = {}


def noise(p, size, seed=0, octaves=3):
    """Smooth 3D noise, about -1..1, with features `size` metres across."""
    p = np.asarray(p, float); out = 0.0; amp = 1.0; tot = 0.0
    size = np.broadcast_to(np.asarray(size, float), (3,))
    for o in range(octaves):
        k = (seed, o)
        if k not in _grids:
            _grids[k] = np.random.default_rng(seed * 97 + o).uniform(-1, 1, (48, 48, 48)).astype(np.float32)
        q = p / size * 2 ** o + 11.3 * (o + 1)
        out = out + amp * ndimage.map_coordinates(_grids[k], [q[..., i].ravel() for i in range(3)], order=1, mode="grid-wrap").reshape(p.shape[:-1])
        tot += amp; amp *= 0.5
    return out / tot * 1.6


def bump(p, at, wide):
    """A soft round (or stretched) spot around a point: 1 in the middle."""
    d = (p - np.asarray(at)) / np.asarray(wide)
    return np.exp(-0.5 * (d * d).sum(-1))
