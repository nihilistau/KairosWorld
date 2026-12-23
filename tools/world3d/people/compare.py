"""A person beside the portrait, from the painter's spot, and one laid over the other:   kwpy -m people.compare shannon [out.png]"""

from __future__ import annotations

import subprocess
import sys

import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation

from .body import Body
from .fit import REF
from .make import TOOLS, person
from .marks import MARKS


def main(who, out=None, half=None, place="_studio"):
    out = out or f"/tmp/people/cmp-{who}.png"
    P = person(who); b = Body(P); c = b.camera; m = MARKS[who]
    w, h = half or ((330, 330) if who != "shannon" else (285, 270))
    R = Rotation.from_rotvec(c["turn"]).inv()
    eye = b.onto_head(R.apply([0, 0, float(c["dist"])]) + c["pivot"]); ahead = b.onto_head(c["pivot"]); up = R.apply([0, 1, 0])
    d = (ahead - eye) / np.linalg.norm(ahead - eye); right = np.cross(d, [0, 1, 0]); right /= np.linalg.norm(right); u0 = np.cross(right, d)
    roll = np.degrees(np.arctan2(up @ right, up @ u0))
    fov = np.degrees(2 * np.arctan(h / float(c["f"])))
    cam = ",".join(f"{x:.4f}" for x in [*eye, *ahead, fov, roll])
    r = subprocess.run(["node", str(TOOLS / "people/look.mjs"), who, "/tmp/people/_c.png", f"stand {cam}", f"size={w * 3}x{h * 3}", "bind=1", f"place={place}"], capture_output=True, text=True)
    print((r.stdout + r.stderr).strip())
    cx, cy = float(c["cx"]), float(c["cy"])
    ref = Image.open(REF / m["picture"]).convert("RGB").crop((int(cx - w), int(cy - h), int(cx + w), int(cy + h))).resize((w * 3, h * 3), Image.LANCZOS)
    mine = Image.open("/tmp/people/_c.png").convert("RGB")
    s = Image.new("RGB", (w * 9, h * 3)); s.paste(ref, (0, 0)); s.paste(mine, (w * 3, 0)); s.paste(Image.blend(ref, mine, 0.5), (w * 6, 0)); s.save(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
