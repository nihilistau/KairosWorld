"""Things that turn up in more than one room. Built at the origin; use core.move() to place.

Most return a list of objects (or one). Anything only one place needs belongs in that place's
file."""

from __future__ import annotations

import math

import bpy    # first: bmesh and mathutils only exist once bpy is loaded
import bmesh
import numpy as np
from mathutils import Vector

from kw3d import tex
from kw3d.core import (box, box_uv, ghost, grid, join, lathe, lin, mat, mesh_obj, modify, move, point, smooth_angle, spot, tag,
                       to_mesh, tube)

WARM = (1.0, 0.80, 0.58)          # every lamp in the house
VIOLET = (0.56, 0.50, 0.80)       # the cool rim the paintings carry


# -- shared materials ---------------------------------------------------------------------------------


def black_metal():
    return mat("black-metal", (0.045, 0.045, 0.05), 0.32, 0.6)


def glow(name="bulb", color=WARM, strength=6.0):
    return mat(name, (1, 1, 1), 0.5, emit=color, emit_strength=strength)


# -- the black desk lamp that stands in half the rooms -------------------------------------------------


@tex.cached
def enamel_streaks(size=512):
    """Glossy black round a shade: U runs once round it, the eye is at -Y (u = .75). Cool light slides down the sides,
    paler and darker bands between."""
    u = np.arange(size) / size
    c = np.array((.074, .074, .084))[None] * np.ones((size, 1))
    for at, w, k in ((.884, .011, .72), (.940, .005, .35), (.566, .005, .42), (.694, .020, .22), (.815, .018, .13), (.068, .008, .5), (.25, .05, .2), (.43, .02, .2)):
        d = np.abs((u - at + .5) % 1 - .5) / w
        c += (k * np.exp(-d ** 3))[:, None] * np.array((.47, .46, .55))
    for at, w in ((.752, .022), (.62, .02), (.875, .03)):
        d = np.abs((u - at + .5) % 1 - .5) / w
        c *= 1 - .35 * np.exp(-d ** 4)[:, None]
    return np.repeat(c[None], 16, 0)


def enamel(streaks=True):
    """Black enamel carries its own reflections: baked light can't, and turns it brown under the lamp."""
    if streaks:
        return mat("enamel", (0, 0, 0), 0.3, image=enamel_streaks(), emit="image", emit_strength=1.0)
    return mat("enamel-plain", (0, 0, 0), 0.3, emit=(0.098, 0.098, 0.110), emit_strength=1.0)


def desk_lamp(h=0.62, reach=0.17, shade=0.105, watts=14, turn=0.0, light=True, color=WARM, face=0.0, stem=0.0066, foot=0.094, behind=0.045):
    """Round weighted base, slim stem, short raking arm, tilted cone shade with a tall cap, all in glossy black.
    The shade hangs toward +X, its mouth tipped the same way (then turned by `turn` degrees); the gloss is
    drawn for an eye at -Y. Origin at the middle of the base; the stem stands `behind` it. `h` is the
    top of the cap, `shade` the radius of the mouth, `foot` of the base, `reach` how far its middle is from the stem, `color` the
    light it throws, `face` tips the mouth that many degrees toward -Y so its lit inside shows."""
    m, plain = enamel(), enamel(False)
    inner = mat("shade-inside", (0, 0, 0), 0.8, emit=(1.0, 0.94, 0.89), emit_strength=1.2)
    s, tilt = shade, math.radians(15)
    sx = -behind                                         # where the stem stands on the base
    mouth = Vector((sx + reach, 0, h - s * 2.10))        # middle of the rim
    lean = lambda r, z: (mouth.x + s * (r * math.cos(tilt) - z * math.sin(tilt)), 0, mouth.z + s * (z * math.cos(tilt) + r * math.sin(tilt)))
    top, joint = mouth.z + s * .62, lean(-.36, 1.33)
    base = [lathe("lamp-base-top", [(0, .0262), (foot - .008, .0255), (foot - .0035, .0245)], (0, 0, 0), mat("lamp-base-top", (0.25, 0.222, 0.21), 0.4), 48, 60),
            lathe("lamp-base-rim", [(foot - .0037, .0243), (foot - .0022, .0252), (foot - .0008, .0240), (foot - .0022, .0228)], (0, 0, 0), mat("lamp-base-rim", (0.62, 0.56, 0.53), 0.4), 48, 60)]
    dark = [lathe("lamp-base", [(foot - .001, 0), (foot, .003), (foot, .019), (foot - .0015, .0240), (foot - .004, .0243)], (0, 0, 0), m, 48, 50),
            lathe("lamp-foot", [(0, .024), (.0115, .024), (.0115, .029), (.0085, .033), (0, .033)], (sx, 0, 0), m, 16),
            lathe("lamp-stem", [(stem, .026), (stem, top - .001), (stem * .8, top + stem * .5), (0, top + stem * .6)], (sx, 0, 0), m, 20, 50),
            tube("lamp-arm", [(sx, 0, top - stem * .4), joint], stem * .86, plain, 12, smooth_path=False)]
    prof = [(0, 2.10), (.24, 2.10), (.285, 2.085), (.305, 2.04), (.345, 1.50), (.36, 1.36), (.45, 1.335), (.60, 1.26), (.685, 1.15),
            (.735, 1.00), (.83, .65), (.92, .32), (.985, .03), (1.0, 0)]
    sh = lathe("lamp-shade", [(r * s, z * s) for r, z in prof], (0, 0, 0), m, 64, 32)
    lip = lathe("lamp-lip", [(s, 0), (s * .985, -s * .012), (s * .955, 0)], (0, 0, 0), plain, 64)
    ins = lathe("lamp-shade-in", [(s * .955, 0), (s * .87, s * .32), (s * .77, s * .66), (s * .66, s * 1.02), (s * .50, s * 1.18), (0, s * 1.22)],
                (0, 0, 0), inner, 64, inside=True)
    bulb = lathe("lamp-bulb", [(0, s * .30), (s * .22, s * .34), (s * .30, s * .52), (s * .2, s * .78), (0, s * .86)], (0, 0, 0),
                 mat("lamp-bulb", (0, 0, 0), .5, emit=(1.0, 0.97, 0.92), emit_strength=1.3), 20)
    for o in (sh, lip, ins, bulb):
        o.rotation_euler = (-math.radians(face), -tilt, 0)
        o.location = mouth
    ins.visible_shadow = bulb.visible_shadow = False
    # the lamp's own light caught down the stem, brightest just under the shade
    a = math.radians(-38)
    gx, gy, hi = sx + stem * math.cos(a), stem * math.sin(a), mouth.z - s * .22
    gleam = tube("lamp-gleam", [(gx, gy, .045, .45), (gx, gy, hi * .5, .9), (gx, gy, hi - s * .35, 1.0), (gx, gy, hi, .15)], stem * .40,
                 mat("lamp-gleam", (0, 0, 0), .5, emit=(0.88, 0.80, 0.74), emit_strength=.62), 6, smooth_path=False)
    # and what the room lends the arm, along its upper edge
    a, b = Vector((sx, -stem * .55, top + stem * .35)), Vector(joint) + Vector((0, -stem * .55, stem * .55))
    sheen = tube("lamp-sheen", [a, b], stem * .20, mat("lamp-sheen", (0, 0, 0), .5, emit=(0.33, 0.32, 0.36), emit_strength=1), 6, smooth_path=False)
    dark += [sh, lip, ins, bulb, gleam, sheen]
    tag(dark, light="none", nolight=1)
    out = base + dark
    if light:
        out.append(spot("lamp", lean(0, .62), lean(0, -4), color, watts, 150, 0.35, 0.05))
    return move(out, (0, 0, 0), turn)


def book(title, w=0.24, d=0.17, h=0.032, seed=0, color=(0.075, 0.072, 0.075), size=0.52, squeeze=1.0, shine=0.0, font=None, at=None, emblems=()):
    """A hardback lying flat, spine toward -Y, title printed along it (`size` = share of its height,
    `squeeze` < 1 narrows the letters, `shine` keeps them readable in shadow). `font` is a font file, used if the
    machine has it; `at` = (from, to) stretches the title between those shares of the spine; `emblems` marks a small
    publisher's device at those shares."""
    from PIL import Image, ImageDraw, ImageFont
    cover = mat(f"book-{seed}", color, 0.55)
    pages = mat("pages", (0.55, 0.52, 0.48), 0.9)
    out = [box("book-cover-t", (w, d, .004), (0, 0, h - .002), cover, .0015),
           box("book-cover-b", (w, d, .004), (0, 0, .002), cover, .0015),
           box("book-spine", (w, .005, h), (0, -d / 2 + .0025, h / 2), cover, .002),
           box("book-pages", (w - .012, d - .012, h - .008), (0, .002, h / 2), pages)]
    if title:
        @tex.cached
        def book_title(title, color, aspect, size=0.52, squeeze=1.0, font=None, at=None, emblems=()):
            if at:
                W, H = 2048, int(2048 / aspect)
                im = Image.new("RGB", (W, H), tuple(int(c * 255) for c in color)); d0 = ImageDraw.Draw(im)
                try:
                    f = ImageFont.truetype(font, 200)
                except (OSError, TypeError):
                    f = ImageFont.load_default(size=200)
                b = d0.textbbox((0, 0), title, font=f)
                word = Image.new("L", (b[2] - b[0] + 8, b[3] - b[1] + 8), 0)
                ImageDraw.Draw(word).text((4 - b[0], 4 - b[1]), title, font=f, fill=255)
                word = word.resize((int((at[1] - at[0]) * W), int(H * size)), Image.LANCZOS)
                im.paste((205, 200, 195), (int(at[0] * W), int(H * (.5 - size / 2))), word)
                r = np.random.default_rng(len(title))
                for e in emblems:
                    x, y, q = e * W, H / 2, H * .17
                    d0.ellipse((x - q * .8, y - q, x + q * .8, y + q), outline=(92, 88, 88), width=5)
                    d0.line([(x + dx * q, y + dy * q) for dx, dy in r.uniform(-.6, .6, (6, 2))], fill=(92, 88, 88), width=5)
                return im.resize((1024, 1024 * H // W), Image.LANCZOS)
            W = int(1024 / squeeze); H = int(1024 / aspect)
            im = Image.new("RGB", (W, H), tuple(int(c * 255) for c in color))
            f = ImageFont.load_default(size=int(H * size))
            d0 = ImageDraw.Draw(im)
            b = d0.textbbox((0, 0), title, font=f)
            d0.text(((W - b[2] + b[0]) / 2 + W * .08 * squeeze, (H - b[3] - b[1]) / 2), title, font=f, fill=(205, 200, 195))
            return im.resize((1024, H))
        a = w / h
        t = mat(f"book-title-{title}", (1, 1, 1), 0.55, image=book_title(title, color, a, size, squeeze, font, at, tuple(emblems)), emit="image" if shine else None, emit_strength=shine)
        out.append(mesh_obj("book-title", [(-w / 2 + .004, -d / 2 - .0008, .003), (w / 2 - .004, -d / 2 - .0008, .003),
                                           (w / 2 - .004, -d / 2 - .0008, h - .003), (-w / 2 + .004, -d / 2 - .0008, h - .003)],
                            [(0, 1, 2, 3)], t, [(0, 0), (1, 0), (1, 1), (0, 1)]))
    return out


def picture(w=0.9, h=0.6, image=None, mount=0.07, frame=0.022, depth=0.03, seed=11, mount_color=(0.42, 0.42, 0.44)):
    """A framed print hanging on a wall that faces -Y; origin at its middle, back on the wall."""
    fm = mat("frame-black", (0.05, 0.05, 0.055), 0.4)
    mm = mat(f"mount-{mount_color}", mount_color, 0.9)
    art = mat(f"art-{seed}", (1, 1, 1), 0.8, image=image or tex.abstract(seed, 640, max(64, int(640 * (h - 2 * mount) / (w - 2 * mount)))))
    out = []
    for n, sz, at in (("t", (w, depth, frame), (0, 0, h / 2 - frame / 2)), ("b", (w, depth, frame), (0, 0, -h / 2 + frame / 2)),
                      ("l", (frame, depth, h - 2 * frame), (-w / 2 + frame / 2, 0, 0)), ("r", (frame, depth, h - 2 * frame), (w / 2 - frame / 2, 0, 0))):
        out.append(box(f"frame-{n}", sz, (at[0], -depth / 2, at[2]), fm, .003))
    y = -depth * .35
    def quad(n, W, H, y, m):
        return mesh_obj(n, [(-W / 2, y, -H / 2), (W / 2, y, -H / 2), (W / 2, y, H / 2), (-W / 2, y, H / 2)], [(0, 1, 2, 3)], m,
                        [(0, 0), (1, 0), (1, 1), (0, 1)])
    out.append(quad("mount", w - frame, h - frame, y, mm))
    out.append(quad("art", w - 2 * frame - 2 * mount, h - 2 * frame - 2 * mount, y - .003, art))
    return out


def curtain(width, height, material, folds=9, depth=0.055, seed=3, gather=0.25, res=10):
    """A hanging curtain in soft pleats, facing -Y; origin at its bottom left corner."""
    r = np.random.default_rng(seed)
    ph = np.cumsum(0.7 + 0.6 * r.random(folds + 2)); ph = (ph - ph[0]) / (ph[folds] - ph[0])
    amp = 0.6 + 0.8 * r.random(folds + 2)
    xs = np.linspace(0, 1, folds * res + 1)
    k = np.interp(xs, ph[:folds + 1], np.arange(folds + 1))
    a = np.interp(xs, ph[:folds + 1], amp[:folds + 1])
    wob = r.random(4) * 6

    def fn(u, v):
        i = int(round(u * folds * res))
        t = k[i] * 2 * math.pi
        s = 1 - gather * 0.25 * v
        y = math.sin(t) * depth * a[i] * (0.75 + 0.25 * (1 - v)) + math.sin(v * 5 + wob[0] + u * 7) * 0.006
        x = u * width + math.sin(t * 2) * 0.012 + math.sin(v * 3 + wob[1]) * 0.006
        return (x * s + width * (1 - s) / 2, y, v * height)
    return grid("curtain", folds * res, 14, fn, material, (width * 1.5, height * 1.0))


def window(w, h, panes=2, frame=0.05, depth=0.09, material=None, glass=True, mull=0.045, split=None):
    """A black-framed window in the X-Z plane, facing -Y; origin at the bottom middle.
    `split` gives pane boundaries as fractions when they are not even. `glass` may be a material of your own."""
    m = material or mat("window-frame", (0.10, 0.10, 0.115), 0.5)
    out = [box("win-b", (w, depth, frame), (0, 0, frame / 2), m, .004), box("win-t", (w, depth, frame), (0, 0, h - frame / 2), m, .004),
           box("win-l", (frame, depth, h), (-w / 2 + frame / 2, 0, h / 2), m, .004), box("win-r", (frame, depth, h), (w / 2 - frame / 2, 0, h / 2), m, .004)]
    cuts = split or [i / panes for i in range(1, panes)]
    for c in cuts:
        out.append(box("win-m", (mull, depth * .8, h - frame), (-w / 2 + c * w, 0, h / 2), m, .003))
    # the glazing bead: a slim paler step round each pane that catches the light from outside
    bead = mat("window-bead", (0.27, 0.265, 0.33), 0.5)
    xs = [-w / 2 + frame] + [q for c in cuts for q in (-w / 2 + c * w - mull / 2, -w / 2 + c * w + mull / 2)] + [w / 2 - frame]
    t = min(.006, frame * .15)
    for a, b in zip(xs[::2], xs[1::2]):
        out += [box("win-bead", (t, depth * .5, h - 2 * frame), (x, -depth * .12, h / 2), bead) for x in (a + t / 2, b - t / 2)]
        out += [box("win-bead", (b - a, depth * .5, t), ((a + b) / 2, -depth * .12, z), bead) for z in (frame + t / 2, h - frame - t / 2)]
    if glass:
        g = mesh_obj("glass", [(-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, 0, h), (-w / 2, 0, h)], [(0, 1, 2, 3)], rain_glass() if glass is True else glass,
                     [(0, 0), (w, 0), (w, h), (0, h)])
        tag(g, light="none", fx="rainglass")
        g.visible_shadow = g.visible_diffuse = False
        out.append(g)
    return out


def rain_glass():
    """Cycles sees clear glass; the app draws drops and runs of rain on it."""
    return mat("rain-glass", (0.6, 0.62, 0.7), 0.05, alpha=0.06, fx="rainglass", double=True)


def backdrop(w, h, image, strength=1.0, name="backdrop"):
    """What is seen through a window: a glowing picture facing -Y, origin at its middle."""
    m = mat(f"{name}-{abs(hash(image)) % 9999}", (0, 0, 0), 1.0, emit="image", image=image, emit_strength=strength)
    o = mesh_obj(name, [(-w / 2, 0, -h / 2), (w / 2, 0, -h / 2), (w / 2, 0, h / 2), (-w / 2, 0, h / 2)], [(0, 1, 2, 3)], m,
                 [(0, 0), (1, 0), (1, 1), (0, 1)])
    return tag(o, light="none", part="vista", fx="backdrop")


# -- the room itself -----------------------------------------------------------------------------------


def room_shell(W, D, H=2.7, wall=None, floor=None, ceiling=None, right=None, left=None, back=None, front=None, skirting=None,
               skirt_h=0.09, uv=0.4, floor_uv=0.5, fill=True):
    """Floor, four inward-facing walls and a ceiling. Each wall may carry openings:
    right=[(y0, y1, z0, z1)], left=[...], back=[(x0, x1, z0, z1)], front=[...], in the room's own
    metres. Pass False to leave a wall out. Walls are one-sided, so the overview sees over them.
    With `fill`, core.ambient() light passes through walls and ceiling (see core.ghost)."""
    out = []
    f = mesh_obj("floor", [(-W / 2, -D / 2, 0), (W / 2, -D / 2, 0), (W / 2, D / 2, 0), (-W / 2, D / 2, 0)], [(0, 1, 2, 3)], floor)
    box_uv(f, floor_uv)
    out.append(f)
    c = mesh_obj("ceiling", [(-W / 2, -D / 2, H), (W / 2, -D / 2, H), (W / 2, D / 2, H), (-W / 2, D / 2, H)], [(3, 2, 1, 0)], ceiling or wall)
    box_uv(c, uv)
    out.append(tag(ghost(c, fill), part="shell"))

    def wall_with(name, L, P, holes):
        """P(s, z) -> xyz for s along the wall; faces wind so they look into the room."""
        def cuts(marks):
            """The marks, and enough between them that no panel is much over half a metre: a huge one beside the eye draws wrong."""
            m = sorted(marks)
            return [a + (b - a) * i / n for a, b in zip(m, m[1:]) for n in [max(1, round((b - a) / .6))] for i in range(n)] + [m[-1]]
        ss = cuts({-L / 2, L / 2, *[h[0] for h in holes], *[h[1] for h in holes]})
        zs = cuts({0, H, *[h[2] for h in holes], *[h[3] for h in holes]})
        v, fc, seen = [], [], {}

        def corner(s, z):
            if (s, z) not in seen:
                seen[s, z] = len(v); v.append(P(s, z))
            return seen[s, z]
        for a, b in zip(ss, ss[1:]):
            for p, q in zip(zs, zs[1:]):
                if any(h[0] - 1e-6 <= a and b <= h[1] + 1e-6 and h[2] - 1e-6 <= p and q <= h[3] + 1e-6 for h in holes):
                    continue
                fc.append((corner(a, p), corner(b, p), corner(b, q), corner(a, q)))
        o = mesh_obj(name, v, fc, wall)
        box_uv(o, uv)
        return o
    walls = {"back": (W, lambda s, z: (s, D / 2, z), back), "right": (D, lambda s, z: (W / 2, -s, z), right),
             "front": (W, lambda s, z: (-s, -D / 2, z), front), "left": (D, lambda s, z: (-W / 2, s, z), left)}
    for n, (L, P, holes) in walls.items():
        if holes is False:
            continue
        hs = list(holes or [])
        if n in ("right", "front"):
            hs = [(-b, -a, c0, d0) for a, b, c0, d0 in hs]
        out.append(ghost(wall_with(f"wall-{n}", L, P, hs), fill))
        if skirting:
            t = 0.014
            spans, cur = [], -L / 2
            for a, b, z0, _ in sorted(h for h in hs if h[2] < skirt_h):
                spans.append((cur, a)); cur = b
            spans.append((cur, L / 2))
            for a, b in spans:
                if b - a < 0.02:
                    continue
                p, q = P(a, 0), P(b, 0)
                mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
                inn = {"back": (0, -t / 2), "front": (0, t / 2), "right": (-t / 2, 0), "left": (t / 2, 0)}[n]
                size = (b - a, t, skirt_h) if n in ("back", "front") else (t, b - a, skirt_h)
                out.append(box(f"skirting-{n}", size, (mx + inn[0], my + inn[1], 0), skirting, .003, base=True))
    return out


def reveal(axis, at, span, z, depth, material):
    """The thickness of a wall around an opening. axis 'x' for a hole in the right (+X) or left
    wall (at = the wall's x, depth signed outward), 'y' for the back wall."""
    a, b = span; z0, z1 = z
    v, f = [], []
    ring = [(a, z0), (b, z0), (b, z1), (a, z1)]
    for d in (0, depth):
        for s, zz in ring:
            v.append((at + d, s, zz) if axis == "x" else (s, at + d, zz))
    for i in range(4):
        j = (i + 1) % 4
        f.append((i, j, j + 4, i + 4))
    o = mesh_obj("reveal", v, f, material)
    me = o.data
    c = Vector((at + depth / 2, (a + b) / 2, (z0 + z1) / 2) if axis == "x" else ((a + b) / 2, at + depth / 2, (z0 + z1) / 2))
    bm = bmesh.new(); bm.from_mesh(me); bm.normal_update()
    bad = [q for q in bm.faces if q.normal.dot(c - q.calc_center_median()) < 0]
    bmesh.ops.reverse_faces(bm, faces=bad)
    bm.to_mesh(me); bm.free()
    return ghost(o)


def candle(r=0.035, h=0.09, glass=True, light=0.6, lit=True):
    """A pillar candle with a flame, in a glass by default. Origin at the bottom."""
    wax = mat("wax", (0.86, 0.78, 0.68), 0.6, emit=(1.0, 0.72, 0.45), emit_strength=0.35)
    out = [lathe("candle", [(0, .002), (r * .92, .002), (r, .008), (r, h - .006), (r * .93, h), (r * .7, h - .004), (0, h - .008)], (0, 0, 0), wax, 28)]
    if lit:
        fl = lathe("flame", [(0, 0), (.0042, .004), (.0062, .011), (.0045, .022), (.0016, .032), (0, .037)], (0, 0, h + .002),
                   mat("flame", (1, 1, 1), 0.5, emit=(1.0, 0.76, 0.42), emit_strength=9, fx="flame"), 12)
        tag(fl, light="none", fx="flame", nolight=1)
        fl.visible_shadow = False
        out.append(fl)
        out.append(point("candle-light", (0, 0, h + .03), (1.0, 0.66, 0.36), light, 0.012))
    if glass:
        R, H2 = r * 1.28, h * 1.35
        g = lathe("candle-glass", [(0, .001), (R, .001), (R, H2), (R - .003, H2), (R - .003, .005), (0, .005)], (0, 0, 0),
                  mat("clear-glass", (0.8, 0.82, 0.88), 0.06, alpha=0.16, fx="glass", double=True), 32)
        tag(g, light="none", fx="glass"); g.visible_shadow = g.visible_diffuse = False
        out.append(g)
    return out
