"""Fit a face to its portrait: find the head's turn, the camera, and the face sliders that put the
mesh's landmarks, lids, lips and outline on the marks in marks.py; then push the skin the last few
millimetres, the same on both sides.   kwpy -m people.fit shannon"""

from __future__ import annotations

import json
import os
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.optimize import lsq_linear
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from . import base
from .marks import MARKS
from .raster import picture, triangles

FACES = Path(__file__).parent / "faces"
REF = Path(os.environ.get("KW3D_REF", Path.home() / "w3d/ref"))

# Landmarks picked on the default head seen from the front: (across, up) in mm from its middle.
PICKS = {"eye-in": (15.6, 4.6), "eye-out": (41, 5.6), "lid-up": (29.8, 10.4), "lid-low": (28.8, 0.8),
         "nose-tip": (0, -20), "nose-base": (0, -37), "ala": (15, -28), "wing": (11.5, -35), "mouth": (22, -55.4), "lip-dip": (0, -49),
         "lip-peak": (7.7, -46.7), "slit": (0, -54.5), "lip-low": (0, -65.2), "lobe": (75, -40), "ear-top": (80, 12)}


@lru_cache(None)
def landmarks():
    """Landmark name -> base vertex number."""
    v = base.macro("female"); g = base.load()
    body = np.unique(g["f"][g["groups"]["body"]])
    out = {}
    for k, (x, y) in PICKS.items():
        for s, name in ((1, f"{k}.L"), (-1, f"{k}.R")) if x else ((0, k),):
            p = np.array([s * x, y + 675]) / 1000
            d = np.linalg.norm(v[body, :2] - p, axis=1) - (0.25 * v[body, 2] if k not in ("lobe", "ear-top") else 0)
            if not x:
                d = d + 10 * np.abs(v[body, 0])
            out[name] = int(body[d.argmin()])
    for s, name in ((1, "jaw.L"), (-1, "jaw.R")):    # the corner of the jaw
        out[name] = int(body[np.linalg.norm(v[body] - [s * 0.057, 0.612, 0.052], axis=1).argmin()])
    return out


PAIRS = """head/head-age decr incr|head/head-angle in out|head/head-fat decr incr|head-scale-depth decr incr|head-scale-horiz decr incr
head-scale-vert decr incr|head-oval|head-round|head-square|head-diamond|head-triangular|head-invertedtriangular|head-rectangular
l-eye-corner1 up down|l-eye-corner2 up down|l-eye-height1 incr decr|l-eye-height2 incr decr|l-eye-height3 incr decr
l-eye-push1 in out|l-eye-push2 in out|l-eye-scale incr decr|l-eye-trans up down|l-eye-trans in out|l-eye-eyefold up down
nose-base up down|nose-curve concave convex|nose-flaring incr decr|nose-hump incr decr|nose-nostrils-width incr decr|nose-point up down
nose-point-width incr decr|nose-scale-depth incr decr|nose-scale-horiz incr decr|nose-scale-vert incr decr|nose-trans up down|nose-volume incr decr
nose-width1 incr decr|nose-width2 incr decr|nose-width3 incr decr|mouth-angles up down|mouth-cupidsbow incr decr|mouth-cupidsbow-width incr decr
mouth-lowerlip-height incr decr|mouth-lowerlip-volume incr decr|mouth-lowerlip-width incr decr|mouth-scale-horiz incr decr|mouth-scale-vert incr decr
mouth-trans up down|mouth-trans forward backward|mouth-upperlip-height incr decr|mouth-upperlip-volume incr decr|mouth-upperlip-width incr decr|mouth-upperlip-middle up down
chin-bones incr decr|chin-height incr decr|chin-jaw-drop incr decr|chin-prominent incr decr|chin-width incr decr|chin-triangle|chin-prognathism incr decr
l-cheek-bones incr decr|l-cheek-inner incr decr|l-cheek-volume incr decr|l-cheek-trans up down|forehead-scale-vert incr decr|forehead-temple incr decr
l-ear-scale incr decr|l-ear-trans up down|l-ear-trans forward backward|l-ear-wing incr decr|l-ear-lobe incr decr
*mouthSmile|*cheekSquint|*eyeSquint|*eyeBlink|*mouthPress|*mouthDimple"""


@lru_cache(None)
def sliders():
    """Slider name -> (n,3) offsets. 'l-' and '*' sliders move both sides at once."""
    n = len(base.load()["v"]); out = {}
    for item in PAIRS.replace("\n", "|").split("|"):
        stem, *ends = item.split("/")[-1].split()
        for e in ends or [""]:
            name = f"{stem}-{e}" if e else stem
            parts = [name[1:] + s for s in ("Left", "Right")] if name[0] == "*" else [name, "r" + name[1:]] if name[:2] == "l-" else [name]
            d = np.zeros((n, 3))
            for p in parts:
                i, x = base.target(p); d[i] += x
            out[name] = d
    return out


def apply(v, face):
    s = sliders()
    for k, x in face.items():
        if k in s:
            v = v + s[k] * x
    return v


def warp(v, w, only=slice(None)):
    """Soft pushes that finish the likeness: rounds of gaussian bumps, already mirrored."""
    rounds = [w[k] if isinstance(w[k], list) else [w[k]] for k in ("at", "wide", "push")]
    v = v.copy()
    for c, s, d in zip(*rounds):
        c, s, d = map(np.array, (c, s, d)); x = v[only]
        v[only] = x + np.exp(-((x[:, None] - c) ** 2).sum(2) / (2 * s ** 2)) @ d
    return v


def shoot(v, cam):
    """Project points: cam = rotation vector, middle of the head, picture centre, focal (px), distance (m)."""
    p = Rotation.from_rotvec(cam["turn"]).apply(v - cam["pivot"])
    z = cam["dist"] - p[:, 2]
    return np.stack([cam["cx"] + cam["f"] * p[:, 0] / z, cam["cy"] - cam["f"] * p[:, 1] / z, -z], 1)


def _pack(cam):
    return np.array([*cam["turn"], cam["cx"], cam["cy"], cam["f"]])


def _unpack(x, cam):
    return {**cam, "turn": x[:3], "cx": x[3], "cy": x[4], "f": x[5]}


def silhouette(v, tris, cam, keep):
    """Vertices on the outline as seen by the camera."""
    p = shoot(v, cam)
    a = (p[tris[:, 1], 0] - p[tris[:, 0], 0]) * (p[tris[:, 2], 1] - p[tris[:, 0], 1]) - (p[tris[:, 2], 0] - p[tris[:, 0], 0]) * (p[tris[:, 1], 1] - p[tris[:, 0], 1])
    f, b = np.zeros(len(v), bool), np.zeros(len(v), bool)
    f[tris[a < 0].ravel()] = True; b[tris[a >= 0].ravel()] = True
    return np.nonzero(f & b & keep)[0], p


# Lines on the mesh, the person's left side, from the nose or the middle outward.
RINGS = {"lid-up": [6850, 6847, 6886, 6844, 6841, 6838, 6785, 6784, 6790, 6793, 6796, 6799, 6802, 6805, 6808],
         "lid-low": [6850, 6853, 6856, 6837, 11695, 6834, 6831, 6828, 6825, 6820, 6817, 6814, 11693, 6811, 6808],
         "lip-up": [455, 7214, 7210, 7215, 7169, 11956, 7170, 7171, 7168, 7167, 10405],
         "lip-low": [492, 7241, 7235, 7166, 7165, 7164, 10370, 7163, 7162, 10405],
         "slit": [474, 7229, 7228, 7227, 7226, 11964, 7225, 7179, 7178, 7193, 10400, 7191, 7192],
         "jaw": [747, 7448, 7449, 7623, 7624, 7593, 10365, 7594, 7595, 7596, 7597, 7614],
         "slit-low": [493, 7242, 7236, 7230, 7197, 7204, 10375, 7192]}


@lru_cache(None)
def mirror():
    """The vertex across from each vertex."""
    v = base.load()["v"]
    return cKDTree(v).query(v * [-1, 1, 1])[1]


@lru_cache(None)
def rings():
    """RINGS on both sides."""
    m = mirror()
    return {f"{k}.{s}": np.array(o) if s == "L" else m[o] for k, o in RINGS.items() for s in "LR"}


def _along(pts, n):
    """n even steps along a drawn line, and the direction across it."""
    pts = np.array(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    q = np.stack([np.interp(np.linspace(0, s[-1], n), s, pts[:, i]) for i in (0, 1)], 1)
    t = np.gradient(q, axis=0); across = np.stack([-t[:, 1], t[:, 0]], 1)
    return q, across / np.linalg.norm(across, axis=1, keepdims=True)


def _nearest(p, ring, q):
    """For drawn points q, the closest place on a projected ring: its two vertices and the share between."""
    a, b = p[ring[:-1]], p[ring[1:]]; ab = b - a
    t = (((q[:, None] - a) * ab).sum(2) / ((ab ** 2).sum(1) + 1e-9)).clip(0, 1)
    d = np.linalg.norm(a + t[..., None] * ab - q[:, None], axis=2); k = d.argmin(1); r = np.arange(len(q))
    return ring[k], ring[k + 1], t[r, k], d[r, k]


class Goal:
    """All a portrait says about a face, as rows (vertex a, vertex b, share, where, direction, weight)."""

    def __init__(self, who):
        m = MARKS[who]; L = landmarks()
        self.points = [(L[k], np.array(q, float), 0.25 if k.startswith(("lobe", "ear", "jaw")) else 1.0) for k, q in m["points"].items() if not k.startswith("iris")]
        self.iris = {k[-1]: np.array(q, float) for k, q in m["points"].items() if k.startswith("iris")}
        lines = {**m["curves"], **{k.replace("slit", "slit-low"): q for k, q in m["curves"].items() if k.startswith("slit")}}      # lips closed
        self.curves = [(rings()[k], *_along(q, 9), 0.4 if k == "jaw.L" else 0.7) for k, q in lines.items()]
        self.edge = _along(m["edge"], 18)

    def rows(self, v, cam, tris, head, px, outline=True):
        p = shoot(v, cam)[:, :2]; out = []
        for i, q, w in self.points:
            out += [(i, i, 0.0, q, (1.0, 0.0), w), (i, i, 0.0, q, (0.0, 1.0), w)]
        for ring, q, n, w in self.curves:
            out += [(*r, qq, nn, w) for *r, qq, nn in zip(*_nearest(p, ring, q)[:3], q, n)]
        if outline:
            si, _ = silhouette(v, tris, cam, head); q, n = self.edge
            d = np.linalg.norm(p[si, None] - q[None], axis=2); near = si[d.argmin(0)]
            out += [(i, i, 0.0, qq, nn, 0.7 * min(1, 6 * px / max(e, 1e-6))) for i, qq, nn, e in zip(near, q, n, d.min(0))]
        a, b, t, q, n, w = (np.array(x) for x in zip(*out))
        return a, b, t[:, None], q, n, w


def _off(v, cam, rows):
    a, b, t, q, n, w = rows
    p = shoot(np.concatenate([v[a], v[b]]), cam)[:, :2]; p = p[:len(a)] * (1 - t) + p[len(a):] * t
    return ((p - q) * n).sum(1) * w


PROFILE = [5054, 466, 496, 733, 474, 493]       # nose tip, upper lip, lower lip, chin, and where the lips meet


def _profile(v):
    """What one three-quarter view cannot tell: how far lips and chin come forward (mm off a pleasing profile)."""
    nose, up, low, chin = v[PROFILE[:4]]
    line = lambda p: chin[2] + (nose[2] - chin[2]) * (p[1] - chin[1]) / (nose[1] - chin[1]) - p[2]
    return 1000 * np.array([line(up) - 0.0050, line(low) - 0.0025, (v[474, 2] - v[493, 2]) - 0.0005])


def _canon(start, want):
    """What the portrait's camera hides: the face's proportions seen straight from the front. want: heights below the
    eyes as shares of eye to chin (nose, dip, slit, low, tip), widths (mouth, ala; shares of the cheeks' width) and biz, the
    cheeks' width as a share of eye to chin. Returns a function of v (mm off) and the vertices it reads. Without it a face
    painted from below comes out with a short nose, a long jaw and a wide mouth when met at eye level."""
    L = landmarks(); body = np.unique(base.load()["f"][base.load()["groups"]["body"]]); v0 = base.macro("female"); low = start[L["lip-low"]]
    cheek = int(body[np.linalg.norm(v0[body] - [0.0655, 0.655, 0.045], axis=1).argmin()]); q = start[body]
    chin = body[(np.abs(q[:, 0]) < 0.0015) & (q[:, 1] < low[1] - 0.008) & (q[:, 1] > low[1] - 0.05) & (q[:, 2] > low[2] - 0.04)]
    P = lambda v, k: v[L[k]]

    def off(v):
        eye = (P(v, "eye-in.L")[1] + P(v, "eye-out.L")[1]) / 2; m = v[chin]; down = eye - m[m[:, 2] > P(v, "lip-low")[2] - 0.025, 1].min()
        wide = v[cheek, 0] - v[mirror()[cheek], 0]; across = lambda k: P(v, k + ".L")[0] - P(v, k + ".R")[0]
        tall = [eye - P(v, i)[1] - want[k] * down for k, i in (("nose", "nose-base"), ("slit", "slit"), ("low", "lip-low"), ("dip", "lip-dip"), ("tip", "nose-tip"))]
        return 1000 * want.get("weight", 1.5) * np.array([*tall, across("mouth") - want["mouth"] * wide, wide - want["biz"] * down, across("ala") - want["ala"] * wide])
    return off, [*(L[k] for k in ("eye-in.L", "eye-out.L", "nose-base", "lip-dip", "slit", "lip-low", "mouth.L", "mouth.R", "ala.L", "ala.R", "nose-tip")), cheek, mirror()[cheek], *chin]


def fit(who, start, rounds=28, reg=2.2, dist=1.6):
    want = MARKS[who].get("canon"); profile, seen = _profile, PROFILE; tilt = None
    if want:                                                        # (john's and any other face without "canon" fits as before)
        canon, more = _canon(start, want); profile, seen, reg, tilt = (lambda v: np.concatenate([_profile(v), canon(v)])), PROFILE + more, want.get("reg", 7.0), want["tilt"]
    g = base.load(); tris = triangles(g["f"][g["groups"]["body"]]); L = landmarks(); G = Goal(who)
    names = list(sliders()); D = np.stack([sliders()[k] for k in names]); x = np.zeros(len(names)); v0 = start.copy()
    eyes = {s: np.unique(g["f"][g["groups"][f"helper-{s.lower()}-eye"]]) for s in "LR"}
    pivot = v0[L["nose-base"]] * [0, 1, 0] + [0, 0.02, 0.02]
    ears = np.zeros(len(v0), bool)      # cheeks, jaw and chin may lie on the painted outline; ears may not
    for s in "lr":
        for q in ("scale-incr", "wing-incr"):
            ears[base.target(f"{s}-ear-{q}")[0]] = True
    head = np.zeros(len(v0), bool); head[np.unique(tris)] = True
    head &= ~ears & (v0[:, 1] > v0[L["lip-low"], 1] - 0.045) & (v0[:, 1] < v0[L["eye-in.L"], 1] + 0.01) & (v0[:, 2] > 0.0)
    pts = np.array([q for _, q, _ in G.points]); ids = [i for i, *_ in G.points]
    cam = {"turn": np.array([0.0 if tilt is None else np.radians(tilt), -0.25 if who != "john" else 0.0, 0.0]), "pivot": pivot, "dist": dist, "f": 1000.0, "cx": pts[:, 0].mean(), "cy": pts[:, 1].mean()}
    cam["f"] = 1000 * np.ptp(pts[:, 1]) / np.ptp(shoot(v0[ids], cam)[:, 1])
    # shape sliders cost what they change; the size of the skull is not the portrait's to say
    keep = np.array([reg * (1.7 if k[0] == "*" else 6.0 if k.startswith("head-scale") else 2.0 if k.startswith(("head", "mouth-trans-f", "mouth-trans-b", "chin-prog")) else 1.0) for k in names])

    def residual(v, c, rows, px):
        eye = [(shoot(v[eyes[s]].mean(0)[None], c)[0, :2] - q) * 0.5 / px for s, q in G.iris.items()]
        return np.concatenate([_off(v, c, rows) / px, np.ravel(eye), 0.35 * profile(v), [] if tilt is None else [3 * (np.degrees(c["turn"][0]) - tilt)]])
    for r in range(rounds):
        px = cam["f"] / dist / 1000                                    # pixels per millimetre
        v = v0 + np.tensordot(x, D, 1); rows = G.rows(v, cam, tris, head, px, r > 6)
        r0 = residual(v, cam, rows, px); c0 = _pack(cam)
        Jc = np.stack([(residual(v, _unpack(c0 + h * np.eye(6)[k], cam), rows, px) - r0) / h for k, h in enumerate((1e-4, 1e-4, 1e-4, 0.1, 0.1, 1.0))], 1)
        if r < 6:
            step = np.linalg.lstsq(Jc, -r0, rcond=None)[0]; cam = _unpack(c0 + step.clip([-.2] * 3 + [-60] * 3, [.2] * 3 + [60] * 3), cam); continue
        Js = np.stack([(residual(v + d * 0.02, cam, rows, px) - r0) / 0.02 for d in D], 1)
        A = np.concatenate([np.hstack([Js, Jc]), np.hstack([np.diag(keep), np.zeros((len(names), 6))])]); b = np.concatenate([-r0, -x * keep])
        lo = np.concatenate([-x, [-.05] * 3 + [-20] * 3]); hi = np.concatenate([1.0 - x + 1e-9, [.05] * 3 + [20] * 3])
        s = lsq_linear(A, b, (lo - 1e-9, hi), max_iter=60).x
        x = (x + 0.75 * s[:len(names)]).clip(0, 1); cam = _unpack(c0 + 0.75 * s[len(names):], cam)
    v = v0 + np.tensordot(x, D, 1)
    report = lambda v: np.abs(_off(v, cam, G.rows(v, cam, tris, head, px)) / px)
    print(who, f"sliders: mean {report(v).mean():.2f} mm, worst {report(v).max():.1f};", "turn", np.degrees(cam["turn"]).round(1), "profile", profile(v).round(1))
    face = {k: round(float(a), 3) for k, a in zip(names, x) if a > 0.01}
    bumps = push(v, cam, lambda v: G.rows(v, cam, tris, head, px), px, profile, seen); v = warp(v, bumps)
    print(who, f"pushed: mean {report(v).mean():.2f} mm, worst {report(v).max():.1f};", "profile", profile(v).round(1))
    return face, cam, v, bumps


def push(v, cam, rows, px, profile=_profile, seen=PROFILE):
    """Soft pushes that take the skin the rest of the way, mostly within the picture plane: three rounds
    mirrored, then a little for each side alone (nobody smiles evenly)."""
    away = Rotation.from_rotvec(cam["turn"]).inv().apply([0, 0, 1.0]); out = {"at": [], "wide": [], "push": []}
    for wide, cell, soft, even in ((0.020, 0.008, 0.35, True), (0.012, 0.005, 0.45, True), (0.008, 0.004, 0.7, True), (0.012, 0.007, 0.9, False)):
        a, b, t, q, n, w = rows(v); here = v[a] * (1 - t) + v[b] * t; flip = np.array([-1, 1, 1.0])
        spot = here * np.where(here[:, :1] < 0, flip, 1) if even else here
        _, k = np.unique(np.round(spot / cell).astype(int), axis=0, return_inverse=True); k = k.ravel()
        c = np.stack([np.bincount(k, spot[:, i]) / np.bincount(k) for i in range(3)], 1); m = len(c); s = np.full(m, wide)
        def pushes(d):
            return {"at": np.concatenate([c, c * flip]), "wide": np.tile(s, 2), "push": np.concatenate([d, d * flip])} if even else {"at": c, "wide": s, "push": d}
        K = np.exp(-((here[:, None] - c) ** 2).sum(2) / (2 * wide ** 2)); M = np.exp(-((here[:, None] - c * flip) ** 2).sum(2) / (2 * wide ** 2)) * even
        h = 1e-5; p0 = shoot(here, cam)[:, :2]                          # how each row moves with its point, mm for mm
        J = np.stack([((shoot(here + h * e, cam)[:, :2] - p0) / h * n).sum(1) * w / px / 1000 for e in np.eye(3)], 1)
        A = np.concatenate([(K + M * flip[i]) * J[:, i:i + 1] for i in range(3)], 1)
        Z = np.concatenate([np.eye(m) * away[i] for i in range(3)], 1) * 1.5           # depth is a guess: leave it
        P0 = profile(v); F = np.zeros((len(P0), 3 * m))                # and keep a pleasing profile
        for i in range(3):
            for j in range(m):
                d = np.zeros((m, 3)); d[j, i] = 1e-3; F[:, i * m + j] = profile(warp(v, pushes(d), seen)) - P0
        rhs = np.concatenate([-_off(v, cam, (a, b, t, q, n, w)) / px, np.zeros(4 * m), -P0 * 0.7])
        d = np.linalg.lstsq(np.concatenate([A, np.eye(3 * m) * soft, Z, F * 0.7]), rhs, rcond=None)[0].reshape(3, -1).T / 1000
        d *= np.minimum(1, 0.006 / np.maximum(np.linalg.norm(d, axis=1), 1e-9))[:, None]
        one = pushes(d); v = warp(v, one)
        for x in out:
            out[x].append(one[x].round(6).tolist())
    return out


def sheet(who, v, cam, path, k=2):
    """The portrait, the grey head from the same spot, and the marks on both."""
    m = MARKS[who]; x0, y0, x1, y1 = m["crop"]
    im = Image.open(REF / m["picture"]).convert("RGB").crop(m["crop"]).resize(((x1 - x0) * k, (y1 - y0) * k), Image.LANCZOS)
    g = base.load()
    t = triangles(np.concatenate([g["f"][g["groups"][q]] for q in ("body", "helper-l-eye", "helper-r-eye")]))
    t = t[v[t].mean(1)[:, 1] > v[:, 1].max() - 0.42]
    def pr(v):
        p = shoot(v, cam); p[:, 0] = (p[:, 0] - x0) * k; p[:, 1] = (p[:, 1] - y0) * k; return p
    q = picture(Rotation.from_rotvec(cam["turn"]).apply(v - cam["pivot"]), t, lambda _: pr(v), im.size)
    out = Image.new("RGB", (im.width * 2, im.height)); out.paste(im, (0, 0)); out.paste(Image.fromarray(q), (im.width, 0))
    d = ImageDraw.Draw(out)
    for ox in (0, im.width):
        at = lambda q: [((a - x0) * k + ox, (b - y0) * k) for a, b in q]
        for a, b in at(m["points"].values()):
            d.ellipse([a - 3, b - 3, a + 3, b + 3], outline=(255, 60, 200))
        for q in [*m["curves"].values(), m["edge"]]:
            d.line(at(q), fill=(60, 255, 90))
    out.save(path)


def main():
    from .make import person
    for who in sys.argv[1:]:
        P = person(who)
        face, cam, v, bumps = fit(who, base.macro(**P.BODY))
        FACES.mkdir(exist_ok=True)
        cam = {k: np.round(c, 5).tolist() if not np.isscalar(c) else round(float(c), 4) for k, c in cam.items()}
        (FACES / f"{who}.json").write_text(json.dumps({"sliders": face, "camera": cam, "bumps": bumps}))
        sheet(who, v, {k: np.array(c) for k, c in cam.items()}, f"/tmp/people/fit-{who}.png")


if __name__ == "__main__":
    main()
