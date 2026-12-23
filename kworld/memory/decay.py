"""How strongly a memory is still held.

A memory fades with time unless it matters or keeps coming back. Strength runs from 0 to 1:

    strength = exp(-age / half_life) ** ln 2   with half_life set by importance
             (age counted from the memory, or from the last time it came to mind)

Importance 5 never fades; a life story (`story`) and journals fade slowly. Being recalled into
a prompt resets the clock on a memory, the way remembering something keeps it. A faded memory
is never deleted: it stops coming to mind on its own and is shown dimmed in the Memory app.

The recall ledger (`memory/recalled.json`: id -> last recalled, count) is a cache. Losing it
only means memories fade from their own date.
"""

from __future__ import annotations

import json
import math
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Optional

from kworld.world import files

#: days for a memory to drop to half strength, by importance
HALF_LIFE_DAYS = {1: 2.0, 2: 10.0, 3: 45.0, 4: 240.0, 5: math.inf}
#: kinds that fade more slowly than their importance says
SLOW_KINDS = {"story": 4.0, "diary": 2.0, "self": 3.0, "relationship": 2.0}
#: below this a memory is faded: it no longer comes to mind by itself
FADED = 0.2

_LOCK = threading.RLock()


def _parse(at: str) -> Optional[datetime]:
    try:
        t = datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)


def ledger_path(world_dir: Path, character_id: str) -> Path:
    return world_dir / "characters" / character_id / "memory" / "recalled.json"


def ledger(world_dir: Path, character_id: str) -> dict[str, Any]:
    p = ledger_path(world_dir, character_id)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    except (json.JSONDecodeError, OSError):
        return {}


def note_recalled(world_dir: Path, character_id: str, ids: Iterable[str], at: datetime) -> None:
    ids = list(ids)
    if not ids:
        return
    with _LOCK:
        led = ledger(world_dir, character_id)
        for i in ids:
            cur = led.get(i) or {"n": 0}
            led[i] = {"n": int(cur.get("n", 0)) + 1, "last": at.isoformat(timespec="seconds")}
        files.write_text_atomic(ledger_path(world_dir, character_id), json.dumps(led) + "\n")


def strength(row: dict[str, Any], now: datetime, recalled: Optional[dict[str, Any]] = None) -> float:
    imp = max(1, min(5, int(row.get("importance", 2))))
    half = HALF_LIFE_DAYS[imp] * SLOW_KINDS.get(row.get("kind", ""), 1.0)
    if row.get("summary") or math.isinf(half):
        return 1.0
    t = _parse(row.get("at", ""))
    if recalled and recalled.get("last"):
        last = _parse(recalled["last"])
        if last and (t is None or last > t):
            t = last
        half *= 1.0 + 0.5 * min(6, int(recalled.get("n", 0)))   # each recall makes it stick a bit more
    if t is None:
        return 0.5
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    age = max(0.0, (now - t).total_seconds() / 86400.0)
    return 0.5 ** (age / half)


def annotate(rows: list[dict[str, Any]], now: datetime, led: dict[str, Any]) -> list[dict[str, Any]]:
    """Copies of rows with `strength` (0..1, two places) and `faded` filled in."""
    out = []
    for r in rows:
        s = strength(r, now, led.get(r["id"]))
        out.append({**r, "strength": round(s, 2), "faded": s < FADED})
    return out
