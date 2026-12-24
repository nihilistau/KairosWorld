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
from kw3d.drawn import LIT, as_seen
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
           (1006, 340), (1012, 356), (1020, 380), (1028, 415), (1036, 455), (1043, 482), (1050, 496), (1044, 501), (1037, 508), (1024, 511), (1012, 519), (1002, 519), (995, 526), (969, 541), (957, 547), (931, 562), (912, 571), (880, 589), (862, 599), (856, 607), (841, 616), (827, 622), (820, 631),
           (800, 642), (781, 644), (770, 648), (764, 657), (751, 664), (738, 669), (712, 670), (687, 673), (655, 671), (600, 671), (545, 671), (536, 666), (526, 660), (508, 659), (487, 652), (470, 650), (449, 656), (437, 650), (425, 642),
           (418, 638), (400, 634), (380, 634), (355, 630), (330, 624), (320, 618), (300, 620), (280, 621), (273, 616), (250, 611), (222, 603), (234, 583), (243, 560), (255, 525), (262, 505), (270, 478), (283, 447),
           (293, 430), (305, 415), (330, 398), (360, 386), (400, 371), (440, 354)]
CORNERS = [(448, 350), (600, 262), (893, 266), (996, 329), (1050, 496), (912, 571), (687, 673), (425, 642), (222, 603), (293, 430), (400, 371)]


# -- the sheet -----------------------------------------------------------------------------------------


def _outline(n):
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
       (560, 340, 46, 44, 46), (600, 320, 47, 45, 48), (640, 340, 56, 53, 54), (560, 300, 46, 44, 47), (600, 280, 51, 49, 52), (680, 300, 55, 51, 52), (720, 280, 78, 69, 68), (780, 275, 76, 67, 66), (760, 300, 62, 57, 56),
       (760, 330, 62, 56, 56), (680, 265, 85, 78, 80), (780, 262, 104, 93, 92), (620, 268, 62, 58, 62), (700, 365, 73, 65, 64), (640, 370, 77, 70, 69), (760, 345, 60, 56, 56), (500, 330, 44, 42, 47), (800, 375, 66, 59, 59)]
TOP_EDGE = [(430, 330), (500, 300), (560, 260), (680, 240), (835, 240), (838, 258), (822, 270), (809, 300), (801, 340), (799, 352), (832, 346), (893, 334), (862, 353), (836, 371), (790, 387), (745, 404), (700, 422), (674, 438),
            (656, 433), (636, 434), (618, 438), (606, 442), (598, 452), (590, 437), (575, 438), (556, 442), (536, 449), (524, 460), (518, 447), (504, 444), (488, 444), (480, 451), (476, 458), (470, 450), (455, 457), (440, 463), (434, 474), (430, 446),
            (418, 438), (404, 440), (392, 446), (381, 462), (374, 446), (358, 452), (346, 462), (339, 470), (337, 452), (330, 462), (326, 448), (314, 470), (310, 450), (302, 446), (295, 478), (294, 446), (284, 470), (286, 440), (262, 462), (262, 420), (330, 370)]
# the half light under that edge, before the skirts fall into shade
HALF = [(300, 440), (420, 430), (520, 438), (672, 430), (668, 452), (640, 454), (612, 458), (590, 466), (574, 457), (536, 462), (521, 474), (508, 461), (470, 461), (446, 466), (433, 486), (424, 470), (400, 466), (378, 478), (360, 470), (338, 484), (326, 470), (306, 492), (296, 470)]
# The ridges of the skirts as the painter saw them, from the bench round to the shutter: each from its top to the floor,
# its width there and there, its colour there and there, and how deep the hollow behind it is (0..1)
RIDGES = [([(262, 505), (250, 545), (236, 590)], 1, 1, (60, 55, 55), (50, 46, 48), .3),
          ([(292, 436), (284, 455), (279, 475), (276, 505), (276, 540), (279, 566), (281, 600)], 3.5, 2, (172, 146, 132), (44, 41, 44), .5),
          ([(330, 425), (318, 450), (307, 475), (300, 500), (293, 535), (287, 565), (281, 600), (275, 617)], 4.5, 6, (156, 133, 121), (78, 71, 70), .9),
          ([(346, 430), (341, 455), (331, 478), (328, 505), (322, 540), (320, 600)], 6, 3, (100, 86, 80), (36, 35, 39), .6),
          ([(388, 442), (378, 460), (370, 482), (363, 510), (357, 545), (350, 580), (343, 606), (337, 624)], 5, 13, (92, 81, 77), (45, 43, 47), .8),
          ([(434, 436), (433, 480), (431, 530), (429.5, 590), (426, 641)], 4.5, 5, (112, 97, 91), (58, 54, 57), 1),
          ([(478, 446), (475, 480), (474, 530), (468, 580), (455, 630)], 3, 5, (60, 56, 57), (36, 34, 39), .4),
          ([(526, 452), (515, 480), (509, 520), (503, 550), (495, 580), (484, 608), (468, 640)], 6, 13, (66, 61, 61), (47, 45, 49), .9),
          ([(598, 446), (591, 470), (587, 500), (579, 540), (570, 570), (560, 600), (546, 625), (528, 654)], 6, 12, (62, 58, 60), (49, 47, 51), 1),
          ([(660, 452), (640, 478), (622, 505), (606, 540), (596, 580), (590, 640)], 5, 3, (52, 49, 52), (30, 29, 34), .5),
          ([(672, 442), (667.5, 470), (661, 510), (655, 545), (648, 580), (641, 610), (636, 635), (629, 662)], 3.5, 13, (66, 62, 64), (55, 52, 56), 1),
          ([(676, 446), (681, 500), (687, 550), (692, 590), (697, 632), (712, 656)], 2.5, 4, (54, 51, 55), (47, 45, 49), .9),
          ([(712, 424), (722, 465), (722.5, 550), (723, 640)], 4, 3, (58, 55, 58), (44, 42, 47), .7),
          ([(732, 424), (744, 462), (749, 505), (757, 550), (766, 588), (776, 614), (790, 632)], 6, 8, (58, 55, 58), (62, 59, 65), 1),
          ([(757, 420), (765, 465), (770, 510), (775, 555), (781, 592), (793, 618)], 4.5, 3.5, (64, 60, 63), (50, 48, 53), .8),
          ([(790, 416), (803, 460), (812, 495), (824, 530), (838, 565), (850, 590), (864, 600)], 5, 6.5, (58, 55, 58), (66, 63, 69), .8),
          ([(897, 352), (893, 400), (882, 450), (872, 520), (868, 570), (872, 600)], 2, 3, (34, 33, 38), (32, 31, 36), .6),
          ([(905, 352), (906.5, 385), (905.5, 440), (906, 500), (909, 535), (917, 556), (929, 563)], 3, 4, (120, 116, 128), (70, 68, 78), 1),
          ([(907, 380), (916, 430), (924, 478), (934, 510), (945, 531), (956, 539), (969, 540)], 3.2, 4.5, (84, 82, 95), (84, 80, 90), .8),
          ([(916, 300), (930, 345), (935, 400), (942, 450), (952, 500), (970, 534)], 4, 3, (100, 97, 114), (38, 37, 44), .4),
          ([(930, 290), (956, 335), (966, 370), (963, 420), (952, 470), (944, 500)], 3, 3, (110, 107, 125), (38, 37, 45), .4),
          ([(966, 330), (990, 362), (996, 400), (995, 440), (986, 482), (972, 512), (958, 528)], 3, 5, (92, 90, 107), (50, 49, 57), .9),
          ([(944, 296), (978, 332), (998, 358), (1010, 395), (1019, 440), (1029, 480), (1037, 508)], 2.4, 2.6, (150, 147, 168), (120, 118, 138), .9)]
# cloth drawn tight from the mirror's corner: broad shapes first (their corners and colour), then the lit rolls between them
SWAGS = [([(890, 336), (838, 372), (782, 399), (806, 410), (840, 408), (866, 390)], (23, 22, 27)), ([(892, 344), (872, 392), (850, 412), (812, 414), (846, 436), (872, 424), (888, 384)], (27, 26, 31)), ([(893, 352), (880, 420), (858, 480), (832, 540), (842, 556), (868, 500), (890, 420)], (20, 19, 24)),
         ([(806, 428), (836, 438), (850, 452), (846, 476), (826, 456)], (27, 26, 31)), ([(888, 338), (820, 354), (735, 373.5), (800, 368), (852, 354)], (37, 34, 37)),
         ([(893, 348), (898, 360), (897, 430), (888, 500), (884, 440), (890, 390)], (23, 22, 27)),
         ([(833, 286), (850, 300), (872, 324), (834, 316)], (33, 31, 37)), ([(828, 286), (814, 304), (803, 338), (806, 344), (822, 337), (831, 320)], (39, 36, 39)), ([(818, 344), (826, 340), (822, 349), (806, 350)], (28, 26, 30))]
ROLLS = [([(893, 338), (862, 362), (838, 388), (806, 404), (770, 402)], 4, (58, 54, 56), (56, 52, 54)), ([(892, 345), (872, 396), (846, 413), (816, 412), (786, 400)], 5, (46, 44, 49), (48, 46, 50)), ([(893, 350), (878, 420), (860, 470), (842, 520), (836, 548)], 4.5, (50, 48, 53), (38, 37, 42)),
         ([(896, 348), (886, 425), (868, 500), (852, 560), (850, 585)], 3, (44, 42, 47), (36, 35, 40)), ([(800, 424), (828, 446), (852, 470), (866, 464)], 4, (46, 44, 48), (38, 37, 42)),
         ([(893, 334), (850, 345), (800, 354), (740, 367.5), (690, 382), (640, 396), (590, 412), (528, 428)], 2.6, (150, 138, 132), (90, 80, 78)), ([(836, 371), (790, 387), (745, 404), (702, 420), (674, 437), (661, 452)], 1.8, (108, 97, 93), (78, 70, 69)),
         ([(812, 341), (838, 334), (872, 328)], 2.2, (92, 84, 84), (110, 100, 98)), ([(827, 268), (812, 295), (804, 328), (799, 352)], 4.5, (102, 90, 87), (88, 77, 75)), ([(830, 292), (828, 311), (832, 325), (824, 338)], 2, (90, 81, 80), (108, 96, 92)),
         ([(803, 308), (785, 336), (757, 353), (734, 361)], 3.5, (84, 75, 73), (90, 80, 78)), ([(797, 330), (782, 348), (770, 357)], 2.5, (86, 76, 74), (82, 73, 71)),
         ([(842, 264), (858, 290), (878, 326)], 2, (92, 87, 95), (56, 54, 62)), ([(862, 262), (886, 300), (906, 338), (926, 378)], 2.4, (100, 96, 108), (54, 53, 63)), ([(887, 268), (916, 310), (936, 350), (950, 392)], 3, (118, 115, 133), (54, 53, 64))]
# soft folds over bonnet and glass
SOFT = [([(720, 306), (690, 336), (650, 350), (600, 362)], 8, (66, 61, 60), (74, 68, 67)), ([(690, 290), (630, 336), (585, 354)], 7, (60, 57, 57), (66, 61, 61)), ([(626, 272), (592, 318), (560, 344), (530, 354)], 7, (60, 57, 58), (62, 58, 58)), ([(590, 270), (550, 305), (505, 335), (470, 352)], 6, (56, 54, 57), (60, 56, 57)),
        ([(740, 300), (715, 330), (690, 345)], 6, (56, 52, 53), (56, 52, 53)), ([(700, 356), (640, 358), (560, 363), (480, 364), (430, 372)], 3, (92, 83, 81), (94, 84, 81)), ([(760, 361), (690, 371), (600, 380), (540, 388)], 3, (98, 88, 85), (92, 82, 80)),
        ([(470, 372), (420, 392), (380, 420), (356, 442)], 5, (98, 85, 80), (96, 82, 76)), ([(412, 380), (362, 398), (334, 420), (326, 438)], 5, (140, 119, 109), (156, 132, 120)), ([(520, 392), (470, 412), (430, 436)], 6, (92, 80, 78), (84, 73, 70)), ([(500, 315), (478, 331), (455, 346)], 3, (110, 103, 105), (78, 71, 71))]
# the thin light along the outline: from, to, width in pixels, colour from end to end
RIMS = [((448, 350), (500, 314), 1.6, (122, 112, 112), (120, 112, 116)), ((600, 262), (893, 266), 2.6, (170, 163, 174), (206, 200, 218)), ((855, 258), (1012, 356), 3, (200, 195, 215), (188, 185, 208)),
        ((1006, 340), (1050, 496), 2.8, (160, 158, 180), (128, 126, 144)), ((222, 603), (293, 430), 2.8, (150, 134, 126), (224, 200, 183)), ((283, 447), (440, 354), 3, (236, 212, 194), (190, 171, 162))]
# and the same along the mirror
MIRROR_RIM = ([(833, 318), (850, 321.5), (870, 326), (888, 329.5), (897, 333), (903, 341), (905.5, 354), (906, 372)], 2.2, (196, 188, 192), (128, 124, 136))
SCREEN_RIM = ([(400, 371), (440, 354), (460, 346), (500, 314), (540, 290), (575, 268), (600, 262)], 2.2, (150, 136, 130), (150, 143, 152))


def _smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


@tex.cached
def cloth_light(rect=(200, 235, 1075, 695), scale=2.4, seed=7):
    """The cover as the painter lit it: broad tones, then the skirts cut into flat facets between their RIDGES, the
    ridges themselves with an ink line in the hollow beside them, and creases that run with them. The light along the outline
    is not in it: that is a thread of its own (`rims`)."""
    s = Sheet(rect, scale)
    yy, xx = np.mgrid[rect[1]:rect[3]:s.h * 1j, rect[0]:rect[2]:s.w * 1j]
    rnd = np.random.default_rng(seed)

    def tones(marks):
        m = np.array(marks, float)
        gy, gx = np.mgrid[rect[1]:rect[3]:58j, rect[0]:rect[2]:110j]
        t = RBFInterpolator(m[:, :2], m[:, 2:] / 255, kernel="linear", smoothing=1)(np.stack([gx.ravel(), gy.ravel()], 1)).reshape(58, 110, 3)
        return np.clip(np.stack([map_coordinates(t[..., k], [(yy - rect[1]) / (rect[3] - rect[1]) * 57, (xx - rect[0]) / (rect[2] - rect[0]) * 109], order=3) for k in range(3)], -1), .06, 1)

    def inside(pts, blur):
        im = Image.new("L", (s.w, s.h)); ImageDraw.Draw(im).polygon([s.pt(*p) for p in pts], fill=255)
        return gaussian_filter(np.asarray(im, np.float32) / 255, blur * scale)[..., None]

    # the skirts: how far each point lies from the ridge on its left towards the one on its right
    lines = [np.interp(yy[:, 0], [p[1] for p in pts], [p[0] for p in pts]) for pts, *_ in RIDGES]
    lines = np.maximum.accumulate(np.array(lines), axis=0).T
    i = np.clip((xx[..., None] >= lines[:, None, :]).sum(-1) - 1, 0, len(RIDGES) - 1)
    row = np.arange(s.h)[:, None]
    left, right = lines[row, i], np.where(i + 1 < len(RIDGES), lines[row, np.minimum(i + 1, len(RIDGES) - 1)], 1060)
    t = np.clip((xx - left) / np.maximum(right - left, 3), 0, 1)
    deep = np.array([r[5] for r in RIDGES] + [.4])[np.minimum(i + 1, len(RIDGES))]
    n = 1024
    cloud = [tex.fbm(n, n, 7, 7, 3, seed + k) for k in (0, 1, 2)]
    look = lambda c, u, v: map_coordinates(c, [np.mod(v, 1) * n, np.mod(u, 1) * n], order=1, mode="wrap")
    fall = (yy - rect[1]) / 460
    stir = look(cloud[0], i * .37 + t * .22 + fall * .10, i * .23 + fall * .42) - .5
    fine = look(cloud[1], i * .53 + t * .55 - fall * .15, i * .31 + fall * .60) - .5
    kite = np.abs(np.mod(t * 1.3 + fall * (1.1 + .5 * (i % 3)) + i * .41, 1) - .5) - .25                     # flat pieces that cross from fold to fold
    shade = 1.0 - .80 * deep * _smooth(t + stir * 1.1, .15, .90) + .40 * deep * _smooth(t, .88, 1.0) + fine * 1.3 + kite * .9 * _smooth(t, .05, .3) * _smooth(t, 1, .8)
    steps = sum(_smooth(shade, at - .025, at + .025) for at in (.18, .42, .66, .92, 1.16)) / 5              # flat tones with an edge between, as ink and wash
    skirt = tones(SKIRT)
    s.a = skirt * (.66 + .62 * steps)[..., None]
    s.a *= 1 + .18 * inside(HALF, 2.2)
    soft = np.clip((yy - 415) / 25, 0, 1)[..., None] * np.clip((690 - xx) / 40, 0, 1)[..., None]
    top = inside(TOP_EDGE, .8) * (1 - soft) + inside(TOP_EDGE, 2.4) * soft
    roof = tones(TOP)
    bend = (xx - 330) * .30 + np.maximum(yy - 330, 0) * 1.0 + 40 * np.sin(xx / 210)                        # the long, slow facets of the taut cloth
    streak = (look(cloud[2], xx / 2600 + yy / 3000, (yy + bend) / 420) + look(cloud[1], xx / 3400, (yy * 1.2 + bend) / 260)) / 2 - .5
    s.a = s.a * (1 - top) + roof * (.90 + .05 * sum(_smooth(streak, a - .010, a + .010) for a in (-.08, -.03, .03, .08)))[..., None] * top

    def lay(draw, pts, margin, blur, power, colour):
        """Paint one shape into the part of the sheet it touches: draw(pen, to_pixels), softened by blur."""
        p = np.array([s.pt(*q) for q in pts])
        x0, y0 = np.maximum(np.floor(p.min(0) - margin * scale), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(p.max(0) + margin * scale), (s.w, s.h)).astype(int)
        if x1 <= x0 or y1 <= y0:
            return
        im = Image.new("L", (int(x1 - x0) * 2, int(y1 - y0) * 2))
        draw(ImageDraw.Draw(im), [((x - x0) * 2, (y - y0) * 2) for x, y in p])
        a = gaussian_filter(np.asarray(im.resize((int(x1 - x0), int(y1 - y0)), Image.BOX), np.float32) / 255, blur * scale)[..., None] * power
        s.a[y0:y1, x0:x1] = s.a[y0:y1, x0:x1] * (1 - a) + colour(xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]) / 255 * a

    def brush(pts, wide, c0, c1, power, blur, taper=True):
        """A stroke that runs from one width and colour to another, thin at its ends if it tapers."""
        w0, w1 = wide if isinstance(wide, tuple) else (wide, wide)
        q = _along(gaussian_filter1d(_along(pts, 120), 3, axis=0, mode="nearest"), 90)

        def draw(d, p):
            for k, (a, b) in enumerate(zip(p, p[1:])):
                u = k / (len(p) - 2)
                w, f = (min(1, .3 + 3 * u, .3 + 4 * (1 - u)), min(1, .2 + 5 * u, .15 + 4 * (1 - u))) if taper else (1, 1)
                d.line([a, b], fill=int(255 * f), width=max(1, round((w0 + (w1 - w0) * u) * scale * w * 2)))

        def colour(x, y):
            run = q[-1] - q[0]
            u = np.clip(((x - q[0][0]) * run[0] + (y - q[0][1]) * run[1]) / (run ** 2).sum(), 0, 1)[..., None]
            return np.array(c0) * (1 - u) + np.array(c1) * u
        lay(draw, q, max(w0, w1) + 4 * blur + 2, blur, power, colour)

    tone = lambda x, y: s.a[int(np.clip((y - rect[1]) * scale, 0, s.h - 1)), int(np.clip((x - rect[0]) * scale, 0, s.w - 1))] * 255
    for pts, wide, c0, c1 in SOFT:
        brush(pts, wide, c0, c1, .6, 2)
    for pts, w0, w1, c0, c1, hollow in RIDGES:                              # beside each ridge the hollow it stands out of, in ink, then the ridge
        p = np.array(pts, float)
        half = np.linspace(w0, w1, len(p))[:, None] * (.5, 0)
        dark = np.array((20, 19, 24.))
        brush(p - half - (2.6, 0), (2, 5), tone(*(p[1] - (4, 0))) * .8, dark, .75 * hollow, 1.6)
        brush(p, (w0, w1), c0, c1, .88, .45)
        brush(p - half - (.4, 0), .9, dark * 1.3, dark * .85, .85 * hollow, .25)
        brush(p + half + (.5, 0), .8, dark * 1.5, dark, .5 * hollow, .3)
        brush(p - half * .55, .8, np.array(c0) * 1.18, np.array(c1) * 1.14, .6, .25)
    for pts, colour in SWAGS:
        lay(lambda d, p: d.polygon(p, fill=255), pts, 4, .9, .85, lambda x, y: np.array(colour, float))
    for pts, wide, c0, c1 in ROLLS:
        brush(pts, wide, c0, c1, .88, .5)
        brush(np.array(pts, float) + (0, wide * .62 + .4), .9, tone(*pts[1]) * .5, tone(*pts[-2]) * .55, .6, .3)

    way = [_along(pts, 24) for pts, *_ in RIDGES + ROLLS + SOFT]            # cloth creases run with the folds beside them
    flow = cKDTree(np.concatenate([w[:-1] for w in way])); dirs = np.concatenate([np.diff(w, axis=0) for w in way])
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)

    def crease(x, y, L, k, width, power, blur):
        p = [np.array((x, y), float)]
        for _ in range(8):
            far, near = flow.query(p[-1], k=5)
            d = dirs[near] * np.sign(dirs[near] @ dirs[near[0]])[:, None]
            d = (d / (far[:, None] + 3)).sum(0); p.append(p[-1] + d / np.linalg.norm(d) * L / 8)
        brush(p, width, tone(x, y) * k, tone(*p[-1]) * k, power, blur)
    for _ in range(300):                                                    # fine creases down the skirts, a pen's width
        x = rnd.uniform(262, 1025); y = rnd.uniform(462, 600) if x < 790 else rnd.uniform(275, 520)
        crease(x, y, rnd.uniform(25, 90), rnd.uniform(1.10, 1.28) if rnd.random() < .45 else rnd.uniform(.62, .82), rnd.uniform(.7, 1.6), .55, .3)
    for _ in range(170):                                                    # and drawn out across bonnet and glass
        x, y = rnd.uniform(330, 800), rnd.uniform(262, 440)
        if (y < 355 and x < 470 + (355 - y) * 1.6) or y > 455 - max(0, x - 640) * .45 or y < 400 - (x - 300) * .55:
            continue
        crease(x, y, rnd.uniform(30, 120), rnd.uniform(1.06, 1.16) if rnd.random() < .5 else rnd.uniform(.84, .94), rnd.uniform(.8, 2.4), .5, .45)

    # the hem lies on the floor in long loose loops: a lit edge, and the shade of its roll above it
    hem = OUTLINE[OUTLINE.index((1050, 496)):OUTLINE.index((222, 603)) + 1]
    along = _along(hem, 600)
    k = 4
    while k < 570:
        m = min(599, k + int(rnd.uniform(26, 74)))
        u = np.linspace(0, 1, 14)
        high = rnd.uniform(3, 9) * np.sin(np.pi * u ** rnd.uniform(.6, 1.5))
        loop = along[k] + (along[m] - along[k]) * u[:, None]
        loop = along[np.linspace(k, m, 14).astype(int)] - np.stack([0 * u, 1.6 + high], 1)
        body = np.concatenate([loop, along[np.linspace(m, k, 14).astype(int)]])
        lay(lambda d, p: d.polygon(p, fill=255), body, 3, .5, .55, lambda x, y: np.array((41, 39, 43.)))
        brush(loop - (0, 1.6), 2.6, (18, 17, 21), (18, 17, 21), .7, .7); brush(loop, 1, (66, 62, 67), (54, 52, 57), .75, .25)
        crease(*(along[k] - (0, 3)), -rnd.uniform(16, 46), .62, 1.6, .7, .3)
        k = m
    brush(np.array(hem) - (0, 1.2), 1.5, (104, 100, 112), (88, 81, 82), .8, .3, False)
    for pts in ([(233, 586), (240, 596), (258, 609)], [(229, 597), (238, 595), (230, 602)], [(224, 603), (250, 608), (276, 612)]):       # the corner that lies towards the lamp
        brush(pts, 1.6, (128, 112, 104), (74, 67, 66), .8, .4)
    grain = tex.strokes(1024, 1024, 5000, 60, 3, seed, 1.3, .5)
    grain = np.tile(grain, (2, 3))[:s.h, :s.w]
    return np.clip(s.a * (1 + (grain[..., None] - .5) * .06), 0, 1)


RECT, SCALE = (200, 235, 1075, 695), 2.34


def _painted(P, at, eye, seed=6):
    """The cloth's own picture, laid on the sheet: what the painter saw comes from `cloth_light`; the rest is shaded by its shape,
    in tones that run on from the drawn ones. Returns it with how plainly the painter sees each part (0..1): cloth he sees
    edge on counts as unseen, or his lines would be pulled out into bands there."""
    H, W = 1024, 4096
    big = zoom(np.pad(P, ((0, 0), (8, 8), (0, 0)), mode="wrap"), (H / P.shape[0], W / P.shape[1], 1), order=1, mode="nearest", grid_mode=True)
    big = big[:, (extra := (big.shape[1] - W) // 2):extra + W]
    n = np.cross(np.roll(big, -4, 1) - np.roll(big, 4, 1), np.gradient(gaussian_filter1d(big, 3, axis=0), axis=0))
    n /= np.linalg.norm(n, axis=2, keepdims=True) + 1e-9
    n *= np.sign((n * (big - [0, 0, .45])).sum())
    m = 256                                               # creases are drawn by where they are on the car, so they never run together at a seam
    cloud = tex.fbm(m, m, 5, 5, 4, seed)
    look = lambda u, v: map_coordinates(cloud, [np.mod(v, 1) * m, np.mod(u, 1) * m], order=1, mode="wrap") - .5
    level = np.clip(1.3 - 1.6 * np.abs(n[..., 2]), 0, 1)
    pleat = gaussian_filter(((big - gaussian_filter(big, (0, 34, 0), mode=("nearest", "wrap", "nearest"))) * n).sum(2), (2, 2), mode=("nearest", "wrap"))
    slack = (np.tanh(pleat / .012) * 2.6 * level + np.tanh(look(big[..., 0] / 1.7, big[..., 1] / 2.9) * 5) * .5 * (1 - level))
    lit = lambda way, k: np.clip((n * (np.array(way) / np.linalg.norm(way))).sum(2), 0, 1)[..., None] * np.array(k)
    rest = (np.array((.105, .102, .118)) + lit((-.3, -.3, 1), (.17, .150, .145)) + lit((.2, 1, .35), (.10, .10, .13))) * (1 + .16 * slack)[..., None]
    world = (big + np.array(at)).reshape(-1, 3)
    q = eye.see(world); z = (world - np.array(eye.at)) @ np.array(eye.f)
    ij = np.clip(q[:, ::-1] / 2, 0, [359, 639]).astype(int)
    near = np.full((360, 640), 1e3); np.minimum.at(near, (ij[:, 0], ij[:, 1]), z)
    near = minimum_filter(near, 3)
    seen = np.clip(1 - (z - near[ij[:, 0], ij[:, 1]] - .34) / .20, 0, 1).reshape(H, W)
    to = np.array(eye.at) - world
    facing = ((to / np.linalg.norm(to, axis=1, keepdims=True)).reshape(H, W, 3) * n).sum(2)
    seen *= _smooth(facing + .10 * _smooth(np.abs(n[..., 2]), .35, .7), .12, .32)
    seen = np.clip(gaussian_filter(seen, 3, mode=("nearest", "wrap")), 0, 1)[..., None]
    art = np.asarray(Image.open(cloth_light(RECT, SCALE)).convert("RGB"), np.float32) / 255
    where = [(q[:, 1] - RECT[1]) * SCALE, (q[:, 0] - RECT[0]) * SCALE]
    drawn = np.stack([map_coordinates(art[..., k], where, order=1, mode="nearest") for k in range(3)], -1).reshape(H, W, 3)
    wide = lambda a: gaussian_filter(a, (30, 60, 0), mode=("nearest", "wrap", "nearest"))
    on = wide(np.where(seen > .9, drawn / rest, 0)); share = wide((seen > .9).astype(float))
    rest = rest * (1 + (np.clip(on / (share + 1e-6), .4, 1.6) - 1) * np.clip(share * 2.5, 0, 1))
    return as_seen(drawn * seen + rest * (1 - seen)), seen[..., 0]


def rims(P, at, eye):
    """The thin light along the outline and the mirror, as ribbons lying on the cloth where the painter sees its edge, one-sided, turned to him.
    Drawn on the cloth itself they would be broad white bands from any other side."""
    world = (P + np.array(at)).reshape(-1, 3)
    q = eye.see(world); z = (world - np.array(eye.at)) @ np.array(eye.f)
    tree, ring = cKDTree(q), OUTLINE + OUTLINE
    runs = [(ring[(i := ring.index(a)):ring.index(b, i) + 1], *look) for a, b, *look in RIMS] + [MIRROR_RIM, SCREEN_RIM]
    strip = np.zeros((len(runs) * 4, 32, 3))
    verts, faces, uvs = [], [], []
    for r, (pts, width, c0, c1) in enumerate(runs):
        line = _along(gaussian_filter1d(_along(pts, 160), 2, axis=0, mode="nearest"), 90)
        far = np.array([z[near].min() if len(near := tree.query_ball_point(p, 3)) else np.nan for p in line])
        good = np.isfinite(far)
        far = gaussian_filter1d(np.interp(np.arange(90), np.flatnonzero(good), far[good]), 5, mode="nearest") - .012
        mid = np.array(eye.at) + eye.rays(line) * far[:, None]
        along = np.gradient(mid, axis=0); toward = np.array(eye.at) - mid
        side = np.cross(along, toward); side /= np.linalg.norm(side, axis=1, keepdims=True)
        thick = np.minimum(1, np.minimum(np.arange(90), np.arange(90)[::-1]) / 9) * width * .28 * far / (720 * eye.k)
        first = len(verts)
        for k in range(90):
            uvs += [(k / 89, 1 - (r + .5) / len(runs))] * 2
            verts += [mid[k] + side[k] * thick[k], mid[k] - side[k] * thick[k]]
        faces += [(a, a + 2, a + 3, a + 1) for a in range(first, first + 178, 2)]
        strip[r * 4:r * 4 + 4] = as_seen((np.array(c0) + np.linspace(0, 1, 32)[:, None] * (np.array(c1) - c0)) / 255)
    path = tex.CACHE / f"car-cover-rims-{hashlib.sha1(strip.tobytes()).hexdigest()[:12]}.png"
    Image.fromarray((strip * 255 + .5).astype(np.uint8)).save(path)
    material = mat("cover-rims", (1, 1, 1), 1.0, image=str(path))
    return tag(mesh_obj("cover-rims", verts, faces, material, uvs, smooth=True), light="vertex", given=LIT)


def _contact(eye):
    """The dark line where the hem rests on the floor, along the edge the painter sees."""
    hem = _along(OUTLINE[OUTLINE.index((1050, 496)):OUTLINE.index((222, 603)) + 1], 120)
    fade = np.zeros((32, 8, 4)); v = np.linspace(0, 1, 32)[:, None]
    fade[..., 3] = np.clip(1.15 * np.exp(-((v - .22) / .14) ** 2) + .55 * np.clip(1 - v, 0, 1) ** 2, 0, 1) * np.clip(v / .08, 0, 1) * .85
    path = tex.CACHE / f"car-cover-contact-{hashlib.sha1(fade.tobytes()).hexdigest()[:12]}.png"
    Image.fromarray((fade * 255 + .5).astype(np.uint8)).save(path)
    m = mat("cover-contact", (1, 1, 1), 1.0, image=str(path), alpha_image=True, double=True)
    pts = [tuple(eye.on(x, y + d, z=.0024)) for x, y in hem for d in (-3, 11)]
    o = mesh_obj("cover-contact", pts, [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(119)], m, [(i / 119, v) for i in range(120) for v in (1, 0)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


def car_cover(hero, at=(0, 0, 0), rings=120, around=768, top=46):
    """The sheet and its threads of light, for a painter at `hero`. Above ring `top` it is woven half as fine: there is nothing
    but slow curves there. Where the painter sees it, the drawing is laid on straight from his eye, so its lines stay crisp."""
    eye, at = Eye(hero), np.array(at, float)
    P = _ease(sheet(rings, around) + at, eye) - at
    key = repr((np.round(P[::7, ::13], 4).tolist(), hero, inspect.getsource(_painted), Path(cloth_light()).name))
    path, seen_path, art_path = (tex.CACHE / f"car-cover-{part}-{hashlib.sha1(key.encode()).hexdigest()[:12]}.png" for part in ("round_strokes", "seen", "fine"))
    if not seen_path.is_file():
        rgb, seen = _painted(P, at, eye)
        Image.fromarray((rgb * 255 + .5).astype(np.uint8)).save(path)
        art = np.asarray(Image.open(cloth_light(RECT, SCALE)).convert("RGB"), np.float32) / 255
        Image.fromarray((as_seen(art) * 255 + .5).astype(np.uint8)).save(art_path)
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
    return [tag(o, light="vertex", given=LIT), rims(P, at, eye), _contact(eye)]
