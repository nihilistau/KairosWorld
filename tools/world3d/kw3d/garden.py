"""Outdoor things: decks, lounges, festoon lights, fences, pools, the barbecue, the night sky.

Built at the origin unless noted; use core.move() to place. Timber pieces run their grain along
their longest side."""

from __future__ import annotations

import math

import bpy
import bmesh
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

from kw3d import core, tex
from kw3d.cloth import settle
from kw3d.core import (box, grid, join, lathe, link, mat, mesh_obj, move, point, smooth_angle, spot, tag, to_mesh, tube)
from kw3d.props import black_metal, glow, window

BULB = (1.0, 0.82, 0.62)
INDOORS = (1.0, 0.845, 0.72)       # lamplight seen from outside: paler than it feels within


class Eye:
    """The painter's eye, for placing distant things straight from the picture (1280 by 720 pixels). Takes
    the same numbers as core.hero(), for a level camera."""

    def __init__(self, at, look, fov, shift=(0.0, 0.0)):
        self.at = Vector(at)
        self.f = (Vector(look) - self.at).normalized()
        self.r = self.f.cross(Vector((0, 0, 1))).normalized()
        self.k = 360 / math.tan(math.radians(fov) / 2)
        self.cx, self.cy = 640 - shift[0] * 1280, 360 + shift[1] * 1280

    def ray(self, px, py):
        return self.f + self.r * ((px - self.cx) / self.k) + Vector((0, 0, (self.cy - py) / self.k))

    def far(self, px, py, depth):
        """The point seen at a pixel, `depth` metres into the picture."""
        return tuple(self.at + self.ray(px, py) * depth)

    def floor(self, px, py, z=0.0):
        """The point seen at a pixel, on the level z."""
        d = self.ray(px, py)
        return tuple(self.at + d * ((z - self.at.z) / d.z))

    def wall(self, px, py, x=None, y=None):
        """The point seen at a pixel, on the upright plane at that x or that y."""
        d = self.ray(px, py)
        t = (x - self.at.x) / d.x if x is not None else (y - self.at.y) / d.y
        return tuple(self.at + d * t)

    def shape(self, name, pixels, depth, material):
        """A distant flat shape by its outline in the picture; `depth` is one number, or one per corner."""
        ds = depth if hasattr(depth, "__len__") else [depth] * len(pixels)
        o = mesh_obj(name, [self.far(*p, d) for p, d in zip(pixels, ds)], [tuple(range(len(pixels)))], material)
        o.data.materials[0].use_backface_culling = False
        return o


    def hang(self, name, image, rect, depth):
        """A drawing with clear edges (P.foliage, for one) hung so that it covers the picture's pixels `rect`, `depth` metres
        into it. Drawn as it is, without light."""
        x0, y0, x1, y1 = rect
        m = mat(f"drawn-{name}", (1, 1, 1), 1.0, image=image, alpha_image=True, double=True)
        o = mesh_obj(name, [self.far(x0, y1, depth), self.far(x1, y1, depth), self.far(x1, y0, depth), self.far(x0, y0, depth)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
        o.visible_diffuse = o.visible_shadow = False
        return tag(o, light="none", part="vista")


# -- timber -------------------------------------------------------------------------------------------


def timber_mat(color=(0.165, 0.135, 0.13), rough=0.8, seed=5):
    """Dark stained hardwood, the frame of nearly everything out here."""
    return mat(f"timber-{color}", (1, 1, 1), rough, image=tex.wood(color, 0.55, seed, 512, 10))


def timber(name, size, at, material, bevel=0.006, rot=(0, 0, 0), base=False, tile=0.5):
    """A box whose texture runs along its longest side, shifted so no two pieces match."""
    o = box(name, size, at, material, bevel, 2, rot, base=base)
    L = int(np.argmax(size))
    me = o.data
    uv = me.uv_layers["UVMap"].data
    h = (abs(hash((round(at[0], 3), round(at[1], 3), round(at[2], 3), name))) % 997) / 997
    for p in me.polygons:
        ax = max(range(3), key=lambda i: abs(p.normal[i]))
        across = [i for i in range(3) if i not in (ax, L)]
        a = across[0] if across else (L + 1) % 3
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co
            uv[li].uv = (c[a] / tile + h * 3 + 0.31 * ax, (c[L] if ax != L else c[(L + 1) % 3]) / tile / 2 + h)
    return o


def deck_mat(name="deck", color=(0.27, 0.205, 0.185), seed=3, wet=0.85, wetblur=1.6, ripple=0.5, along="y", rough=0.5, joints=True, **k):
    """Wet decking for deck(): the water lies in patches along each board and not in the gaps."""
    k = {"patch": 1.0, "keep": 0.10, "boards": 1 if along == "y" else 2, **k}
    return mat(name, (1, 1, 1), rough, image=boards(color, seed, gap=k.pop("gap", 7), joints=joints, worn=k.pop("worn", 0.75), grain=k.pop("grain", 0.0)), fx="wet", wet=wet, wetblur=wetblur, ripple=ripple, **k)


@tex.cached
def boards(color, seed=3, n=8, w=1024, h=2048, gap=7, vary=0.16, dark=0.62, joints=True, worn=0.75, grain=0.0):
    """Eight decking boards, each with its own tone, a dark gap with a bright `worn` edge, and butt joints
    (joints=False: boards long enough to do without). `grain` 0..1 adds the painter's long dark and light strokes along each board."""
    r = tex.rng(seed)
    base = np.asarray(Image.open(tex.wood(color, dark, seed, 1024, 12)), np.float32) / 255
    base = np.concatenate([base, base[::-1]], 0)[:h]
    if grain:
        s = tex.strokes(1024, 1024, 2600, 330, 3.0, seed + 7, math.pi / 2, 0.03); s = np.concatenate([s, s[::-1]], 0)[:h]
        s = (s - s.mean()) / (s.std() + 1e-6)
        base = base * np.clip(1 + grain * (0.24 * np.clip(s, -2, 0.6) + 0.55 * np.clip(s - 0.9, 0, 1.2)), 0.2, 2.2)[..., None]
    out = np.zeros((h, w, 3)); bw = w // n
    for i in range(n):
        col = np.roll(base, (int(r.random() * h), int(r.random() * w)), (0, 1))[:, :bw].copy()
        cut = int((i * 0.37 + r.random() * 0.2) % 1 * h)
        idx = (np.arange(h) + cut) % h
        half = int(h * (0.42 + 0.16 * r.random()))
        col[idx[:half]] *= 1 + (r.random() - 0.5) * 2 * vary
        col[idx[half:]] *= 1 + (r.random() - 0.5) * 2 * vary
        for c in (idx[0], idx[half]) if joints else ():
            col[(np.arange(-3, 3) + c) % h] *= 0.30
        x = np.arange(bw)
        edge = np.where(x < gap, 0.16, 1.0) * (1 + worn * np.exp(-((x - gap - 3) / 3.0) ** 2) - 0.30 * np.exp(-((x - bw + 1) / 4.0) ** 2))
        out[:, i * bw:(i + 1) * bw] = col * edge[None, :, None]
    return out


def deck(x0, x1, y0, y1, material, along="y", z=0.0, board=0.14, name="deck", length=3.2):
    """A flat stretch of decking between the given edges, boards running along x or y."""
    v = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    u = 8 * board
    uv = [((p[0] / u, p[1] / length) if along == "y" else (p[1] / u, p[0] / length)) for p in v]
    return mesh_obj(name, v, [(0, 1, 2, 3)], material, uv)


# -- cushions and outdoor seats --------------------------------------------------------------------------


def cushion_mat(color=(0.50, 0.45, 0.425), seed=51, creases=0.0):
    """Outdoor cloth; `creases` 0..1 draws the soft crumples of a used cushion into it."""
    return mat(f"cushion-{color}", (1, 1, 1), 0.95, image=creased(color, seed, creases) if creases else tex.linen(color, seed, amount=0.11))


@tex.cached
def creased(color, seed=51, amount=0.6, size=1024):
    """Linen with crumples: broad soft hollows, and short sharp folds with a light and a dark side."""
    cloth = np.asarray(Image.open(tex.linen(color, seed, size, 0.10)).convert("RGB").resize((size, size)), float) / 255
    r = np.random.default_rng(seed)
    big = tex.fbm(size, size, 3, 3, 3, seed + 1) - 0.5
    lit, dim = Image.new("L", (size, size), 0), Image.new("L", (size, size), 0)
    dl, dd = ImageDraw.Draw(lit), ImageDraw.Draw(dim)
    for _ in range(60):                                             # each fold: a bent, tapering stroke, light along one side of it
        x, y, a, bend = *(r.random(2) * size), r.normal(math.pi / 2, 0.75), r.normal(0, 0.9)
        L, w, t = size * (0.05 + 0.13 * r.random()), 3 + 7 * r.random(), np.linspace(0, 1, 12)
        cx, cy = x + np.cumsum(np.cos(a + bend * t)) * L / 12, y + np.cumsum(np.sin(a + bend * t)) * L / 12
        for i in range(11):
            k = max(1, int(w * math.sin(math.pi * (t[i] * 0.9 + 0.08)))); v = int(120 + 130 * (1 - t[i]))
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    if -40 < cx[i] + ox < size + 40 and -40 < cy[i] + oy < size + 40:
                        dl.line([(cx[i] + ox - w * .6, cy[i] + oy - w * .3), (cx[i + 1] + ox - w * .6, cy[i + 1] + oy - w * .3)], fill=v, width=k)
                        dd.line([(cx[i] + ox + w * .5, cy[i] + oy + w * .3), (cx[i + 1] + ox + w * .5, cy[i + 1] + oy + w * .3)], fill=v, width=k)
    f = lambda im, q: gaussian_filter(np.asarray(im, float) / 255, q, mode="wrap")
    g = f(lit, 5) * 0.6 + f(lit, 14) - f(dim, 4) * 0.6 - f(dim, 14)
    return cloth * np.clip(1 + amount * (0.42 * g + 0.45 * big), 0.4, 1.7)[..., None]


def cushion(w, d, h, material, seed=1, puff=1.0, piping=True, res=0.075, crumple=0.05):
    """A boxy seat cushion: stuffed cloth with two piped seams. Lies flat, middle at the origin, w by d,
    h thick."""
    nx, ny, nz = max(4, round(w / res)), max(4, round(d / res)), 2
    bm = bmesh.new()
    idx = {}

    def vert(i, j, k):
        if (i, j, k) not in idx:
            x, y, z = (i / nx - 0.5) * w, (j / ny - 0.5) * d, (k / nz - 0.5) * h
            idx[(i, j, k)] = bm.verts.new((x, y, z))
        return idx[(i, j, k)]
    uvl = bm.loops.layers.uv.new("UVMap")

    def quad(q, uvs):
        f = bm.faces.new([vert(*c) for c in q])
        for l, c in zip(f.loops, uvs):
            l[uvl].uv = c
    for i in range(nx):
        for j in range(ny):
            for k in (0, nz):
                q = [(i, j, k), (i + 1, j, k), (i + 1, j + 1, k), (i, j + 1, k)]
                quad(q if k else q[::-1], [(c[0] / nx * w, c[1] / ny * d) for c in (q if k else q[::-1])])
    for k in range(nz):
        for i in range(nx):
            for j in (0, ny):
                q = [(i, j, k), (i + 1, j, k), (i + 1, j, k + 1), (i, j, k + 1)]
                quad(q[::-1] if j else q, [(c[0] / nx * w, c[2] / nz * h) for c in (q[::-1] if j else q)])
        for j in range(ny):
            for i in (0, nx):
                q = [(i, j, k), (i, j + 1, k), (i, j + 1, k + 1), (i, j, k + 1)]
                quad(q if i else q[::-1], [(c[1] / ny * d, c[2] / nz * h) for c in (q if i else q[::-1])])
    r = np.random.default_rng(seed)
    for v in bm.verts:
        v.co += Vector(r.normal(0, 0.0016, 3))
    bm.verts.index_update()
    ring = lambda k: [idx[c].index for c in [(i, 0, k) for i in range(nx)] + [(nx, j, k) for j in range(ny)] + [(i, ny, k) for i in range(nx, 0, -1)] + [(0, j, k) for j in range(ny, 0, -1)]]
    rings = [ring(0), ring(nz)]
    me = bpy.data.meshes.new("cushion"); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new("cushion", me)); me.materials.append(material)
    o = settle(o, f"cushion{seed}", frames=26, pressure=0.55 * puff, shrink=-crumple, gravity=0.0, tension=30, bend=1.5, self_collide=False, mass=0.3, subdiv=1)
    out = [o]
    if piping:
        for q in rings:
            p = [tuple(o.data.vertices[i].co) for i in q]
            out.append(tube("piping", p, 0.0035, material, 4, smooth_path=False, cyclic=True, res=1))
    out = [join(out, "cushion")]
    return out[0]


def tilt(o, at, rot):
    """Place one object: `rot` in degrees."""
    o.location = at
    o.rotation_euler = [math.radians(a) for a in rot]
    return o


def slab(w, d, h, material, seed=1, crown=0.010, bevel=0.016):
    """A firm outdoor mattress: flat sides, a crisp piped edge, the top barely domed and a little uneven. Lies flat, middle at the origin."""
    r = np.random.default_rng(seed); ph = r.random(6) * 6.28
    o = box("slab", (w, d, h), (0, 0, 0), None)
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=3, profile=0.6, affect="EDGES")
    for axis, n in ((0, max(3, round(w / 0.09))), (1, max(3, round(d / 0.09)))):
        size = (w, d)[axis] / 2 - bevel
        for i in range(1, n):
            c = [0, 0, 0]; c[axis] = -size + 2 * size * i / n; k = [0, 0, 0]; k[axis] = 1
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=c, plane_no=k)
    for v in bm.verts:
        x, y = v.co.x / (w / 2), v.co.y / (d / 2)
        dome = max(0.0, 1 - x ** 4) * max(0.0, 1 - y ** 4)
        if v.co.z > 0:
            v.co.z += dome * (crown + 0.0025 * math.sin(x * 5 + ph[0] + y * 2) + 0.0020 * math.sin(y * 7 + ph[1] + x * 3))
        v.co.x += 0.0025 * math.sin(v.co.y * 9 + ph[2]) * abs(x); v.co.y += 0.0025 * math.sin(v.co.x * 8 + ph[3]) * abs(y)
    bm.to_mesh(o.data); bm.free()
    core.box_uv(o); smooth_angle(o, 50)
    o.data.materials.clear(); o.data.materials.append(material)
    return o


def edge_line(paths, width=0.0022, color=(0.36, 0.33, 0.34)):
    """The fine pale lines a painter puts where hard edges catch the light, drawn as they are along `paths`."""
    m = mat(f"edge-line-{color}", (0, 0, 0), 1.0, emit=color, emit_strength=1.0)
    o = join([tube("edge-line", p, width, m, 4, smooth_path=False) for p in paths], "edge-lines")
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", nolight=1)


@tex.cached
def _gleam(color, strength, w=256, h=64):
    """A soft bright band across a clear sheet, thinning out at both ends."""
    x, y = np.linspace(-1, 1, w)[None, :], np.linspace(-1, 1, h)[:, None]
    a = np.exp(-(y / 0.36) ** 2) * np.clip((1 - np.abs(x) ** 3), 0, 1) * (0.86 + 0.14 * np.sin(x * 23) * np.sin(x * 41 + 2))
    out = np.empty((h, w, 4)); out[..., :3] = color; out[..., 3] = np.clip(a * strength, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")


def gleam(a, b, width, up, color=(0.95, 0.80, 0.70), strength=0.8):
    """The painted flash of light on polished metal: a soft streak from `a` to `b` lying on a face that looks along `up`."""
    a, b, up = Vector(a), Vector(b), Vector(up).normalized()
    s = up.cross(b - a).normalized() * width / 2
    k = up * 0.0025
    m = mat(f"gleam-{color}-{strength}", (1, 1, 1), 1.0, image=_gleam(color, strength), alpha_image=True)
    o = mesh_obj("gleam", [tuple(p + k) for p in (a - s, b - s, b + s, a + s)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", nolight=1)


@tex.cached
def _wash(color, strength, rows, size=256, soft=False):
    """A cone of light thrown up a fence from a lamp at its foot, dimmer in the gaps between its `rows` of boards."""
    x, y = np.linspace(-1, 1, size)[None, :], np.linspace(0, 1, size)[:, None]             # y: 0 at the top
    up = 1 - y
    a = np.exp(-(x / (0.16 + 0.50 * up ** 0.8)) ** 4 * 1.4) * np.clip(1 - up, 0, 1) ** 1.3 * np.clip(up / 0.03, 0, 1) * (1 - 0.55 * np.exp(-((up * rows % 1 - 0.5) / 0.09) ** 2))
    if soft:                             # no edge at all to its sides, brightest at the foot, long gone before the top
        a = np.exp(-(x / (0.20 + 0.26 * up)) ** 2) * np.exp(-up * 1.7) * np.clip((1 - up) / 0.35, 0, 1) * np.clip(up / 0.03, 0, 1) * (1 - 0.55 * np.exp(-((up * rows % 1 - 0.5) / 0.09) ** 2))
    out = np.empty((size, size, 4)); out[..., :3] = color; out[..., 3] = np.clip(a * strength, 0, 1)
    return Image.fromarray((out * 255).astype(np.uint8), "RGBA")


def wash(x, y, z, w, h, color=(0.60, 0.42, 0.33), strength=0.6, board=0.104, soft=False):
    """A lamp's cone of light on a fence facing -Y, its foot at (x, y, z): the boards still show through it. `soft`: no edges."""
    m = mat(f"wash-{color}-{strength}-{h}-{soft}", (1, 1, 1), 1.0, image=_wash(color, strength, h / board, 256, soft), alpha_image=True)
    o = mesh_obj("wash", [(x - w / 2, y, z), (x + w / 2, y, z), (x + w / 2, y, z + h), (x - w / 2, y, z + h)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", nolight=1)


def armchair(w=0.95, d=0.78, seat=0.45, arm=0.62, back=0.90, seats=1, m=None, fabric=None, seed=1, slats=True, cushions=True, pads=None, slat=0.060, edges=None, shares=None, lean=0.19, foot=0.23, slats_n=None, pipe=None, firm=False, slat_edge=None, gap=(0.10, 0.095, 0.10)):
    """The patio's timber lounge chair (or, with more `seats`, the sofa): square legs, flat arms, a leaning
    slatted back, thick piped cushions (`pads`: how many on the seat, when not one per back). `shares`: how the backs divide the width.
    `edges`: colour of the light on the edges of arms, legs and rails; `slat_edge` the same along each of the `slats_n` slats, `gap` the dark
    behind them. `lean`: how far the back leans over, from the height `foot` up. `firm`: crisp cushions (box_cushion) with their
    seams in `pipe`. Faces -Y; origin on the floor under its middle."""
    m = m or timber_mat()
    f = fabric or cushion_mat()
    L = 0.058
    out = []
    yf, yb = -d / 2, d / 2
    top = back - 0.15                                   # the back leans `lean` over between `foot` and `top`
    a = math.degrees(math.atan2(lean, top - foot))
    line = lambda z: yb - L / 2 - lean + lean * (z - foot) / (top - foot)
    run = (top - foot) / math.cos(math.radians(a))
    for s in (-1, 1):
        x = s * (w / 2 - L / 2)
        out.append(timber("leg-f", (L, L, arm - 0.025), (x, yf + L / 2, 0), m, base=True))
        out.append(timber("leg-b", (L, L, foot + 0.05), (x, line(foot) + 0.035 * foot / 0.23, foot / 2), m, rot=(12, 0, 0)))
        out.append(timber("post", (L, L * 0.85, run + 0.04), (x, line((foot + top) / 2), (foot + top) / 2), m, rot=(-a, 0, 0)))
        out.append(timber("arm", (0.075, d - 0.13, 0.028), (x, yf + (d - 0.13) / 2 - 0.012, arm - 0.014), m, 0.009))
        out.append(timber("rail-s", (0.035, line(0.27) - yf, 0.075), (x, (line(0.27) + yf) / 2, 0.27), m))
    out.append(timber("rail-f", (w - 2 * L, 0.035, 0.085), (0, yf + L / 2, 0.27), m))
    out.append(timber("rail-b", (w - 2 * L, 0.035, 0.085), (0, line(foot) + 0.012, foot + 0.02), m))
    out.append(timber("seat-board", (w - 0.08, d - 0.20, 0.02), (0, yf + (d - 0.20) / 2 + 0.02, 0.305), m, 0))
    out.append(timber("back-top", (w - 2 * L, 0.036, 0.065), (0, line(top - 0.03), top - 0.03), m, rot=(-a, 0, 0)))
    if edges:
        t, q = arm + 0.001, w / 2 + 0.0085
        lines = [[(s * q, yf - 0.012, t), (s * q, yb - 0.17, t)] for s in (-1, 1)] + [[(s * (w / 2 - 0.066), yf - 0.012, t), (s * (w / 2 - 0.066), yb - 0.17, t)] for s in (-1, 1)]
        lines += [[(s * q, yf - 0.012, t), (s * (w / 2 - 0.066), yf - 0.012, t)] for s in (-1, 1)] + [[(s * (w / 2), yf, 0.02), (s * w / 2, yf, arm - 0.03)] for s in (-1, 1)]
        lines += [[(-w / 2 + L, yf + L / 2 - 0.018, 0.313), (w / 2 - L, yf + L / 2 - 0.018, 0.313)], [(-w / 2 + L, line(top) + 0.018, top + 0.002), (w / 2 - L, line(top) + 0.018, top + 0.002)]]
        out.append(edge_line(lines, 0.0022, edges))
    if slats:
        n = slats_n or max(6, round((w - 2 * L) / 0.092))
        for i in range(n):
            x = (i + 0.5) / n * (w - 2 * L) - (w - 2 * L) / 2
            out.append(timber("slat", (slat, 0.016, run), (x, line((foot + top) / 2 - 0.012), (foot + top) / 2 - 0.012), m, 0.003, rot=(-a, 0, 0)))
            if slat_edge:
                out.append(edge_line([[(x + slat / 2, line(z) + 0.0095, z) for z in (foot + 0.05, top - 0.075)]], 0.0012, slat_edge))
        out.append(box("back-cloth", (w - 2 * L - 0.01, 0.006, run - 0.05), (0, line((foot + top) / 2) - 0.013, (foot + top) / 2), mat(f"back-cloth-{gap}", gap, 0.95), rot=(-a, 0, 0)))
    if cushions:
        iw = w - 2 * L - 0.012
        ends = np.cumsum([0, *(shares or [1 / seats] * seats)]) * iw - iw / 2
        zc = seat + 0.235
        yc = line(zc) - 0.012 - 0.125 / math.cos(math.radians(a))
        sd = min(yc + 0.02, line(seat - 0.14) - 0.03) - yf               # stops short of the slats
        n = pads or seats
        for i in range(n):
            c = box_cushion(iw / n - 0.006, sd, 0.145, f, seed * 10 + i, pipe) if firm else cushion(iw / n - 0.006, sd, 0.145, f, seed * 10 + i)
            out.append(tilt(c, ((i + 0.5) * iw / n - iw / 2, yf + sd / 2 - 0.005, seat - 0.066), (0, 0, 0)))
        for i in range(seats):
            x = (ends[i] + ends[i + 1]) / 2
            bk = (box_cushion(ends[i + 1] - ends[i] - 0.012, 0.49, 0.155, f, seed * 10 + 5 + i, pipe, 0.036, 0.030) if firm
                  else cushion(ends[i + 1] - ends[i] - 0.03, 0.49, 0.155, f, seed * 10 + 5 + i, 1.2, crumple=0.06))
            out.append(tilt(bk, (x, yc, zc), (90 - a, 0, 0)))
    return out


def side_table(r=0.19, h=0.50, m=None, top=(0.24, 0.19, 0.16), leg=0.0085, turn=0.5, edges=None, feet=(0, 120, 240)):
    """A small round table on thin black legs, one at each of `feet` (degrees)."""
    m = m or black_metal()
    t = mat(f"round-top-{top}", (1, 1, 1), 0.45, image=tex.wood(top, 0.6, 8, 512, 9))
    o = [lathe("table-top", [(0, h - .022), (r - .006, h - .022), (r, h - .016), (r, h - .004), (r - .005, h), (0, h)], (0, 0, 0), t, 40)]
    from kw3d.core import box_uv
    box_uv(o[0], 1.6)
    for q in feet:
        a = math.radians(q) + turn
        o.append(tube("table-leg", [(math.cos(a) * r * .80, math.sin(a) * r * .80, 0), (math.cos(a) * r * .72, math.sin(a) * r * .72, h - .02)], leg, m, smooth_path=False))
    if edges:
        o.append(edge_line([[(math.cos(a) * (r + .001), math.sin(a) * (r + .001), h - .002) for a in np.linspace(0, 2 * math.pi, 41)]], 0.0014, edges))
    return o


def slat_table(w=0.96, d=1.5, h=0.36, m=None, boards_n=7, leg=0.065, apron=0.07, inset=0.0, sheen=None, edges=None):
    """A low outdoor table: a top of boards running along Y on a square-legged frame. `sheen`: a second material for the
    upper side of the top, drawn with its boards (table_top). `edges`: colour of the light on its rim and legs."""
    m = m or timber_mat()
    out = []
    bw = w / boards_n
    for i in range(boards_n):
        out.append(timber("top-board", (bw - 0.006, d, 0.028), ((i + 0.5) * bw - w / 2, 0, h - 0.014), m, 0.003))
    if sheen:
        c = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        out.append(mesh_obj("top-sheen", [(*p, h + 0.0012) for p in c], [(0, 1, 2, 3)], sheen, [(p[0] / w + 0.5, p[1] / 2 + 0.5) for p in c]))
    k = inset
    if edges:
        a, b = w / 2, d / 2
        out.append(edge_line([[(-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h), (-a, -b, h)]] + [[(sx * (a - k), sy * (b - k), 0.02), (sx * (a - k), sy * (b - k), h - 0.03)] for sx in (-1, 1) for sy in (-1, 1)], 0.0022, edges))
    for sx in (-1, 1):
        out.append(timber("apron-s", (0.028, d - 2 * k - 0.02, apron), (sx * (w / 2 - k - 0.02), 0, h - 0.028 - apron / 2), m, 0.003))
        for sy in (-1, 1):
            out.append(timber("leg", (leg, leg, h - 0.028), (sx * (w / 2 - k - leg / 2), sy * (d / 2 - k - leg / 2), 0), m, base=True))
    for sy in (-1, 1):
        out.append(timber("apron-e", (w - 2 * k - 0.02, 0.028, apron), (0, sy * (d / 2 - k - 0.02), h - 0.028 - apron / 2), m, 0.003))
    return out


def table_top(color=(0.20, 0.165, 0.155), n=7, seed=14, wet=0.35, wetblur=2.4):
    """The damp upper side of a boarded table: every board with a worn light edge, a cool sheen over it all."""
    return mat(f"table-top-{color}", (1, 1, 1), 0.6, image=boards(color, seed, n, n * 100, 1024, 9, 0.12, 0.5, False, 1.0, 0.6), fx="wet", wet=wet, wetblur=wetblur, ripple=0.2, patch=0.6, keep=0.08, cover=0.9, edge=0.3, slant=0.0)


# -- lights ------------------------------------------------------------------------------------------------


def festoon(points, watts=3.0, drop=0.055, size=0.040, every=2, wire=0.0055, strength=7.0, spare=None, shy=(0, 0, 0), halo=0.42, wire_color=(0.03, 0.03, 0.034)):
    """String lights: a bulb hanging at each of `points` (the wire passes just above them) and at the ends the
    wire runs on through `spare` points given as (start, end). Each bulb is a dim amber glass with a bright core and a
    halo `halo` metres wide. One real light per `every` bulbs, carrying the
    share of all of them; `shy` shifts those lights off the bulbs, away from a wall they would scorch. Returns [wire and sockets, bulbs]."""
    dark = mat("festoon-wire" if wire_color == (0.03, 0.03, 0.034) else f"festoon-wire-{wire_color}", wire_color, 0.6)
    glass = mat("festoon-glass", (0, 0, 0), 0.4, emit=(1.0, 0.86, 0.74), emit_strength=1.4, alpha=0.80)
    core_ = mat("festoon-core", (0, 0, 0), 0.4, emit=(1.0, 0.88, 0.74), emit_strength=strength)
    P = [Vector(p) for p in points]
    path = []
    ends = spare or (None, None)
    if ends[0]:
        path.append(Vector(ends[0]))
    for i, p in enumerate(P):
        path.append(p + Vector((0, 0, drop)))
        if i + 1 < len(P):
            path.append((p + P[i + 1]) / 2 + Vector((0, 0, drop - 0.012 * (P[i + 1] - p).length)))
    if ends[1]:
        path.append(Vector(ends[1]))
    solid = [tube("festoon-wire", [tuple(p) for p in path], wire, dark, 4, res=3)]
    bulbs, shells = [], []
    s = size
    prof = [(0, -1.18), (.35, -1.15), (.72, -.93), (.94, -.55), (1, -.15), (.92, .28), (.66, .72), (.46, 1.0), (.42, 1.2), (0, 1.2)]
    for p in P:
        solid.append(lathe("socket", [(0, 0), (s * .52, 0), (s * .55, s * .25), (s * .5, s * 1.25), (s * .22, s * 1.6), (0, s * 1.65)], tuple(p), dark, 10))
        shells.append(lathe("festoon-bulb", [(a * s, b * s - s * 1.1) for a, b in prof], tuple(p), glass, 14))
        bulbs.append(lathe("festoon-core", [(0, -.75 * s), (.42 * s, -.55 * s), (.58 * s, -.08 * s), (.36 * s, .42 * s), (0, .55 * s)], (p.x, p.y, p.z - s * 1.15), core_, 10))
        core.glow((p.x, p.y, p.z - s * 1.15), halo, "#ffbe98", 0.95)
    for i in range(0, len(P), every):
        g = P[i:i + every]
        c = sum(g, Vector()) / len(g)
        point("festoon", tuple(c - Vector((0, 0, s)) + Vector(shy)), BULB, watts * len(g), 0.05)
    b = [join(bulbs, "festoon-cores"), join(shells, "festoon-bulbs")]
    tag(b, light="none", nolight=1)
    for o in b:
        o.visible_shadow = o.visible_diffuse = False
    w = join(solid, "festoon-wire")
    return [tag(w, light="vertex"), *b]


def people_lamps(*lamps):
    """What lights the people here. The app gives a place's four strongest lamps to whoever stands in it, and out of doors
    those are spots buried in flower beds; so name up to four instead, as (at, watts, colour). They are left out of
    the bake, and every other lamp is left out of the app."""
    for o in bpy.context.scene.objects:
        if o.type == "LIGHT":
            o["nolight"] = 1
    for at, watts, color in lamps:
        point("people-lamp", at, color, watts, 0.1).hide_render = True


def garden_light(at, watts=2.0, color=(1.0, 0.70, 0.36), up=0.12, r=0.03, glowing=True):
    """A small spike light half hidden in a bed: a black cap, a bright lens, and the light above it."""
    o = [lathe("spike", [(0, 0), (r, 0), (r * 1.1, r * 1.6), (r * .9, r * 1.7), (0, r * 1.5)], at, black_metal(), 12)]
    if glowing:
        b = lathe("spike-lens", [(0, 0), (r * .8, 0), (r * .5, r * .5), (0, r * .7)], (at[0], at[1], at[2] + r * 1.55), mat("spike-lens", (1, 1, 1), 0.5, emit=(1.0, 0.74, 0.42), emit_strength=5), 10)
        tag(b, light="none", nolight=1); b.visible_shadow = b.visible_diffuse = False
        o.append(b)
    point("garden-light", (at[0], at[1], at[2] + up), color, watts, 0.03)
    return o


def frame_mat():
    """Black aluminium for the big sliding doors; stays black beside a lamp."""
    return mat("door-frame", (0.100, 0.098, 0.112), 0.85, 0.55)


def black_window(parts):
    """The beads round the panes of props.window() in the frame's own black, as out here no light picks them out."""
    for o in parts:
        for i, m in enumerate(o.data.materials):
            if m.name == "window-bead":
                o.data.materials[i] = frame_mat()
    return parts


def window_glass(amount=0.2):
    """Big clear panes under a roof: only a little of the rain reaches them."""
    return mat(f"dry-glass-{amount}", (0.6, 0.62, 0.7), 0.05, alpha=0.03, fx="rainglass", double=True, amount=amount)


def glint(eye, px, py, length=0.9, width=0.10, z=0.55, strength=1.2, color=(1.0, 0.80, 0.62)):
    """A warm streak on wet ground where the picture has one (pixel px, py): a glowing strip that looks
    straight down, so only the reflection ever sees it."""
    d = eye.ray(px, py)
    t = -eye.at.z / d.z                                  # to the ground, then on up along the mirrored ray
    hit = eye.at + d * t
    c = hit + Vector((d.x, d.y, -d.z)) * (z / -d.z)
    f = Vector((d.x, d.y, 0)).normalized(); s = Vector((f.y, -f.x, 0))
    n = 6
    v, q = [], []
    for i in range(n + 1):
        u = i / n * 2 - 1
        w = width / 2 * math.sqrt(max(0.03, 1 - u * u)) * (1 + 0.35 * math.sin(i * 2.1 + px))
        v += [tuple(c + f * u * length / 2 - s * w), tuple(c + f * u * length / 2 + s * w)]
        if i < n:
            q.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = mesh_obj("glint", v, q, mat(f"glint-{color}-{strength}", (0, 0, 0), 1.0, emit=color, emit_strength=strength))
    if o.data.polygons[0].normal.z > 0:
        o.data.flip_normals()
    o.visible_diffuse = o.visible_shadow = o.visible_camera = False
    return tag(o, light="none", part="vista")


def blurred(objs, amount=1.0):
    """The same things out of focus: leaves brushing the painter's shoulder. `amount` 0..1."""
    for o in objs:
        for i, m in enumerate(o.data.materials):
            name = f"{m.name}-soft-{amount}"
            soft = bpy.data.materials.get(name) or m.copy()
            soft.name = name; soft["soft"] = amount
            o.data.materials[i] = soft
    return objs


@tex.cached
def _shade(size=256):
    """Lamplight through a cloth shade: brightest low in the middle, falling off to its top and rim."""
    v = np.linspace(1, 0, size)[:, None]
    t = np.clip(1.05 - 0.75 * np.abs(v - 0.38) ** 1.3 / 0.45, 0, 1) * np.ones((1, size))
    return tex.ramp(t, [(0, (0.66, 0.43, 0.32)), (0.55, (0.93, 0.70, 0.54)), (1, (1.0, 0.89, 0.77))])


def shade_mat(height, strength=0.95):
    """A lit cloth lampshade `height` metres tall, for a lathe."""
    return mat(f"lit-shade-{height}-{strength}", (0.05, 0.05, 0.05), 0.9, emit="image", image=_shade(), emit_strength=strength, double=True, scale=(1, 1 / height))


def far_light(eye, px, py, depth, color=(1.0, 0.72, 0.46), r=2.0, halo=16, power=0.5):
    """A lamp a long way off, by its place in the picture: a dot `r` pixels wide in a soft halo."""
    c = [(px + math.cos(a) * r, py - math.sin(a) * r) for a in np.arange(10) / 10 * 2 * math.pi]
    core.glow(eye.far(px, py, depth), halo / eye.k * depth, color, power)
    return unlit([eye.shape("far-lamp", c, depth, flat(f"far-lamp-{color}", color))])


def downlight(at, watts=5.0, r=0.045, light=True):
    """A recessed ceiling light, glowing disc facing down."""
    o = lathe("downlight", [(0, 0), (r, 0), (r, 0.004), (0, 0.004)], (at[0], at[1], at[2] - 0.006), glow("downlight", (1.0, 0.86, 0.68), 4.0), 16)
    tag(o, light="none", nolight=1); o.visible_shadow = o.visible_diffuse = False
    if light:
        spot("downlight", (at[0], at[1], at[2] - 0.03), (at[0], at[1], 0), INDOORS, watts, 120, 0.6, 0.05)
    return o


# -- sky and distance -----------------------------------------------------------------------------------------


@tex.cached
def dusk(seed=1, top=(0.23, 0.23, 0.31), mid=(0.36, 0.35, 0.45), low=(0.46, 0.44, 0.54), warm=(0.52, 0.42, 0.52), cloud=0.5, glow_at=0.5, w=1536, h=768, dark=(0.17, 0.17, 0.23), glow_up=0.0, glow_size=(0.22, 0.30), glow_gain=0.75):
    """An overcast sky after sunset: layered violet clouds, paler toward the horizon (the bottom). `warm` is the
    gap in the clouds at `glow_at` (0..1 across) and `glow_up` (0..1 from the bottom), `glow_size` wide and high."""
    t = np.linspace(0, 1, h)[:, None]
    n1 = tex.fbm(w, w, 5, 3, 6, seed, 0.52)[:h]
    n2 = tex.fbm(w, w, 9, 4, 6, seed + 40, 0.55)[:h]
    warp = np.clip(t + (n1 - 0.5) * 0.55 * cloud, 0, 1)
    img = tex.ramp(warp, [(0, top), (0.55, mid), (1, low)])
    b = np.clip((n2 - 0.47) * 4.5, 0, 1)[..., None] * cloud
    img = img * (1 - b * 0.55) + np.asarray(dark) * b * 0.55
    x = np.linspace(0, 1, w)[None, :]
    g = np.exp(-((x - glow_at) / glow_size[0]) ** 2) * np.exp(-((1 - t - glow_up) / glow_size[1]) ** 2) * (0.6 + 0.8 * (n1 - 0.3))
    img = img + (np.asarray(warm) - img) * np.clip(g, 0, 1)[..., None] * glow_gain
    s = tex.strokes(1024, 1024, 1600, 260, 26, seed, 0.12, 0.25)
    s = np.asarray(Image.fromarray(s.astype(np.float32)).resize((w, h)))
    return img * (1 + (s[..., None] - 0.5) * 0.16)


def sky(image, yaw=0.0, span=150, radius=75, low=-4.0, high=46, centre=(0, 0), strength=1.0):
    """A curved glowing wall far behind everything; `yaw` (degrees right of +Y) is its middle."""
    n = 28
    v, uv, f = [], [], []
    for i in range(n + 1):
        a = math.radians(yaw + (i / n - 0.5) * span)
        for j, z in enumerate((low, high)):
            v.append((centre[0] + math.sin(a) * radius, centre[1] + math.cos(a) * radius, z)); uv.append((i / n, j))
        if i < n:
            f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = mesh_obj("sky", v, f, mat(f"sky-{image[-12:]}", (0, 0, 0), 1.0, emit="image", image=image, emit_strength=strength, fx="backdrop"), uv, True)
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", part="vista", fx="backdrop")


def flat(name, color):
    """Paint for things too far off to need light: exactly this colour, always. Use with unlit()."""
    return mat(name, (0, 0, 0), 1.0, emit=color, emit_strength=1.0)


def unlit(objs):
    """Tag distant things painted with flat(): no bake, hidden in the overview."""
    for o in objs:
        o.visible_diffuse = o.visible_shadow = False
    return tag(objs, light="none", part="vista")


def ground(name, x0, x1, y0, y1, material, z=-0.02, cell=1.0, uv=0.5):
    """Plain ground beyond a place, lit in its vertices so it takes no room in the lightmap."""
    nx, ny = max(1, round((x1 - x0) / cell)), max(1, round((y1 - y0) / cell))
    o = grid(name, nx, ny, lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z), material, ((x1 - x0) * uv, (y1 - y0) * uv))
    return tag(o, light="vertex", part="vista")


def lit_pane(name, corners, color=(0.80, 0.60, 0.42), strength=1.0):
    """A far window: a flat quad that glows. Corners run anticlockwise as seen from the front."""
    o = mesh_obj(name, corners, [(0, 1, 2, 3)], mat(f"pane-{color}-{strength}", (0, 0, 0), 1.0, emit=color, emit_strength=strength))
    o.visible_diffuse = False
    return tag(o, light="none", part="vista")


# -- pool -------------------------------------------------------------------------------------------------------


def water_mat(name="water", deep="#0d3a4c", pale="#3f8f9c", glow=0.55, ripple=1.0, **k):
    """Water, drawn by the app's `water` effect; the preview shows a flat glow of about the same colour."""
    d, p = (tuple(int(c.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)) for c in (deep, pale))
    return mat(name, (0.02, 0.03, 0.035), 0.08, emit=tuple(a * 0.55 + b * 0.45 for a, b in zip(d, p)), emit_strength=glow, fx="water",
               deep=deep, pale=pale, glow=glow, ripple=ripple, **k)


@tex.cached
def mosaic(color=(0.170, 0.235, 0.265), seed=9, n=24, size=768):
    """Small square pool tiles, no two quite alike."""
    r = tex.rng(seed)
    k = 0.78 + 0.44 * r.random((n, n)); hue = r.random((n, n, 1)) * np.array([[[0.02, 0.05, 0.07]]])
    img = np.repeat(np.repeat(np.asarray(color)[None, None] * k[..., None] + hue * 0.5, size // n, 0), size // n, 1)
    y, x = np.mgrid[0:img.shape[0], 0:img.shape[1]] % (size // n)
    img[(x < 3) | (y < 3)] *= 0.45
    return img


def pool(x0, x1, y0, y1, coping=0.35, water=None, stone=None, level=-0.11, tile=0.85, depth=0.5, part=None, lip=0.02, sides="nsew"):
    """A pool let into the ground: water between the given edges, a stone coping of `coping` metres outside it
    (top at z = `lip`), mosaic down the inside. `sides` says which copings to lay. Returns the pieces, water last."""
    stone = stone or mat("coping", (1, 1, 1), 0.5, image=tex.stone((0.30, 0.285, 0.31), (0.5, 0.48, 0.5), 15, 1024, 0.25))
    inn = mat("mosaic", (1, 1, 1), 0.35, image=mosaic(), scale=(1.6, 1.6))
    out = []
    t = 0.05
    c = coping

    def run(a0, a1, fixed0, fixed1, horizontal):
        n = max(1, round((a1 - a0) / tile))
        for i in range(n):
            p, q = a0 + (a1 - a0) * i / n + 0.002, a0 + (a1 - a0) * (i + 1) / n - 0.002
            sz = (q - p, fixed1 - fixed0, t) if horizontal else (fixed1 - fixed0, q - p, t)
            at = ((p + q) / 2, (fixed0 + fixed1) / 2, lip - t / 2) if horizontal else ((fixed0 + fixed1) / 2, (p + q) / 2, lip - t / 2)
            o = box("coping", sz, at, stone, 0.008, 2)
            shift = (i * 0.37 + fixed0) % 1
            for l in o.data.uv_layers["UVMap"].data:
                l.uv[0] += shift; l.uv[1] += shift * 0.6
            out.append(o)
    if "s" in sides: run(x0 - c, x1 + c, y0 - c, y0 + 0.02, True)
    if "n" in sides: run(x0 - c, x1 + c, y1 - 0.02, y1 + c, True)
    if "w" in sides: run(y0 + 0.02, y1 - 0.02, x0 - c, x0 + 0.02, False)
    if "e" in sides: run(y0 + 0.02, y1 - 0.02, x1 - 0.02, x1 + c, False)
    b = -depth
    v = [(x0, y0, b), (x1, y0, b), (x1, y1, b), (x0, y1, b), (x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]
    out.append(mesh_obj("pool-walls", v, [(1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)], inn))
    if part:
        tag(out, part=part)
    w = mesh_obj("water", [(x0, y0, level), (x1, y0, level), (x1, y1, level), (x0, y1, level)], [(0, 1, 2, 3)], water or water_mat())
    w.visible_diffuse = w.visible_shadow = False
    tag(w, light="none", fx="water", **({"part": part} if part else {}))
    return out + [w]


# -- by the pool --------------------------------------------------------------------------------------------------


def lounger(length=1.95, w=0.67, h=0.36, lift=36, flat_part=1.16, wood=None, fabric=None, seed=70, t=0.10, firm=False, edges=None):
    """A timber sun lounger with a thick mattress, its back raised by `lift` degrees. The foot end is at the
    origin and it runs toward -X; middle of its width on y = 0. The top of the mattress is at `h`.
    `t`: how thick the mattress is; `firm`: flat-sided (slab) instead of stuffed; `edges`: colour of the light along its near rim.
    Returns (pieces, [mattress, back]) so that a towel can be draped over it."""
    wood = wood or timber_mat((0.25, 0.195, 0.16), seed=9)
    fabric = fabric or cushion_mat((0.42, 0.385, 0.385), 71)
    zr = h - t - 0.035                        # middle of the side rails
    out = []
    for s in (-1, 1):
        y = s * (w / 2 - 0.02)
        out.append(timber("l-rail", (length, 0.035, 0.07), (-length / 2, y, zr), wood))
        for x in (-0.05, -length + 0.25):
            out.append(timber("l-leg", (0.06, 0.05, zr + 0.03), (x, y * 0.98, 0), wood, base=True))
    for i in range(int(flat_part / 0.09)):
        out.append(timber("l-slat", (0.06, w - 0.06, 0.016), (-0.05 - i * 0.09, 0, zr + 0.03), wood, 0.003))
    a = math.radians(lift)
    L = length - flat_part + 0.08
    hinge = Vector((-flat_part, 0, zr + 0.035))
    along = Vector((-math.cos(a), 0, math.sin(a)))
    for s in (-1, 1):
        c = hinge + along * L / 2 + Vector((0, s * (w / 2 - 0.05), 0))
        out.append(timber("l-back", (L, 0.035, 0.05), tuple(c), wood, rot=(0, lift, 0)))
        p, q = hinge + along * L * 0.62, Vector((-flat_part - L * 0.85, 0, zr))
        off = Vector((0, s * (w / 2 - 0.09), 0))
        m = (p + q) / 2 + off
        d = p - q
        out.append(timber("l-prop", (0.03, 0.025, d.length), tuple(m), wood, rot=(0, math.degrees(math.atan2(d.x, d.z)), 0)))
    for i in range(8):
        c = hinge + along * (L * (i + 0.5) / 8)
        out.append(timber("l-slat", (0.06, w - 0.11, 0.016), tuple(c + Vector((0, 0, 0.02))), wood, 0.003, rot=(0, lift, 0)))
    pad = (lambda a, b, c, k: slab(a, b, c, fabric, k)) if firm else (lambda a, b, c, k: cushion(a, b, c, fabric, k, 0.9))
    m1 = tilt(pad(flat_part - 0.01, w - 0.02, t, seed), (-flat_part / 2, 0, h - t / 2), (0, 0, 0))
    n = Vector((math.sin(a), 0, math.cos(a)))
    c = hinge + along * (L / 2 + 0.03) + n * (t / 2 + 0.035)
    m2 = tilt(pad(L, w - 0.02, t, seed + 1), tuple(c), (0, lift, 0))
    if edges:
        y0, y1, q = -w / 2 + 0.012, w / 2 - 0.016, 0.004
        rim = [(-flat_part + 0.02, y0, h - q), (-0.018, y0, h - q), (-0.008, y0 + 0.012, h - q), (-0.008, y1, h - q)]
        up = lambda a_, y: tuple(hinge + along * a_ + n * (t + 0.031) + Vector((0, y, 0)))
        out.append(edge_line([rim, [up(0.05, y0), up(L, y0)]], 0.0016, edges))
    return out + [m1, m2], [m1, m2]


def towel(name, w, d, at, colliders, material, seed=1, gather=0.6, folds=4, rot_z=0.0, res=0.019, frames=75, **k):
    """A towel or light throw let fall in loose folds: w across (already gathered to `gather` of that), d long,
    middle at `at`, folds running along its length."""
    nx, ny = max(12, round(w / res)), max(12, round(d / res))
    r = np.random.default_rng(seed)
    ph, amp = r.random(4) * 6.28, 0.6 + 0.8 * r.random(folds + 2)
    a = math.radians(rot_z)
    dep = w * math.sqrt(max(0.0, 1 - gather ** 2)) / folds / 2.6

    def fn(u, v):
        t = u * folds * 2 * math.pi + math.sin(v * 4 + ph[0]) * 0.8
        z = math.sin(t) * dep * amp[int(u * folds)] + 0.02 * math.sin(v * 9 + ph[1] + u * 5)
        x = (u - 0.5) * w * gather * (1 + 0.18 * math.sin(v * 3.3 + ph[2])) + 0.03 * math.sin(v * 5 + ph[3])
        y = (v - 0.5) * d
        return (at[0] + x * math.cos(a) - y * math.sin(a), at[1] + x * math.sin(a) + y * math.cos(a), at[2] + z)
    o = grid(name, nx, ny, fn, material, (w * 1.5, d * 1.5))
    return settle(o, name, frames=frames, colliders=colliders, thickness=0.005, subdiv=0, **{"bend": 0.05, "tension": 7, "mass": 0.25, "dist": 0.006, **k})


def lantern(r=0.052, h=0.13, watts=1.6):
    """An egg-shaped glass lantern with a wire handle and a candle burning in it. Origin at its foot."""
    from kw3d.props import candle
    shape = [(r * .55, 0), (r * .85, h * .16), (r, h * .40), (r * .86, h * .66), (r * .52, h * .88), (r * .30, h)]
    g = lathe("lantern-glass", shape, (0, 0, 0), mat("lantern-glass", (0.75, 0.66, 0.58), 0.06, alpha=0.10, fx="glass", double=True, rim=0.85, rimtint="#c79f83"), 28)
    rim = tube("lantern-rim", [(math.cos(k / 14 * 6.283) * r * .31, math.sin(k / 14 * 6.283) * r * .31, h) for k in range(14)], 0.0018, mat("lantern-rim", (0, 0, 0), 0.4, emit=(0.95, 0.72, 0.50), emit_strength=0.6), 4, cyclic=True)
    tag([g, rim], light="none", nolight=1); tag(g, fx="glass")
    for o in (g, rim):
        o.visible_shadow = o.visible_diffuse = False
    base = lathe("lantern-base", [(0, 0), (r * .6, 0), (r * .66, r * .12), (r * .55, r * .30), (0, r * .30)], (0, 0, 0), black_metal(), 24)
    wire = tube("lantern-wire", [(-r * .3, 0, h), (-r * .32, 0, h * 1.25), (0, 0, h * 1.52), (r * .32, 0, h * 1.25), (r * .3, 0, h)], 0.0014, black_metal(), 5)
    c = candle(r * .34, h * .14, glass=False, light=watts)
    move(c, (0, 0, r * .3))
    return [g, rim, base, wire] + c


def slat_fence(x0, x1, y, h=1.85, slat=0.105, material=None, posts=(), post_mat=None):
    """A fence of level boards facing -Y between x0 and x1, with thin posts in front at `posts`."""
    m = material or timber_mat((0.20, 0.165, 0.155), seed=12)
    out = []
    n = max(1, round(h / slat))
    s = h / n
    for i in range(n):
        out.append(timber("fence-slat", (x1 - x0, 0.022, s - 0.008), ((x0 + x1) / 2, y, (i + 0.5) * s), m, 0.003, tile=0.9))
    out.append(box("fence-back", (x1 - x0, 0.01, h - 0.02), ((x0 + x1) / 2, y + 0.02, 0), mat("fence-gap", (0.05, 0.045, 0.05), 1), base=True))
    out.append(timber("fence-cap", (x1 - x0 + 0.04, 0.06, 0.03), ((x0 + x1) / 2, y, h + 0.012), m))
    for x in posts:
        out.append(box("fence-post", (0.045, 0.03, h + 0.02), (x, y - 0.026, 0), post_mat or black_metal(), 0.003, base=True))
    return out


# -- the barbecue and the outdoor table --------------------------------------------------------------------------------


@tex.cached
def brushed(color, seed=61, size=512, amount=1.3):
    """Brushed stainless steel: fine level scratches, a few soft vertical sheens."""
    fine = tex.noise(size, size, 256, 6, seed) * 0.6 + tex.noise(size, size, 128, 3, seed + 1) * 0.4
    sheen = tex.fbm(size, size, 1, 5, 3, seed + 2)
    c = np.asarray(color)
    return c * (1 + (fine[..., None] - 0.5) * 0.22 + (sheen[..., None] - 0.5) * amount)


def prism(name, profile, x0, x1, material, bevel=0.0, smooth=None):
    """Push an outline [(y, z), ...] (anticlockwise seen from +X) from x0 to x1."""
    n = len(profile)
    v = [(x, *p) for x in (x0, x1) for p in profile]
    f = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    o = mesh_obj(name, v, f, material)
    if bevel:
        bm = bmesh.new(); bm.from_mesh(o.data)
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, profile=0.5, affect="EDGES")
        bm.to_mesh(o.data); bm.free()
    smooth_angle(o, smooth or 32)
    from kw3d.core import box_uv
    return box_uv(o)


def barbecue(burners=5, at=None):
    """A stainless gas barbecue on wheels: domed hood, five knobs, two doors, folding side shelves. The cabinet's front left foot
    is at the origin; it is 0.93 wide, 0.66 deep (toward +Y) and 1.30 high; shelves reach 0.45 either side. With `at` it is put there, there is a grill under the hood, and the hood is movable("bbq-lid")."""
    steel = mat("bbq-steel", (1, 1, 1), 0.34, 0.35, image=brushed((0.42, 0.385, 0.375)))
    panel = mat("bbq-panel-steel", (1, 1, 1), 0.34, 0.35, image=brushed((0.335, 0.305, 0.295), 61, 512, 0.7))
    dark = mat("bbq-dark", (0.105, 0.10, 0.115), 0.45, 0.2)
    trim = mat("bbq-trim", (0.70, 0.64, 0.61), 0.25, 0.5)
    knob = mat("bbq-knob", (0.36, 0.33, 0.32), 0.3, 0.3)
    bright, mid = (0.80, 0.70, 0.64), (0.46, 0.42, 0.42)
    W, D = 0.93, 0.65
    out = [box("bbq-side-l", (0.02, D, 0.70), (0.01, D / 2, 0.10), dark, 0.003, base=True), box("bbq-side-r", (0.02, D, 0.70), (W - 0.01, D / 2, 0.10), dark, 0.003, base=True),
           box("bbq-back", (W, 0.02, 0.70), (W / 2, D - 0.01, 0.10), dark, base=True), box("bbq-base", (W + 0.01, D + 0.01, 0.06), (W / 2, D / 2, 0.065), dark, 0.006, base=True),
           box("bbq-frame", (W - 0.02, 0.02, 0.70), (W / 2, 0.014, 0.12), dark, base=True)]
    for i in (0, 1):                                    # doors
        x = 0.04 + i * 0.43
        out.append(box("bbq-door", (0.42, 0.022, 0.585), (x + 0.21, 0.0, 0.145), panel, 0.004, base=True))
        hx = x + 0.21 + (0.055 if i == 0 else -0.055)
        out.append(tube("bbq-door-handle", [(hx - 0.115, -0.012, 0.665), (hx - 0.115, -0.034, 0.665), (hx + 0.115, -0.034, 0.665), (hx + 0.115, -0.012, 0.665)], 0.0055, trim, 6, smooth_path=False))
    out.append(prism("bbq-panel", [(-0.045, 0.795), (D - 0.03, 0.795), (D - 0.03, 0.955), (-0.030, 0.955)], 0.03, W - 0.0, steel, 0.004))
    for i in range(burners):
        x = 0.115 + i * (W - 0.20) / (burners - 1)
        out.append(lathe("bbq-bezel", [(0, 0), (.043, 0), (.044, .006), (.036, .009), (0, .009)], (x, -0.034, 0.872), dark, 24, rot=(95, 0, 0)))
        out.append(edge_line([[(x + math.cos(t) * .031, -0.0505, 0.872 + math.sin(t) * .031) for t in np.linspace(0.6, 3.6, 13)]], 0.0022, bright))
        k = lathe("bbq-knob", [(0, 0), (.033, 0), (.034, .006), (.027, .010), (.024, .034), (.020, .038), (0, .038)], (x, -0.040, 0.872), knob, 20, rot=(95, 0, 0))
        out += [k, box("bbq-knob-grip", (0.009, 0.016, 0.046), (x, -0.082, 0.876), trim, 0.003, rot=(5, 0, (i * 23) % 30 - 15))]
    body = len(out)
    # hood: end cheeks dark, skin steel
    hood = [(-0.055, 0.965), (D - 0.01, 0.965), (D + 0.005, 1.16), (D - 0.02, 1.265), (D - 0.09, 1.300), (0.26, 1.300), (0.185, 1.285), (-0.045, 1.075)]
    out.append(prism("bbq-hood", hood, 0.03, W + 0.02, steel, 0.006, 28))
    for x0, x1 in ((0.018, 0.036), (W + 0.014, W + 0.032)):
        out.append(prism("bbq-cheek", [(y * 1.0 + (0.006 if y > 0.3 else -0.006), z + (0.006 if z > 1 else 0)) for y, z in hood], x0, x1, dark, 0.005))
    out.append(box("bbq-lip", (W - 0.02, 0.012, 0.085), (W / 2 + 0.02, -0.056, 0.975), steel, 0.004, base=True))
    out.append(tube("bbq-handle", [(0.045, -0.112, 1.012), (W - 0.0, -0.112, 1.012)], 0.0135, mat("bbq-bar", (0.40, 0.37, 0.37), 0.3, 0.3), 12, smooth_path=False))
    for x in (0.085, W - 0.04):
        out.append(box("bbq-bracket", (0.022, 0.06, 0.026), (x, -0.085, 1.012), dark, 0.005))
    hooded = out[body:]
    # light on the steel: along its edges, a flash across the hood, a soft sheen on each door
    cheek = [(-0.049, 1.080), (0.187, 1.291), (0.262, 1.307), (D - 0.09, 1.307)]
    out.append(edge_line([[(0.045, -0.118, 1.0235), (W, -0.118, 1.0235)], [(0.04, -0.047, 1.078), (W + 0.012, -0.047, 1.078)], [(0.04, 0.184, 1.288), (W + 0.012, 0.184, 1.288)]], 0.0026, bright))
    out.append(edge_line([[(0.0265, y, z) for y, z in cheek], [(W + 0.023, y, z) for y, z in cheek]], 0.0016, mid)); hooded += out[-2:]
    out.append(edge_line([[(-0.45, -0.0155, 0.956), (0.03, -0.0155, 0.956)], [(W, -0.0155, 0.956), (W + 0.47, -0.0155, 0.956)], [(W + 0.47, -0.0155, 0.956), (W + 0.47, D, 0.956)], [(-0.45, -0.0155, 0.826), (0.02, -0.0155, 0.826)], [(W + 0.01, -0.0155, 0.826), (W + 0.47, -0.0155, 0.826)], [(0.0, 0.0, 0.10), (0.0, 0.0, 0.80)], [(W, 0.0, 0.10), (W, 0.0, 0.80)]], 0.0016, bright))
    out.append(edge_line([[(0.04, -0.064, 1.017), (W + 0.012, -0.064, 1.017)], [(0.04, -0.047, 0.955), (W, -0.047, 0.955)], [(-0.45, -0.015, 0.941), (0.02, -0.015, 0.941)], [(W + 0.01, -0.015, 0.941), (W + 0.47, -0.015, 0.941)]]
                         + [[(x, -0.0125, 0.15), (x, -0.0125, 0.725), (x + 0.415, -0.0125, 0.725)] for x in (0.0425, 0.4725)] + [[(0.03, 0.0, 0.125), (W, 0.0, 0.125)]], 0.0020, mid))
    n = (0, -0.21, 0.23)
    flash = [gleam((0.70, -0.040, 1.080), (0.66, 0.180, 1.281), 0.24, n, strength=1.0), gleam((0.79, -0.040, 1.080), (0.76, 0.180, 1.281), 0.05, n, strength=0.95), gleam((0.20, -0.040, 1.080), (0.16, 0.180, 1.281), 0.16, n, strength=0.16)]
    hooded += flash
    out += flash + [gleam((0.20, -0.0115, 0.16), (0.17, -0.0115, 0.72), 0.22, (0, -1, 0), strength=0.09), gleam((0.60, -0.0115, 0.16), (0.68, -0.0115, 0.72), 0.26, (0, -1, 0), strength=0.10)]
    a = math.degrees(math.atan2(0.21, 0.23))
    out.append(box("bbq-badge", (0.115, 0.075, 0.006), (W * 0.50, 0.075, 1.186), dark, 0.012, 3, rot=(a, 0, 0)))
    out.append(box("bbq-badge-in", (0.070, 0.036, 0.008), (W * 0.50, 0.0745, 1.187), trim, 0.006, 2, rot=(a, 0, 0)))
    vent = mesh_obj("bbq-vent", [(0.0165, 0.20, 1.00), (0.0165, 0.29, 1.00), (0.0165, 0.255, 1.10), (0.0165, 0.235, 1.10)], [(3, 2, 1, 0)], mat("bbq-hole", (0.02, 0.02, 0.024), 0.8))
    out.append(vent); hooded += out[-3:]
    for x0, x1 in ((-0.45, 0.03), (W + 0.0, W + 0.47)):      # shelves
        out.append(box("bbq-shelf", (x1 - x0, D, 0.03), ((x0 + x1) / 2, D / 2, 0.925), steel, 0.005, base=True))
        out.append(box("bbq-shelf-front", (x1 - x0, 0.02, 0.125), ((x0 + x1) / 2, -0.004, 0.825), steel, 0.005, base=True))
        e = x0 if x0 < 0 else x1
        out.append(box("bbq-shelf-end", (0.02, D, 0.125), (e + (0.01 if x0 < 0 else -0.01), D / 2, 0.825), dark if x0 < 0 else steel, 0.005, base=True))
    rubber = mat("bbq-wheel", (0.05, 0.05, 0.055), 0.6)
    for x in (0.035, W - 0.035):
        for y in (0.06, D - 0.06):
            out.append(lathe("bbq-wheel", [(0, -.016), (.043, -.020), (.049, -.013), (.049, .013), (.043, .020), (0, .020)], (x, y, 0.049), rubber, 18, rot=(0, 90, 0)))
            out.append(box("bbq-fork", (0.045, 0.02, 0.05), (x, y, 0.035), dark, 0.004, base=True))
            out.append(edge_line([[(x - 0.022, y + 0.05 * math.sin(a), 0.049 - 0.05 * math.cos(a)) for a in np.linspace(-2.2, -0.9, 6)]], 0.0014, mid))
    if at:
        out.append(box("bbq-grill-pan", (W - 0.08, D - 0.12, 0.004), (W / 2 + 0.01, D / 2 - 0.03, 0.956), mat("bbq-hole", (0.02, 0.02, 0.024), 0.8)))
        out.append(join([box("bbq-grill", (0.010, D - 0.13, 0.010), (0.075 + i * (W - 0.13) / 27, D / 2 - 0.03, 0.964), dark) for i in range(28)], "bbq-grill"))
        move(out, at); core.movable(hooded, "bbq-lid", "hinge", (at[0] + W / 2, at[1] + D - 0.02, at[2] + 1.0), -1.15, "x")
    return out


def esky(w=0.49, d=0.35, h=0.37, share=0.70, at=None, rot_z=0.0):
    """The cool box: charcoal tub, pale lid, a latch at the front and a folding handle on its right end. Origin under its
    middle; its long side faces -Y. `share` of its height is the tub. With `at` (and `rot_z`) it is put there, with ice inside and its lid
    movable("cooler-lid")."""
    tub = mat("esky-tub", (0.120, 0.118, 0.126), 0.55)
    lid = mat("esky-lid", (0.49, 0.415, 0.385), 0.55)
    dark = mat("esky-dark", (0.24, 0.23, 0.235), 0.5)
    hb = h * share
    out = [box("esky-tub", (w * 0.965, d * 0.965, hb), (0, 0, 0.008), tub, 0.028, 4, base=True), box("esky-rim", (w * 0.985, d * 0.985, 0.035), (0, 0, hb - 0.015), lid, 0.012, 3, base=True),
           box("esky-lid", (w, d, h - hb - 0.022), (0, 0, hb + 0.022), lid, 0.014, 3, base=True), box("esky-inset", (w * 0.84, d * 0.80, 0.008), (0, 0, h - 0.004), mat("esky-inset", (0.40, 0.345, 0.325), 0.6), 0.004, 2, base=True)]
    x = w / 2
    for y0 in (-0.075, 0.075):
        out.append(box("esky-hinge", (0.030, 0.030, 0.05), (x + 0.005, y0, hb - 0.055), dark, 0.008, 3, base=True))
        out.append(box("esky-arm", (0.018, 0.020, 0.13), (x + 0.016, y0, hb - 0.155), dark, 0.006, base=True))
    out += [box("esky-grip", (0.026, 0.17, 0.028), (x + 0.018, 0, hb - 0.165), dark, 0.010, 3, base=True), box("esky-latch", (0.022, 0.13, 0.05), (x + 0.006, 0, hb - 0.012), dark, 0.008, 3, base=True)]
    if at:
        a, b, c = w / 2 + 0.0015, d / 2 + 0.0015, 0.014
        rim = lambda z: [(-a + c, -b, z), (a - c, -b, z), (a, -b + c, z), (a, b - c, z)]
        lines = edge_line([rim(h - 0.006), rim(hb + 0.024)], 0.0013, (0.60, 0.51, 0.47))
        ice = box("esky-ice", (w * 0.86, d * 0.82, 0.006), (0, 0, hb + 0.016), mat("esky-ice", (1, 1, 1), 0.4, image=tex.stone((0.42, 0.45, 0.50), (0.75, 0.78, 0.82), 63, 512, 0.7)))
        bottles = [lathe("esky-bottle", [(0, 0), (.030, 0), (.030, .05), (.012, .075), (.012, .085), (0, .085)], (-w * 0.28 + i * 0.085, 0.02 * (-1) ** i, hb + 0.012), mat("esky-bottle", (0.16, 0.12, 0.07), 0.2), 12, rot=(78, 0, 20 * i)) for i in range(3)]
        lid_ = [o for o in out if o.name.startswith(("esky-lid", "esky-inset"))] + [lines]
        out += [lines, ice, *bottles]; move(out, at, rot_z)
        q = math.radians(rot_z)
        core.movable(lid_, "cooler-lid", "hinge", (at[0] - math.sin(q) * d / 2, at[1] + math.cos(q) * d / 2, at[2] + hb + 0.022), 1.35 if abs(math.sin(q)) > 0.7 else -1.35, "depth" if abs(math.sin(q)) > 0.7 else "x")
    return out


def dining_chair(w=0.66, d=0.60, seat=0.45, arm=0.635, back=0.86, m=None, fabric=None, panel=None, seed=1, puff=0.0, edges=None):
    """An outdoor dining chair: slim splayed legs, straight arms, a cloth-panelled back in a timber frame, seat and
    back cushions. Faces -Y; origin on the floor under its middle. `puff`: how far the back cushion swells past its frame;
    `edges`: the colour of light along the frame."""
    m = m or timber_mat()
    f = fabric or cushion_mat((0.42, 0.375, 0.365), 73)
    p = panel or mat("chair-panel", (1, 1, 1), 0.95, image=tex.linen((0.215, 0.195, 0.195), 74, amount=0.10))
    yf, yb = -d / 2, d / 2
    L = 0.036
    lean, foot = 0.13, 0.36
    a = math.degrees(math.atan2(lean, back - foot))
    line = lambda z: yb - 0.10 + lean * (z - foot) / (back - foot)
    out = []

    def leg(name, p0, p1, sx=L, sy=L):
        d0 = Vector(p1) - Vector(p0)
        o = timber(name, (sx, sy, d0.length), tuple((Vector(p0) + Vector(p1)) / 2), m, 0.005)
        o.rotation_euler = d0.to_track_quat("Z", "Y").to_euler()
        return o
    for s in (-1, 1):
        x = s * (w / 2 - L / 2)
        out += [leg("leg-f", (x * 1.02, yf + 0.005, 0), (x, yf + 0.045, arm - 0.012)), leg("leg-b", (x * 1.04, yb + 0.03, 0), (x, yb - 0.115, arm - 0.02)),
                leg("arm", (x, yf + 0.015, arm), (x, line(arm) + 0.03, arm - 0.012), 0.024, 0.046)]
        xi = s * (w / 2 - L * 1.7)
        out += [leg("back-post", (xi, line(foot), foot), (xi, line(back), back), 0.028, 0.034), leg("side-rail", (x, yf + 0.03, seat - 0.095), (x, yb - 0.07, seat - 0.115), 0.022, 0.045)]
    iw = w - L * 3.4
    z = lambda t: foot + (back - foot) * t
    for t, h in ((0.985, 0.034), (0.50, 0.026), (0.04, 0.034)):
        out.append(timber("back-rail", (iw, 0.026, h), (0, line(z(t)), z(t)), m, 0.005, rot=(-a, 0, 0)))
    out += [timber("rail-f", (w - L, 0.022, 0.045), (0, yf + 0.035, seat - 0.10), m), timber("rail-b", (w - L, 0.024, 0.05), (0, yb - 0.085, seat - 0.12), m)]
    out.append(box("back-panel", (iw, 0.012, (back - foot) / math.cos(math.radians(a)) - 0.01), (0, line(z(0.5)) - 0.006, z(0.5)), p, 0.003, rot=(-a, 0, 0)))
    c = cushion(iw + 0.02, d - 0.14, 0.075, f, seed * 10 + 300, 0.8, res=0.07)
    out.append(tilt(c, (0, yf + (d - 0.14) / 2 + 0.01, seat - 0.035), (0, 0, 0)))
    b = cushion(iw + 2 * puff, back - seat - 0.01 + puff, 0.085, f, seed * 10 + 305, 0.9, res=0.07)
    out.append(tilt(b, (0, line((back + seat) / 2) - 0.062, (back + seat) / 2 + 0.018 + puff / 2), (90 - a, 0, 0)))
    if edges:
        xi, top = w / 2 - L * 1.7, back + 0.012
        lines = [[(s * (xi + q), line(foot) + 0.018, foot), (s * (xi + q), line(back) + 0.018, back)] for s in (-1, 1) for q in (-0.014, 0.014)]
        lines += [[(-xi, line(top) + 0.014, top), (xi, line(top) + 0.014, top)], [(-xi, line(back - 0.03) + 0.018, back - 0.03), (xi, line(back - 0.03) + 0.018, back - 0.03)]]
        lines += [[(s * (w / 2 - L / 2) + q, yf + 0.02, arm + 0.013), (s * (w / 2 - L / 2) + q, line(arm) + 0.03, arm + 0.002)] for s in (-1, 1) for q in (-0.022, 0.022)]
        out.append(edge_line(lines, 0.0012, edges))
    return out


# -- a town at dusk -------------------------------------------------------------------------------------------------------


@tex.cached
def skyline(rect, towers, seed=1, haze=(0.36, 0.325, 0.42), dark=(0.20, 0.19, 0.25), lamps=60, bright=(), k=2):
    """A town far off in the rain, drawn over the picture's pixels `rect`: `towers` are (left, right, top, how near 0..1), where `top` is a
    height or the outline of a gable or a hill, ((x, y), ...). Their feet are lost in `haze`, some of their windows are lit, `lamps`
    round lights are strewn low down and `bright` ones (x, y, radius, colour) set by hand. For Eye.hang."""
    r = tex.rng(seed); x0, y0, x1, y1 = rect
    W, H = int((x1 - x0) * k), int((y1 - y0) * k)
    img, al = np.zeros((H, W, 3)) + np.asarray(haze), np.zeros((H, W))
    warm = np.array([(0.90, 0.68, 0.50), (0.74, 0.58, 0.50), (0.66, 0.62, 0.70), (0.98, 0.80, 0.62)])
    cols, rows = np.arange(W), np.arange(H)[:, None]
    for a, b, top, near in sorted(towers, key=lambda q: q[3]):
        i0, i1 = [int(max(0, (v - x0) * k)) for v in (a, b)]; i1 = min(i1, W)
        if i1 <= i0:
            continue
        flat_ = not isinstance(top, tuple)
        roof = np.full(W, float(top)) if flat_ else np.interp(cols / k + x0, *zip(*top))
        roof = ((roof - y0) * k)[None, :]
        inside = (rows >= roof) & (cols >= i0) & (cols < i1)
        fog = np.clip(((rows - roof) / (H - roof)).clip(0, 1) ** 1.3 * 0.50 + 0.40 * (1 - near), 0, 0.92)[..., None]
        corner = i0 + (i1 - i0) * (0.35 + 0.3 * r.random())
        face = np.asarray(dark) * np.where(cols > corner, 0.80, 1.0)[None, :, None] * np.where(rows - roof < 2.2 * k, 1.28, 1.0)[..., None]
        img = np.where(inside[..., None], face * (1 - fog) + np.asarray(haze) * fog, img)
        al[inside] = 1
        lit = 0.10 + 0.22 * r.random()                   # how much of this one is still at work
        for y in range(int(roof.min()) + 7 * k, H - 3 * k, int(5.4 * k)):
            busy = lit * (0.3 + 1.7 * r.random())
            for x in range(i0 + 3 * k, i1 - 4 * k, int(4.4 * k)):
                if y > roof[0, x] + 5 * k and r.random() < busy:
                    s = (0.30 + 0.62 * r.random() ** 1.5) * (0.55 + 0.45 * near)
                    img[y:y + int(2.8 * k), x:x + int((2.0 + 1.6 * (r.random() < 0.2)) * k)] = img[y, x] * (1 - s) + warm[r.integers(4)] * s
    yy, xx = np.mgrid[0:H, 0:W]
    spots = [(x0 + r.random() * (x1 - x0), y1 - (y1 - y0) * 0.42 * r.random() ** 1.5, 1.0 + 1.4 * r.random(), tuple(warm[r.integers(4)])) for _ in range(lamps)] + list(bright)
    img = gaussian_filter(img, (0.5 * k, 0.5 * k, 0))
    for x, y, s, c in spots:
        cx, cy, n = (x - x0) * k, (y - y0) * k, int(s * k * 6)
        box_ = np.s_[max(0, int(cy) - n):int(cy) + n, max(0, int(cx) - n):int(cx) + n]
        d = np.hypot(xx[box_] - cx, yy[box_] - cy) / k
        g = (np.clip((s - d) / 0.9 + 0.5, 0, 1) * 0.9 + np.exp(-(d / (s * 2.0)) ** 2) * 0.35)[..., None] * (al[box_][..., None] > 0)
        img[box_] = img[box_] * (1 - np.clip(g, 0, 1)) + np.asarray(c) * np.clip(g, 0, 1)
    al = gaussian_filter(al, 0.5 * k)
    al[:, :3] = al[:, -3:] = 0; al[:3] = al[-2:] = 0
    return Image.fromarray((np.clip(np.dstack([img, al]), 0, 1) * 255).astype(np.uint8), "RGBA")


# -- all the way round, for people who walk about ------------------------------------------------------------------------


def dome(image, yaw=0.0, span=150, radius=75, low=-4.0, high=46, centre=(0, 0), strength=1.0):
    """sky() closed on every side: within `span` degrees of `yaw` it is exactly that picture on exactly that wall; beyond, the picture runs
    on mirrored until its ends meet behind the painter, and over the top it gathers into its own middle."""
    turn = [*np.linspace(-span / 2, span / 2, 29), *np.linspace(span / 2, 360 - span / 2, 34)[1:]]
    rise = math.degrees(math.atan2(high, radius))
    rows = [(1.0, low, 0.0), (1.0, high, 1.0)] + [(math.cos(math.radians(e)) * math.hypot(radius, high) / radius, math.sin(math.radians(e)) * math.hypot(radius, high), 1 - 0.4 * t) for t, e in ((t, rise + (90 - rise) * t) for t in (0.2, 0.45, 0.7, 1.0))]
    v, uv, f = [], [], []
    for a in turn:
        d = min(abs(a), 360 - abs(a)); u = 0.5 + a / span if abs(a) <= span / 2 + 1e-6 else 0.5 + (0.5 if a < 180 else -0.5) * (180 - d) / (180 - span / 2)
        q = math.radians(yaw + a)
        for j, (r, z, t) in enumerate(rows):
            k = max(0.0, j - 1) / (len(rows) - 2)
            v.append((centre[0] + math.sin(q) * radius * r, centre[1] + math.cos(q) * radius * r, z)); uv.append((u + (0.5 - u) * k * k, 0.002 + 0.996 * t))
    n = len(rows)
    for i in range(len(turn) - 1):
        f += [(i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1) for j in range(n - 1)]
    o = mesh_obj("sky", v, f, mat(f"sky-{image[-12:]}", (0, 0, 0), 1.0, emit="image", image=image, emit_strength=strength, fx="backdrop"), uv, True)
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", part="vista", fx="backdrop")


@tex.cached
def _skyline_round(color, lit, seed=1, w=2048, h=256, windows=26):
    """Trees and a few roofs against the evening, tiling sideways, clear above: what closes the horizon."""
    r = tex.rng(seed); x = np.arange(w) / w
    tops = 0.34 + 0.20 * tex.noise(1, w, 1, 9, seed)[0] + 0.16 * np.abs(np.sin((x * 23 + tex.noise(1, w, 1, 17, seed + 1)[0] * 1.6) * math.pi)) + 0.05 * tex.noise(1, w, 1, 160, seed + 2)[0]
    leaf = tex.noise(h, w, 64, 512, seed + 3) * 0.6 + tex.noise(h, w, 128, 1024, seed + 4) * 0.4
    y = 1 - np.arange(h)[:, None] / h
    a = np.clip((tops[None, :] + (leaf - 0.5) * 0.11 - y) * h / 2.2, 0, 1)
    glowing = np.clip(1 - (tops[None, :] - y) / 0.16, 0, 1) * np.clip((leaf - 0.52) * 6, 0, 1)
    img = np.asarray(color) * (0.72 + 0.5 * tex.fbm(h, w, 6, 48, 4, seed + 5))[..., None]
    img = img + (np.asarray(lit) - img) * (glowing * 0.6)[..., None]
    for _ in range(windows):                                             # a window here and there between the trees
        i, j, s = int(r.random() * (w - 14)), int(h * (0.62 + 0.18 * r.random())), int(3 + 4 * r.random())
        img[j:j + s, i:i + s + 2] = np.array([(0.80, 0.56, 0.36), (0.62, 0.46, 0.36), (0.56, 0.54, 0.60)][int(r.random() * 3)]) * (0.6 + 0.4 * r.random())
    out = np.dstack([img, a])
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def horizon(color=(0.10, 0.105, 0.125), lit=(0.17, 0.18, 0.19), seed=1, radius=48, height=11.0, gap=(-60, 60), low=-1.0, repeats=3, centre=(0, 0)):
    """A ring of far trees and roofs, left open between the angles `gap` (degrees right of +Y) where the painting shows its own distance."""
    n = 60; a0, a1 = gap[1], gap[0] + 360
    v, uv, f = [], [], []
    for i in range(n + 1):
        q = math.radians(a0 + (a1 - a0) * i / n)
        for z, t in ((low, 0), (low + height, 1)):
            v.append((centre[0] + math.sin(q) * radius, centre[1] + math.cos(q) * radius, z)); uv.append((i / n * repeats * (a1 - a0) / 360, t))
        if i < n:
            f.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    m = mat(f"drawn-horizon-{color}-{seed}", (1, 1, 1), 1.0, image=_skyline_round(color, lit, seed), alpha_image=True, double=True)
    o = mesh_obj("horizon", v, f, m, uv)
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", part="vista")


@tex.cached
def _stain(points, box, soft, power, seed=0):
    """A soft-edged dark patch: `points` within `box` (x0, y0, x1, y1), metres."""
    x0, y0, x1, y1 = box; k = min(512 / (x1 - x0), 512 / (y1 - y0), 220)
    W, H = int((x1 - x0) * k), int((y1 - y0) * k)
    im = Image.new("L", (W * 2, H * 2), 0)
    ImageDraw.Draw(im).polygon([((x - x0) * k * 2, (y1 - y) * k * 2) for x, y in points], fill=255)
    a = gaussian_filter(np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255, soft * k)
    a[0] = a[-1] = 0; a[:, 0] = a[:, -1] = 0
    out = np.zeros((H, W, 4)); out[..., :3] = (0.020, 0.016, 0.022); out[..., 3] = a * power
    return Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")


def shade(points, power=0.5, soft=0.03, z=0.003):
    """The dark a thing throws on wet ground, where a painter gives it an edge and the reflections in the ground would wash it out:
    a patch with corners `points` (x, y), `soft` metres of blur at its rim."""
    g = soft * 3 + 0.02
    b = (min(p[0] for p in points) - g, min(p[1] for p in points) - g, max(p[0] for p in points) + g, max(p[1] for p in points) + g)
    b = tuple(round(float(q), 3) for q in b); pts = tuple((round(float(p[0]), 3), round(float(p[1]), 3)) for p in points)
    im = _stain(pts, b, soft, power)
    m = mat(f"shade-{im[-14:]}", (1, 1, 1), 1.0, image=im, alpha_image=True)
    o = mesh_obj("shade", [(b[0], b[1], z), (b[2], b[1], z), (b[2], b[3], z), (b[0], b[3], z)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none", nolight=1)


def ring(x, y, rx, ry=None, n=28):
    """Corners of an ellipse on the ground, for shade()."""
    return [(x + math.cos(a) * rx, y + math.sin(a) * (ry or rx)) for a in np.arange(n) / n * 2 * math.pi]


def throw_cushion(w, d, h, material, seed=1, pipe=None, res=18, folds=1.0):
    """A square scatter cushion: flat, its corners drawn out to points, creases running in from them, a piped seam all round. Lies flat,
    middle at the origin, `h` thick in the middle."""
    r = np.random.default_rng(seed); ph = r.random(8) * 6.283
    t = np.linspace(-1, 1, res + 1); t = np.sign(t) * np.abs(t) ** 0.8              # closer together toward the seams
    X, Y = np.meshgrid(t, t, indexing="ij")
    body = ((1 - np.abs(X) ** 2.6) * (1 - np.abs(Y) ** 2.6)).clip(0) ** 0.55
    px = X * w / 2 * (1 - 0.075 * (1 - np.abs(Y) ** 2.2)); py = Y * d / 2 * (1 - 0.075 * (1 - np.abs(X) ** 2.2))
    v, f, uv, idx = [], [], [], {}
    for side in (1, -1):
        q = np.arctan2(1 - np.abs(Y), 1 - np.abs(X)); near = np.exp(-((1 - np.abs(X)) ** 2 + (1 - np.abs(Y)) ** 2) * 1.7)
        fold = near * np.sin(q * 9 + np.sign(X) * ph[0] + np.sign(Y) * ph[1] + side) * 0.10 + 0.05 * np.sin(X * 4 + ph[2] + Y * 2.5) * np.sin(Y * 5 + ph[3] - X)
        z = side * h / 2 * body * (1 + folds * fold) + 0.012 * (X * Y) * h / 0.12
        for i in range(res + 1):
            for j in range(res + 1):
                edge = i in (0, res) or j in (0, res)
                if edge and side < 0:
                    idx[side, i, j] = idx[1, i, j]; continue
                idx[side, i, j] = len(v); v.append((px[i, j], py[i, j], z[i, j])); uv.append((X[i, j] * w / 2 + 0.37 * seed, Y[i, j] * d / 2 + 0.21 * seed))
        for i in range(res):
            for j in range(res):
                c = [idx[side, i, j], idx[side, i + 1, j], idx[side, i + 1, j + 1], idx[side, i, j + 1]]
                f.append(c if side > 0 else c[::-1])
    o = mesh_obj("throw-cushion", v, f, material, uv, True)
    rim = [v[idx[1, i, 0]] for i in range(res)] + [v[idx[1, res, j]] for j in range(res)] + [v[idx[1, i, res]] for i in range(res, 0, -1)] + [v[idx[1, 0, j]] for j in range(res, 0, -1)]
    return join([o, tube("piping", rim, 0.0042, pipe or material, 4, smooth_path=False, cyclic=True, res=1)], "throw-cushion")


def box_cushion(w, d, h, material, seed=1, pipe=None, crown=0.022, bevel=0.020):
    """A seat or back cushion of firm foam: slab() with a piped seam round its upper and its lower edge. Lies flat, middle at the origin."""
    o = [slab(w, d, h, material, seed, crown, bevel)]
    a, b, c = w / 2 - bevel * 0.2, d / 2 - bevel * 0.2, bevel * 1.5
    turn = [(a - c, -b), (a, -b + c), (a, b - c), (a - c, b), (-a + c, b), (-a, b - c), (-a, -b + c), (-a + c, -b)]
    for z in (h / 2 - bevel * 0.35, -h / 2 + bevel * 0.35):
        o.append(tube("piping", [(*p, z) for p in turn], 0.0042, pipe or material, 4, smooth_path=False, cyclic=True, res=1))
    return join(o, "box-cushion")


def sliding_leaf(w, h, name, at, rot_z=0.0, amount=0.9, axis="x", stile=0.05, glass=None, handle=1, material=None, depth=0.035, **more):
    """One glazed door panel that slides, `w` by `h`, facing -Y before it is turned by `rot_z`; its lower middle stands at `at`. `handle` -1 or 1: the side
    with the pull. Marked movable(name): it goes `amount` metres along the place's `axis`."""
    m = material or frame_mat(); s = stile
    o = [box("leaf", (s, depth, h), (x, 0, 0), m, 0.003, base=True) for x in (-w / 2 + s / 2, w / 2 - s / 2)]
    o += [box("leaf", (w - 2 * s, depth, s), (0, 0, z), m, 0.003, base=True) for z in (0, h - s)]
    x = handle * (w / 2 - s / 2)
    for y in (-depth / 2 - 0.022, depth / 2 + 0.022):
        o.append(tube("leaf-pull", [(x, y - math.copysign(0.022, y), 0.92), (x, y, 0.92), (x, y, 1.18), (x, y - math.copysign(0.022, y), 1.18)], 0.007, black_metal(), 6, smooth_path=False))
    o = [join(o, "leaf")]
    if glass is not False:
        g = mesh_obj("leaf-glass", [(-w / 2 + s, 0, s), (w / 2 - s, 0, s), (w / 2 - s, 0, h - s), (-w / 2 + s, 0, h - s)], [(0, 1, 2, 3)], glass or window_glass(), [(0, 0), (w, 0), (w, h), (0, h)])
        g.visible_shadow = g.visible_diffuse = False
        o.append(tag(g, light="none", fx="rainglass"))
    move(o, at, rot_z)
    return core.movable(o, name, "slide", at, amount, axis, **more)


def gate(w, h, name, at, rot_z=0.0, swing=1.4, material=None, boards_n=None, posts=True):
    """A boarded timber gate between two posts, facing -Y before it is turned by `rot_z`, hinged at its left; its lower middle stands at `at`.
    Marked movable(name)."""
    m = material or timber_mat((0.20, 0.165, 0.155), seed=12)
    n = boards_n or max(4, round(w / 0.11)); s = w / n
    leaf = [timber("gate-board", (s - 0.007, 0.022, h - 0.08), (-w / 2 + (i + 0.5) * s, 0, 0.06), m, 0.003, base=True) for i in range(n)]
    leaf += [timber("gate-rail", (w - 0.03, 0.03, 0.085), (0, 0.026, z), m, 0.003) for z in (0.30, h - 0.24)]
    leaf += [timber("gate-brace", (0.075, 0.028, math.hypot(w - 0.1, h - 0.6)), (0, 0.026, h / 2), m, 0.003, rot=(0, math.degrees(math.atan2(w - 0.1, h - 0.6)), 0))]
    for y in (-0.03, 0.055):
        leaf.append(box("gate-latch", (0.11, 0.016, 0.028), (w / 2 - 0.09, y, 1.02), black_metal(), 0.003))
    for z in (0.30, h - 0.24):
        leaf.append(box("gate-hinge", (0.20, 0.006, 0.030), (-w / 2 + 0.11, -0.014, z), black_metal(), 0.002))
    leaf = [join(leaf, "gate")]
    still = [box("gate-post", (0.09, 0.09, h + 0.10), (sx * (w / 2 + 0.052), 0.01, 0), m, 0.006, base=True) for sx in (-1, 1)] if posts else []
    move(leaf + still, at, rot_z)
    q = math.radians(rot_z)
    core.movable(leaf, name, "hinge", (at[0] - math.cos(q) * w / 2, at[1] - math.sin(q) * w / 2, at[2]), swing, "up")
    return leaf + still


def fence_run(a, b, h=1.9, material=None, step=1.8, **k):
    """slat_fence() on the ground from `a` to `b` (x, y), its face to the left of the way from a to b, with a post every `step` metres.
    The even light of the sky passes through it (ghost), so it can close a garden without darkening it."""
    L = math.dist(a, b); n = max(1, round(L / step))
    o = slat_fence(0, L, 0, h, material=material, posts=[0.03 + (L - 0.06) * i / n for i in range(n + 1)], **k)
    # built facing -Y along +X: turned half round it looks left of its own direction
    move(o, (b[0], b[1], 0), math.degrees(math.atan2(a[1] - b[1], a[0] - b[0])))
    return core.ghost(o)


def wall_lamp(at, out, watts=6.0, color=INDOORS, h=0.24):
    """A black up-and-down light on a wall at `at`, standing off it along `out` (x, y)."""
    x, y, z = at; ox, oy = out
    q = (x + ox * 0.06, y + oy * 0.06, z)
    o = [box("wall-lamp", (0.09, 0.09, h), (q[0], q[1], z - h / 2), black_metal(), 0.006, base=True), box("wall-lamp-foot", (0.05, 0.05, 0.10), (x + ox * 0.01, y + oy * 0.01, z - 0.05), black_metal(), base=True)]
    for s in (-1, 1):
        d = lathe("wall-lamp-lens", [(0, 0), (0.032, 0), (0.032, 0.004), (0, 0.004)], (q[0], q[1], z + s * (h / 2 + 0.002) - 0.002), glow("wall-lamp-lens", (1.0, 0.84, 0.66), 3.0), 14)
        tag(d, light="none", nolight=1); d.visible_shadow = d.visible_diffuse = False
        o.append(d)
        spot("wall-lamp", (q[0] + ox * 0.04, q[1] + oy * 0.04, z + s * (h / 2 + 0.03)), (q[0] - ox * 0.12, q[1] - oy * 0.12, z + s * 1.4), color, watts * 12, 95, 0.8, 0.04)
    return o
