"""The base mesh people are sculpted from (MakeHuman's, CC0), its shape targets, and its skeleton.

Everything here is in the GLB's own space: metres, Y up, facing +Z, the person's left at +X."""

from __future__ import annotations

import gzip
import json
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

ASSETS = Path(os.environ.get("KW3D_HOME", Path.home() / "w3d")) / "assets"
MH = ASSETS / "mpfb2"
UNITS = ASSETS / "faceunits01"
SCALE = 0.1    # MakeHuman works in decimetres


@lru_cache(None)
def load():
    """The base mesh: v (n,3), quads (m,4), uv (k,2), fuv (m,4), and group -> face numbers."""
    v, vt, f, ft, groups, cur = [], [], [], [], {}, None
    for line in open(MH / "3dobjs/base.obj"):
        p = line.split()
        if not p:
            continue
        if p[0] == "v":
            v.append([float(x) for x in p[1:4]])
        elif p[0] == "vt":
            vt.append([float(x) for x in p[1:3]])
        elif p[0] == "g":
            cur = groups.setdefault(p[1], [])
        elif p[0] == "f":
            q = [t.split("/") for t in p[1:]]
            q = q if len(q) == 4 else q + [q[-1]]
            cur.append(len(f))
            f.append([int(a[0]) - 1 for a in q])
            ft.append([int(a[1]) - 1 for a in q])
    return {"v": np.array(v) * SCALE, "f": np.array(f), "uv": np.array(vt), "fuv": np.array(ft),
            "groups": {k: np.array(i) for k, i in groups.items()}}


@lru_cache(None)
def _index():
    return {p.name.split(".target")[0]: p for p in [*MH.glob("targets/**/*.target.gz"), *UNITS.glob("**/*.target")]}


@lru_cache(None)
def target(name):
    """One shape target as (vertex numbers, offsets in metres)."""
    if name not in _index() and name.endswith(("Left", "Right")) and not any(UNITS.glob("**/*.target")):
        return np.zeros(0, int), np.zeros((0, 3))        # the face's expressions are a download of their own; nothing below the neck needs them
    p = _index()[name]
    text = gzip.open(p, "rt").read() if p.suffix == ".gz" else p.read_text()
    rows = [l.split() for l in text.splitlines() if l and l[0] not in "#\n"]
    rows = [r for r in rows if len(r) == 4]
    return np.array([int(r[0]) for r in rows], int), np.array([[float(x) for x in r[1:]] for r in rows]).reshape(-1, 3) * SCALE


def add(v, name, amount):
    if amount:
        i, d = target(name)
        v[i] += d * amount
    return v


def _mix(x, names):
    """x in 0..1 spread over three steps."""
    if x < 0.5:
        return [(names[0], 1 - 2 * x), (names[1], 2 * x)]
    return [(names[1], 2 - 2 * x), (names[2], 2 * x - 1)]


def macro(gender="female", muscle=0.5, weight=0.5, height=0.5, proportions=0.6, race=(1, 0, 0), cup=0.45, firm=0.6):
    """An adult body from the big sliders."""
    v = load()["v"].copy()
    g = gender
    for r, w in zip(("caucasian", "asian", "african"), race):
        add(v, f"{r}-{g}-young", w)
    for m, a in _mix(muscle, ("minmuscle", "averagemuscle", "maxmuscle")):
        for w, b in _mix(weight, ("minweight", "averageweight", "maxweight")):
            k = a * b
            if not k:
                continue
            add(v, f"universal-{g}-young-{m}-{w}", k)
            h = height * 2 - 1
            add(v, f"{g}-young-{m}-{w}-{'max' if h > 0 else 'min'}height", abs(h) * k)
            p = proportions * 2 - 1
            add(v, f"{g}-young-{m}-{w}-{'ideal' if p > 0 else 'uncommon'}proportions", abs(p) * k)
            if g == "female":
                for c, cw in _mix(cup, ("mincup", "averagecup", "maxcup")):
                    for q, qw in _mix(firm, ("minfirmness", "averagefirmness", "maxfirmness")):
                        name = f"{g}-young-{m}-{w}-{c}-{q}"
                        if cw * qw and name in _index():
                            add(v, name, k * cw * qw)
    return v


# -- skeleton ----------------------------------------------------------------------------------------

FACE = ("jaw", "levator", "oculi", "orbicularis", "oris", "risorius", "special", "temporalis", "tongue", "eye.")


def _keep(name):
    """Which bone a base bone folds into: the face rides on the head, the toes on one toe bone."""
    if name.startswith(FACE):
        return "head"
    if name.startswith("toe"):
        return "toe" + name[-2:]
    if name.startswith("breast"):
        return "spine02"
    return name


@lru_cache(None)
def _rig():
    r = json.loads((MH / "rigs/standard/rig.default.json").read_text())
    r = r.get("bones", r)
    w = json.loads((MH / "rigs/standard/weights.default.json").read_text())["weights"]
    return r, w


def joint_centre(v, cube):
    g = load()
    return v[np.unique(g["f"][g["groups"][cube]])].mean(0)


def skeleton(v):
    """Bones for a shaped body: names (parents first), parent numbers, head and tail points."""
    rig, _ = _rig()
    def point(b, end):
        e = b[end]
        if e["strategy"] == "CUBE":
            return joint_centre(v, e["cube_name"])
        if e["strategy"] == "VERTEX":
            return v[e["vertex_index"]]
        return v[e["vertex_indices"]].mean(0)
    names, parent, head, tail = [], [], [], []
    todo = [n for n in rig if _keep(n) == n]
    while todo:
        for n in list(todo):
            p = rig[n]["parent"]
            if p and _keep(p) not in names:
                continue
            names.append(n); parent.append(names.index(_keep(p)) if p else -1)
            head.append(point(rig[n], "head")); tail.append(point(rig[n], "tail"))
            todo.remove(n)
    for s in "LR":
        a = point(rig[f"toe2-1.{s}"], "head")
        names.append(f"toe.{s}"); parent.append(names.index(f"foot.{s}")); head.append(a); tail.append(a + [0, 0, 0.05])
        e = joint_centre(v, f"joint-{s.lower()}-eye")
        names.append(f"eye.{s}"); parent.append(names.index("head")); head.append(e); tail.append(e + [0, 0, 0.02])
    return {"names": names, "parent": np.array(parent), "head": np.array(head), "tail": np.array(tail)}


def weights(names):
    """Skin weights of every base vertex, (n, bones)."""
    _, w = _rig()
    out = np.zeros((len(load()["v"]), len(names)))
    for bone, rows in w.items():
        k = names.index(_keep(bone))
        for i, x in rows:
            out[i, k] += x
    s = out.sum(1, keepdims=True)
    out[s[:, 0] == 0, names.index("head")] = 1
    return out / np.where(s == 0, 1, s)
