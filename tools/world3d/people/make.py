"""Make a person:   kwpy -m people.make shannon [john lucia player]
Writes $KW3D_OUT/people/<id>.glb, squeezed the way the places are. --quick drapes the clothes only
standing; --raw keeps the unsqueezed copy; --clips (or --clips=walk,wave) only makes the movements anew, on that copy; --bust makes only head, neck and hair (set KW3D_OUT to keep
trials away from the real ones)."""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

OUT = Path(os.environ.get("KW3D_OUT", Path.home() / "w3d/out")) / "people"
TOOLS = Path(__file__).resolve().parents[1]


def person(who):
    return importlib.import_module(f"people.{who}")


class Stage:
    """Collects mesh parts and their materials until everything can be shaded together."""

    def __init__(self):
        self.items = []

    def add(self, name, part, shadow=0.8, tint=(1.0, 1.0, 1.0), **material):
        """shadow: how strongly nearness darkens it; tint: which colours the shadow keeps (skin glows red)."""
        self.items.append((name, part, shadow, tint, material))


def build(who, quick=False, bust=False):
    from . import hair, skin
    from .body import Body
    from .glb import GLB
    from .motion import clips
    from .pose import Rig
    from .shade import occlusion, soften
    from .wardrobe import Dresser
    P = person(who); body = Body(P); look = P.SKIN; stage = Stage()
    moves = lambda rig: clips(rig, P.MANNER)

    # clothes first: they say which skin still shows, and how high the shoes lift the foot
    if bust:
        c = body.v[body.quads].mean(1); hidden = (c[:, 1] < body.at("clavicle.L")[1] - 0.045) | (np.abs(c[:, 0]) > 0.16); sole, sink = 0.0, np.zeros(len(body.v))
    else:
        hidden, sole, sink = P.wear(body, stage, lambda sole: Dresser(body, Rig(body, sole), moves(Rig(body, sole)), quick))
    rig = Rig(body, sole)
    bare = body.v; body.v = body.v - body.n * sink[:, None]       # skin just under a collar or cuff gives way to it

    like = Body(person(P.LIKE)) if hasattr(P, "LIKE") else body
    face = skin.patch(body, np.isin(body.region, ["head", "ears"]) & ~hidden, skin.face_uv)
    c, im = skin.paint_face(body, face["uv"], face["base"], face["tris"], like, look)
    shapes = {"blink": skin.blink(body), "smile": skin.smile(body), **skin.speech(body)}
    face["open"] = skin.sheltered(body, face["v"]); face["least"] = skin.least_open(body, face["v"]); face["n"] = skin.face_light(body, face["v"], face["n"]); face["tint"] = skin.shade_tint(body, face["v"]); skin.with_shapes(face, body, shapes)
    warm = (0.68, 0.95, 1.0)
    stage.add("face", face, 0.85, warm, rough=0.5, image=c.image(im))
    mouth, inside = skin.mouth(body); stage.add("mouth", skin.with_shapes(mouth, body, shapes), 0.0, rough=1.0, image=inside)
    rest = skin.patch(body, np.isin(body.region, ["torso", "hands"]) & ~hidden, skin.skin_uv)
    stage.add("skin", rest, 0.85, warm, rough=0.52, image=skin.paint_skin(body, rest, look))
    body.v = bare
    for s in "LR":
        stage.add(f"eye-{s}", skin.eyeball(body, s), 0.0, rough=0.6, image=skin.eye_image(body, look), material="eyes")
        for low in (False, True):
            stage.add(f"lashes-{s}-{'low' if low else 'up'}", skin.with_shapes(skin.lashes(body, s, low), body, shapes), 0.0,
                      rough=0.8, image=skin.lash_image(look), cut=0.16, double=True, material="lashes")
    tex, bump = hair.strands(**P.HAIR.get("strands", {}))
    locks = P.hair(hair.Head(body)); tops = [p for n, p, *_ in stage.items if n == "knit"]
    if tops:
        hair.lay(locks, tops, [p for n, p, *_ in stage.items if n in ("neckband", "skin")], rig, Dresser(body, rig, moves(rig), quick).solved)
    stage.add("hair", locks, 0.75, rough=P.HAIR.get("rough", 0.5), image=tex, normal=bump, normal_scale=0.6, cut=0.4, double=True)

    g = GLB(); sk = body.sk
    g.skeleton(sk["names"], sk["parent"], sk["head"])
    open_ = occlusion([p for _, p, *_ in stage.items])
    made, nodes, total = {}, {}, 0
    for (name, part, shadow, tint, m), o in zip(stage.items, open_):
        cloth = name != "hair" and any(q.startswith("fit-") for q in part.get("morphs") or {})
        o = np.clip((o - 0.12) / 0.80, 0, 1)
        if cloth:
            o = np.maximum(soften(o, part), 0.35)
        o = np.maximum(o, part.get("least", 0.0))
        k = 1 - shadow * (1 - o * part.get("open", 1.0))
        col = np.stack([k ** t for t in part.get("tint", tint)], 1)
        part["color"] = part["color"] * col if part.get("color") is not None else col
        m = dict(m); mname = m.pop("material", name)
        if mname not in made:
            made[mname] = g.material(mname, **m)
        nodes[name] = (g.mesh(name, part, made[mname]), list(part.get("morphs") or {}))
        total += len(part["tris"]); print(f"{name} {len(part['tris'])}", end="  ")
    print("| total", total)
    movements(g, rig, moves(rig), nodes.values(), bust)
    g.note(sole=float(sole))
    OUT.mkdir(parents=True, exist_ok=True)
    raw = OUT / f"{who}-raw.glb"
    g.write(raw)
    return raw


def movements(g, rig, clips, nodes, bust=False):
    """Write every clip, with the cloth's shape for it, and what the app should know of each (how fast it walks, how long it lasts)."""
    from .pose import bake
    told = {}; some = [a[8:].split(",") for a in sys.argv if a.startswith("--clips=")]        # --clips=walk,wave: only these
    for name, f in clips.items():
        if some and name not in some[0]:
            continue
        if bust and name != "stand":
            continue
        t, turns, places = bake(rig, f, getattr(f, "fps", 10)); fit = "fit-" + getattr(f, "drape", name)
        shapes = {node: np.tile([float(m == fit) for m in names], (2, 1)) for node, names in nodes if any(n.startswith("fit-") for n in names)}
        g.clip(name, t, turns, places, shapes); told[name] = {"seconds": round(float(t[-1]), 3), **getattr(f, "tells", {})}
    g.note(clips=told)


def again(who):
    """The clips made anew on the raw copy that --raw kept: seconds instead of minutes, for trying movements out."""
    from .body import Body
    from .glb import GLB
    from .motion import clips
    from .pose import Rig
    P = person(who); raw = OUT / f"{who}-raw.glb"; g = GLB.read(raw); rig = Rig(Body(P), g.j["scenes"][0]["extras"]["sole"])
    nodes = [(i, g.j["meshes"][n["mesh"]].get("extras", {}).get("targetNames", [])) for i, n in enumerate(g.j["nodes"]) if "mesh" in n]
    g.j["animations"] = []; movements(g, rig, clips(rig, P.MANNER), nodes); g.write(raw); return raw


def squeeze(raw, out):
    r = subprocess.run(["node", str(TOOLS / "pack.mjs"), str(raw), str(out), "--person", "--tex", "2048"], capture_output=True, text=True)
    print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if "prune" not in l and "quantize" not in l))


def main():
    names = [a for a in sys.argv[1:] if a[0] != "-"]
    for who in names:
        raw = again(who) if any(a.startswith("--clips") for a in sys.argv) else build(who, "--quick" in sys.argv, "--bust" in sys.argv)
        squeeze(raw, OUT / f"{who}.glb")
        if not any(a.startswith(("--raw", "--clips")) for a in sys.argv):
            raw.unlink()


if __name__ == "__main__":
    main()
