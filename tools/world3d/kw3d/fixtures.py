"""Hard things for the wet rooms, the garage and the front of the house: taps, showers, baths,
bottles, doors, tools, cartons. Built at the origin unless noted; use core.move() to place."""

from __future__ import annotations

import math

import bpy    # first: bmesh and mathutils only exist once bpy is loaded
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter

from kw3d import tex
from kw3d.outlook import Sheet
from kw3d.core import area, box, grid, lathe, mat, mesh_obj, modify, move, point, smooth_angle, spot, tag, to_mesh, tube
from kw3d.props import WARM, black_metal, glow

# -- shaping helpers ----------------------------------------------------------------------------------


def map_uv(o, scale=1.0, shift=(0.0, 0.0)):
    """Flat texture in metres: uv = (metres - shift) * scale, by the same box projection as core.box_uv."""
    from kw3d.core import box_uv
    s = scale if isinstance(scale, (tuple, list)) else (scale, scale)
    box_uv(o, 1.0)
    l = o.data.uv_layers["UVMap"]
    uv = np.empty(len(l.data) * 2); l.data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    l.data.foreach_set("uv", ((uv - np.array(shift)) * np.array(s)).ravel())
    return o


def ring(w, d, z=0.0, n=4.0, seg=48, at=(0.0, 0.0)):
    """A closed loop: 2 is an ellipse, 4 a soft rectangle, 12 nearly square corners."""
    a = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    c, s = np.cos(a), np.sin(a)
    x = np.sign(c) * np.abs(c) ** (2 / n) * w / 2 + at[0]
    y = np.sign(s) * np.abs(s) ** (2 / n) * d / 2 + at[1]
    return np.stack([x, y, np.full(seg, z)], 1)


def rounded(w, d, z=0.0, r=0.02, seg=6, at=(0.0, 0.0)):
    """A rectangle with round corners as a closed loop."""
    out = []
    for k, (cx, cy) in enumerate(((w / 2 - r, d / 2 - r), (-w / 2 + r, d / 2 - r), (-w / 2 + r, -d / 2 + r), (w / 2 - r, -d / 2 + r))):
        for i in range(seg + 1):
            a = (k + i / seg) * math.pi / 2
            out.append((cx + r * math.cos(a) + at[0], cy + r * math.sin(a) + at[1], z))
    return np.array(out)


def loft(name, rings, material=None, cap0=True, cap1=False, angle=40):
    """Skin a stack of equal loops, bottom to top on the outside (then down the inside)."""
    n = len(rings[0])
    v = np.concatenate(rings)
    f = []
    for j in range(len(rings) - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            f.append((a, b, b + n, a + n))
    if cap0:
        f.append(tuple(range(n))[::-1])
    if cap1:
        k = (len(rings) - 1) * n
        f.append(tuple(k + i for i in range(n)))
    o = mesh_obj(name, v, f, material)
    if cap0 and cap1:                          # a closed shape faces outward, whatever way its loops ran
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=bm.faces[:]); bm.to_mesh(o.data)
        bm.free()
    return smooth_angle(o, angle)


def steam(w, h, at, amount=0.35, tint="#8f8890", seed=0, rot_z=0.0, soft=0.8):
    """A drifting wisp on an upright sheet that faces -Y; `at` is the middle of its bottom edge."""
    m = mat(f"steam-{seed}-{amount}", tint, 1.0, alpha=0.01, fx="steam", double=True, amount=amount, tint=tint, seed=seed, soft=soft)
    o = mesh_obj("steam", [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    tag(o, light="none", fx="steam")
    return move(o, at, rot_z)


def pane(name, corners, alpha=0.07, color=(0.72, 0.74, 0.80)):
    """A sheet of clear glass through four corners."""
    m = mat(f"pane-{alpha}", color, 0.05, alpha=alpha, fx="glass", double=True)
    o = mesh_obj(name, corners, [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", fx="glass")


def finer_rain(k):
    """Draw the drops on every pane made so far `k` times smaller than life, as a painter does."""
    for o in bpy.data.objects:
        if o.get("fx") == "rainglass":
            l = o.data.uv_layers["UVMap"].data
            uv = np.empty(len(l) * 2); l.foreach_get("uv", uv); l.foreach_set("uv", uv * k)


def strip(name, size, at, color=(1.0, 0.89, 0.76), strength=1.5):
    """A glowing bar (LED strip, tube). It is only seen; add an area light for what it throws."""
    o = box(name, size, at, glow(f"{name}-glow", color, strength))
    o.visible_diffuse = o.visible_shadow = False
    return tag(o, light="none")


SHEEN = (0.66, 0.62, 0.62)     # what black metal and dark glass catch


def satin():
    """Dark satin metal for taps, rails and frames: light enough to show its shape in a dim room."""
    return mat("satin-metal", (0.185, 0.18, 0.18), 0.36, 0.25)


def mirror_only(m):
    """Leave a wet floor's shine to the mirror: the room's blurred reflection on top would lie on it like milk."""
    m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.0
    return m


def catch_light(points, width=0.004, color=(0.62, 0.59, 0.60)):
    """The pale line a painter draws where a hard edge catches the light."""
    m = mat(f"edge-{color}", color, 0.5)
    return [box("edge", tuple(max(width, abs(b - a) + width * .5) for a, b in zip(p, q)), tuple((a + b) / 2 for a, b in zip(p, q)), m, width * .3, 1)
            for p, q in zip(points, points[1:])]


def strip_light(name, p0, p1, toward, watts, color=WARM, width=0.03):
    """Light thrown by a strip from p0 to p1, facing the point `toward`."""
    p0, p1, to = Vector(p0), Vector(p1), Vector(toward)
    c = (p0 + p1) / 2
    x = (p1 - p0).normalized()
    z = c - to
    z = (z - x * z.dot(x)).normalized()
    o = area(name, c, to, color, watts, ((p1 - p0).length, width))
    o.rotation_euler = Matrix((x, z.cross(x), z)).transposed().to_euler()
    return o


@tex.cached
def slate_tiles(color, nx=2, ny=4, seed=6, size=2048, grout=(0.16, 0.15, 0.155), gap=8, rough=0.16, cracks=0, crack=(0.80, 0.74, 0.72), angle=1.0, vary=0.02, level=1.0):
    """Honed slate in big tiles: slanting brushed relief, thin pale cracks, a lit edge by each joint. `level` under 1 draws
    the cracks out into long, nearly level veins, finer and fainter."""
    r = tex.rng(seed)
    a = tex.strokes(size, size, 5200, size * .07, size * .005, seed, angle, .35)
    b = tex.strokes(size, size, 9000, size * .03, size * .0022, seed + 1, angle, .5)
    t = a * .45 + b * .35 + tex.fbm(size, size, 4, 4, 6, seed + 2) * .5 - .15
    relief = np.clip((b - np.roll(b, (2, 2), (0, 1))) * 1.6, -.5, .5)
    lines = Image.new("L", (size, size)); d = ImageDraw.Draw(lines)
    for _ in range(cracks):
        x, y, h = r.random() * size, r.random() * size, r.normal() * .35 + (math.pi if r.random() < .5 else 0)
        pts, v = [(x, y)], int(70 + 185 * r.random() ** 2)
        for _ in range(r.integers(8, 34)):
            h += r.normal() * .55; h -= math.sin(h) * .06
            s = size * .007 * (.5 + r.random())
            x += math.cos(h) * s * (3 - 2 * level); y += math.sin(h) * s * .8 * level
            pts.append((x, y))
        for ox in (-size, 0, size):
            for oy in (-size, 0, size):
                d.line([(px + ox, py + oy) for px, py in pts], fill=int(v * (.4 + .6 * level)), width=int(2 + r.random() * 2.4 * level))
    k = np.asarray(lines.filter(ImageFilter.GaussianBlur(.7)), np.float32)[..., None] / 255
    img = np.asarray(color)[None, None] * (1 + (t[..., None] - .5) * 2 * rough + relief[..., None] * .5)
    img = img * (1 - k * .5) + np.asarray(crack) * k * .5
    tw, th = size / nx, size / ny
    for j in range(ny):
        for i in range(nx):
            img[int(j * th):int((j + 1) * th), int(i * tw):int((i + 1) * tw)] *= 1 + (r.random() - .5) * 2 * vary
    g = gap // 2
    for n, s in ((nx, tw), (ny, th)):
        for i in range(n):
            c = int(i * s)
            for off in range(-g, gap - g) if gap else ():
                ix = (c + off) % size
                if n is nx and s == tw:
                    img[:, ix] = grout
                else:
                    img[ix] = grout
            for off in range(gap - g, gap - g + 4) if gap else ():
                ix = (c + off) % size
                if n is nx and s == tw:
                    img[:, ix] *= 1.2
                else:
                    img[ix] *= 1.2
    return np.clip(img, 0, 1)


@tex.cached
def terrazzo_tiles(color, size=2048, seed=8, joint=(0.74, 0.67, 0.64)):
    """Two by two terrazzo tiles: pale worms and small dark chips in a warm ground, thin pale joints."""
    r = tex.rng(seed)
    base = np.clip(tex.tint(color, tex.fbm(size, size, 5, 5, 5, seed), 0.12), 0, 1)
    im = Image.fromarray((base * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    c0 = np.asarray(color)

    def chips(n, lo, hi, tones, flat):
        for _ in range(n):
            x, y, s = r.random() * size, r.random() * size, lo + (hi - lo) * r.random() ** 2.2
            k = r.integers(5, 9); a = np.sort(r.random(k)) * 6.283; t = r.random() * 3.14
            q = np.stack([np.cos(a), np.sin(a) * (flat + (1 - flat) * r.random())], 1) * s * (.65 + .35 * r.random((k, 1)))
            q = q @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]])
            col = np.clip(c0 * tones[r.integers(len(tones))] * (.92 + .16 * r.random()), 0, 1)
            for ox in (-size, 0, size):
                for oy in (-size, 0, size):
                    d.polygon([(px + x + ox, py + y + oy) for px, py in q], fill=tuple(int(v * 255) for v in col))
    chips(3400, 7, 34, (.70, .82, 1.16, 1.28, 1.42), .24)
    chips(3000, 6, 19, (.06, .12, .20, .34), .40)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.1)), np.float32) / 255
    a = a.copy()
    for i in range(2):
        c = i * size // 2
        for off in range(-4, 4):
            a[(c + off) % size] = joint; a[:, (c + off) % size] = joint
    return a


@tex.cached
def terry_cloth(color, size=1024, seed=6):
    """Towelling: little loops with soft light and dark drifts."""
    n = tex.noise(size, size, 380, 380, seed) * .6 + tex.noise(size, size, 190, 210, seed + 1) * .4
    return np.clip(tex.tint(color, n, .55) * (1 + (tex.fbm(size, size, 4, 6, 4, seed + 2)[..., None] - .5) * .12), 0, 1)


# -- taps and showers ------------------------------------------------------------------------------------


def wall_tap(m=None, reach=0.165):
    """Spout and lever on two round plates; wall at x=0, spout toward +X, lever 0.11 to +Y."""
    m = m or satin()
    out = []
    for y in (0, 0.105):
        out.append(lathe("tap-plate", [(0, 0), (.030, 0), (.030, .006), (.027, .010), (0, .010)], (0, y, 0), m, 32, rot=(0, 90, 0)))
    out.append(tube("tap-spout", [(0, 0, 0), (reach * .55, 0, 0), (reach * .86, 0, 0), (reach, 0, -.006), (reach + .004, 0, -.032)], 0.0115, m, 16))
    out.append(lathe("tap-body", [(0, 0), (.016, 0), (.016, .040), (.013, .044), (0, .044)], (0, .105, 0), m, 28, rot=(0, 90, 0)))
    out.append(tube("tap-lever", [(.030, .105, 0), (.110, .105, .004)], 0.0065, m, 10, False))
    out += [glint([(.012, 0, 0), (reach * .8, 0, 0)], .0115, (0, -.4, .9), SHEEN, .2, .10), glint([(.032, .105, 0), (.108, .105, .004)], .0065, (0, -.4, .9), SHEEN, .2, .10)]
    return out


def rain_shower(arm=0.55, head=0.30, drop=0.10, m=None):
    """Ceiling-high arm and square head; wall flange at the origin, reaching toward -X."""
    m = m or satin()
    out = [lathe("shower-flange", [(0, 0), (.032, 0), (.032, .008), (.026, .012), (0, .012)], (0, 0, 0), m, 32, rot=(0, -90, 0)),
           tube("shower-arm", [(0, 0, 0), (-arm + .07, 0, 0), (-arm + .015, 0, 0), (-arm, 0, -.012), (-arm, 0, -.07), (-arm, 0, -drop)], 0.0115, m, 16),
           lathe("shower-neck", [(0, 0), (.022, 0), (.016, .03), (0, .03)], (-arm, 0, -drop), m, 24)]
    plate = loft("shower-head", [rounded(head - .008, head - .008, 0, .008), rounded(head, head, .003, .01), rounded(head, head, .010, .01),
                                 rounded(head - .01, head - .01, .013, .008)], m, True, True)
    out.append(move(plate, (-arm, 0, -drop - .013)))
    rub = mat("rubber-nozzle", (0.17, 0.165, 0.17), 0.6)
    k, s = 13, head * .86
    v, f = [], []
    for i in range(k):
        for j in range(k):
            x, y = -arm - s / 2 + s * i / (k - 1), -s / 2 + s * j / (k - 1)
            n = len(v)
            for a, b, c, z in ((-1, -1, .0042, 0), (1, -1, .0042, 0), (1, 1, .0042, 0), (-1, 1, .0042, 0), (0, 0, 0, -.006)):
                v.append((x + a * c, y + b * c, -drop - .0132 + z))
            f += [(n + 1, n, n + 4), (n + 2, n + 1, n + 4), (n + 3, n + 2, n + 4), (n, n + 3, n + 4)]
    out.append(tag(mesh_obj("shower-nozzles", v, f, rub), light="vertex"))
    return out


def hand_shower(m=None, hose=0.62):
    """Slim hand shower on a holder; wall at x=0, everything toward -X; origin at the holder."""
    m = m or satin()
    out = [lathe("holder-plate", [(0, 0), (.028, 0), (.028, .008), (0, .008)], (0, 0, 0), m, 28, rot=(0, -90, 0)),
           tube("holder-arm", [(0, 0, 0), (-.055, 0, 0), (-.055, .062, 0)], 0.009, m, 12, False),
           lathe("handset", [(0, -.05), (.010, -.05), (.0115, .02), (.0125, .22), (.0115, .255), (0, .258)], (-.055, .062, 0), m, 24)]
    out.append(glint([(-.055, .062, -.04), (-.055, .062, .245)], .0118, (-.5, -.85, 0), SHEEN, .22, .22))
    x = -.052
    out.append(tube("hose", [(x, .062, -.05), (x, .066, -.16), (x + .008, .100, -hose * .7), (x + .015, .060, -hose), (x + .015, -.050, -hose),
                             (x + .02, -.075, -hose * .7), (x + .03, -.030, -.15), (-.02, -.005, -.02)], 0.0075, m, 10, res=8))
    return out


def mixer_plate(w=0.12, h=0.265, m=None):
    """Recessed shower valve on a wall that faces -Y; origin at its middle."""
    m = m or satin()
    return [box("mixer-plate", (w, .010, h), (0, -.005, 0), m, .004), box("mixer-lever", (.018, .035, .075), (.004, -.026, .02), m, .004),
            lathe("mixer-hub", [(0, 0), (.022, 0), (.022, .02), (0, .02)], (0, -.01, .02), m, 24, rot=(90, 0, 0)),
            lathe("mixer-knob", [(0, 0), (.016, 0), (.016, .028), (0, .028)], (0, -.01, -.075), m, 24, rot=(90, 0, 0))]


def brass():
    """Aged brass: nearly black where nothing bright is mirrored, so its streaks (glint) read as polish."""
    return mat("aged-brass", (0.40, 0.315, 0.245), 0.30, 0.45)


def glint(points, r, toward, color=(0.86, 0.73, 0.61), width=0.16, power=0.32):
    """The bright streak along a polished tube, on the side that faces `toward` (a direction). `power` is how
    bright it stays in the dark."""
    t = Vector(toward).normalized() * r * (1 - width * .45)
    m = mat(f"glint-{color}-{power}", color, 0.35, emit=color, emit_strength=power)
    return tube("glint", [tuple(Vector(p) + t) for p in points], r * width, m, 6, len(points) > 2, res=4)


@tex.cached
def brushed_streaks(bars, color, power, size=256, seed=4):
    """Light drawn down a glazed side: `bars` = [(centre, width, strength), ...] across, fading at the ends (alpha, `power` at most)."""
    u = np.linspace(0, 1, size)[None]; v = np.linspace(1, 0, size)[:, None]
    a = np.zeros((size, size))
    wob = (tex.noise(size, size, 5, 3, seed) - .5) * .05
    for c, w, k in bars:
        a += k * np.exp(-(np.abs(u + wob - c) / w) ** 3)
    a *= .75 + .5 * (tex.noise(size, size, 3, 60, seed + 1) - .5)
    a *= np.clip(v / .45, 0, 1) ** 1.3 * np.clip((1 - v) / .03, 0, 1) * np.clip(u / .06, 0, 1) * np.clip((1 - u) / .06, 0, 1)
    return np.dstack([np.ones((size, size, 1)) * color, np.clip(a, 0, 1) * power])


class Tub:
    """The shape of a freestanding tub, fitted to the outline in the painting: an oval rim (L, W) whose sides hang almost
    upright and turn under toward a foot smaller by `tuck` (along, across). `curve` = (how soon, how round) they turn;
    `n` the squareness of the loop at foot and rim; `skew` how far the far side is pushed along."""

    def __init__(self, rim=(2.29, 1.20), tuck=(.53, .353), h=.576, curve=(1.484, 1.197), n=(2.86, 2.78), skew=.178):
        self.rim, self.tuck, self.h, self.curve, self.n, self.skew = rim, tuck, h, curve, n, skew

    def loop(self, t, off=0.0, a=None, z=None):
        """The outline at height share t, `off` metres outside (in, when negative) the outer skin, at the angles `a`."""
        p, q = self.curve
        a = np.linspace(0, 2 * math.pi, 112, endpoint=False) if a is None else a
        g = 1 - (1 - (1 - t) ** p) ** (1 / q)
        w, d = (r - k * g + 2 * off for r, k in zip(self.rim, self.tuck))
        m = self.n[0] + (self.n[1] - self.n[0]) * t
        c, s = np.cos(a), np.sin(a)
        x, y = np.sign(c) * np.abs(c) ** (2 / m) * w / 2, np.sign(s) * np.abs(s) ** (2 / m) * d / 2
        return np.stack([x + self.skew * y, y, np.full(len(a), t * self.h if z is None else z)], 1)


def bath_sheen(tub, span, high, bars, color, power, seed=4):
    """The room mirrored in the glaze of a `bath`: soft upright licks on its outside, from angle span[0] to span[1] (degrees)
    and from height share high[0], where they have faded out, up to high[1]."""
    U, V = 32, 16
    a = np.radians(np.linspace(*span, U + 1))
    v = np.concatenate([tub.loop(t, .003, a) for t in np.linspace(*high, V + 1)])
    uv = [(i / U, j / V) for j in range(V + 1) for i in range(U + 1)]
    f = [(k, k + 1, k + U + 2, k + U + 1) for j in range(V) for i in range(U) for k in [j * (U + 1) + i]]
    m = mat(f"bath-sheen-{color}-{power}-{seed}", (1, 1, 1), 1.0, image=brushed_streaks(bars, color, power, 256, seed), alpha_image=True)
    o = mesh_obj("bath-sheen", v, f, m, uv, smooth=True)
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none")


def bath(tub, m=None, water=0.50, wall=0.050):
    """A freestanding tub with a flat ledge `wall` wide for a rim. Returns [tub, ledge, water, overflow, slot]."""
    m = m or mat("bath-white", (0.80, 0.755, 0.74), 0.22)
    h = tub.h
    rings = [tub.loop(0, -.03, z=.0)]
    rings += [tub.loop(t) for t in (0, .003, .010, .022, .04, .065, .10, .15, .21, .29, .38, .48, .59, .70, .81, .91)]
    rings += [tub.loop(1, o, z=h - d) for o, d in ((0, .012), (-.001, .005))]
    inner = [tub.loop(t, -wall - .10 * (1 - t) ** 3) for t in (.93, .84, .73, .61, .49, .38, .28, .20)]
    rings_in = [tub.loop(1, -wall + .001, z=h - .005), tub.loop(1, -wall - .002, z=h - .012)] + inner + [tub.loop(.17, -wall - .22)]
    ledge = [tub.loop(1, o, z=h - d) for o, d in ((-.001, .005), (-.0025, .0015), (-.007, 0), (-wall * .5, -.0006), (-wall + .007, 0), (-wall + .0025, .0015), (-wall + .001, .005))]
    body = loft("bath", rings, m, True, False, 60)
    lining = loft("bath-lining", rings_in, mat("bath-lining", (0.76, 0.70, 0.67), 0.25), False, True, 60)
    lip = mat("bath-lip", (0.84, 0.77, 0.74), 0.25)
    out = [body, lining, loft("bath-lip", ledge, lip, False, False, 60)]
    if water:
        wm = mat("bath-water", "#56706e", 0.08, fx="water", deep="#6d7270", pale="#dcd9d2", glow=0.88, ripple=1.6, caustic=0.7, net=1.5, fine=1.6)
        o = mesh_obj("bath-water", tub.loop(water / h, -wall - .001), [tuple(range(112))], wm)
        o.visible_shadow = o.visible_diffuse = False
        out.append(tag(o, light="none", fx="water"))
    return out


def overflow(at, turn=0.0):
    """The slot under a bath's rim, on a side that faces -Y."""
    out = [box("overflow", (.105, .010, .020), (0, 0, 0), mat("overflow", (0.44, 0.40, 0.37), 0.3), .006, 3), box("overflow-slot", (.088, .012, .009), (0, -.001, 0), mat("slot", (.05, .045, .045), .8), .002)]
    return move(out, at, turn)


@tex.cached
def brass_seen(size=256, base=(.185, .142, .110), tint=(1, 1, 1)):
    """Aged brass as the painter shades a round tube of it: a broad soft light left of the middle, a bright one right of it, one
    along the top of what lies level, dark olive edges. Looked up by the way the surface faces the eye (see `burnish`)."""
    y, x = np.mgrid[1:-1:size * 1j, -1:1:size * 1j]
    lobe = lambda q, c, w: np.exp(-((q - c) / w) ** 2)
    r = np.sqrt(x * x + y * y)
    up, level = 1 - np.clip(np.abs(y) * 1.4, 0, 1), 1 - np.clip(np.abs(x) * 1.2, 0, 1)
    c = np.array(base) * np.ones((size, size, 1))
    for k, col in ((lobe(x, .50, .15) * up, (.40, .355, .325)), (lobe(x, -.36, .20) * up, (.175, .155, .135)), (lobe(y, .52, .13) * level, (.46, .42, .39)), (lobe(y, -.30, .20) * level, (.10, .085, .07))):
        c += k[..., None] * np.array(col) * tint
    return c * np.clip((1.02 - r) / .20, .42, 1)[..., None]


def burnish(objs, hero, name="aged-brass", image=None):
    """Paint polished metal with its own reflections, by the way each point faces the painter: no baked light can do that."""
    from kw3d.bedding import Eye
    eye = Eye(hero)
    m = mat(name + "-seen", (0, 0, 0), 0.4, image=image or brass_seen(), emit="image", emit_strength=1.0)
    bpy.context.view_layer.update()
    for o in objs:
        if o.type != "MESH" or not o.data.materials or not o.data.materials[0].name.startswith(name):
            continue
        me, w = o.data, o.matrix_world
        co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", co)
        vi = np.empty(len(me.loops), int); me.loops.foreach_get("vertex_index", vi)
        nr = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get("vector", nr)
        R = np.array(w.to_3x3())
        p = co.reshape(-1, 3) @ R.T + np.array(w.translation); n = nr.reshape(-1, 3) @ R.T
        d = np.array(eye.at) - p[vi]; d /= np.linalg.norm(d, axis=1)[:, None]
        side = np.cross((0, 0, 1.0), d); side /= np.linalg.norm(side, axis=1)[:, None]
        top = np.cross(d, side)
        l = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
        l.data.foreach_set("uv", np.stack([.5 + .49 * (n * side).sum(1), .5 + .49 * (n * top).sum(1)], 1).ravel())
        me.materials[0] = m
    return objs


def floor_tap(m=None, h=1.127, body=0.80):
    """Tall bath filler standing on the floor: round column, gooseneck toward -Y, crossbar with a hand
    shower on the left and hoses. Origin at the foot."""
    m = m or brass()
    b = body
    out = [lathe("tap-foot", [(0, 0), (.045, 0), (.045, .008), (.028, .014), (0, .014)], (0, 0, 0), m, 32),
           tube("tap-column", [(0, 0, 0), (0, 0, b + .045)], .0265, m, 24, False), lathe("tap-collar", [(0, 0), (.0275, 0), (.0275, .008), (.017, .014), (0, .014)], (0, 0, b + .044), m, 28)]
    R, z0 = .092, h - .092
    arc = [(0, 0, b + .05), (0, 0, b + .15), (0, 0, z0 - .01)] + [(R * (1 - math.cos(a)) * .80, -R * (1 - math.cos(a)) * .60, z0 + R * math.sin(a)) for a in np.linspace(.15, math.pi * .96, 14)]
    x, y, z = arc[-1]
    out.append(tube("tap-neck", arc + [(x + .003, y - .002, z - .035)], .0155, m, 20, True, res=5))
    out.append(tube("tap-bar", [(-.175, 0, b), (.115, 0, b)], .0175, m, 20, False))
    for x, w in ((.105, .030), (.045, .010), (-.05, .010), (-.115, .012)):
        out.append(lathe("tap-ring", [(0, 0), (.0205, 0), (.0215, .002), (.0215, w - .002), (.0205, w), (0, w)], (x, 0, b), m, 24, rot=(0, 90, 0)))
    out.append(lathe("tap-knob", [(0, 0), (.011, 0), (.011, .022), (.008, .026), (0, .026)], (-.115, 0, b + .016), m, 16))
    out.append(lathe("tap-cradle", [(0, -.03), (.0225, -.03), (.0235, 0), (.0225, .024), (.016, .028), (0, .028)], (-.178, 0, b), m, 24))
    out.append(lathe("tap-handset", [(0, 0), (.0135, 0), (.0145, .02), (.0145, .225), (.0125, .232), (0, .232)], (-.178, 0, b + .02), m, 24))
    for pts in ([(-.178, 0, b - .02), (-.180, 0, b - .15), (-.195, .01, b - .30), (-.21, .02, .20), (-.17, .02, .012)],
                [(-.115, 0, b - .01), (-.113, 0, b - .15), (-.104, .01, b - .30), (-.10, .01, .012)],
                [(.075, 0, b - .01), (.077, 0, b - .12), (.092, .01, b - .28), (.10, .01, .012)]):
        out.append(tube("tap-hose", pts, .0065, m, 10))
    return out


def wall_cylinder(m=None, h=0.225, r=0.0385, off=0.075, watts=14, color=WARM):
    """A round can on a wall that faces -Y, lit from below; origin on the wall at the can's foot."""
    m = m or brass()
    can = lathe("sconce", [(r - .006, .012), (r - .006, 0), (r - .001, 0), (r, .002), (r, h - .002), (r - .003, h), (0, h)], (0, -off, 0), m, 36)
    lit = mat("sconce-lit", (1, 1, 1), 0.5, emit=color, emit_strength=2.6, double=True)
    disc = lathe("sconce-disc", [(0, 0), (r - .003, 0)], (0, -off, -.001), lit, 28)
    disc.visible_diffuse = disc.visible_shadow = False
    return [can, tag(disc, light="none"), box("sconce-plate", (.05, off - r + .004, .11), (0, -(off - r) / 2, h * .5), mat("dull-brass", (0.46, 0.41, 0.35), 0.4), .003),
            spot("sconce", (0, -off + .012, -.004), (0, -off + .012, -1.0), color, watts, 158, 1.0, .03)]


def towel_rail(L=0.90, m=None, off=0.085):
    """A thick rail on two round plates, on a wall that faces -Y; origin at the left plate, on the wall."""
    m = m or brass()
    out = [tube("rail", [(-.012, -off, 0), (L + .045, -off, 0)], .0145, m, 20, False)]
    for x in (0, L):                                     # the plates catch it on their rims
        rim = [(x + .0475 * math.cos(a), -.012, .0475 * math.sin(a)) for a in np.linspace(0, 6.283, 41)[:-1]]
        out.append(tube("glint", rim, .0012, mat("glint-rim", (0.60, 0.51, 0.43), 0.35, emit=(0.60, 0.51, 0.43), emit_strength=.30), 5, cyclic=True, res=2))
    for x in (0, L):
        out += [lathe("rail-plate", [(0, 0), (.049, 0), (.050, .003), (.048, .010), (.040, .013), (0, .013)], (x, 0, 0), mat("dull-brass", (0.46, 0.41, 0.35), 0.4), 36, rot=(90, 0, 0)),
                tube("rail-post", [(x, 0, 0), (x, -off, 0)], .016, m, 18, False), lathe("rail-ring", [(0, 0), (.0185, 0), (.0185, .012), (0, .012)], (x + .022, -off, 0), m, 24, rot=(0, 90, 0))]
    return out


def timber_stool(r=0.18, h=0.40, arches=(3,)):
    """A round-topped stool on four thick splayed legs cut from the solid: arched out where a gap (0..3, ahead of each leg) is in
    `arches`, only split between the others."""
    top = mat("stool-top", (1, 1, 1), 0.45, image=tex.wood((0.335, 0.285, 0.250), 0.62, 41, 1024, 9))
    side = mat("stool-side", (1, 1, 1), 0.6, image=tex.wood((0.255, 0.225, 0.208), 0.70, 42, 1024, 24))
    t = .038
    disc = lathe("stool-top", [(0, 0), (r - .006, 0), (r, .006), (r, t - .007), (r - .007, t), (0, t)], (0, 0, h - t), top, 56)
    map_uv(disc, 2.0)
    out = [disc]
    H = h - t
    for k in range(4):
        a = math.radians(45 + 90 * k)
        # a wedge of a tapering drum: wide at the foot, all but touching its neighbours at the top
        rings = []
        for z in np.concatenate([np.linspace(0, .42, 12), [.6, .8, 1]]):
            ro = .200 - .050 * z
            cut = math.sqrt(max(0.0, 1 - (z / .40) ** 2))
            lo, hi = (math.radians(44.3 - (15.0 if g in arches else 1.6) * cut) for g in ((k - 1) % 4, k))
            ri = .105 - .055 * min(1, z / .5)
            pts = []
            for q in np.linspace(-lo, hi, 13):
                bulge = math.cos(.62) / math.cos(q * .82)         # a flat sawn face, not a round one
                pts.append((ro * bulge * math.cos(a + q), ro * bulge * math.sin(a + q), z * H))
            for q in np.linspace(hi, -lo, 5):
                pts.append((ri * math.cos(a + q), ri * math.sin(a + q), z * H))
            rings.append(np.array(pts))
        leg = loft("stool-leg", rings, side, True, False, 50)
        out.append(map_uv(leg, 2.2, (k * .23, 0)))
    return out


# -- basins, bottles ----------------------------------------------------------------------------------------


def vessel_basin(w, d, h=0.12, m=None, wall=0.012, r=0.022, lip=(0.50, 0.47, 0.47)):
    """A rectangular basin that stands on the counter."""
    m = m or mat("basin", (0.105, 0.105, 0.115), 0.22)
    t = wall
    rings = [rounded(w - .012, d - .012, 0, r), rounded(w - .004, d - .004, .004, r), rounded(w, d, .014, r), rounded(w, d, h - .003, r),
             rounded(w - .004, d - .004, h, r - .002), rounded(w - 2 * t + .004, d - 2 * t + .004, h, r - .004), rounded(w - 2 * t, d - 2 * t, h - .004, r - .004),
             rounded(w - 2 * t - .01, d - 2 * t - .01, .035, r), rounded(w - 2 * t - .05, d - 2 * t - .05, .020, r - .002), rounded(.05, .05, .017, .02)]
    out = [loft("basin", rings, m, True, True)]
    lip = mat("basin-lip", lip, 0.25)
    out.append(loft("basin-lip", [rounded(w - .001, d - .001, h - .0025, r), rounded(w - .004, d - .004, h + .0006, r - .002), rounded(w - 2 * t + .003, d - 2 * t + .003, h + .0006, r - .004)], lip, False))
    out.append(lathe("waste", [(0, 0), (.022, 0), (.022, .003), (.018, .005), (0, .005)], (0, 0, .017), black_metal(), 24))
    return out


def bottle(r=0.032, h=0.13, color=(0.06, 0.06, 0.065), neck=0.35, cap=(0.03, 0.03, 0.032), label=None, pump=False, seg=28, shine=0.0):
    """A glass or ceramic bottle with a cap or a pump, and a paper label if a colour is given. `shine`: how bright the
    streaks are that dark glass catches down its sides."""
    g = mat(f"bottle-{color}", color, 0.18)
    c = mat(f"cap-{cap}", cap, 0.4)
    nk = r * neck
    sh = h * .70
    out = [lathe("bottle", [(0, 0), (r * .9, 0), (r, .004), (r, sh), (r * .93, sh + r * .22), (r * .6, sh + r * .48), (nk, sh + r * .62), (nk, h * .86), (0, h * .86)], (0, 0, 0), g, seg)]
    if pump:
        out += [lathe("pump-collar", [(0, 0), (nk * 1.35, 0), (nk * 1.35, h * .07), (nk * .5, h * .08), (nk * .5, h * .16), (0, h * .16)], (0, 0, h * .84), c, 18),
                box("pump-head", (r * 1.5, r * .5, h * .035), (r * .35, 0, h * 1.01), c, .002)]
    else:
        out.append(lathe("bottle-cap", [(0, 0), (nk * 1.25, 0), (nk * 1.25, h * .16), (nk * 1.1, h * .17), (0, h * .17)], (0, 0, h * .83), c, 18))
    if label:
        out.append(lathe("label", [(r * 1.012, h * .16), (r * 1.012, h * .56)], (0, 0, 0), mat(f"label-{label}", label, 0.85), seg))
    if shine:
        for a, w in ((205, .10), (330, .06)):
            d = (math.cos(math.radians(a)), math.sin(math.radians(a)), 0)
            out.append(glint([(0, 0, h * .06), (0, 0, sh * .96)], r, d, SHEEN, w, shine))
        out.append(glint([(0, 0, sh + r * .7), (0, 0, h * .84)], nk, (-.8, -.6, 0), SHEEN, .3, shine))
    return tag(out, light="vertex")


def candle_jar(r=0.026, h=0.05):
    g = mat("jar", (0.16, 0.15, 0.155), 0.2)
    return tag([lathe("jar", [(0, 0), (r, 0), (r, h * .8), (r * .96, h * .82), (r * .96, h), (0, h)], (0, 0, 0), g, 24)], light="vertex")


def sprig(h=0.22, stems=6, seed=1, color=(0.36, 0.35, 0.29), leaf=0.075, spread=0.55):
    """Olive-like twigs for a vase: thin stems with pairs of narrow leaves. Origin at the vase mouth."""
    r = np.random.default_rng(seed)
    m = mat(f"leaf-{color}", color, 0.7, double=True)
    v, f, out = [], [], []
    for s in range(stems):
        a = s / stems * 2 * math.pi + r.random()
        lean = spread * (0.35 + r.random() * .65)
        L = h * (0.7 + .45 * r.random())
        P = lambda t: np.array([math.cos(a) * lean * L * t ** 1.5, math.sin(a) * lean * L * t ** 1.5, L * t * (1 - .18 * lean * t) - .03])
        out.append(tube("twig", [tuple(P(t)) for t in np.linspace(0, 1, 5)], .0014, m, 5))
        for i in range(9):
            t = .25 + .75 * i / 8
            p, q = P(t), P(min(1.05, t + .05)); up = (q - p) / np.linalg.norm(q - p)
            for k in (0, 1) if i < 8 else (0,):
                b = i * 1.6 + k * math.pi + r.random() * .6
                side = np.cross(up, [math.cos(b), math.sin(b), .1]); side /= np.linalg.norm(side)
                d = up * (.75 if i < 8 else 1.6) + side * (.9 if i < 8 else .1); d /= np.linalg.norm(d)
                w = np.cross(d, side + up * .3); w /= np.linalg.norm(w)
                l = leaf * (1.1 - .45 * t) * (.8 + .4 * r.random())
                n = len(v)
                nrm = np.cross(w, d)
                for x, y, z in ((0, 0, 0), (.3, .12, .01), (.3, 0, -.02), (.3, -.12, .01), (.68, .105, -.02), (.68, 0, -.05), (.68, -.105, -.02), (1, 0, -.12)):
                    v.append(p + d * l * x + w * l * y + nrm * l * z)
                f += [(n, n + 2, n + 1), (n, n + 3, n + 2), (n + 1, n + 2, n + 5, n + 4), (n + 2, n + 3, n + 6, n + 5), (n + 4, n + 5, n + 7), (n + 5, n + 6, n + 7)]
    out.append(mesh_obj("leaves", v, f, m, smooth=True))
    return tag(out, light="vertex")


def glass_lines(r=0.054, h=0.112, color=(0.80, 0.70, 0.62)):
    """Pale rings where a round glass catches the light: lip, foot and one long streak."""
    circle = lambda z, q: [(q * math.cos(a), q * math.sin(a), z) for a in np.linspace(0, 2 * math.pi, 33)[:-1]]
    m = mat("glass-line", color, 0.4, emit=color, emit_strength=.10)
    out = [tube("glass-lip", circle(h, r), .0011, m, 5, cyclic=True, res=2), tube("glass-foot", circle(.004, r), .0011, m, 5, cyclic=True, res=2)]
    for a in (188, 300):
        x, y = r * math.cos(math.radians(a)), r * math.sin(math.radians(a))
        out.append(tube("glass-streak", [(x, y, .01), (x, y, h - .004)], .0008, m, 5, False))
    return out


def glass_jar(r, h):
    """A clear straight-sided glass, open at the top, with its bright rims."""
    g = lathe("clear-glass", [(0, .001), (r, .001), (r, h), (r - .003, h), (r - .003, .005), (0, .005)], (0, 0, 0),
              mat("jar-glass", (0.8, 0.82, 0.88), 0.06, alpha=0.10, fx="glass", double=True, rim=.75, rimtint="#a8927f"), 40)
    g.visible_shadow = g.visible_diffuse = False
    return [tag(g, light="none", fx="glass"), *glass_lines(r, h)]


# -- lights ---------------------------------------------------------------------------------------------------


@tex.cached
def shaft(color, power, top=0.30, size=256, seed=9):
    """A beam widening downward through steam: bright at the lamp, gone at the foot (alpha, `power` at most). `top` is its first width."""
    u = np.abs(np.linspace(-1, 1, size))[None]; v = np.linspace(0, 1, size)[:, None]
    half = top + (1 - top) * v
    a = np.exp(-(u / (half * .62)) ** 2.6) * (1 - v) ** 1.25 * np.clip(v / .02, 0, 1)
    a *= .62 + .76 * tex.fbm(size, size, 4, 5, 4, seed)
    return np.dstack([np.ones((size, size, 1)) * color, np.clip(a, 0, 1) * power])


def light_shaft(w, h, at, color=WARM, power=0.2, top=0.30):
    """The beam of a downlight seen in steam, on an upright sheet that faces -Y; `at` is the lamp. `w` is the width at its foot."""
    m = mat(f"shaft-{color}-{power}", (1, 1, 1), 1.0, image=shaft(color, power, top), alpha_image=True)
    o = mesh_obj("light-shaft", [(-w / 2, 0, -h), (w / 2, 0, -h), (w / 2, 0, 0), (-w / 2, 0, 0)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return move(tag(o, light="none"), at)


@tex.cached
def scallop(w, h, off, color, power, spread=50, size=320, seed=5):
    """What a shaded lamp `off` metres from a wall throws on it below its mouth: an arch of light that opens as it falls (alpha)."""
    x = np.linspace(-w / 2, w / 2, size)[None]; z = np.linspace(.001, h, size)[:, None]
    out = np.degrees(np.arctan2(np.sqrt(x * x + off * off), z))
    k = np.clip((spread + 16 - out) / 32, 0, 1); k = k * k * (3 - 2 * k)
    k *= (off / np.sqrt(x * x + off * off + z * z)) ** 1.25 * np.clip((h - z) / (h * .8), 0, 1) ** 1.2
    k *= np.clip((w / 2 - np.abs(x)) / (w * .16), 0, 1) * (.90 + .20 * tex.fbm(size, size, 30, 5, 4, seed))
    return np.dstack([np.ones((size, size, 1)) * color, np.clip(k / k.max(), 0, 1) * power])


def wall_light(w, h, at, off, color, power, spread=50):
    """`scallop` as a sheet on a wall that faces -Y; `at` is the lamp's mouth, on the wall."""
    m = mat(f"scallop-{color}-{power}", (1, 1, 1), 1.0, image=scallop(w, h, off, color, power, spread), alpha_image=True)
    o = mesh_obj("wall-light", [(-w / 2, 0, -h), (w / 2, 0, -h), (w / 2, 0, 0), (-w / 2, 0, 0)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return move(tag(o, light="none"), at)


@tex.cached
def damp_shine(color, power, size=256, seed=3):
    """Light lying on damp concrete: a tall soft pool, broken into level slivers (alpha, `power` at most)."""
    y, x = np.mgrid[-1:1:size * 1j, -1:1:size * 1j]
    a = np.exp(-(np.abs(x) / .42) ** 2 - (np.abs(y) / .50) ** 2)
    a *= .55 + .9 * tex.noise(size, size, 46, 7, seed) * tex.noise(size, size, 21, 4, seed + 1) + .25 * tex.noise(size, size, 90, 30, seed + 2)
    return np.dstack([np.ones((size, size, 1)) * color, np.clip(a, 0, 1) * power])


@tex.cached
def soft_patch(color, power, edge=(.35, .35, .35, .35), broken=0.0, size=192, seed=3, lean=0.0):
    """A patch of light (or shade) with soft sides: `edge` = the share of it that fades in at the left, right, top and bottom;
    `broken` breaks it into level slivers (alpha, `power` at most)."""
    x = np.linspace(0, 1, size)[None]; y = np.linspace(0, 1, size)[:, None]
    s = lambda t: np.clip(t, 0, 1) ** 2 * (3 - 2 * np.clip(t, 0, 1))
    l, r, t, b = (max(e, .004) for e in edge)
    a = s(x / l) * s((1 - x) / r) * s(y / t) * s((1 - y) / b)
    a = a * (1 - broken + broken * np.clip(1.9 * tex.noise(size, size, 34, 5, seed) * tex.noise(size, size, 15, 3, seed + 1) + .5 * tex.noise(size, size, 70, 20, seed + 2), 0, 1.3))
    return np.dstack([np.ones((size, size, 1)) * color, np.clip(a, 0, 1) * power])


def patch(eye, corners, color, power, edge=(.35, .35, .35, .35), broken=0.0, seed=3, **plane):
    """`soft_patch` laid on a plane (z=.003, y=1.79 ...) where the painting shows it: corners in its pixels, from the
    lower left round to the upper left (or a rectangle x0, y0, x1, y1)."""
    if len(corners) == 4 and not hasattr(corners[0], "__len__"):
        x0, y0, x1, y1 = corners; corners = ((x0, y1), (x1, y1), (x1, y0), (x0, y0))
    n = 8
    q = np.array(corners, float)
    P = [eye.on(*((q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[3] * (1 - u) + q[2] * u) * v), **plane) for v in np.linspace(0, 1, n + 1) for u in np.linspace(0, 1, n + 1)]
    f = [(k, k + 1, k + n + 2, k + n + 1) for j in range(n) for i in range(n) for k in [j * (n + 1) + i]]
    m = mat(f"patch-{color}-{power}-{edge}-{broken}-{seed}", (1, 1, 1), 1.0, image=soft_patch(color, power, edge, broken, 192, seed), alpha_image=True, double=True)
    o = mesh_obj("light-patch", P, f, m, [(u, v) for v in np.linspace(0, 1, n + 1) for u in np.linspace(0, 1, n + 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


@tex.cached
def mist(tones, dark, pale, color, seed=5, size=640):
    """Steam drawn as the painter saw it: `tones` is a coarse grid of how light it is (0..255), top row first; it is broken into
    curling wisps with dark gaps between. Alpha runs from nothing at `dark` to whole at `pale`."""
    from scipy.ndimage import map_coordinates, zoom
    t = np.pad((np.array(tones, float) - dark) / (pale - dark), 1)
    h, w = int(size * t.shape[0] / t.shape[1]), size
    n = max(h, w)
    sway = [(tex.fbm(n, n, 3, 3, 4, seed + k)[:h, :w] - .5) * n * .16 for k in (0, 1)]
    y, x = np.mgrid[0:h, 0:w]
    wisp = map_coordinates(tex.fbm(n, n, 7, 5, 5, seed + 2), [(y + sway[0]) % n, (x + sway[1]) % n], order=1, mode="wrap")
    wisp = (wisp - wisp.mean()) / wisp.std()
    curl = map_coordinates(tex.fbm(n, n, 18, 12, 4, seed + 3), [(y + sway[0] * 1.6) % n, (x + sway[1] * 1.6) % n], order=1, mode="wrap")
    wisp = .75 * wisp + .5 * (curl - curl.mean()) / curl.std()
    a = map_coordinates(t, [(y + sway[0] * .25) / h * (t.shape[0] - 1), (x + sway[1] * .25) / w * (t.shape[1] - 1)], order=3, mode="nearest", prefilter=False)
    return np.dstack([np.ones((h, w, 1)) * color, np.clip(a * (1 + .42 * wisp) + .012 * wisp, 0, 1)])


@tex.cached
def bead_strokes(w, h, trails, loose, color, seed=8, scale=2.6):
    """Rain resting on a pane, w by h of the painter's pixels: round beads strung down crooked trails, others scattered (alpha)."""
    r = np.random.default_rng(seed)
    W, H = int(w * scale), int(h * scale)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)

    def bead(x, y, q, k):
        d.ellipse(((x - q) * scale, (y - q) * scale, (x + q) * scale, (y + q * 1.25) * scale), fill=int(255 * k))
    for _ in range(trails):
        x, y, end = r.random() * w, r.random() * h * .4, h * (.6 + .5 * r.random())
        way, k = 0.0, .35 + .5 * r.random()
        while y < end:
            bead(x, y, .35 + .55 * r.random() ** 2, k * (.5 + .5 * r.random()))
            if r.random() < .12:                             # a short wet run between two beads
                d.line((x * scale, y * scale, x * scale, (y + 8 + 12 * r.random()) * scale), fill=int(70 * k), width=max(1, int(scale * .4)))
            way = way * .8 + r.normal() * .12; x += way; y += 2.2 + 7 * r.random() ** 1.5
    for _ in range(loose):
        bead(r.random() * w, r.random() * h, .30 + .60 * r.random() ** 3, .22 + .6 * r.random() ** 2)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(scale * .16)), float)[..., None] / 255
    return np.dstack([np.ones((H, W, 1)) * color, a])


def beads(eye, rect, trails=26, loose=1500, color=(.66, .65, .74), seed=8, **plane):
    """`bead_strokes` on the pane the painting shows in `rect`."""
    x0, y0, x1, y1 = rect
    m = mat(f"glass-beads-{seed}", (1, 1, 1), 1.0, image=bead_strokes(x1 - x0, y1 - y0, trails, loose, color, seed), alpha_image=True, double=True)
    o = mesh_obj("glass-beads", [eye.on(*q, **plane) for q in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


@tex.cached
def vein_strokes(w, h, count, color, seed=6, scale=2.4):
    """The veins of polished stone seen along the floor: long, thin, nearly level lines that wander and fork, over w by h of the painter's pixels (alpha)."""
    r = np.random.default_rng(seed)
    im = Image.new("L", (int(w * scale), int(h * scale)), 0); d = ImageDraw.Draw(im)

    def vein(x, y, way, left, k):
        while left > 0 and 0 < y < h:
            step = 3 + 6 * r.random(); a = way + r.normal() * .28
            u, v = x + step * math.cos(a), y + step * math.sin(a) * .42 * (.45 + y / h)
            d.line((x * scale, y * scale, u * scale, v * scale), fill=int(255 * k * (.5 + .5 * r.random())), width=1 + int(r.random() * scale * .55 * (.5 + y / h)))
            if r.random() < .06:
                vein(u, v, way + r.choice((-1, 1)) * .8, left * .4, k * .7)
            x, y, left = u, v, left - step
    for _ in range(count):
        vein(r.random() * w, r.random() * h, r.normal() * .25 + (math.pi if r.random() < .5 else 0), 20 + 110 * r.random() ** 1.5, .15 + .55 * r.random() ** 2)
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(scale * .2)), float)[..., None] / 255
    fade = np.clip(np.minimum(np.linspace(0, 1, a.shape[1]), np.linspace(1, 0, a.shape[1])) / .08, 0, 1)[None, :, None]
    return np.dstack([np.ones((*a.shape[:2], 1)) * color, a * fade])


def veins(eye, rect, count, color, seed=6, **plane):
    """`vein_strokes` laid on the stone where the painting shows `rect`."""
    x0, y0, x1, y1 = rect
    m = mat(f"stone-veins-{seed}", (1, 1, 1), 1.0, image=vein_strokes(x1 - x0, y1 - y0, count, color, seed), alpha_image=True, double=True)
    n = 8
    P = [eye.on(x0 + (x1 - x0) * u, y1 + (y0 - y1) * v, **plane) for v in np.linspace(0, 1, n + 1) for u in np.linspace(0, 1, n + 1)]
    o = mesh_obj("stone-veins", P, [(k, k + 1, k + n + 2, k + n + 1) for j in range(n) for i in range(n) for k in [j * (n + 1) + i]], m, [(u, v) for v in np.linspace(0, 1, n + 1) for u in np.linspace(0, 1, n + 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


def drawn_steam(eye, rect, tones, dark, pale, color, seed=5, **plane):
    """`mist` hung on an upright plane (y=...) where the painting shows it. `rect` = its pixels, one grid step beyond the tones."""
    x0, y0, x1, y1 = rect
    m = mat(f"drawn-steam-{seed}", (1, 1, 1), 1.0, image=mist(tones, dark, pale, color, seed), alpha_image=True, double=True)
    o = mesh_obj("drawn-steam", [eye.on(*q, **plane) for q in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none")


def floor_shine(eye, rect, color, power, z=.003):
    """A lamp or a doorway mirrored in a damp floor, where the painting has it (rect in its pixels)."""
    x0, y0, x1, y1 = rect
    p = [eye.at + (d := eye.ray(x, y)) * ((z - eye.at.z) / d.z) for x, y in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))]
    m = mat(f"damp-{color}-{power}", (1, 1, 1), 1.0, image=damp_shine(color, power), alpha_image=True)
    o = mesh_obj("damp-shine", p, [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


def downlight(at, color=WARM, watts=20, angle=80, radius=0.035, glow_strength=4.0, look=None):
    """A recessed ceiling light: a trim ring, a lit disc, and the light it throws."""
    x, y, z = at
    lit = mat(f"downlight-{glow_strength}", (1, 1, 1), 0.5, emit=color, emit_strength=glow_strength, double=True)
    trim = lathe("downlight-trim", [(radius, 0), (radius + .012, 0), (radius + .012, -.004), (radius, -.006), (radius, 0)], at, mat("trim", (0.55, 0.53, 0.52), 0.5), 28)
    disc = lathe("downlight-disc", [(0, 0), (radius, 0)], (x, y, z - .004), lit, 28)
    disc.visible_diffuse = disc.visible_shadow = False
    tag(disc, light="none")
    s = spot("downlight", (x, y, z - .02), look or (x, y, 0), color, watts, angle, 0.8, 0.03)
    return [trim, disc, s]


# -- doors ------------------------------------------------------------------------------------------------------


def door(w=0.82, h=2.04, leaf=(0.20, 0.19, 0.205), trim=(0.16, 0.155, 0.165), handle=1):
    """A closed inside door on a wall that faces -Y; origin at the bottom middle of the opening."""
    lm, tm = mat(f"door-{leaf}", leaf, 0.55), mat(f"door-trim-{trim}", trim, 0.6)
    t = .055
    out = [box("door-leaf", (w, .03, h), (0, -.004, 0), lm, .002, base=True),
           box("door-trim", (t, .035, h + t), (-w / 2 - t / 2, -.0175, 0), tm, .003, base=True),
           box("door-trim", (t, .035, h + t), (w / 2 + t / 2, -.0175, 0), tm, .003, base=True),
           box("door-trim", (w, .035, t), (0, -.0175, h), tm, .003, base=True)]
    for z0, z1 in ((.18, .92), (1.06, h - .16)):   # two sunk panels
        a, b = w / 2 - .12, .010
        out.append(box("door-panel", (2 * a, .008, z1 - z0), (0, -.022, (z0 + z1) / 2), lm, .004))
    x = handle * (w / 2 - .06)
    m = black_metal()
    out += [lathe("handle-rose", [(0, 0), (.025, 0), (.025, .008), (0, .008)], (x, -.019, 1.0), m, 24, rot=(90, 0, 0)),
            tube("handle", [(x, -.025, 1.0), (x, -.062, 1.0), (x - handle * .012, -.066, 1.0), (x - handle * .115, -.066, 1.0)], .009, m, 12, True)]
    return out


def doorway(to, at, turn, w=0.82, h=2.04, leaf=(0.20, 0.19, 0.205), trim=(0.16, 0.155, 0.165), hinge=-1, deep=1.7, wall=0.10, light=5.0, swing=1.75, floor=None,
            paint=(0.36, 0.35, 0.365), inward=True):
    """A door that opens, on a wall that would face -Y before it is turned by `turn` degrees: frame, leaf with panels and lever on
    both faces, and behind it a lit piece of the passage beyond (hidden in the overview), so that an open door shows
    somewhere. `at` = the middle of the threshold; leave a hole of w by h in the wall there. `hinge` -1 left, 1 right as one
    stands before it. Marks the way out `to` and the movable "door-<to>"; returns every object."""
    from kw3d.core import movable, way_out
    lm, tm = mat(f"door-{leaf}", leaf, 0.55), mat(f"door-trim-{trim}", trim, 0.6)
    t, far = .055, wall + deep
    fixed = [box("door-trim", (t, .030, h + t), (s * (w / 2 + t / 2), -.015, 0), tm, .003, base=True) for s in (-1, 1)]
    fixed.append(box("door-trim", (w, .030, t), (0, -.015, h), tm, .003, base=True))
    fixed += [box("door-jamb", (.016, wall, h), (s * (w / 2 + .008), wall / 2, 0), tm, .002, base=True) for s in (-1, 1)] + [box("door-head", (w + .03, wall, .016), (0, wall / 2, h), tm, .002, base=True)]
    fixed.append(box("door-sill", (w, wall + .03, .008), (0, wall / 2, 0), tm, .002, base=True))
    y, b = .030, w / 2 - .115                                 # the leaf stands a little back in its frame
    moving = [box("door-leaf", (w - .008, .036, h - .016), (0, y, .012), lm, .002, base=True)]
    for z0, z1 in ((.18, .92), (1.06, h - .16)):
        for s in (-1, 1):
            moving += [box("door-bead", (2 * b, .007, .012), (0, y + s * .0205, z), lm, .002) for z in (z0, z1)] + [box("door-bead", (.012, .007, z1 - z0), (q * b, y + s * .0205, (z0 + z1) / 2), lm, .002) for q in (-1, 1)]
    x, m = -hinge * (w / 2 - .06), black_metal()
    for s in (-1, 1):
        moving += [lathe("handle-rose", [(0, 0), (.025, 0), (.025, .008), (0, .008)], (x, y + s * .018, 1.0), m, 20, rot=(-s * 90, 0, 0)),
                   tube("handle", [(x, y + s * .024, 1.0), (x, y + s * .060, 1.0), (x + hinge * .012, y + s * .065, 1.0), (x + hinge * .115, y + s * .065, 1.0)], .0085, m, 8, True)]
    # the passage: floor, far wall, two ends, a ceiling, all looking inward
    pm, sk = mat("passage-wall", paint, .95), mat("passage-skirting", (.17, .165, .175), .6)
    fl = floor or mat("passage-floor", (.20, .155, .14), .5)
    X, Z = 1.35, 2.5
    P = lambda *q: [tuple(p) for p in q]
    beyond = [mesh_obj("passage-floor", P((-X, wall, 0), (X, wall, 0), (X, far, 0), (-X, far, 0)), [(0, 1, 2, 3)], fl), mesh_obj("passage-far", P((-X, far, 0), (X, far, 0), (X, far, Z), (-X, far, Z)), [(0, 1, 2, 3)], pm),
              mesh_obj("passage-left", P((-X, wall, 0), (-X, far, 0), (-X, far, Z), (-X, wall, Z)), [(0, 1, 2, 3)], pm), mesh_obj("passage-right", P((X, far, 0), (X, wall, 0), (X, wall, Z), (X, far, Z)), [(0, 1, 2, 3)], pm),
              mesh_obj("passage-ceiling", P((-X, wall, Z), (-X, far, Z), (X, far, Z), (X, wall, Z)), [(0, 1, 2, 3)], pm), box("passage-skirting", (2 * X, .014, .10), (0, far - .007, 0), sk, .003, base=True)]
    for a, c, z0, z1 in ((-X, -w / 2, 0, Z), (w / 2, X, 0, Z), (-w / 2, w / 2, h, Z)):          # its near wall, seen through the open door in a mirror or by a free camera
        beyond.append(mesh_obj("passage-near", P((c, wall + .001, z0), (a, wall + .001, z0), (a, wall + .001, z1), (c, wall + .001, z1)), [(0, 1, 2, 3)], pm))
    tag(beyond, part="vista", texel=.35)
    tag(fixed + moving, texel=.6)
    lamp = area(f"passage-{to}", (0, wall + deep * .5, Z - .05), (0, wall + deep * .55, 0), WARM, light, (1.4, .5))
    lamp["nolight"] = 1
    everything = fixed + moving + beyond
    move(everything + [lamp], at, turn)
    a = math.radians(turn); c, s = math.cos(a), math.sin(a)
    world = lambda px, py, pz=0.0: (at[0] + px * c - py * s, at[1] + px * s + py * c, at[2] + pz)
    movable(moving, f"door-{to}", "hinge", world(hinge * w / 2, y - .018 if inward else y + .018), swing * hinge * (1 if inward else -1))
    way_out(to, world(0, 0), world(0, -1)[:2], f"door-{to}")
    return everything


def floor_lamp(at, h=1.52, watts=16, shade=(.16, .20, .24), color=WARM, name="lamp-floor"):
    """A slim standing lamp with a linen drum shade, for the half of a room the painter had behind him. `shade` = radius at
    the top, at the foot, height. It lights the floor and a soft patch of wall and ceiling round it."""
    m, (r0, r1, d) = black_metal(), shade
    out = [lathe("floor-lamp-foot", [(0, 0), (.13, 0), (.13, .014), (.12, .020), (.012, .026), (0, .026)], (0, 0, 0), m, 36), tube("floor-lamp-stem", [(0, 0, .02), (0, 0, h - d * .3)], .008, m, 10, smooth_path=False)]
    cloth = mat("lamp-linen", (0, 0, 0), .9, emit=(.80, .60, .43), emit_strength=1.0, double=True)
    drum = lathe("floor-lamp-shade", [(r1, h - d), (r0, h)], (0, 0, 0), cloth, 40)
    core_ = lathe("floor-lamp-bulb", [(0, h - d * .75), (.028, h - d * .62), (.030, h - d * .45), (0, h - d * .3)], (0, 0, 0), mat("floor-lamp-bulb", (0, 0, 0), .5, emit=(1, .93, .82), emit_strength=1.2), 14)
    tag([drum, core_], light="none", nolight=1)
    for o in (drum, core_):
        o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    low = spot(name, (0, 0, h - d * .5), (0, 0, 0), color, watts, 118, .5, .06)
    up = spot(f"{name}-up", (0, 0, h - d * .5), (0, 0, 9), color, watts * .45, 120, .7, .06); up["nolight"] = 1
    move(out + [drum, core_, low, up], at)
    return out + [drum, core_]


def toilet(m=None):
    """Close-coupled toilet with its back to a wall at y=0, facing -Y."""
    m = m or mat("china-dark", (0.24, 0.235, 0.25), 0.25)
    pan = [ring(.22, .40, 0, 3, at=(0, -.30)), ring(.22, .42, .04, 3, at=(0, -.30)), ring(.24, .46, .20, 2.8, at=(0, -.31)), ring(.35, .54, .36, 2.6, at=(0, -.33)),
           ring(.37, .56, .395, 2.6, at=(0, -.33))]
    lid = [ring(.375, .50, 0, 2.6, at=(0, -.35)), ring(.385, .51, .006, 2.6, at=(0, -.35)), ring(.385, .51, .026, 2.6, at=(0, -.35)), ring(.36, .485, .034, 2.6, at=(0, -.35))]
    return [loft("toilet-pan", pan, m, True, True), move(loft("toilet-lid", lid, m, True, True), (0, 0, .398)),
            box("cistern", (.38, .17, .40), (0, -.088, .38), m, .02, 4, base=True), box("cistern-lid", (.40, .185, .03), (0, -.094, .78), m, .01, 3, base=True),
            box("flush", (.05, .03, .006), (0, -.09, .812), black_metal(), .002)]


def picture_mirror(w=1.2, h=0.8):
    """A framed wall mirror on a wall that faces -Y, for corners the painter never saw: a smooth dark
    sheet that takes its picture from the room's reflections. Origin at its middle."""
    m = mat("mirror-plain", (0.55, 0.56, 0.62), 0.06, 1.0)
    return [box("mirror-edge", (w + .02, .025, h + .02), (0, -.0125, 0), satin(), .004), box("mirror-face", (w, .004, h), (0, -.027, 0), m)]


# -- cloth on rails ----------------------------------------------------------------------------------------------


def hung_towel(w=0.42, front=0.80, back=0.62, r=0.016, material=None, seed=1, folds=3.0, bands=0, thick=0.010, wave=0.018):
    """A towel over a rail that runs along X at the origin, front side toward -Y."""
    m = material or mat("towel", (1, 1, 1), 1.0, image=tex.linen((0.42, 0.40, 0.42), 61, amount=0.10, weave=0.12), double=True)
    rr = r + thick / 2 + .003
    L = front + back + math.pi * rr
    rnd = np.random.default_rng(seed); ph = rnd.random(6) * 6.28

    def fn(u, v):
        s = v * L
        if s < front:
            y, z, drop = -rr, s - front, (front - s) / front
        elif s < front + math.pi * rr:
            a = (s - front) / rr; y, z, drop = -math.cos(a) * rr, math.sin(a) * rr, 0
        else:
            z = -(s - front - math.pi * rr); y, drop = rr, -z / back
        side = -1 if s < front + math.pi * rr / 2 else 1
        k = min(1, drop * 2.2)
        push = math.sin(u * folds * 6.28 + ph[0]) * wave + math.sin(u * folds * 2.3 * 6.28 + ph[1] + drop) * wave * .4 + math.sin(drop * 5 + ph[2] + u * 3) * .004
        y += side * abs(push) * k + (push * .5 * k if side < 0 else 0)
        x = (u - .5) * w * (1 - .035 * math.sin(min(1, drop * 1.3) * 3.14)) + math.sin(drop * 4 + ph[3]) * .004
        if bands and side < 0:
            for b in range(bands):
                y -= .0062 * math.exp(-(((front + z) - (.155 + b * .0165)) / .0042) ** 2)
        return (x, y, z + math.sin(u * 5 + ph[4]) * .004 * k)
    o = grid("towel", 36, 300 if bands else 90, fn, m, (w * 2.2, L * 2.2))
    if bands:                                   # the woven border: grooves a little darker than the pile
        dark = mat("towel-groove", (0.40, 0.37, 0.36), 1.0, double=True)
        o.data.materials.append(dark)
        nx, ny = 36, 300
        for j in range(ny):
            s = (j + .5) / ny * L
            if any(abs(s - (.163 + b * .0165)) < .0026 for b in range(bands + 1)):
                for i in range(nx):
                    o.data.polygons[j * nx + i].material_index = 1
    modify(o, "SOLIDIFY", thickness=thick, offset=0)
    return to_mesh(o)


# -- the garage -----------------------------------------------------------------------------------------------------


def plate(name, points, thick, material=None, bevel=0.001):
    """A flat shape cut from sheet: points [(x, z), ...] in the XZ plane, `thick` toward -Y, back at y 0."""
    n = len(points)
    v = [(x, y, z) for y in (0, -thick) for x, z in points]
    f = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
    o = mesh_obj(name, v, f, material)
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    if bevel:
        modify(o, "BEVEL", width=bevel, segments=1, limit_method="ANGLE"); o = to_mesh(o)
    return o


def steel():
    return mat("tool-steel", (0.70, 0.68, 0.69), 0.35)


def polished(name, points, thick, m=None, lean=-1):
    """A steel shape the way a painter shows it: dark body, a paler face inside its outline, and one bright
    line down the side the light comes from (lean -1 left, 1 right)."""
    p = np.array(points, float)
    mid = (p.min(0) + p.max(0)) / 2
    w = np.ptp(p[:, 0])
    face = mid + (p - mid) * (.70, .96) + (lean * w * .05, 0)
    o = [plate(name, points, thick, m or mat("tool-shade", (0.25, 0.245, 0.26), 0.4)), move(plate(name + "-face", [tuple(q) for q in face], .0012, m or steel(), 0), (0, -thick, 0))]
    z0, z1 = p[:, 1].min(), p[:, 1].max()
    if z1 - z0 > 5 * w:
        x = mid[0] + lean * w * .20
        o.append(move(plate(name + "-gleam", [(x - w * .09, z0 + w), (x + w * .09, z0 + w), (x + w * .09, z1 - w), (x - w * .09, z1 - w)], .0008, mat("tool-gleam", (0.86, 0.84, 0.84), 0.3), 0), (0, -thick - .0013, 0)))
    return o


def spanner(L=0.46, m=None, grip=None, ring_up=True):
    """A combination spanner hanging by its ring: ring end at the top, open jaws below. Top at z 0."""
    w = .022 + L * .036
    a = np.linspace(math.radians(-52), math.radians(232), 18)
    jaw = [(w * 1.02 * math.cos(t), w * 1.02 * math.sin(t)) for t in a]
    jaw += [(-w * .36, -w * .55), (-w * .40, w * .10), (-w * .16, w * .34), (w * .16, w * .34), (w * .40, w * .10), (w * .36, -w * .55)]
    r = w * .74
    s0, s1 = w * .44, w * .56
    o = polished("spanner-shaft", [(-s1, -L + w * 1.8), (s1, -L + w * 1.8), (s0, -r * 1.7), (-s0, -r * 1.7)], .007, grip)
    o += [plate("spanner-jaw", [(x, z - L + w) for x, z in jaw], .009, m or steel()), *catch_arc(w * .86, (0, -.0095, -L + w), 100, 215)]
    ring = lathe("spanner-ring", [(r * .56, 0), (r * .56, .011), (r, .011), (r, 0), (r * .56, 0)], (0, 0, -r), m or steel(), 16, 30, rot=(90, 0, 0))
    o += [ring, *catch_arc(r * .80, (0, -.0115, -r), 80, 230)]
    if not ring_up:
        for p in o:
            p.data.transform(p.matrix_basis); p.matrix_basis.identity()
            p.data.transform(Matrix.Translation((0, 0, -L)) @ Matrix.Rotation(math.pi, 4, "Y"))
    return o


def catch_arc(r, at, a0, a1, width=.0022):
    """A bright line round the lit side of a steel ring or jaw that faces -Y (degrees, 180 is left)."""
    t = [math.radians(a0 + (a1 - a0) * k / 10) for k in range(11)]
    pts = [(at[0] + (r + width) * math.cos(q), at[2] + (r + width) * math.sin(q)) for q in t] + [(at[0] + (r - width) * math.cos(q), at[2] + (r - width) * math.sin(q)) for q in t[::-1]]
    return [move(plate("tool-gleam", pts, .0008, mat("tool-gleam", (0.86, 0.84, 0.84), 0.3), 0), (0, at[1], 0))]


def pliers(L=0.38, grip=(0.10, 0.095, 0.10), nose=0.5, open_=0.055):
    """Pliers hung nose up: two jaws, a pivot and two bowed dipped handles. Top at z 0."""
    m, g = steel(), mat("grip" + str(grip), grip, 0.7)
    j = L * .36
    o = []
    for s in (-1, 1):
        o.append(plate("pliers-jaw", [(s * .003, 0), (s * .012, -.002), (s * (.018 + .014 * nose), -j * .45), (s * .034, -j * .72), (s * .024, -j), (-s * .016, -j), (s * .005, -j * .7), (s * .003, -j * .35)][::s], .011, m))
        o.append(tube("pliers-handle", [(-s * .008, -.008, -j * .95), (s * .022, -.008, -j * 1.2), (s * (.026 + open_ * .5), -.008, -L * .62), (s * (.024 + open_ * .55), -.008, -L * .85), (s * open_ * .5, -.008, -L)], .0105, g, 8))
        o.append(tube("pliers-gleam", [(s * (.026 + open_ * .5) - .005, -.0185, -L * .55), (s * (.025 + open_ * .56) - .005, -.0185, -L * .80)], .0018, mat("grip-gleam" + str(grip), tuple(min(1, v * 1.9 + .06) for v in grip), 0.5), 4))
    o += catch_arc(.020, (-.006, -.0115, -j * .72), 100, 220, .003)
    o.append(lathe("pliers-pivot", [(0, .016), (.009, .016), (.009, 0)], (0, 0, -j * .84), mat("tool-shade", (0.25, 0.245, 0.26), 0.4), 12, 40, rot=(90, 0, 0)))
    return o


def screwdriver(L=0.30, r=0.013, grip=(0.27, 0.13, 0.10), down=True):
    """Fluted handle and a thin blade, hung handle up. Top at z 0."""
    h = L * .42
    o = [lathe("driver-grip", [(0, 0), (r * .8, -.002), (r, -.012), (r * .82, -h * .5), (r, -h * .85), (r * .55, -h), (0, -h)][::-1], (0, -r, 0), mat("grip" + str(grip), grip, 0.55), 10, 40),
         tube("driver-blade", [(0, -r, -h), (0, -r, -L)], .0048, steel(), 6),
         tube("driver-gleam", [(-r * .4, -r * 1.95, -.02), (-r * .4, -r * 1.85, -h * .9)], .0016, mat("grip-gleam" + str(grip), tuple(min(1, v * 1.9 + .06) for v in grip), 0.5), 4)]
    return o


def ratchet(L=0.37):
    """A socket handle: round head, slim bar, knurled grip."""
    m = steel()
    return [lathe("ratchet-head", [(0, .022), (.018, .022), (.021, .016), (.021, 0)], (0, 0, -.022), m, 18, 40, rot=(90, 0, 0)),
            tube("ratchet-bar", [(0, -.012, -.04), (0, -.012, -L)], .0062, m, 8), tube("ratchet-grip", [(0, -.012, -L * .52), (0, -.012, -L * .75)], .0095, m, 10)]


def flat_bar(L=0.35, w=0.024, m=None, hole=True, tip=0.4):
    """Files, chisels, rules and blades: a flat bar with a hanging hole and a narrower end."""
    o = polished("bar", [(-w / 2, 0), (w / 2, 0), (w / 2, -L * .8), (w * tip / 2, -L), (-w * tip / 2, -L), (-w / 2, -L * .8)], .006, m)
    if hole:
        o.append(plate("bar-hole", [(w * .22 * math.cos(t), -.018 + w * .22 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 10, endpoint=False)], .0082, black_metal(), 0))
    return o


@tex.cached
def _peg_dots(w, h, pitch, face, hole):
    """The pegboard's face: painted board with a dot at every hole."""
    k = 512
    im = Image.new("RGB", (int(w * k), int(h * k)), tuple(int(c * 255) for c in face))
    d = ImageDraw.Draw(im)
    for j in range(int(h / pitch)):
        for i in range(int(w / pitch)):
            x, y = ((i + .7) * pitch) * k, ((j + .7) * pitch) * k
            d.ellipse((x - 4.2, y - 4.2, x + 4.2, y + 4.2), fill=tuple(int(c * 255) for c in hole))
            d.arc((x - 4.6, y - 4.6, x + 4.6, y + 4.6), 20, 160, fill=tuple(int(c * 360) for c in face))
    return im


def pegboard(w=2.92, h=1.094, pitch=0.052):
    """Dark perforated board in a thin black frame: back at y 0, bottom left corner at the origin."""
    face = mat("pegboard", (1, 1, 1), 0.75, image=_peg_dots(w, h, pitch, (0.175, 0.173, 0.182), (0.03, 0.03, 0.035)))
    f = .022
    board = mesh_obj("pegboard", [(0, -.022, 0), (w, -.022, 0), (w, -.022, h), (0, -.022, h)], [(0, 1, 2, 3)], face, [(0, 0), (1, 0), (1, 1), (0, 1)])
    m = mat("peg-frame", (0.085, 0.082, 0.090), 0.5)
    return [board] + [box("peg-frame", s, at, m, .002) for s, at in (((w, .034, f), (w / 2, -.017, f / 2)), ((w, .034, f), (w / 2, -.017, h - f / 2)), ((f, .034, h), (f / 2, -.017, h / 2)), ((f, .034, h), (w - f / 2, -.017, h / 2)))]


def workbench(L=2.52, d=0.75, h=0.87, cabinet=(0.13, 0.97)):
    """A long timber top on a dark steel frame with a bank of five drawers. Back along x at y 0, top at
    height h, standing toward -Y; `cabinet` is where the drawers run along x."""
    top = mat("bench-top", (1, 1, 1), 0.5, image=tex.plaster((0.405, 0.348, 0.312), 21, 0.18))
    m, dark = mat("bench-steel", (0.235, 0.235, 0.246), 0.5, 0.1), mat("bench-inside", (0.10, 0.098, 0.11), 0.8)
    o = [box("bench-top", (L, d, .042), (L / 2, -d / 2, h - .021), top, .004)]
    a, b = cabinet
    z1, leg = h - .042, .055
    for x in (a + leg / 2, b - leg / 2):
        for y in (-d + .03 + leg / 2, -.03 - leg / 2):
            o.append(box("bench-leg", (leg, leg, z1), (x, y, z1 / 2), m, .003, base=False))
    for x in (.03 + leg / 2, L - .03 - leg / 2):
        o.append(box("bench-leg", (leg, leg, z1), (x, -.03 - leg / 2, z1 / 2), m, .003))
    o.append(box("bench-leg", (leg, leg, z1), (L - .03 - leg / 2, -d + .03 + leg / 2, z1 / 2), m, .003))
    o.append(box("cabinet", (b - a - .02, d - .10, z1 - .16), ((a + b) / 2, -d / 2, .15 + (z1 - .16) / 2), dark))
    o.append(box("bench-rail", (L - .1, .03, .07), (L / 2, -d + .07, z1 - .035), m, .003))
    o.append(box("bench-back", (L - .1, .012, z1 - .25), (L / 2, -.05, .25 + (z1 - .25) / 2), dark))
    y = -d + .038
    gaps = np.array([.125, .115, .155, .125, .225]); gaps = gaps / gaps.sum() * (z1 - .055 - .17)
    z = z1 - .045
    for g in gaps:
        o.append(box("drawer", (b - a - 2 * leg - .004, .02, g - .006), ((a + b) / 2, y, z - g / 2), m, .003))
        o.extend(catch_light([(a + leg + .006, y - .0108, z - .005), (b - leg - .006, y - .0108, z - .005)], .003, (0.46, 0.45, 0.46)))
        z -= g
    o.append(box("bench-foot-rail", (b - a - 2 * leg, .02, .05), ((a + b) / 2, y, z - .028), m, .003))
    return o


def tool_cart(w=0.40, d=0.42, h=0.53):
    """A small roller cabinet with two deep drawers. Front toward -Y, back at y 0."""
    m, dark = mat("cart", (0.165, 0.165, 0.182), 0.45, 0.1), mat("bench-inside", (0.10, 0.098, 0.11), 0.8)
    o = [box("cart-body", (w, d, h - .02), (w / 2, -d / 2, h / 2 + .01), m, .012)]
    for z0, z1 in ((.30, .47), (.07, .28)):
        o.append(box("cart-drawer", (w - .05, .014, z1 - z0), (w / 2, -d - .004, (z0 + z1) / 2), m, .004))
        o.append(box("cart-pull", (w - .12, .010, .032), (w / 2, -d - .010, z1 - .035), dark, .002))
    return o


def lidded_bin(w=0.36, d=0.30, h=0.53):
    """A plastic bin with a hinged lid and a pull plate. Front toward -Y."""
    m = mat("bin", (0.17, 0.17, 0.182), 0.6)
    return [loft("bin", [rounded(w * .86, d * .86, 0, .03), rounded(w, d, h - .05, .035)], m), loft("bin-lid", [rounded(w * 1.05, d * 1.06, h - .05, .04), rounded(w * 1.05, d * 1.06, h - .025, .04), rounded(w * .92, d * .92, h, .04)], m),
            box("bin-pull", (w * .55, .012, .075), (0, -d / 2 - .002, h - .14), mat("bin-dark", (0.10, 0.10, 0.11), 0.6), .004)]


def carton(w=0.45, d=0.42, h=0.38, seed=1):
    """An archive box: brown board, a lid that overhangs, a dark hand slot on each side. Sits on z 0."""
    m = mat(f"carton{seed}", (1, 1, 1), 0.9, image=tex.plaster((0.375, 0.336, 0.310), 30 + seed, 0.07))
    slot = mat("carton-slot", (0.05, 0.043, 0.045), 0.9)
    lid = h * .20
    o = [box("carton", (w - .012, d - .012, h - .01), (0, 0, (h - .01) / 2), m, .002), box("carton-lid", (w, d, lid), (0, 0, h - lid / 2), m, .003)]
    for s in (-1, 1):
        o.append(box("carton-slot", (w * .25, .004, .032), (0, s * (d / 2 - .005), h - lid - .032), slot, .001))
        o.append(box("carton-slot", (.004, d * .25, .032), (s * (w / 2 - .005), 0, h - lid - .032), slot, .001))
    return o


@tex.cached
def trowelled(color, size=2048, seed=7):
    """Old garage concrete: fine grit, short trowel strokes, a few stains and hairlines; nothing broad."""
    t = tex.fbm(size, size, 6, 6, 7, seed, .72) * .42 + tex.strokes(size, size, 7000, 60, 5, seed, .15, .5) * .36 + tex.fbm(size, size, 60, 14, 4, seed + 2) * .22
    a = tex.tint(color, np.clip((t - .5) * 1.7 + .5, 0, 1), .34)
    pits = np.clip(tex.noise(size, size, 340, 340, seed + 4) * 1.2 + tex.noise(size, size, 40, 40, seed + 5) * .5 - 1.38, 0, 1) * 1.6
    glint = np.clip(tex.noise(size, size, 420, 300, seed + 6) - .93, 0, 1) * 2.2
    return np.clip(a * (1 - pits[..., None]) + glint[..., None] * .35, 0, 1)


@tex.cached
def _slats(color):
    """One curved shutter slat, drawn: pale belly, soft turn, a dark line where it tucks under the next."""
    t = np.linspace(0, 1, 128)[:, None]                 # down the slat
    tone = np.interp(t, [0, .05, .12, .30, .55, .80, .90, 1], [.50, .58, .88, 1.08, 1.02, .88, .74, .50])
    brush = tex.fbm(128, 1024, 5, 3, 4, 17)
    return (tone * (.93 + .14 * brush))[..., None] * np.array(color)


def roller_door(x0, x1, z0, z1, pitch=0.096, box_=(0.24, 0.12)):
    """A shutter pulled part way down, seen from inside: slats from z1 to z0, side channels to
    the floor, the housing it rolls into. Its face is at y 0, looking toward -Y."""
    m, roll = mat("shutter", (0.355, 0.348, 0.365), 0.5), mat("shutter-roll", (0.27, 0.265, 0.28), 0.5)
    rail = mat("shutter-rail", (0.32, 0.31, 0.345), 0.5)
    slats = mat("slats", (1, 1, 1), 0.5, image=_slats((0.385, 0.375, 0.395)))
    n = (z1 - z0) / pitch
    o = [mesh_obj("shutter", [(x0, 0, z0), (x1, 0, z0), (x1, 0, z1), (x0, 0, z1)], [(0, 1, 2, 3)], slats, [(0, 0), ((x1 - x0) / 1.5, 0), ((x1 - x0) / 1.5, n), (0, n)]),
         box("shutter-foot", (x1 - x0, .035, .04), ((x0 + x1) / 2, -.008, z0 + .02), rail, .005),
         *catch_light([(x0, -.026, z0 + .004), (x1, -.026, z0 + .004)], .005, (0.56, 0.54, 0.62))]
    for s, x in ((-1, x0), (1, x1)):
        o.append(box("shutter-rail", (.085, .06, z1), (x + s * .036, -.012, z1 / 2), rail, .004))
        o.extend(catch_light([(x - s * .008, -.043, .02), (x - s * .008, -.043, z0)], .006, (0.50, 0.48, 0.60)))
    hz, hx0, hx1 = z1, x0 - .235, x1 + .105
    h = box_[0] + .07
    skin = [(0, hz - .005), (-box_[1] * .85, hz - .005), (-box_[1], hz + .035), (-box_[1], hz + h * .42), (-box_[1] * .93, hz + h * .46), (-box_[1] * .93, hz + h - .03), (-box_[1] * .80, hz + h), (0, hz + h)]
    n = len(skin)
    v = [(x, y, zz) for x in (hx0, hx1) for y, zz in skin]
    hood = mesh_obj("shutter-box", v, [(i, i + 1, i + 1 + n, i + n) for i in range(n - 1)], m)
    bm = bmesh.new(); bm.from_mesh(hood.data)
    for q in bm.faces:
        if q.normal.dot(q.calc_center_median() - Vector(((hx0 + hx1) / 2, 0, hz + h / 2))) < 0 and abs(q.normal.x) < .5:
            q.normal_flip()
    bm.to_mesh(hood.data); bm.free()
    hood.data.materials.append(roll)
    for q in hood.data.polygons:                          # its lower half turns under and falls into shade
        q.material_index = int(q.center.z < hz + h * .42)
    o.append(hood)
    o.extend(catch_light([(hx0, -box_[1] * .97, hz + h * .47), (hx1, -box_[1] * .97, hz + h * .47)], .004, (0.50, 0.48, 0.49)))
    for x in (hx0, hx1):
        o.extend(catch_light([(x, -box_[1] - .012, hz + .01), (x, -box_[1] - .012, hz + h - .01)], .004, (0.50, 0.49, 0.53)))
    for x in (hx0, hx1):
        o.append(box("shutter-cheek", (.022, box_[1] + .02, h + .02), (x, -box_[1] / 2 - .004, hz + h / 2), rail, .008))
    o.append(box("door-sill", (x1 - x0 + .1, .09, .035), ((x0 + x1) / 2, .0, .017), rail, .005))
    return o


def tube_light(L=1.43, w=0.10, watts=40, color=(1.0, 0.93, 0.87)):
    """A ceiling batten with one bright tube, along X; the ceiling is at z 0."""
    shell = mat("batten", (0.55, 0.53, 0.53), 0.5)
    lit = mat("tube-lit", (1.0, 0.95, 0.90), 0.6, emit=(1.0, 0.94, 0.88), emit_strength=2.0)
    o = [box("batten", (L, w, .05), (0, 0, -.025), shell, .006), box("tube", (L - .05, w * .62, .032), (0, 0, -.064), lit, .012)]
    for s in (-1, 1):
        o.append(box("tube-end", (.03, w * .8, .05), (s * (L / 2 - .014), 0, -.058), shell, .005))
    o.append(area("tube-light", (0, 0, -.12), (0, 0, -3), color, watts, (L * .95, .06)))
    return o


# -- what is outside ------------------------------------------------------------------------------------------------


@tex.cached
def houses_night(rect, scale=1.35, soft=0.0, dim=1.0, lamps=()):
    """Two-storey neighbours under a violet sky, as seen through the ensuite window. `lamps` adds blurred
    lights: [(x, y, radius, strength), ...]."""
    s = Sheet(rect, scale)
    s.sky([(-200, (.225, .225, .295)), (60, (.26, .26, .34)), (135, (.215, .215, .285)), (200, (.31, .31, .395)), (280, (.385, .38, .48)), (420, (.21, .205, .23)), (760, (.21, .205, .23))], .36, 5)
    body, low, eave, lip = (.150, .143, .172), (.115, .108, .125), (.098, .094, .115), (.25, .235, .285)

    def far(p):
        p.rect(455, 296, 545, 560, (.185, .182, .222)); p.poly([(450, 298), (500, 290), (548, 298)], (.13, .127, .155))
        p.rect(541, 290, 600, 560, (.232, .215, .255)); p.poly([(534, 291), (552, 281), (606, 291), (606, 297), (534, 297)], (.145, .138, .17))
        p.rect(596, 302, 900, 560, (.205, .192, .232)); p.poly([(590, 302), (640, 289), (710, 299), (710, 306), (590, 306)], (.14, .133, .165))
        p.rect(541, 342, 900, 350, (.33, .315, .38)); p.rect(541, 350, 900, 374, (.255, .24, .29))
        p.rect(470, 374, 900, 560, low)
    s.layer(far, 1.8)

    def near(p):
        p.rect(100, 222, 463, 560, body); p.rect(100, 300, 470, 345, (.18, .172, .21)); p.rect(100, 345, 470, 560, low)
        p.poly([(396, 226), (463, 246), (463, 345), (452, 345), (452, 250), (396, 232)], (.115, .108, .13))
        p.poly([(100, 214), (396, 207), (488, 240), (486, 253), (396, 226), (100, 233)], eave)
        p.poly([(100, 233), (396, 226), (482, 252), (462, 259), (396, 238), (100, 243)], (.215, .182, .185))
        p.line([(100, 213), (396, 206), (488, 239)], lip, 1.6)
        for x, y, X, Y, k in ((352, 352, 470, 355, .23), (352, 384, 462, 387, .20), (462, 392, 540, 395, .23), (470, 412, 900, 415, .20), (352, 420, 470, 423, .18),
                              (352, 356, 366, 384, .20), (396, 356, 420, 384, .17), (436, 356, 460, 384, .20), (478, 378, 510, 404, .19), (548, 378, 590, 406, .20)):
            p.rect(x, y, X, Y, (k, k * .95, k * 1.1))
    s.layer(near, 1.0)

    def lit(p):
        warm, dull, bar = (.36, .262, .215), (.24, .19, .165), (.17, .14, .14)
        for (a, b, c, e), col, n, tr in [((403, 248, 441, 302), warm, 2, .36), ((525, 300, 537, 330), warm, 1, 0), ((555, 302, 577, 328), (.42, .33, .275), 2, 0), ((605, 318, 621, 340), warm, 1, 0),
                                         ((371, 322, 381, 362), dull, 1, 0), ((421, 338, 428, 356), dull, 1, 0), ((640, 310, 660, 338), dull, 2, 0), ((320, 250, 340, 300), dull, 2, .4)]:
            p.rect(a, b, c, e, col)
            if tr:
                y = b + (e - b) * tr
                p.rect(a, b, c, y, tuple(v * .86 for v in col)); p.line([(a, y), (c, y)], bar, 1.6)
                for q in (.3, .72, .85):
                    p.dot(a + (c - a) * q, b + 8, 1.2, (1, .92, .8))
                for q in (.12, .3, .62, .8, .93):
                    p.line([(a + (c - a) * q, y), (a + (c - a) * q, e)], tuple(v * .8 for v in col), 1.5)
            for k in range(1, n):
                p.line([(a + (c - a) * k / n, b), (a + (c - a) * k / n, e)], bar, 2)
            p.line([(a, b), (c, b), (c, e), (a, e), (a, b)], bar, 1.3)
    s.light(lit, 1.0, 12, .35, 1.0)

    def bars(p):
        for pts in ([(422, 248), (422, 302)], [(403, 267), (441, 267)], [(566, 302), (566, 328)]):
            p.line(pts, (.15, .13, .135), 2)
        p.line([(403, 248), (441, 248), (441, 302), (403, 302), (403, 248)], (.13, .115, .125), 1.6)
    s.layer(bars, .6)

    def lit_lamps(p):
        for x, y, q, k in ((381, 409, 4.5, 1), (375, 409, 2.5, .8), (428, 396, 6, .55), (490, 400, 4, .5), (540, 400, 3.5, 1), (541, 391, 2, .8), (566, 415, 3, .75), (602, 441, 4, .5), (488, 356, 4, .5),
                           (500, 340, 2.5, .45), (357, 343, 3, .6), (660, 402, 4, .7), (330, 402, 5, .8), (720, 420, 5, .8)):
            p.dot(x, y, q, (k, k * .72, k * .52), q * 1.35)
    s.light(lit_lamps, 1.1, 9, .9, 1.0)
    s.mirror(428, 560, .85, (9, 1.6), .55, .45)
    fog = tex.fbm(max(s.w, s.h), max(s.w, s.h), 4, 3, 4, 14)[:s.h, :s.w, None]
    m = np.clip((s.yy - 442) / 95, 0, 1)[..., None] ** 1.3 * (.62 + .6 * fog)
    s.a = s.a * (1 - m) + np.array([.48, .45, .50]) * m
    if lamps:
        s.light(lambda p: [p.dot(x, y, q, (k, k * .74, k * .52)) for x, y, q, k in lamps], 3.5, 16, .8, 1.0)
    return s.image(soft) * dim


@tex.cached
def street_night(rect, scale=1.2):
    """The suburban street outside the main bathroom: lamps, a neighbour's lit porch, wet road."""
    s = Sheet(rect, scale)
    s.sky([(-200, (.17, .175, .235)), (0, (.185, .19, .255)), (110, (.215, .218, .29)), (195, (.255, .25, .32)), (260, (.18, .175, .21)), (700, (.10, .10, .125))], .20, 11, 1.6)
    r = np.random.default_rng(3)
    dark = (.115, .113, .14)

    def trees(p):
        for x, y, w in ((815, 196, 40), (850, 184, 34), (890, 188, 40), (985, 186, 14), (960, 196, 40), (1010, 198, 36), (1045, 190, 40), (1092, 186, 22), (1130, 186, 50), (1175, 184, 46), (1215, 190, 40),
                        (1340, 178, 80), (1450, 186, 80), (1580, 176, 90), (760, 190, 60), (700, 184, 60)):
            for _ in range(14):
                p.dot(x + r.normal() * w * .45, y + 18 + r.random() * 26, w * (.18 + .2 * r.random()), dark)
        p.rect(rect[0], 214, rect[2], 330, (.125, .12, .145))
        p.rect(912, 164, 938, 330, (.145, .14, .165)); p.rect(918, 158, 932, 166, (.13, .125, .15))
    s.layer(trees, 1.8)

    def houses(p):
        p.rect(818, 220, 905, 330, (.15, .143, .165)); p.rect(880, 278, 1000, 330, (.14, .133, .15)); p.poly([(870, 282), (900, 276), (1008, 280), (1012, 286), (870, 288)], (.18, .172, .19))
        p.poly([(1072, 222), (1110, 184), (1212, 180), (1252, 222)], (.13, .127, .16))
        p.rect(1080, 220, 1244, 330, (.215, .205, .265)); p.rect(1072, 270, 1250, 276, (.12, .115, .135)); p.rect(1078, 276, 1246, 330, (.185, .165, .175))
        for x in (1086, 1122, 1200, 1238):
            p.rect(x, 276, x + 3, 330, (.12, .112, .125))
        p.poly([(1330, 232), (1380, 190), (1520, 188), (1570, 232)], (.13, .127, .16)); p.rect(1340, 230, 1560, 330, (.19, .18, .225))
        p.rect(918, 176, 928, 212, (.26, .225, .215))
    s.layer(houses, 1.3)

    def lit(p):
        for a, b, c, e, k in ((1100, 229, 1115, 244, .85), (1206, 227, 1220, 242, .75), (838, 228, 858, 248, .55), (842, 182, 853, 194, .40), (1138, 280, 1150, 303, .95), (1153, 280, 1165, 303, .95),
                              (1168, 280, 1180, 303, 1), (1183, 280, 1191, 303, .8), (846, 280, 858, 312, .35), (1400, 240, 1420, 262, .7), (1480, 280, 1530, 306, .8)):
            p.rect(a, b, c, e, (k * .74, k * .58, k * .46))
            p.line([((a + c) / 2, b), ((a + c) / 2, e)], (.25, .2, .18), 1)
        p.rect(1090, 304, 1240, 322, (.25, .19, .175))
    s.light(lit, 1.0, 9, .5, .95)

    def green(p):
        for _ in range(240):
            x = rect[0] + r.random() * (rect[2] - rect[0])
            p.dot(x, 312 + 22 * r.random(), 6 + 8 * r.random(), (.095 + .025 * r.random(), .098 + .025 * r.random(), .098))
        p.rect(rect[0], 330, rect[2], 520, (.155, .15, .175))
        p.rect(rect[0], 330, rect[2], 344, (.115, .115, .105))
        p.poly([(1068, 352), (1240, 340), (1700, 336), (1700, 372), (1200, 380), (1080, 382)], (.125, .128, .11))
        p.poly([(910, 352), (980, 344), (1016, 350), (1020, 362), (960, 368)], (.12, .125, .11))
        p.line([(1068, 360), (1190, 352), (1300, 348)], (.24, .225, .25), 3); p.line([(870, 336), (960, 340), (1046, 356)], (.24, .225, .25), 4)
        p.poly([(1010, 352), (1046, 356), (1046, 372), (990, 362)], (.27, .245, .26))
        for x in (1240, 1252, 1330, 1470, 1600):
            p.rect(x, 200, x + 7, 340, (.09, .088, .105))
    s.layer(green, 1.4)

    def leaves(p):
        for cx, cy, w, h, n in ((1258, 140, 62, 46, 130), (1222, 160, 40, 26, 60), (1300, 200, 50, 40, 60), (1480, 120, 90, 60, 160), (1610, 150, 80, 60, 130)):
            for _ in range(n):
                p.dot(cx + r.normal() * w * .45, cy + r.normal() * h * .45, 4 + 6 * r.random(), (.088, .088, .11))
        for x, y in ((994, 268), (1165, 268), (1440, 262)):
            p.rect(x - 2.4, y, x + 2.4, y + 92, (.055, .05, .065)); p.poly([(x - 6, y - 9), (x + 6, y - 9), (x + 3, y + 8), (x - 3, y + 8)], (.10, .09, .10))
    s.layer(leaves, 1.2)

    def lamps(p):
        for x, y, q, c in ((994, 267, 5.2, (1, .86, .66)), (1165, 267, 5, (1, .78, .66)), (1440, 262, 5, (1, .84, .66)), (890, 214, 5, (.95, .80, .66)), (907, 219, 3.4, (.75, .80, .98)), (891, 236, 4.4, (.86, .42, .58)),
                           (981, 200, 4.6, (.72, .76, .92)), (909, 301, 3, (.95, .48, .42)), (1257, 285, 2.4, (1, .82, .55)), (867, 196, 2, (.75, .7, .62)), (1330, 300, 3, (1, .8, .55)), (760, 250, 5, (1, .8, .6))):
            p.dot(x, y, q, c)
    s.light(lamps, 1.4, 15, 1.15, 1.0)
    keep = s.a.copy()
    s.mirror(362, rect[3], 1.5, (13, 3), .85, .50)
    rip = np.clip(tex.fbm(max(s.w, s.h), max(s.w, s.h), 40, 5, 3, 8)[:s.h, :s.w, None] * 2.6 - .85, 0, 1.3)
    road = np.clip((s.yy - 372) / 12, 0, 1)[..., None]
    s.a = keep * (1 - road) + (s.a * (.35 + .85 * rip) * np.array([.86, .78, .90])) * road

    def trails(p):                                       # the lamps again, drawn down the wet road and broken by its ripples
        for x, y, Y, w, k in ((993, 372, 440, 9, .60), (1160, 384, 462, 17, .62), (1185, 388, 440, 8, .36), (895, 366, 400, 7, .30), (1106, 384, 420, 8, .26), (1440, 380, 460, 14, .5)):
            for _ in range(26):
                q = r.random() ** 1.4; f = k * (1 - .75 * q) * (.5 + .7 * r.random())
                a, b = x + r.normal() * w * .45, w * (.35 + .8 * r.random())
                p.line([(a - b, y + (Y - y) * q), (a + b, y + (Y - y) * q)], (f, f * .70, f * .56), 1.6 + 2.2 * r.random())
    s.light(trails, 1.5, 9, .5, .9)
    return s.image(2.0)


@tex.cached
def lane_night(rect, scale=2.0, rain=True, trails=True):
    """The wet lane behind the garage: dark trees, a few far lamps, one lit upstairs room; `rain` draws the drops too, `trails` the lamps mirrored in the wet."""
    s = Sheet(rect, scale)
    s.sky([(100, (.225, .23, .30)), (215, (.245, .25, .325)), (250, (.27, .27, .345)), (330, (.22, .22, .275)), (700, (.17, .17, .215))], .22, 21, 1.4)
    r = np.random.default_rng(8)

    def far(p):
        for x, y, w, h in ((560, 252, 90, 26), (690, 236, 60, 18), (760, 244, 70, 20), (850, 262, 60, 16), (1000, 262, 60, 20), (1080, 250, 40, 16), (1260, 240, 70, 28), (1340, 236, 70, 30), (480, 250, 90, 30)):
            for _ in range(22):
                p.dot(x + r.normal() * w * .42, y + r.normal() * h * .4, 7 + 11 * r.random(), (.165, .163, .205))
        p.rect(rect[0], 258, rect[2], 382, (.158, .155, .195))
    s.layer(far, 5)

    def houses(p):
        p.rect(1086, 262, 1204, 372, (.185, .178, .222)); p.poly([(1078, 264), (1104, 246), (1190, 244), (1212, 264)], (.145, .142, .182))
        p.rect(905, 282, 1010, 372, (.170, .166, .208)); p.poly([(898, 284), (925, 270), (992, 270), (1016, 284)], (.142, .14, .178))
        p.rect(1112, 306, 1200, 310, (.13, .125, .155))
    s.layer(houses, 1.5)

    def lit(p):
        for a, b, c, e, k in ((1130, 274, 1151, 291, .80), (1153, 275, 1174, 291, .42), (1118, 293, 1176, 305, .30), (1105, 330, 1118, 352, .16)):
            p.rect(a, b, c, e, (k, k * .74, k * .60))
        p.rect(969, 260, 981, 275, (.40, .38, .42)); p.dot(974, 267, 2.4, (.9, .88, .95))
    s.light(lit, 1.0, 11, .55, .9)

    def bars(p):                                            # glazing bars and the balcony rail
        for x in (1140, 1151.5, 1166):
            p.line([(x, 273), (x, 292)], (.21, .17, .17), 1.1)
        p.line([(1126, 280), (1180, 280)], (.21, .17, .17), .8); p.line([(1112, 292), (1184, 290.5)], (.12, .115, .14), 2.4)
        for x in range(1116, 1184, 5):
            p.line([(x, 292), (x, 306)], (.17, .15, .165), 1)
        p.line([(1112, 306), (1184, 305)], (.12, .115, .14), 1.6)
    s.layer(bars, .5)

    def lamps(p):
        for x, y, q, c in ((927, 250, 2.6, (.95, .93, 1)), (1015, 271, 2.8, (.9, .9, 1)), (1048, 312, 3.4, (1, .80, .62)), (1042, 361, 2.2, (.9, .72, .62)), (1062, 288, 2, (.5, .38, .34)), (1018, 304, 1.6, (.7, .72, .85)),
                           (1300, 300, 4, (.9, .7, .5)), (640, 300, 4, (.8, .7, .6))):
            p.dot(x, y, q, c)
    s.light(lamps, .9, 9, .9, 1.0)

    def haze(p):                                            # the warm lamps' light hangs in the rain
        for x, y, q, k in ((1048, 314, 15, .30), (1042, 362, 12, .17), (1062, 288, 9, .12)):
            p.dot(x, y, q, (k, k * .66, k * .54))
    s.light(haze, 5, 14, .4, .9)
    s.mirror(381, rect[3], .75, (5, 1.6), .85, .55)

    def ripples(p):
        for _ in range(620):
            y = 382 + 120 * r.random() ** 1.35; x = rect[0] + r.random() * (rect[2] - rect[0]); w = 8 + 44 * r.random()
            k = .70 + .85 * r.random() if r.random() < .62 else .44
            p.line([(x, y), (x + w * .5, y + r.normal() * .5), (x + w, y + r.normal() * .5)], tuple(v * k for v in (.25, .25, .33)), .7 + 1.1 * r.random())
        p.line([(1040, 441), (1096, 402)], (.42, .41, .50), 1.6)
    s.layer(ripples, .7)

    def mirrored(p):
        for x, y0, y1, w, c in ((1056, 392, 432, 4, (.80, .56, .44)), (1141, 385, 458, 6, (.78, .56, .47)), (1131, 392, 430, 4, (.45, .34, .31)), (1150, 388, 440, 4, (.45, .34, .31)), (1018, 384, 400, 3, (.6, .6, .7)), (1290, 385, 450, 8, (.7, .5, .4))):
            for _ in range(34):                             # lamps drawn down the wet lane, broken by its ripples
                q = r.random(); f = (1 - .8 * q) * (.4 + .8 * r.random()); m = x + r.normal() * w * .5
                p.line([(m - w * (.2 + .8 * r.random()), y0 + (y1 - y0) * q), (m + w * (.2 + .8 * r.random()), y0 + (y1 - y0) * q)], tuple(v * f for v in c), 1 + .8 * r.random())
    if trails:
        s.light(mirrored, .6, 5, .4, .85)

    def drops(p):                                           # rain as the painter puts it: columns of fine dots, a few drawn out
        for _ in range(150):
            x = rect[0] + r.random() * (rect[2] - rect[0]); y = 150 + 330 * r.random(); gap = 3 + 6 * r.random(); k = .35 + .55 * r.random() ** 1.6
            for _ in range(int(3 + 16 * r.random())):
                y += gap * (.5 + r.random())
                q = k * (.5 + .6 * r.random()); L = 1 + 1.5 * r.random() + (5 if r.random() < .10 else 0)
                p.line([(x, y), (x, y + L)], (q * .93, q * .93, q * 1.08), .8 + .6 * r.random())
        for _ in range(500):
            q = .25 + .5 * r.random(); p.dot(rect[0] + r.random() * (rect[2] - rect[0]), 160 + 320 * r.random(), .5 + .35 * r.random(), (q * .93, q * .93, q * 1.05))
    if rain:
        s.layer(drops, .22)
    return s.image()


# -- the front of the house -----------------------------------------------------------------------------------------


@tex.cached
def bricks(color, mortar, nx=4, ny=8, seed=3, size=1024, gap=5, vary=0.22):
    """Running-bond brickwork as the painter draws it: flat bricks, thin pale joints, a few darker ones."""
    im = Image.new("RGB", (size, size), tuple(int(c * 255) for c in mortar)); d = ImageDraw.Draw(im)
    w, h = size / nx, size / ny
    for j in range(ny):
        for i in range(-1, nx + 1):
            q = np.random.default_rng(seed * 1000 + j * 50 + i % nx).random(2)
            c = tuple(int(255 * v * (1 - vary / 2 + vary * q[0])) for v in color)
            x = (i + .5 * (j % 2)) * w
            d.rectangle((x + gap / 2, j * h + gap / 2, x + w - gap / 2, (j + 1) * h - gap / 2), fill=c)
            d.line((x + gap / 2, j * h + gap / 2, x + w - gap / 2, j * h + gap / 2), fill=tuple(int(v * 1.18) for v in c), width=2)
    a = np.asarray(im, float) / 255
    return a * (.90 + .20 * tex.fbm(size, size, 5, 5, 5, seed))[..., None]


@tex.cached
def ledge_stone(color, seed=5, size=1024, ny=14, long=1.0, vary=0.36):
    """Long thin split stones laid in courses, the joints only a shadow. long stretches them; vary is how much they differ."""
    r = np.random.default_rng(seed)
    im = Image.new("RGB", (size, size), tuple(int(c * 255 * .55) for c in color)); d = ImageDraw.Draw(im)
    h = size / ny
    for j in range(ny):
        x = -r.random() * 200
        while x < size:
            w = (130 + 230 * r.random()) * long; k = .98 + vary * (r.random() - .5)
            d.rectangle((x, j * h + 2, x + w - 7, (j + 1) * h - max(2, h * .07)), fill=tuple(int(255 * v * k) for v in color))
            d.line((x, j * h + 4, x + w - 7, j * h + 4), fill=tuple(min(255, int(255 * v * k * 1.22)) for v in color), width=max(2, int(h * .08)))
            x += w
    return np.asarray(im, float) / 255 * (.88 + .24 * tex.fbm(size, size, 6, 3, 5, seed))[..., None]


@tex.cached
def roof_tiles(color, seed=6, size=1024, rows=3, across=5):
    """Low concrete roof tiles: rows with a dark lap, a pale lip, and a soft roll across each tile."""
    y, x = np.mgrid[0:size, 0:size] / size
    t = (y * rows) % 1                                   # down the row, lap at the bottom
    row = np.floor(y * rows)
    u = (x * across + .5 * (row % 2)) % 1
    k = 1 + .16 * np.cos(u * 2 * math.pi) - .55 * (np.exp(-(u / .03) ** 2) + np.exp(-((1 - u) / .03) ** 2)) * .6
    k *= np.interp(t, [0, .12, .22, .70, .80, .90, .94, 1], [.08, .12, .72, 1.0, 1.2, 3.3, 3.0, .08])
    cell = np.random.default_rng(seed).random((rows, across + 1))
    k *= .90 + .20 * cell[row.astype(int), np.floor(x * across + .5 * (row % 2)).astype(int) % across]
    return (k * (.92 + .16 * tex.fbm(size, size, 4, 4, 4, seed)))[..., None] * np.array(color)


@tex.cached
def paving(rect, joints_x, joints_y, color=(0.27, 0.26, 0.285), seed=7, scale=230, pale=None):
    """A broom-finished concrete drive over rect (x0, y0, x1, y1) in metres, cut by thin joints: a dark groove and its `pale` lip."""
    x0, y0, x1, y1 = rect
    w, h = int((x1 - x0) * scale), int((y1 - y0) * scale)
    n = max(w, h)
    t = tex.fbm(n, n, 7, 5, 6, seed)[:h, :w] * .6 + tex.strokes(n, n, 2600, 240, 12, seed, 0.0, .12)[:h, :w] * .4
    im = Image.fromarray((np.clip(np.array(color) * (.62 + .76 * t)[..., None], 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for a, b, wide, k in ((4, 4, 9, .40), (-2, -2, 5, 2.2)):
        c = tuple(int(255 * v * k) for v in color) if k < 1 or not pale else tuple(int(255 * v) for v in pale)
        for x in joints_x:
            d.line(((x - x0) * scale + a, 0, (x - x0) * scale + a, h), fill=c, width=wide)
        for y in joints_y:
            d.line((0, (y1 - y) * scale + b, w, (y1 - y) * scale + b), fill=c, width=wide)
    return im


@tex.cached
def boards_level(color, n=8, seed=9, size=1024, across=False, gap=1.0):
    """Boards with a dark gap and a pale top edge: level ones (cladding, gates) or, `across`, upright fence palings."""
    r = np.random.default_rng(seed)
    t = np.linspace(0, n, size, endpoint=False)
    k = np.interp(t % 1, [0, .03 * gap, .07 * gap, .12 * gap, .9, 1 - .04 * gap, 1], [.35 / gap, .45 / gap, 1.35, 1.05, .92, .75, .35 / gap]) * (.84 + .32 * r.random(n))[t.astype(int)]
    grain = tex.strokes(size, size, 2400, 300, 7, seed, 0.0, .05)
    a = (k[:, None] * (.75 + .5 * grain))[..., None] * np.array(color)
    return a.transpose(1, 0, 2) if across else a


@tex.cached
def rainy_night(rect, scale=1.0):
    """The sky over the street: torn cloud, paler toward the lamp and the horizon, with the neighbourhood's trees."""
    s = Sheet(rect, scale)
    s.sky([(-600, (.12, .12, .145)), (0, (.162, .157, .192)), (90, (.208, .200, .243)), (150, (.312, .302, .362)), (260, (.40, .386, .445)), (420, (.40, .386, .44)), (700, (.2, .2, .23))], .42, 31, 2.2)
    side = np.clip((s.xx - 150) / 700, 0, 1)[..., None]          # the left of the sky is darker
    s.a = s.a * (.86 + .14 * side)
    r = np.random.default_rng(12)

    def tree(p, x, foot, top, w, c, n=260, bare=.30):
        """One tree: a few limbs, then clumps of leaves with ragged edges."""
        h = foot - top
        for _ in range(7):
            tx, ty = x + (r.random() - .5) * w * .55, top + h * (.25 + .30 * r.random())
            p.line([(x + r.normal() * 2, foot), (x + (tx - x) * .35, foot - h * bare), (tx, ty)], tuple(v * .85 for v in c), max(1.0, w * .012))
        heads = [(0, .30, .34)] + [(r.uniform(-.34, .34), r.uniform(.16, .62), r.uniform(.14, .24)) for _ in range(11)]     # the crown is several rounded heads
        for hx, hy, hr in sorted(heads, key=lambda q: r.random()):
            for _ in range(90):                             # each a heap of small clumps, their tops catching the sky
                a, q = r.random() * 6.283, r.random() ** .5 * hr * .84
                k = .80 + .22 * r.random() + .26 * max(0, -math.sin(a)) * q / hr
                size = hr * (.05 + .13 * r.random())
                p.dot(x + (hx + math.cos(a) * q) * w, top + (hy + math.sin(a) * q * .85) * h, size * w, tuple(v * k for v in c), size * h * .8)
        for i in range(n * 9):                              # and leaves, thickest along the edges
            hx, hy, hr = heads[i % len(heads)]
            a, q = r.random() * 6.283, (.62 + .46 * r.random() ** 1.6) * hr
            k = .72 + .62 * r.random() ** 1.5 + .28 * max(0, -math.sin(a)) * q / hr
            p.dot(x + (hx + math.cos(a) * q) * w, top + (hy + math.sin(a) * q * .85) * h, .7 + 1.1 * r.random(), tuple(v * k for v in c))

    def back(p):
        for x, top, w in ((870, 178, 130), (1140, 256, 80), (1105, 268, 60), (1330, 230, 140), (760, 200, 90), (-260, 130, 260), (1560, 200, 220), (1750, 230, 200), (-480, 160, 240), (200, 260, 120)):
            tree(p, x, 420, top, w, (.195, .192, .230))
    s.layer(back, .9)

    def front(p):
        tree(p, 1003, 430, 182, 165, (.112, .112, .138), 430)
        tree(p, 1262, 430, 203, 150, (.098, .097, .118), 300)
        tree(p, 62, 450, 74, 230, (.094, .096, .118), 420, .34)
        tree(p, -160, 450, 110, 230, (.090, .090, .110), 360, .34)
        tree(p, 1500, 430, 150, 240, (.098, .097, .118), 360)

    def hedges(p):
        for _ in range(900):
            x = rect[0] + r.random() * (rect[2] - rect[0]); k = .8 + .4 * r.random()
            p.dot(x, 392 + 8 * math.sin(x / 90) + 24 * r.random(), 5 + 9 * r.random(), (.105 * k, .104 * k, .122 * k))
        p.rect(rect[0], 405, rect[2], rect[3], (.085, .084, .10))
    s.layer(front, .3)
    s.layer(hedges, .8)
    s.layer(lambda p: p.dot(1132, 124, 26, (.55, .44, .36), 34), 24, True, .7)           # the street light's breath in the rain

    return s.image()


def slab(name, x0, x1, y0, y1, z0, z1, material, bevel=0.0):
    """A box given by its corners."""
    return box(name, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), material, bevel)


def hip_roof(x0, x1, y0, y1, z, ridge, material, cap, steps=()):
    """A hipped roof on eaves x0..x1, y0..y1 at height z, up to `ridge` ((x, y0, z), (x, y1, z)). `steps` cuts the front
    eave back: [(x, y), ...] means that from x on it runs at y."""
    a, b = np.array(ridge[0], float), np.array(ridge[1], float)
    front, y = [(x0, y0)], y0
    for x, yy in steps:
        front += [(x, y), (x, yy)]; y = yy
    front.append((x1, y))
    front = [np.array((*p, z), float) for p in front]
    bl, br = np.array((x0, y1, z), float), np.array((x1, y1, z), float)
    tris = [(front[i], front[i + 1], a) for i in range(len(front) - 1)]
    planes = [[q] for q in tris] + [[(front[-1], br, b, a)], [(br, bl, b)], [(bl, front[0], a, b)]]
    out = []
    for faces in planes:
        for q in faces:
            along = q[1] - q[0]; along = along / np.linalg.norm(along)
            up = q[-1] - q[0]; up = up - along * (up @ along); up = up / np.linalg.norm(up)
            if abs(along[1]) > .9 and faces is not planes[len(tris)] and faces is not planes[-1]:    # the little return
                along, up = np.array((1.0, 0, 0)), np.array((0, .95, .3))
            out.append(mesh_obj("roof", q, [tuple(range(len(q)))], material, [((p @ along) / 1.8, (p @ up) / 1.08) for p in q]))
    for p, q in ((front[0], a), (front[-1], a), (a, b), (bl, b), (br, b)):
        out.append(tube("roof-cap", [tuple(p + (0, 0, .02)), tuple(q + (0, 0, .03))], .055, cap, 6, False))
    return out


def plain_bed(w=1.55, L=1.75, head=0.82):
    """A made bed seen from the street: headboard at y 0 against the wall, foot toward -Y. Stands on z 0."""
    from kw3d.garden import cushion
    timber = mat("bed-timber", (0.150, 0.118, 0.106), 0.6)
    duvet, linen_ = mat("bed-duvet", (1, 1, 1), 0.95, image=tex.linen((0.120, 0.120, 0.138), 44, 1024, 0.30), double=True), mat("bed-linen", (0.50, 0.46, 0.43), 0.95)
    o = [box("bed-head", (w + .14, .07, head), (0, -.035, head / 2), timber, .012), box("bed-base", (w + .06, L, .17), (0, -L / 2 - .05, .155), timber, .012), box("bed-mattress", (w, L - .04, .18), (0, -L / 2 - .05, .30), linen_, .05)]
    o += [box("bed-foot", (.07, .07, .08), (x, y, .04), timber, .008) for x in (-w / 2, w / 2) for y in (-.12, -L)]

    def drape(u, v):
        x, y = (.5 - u) * (w + .60), -.62 - v * (L - .30)
        side, e = max(abs(x) - w / 2 - .01, 0), max(-y - L - .03, 0)
        hem = min(1, max(side, e) / .16)
        wave = .030 * hem * (math.sin(y * 15 + x) + .5 * math.sin(y * 31)) * (side > 0) + .028 * hem * (math.sin(x * 14 + 1) + .5 * math.sin(x * 29)) * (e > 0)
        top = .445 + .016 * math.sin(x * 5 + y * 3) * math.sin(y * 4 + 1) + .012 * math.sin(x * 13 - y * 5) + .030 * math.exp(-((v - .02) / .05) ** 2)
        s = 1 if x > 0 else -1
        return (s * (min(abs(x), w / 2 + .01) + .03 * min(1, side / .05)) + s * wave * (side > 0), max(y, -L - .03) - .03 * min(1, e / .05) - wave * (e > 0), top - side * 1.0 - e * 1.0 - .02 * (side > 0 or e > 0))
    o.append(grid("bed-duvet", 60, 60, drape, duvet))
    for x, m, y, tilt in ((-.40, linen_, -.15, 64), (.40, linen_, -.15, 64), (-.36, duvet, -.30, 52), (.34, linen_, -.28, 50)):
        p = cushion(.60, .32, .13, m, 3, res=.09, crumple=.02)
        p.rotation_euler = (math.radians(tilt), 0, 0); p.location = (x, y, .545)
        o.append(p)
    return o


@tex.cached
def treeline(w=640, h=560, sky=(.42, .40, .39), dark=(.10, .10, .11), seed=1):
    """The print in the bedroom: a pale misty sky over a ragged line of conifers."""
    r = np.random.default_rng(seed)
    y = np.linspace(0, 1, h)[:, None, None]
    a = np.array(sky) * (.62 + .5 * y) * (.9 + .2 * tex.fbm(max(w, h), max(w, h), 4, 3, 4, seed)[:h, :w, None])
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for row, k in ((.62, .55), (.74, .28), (.88, 0)):
        c = tuple(int(255 * (dark[i] * (1 - k) + sky[i] * .8 * k)) for i in range(3))
        d.rectangle((0, h * (row + .05), w, h), fill=c)
        for _ in range(26):
            x, tall, wide = r.random() * w, h * (.12 + .30 * r.random()), w * (.012 + .016 * r.random())
            foot = h * (row + .08)
            for t in np.linspace(0, 1, 16):
                q = wide * (.15 + t) * (.7 + .6 * r.random())
                d.polygon([(x, foot - tall * (1.06 - t)), (x - q, foot - tall * (.92 - t)), (x + q, foot - tall * (.92 - t))], fill=c)
    return im.filter(ImageFilter.GaussianBlur(.8))


def table_lamp(h=0.40, watts=8):
    """A small lamp with a glowing linen shade."""
    shade = mat("lamp-shade", (0.95, 0.80, 0.62), 0.9, emit=(1.0, 0.80, 0.58), emit_strength=1.35, double=True)
    return [lathe("lamp-stand", [(0, 0), (.055, 0), (.05, .015), (.02, .03), (.028, .10), (.012, .18), (.012, h * .6), (0, h * .6)], (0, 0, 0), mat("bed-timber", (0.20, 0.135, 0.11), 0.6), 16),
            lathe("lamp-shade", [(.115, h * .52), (.075, h)], (0, 0, 0), shade, 20), point("lamp-light", (0, 0, h * .75), WARM, watts, .06)]


def street_lamp(h=3.45, arm=0.50, watts=160, color=(1.0, 0.80, 0.58)):
    """A slim council street light: pole with a thicker foot, a short arm to -X, a flat head shining down."""
    m = mat("lamp-pole", (0.085, 0.080, 0.088), 0.45, 0.2)
    lit = mat("street-lit", (1.0, 0.86, 0.66), 0.5, emit=(1.0, 0.86, 0.68), emit_strength=4.0)
    o = [lathe("pole-foot", [(0, 0), (.048, 0), (.048, .54), (.036, .56), (0, .56)], (0, 0, 0), m, 14), tube("pole", [(0, 0, .5), (0, 0, h)], .027, m, 10, False),
         tube("pole-arm", [(0, 0, h - .03), (-arm * .40, 0, h - .005), (-arm * .62, 0, h + .012)], .016, m, 8)]
    head = loft("lamp-head", [ring(.40, .16, 0, 2.2, 24), ring(.46, .20, .012, 2.2, 24), ring(.36, .15, .035, 2.2, 24), ring(.16, .07, .050, 2.2, 24)], m)
    glass = loft("lamp-glass", [ring(.16, .07, -.034, 2.2, 20), ring(.30, .12, -.022, 2.2, 20), ring(.37, .145, 0, 2.2, 20)], lit)
    o += move([head, glass], (-arm, 0, h - .02))
    o.append(spot("street-lamp", (-arm, 0, h - .06), (-arm, 0, 0), color, watts, 140, .9, .10))
    return o


@tex.cached
def lit_rain(color, power, size=512, seed=6):
    """Rain falling through a street light: a widening glow, and in it drops and short strokes that shine (alpha)."""
    r = np.random.default_rng(seed)
    x = np.linspace(-1, 1, size)[None]; y = np.linspace(0, 1, size)[:, None]
    cone = np.exp(-(np.abs(x) / (.22 + .62 * y)) ** 2.4) * np.clip(1 - y, 0, 1) ** 1.3 * np.clip(y / .015, 0, 1)
    im = Image.new("L", (size, size)); d = ImageDraw.Draw(im)
    for _ in range(620):
        a, b, L = r.random() * size, r.random() * size, 2 + 20 * r.random() ** 2.5
        d.line([(a, b), (a - L * .14, b + L)], fill=int(110 + 145 * r.random()), width=1 if r.random() < .6 else 2)
    drops = np.asarray(im.filter(ImageFilter.GaussianBlur(.5)), float) / 255
    return np.dstack([np.ones((size, size, 1)) * color, np.clip(cone * (.34 + 1.9 * drops), 0, 1) * power])


def lamp_in_rain(w, h, at, turn, color=(1.0, 0.84, 0.68), power=.6):
    """`lit_rain` on an upright sheet hung from a lamp at `at`, turned to the painter."""
    m = mat("lit-rain", (1, 1, 1), 1.0, image=lit_rain(color, power), alpha_image=True, double=True)
    o = mesh_obj("lit-rain", [(-w / 2, 0, -h), (w / 2, 0, -h), (w / 2, 0, 0), (-w / 2, 0, 0)], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return move(tag(o, light="none", part="vista"), at, turn)


@tex.cached
def rain_strokes(w, h, count, drops, seed=9, scale=1.22, slant=.17):
    """Falling rain over w by h of the painter's pixels: fine slanting strokes of every length, and drops the light picks out (alpha)."""
    r = np.random.default_rng(seed)
    im = Image.new("L", (int(w * scale), int(h * scale)), 0); d = ImageDraw.Draw(im)
    for _ in range(count):
        x, y, L, k = r.random() * w, r.random() * h, 6 + 40 * r.random() ** 2, .10 + .36 * r.random() ** 2.2
        d.line([(x * scale, y * scale), ((x - L * slant) * scale, (y + L) * scale)], fill=int(255 * k), width=1)
    for _ in range(drops):
        x, y, q, k = r.random() * w * scale, r.random() * h * scale, .5 + .5 * r.random(), .14 + .5 * r.random() ** 2
        d.ellipse((x - q, y - q, x + q, y + q), fill=int(255 * k))
    a = np.asarray(im, float)[..., None] / 255
    return np.dstack([np.ones((*a.shape[:2], 1)) * (.64, .635, .73), a])


def drawn_rain(eye, rect, depth, count=2300, drops=2000):
    """`rain_strokes` on a sheet that faces the painter, `depth` metres off, over `rect` of the painting."""
    x0, y0, x1, y1 = rect
    m = mat("drawn-rain", (1, 1, 1), 1.0, image=rain_strokes(x1 - x0, y1 - y0, count, drops), alpha_image=True, double=True)
    far = lambda q: eye.at + eye.ray(*q) * depth / float(np.dot(eye.ray(*q), eye.f))
    o = mesh_obj("drawn-rain", [tuple(far(q)) for q in ((x0, y1), (x1, y1), (x1, y0), (x0, y0))], [(0, 1, 2, 3)], m, [(0, 0), (1, 0), (1, 1), (0, 1)])
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


@tex.cached
def grass_strokes(rect, edge, base, pools, seed=5, scale=2.4, blades=26000):
    """Night turf as the painter draws it: short upright strokes, dark between, inside the outline `edge` (his pixels), over `rect`.
    `pools` are lights on it: (x, y, across, deep, colour added)."""
    r = np.random.default_rng(seed)
    x0, y0, x1, y1 = rect
    w, h = int((x1 - x0) * scale), int((y1 - y0) * scale)
    mask = Image.new("L", (w, h)); ImageDraw.Draw(mask).polygon([((x - x0) * scale, (y - y0) * scale) for x, y in edge], fill=255)
    inside = np.asarray(mask) > 0

    def tone(x, y):
        c = np.array(base, float)
        for px, py, a, b, add in pools:
            c = c + np.array(add) * math.exp(-((x - px) / a) ** 2 - ((y - py) / b) ** 2)
        return c
    im = Image.new("RGBA", (w, h), (*(int(255 * v * .7) for v in base), 0)); d = ImageDraw.Draw(im)
    ys = np.sort(r.random(blades)) * (h - 1)                # from the back to the front
    for y in ys:
        x = r.random() * (w - 1)
        if not inside[int(y), int(x)]:
            continue
        px, py = x / scale + x0, y / scale + y0
        tall = scale * (1.8 + 5.0 * (y / h)) * (.6 + .8 * r.random())
        c = tone(px, py) * (.50 + 1.05 * r.random() ** 1.6) * (.9 + .2 * math.sin(px * .11 + 3 * math.sin(py * .23)))
        d.line((x, y + 1, x + r.normal() * tall * .35, y - tall), fill=(*(int(255 * min(v, 1)) for v in c), 235), width=1 + int(r.random() * scale * .7))
    return im


def drawn_grass(eye, rect, edge, base, pools=(), seed=5, z=.03, **k):
    """`grass_strokes` laid on the ground where the painting shows them."""
    x0, y0, x1, y1 = rect
    n = 12
    P = [eye.on(x0 + (x1 - x0) * u, y1 + (y0 - y1) * v, z=z) for v in np.linspace(0, 1, n + 1) for u in np.linspace(0, 1, n + 1)]
    uv = [(u, v) for v in np.linspace(0, 1, n + 1) for u in np.linspace(0, 1, n + 1)]
    q = [(a, a + 1, a + n + 2, a + n + 1) for j in range(n) for i in range(n) for a in [j * (n + 1) + i]]
    m = mat(f"drawn-grass-{seed}", (1, 1, 1), 1.0, image=grass_strokes(rect, edge, base, pools, seed, **k), alpha_image=True, double=True)
    o = mesh_obj("drawn-grass", P, q, m, uv)
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")


def splashes(points, eye, size=.010, color=(.46, .45, .50), power=.30, seed=3, flat=1.0):
    """Where drops burst on an edge or a wet ground: tiny pale flecks that face the painter, `flat` times wider than high."""
    r = np.random.default_rng(seed)
    side = np.array(eye.right)
    v, f = [], []
    for p in np.asarray(points, float):
        s = size * (.5 + r.random()) * max(.6, np.linalg.norm(p - np.array(eye.at)) / 11)
        a, b, k = side * s * flat, np.array((0, 0, s)), len(v)
        v += [p - a, p + a, p + a * .6 + b, p - a * .6 + b]; f.append((k, k + 1, k + 2, k + 3))
    o = mesh_obj("splashes", v, f, mat(f"splash-{color}-{power}", (0, 0, 0), 1.0, emit=color, emit_strength=power / .3, double=True))
    o.visible_shadow = o.visible_diffuse = False
    return tag(o, light="none", part="vista")
