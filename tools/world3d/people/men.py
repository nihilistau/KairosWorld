"""What the men's faces share: a skull of natural width, a calmer fit to the portrait for it, and a sheet to draw a face on.
kwpy -m people.men john    writes faces/john.json"""

from __future__ import annotations

import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import lsq_linear
from scipy.spatial.transform import Rotation

from . import base
from . import fit as F
from .paint import mix, noise, rgb, smooth
from .raster import normals, spread


def narrow(v, by, jaw=0.35):
    """The base head is broad: bring temples, cheekbones and the back of the skull in by `by` metres on each side, the
    jaw by the share `jaw` of that. Eyes, nose and mouth stay as they are, ears keep their shape."""
    L = F.landmarks(); eye, lip, out = v[L["eye-in.L"], 1], v[L["lip-low"], 1], v[L["eye-out.L"], 0]
    x = np.abs(v[:, 0]); k = np.interp(v[:, 1], [lip - 0.075, lip - 0.025, lip + 0.005, eye - 0.030, eye + 0.025, eye + 0.090], [0, jaw, jaw, 1, 1, 0.25])
    w = v.copy(); w[:, 0] -= np.sign(v[:, 0]) * by * k * smooth(out - 0.012, out + 0.036, x)
    return w


def refit(who, start, turn, reg=4.0, calm=1.5, leave=(), rounds=28, dist=1.6):
    """Like fit.fit, for a head whose turn (nod, turn: radians) is known better than the marks tell it: the painted outline counts
    in full, `leave` sliders stay untouched, sliders cost `reg`, and the last pushes are held back by `calm`, against lumps."""
    g = base.load(); tris = F.triangles(g["f"][g["groups"]["body"]]); L = F.landmarks(); G = F.Goal(who)
    names = [k for k in F.sliders() if k not in leave]; D = np.stack([F.sliders()[k] for k in names]); x = np.zeros(len(names)); v0 = start.copy()
    eyes = {s: np.unique(g["f"][g["groups"][f"helper-{s.lower()}-eye"]]) for s in "LR"}
    ears = np.zeros(len(v0), bool)
    for s in "lr":
        for q in ("scale-incr", "wing-incr"):
            ears[base.target(f"{s}-ear-{q}")[0]] = True
    head = np.zeros(len(v0), bool); head[np.unique(tris)] = True
    head &= ~ears & (v0[:, 1] > v0[L["lip-low"], 1] - 0.045) & (v0[:, 1] < v0[L["eye-in.L"], 1] + 0.01) & (v0[:, 2] > 0.0)
    pts = np.array([q for _, q, _ in G.points]); ids = [i for i, *_ in G.points]
    cam = {"turn": np.array([*turn, 0.0]), "pivot": v0[L["nose-base"]] * [0, 1, 0] + [0, 0.02, 0.02], "dist": dist, "f": 1000.0, "cx": pts[:, 0].mean(), "cy": pts[:, 1].mean()}
    cam["f"] = 1000 * np.ptp(pts[:, 1]) / np.ptp(F.shoot(v0[ids], cam)[:, 1])
    keep = np.array([reg * (1.7 if k[0] == "*" else 6.0 if k.startswith("head-scale") else 2.0 if k.startswith(("head", "mouth-trans-f", "mouth-trans-b", "chin-prog")) else 1.0) for k in names])

    def rows(v, outline=True):
        a, b, t, q, n, w = G.rows(v, cam, tris, head, 1e3, outline); return a, b, t, q, n, w          # 1e3: a far outline counts as much as a near one

    def residual(v, c, r, px):
        eye = [(F.shoot(v[eyes[s]].mean(0)[None], c)[0, :2] - q) * 0.5 / px for s, q in G.iris.items()]
        return np.concatenate([F._off(v, c, r) / px, np.ravel(eye), 0.35 * F._profile(v), (c["turn"][:2] - turn) * [300, 600]])
    for k in range(rounds):
        px = cam["f"] / dist / 1000; v = v0 + np.tensordot(x, D, 1); r = rows(v, k > 6); r0 = residual(v, cam, r, px); c0 = F._pack(cam)
        Jc = np.stack([(residual(v, F._unpack(c0 + h * np.eye(6)[j], cam), r, px) - r0) / h for j, h in enumerate((1e-4, 1e-4, 1e-4, 0.1, 0.1, 1.0))], 1)
        if k < 6:
            step = np.linalg.lstsq(Jc, -r0, rcond=None)[0]; cam = F._unpack(c0 + step.clip([-.2] * 3 + [-60] * 3, [.2] * 3 + [60] * 3), cam); continue
        Js = np.stack([(residual(v + d * 0.02, cam, r, px) - r0) / 0.02 for d in D], 1); m = len(names)
        A = np.concatenate([np.hstack([Js, Jc]), np.hstack([np.diag(keep), np.zeros((m, 6))])])
        lo = np.concatenate([-x, [-.05] * 3 + [-20] * 3]); hi = np.concatenate([1.0 - x + 1e-9, [.05] * 3 + [20] * 3])
        s = lsq_linear(A, np.concatenate([-r0, -x * keep]), (lo - 1e-9, hi), max_iter=60).x
        x = (x + 0.75 * s[:m]).clip(0, 1); cam = F._unpack(c0 + 0.75 * s[m:], cam)
    v = v0 + np.tensordot(x, D, 1); report = lambda v: "mean {:.2f} mm, worst {:.1f}".format(*(f(np.abs(F._off(v, cam, rows(v)) / px)) for f in (np.mean, np.max)))
    print(who, "sliders:", report(v), "turn", np.degrees(cam["turn"]).round(1))
    soft = lambda v: (lambda a, b, t, q, n, w: (a, b, t, q, n, w / calm))(*rows(v))
    bumps = F.push(v, cam, soft, px); v = F.warp(v, bumps); print(who, "pushed:", report(v), "profile", F._profile(v).round(1))
    return {k: round(float(a), 3) for k, a in zip(names, x) if a > 0.01}, cam, v, bumps


def curve(pts, n=80):
    """A drawn line as n even steps of a smooth curve."""
    pts = np.array(pts, float); t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    return PchipInterpolator(t / t[-1], pts)(np.linspace(0, 1, n))


# -- a face drawn over the plain one ------------------------------------------------------------------

GAIN = np.array([0.95, 0.87, 0.80])        # what the rooms' warm lamps leave of a colour: `seen` gives the colour to paint for the one to be seen


def seen(h):
    return np.minimum(1.0, rgb(h) / GAIN)


class Drawing:
    """A sheet of strokes laid over the portrait, in its pixels (enlarged `k` times): fills with soft edges, tapering
    lines, single hairs. Everything on it is drawn by hand here; `onto` carries it to the face's texture."""

    def __init__(self, box=(285, 225, 600, 575), k=5):
        self.x0, self.y0, x1, y1 = box; self.k = k; self.w, self.h = (x1 - self.x0) * k, (y1 - self.y0) * k
        self.c = np.zeros((self.h, self.w, 3), np.float32); self.a = np.zeros((self.h, self.w), np.float32)

    def _at(self, pts):
        return (np.asarray(pts, float) - [self.x0, self.y0]) * self.k

    def _lay(self, mask, box, colour):
        """Paint `colour` through a mask on part of the sheet."""
        c, a = self.c[box], self.a[box]; colour = np.asarray(colour)
        keep = a * (1 - mask); new = keep + mask; self.c[box] = (c * keep[..., None] + colour * mask[..., None]) / np.maximum(new, 1e-6)[..., None]; self.a[box] = new

    def _mask(self, draw, p, room, blur):
        lo = np.maximum(0, np.floor(p.min(0) - room)).astype(int); hi = np.minimum([self.w, self.h], np.ceil(p.max(0) + room)).astype(int)
        im = Image.new("L", tuple(np.maximum(1, hi - lo))); draw(ImageDraw.Draw(im), p - lo); m = np.asarray(im, np.float32) / 255
        return (gaussian_filter(m, blur) if blur > 0.3 else m), np.s_[lo[1]:hi[1], lo[0]:hi[0]]

    def fill(self, pts, colour, blur=2.0, power=1.0):
        """A rounded shape through the points."""
        q = np.asarray(pts, float); q = np.concatenate([q, q[:1]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1) ** 0.5)]
        p = self._at(CubicSpline(s, q, bc_type="periodic")(np.linspace(0, s[-1], 160))); b = blur * self.k * 0.6
        m, box = self._mask(lambda d, p: d.polygon([tuple(x) for x in p], fill=255), p, 3 * b + 3, b); self._lay(m * power, box, colour)

    def line(self, pts, colour, width, blur=0.5, power=1.0):
        """A stroke through the points; width: one number, tapering to both ends, or several along the line."""
        t = np.linspace(0, 1, 140); p = self._at(curve(pts, 140)); b = blur * self.k * 0.6
        w = width * np.sin(np.pi * np.clip(0.04 + 0.92 * t, 0, 1)) ** 0.7 if np.isscalar(width) else np.interp(t, np.linspace(0, 1, len(width)), width)
        n = np.gradient(p, axis=0); n = np.stack([-n[:, 1], n[:, 0]], 1) / np.linalg.norm(n, axis=1, keepdims=True); off = n * (w * self.k / 2)[:, None]
        m, box = self._mask(lambda d, q: d.polygon([tuple(x) for x in np.concatenate([q[:140], q[140:][::-1]])], fill=255), np.concatenate([p + off, p - off]), 3 * b + 3, b); self._lay(m * power, box, colour)

    def hairs(self, root, tip, colour, width=0.7, power=0.8, bend=0.1):
        """Single hairs from root to tip, thinning out; colour, width, power, bend: one or one each."""
        n = len(root); a, b = self._at(root), self._at(tip); width, power, bend = (np.broadcast_to(x, n) for x in (width, power, bend)); colour = np.broadcast_to(colour, (n, 3))
        t = np.linspace(0, 1, 7)[:, None]
        for i in range(n):
            d = b[i] - a[i]; off = np.array([-d[1], d[0]]) * bend[i]; p = a[i] + d * t + off * 4 * t * (1 - t)
            if (p < 4).any() or (p > [self.w - 4, self.h - 4]).any():
                continue
            w = width[i] * self.k / 2 * np.interp(t, [0, 0.25, 1], [0.55, 1, 0.12]); s = np.gradient(p, axis=0); s = np.stack([-s[:, 1], s[:, 0]], 1) / (np.linalg.norm(s, axis=1, keepdims=True) + 1e-9)
            q = np.concatenate([p + s * w, (p - s * w)[::-1]]); m, box = self._mask(lambda d, q: d.polygon([tuple(x) for x in q], fill=255), q, 3, 0.6); self._lay(m * power[i], box, colour[i])

    def band(self, top, low, n, colour, go, rng, long=(5, 9), width=0.7, power=(0.4, 0.9), rim=0.0, spread=0.12):
        """Hairs filling the band between two lines, both drawn the same way. go(t, s): their direction at a place along (0..1) and across (0 top .. 1 low)."""
        top, low = curve(top, 100), curve(low, 100); t = rng.uniform(0, 1, n); s = rng.beta(1.3, 1.3, n) * (1 + 2 * rim) - rim; i = (t * 99).astype(int)
        p = top[i] + (low[i] - top[i]) * s[:, None]; d = np.array([go(a, b) for a, b in zip(t, s)]) + rng.normal(0, spread, (n, 2)); d /= np.linalg.norm(d, axis=1, keepdims=True)
        L = rng.uniform(*long, n)[:, None]; edge = np.clip(np.minimum(s + 0.12, 1.12 - s) / 0.30, 0.25, 1) * np.clip(np.minimum(t + 0.02, 1.06 - t) / 0.20, 0.15, 1)          # thinner toward its edges and ends
        self.hairs(p - d * L * 0.4, p + d * L * 0.6, np.asarray(colour) * rng.uniform(0.75, 1.3, n)[:, None], width * rng.uniform(0.7, 1.2, n), rng.uniform(*power, n) * edge, rng.uniform(-0.08, 0.12, n))

    def onto(self, q, k=1.0):
        """Its colour and cover at places q (pixels of the portrait)."""
        at = [(q[..., 1] - self.y0) * self.k - 0.5, (q[..., 0] - self.x0) * self.k - 0.5]; get = lambda im: map_coordinates(im, at, order=1, mode="constant")
        a = get(self.a); return np.stack([get(self.c[..., i] * self.a) for i in range(3)], -1) / np.maximum(a, 1e-6)[..., None], a * k


def places(T, like):
    """Where the portrait shows every texel: q as painted, `sees` how squarely the painter looked at it; and the same for the place across the face."""
    v = like.drawn; n = normals(v, like.tris); R = Rotation.from_rotvec(like.camera["turn"]); px = F.shoot(v, like.camera)[:, :2]; see = R.apply(n)[:, 2]; m = F.mirror()
    put = lambda x, i: spread(T.c.tid, T.c.bary, T.c.tris, x.reshape(len(x), -1)[i]).astype(np.float32)
    return put(px, T.vert), put(see, T.vert)[..., 0], put(px, m[T.vert]), put(see, m[T.vert])[..., 0]


def main():
    from .make import person
    for who in sys.argv[1:]:
        P = person(who); face, cam, v, bumps = refit(who, P.BASE(base.macro(**P.BODY)), **P.FIT)
        cam = {k: np.round(c, 5).tolist() if not np.isscalar(c) else round(float(c), 4) for k, c in cam.items()}
        (F.FACES / f"{who}.json").write_text(json.dumps({"sliders": face, "camera": cam, "bumps": bumps}))


if __name__ == "__main__":
    main()
