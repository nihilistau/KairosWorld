"""Short hair: tufts that grow away from the whorl on the crown, combed one way on top, close at the
sides and nape. Each tuft is one curved strip of fine strands; loose single hairs break the outline."""

from __future__ import annotations

import numpy as np

from .hair import Locks, hairline, linear, roots
from .paint import mix, smooth


def comb(head, p, whorl, lean, lift=0.45, down=0.9):
    """The way hair lies at points on or over the scalp: away from the whorl; on top it leans one way, at the
    sides it hangs. lift: how much the hair over the forehead is brushed up."""
    _, n = head.lift(p); away = p - whorl; away /= np.linalg.norm(away, axis=1, keepdims=True) + 1e-3
    up = smooth(0.030, 0.085, p[:, 1] - head.eye[1])[:, None]
    fore = smooth(0.045, 0.090, p[:, 2] - head.mid[2])[:, None] * smooth(0.030, 0.055, p[:, 1] - head.eye[1])[:, None]
    d = away * 0.8 * (1 - 0.8 * fore) + np.asarray(lean) * (up + (0.8 + 0.2 * up - up) * fore) + np.array([0, -down, 0]) * (1 - up) * (1 - fore) + np.array([0, lift, -0.4 * lift]) * fore
    d = d - (d * n).sum(1, keepdims=True) * n
    return d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6)


def grow(head, p, field, length, ride, kick, bend, step=0.005):
    """Walk every tuft over the head: ride: how high it stands (m); kick: how far its tip leaves that height;
    bend: how it curves sideways (radians over its length). Returns (path, outward directions) per tuft."""
    n = len(p); d = field(p); h, out = head.lift(p); q = p - out * (h + 0.001)[:, None]; path, outs = [q], [out]
    for k in range(int(length.max() / step)):
        t = (k + 1) * step / length; a = (bend * step / length)[:, None]
        side = np.cross(out, d); d = d * 0.72 + field(q) * 0.28; d = d + side * a; d /= np.linalg.norm(d, axis=1, keepdims=True)
        q = q + d * step; h, out = head.lift(q)
        want = 0.001 + ride * smooth(0, 0.45, t) + kick * np.clip(t - 0.55, 0, 1) ** 2 * 5
        q = q + out * ((want - h) * np.where(want > h, 0.8, 0.5))[:, None]
        path.append(q); outs.append(out)
    path, outs = np.array(path).transpose(1, 0, 2), np.array(outs).transpose(1, 0, 2)
    return [(path[i, :int(length[i] / step) + 1], outs[i, :int(length[i] / step) + 1]) for i in range(n)]


def crop(head, line, tones, whorl, lean, top=(0.055, 0.085), sides=(0.012, 0.022), volume=0.016, flank=0.004, front=0.0, kick=0.006, tousle=0.25,
         turn=0.5, lift=0.45, forehead=0.0, seed=1, gap=0.0095, width=0.0070, singles=200, bleach=0.5, rootdark=0.55):
    """A man's cut, as Locks. tones: (sides, dark, mid, light); whorl: (toward his left, back) from the middle of the head,
    metres; lean: the way the top is pushed; top / sides: lengths; volume / flank: how high it stands there;
    front: extra height over the forehead; kick: how far tips leave the shape; tousle: how much tufts disagree;
    turn: how much they curl; lift: how far the front is brushed up; forehead: share of the front tufts that fall onto it;
    bleach: how light the tips get; rootdark: brightness at the roots."""
    r = np.random.default_rng(seed); K = Locks(head); low, dark, mid, light = (linear(c) for c in tones); lean = np.asarray(lean, float)
    w = np.array([[whorl[0], head.top + 0.005, head.mid[2] - whorl[1]]]); eye = head.eye[1]
    for layer, (g, high, dim) in enumerate(((gap * 1.05, 0.40, 0.55), (gap, 0.72, 0.80), (gap * 1.02, 1.0, 1.0), (0.0062, 1.0, 1.0))):
        p = roots(head, line, g, seed=seed + layer); up = smooth(0.012, 0.062, p[:, 1] - eye + 0.02 * smooth(0.0, -0.08, p[:, 2] - head.mid[2])); close = layer == 3
        p, up = (p[up < 0.45], up[up < 0.45]) if close else (p[up > 0.12], up[up > 0.12]); n = len(p)
        fore = smooth(0.03, 0.085, p[:, 2] - head.mid[2]) * up; falls = (r.random(n) < forehead) & (fore > 0.75) & (layer > 0)
        rim = smooth(0.012, 0.001, hairline(head, p, line)) * (1 - up)      # hair thins out toward its edge
        near = smooth(0.012, 0.004, hairline(head, p, line)) * up             # and starts fine along the forehead
        jitter = r.normal(0, tousle, (n, 3)) * (0.3 + 0.7 * up[:, None])
        field = lambda q: comb(head, q, w, lean, lift) + jitter + np.where(falls, 1.0, 0.0)[:, None] * [0.25 * np.sign(lean[0]), -0.9, 0.3]
        long = r.uniform(*sides, n) * (1 - up ** 1.5) + r.uniform(*top, n) * up ** 1.5
        long = np.where(falls, long * 0.85, long)
        stand = (flank * (0.5 + 0.5 * high) * (1 - up) + volume * up * r.uniform(0.75, 1.1, n) + front * fore) * (high if not close else 1); stand = np.where(falls, stand * 0.6, stand)
        tips = np.maximum(-0.2, r.normal(0.4, 0.6, n)) * kick * (0.15 + 0.85 * up) * (layer > 0); tips = np.where(falls, -0.002, tips)
        for i, (q, out) in enumerate(grow(head, p, field, long, stand, tips, r.normal(0, turn, n))):
            if len(q) < 3:
                continue
            seg = int(np.interp(long[i], [0.012, 0.03, 0.08], [2, 4, 7])); t = np.linspace(0, 1, seg + 1); tint = r.random() ** (1.4 if layer < 2 else 0.9)
            base = mix(low, dark, up[i]); body = mix(low, mix(mid, light, tint * (0.35 + 0.65 * (layer == 2))), 0.25 + 0.75 * up[i])
            c = base + (body - base) * smooth(0.05, 0.60, t)[:, None]; c = c + (light - c) * (bleach * tint * up[i] * smooth(0.45, 1.0, t))[:, None]; c = c * (r.uniform(0.80, 1.16) * (dim * up[i] + 1 - up[i]) * (1 - (1 - rootdark) * up[i] * smooth(0.35, 0.0, t)))[:, None]
            if close:
                K.add(q, 0.0060 * (1 - 0.45 * rim[i]) * r.uniform(0.7, 1.25), c, r.integers(0, 4) if r.random() < 0.3 * (1 - rim[i]) else r.integers(4, 6 + (rim[i] > 0.5)), segments=seg, tip=0.4, root=0.45, out=out, bulge=0.15, begin=0.02)
                continue
            side = np.cross(np.gradient(q, axis=0), out); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9; far = np.linspace(0, 1, len(q))[:, None]
            for j in range(1 if layer == 0 else 2):             # a tuft is a few narrow strips that part toward their tips
                q2 = q + side * (width * (0.45 * (2 * j - 1) if layer else 0) * (1 + r.uniform(-0.6, 1.0) * far)) + out * (r.uniform(-0.001, 0.004) * far ** 2)
                K.add(q2, width * (1 - 0.4 * near[i]) * (2.0 if layer == 0 else 1) * r.uniform(0.7, 1.25), c * (0.72 if j else 1.08), r.integers(0, 4) if r.random() < (0.8, 0.55, 0.30)[layer] else r.integers(4, 7), segments=seg, tip=0.5, root=0.45 - 0.35 * near[i],
                      turn=r.uniform(-0.45, 0.45) * up[i], out=out, bulge=0.15, begin=0.012 if fore[i] > 0.5 else 0.05)
            if layer == 2 and r.random() < singles / n:         # a hair that left this tuft
                far = q + out * np.linspace(0, 1, len(q))[:, None] ** 2 * r.uniform(0.003, 0.014) + jitter[i] * np.linspace(0, 1, len(q))[:, None] ** 2 * 0.02
                K.add(far, 0.0009, np.broadcast_to(body, (seg + 1, 3)), 7, segments=seg, tip=0.15, root=0.9, out=out, bulge=0.0)
    return K
