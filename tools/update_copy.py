"""Bring another copy of Kairos-World up to date from this one, code only.

    python tools/update_copy.py "D:/path/to/the/other/copy" --dry-run
    python tools/update_copy.py "D:/path/to/the/other/copy"
    python tools/update_copy.py "D:/path/to/the/other/copy" --models shannon --player sam

This repo is the clean source; a personal copy is where someone lives with their world. Updates go
one way, from here to there. What is theirs is never read or written: `worlds/`, `profiles/`,
`probes/`, `var/`, `data/`, `kworld.toml` and `kworld.local.toml`, the .bat files, `README.md`, the Python
environment and the engine folder. The one exception is asked for by name: `--models <world>` also
brings that world's 3D models, `worlds/<world>/scene3d/` and nothing else in it. `--player` is the id
of the copy's own character, who gets the figure that is `player` here.

Every file that is replaced or no longer exists here is first moved to
`var/sync-backup-<date>-<time>/` in the other copy, so an update can be undone by copying it back.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
#: What an update carries. Anything not named here belongs to the copy and is left alone.
FOLDERS = ["kworld", "tests", "docs", "tools", "ui/src", "ui/public", "ui/dev", "ui/test", "ui/dist"]
FILES = ["pyproject.toml", "ui/index.html", "ui/package.json", "ui/package-lock.json", "ui/vite.config.js"]
SKIP = {"__pycache__", "node_modules", ".pytest_cache"}


def _files(base: Path, folder: str) -> set[str]:
    root = base / folder
    return {p.relative_to(base).as_posix() for p in root.rglob("*")
            if p.is_file() and not SKIP & set(p.relative_to(base).parts)}


def _same(a: Path, b: Path) -> bool:
    """Equal, whatever line endings each copy was saved with."""
    x, y = a.read_bytes(), b.read_bytes()
    return x == y or x.replace(b"\r\n", b"\n") == y.replace(b"\r\n", b"\n")


def plan(source: Path, target: Path) -> dict[str, list[str]]:
    """What an update would do: files to add, to change and to take away."""
    out: dict[str, list[str]] = {"add": [], "change": [], "remove": []}
    for folder in FOLDERS:
        have, theirs = _files(source, folder), _files(target, folder)
        if not have:
            continue                    # nothing here to compare with, so never empty theirs
        out["add"] += sorted(have - theirs)
        out["remove"] += sorted(theirs - have)
        out["change"] += sorted(f for f in have & theirs if not _same(source / f, target / f))
    for f in FILES:
        if (source / f).is_file():
            if not (target / f).is_file():
                out["add"].append(f)
            elif not _same(source / f, target / f):
                out["change"].append(f)
    return out


def _scene(source: Path, world: str, player: str) -> bytes:
    """The world's list of models, with the player's figure under the copy's own character."""
    scene = yaml.safe_load((source / "worlds" / world / "scene3d" / "scene.yaml").read_text(encoding="utf-8"))
    people = scene.get("people") or {}
    if player != "player" and "player" in people:
        scene["people"] = {(player if who == "player" else who): f for who, f in people.items()}
    return yaml.safe_dump(scene, sort_keys=False, allow_unicode=True).encode("utf-8")


def plan_models(source: Path, target: Path, world: str, scene: bytes) -> dict[str, list[str]]:
    """The same for one world's 3D models. Models the copy has and this one doesn't are kept."""
    folder = f"worlds/{world}/scene3d"
    listed = f"{folder}/scene.yaml"
    have, theirs = _files(source, folder), _files(target, folder)
    old = (target / listed).read_bytes().replace(b"\r\n", b"\n") if listed in theirs else None
    return {"add": sorted(have - theirs),
            "change": sorted(f for f in have & theirs
                             if (old != scene if f == listed else not _same(source / f, target / f))),
            "remove": []}


def check_models(source: Path, target: Path, world: str, player: str) -> str:
    if not (source / "worlds" / world / "scene3d" / "scene.yaml").is_file():
        return f"there are no 3D models for a world called {world!r} here"
    if not (target / "worlds" / world / "world.yaml").is_file():
        return f"the other copy has no world called {world!r}"
    if not (target / "worlds" / world / "characters" / player).is_dir():
        return f"nobody in the other copy's {world!r} has the id {player!r}; name its own character with --player"
    return ""


def check(source: Path, target: Path) -> str:
    """Why this update must not run, or an empty string."""
    if target == source or source in target.parents or target in source.parents:
        return "the other copy must be a separate folder"
    if not (target / "kworld" / "server.py").is_file() or not (target / "kworld.toml").is_file():
        return f"{target} doesn't look like a copy of Kairos-World (no kworld/server.py or kworld.toml)"
    index = source / "ui" / "dist" / "index.html"
    if not index.is_file():
        return "ui/dist isn't built here; run: cd ui && npm install && npm run build"
    newest = max(p.stat().st_mtime for p in (source / "ui" / "src").rglob("*") if p.is_file())
    if newest > index.stat().st_mtime + 1:
        return "ui/src changed since ui/dist was built; run: cd ui && npm run build"
    return ""


def apply(source: Path, target: Path, todo: dict[str, list[str]], backup: Path,
          written: dict[str, bytes] | None = None) -> None:
    """`written` holds the files whose content is not simply the one here."""
    # Back up everything first: if this stops halfway, nothing has been lost.
    for f in todo["change"] + todo["remove"]:
        (backup / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target / f, backup / f)
    for f in todo["add"] + todo["change"]:
        (target / f).parent.mkdir(parents=True, exist_ok=True)
        if written and f in written:
            (target / f).write_bytes(written[f])
        else:
            shutil.copy2(source / f, target / f)
    for f in todo["remove"]:
        (target / f).unlink()


def main(argv: list[str] | None = None, source: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description="Update another copy of Kairos-World from this one (code, and 3D models if asked).")
    ap.add_argument("target", help="the folder of the other copy")
    ap.add_argument("--dry-run", action="store_true", help="only say what would change")
    ap.add_argument("--models", metavar="WORLD", help="also bring this world's 3D models")
    ap.add_argument("--player", default="player", help="with --models: the id of the copy's own character")
    args = ap.parse_args(argv)
    target = Path(args.target).resolve()
    problem = check(source, target)
    if not problem and args.models:
        problem = check_models(source, target, args.models, args.player)
    if problem:
        print(problem, file=sys.stderr)
        return 2
    todo = plan(source, target)
    written: dict[str, bytes] = {}
    if args.models:
        scene = _scene(source, args.models, args.player)
        written[f"worlds/{args.models}/scene3d/scene.yaml"] = scene
        for what, files in plan_models(source, target, args.models, scene).items():
            todo[what] += files
    for what, files in todo.items():
        for f in files:
            print(f"{what:>6}  {f}")
    n = sum(map(len, todo.values()))
    if not n:
        print("Already up to date.")
        return 0
    if args.dry_run:
        print(f"{n} files would change. Nothing was written.")
        return 0
    backup = target / "var" / f"sync-backup-{datetime.now():%Y%m%d-%H%M%S}"
    apply(source, target, todo, backup, written)
    print(f"{n} files updated. The old ones are in {backup}")
    if "pyproject.toml" in todo["change"]:
        print('Its Python packages may have changed too: run  pip install -e ".[dev]"  there.')
    print("Restart that copy to use the new code.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
