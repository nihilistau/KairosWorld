"""Short hair: tufts that grow away from the whorl on the crown, combed one way on top, close at the
sides and nape. Each tuft is one curved strip of fine strands; loose single hairs break the outline."""

from __future__ import annotations

import numpy as np

from scipy.spatial import cKDTree

from .hair import Locks, hairline, linear, roots
from .paint import mix, smooth


def comb(head, p, whorl, lean, lift=0.45, down=0.9, back=0.0):
    """The way hair lies at points on or over the scalp: away from the whorl; on top it leans one way, at the
    sides it hangs. lift: how much the hair over the forehead is brushed up; back: how much the sides are combed
    toward the back. Round the whorl itself it turns in a spiral, so no bare spot is left."""
    _, n = head.lift(p); away = p - whorl; far = np.linalg.norm(away, axis=1, keepdims=True); away /= far + 1e-3
    away = away + np.cross(n, away) * 1.4 * np.exp(-(far / 0.022) ** 2)
    up = smooth(0.030, 0.085, p[:, 1] - head.eye[1])[:, None]
    fore = smooth(0.045, 0.090, p[:, 2] - head.mid[2])[:, None] * smooth(0.030, 0.055, p[:, 1] - head.eye[1])[:, None]
    d = away * 0.8 * (1 - 0.8 * fore) + np.asarray(lean) * (up + (0.8 + 0.2 * up - up) * fore) + (np.array([0, -down, 0]) + np.array([0, 0, -back]) * smooth(-0.045, 0.02, p[:, 2] - head.mid[2])[:, None]) * (1 - up) * (1 - fore) + np.array([0, lift, -0.4 * lift]) * fore
    d = d - (d * n).sum(1, keepdims=True) * n
    return d / (np.linalg.norm(d, axis=1, keepdims=True) + 1e-6)


def _apart(p, field, step=0.008):
    """Where the hair on two sides of a point runs apart, so that the scalp would show: the whorl, and the line from it."""
    least = np.ones(len(p))
    for a in np.radians([0, 45, 90, 135]):
        e = np.array([np.cos(a), 0, np.sin(a)]) * step; d, c = field(p + e), field(p - e); least = np.minimum(least, np.where(((d - c) @ e) > 0, (d * c).sum(1), 1))
    return least < 0.55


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
         turn=0.5, lift=0.45, forehead=0.0, back=0.0, blend=(0.005, 0.075), seed=1, gap=0.0095, width=0.0070, singles=200, fringe=0, bleach=0.5, rootdark=0.55, cover=0, nape=0.02):
    """A man's cut, as Locks. tones: (sides, dark, mid, light); whorl: (toward his left, back) from the middle of the head,
    metres; lean: the way the top is pushed; top / sides: lengths; volume / flank: how high it stands there;
    front: extra height over the forehead; kick: how far tips leave the shape; tousle: how much tufts disagree;
    turn: how much they curl; lift: how far the front is brushed up; forehead: share of the front tufts that fall onto it;
    back: how far the sides are combed back; blend: from what to what height (m) over the eyes side lengths grow into top lengths;
    fringe: fine hairs beside each tuft that starts at the hairline, so that its edge is soft; bleach: how light the tips get; rootdark: brightness at the roots;
    cover: tufts that lie across the middle of the whorl, so that no scalp shows there; nape: how much further down (m) the longer hair reaches at the back."""
    r = np.random.default_rng(seed); K = Locks(head); low, dark, mid, light = (linear(c) for c in tones); lean = np.asarray(lean, float)
    w = np.array([[whorl[0], head.top + 0.005, head.mid[2] - whorl[1]]]); eye = head.eye[1]; ears = np.concatenate([*head.ears.values()]); near_ear = cKDTree(ears); flat_ear = cKDTree(ears * [0.15, 1, 1])      # flat: seen from the side
    for layer, (g, high, dim) in enumerate(((gap * 1.05, 0.40, 0.55), (gap, 0.72, 0.80), (gap * 1.02, 1.0, 1.0), (0.0052, 1.0, 1.0))):
        p = roots(head, line, g, seed=seed + layer); p = p[hairline(head, p, line) > (0.006 if layer == 3 else 0.0)]; up = smooth(*blend, p[:, 1] - eye + nape * smooth(0.0, -0.08, p[:, 2] - head.mid[2])); close = layer == 3
        if layer in (0, 2):                                    # the whorl is where a crown looks thin: twice the hair there
            more = roots(head, line, 0.0062, seed=seed + 7 + layer); more = more[_apart(more, lambda q: comb(head, q, w, lean, lift, back=back))]; p = np.concatenate([p, more]); up = np.r_[up, np.full(len(more), 2.0)]
        p, up = (p[up < 0.45], up[up < 0.45]) if close else (p[up > 0.12], up[up > 0.12]); n = len(p); crown = up > 1; up = np.minimum(up, 1)
        fore = smooth(0.03, 0.085, p[:, 2] - head.mid[2]) * up; falls = (r.random(n) < forehead) & (fore > 0.75) & (layer > 0)
        rim = smooth(0.012, 0.001, hairline(head, p, line)) * (1 - up)      # hair thins out toward its edge
        near = smooth(0.018, 0.005, hairline(head, p, line)) * up             # and starts fine along the forehead
        jitter = r.normal(0, tousle, (n, 3)) * (0.3 + 0.7 * up[:, None])
        field = lambda q: comb(head, q, w, lean, lift, back=back) + jitter + np.where(falls, 1.0, 0.0)[:, None] * [0.25 * np.sign(lean[0]), -0.9, 0.3]
        long = r.uniform(*sides, n) * (1 - up ** 2.4) + r.uniform(*top, n) * up ** 2.4
        long = np.where(falls, long * 0.85, long)
        stand = (flank * (0.5 + 0.5 * high) * (1 - up) + volume * up ** 1.5 * r.uniform(0.75, 1.1, n) + front * fore) * (high if not close else 1); stand = np.where(falls, stand * 0.6, stand)
        tips = np.maximum(-0.2, r.normal(0.4, 0.6, n)) * kick * (0.15 + 0.85 * up) * (layer > 0); tips = np.where(falls, -0.002, tips)
        for i, (q, out) in enumerate(grow(head, p, field, long, stand, tips, r.normal(0, turn, n))):
            over = (near_ear.query(q)[0] < 0.0035) | (flat_ear.query(q * [0.15, 1, 1])[0] < 0.0045)            # hair stops at the ear, it does not lie on it
            if over.any():
                q, out = q[:over.argmax()], out[:over.argmax()]
            if len(q) < 3:
                continue
            seg = int(np.interp(long[i], [0.012, 0.03, 0.08], [3, 6, 10])); t = np.linspace(0, 1, seg + 1); tint = r.random() ** (1.4 if layer < 2 else 0.9)
            base = mix(low, dark, up[i]); body = mix(low, mix(mid, light, tint * (0.35 + 0.65 * (layer == 2))), 0.25 + 0.75 * up[i])
            c = base + (body - base) * smooth(0.05, 0.60, t)[:, None]; c = c + (light - c) * (bleach * tint * up[i] * smooth(0.45, 1.0, t))[:, None]; c = c * (r.uniform(0.80, 1.16) * (dim * up[i] + 1 - up[i]) * (1 - (1 - rootdark) * up[i] * smooth(0.35, 0.0, t)))[:, None]
            if close:
                c = c * 1.25
                K.add(q, 0.0042 * (1 - 0.35 * rim[i]) * r.uniform(0.7, 1.25), c, r.integers(4, 6), segments=seg, tip=0.4, root=0.45, out=out, bulge=0.15, begin=0.02)
                continue
            side = np.cross(np.gradient(q, axis=0), out); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9; far = np.linspace(0, 1, len(q))[:, None]
            for j in range(1 if layer == 0 else 2):             # a tuft is a few narrow strips that part toward their tips
                q2 = q + side * (width * (0.45 * (2 * j - 1) if layer else 0) * (1 + r.uniform(-0.6, 1.0) * far)) + out * (r.uniform(-0.001, 0.004) * far ** 2)
                K.add(q2, width * (1 - 0.66 * near[i]) * (2.0 - 0.8 * near[i] if layer == 0 else 1) * r.uniform(0.7, 1.25), c * (0.72 if j else 1.08), r.integers(0, 4) if r.random() < (0.8, 0.55, 0.30)[layer] else r.integers(4, 7), segments=seg, tip=0.5, root=0.9 if crown[i] else 0.45 - 0.35 * near[i],
                      turn=r.uniform(-0.45, 0.45) * up[i], out=out, bulge=0.15, begin=0.012 if fore[i] > 0.5 else 0.05)
            for _ in range(int(fringe * (1 + 2 * near[i])) if layer == 2 and near[i] > 0.15 or layer == 3 and rim[i] > 0.3 else 0):
                side = np.cross(np.gradient(q, axis=0), out); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9; far = np.linspace(0, 1, len(q))[:, None]; m = max(3, int(len(q) * r.uniform(0.5, 0.95)))
                K.add((q + side * (r.normal(0, 0.0035) + r.normal(0, 0.004) * far) + out * 0.0008)[:m], 0.0008, c * r.uniform(0.8, 1.3), 7, segments=seg, tip=0.1, root=0.25, out=out[:m], bulge=0.0)
            if layer == 2 and r.random() < singles / n:         # a hair that left this tuft
                far = q + out * np.linspace(0, 1, len(q))[:, None] ** 2 * r.uniform(0.003, 0.014) + jitter[i] * np.linspace(0, 1, len(q))[:, None] ** 2 * 0.02
                K.add(far, 0.0009, np.broadcast_to(body, (seg + 1, 3)), 7, segments=seg, tip=0.15, root=0.9, out=out, bulge=0.0)
    h, o = head.lift(w); o = o[0]; mid_ = w[0] - o * h[0]; e = np.cross(o, [0, 0, 1.0]); e /= np.linalg.norm(e); f = np.cross(o, e)
    for k in range(cover):
        a = r.uniform(0, 2 * np.pi); b = a + np.pi + r.normal(0, 0.5); reach = r.uniform(0.018, 0.034); t = np.linspace(0, 1, 14)[:, None]
        one, two = (np.cos(q) * e + np.sin(q) * f for q in (a, b)); q = mid_ + (r.normal(0, 0.008) * e + r.normal(0, 0.008) * f) + one * 0.009 * (1 - t) ** 2 + two * reach * t ** 1.3 + np.cross(o, two) * 0.007 * np.sin(np.pi * t * 0.8)
        h, out = head.lift(q); q = q + out * (volume * (0.35 + 0.55 * k / cover) * smooth(0, 0.35, t[:, 0]) * (1 - 0.25 * t[:, 0]) + 0.001 - h)[:, None]
        u = np.linspace(0, 1, 8)[:, None]; c = dark + (mid + (light - mid) * 0.5 * r.random() - dark) * (0.35 + 0.5 * smooth(0, 0.6, u))
        K.add(q, width * r.uniform(0.6, 0.95), c * r.uniform(0.8, 1.1), r.integers(0, 4), segments=7, tip=0.3, root=0.3, out=out, bulge=0.15, begin=0.02)
    return K


def loose(K, locks, dark, light, rng, count=3, width=0.0011):
    """Single hairs along locks drawn over the portrait (tresses.drawn), each with a bow of its own; a lock of thin strips falls apart into nothing else."""
    from .hair import trace
    for pts, height, n, spread, w in locks:
        q = trace(K.head, pts, height); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; t = s / s[-1]
        for _ in range(count if w > 0.0029 else 5):
            _, out = K.head.lift(q); side = np.cross(np.gradient(q, axis=0), out); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9; thin = w <= 0.0029
            a = rng.normal(0, (1.6 if not thin else 0.9) * spread); bow = rng.normal(0, 0.004); away = smooth(0.1, 1.0, t); up = rng.uniform(0.001, 0.007 if not thin else 0.002)
            p = q + side * (a * (0.25 + 0.75 * away) + bow * np.sin(np.pi * t))[:, None] + out * (up * away)[:, None]; p = p[:max(4, int(len(p) * rng.uniform(0.75, 1.0)))]; h, up_ = K.head.lift(p); p = p + up_ * np.maximum(0, 0.0012 - h)[:, None]
            c = dark + (light - dark) * rng.random() ** 1.5; u = np.linspace(0, 1, 13)[:, None]
            K.add(p, width * rng.uniform(0.7, 1.2), c * (0.6 + 0.4 * smooth(0, 0.4, u)), 7, segments=12, tip=0.12, root=0.7, out=out[:len(p)], bulge=0.0)
