"""Faces, eyes, lashes and hands: layout, painting, and the blink and smile shapes."""

from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw
from scipy import sparse
from scipy.interpolate import PchipInterpolator
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from skimage.measure import points_in_poly

from . import base
from .body import cut
from .features import FEATURES, TONES
from .fit import landmarks, mirror, rings, shoot
from .paint import Canvas, bump, mix, noise, rgb, smooth
from .raster import normals, spread, triangles

# -- where things sit in the textures ----------------------------------------------------------------

FACE_SIZE = (2048, 1152)


def _swell(x, k, wide):
    """Stretch the middle of an axis (-1..1 kept) so eyes and mouth get more texels."""
    f = lambda t: t + k * wide * np.sqrt(np.pi) / 2 * _erf(t / wide)
    return f(x) / f(1.0)


def _erf(x):
    from scipy.special import erf
    return erf(x)


def face_uv(uv):
    """Base texture coordinates to the head's own texture: turned a quarter, features enlarged."""
    u, v = uv[:, 0], uv[:, 1]
    x = _swell((v - 0.4836) / 0.342, 1.5, 0.30) * 0.5 + 0.5
    y = (u - 0.640) / 0.360                                      # 0 the crown, 1 under the chin
    y = 0.11 + 0.89 * np.interp(y, [0, .28, .50, .80, 1], [0, .14, .33, .90, 1])      # the ears lie in the strip above
    out = np.stack([x, y], 1)
    ear = u < 0.16
    left = u < 0.077
    ex = np.where(left, (u - 0.010) / 0.068, (u - 0.085) / 0.068); ey = (0.636 - v) / 0.09
    out[ear] = np.stack([np.where(left, 0.004 + ex * 0.105, 0.891 + ex * 0.105), 0.004 + ey * 0.10], 1)[ear]
    return out


def skin_uv(uv):
    """Hands along the bottom, neckline and arms above."""
    u, v = uv[:, 0], uv[:, 1]
    hands = v < 0.2
    return np.where(hands[:, None], np.stack([(u - 0.36) / 0.41, 1 - v / 0.2 * 0.42], 1), np.stack([u / 0.78, (1 - v) / 0.8 * 0.57], 1))


# -- drawing on the face ------------------------------------------------------------------------------


def curve(pts, n=80):
    """A drawn line as n even steps of a smooth curve."""
    pts = np.array(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    return PchipInterpolator(t / t[-1], pts)(np.linspace(0, 1, n))


class Sheet:
    """The face's texture with what drawing on it needs: `p`, each texel's place on the fitted face (metres),
    folded so both halves read as the person's left; `q`, where the portrait shows that place (pixels)."""

    def __init__(self, body, like, uv, vert, tris):
        S, Q = (np.where(b.v0[:, :1] < -1e-5, b.v0[mirror()], b.v0) for b in (body, like))
        n = normals(body.v0, body.tris); n = np.where(body.v0[:, :1] < -1e-5, n[mirror()], n)
        q = shoot(Q, like.camera)
        self.c = c = Canvas(uv, tris, FACE_SIZE, p=S[vert], n=n[vert], q=q[vert][:, :2], side=np.sign(body.v0[vert, 0]), at=body.v0[vert])
        self.p, self.n, self.q, self.side = c.p, c.n, c.q, c.side
        self.vert = vert; self.nostril = body.v0[[7153, 7142, 7143, 7141, 7154]].mean(0)
        self.front = smooth(0.0, 0.25, self.n[..., 2]) * (self.p[..., 2] > 0.03) * c.on
        self.lines = {k: curve(S[rings()[k + ".L"]], 160) for k in ("lid-up", "lid-low", "lip-up", "lip-low", "slit")}
        self.trees = {}
        within = lambda seeds: np.isin(np.arange(len(S)), self.patch(seeds))[vert][tris].any(1)[np.maximum(c.tid, 0)] & c.on
        self.within_region = lambda name: np.isin(vert, np.unique(body.quads[body.region == name]))[tris].all(1)[np.maximum(c.tid, 0)] & c.on
        self.lip = within([467, 495, 7220, mirror()[7220], 7238, mirror()[7238]]); self.gap = within([537, 554])

    @staticmethod
    def patch(seeds):
        """Skin that hangs together with `seeds` without crossing the edges of the lips."""
        q = base.load()["f"][base.load()["groups"]["body"]]; R = rings()
        wall = np.concatenate([R[k + s] for k in ("lip-up", "lip-low", "slit", "slit-low") for s in (".L", ".R")] + [mirror()[[7163, 7162]], [7163, 7162]])
        e = np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]); e = e[~np.isin(e, wall).any(1)]; n = q.max() + 1
        lab = connected_components(sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)[1]
        return np.nonzero(np.isin(lab, lab[seeds]))[0]

    def near(self, line, reach=0.012):
        """Distance (m) to a line on the face, how far along it (0..1), and whether above it (+1) or below."""
        line = self.lines[line] if isinstance(line, str) else line
        lo, hi = line.min(0) - reach, line.max(0) + reach
        w = np.nonzero(((self.p > lo) & (self.p < hi)).all(-1) & self.c.on)
        d, t, up = np.full(self.c.on.shape, 1.0), np.zeros(self.c.on.shape), np.zeros(self.c.on.shape)
        x = self.p[w]; dd, k = cKDTree(line).query(x); d[w] = dd; t[w] = k / (len(line) - 1); up[w] = np.sign(x[:, 1] - line[k, 1])
        return d, t, up

    def beside(self, pts):
        """Distance (m) to a line on the front of the face as seen from the front, so depth need not be guessed."""
        line = curve(pts, 60)[:, :2]; w = np.nonzero((self.front > 0) & (self.p[..., :2] > line.min(0) - 0.008).all(-1) & (self.p[..., :2] < line.max(0) + 0.008).all(-1))
        d = np.full(self.c.on.shape, 1.0); t = np.zeros(self.c.on.shape); dd, k = cKDTree(line).query(self.p[w][:, :2]); d[w] = dd; t[w] = k / 59
        return d, t

    def strokes(self, a, b, width, tone=None, by="q", bend=0.0):
        """Fine hairs from a to b (portrait pixels, or places on the face with by='at'), drawn on both halves
        for 'q'. width in texels; bend: how far the middle bows out, as a share of the length. A soft mask."""
        k = 2; im = Image.new("L", (self.c.w * k, self.c.h * k)); d = ImageDraw.Draw(im); n = len(a)
        width = np.broadcast_to(width, n); tone = np.broadcast_to(1.0 if tone is None else tone, n)
        ab = b - a; off = np.stack([-ab[:, 1], ab[:, 0]] + ([0 * ab[:, 0]] if by == "at" else []), 1) * np.broadcast_to(bend, n)[:, None]
        ts = np.linspace(0, 1, 5); P = np.stack([a + ab * t + off * 4 * t * (1 - t) for t in ts], 1)
        for half in ((1, -1) if by == "q" else (0,)):
            key = (by, half)
            if key not in self.trees:
                on = self.c.on & (self.n[..., 2] > 0.0) if by == "q" else self.c.on
                w = np.nonzero(on & (self.p[..., 2] > 0.03) & ((self.side * half >= 0) if half else True))
                self.trees[key] = cKDTree((self.q if by == "q" else self.c.at)[w]), np.stack([w[1], w[0]], 1) + 0.5
            tree, uv = self.trees[key]; far, j = tree.query(P.reshape(-1, P.shape[2]), k=3)
            w = 1 / (far + 1e-6); xy = (uv[j] * (w / w.sum(1, keepdims=True))[..., None]).sum(1).reshape(n, 5, 2) * k
            whole = np.linalg.norm(np.diff(xy, axis=1), axis=2).max(1) < 60 * k          # never across a seam
            for i in np.nonzero(whole)[0]:
                for s in range(4):
                    d.line([tuple(xy[i, s]), tuple(xy[i, s + 1])], fill=int(255 * tone[i] * (1 - 0.16 * s)), width=max(1, int(round(width[i] * k * (1 - 0.2 * s)))))
        return np.asarray(im.resize((self.c.w, self.c.h), Image.BOX), np.float32) / 255

    def drawn(self, pts, width, blur, taper=True):
        """A line of the portrait (pixels) as a soft mask on the face; width and blur in portrait pixels."""
        line = curve(pts, 120); w = np.nonzero(self.front > 0); d, k = cKDTree(line).query(self.q[w]); t = k / 119
        r = width / 2 * (np.sin(np.pi * np.clip(0.08 + 0.86 * t, 0, 1)) ** 0.6 if taper else 1)
        out = np.zeros(self.c.on.shape); out[w] = smooth(r + blur, np.maximum(0, r - blur), d); return out


def tones(body, like, T):
    """How much lighter, darker, redder the painter's skin is than the plain forms, from a few dozen places on the
    portrait: a soft factor per texel. A side of the face that the portrait hides borrows the other side's."""
    who = like.P.__name__.split(".")[-1]; share = body.P.SKIN.get("tones", 1.0)
    if who not in TONES or not share:
        return 1.0
    xy = np.array([r[:2] for r in TONES[who]], float); gain = np.log(np.array([r[2:] for r in TONES[who]], float) / 100)
    at = like_points(like, xy); P = body.v0[at]; flip = np.array([-1, 1, 1.0]); far = cKDTree(P).query(P * flip)[0] > 0.011
    P = np.concatenate([P, (P * flip)[far]]); gain = np.concatenate([gain, gain[far]])
    def field(v):
        k = np.exp(-((v[:, None] - P) ** 2).sum(2) / (2 * 0.0120 ** 2)) * (v[:, 2:] > -0.03); return (k @ gain) / (k.sum(1, keepdims=True) + 0.12)
    v = body.v0[T.vert]; even = 0.55 * field(v) + 0.45 * field(v * flip)          # the painter's light comes from one side; seen from the other side that must not look like a stain
    return np.exp(spread(T.c.tid, T.c.bary, T.c.tris, even) * share).astype(np.float32)


def like_points(like, xy):
    """The base vertex that the portrait shows at each of the places xy (its pixels)."""
    i = np.unique(like.quads[np.isin(like.region, ["head", "ears"])]); q = shoot(like.v0, like.camera); n = normals(like.v0, like.tris)
    away = Rotation.from_rotvec(like.camera["turn"]).apply(n[i])[:, 2]; i = i[away > 0.05]; out = []
    for p in xy:
        d = np.linalg.norm(q[i, :2] - p, axis=1); near = d < d.min() + 4; out.append(i[near][q[i[near], 2].argmax()])
    return np.array(out)


def brows(sheet, top, low, look, seed=8):
    """An eyebrow: a soft body, and single hairs combed outward, upright at the start and lying down at the tail."""
    r = np.random.default_rng(seed); top, low = curve(top), curve(low); n = len(top)
    poly = np.concatenate([top, low[::-1]])
    w = np.nonzero((sheet.front > 0) & (np.abs(sheet.q - poly.mean(0)) < np.ptp(poly, axis=0) * 0.5 + 12).all(-1)); q = sheet.q[w]
    inside = points_in_poly(q, poly); d = cKDTree(poly).query(q)[0] * np.where(inside, 1, -1)
    mid = (top + low) / 2; t = cKDTree(mid).query(q)[1] / (n - 1)
    body = np.zeros(sheet.c.on.shape); soft = look.get("brow_edge", 1.6)
    body[w] = smooth(-soft * 0.5, soft * 1.3, d) * np.interp(t, [0, 0.10, 0.30, 0.85, 1], [0.0, 0.28, 0.88, 1, 0.70])
    m = look.get("brow_hairs", 600); t = r.uniform(0, 0.98, m) ** 0.92; s = r.uniform(*look.get("brow_reach", (0.03, 0.80)), m); i = np.minimum(n - 2, (t * (n - 1)).astype(int))
    a, b = top[i], low[i]; p = a + (b - a) * s[:, None]
    along = top[i + 1] + low[i + 1] - a - b; along /= np.linalg.norm(along, axis=1, keepdims=True)
    up = np.stack([along[:, 1], -along[:, 0]], 1)
    lean = np.interp(t, [0, 0.12, 0.4, 1], [1.5, 0.8, 0.35, 0.05]) + np.interp(s, [0, 0.45, 1], [0.45, 0.10, 0.10])
    go = along + up * lean[:, None]; go /= np.linalg.norm(go, axis=1, keepdims=True)
    long = np.linalg.norm(top[n // 2] - low[n // 2]) * r.uniform(0.55, 0.95, m) * np.interp(t, [0, 0.6, 1], [0.85, 1, 0.8])
    hairs = sheet.strokes(p - go * long[:, None] * 0.45, p + go * long[:, None] * 0.55, look.get("brow_width", 1.7) * r.uniform(0.7, 1.2, m), r.uniform(0.45, 1, m), bend=r.uniform(-0.05, 0.10, m))
    return body, hairs


# -- the face ----------------------------------------------------------------------------------------


def neck(body, p, look):
    """The neck's colour at points p, shared by head and body so no seam shows: in shade under the jaw, with
    the two cords that run from behind the ears to the notch between the collar bones."""
    lm = landmarks(); skin, warm, deep, light = (rgb(look[k]) for k in ("skin", "warm", "deep", "light"))
    chin = body.v[lm["lip-low"]][1] - 0.035; x, y, z = np.abs(p[..., 0]), p[..., 1], p[..., 2]; mid = x < 0.12
    im = np.broadcast_to(skin, p.shape).copy(); front = smooth(-0.02, 0.03, z)
    im = mix(im, deep, look.get("neck", 0.6) * smooth(chin - 0.085, chin - 0.015, y) * (0.45 + 0.55 * front) * mid)
    edge = chin + 0.006 - 0.046 * (1 - (x / 0.058).clip(0, 1) ** 1.4)                      # the shadow the jaw throws, with an edge as the painter gave it
    im = mix(im, deep * 0.72, look.get("jaw_shadow", 0.62) * smooth(edge - 0.004, edge + 0.006, y) * smooth(-0.005, 0.02, z) * smooth(0.075, 0.055, x))
    im = mix(im, warm, 0.10 * smooth(chin - 0.10, chin - 0.16, y) * (x < 0.15))
    ear, notch = body.v[lm["lobe.L"]] + [-0.012, -0.035, 0], np.array([0.010, body.at("clavicle.L")[1] + 0.004, 0.0])
    t = np.clip((ear[1] - y) / (ear[1] - notch[1]), 0, 1); off = x - (ear[0] + (notch[0] - ear[0]) * t ** 1.3)
    on = front * smooth(0.0, 0.25, t) * smooth(1.0, 0.85, t) * mid
    cord = look.get("cords", 0.5)
    im = mix(im, light, 0.22 * cord * on * np.exp(-((off - 0.003) / 0.008) ** 2)); im = mix(im, deep, 0.28 * cord * on * np.exp(-((off + 0.011) / 0.009) ** 2))
    return mix(im, deep, 0.35 * cord * np.exp(-((x / 0.012) ** 2 + ((y - notch[1]) / 0.009) ** 2)) * front)


def ear_shells(T):
    """Where the ears themselves are, 0..1 (the texture island called "ears" is the lining of the eye sockets)."""
    k = np.zeros(len(base.load()["v"]))
    for s in "lr":
        i, d = base.target(f"{s}-ear-wing-incr"); d = np.linalg.norm(d, axis=1); k[i] = np.maximum(k[i], smooth(0.10, 0.30, d / d.max()))
    return spread(T.c.tid, T.c.bary, T.c.tris, k[T.vert][:, None])[..., 0].astype(np.float32)


def paint_face(body, uv, vert, tris, like, look):
    """The head's colour. `look` holds the person's colours (see SKIN in each person's file)."""
    T = Sheet(body, like, uv, vert, tris); c, p, n, front = T.c, T.p, T.n, T.front; P0 = c.at
    L = {k: body.v0[i] for k, i in landmarks().items() if not k.endswith(".R")}
    F = FEATURES[getattr(body.P, "FEATURES", like.P.__name__.split(".")[-1])]
    skin, warm, deep, light = (rgb(look[k]) for k in ("skin", "warm", "deep", "light"))
    im = np.broadcast_to(skin, (*c.on.shape, 3)).copy()
    inn, out, nose, ala, mouth, lip_low = L["eye-in.L"], L["eye-out.L"], L["nose-tip"], L["ala.L"], L["mouth.L"], L["lip-low"]
    eye = (inn + out) / 2; slit = T.lines["slit"][0]; chin = lip_low - [0, 0.024, 0]; x, y, z = p[..., 0], p[..., 1], p[..., 2]
    spot = lambda at, wide, turn=0.0: _spot(p, at, wide, turn)

    ear = T.within_region("ears")
    # the big forms, as the painter lit them: pale in the middle of forehead, nose, cheek and chin, deep at the sides
    side = smooth(0.034, 0.068, x + 0.10 * (mouth[1] - y) * (y < mouth[1]))
    im = mix(im, deep, look.get("contour", 0.45) * side * smooth(0.12, 0.02, z) * (1 - 0.5 * smooth(eye[1], eye[1] + 0.05, y)))
    im = mix(im, deep, look.get("hollow", 0.35) * spot(mouth + [0.022, 0.012, 0], (0.020, 0.0085, 0.05), 0.75))       # under the cheekbone
    im = mix(im, light, 0.75 * spot([0.006, eye[1] + 0.050, nose[2]], (0.026, 0.018, 0.06)))
    im = mix(im, light, look.get("cheek_light", 0.55) * spot(eye + [0.004, -0.022, 0], (0.016, 0.010, 0.03), -0.35))
    im = mix(im, light, 0.75 * spot(chin, (0.013, 0.008, 0.03)))
    im = mix(im, np.minimum(1, light * 1.10), look.get("cheek_shine", 0.0) * spot([out[0] * 0.86, ala[1] + 0.0075, ala[2]], (0.0065, 0.0042, 0.05), 0.5))
    far = look.get("far", 0.0)                                                # the painter's light comes from one side
    if far:
        im = mix(im, deep, far * (0.45 * smooth(0.012, -0.045, P0[..., 0]) + 0.75 * spot((ala + inn) / 2 + [-0.0030, 0.004, 0], (0.0040, 0.017, 0.03), -0.12) * (T.side < 0)) * smooth(0.0, 0.05, z))
    big = look.get("blush_wide", 1.0); blush = ala * [0, 1, 0] + [out[0] * 0.90, 0.006 - look.get("blush_low", 0.0), 0.09]
    im = mix(im, warm, look.get("blush", 0.6) * np.maximum(spot(blush, (0.017 * big, 0.010 * big, 0.05), 0.5), 0.65 * spot(blush + [0.012, 0.007, 0], (0.014 * big, 0.010 * big, 0.05), 0.6)))
    im = mix(im, warm, 0.35 * spot(nose + [0, -0.001, 0], (0.011, 0.008, 0.02)))
    im = mix(im, warm, 0.15 * spot(chin, (0.022, 0.012, 0.03)) + 0.12 * spot([0, eye[1] + 0.030, 0.12], (0.03, 0.02, 0.05)))
    im = mix(im, warm, 0.22 * spot(L["lobe.L"] + [0, 0.018, 0], (0.02, 0.028, 0.03)))
    im = mix(im, deep, 0.75 * smooth(-0.10, -0.80, n[..., 1]) * smooth(0.0, 0.03, z) * smooth(lip_low[1] - 0.006, lip_low[1] - 0.022, y) + 0.35 * smooth(chin[1] - 0.012, chin[1] - 0.05, y) * smooth(0.12, 0.05, z))

    # round the eyes: shadow from the brow into the inner corner, a lid with a light middle, light under the brow
    lid, lid_deep = rgb(look["lid"]), mix(rgb(look["lid"]), deep, 0.5); shade = look.get("lid_amount", 0.7)
    hi, lo = T.lines["lid-up"], T.lines["lid-low"]; top = hi[len(hi) // 2]; low = lo[len(lo) // 2]
    im = mix(im, lid, shade * 0.85 * spot(top + [0.002, 0.0065, 0], (0.017, 0.0062, 0.03)) * front)
    im = mix(im, lid_deep, shade * 0.80 * spot(inn + [0.000, 0.0085, 0], (0.0055, 0.0065, 0.03)) * front)
    im = mix(im, lid_deep, shade * 0.20 * spot(out + [-0.002, 0.0060, 0], (0.0070, 0.0045, 0.03), -0.5) * front)
    im = mix(im, lid_deep, look.get("lid_edge", 0.5) * smooth(0.0052, 0.0008, T.near("lid-up", 0.008)[0]) * (y > np.interp(x, *hi[np.argsort(hi[:, 0])][:, :2].T) - 0.0004) * smooth(inn[0] - 0.002, inn[0] + 0.004, x) * front)
    im = mix(im, light, look.get("lid_light", 0.55) * spot(top + [0.000, 0.0032, 0], (0.0056, 0.0019, 0.03)) * front)
    im = mix(im, light, look.get("arch", 0.6) * spot(np.array([out[0] - 0.004, 0, 0]) + [0, top[1] + 0.0165, top[2]], (0.0085, 0.0030, 0.03), -0.30) * front)
    im = mix(im, light, look.get("inner_light", 0.75) * spot(inn + [-0.0036, 0.0002, 0], (0.0025, 0.0044, 0.03)) * front)
    im = mix(im, lid, look.get("under", 0.25) * spot(low + [0.002, -0.0058, 0], (0.0125, 0.0030, 0.03), -0.08) * front)
    im = mix(im, light, 0.40 * spot(low + [0.000, -0.0125, 0], (0.012, 0.0026, 0.03), -0.18) * front)

    # nose: a pale ridge between darker sides, a round tip set off by two dimples, wings by a fine crease, and
    # two dark openings: skin stays light round them, which is what keeps a nose narrow
    bridge = (inn * [0, 1, 1] + nose) / 2; holes = T.nostril; wide = look.get("ridge", 1.0)
    im = mix(im, deep, 0.5 * look.get("nose", 0.42) * spot((ala + inn) / 2 + [-0.0045 * wide, 0.004, 0], (0.0036, 0.015, 0.03), -0.12))
    im = mix(im, deep, 0.30 * look.get("nose", 0.42) * spot(bridge + [0.0062 * wide, 0.000, 0], (0.0017, 0.014, 0.03), -0.05))
    im = mix(im, light, look.get("ridge_light", 0.50) * spot(bridge + [0, 0.002, 0], (0.0026 * wide, 0.016, 0.03)))
    im = mix(im, light, 0.25 * spot(nose + [0, 0.001, 0], (0.0040, 0.0036, 0.02)))
    im = mix(im, deep, 0.32 * spot([(nose[0] + ala[0]) * 0.52, nose[1] - 0.0012, ala[2] + 0.008], (0.0021, 0.0042, 0.02), 0.10))
    im = mix(im, light, 0.40 * spot(ala + [-0.0034, 0.0012, 0.004], (0.0026, 0.0030, 0.02)))
    im = mix(im, warm, 0.25 * spot(nose + [0, -0.0062, -0.002], (0.0090, 0.0030, 0.02)))
    wing, t = T.beside([ala + [-0.0006, 0.0052, 0], ala + [0.0012, 0.0010, 0], ala + [0.0004, -0.0040, 0], L["wing.L"] + [0.0018, -0.0010, 0], L["wing.L"] + [-0.0030, -0.0006, 0]]); wing = wing + 0.0010 * np.abs(2 * t - 1) ** 3
    im = mix(im, deep, look.get("wing_line", 0.6) * smooth(0.0019, 0.0001, wing) * front)
    im = mix(im, deep, 0.26 * smooth(0.0050, 0.0006, wing) * front)
    im = mix(im, deep, 0.10 * spot(L["wing.L"] + [0.002, -0.0014, 0], (0.0050, 0.0013, 0.02)) + 0.16 * spot(L["nose-base"] + [0, -0.0010, 0], (0.0045, 0.0014, 0.02)))
    d = p - holes - [0.0006, look.get("nostril_y", -0.0016), 0]; k = look.get("nostril", 0.88); a, b = np.cos(0.40), -np.sin(0.40)
    d = np.sqrt(((d[..., 0] * a + d[..., 1] * b) / (0.0046 * k)) ** 2 + ((d[..., 1] * a - d[..., 0] * b) / (0.0020 * look.get("nostril_high", 0.75) * k * (1 - 25 * d[..., 0].clip(-0.006, 0.006)))) ** 2 + (d[..., 2] / 0.012) ** 2)
    im = mix(im, deep * 0.7, 0.55 * smooth(1.75, 0.9, d)); im = mix(im, rgb(look.get("nostril_tone", "230d0b")), look.get("nostril_dark", 0.94) * smooth(1.35, 0.60 - look.get("nostril_soft", 0.0), d))
    # the fold from nose to mouth and the tucked corners of a smile
    fold = curve([ala + [0.004, 0.000, 0], (ala + mouth) / 2 + [0.0055, 0.002, 0], mouth + [0.0068, 0.004, 0], mouth + [0.0072, -0.004, 0]], 60)
    d, t, _ = T.near(fold); even = np.where(T.side >= 0, 1.0, look.get("fold_far", 1.0))
    im = mix(im, deep, look.get("fold", 0.4) * 0.55 * even * smooth(0.0062, 0.0, d) * np.interp(t, [0, 0.15, 0.7, 1], [0.7, 0.6, 0.8, 0]))
    d, t = T.beside([mouth + [0.0030, 0.0070, 0], mouth + [0.0054, 0.0030, 0], mouth + [0.0056, -0.0016, 0], mouth + [0.0042, -0.0052, 0]])
    im = mix(im, deep * 0.75, look.get("tuck", 0.35) * even * smooth(0.0010, 0.0001, d) * np.sin(np.pi * t))
    im = mix(im, light, 0.5 * look.get("tuck", 0.35) * spot(mouth + [0.0112, 0.0030, 0], (0.0024, 0.0050, 0.02), 0.3))
    im = mix(im, deep, 0.55 * spot(mouth + [0.0020, 0.0003, 0], (0.0026, 0.0016, 0.02)))
    im = mix(im, light, 0.18 * spot(L["lip-peak.L"] * [0.75, 1, 1] + [0, 0.0055, 0], (0.0014, 0.0034, 0.02)))
    im = mix(im, deep, 0.22 * spot(L["lip-peak.L"] * [0, 1, 1] + [0, 0.0050, 0], (0.0016, 0.0034, 0.02)))
    im = mix(im, deep, 0.55 * spot(lip_low + [0, -0.0048, 0], (0.0120, 0.0026, 0.03)))

    # what the painter's own skin does beyond these forms: single tones compared by eye with the portrait (TONES)
    im = im * tones(body, like, T)
    im = mix(im, mix(skin, warm, 0.30), look.get("ear", 0.0) * ear)

    # brush strokes, pores and freckles
    v = noise(P0, 0.03, 3); im = im * (1 + 0.025 * v[..., None])
    im = im * (1 + 0.020 * noise(P0 * [1, 0.35, 1], 0.006, 8, 2) + 0.012 * noise(P0, 0.0014, 4, 1))[..., None]
    if look.get("freckles"):
        r = np.random.default_rng(12); m = look["freckles"]; spots = np.zeros(c.on.shape, np.float32)
        for a, b, s, k in zip(r.normal(0, 0.027, m), nose[1] + 0.014 + r.normal(0, 0.012, m), r.uniform(0.00018, 0.00046, m), r.uniform(0.25, 0.8, m)):
            w = np.nonzero((np.abs(P0[..., 0] - a) < 0.0015) & (np.abs(P0[..., 1] - b) < 0.0015) & (P0[..., 2] > 0.06))
            spots[w] = np.maximum(spots[w], k * np.exp(-((P0[w][:, 0] - a) ** 2 + (P0[w][:, 1] - b) ** 2) / (2 * s * s)))
        im = mix(im, rgb(look["freckle"]), spots * 0.75)
    if look.get("stubble"):
        im = stubble(T, im, look, slit, lip_low, mouth, L)

    # lips
    d_up, _, a_up = T.near("lip-up"); d_low, _, a_low = T.near("lip-low"); d_s, t_s, a_s = T.near("slit")
    edge = np.minimum(np.where(d_up < 1, d_up, 0.01), np.where(d_low < 1, d_low, 0.01)) * np.where(T.lip, 1, -1)
    on = smooth(-0.0004, 0.0007, edge); upper = smooth(-0.0002, 0.0002, d_s * a_s)
    lip = rgb(look["lip"]); ridge = noise(P0 * [1, 0.18, 0.3], 0.0016, 31, 2)[..., None]
    tone = mix(np.broadcast_to(lip, im.shape) * (1 + 0.05 * ridge), lip * look.get("lip_up", 0.88), upper * 0.9)
    tone = mix(tone, lip * 0.55, 0.35 * smooth(0.55, 1.0, t_s) + 0.40 * smooth(0.0034, 0.0, d_s))
    tone = mix(tone, lip * look.get("lip_low", 1.0), (1 - upper) * 0.9)
    wet = (slit + lip_low * 1.1) / 2.1
    fine = smooth(0.15, 0.75, noise(P0 * [1, 0.10, 0.2], 0.0011, 35, 2))                # gloss breaks up into fine upright lines
    tone = mix(tone, np.minimum(1, lip * 1.12 + 0.05), 0.55 * spot(wet + [0.000, 0.0004, 0], (0.0100, 0.0026, 0.03)) * (1 - upper))
    tone = mix(tone, np.minimum(1, lip * 1.35 + look.get("gloss", 0.24)), look.get("wet", 0.5) * _spot(P0, wet + [0.0010, 0.0002, 0], (0.0060 * look.get("wet_wide", 1.0), 0.0017 * look.get("wet_wide", 1.0), 0.03)) * (0.60 + 0.40 * fine))
    if look.get("wet_up"):                                     # and a thinner light on the upper lip, either side of the bow
        tone = mix(tone, np.minimum(1, lip * 1.25 + 0.16), look["wet_up"] * spot((L["lip-peak.L"] + slit) / 2 + [0.0030, 0.0004, 0], (0.0050, 0.0012, 0.03), -0.25) * upper)
    tone = mix(tone, lip * 0.70, 0.45 * smooth(0.0022, 0.0002, d_low) * (1 - upper))
    tone = mix(tone, np.minimum(1, lip * 1.10 + 0.05), 0.40 * spot(L["lip-peak.L"] + [0.001, -0.0022, 0], (0.0050, 0.0010, 0.03)))
    im = mix(im, tone, look.get("lip_amount", 0.95) * on * (1 - look.get("lip_ends", 0.0) * smooth(0.72, 1.0, t_s)))        # lip_ends: how far the colour fades before the corner, 0 = runs to the point
    im = mix(im, light, 0.25 * smooth(0.0020, 0.0002, np.abs(d_up - 0.0008)) * (a_up > 0) * ~T.lip * smooth(0.024, 0.010, x) * (d_up < 0.004))
    im = mix(im, rgb("4a1a1c") * 0.8, look.get("slit", 0.90) * smooth(0.0009, 0.0, d_s) * np.interp(t_s, [0, 0.6, 0.85, 1], look.get("slit_along", (0.75, 0.90, 0.85, 0.35))))

    im = mix(im, mix(rgb("4a1a1c"), lip, 0.35 * smooth(0.5, 1.0, t_s)), 0.95 * T.gap)

    # lids, lash lines, brows
    ink, brown = rgb(look.get("lash", "0f090a")), rgb(look.get("lash_soft", "2a1613"))
    im = mix(im, deep * 0.42, look.get("crease", 0.8) * T.drawn(F["crease"], 1.3, look.get("crease_soft", 0.8)) * front)
    over, under = (np.interp(x, *q[np.argsort(q[:, 0])][:, :2].T) for q in (hi, lo))             # the wet rim of the lids, inside the opening
    im = mix(im, deep * 0.55, 0.9 * smooth(0.0, 0.0004, np.minimum(over - y, y - under)) * (x > hi[:, 0].min()) * (x < hi[:, 0].max()) * (z > 0.03))
    d, t, up = T.near("lid-up", 0.008); w = look.get("liner", 1.0) * 0.001 * np.interp(t, [0, 0.12, 0.45, 0.8, 1], [0.15, 0.45, 0.95, 1.20, 0.10])
    im = mix(im, brown, 0.65 * smooth(w * 2.6 + 0.0004, w * 0.6, d) * front)
    im = mix(im, ink, 0.97 * smooth(w + 0.0003, w * 0.75, d) * front)
    if look.get("wing", 1.0):
        tail = curve([hi[-14], hi[-1], hi[-1] + look.get("wing", 1.0) * np.array([0.0042, 0.0008, -0.0030])], 50); d, t, _ = T.near(tail, 0.005)
        im = mix(im, ink, 0.9 * smooth(0.0011, 0.0002, d + 0.0011 * smooth(0.2, 1.0, t)) * smooth(1.0, 0.45, t) * front)
    d, t, _ = T.near("lid-low", 0.006); w = 0.001 * look.get("liner_low", 0.5) * np.interp(t, [0, 0.3, 0.8, 1], [0.1, 0.35, 1, 0.4])
    im = mix(im, warm * 0.9, 0.35 * smooth(0.0014, 0.0002, d) * front)
    im = mix(im, brown, 0.80 * smooth(w + 0.0007, w * 0.4, d) * np.interp(t, [0, 0.35, 0.7, 1], [0.25, 0.6, 1, 1]) * front)
    body_, hairs = brows(T, F["brow_top"], F["brow_low"], look); brow = rgb(look["brow"])
    im = mix(im, mix(brow, skin, 0.03), look.get("brow_shade", 0.88) * body_)
    im = mix(im, brow * 0.8, look.get("brow_hair", 0.9) * hairs)
    im = mix(im, np.minimum(1, light * 1.12), look.get("shine", 0.85) * np.maximum(smooth(0.0021, 0.0006, np.hypot(P0[..., 0] + 0.0012, y - nose[1] - 0.0030)), 0.45 * np.exp(-((P0[..., 0] + 0.0008) ** 2 + (y - nose[1] - 0.0030) ** 2) / (2 * 0.0032 ** 2))) * (z > nose[2] - 0.02))

    if hasattr(body.P, "RETOUCH"):                                          # a face with a drawing of its own laid over the plain one (men.py); without it nothing changes
        im = body.P.RETOUCH(T, body, like, im)

    # the scalp under the hair takes its colour, with fine roots feathering the hairline
    real = Canvas(uv, tris, FACE_SIZE, p=body.v[vert]).p; v = body.v[vert]
    seam = v[np.isin(vert, np.unique(body.quads[body.region == "torso"]))]; away = np.ones(c.on.shape); low_ = np.nonzero(c.on & (real[..., 1] < seam[:, 1].max() + 0.05))
    away[low_] = smooth(0.0, 0.035, cKDTree(seam).query(real[low_])[0]); im = mix(neck(body, real, look), im, away)
    if hasattr(body.P, "HAIRLINE"):
        from .hair import Head, hairline
        up = hairline(Head(body), real, body.P.HAIRLINE)
        fine = noise(np.stack([np.arctan2(real[..., 0], real[..., 2]) * 0.09, up * 0.05, 0 * up], -1), 0.0007, 41, 2)
        edge = body.P.HAIR.get("feather", 0.010)
        im = mix(im, rgb(body.P.HAIR["scalp"]), smooth(-edge * 0.6, edge, up + 0.28 * edge * fine) * body.P.HAIR.get("scalp_cover", 0.97) * (1 - body.P.HAIR.get("bare_ears", 0.0) * ear_shells(T)))        # bare_ears=1: the tops of the ears stay skin
        if body.P.HAIR.get("baby"):                            # single fine hairs that start a little below the hairline and run up into it
            r = np.random.default_rng(17); m = body.P.HAIR["baby"]; a = np.radians(r.uniform(-88, 88, m)); ang, high = zip(*body.P.HAIRLINE); H_ = Head(body)
            y0 = H_.eye[1] + np.interp(np.degrees(np.abs(a)), ang, high) / 1000 - r.uniform(0, 1, m) ** 2 * (0.003 + 0.004 * np.abs(a) / 1.5)
            t = cKDTree(v); face_ = np.nonzero(v[:, 2] > H_.mid[2] - 0.02)[0]; at = np.stack([np.arctan2(v[face_, 0], v[face_, 2] - H_.mid[2]) * 0.09, v[face_, 1]], 1); near = cKDTree(at)
            def on_skin(a, y):
                d, j = near.query(np.stack([a * 0.09, y], 1), k=4); w = 1 / (d + 1e-5); w /= w.sum(1, keepdims=True); return (body.v0[vert][face_][j] * w[..., None]).sum(1)
            rise = r.uniform(0.008, 0.015, m); back = np.clip(np.abs(a) / 1.3, 0, 1) * np.sign(a)
            hairs = T.strokes(on_skin(a, y0), on_skin(a + back * rise * 0.8 / 0.09, y0 + rise * (1 - 0.35 * np.abs(back))), 1.0, r.uniform(0.2, 0.75, m), by="at", bend=r.uniform(-0.12, 0.12, m))
            im = mix(im, rgb(body.P.HAIR["scalp"]) * 1.3, 0.7 * hairs)
    return c, im


def sheltered(body, v):
    """How much light reaches the face's vertices beyond what nearness says: less beside the nose and between
    the lips, where the app's rim light would otherwise leak onto the middle of the face."""
    lm = landmarks(); at = lambda k: body.v0[lm[k]]; p = np.abs(v) * [1, 0, 0] + v * [0, 1, 1]
    nose = _spot(p, (at("ala.L") + at("eye-in.L")) / 2 + [-0.0020, 0, 0], (0.0060, 0.020, 0.03), -0.12)
    lips = _spot(p, (at("mouth.L") + at("lip-low")) / 2 + [0, 0.004, 0], (0.022, 0.0050, 0.03))
    return 1 - np.maximum(0.25 * nose, 0.45 * lips)


def least_open(body, v):
    """Nearness may not darken the skin round the wings of the nose and on the lids below this: it follows the mesh's
    squares there, and the painted creases do the work."""
    lm = landmarks(); p = np.abs(v) * [1, 0, 0] + v * [0, 1, 1]
    eye = (body.v[lm["eye-in.L"]] + body.v[lm["eye-out.L"]]) / 2 + [0.001, 0.004, 0]
    ear = np.abs(body.v[lm["lobe.L"]] * [1, 1, 1] + [0, 0.022, 0]); ears = 0.62 * smooth(1.25, 0.85, np.linalg.norm((p - ear) / [0.022, 0.040, 0.026], axis=1))
    lips = 0.60 * smooth(1.3, 0.9, np.linalg.norm((p - (body.v[lm["slit"]] + body.v[lm["mouth.L"]]) / 2) / [0.022, 0.012, 0.03], axis=1)); ears = np.maximum(ears, lips)
    return np.maximum(np.maximum(0.92 * smooth(0.019, 0.012, np.linalg.norm(p - body.v[lm["wing.L"]] - [0.001, 0.004, 0], axis=1)),
                      0.90 * smooth(1.35, 0.95, np.linalg.norm((p - eye) / [0.024, 0.014, 0.05], axis=1))), ears)


def shade_tint(body, v):
    """Which colours nearness keeps, per vertex: shadows glow red under the jaw, much less on cheeks and ears."""
    chin = body.v[landmarks()["lip-low"], 1] - 0.024; k = smooth(chin - 0.004, chin - 0.030, v[:, 1])
    return [0.86 - 0.18 * k, 0.97 - 0.02 * k, 1.0 + 0 * k]


def face_light(body, v, n, share=0.55):
    """Normals for the middle of the face, leaning toward a plain rounded mask: lamps from behind can then not catch
    the side of the nose, and the painted forms carry it, as in the portraits."""
    lm = landmarks(); nose, eye = body.v[lm["nose-tip"]], body.v[lm["eye-in.L"]]; mid = np.array([0, eye[1] * 0.5 + nose[1] * 0.5, nose[2] - 0.115])
    q = v - mid; mask = q * [1, 0.45, 1]; mask /= np.linalg.norm(mask, axis=1, keepdims=True)
    w = share * np.exp(-((np.abs(v[:, 0]) / 0.027) ** 2.4)) * smooth(eye[1] + 0.022, eye[1] + 0.006, v[:, 1]) * np.interp(v[:, 1] - nose[1], [-0.075, -0.055, -0.018, -0.008], [0, 0.75, 0.75, 1]) * smooth(0.02, 0.05, q[:, 2])
    out = n + (mask - n) * w[:, None]; return out / np.linalg.norm(out, axis=1, keepdims=True)


def _spot(p, at, wide, turn=0.0):
    """A soft oval round a point, turned by `turn` radians as seen from the front."""
    if p.ndim == 3 and p.shape[0] > 500:                      # on a big picture: work only where the spot reaches
        far = 4.5 * np.max(wide) if turn else 4.5 * np.asarray(wide); on = (np.abs(p[::6, ::6] - np.asarray(at)) < far + 0.002).all(-1); out = np.zeros(p.shape[:2], np.float32)
        r, c = np.nonzero(on.any(1))[0], np.nonzero(on.any(0))[0]
        if len(r):
            box = np.s_[max(0, r[0] * 6 - 6):r[-1] * 6 + 12, max(0, c[0] * 6 - 6):c[-1] * 6 + 12]; q = p[box]; out[box] = _spot(q.reshape(1, -1, 3), at, wide, turn).reshape(q.shape[:2])
        return out
    d = p - np.asarray(at)
    if turn:
        a, b = np.cos(turn), np.sin(turn); d = np.stack([d[..., 0] * a + d[..., 1] * b, d[..., 1] * a - d[..., 0] * b, d[..., 2]], -1)
    d = d / np.asarray(wide); return np.exp(-0.5 * (d * d).sum(-1))


def stubble(T, im, look, slit, lip_low, mouth, L):
    """A shadow under short hairs, each drawn: down the cheeks, along the jaw, a moustache and a tuft under the lip."""
    p, P0 = T.p, T.c.at; r = np.random.default_rng(7); x, y = p[..., 0], p[..., 1]
    beard = smooth(slit[1] + 0.022, slit[1] - 0.006, y - 0.62 * np.maximum(0, x - 0.034)) * smooth(-0.01, 0.03, p[..., 2]) * smooth(lip_low[1] - 0.075, lip_low[1] - 0.035, y)
    beard *= 1 - 0.8 * _spot(p, mouth + [0.010, 0.004, 0], (0.010, 0.012, 0.05))
    line = curve([[0.0010, L["nose-base"][1] - 0.0078, 0.14], [mouth[0] * 0.55, mouth[1] + 0.0100, 0.13], [mouth[0] + 0.0020, mouth[1] + 0.0040, 0.12], [mouth[0] + 0.0040, mouth[1] - 0.0010, 0.12]], 60)
    near = lambda q: np.abs(cKDTree(line[:, :2]).query(q[..., :2].reshape(-1, 2))[0].reshape(q.shape[:-1]))
    tash = smooth(0.0078, 0.0010, near(p) + 0.0012 * noise(P0 * [1, 0.3, 1], 0.0012, 23, 2)) * smooth(mouth[1] - 0.010, mouth[1] + 0.004, y) * smooth(mouth[0] + 0.0075, mouth[0] + 0.0010, x) * (p[..., 2] > 0.06)
    dark = np.maximum(np.minimum(1, tash * 1.15 * (1 - 0.45 * _spot(p, L["lip-peak.L"] * [0, 1, 1] + [0, 0.006, 0], (0.0022, 0.006, 0.03)))), 1.15 * _spot(p, lip_low + [0, -0.0092, 0], (0.0080, 0.0050, 0.03)))
    beard = np.maximum(np.maximum(beard * (1 - 0.7 * _spot(p, lip_low + [0.012, -0.004, 0], (0.006, 0.006, 0.03))), np.minimum(1, tash * 1.6)), 0.95 * _spot(p, lip_low + [0, -0.0085, 0], (0.0065, 0.0050, 0.03)))
    lobe = L["lobe.L"]; ears = T.within_region("ears"); d_ear = np.full(T.c.on.shape, 1.0); w = np.nonzero(T.c.on & ~ears & (p[..., 2] < 0.06)); d_ear[w] = cKDTree(p[ears][::7]).query(p[w])[0]
    ahead = d_ear * (p[..., 2] > lobe[2] - 0.004)                      # hair stops short of the ear; a narrow sideburn runs up in front of it
    burn = smooth(0.003, 0.006, ahead) * smooth(0.021, 0.013, ahead) * smooth(lobe[1] - 0.012, lobe[1] + 0.004, y) * (p[..., 2] < 0.05)
    jaw = np.exp(-((y - (lip_low[1] - 0.022 + 0.42 * np.maximum(0, x - 0.020))) / 0.013) ** 2) * smooth(-0.005, 0.02, p[..., 2])
    beard = np.maximum(np.maximum(beard * (0.45 + 0.65 * jaw) * smooth(0.002, 0.009, ahead), 0.9 * burn) * ~ears, dark)
    beard = np.minimum(1, beard) * ~T.lip * T.c.on * (0.85 + 0.15 * noise(P0, 0.010, 22))
    im = mix(im, rgb(look["beard_shadow"]), look.get("beard_base", 0.38) * look["stubble"] * beard)
    w = np.nonzero((beard > 0.05) & (T.n[..., 1] > -0.95)); area = np.linalg.norm(np.cross(np.gradient(P0, axis=1)[w], np.gradient(P0, axis=0)[w]), axis=1).clip(0, 1e-7)
    m = int(look.get("beard_hairs", 24000)); k = r.choice(len(w[0]), m, p=(q := beard[w] ** 1.3 * area) / q.sum()); a = P0[w][k]
    out = np.sign(a[:, 0]) * np.clip(np.abs(a[:, 0]) / 0.05, 0, 1); go = np.stack([out * 0.45, np.full(m, -1.0), np.full(m, -0.15)], 1)
    tash_ = near(np.abs(a) * [1, 0, 0] + a * [0, 1, 1]) < 0.006; go[tash_] = np.stack([np.sign(a[tash_, 0]) * 0.9, np.full(tash_.sum(), -0.7), np.full(tash_.sum(), -0.4)], 1)
    go += r.normal(0, 0.24, go.shape); go /= np.linalg.norm(go, axis=1, keepdims=True); long = r.uniform(*look.get("beard_long", (0.0018, 0.0034)), m)[:, None]
    hairs = T.strokes(a, a + go * long, look.get("beard_width", 1.0) * r.uniform(0.7, 1.25, m), r.uniform(0.35, 0.95, m) * np.clip(beard[w][k] * 1.4, 0.3, 1), by="at", bend=r.uniform(-0.1, 0.1, m))
    return mix(im, rgb(look["beard"]), look.get("beard_dark", 0.8) * look["stubble"] * hairs)


# -- eyes and lashes ---------------------------------------------------------------------------------


def _ball(body, side):
    g = base.load(); i = np.unique(g["f"][g["groups"][f"helper-{side.lower()}-eye"]])
    c = body.v[i].mean(0); return c, np.linalg.norm(body.v[i] - c, axis=1).mean() * 0.985


def eye_image(body, look, size=640):
    """Both eyeballs seen from the front (his or her right, then left): x, y in units of the radius over
    -1.15..1.15, shaded by the lids that lie over them."""
    return Image.fromarray(np.concatenate([_eye(body, look, s, size) for s in "RL"], 1))


def _eye(body, look, side, size):
    s = np.linspace(-1.15, 1.15, size); x, y = np.meshgrid(s, -s); r = np.hypot(x, y); a = np.arctan2(y, x)
    rng = np.random.default_rng(3); R = look.get("iris_size", 0.37)
    c, ball = _ball(body, side); g = 1 if side == "L" else -1
    rim = lambda k: (lambda q: np.interp(x[0], *q[:, np.argsort(q[0])]))((((curve(body.v[rings()[f"{k}.{side}"]], 60) - c) / ball)[:, :2]).T)
    top, low = rim("lid-up"), rim("lid-low")                                   # the lids' edges over this eye
    below, above = top[None] - y, y - low[None]
    white = rgb(look.get("white", "c9bdb8")); im = np.broadcast_to(white, (size, size, 3)).copy()
    ends = curve(body.v[rings()[f"lid-up.{side}"]], 60); inn, out = ((q - c)[0] / ball * g for q in (ends[0], ends[-1])); u = x * g      # u runs from nose to temple
    im = mix(im, rgb("b98078"), look.get("eye_corner", 0.75) * smooth(inn + 0.30, inn + 0.02, u)); im = mix(im, rgb("3a2826"), look.get("eye_far", 0.62) * smooth(out - 0.45 * (out - inn), out, u))
    ix, iy = look.get("iris_at", (0.0, 0.0)); x, y = x - ix * g, y - iy; r = np.hypot(x, y); a = np.arctan2(y, x)       # where the gaze rests between the lids
    t = (r / R).clip(0, 1); fib = sum(amp * np.sin(a * k + rng.uniform(0, 6) + 3 * np.sin(a * 5 + k) + 2.0 * t) for k, amp in ((23, .5), (41, .4), (67, .3)))
    iris, inner = rgb(look["iris"]), rgb(look["iris_in"])
    col = mix(np.broadcast_to(iris, im.shape), inner, smooth(0.80, 0.42, t) * 0.8) * (1 + 0.16 * fib[..., None] * smooth(0.3, 0.6, t)[..., None])
    col = mix(col, np.minimum(1, inner * 1.55), 0.65 * smooth(0.15, -0.7, y / R) * smooth(1.0, 0.72, t) * smooth(0.42, 0.6, t))         # light pools low in the iris
    col = mix(col, iris * 0.30, smooth(0.74, 1.0, t) * 0.85)
    col = mix(col, np.array([0.016, 0.012, 0.014]), smooth(0.52, 0.43, t))
    im = mix(im, col, smooth(R + 0.022, R - 0.022, r))
    im = im * (1 - look.get("eye_shade", 0.80) * (smooth(0.26, 0.02, below) * (1 - look.get("eye_turn", 0.0) * smooth(inn + 0.48, inn + 0.08, u)))[..., None] * [0.90, 1.0, 1.0]) * (1 - 0.30 * smooth(0.10, 0.0, above))[..., None]
    gx, gy = look.get("glint", (-0.10, 0.12)); q = np.exp(-(((x - gx) / 0.050) ** 2 + ((y - gy) / 0.050) ** 2) ** 1.6)
    im = mix(im, np.array([0.98, 0.96, 0.93]), q * look.get("glint_power", 0.95))
    im = mix(im, np.array([0.75, 0.80, 0.90]), 0.16 * np.exp(-((x - 0.13) / 0.09) ** 2 - ((y + 0.14) / 0.07) ** 2))
    return (im.clip(0, 1) * 255).astype(np.uint8)


def eyeball(body, side, rings_=12, seg=28):
    """The front of an eye, with a slight cornea."""
    c, r = _ball(body, side); v, uv = [], []
    for j in range(rings_ + 1):
        a = np.radians(98) * (j / rings_) ** 0.9
        for k in range(seg + 1):
            b = 2 * np.pi * k / seg; d = np.array([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)])
            v.append(c + d * r * (1 + 0.006 * np.exp(-(np.sin(a) / 0.36) ** 4)))
            uv.append(((0.5 + d[0] / 2.3 + (side == "L")) / 2, 0.5 - d[1] / 2.3))
    q = np.array([(j * (seg + 1) + k, (j + 1) * (seg + 1) + k, (j + 1) * (seg + 1) + k + 1, j * (seg + 1) + k + 1) for j in range(rings_) for k in range(seg)])
    v = np.array(v); n = (v - c) / np.linalg.norm(v - c, axis=1, keepdims=True)
    W = np.zeros((len(v), len(body.sk["names"]))); W[:, body.bone(f"eye.{side}")] = 1
    return {"v": v, "n": n, "uv": np.array(uv), "tris": triangles(q), "weights": W}


def lash_image(look, size=(1024, 256), seed=4):
    """Upper lashes on the top half, lower ones on the bottom half: separate dark spikes, each a few hairs that
    close to a point. Roots at the bottom edge of each half, the nose at the left, fanning outward."""
    w, h = size[0], size[1] // 2; k = 3; r = np.random.default_rng(seed); out = np.zeros((size[1], w, 4), np.uint8)
    for half, (n, long, wide) in enumerate(((look.get("lashes", 24), look.get("lash_length", 0.95), look.get("lash_width", 1.0)), (look.get("lashes_low", 13), 0.80, 0.55 * look.get("lash_width", 1.0)))):
        im = Image.new("L", (w * k, h * k)); d = ImageDraw.Draw(im)
        for i in range(n):
            t = (i + 0.5 + r.uniform(-0.22, 0.22)) / n
            if half and t < 0.3:
                continue
            L = long * h * k * np.interp(t, [0, 0.2, 0.55, 0.8, 1], [0.28, 0.50, 0.85, 1.0, 0.92]) * r.uniform(0.75, 1.0)
            lean = np.interp(t, [0, 0.35, 1], [-0.20, 0.12, 0.70]) + r.uniform(-0.08, 0.08); q = np.linspace(0, 1, 12)
            for side, share in ((0.0, 1.0), (r.choice([-1, 1]) * r.uniform(1.0, 1.8), r.uniform(0.55, 0.8))):      # a long hair and a short one beside it
                x = (t * w + side * 6) * k + lean * L * share * q ** 1.6 - side * 5 * k * q; y = h * k - L * share * q
                b = k * 7.5 * wide * (1 - q) ** 0.8 * (1.0 if not side else 0.7) + k * 0.7
                d.polygon([*zip(x - b, y), *zip((x + b)[::-1], y[::-1])], fill=255)
        out[half * h:(half + 1) * h, :, 3] = np.asarray(im.resize((w, h), Image.LANCZOS))
    out[..., :3] = (rgb(look.get("lash", "0f090a")) * 255).astype(int)
    return Image.fromarray(out)


def lashes(body, side, low=False):
    """A curved fringe standing on the lid's edge."""
    look = body.P.SKIN; i = rings()[f"{'lid-low' if low else 'lid-up'}.{side}"][1:]; root = body.v[i]; c, r = _ball(body, side); m = len(i)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(root, axis=0), axis=1))]; s /= s[-1]
    away = root - c; away /= np.linalg.norm(away, axis=1, keepdims=True); g = 1 if side == "L" else -1
    long = (0.0042 if low else 0.0100) * look.get("lash_long", 1.0) * np.interp(s, [0, 0.3, 0.8, 1], [0.5, 0.8, 1, 0.95])[:, None]
    up = np.array([0, -1.0 if low else 1.0, 0]); fan = np.array([g, 0, 0]) * np.interp(s, [0, 0.4, 1], [-0.25, 0.10, 0.75])[:, None]
    v = []
    for q in (0, 0.33, 0.67, 1.0):                       # out over the eye first, then curling up
        lift = up * (0.25 + 0.75 * q) + fan * q; fwd = away * (1.0 - 0.55 * q)
        v.append(root - away * 0.0003 + long * q * (lift * 0.80 + fwd * 0.62))
    v = np.concatenate(v); uv = np.concatenate([np.stack([s, (0.5 if not low else 1.0) - 0.5 * np.full(m, q) * 0.985 - 0.004], 1) for q in (0, 0.33, 0.67, 1.0)])
    q = np.array([(j * m + k, j * m + k + 1, (j + 1) * m + k + 1, (j + 1) * m + k) for j in range(3) for k in range(m - 1)])
    W = np.zeros((len(v), len(body.sk["names"]))); W[:, body.bone("head")] = 1
    return {"v": v, "n": np.tile([0, 0.35, 0.94], (len(v), 1)), "uv": uv, "tris": triangles(q), "weights": W, "base": np.tile(i, 4)}


# -- shapes ------------------------------------------------------------------------------------------


def blink(body):
    """Lids down. The painted faces already have low lids, so close what is left, and keep the lids
    in front of the eyeball."""
    d = body.unit({"eyeBlink": 1.0 - body.face.get("*eyeBlink", 0) * 0.9})
    for s in "LR":
        c, r = _ball(body, s); r *= 1.04; R = rings(); up, low = R["lid-up." + s], R["lid-low." + s]
        i = np.interp(body.v[up, 0], *(lambda q: q[:, np.argsort(q[0])])((body.v[low] + d[low])[:, :2].T))      # the lid comes down to meet the lower one
        short = np.maximum(0, (body.v[up] + d[up])[:, 1] - i - 0.0002) * 1.0; near = np.nonzero((np.linalg.norm(body.v - c, axis=1) < r * 1.35) & (np.abs(d).sum(1) > 1e-5))[0]
        dist, j = cKDTree(body.v[up]).query(body.v[near], k=6); near_by = 1 / (dist + 0.0008) ** 2; dist = dist[:, 0]
        d[near, 1] -= (short[j] * near_by).sum(1) / near_by.sum(1) * smooth(0.012, 0.0, dist) * (body.v[near, 1] > np.interp(body.v[near, 0], *(lambda q: q[:, np.argsort(q[0])])(((body.v[up][:14] + body.v[low][:14]) / 2)[:, :2].T)))
    return _clear(body, d, 1.0, 1.070)


def _clear(body, d, amount, room):
    """Keep the lids outside the eyeball when a shape is at `amount`: at least `room` times its radius from its middle."""
    for s in "LR":
        c, r = _ball(body, s); moved = np.nonzero(np.abs(d).sum(1) > 1e-6)[0]; moved = np.setdiff1d(moved, body._pocket(s))
        o = body.v[moved] + d[moved] * amount - c; l = np.linalg.norm(o, axis=1); was = np.linalg.norm(body.v[moved] - c, axis=1) / r
        want = r * np.minimum(room, np.maximum(was, 1.03) + 0.05); near = (l < want) & (o[:, 2] > 0)
        d[moved[near]] += o[near] * (want[near] / l[near] - 1)[:, None] / amount
    return d


def smile(body):
    """Corners up and back, cheeks up, lower lids up. The mouth widens little (under 6% at REST), or its corners run out into points."""
    d = body.unit({"mouthSmile": 0.55, "cheekSquint": 0.70, "eyeSquint": 0.32, "mouthDimple": 0.10}); lm = landmarks(); c = body.v[lm["mouth.L"]]
    near = np.exp(-(((np.abs(body.v[:, 0]) - c[0]) / 0.022) ** 2 + ((body.v[:, 1] - c[1]) / 0.020) ** 2)) * (body.v[:, 2] > c[2] - 0.03); wide = REST * (d[lm["mouth.L"], 0] - d[lm["mouth.R"], 0]) / (2 * c[0])
    d[:, 0] *= 1 - near * max(0, 1 - 0.045 / max(wide, 1e-6)); d[:, 1] += 0.0010 * near
    return _clear(body, d, 1 - REST, 1.055)


def _even(body, d, rounds=5):
    """A shape's offsets averaged with their neighbours', so that pursed lips stay round."""
    e = np.concatenate([body.quads[:, [i, (i + 1) % 4]] for i in range(4)]); e = np.concatenate([e, e[:, ::-1]]); n = np.bincount(e[:, 0], minlength=len(d)); d = d.copy(); on = n > 0
    for _ in range(rounds):
        s = np.stack([np.bincount(e[:, 0], d[e[:, 1], i], minlength=len(d)) for i in range(3)], 1); d[on] = 0.5 * d[on] + 0.5 * s[on] / n[on, None]
    return d


def speech(body):
    """What a mouth needs to talk. open: the jaw down as for a natural middling vowel, the upper lip a little up, so that
    upper teeth show; round: the lips drawn together and forward (oo); brows: both brows up."""
    return {"open": body.unit({"jawOpen": 0.48, "mouthUpperUp": 0.34, "mouthLowerDown": 0.10}),
            "round": _even(body, body.unit({"jawOpen": 0.10, "mouthPucker": 1.15, "mouthFunnel": 0.45})),
            "brows": body.unit({"browInnerUp": 0.75, "browOuterUp": 0.75})}


def mouth(body):
    """The inside of the mouth: its dark lining, both rows of teeth, the tongue, and the small picture they share
    (left to right: lining, teeth, tongue)."""
    g = base.load(); parts = [patch(body, body.region == "mouth", lambda uv: uv * 0 + [0.10, 0.5])]
    teeth = body.v[np.unique(g["f"][g["groups"]["helper-upper-teeth"]])]; front = teeth[teeth[:, 2] > teeth[:, 2].max() - 0.006, 1].min(); lips = body.v[rings()["slit.L"], 1].max()
    down = min(0, lips - 0.0062 - front)                      # the upper teeth end just below the line of the lips
    for name in ("helper-upper-teeth", "helper-lower-teeth", "helper-tongue"):
        q = g["f"][g["groups"][name]]; i, inv = np.unique(q, return_inverse=True); t = triangles(inv.reshape(-1, 4)); v = body.v[i] - np.array({"helper-tongue": [0, 0.0045, 0.003], "helper-lower-teeth": [0, 0.0035, 0.001], "helper-upper-teeth": [0, -down, 0.0005]}.get(name, [0, 0, 0])); n = normals(body.v, triangles(q))[i]
        if "teeth" in name:                                   # along the arch from ear to ear, and from gum to edge
            z0 = v[:, 2].min(); a = np.arctan2(v[:, 0], v[:, 2] - z0 + 0.004); up = (v[:, 1] - v[:, 1].min()) / np.ptp(v[:, 1]); up = up if "upper" in name else 1 - up
            uv = np.stack([0.22 + 0.56 * (a / np.pi + 0.5).clip(0, 1), 0.04 + 0.92 * (1 - up)], 1)
        else:
            uv = np.stack([np.full(len(v), 0.90), 0.05 + 0.9 * (v[:, 2].max() - v[:, 2]) / np.ptp(v[:, 2])], 1)
        parts.append({"v": v, "n": n, "uv": uv, "tris": t, "weights": body.W[i] * 0 + np.eye(body.W.shape[1])[body.bone("head")], "base": i, "smooth": True})
    k = np.cumsum([0] + [len(p["v"]) for p in parts])
    out = {key: np.concatenate([p[key] for p in parts]) for key in ("v", "n", "uv", "weights", "base")}
    out["tris"] = np.concatenate([p["tris"] + o for p, o in zip(parts, k)]); out["smooth"] = True
    w, h = 640, 96; im = np.zeros((h, w, 3)); im[:] = [0.20, 0.055, 0.060]; x = (np.arange(w) + 0.5) / w; y = ((np.arange(h) + 0.5) / h)[:, None]
    im[:, x > 0.82] = [0.50, 0.22, 0.22]; im *= np.where(x > 0.82, np.interp(y, [0, 0.6], [1, 0.35]), 1)[..., None]
    a = np.abs((x - 0.22) / 0.56 - 0.5); on = (x > 0.2) & (x < 0.8); edges = np.array([0, 0.062, 0.110, 0.160, 0.210, 0.262, 0.340, 0.43, 0.6])
    gap = np.abs(a[:, None] - edges).min(1); shade = np.interp(a, [0, 0.07, 0.13, 0.21], [1, 0.88, 0.45, 0.0])          # teeth fall into shadow toward the corners
    tooth = np.array([0.86, 0.80, 0.74]) * (shade * (0.72 + 0.28 * smooth(0.0, 0.008, gap)))[:, None] * np.interp(y, [0, 0.35, 0.85, 1], [0.62, 0.92, 1, 0.88])[..., None]
    im[:, on] = tooth[:, on]; gum = smooth(0.30, 0.20, y - 0.10 * np.sin(np.clip(gap / 0.026, 0, 1) * np.pi / 2)) * on
    im = mix(im, np.array([0.45, 0.17, 0.17]) * np.minimum(1, shade + 0.1)[None, :, None], gum); im = mix(im, np.array([0.17, 0.045, 0.05]), np.broadcast_to((1 - smooth(0.0, 0.6, shade)) * on, (h, w)))
    return out, Image.fromarray((im * 255).clip(0, 255).astype(np.uint8))


REST = 0.35       # the app holds everybody's `smile` at this; the portraits already have it, so it is taken out first


def with_shapes(part, body, shapes):
    """Morph targets for a part cut from the base mesh, with the normals they bend. With `smile` at REST
    the face is the portrait's."""
    out = {}
    for name, d in shapes.items():
        n1 = normals(body.v + d, body.tris)
        i = part["base"]
        dn = n1[i] - body.n[i] if part.get("smooth") else np.zeros((len(i), 3))
        out[name] = (d[i], dn)
    dv, dn = out["smile"]; part["v"] = part["v"] - REST * dv; part["n"] = part["n"] - REST * dn
    part["morphs"] = out
    return part


def patch(body, faces, layout):
    """Some of the body's own faces, with their own texture layout."""
    vert, uv, tris = cut(body.quads[faces], body.quv[faces], base.load()["uv"])
    return {"v": body.v[vert], "n": body.n[vert], "uv": layout(uv), "tris": tris, "weights": body.W[vert], "base": vert, "smooth": True}


def paint_skin(body, part, look, size=(2048, 1536)):
    """Neck, hands and forearms, in the face's colours."""
    c = Canvas(part["uv"], part["tris"], size, p=body.v[part["base"]], n=body.n[part["base"]], hand=np.isin(part["base"], np.unique(body.quads[body.region == "hands"])))
    im = hands(body, c, neck(body, c.p, look).astype(np.float32), look)
    im = im * (1 + 0.03 * noise(c.p, 0.02, 3) + 0.02 * noise(c.p, 0.003, 4, 2))[..., None]
    return c.image(im)


def hands(body, c, im, look):
    """Hands as the painter drew them: shaded sides of the fingers, creased joints, warm knuckles with hollows
    between them, tendons on the back, oval nails set in a thin dark line."""
    from .pose import Rig
    skin, warm, deep, light = (rgb(look[k]) for k in ("skin", "warm", "deep", "light")); bony = look.get("bony", 0.7); line = deep * 0.55
    nail_ = rgb(look["nails"]) if look.get("nails") else np.minimum(1, mix(skin * 1.06, rgb("d99a90"), 0.45)); rig = Rig(body)
    for s, sg in (("L", 1), ("R", -1)):
        w = np.nonzero((c.hand > 0.5) & (c.p[..., 0] * sg > 0)); p, n = c.p[w], c.n[w]; lay = lambda col, tone, k: col + (tone - col) * np.clip(k, 0, 1)[:, None]
        ahead, palm = rig.hand[s]; wrist = body.at(f"wrist.{s}"); far = smooth(0.012, 0.050, (p - wrist) @ ahead)          # the arm's colour runs into the hand's
        col = lay(im[w], warm, 0.16 * far); col = lay(col, warm, 0.22 * far * smooth(0.2, 0.8, n @ palm)); knuckles = []
        near = np.full(len(p), 9.0); own = np.zeros(len(p), int); axes = []
        for f in range(1, 6):                                  # which finger each place belongs to
            q = np.array([body.at(f"finger{f}-{j}.{s}") for j in (1, 2, 3)] + [body.sk["tail"][body.bone(f"finger{f}-3.{s}")]]); axes.append(q)
            for a, b in zip(q[:-1], q[1:]):
                t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1); d = np.linalg.norm(p - a - t[:, None] * (b - a), axis=1); own = np.where(d < near, f, own); near = np.minimum(near, d)
        for f, q in enumerate(axes, 1):
            mine = (own == f) & (near < 0.016); thumb = f == 1; k = mine * 1.0
            back = -palm if not thumb else unitv(-0.8 * sg * unitv(np.cross(q[3] - q[2], palm)) - 0.6 * palm)
            for j in range(3):
                d = unitv(q[j + 1] - q[j]); up = unitv(back - d * (back @ d)); over = n @ up; side = np.abs(n @ np.cross(d, up)); at = p - q[j]; along = at @ d; L = np.linalg.norm(q[j + 1] - q[j])
                here = k * smooth(-0.002, 0.002, along) * smooth(L + 0.002, L - 0.002, along) * (smooth(0.35, 0.8, along / L) if j == 0 else 1)
                col = lay(col, deep, 0.42 * here * smooth(0.55, 0.98, side)); col = lay(col, light, 0.22 * here * smooth(0.75, 1.0, over) * np.exp(-((along / L - 0.5) / 0.25) ** 2))
                if j > thumb:                                          # the joint: a warm oval, two bowed creases on the back and one line inside
                    x = at @ np.cross(d, up); oval = np.exp(-(along / 0.0052) ** 2 - (x / 0.0058) ** 2) * k * smooth(0.1, 0.6, over); col = lay(col, warm, 0.40 * oval)
                    for off, power in ((-0.0024, 0.8), (0.0024, 0.8), (0.0, 0.45)):
                        bow = along - off * (1 - 0.55 * (x / 0.0065) ** 2); col = lay(col, line, 0.50 * bony * power * k * np.exp(-(bow / 0.00042) ** 2) * smooth(0.0068, 0.0035, np.abs(x)) * smooth(0.25, 0.6, over))
                    col = lay(col, light, 0.28 * np.exp(-(along / 0.0014) ** 2 - (x / 0.0032) ** 2) * k * smooth(0.5, 0.9, over)); col = lay(col, line, 0.22 * k * np.exp(-(along / 0.0006) ** 2) * smooth(0.3, 0.7, -over))
            d = unitv(q[3] - q[2]); up = unitv(back - d * (back @ d)); across = np.cross(d, up); L = np.linalg.norm(q[3] - q[2]); size = 1.12 if thumb else 0.86 if f == 5 else 1.0
            long, wide = 0.0056 * size * look.get("nail_long", 1.0), 0.0044 * size * look.get("nail_wide", 1.0); at = p - (q[3] - d * (long + 0.0012)); a, x = at @ d, at @ across; top = k * smooth(0.15, 0.40, n @ up)
            r = (np.abs(a / long) ** 2.6 + np.abs(x / wide) ** 2.6) ** (1 / 2.6); plate = smooth(1.04, 0.94, r) * top
            col = lay(col, line, 0.62 * np.exp(-((r - 1.05) / 0.10) ** 2) * top * smooth(long * 1.02, long * 0.5, a)); col = lay(col, nail_, 0.92 * plate)
            col = lay(col, np.minimum(1, nail_ * 1.16), 0.55 * plate * smooth(-0.62, -0.80, a / long)); col = lay(col, np.minimum(1, nail_ * 1.18), 0.60 * plate * smooth(0.80, 0.92, a / long))
            col = lay(col, np.array([1, 0.97, 0.94]), 0.30 * plate * np.exp(-((x + 0.25 * wide) / (0.16 * wide)) ** 2) * smooth(0.8, 0.3, np.abs(a / long)))
            if not thumb:
                knuckles.append(q[0]); over = smooth(0.2, 0.7, n @ -palm); e = np.linalg.norm(p - q[0], axis=1)
                col = lay(col, warm, 0.34 * over * np.exp(-(e / 0.010) ** 2) * (e < 0.03)); col = lay(col, light, 0.30 * over * bony * np.exp(-((p - q[0] + d * 0.001) ** 2 @ np.ones(3)) / 0.0105 ** 2))
                g = q[0] - wrist; t = np.clip((p - wrist) @ g / (g @ g), 0, 1.05); off = p - wrist - t[:, None] * g; x = off @ unitv(np.cross(g, palm)); on = over * smooth(0.25, 0.6, t) * smooth(1.04, 0.92, t) * bony
                col = lay(col, light, 0.17 * on * np.exp(-(x / 0.0019) ** 2)); col = lay(col, deep, 0.11 * on * np.exp(-((np.abs(x) - 0.0046) / 0.0020) ** 2))
        for a, b in zip(knuckles, knuckles[1:]):               # hollows between the knuckles, running into the gaps between the fingers
            m = (a + b) / 2 + (body.at(f"finger3-2.{s}") - body.at(f"finger3-1.{s}")) * 0.12; col = lay(col, deep, 0.36 * np.exp(-((p - m) ** 2).sum(1) / 0.0062 ** 2) * smooth(-0.2, 0.4, n @ -palm))
        im[w] = col
    return im


def unitv(v):
    return v / (np.linalg.norm(v) + 1e-12)
