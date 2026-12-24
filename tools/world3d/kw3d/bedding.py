"""Beds: an upholstered headboard, piped pillows, a duvet turned back over itself, folded towels,
a satin throw. Shared by the bedrooms.

A bed stands with its head against +Y. Its near side is x0 (the painter's side), its far side x1.
Cloth is shaped, not simulated: a sheet follows the bed, and folds are laid into it one by one, steep
on one side and soft on the other, where the paintings have them."""

from __future__ import annotations

import math

import bpy    # first: mathutils and bmesh only exist once bpy is loaded
import bmesh
import numpy as np
from mathutils import Matrix, Vector

from kw3d import tex
from kw3d.core import box, box_uv, ghost, grid, mat, mesh_obj, modify, smooth_angle, spot, tag, to_mesh, tube


# -- painted cloth ----------------------------------------------------------------------------------


@tex.cached
def brushed(color, seed=1, size=1024, amount=0.17, n=1000, length=230, width=26, lean=1.45, spread=0.22):
    """Cloth as the paintings draw it: long tapered dabs, light over dark, along the hang (V)."""
    from PIL import Image, ImageDraw
    from scipy.ndimage import gaussian_filter
    r = np.random.default_rng(seed)
    im = Image.new("F", (size, size), 0.0)
    d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y = r.random(2) * size
        a = lean + r.normal() * spread
        L, W = length * (0.4 + r.random()), width * (0.4 + r.random())
        ca, sa = math.cos(a), math.sin(a)
        v = r.normal() * 0.55
        shape = [(-.5, 0), (-.2, .38), (.1, .5), (.5, .05), (.15, -.45), (-.25, -.3)]     # a leaf-like dab
        pts = [(x + p * L * ca - q * W * sa, y + p * L * sa + q * W * ca) for p, q in shape]
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                d.polygon([(px + ox, py + oy) for px, py in pts], fill=v)
    dabs = gaussian_filter(np.asarray(im, np.float32), 1.4, mode="wrap")
    soft = tex.fbm(size, size, 4, 4, 4, seed + 3) - 0.5
    return np.clip(np.asarray(color)[None, None] * (1 + amount * (dabs[..., None] * 0.9 + soft[..., None] * 0.9)), 0, 1)


def cloth_mat(name, color, seed=1, rough=0.92, double=False, **k):
    return mat(name, (1, 1, 1), rough, image=brushed(color, seed, **k), double=double)


# -- the bed itself -----------------------------------------------------------------------------------


def headboard(x0, x1, y, top, material, piping=None, thick=0.09, radius=0.05, low=0.12, pipe=0.0045):
    """An upholstered slab with rounded top corners and a piped front edge; its back at `y`."""
    r = radius
    def outline(inset, n=8):
        rr = max(r - inset, 0.004)
        a, b, t = x0 + inset, x1 - inset, top - inset
        pts = [(a, low)]
        pts += [(a + rr - rr * math.cos(q), t - rr + rr * math.sin(q)) for q in np.linspace(0, math.pi / 2, n)]
        pts += [(b - rr + rr * math.sin(q), t - rr + rr * math.cos(q)) for q in np.linspace(0, math.pi / 2, n)]
        return pts + [(b, low)]
    rings = [(0, y), (0, y - thick * .72), (.004, y - thick * .86), (.013, y - thick * .96), (.030, y - thick)]
    v, f = [], []
    for ins, yy in rings:
        v += [(px, yy, pz) for px, pz in outline(ins)]
    n = len(v) // len(rings)
    for k in range(len(rings) - 1):
        for i in range(n - 1):
            a, b = k * n + i, (k + 1) * n + i
            f.append((a, b, b + 1, a + 1))
    f.append(tuple(range((len(rings) - 1) * n, len(rings) * n))[::-1])
    o = mesh_obj("headboard", v, f, material, smooth=True)
    o.data.set_sharp_from_angle(angle=math.radians(50))
    box_uv(o, 1.0)
    # wind the faces outward whatever the order above gave
    front = o.data.polygons[-1]
    if front.normal.y > 0:
        o.data.flip_normals()
    out = [o]
    if piping:
        out.append(tube("headboard-piping", [(px, y - thick * .93, pz) for px, pz in outline(.006)], pipe, piping, 8, smooth_path=False))
    return out


def bed_frame(x0, x1, y, length, top, sheet, base, thick=0.27, base_h=0.24):
    """Mattress in a fitted sheet on an upholstered base. Returns (mattress, base)."""
    cx, cy = (x0 + x1) / 2, y - length / 2
    b = box("bed-base", (x1 - x0 + .03, length + .03, base_h), (cx, cy, top - thick - base_h), base, 0.025, 3, base=True, uv=1.2)
    m = box("mattress", (x1 - x0, length, thick), (cx, cy, top - thick), sheet, 0.055, 6, base=True, uv=1.4)
    return m, b


# -- folds ----------------------------------------------------------------------------------------------


def creases(X, Y, n, area, lean, length, width, amp, r, spread=0.35):
    """Height (metres) of `n` leaf-shaped folds scattered over `area` = (x0, x1, y0, y1): steep on one
    side, soft on the other, tapering at both ends, the way linen breaks. `lean` is the direction they
    run (radians, or a function of x, y)."""
    out = np.zeros_like(X)
    for _ in range(n):
        x, y = r.uniform(area[0], area[1]), r.uniform(area[2], area[3])
        a = (lean(x, y) if callable(lean) else lean) + r.normal() * spread
        L, W, A = length * r.uniform(.5, 1.5), width * r.uniform(.6, 1.5), amp * r.uniform(.4, 1.3)
        out += _leaf(X, Y, x, y, a, L, W, A * (1 if r.random() < .75 else -.8), 1 if r.random() < .5 else -1)
    return out


def _leaf(X, Y, x, y, a, L, W, A, flip=1):
    dx, dy = X - x, Y - y
    l = (dx * math.cos(a) + dy * math.sin(a)) / L          # -0.5 .. 0.5 along the fold
    q = np.clip(1 - (2 * l) ** 2, 0, 1)
    c = (-dx * math.sin(a) + dy * math.cos(a)) * flip / (W * (.25 + .75 * q))
    return A * q ** 1.2 * np.exp(-np.where(c > 0, c / .9, c / .38) ** 2)


def ridge(S, Y, path, height, width):
    """One long fold: its crest follows y = path(s), `height(s)` high and `width(s)` wide."""
    c = (Y - path(S)) / width(S)
    return height(S) * np.exp(-np.abs(np.where(c > 0, c, c * 2.0)) ** 1.5)


# -- sheets that lie over a bed ------------------------------------------------------------------------


def over_bed(x0, x1, top, r=0.12, gap=0.02):
    """The path of a sheet across a bed: s metres from where the near top edge starts to round
    (negative hangs down the near side, beyond the flat hangs down the far side). Returns a
    function s -> (x, z, outward x, outward z) and the length of the flat."""
    flat, arc = x1 - x0 + 2 * gap - 2 * r, r * math.pi / 2

    def at(s):
        a = np.clip(np.where(s < 0, -s, s - flat) / r, 0, math.pi / 2)
        side = np.where(s < 0, -1.0, 1.0)
        down = np.maximum(np.where(s < 0, -s, s - flat) - arc, 0)
        base = np.where(s < 0, x0 - gap + r, x1 + gap - r)
        on = (s >= 0) & (s <= flat)
        x = np.where(on, x0 - gap + r + s, base + side * r * np.sin(a))
        z = np.where(on, top, top - r + r * np.cos(a) - down)
        return x, z, np.where(on, 0, side * np.sin(a)), np.where(on, 1, np.cos(a))
    return at, flat


class Eye:
    """The painter's eye: finds where a pixel of the 1280x720 painting lies in the room."""

    def __init__(self, hero):
        self.at, look, fov, (self.sx, self.sy) = hero
        self.at = Vector(self.at); self.f = (Vector(look) - self.at).normalized()
        self.right = self.f.cross(Vector((0, 0, 1))).normalized(); self.up = self.right.cross(self.f)
        self.k = 0.5 / math.tan(math.radians(fov) / 2)

    def ray(self, px, py):
        return self.f + self.right * ((px / 1280 + self.sx - .5) * 16 / 9 / self.k) + self.up * ((.5 - py / 720 + self.sy * 16 / 9) / self.k)

    def rays(self, px):
        """`ray` for an array of pixels, one row each."""
        px = np.asarray(px, float)
        f, r, u = (np.array(q) for q in (self.f, self.right, self.up))
        return f + r * (((px[:, 0] / 1280 + self.sx - .5) * 16 / 9 / self.k)[:, None]) + u * (((.5 - px[:, 1] / 720 + self.sy * 16 / 9) / self.k)[:, None])

    def see(self, P):
        """Where points (one row each) show in the painting, in pixels."""
        d = np.asarray(P, float) - np.array(self.at)
        z = np.maximum(d @ np.array(self.f), .02)
        return np.stack([((d @ np.array(self.right)) / z * self.k * 9 / 16 + .5 - self.sx) * 1280, (.5 + self.sy * 16 / 9 - (d @ np.array(self.up)) / z * self.k) * 720], 1)

    def on(self, px, py, **plane):
        """The point on the plane x=, y= or z= that the painting shows at a pixel."""
        (axis, v), = plane.items()
        i, d = "xyz".index(axis), self.ray(px, py)
        return tuple(self.at + d * ((v - self.at[i]) / d[i]))

    def over_bed(self, bed, points, h=0.05, r=0.12):
        """[(px, py), ...] -> [(s, y), ...] on cloth riding `h` (metres, or a function of s) above a bed, for
        laying folds and edges where they were drawn."""
        path, flat = over_bed(*bed, r=r)
        S = np.linspace(-.9, flat + .2, 1200)
        x, z, ox, oz = path(S)
        h = h(S) if callable(h) else h
        X, Z = x + ox * h, z + oz * h
        out = []
        for q in points:
            d = self.ray(*q)
            side = (X - self.at.x) * d.z - (Z - self.at.z) * d.x            # its sign flips where the ray meets the cloth
            hits = [(float(X[i] - self.at.x) / d.x, i) for i in np.nonzero(side[:-1] * side[1:] <= 0)[0]]
            t, i = min((q for q in hits if q[0] > 0), default=(float(X[-1] - self.at.x) / d.x, len(S) - 1))
            out.append((round(float(S[i]), 4), round(float(self.at.y + t * d.y), 4)))
        return out


def edge(points, soft=.02):
    """An edge for spread() through (s, y) points, its corners eased over `soft` metres."""
    from scipy.ndimage import gaussian_filter1d
    q = sorted(points)
    at = np.arange(q[0][0], q[-1][0] + .004, .004)
    line = np.interp(at, [a for a, _ in q], [b for _, b in q])
    line = gaussian_filter1d(line, soft / .004, mode="nearest") if soft else line
    return lambda s: float(np.interp(s, at, line))


def crest(S, Y, points, high, wide, fade=.06):
    """A sharp fold running through (s, y) points, dying away at both ends."""
    P = np.array(points, float)
    best = np.full(S.shape, 1e9); sgn = np.ones_like(S); along = np.zeros_like(S)
    L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
    for i in range(len(P) - 1):
        a, d = P[i], P[i + 1] - P[i]
        q = np.clip(((S - a[0]) * d[0] + (Y - a[1]) * d[1]) / max(d @ d, 1e-9), 0, 1)
        dx, dy = S - a[0] - q * d[0], Y - a[1] - q * d[1]
        e = np.hypot(dx, dy); m = e < best
        best = np.where(m, e, best); sgn = np.where(m, np.sign(d[0] * dy - d[1] * dx), sgn); along = np.where(m, L[i] + q * (L[i + 1] - L[i]), along)
    env = np.clip(np.minimum(along, L[-1] - along) / fade + .15, 0, 1)
    return high * env * np.exp(-(best / (wide * np.where(sgn > 0, 1.0, .55))) ** 1.35)


class Laid(list):
    """[sheet, piping ...] and `height(S, Y)`, how far above the bed its surface rides."""


def spread(name, bed, near, far, edge0, edge1, material, relief=None, lift=0.012, crown=0.0, nx=120, ny=80, hem=None,
           thickness=0.012, uv=1.2, r=0.12, piping=None, pipe=0.004, curl=0.0, drop=0.0, over=None, ease=0.0):
    """Lay cloth over a bed = (x0, x1, top). It reaches `near` metres down the near side and `far` down
    the far side (measured along the cloth from the start of the rounded edge); edge0/edge1 give the y
    of its two crosswise edges at each s. `lift` is how high it rides, `crown` puffs the middle,
    `relief(S, Y, T)` adds folds (metres, see creases and ridge), `hem(T)` lengthens the near hang.
    `over` is the Laid cloth underneath, whose shape shows through. `curl` rolls the edge0 side under,
    like a duvet folded back on itself; `drop` lets both crosswise edges sink toward what lies below.
    `piping` runs along the near hem and the edge1 hem. `ease` rounds the folds off over that many grid steps."""
    path, flat = over_bed(*bed, r=r)
    e0, e1 = np.vectorize(edge0, otypes=[float]), np.vectorize(edge1, otypes=[float])

    def height(S, Y):
        Y0, Y1 = e0(S), e1(S)
        T = np.clip((Y - Y0) / (Y1 - Y0), 0, 1)
        inside = 1 - np.abs(2 * np.clip(S / flat, 0, 1) - 1) ** 3
        h = lift + crown * inside * np.sin(math.pi * np.clip(T, .03, .97)) ** .6
        if relief:
            h = h + relief(S, Y, T)
        if over is not None:
            h = h + over.height(S, Y)
        return h
    U, T = np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, ny + 1))
    a = -near - (hem(T) if hem else 0)
    S = a + (flat + far - a) * U
    Y0, Y1 = e0(S), e1(S)
    Y = Y0 + (Y1 - Y0) * T
    x, z, ox, oz = path(S)
    push = height(S, Y)
    if ease:
        from scipy.ndimage import gaussian_filter
        push = gaussian_filter(push, ease, mode="nearest")
    if curl:
        k = np.clip(np.abs(Y - Y0) / curl, 0, 1)
        push = push - lift * .9 * (1 - np.sqrt(1 - (1 - k) ** 2))
    if drop:
        k = np.clip((1 - T) / .08, 0, 1)
        push = push - drop * (1 - k) ** 2
    P = np.stack([x + ox * push, Y, z + oz * push], -1).reshape(-1, 3)
    uvs = np.stack([Y.ravel() * uv, S.ravel() * uv], -1)
    faces = [(q, q + 1, q + nx + 2, q + nx + 1) for j in range(ny) for q in range(j * (nx + 1), j * (nx + 1) + nx)]
    o = mesh_obj(name, P, faces, material, uvs, True)
    if o.data.polygons[(ny // 2) * nx + nx // 2].normal.z < 0:
        o.data.flip_normals()
    out = []
    if piping:
        ids = [j * (nx + 1) for j in range(ny)] + [ny * (nx + 1) + i for i in range(nx + 1)]
        vs = o.data.vertices
        out.append(tube(f"{name}-piping", [tuple(vs[i].co + vs[i].normal * thickness * .5) for i in ids], pipe, piping, 8, smooth_path=False))
    if thickness:
        modify(o, "SOLIDIFY", thickness=thickness, offset=1)
        o = to_mesh(o)
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
        o.data.set_sharp_from_angle(angle=math.radians(70))
    laid = Laid([o] + out)
    laid.height = height
    return laid


def foot_drop(laid, bed, near, far, edge1, hang, material, r=.10, out=.05, nx=90, name="foot-drop", seed=1, uv=1.2, waves=.012):
    """What a cover needs at the foot of the bed when it is seen from there: from the `laid` cloth's crosswise edge
    `edge1(s)` it rolls over and hangs `hang` metres, in a few soft pleats."""
    path, flat = over_bed(*bed)
    r_ = np.random.default_rng(seed); ph = r_.uniform(0, 6, 3)
    low = bed[2] - hang
    rows = 14

    def at(u, v):
        s = -near + .004 + (flat + far + near - .008) * u
        y = edge1(s)
        x, z, ox, oz = (float(q) for q in path(np.array(s)))
        h = float(laid.height(np.array([[s]]), np.array([[y]]))[0, 0]) - .001
        x, z = x + ox * h, z + oz * h
        d = v * (r * math.pi / 2 + hang)
        a = min(d / r, math.pi / 2)
        dy, dz = r * math.sin(a), r * (1 - math.cos(a)) + max(0, d - r * math.pi / 2)
        wave = waves * (math.sin(s * 9 + ph[0]) + .6 * math.sin(s * 17 + ph[1])) * v
        return x, y - dy * (out / r + .5) + wave, max(z - dz, min(low + .004 * math.sin(s * 5 + ph[2]), z))
    o = grid(name, nx, rows, at, material, (uv * 1.5, uv * .4))
    if sum(p.normal.y for p in o.data.polygons) > 0:
        o.data.flip_normals()
    return o


def edge_line(points, material, r=0.0013):
    """The thin catch of light the paintings draw along a crisp edge."""
    return tube("edge-line", points, r, material, 6, smooth_path=False)


# -- drawn from where the painter stood ----------------------------------------------------------------


@tex.cached
def drawn(color, area, strokes, scale=2.2, fill=0, seed=1, amount=.10, size=(70, 9), cool=(.27, .26, .36), grain=.05, depth=1.0, wash=(), hair=.022):
    """Cloth drawn stroke by stroke, in the painting's own pixels, over `area` = (x0, y0, x1, y1). See `see_uv`.
    A stroke is (points, width, tone, ...): a tapered, bristly dab along a soft curve, crisp on one side, or with
    width None the shape the points enclose. `tone` shifts the colour (-1 black, 0 as it is, 1 twice as light), or is
    (r, g, b), how strong each channel is; after it may come 'c' (window light: it goes lilac instead) and a softness
    in pixels. Later strokes lie over earlier ones. `fill` adds that many faint dabs of `size` (length, width) that follow the strokes round them, and
    finer ones over those; `hair` is how strongly the hairs of the brush show; `depth` < 1 quietens every tone.
    `wash` = [(x, y, tone), ...] shades the ground first, softly, from spot to spot."""
    from PIL import Image, ImageDraw
    from scipy.interpolate import splev, splprep
    from scipy.ndimage import gaussian_filter, map_coordinates
    from scipy.spatial import cKDTree
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = area
    W, H = round((x1 - x0) * scale), round((y1 - y0) * scale)
    tone, lilac = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32)

    def paint(k):
        """A tone as what it adds to each channel; what the lamp picks out is warmer."""
        return np.array(k, np.float32) - 1 if isinstance(k, (tuple, list)) else k * depth * (np.array((1.06, .98, .91)) if k > 0 else np.ones(3))
    if wash:
        gy, gx = np.mgrid[0:H:12, 0:W:12]
        q = np.array([(a, b, *paint(k)) for a, b, k in wash], float); q[:, :2] = (q[:, :2] - (x0, y0)) * scale
        w = 1 / (((gx[..., None] - q[:, 0]) ** 2 + (gy[..., None] - q[:, 1]) ** 2) + (14 * scale) ** 2) ** 1.6
        for ch in range(3):
            low = gaussian_filter((w * q[:, 2 + ch]).sum(-1) / w.sum(-1), 1.5)
            tone[..., ch] += np.asarray(Image.fromarray(low.astype(np.float32)).resize((W, H), Image.BICUBIC))

    def curve(pts, n):
        P = np.array(pts, float)
        if len(P) < 3:
            return P[0] + (P[-1] - P[0]) * np.linspace(0, 1, n)[:, None]
        tck, _ = splprep(P.T, s=0, k=2)
        return np.stack(splev(np.linspace(0, 1, n), tck), 1)

    def put(at, m, k, cold):
        if cold:                                              # (lilac lies over the tone and leaves it)
            lilac[at] = lilac[at] * (1 - m) + k * m
        else:
            tone[at] = tone[at] * (1 - m[..., None]) + paint(k) * m[..., None]
            lilac[at] *= 1 - m * .6

    def window(q, pad):
        a, b = np.maximum(np.floor(q.min(0)).astype(int) - pad, 0), np.minimum(np.ceil(q.max(0)).astype(int) + pad, (W, H))
        return None if (b <= a + 1).any() else (a, b, np.s_[a[1]:b[1], a[0]:b[0]])

    def shape(outline, k, cold, soft):
        q = (np.asarray(outline, float) - (x0, y0)) * scale
        got = window(q, int((soft * 3 + .8) * scale * 2.5) + 2)
        if got is None:
            return
        a, b, at = got
        im = Image.new("L", tuple(b - a), 0)
        ImageDraw.Draw(im).polygon([tuple(p) for p in q - a], fill=255)
        m = np.asarray(im, np.float32) / 255
        put(at, gaussian_filter(m, max(soft, .3) * scale) * .7 + gaussian_filter(m, (soft * 3 + .8) * scale) * .3, k, cold)

    def dab(pts, w, k, cold, soft, fat=.38, solid=1.0):
        """A brush mark: pointed at both ends, one side crisp and nearly straight, the other bellied, dry and soft."""
        n = 48 if w > 4 else max(48, int(sum(math.dist(a, b) for a, b in zip(pts, pts[1:])) / 1.5))
        c = (curve(pts, n) - (x0, y0)) * scale; t = np.linspace(0, 1, n)
        d = np.gradient(c, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9
        half = np.maximum(w / 2 * scale * np.where(t < fat, (t / fat) ** .75, np.abs(1 - (t - fat) / (1 - fat)) ** .8) * (1 + .22 * np.sin(t * 17 + r.uniform(0, 7)) * r.random()), .01)
        line = w <= 4                                          # a drawn line keeps its width and its crisp sides
        if line:
            half = np.maximum(w / 2 * scale * np.clip(np.minimum(t, 1 - t) * 4, 0, 1) ** .6, .01)
        side = 1 if r.random() < .5 else -1
        got = window(c, int(w * scale * .9 + soft * scale * 3) + 3)
        if got is None:
            return
        a, b, at = got
        yy, xx = np.mgrid[at]
        P = np.stack([xx.ravel(), yy.ravel()], 1).astype(np.float32)
        far, i = cKDTree(c).query(P, distance_upper_bound=float(w * scale + soft * scale * 3 + 4))
        ok = np.isfinite(far); i = np.where(ok, i, 0)
        e = P - c[i]; along = (e * d[i]).sum(1); across = (e[:, 1] * d[i, 0] - e[:, 0] * d[i, 1]) * side
        off = np.where((i == 0) & (along < 0) | (i == n - 1) & (along > 0), np.abs(along), 0)        # past its ends
        L = np.hypot(*np.diff(c, axis=0).T).sum()
        crisp, dry = max(.42, soft * .38) * scale, (max(.42, soft * .38) if line else max(.7, soft * 1.4)) * scale
        m = np.clip((half[i] * 1.05 - across) / crisp + .5, 0, 1) * np.clip((half[i] * (1 if line else .8) + across) / dry + .5, 0, 1)
        hairs = tex.noise(64, 256, 5, 128, int(r.integers(1 << 30)))
        u = np.clip((t[i] + along / max(L, 1)) * 63, 0, 63).astype(int); v = ((across / scale) * 1.7 + 128).astype(int) % 256
        ends = np.clip(np.abs(2 * t[i] - 1) * 1.5 - .5, 0, 1)
        m = m * (1 - hairs[u, v] * (.02 if line else .08 + .50 * ends)) * np.clip(1 - off / scale, 0, 1) * ok * solid
        put(at, m.reshape(yy.shape).astype(np.float32), k, cold)

    # which way the cloth runs, from the strokes round each place
    spines = [np.array(s[0], float) for s in strokes if s[1] is not None]
    if spines:
        mid = np.concatenate([(p[1:] + p[:-1]) / 2 for p in spines]); way = np.concatenate([np.diff(p, axis=0) for p in spines])
        ang, size_ = np.arctan2(way[:, 1], way[:, 0]), np.hypot(*way.T)
    else:
        mid, ang, size_ = np.array([[x0, y0]], float), np.array([1.2]), np.array([1.0])

    def runs(P):
        w = size_ / (((P[:, None] - mid) ** 2).sum(-1) + 60) ** 1.5
        return np.arctan2((w * np.sin(2 * ang)).sum(1), (w * np.cos(2 * ang)).sum(1)) / 2
    for share, long, wide, much in ((1, 1, 1, 1), (.6, .7, .34, .6)) if fill else ():
        n = int(fill * share)
        P = np.stack([r.uniform(x0, x1, n), r.uniform(y0, y1, n)], 1)
        for p, a in zip(P, runs(P) + r.normal(size=n) * .16):
            L, B = size[0] * long * r.uniform(.4, 1.5), max(1.2, size[1] * wide * r.uniform(.4, 1.6))
            d = np.array((np.cos(a), np.sin(a))); q = np.array((-d[1], d[0]))
            here = 1 + tone[min(H - 1, int((p[1] - y0) * scale)), min(W - 1, int((p[0] - x0) * scale))]
            dab([p - d * L / 2, p + q * r.normal() * L * .07, p + d * L / 2], B, tuple(here * (1 + r.choice([-1, 1]) * r.uniform(.3, 1) * amount * much)), False, r.choice([.5, 1, 2]), r.uniform(.25, .75))
    for pts, w, k, *more in strokes:
        soft = next((q for q in more if not isinstance(q, str)), .7)
        cold = "c" in more
        dab(pts, w, k, cold, soft) if w else shape(pts, k, cold, soft)

    # the hairs of the brush: fine noise drawn out along the cloth
    gy, gx = np.mgrid[0:H:16, 0:W:16]
    a = runs(np.stack([gx.ravel() / scale + x0, gy.ravel() / scale + y0], 1)).reshape(gx.shape)
    big = lambda f: np.asarray(Image.fromarray(gaussian_filter(f, 1.5).astype(np.float32)).resize((W, H), Image.BICUBIC))
    c2, s2 = big(np.cos(2 * a)), big(np.sin(2 * a)); a = np.arctan2(s2, c2) / 2
    dx, dy = np.cos(a), np.sin(a)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    brush = np.zeros((H, W), np.float32)
    for sigma, reach, much in ((.42, 11, .55), (1.1, 26, .45)):
        speck = gaussian_filter(r.normal(size=(H, W)).astype(np.float32), sigma * scale)
        line = sum(map_coordinates(speck, [yy + dy * o * scale, xx + dx * o * scale], order=1, mode="reflect") for o in np.linspace(-reach, reach, 15))
        brush += much * line / line.std()
    v = (1 + tone) * (1 + np.clip(brush, -2.5, 2.5) * (hair + grain * .3))[..., None]
    return np.clip(np.asarray(color)[None, None] * v + lilac[..., None] * (1 + np.clip(brush, -2.5, 2.5) * hair)[..., None] * np.asarray(cool), 0, 1)


def cut_up(me, step):
    """Slice a mesh along x, y and z every `step` metres, leaving its shape as it is."""
    bm = bmesh.new(); bm.from_mesh(me)
    for k in range(3):
        c = [v.co[k] for v in bm.verts]; axis = Vector([float(i == k) for i in range(3)])
        for at in np.arange(min(c) + step, max(c) - step * .2, step):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=axis * float(at), plane_no=axis)
    bm.to_mesh(me); bm.free()


def see_uv(objs, eye, area, cut=0, hold=False):
    """Lay a `drawn` picture on meshes the way the painter saw it. What lies beyond the picture's edge gets it
    mirrored, which only shows from elsewhere; `hold` runs its side edges on instead. Large flat faces need `cut`, the metres between extra vertices,
    or the picture is stretched across them."""
    x0, y0, x1, y1 = area
    bpy.context.view_layer.update()
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        me = o.data
        if cut:
            cut_up(me, cut)
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
        M = np.array(o.matrix_world); P = co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        q = (eye.see(P) - (x0, y0)) / (x1 - x0, y1 - y0)
        if hold:
            q[:, 0] = np.clip(q[:, 0], 0, 1)
        q = 1 - np.abs(1 - np.mod(q, 2))
        vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
        uv = np.stack([q[:, 0], 1 - q[:, 1]], 1) * .998 + .001
        (me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")).data.foreach_set("uv", uv[vi].ravel())
    return objs


def painted_wall(eye, W, y, H, material, area, whole=False):
    """The back wall's paint, laid on the way the painter saw it: a sheet just in front of the plain wall at `y`,
    from the picture's left edge on, or the `whole` of it with the picture mirrored."""
    left = -W / 2 if whole else max(-W / 2, eye.on(area[0], 200, y=y)[0])
    sheet = grid("wall-paint", 40, 24, lambda u, v: (left + (W / 2 - left) * u, y - .002, H * v), material, (1, 1))
    see_uv(sheet, eye, area)
    return tag(ghost(sheet, True), texel=1.5)


def picture_wall(eye, y, H, right, material, area, name="wall-paint"):
    """`painted_wall` cut to its picture: a sheet just in front of the plain wall at `y`, from the picture's edges to the
    wall's `right` end, so that nothing is mirrored beyond them. Let the wash run out to 1 along those edges."""
    x0, y0, x1, y1 = area
    gap = .002
    last = min(x1, float(eye.see([(right, y - gap, H / 2)])[0, 0]))

    def at(u, v):
        x, _, z = eye.on(x0 + (last - x0) * u, y0 + (y1 - y0) * v, y=y - gap)
        return min(x, right), y - gap, min(max(z, 0), H - .001)
    sheet = grid(name, 48, 36, at, material, (1, 1))
    if sheet.data.polygons[0].normal.y > 0:
        sheet.data.flip_normals()
    see_uv(sheet, eye, area)
    return tag(ghost(sheet, True), texel=1.5)


def unseen(objs, eye, material, slant=.06, frame=(-70, -70, 1350, 790), uv=1.0):
    """After see_uv: faces the painter never saw (turned away from him, or outside the picture) take a plain `material` with its
    own even repeat, instead of a picture stretched over them. For wood and other hard things."""
    x0, y0, x1, y1 = frame
    bpy.context.view_layer.update()
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        me, M = o.data, np.array(o.matrix_world)
        n = len(me.polygons)
        c, nr = np.empty(n * 3), np.empty(n * 3)
        me.polygons.foreach_get("center", c); me.polygons.foreach_get("normal", nr)
        c, nr = c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], nr.reshape(-1, 3) @ np.linalg.inv(M[:3, :3])
        nr /= np.linalg.norm(nr, axis=1)[:, None]
        d = np.array(eye.at) - c
        q = eye.see(c)
        away = ((nr * d).sum(1) / np.linalg.norm(d, axis=1) < slant) | (-d @ np.array(eye.f) < .05) | (q[:, 0] < x0) | (q[:, 0] > x1) | (q[:, 1] < y0) | (q[:, 1] > y1)
        me.materials.append(material)
        slot = len(me.materials) - 1
        axis = np.abs(nr).argmax(1)
        lay = me.uv_layers["UVMap"].data
        for p in me.polygons:
            if away[p.index]:
                p.material_index = slot
                a, b = ((1, 2), (0, 2), (0, 1))[axis[p.index]]
                for k in p.loop_indices:
                    w = M[:3, :3] @ np.array(me.vertices[me.loops[k].vertex_index].co) + M[:3, 3]
                    lay[k].uv = (w[a] * uv, w[b] * uv)
    return objs


def sculpted_pillow(name, eye, material, piping, sides, plane, seam=None, front=.12, back=.09, area=None, folds=(), pipe=.0030, nx=46, ny=34, peak=0.0):
    """A pillow with the outline the painting gives it. `sides` = (top, right, bottom, left): lines of pixels, top and
    bottom from the near end to the far, left and right downward. `plane` = three ((px, py), axis, value) points its
    middle lies in. It swells `front` metres toward the eye and `back` away, fullest at `peak` (-1 near .. 1 far).
    `seam` is the piped line across it, `folds` are (points, height in metres, width in pixels)."""
    def along(line, t):
        P = np.array(line, float); L = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])
        return np.stack([np.interp(t * L[-1], L, P[:, 0]), np.interp(t * L[-1], L, P[:, 1])], -1)
    e = lambda n: (1 - np.cos(np.linspace(0, math.pi, n + 1))) / 2 * .55 + np.linspace(0, 1, n + 1) * .45
    U, V = np.meshgrid(e(nx), e(ny))                          # u along the pillow, v down it
    top, right, bottom, left = sides
    T, B, L, R = along(top, U), along(bottom, U), along(left, V), along(right, V)
    u, v = U[..., None], V[..., None]
    c = [np.array(q, float) for q in (top[0], top[-1], bottom[0], bottom[-1])]
    Q = T * (1 - v) + B * v + L * (1 - u) + R * u - (c[0] * (1 - u) * (1 - v) + c[1] * u * (1 - v) + c[2] * (1 - u) * v + c[3] * u * v)

    a, b, d = (np.array(eye.on(*px, **{ax: at})) for px, ax, at in plane)
    n = np.cross(b - a, d - a); n /= np.linalg.norm(n)
    rays = eye.rays(Q.reshape(-1, 2)); org = np.array(eye.at)
    far = ((a - org) @ n) / (rays @ n)
    unit = 1 / np.linalg.norm(rays, axis=1)

    def body(p, q):
        p, q = 2 * p - 1, 2 * q - 1
        p = np.where(p < peak, (p - peak) / (1 + peak), (p - peak) / (1 - peak))
        return np.sqrt(np.clip((1 - np.abs(p) ** 2.3) * (1 - np.abs(q) ** 2.3), 0, 1))
    swell = body(U, V)
    ripple = np.zeros_like(swell)
    for pts, high, wide in folds:
        ripple += crest(Q[..., 0], Q[..., 1], pts, high, wide, fade=18)
    h = swell * front + ripple * np.clip(swell * 3, 0, 1)
    Pf = org + rays * (far - h.ravel() * unit)[:, None]
    Pb = org + rays * (far + swell.ravel() * back * unit)[:, None]
    m = (nx + 1) * (ny + 1); idx = np.arange(m).reshape(ny + 1, nx + 1); rear = idx + m
    rim = np.zeros_like(idx, bool); rim[[0, -1]] = True; rim[:, [0, -1]] = True
    rear = np.where(rim, idx, rear)
    f = []
    for j in range(ny):
        for i in range(nx):
            f.append((idx[j + 1, i], idx[j + 1, i + 1], idx[j, i + 1], idx[j, i]))
            f.append((rear[j, i], rear[j, i + 1], rear[j + 1, i + 1], rear[j + 1, i]))
    o = mesh_obj(name, np.concatenate([Pf, Pb]), f, material, np.zeros((2 * m, 2)), True)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[q for q in bm.verts if not q.link_faces], context="VERTS"); bm.to_mesh(o.data); bm.free()
    out = [o]
    if area:
        see_uv(o, eye, area)
    if seam:                                                  # sewn on where the painter saw it
        from mathutils.bvhtree import BVHTree
        tree = BVHTree.FromPolygons([tuple(p) for p in Pf], [q for q in f[::2]])
        pts = []
        for p in along(seam, np.linspace(0, 1, 60)):
            ray = eye.ray(*p).normalized(); hit = tree.ray_cast(eye.at, ray)[0]
            if hit:
                pts.append(tuple(hit - ray * pipe * .4))
        if len(pts) > 3:
            out.append(tube(f"{name}-piping", pts, pipe, piping, 8, smooth_path=False))
    return out


def drawn_cloth(name, color, kit, double=True, **k):
    """A material from a drawing kit: dict(area=..., strokes=[...]). Lay it on with see_uv(objects, eye, kit["area"])."""
    return mat(name, (1, 1, 1), .94, image=drawn(color, kit["area"], kit["strokes"], wash=kit.get("wash", ()), **k), double=double)


def drawn_pillows(eye, kits, light, dark, pipe, pipe_dark, seed=40, **k):
    """Pillows from kits = {name: the arguments of sculpted_pillow and `strokes`}; those named "dark..." take the dark cloth."""
    out = []
    for i, (name, kit) in enumerate(kits.items()):
        xs, ys = zip(*[q for side in kit["sides"] for q in side])
        area = (min(xs) - 4, min(ys) - 4, max(xs) + 4, max(ys) + 4)
        deep = name.startswith("dark")
        m = mat(f"pillow-{name}", (1, 1, 1), .92, image=drawn(dark if deep else light, area, kit["strokes"], wash=kit.get("wash", ()), **{"fill": 110, "seed": seed + i, "amount": .13, "size": (50, 11), **k}))
        shape = {q: v for q, v in kit.items() if q not in ("strokes", "wash")}
        out += sculpted_pillow(f"pillow{i}", eye, m, pipe_dark if deep else pipe, area=area, **shape)
    return tag(out, texel=3)


# -- folded things ---------------------------------------------------------------------------------------


def soft_pad(name, w, d, t, material, seed=1, wave=0.004, uv=3.0, nx=30, sag=0.0, folds=1, square=0.0):
    """One fold of thick cloth: a pad with fully rounded long edges and soft ends, its rim wandering a little.
    `folds` > 1 pinches the rim between that many layers, `square` (0..1) fills out the ends and corners. Middle of its underside at the origin, w along X."""
    r = np.random.default_rng(seed)
    n = 40 + 28 * (folds - 1)
    q = np.linspace(0, 2 * math.pi, n, endpoint=False)
    q = q - .22 * np.sin(2 * q)                               # more points round the rims
    R = t / 2; E = R * (1.3 - .7 * square)
    # the section across Y: two round edges joined by flat runs
    sec = np.stack([np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .22 * (d / 2), np.sign(np.sin(q)) * np.abs(np.sin(q)) ** .72 * R], 1)
    pinch = sum(np.exp(-((sec[:, 1] / t + .5 - k / folds) * folds / .16) ** 2) for k in range(1, folds)) if folds > 1 else np.zeros(n)
    pinch = pinch * (np.abs(sec[:, 0]) > d * .42) * t / folds * .50
    bump = tex.fbm(64, 64, 3, 4, 3, seed) - .5
    x = np.concatenate([-w / 2 + E * (1 - np.cos(np.linspace(0, math.pi / 2, 7)))[:-1], np.linspace(-w / 2 + E, w / 2 - E, nx), w / 2 - E * (1 - np.cos(np.linspace(math.pi / 2, 0, 7)))[1:]])
    V, uvs = [], []
    ends = r.uniform(-1, 1, 2)
    for i, xx in enumerate(x):
        e = max(0, abs(xx) - (w / 2 - E)) / E
        k = math.sqrt(max(1 - e * e, 0.0004))
        u = i / (len(x) - 1)
        for j, (y, z) in enumerate(sec):
            b = bump[int(u * 63), int(j / n * 63)]
            yy = y - np.sign(y) * (R * .9 * (1 - k) + pinch[j]) + (b * 2 * wave if abs(y) > d * .4 else 0) + (bump[int(u * 63), 7] * wave)
            zz = R + z * (.25 + .5 * square + (.75 - .5 * square) * k) + b * wave * (z > 0) - sag * (2 * u - 1) ** 2 * (z > 0)
            V.append((xx + (ends[0] if xx < 0 else ends[1]) * .004 * (y / d) * 2, yy, zz)); uvs.append((xx * uv, (j / n) * (2 * d + 2 * t) * uv))
    m = len(x)
    f = [(i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n) for i in range(m - 1) for j in range(n)]
    f += [tuple(range(n)), tuple((m - 1) * n + j for j in range(n))[::-1]]
    o = mesh_obj(name, V, f, material, uvs, True)
    face_out(o)
    return box_uv(o, uv)


def folded(name, w, d, material, layers=2, t=0.026, seed=1, wave=0.004, uv=3.0, square=0.0):
    """A towel or blanket folded flat, `layers` thick, folds toward -Y; stands on z = 0. w along X."""
    return soft_pad(name, w, d, t * layers, material, seed, wave, uv, sag=t * .12 * (1 - square), folds=layers, square=square)


def towel_fold(name, w, d, t, material, seed=1, corner=.030, slit=.012, uv=3.0):
    """A thick towel folded once: rounded corners and one round edge all round, open only on its -X side, where a dark slit
    shows between the two layers and dies away before the corners. Middle of its underside at the origin, w along X."""
    r = np.random.default_rng(seed); n, R = 132, t / 2
    X, Y = w / 2 - corner, d / 2 - corner
    q, out = [], []                                           # the rim: straight sides and round corners, and which way each point faces
    for k, (x, y) in enumerate(((X, Y), (-X, Y), (-X, -Y), (X, -Y))):
        for a in np.linspace(0, math.pi / 2, 12) + k * math.pi / 2:
            q.append((x, y)); out.append((math.cos(a), math.sin(a)))
        x2, y2 = ((-X, Y), (-X, -Y), (X, -Y), (X, Y))[k]
        for t2 in np.linspace(0, 1, n // 4 - 11)[1:]:
            q.append((x + (x2 - x) * t2, y + (y2 - y) * t2)); out.append((math.cos(a), math.sin(a)))
    q, out, n = np.array(q), np.array(out), len(q)
    rough, soft = tex.noise(64, n, 40, 66, seed) - .5, tex.fbm(64, 64, 3, 3, 3, seed) - .5
    slant = r.uniform(-1, 1) * .006
    rows = np.concatenate([np.linspace(-math.pi / 2, math.pi / 2, 21), [None] * 5])
    V = []
    for j, up in enumerate(rows):
        if up is None:                                        # the top, drawn in to its middle
            k = 1 - (j - 20) / 5.0
            for i in range(n):
                x, y = q[i] * k + out[i] * (corner - R * .8) * k
                V.append((x, y, t + soft[int((x / w + .5) * 60), int((y / d + .5) * 60)] * .010 * (1 - k ** 4)))
            continue
        z, reach = R + R * math.sin(up), corner - R * (1 - math.cos(up)) * .8
        for i in range(n):
            open_ = np.clip((-out[i, 0] - .35) / .3, 0, 1) * math.exp(-((z - R * (.95 + .12 * soft[i % 64, 5])) / .0030) ** 2) * slit
            k = reach - open_ + rough[j, i] * .0024 + soft[i % 64, 20] * .004
            V.append((q[i, 0] + out[i, 0] * k + slant * (z / t) * (out[i, 0] < 0), q[i, 1] + out[i, 1] * k, z))
    f = [(j * n + i, j * n + (i + 1) % n, j * n + n + (i + 1) % n, j * n + n + i) for j in range(len(rows) - 1) for i in range(n)]
    o = mesh_obj(name, V, f, material, None, True)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(o.data); bm.free()
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    face_out(o)
    return box_uv(o, uv)


@tex.cached
def woven(path, step=3.4, amount=.10, seed=5):
    """A drawn picture with the grain of a coarse weave laid over it: little knots `step` pixels apart, in no direction."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    im = np.asarray(Image.open(path).convert("RGB"), np.float32) / 255
    r = np.random.default_rng(seed)
    g = gaussian_filter(r.normal(size=im.shape[:2]).astype(np.float32), step * .32) - .6 * gaussian_filter(r.normal(size=im.shape[:2]).astype(np.float32), step * .8)
    return np.clip(im * (1 + np.clip(g / g.std(), -2.4, 2.4) * amount)[..., None], 0, 1)


def wet_glass(amount=1.0, strings=1.0):
    """A pane with the rain strung down it in thin wandering trails of beads; `amount` = how much of it, `strings` = how
    much of that hangs in trails."""
    return mat("rain-glass-strung", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True, amount=amount, strings=strings)


def towelling(name, color, seed=1):
    """Terry cloth: fine loops over soft shading."""
    return mat(name, (1, 1, 1), 0.98, image=terry(color, seed), double=True)


@tex.cached
def terry(color, seed=1, size=512):
    loops = tex.noise(size, size, 230, 230, seed) * .6 + tex.noise(size, size, 120, 120, seed + 1) * .4
    soft = tex.fbm(size, size, 3, 3, 4, seed + 2)
    return tex.tint(color, loops, .10) * (1 + (soft[..., None] - .5) * .16)


# -- floorboards ----------------------------------------------------------------------------------------


def between(spots, X, Y, reach):
    """A smooth field through `spots` = [(x, y, (r, g, b)), ...] at the points X, Y; each is felt for about `reach`."""
    q = np.array([(x, y, *k) for x, y, k in spots], np.float32)
    w = 1 / ((X[..., None] - q[:, 0]) ** 2 + (Y[..., None] - q[:, 1]) ** 2 + reach ** 2) ** 1.7
    return np.stack([(w * q[:, c]).sum(-1) / w.sum(-1) for c in (2, 3, 4)], -1)


@tex.cached
def boards(color, floor, light, size=2048, width=.125, seed=7, joint_dark=.72, joint=.0062, shade=()):
    """Narrow straight polished boards along X over the whole `floor` = (x0, x1, y0, y1). `light` = [(x, y, colour), ...]
    is what lies in the polish: the bulb's warm shine, the window's violet, the dark by the wall. `shade` =
    [((x0, x1, y0, y1), soft, k), ...] are soft rectangles k times as light: reflections, and the dark where things stand."""
    from PIL import Image
    from scipy.ndimage import gaussian_filter
    r = np.random.default_rng(seed)
    x0, x1, y0, y1 = floor
    X, Y = np.meshgrid(np.linspace(x0, x1, size, dtype=np.float32), np.linspace(y1, y0, size, dtype=np.float32))
    row = np.floor((Y - y0) / width).astype(int)
    n = row.max() + 1
    start = r.uniform(0, 1.9, n)
    board = np.floor((X - x0 + start[row]) / 1.9).astype(int) + row * 7
    tone = r.uniform(-1, 1, board.max() + 1)[board]
    noise = lambda sy, sx: (lambda q: q / q.std())(gaussian_filter(r.normal(size=(size, size)).astype(np.float32), (sy, sx)))
    grain = noise(1.0, 110) * .05 + noise(4, 170) * .045 + noise(1.6, 26) * .022
    seam = np.exp(-(((Y - y0) / width - row) * width / joint) ** 2)
    end = np.exp(-(((X - x0 + start[row]) % 1.9) / .004) ** 2)
    k = size // 256
    lit = between(light, X[::k, ::k] + noise(6, 60)[::k, ::k] * .05, Y[::k, ::k], .10)
    lit = np.stack([np.asarray(Image.fromarray(lit[..., c]).resize((size, size), Image.BICUBIC)) for c in range(3)], -1)
    sheen = np.clip(lit.mean(-1) - .9, 0, 1.5) * noise(2, 150) * .09                            # the shine lies in streaks
    c = np.asarray(color)[None, None] * lit * (1 + tone * .055 + grain + sheen)[..., None]
    for (a, b, lo, hi), soft, k in shade:
        inside = np.clip(np.minimum(X - a, b - X) / soft + .5, 0, 1) * np.clip(np.minimum(Y - lo, hi - Y) / soft + .5, 0, 1)
        c = c * (1 + (np.asarray(k, np.float32) - 1) * (inside * inside * (3 - 2 * inside))[..., None])
    return np.clip(c * (1 - joint_dark * np.maximum(seam, end))[..., None], 0, 1)


# -- a chair, a chest ------------------------------------------------------------------------------------


def face_out(o):
    """Turn every face outward."""
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()


@tex.cached
def tweed(color, seed=1, size=1024):
    """Upholstery with a coarse woven grain, for an 0.8 m repeat."""
    grain = tex.noise(size, size, 300, 230, seed) * .6 + tex.noise(size, size, 150, 420, seed + 1) * .4
    soft = tex.fbm(size, size, 4, 4, 4, seed + 2)
    return tex.tint(color, grain, .11) * (1 + (soft[..., None] - .5) * .10)


def loft(name, rings, material, n=72):
    """A closed skin over `rings`, each a loop of (x, y, z) points in the same order, capped at both ends."""
    v = [tuple(p) for ring in rings for p in ring]
    f = [(i * n + k, i * n + (k + 1) % n, i * n + n + (k + 1) % n, i * n + n + k) for i in range(len(rings) - 1) for k in range(n)]
    for i, ring in ((0, rings[0]), (len(rings) - 1, rings[-1])):
        v.append(tuple(np.mean(ring, axis=0))); c = len(v) - 1
        f += [(c, i * n + k, i * n + (k + 1) % n) if i else (c, i * n + (k + 1) % n, i * n + k) for k in range(n)]
    o = mesh_obj(name, v, f, material)
    face_out(o); box_uv(o)
    return smooth_angle(o)


def round_loop(points, middle, soft=1.2, n=72):
    """`n` offsets from `middle`, evenly turned, to the outline through `points`, its corners rounded."""
    from scipy.ndimage import gaussian_filter1d
    P = np.array(points, float) - middle
    P = np.concatenate([P[:-1] + (P[1:] - P[:-1]) * t for t in np.linspace(0, .95, 20)[:, None, None]] + [P[-1:] + (P[:1] - P[-1:]) * t for t in np.linspace(0, .95, 20)[:, None, None]])
    a = np.arctan2(P[:, 1], P[:, 0]); o = np.argsort(a)
    t = np.linspace(-np.pi, np.pi, n, endpoint=False)
    r = gaussian_filter1d(np.interp(t, a[o], np.hypot(*P[o].T), period=2 * np.pi), soft, mode="wrap")
    return np.stack([np.cos(t) * r, np.sin(t) * r], 1)


def reading_chair(cloth=None, wood=None):
    """An upholstered chair with a low padded back in a slim timber frame, facing +X; origin on the floor below its back."""
    cloth = cloth or mat("chair-cloth", (1, 1, 1), 0.95, image=tweed((0.415, 0.375, 0.355), 51))
    wood = wood or mat("chair-wood", (1, 1, 1), 0.5, image=tex.wood((0.31, 0.265, 0.245), 0.6, 9))
    both = lambda half: half + [(-y, z) for y, z in half[::-1]]
    plane = lambda z: -.10 - .19 * (z - .42)                      # the back leans away from the seat
    rear = round_loop(both([(-.02, .757), (-.10, .757), (-.145, .745), (-.178, .715), (-.228, .640), (-.232, .607), (-.215, .56), (-.17, .48), (-.12, .45), (-.02, .44)]), (0, .60))
    rim = round_loop(both([(-.028, .767), (-.071, .760), (-.097, .742), (-.120, .717), (-.152, .687), (-.174, .662), (-.185, .635), (-.187, .607), (-.182, .576), (-.168, .526), (-.165, .495), (-.139, .458), (-.064, .426)]), (0, .60))
    ring = lambda loop, out, k=1.0: [(plane(.60 + z * k) + out, y * k, .60 + z * k) for y, z in loop]
    out = [loft("chair-back", [ring(rear, .004, .55), ring(rear, .001, .93), ring(rear, .006), ring(rear * .45 + rim * .55, .026), ring(rim, .040), ring(rim, .046, .95), ring(rim, .040, .5)], cloth)]
    pad = round_loop([(-.09, -.125), (.03, -.132), (.13, -.135), (.225, -.155), (.258, -.125), (.278, -.07), (.281, 0), (.279, .09), (.268, .20), (.241, .275), (.200, .300), (-.09, .295)], (.095, .083), 1.6)
    flat = lambda k, z: [(.095 + x * k, .083 + y * k, z) for x, y in pad]
    out.append(loft("chair-seat", [flat(.80, .417), flat(.965, .423), flat(1, .437), flat(.985, .452), flat(.92, .463), flat(.7, .472), flat(.35, .476)], cloth))

    def bar(pts, w, t):
        """A flat timber bar along points, its wide face to the rear, mitred at the bends."""
        P, v, f = [Vector(p) for p in pts], [], []
        for i, p in enumerate(P):
            a, b = (P[max(i, 1)] - P[max(i, 1) - 1]).normalized(), (P[min(i + 1, len(P) - 1)] - P[min(i + 1, len(P) - 1) - 1]).normalized()
            d = (a + b).normalized(); s = d.cross(Vector((-1, 0, 0))).normalized(); n = s.cross(d).normalized()
            v += [p + s * x * w / 2 / max(d.dot(a), .5) + n * y * t / 2 for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for i in range(len(P) - 1):
            f += [(i * 4 + k, i * 4 + (k + 1) % 4, i * 4 + 4 + (k + 1) % 4, i * 4 + 4 + k) for k in range(4)]
        o = mesh_obj("chair-frame", v, f + [(3, 2, 1, 0), tuple(len(P) * 4 - 4 + k for k in range(4))], wood)
        face_out(o); box_uv(o)
        modify(o, "BEVEL", width=.003, segments=2, limit_method="ANGLE")
        return to_mesh(o)
    half = [(plane(z) - .008, y, z) for y, z in ((-.148, .704), (-.192, .605), (-.097, .462), (-.075, .40))] + [(-.135, -.10, .20), (-.180, -.13, 0)]
    out.append(bar([(x, -y, z) for x, y, z in half[::-1]] + half, .038, .020))
    out.append(loft("chair-rail", [flat(.90, .394), flat(.965, .397), flat(.965, .420), flat(.80, .4205)], wood))
    for y, s in ((-.075, -1), (.240, 1)):
        out.append(bar([(.245, y, .40), (.262, y + s * .015, .20), (.275, y + s * .03, 0)], .032, .026))
    return tag(out, texel=2)


def chest(w, d, h, rows, cols, material, line=None, grips=True):
    """A chest of drawers with its back at y = 0, facing -Y; origin on the floor, middle of the back."""
    gap = mat("cabinet-gap", (0.05, 0.05, 0.055), 0.9)
    out = [box("chest", (w - .03, d - .03, h - .06), (0, -d / 2 + .012, .04), gap, base=True), box("chest-top", (w, d, .024), (0, -d / 2, h - .024), material, .003, base=True)]
    out += [box("chest-side", (.022, d, h - .024), (s * (w / 2 - .011), -d / 2, 0), material, .003, base=True) for s in (-1, 1)]
    cw, rh = (w - .05) / cols, (h - .024 - .05) / rows
    for i in range(cols):
        for j in range(rows):
            x, z = -w / 2 + .025 + cw * (i + .5), .045 + rh * j
            out.append(box("chest-drawer", (cw - .006, .018, rh - .008), (x, -d + .012, z), material, .003, base=True))
            if grips:
                out.append(box("chest-grip", (min(.12, cw * .3), .012, .012), (x, -d + .0035, z + rh - .016), gap, .002, base=True))
    if line:
        out.append(edge_line([(-w / 2, -d, h - .001), (w / 2, -d, h - .001)], line))
    return out


@tex.cached
def turned(path):
    """A texture a quarter turn round: boards that run along X instead of Y."""
    from PIL import Image
    return Image.open(path).convert("RGB").transpose(Image.ROTATE_90)


def quiet_bulbs(objs):
    """Keep a lamp's glowing parts out of the bake: they are too small to sample cleanly (they leave
    warm specks on the walls), and the lights set round the lamp do their work, so its shade must not stand in their way."""
    for o in objs:
        if o.type == "MESH" and o.get("light") == "none":
            o.visible_diffuse = o.visible_glossy = o.visible_shadow = False
            for m in o.data.materials:
                m.cycles.emission_sampling = "NONE"
    return objs
