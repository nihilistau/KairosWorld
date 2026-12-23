"""The clips every avatar carries: stand, talk, lean, cook, sit, perch (a high seat: a stool, the edge of a
bed), lounge, recline, lie, swim. Each returns to where it began. All move a little all the time: breath,
weight, gaze. Who does what, and how, is in each person's MANNER."""

from __future__ import annotations

import numpy as np

from .pose import blend, flex, unit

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


def seconds(n):
    def wrap(f):
        f.seconds = n; return f
    return wrap


def clips(rig, manner):
    """manner: stand 'hip'|'hold'|'pockets'|'pocket', talk 'hip'|'both'|'low'|'wide', lean 'folded'|'hug'|'bench'|'pocket',
    sit 'cross'|'side'|'forward'|'back', lounge 'curled'|'ankles'|'open'|'laced', tilt and nod of the head (degrees), and a few of
    the body's own measures (belly, knees, lap, seat, loose: how far its clothes stand off)."""
    H = rig.p("upperleg01.L")[1] + rig.sole          # hip joints above the floor, legs straight
    sh = abs(rig.p("upperarm01.L")[0]); hipx = abs(rig.p("upperleg01.L")[0])
    k = H / 0.88                                     # size against a middling adult
    thigh, shin = rig.leg_len
    drop = rig.p("upperarm01.L")[1] - rig.p("spine01")[1]
    arm = sum(rig.arm_len); off = manner.get("loose", 0.0)
    tilt = manner.get("tilt", 0); nod = manner.get("nod", 0); belly = manner.get("belly", 0.14)
    eye0 = manner.get("eyes", 0)

    def hang(side, t, x=0.050, z=0.045, bend=0.945, curl="loose", turn=0.0):
        """An arm at rest: a little bent, the palm toward the thigh and somewhat back."""
        g = 1 if side == "L" else -1
        return {"to": (g * (sh + x + off + 0.002 * s(t, 1, .2)), drop - arm * bend + 0.003 * s(t, 1, .1), z + 0.005 * s(t, 1, .3 + 0.1 * g)), "on": "chest", "shrug": -5,
                "elbow": (g * 0.45, 0, -1), "fingers": (-g * 0.10, -1, 0.20 + turn), "palm": (-g * 1.0, 0.05, -0.30), "curl": flex(curl, *(3 * s(t, 1, 0.1 * i + (0.4 if g > 0 else 0)) for i in range(5)))}

    idle = {"to": (0, 0, 0), "elbow": (0, 0, -1)}

    def laid(P, side, spot, fingers, gap=0.010, curl="drape", back=0.080, dip=0.10, shift=(0, 0, 0), **o):
        """A hand lying on the body itself: its palm on a skin point (see Rig.spot) of the pose so far, the fingers along the skin.
        gap: cloth between; back: from the wrist to where it touches; dip: how far the fingers point down onto it."""
        p, n = rig.touched(rig.spot(*spot), *rig.solve({"armL": idle, "armR": idle, **P})); f = unit(fingers); f = unit(f - n * (f @ n)); f = unit(f - n * dip)
        return {"to": p + n * (gap + 0.017) - f * back + np.array(shift), "fingers": f, "palm": -n - f * dip, "curl": curl, "shrug": -3, **o}

    def upon(P, side, other, fingers, along=0.055, gap=0.030, turn=(0, 0, 0), curl="drape", **o):
        """A hand lying on the back of the other one."""
        G, pos = rig.solve({"arm" + side: idle, **P}); w = rig.i["wrist." + other]; f, m = (G[w].apply(q) for q in rig.hand[other]); f1 = unit(fingers)
        return {"to": pos[w] + f * along - m * gap - f1 * 0.075, "fingers": f1, "palm": m + np.array(turn), "curl": curl, "shrug": -3, **o}

    def between(P, a, b, x):
        """An arm part of the way from one place to another, whatever each is measured from."""
        G, pos = rig.solve({"armL": idle, "armR": idle, **P}); hips = G[rig.i["root"]]; c = rig.i["spine01"]
        at = lambda q: pos[c] + G[c].apply(q["to"]) if q.get("on") == "chest" else np.array(P["hips"]) + hips.apply(q["to"]) if q.get("on") == "hips" else np.array(q["to"], float)
        out = {q: unit(a[q]) * (1 - x) + unit(b[q]) * x for q in ("elbow", "fingers", "palm")}
        return {"to": at(a) * (1 - x) + at(b) * x, "curl": blend(a["curl"], b["curl"], x), "shrug": a.get("shrug", 0) * (1 - x) + b.get("shrug", 0) * x, **out}

    def pocket(P, side, t):
        """A hand in a front pocket, the wrist at its mouth."""
        g = 1 if side == "L" else -1
        return laid(P, side, ("trunk", "upperleg01." + side, "lowerleg01." + side, 0.02, (g * 1.2, 0, 1)), (-g * 0.65, -1, 0.65 + 0.03 * s(t, 1, .3)), gap=-0.061, back=0.110 + 0.004 * s(t, 2, .1), dip=0.42, shift=(g * 0.018, 0, 0), elbow=(g * 0.75, 0, -1), shrug=-2 + 1.5 * s(t, 1, .55), curl=flex("drape", 16, 16, 16, 16, 0))

    def folded(P, t):
        """Arms folded: the left hand goes under the right arm, the right one lies on the left upper arm."""
        b = 0.002 * s(t, 2)
        P["armL"] = laid(P, "L", ("trunk", "spine03", "spine02", 0.80, (-0.8, 0, 1)), (-1, 0.05, -0.45), gap=0.016 + off, back=0.085 + b, elbow=(1.5, -0.35, 0.1), reach=8)
        P["armR"] = laid(P, "R", ("upperarm.L", "upperarm01.L", "lowerarm01.L", 0.70, (1, 0.3, 0.1)), (1, 0.34, 0.0), gap=0.014 + 0.6 * off, back=0.070 - b, elbow=(-1.5, -0.5, 0.45), reach=12,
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
        "pockets": [(0.02, (0, 0)), (0.26, (-4, -12)), (0.50, (0, 0)), (0.74, (3, 6)), (0.82, (0, 0))],        # round the room
        "pocket": [(0.02, (0, 0)), (0.30, (2, 7)), (0.40, (0, 0)), (0.70, (6, 0)), (0.78, (0, 0))]}            # calm, one small nod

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
        if m == "pockets":                   # rocks on his heels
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
        elif m == "hold":                    # one arm hanging across, the other hand lying on its forearm, moving a little along it
            P["armR"] = {"to": (-(hipx + 0.020), -0.005 * k, belly + 0.074 + off), "on": "hips", "elbow": (-1, 0, -0.45), "fingers": (0.22, -1, 0.10), "palm": (1, 0.1, -0.25), "curl": "loose", "shrug": -5}
            P["armL"] = laid(P, "L", ("lowerarm.R", "lowerarm01.R", "wrist.R", 0.52, (0, 0.6, 1)), (-1, -0.28, -0.10), gap=0.008 + off, back=0.066, shift=(0, 0.022 * bump(t, 0.55, 0.16), 0), elbow=(1, -0.2, 0.55), curl=flex("drape", 12, 12, 13, 14, 6))
        elif m in ("pockets", "pocket"):     # hands in the front pockets, or one of them
            P["armR"] = pocket(P, "R", t)
            if m == "pockets":
                P["armL"] = pocket(P, "L", t + 0.2)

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
            P["armL"] = pocket(P, "L", t)
        elif m == "both":                     # the right hand leads; the left one rests on her stomach and joins in once
            P["armR"] = move(t, -1, [(0.00, *low), (0.13, (sh + 0.045 + w, -0.170, 0.260), (-0.05, 0.38, 1), (-0.50, 0.80, -0.3), 0.9), (0.27, (sh + 0.055 + w, -0.205, 0.250), (0.12, 0.18, 1), (-0.60, 0.72, -0.2), 1.0), (0.44, (sh + 0.01 + w, -0.150, 0.265), (-0.35, 0.40, 1), (-0.75, 0.40, -0.4), 0.7), (0.66, (sh + 0.00 + w, -0.235, 0.260), (-0.40, 0.22, 1), (-0.80, 0.40, -0.4), 0.4), (0.82, *low)])
            still = laid(P, "L", ("trunk", "spine03", "spine02", 0.2, (0.12, 0, 1)), (-1, 0.05, -0.10), gap=0.010 + off, elbow=(1, -0.4, -0.35))
            P["armL"] = between(P, still, gesture(1, sh + 0.045 + w, -0.290, 0.235, (0.05, 0.02, 1), (-0.90, 0.60, -0.25), flex("open", 2, 3, 4, 5, 2)), bump(t, 0.36, 0.22))
        elif m == "low":                      # small moves of one hand near the waist, the other in its pocket
            P["armL"] = move(t, 1, [(0.00, *low), (0.18, (sh + 0.040 + w, -0.255, 0.245), (0.0, 0.15, 1), (-0.55, 0.75, -0.3), 0.7), (0.34, (sh + 0.06 + w, -0.275, 0.230), (0.15, 0.08, 1), (-0.45, 0.85, -0.25), 0.8), (0.55, *low), (0.70, (sh + 0.01 + w, -0.240, 0.255), (-0.3, 0.2, 1), (-0.8, 0.4, -0.3), 0.3), (0.84, *low)])
            P["armR"] = pocket(P, "R", t)
        return P

    @seconds(9)
    def lean(t):
        b = s(t, 2); w = s(t, 1); m = manner.get("lean", "folded")
        g = glance(t, [(0.04, (0, 0)), (0.32, (4, -12)), (0.50, (0, 0)), (0.72, (-2, 7)), (0.84, (0, 0))])
        # the bench's edge is 10 cm behind the origin: hips back against it, feet a step forward, one crossed over
        P = {"hips": (0.004 * w, H - 0.040, 0.020), "hips_turn": (-4, 1.5 * w, 1.6 + 1.0 * w), "spine": (4 + 0.8 * b, 3, -2.4 - 1.0 * w),
             "head": (nod + g[0] * 0.5, 2.0 * s(t, 1, .1) + g[1] * 0.6, tilt + 1.2 * s(t, 1, .3)), "eyes": (g[0] * 0.5 + eye0, g[1] * 0.6, 0)}
        P.update(legs((hipx - 0.020, 0.185, 10), (hipx - 0.025, 0.300, 12, {"knee": (-0.12, 0, 1)})))
        edge = lambda g: {"to": (g * (hipx + 0.165 + off), 0.950, -0.150), "elbow": (g * 0.75, 0, -1), "fingers": (g * 0.42, -0.16, 1), "palm": (0, -1, -0.12), "curl": "drape", "shrug": 5}
        if m in ("folded", "hug"):
            folded(P, t)
        elif m == "bench":                    # one hand on the edge, the other on her thigh
            P["armR"] = edge(-1); P["armL"] = laid(P, "L", ("upperleg.L", "upperleg01.L", "lowerleg01.L", 0.24, (0.25, 0, 1)), (-0.35, -1, 0.1), gap=0.012, elbow=(1, 0, -0.6))
        elif m == "pocket":
            P["armL"] = edge(1); P["armR"] = pocket(P, "R", t)
        if m == "hug":
            P = mirror(P)
        return alive(P, t)

    @seconds(7)
    def cook(t):
        """At a bench 91 cm high whose edge is 35 to 40 cm in front: one hand resting on it, the other busy."""
        w = s(t, 1); a = TAU * 3 * t; stir = keys(t, (0.0, [1]), (0.42, [1]), (0.52, [0]), (0.68, [0]), (0.80, [1]))[0]
        g = glance(t, [(0.03, (0, 0)), (0.52, (-16, 8)), (0.72, (0, 0))])
        P = {"hips": (0.012 * w, H - 0.012, 0.070), "hips_turn": (4, 2 * w, 1.6 + 1.2 * w), "spine": (13 + 0.8 * s(t, 2), 4 + 2 * w, -2.0 - 1.6 * w),
             "head": (30 + g[0] + 1.2 * s(t, 2, .3), 3 * s(t, 1, .1) + g[1], tilt * 0.6 + 1.5 * s(t, 1, .4)), "eyes": (8 + g[0] * 0.4, g[1] * 0.3, 0)}
        P.update(legs((hipx + 0.02, 0.05, 8), (hipx + 0.03, 0.095, 16)))
        P["armR"] = {"to": (-0.120 + 0.020 * np.cos(a) * stir, 1.010, 0.455 + 0.016 * np.sin(a) * stir), "elbow": (-1, -0.85, -0.35), "fingers": (0.40, -0.45, 1), "palm": (0.70, -0.62, -0.2), "curl": "hold", "shrug": -3}
        P["armL"] = {"to": (0.215 + off * 0.5, 0.955, 0.440 + 0.003 * w), "elbow": (1, -0.70, -0.45), "fingers": (-0.30, -0.10, 1), "palm": (-0.05, -1, -0.1), "curl": "drape", "shrug": -2}
        return P

    thick = manner.get("seat", 0.085)        # hip joint above the seat, flesh and cloth pressed
    press = manner.get("lap", 0.095); kx = manner.get("knees", 0.02)      # wrists above the hip joints; how far apart the knees fall

    def seated(t, feet, yaw=0.0):
        """Sitting upright near the front of a seat 46 cm high. feet: how the lower legs hang: 'floor' or 'high'."""
        b = s(t, 2); w = s(t, 1); floor = -0.46; m = manner.get("sit", "back"); high = feet == "high"
        g = glance(t, [(0.05, (0, 0)), (0.30, (3, 11)), (0.46, (0, 0)), (0.70, (6, -8)), (0.80, (0, 0))])
        z0 = 0.050; pitch, bow = {"forward": (4, 24), "back": (-20, 9), "side": (-7, 9), "cross": (-10, 8)}[m]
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
        beside = lambda g_: {"to": (g_ * (hipx + 0.150), 0.030, z0 - 0.045), "elbow": (g_ * 0.5, 0, -1), "fingers": (g_ * 0.30, -0.06, 1), "palm": (g_ * -0.06, -1, -0.06), "curl": flex("flat", 2, 1, 1, 2 + 3 * bump(t, 0.6, 0.05), 0), "shrug": 2}
        if m == "forward":                    # forearms along the thighs, one hand in the other between the knees
            P["armL"] = {"to": (0.104, thick + 0.095, z0 + thigh * 0.98), "elbow": (1, -0.25, -0.5), "fingers": (-0.80, -0.42, 0.55), "palm": (-0.25, -0.75, -0.55), "curl": "drape", "shrug": -2}
            P["armR"] = {"to": (-0.054, thick + 0.066 + 0.004 * s(t, 2, .3), z0 + thigh * 1.03 + 0.006 * s(t, 1, .1)), "elbow": (-1, -0.25, -0.5), "fingers": (0.72, -0.50, 0.55), "palm": (0.45, 0.10, -0.75), "curl": "soft", "shrug": -2}
        elif m == "side" or (m == "cross" and high):      # one hand on the other in the lap
            P["armR"] = lap("R", 0.56, (0.80, 0, 0.6), toward=-0.3); P["armL"] = upon(P, "L", "R", (-0.95, -0.25, 0.4), gap=0.034, elbow=(1, 0.3, -0.1))
        elif m == "cross":                    # leaning on one hand, the other on her thigh
            P["armR"] = beside(-1); P["armL"] = lap("L", 0.58, (-0.45, 0, 1))
        else:
            P["armR"] = lap("R", 0.62, (0.30, 0, 1)); P["armL"] = lap("L", 0.36, (-0.80, 0, 0.7), toward=-0.1) if high else beside(1)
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
        P["armR"] = {"to": (-(sh + 0.125), 0.052, 0.020), "elbow": (-1, 0.1, -0.8), "fingers": (-0.22, -0.03, 1), "palm": (0.05, -1, 0), "curl": "flat", "shrug": -2}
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

    return {f.__name__: f for f in (stand, talk, lean, cook, sit, perch, lounge, recline, lie, swim)}
