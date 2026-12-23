"""The cloth itself: an even fine mesh for each garment, a fast cloth solver (cloth.c), and the way back
to a light mesh whose folds live in its shape, its normal map and a shadow in its colour."""

from __future__ import annotations

import ctypes
import os
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree

from .raster import normals

HERE = Path(__file__).parent
CACHE = Path(os.environ.get("KW3D_CACHE", Path.home() / "w3d/cache")) / "people"


# -- an even mesh ----------------------------------------------------------------------------------------


class Surface:
    """A triangle mesh to look things up on: nearest point, as a triangle and weights."""

    def __init__(self, v, tris):
        import bpy    # noqa: F401  mathutils only exists once bpy is loaded
        from mathutils.bvhtree import BVHTree
        self.v, self.t = v, tris
        self.tree = BVHTree.FromPolygons(v.tolist(), tris.tolist(), epsilon=0.0)

    def nearest(self, p):
        from mathutils import Vector
        hit = [self.tree.find_nearest(Vector(q)) for q in p]
        k = np.array([h[2] for h in hit]); q = np.array([h[0][:] for h in hit]); a, b, c = (self.v[self.t[k, i]] for i in range(3))
        n = np.cross(b - a, c - a); nn = (n * n).sum(1) + 1e-20
        w1 = (np.cross(q - a, c - a) * n).sum(1) / nn; w2 = (np.cross(b - a, q - a) * n).sum(1) / nn
        w = np.stack([1 - w1 - w2, w1, w2], 1).clip(0, 1)
        return k, w / w.sum(1, keepdims=True)

    def carry(self, x, k, w):
        """Values kept on the mesh's corners, read off at places found by nearest()."""
        return np.einsum("ij,ij...->i...", w, x[self.t[k]])


def rim(t):
    """Open edges of a mesh, wound with it."""
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]); _, k, n = np.unique(np.sort(e, 1), axis=0, return_inverse=True, return_counts=True)
    return e[n[k.ravel()] == 1]


def split(v, t, size):
    """Halve every edge longer than `size`."""
    e, inv = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0, return_inverse=True); inv = inv.reshape(3, -1).T
    long = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1) > size; new = np.full(len(e), -1); new[long] = len(v) + np.arange(long.sum())
    out = []
    for (a, b, c), k in zip(t, new[inv]):
        n = (k >= 0).sum()
        if n == 0:
            out.append((a, b, c))
        elif n == 3:
            out += [(a, k[0], k[2]), (k[0], b, k[1]), (k[2], k[1], c), (k[0], k[1], k[2])]
        else:
            r = int(np.argmax(k >= 0)) if n == 1 else (int(np.argmin(k >= 0)) + 1) % 3       # turn it so the pattern starts at a
            a, b, c = np.roll((a, b, c), -r); k = np.roll(k, -r)
            out += [(a, k[0], c), (k[0], b, c)] if n == 1 else [(k[0], b, k[1]), (a, k[0], k[1]), (a, k[1], c)]
    return np.concatenate([v, v[e[long]].mean(1)]), np.array(out)


def remesh(v, tris, size, rounds=7):
    """Even triangles `size` metres across over the same surface. Returns (v, tris, triangle and weights on the old one)."""
    import bpy    # noqa: F401  bmesh only exists once bpy is loaded
    import bmesh
    src = Surface(v, tris); e = rim(tris)
    line = np.concatenate([v[e[:, 0]] + (v[e[:, 1]] - v[e[:, 0]]) * t for t in np.linspace(0, 1, 9)]); lines = cKDTree(line)
    y, t = v, tris
    for r in range(rounds):
        for _ in range(3):
            y, t = split(y, t, size * 1.36)
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in y]
        for q in t:
            bm.faces.new([vs[i] for i in q])
        for _ in range(3):
            short = sorted((x for x in bm.edges if x.calc_length() < size * 0.74), key=lambda x: x.calc_length())
            seen, merge = set(), {}
            for x in short:
                a, b = x.verts
                if a in seen or b in seen:
                    continue
                if a.is_boundary and b.is_boundary and not x.is_boundary:
                    continue
                na, nb = {o.other_vert(a) for o in a.link_edges}, {o.other_vert(b) for o in b.link_edges}
                if len(na & nb) != len(x.link_faces) or len(na | nb) < 5:
                    continue
                if not a.is_boundary or b.is_boundary:
                    a, b = b, a
                    na, nb = nb, na                                   # b goes, a stays
                if any((o.co - a.co).length > size * 1.36 for o in nb if o is not a):
                    continue
                merge[b] = a; seen |= na | nb | {a, b}
            if not merge:
                break
            bmesh.ops.weld_verts(bm, targetmap=merge)
        inner = [x for x in bm.edges if len(x.link_faces) == 2]
        bmesh.ops.beautify_fill(bm, faces=bm.faces[:], edges=inner, use_restrict_tag=False, method="ANGLE")
        bm.verts.index_update(); bm.verts.ensure_lookup_table()
        x = np.array([p.co[:] for p in bm.verts]); t = np.array([[p.index for p in f.verts] for f in bm.faces]); ed = rim(t)
        i = np.r_[t[:, [0, 1, 2]].ravel(), t[:, [1, 2, 0]].ravel()]; j = np.r_[t[:, [1, 2, 0]].ravel(), t[:, [0, 1, 2]].ravel()]
        A = sparse.coo_matrix((np.ones(len(i)), (i, j)), (len(x),) * 2).tocsr(); A.data[:] = 1; on = np.zeros(len(x), bool); on[ed.ravel()] = True
        B = sparse.coo_matrix((np.ones(2 * len(ed)), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), A.shape).tocsr()
        mean = lambda M, y: sparse.diags(1 / np.asarray(M.sum(1)).ravel().clip(1)) @ (M @ y)
        for _ in range(3):
            n = normals(x, t); d = mean(A, x) - x; d -= n * (d * n).sum(1, keepdims=True); db = mean(B, x) - x
            sharp = np.linalg.norm(db, axis=1) > 0.33 * size           # corners stay
            x = x + np.where(on[:, None], db * 0.4 * ~sharp[:, None], d * 0.6)
        k, w = src.nearest(x); y = src.carry(v, k, w); y[on] = line[lines.query(x[on])[1]]
        bm.free()
    k, w = src.nearest(y)
    return y, t, k, w


# -- the solver ------------------------------------------------------------------------------------------


class Link(ctypes.Structure):
    _fields_ = [("i", ctypes.c_int), ("j", ctypes.c_int), ("L", ctypes.c_float), ("pull", ctypes.c_float), ("push", ctypes.c_float)]


LINK = np.dtype([("i", "i4"), ("j", "i4"), ("L", "f4"), ("pull", "f4"), ("push", "f4")])


@lru_cache(None)
def lib():
    src = HERE / "cloth.c"; so = CACHE / f"cloth-{int(src.stat().st_mtime)}.so"
    if not so.exists():
        CACHE.mkdir(parents=True, exist_ok=True); tmp = f"{so}.{os.getpid()}"
        subprocess.run(["cc", "-O3", "-ffast-math", "-shared", "-fPIC", str(src), "-o", tmp, "-lm"], check=True); os.replace(tmp, so)
    return ctypes.CDLL(str(so))


def ptr(a, kind=ctypes.c_float):
    return a.ctypes.data_as(ctypes.POINTER(kind))


def links(flat, tris, bend, press=1.0, hemmed=0.35):
    """Threads (edges), stiffness against folding (across each edge), and long tethers that only stop stretching.
    bend: 0..1, one number or one per point."""
    n = len(flat); bend = np.broadcast_to(bend, (n,)); m = {}
    e = np.unique(np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), 1), axis=0)
    side = np.concatenate([tris[:, [0, 1, 2]], tris[:, [1, 2, 0]], tris[:, [2, 0, 1]]]); key = np.sort(side[:, :2], 1); o = np.lexsort(key.T); key, tip = key[o], side[o, 2]
    two = np.nonzero((key[1:] == key[:-1]).all(1))[0]; q = np.stack([tip[two], tip[two + 1]], 1); q = q[q[:, 0] != q[:, 1]]
    # points a few edges apart: hop outward along the mesh, keep a scatter
    A = sparse.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); r = np.random.default_rng(2)
    P = sparse.diags(1 / np.asarray(A.sum(1)).ravel().clip(1)) @ A; far = []
    for hops, every in ((3, 1), (7, 2), (16, 4)):
        for _ in range(4):
            at = np.arange(0, n, every); d = r.normal(size=3); d /= np.linalg.norm(d); go = at.copy()
            for _ in range(hops):                                # walk in one direction
                nb = [A.indices[A.indptr[g]:A.indptr[g + 1]] for g in go]
                go = np.array([b[np.argmax((flat[b] - flat[g]) @ d)] for b, g in zip(nb, go)])
            far.append(np.stack([at, go], 1)[at != go])
    far = np.concatenate(far); L = lambda x: np.linalg.norm(flat[x[:, 0]] - flat[x[:, 1]], axis=1)
    keep = L(far) > 1e-3; far = far[keep]
    # a turned hem is stiff along its edge
    nx = [[] for _ in range(n)]; [(nx[a].append(b), nx[b].append(a)) for a, b in rim(tris)]; edge = []
    for a in np.unique(rim(tris)):
        for b in nx[a]:
            back, go = a, b
            for hop in range(2, 9):
                step = [c for c in nx[go] if c != back]
                if not step:
                    break
                back, go = go, step[0]
                if hop in (2, 4, 8):
                    edge.append((a, go))
    q = np.concatenate([q, np.array(edge, int).reshape(-1, 2)]); sewn = np.r_[np.zeros(len(q) - len(edge)), np.full(len(edge), hemmed)]
    out = np.zeros(len(e) + len(q) + len(far), LINK); ij = np.concatenate([e, q, far]); out["i"], out["j"] = ij.T
    b = np.maximum((bend[q[:, 0]] + bend[q[:, 1]]) / 2, sewn)
    out["L"] = np.r_[L(e), L(q), L(far) * 1.02]; out["pull"] = np.r_[np.ones(len(e)), b, np.full(len(far), 0.6)]; out["push"] = np.r_[np.full(len(e), press), b, np.zeros(len(far))]
    # shuffle in blocks so corrections do not sweep one way
    return out[np.argsort(r.random(len(out)))]


def settle(v, flat, tris, near, thick, hold, body, body_n, carried, bend=0.05, press=1.0, rest=70, sub=10, iters=2, gravity=6.0, cling=1.0,
           damp=0.996, grip=0.4, self_=0.0, hemmed=0.35, seat=None):
    """Drape. body, body_n: (frames, points, 3); carried: the cloth as the bones alone would move it, per frame."""
    f4 = lambda a: np.ascontiguousarray(a, np.float32)
    l = np.ascontiguousarray(links(flat, tris, bend, press, hemmed)); x = f4(v).copy(); nr = np.ascontiguousarray(near, np.int32)
    B, N, H, F = f4(body), f4(body_n), f4(carried), f4(flat); n = len(x); c = ctypes.c_float
    th, ho = f4(np.broadcast_to(thick, (n,))), f4(np.broadcast_to(hold, (n,))); st = f4(seat if seat is not None else (-9, 0, 0))
    lib().settle(n, ptr(x), len(l), l.ctypes.data_as(ctypes.c_void_p), len(B), rest, B.shape[1], ptr(B), ptr(N), nr.shape[1], ptr(nr, ctypes.c_int),
                 ptr(th), ptr(ho), ptr(H), ptr(F), sub, iters, c(gravity), c(cling), c(damp), c(grip), c(self_), ptr(st))
    return x.astype(float)


# -- from fine to light ----------------------------------------------------------------------------------


def thin(v, tris, want, also=()):
    """Triangles of a lighter mesh that uses some of the same points. also: other shapes it must hold too."""
    size = np.ptp(v, axis=0).max()
    more = np.concatenate([normals(v, tris) * 0.012, *[(x - x.mean(0)) / size * 0.6 for x in also]], 1)[:, :30]
    with tempfile.TemporaryDirectory() as d:
        a, b = Path(d) / "a", Path(d) / "b"
        a.write_bytes(np.array([len(v), len(tris), want, more.shape[1]], "<i4").tobytes() + v.astype("<f4").tobytes() + more.astype("<f4").tobytes() + tris.astype("<u4").tobytes())
        subprocess.run(["node", str(HERE / "thin.mjs"), str(a), str(b)], check=True)
        return np.frombuffer(b.read_bytes(), "<u4").reshape(-1, 3).astype(int)


def hollow(v, n, k=28, wide=0.045):
    """0..1 per point: how deep it lies among the cloth around it."""
    r = np.random.default_rng(4); d, j = cKDTree(v).query(v, k=160, distance_upper_bound=wide); j = np.where(j == len(v), np.arange(len(v))[:, None], j)
    j = np.ascontiguousarray(j[:, np.sort(r.choice(np.arange(1, 160), k, replace=False))], np.int32); out = np.zeros(len(v), np.float32)
    f4 = lambda a: np.ascontiguousarray(a, np.float32); V, N = f4(v), f4(n)
    lib().hollow(len(v), ptr(V), ptr(N), k, ptr(j, ctypes.c_int), ptr(out))
    return out.astype(float)


def tidy(tris, label, small=60):
    """Give stray scraps of a panel to the panel around them."""
    from scipy.sparse.csgraph import connected_components
    side = np.sort(np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), 1); f = np.tile(np.arange(len(tris)), 3); o = np.lexsort(side.T); side, f = side[o], f[o]
    k = np.nonzero((side[1:] == side[:-1]).all(1))[0]; a, b = f[k], f[k + 1]; label = label.copy()
    for _ in range(4):
        n = np.stack([np.bincount(np.r_[a, b], np.r_[label[b] == q, label[a] == q], len(tris)) + 0.5 * (label == q) for q in range(label.max() + 1)]); label = n.argmax(0)
    for _ in range(4):
        same = label[a] == label[b]; part = connected_components(sparse.coo_matrix((np.ones(same.sum()), (a[same], b[same])), (len(tris),) * 2), directed=False)[1]
        for q in np.nonzero(np.bincount(part) < small)[0]:
            near = np.r_[label[b[(part[a] == q) & ~same]], label[a[(part[b] == q) & ~same]]]
            if len(near):
                label[part == q] = np.bincount(near).argmax()
    return label


def unwrap(v, tris, label):
    """Lay a mesh flat in panels: triangles with the same label stay together. Returns (point of each corner's
    new vertex, uv, tris) with vertices doubled along the cuts."""
    import bpy
    label = tidy(tris, np.asarray(label, int)); me = bpy.data.meshes.new("cloth"); me.from_pydata(v.tolist(), [], tris.tolist()); ob = bpy.data.objects.new("cloth", me)
    [o.select_set(False) for o in bpy.context.selected_objects]; bpy.context.scene.collection.objects.link(ob); bpy.context.view_layer.objects.active = ob; ob.select_set(True)
    me.uv_layers.new(name="uv"); by = {}
    for k, f in enumerate(me.polygons):
        for e in f.edge_keys:
            by.setdefault(e, []).append(k)
    for e in me.edges:
        f = by[e.key]; e.use_seam = bool(len(f) == 2 and label[f[0]] != label[f[1]])
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.0); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(margin=0.008, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    uv = np.zeros(len(me.loops) * 2); me.uv_layers[0].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2)
    bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
    key = np.column_stack([tris.ravel(), np.round(uv * 8192).astype(int)]); u, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    uv = uv[first]; uv[:, 1] = 1 - uv[:, 1]
    return u[:, 0], uv, inv.reshape(-1, 3)
