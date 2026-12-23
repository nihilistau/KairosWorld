"""Clothes: cut from the body's own surface, given room, hung straight where the body falls away under
them, then remeshed finely for the cloth solver (tailor.py)."""

from __future__ import annotations

import hashlib
import pickle

import numpy as np
from scipy import ndimage, sparse
from scipy.spatial import ConvexHull, cKDTree

from . import base
from .body import cut
from .paint import smooth
from .pose import four
from .raster import normals
from .tailor import CACHE, remesh


class Garment:
    """v shape at rest, uv, tris, W skin weights, near: which base vertices lie under each vertex."""

    def __init__(self, body, faces, uv_layout):
        self.body = body
        i, uv, tris = cut(body.quads[faces], body.quv[faces], base.load()["uv"])
        self.v = body.soft[i].copy(); self.uv = uv_layout(uv); self.tris = tris; self.W = body.W[i].copy()
        self.rest = body.v[i].copy()          # where on the bare body each vertex came from

    # Seams double vertices; cloth must move them together.
    def welds(self):
        if hasattr(self, "flat"):
            return np.arange(len(self.v)), np.arange(len(self.v))         # a fine mesh has no doubles
        _, first, inv = np.unique(np.round(self.rest, 6), axis=0, return_index=True, return_inverse=True)
        return first, inv.ravel()

    def trim(self, keep):
        """Cut along keep = 0 (a value per vertex) and drop the negative side; edges come out clean."""
        k = np.asarray(keep, float).copy(); k[np.abs(k) < 1e-5] = 1e-5
        V, U, W, S = [list(a) for a in (self.v, self.uv, self.W, self.rest)]
        cache = {}; out = []

        def mid(a, b):
            key = (min(a, b), max(a, b))
            if key not in cache:
                t = k[a] / (k[a] - k[b]); cache[key] = len(V)
                for L in (V, U, W, S):
                    L.append(L[a] + (L[b] - L[a]) * t)
            return cache[key]
        for t in self.tris:
            p = k[t] > 0; n = p.sum()
            if n == 3:
                out.append(t)
            elif n == 1:
                j = int(np.nonzero(p)[0][0]); a, b, c = t[j], t[(j + 1) % 3], t[(j + 2) % 3]
                out.append((a, mid(a, b), mid(a, c)))
            elif n == 2:
                j = int(np.nonzero(~p)[0][0]); a, b, c = t[j], t[(j + 1) % 3], t[(j + 2) % 3]
                x, y = mid(a, b), mid(a, c); out += [(x, b, c), (x, c, y)]
        self.v, self.uv, self.W, self.rest = map(np.array, (V, U, W, S)); self.tris = np.array(out, int)
        self.tidy(); return self

    def tidy(self):
        a = np.linalg.norm(np.cross(self.v[self.tris[:, 1]] - self.v[self.tris[:, 0]], self.v[self.tris[:, 2]] - self.v[self.tris[:, 0]]), axis=1)
        self.tris = self.tris[a > 1e-8]
        i, inv = np.unique(self.tris, return_inverse=True)
        for k in ("v", "uv", "W", "rest"):
            setattr(self, k, getattr(self, k)[i])
        self.tris = inv.reshape(-1, 3)

    def graph(self):
        """Neighbour averaging over welded vertices, as a sparse matrix on the welded set."""
        first, inv = self.welds(); t = inv[self.tris]
        e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0); e = e[e[:, 0] != e[:, 1]]
        n = len(first)
        A = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
        return first, inv, e, sparse.diags(1 / np.asarray(A.sum(1)).ravel().clip(1)) @ A

    def edge(self):
        """Welded vertices on an open edge."""
        first, inv = self.welds(); t = inv[self.tris]
        e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1)
        u, n = np.unique(e, axis=0, return_counts=True)
        return np.unique(u[n == 1])

    def ease(self, off, smooth=10, hold=None):
        """Lift the cloth off the skin: `off` metres (per vertex or one number), after smoothing away anatomy."""
        first, inv, _, A = self.graph()
        x = self.v[first]; edge = np.zeros(len(first), bool); edge[self.edge()] = True
        for _ in range(smooth):
            y = A @ x; x = np.where(edge[:, None], x, x * 0.4 + y * 0.6)
        n = normals(x, inv[self.tris])
        off = np.broadcast_to(off, (len(self.v),))[first]
        # smoothing sinks into the body: bring it back out before adding room
        b = self.body; i = np.unique(b.quads); sn = normals(b.soft, b.tris); d, j = cKDTree(b.soft[i]).query(x)
        dip = ((x - b.soft[i][j]) * sn[i][j]).sum(1)
        x = x + n * (np.maximum(0, off - dip))[:, None]
        self.v = x[inv]; return self

    def fine(self, size, flat=None):
        """The same garment as even triangles `size` metres across, ready to be draped. flat(garment) gives the
        shape its threads were cut to (where it is longer or tighter than `v`)."""
        first, inv = self.welds(); t = inv[self.tris]; t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        f = CACHE / f"mesh-{hashlib.sha1(pickle.dumps([self.v[first].round(6), t, size])).hexdigest()[:16]}.npz"
        if not f.exists():
            CACHE.mkdir(parents=True, exist_ok=True); np.savez(f, *remesh(self.v[first], t, size))
        x, tris, k, w = np.load(f).values(); at = lambda a: np.einsum("ij,ijk->ik", w, a[first][t[k]])
        rest, W = at(self.rest), at(self.W)
        self.uv, self.tris, self.v, self.rest, self.W = np.zeros((len(x), 2)), tris, x, rest, four(W)
        self.arm = self.m.arm(self.W); self.cut = self.v.copy()              # the shape it was cut in, for seams and pockets
        self.flat = flat(self) if flat else self.v
        return self

    def under(self, k=14):
        """Base vertices near each point, for collisions that never mix up limbs."""
        b = self.body; i = np.unique(b.quads[np.isin(b.region, ["torso", "feet", "hands", "head"])])
        # same neighbourhood on the skin and carried by the same bones
        _, j = cKDTree(np.hstack([b.v[i], b.W[i] * 0.06])).query(np.hstack([self.rest, self.W * 0.06]), k=k)
        return i[j]


# -- what each garment is ------------------------------------------------------------------------------


def lap(g, under, by=0.006):
    """Extra room where a garment lies over another."""
    d, _ = cKDTree(under.rest).query(g.rest)
    return by * smooth(0.020, 0.008, d)


def hang(g, share=1.0, taper=0.02, top=None):
    """Let the torso of a garment fall straight from its widest places (chest, shoulder blades), `share` of
    the way (0 follows the body). taper: how much it may close in again, metres per metre down."""
    m = g.m; c = g.body.at("spine02")[2]; arm = m.arm(g.W); y1 = m.shoulder[1] - 0.045 * m.k; on = (arm < 0.35) & (g.v[:, 1] < y1 + 0.06)
    if not on.any():
        return g
    na, ny = 96, 90; th = np.arctan2(g.v[:, 0], g.v[:, 2] - c); r = np.hypot(g.v[:, 0], g.v[:, 2] - c); y0 = g.v[on, 1].min(); dy = (y1 + 0.06 - y0) / (ny - 1)
    A = np.linspace(-np.pi, np.pi, na, endpoint=False); Y = y0 + dy * np.arange(ny); q = np.stack([np.sin(th), np.cos(th), g.v[:, 1] * 6], 1)
    a, y = np.meshgrid(A, Y); d, j = cKDTree(q[on]).query(np.stack([np.sin(a), np.cos(a), y * 6], -1).reshape(-1, 3), k=4); w = 1 / (d + 1e-3); w /= w.sum(1, keepdims=True)
    R = (r[on][j] * w).sum(1).reshape(ny, na)
    # each level is at least as wide as its own outline with the hollows bridged, and as what hangs above it
    S = np.stack([np.sin(A), np.cos(A)], 1); hull = np.zeros_like(R)
    for i, row in enumerate(R):
        e = ConvexHull(S * row[:, None]).equations; n = e[:, :2] @ S.T
        hull[i] = np.where(n > 1e-6, -e[:, 2:] / np.maximum(n, 1e-6), 9).min(0)
    for i in range(ny - 2, -1, -1):
        hull[i] = np.maximum(hull[i], hull[i + 1] - taper * dy)
    hull = ndimage.gaussian_filter(np.maximum(hull, R), (1.5, 2.0), mode=("nearest", "wrap"))
    grid = np.concatenate([hull - R, (hull - R)[:, :1]], 1)
    room = ndimage.map_coordinates(grid, [((g.v[:, 1] - y0) / dy).clip(0, ny - 1), (th + np.pi) / (2 * np.pi) * na], order=1)
    k = share * smooth(0.45, 0.1, arm) * smooth(y1 + 0.03, y1 - 0.03, g.v[:, 1])
    g.v = g.v + np.stack([np.sin(th), 0 * th, np.cos(th)], 1) * (np.maximum(room, 0) * k)[:, None]
    return g


def cloth_cut(sleeve=0.0, body=0.0, girth=0.0, cuff=0.0, wrist=1.8, down=None, hem=0.0, at=None):
    """The flat shape of a top: sleeves `sleeve` longer than the arm, body `body` longer than the drop and `girth` wider,
    cuffs drawn in by `cuff`, the last 5 cm above `at` drawn in by `hem` (all as shares)."""
    def flat(g):
        m = g.m; v = g.v.copy(); q = v * np.where(v[:, :1] < 0, [-1, 1, 1], 1); arm = smooth(0.3, 0.8, g.arm)
        a, e, w = (g.body.at(x + ".L") for x in ("upperarm01", "lowerarm01", "wrist")); sl = m.sleeve(v); d1, d2 = e - a, w - e
        axis = np.where(sl[:, None] < 1, a + d1 * sl[:, None], e + d2 * (sl[:, None] - 1))
        q = q + ((q - axis) * (-cuff * smooth(wrist - 0.12, wrist, sl))[:, None] + (d1 * sl.clip(0, 1)[:, None] + d2 * (sl - 1).clip(0, 1)[:, None]) * sleeve) * arm[:, None]
        if body:
            q[:, 1] -= (m.shoulder[1] - 0.05 - q[:, 1]).clip(0, 1) * body * (1 - arm)
        if girth:
            q[:, 0] *= 1 + girth * (1 - arm); q[:, 2] = (q[:, 2] - m.neck[2]) * (1 + girth * (1 - arm)) + m.neck[2]
        if hem:
            k = 1 - hem * smooth(at + 0.055, at + 0.035, v[:, 1]) * (1 - arm); q[:, 0] *= k; q[:, 2] = (q[:, 2] - m.neck[2]) * k + m.neck[2]
        return q * np.where(v[:, :1] < 0, [-1, 1, 1], 1)
    return flat


class Measures:
    """Handy heights and directions on the bare body."""

    def __init__(self, b):
        self.b = b
        self.hip = b.at("upperleg01.L")[1]; self.knee = b.at("lowerleg01.L")[1]; self.ankle = b.at("foot.L")[1]
        self.neck = b.at("neck01"); self.waist = b.at("spine03")[1]; self.shoulder = b.at("upperarm01.L")
        self.k = b.P.HEIGHT / 1.7
        # the middle of the body in profile, chest and back, by height; the hollow of the throat; the nape
        q = b.v[np.unique(b.quads[np.isin(b.region, ["torso", "head"])])]; q = q[np.abs(q[:, 0]) < 0.008]; Y = self.neck[1] + np.arange(-0.16, 0.051, 0.01)
        near = [q[np.abs(q[:, 1] - y) < 0.013, 2] for y in Y]; f = lambda x: ndimage.gaussian_filter1d(np.array(x), 1.0)
        z = np.array([n.max() for n in near]); z[Y > self.neck[1] + 0.002] = z[Y <= self.neck[1] + 0.002][-1]; self.front, self.back = (Y, f(z)), (Y, f([n.min() for n in near]))
        on = (Y > self.neck[1] - 0.09) & (Y < self.neck[1] - 0.012); self.notch = Y[on][self.front[1][on].argmin()]; self.nape = self.neck[1] + 0.030
        self.throat = self._throat()
        n = b.sk["names"]
        arm = [k for k, x in enumerate(n) if x.startswith(("upperarm", "lowerarm", "wrist", "metacarpal", "finger"))]
        self.arm_bones = arm; self.leg_bones = [k for k, x in enumerate(n) if x.startswith(("upperleg", "lowerleg", "foot", "toe"))]

    def _throat(self):
        """Half the neck's width, half way up."""
        v = self.b.v[np.unique(self.b.quads)]; on = (np.abs(v[:, 1] - self.neck[1] - 0.035) < 0.010) & (np.abs(v[:, 2] - self.neck[2]) < 0.06)
        return np.abs(v[on, 0]).max()

    def arm(self, W):
        return W[:, self.arm_bones].sum(1)

    def sleeve(self, p):
        """How far down the arm a point is: 0 the shoulder, 1 the elbow, 2 the wrist."""
        q = p * np.where(p[:, :1] < 0, [-1, 1, 1], 1)
        a, e, w = (self.b.at(x + ".L") for x in ("upperarm01", "lowerarm01", "wrist"))
        s1 = ((q - a) @ (e - a)) / ((e - a) @ (e - a)); s2 = ((q - e) @ (w - e)) / ((w - e) @ (w - e))
        return np.where(s2 > 0, 1 + s2, np.minimum(1, s1))

    def along(self, p):
        """Metres down the arm from the shoulder, running on evenly round the elbow."""
        q = p * np.where(p[..., :1] < 0, [-1, 1, 1], 1); a, e, w = (self.b.at(x + ".L") for x in ("upperarm01", "lowerarm01", "wrist"))
        l = np.linalg.norm(e - a); d1, d2 = (e - a) / l, (w - e) / np.linalg.norm(w - e); q = q - e; k = smooth(-0.05, 0.05, q @ (d1 + d2) / 2)
        return l + (q @ d1) * (1 - k) + (q @ d2) * k

    def round_arm(self, p):
        """Angle round the arm (radians), 0 on top."""
        q = p * np.where(p[..., :1] < 0, [-1, 1, 1], 1)
        a, e, w = (self.b.at(x + ".L") for x in ("upperarm01", "lowerarm01", "wrist"))
        d = (w - a) / np.linalg.norm(w - a); up = np.array([0, 1, 0]) - d * d[1]; up /= np.linalg.norm(up); sd = np.cross(d, up)
        s = (((q - a) @ d) / np.linalg.norm(w - a)).clip(0, 1)[..., None]
        axis = np.where(s < 0.5, a + (e - a) * s * 2, e + (w - e) * (s * 2 - 1)); r = q - axis
        return np.arctan2(r @ sd, r @ up)


def layout(uv):
    lo, hi = uv.min(0), uv.max(0)
    return lambda x: np.stack([(x[:, 0] - lo[0]) / (hi[0] - lo[0]) * 0.99 + 0.005, 1 - ((x[:, 1] - lo[1]) / (hi[1] - lo[1]) * 0.99 + 0.005)], 1)


def region(b, faces):
    u = base.load()["uv"][b.quv[faces]].reshape(-1, 2)
    return Garment(b, faces, layout(u))


def neck_line(m, p, drop=0.0, scoop=0.0):
    """How far outside a round neckline a point is (metres, negative inside): the body cut by an oval tube,
    so the line is one clean curve. drop: wider all round; scoop: lower in front."""
    y0, y1 = m.nape - drop, m.notch - 0.012 - drop - scoop; B = np.array([y0, np.interp(y0, m.back[0], m.back[1])]); F = np.array([y1, np.interp(y1, m.front[0], m.front[1])])
    mid = (B + F) / 2; u = F - B; hv = np.linalg.norm(u) / 2; u /= 2 * hv; wx = m.throat + 0.020 + drop + 0.30 * scoop
    q = p[..., 1:] - mid; V, up = q @ u, q @ np.array([u[1], -u[0]]); X = p[..., 0]
    V = V + 0.24 * hv * (X / wx).clip(-1.3, 1.3) ** 2 * smooth(-0.2, 0.6, V / hv) + np.tan(np.arctan2(-u[0], u[1]) + 0.12) * up.clip(-0.05, 0.05) * smooth(0.1, -0.7, V / hv)       # in front the tube leans with the throat, behind it stands up like the nape
    r = np.sqrt((X / wx) ** 2 + (V / hv) ** 2) + 1e-9
    f = (r - 1) * r / (np.sqrt((X / wx ** 2) ** 2 + (V / hv ** 2) ** 2) + 1e-6)
    return np.minimum(np.maximum(f, -up - 0.075), 0.045 - up)        # only at the neck: not the chin above, nor the back below


def top(b, hem, cuff=1.97, drop=0.0, scoop=0.0, ease=0.007, sleeve_ease=0.008, smooth=14, fall=0.8, taper=0.02):
    """A pullover's shape. fall, taper: how straight it hangs from the chest (see hang)."""
    m = Measures(b)
    c = b.v[b.quads].mean(1); w = m.arm(b.W)[b.quads].mean(1)
    faces = (b.region == "torso") & ((c[:, 1] > hem - 0.04) | (w > 0.5)) & (b.W[b.quads][:, :, m.leg_bones].sum(2).mean(1) < 0.75)
    faces |= (b.region == "torso") & (c[:, 1] > hem - 0.04) & (np.abs(c[:, 0]) < 0.3)
    faces |= (b.region == "head") & (c[:, 1] < m.neck[1] + 0.05) & (c[:, 2] < m.neck[2] + 0.06)
    faces &= c[:, 1] < m.neck[1] + 0.06
    g = region(b, faces); g.m = m
    arm = m.arm(g.W)
    keep = np.where(arm > 0.5, (cuff - m.sleeve(g.rest)) * 0.24, g.rest[:, 1] - hem)
    keep = np.minimum(keep, neck_line(m, g.rest, drop, scoop))
    g.trim(keep)
    g.arm = m.arm(g.W)
    sl = m.sleeve(g.rest); room = np.interp(sl, [0, 1, 1.75, 1.97], np.broadcast_to(sleeve_ease, 4) if np.ndim(sleeve_ease) else [sleeve_ease] * 4)
    snug = (0.3 + neck_line(m, g.rest, drop, scoop) / 0.07).clip(0.3, 1)                # close at the neck
    g.ease((ease * (1 - g.arm) + room * g.arm) * snug, smooth)
    return hang(g, fall, taper)


def jeans(b, waist, hem, ease=(0.004, 0.008, 0.012), smooth=12):
    """ease: room at the hip, knee and ankle."""
    m = Measures(b)
    c = b.v[b.quads].mean(1); w = m.arm(b.W)[b.quads].mean(1)
    faces = np.isin(b.region, ["torso", "feet"]) & (c[:, 1] < waist + 0.04) & (w < 0.4) & (c[:, 1] > hem - 0.04)
    g = region(b, faces)
    lean = 0.10 * (g.v[:, 2] - 0.0)              # the waistband dips a little in front
    g.trim(np.minimum(waist - lean - g.v[:, 1], g.v[:, 1] - hem))
    y = g.v[:, 1]
    g.ease(np.interp(y, [m.ankle, m.knee, m.hip], ease[::-1]), smooth)
    g.m = m; g.arm = np.zeros(len(g.v))
    return g


def leg_cut(length=0.03, waist=0.0):
    """The flat shape of jeans: legs `length` longer than the leg below the knee and a third of that above,
    drawn in at the top by `waist` (shares)."""
    def flat(g):
        m = g.m; q = g.v.copy(); y = q[:, 1]
        q[:, 1] -= (m.knee - y).clip(0) * length + (m.hip - 0.05 - y).clip(0, m.hip - m.knee) * length * 0.35
        if waist:
            k = 1 - waist * smooth(y.max() - 0.05, y.max() - 0.02, y); q[:, 0] *= k
        return q
    return flat


def opening(m, p, line=((0.0, 0.052), (0.18, 0.074), (0.55, 0.100))):
    """Half the gap down the front of an open shirt, at each point's height. line: (below the neck, half gap)."""
    return np.interp(m.neck[1] - p[..., 1], *zip(*line))


def overshirt(b, hem, cuff=1.55, ease=0.015, sleeve_ease=0.016, smooth=22, fall=1.0, taper=-0.01):
    """An open shirt: cut down the front, the two edges hanging free."""
    m = Measures(b)
    g = top(b, hem, cuff, 0.004, 0.0, ease, sleeve_ease, smooth, fall, taper)
    front = g.rest[:, 2] > m.neck[2] + 0.012
    g.trim(np.where(front & (m.arm(g.W) < 0.5), np.abs(g.rest[:, 0]) - opening(m, g.rest), 0.05))
    g.arm = m.arm(g.W)
    return g


# -- finishing -----------------------------------------------------------------------------------------


class Hem:
    """Turns every open edge inward, so cloth has thickness where you can see it end."""

    def __init__(self, g, thick=0.003, deep=0.014, even=8):
        self.thick, self.deep, self.even = thick, deep, even
        first, inv = g.welds(); t = inv[g.tris]
        he = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); src = np.concatenate([g.tris[:, [0, 1]], g.tris[:, [1, 2]], g.tris[:, [2, 0]]])
        key = np.sort(he, 1); u, k, n = np.unique(key, axis=0, return_inverse=True, return_counts=True)
        b = n[k.ravel()] == 1
        self.he = he[b]; self.src = src[b]            # boundary edges, wound with the cloth
        self.ids, e = np.unique(self.he, return_inverse=True); e = e.reshape(-1, 2)
        A = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (len(self.ids),) * 2).tocsr()
        self.along = sparse.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
        self.first, self.inv, self.t = first, inv, t
        rep = np.zeros(len(first), int); rep[inv] = np.arange(len(inv)); self.src_of = rep[self.ids]
        # the turned-in strip has its own points for every panel that ends there, so its texture never jumps
        own, k = np.unique(self.src, return_inverse=True); k = k.reshape(-1, 2); self.own = np.searchsorted(self.ids, inv[own]); self.own_src = own
        n0 = len(g.v); m = len(own); a, c = self.src.T; A, C = n0 + k[:, 0], n0 + k[:, 1]
        self.tris = np.concatenate([g.tris, np.stack([a, A, c], 1), np.stack([c, A, C], 1), np.stack([A, A + m, C], 1), np.stack([C, A + m, C + m], 1)])
        ends = np.r_[np.arange(n0), own, own]; self.ends = ends; self.uv, self.W, self.rest = g.uv[ends], g.W[ends], g.rest[ends]

    def shape(self, x):
        """Finished vertices and normals for welded cloth positions x."""
        x = x.copy(); q = x[self.ids]
        for _ in range(self.even):                 # a hem is a smooth line
            q = q * 0.5 + (self.along @ q) * 0.5
        x[self.ids] = q
        n = normals(x, self.t); way = np.zeros_like(x); a, c = self.he.T      # way: along the edge
        np.add.at(way, a, x[c] - x[a]); np.add.at(way, c, x[c] - x[a])
        e = x[self.ids]; ne = n[self.ids]; way = way[self.ids]
        for _ in range(self.even + 4):             # and it turns in evenly, whatever thin triangles end there
            ne = ne * 0.5 + (self.along @ ne) * 0.5; way = way * 0.5 + (self.along @ way) * 0.5
        ne /= np.linalg.norm(ne, axis=1, keepdims=True) + 1e-9; n[self.ids] = ne
        d = np.cross(ne, way); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9      # into the cloth, away from the edge
        r1 = e - ne * self.thick; r2 = r1 + d * self.deep
        o = self.own; v = np.concatenate([x[self.inv], r1[o], r2[o]])
        nn = np.concatenate([n[self.inv], ((-d - ne) * 0.707)[o], -ne[o]])
        return v, nn
