"""Drawn light and drawn pictures laid on real surfaces: for what the painter did with a pen and no bake can hold.

`Drawing` is a sheet in his pixels; `drawn` lays it on a mesh through his eye, so that a plane keeps its right shapes from anywhere.
`gloss` is the same for round polished things, `shaded` an even light that favours some directions, `wisps` steam, and
`surround` carries a window's picture on round the room."""

from __future__ import annotations

import math

import bpy
import numpy as np
from PIL import Image, ImageDraw
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter, map_coordinates

from kw3d import tex
from kw3d.core import mat, mesh_obj, tag

INK = (13, 12, 16)
LIT = .8            # the even light under which drawn pictures are stored (build.bake keeps it: tag(given=))


def as_seen(rgb):
    """Colours as the painter sees them -> what a material must hold under the constant light LIT. The app's finish lifts the
    darks a little and greens the greys, so both are held down here."""
    rgb = np.clip(rgb - .034 * np.clip(1 - rgb / .36, 0, 1), 0, 1) * (1.0, .968, .985)
    x = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4) / LIT
    return np.clip(np.where(x < .0031308, x * 12.92, 1.055 * np.maximum(x, 1e-6) ** (1 / 2.4) - .055), 0, 1)


class Drawing:
    """A picture of `rect` (his pixels), `k` times as fine, painted in layers of soft lines and shapes, 0..255."""

    def __init__(self, rect, k):
        self.rect, self.k = rect, k
        self.w, self.h = round((rect[2] - rect[0]) * k), round((rect[3] - rect[1]) * k)
        self.rgb = np.zeros((self.h, self.w, 3), np.float32); self.alpha = np.ones((self.h, self.w, 1), np.float32)

    def tones(self, marks):
        """Fill it with colours that run smoothly between measured ones: (x, y, r, g, b)."""
        x0, y0, x1, y1 = self.rect
        m = np.array(marks, float); gy, gx = np.mgrid[y0:y1:40j, x0:x1:60j]
        t = RBFInterpolator(m[:, :2], m[:, 2:], kernel="linear", smoothing=1)(np.stack([gx.ravel(), gy.ravel()], 1)).reshape(40, 60, 3)
        yy, xx = np.mgrid[0:39:self.h * 1j, 0:59:self.w * 1j]
        self.rgb = np.clip(np.stack([map_coordinates(t[..., c], [yy, xx], order=1) for c in range(3)], -1), 8, 255).astype(np.float32)
        return self

    def layer(self, shapes, colour, blur=.25, power=1.0):
        """Shapes of one colour, laid on together: ("line", points, width), ("poly", points), ("dot", x, y, r), ("arc", x, y, rx, ry, from, to, width)."""
        s = 2; k = self.k * s
        im = Image.new("L", (self.w * s, self.h * s)); d = ImageDraw.Draw(im)
        at = lambda p: ((p[0] - self.rect[0]) * k, (p[1] - self.rect[1]) * k)
        for kind, *v in shapes:
            if kind == "line":
                w = max(1, round(v[1] * k)); d.line([at(p) for p in v[0]], fill=255, width=w, joint="curve")
                for p in v[0] if w > 4 else ():
                    q = at(p); d.ellipse((q[0] - w / 2, q[1] - w / 2, q[0] + w / 2, q[1] + w / 2), fill=255)
            elif kind == "poly":
                d.polygon([at(p) for p in v[0]], fill=255)
            elif kind == "dot":
                q = at(v[:2]); d.ellipse((q[0] - v[2] * k, q[1] - v[2] * k, q[0] + v[2] * k, q[1] + v[2] * k), fill=255)
            else:
                x, y, rx, ry, a, b, w = v; q = at((x, y))
                d.arc((q[0] - rx * k, q[1] - ry * k, q[0] + rx * k, q[1] + ry * k), a, b, fill=255, width=max(1, round(w * k)))
        a = np.asarray(im.resize((self.w, self.h), Image.BOX), np.float32) / 255
        a = (gaussian_filter(a, blur * self.k) if blur else a)[..., None] * power
        self.rgb = self.rgb * (1 - a) + np.array(colour, np.float32) * a
        self.alpha = np.maximum(self.alpha, a)
        return self

    def picture(self, alpha=False, lit=True):
        """The finished picture; `lit`: held as `drawn` stores it, under its even light."""
        rgb = np.clip(self.rgb / 255, 0, 1)
        rgb = as_seen(rgb) if lit else rgb
        return np.dstack([rgb, self.alpha]) if alpha else rgb


def drawn(name, eye, points, faces, rect, image, alpha=False, **marks):
    """A surface that carries a Drawing where the painter sees it, stored under an even light (kw3d.cover.as_seen)."""
    m = mat(f"{name}-drawn", (1, 1, 1), 1.0, image=image, alpha_image=alpha, double=alpha)
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    q = eye.see(np.array(points, float))
    uv = np.stack([(q[:, 0] - rect[0]) / (rect[2] - rect[0]), 1 - (q[:, 1] - rect[1]) / (rect[3] - rect[1])], 1)
    return tag(mesh_obj(name, points, faces, m, uv), light="vertex", given=LIT, **marks)


def sheet(place, us, vs):
    """Points and faces of a flat grid: place(u, v) -> (x, y, z)."""
    n = len(us)
    return [place(u, v) for v in vs for u in us], [(k, k + 1, k + n + 1, k + n) for j in range(len(vs) - 1) for i in range(n - 1) for k in [j * n + i]]


@tex.cached
def gloss_strokes(dark, streaks, w=512, h=64):
    """Round, dark and polished, as seen from the front: `streaks` = (where round it 0..1, width, colour, power)."""
    x = np.linspace(0, 1, w)[None, :, None]
    a = np.ones((h, w, 3)) * np.array(dark, float) / 255
    for at, wide, colour, power in streaks:
        k = np.exp(-np.abs((x - at) / wide) ** 2.6) * power
        a = a * (1 - k) + np.array(colour, float) / 255 * k
    return as_seen(np.clip(a, 0, 1))


def gloss(name, dark, streaks):
    m = mat(name, (1, 1, 1), 1.0, image=gloss_strokes(dark, streaks), double=True)
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    return m


def even(parts):
    return tag(parts, light="vertex", given=LIT)


def own_paint(objs):
    """Give meshes their own copies of their materials. One that keeps its light in its vertices must not share a material with
    light-mapped ones: the map travels on the material, and would be drawn over it."""
    for o in objs if isinstance(objs, (list, tuple)) else [objs]:
        for slot in o.material_slots:
            name = f"{slot.material.name}-apart"
            own = bpy.data.materials.get(name)
            if not own:
                own = slot.material.copy(); own.name = name
            slot.material = own
    return objs


def shaded(o, low, lobes):
    """Drawn light: `low` everywhere, and for each of `lobes` = (direction, power) more where the surface turns that way."""
    n = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("normal", n); n = n.reshape(-1, 3)
    k = np.full(len(n), float(low))
    for way, power in lobes:
        w = np.asarray(way, float); k += power * np.clip(n @ (w / np.linalg.norm(w)), 0, 1)
    o.data.attributes.new("given", "FLOAT", "POINT").data.foreach_set("value", k.astype(np.float32))
    return tag(o, light="vertex", given=1.0)


def pooled(o, low, pools=()):
    """Drawn light for a wall the painter looks through, where his lamps would only leave stray patches: `low` everywhere, more
    round each of `pools` = (point, power, size in metres)."""
    p = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    k = low + sum(power * np.exp(-(np.linalg.norm(p - at, axis=1) / size) ** 2) for at, power, size in pools)
    o.data.attributes.new("given", "FLOAT", "POINT").data.foreach_set("value", (np.ones(len(p)) * k).astype(np.float32))
    o.visible_camera = False
    return own_paint(tag(o, light="vertex", given=1.0))


@tex.cached
def wisp_strokes(masses, w=640, h=560, power=.42, color=(.615, .56, .57), seed=1, haze=0.0):
    """Steam as the painter drew it: soft billows leaning and curling as they rise, a few brighter folds in them, inside
    `masses` = (x, y, across, up, how much) in shares of the sheet; nothing at the sheet's own edge. `haze` (0..1) melts the
    curls into one another, for a thin breath of it."""
    n = 1024; y, x = np.mgrid[0:h, 0:w].astype(float) / max(w, h)
    look = lambda cells, up, octaves, e, X, Y: map_coordinates(tex.fbm(n, n, cells, up, octaves, seed + e), [np.mod(Y, 1) * n, np.mod(X, 1) * n], order=1, mode="wrap") - .5
    X, Y = x + .34 * look(3, 3, 3, 1, x, y), y + .26 * look(3, 3, 3, 2, x, y)          # the air has turned over once,
    X, Y = X + .13 * look(6, 6, 3, 3, X, Y), Y + .10 * look(6, 6, 3, 4, X, Y)          # and its eddies once more
    cloud = np.clip(.5 + 2.1 * look(4, 9, 4, 5, X, Y), 0, 1)
    fold = np.clip(1 - np.abs(look(3, 8, 2, 6, X, Y)) * 7, 0, 1) ** 2
    cloud += haze * (.25 + .75 * gaussian_filter(cloud, max(w, h) / 24) - cloud); fold = fold * (1 - .75 * haze)
    m = np.zeros((h, w)); u, v = np.meshgrid(np.linspace(0, 1, w), np.linspace(0, 1, h))
    for cx, cy, a, b, k in masses:
        m = np.maximum(m, k * np.exp(-(((u - cx + (cy - v) * .12) / a) ** 2 + ((v - cy) / b) ** 2) ** 1.3))
    edge = np.clip(np.minimum(u, 1 - u) / .10, 0, 1) * np.clip(np.minimum(v, 1 - v) / .08, 0, 1)
    al = np.clip((cloud * 1.05 + fold * cloud * .55 - .14) * m, 0, 1) * edge * power
    return np.dstack([np.ones((h, w, 1)) * color, np.clip(gaussian_filter(al, max(w, h) / 260), 0, 1)])


def wisps(name, eye, rect, depth, masses, power=.42, seed=1, haze=0.0):
    """`wisp_strokes` on a sheet facing the painter over his pixels `rect`, `depth` metres into the picture."""
    x0, y0, x1, y1 = rect
    m = mat(name, (1, 1, 1), 1.0, image=wisp_strokes(masses, (x1 - x0) * 2, (y1 - y0) * 2, power, seed=seed, haze=haze), alpha_image=True, double=True)
    p = lambda x, y: tuple(np.array(eye.at) + np.array(eye.ray(x, y)) * depth / float(np.dot(eye.ray(x, y), eye.f)))
    o = mesh_obj(name, [p(x0, y1), p(x1, y1), p(x1, y0), p(x0, y0)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none")


def surround(eye, image, rect, radius=13.0, strength=.86, turns=(8, 172)):
    """The street on a drum round the painter, so that it fills the window from anywhere in the room: exactly his picture where he
    looks, carried on mirrored to either side. The drum's foot is where his picture ends; from there wet ground comes in to the house,
    giving the picture back. `turns`: from where to where, degrees from +Y."""
    x0, y0, x1, y1 = rect; at = np.array(eye.at); f = np.array(eye.f); mid = math.atan2(f[0], f[1]); lens = eye.k * 720
    n = 82; v, uv = [], []; angles = np.radians(np.linspace(*turns, n + 1))
    heights = np.linspace(-9, 9.5, 400); ahead = at + np.stack([np.full(400, math.sin(mid) * radius), np.full(400, math.cos(mid) * radius), heights - at[2]], 1)
    foot = float(np.interp(-y1, -eye.see(ahead)[:, 1], heights))

    def put(az, r, z, back=0.0):
        """A point of drum or ground at the azimuth, with the pixel it shows; `back`: how far up the picture the ground mirrors."""
        off = az - mid; c = max(-.52, min(.52, off))
        px, py = eye.see((at + (math.sin(mid + c) * radius, math.cos(mid + c) * radius, z - at[2]))[None])[0]
        u = (px + (off - c) * 1.35 * lens - x0) / (x1 - x0); u = abs((u + 1) % 2 - 1)
        v.append((at[0] + math.sin(az) * r, at[1] + math.cos(az) * r, z)); uv.append((min(max(u, .002), .998), min(max(1 - (py - y0) / (y1 - y0) + back, .004), .996)))

    drum = np.linspace(foot, 9.5, 23); ground = radius * np.array([1, .9, .78, .64, .5, .36, .22, .08])
    for z in drum:
        for az in angles:
            put(az, radius, z)
    for r in ground:
        for az in angles:
            put(az, r, foot, .16 * (1 - r / radius))
    fs = [(k, k + 1, k + n + 2, k + n + 1) for j in range(len(drum) + len(ground) - 1) if j != len(drum) - 1 for i in range(n) for k in [j * (n + 1) + i]]
    o = mesh_obj("street", v, fs, mat("street-picture", (0, 0, 0), 1.0, emit="image", image=image, emit_strength=strength, double=True), uv, True)
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", part="vista", fx="backdrop")


@tex.cached
def rain_strokes(w, h, k=3.4, seed=12, columns=135, dust=1.0):
    """Rain before a night view as the painter dots it: hanging columns of fine bright beads, a few drawn into threads, dust between (alpha)."""
    r = np.random.default_rng(seed)
    d = Drawing((0, 0, w, h), k); d.rgb[:] = (186, 186, 208); d.alpha[:] = 0
    dim, mid, bright, threads = [], [], [], []
    for _ in range(columns):
        x, y, end = r.random() * w, r.random() ** 1.6 * h, 0
        end, gap, k0 = min(h, y + 30 + 170 * r.random()), 3.5 + 6 * r.random(), r.random()
        if r.random() < .22:
            threads.append(("line", [(x, y), (x, y + 20 + 60 * r.random())], .45))
        while y < end:
            (bright if k0 > .66 and r.random() < .7 else mid if r.random() < .6 else dim).append(("dot", x + r.normal() * .45, y, .40 + .34 * r.random() ** 2))
            if r.random() < .05:
                mid.append(("line", [(x, y), (x, y + 2 + 4 * r.random())], .5))
            y += gap * (.4 + 1.2 * r.random())
    for _ in range(int(w * h / 38 * dust)):
        dim.append(("dot", r.random() * w, r.random() * h, .28 + .34 * r.random() ** 3))
    for _ in range(int(w * h / 240 * dust)):
        mid.append(("dot", r.random() * w, r.random() * h, .38 + .35 * r.random() ** 2))
    d.layer(threads, d.rgb[0, 0], .2, .16).layer(dim, d.rgb[0, 0], .12, .46).layer(mid, d.rgb[0, 0], .12, .66).layer(bright, (226, 224, 238), .12, .92)
    return d.picture(True, False)


def hanging_rain(eye, rect, y, seed=12, columns=135, dust=1.0):
    """`rain_strokes` in an upright plane: a doorway, a pane."""
    pts, faces = sheet(lambda u, v: eye.on(u, v, y=y), np.linspace(rect[0], rect[2], 7), np.linspace(rect[3], rect[1], 5))
    m = mat(f"rain-beads-{seed}", (1, 1, 1), 1.0, image=rain_strokes(rect[2] - rect[0], rect[3] - rect[1], seed=seed, columns=columns, dust=dust), alpha_image=True, double=True)
    q = eye.see(np.array(pts, float))
    o = mesh_obj("rain-beads", pts, faces, m, np.stack([(q[:, 0] - rect[0]) / (rect[2] - rect[0]), 1 - (q[:, 1] - rect[1]) / (rect[3] - rect[1])], 1))
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")
