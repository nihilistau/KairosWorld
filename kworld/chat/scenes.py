"""Scene logs: what was said, where, by whom, kept forever.

A scene is a stretch of time in one place. A new scene starts when the user's character is
somewhere else than the open scene, or after `GAP_HOURS` of quiet. Each scene is one JSONL file
under `story/scenes/<date>/`, and `story/scenes/current.json` names the open one.
"""

from __future__ import annotations

import json
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from kworld.world import files

GAP_HOURS = 3.0
#: Scene rows by the world itself (arrivals, the clock moving on) use this speaker.
NARRATOR = "_world"
_LOCK = threading.RLock()


def _root(world_dir: Path) -> Path:
    return world_dir / "story" / "scenes"


def _current_path(world_dir: Path) -> Path:
    return _root(world_dir) / "current.json"


def current(world_dir: Path) -> Optional[dict[str, Any]]:
    p = _current_path(world_dir)
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _scene_file(world_dir: Path, scene: dict[str, Any]) -> Path:
    return _root(world_dir) / scene["file"]


def open_scene(world_dir: Path, location: str, now: datetime, present: Optional[list[str]] = None) -> dict[str, Any]:
    """The open scene at `location`, or a new one if there is none or it went quiet."""
    with _LOCK:
        cur = current(world_dir)
        if cur and cur.get("location") == location:
            last = datetime.fromisoformat(cur.get("last_at") or cur["started"])
            if (now - last).total_seconds() < GAP_HOURS * 3600:
                if present and set(present) - set(cur.get("present", [])):
                    cur["present"] = sorted(set(cur.get("present", [])) | set(present))
                    files.write_text_atomic(_current_path(world_dir), json.dumps(cur, indent=2) + "\n")
                return cur
        if cur:
            cur["ended"] = cur.get("last_at") or cur["started"]
            _append_index(world_dir, cur)
        sid = f"{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
        scene = {"id": sid, "location": location, "started": now.isoformat(), "last_at": None,
                 "present": sorted(present or []), "file": f"{now.strftime('%Y-%m-%d')}/{sid}.jsonl"}
        files.write_text_atomic(_current_path(world_dir), json.dumps(scene, indent=2) + "\n")
        return scene


def fresh_scene(world_dir: Path, location: str, now: datetime, present: Optional[list[str]] = None,
                **extra: Any) -> dict[str, Any]:
    """Close the open scene and start a new one here, now (an arc being played from its start)."""
    with _LOCK:
        cur = current(world_dir)
        if cur:
            cur["ended"] = cur.get("last_at") or cur["started"]
            _append_index(world_dir, cur)
        sid = f"{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
        scene = {"id": sid, "location": location, "started": now.isoformat(), "last_at": None,
                 "present": sorted(present or []), "file": f"{now.strftime('%Y-%m-%d')}/{sid}.jsonl", **extra}
        files.write_text_atomic(_current_path(world_dir), json.dumps(scene, indent=2) + "\n")
        return scene


def _append_index(world_dir: Path, scene: dict[str, Any]) -> None:
    p = _root(world_dir) / "index.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(scene, ensure_ascii=False) + "\n")


def append(world_dir: Path, scene: dict[str, Any], row: dict[str, Any]) -> dict[str, Any]:
    with _LOCK:
        row = {"real_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), **row}
        p = _scene_file(world_dir, scene)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        cur = current(world_dir)
        if cur and cur["id"] == scene["id"]:
            cur["last_at"] = row["at"]
            files.write_text_atomic(_current_path(world_dir), json.dumps(cur, indent=2) + "\n")
            scene.update(cur)
        return row


def rows(world_dir: Path, scene: dict[str, Any], limit: Optional[int] = None) -> list[dict[str, Any]]:
    p = _scene_file(world_dir, scene)
    if not p.is_file():
        return []
    out = _jsonl(p.read_text(encoding="utf-8"))
    return out[-limit:] if limit else out


def _jsonl(text: str) -> list[dict[str, Any]]:
    """Rows of a JSONL file; a torn line (a crash mid-write) is skipped and the rest stand."""
    out = []
    for line in text.splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def all_scenes(world_dir: Path) -> list[dict[str, Any]]:
    """Every scene, oldest first: the closed ones from the index, then the open one."""
    out: list[dict[str, Any]] = []
    idx = _root(world_dir) / "index.jsonl"
    if idx.is_file():
        seen = set()
        for sc in _jsonl(idx.read_text(encoding="utf-8")):
            if sc.get("id") and sc["id"] not in seen:
                seen.add(sc["id"])
                out.append(sc)
    cur = current(world_dir)
    if cur and all(sc["id"] != cur["id"] for sc in out):
        out.append(cur)
    return out


def narrate(world_dir: Path, scene: dict[str, Any], at: datetime, text: str) -> dict[str, Any]:
    """A line from the world itself, such as who arrives. It shows in the chat in italics."""
    return append(world_dir, scene, {"at": at.isoformat(), "speaker": NARRATOR, "text": text})


def side_scene(world_dir: Path, location: str, now: datetime, present: Optional[list[str]] = None,
               kind: str = "offscreen", **extra: Any) -> dict[str, Any]:
    """A scene somewhere you aren't (the world's own life, an arc played out). It never becomes
    the open scene; close it with `close_side_scene` so it is listed with the others."""
    sid = f"{now.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}"
    return {"id": sid, "location": location, "started": now.isoformat(), "last_at": None,
            "present": sorted(present or []), "file": f"{now.strftime('%Y-%m-%d')}/{sid}.jsonl", "kind": kind, **extra}


def close_side_scene(world_dir: Path, scene: dict[str, Any]) -> None:
    rs = rows(world_dir, scene)
    if not rs:
        return
    scene["last_at"] = rs[-1].get("at") or scene["started"]
    scene["ended"] = scene["last_at"]
    with _LOCK:
        _append_index(world_dir, scene)
