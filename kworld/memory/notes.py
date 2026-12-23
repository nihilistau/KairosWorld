"""After every exchange: the main points, into short-term memory and the world graph.

When a turn finishes (your line and the replies to it), the exchange is queued. The background
writer reads it as soon as no reply is being written: one small model call returns, for each
person who was there, the one to three points worth keeping, and any lasting fact for the world
graph. Everyone present gets their own points, the character you play included, so that when you
hand a character back to the model it remembers what you did as them.

These are short-term memories (`tier: short`). At the end of the day (10 pm world time) or when
the gateway shuts down, consolidate.py turns them into a few long-term ones.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Optional

from kworld.chat import scenes
from kworld.llm import ModelClient, ModelError
from kworld.memory import frame
from kworld.memory import store as mstore
from kworld.memory.extract import Resolver, _known, parse_json
from kworld.world import files, graph
from kworld.world.loader import load_world

MAX_POINTS = 3

SYSTEM = """You keep notes for the people in a living world. Below is one short exchange.
Reply with ONE JSON object and nothing else:

{"points": {"<id of someone PRESENT>": [{"text": "<what they'd keep from this, first person, one sentence>",
                                          "about": ["<ids>"], "importance": 2}]},
 "facts": [{"s": "<id>", "p": "<short_relation>", "o": "<id or short value>", "text": "<one sentence>"}]}

Rules:
- At most three points each, and only what is worth remembering tomorrow: news, plans, promises,
  feelings that matter, things learned about someone. Small talk gets nothing: [].
- importance: 1 trivia, 2 ordinary, 3 meaningful, 4 important.
- facts: only lasting things now true of the world (who lives where, owns what, plans made). [] if none.
- Use the ids from KNOWN exactly. Everything is in-world. Nobody is a program or a model."""

_LOCK = threading.RLock()


def _queue_path(world_dir: Path) -> Path:
    return world_dir / "story" / "notes-queue.json"


def _queue(world_dir: Path) -> list[dict[str, Any]]:
    p = _queue_path(world_dir)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else []
    except (json.JSONDecodeError, OSError):
        return []


def enqueue(world_dir: Path, scene_id: str, start: int, end: int) -> None:
    """Queue an exchange (scene lines start..end-1) to be noted."""
    if end <= start:
        return
    with _LOCK:
        q = _queue(world_dir)
        if q and q[-1]["scene"] == scene_id and q[-1]["to"] == start:
            q[-1]["to"] = end          # still not read: one exchange that grew
        else:
            q.append({"scene": scene_id, "from": start, "to": end})
        files.write_text_atomic(_queue_path(world_dir), json.dumps(q[-200:]) + "\n")


def pending(world_dir: Path) -> int:
    return len(_queue(world_dir))


def _pop(world_dir: Path) -> Optional[dict[str, Any]]:
    with _LOCK:
        q = _queue(world_dir)
        if not q:
            return None
        files.write_text_atomic(_queue_path(world_dir), json.dumps(q[1:]) + "\n")
        return q[0]


def note(world_dir: Path, client: ModelClient, item: dict[str, Any]) -> dict[str, int]:
    bundle = load_world(world_dir)
    scene = next((s for s in scenes.all_scenes(world_dir) if s["id"] == item["scene"]), None)
    if scene is None:
        return {}
    rows = scenes.rows(world_dir, scene)[int(item.get("from", 0)):int(item.get("to", 0))]
    if not rows:
        return {}
    names = {c.id: c.name for c in bundle.characters.values()}
    present = sorted((set(scene.get("present") or []) | {r["speaker"] for r in rows}) - {scenes.NARRATOR})
    present = [p for p in present if p in bundle.characters]
    lines = "\n".join(f"({r['text']})" if r["speaker"] == scenes.NARRATOR
                      else f"{names.get(r['speaker'], r['speaker'])}: {r['text']}" for r in rows)
    user = f"KNOWN:\n{_known(bundle)}\n\nPRESENT: {', '.join(present)}\n\nEXCHANGE:\n{lines}"
    try:
        data = parse_json(client.chat([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                                      temperature=0.2, max_tokens=500))
    except (ModelError, ValueError):
        return {"failed": 1}
    return apply(world_dir, bundle, scene, present, data, rows[-1].get("at", ""))


def apply(world_dir: Path, bundle, scene: dict[str, Any], present: list[str], data: dict[str, Any],
          at: str) -> dict[str, int]:
    rid = Resolver(bundle)
    counts = {"points": 0, "facts": 0}
    pts = data.get("points") or {}
    if isinstance(pts, dict):
        for key, given in pts.items():
            cid = rid(key)
            if cid not in present or not isinstance(given, list):
                continue
            out = []
            for m in given[:MAX_POINTS]:
                text = str((m or {}).get("text", "") if isinstance(m, dict) else m).strip()
                if not text or frame.off_frame(text, about_self=True):
                    continue
                about = [x for x in (rid(a) for a in (m.get("about") or [] if isinstance(m, dict) else [])) if x]
                try:
                    imp = min(4, max(1, int(m.get("importance", 2)))) if isinstance(m, dict) else 2
                except (TypeError, ValueError):
                    imp = 2
                out.append({"kind": "event", "text": text[:400], "about": about, "how": "saw", "importance": imp,
                            "scene": scene["id"], "at": at, "tier": "short"})
            if out:
                counts["points"] += len(mstore.append(world_dir, cid, out))
    facts = []
    for f in data.get("facts") or []:
        if not isinstance(f, dict):
            continue
        s, o_raw = rid(f.get("s")), f.get("o")
        p = str(f.get("p", "")).strip().lower().replace(" ", "_")[:40]
        o = rid(o_raw) or (str(o_raw).strip()[:80] if o_raw else "")
        if s and p and o and not frame.fact_off_frame(bundle, s, p, str(o), str(f.get("text", ""))):
            facts.append({"s": s, "p": p, "o": o, "text": str(f.get("text", ""))[:300], "since": at,
                          "source": f"scene:{scene['id']}"})
    if facts:
        counts["facts"] = len(graph.append(world_dir, facts))
    return counts


def _requeue(world_dir: Path, item: dict[str, Any]) -> None:
    """Put a failed exchange back, at the end so one bad exchange can't hold up the rest.
    Nothing is dropped: memory is never lost to a model that was down or answered badly."""
    with _LOCK:
        q = _queue(world_dir)
        q.append({**item, "tries": int(item.get("tries", 0)) + 1})
        files.write_text_atomic(_queue_path(world_dir), json.dumps(q[-200:]) + "\n")


def run_once(world_dir: Path, client: ModelClient, max_items: int = 3) -> int:
    n = 0
    while n < max_items:
        item = _pop(world_dir)
        if item is None:
            break
        try:
            got = note(world_dir, client, item)
        except Exception:
            _requeue(world_dir, item)
            raise
        if got.get("failed"):
            _requeue(world_dir, item)
            break                   # the model is down or confused: try again on a later pass
        n += 1
    return n
