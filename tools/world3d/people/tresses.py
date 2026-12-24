"""Long hair as tresses: locks designed along a drawn outline, each made of narrow strips that run
together, share one wave and close toward the tip. Loose single hairs soften the outline."""

from __future__ import annotations

import numpy as np
from scipy.interpolate import CubicSpline

from .hair import Locks, hairline, roots, trace
from .paint import smooth


def _steps(path):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]


def _finer(path, out, step=0.004):
    """The same line with points `step` apart, so that a wave laid on it stays round."""
    s = _steps(path); at = np.linspace(0, s[-1], int(s[-1] / step) + 2); out = CubicSpline(s, out)(at)
    return CubicSpline(s, path)(at), out / np.linalg.norm(out, axis=1, keepdims=True)


def _frame(path, out):
    t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    side = np.cross(t, out); side /= np.linalg.norm(side, axis=1, keepdims=True) + 1e-9
    return side, np.cross(side, t)


def fall(head, root, to, rest, f, end, reach, crown=0.018, flick=0.0, step=0.010):
    """One long lock: it rises off the scalp, runs over the skull to the side of the head it falls from, then
    hangs. to: where round the head it leaves the skull (degrees, sign = side); rest: where it ends up hanging
    (forward of the shoulder under about 90, behind it above); f: how deep in the mass it lies, 0 on the skin,
    1 on the outline; reach: [(height over the eyes, distance from the middle of the head)], the outline on that
    side; crown: how high the outline stands on top; end: height of the tip over the eyes; flick: how far the
    last few centimetres kick outward. Returns (points, outward directions)."""
    up, far = zip(*sorted(reach)); eye = head.eye[1]; outline = lambda y: np.interp(y - eye, up, far)
    u0 = root - head.mid; r0 = np.linalg.norm(u0); u0 = u0 / r0; a = np.radians(to)
    u1 = np.array([np.sin(a), 0.18, np.cos(a)]); u1 /= np.linalg.norm(u1); w = np.arccos(np.clip(u0 @ u1, -1, 1))
    m = max(4, int(w * 0.1 / step)); t = np.linspace(0, 1, m)[:, None]; s = t[:, 0] * w * 0.1
    p = head.mid + (np.sin((1 - t) * w) * u0 + np.sin(t * w) * u1) / np.sin(max(w, 1e-3)) * r0
    for _ in range(5):                                         # onto the skin first
        h, n = head.lift(p); p = p - n * h[:, None]
    q = p[-1] - head.mid; side = np.maximum(0.004, outline(p[-1, 1]) - np.hypot(q[0], q[2]))
    ride = smooth(-0.004, 0.060, s) * (crown * f + (side * f - crown * f) * smooth(0.25, 1.0, t[:, 0]) * min(1, w / 0.7)) + 0.001
    p = p + n * ride[:, None]; _, n = head.lift(p)
    y = np.arange(p[-1, 1] - step, eye + end, -step)           # then hanging, turning from `to` to `rest`
    if len(y) < 2:
        return p, n
    q = p[-1] - head.mid; r1 = np.hypot(q[0], q[2]); a1 = np.degrees(np.arctan2(q[0], q[2])); a1 = a1 if abs(a1 - to) < 90 else to
    down = p[-1, 1] - y; r = r1 + (outline(y) * (0.45 + 0.55 * f) - r1) * smooth(0, 0.08, down) + flick * smooth(0.055, 0.0, y - (eye + end)) ** 1.5
    az = np.radians(a1 + (rest - a1) * smooth(0.02, 0.19, down)); o = np.stack([np.sin(az), 0 * az, np.cos(az)], 1)
    v = np.stack([o[:, 0] * r, y, head.mid[2] + o[:, 2] * r * np.where(o[:, 2] < 0, 1.02, 0.95)], 1)
    slip = np.array([0, 0, 1.0 if abs(rest) < 92 else -1.0]); low = smooth(eye - 0.12, eye - 0.17, y)[:, None]
    for _ in range(10):                                        # over the shoulder: forward or back, never through it
        h, n2 = head.lift(v); need = np.maximum(0, 0.004 + 0.010 * f + head.clear * smooth(eye - 0.13, eye - 0.19, y) - h)
        v = v + (n2 * (1 - low) + slip * low) * np.minimum(0.02, need)[:, None]
    v = np.concatenate([p[-2:], v])
    for _ in range(4):
        v[1:-1] = (v[:-2] + 2 * v[1:-1] + v[2:]) / 4
    face = az * (0.70 if abs(rest) < 92 else 1.0)              # front locks turn their flat side to whoever stands before them
    return np.concatenate([p, v[2:]]), np.concatenate([n, np.stack([np.sin(face), 0 * az, np.cos(face)], 1)])


def _steps_along(s, bend, fine, coarse):
    """Where to put corners along a strip (0..1): close together where it waves, far apart where it runs smooth."""
    gap = coarse + (fine - coarse) * bend; n = np.r_[0, np.cumsum(np.diff(s) / ((gap[1:] + gap[:-1]) / 2))]
    return np.interp(np.linspace(0, n[-1], max(4, int(round(n[-1])) + 1)), n, s / s[-1])


def tress(K, path, out, paint, rng, count=8, spread=0.012, deep=0.005, width=0.012, wisps=False, size=0.013, long=0.095, phase=0.0,
          start=0.06, tip=0.55, loose=0.15, length=(0.86, 1.0), step=0.0105, coarse=0.024, root=0.4, begin=0.05, below=None, curl=0.25, close=0.42):
    """`count` strips along a path that share one wave, `size` metres deep and `long` from crest to crest.
    below: (height where the waves begin, where they are full), over the eyes; else they begin `start` metres down;
    curl: how much tighter the wave gets toward the tip; close: how far the strips draw together there.
    paint(t, crest, rise, glow): colour along a strip from how far down it is (0..1), whether the wave comes forward
    there (-1..1), where on the head it lies (rise: sine of the angle above the middle of the head) and how much
    this one strip catches the light."""
    head = K.head; s = _steps(path); L = s[-1]; side, nrm = _frame(path, out); t = s / L
    grow = smooth(start, start + 0.14, s) if below is None else np.maximum(smooth(head.eye[1] + below[0], head.eye[1] + below[1], path[:, 1]) * smooth(0.0, 0.05, s), 0.22 * smooth(0.04, 0.12, s))
    turn = 2 * np.pi * s / long * (1 + curl * t * 0.5); fat = np.interp(t, [0, 0.12, 0.45, 0.8, 1], [0.75, 1.0, 1.0, 1 - 0.6 * (1 - close), close]); lit = rng.permutation(count)
    for j in range(count):
        x, z = ((j + 0.5) / count * 2 - 1 + rng.normal(0, 0.12) if count > 1 else 0.0), rng.uniform(-1, 1)
        a = turn + phase + rng.normal(0, 0.16) + 0.30 * x
        q = path + side * (x * spread * fat + size * grow * np.sin(a) + rng.normal(0, 0.002) * grow)[:, None] + nrm * (z * (1 - 0.6 * x * x) * deep * fat + 0.62 * size * grow * np.cos(a))[:, None]
        cut = rng.uniform(*length); m = max(5, int(len(q) * cut)); q = q[:m]
        h, n = head.lift(q); q = q + n * np.maximum(0, 0.0015 - h)[:, None]
        rise = q - head.mid; rise = rise[:, 1] / np.linalg.norm(rise, axis=1); u = s[:m] / s[m - 1]
        at = _steps_along(s[:m], np.clip(grow[:m] * 1.6, 0, 1), step, coarse); glow = (1.0, 0.6, 0.3)[lit[j] % 3] if count > 2 else rng.uniform(0.2, 1)
        col = paint(u, np.cos(a[:m]) * grow[:m], rise, glow); col = np.stack([np.interp(at, u, col[:, i]) for i in range(3)], 1)
        K.add(q, width * rng.uniform(0.75, 1.25), col, rng.integers(4, 6) if wisps or rng.random() < loose else rng.integers(0, 4), steps=at, tip=tip, root=root,
              turn=rng.uniform(-0.35, 0.35), out=out[:m], bulge=0.16, begin=begin)


def stray(K, path, out, paint, rng, off=(0.004, 0.016), width=0.0011, size=0.016, long=0.10, step=0.010):
    """A single hair that left its tress."""
    path, out = path[:int(len(path) * 0.92)], out[:int(len(path) * 0.92)]
    s = _steps(path); side, _ = _frame(path, out); g = smooth(0.02, 0.14, s); a = 2 * np.pi * s / long + rng.uniform(0, 6.28)
    q = path + out * ((rng.uniform(*off) + 0.5 * size * np.cos(a)) * g)[:, None] + side * ((rng.normal(0, 0.010) + size * np.sin(a)) * g)[:, None]
    h, n = K.head.lift(q); q = q + n * np.maximum(0, 0.003 - h)[:, None]; seg = max(6, int(s[-1] / step))
    K.add(q, width, paint(np.linspace(0, 1, seg + 1), np.full(seg + 1, 0.5), np.zeros(seg + 1), 0.6), 7, segments=seg, tip=0.15, root=0.7, out=out, bulge=0.0)


def painter(rng, dark, mid, light, sheen, amount=0.4, band=(0.62, 0.16), roots=0.5, dim=1.0, hollow=0.85, warm=1.0, tips=0.0):
    """The colours of one tress: darker at the root and deep in the hollows of a wave, lighter where it comes
    forward, and a soft band of sheen round the crown that comes back on every crest. warm: the share of
    tresses that take the light tone at all; tips: how far the ends are bleached toward it."""
    lift, tint = rng.uniform(0.82, 1.15) * dim, rng.random(); arch = rng.uniform(-0.05, 0.05); tint = tint if rng.random() < warm else tint * 0.25

    def paint(t, crest, rise, glow):
        base = dark + (mid - dark) * (smooth(0.0, 0.5, t) * (0.25 + 0.45 * tint + 0.30 * glow))[:, None]; high = mid + (light - mid) * (0.10 + 0.45 * tint + 0.45 * glow * tint)
        c = base + (high - base) * (smooth(-0.1, 1.0, crest) * (0.35 + 0.65 * glow))[:, None]
        c = c * (1 - hollow * smooth(0.25, -0.9, crest))[:, None] * (roots + (1 - roots) * smooth(0.0, 0.18, t))[:, None] * lift
        c = c + (light - c) * (tips * (0.4 + 0.6 * glow) * smooth(0.35, 0.95, t))[:, None]
        ring = np.maximum(np.exp(-((rise - band[0] - arch) / band[1]) ** 2) * smooth(0.02, 0.10, t), 0.65 * smooth(0.55, 1.0, crest) * smooth(1.0, 0.75, t)) * amount * (0.15 + 0.85 * glow) * dim
        return c + (sheen - c) * ring[:, None]
    return paint


def _onto(head, p):
    for _ in range(6):
        h, n = head.lift(p); p = p - n * h[:, None]
    return p


def edges(head, line, part, gap):
    """Roots along the parting (alternating sides) and along the hairline from temple to temple."""
    z = np.arange(head.mid[2] + 0.085, head.mid[2] - 0.075, -gap / 2); back = np.clip((head.mid[2] + 0.045 - z) / 0.11, 0, 1)
    x = part * (1 - back) + 0.0025 * np.where(np.arange(len(z)) % 2, 1, -1); p = np.stack([x, 0 * z + head.top + 0.01, z], 1)
    for _ in range(4):
        p = _onto(head, p); p[:, 0] = x
    p = p[hairline(head, p, line) > 0.002]
    a = np.radians(np.arange(-84, 85, np.degrees(0.75 * gap / 0.085))); ang, up = zip(*line)
    y = head.eye[1] + np.interp(np.abs(np.degrees(a)), ang, up) / 1000 + 0.0015 + 0.0055 * np.random.default_rng(4).random(len(a))
    q = np.stack([np.sin(a) * 0.09, y, head.mid[2] + np.cos(a) * 0.11], 1)
    for _ in range(4):
        q = _onto(head, q); q[:, 1] = y
    return p, q


def drawn(K, locks, tones, rng, length=(0.92, 1.0), long=0.060, tip=0.55, loose=0.3, step=0.0085, close=0.35, flick=0.0, singles=0, wave=0.0015, start=0.05, **paint):
    """The locks one knows a person by, drawn over the portrait: (points in its pixels, height above the skin along
    the lock, strips, how far they spread, strip width). Their waves are in the drawing; the light comes and goes `long` metres apart.
    close: how far a lock draws together at its tip; flick: how far (m) the tip kicks up; singles: loose hairs along each lock; wave: how deep a lock snakes, from `start` m on."""
    for pts, height, n, spread, w in locks:
        q = trace(K.head, pts, height); _, out = K.head.lift(q); t = np.linspace(0, 1, len(q))[:, None]; q = q + out * flick * rng.uniform(0.3, 1.2) * smooth(0.55, 1.0, t) ** 2; o = q - K.head.mid; o[:, 1] *= 0.2; o /= np.linalg.norm(o, axis=1, keepdims=True)
        far = smooth(0.010, 0.035, K.head.lift(q)[0])[:, None]; out = out * (1 - far) + (o * 0.6 + [0, 0, 0.6]) * far; out /= np.linalg.norm(out, axis=1, keepdims=True)
        brush = painter(rng, *tones, **paint); tress(K, q, out, brush, rng, count=n, spread=spread, deep=0.0035, width=w, size=wave, long=long * rng.uniform(0.85, 1.2), phase=rng.uniform(0, 6.28), start=start, curl=0,
              loose=loose, tip=tip, step=step, coarse=step * 1.4, length=length, close=close, begin=0.03, root=0.35)
        for _ in range(singles if n > 1 else 0):                # hairs that leave the lock on the way
            on = _steps(q); on = on / on[-1]; side, _ = _frame(q, out); away = smooth(0.2, 1.0, on)[:, None]
            K.add(q + side * away * rng.normal(0, 1.6 * spread) + out * away * rng.uniform(0.001, 0.007), 0.0011, brush(np.linspace(0, 1, 7), np.full(7, 0.6), np.zeros(7), 0.9), 7, segments=6, tip=0.15, root=0.7, out=out, bulge=0.0)


def _tuck(head, side, ends):
    """Leads a path that would cover the lower half of the ear on that side round behind it: over its top, down
    behind the lobe, and forward again on the way to the tips (ends: their heights over the eyes)."""
    p = head.ears[side]; sign = 1 if side == "L" else -1; a = head.angle(p) * sign; lo, hi = np.percentile(a, 5), np.percentile(a, 95)
    low, high = p[:, 1].min(), p[:, 1].max(); wide = np.abs(p[:, 0] - head.mid[0]).max() + 0.002; reach = 0.55 * (low - head.eye[1] - np.mean(ends))

    def led(q, w):                                             # w: the strip's width; the broad inner ones go behind the whole ear
        mid = high if w > 0.02 else low + 0.75 * (high - low); clear = hi + np.degrees(0.6 * w / 0.085)
        now = head.angle(q) * sign; k = smooth(low - reach, low - 0.006, q[:, 1]) * smooth(mid + 0.022, mid, q[:, 1]) * smooth(lo - 24, lo - 8, now)
        t = np.radians(sign * k * np.maximum(0, clear - now)); x, z = q[:, 0] - head.mid[0], q[:, 2] - head.mid[2]
        q = np.column_stack([head.mid[0] + x * np.cos(t) + z * np.sin(t), q[:, 1], head.mid[2] - x * np.sin(t) + z * np.cos(t)]); now = head.angle(q) * sign
        over = smooth(low - 0.012, low + 0.004, q[:, 1]) * smooth(high + 0.020, high, q[:, 1]) * smooth(lo - 14, lo - 2, now) * smooth(hi + 4, hi - 8, now); x = q[:, 0] - head.mid[0]      # over the ear, not through it
        q[:, 0] += over * sign * np.maximum(0, wide - x * sign)
        return q
    return led


def long_hair(head, line, part, sides, tones, seed=1, gap=0.025, back_end=(-0.20, -0.25), wave=(0.013, 0.10), count=6, width=0.011, spread=0.011, below=(0.02, -0.06),
              front_left=(100, 62), front_right=(72, 58), crown=0.020, strays=45, flick=0.022, dim=(0.40, 0.75), hollow=0.85, warm=1.0, curl=0.25, step=0.0105, inner=1.0, tips=0.0, ears="", close=0.42, tip=0.55, open_=0.35, length=(0.80, 1.0), rim_wide=0.006, thread=0.0011):
    """Long hair with a side parting. part: how far (m) toward her left the parting sits, at the front;
    sides: {'L': outline, 'R': outline} as `fall` wants them, 'ends': tip heights (left, right) of the front locks;
    tones: (dark, mid, light, sheen, its strength); front_left / front_right: (where the front locks leave the
    skull, where they hang), degrees; flick: how far tips may kick outward; wave: (depth, crest to crest); below: where the
    waves begin and are full, metres over the eyes; count, width, spread: the strips of an outer tress; inner: under 1 the mass
    stays inside the outline, for locks drawn over it; tips: how far the ends lighten; ears: the sides ("L", "R") on which hair is tucked behind the ear;
    close, tip: how far an outer tress draws together at its end and each of its strips narrows, small = one soft point; open_: share of its strips that part into
    threads; length: how unevenly they end; rim_wide: width of the first hairs along the hairline; thread: of the loose single ones."""
    r = np.random.default_rng(seed); K = Locks(head); outer = []; brush = lambda d: painter(r, *tones, dim=d, hollow=hollow, warm=warm, tips=tips); tucks = {s: _tuck(head, s, sides["ends"][s == "R"]) for s in ears}
    ridge, rim = edges(head, line, part, 0.0066)
    # roots, depth in the mass, strips to a tress, strip width, spread, step, brightness, share of open strands, taper at the root, start of the pattern
    layers = [(roots(head, line, gap * 1.15, seed=seed), 0.42, 2, 0.036, 0.013, 0.024, dim[0], 0.0, 0.3, 0.06), (roots(head, line, gap * 1.08, seed=seed + 1), 0.72, 3, 0.022, 0.012, 0.014, dim[1], 0.15, 0.2, 0.06),
              (roots(head, line, gap, seed=seed + 2), 1.0, count, width, spread, step, 1.0, open_, 0.25, 0.04), (ridge, 0.90, 2, 0.012, 0.004, 0.020, 1.0, 0.3, 0.12, 0.0), (rim, 0.80, 2 if rim_wide > 0.005 else 3, rim_wide, 0.004, 0.016, 0.95, 0.5, 0.08, 0.015)]
    for layer, (p, f, n, w, wide, fine, d, loose, root, begin) in enumerate(layers):
        back = np.clip((head.mid[2] + 0.045 - p[:, 2]) / 0.11, 0, 1); s = p[:, 0] - part * (1 - back); edge = layer > 2
        ok = np.abs(s) > (0.0 if edge else 0.012)
        if not edge:                                           # blunt roots stay back from the hairline
            ok &= (hairline(head, p, line) > 0.014) & ((layer < 2) | (p[:, 1] > head.eye[1] + 0.015))
        for q, x, b in zip(p[ok], s[ok], back[ok]):
            left = x > 0; sign = 1 if left else -1; leave, hang = front_left if left else front_right
            leave = min(leave, 80) if layer == 4 else leave     # the first hairs run along the hairline, not across it
            to = np.clip(max(leave + (170 - leave) * b ** 1.3, min(abs(head.angle(q)), 172)) + r.normal(0, 4), 0, 176)
            rest = hang + (168 - hang) * smooth(0.12, 0.95, b) + r.normal(0, 5)
            if 78 < rest < 104:                                # nothing hangs down through the shoulder
                rest = 74 if rest < 90 else 110
            end = r.uniform(*sorted(sides["ends"][0 if left else 1] if rest < 92 else back_end)) + (0.02 if layer < 2 else 0)
            if edge:
                end += r.uniform(0.0, 0.10)
            path, out = fall(head, q, sign * to, sign * min(rest, 176), f * inner * r.uniform(0.92, 1.05), end, sides["L" if left else "R"],
                             crown=crown * (1 + 0.25 * np.exp(-abs(x) / 0.02)), flick=r.uniform(-0.2, 1) * flick)
            if len(path) < 7:
                continue
            side = "L" if left else "R"
            if side in tucks:
                path = tucks[side](path, w)
            path, out = _finer(path, out)
            tress(K, path, out, brush(d), r, count=n, spread=wide, width=w, size=wave[0] * r.uniform(0.8, 1.25) * (0.35, 0.6, 1, 1, 1)[layer], long=wave[1] * r.uniform(0.94, 1.08), below=below, curl=curl,
                  phase=2.2 * np.radians(sign * rest) + 0.8 * min(layer, 2) + r.uniform(-0.25, 0.25), step=fine, coarse=0.030, loose=loose, root=root, begin=begin, wisps=layer == 4, length=length if layer == 2 else (0.80, 1.0), **(dict(close=close, tip=tip) if layer == 2 else {}))
            if layer == 2:
                outer.append((path, out))
    for _ in range(strays):
        stray(K, *outer[r.integers(len(outer))], brush(0.75), r, width=thread, **(dict(size=0.009, step=0.007) if close < 0.4 else {}))
    return K
