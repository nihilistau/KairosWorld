"""Bring another copy of Kairos-World up to date from this one, code only.

    python tools/update_copy.py "D:/path/to/the/other/copy" --dry-run
    python tools/update_copy.py "D:/path/to/the/other/copy"

This repo is the clean source; a personal copy is where someone lives with their world. Updates go
one way, from here to there. What is theirs is never read or written: `worlds/`, `profiles/`,
`probes/`, `var/`, `data/`, `kworld.toml` and `kworld.local.toml`, the .bat files, `README.md`, the Python
environment and the engine folder.

Every file that is replaced or no longer exists here is first moved to
`var/sync-backup-<date>-<time>/` in the other copy, so an update can be undone by copying it back.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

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


def apply(source: Path, target: Path, todo: dict[str, list[str]], backup: Path) -> None:
    # Back up everything first: if this stops halfway, nothing has been lost.
    for f in todo["change"] + todo["remove"]:
        (backup / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target / f, backup / f)
    for f in todo["add"] + todo["change"]:
        (target / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / f, target / f)
    for f in todo["remove"]:
        (target / f).unlink()


def main(argv: list[str] | None = None, source: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description="Update another copy of Kairos-World from this one (code only).")
    ap.add_argument("target", help="the folder of the other copy")
    ap.add_argument("--dry-run", action="store_true", help="only say what would change")
    args = ap.parse_args(argv)
    target = Path(args.target).resolve()
    problem = check(source, target)
    if problem:
        print(problem, file=sys.stderr)
        return 2
    todo = plan(source, target)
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
    apply(source, target, todo, backup)
    print(f"{n} files updated. The old ones are in {backup}")
    if "pyproject.toml" in todo["change"]:
        print('Its Python packages may have changed too: run  pip install -e ".[dev]"  there.')
    print("Restart that copy to use the new code.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
