from __future__ import annotations

import argparse
import importlib.util
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent


def load(pid):
    spec = importlib.util.spec_from_file_location(pid.replace("-", "_"), HERE / "places" / f"{pid.replace('-', '_')}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def main():
    p = argparse.ArgumentParser(prog="kw3d")
    p.add_argument("do", choices=["preview", "bake", "blend"])
    p.add_argument("place")
    p.add_argument("--samples", type=int)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--draft", action="store_true", help="1024 lightmap, few samples")
    p.add_argument("--cam", help="x,y,z,lookx,looky,lookz,fov: look from somewhere else")
    p.add_argument("--name")
    a = p.parse_args()
    sys.path.insert(0, str(HERE))
    from kw3d import build, core
    core.reset()
    m = load(a.place)
    info = m.build() or {}
    if a.do == "preview":
        cam = None
        if a.cam:
            v = [float(x) for x in a.cam.split(",")]
            cam = core.hero(v[:3], v[3:6], v[6] if len(v) > 6 else 50)
        build.preview(a.place, a.samples or 40, a.width, cam, a.name or ("view" if a.cam else None))
    elif a.do == "bake":
        build.bake(a.place, 1024 if a.draft else 2048, a.samples or (24 if a.draft else 96), info=info)
    else:
        import bpy
        out = build.OUT / a.place; out.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(out / "place.blend"))


if __name__ == "__main__":
    main()
    sys.stdout.flush()
    os._exit(0)     # bpy is slow to close, and there is nothing left to save
