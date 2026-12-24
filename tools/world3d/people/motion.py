"""The clips every avatar carries.
Loops: stand, idle2 (shifts to the other leg, looks round), talk, lean, cook, sit, sit2 (leaning back, an arm along the
backrest), perch (a high seat: a stool, the edge of a bed), lounge, recline, lie, swim; walk (on the spot: the ground runs
back under the feet at the `speed` the model tells), turnL and turnR (small steps while the app turns them, `turn` degrees a second).
Once, from stand and back to it: wave, nod, shake, shrug, laugh, point, think, beckon, reach, sip.
All move a little all the time: breath, weight, gaze. Who does what, and how, is in each person's MANNER."""

from __future__ import annotations

import numpy as np
from scipy.interpolate import PchipInterpolator

from .fit import PROFILE
from .pose import CURLS, blend, euler, flex, unit
from .touch import Touch

TAU = 2 * np.pi


def s(t, k=1, ph=0.0):
    return np.sin(TAU * (k * t + ph))


def keys(t, *at):
    """Ease through values given as (time, value), 0..1, and back round to the first."""
    at = sorted(at); T = [a for a, _ in at]; V = [np.array(v, float) for _, v in at]; T.append(T[0] + 1); V.append(V[0])
    t = t if t >= T[0] else t + 1; k = max(i for i, x in enumerate(T[:-1]) if x <= t); x = (t - T[k]) / (T[k + 1] - T[k]); x = x * x * x * (x * (6 * x - 15) + 10)
    return V[k] + (V[k + 1] - V[k]) * x


def glance(t, at):
    """Hold a value, move quickly, hold the next: [(time, value), ...] over 0..1, closing the loop."""
    ks = sorted(at); v = np.array(ks[-1][1], float)
    out = v.copy(); prev = v
    for when, val in ks:
        val = np.array(val, float); x = np.clip((t - when) / 0.05, 0, 1); x = x * x * (3 - 2 * x)
        out = out + (val - prev) * x; prev = val
    return out


def bump(t, at, wide):
    """0, rising to 1 around a moment, and back: one small move in a clip."""
    d = abs((t - at + 0.5) % 1 - 0.5); return float(np.clip(1 - d / wide, 0, 1) ** 2 * (3 - 2 * np.clip(1 - d / wide, 0, 1)))


def mirror(P):
    """The same pose, left for right."""
    flip = lambda a: {q: np.array(v, float) * (-1, 1, 1) if q in ("to", "elbow", "fingers", "palm", "knee") else -v if q in ("yaw", "roll") else v for q, v in a.items()}
    turned = {q: (P[q][0], -P[q][1], -P[q][2]) for q in ("hips_turn", "spine", "head", "eyes") if q in P}
    return {**P, "hips": np.array(P["hips"], float) * (-1, 1, 1), **turned, "armL": flip(P["armR"]), "armR": flip(P["armL"]), "legL": flip(P["legR"]), "legR": flip(P["legL"])}


def seconds(n, fps=10, drape=None, **tells):
    """How long a clip lasts, how finely it is written, whose folds it borrows, and what the app is told about it."""
    def wrap(f):
        f.seconds, f.fps, f.tells = n, fps, tells
        if drape:
            f.drape = drape
        return f
    return wrap


def ring(*at):
    """A smooth closed curve through (time, value) over 0..1 that never overshoots."""
    T, V = np.array(sorted(at)).T; f = PchipInterpolator(np.r_[T[-2:] - 1, T, T[:2] + 1], np.r_[V[-2:], V, V[:2]]); return lambda t: float(f(t % 1))


def ease(x):
    x = np.clip(x, 0, 1); return x * x * x * (x * (6 * x - 15) + 10)


def hold(t, a, b, c, d):
    """0, rising to 1 between a and b, back to 0 between c and d."""
    return float(ease((t - a) / (b - a)) * (1 - ease((t - c) / (d - c))))


def clips(rig, manner):
    """manner: stand 'hip'|'hold'|'easy'|'clasp', talk 'hip'|'both'|'low'|'wide', lean 'folded'|'hug'|'bench'|'edges', hand: the one that gestures,
    walk (its measures, see gait),
    sit 'cross'|'side'|'forward'|'back', lounge 'curled'|'ankles'|'open'|'laced', tilt and nod of the head (degrees), and a few of
    the body's own measures (belly, knees, lap, seat, loose: how far its clothes stand off)."""
    H = rig.p("upperleg01.L")[1] + rig.sole          # hip joints above the floor, legs straight
    sh = abs(rig.p("upperarm01.L")[0]); hipx = abs(rig.p("upperleg01.L")[0])
    k = H / 0.88                                     # size against a middling adult
    thigh, shin = rig.leg_len
    drop = rig.p("upperarm01.L")[1] - rig.p("spine01")[1]
    arm = sum(rig.arm_len); off = manner.get("loose", 0.0)
    mine = np.isin(np.char.rstrip(np.array(["".join(c for c in n if not c.isdigit()) for n in rig.names]), ".LR"), ["upperleg", "pelvis", "spine", "root"]); by = np.abs(rig.v[:, 1] - H + 0.06) < 0.14
    wide = np.abs(rig.v[by & (rig.W[:, mine].sum(1) > 0.8), 0]).max()      # half the breadth of hips and thighs, where the hands hang
    beside = max(sh + 0.050, wide + 0.028) - sh - 0.050                    # so an arm hangs this much farther out
    tilt = manner.get("tilt", 0); nod = manner.get("nod", 0); belly = manner.get("belly", 0.14)
    eye0 = manner.get("eyes", 0)

    def hang(side, t, x=0.050, z=0.045, bend=0.945, curl="loose", turn=0.0):
        """An arm at rest: a little bent, the palm toward the thigh and somewhat back."""
        g = 1 if side == "L" else -1
        return {"to": (g * (sh + x + beside + off + 0.002 * s(t, 1, .2)), drop - arm * bend + 0.003 * s(t, 1, .1), z + 0.005 * s(t, 1, .3 + 0.1 * g)), "on": "chest", "shrug": -5,
                "elbow": (g * 0.20, 0, -1), "fingers": (-g * 0.10, -1, 0.20 + turn), "palm": (-g * 0.80, 0.05, -0.62), "curl": flex(curl, *(3 * s(t, 1, 0.1 * i + (0.4 if g > 0 else 0)) for i in range(5)))}

    idle = {"to": (0, 0, 0), "elbow": (0, 0, -1)}

    def laid(P, side, spot, fingers, gap=0.010, curl="drape", back=0.080, dip=0.10, shift=(0, 0, 0), **o):
        """A hand lying on the body itself: its palm on a skin point (see Rig.spot) of the pose so far, the fingers along the skin.
        gap: cloth between; back: from the wrist to where it touches; dip: how far the fingers point down onto it."""
        p, n = rig.touched(rig.spot(*spot), *rig.solve({"armL": idle, "armR": idle, **P})); f = unit(fingers); f = unit(f - n * (f @ n)); f = unit(f - n * dip)
        return {"to": p + n * (gap + 0.017) - f * back + np.array(shift), "fingers": f, "palm": -n - f * dip, "curl": curl, "shrug": -3, **o}

    def upon(P, side, other, fingers, along=0.055, gap=0.030, turn=(0, 0, 0), curl="drape", **o):
        """A hand lying on the back of the other one."""
        G, pos = rig.solve({"arm" + side: idle, **P}); w = rig.i["wrist." + other]; f, m = (G[w].apply(q) for q in rig.hand[other]); f1 = unit(fingers)
        return {"to": pos[w] + f * along - m * gap - f1 * 0.075, "fingers": f1, "palm": m + np.array(turn), "curl": curl, "shrug": -3, **{"over": True, **o}}

    def between(P, a, b, x):
        """An arm part of the way from one place to another, whatever each is measured from."""
        G, pos = rig.solve({"armL": idle, "armR": idle, **P}); hips = G[rig.i["root"]]; c = rig.i["spine01"]
        at = lambda q: pos[c] + G[c].apply(q["to"]) if q.get("on") == "chest" else np.array(P["hips"]) + hips.apply(q["to"]) if q.get("on") == "hips" else np.array(q["to"], float)
        out = {q: unit(a[q]) * (1 - x) + unit(b[q]) * x for q in ("elbow", "fingers", "palm")}
        return {"to": at(a) * (1 - x) + at(b) * x, "curl": blend(a["curl"], b["curl"], x), "shrug": a.get("shrug", 0) * (1 - x) + b.get("shrug", 0) * x, **out}

    def folded(P, t):
        """Arms folded: the left hand goes under the right arm, the right one lies on the left upper arm."""
        b = 0.002 * s(t, 2)
        P["armL"] = laid(P, "L", ("trunk", "spine03", "spine02", 0.80, (-0.8, 0, 1)), (-1, 0.05, -0.45), gap=0.016 + off, back=0.085 + b, elbow=(1.5, -0.35, 0.1), reach=8)
        P["armR"] = laid(P, "R", ("upperarm.L", "upperarm01.L", "lowerarm01.L", 0.70, (1, 0.3, 0.1)), (1, 0.34, 0.0), over=True, gap=0.014 + 0.6 * off, back=0.070 - b, elbow=(-1.5, -0.5, 0.45), reach=12,
                         curl=flex("drape", 6, 7, 8, 9 + 5 * bump(t, 0.62, 0.05), 0))

    def alive(P, t):
        """Hands at rest are never quite still: the fingers breathe, and each hand stirs once in a clip."""
        for side, at in (("armL", 0.38), ("armR", 0.71)):
            a = P[side] = dict(P[side]); a["curl"] = flex(a.get("curl", "easy"), *(1.6 * s(t, 1, 0.12 * i + at) + 6 * bump(t, at + 0.018 * i, 0.05) for i in range(4)), 2 * s(t, 1, at))
            a["to"] = np.array(a["to"], float) + (0.004 * s(t, 1, at), 0.004 * bump(t, at, 0.10), 0.010 * bump(t, at, 0.10))
        return P

    def legs(L, R):
        """Each: x, z, yaw, then anything else for that leg."""
        out = {}
        for q, g, (x, z, yaw, *o) in (("legL", 1, L), ("legR", -1, R)):
            out[q] = {"to": (g * x, 0, z), "yaw": g * yaw, "knee": (g * 0.18, 0, 1), **(o[0] if o else {})}
        return out

    gazes = {   # where each looks while standing about: (when, (down, to their left))
        "hip": [(0.02, (0, 0)), (0.34, (-3, 9)), (0.52, (0, 0)), (0.80, (2, -4)), (0.88, (0, 0))],             # a slow look over her shoulder
        "hold": [(0.02, (0, 0)), (0.44, (13, -7)), (0.66, (0, 0)), (0.86, (-1, 4)), (0.93, (0, 0))],           # down at her hands, and up again
        "easy": [(0.02, (0, 0)), (0.26, (-4, -12)), (0.50, (0, 0)), (0.74, (3, 6)), (0.82, (0, 0))],        # round the room
        "clasp": [(0.02, (0, 0)), (0.30, (2, 7)), (0.40, (0, 0)), (0.70, (6, 0)), (0.78, (0, 0))]}            # calm, one small nod

    def upright(t, side, sway=1.0):
        """Standing with the weight on one leg (side +1 their left): that hip high and out, the other knee loose,
        the shoulders tipped back the other way."""
        w = s(t, 1) * sway; b = s(t, 2); c = manner.get("ease", 1.0) * side; q = 1 if side > 0 else -1
        P = {"hips": (0.040 * c + 0.010 * w, H - 0.012 - 0.006 * abs(c), 0.0), "hips_turn": (3, -5.0 * c + 1.6 * w, -4.6 * c - 0.9 * w),
             "spine": (-3.0 + 0.8 * b, 3.0 * c, 7.6 * c + 1.2 * w)}
        near, far = (hipx - 0.048, -0.015, 6), (hipx + 0.045, 0.075, 24, {"knee": (-0.35 * q if q < 0 else 0.35, 0, 1)})
        P.update(legs(near, far) if q > 0 else legs(far, near)); return P

    @seconds(8)
    def stand(t):
        m = manner.get("stand", "loose"); side = manner.get("weight", 1); g = glance(t, gazes.get(m, [(0, (0, 0))])); P = upright(t, side)
        if m == "easy":                      # rocks on his heels
            P["hips"] = np.add(P["hips"], (0, 0, 0.011 * s(t, 1, .3) + 0.004 * s(t, 2, .1)))
        P["head"] = (nod + 0.8 * s(t, 2, .2) + 0.5 * g[0], 2.0 * s(t, 1, .1) + g[1] * 0.45, tilt + 1.2 * s(t, 1, .35)); P["eyes"] = (g[0] * 0.6 + eye0, g[1] * 0.7, 0)
        own_arms(P, m, t); return P

    def own_arms(P, m, t):
        """What each does with their hands when they do nothing."""
        P["armL"], P["armR"] = hang("L", t), hang("R", t, z=0.030, bend=0.955)
        if m == "hip":                       # a hand on the hip that carries the weight, the other arm loose
            tap = [4 * bump(t, 0.55 + 0.02 * i, 0.03) + 4 * bump(t, 0.63 + 0.02 * i, 0.03) for i in (3, 2, 1, 0)]      # its fingers drum once
            P["armR"] = laid(P, "R", ("trunk", "spine04", "spine03", 0.0, (-1, 0, 0.18)), (0.25, -0.50, 0.85), gap=0.006 + off, elbow=(-1, -0.1, -0.62), curl=flex("drape", *tap, 0), shrug=1)
            P["armL"] = hang("L", t, x=0.035, z=0.055, bend=0.93)
        elif m == "hold":                    # both hands before her waist, one lightly round the other's wrist, moving a little along it
            slide = 0.014 * bump(t, 0.55, 0.16)
            P["armL"] = {"to": (0.050, 0.120 * k + 0.002 * s(t, 2), belly + 0.085 + off), "on": "hips", "elbow": (1, -0.35, -0.30), "fingers": (-0.88, -0.40, 0.22), "palm": (-0.30, 0.0, -1), "curl": flex("soft", *(-6 + 2 * s(t, 1, 0.1 * i) for i in range(5))), "shrug": -4}
            P["armR"] = upon(P, "R", "L", (0.95, -0.30, 0.02), over=False, along=-0.006 - slide, gap=0.027, elbow=(-1, -0.45, -0.20), curl=flex("drape", 12, 13, 15, 16, 10), shrug=-4)
        elif m == "clasp":                   # one hand round the other wrist, low in front
            P["armL"] = {"to": (0.045, 0.070 * k + 0.002 * s(t, 2), belly + 0.070 + off), "on": "hips", "elbow": (1, 0, -0.45), "fingers": (-0.80, -0.56, 0.20), "palm": (-0.35, 0.10, -1), "curl": flex("soft", *(2 * s(t, 1, 0.1 * i) for i in range(5))), "shrug": -4}
            P["armR"] = upon(P, "R", "L", (0.86, -0.46, 0.04), over=False, along=0.004, gap=0.028 + 0.002 * s(t, 2), elbow=(-1, 0, -0.45), curl=flex("drape", 14, 16, 18, 20 + 8 * bump(t, 0.6, 0.05), 12), shrug=-4)
        elif m == "easy":                    # both arms loose; once he taps a rhythm on his thigh
            tap = [9 * bump(t, 0.52 + 0.015 * i, 0.03) + 9 * bump(t, 0.60 + 0.015 * i, 0.03) for i in (3, 2, 1, 0)]
            P["armR"] = hang("R", t, z=0.055, bend=0.935, curl=flex("loose", *tap, 0)); P["armL"] = hang("L", t, z=0.020, bend=0.950)

    def gesture(g, x, y, z, fingers, palm, curl):
        return {"to": (g * x, drop + y * k, z * k), "on": "chest", "elbow": (g * 0.5, -1, -0.55), "fingers": (g * fingers[0], *fingers[1:]), "palm": (g * palm[0], *palm[1:]), "curl": curl, "shrug": -3}

    def move(t, g, at):
        """A hand moving through places: (time, (x, y, z), fingers, palm, how open 0..1)."""
        v = keys(t, *[(a, [*p, *f, *q, o]) for a, p, f, q, o in at])
        return gesture(g, *v[:3], v[3:6] * [1, 1, 0.75] + [-0.32, 0.08, 0], v[6:9] * [1, 0.5, 1] - [0.5, 0, 0.1], flex(blend("loose", "open", v[9]), *(4 * s(t, 3, 0.09 * i) for i in range(5))))

    @seconds(9)
    def talk(t):
        m = manner.get("talk", "both"); side = manner.get("weight", 1)
        g = glance(t, [(0.05, (0, 0)), (0.36, (-2, 9)), (0.52, (0, 0)), (0.80, (3, -6)), (0.90, (0, 0))]); P = upright(t, side * 0.75)
        nods = 1.8 * s(t, 5, .1) * keys(t, (0, [0.3]), (0.25, [1]), (0.5, [0.2]), (0.75, [0.8]))[0]
        P["head"] = (nod + nods + g[0] * 0.5, 3 * s(t, 1, .2) + g[1] * 0.6, tilt * 0.8 + 2.4 * s(t, 1, .4)); P["eyes"] = (g[0] * 0.5 + eye0 * 0.5, g[1] * 0.6, 0)
        w = off + 0.02
        low = (sh - 0.035 + w, -0.265, 0.250), (-0.55, 0.02, 1), (-0.80, 0.15, -0.45), 0.1                # waiting in front of the waist
        if m in ("hip", "wide"):              # one hand talks, wide and easy
            P["armR" if m == "wide" else "armL"] = move(t, -1 if m == "wide" else 1, [(0.00, *low), (0.14, (sh + 0.055 + w, -0.215, 0.255), (0.05, 0.30, 1), (-0.45, 0.85, -0.25), 0.9), (0.30, (sh + 0.065 + w, -0.240, 0.250), (0.15, 0.16, 1), (-0.55, 0.78, -0.2), 1.0),
                                                                      (0.46, (sh + 0.03 + w, -0.285, 0.235), (-0.35, 0.05, 1), (-0.75, 0.45, -0.3), 0.3), (0.62, (sh - 0.015 + w, -0.180, 0.265), (-0.45, 0.42, 1), (-0.80, 0.25, -0.5), 0.6), (0.80, *low)])
        if m == "hip":
            q = stand(t); P.update({k: q[k] for k in ("armR", "hips", "hips_turn", "spine", "legL", "legR")})
        elif m == "wide":
            P["armL"] = hang("L", t, z=0.060 + 0.012 * s(t, 2, .3), bend=0.915)
        elif m == "both":                     # the right hand leads; the left one rests on her stomach and joins in once
            P["armR"] = move(t, -1, [(0.00, *low), (0.13, (sh + 0.045 + w, -0.170, 0.260), (-0.05, 0.38, 1), (-0.50, 0.80, -0.3), 0.9), (0.27, (sh + 0.055 + w, -0.205, 0.250), (0.12, 0.18, 1), (-0.60, 0.72, -0.2), 1.0), (0.44, (sh + 0.01 + w, -0.150, 0.265), (-0.35, 0.40, 1), (-0.75, 0.40, -0.4), 0.7), (0.66, (sh + 0.00 + w, -0.235, 0.260), (-0.40, 0.22, 1), (-0.80, 0.40, -0.4), 0.4), (0.82, *low)])
            still = laid(P, "L", ("trunk", "spine03", "spine02", 0.2, (0.12, 0, 1)), (-1, 0.05, -0.10), gap=0.010 + off, elbow=(1, -0.4, -0.35))
            P["armL"] = between(P, still, gesture(1, sh + 0.045 + w, -0.290, 0.235, (0.05, 0.02, 1), (-0.90, 0.60, -0.25), flex("open", 2, 3, 4, 5, 2)), bump(t, 0.36, 0.22))
        elif m == "low":                      # small moves of one hand near the waist, the other hanging
            P["armL"] = move(t, 1, [(0.00, *low), (0.18, (sh + 0.040 + w, -0.255, 0.245), (0.0, 0.15, 1), (-0.55, 0.75, -0.3), 0.7), (0.34, (sh + 0.06 + w, -0.275, 0.230), (0.15, 0.08, 1), (-0.45, 0.85, -0.25), 0.8), (0.55, *low), (0.70, (sh + 0.01 + w, -0.240, 0.255), (-0.3, 0.2, 1), (-0.8, 0.4, -0.3), 0.3), (0.84, *low)])
            P["armR"] = hang("R", t, z=0.055 + 0.010 * s(t, 2, .2), bend=0.920)
        return P

    @seconds(9)
    def lean(t):
        b = s(t, 2); w = s(t, 1); m = manner.get("lean", "folded")
        g = glance(t, [(0.04, (0, 0)), (0.32, (4, -12)), (0.50, (0, 0)), (0.72, (-2, 7)), (0.84, (0, 0))])
        # the bench's edge is 10 cm behind the origin: hips back against it, feet a step forward, one crossed over
        tall = max(0.0, H - 0.88) if m == "edges" else 0.0; P = {"hips": (0.004 * w, H - 0.040 - 0.30 * tall, 0.020), "hips_turn": (-4, 1.5 * w, 1.6 + 1.0 * w), "spine": (4 + 55 * tall + 0.8 * b, 3, -2.4 - 1.0 * w),
             "head": (nod + g[0] * 0.5, 2.0 * s(t, 1, .1) + g[1] * 0.6, tilt + 1.2 * s(t, 1, .3)), "eyes": (g[0] * 0.5 + eye0, g[1] * 0.6, 0)}
        P.update(legs((hipx - 0.020, 0.185, 10), (hipx - 0.025, 0.300, 12, {"knee": (-0.12, 0, 1)})))
        edge = lambda g: {"to": (g * (hipx + 0.150 + off), 0.962, -0.125 if m == "bench" else -0.115), "elbow": (g * 0.75, 0, -1), "fingers": (g * 0.62, -0.42, 1), "palm": (g * 0.05, -1, -0.45), "curl": flex("drape", 14, 14, 14, 14, 4), "shrug": 8}
        if m in ("folded", "hug"):
            folded(P, t)
        elif m == "bench":                    # one hand on the edge, the other on her thigh
            P["armR"] = edge(-1); P["armL"] = laid(P, "L", ("upperleg.L", "upperleg01.L", "lowerleg01.L", 0.24, (0.25, 0, 1)), (-0.35, -1, 0.1), gap=0.012, elbow=(1, 0, -0.6))
        elif m == "edges":                    # both hands on it, beside his hips
            P["armL"], P["armR"] = edge(1), edge(-1)
        if m == "hug":
            P = mirror(P)
        return alive(P, t)

    @seconds(7)
    def cook(t):
        """At a bench 91 cm high whose edge is 35 to 40 cm in front: one hand resting on it, the other busy."""
        w = s(t, 1); a = TAU * 3 * t; stir = keys(t, (0.0, [1]), (0.42, [1]), (0.52, [0]), (0.68, [0]), (0.80, [1]))[0]
        g = glance(t, [(0.03, (0, 0)), (0.52, (-16, 8)), (0.72, (0, 0))])
        P = {"hips": (0.012 * w, H - 0.012, 0.070), "hips_turn": (4, 2 * w, 1.6 + 1.2 * w), "spine": (13 + 80 * max(0.0, H - 0.90) + 0.8 * s(t, 2), 4 + 2 * w, -2.0 - 1.6 * w),
             "head": (30 + g[0] + 1.2 * s(t, 2, .3), 3 * s(t, 1, .1) + g[1], tilt * 0.6 + 1.5 * s(t, 1, .4)), "eyes": (8 + g[0] * 0.4, g[1] * 0.3, 0)}
        P.update(legs((hipx + 0.02, 0.05, 8), (hipx + 0.03, 0.095, 16)))
        P["armR"] = {"to": (-0.120 + 0.020 * np.cos(a) * stir, 1.010, 0.455 + 0.016 * np.sin(a) * stir), "elbow": (-1, -0.85, -0.35), "fingers": (0.40, -0.45, 1), "palm": (0.70, -0.62, -0.2), "curl": "hold", "shrug": -3}
        P["armL"] = {"to": (0.200 + off * 0.5, 0.965, 0.375 + 0.003 * w), "elbow": (1, -0.40, -0.65), "fingers": (-0.30, -0.10, 1), "palm": (-0.05, -1, -0.1), "curl": "drape", "shrug": -2}
        return P

    thick = manner.get("seat", 0.085)        # hip joint above the seat, flesh and cloth pressed
    press = manner.get("lap", 0.095); kx = manner.get("knees", 0.02)      # wrists above the hip joints; how far apart the knees fall

    def seated(t, feet, yaw=0.0):
        """Sitting upright near the front of a seat 46 cm high. feet: how the lower legs hang: 'floor' or 'high'."""
        b = s(t, 2); w = s(t, 1); floor = -0.46; m = manner.get("sit", "back"); high = feet == "high"
        g = glance(t, [(0.05, (0, 0)), (0.30, (3, 11)), (0.46, (0, 0)), (0.70, (6, -8)), (0.80, (0, 0))])
        z0 = 0.050; pitch, bow = {"forward": (1, 17), "back": (-20, 9), "side": (-13, 9), "cross": (-18, 8)}[m]
        P = {"hips": (0.003 * w, thick, z0), "hips_turn": (pitch, {"side": -10, "cross": -8}.get(m, 0) + 1.0 * w, 0.8 * w), "spine": (bow + 0.9 * b, {"side": 8, "cross": 6}.get(m, 0) + 2 * s(t, 1, .2), {"side": 3, "cross": 2 if high else 6, "back": 0 if high else -5}.get(m, 0) - 1.0 * w),
             "head": (nod + g[0] * 0.5 + s(t, 2, .2), 2 * s(t, 1, .15) + g[1] * 0.6, tilt + 1.4 * s(t, 1, .35)), "eyes": (g[0] * 0.4 + eye0, g[1] * 0.6, 0)}
        dz = z0 + thigh; tip = {"pitch": 24} if high else {}
        def foot(x, z, yaw, y=0.0, knee=None, **o):
            g_ = 1 if yaw >= 0 or x > 0 else -1
            return {"to": (x, floor + y, z), "yaw": yaw, "knee": knee, **tip, **o}
        if m == "side":                       # knees together, both feet drawn to her left
            P["legL"], P["legR"] = foot(0.185, dz - 0.045, 14, knee=(-0.10, 1, 0.9)), foot(0.020, dz + 0.02, 6, knee=(-0.22, 1, 0.9))
        elif m == "cross":                    # crossed at the ankles
            P["legL"], P["legR"] = foot(-0.045, dz + 0.105, 6, knee=(0.42, 1, 0.8)), foot(0.030, dz - 0.020, -14, knee=(-0.32, 1, 0.8), **({} if high else {"pitch": 16}))
        else:
            back = 0.060 if m == "forward" else 0.0
            P["legL"], P["legR"] = foot(hipx + kx, dz - 0.045 - back, 12, knee=(0.18, 1, 0.6)), foot(-(hipx + kx + 0.015), dz + 0.055 - back, -16, knee=(-0.20, 1, 0.6))
        def lap(side, along, fingers, toward=0.0, **o):      # a hand on its own thigh, this share of the way to the knee
            g_ = 1 if side == "L" else -1
            return laid(P, side, ("upperleg." + side, "upperleg01." + side, "lowerleg01." + side, along, (g_ * toward, 0, 1)), fingers, gap=0.010, elbow=(g_, -0.5, -0.6), **o)
        if m == "forward":                    # forearms along the thighs, one hand in the other between the knees
            P["armL"] = {"to": (0.104, thick + 0.095, z0 + thigh * 0.90), "elbow": (1, -0.25, -0.5), "fingers": (-0.80, -0.42, 0.55), "palm": (-0.25, -0.75, -0.55), "curl": "drape", "shrug": -2}
            P["armR"] = {"to": (-0.054, thick + 0.066 + 0.004 * s(t, 2, .3), z0 + thigh * 0.95 + 0.006 * s(t, 1, .1)), "elbow": (-1, -0.25, -0.5), "fingers": (0.72, -0.50, 0.55), "palm": (0.45, 0.10, -0.75), "curl": "soft", "shrug": -2}
        elif m == "side" or (m == "cross" and high):      # one hand on the other in the lap
            P["armR"] = lap("R", 0.56, (0.80, 0, 0.6), toward=-0.3); P["armL"] = upon(P, "L", "R", (-0.95, -0.25, 0.4), gap=0.034, elbow=(1, 0.3, -0.1))
        elif m == "cross":                    # one hand high on her thigh, the other nearer the knee
            P["armR"] = lap("R", 0.34, (0.75, 0, 0.75), toward=-0.1); P["armL"] = lap("L", 0.60, (-0.45, 0, 1))
        else:
            P["armR"] = lap("R", 0.62, (0.30, 0, 1)); P["armL"] = lap("L", 0.36, (-0.80, 0, 0.7), toward=-0.1)
        return alive(P, t)

    @seconds(9)
    def sit(t):
        return seated(t, "floor")

    @seconds(9)
    def perch(t):
        return seated(t, "high")
    perch.drape = "sit"                       # the same folds: only the feet differ

    @seconds(10)
    def lounge(t):
        """Back in the corner of a deep sofa."""
        b = s(t, 2); w = s(t, 1); floor = -0.46; m = manner.get("lounge", "open")
        g = glance(t, [(0.05, (0, 0)), (0.36, (4, -14)), (0.55, (0, 0)), (0.75, (-2, 9)), (0.85, (0, 0))])
        P = {"head": (nod + g[0] * 0.5, 4 + 2 * s(t, 1, .1) + g[1] * 0.6, tilt + 2 + 1.5 * s(t, 1, .3)), "eyes": (g[0] * 0.4 + eye0 * 0.5, g[1] * 0.6, 0)}
        if m == "curled":                     # both legs drawn up beside her on the seat
            P.update({"hips": (0.02, thick + 0.004, 0.02), "hips_turn": (-16, 14, 5 + 0.5 * w), "spine": (12 + 1.0 * b, -10, -9 - 0.6 * w)})
            P["legR"] = {"to": (-0.40, 0.060, 0.270), "flat": False, "point": 24, "knee": (0.45, 0.35, 1)}
            P["legL"] = {"to": (-0.270, 0.070, 0.410), "flat": False, "point": 20, "knee": (0.75, 0.55, 1)}
            P["armL"] = {"to": (0.135, thick + press + 0.096, 0.02 + thigh * 0.50 + 0.003 * b), "elbow": (1, -0.5, -0.5), "fingers": (-0.38, 0.16, 1), "palm": (-0.12, -1, 0.2), "curl": "drape", "shrug": -4}
            P["armR"] = {"to": (-0.190, 0.245, 0.225 + 0.003 * b), "elbow": (-1, -0.2, -0.8), "fingers": (-0.05, -0.16, 1), "palm": (0.12, -1, -0.15), "curl": "drape", "shrug": -3}
        else:                                 # low in the seat, legs stretched
            P.update({"hips": (0, thick + 0.004, 0.115), "hips_turn": (-30, 0, 0.6 * w), "spine": (15 + 1.0 * b, 2, -0.6 * w)}); z = 0.115 + thigh
            P["legL"] = {"to": (hipx + 0.055, floor, z + 0.020), "yaw": 14, "knee": (0.24, 1, 0.5)}
            P["legR"] = {"to": (-(hipx + 0.085), floor, z + 0.110), "yaw": -20, "knee": (-0.26 + 0.02 * w, 1, 0.5)}
            if m == "ankles":                 # stretched out, one foot over the other
                P["legL"].update(to=(0.015, floor, z + 0.070), knee=(0.30, 1, 0.5)); P["legR"].update(to=(-0.035, floor, z + 0.150), yaw=-10, knee=(-0.34, 1, 0.5), pitch=18)
            if m in ("laced", "ankles"):      # one hand on the other, on the stomach
                P["armR"] = laid(P, "R", ("trunk", "spine04", "spine03", 0.0, (0.38, 0, 1)), (1, -0.12, 0.10), gap=0.014 + off, elbow=(-1, -0.2, 0.2))
                P["armL"] = upon(P, "L", "R", (-1, -0.12, 0.05), along=0.075, elbow=(1, -0.5, -0.3))
            else:                             # one on a thigh, one on the seat
                P["armL"] = laid(P, "L", ("upperleg.L", "upperleg01.L", "lowerleg01.L", 0.45, (0.1, 0, 1)), (-0.40, 0, 1), elbow=(1, -0.5, -0.5))
                P["armR"] = {"to": (-(hipx + 0.175), 0.035, 0.080), "elbow": (-1, 0, -0.8), "fingers": (-0.15, -0.04, 1), "palm": (0.10, -1, -0.1), "curl": "flat", "shrug": 0}
        return alive(P, t)

    @seconds(10)
    def recline(t):
        """Sitting back with the legs up: on a bed against the pillows, a sun lounger, in a bath."""
        b = s(t, 2); w = s(t, 1); L = thigh + shin; q = manner.get("knees", 0)
        g = glance(t, [(0.05, (0, 0)), (0.34, (3, -12)), (0.52, (0, 0)), (0.74, (-2, 10)), (0.86, (0, 0))])
        P = {"hips": (0, thick + 0.004, 0.0), "hips_turn": (-38, 0, 0.6 * w), "spine": (17 + 1.0 * b, 2, -0.6 * w),
             "head": (nod - 2 + g[0] * 0.5, 3 + 2 * s(t, 1, .1) + g[1] * 0.6, tilt + 2 + 1.5 * s(t, 1, .3)), "eyes": (g[0] * 0.4 + eye0 * 0.5, g[1] * 0.6, 0)}
        P["legL"] = {"to": (hipx - 0.010 + max(q, 0), 0.075, L * 0.975), "flat": False, "pitch": -66, "yaw": 16, "knee": (0.22, 1, 0)}
        P["legR"] = {"to": (-(hipx + 0.015 + max(q, 0)), 0.0, L * 0.66), "yaw": -8, "knee": (-0.10 + 0.015 * w, 1, 0)}
        P["armL"] = laid(P, "L", ("trunk", "spine04", "spine03", 0.2, (0.15, 0, 1)), (-1, -0.05, 0.10), gap=0.010 + off, elbow=(1, -0.5, -0.2))
        P["armR"] = {"to": (-(sh + 0.125), 0.052, 0.020 - 2.2 * max(0.0, 0.53 - arm)), "elbow": (-1, 0.1, -0.8), "fingers": (-0.22, -0.03, 1), "palm": (0.05, -1, 0), "curl": "flat", "shrug": -2}
        return alive(mirror(P) if manner.get("weight", 1) < 0 else P, t)

    @seconds(10)
    def lie(t):
        b = s(t, 2); w = s(t, 1)
        # on the back, head toward -Z, looking up: the whole body pitched back a quarter turn
        P = {"hips": (0, 0.092 + manner.get("back", 0.0), 0.0), "hips_turn": (-89, 0, 0), "spine": (3 + 0.9 * b, 0, 1), "head": (-70 + 0.8 * b, 0, 3 + 2.4 * w), "eyes": (4, 0, 0)}
        L = thigh + shin
        P["legL"] = {"to": (hipx + 0.045, 0.085, L * 0.995), "flat": False, "pitch": -62, "yaw": 14, "knee": (0.25, 1, 0)}
        P["legR"] = {"to": (-(hipx + 0.055), 0.080, L * 0.90), "flat": False, "pitch": -52, "yaw": -24, "knee": (-0.42, 1, 0)}
        P["armL"] = laid(P, "L", ("trunk", "spine04", "spine03", 0.2, (0.15, 0, 1)), (-1, 0, -0.12), gap=0.010 + off, elbow=(1, 0.1, 0.35))
        P["armR"] = {"to": (-(sh + 0.155), 0.045, -0.06), "elbow": (-1, 0.25, -0.2), "fingers": (-0.25, 0.0, 1), "palm": (0.2, -1, 0), "curl": "loose"}
        return alive(mirror(P) if manner.get("weight", 1) < 0 else P, t)

    @seconds(6)
    def swim(t):
        b = s(t, 1); top = rig.p("upperarm01.L")[1]
        y = -(top - rig.p("upperleg01.L")[1]) * 0.985 + 0.012 * s(t, 2, .1)
        P = {"hips": (0.006 * b, y, -0.03), "hips_turn": (8, 2 * b, 1.5 * b), "spine": (2 + 1.0 * s(t, 2), 0, -1.5 * b),
             "head": (-3 + s(t, 2, .3), 5 * s(t, 1, .2), tilt + 1.5 * b), "eyes": (0, 3 * s(t, 1, .3), 0)}
        for side, g in (("L", 1), ("R", -1)):
            a = TAU * (2 * t + (0 if g > 0 else 0.5)); c = TAU * 2 * t
            sweep = np.sin(c + (0 if g > 0 else 0.7))
            P["arm" + side] = {"to": (g * (sh + 0.225 + 0.085 * sweep), -0.125 - 0.018 * np.cos(c), 0.225 - 0.03 * sweep), "elbow": (g * 0.8, -1, -0.5),
                               "fingers": (g * (0.35 + 0.3 * sweep), -0.05, 1), "palm": (g * 0.32 * np.cos(c), -1, -0.1), "curl": "flat"}
            P["leg" + side] = {"to": (g * (hipx + 0.10 + 0.05 * np.cos(a)), y - (thigh + shin) * 0.80 + 0.045 * np.sin(a), -0.04 + 0.10 * np.cos(a)), "flat": False,
                               "pitch": 38 + 14 * np.sin(a), "yaw": g * 14, "knee": (g * 0.55, 0.1, 1)}
        return P

    def seat2(t):
        """Leaning back, one arm along the top of the backrest, the other hand on the thigh."""
        b = s(t, 2); w = s(t, 1); floor = -0.46; g = manner.get("arm", 1)
        look = glance(t, [(0.05, (0, 0)), (0.28, (2, 13)), (0.46, (0, 0)), (0.66, (4, -9)), (0.80, (0, 0))])
        P = {"hips": (-0.01 + 0.003 * w, thick, 0.075), "hips_turn": (-24, 5 + w, 0.8 * w), "spine": (8 + 1.0 * b, 5 + 1.5 * s(t, 1, .2), 3 - 0.8 * w),
             "head": (nod + look[0] * 0.5 + s(t, 2, .2), 4 + 2 * s(t, 1, .15) + look[1] * 0.6, tilt + 1.4 * s(t, 1, .35)), "eyes": (look[0] * 0.4 + eye0, look[1] * 0.6, 0)}
        z = 0.075 + thigh; m = manner.get("sit", "back")
        if m in ("cross", "side"):            # one foot behind the other
            P["legL"], P["legR"] = {"to": (0.075, floor, z + 0.015), "yaw": 8, "knee": (0.06, 1, 0.7)}, {"to": (-0.045, floor, z + 0.120), "yaw": -8, "knee": (-0.16, 1, 0.7)}
        else:
            P["legL"], P["legR"] = {"to": (hipx + kx, floor, z - 0.010), "yaw": 12, "knee": (0.20, 1, 0.6)}, {"to": (-(hipx + kx + 0.02), floor, z + 0.100), "yaw": -14, "knee": (-0.22, 1, 0.6)}
        P["armR"] = lap_hand(P, "R", 0.50, (0.35, 0, 1)); tap = [7 * bump(t, 0.40 + 0.02 * i, 0.03) + 7 * bump(t, 0.50 + 0.02 * i, 0.03) for i in (3, 2, 1, 0)]
        P["armL"] = {"to": (sh + arm * 0.78, 0.415 + 0.003 * b, -0.225), "elbow": (0.2, -1, -0.75), "fingers": (1, -0.22, 0.42), "palm": (-0.1, -1, 0.05), "curl": flex("drape", *tap, 0), "shrug": 7}
        return alive(P if g > 0 else mirror(P), t)

    def lap_hand(P, side, along, fingers, toward=0.0, **o):
        """A hand on its own thigh, this share of the way to the knee."""
        g = 1 if side == "L" else -1
        return laid(P, side, ("upperleg." + side, "upperleg01." + side, "lowerleg01." + side, along, (g * toward, 0, 1)), fingers, gap=0.010, elbow=(g, -0.5, -0.6), **o)

    @seconds(10)
    def sit2(t):
        return seat2(t)

    @seconds(12, drape="stand")
    def idle2(t):
        """Quieter: the weight goes over to the other leg and back, the hands let go, a long look round."""
        a = stand(0.0); x = keys(t, (0.0, [0]), (0.20, [1]), (0.62, [1]), (0.84, [0]))[0]; b = s(t, 2); side = manner.get("weight", 1); c = manner.get("ease", 1.0) * side
        g = glance(t, [(0.06, (1, 0)), (0.22, (-3, 20)), (0.42, (0, 4)), (0.56, (2, -18)), (0.74, (0, 0))])
        P = dict(a); P["hips"] = np.array(a["hips"]) + (-0.052 * c * x, 0.004 * np.sin(np.pi * x), 0.006 * s(t, 1)); P["hips_turn"] = np.array(a["hips_turn"]) + (0, 7.5 * c * x, 7.4 * c * x)
        P["spine"] = np.array(a["spine"]) + (0.9 * b, -4.5 * c * x + 0.12 * g[1], -12.0 * c * x); P["head"] = (nod + 0.6 * b + 0.5 * g[0], g[1] * 0.75, tilt * (1 - 0.6 * x) + 1.2 * s(t, 1, .1)); P["eyes"] = (eye0 + g[0] * 0.4, g[1] * 0.5, 0)
        free = {"armL": idle, "armR": idle}; own_arms(P, manner.get("stand", "easy"), t); y = ease(x * 1.15 - 0.05); swing = 0.012 * s(t, 1, .3) + 0.020 * x
        for side_, o in (("L", 0.0), ("R", 0.06)):
            P["arm" + side_] = between({**P, **free}, P["arm" + side_], hang(side_, t, z=0.045 + swing + o * 0.3, bend=0.935), y)
        return P

    # -- walking ----------------------------------------------------------------------------------------

    ha = rig.ankle_h + rig.sole; foot0, toe0 = rig.p("foot.L"), rig.p("toe.L"); low = rig.v[(rig.v[:, 1] < 0.05) & (rig.v[:, 0] > 0)]
    heel_at, ball_at = np.array([0, -ha, low[:, 2].min() - foot0[2] - 0.004]), (toe0 - foot0) * (0, 1, 1); W = {"speed": 1.2, "cycle": 1.10, "wide": 0.050, "out": 5, "hip": 1.0, "swing": 21, "bob": 0.016, "lift": 1.0, **manner.get("walk", {})}

    def steps(t, ground, pitch, duty, cycle, clear):
        """Both feet for a moment of a stepping loop. ground(g, u): where a planted foot of side g is, u seconds from the middle of its stand,
        (x, z, yaw): it goes with the ground, so it never slides. pitch: heel down, sole down, heel up, over one step cycle."""
        out = {}
        for side, g, p in (("L", 1, t % 1), ("R", -1, (t + 0.5) % 1)):
            def planted(p):
                x, z, yaw = ground(g, (p - duty / 2) * cycle); a = pitch(p); R, flat = euler(a, yaw), euler(0, yaw); c = heel_at if a < 0 else ball_at * (g, 1, 1)
                return np.array([x, ha, z]) + flat.apply(c) - R.apply(c), yaw
            if p <= duty:
                at, yaw = planted(p); toe = max(0, pitch(p))
            else:                                     # through the air, leaving and landing with the ground's own speed
                u = (p - duty) / (1 - duty); e = 1e-3; a, ya = planted(duty); b, yb = planted(0.0); va, vb = (a - planted(duty - e)[0]) / e * (1 - duty), (planted(e)[0] - b) / e * (1 - duty)
                va[1] *= 0.35; h = u * u; at = a * (2 * h * u - 3 * h + 1) + va * (h * u - 2 * h + u) + b * (3 * h - 2 * h * u) + vb * (h * u - h)
                at = at + np.array([g * 0.018, clear, 0]) * np.sin(np.pi * u) ** 2; yaw = ya + (yb - ya) * (3 * h - 2 * h * u); toe = max(0, pitch(p)) * (1 - ease(u / 0.35)) - 0
            out["leg" + side] = {"to": at, "flat": False, "pitch": pitch(p), "yaw": yaw, "toe": toe, "knee": (np.sin(np.radians(yaw)) + g * 0.05, 0, 1)}
        return out

    def riding(P, legs_at, times, bob, reach=0.990):
        """How high the hips can ride so that the straightest leg of the whole loop is only just not straight."""
        def gap(h):
            worst = 0
            for q in times:
                A = P(q); A["hips"] = np.array(A["hips"], float) + (0, h + bob(q), 0); A.update(legs_at(q)); hips = euler(*A["hips_turn"])
                for side in "LR":
                    worst = max(worst, np.linalg.norm(A["hips"] + hips.apply(rig.p("upperleg01." + side) - rig.hip) - A["leg" + side]["to"]))
            return worst - (thigh + shin) * reach
        a, b = H - 0.25, H + 0.02
        for _ in range(14):
            m = (a + b) / 2; a, b = (m, b) if gap(m) < 0 else (a, m)
        return a

    heelstrike = ring((0.0, -17), (0.045, -9), (0.10, 0), (0.33, 0), (0.46, 9), (0.55, 25), (0.62, 42), (0.69, 40), (0.80, 10), (0.90, -13), (0.96, -18))
    duty, cyc, v = 0.62, W["cycle"], W["speed"]
    stride = lambda g, u: (g * W["wide"], 0.100 * k - v * u - v * cyc * 0.080, g * W["out"])
    feet = lambda t: steps(t, stride, heelstrike, duty, cyc, 0.018 * W["lift"])
    bob = lambda t: -W["bob"] * np.cos(2 * TAU * (t - 0.045))

    def carriage(t):
        c, c1 = np.cos(TAU * (t - 0.31)), np.cos(TAU * (t - 0.02)); q = W["hip"]
        return {"hips": (0.020 * q * c, 0, 0), "hips_turn": (4, -5.5 * c1, -3.6 * q * c), "spine": (-4.5 + 0.8 * np.cos(2 * TAU * (t - 0.10)), 9.5 * c1, 4.6 * q * c),
                "head": (nod * 0.5 + 1 + 0.7 * np.cos(2 * TAU * (t - 0.12)), 1.2 * c1, tilt * 0.4 + 0.5 * c), "eyes": (0, 0, 0)}
    height = []

    def swinging(side, t):
        """An arm that swings from the shoulder against its own leg, the elbow following a moment later."""
        g = 1 if side == "L" else -1; a = W["swing"]; c, late = (-g * np.cos(TAU * (t - d)) for d in (0.03, 0.09)); up = np.radians(3 + a * c); low_ = up + np.radians(17 + 11 * late)
        d1, d2 = (np.array([0, -np.cos(q), np.sin(q)]) for q in (up, low_)); l1, l2 = rig.arm_len; x = sh + 0.042 + beside + off + 0.010 * c
        fingers = unit(d2 + np.array([-g * 0.12, 0, 0.05]))
        return {"to": (g * x, drop, 0.0) + d1 * l1 * 0.985 + d2 * l2 * 0.985, "on": "chest", "shrug": -5, "reach": 5 * c, "elbow": (g * 0.20, 0, -1), "fingers": fingers, "palm": (-g * 0.90, 0.05, -0.45), "curl": flex("loose", *(3 * late + 1.5 * i for i in range(4)), 0)}

    @seconds(cyc, 30, drape="stand", speed=v)
    def walk(t):
        if not height:
            height.append(riding(carriage, feet, np.linspace(0, 0.5, 26), bob))
        P = carriage(t); P["hips"] = np.array(P["hips"], float) + (0, height[0] + bob(t), 0); P.update(feet(t)); P["armL"], P["armR"] = swinging("L", t), swinging("R", t); return P

    def between_steps(t):                     # everything on their feet wears the cloth as it falls in the middle of a step: upright, legs under the hips, arms down
        P = {"hips": (0, H - 0.030, 0), "hips_turn": (3, 0, 0), "spine": (-4, 0, 0), "head": (1, 0, 0), "eyes": (0, 0, 0)}; P.update(legs((hipx - 0.030, -0.02, 5), (hipx - 0.030, -0.02, 5)))
        P["armL"], P["armR"] = swinging("L", 0.27), swinging("R", 0.27); return P
    walk.neutral = stand.neutral = between_steps

    def turning(way):
        rate, T = 95.0 * way, 0.90; level = ring((0.0, -2), (0.08, 0), (0.42, 0), (0.62, 15), (0.74, 12), (0.92, -2))

        def ground(g, u):
            a = np.radians(-rate * u); x, z = g * (hipx + 0.012), 0.012; return x * np.cos(a) + z * np.sin(a), z * np.cos(a) - x * np.sin(a), g * 7 - rate * u
        feet_ = lambda t: steps(t, ground, level, duty, T, 0.030); lean_ = lambda t: {"hips": (0.022 * np.cos(TAU * (t - 0.31)), 0, 0.01), "hips_turn": (3, 2.5 * way * np.sin(TAU * t), -2.5 * np.cos(TAU * (t - 0.31))), "spine": (-2, 5 * way, 2.6 * np.cos(TAU * (t - 0.31))),
                                                                                "head": (nod, 13 * way, tilt * 0.5), "eyes": (0, 5 * way, 0)}
        top = []

        @seconds(T, 24, drape="stand", turn=rate)
        def turn(t):
            dip = lambda t: -0.006 * np.cos(2 * TAU * (t - 0.05))
            if not top:
                top.append(riding(lean_, feet_, np.linspace(0, 1, 26), dip, 0.985))
            P = lean_(t); P["hips"] = np.array(P["hips"], float) + (0, top[0] + dip(t), 0); P.update(feet_(t))
            for side, g in (("L", 1), ("R", -1)):
                P["arm" + side] = hang(side, 0.0, z=0.035 - g * way * 0.050 + 0.020 * g * np.sin(TAU * t), bend=0.945)
            return P
        turn.__name__ = "turnL" if way > 0 else "turnR"; return turn
    turnL, turnR = turning(1), turning(-1)

    # -- gestures: once, from stand and back to it --------------------------------------------------------

    own = manner.get("hand", "R"); og = 1 if own == "L" else -1; other = "R" if own == "L" else "L"

    def plain(P, a):
        """An arm's target with every measure in the room's own axes, as one row of numbers."""
        G, pos = rig.solve({"armL": idle, "armR": idle, **P}); hips, c = G[rig.i["root"]], rig.i["spine01"]; on = a.get("on")
        turn = (lambda q: G[c].apply(q)) if a.get("free") else (lambda q: np.asarray(q, float))
        to = pos[c] + G[c].apply(a["to"]) if on == "chest" else np.array(P["hips"]) + hips.apply(a["to"]) if on == "hips" else np.array(a["to"], float); curl = a.get("curl", "easy")
        return np.r_[to, unit(a["elbow"]), unit(turn(a["fingers"])), unit(turn(a["palm"])), a.get("shrug", 0), a.get("reach", 0), np.ravel(CURLS[curl] if isinstance(curl, str) else curl)]

    def through(P, side, t, *stops):
        """An arm that leaves its place, goes smoothly through (time, target) and comes back. The same target twice: it stays there meanwhile."""
        home = plain(P, P["arm" + side]); T = [0.0, *(a for a, _ in stops), 1.0]; V = [home, *(plain(P, q) if q else home for _, q in stops), home]
        v = PchipInterpolator(T, np.array(V), axis=0)(t); P["arm" + side] = {"to": v[:3], "elbow": v[3:6], "fingers": v[6:9], "palm": v[9:12], "shrug": v[12], "reach": v[13], "curl": [tuple(q) for q in v[14:].reshape(5, 3)]}

    def at_chest(g, x, y, z, fingers, palm, curl="loose", elbow=(0.6, -1, -0.45), **o):
        """A place for a hand: metres outside the shoulder, above it, and before the chest."""
        return {"to": (g * (sh + x), drop + y * k, z * k), "on": "chest", "elbow": (g * elbow[0], *elbow[1:]), "fingers": (g * fingers[0], *fingers[1:]), "palm": (g * palm[0], *palm[1:]), "curl": curl, "shrug": -2, **o}

    def base(t, down=0.0, side=0.0, roll=0.0, lean=0.0, turn=0.0, bow=0.0, eyes=0.0):
        """Standing, breathing once, with the head's and the body's part in a gesture laid on top."""
        P = stand(0.0); b = np.sin(np.pi * t) ** 2
        P["spine"] = np.array(P["spine"], float) + (0.9 * np.sin(TAU * t) * b + bow, turn, 0); P["hips_turn"] = np.array(P["hips_turn"], float) + (lean, 0, 0); P["hips"] = np.array(P["hips"], float) + (0, 0, -0.006 * lean)
        P["head"] = np.array(P["head"], float) + (down, side, roll); P["eyes"] = np.array(P["eyes"], float) + (eyes, 0, 0); return P

    CHIN, LIPS = PROFILE[3], PROFILE[5]

    @seconds(2.6, 20, drape="stand", hand=own, once=True)
    def wave(t):
        style = manner.get("wave", "plain"); g = og; e = hold(t, 0.10, 0.30, 0.72, 0.92); n = {"small": 2.0, "lively": 3.5, "big": 2.5}.get(style, 2.5); sway = np.sin(TAU * n * (t - 0.26) / 0.48) * hold(t, 0.22, 0.32, 0.68, 0.78)
        P = base(t, -2 * e, -3 * g * e, 4 * g * e, turn=2 * g * e); up = {"small": (0.115, -0.075, 0.235), "big": (0.215, 0.045, 0.200), "lively": (0.165, 0.010, 0.205)}.get(style, (0.170, -0.020, 0.215))
        raised = lambda x: at_chest(g, up[0] + 0.050 * x + off * 0.5, up[1] - 0.010 * abs(x), up[2], (0.05 + 0.42 * x, 1, 0.10), (-0.05, -0.08, 1), flex("open", *(6 * np.sin(TAU * n * (t - 0.26) / 0.48 - 0.5 * i) if style == "small" else 0 for i in range(4)), 0), (0.55, -1, -0.30), shrug=2)
        via = at_chest(g, 0.10, -0.300, 0.230, (0.10, 0.30, 1), (-0.8, 0.0, 0.25), "loose")
        through(P, own, t, (0.15, via), (0.30, raised(sway)), (0.70, raised(sway)), (0.86, via)); return P

    @seconds(1.5, 20, drape="stand", once=True)
    def nod_(t):
        a = np.sin(TAU * 2 * (t - 0.10) / 0.75) * hold(t, 0.06, 0.24, 0.45, 0.88); e = hold(t, 0.05, 0.30, 0.60, 0.95); return base(t, 8.5 * a + 2.5 * e, 0, 0, bow=1.6 * e)
    nod_.__name__ = "nod"

    @seconds(1.8, 20, drape="stand", once=True)
    def shake(t):
        a = np.sin(TAU * 2.5 * (t - 0.08) / 0.80) * hold(t, 0.05, 0.20, 0.45, 0.92); e = hold(t, 0.05, 0.3, 0.6, 0.95); return base(t, 3 * e, 15 * a, 1.5 * a, turn=1.5 * a)

    @seconds(2.2, 20, drape="stand", once=True)
    def shrug(t):
        e = hold(t, 0.08, 0.36, 0.52, 0.85); one = manner.get("stand") == "hip"; P = base(t, -1.5 * e, 3 * og * e, 6 * og * e, bow=-1.5 * e)
        for side, g in (("L", 1), ("R", -1)):
            if one and side != own:
                P["arm" + side] = {**P["arm" + side], "shrug": P["arm" + side].get("shrug", 0) + 7 * e}; continue
            up = at_chest(g, 0.110 + off, -0.275, 0.215, (0.75, 0.10, 0.80), (0.10, 1, 0.12), "open", (0.35, -1, -0.7), shrug=13); via = at_chest(g, 0.075 + off, -0.330, 0.215, (0.20, -0.10, 1), (-0.75, 0.55, 0), "loose")
            through(P, side, t, (0.18, via), (0.38, up), (0.54, up), (0.74, via))
        return P

    @seconds(3.2, 20, drape="stand", once=True)
    def laugh(t):
        style = manner.get("laugh", "easy"); e = hold(t, 0.04, 0.24, 0.62, 0.96); back = hold(t, 0.06, 0.22, 0.34, 0.52); fwd = hold(t, 0.34, 0.52, 0.62, 0.90); shake_ = np.sin(TAU * 8.5 * t) * hold(t, 0.08, 0.20, 0.56, 0.82); big = {"big": 1.3, "soft": 0.75}.get(style, 1.0)
        P = base(t, big * (-11 * back + 9 * fwd + 1.3 * shake_), 4 * og * e, 4 * og * e, bow=big * (-4 * back + 7 * fwd + 1.1 * shake_)); P["hips"] = np.add(P["hips"], (0, 0.0025 * shake_, 0))
        if style == "big":                    # a hand on his stomach
            through(P, own, t, (0.16, at_chest(og, 0.02, -0.33, 0.28, (-0.6, 0, 1), (-0.7, 0, -0.6))), *((q, laid(P, own, ("trunk", "spine03", "spine02", 0.1, (0.10 * og, 0, 1)), (-og, 0.05, -0.05), gap=0.014 + off, elbow=(og, -0.5, -0.1))) for q in (0.32, 0.66)), (0.84, at_chest(og, 0.03, -0.35, 0.27, (-0.4, -0.2, 1), (-0.8, 0, -0.5))))
        elif style == "soft":                 # her fingers come up before her mouth
            G, pos = rig.solve(P); p, n = rig.touched(LIPS, G, pos); up = {"to": p + (og * 0.085, -0.120, 0.075), "elbow": (og * 0.35, -1, 0.1), "fingers": (-og * 0.50, 1, -0.22), "palm": (-og * 0.40, -0.35, -1), "curl": "soft", "shrug": 0}
            through(P, own, t, (0.18, at_chest(og, 0.02, -0.26, 0.29, (-0.4, 0.5, 1), (-0.7, 0.1, -0.7))), (0.34, up), (0.62, up), (0.82, at_chest(og, 0.02, -0.30, 0.28, (-0.4, 0.2, 1), (-0.7, 0, -0.6))))
        for side in "LR":
            P["arm" + side] = {**P["arm" + side], "shrug": P["arm" + side].get("shrug", 0) + 2.0 * shake_ + 2.5 * e}
        return P

    @seconds(2.4, 20, drape="stand", hand=own, once=True)
    def point(t):
        e = hold(t, 0.12, 0.38, 0.66, 0.90); g = og; P = base(t, 0, 4 * g * e, 0, lean=1.5 * e, turn=-6 * g * e)
        finger = [(2, 5, 3), (58, 68, 36), (60, 70, 38), (62, 66, 38), (26, 30, 26)]; aim = at_chest(g, 0.030, -0.055, 0.405, (0.02, 0.06, 1), (-0.45, -1, 0.0), finger, (0.65, -1, -0.2), reach=8, shrug=1); via = at_chest(g, 0.05, -0.290, 0.275, (-0.05, 0.25, 1), (-0.75, -0.55, 0), "soft")
        through(P, own, t, (0.18, via), (0.38, aim), (0.66, aim), (0.84, via)); return P

    @seconds(4.5, 15, drape="stand", hand=own, once=True)
    def think(t):
        e = hold(t, 0.06, 0.26, 0.76, 0.95); g = og; look = hold(t, 0.26, 0.34, 0.56, 0.64); P = base(t, 4 * e - 9 * look, 9 * g * look, -5 * g * e, bow=2 * e, eyes=-6 * look); o = other
        G, pos = rig.solve(P); p, n = rig.touched(CHIN, G, pos)
        chin = {"to": p + (g * 0.046, -0.142, 0.064), "elbow": (g * 0.10, -1, 0.35), "fingers": (-g * 0.50, 1, 0.10), "palm": (-g * 0.30, 0.10, -1), "curl": [(40 + 6 * bump(t, 0.52, 0.05), 62, 30), (50, 68, 34), (56, 70, 36), (60, 68, 36), (4, 12, 10)], "shrug": 0}
        G, pos = rig.solve({**P, "arm" + own: chin}); chin["to"] = chin["to"] + p + (g * 0.004, -0.006, 0.017) - pos[rig.i["finger2-2." + own]]        # the bent forefinger against it
        through(P, own, t, (0.15, at_chest(g, -0.02, -0.27, 0.27, (-0.35, 0.6, 1), (-0.7, 0.0, -0.5))), (0.28, chin), (0.76, chin), (0.88, at_chest(g, -0.01, -0.30, 0.27, (-0.30, 0.3, 1), (-0.7, 0.0, -0.5))))
        Q = {**P, "arm" + own: chin}; G, pos = rig.solve(Q); el = pos[rig.i["lowerarm01." + own]]       # the other hand carries that elbow
        under = {"to": el + (-g * 0.095, -0.050, 0.020), "elbow": (-g, -0.55, -0.15), "fingers": (g * 1, 0.05, -0.20), "palm": (0.0, 1, -0.20), "curl": [(38, 30, 16), (40, 32, 16), (42, 32, 16), (42, 30, 16), (12, 14, 12)], "shrug": -2}
        through(P, o, t, (0.14, at_chest(-g, 0.00, -0.33, 0.25, (-0.7, 0, 1), (-0.6, 0.6, -0.4))), (0.30, under), (0.74, under), (0.88, at_chest(-g, 0.02, -0.36, 0.24, (-0.5, -0.2, 1), (-0.7, 0.4, -0.4)))); P["arm" + own]["sure"] = True; return P

    @seconds(2.4, 20, drape="stand", hand=own, once=True)
    def beckon(t):
        g = og; e = hold(t, 0.10, 0.30, 0.72, 0.92); pull = (0.5 - 0.5 * np.cos(TAU * 2 * (t - 0.28) / 0.46)) * (0.28 < t < 0.74); P = base(t, -1.5 * e, -4 * g * e, 5 * g * e + 1.5 * pull, lean=e, turn=-3 * g * e)
        out = lambda q: at_chest(g, 0.055 + off * 0.5, -0.150 + 0.030 * q, 0.345 - 0.055 * q, (-0.12, 0.42 + 0.60 * q, 1), (-0.15, 1, -0.42 - 0.60 * q), [tuple(np.array(a) * (1 - q) + np.array(b) * q) for a, b in zip(CURLS["open"], [(46, 52, 26), (52, 56, 30), (56, 58, 32), (58, 56, 32), (6, 12, 10)])], (0.45, -1, -0.45), reach=4)
        via = at_chest(g, 0.05, -0.310, 0.260, (0.0, 0.10, 1), (-0.80, 0.55, 0), "loose"); through(P, own, t, (0.15, via), (0.29, out(pull)), (0.73, out(pull)), (0.86, via)); return P

    hand_out = 0.40 + 0.10 * (arm / 0.47 - 1); high = 1.10

    @seconds(1.8, 20, drape="stand", hand=own, once=True, peak=0.9, at=[round(og * 0.16, 2), high, round(hand_out + 0.15, 2)])
    def reach(t):
        """To a door handle, a tap, a switch: at `peak` seconds the fingertips are `at` (x to their left, up, ahead)."""
        g = og; e = hold(t, 0.10, 0.44, 0.58, 0.92); P = base(t, 7 * e, 2 * g * e, 0, lean=4 * e, turn=-7 * g * e, bow=3 * e, eyes=6 * e)
        there = {"to": (g * 0.16, high, hand_out), "elbow": (g * 0.55, -1, -0.35), "fingers": (0, 0.02, 1), "palm": (-g * 0.55, -1, 0), "curl": [(8, 16, 10), (12, 20, 12), (16, 24, 14), (20, 26, 16), (6, 14, 12)], "shrug": -1, "reach": 8}; via = {**there, "to": (g * 0.20, high - 0.08, hand_out - 0.17), "curl": "soft", "reach": 2}
        through(P, own, t, (0.24, via), (0.46, there), (0.56, there), (0.78, via)); return P

    f0, m0 = rig.hand[own]; thumb = np.cross(f0, m0) * (-og); cup = {"bone": "wrist." + own, "at": np.round(f0 * 0.070 + m0 * 0.058, 4).tolist(), "up": np.round(thumb, 4).tolist()}

    @seconds(4.0, 15, drape="stand", hand=own, once=True, cup=cup)
    def sip(t):
        """The hand is closed round a cup all the way: `cup` says where its middle is and which way up, seen from the hand's bone."""
        g = og; e = hold(t, 0.22, 0.42, 0.60, 0.78); tip = np.radians(24 * hold(t, 0.38, 0.47, 0.56, 0.64)); P = base(t, 3 * hold(t, 0.1, 0.3, 0.36, 0.42) - 7 * np.degrees(tip) / 24, 0, -2 * g * e, eyes=8 * e); G, pos = rig.solve(P)
        p, n = rig.touched(LIPS, G, pos); grip = flex([(30, 34, 16), (34, 36, 18), (36, 38, 20), (38, 38, 20), (20, 16, 14)], 0, 0, 0, 0, 0)
        def cup_at(mid, f, a=0.0):           # the hand that has the cup's middle there, tipped toward the face by a
            f = unit(f); m = unit(np.cross([0, 1, 0], f)) * -g; m = m if m[2] < 0 or abs(f[2]) > 0.8 else -m; r = euler(-np.degrees(a)); f, m = r.apply(f), r.apply(m); return {"to": np.asarray(mid) - f * 0.070 - m * 0.058, "fingers": f, "palm": m, "curl": grip, "shrug": -1, "elbow": (g * 0.45, -1, -0.05)}
        mouth = lambda a: cup_at(p + (0, -0.050 + 0.020 * a, 0.052), (-g * 0.80, 0.32, 0.55), a); c = rig.i["spine01"]; chest = pos[c] + G[c].apply([g * (sh * 0.72), drop - 0.27 * k, 0.285 * k]); held = cup_at(chest, (-g * 0.55, 0.0, 0.85))
        through(P, own, t, (0.20, held), (0.27, held), (0.42, mouth(tip)), (0.60, mouth(tip)), (0.76, held), (0.82, held)); return P

    touch = Touch(rig); return {f.__name__: touch.soft(f) for f in (stand, idle2, talk, lean, cook, sit, sit2, perch, lounge, recline, lie, swim, walk, turnL, turnR, wave, nod_, shake, shrug, laugh, point, think, beckon, reach, sip)}
