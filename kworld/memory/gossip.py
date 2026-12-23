"""Gossip: people who share a place pass on what they know, and the listener remembers who said it.

The engine decides who talks to whom and what they could pass on; the model only chooses which
of those things the teller would mention and words them as the listener's memory. Rules:

- Only voiced characters gossip, and only with someone they trust (trust >= MIN_TRUST).
- Private memories never spread. Neither do the teller's diary, self-image or feelings,
  quotes, recaps, or anything the listener already knows (same origin) or first told the teller.
- Something about the listener that sounds like a surprise or a secret isn't told to them.
- A directed pair talks at most once every COOLDOWN_HOURS of world time, at most MAX_ITEMS things.
- What the listener gets is `how: told`, `by: <teller>`, `origin: <first memory in the chain>`,
  importance capped at 3, and its text names the teller.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Optional

from kworld.llm import ModelClient, ModelError
from kworld.memory import frame
from kworld.memory import store as mstore
from kworld.memory.extract import parse_json
from kworld.world import clock, presence, state
from kworld.world.loader import WorldBundle, load_world
from kworld.world.schema import Character

MIN_TRUST = 50
COOLDOWN_HOURS = 6.0
MAX_ITEMS = 2
MAX_CANDIDATES = 12
SHAREABLE = ("fact", "event", "preference", "relationship")
HUSH = re.compile(r"\b(surprise|secret|don'?t tell|not to tell|keep it quiet|between us|birthday present|propos)", re.I)

SYSTEM = """You decide what one person would mention to another while they talk, in a living world.
You get the TELLER, the LISTENER, how the teller feels about the listener, and a numbered list of
things the teller knows. Pick at most {n} that the teller would naturally bring up with this
listener; pick none if nothing fits. Rewrite each as the LISTENER's own memory, in the listener's
first person, saying who told them ("Lucia told me that ...").
Reply with ONE JSON object and nothing else: {{"told": [{{"n": 1, "text": "..."}}]}}
Everything is in-world. Nobody is a program or a model."""


class GossipError(Exception):
    pass


def _origin(row: dict[str, Any]) -> str:
    return row.get("origin") or row["id"]


def candidates(bundle: WorldBundle, world_dir: Path, teller: Character, listener: Character) -> list[dict[str, Any]]:
    """What the teller could pass on to the listener, most worth telling first."""
    mine = mstore.load(world_dir, teller.id).live()
    theirs = mstore.load(world_dir, listener.id).rows
    known = {_origin(r) for r in theirs} | {r["id"] for r in theirs}
    out = []
    for r in mine:
        if r.get("kind") not in SHAREABLE or r.get("private"):
            continue
        if r.get("by") == listener.id or _origin(r) in known:
            continue
        if listener.id in (r.get("about") or []) and HUSH.search(r.get("text", "")):
            continue
        if frame.off_frame(r.get("text", "")):
            continue
        out.append(r)
    out.sort(key=lambda r: (int(r.get("importance", 2)), r.get("at", "")), reverse=True)
    return out[:MAX_CANDIDATES]


def _ledger(world_dir: Path) -> dict[str, str]:
    return state.section(world_dir, "gossip")


def _mark(world_dir: Path, key: str, now: datetime) -> None:
    state.update_section(world_dir, "gossip", **{key: now.isoformat()})


def due(world_dir: Path, teller: str, listener: str, now: datetime) -> bool:
    last = _ledger(world_dir).get(f"{teller}>{listener}")
    if not last:
        return True
    try:
        return now - datetime.fromisoformat(last) >= timedelta(hours=COOLDOWN_HOURS)
    except ValueError:
        return True


def pairs(bundle: WorldBundle, world_dir: Path, now: datetime) -> list[tuple[str, str]]:
    """Directed (teller, listener) pairs who are together now, trust each other and are due."""
    where = presence.everyone(bundle, world_dir, now)
    out = []
    for a, wa in where.items():
        ca = bundle.characters[a]
        if ca.controlled_by:
            continue
        for b, wb in where.items():
            cb = bundle.characters[b]
            if a == b or cb.controlled_by or wa.location != wb.location:
                continue
            rel = ca.relationships.get(b)
            if rel is None or rel.trust < MIN_TRUST:
                continue
            if due(world_dir, a, b, now):
                out.append((a, b))
    return out


def share(world_dir: Path, client: ModelClient, teller_id: str, listener_id: str,
          now: Optional[datetime] = None, bundle: Optional[WorldBundle] = None) -> list[dict[str, Any]]:
    """One conversation's worth of gossip from teller to listener. Returns the memories written."""
    bundle = bundle or load_world(world_dir)
    teller, listener = bundle.characters.get(teller_id), bundle.characters.get(listener_id)
    if teller is None or listener is None:
        raise GossipError("both people must be in this world")
    if listener.controlled_by:
        raise GossipError(f"{listener.name} is played by a person; they hear things in scenes")
    now = now or clock.world_now(bundle.world.clock)
    cands = candidates(bundle, world_dir, teller, listener)
    _mark(world_dir, f"{teller.id}>{listener.id}", now)
    if not cands:
        return []
    rel = teller.relationships.get(listener.id)
    feel = f"{rel.label or 'someone they know'}, warmth {rel.warmth}/100, trust {rel.trust}/100" if rel else "an acquaintance"
    listing = "\n".join(f"{i}. {r['text']}" for i, r in enumerate(cands, 1))
    user = (f"TELLER: {teller.name}\nLISTENER: {listener.name}\n{teller.name} sees {listener.name} as: {feel}\n\n"
            f"What {teller.name} knows:\n{listing}")
    msgs = [{"role": "system", "content": SYSTEM.format(n=MAX_ITEMS)}, {"role": "user", "content": user}]
    try:
        data = parse_json(client.chat(msgs, temperature=0.4, max_tokens=500))
    except (ModelError, ValueError) as err:
        raise GossipError(str(err)) from None

    rows = []
    for item in (data.get("told") or [])[:MAX_ITEMS]:
        try:
            src = cands[int(item.get("n")) - 1]
        except (TypeError, ValueError, IndexError, AttributeError):
            continue
        text = str(item.get("text", "")).strip()
        if not text or frame.off_frame(text, about_self=True):
            continue
        if teller.name.casefold() not in text.casefold():
            text = f"{teller.name} told me: {text}"
        about = sorted(set((src.get("about") or []) + [teller.id]) - {listener.id})
        rows.append({"kind": src["kind"], "text": text[:500], "about": about, "how": "told", "by": teller.id,
                     "origin": _origin(src), "importance": min(3, int(src.get("importance", 2))),
                     "at": now.isoformat()})
    return mstore.append(world_dir, listener.id, rows) if rows else []


def run_once(world_dir: Path, client: ModelClient, max_pairs: int = 1) -> int:
    """Let up to `max_pairs` pairs who are together talk. Returns how many talked."""
    bundle = load_world(world_dir)
    if bundle.world is None:
        return 0
    now = clock.world_now(bundle.world.clock)
    n = 0
    for teller, listener in pairs(bundle, world_dir, now)[:max_pairs]:
        share(world_dir, client, teller, listener, now, bundle)
        n += 1
    return n
