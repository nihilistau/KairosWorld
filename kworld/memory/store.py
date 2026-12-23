"""One character's memories: append-only, never deleted.

Each character has `characters/<id>/memory/memories.jsonl`. A row is one memory:

    id          "m-<stamp>-<hex>", stable forever
    at          world time it was formed (ISO)
    kind        fact | preference | feeling | event | relationship | self | diary | scene | story | quote
    text        the memory, in the character's own frame ("Alex is a cat person.")
    about       character, place or object ids it concerns
    how         saw | told | inferred | imported | user (who put it there and how)
    by          for told: who told them; for imported: where it came from
    scene       the scene it came from, when it did
    importance  1 (trivia) to 5 (core: always in mind)
    retires     the id of an earlier memory this one replaces
    origin      for gossip: the first memory in the chain it was passed down from
    private     a secret the character keeps (still shown in the Memory app)

Changing a memory appends a new row that `retires` the old one; forgetting appends a row of kind
`retire` with the reason. Nothing is ever rewritten or removed, so every memory's history can be
shown, and the `why` of an inferred memory is its source row.
"""

from __future__ import annotations

import json
import secrets
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

KINDS = ("fact", "preference", "feeling", "event", "relationship", "self", "diary", "scene", "story", "quote", "retire")
HOWS = ("saw", "told", "inferred", "imported", "user")

_LOCK = threading.RLock()


class MemoryError(ValueError):
    pass


def memory_path(world_dir: Path, character_id: str) -> Path:
    return world_dir / "characters" / character_id / "memory" / "memories.jsonl"


def new_id(at: Optional[datetime] = None) -> str:
    at = at or datetime.now(timezone.utc)
    return f"m-{at.strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(3)}"


def _check(row: dict[str, Any]) -> dict[str, Any]:
    if row.get("kind") not in KINDS:
        raise MemoryError(f"kind must be one of {', '.join(KINDS)}")
    if row["kind"] != "retire" and not str(row.get("text", "")).strip():
        raise MemoryError("a memory needs text")
    if row.get("how", "inferred") not in HOWS:
        raise MemoryError(f"how must be one of {', '.join(HOWS)}")
    imp = int(row.get("importance", 2))
    if not 1 <= imp <= 5:
        raise MemoryError("importance is 1 to 5")
    about = row.get("about") or []
    if not isinstance(about, list) or not all(isinstance(a, str) for a in about):
        raise MemoryError("about is a list of ids")
    return row


def append(world_dir: Path, character_id: str, rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Add memories. Fills id, at, how and importance when missing. Returns the stored rows."""
    out = []
    with _LOCK:
        path = memory_path(world_dir, character_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = []
        for r in rows:
            r = dict(r)
            r.setdefault("at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
            r.setdefault("how", "inferred")
            r.setdefault("importance", 2)
            r.setdefault("about", [])
            r.setdefault("id", new_id())
            _check(r)
            r = {k: v for k, v in r.items() if v not in (None, "", [])} | {"id": r["id"], "kind": r["kind"]}
            lines.append(json.dumps(r, ensure_ascii=False))
            out.append(r)
        with path.open("a", encoding="utf-8", newline="\n") as fh:
            for line in lines:
                fh.write(line + "\n")
    return out


def all_rows(world_dir: Path, character_id: str) -> list[dict[str, Any]]:
    path = memory_path(world_dir, character_id)
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue  # a torn last line after a crash; the rest stands
    return out


@dataclass
class Memories:
    rows: list[dict[str, Any]]

    def __post_init__(self) -> None:
        self.by_id = {r["id"]: r for r in self.rows}
        self.retired_by: dict[str, str] = {}
        for r in self.rows:
            if r.get("retires"):
                self.retired_by[r["retires"]] = r["id"]

    def live(self) -> list[dict[str, Any]]:
        return [r for r in self.rows if r["kind"] != "retire" and r["id"] not in self.retired_by]

    def history(self, memory_id: str) -> list[dict[str, Any]]:
        """The memory and everything it replaced, newest first."""
        chain, cur = [], self.by_id.get(memory_id)
        while cur is not None:
            chain.append(cur)
            cur = self.by_id.get(cur.get("retires", ""))
        return chain


def load(world_dir: Path, character_id: str) -> Memories:
    return Memories(all_rows(world_dir, character_id))


def revise(world_dir: Path, character_id: str, memory_id: str, text: str, *, how: str = "user",
           **extra: Any) -> dict[str, Any]:
    with _LOCK:                    # check and append as one step: no memory is retired twice
        m = load(world_dir, character_id)
        old = m.by_id.get(memory_id)
        if old is None or old["kind"] == "retire":
            raise MemoryError(f"no memory {memory_id!r}")
        if memory_id in m.retired_by:
            raise MemoryError(f"{memory_id!r} was already replaced by {m.retired_by[memory_id]!r}")
        row = {k: v for k, v in old.items() if k not in ("id", "at", "retires", "how", "by", "text")}
        row.update(extra)
        row.update({"text": text, "retires": memory_id, "how": how})
        return append(world_dir, character_id, [row])[0]


def forget(world_dir: Path, character_id: str, memory_id: str, reason: str = "", *, how: str = "user") -> dict[str, Any]:
    with _LOCK:
        m = load(world_dir, character_id)
        if memory_id not in m.by_id or memory_id in m.retired_by:
            raise MemoryError(f"no live memory {memory_id!r}")
        return append(world_dir, character_id, [{"kind": "retire", "retires": memory_id, "text": reason, "how": how}])[0]
