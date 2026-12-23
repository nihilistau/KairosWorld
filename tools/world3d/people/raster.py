"""A small triangle rasteriser: lays a mesh out over its texture so it can be painted in 3D, and
draws quick pictures to check shapes against the portraits."""

from __future__ import annotations

import numpy as np


def raster(xy, tris, size, z=None):
    """Fill triangles over a (w, h) grid. xy: corner points in pixels (per vertex, y down).
    Returns triangle numbers (-1 where empty) and barycentric weights; with z, the nearest wins."""
    w, h = size
    tid = np.full((h, w), -1, int)
    bary = np.zeros((h, w, 3), np.float32)
    zb = np.full((h, w), -np.inf)
    P = xy[tris]
    lo = np.floor(P.min(1)).astype(int); hi = np.ceil(P.max(1)).astype(int)
    area = (P[:, 1, 0] - P[:, 0, 0]) * (P[:, 2, 1] - P[:, 0, 1]) - (P[:, 2, 0] - P[:, 0, 0]) * (P[:, 1, 1] - P[:, 0, 1])
    for t in np.nonzero(np.abs(area) > 1e-9)[0]:
        x0, y0 = max(lo[t, 0], 0), max(lo[t, 1], 0)
        x1, y1 = min(hi[t, 0] + 1, w), min(hi[t, 1] + 1, h)
        if x0 >= x1 or y0 >= y1:
            continue
        a, b, c = P[t]
        X = np.arange(x0, x1) + 0.5; Y = (np.arange(y0, y1) + 0.5)[:, None]
        w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / area[t]
        w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / area[t]
        w0 = 1 - w1 - w2
        ok = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if z is not None:
            d = w0 * z[tris[t, 0]] + w1 * z[tris[t, 1]] + w2 * z[tris[t, 2]]
            ok &= d > zb[y0:y1, x0:x1]
        if not ok.any():
            continue
        yy, xx = np.nonzero(ok)
        tid[y0 + yy, x0 + xx] = t
        bary[y0 + yy, x0 + xx] = np.stack([w0[ok], w1[ok], w2[ok]], 1)
        if z is not None:
            zb[y0 + yy, x0 + xx] = d[ok]
    return tid, bary


def spread(tid, bary, tris, attr):
    """Per-vertex values over the rastered picture (zero where empty)."""
    out = np.einsum("hwk,hwkc->hwc", bary, attr[tris[np.maximum(tid, 0)]].reshape(*tid.shape, 3, -1))
    out[tid < 0] = 0
    return out


def triangles(quads):
    """Two triangles per quad (one where a quad repeats a corner)."""
    t = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    return t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]


def normals(v, tris):
    n = np.zeros_like(v)
    f = np.cross(v[tris[:, 1]] - v[tris[:, 0]], v[tris[:, 2]] - v[tris[:, 0]])
    for k in range(3):
        np.add.at(n, tris[:, k], f)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def picture(v, tris, project, size, color=None, light=(0.4, 0.5, 0.8)):
    """A shaded picture. project(v) -> (x px, y px, nearness)."""
    p = project(v)
    tid, b = raster(p[:, :2], tris, size, p[:, 2])
    n = spread(tid, b, tris, normals(v, tris))
    l = np.array(light) / np.linalg.norm(light)
    s = 0.25 + 0.75 * np.clip(n @ l, 0, 1)
    c = np.full((*tid.shape, 3), 0.8) if color is None else spread(tid, b, tris, color)
    im = np.where((tid >= 0)[..., None], c * s[..., None], 0.1)
    return (im.clip(0, 1) * 255).astype(np.uint8)
