"""The cover asleep over the car: a saloon to hold it up, and one sheet of cloth sculpted on to it.

The sheet is woven in rings, from the roof's ridge out to the hem. It bridges the hollows a taut cloth
would, falls plumb from the car's edge in pleats, and breaks where it meets the floor; then it is eased by a few
centimetres until its outline is the painting's. A simulated sheet was tried first: it sags and loses the painting's
long clean lines. The light on it is drawn, not baked (`cloth_light`): folds this crisp, and a rim this thin, are the
painter's hand, and vertex light can't hold them."""

from __future__ import annotations

import hashlib
import inspect
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt, gaussian_filter, gaussian_filter1d, map_coordinates, minimum_filter, zoom
from scipy.spatial import cKDTree

from kw3d import tex
from kw3d.bedding import Eye
from kw3d.core import mat, mesh_obj, tag
from kw3d.outlook import Sheet

VOX = 0.02
LOW, HIGH = np.array([-1.60, -3.40, -0.10]), np.array([1.60, 3.30, 1.70])


# -- the car ----------------------------------------------------------------------------------------

# along the car (y, nose first): the height of bonnet, glass, roof and boot
TOPLINE = [(-2.78, .74), (-2.62, .775), (-2.30, .835), (-1.80, .895), (-1.32, .945), (-1.24, .965), (-.42, 1.385), (-.20, 1.435), (.20, 1.460),
           (.80, 1.445), (1.15, 1.40), (1.95, 1.13), (2.10, 1.090), (2.75, 1.05)]
BELTLINE = [(-2.78, .74), (-2.62, .775), (-2.30, .835), (-1.80, .895), (-1.32, .945), (1.95, 1.07), (2.75, 1.04)]
# half its width seen from above, and half the cabin's at the belt and at the roof
PLAN = [(-2.78, .84), (-2.60, .94), (-2.25, 1.015), (-1.70, 1.05), (.60, 1.05), (1.70, 1.05), (2.50, 1.02), (2.75, .95)]
NOSE, TAIL = -2.78, 2.75
MIRROR = (1.14, -.86, 1.03)


def _round(a, b, r):
    """The nearer of two faces, with their corner rounded off by about r."""
    return np.maximum(a, b) + np.maximum(r - np.abs(a - b), 0) ** 2 / (4 * r)


def saloon(flare=.15):
    """Distance to the car (metres, on the VOX grid; exact only near its skin): bonnet, raked glass,
    roof, boot, wheel arches, mirrors. Below the belt it leans out by flare: that part is the stand-in
    for the air under a stiff cover, which never hangs plumb."""
    x, y, z = (np.arange(a, b, VOX) for a, b in zip(LOW, HIGH))
    X, Y, Z = np.abs(x)[:, None, None], y[None, :, None], z[None, None, :]
    line = lambda pts, soft=2: gaussian_filter1d(np.interp(y, *np.array(pts).T), soft)[None, :, None]
    lean = flare * np.clip(1 - Z / .74, 0, 1.2) ** 1.25
    wide, top, belt = line(PLAN), line(TOPLINE), line(BELTLINE)
    side = X - wide * np.interp(Z, [0, .16, .45, .70, .95, 1.1], [.97, .98, 1.0, 1.0, .965, .90]) - lean
    crown = Z - belt + .045 * np.clip(X / wide, 0, 1.15) ** 3
    ends = np.maximum(NOSE - 1.4 * lean - Y, Y - TAIL - lean)
    hull = _round(_round(side, ends, .30), crown, .09)
    for at in (-1.92, 1.72):                              # the arches stand a little proud of the doors
        hull = np.minimum(hull, _round(np.hypot(Y - at, Z - .36) - .40, X - 1.07, .06))
    half = np.interp(Z, [.92, 1.17, 1.42], [.93, .86, .765])
    cabin = _round(_round(X - half, (Z - top + .03 * (X / .7) ** 2) * .86, .12), np.maximum(-1.34 - Y, Y - 2.14), .05)
    cabin = np.maximum(cabin, .7 - Z)
    mx, my, mz = MIRROR
    glass = np.maximum(np.maximum(np.abs(X - mx) - .115, np.abs(Y - my) - .025), np.abs(Z - mz) - .06)
    stalk = np.maximum(np.maximum(np.abs(X - 1.0) - .14, np.abs(Y - my) - .02), np.abs(Z - mz - .02) - .04)
    drop = np.maximum(np.maximum(X - mx - .10 - lean, np.abs(Y - my) - .015), Z - mz)      # the cloth falls plumb from its tip
    f = np.broadcast_to(np.minimum(np.minimum(np.minimum(hull, cabin), np.minimum(glass, stalk)), drop), (len(x), len(y), len(z)))
    f = gaussian_filter(f, .8)
    return (f / np.clip(np.linalg.norm(np.gradient(f, VOX), axis=0), .6, 1.6)).astype(np.float32)

# pleats of the skirts on the painter's side: place round the hem (metres from the tail, by the left side and the
# nose), its drift by the floor, the height it starts at, how far it stands off, its reach to either side
PLEATS = [(6.12, -.06, .70, .10, .12, .07), (6.30, -.05, .78, .12, .06, .12), (6.58, -.09, .76, .12, .07, .13), (6.82, -.06, .68, .06, .10, .08), (7.05, .10, .72, .12, .10, .05), (7.27, .06, .66, .06, .08, .12),
          (7.46, .02, .72, .11, .06, .12), (7.70, .05, .70, .12, .12, .06), (7.90, .03, .74, .08, .08, .06), (8.06, .00, .78, .14, .07, .14), (8.27, -.06, .72, .07, .05, .10), (8.47, .06, .76, .11, .06, .10),
          (8.66, .16, .74, .07, .05, .08), (8.82, .26, .76, .12, .06, .12), (9.20, .22, .60, .07, .08, .12), (9.55, .10, .50, .05, .10, .10), (9.86, -.02, 1.02, .05, .06, .06), (10.05, .55, .98, .07, .10, .20),
          (10.70, .38, .84, .025, .12, .22), (11.30, .26, .92, .040, .12, .26), (12.10, .12, .90, .035, .12, .26), (13.05, .02, .95, .06, .12, .12)]
# wrinkles pulled between two points of the cloth: from, to, height, width, sag
CREASES = [((1.10, -1.00, 1.05), (.10, -2.45, .85), .040, .018, 0), ((1.24, -.98, .98), (1.10, -2.05, .74), .030, .024, .02),
           ((1.22, -.78, 1.00), (1.06, .30, .92), .030, .026, .05)]
# the cover's outline in the painting, clockwise from the left mirror; and the points of it that match corners of the model
OUTLINE = [(448, 350), (452, 333), (462, 325), (500, 314), (540, 290), (575, 268), (600, 262), (640, 258), (690, 254.5), (760, 253), (820, 254.5), (855, 258), (893, 266), (915, 276), (945, 296), (975, 317), (996, 329),
           (1006, 340), (1012, 356), (1020, 380), (1028, 415), (1036, 455), (1043, 482), (1050, 496), (1037, 508), (1009, 519), (989, 531), (967, 543), (931, 561), (912, 571), (861, 600), (841, 616), (816, 632), (777, 648),
           (751, 662), (713, 670), (687, 673), (623, 670), (558, 670), (526, 660), (443, 651), (425, 642), (360, 632), (275, 620), (250, 611), (222, 603), (234, 583), (243, 560), (255, 525), (262, 505), (270, 478), (283, 447),
           (293, 430), (305, 415), (330, 398), (360, 386), (400, 371), (440, 354)]
CORNERS = [(448, 350), (600, 262), (893, 266), (996, 329), (1050, 496), (912, 571), (687, 673), (425, 642), (222, 603), (293, 430), (400, 371)]


# -- the sheet -----------------------------------------------------------------------------------------


def _outline(n, out=0.0):
    """Points round the car seen from above, evenly spaced, with the way outward from each."""
    y, w = np.array(PLAN).T
    pts = np.concatenate([[(0, y[-1])], np.stack([-w[::-1], y[::-1]], 1), np.stack([w, y], 1), [(0, y[-1])]])     # tail, left side, nose, right side
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    t = np.linspace(0, s[-1], 4000, endpoint=False)
    p = np.stack([np.interp(t, s, pts[:, k]) for k in (0, 1)], 1)
    p = gaussian_filter1d(p, 45, axis=0, mode="wrap")
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0, append=p[:1]), axis=1))]
    t = np.linspace(0, s[-1], n, endpoint=False)
    p = np.stack([np.interp(t, s[:-1], p[:, k], period=s[-1]) for k in (0, 1)], 1)
    d = np.roll(p, -1, 0) - np.roll(p, 1, 0)
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    return p, np.stack([d[:, 1], -d[:, 0]], 1)


def sheet(rings=112, around=768, tight=.30, seed=4):
    """The cover, (rings, around, 3): ring 0 along the roof, the last one the hem. It lies where a ball of
    radius `tight` rolled over the car would touch, with its spare width in pleats."""
    sdf = saloon()
    rnd = np.random.default_rng(seed)
    edge, out = _outline(around)
    spine = np.stack([np.zeros(around), np.clip(edge[:, 1], -.70, 1.10)], 1)
    pad = int(tight / VOX) + 2
    solid = np.pad(sdf < 0, pad)
    solid[:, :, :pad + int(-LOW[2] / VOX)] = False
    near = distance_transform_edt(~solid) * VOX < tight
    snug = gaussian_filter(tight - distance_transform_edt(near) * VOX, 1.0)[pad:-pad, pad:-pad, pad:-pad]
    some = np.arange(0, around, 2)
    lean, r = np.linspace(math.pi / 2, -.42, 420), np.linspace(0, 2.9, 420)
    path = np.zeros((rings, len(some), 3))
    lie = np.interp(some, np.linspace(0, around, 47), np.r_[q := rnd.random(46), q[:1]]) * .05 + .015      # what rests on the floor
    for n, j in enumerate(some):
        way = (edge[j] - spine[j]) / max(np.linalg.norm(edge[j] - spine[j]), 1e-6)
        R, Z = r[None] * np.cos(lean)[:, None], .33 + r[None] * np.sin(lean)[:, None]
        at = np.stack([spine[j, 0] + way[0] * R, spine[j, 1] + way[1] * R, Z])
        d = map_coordinates(snug, ((at - LOW[:, None, None]) / VOX).reshape(3, -1), order=1, mode="nearest", cval=1).reshape(R.shape)
        k = np.minimum(len(r) - 2 - (d[:, :-1] < .012)[:, ::-1].argmax(1), len(r) - 2)[:, None]    # the outermost skin along each ray
        d0, d1 = (np.take_along_axis(d, k + e, 1)[:, 0] for e in (0, 1))
        far = r[k[:, 0]] + (r[1] - r[0]) * np.clip((.012 - d0) / (d1 - d0 + 1e-9), 0, 1)
        line = np.stack([far * np.cos(lean), .33 + far * np.sin(lean)], 1)
        line = gaussian_filter1d(line, 3, axis=0, mode="nearest")
        line[0, 0] = 0
        line = line[line[:, 1] > .004]
        line = np.concatenate([line, [[line[-1, 0] + .01, .004], [line[-1, 0] + lie[n], .004]]])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
        t = np.linspace(0, s[-1], rings)
        path[:, n, :2] = spine[j] + way * np.interp(t, s, line[:, 0])[:, None]
        path[:, n, 2] = np.interp(t, s, line[:, 1])
    P = np.empty((rings, around, 3))
    P[:, ::2] = path; P[:, 1::2] = (path + np.roll(path, -1, 1)) / 2
    P[1:] = gaussian_filter1d(P, 1.5, axis=1, mode="wrap")[1:]
    P += _folds(P, edge, out, rnd)
    calm = np.clip(np.arange(rings) / 12, 0, 1)[:, None, None]          # the fans at the ends of the ridge pucker
    P = P * calm + gaussian_filter(P, (3, 6, 0), mode=("nearest", "wrap", "nearest")) * (1 - calm)
    seam = np.unique(np.round(spine[:, 1], 4), return_inverse=True)[1]  # the first ring is a seam along the ridge
    P[0] = np.stack([np.bincount(seam, P[0, :, k]) / np.bincount(seam) for k in range(3)], 1)[seam]
    return P


def _pleats(L, rnd):
    """Every ridge of the skirts: (place round the hem at its top and at the floor, the height it starts at, how far
    it stands off, its reach to either side). Those the painter saw are PLEATS; the rest fall as they like."""
    got = [(at, at + drift, top, size, left, right) for at, drift, top, size, left, right in PLEATS]
    lo, hi = got[0][0] - .2, got[-1][0] + .2
    at = hi
    while at < lo + L:
        big = rnd.random()
        w = .07 + .07 * rnd.random()
        got.append((at, at + rnd.normal(0, .05), .62 + .30 * rnd.random(), .045 + .07 * big, w * (.6 + .8 * rnd.random()), w * (.6 + .8 * rnd.random())))
        at += .14 + .17 * rnd.random()
    for at in np.arange(0, L, .16):                       # and small ones between, that begin lower
        got.append((at + .12 * rnd.random(), at + .12 * rnd.random(), .35 + .43 * rnd.random(), (.018 + .026 * rnd.random()) * (.35 if 10.2 < at < 13.4 else 1), .03 + .03 * rnd.random(), .03 + .03 * rnd.random()))
    return got


def _folds(P, edge, out, rnd):
    """How far the spare cloth stands off, as pleats with a crisp ridge and flat sides that widen as they fall,
    and the CREASES pulled across the top. """
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(edge, axis=0), axis=1))]
    L = s[-1] + np.linalg.norm(edge[0] - edge[-1])
    z, push = P[..., 2], np.zeros(P.shape[:2])
    for top_s, foot_s, top, size, left, right in _pleats(L, rnd):
        h = np.clip((top - z) / top, 0, 1)
        x = (s[None] - top_s - (foot_s - top_s) * h + L / 2) % L - L / 2
        w = np.where(x < 0, left, right) * (.6 + .8 * h ** .8)
        soft = .005 + .16 * np.clip(1 - z / .16, 0, 1) ** 2
        t = np.sqrt((x / w) ** 2 + soft) - np.sqrt(soft)
        push = np.maximum(push, np.clip(1 - t, 0, 1) ** 1.25 * size * .55 * np.minimum(1, h * 3.2) ** .8 * (.75 + .35 * h))
    toe = np.clip(1 - z / .10, 0, 1) ** 2                 # it breaks on the floor and runs out in shallow loops
    calm = 1 - .7 * np.clip((s - 9.9) / .5, 0, 1)         # smoother down the far side, which the painter sees end on
    push += toe * (.045 + .030 * calm * np.interp(s, np.linspace(0, L, 90), np.r_[q := rnd.normal(0, 1, 89), q[:1]]))
    move = np.zeros_like(P)
    move[..., :2] = out[None] * push[..., None]
    face = np.cross(np.roll(P, -2, 1) - np.roll(P, 2, 1), np.gradient(P, axis=0))
    face /= np.linalg.norm(face, axis=2, keepdims=True) + 1e-9
    face *= np.sign(face[..., 2:3] + 1e-9)
    skin, across = cKDTree(P[2:].reshape(-1, 3)), P.reshape(-1, 3)
    for a, b, up, wide, sag in CREASES:                   # laid on the cloth: each point of the line drops to the nearest thread
        t = np.linspace(0, 1, 160)[:, None]
        line = np.array(a) + t * (np.array(b) - np.array(a)); line[:, 2] -= sag * 4 * t[:, 0] * (1 - t[:, 0])
        line = gaussian_filter1d(skin.data[skin.query(line)[1]], 14, axis=0, mode="nearest")
        wide = max(wide, .030)
        away, n = cKDTree(line).query(across, distance_upper_bound=wide * 6)
        near = np.isfinite(away)
        lift = np.zeros(len(across))
        lift[near] = up * np.sin(np.pi * np.clip(n[near] / 159, .03, .97)) ** .5 * np.exp(1 - np.sqrt(1 + (away[near] / wide) ** 2))
        move += face * lift.reshape(z.shape)[..., None]
    return move


def _along(line, n):
    """n points evenly spaced along a line of points."""
    line = np.asarray(line, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    return np.stack([np.interp(np.linspace(0, s[-1], n), s, line[:, k]) for k in (0, 1)], 1)


def _ease(P, eye, rounds=2):
    """Shift the sheet across the painter's view, never by much, until its outline lies on OUTLINE. What rests on the floor
    slides along it."""
    from skimage.measure import find_contours
    k = 2
    for _ in range(rounds):
        q = eye.see(P.reshape(-1, 3)).reshape(*P.shape[:2], 2)
        im = Image.new("L", (1280 * k, 720 * k)); d = ImageDraw.Draw(im)
        nxt = np.roll(q, -1, 1)
        for i in range(P.shape[0] - 1):
            for j in range(P.shape[1]):
                d.polygon([tuple(v * k) for v in (q[i, j], q[i + 1, j], nxt[i + 1, j], nxt[i, j])], fill=255)
        shape = max(find_contours(gaussian_filter(np.pad(np.asarray(im, float), 1), 1.5), 128), key=len)[:, ::-1] / k
        if ((shape[:-1, 0] * shape[1:, 1] - shape[1:, 0] * shape[:-1, 1]).sum() < 0):      # the same way round as OUTLINE
            shape = shape[::-1]
        want = np.array(OUTLINE, float); at = [OUTLINE.index(c) for c in CORNERS]
        src, dst = [], []
        ends = [np.linalg.norm(shape - want[i], axis=1).argmin() for i in at]
        for n, i in enumerate(at):
            i2, e, e2 = at[(n + 1) % len(at)], ends[n], ends[(n + 1) % len(at)]
            a = want[i:i2 + 1] if i2 > i else np.concatenate([want[i:], want[:i2 + 1]])
            b = shape[e:e2 + 1] if e2 > e else np.concatenate([shape[e:], shape[:e2 + 1]])
            m = max(3, int(len(a) * 1.6))
            dst.append(_along(a, m)[:-1]); src.append(_along(b, m)[:-1])
        src, dst = np.concatenate(src), np.concatenate(dst)
        print("  cover outline off by", np.round(np.linalg.norm(dst - src, axis=1).max(), 1), "px at most")
        go = RBFInterpolator(np.concatenate([src, [(100, 100), (1200, 100), (1200, 900), (100, 900)]]), np.concatenate([dst - src, np.zeros((4, 2))]), smoothing=8, kernel="thin_plate_spline")
        flat = q.reshape(-1, 2); to = flat + go(flat)
        p, at0 = P.reshape(-1, 3), np.array(eye.at)
        ray = eye.rays(to)
        depth = ((p - at0) @ np.array(eye.f))[:, None]
        air = at0 + ray * depth
        down = np.minimum(ray[:, 2:3], -.02)
        ground = at0 + ray * ((p[:, 2:3] - at0[2]) / down)
        g = np.clip(1 - p[:, 2:3] / .12, 0, 1)
        P = (air * (1 - g) + ground * g).reshape(P.shape)
        P[..., 2] = np.maximum(P[..., 2], .004)
    return P


# The light on the cloth, in the painting's pixels. First its broad tones, below and above the edge of the bonnet:
SKIRT = [(250, 560, 33, 31, 34), (280, 480, 50, 46, 46), (320, 520, 31, 30, 35), (360, 560, 35, 34, 38), (400, 600, 28, 27, 32), (440, 520, 32, 31, 36), (400, 470, 40, 39, 42), (480, 470, 41, 39, 43), (600, 470, 40, 39, 43),
         (480, 560, 29, 28, 33), (560, 560, 26, 25, 30), (640, 560, 25, 24, 29), (680, 500, 31, 30, 35), (720, 432, 51, 48, 51), (762, 416, 50, 48, 50), (600, 464, 46, 44, 47), (440, 460, 52, 49, 51), (520, 465, 49, 47, 49), (360, 465, 46, 44, 47), (760, 540, 25, 24, 29), (800, 480, 31, 30, 36), (840, 395, 27, 26, 31), (880, 440, 23, 22, 27),
         (880, 540, 28, 27, 33), (560, 650, 27, 26, 31), (700, 650, 25, 24, 29), (800, 600, 26, 25, 30), (850, 285, 60, 56, 60), (850, 308, 40, 38, 45), (920, 300, 64, 62, 75), (960, 320, 72, 70, 84), (920, 360, 51, 50, 59),
         (940, 400, 42, 41, 49), (960, 440, 38, 37, 45), (960, 500, 29, 28, 34), (1000, 365, 66, 64, 80), (1000, 460, 31, 30, 36), (1012, 420, 40, 39, 48), (930, 540, 33, 32, 37)]
TOP = [(300, 425, 165, 140, 126), (322, 420, 148, 123, 110), (360, 400, 117, 98, 90), (360, 430, 88, 76, 72), (400, 400, 100, 87, 81), (440, 400, 88, 77, 75), (520, 400, 87, 76, 75), (600, 400, 92, 81, 79), (600, 380, 86, 76, 74),
       (680, 400, 93, 81, 79), (720, 400, 94, 82, 80), (700, 420, 74, 66, 65), (640, 430, 74, 66, 65), (520, 440, 71, 64, 62), (440, 440, 68, 61, 59), (400, 435, 74, 66, 63), (460, 360, 64, 60, 60), (520, 345, 47, 45, 48),
       (560, 340, 53, 50, 52), (600, 320, 51, 49, 52), (640, 340, 56, 53, 54), (560, 300, 46, 44, 47), (600, 280, 51, 49, 52), (680, 300, 61, 57, 57), (720, 280, 78, 69, 68), (780, 275, 84, 73, 72), (760, 300, 70, 64, 62),
       (760, 330, 62, 56, 56), (680, 265, 85, 78, 80), (780, 262, 104, 93, 92), (620, 268, 62, 58, 62), (700, 365, 73, 65, 64), (640, 370, 77, 70, 69), (760, 345, 60, 56, 56), (500, 330, 44, 42, 47), (800, 375, 66, 59, 59)]
TOP_EDGE = [(430, 330), (500, 300), (560, 260), (680, 240), (835, 240), (838, 258), (822, 270), (809, 300), (801, 340), (799, 352), (832, 346), (893, 334), (862, 353), (836, 371), (790, 387), (745, 404), (700, 422), (672, 438), (656, 452),
            (600, 453), (540, 462), (470, 462), (430, 444), (400, 452), (345, 464), (312, 450), (290, 442), (262, 462), (262, 420), (330, 370)]
# and then its folds: way of the brush, points, width, colour at the start and at the end, strength, softness
FOLDS = [
    # pockets of shade
    ("fill", [(833, 282), (852, 300), (874, 323), (835, 316)], 0, (38, 36, 42), None, .9, 2.5), ("fill", [(828, 282), (815, 300), (805, 337), (812, 346), (830, 336), (831, 310)], 0, (42, 40, 43), None, .9, 2),
    ("line", [(885, 340), (830, 357), (780, 368), (740, 377), (705, 386)], 11, (42, 40, 44), (72, 64, 63), .9, 2.5), ("line", [(884, 372), (866, 430), (846, 470)], 13, (21, 20, 25), (24, 23, 28), .8, 4),
    ("line", [(897, 355), (894, 440), (888, 540), (900, 566)], 9, (20, 19, 24), (25, 24, 29), .9, 2.5), ("line", [(756, 465), (763, 540), (772, 604)], 9, (19, 18, 23), (21, 20, 25), .85, 2.5), ("line", [(738, 470), (742, 540), (752, 620)], 8, (22, 21, 26), (22, 21, 26), .7, 3),
    ("line", [(790, 445), (802, 520), (828, 592)], 10, (24, 23, 28), (22, 21, 26), .7, 3), ("line", [(1001, 385), (1010, 440), (1022, 500)], 10, (30, 29, 36), (24, 23, 28), .8, 3), ("line", [(942, 450), (950, 505), (972, 532)], 13, (31, 30, 36), (24, 23, 28), .7, 4),
    ("line", [(910, 350), (911, 430), (915, 505), (930, 552)], 3.5, (30, 29, 35), (24, 23, 28), .9, 1), ("line", [(691, 480), (697, 560), (706, 640)], 12, (22, 21, 26), (20, 19, 24), .75, 3.5), ("line", [(655, 480), (640, 550), (618, 620), (590, 655)], 11, (24, 23, 28), (22, 21, 26), .75, 3.5),
    ("line", [(527, 490), (545, 545), (548, 600)], 15, (26, 25, 30), (22, 21, 26), .6, 5), ("line", [(425, 470), (420, 560), (416, 630)], 11, (28, 27, 32), (21, 20, 25), .75, 3.5), ("line", [(322, 470), (321, 540), (312, 600)], 10, (30, 28, 32), (22, 21, 26), .7, 3.5),
    ("line", [(386, 490), (380, 550), (392, 610)], 16, (32, 31, 36), (24, 23, 28), .5, 5), ("line", [(469, 480), (470, 560), (462, 625)], 12, (31, 30, 35), (24, 23, 28), .6, 4), ("line", [(272, 480), (268, 540), (274, 590)], 6, (38, 34, 36), (27, 25, 29), .8, 2),
    # the front skirt's ridges, from the left
    ("line", [(285, 446), (278, 470), (275, 500), (277, 540), (280, 568)], 5, (150, 126, 114), (52, 46, 47), .9, 1.2), ("line", [(296, 440), (292, 466), (296, 492)], 4, (112, 94, 86), (52, 48, 49), .8, 1.3),
    ("line", [(326, 438), (311, 470), (300, 500), (290, 542), (283, 580), (277, 616)], 5.5, (150, 128, 117), (70, 63, 62), .95, 1.2), ("line", [(345, 422), (338, 452), (331, 478)], 7, (104, 89, 83), (44, 42, 44), .8, 2),
    ("line", [(398, 428), (385, 446), (372, 475), (363, 510), (357, 550), (350, 590), (338, 624)], 6.5, (84, 75, 72), (48, 45, 49), .9, 1.6), ("fill", [(431, 520), (426, 642), (452, 647), (441, 590)], 0, (45, 43, 47), None, .85, 2.5),
    ("line", [(438, 418), (434, 440), (433, 480), (431, 530), (429, 590), (427, 640)], 5, (104, 91, 87), (52, 49, 52), .95, 1.1), ("line", [(428.5, 480), (427.5, 560), (423.5, 641)], 2, (24, 22, 26), (16, 15, 19), .9, .6),
    ("line", [(486, 436), (478, 454), (476, 480), (478, 530)], 3.5, (60, 56, 57), (38, 36, 41), .7, 1.5), ("line", [(540, 432), (527, 454), (518, 490), (510, 530), (500, 570), (486, 605), (476, 636)], 8, (66, 61, 62), (44, 42, 46), .9, 2),
    ("line", [(606, 432), (596, 454), (588, 490), (579, 530), (570, 565), (556, 600), (540, 630), (522, 652)], 9, (64, 60, 61), (44, 42, 46), .9, 2.2), ("line", [(664, 438), (646, 457), (622, 485), (605, 520)], 5, (54, 51, 54), (34, 33, 38), .6, 2),
    ("fill", [(670, 452), (661, 520), (650, 580), (636, 640), (628, 664), (706, 656), (692, 600), (682, 530)], 0, (40, 39, 43), None, .85, 3), ("line", [(672, 444), (668, 460), (663, 510), (653, 575), (640, 630), (629, 660)], 6, (64, 60, 62), (56, 53, 56), .9, 1.8),
    ("line", [(673, 460), (680, 530), (690, 595), (700, 645)], 3, (58, 55, 58), (46, 44, 48), .7, 1.2), ("line", [(658, 470), (646, 540), (630, 610), (612, 655)], 2.2, (20, 19, 23), (16, 15, 19), .8, .8),
    ("line", [(706, 430), (712, 462), (722, 500), (720, 580), (722, 640)], 4, (52, 50, 54), (40, 38, 43), .7, 1.6), ("line", [(745, 452), (748, 490), (753, 540), (760, 590), (774, 624), (792, 633)], 6, (54, 52, 56), (62, 59, 65), .9, 1.6),
    ("line", [(762, 428), (766, 470), (772, 530), (777, 580), (786, 612)], 4, (60, 56, 60), (48, 46, 51), .85, 1.3), ("line", [(794, 422), (805, 460), (815, 500), (830, 550), (848, 590), (862, 600)], 6, (56, 53, 57), (64, 61, 67), .95, 1.5),
    # cloth hung from the mirror's corner
    ("line", [(892, 340), (850, 378), (805, 396), (768, 400)], 5, (52, 49, 53), (42, 40, 44), .8, 1.8), ("line", [(891, 345), (864, 395), (832, 416), (786, 408)], 7, (46, 44, 49), (44, 42, 46), .85, 2.2), ("line", [(893, 350), (874, 420), (857, 480), (836, 525)], 6, (48, 46, 51), (38, 37, 42), .8, 2),
    ("line", [(895, 350), (884, 430), (868, 510), (848, 575)], 4.5, (46, 44, 49), (36, 35, 40), .75, 1.6), ("line", [(800, 426), (826, 458), (852, 480)], 7, (42, 40, 44), (36, 35, 40), .8, 2.2),
    ("line", [(833, 318), (865, 325), (888, 330)], 2.6, (186, 178, 182), (170, 164, 172), .95, .7), ("line", [(886, 329.5), (898, 334), (904, 344), (906, 360), (905.5, 385)], 3, (176, 170, 178), (100, 99, 112), .95, .7),
    ("line", [(905.5, 380), (905, 420), (907, 470), (910, 520), (916, 550), (927, 565)], 3.6, (100, 98, 111), (66, 65, 74), .95, .9), ("line", [(908, 385), (916, 430), (926, 480), (939, 520), (955, 539), (967, 542)], 4.2, (74, 72, 84), (92, 88, 98), .95, 1.1),
    # the far side
    ("line", [(842, 264), (858, 290), (878, 326)], 3, (84, 79, 85), (56, 54, 62), .85, 1.2), ("line", [(862, 262), (886, 300), (906, 338), (926, 378)], 4, (90, 86, 97), (54, 53, 63), .85, 1.5), ("line", [(887, 268), (916, 310), (936, 350), (950, 392)], 5, (104, 101, 119), (54, 53, 64), .9, 1.8),
    ("line", [(916, 284), (944, 318), (962, 352), (972, 400)], 4, (120, 117, 137), (52, 51, 61), .9, 1.4), ("line", [(938, 294), (966, 325), (986, 350), (1001, 378), (1015, 430), (1028, 480), (1035, 505)], 4, (140, 137, 158), (118, 116, 136), .95, 1.1),
    ("line", [(990, 362), (993, 400), (990, 440), (984, 480), (962, 522)], 5.5, (66, 65, 78), (48, 47, 55), .85, 1.8), ("line", [(970, 372), (967, 420), (955, 478)], 7, (52, 51, 61), (38, 37, 44), .8, 2.4), ("line", [(932, 380), (934, 430), (944, 480)], 5, (52, 51, 61), (38, 37, 44), .7, 2),
    # roof, screen and bonnet
    ("fill", [(838, 320), (890, 331), (856, 341), (826, 346)], 0, (72, 65, 64), None, .9, 1.5), ("line", [(827, 268), (812, 295), (804, 328), (799, 352)], 6.5, (98, 86, 84), (86, 75, 73), .9, 1.6), ("line", [(831, 288), (828, 311), (832, 325), (825, 340)], 3, (84, 75, 74), (104, 92, 89), .85, 1),
    ("line", [(803, 308), (785, 336), (757, 353), (734, 361)], 4.5, (78, 69, 68), (84, 75, 73), .75, 1.6), ("line", [(797, 330), (782, 348), (770, 357)], 3.5, (82, 72, 70), (78, 69, 68), .7, 1.4), ("line", [(720, 306), (690, 336), (650, 350), (600, 362)], 8, (66, 61, 60), (74, 68, 67), .55, 3),
    ("line", [(690, 290), (630, 336), (585, 354)], 7, (60, 57, 57), (66, 61, 61), .45, 3), ("line", [(626, 272), (592, 318), (560, 344), (530, 354)], 7, (60, 57, 58), (62, 58, 58), .5, 2.6), ("line", [(590, 270), (550, 305), (505, 335), (470, 352)], 6, (56, 54, 57), (60, 56, 57), .5, 2.4),
    ("line", [(740, 300), (715, 330), (690, 345)], 6, (56, 52, 53), (56, 52, 53), .5, 2.6), ("line", [(700, 356), (640, 358), (560, 363), (480, 364), (430, 372)], 3, (92, 83, 81), (94, 84, 81), .65, 1.2), ("line", [(760, 361), (690, 371), (600, 380), (540, 388)], 3, (98, 88, 85), (92, 82, 80), .7, 1.3),
    ("line", [(893, 333), (850, 345), (800, 353.5), (740, 367), (690, 382), (640, 396), (590, 412), (528, 428)], 3.4, (138, 127, 122), (92, 81, 79), .95, 1), ("line", [(836, 371), (790, 387), (745, 404), (702, 420), (674, 437), (659, 452)], 2.4, (96, 86, 84), (74, 66, 65), .9, .9),
    ("line", [(470, 372), (420, 392), (380, 420), (356, 442)], 5, (98, 85, 80), (96, 82, 76), .5, 2), ("line", [(412, 380), (362, 398), (334, 420), (326, 438)], 5, (140, 119, 109), (156, 132, 120), .6, 2), ("line", [(520, 392), (470, 412), (430, 436)], 6, (92, 80, 78), (84, 73, 70), .5, 2.4),
    ("fill", [(462, 326), (500, 314), (470, 336), (452, 347)], 0, (62, 57, 57), None, .9, 1.5), ("line", [(500, 315), (478, 331), (455, 346)], 3, (110, 103, 105), (78, 71, 71), .8, .8)]
# the thin light along the outline: points, width, colour from end to end
RIMS = [((448, 350), (500, 314), 2, (122, 112, 112), (120, 112, 116)), ((600, 262), (893, 266), 4, (170, 163, 174), (206, 200, 218)), ((855, 258), (1012, 356), 4, (200, 195, 215), (188, 185, 208)),
        ((1006, 340), (1050, 496), 3.6, (160, 158, 180), (128, 126, 144)), ((222, 603), (293, 430), 3.6, (150, 134, 126), (224, 200, 183)), ((283, 447), (440, 354), 4, (236, 212, 194), (190, 171, 162)),
        ((1050, 496), (777, 648), 2.2, (96, 93, 104), (62, 59, 61)), ((816, 632), (222, 603), 2.2, (62, 59, 61), (110, 98, 92))]
SCREEN_RIM = [(400, 371), (440, 354), (460, 346), (500, 314), (540, 290), (575, 268), (600, 262), (640, 258)]


@tex.cached
def cloth_light(rect=(200, 235, 1075, 695), scale=2.4, seed=7):
    """The cover as the painter lit it: tones, then folds stroke by stroke, then the light along its outline."""
    s = Sheet(rect, scale)
    yy, xx = np.mgrid[rect[1]:rect[3]:s.h * 1j, rect[0]:rect[2]:s.w * 1j]

    def tones(marks):
        m = np.array(marks, float)
        gy, gx = np.mgrid[rect[1]:rect[3]:58j, rect[0]:rect[2]:110j]
        t = RBFInterpolator(m[:, :2], m[:, 2:] / 255, kernel="linear", smoothing=1)(np.stack([gx.ravel(), gy.ravel()], 1)).reshape(58, 110, 3)
        return np.clip(np.stack([map_coordinates(t[..., k], [(yy - rect[1]) / (rect[3] - rect[1]) * 57, (xx - rect[0]) / (rect[2] - rect[0]) * 109], order=3) for k in range(3)], -1), .06, 1)
    s.a = tones(SKIRT)
    mask = Image.new("L", (s.w, s.h)); ImageDraw.Draw(mask).polygon([s.pt(*p) for p in TOP_EDGE], fill=255)
    crisp, soft = (gaussian_filter(np.asarray(mask, float) / 255, w * scale) for w in (1.2, 6))
    front = np.clip((xx - 640) / 40, 0, 1)                                 # the bonnet rolls over softly in front, and has an edge at the side
    top = np.where(yy > 380, soft * (1 - front) + crisp * front, crisp)[..., None]
    s.a = s.a * (1 - top) + tones(TOP) * top
    rnd = np.random.default_rng(seed)

    def lay(draw, pts, margin, blur, power, colour):
        """Paint one shape into the part of the sheet it touches: draw(pen, to_pixels), softened by blur."""
        p = np.array([s.pt(*q) for q in pts])
        x0, y0 = np.maximum(np.floor(p.min(0) - margin * scale), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(p.max(0) + margin * scale), (s.w, s.h)).astype(int)
        if x1 <= x0 or y1 <= y0:
            return
        im = Image.new("L", (int(x1 - x0), int(y1 - y0)))
        draw(ImageDraw.Draw(im), [(x - x0, y - y0) for x, y in p])
        a = gaussian_filter(np.asarray(im, np.float32) / 255, blur * scale)[..., None] * power
        s.a[y0:y1, x0:x1] = s.a[y0:y1, x0:x1] * (1 - a) + colour(xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]) / 255 * a

    def brush(pts, width, c0, c1, power, blur, taper=True):
        q = _along(gaussian_filter1d(_along(pts, 120), 3 if taper else 4, axis=0, mode="nearest"), 90)

        def draw(d, p):
            for i, (a, b) in enumerate(zip(p, p[1:])):
                t = i / (len(p) - 2)
                w, f = (min(1, .35 + 3 * t, .35 + 4 * (1 - t)), min(1, .3 + 5 * t, .15 + 4 * (1 - t))) if taper else (1, 1)
                d.line([a, b], fill=int(255 * f), width=max(1, round(width * scale * w)))

        def colour(x, y):                                                   # runs from one end to the other
            run = q[-1] - q[0]
            u = np.clip(((x - q[0][0]) * run[0] + (y - q[0][1]) * run[1]) / (run ** 2).sum(), 0, 1)[..., None]
            return np.array(c0) * (1 - u) + np.array(c1) * u
        lay(draw, q, width + 4 * blur, blur, power, colour)

    for kind, pts, width, c0, c1, power, blur in FOLDS[:17]:
        if kind == "line":
            brush(pts, width, c0, c1, power, blur)
    for _ in range(230):                                                    # small slack between the great folds, falling as they do
        x = rnd.uniform(270, 1015); y = rnd.uniform(455, 600) if x < 790 else rnd.uniform(300, 520)
        L = rnd.uniform(25, 80); run = -.30 + .9 * np.clip((x - 420) / 520, 0, 1) if x < 790 else .55 - .5 * np.clip((x - 900) / 100, 0, 1)
        i, j = (np.clip([(y - rect[1]) * scale, (x - rect[0]) * scale], 0, [s.h - 1, s.w - 1])).astype(int)
        c = s.a[i, j] * 255 * (rnd.uniform(1.12, 1.4) if rnd.random() < .5 else rnd.uniform(.72, .9))
        brush([(x, y), (x + L * run * .4, y + L * .5), (x + L * run * .7, y + L)], rnd.uniform(1.5, 6), c, c, .5, rnd.uniform(.7, 2))
    for _ in range(90):                                                    # and flat facets with one sharp side, as cloth breaks
        x, y = rnd.uniform(285, 780), rnd.uniform(465, 590)
        L, w = rnd.uniform(30, 90), rnd.uniform(4, 11) * rnd.choice((-1, 1))
        i, j = (np.clip([(y - rect[1]) * scale, (x - rect[0]) * scale], 0, [s.h - 1, s.w - 1])).astype(int)
        c = s.a[i, j] * 255 * (rnd.uniform(1.1, 1.3) if rnd.random() < .5 else rnd.uniform(.74, .9))
        fall = -.22 + .7 * np.clip((x - 420) / 500, 0, 1)
        tri = [(x, y), (x + L * fall, y + L), (x + L * fall * .6 + w, y + L * rnd.uniform(.3, .8))]
        lay(lambda d, p: d.polygon(p, fill=255), tri, 5, 1.1, .45, lambda x, y, c=c: c)
    for kind, pts, width, c0, c1, power, blur in FOLDS:
        if kind == "fill":
            lay(lambda d, p: d.polygon(p, fill=255), pts, 4 * blur, blur, power, lambda x, y: np.array(c0, float))
        else:
            brush(pts, width, c0, c1, power, blur)
            if width >= 3.5 and power > .6:                                 # a crest and a drawn edge keep it crisp
                p, mean = np.array(pts, float), np.add(c0, c1) / 2
                brush(p - (width * .16, 0), 1.0, np.array(c0) * 1.22, np.array(c1) * 1.16, .55, .3)
                brush(p + (width * .62, 0), 1.2, mean * .50 + 4, mean * .45 + 4, .70, .3)
    way = [_along(pts, 24) for kind, pts, *_ in FOLDS if kind == "line"]     # cloth creases run with the folds beside them
    flow = cKDTree(np.concatenate([w[:-1] for w in way])); dirs = np.concatenate([np.diff(w, axis=0) for w in way])
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
    tone = lambda x, y: s.a[int(np.clip((y - rect[1]) * scale, 0, s.h - 1)), int(np.clip((x - rect[0]) * scale, 0, s.w - 1))] * 255

    def crease(x, y, L, k, width, power, blur):
        p = [np.array((x, y), float)]
        for _ in range(8):
            far, i = flow.query(p[-1], k=5)
            d = dirs[i] * np.sign(dirs[i] @ dirs[i[0]])[:, None]
            d = (d / (far[:, None] + 3)).sum(0); p.append(p[-1] + d / np.linalg.norm(d) * L / 8)
        brush(p, width, tone(x, y) * k, tone(*p[-1]) * k, power, blur)
    for _ in range(330):                                                    # the finest creases, a pen's width: down the skirts,
        x = rnd.uniform(262, 1025); y = rnd.uniform(446, 600) if x < 790 else rnd.uniform(275, 520)
        crease(x, y, rnd.uniform(25, 100), rnd.uniform(1.12, 1.38) if rnd.random() < .45 else rnd.uniform(.55, .78), rnd.uniform(.8, 1.9), .55, .4)
    for _ in range(260):                                                    # and drawn out across bonnet and glass
        x, y = rnd.uniform(330, 800), rnd.uniform(262, 440)
        if (y < 355 and x < 470 + (355 - y) * 1.6) or y > 455 - max(0, x - 640) * .45 or y < 400 - (x - 300) * .55:
            continue
        crease(x, y, rnd.uniform(30, 120), rnd.uniform(1.06, 1.20) if rnd.random() < .5 else rnd.uniform(.80, .93), rnd.uniform(1, 3), .5, .6)
    hem = OUTLINE[OUTLINE.index((1050, 496)):OUTLINE.index((222, 603)) + 1]
    brush([(x, y - 9) for x, y in hem], 9, (24, 23, 28), (24, 23, 28), .45, 3, False)
    ring = OUTLINE + OUTLINE
    for a, b, width, c0, c1 in RIMS:
        i = ring.index(a); brush(ring[i:ring.index(b, i) + 1], width, c0, c1, .95, .8, False)
    brush(SCREEN_RIM, 3.2, (176, 160, 153), (170, 163, 174), .95, .8, False)
    along = _along(hem, 400)
    i = 5
    while i < 385:                                                          # the hem lies in loops, with a crease running up between them
        n = min(399, i + int(rnd.uniform(9, 26)))
        t = np.linspace(0, 1, 9)[:, None]
        loop = along[i] + (along[n] - along[i]) * t - np.hstack([0 * t, 2.5 + rnd.uniform(3, 7) * np.sin(np.pi * t)])
        brush(loop + (0, 2.6), 2.2, (17, 16, 20), (17, 16, 20), .7, .5); brush(loop, 1.3, (60, 57, 62), (52, 50, 55), .75, .35)
        x, y = along[i]
        crease(x, y - 2, -rnd.uniform(16, 46), .60, 1.8, .8, .4)
        i = n
    grain = tex.strokes(1024, 1024, 5000, 60, 3, seed, 1.3, .5)
    grain = np.tile(grain, (2, 3))[:s.h, :s.w]
    return np.clip(s.a * (1 + (grain[..., None] - .5) * .08), 0, 1)


LIT = .8            # the even light the drawn cloth is stored under (build.bake keeps it: tag(given=))


RECT, SCALE = (200, 235, 1075, 695), 2.34


def _given(rgb):
    """Colours as the painter sees them -> what the material must hold under the constant light LIT. The app's finish lifts the
    darks a little and greens the greys, so both are held down here."""
    rgb = np.clip(rgb - .034 * np.clip(1 - rgb / .36, 0, 1), 0, 1) * (1.0, .968, .985)
    x = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4) / LIT
    return np.clip(np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055), 0, 1)


def _paint(P, at, eye, seed=6):
    """The cloth's own picture, laid on the sheet: what the painter saw comes from `cloth_light`, the rest is shaded to
    go with it. Returns it with how plainly the painter sees each part (0..1)."""
    H, W = 1024, 4096
    big = zoom(np.pad(P, ((0, 0), (8, 8), (0, 0)), mode="wrap"), (H / P.shape[0], W / P.shape[1], 1), order=1, mode="nearest", grid_mode=True)
    big = big[:, (extra := (big.shape[1] - W) // 2):extra + W]
    n = np.cross(np.roll(big, -4, 1) - np.roll(big, 4, 1), np.gradient(gaussian_filter1d(big, 3, axis=0), axis=0))
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    n *= np.sign((n * (big - [0, 0, .45])).sum())
    slack = np.tanh((tex.fbm(W, W, 9, 60, 3, seed)[:H] - .5) * 9)
    lit = lambda way, k: np.clip((n * (np.array(way) / np.linalg.norm(way))).sum(2), 0, 1)[..., None] * np.array(k)
    rest = (np.array((.115, .112, .130)) + lit((-.3, -.3, 1), (.20, .175, .165)) + lit((.2, 1, .35), (.10, .10, .13))) * (1 + .13 * slack)[..., None]
    world = (big + np.array(at)).reshape(-1, 3)
    q = eye.see(world); z = (world - np.array(eye.at)) @ np.array(eye.f)
    ij = np.clip(q[:, ::-1] / 2, 0, [359, 639]).astype(int)
    near = np.full((360, 640), 1e3); np.minimum.at(near, (ij[:, 0], ij[:, 1]), z)
    near = minimum_filter(near, 3)
    seen = np.clip(1 - (z - near[ij[:, 0], ij[:, 1]] - .34) / .20, 0, 1).reshape(H, W)
    seen = np.clip(gaussian_filter(seen, 3, mode=("nearest", "wrap")), 0, 1)[..., None]
    art = np.asarray(Image.open(cloth_light(RECT, SCALE)).convert("RGB"), np.float32) / 255
    where = [(q[:, 1] - RECT[1]) * SCALE, (q[:, 0] - RECT[0]) * SCALE]
    drawn = np.stack([map_coordinates(art[..., k], where, order=1, mode="nearest") for k in range(3)], -1).reshape(H, W, 3)
    return _given(drawn * seen + rest * (1 - seen)), seen[..., 0]


def car_cover(hero, at=(0, 0, 0), rings=120, around=768, top=46):
    """The sheet as one object, for a painter at `hero`. Above ring `top` it is woven half as fine: there is nothing
    but slow curves there. Where the painter sees it, the drawing is laid on straight from his eye, so its lines stay crisp."""
    eye, at = Eye(hero), np.array(at, float)
    P = _ease(sheet(rings, around) + at, eye) - at
    key = repr((np.round(P[::7, ::13], 4).tolist(), hero, inspect.getsource(_paint), Path(cloth_light()).name))
    path, seen_path, art_path = (tex.CACHE / f"car-cover-{part}-{hashlib.sha1(key.encode()).hexdigest()[:12]}.png" for part in ("round", "seen", "fine"))
    if not seen_path.is_file():
        rgb, seen = _paint(P, at, eye)
        Image.fromarray((rgb * 255 + .5).astype(np.uint8)).save(path)
        art = np.asarray(Image.open(cloth_light(RECT, SCALE)).convert("RGB"), np.float32) / 255
        Image.fromarray((_given(art) * 255 + .5).astype(np.uint8)).save(art_path)
        Image.fromarray((seen * 255 + .5).astype(np.uint8)).save(seen_path)
    material, drawn = (mat(name, (1, 1, 1), 1.0, image=str(p), double=True) for name, p in (("car-cover", path), ("car-cover-drawn", art_path)))
    for m in (material, drawn):
        m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0      # no sheen from the room: its darks stay dark
    ids = np.full((rings, around), -1)
    ids[top:] = np.arange((rings - top) * around).reshape(-1, around)
    ids[:top, ::2] = (rings - top) * around + np.arange(top * around // 2).reshape(top, -1)
    verts = np.concatenate([P[top:].reshape(-1, 3), P[:top, ::2].reshape(-1, 3)])
    faces = []
    for i in range(rings - 1):
        step = 2 if i < top else 1
        for j in range(0, around, step):
            n = (j + step) % around
            a, b, c, d = ids[i, j], ids[i + 1, j], ids[i + 1, n], ids[i, n]
            faces.append((a, b, ids[i + 1, j + 1], c, d) if i == top - 1 else (a, b, c, d))
    row = np.empty(len(verts)); col = np.empty(len(verts))
    for i in range(rings):
        for j in range(0, around, 2 if i < top else 1):
            row[ids[i, j]], col[ids[i, j]] = i, j
    uv = []
    for f in faces:                                       # the last column closes on the first: carry u past 1 there
        u = [col[k] for k in f]
        wrap = max(u) - min(u) > around / 2
        uv += [((a + (around if wrap and a < around / 2 else 0) + .5) / around, 1 - (row[k] + .5) / rings) for k, a in zip(f, u)]
    o = mesh_obj("car-cover", verts + at, faces, material, smooth=True)
    seen = np.asarray(Image.open(seen_path), float)
    h, w = seen.shape
    plain = seen[np.minimum((row + .5) / rings * h, h - 1).astype(int), np.minimum((col + .5) / around * w, w - 1).astype(int)] > 235
    q = (eye.see(verts + at) - RECT[:2]) / (RECT[2] - RECT[0], RECT[3] - RECT[1])
    o.data.materials.append(drawn)
    n = 0
    for f, face in zip(faces, o.data.polygons):
        if plain[list(f)].all():
            face.material_index = 1
            uv[n:n + len(f)] = [(q[k, 0], 1 - q[k, 1]) for k in f]
        n += len(f)
    o.data.uv_layers["UVMap"].data.foreach_set("uv", np.ravel(uv))
    return tag(o, light="vertex", given=LIT)
