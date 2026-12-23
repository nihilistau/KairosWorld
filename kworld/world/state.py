"""Runtime state: what changes from moment to moment (mood, outfit, what someone is doing).

It lives in `state.json` beside `world.yaml`, written atomically. It is NOT in the change log:
the log is for edits a person makes and may want to undo, and a mood that changes every reply
would bury them. Anything here has a default, so a missing or stale state file is harmless.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from kworld.world import files

_LOCK = threading.RLock()

DEFAULT_MOOD = "calm"
#: The portrait moods Kairos uses for Shannon; a reply's mood tag must be one of these.
MOODS = ("bright", "calm", "soft", "smirk", "sharp", "wide", "down")


def _path(world_dir: Path) -> Path:
    return world_dir / "state.json"


def load(world_dir: Path) -> dict[str, Any]:
    p = _path(world_dir)
    if not p.is_file():
        return {"characters": {}}
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {"characters": {}}
    except json.JSONDecodeError:
        return {"characters": {}}


def character(world_dir: Path, character_id: str) -> dict[str, Any]:
    c = load(world_dir).get("characters", {}).get(character_id, {})
    return {"mood": DEFAULT_MOOD, "outfit": None, "doing": "", **c}


def update_character(world_dir: Path, character_id: str, **changes: Any) -> dict[str, Any]:
    with _LOCK:
        data = load(world_dir)
        row = data.setdefault("characters", {}).setdefault(character_id, {})
        row.update({k: v for k, v in changes.items() if v is not None})
        files.write_text_atomic(_path(world_dir), json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return {"mood": DEFAULT_MOOD, "outfit": None, "doing": "", **row}


def section(world_dir: Path, name: str) -> dict[str, Any]:
    """A named top-level part of the state (such as the gossip ledger)."""
    s = load(world_dir).get(name)
    return dict(s) if isinstance(s, dict) else {}


def update_section(world_dir: Path, name: str, **changes: Any) -> dict[str, Any]:
    with _LOCK:
        data = load(world_dir)
        sec = data.setdefault(name, {})
        sec.update(changes)
        files.write_text_atomic(_path(world_dir), json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        return dict(sec)
