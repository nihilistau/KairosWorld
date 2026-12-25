"""Other clothes for the people that are already made: dresses, nightwear, shorts, a robe.
kwpy -m people.outfits shannon sundress [more outfits]      writes $KW3D_OUT/wardrobe/<person>/<outfit>.glb

An outfit is a small file of its own: the garments, the shoes, and only that skin which shows outside them. The app hangs it on the
person's own skeleton and puts their first clothes away (ui/src/play/wardrobe.js). Everyone keeps their pose, for the
soles are as thick as those of the shoes the poses were made in."""

from __future__ import annotations

import hashlib
import os
import pickle
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull, cKDTree

from . import clothes as C, folds as F, shoes as S, skin, wardrobe as W
from .body import Body, cut
from .glb import GLB
from .hair import linear
from .make import Stage, person, squeeze
from .motion import clips
from .paint import mix, noise, rgb, smooth
from .pose import Rig, few
from .raster import normals
from .shade import occlusion, soften
from .tailor import CACHE, settle

OUT = Path(os.environ.get("KW3D_OUT", Path.home() / "w3d/out")) / "wardrobe"
# What each person's own model leaves bare: its neckline and cuffs (as their wear() has them), and its soles.
FIRST = {"shannon": (dict(drop=0.006, scoop=0.022), 1.99, "boot"), "lucia": (dict(drop=0.008, scoop=0.034), 1.99, "sneaker"),
         "john": (dict(drop=0.004, scoop=0.036), 1.50, "sneaker"), "player": (dict(drop=0.004, scoop=0.022), 1.58, "boot")}


# -- shapes --------------------------------------------------------------------------------------------------


def bodice(b, low, neck, sleeve=None, strap=0.135, vee=None, line=None, ease=0.006, sleeve_ease=0.010, smoothing=18, fall=0.4, taper=0.25):
    """The top of a dress, down to `low`. neck: neck_line's drop and scoop. sleeve: how far down the arm (None: bare arms, cut at
    `strap` metres from the middle). vee: how far below the throat a V goes. line: (front, back) heights below the shoulder of a straight-cut
    top held by straps. Returns the garment and what tells how far inside its edge a point of the body is."""
    m = C.Measures(b); sh = m.shoulder; k = m.k; pit = sh[1] - 0.115 * k

    def inside(p, W_):
        y, x = p[:, 1], np.abs(p[:, 0]); d = C.neck_line(m, p, **neck)
        front = p[:, 2] > m.neck[2] - 0.01
        if vee:
            top = m.neck[1] + 0.02; d = np.minimum(d, np.where(front & (y < top + 0.02), x * 0.94 - 0.012 - (0.098 * k) * ((y - (m.notch - vee)) / (top - m.notch + vee)).clip(-1, 1.2), 9))
        if sleeve is None:
            edge = strap * k + (sh[0] + 0.014 - strap * k) * smooth(sh[1] - 0.045 * k, pit, y) + 0.10 * smooth(pit + 0.004, pit - 0.05, y)
            d = np.minimum(d, edge - x)
        else:
            d = np.where(m.arm(W_) > 0.5, np.minimum(d, (sleeve - m.sleeve(p)) * 0.24), d)
        if line:
            cup = np.where(front, sh[1] - line[0] * k - 0.018 * np.exp(-(x / 0.03) ** 2) + 0.012 * np.exp(-((x - 0.085 * k) / 0.04) ** 2), sh[1] - line[1] * k)
            side = smooth(0.10 * k, 0.155 * k, x); cup = cup * (1 - side) + np.minimum(cup, pit - 0.012) * side
            d = np.minimum(cup - y, sh[0] + 0.12 - x)
        return d
    c = b.v[b.quads].mean(1); arm = m.arm(b.W)[b.quads].mean(1)
    faces = np.isin(b.region, ["torso", "head"]) & (c[:, 1] < m.neck[1] + 0.06) & (c[:, 1] > low - 0.05)
    faces &= (arm < 0.6) if sleeve is None else (np.abs(c[:, 0]) < 0.3) | (arm > 0.5)
    if sleeve is not None:                              # sleeves hang below `low` too
        faces |= (b.region == "torso") & (arm > 0.5)
    faces &= ~((b.region == "head") & (c[:, 2] > m.neck[2] + 0.06))
    g = C.region(b, faces); g.m = m; a = m.arm(g.W)
    g.trim(np.minimum(inside(g.rest, g.W), np.where(a > 0.5, 1, g.rest[:, 1] - low)))
    g.arm = m.arm(g.W); near = inside(g.rest, g.W)
    sl = m.sleeve(g.rest); room = np.interp(sl, [0, 1, 1.75, 1.97], np.broadcast_to(sleeve_ease, 4))
    g.ease((ease * (1 - g.arm) + room * g.arm) * (0.75 + near / 0.12).clip(0.75, 1), smoothing)
    C.hang(g, fall, taper)
    return g, inside


def straps(b, line, wide=0.0085):
    """The straps of a straight-cut top: two ribbons over the shoulders, lying on the skin."""
    m = C.Measures(b); sh, k = m.shoulder[1], m.k; c = b.v[b.quads].mean(1); faces = (b.region == "torso") & (np.abs(c[:, 0]) < 0.17) & (c[:, 1] > sh - 0.20) & (m.arm(b.W)[b.quads].mean(1) < 0.6)
    g = C.region(b, faces); g.v = g.rest.copy(); g.m = m; g.fine(0.0075); p = g.rest; low = np.where(p[:, 2] > m.neck[2] - 0.01, sh - line[0] * k - 0.016, sh - line[1] * k - 0.034)
    g.trim(np.minimum(wide - np.abs(np.abs(p[:, 0]) - 0.090 * k), p[:, 1] - low)); g.v = g.v + normals(g.v, g.tris) * 0.0050; g.arm = np.zeros(len(g.v)); h = C.Hem(g, thick=0.0040, deep=0.002, even=0); v, n = h.shape(g.v)
    return {"v": v, "n": n, "uv": np.tile([0.5, 0.5], (len(v), 1)), "tris": h.tris, "weights": few(h.W)}


def skirt(g, low, hem, room=0.012, flare=0.25, pleats=(0, 0.0), pencil=0.0, gather=0.0):
    """Go on from the bottom edge of a garment to a height `hem`: a tube round both legs. room: metres off the hips, flare: how much
    wider per metre down, pleats: (how many, how deep in metres at the hem), pencil: how far it closes in again (0..1)."""
    b, m = g.body, g.m; first, inv, _, _ = g.graph(); t = inv[g.tris]; v, rest, Wt = g.v[first], g.rest[first], g.W[first]
    e = g.edge(); e = e[(np.abs(rest[e, 1] - low) < 0.004) & (g.arm[first][e] < 0.4)]
    mid = b.at("upperleg01.L")[2] + 0.012; th = np.arctan2(v[e, 0], v[e, 2] - mid); o = np.argsort(th); e, th = e[o], th[o]; n = len(e); r0 = np.hypot(v[e, 0], v[e, 2] - mid)
    # the outline of hips and legs together, level by level, hollows bridged
    body = b.soft[np.unique(b.quads)]; Wb = b.W[np.unique(b.quads)]; on = m.arm(Wb) < 0.3; body, Wb = body[on], Wb[on]
    rows = int(np.ceil((low - hem) / 0.014)); Y = np.linspace(v[e, 1].mean(), hem, rows + 1)[1:]; U = np.stack([np.sin(th), np.cos(th)], 1); R = []; last = r0
    for y in Y:
        q = body[np.abs(body[:, 1] - y) < 0.016][:, [0, 2]] - [0, mid]; eq = ConvexHull(q).equations; d = eq[:, :2] @ U.T
        hull = np.where(d > 1e-6, -eq[:, 2:] / np.maximum(d, 1e-6), 9).min(0) + room
        wide = last + flare * (last > 0) * np.abs(np.diff(np.r_[Y[0] + 0.014, Y])).mean() - pencil * 0.004
        last = np.maximum(hull, wide); R.append(last)
    R = ndimage.gaussian_filter(np.array(R), (2.0, 1.5), mode=("nearest", "wrap")); down = np.linspace(0, 1, rows + 1)[1:][:, None]
    R = R + (r0 - R[:1]) * smooth(0.10, 0.0, (Y[0] - Y))[:, None] * 0.5
    if pleats[0]:
        r = np.random.default_rng(7); w = pleats[0] * (th + 0.16 * np.sin(3 * th + 1.0) + 0.07 * np.sin(7 * th)); R = R + pleats[1] * smooth(0.0, 0.8, down) * np.cos(w)[None] + pleats[1] * 0.25 * down * np.cos(2.0 * w + 0.7)[None]
    P = np.stack([np.sin(th) * R, np.repeat(Y[:, None], n, 1), mid + np.cos(th) * R], -1)
    # carried by the hips, then by both thighs, each side by its own; the middle by both
    names = b.sk["names"]; leg = {s: [k for k, x in enumerate(names) if x.startswith(("upperleg", "lowerleg", "foot")) and x.endswith(s)] for s in "LR"}; share = np.zeros((rows, 2, len(names)))
    for i, y in enumerate(Y):
        for j, s in enumerate("LR"):
            q = (np.abs(body[:, 1] - max(y, m.ankle + 0.05)) < 0.03) & (body[:, 0] * (1 if s == "L" else -1) > 0.02); w = Wb[q][:, leg[s]].mean(0); w /= w.sum() + 1e-9; share[i, j, leg[s]] = w
    hips = Wt[e].copy(); hips[:, leg["L"] + leg["R"]] = 0; hips = hips.mean(0, keepdims=True); hips /= hips.sum()
    x = P[..., 0]; left = smooth(-0.085, 0.085, x)[..., None]; to = share[:, None, 0] * left + share[:, None, 1] * (1 - left)
    k = (0.90 * smooth(m.hip + 0.02, m.hip - 0.20, Y))[:, None, None]; G = hips[None] * (1 - k) + to * k; own = smooth(0.09, 0.0, low - Y)[:, None, None]; G = Wt[e][None] * own + G * (1 - own)
    n0 = len(v); idx = np.concatenate([e[None], n0 + np.arange(rows * n).reshape(rows, n)]); a, c = idx[:-1], idx[1:]; a1, c1 = np.roll(a, -1, 1), np.roll(c, -1, 1)
    T = np.concatenate([np.stack([a, c, a1], -1).reshape(-1, 3), np.stack([a1, c, c1], -1).reshape(-1, 3)])
    g.v = np.concatenate([v, P.reshape(-1, 3)]); g.W = np.concatenate([Wt, G.reshape(-1, G.shape[-1])]); g.tris = np.concatenate([t, T])
    under = P.copy(); under[..., 0] += 1e-4 * np.arange(n) / n; g.rest = np.concatenate([rest, under.reshape(-1, 3)]); g.uv = np.zeros((len(g.v), 2)); g.arm = m.arm(g.W)
    g.skirt = low
    return g


def only_outward(g, k=14):
    """Body points a garment with a skirt may touch: the skin's, or under the skirt only what faces out, never the inside of the legs."""
    b, m = g.body, g.m; i = np.unique(b.quads[np.isin(b.region, ["torso", "feet", "hands", "head"])]); near = C.Garment.under(g, k)
    n = b.n[i]; mid = b.at("upperleg01.L")[2]; out = b.v[i] - [0, 0, mid]; out[:, 1] = 0; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    j = i[((n * out).sum(1) > 0.25) & (m.arm(b.W[i]) < 0.3)]; low = g.rest[:, 1] < g.skirt - 0.02
    near[low] = j[cKDTree(b.v[j]).query(g.rest[low], k=k)[1]]
    return near


def resettle(D, g, draped, thick, rounds=1, **k):
    """A skirt slides over the legs as it falls, so what lies under each point is looked up again where it came to rest, and it
    settles once more on that; what still dips into a leg is lifted out."""
    b, m = D.b, g.m; i = np.unique(b.quads[np.isin(b.region, ["torso", "feet"])]); mid = b.at("upperleg01.L")[2]
    out = b.v[i] - [0, 0, mid]; out[:, 1] = 0; out /= np.linalg.norm(out, axis=1, keepdims=True) + 1e-9
    j = i[((b.n[i] * out).sum(1) > 0.10) & (m.arm(b.W[i]) < 0.3) & (b.v[i, 1] < g.skirt + 0.12)]; low = smooth(g.skirt + 0.02, g.skirt - 0.04, g.rest[:, 1]); _, _, _, A = g.graph(); first = g.under(); res = {}
    for pose, x in draped.items():
        key = hashlib.sha1(pickle.dumps([x.round(5), thick, rounds, sorted(k.items()), 3])).hexdigest()[:16]; f = CACHE / f"again-{key}.npy"
        if f.exists():
            res[pose] = np.load(f); continue
        G = D.solved[pose]; B = D.rig.skin(b.soft, b.W, *G); N = D.rig.turn(D.soft_n, b.W, G[0]); H = D.rig.skin(g.v, g.W, *G); tree = cKDTree(B[j]); pin = smooth(g.skirt - 0.06, g.skirt + 0.02, g.rest[:, 1])

        def lift(x, times, gap):
            for _ in range(times):
                d, q = tree.query(x, k=8); w = 1 / (d + 0.004) ** 2; w /= w.sum(1, keepdims=True); n = (N[j[q]] * w[..., None]).sum(1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
                h = ((x - (B[j[q]] * w[..., None]).sum(1)) * n).sum(1); push = n * ((gap - h).clip(0, 0.02) * low * (d[:, 0] < 0.07))[:, None]; soft = push.copy()
                for _ in range(3):
                    soft = A @ soft
                x = x + np.where(np.abs(push).sum(1, keepdims=True) > 0, push, 0.7 * soft)
            return x
        for _ in range(rounds):
            x = lift(x, 12, thick * 0.8); near = np.where((low > 0.5)[:, None], j[tree.query(x, k=14)[1]], first); used, back = np.unique(near, return_inverse=True)
            x = settle(x, g.flat, g.tris, back.reshape(near.shape), thick, 0.3 * pin, B[used][None], N[used][None], x[None] * 1.0, rest=35, seat=W.SEATS.get(pose), **k)
        res[pose] = lift(x, 10, thick); np.save(f, res[pose])
    return res


# -- cloth ----------------------------------------------------------------------------------------------------


def flat(part):
    """Metres along and up each piece of a garment, as it was laid flat to be drawn on."""
    v, t, uv = part["rest"], part["tris"], part["uv"]; long = lambda x: np.linalg.norm(x[t[:, 1]] - x[t[:, 0]], axis=1); return uv * np.median(long(part["at"]) / long(uv).clip(1e-6))


def flowers(p, seed=3, size=0.050):
    """Small loose blossoms and leaves scattered over a print: 0..1 for petals, hearts and leaves."""
    out = [np.zeros(p.shape[:-1], np.float32) for _ in range(3)]
    q = p / size; cell = np.floor(q).astype(int)
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            c = cell + [i, j]; h = np.sin(c[..., 0] * 127.1 + c[..., 1] * 311.7 + seed) * 43758.5453; a = h - np.floor(h); h2 = np.sin(c[..., 0] * 269.5 + c[..., 1] * 183.3 + seed) * 28001.83; e = h2 - np.floor(h2)
            d = q - c - np.stack([0.25 + 0.5 * a, 0.25 + 0.5 * e], -1); rad = np.hypot(d[..., 0], d[..., 1]); an = np.arctan2(d[..., 1], d[..., 0]) + a * 6.28; big = 0.20 + 0.12 * e
            petal = smooth(big + 0.03, big - 0.02, rad / (0.68 + 0.32 * np.abs(np.cos(2.5 * an)))); out[0] = np.maximum(out[0], petal); out[1] = np.maximum(out[1], smooth(0.075, 0.05, rad))
            s = d - np.stack([np.cos(e * 6.28), np.sin(e * 6.28)], -1) * 0.36; x = s[..., 0] * np.cos(e * 6.28) + s[..., 1] * np.sin(e * 6.28); y = -s[..., 0] * np.sin(e * 6.28) + s[..., 1] * np.cos(e * 6.28); out[2] = np.maximum(out[2], smooth(1.1, 0.8, np.hypot(x / 0.13, y / 0.05)))
    return out


FABRIC = dict(cotton=dict(rough=0.92, folds=0.9), linen=dict(rough=0.95, folds=0.9), jersey=dict(rough=0.95, folds=0.8), satin=dict(rough=0.36, folds=1.0), velvet=dict(rough=0.80, folds=1.0), crepe=dict(rough=0.72, folds=0.9), towel=dict(rough=1.0, folds=0.8), denim=dict(rough=0.88, folds=1.0), sport=dict(rough=0.55, folds=0.8))


def cloth(b, part, colour, fabric="cotton", size=(1024, 1024), draw=None, prints=None, seams=(), shade=0.5):
    """The pictures of a garment: its weave, its print, seams drawn at places where a function of the point is 0. Returns (material's arguments)."""
    m = C.Measures(b); f = FABRIC[fabric]; c = W.Fabric(part, size, f["folds"], shade, flat=flat(part)); p = c.cut; h = np.zeros(c.on.shape)
    if draw:
        sheet = F.Sheet(c, m); draw(sheet); c.draw(sheet)
    col = np.broadcast_to(rgb(colour), (*c.on.shape, 3)).copy(); soft = noise(p, 0.05, 72, 2); grain = noise(p, 0.0018, 71, 2)
    if fabric == "linen":
        slub = noise(p, (0.05, 0.0012, 0.05), 73, 2) + noise(p, (0.0012, 0.05, 0.0012), 74, 2); col *= (1 + 0.07 * slub + 0.04 * soft)[..., None]; h += 0.00012 * slub
    elif fabric == "towel":
        loop = noise(p, 0.0030, 75, 2); col *= (1 + 0.16 * loop)[..., None]; h += 0.0010 * loop
    elif fabric == "denim":
        tw = np.sin((p[..., 0] + p[..., 1] + p[..., 2]) * 2 * np.pi / 0.0026); col = mix(col, rgb("a9bdd6"), 0.16 + 0.10 * tw * 0.5 + 0.14 * soft.clip(0, 1) + 0.10 * grain.clip(0, 1)); h += 0.0001 * tw
    elif fabric in ("satin", "sport"):
        col *= (1 + 0.02 * soft)[..., None]
    else:
        col *= (1 + 0.05 * grain + 0.04 * soft)[..., None]; h += 0.0001 * grain
    if prints:
        petals, heart, leaf = flowers(c.fill(c.a["flat"]), size=prints.get("size", 0.05)); col = mix(col, rgb(prints["leaf"]), 0.9 * leaf); col = mix(col, rgb(prints["petal"]), 0.95 * petals); col = mix(col, rgb(prints["heart"]), heart)
    for at in seams:
        d = np.abs(at(p, c.arm)); col = col * (1 - 0.30 * smooth(0.0018, 0.0004, d))[..., None]; h = h - 0.0007 * smooth(0.0032, 0, d)
    im, nm = c.image(col), c.normal_map(h)
    return dict(image=im, normal=nm, rough=f["rough"])


def band_round(D, part, y, wide, proud, colour, knot=False, n=96):
    """A belt: a strip round a finished garment at height y, made anew in every pose from the cloth it lies on."""
    v0 = part["rest"]; on = np.nonzero((np.abs(v0[:, 1] - y) < wide) & (part["arm"] < 0.4))[0]; c = np.array([0, D.b.at("spine04")[2] + 0.01]); at = np.linspace(-np.pi, np.pi, n, endpoint=False)
    a = np.arctan2(v0[on, 0], v0[on, 2] - c[1]); offs = np.linspace(-0.5, 0.5, 5) * wide; Ms = []
    for o in offs:
        M = np.exp(-(np.angle(np.exp(1j * (a - at[:, None]))) / 0.09) ** 2 - ((v0[on, 1] - y - o) / 0.010) ** 2) + 1e-9; Ms.append(M / M.sum(1, keepdims=True))
    Wt = few(np.concatenate([M @ part["weights"][on] for M in Ms])); from_ = S.grid(5, n)
    # Drawn tight, a belt spans the hollows of the cloth instead of following them: in every pose it runs along the
    # convex outline of the cloth at its height, faces included, or it would sink in wherever a fold stands out.
    tri = part["tris"][(np.abs(v0[part["tris"], 1] - y) < 2.5 * wide).all(1) & (part["arm"][part["tris"]] < 0.4).all(1)]; bits = np.array([(i, j, 4 - i - j) for i in range(5) for j in range(5 - i)]) / 4
    waves = np.stack([np.ones(n), np.sin(at), np.cos(at), np.sin(2 * at), np.cos(2 * at)], 1)

    def make(pose):
        q, nn = D.seen(part, pose); rows = [W.around((M @ q[on])[None], 4)[0] for M in Ms]; mid = rows[2]; side = np.abs(np.sin(at)) > 0.5
        o = (mid[side & (at > 0)].mean(0) + mid[side & (at < 0)].mean(0)) / 2; ex = mid[side & (at > 0)].mean(0) - mid[side & (at < 0)].mean(0); ex /= np.linalg.norm(ex)
        up = (rows[4] - rows[0]).mean(0); up -= ex * (up @ ex); up /= np.linalg.norm(up); ez = np.cross(ex, up)
        high = waves @ np.linalg.lstsq(waves, (mid - o) @ up, rcond=None)[0]; w = np.einsum("bk,tkx->tbx", bits, q[tri]).reshape(-1, 3) - o
        w = w[np.abs(w @ up - np.interp(np.arctan2(w @ ex, w @ ez), at, high, period=2 * np.pi)) < 0.5 * wide + 0.004]; flat = np.stack([w @ ex, w @ ez], 1); h = ConvexHull(flat).equations
        ray = np.stack([np.sin(at), np.cos(at)], 1); d = ray @ h[:, :2].T; far = np.where(d > 1e-6, -h[:, 2] / np.maximum(d, 1e-6), np.inf).min(1); far = W.around(np.maximum(far, W.around(far[None, :, None], 3)[0][:, 0])[None, :, None], 10)[0]
        out = ray[:, :1] * ex + ray[:, 1:] * ez; ns = [out] * 5
        x = np.concatenate([o + out * (far + proud * e) + up * (high[:, None] + f) for f, e in zip(offs, (-0.6, 0.9, 1.0, 0.9, -0.6))]); nm = normals(x, from_)
        if (nm * np.concatenate(ns)).sum() < 0:
            nm = -nm
        return D.kept(x, nm, Wt, pose)
    v, nn = make("stand"); flip = (np.cross(v[from_[:, 1]] - v[from_[:, 0]], v[from_[:, 2]] - v[from_[:, 0]]) * nn[from_[:, 0]]).sum() < 0
    out = {"v": v, "n": nn, "tris": from_[:, ::-1] if flip else from_, "uv": W.sheet(v.reshape(5, n, 3)), "weights": Wt, "morphs": {}, "color": np.tile(linear(colour), (len(v), 1)) * np.repeat([0.6, 1, 1.05, 1, 0.6], n)[:, None]}
    for k in part["morphs"]:
        a, b_ = make(k[4:]); out["morphs"][k] = (a - v, b_ - nn)
    return out


# -- feet ------------------------------------------------------------------------------------------------------


def footwear(b, kind, lift, colour, sole_colour):
    """Sandals (two straps), slippers (one broad band) or flats, on soles `lift` thick."""
    parts = []; K = dict(S.KINDS["sneaker"], lift=lift, room=0.0045)
    for side in "LR":
        f = S.Foot(b, side, K["tip"]); v, t = S.sole(f, K, "boot" if kind == "pump" else "sneaker")
        if kind == "pump":
            hv, ht = S.heel_block(f, K); ht = ht[:, ::-1] if S.volume(hv, ht) * S.volume(v, t) < 0 else ht; t = np.concatenate([t, ht + len(v)]); v = np.concatenate([v, hv])
        if S.volume(v, t) < 0:
            t = t[:, ::-1]
        z = (v - f.heel) @ f.ax / f.L; toe = smooth(0.64, 0.80, z); w = np.zeros((len(v), len(b.sk["names"]))); w[:, b.bone(f"foot.{side}")] = 1 - toe; w[:, b.bone(f"toe.{side}")] = toe
        parts.append({"v": v, "n": normals(v, t), "uv": np.zeros((len(v), 2)), "tris": t, "weights": w, "color": np.tile(linear(sole_colour), (len(v), 1)) * (0.6 + 0.4 * smooth(-lift, -lift * 0.4, v[:, 1]))[:, None]})
        c = b.v[b.quads].mean(1); sg = 1 if side == "L" else -1; faces = np.isin(b.region, ["feet", "torso"]) & (c[:, 1] < 0.13) & (c[:, 0] * sg > 0)
        zs = lambda p: (p - f.heel) @ f.ax / f.L
        bands = {"sandal": [lambda p: 0.016 - np.abs(zs(p) - 0.70 - 0.10 * (p[:, 1] - 0.03)) * f.L * 0.9, lambda p: 0.009 - np.abs(p[:, 1] - 0.083 - 0.10 * (zs(p) - 0.2) * f.L)],
                 "slipper": [lambda p: 0.045 - np.abs(zs(p) - 0.66) * f.L * 0.85], "pump": [lambda p: np.maximum(0.020 + 0.26 * (zs(p) - 0.60) - 0.5 * (p[:, 1] - 0.036), np.minimum(0.040 + 0.030 * smooth(0.14, 0.0, zs(p)) - p[:, 1], 1))]}[kind]
        for keep in bands:
            g = C.region(b, faces); g.v = g.rest.copy(); g.m = C.Measures(b); g.fine(0.006); g.trim(keep(g.rest)); g.ease(0.0038 if kind != "slipper" else 0.006, 6); first, inv, _, A = g.graph()
            h = C.Hem.__new__(C.Hem); g.arm = np.zeros(len(g.v)); h.__init__(g, thick=0.0022, deep=0.004, even=3); v, n = h.shape(g.v[first]); under = v[:, 1] < 0.002
            v[under, 1] = np.maximum(v[under, 1], -0.004)
            parts.append({"v": v, "n": n, "uv": np.zeros((len(v), 2)), "tris": h.tris, "weights": few(h.W), "color": np.tile(linear(colour), (len(v), 1))})
    return W.merge(parts)


# -- what there is to wear ---------------------------------------------------------------------------------------


def armholes(m, strap):
    """The round edges a sleeveless top leaves for the arms."""
    c = m.shoulder - [0, 0.055 * m.k, 0]
    return [W.Line(lambda p, arm, g=g: (p[:, 0] * g > strap * m.k - 0.012) & (p[:, 1] > m.shoulder[1] - 0.16 * m.k), lambda p: np.arctan2(p[:, 2] - c[2], p[:, 1] - c[1]), waves=4, reach=0.025) for g in (1, -1)]


def dress(b, D, stage, name, hem, neck, colour, fabric, waist=None, low=None, want=6500, hold_low=0.0, bend=0.03, draw=None, prints=None, belt=None, gravity=6.0, cling=0.8, cut_=None, skirt_=None, extra=None, material="dress", **shape):
    m = C.Measures(b); low = m.hip + 0.015 if low is None else low
    g, inside = bodice(b, low, neck, **shape); skirt(g, low, hem, **(skirt_ or {}))
    g.fine(0.0095, cut_); g.under = lambda k=14: only_outward(g, k)
    near = inside(g.rest, g.W); near = np.where(g.rest[:, 1] < low + 0.02, 9, near); torso = g.arm < 0.5; sl = m.sleeve(g.rest); bare = shape.get("sleeve") is None
    hold = 0.45 * smooth(0.035, 0.0, near) * torso * (g.rest[:, 1] > m.shoulder[1] - 0.20) + 0.02 * ~torso + (0.05 * smooth(m.waist + 0.06, m.waist, g.rest[:, 1]) * smooth(low - 0.02, m.waist, g.rest[:, 1]) if waist else 0) + hold_low * smooth(low + 0.02, low - 0.05, g.rest[:, 1]) + 0.0008 * smooth(low - 0.10, low, g.rest[:, 1])
    if shape.get("line"):
        hold = np.maximum(hold, 0.6 * smooth(m.shoulder[1] - 0.15, m.shoulder[1] - 0.10, g.rest[:, 1]))
    d = D.drape(g, f"{b.P.__name__.split('.')[-1]}-{name}", hold, thick=0.0052, bend=bend, cling=cling, gravity=gravity, rest=110, self_=0.007 if not bare else 0.0)
    d = resettle(D, g, d, 0.0052, bend=bend, cling=cling, gravity=gravity)
    lines = [W.Line(lambda p, arm: (p[:, 1] < hem + 0.02) & (arm < 0.4), lambda p: np.arctan2(p[:, 0], p[:, 2] - W.hem_middle(m) + 0.02), waves=14, reach=0.03)]
    if not bare:
        lines += W.cuffs(m, shape["sleeve"])
    elif not shape.get("line"):
        lines += armholes(m, shape.get("strap", 0.135))
    if not shape.get("line") and not shape.get("vee"):
        lines.append(W.neckline(m, **neck))
    part = D.finish(g, d, want, lambda g, p, arm: np.where((arm > 0.5) & (p[:, 1] > 0), 2 + 2 * (p[:, 0] > 0) + (np.abs(m.round_arm(p)) < np.pi / 2), p[:, 2] > m.shoulder[2] * 0 + W.hem_middle(m) - 0.035), stiff=np.maximum(W.rounded(b, g.rest, g.arm), 0.95 * smooth(m.hip - 0.26, m.hip - 0.17, g.rest[:, 1]) * smooth(m.hip + 0.03, m.hip - 0.06, g.rest[:, 1])), lines=lines, thick=0.0022)
    seams = [lambda p, arm: np.where(arm < 0.4, p[..., 1] - hem - 0.022, 9)]
    if waist:
        seams.append(lambda p, arm: np.where(arm < 0.4, p[..., 1] - waist, 9))
    if shape.get("sleeve"):
        seams.append(lambda p, arm: np.where(p[..., 1] > m.shoulder[1] - 0.11, W.armhole(m, p), 9))
    stage.add(name, part, 0.75, material=material, double=True, **cloth(b, part, colour, fabric, draw=draw, prints=prints, seams=seams))
    if shape.get("line"):
        ribbon = straps(b, shape["line"]); ribbon["color"] = np.tile(linear(colour), (len(ribbon["v"]), 1)); stage.add(name + "-straps", ribbon, 0.5, material="dress-trim", rough=FABRIC[fabric]["rough"])
    if belt:
        stage.add(name + "-belt", band_round(D, part, belt["y"], belt["wide"], 0.004, belt["colour"]), 0.5, material=belt.get("material", "belt"), rough=belt.get("rough", 0.8))
    return lambda p, W_: np.where(p[:, 1] > low, np.where(m.arm(W_) > 0.5, (shape["sleeve"] - m.sleeve(p)) * 0.24 if not bare else -1, inside(p, W_)), np.where(m.arm(W_) > 0.3, -1 if bare else (shape["sleeve"] - m.sleeve(p)) * 0.24, (p[:, 1] - hem) * (0.3 if (skirt_ or {}).get("flare", 0) > 0.1 else 1.0)))


def two_piece(b, D, stage, top, legs, top_fabric, leg_fabric, leg_hem, waist=None, hem=None, sleeve=0.35, strap=None, vee=None, neck=None, ease=0.011, sleeve_ease=0.010, room=(0.010, 0.014, 0.018), fall=0.7, taper=0.05, draw=None, want=(5000, 5000), stripe=None, skirt_=None):
    """A top over shorts, trousers or a skirt."""
    who = b.P.__name__.split(".")[-1]; m = C.Measures(b); waist = m.hip + 0.085 if waist is None else waist; hem = m.hip - 0.02 if hem is None else hem; neck = neck or dict(drop=0.004, scoop=0.03)
    j = C.jeans(b, waist, leg_hem, ease=room, smooth=14).fine(0.0100, C.leg_cut(0.02)); y = j.rest[:, 1]
    jd = D.drape(j, f"{who}-legs", 0.06 * smooth(waist - 0.06, waist - 0.02, y) + 0.006, thick=0.0055, bend=0.05, cling=1.0)
    t, inside = bodice(b, hem, neck, sleeve=sleeve, strap=strap, vee=vee, ease=ease, sleeve_ease=sleeve_ease, smoothing=22, fall=fall, taper=taper); t.fine(0.0100, C.cloth_cut(body=0.03, girth=0.03, sleeve=0.0 if sleeve is None or sleeve < 1 else 0.10))
    near = inside(t.rest, t.W); near = np.where(t.rest[:, 1] < hem + 0.02, 9, near); torso = t.arm < 0.5
    td = D.drape(t, f"{who}-top", 0.35 * smooth(0.030, 0.0, near) * torso * (t.rest[:, 1] > m.shoulder[1] - 0.20) + 0.02 * ~torso + 0.002, thick=0.0058 + C.lap(t, j, 0.005), bend=0.03, cling=1.2, self_=0.0)
    jd = D.beneath(j, jd, t, td)
    jp = D.finish(j, jd, want[1], W.leg_panels, lines=W.trouser(m, waist, leg_hem)[:2])
    stage.add("legs", jp, 0.8, double=True, **cloth(b, jp, legs, leg_fabric, seams=[lambda p, arm: p[..., 1] - leg_hem - 0.02, lambda p, arm: np.where(p[..., 1] < m.hip + 0.03, np.abs(np.abs(W.leg_round(b, p)[0]) - 92) * 0.0013, 9)]))
    lines = [W.bottom(m, hem, lie=0.030)] + (W.cuffs(m, sleeve) if sleeve is not None else armholes(m, strap)) + ([] if vee else [W.neckline(m, **neck)])
    tp = D.finish(t, td, want[0], W.top_panels, stiff=W.rounded(b, t.rest, t.arm), lines=lines)
    seams = [lambda p, arm: np.where(arm < 0.4, p[..., 1] - hem - 0.02, 9)] + ([lambda p, arm: np.where(p[..., 1] > m.shoulder[1] - 0.11, W.armhole(m, p), 9), lambda p, arm: np.where(arm > 0.5, (m.sleeve(p) - sleeve + 0.07) * 0.24, 9)] if sleeve is not None else [])
    if vee:
        seams.append(lambda p, arm: np.where((p[..., 2] > m.neck[2]) & (p[..., 1] < m.notch - vee + 0.01) & (arm < 0.4), p[..., 0], 9))
    stage.add("top", tp, 0.8, double=True, **cloth(b, tp, top, top_fabric, draw=draw or (lambda s: F.torso(s, 4, m.waist, m.shoulder[1] - 0.13, m.k, deep=0.0030, wide=0.014, drape=4)), seams=seams))
    return lambda p, W_: np.where(m.arm(W_) > 0.5, (sleeve - m.sleeve(p)) * 0.24 if sleeve is not None else -1, np.where(p[:, 1] > hem + 0.05, inside(p, W_), np.where(m.arm(W_) > 0.3, -1, p[:, 1] - leg_hem)))


def made(b, D, stage, outfit):
    """Put an outfit on. Returns (how far inside the clothes a point of the skin is, footwear)."""
    m = C.Measures(b); k = m.k; knee = m.knee; sh = m.shoulder[1]; waist = m.waist - 0.005; hips = m.hip + 0.015
    if outfit == "sundress":
        return dress(b, D, stage, "sundress", knee + 0.045, dict(drop=0.02, scoop=0.09), "e9dcc0", "cotton", waist=waist, line=(0.072, 0.13), ease=0.0045, fall=0.15, taper=0.6, skirt_=dict(room=0.018, flare=0.42, pleats=(13, 0.016)),
                     low=waist - 0.02, prints=dict(petal="c9553f", heart="e9b84a", leaf="5d7a4a"), draw=lambda s: F.gathers(s, 5, waist - 0.075, waist - 0.005, 0.13, deep=0.0026, n=13)), ("sandal", "8a5a38", "b08d62")
    if outfit == "black-dress":
        return dress(b, D, stage, "black-dress", knee + 0.115, dict(drop=0.030, scoop=0.070), "17161a", "crepe", strap=0.118, ease=0.0045, fall=0.12, taper=0.8, skirt_=dict(room=0.017, flare=0.03, pencil=0.0),
                     draw=lambda s: F.torso(s, 3, waist, sh - 0.13, k, deep=0.0022, wide=0.014, drape=3, sides=0.3)), ("pump", "131216", "0c0b0d")
    if outfit == "nightie":
        return dress(b, D, stage, "nightie", knee + 0.090, dict(drop=0.02, scoop=0.09), "9fb0c6", "satin", line=(0.070, 0.13), ease=0.009, fall=0.85, taper=0.0, skirt_=dict(room=0.024, flare=0.22, pleats=(9, 0.012)), bend=0.015, cling=0.4), ("slipper", "d8d2c8", "c4bdb2")
    if outfit == "maxi-dress":
        return dress(b, D, stage, "maxi-dress", m.ankle + 0.045, dict(drop=0.020, scoop=0.03), "5f7a5e", "linen", waist=waist, strap=0.125, vee=0.085, ease=0.006, fall=0.2, taper=0.5, low=waist - 0.02, want=7500, skirt_=dict(room=0.020, flare=0.20, pleats=(11, 0.016)),
                     belt=dict(y=waist, wide=0.030, colour="8a5a38"), draw=lambda s: F.gathers(s, 5, waist - 0.075, waist - 0.005, 0.13, deep=0.0024, n=11)), ("sandal", "8a5a38", "b08d62")
    if outfit == "robe":
        return dress(b, D, stage, "robe", knee - 0.04, dict(drop=0.018, scoop=0.02), "e4ded2", "towel", waist=waist, sleeve=1.72, vee=0.13, ease=0.013, sleeve_ease=0.024, fall=0.6, taper=0.2, bend=0.08, want=8000, skirt_=dict(room=0.026, flare=0.12, pleats=(6, 0.010)),
                     belt=dict(y=waist, wide=0.045, colour="d6cfc1", material="dress", rough=1.0), draw=lambda s: F.sleeves(s, 9, deep=0.004, wide=0.016, cuff=1.6, rings=2)), ("slipper", "efeae0", "d8d2c6")
    if outfit == "tee-and-shorts":
        return two_piece(b, D, stage, "e8e4da" if b.P.__name__.endswith(("shannon", "lucia")) else "7d93a6", "4d6a8c" if b.P.__name__.endswith(("shannon", "lucia")) else "8a7c62", "jersey", "denim" if b.P.__name__.endswith(("shannon", "lucia")) else "cotton", knee + (0.20 if b.P.__name__.endswith(("shannon", "lucia")) else 0.05), room=(0.012, 0.022, 0.03)), ("sandal", "6b4a33", "3a302a")
    if outfit == "pyjamas":
        return two_piece(b, D, stage, "a9b6cc", "a9b6cc", "satin", "satin", m.ankle + 0.035, sleeve=1.80, vee=0.075, hem=m.hip - 0.05, neck=dict(drop=0.012, scoop=0.02), ease=0.014, sleeve_ease=0.018, room=(0.014, 0.024, 0.030), draw=lambda s: (F.sleeves(s, 9, deep=0.004, wide=0.014, cuff=1.7, rings=3), F.torso(s, 4, m.waist, sh - 0.13, k, deep=0.003, wide=0.015))), ("slipper", "6f7c96", "4d5566")
    if outfit == "gym-wear":
        women = b.P.__name__.endswith(("shannon", "lucia"))
        return (two_piece(b, D, stage, "c2607a", "24262e", "sport", "sport", m.ankle + 0.05, sleeve=None, strap=0.125, hem=m.hip + 0.03, waist=m.hip + 0.11, neck=dict(drop=0.022, scoop=0.05), ease=0.006, fall=0.35, taper=0.2, room=(0.0035, 0.004, 0.0045)) if women else
                two_piece(b, D, stage, "3d4654", "1f2229", "sport", "sport", knee + 0.03, sleeve=0.40, ease=0.012, room=(0.014, 0.030, 0.04))), ("sneaker", "dcd8d1", "f0ece4")
    if outfit == "swimwear":
        women = b.P.__name__.endswith(("shannon", "lucia"))
        return two_piece(b, D, stage, "2f6f86" if women else "e6e0d2", "16384a" if women else "c96a45", "sport", "sport", knee + (0.24 if women else 0.09), sleeve=0.42, hem=m.hip + (0.03 if women else -0.02), waist=m.hip + 0.10, ease=0.005 if women else 0.010, fall=0.2 if women else 0.7, taper=0.3 if women else 0.05, room=(0.005, 0.006, 0.007) if women else (0.012, 0.028, 0.036)), ("sandal", "2b2d33", "3a3c44")
    if outfit == "knit-and-trousers":
        return two_piece(b, D, stage, "7a3f3c", "56503f", "jersey", "cotton", m.ankle + 0.02, sleeve=1.95, ease=0.013, sleeve_ease=0.014, neck=dict(drop=0.006, scoop=0.02), room=(0.010, 0.016, 0.018), draw=lambda s: (F.sleeves(s, 4, deep=0.0042, wide=0.013, cuff=1.78), F.torso(s, 6, m.waist, sh - 0.12, k, deep=0.0034, wide=0.015))), ("sneaker", "cfcac2", "dcd8d1")
    raise SystemExit(f"no outfit called {outfit}")


# -- the file ---------------------------------------------------------------------------------------------------


def body_uv(uv):
    """The whole body on one sheet: the trunk with its limbs above, hands and feet below."""
    u, v = uv[:, 0], uv[:, 1]; low = v < 0.2
    return np.where(low[:, None], np.stack([u.clip(0, 0.8) / 0.8, 1 - v / 0.2 * 0.30], 1), np.stack([u / 0.80, (1 - v) / 0.8 * 0.69], 1)).clip(0.001, 0.999)


def build(who, outfit, quick=False):
    P = person(who); b = Body(P); line, cuff, first = FIRST[who]; lift = S.KINDS[first]["lift"]; stage = Stage(); m = C.Measures(b)
    k = smooth(m.hip + 0.04, m.hip - 0.06, b.v[:, 1])[:, None]; b.soft = b.soft * (1 - k) + b.v * k       # bare legs show, so cloth must rest on them as they are
    rig = Rig(b, lift); D = W.Dresser(b, rig, clips(rig, P.MANNER), quick)
    inside, (kind, colour, sole) = made(b, D, stage, outfit)
    d = inside(b.v, b.W); d = np.where(b.v[:, 1] < 0.16, np.minimum(d, 0.02), d)
    if kind == "sneaker":
        pair, _, leather = S.shoes(b, "sneaker", colour, sole); up = lift - S.KINDS["sneaker"]["lift"]; pair["v"][:, 1] += -up * 0
        stage.add("shoes", W.merge([pair, S.shaft(b, 0.10, 0.002, "e4e0da")]), 0.8, **leather); d = np.where(np.isin(np.arange(len(b.v)), np.unique(b.quads[b.region == "feet"])), 1, d)
    else:
        stage.add("shoes", footwear(b, kind, lift, colour, sole), 0.7, rough=0.7 if kind != "slipper" else 0.95)
    # the skin that shows, sunk a little where it goes in under an edge; the neck goes on under the face's own
    q = b.quads; c = b.v[q].mean(1); old = C.neck_line(m, b.v, **line); bare = (d[q].min(1) < 0.030)
    neck = (b.region == "head") & (old[q].max(1) > -0.012) & (c[:, 1] < m.neck[1] + 0.06)
    show = (np.isin(b.region, ["torso", "hands", "feet"]) | neck) & bare
    was = b.v; b.v = b.v - b.n * (0.012 * smooth(-0.001, 0.020, d))[:, None]
    patch = skin.patch(b, show, body_uv); im = skin.paint_skin(b, patch, P.SKIN, size=(1536, 1536)); b.v = was
    stage.add("skin", patch, 0.75, (0.68, 0.95, 1.0), rough=0.52, image=im)
    g = GLB(); sk = b.sk; g.skeleton(sk["names"], sk["parent"], sk["head"]); made_ = {}
    for (name, part, shadow, tint, mat), o in zip(stage.items, occlusion([p for _, p, *_ in stage.items])):
        o = np.clip((o - 0.12) / 0.80, 0, 1)
        if any(x.startswith("fit-") for x in part.get("morphs") or {}):
            o = np.maximum(soften(o, part), 0.4)
        shade = 1 - shadow * (1 - o); col = np.stack([shade ** t for t in tint], 1); part["color"] = part["color"] * col if part.get("color") is not None else col
        mat = dict(mat); mn = mat.pop("material", name)
        if mn == "dress" and mn in made_:
            mn = "dress-trim"
        made_.setdefault(mn, None); made_[mn] = made_[mn] if made_[mn] is not None else g.material(mn, **mat)
        g.mesh(name, part, made_[mn]); print(name, len(part["tris"]), end="  ")
    print(); to = OUT / who; to.mkdir(parents=True, exist_ok=True); raw = to / f"{outfit}-raw.glb"; g.write(raw)
    squeeze(raw, to / f"{outfit}.glb")
    return raw


WOMEN = ("sundress", "black-dress", "nightie", "maxi-dress", "tee-and-shorts", "pyjamas", "robe", "gym-wear", "swimwear")
MEN = ("tee-and-shorts", "knit-and-trousers", "pyjamas", "robe", "gym-wear", "swimwear")


def main():
    names = [a for a in sys.argv[1:] if a[0] != "-"]; who = names[0]
    for outfit in names[1:] or (WOMEN if who in ("shannon", "lucia") else MEN):
        raw = build(who, outfit, next((a[8:].split(",") for a in sys.argv if a.startswith("--poses=")), "--quick" in sys.argv))
        if "--raw" not in sys.argv:
            raw.unlink()


if __name__ == "__main__":
    main()
