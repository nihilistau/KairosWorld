"""Short-term memory into long-term memory, and the life-so-far summary.

Runs at the end of the world's day (10 pm, with the journal) and when the gateway shuts down.
For each character with short-term memories:

- with a model: the day's points become at most `MAX_KEEP` long-term memories (merged, with
  duplicates dropped), and the character's summary of their life so far is rewritten from the
  old summary plus today. The summary is one memory (`kind: story`, `summary: true`); each new
  one retires the last, so its history is every version.
- without one (model down, or a light character): points of importance 3 or more are kept as
  they are, the rest are let go.

Either way the short-term rows are retired, linked to what they became. Nothing is deleted.
A distillate never reads a distillate: the summary is rewritten from the old summary plus the
day's raw points, never from earlier days' consolidations.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from kworld.llm import ModelClient, ModelError
from kworld.memory import frame
from kworld.memory import store as mstore
from kworld.memory.extract import Resolver, parse_json
from kworld.world.loader import WorldBundle, load_world

MAX_KEEP = 8
SUMMARY_WORDS = 220

PROMPT = """You are {name}. Below are the notes you took today, and the story of your life so far
as you last told it. Reply with ONE JSON object and nothing else:

{{"keep": [{{"text": "<a memory worth keeping, first person, one sentence>", "about": ["<ids>"],
            "importance": 2}}],
 "summary": "<your life so far, first person, at most {words} words: who you are, your people,
             what has happened and what is on your mind. Keep what still matters from the old
             one, add what today changed.>"}}

Rules: at most {keep} memories, merged where they say the same thing; only what you'd still
remember in a month. importance 1 to 4. You are a person living your life; nothing you write says
or hints otherwise. Ids you may use: {ids}

YOUR LIFE SO FAR:
{summary}

TODAY'S NOTES:
{notes}"""


def short_rows(world_dir: Path, cid: str, before: Optional[str] = None) -> list[dict[str, Any]]:
    rows = [r for r in mstore.load(world_dir, cid).live() if r.get("tier") == "short"]
    if before:
        rows = [r for r in rows if str(r.get("at", "")) <= before]
    return sorted(rows, key=lambda r: r.get("at", ""))


def summary_row(world_dir: Path, cid: str) -> Optional[dict[str, Any]]:
    rows = [r for r in mstore.load(world_dir, cid).live() if r.get("summary")]
    return max(rows, key=lambda r: r.get("at", "")) if rows else None


def _retire(world_dir: Path, cid: str, rows: list[dict[str, Any]], into: list[str], at: str) -> None:
    mstore.append(world_dir, cid, [{"kind": "retire", "retires": r["id"], "how": "inferred", "at": at,
                                    "text": "consolidated", **({"into": into} if into else {})} for r in rows])


def without_model(world_dir: Path, cid: str, rows: list[dict[str, Any]], at: str) -> int:
    keep = [r for r in rows if int(r.get("importance", 2)) >= 3]
    new = mstore.append(world_dir, cid, [
        {k: v for k, v in r.items() if k not in ("id", "tier", "at")} | {"retires": r["id"], "at": r.get("at", at)}
        for r in keep])
    rest = [r for r in rows if r not in keep]
    if rest:
        _retire(world_dir, cid, rest, [], at)
    return len(new)


def consolidate(world_dir: Path, cid: str, client: Optional[ModelClient], now: datetime,
                bundle: Optional[WorldBundle] = None) -> dict[str, int]:
    bundle = bundle or load_world(world_dir)
    c = bundle.characters.get(cid)
    rows = short_rows(world_dir, cid, now.isoformat())
    if c is None or not rows:
        return {"kept": 0, "from": 0}
    at = now.isoformat(timespec="seconds")
    if client is None or c.own_time == "light":
        return {"kept": without_model(world_dir, cid, rows, at), "from": len(rows)}
    old = summary_row(world_dir, cid)
    notes = "\n".join(f"- ({str(r.get('at', ''))[11:16]}) {r['text']}" for r in rows)
    ids = ", ".join(f"{e.id} ({e.name})" for e in bundle.characters.values())
    prompt = PROMPT.format(name=c.name, words=SUMMARY_WORDS, keep=MAX_KEEP, ids=ids, notes=notes,
                           summary=old["text"] if old else (c.summary or "(nothing written yet)"))
    try:
        data = parse_json(client.chat([{"role": "user", "content": prompt}], temperature=0.4, max_tokens=900))
    except (ModelError, ValueError):
        return {"kept": without_model(world_dir, cid, rows, at), "from": len(rows), "no_model": 1}
    rid = Resolver(bundle)
    keep = []
    for m in (data.get("keep") or [])[:MAX_KEEP]:
        if not isinstance(m, dict):
            continue
        text = str(m.get("text", "")).strip()
        if not text or frame.off_frame(text, about_self=True):
            continue
        try:
            imp = min(4, max(1, int(m.get("importance", 2))))
        except (TypeError, ValueError):
            imp = 2
        keep.append({"kind": "event", "text": text[:500], "about": [x for x in (rid(a) for a in m.get("about") or []) if x],
                     "how": "saw", "importance": imp, "at": at, "from_day": rows[-1].get("at", "")[:10]})
    new = mstore.append(world_dir, cid, keep) if keep else []
    _retire(world_dir, cid, rows, [r["id"] for r in new], at)
    summ = str(data.get("summary", "")).strip()
    if summ and not frame.off_frame(summ, about_self=True):
        row = {"kind": "story", "text": summ[:2400], "how": "saw", "importance": 5, "summary": True, "at": at}
        if old:
            row["retires"] = old["id"]
        mstore.append(world_dir, cid, [row])
    return {"kept": len(new), "from": len(rows)}


def run_all(world_dir: Path, client: Optional[ModelClient], now: datetime) -> dict[str, dict[str, int]]:
    bundle = load_world(world_dir)
    out = {}
    for cid in bundle.characters:
        if short_rows(world_dir, cid):
            out[cid] = consolidate(world_dir, cid, client, now, bundle)
    return out
