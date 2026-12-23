"""What a character knows of the world's truth.

The world graph (`graph/facts.jsonl`) is what is true. A character knows a fact when it was
seeded with the world (no scene behind it: common knowledge), when they were in the scene it
came from, or when one of their memories came from that fact's scene by being told.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from kworld.chat import scenes
from kworld.memory import store as mstore
from kworld.world import graph


def all_facts(world_dir: Path) -> list[dict[str, Any]]:
    p = graph.facts_path(world_dir)
    if not p.is_file():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return graph.live(rows)


def scenes_witnessed(world_dir: Path, character_id: str) -> set[str]:
    return {sc["id"] for sc in scenes.all_scenes(world_dir) if character_id in (sc.get("present") or [])}


def known_by(world_dir: Path, character_id: str, facts: Optional[list[dict[str, Any]]] = None) -> list[dict[str, Any]]:
    """Facts the character knows, each with `known` = common | saw | told."""
    facts = facts if facts is not None else all_facts(world_dir)
    saw = scenes_witnessed(world_dir, character_id)
    heard = {r.get("scene") for r in mstore.load(world_dir, character_id).live() if r.get("how") == "told" and r.get("scene")}
    out = []
    for f in facts:
        src = str(f.get("source") or "")
        scene = src[len("scene:"):] if src.startswith("scene:") else None
        if scene is None:
            out.append({**f, "known": "common"})
        elif scene in saw:
            out.append({**f, "known": "saw"})
        elif scene in heard:
            out.append({**f, "known": "told"})
    return out
