"""Put finished models into a world: python tools/world3d/publish.py [ids ...] [--world shannon] [--from OUT]

Copies each packed place and person, and what each person can change into, from the workshop
($KW3D_OUT, or $KW3D_HOME/out) into `worlds/<world>/scene3d/` and lists them in its scene.yaml, with
their size and place in the house from plan.json. Only what has been packed goes in, and what is already there stays. Uses the app's
own Python (no Blender).
"""

from __future__ import annotations

import argparse
import filecmp
import json
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from kworld.config import load_settings  # noqa: E402
from kworld.world import scene3d, store, wardrobe  # noqa: E402


def _tidy(x):
    """Numbers to a tenth of a millimetre: the file stays small and its diffs readable."""
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {k: _tidy(v) for k, v in x.items()}
    return [_tidy(v) for v in x] if isinstance(x, list) else x


def _copy(src: Path, dst: Path) -> bool:
    """Copy unless it is the same already, so an unchanged model keeps its version."""
    if dst.is_file() and filecmp.cmp(src, dst, shallow=False):
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_name(f".{dst.name}.tmp")
    shutil.copyfile(src, tmp)
    os.replace(tmp, dst)
    return True


def publish(out: Path, world_dir: Path, only: list[str] | None = None, say=print) -> dict[str, list[str]]:
    """Returns {"places": [...], "people": [...]}: what was put in or refreshed."""
    plan = json.loads((HERE / "plan.json").read_text(encoding="utf-8"))
    dest = world_dir / scene3d.FOLDER
    data = scene3d.read(world_dir).model_dump(mode="json", exclude_none=True)
    data["yaw"] = plan.get("yaw", 0)
    done: dict[str, list[str]] = {"places": [], "people": []}
    for pid, p in plan["places"].items():
        src = out / pid
        if (only and pid not in only) or not (src / "packed.glb").is_file() or not (src / "place.json").is_file():
            continue
        packed = [f.stat().st_mtime for f in (src / "packed.glb", src / "lite.glb") if f.is_file()]
        if (src / "place.glb").is_file() and (src / "place.glb").stat().st_mtime > min(packed):
            say(f"  ! {pid}: baked again since it was packed; run `pack {pid} && packlite {pid}` first")
            continue
        new = _copy(src / "packed.glb", dest / f"{pid}.glb")
        entry = {"glb": f"{pid}.glb", "size": p["size"], "plan": p["plan"]}
        if (src / "lite.glb").is_file():
            new |= _copy(src / "lite.glb", dest / f"{pid}.lite.glb")
            entry["lite"] = f"{pid}.lite.glb"
        info = _tidy(json.loads((src / "place.json").read_text(encoding="utf-8")))
        (dest / f"{pid}.json").write_text(json.dumps(info, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
        data["places"][pid] = entry
        if new:
            done["places"].append(pid)
    for src in sorted((out / "people").glob("*.glb")):
        cid = src.stem
        if (only and cid not in only) or not (world_dir / "characters" / cid / "character.yaml").is_file():
            continue
        if _copy(src, dest / "people" / src.name):
            done["people"].append(cid)
        data["people"][cid] = f"people/{src.name}"
    # Outfits need no listing: the engine looks for the ones it knows (kworld/world/wardrobe.py).
    for src in sorted(p for k in ("glb", "webp") for p in (out / "wardrobe").glob(f"*/*.{k}")):
        cid = src.parent.name
        if (only and cid not in only) or src.stem not in wardrobe.OUTFITS or cid not in data["people"]:
            continue
        if _copy(src, dest / "wardrobe" / cid / src.name) and src.suffix == ".glb":
            done["people"].append(f"{cid} ({src.stem})")
    data["places"] = {k: data["places"][k] for k in sorted(data["places"])}
    store.save_scene3d(world_dir, data, by="publish-3d")
    size = sum(f.stat().st_size for f in dest.rglob("*") if f.is_file()) / 1e6
    say(f"{world_dir.name}: {len(data['places'])} places and {len(data['people'])} people in 3D, {size:.1f} MB. "
        f"New or changed: {', '.join(done['places'] + done['people']) or 'nothing'}.")
    return done


def main() -> int:
    home = Path(os.environ.get("KW3D_HOME") or Path.home() / "w3d")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ids", nargs="*", help="places and people to publish (default: all that are packed)")
    ap.add_argument("--world", default="shannon")
    ap.add_argument("--from", dest="out", type=Path, default=Path(os.environ.get("KW3D_OUT") or home / "out"))
    a = ap.parse_args()
    world_dir = load_settings().worlds_dir / a.world
    if not (world_dir / "world.yaml").is_file():
        ap.error(f"no world at {world_dir}")
    publish(a.out, world_dir, a.ids or None)
    return 0


if __name__ == "__main__":
    sys.exit(main())
