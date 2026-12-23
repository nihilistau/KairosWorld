"""Every change to a world goes through here, and every change is logged so it can be undone.

`save_entity` validates against the schema, writes the entity's file atomically and appends a
row to `log/changes.jsonl` holding the file's text before and after. `undo_last` writes the
"before" back (or removes a file that the change created). The log is append-only: an undo is
itself a logged change, so an undo can be undone.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from kworld.world import files
from kworld.world.scene3d import FOLDER as SCENE3D, Scene3D
from kworld.world.schema import KINDS, World

_LOCK = threading.RLock()


class StoreError(Exception):
    pass


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _log_path(world_dir: Path) -> Path:
    return world_dir / "log" / "changes.jsonl"


def _append_log(world_dir: Path, row: dict[str, Any]) -> None:
    path = _log_path(world_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")


def _read(path: Path) -> Optional[str]:
    return path.read_text(encoding="utf-8") if path.is_file() else None


def save_entity(world_dir: Path, kind: str, data: dict[str, Any], *, by: str = "user") -> dict[str, Any]:
    """Validate and write one entity. Returns the stored form (defaults filled in)."""
    if kind not in KINDS:
        raise StoreError(f"unknown kind {kind!r}; one of {', '.join(KINDS)}")
    model = KINDS[kind][0]
    entity = model.model_validate(data)  # raises pydantic.ValidationError
    stored = entity.model_dump(mode="json", exclude_defaults=True)
    stored = {"id": entity.id, "name": entity.name, **stored}
    path = files.entity_path(world_dir, kind, entity.id)
    with _LOCK:
        before = _read(path)
        after = files.dump_yaml(stored)
        if before == after:
            return stored
        files.write_text_atomic(path, after)
        _append_log(world_dir, {"at": _now(), "by": by, "op": "save", "kind": kind, "id": entity.id,
                                "file": path.relative_to(world_dir).as_posix(), "before": before, "after": after})
    return stored


def save_persona(world_dir: Path, character_id: str, text: str, *, by: str = "user") -> None:
    path = files.active_persona_path(world_dir, character_id)
    if not files.entity_path(world_dir, "character", character_id).is_file():
        raise StoreError(f"no character {character_id!r}")
    with _LOCK:
        before = _read(path)
        if before == text:
            return
        files.write_text_atomic(path, text)
        _append_log(world_dir, {"at": _now(), "by": by, "op": "save", "kind": "persona", "id": character_id,
                                "file": path.relative_to(world_dir).as_posix(), "before": before, "after": text})


def save_world(world_dir: Path, data: dict[str, Any], *, by: str = "user") -> dict[str, Any]:
    world = World.model_validate(data)
    stored = world.model_dump(mode="json", exclude_none=True)
    path = world_dir / "world.yaml"
    with _LOCK:
        before = _read(path)
        after = files.dump_yaml(stored)
        if before != after:
            files.write_text_atomic(path, after)
            _append_log(world_dir, {"at": _now(), "by": by, "op": "save", "kind": "world", "id": world.id,
                                    "file": "world.yaml", "before": before, "after": after})
    return stored


def save_scene3d(world_dir: Path, data: dict[str, Any], *, by: str = "user") -> dict[str, Any]:
    """Validate and write the list of the world's 3D models (the model files sit beside it)."""
    stored = Scene3D.model_validate(data).model_dump(mode="json", exclude_none=True)
    path = world_dir / SCENE3D / "scene.yaml"
    with _LOCK:
        before = _read(path)
        after = files.dump_yaml(stored)
        if before != after:
            files.write_text_atomic(path, after)
            _append_log(world_dir, {"at": _now(), "by": by, "op": "save", "kind": SCENE3D, "id": "scene",
                                    "file": path.relative_to(world_dir).as_posix(), "before": before, "after": after})
    return stored


def delete_entity(world_dir: Path, kind: str, entity_id: str, *, by: str = "user") -> None:
    """Remove an entity's file. Its text stays in the change log, so undo brings it back.
    A character's persona and memory folder are left in place (memory is never deleted)."""
    path = files.entity_path(world_dir, kind, entity_id)
    with _LOCK:
        before = _read(path)
        if before is None:
            raise StoreError(f"no {kind} {entity_id!r}")
        path.unlink()
        _append_log(world_dir, {"at": _now(), "by": by, "op": "delete", "kind": kind, "id": entity_id,
                                "file": path.relative_to(world_dir).as_posix(), "before": before, "after": None})


def history(world_dir: Path, limit: int = 50) -> list[dict[str, Any]]:
    path = _log_path(world_dir)
    if not path.is_file():
        return []
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return rows[-limit:][::-1]


def undo_last(world_dir: Path, *, by: str = "user") -> Optional[dict[str, Any]]:
    """Put back the file the most recent change touched. Returns the row undone, or None."""
    with _LOCK:
        rows = history(world_dir, limit=1)
        if not rows:
            return None
        last = rows[0]
        path = world_dir / last["file"]
        current = _read(path)
        if last["before"] is None:
            if path.is_file():
                path.unlink()
        else:
            files.write_text_atomic(path, last["before"])
        _append_log(world_dir, {"at": _now(), "by": by, "op": "undo", "kind": last["kind"], "id": last["id"],
                                "file": last["file"], "before": current, "after": last["before"], "undoes": last["at"]})
        return last
