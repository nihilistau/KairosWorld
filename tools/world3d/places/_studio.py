"""A plain studio for judging the avatars: soft warm key, violet edge light, dark backdrop, and a
spot for every pose, each clear of the others."""

from kw3d.core import *
from kw3d.props import *

W, D, H = 14.0, 6.0, 3.2


def build():
    ambient((0.66, 0.63, 0.68), 1.0)
    floor = mat("floor", (0.27, 0.255, 0.275), 0.8)
    wall = mat("wall", (0.20, 0.195, 0.215), 0.95)
    box("floor", (W, D, 0.1), (0, 0, -0.05), floor)
    ghost(box("back", (W, 0.1, H), (0, D / 2 + 0.05, H / 2), wall))
    soft = mat("block", (0.33, 0.32, 0.34), 0.9)
    box("bench", (1.3, 0.6, 0.9), (-1.0, 0.62, 0), soft, 0.01, base=True)          # lean: hips against it
    box("counter", (1.3, 0.6, 0.9), (0.8, 0.02, 0), soft, 0.01, base=True)         # cook: stands behind it
    box("seat", (0.5, 0.5, 0.46), (2.4, 0.95, 0), soft, 0.02, base=True)
    box("sofa", (1.0, 0.85, 0.42), (4.0, 0.9, 0), soft, 0.05, base=True)
    box("sofa-back", (1.0, 0.2, 0.42), (4.0, 1.42, 0.40), soft, 0.05, base=True, rot=(-10, 0, 0))
    box("bed", (1.0, 2.1, 0.5), (5.9, 1.0, 0), soft, 0.05, base=True)
    someone("stand", (-4.6, 1.0, 0), (-4.6, -9))
    someone("talk", (-2.8, 1.0, 0), (-2.8, -9), "talk")
    someone("lean", (-1.0, 0.32, 0), (-1.0, -9), "lean")
    someone("cook", (0.8, 0.32, 0), (0.8, -9), "cook")
    someone("sit", (2.4, 0.95, 0.46), (2.4, -9), "sit")
    someone("lounge", (4.0, 0.95, 0.42), (4.0, -9), "lounge")
    someone("recline", (5.9, 1.05, 0.50), (5.9, -9), "recline")
    someone("lie", (5.9, 1.05, 0.50), (5.9, -9), "lie")
    someone("swim", (-6.1, 1.0, 1.1), (-6.1, -9), "swim")
    for x in (-5.5, -1.5, 2.2, 5.8):
        spot(f"key{x}", (x + 1.6, -3.0, 2.9), (x - 0.4, 1.0, 1.0), "#ffe2c8", 210, 80, 0.8, 0.5)
    hero((0, -6.5, 1.5), (0, 1, 1.0), 45)
    return {"rim": {"from": [-3.0, 2.6, -3.0], "color": "#8f86d8", "power": 0.8}, "fill": {"sky": "#efe4e2", "ground": "#75686a", "power": 1.5}, "look": {"vignette": 0.1}}
