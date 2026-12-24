"""Hands that touch without sinking in: where a pose puts a hand, forearm or finger inside the body, the wrist gives way and the
fingers open just enough to lie on top. Worked out at a few moments of a clip and carried smoothly between them."""

from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator

from .pose import CURLS

PALM, FINGER, LIMIT = 0.009, 0.006, 0.110        # how far palm and fingers stay off the skin (cloth lies between), and the most a wrist gives way


class Touch:
    def __init__(self, rig, loose=0.0):
        self.rig, self.loose = rig, loose; n = rig.names; W = rig.W; T = rig.tris; used = np.zeros(len(W), bool); used[T] = True
        col = lambda s, *kinds: W[:, [i for i, q in enumerate(n) if q.startswith(kinds) and q.endswith(s)]].sum(1)
        limb = ("upperarm", "lowerarm", "wrist", "metacarpal", "finger"); arm = {s: col(s, *limb) for s in "LR"}
        few = lambda keep, step: np.nonzero(keep & used)[0][::step]
        self.trunk = self._part(T[(arm["L"][T].max(1) < 0.4) & (arm["R"][T].max(1) < 0.4)]); self.arm = {s: self._part(T[arm[s][T].min(1) > 0.6]) for s in "LR"}
        self.palm = {s: few(col(s, "lowerarm02", "wrist", "metacarpal") > 0.8, 13) for s in "LR"}
        self.fingers = {s: [few(col(s, f"finger{f}") > 0.6, 7) for f in (2, 3, 4, 5, 1)] for s in "LR"}
        self.points = {s: np.concatenate([self.palm[s], *self.fingers[s]]) for s in "LR"}

    @staticmethod
    def _part(tris):
        ids, t = np.unique(tris, return_inverse=True); return ids, t.reshape(-1, 3).tolist()

    def _tree(self, parts, G, pos):
        import bpy    # noqa: F401  mathutils only exists once bpy is loaded
        from mathutils.bvhtree import BVHTree
        v, t = [], []
        for ids, tris in parts:
            t += [[a + len(v) for a in q] for q in tris] if v else tris; v += self.rig.skin(self.rig.v[ids], self.rig.W[ids], G, pos).tolist()
        return BVHTree.FromPolygons(v, t, epsilon=0.0)

    def _deep(self, tree, x, off):
        """How far each point is inside `off` of the skin, and the way out."""
        d, out = np.full(len(x), -1.0), np.zeros((len(x), 3))
        for i, p in enumerate(x):
            at, n, _, far = tree.find_nearest(p.tolist(), 0.12)
            if at is not None:
                at, n = np.array(at), np.array(n); sign = 1 if (p - at) @ n >= 0 else -1; d[i] = off[i] - sign * far; out[i] = (p - at) / (far + 1e-9) * sign if far > 1e-4 else n
        return d, out

    def give(self, P):
        """For a pose: how far each wrist must go (in the chest's own axes) and how much each finger must open, 0..1."""
        rig = self.rig; G, pos = rig.solve(P); base = self._tree([self.trunk], G, pos); c = rig.i["spine01"]; out = {}
        for s in sorted("LR", key=lambda s: P["arm" + s].get("over", False)):
            if P["arm" + s].get("sure"):           # placed by eye against the face
                out[s] = np.zeros(8); continue
            o = "R" if s == "L" else "L"; tree = self._tree([self.trunk, self.arm[o]], G, pos) if P["arm" + s].get("over") else base
            ids, k = self.points[s], len(self.palm[s]); go, lift = np.zeros(3), np.zeros(5); ends = np.cumsum([k, *map(len, self.fingers[s])])
            off = np.r_[np.full(k, PALM + self.loose), np.full(len(ids) - k, FINGER)]
            for _ in range(7):
                Q = {**P, "arm" + s: self.given(P["arm" + s], go, lift, G[c])}; A, at = rig.solve(Q); d, way = self._deep(tree, rig.skin(rig.v[ids], rig.W[ids], A, at), off); left = np.zeros(5)
                for f, (a, b) in enumerate(zip(ends, ends[1:])):
                    m = d[a:b].max(); new = np.clip(lift[f] + 0.7 * max(m, 0) / 0.045, 0, 0.8); left[f] = max(m, 0) * (1 if lift[f] >= 0.8 else 0.3); lift[f] = new
                    d[a:b] = left[f] if left[f] and m > 0 else -1
                i = int(np.argmax(d))
                if d[i] < 5e-4:
                    if (left <= 0).all() and _ and np.allclose(lift, was, atol=0.02):
                        break
                else:
                    go = go + G[c].inv().apply(way[i] * d[i] * 0.95); go *= min(1, LIMIT / (np.linalg.norm(go) + 1e-9))
                was = lift.copy()
            out[s] = np.r_[go, lift]
            if P["arm" + o].get("over"):          # the other hand lies on this one, where it is now
                G, pos = rig.solve({**P, "arm" + s: self.given(P["arm" + s], go, lift, G[c])}); P = {**P, "arm" + s: self.given(P["arm" + s], go, lift, G[c])}
        return np.r_[out["L"], out["R"]]

    def given(self, a, go, lift, chest):
        a = dict(a); on = a.get("on"); a["to"] = np.asarray(a["to"], float) + (go if on == "chest" else chest.apply(go))
        curl = a.get("curl", "easy"); curl = CURLS[curl] if isinstance(curl, str) else curl
        a["curl"] = [tuple(np.array(b, float) * (1 - q) - 5.0 * q) for b, q in zip(curl, lift)]; return a

    def soft(self, f):
        """The clip f with its hands giving way."""
        once = f.tells.get("once"); n = int(np.ceil(f.seconds * (5 if once else 1.6))) + 1; n = max(n, 9); T = np.linspace(0, 1, n); way, first = [], []

        def g(t):
            if not way and t == 0.0:              # what the clothes are laid out for: no need of the rest
                v = first[0] if first else first.append(self.give(f(0.0))) or first[0]
            elif not way:
                V = np.array([self.give(f(q)) for q in (T if once else T[:-1])]); V = V if once else np.vstack([V, V[:1]])
                way.append(PchipInterpolator(T, V, axis=0) if once else PchipInterpolator(np.r_[T[-3:-1] - 1, T, T[1:3] + 1], np.vstack([V[-3:-1], V, V[1:3]]), axis=0))
            P = f(t); v = way[0](min(max(t, 0), 1)) if way else v; chest = self.rig.solve(P)[0][self.rig.i["spine01"]]
            return {**P, "armL": self.given(P["armL"], v[:3], np.clip(v[3:8], 0, 1), chest), "armR": self.given(P["armR"], v[8:11], np.clip(v[11:], 0, 1), chest)}
        g.__dict__.update(f.__dict__); g.__name__ = f.__name__; return g
