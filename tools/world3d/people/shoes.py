"""Shoes, lofted round each foot: low leather sneakers with laces, and plain ankle boots with elastic sides.
Every column of the upper climbs from the sole's outline to the ankle opening or the ridge over the toes."""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d

from .body import cut
from .hair import linear
from .paint import Canvas, mix, noise, rgb, smooth
from .raster import normals

NA, NL = 54, 9           # columns round the shoe, steps up each
KINDS = {                 # lift under the foot, room round it, opening: (middle, half length) along the foot, heights at back, sides, front; split: which columns (share of the way from heel to toe) end at the opening, the rest climb to the ridge: (along, height) from the opening to the toe; tip: where the toe begins to narrow, and how bluntly
    "sneaker": dict(lift=0.024, room=0.0065, split=0.60, open=(0.205, 0.235), high=(0.080, 0.058, 0.090), ridge=((0.44, 0.090), (0.52, 0.080), (0.63, 0.065), (0.80, 0.051), (0.95, 0.041)), tip=(0.70, 2.1), rough=0.55),
    "boot": dict(lift=0.026, room=0.0060, split=0.455, open=(0.215, 0.190), high=(0.136, 0.130, 0.136), ridge=((0.40, 0.136), (0.405, 0.112), (0.425, 0.094), (0.48, 0.079), (0.57, 0.066), (0.70, 0.054), (0.84, 0.046), (0.94, 0.038)), tip=(0.66, 2.15), rough=0.42)}


class Foot:
    """One foot's own axes and outline."""

    def __init__(self, b, side, tip):
        f = np.unique(b.quads[np.isin(b.region, ["feet", "torso"])]); f = f[((b.v[f, 0] > 0) == (side == "L")) & (b.v[f, 1] < 0.16)]; v = b.v[f]
        low = v[v[:, 1] < 0.055]; heel, toe = low[low[:, 2].argmin()], low[low[:, 2].argmax()]
        ax = (toe - heel) * [1, 0, 1]; self.ax = ax / np.linalg.norm(ax); self.lat = np.array([self.ax[2], 0, -self.ax[0]]) * (1 if side == "L" else -1)
        self.heel = heel * [1, 0, 1]; self.side, self.tip = side, tip; z, x = (v - heel) @ self.ax, (v - heel) @ self.lat; self.L = z.max(); y = v[:, 1]
        s = np.linspace(0, 1, 60); lo, hi = [], []
        for t in s:
            on = (np.abs(z - t * self.L) < 0.012) & (y < 0.06); on = on if on.sum() > 3 else np.abs(z - t * self.L) < 0.02
            lo.append(x[on].min()); hi.append(x[on].max())
        lo, hi = gaussian_filter1d(lo, 3), gaussian_filter1d(hi, 3); mid, half = (lo + hi) / 2, (hi - lo) / 2; ball = np.interp(0.66, s, mid)
        toes = smooth(0.62, 0.72, s)                    # past the ball a shoe keeps its width and rounds off; it does not follow the toes
        half = half * (1 - toes) + np.interp(0.66, s, half) * toes; mid = mid * (1 - toes) + (ball + 0.55 * (mid[-1] - ball) * (s - 0.66) / 0.34) * toes
        self.s, self.lo, self.hi = s, mid - half, mid + half
        r = np.abs(y - 0.125) < 0.012; self.shin = [(z[r].max() + z[r].min()) / 2, np.ptp(z[r]) / 2, (x[r].max() + x[r].min()) / 2, np.ptp(x[r]) / 2]        # the leg just above

    def outline(self, a, grow):
        """Along and across the sole at angle a (0 heel, pi toe), `grow` metres outside the foot."""
        t = 0.5 - 0.5 * np.cos(a); u = t.clip(0, 1); lo, hi = np.interp(u, self.s, self.lo) - grow, np.interp(u, self.s, self.hi) + grow
        end = np.sqrt((1 - ((0.17 - u) / 0.17).clip(0, 1) ** 2.2).clip(0, 1)) * np.sqrt((1 - ((u - self.tip[0]) / (1 - self.tip[0])).clip(0, 1) ** self.tip[1]).clip(0, 1))
        return -grow + t * (self.L + 2 * grow), (lo + hi) / 2 + np.where(np.sin(a) >= 0, 1, -1) * (hi - lo) / 2 * end

    def put(self, z, x, y):
        z, x, y = np.broadcast_arrays(z, x, y); return self.heel + z[..., None] * self.ax + x[..., None] * self.lat + y[..., None] * np.array([0, 1.0, 0])


def grid(m, n, closed=True):
    """Triangles of an (m rows, n columns) sheet."""
    i, j = np.meshgrid(np.arange(m - 1), np.arange(n if closed else n - 1), indexing="ij"); j1 = (j + 1) % n
    a, b, c, d = i * n + j, i * n + j1, (i + 1) * n + j, (i + 1) * n + j1
    return np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([b, d, c], -1).reshape(-1, 3)])


def spring(t):
    """The toe lifts a little off the ground."""
    return 0.010 * smooth(0.70, 1.0, t)


def upper(f, K, k):
    """The upper with its lining turned in, as (rows, columns, 3)."""
    a = np.linspace(0, 2 * np.pi, NA, endpoint=False); z0, x0 = f.outline(a, K["room"]); t0 = z0 / f.L; y0 = spring(t0) - 0.004
    half = np.minimum(a, 2 * np.pi - a); sg = np.where(a <= np.pi, 1, -1); mid, long = K["open"]; back, sides, front = K["high"]
    ac = K["split"] * np.pi; e = (half / ac).clip(0, 1) * np.pi                       # columns up to ac end at the opening, the rest on the ridge
    zc, rz, xc, rx = f.shin; boot = K["split"] < 0.5
    oz = (zc - (rz + 0.0045) * np.cos(e)) if boot else (mid - long * np.cos(e)) * f.L; ox = xc + sg * np.sin(e) ** 0.8 * (rx + (0.0045 if boot else 0.010))
    oy = np.interp(e, [0, 0.35, 1.4, 2.5, np.pi], [back, back - 0.004, sides, (sides + front) / 2, front]) * k
    r = ((half - ac) / (np.pi - ac)).clip(0, 1); T, H = np.array(K["ridge"]).T; T = np.r_[oz.max() / f.L, T[1:]]; d = np.r_[0, np.cumsum(np.hypot(np.diff(T) * f.L, np.diff(H)))] / 1.0; d /= d[-1]
    tr, R = np.interp(r ** 0.85, d, T), np.interp(r ** 0.85, d, H) * k; rc = np.interp(tr, f.s, (f.lo + f.hi) / 2 + 0.004); on = half > ac
    z1, x1, y1 = np.where(on, tr * f.L, oz), np.where(on, xc + (rc - xc) * smooth(0, 0.4, r) + sg * 0.0008, ox), np.where(on, R, oy)
    rows = []; w = smooth(0.42 * np.pi, (0.62 if boot else 0.80) * np.pi, half); p, q = (1.5 if boot else 1.0) * (1 - w) + 1.15 * w, 1.15 * (1 - w) + 0.72 * w
    for l in np.linspace(0, 1, NL + 1):
        c, s = 1 - np.cos(l * np.pi / 2), np.sin(l * np.pi / 2); rows.append(f.put(z0 + (z1 - z0) * c ** p, x0 + (x1 - x0) * c ** p, y0 + (y1 - y0) * s ** q))
    R = np.stack(rows); over = np.where(on, (-np.arange(NA)) % NA, np.arange(NA))            # leather has no kinks: ease it, both sides together over the ridge
    for _ in range(3 if boot else 6):
        up = np.concatenate([R[1:], np.where(on[:, None], R[-2][over], 2 * R[-1] - R[-2])[None]]); m = (np.roll(R, 1, 1) + np.roll(R, -1, 1) + up + np.concatenate([R[:1], R[:-1]])) / 4
        w = smooth(0, 3, np.arange(NL + 1.0))[:, None, None] * np.where(on, 1, smooth(NL, NL - 3, np.arange(NL + 1.0))[:, None])[..., None]; R = R + 0.5 * w * (m - R)
    if boot:
        R[-1] = np.where(on[:, None], (R[-1] + R[-1][over]) / 2, R[-1])           # no slit along the ridge
    rows = list(R); top = rows[-1]; o = np.where(on[:, None], 0, 1.0); m = f.put(oz.mean(), ox.mean(), 0) * [1, 0, 1]; d = (m - top) * [1, 0, 1]; d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
    return np.stack([*rows, top + o * (d * 0.0025 + [0, 0.0018, 0]), top + o * (d * 0.0055 - [0, 0.002, 0]), top + o * (d * 0.007 - [0, 0.028, 0])]), a


def sole(f, K, kind):
    n = 64; a = np.linspace(0, 2 * np.pi, n, endpoint=False); H = K["lift"]; rows = []
    prof = [(-0.003, 0.006), (0.0030, 0.0075), (0.0050, 0.004), (0.0056, -H * 0.45), (0.0046, -H * 0.88), (0.0012, -H), (-0.02, -H)] if kind == "sneaker" else \
           [(-0.003, 0.001), (0.0050, 0.0012), (0.0058, -0.001), (0.0054, -0.012), (0.0010, -0.0135), (-0.02, -0.0135)]
    for g, y in prof:
        z, x = f.outline(a, K["room"] + g); t = z / f.L
        yy = y + spring(t) * (1.0 if y > -H * 0.5 else 0.75)
        if kind == "boot":                                     # flat under the ball, arched up to the heel block
            yy = yy - (H - 0.0135) * smooth(0.40, 0.56, t) * (y < -0.004) + 0.004 * np.exp(-((t - 0.36) / 0.06) ** 2) * (y < -0.004)
            yy = np.where(y < -0.004, np.maximum(yy, -H + spring(t) * 0.75), yy)
        rows.append(f.put(z, x, yy))
    v = np.concatenate([*rows, rows[-1].mean(0, keepdims=True)]); m = len(prof); j = np.arange(n)
    return v, np.concatenate([grid(m, n), np.stack([(m - 1) * n + j, (m - 1) * n + (j + 1) % n, np.full(n, m * n)], 1)])


def heel_block(f, K):
    n = 28; a = np.linspace(0, 2 * np.pi, n, endpoint=False); rows = []
    for y, g in ((-0.010, 0.0045), (-0.016, 0.0035), (-K["lift"], 0.001), (-K["lift"], -0.015)):
        ha = np.where(a <= np.pi, a, 2 * np.pi - a); at = np.minimum(ha, 0.86) * np.where(a <= np.pi, 1, -1); z, x = f.outline(np.mod(at, 2 * np.pi), K["room"] + g)
        inner = smooth(0.86, np.pi, ha); x = x * (1 - inner) + inner * np.interp(0.16, f.s, (f.lo + f.hi) / 2); rows.append(f.put(z, x, y))
    return np.concatenate(rows), grid(4, n)


def cord(p, r, seg=4):
    """A thin round lace along points."""
    t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); up = np.array([0, 1.0, 0]) - t * t[:, 1:2]; up /= np.linalg.norm(up, axis=1, keepdims=True) + 1e-9; sd = np.cross(t, up)
    w = np.linspace(0, 2 * np.pi, seg, endpoint=False); v = p[None] + r * (np.cos(w)[:, None, None] * sd * 1.5 + np.sin(w)[:, None, None] * up * 0.8)
    v = v.transpose(1, 0, 2).reshape(-1, 3); return v, grid(len(p), seg)


def laces(f, U, a, K):
    """A tongue standing out of the opening, and laces crossing over it. U: the upper's rows."""
    top = U[NL]; ac = K["split"] * np.pi; half = np.minimum(a, 2 * np.pi - a); out = []
    ridge = top[(half > ac) & (a <= np.pi)]; way = f.lat
    along = np.concatenate([ridge[:5][::-1], ridge[:1] + (ridge[:1] - ridge[1:2]) * 0.4 + [0, 0.004, 0], ridge[:1] - f.ax * 0.014 + [0, 0.017, 0]])
    across = np.linspace(-1, 1, 5); w = np.linspace(0.016, 0.026, len(along))
    for lift in (0.0, -0.004):
        T = np.stack([along + way * (x * w)[:, None] + np.array([0, 1.0, 0]) * (0.0022 + lift - 0.010 * x ** 2 * np.linspace(1, 0.9, len(along)))[:, None] for x in across], 1)
        out.append(("tongue", T.reshape(-1, 3), grid(len(along), 5, False)))
    from scipy.spatial import cKDTree
    skin = U[:NL + 1].reshape(-1, 3); tree = cKDTree(skin); n = normals(skin, grid(NL + 1, NA)); n *= np.sign((n * (skin - skin.mean(0))).sum(1).mean())
    line = np.concatenate([ridge, ridge[-1:]]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))]
    at = lambda s: np.array([np.interp(s, d, line[:, i]) for i in range(3)])
    rows = np.linspace(0.004, 0.056, 6)
    for i, s in enumerate(rows):
        for x0, x1, s1 in ((-1, 1, s), (-1, 1, rows[min(i + 1, 5)]), (1, -1, rows[min(i + 1, 5)]))[:3 if i < 5 else 1]:
            t = np.linspace(0, 1, 7)[:, None]; p = at(s) * (1 - t) + at(s1) * t + way * (x0 + (x1 - x0) * t) * 0.015
            _, j = tree.query(p, k=5); q = skin[j].mean(1); m = n[j].mean(1); m /= np.linalg.norm(m, axis=1, keepdims=True)
            p = p + m * (((q - p) * m).sum(1, keepdims=True) + 0.0012 + 0.0022 * np.sin(np.pi * t) ** 0.5); out.append(("lace", *cord(p, 0.0016)))
    # the bow
    c = at(0.0) + [0, 0.006, 0]
    for g in (1, -1):
        for size, drop, fwd in ((0.026, 0.004, 0.004), (0.030, 0.012, 0.020)):
            t = np.linspace(0, 1, 8)[:, None]; loop = drop < 0.01
            p = c + way * g * size * (np.sin(np.pi * t) if loop else t) + f.ax * (0.012 * np.sin(2 * np.pi * t) * loop + fwd * t * (not loop)) + np.array([0, 1.0, 0]) * (0.006 * np.sin(np.pi * t) - drop * (np.sin(np.pi * t) if loop else t) * 1.4)
            out.append(("lace", *cord(p, 0.0015)))
    return out


def paint(part, kind, colour, size=(1024, 512)):
    """Leather: panels, stitches, creases over the toes. uv of the upper is (round the shoe, up the shoe)."""
    c = Canvas(part["uv"], part["tris"], size, p=part["rest"], where=part["where"]); p = c.p
    t, side, l = c.where[..., 0], c.where[..., 1], c.where[..., 2]                # along the foot 0..1, metres from the ridge, up 0..1
    on = c.where[..., 3] > 0.5; col = np.broadcast_to(rgb(colour), (*c.on.shape, 3)) * (1 + 0.03 * noise(p, 0.004, 91, 2) + 0.03 * noise(p, 0.03, 92))[..., None]; h = 0.00005 * noise(p, 0.0012, 93, 2)
    crease = np.exp(-((t - 0.70) / 0.06) ** 2) * smooth(0.35, 0.8, l); w = np.sin((t + 0.05 * noise(p, 0.02, 94, 1)) * 2 * np.pi / 0.040)
    h = h + 0.0009 * crease * w * on; col = col * (1 - 0.08 * crease * smooth(0, -1, w) * on)[..., None]

    def line(d, w=0.0007, stitch=True, step=0.0):
        nonlocal col, h
        d = np.where(on, d, 9); col = col * (1 - 0.55 * np.exp(-(d / w) ** 2) + 0.30 * np.exp(-((d - 0.0020) / 0.0009) ** 2))[..., None]; h = h - 0.0007 * np.exp(-(d / w) ** 2) + step * smooth(-0.0004, 0.0008, d) * (d < 1)
        if stitch:
            dash = 0.5 + 0.5 * np.tanh(3 * np.sin((p[..., 0] + p[..., 1] + p[..., 2]) * 2 * np.pi / 0.0034)); col = mix(col, col * 0.82, 0.8 * dash * np.exp(-((d - 0.0024) / 0.0005) ** 2))
    if kind == "sneaker":
        line(np.where(t > 0.36, 0.021 + 0.05 * (0.60 - t).clip(0) - np.hypot(side, (t - 0.585).clip(0) * 0.26), 9), step=0.0007)                 # eyestay
        line(np.where(t > 0.55, (t - 0.76) * 0.26 + 0.25 * side.clip(0, 0.05), 9), step=0.0004)              # toe cap
        line(np.where((t < 0.3), 0.115 - t + 0.10 * (l - 0.5), 9) * 0.26, step=0.0005)                        # heel counter
        line(np.where(t < 0.42, (l - 0.90) * 0.06, 9))
        for x in np.linspace(0.40, 0.60, 6):
            d = np.hypot((t - x) * 0.26, side - 0.0165); col = col * (1 - 0.7 * smooth(0.0022, 0.0014, d) * on)[..., None]; h -= 0.0008 * smooth(0.0022, 0.0014, d) * on
        for i in range(3):
            for x in np.linspace(0.40, 0.56, 7):
                d = np.hypot((t - x) * 0.26, (l - 0.42 - 0.07 * i) * 0.075); col = col * (1 - 0.35 * smooth(0.0011, 0.0006, d) * on)[..., None]
    else:
        g = np.abs(t - 0.215) - 0.040 - 0.050 * smooth(0.40, 1.0, l); inside = smooth(0.001, -0.001, g * 0.25) * smooth(0.36, 0.40, l) * on      # elastic sides
        rib = np.sin(t * 2 * np.pi / 0.0085); col = col * (1 - inside * (0.30 + 0.22 * rib))[..., None]; h -= inside * (0.0008 - 0.0004 * rib)
        line(np.where(t > 0.40, (t - 0.60) * 0.26 + 0.40 * side.clip(0, 0.07), 9), w=0.0010, step=0.0007)               # the seam over the instep
        line(np.where(l > 0.38, g * 0.25, 9)); line(np.where((t < 0.05), side * 0 + (np.abs(c.where[..., 4]) - 0.006), 9)); line((l - 0.05) * 0.10, stitch=True)
    return c.image(col), c.normal_map(h)


def shoes(b, kind, colour, sole_colour, lace=None):
    """Both shoes as one part, how much they lift the foot, and their colour and normal pictures."""
    K = KINDS[kind]; k = b.P.HEIGHT / 1.75; keys = ("v", "n", "uv", "tris", "color", "weights", "rest", "where"); out = {q: [] for q in keys}; n0 = 0
    for side in "LR":
        f = Foot(b, side, K["tip"]); U, a = upper(f, K, k); m = len(U); V = U.reshape(-1, 3); T = grid(m, NA + 1, False)
        # one column twice, so the picture can wrap round
        W_ = np.concatenate([U, U[:, :1]], 1); z = (W_ - f.heel) @ f.ax / f.L; x = (W_ - f.heel) @ f.lat; l = np.repeat(np.minimum(np.arange(m) / NL, 1)[:, None], NA + 1, 1)
        rc = np.interp(z, f.s, (f.lo + f.hi) / 2 + 0.004); y = W_[..., 1]; R = np.interp(z, *np.array(K["ridge"]).T) * k
        where = np.stack([z, np.hypot(np.abs(x - rc), (R - y).clip(0) * 0.75), l, np.repeat((np.arange(m) <= NL)[:, None] * 1.0, NA + 1, 1), x - rc], -1).reshape(-1, 5)
        uv = np.stack([np.tile(np.r_[a, 2 * np.pi] / (2 * np.pi), (m, 1)) * 0.98 + 0.01, 0.02 + 0.44 * l + (0.0 if side == "L" else 0.49)], -1).reshape(-1, 2)
        shade = np.where(np.arange(m) > NL, 0.35, 1.0); shade[NL + 1] = 0.75; dark = np.repeat(shade, NA + 1)
        parts = [("upper", W_.reshape(-1, 3), T, uv, where, np.ones(3) * dark[:, None])]
        rest = [("sole", *sole(f, K, kind))] + ([("heel", *heel_block(f, K))] if kind == "boot" else laces(f, U, a, K))
        main = linear(colour)
        for name, v, t in rest:
            tone = linear(sole_colour) if name in ("sole", "heel") else linear(lace or colour) * (0.86 if name == "tongue" else 1.0)
            c = tone * np.ones((len(v), 1)) / main
            if name == "sole":
                c = c * (0.62 + 0.38 * smooth(-K["lift"], -K["lift"] * 0.5, v[:, 1]))[:, None]
            parts.append((name, v, t, np.full((len(v), 2), [0.5, 0.975]), np.zeros((len(v), 5)), c))
        mid = V.mean(0)
        for name, v, t, uv, wh, c in parts:
            n = normals(v, t); q = v.mean(0)
            flip = n[:, 1].mean() < 0 if name == "tongue" else volume(v, t) < 0 if name != "upper" else (n[:NA * 4] * (v[:NA * 4] - mid) * [1, 0, 1]).sum() < 0
            if flip:
                t, n = t[:, ::-1], -n
            if name == "upper":                       # the doubled column shades as one
                r = np.arange(m) * (NA + 1); s = n[r] + n[r + NA]; s /= np.linalg.norm(s, axis=1, keepdims=True); n[r] = n[r + NA] = s
                j = np.arange(NA)[np.minimum(a, 2 * np.pi - a) > K["split"] * np.pi]; e = NL * (NA + 1); s = n[e + j] + n[e + NA - j]; s /= np.linalg.norm(s, axis=1, keepdims=True)
                for q in range(NL, m):                                    # both sides meet over the ridge without a crease
                    n[q * (NA + 1) + j] = s
            zz = (v - f.heel) @ f.ax / f.L; w = np.zeros((len(v), len(b.sk["names"]))); toe = smooth(0.64, 0.80, zz); w[:, b.bone(f"foot.{side}")] = 1 - toe; w[:, b.bone(f"toe.{side}")] = toe
            for key, x in zip(keys, (v, n, uv, t + n0, c, w, v, wh)):
                out[key].append(x)
            n0 += len(v)
    part = {q: np.concatenate(x) for q, x in out.items()}; up = part["where"][:, 3] + (part["uv"][:, 1] < 0.96) > 0
    skin = {**part, "tris": part["tris"][up[part["tris"]].all(1)]}
    im, nm = paint(skin, kind, colour)
    from PIL import ImageDraw
    ImageDraw.Draw(im).rectangle((0, int(512 * 0.955), 1024, 512), fill=tuple(int(x * 255 + 0.5) for x in rgb(colour)))
    ImageDraw.Draw(nm).rectangle((0, int(512 * 0.955), 1024, 512), fill=(128, 128, 255))
    return {q: part[q] for q in ("v", "n", "uv", "tris", "color", "weights")}, K["lift"], dict(image=im, normal=nm, rough=K["rough"])


def volume(v, t):
    """Signed: negative when the faces look inward."""
    a, b, c = (v[t[:, k]] - v.mean(0) for k in range(3))
    return np.einsum("ij,ij->", a, np.cross(b, c))


def shaft(b, hem, off, colour, low=0.045):
    """What shows between shoe and hem: a sock, or the leg of a boot, a little off the skin; it sinks away under the
    jeans, and reaches higher than they do standing, for the hems ride up on anyone who sits."""
    c = b.v[b.quads].mean(1); f = np.isin(b.region, ["feet", "torso"]) & (c[:, 1] < hem + 0.11) & (c[:, 1] > low)
    i, _, t = cut(b.quads[f], b.quads[f], np.zeros((len(b.v), 2)))
    y = b.v[i][:, 1:2]; off = off - (off + 0.004) * smooth(hem - 0.012, hem + 0.004, y) - 0.007 * smooth(hem + 0.02, hem + 0.05, y)
    return {"v": b.v[i] + b.n[i] * off, "n": b.n[i], "uv": np.tile([0.5, 0.975], (len(i), 1)), "tris": t, "weights": b.W[i], "color": np.tile(linear(colour), (len(i), 1))}
