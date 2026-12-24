"""Posing: a pose says where hips, hands, feet and eyes should be; the joints are worked out from
that. Clips are poses that drift: breath, shifting weight, a turning head."""

from __future__ import annotations

import numpy as np
from scipy.spatial.transform import Rotation as R

X, Y, Z = np.eye(3)


def unit(v):
    v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-12)


def euler(pitch=0, yaw=0, roll=0):
    """Degrees. pitch + bows forward, yaw + turns to the person's left, roll + tips to their right."""
    return R.from_euler("YXZ", [yaw, pitch, -roll], degrees=True)


def frame(a, b):
    """A turn whose x axis is a, with b in its xy plane."""
    x = unit(a); z = unit(np.cross(x, b)); return np.stack([x, np.cross(z, x), z], 1)


def carry(a0, b0, a1, b1):
    """The turn that takes direction a0 (with b0 beside it) to a1 (with b1 beside it)."""
    return R.from_matrix(frame(a1, b1) @ frame(a0, b0).T)


def between(a, b):
    a, b = unit(a), unit(b); c = np.cross(a, b); s = np.linalg.norm(c)
    return R.identity() if s < 1e-9 else R.from_rotvec(c / s * np.arctan2(s, a @ b))


def part_of(r, k):
    return R.from_rotvec(r.as_rotvec() * k)


CURLS = {   # degrees at the three joints: index, middle, ring, little; then the thumb
    "easy": [(16, 26, 12), (25, 34, 17), (31, 40, 21), (34, 42, 24), (12, 18, 14)],        # hanging loose
    "soft": [(24, 34, 16), (33, 42, 22), (38, 48, 26), (40, 48, 28), (16, 24, 18)],        # half closed
    "drape": [(7, 18, 9), (11, 23, 12), (15, 27, 14), (18, 26, 15), (8, 14, 12)],          # lying over something
    "flat": [(2, 6, 4), (3, 8, 5), (5, 9, 6), (6, 9, 7), (4, 8, 6)],
    "hold": [(34, 44, 22), (44, 52, 28), (48, 55, 30), (50, 54, 30), (22, 24, 24)],
    "open": [(0, 7, 4), (5, 11, 6), (9, 15, 8), (12, 17, 9), (-4, 4, 6)],
    "loose": [(9, 17, 8), (15, 22, 11), (19, 26, 14), (22, 27, 15), (6, 10, 9)],          # at rest, nearly straight
}


def blend(a, b, x):
    """A hand part of the way between two of the shapes above."""
    a, b = (CURLS[q] if isinstance(q, str) else q for q in (a, b))
    return [tuple(np.add(np.multiply(p, 1 - x), np.multiply(q, x))) for p, q in zip(a, b)]


def flex(curl, *more):
    """A hand shape with each finger bent a little more (degrees: index, middle, ring, little, thumb)."""
    curl = CURLS[curl] if isinstance(curl, str) else curl
    return [tuple(np.array(c) + np.array([0.8, 1.0, 0.6]) * m) for c, m in zip(curl, more)]


def four(W):
    """Skin weights with only the four strongest bones left at each point, which is all the app draws with. What is
    shaped with these looks the same there."""
    k = np.argsort(W, axis=1)[:, :-4]; W = W.copy(); np.put_along_axis(W, k, 0, axis=1); return W / W.sum(1, keepdims=True)


def few(W):
    """The same for a strip whose weights change smoothly along it: what falls away has faded to nothing first, so no step appears."""
    W = np.maximum(W - np.sort(W, axis=1)[:, -5:-4], 0); return W / W.sum(1, keepdims=True)


class Rig:
    def __init__(self, body, sole=0.0):
        sk = body.sk
        self.names, self.parent, self.head, self.tail = sk["names"], sk["parent"], sk["head"], sk["tail"]
        self.i = {n: k for k, n in enumerate(self.names)}
        self.sole = sole                       # how much the shoes lift the bare foot
        self.W, self.v, self.n, self.tris = body.W, body.v, body.n, body.tris
        self._spots = {}
        p = lambda n: self.head[self.i[n]]
        self.p = p
        self.hand = {}
        for s, sg in (("L", 1), ("R", -1)):
            f = unit(p(f"finger3-1.{s}") - p(f"wrist.{s}")); a = p(f"finger2-1.{s}") - p(f"finger5-1.{s}")
            self.hand[s] = (f, unit(np.cross(f, a)) * sg)
        self.hip = (p("upperleg01.L") + p("upperleg01.R")) / 2
        sole_low = body.v[np.unique(body.quads[body.region == "feet"]), 1].min()
        self.ankle_h = p("foot.L")[1] - sole_low
        self.arm_len = [np.linalg.norm(p("lowerarm01.L") - p("upperarm01.L")), np.linalg.norm(p("wrist.L") - p("lowerarm01.L"))]
        self.leg_len = [np.linalg.norm(p("lowerleg01.L") - p("upperleg01.L")), np.linalg.norm(p("foot.L") - p("lowerleg01.L"))]

    def spot(self, part, a, b, k, toward):
        """The skin point met on the way out from the line between joints a and b (share k along it), as the body was
        modelled. part: which skin counts, "trunk" or a limb such as "upperleg.L"."""
        key = (part, a, b, k, toward)
        if key not in self._spots:
            plain = ["".join(c for c in n if not c.isdigit()) for n in self.names]; wanted = ("spine", "pelvis.L", "pelvis.R", "upperleg.L", "upperleg.R") if part == "trunk" else (part,)
            d = self.v - self.p(a) * (1 - k) - self.p(b) * k; u = unit(toward); x = d @ u
            self._spots[key] = int(np.argmin(np.linalg.norm(d - x[:, None] * u, axis=1) + 9 * (x < 0) + 9 * (np.linalg.norm(self.n, axis=1) < 0.5) + 9 * (self.W[:, np.isin(plain, wanted)].sum(1) < 0.5)))
        return self._spots[key]

    def touched(self, spot, G, pos):
        """Where a skin point is in a pose, and which way it faces."""
        W = self.W[[spot]]; return self.skin(self.v[[spot]], W, G, pos)[0], self.turn(self.n[[spot]], W, G)[0]

    def solve(self, P):
        """Global turns (list) and joint positions for a pose dictionary."""
        n = len(self.names); G = [R.identity()] * n; pos = np.zeros((n, 3)); done = np.zeros(n, bool)
        i, p0 = self.i, self.head
        hips = euler(*P.get("hips_turn", (0, 0, 0)))
        want = np.asarray(P["hips"], float)           # where the middle of the two hip joints goes

        def place(k):
            q = self.parent[k]
            pos[k] = pos[q] + G[q].apply(p0[k] - p0[q]) if q >= 0 else want - hips.apply(self.hip - p0[k])
            done[k] = True

        def put(name, g):
            k = i[name]; place(k); G[k] = g

        put("root", hips)
        bend = P.get("spine", (0, 0, 0)); share = np.array([0.16, 0.22, 0.24, 0.22, 0.16])
        g = hips
        for name, k in zip(("spine05", "spine04", "spine03", "spine02", "spine01"), np.cumsum(share)):
            g = hips * euler(*(np.array(bend) * k)); put(name, g)
        chest = g
        look = euler(*P.get("head", (0, 0, 0)))       # the head's turn is given against the world
        rel = chest.inv() * look
        for name, k in (("neck01", 0.18), ("neck02", 0.4), ("neck03", 0.65)):
            put(name, chest * part_of(rel, k))
        put("head", look)
        eyes = look * euler(*P.get("eyes", (0, 0, 0)))
        for s in "LR":
            put(f"eye.{s}", eyes)
            sg = 1 if s == "L" else -1
            a = P["arm" + s]
            lift = a.get("shrug", 0)
            fwd = a.get("reach", 0)
            put(f"clavicle.{s}", chest * R.from_euler("ZY", [sg * lift, -sg * fwd], degrees=True))
            put(f"shoulder01.{s}", G[i[f"clavicle.{s}"]])
            place(i[f"upperarm01.{s}"])
            sh = pos[i[f"upperarm01.{s}"]]
            to = np.asarray(a["to"], float)
            if a.get("on") == "chest":
                c = i["spine01"]; to = pos[c] + chest.apply(to)
            elif a.get("on") == "hips":
                to = want + hips.apply(to)
            u0, e0, w0 = self.p(f"upperarm01.{s}"), self.p(f"lowerarm01.{s}"), self.p(f"wrist.{s}")
            up, low = self._limb(sh, to, a["elbow"], u0, e0, w0, P.get("body_poles", False) and chest)
            swing = between(chest.apply(e0 - u0), up.apply(e0 - u0)) * chest
            tw = up * swing.inv()
            k = i[f"upperarm01.{s}"]; G[k] = part_of(tw, 0.35) * swing
            put(f"upperarm02.{s}", up)
            put(f"lowerarm01.{s}", low)
            f0, m0 = self.hand[s]
            hf, hp = a.get("fingers"), a.get("palm")
            fore = unit(low.apply(w0 - e0))
            hf = unit(hf) if hf is not None else fore
            hand = carry(f0, m0, hf, hp) if hp is not None else between(low.apply(f0), hf) * low
            d = (hand * low.inv()).as_rotvec() @ fore
            put(f"lowerarm02.{s}", R.from_rotvec(fore * d * 0.55) * low)
            put(f"wrist.{s}", hand)
            for m in range(1, 5):
                put(f"metacarpal{m}.{s}", hand)
            curl = a.get("curl", "easy"); curl = CURLS[curl] if isinstance(curl, str) else curl
            grip = a.get("grip", 1.0)
            axis = np.cross(f0, m0)
            for fi, bends in zip((2, 3, 4, 5, 1), curl):
                b0 = self.p(f"finger{fi}-2.{s}") - self.p(f"finger{fi}-1.{s}"); flat = unit(b0 - m0 * (b0 @ m0))
                close = part_of(between(flat, f0), a.get("close", (0.80, 0.86, 0.90, 0.84, 0.82)[fi - 1]))     # fingers together, thumb nearer the hand
                t = 0
                for j, b in enumerate(bends):
                    t += b * grip
                    put(f"finger{fi}-{j + 1}.{s}", hand * R.from_rotvec(axis * np.radians(t)) * close)
            l = P["leg" + s]
            put(f"pelvis.{s}", hips)
            place(i[f"upperleg01.{s}"])
            h0, k0, f0_ = self.p(f"upperleg01.{s}"), self.p(f"lowerleg01.{s}"), self.p(f"foot.{s}")
            foot = euler(l.get("pitch", 0), l.get("yaw", 0), l.get("roll", 0))
            ank = np.asarray(l["to"], float)
            if l.get("flat", True):               # `to` is where the sole's middle stands; lift to the ankle
                ank = ank + [0, self.ankle_h + self.sole, 0]
            up, low = self._limb(pos[i[f"upperleg01.{s}"]], ank, l["knee"], h0, k0, f0_, None, knee=True)
            swing = between(hips.apply(k0 - h0), up.apply(k0 - h0)) * hips
            G[i[f"upperleg01.{s}"]] = part_of(up * swing.inv(), 0.4) * swing
            put(f"upperleg02.{s}", up)
            put(f"lowerleg01.{s}", low)
            if "point" in l:                      # a foot at ease: it follows the shin, toes let down this far
                foot = low * euler(l["point"])
            shin = unit(low.apply(f0_ - k0)); d = (foot * low.inv()).as_rotvec() @ shin
            put(f"lowerleg02.{s}", R.from_rotvec(shin * d * 0.4) * low)
            put(f"foot.{s}", foot)
            put(f"toe.{s}", foot * euler(-l.get("toe", 0)))
        return G, pos

    def _limb(self, a, c, pole, a0, b0, c0, local, knee=False):
        """Two-bone reach from a to c, bending toward `pole` (a direction)."""
        l1, l2 = np.linalg.norm(b0 - a0), np.linalg.norm(c0 - b0)
        d = c - a; L = np.linalg.norm(d); L1 = np.clip(L, abs(l1 - l2) + 1e-3, (l1 + l2) * 0.9995); d = d / L
        pole = np.asarray(pole, float)
        if local:
            pole = local.apply(pole)
        q = unit(pole - d * (pole @ d))
        x = (l1 ** 2 - l2 ** 2 + L1 ** 2) / (2 * L1); h = np.sqrt(max(0, l1 ** 2 - x ** 2))
        b = a + d * x + q * h; c = a + d * L1
        r0 = b0 - (a0 + unit(c0 - a0) * ((b0 - a0) @ unit(c0 - a0)))       # which way it bends at rest
        if knee:
            r0 = Z
        up = carry(b0 - a0, r0, b - a, q); low = carry(c0 - b0, r0 if knee else a0 - b0, c - b, q if knee else a - b)
        return up, low

    def skin(self, v, W, G, pos):
        """Bend points by the skeleton."""
        M = np.stack([g.as_matrix() for g in G]); t = pos - np.einsum("bij,bj->bi", M, self.head)
        A = np.einsum("vb,bij->vij", W, M); T = W @ t
        return np.einsum("vij,vj->vi", A, v) + T

    def unskin(self, x, W, G, pos):
        M = np.stack([g.as_matrix() for g in G]); t = pos - np.einsum("bij,bj->bi", M, self.head)
        A = np.einsum("vb,bij->vij", W, M); T = W @ t
        return np.linalg.solve(A, (x - T)[..., None])[..., 0]

    def turn(self, n, W, G, back=False):
        """Directions carried along with the skin, or (back) taken back to the unbent body; what the app does to normals."""
        A = np.einsum("vb,bij->vij", W, np.stack([g.as_matrix() for g in G]))
        n = np.linalg.solve(A, n[..., None])[..., 0] if back else np.einsum("vij,vj->vi", A, n)
        return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)

    def local(self, G):
        return np.array([(G[p].inv() * g if p >= 0 else g).as_quat() for g, p in zip(G, self.parent)])


def bake(rig, clip, fps=10):
    """A clip function -> times, {bone: quaternions}, {'root': places}. clip(t) takes 0..1."""
    n = int(round(clip.seconds * fps)); ts = np.linspace(0, 1, n + 1)
    Q, T = [], []
    for t in ts:
        G, pos = rig.solve(clip(t)); Q.append(rig.local(G)); T.append(pos[rig.i["root"]])
    Q = np.array(Q)
    for k in range(1, len(Q)):
        flip = (Q[k] * Q[k - 1]).sum(1) < 0; Q[k, flip] *= -1
    return ts * clip.seconds, {n: Q[:, k] for k, n in enumerate(rig.names)}, {"root": np.array(T)}
