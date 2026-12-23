"""World truth: `graph/facts.jsonl`, append-only.

A fact is {id, s, p, o, text, since, source}. `s` is an entity id; `o` an entity id or a short
value. A fact is changed by appending one that `retires` it, as memories are.
"""

from __future__ import annotations

import json
import secrets
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

_LOCK = threading.RLock()


def facts_path(world_dir: Path) -> Path:
    return world_dir / "graph" / "facts.jsonl"


def append(world_dir: Path, facts: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    out = []
    with _LOCK:
        p = facts_path(world_dir)
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8", newline="\n") as fh:
            for f in facts:
                row = {"id": f.get("id") or f"f-{datetime.now(timezone.utc):%Y%m%d%H%M%S}-{secrets.token_hex(3)}", **f}
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.append(row)
    return out


def live(facts: list[dict[str, Any]]) -> list[dict[str, Any]]:
    gone = {f["retires"] for f in facts if f.get("retires")}
    return [f for f in facts if f.get("id") not in gone and not f.get("retired")]
