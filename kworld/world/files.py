"""Where each entity lives on disk, and reading and writing those files.

A world folder:

    world.yaml
    characters/<id>/character.yaml   + persona.md (free text, the voice) + portraits/ + memory/
    locations/<id>.yaml
    items/<id>.yaml
    events/<id>.yaml
    groups/<id>.yaml
    graph/facts.jsonl                world truth, append-only
    log/changes.jsonl                every edit, for undo
    index.sqlite                     derived; delete it any time

The files are the truth. Everything else is rebuilt from them.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import yaml

from kworld.world.schema import KINDS


def entity_path(world_dir: Path, kind: str, entity_id: str) -> Path:
    folder = KINDS[kind][1]
    if kind == "character":
        return world_dir / folder / entity_id / "character.yaml"
    return world_dir / folder / f"{entity_id}.yaml"


def persona_path(world_dir: Path, character_id: str) -> Path:
    return world_dir / "characters" / character_id / "persona.md"


def active_persona_path(world_dir: Path, character_id: str) -> Path:
    """`persona.local.md` (kept on this PC, never committed) wins over `persona.md`."""
    local = world_dir / "characters" / character_id / "persona.local.md"
    return local if local.is_file() else persona_path(world_dir, character_id)


def entity_files(world_dir: Path, kind: str) -> list[Path]:
    folder = world_dir / KINDS[kind][1]
    if not folder.is_dir():
        return []
    if kind == "character":
        return sorted(p / "character.yaml" for p in folder.iterdir() if (p / "character.yaml").is_file())
    return sorted(p for p in folder.glob("*.yaml") if p.is_file())


# The C reader is several times faster, which shows once a world has movements with hundreds of numbers.
_LOADER = getattr(yaml, "CSafeLoader", yaml.SafeLoader)


def read_yaml(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as fh:
        return yaml.load(fh, Loader=_LOADER)


def write_text_atomic(path: Path, text: str) -> None:
    """Write via a temp file and a rename, so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def dump_yaml(data: Any) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=100)


def write_yaml(path: Path, data: Any) -> None:
    write_text_atomic(path, dump_yaml(data))
