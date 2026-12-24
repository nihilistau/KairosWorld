"""A shaped body: the macro sliders, the face fitted to the portrait, real height, and its parts."""

from __future__ import annotations

import json

import numpy as np
from scipy import sparse
from scipy.sparse.csgraph import connected_components

from . import base
from .fit import FACES, apply, landmarks, mirror, rings, warp
from .raster import normals, triangles


class Body:
    """v: every base vertex (metres, soles at y = 0). W: skin weights. sk: skeleton."""

    def __init__(self, P):
        self.P = P
        v = getattr(P, "BASE", lambda v: v)(base.macro(**P.BODY))       # BASE: a change to the plain head before anything is fitted
        like = getattr(P, "FACE", P.__name__.split(".")[-1])       # whose fitted face
        fitted = json.loads((FACES / f"{like}.json").read_text()) if like else {"sliders": {}}
        face = dict(fitted["sliders"])
        v = apply(v, face)
        if "bumps" in fitted:
            v = warp(v, fitted["bumps"])
        self.drawn = v.copy()            # the face as fitted, before any tweak: what the portrait's pixels lie on
        for k, x in getattr(P, "FACE_TWEAK", {}).items():
            face[k] = face.get(k, 0) + x
        v = apply(v, getattr(P, "FACE_TWEAK", {}))
        for name, off, wide, push in getattr(P, "SCULPT", []):       # soft pushes by hand, the same on both sides: (landmark, offset from it, how wide, push), mm
            at, flip = v[landmarks()[name]] + np.array(off) / 1000, np.array([-1, 1, 1.0]); d = np.array(push) / 1000
            v = warp(v, {"at": [[at, at * flip]], "wide": [[wide / 1000] * 2], "push": [[d, d * flip]]})
        for k, x in getattr(P, "BODY_TWEAK", {}).items():
            for name in ((k, "r" + k[1:]) if k.startswith("l-") else (k,)):
                base.add(v, name, x)
        self.v0 = v.copy()               # the shape the painter's camera belongs to
        self.camera = {k: np.array(c) for k, c in fitted.get("camera", {}).items()}
        self.face = face
        g = base.load()
        self.quads = g["f"][g["groups"]["body"]]; self.quv = g["fuv"][g["groups"]["body"]]
        used = np.unique(self.quads); self.grown = (np.zeros(3), 1.0)
        if hasattr(P, "HEAD"):
            v = self._size_head(v, used)
        self._seat_lids(v); self._close_lips(v)
        self.scale = P.HEIGHT / np.ptp(v[used, 1]); self.floor = v[used, 1].min()
        self.v = self.real(v)
        self.sk = base.skeleton(self.v)
        for s in "LR":                   # eyes turn about the middle of the eyeball, wherever the lids put it
            i = self.sk["names"].index("eye." + s); ball = self.v[np.unique(g["f"][g["groups"][f"helper-{s.lower()}-eye"]])].mean(0)
            self.sk["tail"][i] += ball - self.sk["head"][i]; self.sk["head"][i] = ball
        self.W = base.weights(self.sk["names"])
        body = 1 - self.W[:, self.sk["names"].index("head")]
        for off, wide, push in getattr(P, "SHOULDERS", []):          # soft pushes below the head, both sides: (metres from the root of the neck, how wide, push)
            at, flip = self.sk["head"][self.sk["names"].index("neck01")] + off, np.array([-1, 1, 1.0]); d = np.array(push)
            self.v = self.v + (warp(self.v, {"at": [[at, at * flip]], "wide": [[wide] * 2], "push": [[d, d * flip]]}) - self.v) * body[:, None]
        self.tris = triangles(self.quads)
        self.n = normals(self.v, self.tris)
        self.region = self._regions(g)
        self.soft = self._soft()

    def _size_head(self, v, used):
        """Bring the head to P.HEAD metres from chin to crown, growing from the top of the spine, the neck giving way."""
        from scipy.spatial import cKDTree
        names = base.skeleton(v)["names"]; w = base.weights(names)[:, names.index("head")]
        other = np.setdiff1d(np.arange(len(v)), used)                  # eyes, lashes and joint marks go with the nearest skin
        w[other] = w[used][cKDTree(v[used]).query(v[other], k=6)[1]].mean(1)
        c = base.skeleton(v)["head"][names.index("head")]; k = 1.0
        lip = landmarks()["lip-low"]; mid = used[(np.abs(v[used, 0]) < 0.004) & (v[used, 1] < v[lip, 1]) & (v[used, 1] > v[lip, 1] - 0.045) & (v[used, 2] > v[lip, 2] - 0.022)]
        for _ in range(12):
            q = c + (v - c) * (1 + (k - 1) * w)[:, None]
            k *= self.P.HEAD / self.P.HEIGHT * np.ptp(q[used, 1]) / (q[used, 1].max() - q[mid, 1].min())
        self.grown = (c, k)
        return q

    def onto_head(self, p):
        """Where a point of the fitted face's own space (the portrait camera, say) is on the finished head."""
        c, k = self.grown
        return self.real(c + (np.asarray(p, float) - c) * k)

    def _seat_lids(self, v):
        """Lids rest on the eyeball: nothing inside it, no gap in front of it."""
        g = base.load(); R = rings()
        for s in "LR":
            ball = np.unique(g["f"][g["groups"][f"helper-{s.lower()}-eye"]]); rim = np.unique(np.r_[R["lid-up." + s], R["lid-low." + s]])
            c = v[ball].mean(0); r = np.linalg.norm(v[ball] - c, axis=1).mean()
            z = np.median(np.linalg.norm(v[rim] - c, axis=1)) - r * 1.035                     # ball forward or back to meet the lids
            v[ball] += [0, 0, z * 1.15]; c = v[ball].mean(0)
            d = v - c; l = np.linalg.norm(d, axis=1); near = (l < r * 1.35) & (d[:, 2] > 0); near[ball] = False; near[self._pocket(s)] = False
            v[near] = c + d[near] * (np.maximum(l[near], r * 1.03) / l[near])[:, None]
            v[rim] = c + d[rim] * (np.clip(l[rim], r * 1.03, r * 1.05) / l[rim])[:, None]

    @staticmethod
    def _close_lips(v):
        """The lower lip comes up to the upper one, all along, so no dark step shows between them."""
        R = rings()
        for s in "LR":
            up, low = v[R["slit." + s]], v[R["slit-low." + s]]; o = np.argsort(np.abs(up[:, 0])); x = np.abs(low[:, 0])
            to = np.stack([low[:, 0], *(np.interp(x, np.abs(up[o, 0]), up[o, i]) for i in (1, 2))], 1) + [0, 0.00015, -0.0002]
            near = np.nonzero(np.linalg.norm(v[:, None] - low, axis=2).min(1) < 0.012)[0]
            near = near[(v[near, 1] < np.interp(np.abs(v[near, 0]), np.abs(up[o, 0]), up[o, 1]) + 0.0001) | np.isin(near, R["slit-low." + s])]; near = near[~np.isin(near, R["slit." + s]) & (v[near, 0] * (1 if s == "L" else -1) > -1e-5)]
            d = np.linalg.norm(v[near][:, None] - low, axis=2); w = np.exp(-(d / 0.004) ** 2) + 1e-12
            v[near] += (w @ (to - low)) / w.sum(1, keepdims=True) * np.exp(-(d.min(1) / 0.0045) ** 2)[:, None]

    @staticmethod
    def _pocket(s):
        """Skin behind the lid's edge, round the back of the eyeball."""
        q = base.load()["f"][base.load()["groups"]["body"]]; R = rings(); rim = np.r_[R["lid-up." + s], R["lid-low." + s]]
        e = np.concatenate([q[:, [i, (i + 1) % 4]] for i in range(4)]); e = e[~np.isin(e, rim).any(1)]; n = q.max() + 1
        lab = connected_components(sparse.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (n, n)), directed=False)[1]
        inside = lab == lab[7748 if s == "L" else mirror()[7748]]
        assert inside.sum() < 1500
        return np.nonzero(inside)[0]

    def _regions(self, g):
        """Which island of the base texture each face lies on: head, ears, mouth, hands, feet, torso."""
        q = self.quv; n = len(g["uv"])
        A = sparse.coo_matrix((np.ones(len(q) * 3), (np.repeat(q[:, 0], 3), q[:, 1:].ravel())), (n, n))
        lab = connected_components(A, directed=False)[1][q[:, 0]]
        c = g["uv"][q].mean(1); out = np.full(len(q), "torso", object)
        for k in np.unique(lab):
            f = lab == k; u, v = c[f].mean(0)
            out[f] = ("ears" if u < 0.16 and v > 0.5 else "head" if u > 0.64 and v > 0.3 else "mouth" if u > 0.7 else
                      "torso" if np.ptp(c[f, 0]) > 0.5 else "hands" if u > 0.37 else "feet")
        return out

    def _soft(self):
        """The body as cloth feels it: hollows bridged, small forms smoothed over."""
        i, inv = np.unique(self.quads, return_inverse=True); t = triangles(inv.reshape(-1, 4))
        e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); n = len(i)
        A = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); A.data[:] = 1
        A = sparse.diags(1 / np.asarray(A.sum(1)).ravel()) @ A
        x = self.v[i].copy(); free = np.zeros(len(self.v)); free[np.unique(self.quads[self.region == "torso"])] = 1
        for r in ("head", "hands", "feet"):
            free[np.unique(self.quads[self.region == r])] = 0
        free = free[i]
        for _ in range(4):
            free = np.minimum(free, A @ free)
        for k in range(60):
            nn = normals(x, t); d = ((A @ x - x) * nn).sum(1)
            x = x + nn * (np.maximum(d, 0) * 0.6 * free)[:, None]           # fill hollows
        for k in range(14):
            x = x + (A @ x - x) * 0.5 * free[:, None]
        # the chest bridged by an even blur: the base mesh is dense there and keeps its points otherwise
        c = self.at("spine01"); near = np.nonzero((np.linalg.norm((x - c - [0, -0.03, 0.12]) / [1.2, 1, 1], axis=1) < 0.22) & (free > 0))[0]
        P = x[near]; Q = P; area = np.zeros(n); np.add.at(area, t.ravel(), np.repeat(np.linalg.norm(np.cross(x[t[:, 1]] - x[t[:, 0]], x[t[:, 2]] - x[t[:, 0]]), axis=1), 3))
        for _ in range(3):
            G = np.exp(-((Q[:, None] - Q) ** 2).sum(2) / (2 * 0.027 ** 2)) * area[near]; Q = G @ Q / G.sum(1, keepdims=True)
        lost = np.linalg.norm(P - c, axis=1).max() - np.linalg.norm(Q - c, axis=1).max()
        Q = Q + (Q - c) / np.linalg.norm(Q - c, axis=1, keepdims=True) * max(0, lost - 0.021) * np.clip((Q[:, 2:] - c[2] - 0.06) / 0.05, 0, 1)
        k = np.clip((0.17 - np.linalg.norm(P - c - [0, -0.03, 0.12], axis=1)) / 0.06, 0, 1) * (P[:, 2] > c[2] + 0.02) * free[near]
        x[near] = P + (Q - P) * k[:, None]
        out = self.v.copy(); out[i] = x
        return out

    def real(self, v):
        """Unscaled shape space to real size, standing on the floor."""
        return (v - [0, self.floor, 0]) * self.scale

    def bone(self, name):
        return self.sk["names"].index(name)

    def at(self, name):
        return self.sk["head"][self.bone(name)]

    def unit(self, amounts):
        """Offsets of face units, e.g. {'eyeBlink': 1} on both sides."""
        d = np.zeros_like(self.v)
        for k, x in amounts.items():
            for s in ("Left", "Right") if k + "Left" in base._index() else ("",):
                i, o = base.target(k + s); d[i] += o * x * self.scale * self.grown[1]
        return d


def cut(quads, uvs, uv):
    """Split a set of faces into its own mesh, doubling vertices along texture seams.
    Returns (base vertex numbers, uv per new vertex, triangles)."""
    key = np.stack([quads.ravel(), uvs.ravel()], 1)
    u, inv = np.unique(key, axis=0, return_inverse=True)
    return u[:, 0], uv[u[:, 1]], triangles(inv.reshape(-1, 4))
