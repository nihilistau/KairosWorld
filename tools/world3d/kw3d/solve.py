"""Find the painter's camera from points you can see in the painting.

    from kw3d.solve import solve
    solve([((x, y, z), (px, py)), ...])      # pixels in the 1280x720 painting

Give six or more points spread over the frame (corners of walls, windows, table tops). Prints
the core.hero() call and how far off each point lands."""

from __future__ import annotations

import numpy as np
from scipy.optimize import least_squares


def project(p, pts, w=1280, h=720):
    at, look, fov, sx, sy, roll = p[:3], p[3:6], p[6], p[7], p[8], np.radians(p[9])
    f = look - at; f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    r, u = r * np.cos(roll) + u * np.sin(roll), u * np.cos(roll) - r * np.sin(roll)
    d = pts - at
    z = np.maximum(d @ f, 1e-3)
    k = 0.5 / np.tan(np.radians(fov) / 2)
    x = (d @ r) / z * k * h / w - sx + 0.5
    y = 0.5 - ((d @ u) / z * k - sy * w / h)
    return np.stack([x * w, y * h], 1)


def solve(pairs, at=(0, -2.5, 1.5), look=(0, 1, 1.0), fov=45, level=True, free_shift=True, max_fov=75, box=None):
    pts = np.array([p[0] for p in pairs], float)
    px = np.array([p[1] for p in pairs], float)

    def unpack(v):
        # at, yaw, pitch, fov, sx, sy
        yaw, pitch = v[3], 0.0 if level else v[4]
        look = v[:3] + np.array([np.sin(yaw) * np.cos(pitch), np.cos(yaw) * np.cos(pitch), np.sin(pitch)])
        return np.array([*v[:3], *look, v[5], v[6], v[7], 0.0])

    d = np.array(look, float) - np.array(at, float)
    v0 = np.array([*at, np.arctan2(d[0], d[1]), 0.0 if level else np.arctan2(d[2], np.hypot(d[0], d[1])), fov, 0, 0], float)
    lo = [-30, -30, 0.05, -3.2, -1.2, 12, -0.6 if free_shift else -1e-6, -0.6 if (free_shift or level) else -1e-6]
    hi = [30, 30, 8, 3.2, 1.2, max_fov, 0.6 if free_shift else 1e-6, 0.6 if (free_shift or level) else 1e-6]
    if box:   # ((xmin, xmax), (ymin, ymax), (zmin, zmax)) the camera must stay in
        for i, (a, b) in enumerate(box):
            lo[i], hi[i] = a, b
    fn = lambda v: np.concatenate([(project(unpack(v), pts) - px).ravel() / 5, [v[6] * 6, v[7] * 1.0]])
    best = None
    for dz in (0, 0.4, -0.4):
        for df in (0, 12, -12):
            s = v0.copy(); s[2] += dz; s[5] += df
            r = least_squares(fn, np.clip(s, np.array(lo) + 1e-6, np.array(hi) - 1e-6), bounds=(lo, hi), loss="soft_l1")
            if best is None or r.cost < best.cost:
                best = r
    p = unpack(best.x)
    e = np.linalg.norm(project(p, pts) - px, axis=1)
    q = lambda a: "(" + ", ".join(f"{x:.3f}" for x in a) + ")"
    print(f"hero({q(p[:3])}, {q(p[3:6])}, fov={p[6]:.2f}, shift={q(p[7:9])})")
    print("off by px:", " ".join(f"{x:.0f}" for x in e), "mean", round(float(e.mean()), 1))
    return p
