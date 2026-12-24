"""Folds drawn into cloth by hand, on top of what the solver finds: where a sleeve bends, where a body turns at the
waist, where a hem gathers. Each is a stroke in metres on the flat cloth, with a steep side and a soft side; it goes into the
normal map and, as painters do, into the colour as light above and shade below."""

from __future__ import annotations

import numpy as np

from .paint import smooth

RAD = 0.052        # a sleeve's radius, to measure round it in metres


class Sheet:
    """Where every texel of a top lies on its own piece: along and round a sleeve, or across and up the body."""

    def __init__(self, c, m):
        p = self.p = c.cut; self.m, self.on = m, c.on; self.arm = c.arm > 0.5; self.left = p[..., 0] > 0; self.front = c.n[..., 2] > 0
        a, e, w = (m.b.at(x + ".L") for x in ("upperarm01", "lowerarm01", "wrist")); self.l1, self.l2 = np.linalg.norm(e - a), np.linalg.norm(w - e)
        self.x, self.y = p[..., 0], p[..., 1]; self.along = m.along(p); self.round = m.round_arm(p)
        self.h = np.zeros(c.on.shape, np.float32); self.turn = None

    def stroke(self, where, pts, wide, deep, skew=0.45):
        """One fold. where: 'L' or 'R' (points are sleeve length 0..2, degrees round the arm: 0 outside, 90 in front),
        'front' or 'back' (points are metres across, metres up), 'legL' or 'legR' (height, degrees round the leg: 0 in front, 90 outside). skew: how much steeper its first side is."""
        P = np.array(pts, float); reach = wide * 3.2
        if where in "LR":
            on = self.on & self.arm & (self.left == (where == "L")); mid = np.radians(P[:, 1].mean())
            q = np.stack([np.interp(P[:, 0], [0, 1, 2], [0, self.l1, self.l1 + self.l2]), (np.radians(P[:, 1]) - mid) * RAD], 1)
            iy, ix = np.nonzero(on & (np.abs(self.along - q[:, 0].mean()) < np.ptp(q[:, 0]) / 2 + reach))
            r = self.round[iy, ix] - mid; X = np.stack([self.along[iy, ix], np.angle(np.exp(1j * r)) * RAD], 1)
        elif where[:3] == "leg":
            if self.turn is None:
                from .wardrobe import leg_round
                self.turn = np.radians(leg_round(self.m.b, self.p)[0])
            mid = np.radians(P[:, 1].mean()); q = np.stack([P[:, 0], (np.radians(P[:, 1]) - mid) * 0.072], 1)
            iy, ix = np.nonzero(self.on & (self.left == (where[3] == "L")) & (np.abs(self.y - P[:, 0].mean()) < np.ptp(P[:, 0]) / 2 + reach))
            X = np.stack([self.y[iy, ix], np.angle(np.exp(1j * (self.turn[iy, ix] - mid))) * 0.072], 1)
        else:
            on = self.on & ~self.arm & (self.front == (where == "front")) & (np.abs(self.y - P[:, 1].mean()) < np.ptp(P[:, 1]) / 2 + reach) & (np.abs(self.x - P[:, 0].mean()) < np.ptp(P[:, 0]) / 2 + reach)
            iy, ix = np.nonzero(on); X = np.stack([self.x[iy, ix], self.y[iy, ix]], 1); q = P
        if not len(iy):
            return
        q = curve(q); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; best = np.full(len(X), 9.0); side = np.zeros(len(X)); t = np.zeros(len(X))
        for k in range(len(q) - 1):
            d = q[k + 1] - q[k]; l = np.linalg.norm(d) + 1e-9; d /= l; s = ((X - q[k]) @ d).clip(0, l); r = X - q[k] - s[:, None] * d; n = np.hypot(*r.T); nearer = n < best
            best[nearer] = n[nearer]; side[nearer] = np.sign(d[0] * r[:, 1] - d[1] * r[:, 0])[nearer]; t[nearer] = ((L[k] + s) / L[-1])[nearer]
        w = wide * np.where(side > 0, 1 - skew, 1 + skew); taper = np.sin(np.pi * t.clip(0, 1)) ** 0.7
        self.h[iy, ix] += deep * taper * np.exp(-(best / w) ** 2)


def curve(q, n=14):
    """A smooth line through a few points."""
    if len(q) < 3:
        return q
    from scipy.interpolate import CubicSpline
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; return CubicSpline(d, q)(np.linspace(0, d[-1], n))


def sleeves(S, seed, deep=0.0045, wide=0.011, cuff=1.75, rings=4, elbow=6, tidy=1.0):
    """What a bent arm does to a sleeve: creases fanning out of the crook, a few rings pushed up above the cuff, a pull from the armpit."""
    r = np.random.default_rng(seed)
    for side in "LR":
        j = lambda x: r.normal() * x
        for i in range(elbow):                         # out of the crook, round to the back of the elbow
            at = (i - (elbow - 1) / 2) * 0.115 + j(0.015); turn = 1 if i % 2 else -1; far = 70 + 60 * r.random()
            S.stroke(side, [(1.0 + at * 0.55, 88 - 18 * turn + j(8)), (1.0 + at * 0.95 + j(0.02), 88 + turn * far * 0.55), (1.0 + at * 1.75 + j(0.03), 88 + turn * far * 1.35)], wide * (0.75 + 0.4 * r.random()), deep * (0.8 + 0.5 * r.random()) * tidy)
        for i in range(rings):                         # slack above the cuff
            at = cuff - 0.055 - i * 0.082 + j(0.012); a = (i * 145 + 40 + j(25)) % 360; span = 75 + 45 * r.random()
            S.stroke(side, [(at - 0.03, a - span), (at + 0.022 + j(0.01), a), (at - 0.012 + j(0.02), a + span)], wide * (0.7 + 0.3 * r.random()), deep * (0.95 - 0.13 * i) * tidy)
        for i in range(3):                             # hanging from the shoulder, drawn to the armpit
            S.stroke(side, [(0.30 + 0.16 * i + j(0.02), 150 + j(8)), (0.20 + 0.15 * i, 95 + j(8)), (0.16 + 0.17 * i, 42 - 6 * i)], wide * 1.25, deep * (0.75 - 0.12 * i) * tidy)
            S.stroke(side, [(0.34 + 0.18 * i + j(0.02), 205 + j(8)), (0.28 + 0.17 * i, 262 + j(8)), (0.22 + 0.17 * i, 310)], wide * 1.25, deep * (0.65 - 0.1 * i) * tidy)


def torso(S, seed, waist, chest, k=1.0, deep=0.004, wide=0.014, drape=4, sides=1.0, middle=1.0):
    """What a pullover does on a body: pulled from the armpits, turning in at the waist, one side more than the other."""
    r = np.random.default_rng(seed); j = lambda x: r.normal() * x
    for g in (1, -1):
        for i in range(3):                             # from the armpit across the chest
            y = chest + (0.035 - 0.034 * i) * k
            S.stroke("front", [(g * 0.158 * k, y - 0.006 * i), (g * (0.118 - 0.010 * i) * k, y - (0.022 + 0.004 * i) * k + j(0.003)), (g * (0.070 - 0.012 * i) * k, y - (0.030 + 0.014 * i) * k)], wide * (0.8 + 0.12 * i), deep * (0.75 - 0.12 * i) * sides)
        for i in range(drape):                         # turning at the waist: slanting in from the side seam
            y = waist + (0.075 - 0.047 * i) * k + j(0.006); far = (0.055 + 0.03 * r.random() - (0.045 if g > 0 else 0.0) * (i % 2)) * k
            S.stroke("front", [(g * 0.150 * k, y + 0.012), (g * (0.105 + j(0.006)) * k, y - 0.006), (g * far, y - (0.026 + 0.012 * r.random()) * k)], wide * (0.9 + 0.5 * r.random()), deep * (0.8 + 0.45 * r.random()) * middle)
            S.stroke("back", [(g * 0.150 * k, y + 0.010), (g * 0.095 * k, y - 0.010 + j(0.004)), (g * far * 0.7, y - (0.020 + 0.012 * r.random()) * k)], wide * (0.9 + 0.5 * r.random()), deep * (0.8 + 0.4 * r.random()) * middle)


def gathers(S, seed, y0, y1, half, deep=0.003, wide=0.010, n=11):
    """Fullness let into a band: short upright folds between heights y0 (the band) and about y1."""
    r = np.random.default_rng(seed)
    for face in ("front", "back"):
        for x in np.linspace(-half, half, n) + r.normal(size=n) * half / n * 0.45:
            h = (y1 - y0) * (0.55 + 0.7 * r.random())
            S.stroke(face, [(x, y0 - 0.004), (x + r.normal() * 0.006, y0 + h * 0.5), (x * 0.94 + r.normal() * 0.014, y0 + h)], wide * (0.7 + 0.5 * r.random()), deep * (0.7 + 0.5 * r.random()))


def legs(S, seed, hip, knee, hem, deep=0.0035, wide=0.012, stack=2):
    """Trousers: creases from the crotch over the thigh, a fan behind the knee, slack above the shoe."""
    r = np.random.default_rng(seed); j = lambda x: r.normal() * x
    for side in ("legL", "legR"):
        for i in range(3):
            S.stroke(side, [(hip - 0.045 - 0.022 * i, -72), (hip - 0.030 - 0.014 * i + j(0.004), -30 + j(6)), (hip - 0.002 - 0.004 * i, 18 + 14 * i)], wide * (0.7 + 0.15 * i), deep * (0.85 - 0.15 * i))
        for i in range(5):
            at = knee + 0.075 - 0.034 * i + j(0.005); g = 1 if i % 2 else -1
            S.stroke(side, [(at + 0.010 * (2 - i), 180 + g * 95), (at, 180 + g * 40), (at - 0.006 + j(0.004), 180 - g * 35)], wide * (0.7 + 0.4 * r.random()), deep * (0.8 + 0.5 * r.random()))
        for i in range(stack):
            at = hem + 0.035 + 0.036 * i + j(0.004); a = i * 130 + j(30); w = 60 + 45 * r.random()
            S.stroke(side, [(at - 0.010, a - w), (at + 0.006, a), (at - 0.006 + j(0.004), a + w)], wide * (0.7 + 0.3 * r.random()), deep * (1.0 - 0.14 * i))


def shirt(S, seed, m, k=1.0, deep=0.005, wide=0.015):
    """An open shirt: hanging from the shoulders in long soft folds, pulled in to the armpits, creased across the back."""
    r = np.random.default_rng(seed); j = lambda x: r.normal() * x; top = m.shoulder[1]
    for g in (1, -1):
        for i in range(3):
            S.stroke("front", [(g * 0.196 * k, top - (0.085 + 0.030 * i) * k), (g * (0.160 - 0.008 * i) * k, top - (0.125 + 0.036 * i) * k + j(0.004)), (g * (0.120 - 0.014 * i) * k, top - (0.150 + 0.060 * i) * k)], wide * (0.8 + 0.15 * i), deep * (0.85 - 0.15 * i))
        for i, x in enumerate((0.172, 0.146, 0.118)):
            y = top - (0.30 + 0.05 * i + 0.03 * r.random()) * k
            S.stroke("front", [(g * x * k, y), (g * (x + 0.006 + j(0.004)) * k, y - 0.13 * k), (g * (x + j(0.006)) * k, y - (0.24 + 0.04 * r.random()) * k)], wide * (0.9 + 0.4 * r.random()), deep * (0.55 + 0.3 * r.random()))
        for i in range(3):
            y = m.waist + (0.07 - 0.055 * i) * k + j(0.006)
            S.stroke("front", [(g * 0.190 * k, y + 0.012), (g * 0.155 * k, y - 0.004), (g * (0.118 + j(0.01)) * k, y - 0.022 * k)], wide * (0.7 + 0.4 * r.random()), deep * (0.6 + 0.35 * r.random()))
            S.stroke("back", [(g * 0.185 * k, y + 0.010), (g * 0.11 * k, y - 0.012), (g * (0.03 + j(0.02)) * k, y - 0.030 * k)], wide * (0.9 + 0.4 * r.random()), deep * (0.7 + 0.3 * r.random()))
        S.stroke("back", [(g * 0.19 * k, top - 0.10 * k), (g * 0.14 * k, top - 0.16 * k), (g * 0.11 * k, top - 0.28 * k)], wide * 1.3, deep * 0.8)
