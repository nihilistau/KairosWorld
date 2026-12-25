"""The outfits: knit tops, jeans, tees, open overshirts, boots and sneakers, chains, hoops, a watch.
Each piece comes back as a mesh part with its painted texture and one shape per pose."""

from __future__ import annotations

import copy
import hashlib
import pickle

import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

from .clothes import Hem, Measures, neck_line, opening
from .paint import Canvas, mix, noise, rgb, smooth
from .pose import few, four, part_of
from .raster import normals, spread, triangles
from .tailor import CACHE, Surface, hollow, rim, settle, thin, unwrap
from . import folds as F


class Dresser:
    """Drapes garments in every pose. Poses share one base shape (standing); the rest are kept as
    differences in the unbent body, so the skeleton can still move them."""

    def __init__(self, body, rig, clips, quick=False):
        self.b, self.rig = body, rig
        clips = {k: f for k, f in clips.items() if not hasattr(f, "drape")}      # those borrow another clip's folds
        self.poses = [k for k in clips if k == "stand" or not quick or (quick != True and k in quick)]
        self.solved = {k: rig.solve(getattr(f, "neutral", f)(0.0)) for k, f in clips.items()}      # a moving clip may name a calmer pose for its cloth
        self.soft_n = normals(body.soft, body.tris)

    def motion(self, pose, v, W, turn=None, frames=36):
        """Points carried from the modelled shape into a pose, frame by frame. turn: directions to turn along."""
        G1, p1 = self.solved[pose]; rig = self.rig; out, ns = [], []
        for s in np.linspace(0, 1, frames + 1)[1:]:
            k = s * s * (3 - 2 * s); G = [part_of(q, k) for q in G1]; pos = np.zeros_like(p1)
            for j, q in enumerate(rig.parent):
                pos[j] = pos[q] + G[q].apply(rig.head[j] - rig.head[q]) if q >= 0 else rig.head[j] * (1 - k) + p1[j] * k
            out.append(rig.skin(v, W, G, pos))
            if turn is not None:
                n = np.einsum("vb,bij,vj->vi", W, np.stack([q.as_matrix() for q in G]), turn); ns.append(n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9))
        return np.array(out), np.array(ns)

    def seen(self, part, pose, bone=None):
        """A finished part as it is drawn in a pose: points and normals. bone: seen from that bone, as if it had not moved."""
        dv, dn = part["morphs"].get("fit-" + pose, (0, 0)); G, pos = self.solved[pose]; W = part["weights"]
        v, n = self.rig.skin(part["v"] + dv, W, G, pos), self.rig.turn(part["n"] + dn, W, G)
        if bone:
            i = self.rig.i[bone]; v, n = G[i].inv().apply(v - pos[i]) + self.rig.head[i], G[i].inv().apply(n)
        return v, n

    def kept(self, v, n, W, pose, bone=None):
        """The other way: what to store so that it is drawn like that."""
        G, pos = self.solved[pose]
        if bone:
            i = self.rig.i[bone]; v, n = G[i].apply(v - self.rig.head[i]) + pos[i], G[i].apply(n)
        return self.rig.unskin(v, W, G, pos), self.rig.turn(n, W, G, back=True)

    def drape(self, g, name, hold, thick=0.006, **k):
        """Settle a fine garment in every pose. hold: 0..1 per point, how firmly it is tied to the body."""
        near = g.under(); used = np.unique(near); back = np.full(len(self.b.v), -1); back[used] = np.arange(len(used)); near = back[near]
        Wb = self.b.W[used]; bones = np.nonzero((g.W.max(0) > 0.02) | (Wb.max(0) > 0.02))[0]; out = {}
        same = [g.v.round(5), g.flat.round(5), g.W.round(3), self.b.soft[used].round(4), np.round(hold, 4), np.round(thick, 5), sorted((a, np.round(b, 4)) for a, b in k.items()), _VERSION]
        for pose in self.poses:
            G, pos = self.solved[pose]
            rest = {"lie": 0.012}.get(pose, 0.009) if pose in SEATS and g.arm.any() else 0.0        # tails would slide off onto the seat or the bed and sink in it
            sig = hashlib.sha1(pickle.dumps([same, np.array([G[i].as_quat() for i in bones]).round(4), pos[bones].round(4), rest])).hexdigest()[:16]
            f = CACHE / f"{name}-{pose}-{sig}.npy"
            if f.exists():
                out[pose] = np.load(f); continue
            B, N = self.motion(pose, self.b.soft[used], Wb, self.soft_n[used]); H, _ = self.motion(pose, g.v, g.W)
            tied = hold + rest
            x = settle(g.v, g.flat, g.tris, near, thick, tied, B, N, H, seat=SEATS.get(pose), **k)
            CACHE.mkdir(parents=True, exist_ok=True); np.save(f, x); out[pose] = x
        return out

    def tuck(self, g, draped, above=None, below=None, off=-0.003, soft=0.012, amount=1.0, poses=None, where=None):
        """Flatten a garment against the body where another one covers it: above or below a height, or `where` (0..1 per thread point) says. off: metres from the skin (None: as it was cut). poses: only in these."""
        b = self.b; first, _ = g.welds(); r = g.rest[first]; W = g.W[first]
        _, j = cKDTree(b.v).query(r); off = off if off is None or np.isscalar(off) else np.asarray(off)[first, None]; base = b.soft[j] + self.soft_n[j] * (0 if off is None else off)
        k = (where[first] if where is not None else smooth(above, above + max(soft, 0.02), r[:, 1]) if above is not None else smooth(below, below - soft, r[:, 1]))[:, None] * amount
        k[g.arm[first] > 0.5] = 0
        if where is not None:                          # as it was cut, only nearer: ribs and hems stay straight
            n = self.soft_n[j]; base = r + (0 if off is None else n * (off - ((r - b.soft[j]) * n).sum(1, keepdims=True)))
        return {pose: x * (1 - k) + self.rig.skin(base, W, *self.solved[pose]) * k if poses is None or pose in poses else x for pose, x in draped.items()}

    def beneath(self, g, draped, over, draped_over, gap=0.006):
        """Press a garment in wherever it would come through the one worn over it."""
        _, inv = over.welds(); t = inv[over.tris]
        out = {}
        for pose, x in draped.items():
            o = draped_over[pose]; d, j = cKDTree(o).query(x, k=5)
            n = normals(o, t)[j].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            high = ((x[:, None] - o[j]) * n[:, None]).sum(2).max(1)
            out[pose] = x - n * (np.maximum(0, high + gap) * smooth(0.032, 0.022, d[:, 0]))[:, None]
        return out

    def outside(self, g, draped, part, gap=0.007, reach=0.030):
        """Lift a garment off a finished part worn under it (a hem off the shaft of a boot), in every pose."""
        out = {}; c = np.array([np.abs(part["v"][part["v"][:, 1] > 0.10, k]).mean() if k == 0 else part["v"][part["v"][:, 1] > 0.10, k].mean() for k in (0, 1, 2)]); n0 = normals(part["v"], part["tris"])
        away = part["v"] - c * np.stack([np.sign(part["v"][:, 0]), *np.ones((2, len(n0)))], 1); away[:, 1] = 0; face = np.nonzero(((n0 * away).sum(1) > 0) & (part["v"][:, 1] > 0.06))[0]
        _, _, _, A = g.graph()
        for pose, x in draped.items():
            v, W = part["v"][face], part["weights"][face]; G = self.solved[pose]; v = self.rig.skin(v, W, *G); n = self.rig.turn(n0[face], W, G[0]); tree = cKDTree(v); x = x.copy()
            for _ in range(3):
                d, j = tree.query(x, k=6); w = 1 / (d + 0.003); w /= w.sum(1, keepdims=True); m = (n[j] * w[..., None]).sum(1); m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
                low = (((x[:, None] - v[j]) * n[j]).sum(2) * w).sum(1); push = m * (np.maximum(0, gap - low) * smooth(reach, reach * 0.6, d[:, 0]))[:, None]
                x += push
                for _ in range(3):
                    push = A @ push
                x += 0.5 * push
            out[pose] = x
        return out

    def finish(self, g, draped, want, panels, even=8, calm=1, stiff=None, keep=None, lines=(), over=None, **hk):
        """The garment as a mesh part of about `want` triangles: standing shape, hems, one shape per pose,
        laid flat in `panels` (a label per triangle centre), with the fine folds kept for its normal map.
        lines: its open edges, each brought to one clean curve (see Line). over: (garment, its drapes) worn on top, to stay under."""
        raw = {pose: self.rig.unskin(x, g.W, *self.solved[pose]) for pose, x in draped.items()}
        _, _, _, A = g.graph()
        for _ in range(calm):                          # still the ripple of single threads
            raw = {k: x + 0.5 * (A @ x - x) for k, x in raw.items()}
        for k in set(raw) & set(SEATS):                # sitting, cloth bunches: what the solver leaves crumpled is eased, the drawn folds stay
            for _ in range(5):
                raw[k] = raw[k] + 0.6 * (A @ raw[k] - raw[k]); raw[k] = raw[k] - 0.45 * (A @ raw[k] - raw[k])
            raw[k] = raw[k] + 0.5 * (A @ raw[k] - raw[k])
        for _ in range(0 if stiff is None else 14):     # and where it is sewn double (plackets) it lies flat
            raw = {k: x + 0.6 * stiff[:, None] * (A @ x - x) for k, x in raw.items()}
        if lines:                                       # judged as they are seen, in each pose
            [line.fit(g) for line in lines]; b = self.b
            for pose, x in raw.items():
                x = self.rig.skin(x, g.W, *self.solved[pose]); v = self.rig.skin(b.v, four(b.W), *self.solved[pose]); body = Surface(v, b.tris), v, normals(v, b.tris)
                for line in lines:
                    x = line.clean(x, body)
                if over:
                    x = self.beneath(g, {pose: x}, over[0], {pose: over[1][pose]}, gap=0.004)[pose]
                raw[pose] = self.rig.unskin(x, g.W, *self.solved[pose])
        fine = raw["stand"]; tris = thin(fine, g.tris, want, [raw[k] for k in ("sit", "lounge", "recline", "lie") if k in raw])
        if keep is not None:                            # what another garment always covers is left out
            tris = tris[keep(g.cut[tris].mean(1), g.arm[tris].mean(1))]
        label = panels(g, g.cut[tris].mean(1), g.arm[tris].mean(1))
        at, uv, tris = unwrap(g.cut, tris, label)
        light = copy.copy(g); light.tris, light.uv = tris, uv
        for k in ("v", "W", "rest", "cut", "arm"):
            setattr(light, k, getattr(g, k)[at])
        del light.flat
        h = Hem(light, even=even, **hk); low = {k: x[at][h.first] for k, x in raw.items()}
        G = self.solved["stand"]; at = self.rig.skin(fine, g.W, *G); n = normals(at, g.tris)          # shapes and normals are taken as they are seen, bent
        def shape(pose, x):
            v, n = h.shape(self.rig.skin(x, light.W[h.first], *self.solved[pose])); return (v, n), self.kept(v, n, h.W, pose)
        (pv, pn), (v0, n0) = shape("stand", low.pop("stand"))
        arm = light.arm[h.ends]; _, same = np.unique(v0.round(5), axis=0, return_inverse=True); same = same.ravel(); bent = normals(np.stack([np.bincount(same, x) / np.bincount(same) for x in v0.T], 1), same[h.tris])[same]
        k = (4 * arm * (1 - arm)).clip(0, 1) ** 0.5 * smooth(0.35, -0.25, bent[:, 1]); n0 = n0 + (bent - n0) * k[:, None]; n0 /= np.linalg.norm(n0, axis=1, keepdims=True) + 1e-9      # under the arm, shaded as when it is raised: only then is it seen
        part = {"v": v0, "n": n0, "uv": h.uv, "tris": h.tris, "weights": h.W, "rest": h.rest, "cut": light.cut[h.ends], "arm": light.arm[h.ends], "at": pv, "up": pn,
                "edge": h.src_of, "rim": len(uv) + np.arange(len(h.own)), "morphs": {}, "fine": (at, n, hollow(at, n))}
        for pose, x in low.items():
            v, n = shape(pose, x)[1]; part["morphs"]["fit-" + pose] = (v - v0, n - n0)
        return part


def evenly(a, p, closed):
    """Turn places along an edge (its order a, points p) into the share of its length passed, 0 to 2 pi."""
    o = np.argsort(a, kind="stable"); step = np.linalg.norm(np.diff(p[o], axis=0), axis=1); last = np.linalg.norm(p[o[0]] - p[o[-1]]) if closed else 0.0
    d = np.r_[0, np.cumsum(step)] / (step.sum() + last); out = np.zeros(len(a)); out[o] = d * 2 * np.pi - np.pi; return out


class Line:
    """An open edge of a garment that should run as one clean curve: a neckline, a cuff, a hem, a shirt front.
    pick(rest, arm): which edge points; order(rest): where they come along it (radians when closed); waves: how many bends it may keep;
    lie: it stays within so many metres of the bare skin; share(rest): 0..1, how much a point minds this line (another may own it)."""

    def __init__(self, pick, order, waves=5, closed=True, reach=0.030, lie=None, share=None):
        self.pick, self.order, self.waves, self.closed, self.reach, self.lie, self.share = pick, order, waves, closed, reach, lie, share

    def basis(self, a):
        k = np.arange(1, self.waves + 1)
        if self.closed:
            return np.concatenate([np.ones((len(a), 1)), np.cos(a[:, None] * k), np.sin(a[:, None] * k)], 1)
        return np.polynomial.legendre.legvander(2 * (a - self.lo) / (self.hi - self.lo) - 1, self.waves)

    def fit(self, g):
        e = np.unique(rim(g.tris)); e = e[self.pick(g.rest[e], g.arm[e])]; a = evenly(self.order(g.rest[e]), g.rest[e], self.closed); self.lo, self.hi = a.min(), a.max()
        o = np.sort(a); gap = np.gradient(np.r_[o[-1] - 2 * np.pi, o, o[0] + 2 * np.pi] if self.closed else o); w = np.sqrt(np.interp(a, o, gap[1:-1] if self.closed else gap).clip(1e-4, 0.3))
        B = self.basis(a); lam = 1e-4 * np.diag(np.r_[0, np.tile(np.arange(1, self.waves + 1), 2 if self.closed else 1)] ** 2.0) * len(a) * (w ** 2).mean()
        self.e, self.P = e, (B @ np.linalg.solve((B * w[:, None] ** 2).T @ B + lam, (B * w[:, None] ** 2).T))
        d, j = cKDTree(g.cut[e]).query(g.cut, k=6); near = np.nonzero(d[:, 0] < self.reach)[0]; w = np.exp(-(d[near] / 0.010) ** 2 + (d[near, :1] / 0.010) ** 2)
        w[d[near, 0] < 1e-6] = np.eye(6)[0]             # the edge itself lies on the curve, whatever pleats run into it
        own = np.minimum(g.arm[near] - g.arm[e][j[near, 0]], 0) > -0.6; near, w, j = near[own], w[own], j[near][own]
        self.inner = smooth(0, 0.010, d[near, 0])[:, None]
        self.near, self.j, self.w = near, j, w / w.sum(1, keepdims=True) * (smooth(self.reach, 0, d[near, 0]) * (self.share(g.rest[near]) if self.share else 1))[:, None]

    def clean(self, x, body):
        """The edge laid on its curve, the cloth beside it going along but never into the skin. body: (surface, points, normals)."""
        def above(q):
            k, w = body[0].nearest(q); n = body[0].carry(body[2], k, w); return n, ((q - body[0].carry(body[1], k, w)) * n).sum(1, keepdims=True)
        to = self.P @ x[self.e]
        for _ in range(3):                               # out of the skin, and no further off than it should be, as a whole
            n, h = above(to); to = self.P @ (to + n * (np.where(h > -0.03, h.clip(0.004, self.lie or 9), h) - h))
        move = to - x[self.e]; x = x.copy(); x[self.near] += (move[self.j] * self.w[..., None]).sum(1)
        n, h = above(x[self.near]); x[self.near] += n * ((0.0035 - h).clip(0, 0.02) * (h > -0.03)) * self.inner; return x


_VERSION = 11
SEATS = {"sit": (0.002, -0.30, 0.20), "sit2": (0.002, -0.30, 0.20), "lounge": (0.002, -0.30, 0.20), "recline": (0.002, -9, 9), "lie": (0.002, -9, 9)}      # height, from, to


def top_panels(g, p, arm):
    """Front, back, and two halves of each sleeve."""
    return np.where(arm > 0.5, 2 + 2 * (p[:, 0] > 0) + (np.abs(g.m.round_arm(p)) < np.pi / 2), p[:, 2] > g.m.shoulder[2])


def leg_panels(g, p, arm):
    a, _ = leg_round(g.body, p)
    return 2 * (p[:, 0] > 0) + ((a > -92) & (a < 92))


# -- painting --------------------------------------------------------------------------------------------


class Fabric(Canvas):
    """A texture that starts from the cloth's own folds: fold (tangent-space slopes) and deep (0..1, how hidden)."""

    def __init__(self, part, size, folds=1.0, shade=0.55, **extra):
        super().__init__(part["uv"], part["tris"], size, p=part["rest"], cut=part["cut"], n=part["up"], at=part["at"], arm=part["arm"], **extra)
        fine, fn, deep = part["fine"]; on = self.on; at, n = self.at[on], self.n[on]; n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
        d, j = cKDTree(fine).query(at, k=6, workers=2); w = np.exp(-(d / 0.005) ** 2) + 1e-6; w *= ((fn[j] * n[:, None]).sum(2) > 0.1) + 1e-6; w /= w.sum(1, keepdims=True)
        f = (fn[j] * w[..., None]).sum(1); f /= np.linalg.norm(f, axis=1, keepdims=True) + 1e-9
        self.h = np.zeros(on.shape, np.float32)          # folds drawn on top (folds.py), metres
        tu, tv = self._along(part); self.tu, self.tv = tu, tv
        tu, tv = tu[on], tv[on]; tu -= n * (tu * n).sum(1, keepdims=True); tu /= np.linalg.norm(tu, axis=1, keepdims=True) + 1e-9
        s = np.sign((np.cross(n, tu) * tv).sum(1, keepdims=True)); tv = np.cross(n, tu) * np.where(s == 0, 1, s)
        z = (f * n).sum(1).clip(0.25); self.fold = np.zeros((*on.shape, 2), np.float32)
        self.fold[on] = np.stack([(f * tu).sum(1) / z, -(f * tv).sum(1) / z], 1).clip(-1.6, 1.6) * folds
        self.deep = np.zeros(on.shape, np.float32); self.deep[on] = (deep[j] * w).sum(1); self.shade = shade

    def _along(self, part):
        """The directions in which u and v grow, for every texel."""
        v, uv, t = part["at"], part["uv"], part["tris"]; a, b = v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]; p, q = uv[t[:, 1]] - uv[t[:, 0]], uv[t[:, 2]] - uv[t[:, 0]]
        det = p[:, 0] * q[:, 1] - q[:, 0] * p[:, 1]; det = np.where(np.abs(det) < 1e-12, 1e-12, det)[:, None]
        du, dv = (a * q[:, 1:] - b * p[:, 1:]) / det, (b * p[:, :1] - a * q[:, :1]) / det; out = []
        for d in (du, dv):
            x = np.zeros_like(v); [np.add.at(x, t[:, k], d) for k in range(3)]; x /= np.linalg.norm(x, axis=1, keepdims=True) + 1e-9
            out.append(spread(self.tid, self.bary, t, x))
        return out

    def draw(self, sheet, blur=1.0):
        """Take the folds drawn on a sheet."""
        self.h = ndimage.gaussian_filter(self.fill(sheet.h), blur).astype(np.float32); return self

    def slope(self, h):
        """How steeply a height field (metres) climbs along u and v."""
        size = [ndimage.gaussian_filter(np.linalg.norm(np.gradient(self.fill(self.p), axis=a), axis=2), 6).clip(1e-5) for a in (1, 0)]
        return np.gradient(h, axis=1) / size[0], np.gradient(h, axis=0) / size[1]

    def light(self, gain=0.34, fine=0.35, at=(-0.35, 0.85, 0.30)):
        """What a painter adds: every fold lit from above and one side, its far side in shade, its foot darkest."""
        a, b = self.slope(self.h); f = self.fill(self.fold); at = np.array(at) / np.linalg.norm(at)
        up = (self.tu * at).sum(2), (self.tv * at).sum(2); s = -(a * up[0] + b * up[1]) + fine * (f[..., 0] * up[0] - f[..., 1] * up[1])
        low = np.minimum(0, self.h - ndimage.gaussian_filter(self.h, 14)) / 0.0016
        return 1 + gain * np.tanh(1.5 * s) + 0.13 * np.tanh(low)

    def image(self, col):
        """The colour, darker in the valleys and a touch lighter on the ridges."""
        k = 1 - self.shade * smooth(0.05, 0.45, self.deep) + 0.10 * self.shade * smooth(0.0, -0.10, self.deep)
        return super().image(col * (k * self.light())[..., None])

    def normal_map(self, height):
        flat = np.asarray(super().normal_map(self.fill(height) + self.h), np.float32) / 255 * 2 - 1
        s = self.fill(self.fold) + flat[..., :2] / flat[..., 2:].clip(0.2)
        n = np.concatenate([s, np.ones((*s.shape[:2], 1))], 2); n /= np.linalg.norm(n, axis=2, keepdims=True)
        return Image.fromarray(((n * 0.5 + 0.5) * 255 + 0.5).clip(0, 255).astype(np.uint8))


def girth(m, cut, arm):
    """Half width and half depth of a garment's torso by height, evened out: what its threads are counted round."""
    on = arm < 0.3; y, x, z = cut[on, 1], np.abs(cut[on, 0]), cut[on, 2]; c = m.b.at("spine02")[2]; Y = np.arange(y.min(), m.shoulder[1] - 0.03, 0.02)
    near = [np.abs(y - h) < 0.02 for h in Y]; f = lambda v: ndimage.gaussian_filter1d(np.array(v), 4, mode="nearest")
    return Y, f([x[k].max() for k in near]), f([np.ptp(z[k]) / 2 for k in near]), f([(z[k].max() + z[k].min()) / 2 for k in near])


def rounded(b, p, arm, r=0.08):
    """1 at the two foremost points of the chest, 0 from `r` metres off: knitwear rounds over them, never to a tip."""
    y = b.at("spine02")[1]; v = b.soft[np.unique(b.quads[b.region == "torso"])]; v = v[np.abs(v[:, 1] - y) < 0.12]; k = np.zeros(len(p))
    for g in (1, -1):
        q = v[(v[:, 0] * g > 0.03) & (v[:, 0] * g < 0.13)]; k = np.maximum(k, smooth(r, 0.4 * r, np.linalg.norm(p - q[q[:, 2].argmax()], axis=1)))
    return k * (arm < 0.5)


def armhole(m, p, out=0.0):
    """Metres outside the seam that joins the sleeve on, straight down from the shoulder's corner."""
    return np.abs(p[..., 0]) - (m.shoulder[0] + out + 0.12 * (p[..., 1] - m.shoulder[1]))


def stitches(across, up):
    """Stocking stitch: columns of little Vs. across, up: counted in stitches. Returns (height 0..1, how deep between the yarns 0..1)."""
    x = (across % 1.0) * 2 - 1; leg = (up + 0.72 * np.abs(x) ** 0.9) % 1.0; yarn = np.sqrt((1 - (2 * leg - 1) ** 2).clip(0, 1)); wall = np.sin(np.pi * np.abs(x)) ** 0.6
    h = yarn * (0.45 + 0.55 * wall); return h, smooth(0.55, 0.05, h)


def knit(b, part, colour, size=(1536, 1536), ribs=None, m=None, cuffs=True, tint=None, hem=None, neck=None, shade=0.6, folds=1.0, stitch=(0.0056, 0.0044), draw=None, relief=1.0):
    """Knitted cloth that runs straight down the body and sleeves, made of V stitches `stitch` metres (across, up); `ribs`: every so many
    columns one is let in, which gives soft upright ribs. draw(sheet): folds to add by hand."""
    m = m or Measures(b); c = Fabric(part, size, folds, shade, sl=m.sleeve(part["rest"])); p = c.cut; is_arm = c.arm > 0.5
    if draw:
        S = F.Sheet(c, m); draw(S); c.draw(S)
    Y, wide, depth, mid = girth(m, part["cut"], part["arm"]); y = p[..., 1]
    th = np.arctan2(p[..., 0] / np.interp(y, Y, wide), (p[..., 2] - np.interp(y, Y, mid)) / np.interp(y, Y, depth))
    x = np.arcsin((p[..., 0] / np.interp(y, Y, wide)).clip(-1, 1)); top = m.shoulder[1] - 0.09                 # over the chest the columns stay upright
    th = th + (np.where(np.abs(th) < np.pi / 2, x, np.sign(x) * np.pi - x) - th) * smooth(top - 0.08, top, y)
    ra = m.round_arm(p); around = 2 * np.pi * (wide.mean() + depth.mean()) / 2
    count = lambda gap, by=1: np.where(is_arm, ra / (2 * np.pi) * by * round(2 * np.pi * 0.046 / gap / by), th / (2 * np.pi) * by * round(around / gap / by))
    col = np.broadcast_to(rgb(colour), (*c.on.shape, 3)).copy(); n = ribs or 1
    grain = noise(p, 0.0022, 51, 2); soft = noise(p, 0.05, 52); fuzz = noise(p, 0.0009, 53, 1)
    col = col * (1 + 0.05 * grain + 0.05 * soft + 0.06 * fuzz)[..., None]
    q = count(stitch[0], n); v, deep = stitches(q, np.where(is_arm, -m.along(p), y) / stitch[1]); h = (0.00075 * v + 0.00010 * grain) * relief
    col = col * (1 + 0.10 * (v - 0.6) - 0.26 * deep * min(1, relief))[..., None]
    if ribs:
        gutter = smooth(0.72, 0.97, np.abs((q / n) % 1.0 * 2 - 1) ** (1 if n > 2 else 0.7)); crown = np.cos(np.pi * ((q / n) % 1.0 * 2 - 1))
        h += 0.0011 * (0.5 + 0.5 * crown) - 0.0006 * gutter; col = col * (1 + 0.035 * crown - 0.11 * gutter)[..., None]
    band = np.zeros(c.on.shape); joins = []
    if cuffs:
        band = np.maximum(band, is_arm * smooth(1.795, 1.805, c.sl)); joins.append(np.where(is_arm, (c.sl - 1.80) * 0.24, 9))
    if hem is not None:
        band = np.maximum(band, (1 - is_arm) * smooth(hem + 0.044, hem + 0.042, y)); joins.append(np.where(is_arm, 9, y - hem - 0.043))
    fine = np.sin(2 * np.pi * count(0.0046))
    flat = np.broadcast_to(rgb(colour), col.shape) * (1 + 0.06 * fuzz + 0.05 * soft)[..., None]
    col = mix(col, flat * (1.0 - 0.30 * smooth(0.1, -0.9, fine))[..., None], band); h = h * (1 - band) + band * (0.0004 + 0.0009 * fine)
    seam = armhole(m, p); joins.append(np.where((y > m.shoulder[1] - 0.11) & (np.abs(seam) < 0.02), seam, 9))
    if neck is not None:
        joins.append(np.where(is_arm, 9, c.fill(neck(c.p)) - 0.002))
    d = np.abs(np.stack(joins)).min(0); col = col * (1 - 0.22 * smooth(0.0022, 0.0003, d))[..., None]; h -= 0.0010 * smooth(0.004, 0.0, d)
    if tint:
        col = mix(col, rgb(tint), 0.10 * smooth(0.2, 1.0, soft))
    return c.image(col), c.normal_map(h)


def neckline(m, **line):
    """The clean curve of a crew neck (see Line)."""
    return Line(lambda p, arm: neck_line(m, p, **line) < 0.012, lambda p: neck_turn(m, p), waves=4, reach=0.045, lie=0.005)


def cuffs(m, at):
    """The two cuffs of a sleeve that ends `at` (see Measures.sleeve)."""
    return [Line(lambda p, arm, g=g: (arm > 0.5) & (p[:, 0] * g > 0) & (m.sleeve(p) > at - 0.15), m.round_arm, waves=3, reach=0.025) for g in (1, -1)]


def hem_middle(m):
    """A place (z) well inside the hips to look round a hem from; the cloth dips in behind."""
    return m.b.at("upperleg01.L")[2] + 0.035


def bottom(m, y, waves=4, reach=0.04, lie=0.013):
    """The hem of a closed top that ends at height y."""
    return Line(lambda p, arm: (arm < 0.5) & (p[:, 1] < y + 0.03), lambda p: np.arctan2(p[:, 0], p[:, 2] - hem_middle(m)), waves=waves, reach=reach, lie=lie)


def shirt_edges(m, hem, cuff, gap):
    """An open shirt's two fronts, its hem, its cuffs and the seam of its collar. gap(points): metres from the front edge."""
    near = lambda p: (np.abs(gap(p)) < np.where(p[:, 1] > hem + 0.012, 0.012, 0.004)) & (p[:, 2] > m.neck[2])       # down to the very corner
    return [Line(lambda p, arm: (arm < 0.5) & (p[:, 1] < hem + 0.02), lambda p: np.arctan2(p[:, 0], hem_middle(m) - p[:, 2]), waves=6, closed=False, reach=0.04)] + \
        [Line(lambda p, arm, g=g: (arm < 0.5) & near(p) & (p[:, 0] * g > 0), lambda p: p[:, 1], waves=5, closed=False, reach=0.03) for g in (1, -1)] + \
        [Line(lambda p, arm: (neck_line(m, p, 0.004) < 0.006) & (gap(p) > 0.015), lambda p: collar_turn(m, p), waves=8, closed=False, reach=0.03, lie=0.024, share=lambda p: smooth(0.004, 0.035, np.where(p[:, 2] > m.neck[2], gap(p), 9)))] + cuffs(m, cuff)


def trouser(m, waist, hem):
    """The ends of the legs and the top of the waistband."""
    turn = lambda p: np.radians(leg_round(m.b, p)[0])
    return [Line(lambda p, arm, g=g: (p[:, 1] < hem + 0.03) & (p[:, 0] * g > 0), turn, waves=3, reach=0.025) for g in (1, -1)] + \
        [Line(lambda p, arm: p[:, 1] > waist - 0.08, lambda p: np.arctan2(p[:, 0], p[:, 2] - m.b.at("spine05")[2]), waves=6, reach=0.02)]


def neck_turn(m, p):
    return np.arctan2(p[:, 0], p[:, 2] - m.neck[2] - 0.026)


def around(v, waves):
    """Points of closed rings (rings, points, 3) without their finest ripples."""
    f = np.fft.rfft(v, axis=1); f[:, waves + 1:] = 0; return np.fft.irfft(f, v.shape[1], axis=1)


def neckband(D, part, line, wide=0.020, proud=0.0030, n=120):
    """The ribbed band of a crew neck: its own strip, sewn to the garment's neck edge and lying on the skin, made
    afresh in every pose so that it never kinks. D: the Dresser; line: neck_line's drop and scoop."""
    b, rig = D.b, D.rig; m = Measures(b); on = np.unique(b.quads); ids = part["edge"]; ids = ids[neck_line(m, part["rest"][ids], **line) < 0.012]
    a = evenly(neck_turn(m, part["rest"][ids]), part["rest"][ids], True); at = np.linspace(-np.pi, np.pi, n, endpoint=False)
    M = np.exp(-(np.angle(np.exp(1j * (a - at[:, None]))) / 0.10) ** 2); M /= M.sum(1, keepdims=True)
    W = np.maximum(around((M @ part["weights"][ids])[None], 6)[0], 0); W = few(W); rows = 9; Wn = np.tile(W, (rows, 1))
    t = np.array([q for i in range(rows - 1) for j in range(n) for q in ((i * n + j, i * n + (j + 1) % n, (i + 1) * n + j), (i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))])

    def make(pose, v):
        G = D.solved[pose]; q = e = around((M @ rig.skin(v[ids], part["weights"][ids], *G))[None], 6)[0]; bv = rig.skin(b.v, four(b.W), *G); bn = normals(bv, b.tris); skin, tree, out = Surface(bv, b.tris), cKDTree(bv[on]), []
        for k in range(5):
            d, j = tree.query(q, k=16); w = 1 / (d + 0.004)[..., None]; w /= w.sum(1, keepdims=True); nn = around(((bn[on][j] * w).sum(1))[None], 6)[0]; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            lift = ((q - skin.carry(bv, *skin.nearest(q))) * nn).sum(1, keepdims=True)
            if k:
                q = q + nn * (proud * (1.10 - 0.25 * (k / 2 - 1) ** 2) - lift) * smooth(0, 1.4, np.array(float(k)))
            q = around(q[None], 7)[0]; out.append((q, nn)); up = np.cross(nn, np.roll(q, -1, 0) - np.roll(q, 1, 0)); up *= np.sign((up * (q.mean(0) + [0, 0.05, 0] - q)).sum()); up /= np.linalg.norm(up, axis=1, keepdims=True)
            q = q + up * wide / 4
        top, nn = out[-1]; e, n0 = out[0]
        x = [e - n0 * 0.0015 - up * 0.011, *(q + nn * 0.0006 * (k in (1, 2, 3)) for k, (q, nn) in enumerate(out)), top + up * 0.0012 - nn * 0.0012, top - nn * 0.0030 - up * 0.001, top - nn * 0.0036 - up * 0.008]
        x = np.concatenate(x); nn = normals(x, t); return D.kept(x, nn * np.sign((nn[2 * n:4 * n] * np.concatenate([out[1][1], out[2][1]])).sum()), Wn, pose)
    v0, n0 = make("stand", part["v"]); out = {"v": v0, "n": n0, "tris": t, "uv": sheet(v0.reshape(rows, n, 3)), "weights": Wn, "morphs": {}}
    for k, (dv, _) in part["morphs"].items():
        v, nn = make(k[4:], part["v"] + dv); out["morphs"][k] = (v - v0, nn - n0)
    return out


def ribbed(band, colour, n=120):
    """Colour a neckband per point: light ribs, dark between, its seam and inside in shadow."""
    from .hair import linear
    k = np.arange(len(band["v"])); row, at = k // n, k % n
    band["color"] = linear(colour) * np.where(at % 2 == 0, 1.06, 0.66)[:, None] * np.array([0.40, 0.62, 0.95, 1, 1, 1.05, 0.95, 0.5, 0.3])[row][:, None]
    return band


def tee(b, part, colour, neck, size=(1024, 1024), shade=0.6, draw=None):
    """Jersey: a fine even knit, single seams. draw(sheet): folds to add by hand."""
    m = Measures(b); c = Fabric(part, size, 1.0, shade); p = c.cut
    if draw:
        S = F.Sheet(c, m); draw(S); c.draw(S)
    col = np.broadcast_to(rgb(colour), (*c.on.shape, 3)) * (1 + 0.05 * noise(p, 0.002, 61, 2) + 0.05 * noise(p * [1, 0.4, 1], 0.05, 62))[..., None]
    d = np.abs(c.fill(neck(c.p)) - 0.002); col = col * (1 - 0.3 * smooth(0.0016, 0.0004, d))[..., None]
    return c.image(col), c.normal_map(0.0001 * noise(p, 0.0016, 63, 2) - 0.0006 * smooth(0.003, 0, d))


def leg_round(b, p):
    """Angle round the nearer leg: 0 in front, +90 on the outside, -90 inside."""
    q = p * np.where(p[..., :1] < 0, [-1, 1, 1], 1)
    a, k, f = (b.at(x + ".L") for x in ("upperleg02", "lowerleg01", "foot"))
    y = q[..., 1]; ax = np.stack([np.interp(y, [f[1], k[1], a[1]], [f[i], k[i], a[i]]) for i in (0, 2)], -1)
    return np.degrees(np.arctan2(q[..., 0] - ax[..., 0], q[..., 2] - ax[..., 1])), q


def denim(b, part, colour, waist, hem, size=(1536, 1536), fade=0.35, stitch=None, light="8fa3bd", shade=0.6, seed=3):
    """Jeans: twill, faded thighs, seams, fly, pockets, waistband and hems, drawn in place."""
    m = Measures(b); c = Fabric(part, size, shade=shade); p = c.p; S = F.Sheet(c, m); F.legs(S, seed, m.hip, m.knee, hem); c.draw(S)
    base_c = rgb(colour); st = rgb(stitch) if stitch else base_c * 1.35
    a, q = leg_round(b, p); y = p[..., 1]; k = m.k
    lean = 0.10 * p[..., 2]; top_d = waist - lean - y                      # metres below the top edge
    front = c.n[..., 2] > 0
    col = np.broadcast_to(base_c, (*c.on.shape, 3)).copy()
    slub = noise(c.cut * [1, 0.10, 1], 0.0013, 71, 2); wash = noise(p, 0.07, 72)
    col = col * (1 + 0.09 * slub + 0.06 * wash)[..., None]
    twill = np.sin((p[..., 0] + p[..., 2] + y) * 2 * np.pi / 0.0021)
    h = 0.00006 * twill + 0.00008 * slub
    worn = np.exp(-((a - 8) / 42) ** 2) * (np.exp(-((y - (m.hip + m.knee) / 2 - 0.03) / 0.12) ** 2) + 0.7 * np.exp(-((y - m.knee) / 0.06) ** 2))
    whisk = np.maximum(0, np.sin((y + np.abs(p[..., 0]) * 0.55) * 2 * np.pi / 0.030)) * np.exp(-((y - (m.hip + 0.0)) / 0.05) ** 2) * front * smooth(0.02, 0.05, q[..., 0])
    col = mix(col, rgb(light), fade * (worn * (0.8 + 0.3 * slub) + 0.35 * whisk).clip(0, 1))

    def seam(d, w=0.0011, off=0.0032, double=False):
        """A felled seam along d = 0 (metres): dark join, raised edge, one or two dashed stitch lines."""
        nonlocal col, h
        near = np.abs(d) < 0.02
        col = np.where(near[..., None], col * (1 - 0.45 * np.exp(-(d / w) ** 2))[..., None], col)
        col = np.where(near[..., None], mix(col, rgb(light), fade * 0.35 * np.exp(-((d - 0.0016) / 0.002) ** 2)), col)
        h += np.where(near, 0.0007 * smooth(-0.0005, 0.0012, d) * smooth(0.010, 0.006, d), 0)
        for o in (() if off is None else (off, off + 0.0055) if double else (off,)):
            dash = 0.5 + 0.5 * np.tanh(3 * np.sin((y + p[..., 0] * 0.9 + p[..., 2] * 0.7) * 2 * np.pi / 0.0036))
            line = np.exp(-((d - o) / 0.00055) ** 2) * dash
            col = mix(col, st, 0.75 * line)

    r = np.maximum(0.03, np.hypot(q[..., 0] - b.at("upperleg02.L")[0], p[..., 2]))
    seam(np.where(y < waist - 0.03, np.radians(a - 92) * 0.065, 9))
    seam(np.where((a < -30) & (y < m.hip - 0.08), np.radians(a + 96) * 0.055, 9))
    seam(top_d - 0.036)                                                       # waistband
    col = col * (1 - 0.10 * smooth(0.036, 0.034, top_d))[..., None]; h += 0.0010 * smooth(0.0365, 0.0350, top_d)
    seam(np.where(top_d < 0.03, 0.0045 - top_d, 9), off=0)
    # fly, front pockets
    fly = np.where(top_d < 0.165 * k, p[..., 0] - 0.034 * (1 - smooth(0.115 * k, 0.160 * k, top_d)), 9)
    seam(np.where(front & (top_d > 0.036), fly, 9), double=True)
    seam(np.where(front & (y < waist - 0.036) & (top_d < 0.22 * k), p[..., 0], 9), off=None)
    px, py = q[..., 0], top_d - 0.036
    pocket = np.hypot((px - 0.155 * k) / 1.15, py) - 0.072 * k
    seam(np.where(front & (py > 0) & (py < 0.09 * k) & (px > 0.05) & (a < 92), pocket, 9), double=True)
    # back pockets and yoke
    back = ~front
    bx, by = px - 0.075 * k, top_d - 0.095 * k
    box_d = np.maximum(np.abs(bx) - 0.062 * k + by * 0.05, np.maximum(-by, by - 0.125 * k - 0.10 * (0.062 * k - np.abs(bx))))
    seam(np.where(back & (np.abs(box_d) < 0.02), -box_d, 9), double=True)
    seam(np.where(back & (top_d < 0.12), top_d - 0.060 * k - 0.12 * (0.09 * k - px).clip(-0.05, 0.2), 9), double=True)
    # belt loops
    for x0 in (0.055 * k, 0.135 * k):
        for side in (front, back):
            d = np.abs(px - x0) - 0.0052
            on = side & (top_d < 0.042) & (d < 0.004)
            h += np.where(on, 0.0016 * smooth(0.0008, -0.0008, d), 0); col = np.where(on[..., None], col * (1 - 0.35 * np.exp(-(d / 0.0011) ** 2))[..., None], col)
    seam(np.where(y < hem + 0.03, y - hem - 0.014, 9), off=0)
    return c.image(col), c.normal_map(h)


BUTTON = 0.0165        # how far in from the edge buttons sit


def button_rows(m):
    """Heights of a shirt's buttons."""
    return m.neck[1] - np.arange(0.095, 0.50, 0.088) * m.k


def front_edges(m, part, v):
    """The two front edges of an open shirt, finely: {side: rows of (height as cut, point)}. v: the shirt's points."""
    out = {}; e = np.unique(part["edge"]); r, cut = part["rest"][e], part["cut"][e]; on = (r[:, 2] > m.neck[2]) & (np.abs(np.abs(r[:, 0]) - opening(m, r)) < 0.008)
    for g in (1, -1):
        k = e[on & (r[:, 0] * g > 0)]; k = k[np.argsort(part["cut"][k, 1])]; y = part["cut"][k, 1]; Y = np.arange(y[0], y[-1], 0.002)
        out[g] = np.column_stack([Y, *(np.interp(Y, y, v[k, i]) for i in range(3))])
    return out


def buttons(D, part, colour="6e6452", r=0.0056, h=0.0026):
    """A row of buttons down the wearer's right front edge, moving with the cloth in every pose."""
    m = Measures(D.b); T = part["tris"][(part["tris"] < part["rim"][0]).all(1)]; v = part["at"]; S = Surface(v, T); line = front_edges(m, part, v)[-1]; out = []
    for y in button_rows(m):
        q = np.array([np.interp(y, line[:, 0], line[:, i]) for i in (1, 2, 3)]) - [BUTTON, 0, 0]
        for _ in range(3):                      # that far in along the cloth
            k, w = S.nearest(q[None]); q = S.carry(v, k, w)[0]; d, j = cKDTree(line[:, 1:]).query(q); q = line[j, 1:] + (q - line[j, 1:]) * BUTTON / d
        j, w = T[k[0]], w[0][:, None]; mean = lambda x: (x[j] * w).sum(0); W = np.tile(four(mean(part["weights"])[None]), (6 * 14, 1)); z = None
        for pose in ["stand", *(k[4:] for k in part["morphs"])]:
            v, n = D.seen(part, pose); n = mean(n); q = disc(mean(v), n / np.linalg.norm(n), r, h); a, b = D.kept(q["v"], q["n"], W, pose)
            if z is None:
                z = {**q, "v": a, "n": b, "weights": W, "color": q.pop("tone")[:, None] * linear_of(colour), "morphs": {}}; z.pop("tone")
            else:
                z["morphs"]["fit-" + pose] = (a - z["v"], b - z["n"])
        v = part["at"]; out.append(z)
    return merge(out)


def stud(part, at, r, colour):
    """One button at the point of a garment nearest `at`."""
    j = np.linalg.norm(part["v"] - at, axis=1).argmin(); q = disc(part["v"][j], part["n"][j], r); q["color"] = q.pop("tone")[:, None] * linear_of(colour)
    q["weights"] = np.tile(part["weights"][j], (len(q["v"]), 1)); q["morphs"] = {k: (np.tile(dv[j], (len(q["v"]), 1)), 0 * q["v"]) for k, (dv, _) in part["morphs"].items()}
    return q


def linear_of(colour):
    from .hair import linear
    return linear(colour)


def shirt_cloth(b, part, colour, hem, cuff, size=(1536, 1536), pocket=True, drop=0.012, shade=0.6, draw=None, over=None):
    """A heavy cotton overshirt: placket and hem stitching, chest pocket, side pockets, yoke, cuffs. draw(sheet): folds to add by hand.
    over: the edge of the collar where it lies on the shirt (points as seen, standing), which throws a shadow."""
    m = Measures(b)
    c = Fabric(part, size, 1.15, shade, low=part["cut"][:, 1] * 0 + part["cut"][part["arm"] < 0.3, 1].min()); p = c.cut; is_arm = c.arm > 0.5
    c.a["gap"] = np.where((p[..., 2] > m.neck[2]) & ~is_arm, np.abs(p[..., 0]) - opening(m, p), 9.0).astype(np.float32)
    for g, line in front_edges(m, part, part["at"]).items():            # near the edges, as measured on the finished shirt
        on = c.on & (c.gap < 0.09) & (p[..., 0] * g > 0); c.a["gap"][on] = cKDTree(line[:, 1:]).query(c.at[on])[0]
    if draw:
        S = F.Sheet(c, m); draw(S); placket = is_arm + smooth(0.030, 0.045, c.gap); S.h = S.h * placket.clip(0, 1); c.draw(S)      # sewn double, the front edges stay flat
    col = np.broadcast_to(rgb(colour), (*c.on.shape, 3)).copy()
    slub = noise(p * [1, 0.2, 1], 0.003, 81, 2); wash = noise(p * [1, 0.45, 1], 0.045, 82)
    col = col * (1 + 0.07 * slub + 0.10 * wash)[..., None]
    h = 0.00007 * slub
    st = rgb(colour) * 1.4

    def line(d, w=0.0008, depth=0.0005, stitched=True):
        nonlocal col, h
        col = col * (1 - 0.40 * np.exp(-(d / w) ** 2))[..., None]; h = h - depth * np.exp(-(d / (w * 1.5)) ** 2)
        if stitched:
            dash = 0.5 + 0.5 * np.tanh(3 * np.sin((p[..., 0] + p[..., 1] + p[..., 2]) * 2 * np.pi / 0.0042))
            col = mix(col, st, 0.45 * np.exp(-((np.abs(d) - 0.0022) / 0.0005) ** 2) * dash)
    y = p[..., 1]; front = p[..., 2] > m.neck[2] + 0.01; body = ~is_arm
    band = front & body & (c.gap < 0.036); h += np.where(band, 0.0009 * smooth(0.0325, 0.0310, c.gap), 0)       # the placket, a layer thicker
    line(np.where(band, c.gap - 0.0315, 9), w=0.0011); line(np.where(band, c.gap - 0.005, 9)); col = col * (1 + 0.07 * band)[..., None]
    for y0 in button_rows(m):                   # buttonholes on their left, opposite the buttons
        slot = np.hypot(np.maximum(np.abs(y - y0) - 0.0065, 0), c.gap - BUTTON); on = band & (p[..., 0] > 0)
        col = col * (1 - np.where(on, 0.55 * smooth(0.0011, 0.0005, slot), 0) + np.where(on, 0.25 * np.exp(-((slot - 0.0018) / 0.0006) ** 2), 0))[..., None]
    line(np.where(body, y - c.fill(c.low) - 0.014, 9))
    line(np.where(body & ~front, y - m.shoulder[1] + 0.045, 9)); line(np.where(body & front, y - m.shoulder[1] - 0.012 - 0.10 * (np.abs(p[..., 0]) - 0.06), 9))
    if over is not None:
        near = c.on & body & (np.abs(p[..., 1] - m.shoulder[1]) < 0.16); d = np.full(c.on.shape, 9.0); d[near] = cKDTree(over).query(c.at[near])[0]
        col = col * (1 - 0.42 * smooth(0.013, 0.001, d))[..., None]
    s = armhole(m, p, drop); line(np.where((y > m.shoulder[1] - 0.12) & (np.abs(s) < 0.02), s, 9))
    line(np.where(body & (np.abs(p[..., 2] - m.shoulder[2]) < 0.02) & (y < m.shoulder[1] - 0.13), p[..., 2] - m.shoulder[2], 9))
    if pocket:                                  # a patch pocket with a flap, on their left
        x, yy = p[..., 0] - 0.108 * m.k, y - (m.shoulder[1] - 0.115 * m.k); on = front & body
        d = np.maximum(np.abs(x) - 0.056 * m.k, np.maximum(yy, -yy - 0.125 * m.k - 0.18 * (0.056 * m.k - np.abs(x)).clip(0, 1)))
        h += np.where(on, 0.0013 * smooth(0.0008, -0.0008, d), 0); line(np.where(on, d + 0.0005, 9), w=0.0013)
        flap = np.maximum(np.abs(x) - 0.057 * m.k, np.maximum(yy - 0.002, -yy - 0.036 * m.k - 0.28 * (0.057 * m.k - np.abs(x)).clip(0, 1)))
        h += np.where(on, 0.0015 * smooth(0.0008, -0.0008, flap), 0); line(np.where(on, flap, 9), w=0.0015)
        col = col * (1 - np.where(on, 0.30 * smooth(0.010, 0.0, flap) * (flap > 0) * (d < 0) + 0.16 * smooth(0.007, 0.0, d) * (d > 0) * (yy < 0.0), 0))[..., None]        # the shadow each layer throws
    a, b = np.array([0.182, 0.130]) * m.k + [0, m.hip], np.array([0.192, -0.005]) * m.k + [0, m.hip]; u = (b - a) / np.linalg.norm(b - a)      # a pocket at each side, where the hands go in (motion.pocket)
    q = np.stack([np.abs(p[..., 0]), y], -1) - a; along, out = q @ u, q @ np.array([-u[1], u[0]]); long = np.linalg.norm(b - a); on = front & body
    welt = np.maximum(np.abs(out + 0.007) - 0.007, np.abs(along - long / 2) - long / 2)
    h += np.where(on, 0.0014 * smooth(0.0008, -0.0008, welt), 0); line(np.where(on, welt, 9), w=0.0012)
    col = col * (1 - np.where(on & (along > 0) & (along < long), 0.45 * smooth(0.007, 0.0, out) * (out > 0), 0))[..., None]
    return c.image(col), c.normal_map(h)


def sheet(V, tile=0.06):
    """Texture places for a (rows, columns, 3) strip, measured along it, one repeat every `tile` metres."""
    x = np.r_[0, np.cumsum(np.linalg.norm(np.diff(V, axis=1), axis=2).mean(0))]; y = np.vstack([0 * V[:1, :, 0], np.cumsum(np.linalg.norm(np.diff(V, axis=0), axis=2), 0)])
    return np.stack([np.broadcast_to(x, y.shape), y], -1).reshape(-1, 2) / tile


def swatch(colour, n=256):
    """A repeating square of heavy cotton: colour and normal pictures."""
    r = np.random.default_rng(5); y, x = np.mgrid[:n, :n] / n * 2 * np.pi; f = lambda a, s: ndimage.gaussian_filter(r.normal(size=(n, n)), s, mode="wrap") * a
    h = np.sin(32 * x + 32 * y) * 0.5 + f(6, (1, 8)) + f(6, (8, 1)); h /= np.abs(h).max(); col = rgb(colour) * (1 + 0.12 * h + f(1.2, 14))[..., None]
    g = np.stack([-(np.roll(h, -1, 1) - np.roll(h, 1, 1)), np.roll(h, -1, 0) - np.roll(h, 1, 0), np.full((n, n), 2.2)], 2); g /= np.linalg.norm(g, axis=2, keepdims=True)
    return Image.fromarray((col.clip(0, 1) * 255).astype(np.uint8)), Image.fromarray(((g * 0.5 + 0.5) * 255).astype(np.uint8))


def edged(strip, n, rows):
    """Shade a sewn strip: a stitched line inside its edge, shadow under it. rows: brightness per row."""
    strip["color"] = np.repeat(np.array(rows), n)[:, None] * np.ones(3); return strip


def binding(D, part, bone, pick, order, rows, closed, n=44, relax=6, after=None):
    """Cloth sewn along an open edge (a collar, a turned-up cuff), made afresh in every pose, seen from `bone`. pick: which edge
    points, order: how they come along it, rows(points, body's points) -> the band's own lines, from the seam outward; after(points, garment's points): last touches."""
    rest = part["rest"]; ids = part["edge"]; ids = ids[pick(rest[ids])]; a = evenly(order(rest[ids]), rest[ids], closed)
    at = np.linspace(-np.pi, np.pi, n, endpoint=False) if closed else np.linspace(a.min(), a.max(), n); d = a - at[:, None]; d = np.angle(np.exp(1j * d)) if closed else d
    M = np.exp(-(d / (np.ptp(at) / min(n, len(ids)) * 0.9)) ** 2); M /= M.sum(1, keepdims=True)
    for _ in range(relax):
        M = 0.5 * M + 0.25 * (np.roll(M, 1, 0) + np.roll(M, -1, 0)) if closed else np.vstack([M[:1], 0.5 * M[1:-1] + 0.25 * (M[:-2] + M[2:]), M[-1:]])
    out, N = None, n if closed else n - 1
    for pose in ["stand", *(k[4:] for k in part["morphs"])]:
        i = D.rig.i[bone]; G = D.solved[pose]; body = G[0][i].inv().apply(D.rig.skin(D.b.v, D.b.W, *G) - G[1][i]) + D.rig.head[i]
        sv = D.seen(part, pose, bone)[0]; base = M @ sv[ids]; V = np.stack(rows(base, body)); m = len(V); v = V.reshape(-1, 3); v = after(v, sv) if after else v
        if out is None:
            t = np.array([q for i in range(m - 1) for j in range(N) for q in ((i * n + j, i * n + (j + 1) % n, (i + 1) * n + j), (i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j))])
            t = t[:, ::-1] if (normals(v, t)[n:-n] * (V[1:-1].reshape(-1, 3) - base.mean(0) + [0, 0.06, 0])).sum() < 0 else t; W = np.tile(few(M @ part["weights"][ids]), (m, 1))
        x, nn = D.kept(v, normals(v, t), W, pose, bone)
        if out is None:
            out = {"v": x, "n": nn, "tris": t, "uv": sheet(v.reshape(m, n, 3)), "weights": W, "morphs": {}}
        else:
            out["morphs"]["fit-" + pose] = (x - out["v"], nn - out["n"])
    return out


def collar_turn(m, p):
    """Angle round the neck, 0 behind."""
    return np.arctan2(p[:, 0], m.neck[2] + 0.022 - p[:, 2])


def collar(D, part, stand=0.033, fall=0.047, point=0.042, lift=0.0035, clear=0.0075):
    """A shirt collar: a stand that rises round the neck, `clear` metres off it, and a leaf folded over it, longer at the front points."""
    m = Measures(D.b); c = m.neck + [0, 0, 0.022]; used = np.unique(D.b.quads[np.isin(D.b.region, ["torso", "head"])]); used = used[(m.arm(D.b.W)[used] < 0.3) & (np.abs(D.b.v[used, 1] - m.neck[1]) < 0.11)]
    edge = lambda p: neck_line(m, p, 0.004) < 0.006
    back = lambda p: collar_turn(m, p)

    def even(x, k=8):
        """Without its small ripples along the collar."""
        B = np.cos(np.linspace(0, np.pi, len(x))[:, None] * np.arange(k + 1)); return B @ np.linalg.lstsq(B, x, rcond=None)[0]

    def rows(e, body):
        e = even(e); o = (e - c) * [1, 0, 1]; r = np.linalg.norm(o, axis=1); o /= r[:, None]; end = np.abs(np.linspace(-1, 1, len(e)))[:, None]; tip = smooth(0.55, 1.0, end)
        s = (stand * (1 - 0.30 * tip))[:, 0]; q = body[used] - c; far = np.linalg.norm(q[:, [0, 2]], axis=1); way = q[:, [0, 2]] / far[:, None]

        def neck(y):                          # how far out the neck is on that side at that height
            near = np.exp(-((way[None] - o[:, None, [0, 2]]) ** 2).sum(2) / 0.03 - ((body[used, 1][None] - y[:, None]) / 0.008) ** 2) + 1e-12; return (near * far).sum(1) / near.sum(1)
        at = [np.clip(neck(e[:, 1] + s * k) + clear + 0.0015 * (1 - k), r - 0.046 * k, r + 0.002) for k in (0.55, 1.0)]; half, full = (even((c * [1, 0, 1] + o * d[:, None]) + np.array([0, 1.0, 0]) * (e[:, 1] + s * k)[:, None]) for d, k in zip(at, (0.55, 1.0)))
        up = full - e; up /= np.linalg.norm(up, axis=1, keepdims=True)
        down = np.stack([0.50 * np.sign(o[:, 0]), -1.0 + 0 * o[:, 0], 0.30 + 0 * o[:, 0]], 1); down /= np.linalg.norm(down, axis=1, keepdims=True)
        leaf = (o * 0.34 - up * 0.94) * (1 - tip) + (down * 0.80 + o * 0.35) * tip; leaf /= np.linalg.norm(leaf, axis=1, keepdims=True)
        L = fall + point * tip
        r = [e - up * 0.004, half, full, full + o * 0.0028 + up * 0.0012, full + o * 0.0062 + leaf * L * 0.33 - up * 0.0005, full + o * 0.0072 + leaf * L * 0.68, full + o * 0.0075 + leaf * L]
        return r + [x - o * 0.0025 for x in r[:3:-1]]

    n = 60
    # the leaf lies on the shirt, never under it; its points are pressed down onto it
    outer = part["tris"][(part["tris"] < part["rim"][0]).all(1)]; row = np.arange(10 * n) // n; end = np.abs(np.tile(np.linspace(-1, 1, n), 10))
    free = (row >= 3) * smooth(2.5, 4.5, np.minimum(row, 9.5 - row + 3.0)); need = np.where(row > 6, lift - 0.0025, lift); press = (0.80 + 0.20 * smooth(0.55, 0.95, end)) * smooth(4, 6, np.minimum(row, 13.0 - row)) * 0.85

    def rest_on(v, sv):
        S = Surface(sv, outer); sn = normals(sv, outer); from_ = v
        for _ in range(4):
            k, w = S.nearest(v); at, nn = S.carry(sv, k, w), S.carry(sn, k, w); nn /= np.linalg.norm(nn, axis=1, keepdims=True) + 1e-9; h = ((v - at) * nn).sum(1); near = np.linalg.norm(v - at, axis=1) < 0.04
            move = (v - from_ + nn * ((np.maximum(0, need - h) + press * np.minimum(0, need + 0.002 - h)) * free * near)[:, None]).reshape(-1, n, 3)
            for _ in range(6):
                q = np.concatenate([move[:, :1], move, move[:, -1:]], 1); move = (q[:, :-2] + 2 * q[:, 1:-1] + q[:, 2:]) / 4
            v = from_ + move.reshape(-1, 3)
        return v
    return binding(D, part, "spine01", edge, back, rows, False, n=n, relax=8, after=rest_on)


def rolled(D, part, side, wide=0.034, thick=0.005):
    """A sleeve turned back on itself."""
    b = D.b; m = Measures(b); sg = 1 if side == "L" else -1
    e0, w0 = b.at(f"lowerarm01.{side}"), b.at(f"wrist.{side}"); d = (e0 - w0) / np.linalg.norm(e0 - w0)

    def rows(e, body):
        c = e.mean(0); o = e - c; o -= d * (o @ d)[:, None]; o /= np.linalg.norm(o, axis=1, keepdims=True)
        return [e - o * 0.004 + d * 0.006, e - o * 0.001 - d * 0.002, e + o * thick * 0.7 - d * 0.003, e + o * (thick + 0.001) + d * 0.004, e + o * (thick + 0.002) + d * wide * 0.5, e + o * thick + d * wide, e - o * 0.001 + d * (wide + 0.001)]
    return binding(D, part, f"lowerarm01.{side}", lambda p: (m.sleeve(p) > 1.05) & (p[:, 0] * sg > 0.2), m.round_arm, rows, True, n=26)


def sink(m, below, cuff, deep=0.009):
    """How far (m) to press in the skin that lies just under a collar (`below` its edge) or a cuff."""
    arm = m.arm(m.b.W) > 0.5
    return np.where(arm, 0.007 * smooth(cuff, cuff - 0.03, m.sleeve(m.b.v)), deep * smooth(-0.006, 0.006, below) * (m.b.v[:, 1] > m.hip + 0.2))


# -- small things ------------------------------------------------------------------------------------------


def wire(p, r, seg=6, closed=True, squash=1.0):
    """A thin tube along points."""
    n = len(p)
    t = (np.roll(p, -1, 0) - np.roll(p, 1, 0)) if closed else np.gradient(p, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True); c = p.mean(0)
    a = p - c; a -= t * (a * t).sum(1, keepdims=True); a /= np.linalg.norm(a, axis=1, keepdims=True) + 1e-9; b = np.cross(t, a)
    r = np.broadcast_to(r, (n,))
    w = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    d = a[:, None] * np.cos(w)[None, :, None] + b[:, None] * (np.sin(w) * squash)[None, :, None]
    v = (p[:, None] + d * r[:, None, None]).reshape(-1, 3); m = n if closed else n - 1
    tr = []
    for i in range(m):
        for j in range(seg):
            A, B = i * seg + j, i * seg + (j + 1) % seg; C, D = ((i + 1) % n) * seg + j, ((i + 1) % n) * seg + (j + 1) % seg
            tr += [(A, B, C), (B, D, C)]
    nn = (d / np.linalg.norm(d, axis=2, keepdims=True)).reshape(-1, 3); tr = np.array(tr)
    f = np.cross(v[tr[:, 1]] - v[tr[:, 0]], v[tr[:, 2]] - v[tr[:, 0]])
    if (f * nn[tr[:, 0]]).sum() < 0:
        tr = tr[:, ::-1]
    return v, nn, tr


def chain(b, drop, sag, r=0.0007, links=132, over=0.0016, beads=0.30):
    """A necklace lying on the skin: a loop round the neck, `drop` below its base and `sag` lower in front."""
    m = Measures(b); i = np.unique(b.quads); tree = cKDTree(b.v[i])
    a = np.linspace(0, 2 * np.pi, links, endpoint=False)
    front = np.maximum(0, np.cos(a)) ** 1.5
    p = np.stack([np.sin(a) * (0.058 + 0.012 * front), m.neck[1] + 0.030 - drop - sag * front - 0.030 * np.maximum(0, np.cos(a)), m.neck[2] - 0.004 + np.cos(a) * 0.062], 1)
    for _ in range(30):
        d, j = tree.query(p, k=4); w = 1 / (d + 1e-4); w /= w.sum(1, keepdims=True)
        c = (b.v[i][j] * w[..., None]).sum(1); n = (b.n[i][j] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)
        hgt = ((p - c) * n).sum(1); step = n * (over - hgt)[:, None]; step[:, 1] *= 0.15; p = p + step
        p = p * 0.7 + (np.roll(p, 1, 0) + np.roll(p, -1, 0)) * 0.15
    rr = r * (1 + beads * np.where(np.arange(links) % 2, 1, -1))
    v, n, t = wire(p, rr, seg=4)
    _, j = tree.query(v, k=6)
    return {"v": v, "n": n, "uv": np.zeros((len(v), 2)), "tris": t, "weights": b.W[i][j].mean(1)}


def hoop(b, side, size=0.0145, r=0.0012, turn=40):
    """An earring hanging from the lobe, turned (degrees) so that it reads as a ring from the front."""
    from .fit import landmarks
    p = b.v[landmarks()[f"lobe.{side}"]] + [0, 0.0035, 0.0]
    a = np.linspace(0, 2 * np.pi, 30, endpoint=False); out = 1 if side == "L" else -1; c = np.radians(turn)
    q = np.stack([out * (0.0015 + np.sin(a) * size * 0.92 * np.sin(c)), np.cos(a) * size - size + 0.002, np.sin(a) * size * 0.92 * np.cos(c)], 1)
    v, n, t = wire(q + p, r, seg=6)
    W = np.zeros((len(v), len(b.sk["names"]))); W[:, b.bone("head")] = 1
    return {"v": v, "n": n, "uv": np.zeros((len(v), 2)), "tris": t, "weights": W}


def watch(b, side="L", strap="4a2f22", case="8d7a5a", face="141a26"):
    """A leather-strap watch on the wrist."""
    from .hair import linear
    w, e = b.at(f"wrist.{side}"), b.at(f"lowerarm01.{side}")
    d = (w - e) / np.linalg.norm(w - e); c = w - d * 0.020
    i = np.unique(b.quads); v = b.v[i]; near = i[(np.abs((v - c) @ d) < 0.012) & (np.linalg.norm(v - c, axis=1) < 0.05)]
    from .pose import Rig
    f0, palm = Rig(b).hand[side]; up = -palm + d * (palm @ d); up /= np.linalg.norm(up); sd = np.cross(d, up)
    r = b.v[near] - c; ang = np.arctan2(r @ sd, r @ up); rad = np.hypot(r @ sd, r @ up)
    n = 32; a = np.linspace(-np.pi, np.pi, n, endpoint=False)
    R0 = np.array([rad[np.abs(np.angle(np.exp(1j * (ang - x)))) < 0.5].max() for x in a]) + 0.0012
    V, N, T, C = [], [], [], []
    rows = [(-0.0095, 0.0), (-0.0085, 0.0022), (0.0085, 0.0022), (0.0095, 0.0)]
    for o, h in rows:
        dirs = up * np.cos(a)[:, None] + sd * np.sin(a)[:, None]
        V.append(c + dirs * (R0 + h)[:, None] + d * o)
    for k in range(3):
        for j in range(n):
            A, B = k * n + j, k * n + (j + 1) % n; T += [(A, A + n, B), (B, A + n, B + n)]
    v = np.concatenate(V); T = np.array(T); nn = normals(v, T)
    if (nn * (v - c)).sum() < 0:
        T = T[:, ::-1]; nn = -nn
    cols = np.tile(linear(strap), (len(v), 1))
    top_ = c + up * (R0[n // 2] + 0.001)
    ring = np.linspace(0, 2 * np.pi, 28, endpoint=False)
    prof = [(0.0172, 0.000, case), (0.0180, 0.004, case), (0.0165, 0.0072, case), (0.0150, 0.0066, face), (0.0001, 0.0066, face)]
    cv = np.concatenate([top_ + (d * np.cos(ring)[:, None] + sd * np.sin(ring)[:, None]) * r_ + up * h for r_, h, _ in prof]); cc = np.concatenate([np.tile(linear(x), (28, 1)) for *_, x in prof])
    ct = np.array([x for k in range(4) for j in range(28) for x in ((k * 28 + j, k * 28 + (j + 1) % 28, (k + 1) * 28 + j), (k * 28 + (j + 1) % 28, (k + 1) * 28 + (j + 1) % 28, (k + 1) * 28 + j))])
    cn = normals(cv, ct)
    if (cn * up).sum() < 0:
        ct = ct[:, ::-1]; cn = -cn
    v = np.concatenate([v, cv]); T = np.concatenate([T, ct + 4 * n]); nn = np.concatenate([nn, cn]); cols = np.concatenate([cols, cc])
    W = np.zeros((len(v), len(b.sk["names"]))); W[:, b.bone(f"lowerarm02.{side}")] = 0.5; W[:, b.bone(f"wrist.{side}")] = 0.5
    return {"v": v, "n": nn, "uv": np.zeros((len(v), 2)), "tris": T, "weights": W, "color": cols}


def disc(at, n, r=0.0055, h=0.0025, seg=14):
    """A button lying on cloth: raised rim, hollow middle, four holes hinted at in the tone."""
    x = np.cross([0, 1, 0], n); x /= np.linalg.norm(x); y = np.cross(n, x); a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    rows = [(r, 0, 0.35), (r, h * 0.7, 0.8), (r * 0.82, h, 1.25), (r * 0.62, h * 0.72, 0.75), (r * 0.30, h * 0.72, 0.45), (0.0001, h * 0.72, 0.9)]
    v = np.concatenate([at + (x * np.cos(a)[:, None] + y * np.sin(a)[:, None]) * rr + n * hh for rr, hh, _ in rows]); m = len(rows)
    t = np.array([q for k in range(m - 1) for i in range(seg) for q in ((k * seg + i, k * seg + (i + 1) % seg, (k + 1) * seg + i), (k * seg + (i + 1) % seg, (k + 1) * seg + (i + 1) % seg, (k + 1) * seg + i))])
    return {"v": v, "n": normals(v, t), "uv": np.zeros((len(v), 2)), "tris": t, "tone": np.repeat([c for *_, c in rows], seg)}


def merge(parts):
    """Join parts that share a material."""
    keys = ("v", "n", "uv", "weights") + (("color",) if all("color" in p for p in parts) else ())
    out = {k: np.concatenate([p[k] for p in parts]) for k in keys}
    n = np.cumsum([0] + [len(p["v"]) for p in parts[:-1]]); out["tris"] = np.concatenate([p["tris"] + k for p, k in zip(parts, n)])
    names = {m for p in parts for m in p.get("morphs", {})}
    if names:
        out["morphs"] = {m: tuple(np.concatenate([p.get("morphs", {}).get(m, (np.zeros_like(p["v"]),) * 2)[i] for p in parts]) for i in (0, 1)) for m in sorted(names)}
    return out
