"""What every head of hair is made of: the strand texture, the scalp it grows from (Head, hairline,
roots), and Locks, which turns paths into strips with cut-out strand edges. `trace` carries a line drawn
over the portrait into depth; `lay` rests long hair on the clothes. Long hair is in tresses.py, short in crop.py."""

from __future__ import annotations

import numpy as np
from PIL import Image
from scipy.interpolate import splev, splprep
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from . import base
from .paint import rgb, smooth
from .raster import normals

COLS = 8          # strand patterns side by side in the texture


def strands(size=(2048, 1024), seed=2, contrast=1.0, fine=1.0):
    """The strand texture: COLS patterns, runs from root (top) to tip (bottom). 0-3 full locks, 4-5 locks that
    part into strands, 6 a few thin ones, 7 solid, for single hairs (their shape is all geometry). Every lock is one
    stroke of a brush: its hairs run side by side, then close toward an off-centre point and end one by one.
    Grey, light on the back of a bundle and dark between: each lock brings its own colour."""
    w, h = size; k = 2; cw, H = w * k // COLS, h * k; r = np.random.default_rng(seed); t = np.linspace(0, 1, H)[:, None]; x = np.linspace(-1.06, 1.06, cw)[None]
    def across(n, s, drift):                                    # a random profile of n hairs, sliding a little on the way down
        v = r.uniform(-1, 1, (2, int(n * 1.4) + 4)); at = (s / 1.4 * 0.5 + 0.5) * (v.shape[1] - 1); m = smooth(0.2, 0.8, t + 0.15 * np.sin(s * 3 + drift))
        a, b = (np.interp(at.ravel(), np.arange(v.shape[1]), q).reshape(at.shape) for q in v); return a * (1 - m) + b * m
    tone, alpha = np.zeros((H, w * k), np.float32), np.zeros((H, w * k), np.float32)
    for c in range(COLS):
        if c == 7:
            tone[:, c * cw:] = 0.72; alpha[:, c * cw:] = 1; continue
        thin = c >= 6; ph = r.uniform(0, 6.28); tip = r.uniform(-0.45, 0.45)
        close = 1 - 0.94 * smooth(0.40, 1.02, t) ** 1.25; mid = tip * smooth(0.35, 1.0, t) + 0.06 * np.sin(t * 5 + ph) * (1 - close * 0.3)
        s = (x - mid) / close; e = np.abs(s)
        hairs = 26 if thin else 46; ends = r.uniform(0.80, 1.0, hairs * 2 + 2) - 0.10 * np.abs(np.linspace(-1, 1, hairs * 2 + 2)); starts = 0.02 * r.random(hairs * 2 + 2) ** 2
        n = np.clip((s * 0.5 + 0.5) * hairs * 2, 0, hairs * 2 + 1); ni = n.astype(int)
        px = 2.12 / cw / close                                   # one texel, measured in s
        side = 0.93 + 0.07 * across(16, s, ph) - 0.10 * smooth(0.5, 1, t)
        a = np.clip((side - e) / px * 0.5 + 0.5, 0, 1) * np.clip((ends[ni] - t) / 0.03, 0, 1) * np.clip((t - starts[ni]) / 0.01 + 0.2, 0, 1)
        if c >= 4:                                               # strands that let the background through, more toward the tip
            gap = across(9 if not thin else 13, s, ph + 1) + 0.35 * across(40, s, ph + 2); lim = (np.interp(t, [0, 0.25, 0.7, 1], [1.4, 0.75, 0.25, 0.15]) if not thin else np.interp(t, [0, 0.15, 1], [0.1, -0.25, -0.35]))
            a = a * np.clip((lim - gap) / (px * 9) + 0.5, 0, 1)
        fur = 0.40 * across(7, s, ph + 3) + 0.34 * across(22, s, ph + 4) + 0.26 * across(int(75 * fine), s, ph + 5) + 0.18 * across(int(150 * fine), s, ph + 6)
        g = 0.62 + 0.20 * (1 - 2.0 * np.clip(e, 0, 1) ** 2.2) + 0.52 * contrast * fur
        tone[:, c * cw:(c + 1) * cw] = g; alpha[:, c * cw:(c + 1) * cw] = a
    shrink = lambda q: q.reshape(h, k, w, k).mean((1, 3))
    a = shrink(alpha); col = shrink(tone); g = col.clip(0.14, 1.0)
    out = np.zeros((h, w, 4), np.uint8); out[..., :3] = (g[..., None] * 255).astype(np.uint8); out[..., 3] = (a * 255).astype(np.uint8)
    ridge = gaussian_filter(col, (8, 1.6)) * 2.2 + gaussian_filter(col, (14, 7)) * 8; dx = np.gradient(ridge, axis=1)
    nm = np.stack([-dx, 0 * dx, np.ones_like(dx)], 2); nm /= np.linalg.norm(nm, axis=2, keepdims=True)
    nm = Image.fromarray(((nm * 0.5 + 0.5) * 255).astype(np.uint8)).resize((w // 2, h // 2), Image.LANCZOS)
    return Image.fromarray(out), nm


class Head:
    """What hair needs to know about the body: how far a point is from the skin, and which way is out."""

    def __init__(self, body, clearance=0.012):
        self.body = body
        keep = np.isin(body.region, ["head", "torso"]); i = np.unique(body.quads[keep])
        i = i[body.v[i, 1] > body.at("spine03")[1]]
        self.v = body.v[i]; self.n = body.n[i]; self.tree = cKDTree(self.v); self.i = i
        self.eye = (body.at("eye.L") + body.at("eye.R")) / 2
        sk = body.v[np.unique(body.quads[body.region == "head"])]
        self.top = sk[:, 1].max(); self.mid = np.array([0, self.eye[1] + 0.03, (sk[:, 2].max() + sk[:, 2].min()) / 2 - 0.008])
        self.clear = clearance; self.ears = {}
        for s in "LR":                                          # what a jug-ear slider moves is the ear that stands off the skull
            j, d = base.target(s.lower() + "-ear-wing-incr"); d = np.linalg.norm(d, axis=1); self.ears[s] = body.v[j[d > 0.15 * d.max()]]

    def lift(self, p):
        """Height above the skin (negative inside) and the outward direction, smoothed over neighbours."""
        d, j = self.tree.query(p, k=6)
        w = 1 / (d + 1e-3); w /= w.sum(1, keepdims=True)
        n = (self.n[j] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True)
        return ((p - (self.v[j] * w[..., None]).sum(1)) * n).sum(1), n

    def angle(self, p):
        """Round the head: 0 in front, +90 at the person's left ear, 180 at the back (degrees)."""
        q = p - self.mid
        return np.degrees(np.arctan2(q[..., 0], q[..., 2]))


def trace(head, pts, height=0.012, crop=(0, 0, 1)):
    """Carry a line drawn over the portrait into depth: each point goes where the painter's line of
    sight passes `height` above the skin (or closest to it, beyond the outline). `height` may be a
    list along the line. crop = (x0, y0, k): the points were read off a crop enlarged k times."""
    b = head.body; cam = b.camera
    x0, y0, k = crop
    q = np.array(pts, float) / k + [x0, y0]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    n = max(8, len(q) * 3); u = np.linspace(0, s[-1], n)
    tck, _ = splprep(q.T, u=s, s=0, k=min(3, len(q) - 1)); q = np.array(splev(u, tck)).T
    h = np.interp(u, np.linspace(0, s[-1], np.size(height)), np.atleast_1d(height)) if np.size(height) > 1 else np.full(n, float(height))
    R = Rotation.from_rotvec(cam["turn"]).inv()
    d = R.apply(np.column_stack([(q[:, 0] - cam["cx"]) / cam["f"], -(q[:, 1] - cam["cy"]) / cam["f"], -np.ones(n)]))
    eye = R.apply([0, 0, float(cam["dist"])]) + cam["pivot"]
    ts = np.linspace(float(cam["dist"]) - 0.17, float(cam["dist"]) + 0.16, 140)
    P = b.onto_head(eye + d[:, None] * ts[None, :, None])
    lift = np.stack([head.lift(P[i])[0] for i in range(n)])
    hit = lift < h[:, None]
    j = np.where(hit.any(1), hit.argmax(1), np.abs(lift - h[:, None]).argmin(1)).astype(float)
    for _ in range(4):
        j[1:-1] = (j[:-2] + 2 * j[1:-1] + j[2:]) / 4
    t = np.interp(j, np.arange(len(ts)), ts)
    p = b.onto_head(eye + d * t[:, None])
    down = R.apply([0, -1.0, 0]); y0 = head.eye[1] - 0.03                  # the painter's head leans, the hair below it hangs straight
    p[:, 0] += np.maximum(0, y0 - p[:, 1]) * down[0] / down[1]
    return p


def hairline(head, p, line):
    """How far (m) a point on the scalp is above the hairline. `line`: [(angle, mm above the eyes)]."""
    a = np.abs(head.angle(p)); ang, up = zip(*line)
    return p[..., 1] - head.eye[1] - np.interp(a, ang, up) / 1000


def roots(head, line, gap, seed=0):
    """Evenly scattered points on the scalp inside the hairline, `gap` metres apart."""
    b = head.body; r = np.random.default_rng(seed)
    f = b.quads[b.region == "head"]; c = b.v[f].mean(1)
    f = f[hairline(head, c, line) > -0.004]
    t = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
    A = np.linalg.norm(np.cross(b.v[t[:, 1]] - b.v[t[:, 0]], b.v[t[:, 2]] - b.v[t[:, 0]]), axis=1)
    k = r.choice(len(t), 9000, p=A / A.sum()); x = r.dirichlet((1, 1, 1), 9000)
    p = (b.v[t[k]] * x[..., None]).sum(1); p = p[hairline(head, p, line) > 0]
    keep = []
    for q in p:
        if not keep or np.min(np.linalg.norm(np.array(keep) - q, axis=1)) > gap:
            keep.append(q)
    return np.array(keep)


def resample(p, n, at=None):
    """n even steps along a line (or steps at the shares given); with `at`, values p given at that line's points instead."""
    f = np.linspace(0, 1, n) if np.isscalar(n) else np.asarray(n)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p if at is None else at, axis=0), axis=1))]
    if at is not None:
        return np.stack([np.interp(f * s[-1], s, p[:, i]) for i in range(3)], 1), s[-1]
    t = f * s[-1]
    if len(p) > 3:
        tck, _ = splprep(p.T, u=s / s[-1], s=len(p) * 2e-6, k=3)
        return np.array(splev(t / s[-1], tck)).T, s[-1]
    return np.stack([np.interp(t, s, p[:, i]) for i in range(3)], 1), s[-1]


class Locks:
    """Collects strips and turns them into one mesh."""

    def __init__(self, head):
        self.head = head; self.v = []; self.n = []; self.uv = []; self.c = []; self.t = []; self.s = []; self.count = 0

    def add(self, path, width, colour, pattern=0, segments=16, bulge=0.20, tip=0.35, root=0.45, dark=0.0, turn=0.0, across=1, out=None, round=0.45, begin=0.0, steps=None):
        """One lock. width in metres at its fullest; colour linear, (3,) or one per point; begin: how much of
        the pattern's thin start to skip; steps: where along it (0..1) to put the corners, instead of evenly."""
        u = np.linspace(0, 1, segments + 1) if steps is None else np.asarray(steps); segments = len(u) - 1; p, L = resample(path, u)
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
        if out is None:
            _, out = self.head.lift(p)
            o2 = p - self.head.mid; o2[:, 1] *= 0.3; o2 /= np.linalg.norm(o2, axis=1, keepdims=True)
            out = out * 0.5 + o2 * 0.5
        else:
            out, _ = resample(np.asarray(out, float), u, at=path)
        for _ in range(3):
            out[1:-1] = (out[:-2] + out[1:-1] * 2 + out[2:]) / 4
        side = np.cross(t, out); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
        out = np.cross(side, t)
        if turn:
            a = turn * (0.3 + 0.7 * u)[:, None]
            side, out = side * np.cos(a) + out * np.sin(a), out * np.cos(a) - side * np.sin(a)
        w = width * np.interp(u, [0, 0.15, 0.55, 1], [root, 1, 0.95, tip]) / 2
        x = np.linspace(-1, 1, across + 1)
        col = np.broadcast_to(np.asarray(colour, float), (len(p), 3)) * (1 - dark)
        base = self.count
        V = p[:, None] + side[:, None] * (w[:, None] * x)[..., None] + out[:, None] * ((1 - x ** 2) * w[:, None] * 2 * bulge)[..., None]
        away = p - self.head.mid; away[:, 1] = np.where(away[:, 1] > 0, away[:, 1], away[:, 1] * 0.12); away /= np.linalg.norm(away, axis=1, keepdims=True)
        N = (out * 0.45 + away * 0.55)[:, None] + side[:, None] * (x * round)[None, :, None]
        N /= np.linalg.norm(N, axis=2, keepdims=True)
        m = across + 1
        self.v.append(V.reshape(-1, 3)); self.n.append(N.reshape(-1, 3))
        pat = pattern % COLS
        self.uv.append(np.stack(np.broadcast_arrays((pat + 0.5 + x * 0.47)[None] / COLS, (begin + u * (0.995 - begin))[:, None]), 2).reshape(-1, 2))
        self.c.append(np.repeat(col, m, 0)); self.s.append(np.repeat(u, m))
        a = np.arange(segments)[:, None] * m + np.arange(across)[None] + base
        a = a.ravel()
        self.t.append(np.concatenate([np.stack([a, a + 1, a + m], 1), np.stack([a + 1, a + m + 1, a + m], 1)]))
        self.count += len(p) * m

    def part(self):
        """The mesh. Hair rides the head; what hangs below the chin follows the neck and shoulders."""
        b = self.head.body
        v = np.concatenate(self.v)
        W = np.zeros((len(v), len(b.sk["names"]))); W[:, b.bone("head")] = 1
        d, j = self.head.tree.query(v, k=8)
        near = b.W[self.head.i[j]].mean(1)
        for s in "LR":       # arms swing under the hair, not with it
            for a in ("upperarm01", "upperarm02", "lowerarm01"):
                near[:, b.bone("clavicle." + s)] += near[:, b.bone(f"{a}.{s}")]; near[:, b.bone(f"{a}.{s}")] = 0
        lo, hi = self.head.eye[1] - 0.27, self.head.eye[1] - 0.09
        k = smooth(hi, lo, v[:, 1])[:, None] * 0.85
        W = W * (1 - k) + near * k
        return {"v": v, "n": np.concatenate(self.n), "uv": np.concatenate(self.uv), "color": np.concatenate(self.c), "tris": np.concatenate(self.t), "weights": W, "lock": np.repeat(np.arange(len(self.v)), [len(x) for x in self.v])}


def lay(hair, clothes, under, rig, solved, clear=(0.004, 0.014)):
    """Let long hair lie on the clothes in every pose, instead of passing through them: the standing
    shape changes for good, the other poses get their own `fit-<pose>` shape. Round the neckline it
    passes over the edge, never down inside. under: what else it may not enter (neckband, bare skin). A strip that
    still goes in ends there, in a point."""
    lock, W = hair["lock"], hair["weights"]; rows = len(lock) // 2       # two vertices across each lock
    gap = np.random.default_rng(3).uniform(*clear, lock.max() + 1)[lock[::2]]
    same = lock[::2][1:] == lock[::2][:-1]
    fits = {}
    neck = [g["rim"][np.linalg.norm(g["rest"][g["rim"]] - rig.p("neck01"), axis=1) < 0.16] for g in clothes]
    for pose, (G, pos) in solved.items():
        c = [(g["v"] + (g["morphs"]["fit-" + pose][0] if "fit-" + pose in (g.get("morphs") or {}) else 0), g) for g in [*clothes, *under]]
        cv = np.concatenate([rig.skin(v, g["weights"], G, pos) for v, g in c])
        cn = np.concatenate([normals(rig.skin(v, g["weights"], G, pos), g["tris"]) for v, g in c]); tree = cKDTree(cv)
        ring = np.concatenate([rig.skin(v, g["weights"], G, pos)[i] for (v, g), i in zip(c, neck)]); hoop = cKDTree(ring)
        axis = G[rig.names.index("spine01")].apply([0, 1.0, 0]); mid_ = ring.mean(0)
        flat = lambda q: q - (q @ axis)[..., None] * axis
        x0 = rig.skin(hair["v"], W, G, pos); mid = (x0[::2] + x0[1::2]) / 2; x = mid.copy()
        for k in range(8):
            d, j = tree.query(x, k=4); n = cn[j].mean(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
            need = np.maximum(0, gap - ((x[:, None] - cv[j]) * cn[j]).sum(2).mean(1)) * (d[:, 0] < 0.06)
            d, j = hoop.query(x); e = ring[j]; o = flat(x - mid_); r = np.linalg.norm(o, axis=1) + 1e-9
            inside = (np.linalg.norm(flat(e - mid_), axis=1) + gap - r).clip(0, 0.04) * (d < 0.05) * smooth(0.035, 0.01, (x - e) @ axis)
            move = x + n * need[:, None] + o / r[:, None] * inside[:, None] - mid
            if k < 7:                                   # neighbours along the lock give way together
                a, b = move[:-1].copy(), move[1:].copy(); s = np.zeros(rows) + 2; t = 2 * move
                t[1:][same] += a[same]; s[1:][same] += 1; t[:-1][same] += b[same]; s[:-1][same] += 1; move = t / s[:, None]
            x = mid + move
        if pose == "stand":
            d, j = tree.query(x, k=4); low = ((x[:, None] - cv[j]) * cn[j]).sum(2).mean(1); hidden = (low < 0.0005) & (d[:, 0] < 0.05)
        fits[pose] = rig.unskin(x0 + np.repeat(x - mid, 2, 0), W, G, pos)
    for i in np.unique(lock[::2][hidden]):
        rows_ = np.nonzero(lock[::2] == i)[0]; cut = np.nonzero(hidden[rows_])[0]; cut = cut[cut > 1]; cut = int(cut[0]) if len(cut) else 1; cut = 0 if cut < 0.35 * len(rows_) else cut
        k = np.minimum(np.arange(len(rows_)), max(cut - 1, 0)); wide = np.clip((cut - 1 - np.arange(len(rows_))) / max(3, 0.45 * cut), 0, 1)[:, None] ** 0.8
        if cut > 1:                                              # its own texture ends there too, so the hairs close to a tip instead of being cut across
            uv = hair["uv"]; r_ = 2 * rows_; last = uv[r_[-1], 1]; to = uv[r_[cut - 1], 1]; v_ = np.minimum(last, uv[r_[0], 1] + (uv[r_, 1] - uv[r_[0], 1]) * (last - uv[r_[0], 1]) / max(to - uv[r_[0], 1], 1e-3)); uv[r_, 1] = v_; uv[r_ + 1, 1] = v_
        for v in fits.values():
            a, b = v[2 * rows_[k]], v[2 * rows_[k] + 1]; m = (a + b) / 2; v[2 * rows_] = m + (a - m) * wide; v[2 * rows_ + 1] = m + (b - m) * wide
    hair["v"] = fits.pop("stand")
    hair["morphs"] = {"fit-" + k: (v - hair["v"], 0 * v) for k, v in fits.items()}


def linear(h):
    c = rgb(h) if isinstance(h, str) else np.asarray(h, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
