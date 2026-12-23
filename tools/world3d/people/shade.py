"""Soft shadow where parts of a person sit close together (under the hair, chin, collar, arms),
kept in vertex colours: the app's lamps cast no shadows on people."""

import numpy as np


def occlusion(parts, rays=40, reach=0.16, seed=1):
    """How open each vertex is to the light, 0..1, for a list of mesh parts taken together."""
    import bpy    # noqa: F401  mathutils only exists once bpy is loaded
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    v = np.concatenate([p["v"] for p in parts]); n = np.concatenate([p["n"] for p in parts])
    k = np.cumsum([0] + [len(p["v"]) for p in parts])
    t = np.concatenate([p["tris"] + o for p, o in zip(parts, k)])
    tree = BVHTree.FromPolygons(v.tolist(), t.tolist(), epsilon=0.0)
    r = np.random.default_rng(seed)
    d = r.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    out = np.zeros(len(v))
    n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    for i in range(len(v)):
        q = n[i] + d * 0.98; q /= np.linalg.norm(q, axis=1, keepdims=True) + 1e-9
        o = Vector(v[i] + n[i] * 0.0012); s = 0.0
        for x in q:
            hit = tree.ray_cast(o, Vector(x), reach)[3]
            s += 1.0 if hit is None else min(1.0, hit / reach) * 0.85
        out[i] = s / rays
    return [out[a:b] for a, b in zip(k, k[1:])]


def soften(open_, part, rounds=6):
    """Even out nearness over a piece of cloth, so a crease in one pose leaves no stain in the others."""
    first, inv = np.unique(part["v"].round(5), axis=0, return_index=True, return_inverse=True)[1:]
    x = np.bincount(inv.ravel(), open_) / np.bincount(inv.ravel()); t = inv.ravel()[part["tris"]]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    n = np.bincount(e[:, 0], minlength=len(first)).clip(1)
    for _ in range(rounds):
        x = 0.4 * x + 0.6 * np.bincount(e[:, 0], x[e[:, 1]], minlength=len(first)) / n
    return x[inv.ravel()]
